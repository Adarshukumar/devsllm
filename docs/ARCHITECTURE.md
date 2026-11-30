# Architecture

How a call travels through DevsLLM, what each layer owns, and where you can cut in.

---

## 1. Layer map

```
                      ┌──────────────────────────────┐
   you ──────────────▶│  devsllm (CLI)                │
                      │  devsllm-serve (HTTP/SSE)     │  ← surfaces, zero provider logic
                      └──────────────┬───────────────┘
                                     │
                      ┌──────────────▼───────────────┐
                      │  Client                       │
                      │   ├─ _plan(model)  → chain    │  ← candidate selection
                      │   ├─ _guarded()    → deadline │  ← supervision
                      │   ├─ _note()       → score    │  ← session memory
                      │   └─ _instance()   → cache    │  ← one instance per provider
                      └──────────────┬───────────────┘
                                     │
                      ┌──────────────▼───────────────┐
                      │  providers/*                  │  ← 38 adapters, one shape
                      │  chat.completions.create()    │
                      └──────┬───────────────┬────────┘
                             │               │
              ┌──────────────▼───┐   ┌───────▼─────────────┐
              │ net/ (transport) │   │ identity/ (AgentSmith)│
              │ _http · proxies  │   │ UA + fingerprint gen  │
              │ CDP / stealth    │   └───────────────────────┘
              └──────────────────┘
```

Support libraries used across layers: `catalog` (models), `core` (base classes and
response models), `errors` (exception tree), `streams` (chunk sanitation),
`toolkit` + `helpers` (utilities), `prompts` (templates), `discovery` (live model
probing).

**Rule of the codebase:** only `client.py` knows about *more than one* provider.
Providers never import each other, and they know nothing about failover.

---

## 2. Request lifecycle

A single `create()` call, step by step:

```
create(model, messages, stream=False, **kwargs)
 │
 ├─1─ _plan(model)
 │      registry scan → allowed() filter (exclude, drop_auth_providers, provider=)
 │      addressing:
 │        "auto"        → all allowed, shuffled, ranked by scoreboard
 │        "Prov/model"  → exactly that provider, model stripped of prefix
 │        "bare-id"     → exact match → substring → difflib fuzzy → fallback
 │      returns [(name, cls, resolved_model), ...]  ← a *chain*, not a choice
 │
 ├─2─ budget = attempts or Client.attempts
 │
 ├─3─ for attempt, (name, cls, resolved) in chain[:budget]:
 │        instance = _instance(name, cls)                (cached, one per provider)
 │        response = _guarded(name, call)                (hard timeout, see §4)
 │        if not _usable(response): fail("empty completion")
 │        _note(name, ok=True); return response
 │      on failure: _note(name, ok=False); trail.append(reason); continue
 │
 └─4─ raise NoProviderAvailable("; ".join(trail), trail)
```

Streaming takes a different branch at step 3:

```
gen  = instance.chat.completions.create(stream=True, ...)
it   = iter(gen)
first = _first_content(name, it)     # skip role-only chunks, require real text
return _relay(first, it)             # hand back a generator that always has content
```

The first chunk is pulled **before** the generator is returned. This is the whole
trick: a caller who writes `for chunk in create(stream=True)` can still get a
failover, because the failure happens inside `create`, not on first iteration.

---

## 3. Addressing

`_plan` uses declared class model lists and does not instantiate adapters or initiate network discovery.

| input | resolution |
|---|---|
| `"auto"` / `""` | every allowed provider, shuffled, known-bad ones demoted |
| `"Venice/deepseek-v4-flash"` | `Venice` only, model `deepseek-v4-flash` |
| `"gemini-3.6-flash"` | providers declaring it (exact) → rest of pool as backup |
| `"gemini"` | substring match across declared ids |
| `"gemmini-3.6-flsh"` | `difflib.get_close_matches`, cutoff 0.6, top 3 |
| `"totally-unknown"` | two arbitrary providers with the raw string |

Why the fallback instead of an error: providers accept ids they never declare
(pass-through to an upstream router). Refusing to try would be less useful than
trying and reporting the trail.

Exclusions and `drop_auth_providers` apply to explicitly pinned providers too.
An unknown explicit provider does not fall back. `provider=...` with `model="auto"`
chooses the provider's first declared model, when available.

---

## 4. Supervision: deadlines and worker limits

Each timed attempt runs in a daemon thread, with a per-client limit of 32
outstanding workers. The caller waits up to `timeout` for the result. Python
cannot safely stop a running thread: on timeout the work can continue, holding
resources and making side effects, until the provider returns. Saturation causes
new timed attempts to fail rather than spawning unlimited abandoned threads.
`timeout=None` disables this supervision. The streaming deadline covers opening
and the first content or tool-call chunk only; later iteration is not bounded.
Provider construction occurs outside the client state lock so a hung constructor
cannot hold that lock indefinitely.

---

## 5. Session scoreboard

`Client._failures: dict[str, int]` — incremented on failure, cleared on success.

```
_rank(pool): shuffle(pool) → stable sort by _failures.get(name, 0)
```

Shuffle first, then sort: providers with equal scores stay in random order (variety,
load spreading), while provider that just failed sinks to the back. Because the sort
is stable and the key is a counter, a provider recovers the moment it works again —
there is no cooldown timer to wait out, and nothing is persisted to disk.

This is deliberately *not* a circuit breaker. A breaker needs a reset policy, a
clock, and usually a background task; a counter aliased to "how recently did this
hurt me" gets 90% of the benefit for ten lines and no state machine.

---

## 6. Response normalization

Every provider ultimately returns one of:

* `providers.utils.ChatCompletion` — `id`, `object`, `created`, `model`, `choices[]`, `usage`
* `providers.utils.ChatCompletionChunk` — same, but `choices[i].delta` instead of `.message`

`_usable()` inspects `choices[0].message`: any non-whitespace `content` or a
`tool_calls` list counts as usable. Everything else is a failure, including the
increasingly common "provider returned its own error text as content" case — which
is caught upstream by the provider, not here.

Adapter quirks (HTML instead of JSON, SSE labelled as JSON, WAV-in-MP3-style lies)
are handled *inside* the adapter, so the client stays simple.

---

## 7. Concurrency

* `Client` is thread-safe for instance caching (`threading.RLock`).
* Provider instances are shared per client. Adapters and their sessions are not all
  proven thread-safe; use external synchronization or separate clients where needed.
* The HTTP server is `ThreadingHTTPServer`, one thread per request, each sharing the
  same `Client` — so the scoreboard is shared, which is exactly what you want for a
  long-lived server.
* Several adapters also maintain module-level state; treat concurrency guarantees as adapter-specific.

---

## 8. Extension points

| you want | cut in at |
|---|---|
| a new provider | `devsllm/providers/yours.py` + export in `providers/__init__.py` |
| different selection policy | subclass `Client`, override `_plan` |
| different supervision | pass `timeout=None`, wrap `create()` yourself |
| your own transport | implement a class with `chat.completions.create` and inject it in `_registry` (this is how the tests work) |
| a different front end | import `Client`; nothing in `cli.py`/`api/` is required |
| your own model catalogue | `catalog.model` is a module-level object with `list()`/`search()` |

---

## 9. Why the module names are what they are

The package was rebuilt from an Apache-2.0 provider collection. Root modules represent concepts and directories represent subsystems. Some inherited adapters retain functionality beyond the main text-chat surface and should be reviewed individually.

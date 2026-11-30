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

`_plan` is a pure function of (registry, options, model string). It never calls the
network.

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

`provider=` / `exclude=` are applied *before* addressing, so
`create(model="auto", provider="IBM")` and `create(model="IBM/llama", ...)` converge.

---

## 4. Supervision: deadlines, threads, and what "timeout" means

Provider code is third-party. Some of it blocks for minutes (browser sessions, hung
sockets, `input()` loops). DevsLLM does **not** trust it:

```python
pool = ThreadPoolExecutor(max_workers=1)
try:
    return pool.submit(fn).result(timeout=limit)      # hard deadline
except FutureTimeout:
    raise ProviderError(f"{name}: timed out after {limit}s")
finally:
    pool.shutdown(wait=False, cancel_futures=True)
```

* Each attempt gets a fresh single-worker executor — no shared queue, no head-of-line
  blocking between providers.
* The thread is **abandoned, not killed**. Python cannot kill threads; making it a
  daemon means a wedged provider can never stop the interpreter from exiting.
* `timeout=None` disables the deadline (useful when you self-manage timeouts).
* For streams, the deadline covers *opening* the stream and pulling the first real
  chunk. Iteration afterwards is unbounded — a provider that stalls mid-stream is
  the caller's budget to manage.

The cost of this design is honest: abandoned threads may still hold a socket until
the OS collects them. The benefit is that no single provider can own your latency.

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

* `core.ChatCompletion` — `id`, `object`, `created`, `model`, `choices[]`, `usage`
* `core.ChatCompletionChunk` — same, but `choices[i].delta` instead of `.message`

`_usable()` inspects `choices[0].message`: any non-whitespace `content` or a
`tool_calls` list counts as usable. Everything else is a failure, including the
increasingly common "provider returned its own error text as content" case — which
is caught upstream by the provider, not here.

Adapter quirks (HTML instead of JSON, SSE labelled as JSON, WAV-in-MP3-style lies)
are handled *inside* the adapter, so the client stays simple.

---

## 7. Concurrency

* `Client` is thread-safe for instance caching (`threading.RLock`).
* Provider instances are shared per client — instantiate one `Client` per process
  (or per thread-group) rather than per call: constructions can open sessions.
* The HTTP server is `ThreadingHTTPServer`, one thread per request, each sharing the
  same `Client` — so the scoreboard is shared, which is exactly what you want for a
  long-lived server.
* No global state beyond the immutable provider registry scan and the model cache.

---

## 8. Extension points

| you want | cut in at |
|---|---|
| a new provider | `src/devsllm/providers/yours.py` + export in `providers/__init__.py` |
| different selection policy | subclass `Client`, override `_plan` |
| different supervision | pass `timeout=None`, wrap `create()` yourself |
| your own transport | implement a class with `chat.completions.create` and inject it in `_registry` (this is how the tests work) |
| a different front end | import `Client`; nothing in `cli.py`/`api/` is required |
| your own model catalogue | `catalog.model` is a module-level object with `list()`/`search()` |

---

## 9. Why the module names are what they are

The package was rebuilt from an Apache-2.0 provider collection, so the layout is
deliberate: root modules are the *concepts* (`client`, `catalog`, `core`, `errors`,
`streams`, `toolkit`, `helpers`, `prompts`, `discovery`), directories are the
*subsystems* (`providers`, `identity`, `net`, `api`). Nothing is named after the
upstream project, and no media/search code paths exist in the tree — there is no
dormant TTS class to accidentally reach for.

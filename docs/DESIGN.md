# Design notes

Decisions that shaped DevsLLM, the alternative considered, and what it costs.

---

## D1 — Text only, no media, no search

**Decision.** The main client and server expose text chat. Some inherited adapters still contain media-related paths or references, so this is not a guarantee that the entire tree contains no media functionality.

**Why.** Three reasons, in order of weight:

1. *Different failure shapes.* A missing image is obvious; a bad image is not. Text
   can be validated cheaply ("is there content?"), so failover can be honest for text
   and cannot be for media.
2. *Auditability.* Every extra surface is code you must trust before the client will
   ever route through a provider. Keeping the main client focused makes the public interface easier to understand.
3. *Interface clarity.* "One method family" is a promise a user can hold in their head.

**Cost.** If you need media, this is the wrong package.

---

## D2 — A chain of candidates, not a single choice

**Decision.** `_plan()` returns a *list* of `(provider, class, model)` in preference
order. The failover loop walks it until `attempts` is exhausted.

**Alternative.** Pick one provider, call it, raise on failure.

**Why.** Picking one makes the library's reliability the intersection of all
providers' reliability. A chain makes it closer to the union: any working provider is
enough. The expense is planning complexity, which is bounded and purely local.

**Cost.** `_plan` must never be wrong in a way that crashes — it degrades to "two
arbitrary providers" rather than raising, so a bad model string can still be tried
against providers that accept pass-through ids.

---

## D3 — Pull the first chunk before returning the generator

**Decision.** Streaming calls pull chunks until one carries non-empty `content`, then
hand back a generator seeded with that chunk.

**Why.** `for chunk in create(stream=True)` is the natural call site. If the failure
only happens on the first `next()`, the caller's `for` loop raises *after* it started
consuming — indistinguishable from a mid-stream error, and the caller has no way to
fail over. Pulling eagerly moves the decision back into `create()`, where the chain
still exists.

**Cost.** Latency to "generator returned" is one token, not zero. That is the right
trade: one token of latency for the ability to recover without the caller's help.

---

## D4 — Bounded daemon workers

Timed attempts use daemon threads with a per-client cap of 32 outstanding workers.
A timeout limits how long the caller waits but does not cancel the provider call.
A stuck provider can retain resources, perform side effects later, and consume a
slot until it returns. After a stream's first content or tool-call chunk, the client
no longer applies this deadline. `timeout=None` disables attempt supervision.

---

## D5 — A scoreboard instead of a circuit breaker

**Decision.** `Client._failures` counts recent failures per provider; `_rank` shuffles
then stable-sorts by that counter.

**Alternative.** A full circuit breaker with states, cooldowns, half-open trials and a
background clock (which the sibling OMNI gateway implements).

**Why.** A server wants a breaker: it needs time-based recovery and metrics. A library
should be stateless-ish and boring. Shuffle-then-stable-sort gives load spreading plus
"the provider that just hurt me goes last", and a success clears the counter
immediately — no timer to tune.

**Cost.** No explicit cooldown, so a flapping provider is retried as soon as its rank
rotates back. In practice the counter keeps it at the back of a 24-deep pool.

---

## D6 — Fuzzy model addressing with a permissive fallback

**Decision.** Bare model ids resolve exact → substring → `difflib` (cutoff 0.6) →
"try two providers anyway".

**Why.** Model ids drift constantly; providers accept ids they never declare. An error
page telling the user "unknown model" is less useful than an attempt plus a trail that
says which provider rejected what.

**Cost.** Typos can silently route to a *nearby* model. Acceptable: the response's
`model` field is provider-reported and may not identify the underlying model reliably; pinning
(`Provider/model`) bypasses fuzzy matching entirely.

---

## D7 — Stdlib HTTP server

**Decision.** `devsllm-serve` uses `http.server.ThreadingHTTPServer`.

**Alternative.** FastAPI + uvicorn (the obvious default).

**Why.** The server is a convenience front end, not the product. With stdlib, `pip
install devsllm` gives you a working OpenAI-compatible endpoint with zero extra
dependencies, no ASGI server to configure, no version pinning conflicts, and no
framework that outlives this code. SSE is four `write()` calls.

**Cost.** No HTTP/2, no built-in TLS, no async concurrency, no middleware ecosystem.
For anything serious, terminate TLS at a proxy or import `Client` into your own app.

---

## D8 — Caps over configuration

**Decision.** Two knobs (`attempts`, `timeout`) plus two filters (`exclude`,
`drop_auth_providers`). No routing DSL, no weights, no per-provider config files.

**Why.** Every configuration axis is a thing the user must get right before the
library is useful. Defaults should work; knobs should be few enough to explain in one
table (see [`API.md`](API.md)).

**Cost.** Exotic routing (cost-aware, latency-aware, per-task budgets) has to be built
by overriding `_plan` — which is a supported extension point, not a workaround.

---

## D9 — Naming

Renamed outright: package `devsllm`, modules named after concepts (`client`, `catalog`,
`core`, `errors`, `streams`, `toolkit`, `helpers`, `prompts`, `discovery`), directories
named after subsystems (`providers`, `identity`, `net`, `api`). The user-agent
generator is `AgentSmith` (file `identity/smith.py`). Environment variables use the
`DEVSLLM_` prefix.

Nothing in the tree is named after the upstream project it was rebuilt from, and no
identifier is a leftover: the provider adapters are the only Apache-2.0-derived code,
and they keep their protocol-specific names because those *are* the protocol.

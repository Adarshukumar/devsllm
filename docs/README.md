# DevsLLM documentation

Start at the [project README](../README.md) for install and quickstart. This folder is
the deep material — one file per concern, each written to be read top-to-bottom.

| document | read it when |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | you want to know exactly what happens between `create()` and a token: layer map, request lifecycle, addressing, supervision, concurrency, extension points |
| [API.md](API.md) | you are writing code against the library: every constructor argument, method, return field, error and environment variable |
| [PROVIDERS.md](PROVIDERS.md) | you need the catalogue, the auth matrix, the adapter contract, or you are adding a provider |
| [CLI.md](CLI.md) | you are using `devsllm` from a shell: commands, flags, exit codes, recipes |
| [SERVER.md](SERVER.md) | you are running `devsllm-serve`: endpoints, JSON/SSE wire formats, status codes, deployment |
| [DESIGN.md](DESIGN.md) | you are reviewing the project: nine decisions, the alternative each one rejected, and what it costs |
| [TESTING.md](TESTING.md) | you want to change behaviour without breaking it: how the offline suite fakes providers and what each test pins down |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | something failed: symptom → cause → fix, including every failover trail line |
| [RECIPES.md](RECIPES.md) | you want working patterns: resilient batching, provider pinning, server-side usage, cost/latency trade-offs |
| [../CHANGELOG.md](../CHANGELOG.md) | you want to know what shipped in 1.0.0, including the removals |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | you are sending a change: scope, setup, style, doc requirements |

---

## Reading paths

**"I just want it to work"** → README quickstart → TROUBLESHOOTING when it doesn't.

**"I'm integrating this into an app"** → API → RECIPES → ARCHITECTURE §2 (request
lifecycle) so you know what a failure looks like from your side.

**"I'm running it as a service"** → SERVER → ARCHITECTURE §4 (deadlines) and §7
(concurrency) → DESIGN D7 (why stdlib) so you know what to put in front of it.

**"I'm reviewing or extending it"** → DESIGN → ARCHITECTURE → PROVIDERS (contract) →
TESTING (how to prove a change).

**"A provider broke"** → PROVIDERS (contract + debugging one provider) →
TROUBLESHOOTING (trail lines) → TESTING (offline reproduction).

---

## Documents in one paragraph each

**ARCHITECTURE.** The only module that knows more than one provider exists is
`client.py`. Everything else is a straight line: surfaces → client → adapters →
transport. The document traces a call through `_plan` (candidate chain), `_guarded`
(deadline), `_instance` (cache) and the failover loop, then explains the two decisions
that make failure handling honest: eager first-chunk pull for streams, and daemon
threads for deadlines.

**API.** Signatures and semantics, with the parts people get wrong called out: what
`attempts` means, why a pinned model has a one-element chain, what `_usable` accepts as
a completion, and which environment variables change behaviour.

**PROVIDERS.** 38 adapters in two groups — 24 key-free (160 declared model ids) and 14
key-gated (349). Each row notes transport (plain HTTP vs CDP browser) so you can
predict which providers need `agent-browser`. Then the five hard rules an adapter must
follow for failover to remain honest.

**CLI.** Every command with real console output, exit codes (0/1/2), and the flags that
matter (`--attempts`, `--timeout`, `--stream`, `--all-providers`).

**SERVER.** The OpenAI-compatible surface: `/health`, `/v1/models`,
`/v1/chat/completions`, SSE framing, error bodies with the provider trail, dashboard,
and the deployment notes you need because the server has no auth of its own.

**DESIGN.** Nine decisions with rejected alternatives — text-only, chain-not-choice,
eager stream pull, abandoned daemon threads, scoreboard-not-breaker, fuzzy addressing,
stdlib server, few knobs, and naming. Each entry states its cost.

**TESTING.** How 30 tests stay fully offline: fake providers injected into the real
registry, an ephemeral server on port 0, and what each assertion protects.

**TROUBLESHOOTING.** A table mapping failover trail text to cause and fix, plus the
non-obvious cases: pinned models never fail over, editable-install breakage, blank
dashboard behind a proxy, and where `ic(...)` output comes from.

**RECIPES.** Copy-paste patterns: resilient batch runs, pinning for reproducibility,
"everything except a few" routing, streaming into a file, server-side usage from
another language, and measuring which providers actually work for you.

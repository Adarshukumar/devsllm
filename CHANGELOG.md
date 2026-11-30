# Changelog

All notable changes to this project. Versions follow [SemVer](https://semver.org/).

---

## Unreleased — root layout and reliability hardening

- Redesigned the README and documentation with a minimal custom banner and step-by-step installation, usage, and server guides.

- Moved `devsllm/` to the repository root and updated packaging and installation guidance.
- Made pinned routing respect filters, fixed partial model resolution, scoped credentials, and rejected unsupported proxy configuration instead of silently ignoring it.
- Replaced executor attempts with bounded daemon workers; timeouts still cannot cancel work.
- Defaulted the unauthenticated server to loopback, removed permissive CORS, bounded JSON bodies and preserved more response/stream fields.
- Removed a hard-coded Liquid session and DeepAI key; Liquid and OllamaSwarm now require opt-in. Verify/revoke any credential exposed in historical commits separately.
- Enabled TLS certificate verification for HTTPS proxies, removed an unused undeclared import, improved cache writes and corrected documentation.
- Added offline regression checks; see the testing and reliability guides for verification details.

## [1.0.0] — 2026-11-30

First public release, published as **DevsLLM** by
[Adarshukumar](https://github.com/Adarshukumar/).

The public release introduces a text-chat client, provider catalogue, command-line
interface, and local HTTP server under the DevsLLM package.

### Added

* `devsllm.Client` — one OpenAI-shaped interface over 38 text providers, with
  candidate planning, failover, per-attempt deadlines and a session scoreboard.
* Addressing modes: `"auto"`, `"Provider/model"`, bare model id
  (exact → substring → fuzzy), plus `provider=` / `exclude=` overrides.
* Honest streaming: the first content-bearing chunk is pulled before a generator is
  returned, so a dead provider fails over instead of yielding an empty stream.
* `devsllm` CLI — `ask`, `chat`, `models`, `providers`, `serve`, `version`.
* `devsllm-serve` — OpenAI-compatible HTTP server (`/v1/models`,
  `/v1/chat/completions`, SSE) with a self-contained dashboard. Stdlib only.
* Model catalogue (`catalog`) with 509 declared model ids and fuzzy lookup.
* Documentation set: architecture, API, providers, CLI, server, design notes,
  testing, troubleshooting, and a single-file HTML docs site.
* 30 offline tests covering addressing, failover, deadlines, the scoreboard, stream
  gating, the HTTP surface and the CLI.

### Changed

* Full rename: package `devsllm`, env prefix `DEVSLLM_`, console scripts `devsllm` /
  `devsllm-serve`, classes `DevsLLMServer`, `AgentSmith`, `DevsLLME`.
* Defaults tuned for real-world unreliability: `attempts=5`, `timeout=25s`,
  `drop_auth_providers=True`.
* Provider debug output (`ic(...)`) is disabled unless `DEVSLLM_DEBUG` is set.

### Removed

* AI-search surface (`AISearch`, scout wrappers) — gone, not flagged off.
* Image generation (TTI) and speech (TTS/STT) — cut at the base-class boundary.
* `npx` fallback for the browser CLI — opt-in via `DEVSLLM_AGENT_BROWSER_NPX`; a
  missing binary now fails over cleanly instead of triggering npm registry lookups.

### Fixed

* Worker-thread exceptions in browser-backed providers now surface to the caller
  instead of printing a traceback from a daemon thread.
* SSE responses close the connection after `[DONE]`, so clients no longer hang on an
  unterminated stream.
* Model listing in the HTTP server follows the client's registry (not the global
  catalogue), so injected/replaced providers are reflected correctly.

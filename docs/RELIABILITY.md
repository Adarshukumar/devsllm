# Reliability and security review

## Scope

This review covers the root-layout restructuring, the core request path, packaging, server, catalogue, selected provider/network code, and a static inventory/syntax scan across Python files. **It is not a completed behavioral audit of every provider or transport.** The inherited adapters have many provider-specific protocols and dependencies; static inspection cannot establish that they currently work.

At the requester's direction, the modified project was not run through tests, live provider calls, or a package-install/build verification. Previously passing tests on the original checkout do not validate the changed code. Do not treat this version as production-ready until it has been independently tested in the intended environments.

## Changes in this restructuring

- Moved the Python package to `devsllm/` at the root and changed setuptools discovery accordingly.
- Removed an unconditional, unused `aiohttp` import that could prevent importing the package in an otherwise clean install; added the missing `impersonate` optional dependency declaration.
- Made provider pins respect exclusions and auth/policy filters; unknown explicit providers do not route elsewhere. A partial model match uses a declared model instead of passing the partial string.
- Added provider-scoped `api_keys`; a generic `api_key` is only sent to an explicitly pinned provider. Configured proxy options are not silently passed to constructors that do not declare support; known browser-only ChatGPT proxy handling is rejected.
- Replaced unbounded executor abandonment with daemon workers and a 32-outstanding-worker limit per client; avoided holding the shared state lock while constructing providers. The limit applies only while the timeout feature is enabled.
- Gated stream opening on text or tool-call content and close the iterator when the relay closes. Once content starts, no automatic failover or mid-stream deadline exists.
- Bound the unauthenticated server to loopback by default; removed wildcard CORS; added JSON type/size validation; moved initial stream opening before HTTP headers; forwarded additional common chat options and retained available provider response fields.
- Removed a hard-coded Liquid browser session from the current tree; require an explicit user session and opt in to the adapter. Removed DeepAI's embedded default key. **Historical Git commits and copies are unaffected: revoke any real exposed credentials with the relevant service.**
- Made the public-node `OllamaSwarm` opt-in: it can discover third-party servers and use plaintext HTTP.
- Enabled default certificate/hostname verification for HTTPS proxies; stripped common authentication headers on cross-origin redirects and rejected HTTPS-to-HTTP redirects; forwarded `trust_env` through both HTTP session facades.
- Replaced cache writes with atomic replacement and a process-wide lock, fixed optional tool-parameter serialization, and stopped static catalogue/routing enumeration from instantiating providers.

## Remaining limitations and follow-up

1. **No proof of live operation.** Each adapter needs protocol-specific offline tests and separately authorized live checks. Model IDs, upstream contracts, authentication and rate limits change.
2. **Cancellation is not guaranteed.** A timed-out provider may continue work, hold resources or complete side effects. Once all 32 worker slots are occupied, new timed attempts fail until workers finish. Streaming after the opening chunk is not supervised.
3. **Concurrency is adapter-specific.** A client shares provider objects. Some adapters maintain sessions or module-global state and have not been established thread-safe. Use separate clients or external synchronization.
4. **Privacy is adapter-specific.** Automatic failover can send a request to multiple vendors. Opt-in swarm nodes can receive plaintext prompts. Some inherited adapters use site-internal APIs and browser automation. Verify provider terms, ownership and trust before use.
5. **Proxies need individual verification.** Accepting a `proxies` argument does not prove an adapter routes every HTTP and browser request through it. The built-in compatibility cookie jar/redirect behavior and optional browser engines need further security review. Do not rely on proxy isolation without integration testing.
6. **Provider-reported metadata is not authoritative.** Some adapters alias model IDs, emulate streaming or tool calls, estimate usage, or normalize unstructured provider output. The server implements only a subset of OpenAI's API.
7. **The server is not a production gateway.** It has no auth, TLS, persistence, centralized rate limits, strict request schema, client-wide cancellation or distributed supervision. Protect it externally; error trails can contain upstream text and must be treated as sensitive.
8. **Provider code still contains service-specific constants.** For example, GptFree uses a Firebase web API identifier for anonymous signup. Whether it remains valid and appropriately restricted is an upstream configuration question; do not assume every literal is a secret or safe.
9. **Model cache locking is per process.** Atomic writes avoid partial files, but simultaneous separate processes can still overwrite one another's updates.
10. **Packaging and compatibility need verification.** Test installation, CLI entry points, Python 3.10–3.13, optional `primp` and browser dependencies on supported platforms before release.

See [FILE_INVENTORY.md](FILE_INVENTORY.md) for the static file inventory and [TESTING.md](TESTING.md) for the existing offline testing approach.

# Architecture

This guide explains how a request moves through DevsLLM, how a provider is selected, and what happens when a request fails.

## 1. Layer map

```text
Your application / CLI / HTTP client
                │
                ▼
        Client.chat.completions
                │
                ├── Plan eligible candidates
                ├── Try each candidate within the attempt budget
                ├── Record failures and rank future candidates
                └── Return a response or a failure trail
                │
                ▼
       Provider-specific adapter
                │
                ├── HTTP / streaming transport
                └── Browser transport, where required
                │
                ▼
        Third-party provider
```

| Layer | Main location | Responsibility |
| :--- | :--- | :--- |
| Python interface | `devsllm/client.py` | Request planning, attempt supervision, failover and instance caching. |
| CLI and server | `devsllm/cli.py`, `devsllm/api/` | User-facing commands and the local HTTP/SSE interface. |
| Providers | `devsllm/providers/` | Translate chat calls into provider-specific requests and responses. |
| Networking | `devsllm/net/` | HTTP, proxies and browser-related transports. |
| Supporting modules | `catalog.py`, `streams.py`, `discovery.py`, `identity/` | Model inventory, stream helpers, discovery and client identity. |

Provider behavior differs: a common interface does not mean that every adapter implements every OpenAI option or returns identical metadata.

## 2. Request lifecycle

Consider a non-streaming request:

```python
from devsllm import Client

client = Client(attempts=3, timeout=25)
reply = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello"}],
)
```

The client performs these steps:

1. **Validate input.** The model must be a string and messages must be a sequence of dictionaries.
2. **Plan candidates.** `_plan()` uses the model, pinned provider, exclusions and auth/policy flag to create a candidate list. Class-declared model IDs are consulted without starting provider sessions.
3. **Set the budget.** The per-call `attempts` value, if supplied, overrides the client default. The client tries no more than that many candidates.
4. **Create or reuse a provider instance.** `_instance()` selects provider-scoped credentials and caches an instance for the provider/key pair.
5. **Run an attempt.** `_guarded()` waits for the provider up to the configured timeout. The provider receives the messages, resolved model and applicable options.
6. **Check the result.** A completion is usable when the first choice has non-whitespace text or tool calls. An exception, timeout or empty response is treated as a failed attempt.
7. **Return or continue.** On success the response is returned. On failure the client records the reason, updates the scoreboard and tries the next candidate.
8. **Report exhaustion.** If no candidate succeeds, `NoProviderAvailable` is raised. Its `trail` contains the recorded attempt descriptions.

The content check does **not** prove an answer is correct. In particular, non-empty text containing an upstream error may still look like a successful answer if an adapter does not raise it as an exception.

## 3. Addressing

| Request | Planning behavior |
| :--- | :--- |
| `model="auto"` | Eligible providers are ranked. Each receives its first declared model, or `auto` when none is declared. |
| `model="Provider/model-id"` | A recognized provider prefix pins that provider and removes the prefix. |
| `provider="Provider"` | Explicitly pins the provider; `model="auto"` uses its first declared model if available. |
| Bare model ID | Exact matches are preferred, then substring matches, then close fuzzy matches; unknown IDs may be tried against up to two candidates. |

For exact and substring matches, other eligible providers may follow the preferred matches in the chain. A substring match uses a declared matching ID for each matching provider. Fuzzy matching can choose a different model ID; use a full provider/model and verify the adapter when the precise model matters.

Exclusions and `drop_auth_providers` apply to pins too. If an explicit `provider=` is unknown or excluded, the client does not silently choose a different provider. A pinned provider has no provider-level failover.

## 4. Failover and the scoreboard

The client keeps a failure count per provider **inside each `Client` instance**:

- A failure increments the provider's count.
- A success clears that provider's count.
- Candidates are shuffled and then sorted by failure count, so equal scores can appear in a different order.

This is a ranking mechanism, not a circuit breaker. It has no timed cooldown, persistence across processes or guarantee that a previously failed provider will be retried immediately. With a small attempt budget, providers at the end of the list may not be tried.

## 5. Timeouts and resource limits

For timed attempts, the client starts a daemon worker and waits up to `timeout` seconds. Each client allows up to 32 outstanding timed workers. If that limit is reached, further timed attempts fail until slots become available.

A timeout **does not cancel** provider code. The worker can continue holding sockets, performing network calls or producing side effects until it returns. `timeout=None` or a non-positive timeout disables this supervision and the worker-slot limit. Provider construction occurs outside the client state lock so a stuck constructor does not hold that lock indefinitely.

Attempt timeouts are per candidate, not a single end-to-end deadline. Other work, such as planning, contributes to overall latency.

## 6. Streaming

Streaming requires a different failure boundary:

1. The client opens the provider stream and pulls up to eight initial chunks.
2. Chunks without text or tool-call content are skipped while looking for a usable first chunk.
3. If opening fails or no usable chunk arrives within that lookahead, the client can try another candidate.
4. After the first usable chunk, the client returns an iterator that relays subsequent chunks.
5. A later error propagates to the caller; the client does not switch providers mid-answer.

The attempt deadline covers opening and the first usable chunk, **not** the rest of iteration. A provider may also emulate streaming by delivering content in larger pieces rather than true token-by-token output.

## 7. Credentials, proxies and privacy

- `api_keys={"Provider": "..."}` maps a key to a provider name. It takes precedence over the generic `api_key`.
- A generic `api_key` is passed only when the request explicitly pins a single provider. It is not automatically forwarded across the candidate pool.
- `proxies` is passed only to constructors that explicitly accept it, and known unsupported handling is rejected. An accepted argument does not prove that every HTTP or browser request uses the proxy; verify the adapter before relying on it.
- Automatic failover can send the same messages to multiple third-party services. Do not send sensitive data without reviewing their privacy and retention policies.

Some providers need a key, a browser or another form of configuration. `required_auth` is also used as a policy opt-in flag; it does not always mean an API key is the only requirement.

## 8. Concurrency and server behavior

A `Client` shares its provider instances and scoreboard across its calls. The instance cache and scoreboard updates use a lock, but individual provider sessions and adapter-level state are not all verified thread-safe. Use separate clients or external synchronization if your workload requires it.

The local HTTP server shares a client across request threads. It provides a subset of the OpenAI chat API and listens on loopback by default. It has no built-in authentication or TLS. See the [server guide](SERVER.md) before exposing it remotely.

## 9. Where to make a change

| Goal | Start here |
| :--- | :--- |
| Adjust selection policy | `Client._plan()` in `devsllm/client.py` |
| Change supervision or scoring | `Client._guarded()`, `_note()` and `_rank()` |
| Add an adapter | `devsllm/providers/` and its package exports; see [Providers](PROVIDERS.md) |
| Add a CLI command | `devsllm/cli.py` |
| Change the HTTP interface | `devsllm/api/` |
| Inspect declared models | `devsllm/catalog.py` |

Continue with the [API reference](API.md), [usage guide](USAGE.md), or [reliability review](RELIABILITY.md).

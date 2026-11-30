# DevsLLM

DevsLLM is a Python library, command-line tool and small HTTP server that routes text-chat requests to third-party provider adapters through an OpenAI-shaped interface. It can try another provider when an attempt fails or returns an empty response.

**Reliability note:** third-party endpoints, model IDs, browser requirements, credentials and rate limits can change. A listed provider is a routing candidate, not a verified working service. This project does not guarantee that every provider works or that every OpenAI feature is supported. See [reliability and limitations](#reliability-and-limitations).

## Requirements

- Python 3.10 or newer and pip.
- Internet access for actual provider calls.
- Some providers require their own API key; browser-backed providers may require a browser or the optional `agent-browser` CLI.
- Windows, macOS or Linux: browser and optional native dependency availability can differ by platform.

## Installation

Extract the supplied project archive, open a terminal in the extracted `devsllm-project` directory, then create and activate a virtual environment. These changes are local until you commit and push them; cloning the GitHub repository will not include them until then.

```bash
cd devsllm-project
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

A normal non-editable local installation is `python -m pip install .`. The package is the top-level `devsllm/` directory; there is no `src/` layout. After changing from an older checkout, reinstall in your environment with `python -m pip install -e .`.

Optional components:

```bash
python -m pip install -e '.[impersonate]'  # optional primp TLS/HTTP fingerprinting
python -m pip install -e '.[dev]'          # development tools, including pytest
npm install -g agent-browser               # only for adapters that need it
python -m pip install -e '.[docs]'          # optional documentation tooling
```

The optional `primp` backend can fall back to a standard-library transport when it is absent, but that fallback is not equivalent to a browser TLS fingerprint and may be blocked by some upstreams. Some browser adapters support Chrome or Lightpanda through `DEVSLLM_BROWSER_ENGINE`; see [provider notes](docs/PROVIDERS.md).

The following commands are useful after installation. They are **instructions**, not a claim that a live provider has been verified:

```bash
devsllm version
devsllm providers
devsllm models
# This sends a real prompt to a third-party service:
devsllm ask "Say hello"
```

## Python usage

```python
from devsllm import Client, NoProviderAvailable

client = Client(attempts=3, timeout=25)
try:
    print(client.ask("Explain Python in one sentence."))
except NoProviderAvailable as exc:
    print("No candidate succeeded:", exc)
    for attempt in exc.trail:
        print("  ", attempt)
```

OpenAI-shaped chat:

```python
response = client.chat.completions.create(
    model="auto",
    messages=[
        {"role": "system", "content": "Be concise."},
        {"role": "user", "content": "What is an API?"},
    ],
    max_tokens=100,
)
print(response.choices[0].message.content)
print("Reported model:", response.model)
```

Streaming:

```python
for chunk in client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Count to three."}],
    stream=True,
):
    print(chunk.choices[0].delta.content or "", end="", flush=True)
print()
```

The client can fail over before the first text or tool-call chunk. Once a stream has begun, later errors propagate to the caller; the attempt timeout does not cover the rest of the stream. Provider capabilities vary, so tool calling, structured output, sampling options and conversation behavior are not guaranteed for every adapter.

## Routing, credentials and privacy

- `model="auto"` ranks eligible providers and selects a declared model for each. `attempts` is the maximum number tried.
- `model="Provider/model-id"` or `provider="Provider"` pins a provider. A pinned request has no provider failover. Exclusions and the authentication filter still apply.
- Bare IDs use exact, substring and fuzzy matching. Fuzzy matching can choose a different ID; pin a full provider/model when the exact model matters.
- `exclude=["PiAI"]` removes candidates. An unknown explicit `provider=` does not silently route elsewhere.
- Auth- or policy-gated adapters are excluded by default. Set `drop_auth_providers=False` and supply credentials explicitly. Not every adapter reads environment variables itself.
- `Liquid` now requires your own `DEVSLLM_LIQUID_COOKIE`. The original source contained a hard-coded session cookie; it was removed from the working tree. If it was a real session, its owner should revoke it; removing it here does not erase prior Git history.
- `OllamaSwarm` is opt-in: its discovery can send prompts to third-party nodes over plaintext HTTP. Do not use it with private data.

For a single explicitly pinned provider:

```python
import os
from devsllm import Client

client = Client(drop_auth_providers=False, api_key=os.environ["OPENROUTER_API_KEY"])
response = client.chat.completions.create(
    provider="OpenRouter", model="your-model-id",
    messages=[{"role": "user", "content": "Hello"}],
)
```

For routing across several key-gated providers, configure keys by provider name so one vendor's credential is not sent to another:

```python
import os
from devsllm import Client

client = Client(
    drop_auth_providers=False,
    api_keys={"OpenRouter": os.environ["OPENROUTER_API_KEY"],
              "Cerebras": os.environ["CEREBRAS_API_KEY"]},
)
```

The generic `api_key=` is used only for an explicitly pinned provider; it is not forwarded during automatic multi-provider routing. `api_keys` takes precedence. Credentials should not be committed. A configured `proxies` dictionary is passed only to adapters that explicitly accept it; unsupported adapters fail rather than silently bypass the proxy. Individual adapter support must still be evaluated before relying on a proxy for security.

**Prompts and conversation history are sent to the chosen third-party provider.** With automatic failover, more than one provider may receive the same request. Review provider terms and privacy policies before sending sensitive data. Tool outputs and credentials should also be treated as sensitive.

## CLI and HTTP server

```bash
devsllm ask --stream "Hello"
devsllm chat
devsllm providers --json
devsllm serve --port 8099
# or: devsllm-serve --port 8099
```

The server binds to `127.0.0.1:8099` by default. Endpoints are `/health`, `/v1/models`, and `/v1/chat/completions`; `/` serves a small dashboard. Requests to chat must use `Content-Type: application/json` and a body of at most 1 MiB.

```bash
curl http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Hello"}]}'
```

**The server has no authentication or TLS.** Do not expose it to an untrusted network. If remote access is necessary, protect it with an authenticated TLS reverse proxy and appropriate rate/body limits. Cross-origin browser access is not enabled by default. Explicitly use `--host 0.0.0.0` only in a secured deployment.

The HTTP interface supports a subset of OpenAI chat fields and attempts to preserve provider response fields. Different adapters may support different options; it is not a drop-in replacement for every OpenAI endpoint or SDK feature. See [server documentation](docs/SERVER.md).

## Repository layout

```text
devsllm/                  # Python package at repository root
  client.py               # routing, failover, timeouts and client API
  catalog.py              # provider/model inventory
  cli.py                  # command-line interface
  api/                    # HTTP server and dashboard
  providers/              # provider adapters and response types
  net/                    # HTTP, proxy and browser transports
  identity/               # client identity/fingerprint helpers
  streams.py, discovery.py, core.py, ...
docs/                     # architecture and usage documentation
examples/                 # examples (make external requests when run)
tests/                    # offline regression checks
pyproject.toml            # dependencies and packaging
```

## Reliability and limitations

- Provider availability is external and can change; no project can promise 100% success.
- `available()` and `/health` report **configuration eligibility**, not a live health probe.
- Each opening attempt has a caller-side timeout. Timed-out provider code cannot be killed and may continue running in a daemon thread. A per-client cap limits outstanding timed-out attempts; side effects and sockets can persist until the provider returns.
- Provider instances are cached and shared by a client. Individual adapters and their upstream sessions are not all verified as thread-safe; use separate clients or external synchronization where necessary.
- Model discovery may be stale; IDs, capabilities, token counts and completion metadata depend on each adapter. Some adapters emulate functionality or estimate usage.
- Browser-backed adapters and third-party services can fail because of missing dependencies, network policy, rate limits, challenge pages or upstream changes.
- The server lacks authentication, TLS, distributed rate limits and full OpenAI compatibility. It is a convenience server, not a hardened production gateway.
- Offline tests cannot prove live provider availability. For this restructuring, tests and live requests were deliberately **not run**, as requested.

For details, see [API](docs/API.md), [architecture](docs/ARCHITECTURE.md), [providers](docs/PROVIDERS.md), [CLI](docs/CLI.md), [server](docs/SERVER.md), [testing](docs/TESTING.md), [reliability review](docs/RELIABILITY.md), and [troubleshooting](docs/TROUBLESHOOTING.md).

## License

Apache-2.0. Provider adapters derive in part from the Apache-2.0 `llm4free` project; see [LICENSE](LICENSE).

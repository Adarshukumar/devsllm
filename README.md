<p align="center">
  <img src="docs/assets/devsllm-banner.svg" alt="DevsLLM — one interface for text chat across providers" width="100%">
</p>

<h1 align="center">DevsLLM</h1>

<p align="center">
  <strong>One interface for text chat across providers.</strong><br>
  Route requests, handle failover, and build with a familiar Python API.
</p>

<p align="center">
  Python 3.10+ &nbsp; · &nbsp; OpenAI-shaped chat API &nbsp; · &nbsp; Apache-2.0
</p>

<p align="center">
  <a href="#get-started">Get started</a> &nbsp; · &nbsp;
  <a href="#use-with-python">Python examples</a> &nbsp; · &nbsp;
  <a href="#cli-and-local-server">CLI &amp; server</a> &nbsp; · &nbsp;
  <a href="#documentation">Documentation</a>
</p>

---

> **Before you begin:** Provider availability can change. Listings describe configured candidates, not live health checks. Requests are sent to third-party services; review [reliability and privacy](#reliability-and-privacy) before sending sensitive data.

## What can you do?

| | Feature | Description |
| :---: | :--- | :--- |
| 💬 | **Chat** | Ask a question with `Client().ask()` or use an OpenAI-shaped chat call. |
| 🔀 | **Fail over** | Try another eligible provider when an attempt fails or is empty. |
| ⚡ | **Stream** | Read response chunks as they arrive. |
| 🎯 | **Choose** | Let DevsLLM select a provider or pin one yourself. |
| 🖥️ | **Run locally** | Use the CLI or expose a subset of the chat API on your machine. |

## The goal

DevsLLM brings provider selection and text-chat calls behind one consistent interface. You can start with a single prompt, choose a specific provider when needed, and use the same project from Python, the terminal, or a local HTTP client.

## How it works

```text
Your prompt → Client → eligible provider candidates → response
                             │
                             └─ on an opening failure: try the next candidate
```

1. **Plan:** The client selects candidates based on your model, exclusions, and authentication settings.
2. **Try:** It calls each candidate up to the configured attempt limit. Failed providers are recorded and ranked lower in later calls.
3. **Return:** The first usable response is returned. If none succeeds, `NoProviderAvailable` includes an attempt trail.

For streaming, failover applies only before the first text or tool-call chunk; after that, the caller handles any stream error. [Explore the request flow →](docs/ARCHITECTURE.md#2-request-lifecycle)

## Get started

Once a release has been successfully published to PyPI, install it with:

```bash
python -m pip install devsllm
```

The steps below show how to install the project from source. Until publication is complete, use the source or prepared wheel instead of the PyPI command.

### 1. Open the project

Choose how you want to get the project:

**Option A — clone the published repository**

```bash
git clone https://github.com/Adarshukumar/devsllm.git
cd devsllm
```

**Option B — use the supplied ZIP**

Extract the ZIP and open its folder in a terminal:

```bash
cd devsllm-project
```

A clone contains the version currently published on GitHub; the ZIP contains this workspace version. In this workspace version, the Python package lives at the project root as `devsllm/`—there is no `src/` folder.

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it for your operating system:

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

### 3. Install the project

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

For a regular, non-editable local installation, use `python -m pip install .` instead. Reinstall after switching from the old `src/` layout.

### 4. Check your installation

```bash
devsllm version
devsllm providers
```

The first command displays the installed version. The second lists providers eligible under the current configuration; it does **not** check whether they are online.

### 5. Send your first prompt

```bash
devsllm ask "Explain an API in one sentence."
```

This command sends a real request to a third-party service. Results depend on network access and provider availability. If it fails, see [troubleshooting](docs/TROUBLESHOOTING.md).

**Need a more detailed walkthrough?** → [Getting started guide](docs/GETTING_STARTED.md)

## Use with Python

### 💬 Ask a question

Create a file named `hello.py` in the project folder:

```python
from devsllm import Client, NoProviderAvailable

client = Client(attempts=3, timeout=25)

try:
    answer = client.ask("What is an API?")
    print(answer)
except NoProviderAvailable as error:
    print("No provider succeeded:", error)
    for attempt in error.trail:
        print(" -", attempt)
```

Run it from your activated environment:

```bash
python hello.py
```

### 🧩 Use the chat interface

```python
from devsllm import Client

client = Client()
response = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "What is an API?"}],
    max_tokens=100,
)

print(response.choices[0].message.content)
```

### ⚡ Stream a response

```python
from devsllm import Client

client = Client()
stream = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Count to three."}],
    stream=True,
)

for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="", flush=True)
print()
```

Failover can occur before the first text or tool-call chunk. Once the stream starts, later errors propagate to the caller; the per-attempt timeout does not cover the rest of the stream.

## Choose a provider

| Goal | Example | Behavior |
| :--- | :--- | :--- |
| Let the client choose | `model="auto"` | Tries eligible providers up to the attempt budget. |
| Pin a provider | `provider="OpenRouter"` | Uses that provider only, if eligible. |
| Pin a provider and model | `model="Provider/model-id"` | Uses the specified provider/model without provider failover. |
| Exclude a provider | `exclude=["PiAI"]` | Removes it from the candidate pool. |

Bare model IDs can be matched by substring or fuzzy search, which may select a different ID. For exact behavior, use a full provider/model and check the adapter's documentation. Unknown explicit provider names do not fall back to another provider.

Some providers need credentials or browser dependencies. Auth- and policy-gated providers are excluded by default. See [using providers and API keys](docs/USAGE.md#3-use-an-api-key) for a step-by-step example.

## CLI and local server

### CLI

```bash
devsllm ask --stream "Hello"
devsllm chat
devsllm models
```

[CLI guide →](docs/CLI.md)

### Local HTTP server

Start the server:

```bash
devsllm serve --port 8099
```

Then, in a **second terminal**, send a request:

```bash
curl http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Hello"}]}'
```

The server defaults to `127.0.0.1:8099` and implements a subset of the OpenAI chat API. Requests must use JSON and be no larger than 1 MiB.

> **Security:** The server has no authentication or TLS. Do not expose it to an untrusted network; use an authenticated TLS reverse proxy and appropriate limits for remote access. Cross-origin browser access is not enabled by default. [Server guide →](docs/SERVER.md)

## Reliability and privacy

- **Provider status:** `available()` and `/health` show configuration eligibility, not a live health check. Upstream services and model IDs can change.
- **Your data:** Prompts and history leave your machine. With automatic failover, more than one provider may receive the same request. Review provider policies before sending sensitive data.
- **Timeouts:** A timed-out provider may continue running; the timeout limits the caller's wait, not the provider's work. A per-client cap limits outstanding timed attempts.
- **Compatibility:** Provider instances may be shared by a client, but not all adapters have been verified thread-safe. Model IDs, usage counts, streaming, tool calling, and other options vary by provider.
- **Proxy settings:** An adapter accepting `proxies` does not prove all its HTTP and browser traffic uses the proxy. Verify the adapter before relying on it for security.
- **Opt-in providers:** Liquid needs your own `DEVSLLM_LIQUID_COOKIE`; a previously hard-coded session was removed from the current tree but may remain in Git history. If real, its owner should revoke it. OllamaSwarm can send prompts to third-party nodes over plaintext HTTP; do not use it with private data.

[Read the full reliability review →](docs/RELIABILITY.md)

## Project structure

```text
.
├── devsllm/          Python package at the repository root
│   ├── client.py     Routing, failover, and client API
│   ├── catalog.py    Provider and model inventory
│   ├── cli.py        Command-line interface
│   ├── api/          HTTP server and dashboard
│   ├── providers/    Provider adapters
│   ├── net/          HTTP, proxy, and browser transports
│   └── identity/     Identity and fingerprint helpers
├── docs/             Guides and references
├── examples/         Examples that make external requests
├── tests/            Offline regression checks
└── pyproject.toml    Packaging and dependencies
```

## Documentation

| Guide | When to read it |
| :--- | :--- |
| [Getting started](docs/GETTING_STARTED.md) | Install and make your first request, step by step. |
| [Using DevsLLM](docs/USAGE.md) | Choose models, add API keys, and stream responses. |
| [API reference](docs/API.md) | Check client options, methods, and errors. |
| [CLI guide](docs/CLI.md) | Use the terminal commands. |
| [Server guide](docs/SERVER.md) | Run and protect the local HTTP server. |
| [Providers](docs/PROVIDERS.md) | Read adapter and provider-specific notes. |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Diagnose common problems. |
| [Reliability review](docs/RELIABILITY.md) | Understand remaining risks and limitations. |
| [Release guide](docs/RELEASING.md) | Connect GitHub to PyPI and publish version tags. |
| [Documentation home](docs/README.md) | Browse all guides and architecture notes. |

---

**License:** [Apache-2.0](LICENSE) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

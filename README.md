# DevsLLM

> **38 text providers. One interface. Honest failover.**
> Maintained by [Adarshukumar](https://github.com/Adarshukumar/).
> `pip install -e .` → `devsllm ask "hello"` → an answer, from whichever provider actually works.

DevsLLM is a Python library that puts every free / key-gated chat provider behind a
single OpenAI-shaped call, then does the boring, failure-prone work for you:
picking one, detecting the empty response you *thought* was an answer, timing out
the provider that hangs, and quietly moving on to the next candidate.

**Text only, by design.** No image models, no speech, no AI-search wrapper — the
surface is `chat.completions`, the catalogue, the CLI and the HTTP server.

```python
from devsllm import Client

client = Client()                                    # 24 providers ready, no keys needed
print(client.ask("Reply with exactly: DEVS OK"))      # DEVS OK
```

---

## Contents

| | |
|---|---|
| **1** | [Why this exists](#1-why-this-exists) |
| **2** | [Install](#2-install) |
| **3** | [Quickstart](#3-quickstart) |
| **4** | [The three layers](#4-the-three-layers) |
| **5** | [Failover that tells the truth](#5-failover-that-tells-the-truth) |
| **6** | [CLI](#6-cli) |
| **7** | [HTTP server](#7-http-server) |
| **8** | [Provider catalogue](#8-provider-catalogue) |
| **9** | [Repository layout](#9-repository-layout) |
| **10** | [Documentation](#10-documentation) |
| **11** | [Limits & honesty](#11-limits--honesty) |

---

## 1. Why this exists

Free LLM endpoints are unreliable in a very specific way: they *succeed* and return
nothing. An HTTP 200 with an empty `content`, a stream that opens and never emits a
token, a page that answers in HTML, a provider that hangs for two minutes because a
browser session never came up.

A naive wrapper fails in the same place every time. DevsLLM is built around the
opposite assumption:

| failure mode | what most wrappers do | what DevsLLM does |
|---|---|---|
| provider raises | crash | fail over, record the trail |
| provider returns `""` | hand you the empty string | treat as failure, fail over |
| provider hangs | freeze for minutes | hard per-attempt deadline, fail over |
| stream dies before first token | yield an empty generator | fail over before returning the generator |
| same broken provider every call | hit it again | demote it for the rest of the session |

Everything else — the 38 provider adapters, the model catalogue, the CLI, the
OpenAI-compatible server — exists to make that behaviour usable.

---

## 2. Install

```bash
cd devsllm
python -m pip install -e .            # library + `devsllm` and `devsllm-serve`
python -m pip install -e ".[dev]"     # + pytest
```

Python **3.10+**. Nothing else is required to chat: the HTTP server is stdlib-only
(`http.server`), no FastAPI, no uvicorn, no Node.

Verify:

```bash
devsllm version                 # devsllm 1.0.0
devsllm providers               # 24/38 providers ready
devsllm ask "Reply with exactly: DEVS OK"
```

---

## 3. Quickstart

### One-shot

```python
from devsllm import Client

client = Client()                       # attempts=5, timeout=25s per attempt
print(client.ask("one word: ocean"))
```

### OpenAI shape

```python
reply = client.chat.completions.create(
    model="auto",
    messages=[
        {"role": "system", "content": "be terse"},
        {"role": "user", "content": "define entropy"},
    ],
    max_tokens=120,
    temperature=0.2,
)
print(reply.choices[0].message.content, reply.model)
```

### Streaming

```python
for chunk in client.chat.completions.create(
    model="auto", stream=True,
    messages=[{"role": "user", "content": "count 1 to 3"}],
):
    print(chunk.choices[0].delta.content or "", end="")
```

### Pinning, excluding, discovering

```python
client.chat.completions.create(model="Venice/deepseek-v4-flash", messages=[...])  # pinned
client.chat.completions.create(model="auto", provider="IBM", messages=[...])      # override
client.chat.completions.create(model="auto", exclude=["PiAI"], messages=[...])    # shrink pool

client.available()   # ['AIForg', 'AllenAI', ...]        routable right now
client.models()      # {'Gemini': ['gemini-3.6-flash', ...], ...}   509 ids
client.inventory()   # [{'provider', 'routable', 'requires_key', 'models'}, ...]
```

---

## 4. The three layers

```
┌──────────────────────────────────────────────────────────────────────┐
│  surfaces       devsllm (CLI)      devsllm-serve (HTTP + dashboard)    │
├──────────────────────────────────────────────────────────────────────┤
│  client         Client → _plan()  →  candidates  →  failover loop     │
│                 scoreboard · deadline · stream gate                   │
├──────────────────────────────────────────────────────────────────────┤
│  providers      38 adapters, one shape (chat.completions.create)      │
│                 providers/Auth/* = key-gated                          │
├──────────────────────────────────────────────────────────────────────┤
│  support        catalog · core · errors · streams · toolkit · net      │
│                 identity (AgentSmith UA/fingerprints)                 │
└──────────────────────────────────────────────────────────────────────┘
```

Each layer is replaceable: use `Client` and ignore the rest, or import a single
provider class and drive it directly. Deep dive → [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 5. Failover that tells the truth

```python
from devsllm import Client, NoProviderAvailable

try:
    Client(attempts=2).ask("hi")
except NoProviderAvailable as exc:
    print(exc)          # PiAI: FailedToGenerateResponseError: ...; DeepInfra: OSError: ...
    print(exc.trail)    # ['PiAI: ...', 'DeepInfra: ...']  one line per attempt
```

Four properties, each covered by a test in this repo:

1. **Empty is failure.** A completion with no text is never returned.
2. **Deadlines are real.** Each attempt runs against `timeout` (default 25 s); the
   abandoned worker is a daemon thread, so it cannot block interpreter exit.
3. **Streams open honestly.** Role-only opener chunks are skipped; a stream must
   produce real content before the generator is handed back.
4. **Failures are remembered.** A provider that just failed ranks last on your next
   call — later calls get faster, not slower.

---

## 6. CLI

```bash
devsllm ask "why is the sky blue"             # single shot
devsllm ask --stream "count to 5"             # tokens as they arrive
devsllm ask -m Gemini/gemini-3.6-flash "hi"   # pin provider/model
devsllm ask --json "hi"                       # raw response object
devsllm chat                                  # multi-turn REPL
devsllm models                                # every model id, grouped by provider
devsllm providers                             # ready / needs-key inventory
devsllm serve --port 8099                     # HTTP server
devsllm version
```

Common flags: `-m/--model`, `-a/--attempts` (5), `--timeout` (25 s),
`--debug`, `--all-providers`. Full reference → [`docs/CLI.md`](docs/CLI.md).

---

## 7. HTTP server

```bash
devsllm-serve --port 8099        # or: devsllm serve --port 8099
```

| route | purpose |
|---|---|
| `GET /` | live dashboard — provider count, model count, streaming playground |
| `GET /health` | `{"status","version","providers_ready","providers_total","models"}` |
| `GET /v1/models` | OpenAI model list, ids are `Provider/model` |
| `POST /v1/chat/completions` | OpenAI chat completion; `"stream": true` → SSE |

```python
from openai import OpenAI

oa = OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")
print(oa.chat.completions.create(
    model="auto", messages=[{"role": "user", "content": "hi"}]
).choices[0].message.content)
```

Details, wire formats and deployment notes → [`docs/SERVER.md`](docs/SERVER.md).

---

## 8. Provider catalogue

**24 ready without a key** (numbers = declared model ids, 160 total):

| provider | models | provider | models | provider | models |
|---|--:|---|--:|---|--:|
| AIForg | 1 | AkashGPT | 2 | AllenAI | 22 |
| AskMeAI | 1 | ChatBotChatApp | 6 | ChatGPT | 10 |
| ChatJimmy | 1 | DeepInfra | 4 | Gemini | 10 |
| GptFree | 1 | IBM | 3 | K2Think | 1 |
| Liquid | 25 | Miklium | 5 | Netwrck | 3 |
| NoteGPT | 4 | OllamaSwarm | 1 | PiAI | 1 |
| RewindAI | 12 | Toolbaz | 17 | TypliAI | 22 |
| Venice | 6 | WiseCat | 1 | Zai | 1 |

**14 key-gated** (349 more ids), off by default:
AI4Chat · Cerebras · DeepAI · Groq · HuggingFace · Nvidia · OpenRouter ·
Sambanova · TextPollinations · TogetherAI · TwoAI · UncensoredChat · Upstage · Zenmux

Enable with `Client(drop_auth_providers=False)` (CLI: `--all-providers`).
Per-provider notes and the add-a-provider recipe → [`docs/PROVIDERS.md`](docs/PROVIDERS.md).

---

## 9. Repository layout

```
devsllm/
├── src/devsllm/
│   ├── client.py        Client · chat.completions · planning · failover · deadlines
│   ├── catalog.py       model catalogue + fuzzy model lookup
│   ├── core.py          provider base classes and shared response types
│   ├── errors.py        exception hierarchy
│   ├── streams.py       streaming sanitation/parsing helpers
│   ├── toolkit.py       shared utilities (printing, tokens, timing)
│   ├── helpers.py       generic helpers
│   ├── prompts.py       prompt templates
│   ├── discovery.py     live model discovery
│   ├── cli.py           `devsllm`
│   ├── api/             `devsllm-serve` — OpenAI-compatible HTTP + dashboard
│   ├── providers/       38 adapters (+ Auth/ key-gated, README.md)
│   ├── identity/        AgentSmith — user-agent / fingerprint generation
│   └── net/             HTTP transport, proxies, CDP/stealth backends
├── docs/                deep documentation (index: docs/README.md)
│   ├── README.md · ARCHITECTURE.md · API.md · PROVIDERS.md
│   ├── CLI.md · SERVER.md · RECIPES.md
│   └── DESIGN.md · TESTING.md · TROUBLESHOOTING.md
├── examples/            quickstart.py, serve_and_query.py
├── tests/               30 offline tests
├── pyproject.toml · mkdocs.yml
├── CHANGELOG.md · CONTRIBUTING.md · LICENSE
└── README.md
```

---

## 10. Documentation

| file | what you get |
|---|---|
| [`docs/README.md`](docs/README.md) | docs index — what to read for which goal, plus reading paths |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | layer-by-layer internals, request lifecycle, failover state machine, extension points |
| [`docs/API.md`](docs/API.md) | complete reference: `Client`, `Completions`, `Catalog`, errors, response objects |
| [`docs/PROVIDERS.md`](docs/PROVIDERS.md) | catalogue, auth matrix, adding a provider, protocol quirks |
| [`docs/CLI.md`](docs/CLI.md) | every command, flag, exit code, sample output |
| [`docs/SERVER.md`](docs/SERVER.md) | endpoints, SSE framing, OpenAI SDK usage, deployment |
| [`docs/DESIGN.md`](docs/DESIGN.md) | why text-only, why a scoreboard, why daemon threads, trade-offs |
| [`docs/TESTING.md`](docs/TESTING.md) | how the offline suite fakes providers and what each test pins down |
| [`docs/RECIPES.md`](docs/RECIPES.md) | 12 copy-paste patterns: resilient batches, pinning, streaming, health probes |
| [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) | symptom → cause → fix |

---

## 11. Limits & honesty

* **Key-gated providers stay off** unless you opt in and supply a key — 14 of 38.
* **Browser-driven providers** (AkashGPT, PiAI, DeepInfra, some key-gated ones)
  need the optional `agent-browser` CLI; without it they fail over cleanly instead
  of being pretend-capable.
* **Pinning disables failover by design** — `model="Gemini/x"` means *that*
  provider, and if it's down the call fails with a trail.
* **Provider behaviour changes without notice.** These are third-party endpoints;
  the catalogue is what providers *declare*, not a guarantee of live availability.
* **No media, no search, no agents.** If you need those, they belong in another
  package; this one stays small enough to audit.

---

## Author

**Adarshukumar** — <https://github.com/Adarshukumar/>

Issues, provider fixes and pull requests are welcome; see
[`CONTRIBUTING.md`](CONTRIBUTING.md) for scope and style.

## License

Apache-2.0. Provider adapters derive from the Apache-2.0 `llm4free` project and keep
their original terms; the client, catalogue, CLI, server and documentation are
Adarshukumar's own work.

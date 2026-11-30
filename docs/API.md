# API reference

Everything you can import from `devsllm`, in the order you are likely to need it.

```python
from devsllm import Client, Catalog, model, Tool, AgentSmith
from devsllm import ProviderError, NoProviderAvailable
from devsllm import ChatCompletion, ChatCompletionChunk      # response types
```

---

## `Client`

```python
Client(
    provider=None,              # Type[OpenAICompatibleProvider] — force a class
    model="auto",               # default model used by ask()
    api_key=None,               # used only for a single explicitly pinned provider
    api_keys=None,              # mapping: provider name -> credential
    proxies=None,               # passed only to adapters explicitly accepting proxies
    exclude=None,               # iterable of provider names to never route to
    drop_auth_providers=True,   # skip auth/policy-gated providers
    attempts=5,                 # failover budget per call
    timeout=25.0,               # caller wait per attempt (seconds); None disables
    print_provider_info=False,  # print which provider served each call
)
```

### Methods

| method | returns | notes |
|---|---|---|
| `client.ask(prompt, model=None, **kwargs)` | `str` | one-shot convenience wrapper |
| `client.chat.completions.create(...)` | `ChatCompletion` or generator | the main path |
| `client.available()` | `list[str]` | providers this client may route to |
| `client.get_chat_providers()` | `list[str]` | every provider class discovered |
| `client.models(refresh=False)` | `dict[str, list[str]]` | declared ids per provider |
| `client.inventory()` | `list[dict]` | `provider`, `routable`, `requires_key`, `models` |
| `client.registry` | `dict[str, type]` | copy of the provider registry |

### `client.chat.completions.create(...)`

```python
create(
    *,
    model: str = "auto",
    messages: Sequence[dict],
    stream: bool = False,
    provider: str | None = None,
    exclude: Iterable[str] | None = None,
    attempts: int | None = None,
    **kwargs,                     # max_tokens, temperature, top_p, stop, seed, ...
)
```

* `messages` is the OpenAI list of `{"role", "content"}` dicts (`system`, `user`,
  `assistant`, `tool`).
* `provider=` pins an explicit provider; `exclude=` unions with `Client.exclude` and applies to pins too. Unknown explicit providers do not fall back.
* `attempts=` overrides the client budget for this call only.
* Unknown `**kwargs` are forwarded verbatim — providers that ignore them ignore them.
* With `stream=True` the return value is a **generator** whose first item already
  carries text or tool-call content (or the call raised). Mid-stream failures are not retried.

### Response objects

```python
reply.choices[0].message.content     # str
reply.choices[0].finish_reason       # "stop" | ...
reply.model                          # provider-reported model; may be an alias
reply.usage                          # may be None or contain estimated counts
reply.id, reply.created, reply.object
```

Streaming chunks mirror it:

```python
chunk.choices[0].delta.content       # str | None
chunk.choices[0].delta.role          # "assistant" on the first chunk, usually
```

---

## `Catalog`

```python
from devsllm import model as catalog      # singleton instance

catalog.list()                 # {'Provider': ['id', ...], ...}
catalog.list(refresh=True)     # rebuild declared/provider model inventory
catalog.search("gemini")       # fuzzy search across all ids
catalog.providers()            # provider names present in the catalogue
catalog.count()                # total ids
```

`Catalog` is a cache-friendly view of class-declared model IDs. Refreshing it does not initialize providers or verify that an upstream service is live. Lists can be empty or stale.

---

## Errors

```
RuntimeError
├── ProviderError            one attempt failed (also used for timeouts, empty replies)
└── NoProviderAvailable      every candidate failed
        .trail: list[str]    one line per attempt, in order
```

```python
from devsllm import Client, NoProviderAvailable

try:
    Client(attempts=2).ask("hi")
except NoProviderAvailable as exc:
    print(exc)          # "PiAI: ...; DeepInfra: ..."
    for line in exc.trail:
        print(" -", line)
```

Guidance:

* Catch `NoProviderAvailable` at the boundary of *your* program — it means "nothing
  in the pool could do this", not "your code is wrong".
* `ProviderError` is nearly always an internal signal; you only see it if you call a
  provider directly.
* Invalid usage (missing messages) raises `TypeError`/`ValueError`, not a provider error.

---

## Utilities worth knowing

| import | what it is |
|---|---|
| `devsllm.Tool` | callback wrapper understood by providers that support function calling |
| `devsllm.AgentSmith` | user-agent / fingerprint generator used by browser-driven providers |
| `devsllm.streams` | stream sanitation helpers, including `sanitize_stream` |
| `devsllm.providers.utils` | prompt formatting, response models, and token-count helpers |
| `devsllm.prompts` | prompt templates (`system`, `code`, `summarize`, ...) |
| `devsllm.discovery` | live model discovery helpers |

---

## Environment

| variable | effect |
|---|---|
| `DEVSLLM_DEBUG` | keep the providers' `ic(...)` debug lines (off by default) |
| `DEVSLLM_AGENT_BROWSER` | path to the `agent-browser` binary for browser-backed providers |
| `DEVSLLM_AGENT_BROWSER_NPX` | allow resolving that CLI through `npx` (opt-in) |
| `DEVSLLM_LIQUID_COOKIE` | caller-provided Liquid session cookie; Liquid is opt-in |
| provider-specific keys | pass explicitly through `api_keys` or a pinned `api_key`; adapter environment support varies |

---

## Minimal surface, in one block

```python
from devsllm import Client, NoProviderAvailable

client = Client()

try:
    text = client.ask("summarise: ...")
except NoProviderAvailable as exc:
    text = f"no provider worked: {exc}"
```

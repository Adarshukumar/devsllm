# Using DevsLLM

After [installing DevsLLM](GETTING_STARTED.md), use this guide to choose a model, configure a key, and stream a response.

## 1. Understand automatic routing

```python
from devsllm import Client, NoProviderAvailable

client = Client(attempts=3, timeout=25)

try:
    response = client.chat.completions.create(
        model="auto",
        messages=[{"role": "user", "content": "What is an API?"}],
    )
    print(response.choices[0].message.content)
except NoProviderAvailable as error:
    print("No provider succeeded:", error)
    print("Attempts:", error.trail)
```

With `model="auto"`, the client chooses among eligible providers. It can try another candidate if an attempt fails or returns an empty response. `attempts` sets the maximum number of candidates; `timeout` limits how long the caller waits per opening attempt.

**Remember:** A timeout cannot stop the underlying provider code, which may continue running. Automatic failover can send your request to more than one provider.

## 2. Choose or exclude a provider

### Pin a provider and model

Replace `Provider/model-id` with an actual provider and model from your catalogue:

```python
from devsllm import Client

client = Client()
reply = client.chat.completions.create(
    model="Provider/model-id",  # replace both parts
    messages=[{"role": "user", "content": "Hello"}],
)
print(reply.choices[0].message.content)
```

A pin routes only to that provider if it is eligible. It does not fail over to other providers. Exclusions and the authentication/policy filter apply to pinned providers too.

### Explore the catalogue

```python
from devsllm import Client

client = Client()
print(client.available())  # eligible providers, not a live health check
print(client.models())     # declared model IDs; they may be stale
```

Alternatively, run `devsllm providers` or `devsllm models`. Bare IDs can use substring or fuzzy matching and might resolve to a different ID; use a full provider/model when the exact choice matters.

### Exclude a provider

```python
from devsllm import Client

client = Client(exclude=["PiAI"])
print(client.ask("Hello"))
```

You can also pass `exclude=[...]` to an individual `chat.completions.create()` call. An unknown explicit `provider=` does not route silently to another provider.

## 3. Use an API key

Auth- and policy-gated providers are excluded by default. To use an authenticated provider, opt in and provide the correct key. The example below pins OpenRouter; replace `your-model-id` with a model that provider supports.

### Step A: Set your key in the terminal

**macOS / Linux**

```bash
export OPENROUTER_API_KEY="your-key"
```

**Windows PowerShell**

```powershell
$env:OPENROUTER_API_KEY = "your-key"
```

Use your own credential and do not commit it to the repository.

### Step B: Create the client and make the request

```python
import os
from devsllm import Client, NoProviderAvailable

client = Client(
    drop_auth_providers=False,
    api_key=os.environ["OPENROUTER_API_KEY"],
)

try:
    reply = client.chat.completions.create(
        provider="OpenRouter",   # explicitly pin the provider
        model="your-model-id",   # replace with a supported ID
        messages=[{"role": "user", "content": "Hello"}],
    )
    print(reply.choices[0].message.content)
except NoProviderAvailable as error:
    print("Request failed:", error)
```

The generic `api_key` is sent only for an explicitly pinned provider, not during automatic multi-provider routing. For automatic routing across authenticated providers, pass a mapping instead:

```python
import os
from devsllm import Client

client = Client(
    drop_auth_providers=False,
    api_keys={
        "OpenRouter": os.environ["OPENROUTER_API_KEY"],
        "Cerebras": os.environ["CEREBRAS_API_KEY"],
    },
)
```

`api_keys` takes precedence, and adapter environment-variable support varies. Some policy-gated providers may need configuration other than an API key. See [provider notes](PROVIDERS.md).

## 4. Stream a response

```python
from devsllm import Client, NoProviderAvailable

client = Client()

try:
    stream = client.chat.completions.create(
        model="auto",
        messages=[{"role": "user", "content": "Count to three."}],
        stream=True,
    )
    for chunk in stream:
        print(chunk.choices[0].delta.content or "", end="", flush=True)
    print()
except NoProviderAvailable as error:
    print("No provider could open a stream:", error)
```

The client can fail over before the first text or tool-call chunk. Once output starts, the attempt timeout does not cover later chunks and mid-stream errors can propagate to the caller.

## 5. Run the local server

Start it in one terminal:

```bash
devsllm serve --port 8099
```

In a second terminal, send a JSON request:

```bash
curl http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Hello"}]}'
```

The server binds to loopback by default and supports a subset of the OpenAI chat API. **It has no authentication or TLS.** Do not expose it to an untrusted network. See the [server guide](SERVER.md) for endpoints and deployment cautions.

---

**Need help?** Read [troubleshooting](TROUBLESHOOTING.md), the [API reference](API.md), or the [reliability review](RELIABILITY.md). Provider availability and feature support are not guaranteed.

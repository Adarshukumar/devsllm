# HTTP server

`devsllm-serve` (or `devsllm serve`) exposes the client over an OpenAI-compatible
HTTP API, plus a small dashboard. It is built on `http.server` — **no FastAPI, no
uvicorn, no extra dependency.**

```bash
devsllm-serve --host 0.0.0.0 --port 8099 --attempts 5 --timeout 25
```

```console
[devsllm] listening on http://0.0.0.0:8099  (24/38 providers ready)
```

---

## Endpoints

| method | route | returns |
|---|---|---|
| `GET` | `/` | dashboard (HTML) |
| `GET` | `/health` | `{"status","version","providers_ready","providers_total","models"}` |
| `GET` | `/v1/models` | OpenAI model list; ids are `Provider/model` |
| `POST` | `/v1/chat/completions` | OpenAI chat completion; `"stream": true` → SSE |
| `OPTIONS` | any | CORS preflight (`204`) |

Aliases without the `/v1` prefix also work (`/models`, `/chat/completions`).

---

## `GET /health`

```json
{
  "status": "ok",
  "version": "1.0.0",
  "providers_ready": 24,
  "providers_total": 38,
  "models": 509
}
```

Cheap and cache-backed: the model count is resolved once per process.

---

## `GET /v1/models`

```json
{
  "object": "list",
  "data": [
    {"id": "AI4Chat/gpt-5.2", "object": "model", "created": 1796050271, "owned_by": "AI4Chat"}
  ]
}
```

509 entries across all providers the client knows about.

---

## `POST /v1/chat/completions`

Request (OpenAI shape):

```json
{
  "model": "auto",
  "messages": [{"role": "user", "content": "Reply with exactly: DEVS OK"}],
  "max_tokens": 32,
  "temperature": 0.2,
  "stream": false
}
```

Response:

```json
{
  "id": "chatcmpl-708ab668e6b94e188cac8b56",
  "object": "chat.completion",
  "created": 1796048785,
  "model": "toolbaz-v5",
  "provider": "",
  "choices": [
    {"index": 0, "message": {"role": "assistant", "content": "DEVS OK"}, "finish_reason": "stop"}
  ],
  "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
}
```

Forwarded fields: `max_tokens`, `temperature`, `top_p`, `stop`, `presence_penalty`,
`frequency_penalty`, `seed`. Unknown fields are ignored.

`usage` is zeroed unless the provider reports real token counts — the server does not
fabricate numbers.

### Streaming

```bash
curl -sN -X POST localhost:8099/v1/chat/completions \
  -d '{"model":"auto","stream":true,"messages":[{"role":"user","content":"count 1 to 3"}]}'
```

```text
data: {"id":"chatcmpl-stream","object":"chat.completion.chunk","model":"auto",
       "choices":[{"index":0,"delta":{"content":"1, 2, 3","role":"assistant"},"finish_reason":null}]}

data: [DONE]
```

* `Content-Type: text/event-stream`, `Connection: close`, `X-Accel-Buffering: no`
  (so nginx does not buffer the stream).
* The first frame carries `delta.role = "assistant"`.
* A failure mid-open emits an `{"error": {...}}` frame followed by `[DONE]`.

### Errors

| status | when |
|---:|---|
| `400` | `messages` missing |
| `404` | unknown route |
| `503` | `NoProviderAvailable` — body includes the per-provider `trail` |
| `500` | unexpected exception (never a traceback) |

```json
{"error": {"message": "PiAI: ...; DeepInfra: ...", "trail": ["PiAI: ...", "DeepInfra: ..."]}}
```

---

## Dashboard

`GET /` renders a single self-contained page (inline CSS/JS, no external assets):

* live `providers_ready / providers_total` and model count from `/health`
* a prompt box with streaming output rendered straight from the SSE frames
* links to the JSON endpoints

It works behind a proxy and inside a sandboxed iframe, because nothing is fetched
from a CDN.

---

## Using an OpenAI SDK

```python
from openai import OpenAI

oa = OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")

print(oa.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "hi"}],
).choices[0].message.content)
```

Any tool that speaks the OpenAI chat API — LangChain, LlamaIndex, Continue, custom
scripts — can point at this server. Pinning still works: `model="Venice/deepseek-v4-flash"`.

---

## Running it from Python

```python
from devsllm.api import DevsLLMServer    # same class, scriptable

srv = DevsLLMServer(host="127.0.0.1", port=0, attempts=3)   # port 0 = ephemeral
print(srv.httpd.server_address)                             # ('127.0.0.1', 41234)
srv.serve_forever()                                         # Ctrl-C to stop
```

This is exactly how the server tests run — ephemeral port, fake provider registry.

---

## Deployment notes

* **Bind to `0.0.0.0`** in containers; the process prints nothing until a request
  arrives, which is normal.
* **Threads**: one per request, sharing one `Client`. The failure scoreboard is
  therefore shared — a long-lived server gets faster after the first bad provider.
* **Memory**: provider instances are cached per client; a handful of sessions total.
* **Auth**: the server has none. Put it behind your proxy/ingress, or bind to
  loopback and tunnel.
* **Timeouts**: `--timeout` is per attempt, `--attempts` multiplies it. Worst case
  latency ≈ `attempts × timeout`; the defaults (5 × 25 s) are deliberately
  conservative.

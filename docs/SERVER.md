# HTTP server

`devsllm-serve` and `devsllm serve` expose a subset of the OpenAI chat API using Python's `http.server`.

```bash
devsllm-serve --host 127.0.0.1 --port 8099 --attempts 5 --timeout 25
```

The default bind address is `127.0.0.1`. **There is no authentication or TLS.** Do not expose the server to untrusted users or networks. A remote deployment requires an authenticated TLS reverse proxy, network restrictions and suitable rate/resource limits. Set `--host 0.0.0.0` only when the deployment is protected. No cross-origin browser policy is enabled by default.

## Endpoints

| Method | Route | Meaning |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/health` | Version and configuration-eligible provider/model counts; not an upstream health check |
| GET | `/v1/models` | Declared IDs for providers eligible under server settings |
| POST | `/v1/chat/completions` | Non-streaming chat or SSE stream |

`/models` and `/chat/completions` are aliases. The server's default client excludes providers marked for authentication or policy opt-in. Model lists are cached and may be stale. A provider's presence does not establish availability.

```bash
curl http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Hello"}]}'
```

Use a JSON object, a non-empty list of message objects, and a boolean `stream`; the body limit is 1 MiB. Supported forwarded fields are `max_tokens`, `max_completion_tokens`, `temperature`, `top_p`, `stop`, `presence_penalty`, `frequency_penalty`, `seed`, `tools`, `tool_choice`, and `response_format`. Unknown fields are ignored. Actual functionality varies across adapters; this is not the complete OpenAI API. Provider response fields are retained when the adapter provides serializable response objects.

For `stream: true`, the server opens the upstream stream before sending HTTP headers. Failure before the first content/tool-call chunk yields HTTP 503; after headers have been sent, a stream error is emitted as an SSE error frame. Normal completion ends with `data: [DONE]`. Mid-stream timeouts and failover are not provided. Tool-stream support depends on the provider.

| Status | Meaning |
|---|---|
| 400 | Invalid body, type, size, or missing messages |
| 404 | Unknown route |
| 503 | No provider succeeded; the body includes a failure trail |
| 500 | Unexpected server error |

Example SDK configuration, if the separately installed SDK is available:

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")
reply = client.chat.completions.create(
    model="auto", messages=[{"role": "user", "content": "Hello"}]
)
print(reply.choices[0].message.content)
```

The SDK key here does **not** authenticate the DevsLLM server. The built-in CLI/server currently do not provide per-provider key configuration. Integrate `Client` in your own protected application if you need that functionality.

For Python embedding:

```python
from devsllm.api import DevsLLMServer
server = DevsLLMServer(host="127.0.0.1", port=8099)
server.serve_forever()
```

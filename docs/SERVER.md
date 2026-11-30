# Local HTTP server

The built-in server exposes a **subset** of the OpenAI chat API and a small dashboard. It uses Python's `http.server`; no separate web framework is required.

> **Security first:** The server has no authentication or TLS. Keep it on your own machine unless you protect it with an authenticated TLS reverse proxy, network restrictions, and appropriate rate/resource limits. The default address is `127.0.0.1`.

## Step 1: Start the server

Activate the environment where you installed DevsLLM, then run:

```bash
devsllm serve --port 8099
```

You can also run `devsllm-serve --port 8099`. Leave this terminal open while using the server.

## Step 2: Open the dashboard

Open the following address in your browser:

```text
http://127.0.0.1:8099/
```

The dashboard shows configuration-eligible provider counts and provides a small chat interface. Eligibility is **not** a live provider health check.

## Step 3: Send a request

Open a **second terminal**. The following example uses POSIX shell syntax:

```bash
curl http://127.0.0.1:8099/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","messages":[{"role":"user","content":"Hello"}]}'
```

This sends a real prompt to a third-party provider. The response is JSON if a provider succeeds. If all candidates fail, the server returns an error with the provider failure trail.

## Step 4: Stop the server

Return to the terminal running the server and press `Ctrl+C`.

## Endpoints

| Method | Route | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Dashboard |
| `GET` | `/health` | Service version and configuration-eligible provider/model counts |
| `GET` | `/v1/models` | Declared model IDs for eligible providers |
| `POST` | `/v1/chat/completions` | Chat completions, including SSE streaming |

`/models` and `/chat/completions` are aliases. Model lists are cached and can be stale. The server's default client excludes auth- and policy-gated providers; a listed provider is not guaranteed to work.

## Request and response details

Send a JSON object with a non-empty `messages` array. If provided, `stream` must be a boolean. Set `Content-Type: application/json`; the request body limit is 1 MiB.

Forwarded fields include `max_tokens`, `max_completion_tokens`, `temperature`, `top_p`, `stop`, `presence_penalty`, `frequency_penalty`, `seed`, `tools`, `tool_choice`, and `response_format`. Unknown fields are ignored. Adapter support varies, and the server does not implement every OpenAI endpoint or feature. Available provider response fields are retained when serializable.

For `stream: true`, failure before the first content/tool-call chunk yields HTTP 503. After headers are sent, a streaming error is emitted as an SSE error frame. Normal completion ends with `data: [DONE]`. Mid-stream timeouts and failover are not provided.

| Status | Meaning |
| :--- | :--- |
| `400` | Invalid body, type, size, or missing messages |
| `404` | Unknown route |
| `503` | No provider succeeded; the body includes a failure trail |
| `500` | Unexpected server error |

## Optional: Connect an OpenAI SDK

If you have separately installed the OpenAI Python SDK, point it at the local server:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")
reply = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Hello"}],
)
print(reply.choices[0].message.content)
```

The SDK key above does **not** authenticate the DevsLLM server. The built-in CLI/server do not currently provide per-provider key configuration. For that, use `Client` in your own protected application.

## Deployment and privacy

- The default bind address is loopback. Use `--host 0.0.0.0` only in a protected deployment.
- Cross-origin browser access is not enabled by default.
- Prompts go to third-party providers; failover may send a prompt to more than one provider.
- The built-in server is a convenience interface, not a hardened production gateway.

See the [reliability review](RELIABILITY.md) and [troubleshooting guide](TROUBLESHOOTING.md) before deployment.

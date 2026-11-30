"""OpenAI-compatible HTTP front end for DevsLLM (stdlib only).

    devsllm-serve --port 8099
    devsllm serve --port 8099          # same thing

Endpoints
---------
GET  /                     small live dashboard
GET  /health               {"status": "ok", "providers_ready": n, ...}
GET  /v1/models            OpenAI model-list shape
POST /v1/chat/completions  OpenAI chat shape, ``"stream": true`` supported

Because the wire format is OpenAI's, any OpenAI SDK can point at it:

    from openai import OpenAI
    OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")
"""

from __future__ import annotations

import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional

from ..client import Client, NoProviderAvailable, _models_of
from ..version import __version__

__all__ = ["serve", "main", "DevsLLMServer", "make_handler"]

# No cross-origin access by default. Put authentication and CORS policy in
# a trusted reverse proxy when deploying beyond the local machine.
_CORS: Dict[str, str] = {}
_MAX_BODY_BYTES = 1024 * 1024

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>devsllm</title>
<style>
  :root { color-scheme: dark }
  body { margin:0; font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace;
         background:#0e1116; color:#d7dde6; }
  header { padding:26px 30px 14px; border-bottom:1px solid #1e2530 }
  h1 { margin:0 0 6px; font-size:20px; letter-spacing:.02em }
  h1 span { color:#6ee7a8 }
  .sub { color:#7f8b9c; font-size:13px }
  main { padding:22px 30px 60px; max-width:900px }
  .stats { display:flex; gap:14px; flex-wrap:wrap; margin-bottom:26px }
  .card { background:#141a22; border:1px solid #1e2530; border-radius:10px;
          padding:12px 16px; min-width:120px }
  .num { font-size:22px; color:#6ee7a8 }
  .lbl { font-size:11px; text-transform:uppercase; letter-spacing:.08em; color:#7f8b9c }
  textarea, input { width:100%; box-sizing:border-box; background:#141a22; color:#d7dde6;
          border:1px solid #1e2530; border-radius:8px; padding:10px 12px; font:inherit }
  button { margin-top:10px; background:#6ee7a8; color:#0e1116; border:0; border-radius:8px;
          padding:9px 18px; font:inherit; font-weight:700; cursor:pointer }
  pre { background:#141a22; border:1px solid #1e2530; border-radius:10px; padding:14px;
        white-space:pre-wrap; min-height:60px }
  code { color:#9ecbff }
</style></head><body>
<header>
  <h1>devs<span>llm</span> <span class="sub">__VERSION__ · text providers, one interface</span></h1>
  <div class="sub">POST /v1/chat/completions · GET /v1/models · GET /health</div>
</header>
<main>
  <div class="stats" id="stats"></div>
  <textarea id="prompt" rows="3">Reply with exactly: DEVS OK</textarea>
  <input id="model" value="auto" style="margin-top:8px" />
  <button onclick="go()">send</button>
  <pre id="out">…</pre>
</main>
<script>
async function load(){
  const h = await (await fetch('/health')).json();
  document.getElementById('stats').innerHTML =
    `<div class="card"><div class="num">${h.providers_ready}/${h.providers_total}</div>
       <div class="lbl">providers ready</div></div>
     <div class="card"><div class="num">${h.models}</div>
       <div class="lbl">model ids</div></div>
     <div class="card"><div class="num">${h.version}</div>
       <div class="lbl">version</div></div>`;
}
async function go(){
  const out = document.getElementById('out');
  out.textContent = '';
  const body = JSON.stringify({
    model: document.getElementById('model').value,
    messages: [{role:'user', content: document.getElementById('prompt').value}],
    stream: true
  });
  const res = await fetch('/v1/chat/completions', {method:'POST', headers: {'Content-Type':'application/json'}, body});
  if (!res.ok) { out.textContent = await res.text(); return; }
  const reader = res.body.getReader(), dec = new TextDecoder();
  let buf = '';
  while (true) {
    const {value, done} = await reader.read();
    if (done) break;
    buf += dec.decode(value, {stream:true});
    const lines = buf.split('\\n'); buf = lines.pop();
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const payload = line.slice(6).trim();
      if (payload === '[DONE]') continue;
      try {
        const j = JSON.parse(payload);
        out.textContent += j.choices?.[0]?.delta?.content || '';
      } catch (e) {}
    }
  }
}
load();
</script></body></html>
"""


class _QuietServer(ThreadingHTTPServer):
    """Threaded server that does not dump tracebacks for client disconnects."""

    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):  # noqa: D102 - see class doc
        import sys

        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            return  # the caller hung up (curl --max-time, closed browser tab)
        print(f"[devsllm] {client_address[0]} failed: {type(exc).__name__}: {exc}")


def _now() -> int:
    return int(time.time())


def _completion(model: str, text: str, provider_hint: str = "") -> Dict[str, Any]:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
        "object": "chat.completion",
        "created": _now(),
        "model": model,
        "provider": provider_hint,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def _delta(model: str, text: str, first: bool = False) -> Dict[str, Any]:
    delta: Dict[str, Any] = {"content": text}
    if first:
        delta["role"] = "assistant"
    return {
        "id": "chatcmpl-stream",
        "object": "chat.completion.chunk",
        "created": _now(),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": None}],
    }


def make_handler(client: Client, dashboard: bool = True):
    """Build a request handler bound to one shared ``Client``."""
    cache: Dict[str, Any] = {}

    def table() -> Dict[str, List[str]]:
        """Model ids of the providers *this* client can route to, resolved once."""
        if "models" not in cache:
            cache["models"] = {
                name: models
                for name, cls in client._registry.items()
                if name in client.available() and (models := _models_of(cls))
            }
        return cache["models"]

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "devsllm"

        # -- plumbing ------------------------------------------------------
        def log_message(self, fmt: str, *args: Any) -> None:  # quieter default log
            print(f"[devsllm] {self.address_string()} {fmt % args}")

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for key, value in _CORS.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    self.close_connection = True

        def _json(self, code: int, payload: Any) -> None:
            self._send(code, json.dumps(payload, default=str).encode(), "application/json")

        def _body(self) -> Dict[str, Any]:
            content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                raise ValueError("Content-Type must be application/json")
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError as exc:
                raise ValueError("invalid Content-Length") from exc
            if length < 1 or length > _MAX_BODY_BYTES:
                self.close_connection = True
                raise ValueError("request body must be between 1 byte and 1 MiB")
            try:
                payload = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError) as exc:
                raise ValueError("request body must be valid JSON") from exc
            if not isinstance(payload, dict):
                raise ValueError("request body must be a JSON object")
            return payload

        # -- verbs ---------------------------------------------------------
        def do_OPTIONS(self) -> None:  # noqa: N802
            self._send(204, b"", "text/plain")

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0].rstrip("/") or "/"

            if path == "/":
                if not dashboard:
                    self._json(200, {"service": "devsllm"})
                    return
                page = _PAGE
                self._send(
                    200, page.replace("__VERSION__", __version__).encode(), "text/html; charset=utf-8"
                )
                return

            if path == "/health":
                ready = client.available()
                self._json(
                    200,
                    {
                        "status": "ok",
                        "version": __version__,
                        "providers_ready": len(ready),
                        "providers_total": len(client.registry),
                        "models": sum(len(v) for v in table().values()),
                    },
                )
                return

            if path in ("/v1/models", "/models"):
                data: List[Dict[str, Any]] = []
                for provider, names in sorted(table().items()):
                    for name in names:
                        data.append(
                            {
                                "id": f"{provider}/{name}",
                                "object": "model",
                                "created": _now(),
                                "owned_by": provider,
                            }
                        )
                self._json(200, {"object": "list", "data": data})
                return

            self._json(404, {"error": {"message": f"no route {path}"}})

        def do_HEAD(self) -> None:  # noqa: N802
            self.do_GET()

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0].rstrip("/")
            if path not in ("/v1/chat/completions", "/chat/completions"):
                self._json(404, {"error": {"message": f"no route {path}"}})
                return

            try:
                payload = self._body()
            except ValueError as exc:
                self.close_connection = True
                self._json(400, {"error": {"message": str(exc)}})
                return
            model = payload.get("model") or "auto"
            messages = payload.get("messages") or []
            stream = payload.get("stream", False)
            if not isinstance(model, str):
                self._json(400, {"error": {"message": "model must be a string"}})
                return
            if not isinstance(stream, bool):
                self._json(400, {"error": {"message": "stream must be a boolean"}})
                return
            if not isinstance(messages, list) or not messages or not all(isinstance(m, dict) for m in messages):
                self._json(400, {"error": {"message": "messages must be a non-empty array of objects"}})
                return

            kwargs = {
                key: payload[key]
                for key in ("max_tokens", "temperature", "top_p", "stop", "presence_penalty",
                            "frequency_penalty", "seed", "tools", "tool_choice",
                            "response_format", "max_completion_tokens")
                if payload.get(key) is not None
            }

            try:
                if not stream:
                    reply = client.chat.completions.create(
                        model=model, messages=messages, **kwargs
                    )
                    if callable(getattr(reply, "model_dump", None)):
                        result = reply.model_dump(exclude_none=True, mode="json")
                    elif callable(getattr(reply, "dict", None)):
                        result = reply.dict(exclude_none=True)
                    else:
                        text = reply.choices[0].message.content or ""
                        result = _completion(getattr(reply, "model", model) or model, text)
                    self._json(200, result)
                    return
                self._stream(model, messages, kwargs)
            except NoProviderAvailable as exc:
                self._json(503, {"error": {"message": str(exc), "trail": exc.trail}})
            except Exception as exc:  # noqa: BLE001 - never leak a traceback to HTTP
                self._json(500, {"error": {"message": f"{type(exc).__name__}: {exc}"}})

        # -- SSE -----------------------------------------------------------
        def _stream(self, model: str, messages: List[Dict[str, Any]], kwargs: Dict[str, Any]) -> None:
            # Opening happens before headers so initial failures produce a real 503.
            pieces = client.chat.completions.create(
                model=model, messages=messages, stream=True, **kwargs
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Connection", "close")
            self.close_connection = True
            for key, value in _CORS.items():
                self.send_header(key, value)
            self.end_headers()

            def emit(obj: Any) -> None:
                chunk = obj if isinstance(obj, str) else (
                    "data: " + json.dumps(obj, default=str) + "\n\n"
                )
                self.wfile.write(chunk.encode())
                self.wfile.flush()

            first = True
            try:
                for piece in pieces:
                    if callable(getattr(piece, "model_dump", None)):
                        frame = piece.model_dump(exclude_none=True, mode="json")
                    elif callable(getattr(piece, "dict", None)):
                        frame = piece.dict(exclude_none=True)
                    else:
                        choices = getattr(piece, "choices", None) or []
                        delta = getattr(choices[0], "delta", None) if choices else None
                        text = getattr(delta, "content", None)
                        if not text:
                            continue
                        frame = _delta(model, text)
                    choices = frame.get("choices") or []
                    if first and choices:
                        choices[0].setdefault("delta", {}).setdefault("role", "assistant")
                        first = False
                    emit(frame)
                emit("data: [DONE]\n\n")
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception as exc:  # a stream cannot change HTTP status after headers
                emit({"error": {"message": f"{type(exc).__name__}: {exc}"}})
                emit("data: [DONE]\n\n")
            finally:
                close = getattr(pieces, "close", None)
                if callable(close):
                    close()

    return Handler


class DevsLLMServer:
    """Thin wrapper so the server can be started and stopped from Python."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8099, attempts: int = 5,
                 timeout: Optional[float] = 25.0, dashboard: bool = True) -> None:
        self.client = Client(attempts=attempts, timeout=timeout)
        self.httpd = _QuietServer((host, port), make_handler(self.client, dashboard))
        self.host, self.port = host, port

    def serve_forever(self) -> None:
        ready = len(self.client.available())
        total = len(self.client.registry)
        print(f"[devsllm] listening on http://{self.host}:{self.port}  ({ready}/{total} providers ready)")
        try:
            self.httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[devsllm] stopping")
        finally:
            self.httpd.server_close()

    def shutdown(self) -> None:
        self.httpd.shutdown()


def serve(host: str = "127.0.0.1", port: int = 8099, attempts: int = 5,
          timeout: Optional[float] = 25.0) -> int:
    DevsLLMServer(host=host, port=port, attempts=attempts, timeout=timeout).serve_forever()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="devsllm-serve", description="DevsLLM OpenAI-compatible server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("-a", "--attempts", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=25.0)
    args = parser.parse_args(argv)
    return serve(host=args.host, port=args.port, attempts=args.attempts, timeout=args.timeout)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

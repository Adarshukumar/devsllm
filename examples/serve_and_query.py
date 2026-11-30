"""Start the OpenAI-compatible server and talk to it — in one process.

    python examples/serve_and_query.py

Uses an ephemeral port and plain urllib, so it needs no extra dependencies and
leaves nothing running behind it.
"""

from __future__ import annotations

import json
import threading
import urllib.request

from devsllm.api import DevsLLMServer


def post(url: str, payload: dict) -> str:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read().decode()


def main() -> int:
    server = DevsLLMServer(host="127.0.0.1", port=0, attempts=4, timeout=20)
    thread = threading.Thread(target=server.httpd.serve_forever, daemon=True)
    thread.start()

    host, port = server.httpd.server_address[:2]
    base = f"http://{host}:{port}"

    try:
        with urllib.request.urlopen(f"{base}/health", timeout=20) as res:
            print("health:", res.read().decode())

        with urllib.request.urlopen(f"{base}/v1/models", timeout=30) as res:
            models = json.loads(res.read().decode())["data"]
            print(f"models: {len(models)} ids, e.g. {models[0]['id']}")

        body = post(
            f"{base}/v1/chat/completions",
            {
                "model": "auto",
                "messages": [{"role": "user", "content": "Reply with exactly: DEVS OK"}],
            },
        )
        reply = json.loads(body)
        print("chat:", repr(reply["choices"][0]["message"]["content"]))
        print("model used:", reply["model"])

        sse = post(
            f"{base}/v1/chat/completions",
            {
                "model": "auto",
                "stream": True,
                "messages": [{"role": "user", "content": "count 1 to 3, comma separated"}],
            },
        )
        pieces = []
        for line in sse.splitlines():
            if not line.startswith("data: ") or line[6:] == "[DONE]":
                continue
            delta = json.loads(line[6:])["choices"][0]["delta"]
            pieces.append(delta.get("content") or "")
        print("stream:", "".join(pieces).strip())
    finally:
        server.httpd.shutdown()
        server.httpd.server_close()
        print("server stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

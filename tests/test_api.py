"""HTTP surface tests: /health, /v1/models, chat, and SSE streaming.

The server runs on an ephemeral port in a thread with a fake provider registry,
so nothing here touches the network.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

import pytest

from devsllm.api import DevsLLMServer
from devsllm.client import Client

from .test_client import FakeProvider


@pytest.fixture()
def server(monkeypatch):
    srv = DevsLLMServer(host="127.0.0.1", port=0, attempts=2)
    fake = type("Fake", (FakeProvider,), {"AVAILABLE_MODELS": ["fake-1"]})
    srv.client._registry = {"Fake": fake}
    thread = threading.Thread(target=srv.httpd.serve_forever, daemon=True)
    thread.start()
    host, port = srv.httpd.server_address[:2]
    yield f"http://{host}:{port}"
    srv.httpd.shutdown()
    srv.httpd.server_close()


def _get(url):
    with urllib.request.urlopen(url, timeout=20) as res:
        return res.status, res.read().decode()


def _post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, res.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


def test_health(server):
    status, body = _get(f"{server}/health")
    assert status == 200
    payload = json.loads(body)
    assert payload["status"] == "ok"
    assert payload["providers_ready"] == 1


def test_model_list_is_openai_shaped(server):
    status, body = _get(f"{server}/v1/models")
    assert status == 200
    data = json.loads(body)
    assert data["object"] == "list"
    assert data["data"][0]["id"] == "Fake/fake-1"
    assert data["data"][0]["object"] == "model"


def test_chat_completion(server):
    status, body = _post(
        f"{server}/v1/chat/completions",
        {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )
    assert status == 200
    payload = json.loads(body)
    assert payload["object"] == "chat.completion"
    assert payload["choices"][0]["message"]["content"] == "hello"


def test_chat_requires_messages(server):
    status, body = _post(f"{server}/v1/chat/completions", {"model": "auto"})
    assert status == 400
    assert "messages" in body


def test_streaming_sse(server):
    req = urllib.request.Request(
        f"{server}/v1/chat/completions",
        data=json.dumps(
            {"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]}
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        assert res.headers["Content-Type"] == "text/event-stream"
        body = res.read().decode()

    frames = [line[6:] for line in body.splitlines() if line.startswith("data: ")]
    assert frames[-1] == "[DONE]"
    text = "".join(
        json.loads(frame)["choices"][0]["delta"].get("content", "")
        for frame in frames[:-1]
    )
    assert text == "hello"
    assert json.loads(frames[0])["choices"][0]["delta"]["role"] == "assistant"


def test_dashboard_renders(server):
    status, body = _get(f"{server}/")
    assert status == 200
    assert "devs<span>llm</span>" in body


def test_unknown_route_404(server):
    with pytest.raises(urllib.error.HTTPError) as info:
        _get(f"{server}/nope")
    assert info.value.code == 404

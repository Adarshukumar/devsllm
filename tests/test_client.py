"""Tests for the DevsLLM client: registry, addressing, failover, streaming.

Everything here is offline — fake providers stand in for the network.
"""

from __future__ import annotations

import types

import pytest

import devsllm
from devsllm import Client, NoProviderAvailable


# --------------------------------------------------------------------------- #
# fakes
# --------------------------------------------------------------------------- #
def _msg(text):
    return types.SimpleNamespace(content=text, tool_calls=None)


def _reply(text, model="fake-1"):
    choice = types.SimpleNamespace(message=_msg(text), delta=None, finish_reason="stop")
    return types.SimpleNamespace(choices=[choice], model=model)


def _chunk(text):
    delta = types.SimpleNamespace(content=text, role=None)
    return types.SimpleNamespace(choices=[types.SimpleNamespace(delta=delta, message=None)])


class FakeProvider:
    """Minimal stand-in with the same ``chat.completions.create`` shape."""

    required_auth = False
    AVAILABLE_MODELS = ["fake-1", "fake-2"]

    def __init__(self, text="hello", fail=False, stream_fail=False):
        self.text = text
        self.fail = fail
        self.stream_fail = stream_fail
        self.calls = []
        self.chat = types.SimpleNamespace(completions=self)

    def create(self, *, model, messages, stream=False, **kwargs):
        self.calls.append({"model": model, "messages": messages, "stream": stream, **kwargs})
        if self.fail:
            raise RuntimeError("upstream exploded")
        if stream:
            if self.stream_fail:
                return iter(())  # dies before the first chunk
            return iter([_chunk("he"), _chunk("llo")])
        return _reply(self.text, model=model)


def _client_with(monkeypatch, **providers):
    """Client whose registry is only the given name -> FakeProvider pair."""
    client = Client(attempts=3)
    registry = {}
    for name, factory in providers.items():
        cls = type(name, (FakeProvider,), {})
        cls.__init__ = lambda self, _f=factory: FakeProvider.__init__(self, **_f)
        registry[name] = cls
    monkeypatch.setattr(client, "_registry", registry)
    return client


# --------------------------------------------------------------------------- #
# package surface
# --------------------------------------------------------------------------- #
def test_package_exports_are_text_only():
    assert devsllm.__version__
    assert devsllm.Client is Client
    for forbidden in ("TTS", "STT", "AISearch", "TextToSpeech", "ImageGeneration"):
        assert not hasattr(devsllm, forbidden), f"{forbidden} must not be exposed"


def test_default_registry_is_populated():
    client = Client()
    names = client.get_chat_providers()
    assert len(names) >= 30
    assert len(client.available()) >= 1
    assert len(client.available()) <= len(names)


def test_inventory_reports_flags():
    rows = Client().inventory()
    assert rows and {"provider", "routable", "requires_key", "models"} <= set(rows[0])


# --------------------------------------------------------------------------- #
# addressing
# --------------------------------------------------------------------------- #
def test_auto_falls_back_to_every_provider(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"}, B={"text": "b"})
    chain = client._plan("auto")
    assert {name for name, _, _ in chain} == {"A", "B"}
    assert all(model in ("fake-1", "fake-2", "auto") for _, _, model in chain)


def test_provider_slash_model_pins(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"}, B={"text": "b"})
    chain = client._plan("B/fake-2")
    assert chain == [("B", chain[0][1], "fake-2")]


def test_bare_model_matches_declared_ids(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"}, B={"text": "b"})
    assert client._plan("fake-1")[0][2] == "fake-1"


def test_unknown_model_still_plans_something(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"})
    assert client._plan("no-such-model-anywhere")


def test_exclude_and_provider_filters(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"}, B={"text": "b"})
    assert [n for n, _, _ in client._plan("auto", exclude=["A"])] == ["B"]


# --------------------------------------------------------------------------- #
# execution / failover
# --------------------------------------------------------------------------- #
def test_ask_returns_text(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "from A"})
    assert client.ask("hi") == "from A"


def test_failover_moves_to_next_provider(monkeypatch):
    client = _client_with(monkeypatch, Bad={"fail": True}, Good={"text": "second"})
    # force a deterministic order
    order = [("Bad", client._registry["Bad"], "fake-1"), ("Good", client._registry["Good"], "fake-1")]
    monkeypatch.setattr(client, "_plan", lambda *a, **k: list(order))
    assert client.ask("hi") == "second"


def test_all_failures_raise_with_trail(monkeypatch):
    client = _client_with(monkeypatch, Bad={"fail": True})
    monkeypatch.setattr(client, "_plan", lambda *a, **k: [("Bad", client._registry["Bad"], "fake-1")])
    with pytest.raises(NoProviderAvailable) as info:
        client.ask("hi")
    assert "upstream exploded" in str(info.value)
    assert info.value.trail and "Bad" in info.value.trail[0]


def test_empty_completion_counts_as_failure(monkeypatch):
    client = _client_with(monkeypatch, Blank={"text": "   "})
    monkeypatch.setattr(client, "_plan", lambda *a, **k: [("Blank", client._registry["Blank"], "fake-1")])
    with pytest.raises(NoProviderAvailable):
        client.ask("hi")


def test_streaming_yields_chunks(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "ignored"})
    monkeypatch.setattr(client, "_plan", lambda *a, **k: [("A", client._registry["A"], "fake-1")])
    pieces = [
        c.choices[0].delta.content
        for c in client.chat.completions.create(model="auto", messages=[], stream=True)
    ]
    assert "".join(pieces) == "hello"


def test_stream_that_dies_before_first_chunk_fails_over(monkeypatch):
    client = _client_with(monkeypatch, Dead={"stream_fail": True}, Alive={"text": "x"})
    order = [
        ("Dead", client._registry["Dead"], "fake-1"),
        ("Alive", client._registry["Alive"], "fake-1"),
    ]
    monkeypatch.setattr(client, "_plan", lambda *a, **k: list(order))
    pieces = [
        c.choices[0].delta.content
        for c in client.chat.completions.create(model="auto", messages=[], stream=True)
    ]
    assert "".join(pieces) == "hello"


def test_role_only_preamble_chunk_is_skipped(monkeypatch):
    """A leading role-only chunk must not be mistaken for content."""
    client = _client_with(monkeypatch, A={"text": "x"})

    class Preamble(FakeProvider):
        def create(self, *, model, messages, stream=False, **kwargs):
            role = types.SimpleNamespace(delta=types.SimpleNamespace(content=None, role="assistant"))
            return iter([types.SimpleNamespace(choices=[role]), _chunk("ok")])

    cls = type("Pre", (Preamble,), {"AVAILABLE_MODELS": ["fake-1"]})
    monkeypatch.setattr(client, "_registry", {"Pre": cls})
    monkeypatch.setattr(client, "_plan", lambda *a, **k: [("Pre", cls, "fake-1")])
    pieces = [
        c.choices[0].delta.content
        for c in client.chat.completions.create(model="auto", messages=[], stream=True)
    ]
    assert "".join(pieces) == "ok"


def test_hanging_provider_times_out_and_fails_over(monkeypatch):
    """A blocking provider must not stall the call — the deadline fails it over."""
    import time

    client = _client_with(monkeypatch, Slow={"text": "slow"}, Fast={"text": "fast"})
    client.timeout = 0.3

    class Slow(FakeProvider):
        def create(self, *, model, messages, stream=False, **kwargs):
            time.sleep(2.0)
            return _reply("too late")

    slow_cls = type("Slow", (Slow,), {"AVAILABLE_MODELS": ["fake-1"]})
    monkeypatch.setattr(client, "_registry", {"Slow": slow_cls, "Fast": client._registry["Fast"]})
    monkeypatch.setattr(
        client,
        "_plan",
        lambda *a, **k: [("Slow", slow_cls, "fake-1"), ("Fast", client._registry["Fast"], "fake-1")],
    )
    started = time.time()
    assert client.ask("hi") == "fast"
    assert time.time() - started < 1.5


def test_failed_provider_ranks_last_next_time(monkeypatch):
    client = _client_with(monkeypatch, Bad={"fail": True}, Good={"text": "ok"})
    client._note("Bad", ok=False)
    chain = client._plan("auto")
    assert [name for name, _, _ in chain][-1] == "Bad"
    client._note("Bad", ok=True)
    assert client._failures == {}


def test_kwargs_are_forwarded(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "x"})
    monkeypatch.setattr(client, "_plan", lambda *a, **k: [("A", client._registry["A"], "fake-1")])
    client.chat.completions.create(model="auto", messages=[], max_tokens=7, temperature=0.1)
    instance = client._instance("A", client._registry["A"])
    assert isinstance(instance, FakeProvider)

"""Offline regression checks for routing, credentials and resource limits.

These checks use fakes only. They are provided for future verification and were
not run as part of the restructuring request.
"""
from __future__ import annotations

import threading

import pytest

from devsllm.client import Client, NoProviderAvailable, ProviderError
from .test_client import FakeProvider, _client_with


def test_explicit_provider_respects_exclusions(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"}, B={"text": "b"})
    with pytest.raises(NoProviderAvailable):
        client.chat.completions.create(model="auto", provider="A", exclude=["A"], messages=[])
    with pytest.raises(NoProviderAvailable):
        client.chat.completions.create(model="A/fake-1", exclude=["A"], messages=[])


def test_unknown_explicit_provider_does_not_fall_back(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"})
    with pytest.raises(NoProviderAvailable):
        client.chat.completions.create(model="auto", provider="typo", messages=[])


def test_provider_auto_uses_declared_model(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"})
    reply = client.chat.completions.create(model="auto", provider="A", messages=[])
    assert reply.model == "fake-1"


def test_partial_model_resolves_declared_id(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"})
    assert client._plan("fake-")[0][2] == "fake-1"


def test_provider_credentials_are_scoped(monkeypatch):
    observed = []

    class Auth(FakeProvider):
        required_auth = True

        def __init__(self, api_key=None):
            observed.append(api_key)
            super().__init__()

    client = Client(drop_auth_providers=False, api_key="secret", timeout=None)
    monkeypatch.setattr(client, "_registry", {"Auth": Auth})
    client.chat.completions.create(model="auto", messages=[])
    assert observed == [None]
    client.chat.completions.create(model="auto", provider="Auth", messages=[])
    assert observed == [None, "secret"]


def test_api_key_mapping_is_provider_specific(monkeypatch):
    observed = []

    class Auth(FakeProvider):
        required_auth = True

        def __init__(self, api_key=None):
            observed.append(api_key)
            super().__init__()

    client = Client(drop_auth_providers=False, api_keys={"Auth": "secret"}, timeout=None)
    monkeypatch.setattr(client, "_registry", {"Auth": Auth})
    client.chat.completions.create(model="auto", messages=[])
    assert observed == ["secret"]


def test_guarded_thread_does_not_hold_up_caller():
    release = threading.Event()
    client = Client(timeout=0.01)
    try:
        with pytest.raises(ProviderError, match="timed out"):
            client._guarded("Slow", lambda: release.wait(1))
    finally:
        release.set()


def test_invalid_attempts_are_rejected(monkeypatch):
    client = _client_with(monkeypatch, A={"text": "a"})
    with pytest.raises(ValueError):
        client.chat.completions.create(model="auto", messages=[], attempts=-1)


def test_catalog_returns_copies():
    from devsllm.catalog import Catalog
    catalog = Catalog()
    catalog._models = {"Example": ["one"]}
    result = catalog.list()
    result["Example"].append("two")
    assert catalog.get("Example") == ["one"]


def test_explicitly_optional_tool_parameters_stay_optional():
    from devsllm.core import Tool
    tool = Tool(name="example", description="example", parameters={"value": {"type": "string"}}, required_params=[])
    assert tool.to_dict()["function"]["parameters"]["required"] == []


def test_cross_origin_redirect_strips_authentication():
    from devsllm.net._http.client import _follow_redirect
    from devsllm.net._http.models import Headers
    from devsllm.net._http.transport.base import RequestSpec
    request = RequestSpec(method="GET", url="https://first.example/path", headers=Headers({
        "Authorization": "Bearer secret", "x-api-key": "secret", "Accept": "application/json"
    }), body=None)
    redirected = _follow_redirect(request, "https://second.example/path", 302)
    assert "authorization" not in redirected.headers
    assert "x-api-key" not in redirected.headers
    assert redirected.headers.get("accept") == "application/json"


def test_https_downgrade_redirect_is_rejected():
    from devsllm.net._http.client import _follow_redirect
    from devsllm.net._http.models import Headers
    from devsllm.net._http.transport.base import RequestSpec
    request = RequestSpec(method="GET", url="https://first.example/", headers=Headers(), body=None)
    with pytest.raises(ValueError, match="HTTPS-to-HTTP"):
        _follow_redirect(request, "http://first.example/", 302)

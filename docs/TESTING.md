# Testing

The suite is designed to be offline: fake providers and a local HTTP server avoid real provider calls. The original snapshot contained 30 tests; additional regression checks have since been added. The project owner reports recent testing; the results and coverage of that testing are not included here. Tests were not rerun during this documentation update.

```bash
python -m pytest tests -q
# Results depend on your environment.
```

---

## How it stays offline

Two fixtures do the work:

**Fake providers.** `tests/test_client.py` defines `FakeProvider`, a plain class with
the same call shape as a real adapter:

```python
class FakeProvider:
    required_auth = False
    AVAILABLE_MODELS = ["fake-1", "fake-2"]

    def create(self, *, model, messages, stream=False, **kwargs):
        if self.fail:
            raise RuntimeError("upstream exploded")
        if stream:
            return iter([_chunk("he"), _chunk("llo")])
        return _reply(self.text, model=model)
```

It is injected straight into the client's registry, so the real planning, failover,
timeout and streaming code paths run unmodified:

```python
client = Client(attempts=3)
client._registry = {"A": type("A", (FakeProvider,), {})}
```

**An ephemeral server.** `tests/test_api.py` builds `DevsLLMServer(port=0)` in a
thread, replaces the registry with a fake, and talks to it with `urllib` — real HTTP,
real SSE framing, real status codes.

---

## What each test pins down

| file | group | guarantees |
|---|---|---|
| `test_client.py` | surface | `devsllm` exports `Client`; no `TTS`/`STT`/`AISearch`/image symbols exist |
| | registry | ≥30 providers discovered; `available()` ⊆ all; `inventory()` rows complete |
| | addressing | `auto` covers the whole pool; `Provider/model` pins; bare id resolves; unknown id still plans; `exclude` filters |
| | execution | `ask()` returns text; failover advances; all-fail raises with a trail; empty completion is failure |
| | streaming | chunks concatenate; dead stream fails over; role-only preamble skipped |
| | supervision | a hanging provider times out and fails over in under a second |
| | scoreboard | a failed provider ranks last; success clears the counter |
| `test_api.py` | routes | `/health`, `/v1/models` (OpenAI shape), `/`, 404 |
| | chat | completion body, 400 without `messages` |
| | SSE | `text/event-stream`, `data: [DONE]`, role on first frame, content reassembles |
| `test_cli.py` | CLI | `version`, help on no command, parser defaults, empty prompt = exit 2, `--stream` path via a stub client |

The tests deliberately assert *behaviour*, not implementation details: no test reads a
private attribute except `_registry`/`_failures`, which are the documented seams.

---

## Adding tests for a new provider

```python
def test_yourprovider_shape(monkeypatch):
    from devsllm.client import Client
    from tests.test_client import FakeProvider

    client = Client()
    cls = type("Yours", (FakeProvider,), {"AVAILABLE_MODELS": ["yours-1"]})
    client._registry = {"Yours": cls}
    assert client.ask("hi")
```

For a live check (not part of the suite), call the adapter directly:

```python
from devsllm.providers import Yours
print(Yours().chat.completions.create(model="yours-1", messages=[{"role": "user", "content": "hi"}]))
```

---

## Smoke-testing the installed package

```bash
devsllm version                                  # console script resolves
devsllm providers                                # registry + flags
devsllm ask "Reply with exactly: DEVS OK"         # one real call
devsllm-serve --port 8099 & curl -s localhost:8099/health
```

The last two touch the network on purpose — that is what a smoke test is for.

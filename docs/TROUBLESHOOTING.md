# Troubleshooting

Symptom → cause → fix. All of this is about *other people's* endpoints, so the first
question is always: "is the provider down, or is my call wrong?"

---

### `NoProviderAvailable: ...` on every call

The trail tells you what happened; read it first.

```python
from devsllm import Client, NoProviderAvailable
try:
    Client().ask("hi")
except NoProviderAvailable as exc:
    print("\n".join(exc.trail))
```

| trail line contains | meaning | fix |
|---|---|---|
| `agent-browser CLI not found` | provider needs browser automation | `npm i -g agent-browser`, or ignore — those providers self-demote |
| `timed out after 25s` | provider is slow/hung | raise `--timeout`, or let the scoreboard demote it |
| `empty completion` | provider answered with nothing | not your bug; failover is working |
| `returned no parseable response` | upstream changed its format | provider adapter needs attention |
| `no server in the swarm accepted` | swarm provider has no live host | transient |

If *everything* fails with the same error, check your network and DNS before blaming
the library:

```bash
devsllm providers          # eligibility only, not a live provider check
devsllm ask --attempts 8 "hi"
```

---

### It worked yesterday, fails now

Providers come and go. The registry is static; the endpoints are not.

```bash
devsllm ask -m "Gemini/gemini-3.6-flash" "hi"     # pin one and see it fail out loud
```

Pinning removes failover, which is what you want when diagnosing. Unpin to recover.

---

### Streaming prints nothing

Historically this meant "the stream opened and never produced text". DevsLLM treats that
as a failure now — so silence means one of:

1. You are iterating a generator you built yourself (bypassing `create`).
2. The provider streamed whitespace only; check with `--debug`.

```bash
devsllm ask --stream --debug "count to 3"
```

---

### `--stream` is slower than a plain call for very short answers

Expected: the client waits for the first real token before returning. For one-word
answers the streaming path adds a round trip's worth of latency to a call that would
have finished anyway.

---

### Pinned model keeps failing while `auto` works

By design. `model="Provider/model"` is a *promise*, not a preference — the chain has
exactly one element, so `attempts` has nothing to advance to. Use `auto` with
`exclude=[...]` if you want "everything except a few".

---

### Key-gated providers are missing

Auth/policy-gated providers are off by default. Credentials or other configuration may be required.

```python
Client(drop_auth_providers=False, api_keys={"OpenRouter": "YOUR_KEY"})
```

```bash
devsllm providers --all-providers
```

A provider can be gated even when it works keyless upstream — `required_auth` is a
policy flag, not a credential check.

---

### `ModuleNotFoundError: devsllm` after editing the tree

Editable installs cache package metadata. Rebuild:

```bash
rm -rf *.egg-info build
python -m pip install -e .
```

The package must live at the top-level `devsllm/` directory next to `pyproject.toml`. Reinstall after switching from the old `src/` layout.

---

### The server dies when I close my terminal / containers

Bind it to `0.0.0.0`, run it under a supervisor (systemd, Docker `CMD`, `nohup`), and
remember there is no auth: put it behind a proxy or on loopback.

```bash
devsllm-serve --host 127.0.0.1 --port 8099
```

---

### Dashboard is blank in an embedded preview

The page is self-contained (inline CSS/JS), so it renders anywhere — but its fetch
calls need to reach the same origin. If you serve the HTML from a different host than
the API, the browser blocks the requests. Serve both from the server (`GET /`) or put
them behind one proxy path.

---

### Provider debug output is flooding my logs

Debug lines (`ic| ...`) are disabled by default. Something re-enabled them:

```python
import os
os.environ.pop("DEVSLLM_DEBUG", None)      # or unset it in the shell
```

---

### Still stuck

Reproduce with the smallest possible surface and read the adapter:

```python
from devsllm.providers import SomeProvider
p = SomeProvider()
p.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}])
```

If that works and `Client` doesn't, the bug is in selection (`_plan`) — print
`client.inventory()` and the chain for your model string.

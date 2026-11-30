# Recipes

Working patterns, not API trivia. Every snippet uses the real interface; none of them
need a key unless it says so.

---

## 1. The reliable call

The default configuration is already the resilient one. Use it, and only reach for
knobs when you have evidence.

```python
from devsllm import Client

client = Client()                 # attempts=5, timeout=25s, key-gated providers skipped
answer = client.ask("Summarise: ...", max_tokens=200)
```

Why it holds up: empty completions count as failures, each attempt has a deadline, and
a provider that just failed is ranked last next time.

---

## 2. Batch runs that don't die on item 37

Failover is per call. A batch should treat "no provider worked" as a per-item failure
and keep going — never let one bad item abort the run.

```python
import json
from devsllm import Client, NoProviderAvailable

client = Client(attempts=6, timeout=20)
prompts = [...]                                     # your work items

results, failed = {}, []
for i, prompt in enumerate(prompts):
    try:
        results[i] = client.ask(prompt, max_tokens=300)
    except NoProviderAvailable as exc:
        failed.append({"index": i, "trail": exc.trail})
        print(f"[{i}] no provider: {exc}")

json.dump({"results": results, "failed": failed}, open("run.json", "w"), indent=2)
```

Consequence of the scoreboard: the second half of a long batch is usually faster than
the first, because the pool has already been pruned by experience.

---

## 3. "Everything except the browser-backed ones"

Excluding is better than pinning when you want breadth. Providers that need
`agent-browser` fail over cleanly, but if you know you have no browser, say so up front.

```python
from devsllm import Client

# browser-backed adapters: they need the optional `agent-browser` CLI
client = Client(exclude=["AkashGPT", "PiAI", "DeepInfra"])
```

The full transport column is in [PROVIDERS.md](PROVIDERS.md) — anything marked
"CDP browser" belongs in that list.

---

## 4. Reproducible answers (pin, then accept the cost)

```python
reply = client.chat.completions.create(
    model="Gemini/gemini-3.6-flash",
    messages=[{"role": "user", "content": prompt}],
    temperature=0,
)
```

Pinning means *this* provider and no failover. That is the point: when you compare
outputs, you want the model held constant and failures visible, not silently routed to
a different model.

---

## 5. Streaming into a file / a terminal

```python
with open("out.txt", "w") as fh:
    for chunk in client.chat.completions.create(
        model="auto", stream=True,
        messages=[{"role": "user", "content": "write a haiku about sockets"}],
    ):
        piece = chunk.choices[0].delta.content or ""
        fh.write(piece)
        print(piece, end="", flush=True)
```

The first chunk arrives only after real content exists, so an empty file means the call
genuinely produced nothing — not that the provider died quietly.

---

## 6. Cheap health probe

`available()` is a *configuration* answer (who is routable), not a liveness test. For
liveness, spend one small call:

```python
def probe(client, provider: str) -> bool:
    try:
        client.chat.completions.create(
            model=f"{provider}/auto", attempts=1, timeout=10,
            messages=[{"role": "user", "content": "ok"}], max_tokens=4,
        )
        return True
    except Exception:
        return False

alive = [p for p in client.available() if probe(client, p)]
```

Cost note: one call per provider. Do it once and cache the result; do not put it on a
request path.

---

## 7. Server-side: one process, many clients

```bash
devsllm-serve --host 127.0.0.1 --port 8099 --attempts 5 --timeout 25
```

```python
# from any other process, any language: it's plain HTTP
import requests
r = requests.post("http://127.0.0.1:8099/v1/chat/completions", json={
    "model": "auto",
    "messages": [{"role": "user", "content": "hi"}],
    "max_tokens": 64,
})
print(r.json()["choices"][0]["message"]["content"])
```

The server shares one `Client`, so its scoreboard is shared too: a long-lived server
gets better at avoiding whatever is currently broken.

---

## 8. Plugging into an OpenAI SDK / agent framework

```python
from openai import OpenAI

oa = OpenAI(base_url="http://127.0.0.1:8099/v1", api_key="unused")
```

Anything that speaks the OpenAI chat API works unchanged — the only difference is the
model namespace: `"auto"`, `"Provider/model"`, or a bare model id.

---

## 9. Finding out which providers actually work *for you*

Adapters drift, and drift is regional. Measure on your own machine, once:

```python
import time
from devsllm import Client, NoProviderAvailable

client = Client(attempts=1, timeout=15)
for name in client.available():
    started = time.time()
    try:
        client.chat.completions.create(
            model=f"{name}/auto",
            messages=[{"role": "user", "content": "say ok"}],
            max_tokens=6,
        )
        print(f"{name:<20} ok    {time.time() - started:5.1f}s")
    except NoProviderAvailable:
        print(f"{name:<20} fail  {time.time() - started:5.1f}s")
```

Then feed the result back in:

```python
client = Client(exclude={"ProviderThatAlwaysFails", "OtherBrokenOne"})
```

---

## 10. Turning on key-gated providers for one call

```python
import os
from devsllm import Client

client = Client(drop_auth_providers=False, api_key=os.environ.get("GROQ_API_KEY"))
reply = client.chat.completions.create(model="Groq/llama-3.3-70b", messages=[...])
```

Per-call instead of per-client:

```python
reply = client.chat.completions.create(
    model="auto", provider="Groq",   # filters the chain to that provider
    messages=[...],
)
```

---

## 11. Structured output (and where it will bite)

There is no `response_format` guarantee across 38 heterogeneous backends. The portable
pattern is instruction + parse + retry once:

```python
import json

def as_json(client, prompt: str) -> dict:
    for attempt in range(2):
        text = client.ask(
            prompt + "\n\nReply with JSON only. No prose, no code fences.",
            max_tokens=400, temperature=0,
        )
        cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt:
                raise
    return {}
```

The retry loop is deliberate: a *different provider* usually answers the second time,
which is often enough to fix formatting drift.

---

## 12. Debugging one call

```python
client = Client(print_provider_info=True, attempts=1, timeout=10)
client.chat.completions.create(model="Liquid/auto", messages=[{"role": "user", "content": "hi"}])
```

```
[devsllm] Liquid/liquid-lfm-40b (attempt 1)
```

`print_provider_info` tells you *which* provider served the call — the fastest way to
find out whether "the model is bad" or "you are talking to a different backend than you
think".

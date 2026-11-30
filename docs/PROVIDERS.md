# Providers

38 provider adapters. `required_auth` is an opt-in policy flag, not a live readiness check or necessarily a key requirement. Liquid now requires the caller's own session cookie; OllamaSwarm is opt-in because it can send prompts over HTTP to third-party nodes. Counts below are the original catalogue snapshot, not live results.

Numbers are declared model ids. They describe what a provider *claims*, not a
promise about uptime.

---

## Original key-free catalogue snapshot (some entries are now opt-in)

| provider | models | transport | notes |
|---|--:|---|---|
| AIForg | 1 | HTTP JSON | single hosted model |
| AkashGPT | 2 | CDP browser | needs `agent-browser`; streams via console capture |
| AllenAI | 22 | HTTP JSON | Playground-backed, generous model list |
| AskMeAI | 1 | HTTP JSON | one model, fast when up |
| ChatBotChatApp | 6 | HTTP JSON | several chat personalities |
| ChatGPT | 10 | HTTP JSON | free GPT access, no key |
| ChatJimmy | 1 | HTTP JSON | tiny, very fast |
| DeepInfra | 4 | HTTP + browser flow | falls back to a browser flow when the API path fails |
| Gemini | 10 | HTTP JSON | Gemini 3.x family |
| GptFree | 1 | HTTP JSON | single model |
| IBM | 3 | HTTP JSON | Granite family |
| K2Think | 1 | HTTP JSON | reasoning model |
| Liquid | 25 | HTTP JSON | now gated: requires your own `DEVSLLM_LIQUID_COOKIE` |
| Miklium | 5 | HTTP JSON | small pool |
| Netwrck | 3 | HTTP JSON | character-oriented |
| NoteGPT | 4 | HTTP JSON | note/summary oriented |
| OllamaSwarm | 1 | swarm discovery | now gated: can send prompts to third-party hosts over plaintext HTTP |
| PiAI | 1 | CDP browser | needs `agent-browser` |
| RewindAI | 12 | HTTP JSON | multi-model router |
| Toolbaz | 17 | HTTP JSON | broad list, popular fallback |
| TypliAI | 22 | HTTP JSON | writing-oriented |
| Venice | 6 | HTTP JSON | privacy-flavoured models |
| WiseCat | 1 | HTTP JSON | single model |
| Zai | 1 | HTTP JSON | GLM family |

## Original key-gated catalogue snapshot

| provider | models | key variable (typical) |
|---|--:|---|
| AI4Chat | 277 | none needed upstream, but gated here |
| Cerebras | 0 | `CEREBRAS_API_KEY` |
| DeepAI | 24 | `DEEPAI_API_KEY` |
| Groq | 25 | `GROQ_API_KEY` |
| HuggingFace | 0 | `HF_TOKEN` |
| Nvidia | 0 | `NVIDIA_API_KEY` |
| OpenRouter | 0 | `OPENROUTER_API_KEY` |
| Sambanova | 0 | `SAMBANOVA_API_KEY` |
| TextPollinations | 6 | — |
| TogetherAI | 0 | `TOGETHER_API_KEY` |
| TwoAI | 2 | `TWOGETHER_API_KEY` |
| UncensoredChat | 11 | — |
| Upstage | 3 | `UPSTAGE_API_KEY` |
| Zenmux | 1 | `ZENMUX_API_KEY` |

Liquid and OllamaSwarm are now also gated; the tables above are historical counts. Some are gated for policy reasons rather than because a key is strictly required —
the flag is `required_auth`, and it is the only thing `Client` looks at.

```python
from devsllm import Client

client = Client(drop_auth_providers=False, api_keys={"OpenRouter": "YOUR_KEY"})
```

```bash
devsllm providers --all-providers
devsllm ask --all-providers "hi"
```

---

## Transport: HTTP vs browser

Two thirds of the adapters are plain HTTP JSON or SSE. A handful drive a real
browser through the optional `agent-browser` CLI (Cloudflare-protected endpoints,
console-captured streams). Those need:

```bash
npm i -g agent-browser          # or point DEVSLLM_AGENT_BROWSER at the binary
```

Without it they raise `agent-browser CLI not found` — which the client treats as a
normal failure and fails over from. This is why browser-backed providers can sit in
the pool safely on a machine that has no browser automation installed.

---

## The provider contract

Every adapter exposes exactly one entry point:

```python
class YourProvider(OpenAICompatibleProvider):
    required_auth = False
    AVAILABLE_MODELS = ["your-model-1", "your-model-2"]

    def chat(self):  # usually via BaseChat wiring in __init__
        return Chat(self)
```

and the chat object implements:

```python
def create(self, *, model, messages, stream=False, **kwargs):
    if stream:
        yield ChatCompletionChunk(...)     # real content only, no HTML, no error text
    else:
        return ChatCompletion(...)
```

Hard rules the client depends on:

The inherited provider collection has not been fully verified against these rules. Treat this as a contract for future work, not a guarantee.

1. **Raise, don't mangle.** If the upstream is broken, raise. Returning
   `"I encountered an error"` as content looks like a successful completion.
2. **Stream truthfully.** Do not emit an empty skeleton and then give up.
3. **Keep quirks inside.** HTML-instead-of-JSON, SSE labelled as JSON, wrong MIME
   types — normalise in the adapter.
4. **No media.** No TTS, no speech-to-text, no image generation, no search routes.
5. **No hard-coded keys.** Read from the environment or the constructor argument.

---

## Adding a provider

1. Create `devsllm/providers/yours.py`.
2. Subclass `OpenAICompatibleProvider` (see `providers/base.py`); set
   `AVAILABLE_MODELS` (list, or a `property` when computed).
3. Implement the wire call and return `ChatCompletion` / `ChatCompletionChunk`.
4. Export it from `devsllm/providers/__init__.py`.
5. Add an offline test that injects it into `Client._registry` (see
   [`TESTING.md`](TESTING.md)).

Nothing else: the registry is built by scanning the package for subclasses, and both
front ends pick it up automatically.

---

## Debugging a single provider

```python
from devsllm.providers import Gemini

p = Gemini()
print(p.models.list())
print(p.chat.completions.create(
    model="gemini-3.6-flash",
    messages=[{"role": "user", "content": "hi"}],
).choices[0].message.content)
```

If it works here but not through `Client`, the problem is in planning/selection, not
in the adapter — check `client.inventory()` and the `NoProviderAvailable.trail`.

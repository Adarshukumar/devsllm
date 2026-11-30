# devsllm.providers

Every provider in this package speaks the same shape:

```python
provider = SomeProvider()
for chunk in provider.chat.completions.create(
    model="some-model", messages=[{"role": "user", "content": "hi"}], stream=True
):
    print(chunk.choices[0].delta.content or "", end="")
```

Most are subclasses of `OpenAICompatibleProvider` from `.base`; the rest wrap a
non-OpenAI wire format and normalise the response themselves. You normally do
not touch these classes directly — `devsllm.Client` loads them, picks one, and
fails over for you.

## Two groups

| group | where | note |
|---|---|---|
| key-free | `providers/*.py` | routable by default (24 providers) |
| key-gated | `providers/Auth/*.py` | `required_auth = True`; skipped unless you opt in with `Client(drop_auth_providers=False)` and supply a key |

Both groups are re-exported from `devsllm.providers`, so
`Client().get_chat_providers()` lists all 38 and `Client().available()` lists
the subset this client will actually route to.

## Adding a provider

1. Create `providers/yours.py`.
2. Subclass `OpenAICompatibleProvider` (see `.base`) and set
   `AVAILABLE_MODELS` (a list, or a property when the list is computed).
3. Implement `chat.completions.create(model, messages, stream=False, **kwargs)`
   returning either a `ChatCompletion` or, for `stream=True`, an iterator of
   `ChatCompletionChunk`.
4. Export the class from `providers/__init__.py`.

Nothing else needs registering: `Client` builds its registry by scanning the
package for subclasses, and the CLI/server pick it up automatically.

## Rules of the road

* **Fail loudly and early.** Raise rather than returning an empty message — the
  client treats an empty completion as a failure and fails over, so a silent
  provider just burns an attempt.
* **Stream honestly.** If the upstream is dead, raise before yielding anything;
  the client pulls the first chunk eagerly so it can still fail over.
* **No media.** This package is text only. No TTS, no speech-to-text, no image
  generation, no AI-search endpoints.
* **No key hard-coding.** Read keys from the environment or the constructor.

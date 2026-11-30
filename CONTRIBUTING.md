# Contributing

Thanks for helping. This project has an unusually narrow scope on purpose — read that
first, because most "please add X" requests are out of scope by design.

## Scope

**In scope**

* new **text** providers (chat completions)
* correctness/robustness fixes in planning, failover, streaming, deadlines
* CLI and HTTP-server ergonomics
* documentation, examples, tests

**Out of scope**

* image generation, TTS, STT, AI-search, agents/tool orchestration frameworks
* anything requiring a paid key to be *mandatory* for the package to work
* new runtime dependencies — the server is stdlib only, and that is a feature

## Development setup

```bash
git clone <repo> && cd devsllm
python -m venv .venv && . .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest tests -q
```

The suite is offline; it must stay offline. If a change needs a real network call to
prove, put that in `examples/`, not in `tests/`.

## Adding a provider

1. `src/devsllm/providers/yours.py` — subclass `OpenAICompatibleProvider`, set
   `required_auth` and `AVAILABLE_MODELS`, implement `chat.completions.create`.
2. Export the class from `src/devsllm/providers/__init__.py`.
3. Follow the contract in [`docs/PROVIDERS.md`](docs/PROVIDERS.md):
   raise on failure, never return error text as content, normalise quirks inside the
   adapter, no media, no hard-coded keys.
4. Add an offline test that injects your class into `Client._registry`.

## Style

* Python 3.10+, type hints on public functions, `from __future__ import annotations`.
* Prefer standard library. A new dependency needs a paragraph in the PR explaining
  why the stdlib cannot do it.
* Keep `client.py` readable: it is the file people read to understand the library.
* Comments explain *why*, not *what*.

## Documentation

Docs are part of the change:

| change | update |
|---|---|
| new provider | `docs/PROVIDERS.md`, README catalogue table |
| new flag/command | `docs/CLI.md` (and `--help`) |
| new endpoint/field | `docs/SERVER.md` |
| behaviour change | `CHANGELOG.md` + the relevant design note in `docs/DESIGN.md` |


## Pull requests

1. One concern per PR.
2. `python -m pytest tests -q` green.
3. `devsllm version`, `devsllm providers`, `devsllm ask "hi"` still work.
4. For behaviour changes: state the old behaviour, the new behaviour, and the test
   that pins it.

## Reporting bugs

Include:

* `devsllm version`, Python version, OS
* the exact call (or CLI command)
* the full `NoProviderAvailable.trail` if there is one
* whether it reproduces with `-m auto` or only with a pinned provider

## License

By contributing you agree your work is licensed under Apache-2.0.

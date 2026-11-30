# CLI reference

Installed as `devsllm`. Exit codes follow Unix conventions: `0` success, `1` provider
or runtime failure, `2` usage error.

```bash
devsllm --help
devsllm --version
```

---

## `devsllm ask`

One-shot prompt. Prompt text can be an argument or piped on stdin.

```bash
devsllm ask "one word: ocean"
echo "summarise this README" | devsllm ask
devsllm ask --system "be terse" "define entropy"
```

| flag | default | meaning |
|---|---|---|
| `-m, --model` | `auto` | `auto`, `Provider/model`, or a plain model id |
| `-a, --attempts` | `5` | how many providers to try |
| `--timeout` | `25.0` | seconds per attempt |
| `-s, --system` | — | system prompt |
| `--stream` | off | print tokens as they arrive |
| `--max-tokens` | provider default | token cap |
| `-t, --temperature` | provider default | sampling temperature |
| `--json` | off | print the raw response object |
| `--all-providers` | off | include auth/policy-gated providers (credentials may still be required) |
| `--debug` | off | re-enable provider debug output |

Sample output (streaming):

```console
$ devsllm ask --stream "count 1 to 3, comma separated"
1, 2, 3
$ echo $?
0
```

Failure output (exit `1`):

```console
$ devsllm ask -m PiAI/pi "hi"
devsllm: NoProviderAvailable: PiAI: FailedToGenerateResponseError: agent-browser CLI not found…
```

---

## `devsllm chat`

Interactive multi-turn REPL. History is kept in memory; `Ctrl-C`, `exit` or `:q`
leaves.

```console
$ devsllm chat -m Gemini/gemini-3.6-flash
devsllm chat — model=Gemini/gemini-3.6-flash · Ctrl-C / 'exit' to quit
you › what is entropy
bot › entropy is a measure of…
you › and enthalpy?
bot › …
```

A failed turn is reported and *not* added to the history, so one bad provider does
not poison the conversation.

---

## `devsllm models`

Declared model ids, grouped by provider.

```console
$ devsllm models | head -6

AI4Chat  (277)
    gpt-5.2
    claude-haiku-4.5
    gemini-3-flash
    grok-4.1-fast
```

| flag | meaning |
|---|---|
| `--refresh` | re-probe providers that support live discovery |
| `--json` | machine-readable `{"Provider": ["id", ...]}` |

---

## `devsllm providers`

Configuration eligibility inventory, not a live health check. Counts shown below are historical examples.

```console
$ devsllm providers | tail -4
Venice            eligible
WiseCat           eligible
Zai               eligible
Zenmux            excluded/opt-in

... providers eligible (not a live health check)
```

`--json` gives the full row set (`provider`, `routable`, `requires_key`, `models`),
which is what the HTTP dashboard consumes.

---

## `devsllm serve`

```bash
devsllm serve --host 127.0.0.1 --port 8099 --timeout 25
```

Identical to `devsllm-serve`; see [`SERVER.md`](SERVER.md).

---

## `devsllm version`

```console
$ devsllm version
devsllm 1.0.0
```

---

## Recipes

```bash
# cheapest reliable call: let the scoreboard learn
for i in 1 2 3; do devsllm ask "say ok"; done

# force a specific model, no failover, fail loudly
devsllm ask -m "Gemini/gemini-3.6-flash" "hi"

# exclude the browser-backed providers entirely
devsllm ask -m auto --attempts 5 "hi"      # they self-demote after one failure

# include opt-in providers; credentials may still be required.
# The CLI does not currently configure per-provider API keys.
devsllm providers --all-providers
```

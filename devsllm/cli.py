"""Command line entry point: ``devsllm``.

    devsllm ask "one word: ocean"          # single shot
    devsllm ask -m Gemini/gemini-3.6-flash "hi"
    devsllm chat                           # interactive REPL
    devsllm models                         # every routable model id
    devsllm providers                      # provider inventory
    devsllm serve --port 8099              # OpenAI-compatible server

Exit codes: 0 ok, 1 provider/usage failure, 2 bad arguments.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from .version import __prog__, __version__


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _client(args: argparse.Namespace):
    from .client import Client

    return Client(
        attempts=args.attempts,
        timeout=getattr(args, "timeout", None),
        drop_auth_providers=not args.all_providers,
    )


def _write(text: str) -> None:
    sys.stdout.write(text)
    sys.stdout.flush()


def _message(reply: Any) -> str:
    try:
        return reply.choices[0].message.content or ""
    except Exception:
        return str(reply)


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_ask(args: argparse.Namespace) -> int:
    client = _client(args)
    prompt = " ".join(args.prompt) if args.prompt else sys.stdin.read().strip()
    if not prompt:
        print("devsllm: nothing to ask (pass text or pipe it in)", file=sys.stderr)
        return 2

    messages: List[Dict[str, str]] = []
    if args.system:
        messages.append({"role": "system", "content": args.system})
    messages.append({"role": "user", "content": prompt})

    kwargs: Dict[str, Any] = {}
    if args.max_tokens:
        kwargs["max_tokens"] = args.max_tokens
    if args.temperature is not None:
        kwargs["temperature"] = args.temperature

    try:
        if args.stream:
            for chunk in client.chat.completions.create(
                model=args.model, messages=messages, stream=True, **kwargs
            ):
                piece = getattr(getattr(chunk.choices[0], "delta", None), "content", None)
                if piece:
                    _write(piece)
            _write("\n")
        else:
            reply = client.chat.completions.create(model=args.model, messages=messages, **kwargs)
            if args.json:
                print(json.dumps(_as_dict(reply), indent=2, default=str))
            else:
                print(_message(reply))
    except Exception as exc:  # noqa: BLE001 - surface, do not traceback
        print(f"\ndevsllm: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    client = _client(args)
    history: List[Dict[str, str]] = []
    if args.system:
        history.append({"role": "system", "content": args.system})
    print(f"{__prog__} chat — model={args.model} · Ctrl-C / 'exit' to quit", file=sys.stderr)
    while True:
        try:
            line = input("you › ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line in {"exit", "quit", ":q"}:
            return 0
        history.append({"role": "user", "content": line})
        _write("bot › ")
        answer: List[str] = []
        try:
            for chunk in client.chat.completions.create(
                model=args.model, messages=history, stream=True
            ):
                piece = getattr(getattr(chunk.choices[0], "delta", None), "content", None)
                if piece:
                    answer.append(piece)
                    _write(piece)
            _write("\n")
        except Exception as exc:  # noqa: BLE001
            print(f"[error] {type(exc).__name__}: {exc}", file=sys.stderr)
            history.pop()
            continue
        history.append({"role": "assistant", "content": "".join(answer)})


def cmd_models(args: argparse.Namespace) -> int:
    client = _client(args)
    table = client.models(refresh=args.refresh)
    if args.json:
        print(json.dumps(table, indent=2))
        return 0
    total = 0
    for provider, names in sorted(table.items()):
        print(f"\n{provider}  ({len(names)})")
        for name in names:
            print(f"    {name}")
        total += len(names)
    print(f"\n{total} model ids across {len(table)} providers")
    return 0


def cmd_providers(args: argparse.Namespace) -> int:
    client = _client(args)
    rows = client.inventory() if hasattr(client, "inventory") else None
    if rows is None:
        rows = [
            {"provider": name, "routable": name in client.available()}
            for name in sorted(client.get_chat_providers())
        ]
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    width = max(len(r["provider"]) for r in rows) if rows else 10
    for row in rows:
        flag = "eligible" if row.get("routable") else "excluded/opt-in"
        print(f"{row['provider']:<{width}}  {flag}")
    ready = sum(1 for r in rows if r.get("routable"))
    print(f"\n{ready}/{len(rows)} providers eligible (not a live health check)")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .api import serve

    return serve(host=args.host, port=args.port, attempts=args.attempts, timeout=args.timeout)


def cmd_version(_: argparse.Namespace) -> int:
    print(f"{__prog__} {__version__}")
    return 0


def _as_dict(reply: Any) -> Dict[str, Any]:
    for attr in ("model_dump", "dict", "to_dict"):
        method = getattr(reply, attr, None)
        if callable(method):
            try:
                return method()
            except Exception:
                pass
    return {"content": _message(reply)}


# --------------------------------------------------------------------------- #
# parser
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=__prog__,
        description="DevsLLM — free text providers behind one interface.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"{__prog__} {__version__}")
    sub = parser.add_subparsers(dest="command")

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("-m", "--model", default="auto", help="'auto', 'Provider/model', or a model id")
        p.add_argument("-a", "--attempts", type=int, default=5, help="failover budget (default 5)")
        p.add_argument("--timeout", type=float, default=25.0, help="seconds per attempt (default 25)")
        p.add_argument("--debug", action="store_true", help="show provider debug output")
        p.add_argument("--all-providers", action="store_true", help="include providers that need API keys")

    ask = sub.add_parser("ask", help="one-shot prompt")
    common(ask)
    ask.add_argument("prompt", nargs="*", help="prompt text (or pipe on stdin)")
    ask.add_argument("-s", "--system", help="system prompt")
    ask.add_argument("--stream", action="store_true", help="stream tokens as they arrive")
    ask.add_argument("--max-tokens", type=int, dest="max_tokens")
    ask.add_argument("-t", "--temperature", type=float)
    ask.add_argument("--json", action="store_true", help="print the raw response object")
    ask.set_defaults(func=cmd_ask)

    chat = sub.add_parser("chat", help="interactive multi-turn REPL")
    common(chat)
    chat.add_argument("-s", "--system", help="system prompt")
    chat.set_defaults(func=cmd_chat)

    models = sub.add_parser("models", help="list model ids per provider")
    common(models)
    models.add_argument("--refresh", action="store_true", help="re-probe the live catalogue")
    models.add_argument("--json", action="store_true")
    models.set_defaults(func=cmd_models)

    providers = sub.add_parser("providers", help="provider inventory")
    common(providers)
    providers.add_argument("--json", action="store_true")
    providers.set_defaults(func=cmd_providers)

    serve_p = sub.add_parser("serve", help="run the OpenAI-compatible HTTP server")
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8099)
    serve_p.add_argument("-a", "--attempts", type=int, default=5)
    serve_p.add_argument("--timeout", type=float, default=25.0)
    serve_p.set_defaults(func=cmd_serve)

    version = sub.add_parser("version", help="print the version")
    version.set_defaults(func=cmd_version)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "debug", False):
        try:
            from litprinter import ic as _ic

            _ic.enable()
        except Exception:
            pass
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

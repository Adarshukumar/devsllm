"""CLI tests — parser shape and offline command paths."""

from __future__ import annotations

import pytest

from devsllm import cli


def test_version_command(capsys):
    assert cli.main(["version"]) == 0
    assert "devsllm" in capsys.readouterr().out


def test_no_command_prints_help(capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert "ask" in out and "serve" in out


def test_parser_defaults():
    args = cli.build_parser().parse_args(["ask", "hello"])
    assert args.command == "ask"
    assert args.model == "auto"
    assert args.attempts == 5
    assert args.timeout == 25.0
    assert args.prompt == ["hello"]


def test_empty_prompt_is_a_usage_error(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", __import__("io").StringIO(""))
    assert cli.main(["ask"]) == 2
    assert "nothing to ask" in capsys.readouterr().err


def test_ask_streams_from_a_fake_client(monkeypatch, capsys):
    from tests.test_client import FakeProvider, _chunk

    fake = FakeProvider(text="streamed")
    raw = fake.create(model="m", messages=[], stream=True)
    monkeypatch.setattr("devsllm.cli._client", lambda args: _StubClient(raw))
    assert cli.main(["ask", "--stream", "hi"]) == 0
    assert "hello" in capsys.readouterr().out


class _StubCompletions:
    def __init__(self, chunks):
        self._chunks = chunks

    def create(self, **_kwargs):
        return self._chunks  # already an iterator


class _StubClient:
    def __init__(self, chunks):
        self.chat = type("Chat", (), {"completions": _StubCompletions(chunks)})()

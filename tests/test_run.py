"""The runner unloads the local model often enough to keep the server's size bounded, sends
nothing without --send, and stops a Claude run at the first call that fails."""

import json

import pytest

from skill_vs_harness import run
from skill_vs_harness.client import CallError, Log
from skill_vs_harness.report import analyse
from skill_vs_harness.reports import make_pairs, pair_to_json


def test_the_model_is_unloaded_after_every_few_requests(monkeypatch):
    unloaded, sent = [], []
    monkeypatch.setattr(run, "unload", lambda base_url, model: unloaded.append((base_url, model)))
    complete = run.unloading(lambda body: sent.append(body) or {}, "http://x/v1", "m", every=4)
    for i in range(10):
        complete({"i": i})
    assert [b["i"] for b in sent] == list(range(10))
    assert unloaded == [("http://x/v1", "m")] * 2


def write_pairs(tmp_path, n=2):
    path = tmp_path / "pairs.jsonl"
    pairs = make_pairs(n, seed=5, n_fillers=4, prefix="r-")
    path.write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in pairs))
    return path


def claude_run(tmp_path, *extra):
    pairs, log = write_pairs(tmp_path), tmp_path / "log.jsonl"
    run.main(
        ["run", "--pairs", str(pairs), "--log", str(log), "--claude", "claude-haiku-5-5", *extra]
    )
    return pairs, log


def test_a_dry_run_for_a_claude_model_sends_nothing(tmp_path, capsys):
    _, log = claude_run(tmp_path)
    assert "0 calls made" in capsys.readouterr().out and not log.exists()


def test_a_claude_run_stops_at_the_first_call_that_fails(tmp_path, monkeypatch):
    sent = []

    def complete(body):
        if len(sent) == 2:
            raise CallError("usage limit reached")
        sent.append(body)
        return {"content": "<none/>", "finish_reason": "end_turn", "usage": {}}

    monkeypatch.setattr(run, "cli_completion", lambda tool, folder: complete)
    with pytest.raises(SystemExit, match="stopped after 2 calls"):
        claude_run(tmp_path, "--tool", "unused", "--send")
    assert len(Log(tmp_path / "log.jsonl").records) == 2


def test_a_claude_run_through_the_tool_is_read_back_by_the_report(tmp_path, tool):
    pairs, log = claude_run(tmp_path, "--tool", tool, "--send")
    summary = analyse(run.load_pairs(pairs), Log(log))
    assert summary["complete"] == 2 and summary["calls"]["open"]["calls"] == 4

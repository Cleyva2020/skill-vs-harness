"""Calls to a Claude model are made exactly as part 3 of PREDICTIONS.md registers them."""

import json
import os
from pathlib import Path

import pytest

from skill_vs_harness.client import (
    CALL_ENV,
    CallError,
    ClaudeSettings,
    Log,
    Settings,
    call_env,
    cli_completion,
    request_body,
    settings_of,
)
from skill_vs_harness.harness import Harness
from skill_vs_harness.reports import make_pairs

HAIKU = ClaudeSettings("claude-haiku-5-5")
FLAGS = ["--tools", "", "--system-prompt", "", "--setting-sources", "", "--effort", "low"]
FLAGS += ["--output-format", "json", "--no-session-persistence", "--strict-mcp-config"]


@pytest.fixture
def folder(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    return empty


def test_the_local_model_s_requests_are_unchanged():
    assert request_body(Settings(), "judge", "p", 7) == {
        "model": "qwen3.5:4b",
        "temperature": 0.7,
        "top_p": 0.95,
        "reasoning_effort": "none",
        "max_tokens": 300,
        "seed": 7,
        "messages": [{"role": "user", "content": "p"}],
    }


def test_a_call_runs_the_registered_command_from_an_empty_folder(tool, folder, monkeypatch):
    monkeypatch.setenv("NOT_PASSED_ON", "1")
    body = request_body(HAIKU, "judge", "Judge this.", 7)
    assert body == {
        "model": "claude-haiku-5-5",
        "effort": "low",
        "system": "",
        "seed": 7,
        "messages": [{"role": "user", "content": "Judge this."}],
    }
    reply = cli_completion(tool, folder)(body)
    seen = json.loads(reply["content"])
    assert seen["args"] == ["-p", "Judge this.", "--model", "claude-haiku-5-5", *FLAGS]
    assert Path(seen["cwd"]).resolve() == folder.resolve()
    assert {"PATH", "TERM"} <= set(seen["env"]) and "NOT_PASSED_ON" not in seen["env"]
    assert reply["usage"]["prompt_tokens"] == 595 and reply["usage"]["completion_tokens"] == 7
    assert reply["tool"] == {"version": "9.9.9 (stand-in)", "model": "claude-haiku-5-5"}


@pytest.mark.parametrize("config", [None, "second-config-folder"])
def test_a_call_s_environment_holds_only_the_names_in_call_env(tool, folder, monkeypatch, config):
    monkeypatch.setenv("NOT_PASSED_ON", "1")
    if config:
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", config)
    else:
        monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    env = call_env()
    assert CALL_ENV == ("HOME", "USER", "LOGNAME", "CLAUDE_CONFIG_DIR")
    assert set(env) == {k for k in CALL_ENV if k in os.environ} | {"PATH", "TERM"}
    assert env.get("CLAUDE_CONFIG_DIR") == config
    assert env["PATH"] == "/usr/bin:/bin" and env["TERM"] == "dumb"
    seen = json.loads(cli_completion(tool, folder)(request_body(HAIKU, "judge", "p", 7))["content"])
    assert ("CLAUDE_CONFIG_DIR" in seen["env"]) == bool(config)


@pytest.mark.parametrize("prompt", ["ERROR in the reply", "OTHER model answers", "-a dash"])
def test_a_call_that_fails_raises(tool, folder, prompt):
    with pytest.raises(CallError):
        cli_completion(tool, folder)(request_body(HAIKU, "judge", prompt, 7))


def test_the_call_folder_must_stay_empty(tool, folder):
    (folder / "CLAUDE.md").write_text("instructions")
    with pytest.raises(CallError):
        cli_completion(tool, folder)(request_body(HAIKU, "judge", "p", 7))


def test_a_call_that_fails_leaves_the_log_as_it_was(tmp_path):
    def fail(body):
        raise CallError("usage limit reached")

    pair = make_pairs(1, seed=3, n_fillers=4, prefix="c-")[0]
    log = Log(tmp_path / "log.jsonl")
    with pytest.raises(CallError):
        Harness(log, fail, HAIKU).records("open", pair, "sound")
    assert not log.records and not log.path.exists()


def test_a_log_gives_back_the_settings_it_was_made_with(tool, folder, tmp_path):
    pair = make_pairs(1, seed=3, n_fillers=4, prefix="c-")[0]
    Harness(Log(tmp_path / "log.jsonl"), cli_completion(tool, folder), HAIKU).records(
        "open", pair, "sound"
    )
    log = Log(tmp_path / "log.jsonl")
    record = next(iter(log.records.values()))
    assert record["tool"]["model"] == "claude-haiku-5-5" and "max_tokens" not in record["request"]
    assert settings_of(log) == HAIKU and settings_of(Log(tmp_path / "none.jsonl")) == Settings()

"""Two small clients, one for Ollama's OpenAI-compatible chat endpoint and one for Claude models
through their command-line tool, and the append-only call log.

Every request is identified by the SHA-256 of its full JSON body (model, settings, seed and
message), so a rerun never repeats a call it already made and the analysis reproduces from the
log alone, without a model.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

Completion = Callable[[dict], dict]  # request body -> {"content", "finish_reason", "usage"}


@dataclass(frozen=True)
class Settings:
    """Sampling settings pinned for every request; thinking is switched off."""

    model: str = "qwen3.5:4b"
    temperature: float = 0.7
    top_p: float = 0.95
    reasoning_effort: str = "none"

    def body(self, op: str, prompt: str, seed: int) -> dict:
        messages = [{"role": "user", "content": prompt}]
        return {**asdict(self), "max_tokens": MAX_TOKENS[op], "seed": seed, "messages": messages}


@dataclass(frozen=True)
class ClaudeSettings:
    """A Claude model through its command-line tool (part 3 of PREDICTIONS.md): the tool's own
    sampling, which cannot be set, its lowest effort, an empty system message, no reply limit.
    The seed is never sent; it stays in the body so that each pair's calls are its own."""

    model: str
    effort: str = "low"
    system: str = ""

    def body(self, op: str, prompt: str, seed: int) -> dict:
        return {**asdict(self), "seed": seed, "messages": [{"role": "user", "content": prompt}]}


MAX_TOKENS = {"open": 800, "guided": 800, "map": 400, "judge": 300}


def seed_for(*parts: object) -> int:
    """A stable 31-bit seed from a call's identity, so reruns sample identically."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def request_body(settings: Settings | ClaudeSettings, op: str, prompt: str, seed: int) -> dict:
    return settings.body(op, prompt, seed)


def request_key(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def http_completion(base_url: str, timeout: float = 600) -> Completion:
    """POST to {base_url}/chat/completions and keep what the log needs."""

    def complete(body: dict) -> dict:
        request = urllib.request.Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        start = time.monotonic()
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
        choice = data["choices"][0]
        return {
            "content": choice["message"].get("content") or "",
            "finish_reason": choice.get("finish_reason"),
            "usage": data.get("usage", {}),
            "elapsed_s": round(time.monotonic() - start, 2),
        }

    return complete


class CallError(RuntimeError):
    """A call came back with an error: the run stops at once, and nothing is logged for it."""


# Passed on to the tool when set: it finds its sign-in through these. CLAUDE_CONFIG_DIR names a
# config folder other than the default one.
CALL_ENV = ("HOME", "USER", "LOGNAME", "CLAUDE_CONFIG_DIR")
TOKENS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def call_env() -> dict[str, str]:
    """The whole environment of a call: the names in CALL_ENV that are set, and a fixed PATH and
    TERM."""
    passed = {k: os.environ[k] for k in CALL_ENV if k in os.environ}
    return passed | {"PATH": "/usr/bin:/bin", "TERM": "dumb"}


def cli_completion(tool: str, folder: Path, timeout: float = 900) -> Completion:
    """One call through Claude's command-line tool at `tool`: one fresh conversation with no
    tools, no MCP servers, no settings and no saved session, run from the empty `folder` with only
    the environment the sign-in needs. Any error raises CallError; nothing is retried."""
    env = call_env()
    version = subprocess.run(
        [tool, "--version"], env=env, capture_output=True, text=True, check=True
    ).stdout.strip()

    def complete(body: dict) -> dict:
        prompt = body["messages"][0]["content"]
        if any(folder.iterdir()) or prompt.startswith("-"):
            raise CallError(f"the call folder {folder} is not empty, or the prompt starts with -")
        args = [tool, "-p", prompt, "--model", body["model"], "--tools", ""]
        args += ["--system-prompt", body["system"], "--setting-sources", ""]
        args += ["--effort", body["effort"], "--output-format", "json"]
        args += ["--no-session-persistence", "--strict-mcp-config"]
        start = time.monotonic()
        try:
            done = subprocess.run(
                args, cwd=folder, env=env, capture_output=True, text=True, timeout=timeout
            )
            data = json.loads(done.stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as error:
            raise CallError(f"no reply from the tool: {error}") from error
        used = sorted(data.get("modelUsage", {}))
        if done.returncode or data.get("is_error") or used != [body["model"]]:
            text = str(data.get("result", ""))[:500]
            raise CallError(f"exit {done.returncode}, models {used}: {text}")
        usage = {k: data["usage"].get(k, 0) for k in TOKENS}
        usage["thinking_tokens"] = (
            data["usage"].get("output_tokens_details", {}).get("thinking_tokens", 0)
        )
        usage["prompt_tokens"] = sum(usage[k] for k in TOKENS[:3])
        usage["completion_tokens"] = usage["output_tokens"]
        return {
            "content": data["result"],
            "finish_reason": data.get("stop_reason"),
            "usage": usage,
            "elapsed_s": round(time.monotonic() - start, 2),
            "tool": {"version": version, "model": used[0]},
        }

    return complete


def unload(base_url: str, model: str) -> None:
    """Ask Ollama to unload the model now: its prefix cache grows with every request otherwise."""
    native = base_url.rstrip("/").removesuffix("/v1")
    body = json.dumps({"model": model, "keep_alive": 0}).encode()
    request = urllib.request.Request(f"{native}/api/generate", data=body)
    urllib.request.urlopen(request, timeout=60).read()


def settings_of(log: Log) -> Settings | ClaudeSettings:
    """The settings a log's calls were made with, as its first record gives them."""
    request = next(iter(log.records.values()), {}).get("request", {})
    if "effort" in request:
        return ClaudeSettings(**{k: request[k] for k in ("model", "effort", "system")})
    fields = ("model", "temperature", "top_p", "reasoning_effort")
    return Settings(**{k: request[k] for k in fields}) if request else Settings()


class Log:
    """Append-only JSONL, one record per model call, keyed by the request's hash. Records are
    never edited; a call already in the log is not made again."""

    def __init__(self, path: Path):
        self.path = path
        self.records: dict[str, dict] = {}
        if path.exists():
            for line in path.read_text().splitlines():
                record = json.loads(line)
                self.records[record["key"]] = record

    def add(self, record: dict) -> None:
        assert record["key"] not in self.records, "the log is append-only"
        self.records[record["key"]] = record
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")

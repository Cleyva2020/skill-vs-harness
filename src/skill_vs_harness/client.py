"""A small client for Ollama's OpenAI-compatible chat endpoint, and the append-only call log.

Every request is identified by the SHA-256 of its full JSON body (model, sampling settings, seed
and message), so a rerun never repeats a call it already made and the analysis reproduces from
the log alone, without a model server.
"""

from __future__ import annotations

import hashlib
import json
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


MAX_TOKENS = {"open": 800, "guided": 800, "map": 400, "judge": 300}


def seed_for(*parts: object) -> int:
    """A stable 31-bit seed from a call's identity, so reruns sample identically."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(digest[:8], 16) & 0x7FFFFFFF


def request_body(settings: Settings, op: str, prompt: str, seed: int) -> dict:
    messages = [{"role": "user", "content": prompt}]
    return {**asdict(settings), "max_tokens": MAX_TOKENS[op], "seed": seed, "messages": messages}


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


def unload(base_url: str, model: str) -> None:
    """Ask Ollama to unload the model now: its prefix cache grows with every request otherwise."""
    native = base_url.rstrip("/").removesuffix("/v1")
    body = json.dumps({"model": model, "keep_alive": 0}).encode()
    request = urllib.request.Request(f"{native}/api/generate", data=body)
    urllib.request.urlopen(request, timeout=60).read()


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

"""A stand-in for Claude's command-line tool, so that no test ever calls a model."""

import stat

import pytest

STAND_IN = """#!/usr/bin/env python3
import json, os, sys

args = sys.argv[1:]
if args == ["--version"]:
    print("9.9.9 (stand-in)")
    sys.exit(0)
prompt, model = args[args.index("-p") + 1], args[args.index("--model") + 1]
seen = {"args": args, "cwd": os.getcwd(), "env": sorted(os.environ)}
usage = {"input_tokens": 3, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 592,
         "output_tokens": 7, "output_tokens_details": {"thinking_tokens": 0}}
used = "claude-other" if "OTHER" in prompt else model
print(json.dumps({"is_error": "ERROR" in prompt, "result": json.dumps(seen), "usage": usage,
                  "stop_reason": "end_turn", "modelUsage": {used: {}}}))
"""


@pytest.fixture
def tool(tmp_path):
    """The path of a stand-in tool that answers every call with what it was given."""
    path = tmp_path / "claude"
    path.write_text(STAND_IN)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)

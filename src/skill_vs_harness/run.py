"""Make the pairs, and run the four reviewers on them.

Without --send, `run` only checks the run plan against the log and reports how many calls are
missing: it sends nothing and needs no model server. With --send it makes the missing calls, one
at a time, pair by pair, and with --unload it unloads the model after every four requests and
after each reviewer of each pair.

    python -m skill_vs_harness.run pairs --n 12 --seed 20261211 --fillers 4 --prefix pilot- \
        --out results/pilot/pairs.jsonl
    python -m skill_vs_harness.run run --pairs results/pilot/pairs.jsonl \
        --log results/pilot/log.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from skill_vs_harness.client import Completion, Log, Settings, http_completion, unload
from skill_vs_harness.harness import ARMS, COPIES, Harness
from skill_vs_harness.reports import make_pairs, pair_from_json, pair_to_json

BASE_URL = "http://localhost:11434/v1"
UNLOAD_EVERY = 4  # the server grew from 4.1 to 6.1 GB within 12 requests before an unload


def load_pairs(path: Path) -> list:
    return [pair_from_json(json.loads(line)) for line in path.read_text().splitlines()]


def unloading(completion: Completion, base_url: str, model: str, every: int) -> Completion:
    """Pass each request on, and unload the model after every `every` of them, so the server's
    size stays bounded however many calls one reviewer makes. It changes no request."""
    sent = 0

    def complete(body: dict) -> dict:
        nonlocal sent
        reply = completion(body)
        sent += 1
        if sent % every == 0:
            unload(base_url, model)
        return reply

    return complete


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("pairs")
    make.add_argument("--n", type=int, required=True)
    make.add_argument("--seed", type=int, required=True)
    make.add_argument("--fillers", type=int, required=True)
    make.add_argument("--prefix", required=True)
    make.add_argument("--out", type=Path, required=True)
    run = sub.add_parser("run")
    run.add_argument("--pairs", type=Path, required=True)
    run.add_argument("--log", type=Path, required=True)
    run.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    run.add_argument("--first", type=int, default=1, help="1-based index of the first pair")
    run.add_argument("--last", type=int, default=None, help="1-based index of the last pair")
    run.add_argument("--send", action="store_true", help="make the missing calls")
    run.add_argument("--unload", action="store_true", help="unload the model often (see above)")
    run.add_argument("--base-url", default=BASE_URL)
    args = parser.parse_args(argv)

    if args.command == "pairs":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        pairs = make_pairs(args.n, args.seed, args.fillers, args.prefix)
        args.out.write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in pairs))
        print(f"{len(pairs)} pairs -> {args.out}")
        return

    pairs = load_pairs(args.pairs)[args.first - 1 : args.last]
    log = Log(args.log)
    before = len(log.records)
    settings = Settings()
    completion = http_completion(args.base_url) if args.send else None
    if completion and args.unload:
        completion = unloading(completion, args.base_url, settings.model, UNLOAD_EVERY)
    harness = Harness(log, completion, settings)
    for pair in pairs:
        for arm in args.arms:
            for copy in COPIES:
                harness.records(arm, pair, copy)
            if args.send and args.unload:  # the server grows with every request until unloaded
                unload(args.base_url, harness.settings.model)
        if args.send:
            print(f"{pair.pair_id}: {len(log.records) - before} calls made so far", file=sys.stderr)
    note = "" if args.send else " (a walk pair's judge calls are counted once its map call exists)"
    made = len(log.records) - before
    print(f"{len(pairs)} pairs; {made} calls made; {len(harness.missing)} missing{note}")


if __name__ == "__main__":
    main()

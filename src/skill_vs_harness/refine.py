"""Part 4 of PREDICTIONS.md: the open reviewer writes its own rules, one kind of link at a time.

At each stage the reviewer, with its current rules, reviews the stage's training pairs; the log of
that review goes to the same model, which proposes one rule; a gate on the validation pairs keeps
or drops it. The two arms differ only in what their gate counts. Calls are looked up by request,
so the arms share every reply until their rules differ. The pilot also reviews its pairs a second
time with no rules, to measure how often a pair's score changes when nothing does (Amendment 1).
Without --send nothing is sent.

    python -m skill_vs_harness.refine pilot --dir results/part4-pilot --send --unload
    python -m skill_vs_harness.refine run --dir results/part4 --send --unload [--every]
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from math import comb
from pathlib import Path

from skill_vs_harness import prompts
from skill_vs_harness.client import Log, Settings, http_completion, request_key, seed_for
from skill_vs_harness.harness import COPIES, Harness, outcomes, parse
from skill_vs_harness.reports import (
    KINDS,
    SETTING_NAMES,
    SETTINGS,
    make_pair,
    pair_from_json,
    pair_to_json,
)
from skill_vs_harness.run import BASE_URL, unloading
from skill_vs_harness.scoring import Outcome, outcome
from skill_vs_harness.settings_check import NEW

SPLIT_SEED, PAIRS_SEED, PILOT_SEED = 20261213, 20261214, 20261215
PER = {"training": 4, "validation": 12, "test": 6}  # pairs per setting and kind (Amendment 1)
MOST = 4248  # calls the run makes at most: 2 arms x 6 stages x 210, and 4 x 432 on the test pairs
GATES = {
    "D": lambda o: o.catch - o.alarm,
    "false alarm": lambda o: -o.alarm,
    "catch": lambda o: o.catch,
}
ARMS = ("D", "false alarm")  # the catch gate's decision is recorded, and it has no arm
RESULT = {("sound", 0): "rightly silent", ("sound", 1): "false alarm"}
RESULT |= {("flawed", 0): "missed", ("flawed", 1): "caught"}
INSTRUCTION = "Follow these rules to review the report below."
PROPOSE = """You review research reports for problems. Below are the rules you now follow and a \
log of your reviews of one kind of link: a claim and the sentence or table row it rests on. Each \
link appears twice in a row, first as it stands in a sound report, then as it stands in a copy of \
that report in which the link is broken. Each entry gives the claim, its evidence, whether you \
flagged the link, and the result: caught (broken, and you flagged it), missed (broken, and you did \
not), false alarm (sound, and you flagged it) or rightly silent (sound, and you did not).

<rules>
{rules}
</rules>

<log>
{log}
</log>

Write one new rule, of at most 40 words, that would have avoided the mistakes in this log without \
losing its catches. Reply with nothing but the rule, inside <rule></rule> tags."""


class MissingCallError(Exception):
    """A call the next step needs is not in the log, and nothing is being sent."""


def split() -> dict[str, list[str]]:
    """The original four settings validate; a seeded shuffle of the new eight gives two training
    settings and six test settings."""
    shuffled = random.Random(SPLIT_SEED).sample(list(NEW), len(NEW))
    return {"training": shuffled[:2], "validation": list(SETTING_NAMES), "test": shuffled[2:]}


def make(seed: int, per: dict, kinds: tuple = KINDS, prefix: str = "") -> list:
    """`per[role]` pairs for each setting of the role and each kind, edited on the claim and on
    the evidence in turn. The generator's table of settings must hold the new eight."""
    return [
        make_pair(f"{prefix}{role}-{name}-{kind}-{i}", f"{seed}-{role}-{name}-{kind}-{i}", name,
                  kind, ("claim", "evidence")[i % 2], 12)
        for role, n in per.items() for name in split()[role] for kind in kinds for i in range(n)
    ]  # fmt: skip


def numbered(rules: list[str]) -> str:
    return "\n".join(f"{i}. {rule}" for i, rule in enumerate(rules, 1))


def reviewer_prompt(rules: list[str], report: str) -> str:
    """The open prompt, with the rules in front the way the guided prompt puts its guide."""
    head = f"{INSTRUCTION}\n\n<rules>\n{numbered(rules)}\n</rules>\n\n" if rules else ""
    return head + prompts.open_prompt(report)


def reviewed(harness: Harness, rules: list[str], pairs: list) -> list[Outcome]:
    flags = {}
    for pair in pairs:
        for copy in COPIES:
            report = getattr(pair, copy)
            context = {"spans": list(report.spans)}
            record = harness.call("open", pair, copy, reviewer_prompt(rules, report.text), context)
            flags[pair.pair_id, copy] = record and [
                frozenset(i["spans"]) for i in record["items"] if i["ok"]
            ]
    if None in flags.values():
        raise MissingCallError
    return [outcome(p, flags[p.pair_id, "sound"], flags[p.pair_id, "flawed"]) for p in pairs]


def log_text(pairs: list, results: list[Outcome]) -> str:
    """For each copy: the planted link, whether the reviewer flagged it, and the checked result.
    It says where and whether, never why."""
    entries = []
    for pair, o in zip(pairs, results, strict=True):
        for copy, flagged in (("sound", o.alarm), ("flawed", o.catch)):
            spans = getattr(pair, copy).spans
            entries.append(
                f"Claim: {spans[pair.broken.claim]}\nEvidence: {spans[pair.broken.evidence]}\n"
                f"You flagged it: {('no', 'yes')[flagged]}\nResult: {RESULT[copy, flagged]}"
            )
    return "\n\n".join(entries)


def rule_of(reply: str) -> str | None:
    """The reply's first <rule>, if it holds 1 to 40 words."""
    found = re.search(r"<rule>(.*?)</rule>", reply, re.S | re.I)
    words = found.group(1).split() if found else []
    return " ".join(words) if 0 < len(words) <= 40 else None


def sent(harness: Harness, body: dict, fields: dict, read) -> dict:
    """The log's record of this request, made now if it is missing and a completion is given;
    `read` turns the reply into the record's parsed fields."""
    key = request_key(body)
    if key not in harness.log.records:
        if harness.complete is None:
            harness.missing.add(key)
            raise MissingCallError
        reply = harness.complete(body)
        request = {k: v for k, v in body.items() if k != "messages"}
        kept = {k: reply.get(k) for k in ("finish_reason", "usage", "elapsed_s")}
        content = {"reply": reply["content"], **read(reply["content"])}
        harness.log.add({"key": key, **fields, "request": request} | kept | content)
    return harness.log.records[key]


def proposal(harness: Harness, name: str, rules: list[str], log: str) -> str | None:
    """One rule from the log, with one retry if the reply holds none; logged like a review."""
    prompt = PROPOSE.format(rules=numbered(rules) or "None yet.", log=log)
    for attempt in (1, 2):
        body = harness.settings.body("open", prompt, seed_for(name, "propose", attempt, prompt))
        fields = {"op": "propose", "pair": name, "attempt": attempt}
        if rule := sent(harness, body, fields, lambda reply: {"rule": rule_of(reply)})["rule"]:
            return rule
    return None


def again(harness: Harness, pairs: list) -> list[Outcome]:
    """The pilot's second review with no rules: the same prompts, each call with a second seed,
    the call's identity with the word "again" added."""
    flags = {}
    for pair in pairs:
        for copy in COPIES:
            report = getattr(pair, copy)
            prompt, context = prompts.open_prompt(report.text), {"spans": list(report.spans)}
            body = harness.settings.body(
                "open", prompt, seed_for(pair.pair_id, "open", prompt, "again")
            )
            fields = {"op": "open", "pair": pair.pair_id, "copy": copy, "again": True}
            record = sent(harness, body, fields, lambda reply, c=context: parse("open", reply, c))
            flags[pair.pair_id, copy] = [frozenset(i["spans"]) for i in record["items"] if i["ok"]]
    return [outcome(p, flags[p.pair_id, "sound"], flags[p.pair_id, "flawed"]) for p in pairs]


def gates(before: list[Outcome], after: list[Outcome]) -> dict:
    """Per gate, the validation pairs whose score the candidate raises and lowers, a one-sided
    exact sign test, and the decision: accept if more rise than fall and p < 0.05."""
    decisions = {}
    for name, score in GATES.items():
        up = sum(score(a) > score(b) for b, a in zip(before, after, strict=True))
        down = sum(score(a) < score(b) for b, a in zip(before, after, strict=True))
        p = sum(comb(up + down, k) for k in range(up, up + down + 1)) / 2 ** (up + down)
        decisions[name] = {"improve": up, "worsen": down, "p": p, "accept": up > down and p < 0.05}
    return decisions


def arm(harness: Harness, gate: str, groups: dict) -> list[dict]:
    """One arm's six stages: each candidate, the three gates' decisions, the rules after it."""
    rules, stages = [], []
    for kind in KINDS:
        training, validation = groups["training", kind], groups["validation", kind]
        log = log_text(training, reviewed(harness, rules, training))
        stage = {"kind": kind, "candidate": proposal(harness, f"stage-{kind}", rules, log)}
        if stage["candidate"]:
            before = reviewed(harness, rules, validation)
            stage["gates"] = gates(
                before, reviewed(harness, [*rules, stage["candidate"]], validation)
            )
            if stage["gates"][gate]["accept"]:
                rules = [*rules, stage["candidate"]]
        stages.append(stage | {"rules": rules})
    return stages


def pilot(harness: Harness, pairs: list) -> dict:
    """With no rules, five proposals per kind, each from the log of 8 of the kind's 16 pairs; then
    the 32 pairs again with second seeds, and the three gates read as if that were a candidate's."""
    proposals, first = {}, {}
    for kind in ("number", "scope"):
        mine = [p for p in pairs if p.kind == kind]
        first[kind] = results = reviewed(harness, [], mine)
        for j in range(5):
            chosen = sorted(random.Random(f"{PILOT_SEED}-{kind}-{j}").sample(range(len(mine)), 8))
            log = log_text([mine[i] for i in chosen], [results[i] for i in chosen])
            proposals[f"{kind}-{j}"] = proposal(harness, f"pilot-{kind}-{j}", [], log)
    second = {kind: again(harness, [p for p in pairs if p.kind == kind]) for kind in first}
    noise = {kind: gates(first[kind], second[kind]) for kind in first}
    noise["all"] = gates([*first["number"], *first["scope"]], [*second["number"], *second["scope"]])
    return {"proposals": proposals, "again": noise}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("pilot", "run"))
    parser.add_argument("--dir", type=Path, required=True, help="for pairs.jsonl and log.jsonl")
    parser.add_argument("--send", action="store_true", help="make the missing calls")
    parser.add_argument("--unload", action="store_true", help="unload the model every 2 requests")
    parser.add_argument("--every", action="store_true", help="test after every accepted rule")
    args = parser.parse_args(argv)
    path = args.dir / "pairs.jsonl"
    if not path.exists():  # made once, before the first request
        SETTINGS.update(NEW)
        if args.command == "pilot":
            made = make(PILOT_SEED, {"training": 8}, ("number", "scope"), "pilot-")
        else:
            made = make(PAIRS_SEED, PER)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in made))
    pairs = [pair_from_json(json.loads(line)) for line in path.read_text().splitlines()]
    complete = http_completion(BASE_URL) if args.send else None
    if complete and args.unload:
        complete = unloading(complete, BASE_URL, Settings().model, 2)
    harness, start = Harness(Log(args.dir / "log.jsonl"), complete), time.monotonic()
    before = len(harness.log.records)
    try:
        if args.command == "pilot":
            result = pilot(harness, pairs)
        else:
            groups: dict = {}
            for pair in pairs:
                groups.setdefault((pair.pair_id.split("-")[0], pair.kind), []).append(pair)
            result = {gate: arm(harness, gate, groups) for gate in ARMS}
            test = [p for kind in KINDS for p in groups["test", kind]]
            if None in [*reviewed(harness, [], test), *outcomes(harness, "guided", test)]:
                raise MissingCallError
            finals = [stages[-1]["rules"] for stages in result.values()]
            after_each = [s["rules"] for stages in result.values() for s in stages]
            for rules in finals + (after_each if args.every else []):
                reviewed(harness, rules, test)
    except MissingCallError:
        sys.exit(f"{len(harness.missing)} calls the next step needs are missing; nothing was sent")
    made, seconds = len(harness.log.records) - before, time.monotonic() - start
    (args.dir / f"{args.command}.json").write_text(json.dumps(result, indent=1) + "\n")
    each = seconds / max(made, 1)
    print(f"{made} calls made in {seconds / 3600:.2f} hours, {each:.1f} s per call")
    if args.command == "pilot":
        held = sum(rule is not None for rule in result["proposals"].values())
        records = harness.log.records.values()
        first = sum(r.get("attempt") == 1 and bool(r["rule"]) for r in records if "rule" in r)
        print(f"{held} of 10 proposals hold a rule, {first} at the first reply (go if 9 hold one)")
        for group, decided in result["again"].items():  # pairs that rose and fell, and the decision
            print(group, {g: (d["improve"], d["worsen"], d["accept"]) for g, d in decided.items()})
        print(
            f"at this pace the run's {MOST} calls at most take about {MOST * each / 3600:.1f} hours"
        )


if __name__ == "__main__":
    main()

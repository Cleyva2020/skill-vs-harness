"""The four reviewers as operators over a fixed, numbered report, with code checks and a log.

The model never rewrites the report. Every operator returns typed items that cite span IDs, code
checks each item before it counts, and each call becomes one log record saying what was shown
(by hash), the reply, what was parsed, and why each item was kept or dropped:

    open    one call on the report                    -> findings that cite spans
    guided  the same call with guide.md in front      -> findings that cite spans
    walk    one `map` call, then one `judge` per link -> links judged "not supported"
    walk-map the same judge calls on the generator's own map
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence

from skill_vs_harness import prompts
from skill_vs_harness.client import (
    ClaudeSettings,
    Completion,
    Log,
    Settings,
    request_body,
    request_key,
    seed_for,
)
from skill_vs_harness.reports import Pair
from skill_vs_harness.scoring import Outcome, outcome

ARMS = ("open", "guided", "walk", "walk-map")
COPIES = ("sound", "flawed")
CHECKS = {
    "open": ["spans-exist"],
    "guided": ["spans-exist"],
    "map": ["spans-exist", "distinct", "not-repeated"],
    "judge": ["verdict", "quotes-found"],
}
FINDING = re.compile(r'<finding\s+spans\s*=\s*"([^"]*)"\s*>(.*?)</finding>', re.S | re.I)
LINK = re.compile(r'<link\s+claim\s*=\s*"([^"]*)"\s+evidence\s*=\s*"([^"]*)"\s*/?>', re.I)
VERDICT = re.compile(r"<verdict>\s*(supported|not supported)\s*</verdict>", re.I)


def quote(tag: str, reply: str) -> str:
    found = re.search(rf"<{tag}>(.*?)</{tag}>", reply, re.S | re.I)
    return found.group(1).strip() if found else ""


def normal(text: str) -> str:
    return " ".join(text.lower().strip(" \"'`.,;:").split())


def parse_findings(reply: str, spans: Sequence[str]) -> list[dict]:
    items = []
    for cited, text in FINDING.findall(reply):
        ids = [s.upper() for s in re.split(r"[\s,;]+", cited) if s]
        known = [s for s in ids if s in spans]
        reason = None if known else "unknown-span"
        items.append({"cited": ids, "spans": known, "text": text.strip(), "ok": bool(known)})
        items[-1]["reason"] = reason
    return items


def parse_links(reply: str, spans: Sequence[str]) -> list[dict]:
    items, seen = [], set()
    for claim, evidence in LINK.findall(reply):
        claim, evidence = claim.strip().upper(), evidence.strip().upper()
        reason = (
            "unknown-span"
            if claim not in spans or evidence not in spans
            else "same-span"
            if claim == evidence
            else "repeated"
            if (claim, evidence) in seen
            else None
        )
        seen.add((claim, evidence))
        items.append({"claim": claim, "evidence": evidence, "ok": reason is None, "reason": reason})
    return items


def parse_verdict(reply: str, claim: str, evidence: str) -> list[dict]:
    found = VERDICT.search(reply)
    if not found:
        return []
    verdict = found.group(1).lower()
    item = {"verdict": verdict, "claim_quote": quote("claim_quote", reply)}
    item["evidence_quote"] = quote("evidence_quote", reply)
    reason = None
    if verdict == "not supported":
        if not (item["claim_quote"] and item["evidence_quote"]):
            reason = "no-quote"
        elif not (
            normal(item["claim_quote"]) in normal(claim)
            and normal(item["evidence_quote"]) in normal(evidence)
        ):
            reason = "quote-not-found"
    return [{**item, "ok": reason is None, "reason": reason}]


def parse(op: str, reply: str, context: dict) -> dict:
    if op == "judge":
        items = parse_verdict(reply, context["claim"], context["evidence"])
    elif op == "map":
        items = parse_links(reply, context["spans"])
    else:
        items = parse_findings(reply, context["spans"])
    nothing = op in ("open", "guided") and re.search(r"<none\s*/?>", reply, re.I)
    status = "parsed" if items or nothing else "unparsed"
    return {"items": items, "status": status, "checks": CHECKS[op]}


class Harness:
    """Looks every call up in the log, and makes it only when a completion function is given."""

    def __init__(
        self,
        log: Log,
        complete: Completion | None = None,
        settings: Settings | ClaudeSettings | None = None,
    ):
        self.log, self.complete = log, complete
        self.settings = settings or Settings()
        self.missing: set[str] = set()  # keys of calls not in the log, when nothing is sent

    def call(self, op: str, pair: Pair, copy: str, prompt: str, context: dict) -> dict | None:
        seed = seed_for(pair.pair_id, op, prompt)
        body = request_body(self.settings, op, prompt, seed)
        key = request_key(body)
        if key in self.log.records:
            return self.log.records[key]
        if self.complete is None:
            self.missing.add(key)
            return None
        reply = self.complete(body)
        record = {
            "key": key,
            "op": op,
            "pair": pair.pair_id,
            "copy": copy,
            "spans": [context["claim_id"], context["evidence_id"]] if op == "judge" else None,
            "shown": hashlib.sha256(prompt.encode()).hexdigest(),
            "request": {k: v for k, v in body.items() if k != "messages"},
            "reply": reply["content"],
            "finish_reason": reply.get("finish_reason"),
            "usage": reply.get("usage", {}),
            "elapsed_s": reply.get("elapsed_s"),
            **({"tool": reply["tool"]} if "tool" in reply else {}),
            **parse(op, reply["content"], context),
        }
        self.log.add(record)
        return record

    def judged(self, pair: Pair, copy: str, links: list[tuple[str, str]]) -> list[dict | None]:
        spans = getattr(pair, copy).spans
        return [
            self.call(
                "judge",
                pair,
                copy,
                prompts.judge_prompt(spans[c], spans[e]),
                {"claim": spans[c], "evidence": spans[e], "claim_id": c, "evidence_id": e},
            )
            for c, e in links
        ]

    def records(self, arm: str, pair: Pair, copy: str) -> list[dict | None]:
        """Every call the arm makes on one copy, in order; None for a call not yet made."""
        report = getattr(pair, copy)
        context = {"spans": list(report.spans)}
        if arm in ("open", "guided"):
            prompt = (prompts.open_prompt if arm == "open" else prompts.guided_prompt)(report.text)
            return [self.call(arm, pair, copy, prompt, context)]
        if arm == "walk-map":
            return self.judged(pair, copy, [(link.claim, link.evidence) for link in pair.links])
        mapped = self.call("map", pair, copy, prompts.map_prompt(report.text), context)
        if mapped is None:
            return [None]
        links = [(i["claim"], i["evidence"]) for i in mapped["items"] if i["ok"]]
        return [mapped, *self.judged(pair, copy, links)]

    def flags(self, arm: str, pair: Pair, copy: str) -> list[frozenset[str]] | None:
        records = self.records(arm, pair, copy)
        if None in records:
            return None
        if arm in ("open", "guided"):
            return [frozenset(i["spans"]) for i in records[0]["items"] if i["ok"]]
        return [
            frozenset(r["spans"])
            for r in records
            if r["op"] == "judge"
            and any(i["verdict"] == "not supported" and i["ok"] for i in r["items"])
        ]


def outcomes(harness: Harness, arm: str, pairs: Sequence[Pair]) -> list[Outcome | None]:
    """One outcome per pair, or None where a call is missing from the log."""
    result = []
    for pair in pairs:
        sound, flawed = (harness.flags(arm, pair, copy) for copy in COPIES)
        result.append(None if sound is None or flawed is None else outcome(pair, sound, flawed))
    return result

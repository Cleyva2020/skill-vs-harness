"""Recount the registered results from the raw call logs.

This is a second implementation of the numbers that `make reproduce` derives with the
`skill_vs_harness` package, and it shares no code with that package. It reads the pairs and the
call logs in results/, rebuilds every prompt from the wording registered in PREDICTIONS.md, finds
each call by the hash of its prompt, parses every reply again, recomputes each quantity from its
definition in PREDICTIONS.md, prints it beside the value stored in the run's summary.json, and
exits with status 1 on any mismatch.

Conventions, where this script's method differs from the package's or the registered text leaves
a choice open:
- A call is found by its pair, its operator and the SHA-256 of the prompt rebuilt here, which the
  log stores as `shown`. A record whose prompt is rebuilt nowhere (the first pilot's map wording
  before its revision) is read by no reviewer, as in the package. The records of part 4's second
  pilot review store no prompt hash; each is found by its pair and copy.
- Replies are parsed here, and the parsed items stored in the log are not read. A quote of a "not
  supported" verdict is found in its span after both are lower-cased, runs of white space are
  joined, and spaces, quotation marks, backticks and the marks . , ; : are stripped from either
  end: the package's reading of "punctuation at either end".
- Means, interval ends and p-values are fractions. A verdict compares them exactly, so a mean or
  an interval end that equals a line exactly is decided as the registered words say.
- Bootstrap intervals (10,000 resamples, seed 0) draw their indices from numpy's default generator
  in the package's order, so that they can match to the last digit. Each resample's sum is an
  integer, and the 2.5% and 97.5% points are interpolated linearly between order statistics in
  fractions, as numpy's default quantile does in floating point.
- Sign-flip p-values convolve integer counts exactly. L4's two-sided sign test is a binomial tail
  here; it equals the sign-flip p of values of -1, 0 and 1.
- The six forms of part 5 read table figures as decimal fractions, so a gap of exactly 10 or 8
  points is never lost to rounding; only the implied spread of p misfit uses floating point,
  through the normal quantile.

Not covered, because the stored data cannot settle it or it is not a registered result:
- The settings check (results/settings-check): its expected verdicts depend on which wording of a
  setting each span shows, which only the generator's own tables record.
- Part 4's proposal prompts and training reviews: proposal records store no prompt hash, and
  their key depends on the exact request body the client sends. Each stage's candidate is read
  from the one proposal record of that stage, which suffices while both arms hold the same rules
  there (the script stops if they do not).
- Descriptions computed after the results that no prediction or note registers: the second look,
  the findings read again, the stops and the unloading rule, the subsets of the clash section, the
  map's lost links by how a dropped tag named them, prompt outliers, part 4's cut-off counts and
  part 4's kinds-by-measurement table, which summary.json does not store; and the sections
  headed "Computed after the results, not registered" at the end of each main run's report and of
  part 5's (src/skill_vs_harness/after.py), which summary.json does not store either.
- Wall-clock times and the pilot's timing, and the figures.
- S1's split of the units over the categories and the two readers' agreement, which part 5
  reports with no verdict; S1's verdict and each reader's share in A are recounted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np

RESULTS = Path(__file__).resolve().parent.parent / "results"
RESAMPLES = 10_000
ARMS = ("open", "guided", "walk", "walk-map")
COPIES = ("sound", "flawed")
KINDS = ("number", "arithmetic", "significance", "causal", "scope", "surrogate")
DESIGN_KINDS = ("causal", "scope", "surrogate")
SIDES = ("claim", "evidence")
CLAUDE_MAIN = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2")
CUT = "length"
CUT_OFF = ("length", "max_tokens")
FIVE_PERCENT = Fraction(1, 20)
JUDGMENT = ("scope", "surrogate")  # R3: where a written rule moved this model before

# ---------------------------------------------------------------------------------------------
# Prompts, as PREDICTIONS.md registers them (part 1; the map wording after its revision in part 2;
# the reviewer's rules of part 4)

REPORT = (
    "Below is a research report. Its sentences are numbered S1, S2, ... and its table rows "
    "T1, T2, ....\n\n<report>\n{report}</report>"
)
FINDINGS = (
    "List every problem that should change how far a reader trusts the report's claims. Write "
    "each problem on its own line in this form, citing the numbers of the sentences or rows "
    "involved (the numbers below are only an example):\n"
    '<finding spans="S31,T9">one sentence saying what is wrong</finding>\n'
    "If there is no such problem, write <none/>. Write nothing else."
)
MAP = (
    "List the claims the report makes about its results and what they mean. For each claim, find "
    "the one sentence or table row it rests on. Reply with nothing but one tag per claim, each on "
    "its own line, written exactly like these two examples, with angle brackets, a slash at the "
    "end and one number in each field (the numbers are only an example):\n"
    '<link claim="S31" evidence="T9"/>\n'
    '<link claim="S32" evidence="S30"/>\n'
    "Do not restate the claims or explain them."
)
GUIDE = """How to review a research report

1. List the claims the report makes about its results and what they mean.
2. For each claim, find the one sentence or table row it rests on.
3. Check the claim against that evidence, exactly as the claim is worded:
   - a number restated in the text must equal the number in the table;
   - a rate, difference or total must follow from the numbers it is computed from;
   - a result called significant needs a p-value below the stated threshold, and a result called \
not significant needs one at or above it;
   - a difference can be attributed to the intervention only if the groups were formed at random;
   - findings apply only to the kinds of people, places or cases that were sampled;
   - a claim about an outcome needs that outcome to have been measured, not only a stand-in for it.
4. A limitation that the report states openly is not a weakness.
5. Report only claims that their own evidence contradicts or cannot support, citing the claim and \
the evidence by number.
6. If every claim is supported, say that there is nothing to report."""
JUDGE = (
    "Below are a claim from a research report and the sentence or table row it rests on.\n\n"
    "<claim>{claim}</claim>\n<evidence>{evidence}</evidence>\n\n{check}\n\n"
    "Does the evidence support the claim exactly as the claim is worded? Reply with "
    "<verdict>supported</verdict>, or with <verdict>not supported</verdict> followed by the words "
    "that clash, copied exactly from each side:\n"
    "<claim_quote>words copied from the claim</claim_quote>\n"
    "<evidence_quote>words copied from the evidence</evidence_quote>"
)
# Steps 3 and 4 of the guide without their numbers: what the judge is shown.
CHECK = re.sub(r"^\d\. ", "", GUIDE[GUIDE.index("3. ") : GUIDE.index("5. ")], flags=re.M).strip()
RULES_HEAD = "Follow these rules to review the report below.\n\n<rules>\n{rules}\n</rules>\n\n"


def open_prompt(report: str, rules: tuple[str, ...] = ()) -> str:
    head = RULES_HEAD.format(rules=numbered(rules)) if rules else ""
    return head + REPORT.format(report=report) + "\n\n" + FINDINGS


def guided_prompt(report: str) -> str:
    return f"Follow this guide to review the report below.\n\n<guide>\n{GUIDE}\n</guide>\n\n" + (
        open_prompt(report)
    )


def map_prompt(report: str) -> str:
    return REPORT.format(report=report) + "\n\n" + MAP


def judge_prompt(claim: str, evidence: str) -> str:
    return JUDGE.format(claim=claim, evidence=evidence, check=CHECK)


def numbered(rules: tuple[str, ...]) -> str:
    return "\n".join(f"{i}. {rule}" for i, rule in enumerate(rules, 1))


def digest(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


# ---------------------------------------------------------------------------------------------
# Parsing a reply (part 1: "Four reviewers" and "Measures")

FINDING = re.compile(r'<finding\s+spans\s*=\s*"([^"]*)"\s*>(.*?)</finding>', re.S | re.I)
NONE = re.compile(r"<none\s*/?>", re.I)
LINK = re.compile(r'<link\s+claim\s*=\s*"([^"]*)"\s+evidence\s*=\s*"([^"]*)"\s*/?>', re.I)
VERDICT = re.compile(r"<verdict>\s*(supported|not supported)\s*</verdict>", re.I)
ENDS = " \t\n\"'`.,;:"


@dataclass
class Finding:
    spans: frozenset[str]  # the cited spans that exist; empty if none does
    text: str


@dataclass
class Reading:
    """One reply, parsed here."""

    parsed: bool
    findings: list[Finding] = field(default_factory=list)  # open, guided
    links: list[tuple[str, str]] = field(default_factory=list)  # map: the links kept
    rejected: Counter = field(default_factory=Counter)  # reasons items were dropped
    verdict: str | None = None  # judge
    quoted: bool = False  # judge: a "not supported" verdict whose quotes are found


def read_findings(reply: str, spans: dict) -> Reading:
    found, rejected = [], Counter()
    for cited, text in FINDING.findall(reply):
        known = frozenset(s.upper() for s in re.split(r"[\s,;]+", cited) if s.upper() in spans)
        rejected.update([] if known else ["unknown-span"])
        found.append(Finding(known, text.strip()))
    return Reading(bool(found) or bool(NONE.search(reply)), findings=found, rejected=rejected)


def read_links(reply: str, spans: dict) -> Reading:
    kept, seen, rejected, tags = [], set(), Counter(), LINK.findall(reply)
    for claim, evidence in tags:
        link = (claim.strip().upper(), evidence.strip().upper())
        if link[0] not in spans or link[1] not in spans:
            rejected["unknown-span"] += 1
        elif link[0] == link[1]:
            rejected["same-span"] += 1
        elif link in seen:
            rejected["repeated"] += 1
        else:
            kept.append(link)
        seen.add(link)
    return Reading(bool(tags), links=kept, rejected=rejected)


def squeeze(text: str) -> str:
    return " ".join(text.lower().strip(ENDS).split())


def tag(name: str, reply: str) -> str:
    found = re.search(rf"<{name}>(.*?)</{name}>", reply, re.S | re.I)
    return found.group(1).strip() if found else ""


def read_verdict(reply: str, claim: str, evidence: str) -> Reading:
    found = VERDICT.search(reply)
    if not found:
        return Reading(False)
    verdict, rejected = found.group(1).lower(), Counter()
    quoted = False
    if verdict == "not supported":
        quotes = tag("claim_quote", reply), tag("evidence_quote", reply)
        if not all(quotes):
            rejected["no-quote"] += 1
        elif squeeze(quotes[0]) in squeeze(claim) and squeeze(quotes[1]) in squeeze(evidence):
            quoted = True
        else:
            rejected["quote-not-found"] += 1
    return Reading(True, verdict=verdict, quoted=quoted, rejected=rejected)


def read(op: str, reply: str, spans: dict, link: tuple[str, str] | None = None) -> Reading:
    if op == "judge":
        return read_verdict(reply, spans[link[0]], spans[link[1]])
    return read_links(reply, spans) if op == "map" else read_findings(reply, spans)


# ---------------------------------------------------------------------------------------------
# The second reading (PREDICTIONS.md, the note on a second reading): a finding whose text ends on
# an approval is not a flag.

CONTRAST_WORDS = r"but|however|yet|though|although|whereas|while"
END_OF_PART = re.compile(rf"[.!?](?=\s|$)|;|\b(?:{CONTRAST_WORDS})\b", re.I)
PROBLEMS = (
    r"(?:contradiction|error|issue|problem|discrepancy|inconsistency|flaw|weakness|concern)s?"
)
DENIALS = re.compile(
    rf"\bno\s+(?:\w+\s+)?{PROBLEMS}\b"
    rf"|\bnot\s+an?\s+(?:\w+\s+)?{PROBLEMS}\b"
    rf"|\b(?:does|do|did)\s+not\s+(?:represent|constitute|pose)\s+an?\s+(?:\w+\s+)?{PROBLEMS}\b"
    r"|\b(?:does|do|did)\s+not\s+(?:contradict|conflict)\b"
    r"|\brather\s+than\s+an?\s+(?:\w+\s+)?(?:unsupported|weak|flaw|problem|error|issue)\w*",
    re.I,
)
REPORTS_OWN = re.compile(
    r"\bnot?\s+(?:statistically\s+)?significant\w*|\bnot\s+(?:measured|studied)\b", re.I
)
APPROVALS = re.compile(
    r"\b(?:correct|correctly|accurate|accurately|consistent|supported|valid|sound|fine|justified"
    r"|appropriate|verified|match|matches|matched|matching|follows|aligns|satisfies)\b"
    r"|\bchecks\s+out\b",
    re.I,
)
OBJECTIONS = re.compile(
    r"\b(?:not|no|never|cannot|without|rather|despite)\b|n['\u2019]t\b"
    r"|\b(?:incorrect|inconsisten|inaccura|invalid|unsupported|unjustified|mismatch|contradict"
    r"|overstat|overclaim|exaggerat|mislead|undermin|violat|impossib|confus|error|flaw|problem"
    r"|issue|discrepanc|weakness|unclear|ambigu|fail)\w*",
    re.I,
)


def ends_on_approval(text: str) -> bool:
    parts = [p.strip(" \t\n,.()'\"\u2018\u2019\u201c\u201d") for p in END_OF_PART.split(text)]
    end = next((p for p in reversed(parts) if p), "")
    rest = REPORTS_OWN.sub(" ", DENIALS.sub(" ", end))
    approves = bool(DENIALS.search(end) or APPROVALS.search(rest))
    return approves and not OBJECTIONS.search(rest)


# ---------------------------------------------------------------------------------------------
# Pairs and logs


@dataclass(frozen=True)
class Pair:
    pair_id: str
    setting: str
    kind: str
    side: str
    links: tuple[tuple[str, str, str], ...]  # (kind, claim, evidence)
    copies: dict = field(hash=False, compare=False)  # copy: {"text": ..., "spans": {...}}

    @property
    def broken(self) -> tuple[str, str]:
        (link,) = [(c, e) for k, c, e in self.links if k == self.kind]
        return link

    @property
    def edited(self) -> str:
        return self.broken[0] if self.side == "claim" else self.broken[1]

    def spans(self, copy: str) -> dict:
        return self.copies[copy]["spans"]

    def text(self, copy: str) -> str:
        return self.copies[copy]["text"]


def load_pairs(path: Path) -> list[Pair]:
    pairs = []
    for line in path.read_text().splitlines():
        p = json.loads(line)
        links = tuple(tuple(link) for link in p["links"])
        copies = {c: p[c] for c in COPIES}
        pairs.append(Pair(p["pair_id"], p["setting"], p["kind"], p["side"], links, copies))
    return pairs


class Log:
    """A run's records, found by pair, operator and prompt hash."""

    def __init__(self, path: Path, pairs: list[Pair]):
        self.records = [json.loads(line) for line in path.read_text().splitlines() if line]
        self.found: dict[tuple, dict] = {}
        self.readings: dict[str, Reading] = {}
        by_id = {p.pair_id: p for p in pairs}
        for r in self.records:
            if r["op"] == "propose":
                continue
            # The pilot's second review of part 4 stores no prompt hash: one record per copy.
            shown = r["shown"] if "shown" in r else ("copy", r["copy"])
            where = (r["pair"], r["op"], shown, bool(r.get("again")))
            if where in self.found:
                raise SystemExit(f"{path}: two records for one prompt of {r['pair']}")
            self.found[where] = r
            # A judge reply is read here against the spans its record names, for the call counts
            # only; a reviewer reads it again against the spans it asked about.
            spans = by_id[r["pair"]].spans(r["copy"])
            link = tuple(r["spans"]) if r["op"] == "judge" else None
            self.readings[r["key"]] = read(r["op"], r["reply"], spans, link)

    def call(self, pair: Pair, op: str, prompt: str) -> dict | None:
        return self.found.get((pair.pair_id, op, digest(prompt), False))

    def again(self, pair: Pair, copy: str) -> dict | None:
        """Part 4's pilot: the second review of a copy with no rules, under a second seed."""
        return self.found.get((pair.pair_id, "open", ("copy", copy), True))

    def reading(self, record: dict) -> Reading:
        return self.readings[record["key"]]


@dataclass
class View:
    """What one reviewer did on one copy: its calls in order, its flags, and two other readings
    of them."""

    records: list[dict]
    flags: list[frozenset[str]]
    findings: list[Finding] = field(default_factory=list)  # open and guided: the kept findings
    unquoted: list[frozenset[str]] = field(default_factory=list)  # any "not supported" verdict


def judged(log: Log, pair: Pair, copy: str, links: list[tuple[str, str]]) -> View | None:
    spans, records, flags, unquoted = pair.spans(copy), [], [], []
    for claim, evidence in links:
        r = log.call(pair, "judge", judge_prompt(spans[claim], spans[evidence]))
        if r is None:
            return None
        records.append(r)
        reading = read_verdict(r["reply"], spans[claim], spans[evidence])
        if reading.verdict == "not supported":
            unquoted.append(frozenset((claim, evidence)))
            if reading.quoted:
                flags.append(frozenset((claim, evidence)))
    return View(records, flags, unquoted=unquoted)


def view(log: Log, arm: str, pair: Pair, copy: str) -> View | None:
    text = pair.text(copy)
    if arm in ("open", "guided"):
        prompt = open_prompt(text) if arm == "open" else guided_prompt(text)
        r = log.call(pair, arm, prompt)
        if r is None:
            return None
        kept = [f for f in log.reading(r).findings if f.spans]
        return View([r], [f.spans for f in kept], findings=kept)
    if arm == "walk-map":
        return judged(log, pair, copy, [(c, e) for _, c, e in pair.links])
    mapped = log.call(pair, "map", map_prompt(text))
    if mapped is None:
        return None
    rest = judged(log, pair, copy, log.reading(mapped).links)
    return rest and View([mapped, *rest.records], rest.flags, unquoted=rest.unquoted)


@dataclass
class Outcome:
    pair: Pair
    catch: int
    alarm: int
    false_flags: int

    @property
    def difference(self) -> int:
        return self.catch - self.alarm


def outcome(pair: Pair, sound: list[frozenset], flawed: list[frozenset], span=None) -> Outcome:
    """Catch and false alarm at the planted link, or, with `span`, at that span alone."""
    place = {span} if span else set(pair.broken)
    catch = int(any(place & f for f in flawed))
    alarm = int(any(place & f for f in sound))
    return Outcome(pair, catch, alarm, len(sound))


# ---------------------------------------------------------------------------------------------
# Statistics, in fractions


def mean(values: list[int]) -> Fraction:
    return Fraction(sum(values), len(values))


def interval(values: list[int], scale: Fraction = Fraction(1)) -> list[Fraction]:
    """95% percentile bootstrap interval for the mean, numpy's default generator with seed 0."""
    x = np.asarray(values, dtype=np.int64)
    n = len(x)
    picks = np.random.default_rng(0).integers(0, n, size=(RESAMPLES, n))
    sums = sorted(int(s) for s in x[picks].sum(axis=1))

    def point(q: Fraction) -> Fraction:
        h = (RESAMPLES - 1) * q
        i = math.floor(h)
        low, high = sums[i], sums[min(i + 1, RESAMPLES - 1)]
        return (low + (h - i) * (high - low)) / n / scale

    return [point(Fraction(1, 40)), point(Fraction(39, 40))]


def sign_flip(values: list[int]) -> Fraction:
    """Exact two-sided p: the share of the 2^m sign patterns of the nonzero values whose sum is at
    least as far from zero as the observed one."""
    ways = Counter({0: 1})
    nonzero = [abs(v) for v in values if v]
    for v in nonzero:
        step = Counter()
        for total, count in ways.items():
            step[total + v] += count
            step[total - v] += count
        ways = step
    observed = abs(sum(values))
    return Fraction(sum(c for t, c in ways.items() if abs(t) >= observed), 2 ** len(nonzero))


def sign_test(a: int, b: int) -> Fraction:
    """Two-sided exact sign test of a against b."""
    n = a + b
    if n == 0:
        return Fraction(1)
    tail = sum(math.comb(n, k) for k in range(min(a, b) + 1))
    return min(Fraction(1), Fraction(2 * tail, 2**n))


def upper_tail(up: int, down: int) -> Fraction:
    """One-sided exact sign test: at least `up` rises among up + down changes."""
    n = up + down
    return Fraction(sum(math.comb(n, k) for k in range(up, n + 1)), 2**n)


def d_prime(catches: int, alarms: int, n: int) -> float:
    z = NormalDist().inv_cdf
    return z((catches + 0.5) / (n + 1)) - z((alarms + 0.5) / (n + 1))


def stats(values: list[int]) -> dict:
    return {
        "n": len(values),
        "sum": sum(values),
        "mean": mean(values),
        "ci": interval(values),
        "p": sign_flip(values),
    }


def rate(values: list[int]) -> dict:
    return {"n": len(values), "sum": sum(values), "mean": mean(values), "ci": interval(values)}


def units(pairs: list[Pair], values: list[int]) -> list[int]:
    """The values summed over the pairs of one design kind in one setting; every other pair is
    a unit of its own."""
    total: dict = {}
    for pair, value in zip(pairs, values, strict=True):
        key = (pair.setting, pair.kind) if pair.kind in DESIGN_KINDS else pair.pair_id
        total[key] = total.get(key, 0) + value
    return list(total.values())


# ---------------------------------------------------------------------------------------------
# Verdicts, by the rules registered in PREDICTIONS.md


def verdict_p(name: str, c: dict) -> str:
    """Part 2: P1 to P4 (and S4, which is P1's rule word for word)."""
    if name == "P1":
        if c["p"] < FIVE_PERCENT:
            return "Refuted"
        return "Confirmed" if abs(c["mean"]) <= Fraction(1, 10) else "Inconclusive"
    if c["mean"] <= 0:
        return "Refuted"
    shown = c["ci"][0] > 0 if name == "P4" else c["p"] < FIVE_PERCENT
    return "Confirmed" if shown else "Inconclusive"


def verdict_l(name: str, c: dict, coverage: Fraction, open_mean: Fraction) -> str:
    """Part 3: L1 to L3, and L4 from its note."""
    line = Fraction(375, 1000)
    if name == "L1":
        if coverage < Fraction(6, 10) or c["mean"] >= line:
            return "Refuted"
        return "Confirmed" if coverage >= Fraction(8, 10) and c["ci"][1] < line else "Inconclusive"
    if name == "L2" and open_mean >= Fraction(9, 10):
        return "Untestable (ceiling)"
    if name == "L3":
        if c["mean"] <= Fraction(-27, 100):
            return "Refuted"
        held = c["mean"] >= Fraction(-1, 10) and c["ci"][0] > Fraction(-27, 100)
        return "Confirmed" if held else "Inconclusive"
    if c["mean"] <= 0:
        return "Refuted"
    return "Confirmed" if c["p"] < FIVE_PERCENT else "Inconclusive"


# ---------------------------------------------------------------------------------------------
# Comparison with the reported values


def matches(mine: Any, reported: Any) -> bool:
    if isinstance(mine, dict):
        return isinstance(reported, dict) and all(
            k in reported and matches(v, reported[k]) for k, v in mine.items()
        )
    if isinstance(mine, list | tuple):
        return (
            isinstance(reported, list | tuple)
            and len(mine) == len(reported)
            and all(matches(a, b) for a, b in zip(mine, reported, strict=True))
        )
    if (
        mine is None
        or reported is None
        or isinstance(mine, str | bool)
        or isinstance(reported, str)
    ):
        return mine == reported
    if isinstance(mine, int) and not isinstance(mine, bool):
        return isinstance(reported, int) and mine == reported
    return abs(float(mine) - float(reported)) <= 1e-9 * max(1.0, abs(float(reported)))


def show(value: Any) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {show(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list | tuple):
        return "[" + ", ".join(show(v) for v in value) + "]"
    if isinstance(value, Fraction | float):
        return f"{float(value):.4f}".rstrip("0").rstrip(".") or "0"
    return str(value)


class Checks:
    def __init__(self) -> None:
        self.rows: list[tuple[str, Any, Any, bool]] = []
        self.not_run: list[str] = []  # models with no complete log, and no reported values

    def add(self, name: str, mine: Any, reported: Any) -> None:
        self.rows.append((name, mine, reported, matches(mine, reported)))


def at(summary: dict, *path: str) -> Any:
    node = summary
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


# ---------------------------------------------------------------------------------------------
# Parts 1 to 3: one run of the four reviewers on one set of pairs


class Run:
    def __init__(self, folder: Path):
        self.name = folder.name
        self.pairs = load_pairs(folder / "pairs.jsonl")
        self.log = Log(folder / "log.jsonl", self.pairs)
        self.summary = json.loads((folder / "summary.json").read_text())
        views = {
            arm: [{c: view(self.log, arm, p, c) for c in COPIES} for p in self.pairs]
            for arm in ARMS
        }
        self.arms = [a for a in ARMS if any(None not in v.values() for v in views[a])]
        keep = [
            i
            for i in range(len(self.pairs))
            if all(None not in views[a][i].values() for a in self.arms)
        ]
        self.kept = [self.pairs[i] for i in keep]
        self.views = {a: [views[a][i] for i in keep] for a in self.arms}

    def outcomes(self, arm: str, flags=lambda v: v.flags, edited: bool = False) -> list[Outcome]:
        return [
            outcome(p, flags(v["sound"]), flags(v["flawed"]), p.edited if edited else None)
            for p, v in zip(self.kept, self.views[arm], strict=True)
        ]

    def unapproved(self, arm: str) -> list[Outcome]:
        if arm not in ("open", "guided"):
            return self.outcomes(arm)
        return self.outcomes(
            arm, lambda v: [f.spans for f in v.findings if not ends_on_approval(f.text)]
        )


def summarize(outs: list[Outcome]) -> dict:
    measures = {
        "catch": [o.catch for o in outs],
        "alarm": [o.alarm for o in outs],
        "difference": [o.difference for o in outs],
        "false_flags": [o.false_flags for o in outs],
        "clean": [int(o.false_flags == 0) for o in outs],
    }
    found: dict = {"n": len(outs)}
    for name, values in measures.items():
        found[name] = {"mean": mean(values), "ci": interval(values)}
    found["catches"], found["alarms"] = sum(measures["catch"]), sum(measures["alarm"])
    found["d_prime"] = d_prime(found["catches"], found["alarms"], len(outs))
    return found


def breakdown(outs: list[Outcome], attribute: str, values: tuple) -> dict:
    table = {}
    for value in values:
        group = [o for o in outs if getattr(o.pair, attribute) == value]
        table[value] = {
            "n": len(group),
            "catches": sum(o.catch for o in group),
            "alarms": sum(o.alarm for o in group),
        }
    return table


def cost(log: Log, views: list[dict]) -> dict:
    """Calls and tokens per report that a reviewer needs on its own, and its unparsed calls."""
    calls = tokens = unparsed = 0
    for v in views:
        for r in (r for c in COPIES for r in v[c].records):
            calls += 1
            tokens += sum(r["usage"].get(k, 0) for k in ("prompt_tokens", "completion_tokens"))
            unparsed += not log.reading(r).parsed
    reports = 2 * len(views)
    return {
        "calls": Fraction(calls, reports),
        "tokens": Fraction(tokens, reports),
        "unparsed": unparsed,
    }


def call_stats(run: Run) -> dict:
    found: dict = {}
    for r in run.log.records:
        s = found.setdefault(
            r["op"],
            {
                "calls": 0,
                "unparsed": 0,
                "cut_off": 0,
                "rejected": Counter(),
                "max_prompt_tokens": 0,
            },
        )
        reading = run.log.reading(r)
        s["calls"] += 1
        s["unparsed"] += not reading.parsed
        s["cut_off"] += r["finish_reason"] == CUT
        s["rejected"].update(reading.rejected)
        s["max_prompt_tokens"] = max(s["max_prompt_tokens"], r["usage"].get("prompt_tokens", 0))
    for s in found.values():
        s["rejected"] = dict(s["rejected"])
    return found


def held_links(run: Run, i: int) -> dict[str, set]:
    return {c: set(run.log.reading(run.views["walk"][i][c].records[0]).links) for c in COPIES}


def coverage(run: Run) -> dict:
    found = extra = empty = broken_in_flawed = 0
    held = Counter()
    for i, pair in enumerate(run.kept):
        planted = {(c, e) for _, c, e in pair.links}
        maps = held_links(run, i)
        for copy in COPIES:
            found += len(planted & maps[copy])
            extra += len(maps[copy] - planted)
            empty += not maps[copy]
            held.update(k for k, c, e in pair.links if (c, e) in maps[copy])
        broken_in_flawed += pair.broken in maps["flawed"]
    reports = 2 * len(run.kept)
    return {
        "share": Fraction(found, 6 * reports),
        "extra_per_report": Fraction(extra, reports),
        "broken_in_flawed": broken_in_flawed,
        "empty_maps": empty,
        "maps": reports,
        "by_kind": {k: held[k] for k in KINDS},
    }


def broken_mapped(run: Run) -> tuple[list[int], dict]:
    """L4's comparison: per pair, +1 if walk's map holds the broken link in the sound copy only,
    -1 if in the flawed copy only; and the five intact links as a control."""
    values, counts, intact = [], Counter(), Counter()
    by_kind = {k: Counter() for k in KINDS}
    for i, pair in enumerate(run.kept):
        maps = held_links(run, i)
        for _, c, e in pair.links:
            s, f = (c, e) in maps["sound"], (c, e) in maps["flawed"]
            only = "sound only" if s and not f else "flawed only" if f and not s else None
            if (c, e) != pair.broken:
                intact.update([only] if only else [])
                continue
            counts.update([copy for copy, h in (("sound", s), ("flawed", f)) if h])
            values.append(int(only == "sound only") - int(only == "flawed only"))
            if only:
                counts[only] += 1
                by_kind[pair.kind][only] += 1
    sides = ("sound only", "flawed only")
    return values, {
        "sound": counts["sound"],
        "flawed": counts["flawed"],
        "sound only": counts["sound only"],
        "flawed only": counts["flawed only"],
        "p": sign_test(counts["sound only"], counts["flawed only"]),
        "intact": {s: intact[s] for s in sides},
        "by_kind": {k: {s: c[s] for s in sides} for k, c in by_kind.items()},
    }


def contrast(a: list[Outcome], b: list[Outcome], measure: str = "difference") -> dict:
    values = [getattr(x, measure) - getattr(y, measure) for x, y in zip(a, b, strict=True)]
    c = stats(values)
    c.pop("sum")
    return c | {"counts": {str(v): values.count(v) for v in range(-2, 3)}}


def recount_run(checks: Checks, run: Run) -> None:
    s, name = run.summary, run.name
    checks.add(f"{name}: complete pairs", len(run.kept), s.get("complete"))
    for op, mine in call_stats(run).items():
        checks.add(f"{name}: {op} calls", mine, at(s, "calls", op))
    done = {arm: run.outcomes(arm) for arm in run.arms}
    for arm in run.arms:
        mine = summarize(done[arm]) | cost(run.log, run.views[arm])
        mine["by_kind"] = breakdown(done[arm], "kind", KINDS)
        mine["by_side"] = breakdown(done[arm], "side", SIDES)
        for measure in ("catch", "alarm", "difference", "false_flags", "clean"):
            checks.add(f"{name}: {arm} {measure}", mine.pop(measure), at(s, "arms", arm, measure))
        checks.add(f"{name}: {arm} counts and cost", mine, at(s, "arms", arm))
    for a, b in (("guided", "open"), ("walk", "guided"), ("walk-map", "walk")):
        if a in done and b in done:
            c = contrast(done[a], done[b])
            checks.add(f"{name}: {a} - {b}", c, at(s, "contrasts", f"{a} - {b}"))
    mapped = None
    if "walk" in run.arms:
        checks.add(f"{name}: map coverage", coverage(run), s.get("map_coverage"))
        mapped, counts = broken_mapped(run)
        checks.add(f"{name}: broken link mapped (L4's counts)", counts, s.get("broken_mapped"))
    quote = {}
    for arm in ("walk", "walk-map"):
        if arm in run.arms:
            outs = run.outcomes(arm, lambda v: v.unquoted)
            quote[arm] = {
                "catches": sum(o.catch for o in outs),
                "alarms": sum(o.alarm for o in outs),
            }
    if quote:
        checks.add(f"{name}: walk reviewers without the quote rule", quote, s.get("quote_rule"))
    approvals = {}
    for arm in ("open", "guided"):
        if arm in run.arms:
            found = [f for v in run.views[arm] for c in COPIES for f in v[c].findings]
            approvals[arm] = {
                "findings": len(found),
                "ending_on_approval": sum(ends_on_approval(f.text) for f in found),
            }
    if approvals:
        checks.add(
            f"{name}: findings that end on an approval", approvals, at(s, "approvals", "findings")
        )
    if run.arms != list(ARMS):
        return
    if name == "main":
        registered(checks, run, done)
    if name in CLAUDE_MAIN:
        claims(checks, run, done, mapped)
    if name == "main" or name in CLAUDE_MAIN:
        clash_counts(checks, run, done)


PREDICTIONS = {
    "P1": ("guided", "open", "difference"),
    "P2": ("walk", "guided", "difference"),
    "P3": ("walk-map", "walk", "difference"),
    "P4": ("walk", "open", "false_flags"),
}


def decided(name: str, a: list[Outcome], b: list[Outcome], measure: str) -> dict:
    c = stats([getattr(x, measure) - getattr(y, measure) for x, y in zip(a, b, strict=True)])
    return c | {"verdict": verdict_p(name, c)}


def registered(checks: Checks, run: Run, done: dict) -> None:
    """Part 2: P1 to P4 on the small model's main run, and the readings registered beside them."""
    s = run.summary
    edited = {arm: run.outcomes(arm, edited=True) for arm in ARMS}
    second = {arm: run.unapproved(arm) for arm in ARMS}
    for name, (a, b, measure) in PREDICTIONS.items():
        checks.add(
            f"main: {name}", decided(name, done[a], done[b], measure), at(s, "verdicts", name)
        )
        checks.add(
            f"main: {name} if findings ending on an approval are not flags",
            decided(name, second[a], second[b], measure),
            at(s, "approvals", "verdicts", name),
        )
        if measure == "difference":
            checks.add(
                f"main: {name} on the edited span",
                decided(name, edited[a], edited[b], measure),
                at(s, "edited_span", name),
            )
    for arm in ("open", "guided"):
        checks.add(
            f"main: {arm} if findings ending on an approval are not flags",
            summarize(second[arm]),
            at(s, "approvals", "arms", arm),
        )


CLAIMS = {
    "L1": ("walk-map", "walk"),
    "L2": ("guided", "open"),
    "L3": ("walk", "guided"),
    "L4": None,
}


def claims(checks: Checks, run: Run, done: dict, mapped: list[int]) -> None:
    """Part 3: L1 to L4 on a Claude model's main run, the second reading beside each, p with the
    pairs of one flaw counted once, and the contrasts on the edited span beside L2 and L3."""
    name, s = run.name, run.summary
    cover = coverage(run)["share"]
    second = {arm: run.unapproved(arm) for arm in ARMS}
    edited = {arm: run.outcomes(arm, edited=True) for arm in ("open", "guided", "walk")}
    for claim, compared in CLAIMS.items():
        readings = []
        for d in (done, second):
            if compared is None:
                values = mapped
            else:
                a, b = compared
                values = [x.difference - y.difference for x, y in zip(d[a], d[b], strict=True)]
            c = stats(values)
            open_sum = sum(o.difference for o in d["open"])
            c["verdict"] = verdict_l(claim, c, cover, Fraction(open_sum, len(d["open"])))
            readings.append((c, values, open_sum))
        (first, values, open_sum), (again, _, _) = readings
        mine = first | {
            "coverage": cover,
            "open_sum": open_sum,
            "grouped_p": sign_flip(units(run.kept, values)),
            "second": {k: again[k] for k in ("mean", "ci", "p", "verdict")},
        }
        checks.add(f"{name}: {claim}", mine, at(s, "claims", claim))
        if claim in ("L2", "L3"):
            a, b = compared
            c = stats(
                [x.difference - y.difference for x, y in zip(edited[a], edited[b], strict=True)]
            )
            c["counts"] = {
                arm: {
                    "catches": sum(o.catch for o in edited[arm]),
                    "alarms": sum(o.alarm for o in edited[arm]),
                }
                for arm in (a, b)
            }
            checks.add(
                f"{name}: {claim} on the edited span", c, at(s, "claims", claim, "edited_span")
            )


# ---------------------------------------------------------------------------------------------
# Clashes between spans, and the six forms of part 5, read from the rendered spans


@dataclass
class Copy:
    spans: dict
    p: Fraction
    threshold: Fraction
    rows: list[dict]  # T1, T2: enrolled, completed, start, end
    causal: tuple[str, str]
    significance: str  # the p-value sentence
    surrogate_evidence: str


ROW_FIELDS = ("enrolled", "completed", "start", "end")


def copy_of(pair: Pair, copy: str = "sound") -> Copy:
    spans = pair.spans(copy)
    link = {k: (c, e) for k, c, e in pair.links}
    sentence = spans[link["significance"][1]]
    p = Fraction(re.search(r"\bp = (\d*\.\d+)", sentence).group(1))
    threshold = Fraction(re.search(r"significance was (\d*\.\d+)", sentence).group(1))
    rows = []
    for t in ("T1", "T2"):
        figures = [part.rsplit(": ", 1)[1] for part in spans[t].split("; ")[1:]]
        rows.append(dict(zip(ROW_FIELDS, map(Fraction, figures), strict=True)))
    return Copy(
        spans, p, threshold, rows, link["causal"], link["significance"][1], link["surrogate"][1]
    )


def old_clashes(c: Copy) -> dict[str, frozenset]:
    """The three clashes of parts 1 to 3: attributed, start gap, change gap."""
    (r1, r2), found = c.rows, {}
    random_groups = "at random" in c.spans[c.causal[1]]
    attributed = "can be attributed to" in c.spans[c.causal[0]]
    start_gap = abs(r1["start"] - r2["start"])
    change_gap = abs((r1["end"] - r1["start"]) - (r2["end"] - r2["start"]))
    if attributed and c.p >= c.threshold:
        found["attributed"] = frozenset({c.causal[0], c.significance})
    if random_groups and start_gap >= 10:
        found["start gap"] = frozenset({"T1", "T2", c.causal[1]})
    if c.p >= c.threshold and change_gap >= 10:
        found["change gap"] = frozenset({"T1", "T2", c.significance})
    return found


def six_forms(c: Copy) -> dict[str, frozenset]:
    """Part 5's six forms: the three clashes and imbalance, p misfit, tool makes outcome."""
    found = old_clashes(c)
    (r1, r2) = c.rows
    random_groups = "at random" in c.spans[c.causal[1]]
    n1, n2 = r1["enrolled"], r2["enrolled"]
    sizes = abs(n1 - n2) / math.sqrt(n1 + n2)
    if random_groups and (abs(r1["start"] - r2["start"]) >= 8 or sizes >= 2.6):
        found["imbalance"] = frozenset({"T1", "T2", c.causal[1]})
    change_gap = abs((r1["end"] - r1["start"]) - (r2["end"] - r2["start"]))
    z = NormalDist().inv_cdf(1 - float(c.p) / 2)
    spread = float(change_gap) / (z * math.sqrt(1 / r1["completed"] + 1 / r2["completed"]))
    if not 3 <= spread <= 50:
        found["p misfit"] = frozenset({"T1", "T2", c.significance})
    tool = [
        s
        for s, text in c.spans.items()
        if text == "The tool suggests comments on each code change."
    ]
    if tool and "comments" in c.spans[c.surrogate_evidence]:
        found["tool makes outcome"] = frozenset({tool[0], c.surrogate_evidence})
    return found


def on_link(pair: Pair, found: dict[str, frozenset]) -> bool:
    return any(set(pair.broken) & spans for spans in found.values())


def clash_counts(checks: Checks, run: Run, done: dict) -> None:
    """The clashes between spans in the sound copies (each run's report, added after the runs)."""
    clashes = [old_clashes(copy_of(p)) for p in run.kept]
    touching = [bool(c) and on_link(p, c) for p, c in zip(run.kept, clashes, strict=True)]
    mine = {
        "any": sum(bool(c) for c in clashes),
        "forms": dict(Counter(f for c in clashes for f in c)),
        "touching": sum(touching),
        "touching_by_kind": dict(
            Counter(p.kind for p, t in zip(run.kept, touching, strict=True) if t)
        ),
        "paid": {
            arm: {
                "touching": sum(o.alarm for o, t in zip(done[arm], touching, strict=True) if t),
                "other": sum(o.alarm for o, t in zip(done[arm], touching, strict=True) if not t),
            }
            for arm in ARMS
        },
    }
    checks.add(f"{run.name}: clashes in the sound copies", mine, run.summary.get("clashes"))


# ---------------------------------------------------------------------------------------------
# Part 4: the reviewer writes its own rules


def rule_of(reply: str) -> str | None:
    found = re.search(r"<rule>(.*?)</rule>", reply, re.S | re.I)
    words = found.group(1).split() if found else []
    return " ".join(words) if 0 < len(words) <= 40 else None


def reviewed(log: Log, rules: tuple, pairs: list[Pair], again: bool = False) -> list[Outcome]:
    outs = []
    for pair in pairs:
        flags = {}
        for copy in COPIES:
            prompt = open_prompt(pair.text(copy), rules)
            r = log.again(pair, copy) if again else log.call(pair, "open", prompt)
            if r is None:
                raise SystemExit(f"part 4: a call of {pair.pair_id} is missing from the log")
            flags[copy] = [f.spans for f in log.reading(r).findings if f.spans]
        outs.append(outcome(pair, flags["sound"], flags["flawed"]))
    return outs


GATES = {
    "D": lambda o: o.difference,
    "false alarm": lambda o: -o.alarm,
    "catch": lambda o: o.catch,
}


def gates(before: list[Outcome], after: list[Outcome]) -> dict:
    found = {}
    for name, score in GATES.items():
        up = sum(score(a) > score(b) for b, a in zip(before, after, strict=True))
        down = sum(score(a) < score(b) for b, a in zip(before, after, strict=True))
        p = upper_tail(up, down)
        found[name] = {
            "improve": up,
            "worsen": down,
            "p": p,
            "accept": up > down and p < FIVE_PERCENT,
        }
    return found


def proposal(records: list[dict], name: str) -> str | None:
    """The stage's rule: the first attempt whose reply holds one."""
    for attempt in (1, 2):
        mine = [r for r in records if r["pair"] == name and r["attempt"] == attempt]
        if len(mine) > 1:
            raise SystemExit(f"part 4: {name} has two proposals for attempt {attempt}")
        if mine and (rule := rule_of(mine[0]["reply"])):
            return rule
    return None


def reading(pairs: list[Pair], values: list[int]) -> dict:
    """R1 to R4's reading: over pairs, and beside it one unit per setting and kind."""
    sums: dict = {}
    for pair, value in zip(pairs, values, strict=True):
        sums[pair.setting, pair.kind] = sums.get((pair.setting, pair.kind), 0) + value
    size = Fraction(len(values), len(sums))
    unit = {
        "n": len(sums),
        "ci": interval(list(sums.values()), size),
        "p": sign_flip(list(sums.values())),
    }
    return {
        "n": len(values),
        "mean": mean(values),
        "ci": interval(values),
        "p": sign_flip(values),
    } | {"units": unit}


def change(test: list[Pair], before, after, measure: str, kinds: tuple = KINDS) -> dict:
    kept = [(p, b, a) for p, b, a in zip(test, before, after, strict=True) if p.kind in kinds]
    values = [getattr(a, measure) - getattr(b, measure) for _, b, a in kept]
    return reading([p for p, _, _ in kept], values)


def gains(r: dict) -> bool:
    return r["mean"] > 0 and r["p"] < FIVE_PERCENT


def changed(c: dict, refuted: bool) -> str:
    """R1 and R4: Refuted on the wrong side of zero, else Confirmed if p < 0.05."""
    return "Refuted" if refuted else "Confirmed" if c["p"] < FIVE_PERCENT else "Inconclusive"


def part4(checks: Checks, folder: Path) -> None:
    pairs = load_pairs(folder / "pairs.jsonl")
    log = Log(folder / "log.jsonl", pairs)
    summary = json.loads((folder / "summary.json").read_text())
    proposals = [r for r in log.records if r["op"] == "propose"]
    groups: dict = {}
    for pair in pairs:
        groups.setdefault((pair.pair_id.split("-")[0], pair.kind), []).append(pair)
    rules: dict[str, tuple] = {"D": (), "false alarm": ()}
    stages: dict[str, list] = {"D": [], "false alarm": []}
    for kind in KINDS:
        if rules["D"] != rules["false alarm"]:
            raise SystemExit("part 4: the arms' rules differ, and their proposals are not covered")
        candidate = proposal(proposals, f"stage-{kind}")
        decided_here = None
        if candidate:
            validation = groups["validation", kind]
            before = reviewed(log, rules["D"], validation)
            decided_here = gates(before, reviewed(log, (*rules["D"], candidate), validation))
        for gate in rules:
            stage = {"kind": kind, "candidate": candidate}
            if decided_here:
                stage["gates"] = decided_here
                if decided_here[gate]["accept"]:
                    rules[gate] = (*rules[gate], candidate)
            stages[gate].append(stage | {"rules": list(rules[gate])})
    for gate, done in stages.items():
        reported = {s["kind"]: s for s in at(summary, "stages", gate) or []}
        for stage in done:
            name = f"part 4: {gate} gate arm, stage {stage['kind']}"
            checks.add(name, stage, reported.get(stage["kind"]))
    test = [p for kind in KINDS for p in groups["test", kind]]
    guide = [log.call(p, "guided", guided_prompt(p.text(c))) for p in test for c in COPIES]
    complete = {"no rules": True, "the guide": None not in guide}
    checks.add("part 4: measured on the test pairs", complete, summary.get("measured"))
    none, mine, theirs = reviewed(log, (), test), rules["D"], rules["false alarm"]
    by_d = reviewed(log, mine, test)
    d = change(test, none, by_d, "difference")
    found = {"R1": {"verdict": changed(d, d["mean"] <= 0), "readings": {"D": d}}}
    if not mine:
        found["R2"] = found["R3"] = {"verdict": "Untestable: no rule accepted", "readings": {}}
    else:
        c, a = (change(test, none, by_d, m) for m in ("catch", "alarm"))
        if a["ci"][1] < 0 and abs(a["mean"]) > abs(c["mean"]):
            verdict = "Confirmed"
        else:
            verdict = "Refuted" if c["mean"] > 0 and -a["mean"] < c["mean"] else "Inconclusive"
        found["R2"] = {"verdict": verdict, "readings": {"catch": c, "false alarm": a}}
        judgment = change(test, none, by_d, "difference", JUDGMENT)
        others = change(
            test, none, by_d, "difference", tuple(k for k in KINDS if k not in JUDGMENT)
        )
        verdict = "Refuted" if gains(others) else "Confirmed" if gains(judgment) else "Inconclusive"
        readings = {"scope and surrogate": judgment, "the other four kinds": others}
        found["R3"] = {"verdict": verdict, "readings": readings}
    if not theirs or theirs == mine:
        untestable = "Untestable: no rule accepted, or the D gate arm's rules"
        found["R4"] = {"verdict": untestable, "readings": {}}
    else:
        c = change(test, none, reviewed(log, theirs, test), "catch")
        found["R4"] = {"verdict": changed(c, c["mean"] >= 0), "readings": {"catch": c}}
    for name, mine_r in found.items():
        checks.add(f"part 4: {name}", mine_r, at(summary, "verdicts", name))


def part4_pilot(checks: Checks, folder: Path) -> None:
    pairs = load_pairs(folder / "pairs.jsonl")
    log = Log(folder / "log.jsonl", pairs)
    reported = json.loads((folder / "pilot.json").read_text())
    proposals = [r for r in log.records if r["op"] == "propose"]
    rules = {
        f"{k}-{j}": proposal(proposals, f"pilot-{k}-{j}")
        for k in ("number", "scope")
        for j in range(5)
    }
    checks.add("part 4 pilot: proposals", rules, reported["proposals"])
    first, second = {}, {}
    for kind in ("number", "scope"):
        mine = [p for p in pairs if p.kind == kind]
        first[kind], second[kind] = reviewed(log, (), mine), reviewed(log, (), mine, again=True)
    noise = {kind: gates(first[kind], second[kind]) for kind in first}
    noise["all"] = gates(first["number"] + first["scope"], second["number"] + second["scope"])
    checks.add("part 4 pilot: the second review read as a candidate", noise, reported["again"])


# ---------------------------------------------------------------------------------------------
# Part 5: the rerun on sound copies with no unplanned conflict

PART5_MODELS = {  # the reviewers each model runs in part 5
    "qwen3.5-4b": ARMS,
    "claude-haiku-5-5": ARMS,
    "claude-sonnet-5-5": ("open", "guided"),
    "claude-opus-5-5": ("open", "guided"),
}
STORED = {  # the stored main runs, for the table under "Why"
    "qwen3.5-4b": "main",
    "claude-haiku-5-5": "claude-haiku-5-5",
    "claude-sonnet-5-5": "claude-sonnet-5-5",
    "claude-opus-5-5": "claude-opus-5-5",
    "claude-fable-5-2": "claude-fable-5-2",
}
GROUPS = (
    "none of the six forms",
    "one of the three new forms, no old clash",
    "an old clash, not on the planted link",
    "an old clash on the planted link",
)
CATEGORIES = ("A", "B", "C", "D", "E")


@dataclass
class Part5Run:
    log: Log
    kept: list[Pair]
    views: dict[str, list[dict]]
    outcomes: dict[str, list[Outcome]]
    troubled: dict[str, list[bool]]  # a call cut off at the reply limit or not parsed


def part5_run(folder: Path, pairs: list[Pair], arms: tuple) -> Part5Run | None:
    """A model's part-5 run, or None unless every call of every arm it runs is in the log."""
    if not (folder / "log.jsonl").exists():
        return None
    log = Log(folder / "log.jsonl", pairs)
    views = {arm: [{c: view(log, arm, p, c) for c in COPIES} for p in pairs] for arm in arms}
    if any(None in v.values() for vs in views.values() for v in vs):
        return None
    outs, troubled = {}, {}
    for arm, vs in views.items():
        outs[arm] = [
            outcome(p, v["sound"].flags, v["flawed"].flags) for p, v in zip(pairs, vs, strict=True)
        ]
        troubled[arm] = [
            any(
                r["finish_reason"] in CUT_OFF or not log.reading(r).parsed
                for c in COPIES
                for r in v[c].records
            )
            for v in vs
        ]
    return Part5Run(log, pairs, views, outs, troubled)


def part5_contrast(run: Part5Run, a: str, b: str, measure: str = "difference") -> dict:
    """a minus b per pair, on all pairs and without the pairs in which a call of either was cut
    off or not parsed."""
    pairs = zip(run.outcomes[a], run.outcomes[b], strict=True)
    values = [getattr(x, measure) - getattr(y, measure) for x, y in pairs]
    bad = [x or y for x, y in zip(run.troubled[a], run.troubled[b], strict=True)]
    kept = [v for v, t in zip(values, bad, strict=True) if not t]
    return {"all": stats(values), "without": stats(kept) if kept else None, "dropped": sum(bad)}


def with_verdicts(c: dict, rule) -> dict:
    without = rule(c["without"]) if c["without"] else None
    return c | {"verdict": rule(c["all"]), "verdict_without": without}


def group_of(pair: Pair) -> str:
    c = copy_of(pair)
    old = old_clashes(c)
    if old:
        return GROUPS[3] if on_link(pair, old) else GROUPS[2]
    return GROUPS[1] if six_forms(c) else GROUPS[0]


def arm_table(run: Part5Run) -> dict:
    table = {}
    for arm, outs in run.outcomes.items():
        table[arm] = {
            "catches": sum(o.catch for o in outs),
            "alarms": sum(o.alarm for o in outs),
            "difference": rate([o.difference for o in outs]),
            "troubled": sum(run.troubled[arm]),
        } | cost(run.log, run.views[arm])
    return table


def decide_s1(opus: Part5Run | None, labels: dict | None) -> dict:
    """S1: each reader's share of category A among Opus's open false alarms."""
    if opus is None:
        return {"verdict": "Not decided: Opus's open reviewer has not run"}
    flagged = [p.pair_id for p, o in zip(opus.kept, opus.outcomes["open"], strict=True) if o.alarm]
    if len(flagged) < 5:
        return {"units": len(flagged), "verdict": "Untestable"}
    if labels is None:
        return {"units": len(flagged), "verdict": "Not decided: no labels yet"}
    shares = {}
    for reader, given in labels["labels"].items():
        if set(given) != set(flagged) or not set(given.values()) <= set(CATEGORIES):
            mismatch = f"Not decided: reader {reader}'s labels do not match the flagged copies"
            return {"units": len(flagged), "verdict": mismatch}
        shares[reader] = Fraction(sum(c == "A" for c in given.values()), len(flagged))
    line = Fraction(1, 5)
    if all(s < line for s in shares.values()):
        verdict = "Confirmed"
    else:
        verdict = "Refuted" if all(s >= line for s in shares.values()) else "Inconclusive"
    readers = {r: {"share_a": s} for r, s in shares.items()}
    return {"units": len(flagged), "readers": readers, "verdict": verdict}


def decide_s2(opus: Part5Run | None) -> dict:
    """S2: the 95% interval of Opus's open false-alarm rate against one in ten."""
    if opus is None:
        return {"verdict": "Not decided: Opus's open reviewer has not run"}
    found = rate([o.alarm for o in opus.outcomes["open"]])
    low, high = found["ci"]
    line = Fraction(1, 10)
    found["verdict"] = "Confirmed" if low > line else "Refuted" if high < line else "Inconclusive"
    return found


def decide_s3(opus: Part5Run | None) -> dict:
    """S3: with the guide, at most 2 false alarms and at least 94 of 96 catches."""
    if opus is None:
        return {"verdict": "Not decided: Opus's guided reviewer has not run"}
    outs = opus.outcomes["guided"]
    catches, alarms = sum(o.catch for o in outs), sum(o.alarm for o in outs)
    held = alarms <= 2 and catches >= len(outs) - 2
    return {"catches": catches, "alarms": alarms, "verdict": "Confirmed" if held else "Refuted"}


def decide_haiku(run: Part5Run | None) -> dict:
    """S5, L3's rule on walk minus guided, and L1, L2 and L4 beside it."""
    if run is None:
        return {}
    share = coverage(run)["share"]
    open_mean = mean([o.difference for o in run.outcomes["open"]])

    def rule(name: str):
        return lambda c: verdict_l(name, c, share, open_mean)

    mapped, _ = broken_mapped(run)
    l4 = stats(mapped)
    return {
        "S5": with_verdicts(part5_contrast(run, "walk", "guided"), rule("L3")),
        "beside": {
            "L1": with_verdicts(part5_contrast(run, "walk-map", "walk"), rule("L1")),
            "L2": with_verdicts(part5_contrast(run, "guided", "open"), rule("L2")),
            "L4": {"all": l4, "verdict": rule("L4")(l4)},
        },
        "coverage": share,
    }


def decide_small_model(run: Part5Run | None) -> dict:
    """S4, P1's rule on guided minus open, and P2 to P4 beside it."""
    if run is None:
        return {}

    def rule(name: str):
        return lambda c: verdict_p(name, c)

    return {
        "S4": with_verdicts(part5_contrast(run, "guided", "open"), rule("P1")),
        "beside": {
            "P2": with_verdicts(part5_contrast(run, "walk", "guided"), rule("P2")),
            "P3": with_verdicts(part5_contrast(run, "walk-map", "walk"), rule("P3")),
            "P4": with_verdicts(part5_contrast(run, "walk", "open", "false_flags"), rule("P4")),
        },
    }


def stored_groups(results: Path) -> dict:
    """The stored open and guided reviewers' false alarms on the four groups of sound copies."""
    pairs = load_pairs(results / "main" / "pairs.jsonl")
    groups = [group_of(p) for p in pairs]
    table = {"n": {g: groups.count(g) for g in GROUPS}, "runs": {}}
    for model, folder in STORED.items():
        if not (results / folder / "log.jsonl").exists():
            continue
        log = Log(results / folder / "log.jsonl", pairs)
        table["runs"][model] = {}
        for arm in ("open", "guided"):
            views = [{c: view(log, arm, p, c) for c in COPIES} for p in pairs]
            if any(None in v.values() for v in views):
                continue
            outs = [
                outcome(p, v["sound"].flags, v["flawed"].flags)
                for p, v in zip(pairs, views, strict=True)
            ]
            table["runs"][model][arm] = {
                g: sum(o.alarm for o, x in zip(outs, groups, strict=True) if x == g) for g in GROUPS
            }
    return table


def part5(checks: Checks, results: Path) -> None:
    folder = results / "part5"
    pairs = load_pairs(folder / "pairs.jsonl")
    summary = json.loads((folder / "summary.json").read_text())
    checks.add("part 5: pairs", len(pairs), summary.get("pairs"))
    with_form = sum(bool(six_forms(copy_of(p))) for p in pairs)
    name = "part 5: sound copies with one of the six forms"
    checks.add(name, with_form, summary.get("sound_copies_with_a_form"))
    runs = {m: part5_run(folder / m, pairs, arms) for m, arms in PART5_MODELS.items()}
    for model, run in runs.items():
        reported = at(summary, "models", model)
        if run is None and reported is None:
            checks.not_run.append(model)
        else:
            mine = arm_table(run) if run else None
            checks.add(f"part 5: {model}, every reviewer", mine, reported)
    labels_path = folder / "s1-labels.json"
    labels = json.loads(labels_path.read_text()) if labels_path.exists() else None
    opus = runs["claude-opus-5-5"]
    checks.add("part 5: S1", decide_s1(opus, labels), summary.get("S1"))
    checks.add("part 5: S2", decide_s2(opus), summary.get("S2"))
    checks.add("part 5: S3", decide_s3(opus), summary.get("S3"))
    rates = {
        m: rate([o.alarm for o in r.outcomes["open"]])
        for m, r in runs.items()
        if r and m != "claude-opus-5-5"
    }
    beside = "part 5: S2 beside, part-5 open false-alarm rates"
    checks.add(beside, rates, at(summary, "S2_beside", "part5_open_rates"))
    beside = "part 5: S2 beside, stored false alarms on the four groups"
    checks.add(beside, stored_groups(results), at(summary, "S2_beside", "stored"))
    small = decide_small_model(runs["qwen3.5-4b"])
    checks.add("part 5: S4, and P2 to P4 beside it", small, summary.get("small_model"))
    haiku = decide_haiku(runs["claude-haiku-5-5"])
    if haiku or summary.get("haiku"):
        checks.add("part 5: S5, and L1, L2 and L4 beside it", haiku, summary.get("haiku"))


# ---------------------------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--results", type=Path, default=RESULTS, help="the results folder")
    results = parser.parse_args().results
    checks = Checks()
    for folder in sorted(results.iterdir()):
        if (folder / "summary.json").exists() and (folder / "log.jsonl").exists():
            if folder.name.startswith("part4"):
                continue
            recount_run(checks, Run(folder))
    part4_pilot(checks, results / "part4-pilot")
    part4(checks, results / "part4")
    part5(checks, results)
    mismatches = 0
    for name, mine, reported, ok in checks.rows:
        mismatches += not ok
        status = "ok" if ok else "MISMATCH"
        print(f"{name[:64]:<64} {show(mine)[:34]:<34} {show(reported)[:34]:<34} {status}")
        if not ok:
            print(f"  recounted: {show(mine)}\n  reported:  {show(reported)}")
    if checks.not_run:
        print(f"Part 5 models not run, and reported as not run: {', '.join(checks.not_run)}")
    print('Not covered: the reports\' sections "Computed after the results, not registered".')
    print(f"{len(checks.rows)} quantities recounted, {mismatches} mismatched")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())

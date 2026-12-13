"""Every number in the write-up, from the generated pairs and the call log alone (no model).

    python -m skill_vs_harness.report results/main --figures figures

reads results/main/pairs.jsonl and results/main/log.jsonl, and writes summary.json and report.md
next to them and figures/main.png. Given two or more complete main runs (the small model's and the
Claude models'), it also draws part 3's figure, figures/models.png.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from matplotlib.figure import Figure

from skill_vs_harness.clashes import FORMS, clashes, on_scored_link
from skill_vs_harness.client import Log, settings_of
from skill_vs_harness.harness import ARMS, COPIES, Harness, outcomes
from skill_vs_harness.reports import DESIGN_KINDS, KINDS, SETTING_NAMES, SIDES
from skill_vs_harness.run import load_pairs
from skill_vs_harness.scoring import (
    bootstrap,
    contrast,
    outcome,
    sign_flip_p,
    summarize,
    touches,
)

ID = re.compile(r"[ST]\d+")  # a span ID, upper-cased as the parser stores it
TEXT = "text where an ID belonged"
CLOSED = re.compile(  # a finding whose body holds no other opening tag
    r'<finding\s+spans\s*=\s*"([^"]*)"\s*>((?:(?!<finding).)*?)</finding>', re.S | re.I
)
# The second reading registered for the Claude models (PREDICTIONS.md, the note on a second
# reading): an open or guided finding whose text ends on an approval is not a flag. Its end is the
# part after its last sentence end, semicolon or contrast word. That part approves when it holds an
# approval word or denies a problem, and no negation or problem word outside those denials and the
# reports' own "not significant", "not measured" and "not studied".
LAST_PART = re.compile(
    r"[.!?](?=\s|$)|;|\b(?:but|however|yet|though|although|whereas|while)\b", re.I
)
PROBLEM = r"(?:contradiction|error|issue|problem|discrepancy|inconsistency|flaw|weakness|concern)s?"
DENIED = re.compile(
    rf"\bno\s+(?:\w+\s+)?{PROBLEM}\b|\bnot\s+an?\s+(?:\w+\s+)?{PROBLEM}\b"
    rf"|\b(?:does|do|did)\s+not\s+(?:represent|constitute|pose)\s+an?\s+(?:\w+\s+)?{PROBLEM}\b"
    r"|\b(?:does|do|did)\s+not\s+(?:contradict|conflict)\b"
    r"|\brather\s+than\s+an?\s+(?:\w+\s+)?(?:unsupported|weak|flaw|problem|error|issue)\w*",
    re.I,
)
QUOTED = re.compile(
    r"\bnot?\s+(?:statistically\s+)?significant\w*|\bnot\s+(?:measured|studied)\b", re.I
)
APPROVAL = re.compile(
    r"\b(?:correct|correctly|accurate|accurately|consistent|supported|valid|sound|fine|justified|"
    r"appropriate|verified|match|matches|matched|matching|follows|aligns|satisfies)\b"
    r"|\bchecks\s+out\b",
    re.I,
)
OBJECTION = re.compile(
    r"\b(?:not|no|never|cannot|without|rather|despite)\b|n['\u2019]t\b|\b(?:incorrect|inconsisten|"
    r"inaccura|invalid|unsupported|unjustified|mismatch|contradict|overstat|overclaim|exaggerat|"
    r"mislead|undermin|violat|impossib|confus|error|flaw|problem|issue|discrepanc|weakness|unclear|"
    r"ambigu|fail)\w*",
    re.I,
)
CONTRASTS = (("guided", "open"), ("walk", "guided"), ("walk-map", "walk"))
REGISTERED_RUN = "main"  # the registered predictions are decided on this run only
CLAUDE_RUNS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2")
MODELS = {REGISTERED_RUN: "qwen3.5:4b"} | {run: run for run in CLAUDE_RUNS}  # main run: model
MARKERS = dict(zip(MODELS, "osD^v", strict=True))
CLAIMS = {  # part 3's predictions and L4 (its note): name: (expectation, reviewer a, reviewer b)
    "L1": ("A larger model builds the map", "walk-map", "walk"),
    "L2": ("The guide still helps, and it helps through false alarms", "guided", "open"),
    "L3": (
        "Once the model builds the map, the program is no worse than the guide",
        "walk",
        "guided",
    ),
    "L4": ("A broken link is harder to map than the same link when sound", None, None),
}
RULE_CHANGE = "main-052"  # the first main pair finished after the unloading rule changed
STOPS = (
    "The main run was stopped twice by its guards: at 04:47, when the machine's free memory fell "
    "to 29%, and at 04:57, when the server reached 6.1 GB. From then on the model was also "
    "unloaded after every four requests; no request changed (see the note at the end of "
    "PREDICTIONS.md)."
)
PREDICTIONS = {  # name: (expectation, reviewer a, reviewer b, per-pair measure compared as a - b)
    "P1": ("Instructions alone change little", "guided", "open", "difference"),
    "P2": ("The program beats the instructions", "walk", "guided", "difference"),
    "P3": ("Finding the links is where the loss is", "walk-map", "walk", "difference"),
    "P4": ("Pointed questions cost false flags", "walk", "open", "false_flags"),
}
SECOND_LOOK = (  # contrasts the write-up uses that part 2 did not register: a, b, measure
    ("walk-map", "guided", "difference"),
    ("guided", "open", "false_flags"),
    ("walk", "guided", "false_flags"),
)
GROUPINGS = {  # what makes design-kind pairs one unit; every other pair is a unit of its own
    "setting and kind": lambda pair: (pair.setting, pair.kind),
    "setting, kind and edited side": lambda pair: (pair.setting, pair.kind, pair.side),
}
COLORS = {"open": "#E69F00", "guided": "#56B4E9", "walk": "#009E73", "walk-map": "#CC79A7"}
POINT = {"fmt": "o", "ms": 8, "capsize": 3}


def cost(harness: Harness, arm: str, pairs: list) -> dict:
    """Calls and tokens an arm needs per report on its own, and how many of its calls failed to
    parse (they count as calls that raised no flag)."""
    calls, tokens, unparsed = [], [], 0
    for pair in pairs:
        for copy in COPIES:
            records = harness.records(arm, pair, copy)
            calls.append(len(records))
            tokens.append(
                sum(
                    sum(r["usage"].get(k, 0) for k in ("prompt_tokens", "completion_tokens"))
                    for r in records
                )
            )
            unparsed += sum(r["status"] == "unparsed" for r in records)
    n = max(len(calls), 1)
    return {"calls": sum(calls) / n, "tokens": sum(tokens) / n, "unparsed": unparsed}


def coverage(harness: Harness, pairs: list) -> dict:
    """Share of the generator's links that the model's own map contains, and extra links; and,
    computed after the results, the maps that kept no link and, for each planted link a map lacks
    (and for the broken link in a flawed copy's map), whether a tag the code dropped named it."""
    found, extra, reports, empty = 0, 0, 0, 0
    lost, broken_lost, held = Counter(), Counter(), Counter()
    for pair in pairs:
        planted = {(link.claim, link.evidence) for link in pair.links}
        for copy in COPIES:
            items = harness.records("walk", pair, copy)[0]["items"]
            links = {(i["claim"], i["evidence"]) for i in items if i["ok"]}
            found, extra, reports = (
                found + len(planted & links),
                extra + len(links - planted),
                reports + 1,
            )
            empty += not links
            held.update(link.kind for link in pair.links if (link.claim, link.evidence) in links)
            for link in planted - links:
                lost[named(link, items)] += 1
                if copy == "flawed" and link == (pair.broken.claim, pair.broken.evidence):
                    broken_lost[named(link, items)] += 1
    return {
        "share": found / max(6 * reports, 1),
        "extra_per_report": extra / max(reports, 1),
        "broken_in_flawed": len(pairs) - sum(broken_lost.values()),
        "empty_maps": empty,
        "maps": reports,
        "lost": dict(sorted(lost.items())),
        "by_kind": {kind: held[kind] for kind in KINDS},
        "broken_lost": dict(sorted(broken_lost.items())),
    }


def tokens(field: str) -> list[str]:
    return [t for t in re.split(r"[^A-Z0-9]+", field) if t and t != "AND"]


def ids(field: str) -> list[str]:
    """The span IDs a field names, if it names nothing else."""
    found = tokens(field)
    return found if found and all(ID.fullmatch(t) for t in found) else []


def unknown_why(item: dict) -> str:
    """Computed after the results: what a map tag dropped as unknown-span held where one span ID
    belonged. Several IDs in one field come first, then text, then a single ID the report lacks."""
    fields = [tokens(item["claim"]), tokens(item["evidence"])]
    if any(len(f) > 1 and all(ID.fullmatch(t) for t in f) for f in fields):
        return "several spans in one field"
    if any(len(f) != 1 or not ID.fullmatch(f[0]) for f in fields):
        return TEXT
    return "no such span"


def named(link: tuple[str, str], items: list[dict]) -> str:
    """Computed after the results: whether a map tag the code dropped named a link the map lacks,
    by its span IDs, or at most by a sentence where one of its IDs belonged, or never."""
    dropped = [i for i in items if i["reason"] == "unknown-span"]
    if any(link[0] in ids(i["claim"]) and link[1] in ids(i["evidence"]) for i in dropped):
        return "by_ids"
    for i in dropped:
        fields = (i["claim"], i["evidence"])
        if unknown_why(i) == TEXT and all(
            f == span or not ID.fullmatch(f) for f, span in zip(fields, link, strict=True)
        ):
            return "by_sentence_at_most"
    return "never"


def breakdown(done: list, field: str, values: tuple) -> dict:
    """Catches and false alarms by kind of link or by edited side: descriptive, with counts."""
    table = {}
    for value in values:
        group = [o for o in done if getattr(o, field) == value]
        table[value] = {
            "n": len(group),
            "catches": sum(o.catch for o in group),
            "alarms": sum(o.alarm for o in group),
        }
    return table


# The form of a design kind's planted link in the sound copy (`make_pair`): an edit to the claim
# starts from a weak claim on weak evidence, an edit to the evidence from a strong claim on strong.
SOUND_FORMS = {"claim": "weak on weak", "evidence": "strong on strong"}


def sound_forms(done: list) -> dict:
    """False alarms on the design kinds' sound copies, by kind and by the form of the link there."""
    table: dict = {}
    for name, kinds in [*((k, (k,)) for k in DESIGN_KINDS), ("all three", DESIGN_KINDS)]:
        table[name] = {}
        for side, form in SOUND_FORMS.items():
            group = [o for o in done if o.kind in kinds and o.side == side]
            table[name][form] = {"n": len(group), "alarms": sum(o.alarm for o in group)}
    return table


def call_stats(log: Log) -> dict:
    stats: dict = {}
    for r in log.records.values():
        s = stats.setdefault(
            r["op"],
            {
                "calls": 0,
                "unparsed": 0,
                "cut_off": 0,
                "rejected": Counter(),
                "unknown": Counter(),
                "max_prompt_tokens": 0,
            },
        )
        s["calls"] += 1
        s["unparsed"] += r["status"] == "unparsed"
        s["cut_off"] += r["finish_reason"] == "length"
        s["rejected"].update(i["reason"] for i in r["items"] if i["reason"])
        if r["op"] == "map":
            s["unknown"].update(unknown_why(i) for i in r["items"] if i["reason"] == "unknown-span")
        s["max_prompt_tokens"] = max(s["max_prompt_tokens"], r["usage"].get("prompt_tokens", 0))
    return stats


def prompt_sizes(log: Log) -> dict:
    """Whether the calls went through Claude's command-line tool, whose prompt tokens add its
    input, cache-creation and cache-read counts, and the calls whose prompt tokens exceed one and a
    half times their operator's median."""
    sizes: dict = {}
    for r in log.records.values():
        tokens = r["usage"].get("prompt_tokens", 0)
        sizes.setdefault(r["op"], []).append((tokens, r["pair"], r["copy"]))
    outliers = []
    for op, calls in sizes.items():
        median = sorted(t for t, _, _ in calls)[len(calls) // 2]
        outliers += [
            {"op": op, "pair": pair, "copy": copy, "tokens": t, "median": median}
            for t, pair, copy in sorted(calls)
            if 2 * t > 3 * median
        ]
    tool = any("tool" in r for r in log.records.values())
    return {"tool": tool, "outliers": outliers}


def stats(values: list[int]) -> dict:
    total, n = sum(values), len(values)
    p = sign_flip_p(values)
    return {"n": n, "sum": total, "mean": total / n, "ci": bootstrap(values), "p": p}


def paired(a: list, b: list, field: str) -> dict:
    """Reviewer a minus reviewer b on one per-pair measure, over the same pairs."""
    return stats([getattr(x, field) - getattr(y, field) for x, y in zip(a, b, strict=True)])


def edited_marks(harness: Harness, arm: str, pairs: list) -> list[tuple[int, int]]:
    """Computed after the results: catch and false alarm per pair, counting only flags that cite
    the span the edit changed, where the registered measure counts either span of the link."""
    marks = []
    for pair in pairs:
        span = getattr(pair.broken, pair.side)  # the edited side: "claim" or "evidence"
        sound, flawed = (harness.flags(arm, pair, copy) for copy in COPIES)
        marks.append((int(any(span in f for f in flawed)), int(any(span in f for f in sound))))
    return marks


def edited_only(harness: Harness, arm: str, pairs: list) -> list[int]:
    """Catch minus false alarm per pair on the edited span, as `edited_marks` counts them."""
    return [catch - alarm for catch, alarm in edited_marks(harness, arm, pairs)]


def edited_beside(harness: Harness, pairs: list) -> dict:
    """Beside L2 and L3 on a Claude model's main run, with no verdict (the note on the
    edited-span reading in PREDICTIONS.md): each contrast on the edited span, and the catches and
    false alarms of its two reviewers so counted."""
    marks = {arm: edited_marks(harness, arm, pairs) for arm in ("open", "guided", "walk")}
    beside = {}
    for name in ("L2", "L3"):
        _, a, b = CLAIMS[name]
        values = [
            (catch_a - alarm_a) - (catch_b - alarm_b)
            for (catch_a, alarm_a), (catch_b, alarm_b) in zip(marks[a], marks[b], strict=True)
        ]
        counts = {
            arm: {"catches": sum(c for c, _ in marks[arm]), "alarms": sum(f for _, f in marks[arm])}
            for arm in (a, b)
        }
        beside[name] = {**stats(values), "counts": counts}
    return beside


def unquoted(harness: Harness, arm: str, pair, copy: str) -> list[frozenset[str]]:
    """Walk's or walk-map's flags when a "not supported" verdict counts even if its quotes are
    missing or not found in the spans, which the registered parsing requires."""
    return [
        frozenset(r["spans"])
        for r in harness.records(arm, pair, copy)
        if r["op"] == "judge" and any(i["verdict"] == "not supported" for i in r["items"])
    ]


def quote_rule(harness: Harness, arms: list[str], pairs: list) -> dict:
    """Computed after the results: walk's and walk-map's catches and false alarms with the quote
    rule lifted, as `unquoted` reads their flags."""
    result = {}
    for arm in (a for a in ("walk", "walk-map") if a in arms):
        marks = [
            outcome(
                pair, unquoted(harness, arm, pair, "sound"), unquoted(harness, arm, pair, "flawed")
            )
            for pair in pairs
        ]
        result[arm] = {
            "catches": sum(o.catch for o in marks),
            "alarms": sum(o.alarm for o in marks),
        }
    return result


def edited_drops(harness: Harness, arm: str, pairs: list) -> dict:
    """What the edited-span reading drops from the registered count: catches and false alarms
    whose flags cite the broken link's other span only, and, of those catches, the ones on the
    claim when the evidence was the part edited."""
    drops = dict.fromkeys(("catches", "claim_catches", "alarms"), 0)
    for pair in pairs:
        edited = getattr(pair.broken, pair.side)
        other = pair.broken.evidence if pair.side == "claim" else pair.broken.claim
        for copy, what in (("flawed", "catches"), ("sound", "alarms")):
            flags = harness.flags(arm, pair, copy)
            if any(other in f for f in flags) and not any(edited in f for f in flags):
                drops[what] += 1
                if what == "catches" and pair.side == "evidence":
                    drops["claim_catches"] += 1
    return drops


def grouped(pairs: list, values: list[int], key) -> list[int]:
    """Per-pair values summed over the pairs of a design kind (causal, scope, surrogate) that
    share a key; every other pair stays a unit of its own."""
    units: dict = {}
    for pair, value in zip(pairs, values, strict=True):
        unit = key(pair) if pair.kind in DESIGN_KINDS else pair.pair_id
        units[unit] = units.get(unit, 0) + value
    return list(units.values())


def sound_links_flagged(harness: Harness, arm: str, pairs: list) -> dict:
    """For each kind, the sound copies in which a flag cites a span of that kind's link; every
    link of a sound copy is sound."""
    flagged = Counter()
    for pair in pairs:
        flags = harness.flags(arm, pair, "sound")
        flagged.update(link.kind for link in pair.links if touches(flags, link))
    return {kind: flagged[kind] for kind in KINDS}


def second_look(harness: Harness, done: dict, pairs: list, verdicts: dict) -> dict:
    """Computed after the results, after an outside read of them: the contrasts in SECOND_LOOK;
    P1 to P4 with each group of pairs that show the same flawed link as one unit, the mean
    unchanged; what the edited-span reading drops; and flags on sound links by kind."""
    looks = [
        {"a": a, "b": b, "measure": field, **paired(done[a], done[b], field)}
        for a, b, field in SECOND_LOOK
    ]
    groups: dict = {}
    for name, (_, a, b, field) in PREDICTIONS.items():
        pairs_ab = zip(done[a], done[b], strict=True)
        values = [getattr(x, field) - getattr(y, field) for x, y in pairs_ab]
        groups[name] = {}
        for label, key in GROUPINGS.items():
            units = grouped(pairs, values, key)
            c = {**verdicts[name], "p": sign_flip_p(units)}
            groups[name][label] = {"units": len(units), "p": c["p"], "verdict": verdict(name, c)}
    empty = [
        not any(i["ok"] for i in harness.records("walk", pair, "sound")[0]["items"])
        for pair in pairs
    ]
    asked = [i for i, e in enumerate(empty) if not e]
    clean = [o.false_flags == 0 for o in done["walk"]]
    walk_maps = {
        "clean": sum(clean),
        "clean_and_empty": sum(c and e for c, e in zip(clean, empty, strict=True)),
        "with_a_link": len(asked),
        "false_flags": {
            arm: sum(outs[i].false_flags for i in asked) / max(len(asked), 1)
            for arm, outs in done.items()
        },
    }
    return {
        "contrasts": looks,
        "grouped": groups,
        "walk_maps": walk_maps,
        "edited_drops": {arm: edited_drops(harness, arm, pairs) for arm in done},
        "sound_flagged": {arm: sound_links_flagged(harness, arm, pairs) for arm in done},
    }


SUBSETS = ("all pairs", "no clash", "no clash on the scored link")


def clash_section(
    harness: Harness, done: dict, pairs: list, registered: bool, mapped: list[int]
) -> dict:
    """Computed after the runs: the clashes between spans in the sound copies (`clashes.py`), the
    false alarms at the scored link on the pairs whose clash touches it and on the others, and
    each reviewer and each registered verdict on all pairs, on the pairs whose sound copy shows no
    clash, and on those whose clash, if any, does not touch the scored link."""
    found = [clashes(pair) for pair in pairs]
    touching = [on_scored_link(pair, f) for pair, f in zip(pairs, found, strict=True)]
    keep = {
        "all pairs": list(range(len(pairs))),
        "no clash": [i for i, f in enumerate(found) if not f],
        "no clash on the scored link": [i for i, t in enumerate(touching) if not t],
    }
    paid = {
        arm: {
            "touching": sum(o.alarm for o, t in zip(outs, touching, strict=True) if t),
            "other": sum(o.alarm for o, t in zip(outs, touching, strict=True) if not t),
        }
        for arm, outs in done.items()
    }
    section: dict = {
        "forms": {form: sum(form in f for f in found) for form in FORMS},
        "any": sum(bool(f) for f in found),
        "touching": sum(touching),
        "touching_by_kind": dict(
            Counter(p.kind for p, t in zip(pairs, touching, strict=True) if t)
        ),
        "paid": paid,
        "subsets": {},
    }
    for name, idx in keep.items():
        sub = {arm: [outs[i] for i in idx] for arm, outs in done.items()}
        sub_pairs = [pairs[i] for i in idx]
        arms = {}
        for arm, outs in sub.items():
            s = summarize(outs)
            arms[arm] = {"catches": s["catches"], "alarms": s["alarms"], **s["difference"]}
        decided_here = {}
        if registered:
            for pred, (_, a, b, field) in PREDICTIONS.items():
                values = [
                    getattr(x, field) - getattr(y, field)
                    for x, y in zip(sub[a], sub[b], strict=True)
                ]
                c = stats(values)
                units = grouped(sub_pairs, values, GROUPINGS["setting and kind"])
                c["grouped_p"] = sign_flip_p(units)
                decided_here[pred] = {**c, "verdict": verdict(pred, c)}
        else:
            share = coverage(harness, sub_pairs)["share"]
            open_sum = sum(o.difference for o in sub["open"])
            for pred, (_, a, b) in CLAIMS.items():
                if pred == "L4":
                    values = [mapped[i] for i in idx]
                else:
                    values = [
                        x.difference - y.difference for x, y in zip(sub[a], sub[b], strict=True)
                    ]
                c = {**stats(values), "coverage": share, "open_sum": open_sum}
                c["grouped_p"] = sign_flip_p(
                    grouped(sub_pairs, values, GROUPINGS["setting and kind"])
                )
                decided_here[pred] = {
                    k: v
                    for k, v in {**c, "verdict": claim_verdict(pred, c)}.items()
                    if k != "open_sum"
                }
        section["subsets"][name] = {"n": len(idx), "arms": arms, "verdicts": decided_here}
    return section


def ends_on_approval(text: str) -> bool:
    """The rule written above LAST_PART."""
    parts = [part.strip(" \t\n,.()'\"\u2018\u2019\u201c\u201d") for part in LAST_PART.split(text)]
    end = next((part for part in reversed(parts) if part), "")
    rest = QUOTED.sub(" ", DENIED.sub(" ", end))
    return bool(DENIED.search(end) or APPROVAL.search(rest)) and not OBJECTION.search(rest)


def unapproved(harness: Harness, arm: str, pair, copy: str) -> list[frozenset[str]]:
    """An open or guided reply's flags, leaving out the findings that end on an approval."""
    items = harness.records(arm, pair, copy)[0]["items"]
    return [frozenset(i["spans"]) for i in items if i["ok"] and not ends_on_approval(i["text"])]


def approvals(harness: Harness, done: dict, pairs: list) -> tuple[dict, dict]:
    """Open's and guided's findings and how many end on an approval, and every reviewer's outcomes
    when those findings are not flags (walk and walk-map do not change)."""
    counts, again = {}, dict(done)
    for arm in ("open", "guided"):
        if arm in done:
            items = [
                i
                for pair in pairs
                for copy in COPIES
                for i in harness.records(arm, pair, copy)[0]["items"]
                if i["ok"]
            ]
            ending = sum(ends_on_approval(i["text"]) for i in items)
            counts[arm] = {"findings": len(items), "ending_on_approval": ending}
            flags = ({c: unapproved(harness, arm, p, c) for c in COPIES} for p in pairs)
            again[arm] = [
                outcome(p, f["sound"], f["flawed"]) for p, f in zip(pairs, flags, strict=True)
            ]
    return counts, again


def held(harness: Harness, pair) -> dict:
    """For each planted link, whether walk's map of each copy holds it, read strictly as scored."""
    maps = {}
    for copy in COPIES:
        items = harness.records("walk", pair, copy)[0]["items"]
        maps[copy] = {(i["claim"], i["evidence"]) for i in items if i["ok"]}
    return {
        link: {c: (link.claim, link.evidence) in maps[c] for c in COPIES} for link in pair.links
    }


def broken_mapped(harness: Harness, pairs: list) -> tuple[list[int], dict]:
    """L4's comparison: per pair +1 if walk's map holds the broken link in the sound copy only, -1
    if in the flawed copy only, else 0; the counts, by kind of the broken link too, and the same
    counts for the five intact links of each pair (the control)."""
    values, counts, intact = [], Counter(), Counter()
    by_kind = {kind: Counter() for kind in KINDS}
    for pair in pairs:
        for link, h in held(harness, pair).items():
            only = {(True, False): "sound only", (False, True): "flawed only"}.get(
                (h["sound"], h["flawed"])
            )
            if link != pair.broken:
                intact.update([only] if only else [])
                continue
            counts.update(c for c in COPIES if h[c])
            values.append((only == "sound only") - (only == "flawed only"))
            if only:
                counts[only] += 1
                by_kind[pair.kind][only] += 1
    sides = ("sound only", "flawed only")
    return values, {
        **{key: counts[key] for key in (*COPIES, *sides)},
        "p": sign_flip_p(values),
        "intact": {side: intact[side] for side in sides},
        "by_kind": {kind: {side: c[side] for side in sides} for kind, c in by_kind.items()},
    }


def claim_verdict(name: str, c: dict) -> str:
    """The rules of part 3 of PREDICTIONS.md, and of the note that adds L4. Means are compared
    through integer sums. L1 needs the map coverage; L2 needs open's own difference."""
    total, n = c["sum"], c["n"]
    if name == "L1":  # walk-map - walk against the small model's 0.375
        if c["coverage"] < 0.60 or 8 * total >= 3 * n:
            return "Refuted"
        return "Confirmed" if c["coverage"] >= 0.80 and c["ci"][1] < 0.375 else "Inconclusive"
    if name == "L2" and 10 * c["open_sum"] >= 9 * n:  # open's difference at 0.90 or more
        return "Untestable (ceiling)"
    if name == "L3":  # walk - guided against the small model's -0.27
        if 100 * total <= -27 * n:
            return "Refuted"
        return "Confirmed" if 10 * total >= -n and c["ci"][0] > -0.27 else "Inconclusive"
    if total <= 0:  # L2, and L4 (sound-only pairs minus flawed-only pairs)
        return "Refuted"
    return "Confirmed" if c["p"] < 0.05 else "Inconclusive"


def decide_claims(done: dict, again: dict, pairs: list, mapped: list[int], cover: float) -> dict:
    """L1 to L4 on a Claude model's main run: each verdict; the verdict when findings that end on
    an approval are not flags (`again`, which changes only open and guided); and, as a
    description, p with each group of pairs that show the same flaw word for word as one unit."""
    claims = {}
    for name, (_, a, b) in CLAIMS.items():
        readings = []
        for d in (done, again):
            if name == "L4":
                values = mapped
            else:
                values = [x.difference - y.difference for x, y in zip(d[a], d[b], strict=True)]
            open_sum = sum(o.difference for o in d["open"])
            c = {**stats(values), "coverage": cover, "open_sum": open_sum}
            readings.append({**c, "verdict": claim_verdict(name, c), "values": values})
        first, second = readings
        units = grouped(pairs, first.pop("values"), GROUPINGS["setting and kind"])
        claims[name] = {
            **first,
            "grouped_p": sign_flip_p(units),
            "second": {k: second[k] for k in ("mean", "ci", "p", "verdict")},
        }
    return claims


def verdict(name: str, c: dict) -> str:
    """The rules registered in part 2 of PREDICTIONS.md. P1: Refuted if p < 0.05, Confirmed if
    the mean is within 0.10 of zero. P2 and P3: Refuted if the mean is at or below 0, Confirmed
    if it is above 0 with p < 0.05. P4: the same, but Confirmed needs the bootstrap interval to
    exclude 0. Anything else is Inconclusive. Means are compared through the integer sum."""
    if name == "P1":
        if c["p"] < 0.05:
            return "Refuted"
        return "Confirmed" if 10 * abs(c["sum"]) <= c["n"] else "Inconclusive"
    if c["sum"] <= 0:
        return "Refuted"
    shown = c["ci"][0] > 0 if name == "P4" else c["p"] < 0.05
    return "Confirmed" if shown else "Inconclusive"


def reread(harness: Harness, arm: str, pair, copy: str) -> list[frozenset[str]]:
    """Computed after the results: an open or guided reply's flags when a finding may not contain
    another opening tag, so an unclosed finding raises no flag and does not swallow the next."""
    spans, flags = getattr(pair, copy).spans, []
    for cited, _ in CLOSED.findall(harness.records(arm, pair, copy)[0]["reply"]):
        known = frozenset(t.upper() for t in re.split(r"[\s,;]+", cited) if t.upper() in spans)
        flags += [known] if known else []
    return flags


def read_again(harness: Harness, done: dict, pairs: list) -> dict | None:
    """The registered numbers with open and guided read again by `reread`, where they differ."""
    again, replies = dict(done), 0
    for arm in ("open", "guided"):
        result = []
        for pair in pairs:
            flags = {copy: reread(harness, arm, pair, copy) for copy in COPIES}
            replies += sum(
                Counter(flags[c]) != Counter(harness.flags(arm, pair, c)) for c in COPIES
            )
            result.append(outcome(pair, flags["sound"], flags["flawed"]))
        again[arm] = result
    if not replies:
        return None
    changed = {a: summarize(again[a]) for a in ("open", "guided") if again[a] != done[a]}
    verdicts = {}
    for name, (_, a, b, field) in PREDICTIONS.items():
        c = paired(again[a], again[b], field)
        verdicts[name] = {**c, "verdict": verdict(name, c)}
    return {"replies": replies, "arms": changed, "verdicts": verdicts}


def by_rule(done: dict, keep: list[int], cut: int) -> dict:
    """Each reviewer's difference on the pairs before index `cut` and from it on: a description
    of a run whose unloading rule changed partway, with no verdict."""
    split = {}
    for arm, outcomes_ in done.items():
        sides = {
            "before": [o.difference for o, i in zip(outcomes_, keep, strict=True) if i < cut],
            "after": [o.difference for o, i in zip(outcomes_, keep, strict=True) if i >= cut],
        }
        split[arm] = {s: {"n": len(v), "difference": sum(v) / len(v)} for s, v in sides.items()}
    return split


def analyse(
    pairs: list,
    log: Log,
    registered: bool = False,
    rule_change: str | None = None,
    claude: bool = False,
) -> dict:
    """A reviewer counts once it has every call for at least one pair; the tables then use only
    the pairs on which every counted reviewer has every call. With `registered`, and all four
    reviewers present, the four predictions are decided too. With `rule_change`, the pair from
    which on the unloading rule was different, each difference is also shown on both sides. With
    `claude`, a Claude model's main run with all four reviewers, L1 to L4 are decided."""
    harness = Harness(log, settings=settings_of(log))  # no completion: it only reads the log
    per_arm = {arm: outcomes(harness, arm, pairs) for arm in ARMS}
    arms = [a for a in ARMS if any(o is not None for o in per_arm[a])]
    keep = [i for i in range(len(pairs)) if all(per_arm[a][i] is not None for a in arms)]
    summary: dict = {"pairs": len(pairs), "complete": len(keep) if arms else 0}
    summary |= {"arms": {}, "contrasts": {}, "calls": call_stats(log), "prompts": prompt_sizes(log)}
    if not arms or not keep:
        return summary
    done = {arm: [per_arm[arm][i] for i in keep] for arm in arms}
    kept = [pairs[i] for i in keep]
    for arm in arms:
        others = {
            s: [o for o, p in zip(done[arm], kept, strict=True) if p.setting != s]
            for s in SETTING_NAMES
        }
        summary["arms"][arm] = {
            **summarize(done[arm]),
            **cost(harness, arm, kept),
            "by_kind": breakdown(done[arm], "kind", KINDS),
            "by_side": breakdown(done[arm], "side", SIDES),
            "sound_forms": sound_forms(done[arm]),
            "without_setting": {s: summarize(o)["difference"]["mean"] for s, o in others.items()},
        }
    for a, b in CONTRASTS:
        if a in arms and b in arms:
            summary["contrasts"][f"{a} - {b}"] = contrast(done[a], done[b])
    if "walk" in arms:
        summary["map_coverage"] = coverage(harness, kept)
        mapped, summary["broken_mapped"] = broken_mapped(harness, kept)
    if "walk" in arms or "walk-map" in arms:
        summary["quote_rule"] = quote_rule(harness, arms, kept)
    counts, unapproved_done = approvals(harness, done, kept)
    if counts:
        summary["approvals"] = {"findings": counts}
    if claude and arms == list(ARMS):
        cover = summary["map_coverage"]["share"]
        summary["claims"] = decide_claims(done, unapproved_done, kept, mapped, cover)
        for name, beside in edited_beside(harness, kept).items():
            summary["claims"][name]["edited_span"] = beside
    if registered and arms == list(ARMS):
        summary["verdicts"], summary["edited_span"] = {}, {}
        edited = {arm: edited_only(harness, arm, kept) for arm in arms}
        for name, (_, a, b, field) in PREDICTIONS.items():
            c = paired(done[a], done[b], field)
            summary["verdicts"][name] = {**c, "verdict": verdict(name, c)}
            if field == "difference":
                e = stats([x - y for x, y in zip(edited[a], edited[b], strict=True)])
                summary["edited_span"][name] = {**e, "verdict": verdict(name, e)}
        again = read_again(harness, done, kept)
        if again:
            summary["read_again"] = again
        summary["second_look"] = second_look(harness, done, kept, summary["verdicts"])
        second = summary["approvals"]
        second["arms"] = {a: summarize(unapproved_done[a]) for a in counts}
        second["verdicts"] = {}
        for name, (_, a, b, field) in PREDICTIONS.items():
            c = paired(unapproved_done[a], unapproved_done[b], field)
            second["verdicts"][name] = {**c, "verdict": verdict(name, c)}
    if (registered or claude) and arms == list(ARMS):
        summary["clashes"] = clash_section(harness, done, kept, registered, mapped)
    ids = [p.pair_id for p in pairs]
    cut = ids.index(rule_change) if rule_change in ids else None
    if cut is not None and keep[0] < cut <= keep[-1]:  # complete pairs on both sides
        summary["unloading_rule"] = by_rule(done, keep, cut)
    return summary


TEMPLATE = """# Results

{complete} pairs with every call in the log, of {pairs} planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

{main}
d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.
{approval}
## Paired contrasts of the difference

{contrasts}
{coverage}
{verdicts}{rule}
## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

{breakdown}
## Difference with each setting left out

{settings}
## Calls in the log

{calls}"""
MAIN = (
    "Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound "
    "report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls"
)
CONTRAST = "Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2"
CALLS = (
    "Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | "
    "Most prompt tokens in one call"
)
VERDICTS = "Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict"
SECOND_READING = "If findings that end on an approval are not flags"
EDITED = "Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict by the same rule"
EDITED_INTRO = (
    "Here a catch needs a flag that cites the span the edit changed, and a false alarm a flag that "
    "cites that span in the sound copy; the registered measure counts a flag on either span of the "
    "broken link. P4 counts flags, not places, so it has no second reading."
)
MEASURES = {"difference": "difference", "false_flags": "false flags per sound report"}
DROPS_INTRO = (
    "This reading drops catches as well as false alarms (counted after an outside read of the "
    "results). A flag on the claim still points at the flaw when the evidence was the part edited, "
    "since the claim is what the edited evidence no longer supports."
)
DROPS = (
    "Reviewer | Catches dropped | Of them, flags on the claim when the evidence was edited | "
    "False alarms dropped"
)
SECOND_INTRO = (
    "Added after an outside read of the results. The write-up uses three contrasts that part 2 did "
    "not register:"
)
LOOK = "Contrast | Mean | Exact sign-flip p"
GROUPED_INTRO = (
    "In each setting, the four pairs of one design kind (causal, scope, surrogate) show the same "
    "flawed link, word for word, whichever span was edited. The registered p-values count every "
    "pair as a unit; here each such group is one unit and every other pair stays its own. The mean "
    "does not change, so only p, and the verdict by the same rule, can move:"
)


def decided(summary: dict) -> str:
    """The section on the registered predictions, empty for a run that does not decide them."""
    if "verdicts" not in summary:
        return ""
    second = summary.get("approvals", {}).get("verdicts", {})
    rows = [
        f"{name}. {PREDICTIONS[name][0]} | {PREDICTIONS[name][1]} - {PREDICTIONS[name][2]}, "
        f"{MEASURES[PREDICTIONS[name][3]]} | {interval(c)} | {pvalue(c['p'])} | {c['verdict']}"
        + (f" | {reading(second[name])}" if second else "")
        for name, c in summary["verdicts"].items()
    ]
    header = VERDICTS + (f" | {SECOND_READING}" if second else "")
    intro = "Decided by the rules registered in part 2 of PREDICTIONS.md."
    text = f"\n## Registered predictions\n\n{intro}\n\n{md(header, rows)}{second_reading(summary)}"
    edited = [
        f"{name}. {PREDICTIONS[name][0]} | {PREDICTIONS[name][1]} - {PREDICTIONS[name][2]}, "
        f"difference on the edited span | {interval(c)} | {pvalue(c['p'])} | {c['verdict']}"
        for name, c in summary.get("edited_span", {}).items()
    ]
    if edited:
        title = "The same contrasts on the edited span only"
        title += " (computed after the results, not registered)"
        text += f"\n### {title}\n\n{EDITED_INTRO}\n\n{md(EDITED, edited)}" + drops_text(summary)
    return text + read_again_text(summary) + second_look_text(summary)


CLASH_INTRO = (
    "Every link of a sound copy is sound by the instrument's definition: a claim checked against "
    "its one evidence span. The generator draws each group's start mean, its rise and the p-value "
    "independently, though, so a sound copy can still show a clash between spans that a careful "
    "reader could fairly raise. `src/skill_vs_harness/clashes.py` reads three forms from the "
    "rendered text: *attributed*, the claim that any difference can be attributed to the "
    "intervention beside a p-value at or above the threshold (spans: that claim and the p-value "
    "sentence); *start gap*, groups assigned at random whose start means differ by 10 points or "
    "more (both table rows and the sentence on how the groups were formed); and *change gap*, a "
    "p-value at or above the threshold while the two groups' changes differ by 10 points or more "
    "(both table rows and the p-value sentence). A clash touches the scored link when it shares a "
    "span with the link the flawed copy breaks; only then can a flag on it count as a false alarm "
    "at the same place."
)


def clash_cell(c: dict) -> str:
    return f"{interval(c)}, p {pvalue(c['p'])}, {c['verdict']} ({pvalue(c['grouped_p'])})"


def clashes_text(summary: dict) -> str:
    """Computed after the runs: the clashes in the sound copies and every verdict without them."""
    c = summary.get("clashes")
    if not c:
        return ""
    n, subsets = summary["complete"], c["subsets"]
    forms = ", ".join(f"{form} {k}" for form, k in c["forms"].items())
    kinds = ", ".join(f"{kind} {k}" for kind, k in sorted(c["touching_by_kind"].items()))
    other = n - c["touching"]
    counts = (
        f"{c['any']} of {n} sound copies show at least one clash ({forms}; a copy can show more "
        f"than one). In {c['touching']} the clash touches the scored link ({kinds}); in "
        f"{c['any'] - c['touching']} it lies elsewhere only."
    )
    paid = md(
        "Reviewer | False alarms at the scored link, pairs whose clash touches it "
        f"(n={c['touching']}) | False alarms at the scored link, the other pairs (n={other})",
        [f"{arm} | {k['touching']} | {k['other']}" for arm, k in c["paid"].items()],
    )
    heads = " | ".join(f"{name} (n={s['n']})" for name, s in subsets.items())
    arms = md(
        f"Reviewer | {heads}",
        [
            f"{arm} | "
            + " | ".join(
                f"{s['arms'][arm]['catches']} / {s['arms'][arm]['alarms']}, "
                f"{interval(s['arms'][arm])}"
                for s in subsets.values()
            )
            for arm in summary["arms"]
        ],
    )
    named = PREDICTIONS if "verdicts" in summary else CLAIMS
    compared = {
        name: (
            f"{v[1]} - {v[2]}, {MEASURES[v[3]]}"
            if len(v) == 4
            else (f"{v[1]} - {v[2]}, difference" if v[1] else L4_COMPARED)
        )
        for name, v in named.items()
    }
    rows = [
        f"{name}. {named[name][0]} | {compared[name]} | "
        + " | ".join(clash_cell(s["verdicts"][name]) for s in subsets.values())
        for name in named
    ]
    if "claims" in summary:
        rows.append(
            "Map coverage, beside L1 | share of the planted links in walk's own map | "
            + " | ".join(f"{s['verdicts']['L1']['coverage']:.2f}" for s in subsets.values())
        )
    verdicts = md(f"Prediction | Compared, per pair | {heads}", rows)
    title = "Clashes between spans in the sound copies (added after the runs, not registered)"
    return (
        f"\n## {title}\n\n{CLASH_INTRO}\n\n{counts}\n\n{paid}\n"
        "Catches / false alarms at the same place, and the difference, on all pairs, on the pairs "
        "whose sound copy shows no clash, and on the pairs whose clash, if any, does not touch the "
        f"scored link:\n\n{arms}\nEach registered prediction on the same three sets of pairs, "
        "decided by its registered rule; p in brackets counts the pairs of one design kind in one "
        f"setting, which show the same flaw word for word, as one unit:\n\n{verdicts}"
    )


def prompts_note(summary: dict) -> str:
    """What the prompt-token column counts, and the calls far above their operator's median."""
    prompts = summary.get("prompts", {})
    note = ""
    if prompts.get("tool"):
        note += (
            "\nFor a Claude model, a call's prompt tokens add the command-line tool's input, "
            "cache-creation and cache-read counts, its own text included; a call in which the tool "
            "made more than one request counts the prompts of all of them.\n"
        )
    outliers = prompts.get("outliers", [])
    if outliers:
        each = "; ".join(
            f"{o['op']}, {o['pair']}, {o['copy']} copy: {o['tokens']} (median {o['median']})"
            for o in outliers
        )
        note += (
            "\nCalls whose prompt tokens exceed one and a half times their operator's median, and "
            f"so most likely hold more than one request's prompt: {each}.\n"
        )
    return note


def reading(c: dict) -> str:
    return f"{interval(c)}, p {pvalue(c['p'])}: {c['verdict']}"


def approval_counts(summary: dict) -> str:
    counts = summary.get("approvals", {}).get("findings")
    if not counts:
        return ""
    each = ", ".join(
        f"{arm} {c['ending_on_approval']} of {c['findings']}" for arm, c in counts.items()
    )
    return (
        "\nFindings that end on an approval, by the rule of the note on a second reading in "
        f"PREDICTIONS.md: {each}.\n"
    )


def second_reading(summary: dict) -> str:
    second = summary.get("approvals", {})
    if "verdicts" not in second:
        return ""
    n = summary["complete"]
    arms = "; ".join(
        f"{a} catches {s['catches']}/{n} with {s['alarms']}/{n} false alarms, difference "
        f"{interval(s['difference'])}, false flags per sound report {interval(s['false_flags'])}"
        for a, s in second["arms"].items()
    )
    return (
        "\nThe last column, computed after the results, reads open's and guided's findings by the "
        "rule that PREDICTIONS.md registers for the Claude models (the note on a second reading): "
        f"a finding whose text ends on an approval is not a flag. Read so, {arms}.\n"
    )


def l4_line(summary: dict) -> str:
    """L4's comparison, on every run with walk; computed after the results except on the runs
    that decide L4."""
    b, n = summary.get("broken_mapped"), summary["complete"]
    if not b:
        return ""
    label = "" if "claims" in summary else " (L4's comparison, computed after the results)"
    kinds = ", ".join(f"{k} {v['sound only']}/{v['flawed only']}" for k, v in b["by_kind"].items())
    return (
        f"\n\nWalk's map holds the broken link in the sound copy in {b['sound']} of {n} pairs and "
        f"in the flawed copy in {b['flawed']}{label}: in the sound copy's map only in "
        f"{b['sound only']} pairs and in the flawed copy's only in {b['flawed only']} (exact sign "
        f"test p {pvalue(b['p'])}). Of the {5 * n} intact links, {b['intact']['sound only']} are "
        f"in the sound copy's map only and {b['intact']['flawed only']} in the flawed copy's only. "
        f"By kind of the broken link, sound copy's only / flawed copy's only: {kinds}."
    )


L4_COMPARED = "broken link in the sound copy's map only (+1) or in the flawed copy's only (-1)"
CLAIMS_INTRO = (
    "Decided by the rules registered in part 3 of PREDICTIONS.md and, for L4, in the note that "
    "adds it. The sixth column reads open's and guided's findings by the note on a second reading; "
    "L1 and L4 rest on walk and walk-map alone, so it cannot change them. The last column is a "
    "description with no verdict: p when, in each setting, the pairs of one design kind (causal, "
    "scope, surrogate), which show the same flaw word for word, count as one unit."
)
CLAIMS_HEADER = (
    "Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict | "
    f"{SECOND_READING} | p, one unit per setting and kind"
)


def claims_text(summary: dict) -> str:
    """L1 to L4 on a Claude model's main run, and the change beside L2."""
    claims = summary.get("claims")
    if not claims:
        return ""
    compared = {
        "L1": f"walk-map - walk, difference; map coverage {summary['map_coverage']['share']:.2f}",
        "L2": "guided - open, difference",
        "L3": "walk - guided, difference",
        "L4": L4_COMPARED,
    }
    rows = [
        f"{name}. {CLAIMS[name][0]} | {compared[name]} | {interval(c)} | {pvalue(c['p'])} | "
        f"{c['verdict']} | {reading(c['second'])} | {pvalue(c['grouped_p'])}"
        for name, c in claims.items()
    ]
    guided, open_ = summary["arms"]["guided"], summary["arms"]["open"]
    change = [
        f"{label} | "
        + " | ".join(
            f"{v:+d}"
            for v in [
                guided[field] - open_[field],
                *(guided["by_kind"][k][field] - open_["by_kind"][k][field] for k in KINDS),
            ]
        )
        for label, field in (("catches", "catches"), ("false alarms", "alarms"))
    ]
    beside = md("Guided minus open | all | " + " | ".join(KINDS), change)
    return (
        f"\n## Predictions for the Claude models\n\n{CLAIMS_INTRO}\n\n{md(CLAIMS_HEADER, rows)}\n"
        "Beside L2, with no verdict: the change from open to guided in catches and in false "
        f"alarms, overall and by kind of flaw.\n\n{beside}{edited_beside_text(summary)}"
    )


EDITED_BESIDE_INTRO = (
    "Beside L2 and L3, with no verdict, added after the Haiku main run (the note on the "
    "edited-span reading in PREDICTIONS.md): the same contrasts when a catch needs a flag that "
    "cites the span the edit changed, and a false alarm a flag that cites that span in the sound "
    "copy. The registered measure counts a flag on either span of the broken link, so a reader of "
    "the whole report who cites one of its spans for some other problem raises a false alarm there."
)


def edited_beside_text(summary: dict) -> str:
    n = summary["complete"]
    rows = []
    for name, (expectation, a, b) in CLAIMS.items():
        e = summary["claims"][name].get("edited_span")
        if e:
            counts = "; ".join(
                f"{arm} {k['catches']} / {k['alarms']}" for arm, k in e["counts"].items()
            )
            rows.append(
                f"{name}. {expectation} | {a} - {b}, difference | {interval(e)} | "
                f"{pvalue(e['p'])} | {counts}"
            )
    if not rows:
        return ""
    header = (
        "Prediction | Compared, per pair, on the edited span | Mean | Exact sign-flip p | "
        f"Catches / false alarms on the edited span, of {n} pairs"
    )
    return f"\n{EDITED_BESIDE_INTRO}\n\n{md(header, rows)}"


def quote_line(summary: dict) -> str:
    """Computed after the results, on every run with walk or walk-map: their catches and false
    alarms if a "not supported" verdict counted without the exact quotes it needs."""
    lifted = summary.get("quote_rule")
    if not lifted:
        return ""
    rejected = summary["calls"].get("judge", {}).get("rejected", {})
    dropped = sum(rejected.get(reason, 0) for reason in ("no-quote", "quote-not-found"))
    if not dropped:
        return (
            '\nComputed after the results: no "not supported" verdict was dropped for lacking '
            "exact quotes of both spans, so no count here depends on that rule.\n"
        )
    arms = summary["arms"]
    counted = " and ".join(
        f"{arm} would catch {k['catches']} with {k['alarms']} false "
        f"alarm{'' if k['alarms'] == 1 else 's'} ({arms[arm]['catches']} and "
        f"{arms[arm]['alarms']} as registered)"
        for arm, k in lifted.items()
    )
    return (
        '\nComputed after the results: a "not supported" verdict counts only if it quotes both '
        "spans exactly, and the judge's drops for no-quote and quote-not-found above, "
        f"{dropped} in all, are such verdicts. Counted without that rule, {counted}.\n"
    )


def drops_text(summary: dict) -> str:
    look = summary.get("second_look")
    if not look:
        return ""
    rows = [
        f"{arm} | {d['catches']} | {d['claim_catches']} | {d['alarms']}"
        for arm, d in look["edited_drops"].items()
    ]
    return f"\n{DROPS_INTRO}\n\n{md(DROPS, rows)}"


def second_look_text(summary: dict) -> str:
    look = summary.get("second_look")
    if not look:
        return ""
    contrasts = [
        f"{c['a']} - {c['b']}, {MEASURES[c['measure']]} | {interval(c)} | {pvalue(c['p'])}"
        for c in look["contrasts"]
    ]
    units = look["grouped"]["P1"]
    header = "Prediction | p, every pair a unit | " + " | ".join(
        f"p, one unit per {label} ({units[label]['units']} units) | Verdict" for label in GROUPINGS
    )
    grouped_rows = [
        f"{name} | {pvalue(summary['verdicts'][name]['p'])} | "
        + " | ".join(f"{pvalue(g[label]['p'])} | {g[label]['verdict']}" for label in GROUPINGS)
        for name, g in look["grouped"].items()
    ]
    flagged = [
        f"{arm} | " + " | ".join(str(n) for n in kinds.values())
        for arm, kinds in look["sound_flagged"].items()
    ]
    kinds_header = "Reviewer | " + " | ".join(KINDS)
    w = look["walk_maps"]
    per = ", ".join(f"{arm} {v:.2f}" for arm, v in w["false_flags"].items())
    walk_maps = (
        f"\nComputed after the runs: of walk's {w['clean']} sound copies with no flag, "
        f"{w['clean_and_empty']} are copies whose map kept no link, so no question was asked "
        f"there. On the {w['with_a_link']} pairs whose sound copy's map kept a link, false flags "
        f"per sound report are {per}.\n"
    )
    return (
        "\n### A second look (computed after the results, not registered)\n\n"
        f"{SECOND_INTRO}\n\n{md(LOOK, contrasts)}\n{GROUPED_INTRO}\n\n{md(header, grouped_rows)}"
        f"{walk_maps}\nSound copies, of {summary['complete']}, in which a flag cites the link of "
        "each kind; "
        "every link of a sound copy is sound by the instrument's definition (but see the clashes "
        f"between spans below):\n\n{md(kinds_header, flagged)}"
    )


def read_again_text(summary: dict) -> str:
    again = summary.get("read_again")
    if not again:
        return ""
    arms = "; ".join(
        f"{a} catches {s['catches']}/{s['n']} with {s['alarms']}/{s['n']} false alarms, difference "
        f"{interval(s['difference'])}"
        for a, s in again["arms"].items()
    )
    moved = [
        f"{name} {interval(c)} (p {pvalue(c['p'])}), {c['verdict']}"
        for name, c in again["verdicts"].items()
        if (c["sum"], c["p"]) != (summary["verdicts"][name]["sum"], summary["verdicts"][name]["p"])
    ]
    return (
        "\n### Findings read again (computed after the results)\n\nThe finding pattern pairs an "
        "unclosed `<finding>` tag with the next finding's closing tag. Read with a pattern that "
        f"cannot cross an opening tag, the flags change in {again['replies']} of the open and "
        "guided replies: "
        f"{arms or 'no reviewer changes'}; {'; '.join(moved) or 'no prediction changes'}. "
        "Nothing else changes.\n"
    )


def stops(summary: dict) -> str:
    """The stops of the main run, and each difference before and after its change of unloading
    rule: a description added after the run, with no verdict."""
    split = summary.get("unloading_rule")
    if not split:
        return ""
    first = next(iter(split.values()))
    header = (
        f"Reviewer | Difference, {first['before']['n']} pairs finished before | "
        f"Difference, {first['after']['n']} pairs finished after"
    )
    rows = [
        f"{a} | {s['before']['difference']:.2f} | {s['after']['difference']:.2f}"
        for a, s in split.items()
    ]
    intro = f"{STOPS} Each reviewer's difference on the pairs finished before and after it:"
    title = "Stops and the change of unloading rule (descriptive, added after the run, no verdict)"
    return f"\n## {title}\n\n{intro}\n\n{md(header, rows)}"


def map_by_kind(summary: dict, header: str) -> str:
    """Computed after the results: how often walk's map holds each kind of planted link, beside
    the catches of the two reviewers that judge links."""
    cover = summary.get("map_coverage")
    if not cover:
        return ""
    held, maps = cover["by_kind"], cover["maps"]
    rows = [
        f"map holds the link, of {maps} maps | "
        + " | ".join(f"{held[k]} ({held[k] / maps:.2f})" for k in KINDS)
    ]
    for arm in ("walk", "walk-map"):
        if arm in summary["arms"]:
            kinds = summary["arms"][arm]["by_kind"]
            rows.append(f"{arm} catches | " + " | ".join(str(kinds[k]["catches"]) for k in KINDS))
    title = "Walk's map by kind of link (computed after the results)"
    return f"\n### {title}\n\n{md(header, rows)}"


def sound_forms_text(summary: dict) -> str:
    """Computed after the results: whether false alarms fall on sound links that state their limit
    openly or on strong claims resting on strong evidence."""
    arms = summary["arms"]
    first = next(iter(arms.values()))["sound_forms"]
    heads = [f"{name}, {form} (n={c['n']})" for name, f in first.items() for form, c in f.items()]
    rows = [
        f"{a} | "
        + " | ".join(str(c["alarms"]) for f in s["sound_forms"].values() for c in f.values())
        for a, s in arms.items()
    ]
    intro = (
        "In the three design kinds the sound copy shows the planted link either as a weak claim on "
        "weak evidence, which states its limit openly, or as a strong claim on strong evidence. "
        "False alarms at that place, out of the sound copies in each heading:"
    )
    title = "False alarms on the design kinds' sound copies, by the form of the link"
    table = md("Reviewer | " + " | ".join(heads), rows)
    return f"\n### {title} (computed after the results)\n\n{intro}\n\n{table}{judge_rejects(arms)}"


def judge_rejects(arms: dict) -> str:
    """Which sound forms the judge rejects when shown the planted link alone, and how many of the
    two program reviewers' false alarms fall on those forms."""
    if "walk-map" not in arms:
        return ""
    judged = arms["walk-map"]["sound_forms"]
    cells = [(k, f) for k in DESIGN_KINDS for f in SOUND_FORMS.values() if judged[k][f]["alarms"]]
    if not cells:
        return "\nThe judge, shown the planted link alone (walk-map), rejects no sound link here.\n"
    cells.sort(key=lambda cell: -judged[cell[0]][cell[1]]["alarms"])
    named = "; ".join(
        f"{k}, {f}, {judged[k][f]['alarms']} of {judged[k][f]['n']}" for k, f in cells
    )
    held = [
        (arm, sum(arms[arm]["sound_forms"][k][f]["alarms"] for k, f in cells), arms[arm]["alarms"])
        for arm in ("walk-map", "walk")
        if arm in arms
    ]
    shares = [f"{inside} of {arm}'s {total}" for arm, inside, total in held]
    account = f"{shares[0]} false alarms" + "".join(f" and {share}" for share in shares[1:])
    return (
        "\nThe judge, shown the planted link alone (walk-map), rejects the sound link in these "
        f"forms: {named}. They account for {account}.\n"
    )


def lost_links(cover: dict) -> str:
    """Whether the planted links the maps lack were named in a tag the code dropped."""
    keys = ("by_ids", "by_sentence_at_most", "never")
    (ids_, text, never), (b_ids, b_text, b_never) = (
        [d.get(k, 0) for k in keys] for d in (cover["lost"], cover["broken_lost"])
    )
    return (
        f"Of the {ids_ + text + never} planted links the maps lack, {ids_} were named by their IDs "
        f"in a tag the code dropped, at most {text} more by a tag with a sentence where an ID "
        f"belonged, and {never} were never named; of the {b_ids + b_text + b_never} flawed copies "
        f"whose map lacks the broken link, the same counts are {b_ids}, {b_text} and {b_never}."
    )


def interval(s: dict) -> str:
    low, high = s["ci"]
    return f"{s['mean']:.2f} [{low:.2f}, {high:.2f}]"


def pvalue(p: float) -> str:
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def md(header: str, rows: list[str]) -> str:
    """A markdown table from a header and rows written as "a | b | c"."""
    rule = "|" + "---|" * (header.count("|") + 1)
    return "\n".join([f"| {header} |", rule, *(f"| {row} |" for row in rows)]) + "\n"


def tables(summary: dict) -> str:
    arms, n = summary["arms"], summary["complete"]
    main = [
        f"{a} | {s['catches']}/{n} | {s['alarms']}/{n} | {interval(s['difference'])} | "
        f"{s['d_prime']:.2f} | {interval(s['false_flags'])} | {interval(s['clean'])} | "
        f"{s['calls']:.1f} | {s['tokens']:.0f} | {s['unparsed']}"
        for a, s in arms.items()
    ]
    contrasts = [
        f"{name} | {interval(c)} | {pvalue(c['p'])} | "
        + " / ".join(str(c["counts"][str(v)]) for v in range(-2, 3))
        for name, c in summary["contrasts"].items()
    ]
    cover = summary.get("map_coverage")
    coverage = "Map coverage: the walk reviewer has no complete pairs."
    if cover:
        coverage = (
            f"Map coverage (walk): the model's own map contains {cover['share']:.2f} of the "
            f"planted links, with {cover['extra_per_report']:.1f} extra links per report. "
            f"Computed after the results: the map of the flawed copy holds the broken link in "
            f"{cover['broken_in_flawed']} of {n} pairs, and {cover['empty_maps']} of "
            f"{cover['maps']} maps kept no link. {lost_links(cover)}"
        ) + l4_line(summary)
    first = next(iter(arms.values()))
    groups = [f"{k} (n={first['by_kind'][k]['n']})" for k in KINDS] + [f"{x} edited" for x in SIDES]
    cells = {a: [*s["by_kind"].values(), *s["by_side"].values()] for a, s in arms.items()}
    by_group = [
        f"{a} | " + " | ".join(f"{c['catches']} / {c['alarms']}" for c in cs)
        for a, cs in cells.items()
    ]
    left_out = [
        f"{a} | " + " | ".join(f"{v:.2f}" for v in s["without_setting"].values())
        for a, s in arms.items()
    ]
    calls = [
        f"{op} | {s['calls']} | {s['unparsed']} | {s['cut_off']} | {dropped(s)} | "
        f"{s['max_prompt_tokens']}"
        for op, s in summary["calls"].items()
    ]
    if any(s["unknown"] for s in summary["calls"].values()):
        calls_note = (
            "\nIn brackets, computed after the results: what the map tags dropped as unknown-span "
            "held where one span ID belonged.\n"
        )
    else:
        calls_note = ""
    return TEMPLATE.format(
        complete=n,
        pairs=summary["pairs"],
        main=md(MAIN, main),
        approval=approval_counts(summary),
        contrasts=md(CONTRAST, contrasts),
        coverage=coverage,
        verdicts=decided(summary) + claims_text(summary) + clashes_text(summary),
        rule=stops(summary),
        breakdown=md("Reviewer | " + " | ".join(groups), by_group)
        + map_by_kind(summary, "Row | " + " | ".join(groups[: len(KINDS)]))
        + sound_forms_text(summary),
        settings=md("Reviewer | " + " | ".join(f"without {s}" for s in SETTING_NAMES), left_out),
        calls=md(CALLS, calls) + calls_note + prompts_note(summary) + quote_line(summary),
    )


def dropped(s: dict) -> str:
    """Items dropped by code, by reason; a map's unknown-span drops also by what they held."""
    parts = []
    for reason, k in sorted(s["rejected"].items()):
        held = sorted(s["unknown"].items(), key=lambda x: (-x[1], x[0]))
        detail = ", ".join(f"{why} {n}" for why, n in held) if reason == "unknown-span" else ""
        parts.append(f"{reason} {k}" + (f" ({detail})" if detail else ""))
    return ", ".join(parts) or "none"


def figure(summary: dict, path: Path) -> None:
    fig = Figure(figsize=(5.2, 4.6))
    ax = fig.subplots()
    diagonal = "flags the place equally often\nwhether or not it is flawed"
    ax.plot([0, 1], [0, 1], color="0.6", lw=1, ls="--", label=diagonal)
    for arm, s in summary["arms"].items():
        x, y = s["alarm"], s["catch"]
        xerr = [[x["mean"] - x["ci"][0]], [x["ci"][1] - x["mean"]]]
        yerr = [[y["mean"] - y["ci"][0]], [y["ci"][1] - y["mean"]]]
        ax.errorbar(
            x["mean"], y["mean"], xerr=xerr, yerr=yerr, color=COLORS[arm], label=arm, **POINT
        )
    ax.set(xlim=(-0.02, 1.02), ylim=(-0.02, 1.02), aspect="equal")
    ax.set_xlabel("False alarm at the planted link, sound copy (share of pairs)")
    ax.set_ylabel("Catch at the planted link, flawed copy (share of pairs)")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, metadata={"Software": None})


def models_figure(summaries: dict[str, dict], path: Path) -> dict[str, tuple[float, float]]:
    """Part 3's figure, a description: walk minus guided on the difference against the share of
    planted links in walk's own map, one point per model's main run. Returns the points."""
    fig = Figure(figsize=(6.4, 4.6))
    ax = fig.subplots()
    ax.axhline(0, color="0.6", lw=1, ls="--", label="walk and guided equal")
    points = {}
    for run, s in summaries.items():
        x, c = s["map_coverage"]["share"], s["contrasts"]["walk - guided"]
        (low, high), y = c["ci"], c["mean"]
        label = f"{MODELS[run]}: list {x:.2f}, walk minus guided {y:.2f} [{low:.2f}, {high:.2f}]"
        hollow = {"color": "0.15", "mfc": "white", "mew": 1.4, "fmt": MARKERS[run]}  # overlaps show
        ax.errorbar(x, y, yerr=[[y - low], [high - y]], label=label, **POINT | hollow)
        points[MODELS[run]] = (x, y)
    ax.set(xlim=(0, 1.04), ylim=(-0.75, 0.75))
    ax.set_xlabel("Share of the planted links in walk's own list (map coverage)")
    ax.set_ylabel("Walk minus guided, difference per pair (95% interval)")
    ax.legend(loc="upper left", fontsize=7, frameon=False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, metadata={"Software": None})
    return points


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", type=Path, nargs="+", help="folders with pairs.jsonl, log.jsonl")
    parser.add_argument("--figures", type=Path, default=Path("figures"))
    args = parser.parse_args(argv)
    models = {}
    for run in args.runs:
        pairs, log = load_pairs(run / "pairs.jsonl"), Log(run / "log.jsonl")
        main_run = run.name == REGISTERED_RUN
        claude = run.name in CLAUDE_RUNS
        summary = analyse(pairs, log, main_run, RULE_CHANGE if main_run else None, claude)
        (run / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
        if summary["complete"]:
            text = tables(summary)
            if (main_run or claude) and summary["complete"] == summary["pairs"]:
                from skill_vs_harness.after import run_text  # after.py imports this module

                harness = Harness(log, settings=settings_of(log))
                done = {arm: outcomes(harness, arm, pairs) for arm in ARMS}
                text += "\n" + run_text(harness, pairs, done)
            (run / "report.md").write_text(text)
            figure(summary, args.figures / f"{run.name}.png")
            if run.name in MODELS and summary["complete"] == summary["pairs"]:
                models[run.name] = summary
        print(f"{run}: {summary['complete']} of {summary['pairs']} pairs complete")
    if len(models) > 1:  # in the order of MODELS, the small model first
        models_figure(
            {run: models[run] for run in MODELS if run in models}, args.figures / "models.png"
        )


if __name__ == "__main__":
    main()

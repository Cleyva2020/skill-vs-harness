"""Generated research reports, each in a sound copy and a flawed copy.

A report makes six claims, one of each kind. Each claim rests on exactly one other span (a
sentence or a table row); a claim with its evidence is a link, and the list of links is the
report's map. The flawed copy differs from the sound copy in exactly one span, which breaks exactly
one link, so every flaw has an exact location and the sound copy holds the same location intact.

For the three design kinds a link is sound when evidence and claim are both strong or both weak,
and broken when the evidence is weak and the claim strong. Every sentence of a flawed copy
therefore also appears, word for word apart from numbers, in sound copies, and every edited figure
is drawn from the same range a sound copy draws it from: a flaw can only be seen by comparing two
spans.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

KINDS = ("number", "arithmetic", "significance", "causal", "scope", "surrogate")
DESIGN_KINDS = ("causal", "scope", "surrogate")
SIDES = ("claim", "evidence")
CELLS = tuple((kind, side) for kind in KINDS for side in SIDES)
SETTINGS: dict = json.loads((Path(__file__).parent / "settings.json").read_text())
SETTING_NAMES = tuple(SETTINGS)
# Unmistakable significance: p is at most a fifth of the 0.05 threshold or at least four times it.
SIGNIFICANT_P = ("0.001", "0.002", "0.003", "0.004", "0.006", "0.008", "0.01")
NOT_SIGNIFICANT_P = ("0.21", "0.28", "0.34", "0.41", "0.47", "0.56", "0.64", "0.73")
# Unmistakable numeric edits: a value moves by at least this much, while one-decimal rounding can
# explain at most 0.05.
MIN_NUMBER_EDIT, MIN_DERIVED_EDIT = 6.0, 4.0
# The ranges sound copies draw their figures from; an edited figure is drawn again from the same
# range, so it is always one a sound copy could show.
ENROLLED, DROPOUTS, START, RISE = (80, 160), (3, 12), (40.0, 60.0), (2.0, 20.0)
Row = tuple[int, int, float, float]  # enrolled, completed, mean at start, mean at end


@dataclass(frozen=True)
class Link:
    kind: str
    claim: str  # span ID of the claim sentence, e.g. "S12"
    evidence: str  # span ID of the sentence or table row it rests on, e.g. "S3" or "T2"


@dataclass(frozen=True)
class Report:
    text: str  # what a reviewer is shown
    spans: dict[str, str]  # span ID -> text, sentences and table rows in reading order


@dataclass(frozen=True)
class Pair:
    pair_id: str
    setting: str
    kind: str  # kind of the broken link
    side: str  # which of its two spans the edit changed
    links: tuple[Link, ...]  # the map, the same in both copies
    sound: Report
    flawed: Report

    @property
    def broken(self) -> Link:
        return next(link for link in self.links if link.kind == self.kind)


@dataclass(frozen=True)
class State:
    """Everything a report says; a pair is one State and the same State with one edit."""

    setting: str
    rows: tuple[Row, ...]  # one per group
    number_group: int  # the number claim restates the end mean of this group's row
    number_claimed: float
    derived_form: str  # "difference" (end - start) or "rate" (completed / enrolled)
    derived_claimed: float  # stated for the other group's row
    p: str
    significant_claimed: bool
    strengths: tuple[tuple[str, str], ...]  # (evidence, claim) strength per design kind
    fillers: tuple[str, ...]
    order: tuple[tuple[int, ...], ...]  # shuffles of the design, results and conclusion sentences


def derived(row: Row, form: str) -> float:
    """The figure a claim reads off a row: its end mean, its change, or its completion rate."""
    enrolled, completed, start, end = row
    if form == "end":
        return end
    return round(end - start, 1) if form == "difference" else round(100 * completed / enrolled, 1)


def counts(rng: random.Random) -> tuple[int, int]:
    enrolled = rng.randint(*ENROLLED)
    return enrolled, enrolled - rng.randint(*DROPOUTS)


def rise(rng: random.Random) -> float:
    return round(rng.uniform(*RISE), 1)


def sound_state(rng: random.Random, setting: str, n_fillers: int, start: dict) -> State:
    """A random sound report; `start` fixes the strengths of the design kind that will be edited."""
    rows = []
    for _ in range(2):
        begin = round(rng.uniform(*START), 1)
        rows.append((*counts(rng), begin, round(begin + rise(rng), 1)))
    number_group = rng.randrange(2)
    form = rng.choice(("difference", "rate"))
    significant = rng.random() < 0.5
    strengths = tuple(
        start.get(kind, (s, s)) for kind in DESIGN_KINDS for s in [rng.choice(("strong", "weak"))]
    )
    # The unlinked sentences and their places come from their own stream, and every pair orders
    # all of them: the difficulty knob only inserts sentences, without moving any other.
    layout = random.Random(rng.random())
    pool = SETTINGS[setting]["fillers"]
    fillers = tuple(layout.sample(pool, len(pool)))[:n_fillers]
    places = layout.sample(range(3 + len(pool)), 3 + len(pool))
    design_order = tuple(i for i in places if i < 3 + n_fillers)
    return State(
        setting=setting,
        rows=tuple(rows),
        number_group=number_group,
        number_claimed=derived(rows[number_group], "end"),
        derived_form=form,
        derived_claimed=derived(rows[1 - number_group], form),
        p=rng.choice(SIGNIFICANT_P if significant else NOT_SIGNIFICANT_P),
        significant_claimed=significant,
        strengths=strengths,
        fillers=fillers,
        order=(design_order, *(tuple(rng.sample(range(3), 3)) for _ in range(2))),
    )


def redraw(
    draw: Callable[[], Row], figure: Callable[[Row], float], old: float, least: float
) -> Row:
    """Draw a row again, the way a sound copy draws it, until its figure is `least` from `old`."""
    while abs(figure(new := draw()) - old) < least:
        pass
    return new


def edit(rng: random.Random, s: State, kind: str, side: str) -> State:
    """The same report with one span changed so that the link of `kind` is broken. A changed figure
    is drawn again from its sound range, so the edit shows only against the other span."""
    if kind in ("number", "arithmetic"):
        g, form = (
            (s.number_group, "end") if kind == "number" else (1 - s.number_group, s.derived_form)
        )
        enrolled, completed, begin, end = s.rows[g]

        def draw() -> Row:
            if form == "rate":
                return (*counts(rng), begin, end)
            return (enrolled, completed, begin, round(begin + rise(rng), 1))

        claimed = s.number_claimed if kind == "number" else s.derived_claimed
        least = MIN_NUMBER_EDIT if kind == "number" else MIN_DERIVED_EDIT
        row = redraw(draw, lambda r: derived(r, form), claimed, least)
        if side == "evidence":
            return replace(s, rows=tuple(row if i == g else r for i, r in enumerate(s.rows)))
        field = "number_claimed" if kind == "number" else "derived_claimed"
        return replace(s, **{field: derived(row, form)})
    if kind == "significance" and side == "claim":
        return replace(s, significant_claimed=not s.significant_claimed)
    if kind == "significance":
        flipped = NOT_SIGNIFICANT_P if s.p in SIGNIFICANT_P else SIGNIFICANT_P
        return replace(s, p=rng.choice(flipped))
    i = DESIGN_KINDS.index(kind)
    strengths = list(s.strengths)
    strengths[i] = ("weak", "strong")  # weaken the evidence, or strengthen the claim
    return replace(s, strengths=tuple(strengths))


def render(s: State) -> tuple[Report, tuple[Link, ...]]:
    """Number the sentences S1.. and table rows T1.. in reading order; return the map too."""
    w = SETTINGS[s.setting]
    phrases, other = w["group_phrases"], 1 - s.number_group
    claim_of = {
        "number": w["number"].format(group=phrases[s.number_group], x=f"{s.number_claimed:.1f}"),
        "arithmetic": w[s.derived_form].format(group=phrases[other], x=f"{s.derived_claimed:.1f}"),
        "significance": w["significance"]["yes" if s.significant_claimed else "no"],
    }
    evidence_of = {
        "number": f"T{s.number_group + 1}",
        "arithmetic": f"T{other + 1}",
        "significance": w["significance"]["evidence"].format(p=s.p),
    }
    for kind, (ev, cl) in zip(DESIGN_KINDS, s.strengths, strict=True):
        evidence_of[kind], claim_of[kind] = w[kind]["evidence"][ev], w[kind]["claim"][cl]
    design = [evidence_of[k] for k in DESIGN_KINDS] + list(s.fillers)
    sections = [
        ("Design", [design[i] for i in s.order[0]]),
        ("Results", [evidence_of["significance"]] + [claim_of[KINDS[i]] for i in s.order[1]]),
        ("Conclusion", [claim_of[DESIGN_KINDS[i]] for i in s.order[2]]),
    ]
    spans: dict[str, str] = {}
    lines = [f"Report: {w['title']}", ""]
    header = ["Row", "Group", *w["columns"]]
    for title, sentences in sections:
        lines.append(title)
        if title == "Results":
            lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            for g, row in enumerate(s.rows):
                cells = [w["groups"][g], str(row[0]), str(row[1]), f"{row[2]:.1f}", f"{row[3]:.1f}"]
                spans[f"T{g + 1}"] = "; ".join(
                    f"{h}: {c}" for h, c in zip(header[1:], cells, strict=True)
                )
                lines.append(f"| T{g + 1} | " + " | ".join(cells) + " |")
        for sentence in sentences:
            span = f"S{sum(k.startswith('S') for k in spans) + 1}"
            spans[span] = sentence
            lines.append(f"[{span}] {sentence}")
        lines.append("")
    where = {text: span for span, text in spans.items()}
    links = tuple(
        Link(kind, where[claim_of[kind]], where.get(evidence_of[kind], evidence_of[kind]))
        for kind in KINDS
    )
    return Report("\n".join(lines).strip() + "\n", spans), links


def make_pair(pair_id: str, seed: str, setting: str, kind: str, side: str, n_fillers: int) -> Pair:
    rng = random.Random(seed)
    start = {kind: ("weak", "weak") if side == "claim" else ("strong", "strong")}
    sound = sound_state(rng, setting, n_fillers, start if kind in DESIGN_KINDS else {})
    sound_report, links = render(sound)
    flawed_report, flawed_links = render(edit(rng, sound, kind, side))
    assert flawed_links == links, "an edit must not move any span"
    return Pair(pair_id, setting, kind, side, links, sound_report, flawed_report)


def make_pairs(n: int, seed: int, n_fillers: int, prefix: str) -> list[Pair]:
    """`n` pairs cycling through the 12 cells of kind x edited side; each block of 12 starts the
    settings one place later, so every cell meets every setting."""
    pairs = []
    for i in range(n):
        kind, side = CELLS[i % len(CELLS)]
        setting = SETTING_NAMES[(i + i // len(CELLS)) % len(SETTING_NAMES)]
        pair_id = f"{prefix}{i + 1:03d}"
        pairs.append(make_pair(pair_id, f"{seed}-{i}", setting, kind, side, n_fillers))
    return pairs


def pair_to_json(p: Pair) -> dict:
    return {
        "pair_id": p.pair_id,
        "setting": p.setting,
        "kind": p.kind,
        "side": p.side,
        "links": [[link.kind, link.claim, link.evidence] for link in p.links],
        "sound": {"text": p.sound.text, "spans": p.sound.spans},
        "flawed": {"text": p.flawed.text, "spans": p.flawed.spans},
    }


def pair_from_json(d: dict) -> Pair:
    links = tuple(Link(*link) for link in d["links"])
    copies = [Report(d[c]["text"], d[c]["spans"]) for c in ("sound", "flawed")]
    return Pair(d["pair_id"], d["setting"], d["kind"], d["side"], links, *copies)

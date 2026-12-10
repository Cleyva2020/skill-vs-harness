"""Clashes between spans in a sound copy, found after the runs.

Every link of a sound copy is sound by the instrument's definition: a claim checked against its one
evidence span. But the generator draws each group's start mean, its rise and the p-value
independently, so a claim or a figure can still clash with a span outside its link. Three forms
are counted, read from the rendered text alone:

- `attributed`: the strong causal claim ("Any difference ... can be attributed to ...") beside a
  p-value at or above the stated threshold. Spans: the causal claim and the p-value sentence.
- `start gap`: groups assigned at random whose start means differ by 10 points or more. Spans:
  both table rows and the sentence saying how the groups were formed.
- `change gap`: a p-value at or above the threshold while the two groups' changes (end minus
  start) differ by 10 points or more. Spans: both table rows and the p-value sentence.

A clash touches the scored link when it shares a span with the link the flawed copy breaks; only
such a clash can make a flag in the sound copy count as a false alarm at the same place.
"""

from __future__ import annotations

import re

from skill_vs_harness.reports import SETTINGS, Pair

FORMS = ("attributed", "start gap", "change gap")
GAP = 10.0  # points on the outcome's 0 to 100 scale
P_VALUE = re.compile(r"p = (\d*\.\d+)")
THRESHOLD = re.compile(r"significance was (\d*\.\d+)")


def start_and_end(row: str) -> tuple[float, float]:
    """The last two figures of a table row, "Group: X; ...; Mean ... start: 52.7; Mean ...: 56.9".
    Fields are split first, because a header can hold digits ("Mean score at 12 weeks")."""
    values = [field.rsplit(": ", 1)[1] for field in row.split("; ")]
    return float(values[-2]), float(values[-1])


def clashes(pair: Pair) -> dict[str, frozenset[str]]:
    """The clashes in the pair's sound copy: form -> the spans it involves."""
    spans = pair.sound.spans
    link = {k.kind: k for k in pair.links}
    causal, significance = link["causal"], link["significance"]
    wording = SETTINGS[pair.setting]["causal"]
    p = float(P_VALUE.search(spans[significance.evidence]).group(1))
    threshold = float(THRESHOLD.search(spans[significance.evidence]).group(1))
    (start_1, end_1), (start_2, end_2) = (start_and_end(spans[t]) for t in ("T1", "T2"))
    # one decimal on both sides, so 10.0 is not lost to floating point
    start_gap = round(abs(start_1 - start_2), 1)
    change_gap = round(abs((end_1 - start_1) - (end_2 - start_2)), 1)
    found = {}
    if spans[causal.claim] == wording["claim"]["strong"] and p >= threshold:
        found["attributed"] = frozenset({causal.claim, significance.evidence})
    if spans[causal.evidence] == wording["evidence"]["strong"] and start_gap >= GAP:
        found["start gap"] = frozenset({"T1", "T2", causal.evidence})
    if p >= threshold and change_gap >= GAP:
        found["change gap"] = frozenset({"T1", "T2", significance.evidence})
    return found


def on_scored_link(pair: Pair, found: dict[str, frozenset[str]]) -> bool:
    """Whether any clash shares a span with the link the flawed copy breaks."""
    scored = {pair.broken.claim, pair.broken.evidence}
    return any(scored & spans for spans in found.values())

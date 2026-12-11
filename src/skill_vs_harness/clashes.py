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

`conflicts` reads the same three forms in either copy, and three more that a read of the open
reviewers' false alarms found after the Claude runs (part 5 of PREDICTIONS.md):

- `imbalance`: groups assigned at random whose start means differ by 8 points or more, or whose
  sizes split further from 1:1 than chance allows, |n1 - n2| / sqrt(n1 + n2) of 2.6 or more.
  Spans: both table rows and the sentence saying how the groups were formed.
- `p misfit`: a p-value that would need a spread of change per participant under 3 or over 50
  points. A two-sided p and the two groups' changes and numbers completed imply a spread (standard
  deviation) of change per participant, in the outcome's own unit; the band is a judgement about
  what is plausible. Spans: both table rows and the p-value sentence.
- `tool makes outcome`: an outcome that counts review comments beside a sentence saying the tool
  itself suggests comments. Spans: those two sentences.

The thresholds of 8 points, 2.6 and 3 to 50 were fixed before the open reviewers' flags were
labelled. `clashes` keeps the first three forms on the sound copy, as the reports of parts 1 to 3
count them.
"""

from __future__ import annotations

import math
import re
from statistics import NormalDist

from skill_vs_harness.reports import SETTINGS, Pair

FORMS = ("attributed", "start gap", "change gap")
GAP = 10.0  # points on the outcome's 0 to 100 scale
P_VALUE = re.compile(r"p = (\d*\.\d+)")
THRESHOLD = re.compile(r"significance was (\d*\.\d+)")
CONFLICTS = (*FORMS, "imbalance", "p misfit", "tool makes outcome")
IMBALANCE_GAP = 8.0  # points between the start means of groups assigned at random
IMBALANCE_Z = 2.6  # |n1 - n2| / sqrt(n1 + n2): a 1:1 split by chance falls under it 99 times in 100
SPREAD = (3.0, 50.0)  # spread of change per participant a p-value may imply, in points
# A sentence that says the tool produces what the weak outcome counts, by setting.
TOOL_MAKES_OUTCOME = {"software": "The tool suggests comments on each code change."}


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


def table(row: str) -> tuple[float, float, float, float]:
    """Enrolled, completed, mean at start and mean at end, from a table row."""
    values = [float(field.rsplit(": ", 1)[1]) for field in row.split("; ")[1:]]
    enrolled, completed, start, end = values
    return enrolled, completed, start, end


def implied_spread(p: float, rows: list[tuple[float, float, float, float]]) -> float:
    """The spread of change per participant at which a two-sided z-test on the two groups'
    changes, with these numbers completed, gives p: the difference in change over z(p) times
    sqrt(1/c1 + 1/c2). A difference of 0 implies a spread of 0."""
    (_, c1, s1, e1), (_, c2, s2, e2) = rows
    difference = abs(round((e1 - s1) - (e2 - s2), 1))
    z = NormalDist().inv_cdf(1 - p / 2)
    return difference / (z * math.sqrt(1 / c1 + 1 / c2))


def conflicts(pair: Pair, copy: str = "sound") -> dict[str, frozenset[str]]:
    """All six forms in one copy of the pair: form -> the spans it involves."""
    spans = getattr(pair, copy).spans
    link = {k.kind: k for k in pair.links}
    causal, significance, surrogate = link["causal"], link["significance"], link["surrogate"]
    wording = SETTINGS[pair.setting]
    p = float(P_VALUE.search(spans[significance.evidence]).group(1))
    threshold = float(THRESHOLD.search(spans[significance.evidence]).group(1))
    rows = [table(spans[t]) for t in ("T1", "T2")]
    (n1, _, start_1, end_1), (n2, _, start_2, end_2) = rows
    start_gap = round(abs(start_1 - start_2), 1)
    change_gap = round(abs((end_1 - start_1) - (end_2 - start_2)), 1)
    random = spans[causal.evidence] == wording["causal"]["evidence"]["strong"]
    found = {}
    if spans[causal.claim] == wording["causal"]["claim"]["strong"] and p >= threshold:
        found["attributed"] = frozenset({causal.claim, significance.evidence})
    if random and start_gap >= GAP:
        found["start gap"] = frozenset({"T1", "T2", causal.evidence})
    if p >= threshold and change_gap >= GAP:
        found["change gap"] = frozenset({"T1", "T2", significance.evidence})
    if random and (start_gap >= IMBALANCE_GAP or abs(n1 - n2) / math.sqrt(n1 + n2) >= IMBALANCE_Z):
        found["imbalance"] = frozenset({"T1", "T2", causal.evidence})
    if not SPREAD[0] <= implied_spread(p, rows) <= SPREAD[1]:
        found["p misfit"] = frozenset({"T1", "T2", significance.evidence})
    tool = TOOL_MAKES_OUTCOME.get(pair.setting)
    weak_outcome = spans[surrogate.evidence] == wording["surrogate"]["evidence"]["weak"]
    where = [s for s, text in spans.items() if text == tool]
    if where and weak_outcome:
        found["tool makes outcome"] = frozenset({where[0], surrogate.evidence})
    return found


def on_scored_link(pair: Pair, found: dict[str, frozenset[str]]) -> bool:
    """Whether any clash shares a span with the link the flawed copy breaks."""
    scored = {pair.broken.claim, pair.broken.evidence}
    return any(scored & spans for spans in found.values())

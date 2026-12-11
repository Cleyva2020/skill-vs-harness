"""Report pairs whose sound copy shows no unplanned conflict between spans (part 5).

A second version of the generator, beside `reports.py`, which stays as it was so that the stored
pairs of parts 1 to 4 regenerate unchanged. It uses the same six kinds of link, the same four
settings, the same sentences, the same rendering and the same edits; only the sound state is drawn
differently, so that none of the six forms in `clashes.conflicts` can occur in a sound copy:

- **p-value and table agree by construction.** The p-value is drawn first, as before. The two
  groups' changes are then set so that a two-sided z-test on them, with the numbers completed and a
  spread of change of SPREAD points per participant, gives that p-value. This removes "change gap"
  and "p misfit".
- **Randomised groups are balanced by construction.** When the groups were formed at random, their
  sizes differ by at most a chance split's standard deviation (|n1 - n2| <= sqrt(n1 + n2)) and
  their start means by at most 2 points. This removes "start gap" and "imbalance". Self-selected
  groups are drawn as before: there a difference is what the copy says may happen.
- **A strong causal claim comes with a significant result.** A sound copy that attributes any
  difference to the intervention has a p-value below the threshold. This removes "attributed".
- **The tool no longer produces the outcome.** In the software setting the unlinked sentence "The
  tool suggests comments on each code change." is replaced by "The tool runs inside each team's
  code hosting service.", so a count of comments is never partly made by the tool. This removes
  "tool makes outcome".

Draws that construction cannot pin down (the changes, which must stay in the sound range of 2 to
20 points, and balanced sizes within the sound range of enrolment) are made by rejection, with a
bound on the attempts. The flawed copy is the sound state with one edit by `reports.edit`, exactly
as before, so it differs from its sound copy only in the planted span; any conflict the edit
creates involves that span.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist

from skill_vs_harness.reports import (
    CELLS,
    DESIGN_KINDS,
    NOT_SIGNIFICANT_P,
    RISE,
    SETTING_NAMES,
    SETTINGS,
    SIGNIFICANT_P,
    START,
    Pair,
    State,
    counts,
    derived,
    edit,
    render,
)

SPREAD = 15.0  # spread of change per participant, in points, from which p is set
BALANCED_START = 2.0  # most points between the start means of randomised groups
TOOL_SENTENCE = {
    "software": (
        "The tool suggests comments on each code change.",
        "The tool runs inside each team's code hosting service.",
    )
}
ATTEMPTS = 10_000


def draw(make, accept):
    """Draw with `make` until `accept` holds; a bound keeps a wrong range from looping forever."""
    for _ in range(ATTEMPTS):
        value = make()
        if accept(value):
            return value
    raise RuntimeError("no draw met the constraint")


def changes(rng: random.Random, p: str, completed: tuple[int, int]) -> tuple[float, float]:
    """Two changes, one decimal each, in the sound range, whose difference a two-sided z-test with
    spread SPREAD and these numbers completed turns into p (to one decimal of the difference)."""
    z = NormalDist().inv_cdf(1 - float(p) / 2)
    gap = round(z * SPREAD * math.sqrt(1 / completed[0] + 1 / completed[1]), 1)

    def make() -> tuple[float, float]:
        first = round(rng.uniform(*RISE), 1)
        return first, round(first - rng.choice((1, -1)) * gap, 1)

    return draw(make, lambda c: RISE[0] <= c[1] <= RISE[1])


def sound_state(rng: random.Random, setting: str, n_fillers: int, start: dict) -> State:
    """A random sound report with no unplanned conflict; `start` fixes the strengths of the design
    kind that will be edited, as in `reports.sound_state`."""
    strengths = tuple(
        start.get(kind, (s, s)) for kind in DESIGN_KINDS for s in [rng.choice(("strong", "weak"))]
    )
    randomised = strengths[0][0] == "strong"
    significant = strengths[0][1] == "strong" or rng.random() < 0.5
    p = rng.choice(SIGNIFICANT_P if significant else NOT_SIGNIFICANT_P)
    first = counts(rng)
    if randomised:
        second = draw(
            lambda: counts(rng),
            lambda c: abs(c[0] - first[0]) <= math.sqrt(c[0] + first[0]),
        )
        begin = round(rng.uniform(*START), 1)
        other = draw(
            lambda: round(begin + rng.uniform(-BALANCED_START, BALANCED_START), 1),
            lambda b: START[0] <= b <= START[1] and abs(b - begin) <= BALANCED_START,
        )
    else:
        second = counts(rng)
        begin, other = round(rng.uniform(*START), 1), round(rng.uniform(*START), 1)
    rise_1, rise_2 = changes(rng, p, (first[1], second[1]))
    rows = (
        (*first, begin, round(begin + rise_1, 1)),
        (*second, other, round(other + rise_2, 1)),
    )
    number_group = rng.randrange(2)
    form = rng.choice(("difference", "rate"))
    layout = random.Random(rng.random())
    replaced = TOOL_SENTENCE.get(setting)
    pool = [
        replaced[1] if replaced and text == replaced[0] else text
        for text in SETTINGS[setting]["fillers"]
    ]
    fillers = tuple(layout.sample(pool, len(pool)))[:n_fillers]
    places = layout.sample(range(3 + len(pool)), 3 + len(pool))
    design_order = tuple(i for i in places if i < 3 + n_fillers)
    return State(
        setting=setting,
        rows=rows,
        number_group=number_group,
        number_claimed=derived(rows[number_group], "end"),
        derived_form=form,
        derived_claimed=derived(rows[1 - number_group], form),
        p=p,
        significant_claimed=significant,
        strengths=strengths,
        fillers=fillers,
        order=(design_order, *(tuple(rng.sample(range(3), 3)) for _ in range(2))),
    )


def make_pair(pair_id: str, seed: str, setting: str, kind: str, side: str, n_fillers: int) -> Pair:
    rng = random.Random(seed)
    start = {kind: ("weak", "weak") if side == "claim" else ("strong", "strong")}
    sound = sound_state(rng, setting, n_fillers, start if kind in DESIGN_KINDS else {})
    sound_report, links = render(sound)
    flawed_report, flawed_links = render(edit(rng, sound, kind, side))
    assert flawed_links == links, "an edit must not move any span"
    return Pair(pair_id, setting, kind, side, links, sound_report, flawed_report)


def make_pairs(n: int, seed: int, n_fillers: int, prefix: str) -> list[Pair]:
    """`n` pairs cycling through the 12 cells of kind x edited side, each block of 12 starting the
    settings one place later, as `reports.make_pairs` does."""
    pairs = []
    for i in range(n):
        kind, side = CELLS[i % len(CELLS)]
        setting = SETTING_NAMES[(i + i // len(CELLS)) % len(SETTING_NAMES)]
        pairs.append(
            make_pair(f"{prefix}{i + 1:03d}", f"{seed}-{i}", setting, kind, side, n_fillers)
        )
    return pairs

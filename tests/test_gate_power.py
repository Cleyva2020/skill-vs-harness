"""Amendment 1's table of gate power, recomputed by exact enumeration from its definition. Before
the rule a pair's catch is 1 with chance c1 and its false alarm 1 with chance a1, after it c2 and
a2, every draw independent; the D score is catch minus false alarm, the false-alarm score is minus
the false alarm; the decision is refine.gates itself; a cell is the chance of acceptance times
100, rounded."""

from functools import cache
from itertools import product
from math import comb

import pytest

from skill_vs_harness import refine
from skill_vs_harness.scoring import Outcome

TABLE = {  # (c1, a1, c2, a2): D gate at 24 and 48 pairs, false-alarm gate at 24 and 48
    (0.82, 0.67, 0.82, 0.67): (3, 3, 2, 3),
    (0.82, 0.67, 0.80, 0.47): (18, 34, 29, 56),
    (0.82, 0.67, 0.82, 0.33): (49, 81, 67, 94),
    (0.82, 0.67, 0.82, 0.17): (83, 99, 96, 100),
    (0.82, 0.67, 0.40, 0.20): (5, 8, 93, 100),
}
SCORES = {"D": lambda catch, alarm: catch - alarm, "false alarm": lambda catch, alarm: -alarm}


def one_pair(c1: float, a1: float, c2: float, a2: float, score) -> tuple[float, float, float]:
    """The chances that one pair's score rises, falls and stays, over all 16 draws."""
    up = down = 0.0
    for draws in product((0, 1), repeat=4):
        chance = 1.0
        for value, p in zip(draws, (c1, a1, c2, a2), strict=True):
            chance *= p if value else 1 - p
        before, after = score(draws[0], draws[1]), score(draws[2], draws[3])
        up += chance * (after > before)
        down += chance * (after < before)
    return up, down, 1 - up - down


def outcome(catch: int, alarm: int) -> Outcome:
    return Outcome("p", "scope", "claim", catch, alarm, alarm)


@cache
def accepted(gate: str, up: int, down: int, n: int) -> bool:
    """refine.gates' decision when, of n pairs, `up` rise and `down` fall on the gate's score."""
    low, high = (outcome(0, 0), outcome(1, 0)) if gate == "D" else (outcome(0, 1), outcome(0, 0))
    same = [outcome(0, 0)] * (n - up - down)
    before = [low] * up + [high] * down + same
    after = [high] * up + [low] * down + same
    return refine.gates(before, after)[gate]["accept"]


def power(c1: float, a1: float, c2: float, a2: float, n: int, gate: str) -> int:
    up, down, same = one_pair(c1, a1, c2, a2, SCORES[gate])
    chance = sum(
        comb(n, u) * comb(n - u, w) * up**u * down**w * same ** (n - u - w)
        for u in range(n + 1)
        for w in range(n - u + 1)
        if accepted(gate, u, w, n)
    )
    return round(100 * chance)


def test_the_decisions_behind_the_table_are_refine_s_gates():
    assert not accepted("D", 4, 0, 24) and accepted("D", 5, 0, 24)  # p = 1/16, then 1/32
    assert accepted("false alarm", 9, 2, 48) and not accepted("false alarm", 6, 1, 48)


@pytest.mark.parametrize("rates", TABLE)
def test_amendment_1_table(rates):
    cells = tuple(power(*rates, n, gate) for gate in ("D", "false alarm") for n in (24, 48))
    assert cells == TABLE[rates]

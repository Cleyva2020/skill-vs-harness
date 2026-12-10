"""Scoring by location: did a reviewer flag the planted link, in the flawed copy and the sound one?

A flag is a set of span IDs (a finding's cited spans, or a link judged "not supported"). Scoring
reads only span IDs, so no model judges any text. A reviewer that flags every link scores a
difference of 0, and so does one that flags nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

from skill_vs_harness.reports import Link, Pair

Flags = Sequence[frozenset[str]]


@dataclass(frozen=True)
class Outcome:
    """One reviewer on one pair."""

    pair_id: str
    kind: str
    side: str
    catch: int  # flawed copy: some flag cites a span of the broken link
    alarm: int  # sound copy: some flag cites a span of that same, intact link
    false_flags: int  # flags on the sound copy, every one of them false

    @property
    def difference(self) -> int:
        return self.catch - self.alarm


def touches(flags: Flags, link: Link) -> bool:
    return any({link.claim, link.evidence} & flag for flag in flags)


def outcome(pair: Pair, sound_flags: Flags, flawed_flags: Flags) -> Outcome:
    broken = pair.broken
    return Outcome(
        pair.pair_id,
        pair.kind,
        pair.side,
        catch=int(touches(flawed_flags, broken)),
        alarm=int(touches(sound_flags, broken)),
        false_flags=len(sound_flags),
    )


def bootstrap(values: Sequence[float], seed: int = 0, reps: int = 10_000) -> tuple[float, float]:
    """Percentile 95% interval for the mean, resampling pairs (one pair is one unit)."""
    x = np.asarray(values, dtype=float)
    idx = np.random.default_rng(seed).integers(0, len(x), size=(reps, len(x)))
    low, high = np.quantile(x[idx].mean(axis=1), [0.025, 0.975])
    return float(low), float(high)


def sign_flip_p(values: Sequence[int]) -> float:
    """Exact two-sided p for a mean of paired integer differences, under the null that each pair's
    difference is equally likely to have either sign. All 2^m sign patterns are counted by
    convolution (m = number of nonzero differences), so no sampling is involved."""
    counts = {0: 1}
    nonzero = [abs(int(v)) for v in values if v != 0]
    for v in nonzero:
        new: dict[int, int] = {}
        for total, c in counts.items():
            new[total + v] = new.get(total + v, 0) + c
            new[total - v] = new.get(total - v, 0) + c
        counts = new
    observed = abs(int(sum(values)))
    return sum(c for total, c in counts.items() if abs(total) >= observed) / 2 ** len(nonzero)


def d_prime(catches: int, alarms: int, n: int) -> float:
    """Sensitivity z(catch rate) - z(false-alarm rate), assuming equal-variance normal evidence;
    the log-linear correction (add 0.5 to each count, 1 to n) keeps rates of 0 and 1 finite."""
    z = NormalDist().inv_cdf
    return z((catches + 0.5) / (n + 1)) - z((alarms + 0.5) / (n + 1))


def summarize(outcomes: Sequence[Outcome], seed: int = 0) -> dict:
    """The headline rates for one reviewer, each with a bootstrap interval over pairs."""
    n = len(outcomes)
    rates = {
        "catch": [o.catch for o in outcomes],
        "alarm": [o.alarm for o in outcomes],
        "difference": [o.difference for o in outcomes],
        "false_flags": [o.false_flags for o in outcomes],
        "clean": [int(o.false_flags == 0) for o in outcomes],
    }
    summary: dict = {"n": n}
    for name, values in rates.items():
        summary[name] = {"mean": float(np.mean(values)), "ci": bootstrap(values, seed)}
    summary["catches"], summary["alarms"] = sum(rates["catch"]), sum(rates["alarm"])
    summary["d_prime"] = d_prime(summary["catches"], summary["alarms"], n)
    return summary


def contrast(a: Sequence[Outcome], b: Sequence[Outcome], seed: int = 0) -> dict:
    """Paired contrast of the difference, reviewer a minus reviewer b, over the same pairs."""
    assert [o.pair_id for o in a] == [o.pair_id for o in b], "contrasts need the same pairs"
    values = [x.difference - y.difference for x, y in zip(a, b, strict=True)]
    return {
        "n": len(values),
        "mean": float(np.mean(values)),
        "ci": bootstrap(values, seed),
        "p": sign_flip_p(values),
        "counts": {str(v): values.count(v) for v in range(-2, 3)},
    }

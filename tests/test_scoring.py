"""The scoring and statistics recover known answers, including from simulated reviewers whose true
catch and false-alarm rates are set in advance."""

import itertools
import random

import numpy as np
import pytest

from skill_vs_harness.reports import make_pairs
from skill_vs_harness.scoring import (
    bootstrap,
    contrast,
    d_prime,
    outcome,
    sign_flip_p,
    summarize,
)

PAIRS = make_pairs(960, seed=21, n_fillers=4, prefix="r")


def link_flag(link):
    return frozenset({link.claim, link.evidence})


def simulate(pairs, catch, alarm, other=0.0, seed=0):
    """A reviewer that flags the broken link in the flawed copy with probability `catch`, the same
    link in the sound copy with probability `alarm`, and each other link in either copy with
    probability `other`."""
    rng = random.Random(seed)
    outcomes = []
    for pair in pairs:
        copies = []
        for p_planted in (alarm, catch):
            flags = [link_flag(pair.broken)] if rng.random() < p_planted else []
            flags += [link_flag(k) for k in pair.links if k != pair.broken and rng.random() < other]
            copies.append(flags)
        outcomes.append(outcome(pair, *copies))
    return outcomes


def test_perfect_reviewer_scores_one_and_flag_everything_scores_zero():
    perfect = summarize(simulate(PAIRS, catch=1, alarm=0))
    assert (perfect["catch"]["mean"], perfect["alarm"]["mean"]) == (1, 0)
    assert perfect["difference"]["mean"] == 1 and perfect["clean"]["mean"] == 1
    everything = summarize(simulate(PAIRS, catch=1, alarm=1, other=1))
    assert everything["difference"]["mean"] == 0 and everything["false_flags"]["mean"] == 6
    nothing = summarize(simulate(PAIRS, catch=0, alarm=0))
    assert nothing["difference"]["mean"] == 0 and nothing["clean"]["mean"] == 1


@pytest.mark.parametrize(("catch", "alarm"), [(0.3, 0.3), (0.7, 0.2), (0.5, 0.1), (0.9, 0.6)])
def test_simulated_rates_are_recovered(catch, alarm):
    s = summarize(simulate(PAIRS, catch, alarm, other=0.2, seed=1))
    assert abs(s["catch"]["mean"] - catch) < 0.05
    assert abs(s["alarm"]["mean"] - alarm) < 0.05
    assert s["difference"]["ci"][0] < catch - alarm < s["difference"]["ci"][1]
    assert abs(s["false_flags"]["mean"] - (alarm + 5 * 0.2)) < 0.1


def test_flags_elsewhere_do_not_count_as_catches_or_alarms():
    s = summarize(simulate(PAIRS, catch=0, alarm=0, other=1))
    assert s["catch"]["mean"] == s["alarm"]["mean"] == 0
    assert s["false_flags"]["mean"] == 5 and s["clean"]["mean"] == 0


def test_interval_for_the_difference_covers_the_truth():
    covered = 0
    for run in range(200):
        pairs = PAIRS[(run % 10) * 96 : (run % 10 + 1) * 96]
        values = [o.difference for o in simulate(pairs, 0.6, 0.3, seed=run)]
        low, high = bootstrap(values, seed=run, reps=2000)
        covered += low <= 0.3 <= high
    assert covered >= 180  # nominal 95%; 180 of 200 allows for sampling


def test_sign_flip_matches_brute_force():
    rng = random.Random(5)
    for _ in range(50):
        values = [rng.choice(range(-2, 3)) for _ in range(rng.randint(1, 10))]
        observed = abs(sum(values))
        patterns = list(itertools.product((-1, 1), repeat=len(values)))
        sums = [abs(sum(s * v for s, v in zip(signs, values, strict=True))) for signs in patterns]
        extreme = sum(total >= observed for total in sums)
        assert sign_flip_p(values) == pytest.approx(extreme / len(patterns))
    assert sign_flip_p([1, 1, 1, 1, 1]) == pytest.approx(2 / 32)
    assert sign_flip_p([0, 0]) == 1.0


def test_contrast_holds_its_size_under_the_null_and_detects_a_real_gap():
    rejections, detections = 0, 0
    for run in range(300):
        pairs = PAIRS[(run % 10) * 96 : (run % 10 + 1) * 96]
        a = simulate(pairs, 0.5, 0.3, seed=2 * run)
        b = simulate(pairs, 0.5, 0.3, seed=2 * run + 1)
        rejections += contrast(a, b)["p"] < 0.05
        if run < 50:
            strong = simulate(pairs, 0.8, 0.1, seed=run)
            detections += contrast(strong, b)["p"] < 0.05
    assert rejections <= 0.07 * 300
    assert detections >= 45


def test_d_prime_is_zero_without_discrimination_and_grows_with_it():
    assert d_prime(30, 30, 96) == pytest.approx(0)
    assert d_prime(80, 10, 96) > d_prime(60, 30, 96) > 0
    assert d_prime(96, 0, 96) == pytest.approx(-d_prime(0, 96, 96))


def test_bootstrap_interval_has_zero_width_when_outcomes_do_not_vary():
    assert bootstrap([1] * 20) == (1.0, 1.0)
    low, high = bootstrap(np.r_[np.ones(50), np.zeros(50)])
    assert low < 0.5 < high

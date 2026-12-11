"""Part 5's generator: sound copies with no unplanned conflict, flaws only at the planted place,
and the stored pairs of parts 1 to 4 unchanged."""

import json
import math
import re
from pathlib import Path

import pytest

from skill_vs_harness import consistent, reports
from skill_vs_harness.clashes import CONFLICTS, FORMS, clashes, conflicts, implied_spread, table
from skill_vs_harness.reports import pair_from_json, pair_to_json

from checker import link_is_sound

RESULTS = Path(__file__).parent.parent / "results"
PART5 = consistent.make_pairs(96, seed=20261216, n_fillers=12, prefix="part5-")
WIDE = consistent.make_pairs(480, seed=7, n_fillers=12, prefix="w5-")
STORED = [
    pair_from_json(json.loads(line))
    for line in (RESULTS / "main" / "pairs.jsonl").read_text().splitlines()
]


def lines(pairs):
    return "".join(json.dumps(pair_to_json(p)) + "\n" for p in pairs)


def test_the_committed_part_5_pairs_are_the_generators_own():
    assert (RESULTS / "part5" / "pairs.jsonl").read_text() == lines(PART5)


def test_the_stored_main_pairs_still_regenerate_from_the_old_generator():
    old = reports.make_pairs(96, seed=20261212, n_fillers=12, prefix="main-")
    assert (RESULTS / "main" / "pairs.jsonl").read_text() == lines(old)


@pytest.mark.parametrize("pair", PART5 + WIDE, ids=lambda p: p.pair_id)
def test_a_sound_copy_shows_none_of_the_six_forms(pair):
    assert conflicts(pair, "sound") == {}


@pytest.mark.parametrize("pair", PART5 + WIDE, ids=lambda p: p.pair_id)
def test_the_flawed_copy_differs_only_at_the_planted_place(pair):
    sound, flawed = pair.sound.spans, pair.flawed.spans
    assert sound.keys() == flawed.keys()
    assert [s for s in sound if sound[s] != flawed[s]] == [getattr(pair.broken, pair.side)]
    for link in pair.links:
        assert link_is_sound(link.kind, sound[link.claim], sound[link.evidence])
        assert link_is_sound(link.kind, flawed[link.claim], flawed[link.evidence]) == (
            link != pair.broken
        )
    planted = {pair.broken.claim, pair.broken.evidence}
    assert all(planted & spans for spans in conflicts(pair, "flawed").values())


def test_the_construction_holds_with_room_to_spare():
    for pair in PART5 + WIDE:
        spans = pair.sound.spans
        link = {k.kind: k for k in pair.links}
        rows = [table(spans[t]) for t in ("T1", "T2")]
        (n1, _, start_1, _), (n2, _, start_2, _) = rows
        p = float(re.search(r"p = (\d*\.\d+)", spans[link["significance"].evidence]).group(1))
        assert 12 <= implied_spread(p, rows) <= 18  # set from 15; 3 to 50 is the form's limit
        if "at random" in spans[link["causal"].evidence]:
            assert abs(start_1 - start_2) <= 2.0 + 1e-9
            assert abs(n1 - n2) <= math.sqrt(n1 + n2)
        if "can be attributed" in spans[link["causal"].claim]:
            assert p < 0.05
        assert "The tool suggests comments on each code change." not in spans.values()


def test_every_cell_meets_every_setting_as_before():
    cells = {(p.kind, p.side, p.setting) for p in PART5}
    assert len(cells) == 48 and all(
        sum((p.kind, p.side, p.setting) == c for p in PART5) == 2 for c in cells
    )


def test_the_old_three_forms_are_unchanged_on_the_stored_pairs():
    for pair in STORED:
        old = {k: v for k, v in conflicts(pair).items() if k in FORMS}
        assert old == clashes(pair)


def test_the_detector_fires_on_the_stored_sound_copies():
    """Fails closed: a detector that found nothing would pass the tests above vacuously."""
    counts = {form: sum(form in conflicts(p) for p in STORED) for form in CONFLICTS}
    assert counts == {
        "attributed": 22,
        "start gap": 9,
        "change gap": 8,
        "imbalance": 25,
        "p misfit": 31,
        "tool makes outcome": 9,
    }
    assert sum(bool(conflicts(p)) for p in STORED) == 60

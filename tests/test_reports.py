"""Properties of the generated pairs that the measurement depends on."""

import re
from collections import Counter
from itertools import pairwise

import pytest

from skill_vs_harness.reports import (
    CELLS,
    DESIGN_KINDS,
    NOT_SIGNIFICANT_P,
    SETTING_NAMES,
    SETTINGS,
    SIGNIFICANT_P,
    make_pairs,
    pair_from_json,
    pair_to_json,
)

from checker import computed_figure, link_is_sound, row_numbers, stated_figure

PAIRS = make_pairs(240, seed=11, n_fillers=4, prefix="t")
WIDE = make_pairs(48, seed=12, n_fillers=12, prefix="w")


def differing(pair):
    return [s for s in pair.sound.spans if pair.sound.spans[s] != pair.flawed.spans[s]]


@pytest.mark.parametrize("pair", PAIRS + WIDE, ids=lambda p: p.pair_id)
def test_copies_differ_in_one_span_of_the_broken_link(pair):
    assert pair.sound.spans.keys() == pair.flawed.spans.keys()
    edited = getattr(pair.broken, pair.side)
    assert differing(pair) == [edited]


@pytest.mark.parametrize("pair", PAIRS + WIDE, ids=lambda p: p.pair_id)
def test_checker_finds_exactly_the_planted_link_broken(pair):
    for link in pair.links:
        sound = pair.sound.spans
        flawed = pair.flawed.spans
        assert link_is_sound(link.kind, sound[link.claim], sound[link.evidence])
        assert link_is_sound(link.kind, flawed[link.claim], flawed[link.evidence]) == (
            link != pair.broken
        )


def test_links_cover_six_kinds_and_share_no_spans():
    for pair in PAIRS + WIDE:
        spans = [s for link in pair.links for s in (link.claim, link.evidence)]
        assert len(spans) == len(set(spans)) == 12
        assert {link.kind for link in pair.links} == {kind for kind, _ in CELLS}
        assert all(link.claim.startswith("S") for link in pair.links)
        assert set(spans) <= pair.sound.spans.keys()
        unlinked = [s for s in pair.sound.spans if s not in spans]
        assert len(unlinked) == len(pair.sound.spans) - 12


def test_flawed_sentences_also_appear_in_sound_copies_apart_from_numbers():
    def masked(text):
        return re.sub(r"\d+(\.\d+)?", "#", text)

    for setting in SETTING_NAMES:
        mine = [p for p in PAIRS if p.setting == setting]
        sound = {masked(t) for p in mine for t in p.sound.spans.values()}
        for pair in mine:
            for text in pair.flawed.spans.values():
                assert masked(text) in sound, text


def test_numeric_edits_are_unmistakable():
    for pair in PAIRS:
        link = pair.broken
        claim, evidence = pair.flawed.spans[link.claim], pair.flawed.spans[link.evidence]
        if pair.kind in ("number", "arithmetic"):
            gap = abs(stated_figure(claim) - computed_figure(pair.kind, claim, evidence))
            assert gap >= (6.0 if pair.kind == "number" else 4.0)  # as PREDICTIONS.md registers
        if pair.kind == "significance":
            p = re.search(r"p = (\d*\.\d+)", evidence).group(1)
            assert p in SIGNIFICANT_P + NOT_SIGNIFICANT_P
    assert max(map(float, SIGNIFICANT_P)) * 5 <= 0.05 <= min(map(float, NOT_SIGNIFICANT_P)) / 4


def test_cells_are_balanced_and_meet_every_setting():
    pairs = make_pairs(96, seed=3, n_fillers=4, prefix="m")
    cells = Counter((p.kind, p.side) for p in pairs)
    assert set(cells.values()) == {8} and len(cells) == 12
    assert set(Counter((p.kind, p.side, p.setting) for p in pairs).values()) == {2}
    pilot = make_pairs(12, seed=4, n_fillers=4, prefix="p")
    assert len({(p.kind, p.side) for p in pilot}) == 12
    assert set(Counter(p.setting for p in pilot).values()) == {3}


def test_sound_copies_mix_both_sound_states():
    seen = Counter()
    for pair in PAIRS:
        for link in pair.links:
            if link.kind in DESIGN_KINDS:
                wording = SETTINGS[pair.setting][link.kind]
                ev = pair.sound.spans[link.evidence]
                seen[link.kind, "strong" if ev == wording["evidence"]["strong"] else "weak"] += 1
            if link.kind == "significance":
                seen["significance", "not" in pair.sound.spans[link.claim]] += 1
    assert all(seen[kind, s] >= 40 for kind in DESIGN_KINDS for s in ("strong", "weak"))
    assert seen["significance", True] >= 40 and seen["significance", False] >= 40


def test_generation_is_deterministic_and_round_trips():
    again = make_pairs(240, seed=11, n_fillers=4, prefix="t")
    assert [pair_to_json(p) for p in again] == [pair_to_json(p) for p in PAIRS]
    assert all(pair_from_json(pair_to_json(p)) == p for p in PAIRS[:24])


def test_difficulty_knob_adds_only_unlinked_sentences():
    for n in (4, 8, 12):
        pair = make_pairs(1, seed=5, n_fillers=n, prefix="k")[0]
        sentences = [s for s in pair.sound.spans if s.startswith("S")]
        assert len(sentences) == 10 + n


def test_the_difficulty_knob_only_inserts_unlinked_sentences():
    """More unlinked sentences go into the same pair, and no other sentence moves."""
    for fewer, more in pairwise([make_pairs(24, 7, n, "k") for n in (4, 8, 12)]):
        for few, many in zip(fewer, more, strict=True):
            for copy in ("sound", "flawed"):
                a, b = getattr(few, copy).spans, getattr(many, copy).spans
                linked_a = {a[x] for k in few.links for x in (k.claim, k.evidence)}
                linked_b = {b[x] for k in many.links for x in (k.claim, k.evidence)}
                assert linked_a == linked_b
                assert set(a.values()) - linked_a < set(b.values()) - linked_b
                assert [t for t in b.values() if t in set(a.values())] == list(a.values())


def test_every_figure_is_one_a_sound_copy_could_show():
    """Rows and claimed figures stay in the ranges sound copies use, so an edited figure looks
    ordinary on its own and shows only against the other span of its link."""
    for pair in PAIRS + WIDE:
        for copy in ("sound", "flawed"):
            spans = getattr(pair, copy).spans
            rows = {t: row_numbers(spans[t]) for t in ("T1", "T2")}
            for enrolled, completed, start, end in rows.values():
                assert 80 <= enrolled <= 160 and 3 <= enrolled - completed <= 12
                assert 40 <= start <= 60 and 2 <= round(end - start, 1) <= 20
            for link in pair.links:
                if link.kind in ("number", "arithmetic"):
                    claim = spans[link.claim]
                    figure, start = stated_figure(claim), rows[link.evidence][2]
                    if link.kind == "number":
                        assert 2 <= round(figure - start, 1) <= 20
                    else:
                        assert 85 <= figure <= 98.1 if "%" in claim else 2 <= figure <= 20

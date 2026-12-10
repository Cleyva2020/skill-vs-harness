"""The eight settings of settings2.json. Their pairs keep the properties test_reports.py checks on
the original four; each states the evidence of every design kind in words no other setting uses;
and the check of their design links runs end to end without a model."""

import json
import re
from itertools import combinations
from pathlib import Path

import pytest

from skill_vs_harness import reports
from skill_vs_harness.client import Log
from skill_vs_harness.harness import Harness
from skill_vs_harness.reports import CELLS, DESIGN_KINDS, SETTING_NAMES, SETTINGS, make_pair
from skill_vs_harness.settings_check import checked, table

from checker import computed_figure, link_is_sound, row_numbers, stated_figure

NEW = json.loads((Path(reports.__file__).parent / "settings2.json").read_text())
ORIGINAL = {name: SETTINGS[name] for name in SETTING_NAMES}
# Words that would make an unlinked sentence bear on assignment, sampling or the outcome measured,
# and figures that would restate one.
BEARING = re.compile(
    r"random|chose|choice|assign|allocat|lottery|recruit|sampl|select|measur|score|outcome|"
    r"test|rated|rating|questionnaire|survey|%|\d\.\d",
    re.I,
)


@pytest.fixture(scope="module")
def pairs():
    """For each new setting, a pair of every cell with 4 and with 12 unlinked sentences. The
    generator reads SETTINGS, which holds the new settings only while these tests run."""
    with pytest.MonkeyPatch.context() as patch:
        for name, wording in NEW.items():
            patch.setitem(SETTINGS, name, wording)
        yield [
            make_pair(f"n-{name}-{n}-{i}", f"31-{name}-{n}-{i}", name, kind, side, n)
            for name in NEW
            for n in (4, 12)
            for i, (kind, side) in enumerate(CELLS)
        ]


def shape(d: dict) -> dict:
    return {k: shape(v) if isinstance(v, dict) else type(v).__name__ for k, v in d.items()}


def trigrams(text: str) -> set:
    words = re.findall(r"\w+", text.lower())
    return set(zip(words, words[1:], words[2:], strict=False))


def test_the_eight_new_settings_have_the_form_of_the_original_four():
    assert len(NEW) == 8 and not set(NEW) & set(ORIGINAL)
    assert len({w["title"] for w in {**ORIGINAL, **NEW}.values()}) == 12
    for wording in NEW.values():
        assert shape(wording) == shape(ORIGINAL["clinic"])
        assert len(wording["groups"]) == len(wording["group_phrases"]) == 2
        assert len(wording["columns"]) == 4 and len(wording["fillers"]) == 12
        assert all("{group}" in wording[k] and "{x}" in wording[k] for k in ("number", "rate"))
        assert wording["significance"] == ORIGINAL["clinic"]["significance"]


def test_no_two_settings_share_three_words_of_a_design_kinds_evidence():
    every = {**ORIGINAL, **NEW}
    for kind in DESIGN_KINDS:
        for level in ("strong", "weak"):
            for a, b in combinations(every, 2):
                if a in NEW or b in NEW:
                    first, second = (every[s][kind]["evidence"][level] for s in (a, b))
                    assert not trigrams(first) & trigrams(second), (kind, level, a, b)
    sentences = [
        w[kind][role][level]
        for w in every.values()
        for kind in DESIGN_KINDS
        for role in ("claim", "evidence")
        for level in ("strong", "weak")
    ]
    assert len(sentences) == len(set(sentences))


def test_no_new_unlinked_sentence_bears_on_the_design_or_restates_a_figure():
    for name, wording in NEW.items():
        for filler in wording["fillers"]:
            assert not BEARING.search(filler), (name, filler)


def test_only_the_causal_evidence_of_a_setting_speaks_of_chance():
    """A scope sentence that said "at random" could meet a rule about assignment in place of the
    causal evidence; the four original settings have no such sentence."""
    chance = re.compile(
        r"\b(random\w*|chance\w*|lotter\w*|lots?|coins?|dice|die|shuffl\w*|hat|draw\w*)\b", re.I
    )

    def texts(node, path=()):
        if isinstance(node, str):
            yield path, node
        else:
            for key, value in node.items() if isinstance(node, dict) else enumerate(node):
                yield from texts(value, (*path, key))

    for name, wording in {**ORIGINAL, **NEW}.items():
        assert chance.search(wording["causal"]["evidence"]["strong"]), name
        for path, text in texts(wording):
            assert path[:2] == ("causal", "evidence") or not chance.search(text), (name, text)


def test_new_pairs_differ_in_one_span_and_the_checker_finds_only_the_planted_link(pairs):
    for pair in pairs:
        edited = getattr(pair.broken, pair.side)
        assert [s for s in pair.sound.spans if pair.sound.spans[s] != pair.flawed.spans[s]] == [
            edited
        ]
        for link in pair.links:
            for copy in ("sound", "flawed"):
                spans = getattr(pair, copy).spans
                sound = link_is_sound(link.kind, spans[link.claim], spans[link.evidence])
                assert sound == (copy == "sound" or link != pair.broken)


def test_new_pairs_keep_the_links_figures_and_edits_of_the_original_four(pairs):
    for pair in pairs:
        ends = [s for link in pair.links for s in (link.claim, link.evidence)]
        assert len(ends) == len(set(ends)) == 12
        for copy in ("sound", "flawed"):
            spans = getattr(pair, copy).spans
            for enrolled, completed, start, end in (row_numbers(spans[t]) for t in ("T1", "T2")):
                assert 80 <= enrolled <= 160 and 3 <= enrolled - completed <= 12
                assert 40 <= start <= 60 and 2 <= round(end - start, 1) <= 20
        if pair.kind in ("number", "arithmetic"):
            claim, row = (pair.flawed.spans[s] for s in (pair.broken.claim, pair.broken.evidence))
            assert abs(stated_figure(claim) - computed_figure(pair.kind, claim, row)) >= 4.0


def test_new_flawed_sentences_also_appear_in_sound_copies_apart_from_numbers(pairs):
    def masked(text):
        return re.sub(r"\d+(\.\d+)?", "#", text)

    for name in NEW:
        mine = [p for p in pairs if p.setting == name]
        sound = {masked(t) for p in mine for t in p.sound.spans.values()}
        assert all(masked(t) in sound for p in mine for t in p.flawed.spans.values()), name
        for kind in DESIGN_KINDS:
            shown = {p.sound.spans[link.evidence] for p in mine for link in p.links}
            assert set(NEW[name][kind]["evidence"].values()) <= shown, (name, kind)


def test_the_check_reads_every_link_and_lists_each_unexpected_verdict(tmp_path):
    def always_supported(body):
        return {"content": "<verdict>supported</verdict>", "usage": {}, "elapsed_s": 0.0}

    log = Log(tmp_path / "log.jsonl")
    rows = checked(Harness(log, always_supported))
    assert len(rows) == len(log.records) == 12 * 3 * 3
    assert {r.setting for r in rows} == set(ORIGINAL) | set(NEW)
    text = table(rows)
    assert "- 48 of 72 verdicts as expected on the new settings." in text
    assert "- 24 of 36 verdicts as expected on the original settings." in text
    weak = NEW["dog"]["causal"]["evidence"]["weak"]
    assert f"  - evidence: {weak}" in text and f"| dog | {weak} |" in text
    assert table(checked(Harness(Log(tmp_path / "log.jsonl")))) == text

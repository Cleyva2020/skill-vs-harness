"""Clashes between spans in a sound copy, found on small hand-made reports."""

import pytest

from skill_vs_harness.clashes import (
    clashes,
    conflicts,
    implied_spread,
    on_scored_link,
    start_and_end,
)
from skill_vs_harness.reports import SETTINGS, Link, Pair, Report

CLINIC = SETTINGS["clinic"]
LINKS = (
    Link("number", "S5", "T1"),
    Link("arithmetic", "S6", "T2"),
    Link("significance", "S7", "S4"),
    Link("causal", "S8", "S1"),
    Link("scope", "S9", "S2"),
    Link("surrogate", "S10", "S3"),
)


def row(group: str, start: float, end: float) -> str:
    return (
        f"Group: {group}; Enrolled: 120; Completed: 112; Mean score at start: {start:.1f}; "
        f"Mean score at 12 weeks: {end:.1f}"
    )


def pair(kind="number", p="0.003", random=True, strong=True, rows=((50.0, 60.0), (50.0, 55.0))):
    causal = CLINIC["causal"]
    spans = {
        "S1": causal["evidence"]["strong" if random else "weak"],
        "S2": CLINIC["scope"]["evidence"]["strong"],
        "S3": CLINIC["surrogate"]["evidence"]["strong"],
        "S4": CLINIC["significance"]["evidence"].format(p=p),
        "T1": row(CLINIC["groups"][0], *rows[0]),
        "T2": row(CLINIC["groups"][1], *rows[1]),
        "S5": "After 12 weeks, the mean score in the exercise programme group was 60.0.",
        "S6": "In the usual care group, the mean score rose by 5.0 points over the 12 weeks.",
        "S7": CLINIC["significance"]["yes" if float(p) < 0.05 else "no"],
        "S8": causal["claim"]["strong" if strong else "weak"],
        "S9": CLINIC["scope"]["claim"]["strong"],
        "S10": CLINIC["surrogate"]["claim"]["strong"],
    }
    report = Report("", spans)
    return Pair("h-001", "clinic", kind, "claim", LINKS, report, report)


def test_a_consistent_report_shows_no_clash():
    assert clashes(pair()) == {}


def test_the_strong_causal_claim_beside_a_p_value_at_the_threshold_or_above_clashes():
    found = clashes(pair(p="0.34", rows=((50.0, 60.0), (50.0, 58.0))))
    assert found == {"attributed": frozenset({"S8", "S4"})}
    assert clashes(pair(p="0.34", strong=False, rows=((50.0, 60.0), (50.0, 58.0)))) == {}


def test_a_start_gap_of_ten_points_clashes_only_when_the_groups_were_formed_at_random():
    rows = ((40.0, 50.0), (50.0, 55.0))
    assert clashes(pair(rows=rows)) == {"start gap": frozenset({"T1", "T2", "S1"})}
    assert clashes(pair(random=False, strong=False, rows=rows)) == {}
    assert clashes(pair(rows=((40.1, 50.0), (50.0, 55.0)))) == {}  # 9.9 points


def test_a_change_gap_of_ten_points_beside_a_p_value_at_the_threshold_or_above_clashes():
    rows = ((50.0, 62.0), (50.0, 52.0))
    found = clashes(pair(p="0.21", strong=False, rows=rows))
    assert found == {"change gap": frozenset({"T1", "T2", "S4"})}
    assert clashes(pair(p="0.004", rows=rows)) == {}  # significant, so the gap is no clash
    assert clashes(pair(p="0.21", strong=False, rows=((50.0, 61.9), (50.0, 52.0)))) == {}


def test_a_clash_touches_the_scored_link_only_when_they_share_a_span():
    start_gap = clashes(pair(rows=((40.0, 50.0), (50.0, 55.0))))
    for kind, touching in [("number", True), ("causal", True), ("significance", False)]:
        assert on_scored_link(pair(kind=kind), start_gap) is touching
    attributed = clashes(pair(p="0.34", rows=((50.0, 60.0), (50.0, 58.0))))
    for kind, touching in [("significance", True), ("causal", True), ("arithmetic", False)]:
        assert on_scored_link(pair(kind=kind), attributed) is touching
    assert not on_scored_link(pair(), {})


def test_a_table_header_that_holds_digits_is_not_read_as_a_figure():
    assert start_and_end(row("Usual care", 43.9, 57.4)) == (43.9, 57.4)


def test_randomised_groups_unequal_in_size_or_start_conflict():
    found = conflicts(pair(rows=((50.0, 60.0), (42.0, 47.0))))  # 8.0 points apart at the start
    assert found == {"imbalance": frozenset({"T1", "T2", "S1"})}
    assert conflicts(pair(rows=((50.0, 60.0), (42.1, 47.1)))) == {}  # 7.9 points
    self_selected = pair(random=False, strong=False, rows=((50.0, 60.0), (42.0, 47.0)))
    assert conflicts(self_selected) == {}
    uneven = pair()
    spans = dict(
        uneven.sound.spans, T2=uneven.sound.spans["T2"].replace("Enrolled: 120", "Enrolled: 80")
    )
    uneven = Pair("h-002", "clinic", "number", "claim", LINKS, Report("", spans), Report("", spans))
    # |120 - 80| / sqrt(200) = 2.83, beyond 2.6
    assert set(conflicts(uneven)) == {"imbalance"}


def test_a_p_value_the_tables_changes_cannot_give_conflicts():
    # changes 10 and 5 with 112 completed per group: p = 0.003 implies a spread of about 12.7
    assert conflicts(pair()) == {}
    found = conflicts(pair(rows=((50.0, 60.0), (50.0, 59.9))))  # 0.1 apart: a spread near 0.3
    assert found == {"p misfit": frozenset({"T1", "T2", "S4"})}
    assert implied_spread(0.003, [(120, 112, 50.0, 60.0), (120, 112, 50.0, 55.0)]) == (
        pytest.approx(5 / (2.9677 * (2 / 112) ** 0.5), rel=1e-3)
    )


def test_an_outcome_the_tool_itself_produces_conflicts():
    software = SETTINGS["software"]
    spans = {
        "S1": software["causal"]["evidence"]["strong"],
        "S2": software["scope"]["evidence"]["strong"],
        "S3": software["surrogate"]["evidence"]["weak"],
        "S4": software["significance"]["evidence"].format(p="0.003"),
        "S11": "The tool suggests comments on each code change.",
        "T1": row("Review tool", 50.0, 60.0),
        "T2": row("No tool", 50.0, 55.0),
        "S5": "x 60.0.",
        "S6": "x 5.0 points.",
        "S7": software["significance"]["yes"],
        "S8": software["causal"]["claim"]["strong"],
        "S9": software["scope"]["claim"]["strong"],
        "S10": software["surrogate"]["claim"]["weak"],
    }
    copy = Report("", spans)
    tool = Pair("h-003", "software", "surrogate", "claim", LINKS, copy, copy)
    assert conflicts(tool) == {"tool makes outcome": frozenset({"S11", "S3"})}
    spans["S3"] = software["surrogate"]["evidence"]["strong"]
    assert conflicts(tool) == {}

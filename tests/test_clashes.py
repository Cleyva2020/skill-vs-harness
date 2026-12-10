"""Clashes between spans in a sound copy, found on small hand-made reports."""

from skill_vs_harness.clashes import clashes, on_scored_link, start_and_end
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

"""The descriptions computed after the results (`after.py`), on hand-made pairs and outcomes."""

from collections import namedtuple
from types import SimpleNamespace

from skill_vs_harness.after import against_guide, direction, walk_by_map

Link = namedtuple("Link", "kind claim evidence")
SIG = Link("significance", "S2", "S1")


def outcome(catch, alarm):
    return SimpleNamespace(catch=catch, alarm=alarm, difference=catch - alarm)


def sound_pair(change_1, change_2, p):
    spans = {
        "S1": f"The threshold for significance was 0.05. The difference gave p = {p}.",
        "T1": f"Group: A; Enrolled: 100; Completed: 90; Start: 50.0; End: {50 + change_1}",
        "T2": f"Group: B; Enrolled: 100; Completed: 90; Start: 50.0; End: {50 + change_2}",
    }
    return SimpleNamespace(sound=SimpleNamespace(spans=spans), links=(SIG,))


def test_direction_counts_the_comparison_group_ahead_and_the_flags_on_each_side():
    pairs = [
        sound_pair(5.0, 9.0, 0.01),  # comparison ahead, p below: flagged
        sound_pair(5.0, 9.0, 0.2),  # comparison ahead, p above
        sound_pair(9.0, 5.0, 0.01),  # treated ahead: flagged
        sound_pair(9.0, 5.0, 0.3),
    ]
    d = direction(pairs, [1, 0, 1, 0])
    assert d == {"pairs": 4, "reverse": 2, "reverse_below": 1, "flagged_in": 1, "flagged_out": 1}


def test_against_guide_counts_catches_alarms_and_the_difference_per_pair():
    guided = [outcome(1, 1), outcome(1, 0), outcome(1, 1), outcome(0, 0)]
    walk = [outcome(0, 0), outcome(1, 0), outcome(1, 0), outcome(0, 0)]
    rows = against_guide({"guided": guided, "walk": walk})
    assert len(rows) == 3  # walk-map has not run
    assert rows[0].startswith("walk - guided | catches | 2 against 3 | -0.25")
    assert rows[1].startswith("walk - guided | false alarms | 0 against 2 | -0.50")
    assert rows[2].startswith("walk - guided | difference | - | 0.25")


class Maps:
    """Walk's maps: the links each copy's map holds, by pair."""

    def __init__(self, maps):
        self.maps = maps

    def records(self, arm, pair, copy):
        items = [{"claim": c, "evidence": e, "ok": True} for c, e in self.maps[pair.id][copy]]
        return [{"items": items}]


def test_walk_by_map_splits_catches_and_misses_by_whether_the_flawed_map_holds_the_link():
    broken = Link("number", "S3", "T1")
    pairs = [SimpleNamespace(id=i, links=(broken,), broken=broken) for i in range(4)]
    has, lacks = [("S3", "T1")], []
    harness = Maps({i: {"sound": has, "flawed": has if i < 2 else lacks} for i in range(4)})
    walk = [outcome(1, 0), outcome(0, 0), outcome(1, 0), outcome(0, 0)]
    w = walk_by_map(harness, pairs, walk)
    assert w == {"pairs": 4, "lacking": 2, "caught_lacking": 1, "misses": 2, "misses_lacking": 1}

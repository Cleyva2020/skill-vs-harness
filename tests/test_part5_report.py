"""Part 5's report decides S1 to S5 from the pairs, the logs and the labels alone, on simulated
reviewers whose answers are known, and reports a model that has not run as not decided."""

import json
from pathlib import Path

from skill_vs_harness import after
from skill_vs_harness.client import ClaudeSettings, Log, Settings
from skill_vs_harness.consistent import make_pairs
from skill_vs_harness.harness import COPIES, Harness
from skill_vs_harness.part5_report import (
    GROUPS,
    MODELS,
    STORED,
    analyse,
    main,
    stored_groups,
)
from skill_vs_harness.reports import make_pairs as stored_pairs
from skill_vs_harness.reports import pair_to_json

from simulated import Simulated, between

PAIRS = make_pairs(24, seed=5, n_fillers=4, prefix="t5-")
OLD = stored_pairs(24, seed=41, n_fillers=4, prefix="g")


class Some(Simulated):
    """Open and guided reviewers that report every link on the copies of the pairs in `loud` and
    only the broken link elsewhere."""

    def __init__(self, pairs, loud):
        super().__init__(pairs)
        self.loud = loud

    def reply(self, prompt):
        if "<claim>" not in prompt:
            pair, _ = self.reports[between("report", prompt)]
            self.finds = "all" if pair.pair_id in self.loud else "broken"
        return super().reply(prompt)


def write_pairs(folder, pairs):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pairs.jsonl").write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in pairs))


def write_log(folder, model, reviewer, pairs, arms):
    folder.mkdir(parents=True, exist_ok=True)
    settings = Settings() if model == "qwen3.5-4b" else ClaudeSettings(model)
    harness = Harness(Log(folder / "log.jsonl"), reviewer, settings)
    for pair in pairs:
        for arm in arms:
            for copy in COPIES:
                harness.records(arm, pair, copy)


def setup(tmp_path, models=MODELS, opus=None, stored=True):
    part5 = tmp_path / "part5"
    write_pairs(part5, PAIRS)
    for model in models:
        reviewer = opus if model == "claude-opus-5-5" and opus else Simulated(PAIRS)
        write_log(part5 / model, model, reviewer, PAIRS, MODELS[model])
    if stored:
        write_pairs(tmp_path / "main", OLD)
        for model, folder in STORED.items():
            write_log(
                tmp_path / folder, model, Simulated(OLD, finds="all"), OLD, ("open", "guided")
            )
    return part5


def labels(units, first, second):
    return {
        "readers": {"1": "reader one", "2": "reader two"},
        "labels": {
            "1": dict(zip(units, first, strict=True)),
            "2": dict(zip(units, second, strict=True)),
        },
    }


def test_exact_reviewers_refute_s2_and_confirm_s3_s4_s5(tmp_path):
    part5 = setup(tmp_path)
    summary = analyse(part5, tmp_path)
    assert summary["S2"]["mean"] == 0 and summary["S2"]["verdict"] == "Refuted"
    assert summary["S1"]["verdict"] == "Untestable"
    assert summary["S3"] == {"catches": 24, "alarms": 0, "verdict": "Confirmed"}
    assert summary["small_model"]["S4"]["verdict"] == "Confirmed"
    assert summary["small_model"]["S4"]["all"]["mean"] == 0
    assert summary["haiku"]["S5"]["verdict"] == "Confirmed"
    for arms in summary["models"].values():
        for a in arms.values():
            assert (a["catches"], a["alarms"], a["troubled"]) == (24, 0, 0)


def test_a_reviewer_that_flags_every_link_confirms_s2_and_refutes_s3(tmp_path):
    part5 = setup(tmp_path, opus=Simulated(PAIRS, finds="all"))
    summary = analyse(part5, tmp_path)
    assert summary["S2"]["mean"] == 1 and summary["S2"]["verdict"] == "Confirmed"
    assert summary["S3"]["alarms"] == 24 and summary["S3"]["verdict"] == "Refuted"
    assert summary["S1"] == {"units": 24, "verdict": "Not decided: no labels yet"}


def test_s2_is_decided_against_one_in_ten(tmp_path):
    for every, flagged, verdict in ((8, 3, "Inconclusive"), (2, 12, "Confirmed")):
        loud = {p.pair_id for p in PAIRS[::every]}  # 3 of 24 (0.125), then 12 of 24 (0.50)
        run = tmp_path / str(every)
        part5 = setup(run, models=("claude-opus-5-5",), opus=Some(PAIRS, loud), stored=False)
        s2 = analyse(part5, run)["S2"]
        assert s2["sum"] == flagged and s2["verdict"] == verdict
        assert (s2["ci"][0] < 0.10 < s2["ci"][1]) == (verdict == "Inconclusive")


def test_s1_follows_both_readers_and_reports_the_split_and_agreement(tmp_path):
    loud = [p.pair_id for p in PAIRS[:10]]
    part5 = setup(tmp_path, opus=Some(PAIRS, set(loud)))
    cases = [
        ("B" * 10, "C" * 9 + "A", "Confirmed"),  # 0.0 and 0.1 in A
        ("AA" + "B" * 8, "A" * 3 + "D" * 7, "Refuted"),  # 0.2 and 0.3
        ("A" + "B" * 9, "AA" + "E" * 8, "Inconclusive"),  # 0.1 and 0.2
    ]
    for first, second, expected in cases:
        (part5 / "s1-labels.json").write_text(json.dumps(labels(loud, first, second)))
        s1 = analyse(part5, tmp_path)["S1"]
        assert s1["units"] == 10 and s1["verdict"] == expected
    assert s1["readers"]["1"]["split"] == {"A": 1, "B": 9, "C": 0, "D": 0, "E": 0}
    assert s1["readers"]["2"]["share_a"] == 0.2
    assert s1["agreement"] == 0.1  # only the first unit, A for both


def test_labels_that_miss_a_unit_leave_s1_undecided(tmp_path):
    loud = [p.pair_id for p in PAIRS[:6]]
    part5 = setup(tmp_path, opus=Some(PAIRS, set(loud)))
    (part5 / "s1-labels.json").write_text(json.dumps(labels(loud[:5], "BBBBB", "BBBBB")))
    assert analyse(part5, tmp_path)["S1"]["verdict"].startswith("Not decided")


def test_models_not_run_are_not_decided_and_the_report_still_prints(tmp_path):
    part5 = setup(tmp_path, models=("claude-opus-5-5",), stored=False)
    log = part5 / "claude-opus-5-5" / "log.jsonl"
    lines = log.read_text().splitlines()
    log.write_text("\n".join(lines[:-1]) + "\n")  # one call missing
    main(["--dir", str(part5), "--results", str(tmp_path)])
    summary = json.loads((part5 / "summary.json").read_text())
    assert all(v is None for v in summary["models"].values())
    for name in ("S1", "S2", "S3"):
        assert summary[name]["verdict"].startswith("Not decided")
    assert summary["small_model"] == {} and summary["haiku"] == {}
    text = (part5 / "report.md").read_text()
    assert "S4: not decided" in text and "S5: not decided" in text


def test_the_report_prints_every_part(tmp_path):
    part5 = setup(tmp_path, opus=Simulated(PAIRS, finds="all"))
    main(["--dir", str(part5), "--results", str(tmp_path)])
    text = (part5 / "report.md").read_text()
    for words in (
        "S1.",
        "S2.",
        "S3.",
        "| S4 |",
        "| S5 |",
        "| P2 |",
        "| L4 |",
        "| L1 |",
        after.TITLE,
    ):
        assert words in text
    summary = json.loads((part5 / "summary.json").read_text())
    stored = summary["S2_beside"]["stored"]
    assert set(stored["runs"]) == set(STORED)
    assert sum(stored["n"].values()) == len(OLD)
    for arms in stored["runs"].values():  # every sound copy flagged at the planted link
        assert arms["open"] == stored["n"]
    assert set(summary["S2_beside"]["part5_open_rates"]) == set(MODELS) - {"claude-opus-5-5"}


def test_l4_prints_a_dash_where_it_has_no_reading_without_troubled_pairs(tmp_path):
    part5 = setup(tmp_path)
    main(["--dir", str(part5), "--results", str(tmp_path)])
    rows = (part5 / "report.md").read_text().splitlines()
    l4 = next(r for r in rows if r.startswith("| L4 |"))
    assert l4.endswith("| - |") and "no pairs left" not in l4 and "dropped" not in l4
    l1 = next(r for r in rows if r.startswith("| L1 |"))
    assert "(0 pairs dropped)" in l1


def test_groups_sort_the_stored_copies_as_the_table_under_why():
    results = Path(__file__).parent.parent / "results"
    table = stored_groups(results)
    assert [table["n"][g] for g in GROUPS] == [36, 29, 15, 16]
    opus, fable = (table["runs"][m]["open"] for m in ("claude-opus-5-5", "claude-fable-5-2"))
    assert [opus[g] for g in GROUPS] == [11, 16, 4, 16]
    assert [fable[g] for g in GROUPS] == [9, 15, 3, 13]

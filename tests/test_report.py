"""The write-up's numbers come from the pairs file and the log alone, the same every time."""

import json

from skill_vs_harness.client import Log
from skill_vs_harness.harness import ARMS, COPIES, Harness
from skill_vs_harness.report import analyse, main, pvalue, tables, verdict
from skill_vs_harness.reports import make_pairs, pair_to_json

from simulated import Simulated

PAIRS = make_pairs(24, seed=41, n_fillers=4, prefix="g")


def write_run(tmp_path, model, arms=ARMS, name="run"):
    run = tmp_path / name
    run.mkdir()
    (run / "pairs.jsonl").write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in PAIRS))
    harness = Harness(Log(run / "log.jsonl"), model)
    for pair in PAIRS:
        for arm in arms:
            for copy in COPIES:
                harness.records(arm, pair, copy)
    main([str(run), "--figures", str(tmp_path / "fig")])
    return json.loads((run / "summary.json").read_text())


def test_exact_reviewers_give_a_difference_of_one_and_null_contrasts(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS))
    assert summary["complete"] == len(PAIRS)
    for arm in ARMS:
        assert summary["arms"][arm]["difference"]["mean"] == 1
        assert summary["arms"][arm]["unparsed"] == 0
    for c in summary["contrasts"].values():
        assert c["mean"] == 0 and c["p"] == 1
    assert summary["map_coverage"] == {"share": 1.0, "extra_per_report": 0.0}
    assert summary["arms"]["walk-map"]["calls"] == 6 and summary["arms"]["walk"]["calls"] == 7
    report = (tmp_path / "run" / "report.md").read_text()
    assert "| walk-map | 24/24 | 0/24 | 1.00 [1.00, 1.00] |" in report
    assert (tmp_path / "fig" / "run.png").stat().st_size > 10_000


def test_a_run_of_one_reviewer_is_reported_alone(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS), arms=["open"])
    assert list(summary["arms"]) == ["open"] and summary["contrasts"] == {}
    assert summary["complete"] == len(PAIRS) and summary["arms"]["open"]["catches"] == len(PAIRS)
    assert (
        "Map coverage: the walk reviewer has no complete pairs."
        in (tmp_path / "run" / "report.md").read_text()
    )


def test_a_partial_map_shows_as_coverage_and_lost_catches(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS, maps=3))
    assert summary["map_coverage"]["share"] == 0.5
    walk = summary["arms"]["walk"]
    assert walk["catches"] == 12 and walk["by_kind"]["causal"]["catches"] == 0
    contrast = summary["contrasts"]["walk-map - walk"]
    assert contrast["mean"] == 0.5 and contrast["p"] < 0.001


def test_the_registered_rules():
    def c(total, p=0.5, low=0.0):
        return {"n": 96, "sum": total, "p": p, "ci": (low, 1.0)}

    assert verdict("P1", c(9)) == verdict("P1", c(-9)) == "Confirmed"  # 9/96 is within 0.10
    assert verdict("P1", c(10)) == "Inconclusive"  # 10/96 is not
    assert verdict("P1", c(3, p=0.04)) == "Refuted"
    for name in ("P2", "P3"):
        assert verdict(name, c(5, p=0.01)) == "Confirmed"
        assert verdict(name, c(5, p=0.2)) == "Inconclusive"
        assert verdict(name, c(0, p=1.0)) == verdict(name, c(-5, p=0.01)) == "Refuted"
    assert verdict("P4", c(5, low=0.01)) == "Confirmed"
    assert verdict("P4", c(5, p=0.01, low=-0.01)) == "Inconclusive"
    assert verdict("P4", c(0, low=-0.1)) == "Refuted"


def test_the_predictions_are_decided_on_the_main_run_only(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS, maps=3), name="main")
    verdicts = {name: v["verdict"] for name, v in summary["verdicts"].items()}
    assert verdicts == {"P1": "Confirmed", "P2": "Refuted", "P3": "Confirmed", "P4": "Refuted"}
    assert summary["verdicts"]["P3"]["mean"] == summary["contrasts"]["walk-map - walk"]["mean"]
    report = (tmp_path / "main" / "report.md").read_text()
    assert "| P3. Finding the links is where the loss is | walk-map - walk, difference |" in report
    false_flags = write_run(tmp_path, Simulated(PAIRS, judges="all"), name="other")
    assert "verdicts" not in false_flags
    assert "Registered predictions" not in (tmp_path / "other" / "report.md").read_text()


def test_pointed_questions_that_flag_everything_confirm_p4(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS, judges="all"), name="main")
    p4 = summary["verdicts"]["P4"]
    assert p4["mean"] == 6 and p4["ci"] == [6, 6] and p4["verdict"] == "Confirmed"
    assert summary["verdicts"]["P2"]["verdict"] == "Refuted"  # walk now alarms at every link


def test_reproduction_is_byte_identical(tmp_path):
    write_run(tmp_path, Simulated(PAIRS, finds="all"), name="main")
    outputs = [tmp_path / "main" / "summary.json", tmp_path / "main" / "report.md"]
    outputs.append(tmp_path / "fig" / "main.png")
    first = [f.read_bytes() for f in outputs]
    main([str(tmp_path / "main"), "--figures", str(tmp_path / "fig")])
    assert [f.read_bytes() for f in outputs] == first


def test_a_change_of_unloading_rule_is_described_on_both_sides(tmp_path):
    write_run(tmp_path, Simulated(PAIRS, maps=3), name="main")
    log = Log(tmp_path / "main" / "log.jsonl")
    summary = analyse(PAIRS, log, registered=True, rule_change=PAIRS[10].pair_id)
    split = summary["unloading_rule"]
    assert split["walk-map"] == {
        "before": {"n": 10, "difference": 1.0},
        "after": {"n": 14, "difference": 1.0},
    }
    assert "## Stops and the change of unloading rule" in tables(summary)
    assert "unloading_rule" not in analyse(PAIRS, log, registered=True, rule_change="absent")


def test_a_p_value_too_small_for_four_decimals_is_not_printed_as_zero():
    assert (pvalue(5.8e-06), pvalue(0.0324), pvalue(0.0001)) == ("< 0.0001", "0.0324", "0.0001")

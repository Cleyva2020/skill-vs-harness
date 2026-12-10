"""The harness end to end on simulated reviewers, and its parsing and code checks on their own."""

import json

import pytest

from skill_vs_harness.client import Log
from skill_vs_harness.harness import (
    ARMS,
    Harness,
    outcomes,
    parse,
    parse_findings,
    parse_links,
    parse_verdict,
)
from skill_vs_harness.reports import make_pairs
from skill_vs_harness.scoring import summarize

from simulated import Simulated

PAIRS = make_pairs(24, seed=31, n_fillers=4, prefix="h")
SPANS = ["S1", "S2", "S3", "T1", "T2"]


def run(tmp_path, model, arms=ARMS, name="log.jsonl"):
    harness = Harness(Log(tmp_path / name), model)
    return {arm: outcomes(harness, arm, PAIRS) for arm in arms}, harness


def test_findings_keep_only_known_spans():
    reply = '<finding spans="S1, t2">a</finding>\n<FINDING spans="S9">b</FINDING>'
    items = parse_findings(reply, SPANS)
    assert [(i["spans"], i["ok"], i["reason"]) for i in items] == [
        (["S1", "T2"], True, None),
        ([], False, "unknown-span"),
    ]
    assert parse("open", "<none/>", {"spans": SPANS})["status"] == "parsed"
    assert parse("open", "The report is fine.", {"spans": SPANS})["status"] == "unparsed"
    assert parse("guided", reply, {"spans": SPANS})["status"] == "parsed"


def test_links_must_exist_differ_and_not_repeat():
    reply = (
        '<link claim="S1" evidence="T1"/><link claim="S2" evidence="S2"/>'
        '<link claim="S1" evidence="T1"/><link claim="S3" evidence="S7"/>'
    )
    reasons = [i["reason"] for i in parse_links(reply, SPANS)]
    assert reasons == [None, "same-span", "repeated", "unknown-span"]


@pytest.mark.parametrize(
    ("reply", "flag", "reason"),
    [
        ("<verdict>supported</verdict>", False, None),
        (
            "<verdict>Not supported</verdict><claim_quote>was 71.4.</claim_quote>"
            "<evidence_quote>12 weeks: 66.0</evidence_quote>",
            True,
            None,
        ),
        ("<verdict>not supported</verdict><claim_quote>was 71.4</claim_quote>", False, "no-quote"),
        (
            "<verdict>not supported</verdict><claim_quote>was 72</claim_quote>"
            "<evidence_quote>66.0</evidence_quote>",
            False,
            "quote-not-found",
        ),
    ],
)
def test_a_not_supported_verdict_needs_both_quotes_found(reply, flag, reason):
    claim = "After 12 weeks, the mean score in the usual care group was 71.4."
    evidence = "Group: Usual care; Enrolled: 98; Completed: 90; Mean score at 12 weeks: 66.0"
    (item,) = parse_verdict(reply, claim, evidence)
    assert (item["verdict"] == "not supported" and item["ok"], item["reason"]) == (flag, reason)
    assert parse_verdict("I think it is fine", claim, evidence) == []


def test_exact_reviewers_catch_every_flaw_and_raise_no_alarm(tmp_path):
    results, _ = run(tmp_path, Simulated(PAIRS))
    for arm in ARMS:
        s = summarize(results[arm])
        assert (s["catch"]["mean"], s["alarm"]["mean"], s["clean"]["mean"]) == (1, 0, 1), arm


def test_flagging_everything_scores_zero(tmp_path):
    results, _ = run(tmp_path, Simulated(PAIRS, finds="all", judges="all"))
    for arm in ARMS:
        s = summarize(results[arm])
        assert (s["catch"]["mean"], s["alarm"]["mean"], s["difference"]["mean"]) == (1, 1, 0)
        assert s["false_flags"]["mean"] == 6


def test_links_missing_from_the_map_cannot_be_caught(tmp_path):
    results, _ = run(tmp_path, Simulated(PAIRS, maps=3), arms=["walk", "walk-map"])
    walk, given = summarize(results["walk"]), summarize(results["walk-map"])
    assert walk["catch"]["mean"] == 0.5 and given["catch"]["mean"] == 1
    caught = {o.kind for o in results["walk"] if o.catch}
    assert caught == {"number", "arithmetic", "significance"}


def test_quotes_not_in_the_spans_are_dropped(tmp_path):
    results, harness = run(tmp_path, Simulated(PAIRS, judges="paraphrase"), arms=["walk-map"])
    assert summarize(results["walk-map"])["catch"]["mean"] == 0
    reasons = {r["items"][0]["reason"] for r in harness.log.records.values()}
    assert reasons == {"quote-not-found"}


def test_shared_links_are_judged_once_and_reruns_send_nothing(tmp_path):
    model = Simulated(PAIRS)
    run(tmp_path, model)
    judges = [r for r in Log(tmp_path / "log.jsonl").records.values() if r["op"] == "judge"]
    # six links per copy, five of them unchanged between copies, and the model's map is exact
    assert len(judges) == 7 * len(PAIRS)
    calls = model.calls
    again, _ = run(tmp_path, model)
    assert model.calls == calls
    assert again == run(tmp_path, Simulated(PAIRS), name="fresh.jsonl")[0]


def test_without_a_model_nothing_is_sent_or_written(tmp_path):
    results, harness = run(tmp_path, None)
    assert not (tmp_path / "log.jsonl").exists()
    assert all(o is None for arm in ARMS for o in results[arm])
    # per pair: open, guided and map on both copies, and 7 distinct judge calls on the true map
    assert len(harness.missing) == len(PAIRS) * (6 + 7)


def test_the_log_is_append_only_and_records_the_checks(tmp_path):
    _, harness = run(tmp_path, Simulated(PAIRS), arms=["walk"])
    record = next(iter(harness.log.records.values()))
    with pytest.raises(AssertionError):
        harness.log.add(record)
    lines = (tmp_path / "log.jsonl").read_text().splitlines()
    assert len(lines) == len(harness.log.records)
    for line in lines:
        r = json.loads(line)
        assert {"op", "pair", "shown", "request", "reply", "items", "status", "checks"} <= r.keys()
        assert r["request"]["seed"] >= 0 and "messages" not in r["request"]

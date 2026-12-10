"""refine.py on simulated reviewers, with no model call: with no rules the reviewer is the open
reviewer, byte for byte; the log shown to the model says where and whether, never why; the three
gates decide as registered; and the two arms share every reply until their rules differ."""

import re
from collections import Counter
from pathlib import Path

import pytest

from skill_vs_harness import prompts, refine
from skill_vs_harness.client import Log, seed_for
from skill_vs_harness.harness import COPIES, Harness
from skill_vs_harness.reports import KINDS, SETTINGS
from skill_vs_harness.scoring import Outcome

from simulated import Simulated, between


@pytest.fixture(scope="module")
def groups():
    """A small set of pairs from the registered split, by role and kind. The generator and the
    checker read the new settings from their table, which holds them only while these tests run."""
    with pytest.MonkeyPatch.context() as patch:
        for name, wording in refine.NEW.items():
            patch.setitem(SETTINGS, name, wording)
        found: dict = {}
        for pair in refine.make(31, {"training": 2, "validation": 2, "test": 1}):
            found.setdefault((pair.pair_id.split("-")[0], pair.kind), []).append(pair)
        yield found


def test_the_split_and_the_sizes_are_the_registered_ones():
    assert refine.split() == {
        "training": ["bus", "ageing"],
        "validation": ["clinic", "school", "farm", "software"],
        "test": ["market", "household", "office", "cafe", "warehouse", "dog"],
    }
    with pytest.MonkeyPatch.context() as patch:
        for name, wording in refine.NEW.items():
            patch.setitem(SETTINGS, name, wording)
        pairs = refine.make(refine.PAIRS_SEED, refine.PER)
    assert len(pairs) == len({p.pair_id for p in pairs}) == 552  # Amendment 1: 48 validation
    roles = Counter((p.pair_id.split("-")[0], p.kind) for p in pairs)
    assert roles == {
        (r, k): n for k in KINDS for r, n in (("training", 8), ("validation", 48), ("test", 36))
    }
    cells = Counter((p.setting, p.kind, p.side) for p in pairs)
    assert all(cells[s, k, "claim"] == cells[s, k, "evidence"] for s, k, _ in cells)
    stage = 2 * 8 + 2 + 2 * 2 * 48  # training reviews, proposals, validation without and with
    assert refine.MOST == 2 * len(KINDS) * stage + 4 * 2 * 6 * 36 == 4248


def test_with_no_rules_the_reviewer_is_the_open_reviewer_byte_for_byte(groups, tmp_path):
    pairs = [p for kind in KINDS for p in groups["test", kind]]
    for pair in pairs:
        for copy in COPIES:
            text = getattr(pair, copy).text
            assert refine.reviewer_prompt([], text) == prompts.open_prompt(text)
            assert refine.reviewer_prompt(["Be brief.", "Cite rows."], text) == (
                "Follow these rules to review the report below.\n\n<rules>\n1. Be brief.\n"
                "2. Cite rows.\n</rules>\n\n" + prompts.open_prompt(text)
            )
    log = Log(tmp_path / "log.jsonl")
    harness = Harness(log, Simulated(pairs, finds="all"))
    for pair in pairs:
        for copy in COPIES:
            harness.records("open", pair, copy)
    # With no completion every call must be found in the open reviewer's log: the same requests.
    assert len(refine.reviewed(Harness(log), [], pairs)) == len(pairs)


def test_the_log_shown_to_the_model_says_where_and_whether_never_why(groups, tmp_path):
    pairs = groups["training", "scope"] + groups["training", "number"]
    simulated = Simulated(pairs, finds="broken")

    def with_reasons(body):  # every finding gives a reason, which the log must not carry
        reply = simulated(body)
        return reply | {"content": reply["content"].replace("</finding>", " because WHY</finding>")}

    harness = Harness(Log(tmp_path / "log.jsonl"), with_reasons)
    results = refine.reviewed(harness, [], pairs)
    assert any("because WHY" in r["reply"] for r in harness.log.records.values())
    log = refine.log_text(pairs, results)
    assert "WHY" not in log and "because" not in log
    entry = re.compile(
        r"Claim: (.+)\nEvidence: (.+)\nYou flagged it: (yes|no)\n"
        r"Result: (caught|missed|false alarm|rightly silent)"
    )
    entries = log.split("\n\n")
    assert len(entries) == 2 * len(pairs) and all(entry.fullmatch(e) for e in entries)
    for i, pair in enumerate(pairs):
        expected = zip(
            COPIES, entries[2 * i : 2 * i + 2], ("rightly silent", "caught"), strict=True
        )
        for copy, text, result in expected:
            spans = getattr(pair, copy).spans
            claim, evidence, flagged, shown = entry.fullmatch(text).groups()
            assert (claim, evidence) == (spans[pair.broken.claim], spans[pair.broken.evidence])
            assert (flagged, shown) == ("yes" if copy == "flawed" else "no", result)
    prompt = refine.PROPOSE.format(rules="None yet.", log=log)
    assert "WHY" not in prompt and prompt.endswith("inside <rule></rule> tags.")


def outcomes_of(*rows: tuple[int, int]) -> list[Outcome]:
    return [Outcome(f"p{i}", "scope", "claim", c, a, a) for i, (c, a) in enumerate(rows)]


def test_the_three_gates_decide_on_hand_made_counts():
    # Restraint: five false alarms go and every catch stays.
    decided = refine.gates(outcomes_of(*[(1, 1)] * 5, *[(1, 0)] * 19), outcomes_of(*[(1, 0)] * 24))
    assert decided["D"] == {"improve": 5, "worsen": 0, "p": 1 / 32, "accept": True}
    assert decided["false alarm"]["accept"] and not decided["catch"]["accept"]
    # Silence: ten false alarms and ten catches go. Only the false-alarm gate accepts.
    before = outcomes_of(*[(0, 1)] * 10, *[(1, 0)] * 10, *[(0, 0)] * 4)
    decided = refine.gates(before, outcomes_of(*[(0, 0)] * 24))
    assert [decided["D"][key] for key in ("improve", "worsen", "accept")] == [10, 10, False]
    assert decided["false alarm"] == {"improve": 10, "worsen": 0, "p": 1 / 1024, "accept": True}
    assert decided["catch"] == {"improve": 0, "worsen": 10, "p": 1.0, "accept": False}
    # More catches: only the D gate and the catch gate accept.
    decided = refine.gates(outcomes_of(*[(0, 0)] * 24), outcomes_of(*[(1, 0)] * 6, *[(0, 0)] * 18))
    assert [decided[g]["accept"] for g in ("D", "false alarm", "catch")] == [True, False, True]
    # Four gained and none lost is not enough (p = 1/16); nine gained and two lost is (67/2048).
    decided = refine.gates(outcomes_of(*[(0, 0)] * 4), outcomes_of(*[(1, 0)] * 4))
    assert decided["D"] == {"improve": 4, "worsen": 0, "p": 1 / 16, "accept": False}
    before = outcomes_of(*[(0, 0)] * 9, *[(1, 0)] * 2)
    decided = refine.gates(before, outcomes_of(*[(1, 0)] * 9, *[(0, 0)] * 2))
    assert decided["D"] == {"improve": 9, "worsen": 2, "p": 67 / 2048, "accept": True}


def replying(*replies: str):
    """A completion that gives these replies in turn."""
    left = iter(replies)
    return lambda body: {"content": next(left)}


def test_a_proposal_takes_the_first_rule_of_at_most_40_words_with_one_retry(tmp_path):
    assert refine.rule_of("So: <rule> Flag  only\nthis. </rule> <rule>Not this.</rule>") == (
        "Flag only this."
    )
    assert refine.rule_of("<rule>" + "word " * 41 + "</rule>") is None
    assert refine.rule_of("no tags") is None and refine.rule_of("<rule> </rule>") is None
    for replies, rule in ((["I suggest care.", "<rule>Check the row.</rule>"], "Check the row."),
                          (["No rule.", "Still none."], None)):  # fmt: skip
        harness = Harness(Log(tmp_path / f"{rule}.jsonl"), replying(*replies))
        assert refine.proposal(harness, "stage-number", [], "a log") == rule
        assert [r["attempt"] for r in harness.log.records.values()] == [1, 2]


class Follower(Simulated):
    """Flags every link, or nothing under a rule that says "Stay silent."; proposes that rule
    from an arithmetic log and a harmless one from every other. Calls on `frozen` kinds fail."""

    frozen: frozenset = frozenset()

    def reply(self, prompt: str) -> str:
        if "<log>" in prompt:
            kind = self.kinds[re.search(r"Claim: (.*)\nEvidence: (.*)\n", prompt).groups()]
            rule = "Stay silent." if kind == "arithmetic" else "Read every sentence twice."
        else:
            kind = self.reports[between("report", prompt)][0].kind
        assert kind not in self.frozen, f"a call on {kind} was made twice"
        if "<log>" in prompt:
            return f"<rule>{rule}</rule>"
        return "<none/>" if "Stay silent." in prompt else super().reply(prompt)


def test_the_arms_share_every_reply_until_their_rules_differ(groups, tmp_path):
    pairs = [p for ps in groups.values() for p in ps]
    follower = Follower(pairs, finds="all")
    harness = Harness(Log(tmp_path / "log.jsonl"), follower)
    by_gate = refine.arm(harness, "D", groups)
    follower.frozen, before = {"number", "arithmetic"}, follower.calls
    by_alarms = refine.arm(harness, "false alarm", groups)  # stages 1 and 2 come from the log
    assert by_gate[0] == by_alarms[0] and follower.calls > before
    # At stage 2 the same candidate meets the same three decisions; only the arms' rules part.
    assert by_gate[1] | {"rules": None} == by_alarms[1] | {"rules": None}
    assert by_gate[1]["gates"]["D"]["accept"] is False
    assert by_alarms[1]["gates"]["false alarm"]["accept"] is True
    assert by_gate[-1]["rules"] == [] and by_alarms[-1]["rules"] == ["Stay silent."]
    assert len(harness.log.records) == follower.calls  # no request was ever sent twice


def test_the_pilot_proposes_ten_rules_then_reviews_its_pairs_again_with_second_seeds(
    groups, tmp_path
):
    pairs = refine.make(refine.PILOT_SEED, {"training": 8}, ("number", "scope"), "pilot-")
    assert Counter(p.kind for p in pairs) == {"number": 16, "scope": 16}
    quiet, loud = Simulated(pairs, finds="broken"), Simulated(pairs, finds="all")
    second = {
        seed_for(p.pair_id, "open", prompts.open_prompt(getattr(p, copy).text), "again")
        for p in pairs
        for copy in COPIES
    }

    def model(body):  # proposes a rule; under its second seed the reviewer flags every link
        if "<log>" in body["messages"][0]["content"]:
            return {"content": "<rule>Check the row.</rule>"}
        return (loud if body["seed"] in second else quiet)(body)

    harness = Harness(Log(tmp_path / "log.jsonl"), model)
    result = refine.pilot(harness, pairs)
    assert list(result["proposals"].values()) == ["Check the row."] * 10
    records = list(harness.log.records.values())
    assert len(records) == 64 + 10 + 64 and sum(bool(r.get("again")) for r in records) == 64
    noise = result["again"]  # the second review adds a false alarm to every pair, catches stay
    assert noise["all"]["false alarm"] == {"improve": 0, "worsen": 32, "p": 1.0, "accept": False}
    assert noise["all"]["catch"]["improve"] == noise["all"]["catch"]["worsen"] == 0
    assert noise["number"]["D"]["worsen"] == noise["scope"]["D"]["worsen"] == 16


def test_the_registered_prompt_texts_are_the_code_s():
    part4 = (Path(__file__).parents[1] / "PREDICTIONS.md").read_text().split("## Part 4")[-1]
    assert f"```\n{refine.PROPOSE}\n```" in part4
    assert f"```\n{refine.INSTRUCTION}\n\n<rules>\n1. " in part4

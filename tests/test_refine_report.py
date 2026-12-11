"""refine_report.py on runs that refine.py makes with simulated reviewers, with no model call: the
four verdicts decided as registered, the gates' disagreements, the stages replayed from the log
against run.json, a measurement whose calls are not all in the log, and the section added after the
run (replies cut off at the reply limit, a candidate that repeats a rule, false flags). Then each
verdict that those runs do not reach, decided on hand-made outcomes."""

import hashlib
import json
import re
from collections import namedtuple

import pytest

from skill_vs_harness import refine, refine_report
from skill_vs_harness.reports import KINDS, SETTINGS, pair_to_json
from skill_vs_harness.scoring import sign_flip_p

from simulated import Simulated, between

UNTESTABLE = {"R2": "Untestable: no rule accepted", "R3": "Untestable: no rule accepted"}
# SHA-256 of the two simulated runs' reports as the report was first committed, before its sections
# were split into functions; the one change since then lists a rule both arms accept once. The
# section added after the run follows those, and the hashes leave it out.
FIRST = {
    "precise": "f38b76fcd8fc77e53142c6b44234adbe662c3f18fee9258ed8f72ae3873a165b",
    "silent": "15e900f9a1a0e2e24f025b819ec072687ef8563bf26caf28eb4fe7d738b4d2b5",
}
ADDED = "\n## Added after the run, not registered\n"


def sha(text: str) -> str:
    return hashlib.sha256(text.split(ADDED)[0].encode()).hexdigest()


class Teacher(Simulated):
    """Flags every link; with `lesson` among its rules, on the `taught` kinds, it flags the broken
    link only ("precise") or nothing ("silent"). It proposes the lesson from a log of a `trigger`
    kind (one kind, or a tuple of kinds) and a harmless rule from every other."""

    def __init__(self, pairs, lesson, trigger, taught, how):
        super().__init__(pairs, finds="all")
        self.lesson, self.taught, self.how = lesson, taught, how
        self.trigger = (trigger,) if isinstance(trigger, str) else trigger

    def reply(self, prompt: str) -> str:
        if "<log>" in prompt:
            kind = self.kinds[re.search(r"Claim: (.*)\nEvidence: (.*)\n", prompt).groups()]
            return f"<rule>{self.lesson if kind in self.trigger else 'Read twice.'}</rule>"
        pair, copy = self.reports[between("report", prompt)]
        if self.lesson in prompt and pair.kind in self.taught:
            if self.how == "silent" or copy == "sound":
                return "<none/>"
            return f'<finding spans="{pair.broken.claim}, {pair.broken.evidence}">x</finding>'
        return super().reply(prompt)


class Clipped(Teacher):
    """The teacher, with some test replies cut off at the reply limit: under the lesson each number
    pair's sound copy, before any finding is whole; under no rules each causal pair's flawed copy,
    after its findings are whole. The guide's replies are never cut off."""

    def __call__(self, body: dict) -> dict:
        done = super().__call__(body)
        prompt = body["messages"][0]["content"]
        if "<report>" not in prompt or "<guide>" in prompt:
            return done
        pair, copy = self.reports[between("report", prompt)]
        if not pair.pair_id.startswith("test-"):
            return done
        if self.lesson in prompt and (pair.kind, copy) == ("number", "sound"):
            return done | {"content": '<finding spans="', "finish_reason": "length"}
        if self.lesson not in prompt and (pair.kind, copy) == ("causal", "flawed"):
            return done | {"finish_reason": "length"}
        return done


@pytest.fixture(scope="module")
def made():
    """Pairs of the registered split, one or two per setting and kind. The generator reads the new
    settings from its table, which holds them only while these tests run."""
    with pytest.MonkeyPatch.context() as patch:
        for name, wording in refine.NEW.items():
            patch.setitem(SETTINGS, name, wording)
        yield refine.make(31, {"training": 2, "validation": 2, "test": 1})


def run(made, folder, monkeypatch, reviewer=Teacher, **lesson) -> tuple[str, dict]:
    """refine.py's run command with the simulated reviewer, then the report of its folder."""
    (folder / "pairs.jsonl").write_text("".join(json.dumps(pair_to_json(p)) + "\n" for p in made))
    teacher = reviewer(made, **lesson)
    monkeypatch.setattr(refine, "http_completion", lambda base_url: teacher)
    refine.main(["run", "--dir", str(folder), "--send"])
    rates = {f: {"mean": 0.5} for f in ("catch", "alarm", "difference", "false_flags")}
    (folder / "main.json").write_text(json.dumps({"arms": {"open": rates}}))
    return refine_report.report(folder, folder / "main.json")


def verdicts(summary: dict) -> dict:
    return {name: v["verdict"] for name, v in summary["verdicts"].items()}


def test_a_rule_that_teaches_restraint_on_scope_and_surrogate_confirms_r1_to_r3(
    made, tmp_path, monkeypatch
):
    lesson = {"lesson": "Mind the scope.", "trigger": "scope", "taught": ("scope", "surrogate")}
    text, summary = run(made, tmp_path, monkeypatch, **lesson, how="precise")
    assert verdicts(summary) == {
        "R1": "Confirmed",
        "R2": "Confirmed",
        "R3": "Confirmed",
        "R4": "Untestable: no rule accepted, or the D gate arm's rules",
    }
    assert summary["run_json_agrees"] is True and "Not complete: none." in text
    d = summary["verdicts"]["R1"]["readings"]["D"]  # 12 of the 36 test pairs gain 1
    assert d["mean"] == pytest.approx(12 / 36) and d["units"]["n"] == 36 and d["ci"][0] > 0
    alarms = summary["verdicts"]["R2"]["readings"]["false alarm"]
    assert alarms["mean"] == pytest.approx(-12 / 36) and alarms["ci"][1] < 0
    assert "D gate arm, final = false-alarm gate arm, final" in text
    assert "- scope: accepted, 8 improve, 0 worsen, p 0.0039: Mind the scope." in text
    shared = "- D gate arm and false-alarm gate arm, scope: "  # accepted while the arms agree
    (line,) = [line for line in text.splitlines() if line.startswith(shared)]
    effect = line.removeprefix(shared)
    once = f"- D gate arm, scope: {effect}\n- false-alarm gate arm, scope: {effect}"
    assert sha(text.replace(line, once)) == FIRST["precise"]
    assert {refine_report.scope_form(p) for p in made if p.kind == "causal"} == {"strong", "weak"}


def test_a_gate_that_counts_false_alarms_alone_teaches_silence(made, tmp_path, monkeypatch):
    lesson = {"lesson": "Stay silent.", "trigger": "arithmetic", "taught": KINDS}
    text, summary = run(made, tmp_path, monkeypatch, **lesson, how="silent")
    assert verdicts(summary) == {"R1": "Refuted", **UNTESTABLE, "R4": "Confirmed"}
    assert summary["verdicts"]["R4"]["readings"]["catch"]["mean"] == -1
    assert summary["stages"]["D"][-1]["rules"] == [] and summary["run_json_agrees"] is True
    assert (
        "- arithmetic: Stay silent. (D 0/0, p 1.0000, drops; false alarm 8/0, p 0.0039, accepts;"
        " catch 0/8, p 1.0000, drops), in the D gate arm and the false-alarm gate arm"
    ) in text
    assert sha(text) == FIRST["silent"]


def test_a_measurement_whose_calls_are_not_all_logged_decides_nothing(made, tmp_path, monkeypatch):
    lesson = {"lesson": "Mind the scope.", "trigger": "scope", "taught": ("scope", "surrogate")}
    run(made, tmp_path, monkeypatch, **lesson, how="precise")
    log = tmp_path / "log.jsonl"
    kept = [
        line
        for line in log.read_text().splitlines()
        if not json.loads(line)["pair"].startswith("test-market")
    ]
    log.write_text("\n".join(kept) + "\n")
    text, summary = refine_report.report(tmp_path, tmp_path / "main.json")
    assert set(verdicts(summary).values()) == {"Not decided: not complete"}
    assert summary["run_json_agrees"] is True and "Not complete: no rules; the guide;" in text


def test_one_unit_per_setting_and_kind_keeps_the_mean_and_takes_p_over_units():
    pair = namedtuple("pair", "setting kind")
    pairs = [pair(setting, "scope") for setting in ("a", "b") for _ in range(3)]
    r = refine_report.reading(pairs, [1, 1, 0, -1, 0, 0])
    assert r["mean"] == pytest.approx(1 / 6) and r["p"] == sign_flip_p([1, 1, -1])
    assert r["units"]["n"] == 2 and r["units"]["p"] == sign_flip_p([2, -1])


def test_a_stage_whose_calls_are_not_all_logged_ends_the_replay(made, tmp_path, monkeypatch):
    lesson = {"lesson": "Mind the scope.", "trigger": "scope", "taught": ("scope", "surrogate")}
    run(made, tmp_path, monkeypatch, **lesson, how="precise")
    (tmp_path / "run.json").unlink()
    log = tmp_path / "log.jsonl"
    kept = [
        line
        for line in log.read_text().splitlines()
        if not re.match(r"training-.*-scope-|test-", json.loads(line)["pair"])
    ]
    log.write_text("\n".join(kept) + "\n")
    text, summary = refine_report.report(tmp_path, tmp_path / "main.json")
    assert "D gate arm 4 of 6, false-alarm gate arm 4 of 6; run.json is not written." in text
    assert set(verdicts(summary).values()) == {"Not decided: not complete"}
    assert "| kind |" not in text and text.count("No measurement is complete") == 3
    for empty in (
        "None.",
        "No arm's final rules are measured.",
        "No accepted rule is measured with the rules before it.",
    ):
        assert f":\n\n{empty}\n" in text
    added = text.split(ADDED)[1]
    assert "### Candidates that repeat a rule already held\n\nNone.\n" in added
    assert "\n\nNo final rules holding a rule are measured beside no rules.\n" in added


def test_replies_cut_off_at_the_limit_are_counted_and_their_pairs_left_out(
    made, tmp_path, monkeypatch
):
    """Under the lesson the number pairs' sound copies are cut off before they parse: their false
    alarms vanish, D gains on the other four kinds too, and R3 reads Refuted. Without the pairs
    that have a cut-off copy, or one that cannot be parsed, it would read Confirmed. The surrogate
    log proposes the lesson again, when both arms already hold it."""
    trigger = ("scope", "surrogate")
    lesson = {"lesson": "Mind the scope.", "trigger": trigger, "taught": trigger}
    text, summary = run(made, tmp_path, monkeypatch, Clipped, **lesson, how="precise")
    assert verdicts(summary) == {
        "R1": "Confirmed",
        "R2": "Confirmed",
        "R3": "Refuted",
        "R4": "Untestable: no rule accepted, or the D gate arm's rules",
    }
    (final,) = [name for name in summary["measured"] if name not in ("no rules", "the guide")]
    added = text.split(ADDED)[1]
    rows = [row for row in added.splitlines() if row.startswith("| ") and "measurement" not in row]
    assert rows == [
        "| no rules | 0 (0 unparsed) | 6 (0 unparsed) | sound 0, flawed 0 |",
        "| the guide | 0 (0 unparsed) | 0 (0 unparsed) | sound 0, flawed 0 |",
        f"| {final} | 6 (6 unparsed) | 0 (0 unparsed) | sound 0, flawed 0 |",
    ]
    agree = {"R1": "Confirmed", "R2": "Confirmed", "R3": "Confirmed"}
    assert summary["added_after_the_run"]["left_out"] == {
        "a cut-off copy": {"kept": 24, **agree},  # the number and the causal pairs left out
        "a cut-off copy that cannot be parsed": {"kept": 30, **agree},  # the number pairs
    }
    assert added.count("On these pairs R3 would read Confirmed instead of Refuted;") == 2
    assert "- R1 would read Confirmed.\n  - D: +0.50 [" in added  # 12 of the 24 kept pairs gain 1
    assert "- R1 would read Confirmed.\n  - D: +0.40 [" in added  # 12 of 30
    assert (
        "- At the surrogate stage the proposal repeated the scope stage's rule word for word, so "
        "that gate tested a list holding the same rule twice: in the D gate arm and the "
        "false-alarm gate arm."
    ) in added
    test = [p for p in made if p.pair_id.startswith("test-")]
    every = sum(len(p.links) for p in test) / len(test)  # with no rules every link is flagged
    left = sum(len(p.links) for p in test if p.kind in ("arithmetic", "significance", "causal"))
    assert f"- no rules: {every:.2f} [{every:.2f}, {every:.2f}]" in added
    assert f"- {final}: {left / len(test):.2f} [" in added
    assert f"; the change from no rules: {left / len(test) - every:+.2f} [" in added


Pair, Out = namedtuple("Pair", "setting kind"), namedtuple("Out", "catch alarm difference")
PAIRS = [Pair(f"{kind}-{i}", kind) for kind in KINDS for i in range(6)]


def outcomes(**given) -> list:
    """Six pairs per kind, one setting each: a kind's listed (catch, alarm) go to its first pairs,
    and every other pair has neither."""
    counts = [(given.get(p.kind, []) + [(0, 0)] * 6)[int(p.setting[-1])] for p in PAIRS]
    return [Out(c, a, c - a) for c, a in counts]


def decided(none: list, final: list, theirs: list | None) -> dict:
    measured = {(): none, ("D rule",): final, ("false-alarm rule",): theirs}
    finals = {"D": ("D rule",), "false alarm": ("false-alarm rule",)}
    return {name: v for name, (v, _) in refine_report.decide(PAIRS, measured, finals).items()}


def test_one_pair_moved_decides_nothing():
    """One scope pair loses its false alarm and one number pair its catch: every change rests on
    one pair, at p 1, and the false alarms' interval reaches 0."""
    none = outcomes(number=[(1, 0)], scope=[(0, 1)])
    final, theirs = outcomes(number=[(1, 0)]), outcomes(scope=[(0, 1)])
    assert set(decided(none, final, theirs).values()) == {"Inconclusive"}


def test_catches_gained_on_the_other_kinds_refute_r2_and_r3_and_no_fall_refutes_r4():
    found = decided(outcomes(), outcomes(number=[(1, 0)] * 6), outcomes())
    assert found == {"R1": "Confirmed", "R2": "Refuted", "R3": "Refuted", "R4": "Refuted"}


def test_r4_is_not_decided_while_the_false_alarm_arms_final_rules_are_not_measured():
    assert decided(outcomes(), outcomes(), None)["R4"] == "Not decided: not complete"

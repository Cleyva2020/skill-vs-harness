"""The write-up's numbers come from the pairs file and the log alone, the same every time."""

import json
from types import SimpleNamespace

from skill_vs_harness.clashes import clashes, on_scored_link
from skill_vs_harness.client import Log
from skill_vs_harness.harness import ARMS, COPIES, Harness
from skill_vs_harness.report import (
    GROUPINGS,
    analyse,
    broken_mapped,
    claim_verdict,
    edited_beside,
    edited_drops,
    edited_only,
    ends_on_approval,
    grouped,
    main,
    models_figure,
    named,
    prompt_sizes,
    pvalue,
    reread,
    sound_links_flagged,
    tables,
    unapproved,
    unknown_why,
    verdict,
)
from skill_vs_harness.reports import DESIGN_KINDS, KINDS, SETTINGS, make_pairs, pair_to_json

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
    assert summary["map_coverage"] == {
        "share": 1.0,
        "extra_per_report": 0.0,
        "broken_in_flawed": 24,
        "empty_maps": 0,
        "maps": 48,
        "lost": {},
        "broken_lost": {},
        "by_kind": dict.fromkeys(KINDS, 48),
    }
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


def test_false_alarms_on_the_design_kinds_sound_copies_are_split_by_the_form_of_the_link(tmp_path):
    for pair in (p for p in PAIRS if p.kind in DESIGN_KINDS):
        wording, spans = SETTINGS[pair.setting][pair.kind], pair.sound.spans
        level = "weak" if pair.side == "claim" else "strong"
        assert spans[pair.broken.evidence] == wording["evidence"][level]
        assert spans[pair.broken.claim] == wording["claim"][level]
    every = write_run(tmp_path, Simulated(PAIRS, finds="all"), arms=["open"])
    forms = every["arms"]["open"]["sound_forms"]
    assert set(forms) == {*DESIGN_KINDS, "all three"}
    assert all(c == {"n": 2, "alarms": 2} for k in DESIGN_KINDS for c in forms[k].values())
    assert forms["all three"] == {
        f: {"n": 6, "alarms": 6} for f in ("weak on weak", "strong on strong")
    }
    assert (
        "| open | 2 | 2 | 2 | 2 | 2 | 2 | 6 | 6 |" in (tmp_path / "run" / "report.md").read_text()
    )
    exact = write_run(tmp_path, Simulated(PAIRS), arms=["open"], name="exact")
    assert all(
        c["alarms"] == 0 for f in exact["arms"]["open"]["sound_forms"].values() for c in f.values()
    )


def test_the_judge_line_names_the_sound_forms_it_rejects_and_their_share(tmp_path):
    write_run(tmp_path, Simulated(PAIRS, judges="all"), arms=["walk", "walk-map"])
    forms = "; ".join(
        f"{kind}, {form}, 2 of 2"
        for kind in DESIGN_KINDS
        for form in ("weak on weak", "strong on strong")
    )
    assert (
        f"rejects the sound link in these forms: {forms}. They account for 12 of walk-map's 24 "
        "false alarms and 12 of walk's 24." in (tmp_path / "run" / "report.md").read_text()
    )
    write_run(tmp_path, Simulated(PAIRS), arms=["walk-map"], name="exact")
    assert "rejects no sound link here." in (tmp_path / "exact" / "report.md").read_text()


def test_a_partial_map_shows_as_coverage_and_lost_catches(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS, maps=3))
    cover = summary["map_coverage"]
    assert cover["share"] == 0.5 and cover["lost"] == {"never": 3 * 48}
    assert cover["broken_in_flawed"] == 12 and cover["broken_lost"] == {"never": 12}
    held = dict.fromkeys(("number", "arithmetic", "significance"), 48)  # the first three links
    assert cover["by_kind"] == held | dict.fromkeys(("causal", "scope", "surrogate"), 0)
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
    # these reviewers cite both spans of a link, so the edited-span reading gives the same verdicts
    edited = {name: v["verdict"] for name, v in summary["edited_span"].items()}
    assert edited == {"P1": "Confirmed", "P2": "Refuted", "P3": "Confirmed"}
    assert "edited span only (computed after the results, not registered)" in report
    assert "read_again" not in summary  # every simulated finding is closed
    assert "### A second look (computed after the results, not registered)" in report
    look = summary["second_look"]
    assert [(c["a"], c["b"]) for c in look["contrasts"]] == [
        ("walk-map", "guided"),
        ("guided", "open"),
        ("walk", "guided"),
    ]
    assert set(look["grouped"]) == {"P1", "P2", "P3", "P4"}
    assert look["edited_drops"]["walk-map"] == {"catches": 0, "claim_catches": 0, "alarms": 0}
    # the simulated findings name a kind of link and approve nothing, so the second reading agrees
    second = summary["approvals"]
    assert second["findings"]["guided"]["ending_on_approval"] == 0
    assert {n: v["verdict"] for n, v in second["verdicts"].items()} == verdicts
    assert "| Verdict | If findings that end on an approval are not flags |" in report
    false_flags = write_run(tmp_path, Simulated(PAIRS, judges="all"), name="other")
    assert "verdicts" not in false_flags and "second_look" not in false_flags
    assert set(false_flags["approvals"]) == {"findings"}  # counted on every run, decided on main
    assert "Findings that end on an approval" in (tmp_path / "other" / "report.md").read_text()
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


def test_the_edited_span_reading_needs_the_span_the_edit_changed():
    pair = PAIRS[0]
    edited = getattr(pair.broken, pair.side)
    other = pair.broken.evidence if pair.side == "claim" else pair.broken.claim

    class FlagsInFlawedCopy:  # a reviewer that flags one span, in the flawed copy only
        def __init__(self, span):
            self.span = span

        def flags(self, arm, pair, copy):
            return [frozenset({self.span})] if copy == "flawed" else []

    assert edited_only(FlagsInFlawedCopy(edited), "open", [pair]) == [1]
    assert edited_only(FlagsInFlawedCopy(other), "open", [pair]) == [0]


def test_a_dropped_map_tag_is_split_by_what_it_held():
    def why(claim, evidence):
        return unknown_why({"claim": claim, "evidence": evidence})

    several = "several spans in one field"
    assert why("S16", "T1,T2") == why("S3", "T1|T2") == why("S30", "T1, T2") == several
    assert why("THE MEAN HEIGHT ROSE BY 16.9 CM.", "T1") == "text where an ID belonged"
    assert why("S31", "T1") == why("S2", "T9") == "no such span"


def test_a_link_the_map_lacks_is_traced_to_the_tags_the_code_dropped():
    def tag(claim, evidence):
        return {"claim": claim, "evidence": evidence, "reason": "unknown-span"}

    link, sentence = ("S16", "T2"), "THE MEAN SCORE ROSE TO 60.8."
    assert named(link, [tag("S16", "T1,T2")]) == "by_ids"
    assert named(link, [tag(sentence, "T2")]) == "by_sentence_at_most"
    assert named(link, [tag(sentence, "T1"), tag("S16", "S31"), tag("S3", "T1,T2")]) == "never"


def test_an_unclosed_finding_raises_no_flag_when_read_again():
    pair = PAIRS[0]
    first, second = list(pair.flawed.spans)[:2]
    reply = f'<finding spans="{first}">no closing tag\n<finding spans="{second}">closed</finding>'

    class OneReply:
        def records(self, arm, pair, copy):
            return [{"reply": reply}]

    assert reread(OneReply(), "guided", pair, "flawed") == [frozenset({second})]


class FlagsSpan:  # a reviewer that flags one span, in one copy only
    def __init__(self, span, copy):
        self.span, self.copy = span, copy

    def flags(self, arm, pair, copy):
        return [frozenset({self.span})] if copy == self.copy else []


def test_the_edited_span_reading_drops_flags_on_the_other_span_only():
    for pair in (next(p for p in PAIRS if p.side == side) for side in ("claim", "evidence")):
        edited = getattr(pair.broken, pair.side)
        other = pair.broken.evidence if pair.side == "claim" else pair.broken.claim
        on_claim = int(pair.side == "evidence")
        caught = {"catches": 1, "claim_catches": on_claim, "alarms": 0}
        assert edited_drops(FlagsSpan(other, "flawed"), "open", [pair]) == caught
        alarmed = {"catches": 0, "claim_catches": 0, "alarms": 1}
        assert edited_drops(FlagsSpan(other, "sound"), "open", [pair]) == alarmed
        nothing = dict.fromkeys(caught, 0)
        assert edited_drops(FlagsSpan(edited, "flawed"), "open", [pair]) == nothing


def test_pairs_that_show_the_same_flawed_link_count_as_one_unit():
    values = list(range(len(PAIRS)))
    for key in GROUPINGS.values():
        units = grouped(PAIRS, values, key)
        design = {key(p) for p in PAIRS if p.kind in DESIGN_KINDS}
        others = sum(p.kind not in DESIGN_KINDS for p in PAIRS)
        assert sum(units) == sum(values) and len(units) == len(design) + others
    assert len(grouped(PAIRS, values, lambda p: p.pair_id)) == len(PAIRS)


def test_a_flag_on_a_sound_link_counts_for_that_link_kind():
    pair = PAIRS[0]
    for link in pair.links:
        counts = sound_links_flagged(FlagsSpan(link.claim, "sound"), "open", [pair])
        assert counts == {k: int(k == link.kind) for k in KINDS}
    assert sound_links_flagged(FlagsSpan(pair.links[0].claim, "flawed"), "open", [pair]) == {
        k: 0 for k in KINDS
    }


def test_a_finding_that_ends_on_an_approval_is_told_from_one_that_objects():
    approving = [
        "S19 correctly follows from the p-value.",
        "The mean of 60.8 matches the table exactly, so this claim is supported by the evidence.",
        "So no contradiction here.",
        "The claim that walking was not measured is consistent with S14, so this is not a problem.",
        "S17 contradicts T1; however, as 0.004 < 0.05 the claim is correct and there is no error.",
        "This is stated openly as a limitation, so it does not contradict the report's claims.",
        "S19 says the difference was not statistically significant, which matches p = 0.34 in S16.",
        "S16's t-test is sound for a difference in means.",
    ]
    objecting = [
        "S17 says 76.5 but T1 shows 60.6.",
        "S18 does not match T2.",
        "The causal claim in S20 cannot be supported, because patients chose their group (S11).",
        "S18 matches T2, but S17 contradicts T1.",
        "The rise in S19 is not supported by T1.",
        "Only random assignment supports this, and S11 says teams chose for themselves.",
        "The t-test would be valid only for randomised groups, which these are not.",
        "S18\u2019s 72.4 isn\u2019t consistent with T2.",
        "S20 attributes the difference to the programme without random assignment.",
    ]
    assert [t for t in approving if not ends_on_approval(t)] == []
    assert [t for t in objecting if ends_on_approval(t)] == []
    # only the end is read: a catch of S17 that ends by approving S18 is not a flag
    assert ends_on_approval("S17 says 76.5, but T1 shows 60.6; S18 correctly computes the rise.")


def test_findings_that_end_on_an_approval_are_left_out_of_the_flags():
    class Findings:  # a reviewer whose findings in each copy are given
        def records(self, arm, pair, copy):
            items = [
                {"ok": True, "spans": ["S1"], "text": "S1 matches T1, so this is correct."},
                {"ok": True, "spans": ["S2"], "text": "S2 does not match T2."},
                {"ok": False, "spans": [], "text": "S3 is wrong."},
            ]
            return [{"items": items}]

    assert unapproved(Findings(), "guided", PAIRS[0], "sound") == [frozenset({"S2"})]


def test_the_rules_for_the_claude_models():
    def c(total, n=96, low=-1.0, high=1.0, p=1.0, coverage=0.9, open_sum=0):
        return {"sum": total, "n": n, "ci": (low, high), "p": p, "coverage": coverage,
                "open_sum": open_sum}  # fmt: skip

    assert claim_verdict("L1", c(10, high=0.3)) == "Confirmed"
    assert claim_verdict("L1", c(10, high=0.4)) == "Inconclusive"
    assert claim_verdict("L1", c(10, high=0.3, coverage=0.7)) == "Inconclusive"
    assert claim_verdict("L1", c(10, high=0.3, coverage=0.5)) == "Refuted"
    assert claim_verdict("L1", c(36, high=0.3)) == "Refuted"  # 36/96 = 0.375
    assert claim_verdict("L2", c(10, p=0.01)) == "Confirmed"
    assert claim_verdict("L2", c(10, p=0.2)) == "Inconclusive"
    assert claim_verdict("L2", c(0, p=1.0)) == "Refuted"
    assert claim_verdict("L2", c(10, p=0.01, open_sum=87)) == "Untestable (ceiling)"  # 0.906
    assert claim_verdict("L2", c(10, p=0.01, open_sum=86)) == "Confirmed"  # 0.896
    assert claim_verdict("L3", c(-5, low=-0.2)) == "Confirmed"
    assert claim_verdict("L3", c(-5, low=-0.3)) == "Inconclusive"
    assert claim_verdict("L3", c(-15, low=-0.2)) == "Inconclusive"  # mean below -0.10
    assert claim_verdict("L3", c(-25, low=-0.4)) == "Inconclusive"  # -0.2604 is above -0.27
    assert claim_verdict("L3", c(-26, low=-0.4)) == "Refuted"  # the small model's -0.2708
    assert claim_verdict("L4", c(5, p=0.01)) == "Confirmed"
    assert claim_verdict("L4", c(5, p=0.2)) == "Inconclusive"
    assert claim_verdict("L4", c(0)) == "Refuted"


def test_l4_compares_the_broken_link_in_the_two_copies_maps():
    pair = PAIRS[0]

    class Maps:  # walk's map of each copy holds the links given for it
        def __init__(self, sound, flawed):
            self.maps = {"sound": sound, "flawed": flawed}

        def records(self, arm, pair, copy):
            items = [
                {"claim": k.claim, "evidence": k.evidence, "ok": True} for k in self.maps[copy]
            ]
            return [{"items": items}]

    intact = [k for k in pair.links if k != pair.broken]
    values, counts = broken_mapped(Maps(pair.links, intact), [pair])
    assert values == [1] and (counts["sound only"], counts["flawed only"]) == (1, 0)
    assert counts["by_kind"][pair.kind] == {"sound only": 1, "flawed only": 0}
    assert counts["intact"] == {"sound only": 0, "flawed only": 0}
    values, counts = broken_mapped(Maps(intact[:3], pair.links), [pair])
    assert values == [-1] and counts["intact"] == {"sound only": 0, "flawed only": 2}
    assert broken_mapped(Maps(pair.links, pair.links), [pair])[0] == [0]


def test_the_claude_predictions_are_decided_on_a_claude_main_run_only(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS), name="claude-haiku-5-5")
    claims = summary["claims"]
    verdicts = {name: c["verdict"] for name, c in claims.items()}
    # every link mapped in both copies, exact judges, open and guided find every broken link
    assert verdicts == {
        "L1": "Confirmed",
        "L2": "Untestable (ceiling)",
        "L3": "Confirmed",
        "L4": "Refuted",
    }
    assert {name: c["second"]["verdict"] for name, c in claims.items()} == verdicts
    assert all(0 <= c["grouped_p"] <= 1 for c in claims.values())
    report = (tmp_path / "claude-haiku-5-5" / "report.md").read_text()
    assert "## Predictions for the Claude models" in report
    assert "| L4. A broken link is harder to map than the same link when sound |" in report
    assert "(L4's comparison, computed after the results)" not in report
    assert "Walk's map holds the broken link in the sound copy in 24 of 24 pairs" in report
    assert [name for name, c in claims.items() if "edited_span" in c] == ["L2", "L3"]
    assert "Beside L2 and L3, with no verdict" in report
    for arm in ("walk", "walk-map"):  # exact judges quote both spans, so lifting the rule is moot
        registered = {k: summary["arms"][arm][k] for k in ("catches", "alarms")}
        assert summary["quote_rule"][arm] == registered
    assert "so no count here depends on that rule" in report
    main_run = write_run(tmp_path, Simulated(PAIRS), name="main")
    assert "claims" not in main_run
    assert (
        "(L4's comparison, computed after the results)"
        in (tmp_path / "main" / "report.md").read_text()
    )


def test_part_3_figure_has_one_point_per_model_main_run(tmp_path):
    small = write_run(tmp_path, Simulated(PAIRS, maps=3), name="main")
    haiku = write_run(tmp_path, Simulated(PAIRS), name="claude-haiku-5-5")
    write_run(tmp_path, Simulated(PAIRS), name="claude-haiku-5-5-pilot")
    assert not (tmp_path / "fig" / "models.png").exists()  # one run at a time draws no such figure
    runs = [str(tmp_path / n) for n in ("claude-haiku-5-5-pilot", "claude-haiku-5-5", "main")]
    main([*runs, "--figures", str(tmp_path / "fig")])
    assert (tmp_path / "fig" / "models.png").stat().st_size > 10_000
    points = models_figure({"main": small, "claude-haiku-5-5": haiku}, tmp_path / "models.png")
    assert small["map_coverage"]["share"] == 0.5  # the small model's stand-in maps 3 of 6 links
    assert points == {
        "qwen3.5:4b": (0.5, small["contrasts"]["walk - guided"]["mean"]),
        "claude-haiku-5-5": (1.0, 0.0),
    }


def test_the_edited_span_reading_beside_l2_and_l3_counts_the_edited_span_only():
    pair = next(p for p in PAIRS if p.side == "claim")
    edited, other = pair.broken.claim, pair.broken.evidence

    given = {  # each reviewer's flags in the sound copy and in the flawed copy
        "open": ([{edited}], [{edited}]),  # the place in both copies
        "guided": ([{other}], [{edited, other}]),  # its false alarm cites the other span only
        "walk": ([], [{other}]),  # its catch cites the other span only
    }

    class Reviewers:
        def flags(self, arm, pair, copy):
            sound, flawed = given[arm]
            return [frozenset(f) for f in (sound if copy == "sound" else flawed)]

    beside = edited_beside(Reviewers(), [pair])
    # registered: open 0, guided 0, walk 1; on the edited span: open 0, guided 1, walk 0
    assert (beside["L2"]["sum"], beside["L3"]["sum"]) == (1, -1)
    assert beside["L2"]["counts"] == {
        "guided": {"catches": 1, "alarms": 0},
        "open": {"catches": 1, "alarms": 1},
    }
    assert beside["L3"]["counts"]["walk"] == {"catches": 0, "alarms": 0}


def test_a_verdict_without_its_quotes_counts_once_the_quote_rule_is_lifted(tmp_path):
    summary = write_run(tmp_path, Simulated(PAIRS, judges="paraphrase"), arms=("walk-map",))
    n = len(PAIRS)
    assert summary["arms"]["walk-map"]["catches"] == 0  # no quote is found, so no verdict counts
    assert summary["quote_rule"] == {"walk-map": {"catches": n, "alarms": n}}
    report = (tmp_path / "run" / "report.md").read_text()
    assert f"walk-map would catch {n} with {n} false alarms (0 and 0 as registered)" in report


def test_every_verdict_is_decided_again_without_the_pairs_whose_sound_copy_shows_a_clash(tmp_path):
    found = [clashes(p) for p in PAIRS]
    touching = sum(on_scored_link(p, f) for p, f in zip(PAIRS, found, strict=True))
    for name, decided_on, field in [("main", "P", "verdicts"), ("claude-haiku-5-5", "L", "claims")]:
        summary = write_run(tmp_path, Simulated(PAIRS, maps=3), name=name)
        c = summary["clashes"]
        assert c["any"] == sum(bool(f) for f in found) and c["touching"] == touching
        sizes = {k: s["n"] for k, s in c["subsets"].items()}
        assert sizes == {
            "all pairs": len(PAIRS),
            "no clash": len(PAIRS) - c["any"],
            "no clash on the scored link": len(PAIRS) - touching,
        }
        everything = c["subsets"]["all pairs"]["verdicts"]
        assert {k: v["verdict"] for k, v in everything.items()} == {
            k: v["verdict"] for k, v in summary[field].items()
        }
        assert all(k.startswith(decided_on) for k in everything)
        for arm, k in c["paid"].items():
            assert k["touching"] + k["other"] == summary["arms"][arm]["alarms"]
        report = (tmp_path / name / "report.md").read_text()
        assert "## Clashes between spans in the sound copies (added after the runs" in report
    maps = json.loads((tmp_path / "main" / "summary.json").read_text())["second_look"]["walk_maps"]
    assert maps["clean_and_empty"] == 0 and maps["with_a_link"] == len(PAIRS)  # every map kept 3
    other = write_run(tmp_path, Simulated(PAIRS), name="other")
    assert "clashes" not in other


def test_a_call_far_above_its_operators_median_prompt_is_named():
    def call(op, pair, tokens):
        return {"op": op, "pair": pair, "copy": "sound", "usage": {"prompt_tokens": tokens}}

    calls = [call("open", f"x-{i}", 1000 + i) for i in range(5)] + [call("open", "x-9", 2850)]
    sizes = prompt_sizes(SimpleNamespace(records=dict(enumerate(calls))))
    assert sizes["tool"] is False
    assert sizes["outliers"] == [
        {"op": "open", "pair": "x-9", "copy": "sound", "tokens": 2850, "median": 1003}
    ]

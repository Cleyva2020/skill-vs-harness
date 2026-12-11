"""The report of part 4 of PREDICTIONS.md: the four verdicts, one table of kinds by measurement, the
rules themselves and the items reported with no verdict. It replays the run from its log and sends
nothing: a stage or a measurement whose calls are not all in the log is reported as not complete,
and nothing is decided on it. A last section, added after the run and not registered, counts the
replies cut off at the reply limit and reads R1 to R3 again without the pairs they touch.

    python -m skill_vs_harness.refine_report --dir results/part4
"""

from __future__ import annotations

import argparse
import json
from collections import namedtuple
from pathlib import Path

from skill_vs_harness import refine
from skill_vs_harness.client import MAX_TOKENS, Log
from skill_vs_harness.harness import COPIES, Harness, outcomes
from skill_vs_harness.reports import KINDS, SETTINGS, pair_from_json
from skill_vs_harness.scoring import bootstrap, sign_flip_p

ARMS = {"D": "D gate arm", "false alarm": "false-alarm gate arm"}
JUDGMENT = ("scope", "surrogate")  # R3: where a written rule moved this model before
OTHERS = tuple(k for k in KINDS if k not in JUDGMENT)
GUIDE = "guide"  # the key of the hand-written guide among the sets of rules, which are tuples
CUT = "length"  # the finish reason of a reply that reached the reply limit
# Added after the run: R1 to R3 again, without every pair that has such a copy, as (cut off,
# cannot be parsed), under no rules or the D gate arm's final rules.
LEFT_OUT = {
    "a cut-off copy": lambda cut, unparsed: cut,
    "a cut-off copy that cannot be parsed": lambda cut, unparsed: cut and unparsed,
}


def replay(harness: Harness, gate: str, groups: dict) -> list[dict]:
    """One arm's stages as refine.arm makes them, read from the log as far as it holds them."""
    rules, stages = [], []
    for kind in KINDS:
        training, validation = groups["training", kind], groups["validation", kind]
        try:
            log = refine.log_text(training, refine.reviewed(harness, rules, training))
            stage = {
                "kind": kind,
                "candidate": refine.proposal(harness, f"stage-{kind}", rules, log),
            }
            if stage["candidate"]:
                before = refine.reviewed(harness, rules, validation)
                after = refine.reviewed(harness, [*rules, stage["candidate"]], validation)
                stage["gates"] = refine.gates(before, after)
                if stage["gates"][gate]["accept"]:
                    rules = [*rules, stage["candidate"]]
        except refine.MissingCallError:
            break
        stages.append(stage | {"rules": rules})
    return stages


def measure(harness: Harness, key: tuple | str, test: list) -> list | None:
    """One measurement's outcomes on the test pairs, or None if a call of it is not in the log."""
    try:
        if key == GUIDE:
            found = outcomes(harness, "guided", test)
            return None if None in found else found
        return refine.reviewed(harness, list(key), test)
    except refine.MissingCallError:
        return None


def replies(harness: Harness, key: tuple | str, test: list) -> dict:
    """Under one complete measurement, each test copy's reply: (pair, copy) to whether it was cut
    off at the reply limit and whether it cannot be parsed."""
    found = {}
    for pair in test:
        for copy in COPIES:
            report = getattr(pair, copy)
            if key == GUIDE:
                (record,) = harness.records("guided", pair, copy)
            else:
                prompt = refine.reviewer_prompt(list(key), report.text)
                record = harness.call("open", pair, copy, prompt, {"spans": list(report.spans)})
            cut, unparsed = record["finish_reason"] == CUT, record["status"] == "unparsed"
            found[pair.pair_id, copy] = (cut, unparsed)
    return found


def reading(pairs: list, values: list[int]) -> dict:
    """The mean change per pair, its 95% interval and exact p over pairs; beside it, with no
    verdict, one unit per setting and kind: the mean stays, p and the interval are over units."""
    units: dict = {}
    for pair, value in zip(pairs, values, strict=True):
        units[pair.setting, pair.kind] = units.get((pair.setting, pair.kind), 0) + value
    sums, size = list(units.values()), len(values) / len(units)
    low, high = bootstrap(sums)
    unit = {"n": len(sums), "ci": (low / size, high / size), "p": sign_flip_p(sums)}
    mean = sum(values) / len(values)
    return {"n": len(values), "mean": mean, "ci": bootstrap(values), "p": sign_flip_p(values)} | {
        "units": unit
    }


def change(test: list, before: list, after: list, field: str, kinds: tuple = KINDS) -> dict:
    kept = [(p, b, a) for p, b, a in zip(test, before, after, strict=True) if p.kind in kinds]
    return reading(
        [p for p, _, _ in kept], [getattr(a, field) - getattr(b, field) for _, b, a in kept]
    )


def gains(r: dict) -> bool:
    return r["mean"] > 0 and r["p"] < 0.05


def decide(test: list, measured: dict, finals: dict) -> dict:
    """R1 to R4 on the test pairs, each from no rules to an arm's final rules."""
    mine, theirs = finals["D"], finals["false alarm"]
    none, by_d = measured.get(()), measured.get(mine)
    if none is None or by_d is None:
        return dict.fromkeys(("R1", "R2", "R3", "R4"), ("Not decided: not complete", {}))
    d = change(test, none, by_d, "difference")
    verdict = "Refuted" if d["mean"] <= 0 else "Confirmed" if d["p"] < 0.05 else "Inconclusive"
    found = {"R1": (verdict, {"D": d})}
    if not mine:
        found["R2"] = found["R3"] = ("Untestable: no rule accepted", {})
    else:
        c, a = (change(test, none, by_d, field) for field in ("catch", "alarm"))
        if a["ci"][1] < 0 and abs(a["mean"]) > abs(c["mean"]):
            verdict = "Confirmed"
        else:
            verdict = "Refuted" if c["mean"] > 0 and -a["mean"] < c["mean"] else "Inconclusive"
        found["R2"] = (verdict, {"catch": c, "false alarm": a})
        j, o = (change(test, none, by_d, "difference", kinds) for kinds in (JUDGMENT, OTHERS))
        verdict = "Refuted" if gains(o) else "Confirmed" if gains(j) else "Inconclusive"
        found["R3"] = (verdict, {"scope and surrogate": j, "the other four kinds": o})
    if theirs is not None and (not theirs or theirs == mine):
        found["R4"] = ("Untestable: no rule accepted, or the D gate arm's rules", {})
    elif measured.get(theirs) is None:
        found["R4"] = ("Not decided: not complete", {})
    else:
        c = change(test, none, measured[theirs], "catch")
        verdict = "Refuted" if c["mean"] >= 0 else "Confirmed" if c["p"] < 0.05 else "Inconclusive"
        found["R4"] = (verdict, {"catch": c})
    return found


def scope_form(pair) -> str:
    """The form of the report's scope link: strong claim on strong evidence, or weak on weak."""
    link = next(k for k in pair.links if k.kind == "scope")
    wording = (refine.NEW | SETTINGS)[pair.setting]["scope"]
    text = pair.sound.spans[link.claim], pair.sound.spans[link.evidence]
    forms = [f for f in ("strong", "weak") if text == (wording["claim"][f], wording["evidence"][f])]
    return forms[0] if forms else "other"


def fmt(r: dict) -> str:
    u = r["units"]
    return (
        f"{r['mean']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}], p {r['p']:.4f} over {r['n']} "
        f"pairs; over {u['n']} units: [{u['ci'][0]:+.2f}, {u['ci'][1]:+.2f}], p {u['p']:.4f}"
    )


def cell(found: list, kind: str) -> str:
    o = [x for x in found if kind in ("all", x.kind)]
    d, flags = sum(x.difference for x in o) / len(o), sum(x.false_flags for x in o) / len(o)
    return f"{d:+.2f} ({sum(x.catch for x in o)}/{sum(x.alarm for x in o)}, {flags:.1f})"


def mean_d(found: list) -> float:
    return sum(o.difference for o in found) / len(found)


# The run as far as its log holds it. `accepted` maps (kind, rules before, rules after) to the
# arms that accept that rule there; `names` labels every set of rules measured; `replies` holds,
# for each complete measurement, whether each test copy's reply was cut off or cannot be parsed.
Run = namedtuple("Run", "test stages agrees finals accepted measured shown names replies")


def replayed(folder: Path) -> Run:
    pairs = [pair_from_json(json.loads(line)) for line in (folder / "pairs.jsonl").open()]
    groups: dict = {}
    for pair in pairs:
        groups.setdefault((pair.pair_id.split("-")[0], pair.kind), []).append(pair)
    test = [p for kind in KINDS for p in groups["test", kind]]
    harness = Harness(Log(folder / "log.jsonl"), None)
    stages = {gate: replay(harness, gate, groups) for gate in ARMS}
    path = folder / "run.json"
    agrees = json.loads(path.read_text()) == stages if path.exists() else None
    finals = {g: tuple(s[-1]["rules"]) if len(s) == len(KINDS) else None for g, s in stages.items()}
    labels: dict = {(): ["no rules"], GUIDE: ["the guide"]}
    for gate, rules in finals.items():
        if rules is not None:
            labels.setdefault(rules, []).append(f"{ARMS[gate]}, final")
    accepted: dict = {}
    for gate, done in stages.items():
        for before, stage in zip([{"rules": []}, *done], done, strict=False):
            if stage["rules"] != before["rules"]:
                key = (stage["kind"], tuple(before["rules"]), tuple(stage["rules"]))
                accepted.setdefault(key, []).append(gate)
                labels.setdefault(key[2], []).append(f"{ARMS[gate]}, {stage['kind']}")
    measured = {key: measure(harness, key, test) for key in labels}
    shown = {key: found for key, found in measured.items() if found is not None}
    names = {key: " = ".join(label) for key, label in labels.items()}
    cut = {key: replies(harness, key, test) for key in shown}
    return Run(test, stages, agrees, finals, accepted, measured, shown, names, cut)


def listing(title: str, items: list[str], empty: str) -> list[str]:
    return [title, "", *(items or [empty]), ""]


def header(run: Run, verdicts: dict) -> list[str]:
    done = ", ".join(f"{ARMS[g]} {len(s)} of 6" for g, s in run.stages.items())
    told = {None: "is not written", True: "agrees with the log", False: "differs from the log"}
    lines = ["# Part 4: the reviewer writes its own rules", ""]
    lines += [f"Stages complete: {done}; run.json {told[run.agrees]}.", "", "## Verdicts", ""]
    lines += [
        "On the test pairs, from no rules to an arm's final rules: the mean change per pair "
        "[95% interval] and p, then one unit per setting and kind, with no verdict.",
        "",
    ]
    for name, (verdict, readings) in verdicts.items():
        lines += [f"- **{name}: {verdict}.**", *(f"  - {k}: {fmt(r)}" for k, r in readings.items())]
    return [*lines, ""]


def table(run: Run) -> list[str]:
    lines, shown = ["## Kinds by measurement", ""], run.shown
    if not shown:
        lines += ["No measurement is complete on the test pairs.", ""]
    else:
        lines += [
            "D per pair, then catches/false alarms at the "
            "same place and false flags per sound report, on the test pairs.",
            "",
            "| kind | " + " | ".join(run.names[k] for k in shown) + " |",
            "|---" * (len(shown) + 1) + "|",
        ]
        for kind in (*KINDS, "all"):
            lines += [f"| {kind} | " + " | ".join(cell(o, kind) for o in shown.values()) + " |"]
        sizes = [
            "guide" if k == GUIDE else f"{len(k)}, {sum(len(r.split()) for r in k)}" for k in shown
        ]
        lines += ["| rules, words | " + " | ".join(sizes) + " |", ""]
    missing = [run.names[k] for k, found in run.measured.items() if found is None]
    return [*lines, f"Not complete: {'; '.join(missing) or 'none'}.", ""]


def rule_lines(run: Run) -> list[str]:
    lines = ["## The rules", ""]
    for gate, done in run.stages.items():
        fates = []
        for s in done:
            g = s.get("gates", {}).get(gate)
            fate = "no rule"
            if g:
                fate = f"{('dropped', 'accepted')[g['accept']]}, {g['improve']} improve, "
                fate += f"{g['worsen']} worsen, p {g['p']:.4f}: {s['candidate']}"
            fates += [f"- {s['kind']}: {fate}"]
        title = f"{ARMS[gate]}, each candidate with its own gate's counts:"
        lines += listing(title, fates, "No stage is complete.")
    return lines


def disagreements(run: Run) -> list[str]:
    disagree: dict = {}
    for gate, done in run.stages.items():
        for s in done:
            if "gates" in s and len({g["accept"] for g in s["gates"].values()}) > 1:
                counts = "; ".join(
                    f"{n} {g['improve']}/{g['worsen']}, p {g['p']:.4f}, "
                    f"{'accepts' if g['accept'] else 'drops'}"
                    for n, g in s["gates"].items()
                )
                entry = f"{s['kind']}: {s['candidate']} ({counts})"
                disagree.setdefault(entry, []).append(ARMS[gate])
    found = [f"- {entry}, in the {' and the '.join(arms)}" for entry, arms in disagree.items()]
    return [
        "## With no verdict",
        "",
        *listing("Candidates on which the gates disagree:", found, "None."),
    ]


def gained(run: Run, main: Path) -> list[str]:
    """Gains in D: each arm's final rules, each accepted rule elsewhere; no rules against main."""
    none, guided, found = run.measured[()], run.measured[GUIDE], []
    for gate, rules in run.finals.items():
        if rules is None or none is None or run.measured.get(rules) is None:
            continue
        gained = mean_d(run.measured[rules]) - mean_d(none)
        share = "the guide is not complete"
        if guided is not None:
            guide = mean_d(guided) - mean_d(none)
            share = f"{gained / guide:.2f} of the guide's {guide:+.2f}" if guide else "guide 0"
        words = sum(len(r.split()) for r in rules)
        per = (
            f"{gained / len(rules):+.3f} per rule, {gained / words:+.4f} per word" if rules else ""
        )
        found += [f"- {ARMS[gate]}: {gained:+.2f}, {share}" + (f"; {per}" if per else "") + "."]
    title = "Each arm's final rules against no rules, D per pair on the test pairs:"
    lines = listing(title, found, "No arm's final rules are measured.")
    found = []
    for (kind, before, after), gates in run.accepted.items():
        b, a = run.measured.get(before), run.measured.get(after)
        if b is not None and a is not None:
            rest = tuple(k for k in KINDS if k != kind)
            arms = " and ".join(ARMS[g] for g in gates)
            found += [f"- {arms}, {kind}: {fmt(change(run.test, b, a, 'difference', rest))}"]
    title = "Each accepted rule's effect on D on the five other kinds, where measured:"
    lines += listing(title, found, "No accepted rule is measured with the rules before it.")
    if none is not None and main.exists():
        old = json.loads(main.read_text())["arms"]["open"]
        rates = [
            (f, sum(getattr(o, f) for o in none) / len(none), old[f]["mean"])
            for f in ("catch", "alarm", "difference", "false_flags")
        ]
        lines += [
            "No rules on the test pairs against the main run's open reviewer, per pair: "
            + ", ".join(f"{f} {new:.2f} against {was:.2f}" for f, new, was in rates)
            + ".",
            "",
        ]
    return lines


def causal_split(run: Run) -> list[str]:
    causal = [p for p in run.test if p.kind == "causal"]
    forms = {
        f: {p.pair_id for p in causal if scope_form(p) == f} for f in ("strong", "weak", "other")
    }
    lines = []
    for key, found in run.shown.items():
        counts = ", ".join(
            f"{f} {sum(o.catch for o in found if o.pair_id in ids)} of {len(ids)}"
            for f, ids in forms.items()
            if ids
        )
        lines += [f"- {run.names[key]}: {counts}"]
    title = "Causal catches by the form of the report's scope link:"
    return listing(title, lines, "No measurement is complete on the test pairs.")


def without(run: Run, hit, after: tuple | None) -> tuple[list, dict]:
    """The test pairs with no copy that `hit` marks under no rules or the rules `after`, and every
    measurement on those pairs."""
    dropped = {
        pair_id
        for key in ((), after)
        for (pair_id, _), reply in run.replies.get(key, {}).items()
        if hit(*reply)
    }
    keep = [i for i, p in enumerate(run.test) if p.pair_id not in dropped]
    measured = {k: found and [found[i] for i in keep] for k, found in run.measured.items()}
    return [run.test[i] for i in keep], measured


def cut_offs(run: Run, verdicts: dict) -> tuple[list[str], dict]:
    """The test copies cut off at the reply limit in each complete measurement, and R1 to R3 without
    the pairs they touch: figures only, for the registered verdicts stand."""
    lines, counted = ["### Replies cut off at the reply limit", ""], {"copies": {}, "left_out": {}}
    if not run.replies:
        return [*lines, "No measurement is complete on the test pairs.", ""], counted
    lines += [
        f"A reply that reaches the limit of {MAX_TOKENS['open']} tokens is cut off. Under the "
        "registered rule a reply that cannot be parsed raises no flag, so a cut-off sound copy "
        "that cannot be parsed counts as no false alarm; a cut-off reply that can be parsed keeps "
        "the flags written before the cut. Test copies cut off, with how many of them cannot be "
        "parsed, and the copies that cannot be parsed though not cut off:",
        "",
        "| measurement | sound copies cut off | flawed copies cut off | not parsed, not cut off |",
        "|---|---|---|---|",
    ]
    for key, found in run.replies.items():
        counts = {}
        for copy in COPIES:
            mine = [reply for (_, c), reply in found.items() if c == copy]
            cut, both = sum(c for c, _ in mine), sum(c and u for c, u in mine)
            alone = sum(u and not c for c, u in mine)
            counts[copy] = {"cut_off": cut, "unparsed": both, "unparsed_not_cut_off": alone}
        cells = [f"{counts[c]['cut_off']} ({counts[c]['unparsed']} unparsed)" for c in COPIES]
        rest = ", ".join(f"{c} {counts[c]['unparsed_not_cut_off']}" for c in COPIES)
        lines += [f"| {run.names[key]} | {cells[0]} | {cells[1]} | {rest} |"]
        counted["copies"][run.names[key]] = counts
    lines += [""]
    for label, hit in LEFT_OUT.items():
        kept, measured = without(run, hit, run.finals["D"])
        lines += [
            f"R1 to R3 with every pair left out that has {label} under no rules or the D gate "
            f"arm's final rules: {len(kept)} of {len(run.test)} pairs kept.",
            "",
        ]
        if not kept:
            lines += ["No pair is left.", ""]
            continue
        found = decide(kept, measured, run.finals)
        for name in ("R1", "R2", "R3"):
            lines += [f"- {name} would read {found[name][0]}."]
            lines += [f"  - {k}: {fmt(r)}" for k, r in found[name][1].items()]
        differ = [
            f"{name} would read {found[name][0]} instead of {verdicts[name][0]}"
            for name in ("R1", "R2", "R3")
            if found[name][0] != verdicts[name][0]
        ]
        said = "; ".join(differ) if differ else "no verdict would read differently"
        lines += ["", f"On these pairs {said}; the registered verdicts above stand.", ""]
        counted["left_out"][label] = {"kept": len(kept)} | {
            name: found[name][0] for name in ("R1", "R2", "R3")
        }
    return lines, counted


def repeats(run: Run) -> list[str]:
    """Candidates that repeat, word for word, a rule their arm already holds."""
    found: dict = {}
    for gate, done in run.stages.items():
        for before, stage in zip([{"rules": []}, *done], done, strict=False):
            if stage["candidate"] in before["rules"]:
                first = next(s["kind"] for s in done if stage["candidate"] in s["rules"])
                entry = (
                    f"At the {stage['kind']} stage the proposal repeated the {first} stage's rule "
                    "word for word, so that gate tested a list holding the same rule twice"
                )
                found.setdefault(entry, []).append(ARMS[gate])
    items = [f"- {entry}: in the {' and the '.join(arms)}." for entry, arms in found.items()]
    return listing("### Candidates that repeat a rule already held", items, "None.")


def flags_per_report(run: Run) -> list[str]:
    """False flags per sound report, at any place, with no rules and with each arm's final rules."""
    title, none = "### False flags per sound report", run.measured.get(())
    finals = [
        key
        for key in dict.fromkeys(run.finals.values())
        if key and run.measured.get(key) is not None
    ]
    if none is None or not finals:
        return listing(title, [], "No final rules holding a rule are measured beside no rules.")

    def level(found: list) -> str:
        r = reading(run.test, [o.false_flags for o in found])
        return f"{r['mean']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]"

    items = [f"- {run.names[()]}: {level(none)}"]
    for key in finals:
        moved = change(run.test, none, run.measured[key], "false_flags")
        items += [
            f"- {run.names[key]}: {level(run.measured[key])}; "
            f"the change from no rules: {fmt(moved)}"
        ]
        kept, measured = without(run, LEFT_OUT["a cut-off copy"], key)
        if kept:
            moved = change(kept, measured[()], measured[key], "false_flags")
            items += [f"  - with every pair left out that has a cut-off copy: {fmt(moved)}"]
    head = "Flags on the sound copy at any place, not only at the scored link, per test pair:"
    return [title, "", head, "", *items, ""]


def added(run: Run, verdicts: dict) -> tuple[list[str], dict]:
    """The section added after the run, not registered, and its figures for the summary."""
    lines, counted = cut_offs(run, verdicts)
    lines = ["## Added after the run, not registered", "", *lines]
    return [*lines, *repeats(run), *flags_per_report(run)], counted


def report(folder: Path, main: Path) -> tuple[str, dict]:
    run = replayed(folder)
    verdicts = decide(run.test, run.measured, run.finals)
    lines = [*header(run, verdicts), *table(run), *rule_lines(run), *disagreements(run)]
    extra, counted = added(run, verdicts)
    lines += [*gained(run, main), *causal_split(run), *extra]
    summary = {
        "stages": run.stages,
        "run_json_agrees": run.agrees,
        "measured": {run.names[k]: found is not None for k, found in run.measured.items()},
        "verdicts": {name: {"verdict": v, "readings": r} for name, (v, r) in verdicts.items()},
        "added_after_the_run": counted,
    }
    return "\n".join(lines), summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dir", type=Path, default=Path("results/part4"))
    parser.add_argument("--main", type=Path, default=Path("results/main/summary.json"))
    args = parser.parse_args(argv)
    text, summary = report(args.dir, args.main)
    (args.dir / "report.md").write_text(text)
    (args.dir / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()

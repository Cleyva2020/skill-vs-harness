"""The report of part 4 of PREDICTIONS.md: the four verdicts, one table of kinds by measurement, the
rules themselves and the items reported with no verdict. It replays the run from its log and sends
nothing: a stage or a measurement whose calls are not all in the log is reported as not complete,
and nothing is decided on it.

    python -m skill_vs_harness.refine_report --dir results/part4
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from skill_vs_harness import refine
from skill_vs_harness.client import Log
from skill_vs_harness.harness import Harness, outcomes
from skill_vs_harness.reports import KINDS, SETTINGS, pair_from_json
from skill_vs_harness.scoring import bootstrap, sign_flip_p

ARMS = {"D": "D gate arm", "false alarm": "false-alarm gate arm"}
JUDGMENT = ("scope", "surrogate")  # R3: where a written rule moved this model before
OTHERS = tuple(k for k in KINDS if k not in JUDGMENT)
GUIDE = "guide"  # the key of the hand-written guide among the sets of rules, which are tuples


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


def report(folder: Path, main: Path) -> tuple[str, dict]:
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
    accepted = []  # (gate, stage, rules before, rules after)
    for gate, done in stages.items():
        for before, stage in zip([{"rules": []}, *done], done, strict=False):
            if stage["rules"] != before["rules"]:
                accepted.append((gate, stage, tuple(before["rules"]), tuple(stage["rules"])))
                labels.setdefault(accepted[-1][3], []).append(f"{ARMS[gate]}, {stage['kind']}")
    measured = {key: measure(harness, key, test) for key in labels}
    verdicts = decide(test, measured, finals)
    told = (
        "is not written" if agrees is None else f"{('differs from', 'agrees with')[agrees]} the log"
    )
    lines = ["# Part 4: the reviewer writes its own rules", ""]
    done = ", ".join(f"{ARMS[g]} {len(s)} of 6" for g, s in stages.items())
    lines += [f"Stages complete: {done}; run.json {told}.", "", "## Verdicts", ""]
    lines += [
        "On the test pairs, from no rules to an arm's final rules: the mean change per pair "
        "[95% interval] and p, then one unit per setting and kind, with no verdict.",
        "",
    ]
    for name, (verdict, readings) in verdicts.items():
        lines += [f"- **{name}: {verdict}.**", *(f"  - {k}: {fmt(r)}" for k, r in readings.items())]
    shown = {key: found for key, found in measured.items() if found is not None}
    lines += [
        "",
        "## Kinds by measurement",
        "",
        "D per pair, then catches/false alarms at the "
        "same place and false flags per sound report, on the test pairs.",
        "",
    ]
    lines += ["| kind | " + " | ".join(" = ".join(labels[k]) for k in shown) + " |"]
    lines += ["|---" * (len(shown) + 1) + "|"]
    for kind in (*KINDS, "all"):
        lines += [f"| {kind} | " + " | ".join(cell(found, kind) for found in shown.values()) + " |"]
    sizes = [
        "guide" if k == GUIDE else f"{len(k)}, {sum(len(r.split()) for r in k)}" for k in shown
    ]
    lines += ["| rules, words | " + " | ".join(sizes) + " |", ""]
    missing = [" = ".join(labels[k]) for k, found in measured.items() if found is None]
    lines += [f"Not complete: {'; '.join(missing) or 'none'}.", "", "## The rules", ""]
    for gate, done in stages.items():
        lines += [f"{ARMS[gate]}, each candidate with its own gate's counts:", ""]
        for s in done:
            g = s.get("gates", {}).get(gate)
            fate = "no rule"
            if g:
                fate = f"{('dropped', 'accepted')[g['accept']]}, {g['improve']} improve, "
                fate += f"{g['worsen']} worsen, p {g['p']:.4f}: {s['candidate']}"
            lines += [f"- {s['kind']}: {fate}"]
        lines += [""]
    lines += ["## With no verdict", "", "Candidates on which the gates disagree:", ""]
    disagree: dict = {}
    for gate, done in stages.items():
        for s in done:
            if "gates" in s and len({g["accept"] for g in s["gates"].values()}) > 1:
                counts = "; ".join(
                    f"{n} {g['improve']}/{g['worsen']}, p {g['p']:.4f}, "
                    f"{'accepts' if g['accept'] else 'drops'}"
                    for n, g in s["gates"].items()
                )
                disagree.setdefault(f"{s['kind']}: {s['candidate']} ({counts})", []).append(
                    ARMS[gate]
                )
    lines += [f"- {entry}, in the {' and the '.join(arms)}" for entry, arms in disagree.items()]
    none, guided = measured[()], measured[GUIDE]
    lines += ["", "Each arm's final rules against no rules, D per pair on the test pairs:", ""]
    for gate, rules in finals.items():
        if rules is None or none is None or measured.get(rules) is None:
            continue
        gained = mean_d(measured[rules]) - mean_d(none)
        share = "the guide is not complete"
        if guided is not None:
            guide = mean_d(guided) - mean_d(none)
            share = f"{gained / guide:.2f} of the guide's {guide:+.2f}" if guide else "guide 0"
        words = sum(len(r.split()) for r in rules)
        per = (
            f"{gained / len(rules):+.3f} per rule, {gained / words:+.4f} per word" if rules else ""
        )
        lines += [f"- {ARMS[gate]}: {gained:+.2f}, {share}" + (f"; {per}" if per else "") + "."]
    lines += ["", "Each accepted rule's effect on D on the five other kinds, where measured:", ""]
    for gate, stage, before, after in accepted:
        b, a = measured.get(before), measured.get(after)
        if b is not None and a is not None:
            rest = tuple(k for k in KINDS if k != stage["kind"])
            lines += [
                f"- {ARMS[gate]}, {stage['kind']}: {fmt(change(test, b, a, 'difference', rest))}"
            ]
    if none is not None and main.exists():
        old = json.loads(main.read_text())["arms"]["open"]
        rates = [
            (f, sum(getattr(o, f) for o in none) / len(none), old[f]["mean"])
            for f in ("catch", "alarm", "difference", "false_flags")
        ]
        lines += [
            "",
            "No rules on the test pairs against the main run's open reviewer, per pair: "
            + ", ".join(f"{f} {new:.2f} against {was:.2f}" for f, new, was in rates)
            + ".",
        ]
    causal = [p for p in test if p.kind == "causal"]
    forms = {
        f: {p.pair_id for p in causal if scope_form(p) == f} for f in ("strong", "weak", "other")
    }
    lines += ["", "Causal catches by the form of the report's scope link:", ""]
    for key, found in shown.items():
        counts = ", ".join(
            f"{f} {sum(o.catch for o in found if o.pair_id in ids)} of {len(ids)}"
            for f, ids in forms.items()
            if ids
        )
        lines += [f"- {' = '.join(labels[key])}: {counts}"]
    summary = {
        "stages": stages,
        "run_json_agrees": agrees,
        "measured": {" = ".join(labels[k]): found is not None for k, found in measured.items()},
        "verdicts": {name: {"verdict": v, "readings": r} for name, (v, r) in verdicts.items()},
    }
    return "\n".join(lines) + "\n", summary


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

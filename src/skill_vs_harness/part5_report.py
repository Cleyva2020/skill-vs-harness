"""Part 5's report: S1 to S5 and the descriptions registered beside them (PREDICTIONS.md, part 5),
from the part-5 pairs, the part-5 logs, the stored main-run logs and S1's labels alone (no model).

    python -m skill_vs_harness.part5_report --dir results/part5

reads results/part5/pairs.jsonl, results/part5/<model>/log.jsonl for each model of part 5,
results/part5/s1-labels.json if it exists, and the stored runs results/main and
results/claude-*-5-* with their pairs; writes results/part5/summary.json and report.md. A model
whose log is missing or incomplete is reported as not run, and every prediction that needs it is
not decided.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from skill_vs_harness import after
from skill_vs_harness.clashes import clashes, conflicts, on_scored_link
from skill_vs_harness.client import Log, settings_of
from skill_vs_harness.harness import ARMS, COPIES, Harness, outcomes
from skill_vs_harness.report import (
    broken_mapped,
    claim_verdict,
    cost,
    coverage,
    interval,
    md,
    pvalue,
    stats,
    verdict,
)
from skill_vs_harness.run import load_pairs
from skill_vs_harness.scoring import bootstrap

MODELS = {  # part 5's folders and the reviewers each runs
    "qwen3.5-4b": ARMS,
    "claude-haiku-5-5": ARMS,
    "claude-sonnet-5-5": ("open", "guided"),
    "claude-opus-5-5": ("open", "guided"),
}
STORED = {  # the stored main runs of parts 1 and 3, for the table under "Why"
    "qwen3.5-4b": "main",
    "claude-haiku-5-5": "claude-haiku-5-5",
    "claude-sonnet-5-5": "claude-sonnet-5-5",
    "claude-opus-5-5": "claude-opus-5-5",
    "claude-fable-5-2": "claude-fable-5-2",
}
GROUPS = (
    "none of the six forms",
    "one of the three new forms, no old clash",
    "an old clash, not on the planted link",
    "an old clash on the planted link",
)
CATEGORIES = ("A", "B", "C", "D", "E")
S2_LINE, S1_SHARE, S1_LEAST = 0.10, 0.20, 5
CUT_OFF = ("length", "max_tokens")


def group_of(pair) -> str:
    """Which of the four groups of the table under "Why" a stored sound copy falls in."""
    old = clashes(pair)
    if old:
        return GROUPS[3] if on_scored_link(pair, old) else GROUPS[2]
    return GROUPS[1] if conflicts(pair) else GROUPS[0]


def troubled(harness: Harness, arm: str, pair) -> bool:
    """Whether a call the arm needs on either copy was cut off at the reply limit or not parsed."""
    return any(
        r.get("finish_reason") in CUT_OFF or r["status"] == "unparsed"
        for copy in COPIES
        for r in harness.records(arm, pair, copy)
    )


def model_run(folder: Path, pairs: list, arms: tuple) -> dict | None:
    """Each arm's outcomes, troubled pairs and cost on one model's part-5 log; None unless every
    call of every arm is in the log."""
    path = folder / "log.jsonl"
    if not path.exists():
        return None
    log = Log(path)
    harness = Harness(log, settings=settings_of(log))
    done = {arm: outcomes(harness, arm, pairs) for arm in arms}
    if any(o is None for outs in done.values() for o in outs):
        return None
    return {
        "harness": harness,
        "outcomes": done,
        "troubled": {arm: [troubled(harness, arm, p) for p in pairs] for arm in arms},
        "cost": {arm: cost(harness, arm, pairs) for arm in arms},
    }


def rate(values: list[int]) -> dict:
    return {
        "n": len(values),
        "sum": sum(values),
        "mean": sum(values) / len(values),
        "ci": bootstrap(values),
    }


def arm_table(run: dict) -> dict:
    table = {}
    for arm, outs in run["outcomes"].items():
        table[arm] = {
            "catches": sum(o.catch for o in outs),
            "alarms": sum(o.alarm for o in outs),
            "difference": rate([o.difference for o in outs]),
            "troubled": sum(run["troubled"][arm]),
            **run["cost"][arm],
        }
    return table


def contrast(run: dict, a: str, b: str, field: str = "difference") -> dict:
    """a minus b per pair, on all pairs and without the pairs in which a call of either was cut
    off or not parsed."""
    oa, ob = run["outcomes"][a], run["outcomes"][b]
    values = [getattr(x, field) - getattr(y, field) for x, y in zip(oa, ob, strict=True)]
    bad = [x or y for x, y in zip(run["troubled"][a], run["troubled"][b], strict=True)]
    kept = [v for v, t in zip(values, bad, strict=True) if not t]
    return {"all": stats(values), "without": stats(kept) if kept else None, "dropped": sum(bad)}


def decide_s1(opus: dict | None, labels: dict | None, pairs: list) -> dict:
    if opus is None:
        return {"verdict": "Not decided: Opus's open reviewer has not run"}
    units = [p.pair_id for p, o in zip(pairs, opus["outcomes"]["open"], strict=True) if o.alarm]
    if len(units) < S1_LEAST:
        return {"units": len(units), "verdict": "Untestable"}
    if labels is None:
        return {"units": len(units), "verdict": "Not decided: no labels yet"}
    readers = {}
    for reader, given in labels["labels"].items():
        if set(given) != set(units) or not set(given.values()) <= set(CATEGORIES):
            return {
                "units": len(units),
                "verdict": f"Not decided: reader {reader}'s labels do not match the flagged copies",
            }
        split = Counter(given.values())
        readers[reader] = {
            "who": labels["readers"][reader],
            "split": {c: split[c] for c in CATEGORIES},
            "share_a": split["A"] / len(units),
        }
    shares = [r["share_a"] for r in readers.values()]
    if all(s < S1_SHARE for s in shares):
        outcome = "Confirmed"
    elif all(s >= S1_SHARE for s in shares):
        outcome = "Refuted"
    else:
        outcome = "Inconclusive"
    first, second = (labels["labels"][r] for r in sorted(labels["labels"])[:2])
    agree = sum(first[u] == second[u] for u in units) / len(units)
    return {"units": len(units), "readers": readers, "agreement": agree, "verdict": outcome}


def decide_s2(opus: dict | None) -> dict:
    if opus is None:
        return {"verdict": "Not decided: Opus's open reviewer has not run"}
    r = rate([o.alarm for o in opus["outcomes"]["open"]])
    low, high = r["ci"]
    r["verdict"] = "Confirmed" if low > S2_LINE else "Refuted" if high < S2_LINE else "Inconclusive"
    bad = opus["troubled"]["open"]
    kept = [o.alarm for o, t in zip(opus["outcomes"]["open"], bad, strict=True) if not t]
    r["without"] = rate(kept) if kept else None
    return r


def decide_s3(opus: dict | None) -> dict:
    if opus is None:
        return {"verdict": "Not decided: Opus's guided reviewer has not run"}
    outs = opus["outcomes"]["guided"]
    catches, alarms = sum(o.catch for o in outs), sum(o.alarm for o in outs)
    held = alarms <= 2 and catches >= len(outs) - 2  # at 96 pairs: at least 94 catches
    return {"catches": catches, "alarms": alarms, "verdict": "Confirmed" if held else "Refuted"}


def decided(c: dict, rule) -> dict:
    return {
        **c,
        "verdict": rule(c["all"]),
        "verdict_without": rule(c["without"]) if c["without"] else None,
    }


def small_model(run: dict | None) -> dict:
    if run is None:
        return {}
    s4 = decided(contrast(run, "guided", "open"), lambda c: verdict("P1", c))
    beside = {
        "P2": decided(contrast(run, "walk", "guided"), lambda c: verdict("P2", c)),
        "P3": decided(contrast(run, "walk-map", "walk"), lambda c: verdict("P3", c)),
        "P4": decided(contrast(run, "walk", "open", "false_flags"), lambda c: verdict("P4", c)),
    }
    return {"S4": s4, "beside": beside}


def haiku(run: dict | None, pairs: list) -> dict:
    if run is None:
        return {}
    harness = run["harness"]
    share = coverage(harness, pairs)["share"]
    open_sum = sum(o.difference for o in run["outcomes"]["open"])

    def rule(name):
        return lambda c: claim_verdict(name, {**c, "coverage": share, "open_sum": open_sum})

    mapped, _ = broken_mapped(harness, pairs)
    l4 = stats(mapped)
    return {
        "S5": decided(contrast(run, "walk", "guided"), rule("L3")),
        "beside": {
            "L1": decided(contrast(run, "walk-map", "walk"), rule("L1")),
            "L2": decided(contrast(run, "guided", "open"), rule("L2")),
            "L4": {
                "all": l4,
                "without": None,
                "dropped": 0,
                "verdict": rule("L4")(l4),
                "verdict_without": None,
            },
        },
        "coverage": share,
    }


def stored_groups(results: Path) -> dict:
    """The stored open and guided reviewers' false-alarm rates on the four groups of sound
    copies, from the main-run pairs and logs."""
    path = results / "main" / "pairs.jsonl"
    if not path.exists():
        return {"n": {}, "runs": {}}
    pairs = load_pairs(path)
    groups = [group_of(p) for p in pairs]
    table = {"n": {g: groups.count(g) for g in GROUPS}, "runs": {}}
    for model, folder in STORED.items():
        path = results / folder / "log.jsonl"
        if not path.exists():
            continue
        log = Log(path)
        harness = Harness(log, settings=settings_of(log))
        table["runs"][model] = {}
        for arm in ("open", "guided"):
            outs = outcomes(harness, arm, pairs)
            if None in outs:
                continue
            table["runs"][model][arm] = {
                g: sum(o.alarm for o, x in zip(outs, groups, strict=True) if x == g) for g in GROUPS
            }
    return table


def analyse(folder: Path, results: Path) -> dict:
    pairs = load_pairs(folder / "pairs.jsonl")
    runs = {m: model_run(folder / m, pairs, arms) for m, arms in MODELS.items()}
    labels_path = folder / "s1-labels.json"
    labels = json.loads(labels_path.read_text()) if labels_path.exists() else None
    opus = runs["claude-opus-5-5"]
    return {
        "pairs": len(pairs),
        "sound_copies_with_a_form": sum(bool(conflicts(p)) for p in pairs),
        "models": {m: (arm_table(r) if r else None) for m, r in runs.items()},
        "S1": decide_s1(opus, labels, pairs),
        "S2": decide_s2(opus),
        "S2_beside": {
            "part5_open_rates": {
                m: rate([o.alarm for o in r["outcomes"]["open"]])
                for m, r in runs.items()
                if r and m != "claude-opus-5-5"
            },
            "stored": stored_groups(results),
        },
        "S3": decide_s3(opus),
        "small_model": small_model(runs["qwen3.5-4b"]),
        "haiku": haiku(runs["claude-haiku-5-5"], pairs),
    }


def cell(c: dict | None) -> str:
    return f"{interval(c)}, p {pvalue(c['p'])}" if c else "no pairs left"


NO_WITHOUT = {"L4"}  # rests on walk's maps alone, so it has no reading without troubled pairs


def contrast_rows(name: str, label: str, c: dict) -> str:
    if name in NO_WITHOUT:
        return f"{name} | {label} | {cell(c['all'])} | {c['verdict']} | -"
    without = f"{cell(c['without'])}, {c['verdict_without']}" if c["without"] else "no pairs left"
    return (
        f"{name} | {label} | {cell(c['all'])} | {c['verdict']} | {without} "
        f"({c['dropped']} pairs dropped)"
    )


def text(summary: dict) -> str:
    n = summary["pairs"]
    out = [
        "# Part 5: the rerun on sound copies with no unplanned conflict\n",
        f"{n} pairs from `consistent.py`; {summary['sound_copies_with_a_form']} of their sound "
        "copies show any of the six forms of `clashes.conflicts`. Predictions and rules: part 5 of "
        "PREDICTIONS.md. Intervals are 95% percentile bootstrap intervals over pairs.\n",
        "## Reviewers\n",
    ]
    rows = []
    for model, arms in summary["models"].items():
        if not arms:
            rows.append(f"{model} | not run" + " | " * 5)
            continue
        for arm, a in arms.items():
            rows.append(
                f"{model} | {arm} | {a['catches']}/{n} | {a['alarms']}/{n} | "
                f"{interval(a['difference'])} | {a['calls']:.1f} / {a['tokens']:.0f} | "
                f"{a['troubled']}"
            )
    out.append(
        md(
            "Model | Reviewer | Catch | False alarm at the same place | Difference | "
            "Calls / tokens per report | Pairs with a call cut off or not parsed",
            rows,
        )
    )
    s1, s2, s3 = summary["S1"], summary["S2"], summary["S3"]
    out.append("## Predictions\n")
    lines = [f"- **S1. When the copy holds nothing, what does the flag cite?** {s1['verdict']}."]
    if "readers" in s1:
        for reader, r in s1["readers"].items():
            split = ", ".join(f"{c} {k}" for c, k in r["split"].items())
            lines.append(
                f"  Reader {reader} ({r['who']}): {split} of {s1['units']}; share in A "
                f"{r['share_a']:.2f}."
            )
        lines.append(f"  The two readers agree on {s1['agreement']:.2f} of the units.")
    if "mean" in s2:
        without = f"; without troubled pairs {interval(s2['without'])}" if s2["without"] else ""
        lines.append(
            "- **S2. Flagging without instructions does not wait for something to be wrong.** "
            f"Opus's open false-alarm rate {interval(s2)} ({s2['sum']} of {s2['n']}): "
            f"{s2['verdict']}{without}."
        )
    else:
        lines.append(f"- **S2.** {s2['verdict']}.")
    if "catches" in s3:
        lines.append(
            f"- **S3. The guide removes it.** Opus guided: {s3['catches']} catches, "
            f"{s3['alarms']} false alarms: {s3['verdict']}."
        )
    else:
        lines.append(f"- **S3.** {s3['verdict']}.")
    out.append("\n".join(lines) + "\n")
    rows = []
    small, hk = summary["small_model"], summary["haiku"]
    if small:
        rows.append(contrast_rows("S4", "qwen3.5:4b, guided - open (P1's rule)", small["S4"]))
    if hk:
        rows.append(contrast_rows("S5", "claude-haiku-5-5, walk - guided (L3's rule)", hk["S5"]))
    if rows:
        out.append(
            md(
                "Prediction | Compared, per pair | Mean, all pairs | Verdict | Without pairs with "
                "a call cut off or not parsed, and its verdict",
                rows,
            )
        )
    for name in ("S4", "S5"):
        if not (small if name == "S4" else hk):
            out.append(f"{name}: not decided, its model has not run.\n")
    out.append("## Beside the predictions, with no verdict\n")
    beside = summary["S2_beside"]
    stored = beside["stored"]
    rows = [
        f"{model} | {arm} | " + " | ".join(f"{k[g]} of {stored['n'][g]}" for g in GROUPS)
        for model, arms in stored["runs"].items()
        for arm, k in arms.items()
    ]
    out.append(
        "Stored runs of parts 1 and 3: sound copies flagged at the planted link, by group.\n\n"
        + md("Model | Reviewer | " + " | ".join(GROUPS), rows)
    )
    rates = [
        f"{m} | {interval(r)} ({r['sum']} of {r['n']})"
        for m, r in beside["part5_open_rates"].items()
    ]
    if rates:
        out.append("Part 5, open reviewers' false-alarm rate:\n\n" + md("Model | Rate", rates))
    rows = []
    for name, label in (
        ("P2", "walk - guided"),
        ("P3", "walk-map - walk"),
        ("P4", "walk - open, false flags per sound report"),
    ):
        if small:
            rows.append(contrast_rows(name, f"qwen3.5:4b, {label}", small["beside"][name]))
    for name, label in (
        ("L1", "walk-map - walk"),
        ("L2", "guided - open"),
        ("L4", "broken link in the sound copy's map only (+1) or the flawed's (-1)"),
    ):
        if hk:
            rows.append(contrast_rows(name, f"claude-haiku-5-5, {label}", hk["beside"][name]))
    if rows:
        note = f" Haiku's map coverage: {hk['coverage']:.2f}." if hk else ""
        out.append(
            "The registered rules of parts 2 and 3 applied to part 5's pairs, as descriptions."
            f"{note}\n\n"
            + md(
                "Rule | Compared, per pair | Mean, all pairs | Outcome by the rule | Without "
                "pairs with a call cut off or not parsed",
                rows,
            )
        )
    return "\n".join(out)


def after_text(folder: Path) -> str:
    """The section computed after the results that the README quotes (`after.py`): the program
    against the guide and walk's misses by its map for the models that ran it, Haiku's L4 counts,
    and which group changed more in the sound copies, with Opus's open flags. Empty unless the
    models it needs have run."""
    pairs = load_pairs(folder / "pairs.jsonl")
    runs = {m: model_run(folder / m, pairs, arms) for m, arms in MODELS.items()}
    if any(r is None for r in runs.values()):
        return ""
    rows, lines = [], []
    for model in ("qwen3.5-4b", "claude-haiku-5-5"):
        run = runs[model]
        rows += after.against_guide(run["outcomes"], f"{model}, ")
        w = after.walk_by_map(run["harness"], pairs, run["outcomes"]["walk"])
        lines.append(after.walk_by_map_line(w, model))
    _, counts = broken_mapped(runs["claude-haiku-5-5"]["harness"], pairs)
    lines.append(
        f"claude-haiku-5-5, L4's counts: walk's map holds the broken link in the sound copy in "
        f"{counts['sound']} of {len(pairs)} pairs and in the flawed copy in {counts['flawed']}; in "
        f"the sound copy's only in {counts['sound only']}, in the flawed copy's only in "
        f"{counts['flawed only']}."
    )
    opus = [o.alarm for o in runs["claude-opus-5-5"]["outcomes"]["open"]]
    lines.append(after.direction_line(after.direction(pairs, opus), "Opus's open reviewer"))
    return "\n".join(
        [
            after.TITLE,
            "Each reviewer with the program minus the guided reviewer, per pair:\n",
            md(after.AGAINST.format(n=len(pairs)), rows),
            *(line + "\n" for line in lines),
        ]
    )


def strip(summary: dict) -> dict:
    return json.loads(json.dumps(summary, default=lambda o: None))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dir", type=Path, default=Path("results/part5"))
    parser.add_argument("--results", type=Path, default=None, help="the stored runs' folder")
    args = parser.parse_args(argv)
    summary = analyse(args.dir, args.results or args.dir.parent)
    (args.dir / "summary.json").write_text(
        json.dumps(strip(summary), indent=1, sort_keys=True) + "\n"
    )
    extra = after_text(args.dir)
    (args.dir / "report.md").write_text(text(summary) + ("\n" + extra if extra else ""))
    print(f"{args.dir}: S1 {summary['S1']['verdict']}; S2 {summary['S2']['verdict']}")


if __name__ == "__main__":
    main()

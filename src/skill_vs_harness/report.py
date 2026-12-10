"""Every number in the write-up, from the generated pairs and the call log alone (no model).

    python -m skill_vs_harness.report results/main --figures figures

reads results/main/pairs.jsonl and results/main/log.jsonl, and writes summary.json and report.md
next to them and figures/main.png.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from matplotlib.figure import Figure

from skill_vs_harness.client import Log
from skill_vs_harness.harness import ARMS, COPIES, Harness, outcomes
from skill_vs_harness.reports import KINDS, SETTING_NAMES, SIDES
from skill_vs_harness.run import load_pairs
from skill_vs_harness.scoring import bootstrap, contrast, sign_flip_p, summarize

CONTRASTS = (("guided", "open"), ("walk", "guided"), ("walk-map", "walk"))
REGISTERED_RUN = "main"  # the registered predictions are decided on this run only
RULE_CHANGE = "main-052"  # the first main pair finished after the unloading rule changed
STOPS = (
    "The main run was stopped twice by its guards: at 04:47, when the machine's free memory fell "
    "to 29%, and at 04:57, when the server reached 6.1 GB. From then on the model was also "
    "unloaded after every four requests; no request changed (see the note at the end of "
    "PREDICTIONS.md)."
)
PREDICTIONS = {  # name: (expectation, reviewer a, reviewer b, per-pair measure compared as a - b)
    "P1": ("Instructions alone change little", "guided", "open", "difference"),
    "P2": ("The program beats the instructions", "walk", "guided", "difference"),
    "P3": ("Finding the links is where the loss is", "walk-map", "walk", "difference"),
    "P4": ("Pointed questions cost false flags", "walk", "open", "false_flags"),
}
COLORS = {"open": "#E69F00", "guided": "#56B4E9", "walk": "#009E73", "walk-map": "#CC79A7"}
POINT = {"fmt": "o", "ms": 8, "capsize": 3}


def cost(harness: Harness, arm: str, pairs: list) -> dict:
    """Calls and tokens an arm needs per report on its own, and how many of its calls failed to
    parse (they count as calls that raised no flag)."""
    calls, tokens, unparsed = [], [], 0
    for pair in pairs:
        for copy in COPIES:
            records = harness.records(arm, pair, copy)
            calls.append(len(records))
            tokens.append(
                sum(
                    sum(r["usage"].get(k, 0) for k in ("prompt_tokens", "completion_tokens"))
                    for r in records
                )
            )
            unparsed += sum(r["status"] == "unparsed" for r in records)
    n = max(len(calls), 1)
    return {"calls": sum(calls) / n, "tokens": sum(tokens) / n, "unparsed": unparsed}


def coverage(harness: Harness, pairs: list) -> dict:
    """Share of the generator's links that the model's own map contains, and extra links."""
    found, extra, reports = 0, 0, 0
    for pair in pairs:
        planted = {(link.claim, link.evidence) for link in pair.links}
        for copy in COPIES:
            mapped = harness.records("walk", pair, copy)[0]
            links = {(i["claim"], i["evidence"]) for i in mapped["items"] if i["ok"]}
            found, extra, reports = (
                found + len(planted & links),
                extra + len(links - planted),
                reports + 1,
            )
    return {"share": found / max(6 * reports, 1), "extra_per_report": extra / max(reports, 1)}


def breakdown(done: list, field: str, values: tuple) -> dict:
    """Catches and false alarms by kind of link or by edited side: descriptive, with counts."""
    table = {}
    for value in values:
        group = [o for o in done if getattr(o, field) == value]
        table[value] = {
            "n": len(group),
            "catches": sum(o.catch for o in group),
            "alarms": sum(o.alarm for o in group),
        }
    return table


def call_stats(log: Log) -> dict:
    stats: dict = {}
    for r in log.records.values():
        s = stats.setdefault(
            r["op"],
            {
                "calls": 0,
                "unparsed": 0,
                "cut_off": 0,
                "rejected": Counter(),
                "max_prompt_tokens": 0,
            },
        )
        s["calls"] += 1
        s["unparsed"] += r["status"] == "unparsed"
        s["cut_off"] += r["finish_reason"] == "length"
        s["rejected"].update(i["reason"] for i in r["items"] if i["reason"])
        s["max_prompt_tokens"] = max(s["max_prompt_tokens"], r["usage"].get("prompt_tokens", 0))
    return stats


def paired(a: list, b: list, field: str) -> dict:
    """Reviewer a minus reviewer b on one per-pair measure, over the same pairs."""
    values = [getattr(x, field) - getattr(y, field) for x, y in zip(a, b, strict=True)]
    total, n = sum(values), len(values)
    p = sign_flip_p(values)
    return {"n": n, "sum": total, "mean": total / n, "ci": bootstrap(values), "p": p}


def verdict(name: str, c: dict) -> str:
    """The rules registered in part 2 of PREDICTIONS.md. P1: Refuted if p < 0.05, Confirmed if
    the mean is within 0.10 of zero. P2 and P3: Refuted if the mean is at or below 0, Confirmed
    if it is above 0 with p < 0.05. P4: the same, but Confirmed needs the bootstrap interval to
    exclude 0. Anything else is Inconclusive. Means are compared through the integer sum."""
    if name == "P1":
        if c["p"] < 0.05:
            return "Refuted"
        return "Confirmed" if 10 * abs(c["sum"]) <= c["n"] else "Inconclusive"
    if c["sum"] <= 0:
        return "Refuted"
    shown = c["ci"][0] > 0 if name == "P4" else c["p"] < 0.05
    return "Confirmed" if shown else "Inconclusive"


def by_rule(done: dict, keep: list[int], cut: int) -> dict:
    """Each reviewer's difference on the pairs before index `cut` and from it on: a description
    of a run whose unloading rule changed partway, with no verdict."""
    split = {}
    for arm, outcomes_ in done.items():
        sides = {
            "before": [o.difference for o, i in zip(outcomes_, keep, strict=True) if i < cut],
            "after": [o.difference for o, i in zip(outcomes_, keep, strict=True) if i >= cut],
        }
        split[arm] = {s: {"n": len(v), "difference": sum(v) / len(v)} for s, v in sides.items()}
    return split


def analyse(
    pairs: list, log: Log, registered: bool = False, rule_change: str | None = None
) -> dict:
    """A reviewer counts once it has every call for at least one pair; the tables then use only
    the pairs on which every counted reviewer has every call. With `registered`, and all four
    reviewers present, the four predictions are decided too. With `rule_change`, the pair from
    which on the unloading rule was different, each difference is also shown on both sides."""
    harness = Harness(log)  # no completion function: it only reads the log
    per_arm = {arm: outcomes(harness, arm, pairs) for arm in ARMS}
    arms = [a for a in ARMS if any(o is not None for o in per_arm[a])]
    keep = [i for i in range(len(pairs)) if all(per_arm[a][i] is not None for a in arms)]
    summary: dict = {"pairs": len(pairs), "complete": len(keep) if arms else 0}
    summary |= {"arms": {}, "contrasts": {}, "calls": call_stats(log)}
    if not arms or not keep:
        return summary
    done = {arm: [per_arm[arm][i] for i in keep] for arm in arms}
    kept = [pairs[i] for i in keep]
    for arm in arms:
        others = {
            s: [o for o, p in zip(done[arm], kept, strict=True) if p.setting != s]
            for s in SETTING_NAMES
        }
        summary["arms"][arm] = {
            **summarize(done[arm]),
            **cost(harness, arm, kept),
            "by_kind": breakdown(done[arm], "kind", KINDS),
            "by_side": breakdown(done[arm], "side", SIDES),
            "without_setting": {s: summarize(o)["difference"]["mean"] for s, o in others.items()},
        }
    for a, b in CONTRASTS:
        if a in arms and b in arms:
            summary["contrasts"][f"{a} - {b}"] = contrast(done[a], done[b])
    if "walk" in arms:
        summary["map_coverage"] = coverage(harness, kept)
    if registered and arms == list(ARMS):
        summary["verdicts"] = {}
        for name, (_, a, b, field) in PREDICTIONS.items():
            c = paired(done[a], done[b], field)
            summary["verdicts"][name] = {**c, "verdict": verdict(name, c)}
    ids = [p.pair_id for p in pairs]
    cut = ids.index(rule_change) if rule_change in ids else None
    if cut is not None and keep[0] < cut <= keep[-1]:  # complete pairs on both sides
        summary["unloading_rule"] = by_rule(done, keep, cut)
    return summary


TEMPLATE = """# Results

{complete} pairs with every call in the log, of {pairs} planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

{main}
d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

## Paired contrasts of the difference

{contrasts}
{coverage}
{verdicts}{rule}
## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

{breakdown}
## Difference with each setting left out

{settings}
## Calls in the log

{calls}"""
MAIN = (
    "Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound "
    "report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls"
)
CONTRAST = "Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2"
CALLS = (
    "Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Longest prompt"
)
VERDICTS = "Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict"
MEASURES = {"difference": "difference", "false_flags": "false flags per sound report"}


def decided(summary: dict) -> str:
    """The section on the registered predictions, empty for a run that does not decide them."""
    if "verdicts" not in summary:
        return ""
    rows = [
        f"{name}. {PREDICTIONS[name][0]} | {PREDICTIONS[name][1]} - {PREDICTIONS[name][2]}, "
        f"{MEASURES[PREDICTIONS[name][3]]} | {interval(c)} | {pvalue(c['p'])} | {c['verdict']}"
        for name, c in summary["verdicts"].items()
    ]
    intro = "Decided by the rules registered in part 2 of PREDICTIONS.md."
    return f"\n## Registered predictions\n\n{intro}\n\n{md(VERDICTS, rows)}"


def stops(summary: dict) -> str:
    """The stops of the main run, and each difference before and after its change of unloading
    rule: a description added after the run, with no verdict."""
    split = summary.get("unloading_rule")
    if not split:
        return ""
    first = next(iter(split.values()))
    header = (
        f"Reviewer | Difference, {first['before']['n']} pairs finished before | "
        f"Difference, {first['after']['n']} pairs finished after"
    )
    rows = [
        f"{a} | {s['before']['difference']:.2f} | {s['after']['difference']:.2f}"
        for a, s in split.items()
    ]
    intro = f"{STOPS} Each reviewer's difference on the pairs finished before and after it:"
    title = "Stops and the change of unloading rule (descriptive, added after the run, no verdict)"
    return f"\n## {title}\n\n{intro}\n\n{md(header, rows)}"


def interval(s: dict) -> str:
    low, high = s["ci"]
    return f"{s['mean']:.2f} [{low:.2f}, {high:.2f}]"


def pvalue(p: float) -> str:
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def md(header: str, rows: list[str]) -> str:
    """A markdown table from a header and rows written as "a | b | c"."""
    rule = "|" + "---|" * (header.count("|") + 1)
    return "\n".join([f"| {header} |", rule, *(f"| {row} |" for row in rows)]) + "\n"


def tables(summary: dict) -> str:
    arms, n = summary["arms"], summary["complete"]
    main = [
        f"{a} | {s['catches']}/{n} | {s['alarms']}/{n} | {interval(s['difference'])} | "
        f"{s['d_prime']:.2f} | {interval(s['false_flags'])} | {interval(s['clean'])} | "
        f"{s['calls']:.1f} | {s['tokens']:.0f} | {s['unparsed']}"
        for a, s in arms.items()
    ]
    contrasts = [
        f"{name} | {interval(c)} | {pvalue(c['p'])} | "
        + " / ".join(str(c["counts"][str(v)]) for v in range(-2, 3))
        for name, c in summary["contrasts"].items()
    ]
    cover = summary.get("map_coverage")
    coverage = "Map coverage: the walk reviewer has no complete pairs."
    if cover:
        coverage = (
            f"Map coverage (walk): the model's own map contains {cover['share']:.2f} of the "
            f"planted links, with {cover['extra_per_report']:.1f} extra links per report."
        )
    first = next(iter(arms.values()))
    groups = [f"{k} (n={first['by_kind'][k]['n']})" for k in KINDS] + [f"{x} edited" for x in SIDES]
    cells = {a: [*s["by_kind"].values(), *s["by_side"].values()] for a, s in arms.items()}
    by_group = [
        f"{a} | " + " | ".join(f"{c['catches']} / {c['alarms']}" for c in cs)
        for a, cs in cells.items()
    ]
    left_out = [
        f"{a} | " + " | ".join(f"{v:.2f}" for v in s["without_setting"].values())
        for a, s in arms.items()
    ]
    calls = [
        f"{op} | {s['calls']} | {s['unparsed']} | {s['cut_off']} | {dropped(s['rejected'])} | "
        f"{s['max_prompt_tokens']}"
        for op, s in summary["calls"].items()
    ]
    return TEMPLATE.format(
        complete=n,
        pairs=summary["pairs"],
        main=md(MAIN, main),
        contrasts=md(CONTRAST, contrasts),
        coverage=coverage,
        verdicts=decided(summary),
        rule=stops(summary),
        breakdown=md("Reviewer | " + " | ".join(groups), by_group),
        settings=md("Reviewer | " + " | ".join(f"without {s}" for s in SETTING_NAMES), left_out),
        calls=md(CALLS, calls),
    )


def dropped(rejected: dict) -> str:
    return ", ".join(f"{reason} {k}" for reason, k in sorted(rejected.items())) or "none"


def figure(summary: dict, path: Path) -> None:
    fig = Figure(figsize=(5.2, 4.6))
    ax = fig.subplots()
    diagonal = "flags the place equally often\nwhether or not it is flawed"
    ax.plot([0, 1], [0, 1], color="0.6", lw=1, ls="--", label=diagonal)
    for arm, s in summary["arms"].items():
        x, y = s["alarm"], s["catch"]
        xerr = [[x["mean"] - x["ci"][0]], [x["ci"][1] - x["mean"]]]
        yerr = [[y["mean"] - y["ci"][0]], [y["ci"][1] - y["mean"]]]
        ax.errorbar(
            x["mean"], y["mean"], xerr=xerr, yerr=yerr, color=COLORS[arm], label=arm, **POINT
        )
    ax.set(xlim=(-0.02, 1.02), ylim=(-0.02, 1.02), aspect="equal")
    ax.set_xlabel("False alarm at the planted link, sound copy (share of pairs)")
    ax.set_ylabel("Catch at the planted link, flawed copy (share of pairs)")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, metadata={"Software": None})


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", type=Path, nargs="+", help="folders with pairs.jsonl, log.jsonl")
    parser.add_argument("--figures", type=Path, default=Path("figures"))
    args = parser.parse_args(argv)
    for run in args.runs:
        pairs, log = load_pairs(run / "pairs.jsonl"), Log(run / "log.jsonl")
        main_run = run.name == REGISTERED_RUN
        summary = analyse(pairs, log, main_run, RULE_CHANGE if main_run else None)
        (run / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
        if summary["complete"]:
            (run / "report.md").write_text(tables(summary))
            figure(summary, args.figures / f"{run.name}.png")
        print(f"{run}: {summary['complete']} of {summary['pairs']} pairs complete")


if __name__ == "__main__":
    main()

"""Check the design links of all twelve settings with a Claude model's judge before use.

Each setting and design kind can show three links: a strong claim on strong evidence and a weak
claim on weak evidence, which are sound, and a strong claim on weak evidence, which is broken. Each
goes once to the walk reviewers' judge prompt through the runs' client and log; the four original
settings show how often the judge itself errs. Without --send nothing is sent and the table is
rebuilt from the log; with --send the run stops at the first call that returns an error.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import namedtuple
from itertools import product
from pathlib import Path
from types import SimpleNamespace

from skill_vs_harness import prompts
from skill_vs_harness.client import CallError, ClaudeSettings, Log, cli_completion
from skill_vs_harness.harness import Harness
from skill_vs_harness.reports import DESIGN_KINDS, SETTING_NAMES, SETTINGS

NEW = json.loads((Path(__file__).parent / "settings2.json").read_text())
MODEL = "claude-haiku-5-5"
# Evidence, claim, the verdict a link of that form should get, and the form's name.
FORMS = (
    ("strong", "strong", "supported", "strong on strong"),
    ("weak", "weak", "supported", "weak on weak"),
    ("weak", "strong", "not supported", "strong claim on weak evidence"),
)
Row = namedtuple("Row", "setting kind form expected verdict claim evidence")


def checked(harness: Harness) -> list[Row]:
    """One row per setting, design kind and form, with the judge's verdict (None if not called)."""
    rows = []
    every = {**{name: SETTINGS[name] for name in SETTING_NAMES}, **NEW}
    for (name, wording), kind, (ev, cl, expected, label) in product(
        every.items(), DESIGN_KINDS, FORMS
    ):
        link = SimpleNamespace(pair_id=f"{name}-{kind}-{ev}-{cl}")  # the harness needs only an ID
        claim, evidence = wording[kind]["claim"][cl], wording[kind]["evidence"][ev]
        context = {
            "claim": claim,
            "evidence": evidence,
            "claim_id": "claim",
            "evidence_id": "evidence",
        }
        copy = "sound" if expected == "supported" else "flawed"
        record = harness.call("judge", link, copy, prompts.judge_prompt(claim, evidence), context)
        items = record["items"] if record else []
        verdict = items[0]["verdict"] if items else record and "unparsed"
        rows.append(Row(name, kind, label, expected, verdict, claim, evidence))
    return rows


def table(rows: list[Row]) -> str:
    """The verdicts, every unexpected one with its two sentences, and the new weak evidence."""
    lines = ["# The design links of the twelve settings, read by the judge", ""]
    for group, names in (("new", list(NEW)), ("original", list(SETTING_NAMES))):
        mine = [r for r in rows if r.setting in names]
        right = sum(r.verdict == r.expected for r in mine)
        lines.append(f"- {right} of {len(mine)} verdicts as expected on the {group} settings.")
    lines += [
        "",
        "| Setting | Kind | " + " | ".join(f[3] for f in FORMS) + " |",
        "|---|---|---|---|---|",
    ]
    for i in range(0, len(rows), len(FORMS)):
        three = rows[i : i + len(FORMS)]
        cells = [
            r.verdict if r.verdict == r.expected else f"**{r.verdict or 'no call'}**" for r in three
        ]
        lines.append(f"| {three[0].setting} | {three[0].kind} | " + " | ".join(cells) + " |")
    lines += ["", "## Unexpected verdicts", ""]
    for r in (r for r in rows if r.verdict != r.expected):
        lines.append(f"- {r.setting}, {r.kind}, {r.form}: {r.verdict or 'no call'}")
        lines += [f"  - claim: {r.claim}", f"  - evidence: {r.evidence}"]
    lines += ["", "## The weak evidence of each new setting", ""]
    lines += ["| Setting | " + " | ".join(DESIGN_KINDS) + " |", "|---|---|---|---|"]
    for name, wording in NEW.items():
        lines.append(
            f"| {name} | " + " | ".join(wording[k]["evidence"]["weak"] for k in DESIGN_KINDS) + " |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path("results/settings-check"))
    parser.add_argument("--tool", help="path of Claude's command-line tool, for --send")
    parser.add_argument("--send", action="store_true", help="make the missing calls")
    args = parser.parse_args(argv)
    log = Log(args.out / "log.jsonl")
    with tempfile.TemporaryDirectory(prefix="claude-call-") as folder:  # empty, outside the repo
        completion = cli_completion(args.tool, Path(folder)) if args.send else None
        try:
            rows = checked(Harness(log, completion, ClaudeSettings(MODEL)))
        except CallError as error:
            sys.exit(f"stopped at a call that returned an error: {error}")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "table.md").write_text(table(rows))
    right = sum(r.verdict == r.expected for r in rows)
    print(f"{len(rows)} links; {right} verdicts as expected -> {args.out / 'table.md'}")


if __name__ == "__main__":
    main()

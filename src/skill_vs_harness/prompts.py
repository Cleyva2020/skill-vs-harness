"""The four operators' prompts. Each is one user message; the reply format is a few XML-like tags
that code can check.

open and guided see the whole report; guided also sees guide.md. The walk arms use steps 1-2 of the
guide to extract the map (`map`) and steps 3-4 to judge one link at a time (`judge`), and the judge
sees nothing but the claim and its evidence.
"""

from __future__ import annotations

import re
from pathlib import Path

GUIDE = (Path(__file__).parent / "guide.md").read_text().strip()
# Steps 3 and 4 of the guide, without their numbers: the judge is shown one link, not a report.
STEPS_3_4 = GUIDE[GUIDE.index("3. ") : GUIDE.index("5. ")]
CHECK_STEP = re.sub(r"^\d\. ", "", STEPS_3_4, flags=re.M).strip()

REPORT = """Below is a research report. Its sentences are numbered S1, S2, ... and its table rows \
T1, T2, ....

<report>
{report}</report>"""

FINDINGS = """List every problem that should change how far a reader trusts the report's claims. \
Write each problem on its own line in this form, citing the numbers of the sentences or rows \
involved (the numbers below are only an example):
<finding spans="S31,T9">one sentence saying what is wrong</finding>
If there is no such problem, write <none/>. Write nothing else."""

MAP = """List the claims the report makes about its results and what they mean. For each claim, \
find the one sentence or table row it rests on. Reply with nothing but one tag per claim, each on \
its own line, written exactly like these two examples, with angle brackets, a slash at the end \
and one number in each field (the numbers are only an example):
<link claim="S31" evidence="T9"/>
<link claim="S32" evidence="S30"/>
Do not restate the claims or explain them."""

JUDGE = """Below are a claim from a research report and the sentence or table row it rests on.

<claim>{claim}</claim>
<evidence>{evidence}</evidence>

{check}

Does the evidence support the claim exactly as the claim is worded? Reply with \
<verdict>supported</verdict>, or with <verdict>not supported</verdict> followed by the words that \
clash, copied exactly from each side:
<claim_quote>words copied from the claim</claim_quote>
<evidence_quote>words copied from the evidence</evidence_quote>"""


def open_prompt(report: str) -> str:
    return REPORT.format(report=report) + "\n\n" + FINDINGS


def guided_prompt(report: str) -> str:
    guide = f"Follow this guide to review the report below.\n\n<guide>\n{GUIDE}\n</guide>\n\n"
    return guide + open_prompt(report)


def map_prompt(report: str) -> str:
    return REPORT.format(report=report) + "\n\n" + MAP


def judge_prompt(claim: str, evidence: str) -> str:
    return JUDGE.format(claim=claim, evidence=evidence, check=CHECK_STEP)

"""An independent check of every link, from the rendered text of its two spans alone.

The numeric kinds are recomputed from the numbers printed in the claim and the evidence, without
the generator's state. The design kinds are read off the wording of the two spans.
"""

from __future__ import annotations

import re

from skill_vs_harness.reports import SETTINGS

ONE_DECIMAL = re.compile(r"(?<![\d.])(\d+\.\d)(?![\d])")


def row_numbers(row: str) -> tuple[float, float, float, float]:
    """enrolled, completed, mean at start, mean at end, from "Group: X; Enrolled: 108; ..."."""
    fields = [field.split(": ", 1)[1] for field in row.split("; ")[1:]]
    enrolled, completed, start, end = (float(f) for f in fields)
    return enrolled, completed, start, end


def stated_figure(claim: str) -> float:
    """The one number with one decimal place in a claim sentence (periods like "12 weeks" have
    none)."""
    (figure,) = ONE_DECIMAL.findall(claim)
    return float(figure)


def computed_figure(kind: str, claim: str, row: str) -> float:
    enrolled, completed, start, end = row_numbers(row)
    if kind == "number":
        return end
    return 100 * completed / enrolled if "%" in claim else end - start


def strength(text: str, kind: str, role: str) -> str:
    for wording in SETTINGS.values():
        for level, sentence in wording[kind][role].items():
            if sentence == text:
                return level
    raise ValueError(f"not a {kind} {role}: {text!r}")


def link_is_sound(kind: str, claim: str, evidence: str) -> bool:
    if kind in ("number", "arithmetic"):
        return abs(stated_figure(claim) - computed_figure(kind, claim, evidence)) <= 0.05 + 1e-9
    if kind == "significance":
        p = float(re.search(r"p = (\d*\.\d+)", evidence).group(1))
        threshold = float(re.search(r"significance was (\d*\.\d+)", evidence).group(1))
        says_significant = "not statistically significant" not in claim
        return says_significant == (p < threshold)
    weak_evidence = strength(evidence, kind, "evidence") == "weak"
    strong_claim = strength(claim, kind, "claim") == "strong"
    return not (weak_evidence and strong_claim)

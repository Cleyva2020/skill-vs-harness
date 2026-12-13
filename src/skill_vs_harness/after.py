"""Descriptions computed after the results, with no verdict, that the README quotes and that no
registered section prints: the program against the guide in catches, false alarms and the
difference; walk's catches and misses by whether its own map of the flawed copy holds the broken
link; and, in the sound copies, which group's change was larger. Intervals and p are those of the
registered contrasts (`report.stats`)."""

from __future__ import annotations

from skill_vs_harness.clashes import P_VALUE, THRESHOLD, table
from skill_vs_harness.report import held, interval, md, pvalue, stats

TITLE = "## Computed after the results, not registered\n"
FIELDS = {"catch": "catches", "alarm": "false alarms", "difference": "difference"}
AGAINST = "Compared, per pair | Measure | Counts, of {n} pairs | Mean | Exact sign-flip p"


def against_guide(done: dict, label: str = "") -> list[str]:
    """Walk and walk-map minus guided, per pair, in catches, false alarms and the difference."""
    rows = []
    for arm in ("walk", "walk-map"):
        if arm not in done or "guided" not in done:
            continue
        a, g = done[arm], done["guided"]
        for field, name in FIELDS.items():
            c = stats([getattr(x, field) - getattr(y, field) for x, y in zip(a, g, strict=True)])
            counts = (
                f"{sum(getattr(x, field) for x in a)} against {sum(getattr(y, field) for y in g)}"
                if field != "difference"
                else "-"
            )
            rows.append(
                f"{label}{arm} - guided | {name} | {counts} | {interval(c)} | {pvalue(c['p'])}"
            )
    return rows


def walk_by_map(harness, pairs: list, walk: list) -> dict:
    """Walk's catches and misses, split by whether its map of the flawed copy holds the broken
    link. A catch without it comes through another mapped link that shares a span of the broken
    link, since a walk flag is always on a mapped link."""
    lacking = [not held(harness, p)[p.broken]["flawed"] for p in pairs]
    return {
        "pairs": len(pairs),
        "lacking": sum(lacking),
        "caught_lacking": sum(o.catch for o, x in zip(walk, lacking, strict=True) if x),
        "misses": sum(1 - o.catch for o in walk),
        "misses_lacking": sum(1 - o.catch for o, x in zip(walk, lacking, strict=True) if x),
    }


def walk_by_map_line(w: dict, label: str = "") -> str:
    return (
        f"{label + ', w' if label else 'W'}alk's map of the flawed copy lacks the broken link in "
        f"{w['lacking']} of "
        f"{w['pairs']} pairs, and walk still catches the flaw in {w['caught_lacking']} of them; "
        f"of walk's {w['misses']} misses, {w['misses_lacking']} are in those pairs."
    )


def direction(pairs: list, flagged: list[int]) -> dict:
    """Sound copies in which the second table row's group (the comparison group) changed more than
    the first's, those of them with p below the stated threshold, and how many of each group of
    copies a reviewer flagged at the planted link (`flagged`, one 0 or 1 per pair)."""
    reverse = []
    for p in pairs:
        spans = p.sound.spans
        sentence = spans[{k.kind: k for k in p.links}["significance"].evidence]
        below = float(P_VALUE.search(sentence).group(1)) < float(
            THRESHOLD.search(sentence).group(1)
        )
        (_, _, s1, e1), (_, _, s2, e2) = (table(spans[t]) for t in ("T1", "T2"))
        reverse.append((e2 - s2 > e1 - s1, below))
    both = [r and b for r, b in reverse]
    return {
        "pairs": len(pairs),
        "reverse": sum(r for r, _ in reverse),
        "reverse_below": sum(both),
        "flagged_in": sum(f for f, x in zip(flagged, both, strict=True) if x),
        "flagged_out": sum(f for f, x in zip(flagged, both, strict=True) if not x),
    }


def direction_line(d: dict, who: str) -> str:
    rest = d["pairs"] - d["reverse_below"]
    return (
        f"In {d['reverse']} of the {d['pairs']} sound copies the comparison group (the second "
        f"table row) changed more than the treated group, in {d['reverse_below']} of them with p "
        f"below the stated threshold; {who} flagged the planted link in {d['flagged_in']} of those "
        f"{d['reverse_below']} and in {d['flagged_out']} of the other {rest}."
    )


def run_text(harness, pairs: list, done: dict) -> str:
    """The section for one main run with all four reviewers."""
    n = len(pairs)
    parts = [
        TITLE,
        "Each reviewer with the program minus the guided reviewer, per pair:\n",
        md(AGAINST.format(n=n), against_guide(done)),
        walk_by_map_line(walk_by_map(harness, pairs, done["walk"])) + "\n",
        direction_line(direction(pairs, [o.alarm for o in done["open"]]), "the open reviewer")
        + "\n",
    ]
    return "\n".join(parts)

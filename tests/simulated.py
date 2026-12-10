"""Reviewers with set behaviour that answer the harness's prompts the way a model would, so the
whole pipeline (prompts, parsing, code checks, log, scoring) runs where the answer is known."""

from __future__ import annotations

import re

from skill_vs_harness.harness import COPIES

from checker import link_is_sound


def between(tag: str, text: str) -> str:
    return re.search(rf"<{tag}>\n?(.*?)</{tag}>", text, re.S).group(1)


class Simulated:
    """`finds` chooses which links the open and guided reviewers report ("broken" or "all"); `maps`
    chooses how many of the true links the map call returns; `judges` is "exact" (the checker),
    "all" (everything not supported) or "paraphrase" (not supported, with quotes not in the text).
    """

    def __init__(self, pairs, finds="broken", maps=6, judges="exact"):
        self.finds, self.maps, self.judges = finds, maps, judges
        self.reports = {getattr(p, c).text: (p, c) for p in pairs for c in COPIES}
        self.kinds = {}
        for pair in pairs:
            for copy in COPIES:
                spans = getattr(pair, copy).spans
                for link in pair.links:
                    self.kinds[spans[link.claim], spans[link.evidence]] = link.kind
        self.calls = 0

    def reply(self, prompt: str) -> str:
        if "<claim>" in prompt:
            claim, evidence = between("claim", prompt), between("evidence", prompt)
            kind = self.kinds.get((claim, evidence))
            if self.judges == "exact" and kind and link_is_sound(kind, claim, evidence):
                return "<verdict>supported</verdict>"
            if self.judges == "paraphrase":
                return (
                    "<verdict>not supported</verdict><claim_quote>it says one thing</claim_quote>"
                    "<evidence_quote>the row says another</evidence_quote>"
                )
            words = " ".join(claim.split()[:3]), " ".join(evidence.split()[:3])
            return (
                f"<verdict>not supported</verdict>\n<claim_quote>{words[0]}</claim_quote>\n"
                f"<evidence_quote>{words[1]}</evidence_quote>"
            )
        pair, copy = self.reports[between("report", prompt)]
        spans = getattr(pair, copy).spans
        if "<link claim" in prompt:
            return "\n".join(
                f'<link claim="{k.claim}" evidence="{k.evidence}"/>'
                for k in pair.links[: self.maps]
            )
        chosen = [
            k
            for k in pair.links
            if self.finds == "all" or not link_is_sound(k.kind, spans[k.claim], spans[k.evidence])
        ]
        lines = [f'<finding spans="{k.claim}, {k.evidence}">{k.kind}</finding>' for k in chosen]
        return "\n".join(lines) or "<none/>"

    def __call__(self, body: dict) -> dict:
        self.calls += 1
        prompt = body["messages"][0]["content"]
        content = self.reply(prompt)
        usage = {"prompt_tokens": len(prompt) // 4, "completion_tokens": len(content) // 4}
        return {"content": content, "finish_reason": "stop", "usage": usage, "elapsed_s": 0.0}

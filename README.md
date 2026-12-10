# skill-vs-harness

To make a model review a research report well, is it enough to tell it how to review, or does a
program have to walk it through the report one claim at a time? And when it misses a flaw, did it
never look there, or did it look and judge wrong?

Status: the main run is done and its numbers are in `results/main/report.md`. They are being
recomputed independently before the finding is written here.

## How it will be measured

Every test report exists as a sound copy and a flawed copy that differ in one sentence or table
row. Each claim in a report rests on one other sentence or table row, and a claim with its
evidence is a link, so every flaw has an exact location, and a flag at that location in the sound
copy is a false alarm. The reports are generated and their flaws are planted, which makes them far
easier than real flaws (see Kumar below), so the result will be about where a reviewer loses, not
about how many real flaws it would catch.

## Related work

Planted flaws, matched sound and flawed copies, and false positives on clean copies are all
published:

- Zubeldia et al. (2026, arXiv 2611.17052) inject localisable errors into 30 real papers and
  measure each of twelve reviewer systems' detection rate and its false-positive rate per flag on
  clean copies. A structured prompt raised detection (one model on their ML corpus went from 11.1%
  to 51.1%) and raised every model's false-positive rate on that corpus. Their closest comparison
  to this one gives the same operating instructions to an agent as a prompt and to a multi-agent
  pipeline that enforces them, with three model providers and verification tools in the pipeline.
- Ebadian et al. (2026, arXiv 2610.32114) pair 1,858 experiment proposals with minimally edited
  flawed copies and ask models which of the two is sounder. Rating each copy on its own was 4 to
  19 points less accurate than comparing the pair, for each of the eight models tested both ways.
- Tyen et al. (2024, arXiv 2311.08516) show that models are poor at finding the first mistake in a
  reasoning trace but can correct it once told where it is. Asking about one step at a time lowered
  their accuracy on traces with no mistake.
- Kumar (2026, arXiv 2606.15689) reports that the same code-review models score F1 = 0.847 on
  100 synthetic injected bugs, and the best of them F1 = 0.066 on 50 real bug-fix pull requests:
  planted flaws are far easier than real ones.

What this adds: false alarms are counted at the planted location in a matched sound copy, so a
reviewer that flags more of everything scores no better. The same reviewing procedure is given to
one model three ways (not at all, as instructions, as a program), plus the program with the true
list of claims and their evidence, which separates finding the right passages from judging them.

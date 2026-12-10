# skill-vs-harness

To make a model review a research report well, is it enough to tell it how to review, or does a
program have to walk it through the report one claim at a time? And when it misses a flaw, did it
never look there, or did it look and judge wrong?

## Finding

One small model (qwen3.5:4b, run locally) reviewed 96 generated reports, each in a sound and a
flawed copy, in four ways: open (no instructions), guided (written instructions), walk (a program
that has the model list each claim with its evidence, then judge them one at a time) and walk-map
(the same program given the true list). A reviewer's score is the share of flawed copies in which
it flagged the flaw's place, minus the share of sound copies in which it flagged the same place.
Three of the four registered predictions were refuted.

- **The program lost to the instructions**, 0.07 to 0.34 (P2 refuted, p = 0.002).
- **It lost at its first step.** The model's own list held 48% of the planted links. Computed
  after the results: it held the broken link in only 37 of the 96 flawed copies, and most missing
  links were never named at all (at least 506 of 595); tags the code dropped for breaking the
  format, such as two table rows in one field, named at most 89. By kind, it held 68 to 71% of the
  links whose evidence is a table row (number, arithmetic) and 23 to 51% of those whose evidence is
  another sentence (significance 23%, causal 27%, scope and surrogate 51%).
- **Given the true list, the same program scored highest**, 0.45 (P3 confirmed: 0.38 above walk,
  p < 0.0001), but not clearly above the instructions: 0.10 above guided, p = 0.27 (computed after
  the results).
- **The instructions helped a little, by a thin margin.** Guided minus open was 0.19 (p = 0.032),
  so "instructions alone change little" (P1) is refuted as registered; when pairs that show the
  same flaw word for word count once, p is 0.082 (see Limitations). Counting only flags on the
  edited sentence or row gives 0.08 (p = 0.45), but that count also drops right catches, such as
  a flag on the claim when its evidence was the part edited (18 for guided, 11 for open). Both
  readings were computed after the results.
- **Pointed questions did not cost false flags** (P4 refuted): walk raised 2.26 per sound report
  and open 3.28. Most of that gap came with the instructions alone: guided raised 2.50, 0.78 fewer
  than open (p = 0.003), and walk's further 0.24 is not clear (p = 0.25; computed after the
  results). This model almost never called a report sound: sound copies that drew no flag at all
  were 0% for open, 3% for guided, 15% for walk and 3% for walk-map.
- **By kind of flaw** (descriptive, 16 pairs each, though for causal, scope and surrogate links
  these hold only four distinct flaws): the guide's gain came on scope and surrogate links, mostly
  from fewer false alarms (scope 16 catches and 1 false alarm, against open's 16 and 10; surrogate
  15 and 4, against 10 and 10). Given the true list, the program raised no false alarm on number
  and significance links. No reviewer clearly told broken arithmetic links from sound ones.
- **With Claude models the order changed** (part 3 of PREDICTIONS.md; Haiku, Sonnet and Opus on
  the same 96 pairs). Their own lists held 97 to 100% of the planted links, and the program then
  did at least as well as the instructions: walk minus guided was 0.16, 0.03 and 0.00 (L1 and L3
  confirmed for all three; [figure](figures/models.png)). Only Haiku's list left out the broken
  link more often than the same link when sound (25 pairs against 1, L4 confirmed).
- **The instructions still helped, only by cutting false alarms** (L2 confirmed for all three):
  guided caught every flaw that open caught, with 51 false alarms against 94 for Haiku, 6 against
  63 for Sonnet and 0 against 47 for Opus.
- **A false alarm here is a flag at a place the generator made sound.** On two forms of sound link
  a strict reader has a fair objection: a weak surrogate claim adds that the real outcome "was not
  measured", and a strong scope claim names more than its evidence states (Haiku's judge, shown
  the link alone, rejected them in 6 and 4 of 8 sound copies). Opus's open reviewer adds a third:
  the strong causal claim after random assignment, which it flagged in 7 of 8 sound copies.

Every number is in [results/main/report.md](results/main/report.md) and, for each Claude model, in
`results/<model id>/report.md`, rebuilt from the committed call logs by `make reproduce`; the
predictions and their rules are in [PREDICTIONS.md](PREDICTIONS.md).

## Limitations

- One small model and one sample per call: the result is about this model.
- Generated reports with planted flaws are far easier than real ones (see Kumar et al. below).
- A catch is defined by place, not by reason. In main-085 the open reviewer's catch cites the
  edited sentence but argues that the tool had no effect, without noticing that the figure
  disagrees with the table.
- An open or guided finding counts as a flag wherever it points, even when its text calls the
  claim fine (main-030: "so this is supported") or repeats another finding, while a walk flag
  needs the judge's "not supported". By the rule fixed for the Claude models, 4 of open's 639
  findings and 47 of guided's 459 end on an approval; read as no flags, they change no verdict
  (guided's false alarms fall from 47 to 42; computed after the results).
- The guide has one rule for each of the six kinds of flaw planted here, and it says a limitation
  stated openly is not a weakness, which is how the sound copies word their limits. So the
  "instructions" are a checklist written for this test, a best case for the guided reviewer.
- In each setting, the four causal, scope or surrogate pairs show the same flaw word for word, so
  the 96 pairs are not all independent. Counting each such group once, P2, P3 and P4 keep p at or
  below 0.02 and P1's p becomes 0.082, which its rule would call inconclusive (computed after the
  results).
- Most reviewers flagged the causal link of sound copies too (open in 85 of 96, guided 81,
  walk-map 71, walk 50), so on causal links a catch says little. The sound claim, "any difference
  between the two groups can be attributed to" the intervention, may itself read as too strong.
- The pattern that reads findings joins an unclosed finding tag to the next finding's closing tag,
  which mis-reads one guided reply. Read correctly, guided catches 81 of 96 rather than 80, P1 is
  0.20 (p = 0.027) and P2 is -0.28 (p = 0.002), with the same verdicts (computed after the results).
- The rule for unloading the model changed after 51 of the 96 pairs. No request changed, and the
  report gives each reviewer's score before and after.

## How it is measured

Every test report exists as a sound copy and a flawed copy that differ in one sentence or table
row. Each claim in a report rests on one other sentence or table row, and a claim with its
evidence is a link, so every flaw has an exact location, and a flag at that location in the sound
copy is a false alarm. The reports are generated and their flaws are planted, which makes them far
easier than real flaws (see Kumar et al. below), so the result is about where a reviewer loses,
not about how many real flaws it would catch.

## Related work

Planted flaws, matched sound and flawed copies, and false positives on clean copies are all
published:

- Zubeldia et al. (2026, arXiv 2611.17052) inject localisable errors into 30 real papers and
  measure each of twelve reviewer systems' detection rate and its false-positive rate per flag on
  clean copies. A structured prompt raised detection (one provider on their ML corpus went from
  11.1% to 51.1%) and raised every provider's false-positive rate on that corpus; for the Claude
  Code agent it lowered the false-positive rate on both corpora. Their closest comparison to this
  one gives the same operating instructions and verification tools to that agent, as a prompt,
  and to a multi-agent pipeline; the pipeline differs in enforcing the steps and in using three
  model providers.
- Ebadian et al. (2026, arXiv 2610.32114) pair 1,858 experiment proposals with minimally edited
  flawed copies and ask models which of the two is sounder. Rating each copy on its own was 4 to
  19 points less accurate than comparing the pair, for each of the eight models tested both ways.
- Tyen et al. (2024, arXiv 2311.08516) show that models are poor at finding the first mistake in a
  reasoning trace but can correct it once told where it is. Asking about one step at a time lowered
  their accuracy on traces with no mistake.
- Kumar et al. (2026, arXiv 2606.15689) report that the best of five code-review models scores
  F1 = 0.847 on 100 synthetic injected bugs and 0.066 on 50 real bug-fix pull requests: planted
  flaws are far easier than real ones.

What this adds: false alarms are counted at the planted location in a matched sound copy, so a
reviewer that flags more of everything scores no better. The same reviewing procedure is given to
one model three ways (not at all, as instructions, as a program), plus the program with the true
list of claims and their evidence, which separates finding the right passages from judging them.

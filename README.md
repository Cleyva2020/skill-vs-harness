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

- **The program lost at its first step.** Given the true list, it scored 0.45; with the model's
  own list, 0.07 (P3 confirmed: 0.38 [0.23, 0.52] above walk, p < 0.0001). The model's own list
  held 48% of the planted links. Computed after the results: it held the broken link in only 37
  of the 96 flawed copies, and most missing links were never named at all (at least 506 of 595);
  tags the code dropped for breaking the format, such as two table rows in one field, named at
  most 89. By kind, it held 68 to 71% of the links whose evidence is a table row (number,
  arithmetic) and 23 to 51% of those whose evidence is another sentence (significance 23%, causal
  27%, scope and surrogate 51%). Given the true list, the program was not clearly above the
  instructions: 0.10 above guided, p = 0.27 (computed after the results).
- **The program lost to the instructions**, 0.07 to 0.34 (P2 refuted: -0.27 [-0.43, -0.10],
  p = 0.002). Walk differs from guided in more than enforcing the steps: its judge sees only the
  two sentences of a link, its replies are capped at 400 and 300 tokens against 800, and a strict
  parser drops list tags that break the format.
- **The instructions helped a little, by a thin margin.** Guided minus open was 0.19 [0.03, 0.34]
  (p = 0.032), so "instructions alone change little" (P1) is refuted as registered; when pairs
  that show the same flaw word for word count once, p is 0.082, and on the 65 pairs whose sound
  copy shows no clash between spans (see the false-alarm bullet) it is 0.20 with p = 0.059, both
  of which its rule would call inconclusive. The guide has one rule for each of the six kinds of
  flaw planted here and also tells the model to report only claims that their own evidence cannot
  support, so 0.19 measures that whole matched checklist; the arm that would separate the
  checklist from the instruction to report less has not been run. Counting only flags on the
  edited sentence or row gives 0.08 (p = 0.45), but that count also drops right catches, such as
  a flag on the claim when its evidence was the part edited (18 for guided, 11 for open). These
  readings were computed after the results.
- **Pointed questions did not cost false flags** (P4 refuted): walk raised 2.26 per sound report
  and open 3.28. Most of that gap came with the instructions alone: guided raised 2.50, 0.78 fewer
  than open (p = 0.003), and walk's further 0.24 is not clear (p = 0.25; computed after the
  results). Where walk's list of a sound copy kept any link, it raised 2.52, as many as guided
  (computed after the results). This model almost never called a report sound: sound copies that
  drew no flag at all were 0% for open, 3% for guided, 15% for walk and 3% for walk-map, and 10 of
  walk's 14 such copies are copies whose list kept no link, so no question was asked there.
- **By kind of flaw** (descriptive, 16 pairs each, though for causal, scope and surrogate links
  these hold only four distinct flaws): the guide's gain came on scope and surrogate links, mostly
  from fewer false alarms (scope 16 catches and 1 false alarm, against open's 16 and 10; surrogate
  15 and 4, against 10 and 10). Given the true list, the program raised no false alarm on number
  and significance links. No reviewer clearly told broken arithmetic links from sound ones.
- **With Claude models the program was no longer worse than the instructions, but not shown
  better** (L1, L3 confirmed). Walk's own list held 97% of the planted links for Haiku, 98% for
  Sonnet and 100% for Opus and Fable, but the broken link was in the flawed copy's list in 71, 88,
  95 and 96 of the 96 pairs. Walk minus guided was 0.16 [0.00, 0.31] for Haiku (p = 0.077), and
  0.03 [-0.15, 0.19] without the 16 pairs whose clash touches the scored link; 0.03 [-0.03, 0.09]
  for Sonnet; and 0.00 for Opus and Fable, where guided, walk and walk-map all scored 1.00, as they
  did on their 12 pilot pairs, which shows the program no worse than the instructions, not better
  ([figure](figures/models.png)).
- **The flaw itself kept the broken link out of the list** for Haiku (L4, added after its pilot,
  confirmed: the broken link was in the sound copy's list only in 25 pairs and in the flawed
  copy's only in 1, p < 0.0001). For Sonnet, where L4 was expected to hold, it is inconclusive (7
  against 1, p = 0.070); for Opus, as expected, too few pairs differ (1 against 0); for Fable no
  pair differs (0 against 0), which its rule reads as refuted.
- **Guided still beat open, only by cutting false alarms** (L2 confirmed): the open reviewer
  caught all 96 flaws for every Claude model, so only false alarms could differ. They fell from 94
  to 51 for Haiku, 63 to 6 for Sonnet, 47 to 0 for Opus and 40 to 0 for Fable.
- **A false alarm is a flag on a link the generator made sound**, yet walk-map's judge rejected the
  weak surrogate claim in 6 of 8 for Haiku and 0 for Sonnet, and the strong scope claim in 4 and 2;
  for Opus and Fable it rejected no sound link.
  And because the generator draws the p-value, the start means and the changes independently, 31
  of the 96 sound copies show a clash between spans that a careful reader could fairly raise (22
  attribute any difference to the intervention beside p at or above 0.05, 9 are randomised with
  start means 10 or more points apart, 8 give p at or above 0.05 beside changes 10 or more points
  apart). In 16 the clash touches the scored link. The reviewers that read the whole report paid
  for it there: guided raised a false alarm at the scored link on 11 of those 16 for the small
  model and 14 for Haiku, against 36 and 37 of the other 80, while walk, whose judge sees two
  sentences, raised 7 and 1, against 32 and 15; guided raised none for Opus or Fable. Without the
  31 pairs, or without the 16, every verdict stands except P1 on the 65 clash-free pairs (above),
  and Haiku's walk minus guided falls from 0.16 to 0.09 and 0.03 (computed after the results; each
  run's report, "Clashes between spans in the sound copies").
- **Part 4: the small model wrote its own rules** from a log of where it caught, missed or raised a
  false alarm, one kind of flaw at a time, and a gate on other pairs kept a rule only if it helped
  there. Of two arms, one gated on the score and one on false alarms alone, each kept one rule, the
  same rule on number links. On the test pairs, whose settings no rule had seen, from no rules to
  the final rules: R1 (the reviewer learns from its own log) is inconclusive, +0.08 [-0.02, +0.18],
  p = 0.1621; R2 (what it learns is restraint) is confirmed, false alarms -0.25 [-0.32, -0.17]
  against catches -0.17 [-0.24, -0.09]; R3 (text holds the judgment lessons only) is refuted,
  +0.15 [+0.03, +0.26] (p = 0.0255) on the other four kinds against -0.06 [-0.25, +0.14] on scope
  and surrogate; R4 is untestable, because the false-alarm arm kept the same rules as the other.
  Computed after the results: with the final rules, 29 sound and 18 flawed test copies were cut off
  at the reply limit of 800 tokens (14 and 7 with no rules), and 16 of those 29 sound copies cannot
  be parsed, so they count as no false alarm. Without every pair that has a cut-off copy (156 of
  216 kept) no verdict changes; without only those whose cut-off copy cannot be parsed (196 kept)
  R3 reads inconclusive. The registered verdicts stand.

Every number is in [results/main/report.md](results/main/report.md) and, for each Claude model, in
`results/<model id>/report.md`, and for part 4 in
[results/part4/report.md](results/part4/report.md), rebuilt from the committed call logs by
`make reproduce`; the predictions and their rules are in [PREDICTIONS.md](PREDICTIONS.md).
`make recount` recomputes the numbers behind P1 to P4, L1 to L4, R1 to R4 and part 5's
predictions for the models that have run, and each run's main table, from the raw call logs with
`scripts/recount.py`, which imports nothing from the package, and exits with an error if any
differs from the stored `summary.json`; it does not cover the settings check, part 4's proposal
prompts, the descriptions added after the results that no note registers, or the figures.

## Data and licenses

The code is under the MIT License (see `LICENSE`). The test reports, each pair's sound and flawed
copy, are generated by the repository's own code from fixed seeds, which PREDICTIONS.md records;
no dataset is included or downloaded.

`results/` holds model outputs, kept as the record of the runs:
- `qwen3.5:4b`, run locally on an Ollama server (version 0.40.21 when the first request was sent,
  [results/model.txt](results/model.txt)): the pilots (`results/pilot-f*`, `results/pilot2-f*`),
  the main run (`results/main`), part 4 (`results/part4*`) and part 5 (`results/part5/qwen3.5-4b`);
- `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5` and `claude-fable-5-2`, called
  through the Claude command-line tool (Claude Code 2.1.337, as each call's log record shows) at
  its lowest effort and default sampling: their pilots and main runs (`results/claude-*`), and,
  for `claude-haiku-5-5`, the settings check (`results/settings-check`).

The terms that apply to these models and their outputs are set by their providers and are not
restated here; anyone reusing the logs should check each provider's current terms.

## Reproduce

Needs Python 3.12 or later, `make` and a git checkout (part 4's and part 5's reports are rebuilt
only when git lists them as committed). From a fresh clone:

```bash
python3 -m venv .venv && .venv/bin/pip install -c constraints.txt -e ".[dev]"
make test        # lint and tests, about 30 s
make reproduce   # every report, summary and figure from the committed pairs and call logs
make recount     # the registered numbers again, from a second implementation
make run         # checks the main run's plan against its log: 0 calls missing; sends nothing
```

None of these calls a model or needs a model server; only the `send-` targets, and
`check-settings` with `TOOL` set, do. `constraints.txt` pins exact versions; with them
`make reproduce` rebuilds the committed reports and figures byte for byte. `make run DIR=<folder>`
checks another run; for a Claude model's run add `MODEL=<model id>`. To use another interpreter,
pass it to make: `make test PY=python`.

## Limitations

- One sample per call, and five models. The small model, qwen3.5:4b, is the main subject (parts 1,
  2 and 4). Four Claude models (Haiku, Sonnet, Opus and Fable) reviewed the same 96 main pairs
  after the same 12 pilot pairs (part 3), at the command-line tool's lowest effort and default
  sampling; part 4 ran on the small model only. The results are about these models at these
  settings, not about other models, sizes or effort levels.
- Generated reports with planted flaws are probably far easier than real ones. The evidence for
  that is an analogy from code review (Kumar et al. below), not a measurement on reports.
- A catch is defined by place, not by reason. In main-085 the open reviewer's catch cites the
  edited sentence but argues that the tool had no effect, without noticing that the figure
  disagrees with the table.
- An open or guided finding counts as a flag wherever it points, even when its text calls the
  claim fine (main-030: "so this is supported") or repeats another finding, while a walk flag
  needs the judge's "not supported". By the rule fixed for the Claude models, 4 of open's 639
  findings and 47 of guided's 459 end on an approval; read as no flags, they change no verdict
  (guided's false alarms fall from 47 to 42; computed after the results).
- The guide was written after the generator, by the same author. Its step 3 has one rule for each
  of the six kinds of flaw planted here, step 4 says a limitation stated openly is not a weakness,
  which is how the sound copies word their limits, and step 5 says to report only claims that
  their own evidence contradicts or cannot support. So the "instructions" are a checklist written
  for this test, a best case for the guided reviewer, and guided minus open cannot say whether the
  checklist or the instruction to report less did the work. Walk and walk-map's judge gets steps 3
  and 4 too.
- Walk differs from guided in more than enforcing the steps, so walk minus guided measures the
  whole program: its judge sees the two sentences of one link and not the report; it gets steps 3
  and 4 of the guide but not 5 and 6; a "not supported" verdict counts only if it quotes both
  sentences exactly (without that rule walk would catch 52 with 44 false alarms, against 46 and
  39); the list step drops tags that break the format (330 for the small model); the small model's
  replies are capped at 400 tokens for the list and 300 for each verdict, against 800 for guided;
  and walk makes 5.3 calls per report against one.
- Every link of a sound copy is sound by the instrument's definition, a claim checked against its
  one evidence sentence or row, but 31 of the 96 sound copies show a clash between other spans, 16
  of them on the scored link (see Finding). The independent checker in `tests/checker.py`
  recomputes number and arithmetic links from their two spans on its own, but for the design kinds
  it looks each sentence up in the generator's own strong and weak wordings, and it checks each
  link alone, so it can see neither a contestable wording nor a clash between spans.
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
- The client sets temperature 0.7 and top_p 0.95 and leaves the model's other sampling settings to
  the server, whose recorded defaults for this model include presence_penalty 1.5 and top_k 20
  ([results/model.txt](results/model.txt)); whether they apply to these requests was not checked.
- The rule for unloading the model changed after 51 of the 96 pairs. No request changed, and the
  report gives each reviewer's score before and after.

## How it is measured

Every test report exists as a sound copy and a flawed copy that differ in one sentence or table
row. Each claim in a report rests on one other sentence or table row, and a claim with its
evidence is a link, so every flaw has an exact location, and a flag at that location in the sound
copy is a false alarm. In the sound copy every link is sound by this definition, though 31 of the
96 sound copies show a clash between spans outside one link (see Limitations). The reports are
generated and their flaws are planted, which probably makes them far easier than real flaws (an
analogy from code review, see Kumar et al. below), so the result is about where a reviewer loses,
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
  F1 = 0.847 on 100 synthetic injected bugs and 0.066 on 50 real bug-fix pull requests: in code
  review, planted flaws are far easier than real ones.

What this adds: false alarms are counted at the planted location in a matched sound copy, so a
reviewer that flags more of everything scores no better. The same reviewing procedure is given to
one model three ways (not at all, as instructions, as a program), plus the program with the true
list of claims and their evidence, which separates finding the right passages from judging them.

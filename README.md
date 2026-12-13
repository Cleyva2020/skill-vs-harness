# skill-vs-harness

**Abstract.** To make a model review a research report well, is it enough to give it written
instructions, or must a program walk it through the report one claim at a time? Each generated
report comes as a sound and a flawed copy that differ in one planted sentence or table row. A
reviewer's score is the share of flawed copies it flags at the flaw's place minus the share of sound
copies it flags there (false alarms). Four reviewers: open (no instructions), guided (a 196-word
guide), walk (a program that has the model list each claim with its evidence, then judge each) and
walk-map (the program given the true list). With no instructions the reviewers' main error was the
false alarm, not the miss. On the 96 pairs of part 5, whose sound copies were built to hold no
inconsistency, claude-opus-5-5, claude-sonnet-5-5 and claude-haiku-5-5 caught every flaw with and
without the guide; without it they flagged 29, 49 and 94 of the sound copies, and with it 1, 0 and
46. For a small local model (qwen3.5:4b) on the same pairs the guide cut false alarms from 68 to 52,
and its gain in score was inconclusive (+0.16 [0.00, 0.31]). The program judges only the claims on
its list. In the main run, on 96 other pairs, the small model's own list held 48% of the true links,
and walk scored 0.07 [-0.05, 0.20], below guided's 0.34 [0.22, 0.47] (the registered prediction that
the program would win was refuted), and 0.45 [0.33, 0.56] given the true list. Read together, and
not as a registered test: this guide was enough for the strongest models, and for a weaker one the
program was only as good as its list of claims. These are results for one guide, which has a rule
for each planted kind of flaw, one program and one family of generated reports.

## Finding

With no instructions, the reviewers' main error was the false alarm, not the miss, and what removed
it depended on the model. That sentence is a reading of the pattern across the runs, not a
registered test; the registered results it rests on are in the bullets below. Reading the whole
report with no instructions, every Claude model caught all 96 planted flaws and flagged the same
place in many sound copies: 94 for claude-haiku-5-5, 63 for claude-sonnet-5-5, 47 for
claude-opus-5-5 and 40 for claude-fable-5-2 in the main run, and 94, 49 and 29 for the first three
in part 5, whose sound copies were built to hold no inconsistency. The small model, qwen3.5:4b,
caught 82 and 83 (main run, then part 5, as for every such pair below) and raised 67 and 68 false
alarms. The guide lowered false alarms and left catches almost where they were (the small model's
fell to 80 and 82; every Claude model's stayed at 96). It removed nearly all of the false alarms for
Opus, Fable and Sonnet, about half for Haiku and a quarter to a third for the small model: to 0 and
1 for Opus, 0 for Fable (main run only), 6 and 0 for Sonnet, 51 and 46 for Haiku, and 47 and 52 for
the small model, whose gain in score was thin in the main run (+0.19 [0.03, 0.34], p = 0.032) and
inconclusive in part 5 (+0.16 [0.00, 0.31]).

The program judges one claim and its evidence at a time, and only the claims on its list. For Haiku
it raised fewer false alarms than the guide (16 and 18 against 51 and 46) but caught fewer flaws (76
and 77 against 96), mostly in pairs whose own list of the flawed copy lacked the broken link (15 of
its 20 misses in the main run and 17 of its 19 in part 5; computed after the results), a link the
flaw itself tended to keep out of the list (L4 confirmed in the main run). For the small model,
whose list held about half of the planted links in the main run, it raised 39 and 39 false alarms
against the guide's 47 and 52, a difference that is not clear (p = 0.27 and 0.060, computed after
the results), caught 46 and 49 flaws where guided caught 80 and 82, and scored below the guide (P2
refuted in the main run; its rule applied to part 5 as a description gives the same). In the main
run, given the true list, the small model's score rose from 0.07 [-0.05, 0.20] to 0.45 [0.33, 0.56]
(P3 confirmed) and Haiku's from 0.62 [0.51, 0.74] to 0.81 [0.73, 0.89] (walk-map minus walk 0.19
[0.11, 0.27], p < 0.0001). Against the guide, the program with the true list was not clearly
different for the small model in the main run (+0.10 [-0.06, 0.27]) and higher in part 5 (+0.21
[0.04, 0.38]), and higher for Haiku in both (0.81 [0.73, 0.89] and 0.79 [0.71, 0.86] against 0.47
[0.36, 0.56] and 0.52 [0.42, 0.62]; walk-map minus guided +0.34 [0.21, 0.48] and +0.27 [0.15,
0.39]); none of these comparisons with the true list was registered; all were computed after the
results, several at once and with no correction for their number. For Sonnet, Opus and Fable the
guide alone scored 0.94 [0.89, 0.98] (Sonnet, main run) to 1.00, and the program, run on them in the
main run only, was not shown better.

So "instructions or a program" has no single answer here. Read the same way, not as a registered
test: this guide, which has a rule for each planted kind of flaw, was enough for the strongest
models; for Haiku the program cut false alarms further than the guide did, at a cost in catches; and
for either weaker model the program was only as good as its list of claims. A review prompt, a guide
and a program's questions are all text placed in front of a model that shifts what it says. By
construction, the guide changes the request and leaves the whole report in front of the model, and
the program changes what is in front of it at each judgment: one claim and its evidence. These runs
measure such shifts from the replies alone, and nothing here is a claim about mechanism.

In the main run (parts 1 and 2 of PREDICTIONS.md), one small model (qwen3.5:4b, run locally,
thinking off) reviewed 96 generated reports, each in a sound and a flawed copy, in four ways: open
(no instructions), guided (written instructions), walk (a program that has the model list each
claim with its evidence, a link, then judge them one at a time; the reports call this list the
map) and walk-map (the same program given the true list). A reviewer's score is the share of
flawed copies in which it flagged the flaw's place (either span of the broken link, a span being
one sentence or table row), minus the share of sound copies in which it flagged the same place.
Three of the four registered predictions (P1 to P4) were refuted.

- **For the small model, the program lost at its first step.** Given the true list, it scored 0.45
  [0.33, 0.56]; with the model's own list, 0.07 [-0.05, 0.20] (P3, "finding the links is where the
  loss is", confirmed: 0.38 [0.23, 0.52] above walk, p < 0.0001). The model's own list held 48% of
  the planted links. Computed after the results: it held the broken link in only 37 of the 96 flawed
  copies, and most missing links were never named at all (at least 506 of 595); list entries (tags)
  the code dropped for breaking the format, such as two table rows in one field, named at most 89.
  By kind, it held 68 to 71% of the links whose evidence is a table row (number, arithmetic) and 23
  to 51% of those whose evidence is another sentence (significance 23%, causal 27%, scope and
  surrogate 51%). Given the true list, the program was not clearly above the instructions: 0.10
  [-0.06, 0.27] above guided, p = 0.27 (computed after the results).
- **For the small model, the program lost to the instructions**, 0.07 to 0.34 (P2, "the program
  beats the instructions", refuted: -0.27 [-0.43, -0.10], p = 0.002). Walk differs from guided in
  more than enforcing the steps: its judge sees only the two sentences of a link, its replies are
  capped at 400 and 300 tokens against 800, and a strict parser drops list tags that break the
  format.
- **In the main run the instructions helped the small model a little, by a thin margin.** Guided
  minus open was 0.19 [0.03, 0.34] (p = 0.032), so "instructions alone change little" (P1) is
  refuted as registered; when pairs that show the same flaw word for word count once, p is 0.082,
  and on the 65 pairs whose sound copy shows no clash between spans (two spans that disagree; see
  the false-alarm bullet) it is 0.20 with p = 0.059, both of which its rule would call inconclusive.
  The guide has one rule for each of the six kinds of flaw planted here and also tells the model to
  report only claims that their own evidence cannot support, so 0.19 measures that whole matched
  checklist; the arm that would separate the checklist from the instruction to report less has not
  been run. Counting only flags on the edited sentence or row gives 0.08 (p = 0.45), but that count
  also drops right catches, such as a flag on the claim when its evidence was the part edited (18
  for guided, 11 for open). These readings were computed after the results.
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
- **With Claude models the program was not worse than the instructions by L3's margin, but not
  shown better** (L1, "a larger model builds the map", and L3, "once the model builds the map, the
  program is no worse than the guide", confirmed for each). In part 3, four Claude models
  (claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5 and claude-fable-5-2) reviewed the same 96
  main-run pairs. Walk's own list held 97% of the planted links for Haiku, 98% for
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
  pair differs (0 against 0), which its rule reads as refuted. Computed after the results: in 10
  of the 25 Haiku main-run pairs whose flawed-copy list lacked the broken link, walk still caught
  the flaw through another listed link that shares a span.
- **Guided still beat open, only by cutting false alarms** (L2, "the guide still helps, and it
  helps through false alarms", confirmed): in the main run the open reviewer caught all 96 flaws
  for every Claude model, so only false alarms could differ. They fell from 94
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

## Part 5: sound copies with nothing planted wrong

Some flags counted as false alarms in parts 1 to 3 named a real clash between spans of the sound
copy, so part of the false-alarm rate was the instrument's fault. Part 5 reran the reviewers on 96
new pairs from a second generator, `consistent.py`, whose sound copies show none of six registered
forms of inconsistency (0 of 96 by `clashes.conflicts`), with the same kinds of link, settings,
prompts and scoring. qwen3.5:4b (thinking off, reply limits as in part 1) and claude-haiku-5-5 ran
all four reviewers; claude-sonnet-5-5 and claude-opus-5-5 ran open and guided only. The Claude
models were called at the command-line tool's lowest effort and default sampling, with no reply
limit. Five predictions, S1 to S5, were registered before the first request; every call is in the
log, and no reply was cut off or failed to parse for any Claude model
([results/part5/report.md](results/part5/report.md)).

- **S2 confirmed: without instructions, claude-opus-5-5 still flagged sound copies.** Its open
  reviewer flagged the planted link in 29 of the 96 sound copies, 0.30 [0.21, 0.40]; the interval
  lies wholly above the registered line of 0.10. Of the two forecasts written before the run, 0.31
  is nearer the estimate than 0.18. It caught all 96 flaws.
- **S1 confirmed: two model readers put none of those 29 flags in category A (a real inconsistency
  between spans).** Two model sessions (claude-opus-5-5 and claude-sonnet-5-5), each given only the
  registered rubric, the copy and the reply, put 0 of the 29 in A. Their splits over the other
  categories were B (a limitation the copy states) 7 and 4, C (a standard the copy does not claim,
  such as adjusting for a chance imbalance) 14 and 16, D (a misreading) 2 and 3, and E (anything
  else) 6 and 6; they agree on 24 of the 29. An earlier pair of readers, sessions of the same two
  models given one instruction more than the registration allows, also put 0 in A
  ([results/part5/s1-readers.md](results/part5/s1-readers.md); see Limitations).
- **S3 confirmed: the guide removed nearly all of them.** claude-opus-5-5's guided reviewer raised
  1 false alarm in 96 sound copies and caught all 96 flaws; its score was 0.99 [0.97, 1.00],
  against 0.70 [0.60, 0.79] for open.
- **The other Claude models, with no verdict:** open flagged the planted link in 94 of 96 sound
  copies for claude-haiku-5-5 (false-alarm rate 0.98 [0.95, 1.00]) and in 49 for claude-sonnet-5-5
  (0.51 [0.41, 0.61]); with the guide, in 46 for Haiku and in none for Sonnet. Every Claude open and
  guided reviewer caught all 96 flaws.
- **S4 inconclusive: for the small model the guide did not clearly differ from no instructions.**
  Guided minus open was +0.16 [0.00, 0.31] (p = 0.0673), so P1's registered rule, applied again,
  reads inconclusive. Without the 16 pairs in which a reply of either reviewer was cut off at the
  800-token limit or could not be parsed, it is +0.21 [0.05, 0.36] (p = 0.0209), which the same
  rule would call refuted, so the verdict depends on how those replies are read. As in the main
  run, the guide did not raise catches (82 against 83 of 96) and lowered false alarms (52 against
  68).
- **For the small model the program again depended on its list** (P2 and P3's rules applied as
  descriptions, with no verdict): walk scored 0.10 [-0.04, 0.25] and walk-map 0.52 [0.41, 0.64];
  walk-map minus walk was +0.42 [0.27, 0.57] (p < 0.0001) and walk minus guided -0.21 [-0.41,
  -0.01] (p = 0.049). Computed after the results: walk-map minus guided was +0.21 [0.04, 0.38]
  (p = 0.024), where in the main run it was +0.10 [-0.06, 0.27] (p = 0.27).
- **S5 confirmed: for claude-haiku-5-5 the program did not fall below the guide by the registered
  margin.** Walk minus guided was +0.09 [-0.05, 0.24] (p = 0.27); L3's registered rule asks for a
  mean of at least -0.10 and an interval's lower end above -0.27. It did not clearly differ from
  guided. Walk raised fewer false alarms than guided (18 against 46) but caught fewer flaws (77
  against 96): the broken link was in the list of the sound copy in 95 pairs and of the flawed copy
  in 69, and in no pair the other way round (L4's rule, as a description: +0.27 [0.19, 0.36], p <
  0.0001). Given the true list, walk-map scored 0.79 [0.71, 0.86], 0.18 [0.09, 0.26] above walk
  (L1's rule, as a description).

Every number is in [results/main/report.md](results/main/report.md) and, for each Claude model, in
`results/<model id>/report.md`, and for part 4 in
[results/part4/report.md](results/part4/report.md), and for part 5 in
[results/part5/report.md](results/part5/report.md), rebuilt from the committed call logs (and, for
S1, the readers' labels in `results/part5/s1-labels.json`) by `make reproduce`; numbers computed
after the results that no registered section prints are in the last section of the main runs' and
part 5's reports, "Computed after the results, not registered", and only the hand reading of nine
replies in the Limitations comes from no code. The predictions and their rules are in
[PREDICTIONS.md](PREDICTIONS.md). `make recount` recomputes the numbers behind P1 to P4, L1 to L4,
R1 to R4 and S1 to S5, and each run's main table, from the raw call logs with `scripts/recount.py`,
which imports nothing from the package, and exits with an error if any differs from the stored
`summary.json`; it does not cover the settings check, part 4's proposal prompts, the descriptions
added after the results that no note registers, S1's split over B to E and the readers' agreement,
or the figures.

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
  its lowest effort and default sampling: their pilots and main runs (`results/claude-*`), part 5
  for all but `claude-fable-5-2` (`results/part5/claude-*`), and, for `claude-haiku-5-5`, the
  settings check (`results/settings-check`);
- the labels of S1's readers, two model sessions each (`results/part5/s1-labels.json`,
  `results/part5/s1-first-pair.json`).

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
  sampling; part 4 ran on the small model only; part 5 ran the small model, Haiku, Sonnet and Opus
  on new pairs. The results are about these models at these settings, not about other models,
  sizes or effort levels.
- One guide and one program. A result for "instructions" or "a program" is a result for these two
  artifacts: the 196-word guide in `src/skill_vs_harness/guide.md` and the walk program with its
  prompts. Other instructions or other tools could change any comparison here.
- The headline contrast rests partly on comparisons that were not established. For the small model,
  guided minus open was refuted as "changes little" by a thin margin in the main run (p = 0.032)
  and inconclusive in part 5 (S4: +0.16 [0.00, 0.31], p = 0.0673), where it crosses to refuted
  when pairs with a cut-off or unparsed reply are dropped. Walk-map's margin over guided was not
  established in the main run (+0.10 [-0.06, 0.27], p = 0.27). That the guide supplies a standard
  and the program supplies attention is a reading of the pattern, not a registered test.
- S1's reading departs from the registration in one respect. A first pair of model sessions
  (claude-opus-5-5 and claude-sonnet-5-5) read the 29 flagged copies with one extra instruction ("Be
  strict about A", quoted in [results/part5/s1-readers.md](results/part5/s1-readers.md)); the choice
  of a second pair, given only the registered material, as the reading S1 is decided on was made
  after the first pair's labels had been seen and before the second pair's existed. Both pairs put 0
  of 29 in A, so the verdict is the same under either; they split the rest differently (the first
  pair agreed on 19 of 29). The readers are model sessions, one of them of the same model as the
  reviewer read.
- The rubric of S1 has no category for a true but unstated point. Computed after the results: part
  5's generator draws the sign of the gap between the two groups' changes at random, so in 32 of
  its 96 sound copies the comparison group improved more than the treated group with p below 0.05
  (for example 14.1 against 7.5 points, p = 0.002), and no sentence of the copy says which way the
  difference went. claude-opus-5-5's open reviewer flagged the planted link in 9 of those 32 and in
  20 of the other 64, so the property did not raise its rate; but in all 9 its findings point out
  that the result goes against the intervention (a hand reading of the replies), and the readers
  filed those 9 under C, D or E, never A. So some flags counted as false alarms in S2 name a fair
  point about how the result is presented, which the rubric's categories do not separate out. In
  the main run's sound copies the comparison group improved more in 52 of 96, with p below 0.05 in
  28.
- Part 5's flawed copies are not like part 1's: in 14 of 96 the edit also creates one of the six
  forms on the planted link, which points at the flaw, so catches are not compared across the two
  generators.
- Generated reports with planted flaws are probably far easier than real ones. The evidence for
  that is an analogy from code review (Kumar et al. below), not a measurement on reports.
- A catch is defined by place, not by reason. In main-085 the catch of the small model's open
  reviewer cites the edited sentence but argues that the tool had no effect, without noticing that
  the figure disagrees with the table.
- An open or guided finding counts as a flag wherever it points, even when its text calls the
  claim fine (main-030: "so this is supported") or repeats another finding, while a walk flag
  needs the judge's "not supported". By the rule fixed for the Claude models, 4 of the small model's
  639 open findings and 47 of its 459 guided findings end on an approval; read as no flags, they
  change no verdict (guided's false alarms fall from 47 to 42; computed after the results).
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
  sentences exactly (without that rule the small model's walk would catch 52 with 44 false alarms,
  against 46 and 39); the list step drops tags that break the format (330 for the small model); the
  small model's replies are capped at 400 tokens for the list and 300 for each verdict, against 800
  for guided; and for the small model walk makes 5.3 calls per report against one.
- Every link of a sound copy is sound by the instrument's definition, a claim checked against its
  one evidence sentence or row, but 31 of the main run's 96 sound copies show a clash between other
  spans, 16 of them on the scored link (see Finding). The independent checker in `tests/checker.py`
  recomputes number and arithmetic links from their two spans on its own, but for the design kinds
  it looks each sentence up in the generator's own strong and weak wordings, and it checks each link
  alone, so it can see neither a contestable wording nor a clash between spans.
- In each setting, the four causal, scope or surrogate pairs show the same flaw word for word, so
  the 96 pairs are not all independent. Counting each such group once, P2, P3 and P4 keep p at or
  below 0.02 and P1's p becomes 0.082, which its rule would call inconclusive (computed after the
  results).
- Most of the small model's reviewers flagged the causal link of sound copies too (open in 85 of 96,
  guided 81, walk-map 71, walk 50), so on causal links a catch says little. The sound claim, "any
  difference between the two groups can be attributed to" the intervention, may itself read as too
  strong.
- The pattern that reads findings joins an unclosed finding tag to the next finding's closing tag,
  which mis-reads one of the small model's guided replies. Read correctly, guided catches 81 of 96
  rather than 80, P1 is 0.20 (p = 0.027) and P2 is -0.28 (p = 0.002), with the same verdicts
  (computed after the results).
- The client sets temperature 0.7 and top_p 0.95 and leaves the model's other sampling settings to
  the server, whose recorded defaults for this model include presence_penalty 1.5 and top_k 20
  ([results/model.txt](results/model.txt)); whether they apply to these requests was not checked.
- The rule for unloading the model changed after 51 of the main run's 96 pairs. No request changed,
  and the report gives each reviewer's score before and after.

## How it is measured

Every test report exists as a sound copy and a flawed copy that differ in one sentence or table
row. Each claim in a report rests on one other sentence or table row, and a claim with its
evidence is a link, so every flaw has an exact location, and a flag at that location in the sound
copy is a false alarm. In the sound copy every link is sound by this definition, though 31 of the
main run's 96 sound copies show a clash between spans outside one link (see Limitations); part 5's
sound copies, from a second generator, show none of six such forms. The reports are generated and
their flaws are planted, which probably makes them far easier than real flaws (an analogy from code
review, see Kumar et al. below), so the result is about where a reviewer loses, not about how many
real flaws it would catch.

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

## Companion repositories

Three small studies of one question: how does what is placed in front of a model, or of a search,
shift what comes out, and what corrects the shift?

- [library-tax](https://github.com/Cleyva2020/library-tax): a learned library placed in front of a
  program search. In its control the library cost the searches that did not use it 0.84 bits on
  average; one set of learned weights gave little of that back, and weights that knew which tasks
  use the library gave back most of it.
- [review-vs-resolve](https://github.com/Cleyva2020/review-vs-resolve): a model's own answer placed
  in front of it. A review mostly handed the first answer back, right or wrong; a fresh attempt is
  an independent draw, and two of them can be compared.
- skill-vs-harness (this repository): instructions, or a program's questions, placed in front of a
  model that reviews a report. With no instructions the main error was the false alarm; a short
  guide removed nearly all of it for the strongest models, and the program was only as good as its
  list of claims.

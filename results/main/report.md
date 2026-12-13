# Results

96 pairs with every call in the log, of 96 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 82/96 | 67/96 | 0.16 [0.04, 0.27] | 0.53 | 3.28 [2.92, 3.66] | 0.00 [0.00, 0.00] | 1.0 | 863 | 0 |
| guided | 80/96 | 47/96 | 0.34 [0.22, 0.47] | 0.98 | 2.50 [2.22, 2.78] | 0.03 [0.00, 0.07] | 1.0 | 1104 | 6 |
| walk | 46/96 | 39/96 | 0.07 [-0.05, 0.20] | 0.18 | 2.26 [1.95, 2.58] | 0.15 [0.08, 0.22] | 5.3 | 2455 | 2 |
| walk-map | 82/96 | 39/96 | 0.45 [0.33, 0.56] | 1.27 | 2.22 [2.02, 2.42] | 0.03 [0.00, 0.07] | 6.0 | 2189 | 2 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 4 of 639, guided 47 of 459.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.19 [0.03, 0.34] | 0.0324 | 2 / 14 / 47 / 30 / 3 |
| walk - guided | -0.27 [-0.43, -0.10] | 0.0024 | 4 / 35 / 41 / 15 / 1 |
| walk-map - walk | 0.38 [0.23, 0.52] | < 0.0001 | 0 / 9 / 48 / 33 / 6 |

Map coverage (walk): the model's own map contains 0.48 of the planted links, with 1.4 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 37 of 96 pairs, and 21 of 192 maps kept no link. Of the 595 planted links the maps lack, 28 were named by their IDs in a tag the code dropped, at most 61 more by a tag with a sentence where an ID belonged, and 506 were never named; of the 59 flawed copies whose map lacks the broken link, the same counts are 4, 4 and 51.

Walk's map holds the broken link in the sound copy in 49 of 96 pairs and in the flawed copy in 37 (L4's comparison, computed after the results): in the sound copy's map only in 24 pairs and in the flawed copy's only in 12 (exact sign test p 0.0652). Of the 480 intact links, 75 are in the sound copy's map only and 76 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 4/1, arithmetic 1/4, significance 4/4, causal 3/0, scope 9/0, surrogate 3/3.

## Registered predictions

Decided by the rules registered in part 2 of PREDICTIONS.md.

| Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict | If findings that end on an approval are not flags |
|---|---|---|---|---|---|
| P1. Instructions alone change little | guided - open, difference | 0.19 [0.03, 0.34] | 0.0324 | Refuted | 0.25 [0.09, 0.41], p 0.0040: Refuted |
| P2. The program beats the instructions | walk - guided, difference | -0.27 [-0.43, -0.10] | 0.0024 | Refuted | -0.32 [-0.48, -0.17], p 0.0003: Refuted |
| P3. Finding the links is where the loss is | walk-map - walk, difference | 0.38 [0.23, 0.52] | < 0.0001 | Confirmed | 0.38 [0.23, 0.52], p < 0.0001: Confirmed |
| P4. Pointed questions cost false flags | walk - open, false flags per sound report | -1.02 [-1.46, -0.58] | < 0.0001 | Refuted | -1.01 [-1.44, -0.58], p < 0.0001: Refuted |

The last column, computed after the results, reads open's and guided's findings by the rule that PREDICTIONS.md registers for the Claude models (the note on a second reading): a finding whose text ends on an approval is not a flag. Read so, open catches 81/96 with 67/96 false alarms, difference 0.15 [0.02, 0.26], false flags per sound report 3.27 [2.91, 3.65]; guided catches 80/96 with 42/96 false alarms, difference 0.40 [0.27, 0.52], false flags per sound report 2.18 [1.94, 2.42].

### The same contrasts on the edited span only (computed after the results, not registered)

Here a catch needs a flag that cites the span the edit changed, and a false alarm a flag that cites that span in the sound copy; the registered measure counts a flag on either span of the broken link. P4 counts flags, not places, so it has no second reading.

| Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict by the same rule |
|---|---|---|---|---|
| P1. Instructions alone change little | guided - open, difference on the edited span | 0.08 [-0.10, 0.27] | 0.4522 | Confirmed |
| P2. The program beats the instructions | walk - guided, difference on the edited span | -0.19 [-0.34, -0.03] | 0.0353 | Refuted |
| P3. Finding the links is where the loss is | walk-map - walk, difference on the edited span | 0.35 [0.23, 0.48] | < 0.0001 | Confirmed |

This reading drops catches as well as false alarms (counted after an outside read of the results). A flag on the claim still points at the flaw when the evidence was the part edited, since the claim is what the edited evidence no longer supports.

| Reviewer | Catches dropped | Of them, flags on the claim when the evidence was edited | False alarms dropped |
|---|---|---|---|
| open | 17 | 11 | 21 |
| guided | 22 | 18 | 16 |
| walk | 8 | 6 | 10 |
| walk-map | 0 | 0 | 0 |

### Findings read again (computed after the results)

The finding pattern pairs an unclosed `<finding>` tag with the next finding's closing tag. Read with a pattern that cannot cross an opening tag, the flags change in 1 of the open and guided replies: guided catches 81/96 with 47/96 false alarms, difference 0.35 [0.23, 0.48]; P1 0.20 [0.04, 0.36] (p 0.0267), Refuted; P2 -0.28 [-0.45, -0.11] (p 0.0017), Refuted. Nothing else changes.

### A second look (computed after the results, not registered)

Added after an outside read of the results. The write-up uses three contrasts that part 2 did not register:

| Contrast | Mean | Exact sign-flip p |
|---|---|---|
| walk-map - guided, difference | 0.10 [-0.06, 0.27] | 0.2690 |
| guided - open, false flags per sound report | -0.78 [-1.28, -0.29] | 0.0030 |
| walk - guided, false flags per sound report | -0.24 [-0.62, 0.15] | 0.2538 |

In each setting, the four pairs of one design kind (causal, scope, surrogate) show the same flawed link, word for word, whichever span was edited. The registered p-values count every pair as a unit; here each such group is one unit and every other pair stays its own. The mean does not change, so only p, and the verdict by the same rule, can move:

| Prediction | p, every pair a unit | p, one unit per setting and kind (60 units) | Verdict | p, one unit per setting, kind and edited side (72 units) | Verdict |
|---|---|---|---|---|---|
| P1 | 0.0324 | 0.0820 | Inconclusive | 0.0498 | Refuted |
| P2 | 0.0024 | 0.0200 | Refuted | 0.0060 | Refuted |
| P3 | < 0.0001 | < 0.0001 | Confirmed | < 0.0001 | Confirmed |
| P4 | < 0.0001 | < 0.0001 | Refuted | < 0.0001 | Refuted |

Computed after the runs: of walk's 14 sound copies with no flag, 10 are copies whose map kept no link, so no question was asked there. On the 86 pairs whose sound copy's map kept a link, false flags per sound report are open 3.31, guided 2.50, walk 2.52, walk-map 2.17.

Sound copies, of 96, in which a flag cites the link of each kind; every link of a sound copy is sound by the instrument's definition (but see the clashes between spans below):

| Reviewer | number | arithmetic | significance | causal | scope | surrogate |
|---|---|---|---|---|---|---|
| open | 72 | 70 | 61 | 85 | 44 | 46 |
| guided | 59 | 71 | 60 | 81 | 21 | 26 |
| walk | 24 | 60 | 46 | 50 | 22 | 38 |
| walk-map | 0 | 61 | 0 | 71 | 29 | 52 |

## Clashes between spans in the sound copies (added after the runs, not registered)

Every link of a sound copy is sound by the instrument's definition: a claim checked against its one evidence span. The generator draws each group's start mean, its rise and the p-value independently, though, so a sound copy can still show a clash between spans that a careful reader could fairly raise. `src/skill_vs_harness/clashes.py` reads three forms from the rendered text: *attributed*, the claim that any difference can be attributed to the intervention beside a p-value at or above the threshold (spans: that claim and the p-value sentence); *start gap*, groups assigned at random whose start means differ by 10 points or more (both table rows and the sentence on how the groups were formed); and *change gap*, a p-value at or above the threshold while the two groups' changes differ by 10 points or more (both table rows and the p-value sentence). A clash touches the scored link when it shares a span with the link the flawed copy breaks; only then can a flag on it count as a false alarm at the same place.

31 of 96 sound copies show at least one clash (attributed 22, start gap 9, change gap 8; a copy can show more than one). In 16 the clash touches the scored link (arithmetic 4, causal 6, number 3, significance 3); in 15 it lies elsewhere only.

| Reviewer | False alarms at the scored link, pairs whose clash touches it (n=16) | False alarms at the scored link, the other pairs (n=80) |
|---|---|---|
| open | 13 | 54 |
| guided | 11 | 36 |
| walk | 7 | 32 |
| walk-map | 8 | 31 |

Catches / false alarms at the same place, and the difference, on all pairs, on the pairs whose sound copy shows no clash, and on the pairs whose clash, if any, does not touch the scored link:

| Reviewer | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|
| open | 82 / 67, 0.16 [0.04, 0.27] | 55 / 45, 0.15 [0.00, 0.31] | 67 / 54, 0.16 [0.04, 0.30] |
| guided | 80 / 47, 0.34 [0.22, 0.47] | 54 / 31, 0.35 [0.20, 0.51] | 67 / 36, 0.39 [0.25, 0.53] |
| walk | 46 / 39, 0.07 [-0.05, 0.20] | 33 / 26, 0.11 [-0.03, 0.26] | 38 / 32, 0.07 [-0.06, 0.21] |
| walk-map | 82 / 39, 0.45 [0.33, 0.56] | 58 / 26, 0.49 [0.37, 0.62] | 67 / 31, 0.45 [0.31, 0.57] |

Each registered prediction on the same three sets of pairs, decided by its registered rule; p in brackets counts the pairs of one design kind in one setting, which show the same flaw word for word, as one unit:

| Prediction | Compared, per pair | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|---|
| P1. Instructions alone change little | guided - open, difference | 0.19 [0.03, 0.34], p 0.0324, Refuted (0.0820) | 0.20 [0.02, 0.38], p 0.0594, Inconclusive (0.0986) | 0.23 [0.05, 0.39], p 0.0172, Refuted (0.0620) |
| P2. The program beats the instructions | walk - guided, difference | -0.27 [-0.43, -0.10], p 0.0024, Refuted (0.0200) | -0.25 [-0.43, -0.05], p 0.0221, Refuted (0.0670) | -0.31 [-0.49, -0.14], p 0.0017, Refuted (0.0239) |
| P3. Finding the links is where the loss is | walk-map - walk, difference | 0.38 [0.23, 0.52], p < 0.0001, Confirmed (< 0.0001) | 0.38 [0.22, 0.55], p 0.0001, Confirmed (0.0004) | 0.38 [0.21, 0.54], p < 0.0001, Confirmed (0.0002) |
| P4. Pointed questions cost false flags | walk - open, false flags per sound report | -1.02 [-1.46, -0.58], p < 0.0001, Refuted (< 0.0001) | -0.82 [-1.35, -0.29], p 0.0047, Refuted (0.0048) | -0.91 [-1.41, -0.41], p 0.0008, Refuted (0.0020) |

## Stops and the change of unloading rule (descriptive, added after the run, no verdict)

The main run was stopped twice by its guards: at 04:47, when the machine's free memory fell to 29%, and at 04:57, when the server reached 6.1 GB. From then on the model was also unloaded after every four requests; no request changed (see the note at the end of PREDICTIONS.md). Each reviewer's difference on the pairs finished before and after it:

| Reviewer | Difference, 51 pairs finished before | Difference, 45 pairs finished after |
|---|---|---|
| open | 0.12 | 0.20 |
| guided | 0.35 | 0.33 |
| walk | 0.06 | 0.09 |
| walk-map | 0.53 | 0.36 |

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 14 / 12 | 12 / 13 | 16 / 8 | 14 / 14 | 16 / 10 | 10 / 10 | 41 / 34 | 41 / 33 |
| guided | 12 / 9 | 7 / 9 | 14 / 9 | 16 / 15 | 16 / 1 | 15 / 4 | 39 / 25 | 41 / 22 |
| walk | 8 / 5 | 12 / 11 | 8 / 4 | 6 / 8 | 5 / 3 | 7 / 8 | 25 / 19 | 21 / 20 |
| walk-map | 12 / 0 | 13 / 12 | 16 / 0 | 16 / 13 | 12 / 4 | 13 / 10 | 43 / 22 | 39 / 17 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) |
|---|---|---|---|---|---|---|
| map holds the link, of 192 maps | 136 (0.71) | 131 (0.68) | 44 (0.23) | 51 (0.27) | 97 (0.51) | 98 (0.51) |
| walk catches | 8 | 12 | 8 | 6 | 5 | 7 |
| walk-map catches | 12 | 13 | 16 | 16 | 12 | 13 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=8) | causal, strong on strong (n=8) | scope, weak on weak (n=8) | scope, strong on strong (n=8) | surrogate, weak on weak (n=8) | surrogate, strong on strong (n=8) | all three, weak on weak (n=24) | all three, strong on strong (n=24) |
|---|---|---|---|---|---|---|---|---|
| open | 7 | 7 | 5 | 5 | 5 | 5 | 17 | 17 |
| guided | 7 | 8 | 0 | 1 | 4 | 0 | 11 | 9 |
| walk | 4 | 4 | 1 | 2 | 5 | 3 | 10 | 9 |
| walk-map | 7 | 6 | 2 | 2 | 6 | 4 | 15 | 12 |

The judge, shown the planted link alone (walk-map), rejects the sound link in these forms: causal, weak on weak, 7 of 8; causal, strong on strong, 6 of 8; surrogate, weak on weak, 6 of 8; surrogate, strong on strong, 4 of 8; scope, weak on weak, 2 of 8; scope, strong on strong, 2 of 8. They account for 27 of walk-map's 39 false alarms and 19 of walk's 39.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.15 | 0.19 | 0.14 | 0.14 |
| guided | 0.29 | 0.35 | 0.38 | 0.36 |
| walk | 0.06 | 0.12 | 0.03 | 0.08 |
| walk-map | 0.43 | 0.46 | 0.49 | 0.42 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 192 | 0 | 2 | none | 691 |
| guided | 192 | 6 | 8 | none | 955 |
| map | 192 | 0 | 0 | repeated 4, same-span 28, unknown-span 330 (several spans in one field 194, text where an ID belonged 121, no such span 15) | 722 |
| judge | 910 | 1 | 1 | no-quote 56, quote-not-found 34 | 367 |

In brackets, computed after the results: what the map tags dropped as unknown-span held where one span ID belonged.

Computed after the results: a "not supported" verdict counts only if it quotes both spans exactly, and the judge's drops for no-quote and quote-not-found above, 90 in all, are such verdicts. Counted without that rule, walk would catch 52 with 44 false alarms (46 and 39 as registered) and walk-map would catch 94 with 46 false alarms (82 and 39 as registered).

## Computed after the results, not registered

Each reviewer with the program minus the guided reviewer, per pair:

| Compared, per pair | Measure | Counts, of 96 pairs | Mean | Exact sign-flip p |
|---|---|---|---|---|
| walk - guided | catches | 46 against 80 | -0.35 [-0.48, -0.22] | < 0.0001 |
| walk - guided | false alarms | 39 against 47 | -0.08 [-0.21, 0.04] | 0.2682 |
| walk - guided | difference | - | -0.27 [-0.43, -0.10] | 0.0024 |
| walk-map - guided | catches | 82 against 80 | 0.02 [-0.08, 0.12] | 0.8506 |
| walk-map - guided | false alarms | 39 against 47 | -0.08 [-0.22, 0.05] | 0.3020 |
| walk-map - guided | difference | - | 0.10 [-0.06, 0.27] | 0.2690 |

Walk's map of the flawed copy lacks the broken link in 59 of 96 pairs, and walk still catches the flaw in 15 of them; of walk's 50 misses, 44 are in those pairs.

In 52 of the 96 sound copies the comparison group (the second table row) changed more than the treated group, in 28 of them with p below the stated threshold; the open reviewer flagged the planted link in 19 of those 28 and in 48 of the other 68.

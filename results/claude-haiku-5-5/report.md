# Results

96 pairs with every call in the log, of 96 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 96/96 | 94/96 | 0.02 [0.00, 0.05] | 0.62 | 9.89 [9.61, 10.15] | 0.00 [0.00, 0.00] | 1.0 | 3598 | 0 |
| guided | 96/96 | 51/96 | 0.47 [0.36, 0.56] | 2.49 | 2.14 [1.82, 2.45] | 0.19 [0.11, 0.27] | 1.0 | 3382 | 0 |
| walk | 76/96 | 16/96 | 0.62 [0.51, 0.74] | 1.76 | 0.91 [0.74, 1.07] | 0.36 [0.27, 0.46] | 7.1 | 10333 | 0 |
| walk-map | 89/96 | 11/96 | 0.81 [0.73, 0.89] | 2.61 | 0.74 [0.60, 0.88] | 0.41 [0.31, 0.50] | 6.0 | 7756 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 3 of 1910, guided 0 of 419.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.45 [0.34, 0.54] | < 0.0001 | 0 / 0 / 53 / 43 / 0 |
| walk - guided | 0.16 [0.00, 0.31] | 0.0769 | 3 / 15 / 42 / 36 / 0 |
| walk-map - walk | 0.19 [0.11, 0.27] | < 0.0001 | 0 / 0 / 78 / 18 / 0 |

Map coverage (walk): the model's own map contains 0.97 of the planted links, with 0.3 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 71 of 96 pairs, and 0 of 192 maps kept no link. Of the 31 planted links the maps lack, 0 were named by their IDs in a tag the code dropped, at most 0 more by a tag with a sentence where an ID belonged, and 31 were never named; of the 25 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 25.

Walk's map holds the broken link in the sound copy in 95 of 96 pairs and in the flawed copy in 71: in the sound copy's map only in 25 pairs and in the flawed copy's only in 1 (exact sign test p < 0.0001). Of the 480 intact links, 3 are in the sound copy's map only and 2 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 7/0, arithmetic 0/0, significance 1/0, causal 10/1, scope 5/0, surrogate 2/0.

## Predictions for the Claude models

Decided by the rules registered in part 3 of PREDICTIONS.md and, for L4, in the note that adds it. The sixth column reads open's and guided's findings by the note on a second reading; L1 and L4 rest on walk and walk-map alone, so it cannot change them. The last column is a description with no verdict: p when, in each setting, the pairs of one design kind (causal, scope, surrogate), which show the same flaw word for word, count as one unit.

| Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict | If findings that end on an approval are not flags | p, one unit per setting and kind |
|---|---|---|---|---|---|---|
| L1. A larger model builds the map | walk-map - walk, difference; map coverage 0.97 | 0.19 [0.11, 0.27] | < 0.0001 | Confirmed | 0.19 [0.11, 0.27], p < 0.0001: Confirmed | < 0.0001 |
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.45 [0.34, 0.54] | < 0.0001 | Confirmed | 0.45 [0.34, 0.54], p < 0.0001: Confirmed | < 0.0001 |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | 0.16 [0.00, 0.31] | 0.0769 | Confirmed | 0.16 [0.00, 0.31], p 0.0769: Confirmed | 0.1527 |
| L4. A broken link is harder to map than the same link when sound | broken link in the sound copy's map only (+1) or in the flawed copy's only (-1) | 0.25 [0.17, 0.34] | < 0.0001 | Confirmed | 0.25 [0.17, 0.34], p < 0.0001: Confirmed | < 0.0001 |

Beside L2, with no verdict: the change from open to guided in catches and in false alarms, overall and by kind of flaw.

| Guided minus open | all | number | arithmetic | significance | causal | scope | surrogate |
|---|---|---|---|---|---|---|---|
| catches | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| false alarms | -43 | -6 | -1 | -8 | -4 | -11 | -13 |

Beside L2 and L3, with no verdict, added after the Haiku main run (the note on the edited-span reading in PREDICTIONS.md): the same contrasts when a catch needs a flag that cites the span the edit changed, and a false alarm a flag that cites that span in the sound copy. The registered measure counts a flag on either span of the broken link, so a reader of the whole report who cites one of its spans for some other problem raises a false alarm there.

| Prediction | Compared, per pair, on the edited span | Mean | Exact sign-flip p | Catches / false alarms on the edited span, of 96 pairs |
|---|---|---|---|---|
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.60 [0.50, 0.71] | < 0.0001 | guided 96 / 30; open 95 / 87 |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | -0.06 [-0.21, 0.08] | 0.4813 | walk 72 / 12; guided 96 / 30 |

## Clashes between spans in the sound copies (added after the runs, not registered)

Every link of a sound copy is sound by the instrument's definition: a claim checked against its one evidence span. The generator draws each group's start mean, its rise and the p-value independently, though, so a sound copy can still show a clash between spans that a careful reader could fairly raise. `src/skill_vs_harness/clashes.py` reads three forms from the rendered text: *attributed*, the claim that any difference can be attributed to the intervention beside a p-value at or above the threshold (spans: that claim and the p-value sentence); *start gap*, groups assigned at random whose start means differ by 10 points or more (both table rows and the sentence on how the groups were formed); and *change gap*, a p-value at or above the threshold while the two groups' changes differ by 10 points or more (both table rows and the p-value sentence). A clash touches the scored link when it shares a span with the link the flawed copy breaks; only then can a flag on it count as a false alarm at the same place.

31 of 96 sound copies show at least one clash (attributed 22, start gap 9, change gap 8; a copy can show more than one). In 16 the clash touches the scored link (arithmetic 4, causal 6, number 3, significance 3); in 15 it lies elsewhere only.

| Reviewer | False alarms at the scored link, pairs whose clash touches it (n=16) | False alarms at the scored link, the other pairs (n=80) |
|---|---|---|
| open | 16 | 78 |
| guided | 14 | 37 |
| walk | 1 | 15 |
| walk-map | 0 | 11 |

Catches / false alarms at the same place, and the difference, on all pairs, on the pairs whose sound copy shows no clash, and on the pairs whose clash, if any, does not touch the scored link:

| Reviewer | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|
| open | 96 / 94, 0.02 [0.00, 0.05] | 65 / 63, 0.03 [0.00, 0.08] | 80 / 78, 0.03 [0.00, 0.06] |
| guided | 96 / 51, 0.47 [0.36, 0.56] | 65 / 33, 0.49 [0.37, 0.62] | 80 / 37, 0.54 [0.42, 0.65] |
| walk | 76 / 16, 0.62 [0.51, 0.74] | 48 / 10, 0.58 [0.43, 0.74] | 60 / 15, 0.56 [0.42, 0.69] |
| walk-map | 89 / 11, 0.81 [0.73, 0.89] | 59 / 6, 0.82 [0.72, 0.91] | 73 / 11, 0.78 [0.69, 0.86] |

Each registered prediction on the same three sets of pairs, decided by its registered rule; p in brackets counts the pairs of one design kind in one setting, which show the same flaw word for word, as one unit:

| Prediction | Compared, per pair | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|---|
| L1. A larger model builds the map | walk-map - walk, difference | 0.19 [0.11, 0.27], p < 0.0001, Confirmed (< 0.0001) | 0.23 [0.14, 0.34], p < 0.0001, Confirmed (0.0002) | 0.21 [0.12, 0.31], p < 0.0001, Confirmed (0.0001) |
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.45 [0.34, 0.54], p < 0.0001, Confirmed (< 0.0001) | 0.46 [0.34, 0.58], p < 0.0001, Confirmed (< 0.0001) | 0.51 [0.40, 0.62], p < 0.0001, Confirmed (< 0.0001) |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | 0.16 [0.00, 0.31], p 0.0769, Confirmed (0.1527) | 0.09 [-0.11, 0.28], p 0.4318, Confirmed (0.4956) | 0.03 [-0.15, 0.19], p 0.8859, Confirmed (0.9067) |
| L4. A broken link is harder to map than the same link when sound | broken link in the sound copy's map only (+1) or in the flawed copy's only (-1) | 0.25 [0.17, 0.34], p < 0.0001, Confirmed (< 0.0001) | 0.32 [0.22, 0.45], p < 0.0001, Confirmed (< 0.0001) | 0.29 [0.19, 0.39], p < 0.0001, Confirmed (< 0.0001) |
| Map coverage, beside L1 | share of the planted links in walk's own map | 0.97 | 0.97 | 0.97 |

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 16 / 16 | 16 / 16 | 16 / 16 | 16 / 16 | 16 / 16 | 16 / 14 | 48 / 47 | 48 / 47 |
| guided | 16 / 10 | 16 / 15 | 16 / 8 | 16 / 12 | 16 / 5 | 16 / 1 | 48 / 24 | 48 / 27 |
| walk | 7 / 0 | 14 / 1 | 14 / 2 | 16 / 1 | 11 / 5 | 14 / 7 | 38 / 10 | 38 / 6 |
| walk-map | 12 / 0 | 14 / 0 | 15 / 0 | 16 / 0 | 16 / 5 | 16 / 6 | 45 / 7 | 44 / 4 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) |
|---|---|---|---|---|---|---|
| map holds the link, of 192 maps | 185 (0.96) | 192 (1.00) | 191 (0.99) | 176 (0.92) | 187 (0.97) | 190 (0.99) |
| walk catches | 7 | 14 | 14 | 16 | 11 | 14 |
| walk-map catches | 12 | 14 | 15 | 16 | 16 | 16 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=8) | causal, strong on strong (n=8) | scope, weak on weak (n=8) | scope, strong on strong (n=8) | surrogate, weak on weak (n=8) | surrogate, strong on strong (n=8) | all three, weak on weak (n=24) | all three, strong on strong (n=24) |
|---|---|---|---|---|---|---|---|---|
| open | 8 | 8 | 8 | 8 | 7 | 7 | 23 | 23 |
| guided | 5 | 7 | 2 | 3 | 1 | 0 | 8 | 10 |
| walk | 0 | 1 | 1 | 4 | 7 | 0 | 8 | 5 |
| walk-map | 0 | 0 | 1 | 4 | 6 | 0 | 7 | 4 |

The judge, shown the planted link alone (walk-map), rejects the sound link in these forms: surrogate, weak on weak, 6 of 8; scope, strong on strong, 4 of 8; scope, weak on weak, 1 of 8. They account for 11 of walk-map's 11 false alarms and 12 of walk's 16.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.01 | 0.03 | 0.01 | 0.03 |
| guided | 0.42 | 0.43 | 0.54 | 0.49 |
| walk | 0.60 | 0.61 | 0.68 | 0.61 |
| walk-map | 0.81 | 0.82 | 0.83 | 0.79 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 192 | 0 | 0 | none | 1508 |
| guided | 192 | 0 | 0 | none | 1850 |
| map | 192 | 0 | 0 | same-span 12 | 1543 |
| judge | 724 | 0 | 0 | no-quote 13, quote-not-found 1 | 1074 |

For a Claude model, a call's prompt tokens add the command-line tool's input, cache-creation and cache-read counts, its own text included; a call in which the tool made more than one request counts the prompts of all of them.

Computed after the results: a "not supported" verdict counts only if it quotes both spans exactly, and the judge's drops for no-quote and quote-not-found above, 14 in all, are such verdicts. Counted without that rule, walk would catch 81 with 18 false alarms (76 and 16 as registered) and walk-map would catch 96 with 12 false alarms (89 and 11 as registered).

## Computed after the results, not registered

Each reviewer with the program minus the guided reviewer, per pair:

| Compared, per pair | Measure | Counts, of 96 pairs | Mean | Exact sign-flip p |
|---|---|---|---|---|
| walk - guided | catches | 76 against 96 | -0.21 [-0.29, -0.14] | < 0.0001 |
| walk - guided | false alarms | 16 against 51 | -0.36 [-0.50, -0.23] | < 0.0001 |
| walk - guided | difference | - | 0.16 [0.00, 0.31] | 0.0769 |
| walk-map - guided | catches | 89 against 96 | -0.07 [-0.14, -0.02] | 0.0156 |
| walk-map - guided | false alarms | 11 against 51 | -0.42 [-0.55, -0.28] | < 0.0001 |
| walk-map - guided | difference | - | 0.34 [0.21, 0.48] | < 0.0001 |

Walk's map of the flawed copy lacks the broken link in 25 of 96 pairs, and walk still catches the flaw in 10 of them; of walk's 20 misses, 15 are in those pairs.

In 52 of the 96 sound copies the comparison group (the second table row) changed more than the treated group, in 28 of them with p below the stated threshold; the open reviewer flagged the planted link in 27 of those 28 and in 67 of the other 68.

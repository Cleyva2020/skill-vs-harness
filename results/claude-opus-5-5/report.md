# Results

96 pairs with every call in the log, of 96 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 96/96 | 47/96 | 0.51 [0.41, 0.60] | 2.59 | 1.49 [1.25, 1.74] | 0.24 [0.16, 0.32] | 1.0 | 1801 | 0 |
| guided | 96/96 | 0/96 | 1.00 [1.00, 1.00] | 5.13 | 0.04 [0.00, 0.09] | 0.97 [0.93, 1.00] | 1.0 | 1926 | 0 |
| walk | 96/96 | 0/96 | 1.00 [1.00, 1.00] | 5.13 | 0.01 [0.00, 0.03] | 0.99 [0.97, 1.00] | 7.0 | 8062 | 0 |
| walk-map | 96/96 | 0/96 | 1.00 [1.00, 1.00] | 5.13 | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] | 6.0 | 6393 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 2 of 416, guided 11 of 111.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.49 [0.40, 0.59] | < 0.0001 | 0 / 0 / 49 / 47 / 0 |
| walk - guided | 0.00 [0.00, 0.00] | 1.0000 | 0 / 0 / 96 / 0 / 0 |
| walk-map - walk | 0.00 [0.00, 0.00] | 1.0000 | 0 / 0 / 96 / 0 / 0 |

Map coverage (walk): the model's own map contains 1.00 of the planted links, with 0.1 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 95 of 96 pairs, and 0 of 192 maps kept no link. Of the 4 planted links the maps lack, 0 were named by their IDs in a tag the code dropped, at most 0 more by a tag with a sentence where an ID belonged, and 4 were never named; of the 1 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 1.

Walk's map holds the broken link in the sound copy in 96 of 96 pairs and in the flawed copy in 95: in the sound copy's map only in 1 pairs and in the flawed copy's only in 0 (exact sign test p 1.0000). Of the 480 intact links, 2 are in the sound copy's map only and 1 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 0/0, arithmetic 0/0, significance 0/0, causal 1/0, scope 0/0, surrogate 0/0.

## Predictions for the Claude models

Decided by the rules registered in part 3 of PREDICTIONS.md and, for L4, in the note that adds it. The sixth column reads open's and guided's findings by the note on a second reading; L1 and L4 rest on walk and walk-map alone, so it cannot change them. The last column is a description with no verdict: p when, in each setting, the pairs of one design kind (causal, scope, surrogate), which show the same flaw word for word, count as one unit.

| Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict | If findings that end on an approval are not flags | p, one unit per setting and kind |
|---|---|---|---|---|---|---|
| L1. A larger model builds the map | walk-map - walk, difference; map coverage 1.00 | 0.00 [0.00, 0.00] | 1.0000 | Confirmed | 0.00 [0.00, 0.00], p 1.0000: Confirmed | 1.0000 |
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.49 [0.40, 0.59] | < 0.0001 | Confirmed | 0.49 [0.40, 0.59], p < 0.0001: Confirmed | < 0.0001 |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | 0.00 [0.00, 0.00] | 1.0000 | Confirmed | 0.00 [0.00, 0.00], p 1.0000: Confirmed | 1.0000 |
| L4. A broken link is harder to map than the same link when sound | broken link in the sound copy's map only (+1) or in the flawed copy's only (-1) | 0.01 [0.00, 0.03] | 1.0000 | Inconclusive | 0.01 [0.00, 0.03], p 1.0000: Inconclusive | 1.0000 |

Beside L2, with no verdict: the change from open to guided in catches and in false alarms, overall and by kind of flaw.

| Guided minus open | all | number | arithmetic | significance | causal | scope | surrogate |
|---|---|---|---|---|---|---|---|
| catches | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| false alarms | -47 | -12 | -13 | -9 | -8 | -2 | -3 |

Beside L2 and L3, with no verdict, added after the Haiku main run (the note on the edited-span reading in PREDICTIONS.md): the same contrasts when a catch needs a flag that cites the span the edit changed, and a false alarm a flag that cites that span in the sound copy. The registered measure counts a flag on either span of the broken link, so a reader of the whole report who cites one of its spans for some other problem raises a false alarm there.

| Prediction | Compared, per pair, on the edited span | Mean | Exact sign-flip p | Catches / false alarms on the edited span, of 96 pairs |
|---|---|---|---|---|
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.28 [0.20, 0.38] | < 0.0001 | guided 96 / 0; open 96 / 27 |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | 0.00 [0.00, 0.00] | 1.0000 | walk 96 / 0; guided 96 / 0 |

## Clashes between spans in the sound copies (added after the runs, not registered)

Every link of a sound copy is sound by the instrument's definition: a claim checked against its one evidence span. The generator draws each group's start mean, its rise and the p-value independently, though, so a sound copy can still show a clash between spans that a careful reader could fairly raise. `src/skill_vs_harness/clashes.py` reads three forms from the rendered text: *attributed*, the claim that any difference can be attributed to the intervention beside a p-value at or above the threshold (spans: that claim and the p-value sentence); *start gap*, groups assigned at random whose start means differ by 10 points or more (both table rows and the sentence on how the groups were formed); and *change gap*, a p-value at or above the threshold while the two groups' changes differ by 10 points or more (both table rows and the p-value sentence). A clash touches the scored link when it shares a span with the link the flawed copy breaks; only then can a flag on it count as a false alarm at the same place.

31 of 96 sound copies show at least one clash (attributed 22, start gap 9, change gap 8; a copy can show more than one). In 16 the clash touches the scored link (arithmetic 4, causal 6, number 3, significance 3); in 15 it lies elsewhere only.

| Reviewer | False alarms at the scored link, pairs whose clash touches it (n=16) | False alarms at the scored link, the other pairs (n=80) |
|---|---|---|
| open | 16 | 31 |
| guided | 0 | 0 |
| walk | 0 | 0 |
| walk-map | 0 | 0 |

Catches / false alarms at the same place, and the difference, on all pairs, on the pairs whose sound copy shows no clash, and on the pairs whose clash, if any, does not touch the scored link:

| Reviewer | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|
| open | 96 / 47, 0.51 [0.41, 0.60] | 65 / 27, 0.58 [0.46, 0.71] | 80 / 31, 0.61 [0.50, 0.71] |
| guided | 96 / 0, 1.00 [1.00, 1.00] | 65 / 0, 1.00 [1.00, 1.00] | 80 / 0, 1.00 [1.00, 1.00] |
| walk | 96 / 0, 1.00 [1.00, 1.00] | 65 / 0, 1.00 [1.00, 1.00] | 80 / 0, 1.00 [1.00, 1.00] |
| walk-map | 96 / 0, 1.00 [1.00, 1.00] | 65 / 0, 1.00 [1.00, 1.00] | 80 / 0, 1.00 [1.00, 1.00] |

Each registered prediction on the same three sets of pairs, decided by its registered rule; p in brackets counts the pairs of one design kind in one setting, which show the same flaw word for word, as one unit:

| Prediction | Compared, per pair | all pairs (n=96) | no clash (n=65) | no clash on the scored link (n=80) |
|---|---|---|---|---|
| L1. A larger model builds the map | walk-map - walk, difference | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) |
| L2. The guide still helps, and it helps through false alarms | guided - open, difference | 0.49 [0.40, 0.59], p < 0.0001, Confirmed (< 0.0001) | 0.42 [0.29, 0.54], p < 0.0001, Confirmed (< 0.0001) | 0.39 [0.29, 0.50], p < 0.0001, Confirmed (< 0.0001) |
| L3. Once the model builds the map, the program is no worse than the guide | walk - guided, difference | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) | 0.00 [0.00, 0.00], p 1.0000, Confirmed (1.0000) |
| L4. A broken link is harder to map than the same link when sound | broken link in the sound copy's map only (+1) or in the flawed copy's only (-1) | 0.01 [0.00, 0.03], p 1.0000, Inconclusive (1.0000) | 0.02 [0.00, 0.05], p 1.0000, Inconclusive (1.0000) | 0.01 [0.00, 0.04], p 1.0000, Inconclusive (1.0000) |
| Map coverage, beside L1 | share of the planted links in walk's own map | 1.00 | 1.00 | 1.00 |

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 16 / 12 | 16 / 13 | 16 / 9 | 16 / 8 | 16 / 2 | 16 / 3 | 48 / 18 | 48 / 29 |
| guided | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 48 / 0 | 48 / 0 |
| walk | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 48 / 0 | 48 / 0 |
| walk-map | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 16 / 0 | 48 / 0 | 48 / 0 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=16) | arithmetic (n=16) | significance (n=16) | causal (n=16) | scope (n=16) | surrogate (n=16) |
|---|---|---|---|---|---|---|
| map holds the link, of 192 maps | 192 (1.00) | 192 (1.00) | 192 (1.00) | 191 (0.99) | 192 (1.00) | 189 (0.98) |
| walk catches | 16 | 16 | 16 | 16 | 16 | 16 |
| walk-map catches | 16 | 16 | 16 | 16 | 16 | 16 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=8) | causal, strong on strong (n=8) | scope, weak on weak (n=8) | scope, strong on strong (n=8) | surrogate, weak on weak (n=8) | surrogate, strong on strong (n=8) | all three, weak on weak (n=24) | all three, strong on strong (n=24) |
|---|---|---|---|---|---|---|---|---|
| open | 1 | 7 | 0 | 2 | 3 | 0 | 4 | 9 |
| guided | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk-map | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The judge, shown the planted link alone (walk-map), rejects no sound link here.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.51 | 0.51 | 0.50 | 0.51 |
| guided | 1.00 | 1.00 | 1.00 | 1.00 |
| walk | 1.00 | 1.00 | 1.00 | 1.00 |
| walk-map | 1.00 | 1.00 | 1.00 | 1.00 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 192 | 0 | 0 | none | 2850 |
| guided | 192 | 0 | 0 | none | 1826 |
| map | 192 | 0 | 0 | none | 1519 |
| judge | 683 | 0 | 0 | none | 1050 |

For a Claude model, a call's prompt tokens add the command-line tool's input, cache-creation and cache-read counts, its own text included; a call in which the tool made more than one request counts the prompts of all of them.

Calls whose prompt tokens exceed one and a half times their operator's median, and so most likely hold more than one request's prompt: open, main-034, flawed copy: 2850 (median 1455).

Computed after the results: no "not supported" verdict was dropped for lacking exact quotes of both spans, so no count here depends on that rule.

## Computed after the results, not registered

Each reviewer with the program minus the guided reviewer, per pair:

| Compared, per pair | Measure | Counts, of 96 pairs | Mean | Exact sign-flip p |
|---|---|---|---|---|
| walk - guided | catches | 96 against 96 | 0.00 [0.00, 0.00] | 1.0000 |
| walk - guided | false alarms | 0 against 0 | 0.00 [0.00, 0.00] | 1.0000 |
| walk - guided | difference | - | 0.00 [0.00, 0.00] | 1.0000 |
| walk-map - guided | catches | 96 against 96 | 0.00 [0.00, 0.00] | 1.0000 |
| walk-map - guided | false alarms | 0 against 0 | 0.00 [0.00, 0.00] | 1.0000 |
| walk-map - guided | difference | - | 0.00 [0.00, 0.00] | 1.0000 |

Walk's map of the flawed copy lacks the broken link in 1 of 96 pairs, and walk still catches the flaw in 1 of them; of walk's 0 misses, 0 are in those pairs.

In 52 of the 96 sound copies the comparison group (the second table row) changed more than the treated group, in 28 of them with p below the stated threshold; the open reviewer flagged the planted link in 13 of those 28 and in 34 of the other 68.

# Results

12 pairs with every call in the log, of 12 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 11/12 | 10/12 | 0.08 [0.00, 0.25] | 0.33 | 3.58 [2.83, 4.33] | 0.00 [0.00, 0.00] | 1.0 | 861 | 0 |
| guided | 12/12 | 7/12 | 0.42 [0.17, 0.67] | 1.57 | 2.17 [1.42, 2.92] | 0.08 [0.00, 0.25] | 1.0 | 1110 | 1 |
| walk | 7/12 | 4/12 | 0.25 [0.00, 0.50] | 0.59 | 2.17 [1.25, 3.00] | 0.25 [0.00, 0.50] | 4.8 | 2275 | 0 |
| walk-map | 11/12 | 4/12 | 0.58 [0.33, 0.83] | 1.59 | 2.42 [1.83, 3.00] | 0.00 [0.00, 0.00] | 6.0 | 2206 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 0 of 79, guided 3 of 53.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.33 [0.08, 0.58] | 0.1250 | 0 / 0 / 8 / 4 / 0 |
| walk - guided | -0.17 [-0.50, 0.17] | 0.6250 | 0 / 3 / 8 / 1 / 0 |
| walk-map - walk | 0.33 [0.08, 0.58] | 0.1250 | 0 / 0 / 8 / 4 / 0 |

Map coverage (walk): the model's own map contains 0.42 of the planted links, with 1.2 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 5 of 12 pairs, and 3 of 24 maps kept no link. Of the 83 planted links the maps lack, 4 were named by their IDs in a tag the code dropped, at most 7 more by a tag with a sentence where an ID belonged, and 72 were never named; of the 7 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 7.

Walk's map holds the broken link in the sound copy in 5 of 12 pairs and in the flawed copy in 5 (L4's comparison, computed after the results): in the sound copy's map only in 2 pairs and in the flawed copy's only in 2 (exact sign test p 1.0000). Of the 60 intact links, 6 are in the sound copy's map only and 5 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 0/2, arithmetic 0/0, significance 1/0, causal 0/0, scope 1/0, surrogate 0/0.

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 1 / 1 | 2 / 2 | 2 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 5 / 5 | 6 / 5 |
| guided | 2 / 1 | 2 / 2 | 2 / 1 | 2 / 2 | 2 / 0 | 2 / 1 | 6 / 4 | 6 / 3 |
| walk | 2 / 0 | 2 / 2 | 1 / 1 | 0 / 0 | 1 / 0 | 1 / 1 | 4 / 2 | 3 / 2 |
| walk-map | 2 / 0 | 2 / 1 | 2 / 0 | 2 / 1 | 1 / 0 | 2 / 2 | 6 / 2 | 5 / 2 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) |
|---|---|---|---|---|---|---|
| map holds the link, of 24 maps | 17 (0.71) | 19 (0.79) | 3 (0.12) | 5 (0.21) | 7 (0.29) | 10 (0.42) |
| walk catches | 2 | 2 | 1 | 0 | 1 | 1 |
| walk-map catches | 2 | 2 | 2 | 2 | 1 | 2 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=1) | causal, strong on strong (n=1) | scope, weak on weak (n=1) | scope, strong on strong (n=1) | surrogate, weak on weak (n=1) | surrogate, strong on strong (n=1) | all three, weak on weak (n=3) | all three, strong on strong (n=3) |
|---|---|---|---|---|---|---|---|---|
| open | 1 | 1 | 1 | 1 | 1 | 1 | 3 | 3 |
| guided | 1 | 1 | 0 | 0 | 1 | 0 | 2 | 1 |
| walk | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| walk-map | 1 | 0 | 0 | 0 | 1 | 1 | 2 | 1 |

The judge, shown the planted link alone (walk-map), rejects the sound link in these forms: causal, weak on weak, 1 of 1; surrogate, weak on weak, 1 of 1; surrogate, strong on strong, 1 of 1. They account for 3 of walk-map's 4 false alarms and 1 of walk's 4.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.11 | 0.00 | 0.11 | 0.11 |
| guided | 0.33 | 0.33 | 0.56 | 0.44 |
| walk | 0.11 | 0.22 | 0.33 | 0.33 |
| walk-map | 0.44 | 0.56 | 0.67 | 0.67 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 24 | 0 | 0 | none | 689 |
| guided | 24 | 1 | 1 | none | 953 |
| map | 24 | 0 | 0 | same-span 3, unknown-span 47 (several spans in one field 28, text where an ID belonged 18, no such span 1) | 720 |
| judge | 110 | 0 | 0 | no-quote 4, quote-not-found 2 | 364 |

In brackets, computed after the results: what the map tags dropped as unknown-span held where one span ID belonged.

Computed after the results: a "not supported" verdict counts only if it quotes both spans exactly, and the judge's drops for no-quote and quote-not-found above, 6 in all, are such verdicts. Counted without that rule, walk would catch 7 with 4 false alarms (7 and 4 as registered) and walk-map would catch 12 with 4 false alarms (11 and 4 as registered).

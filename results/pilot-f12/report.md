# Results

5 pairs with every call in the log, of 12 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 4/5 | 2/5 | 0.40 [0.00, 0.80] | 0.88 | 2.20 [1.20, 3.20] | 0.00 [0.00, 0.00] | 1.0 | 779 | 0 |
| guided | 5/5 | 2/5 | 0.60 [0.20, 1.00] | 1.59 | 2.00 [1.40, 2.60] | 0.00 [0.00, 0.00] | 1.0 | 1068 | 0 |
| walk | 4/5 | 3/5 | 0.20 [0.00, 0.60] | 0.46 | 2.00 [0.80, 3.60] | 0.20 [0.00, 0.60] | 5.3 | 2539 | 0 |
| walk-map | 4/5 | 1/5 | 0.60 [0.20, 1.00] | 1.35 | 2.60 [1.80, 3.00] | 0.00 [0.00, 0.00] | 6.0 | 2220 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 0 of 21, guided 1 of 21.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.20 [-0.40, 0.80] | 1.0000 | 0 / 1 / 2 / 2 / 0 |
| walk - guided | -0.40 [-0.80, 0.00] | 0.5000 | 0 / 2 / 3 / 0 / 0 |
| walk-map - walk | 0.40 [0.00, 0.80] | 0.5000 | 0 / 0 / 3 / 2 / 0 |

Map coverage (walk): the model's own map contains 0.40 of the planted links, with 1.9 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 2 of 5 pairs, and 0 of 10 maps kept no link. Of the 36 planted links the maps lack, 2 were named by their IDs in a tag the code dropped, at most 0 more by a tag with a sentence where an ID belonged, and 34 were never named; of the 3 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 3.

Walk's map holds the broken link in the sound copy in 4 of 5 pairs and in the flawed copy in 2 (L4's comparison, computed after the results): in the sound copy's map only in 2 pairs and in the flawed copy's only in 0 (exact sign test p 0.5000). Of the 25 intact links, 1 are in the sound copy's map only and 3 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 1/0, arithmetic 1/0, significance 0/0, causal 0/0, scope 0/0, surrogate 0/0.

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=2) | arithmetic (n=2) | significance (n=1) | causal (n=0) | scope (n=0) | surrogate (n=0) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 1 / 1 | 2 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 2 / 1 | 2 / 1 |
| guided | 2 / 1 | 2 / 1 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 2 | 2 / 0 |
| walk | 1 / 1 | 2 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 | 1 / 0 |
| walk-map | 1 / 0 | 2 / 1 | 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 1 | 1 / 0 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=2) | arithmetic (n=2) | significance (n=1) | causal (n=0) | scope (n=0) | surrogate (n=0) |
|---|---|---|---|---|---|---|
| map holds the link, of 10 maps | 8 (0.80) | 9 (0.90) | 2 (0.20) | 2 (0.20) | 3 (0.30) | 0 (0.00) |
| walk catches | 1 | 2 | 1 | 0 | 0 | 0 |
| walk-map catches | 1 | 2 | 1 | 0 | 0 | 0 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=0) | causal, strong on strong (n=0) | scope, weak on weak (n=0) | scope, strong on strong (n=0) | surrogate, weak on weak (n=0) | surrogate, strong on strong (n=0) | all three, weak on weak (n=0) | all three, strong on strong (n=0) |
|---|---|---|---|---|---|---|---|---|
| open | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| guided | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk-map | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The judge, shown the planted link alone (walk-map), rejects no sound link here.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.67 | 0.50 | 0.25 | 0.25 |
| guided | 0.67 | 0.50 | 0.75 | 0.50 |
| walk | 0.33 | 0.25 | 0.25 | 0.00 |
| walk-map | 0.33 | 0.75 | 0.75 | 0.50 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 24 | 0 | 0 | none | 686 |
| guided | 12 | 0 | 0 | none | 945 |
| map | 22 | 9 | 0 | repeated 1, same-span 2, unknown-span 19 (several spans in one field 17, no such span 1, text where an ID belonged 1) | 712 |
| judge | 65 | 0 | 1 | no-quote 8, quote-not-found 1 | 365 |

In brackets, computed after the results: what the map tags dropped as unknown-span held where one span ID belonged.

Computed after the results: a "not supported" verdict counts only if it quotes both spans exactly, and the judge's drops for no-quote and quote-not-found above, 9 in all, are such verdicts. Counted without that rule, walk would catch 4 with 5 false alarms (4 and 3 as registered) and walk-map would catch 5 with 2 false alarms (4 and 1 as registered).

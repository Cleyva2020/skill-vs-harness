# Results

12 pairs with every call in the log, of 12 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 12/12 | 9/12 | 0.25 [0.00, 0.50] | 1.15 | 2.17 [1.50, 3.00] | 0.00 [0.00, 0.00] | 1.0 | 2034 | 0 |
| guided | 12/12 | 2/12 | 0.83 [0.58, 1.00] | 2.64 | 0.25 [0.00, 0.50] | 0.75 [0.50, 1.00] | 1.0 | 2147 | 0 |
| walk | 12/12 | 0/12 | 1.00 [1.00, 1.00] | 3.54 | 0.25 [0.00, 0.50] | 0.75 [0.50, 1.00] | 7.0 | 8565 | 0 |
| walk-map | 12/12 | 0/12 | 1.00 [1.00, 1.00] | 3.54 | 0.25 [0.00, 0.50] | 0.75 [0.50, 1.00] | 6.0 | 6823 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 0 of 68, guided 0 of 16.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.58 [0.33, 0.83] | 0.0156 | 0 / 0 / 5 / 7 / 0 |
| walk - guided | 0.17 [0.00, 0.42] | 0.5000 | 0 / 0 / 10 / 2 / 0 |
| walk-map - walk | 0.00 [0.00, 0.00] | 1.0000 | 0 / 0 / 12 / 0 / 0 |

Map coverage (walk): the model's own map contains 0.99 of the planted links, with 0.0 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 11 of 12 pairs, and 0 of 24 maps kept no link. Of the 2 planted links the maps lack, 0 were named by their IDs in a tag the code dropped, at most 0 more by a tag with a sentence where an ID belonged, and 2 were never named; of the 1 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 1.

Walk's map holds the broken link in the sound copy in 12 of 12 pairs and in the flawed copy in 11 (L4's comparison, computed after the results): in the sound copy's map only in 1 pairs and in the flawed copy's only in 0 (exact sign test p 1.0000). Of the 60 intact links, 1 are in the sound copy's map only and 0 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 0/0, arithmetic 0/0, significance 0/0, causal 1/0, scope 0/0, surrogate 0/0.

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 0 | 2 / 1 | 6 / 4 | 6 / 5 |
| guided | 2 / 1 | 2 / 0 | 2 / 1 | 2 / 0 | 2 / 0 | 2 / 0 | 6 / 2 | 6 / 0 |
| walk | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 6 / 0 | 6 / 0 |
| walk-map | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 6 / 0 | 6 / 0 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) |
|---|---|---|---|---|---|---|
| map holds the link, of 24 maps | 24 (1.00) | 24 (1.00) | 24 (1.00) | 23 (0.96) | 24 (1.00) | 23 (0.96) |
| walk catches | 2 | 2 | 2 | 2 | 2 | 2 |
| walk-map catches | 2 | 2 | 2 | 2 | 2 | 2 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=1) | causal, strong on strong (n=1) | scope, weak on weak (n=1) | scope, strong on strong (n=1) | surrogate, weak on weak (n=1) | surrogate, strong on strong (n=1) | all three, weak on weak (n=3) | all three, strong on strong (n=3) |
|---|---|---|---|---|---|---|---|---|
| open | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 2 |
| guided | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| walk-map | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The judge, shown the planted link alone (walk-map), rejects no sound link here.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.22 | 0.22 | 0.22 | 0.33 |
| guided | 1.00 | 0.78 | 0.78 | 0.78 |
| walk | 1.00 | 1.00 | 1.00 | 1.00 |
| walk-map | 1.00 | 1.00 | 1.00 | 1.00 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 24 | 0 | 0 | none | 1486 |
| guided | 24 | 0 | 0 | none | 1828 |
| map | 24 | 0 | 0 | none | 1521 |
| judge | 85 | 0 | 0 | none | 1035 |

For a Claude model, a call's prompt tokens add the command-line tool's input, cache-creation and cache-read counts, its own text included; a call in which the tool made more than one request counts the prompts of all of them.

Computed after the results: no "not supported" verdict was dropped for lacking exact quotes of both spans, so no count here depends on that rule.

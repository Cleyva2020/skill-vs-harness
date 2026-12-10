# Results

12 pairs with every call in the log, of 12 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 12/12 | 12/12 | 0.00 [0.00, 0.00] | 0.00 | 10.00 [9.08, 10.92] | 0.00 [0.00, 0.00] | 1.0 | 3609 | 0 |
| guided | 12/12 | 8/12 | 0.33 [0.08, 0.58] | 1.37 | 2.67 [1.75, 3.58] | 0.08 [0.00, 0.25] | 1.0 | 3537 | 0 |
| walk | 8/12 | 4/12 | 0.33 [0.00, 0.67] | 0.79 | 1.25 [0.75, 1.92] | 0.17 [0.00, 0.42] | 7.1 | 10450 | 0 |
| walk-map | 11/12 | 1/12 | 0.83 [0.58, 1.00] | 2.40 | 0.67 [0.25, 1.08] | 0.50 [0.25, 0.75] | 6.0 | 7801 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 1 of 239, guided 0 of 64.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.33 [0.08, 0.58] | 0.1250 | 0 / 0 / 8 / 4 / 0 |
| walk - guided | 0.00 [-0.42, 0.42] | 1.0000 | 0 / 3 / 6 / 3 / 0 |
| walk-map - walk | 0.50 [0.17, 0.92] | 0.0625 | 0 / 0 / 7 / 4 / 1 |

Map coverage (walk): the model's own map contains 0.94 of the planted links, with 0.5 extra links per report. Computed after the results: the map of the flawed copy holds the broken link in 8 of 12 pairs, and 0 of 24 maps kept no link. Of the 9 planted links the maps lack, 0 were named by their IDs in a tag the code dropped, at most 0 more by a tag with a sentence where an ID belonged, and 9 were never named; of the 4 flawed copies whose map lacks the broken link, the same counts are 0, 0 and 4.

Walk's map holds the broken link in the sound copy in 11 of 12 pairs and in the flawed copy in 8 (L4's comparison, computed after the results): in the sound copy's map only in 3 pairs and in the flawed copy's only in 0 (exact sign test p 0.2500). Of the 60 intact links, 1 are in the sound copy's map only and 3 in the flawed copy's only. By kind of the broken link, sound copy's only / flawed copy's only: number 2/0, arithmetic 0/0, significance 0/0, causal 0/0, scope 1/0, surrogate 0/0.

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 | 6 / 6 | 6 / 6 |
| guided | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 1 | 2 / 0 | 2 / 1 | 6 / 3 | 6 / 5 |
| walk | 0 / 1 | 1 / 0 | 2 / 1 | 2 / 1 | 1 / 0 | 2 / 1 | 4 / 2 | 4 / 2 |
| walk-map | 2 / 0 | 1 / 0 | 2 / 0 | 2 / 0 | 2 / 0 | 2 / 1 | 5 / 1 | 6 / 0 |

### Walk's map by kind of link (computed after the results)

| Row | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) |
|---|---|---|---|---|---|---|
| map holds the link, of 24 maps | 21 (0.88) | 24 (1.00) | 24 (1.00) | 19 (0.79) | 23 (0.96) | 24 (1.00) |
| walk catches | 0 | 1 | 2 | 2 | 1 | 2 |
| walk-map catches | 2 | 1 | 2 | 2 | 2 | 2 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=1) | causal, strong on strong (n=1) | scope, weak on weak (n=1) | scope, strong on strong (n=1) | surrogate, weak on weak (n=1) | surrogate, strong on strong (n=1) | all three, weak on weak (n=3) | all three, strong on strong (n=3) |
|---|---|---|---|---|---|---|---|---|
| open | 1 | 1 | 1 | 1 | 1 | 1 | 3 | 3 |
| guided | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 2 |
| walk | 0 | 1 | 0 | 0 | 1 | 0 | 1 | 1 |
| walk-map | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |

The judge, shown the planted link alone (walk-map), rejects the sound link in these forms: surrogate, weak on weak, 1 of 1. They account for 1 of walk-map's 1 false alarms and 1 of walk's 4.

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.00 | 0.00 | 0.00 | 0.00 |
| guided | 0.33 | 0.33 | 0.22 | 0.44 |
| walk | 0.33 | 0.44 | 0.33 | 0.22 |
| walk-map | 0.78 | 0.78 | 1.00 | 0.78 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 24 | 0 | 0 | none | 1510 |
| guided | 24 | 0 | 0 | none | 1852 |
| map | 24 | 0 | 0 | same-span 3 | 1545 |
| judge | 94 | 0 | 0 | no-quote 1 | 1076 |

For a Claude model, a call's prompt tokens add the command-line tool's input, cache-creation and cache-read counts, its own text included; a call in which the tool made more than one request counts the prompts of all of them.

Computed after the results: a "not supported" verdict counts only if it quotes both spans exactly, and the judge's drops for no-quote and quote-not-found above, 1 in all, are such verdicts. Counted without that rule, walk would catch 9 with 4 false alarms (8 and 4 as registered) and walk-map would catch 12 with 1 false alarm (11 and 1 as registered).

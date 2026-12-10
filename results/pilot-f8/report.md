# Results

12 pairs with every call in the log, of 12 planned. One pair is one unit; intervals
are 95% percentile bootstrap intervals over pairs (10,000 resamples).

## Main table

| Reviewer | Catch | False alarm at the same place | Difference | d' | False flags per sound report | Sound reports with no flag | Calls per report | Tokens per report | Unparsed calls |
|---|---|---|---|---|---|---|---|---|---|
| open | 11/12 | 10/12 | 0.08 [-0.17, 0.33] | 0.33 | 3.25 [2.58, 4.00] | 0.00 [0.00, 0.00] | 1.0 | 799 | 0 |

d' assumes equal-variance normal evidence and adds 0.5 to each count. A call that could not be
parsed counts as a call that raised no flag. Calls, tokens and unparsed calls here count what each
reviewer needs on its own; one logged reply can serve both copies and both walk reviewers, and the
last table counts it once.

Findings that end on an approval, by the rule of the note on a second reading in PREDICTIONS.md: open 0 of 85.

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|

Map coverage: the walk reviewer has no complete pairs.

## By kind of link and by edited side (descriptive, not registered)

Catches / false alarms, out of the number of pairs in each heading.

| Reviewer | number (n=2) | arithmetic (n=2) | significance (n=2) | causal (n=2) | scope (n=2) | surrogate (n=2) | claim edited | evidence edited |
|---|---|---|---|---|---|---|---|---|
| open | 2 / 2 | 1 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 1 | 5 / 6 | 6 / 4 |

### False alarms on the design kinds' sound copies, by the form of the link (computed after the results)

In the three design kinds the sound copy shows the planted link either as a weak claim on weak evidence, which states its limit openly, or as a strong claim on strong evidence. False alarms at that place, out of the sound copies in each heading:

| Reviewer | causal, weak on weak (n=1) | causal, strong on strong (n=1) | scope, weak on weak (n=1) | scope, strong on strong (n=1) | surrogate, weak on weak (n=1) | surrogate, strong on strong (n=1) | all three, weak on weak (n=3) | all three, strong on strong (n=3) |
|---|---|---|---|---|---|---|---|---|
| open | 1 | 1 | 1 | 1 | 1 | 0 | 3 | 2 |

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.11 | 0.11 | 0.22 | -0.11 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Most prompt tokens in one call |
|---|---|---|---|---|---|
| open | 24 | 0 | 0 | none | 627 |

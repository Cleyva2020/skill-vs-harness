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

## Paired contrasts of the difference

| Contrast | Mean | Exact sign-flip p | Pairs at -2 / -1 / 0 / +1 / +2 |
|---|---|---|---|
| guided - open | 0.19 [0.03, 0.34] | 0.0324 | 2 / 14 / 47 / 30 / 3 |
| walk - guided | -0.27 [-0.43, -0.10] | 0.0024 | 4 / 35 / 41 / 15 / 1 |
| walk-map - walk | 0.38 [0.23, 0.52] | < 0.0001 | 0 / 9 / 48 / 33 / 6 |

Map coverage (walk): the model's own map contains 0.48 of the planted links, with 1.4 extra links per report.

## Registered predictions

Decided by the rules registered in part 2 of PREDICTIONS.md.

| Prediction | Compared, per pair | Mean | Exact sign-flip p | Verdict |
|---|---|---|---|---|
| P1. Instructions alone change little | guided - open, difference | 0.19 [0.03, 0.34] | 0.0324 | Refuted |
| P2. The program beats the instructions | walk - guided, difference | -0.27 [-0.43, -0.10] | 0.0024 | Refuted |
| P3. Finding the links is where the loss is | walk-map - walk, difference | 0.38 [0.23, 0.52] | < 0.0001 | Confirmed |
| P4. Pointed questions cost false flags | walk - open, false flags per sound report | -1.02 [-1.46, -0.58] | < 0.0001 | Refuted |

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

## Difference with each setting left out

| Reviewer | without clinic | without school | without farm | without software |
|---|---|---|---|---|
| open | 0.15 | 0.19 | 0.14 | 0.14 |
| guided | 0.29 | 0.35 | 0.38 | 0.36 |
| walk | 0.06 | 0.12 | 0.03 | 0.08 |
| walk-map | 0.43 | 0.46 | 0.49 | 0.42 |

## Calls in the log

| Operator | Calls | Unparsed | Cut off at the token limit | Dropped by code | Longest prompt |
|---|---|---|---|---|---|
| open | 192 | 0 | 2 | none | 691 |
| guided | 192 | 6 | 8 | none | 955 |
| map | 192 | 0 | 0 | repeated 4, same-span 28, unknown-span 330 | 722 |
| judge | 910 | 1 | 1 | no-quote 56, quote-not-found 34 | 367 |

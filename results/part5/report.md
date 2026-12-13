# Part 5: the rerun on sound copies with no unplanned conflict

96 pairs from `consistent.py`; 0 of their sound copies show any of the six forms of `clashes.conflicts`. Predictions and rules: part 5 of PREDICTIONS.md. Intervals are 95% percentile bootstrap intervals over pairs.

## Reviewers

| Model | Reviewer | Catch | False alarm at the same place | Difference | Calls / tokens per report | Pairs with a call cut off or not parsed |
|---|---|---|---|---|---|---|
| qwen3.5-4b | open | 83/96 | 68/96 | 0.16 [0.05, 0.26] | 1.0 / 869 | 3 |
| qwen3.5-4b | guided | 82/96 | 52/96 | 0.31 [0.19, 0.44] | 1.0 / 1103 | 13 |
| qwen3.5-4b | walk | 49/96 | 39/96 | 0.10 [-0.04, 0.25] | 5.0 / 2350 | 7 |
| qwen3.5-4b | walk-map | 84/96 | 34/96 | 0.52 [0.41, 0.64] | 6.0 / 2192 | 5 |
| claude-haiku-5-5 | open | 96/96 | 94/96 | 0.02 [0.00, 0.05] | 1.0 / 3640 | 0 |
| claude-haiku-5-5 | guided | 96/96 | 46/96 | 0.52 [0.42, 0.62] | 1.0 / 3275 | 0 |
| claude-haiku-5-5 | walk | 77/96 | 18/96 | 0.61 [0.50, 0.72] | 7.1 / 10320 | 0 |
| claude-haiku-5-5 | walk-map | 91/96 | 15/96 | 0.79 [0.71, 0.86] | 6.0 / 7802 | 0 |
| claude-sonnet-5-5 | open | 96/96 | 49/96 | 0.49 [0.39, 0.59] | 1.0 / 2023 | 0 |
| claude-sonnet-5-5 | guided | 96/96 | 0/96 | 1.00 [1.00, 1.00] | 1.0 / 2108 | 0 |
| claude-opus-5-5 | open | 96/96 | 29/96 | 0.70 [0.60, 0.79] | 1.0 / 1744 | 0 |
| claude-opus-5-5 | guided | 96/96 | 1/96 | 0.99 [0.97, 1.00] | 1.0 / 1904 | 0 |

## Predictions

- **S1. When the copy holds nothing, what does the flag cite?** Confirmed.
  Reader 1 (a claude-opus-5-5 session given only the registered rubric, the copy and the reply): A 0, B 7, C 14, D 2, E 6 of 29; share in A 0.00.
  Reader 2 (a claude-sonnet-5-5 session given only the registered rubric, the copy and the reply): A 0, B 4, C 16, D 3, E 6 of 29; share in A 0.00.
  The two readers agree on 0.83 of the units.
- **S2. Flagging without instructions does not wait for something to be wrong.** Opus's open false-alarm rate 0.30 [0.21, 0.40] (29 of 96): Confirmed; without troubled pairs 0.30 [0.21, 0.40].
- **S3. The guide removes it.** Opus guided: 96 catches, 1 false alarms: Confirmed.

| Prediction | Compared, per pair | Mean, all pairs | Verdict | Without pairs with a call cut off or not parsed, and its verdict |
|---|---|---|---|---|
| S4 | qwen3.5:4b, guided - open (P1's rule) | 0.16 [0.00, 0.31], p 0.0673 | Inconclusive | 0.21 [0.05, 0.36], p 0.0209, Refuted (16 pairs dropped) |
| S5 | claude-haiku-5-5, walk - guided (L3's rule) | 0.09 [-0.05, 0.24], p 0.2723 | Confirmed | 0.09 [-0.05, 0.24], p 0.2723, Confirmed (0 pairs dropped) |

## Beside the predictions, with no verdict

Stored runs of parts 1 and 3: sound copies flagged at the planted link, by group.

| Model | Reviewer | none of the six forms | one of the three new forms, no old clash | an old clash, not on the planted link | an old clash on the planted link |
|---|---|---|---|---|---|
| qwen3.5-4b | open | 20 of 36 | 25 of 29 | 9 of 15 | 13 of 16 |
| qwen3.5-4b | guided | 17 of 36 | 14 of 29 | 5 of 15 | 11 of 16 |
| claude-haiku-5-5 | open | 34 of 36 | 29 of 29 | 15 of 15 | 16 of 16 |
| claude-haiku-5-5 | guided | 20 of 36 | 13 of 29 | 4 of 15 | 14 of 16 |
| claude-sonnet-5-5 | open | 22 of 36 | 21 of 29 | 5 of 15 | 15 of 16 |
| claude-sonnet-5-5 | guided | 0 of 36 | 2 of 29 | 0 of 15 | 4 of 16 |
| claude-opus-5-5 | open | 11 of 36 | 16 of 29 | 4 of 15 | 16 of 16 |
| claude-opus-5-5 | guided | 0 of 36 | 0 of 29 | 0 of 15 | 0 of 16 |
| claude-fable-5-2 | open | 9 of 36 | 15 of 29 | 3 of 15 | 13 of 16 |
| claude-fable-5-2 | guided | 0 of 36 | 0 of 29 | 0 of 15 | 0 of 16 |

Part 5, open reviewers' false-alarm rate:

| Model | Rate |
|---|---|
| qwen3.5-4b | 0.71 [0.61, 0.80] (68 of 96) |
| claude-haiku-5-5 | 0.98 [0.95, 1.00] (94 of 96) |
| claude-sonnet-5-5 | 0.51 [0.41, 0.61] (49 of 96) |

The registered rules of parts 2 and 3 applied to part 5's pairs, as descriptions. Haiku's map coverage: 0.97.

| Rule | Compared, per pair | Mean, all pairs | Outcome by the rule | Without pairs with a call cut off or not parsed |
|---|---|---|---|---|
| P2 | qwen3.5:4b, walk - guided | -0.21 [-0.41, -0.01], p 0.0492 | Refuted | -0.25 [-0.45, -0.04], p 0.0290, Refuted (19 pairs dropped) |
| P3 | qwen3.5:4b, walk-map - walk | 0.42 [0.27, 0.57], p < 0.0001 | Confirmed | 0.36 [0.20, 0.52], p < 0.0001, Confirmed (8 pairs dropped) |
| P4 | qwen3.5:4b, walk - open, false flags per sound report | -1.41 [-1.88, -0.95], p < 0.0001 | Refuted | -1.23 [-1.69, -0.78], p < 0.0001, Refuted (10 pairs dropped) |
| L1 | claude-haiku-5-5, walk-map - walk | 0.18 [0.09, 0.26], p < 0.0001 | Confirmed | 0.18 [0.09, 0.26], p < 0.0001, Confirmed (0 pairs dropped) |
| L2 | claude-haiku-5-5, guided - open | 0.50 [0.40, 0.60], p < 0.0001 | Confirmed | 0.50 [0.40, 0.60], p < 0.0001, Confirmed (0 pairs dropped) |
| L4 | claude-haiku-5-5, broken link in the sound copy's map only (+1) or the flawed's (-1) | 0.27 [0.19, 0.36], p < 0.0001 | Confirmed | - |

## Computed after the results, not registered

Each reviewer with the program minus the guided reviewer, per pair:

| Compared, per pair | Measure | Counts, of 96 pairs | Mean | Exact sign-flip p |
|---|---|---|---|---|
| qwen3.5-4b, walk - guided | catches | 49 against 82 | -0.34 [-0.47, -0.22] | < 0.0001 |
| qwen3.5-4b, walk - guided | false alarms | 39 against 52 | -0.14 [-0.26, 0.00] | 0.0596 |
| qwen3.5-4b, walk - guided | difference | - | -0.21 [-0.41, -0.01] | 0.0492 |
| qwen3.5-4b, walk-map - guided | catches | 84 against 82 | 0.02 [-0.07, 0.11] | 0.8318 |
| qwen3.5-4b, walk-map - guided | false alarms | 34 against 52 | -0.19 [-0.31, -0.06] | 0.0096 |
| qwen3.5-4b, walk-map - guided | difference | - | 0.21 [0.04, 0.38] | 0.0240 |
| claude-haiku-5-5, walk - guided | catches | 77 against 96 | -0.20 [-0.28, -0.12] | < 0.0001 |
| claude-haiku-5-5, walk - guided | false alarms | 18 against 46 | -0.29 [-0.42, -0.17] | < 0.0001 |
| claude-haiku-5-5, walk - guided | difference | - | 0.09 [-0.05, 0.24] | 0.2723 |
| claude-haiku-5-5, walk-map - guided | catches | 91 against 96 | -0.05 [-0.10, -0.01] | 0.0625 |
| claude-haiku-5-5, walk-map - guided | false alarms | 15 against 46 | -0.32 [-0.45, -0.20] | < 0.0001 |
| claude-haiku-5-5, walk-map - guided | difference | - | 0.27 [0.15, 0.39] | < 0.0001 |

qwen3.5-4b, walk's map of the flawed copy lacks the broken link in 60 of 96 pairs, and walk still catches the flaw in 18 of them; of walk's 47 misses, 42 are in those pairs.

claude-haiku-5-5, walk's map of the flawed copy lacks the broken link in 27 of 96 pairs, and walk still catches the flaw in 10 of them; of walk's 19 misses, 17 are in those pairs.

claude-haiku-5-5, L4's counts: walk's map holds the broken link in the sound copy in 95 of 96 pairs and in the flawed copy in 69; in the sound copy's only in 26, in the flawed copy's only in 0.

In 45 of the 96 sound copies the comparison group (the second table row) changed more than the treated group, in 32 of them with p below the stated threshold; Opus's open reviewer flagged the planted link in 9 of those 32 and in 20 of the other 64.

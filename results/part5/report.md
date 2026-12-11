# Part 5: the rerun on sound copies with no unplanned conflict

96 pairs from `consistent.py`; 0 of their sound copies show any of the six forms of `clashes.conflicts`. Predictions and rules: part 5 of PREDICTIONS.md. Intervals are 95% percentile bootstrap intervals over pairs.

## Reviewers

| Model | Reviewer | Catch | False alarm at the same place | Difference | Calls / tokens per report | Pairs with a call cut off or not parsed |
|---|---|---|---|---|---|---|
| qwen3.5-4b | open | 83/96 | 68/96 | 0.16 [0.05, 0.26] | 1.0 / 869 | 3 |
| qwen3.5-4b | guided | 82/96 | 52/96 | 0.31 [0.19, 0.44] | 1.0 / 1103 | 13 |
| qwen3.5-4b | walk | 49/96 | 39/96 | 0.10 [-0.04, 0.25] | 5.0 / 2350 | 7 |
| qwen3.5-4b | walk-map | 84/96 | 34/96 | 0.52 [0.41, 0.64] | 6.0 / 2192 | 5 |
| claude-haiku-5-5 | not run |  |  |  |  |  |
| claude-sonnet-5-5 | not run |  |  |  |  |  |
| claude-opus-5-5 | not run |  |  |  |  |  |

## Predictions

- **S1. When the copy holds nothing, what does the flag cite?** Not decided: Opus's open reviewer has not run.
- **S2.** Not decided: Opus's open reviewer has not run.
- **S3.** Not decided: Opus's guided reviewer has not run.

| Prediction | Compared, per pair | Mean, all pairs | Verdict | Without pairs with a call cut off or not parsed, and its verdict |
|---|---|---|---|---|
| S4 | qwen3.5:4b, guided - open (P1's rule) | 0.16 [0.00, 0.31], p 0.0673 | Inconclusive | 0.21 [0.05, 0.36], p 0.0209, Refuted (16 pairs dropped) |

S5: not decided, its model has not run.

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

The registered rules of parts 2 and 3 applied to part 5's pairs, as descriptions.

| Rule | Compared, per pair | Mean, all pairs | Outcome by the rule | Without pairs with a call cut off or not parsed |
|---|---|---|---|---|
| P2 | qwen3.5:4b, walk - guided | -0.21 [-0.41, -0.01], p 0.0492 | Refuted | -0.25 [-0.45, -0.04], p 0.0290, Refuted (19 pairs dropped) |
| P3 | qwen3.5:4b, walk-map - walk | 0.42 [0.27, 0.57], p < 0.0001 | Confirmed | 0.36 [0.20, 0.52], p < 0.0001, Confirmed (8 pairs dropped) |
| P4 | qwen3.5:4b, walk - open, false flags per sound report | -1.41 [-1.88, -0.95], p < 0.0001 | Refuted | -1.23 [-1.69, -0.78], p < 0.0001, Refuted (10 pairs dropped) |

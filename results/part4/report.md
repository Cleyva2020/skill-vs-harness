# Part 4: the reviewer writes its own rules

Stages complete: D gate arm 6 of 6, false-alarm gate arm 6 of 6; run.json agrees with the log.

## Verdicts

On the test pairs, from no rules to an arm's final rules: the mean change per pair [95% interval] and p, then one unit per setting and kind, with no verdict.

- **R1: Inconclusive.**
  - D: +0.08 [-0.02, +0.18], p 0.1621 over 216 pairs; over 36 units: [-0.03, +0.19], p 0.2083
- **R2: Confirmed.**
  - catch: -0.17 [-0.24, -0.09], p 0.0000 over 216 pairs; over 36 units: [-0.26, -0.08], p 0.0011
  - false alarm: -0.25 [-0.32, -0.17], p 0.0000 over 216 pairs; over 36 units: [-0.34, -0.15], p 0.0000
- **R3: Refuted.**
  - scope and surrogate: -0.06 [-0.25, +0.14], p 0.6729 over 72 pairs; over 12 units: [-0.26, +0.12], p 0.7070
  - the other four kinds: +0.15 [+0.03, +0.26], p 0.0255 over 144 pairs; over 24 units: [+0.02, +0.27], p 0.0512
- **R4: Untestable: no rule accepted, or the D gate arm's rules.**

## Kinds by measurement

D per pair, then catches/false alarms at the same place and false flags per sound report, on the test pairs.

| kind | no rules | the guide | D gate arm, final = false-alarm gate arm, final = D gate arm, number = false-alarm gate arm, number |
|---|---|---|---|
| number | +0.11 (35/31, 4.0) | +0.33 (31/19, 2.6) | +0.22 (33/25, 2.4) |
| arithmetic | -0.14 (28/33, 4.4) | +0.11 (26/22, 2.8) | +0.06 (29/27, 2.3) |
| significance | +0.22 (30/22, 4.1) | +0.47 (33/16, 2.2) | +0.56 (33/13, 2.5) |
| causal | +0.11 (31/27, 3.8) | +0.17 (34/28, 2.3) | +0.06 (15/13, 1.9) |
| scope | +0.00 (26/26, 4.0) | +0.44 (33/17, 2.7) | +0.00 (14/14, 2.2) |
| surrogate | +0.36 (26/13, 3.6) | +0.64 (29/6, 2.3) | +0.25 (16/7, 2.1) |
| all | +0.11 (176/152, 4.0) | +0.36 (186/108, 2.5) | +0.19 (140/99, 2.2) |
| rules, words | 0, 0 | guide | 1, 23 |

Not complete: none.

## The rules

D gate arm, each candidate with its own gate's counts:

- number: accepted, 13 improve, 1 worsen, p 0.0009: If a claim's reported value matches an evidence row's original value for a different group or time point, flag it as false alarm.
- arithmetic: dropped, 7 improve, 15 worsen, p 0.9738: If a claim's reported value matches an evidence row's original value for a different group or time point, flag it as false alarm.
- significance: dropped, 1 improve, 21 worsen, p 1.0000: If a claim states significance is present or absent, flag it whenever the reported p-value falls below the stated threshold.
- causal: dropped, 9 improve, 14 worsen, p 0.8950: If a claim attributes a difference to a factor whose allocation was non-random (based on group differences), flag it as caught.
- scope: dropped, 8 improve, 16 worsen, p 0.9680: If the claim's population scope differs from the evidence's group or time point, flag it as false alarm.
- surrogate: dropped, 12 improve, 7 worsen, p 0.1796: If a claim is about a different metric than what the evidence actually measures, flag it as a false alarm.

false-alarm gate arm, each candidate with its own gate's counts:

- number: accepted, 11 improve, 3 worsen, p 0.0287: If a claim's reported value matches an evidence row's original value for a different group or time point, flag it as false alarm.
- arithmetic: dropped, 6 improve, 7 worsen, p 0.7095: If a claim's reported value matches an evidence row's original value for a different group or time point, flag it as false alarm.
- significance: dropped, 0 improve, 24 worsen, p 1.0000: If a claim states significance is present or absent, flag it whenever the reported p-value falls below the stated threshold.
- causal: dropped, 0 improve, 31 worsen, p 1.0000: If a claim attributes a difference to a factor whose allocation was non-random (based on group differences), flag it as caught.
- scope: dropped, 2 improve, 18 worsen, p 1.0000: If the claim's population scope differs from the evidence's group or time point, flag it as false alarm.
- surrogate: dropped, 3 improve, 13 worsen, p 0.9979: If a claim is about a different metric than what the evidence actually measures, flag it as a false alarm.

## With no verdict

Candidates on which the gates disagree:

- causal: If a claim attributes a difference to a factor whose allocation was non-random (based on group differences), flag it as caught. (D 9/14, p 0.8950, drops; false alarm 0/31, p 1.0000, drops; catch 26/0, p 0.0000, accepts), in the D gate arm and the false-alarm gate arm
- scope: If the claim's population scope differs from the evidence's group or time point, flag it as false alarm. (D 8/16, p 0.9680, drops; false alarm 2/18, p 1.0000, drops; catch 8/0, p 0.0039, accepts), in the D gate arm and the false-alarm gate arm
- surrogate: If a claim is about a different metric than what the evidence actually measures, flag it as a false alarm. (D 12/7, p 0.1796, drops; false alarm 3/13, p 0.9979, drops; catch 15/1, p 0.0003, accepts), in the D gate arm and the false-alarm gate arm

Each arm's final rules against no rules, D per pair on the test pairs:

- D gate arm: +0.08, 0.31 of the guide's +0.25; +0.079 per rule, +0.0034 per word.
- false-alarm gate arm: +0.08, 0.31 of the guide's +0.25; +0.079 per rule, +0.0034 per word.

Each accepted rule's effect on D on the five other kinds, where measured:

- D gate arm and false-alarm gate arm, number: +0.07 [-0.04, +0.19], p 0.2676 over 180 pairs; over 30 units: [-0.06, +0.20], p 0.3161

No rules on the test pairs against the main run's open reviewer, per pair: catch 0.81 against 0.85, alarm 0.70 against 0.70, difference 0.11 against 0.16, false_flags 3.98 against 3.28.

Causal catches by the form of the report's scope link:

- no rules: strong 16 of 17, weak 15 of 19
- the guide: strong 16 of 17, weak 18 of 19
- D gate arm, final = false-alarm gate arm, final = D gate arm, number = false-alarm gate arm, number: strong 6 of 17, weak 9 of 19

## Added after the run, not registered

### Replies cut off at the reply limit

A reply that reaches the limit of 800 tokens is cut off. Under the registered rule a reply that cannot be parsed raises no flag, so a cut-off sound copy that cannot be parsed counts as no false alarm; a cut-off reply that can be parsed keeps the flags written before the cut. Test copies cut off, with how many of them cannot be parsed, and the copies that cannot be parsed though not cut off:

| measurement | sound copies cut off | flawed copies cut off | not parsed, not cut off |
|---|---|---|---|
| no rules | 14 (1 unparsed) | 7 (0 unparsed) | sound 0, flawed 0 |
| the guide | 9 (3 unparsed) | 5 (1 unparsed) | sound 8, flawed 5 |
| D gate arm, final = false-alarm gate arm, final = D gate arm, number = false-alarm gate arm, number | 29 (16 unparsed) | 18 (3 unparsed) | sound 0, flawed 0 |

R1 to R3 with every pair left out that has a cut-off copy under no rules or the D gate arm's final rules: 156 of 216 pairs kept.

- R1 would read Inconclusive.
  - D: +0.08 [-0.04, +0.20], p 0.2516 over 156 pairs; over 36 units: [-0.05, +0.21], p 0.3033
- R2 would read Confirmed.
  - catch: -0.11 [-0.19, -0.03], p 0.0161 over 156 pairs; over 36 units: [-0.19, -0.03], p 0.0167
  - false alarm: -0.19 [-0.28, -0.10], p 0.0002 over 156 pairs; over 36 units: [-0.29, -0.09], p 0.0014
- R3 would read Refuted.
  - scope and surrogate: -0.09 [-0.31, +0.11], p 0.5006 over 54 pairs; over 12 units: [-0.35, +0.17], p 0.5898
  - the other four kinds: +0.17 [+0.03, +0.31], p 0.0330 over 102 pairs; over 24 units: [+0.03, +0.29], p 0.0380

On these pairs no verdict would read differently; the registered verdicts above stand.

R1 to R3 with every pair left out that has a cut-off copy that cannot be parsed under no rules or the D gate arm's final rules: 196 of 216 pairs kept.

- R1 would read Inconclusive.
  - D: +0.04 [-0.07, +0.15], p 0.5127 over 196 pairs; over 36 units: [-0.08, +0.16], p 0.5737
- R2 would read Confirmed.
  - catch: -0.15 [-0.23, -0.08], p 0.0002 over 196 pairs; over 36 units: [-0.24, -0.07], p 0.0028
  - false alarm: -0.19 [-0.28, -0.11], p 0.0000 over 196 pairs; over 36 units: [-0.29, -0.10], p 0.0007
- R3 would read Inconclusive.
  - scope and surrogate: -0.11 [-0.31, +0.09], p 0.3616 over 64 pairs; over 12 units: [-0.34, +0.11], p 0.4688
  - the other four kinds: +0.11 [-0.01, +0.23], p 0.0960 over 132 pairs; over 24 units: [-0.02, +0.24], p 0.1396

On these pairs R3 would read Inconclusive instead of Refuted; the registered verdicts above stand.

### Candidates that repeat a rule already held

- At the arithmetic stage the proposal repeated the number stage's rule word for word, so that gate tested a list holding the same rule twice: in the D gate arm and the false-alarm gate arm.

### False flags per sound report

Flags on the sound copy at any place, not only at the scored link, per test pair:

- no rules: 3.98 [3.69, 4.27]
- D gate arm, final = false-alarm gate arm, final = D gate arm, number = false-alarm gate arm, number: 2.24 [2.01, 2.46]; the change from no rules: -1.74 [-2.09, -1.39], p 0.0000 over 216 pairs; over 36 units: [-2.05, -1.44], p 0.0000
  - with every pair left out that has a cut-off copy: -1.31 [-1.62, -1.01], p 0.0000 over 156 pairs; over 36 units: [-1.62, -1.04], p 0.0000

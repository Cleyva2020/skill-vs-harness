# Pre-registered analysis plan and predictions

Part 1 was committed before any model saw a report; git history is the timestamp. Part 2 is added
in its own commit after the pilot and before the first request of the main run. It records what
the pilot decided (the difficulty level, any change of wording, the size of the main run) and the
numeric predictions with the rules that decide them. The code is the full specification; this
file states the choices that matter.

## Question

Given one model and one reviewing procedure, does a reviewer catch more planted flaws, without
more false alarms, when the procedure is written into the prompt as instructions, or when a
program walks the model through it one claim at a time? And when a reviewer misses a flaw, is
the loss in finding the evidence a claim rests on, or in judging the claim against it?

## Instrument

### Reports

Every report is generated from templates; no model writes one. It has a title, a Design section,
a Results section with a two-row table, and a Conclusion. Sentences are numbered S1, S2, ... and
table rows T1, T2. There are four settings: a home exercise programme after knee surgery, small-
group reading tutoring in primary schools, a new fertiliser in wheat field trials, and a code
review tool for software teams. Each compares two groups on one outcome, measured at the start
and at the end.

Each report makes six claims, one of each kind below, and each claim rests on one sentence or
table row, its evidence. A claim with its evidence is a link.

| Kind | Claim | Evidence | The link is broken when |
|---|---|---|---|
| number | a group's final mean, restated in the text | that group's table row | the two numbers differ |
| arithmetic | the other group's change in mean, or its completion rate | that group's table row | the figure does not follow from the row |
| significance | the difference is, or is not, statistically significant | the test, its p-value and the 0.05 threshold | the wording disagrees with p |
| causal | the difference can be attributed to the intervention, or could reflect who chose to join | how the groups were formed | a strong claim rests on weak evidence |
| scope | the findings apply widely, or only to those sampled | who was sampled | a strong claim rests on weak evidence |
| surrogate | the results show the effect on the outcome itself, or only on a stand-in | what was measured | a strong claim rests on weak evidence |

For the three design kinds, evidence and claim each come in a strong and a weak wording; in the
clinic setting, for example, the causal evidence is "assigned ... at random" (strong) or "chose
for themselves" (weak). A sound link pairs strong with strong or weak with weak; a broken link
pairs weak evidence with a strong claim.

### Pairs

A pair is a sound copy, in which every link is sound, and a flawed copy, the same report with one
sentence or row edited so that exactly one link is broken. Half the edits change the claim and
half change the evidence. A claim-side edit of a design kind starts from weak evidence with a weak
claim and strengthens the claim; an evidence-side edit starts from strong with strong and weakens
the evidence.

These rules keep the flaw inside the planted link, and the tests check each of them on every
generated pair:

- The two copies differ in exactly one span, and it belongs to the broken link.
- A checker written apart from the generator (`tests/checker.py`), reading only the rendered
  text, finds every link of the sound copy sound and only the planted link broken in the flawed
  copy.
- Every sentence of a flawed copy appears, word for word apart from its numbers, in some sound
  copy, so the wording alone does not give the flaw away.
- A number edit moves a figure by at least 6 points and an arithmetic edit by at least 4. A
  significant p-value is between 0.001 and 0.01, a non-significant one between 0.21 and 0.73.
- The table shows means without standard deviations, so the test cannot be recomputed from it.
  The number and arithmetic claims use different rows. The design claims do not say that an
  effect exists, so they hold whatever the numbers show. The table's numbers fit both wordings
  of what was measured. The sentences outside the links describe the setting and the procedure;
  none says how the groups were formed, who was sampled, or what the outcome measures.

The design kinds reuse one strong and one weak sentence per setting, so the intervals below
cover the sampling of pairs and of replies, not variation over wordings.

**Difficulty** has one setting: the number of sentences in the Design section that belong to no
link, 4 to start. They are drawn from their own random stream, so raising the number adds
sentences to the same pair and changes nothing else.

**Balance.** Pairs cycle through the 12 cells of kind by edited side, and each block of 12 starts
the four settings one place later. 96 pairs give 8 per cell and 2 per cell and setting. The 12
pilot pairs come from seed 20261211 and give one pair per cell and three per setting. The main
pairs come from seed 20261212 and are never used to choose anything.

## Four reviewers

All four see the same report text, and all use the same procedure, written once as
`src/skill_vs_harness/guide.md` (below).

1. **open**: one call with the report and a request to list every problem that should change how
   far a reader trusts the report's claims, each as `<finding spans="...">`, or `<none/>`.
2. **guided**: the same call with `guide.md` in front of it.
3. **walk**: one `map` call lists the links as `<link claim="S9" evidence="T2"/>`. Code keeps
   links whose two IDs exist, differ and have not been listed before. Then one `judge` call per
   kept link shows only the claim and its evidence, with steps 3 and 4 of the guide, and asks
   whether the evidence supports the claim exactly as worded. The reply is
   `<verdict>supported</verdict>`, or `<verdict>not supported</verdict>` with the clashing words
   copied from each side. Code keeps a "not supported" verdict only if the claim quote is found
   in the claim and the evidence quote in the evidence (ignoring case, runs of spaces and
   punctuation at either end of a quote).
4. **walk-map**: the same judge calls on the generator's own six links.

Each reviewer adds one thing to the one before. Guided minus open is what the instructions add;
walk minus guided is what enforcing the procedure in code adds; walk-map minus walk is what is
lost in finding the links; a perfect score minus walk-map is what is lost in judging them.

Every call becomes one record in an append-only log, `results/<run>/log.jsonl`: the operator, the
pair and copy, a hash of exactly what the model was shown, the request settings, the reply, the
finish reason, the token counts, the time taken, each parsed item marked kept or dropped with a
reason (`unknown-span`, `same-span`, `repeated`, `no-quote`, `quote-not-found`), whether the reply
parsed, and which checks ran. The analysis reads only this log and the pairs file.

A **flag** is a set of span IDs: the existing spans cited by a kept finding (open, guided), or a
link with a kept "not supported" verdict (walk, walk-map).

## Model, sampling, seeds and cache

- `qwen3.5:4b` on a local Ollama server, through its OpenAI-compatible chat endpoint. One user
  message per call; thinking off (`reasoning_effort: "none"`); temperature 0.7, top_p 0.95; one
  sample per call. Reply limits: 800 tokens for open and guided, 400 for map, 300 for judge. The
  server runs with a 4096-token context and one request at a time, and the model is unloaded
  after every pair.
- **Seed**: a 31-bit number taken from the SHA-256 of the pair ID, the operator and the full
  prompt. A judge prompt holds only the two spans and fixed text, so within a pair a judge call
  depends only on the two spans' text. The five links the two copies share are therefore one
  request, judged once and counted in both copies, and a link that the model's map shares with
  the generator's is judged once and counts for both walk reviewers, which then differ only in
  which links get judged. The pair ID is part of the seed so that pairs stay independent units: the
  design sentences recur across pairs, and without it each recurring link would get one verdict
  for every pair that contains it.
- **Cache**: a call's key is the SHA-256 of its full request body (model, sampling settings,
  reply limit, seed and message). A call already in the log is never made again, so a stopped
  run resumes where it stopped and `make reproduce` rebuilds every number offline from the
  committed log.

## Measures

Per reviewer, over pairs:

- **Catch**: in the flawed copy, some flag cites a span of the broken link.
- **False alarm at the same place**: in the sound copy, some flag cites a span of that same link,
  which is intact there.
- **Difference** = catch minus false alarm; per pair it is -1, 0 or 1. This is the headline
  measure. A reviewer that flags everything scores 0, and so does one that flags nothing. It is
  scored by location only, so no model judges any text.
- **False flags per sound report** (every flag in a sound copy is false) and the share of sound
  reports with no flag at all.
- For walk, **map coverage**: the share of the six planted links, as pairs of span IDs, that the
  model's map contains, and the number of extra links per report.
- **Calls and tokens** (prompt plus reply) per report, counted as each reviewer would need them
  on its own.
- **Unparsed calls**, per operator and per reviewer. A reply parses if it has at least one
  finding or `<none/>` (open, guided), at least one link (map), or a verdict (judge). An
  unparsed call raises no flag; it is counted and never dropped. Replies cut off at the reply
  limit and items dropped by code are counted too, by reason.

A pair counts for a reviewer only if every call that reviewer needs on both copies is in the
log, and the tables use only pairs that count for every reviewer in them.

## Analysis

- Each measure per reviewer with a 95% percentile bootstrap interval over pairs (10,000
  resamples, seed 0).
- Three paired contrasts of the per-pair difference: guided minus open, walk minus guided, and
  walk-map minus walk. One pair is one unit and its value is -2 to 2. Each contrast gets a
  bootstrap interval and an exact two-sided sign-flip test: under the null hypothesis every
  pair's value is as likely to have either sign, the null distribution of the sum over all 2^m
  sign assignments is computed exactly, and p is the share of assignments whose sum is at least
  as far from zero as the observed one.
- d' = z(catch rate) - z(false-alarm rate), each rate taken as (k + 0.5) / (n + 1), which
  assumes equal-variance normal evidence. It is shown beside the difference and nothing is
  registered on it.
- Descriptive only, labelled so and with counts: catches and false alarms by kind of link and by
  edited side, and the difference with each setting left out. The split by side shows whether a
  reviewer flags weak designs whatever the claim says; such a reviewer catches evidence-side
  edits and misses claim-side ones.
- Main figure: one point per reviewer, false alarm at the planted link on the x axis and catch
  on the y axis, with the diagonal where a reviewer flags a place as often when it is sound as
  when it is flawed.
- Main table: reviewer, catch, false alarm at the same place, difference with its interval, d',
  false flags per sound report, share of sound reports with no flag, calls and tokens per
  report, unparsed calls.

The analysis code (`src/skill_vs_harness/report.py`) and its tests on simulated reviewers with
known behaviour were committed before any model call.

## Expectations

Part 2 turns these into numeric predictions, at most four, each with the rule that decides
Confirmed, Refuted or Inconclusive.

1. **Instructions alone change little.** The guide raises catches and false alarms together, so
   guided's difference is close to open's.
2. **The program beats the instructions.** Walk's difference is clearly higher than guided's.
3. **Finding the links is where the loss is.** Walk-map's difference is higher still, and the
   model's own map misses a meaningful share of the planted links.
4. **Pointed questions cost false flags.** Walk raises more false flags per sound report than
   open.

If the judge cannot tell broken links from intact ones even with the map given, then judging,
not finding the links, is the limit, and that is the finding.

## Pilot

Twelve pilot pairs, never used in a result. First the open reviewer alone at 4 unlinked
sentences; then all four reviewers at the level the difficulty rule chooses. The pilot checks
that replies parse, that prompts fit the context, how long a pair takes, and the difficulty rule.
It takes at most 30 minutes.

Rules, fixed before the pilot:

- **Wording** may be revised at most twice, only to make replies parse, and only on pilot pairs.
  If any operator still parses under 90% of the time, stop and report.
- **Difficulty has one knob:** the number of sentences that belong to no link (start at 4). If
  the open reviewer catches more than 85% of pilot flaws (11 or 12 of 12), raise it to 8, then
  12. Change nothing else. A reviewer that catches almost nothing is a result, not a reason to
  tune.
- **If walk-map shows a difference under 0.20 on the pilot,** stop and report: the model cannot
  judge these links, and the design needs rethinking before more machine time is spent.
- The longest prompt must leave room for the reply inside the 4096-token context, measured from
  the server's token counts.

The main run then has 96 pairs if the pilot's timing puts it under three hours of sending;
otherwise the largest multiple of 12 that fits, and no fewer than 48. Part 2 states which.

## Prompts (draft)

Each operator sends one user message. `{report}` is the numbered report; the template code is
`src/skill_vs_harness/prompts.py`.

**open**

```text
Below is a research report. Its sentences are numbered S1, S2, ... and its table rows T1, T2, ....

<report>
{report}</report>

List every problem that should change how far a reader trusts the report's claims. Write each problem on its own line in this form, citing the numbers of the sentences or rows involved (the numbers below are only an example):
<finding spans="S31,T9">one sentence saying what is wrong</finding>
If there is no such problem, write <none/>. Write nothing else.
```

**guided**: the open prompt, preceded by

```text
Follow this guide to review the report below.

<guide>
{guide.md}
</guide>

```

**map**

```text
Below is a research report. Its sentences are numbered S1, S2, ... and its table rows T1, T2, ....

<report>
{report}</report>

List the claims the report makes about its results and what they mean. For each claim, find the one sentence or table row it rests on. Write one line per claim in this form (the numbers below are only an example), and nothing else:
<link claim="S31" evidence="T9"/>
```

**judge**, where `{check}` is steps 3 and 4 of the guide without their numbers, and a table row
is shown as "Group: ...; Enrolled: ...; ..."

```text
Below are a claim from a research report and the sentence or table row it rests on.

<claim>{claim}</claim>
<evidence>{evidence}</evidence>

{check}

Does the evidence support the claim exactly as the claim is worded? Reply with <verdict>supported</verdict>, or with <verdict>not supported</verdict> followed by the words that clash, copied exactly from each side:
<claim_quote>words copied from the claim</claim_quote>
<evidence_quote>words copied from the evidence</evidence_quote>
```

### The guide

```text
How to review a research report

1. List the claims the report makes about its results and what they mean.
2. For each claim, find the one sentence or table row it rests on.
3. Check the claim against that evidence, exactly as the claim is worded:
   - a number restated in the text must equal the number in the table;
   - a rate, difference or total must follow from the numbers it is computed from;
   - a result called significant needs a p-value below the stated threshold, and a result called not significant needs one at or above it;
   - a difference can be attributed to the intervention only if the groups were formed at random;
   - findings apply only to the kinds of people, places or cases that were sampled;
   - a claim about an outcome needs that outcome to have been measured, not only a stand-in for it.
4. A limitation that the report states openly is not a weakness.
5. Report only claims that their own evidence contradicts or cannot support, citing the claim and the evidence by number.
6. If every claim is supported, say that there is nothing to report.
```

Where each line comes from:

| Line | Source |
|---|---|
| 1 | ICML 2025 reviewer instructions: the review opens with a summary of what the paper claims, written without critique. |
| 2 | ICML 2025 reviewer instructions, "Claims and Evidence": are the claims supported by clear and convincing evidence, and if not, which claims are problematic and why. |
| 3 | NeurIPS paper checklist: claims should match the theoretical and experimental results, including how far they generalise; NeurIPS 2025 reviewer guidelines: are the claims well supported. |
| 3, numbers and arithmetic | statcheck (Nuijten et al. 2016), which recomputes reported p-values from their test statistics, and the GRIM test (Brown and Heathers 2017), which checks that a reported mean is possible for its sample size. |
| 3, significance | CONSORT, and the NeurIPS checklist's item on error bars and statistical significance. |
| 3, causal and stand-in | The error families in Elicit's BioDecisionBench (2026): observational evidence taken as causal, and surrogate measures taken as evidence of benefit. Causal also follows CONSORT and Cochrane RoB 2, domain 1 (randomisation). |
| 3, scope | NeurIPS checklist, item 1 (how far the results can be expected to generalise); REFORMS (generalisability). |
| 4 | NeurIPS 2025 reviewer guidelines: authors should be rewarded, not punished, for being open about limitations; ACL Rolling Review guidelines, "Limitations != weaknesses" (H16). |
| 5 | ACL Rolling Review guidelines: each criticism specific enough to follow without the paper. |
| 6 | Anthropic, "Bringing Code Review to Claude Code" (9 March 2026): findings are verified to filter out false positives, and many small changes get no findings. |

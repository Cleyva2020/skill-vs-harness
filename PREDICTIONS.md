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

## Part 2: after the pilot

Committed after the pilot and before the first request of the main run. The pilot ran twice on
the 12 pilot pairs: first on the generator described in part 1, then, after an independent check
of the generator led to the fixes below, on the pairs from the fixed generator. Its pairs and logs
are in `results/pilot-f*` (first) and `results/pilot2-f*` (second), and none of them is used in a
result.

### First pilot

- **Difficulty.** The open reviewer caught 11 of 12 pilot flaws with 4 unlinked sentences and 11
  of 12 with 8, so the number rose to 12, where it caught 10 of 12.
- **Wording.** 1 of the first 10 map replies parsed: the model wrote the tag in square brackets,
  or plain sentences citing the spans. The map wording was revised (revision 1 of the 2 allowed;
  the new wording is below), and all 12 map replies after it parsed. Every reply of the other
  operators parsed.
- **Memory.** Within one pair the server grew from 4.0 to 6.5 GB, past the 6 GB allowed on this
  machine, and a guard stopped the run inside pair 6. The model is now unloaded after each
  reviewer of each pair, not after each pair as part 1 says.

### What changed in the generator, and why

An independent check of 240 pairs at each difficulty level, written from part 1 without the
generator's code, found four problems: edited figures that could give a flaw away on their own, a
difficulty setting that changed more than it says, and two kinds of claim that a careful reviewer
could fairly flag even in a sound copy.

- **Edited figures could look odd on their own.** A number or arithmetic edit could show a
  figure no sound copy shows, such as a mean that falls, a rise of more than 20 points, or a
  completion rate of 100%. Every edited figure is now drawn again from the range a sound copy draws
  it from (a start of 40 to 60, a rise of 2.0 to 20.0, 80 to 160 enrolled with 3 to 12 dropouts)
  until it is far enough from the original. A test checks every figure of every copy against these
  ranges. On the test's 240 pairs (seed 11), the old generator fails it on 11 of 20 evidence-side
  number edits, 11 of 20 evidence-side arithmetic edits, 8 of 20 claim-side number edits and 2 of
  20 claim-side arithmetic edits; the new one fails it on none, and no sound copy fails it.
- **Order.** Part 1 says that raising the number of unlinked sentences changes nothing else. It
  reordered the Design section: from 4 to 8, the sentences both levels share came in a different
  order in all 240 of the test's pairs, and the three linked design sentences in 203 of them. A
  pair now orders its three design sentences and all twelve unlinked sentences once, and a level
  shows the first n unlinked sentences of that order, so raising the level inserts sentences
  without moving any other. A test checks this across 4, 8 and 12.
- **Scope claims said more than their strong evidence.** "Adults of any age" rested on patients
  aged 18 to 85, and "in general" on state schools only or on 25 companies. Each strong scope
  claim, the farm one included, now says exactly what its strong evidence supports, for example
  "The findings apply to adults aged 18 to 85 recovering from knee surgery in hospitals across the
  country."
- **Surrogate claims presupposed an effect** ("The results show the programme's effect on ..."),
  even in reports whose difference is not significant. They now say what the results are about:
  "These results are about how far patients can walk without pain", or "These results are about
  knee movement; walking was not measured."

### Second pilot

On the pairs from the fixed generator, with the revised map wording, unloading the model after each
reviewer of each pair.

- **Difficulty.** The open reviewer caught 12 of 12 flaws with 4 unlinked sentences, 11 of 12 with
  8 and 11 of 12 with 12. The rule allows no level above 12, so the main run uses 12. At 12 the
  open reviewer also flagged the same place in 10 of 12 sound copies, so its difference was 0.08:
  finding the planted place is easy at every level, while telling a broken link from an intact one
  is not.
- **Memory.** The server's largest size, sampled every 10 seconds, was 5.5 GB, under the 6 GB
  limit.
- **Timing.** The open reviewer took 13.5 seconds per pair and the other three 42 seconds,
  unloading included, so a pair takes about 56 seconds and 96 pairs about 1.5 hours of sending.
- **Walk-map.** Its difference on the 12 pairs was 0.58, above the 0.20 stop line.

Parsing, replies cut off at the reply limit, and prompt length, over all second-pilot calls (by
the server's token counts; the context is 4,096 tokens):

| Operator | Calls | Parsed | Cut off at the reply limit | Reply limit | Longest prompt |
|---|---|---|---|---|---|
| open | 72 | 72 | 0 | 800 | 689 |
| guided | 24 | 23 | 1 | 800 | 953 |
| map | 24 | 24 | 0 | 400 | 720 |
| judge | 110 | 110 | 0 | 300 | 364 |

The reply that was cut off reasoned inside an unclosed finding tag until the limit, so it counts
as a call that raised no flag. The longest prompt and its reply limit use 1,753 of the 4,096
tokens. No wording was changed after the first pilot's revision.

The four reviewers on the 12 pilot pairs at 12 unlinked sentences (descriptive; the pilot is never
used in a result):

| Reviewer | Catch | False alarm at the same place | Difference | False flags per sound report |
|---|---|---|---|---|
| open | 11/12 | 10/12 | 0.08 | 3.58 |
| guided | 12/12 | 7/12 | 0.42 | 2.17 |
| walk | 7/12 | 4/12 | 0.25 | 2.17 |
| walk-map | 11/12 | 4/12 | 0.58 | 2.42 |

The model's own map held 0.42 of the planted links, with 1.2 extra links per report. On these 12
pairs guided minus open was 0.33 (p = 0.125), walk minus guided -0.17 (p = 0.625), walk-map minus
walk 0.33 (p = 0.125), and walk minus open on false flags per sound report -1.42.

### Prompts used in the main run

Open, guided and judge as in part 1. Map, after its one revision:

```text
Below is a research report. Its sentences are numbered S1, S2, ... and its table rows T1, T2, ....

<report>
{report}</report>

List the claims the report makes about its results and what they mean. For each claim, find the one sentence or table row it rests on. Reply with nothing but one tag per claim, each on its own line, written exactly like these two examples, with angle brackets, a slash at the end and one number in each field (the numbers are only an example):
<link claim="S31" evidence="T9"/>
<link claim="S32" evidence="S30"/>
Do not restate the claims or explain them.
```

### Main run

96 pairs from seed 20261212 with 12 unlinked sentences (`make pairs-main FILLERS=12`), sent with
`make send-main`. The second pilot's timing puts this at about 1.5 hours of sending, under three,
so the main run keeps all 96. The pairs are committed before the first request. The report gives,
per operator, unparsed calls, replies cut off at the reply limit and items dropped by code, as for
the pilot.

### Predictions

D is catch minus false alarm at the same place, per pair (-1, 0 or 1). Each prediction compares
two reviewers on the same main-run pairs, reviewer a minus reviewer b. p is the exact two-sided
sign-flip p of part 1, and an interval is the 95% bootstrap interval over pairs. The four
expectations of part 1 keep their direction, although the pilot points against the first, second
and fourth: an expectation that the main run refutes is a finding. `verdict` in
`src/skill_vs_harness/report.py`, committed before this part, applies these rules, and the
main run's report prints each verdict.

1. **Instructions alone change little.** Guided minus open, on D. Confirmed if p is at least 0.05
   and the mean is within 0.10 of zero; Refuted if p is under 0.05; Inconclusive otherwise.
2. **The program beats the instructions.** Walk minus guided, on D. Confirmed if the mean is
   above 0 with p under 0.05; Refuted if it is at or below 0; Inconclusive otherwise.
3. **Finding the links is where the loss is.** Walk-map minus walk, on D, decided by the same rule
   as 2. Map coverage is reported beside it.
4. **Pointed questions cost false flags.** Walk minus open, on false flags per sound report,
   paired over pairs. Confirmed if the mean is above 0 and its interval excludes 0; Refuted if
   the mean is at or below 0; Inconclusive otherwise.

## Note on the main run, added during it

Committed on 2026-12-10 after 51 of the 96 main pairs had run, and before any further request.

The main run stopped twice. At 04:47 the memory watchdog stopped it, when the machine's free
memory fell to 29% because of other work on the machine. It resumed from the cache at 04:48, with
46% free. At 04:57 the size guard stopped it, when the server reached 6.1 GB, over the 6 GB
budget. That happened inside the walk reviewer on main-052: the model's map of one copy listed 10
links, so the walk reviewer made 12 requests with no unload in between, and the server grew from
4.1 to 6.1 GB.

From then on the runner unloads the model after every four requests as well as after each
reviewer of each pair (commit d07cc9c). Pairs main-001 to main-051, and the calls of main-052
made before the stop, ran under the old rule, which unloaded after each reviewer only. No request
changed: the model, the prompts, the sampling settings and the seeds are the same, and no call
already in the log is made again. The report gives each reviewer's difference on the pairs
finished before the change and on those finished after it, as a description with no verdict.

## Part 3: Claude models

Committed on 2026-12-10, before any request to a Claude model, pilots included. Parts 1 and 2 and
the note above are unchanged.

### The question

Does the order between the guide and the program change once the model can build the map the
program needs? The small model's own map held 0.48 of the planted links, its program lost to the
guide by 0.27, and with the true links the same program was the best of the four reviewers.

### Models and calls

- **Models**, one at a time, in this order: `claude-haiku-5-5`, `claude-sonnet-5-5`,
  `claude-opus-5-5`, `claude-fable-5-2`, always by the full model id.
- **Tool.** Claude Code 2.1.337, the command-line tool, whose path the runner takes as an
  argument. One call is one fresh conversation with one user message and no tools:

  ```
  claude -p <prompt> --model <model id> --tools "" --system-prompt "" --setting-sources ""
         --effort low --output-format json --no-session-persistence --strict-mcp-config
  ```

  It runs from an empty temporary folder outside the repository, with only these environment
  variables: `HOME`, `USER`, `LOGNAME`, `PATH=/usr/bin:/bin` and `TERM=dumb`. No MCP server, no
  user, project or local setting, no saved session and no file of the repository reaches a call.
- **System message:** empty, the shortest the tool accepts, and the same for every call. The
  local model had none. The tool adds 592 tokens of its own to every call (its token counts for
  an 8-token prompt), which the client can neither see nor change.
- **Sampling:** the tool's defaults. Temperature, top_p and the seed cannot be set. The seed of
  part 1 stays in the request body, unsent, so that each pair's calls stay its own calls, as for
  the local model.
- **Thinking:** `--effort low`, the lowest of the tool's five levels (low, medium, high, xhigh,
  max). Thinking tokens are recorded per call.
- **Reply limits:** none. The tool's only limit, an environment variable, turns a reply that
  reaches it into an error that returns no reply, after four attempts. So no limit is set, and a
  reply without the required tags counts as unparsed, as before.
- **Same prompts, same parsing, same scoring** as the small model, the revised map wording of
  part 2 included.
- **Per call** the log records the tool's version, the model the tool reports having used, and
  the tool's own token counts: input, cache creation, cache read, output and thinking. A reply
  from any model other than the one requested counts as an error.
- **Errors.** A call that returns an error, a usage limit or a rate limit included, stops the run
  at once. It is not logged and the client does not retry it; the tool may retry on its own. The
  log stays append-only, and a resume never sends a logged call again.
- At most 4 calls in flight. `make run` still sends nothing, and the tests never call a model.

These settings were found with three throwaway calls to `claude-haiku-5-5` before this part: one
for the system message, the thinking setting and the setting sources, one for the reply limit,
and one to see whether turning skills off changes the tool's own tokens (it does not). They are
not data and are not kept.

### Pairs and the go rule

- **Pilot:** the 12 second-pilot pairs at 12 unlinked sentences (`results/pilot2-f12`), all four
  reviewers, logged in `results/<model id>-pilot/`.
- **Main run:** the same 96 main pairs as the small model, so every comparison is paired with
  it, logged in `results/<model id>/`. The calls and tokens of the Haiku pilot are reported
  first, and the number of pairs per model (96, or the first 48 for the two largest) is set from
  that cost before any main run.
- **Go for a model's main run** when its pilot shows that every operator parses at least 96% of
  its replies, and not all four reviewers have a difference of 11 or 12 out of 12. If all four
  do, the model is at the ceiling: it gets no main run, and the report says so.

### Predictions for the Claude models

D, p and intervals are as in part 2. Each prediction is decided for each model that gets a main
run, on that model's main run.

1. **L1. A larger model builds the map.** Map coverage is at least 0.80 (small model: 0.48), and
   walk-map minus walk on D is smaller than the small model's 0.375. Confirmed if coverage is at
   least 0.80 and the upper end of the contrast's 95% interval is below 0.375. Refuted if
   coverage is below 0.60 or the contrast's mean is at or above 0.375. Inconclusive otherwise.
2. **L2. The guide still helps, and it helps through false alarms.** Guided minus open on D.
   Confirmed if the mean is above 0 with p under 0.05. Refuted if the mean is at or below 0.
   Inconclusive otherwise. Untestable (ceiling) if the open reviewer's difference in the main run
   is 0.90 or more. Beside it, with no verdict: the change in catches and the change in false
   alarms, overall and by kind of flaw. On the small model the gain was 20 fewer false alarms and
   2 fewer catches, nearly all on scope and surrogate.
3. **L3. Once the model builds the map, the program is no worse than the guide.** Walk minus
   guided on D (small model: -0.27). Confirmed if the mean is at least -0.10 and the lower end of
   its 95% interval is above -0.27. Refuted if the mean is at or below -0.27. Inconclusive
   otherwise.

One figure, as a description: walk minus guided against map coverage, one point per model, the
small model included.

## Note on part 3, added after a second read of the main run

Added on 2026-12-10, while the Haiku pilot ran and before any of its results were read. Part 3's
question says that with the true links the program "was the best of the four reviewers". It had
the highest difference, 0.45, but its lead over guided, 0.10, is not clear (p = 0.27, computed
after the main run and not registered). Nothing else in part 3 changes, L1 to L3 included.

## Note on a second reading, added before the Claude main runs

Added on 2026-12-10, after the Haiku pilot's calls and before any of its replies were read, and
before any main-run request to a Claude model. For each Claude model's main run, L1 to L3 keep
the scoring and the verdicts registered in part 3. Beside each verdict the report shows the
verdict under one second reading, and the README says so if any differs: an open or guided
finding whose text ends on an approval is not a flag. Walk and walk-map flags are judged
verdicts and do not change.

The rule is `ends_on_approval` in `report.py`, with tests:

- **The end of a finding** is its text after the last sentence end, the last semicolon, or the
  last of the words but, however, yet, though, although, whereas and while.
- **The end approves** when it holds an approval word or denies a problem, and holds no negation
  or problem word.
  - Approval words: correct, correctly, accurate, accurately, consistent, supported, valid,
    sound, fine, justified, appropriate, verified, match, matches, matched, matching, follows,
    aligns, satisfies, "checks out".
  - Denials: "no" or "not a" before contradiction, error, issue, problem, discrepancy,
    inconsistency, flaw, weakness or concern ("no contradiction here", "not a weakness"); "does
    not represent a problem" and the like; "does not contradict"; "rather than an unsupported
    claim" and the like.
  - Negations and problem words: not, no, never, cannot, without, rather, despite, -n't, and
    words that start with incorrect, inconsisten, inaccura, invalid, unsupported, unjustified,
    mismatch, contradict, overstat, overclaim, exaggerat, mislead, undermin, violat, impossib,
    confus, error, flaw, problem, issue, discrepanc, weakness, unclear, ambigu or fail. The
    denials and the reports' own wording ("not significant", "not statistically significant",
    "no significant", "not measured", "not studied") do not count.

The rule was fixed on the small model's main run, after its results. There it marks 4 of open's
639 findings and 47 of guided's 459. Read by hand, all 47 of guided's end by approving the claim
they discuss, nine of them after withdrawing an objection (main-030 ends "So no contradiction
here."). Open's 4 include main-073's catch of S17, which ends by approving S18, so the rule drops
that real catch. Read this way, the small model's four verdicts do not change (the last column
of the verdict table in `results/main/report.md`).

## Note adding L4, written after the Haiku pilot

Added on 2026-12-10, after the Haiku pilot and before any main-run request to a Claude model.
Nothing above changes. L4 is decided on each Claude model's main run, as L1 to L3 are.

**L4. A broken link is harder to map than the same link when sound.** For each pair, take the
planted link that the flawed copy breaks. Is it in walk's map of the sound copy, and is it in
walk's map of the flawed copy (strict parsing, as scored)? Confirmed if it is in the sound copy's
map only in more pairs than in the flawed copy's map only, with a two-sided exact sign test p
under 0.05. Refuted if the flawed-only pairs are as many or more. Inconclusive otherwise.
Control, with no verdict: the same comparison for the five links left intact in each pair. If it
holds, the step that decides where to look is itself misled by the flaw, which can keep walk
below walk-map even when coverage is high (L1). Expected: Confirmed for Haiku and Sonnet; for the
two largest, too few such pairs to decide.

L4 was written from these counts, which the repository's code gives (each run's report now
carries them, computed after its results):

- Small model, main run: the broken link is in the sound copy's map in 49 of 96 pairs and in the
  flawed copy's in 37; in the sound copy's only in 24, in the flawed copy's only in 12, p =
  0.065. Of the 480 intact links, 75 are in the sound copy's map only and 76 in the flawed
  copy's only. By kind, sound only and flawed only: scope 9 and 0, causal 3 and 0, arithmetic 1
  and 4, number 4 and 1, significance 4 and 4, surrogate 3 and 3.
- Haiku pilot: 11 and 8 of 12; sound only 3, flawed only 0 (p = 0.25); of the 60 intact links,
  1 and 3.

**One more column beside each Claude verdict, as a description with no verdict:** p with each
group of pairs that show the same flaw word for word counted once. In each setting the pairs of
one design kind (causal, scope, surrogate) form one unit, as in the main report's second look,
and every other pair is a unit of its own.

## Note on the edited-span reading, added after the Haiku main run

Added on 2026-12-10, after the Haiku main run and before any main-run request to Sonnet. Nothing
above changes: L1 to L4 keep their scoring and their verdicts.

**What is added.** Beside L2 and L3, each Claude model's main-run report shows the same contrast
on the edited span, as a description with no verdict. A catch then needs a flag that cites the
span the edit changed, and a false alarm a flag that cites that span in the sound copy; the
registered measure counts a flag on either span of the broken link. The table also gives each
reviewer's catches and false alarms counted this way. It is `edited_beside` in `report.py`, with
tests. The small model's report already shows this reading beside P1 to P3, computed after its
results, and it does not change.

**Why.** Scoring by place counts a stronger reader's real but unplanted objections as false
alarms. On the Haiku main run, guided raised 51 false alarms. Read by hand, about 2 of them judge
the planted link broken. About 14 object to the link's claim on other grounds that are real
faults of the generated sound reports: "any difference can be attributed" after a test that is
not significant, a large gap between the groups at the start under random assignment, or a p
value that cannot follow from the table's means. The rest cite one of the link's spans, most
often a table row, for another problem, such as unequal dropout. Such objections land on open
and guided, which read the whole report, and hardly on walk's judge, which sees two spans. On
the edited span, guided's false alarms fall from 51 to 30, and walk minus guided is -0.06
[-0.21, 0.08] (p 0.48), where the registered reading gives 0.16 [0.00, 0.31] (p 0.077).

**One more line in every report with walk, also computed after the results.** A "not supported"
verdict counts only if it quotes both spans exactly. Each report now says what walk and walk-map
would score without that rule. On the Haiku main run, walk would catch 81 with 18 false alarms
(76 and 16 as registered) and walk-map 96 with 12 (89 and 11); the rule dropped 14 verdicts. On
the small model's main run, walk would catch 52 with 44 (46 and 39) and walk-map 94 with 46 (82
and 39); the rule dropped 90.

## Part 4: the reviewer writes its own rules

Committed on 2026-12-10, before any request of this part to a model, its pilot's included. Parts 1
to 3 and the notes above are unchanged. The code of this part is `src/skill_vs_harness/refine.py`,
tested offline with a simulated model in `tests/test_refine.py`.

### The question

Can the small model write its own reviewing guide from a log of its checked mistakes, and what does
it learn that way: to catch more, or to flag less?

### Settings and their split

- Twelve settings: the four of part 1 and eight new ones in `settings2.json`, in the same form.
  Before this part, `claude-haiku-5-5` with the judge prompt read the three links each setting can
  show in each design kind (strong claim on strong evidence, weak on weak, strong on weak): 72 of
  72 verdicts were as expected on the new settings, and 30 of 36 on the original four
  (`results/settings-check`).
- In each design kind the eight new settings state their weak evidence in eight different ways,
  none of them the original wording. No sentence outside the causal evidence speaks of chance:
  strong scope evidence is a census of a small named population. Every outcome sentence says what
  the table's score is a score of.
- **Validation settings:** the four original ones (clinic, school, farm and software).
- **Training and test settings:** the eight new ones, taken in the order of `settings2.json` and
  shuffled by `random.Random(20261213).sample`. The first two are the training settings: bus and
  ageing. The other six are the test settings: market, household, office, cafe, warehouse and dog.

### Pairs

- 408 pairs from the existing generator, with 12 unlinked sentences. For each of the six kinds: 8
  training pairs (4 per training setting), 24 validation pairs (6 per validation setting) and 36
  test pairs (6 per test setting).
- A pair's id is `<role>-<setting>-<kind>-<i>`, where the role is training, validation or test
  and i counts from 0. Its generator seed is `20261214-<role>-<setting>-<kind>-<i>`. Pairs with an
  even i are edited on the claim and pairs with an odd i on the evidence, so within every setting
  and kind half are edited on each side.
- The pilot's 32 pairs are made the same way with seed 20261215: 8 per training setting for number
  and for scope, with ids that begin with `pilot-`. Pilot pairs never enter a result.

### The reviewer

The open reviewer of part 1 with its rules in front of it, shown the way the guided reviewer shows
its guide: one line of instruction, then a numbered list inside `<rules>` tags, then the open
prompt unchanged.

```
Follow these rules to review the report below.

<rules>
1. <the first rule>
2. <the second rule>
</rules>

<the open prompt of part 1, with the report>
```

With no rules the prompt is the open prompt, byte for byte. Its findings are parsed and scored as
in part 1.

### Stages

The six kinds arrive one at a time in the generator's order: number, arithmetic, significance,
causal, scope, surrogate. At each stage, for that kind:

1. The reviewer, with the current rules, reviews both copies of the kind's 8 training pairs.
2. The log of that review is built as below.
3. The same model is shown the current rules and the log, with the proposal prompt below, and
   asked for one rule of at most 40 words. A reply holds a rule if its first `<rule></rule>` pair
   holds 1 to 40 words; a longer rule is not cut and counts as no rule. If the reply holds no
   rule, the request is sent once more with a new seed. No rule, no edit: the stage ends with the
   rules as they were.
4. Gate: the reviewer reviews the kind's 24 validation pairs with the current rules, and again
   with the candidate added at the end of the list. A pair improves if its score, as the gate
   counts it (below), is higher with the candidate, and worsens if it is lower. The candidate is
   accepted when more pairs improve than worsen and a one-sided exact sign test gives p < 0.05: p
   is the chance of at least that many improvements if each pair that changed were as likely to
   worsen as to improve. Otherwise the rule is dropped.

### The log

One entry per copy: for each training pair, the sound copy's entry and then the flawed copy's, the
pairs in the order they are made (the first training setting's four, then the second's). Entries
are separated by a blank line. An entry shows the planted link's claim and evidence as they stand
in that copy, whether the reviewer flagged the link, and the checked result:

```
Claim: <the claim's sentence>
Evidence: <the evidence's sentence or table row>
You flagged it: yes
Result: caught
```

The reviewer flagged the link if one of its findings, parsed as in part 1, cites the claim's span or
the evidence's span: the rule by which part 1 scores catches and false alarms. The result is caught
or missed on a flawed copy and false alarm or rightly silent on a sound copy. The log says where
and whether, never why: it holds no finding's text, no reason and nothing about what the edit
changed.

### The proposal prompt

The current rules go where it says `{rules}`, numbered as in the reviewer's prompt, or as "None
yet." when there are none. The log goes where it says `{log}`.

```
You review research reports for problems. Below are the rules you now follow and a log of your reviews of one kind of link: a claim and the sentence or table row it rests on. Each link appears twice in a row, first as it stands in a sound report, then as it stands in a copy of that report in which the link is broken. Each entry gives the claim, its evidence, whether you flagged the link, and the result: caught (broken, and you flagged it), missed (broken, and you did not), false alarm (sound, and you flagged it) or rightly silent (sound, and you did not).

<rules>
{rules}
</rules>

<log>
{log}
</log>

Write one new rule, of at most 40 words, that would have avoided the mistakes in this log without losing its catches. Reply with nothing but the rule, inside <rule></rule> tags.
```

### The gates and the two arms

- A pair's score is catch minus false alarm at the same place (**D gate**), or false alarm alone,
  where fewer is better (**false-alarm gate**).
- Two arms, one per gate. An arm's rules grow only by the candidates its own gate accepts.
- The arms share every reply until their rules first differ: a call is looked up by its request,
  and both arms make the same requests while their rules are the same.
- For every candidate in either arm, the record holds the decision of three gates, each with its
  counts of pairs improved and worsened and its p: the two above, and a third that counts catches
  alone. The third gate has no arm.

### Model and calls

- `qwen3.5:4b` with the settings of the main run: temperature 0.7, top_p 0.95, thinking off, at
  most 800 tokens per reply for reviews and for proposals, and a seed per call from the call's
  identity (for a proposal: the stage, the attempt and the prompt).
- One call at a time, the 6 GB cap on the server, and the model unloaded after every two requests
  (in the main run, an unload followed the open reviewer's two calls on each pair).
- Every call is logged as in part 1. A proposal's record also holds its attempt, its reply and the
  rule taken from it.
- Commands: `python -m skill_vs_harness.refine pilot --dir results/part4-pilot --send --unload`
  for the pilot, and `python -m skill_vs_harness.refine run --dir results/part4 --send --unload`
  for the run, with `--every` for the last measurement below. Without `--send` nothing is sent.
  `make run` still sends nothing, and the tests never call a model.

### Measured on the test pairs

D, catches, false alarms at the same place and false flags per sound report, all by kind; the
number of rules and their length in words. In this order, so that the verdicts come first:

1. no rules, which is the open prompt;
2. the hand-written guide of the main run, which is the guided prompt;
3. each arm's final rules, the D gate arm first;
4. then, if the time limit allows, each arm's rules after every accepted rule.

A set of rules already measured is not measured again, since calls are looked up by request.

### Pilot

- The reviewer with no rules reviews the 32 pilot pairs: 16 of number and 16 of scope, from the two
  training settings. Then come 10 rule proposals, five per kind, each with no rules and the log of
  8 of that kind's 16 pairs. The 8 for proposal j of a kind (j from 0 to 4) are drawn with
  `random.Random("20261215-<kind>-<j>").sample`.
- A proposal is the step of a stage: one request, and one retry if the reply holds no rule.
- **Go** if at least 9 of the 10 proposals hold a rule within the word limit. Beside it, with no
  verdict: how many hold one at the first reply.
- If not, the proposal prompt may be changed once and the pilot repeated on new pairs; a second
  failure ends this part, with that as its result.
- The pilot times its calls and reports the hours the whole run would take: its seconds per call,
  unloading included, times the run's 3096 calls at most. That is two arms of six stages at 114
  calls each at most (16 training reviews, 2 proposals and 96 validation reviews), and four sets of
  rules on 216 test pairs (432 calls each).

### Time limit

It is set after the pilot's timing, and appended to this part before the run's first request. If
it is reached, the report says which stages and measurements are complete and decides nothing
about the rest.

### Predictions

D, p and intervals as in part 2, with pairs as units. Beside each, with no verdict, the same
with one unit per setting and kind. "Final" is the arm's rules after the sixth stage. All
four are decided on the test pairs, whose settings no rule and no gate has seen.

How the values are computed: for each test pair, catch, false alarm at the same place and D are
scored as in part 1 for the two sets of rules compared. A pair's value is its change from no rules
to the final rules: -2 to 2 for D, and -1 to 1 for catches and for false alarms. The change is the
mean over pairs, with a 95% percentile bootstrap interval over pairs (10,000 resamples, seed 0) and
an exact two-sided sign-flip p, as in part 2. The size of a change is its absolute value. With one
unit per setting and kind, a unit's value is the sum over its 6 pairs: the mean stays the same, and
p and the interval are taken over the 36 units (12 for scope and surrogate together, 24 for the
other four kinds).

- **R1. The reviewer learns from its own log.** D gate arm, final rules against no rules.
  Confirmed if the difference in D is above 0 with p under 0.05. Refuted if it is at or below
  0, which includes the case where no rule is accepted. Inconclusive otherwise. Expected:
  Confirmed, at about even odds.
- **R2. What it learns is restraint.** In the D gate arm, from no rules to the final rules,
  false alarms at the same place fall by more than catches rise. Confirmed if the change in
  false alarms has its 95% interval below 0 and is larger in size than the change in catches.
  Refuted if catches rise by more than false alarms fall. Inconclusive otherwise. Untestable
  if no rule is accepted.
- **R3. Text holds the judgment lessons only.** In the D gate arm, the gain in D from no
  rules to the final rules is on scope and surrogate. Confirmed if the gain on those two
  kinds' test pairs is above 0 with p under 0.05 and the gain on the other four kinds' test
  pairs is not (mean at or below 0, or p at or above 0.05). Refuted if the gain on the other
  four kinds is above 0 with p under 0.05. Inconclusive otherwise. Untestable if no rule is
  accepted.
- **R4. A gate that counts one side teaches silence.** False-alarm gate arm, final rules
  against no rules: catches fall. Confirmed if the change in catches is below 0 with p under
  0.05. Refuted if it is at or above 0. Inconclusive otherwise. Untestable if that arm
  accepts no rule, or exactly the rules the D gate arm accepts.

With no verdict: every candidate on which the gates disagree, with its three counts; the
share of the hand-written guide's gain that the final rules recover; the no-rules reviewer on
the test pairs against the open reviewer of the main run (are the new settings easier or
harder); each accepted rule's effect on the five other kinds, with intervals (carried over,
or disturbed), where measured; D gained per rule and per word.

Also with no verdict: causal catches on the test pairs, for each set of rules measured, split by
whether the report's scope link is in its strong form (strong claim on strong evidence) or its
weak form. Since no sentence outside the causal evidence speaks of chance, this should show no
difference; it is there to show that.

Why these: the small model already flags nearly every report, so there is little left to
catch and much to stop flagging. A rule that only quiets the reviewer loses catches with the
false alarms; the D gate can see that and the false-alarm gate cannot. Scope and surrogate
are where a written rule moved this model before.

The report of this part gives the four verdicts, one table of kinds by measurement, and the rules
themselves.

### Amendment 1: a larger gate, and the gate's noise

Committed and pushed on 2026-12-10 after the text above and before any request of this part to a
model, the pilot's included. It changes two things and nothing else.

**The gate reads 48 validation pairs per kind, not 24.** That is 12 per validation setting instead
of 6, made the same way with i from 0 to 11, so the first six of each setting and kind are the
pairs described above. The run then has 552 pairs: 48 training, 288 validation and 216 test. A
stage is at most 210 calls (16 training reviews, 2 proposals and 192 validation reviews) and the
run at most 4248: two arms of six stages, and four sets of rules on the test pairs. The pilot's
estimate of hours uses 4248.

Why: the reviews with and without a candidate are separate draws at temperature 0.7, so a pair's
score can change when the rule changes nothing. The table gives the chance in 100 that a gate
accepts a rule. It was computed before any data of this part, from the main run's rates for this
model's open reviewer (82 catches and 67 false alarms per 100), with every review an independent
draw; `tests/test_gate_power.py` recomputes it.

| A rule that | D gate, 24 pairs | D gate, 48 | False-alarm gate, 24 | False-alarm gate, 48 |
|---|---|---|---|---|
| changes nothing | 3 | 3 | 2 | 3 |
| does what the hand-written guide did: false alarms 67 to 47, catches 82 to 80 | 18 | 34 | 29 | 56 |
| halves false alarms, 67 to 33, and keeps the catches | 49 | 81 | 67 | 94 |
| cuts false alarms to 17 and keeps the catches | 83 | 99 | 96 | 100 |
| quiets the reviewer: false alarms 67 to 20, catches 82 to 40 | 5 | 8 | 93 | 100 |

With 24 pairs the D gate would turn away half of the rules that halve false alarms. The
false-alarm gate accepts the same rule more often than the D gate, because a pair's false alarm
is one draw and its D is two: where the two arms accept different rules, part of the difference is
that. Pairs differ in difficulty, so independent draws overstate the noise, and the pilot measures
it.

**The pilot also measures the gate's noise.** After its proposals, the reviewer with no rules
reviews the 32 pilot pairs a second time: the same prompts, each call with a second seed (the
call's identity with the word `again` added), 64 more calls. Reported with no verdict: how many of
the 32 pairs change score between the two reviews, for each gate's score and by kind, and what
each of the three gates would decide if the second review were a candidate's. These calls enter
the pilot's timing.

## Note on Fable's main run (part 3), added during it

Committed on 2026-12-10 after 123 calls of the main run of claude-fable-5-2, and before any further
request.

The run stopped at 14:02:51, at its 124th call, when the command-line tool answered "Not logged
in": the tool's default sign-in had changed. It was not a usage limit. Nothing was logged for that
call, and the 123 calls in the log stand.

Calls 1 to 123 used the tool's default sign-in. The rest use a second config folder, signed in to
the same account, which the variable `CLAUDE_CONFIG_DIR` names. The client now passes that variable
on to the tool when it is set (`CALL_ENV` in `src/skill_vs_harness/client.py`), besides `HOME`,
`USER`, `LOGNAME`, `PATH` and `TERM`. Its value, a folder outside the repository, is given when the
run resumes and is not kept here. The requests are identical: the model, the prompts, the flags and
the seeds are the same, a request body holds no environment, and no call already in the log is made
again.

## Time limit of part 4, set after the pilot

Committed and pushed on 2026-12-10 after the pilot (`results/part4-pilot`) and before the run's
first request.

- The pilot met its rule: 10 of its 10 proposals hold a rule, all at the first reply.
- It made 138 calls in 0.23 hours, 5.9 seconds per call with unloading. At that pace the run's 4248
  calls at most take about 7.0 hours.
- **The time limit is 10.5 hours of running time**, one and a half times that estimate. Running
  time is the time a command of the run is running, summed if the run is stopped and started
  again.
- The stages and the first three measurements on the test pairs come first, in one command without
  `--every`. The last measurement, each arm's rules after every accepted rule, is the same command
  with `--every`: it is started only if running time is left, and stopped at the limit.
- The pilot's second review, read before the run: with no rules and nothing changed but the seeds,
  15 of the 32 pairs changed their D score (7 rose and 8 fell), 11 their false alarm (6 and 5) and
  6 their catch (2 and 4), and no gate accepted the second review. Independent draws at the
  pilot's own rates would change about 15 D scores, so Amendment 1's table is not too cautious.

## Part 5: the rerun on sound copies with no unplanned conflict

Committed on 2026-12-10, before any request of this part to a model. Parts 1 to 4 and the notes
above are unchanged, and so is every stored pair and log: `make reproduce` rebuilds exactly what it
rebuilt before and does not read part 5's folder.

### Why

The registered measure counts a flag at the planted link of a sound copy as a false alarm. After
parts 1 to 3, two reads found that some of those flags were fair:

- The generator drew the p-value, the start means and the changes independently, so 31 of the 96
  main-run sound copies show one of three clashes between spans (`clashes.py`; each run's report,
  "Clashes between spans in the sound copies").
- On the 65 sound copies with none of those three, the open reviewer of claude-opus-5-5 still
  flagged the planted link in 27 and claude-fable-5-2 in 24. Read by a rubric fixed before
  labelling, about half of those flags name a real inconsistency of three more forms: randomised
  groups unequal in size or start, a p-value that would need a spread of change per participant
  under 3 or over 50 points, and an outcome that counts review comments beside a sentence saying the tool suggests comments. The other half count
  a limitation the copy states against its claim, ask for a standard the copy does not claim, or
  misread it.

The six forms below sort the 96 stored sound copies into four groups. The open reviewers of
Opus and Fable flagged the planted link of the sound copy in:

| Sound copies | n | claude-opus-5-5 | claude-fable-5-2 |
|---|---|---|---|
| none of the six forms | 36 | 11 (0.31) | 9 (0.25) |
| one of the three new forms, no old clash | 29 | 16 (0.55) | 15 (0.52) |
| an old clash, not on the planted link | 15 | 4 (0.27) | 3 (0.20) |
| an old clash on the planted link | 16 | 16 (1.00) | 13 (0.81) |

In plain words: Opus's rate rises from 0.31 with nothing of the six wrong, to 0.55 with a new form,
to 1.00 with an old clash on the planted link, and Fable's follows it; the groups were formed after
the flags were seen, so this is a description, not a test.

So "false alarm" has partly been the instrument's fault: both models flag the planted link about
twice as often when the copy holds a new form. But they also flag it in a quarter to a third of
the copies that hold none of the six. This part asks the question again on sound copies built to
show none of the forms: how often does a reviewer flag a claim that is sound to a careful reader,
and what does the guide change?

### The six forms

`conflicts` in `src/skill_vs_harness/clashes.py` reads six forms in either copy of a pair, from the
rendered text alone. The first three are part 1 to 3's clashes, unchanged; the thresholds of the
last three were fixed before the open reviewers' flags were labelled.

| Form | Fires when | Spans |
|---|---|---|
| attributed | "Any difference ... can be attributed to" beside p at or above the threshold | causal claim, p-value sentence |
| start gap | groups formed at random, start means 10 or more points apart | both rows, how groups were formed |
| change gap | p at or above the threshold, changes 10 or more points apart | both rows, p-value sentence |
| imbalance | groups formed at random, start means 8 or more points apart, or sizes with \|n1 - n2\| / sqrt(n1 + n2) of 2.6 or more | both rows, how groups were formed |
| p misfit | the spread of change per participant that p, the two changes and the numbers completed imply (two-sided z-test) is outside 3 to 50 points | both rows, p-value sentence |
| tool makes outcome | the outcome counts review comments and a sentence says the tool suggests comments | those two sentences |

The p-misfit count depends on choices: it reads "numbers completed" as the table's second count
column (Completed, Tested, Measured or Reporting; 31 copies; 30 if the enrolled numbers are used);
10 copies imply a spread under 3 and 21 over 50; four sit on the band's edge once the rounding of
the printed p and means is allowed for (main-073, 084, 089, 093, all counted; three uncounted
copies, main-042, 059 and 077, could cross the edge the other way); and a band of 2 to 60 would keep
25. "Points" are the outcome's own unit, which in the farm setting is a grain yield in hundreds of
kilograms per hectare or a plant height in centimetres and not a 0 to 100 score, so the band is a
judgement about plausibility there as elsewhere.

On the 96 stored main-run sound copies: attributed 22, start gap 9, change gap 8, imbalance 25, p
misfit 31, tool makes outcome 9; 60 copies show at least one. Of the 65 copies with none of the
first three, 29 show one of the new three. They include all 13 copies whose flag the labels put
in category A, each with the form the label names (imbalance: main-004, 014, 026, 027, 062, 076,
080; p misfit: main-002, 006, 049, 065; tool makes outcome: main-023, 071, which also shows p
misfit). The other 16 hold a new form that no Claude open reviewer flagged at the planted link.
All three new forms are real when the copies are read: the sizes and start gaps are beyond what a
1:1 random split gives at these numbers, the p-values would need a spread of change under 3 or over
50 points, and the tool sentence and the comment count sit in the same report.

### Pairs

- `src/skill_vs_harness/consistent.py`, a second generator beside `reports.py`, which is not
  changed. It uses the same six kinds of link, the same four settings and sentences, the same
  rendering and the same edits (`reports.edit`); only the sound state is drawn differently:
  - **p from the table.** p is drawn as before; the two changes are then set so that a two-sided
    z-test with the numbers completed and a spread of 15 points per participant gives that p.
  - **Balanced random groups.** When the groups were formed at random, their sizes differ by at
    most sqrt(n1 + n2) and their start means by at most 2 points. Self-selected groups are drawn as
    before.
  - **A strong causal claim comes with a significant result.** As a consequence 74 of the 96 sound
    copies call the difference significant, against about half before.
  - **No tool sentence.** In the software setting "The tool suggests comments on each code change."
    is replaced by "The tool runs inside each team's code hosting service."
  - What construction cannot pin down (changes inside 2 to 20 points, balanced sizes inside 80 to
    160 enrolled) is drawn by rejection.
- 96 pairs, 12 unlinked sentences, seed 20261216, ids `part5-001` to `part5-096`, made by
  `make pairs-part5` and committed with this part in `results/part5/pairs.jsonl`. They are
  balanced as part 1's pairs are: 8 per cell of kind by edited side, 2 per cell and setting.
- `tests/test_consistent.py` checks, on these 96 pairs and on 480 more from another seed:
  - no sound copy shows any of the six forms;
  - each flawed copy differs from its sound copy only in the planted span, the checker finds only
    the planted link broken, and every form the flawed copy shows involves a span of the planted
    link;
  - the stored main-run pairs still regenerate byte for byte from `reports.py`, and the detector
    still counts the stored copies as above, so a detector that found nothing would fail.
- An edit can itself create a form on the planted link. In 14 of the 96 flawed copies it does: a
  p-value edit that no longer fits the table, four of them also beside the strong causal claim (6
  significance pairs); a table edit that changes a group's change or size (5 number and arithmetic
  pairs); and a strengthened causal claim beside a non-significant result (3 causal pairs). These
  point at the planted place, but they make some flaws easier to see than in part 1's pairs, so
  catches are not compared across the two generators.

### Reviewers, models and calls

- **qwen3.5:4b:** all four reviewers, as in part 1 and 2: the same prompts, sampling and reply
  limits (800 tokens for open and guided, 400 for map, 300 for judge), unloading as in the main
  run. Log: `results/part5/qwen3.5-4b/log.jsonl`.
- **claude-haiku-5-5:** all four reviewers, as in part 3. Log: `results/part5/claude-haiku-5-5/`.
- **claude-sonnet-5-5 and claude-opus-5-5:** open and guided only, as in part 3. Their walk and
  walk-map reviewers scored at or near the ceiling with no or almost no false alarm (Sonnet 0.97
  and 0.98 with 2 false alarms each; Opus 1.00 and 1.00 with none), so they are not run again.
  Logs: `results/part5/claude-sonnet-5-5/` and `results/part5/claude-opus-5-5/`.
- **claude-fable-5-2** is not run. Its open reviewer's false-alarm rate on these copies is forecast
  from Opus's: on part 3's 65 clean copies Fable flagged 24 where Opus flagged 27, so Fable's rate
  is forecast as 0.9 times Opus's. This forecast may be tested later or not at all.
- Commands: `python -m skill_vs_harness.run run --pairs results/part5/pairs.jsonl --log
  results/part5/<model>/log.jsonl --arms ... --send`, with `--unload` for the local model and
  `--claude <model id> --tool ...` for the Claude models.
- The code that decides S1 to S5 and prints part 5's report, `src/skill_vs_harness/part5_report.py`
  with its tests on simulated reviewers in `tests/test_part5_report.py`, is committed with this
  part, before its first request. It reads only the pairs, the logs, the stored main-run logs (for
  the table under "Why") and the labels of S1, and writes `results/part5/report.md` and
  `summary.json`. `make reproduce` rebuilds that report only once it is committed.

### Sizes

From the stored main runs (calls, and the time the calls themselves took):

| Model | Reviewers | Calls in part 3 or 1 | Call time | Seconds per call | Expected here |
|---|---|---|---|---|---|
| qwen3.5:4b | all four | 1486 | 1.56 h | 3.8 | about 1,500 calls, 1.6 h of calls, more with unloading |
| claude-haiku-5-5 | all four | 1300 | 1.97 h | 5.5 | about 1,300 calls |
| claude-sonnet-5-5 | open, guided | 384 of 1257 | 0.58 h | 6.6 and 4.3 | 384 calls |
| claude-opus-5-5 | open, guided | 384 of 1259 | 0.43 h | 5.0 and 3.1 | 384 calls |

Replies that reached the reply limit (finish reason "length") in the stored runs:

| Run | open | guided | map | judge |
|---|---|---|---|---|
| qwen3.5:4b, main run (limits 800 / 800 / 400 / 300) | 2 of 192 | 8 of 192 | 0 of 192 | 1 of 910 |
| qwen3.5:4b, part 4 (800 for open and guided, with rule lists in the prompt) | 145 of 2112 | 14 of 432 | | |
| Claude models (no limit) | 0 | 0 | 0 | 0 |

The limits are not raised. Part 4's cut-offs came with rule lists in the prompt; with part 1's
prompts 2 and 8 of 192 replies were cut off, and the cut-off replies were long reasoning, not
repetition. Keeping the limits keeps the local model's requests in part 1's form. Every comparison
is also repeated without the pairs in which a call of either reviewer compared was cut off or
could not be parsed.

### Predictions

D, catch, false alarm at the same place, p (exact two-sided sign flip) and the 95% bootstrap
interval over pairs are as in part 2, on the 96 part-5 pairs. A false-alarm rate is the share of
the 96 sound copies in which some flag cites a span of the planted link.

1. **S1. When the copy holds nothing, what does the flag cite?** Two readers classify each of
   Opus's open-reviewer false alarms at the planted link by the rubric below, each without the
   other's labels. The unit is one sound
   copy flagged at the planted link; each finding that cites a span of that link gets a category,
   and the unit is A if any of them is A, otherwise the category of the first such finding.
   - A: the finding names a real inconsistency between spans of the copy;
   - B: it counts a limitation the copy states against the claim;
   - C: it asks for a standard the copy does not claim to meet (adjusting for a chance imbalance,
     unequal dropout, clustering, and the like);
   - D: it misreads the copy;
   - E: anything else.
   For the six forms above the readers use the thresholds in the table; by construction no sound
   copy holds them, so an A here is an inconsistency of some other kind. The two readers are two
   model sessions that share no context, each given only this rubric, the copy and the reply; a
   person may stand in for either, and who read is recorded with the labels. The labels go into
   `results/part5/s1-labels.json` after Opus's open reviewer has run and before part 5's report is
   built: `{"readers": {"1": who, "2": who}, "labels": {"1": {pair id: category}, "2": {...}}}`,
   one category per unit for each reader.
   Confirmed if each reader puts fewer than 0.20 of the units in A; Refuted if each puts 0.20 or
   more; Inconclusive otherwise; Untestable if Opus's open reviewer raises fewer than 5 such false
   alarms. If S1 is not Confirmed, the false-alarm rates below are not read as reviewer error.
   Expected: Confirmed. Reported with no verdict: each reader's split of the units over B, C, D
   and E, and the share of units on which the two readers agree.
2. **S2. Flagging without instructions does not wait for something to be wrong.** On sound copies
   built to hold none of the six forms, Opus's open reviewer still flags the planted link in more
   than one in ten. Confirmed if the 95% interval of its false-alarm rate lies wholly above 0.10;
   Refuted if it lies wholly below 0.10; Inconclusive otherwise. Expected: Confirmed. Refuted would
   mean that on copies with nothing wrong the uninstructed reviewer is nearly silent, so its old
   flags were about the copies, not about the reviewer. Power, from the exact binomial over the 97
   possible counts with the report's own interval: Confirmed needs 17 or more of the 96 and Refuted
   4 or fewer. A true rate of 0.31 gives Confirmed 999 times in 1,000; a true rate of 0.18 gives
   Confirmed 57 times in 100 and Inconclusive otherwise; a true rate of 0.10 gives Inconclusive 95
   times in 100.
   Reported with no verdict beside it: the stored open reviewers' rates on the four groups of the
   table under "Why", and the part-5 open false-alarm rate of the small model, Haiku and Sonnet.
   The estimate and its interval are the result to quote. Two forecasts were written before the
   run, and they are scored by which is nearer the estimate:
   - 0.31: the stored rate on the 36 copies with none of the six forms, since those copies are
     like the new ones in everything the forms measure.
   - 0.18: written before the table above was counted, on the reasoning that the new copies also
     remove the small chance imbalances and size gaps of randomised groups that drew requests for
     adjustment, and that half of the stored flags on the 65 clean copies named a real
     inconsistency.
3. **S3. The guide removes it.** With the guide, Opus raises a false alarm on at most 2 of the 96
   sound copies and catches at least 94 of the 96 flaws. Confirmed if both hold; Refuted
   otherwise. Expected: 0 and 96. Nearly certain from part 3; it checks that the new copies did
   not break the guided reviewer.
4. **S4. The small model, P1 again.** Guided minus open on D, decided by P1's registered rule word
   for word: Confirmed if p is at least 0.05 and the mean is within 0.10 of zero; Refuted if p is
   under 0.05; Inconclusive otherwise. Expected: a difference of about +0.20 with the interval's
   lower end near zero, so Refuted narrowly or Inconclusive. Power, from the main run: the per-pair
   difference has a standard deviation of 0.80, so with 96 pairs the standard error is 0.082 and
   the difference detectable with 80% power is 0.23. If the true difference is 0.20, p falls under
   0.05 about 68 times in 100, and Inconclusive is the likely outcome otherwise.
5. **S5. Haiku, L3 again.** Walk minus guided on D, decided by L3's registered rule: Confirmed if
   the mean is at least -0.10 and the interval's lower end is above -0.27; Refuted if the mean is
   at or below -0.27; Inconclusive otherwise. Expected: Confirmed, with a difference between 0.03
   and 0.10.

Reported with no verdict:

- every reviewer's catches, false alarms at the same place and D, for every model;
- P2 to P4 for the small model and L1, L2 and L4 for Haiku, each with the outcome its registered
  rule would give, as a description;
- calls and tokens per report for every reviewer, beside every comparison;
- replies cut off at the limit or not parsed, per reviewer, and every comparison repeated without
  the pairs in which a call of either reviewer compared was cut off or not parsed;
- no comparison with a run of parts 1 to 4 gets a verdict; S2's line of 0.10 is fixed here and
  is not recomputed from them.

### Done

This part closes the question of the unplanned conflicts in the sound copies. Nothing is added
after it, except, if wanted later, Fable's open and guided reviewers on the same pairs.

# S1: who read, and what they were given

The units are the 29 sound copies in which the open reviewer of claude-opus-5-5 flagged a span of
the planted link (part 5 of PREDICTIONS.md, S1).

## The registered reading: `s1-labels.json`

Two model sessions that shared no context, one of claude-opus-5-5 (reader 1) and one of
claude-sonnet-5-5 (reader 2). Each was given only the text of S1 and of "The six forms" as
registered in PREDICTIONS.md, and for each unit the pair id, the spans of the planted link, the
sound copy and the open reviewer's reply. Neither saw the other's labels.

| Reader | A | B | C | D | E |
|---|---|---|---|---|---|
| 1, claude-opus-5-5 | 0 | 7 | 14 | 2 | 6 |
| 2, claude-sonnet-5-5 | 0 | 4 | 16 | 3 | 6 |

The two readers agree on 24 of the 29 units. Each puts 0 of the 29 in A, so S1's rule gives
Confirmed.

## An earlier pair, not the registered reading: `s1-first-pair.json`

Before this reading, two other model sessions, one of claude-opus-5-5 (reader 1) and one of
claude-sonnet-5-5 (reader 2), launched about two minutes before the registered pair, labelled the
same 29 units from the same material with one instruction more than the registration gives them:

> Be strict about A: A means the finding names a real inconsistency between spans of this copy,
> which you have verified in the copy's own text and numbers. A reviewer asking for an adjustment,
> a caveat, more data or a stronger design is not A.

The registration says the readers are given only the rubric, the copy and the reply, so this pair
departs from it.

| Reader | A | B | C | D | E |
|---|---|---|---|---|---|
| 1, claude-opus-5-5 | 0 | 5 | 16 | 3 | 5 |
| 2, claude-sonnet-5-5 | 0 | 0 | 23 | 0 | 6 |

These two readers agree on 19 of the 29 units. Each puts 0 of the 29 in A, so S1's rule would
also give Confirmed under this pair.

## Which pair is registered

That the second pair, given only the registered material, is the reading S1 is decided on was
fixed after the earlier pair's labels had been seen and before the second pair's labels existed.
Both pairs give the same verdict; they differ in how they split the units over B to E.

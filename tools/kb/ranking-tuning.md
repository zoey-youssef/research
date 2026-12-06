# Ranking tuning

`tools/kb/rank.py` ranks claims for `kb.py related`, `claims` and `pairs`
(docs/kb-use.md, "What is ranked"). Its weights were tuned on the real KB against the queries
below. Rerun the table after changing a weight, adding a signal, or when the KB has grown a lot:

    python3 tools/kb/ranking_tuning.py           # the table for rank.py's current weights
    python3 tools/kb/ranking_tuning.py --sweep   # every setting of a small grid, with its misses

The script holds the queries (`QUERIES`) and the grid (`SWEEP`). It isn't a unit test, since
its numbers move with the KB; the unit tests pin the ranking's properties on fixed notes.

## Targets

- Each query's expected note has a claim in the default top 10 (`--limit` 10), and
  rusu2016policy is in the top 5 for "policy distillation student teacher".
- Probes for single words that are also one note's rare tag (`imitation`, `crafter`): a claim
  that says the word (for "crafter", hafner2024mastering's) is in the top 10, so the tag doesn't
  bury the claims that say it.
- No note holds more than half of a query's top 20, unless its claims' own text earns it. A
  note earns its rows if it holds as many when only the claim field is ranked, or if its extra
  rows push out none of the claims that the claim-only ranking puts in its top 20 (only 8 claims
  say "crafter", so the rest of that window goes to note-level matches).

## The signals

- BM25F over three fields, from heaviest to lightest: the claim's own text, the text of the
  assumptions it cites, and the note's tags and TL;DR. The assumptions, tags and TL;DR are shared
  by a note's claims. Weighted like the claim, they let one note fill the results as a block (11
  to 13 of 20 rows before the split).
- An exact tag match: when the query holds one of the note's tags whole, the score each claim
  of the note gets from the tag's words through its assumptions, tags and TL;DR is lifted to at
  least the tag's gain, once, for the note's best such tag. The gain is W_TAG times the tag's
  idf over notes, capped at TAG_CAP times the weakest score any claim's own text gives a word of
  the tag. A lift rather than an addition, and the cap, keep a rare tag from burying the claims
  that say its word: before them, querying a tag's words put one of the tag's notes' claims
  that don't say them above a claim that does for 195 of 893 tags ("imitation": 15 rows of
  laskin2023incontext first; "crafter": 19 of 20 rows grigsby2024amago). Now none do. The tag
  is what moves the DQN note from 43rd to 8th for "DQN".

## Measured (2026-12-06)

KB: 315 notes, 4314 claims
| Query | Expected note | Its first rank (target) | Most rows in the top 20 |
|---|---|---|---|
| policy distillation student teacher | rusu2016policy | 4 (5) | schmitt2018kickstarting 7 |
| object-centric slot representations for control | locatello2020slot | 2 (10) | locatello2020slot 5 |
| offline reinforcement learning from replay datasets | agarwal2020optimistic | 1 (10) | mediratta2024generalization 5 |
| domain adversarial training gradient reversal | ganin2016domain | 1 (10) | ganin2016domain 15 |
| decision transformer return conditioning | chen2021decision | 4 (10) | chen2021decision 7 |
| deep Q network Atari replay | mnih2015human | 18 (10) | espeholt2018impala 5 |
| DQN | mnih2015human | 8 (10) | agarwal2020optimistic 5 |
| action gap advantage learning operator | bellemare2016increasing | 1 (10) | bellemare2016increasing 9 |
| recurrent Q learning LSTM flickering Pong partial observability | hausknecht2015deep | 1 (10) | hausknecht2015deep 11 |
| imitation | (a claim that says it) | 1 (10) | hejna2020morphological 5 |
| crafter | hafner2024mastering | 3 (10) | grigsby2024amago 15 |
weights: BM25_K1 1.2, B 0.5, W_CLAIM 2.0, W_ASSUMPTIONS 0.5, W_CONTEXT 0.05, W_TAG 1.0, TAG_CAP 0.5
misses: domain adversarial training gradient reversal: ganin2016domain holds 15 of 20, pushing out 11 claim-text matches; deep Q network Atari replay: mnih2015human at 18 (target 10); recurrent Q learning LSTM flickering Pong partial observability: hausknecht2015deep holds 11 of 20, pushing out 7 claim-text matches

Misses:
- **mnih2015human** for "deep Q network Atari replay" (18th; 14th before the cap).
  - No setting of the grid reaches the top 10. Nine notes carry the `dqn` tag, so the tag
    match doesn't single it out, and the other eight say "DQN" in their claims while its own
    claims rarely do. Capping the tag cost it four places here; "DQN" alone now finds it 8th.
  - A context weight of 0.25 brings it higher, but rusu2016policy drops out of the top 5.
  - docs/kb-use.md tells the reader to use a claim's words or `--note`.
- **ganin2016domain** (15 of 20 rows) and **hausknecht2015deep** (11 of 20). Each query names one
  paper's method, so those rows are right, but the claim-only ranking credits each note with only
  4 rows: the other notes' claims share common words such as "training" and "learning". This is
  a limit of the check rather than of the ranking. Every setting of the grid flags both.

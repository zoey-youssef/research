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
- The known pairs (`KNOWN_PAIRS`): fifteen queries written without the ranker, most of them
  paraphrasing a paper in words its claims don't use. Report how many find their note in the
  top 10, and the rank of each miss; don't tune a weight for one of them alone.
- Probes for single words that are also one note's rare tag (`imitation`, `crafter`): a claim
  that says the word (for "crafter", hafner2024mastering's) is in the top 10, so the tag doesn't
  bury the claims that say it.
- Topic queries (`TOPICS`): for short queries naming a topic ("random seeds", "action
  repeat"), the claims whose own text says every query word are in the top 10 at least as
  often as without the title and TL;DR signal and the glossary. The summary signal must find
  papers, not push out the claims that state the topic.
- No note holds more than half of a query's top 20, unless its claims' own text earns it. A
  note earns its rows if it holds as many when only the claim field is ranked, or if its extra
  rows push out none of the claims that the claim-only ranking puts in its top 20 (only 8 claims
  say "crafter", so the rest of that window goes to note-level matches). Four such flags are
  open on main and stay open (see "The chosen weights"): this target and the topic target pull
  the summary signal in opposite directions.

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

- The title and TL;DR signal (W_TITLE, W_TLDR): BM25F of the query against each note's title
  and TL;DR, with idf over notes, added to the note's best-scoring claim for the query (ties to
  the lowest claim number) and to no other. A paraphrase describes a paper, which its title and
  TL;DR do too, while its claims say one result each. Given to one claim, it finds the paper
  without letting it fill the results as a block, which the TL;DR in the context field does when
  weighted up. A word some claim says scores here at most SUMMARY_CAP times the weakest score a
  claim's own text gives it (a word no claim says is uncapped), so a note that only names a
  topic in its title or TL;DR stays below the claims that state it. Only a text query uses the
  signal: `kb.py pairs`, `--note` and a claim-id query rank a claim against claims, not a paper.
- Glossary expansion (W_GLOSS): a text query also holds the words the global entries of
  `kb/glossary.md` add, weighted W_GLOSS (the words it says weigh 1). A name adds the entry's
  other names and its long form (the meaning's text before its first `: `, up to six words, or
  the whole meaning when it has no `: ` and the name has a capital, but not a head that starts
  with an article, which is a description); a long form of two words or more said in the query
  adds the names (a one-word long form is often a common word: `MTBC` stands for "Baseline").
  The tag match counts an added word, its lift scaled by the word's weight. A claim-id query and `--note` aren't expanded.

## Results (2026-12-06)

Before is research main 325cf6a, measured here with W_TITLE, W_TLDR and W_GLOSS at 0 (which
gives the same ranking); after is the weights below. KB: 316 notes, 4329 claims.

| Query | Expected note | First rank before | after (target) | Most rows in the top 20, before | after |
|---|---|---|---|---|---|
| policy distillation student teacher | rusu2016policy | 4 | 3 (5) | schmitt2018kickstarting 7 | czarnecki2019distilling 6 |
| object-centric slot representations for control | locatello2020slot | 2 | 2 (10) | locatello2020slot 5 | locatello2020slot 4 |
| offline reinforcement learning from replay datasets | agarwal2020optimistic | 1 | 1 (10) | mediratta2024generalization 5 | mediratta2024generalization 5 |
| domain adversarial training gradient reversal | ganin2016domain | 1 | 1 (10) | ganin2016domain 15 | ganin2016domain 15 |
| decision transformer return conditioning | chen2021decision | 4 | 3 (10) | chen2021decision 7 | chen2021decision 10 |
| deep Q network Atari replay | mnih2015human | 25 | 2 (10) | kapturowski2019recurrent 6 | espeholt2018impala 3 |
| DQN | mnih2015human | 8 | 5 (10) | agarwal2020optimistic 5 | rusu2016policy 4 |
| action gap advantage learning operator | bellemare2016increasing | 1 | 1 (10) | bellemare2016increasing 9 | bellemare2016increasing 9 |
| recurrent Q learning LSTM flickering Pong partial observability | hausknecht2015deep | 1 | 1 (10) | hausknecht2015deep 11 | hausknecht2015deep 11 |
| imitation | (a claim that says it) | 1 | 1 (10) | hejna2020morphological 5 | hejna2020morphological 5 |
| crafter | hafner2024mastering | 3 | 4 (10) | grigsby2024amago 15 | grigsby2024amago 15 |
| *Known pairs* | | | | | |
| learn features that stay the same between source and target domain using an adversarial domain classifier | ganin2016domain | 1 | 1 (10) | ganin2016domain 16 | ganin2016domain 15 |
| learn Atari control straight from raw pixels with a value network and replay buffer | mnih2015human | 28 | 2 (10) | gupta2022metamorph 3 | gupta2022metamorph 2 |
| train small student to match large model class probabilities with softmax temperature | hinton2014distilling | 2 | 1 (10) | romero2015fitnets 13 | romero2015fitnets 13 |
| slot attention exchangeable slots competing via attention normalised over slots | locatello2020slot | 2 | 1 (10) | locatello2020slot 5 | locatello2020slot 5 |
| compress a DQN agent's gameplay into much smaller networks that still play well | rusu2016policy | 2 | 1 (10) | rusu2016policy 2 | rusu2016policy 3 |
| reuse activations from earlier text segments without backprop to extend context length | dai2019transformerxl | 2 | 2 (10) | dai2019transformerxl 8 | chevalier2023adapting 7 |
| merge parallel branches into a single convolution after training for faster inference | ding2021repvgg | 5 | 3 (10) | kim2024compressed 4 | kim2024compressed 3 |
| one agent across many games with wildly different reward magnitudes, avoid clipping | vanhasselt2016magnitude | 2 | 2 (10) | vanhasselt2016magnitude 3 | hessel2019popart 2 |
| infer action labels from unlabeled gameplay videos to pretrain a policy | schmidt2024actions | 78 | 59 (10) | magne2026nitrogen 8 | magne2026nitrogen 6 |
| object-centric slots where the number of slots adapts per image instead of fixed K | fan2024adaptive | 3 | 2 (10) | fan2024adaptive 7 | fan2024adaptive 6 |
| extra learned tokens passed between segments to carry state in a transformer | bulatov2022recurrent | 18 | 6 (10) | dai2019transformerxl 6 | hutchins2022block 6 |
| unsupervised object discovery on real-world images by reconstructing features of a frozen pretrained ViT | seitzer2023bridging or locatello2020slot | 1 | 1 (10) | seitzer2023bridging 7 | oquab2024dinov2 5 |
| recurrent Q-learning with prioritised replay and stale LSTM hidden state burn-in | kapturowski2019recurrent | 1 | 1 (10) | kapturowski2019recurrent 9 | kapturowski2019recurrent 8 |
| hierarchical agent with manager choosing latent goals trained in imagination of a world model | hafner2022director | 1 | 1 (10) | hafner2022director 9 | hafner2022director 8 |
| diffusion world model as environment for training an agent on Atari 100k | alonso2024diffusion | 1 | 1 (10) | alonso2024diffusion 7 | alonso2024diffusion 6 |

- Known pairs in the top 10: 12 of 15 before (misses at 18, 28 and 78), **14 of 15** after.
- Topic queries: 55 of the 60 stating claims they can hold are in the top 10, before and
  after; no topic query loses one.
- The targets: before, "deep Q network Atari replay" missed (25th; 18th at 315 notes). After,
  it holds. Before and after, the same three queries (four rows) have a note holding more than
  half of the top 20 without its claims earning it (ganin2016domain 15 and 16 before, 15 and 15
  after; hausknecht2015deep 11; romero2015fitnets 13 on the distillation query).
- Held out (written by the branch's reviewer, not tuned on): 20 more paraphrase queries find
  their paper in the top 10 20 of 20 times, and 20 more topic queries put in it all 17 of the
  stating claims they can hold (13 with the signal uncapped).
- `kb.py pairs`, `--note` and claim-id queries give byte-identical output before and after.
- Question pages' query lines (`kb.py questions`) widen a little: the four lines of
  policy-distillation-per-game-student list 12, 10, 9 and 13 notes, against 9, 7, 7 and 10
  before (17, 17, 11 and 20 with the summary signal uncapped).

### The chosen weights, and why

The sweep held W_CONTEXT at 0.05 and W_TAG at 1, and tried W_TITLE in {0, 0.5, 1}, W_TLDR in
{0.5, 1, 2}, SUMMARY_CAP in {0.25, 0.5, 1, 2, uncapped} and W_GLOSS in {0, 0.5, 1} (135
settings). Every setting finds 14 of the 15 known pairs, and (checked for the rows below) 20 of
the 20 held-out paraphrases. What the cap trades is the topic target against the note-block
flags:

| SUMMARY_CAP (W_TITLE 1) | W_TLDR | Topic claims in the top 10 (of 60; 55 without the signal) | Topic queries that lose a claim | Held-out topic claims (of 17) | Note-block flags | schmidt2024actions |
|---|---|---|---|---|---|---|
| uncapped | 2 | 47 | 3 | 13 | 0 | 16th |
| 2 | 2 | 49 | 3 | 16 | 0 | 18th |
| 1 | 1 | 54 | 2 | 17 | 3 | 37th |
| 0.5 | 1 | 55 | 1 | 17 | 3 | 49th |
| **0.25** | 1 | **55** | **0** | **17** | 4 (as before) | 59th |

- **SUMMARY_CAP 0.25.** The only value in the grid that loses no topic claim, and the middle of
  a plateau rather than a fine tuning: checked one at a time, every cap from 0.2 to 0.35 meets
  the same targets (14 of 15 pairs, no topic query losing a claim, the same four flags), with
  schmidt2024actions between 65th and 52nd. Below it, "random seeds" loses a claim (0.15), and
  at 0.1 bulatov2022recurrent leaves the top 10 too; from 0.4 a topic query loses a claim again. Uncapped, a title or TL;DR
  that names a topic ("random seeds") lifts that note's best claim, which needn't say it,
  above claims that state it: 3 of the 10 topic queries lose stating claims, and question
  pages' query lines widen by about half. The flags that come back are the four main has:
  ganin2016domain and hausknecht2015deep hold most rows on queries made of their own
  vocabulary, and romero2015fitnets on the distillation paraphrase; their claims say the words
  through shared assumptions, which is the limit of the check rather than a block the summary
  signal makes. A flag clears only with a summary signal strong enough to put other notes'
  best claims in those windows, and that strength is what costs the topic claims.
- **W_TITLE 1.0, W_TLDR 1.0.** Under the cap, every W_TITLE and W_TLDR in the grid gives the same
  results: the cap, not the weights, sets how far the signal reaches. 1.0 each keeps them equal
  and unremarkable; they matter again only if the cap is raised.
- **W_GLOSS 0.5.** 0 and 0.5 give the same results under the cap; 1.0 loses a topic claim
  ("frame stacking": the added words outweigh what the user said). Without the summary signal,
  0.5 alone brings mnih2015human into the top 10 for "deep Q network Atari replay" (from 25th,
  via `DQN` and its tag), and 1.0 loses it for "DQN". Half weight keeps an added word below a
  word the user said.

### The remaining miss

**schmidt2024actions** for "infer action labels from unlabeled gameplay videos to pretrain a
policy": 59th (78th before; 16th with the summary signal uncapped, never in the top 10 over
the grid). The cap is why it fell from 16th: its words are claim words elsewhere, so its
TL;DR can lift it only so far. The query's words are in its Problem section, which isn't ranked, or don't match: "pretrain" isn't "pretraining"
(only a plural's `s` is stemmed), and its TL;DR says "action-free frames" and "latent action",
not "unlabeled" or "labels". The notes above it (magne2026nitrogen, bruce2024genie,
ye2025latent) are latent-action-from-video papers, related and rightly near. Finding it needs
the query's meaning rather than its words, which is the case for embeddings; a synonym list
for this one query would be overfitting.

## Measured (2026-12-06)

The script's summary lines for the weights above (its table is the "after" columns):

```
KB: 316 notes, 4329 claims
weights: BM25_K1 1.2, B 0.5, W_CLAIM 2.0, W_ASSUMPTIONS 0.5, W_CONTEXT 0.05, W_TAG 1.0, TAG_CAP 0.5, W_TITLE 1.0, W_TLDR 1.0, SUMMARY_CAP 0.25, W_GLOSS 0.5
known pairs in the top 10: 14 of 15
topic queries, claims that state them in the top 10: 55 of 60 (55 without the new signals)
misses: domain adversarial training gradient reversal: ganin2016domain holds 15 of 20, pushing out 11 claim-text matches; recurrent Q learning LSTM flickering Pong partial observability: hausknecht2015deep holds 11 of 20, pushing out 11 claim-text matches; learn features that stay the same between source and target domain using an adversarial domain classifier: ganin2016domain holds 15 of 20, pushing out 11 claim-text matches; train small student to match large model class probabilities with softmax temperature: romero2015fitnets holds 13 of 20, pushing out 15 claim-text matches; infer action labels from unlabeled gameplay videos to pretrain a policy: schmidt2024actions at 59 (target 10)
```

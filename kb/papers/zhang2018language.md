---
id: zhang2018language
title: "Language Modeling Teaches You More Syntax than Translation Does: Lessons Learned Through Auxiliary Task Analysis"
authors: [Kelly W. Zhang, Samuel R. Bowman]
year: 2018
venue: BlackboxNLP workshop at EMNLP 2018
url: https://arxiv.org/abs/1809.10040
arxiv: 1809.10040
doi:
pdf_sha256: 7263e7b2838ef66164672b74c15c7a6c7a96946f34e8650e140607e6b642bdf1
tags: [probing, random-baseline, untrained-encoder, language-model, lstm, interpretability, nlp]
area: representation-learning
area2:
status: read
read: 2026-12-08
---

# Language Modeling Teaches You More Syntax than Translation Does: Lessons Learned Through Auxiliary Task Analysis

## TL;DR

Probes LSTMs pretrained on four objectives, and untrained ones, for tagging and neighbouring-word
identity. Bidirectional language models tag best. Untrained LSTMs trail them by only 3 (POS) and 8
(CCG) points with all probe data, but fall below a most-frequent-tag baseline with 1% of it.

## Problem

Earlier probing studies compared pretrained representations whose training data differed, so
differences could come from the data rather than the objective (Sec. 2, p. 2). The paper holds the
data source and the LSTM architecture fixed, varies the objective and the data volume, and adds an
untrained encoder as a baseline (Sec. 1, pp. 1-2).

## Method

### Setup

- Pretraining data: WMT 2016 English-German news translation (5M sentence pairs) and the WMT 2015
  English news-discussion monolingual set (about 58M sentences). Corpus sizes are 1M, 5M, 15M and
  63M sentences; translation is trained only on 1M and 5M. Word level, Moses tokenisation and
  truecasing, 50k most frequent tokens per language (Sec. 3.1, pp. 3-4).
- Probe tasks: part-of-speech (POS) tagging on the Penn Treebank Wall Street Journal (about 50k
  sentences, 45 tags, split 2-21 / 22 / 23) and CCG supertagging on CCGbank (about 50k sentences,
  1327 tags). Probe training sets are all, 10% or 1% of the sentences (Sec. 3.3, p. 4).
- Word-identity task: from one hidden state, predict the word at a fixed shift (the paper's figures
  show -5 to 5); targets are WSJ words occurring 100 to 1000 times, about 1000 words (Sec. 3.3,
  Fig. 5, p. 5, p. 8).
- Baselines: untrained LSTM, and the word-conditional most frequent class (WC-MFC: each word's most
  frequent training tag), with out-of-vocabulary words mapped to one UNK token (Sec. 3.3, pp. 4-5).
- Objectives: translation, language modelling, skip-thought (predict the neighbouring sentences)
  and autoencoding. Only encoders (and language models) are probed (Sec. 1, pp. 1-2).

### Architecture and sizes

- OpenNMT-py defaults, enlarged: two-layer encoder-decoder, 1000D, bidirectional encoder (500D per
  direction), 500D embeddings, with and without attention (Sec. 3.2, p. 4).
- Language models: a 1000D forward model, and a bidirectional one (BiLM) concatenating separately
  trained 500D forward and backward models (Sec. 3.2, Table 1, pp. 3-4).
- Probe: an MLP with one 1000D ReLU hidden layer on one time step of one layer (layer 0 is the
  embedding) (Sec. 3.3, p. 5).

### Objective

- Each objective is trained on its own sequence loss; the probe predicts a distribution over tags
  or words (Sec. 3.2, Sec. 3.3, pp. 4-5).

### Training and compute

- All weights, the untrained baseline included, are drawn uniformly from (-0.1, 0.1); the untrained
  baseline also sets all biases to zero (Sec. 3.2, Sec. 4, p. 4, p. 7).
- SGD, initial rate 1, halved when validation loss rises, stop at 0.5^15; the checkpoint with the
  lowest validation perplexity is probed. The probe uses the same schedule (Sec. 3.2, Sec. 3.3,
  pp. 4-5).
- Hardware is mentioned only as a donated Titan X Pascal; run time not stated (p. 9).

### Design choices

- Same data source and architecture across objectives, so differences come from the objective
  (C5, C6).
- An untrained encoder as the baseline for what the probe extracts without training (C1-C3).
- Varying the probe's training-set size, which changes the verdict on the untrained encoder (C1-C4).
- A word-identity task to test whether tagging accuracy comes from memorising neighbouring words
  (C11, C14).

## Assumptions

- A1: the encoders are recurrent (LSTM) networks of the stated shapes, the untrained ones drawn
  uniformly from (-0.1, 0.1) with zero biases (Sec. 3.2, Sec. 4, p. 4, p. 7)
- A2: pretraining text is WMT English news and news-discussion data (with German for translation),
  1M to 63M sentences (Sec. 3.1, p. 3)
- A3: the probe tasks are per-token tags of English Penn Treebank / CCGbank newswire (Sec. 3.3, p. 4)
- A4: the probe is a one-hidden-layer 1000-unit MLP on a single hidden state; no linear probe is run
  (Sec. 3.3, p. 5)
- A5: probe training and evaluation text share a recurring discrete vocabulary, so a probe with
  enough data can memorise word configurations and their tags (reader's inference, Sec. 4, p. 7)

## Claims

- C1: With all probe data (POS / CCG), the untrained encoder's layer 1 reaches 93.7 and 93.8 / 85.4
  and 85.3 (two initialisations), against WC-MFC's 89.9 / 71.6 and the best BiLM's 97.0 / 93.1
  (15M or 63M sentences); the paper puts it only 3 and 8 points behind the BiLM
  (one result per trained model, no seed variance reported)
  [A1, A2, A3, A4, A5] (Sec. 4, Table 2, p. 7, p. 13)
- C2: With 10% of the probe data the untrained layer 1 reaches 90.5 and 90.6 / 77.0 and 77.0,
  against WC-MFC's 88.6 / 68.3 and the 63M BiLM's best layer at 96.1 / 90.1
  (one result per trained model)
  [A1, A2, A3, A4, A5] (Table 3, p. 14)
- C3: With 1% of the probe data the untrained encoder falls below WC-MFC (81.8 / 62.3): layer 1
  gives 74.5 and 74.5 / 60.9 and 62.0, and its best POS layer (layer 0) 79.1 and 79.5; the 63M BiLM
  keeps 94.8 / 83.9. The paper says the untrained encoder then drops below all trained models
  (one result per trained model)
  [A1, A2, A3, A4, A5] (Sec. 4, Table 4, p. 7, p. 15)
- C4: Cutting probe data from all to 1% costs the best model (63M BiLM) about 9 points on CCG and
  about 2 on POS; BiLMs and translation encoders lose less than the other objectives, and POS
  drops less than CCG
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, Fig. 2, p. 5, p. 6)
- C5: At every pretraining size, BiLM and translation encoders give the best POS and CCG probes, and
  translation is slightly behind the BiLM on the same data; accuracy generally rises with
  pretraining data with diminishing returns
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, Fig. 2, p. 5, p. 6)
- C6: A BiLM trained on 1M sentences beats every other objective at any size, with all probe data
  96.4 / 92.5 against translation at 5M (best 96.0 / 92.2) and skip-thought at 63M (best 95.6 /
  90.3)
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, Table 2, p. 6, p. 13)
- C7: BiLMs clearly beat the 1000D forward-only language model at every data amount; with all probe
  data the gap is about 2 points on POS and 8 on CCG
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, p. 6)
- C8: Skip-thought trails BiLMs and translation in every data regime, but gains the most from more
  pretraining data and has not plateaued at 63M sentences
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, Fig. 2, p. 5,
  p. 6)
- C9: Autoencoders are the only objective that does not consistently improve with pretraining data.
  With all probe data the untrained encoder beats them; the paper states that at 10% and 1% they
  beat it and match WC-MFC
  (one result per trained model) [A1, A2, A3, A4] (Sec. 4, p. 7)
- C10: Untrained embeddings (layer 0) do about as well as WC-MFC; with all probe data trained and
  untrained embeddings do not differ significantly, and only with less probe data are trained ones
  consistently better [A1, A2, A3, A4, A5] (Sec. 5, p. 7)
- C11: Every trained encoder predicts the identity of neighbouring words worse than the untrained
  one (read off the plot, at a shift of 5 the untrained layer 1 is near 50% and layer 2 near 67%,
  trained encoders about 25% or lower). The paper had hypothesised that this retained identity lets a large
  probe memorise word-to-tag configurations [A1, A2, A3, A4, A5] (Sec. 4, Sec. 6, Fig. 5,
  pp. 7-8)
- C12: In trained and untrained LSTMs, layer 1 is better than layer 2 at immediate neighbours' identity
  and layer 2 tends to be better at distant ones, most visibly when untrained; untrained LSTMs of up
  to 4 layers have flatter curves in upper layers [A1, A4] (Sec. 6, Fig. 5, Fig. 6, p. 8, p. 12)
- C13: On POS, layer 1 beats layer 2 for every model but the BiLM (where they are equivalent),
  untrained ones included, which suggests the architecture rather than the objective puts POS low.
  On CCG, layer 1 wins for untrained models, while some trained models do better at layer 2
  [A1, A2, A3, A4] (Sec. 5, Fig. 4, pp. 7-8)
- C14: Because trained encoders tag better but recover word identity worse than untrained ones, the
  paper concludes that they capture syntax beyond what the probe could get by memorising word
  identity [A1, A2, A3, A4, A5] (Sec. 6, Sec. 7, p. 8, p. 9)

## Implementation notes

- The tables report each layer (0, 1, 2) separately for two untrained initialisations and one run
  of each trained model; the figures take the best layer, according to their captions (source:
  Table 2-4, Fig. 2, p. 5, pp. 13-15).
- Which layer is best for the untrained encoder depends on probe data: layer 1 with all data and 10%,
  layer 0 at 1% for POS (74.5 at layer 1 against 79.1-79.5), and layer 1 or 0 about level at 1% for
  CCG (60.9-62.0 against 58.8-59.3). Report all layers (source: Table 2-4, pp. 13-15).
- Batch size, probe hidden-layer dropout, and whether accuracies are on the dev or test sections are
  not stated (source: assumption, from reading the whole paper).
- For our game encoders: run the same probe on a randomly initialised copy of the encoder at several
  probe-set sizes, since one large size can hide the gap (source: C1-C3; the transfer to games is an
  assumption).

## Limitations / open questions

- Only POS and CCG tags and word identity, English newswire, LSTMs, and German as the one
  translation pair (Sec. 1, footnote 1, Sec. 3, p. 1, pp. 3-5).
- Slight genre mismatch between the probe data (PTB) and the pretraining data (WMT) (p. 5).
- Internal inconsistency: the autoencoder paragraph says autoencoders beat the untrained encoder at
  10% and 1% probe data and match WC-MFC. On POS at 10% the untrained layer 1 (90.5-90.6) is above
  every autoencoder row (at most 90.3). On CCG the autoencoders do not match WC-MFC but exceed it:
  best layers 76.1-78.9 against 68.3 at 10%, 64.6-69.8 against 62.3 at 1%. The POS sentence agrees
  with Fig. 3a (untrained about 1 point below WC-MFC at 10%, autoencoders about level or above), not
  with Table 3 or Fig. 2 (Sec. 4, Fig. 3a, Table 3, Table 4, pp. 6-7, pp. 14-15).
- Internal inconsistency: Fig. 3a's POS bars at 1% and 10% do not match Table 3-4 (the 1% BiLM bar
  reads about 17 points above the 81.8 baseline, while Table 4's best BiLM value is 94.8, 13 above)
  (Fig. 3a, Table 3, Table 4, p. 6, pp. 14-15).
- Fig. 2 plots layer 1 on 1% POS (untrained 74.5), although its caption says the best layer is shown;
  at layer 1 one trained model (1M skip-thought with attention, 73.2) is below the untrained encoder.
  Comparing best layers, C3's "below all trained models" holds: the untrained best is 79.5 (POS) and
  62.0 (CCG), the lowest trained best 80.8 (5M autoencoder with attention) and 63.3 (1M skip-thought
  with attention) (Fig. 2, Table 4, p. 5, p. 15).
- Open question (reader): C14 argues from word-identity recovery, a different task from tagging; no
  control task with random labels is run, so the probe's own capacity is not measured (compare
  [[hewitt2019control]]).
- Open question (reader): no variance over trained-model seeds, and only two untrained initialisations.

## Related

- related [[hewitt2019control]]: measures probe memorisation directly with random per-type labels,
  where this paper uses an untrained encoder, word identity and probe-set size.
- related [[alain2017probes]]: probes also on a randomly initialised network; linear probes on
  convnets, against MLP probes on LSTMs here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

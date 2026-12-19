---
id: chiu2022quantizer
title: "Self-Supervised Learning with Random-Projection Quantizer for Speech Recognition"
authors: [Chung-Cheng Chiu, James Qin, Yu Zhang, Jiahui Yu, Yonghui Wu]
year: 2022
venue: ICML 2022 (arXiv v2 read)
url: https://arxiv.org/abs/2202.01855
arxiv: 2202.01855
doi:
pdf_sha256: a7d1f868b1add9c23c2fd3a020b62458309af133f1207510909c873eef2554f6
tags: [speech, self-supervised, masked-prediction, random-projection, asr, streaming, multilingual, best-rq]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# Self-Supervised Learning with Random-Projection Quantizer for Speech Recognition

## TL;DR

BEST-RQ: a speech encoder predicts, for masked frames, labels from a frozen random projection and
random codebook. It matches the best LibriSpeech results and beats wav2vec 2.0 and w2v-BERT on
streaming and multilingual ASR.

## Problem

BERT-style speech pre-training needs discrete targets, which earlier work learns as a speech
representation; that ties the model's architecture to representation learning (e.g. future
context, unwanted in streaming) and adds complexity (Sec. 1, p. 1).

## Method

### Setup

- 80-d log-mel features, 10 ms stride, normalised to mean 0 and standard deviation 1; pre-train on
  unlabelled speech (LibriLight), fine-tune for ASR (LibriSpeech 960 h) (Sec. 3, p. 2,
  Sec. 4.1, p. 4).
- Multilingual: 429k hours of XLS-R-style data in 51 languages for MLS, per-language YouTube
  speech (250k to 800k hours) for Voice Search in 15 languages (Sec. 4.2.1, pp. 5-6).

### Architecture and sizes

- Targets: a random h×d matrix (Xavier) projects the stacked input frames; the label is the index
  of the nearest vector in a random codebook (standard normal), both L2-normalised and never
  trained (Sec. 3.1, Eq. 1, p. 3). Codebook 8192 entries of 16 dimensions (Sec. 4.1.1, p. 4).
- Non-streaming encoder: 0.6B parameters, 4x convolutional subsampling, 24 Conformer layers
  (Sec. 4.1.1, p. 4). Streaming: 3 Conformer layers, 2x stacking, 20 more, causal attention over
  64 past frames (Sec. 4.1.2, p. 5).
- ASR: RNN-T with an LSTM prediction network (Sec. 3.3, p. 3).

### Objective

- Softmax prediction of the quantizer's labels at masked positions; masked frames are replaced by
  Gaussian noise (std 0.1) (Sec. 3, pp. 2-3).

### Training and compute

- Non-streaming: 400 ms masks with start probability 0.01, Adam, peak learning rate 0.004 with
  25,000 warm-up steps, batch 2048; streaming pre-train uses 300 ms at 0.02, streaming models
  pre-trained with future context 400 ms at 0.02 (Sec. 4.1.1, p. 4, Sec. 4.1.2, p. 5).
- Fine-tuning: encoder peak learning rate 0.0003, decoder 0.001 (Sec. 4.1.1, p. 4).
- Pre-training steps and hardware of the main runs: not stated.

### Design choices

- No learned quantizer (C6, C7).
- L2 normalisation and input normalisation to keep codebook use uniform (C8).
- Streaming models can be pre-trained causally or with future context (Sec. 3.2.2, p. 3; C3).

## Assumptions

- A1: The downstream task is speech recognition, with the pre-trained encoder fine-tuned on
  transcripts (Sec. 3.3, p. 3).
- A2: The amount of unlabelled pre-training speech is very large (LibriLight or more) (Sec. 4.4,
  p. 7).
- A3: The input is normalised to mean 0 and standard deviation 1 (Sec. 3, p. 2).
- A4: The encoder is a large Conformer (0.6B parameters) (Sec. 4.1.1, p. 4).

## Claims

- C1: Non-streaming LibriSpeech WER matches the best earlier self-supervised results: 1.5 / 2.8 /
  1.6 / 2.9 without LM and 1.4 / 2.6 / 1.5 / 2.7 with a language model (dev / dev-other / test /
  test-other) [A1, A2, A3, A4] (Sec. 4.1.1, p. 4, Table 1, p. 4).
- C2: With the same streaming architecture, masking and training, BEST-RQ has lower WER and
  word-emission latency than wav2vec 2.0 and w2v-BERT under both kinds of pre-training. Streaming:
  2.8 / 6.6 test / test-other vs 2.9 / 7.9 and 3.0 / 8.1, latency -130.9 ms vs -130.6 and -117.1.
  Non-streaming: -16.3 ms vs -10.1 and -0.7 (all relative to a 0.1B Conformer)
  [A1, A2, A3, A4] (Sec. 4.1.2, p. 5, Table 2, p. 6).
- C3: Streaming pre-training gives much lower word-emission latency than non-streaming
  pre-training (BEST-RQ -130.9 vs -16.3 ms relative to a 0.1B Conformer) at the same WER
  [A1, A2, A3, A4] (Sec. 4.1.2, p. 5, Table 2, p. 6).
- C4: On MLS, average WER is 9.6 vs w2v-BERT's 9.9 with 10 h of labels and 6.6 vs 8.2 with the
  full set, though w2v-BERT is better on some languages (e.g. English) [A1, A2, A3, A4]
  (Sec. 4.2.2, p. 6, Table 3, p. 7).
- C5: On Voice Search over 15 languages, average WER is 10.9 vs 11.5 (w2v-BERT), 12.0 (wav2vec
  2.0) and 12.6 (no pre-training) [A1, A2, A3, A4] (Sec. 4.2.3, p. 6, Table 4, p. 7).
- C6: The random quantizer's labels carry far less speech information than a transformer VQ-VAE's
  (direct ASR test WER 57.9 vs 17.6), yet pre-training on either gives similar WER (test 1.6
  both, test-other 2.9 vs 3.1) [A1, A2, A3, A4] (Sec. 4.3, p. 7, Table 5, p. 8).
- C7: With little pre-training data a trained transformer VQ-VAE quantizer does better than the
  random one, and the gap disappears as data grows (1/64 to all of LibriLight, 100k steps each)
  [A1, A3, A4] (Sec. 4.4, Fig. 2, p. 8).
- C8: Pre-training quality correlates strongly with the share of the codebook used per batch; L2
  normalisation of projection and codebook is critical for uniform use [A1, A3, A4]
  (Sec. 5, pp. 8-9).
- C9: Different random initialisations of the quantizer change results between otherwise equal
  runs, more so with small pre-training and fine-tuning sets [A1, A3, A4] (Sec. 5, p. 9).
- C10: Quality is not very sensitive to codebook size or dimension, more to mask probability and
  length; dropping the projection (codebook dimension equal to the input's) gives similar results
  [A1, A2, A3, A4] (Sec. 5, p. 9).
- C11: Non-streaming models take more steps to converge than with wav2vec 2.0 or w2v-BERT
  (usually 50% more to final convergence), though on multilingual tasks BEST-RQ is still ahead at
  the same training step; the authors don't know whether tuning would speed it up. Streaming
  models don't show this [A1, A2, A3, A4] (Sec. 5, p. 9).

## Implementation notes

- The quantizer's frame stacking matches the encoder's downsampling: 4 frames non-streaming, 2
  streaming (source: Sec. 4.1.1, p. 4, Sec. 4.1.2, p. 5).
- Xavier init for the projection, standard normal for the codebook; other inits untested (source:
  Sec. 3.1, p. 3, Sec. 5, p. 9).
- Implemented in Lingvo (source: Sec. 4, p. 4).

## Limitations / open questions

- Seed variance is named as a reproducibility issue to be fixed (Sec. 5, p. 9).
- HuBERT X-Large has lower dev-other WER with LM (2.5 vs 2.6) (Table 1, p. 4).
- Internal inconsistency: the text gives 9% and 5% relative gains over w2v-BERT and wav2vec 2.0
  on Voice Search; Table 4 gives the reverse (about 5% over w2v-BERT, 9% over wav2vec 2.0)
  (Sec. 4.2.3, p. 6, Table 4, p. 7).
- In Fig. 2 the trained quantizer's low-data lead shows on test-other; test looks equal at 1/64
  of the data (read off the plot) (Fig. 2, p. 8).
- Open question: no result outside speech recognition.

## Related

- related [[hsu2021hubert]]: also predicts discrete labels for masked speech, from k-means on
  learned features instead of a random projection.
- related [[chung2021w2vbert]]: w2v-BERT, the main baseline, learns its quantizer jointly.
- uses [[vandenoord2017discrete]]: VQ-VAE quantizers are the learned comparison (Sec. 4.3, p. 7).
- related [[chen2023beats]]: applies the random-projection tokenizer to general audio as its
  first iteration.
- related (our setting, untested): random-projection targets are a tokenizer-free option for
  self-supervised pre-training on game audio; the evidence is speech recognition with far more
  unlabelled audio and compute than we have.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

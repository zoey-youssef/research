---
id: laquatra2024benchmarking
title: "Benchmarking Representations for Speech, Music, and Acoustic Events"
authors: [Moreno La Quatra, Alkis Koudounas, Lorenzo Vaiani, Elena Baralis, Luca Cagliero, Paolo Garza, Sabato Marco Siniscalchi]
year: 2024
venue: ICASSP Workshops 2024 (arXiv v1 read)
url: https://arxiv.org/abs/2405.00934
arxiv: 2405.00934
doi: 10.1109/ICASSPW62465.2024.10625960
pdf_sha256: 0e684fefeab6b64eeea8f1da3a7efbd667ce7a38772539800c46cd893a8d5086
tags: [audio, benchmark, self-supervised, linear-probe, speech, music, audioset, waveform, arch]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# Benchmarking Representations for Speech, Music, and Acoustic Events

## TL;DR

ARCH: a 12-dataset linear-probe benchmark (acoustic events, music, speech) for audio encoders.
Waveform SSL models pre-trained on AudioSet, released with the paper, give the best scores on the
non-speech sets; speech-pretrained ones stay best on speech.

## Problem

Waveform SSL models pre-trained on speech had not been extensively evaluated on non-speech audio,
open pre-trained models for non-speech audio were lacking, and the authors find existing
benchmarks limited in scope, access or flexibility (Sec. 1, p. 1).

## Method

### Setup

- 12 public classification datasets, four per domain: ESC-50, US8K, FSD50K, VIVAE (acoustic
  events); FMA, MTT, IRMAS, MS-DB (music); RAVDESS, AM, SLURP, EMOVO (speech). 588 to 72,396
  samples, 0.64 to 29.98 s average, 6 to 200 classes; FSD50K, MTT and IRMAS are multi-label
  (Table 1, p. 2, Sec. 3, p. 2).
- Given splits are used where they exist, otherwise cross-validation or fixed partitions
  (Sec. 3, p. 3).
- Pre-training data of the speech models: LibriSpeech, Libri-Light, GigaSpeech and VoxPopuli
  (Sec. 3.1, p. 3).
- Metric: mAP on the multi-label sets, accuracy on the others (Sec. 4, p. 3).

### Architecture and sizes

- Frozen encoder; frame-level vectors are average-pooled into one clip vector, fed to one linear
  layer (Sec. 2.2, p. 2).
- Evaluated: wav2vec 2.0, WavLM, HuBERT, data2vec and XLS-R, all with a CNN front end over raw
  waveforms and a transformer encoder; base about 100M, large 300M, extra-large 1B parameters
  (Sec. 3.1, p. 3).
- Released by the authors: wav2vec 2.0 and HuBERT, base and large, pre-trained on AudioSet
  (W2V2-AS, HuBERT-AS) (Sec. 3.1, p. 3, Table 2, p. 4).

### Objective

- Probe: a linear classifier on the frozen clip vector; no fine-tuning (Sec. 2.2, p. 2).

### Training and compute

- Probe: 200 epochs of AdamW, linear warmup over the first 10% of steps to a maximum learning
  rate of 0.001, then linear decay (Sec. 2.2, p. 2).
- Pre-training of the released AudioSet models (amount of data, steps, hardware): not stated.

### Design choices

- No fine-tuning and no trainable pooling (e.g. attention pooling), so the score reflects the
  representation itself, at some cost in final accuracy (Sec. 2.2, p. 2).
- Only waveform models; spectrogram models are left to future work (Sec. 3.1, p. 3, Sec. 5, p. 4).
- A new dataset or model is added with a loader class or a model wrapper (Sec. 2.1, p. 2).

## Assumptions

- A1: Representations are judged frozen, mean-pooled over time, with a linear classifier; no
  fine-tuning or trainable pooling (Sec. 2.2, p. 2).
- A2: The encoders compared take raw waveforms (CNN front end plus transformer); spectrogram
  models are not evaluated (Sec. 3.1, p. 3).
- A3: The tasks are clip-level classification on the 12 datasets (Sec. 3, p. 2).
- A4: The encoders are pre-trained either on speech corpora or, for the released models, on
  AudioSet (Sec. 3.1, p. 3).

## Claims

- C1: Speech-pretrained SSL models generalize reasonably to acoustic-event tasks; among the base
  ones HuBERT and WavLM+ lead on most datasets [A1, A2, A3, A4] (Sec. 4.1, p. 3, Table 2, p. 4).
- C2: HuBERT-AS (base, AudioSet) beats speech-pretrained HuBERT base on 3 of 4 acoustic-event
  sets: ESC-50 68.80 vs 58.90, US8K 79.09 vs 67.28, FSD50K 31.05 vs 24.53, but VIVAE 40.06 vs
  40.48 [A1, A2, A3, A4] (Sec. 4.1, p. 3, Table 2, p. 4).
- C3: Among large models on acoustic events, W2V2-AS is best on 3 of 4 (ESC-50 74.39, US8K 79.00,
  FSD50K 37.58) and HuBERT-AS on VIVAE (44.28) [A1, A2, A3, A4] (Sec. 4.1, p. 3, Table 2, p. 4).
- C4: On music, HuBERT-AS base is best of the base models on all 4 sets (FMA 65.87, MTT 43.44,
  IRMAS 47.67, MS-DB 67.81), and large HuBERT-AS is best of the large ones on 3 of 4, W2V2-AS
  leading on MTT (44.51 vs 43.35) [A1, A2, A3, A4] (Sec. 4.2, p. 3, Table 2, p. 4).
- C5: Even the speech-pretrained extra-large models do not reach the large AudioSet models on
  music [A1, A2, A3, A4] (Sec. 4.2, p. 3, Table 2, p. 4).
- C6: On speech, speech-pretrained models do best and the extra-large HuBERT is highest on all 4
  sets (RAVDESS 75.69, AM 99.95, SLURP 47.81, EMOVO 47.17; the AM score ties large HuBERT)
  [A1, A2, A3, A4] (Sec. 4.3, p. 3, Table 2, p. 4).
- C7: HuBERT-based models score highest overall, which the authors take to show the advantage of
  discrete pre-training targets [A1, A2, A3, A4]
  (Sec. 5, p. 4, Table 2, p. 4).
- C8: More pre-training data transfers better even from the same domain: WavLM+ (same
  architecture and objective as WavLM, more speech data) gives more generally capable
  representations [A1, A2, A3, A4] (Sec. 5, p. 4, Table 2, p. 4).
- C9: Larger models improve results in nearly all cases from base to large, and base-sized models
  are not at capacity [A1, A2, A3, A4] (Sec. 5, p. 4, Table 2, p. 4).

## Implementation notes

- The benchmark is in Python, with code at the authors' repository; not inspected (source:
  footnote 1, p. 2).
- The WavLM+ row of Table 2 is the variant with more speech pre-training data (source:
  Sec. 5, p. 4).

## Limitations / open questions

- Scope limits stated by the authors: waveform models only, no extra-large AudioSet models for
  lack of compute, and no tasks beyond classification such as captioning (Sec. 5, p. 4).
- Internal inconsistency (reader's check of Table 2): "nearly all cases" (C9) holds for 52 of 72
  base-to-large pairs; large W2V2 is below base W2V2 on all 12 sets (e.g. ESC-50 13.13 vs 45.73)
  and large data2vec below base on 4 (Table 2, p. 4).
- Internal inconsistency: the text gives about +8% on RAVDESS from the best base to the large
  models; in Table 2 the best large score is 73.26 against 67.94 base (the 75.69 extra-large one
  is 7.75 above). That 73.26 is HuBERT-AS, above every speech-pretrained large model, against the
  text's "clearly outperforming" for speech-pretrained models on speech (Sec. 4.3, p. 3, Table 2,
  p. 4).
- No ablation isolates the pre-training targets, so C7's explanation is untested.
- Counter-evidence to C8 (reader's check): base WavLM+ is below base WavLM on 4 of 12 sets
  (VIVAE 36.17 vs 36.31, RAVDESS 52.20 vs 67.94, SLURP 28.06 vs 30.98, EMOVO 36.73 vs 43.08)
  (Table 2, p. 4).
- Open question: the AudioSet models' training recipe and data amount are not given, so the
  comparison with the speech models does not isolate the data domain.

## Related

- uses [[hsu2021hubert]]: HuBERT is one of the encoders evaluated and the one retrained on
  AudioSet.
- related [[chen2023beats]]: pre-trains on AudioSet with discrete targets too, on spectrograms,
  which ARCH leaves out.
- related [[ji2025wavtokenizer]]: reports results on ARCH to compare codec and tokenizer
  representations.
- related (our setting, untested): a ready protocol (frozen encoder, mean pooling, linear probe)
  for comparing audio encoders on our own game-audio clips; none of the 12 sets is game audio.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

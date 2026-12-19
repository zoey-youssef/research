---
id: liu2024semanticodec
title: "SemantiCodec: An Ultra Low Bitrate Semantic Audio Codec for General Sound"
authors: [Haohe Liu, Xuenan Xu, Yi Yuan, Mengyue Wu, Wenwu Wang, Mark D. Plumbley]
year: 2024
venue: IEEE JSTSP 2024
url: https://arxiv.org/abs/2405.00233
arxiv: 2405.00233
doi: 10.1109/JSTSP.2024.3506286
pdf_sha256: 40bd6885353577489f41a03b5dfd81e5b94c6070e19e9b474d6eb464f9dcc771
tags: [audio, codec, low-bitrate, semantic-tokens, k-means, latent-diffusion, audiomae]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# SemantiCodec: An Ultra Low Bitrate Semantic Audio Codec for General Sound

## TL;DR

Codec for speech, sound and music at 25-100 tokens/s (0.31-1.40 kbps): frozen k-means on AudioMAE
features plus a learned acoustic VQ, decoded by a latent diffusion model. Beats retrained DAC at
similar bitrates, and its tokens classify better (HEAR average 52.5% vs 43.5% for DAC at 1.41 kbps).

## Problem

Codecs used by audio language models emit many tokens (600/s for 6 kbps DAC), are often narrow in
domain or bitrate, and their tokens carry little semantic information (Sec. I, pp. 1-2).

## Method

### Setup

- Input: mel-spectrogram of 16 kHz audio; output: tokens, then a reconstructed waveform (Sec. III-A,
  p. 3; Sec. IV-A, p. 6).
- Training data: GigaSpeech, an OpenSLR speech set, Million Song Dataset, MedleyDB, MUSDB18,
  AudioSet, WavCaps, VGGSound (audio only) (Sec. IV-A, p. 6).
- Evaluation: 1,050 clips (300 LibriTTS speech, 500 AudioSet, 250 MUSDB18 segments); MUSHRA on 105 of
  them (25 music, 30 speech, 50 general) with at least 10 raters (Sec. IV-A, p. 6; Sec. IV-C, p. 7).

### Architecture and sizes

- Semantic branch: AudioMAE pre-trained on AudioSet (768-dim), frozen; K = 1, 2 or 4 adjacent frames
  stacked; nearest k-means centroid (Sec. III-B, p. 4; Sec. IV-D, p. 8).
- Semantic codebooks: separate k-means per domain (speech, music, general), then merged; sizes 4096,
  8192, 16384, 32768, with twice as many centroids for general sound (Sec. IV-D, p. 8).
- Acoustic branch: a bidirectional LSTM encoder on the features before and after semantic
  quantization, then an 8192-entry VQ with EMA updates (Sec. III-C, pp. 4-5; Table I, p. 8).
- Decoder: latent diffusion with a 75M-parameter Transformer-UNet (base 64 channels) conditioned by
  cross-attention, with AudioLDM 2's VAE and HiFiGAN vocoder (Sec. III-D, pp. 5-6; Sec. IV-D, p. 8).
- Rates (Table I, p. 8): 100 tokens/s 1.25-1.40 kbps, 50 tokens/s 0.625-0.70, 25 tokens/s
  0.3125-0.35, half of the tokens semantic and half acoustic.

### Objective

- Diffusion velocity-prediction loss plus VQ commitment loss on the acoustic layer (Eq. 4, Eq. 9,
  Eq. 11, pp. 5-6); condition dropout for classifier-free guidance; cosine noise schedule
  (Sec. III-D, pp. 5-6).

### Training and compute

- 500k steps per token-rate setting on two A100 80 GB, batch 48, learning rate 1e-4 with 5k warm-up,
  10.24 s segments, a random one of the four semantic codebooks per batch (Sec. IV-D, p. 8).
- Longer audio: non-overlapping 10.24 s chunks for tokens; 6.25% overlapped windows in decoding
  (Sec. IV-D, p. 8).
- The ablations of Sec. V-C2 and V-C3 (Tables VI and VII) use 10% of the training data (Sec. IV-A,
  p. 6).

### Design choices

- Frozen k-means semantic codebook rather than a learned one: C7.
- Second, acoustic VQ layer: C6.
- Random semantic codebook size per batch: C8.
- Bidirectional over unidirectional LSTM, and larger acoustic codebook: C9.

## Assumptions

- A1: 16 kHz audio (Sec. IV-A, p. 6).
- A2: A frozen AudioMAE, pre-trained on AudioSet, supplies the semantic features (Sec. III-E, p. 6,
  Sec. IV-D, p. 8).
- A3: Offline encoding and decoding: a bidirectional LSTM, 10.24 s windows and an iterative diffusion
  decoder (reader's inference, Sec. III-C, p. 4, Sec. IV-D, p. 8).
- A4: DAC below 6 kbps is the authors' own retraining on SemantiCodec's data; DAC 6 kbps, Encodec and
  HiFi-Codec are released checkpoints (Sec. IV-B, p. 7).
- A5: Semantic content is measured by a two-layer MLP on time-averaged quantized features of six HEAR
  classification tasks, the codec frozen (Sec. IV-A, p. 6, Sec. IV-C, p. 7, Table III, p. 10).

## Claims

- C1: Average ViSQOL at 0.36, 0.70 and 1.40 kbps is 3.17, 3.55 and 3.81, above DAC at 0.47, 0.78 and
  1.41 kbps (2.39, 2.82, 3.13); speech WER is 19.6, 5.1, 3.4 against DAC's 28.2, 11.6, 5.0 [A1, A2, A3, A4] (Table II, p. 9).
- C2: Against codecs at higher rates: 0.36 kbps beats 1.41 kbps DAC in average ViSQOL (3.17 vs 3.13),
  0.70 kbps beats 1.5 kbps Encodec (3.55 vs 3.33) and is close to 2.0 kbps HiFi-Codec (3.57), and
  1.40 kbps matches 3.0 kbps Encodec (3.81 vs 3.82); 6 kbps DAC (4.54) stays far ahead [A1, A2, A3, A4] (Table II, p. 9).
- C3: In MUSHRA, 0.35 kbps SemantiCodec scores 55.7 against 47.8 for 1.5 kbps Encodec (reference
  93.9), and all three rates beat DAC at matching rates [A1, A2, A3, A4] (Fig. 3, p. 9, Sec. V-A, p. 9).
- C4: With all VQ layers, the six-task average is 52.5, 50.3 and 46.1% at 1.40, 0.70 and 0.35 kbps,
  above every baseline (Encodec 6 kbps 37.1, HiFi-Codec 40.3, DAC 6 kbps 33.4, DAC 1.41 kbps 43.5)
  but below unquantized AudioMAE (60.6); DAC 1.41 kbps is higher on NSynth pitch (80.9 vs 73.3)
  [A2, A5] (Table III, p. 10).
- C5: With the first VQ layer only, SemantiCodec keeps its accuracy (53.1, 50.1, 45.6%) while the
  baselines get 24.6-37.5% [A2, A5] (Table III, p. 10).
- C6: Without the acoustic VQ layer (50 tokens/s setting) reconstruction collapses: average ViSQOL 2.61
  and WER 55.6, against 3.55 and 5.1 [A1, A2, A3] (Table II, p. 9).
- C7: With 10% of the training data, replacing the k-means codebook with a learned VQ barely changes reconstruction (ViSQOL 3.57 vs
  3.60, WER 5.10 vs 4.57) but drops classification accuracy from 53.1 to 28.5% [A2, A5]
  (Table VII, p. 11, Sec. V-C3, p. 12).
- C8: Training with varying semantic codebook sizes beats a fixed 32768 codebook at every stack factor:
  ViSQOL 3.81/3.55/3.17 vs 3.78/3.41/3.04, WER 3.4/5.1/19.6 vs 3.6/6.3/21.8 [A1, A2]
  (Table IV, p. 11).
- C9: With 10% of the training data, a unidirectional LSTM raises WER (4.80 vs 4.57, ViSQOL 3.596 vs 3.602); acoustic codebooks of
  8192, 4096, 2048 give ViSQOL 3.602, 3.583, 3.550 with WER 4.57, 5.05, 4.66 [A1, A2]
  (Table VI, p. 11).
- C10: Accuracy rises with the number of k-means centroids: 49.0, 50.9, 52.1, 53.1% for 4096 to 32768
  [A2, A5] (Table V, p. 11).
- C11: Reconstruction is best at a guidance scale near 3 and improves sharply beyond about 25 DDIM
  steps [A1, A2] (Sec. V-C4, p. 12, Fig. 6, p. 11).

## Implementation notes

- DDIM step count and guidance scale used for the headline tables are not stated; Sec. V-C4 reports the
  best quality near scale 3 (source: assumption, Sec. V-C4, p. 12).
- Code and demos: https://haoheliu.github.io/SemantiCodec/ (source: Abstract, p. 1).

## Limitations / open questions

- A gap remains between quantized (53.1) and unquantized AudioMAE features (60.6) (Sec. V-B, p. 10).
- Higher sample rates are future work (Sec. IV-A, p. 6).
- Inconsistency: the introduction speaks of seven HEAR benchmarks; Table III reports six (Sec. I, p. 2;
  Table III, p. 10).
- Inconsistency: the first-layer-only row for 50 semantic tokens/s is labelled 0.70 kbps, where Table I
  gives 0.75 kbps for a 32768 semantic codebook (Table I, p. 8; Table III, p. 10).
- Table VI's WER is not monotonic in codebook size (C9), though the text says larger codebooks are
  better (Sec. V-C2, p. 11).
- Eq. 10 as printed puts weight w on the unconditional prediction, unlike the usual guidance form; it
  matches Sec. V-C4, where too large a scale dilutes the condition (reader's observation) (Eq. 10,
  p. 6, Sec. V-C4, p. 12).
- Open question: decoding latency; no run time is reported.

## Related

- uses [[huang2022masked]]: AudioMAE, the frozen semantic encoder the codec rests on.
- uses [[yang2023hificodec]]: baseline, and the source of its EMA codebook update.
- related [[kumar2023rvqgan]]: DAC is the main baseline, retrained here below 6 kbps.
- related [[defossez2023encodec]]: baseline codec.
- related [[borsos2023audiolm]]: also pairs k-means semantic tokens with acoustic tokens.
- related [[chen2023beats]]: discriminative audio self-supervision; this paper chooses AudioMAE.
- related [[guo2025discrete]]: review of semantic and acoustic speech tokens.
- related [[mousavi2025discrete]]: benchmarks audio tokenizers across bitrates.
- related [[siuzdak2024snac]]: another low-bitrate general codec.
- related [[ji2025wavtokenizer]]: another route to very low token rates, with one codebook.
- related (our setting): untested, reader's view. A candidate audio input for a game agent: at 25-50
  tokens/s (under 1 per 60 fps frame) with class-bearing tokens. Offline encoding (10.24 s windows,
  A3) would have to be changed for acting in real time, and no game audio is evaluated.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

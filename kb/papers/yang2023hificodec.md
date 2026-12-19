---
id: yang2023hificodec
title: "HiFi-Codec: Group-residual Vector quantization for High Fidelity Audio Codec"
authors: [Dongchao Yang, Songxiang Liu, Rongjie Huang, Jinchuan Tian, Chao Weng, Yuexian Zou]
year: 2023
venue: arXiv preprint
url: https://arxiv.org/abs/2305.02765
arxiv: 2305.02765
doi:
pdf_sha256: 59c441e3d674ac85778d0830c59b2e22b8bd290598f8b9d2d8ece302bee44605
tags: [audio, codec, vector-quantization, grvq, speech]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# HiFi-Codec: Group-residual Vector quantization for High Fidelity Audio Codec

## TL;DR

Group-residual VQ splits the latent into groups, each with its own residual quantizers, so more
codebooks sit in the first layer. With 4 codebooks HiFi-Codec scores a higher PESQ on reconstruction
than the released 24 kHz EnCodec with 8 or 12 (3.64 vs 3.01 and 3.21).

## Problem

Codecs used by generation models need many codebooks for good quality (EnCodec 12), which lengthens
the sequences to model, and their training recipes were not public (Abstract, p. 1; Sec. 1, p. 1).

## Method

### Setup

- Single-channel audio at 16 or 24 kHz in, reconstructed audio out (Sec. 3.1, p. 2; Table 1, p. 4).
- Training data: public TTS sets (LibriTTS, VCTK, AISHELL and more), mainly English and Chinese speech,
  over 1,000 hours (Abstract, p. 1; Sec. 4.2, p. 4).
- Metrics: PESQ and STOI of reconstructions; the test set is not stated (Sec. 4.1, p. 4).

### Architecture and sizes

- EnCodec/SoundStream-style convolutional encoder and decoder with a two-layer LSTM; C in {32, 48,
  64}, B = 4, strides (2, 4, 5, 8), (2, 4, 5, 6) or (2, 2, 2, 4) (Sec. 3.2, p. 3).
- GRVQ: the latent is split evenly into groups (two in Algorithm 1), each quantized by its own
  residual VQ, and the results concatenated (Sec. 3.3, Alg. 1, pp. 2-3; Fig. 1, p. 3).
- The 4-codebook model is 2 groups with 2 residual layers each (Sec. 1, p. 2).
- Codebook size: not stated.
- Discriminators: MS-STFT (5 window lengths 128-2048), multi-period and multi-scale (Sec. 3.4, p. 3).

### Objective

- Hinge adversarial loss, feature matching, L1 waveform and mel-spectrogram reconstruction, and a
  per-group commitment loss; the weights are not stated (Sec. 3.5, pp. 3-4; Eq. 1-5).

### Training and compute

- 8 GPUs (Abstract, p. 1). Steps, batch size, GPU type and time: not stated.

### Design choices

- Splitting into groups so the first residual layer carries more codebooks, to need fewer residual
  layers (Sec. 3.3, p. 3): C1, C2.

## Assumptions

- A1: Training data is speech from TTS corpora, over 1,000 hours, mainly English and Chinese
  (Sec. 4.2, p. 4).
- A2: Quality is judged by PESQ and STOI only, both speech metrics, with no listening test
  (Sec. 4.1, p. 4, Sec. 6, p. 5).
- A3: The released EnCodec was not trained on this paper's data (reader's inference, Table 1, p. 4).

## Claims

- C1: At 24 kHz and 320x downsampling, HiFi-Codec with 4 codebooks reaches PESQ 3.64 / STOI 0.95,
  above the released EnCodec with 8 (3.01 / 0.94) or 12 codebooks (3.21 / 0.95) [A1, A2, A3]
  (Table 1, p. 4).
- C2: At 24 kHz and 240x downsampling, 4 GRVQ codebooks match the authors' EnCodec reimplementation
  with 8 (PESQ 3.63 vs 3.62), and 8 codebooks give the best result in the table (PESQ 3.92, STOI 0.95)
  [A1, A2] (Table 1, p. 4, Sec. 4.3, p. 4).
- C3: At 16 kHz and 320x, HiFi-Codec with 4 codebooks (PESQ 3.22 / STOI 0.94) beats the authors'
  EnCodec with 8 (3.04 / 0.93) but not their SoundStream with 12 (3.26 / 0.95) [A1, A2]
  (Table 1, p. 4).
- C4: With plain RVQ most information sits in the first codebook (for speech, text and timbre can be
  recovered from it alone) and later codebooks add sparse detail (stated as an observation, no numbers)
  [A1] (Sec. 1, p. 1).

## Implementation notes

- A 1024-entry codebook would make the 16 kHz, 320x, 4-codebook model 2 kbps at 200 tokens/s, the
  figures SemantiCodec (liu2024semanticodec) uses for HiFi-Codec (source: assumption; the size is not stated).
- Code and pre-trained models: AcademiCodec, https://github.com/yangdongchao/AcademiCodec
  (source: Abstract, p. 1).

## Limitations / open questions

- No large-scale training data, so generalisation to universal audio is not validated (Sec. 6, p. 5).
- Objective metrics may be inaccurate and no subjective test was run (Sec. 6, p. 5).
- No downstream generation task is evaluated, though the codec is meant for generation (Sec. 6, p. 5).
- Inconsistency: Sec. 3.3 and Alg. 1 use two groups, while the 8-codebook model is described as 4
  codebooks per layer over two residual layers (Sec. 3.3, p. 3; Sec. 4.3, p. 4).
- Open question: how much of C1's gap comes from the TTS training data rather than GRVQ (A3).

## Related

- uses [[zeghidour2022soundstream]]: encoder-decoder design and RVQ.
- extends [[defossez2023encodec]]: its architecture and MS-STFT discriminator, with grouped RVQ.
- related [[kumar2023rvqgan]]: another codec that improves on the same baseline.
- related [[ji2025wavtokenizer]]: goes further, to one codebook.
- related [[wu2024overview]]: its C7 is about this codec's GRVQ, under the name AcademiCodec.
- related [[guo2025discrete]]: review of grouped and residual speech quantizers.
- related (our setting): none concrete (untested): speech codec, evaluated only with speech metrics.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

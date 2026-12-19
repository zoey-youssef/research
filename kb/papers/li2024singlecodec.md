---
id: li2024singlecodec
title: "Single-Codec: Single-Codebook Speech Codec towards High-Performance Speech Generation"
authors: [Hanzhao Li, Liumeng Xue, Haohan Guo, Xinfa Zhu, Yuanjun Lv, Lei Xie, Yunlin Chen, Hao Yin, Zhifei Li]
year: 2024
venue: Interspeech 2024
url: https://arxiv.org/abs/2406.07422
arxiv: 2406.07422
doi: 10.21437/Interspeech.2024-1559
pdf_sha256: b13644cca6a29edb34fb290b3c46e56588a774de5d464ceb65936af633bc408a
tags: [audio, speech, codec, single-codebook, low-bitrate, disentanglement, text-to-speech, vq-vae]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# Single-Codec: Single-Codebook Speech Codec towards High-Performance Speech Generation

## TL;DR

A mel-spectrogram VQ-VAE with one 8192-entry codebook (304 bps) plus a continuous global speaker
vector. It beats one-codebook EnCodec and TiCodec in reconstruction, and VALL-E on its tokens gets the
best naturalness and speaker-similarity scores (N-MOS 4.02, WER 13.2).

## Problem

Multi-codebook speech codecs make language-model TTS predict several sequences, hurting efficiency
and stability, while one token sequence cannot easily hold both content and acoustics (Sec. 1, p. 1).

## Method

### Setup

- Mel-spectrogram (24 kHz, hop 256, window 1024) in and out; BigVGAN vocodes it (Sec. 2.1, p. 2;
  Sec. 3.3, p. 3).
- Data: LibriTTS, Hi-Fi TTS, VCTK, AISHELL-1 and AISHELL-3, 1,165.3 h of English and Chinese speech;
  reconstruction test on 100 sentences from unseen speakers (Sec. 3.1, p. 3; Sec. 3.4, p. 3).

### Architecture and sizes

- Conformer encoder, VQ, convolutional decoder; downsampling 4 (1024 samples in total, about 23
  tokens/s), codebook 8192, model size 256, Conformer width 1024 (Sec. 3.3, p. 3).
- Reference encoder (6 Conv2d layers and a GRU) reads another segment of the utterance (600 frames, the
  coded segment being 200) and its output g is subtracted in the encoder and added in the decoder
  (Sec. 2.2, p. 2; Sec. 3.3, p. 3).
- Two-layer BLSTMs (hidden 128) before and after the quantizer; hybrid sampling (convolution plus
  pooling down, transposed convolution plus replication up); a resampling module that downsamples then
  residual-connects after upsampling (Sec. 2.3, Sec. 2.4, Sec. 2.5, p. 2; Sec. 3.3, p. 3).

### Objective

- VQ-VAE with a discriminator for perceptual quality (Sec. 2.1, p. 2). Loss terms and weights: not
  stated.

### Training and compute

- 300k iterations, batch 1024, one V100 (Sec. 3.3, p. 3).
- TTS: VALL-E (Amphion) on each codec's tokens, 8 A800, 70 epochs; only the autoregressive stage for
  single-codebook codecs (Sec. 3.3, p. 3).

### Design choices

- Continuous global reference vector from a long segment: C3.
- BLSTM, hybrid sampling, Conformer encoder and resampling modules: C4, C5.
- Mel rather than waveform coding (Sec. 1, p. 1; Sec. 3.6, p. 4).

## Assumptions

- A1: English and Chinese speech (Sec. 3.1, p. 3).
- A2: Time-invariant information (timbre, acoustic environment) can be carried by one vector per
  utterance from a reference segment (Sec. 2.2, p. 2).
- A3: The stated 304 bps counts the frame tokens only, not the continuous vector g (reader's inference,
  Sec. 2.2, p. 2).
- A4: A pre-trained BigVGAN turns decoded mel-spectrograms into audio (Sec. 2.1, p. 2).

## Claims

- C1: At 304 bps Single-Codec (STOI 0.842, PESQ 1.933, MCD 4.017, UTMOS 3.031, speaker cosine 0.817)
  beats one-codebook EnCodec (0.765, 1.319, 4.515, 2.521, 0.599) and TiCodec (0.808, 1.694, 4.486,
  2.919, 0.684), both at 750 bps [A1, A2, A3, A4] (Table 1, p. 3).
- C2: Two-codebook TiCodec at 1500 bps is better on STOI (0.866), PESQ (2.140), MCD (3.865) and UTMOS
  (3.079), and worse on speaker similarity (0.762) [A1, A2, A3, A4] (Table 1, p. 3).
- C3: A reference encoder improves a plain VQ-VAE on every metric, and a 600-frame reference beats a
  200-frame one (e.g. PESQ 1.591, 1.797, 1.819; speaker cosine 0.727, 0.790, 0.809) [A1, A2, A4]
  (Table 1, p. 3, Sec. 3.4, p. 3).
- C4: Adding the BLSTM and hybrid-sampling modules to the long-reference model, then the Conformer
  encoder, then the resampling module gives PESQ 1.819, 1.912, 1.901, 1.933 and UTMOS 2.983, 3.081,
  3.029, 3.031: UTMOS peaks before the Conformer and drops when it is added [A1, A2, A4] (Table 1, p. 3).
- C5: Without the BLSTM the commitment loss diverges (plain VQ-VAE), rises slowly (short reference,
  less so with the long one) or stays high and flat (hybrid sampling only); with it, all variants
  converge [A1] (Sec. 3.5, p. 4, Fig. 2, p. 4).
- C6: In zero-shot TTS with VALL-E (30 English and Chinese sentences, 20 listeners), Single-Codec gets
  N-MOS 4.02 and speaker S-MOS 4.13, above EnCodec with 8 codebooks (3.77, 4.02) and one-codebook
  TiCodec (3.68, 3.97), with speaker cosine 0.792 vs 0.738 and 0.683 [A1, A2, A4] (Table 2, p. 4,
  Sec. 3.7, p. 4).
- C7: In the same test WER is 13.2 for Single-Codec, below every one- and four-codebook option
  (VQ-VAE 30.9, EnCodec-1 28.7, EnCodec-4 15.9, TiCodec-1 19.4) but above 8-codebook EnCodec (11.4)
  [A1, A2, A4] (Table 2, p. 4).

## Implementation notes

- 24000 / 1024 = 23.4 tokens/s of 13 bits each gives the 304 bps (source: assumption, reader's
  arithmetic from Sec. 3.3, p. 3).
- The EnCodec baseline is the AcademiCodec reimplementation (25 epochs); TiCodec is trained 300k steps,
  batch 40, on two V100 (source: Sec. 3.3, p. 3).
- Audio samples: https://kkksuper.github.io/Single-Codec (source: Sec. 1, p. 1).

## Limitations / open questions

- Inconsistency: the abstract claims higher reconstruction quality than multi-codebook codecs such as
  EnCodec and TiCodec, but Table 1 shows two-codebook TiCodec ahead on four of five metrics (C2), and
  Sec. 3.6 says "on par" (Abstract, p. 1; Table 1, p. 3; Sec. 3.6, p. 4).
- The bidirectional LSTM makes the codec non-causal (reader's observation, Sec. 2.3, p. 2).
- Future work is a more efficient single-codebook codec (Sec. 4, p. 4).
- Open question: how the comparison changes if g's bits are counted (A3).

## Related

- related [[yang2023hificodec]]: its AcademiCodec code supplies the EnCodec baseline.
- related [[defossez2023encodec]]: baseline codec.
- related [[ji2025wavtokenizer]]: another single-codebook codec, at 40 or 75 tokens/s.
- related [[zhang2024speechtokenizer]]: splits content from timbre across RVQ layers instead.
- related [[guo2025discrete]]: review of speech tokens.
- related [[mousavi2025discrete]]: compares tokenizers as inputs to VALL-E TTS.
- related (our setting): none concrete (untested): speech-only, and it relies on a speaker-like global
  vector that game sound has no counterpart for.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

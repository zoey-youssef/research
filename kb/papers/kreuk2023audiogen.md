---
id: kreuk2023audiogen
title: "AudioGen: Textually Guided Audio Generation"
authors: [Felix Kreuk, Gabriel Synnaeve, Adam Polyak, Uriel Singer, Alexandre Défossez, Jade Copet, Devi Parikh, Yaniv Taigman, Yossi Adi]
year: 2023
venue: ICLR 2023
url: https://arxiv.org/abs/2209.15352
arxiv: 2209.15352
doi:
pdf_sha256: 42ea065e3ac2c08fc2916a908da51e9e8ccd34673d33cd0e7604f80b3e7dfc4b
tags: [audio, text-to-audio, audio-language-model, codec, rvq, classifier-free-guidance, augmentation]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# AudioGen: Textually Guided Audio Generation

## TL;DR

Text-to-audio as token language modelling: a 16 kHz waveform codec, then an autoregressive
Transformer conditioned on T5 text features, with guidance and audio-text mixing augmentation.
AudioGen-large (1B) beats DiffSound on AudioCaps (FAD 1.82 vs 7.39, KL 1.69 vs 2.57).

## Problem

Generating general audio (not only speech or music) from a free-text caption. The authors name the
difficulties: overlapping sources are hard to separate, recordings carry noise and reverberation,
text-labelled audio is scarce, and high-fidelity audio gives very long sequences (Abstract, Sec. 1,
p. 1). The compared prior work is DiffSound, a diffusion model over mel-spectrogram VQ codes
(Sec. 2, p. 3).

## Method

### Setup

- Input: a text caption, or an audio prompt, or both; output: a 16 kHz waveform (Sec. 3.1, p. 3;
  Sec. 4.2, p. 8).
- Data: ten sets (AudioSet, BBC sound effects, AudioCaps, Clotho v2, VGG-Sound, FSD50K, Free To Use
  Sounds, Sonniss Game Effects, WeSoundEffects, Paramount Motion), about 4k h of training data after
  dropping samples whose tag or caption contains "speech" (Sec. 4.1, p. 6). Table 3 lists original
  hours before pre-processing (AudioSet 5.42k, Sonniss Game Effects 85) (Table 3, p. 15).
- Text: tag lists are joined into pseudo-sentences; stop words and numbers are removed and words
  lemmatised (Sec. 4.1, p. 6).

### Architecture and sizes

- Codec: SoundStream-style convolutional encoder and decoder; C = 32 channels, B = 4 blocks, strides
  (2, 2, 2, 4) (downsampling 32), a two-layer LSTM, one codebook of 2048 entries of 128 dimensions
  (Sec. 3.1, pp. 3-4). That is 500 tokens per second of audio (Sec. 3.2, p. 5).
- Language model: GPT2-style Transformer decoder with cross-attention to the text in every block;
  frozen pre-trained T5 text encoder, whose output is also concatenated in front of the audio
  embeddings (Sec. 3.2, p. 5; Fig. 1, p. 4).
- Base: 285M parameters, width 768, 24 layers, 16 heads, T5-base. Large: 1B, width 1280, 36 layers,
  20 heads, T5-large (Sec. 4.1, p. 7).
- Multi-stream variant: 2 codebooks of 1024 at downsampling 64, or 4 of 512 at 128, by residual VQ;
  the k code embeddings are averaged and k independent heads predict them (Sec. 3.2, pp. 5-6; Sec. 4.3, p. 8).

### Objective

- Codec: L1 on the waveform; L1 + L2 on 64-bin mel-spectrograms at scales 2^5 to 2^11; hinge
  adversarial loss from a multi-scale STFT discriminator (5 window lengths 128-2048); feature
  matching. The weighting coefficients are not stated (Sec. 3.1, pp. 4-5; Eq. 1, Eq. 2).
- Language model: cross-entropy on the next audio token (Eq. 3, p. 5); text conditioning dropped in
  10% of training samples for classifier-free guidance (Sec. 3.2, p. 5; Eq. 4).

### Training and compute

- Adam, batch 256, learning rate 5e-4, 3k warm-up steps then inverse square-root decay, 200k steps.
  Base: 64 A100s, about 5 days. Large: 128 A100s, about 1 week (Sec. 4.1, p. 7).
- Sampling: top-p with p = 0.25, guidance scale 3.0 (Sec. 4.1, p. 7).
- Codec training data, steps and hardware: not stated.

### Design choices

- Mixing augmentation (two clips overlapped at a random offset, SNR in [-5, 5], captions
  concatenated) (Sec. 4.1, p. 6): C3.
- Classifier-free guidance on an autoregressive model: C4.
- Text from a pre-trained T5 rather than a learned lookup table: comparable results, but the table
  can't handle unseen words (Sec. 3.2, p. 5).
- Single stream at downsampling 32 over multi-stream: C5.
- Audio-only pre-training of the language model gave no gain; the authors hypothesise that this is
  because it used the same labelled data (Sec. 4.2, p. 8).

## Assumptions

- A1: Audio is 16 kHz, encoded by the paper's own frozen codec into discrete tokens (Sec. 3.1, p. 3).
- A2: Training data is the ten-dataset mix of general sounds with most speech filtered out, about
  4k h (Sec. 4.1, p. 6).
- A3: Objective evaluation is FAD and classifier-output KL on the AudioCaps test set; the human study
  uses 100 files from it, at least 5 raters each (Sec. 4.1, pp. 6-7, Sec. 4.2, p. 7).
- A4: The baseline is the official DiffSound checkpoint, trained on AudioSet and fine-tuned on
  AudioCaps, so its training data differs from AudioGen's (Sec. 4.2, p. 7).

## Claims

- C1: On AudioCaps, AudioGen-base with mixing (285M) beats DiffSound (400M) on all four measures:
  quality 71.68 vs 65.68, text relevance 66.01 vs 55.91 (of 100), FAD 3.13 vs 7.39, KL 2.09 vs 2.57;
  AudioGen-large (1B) reaches 71.85, 68.73, 1.82, 1.69 [A1, A2, A3, A4] (Table 1, p. 7).
- C2: Trained on the same datasets as DiffSound (AudioSet and AudioCaps), AudioGen-base still scores
  better: KL 2.46 vs 2.57, FAD 4.39 vs 7.39 [A1, A3] (Sec. 4.2, p. 8).
- C3: For the base model, mixing augmentation raises text relevance (REL 63.23 to 66.01, KL 2.14 to
  2.09) with comparable quality (OVL 70.85 to 71.68) but worse FAD (2.84 to 3.13) [A1, A2, A3]
  (Table 1, p. 7, Sec. 4.2, p. 8).
- C4: Sampling without guidance (scale 1) is much worse than with it; FAD is lowest at scale 3.0 and
  KL falls monotonically, levelling off at 4.0 [A1, A2, A3] (Sec. 4.3, p. 8, Fig. 3, p. 9).
- C5: Going from 1 to 2 and 4 streams speeds up generation (base x2.0, x5.1; large x2.3, x3.6) but
  worsens generation: base FAD 3.13, 10.35, 9.68 and KL 2.09, 2.17, 2.36; large FAD 1.82, 6.89, 10.89
  and KL 1.69, 1.86, 2.59 [A1, A2, A3] (Table 2, p. 9).
- C6: The codec loses little perceptual quality across 1, 2 and 4 streams (5.37, 4.88, 4.39 kbps;
  ViSQOL 3.95, 3.94, 3.91) while SI-SNR falls (5.1, 4.5, 4.2 dB) [A1] (Table 2, p. 9).
- C7: A larger text encoder and a larger language model each improve KL by a similar amount (base/base
  2.09; large ALM 1.92; large T5 1.91), the larger ALM improving FAD far more (3.13 to 2.27, vs 3.03
  with the larger T5) [A1, A2, A3] (Table 5, p. 16).
- C8: In audio continuation, short audio prompts leave text more control and long ones less; text of
  an unrelated clip and the prompt weigh about equally at about 1.5 s of prompt, and text still makes
  a difference at 4 s [A1, A2] (Fig. 2, p. 7, Sec. 4.2, p. 8, Table 4, p. 16).

## Implementation notes

- Token rate: 16000 / 32 = 500 tokens/s with one 11-bit codebook, a nominal 5.5 kbps; Table 2's
  5.37 kbps is the paper's "effective bitrate" (source: assumption, reader's arithmetic from Sec. 3.1
  and Sec. 3.2; Sec. 4.3, p. 9).
- The text of Sec. 4.3 names guidance scales 1, 2 and 3 while Fig. 3 plots 1 to 5; Fig. 3's FAD
  minimum (about 1.8) matches AudioGen-large, so the sweep is presumably on the large model
  (source: assumption).
- Samples are linked at https://felixkreuk.github.io/audiogen; the paper states no code or weight
  release (source: Abstract, p. 1).

## Limitations / open questions

- Long token sequences make long-range modelling hard and inference slow; multi-stream relieves this
  at a cost in quality (Sec. 5, p. 9).
- Temporal order in captions is not understood ("then" vs "in the background") (Sec. 5, pp. 9-10).
- Speech is often unintelligible, since most speech was removed from training (Sec. 5, p. 10).
- The data is mostly from YouTube, with demographic and geographic bias (Sec. 5, p. 10).
- Open question: streaming use. The LSTM and convolutional codec is not analysed for causality or
  latency in this paper.
- Open question: how much of the DiffSound gap is data; the same-data comparison (C2) reports only
  KL and FAD, with no human study.

## Related

- uses [[zeghidour2022soundstream]]: the codec follows SoundStream's encoder-decoder and residual VQ.
- related [[defossez2023encodec]]: the same multi-scale STFT discriminator family; open-weights codec.
- related [[borsos2023audiolm]]: also language modelling over codec tokens, without text.
- related [[wu2024overview]]: the survey places AudioGen among SoundStream-based sound LMs (its C9).
- related [[mousavi2025discrete]]: compares tokenizers for text-to-audio language models by AudioCaps FAD (its C13).
- related (our setting): untested, reader's view. Only loosely relevant: our agents consume game
  audio rather than generate it, and 500 tokens/s (about 8 per 60 fps frame) is far too many for a
  policy input. The training mix includes a game sound-effects set (Sonniss).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

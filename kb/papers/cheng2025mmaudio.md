---
id: cheng2025mmaudio
title: "MMAudio: Taming Multimodal Joint Training for High-Quality Video-to-Audio Synthesis"
authors: [Ho Kei Cheng, Masato Ishii, Akio Hayakawa, Takashi Shibuya, Alexander Schwing, Yuki Mitsufuji]
year: 2025
venue: CVPR 2025
url: https://arxiv.org/abs/2412.15322
arxiv: 2412.15322
doi: 10.1109/CVPR52734.2025.02691
pdf_sha256: 9e791b04b1307332f9d5060226191e40269a0cdda33a1ea777f04182c88d4a11
tags: [audio, video-to-audio, text-to-audio, flow-matching, multimodal, synchronization, generation]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# MMAudio: Taming Multimodal Joint Training for High-Quality Video-to-Audio Synthesis

## TL;DR

A flow-matching transformer generating audio from video and/or text, trained jointly on audio-video
and audio-text data, with frame-rate synchronisation features. The 157M model improves most VGGSound
metrics over public methods (DeSync 0.483, best prior 0.654) and makes an 8 s clip in 1.23 s.

## Problem

Foley audio must match a video in meaning and in time. Video-to-audio models either train from scratch
on scarce audio-visual data (VGGSound, about 550 h) or bolt control modules onto pre-trained
text-to-audio models, which complicates the design (Sec. 1, pp. 1-2).

## Method

### Setup

- Input: video and/or a text prompt; output: audio at 16 or 44.1 kHz, 8 s in training (Sec. 3.5, p. 5).
- Data: VGGSound (about 180K 10 s videos, first 8 s used, class names as text) and audio-text pairs
  from AudioCaps (about 128 h), Clotho (31 h) and WavCaps (7,600 h), 951K clips; test-set overlaps are
  removed (Sec. 3.5.1, p. 5; App. E, p. 15).

### Architecture and sizes

- Audio latents from a VAE over mel-spectrograms (20-dim at 31.25 fps for 16 kHz, 40-dim at 43.07 fps
  for 44.1 kHz), decoded by the VAE and a BigVGAN vocoder (Sec. 3.1, p. 3; App. F, p. 16).
- N1 = 4 multimodal (MM-DiT) blocks with video, text and audio streams, then N2 = 8 audio-only blocks,
  width 448 (Sec. 3.3, p. 3; Sec. 3.5.2, p. 5).
- Conditions: CLIP visual features at 8 fps (1024-dim) and text (77 tokens); Synchformer visual
  features at 24 fps (768-dim) for timing (Sec. 3.3, p. 3; Fig. 2, p. 4).
- Global condition (timestep, pooled visual and text) through adaLN; the upsampled sync features are a
  per-frame adaLN condition on the audio stream (Sec. 3.3, Sec. 3.4, Eq. 4-6, pp. 4-5).
- Aligned RoPE (visual frequencies scaled by 31.25/8) and 1D-convolutional MLPs (Sec. 3.3, p. 4).
- Sizes: S 157M, M 621M (width 896), L 1.03B (N1 = 7, N2 = 14) (App. G.1, p. 16; Table A6, p. 17).

### Objective

- Conditional flow matching: regression of the velocity x1 - x0 on a linear noise-data path
  (Sec. 3.1, Eq. 1-3, p. 3); video and text masked with 10% probability for classifier-free guidance
  (Sec. 3.5.2, p. 5).

### Training and compute

- AdamW (betas 0.9, 0.95, weight decay 1e-6), learning rate 1e-4 with 1K warm-up, dropped to 1e-5 at
  80% and 1e-6 at 90% of 300K iterations, batch 512, post-hoc EMA, bf16; features precomputed
  (App. H, p. 18).
- H100s: S-16kHz 2 GPUs for 22 h; L-44.1kHz 8 GPUs for 38 h (Table A7, p. 18).
- Inference: 25 Euler steps, guidance 4.5 (Sec. 3.5.2, p. 5).

### Design choices

- Joint training with audio-text data, and text on both data kinds: C5, C6.
- Separate synchronisation module over summing sync features into the visual stream: C7.
- Aligned RoPE, ConvMLP and the block ratio: C8.
- Filling missing modalities with learnable tokens or zeros makes no significant difference
  (Table A3, p. 15).

## Assumptions

- A1: VGGSound is the only audio-visual training set; other audio comes with text only (Sec. 3.5.1,
  p. 5).
- A2: Frozen pre-trained feature extractors (CLIP, Synchformer), VAE and vocoder (Sec. 3.3, p. 3, App. F,
  p. 16, App. G.4, p. 17).
- A3: The whole clip is available at once: Synchformer works on overlapping 16-frame windows and the
  generator integrates the full sequence (reader's inference, App. G.4, p. 17, Sec. 3.2, p. 3).
- A4: Synchronisation and semantic alignment are scored by learned models (Synchformer DeSync,
  ImageBind score) (Sec. 4.1, p. 5).
- A5: Videos are real-world footage in the style of VGGSound's 310 classes (reader's inference,
  App. B, p. 14).

## Claims

- C1: On the VGGSound test set (about 15K videos, 8 s), MMAudio-S-16kHz (157M) scores FD_PaSST 70.19,
  FD_VGG 0.79, DeSync 0.483, ahead of every compared public method on these (best prior 84.57, 0.84,
  0.654), but not on IS (14.44, FoleyCrafter 15.68; only the 44.1 kHz models, 17.40-18.02, beat it);
  VATT has lower KL (1.48 and 1.41 vs 1.65 and 1.59) and Seeing&Hearing,
  which optimises it at test time, a higher ImageBind score (33.99 vs 29.13) [A1, A2, A4, A5]
  (Table 1, p. 6).
- C2: Larger 44.1 kHz models improve FD_PaSST and ImageBind score with diminishing returns (L: 60.60, 33.22,
  DeSync 0.442) [A1, A2, A4] (Table 1, p. 6, Sec. 4.2, p. 6).
- C3: On the unseen Greatest Hits set, onset accuracy and F1 are higher than Frieren's (0.76 and 0.79
  vs 0.69 and 0.66 for S-16kHz) [A2, A3] (Table 2, p. 6, App. C, p. 14).
- C4: Used for text-to-audio on AudioCaps without fine-tuning, MMAudio gets the best CLAP at 44.1 kHz
  (M 0.351 vs GenAU-Large 0.285) and IS up to 12.08 (vs 11.75), but worse FD_VGG than GenAU (2.74-4.07
  vs 1.21) [A1, A2] (Table 3, p. 7).
- C5: Adding audio-text data to audio-visual-text training improves FD_PaSST from 77.38 to 70.19, IS
  12.53 to 14.44, ImageBind score 27.98 to 29.13 and DeSync 0.562 to 0.483; removing text from either data kind is
  worse than keeping both (FD 72.77, 71.01) [A1, A2, A4] (Table 4, p. 7).
- C6: From 10% of the audio-text data upward, results mostly improve with more of it, with
  diminishing returns (FD 79.21, 71.03, 70.19 and DeSync 0.514, 0.489, 0.483 at 10, 50, 100%; none:
  77.38, 0.562), but 10% is worse than none on FD (79.21 vs 77.38) and ImageBind score (27.47 vs
  27.98) [A1, A2, A4] (Table 5, p. 8).
- C7: Without sync features DeSync is 0.973 against 0.483 with the sync module (summing into the visual
  stream: 0.490, with higher IS 16.70); without them FD_PaSST (69.33) and ImageBind score (29.31) are
  slightly better than the default (70.19, 29.13) [A1, A2, A4] (Table 6, p. 8).
- C8: Aligned RoPE (DeSync 0.483 vs 0.496 non-aligned, 0.509 none), ConvMLP over MLP (0.483 vs 0.533)
  help synchrony; a 4/8 multimodal/single-stream block split beats 6/3 (0.509) and performs similarly
  to 2/13 (0.487) [A1, A2, A4] (Table 6, p. 8, Table 7, p. 8).
- C9: In a user study (23 raters, 8 videos, 920 ratings per aspect) MMAudio-L is rated above the four
  chosen baselines on quality, semantic and temporal alignment (4.14, 4.52, 4.46; next best V-AURA
  3.59, 3.70, 3.65) [A5] (App. A, p. 13, Table A1, p. 13).
- C10: Against Movie Gen Audio (13B, over 100 times more data) on synthetic MovieGen videos, MMAudio-L in a user study (5 videos, 23 raters, 230 ratings per
  aspect) ties on quality (3.93), is slightly better on temporal (3.62 vs 3.52) and slightly worse on
  semantic alignment (4.26 vs 4.36); on 527 videos it ties on IS, is better on DeSync (0.771 vs
  1.006) and worse on ImageBind score (27.01 vs 36.26) [A4] (App. B, p. 13, App. B, p. 14,
  Table A2, p. 14).

## Implementation notes

- Code and models: https://hkchengrex.github.io/MMAudio (source: Abstract, p. 1).
- Visual-audio data are duplicated 5x (3x for M and L) to sample about 1:1 with audio-text data
  (source: App. H, p. 19, App. H, p. 20).
- Eq. A4 writes L_text where the sync sequence length is meant (source: assumption, App. G.4, p. 17).
- Time per 8 s clip on an H100 at batch 1, without disk IO: 1.23 s (S-16kHz) to 1.96 s (L)
  (source: Table A6, p. 17).

## Limitations / open questions

- Human speech comes out as unintelligible mumbling (Sec. 4.4, p. 8).
- Semantic alignment falls on concepts outside the training classes (App. B, p. 14).
- VGGSound holds re-uploaded duplicates that ID-based overlap removal misses (App. H, p. 20).
- Inconsistency: Sec. 3.5.1 calls train/test contamination minor (under 1% of test sets), but Table A4
  has 59.5% of the AudioCaps test set in AudioSet and 15.1% in VGGSound (Sec. 3.5.1, p. 5, Table A4,
  p. 16).
- Sec. 4.2 says the small model is better than prior methods on distribution matching, audio quality,
  semantic and temporal alignment, with ImageBind score the only exception; VATT's two KL values are
  lower and FoleyCrafter's IS is higher (C1) (Sec. 4.2, p. 6, Table 1, p. 6).
- Sec. 4.3 says class labels change little without audio-text data (AVT vs AV), but DeSync differs,
  0.562 vs 0.502 (Table 4, p. 7).
- Open question: causal, low-latency use; only whole-clip generation is described (A3).

## Related

- uses [[girdhar2023imagebind]]: the ImageBind semantic metric.
- related [[saito2025soundreactor]]: frame-level online video-to-audio, compared against MMAudio.
- related [[kreuk2023audiogen]]: earlier text-to-audio with mixing augmentation and guidance.
- related [[liu2024semanticodec]]: also decodes audio with a generative model over mel latents.
- related (our setting): untested, reader's view. No direct use for acting agents (it generates sound
  from video, offline). The DeSync gain from frame-rate visual features (C7) is a hint that 8 fps
  semantic features are too coarse for audio-visual timing.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

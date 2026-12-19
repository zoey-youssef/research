---
id: baade2022maeast
title: "MAE-AST: Masked Autoencoding Audio Spectrogram Transformer"
authors: [Alan Baade, Puyuan Peng, David Harwath]
year: 2022
venue: Interspeech 2022 (arXiv v1 read)
url: https://arxiv.org/abs/2203.16691
arxiv: 2203.16691
doi: 10.21437/Interspeech.2022-10961
pdf_sha256: 8b6bfa4463377cf79326b979a3411a431009482075c04c1054c416de8e892286
tags: [audio, self-supervised, masked-autoencoder, spectrogram, audioset, speech, vit, training-efficiency]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# MAE-AST: Masked Autoencoding Audio Spectrogram Transformer

## TL;DR

Gives SSAST the MAE split: a deep encoder sees only unmasked spectrogram tokens, a shallow decoder
reconstructs. Pre-training gets 3x faster with half the memory and matches or beats SSAST on most
downstream tasks, but not speaker identification.

## Problem

SSAST pre-trains by masking 75% of the input yet runs self-attention over the mask tokens, so most
of its compute goes to them; reconstruction targets may also push low-level detail into the last
layers (Sec. 1, p. 1).

## Method

### Setup

- 16 kHz audio as 128-d log-mel filterbanks (25 ms frames, 10 ms shift), normalised to mean 0 and
  standard deviation 0.5, cut into 16×16 patches or 128×2 frames (Sec. 2.1, p. 1).
- Pre-training data: AudioSet (balanced and unbalanced) plus the LibriSpeech training set, labels
  discarded (Sec. 3.1, p. 3).
- Downstream: AudioSet (fine-tuned on the balanced part), ESC-50, Speech Commands (KS1, KS2),
  VoxCeleb speaker ID (SID), IEMOCAP emotion (ER) (Sec. 3.1, p. 3).

### Architecture and sizes

- ViT encoder over unmasked tokens only; decoder of transformer encoder blocks over encoder
  outputs plus a shared learned mask token; 12 heads, width 768; default 6 encoder and 2 decoder
  layers (12 encoder layers also run) (Sec. 2.1, p. 2, Table 1, p. 4).
- Fixed 1-D sinusoidal positional embeddings; no patch overlap (Sec. 2.1, pp. 1-2).
- Fine-tuning drops the decoder and mean-pools the encoder's outputs (Sec. 2.1, p. 2).

### Objective

- On masked tokens, one linear head each: MSE reconstruction, weighted by 10, plus an InfoNCE
  loss whose negatives are other masked tokens of the same clip (Sec. 2.3, pp. 2-3).

### Training and compute

- Adam, weight decay 0.01, learning rate 1e-4, polynomial decay, batch about 32, up to 600,000
  iterations, about two days on one Quadro RTX 8000 (Sec. 2.1, p. 2).

### Design choices

- Encoder sees no mask tokens (C1).
- Shallow decoder (C4). Patches for audio events, frames for speech, chunked masks (C5).
- Both losses; MAE-style reconstruction survives without the discriminative one (C6).

## Assumptions

- A1: A high masking ratio in pre-training (75% by default), so the encoder runs on a small part
  of the input (Sec. 1, p. 1).
- A2: Pre-training uses AudioSet plus LibriSpeech (Sec. 3.1, p. 3).
- A3: Downstream models start from the encoder and use SSAST's fine-tuning settings (SUPERB for
  KS1, SID and ER), with AudioSet fine-tuned on the balanced part only (Sec. 3.1, p. 3).
- A4: Scores are on the authors' AudioSet copy (86.4% of the original, gaps in balanced and eval
  refilled from the unbalanced set), with SSAST's released weights fine-tuned by them
  (Sec. 3.1, p. 3).

## Claims

- C1: At 75% masking and 12 encoder layers, encoding only unmasked tokens pre-trains 3x faster
  with 2x less memory than the same model run with mask tokens at every layer (8299 vs 24577
  s/epoch, 8227 vs 17719 MiB); with 6 layers the speedup is 1.8x [A1] (Sec. 3.2, p. 4,
  Table 4, p. 4).
- C2: 12-layer MAE-AST beats same-tokenization SSAST on AudioSet (patch 30.6 vs 28.6), ESC-50
  (90.0 vs 88.8 patch, 88.9 vs 85.9 frame) and emotion (59.8 vs 59.6, 62.1 vs 60.5), and frame
  KS1 (97.3 vs 96.7); it is 0.1-0.2 below on KS2 and patch KS1 [A1, A2, A3, A4]
  (Sec. 3.2, p. 3, Table 1, p. 4).
- C3: On speaker identification MAE-AST is worse than SSAST (frame: 63.3 vs 80.8 at 12 layers),
  and the 12-layer patch model failed to converge on it [A1, A2, A3, A4]
  (Sec. 3.2, p. 3, Table 1, p. 4).
- C4: In the default 6-encoder-layer model, more decoder layers (1 to 4) give only small gains if
  any, with task-dependent trends: AudioSet 28.8 to 27.6 and SID 42.8 to 32.7 fall, emotion 57.8 to
  59.1 rises [A1, A2, A3, A4] (Sec. 3.2, p. 3, Table 2, p. 4).
- C5: In the default 6-layer model, tokenization matters most: patches are better on audio-event
  tasks and frames on speech tasks; chunked masking helps or ties random masking for patch inputs on
  AudioSet, KS2 and emotion [A2, A3, A4] (Sec. 3.2, p. 3, Table 3, p. 4).
- C6: With a generative loss only, the default 6-layer MAE-AST far exceeds the 12-layer SSAST
  (AudioSet 26.1 vs 12.2, ESC-50 86.3 vs 74.2, and higher on all four speech tasks); the authors
  hypothesise the bottleneck makes the model extract more abstract features [A1, A2, A3, A4] (Sec.
  3.2, p. 4, Table 5, p. 4).
- C7: For the default 6-layer MAE-AST, the discriminative loss alone is better for audio tasks
  (AudioSet 28.5 vs 26.1, ESC-50 89.0 vs 86.3) and the generative one slightly better on speech
  (KS1, SID, ER) [A1, A2, A3, A4] (Sec. 3.2, p. 4, Table 5, p. 4).
- C8: Pre-training converges in 8 epochs (about 500,000 iterations), as SSAST does, and holds its
  AudioSet score when trained twice as long [A1, A2, A3, A4] (Fig. 2, p. 3, Sec. 3.2, p. 4).

## Implementation notes

- The 3x speedup is against the authors' own all-token variant in fairseq; the original SSAST
  code is much slower for library reasons (150,755 s/epoch) (source: Sec. 3.2, pp. 3-4,
  Table 4, p. 4).
- Chunked frame masking follows wav2vec 2.0 with span length 10, the start probability set so
  the average masked share matches the target (source: Sec. 2.2, p. 2).

## Limitations / open questions

- SSAST numbers differ from its paper because of the AudioSet copy (Table 1, p. 4).
- The text says MAE-AST matches or beats SSAST on all tasks but SID; Table 1 has it 0.1 below on
  KS2 and, for patches, 0.2 below on KS1 (Sec. 3.2, p. 3, Table 1, p. 4).
- The text says high masking ratios consistently help patch models; with random masking
  AudioSet is lower at 75% (26.7) than at 50% (27.6) (Sec. 3.2, p. 3, Table 3, p. 4).
- Open question: whether the encoder is frozen in the SUPERB tasks is not stated.

## Related

- extends [[gong2021ast]]: keeps the spectrogram-patch transformer and pre-trains it, via SSAST,
  without labels.
- uses [[he2021masked]]: the asymmetric masked-autoencoder design.
- related [[chen2023beats]]: keeps visible-only encoding at 75% masking but predicts discrete
  tokenizer labels.
- related [[koutini2022patchout]]: also saves training compute by not encoding dropped patches,
  there in supervised training.
- related [[huang2022masked]]: a concurrent audio MAE; it compares against MAE-AST on speech.
- related (our setting, untested): encoding only unmasked tokens would make audio pre-training on
  game sound cheaper; the paper shows the saving for pre-training only.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

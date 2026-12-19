---
id: niizumi2021byol
title: "BYOL for Audio: Self-Supervised Learning for General-Purpose Audio Representation"
authors: [Daisuke Niizumi, Daiki Takeuchi, Yasunori Ohishi, Noboru Harada, Kunio Kashino]
year: 2021
venue: IJCNN 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2103.06695
arxiv: 2103.06695
doi: 10.1109/IJCNN52387.2021.9534474
pdf_sha256: 93299471293083c09858007799989cb899cfdd6cfc90a5906cd01a11cfeecc76
tags: [audio, self-supervised, byol, augmentation, mixup, audioset, general-audio, cnn, byol-a]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# BYOL for Audio: Self-Supervised Learning for General-Purpose Audio Representation

## TL;DR

BYOL-A adapts BYOL to audio: two augmented views (mixup, random resize crop) of one log-mel
segment, no negatives. A small CNN pre-trained on AudioSet averages 77.8% linear-probe accuracy
on six tasks, against 68.7% for the authors' COLA reimplementation.

## Problem

Most audio self-supervised methods assume segments close in time are similar and far ones differ,
which the authors argue fails both for repetitive sounds like music and for short events
(Sec. I, p. 1).

## Method

### Setup

- Log-mel spectrograms of 16 kHz audio (64 ms window, 10 ms hop, 64 bins, 60-7800 Hz); 96-frame
  (about 1 s) crops in pre-training (Sec. IV-A1, pp. 4-5).
- Pre-training on AudioSet's 1,963,807 train clips without labels; a 210,315-clip subset for
  ablations (Sec. IV-A3, p. 5).
- Downstream, frozen encoder plus one linear layer: NSynth, UrbanSound8K, VoxCeleb1, VoxForge,
  Speech Commands V2 with 12 and 35 classes (Sec. IV-A4, Sec. IV-A5, p. 5).

### Architecture and sizes

- BYOL's online and target networks with projector and predictor MLPs (4096 hidden, 256 out) and
  an EMA target (τ = 0.99) (Sec. II-B, p. 3, Sec. IV-A3, p. 5).
- Encoder: three 3×3 conv blocks of 64 channels with max pooling, two linear layers of width d
  (dropout 0.3 between), then max plus mean over time; 0.6M (d = 512), 1.65M (1024) and 5.3M
  (2048) parameters (App. A, Table IV, p. 7).

### Objective

- BYOL's symmetrised mean squared error between normalised online predictions and target
  projections (Eq. 1, p. 3).

### Training and compute

- 100 epochs, Adam 3e-4, batch 256 (Sec. IV-A3, p. 5). Hardware and time: not stated.

### Design choices

- One segment, two views, no negatives (C1).
- Augmentations: pre-normalisation by training-set statistics; log-mixup-exp with a past input
  from a 2,048-entry queue, ratio λ ~ U(0, 0.4); random resize crop with range [0.6, 1.5] as an
  approximate pitch shift and time stretch; post-normalisation by batch statistics
  (Sec. III, Eq. 2, pp. 3-4, Sec. IV-A3, p. 5; C3, C4, C5).
- Values chosen by a preliminary search (Sec. IV-A3, p. 5).

## Assumptions

- A1: The representation is judged frozen with a linear classifier (Sec. IV, p. 4).
- A2: Pre-training data is AudioSet-like general audio in quantity (about 210k to 2M clips;
  FSD50K's 41k in one test) (Sec. IV-A3, p. 5, App. C, p. 8).
- A3: The information to keep is the dominant foreground sound and texture details, so mixing in
  other sounds and shifting pitch and time do not change what matters (Sec. I, p. 2).
- A4: The tasks are clip-level classification on the six downstream sets (Sec. IV-A4, p. 5).

## Claims

- C1: A representation learned from single segments, with no assumed relation between time
  segments, outperforms the authors'
  reimplementation of the two-segment contrastive COLA (with added normalisation) on the same
  encoder: average 73.3 /
  76.5 / 77.8% vs 60.5 / 66.2 / 68.7% at 512 / 1024 / 2048 dimensions
  [A1, A2, A3, A4] (Sec. IV-B, p. 5, Table I, p. 6).
- C2: BYOL-A at 2048 dimensions is best on all six tasks against the listed methods (NSynth 74.1,
  US8K 79.1, VoxCeleb1 40.1, VoxForge 90.2, SPCV2/12 91.0, SPCV2 92.2), including OpenL3 and
  COALA, references pre-trained with video or tags and scored with an MLP instead of a linear
  layer [A1, A2, A3, A4] (Sec. IV-B, p. 5, Table I, p. 6).
- C3: On the 210k AudioSet subset at 512 dimensions, mixup and random resize crop are
  complementary: average 63.9 (mixup only), 68.4 (crop
  only), 72.3 (both), though crop alone is better on VoxCeleb1 (34.5 vs 31.0)
  [A1, A2, A3, A4] (Sec. IV-C, p. 6, Table II, p. 6).
- C4: On the 210k AudioSet subset at 512 dimensions, mixing with other dataset samples works where
  Gaussian noise does not: it adds 3.9 over crop only (noise adds 0.9), and adding noise on top
  loses 1.8; noise alone gives 23.2 [A1, A2, A3, A4] (Sec. IV-C, p. 6, Table II, p. 6).
- C5: On the 210k AudioSet subset, removing pre-normalisation costs 1.8 to 3.4 points across mixup
  ratios 0.05 to 0.4, post- normalisation only 0.2 [A1, A2, A4] (Sec. IV-D, pp. 6-7, Table III, p.
  6).
- C6: On the 210k AudioSet subset, the augmentations also help the authors' COLA (60.9 to 68.2 with
  mixup and crop), but less than BYOL-A's 72.3, and crop adds little on two-segment inputs [A1, A2,
  A4] (App. B, Table V, p. 7).
- C7: Pre-training on FSD50K (41k clips, 500 epochs) gives 70.1 vs 72.3 from the 210k AudioSet
  subset, which the authors put down to the smaller data [A1, A2, A4]
  (App. C, Table VI, p. 8).

## Implementation notes

- Spectrogram input is exponentiated to linear scale, mixed, then logged again (source: Eq. 2,
  p. 4).
- The crop area may extend past the input in time (zero-filled, boundary 1.5× the frames) but not
  in frequency; it is resized bicubically (source: Sec. III-C, p. 4).
- Downstream crops are sized by each dataset's average duration, zero-padded at both ends
  (source: Sec. IV-A1, p. 5).

## Limitations / open questions

- On VoxCeleb1 (speaker identity) mixup hurts, which the authors attribute to lost voice detail
  (Sec. IV-C, p. 6).
- Accuracy rises with embedding size up to 2048, the largest tried (Table I, p. 6).
- COLA numbers compared per size are the authors' reimplementation, with added normalisation
  (Sec. IV-A6, p. 5).
- Open question: which data the augmentation values were searched on is not stated.

## Related

- related [[chen2020contrastive]]: SimCLR, the large-batch contrastive alternative that BYOL's
  lack of negatives avoids.
- related [[caron2021emerging]]: another two-view method with an EMA target and no negatives, on
  images.
- related [[laquatra2024benchmarking]]: the same frozen linear-probe style of evaluation on a
  different set of audio tasks.
- related (our setting, untested): a small (0.6M to 5.3M parameter) audio encoder that could run
  beside a game policy; its accuracy was measured on real-world audio, not game sound.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

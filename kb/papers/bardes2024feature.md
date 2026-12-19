---
id: bardes2024feature
title: "Revisiting Feature Prediction for Learning Visual Representations from Video"
authors: [Adrien Bardes, Quentin Garrido, Jean Ponce, Xinlei Chen, Michael Rabbat, Yann LeCun, Mahmoud Assran, Nicolas Ballas]
year: 2024
venue: TMLR 2024
url: https://arxiv.org/abs/2404.08471
arxiv: 2404.08471
doi:
pdf_sha256: fb84f79be128e7425263e8674fbc3f2ec991575c4b5880556cfb8f5fa9fd91ba
tags: [jepa, latent-prediction, video, self-supervised, masking, pretrained-encoder, attentive-probe]
area: representation-learning
area2: world-models
status: read
read: 2026-12-19
---

# Revisiting Feature Prediction for Learning Visual Representations from Video

## TL;DR

V-JEPA trains a video ViT only by predicting masked regions' features (L1, EMA target) on 2M videos.
Frozen with an attentive probe it beats pixel-reconstruction video models in most tests and leads
image models by 21 points on Something-Something-v2, but trails them on image classification.

## Problem

Self-supervision from video mostly reconstructs pixels, which spends capacity on low-level detail.
The paper asks how far predicting in representation space gets as the only objective, with no
pretrained image encoder, text, negatives or reconstruction (Sec. 1, Sec. 3, p. 1, p. 3).

## Method

Version read: arXiv v1 (15 Feb 2024), 23 pages; the TMLR version was not read.

### Setup

- Input: clips of 16 frames with temporal stride 4, resized to 224 or 384 pixels, cut into
  2x16x16 patches (1568 tokens at 224) (App. B, pp. 16-17).
- Pretraining data VideoMix2M: about 2M videos from HowTo100M, Kinetics-400/600/700 and
  Something-Something-v2, with the K400/600/700 and SSv2 validation overlap removed (Sec. 3.4, p. 4).
- Evaluation: K400, SSv2, AVA, ImageNet-1K, Places205, iNaturalist 2021 (Sec. 3.4, p. 5).

### Architecture and sizes

- Encoders ViT-L/16 (200M), ViT-H/16 (630M) and ViT-H/16 at 384 pixels (630M); no class token
  (Table 6, App. C, p. 7, p. 17).
- Predictor: a narrow ViT, 12 blocks of width 384, fed the visible tokens plus mask tokens that
  carry the masked positions (Sec. 3.3, p. 4). Target encoder: EMA of the context encoder (Sec. 3.1, p. 3).
- Attentive probe: one cross-attention layer with a learned query, then a two-layer MLP and a linear
  classifier; 12 heads in practice (Sec. 4.3, App. D.1, p. 6, p. 18).

### Objective

- L1 distance between predicted and stop-gradient EMA-encoder features, averaged over the masked
  tokens only (Eq. 1, Eq. 2, p. 3, p. 16).
- The stated motivation: with an optimal L1 predictor the encoder gradient is that of the median
  absolute deviation of the target given the context, and the EMA target keeps the predictor near
  optimal, which the authors hypothesise prevents collapse (Sec. 3.1, p. 3).

### Training and compute

- AdamW, 90K iterations, batch 3072 (2400 for H/384), learning rate 2e-4 to 6.25e-4 over 12K
  iterations then cosine to 1e-6, weight decay 0.04 to 0.4, EMA 0.998 to 1.0, all schedules computed
  over 112,500 iterations and truncated; A100 80G, bfloat16 (Table 8, App. C, pp. 17-18).
- Wall-clock: compared only as a measured-and-extrapolated figure (Fig. 5, p. 8); total GPU hours
  are not stated.

### Design choices

- Predict features, not pixels: ablated with the same masking and schedule budget (C1).
- Multi-block masking (8 blocks of 15% and 2 blocks of 70%, over all frames, about 90% masked)
  rather than random tubes or a causal split (Sec. 3.2, p. 4) (C4).
- Two masks per clip (short- and long-range) sharing one target pass, several blocks per mask, high
  spatial and temporal masking ratios (ViT-B ablations, Fig. 8, App. E.4, pp. 21-23).
- L1 instead of I-JEPA's loss, found more stable; no ablation is shown (Sec. 3.1, p. 3).
- Attentive instead of average pooling in frozen evaluation (C3).

## Assumptions

- A1: Pretraining video is internet and benchmark video at the 2M scale (VideoMix2M), which includes the training splits of K400 and SSv2, two evaluation sets (Sec. 3.4, p. 4).
- A2: Frozen evaluation uses an attentive probe trained with labels on each downstream task, with several clips and views on video; AVA instead uses a linear classifier on region features (App. D.1, App. D.2, pp. 18-19).
- A3: Baselines are compared as published: they differ in pretraining data, amount of data seen, schedule and, for some, model size (Table 5, Table 6, p. 7).
- A4: The design ablations of Tables 1-4 are run for 90K iterations and scored on a single center view, at ViT-L/16 except Table 2's ViT-H rows; the App. E.4 masking ablations use ViT-B/16 (Sec. 4, Table 1-4, App. E.4, pp. 5-6, p. 21).
- A5: The downstream tasks are recognition and action-localization benchmarks on natural images and video (Sec. 3.4, p. 5).

## Claims

- C1: Predicting features instead of normalised pixels, ViT-L/16 on VideoMix2M, gives frozen K400 73.7 vs 68.6, SSv2 66.2 vs 66.0, ImageNet 74.8 vs 73.3, and fine-tuned K400 85.6 vs 85.4; the SSv2 and fine-tuning gaps are 0.2 points [A1, A2, A4, A5] (Table 1, Sec. 4.1, p. 5).
- C2: Average frozen accuracy over K400, SSv2 and ImageNet rises with pretraining set size (ViT-L: 70.9 at 700K, 71.0 at 900K, 71.1 at 1900K, 71.5 at 2000K; ViT-H: 72.0 at 900K, 72.8 at 2000K), but the best set per task differs (ViT-L K400 is best on K710 alone, 75.8) [A1, A2, A4, A5] (Table 2, Sec. 4.2, pp. 5-6).
- C3: Attentive instead of average pooling of the frozen ViT-L features raises K400 from 56.7 to 73.7 and SSv2 from 50.1 to 66.2 [A1, A2, A4, A5] (Table 3, p. 6).
- C4: Multi-block masking scores K400/SSv2/ImageNet 72.9/67.4/72.8, against 71.9/63.6/72.2 for a causal split with 12 context frames, 61.3/49.8/66.9 with 6, and 51.5/46.4/55.6 for random tubes at 0.9 (K710+SSv2 data) [A1, A2, A4, A5] (Table 4, Sec. 4.4, p. 6).
- C5: At ViT-L (or Hiera-L) scale and frozen, V-JEPA (270M samples, 90K iterations) beats OmniMAE, VideoMAE and Hiera on K400, SSv2, AVA, Places205 and iNat21 (80.8, 69.5, 25.6, 60.3, 67.8); on ImageNet OmniMAE is higher (75.1 vs 74.8) [A1, A2, A3, A5] (Table 5, Sec. 5.1, pp. 7-8).
- C6: Fine-tuned at ViT-L scale, V-JEPA gets 85.6 on K400 and 75.1 on SSv2: it ties Hiera-L on SSv2 while seeing fewer samples, and Hiera-L is higher on K400 (87.3) [A1, A3, A5] (Table 5, Fig. 4, pp. 7-8).
- C7: Frozen, V-JEPA ViT-H/16 at 384 pixels scores K400 81.9, SSv2 72.2, AVA 25.0, ImageNet 77.4 (77.9 with a two-layer attentive probe), Places205 62.8 and iNat21 72.6, above each listed video-pretrained baseline (MVD, OmniMAE, VideoMAE, VideoMAEv2, Hiera) on all six [A1, A2, A3, A5] (Table 6, Sec. 5.2, Abstract, pp. 7-9, p. 1).
- C8: Against frozen image models, V-JEPA H/16 at 384 pixels leads on SSv2 by over 21 points (72.2 vs 50.6 for DINOv2) and on AVA, and trails DINOv2 on K400 (81.9 vs 83.4), ImageNet (77.4 vs 86.2) and iNat21 (72.6 vs 88.8) [A1, A2, A3, A5] (Table 6, Sec. 5.2, pp. 7-8).
- C9: Cutting probe labels from 50% to 5% per class, V-JEPA H/384 falls 80.6 to 68.2 on K400 and 67.9 to 54.0 on SSv2, a smaller drop than MVD (77.2 to 62.6, 61.0 to 42.9), VideoMAE (78.2 to 62.3, 60.5 to 41.4) or VideoMAEv2 (67.8 to 37.0, 54.0 to 28.0); 3 splits each [A1, A2, A3, A5] (Table 7, Sec. 5.3, p. 9).
- C10: V-JEPA reaches its frozen SSv2 accuracy with about 2x less pretraining wall-clock time than the large pixel-prediction models, timed on one GPU at batch 10 and extrapolated linearly to batch 2400 [A1, A2, A3, A5] (Fig. 5, Sec. 5.2, p. 8).
- C11: With fine-tuning at ViT-H, V-JEPA gets 86.6 on K400 and 77.0 on SSv2 after 270M samples; MVD, pretrained on K400 plus ImageNet-1K images with 2400M samples, is higher on both (87.2, 77.3) [A1, A3, A5] (Table 15, App. E.2, pp. 21-22).
- C12: Attentive probing also helps image baselines on average, though not everywhere: DINOv2 goes 38.3 to 50.0 on SSv2 and 86.5 to 86.2 on ImageNet, OpenCLIP 35.8 to 34.8 and 86.2 to 85.3 [A2, A3, A5] (Table 13, App. E.1, p. 19, p. 21).
- C13: A diffusion decoder trained on the frozen predictor's outputs for masked regions, without the visible pixels, samples content spatially and temporally consistent with the unmasked video; some samples keep objects through partial occlusion (qualitative only) [A1] (Fig. 6, Sec. 6, pp. 9-10).

## Implementation notes

- Patch embedding is a 3D convolution with 2x16x16 kernel and matching stride, plus 3D sin-cos position embeddings (source: App. B, p. 16).
- Predictor heads equal the backbone's (source: App. C, p. 17).
- Augmentation: random resized crop scale 0.3-1.0, aspect 0.75-1.35, horizontal flip (source: Table 8, p. 17).
- Probe training: AdamW, 20 epochs, learning rate 1e-3 to 0 cosine, weight decay 0.01 (source: Table 9, p. 18).
- Images are duplicated into still clips to evaluate video models; two identical frames suffice (source: App. D.1, p. 19).
- Code: https://github.com/facebookresearch/jepa, commit not recorded (source: the paper's first page).

## Limitations / open questions

- Authors: the video datasets likely lack the visual diversity of web-scale image data, which they offer as a hypothesis for the image-task gap (Sec. 5.2, p. 9).
- Internal inconsistency: Table 3's caption says +17.3 points on K400, the table gives 73.7 - 56.7 = 17.0 (p. 6).
- Internal inconsistency: the Sec. 5.2 margins over video baselines (+5 SSv2, +2 K400, +5 AVA, +1 ImageNet) do not all hold for one V-JEPA model: the 224 H/16 is below OmniMAE on ImageNet (75.9 vs 76.3), the 384 one leads AVA by 4.3 (Table 6, pp. 7-8).
- Internal inconsistency: App. E.2 says ViT-H beats VideoMAE by 1.2 on SSv2; Table 15 gives 77.0 vs 74.8 (pp. 21-22).
- Internal inconsistency: DINOv2 SSv2 is 50.6 in Table 6 and 50.0 in Table 13 (p. 7, p. 21).
- Open question: the data-scaling rows span only 0.6 average points at ViT-L and 0.8 at ViT-H, with no repeated runs reported.
- Open question: no downstream control task is tested; whether these features help an RL or planning agent is not shown here.

## Related

- extends [[assran2023joint]]: I-JEPA's masked latent prediction on video, with an L1 loss and full-duration 3D blocks (Sec. 3.1, p. 3).
- related [[assran2025vjepa]]: V-JEPA 2 scales this encoder (VideoMix22M, ViT-g) and adds an action-conditioned predictor for planning.
- related [[oquab2024dinov2]]: the main frozen image baseline; higher on appearance tasks, 21 points lower on SSv2.
- related [[he2021masked]]: masked pixel reconstruction, the objective V-JEPA replaces.
- related [[yu2024tokenizer]]: also compares what a masked model should predict (tokens against raw pixels) on SSv2.
- related (our setting), untested: a frozen video encoder whose features separate motion is one candidate
  teacher or auxiliary target for a game agent; nothing here was run on game frames, small fast
  sprites, control or a 60 Hz budget.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

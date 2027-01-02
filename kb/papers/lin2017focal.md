---
id: lin2017focal
title: Focal Loss for Dense Object Detection
authors: [Tsung-Yi Lin, Priya Goyal, Ross Girshick, Kaiming He, Piotr Dollár]
year: 2017
venue: ICCV 2017
url: https://arxiv.org/abs/1708.02002
arxiv: 1708.02002
doi: 10.1109/iccv.2017.324
pdf_sha256: 2e6f45b97007009f32b82a3c19f35638d8da7022d8d4e4416b9078de91339f71
tags: [focal-loss, class-imbalance, object-detection, hard-example-mining, retinanet, loss-reweighting, small-objects]
area: training-tuning
area2: segmentation
status: read
read: 2027-01-01
---

# Focal Loss for Dense Object Detection

## TL;DR

Scales cross entropy by (1 − p_t)^γ so that easy background anchors stop dominating training. RetinaNet
with it reaches 39.1 COCO AP (800 px, 1.5× longer training), above the detectors compared; its 600 px
model gets 36.0 AP in 122 ms, faster than the two-stage one it about matches.

## Problem

One-stage detectors score about 100k densely placed anchors, almost all easy background, which wastes
training signal and can overwhelm the few foreground ones; two-stage detectors avoid this with a
proposal stage and sampling heuristics (Sec. 1, p. 2, Sec. 2, p. 3). Sampling and hard example mining
were the usual remedies (Sec. 2, p. 3).

## Method

### Setup

- COCO box detection: train on trainval35k, ablations on minival (5k images), main results on test-dev
  (Sec. 5, p. 6).
- Anchors are foreground at IoU ≥ 0.5 with a box, background below 0.4, ignored between; each gets a
  K-way one-hot target (Sec. 4, p. 4).

### Architecture and sizes

- RetinaNet: ResNet-50 or 101 with a Feature Pyramid Network, levels P3–P7, 256 channels (Sec. 4, p. 4).
- 9 anchors per position (3 scales × 3 aspect ratios), areas 32² to 512² (Sec. 4, p. 4).
- Class subnet and class-agnostic box subnet: four 3×3 conv layers of 256 filters and an output conv,
  shared across levels, separate from each other (Sec. 4, p. 5).
- Inference: threshold 0.05, at most 1k boxes per level, NMS 0.5 (Sec. 4.1, p. 5).

### Objective

- p_t = p for the true class and 1 − p otherwise; FL(p_t) = −α_t (1 − p_t)^γ log p_t on sigmoid
  outputs (Eq. 2, Eq. 5, p. 3). α_t is the class-balance weight, α for foreground (Sec. 3.1, p. 3).
- Summed over all ~100k anchors of an image and divided by the number of anchors assigned to a box,
  not by all anchors (Sec. 4.1, p. 5).
- γ = 2, α = 0.25; plus smooth L1 for box regression (Sec. 4.1, p. 5, p. 6).

### Training and compute

- SGD on 8 GPUs, 16 images per batch, 90k iterations, learning rate 0.01 divided by 10 at 60k and 80k,
  weight decay 1e-4, momentum 0.9, horizontal flips only (Sec. 4.1, p. 6).
- Backbones pretrained on ImageNet-1k (Sec. 4.1, p. 5). 10 to 35 hours for the Table 1e models
  (p. 6). The final model adds scale jitter and trains 1.5× longer (Sec. 5.3, p. 8).

### Design choices

- Reshape the loss rather than sample (C1, C4); keep the α weight as well (C2); choose α and γ together
  (C3); initialise the foreground prior to π = 0.01 (C6); the exact form of the loss is not crucial
  (C7); 3 scales and 3 aspect ratios (C9); an FPN backbone, as the last ResNet layer alone gave low AP
  (preliminary, no numbers, Sec. 4, p. 4).

## Assumptions

- A1: Training examples are extremely imbalanced, a few foreground among very many easy background
  ones (e.g. 1:1000) (Sec. 3, p. 3).
- A2: The loss is a classification loss on per-example sigmoid outputs with a known target class, so
  p_t exists for every example (Sec. 3, p. 3, Sec. 4.1, p. 5).
- A3: The task is supervised box detection on COCO, where labelled boxes say which anchors are
  foreground (Sec. 5, p. 6, Sec. 4, p. 4).
- A4: The detector is RetinaNet on an ImageNet-pretrained ResNet-FPN backbone (Sec. 4.1, p. 5).
- A5: The last classification layer starts with a low foreground prior (π = 0.01) (Sec. 5.1, p. 6).

## Claims

- C1: Focal loss with γ = 2, α = 0.25 gives 34.0 AP against 31.1 for the best α-balanced cross entropy
  (α = 0.75), same network (ResNet-50-FPN, 600 px, minival) [A1, A2, A3, A4, A5] (Table 1a, Table 1b, p. 6).
- C2: Plain cross entropy with the prior initialisation gets 30.2 AP at α = 0.5 and α = 0.75 adds 0.9
  points; the two sides differ: under-weighting foreground collapses (10.8 AP at α = 0.25, 0.0 at
  0.10), while over-weighting it costs a few points (30.8, 28.7 and 25.1 at α = 0.90, 0.99 and 0.999)
  [A1, A2, A3, A4, A5] (Table 1a, p. 6, Sec. 5.1, p. 7).
- C3: The best α falls as γ rises (0.75 at γ ≤ 0.2, 0.5 at γ = 0.5, 0.25 at γ ≥ 1); AP with best α is
  31.4, 31.9, 32.9, 33.7, 34.0 and 32.2 for γ = 0.1, 0.2, 0.5, 1, 2, 5, and α = 0.5 at γ = 2 is 0.4
  lower [A1, A2, A3, A4, A5] (Table 1b, p. 6, Sec. 5.1, p. 7).
- C4: Focal loss (36.0 AP, ResNet-101-FPN) beats the best OHEM setting tried (32.8: batch 128, NMS 0.5,
  no 1:3 ratio) by 3.2 points; OHEM with a 1:3 ratio does no better [A1, A2, A3, A4, A5] (Table 1d, p. 6, Sec. 5.1, p. 7).
- C5: In a converged γ = 2 model, raising γ changes the spread of loss over positives little (about the
  hardest 20% hold half) but concentrates the negative loss on a small fraction of hard negatives
  [A1, A2, A3, A4] (Sec. 5.1, Fig. 4, p. 7).
- C6: With default initialisation and cross entropy, training diverges quickly; setting the final bias
  for π = 0.01 enables learning (30.2 AP), and results are insensitive to the exact π [A1, A2, A3, A4]
  (Sec. 3.3, Sec. 5.1, p. 4, p. 6).
- C7: The variant FL* = −log σ(γx_t + β)/γ is nearly as good (33.8 and 33.9 AP against 34.0 for FL and
  31.1 for CE); the authors expect any loss that cuts the weight of well-classified examples to work
  [A1, A2, A3, A4, A5] (Table 3, App. A, p. 9).
- C8: A hinge loss on p_t was unstable and gave no meaningful results (early experiments, no numbers)
  [A1, A2, A3, A4] (Sec. 5.1, p. 7).
- C9: One square anchor gives 30.3 AP; 2 or 3 scales with 3 ratios give 34.2 and 34.0, and 4 scales
  do not help (33.8) [A1, A3, A4, A5] (Table 1c, p. 6, Sec. 5.2, p. 8).
- C10: On test-dev, trained with scale jitter and 1.5× longer (37.8 AP for ResNet-101 without),
  RetinaNet-101-800 reaches 39.1 AP and ResNeXt-101 40.8, against 36.8 for the best two-stage and 33.2
  for the best one-stage model compared [A1, A3, A4, A5] (Table 2, p. 8).
- C11: RetinaNet-101-600 about matches FPN Faster R-CNN (36.0 against 36.2 AP) at 122 ms against
  172 ms per image on an M40 GPU [A1, A3, A4, A5] (Sec. 5.2, Table 1e, Fig. 2, p. 1, p. 6, p. 8).
- C12: Small-object AP rises with input resolution: with ResNet-101, AP_S is 11.6, 14.7, 17.4, 19.1 and
  20.2 at 400 to 800 px (ResNet-50: 11.2 to 18.9), at 81 to 198 ms per image [A1, A3, A4, A5] (Table 1e, p. 6).
- C13: RetinaNet's small-object AP on test-dev (21.8, ResNeXt 24.1) is above every compared detector
  (best other 18.2; these models train with scale jitter and 1.5× longer), while its large-object AP
  (50.2, ResNeXt 51.2) is below Faster R-CNN TDM's 52.1 [A1, A3, A4, A5] (Table 2, p. 8).

## Implementation notes

- All new conv layers except the classification output start with bias 0 and Gaussian weights with
  σ = 0.01; that output's bias is −log((1 − π)/π) (source: Sec. 4.1, p. 5).
- The loss layer combines the sigmoid with the loss for numerical stability (source: Sec. 3.2, p. 3).
- α here weights the rare (foreground) class, so 0.25 weights foreground below background at γ = 2
  (source: Sec. 4.1, p. 5).
- Code: https://github.com/facebookresearch/Detectron, not read here (source: Abstract, p. 1).

## Limitations / open questions

- The paper handles class imbalance, not object size: no loss term depends on size, and no table
  isolates the loss's effect on AP_S (reader's observation, Table 1, p. 6).
- α and γ were chosen on minival, the split the ablations report (reader's observation, Table 1, p. 6).
- Table 1e is on test-dev and Table 1d on minival, yet both give 36.0 for ResNet-101 at 600 px; two
  rows of Table 1d (OHEM 128 at NMS 0.7, OHEM 1:3 128) are identical (reader's observations, p. 6).
- Faster high-frame-rate detection was out of scope (Sec. 5.2, p. 8).
- Open question: does the down-weighting of easy examples carry over to regression or pixel
  reconstruction losses? The paper only tests classification (reader).

## Related

- related [[seo2022masked]]: another small-target problem, met there in the representation rather than
  by reweighting the loss.
- related [[carion2020endtoend]]: uses a focal loss for its panoptic mask head; DETR is a detector
  without anchors.
- related [[jiang2026olaf]]: trains its linear probe with this loss at γ = 2.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

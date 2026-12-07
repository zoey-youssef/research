---
id: radosavovic2020designing
title: Designing Network Design Spaces
authors: [Ilija Radosavovic, Raj Prateek Kosaraju, Ross Girshick, Kaiming He, Piotr Dollár]
year: 2020
venue: CVPR 2020 (arXiv v1 read)
url: https://arxiv.org/abs/2003.13678
arxiv: 2003.13678
doi:
pdf_sha256: ea2d65be47f5a29aaf0de0893a57aff5cbb0c4c8ada6cda89adc9da4d8f1c4d3
tags: [regnet, design-space, efficient-architecture, convolutional-networks, activations, flops, latency, imagenet, model-scaling]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-05
---

# Designing Network Design Spaces

<!-- Copy read: arXiv v1 (12 pages: main text pp. 1-9, App. A-D pp. 10-11, references p. 12; all
read). Licence: arXiv's non-exclusive distribution licence (abstract page); the note paraphrases
and copies no figures. -->

## TL;DR

Narrows a space of CNN structures by sampling and training populations, ending at RegNet: block
widths follow a quantised linear rule. Across sampled models, activations track V100 inference
time better than FLOPs (r 0.90 against 0.64), and RegNets run up to about 5x faster than EfficientNets.

## Problem

Manual design and architecture search mostly yield single networks tuned to one setting; the
paper instead designs the space itself, to find principles that hold across a population and
across compute regimes (Sec. 1, p. 1, Sec. 2, p. 2).

## Method

- A design space's quality is the error distribution of sampled, trained models, plotted as an
  EDF `F(e) = (1/n) Σ 1[e_i < e]`; an empirical bootstrap gives likely ranges of the best
  parameter values (Sec. 3.1, p. 3, Eq. 1).
- AnyNetX: stem (3×3 stride-2, 32 channels), four stages of residual bottleneck blocks with group
  convolution (X block), head; each stage has depth d_i, width w_i, bottleneck ratio b_i and
  group width g_i, 16 dimensions, input 224 (Sec. 3.2, p. 4, Fig. 3, Fig. 4).
- 500 models of 360-400 MF (multiply-adds) trained 10 epochs per design space (Sec. 3.2, p. 4).
- Refinements: shared b, shared g, widths non-decreasing, depths non-decreasing (Sec. 3.2,
  pp. 4-5). Then RegNet: `u_j = w_0 + w_a·j` for blocks j < d, quantised to
  `w_j = w_0·w_m^round(s_j)` where `u_j = w_0·w_m^s_j`; six parameters d, w_0, w_a, w_m, b, g
  (Eq. 2-4, p. 5, p. 6).
- Space sizes (dimensions, configurations): A 16, 1.8e18; B 13, 6.8e16; C 10, 3.2e14; D 10,
  1.3e13; E 10, 5.5e11; RegNet 6, about 3.0e8 (Table 1, p. 6).
- RegNetY adds squeeze-and-excitation (ratio 1/4) after the 3×3 convolution (Sec. 4, p. 7,
  App. D, p. 11).
- Final models: best of 25 random settings per flop regime, retrained 5 times for 100 epochs;
  no regularisation but weight decay (Sec. 5, p. 8).

## Assumptions

- A1: ImageNet classification; design-space statistics come from 224² inputs unless noted
  (Sec. 3.1, p. 3, Sec. 3.2, p. 4)
- A2: The block types and four-stage structure of the AnyNet space (stem and head fixed)
  (Sec. 3.2, p. 4)
- A3: Short training with no regularisation except weight decay (10 or 25 epochs for populations,
  100 for final models) (Sec. 3.2, p. 4, Sec. 4, p. 7, Sec. 5, p. 8)
- A4: Inference time is for 64 images on one NVIDIA V100; the software stack and precision are
  not stated (Fig. 12, p. 7, Fig. 15, p. 8)
- A5: "Flops" are multiply-adds and "activations" the size of the output tensors of all
  convolution layers (footnote 3, p. 3, Sec. 4, p. 7)

## Claims

- C1: Sharing the bottleneck ratio across stages, then also the group width, leaves the error
  distribution essentially unchanged [A1, A2, A3] (Sec. 3.2, p. 4, p. 5, Fig. 5)
- C2: Requiring non-decreasing stage widths improves the EDF substantially, and non-decreasing
  depths improves it further; constant or decreasing values are much worse
  [A1, A2, A3] (Sec. 3.2, p. 5, Fig. 7)
- C3: The best models of each space are well fitted by the quantised linear width rule, and
  RegNetX has better average error than AnyNetX while keeping the best models; about 32 random
  samples are likely to give good models [A1, A2, A3] (Sec. 3.3, p. 6, Fig. 8, Fig. 9)
- C4: The ordering RegNetX > AnyNetX-E > AnyNetX-A holds at higher flops (800MF), more epochs,
  five stages and other block types [A1, A3] (Sec. 3.4, p. 6, Fig. 10)
- C5: The best models' depth is stable at about 20 blocks (60 layers) across flop regimes
  [A1, A2, A3] (Sec. 4, p. 7, Fig. 11)
- C6: The best models use bottleneck ratio 1.0 (no bottleneck) and width multiplier about 2.5;
  g, w_a and w_0 grow with flops [A1, A2, A3] (Sec. 4, p. 7, Fig. 11)
- C7: Over sampled models of about 0.2-1.6B flops, V100 time for 64 images correlates more strongly with activations
  (r = 0.897) than with flops (r = 0.643) [A1, A2, A4, A5] (Sec. 4, p. 7, Fig. 12)
- C8: For the best models, activations grow about as 6.5·√f, parameters as 3.0 + 5.5·f and
  inference time (ms) as 24·√f + 6.0·f, with f in billions of flops
  [A1, A4, A5] (Sec. 4, p. 7, Fig. 12)
- C9: Constraining RegNetX (b = 1, d ≤ 40, w_m ≥ 2, limited parameters and activations) is best
  at all flop regimes with fewer parameters and activations
  [A1, A3, A5] (Sec. 4, p. 7, Fig. 13)
- C10: An inverted bottleneck degrades the RegNetX EDF slightly and depthwise convolution
  (g = 1) more [A1, A3] (Sec. 4, p. 7, Fig. 14)
- C11: Unlike EfficientNet's finding, varying input resolution does not help RegNetX: 224² is
  best, even at higher flops [A1, A3] (Sec. 4, p. 7, Fig. 14)
- C12: Adding squeeze-and-excitation (RegNetY) improves the EDF [A1, A3] (Sec. 4, p. 7, Fig. 14)
- C13: At 600MF, RegNetX/Y reach 25.9/24.5% top-1 error in the basic 100-epoch setup, against
  originally reported errors of MobileNet 29.4, MobileNetV2 25.3, ShuffleNet 26.3, ShuffleNetV2
  25.1, NASNet-A 26.0, AmoebaNet-C 24.3, PNASNet-5 25.8, DARTS 26.7
  [A1, A3] (Sec. 5.1, p. 8, Table 2)
- C14: Grouped by activations, RegNetX has lower error than ResNe(X)t at similar V100 time:
  3.2GF 21.7% and 57 ms (ResNet-50 23.2, 53); 6.4GF 20.8, 92 (ResNeXt-50 21.9, 78; ResNet-101
  21.4, 90); 12GF 20.3, 137 (ResNeXt-101 20.7, 137; ResNet-152 20.9, 130)
  [A1, A3, A4, A5] (Sec. 5.2, p. 9, Table 3)
- C15: At fixed flops, V100 time varies by family: ResNet-50 / ResNeXt-50 / RegNetX-4.0GF
  53/78/69 ms; ResNet-101 / ResNeXt-101 / RegNetX-8.0GF 90/137/94; ResNet-152 / ResNeXt-152 /
  RegNetX-12GF 130/197/137, with RegNetX at equal or lower error
  [A1, A3, A4, A5] (Table 3, p. 9)
- C16: In the same 100-epoch setup, EfficientNet-B0/B1/B2 beat the paired RegNetY (24.9/24.1/23.4
  against 25.9/24.5/23.7% error) and RegNetY-1.6GF/4.0GF/8.0GF beat B3/B4/B5 (22.0/20.6/20.1
  against 22.5/21.2/21.5) [A1, A3] (Sec. 5.3, p. 9, Table 4)
- C17: V100 times, EfficientNet against paired RegNetY (ms): B0 34/19, B1 52/19, B2 68/22, B3
  114/39, B4 240/68, B5 504/113; activations (M) 6.7/3.9, 10.9/4.3, 13.8/5.2, 23.8/8.0,
  48.5/12.3, 98.9/18.0 [A1, A4, A5] (Table 4, p. 9)
- C18: RegNetX-8.0GF (also written RegNetX-8000 and RegNetX-F8000) is about 5x faster than EfficientNet-B5 on the V100 with lower
  error [A1, A3, A4] (Sec. 5.3, p. 9, Table 4)
- C19: EfficientNet activations grow linearly with flops, from scaling resolution and depth,
  while RegNet's grow with the square root, which makes EfficientNet slow to train and run on
  GPUs [A4, A5] (Sec. 5.3, p. 9)
- C20: Training enhancements change EfficientNet-B0's error from 25.6% (100 epochs) to 25.0 (250),
  24.4 (250 with DropPath) and 23.7 (original, 350 and more
  enhancements) [A1] (Table 7, p. 11, App. C, p. 11)
- C21: On ImageNetV2, model ranks are generally preserved with smaller gaps
  [A3] (App. A, p. 10, Table 5, Table 6)
- C22: Fixed depth d = 20 matches variable depth across flop regimes (100 epochs)
  [A1, A2, A3] (App. B, p. 10, Fig. 19)
- C23: At 6.4GF, three-stage networks are considerably worse than four-stage, and b = 1/2 is
  worse than b = 1 [A1, A2, A3] (App. B, p. 10, Fig. 19)
- C24: Swish beats ReLU for RegNetY at low flops and loses at high flops; with g = 1 Swish is much
  better [A1, A3] (App. B, p. 10, Fig. 20)
- C25: Learning rate 0.1 and weight decay 5e-5 trends are stable across flop regimes and
  schedules [A1, A2] (Fig. 21, p. 11, App. C, p. 11)

## Implementation notes

- RegNetX V100 ms for 64 images (flops B / params M / activations M): 200MF 10 (0.2/2.7/2.2);
  400MF 15 (0.4/5.2/3.1); 600MF 17 (0.6/6.2/4.0); 800MF 21 (0.8/7.3/5.1); 1.6GF 33
  (1.6/9.2/7.9); 3.2GF 57 (3.2/15.3/11.4); 4.0GF 69 (4.0/22.1/12.2); 6.4GF 92 (6.5/26.2/16.4);
  8.0GF 94 (8.0/39.6/14.1); 12GF 137 (12.1/46.1/21.4); 16GF 168 (15.9/54.3/25.5); 32GF 318
  (31.7/107.8/36.3) (source: Fig. 15, p. 8)
- RegNetY ms: 200MF 11, 400MF 19, 600MF 19, 800MF 22, 1.6GF 39, 3.2GF 67, 4.0GF 68, 6.4GF 104,
  8.0GF 113, 12GF 150, 16GF 189, 32GF 319 (source: Fig. 16, p. 8)
- The d, g, w_a, w_0, w_m of each named model are in the legends of Fig. 15 and Fig. 16; not
  transcribed here (source: Fig. 15, p. 8)
- Sampling: d_i ≤ 16, w_i ≤ 1024 divisible by 8, b in {1, 2, 4}, g in {1, 2, ..., 32},
  log-uniform; RegNet d < 64, w_0, w_a < 256, 1.5 ≤ w_m ≤ 3 (source: Sec. 3.2, p. 4, Sec. 3.3,
  p. 6)
- Final constrained space further limits 12 ≤ d ≤ 28 (source: Sec. 4, p. 7)
- Width/group compatibility: g = w if g > w, else round w to a multiple of g; applied to the
  bottleneck width when there is one; group-width range raised at high flops (e.g. 16-64 at
  3.2GF) (source: App. D, p. 11)
- Training: SGD momentum 0.9, half-period cosine, weight decay 5e-5; population runs batch 128
  on 1 GPU with lr 0.05 in Sec. 3 and 0.1 from Sec. 4; 100-epoch runs use 8 GPUs, linear lr
  scaling and 5 warm-up epochs (source: footnote 5, p. 4, App. C, p. 11)
- Code: github.com/facebookresearch/pycls (source: footnote 2, p. 2)

## Limitations / open questions

- Only network structure is explored, not operators (Sec. 1, p. 2)
- Why Swish and depthwise convolution interact well is unclear (App. B, p. 10)
- Table 4's caption and Sec. 1 say RegNetY / RegNet outperform EfficientNet in most regimes or
  overall, but its own rows split 3-3 by pair (Table 4, p. 9, Sec. 1, p. 2)
- "Up to 5x faster" depends on the pair: B5 over RegNetY-8.0GF is 4.5x, over RegNetX-8.0GF 5.4x
  (reader's arithmetic on Table 4, p. 9, and Fig. 15, p. 8)
- Internal inconsistency: EfficientNet-B0 under 100 epochs is 24.9% error in Table 4 and 25.6%
  in Table 7 (p. 9, p. 11)
- Fig. 12 does not say which sampled population or software gave the correlations; its flop axis
  spans about 0.2-1.6B (Fig. 12, p. 7). C7's A1 and A2 rest on the reader's inference that the
  models come from the design spaces studied (it sits in the RegNetX analysis, Sec. 4, p. 7), so
  the r values say nothing about mixing operator families (reader's inference)
- Only server-GPU time is measured: no phone, CPU or TPU timings, although the text names TPUs
  as memory-bound too (Sec. 4, p. 7)
- Mobile-regime baselines use their originally reported errors and training setups
  (Table 2, p. 8)

## Related

- uses [[he2016deep]]: residual bottleneck blocks; ResNet is a baseline.
- uses [[hu2018squeeze]]: the squeeze-and-excitation op of RegNetY.
- related [[tan2019efficientnet]]: main baseline, retrained under the paper's setup.
- related [[sandler2018mobilenetv2]]: source of the inverted bottleneck tested.
- related [[dehghani2022misnomer]]: later cites activations as a runtime predictor and times
  RegNet.
- related [[ding2021repvgg]]: later times RegNetX models against RepVGG.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

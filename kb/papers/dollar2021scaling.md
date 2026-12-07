---
id: dollar2021scaling
title: Fast and Accurate Model Scaling
authors: [Piotr Dollár, Mannat Singh, Ross Girshick]
year: 2021
venue: CVPR 2021 (arXiv v1 read)
url: https://arxiv.org/abs/2103.06877
arxiv: 2103.06877
doi:
pdf_sha256: 8843f263bf37b6a70d53ba5b2efe2b612e7090ad01a16c120aabd930f4b83d97
tags: [model-scaling, activations, flops, latency, efficient-architecture, convolutional-networks, regnet, efficientnet, imagenet]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-05
---

# Fast and Accurate Model Scaling

<!-- Copy read: arXiv v1 (10 pages: main text pp. 1-8, appendix p. 9, references p. 10; all
read). Venue from the arXiv abstract page's comments field. Licence: arXiv's non-exclusive distribution licence (abstract page); the note paraphrases
and copies no figures. -->

## TL;DR

Scaling a CNN mostly by width ("dWr") gives about the accuracy of compound scaling while
activations, which track GPU epoch time (r 0.99 for scaled versions of one model, against 0.81
for flops), grow as about s^0.6 in flop scale s (√s for width alone).

## Problem

Scaling strategies were compared on accuracy against flops, yet equal-flop scaled models can
differ widely in runtime on accelerators (Sec. 1, p. 2).

## Method

- Metrics: flops (multiply-adds), parameters, and activations (elements in conv output
  tensors). One conv layer: `f = w²r²k²`, `p = k²w²`, `a = wr²` (Sec. 3.1-3.2, p. 3, Eq. 1).
- Scaling flops by s: depth alone gives activations `s·a`, width alone `√s·a`, resolution alone
  `s·a`; uniform two-way dw or wr give `s^(3/4)`, dr gives `s`, dwr gives `s^(5/6)`
  (Table 1, Table 2, p. 3).
- Fast scaling family: `e_d = e_r = (1-α)/2`, `e_w = α`; `d' = s^e_d·d`, `w' = √s^e_w·w`,
  `r' = √s^e_r·r`, g scaled like w; then `p = s^((1+α)/2)`, `a = s^((2-α)/2)`. α = 1/3 is dwr,
  α = 1 is width only, default α = 0.8 (dWr) (Sec. 5, p. 5, Eq. 4-6, Table 4).
- Runtime: time of one ImageNet training epoch (about 1.2M images), PyTorch, 8 Volta 32GB GPUs,
  largest batch that fits per model (Sec. 4, p. 4).
- Baselines: EfficientNet, RegNetY and the new RegNetZ (inverted bottleneck b = 1/4, SiLU, squeeze-and-excitation,
  group conv, no nonlinearity after the last 1×1, no residual in stride-2 blocks)
  (Sec. 6.1, pp. 5-6, Fig. 3).
- Training: SGD momentum 0.9, label smoothing 0.1, mixup 0.2, AutoAugment, SWA, mixed
  precision, 5 warm-up epochs, exponential schedule; 1×/2×/4× = 100/200/400 epochs, 2× unless
  noted (Sec. 6.1, p. 6).

## Assumptions

- A1: Runtime is training epoch time in PyTorch on 8 Volta GPUs (memory-bandwidth-limited
  accelerators); inference times are not reported (Sec. 4, p. 4)
- A2: ImageNet classification with the paper's training setup (Sec. 6.1, p. 6)
- A3: Convolutional networks, whose complexity is dominated by, or proportional to, their conv
  layers (Sec. 3.2, p. 3)
- A4: The complexity formulas ignore quantisation of d, w, r and g and scale all stages alike
  (Sec. 3.2, Sec. 3.3, p. 3)
- A5: Scaled models come from the EfficientNet-B0, RegNetY and RegNetZ baselines
  (Sec. 6.1, p. 5)

## Claims

- C1: For a stage scaled s times in flops, activations grow by √s with width scaling, s with
  depth or resolution, and s^(5/6) with uniform compound scaling [A3, A4] (Table 1, Table 2, p. 3)
- C2: With fast scaling at α = 0.8, activations grow as s^0.60 and parameters as s^0.90 (dwr:
  s^0.83, s^0.67; width: s^0.50, s^1.00) [A3, A4] (Table 4, p. 5)
- C3: EfficientNet-B0 scaled four ways (dwr, dw, dWr, w; s < 100): epoch time correlates with
  flops at r = 0.99-1.00 within one strategy but r = 0.81 pooled, parameters 0.56 pooled, and
  activations 0.99 pooled [A1, A3, A5] (Fig. 2, p. 4, Sec. 4, p. 4)
- C4: For scaled versions of each of EfficientNet, RegNetY and RegNetZ activations predict epoch
  time at r = 0.99; pooled across the three r = 0.95, as operations such as ReLU and SiLU differ
  in runtime; some very large models also run slower than their activations predict (flop
  bound)
  [A1, A3, A5] (Fig. 2, p. 4, Sec. 4, p. 4)
- C5: Our EfficientNet reproduction, top-1 error % for B0-B5 (2× schedule): 22.7, 20.8, 20.0,
  18.8, 17.4, 16.7, with flops B 0.4/0.7/1.0/1.8/4.4/10.3, activations M
  6.7/10.9/13.8/23.8/49.5/98.9 and epoch min 2.8/4.6/5.9/9.5/19.2/40.8
  [A1, A2] (Table 5, p. 6)
- C6: At 4× schedule the reproduction beats the originally published (ICML) EfficientNet errors
  for B0-B4 (B5 not run at 4×) [A2] (Table 5, p. 6, Sec. 6.1, p. 6)
- C7: Uniform compound scaling (dwr) gives the best accuracy among d, w, r and dwr on all three
  baselines but slower models than width scaling; it is close to EfficientNet's searched
  compound rule in accuracy and runtime
  [A1, A2, A3, A5] (Sec. 6.2, p. 7, Fig. 4, Fig. 5)
- C8: For EfficientNet-B0 up to 4GF, each tested α < 1 (1/3, 2/3, 0.8) gives similar accuracy, clearly better than width
  scaling; dWr is nearly as fast as width scaling and much faster than dwr
  [A1, A2, A5] (Sec. 6.3, p. 7, Fig. 6)
- C9: On RegNets too dWr gives accuracy and speed; width scaling works better there than on
  EfficientNet, partly because g is scaled with w [A1, A2, A5] (Sec. 6.3, p. 7, Fig. 7)
- C10: Searched models beat scaled ones at 4GF (4× schedule): RegNetY by 0.6 points (17.7
  against 18.3), RegNetZ by 0.1 (16.9 against 17.0), with fewer parameters (22.4 against 36.2M;
  28.1 against 41.1M) [A2, A5] (Sec. 6.4, p. 8, Table 7)
- C11: Hybrid scaling (search at 4GF, then scale to 16GF) gives 16.6% error against 16.9% for
  scaling 500MF to 16GF (RegNetY, 4×), with 15.5B flops, 72.3M parameters, 30.7M activations and
  16.4 min against 16.2B, 112.7M, 29.4M, 17.8 min [A1, A2, A5] (Sec. 6.4, p. 8, Table 7)
- C12: Fast-scaled models up to 16GF are asymptotically faster than the original EfficientNets;
  scaled RegNetZ is most accurate at every flop level and RegNetY fastest
  [A1, A2, A5] (Sec. 6.5, p. 8, Fig. 8)
- C13: The error gap between scaled RegNetY and RegNetZ shrinks from 2.2 points at 500MF to 0.8
  at 16GF [A2, A5] (Sec. 6.5, p. 8)
- C14: 16GF models (flops B / activations M / epoch min / 4× error %): RegNetY-4GF→16GF
  15.5/30.7/16.4/16.6; RegNetY-500MF→16GF 16.2/29.4/17.8/16.9; RegNetZ-4GF→16GF
  15.9/51.3/33.2/16.0; RegNetZ-500MF→16GF 16.2/42.6/29.4/16.1; EfficientNet-B0→16GF
  16.2/61.8/25.8/16.8 (2×) [A1, A2, A5] (Table 8, p. 8)
- C15: RegNetY-4GF→16GF uses less memory and trains faster than EfficientNet-B4 (16.4 against
  19.2 min) with about 4x its flops, and is more accurate [A1, A2] (Sec. 6.5, p. 8, Table 8)
- C16: ResNet-50 and ResNeXt-50 retrained with the strong setup reach 20.5 and 19.5% error (4×),
  about 3 points below the original reports [A2] (Table 8, p. 8)
- C17: At higher flops RegNetZ beats both EfficientNet and a depthwise RegNetZ (g = 1), so much
  of its gain over EfficientNet comes from group convolution
  [A2, A5] (p. 9, Fig. 10)
- C18: Speed rankings across model families are implementation dependent (group convolution seems
  under-optimised), while activations' prediction of a scaled model's runtime is expected to hold
  regardless [A1] (p. 9)

## Implementation notes

- Learning rate 2.0 at batch 1024 on 8 GPUs, final decay factor 0.02; weight decay 2e-5
  (RegNet), 1e-5 (EfficientNet), none on batch-norm parameters (source: Sec. 6.1, p. 6,
  footnote 2, p. 6)
- Large models use a proportionally smaller batch size and learning rate (source: Sec. 6.1,
  p. 6)
- Baseline RegNets: best of 32 sampled configurations trained at 1× (source: footnote 3, p. 6)
- Make w divisible by g: g = w if g > w, else round w (source: Sec. 3.5, p. 4)
- Table 6 baselines (flops B / params M / acts M / epoch min / 4× error %): Y-500MF
  0.5/5.6/4.2/2.3/23.2; Z-500MF 0.5/7.1/5.9/3.1/21.0; Y-4GF-224 4.0/20.6/12.3/6.4/18.1; Y-4GF
  4.1/22.4/14.5/7.7/17.7; Z-4GF-224 4.0/26.9/20.8/11.3/17.0; Z-4GF 4.0/28.1/24.3/11.7/16.9
  (source: Table 6, p. 6)
- Code: github.com/facebookresearch/pycls (source: footnote 1, p. 2)

## Limitations / open questions

- Runtime depends on hardware; only GPUs are timed, and inference time is said to correlate
  highly with training time without numbers (Sec. 4, p. 4)
- Scaling stages uniformly keeps too many last-stage blocks, so scaled models have far more
  parameters than searched ones (Sec. 6.4, p. 8)
- The optimal scaling may depend on the task (Sec. 7, p. 8)
- The abstract's "close to O(√s)" for fast scaling is s^0.6 (Abstract, p. 1, Table 4, p. 5)
- Reader's check on C13: 2.2 and 0.8 match 4× errors of the 500MF-based models, while Fig. 8
  uses 2×, where the gaps are 2.6 and 1.1 (Table 6, p. 6, Table 8, p. 8, Fig. 8, p. 8)
- Open question: whether activations predict time on phone accelerators or CPUs is not tested.

## Related

- extends [[radosavovic2020designing]]: uses RegNets and the activation-runtime observation,
  adding scaling rules and the RegNetZ block.
- extends [[tan2019efficientnet]]: replaces compound scaling with width-led scaling.
- uses [[hu2018squeeze]]: squeeze-and-excitation in the Y and Z blocks.
- uses [[sandler2018mobilenetv2]]: inverted bottleneck of the Z block.
- related [[dehghani2022misnomer]]: later cites this on activations predicting runtime.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

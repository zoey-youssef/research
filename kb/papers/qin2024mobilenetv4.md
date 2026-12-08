---
id: qin2024mobilenetv4
title: "MobileNetV4: Universal Models for the Mobile Ecosystem"
authors: [Danfeng Qin, Chas Leichner, Manolis Delakis, Marco Fornoni, Shixin Luo, Fan Yang, Weijun Wang, Colby Banbury, Chengxi Ye, Berkin Akin, Vaibhav Aggarwal, Tenghui Zhu, Daniele Moro, Andrew Howard]
year: 2024
venue: ECCV 2024
url: https://arxiv.org/abs/2404.10518
arxiv: 2404.10518
doi: 10.1007/978-3-031-73661-2_5
pdf_sha256: e617d74ed21e65780435b77efdccaec4341ecd2eebe1e1f97f2da2c3c1eaf5bf
tags: [mobile-cnn, on-device-inference, mobile-latency, neural-architecture-search, roofline-model, distillation]
area: distillation-compression
area2:
status: read
read: 2026-12-08
---

# MobileNetV4: Universal Models for the Mobile Ecosystem

## TL;DR

Searches CNN and CNN-attention models from a universal inverted bottleneck and a mobile multi-query
attention block, reported mostly Pareto-optimal on phone CPUs, GPUs, DSP, Apple Neural Engine and
EdgeTPU. A roofline model explains this; distillation reaches 87% ImageNet top-1.

## Problem

Mobile models are usually optimised for one kind of hardware and lose their advantage on others,
and MAC counts don't capture memory-bound accelerators (Sec. 1, Sec. 3, pp. 1-3). The goal is one
family that stays efficient across mobile CPUs, GPUs, DSPs and accelerators.

## Method

### Setup

- ImageNet-1K classification (train split only, top-1 on validation) and COCO 17 detection (Sec. 7, pp.
  10, 12).
- Latency devices: Pixel 6 CPU, Samsung Galaxy S23 CPU and GPU, Pixel 4 Hexagon DSP and GPU, Pixel 7 Mali
  GPU, Pixel 6/7/8 EdgeTPU (Pixel 6 for search), iPhone 13 Neural Engine (Sec. 7.1, App. B, Table 5, p.
  10, p. 19).
- Benchmarking settings as in A1 and A2; batch size not stated (App. B, p. 19).

### Architecture and sizes

- Universal inverted bottleneck (UIB): pointwise expand and project with two optional depthwise
  convolutions, before the expansion and between; gives inverted bottleneck, ConvNeXt-like, FFN and
  ExtraDW variants. Stems use fused inverted bottlenecks (Sec. 4, Fig. 4, pp. 6-7).
- Mobile MQA: multi-query attention (one key/value head), optional stride-2 3×3 depthwise spatial
  reduction on keys and values, Einsum indices reordered to avoid transposes (Sec. 5, Eq. 2, App. G, pp.
  7-8, 30-31).
- Models and input sizes: Conv-S 224, Conv-M 256, Hybrid-M 256, Conv-L 384, Hybrid-L 384; heads as in
  MobileNetV3; hybrids interleave Mobile MQA with UIB in the last stages (Sec. 6.2, App. D, Table 11-15,
  pp. 10, 21-24).
- Parameters / MACs: Conv-S 3.8M / 0.2G, Conv-M 9.2M / 1.0G, Hybrid-M 10.5M / 1.2G, Conv-L 31M / 5.9G,
  Hybrid-L 35.9M / 7.2G (Table 6, p. 11).

### Objective

- Supervised ImageNet classification; the search uses TuNAS with latency targets (Sec. 6.1, App. A, pp.
  9-10, 19).
- Distillation: cross-entropy between a fixed EfficientNet-L2 teacher's soft labels and the student's
  probabilities (App. H, pp. 31-32).

### Training and compute

- Classification recipe: batch 4096 for Conv-S and Conv-M, 16384 for Hybrid-M, Conv-L and Hybrid-L, AdamW,
  cosine schedule, 9600 epochs for Conv-S and 500 for the others, with per-size augmentation and
  stochastic depth (Table 10, App. C, p. 20).
- Detection: RetinaNet with a 256-d separable FPN and head, 600 epochs, 384 px, batch 2048, Adam, L2 3e-5,
  cosine with 24 warm-up epochs (Sec. 7.2, p. 12).
- Distillation of Conv-L at batch 16k for 400 epochs: 2.3 hours on 128 TPU v5e (App. H, p. 32).
- Search: two stages (filter sizes first, then the depthwise layers), supernet trained up to 750 epochs on
  the JFT distillation set. Search compute is not stated (Sec. 6.1, pp. 9-10).

### Design choices

- Only widely supported operators (depthwise, pointwise, ReLU, BatchNorm, MHSA-style attention); avoid
  group convolution, squeeze-and-excitation, GELU and LayerNorm (C10).
- Large MAC-heavy early convolutions and large final fully connected layers (C9).
- UIB rather than only inverted bottlenecks or ConvNeXt blocks (C11).
- MQA instead of MHSA, Einsum reordering, key/value downsampling (C12, C13, C14).
- Two-stage search and distilled JFT data for the search (C15, C16).

## Assumptions

- A1: Android latencies come from TFLite files, int8 on CPU (XNNPACK, fastest core), Hexagon and EdgeTPU,
  fp16 on GPU, median of five means of about 1000 runs (App. B, p. 19).
- A2: Apple latencies are for one iPhone 13 (iOS 16.6.1, CoreMLTools 7.1) with fp16 Core ML MLProgram
  models (App. B, p. 19).
- A3: Latencies are single-image inference; the benchmark batch size is not stated (reader's inference,
  Sec. 5, App. G, p. 7, p. 30).
- A4: Baseline accuracies are the papers' reported ones, except MobileNetV1-V3, retrained with newer
  recipes; latencies are the authors' own measurements (Sec. 7.1, p. 10).
- A5: Each model runs at its own input size; the table doesn't give the baselines' sizes (reader's
  inference, Table 6, p. 11).
- A6: The roofline model ignores the software implementation and describes a target by one ridge point,
  fitted to that target's measurements (Sec. 3, App. F, footnote 3, p. 4, p. 26).
- A7: Distillation relies on an EfficientNet-L2 teacher and, for the full recipe, class-balanced resampled
  JFT-300M images (Sec. 8, App. H, p. 13, p. 31).
- A8: ImageNet-1K top-1 stands for model quality (Sec. 7.1, p. 10).
- A9: Tables 1-5, 7 and 17 state no precision; they are taken to follow App. B's one strategy for all
  Android targets (int8 on CPU and EdgeTPU, fp16 on GPU) (reader's inference, App. B, p. 19).
- A10: The Conv-L base of Table 2 and Table 17 runs at Conv-L's 384 px, and the Hybrid-M base of Table 3
  at Hybrid-M's 256 px (reader's inference, Table 13, Table 14, pp. 22-23).

## Claims

- C1: MNv4 ImageNet top-1 and latency (ms; Pixel 6 CPU / Pixel 8 EdgeTPU / iPhone 13 Core ML / Pixel 4
  Hexagon / Pixel 7 GPU / S23 CPU / S23 GPU; TFLite int8 on CPU, EdgeTPU, DSP, fp16 on GPUs, Core ML fp16;
  batch not stated): Conv-S (224) 73.8%, 2.4/0.7/0.6/2.4/8.4/1.8/2.0; Conv-M (256) 79.9%,
  11.4/1.1/1.1/7.3/18.1/8.6/4.1; Hybrid-M (256) 80.7%, 14.3/1.5/-/F/17.9/10.8/5.9; Conv-L (384) 82.9%,
  59.9/2.4/3.0/20.8/37.6/43.0/13.2; Hybrid-L (384) 83.4%, 87.6/3.8/-/F/61.3/61.8/18.1 [A1, A2, A3, A8]
  (Table 6, App. B, App. D, p. 11, p. 19, pp. 21-24).
- C2: Small baselines, top-1 and ms (Pixel 6 CPU / Pixel 8 EdgeTPU / iPhone 13 Core ML / Pixel 4 Hexagon /
  Pixel 7 GPU / S23 CPU / S23 GPU; TFLite int8 on CPU, EdgeTPU, DSP, fp16 on GPUs, Core ML fp16; batch not
  stated, input size not stated): MobileNetV2-0.5× 66%, 2.4/0.7/0.5/2.9/8.3/1.8/1.9; V3L-0.5× 69.2%,
  2.4/0.8/0.45/3.5/9.9/2.0/2.1; MobileOne-S0 71.4%, 4.2/0.7/0.5/2.9/10.7/3.3/1.7; MobileNetV2 73.4%,
  5.0/0.7/0.7/3.9/13.6/4.1/2.5; MobileNetV1 74.0%, 6.1/0.8/0.7/3.2/13.0/4.6/2.1 [A1, A2, A3, A4, A5, A8]
  (Table 6, App. B, p. 11, p. 19).
- C3: Medium baselines, top-1 and ms (Pixel 6 CPU / Pixel 8 EdgeTPU / iPhone 13 Core ML / Pixel 4 Hexagon
  / Pixel 7 GPU / S23 CPU / S23 GPU; TFLite int8 on CPU, EdgeTPU, DSP, fp16 on GPUs, Core ML fp16; batch
  and input size not stated unless given; "-" not benchmarked, F unsupported): FastViT-T8 75.6%,
  49.3/1.3/0.7/F/40.7/43.6/24.7; MobileNetV2-1.5× 76.8%, 9.3/0.9/1.0/5.6/16.4/7.3/3.3;
  MultiHardware-MAX-1.5× 77.9%, 9.8/1.0/-/5.7/23.2/-/4.1; MultiHardware-AVG-1.5× 78.2%,
  12.0/1.1/-/6.1/20.3/-/4.5; MobileNetV2-2.0× 78.4%, 13.9/1.1/1.5/6.9/19.1/10.6/4.2; MobileOne-S4 79.4%,
  26.7/1.7/1.5/9.0/28.6/19.4/5.9; FastViT-S12 79.8%, 83.0/1.8/1.6/F/75.0/69.2/47.0; MIT-EfficientViT-B1
  (224) 79.4%, -/-/2.4/-/-/18.1/5.0 [A1, A2, A3, A4, A5, A8] (Table 6, App. B, p. 11, p. 19).
- C4: Large baselines, top-1 and ms (Pixel 6 CPU / Pixel 8 EdgeTPU / iPhone 13 Core ML / Pixel 4 Hexagon /
  Pixel 7 GPU / S23 CPU / S23 GPU; TFLite int8 on CPU, EdgeTPU, DSP, fp16 on GPUs, Core ML fp16; batch not
  stated; input size not stated unless given; "-" not benchmarked, F unsupported): FastViT-SA12 80.6%,
  86.5/2.0/1.6/F/79.6/69.5/52.1; FastViT-SA24 82.6%, 171.6/3.2/2.4/F/131.9/136.3/107.5;
  MIT-EfficientViT-B2 (256) 82.7%, -/-/5.4/-/-/64.9/9.5; ConvNeXt-S 83.1%, 314.9/3.7/-/F/45.2/243.9/18.5;
  MIT-EfficientViT-B3 (224) 83.5%, -/-/12.2/-/-/125.9/18.4; FastViT-SA36 83.6%,
  241.6/4.3/-/F/186.5/206.3/138.1; NextViT-B (83.2%) has no latency [A1, A2, A3, A4, A5, A8] (Table 6,
  App. B, p. 11, p. 19).
- C5: The MNv4 convolutional models are mostly Pareto-optimal on phone CPUs, GPUs, DSP, Apple Neural
  Engine and EdgeTPU, which no other tested model family is; MobileNetV3 does well on CPUs but not
  EdgeTPU, DSP or GPU, FastViT on the Neural Engine but not CPU or GPU, EfficientViT on GPU but not the
  Neural Engine (devices and runtimes as in C1, batch not stated, each model at its own input size);
  coverage is incomplete: EfficientViT has no Pixel 6 CPU, EdgeTPU, DSP or Pixel 7 GPU numbers, hybrid
  models and ConvNeXt-S none on the DSP, MNv4-Hybrid, ConvNeXt-S, FastViT-SA36 and MultiHardware none on
  Core ML, MultiHardware none on the S23 CPU, NextViT-B none at all [A1, A2, A3, A4, A5, A8] (Sec. 7.1,
  Fig. 1, Table 6, p. 2, pp. 11-12).
- C6: MNv4 is about 2× faster than MobileNetV3 on CPU, and on EdgeTPUs as accurate and 2× as fast; Conv-M
  is over 50% faster than MobileOne-S4 and FastViT-S12 and 1.5 points above MobileNetV2 at similar
  latency; MIT-EfficientViT has over 2× MNv4's latency on iPhone 13 Core ML at equal accuracy, FastViT
  over 5× its latency on the S23 GPU (runtimes and precisions as in C1, batch not stated, each model at
  its own input size) [A1, A2, A3, A4, A5, A8] (Sec. 7.1, p. 11).
- C7: Hybrid models (MNv4-Hybrid, FastViT) and ConvNeXt fail on the Pixel 4 Hexagon DSP (TFLite int8);
  MNv4-Hybrid has no Core ML result because Mobile MQA lacked a PyTorch implementation [A1, A2] (Table 6,
  Fig. 1, p. 2, p. 11).
- C8: A fitted roofline model ranks measured latencies better than MAC counts on high-ridge-point targets,
  over the MobileNetV1-V4 convolutional models (Fig. 6). Spearman correlation, roofline vs MACs, with
  fitted ridge point (MACs/byte): Pixel 6 CPU (31.2) 0.973 vs 0.962; S23 CPU (39.7) 0.962 vs 0.940; Pixel
  4 DSP (347.3) 0.962 vs 0.758; Pixel 8 EdgeTPU (433.8) 0.973 vs 0.857 (all TFLite int8; batch and input
  sizes not stated) [A1, A3, A6] (Table 16, Fig. 6, App. F, p. 26).
- C9: In the roofline analysis, low-ridge-point hardware (CPUs) is mostly compute-bound, so large Conv2D
  layers are expensive there but add capacity cheaply on accelerators; high-ridge-point hardware is
  memory-bound, where fully connected and depthwise layers are expensive. MNv4 puts big convolutions first
  and big FC layers last so no target pays both [A6] (Sec. 3, Fig. 2, Fig. 3, pp. 4-6).
- C10: Operator findings from the authors' correlation analyses: group convolutions and similar multi-path
  designs can be less efficient despite fewer MACs because of memory access; squeeze-and-excitation, GELU
  and LayerNorm are poorly supported on DSPs, LayerNorm also lags BatchNorm, and squeeze-and-excitation is
  slow on accelerators; depthwise and pointwise convolutions, ReLU, BatchNorm and simple attention are
  efficient and widely compatible. No table of these analyses is given [A1] (Sec. 6, pp. 8-9).
- C11: Searches restricted to one block type, Pixel 8 EdgeTPU (TFLite int8, batch and input size not
  stated): full UIB 83.3% at 2.68 ms (6.2 GMACs, 33.0M); ConvNeXt-like only 83.2% at 2.69 ms (6.9, 35.1M);
  inverted bottleneck only 82.3% at 2.61 ms (6.1, 32.4M) [A1, A3, A8, A9] (Table 1, App. B, p. 7, p. 19).
- C12: Three MQA blocks instead of three MHSA blocks on the Conv-L base (TFLite, EdgeTPU int8, S23 GPU
  fp16; batch and input size not stated, see A10): top-1 85.24 vs 85.27 (base 84.88); total ms, base /
  MHSA / MQA: Pixel 7 EdgeTPU 4.31 / 9.69 / 5.16, Pixel 8 EdgeTPU 2.35 / 2.76 / 2.60, S23 GPU 13.15 /
  16.46 / 15.10; the attention-block latency falls 84.2%, 39.0% and 41.1%, and its MACs and parameters
  28.6% and 25.5% [A1, A3, A8, A9, A10] (Table 2, Sec. 5, App. B, pp. 7-8, p. 19).
- C13: Reordering Einsum indices to remove transposes cuts MQA block latency by 68.4% on the Pixel 7
  EdgeTPU (total 7.00 to 5.16 ms) and 13.8% on the Pixel 8 EdgeTPU (2.64 to 2.60 ms), Conv-L base with
  three attention blocks (TFLite int8, batch and input size not stated, see A10); the paper motivates this
  by saying that MQA before it, though faster than MHSA, was still 12× slower than UIB for the same MACs
  (device not stated) [A1, A3, A9, A10] (Table 17, App. B, App. G, p. 19, pp. 30-31).
- C14: Stride-2 key/value downsampling in the 16×16 stage of Hybrid-M on the S23 (batch and input size not
  stated, see A10; TFLite, CPU int8, GPU fp16): CPU 15.8 to 12.8 ms, GPU 7.4 to 5.9 ms, MACs 1.285 to
  1.245G, top-1 80.77 to 80.71 [A1, A3, A8, A9, A10] (Table 3, App. B, p. 8, p. 19).
- C15: Two-stage search against one-stage: top-1 81.48 vs 81.26 (validation) and 78.24 vs 74.64 (the
  table's "Train" column), Pixel 6 EdgeTPU latency 3.67 vs 3.85 ms (TFLite int8, batch and input size not
  stated) [A1, A3, A8, A9] (Table 4, App. B, p. 9, p. 19).
- C16: Training the search on JFT distillation data instead of ImageNet-1K gives a model with 82.3 vs
  82.4% validation top-1, 6.2 vs 7.2 GMACs, 34.4 vs 43.5M parameters, Pixel 4 GPU 51.0 vs 59.2 ms and
  Pixel 6 CPU 67.3 vs 70.4 ms (TFLite, Pixel 4 GPU fp16, Pixel 6 CPU int8; batch and input size not
  stated) [A1, A3, A7, A8, A9] (Table 5, App. B, p. 10, p. 19).
- C17: COCO RetinaNet at 384 px, val AP and whole-detector Pixel 6 CPU latency (TFLite int8; batch not
  stated): EfficientFormer-L1 29.5, 84.3 ms; MobileNetV1@1.5 31.0, 66.4; MNv4-Conv-M 32.6, 51.3;
  Multi-AVG@1.5 32.7, 58.1; MobileNetV2@2.0 32.9, 66.4; V3-Large@2.0 33.2, 59.9; MNv4-Hybrid-M 34.0, 60.5.
  Backbones were width-scaled to similar MACs [A1, A3, A9] (Table 7, Sec. 7.2, App. B, pp. 12-13, p. 19).
- C18: Mixing augmentations and class-balanced JFT images improves distillation of Conv-L (400 epochs),
  validation top-1: ImageNet replicas with RandAugment 83.8, with extreme Mixup (prior state of the art)
  84.1, JFT only 81.8, first two mixed 84.4, Mixup set plus JFT 84.7, all three 84.9; 2000 epochs with all
  three 85.9, a student with 15× fewer parameters and 48× fewer MACs than the EfficientNet-L2 teacher and
  only 1.6% less accurate [A7, A8] (Table 8, Sec. 8, pp. 13-14).
- C19: Top-1 with ImageNet-only training / prior distillation / this recipe: Conv-S 73.8 / - / 75.5;
  Conv-M 79.9 / 81.5 / 82.7; Hybrid-M 80.7 / 82.7 / 83.7; Conv-L 82.9 / 84.4 / 85.9; Hybrid-L 83.4 / 85.7
  / 86.6 [A7, A8] (Table 9, p. 14).
- C20: With distillation and JFT pretraining, MNv4-Hybrid-L reaches 87.0% ImageNet top-1, 0.5 points below
  its EfficientNet-L2 teacher with 39× fewer MACs; the abstract gives its Pixel 8 EdgeTPU runtime as 3.8
  ms (TFLite int8, 384 px, batch not stated) [A1, A3, A7, A8] (Sec. 1, Sec. 8, Abstract, pp. 1-2, p. 13).
- C21: Distillation training of Conv-L is 2.5× faster than ImageNet-1K training and eases hyper-parameter
  tuning [A7] (App. H, p. 32).

## Implementation notes

- Search targets: Conv-S 285M MACs and 0.2 ms on Pixel 6 EdgeTPU at 224; Conv-M 0.6 ms at 256;
  Conv-L 2.3 ms (Pixel 6 EdgeTPU) and 2.0 ms (Pixel 7) at 384; first layers fixed as a stride-2 3×3 convolution, then stride-2 fused inverted bottlenecks (source: App. A, p. 19).
- Fine search chooses presence and 3×3 or 5×5 kernel of each depthwise at expansion 4 (source: Sec. 6.1, p. 9).
- Searched models favour ExtraDW at stage starts and early stages, FFN and ConvNeXt-like blocks at the end (source: App. D, p. 20).
- JFT subset: 130K images per class chosen by an ImageNet EfficientNet-B0 relevance threshold of 0.3, replicated 10× (source: Sec. 8, p. 13).
- Teacher: EfficientNet-L2, 480M parameters, 290 GMACs, 87.5% top-1; students use only horizontal flip and final-layer dropout (source: App. H, pp. 31-32).
- Code (source: footnote 1, p. 1): TensorFlow Model Garden `official/vision/modeling/backbones/mobilenet.py`, not read.

## Limitations / open questions

- The benchmark batch size, the baselines' input sizes and thermal conditions are not given (App. B, p. 19).
- Inconsistency: Fig. 1's caption says EfficientViTs are not benchmarked on CPUs, but Table 6 gives their S23 CPU latencies (p. 2, p. 11).
- Inconsistency: Table 2 and Table 17 give the Conv-L base 84.88% top-1, Table 6 gives Conv-L 82.9% (pp. 8, 11, 31).
- Inconsistency: Table 3 has Hybrid-M with downsampling at 12.8 ms on the S23 CPU, Table 6 at 10.8 ms (pp. 8, 11).
- Inconsistency: the text says Hybrid-M gains 1.6 AP over Conv-M, Table 7 gives 34.0 vs 32.6 (pp. 12-13).
- Inconsistency: the text credits the three-dataset mix with +0.6%, Table 8 gives +0.8 for it and +0.6 for the two-set mix with JFT (pp. 13-14).
- Inconsistency: Sec. 8 calls the 87.0% model "MNv4-Conv-Hybrid" and Sec. 1 "MNv4-Hybrid-L"; Table 9 has Hybrid-L at 86.6% without JFT pretraining (pp. 2, 13-14).
- App. A gives Conv-S a 285M MAC target; Table 6 lists it as 0.2G (pp. 11, 19).
- Open question: the ridge points of C8 are fitted to the same measurements they are then correlated with; how well do they predict a held-out device?

## Related

- extends [[howard2019mobilenetv3]]: the next MobileNet generation, reusing its head and retraining it as a baseline.
- extends [[sandler2018mobilenetv2]]: the universal inverted bottleneck adds optional depthwise convolutions to MobileNetV2's block.
- uses [[liu2022convnet]]: the ConvNeXt-like block is one UIB variant, and ConvNeXt-S a baseline.
- related [[vasu2023mobileone]]: MobileOne is a baseline; its iPhone 12 times ([[vasu2023mobileone#C6]]) are on another phone from C1-C4's iPhone 13.
- related [[li2022efficientformer]]: also finds Core ML-specific operator costs; its GeLU is cheap on the iPhone 12 ([[li2022efficientformer#C11]]), while C10 reports GELU poorly supported on DSPs.
- related [[ma2018shufflenet]]: group convolutions and fragmented paths run slower at fixed FLOPs ([[ma2018shufflenet#C4]]), as C10 says.
- related [[wu2019edge]]: DSP gains shrink for memory-bound depthwise and grouped layers ([[wu2019edge#C16]]), the effect C8 and C9 model.
- related [[tan2021efficientnetv2]]: depthwise convolutions often can't use accelerators fully ([[tan2021efficientnetv2#C2]]).
- related [[yang2018netadapt]]: latency-table-driven adaptation, cited as prior hardware-aware search.
- related [[tan2019mnasnet]]: earlier latency-aware search for phones.
- related [[wu2019fbnet]]: earlier hardware-aware search, cited as prior work (p. 3).
- related [[tan2019efficientnet]]: the paper searches per model size instead of using EfficientNet's fixed scaling rules ([[tan2019efficientnet#C4]]) (p. 9).
- related [[ignatov2019benchmark]]: phone accelerator benchmarks finding that mobile GPUs often run int8 poorly ([[ignatov2019benchmark#C9]]).
- related [[reddi2022mlperf]]: the paper says MNv4-Conv-L was used in v4.0 of MLPerf's mobile inference benchmark (footnote 6, p. 14).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

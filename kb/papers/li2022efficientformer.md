---
id: li2022efficientformer
title: "EfficientFormer: Vision Transformers at MobileNet Speed"
authors: [Yanyu Li, Geng Yuan, Yang Wen, Ju Hu, Georgios Evangelidis, Sergey Tulyakov, Yanzhi Wang, Jian Ren]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2206.01191
arxiv: 2206.01191
doi: 10.52202/068431-0940
pdf_sha256: cd53d5161da4c147eba0dfcfa832e2133e522a8ea762c9f050967326ff65262c
tags: [vision-transformer, on-device-inference, mobile-latency, core-ml, neural-engine, architecture-search]
area: distillation-compression
area2:
status: read
read: 2026-12-08
---

# EfficientFormer: Vision Transformers at MobileNet Speed

## TL;DR

Profiles ViT operators on an iPhone 12 with Core ML, then builds a transformer with pooling blocks
first, attention blocks last and one reshape, slimmed by a latency lookup table. The smallest model
reaches 79.2% ImageNet top-1 at 1.6 ms on the Neural Engine, as fast as MobileNetV2×1.4.

## Problem

ViT models are usually several times slower than light CNNs on mobile devices, and earlier speed-ups
optimise MACs or server-GPU throughput, which don't reflect on-device latency (Sec. 1, Sec. 3,
pp. 1-3). The paper asks whether a transformer can run at MobileNet speed on a phone.

## Method

### Setup

- Image classification on ImageNet-1K at 224×224; backbone transfer to COCO 2017 detection and
  instance segmentation (Mask R-CNN) and ADE20K semantic segmentation (Semantic FPN) (Sec. 5.1-5.2,
  pp. 7-9).
- Latency: iPhone 12 (A14 Bionic), iOS 15, deployed with CoreMLTools, averaged over 1,000 runs,
  either with all compute units (called NPU) or CPU only; also Nvidia A100 at batch 64 (ONNX,
  TensorRT, preprocessing excluded) (Sec. 5, p. 7).

### Architecture and sizes

- Stem of two 3×3 stride-2 convolutions, then four stages of MetaBlocks with a 3×3 stride-2
  embedding between stages (Sec. 4.1, Table 6, pp. 6, 19).
- MB4D (4-D tensors): 3×3 average-pooling token mixer, then an MLP of 1×1 convolutions with BN and
  GeLU; MB3D (3-D tensors): LN, linear projections, multi-head attention with a learned attention
  bias, linear MLP. One reshape sits between the two partitions (Fig. 3, Eq. 3-6, pp. 5-6).
- L1 / L3 / L7: stage widths 48,96,224,448 / 64,128,320,512 / 96,192,384,768; MB4D depths 3,2,6,3 /
  4,4,12,3 / 6,6,8,0; MB3D blocks at the end 1 / 3 / 8; 8 heads, query/key size 32, MLP ratio 4
  (Table 6, p. 19).
- Parameters / GMACs: L1 12.3M / 1.3, L3 31.3M / 3.9, L7 82.1M / 10.2 (Table 1, p. 8).

### Objective

- Classification training with the DeiT recipe and a RegNetY-16GF teacher (82.9% top-1) for
  distillation; loss weights not stated (Sec. 5.1, pp. 7-8).
- The search chooses, among slimming actions, by accuracy drop per millisecond saved (Sec. 4.2, p. 7).

### Training and compute

- ImageNet: from scratch, mainly 300 epochs, AdamW, 5 warm-up epochs, cosine schedule, initial
  learning rate 1e-3 × batch size / 1024, minimum 1e-5; PyTorch 1.11 and timm on A100 and V100
  clusters (Sec. 5, Sec. 5.1, p. 7).
- Detection: ImageNet-pretrained, AdamW, learning rate 2e-4, 12 epochs, input 1333×800. Segmentation:
  40K iterations, total batch 32 on 8 GPUs, 512×512 crops (Sec. 5.2, p. 9).
- Training time and the exact batch size for ImageNet are not stated.

### Design choices

- Convolution stem instead of a large-kernel, large-stride patch embedding (C6, C7).
- Dimension-consistent layout: 4-D first, 3-D attention last, to avoid repeated reshapes (C8, C12).
- CONV-BN in the 4-D part, LN only in the 3-D part (C9, C10).
- GeLU rather than ReLU or HardSwish (C11).
- Attention only in the last two stages, because its cost grows quadratically with token count; no
  ablation of this placement (Sec. 4.2, p. 6).
- Supernet with Gumbel-softmax choice among MB4D, MB3D and identity, then slimming by a per-block
  on-device latency table over widths in multiples of 16; actions are dropping a block, removing the
  first MB3D, or narrowing a stage (Sec. 4.2, App. A, pp. 6-7, 16) (C13, C14).

## Assumptions

- A1: Phone latencies are for one device and toolchain: iPhone 12 (A14), iOS 15, CoreMLTools,
  mean of 1,000 runs, one image per inference; "NPU" figures allow all available compute units, CPU
  figures are CPU only (Sec. 5, Table 1, pp. 7-8).
- A2: Which operators are fast depends on this compiler and hardware; a platform that supports
  HardSwish better than GeLU, for instance, could reverse the choice (Sec. 3, Sec. 5.3, p. 5, p. 10).
- A3: The numeric precision of the Core ML models is whatever the conversion produced; the paper
  states none (reader's inference, Sec. 5, p. 7).
- A4: Accuracy is ImageNet-1K top-1 at 224×224 after the DeiT-style recipe with distillation from a
  RegNetY-16GF teacher (Sec. 5.1, pp. 7-8).
- A5: Server-GPU latencies are for an Nvidia A100 with TensorRT at batch 64, preprocessing excluded,
  and are per batch (Sec. 5, Table 1, pp. 7-8).
- A6: Baseline top-1, epochs and training recipes differ between rows and are comparable only as far
  as those recipes are (reader's inference, Table 1, p. 8).

## Claims

- C1: EfficientFormer on ImageNet-1K (224×224; iPhone 12 Neural Engine, Core ML, precision not
  stated, batch 1): L1 79.2% top-1 (80.2% at 1000 epochs) at 1.6 ms, L3 82.4% at 3.0 ms, L7 83.3% at
  7.0 ms [A1, A3, A4] (Table 1, p. 8).
- C2: Same three models, L1 / L3 / L7: iPhone 12 CPU (Core ML, precision not stated, batch 1,
  224×224) 11.5 / 28.2 / 67.7 ms; A100 (TensorRT, precision not stated, batch 64, per batch, 224×224)
  6.2 / 13.9 / 30.7 ms [A1, A3, A5] (Table 1, p. 8).
- C3: CNN baselines, top-1 and ms on iPhone 12 NPU / CPU (Core ML, precision not stated, batch 1,
  224×224) / A100 (TensorRT, precision not stated, batch 64): MobileNetV2×1.0 71.8%, 1.3 / 8.0 / 5.0; MobileNetV2×1.4
  74.7%, 1.6 / 10.7 / 7.3; ResNet50 78.5%, 3.0 / 29.4 / 9.0; EfficientNet-B0 77.1%, 2.7 / 14.5 / 10.0;
  B3 81.6%, 6.6 / 52.6 / 35.0; B5 83.6%, 23.0 / 258.8 / 141.0 [A1, A3, A5, A6] (Table 1, p. 8).
- C4: Transformer, pooling and MLP baselines, top-1 and iPhone 12 NPU / CPU ms (Core ML, precision
  not stated, batch 1, 224×224): DeiT-T 74.5/76.6% (300 / 1000 epochs), 9.2 / 16.7; DeiT-S 81.2/82.6% (300 / 1000
  epochs), 11.8 / 41.0;
  PVT-Small 79.8%, 24.4 / 89.5; PoolFormer-s12 / s24 / s36 77.2 / 80.3 / 81.4%, 6.1 / 59.0,
  6.2 / 126.7, 6.7 / 192.6; ResMLP-S24 79.4%, 7.6 / 40.2. No phone latency is given for T2T-ViT-14,
  Swin-Tiny or CSwin-T (marked as unrevealed or unsupported) [A1, A3, A6] (Table 1, p. 8).
- C5: Hybrid baselines, top-1 and iPhone 12 NPU / CPU ms (Core ML, precision not stated, batch 1,
  224×224): ConvMixer-768 80.2%, 11.6 / 29.3; LeViT-256 81.6%, 11.9 (with GeLU in place of
  HardSwish) / 13.5; MobileViT-XS 74.8%, 7.2 / 26.5; MobileFormer-508M 79.3%, 13.2 / 22.2; the
  latency benchmark's error is under ±0.1 ms [A1, A2, A3, A6] (Table 1, p. 8).
- C6: Large-kernel, large-stride patch embedding is a speed bottleneck on the iPhone 12 (Core ML,
  precision not stated, batch 1, 224×224): the profiles of DeiT-S and PoolFormer-S24, which have it,
  are compared with LeViT-256 and EfficientFormer, which don't; large kernels are not well
  supported by most compilers and lack Winograd-style acceleration [A1, A2, A3]
  (Sec. 3, Fig. 2, pp. 3-4).
- C7: In the L3 ablation (iPhone 12, Core ML, precision not stated, batch 1, 224×224), pool-only BN
  and GeLU with a convolution stem (V1) reaches 80.3% at 2.5 ms, while the same with a
  non-overlapping patch embedding (V5) reaches 79.6% at 5.8 ms [A1, A3, A4] (Table 3, App. B,
  p. 16, p. 18).
- C8: Frequent reshapes, not attention as such, limit transformer speed on the phone: reshaping is
  the bottleneck of LeViT-256, and DeiT-S, which keeps 3-D features, runs about as fast as
  LeViT-256 despite much more computation (iPhone 12, Core ML, precision not stated, batch 1,
  224×224) [A1, A2, A3] (Sec. 3, Fig. 2, p. 4).
- C9: CONV 1×1 with BN is faster than LN or GN with linear layers because BN folds into the
  convolution; LN accounts for about 10-20% of network latency in the DeiT-S and PoolFormer-S24
  profiles (iPhone 12, Core ML, precision not stated, batch 1, 224×224) and in prior work
  [A1, A2, A3] (Sec. 3, p. 5).
- C10: L3 pool-only variants (iPhone 12, Core ML, precision not stated, batch 1, 224×224), top-1 and
  latency: BN 80.3%, 2.5 ms; GN 80.6%, 3.0 ms; channel-wise LN 80.3%, 3.7 ms
  [A1, A3, A4] (Table 3, App. B, pp. 17-18).
- C11: L3 pool-only variants by activation (iPhone 12, Core ML, precision not stated, batch 1,
  224×224): GeLU 80.3%, 2.5 ms; ReLU 79.3%, 2.5 ms; HardSwish 80.3%, 32.4 ms. LeViT-256 takes
  44.5 ms with HardSwish and 11.9 ms with GeLU. The paper concludes that activation latency depends
  on hardware and compiler [A1, A2, A3, A4] (Sec. 3, Table 3, p. 5, p. 18).
- C12: Dimension-consistent placement of attention is also faster on an A100 (TensorRT, batch 64,
  1,000-run mean, precision and input size not stated): L7 30.67 ms against 34.73 ms with attention
  in 4-D form with reshapes, and a hand-made 16-attention-block net 7.07 against 11.93 ms [A5]
  (Table 4, App. B, pp. 17-18).
- C13: Adding 3-D attention with the latency-driven search lifts L3 from 80.3% to 82.4% top-1 while
  latency goes from 2.5 to 3.0 ms (iPhone 12, Core ML, precision not stated, batch 1, 224×224); the
  ablation changes both together [A1, A3, A4] (Table 3, App. B, pp. 16-18).
- C14: Five random networks from the search space with L1's 1.3 GMACs run at 1.5-1.7 ms and reach
  73.3-78.3% top-1, against L1's 1.6 ms and 79.2% (iPhone 12 NPU, Core ML, precision not stated,
  batch 1, 224×224); the paper says L1 has better latency or higher top-1 than each of them
  [A1, A3, A4] (Table 5, App. B, pp. 17-18).
- C15: Very small linearly scaled variants (LS-1 to LS-3) still take about 1 ms on the iPhone 12
  Neural Engine (Core ML, precision not stated, batch 1, resolution not stated): utilisation is low
  and data processing and transfer become the bottleneck, so shrinking models below this is of
  little value [A1, A3] (App. C, Fig. 4, pp. 18-19).
- C16: On the iPhone 12 Neural Engine (Core ML, precision not stated, batch 1), throughput as FLOPs
  over latency (input resolution not stated): EfficientFormer-LS-14 (3.9G MACs) is 3.3× DeiT-S and 2.2× PoolFormer and comparable
  to ResNet50; LS-4 is 2.2× EfficientNet-B0 [A1, A3] (App. C, Fig. 4, pp. 18-19).
- C17: Against CNNs on the iPhone 12 Neural Engine (Core ML, precision not stated, batch 1,
  224×224): L1 matches MobileNetV2×1.4's speed with 4.5 points more top-1, L3 runs near
  EfficientNet-B0's speed with 5.3 points more, and L7 is more than 3× faster than EfficientNet-B5.
  On the A100 (TensorRT, precision not stated, batch 64) L1 is 38% faster than B0 and L7 4.6× faster than B5
  [A1, A3, A4, A5, A6] (Sec. 5.1, Table 1, p. 8).
- C18: L3 is 1 point above PoolFormer-s36 in top-1 and 2.2× faster on the iPhone 12 Neural Engine,
  6.8× on its CPU (Core ML, precision not stated, batch 1, 224×224) and 3× on an A100 (TensorRT,
  precision not stated, batch 64); L1 is 4.4 points above MobileViT-XS and 4.5× / 2.3× / 1.9× faster on NPU / CPU / A100
  [A1, A3, A5, A6] (Sec. 5.1, pp. 8-9).
- C19: As Mask R-CNN backbones on COCO 2017 (1333×800, 12 epochs), box AP / mask AP: L1 37.9 / 35.4,
  L3 41.4 / 38.1, L7 42.6 / 39.0, above ResNet18 / 50 / 101 (34.0 / 31.2, 38.0 / 34.4, 40.4 / 36.4)
  and PoolFormer-S12 / S24 / S36 (37.3 / 34.6, 40.1 / 37.0, 41.0 / 37.7). No latency is reported for
  these [A6] (Table 2, Sec. 5.2, p. 9).
- C20: As Semantic FPN backbones on ADE20K (512×512 crops), mIoU: L1 38.9, L3 43.5, L7 45.1, against
  ResNet18 / 50 / 101 32.9 / 36.7 / 38.8 and PoolFormer-S12 / S24 / S36 37.2 / 40.3 / 42.0
  [A6] (Table 2, Sec. 5.2, p. 9).
- C21: Against ViTs on the iPhone 12 Neural Engine (Core ML, precision not stated, batch 1,
  224×224): L3 is more accurate than DeiT-Small (82.4 vs 81.2% top-1) while 4× faster, and DeiT-Tiny
  has accuracy similar to EfficientNet-B0 but runs 3.4× slower
  [A1, A3, A4, A6] (Sec. 5.1, Table 1, p. 8).
- C22: Fig. 1's caption (iPhone 12, Core ML, precision not stated, batch 1, 224×224): L1 runs 40%
  faster than EfficientNet-B0 with 2.1% higher top-1, and L7 runs 0.2 ms faster than MobileViT-XS
  with 8.5% higher top-1 [A1, A3, A4, A6] (Fig. 1, Table 1, p. 2, p. 8).

## Implementation notes

- Attention is softmax(Q·Kᵀ/√C_j + b)·V: the scale uses the stage width C_j, not the key size (source: Eq. 6, p. 6).
- The 4-D blocks have no norm before the pooling mixer, since a BN precedes it (source: Sec. 4.1, p. 6).
- Lookup table: on-device latency of MB4D and MB3D at widths in multiples of 16 (source: Sec. 4.2, App. A, pp. 7, 16).
- Importance of a block: α4D/αI in stages 1-2, (α3D + α4D)/αI in stages 3-4; a stage's score is the sum over its blocks (source: Sec. 4.2, p. 7).
- Code and models (source: footnote 1, p. 1): https://github.com/snap-research/EfficientFormer, not read.
- To compare Core ML latencies across papers, assume fp16 on the Neural Engine only after checking the released conversion script (source: assumption).

## Limitations / open questions

- The authors say speed may differ on other platforms, where operators may need changing, and that a brute-force search might find better models than the slimming (Sec. 5.3, p. 10).
- All phone numbers come from one phone (iPhone 12) and no precision, compute-unit setting beyond "all" or CPU, or thermal state is reported (Sec. 5, p. 7).
- The paper doesn't report which unit each operator ran on in the "NPU" setting (Sec. 5, p. 7).
- Inconsistency: App. B says the convolution stem cuts latency by 48% compared with V5, naming V1, but Table 3 has V1 at 2.5 ms against V5 at 5.8 ms (57% less); 48% matches the full model's 3.0 ms (pp. 16, 18).
- Inconsistency: Fig. 1 plots DeiT-Small near 79.8% and Fig. 2 labels it 81.2% with a bar near 11 ms, while Table 1 gives 81.2/82.6% and 11.8 ms (pp. 2, 4, 8).
- App. B says GeLU executes faster than ReLU, but Table 3 shows both at 2.5 ms (pp. 17-18).
- Open question: how much of C13's 2.1 points comes from attention and how much from the searched depths and widths?

## Related

- related [[vasu2023mobileone]]: also iPhone 12 and Core ML; its MobileNetV2-1.0 (0.98 ms) and EfficientNet-B0 (1.72 ms) are well below this paper's 1.3 and 2.7 ms ([[vasu2023mobileone#C19]]), and it too finds GeLU close to ReLU on the phone ([[vasu2023mobileone#C3]]).
- related [[wu2019fbnet]]: operator latencies differ between phones ([[wu2019fbnet#C13]]), the caveat behind C11 and A2.
- related [[yang2018netadapt]]: also slims a network against a per-layer latency lookup table ([[yang2018netadapt#C2]]).
- related [[howard2019mobilenetv3]]: introduces hard-swish, which runs far slower than GeLU under this paper's Core ML toolchain (C11).
- related [[lee2019gpus]]: earlier phone latencies across runtimes, with large differences between Core ML and TFLite GPU ([[lee2019gpus#C6]]).
- related [[sandler2018mobilenetv2]]: MobileNetV2 is the speed target of C1 and C17.
- related [[tan2019efficientnet]]: EfficientNet-B0 to B5 are the main accurate CNN baselines (C3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

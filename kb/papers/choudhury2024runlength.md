---
id: choudhury2024runlength
title: "Don't Look Twice: Faster Video Transformers with Run-Length Tokenization"
authors: [Rohan Choudhury, Guanglei Zhu, Sihan Liu, Koichiro Niinuma, Kris M. Kitani, László A. Jeni]
year: 2024
venue: NeurIPS 2024
url: https://arxiv.org/abs/2411.05222
arxiv: 2411.05222
doi:
pdf_sha256: 90afc7e2caa4e6863f01f39753f6a281b677a9ad0660bd6324b171c5aef44f2f
tags: [video-transformers, token-reduction, video-tokenization, efficient-inference, efficient-training, action-recognition]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-08
---

# Don't Look Twice: Faster Video Transformers with Run-Length Tokenization

## TL;DR

Run-Length Tokenization (RLT) drops video patches that barely differ from the previous frame's patch,
before the model runs, and encodes each kept token's run length. Reports about 1.4× faster
fine-tuning at near-baseline accuracy, and 1.45–1.67× inference throughput with no training.

## Problem

Video transformers split a video into uniform spatiotemporal patches, so the token count depends
only on length and resolution, however static the content (Sec. 1, p. 1, p. 2). Existing token
removal either adds training overhead or needs padding (learned pruning), loses accuracy (random
masking), or removes a fixed number of tokens whatever the content, as Token Merging does
(Sec. 1, Sec. 2, pp. 1–3).

## Method

### Setup

- Input: a video V (C×T×H×W) split into non-overlapping tubelets; output for the experiments: an
  action class (Sec. 3, p. 3, Sec. 4, p. 5).
- Datasets: Kinetics-400 (about 240k train, 40k test, 400 classes) and Something-Something-v2
  (about 170k train, 30k test, 174 classes); EPIC-Kitchens-100, COIN and Breakfast only for token
  counts (App. A, p. 15, Table 4, p. 8).

### Architecture and sizes

- Standard ViT-B/L/H (timm) from VideoMAE and VideoMAEv2 checkpoints; class prediction is the mean
  over each video's output tokens, no class token (App. A, p. 14).
- Static test: for patches at the same (x, y) in consecutive temporal positions, compare the last
  frame crop of the later tubelet with the first crop of the earlier one; the pair is static when
  the L1 norm of the difference is below τ, on ImageNet-normalised pixels (Eq. 1, p. 4).
- Static patches are removed (the first frame is always kept); the result never has more tokens
  than standard tokenization (Eq. 2, Sec. 3.1, p. 4).
- Length encoding: a learned parameter of size (T, d_embed), indexed by the run length ℓ of each
  kept token and added to the factorised positional encoding (Eq. 3, Eq. 4, p. 5).
- Variable lengths: the batch's videos are concatenated into one sequence with a block-diagonal
  attention mask ("example packing"); the number of videos per GPU is fixed (Sec. 3.3, p. 5).

### Objective

- Cross-entropy on the action class (Sec. 3.3, p. 5). The length embedding receives gradients in
  fine-tuning; the pruning step has none (Sec. 3.2, p. 5).

### Training and compute

- Fine-tuning only (no pretraining runs, for compute reasons): the VideoMAE recipe, up to 100
  epochs, batch 256, learning rate warmed up to 1e-3 over 5 epochs then cosine to 1e-6,
  RandAugment, random erasing (a constant value), CutMix, no MixUp (Sec. 4.1, p. 6, App. A, p. 15).
- Hardware: one node of 8× Nvidia H100 with 128 CPU cores and 16 workers per GPU; mixed precision,
  memory-efficient and Flash Attention where possible, AVION data loader (Sec. 4.1, p. 6, App. A,
  p. 15). Inference throughput is on a single GPU (App. A, p. 15), one clip at a time (Sec. 4.2,
  p. 6).

### Design choices

- Compare pixels, not tokens or features: no patch embedding or layer runs before pruning, no
  gradient through it, and lengths are known in advance for packing (Sec. 3.1, p. 4; C1).
- Threshold τ = 0.1: sweep over 0, 0.05, 0.1, 0.15, 0.2 (Fig. 3, p. 7; C11).
- Length encoding kept by default: ablation (Table 3, p. 7; C12).
- No change to the model, so Flash Attention and memory-efficient kernels still apply (Sec. 3.1,
  p. 4; C17).

## Assumptions

- A1: Many patches at the same spatial position are nearly identical in consecutive time steps
  (static background, little camera motion) (Sec. 3, p. 3, Sec. 5, p. 10).
- A2: The task needs one output per video, not one per input token (no dense prediction or
  generation) (Sec. 5, p. 10).
- A3: Models are ViTs initialised from VideoMAE or VideoMAEv2 pretrained checkpoints (Sec. 4.1,
  p. 5, App. A, p. 14).
- A4: The task is action recognition on short clips (K400, SSv2) (reader's inference, Sec. 4, p. 5).
- A5: Attention runs on hardware-optimised kernels (Flash Attention, memory-efficient attention) on
  H100 GPUs (Sec. 4.1, p. 6, App. A, p. 15).
- A6: The threshold is τ = 0.1 on ImageNet-normalised pixels (Sec. 3.1, p. 4).
- A7: Inference throughput is measured on a single GPU with batch size 1 (Sec. 4.2, p. 6, Table 2,
  p. 7).
- A8: The training augmentation has no MixUp, which the authors say can severely reduce RLT's effect
  (App. A, p. 15).
- A9: Data loading and decoding don't bottleneck training (App. A, p. 15).

## Claims

- C1: Pruning on input patches needs only parallel GPU operations, with essentially no overhead, and
  never yields more tokens than standard tokenization, so the worst case matches the standard ViT
  [] (Sec. 3.1, p. 4).
- C2: Fine-tuned on K400, 8 H100s: ViT-B baseline 80.1 in 14.4 h; ToMe (r = 64) 80.0 in 13.4 h
  (1.1×); random masking (0.7) 79.2 in 10.2 h (1.4×); RLT 80.1 in 10.2 h (1.4×) [A1, A3, A4, A5,
  A6, A8, A9] (Table 1, p. 6).
- C3: Fine-tuned on K400, ViT-L: baseline 84.8 in 21.6 h; ToMe 84.4 in 18.3 h (1.2×); random 83.1 in
  15.4 h (1.4×); RLT 84.7 in 15.4 h (1.4×) [A1, A3, A4, A5, A6, A8, A9] (Table 1, p. 6).
- C4: Fine-tuned on SSv2, RLT gets 70.2 vs 70.3 (ViT-B, 7.2 h vs 10.1 h) and 74.4 vs 74.3 (ViT-L,
  10.8 h vs 15.2 h); random masking at the same times gets 69.3 and 74.3, ToMe 69.7 and 74.3 (9.4 h,
  12.9 h) [A1, A3, A4, A5, A6, A8, A9] (Table 1, p. 6).
- C5: Inference only, K400, ViT-B: baseline 80.5 at 180 GFLOPs and 31.4 clips/s; RLT 80.6 at 120
  GFLOPs and 52.6 clips/s (1.67×); ToMe (r = 64) 80.4 at 131 GFLOPs and 34.4 clips/s (1.09×);
  random 80.1 at 53.0 clips/s [A1, A3, A4, A5, A6, A7] (Table 2, p. 7).
- C6: Inference only, ViT-L, K400 / SSv2: baseline 84.8 / 74.3 at 598 GFLOPs, 11.5 clips/s; RLT
  84.6 / 74.1 at 405 GFLOPs, 18.71 clips/s (1.62×); ToMe (r = 64) 84.3 / 73.6 at 285 GFLOPs, 19.3
  clips/s (1.68×), so ToMe is slightly faster and less accurate here [A1, A3, A4, A5, A6, A7]
  (Table 2, p. 7).
- C7: Inference only, K400, ViT-H: baseline 86.8 at 1192 GFLOPs, 6.65 clips/s; RLT 86.3 at 816
  GFLOPs, 9.66 clips/s (1.45×); ToMe (r = 32) 86.1 at 766 GFLOPs, 8.51 clips/s (1.27×); random 85.1
  [A1, A3, A4, A5, A6, A7] (Table 2, p. 7).
- C8: Inference only, SSv2, ViT-B: RLT 69.8 vs baseline 70.8 (a 1.0-point drop), ToMe 69.1, random
  69.3 [A1, A3, A4, A6] (Table 2, p. 7).
- C9: The abstract states that RLT without any training raises throughput by 35% with a 0.1% drop in
  accuracy [A1, A3, A4, A5, A6, A7] (Abstract, p. 1).
- C10: The abstract states that RLT cuts fine-tuning wall-clock time by 30% while matching baseline
  accuracy; the conclusion says training and inference time fall by up to 40% [A1, A3, A4, A5, A6,
  A8, A9] (Abstract, p. 1, Sec. 5, p. 10).
- C11: Across τ in {0, 0.05, 0.1, 0.15, 0.2}, τ = 0.1 gives the best trade-off: baseline accuracy
  with a 37% training speed-up; lower τ gives less speed-up, higher τ costs accuracy, which falls off
  after 0.1 [A1, A3, A4, A5, A6, A8, A9] (Sec. 4.3, Fig. 3, pp. 7–8).
- C12: The length encoding changes nothing when RLT is used alone (K400 80.1 ViT-B, 84.6 ViT-L with
  or without); with random masking added it raises ViT-B from 79.3 to 79.8 but lowers ViT-L from 84.2
  to 83.3 [A1, A3, A4, A6] (Table 3, p. 7).
- C13: Adding random masking to RLT shortens K400 fine-tuning further, to 8.1 h (ViT-B, 79.8) and
  11.3 h (ViT-L, 83.3), from 10.2 h and 15.4 h with RLT alone [A1, A3, A4, A5, A6, A8, A9] (Table 3,
  p. 7).
- C14: Total tokens removed by RLT: K400 29% / 36% / 45% at 7.5 / 15 / 30 FPS; SSv2 31% / 38% / 48%;
  EPIC-Kitchens-100 (3.5 FPS) 36%; the long-video sets COIN (30 FPS) 71% and Breakfast (15 FPS) 79%
  [A1, A6] (Table 4, p. 8).
- C15: Fine-tuning ViT-L on K400 at 7.5 / 15 / 30 FPS: baseline 84.8 / 85.8 / 86.3 in 21.6 / 45.2 /
  110 h; RLT 84.6 / 85.8 / 86.2 in 15.4 / 27.4 / 52.3 h (printed speed-ups 1.41× / 1.72× / 2.1×)
  [A1, A3, A4, A5, A6, A8, A9] (Table 5, p. 8).
- C16: The same on SSv2: baseline 74.3 / 75.4 / 76.1 in 15.1 / 41.4 / 99.8 h; RLT 74.4 / 75.3 / 76.1
  in 10.8 / 24.1 / 47.5 h (printed 1.39× / 1.7× / 2.0×) [A1, A3, A4, A5, A6, A8, A9]
  (Table 5, p. 8).
- C17: Token Merging can't use Flash Attention and similar optimisations because it relies on a
  weighted attention operation, which makes it slower than RLT [A5] (Sec. 4.2, pp. 6–7).
- C18: With constant camera or subject motion RLT removes few tokens, leaving token counts and speed
  close to standard tokenization [A6] (Sec. 4.5, Sec. 5, pp. 9–10).

## Implementation notes

- Sec. 3.1 says the mask retains the patches whose difference is "less than τ", while Eq. 1 calls
  those static and Fig. 2 keeps the ones above τ; remove patches below τ (source: Eq. 1, p. 4,
  Fig. 2, p. 3).
- Run length of a kept token: the distance along time to the next kept token at the same (x, y)
  (source: Eq. 3, p. 5). What a run that reaches the end of the clip gets is not given; counting to
  the clip's end is the natural reading (source: assumption).
- The reduction of the per-pixel L1 difference (sum or mean over a patch) is not stated; a mean is
  the reading under which τ = 0.1 on normalised pixels is on a sensible scale (source: assumption).
- Inference-only use has no trained length embedding. What φ_L is then (omitted or zero) is not
  stated; leaving it out is the natural choice (source: assumption, from Sec. 3.2, p. 5 and Sec. 4.2,
  p. 6).
- Patches are 16×16 pixels (source: Sec. 4.3, p. 8). Tubelet length, frames per clip and input
  resolution are not stated; presumably the VideoMAE checkpoints' (source: assumption).
- ToMe baseline: the r values recommended by Token Merging, except r = 32 on ViT-H (source: App. A,
  p. 14). Random masking drops RLT's mean fraction for the dataset, 28% on K400 at 7.5 FPS (source:
  App. A, p. 14).
- Inference: GFLOPs are for a single clip, accuracy uses 4 temporal × 3 spatial crops (source:
  Sec. 4.2, p. 6).
- Project page with code: https://rccchoudhury.github.io/projects/rlt/ (source: Abstract, p. 1); the
  code was not read.

## Limitations / open questions

- The authors' limits: a pixel heuristic that may keep tokens the transformer doesn't use; no use for
  dense tasks that need as many output tokens as inputs (tracking, generation); little or no
  speed-up under constant camera motion (Sec. 5, p. 10).
- Headline numbers disagree with each other: training time saved is 30% in the abstract, "40% faster"
  in Sec. 1 (p. 2), up to 40% in Sec. 4.1 and Sec. 5, 37% in Sec. 4.3. The abstract's "35% throughput
  with 0.1% drop" (C9) matches no row of Table 2, where RLT's speed-ups are 1.45–1.67× and accuracy
  changes run from +0.1 to −1.0 points.
- Table 2's STA rows look wrong: ViT-L and ViT-H show 80.4 on K400, 34.4 clips/s and 1.09×, the
  ViT-B values, which don't fit baselines of 11.5 and 6.65 clips/s. Throughput and GFLOPs are also
  identical for K400 and SSv2 although their token reductions differ (Table 4) (p. 7, p. 8).
- Sec. 4.2 calls RLT significantly faster than Token Merging, but on ViT-L ToMe is faster (C6).
- Table 3's caption and Sec. 4.3 say length encoding helps with random masking and never hurts; its
  ViT-L row shows the opposite (C12).
- Table 5 prints 1.72× for K400 at 15 FPS; 45.2 h / 27.4 h is about 1.65× (p. 8). ViT-L RLT on K400
  is 84.7 in Table 1 and 84.6 in Tables 3 and 5, and the ViT-L baseline's SSv2 fine-tuning time is
  15.2 h in Table 1 (p. 6) and 15.1 h in Table 5 (p. 8).
- One run per cell, no seeds or error bars (reader's observation).
- Open question: Table 5's higher-FPS runs start from checkpoints pretrained at 7.5 FPS (Sec. 4.4,
  p. 8); how much does that limit the accuracy comparison?
- Open question: for rendered game frames, where static regions are often pixel-identical, would τ
  near 0 already remove most of them? The paper tests only natural video.

## Related

- uses [[bolya2023merging]]: its main baseline, with the recommended r values; at batch size 1 on one
  H100, ToMe's measured speed-up is 1.09-1.68× for ViT-B/L, a different setting from that paper's
  V100 throughput.
- related [[ryoo2021tokenlearner]]: cited among observations that video tokens are redundant; reduces
  them with a learned module instead.
- related [[yan2025elastictok]]: also gives a video a content-dependent token count, but with a
  learned tokenizer and decoder rather than by deleting static patches.
- related [[wu2018compressed]]: both use temporal redundancy, there from codec motion vectors and
  residuals.
- related [[ryoo2023turing]]: reduces tokens over time with a learned summarised memory instead.
- related [[he2021masked]]: also speeds a ViT by running it on a subset of patches, there by random
  masking in pretraining.
- related [[dehghani2022misnomer]]: Table 2 is a case of GFLOPs not predicting throughput (ViT-B ToMe
  at 131 GFLOPs runs 34.4 clips/s, RLT at 120 runs 52.6).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: bolya2023merging
title: "Token Merging: Your ViT But Faster"
authors: [Daniel Bolya, Cheng-Yang Fu, Xiaoliang Dai, Peizhao Zhang, Christoph Feichtenhofer, Judy Hoffman]
year: 2023
venue: ICLR 2023
url: https://arxiv.org/abs/2210.09461
arxiv: 2210.09461
doi:
pdf_sha256: 83d966e708b0963864004d43c62cebbc1c993e16850284a5d137469349dba522
tags: [vision-transformers, video-transformers, token-merging, token-reduction, efficient-inference, efficient-training]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-08
---

# Token Merging: Your ViT But Faster

<!-- Read: arXiv v3 (2023-03-01), the ICLR 2023 version. Its comment says it adds Stable Diffusion
experiments, but the 20-page PDF read holds none. -->

## TL;DR

ToMe merges the r most similar token pairs in every ViT block, using attention keys and a fast
bipartite matching, with or without retraining. About 2× throughput at 0.2–0.3 points on the largest
image models and on ViT-L video; small models lose 4–5 points without training.

## Problem

Plain ViTs are slow at large scale. Token pruning loses information, usually needs retraining (some
with extra parameters), rarely speeds up training, and often keeps a content-dependent number of
tokens that can't be batched (Sec. 1, Sec. 2, pp. 1–2).

## Method

### Setup

- Input: an already trained (or training) ViT; output: the same model with fewer tokens from block
  to block (Sec. 3, p. 2).
- Evaluated on ImageNet-1K (AugReg, SWAG, MAE, DeiT models), Kinetics-400 (spatiotemporal MAE
  ViT-L) and AudioSet-2M (audio MAE ViT-B) (Sec. 4, p. 4, Sec. 5, p. 8, Sec. 6, p. 9).

### Architecture and sizes

- In each block, between attention and MLP, reduce the token count by r (an absolute number); over L
  blocks rL tokens go, whatever the content (Sec. 3, p. 2).
- Similarity: cosine similarity of the attention keys K, averaged over heads (Sec. 3, p. 3, Sec. 4.1,
  p. 4).
- Bipartite soft matching: split tokens alternately into sets A and B, link each A token to its most
  similar B token, keep the r most similar links, merge them, concatenate (Sec. 3, p. 3, App. D,
  p. 18). No new parameters.
- Merged features are averaged weighted by token size s (patches represented); proportional
  attention A = softmax(Q Kᵀ/√d + log s) (Eq. 1, p. 3).
- Schedules: constant (r per layer) and "decreasing" (2r in the first layer falling linearly to 0)
  (Eq. 2, Eq. 3, p. 5).
- Video: the same code; the ViT-L takes 16 frames at 224², with 2×16×16 patches (Table 5, p. 9,
  App. E, p. 18).

### Objective

- none for off-the-shelf use. When training, merging is back-propagated like average pooling, with
  no Gumbel-softmax or other gradient tricks (Sec. 3, p. 4).

### Training and compute

- MAE models: fine-tuned from the official pretrained weights with the original recipe, with
  proportional attention. DeiT-S/Ti: from scratch, 300 epochs, default recipe (App. A.1, p. 14).
- Video fine-tuning on 8 GPUs: 136 h with r = 65 against an estimated 263 h without (Table 6, p. 9).
- Throughput: inference on a V100, optimal batch size, fp32 unless noted (Sec. 4, p. 4); the merging
  schedule search used fp16 (Sec. 4.1, p. 5).

### Design choices

- Merge after attention and compare keys, not raw features: Table 1a (C13).
- Cosine similarity, head averaging, size-weighted mean, alternating partition: Table 1b–e (C14).
- Proportional attention for supervised models, not for off-the-shelf MAE: Table 1f (C15).
- Matching rather than pruning or k-means: Table 2 (C16).
- Constant schedule by default: 15k random schedules, Fig. 2 and App. C (C17).
- Training recipe unchanged: sweeps in Table 14 (C18).

## Assumptions

- A1: The model is a plain ViT whose blocks accept any number of tokens, with query–key–value
  self-attention that gives keys (Sec. 3, pp. 2–3).
- A2: The input is redundant: many tokens are similar enough to merge (Sec. 7, p. 9).
- A3: The task is classification of the whole input (images, clips, audio) (Sec. 7, p. 9).
- A4: Speed is inference throughput on a V100 GPU at optimal batch size, fp32 (Sec. 4, p. 4,
  App. A, p. 13).
- A5: Off-the-shelf means the released checkpoint with only code changes; proportional attention is
  on except for MAE (and audio) models (Sec. 4.1, p. 4, App. A.3, p. 15).
- A6: Video results use the spatiotemporal-MAE ViT-L on Kinetics-400, 16 frames, 1 spatial × 10
  temporal clips (Sec. 5, p. 8, App. A.2, p. 14).
- A7: With training, merging is applied during MAE fine-tuning (or DeiT training from scratch)
  with the unmodified recipe (App. A.1, p. 14, App. B, p. 15).
- A8: The merging-schedule search measures fp16, not fp32, throughput on a V100 (Sec. 4.1, p. 5,
  App. A, p. 13).

## Claims

- C1: A constant r removes the same rL tokens per input, so batches stay uniform and training speeds up
  without padding; bipartite soft matching is nearly as fast as random pruning [A1] (Sec. 2, p. 2,
  Sec. 3, p. 3, Table 2, p. 5).
- C2: Without training, SWAG ViT-L/16 at 512 px goes from 88.06 to 87.80 (r = 40, 2.05× throughput,
  12.8 to 26.3 im/s) and ViT-H/14 at 518 px from 88.55 to 88.25 (2.06×, 4.7 to 9.8 im/s); SWAG
  ViT-B/16 at 384 px loses 0.71 at 1.96× (r = 45) [A1, A2, A3, A4, A5] (Table 9, p. 14).
- C3: Without training, AugReg models near 2× lose about 4–5 points when small (B/16 r = 16: 84.57 to
  80.38, 1.95×; S/16: 81.41 to 77.01, 1.93×; Ti/16 at 1.80×: 75.50 to 70.79), L/16 loses 2.27 (r = 8,
  1.96×) and L/16 at 384 px 0.78 (r = 23, 2.00×); the authors attribute the smaller loss in large
  models to depth allowing more gradual change [A1, A2, A3, A4, A5] (Table 8, Fig. 3, p. 6, p. 13).
- C4: MAE ImageNet models without training vs with merging during fine-tuning, drop from baseline:
  B/16 r = 16 4.87 vs 1.71 (about 1.95×); L/16 r = 8 1.74 vs 0.61 (1.96×); H/14 r = 7 0.94 vs 0.41
  (1.81×) [A1, A2, A3, A4, A5, A7] (Table 10, p. 15).
- C5: The decreasing schedule with fine-tuning gives more speed for more drop: L/16 2.58× at 84.16
  (−1.50), H/14 2.34× at 86.06 (−0.82) [A1, A2, A3, A4, A7] (Table 10, p. 15).
- C6: A model trained with one r can be evaluated with another: a ViT-L trained with r = 5 and run
  with r = 0 gets 85.8, against 85.7 for the baseline trained without merging, so ToMe can speed
  training alone [A1, A3, A7] (Sec. 4.2, p. 6).
- C7: DeiT-S with r = 13 reaches 79.4 at 2.7 GFLOPs and 1552 im/s with 1.5× faster training (baseline
  79.8, 4.6, 930; DynamicViT 79.3, 2.9, 1505); an off-the-shelf AugReg ViT-S with the same r gets
  79.3 at 1550 im/s [A1, A2, A3, A4, A5, A7] (Table 4, p. 7).
- C8: Merging lets a larger ViT run at a lower tier's speed: MAE ViT-L r = 8 gets 85.1 at 183 im/s
  (31.0 GFLOPs; baseline 85.7 at 93), ViT-H r = 7 86.5 at 63 im/s (baseline 86.9 at 35) [A1, A2, A3,
  A4, A7] (Table 3, p. 7).
- C9: Video off-the-shelf, constant r on ViT-L (84.66, 598 GFLOPs, 7.3 clips/s): r = 40 84.86 at 11.4
  (1.56×); r = 55 84.60 at 14.1 (1.92×); r = 65 84.51 at 281 GFLOPs and 16.3 (2.22×) [A1, A2, A3, A4,
  A5, A6] (Table 12, p. 16).
- C10: Video decreasing schedule r = 65 without training: 82.49 at 184 GFLOPs and 24.9 clips/s
  (3.39×); with fine-tuning it reaches 83.2, above ViT-B MAE's 81.3 at similar GFLOPs (180) [A1, A2,
  A3, A4, A5, A6, A7] (Table 5, Table 12, p. 9, p. 16).
- C11: For video with a constant schedule training adds nothing in accuracy (r = 65: 84.4 trained,
  84.5 off-the-shelf) but halves fine-tuning time, 136 h against an estimated 263 h on 8 GPUs [A1,
  A2, A3, A6, A7] (Sec. 5, Table 5, Table 6, pp. 8–9).
- C12: Varying the number of test clips, r = 65 loses about 0.5 points at the 4-clip sweet spot,
  while lower r matches the baseline at every clip count [A1, A2, A3, A5, A6] (Sec. 5, Fig. 5,
  pp. 8–9).
- C13: With ViT-L MAE off-the-shelf at r = 8, merging after attention on keys is best: keys 84.25,
  queries 84.04, values 83.80, block output 83.70, pre-attention features 83.02 [A1, A3, A5]
  (Table 1a, p. 4).
- C14: Cosine similarity (84.25) and Euclidean distance (84.26) beat dot product (82.78) and softmax
  (82.00); size-weighted averaging (84.25) beats average pool (83.57), max pool (83.50) and keeping
  one token (81.01); alternating partition (84.25) beats random (83.80) and sequential (81.07) [A1,
  A3, A5] (Table 1b, Table 1d, Table 1e, p. 4).
- C15: Proportional attention is needed off-the-shelf for supervised models (AugReg ViT-L 82.15 to
  83.51) but hurts MAE (84.25 to 83.84) [A1, A3, A5] (Table 1f, p. 4).
- C16: Removing 98% of tokens (ViT-L, r = 8), bipartite matching (84.25, 182.9 im/s) beats random
  pruning (79.22, 184.4), attention-based pruning (79.48, 183.8) and 5-iteration k-means (80.29,
  147.5), and nearly matches greedy matching (84.36, 179.4) [A1, A2, A3, A4, A5] (Table 2, p. 5).
- C17: Over 15k random schedules on AugReg ViT-B/16, scored on accuracy and fp16 throughput on a
  V100, a constant schedule is close to optimal, and a linearly decreasing one works well at
  throughputs up to about 3× [A1, A3, A5, A8]
  (Fig. 2, App. C, p. 5, p. 17).
- C18: Training with merging needs no change to layer decay, drop path or epoch count: the default
  was best in sweeps on ViT-B MAE (r = 16) and video ViT-L (r = 65) [A1, A2, A3, A7]
  (Table 14, App. B, pp. 15–17).
- C19: AudioSet ViT-B without training: r = 40 gives 43.09 mAP against 47.29 at 1.94×; with training
  45.96 against a trained baseline of 46.43 at 1.94×, and r = 20 46.29 at 1.32× [A1, A2, A3, A4, A7]
  (Table 13, p. 16).
- C20: Merged tokens group object parts in images and follow the same object across video frames
  (qualitative) [A1, A2] (Fig. 4, Fig. 6, pp. 8–9).

## Implementation notes

- The App. D code merges by `scatter_add` (a sum), so for the size-weighted mean the caller merges
  x·s and s with the same function and divides (source: assumption, from Eq. 1, p. 3 and App. D,
  p. 18).
- The class token is never merged (its scores are set to −∞), nor is DeiT's distillation token
  (source: App. D, p. 18, App. A.1, p. 14).
- With one edge per token of A, a layer can merge at most half its tokens (source: assumption, from
  Sec. 3, p. 3).
- Unmerged tokens come first in the output and B tokens last, so the order changes at each layer;
  position information stays only in the position encoding added at the input (source: App. D,
  App. E, p. 18).
- r values: constant r = 8 / 7 for ImageNet ViT-L / H at 224 px, 40 for SWAG L@512 and H@518, 65 for
  video ViT-L, 20 and 40 for audio (source: Table 3, Table 9, Table 5, Table 7, p. 7, p. 9, p. 14).
- Authors' code: http://github.com/facebookresearch/ToMe (source: footnote, p. 1); not read.

## Limitations / open questions

- Only classification is evaluated; the authors say segmentation-like uses are left to future work
  (Sec. 7, p. 9).
- r is fixed, so a static and a busy input lose the same number of tokens (Sec. 3, p. 2).
- Table 1's caption gives the ViT-L MAE baseline as 85.96, Table 10 as 85.66 and Table 3 as 85.7; its
  default row (84.25) also differs from Table 10's off-the-shelf r = 8 (83.92).
- The 263 h video baseline is an estimate from 5 days of training (Table 6, p. 9).
- Table 14b's video sweep starts from a half-schedule pretraining, so its numbers don't compare with
  Table 5 (App. B, p. 17).
- No seeds or error bars.
- Open question: the video throughput is measured at batch size "optimal"; what is the gain at batch
  size 1, as a real-time agent would run?
- Open question: merging needs position only through the input encoding; does a merged token still
  let a policy locate a small fast object? Untested.

## Related

- uses [[huang2022masked]]: its audio experiments merge tokens in Audio-MAE's ViT-B.
- related [[he2021masked]]: ToMe fine-tunes MAE checkpoints and brings token reduction to the
  fine-tuning stage that MAE leaves at full token count.
- related [[dehghani2022misnomer]]: throughput, not GFLOPs, is what the paper reports for speed.
- related [[ryoo2021tokenlearner]]: reduces tokens with a learned module that has to be trained in; the
  paper names it among the few methods that combine tokens (Sec. 2, p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

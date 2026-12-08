---
id: balazevic2024consolidation
title: Memory Consolidation Enables Long-Context Video Understanding
authors: [Ivana Balažević, Yuge Shi, Pinelopi Papalampidi, Rahma Chaabouni, Skanda Koppula, Olivier J. Hénaff]
year: 2024
venue: ICML 2024
url: https://arxiv.org/abs/2402.05861
arxiv: 2402.05861
doi:
pdf_sha256: 853f148e458cd6d6d29ea716e30e7c03ebe52f6568ead2e5d92d4b35633e8344
tags: [video-transformers, long-video, memory, token-reduction, k-means, video-question-answering, streaming]
area: memory
area2: representation-learning
status: read
read: 2026-12-08
---

# Memory Consolidation Enables Long-Context Video Understanding

## TL;DR

MC-ViT runs a pretrained ViViT over 16-frame segments, cross-attending to a few k-means centroids of
each past segment's activations, kept per layer, and is fine-tuned to use them. On Diving48 it beats
joint attention at far lower cost, and leads public models on EgoSchema and Perception Test.

## Problem

Joint space-time attention is quadratic in the token count, which limits video transformers to short
clips (30 minutes of video can be half a million tokens); earlier long-context methods add
specialised architectures, parametric memory modules or their own training protocols (Sec. 1, p. 1,
Sec. 2, p. 2).

## Method

### Setup

- Input: a video split into segments of S = 16 frames; output: the concatenated segment
  representations, one video embedding compared with text embeddings (Sec. 3.2, p. 3, Sec. 3.3, p. 4).
- 256×256 center-cropped frames, 2×16×16 patches; uniform frame sampling, 4 FPS for Perception Test
  (Table 5, p. 16).
- Tasks: Diving48 (48 classes, 158 frames on average), EgoSchema (3-minute videos, 5 options),
  Next-QA, Perception Test (3 options, zero-shot after training on Next-QA) (Sec. 4.1, p. 5).

### Architecture and sizes

- Base: ViViT with joint space-time attention (Sec. 3.1, p. 3); MC-ViT-B is ViT-B with a BERT-M text
  encoder, MC-ViT-L ViT-L with BERT-B (App. B.1, p. 14): 203M and 424M parameters in all (Table 2,
  p. 8), 99M and 313M as used on Diving48 (Table 3, p. 8).
- ST-ViT: each segment processed alone. MA-ViT: at every layer the current segment's queries attend
  to itself and to all past activations at that layer (Eq. 4, p. 3).
- MC-ViT: replaces each past segment's N activations by K ≤ N consolidated ones, appended to the
  layer's memory, so memory is M + K after each segment (Sec. 3.2, pp. 3–4, Alg. 1, p. 4).
- Consolidation: random selection (R, Eq. 5); greedy coreset (CS, Eq. 6, Eq. 7); k-means from a
  random start, 5 iterations, centroids kept (KM, the default) (Sec. 3.2, p. 4).
- No new parameters. Temporal position embeddings are linearly upsampled from the 16-frame model
  (Sec. 3.3, p. 4).

### Objective

- Contrastive (noise-contrastive) video–text loss in both directions, in-batch negatives (Eq. 8,
  p. 4). Diving48 uses a linear embedding in place of the text encoder (Sec. 4.1, p. 5).
- Next-QA: the four wrong answers are hard negatives, and only LoRA adapters (rank 128, about 12% of
  parameters) are trained (Sec. 4.1, p. 5, App. B.2, p. 14).

### Training and compute

- Pretrained weights: image–text contrastive on ALIGN, LTIP and JFT, then 16-frame video–text on
  HowTo100M and VTP (App. B.1, p. 14).
- Fine-tuning: AdamW, cosine with 1k warmup steps, gradient clip 2.0; EgoSchema 5k steps at batch
  128, lr 2e-5, K = 128 (HowTo100M and Ego4D mixture); Diving48 30k steps, lr 5e-5; Next-QA and
  Perception Test 20k, lr 1e-6, weight decay 1e-2; batch 256 and K = 512 except EgoSchema; label
  smoothing 0.1, but 0 for EgoSchema (Table 5, p. 16, Sec. 4.1, p. 5).
- Hardware, wall-clock time and latency: not stated.

### Design choices

- Non-parametric memory rather than a learned compression module (MeMViT): Fig. 5 (C5, C14).
- k-means by default over coreset and random: cheaper than coreset and slightly better with larger
  memories (Sec. 4.4, Fig. 5, p. 7; C5).
- Memory of past activations at every layer rather than late fusion of segment outputs: Fig. 4
  baselines (C4).
- Bounding the memory: keep random tokens from the whole past rather than the last segments (Table 1,
  p. 8; C6).
- Fine-tune on long videos: Fig. 3 (C3).

## Assumptions

- A1: The encoder is a ViViT pretrained with contrastive learning on image–text and 16-frame
  video–text data (Sec. 3.3, p. 4, App. B.1, p. 14).
- A2: The model is fine-tuned on the long-video task with memory in place; consolidation is not
  applied to a frozen model (Sec. 1, p. 1, Sec. 3.3, p. 4).
- A3: Past activations are redundant enough that a small set represents a segment (Sec. 1, p. 2).
- A4: The video is processed segment by segment (16 frames), each seeing memory of earlier segments
  only (Sec. 3.2, p. 3, Alg. 1, p. 4).
- A5: The task gives one answer per video (class or multiple choice), scored by video–text
  similarity (Sec. 3.3, pp. 4–5).
- A6: Results from the Diving48 ablations (fine-grained action classes of dives) (Sec. 4.1, p. 5).

## Claims

- C1: Each forward step handles at most the segment's N tokens plus the memory, so peak memory stays
  near the memory-less streaming model's and FLOPs grow linearly with video length, where joint
  space-time attention grows quadratically [A4] (Sec. 3.2, p. 3, Sec. 4.3, Fig. 4, p. 6).
- C2: Diving48, all models trained on 64 frames and tested on 16–128: MC-ViT reaches higher accuracy
  than joint space-time attention with 10× less memory and FLOPs [A1, A2, A3, A4, A5, A6]
  (Sec. 4.3, Fig. 4, p. 6).
- C3: MC-ViT gains from training on more frames (16 to 128), and its best test length is twice the
  training length; joint attention gains too but runs out of memory at 128 training frames, and
  the memory-less streaming ViT does not gain [A1, A2, A3, A4, A5, A6] (Sec. 4.2, Fig. 3, p. 5, p. 6).
- C4: On Diving48 MC-ViT scales better than 25% random token masking of joint attention and than late
  temporal fusion (a Perceiver resampler over streaming-ViT outputs) [A1, A2, A3, A4, A5, A6]
  (Sec. 4.3, Fig. 4, p. 6, App. C, pp. 14–15).
- C5: Diving48: with K = 128 per segment (16× compression against MA-ViT) k-means beats all
  baselines, including MeMViT's convolutional compression; coreset is similar; random selection of
  128 beats joint attention and the streaming ViT, and of 512 (4×) beats all baselines [A1, A2, A3, A4, A5, A6]
  (Sec. 4.4, Fig. 5, pp. 6–7).
- C6: Capping memory on Diving48 (MC-ViT-B, K = 512): keeping the last 2 / 3 / 4 / 5 segments gives
  81.5 / 85.0 / 87.0 / 87.8, the same number of random tokens from all past segments 84.8 / 86.8 /
  87.5 / 87.8; from 5 segments (2560 tokens) up to 7 both stay at 87.8 [A1, A2, A3, A4, A5, A6]
  (Table 1, Sec. 4.4, pp. 7–8).
- C7: Fine-tuning efficiency on Diving48 (test at twice the training length): MC-ViT beats joint
  attention with 3.5× less training memory and 3.2× fewer training FLOPs [A1, A2, A3, A4, A5, A6]
  (Sec. 4.3, Fig. A.1, p. 7, p. 15).
- C8: Diving48 top-1: MC-ViT-B 89.7 (99M) and MC-ViT-L 91.0 (313M) on 128 frames without extra spatial
  crops or boxes, against AIM ViT-B 88.9 (97M), ViT-L 90.6 (341M) and ORViT 88.0 (160M), which use
  3× spatial crops and/or boxes [A1, A2, A3, A4, A5] (Table 3, Sec. 4.5, pp. 7–8).
- C9: EgoSchema (128 frames), subset / full: MC-ViT-B 61.2 / 42.3 (203M), MC-ViT-L 62.6 / 44.4 (424M),
  against the best public prior LongViViT 56.8 / 33.3 (1B, 256 frames) [A1, A2, A3, A4, A5]
  (Table 2, p. 8).
- C10: Perception Test (256 frames): MC-ViT-B 47.0 and L 48.1, against SeViLA 46.2 (4B) and LongViViT
  45.7 (1B) [A1, A2, A3, A4, A5] (Table 2, p. 8).
- C11: Next-QA: MC-ViT-B 60.6 and L 65.0 (128 frames), below SeViLA's 73.8; the authors suggest the
  benchmark leans on language reasoning [A1, A2, A4, A5] (Table 2, Sec. 4.5, p. 7, p. 8).
- C12: Against proprietary models, "visual" accuracy (full minus question-only blind score): EgoSchema
  subset / full MC-ViT-L 47.6 / 21.3 and B 43.0 / 18.9, GPT-4V 32.5 / 24.8; raw EgoSchema GPT-4V leads
  (63.5 / 55.6 vs L 62.6 / 44.0); raw Perception Test Gemini Ultra 54.7 vs L 47.6 [A1, A2, A4, A5]
  (Table 4, p. 9).
- C13: Standard pretrained video transformers can be re-purposed for long context without
  architectural change by short fine-tuning to attend to the non-parametric memory [A1, A2]
  (Sec. 1, p. 1, Sec. 3.3, p. 4).
- C14: MeMViT's footprint and FLOPs are almost the same as MC-ViT's, its memory 4% higher from the
  extra convolution parameters [A4] (App. C, p. 15).

## Implementation notes

- A segment of 16 frames at 256² with 2×16×16 patches is N = 2048 tokens, which makes K = 128 the
  stated 16× and K = 512 the 4× (source: assumption, from Table 5, p. 16 and Sec. 4.4, p. 7).
- Alg. 1 consolidates the layer's output (after the MLP) and layer-norms the memory; Eq. 4 describes
  memories as layer-l activations. Which tensor is stored needs the authors' code, which the paper
  does not link (source: Alg. 1, p. 4, Eq. 4, p. 3).
- Alg. 1 and Eq. 4 attend with the current segment as query and [segment; memory] as keys and values;
  position embeddings span the whole video (source: Sec. 3.2, p. 3).
- k-means: 5 iterations per segment per layer, initialised with random activations (source:
  Sec. 3.2, p. 4); the distance and the handling of empty clusters are not stated, Euclidean is the
  likely choice (source: assumption).
- Whether gradients flow through the memory into earlier segments is not stated (source: assumption:
  they may be stopped).
- A similar pretrained ViViT is public (source: App. B.1, p. 14, footnote 2).
- App. B.2 says the base models follow the large models' settings "except for Diving48, where we use
  128 instead of 64 frames"; which size gets which is ambiguous (source: App. B.2, p. 14).

## Limitations / open questions

- The default memory still grows by K tokens per segment; only the Table 1 variants cap it, tested on
  Diving48 alone (reader's observation on Sec. 3.2 and Sec. 4.4).
- C2's "10×" is not tabulated. Read off Fig. 4's log axes, 10× is roughly the best case for memory
  and the FLOP gap looks smaller than that (reader's reading of the chart).
- Table 2 and Table 4 give different MC-ViT numbers (EgoSchema full L 44.4 vs 44.0; Perception Test
  B 47.0 vs 47.1, L 48.1 vs 47.6); Table 4's Perception column is the validation set (p. 9).
- Table 4's blind scores come from different models per row, and EgoSchema subset blind scores of
  MC-ViT (18.2, 15.0) are below the 20% chance level, which inflates its "visual" difference
  (reader's observation, p. 9).
- No latency or throughput is measured, so the cost of k-means in every layer is unreported; nothing
  is tested without fine-tuning.
- No seeds or error bars.
- Open question: for online control, per-step cost matters; with an unbounded memory, how long an
  episode stays within a frame budget?
- Open question: do centroids keep small, rare objects, or do they average them into background
  clusters?

## Related

- related [[ryoo2023turing]]: bounded memory over video by learned token summarisation, where MC-ViT
  uses non-parametric clustering and a growing memory; cited, not compared.
- related [[dai2019transformerxl]]: MA-ViT is its cached-activation memory applied to video segments.
- related [[rae2020compressive]]: also keeps a compressed memory of old activations per layer, with a
  separate compression function.
- related [[ravi2024sam]]: also conditions each new piece of a video on a memory of past ones, for
  segmentation.
- related [[wu2018compressed]]: another way of exploiting temporal redundancy in video, from codec
  signals.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

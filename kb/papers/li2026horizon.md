---
id: li2026horizon
title: "One Set, Every Step: Horizon-Resolved Token Pruning for Vision-Language-Action Models"
authors: [Jing Li, Hongyu Qu, Rongxing Ding, Xudong Wang, Lu Jin, Xiangbo Shu, Jinhui Tang]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.21026
arxiv: 2612.21026
doi:
pdf_sha256: 6379d227c817c00a1530c45cb6119e6bc1512a3601064493b6588b7b28c775a5
tags: [vla, token-pruning, action-chunk, inference-efficiency, libero, preprint]
area: distillation-compression
area2:
status: read
read: 2026-12-20
---

# One Set, Every Step: Horizon-Resolved Token Pruning for Vision-Language-Action Models

<!-- Read from arXiv v1 (13 Dec 2026), 12 PDF pages (9 of body, 3 of references). An arXiv
preprint: no venue on arXiv, on the PDF, in Crossref or in OpenReview's API (checked 2026-12-20). -->

## TL;DR

A training-free visual-token pruner for action-chunk VLAs: keep a global core of important tokens and
greedily add tokens that cover each future action step's relevance, under one shared budget. On
LIBERO: 97.5% success, 1.47x speedup, 30% of backbone FLOPs (unpruned OpenVLA-OFT 96.6%). Preprint.

## Problem

Action-chunk VLAs predict several future actions per forward pass, and dense visual tokens make
each pass costly. Existing pruners pick one shared token set from global or aggregate relevance,
which can miss tokens relevant to individual future steps (Sec. 1, pp. 1-2). The paper's
measurements on OpenVLA-OFT: step-wise relevance is similar for nearby steps and diverges with the
gap, and global top-k tokens leave step-specific high-relevance tokens uncovered (Fig. 2, p. 3).

## Method

### Setup

- Training-free, plug-in on an existing action-chunk VLA (OpenVLA-OFT, chunk length H = 8, and
  DB-OFT, a diffusion action expert). Builds on the staged pruning pipeline of SpecPrune-VLA:
  tokens are pruned at several LLM layers (Sec. 3.1, p. 3, Sec. 4.1, p. 6).
- Relevance proxy: attention from the action-query positions to the visual tokens, averaged over
  heads, for each future step h (Eq. 1, p. 4).

### Architecture and sizes

- FAC (Future-Action Coverage Selection): at a diagnostic layer, the retained set is a global core,
  the top k_l tokens by a score B mixing mean future-step relevance with accumulated importance
  from the previous layer (weight eta, Eq. 2-3), plus M slots of greedy compensation. The per-step
  coverage reference C* is the best relevance attainable with K tokens (Eq. 4). The deficit is
  u = [tau_C C* - covered relevance]_+ (Eq. 5). The compensation objective (Eq. 6) trades the mean
  importance of kept tokens against the normalised sum of step deficits, weight alpha, and is
  maximised greedily by marginal gain (Eq. 7) (Sec. 3.2, pp. 4-5).
- RGCR (Risk-Guided Candidate Refresh): at layer 2 it simulates the SpecPrune early-pruning rule and
  measures the largest attention mass that would be discarded for any one step (Eq. 8). If the risk
  exceeds tau_KF it propagates all tokens as a dense keyframe, updating compensation evidence;
  otherwise it prunes early. After consecutive low-risk checks (two in the experiments) with
  sufficiently similar visual features of consecutive observations, it takes a "Stable Fast Path"
  that prunes even before the shallow layer, for up to eight consecutive inferences
  (Sec. 3.3, pp. 5-6, Sec. 4.1, p. 6).
- CFER (Cross-Frame Evidence Revalidation): remembers tokens that reduced a step's coverage deficit
  and matches them to current-frame tokens of the same camera by cosine similarity minus a spatial
  penalty with mutual nearest neighbours (Eq. 9); matched tokens are protected until their source
  layer, where FAC re-evaluates them (Sec. 3.4, p. 5).
- Settings: FAC computes relevance at diagnostic layers 14, 19 and 24 and prunes at layers 15, 20 and 25; M = 8
  slots per layer; static retention S = 0.80 and dynamic D = 0.95; alpha = 10; a single A800 GPU
  (Sec. 4.1, p. 6, Sec. 4.4, pp. 7-8, Table 6, p. 8).

### Objective

- none (training-free; the selection objective is Eq. 6, p. 5).

### Training and compute

- No training. Real-world task: OpenVLA-OFT fine-tuned on 100 expert demonstrations per task, then
  HorizonPrune applied without extra training; training and inference on one A800
  (Sec. 4.7, p. 8). Pruning overhead is 5.44 ms per inference (Sec. 4.6, p. 8).

### Design choices

- Future-step coverage beats global relevance, feature diversity or random compensation under the
  same budget (C5).
- RGCR and CFER add to FAC and recover long-horizon success (C6).
- M = 8 compensation slots and alpha = 10 as the trade-off point (C8).

## Assumptions

- A1: The VLA predicts an action chunk of H = 8 future steps per inference from one shared set of
  visual tokens, with attention from action positions to visual tokens as the relevance proxy
  (Sec. 3.2, p. 4, Sec. 4.1, p. 6).
- A2: Staged pruning at fixed LLM layers (15, 20, 25) on top of SpecPrune-VLA's pipeline, with
  retention ratios S = 0.80 and D = 0.95 (Sec. 3.1, p. 3, Sec. 4.1, p. 6).
- A3: Benchmarks are LIBERO (OpenVLA-OFT, 4 suites, 50 rollouts per task) and SimplerEnv WidowX
  Visual Matching (DB-OFT, 4 tasks) in simulation; success rates are reported without seeds or error
  bars (Sec. 4.1, p. 6).
- A4: Speedup and latency are measured end to end on one NVIDIA A800 GPU relative to the unpruned
  model (Sec. 4.1, p. 6, Sec. 4.6, p. 8).
- A5: The real-world test uses one Agilex Piper 6-DoF arm with two RealSense cameras, three tasks and
  50 trials each, with OpenVLA-OFT fine-tuned on 100 demonstrations per task (Sec. 4.7, p. 8).
- A6: Consecutive observations are visually similar enough that compensation evidence from past
  frames still applies and early or fast-path pruning is safe in stable periods; a scene cut or
  fast change breaks it (Sec. 1, p. 2, Sec. 3.3-3.4, p. 5).

## Claims

- C1: In OpenVLA-OFT on LIBERO, action-to-visual relevance is similar across nearby action steps and
  diverges with the step gap: at layer 14 the mean cosine similarity falls from 0.982 for adjacent
  steps to 0.707 for the most distant [A1] (Sec. 1, p. 2, Fig. 2, p. 3).
- C2: Global top-k tokens miss step-specific high-relevance tokens: at layer 14 the mean overlap with
  each step's own top-k is 72.2% and 52.1% for the worst-covered step per inference; layer 19 gives
  76.0% and 60.2%, layer 24 74.6% and 59.1% [A1] (Fig. 2, p. 3).
- C3: On LIBERO with OpenVLA-OFT, HorizonPrune gets 97.5% average success (Spatial 99.2, Object 99.2,
  Goal 97.8, Long 93.6), 1.47x speedup and 30% of the Transformer-backbone FLOPs, against unpruned
  96.6% and SpecPrune-VLA 96.1% (1.46x, 43%); EfficientVLA is faster (1.52x, 35% FLOPs) at 88.9%
  [A1, A2, A3, A4, A6] (Table 1, p. 6).
- C4: On SimplerEnv (WidowX Visual Matching) with DB-OFT, it gets 72.9% average success, 1.45x speedup
  and 30% FLOPs, against unpruned DB-OFT 70.4% and SpecPrune-VLA 70.1% (1.44x, 42%) [A1, A2, A3,
  A4, A6] (Table 2, p. 6).
- C5: With RGCR and CFER off, M = 8 and the same global core, FAC's compensation gets 96.50% average
  LIBERO success against global relevance 95.75%, feature diversity 96.10% and random 95.35%; FAC
  retains less relevance at steps 1-4 and more at steps 6-8 than global top-k, and its predicted
  actions deviate least from the unpruned model [A1, A2, A3] (Table 4, Fig. 4, p. 7).
- C6: Component ablation on LIBERO (average success, speedup): unpruned 96.63; FAC 96.50 (1.51x); RGCR
  95.90 (1.51x); FAC+RGCR 96.85 (1.49x); FAC+CFER 97.05 (1.51x); full 97.45 (1.47x). LIBERO-Long
  rises from 91.8% (FAC) to 93.6% (full) [A1, A2, A3, A4, A6] (Table 3, p. 7).
- C7: End-to-end latency on LIBERO falls from 110.43 ms to 74.97 ms (1.473x); LLM-and-control latency
  falls from 88.13 to 47.23 ms (40.90 ms), vision/projector (21.80 ms) and action head are unchanged, and pruning costs 5.44 ms, a net
  35.46 ms saving [A1, A4, A6] (Sec. 4.6, Fig. 7, p. 8).
- C8: Sensitivity on LIBERO: with M = 0 compensation slots success is 96.25% (1.499x); M = 4 97.15%;
  M = 8 97.45% (1.473x); M = 12 and 16 also 97.45% with slightly lower speedup (1.471x, 1.465x). The
  coverage weight alpha = 6, 8, 10, 12, 15 gives 96.70, 97.05, 97.45, 97.40, 97.25% [A1, A2, A3]
  (Table 5, Table 6, pp. 7-8).
- C9: Retention sensitivity on LIBERO: with S = 0.80, D from 0.90 to 0.99 raises success from 96.6% to
  97.7% and lowers speedup from 1.49x to 1.45x; with D = 0.95, S from 0.60 to 1.00 raises success
  from 96.2% to 97.7% and lowers speedup from 1.52x to 1.40x [A1, A2, A3, A4] (Sec. 4.4, Fig. 5,
  p. 7).
- C10: On a real Agilex Piper arm (50 trials per task), success is 72% against 68% (Bottle Upright),
  84% against 82% (Bowl-on-Plate) and 88% against 88% (Fruit-in-Basket) for HorizonPrune against
  unpruned OpenVLA-OFT, with latency 106.1 ms against 172.0 ms (1.62x) [A1, A4, A5, A6] (Sec. 4.7,
  Fig. 8, p. 8).

## Implementation notes

- The hidden states at the action-query positions feed the attention queries; in DB-OFT they are the
  noisy-action embeddings, excluding the diffusion-timestep embedding (source: Sec. 3.2, p. 4).
- Not stated in the paper: tau_C, eta, lambda_pos, tau_KF, tau_off, the number of LLM layers of the
  models, the camera views' token counts, and the SpecPrune-VLA settings it inherits (source:
  assumption).
- Latency is the average per inference over the four suites: 109.86, 110.72, 110.15, 110.99 ms
  unpruned and 74.58 to 75.58 ms pruned (source: Fig. 7, p. 8).
- Code: none given in the paper (source: assumption).

## Limitations / open questions

- The paper has no limitations section. Success rates carry no seeds, confidence intervals or
  significance tests, and the gains over the unpruned model are one to two points (Table 1,
  Table 2, p. 6); reader's note: with 50 rollouts per task these gains may be within noise.
- Reader's note: the full model is slower than FAC alone or FAC+CFER (1.47x against 1.51x, Table 3,
  p. 7); its gains are in success rate, not speed, and EfficientVLA is faster still (Table 1).
- Reader's question: the tuned S, D, M and layers (15, 20, 25) are for OpenVLA-OFT; whether they
  carry to other VLAs or to settings with different camera token counts is untested, and the
  real-world result is three tasks on one arm.

## Related

- related [[xiong2026cpvla]]: another training-free visual-token pruner for OpenVLA-OFT on LIBERO,
  scoring from HEVC coding depth rather than attention; baselines, unpruned numbers and latencies
  differ, so results are not comparable.
- related [[bolya2023merging]]: token reduction in vision transformers by merging rather than
  pruning; a different way to shrink the token set under a budget.
- related (our setting, untested): a shared visual token budget for a policy that outputs a chunk
  of future actions is analogous to ours if our policy emits multi-step actions from one token set. The
  claims here (C1, C2, C5) concern VLA attention on LIBERO and are untested on game-playing
  policies with discrete actions and small frames.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

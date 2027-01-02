---
id: lee2026gaze
title: "Gaze on the Prize: Shaping Visual Attention with Return-Guided Contrastive Learning"
authors: [Andrew Lee, Ian Chuang, Shuo Han, Kai Fukazawa, Dechen Gao, Iman Soltani]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2510.08442
arxiv: 2510.08442
doi:
pdf_sha256: 88256b374b83b1e1ba2633950689f4d48b48fd2698de7fb20236e3274c7843cd
tags: [visual-rl, ppo, sac, spatial-attention, contrastive-learning, manipulation, vision-transformer, sample-efficiency]
area: representation-learning
area2: rl-algorithms
status: read
read: 2027-01-01
---

# Gaze on the Prize: Shaping Visual Attention with Return-Guided Contrastive Learning

## TL;DR

Spatial attention added to a CNN and trained only by PPO can collapse. A single Gaussian "fovea" plus a
contrastive loss on visually similar states with different short-term returns stops the collapses and
often learns in fewer steps than the CNN on ManiSkill3 manipulation.

## Problem

In pixel RL only a small part of the image matters, and learned attention has no training signal of its
own: its only gradient comes indirectly through policy and value losses, dominated early by a random
policy and an untrained critic (Sec. 1, p. 2).

## Method

### Setup

- Seven ManiSkill3 tasks: six with PPO (PushCube, PickCube, PokeCube, PlaceSphere, LiftPegUpright,
  PushT) and six with SAC (PushCube, PickCube, PokeCube, PullCube, PlaceSphere, LiftPegUpright); four
  visual clutter variants; Meta-World lever-pull and hammer with SAC
  (Sec. 4.2, Sec. 5.4, pp. 6-7).
- PPO: 1024 parallel environments, 128×128 RGB; SAC: 32 environments, 64×64 RGB. Proprioception and the
  goal position are given as state (Sec. 4.2, p. 6).

### Architecture and sizes

- A CNN (e.g. NatureCNN) gives a final feature map (12×12 at 128 px, 4×4 at 64 px); a small
  convolutional head predicts a 2D anisotropic Gaussian (center, two spreads, orientation), normalised
  over the grid, that multiplies the map before policy and value (Sec. 3.2, Sec. 4.2, Eq. 1, p. 4, p. 6).
- The center is a spatial softmax expectation over a 1×1 convolution; spreads have a floor of half a
  feature-map cell (Sec. 3.2, p. 4).
- Transformer backbones tested: a small ViT from scratch (4 layers, 2.0M parameters, 8×8 tokens) and a
  pretrained DINOv2 ViT-S/14 fine-tuned (Sec. 5.6, p. 9).

### Objective

- Triplet loss on the attended, spatially pooled, L2-normalised features with distance 1 − cosine
  similarity: anchor, a neighbour with a higher n-step return (positive) and one with a lower return
  (negative), margin α (Eq. 2, p. 5).
- A spread penalty keeps σ inside [σmin, σmax] (Eq. 3, p. 5); total loss L_RL + λattn(L_con +
  λspread L_spread) (Eq. 4, p. 5). The contrastive loss updates only the attention head; backbone
  features are detached (Sec. 3.3, p. 4).

### Training and compute

- Budgets per task (environment steps, PPO): PushT 35M, PlaceSphere and PokeCube 30M, LiftPegUpright
  10M, PickCube 7.5M, PushCube 2M; SAC 0.5M-1M; 5 seeds; final success over 512 episodes per seed
  (Sec. 4.2, p. 6).
- ManiSkill3 and CleanRL PPO and SAC with their recommended hyperparameters, no per-task tuning
  (Sec. 4.2, p. 6).
- A40 GPU, PushCube PPO with 4 steps per iteration: throughput in C11 (Table 3, p. 9).

### Design choices

- One contiguous Gaussian rather than free patch attention, as an inductive bias against collapse (C1,
  C3).
- Short-horizon return (n = 8) rather than long-horizon value as the label (Sec. 3.3.1, p. 4).
- Triplets with a return gap below κ = 0.5 standard deviations of the neighbourhood's returns are
  dropped (Sec. 3.3.2, p. 5).
- Noise on the fovea center during the contrastive pass only (Sec. 3.3.2, p. 5).
- Buffer of one episode per environment (N_env × T under PPO, 50k under SAC) (C12).

## Assumptions

- A1: Rewards are dense or shaped enough that similar states see different short-horizon returns, or
  demonstrations supply successes (Sec. 3.3.3, Sec. 5.4, p. 5, p. 8)
- A2: The task-relevant cues at any instant fit in one contiguous region of the view (Sec. 1, Sec. 5.6,
  p. 2, p. 9)
- A3: Robotic manipulation in simulation (ManiSkill3, Meta-World), with proprioception and goal given
  as state (Sec. 4.2, Sec. 6, p. 6, p. 10)
- A4: PPO with 1024 parallel environments at 128×128 pixels (Sec. 4.2, p. 6)
- A5: SAC with 32 environments at 64×64 pixels (Sec. 4.2, p. 6)
- A6: The attention sits on the backbone's final spatial feature map, and the contrastive loss does not
  train the backbone (Sec. 3.3, p. 4)

## Claims

- C1: Trained by the PPO objective alone, patch attention over the CNN features collapsed (final success
  below 0.1) on 7 of 30 seeds, including all 5 on PickCube, and the Gaussian fovea on 2 of 30; collapsed
  attention sinks into the image border or spreads over the frame and never recovers [A3, A4, A6]
  (Sec. 5.1, Sec. 1, p. 2, p. 6).
- C2: Where it does not collapse, the PPO-only fovea has higher success-curve AUC than the CNN baseline
  on 5 of 6 tasks and reaches 50% success in fewer steps on 3 [A3, A4, A6] (Table 1, Sec. 5.1, p. 6).
- C3: Adding the contrastive loss removes every collapse (worst seed 0.66 against 0.00) and raises AUC
  over the PPO-only fovea on 4 of 6 tasks (lower on PlaceSphere and PushT) [A1, A2, A3, A4, A6]
  (Table 1, Sec. 5.2, p. 6).
- C4: Against the CNN baseline the full method has higher AUC on all 6 tasks and reaches 50% success
  sooner on 5: LiftPegUpright 2.9M vs 6.0M, PlaceSphere 8.0M vs 8.1M, PushCube 0.22M vs 0.38M, PickCube
  4.5M vs 5.4M, PushT 19.9M vs 26.0M; PokeCube 9.5M vs 9.2M (the baseline is sooner) [A1, A2, A3, A4,
  A6] (Table 1, p. 6).
- C5: The CNN baseline takes 0.38M to 26.0M steps to reach 50% success on the six clean PPO tasks
  (2M-35M step budgets) [A3, A4] (Table 1, Sec. 4.2, p. 6).
- C6: With visual clutter, the foveal variants learn PickCube-Clutter on every seed while the CNN
  mostly fails (0.40 ± 0.40); on PushT-Clutter the full method gets 0.65 vs 0.25; on
  PlaceSphere-Clutter the PPO-only fovea collapses on 2 of 5 seeds and the full method reaches 50% at
  7.4M vs 12.8M [A1, A2, A3, A4, A6] (Table 1, Sec. 5.3, p. 6, p. 7).
- C7: With SAC the module beats the CNN baseline most where perception limits it (PokeCube 0.77 vs 0.38
  final success, 2.7x fewer steps to 50%), and has lower final success than the baseline on
  LiftPegUpright (0.87 vs 0.89) [A1, A2, A3, A5, A6] (Table 2, Sec. 5.4, p. 7, p. 8).
- C8: With 0/1 success rewards, PPO from pixels never saw a success on PushCube within 5M steps; SAC with
  50/50 demonstrations (RLPD style) learns from that signal [A1, A3, A4, A5, A6] (Sec. 5.4, p. 8).
- C9: Under the same SAC setup and encoder, CURL, DrQ and RAD are task-dependent while the fovea
  improves more consistently [A1, A2, A3, A5, A6] (Sec. 5.5, Fig. 4, p. 8).
- C10: On PushCube with PPO, a 2.0M-parameter ViT trained from scratch ends at 0.58 ± 0.10 success
  (2M-step budget) and reaches 50% at 800k steps, against 0.98 and 380k for the CNN; adding the module gives 0.76 ± 0.12
  but 910k steps to 50% [A1, A2, A3, A4, A6] (Table 4, Sec. 5.6, p. 9).
- C11: Per iteration the PPO update takes 0.90 s with the CNN (2120 environment steps/s), 2.19 s with
  the module (1270), 9.00 s with the small ViT (410); the ViT costs 5x the encoder forward and backward
  time [A4] (Table 3, Sec. 5.6, p. 9).
- C12: On PushCube with PPO and a one-episode-per-environment buffer, the oldest stored features have
  cosine similarity 0.82 to the current encoder's and share 79% of nearest neighbours in the first 64
  iterations; with a 200k-sample buffer only half of the oldest entries' neighbourhoods survive early
  in training [A3, A4, A6] (Sec. 5.6, pp. 8-9).
- C13: A pretrained DINOv2 ViT-S/14 fine-tuned by PPO on PushCube never reaches 50% success within the
  budget (0.36 ± 0.09); with the module it reaches 0.73 ± 0.12 and 50% at 995k steps [A1, A2, A3, A4, A6]
  (Table 4, Sec. 5.6, p. 9).
- C14: On Meta-World with SAC at 64×64 (1M steps), the module reaches 0.81 ± 0.06 on lever-pull against
  0.51 ± 0.12 for the CNN (50% at 241k vs 513k steps) and 0.99 ± 0.02 on hammer against 0.78 ± 0.39
  (221k vs 276k) [A1, A2, A3, A5, A6] (Table 2, Sec. 5.4, p. 7, p. 8).

## Implementation notes

- 1024 anchors per iteration, k = 32 neighbours, λattn = 0.1, λspread = 0.1, α = 0.1, σmin = 0.05,
  σmax = 0.1, n = 8, κ = 0.5, one contrastive update every iteration; the authors call them untuned
  defaults (source: Sec. 4.2, p. 6).
- The units of σmin and σmax are not stated (source: assumption: image-normalised coordinates).
- Transformer runs tuned only the learning rate, and only for the baseline; its value is not stated
  (source: Sec. 5.6, p. 9).
- ViT norm placement, initialisation, warm-up and patch size (beyond 8×8 tokens) are not stated
  (source: assumption).
- Buffer insertion is delayed n steps until the return label is known (source: Sec. 3.3.3, p. 5).

## Limitations / open questions

- The contrastive loss needs return variation among similar states; 0/1 rewards give none until a
  success exists (Sec. 6, p. 10).
- The loss shapes only attention, not the representation (Sec. 6, p. 10).
- All experiments are in simulation (Sec. 6, p. 10).
- The multi-fovea extension is a preliminary probe on PegInsertion, on par with one fovea (Sec. 5.6,
  p. 9).
- Open question: does anything of this carry over to games, where the reward is often sparse and several
  separate objects matter at once?

## Related

- related [[tao2022evaluating]]: also finds a small from-scratch ViT slower than a CNN, there with SAC.
- related [[weissenbacher2024symmetry]]: another from-scratch ViT baseline far behind a CNN under PPO.
- related [[srinivas2020curl]]: a compared baseline (Sec. 5.5, p. 8).
- related [[kostrikov2021augmentation]]: DrQ, a compared baseline (Sec. 5.5, p. 8).
- related [[oquab2024dinov2]]: the pretrained ViT-S/14 backbone (Sec. 5.6, p. 9).
- related [[xiao2022masked]]: PPO on pixel manipulation with a ViT; training it end to end gave zero success there
  (its C6), where the small from-scratch ViT here reaches 0.58 on PushCube (C10).
- related [[hansen2021stabilizing]]: augmentation baselines under SAC (its C9, C17).
- related [[schulman2017proximal]]: the PPO learner (Sec. 4.2, p. 6).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

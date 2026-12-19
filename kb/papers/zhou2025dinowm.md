---
id: zhou2025dinowm
title: "DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning"
authors: [Gaoyue Zhou, Hengkai Pan, Yann LeCun, Lerrel Pinto]
year: 2025
venue: ICML 2025
url: https://arxiv.org/abs/2411.04983
arxiv: 2411.04983
doi:
pdf_sha256: 7683c366109c091a47b7ae8a3d6520131edd3db1a5aa594d74c7636d2f9745d6
tags: [world-model, latent-prediction, pretrained-encoder, dinov2, planning, mpc, offline, goal-conditioned]
area: world-models
area2: model-based-rl
status: read
read: 2026-12-19
---

# DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning

## TL;DR

A ViT predicts frozen DINOv2 patch features from past features and actions, learned from offline
trajectories with no reward, then plans to a goal image with CEM. It beats IRIS, DreamerV3 and
TD-MPC2 trained the same way on manipulation tasks, and matches DreamerV3 on simple navigation.

## Problem

World models are usually tied to one task through reward or online data, or predict pixels, which
is expensive for test-time optimisation. The paper asks for a task-agnostic model trainable on
offline trajectories that can be planned over at test time (Sec. 1, pp. 1-2).

## Method

Version read: arXiv v2 (1 Feb 2025).

### Setup

- POMDP; input images and actions (and proprioception when available); at test time a goal image
  (Sec. 3, p. 3, p. 4). Images are 224x224, resized to 196x196 for the encoder (App. A.9, p. 17).
- Six simulated suites: PointMaze, Wall, Reacher, Push-T, rope and granular manipulation (Sec. 4.1,
  p. 5), with 1000 to 20000 offline trajectories each (Table 11, p. 18).

### Architecture and sizes

- Encoder: frozen DINOv2 patch features, 14x14x384 (Sec. 3.1.1, p. 4, App. A.9, p. 17).
- Predictor: ViT without tokenization, depth 6, 16 heads, MLP width 2048, about 19M parameters,
  with a frame-level causal attention mask over a history of 1 or 3 frames; the action (embedded
  to 10 dimensions) is concatenated to every patch (Sec. 3.1.2, p. 4, App. A.9, pp. 17-18).
- Optional decoder of transposed convolutions, trained separately, for visualisation only
  (Sec. 3.1.3, p. 5).

### Objective

- Teacher-forced squared error between predicted and encoded next-frame features (Eq. 1, p. 5).
- Decoder: squared pixel error, not backpropagated into the predictor (Eq. 2, p. 5).
- Planning cost: squared distance between the predicted final latent and the goal image's latent,
  minimised by CEM inside MPC (Sec. 3.2, p. 5, App. A.5.1, p. 15).

### Training and compute

- AdamW, predictor learning rate 5e-5, action encoder 5e-4, decoder 3e-4, batch 32, 100 epochs
  (Table 12, p. 18). Training hardware and time are not stated.
- Timing on an NVIDIA A6000: 0.014 s for a forward step at batch 32, 53 s to plan with CEM of 100
  samples and 10 iterations (Table 10, p. 17).

### Design choices

- Patch features of a pretrained encoder rather than a single vector or a learned encoder (C3).
- Frame-level causal mask (C7). No decoder loss in the predictor (C8).
- CEM with replanning rather than gradient descent or open loop (C9).
- One set of hyperparameters for all environments, apart from history, frameskip and data size
  (App. A.9, Table 11, pp. 17-18).

## Assumptions

- A1: The offline dataset covers the state-action space well enough (Sec. 5, p. 8).
- A2: Ground-truth actions are available for the trajectories (Sec. 5, p. 8).
- A3: The task is reaching a goal given as an image of it (Sec. 3, p. 3).
- A4: Environments are simulated 2D navigation, pushing and tabletop manipulation with continuous actions (reader's inference, App. A.1, p. 13).
- A5: Planning time of tens of seconds per plan is acceptable (reader's inference, Table 10, p. 17).
- A6: Baselines are trained on the same offline data with no reward or task information (Sec. 4.2, pp. 5-6).
- A7: Frozen DINOv2 patch features, pretrained on other images, keep the task-relevant spatial detail of the target scenes (Sec. 1, Sec. 3.1.1, p. 2, p. 4).

## Claims

- C1: Planning with each offline world model, success on Maze/Wall/Reach/Push-T is IRIS 0.74/0.04/0.18/0.32, DreamerV3 1.00/1.00/0.64/0.30, TD-MPC2 0/0/0/0 and DINO-WM 0.98/0.96/0.92/0.90; Chamfer distance on Rope/Granular is 1.11/0.37, 2.49/1.05, 2.52/1.21 and 0.41/0.26 (50 instances, 10 for the deformable tasks) [A1, A2, A3, A4, A6, A7] (Table 1, Sec. 4.3, p. 6).
- C2: The introduction states that DINO-WM improves success on the hardest tasks by 45% on average and LPIPS by 56% over prior state-of-the-art work [A1, A2, A3, A4, A6, A7] (Sec. 1, p. 2).
- C3: With the same predictor design, DINOv2 patch features give Wall/Reach/Push-T success 0.96/0.92/0.90, against 0.58/0.60/0.44 for the DINOv2 CLS vector, 0.34/0.40/0.42 for R3M and 0.12/0.06/0.20 for ImageNet ResNet-18, and lower Chamfer distance on rope and granular; on Maze all reach 0.94 to 0.98 [A1, A2, A3, A4, A7] (Table 2, Sec. 4.4, pp. 6-7).
- C4: On unseen configurations, success on WallRandom/PushObj and Chamfer on GranularRandom is 0.82/0.34/0.63 for DINO-WM against 0.76/0.18/1.53 for DreamerV3, 0.64/0.18/1.36 for DINO CLS and 0.06/0.14/0.86 for IRIS; unseen block shapes stay hard for every method [A1, A2, A3, A4, A7] (Table 3, Sec. 4.5, pp. 7-8).
- C5: Decoded open-loop predictions of DINO-WM have the lowest LPIPS on Push-T, Wall, Rope and Granular (0.007, 0.0016, 0.009, 0.035) and the highest SSIM, against R3M, ResNet, DINO CLS and AVDC [A1, A2, A4, A7] (Table 4, Table 9, p. 8, p. 17).
- C6: On Push-T, success rises with training trajectories: 0.08 at 200, 0.48 at 1000, 0.72 at 5000, 0.88 at 10000, 0.92 at 18500 [A1, A2, A3, A4, A7] (Table 5, App. A.4.1, p. 14).
- C7: Without the causal mask Push-T success falls as history grows (0.76, 0.36, 0.08 for 1, 2, 3 frames); with it, it rises (0.76, 0.88, 0.92) [A1, A2, A3, A4, A7] (Table 6, App. A.4.2, p. 14).
- C8: Letting the decoder's reconstruction loss train the predictor lowers Push-T success from 0.92 to 0.80 [A1, A2, A3, A4, A7] (Table 7, App. A.4.3, pp. 14-15).
- C9: With DINO-WM, gradient descent through the model does much worse than CEM (PointMaze 0.22 vs 0.8, Push-T 0.28 vs 0.86, both open loop), and CEM with replanning is best (0.98, 0.90, 0.96 on Wall) [A1, A2, A3, A4, A7] (Table 8, App. A.5.3, p. 5, p. 16).
- C10: A forward step takes 0.014 s at batch 32 on an A6000 and a CEM plan (100 samples, 10 iterations) 53 s, against 3.0 s for one simulator step, which the authors call a large speedup over simulation in deformable environments [A5] (Table 10, App. A.8, p. 17).
- C11: Diffusion video models (AVDC, and an action-conditioned variant) produce images that drift from the true dynamics, so are insufficient for accurate planning here (qualitative) [A3, A4] (Fig. 6, Fig. 7, Sec. 4.6, App. A.6, p. 8, p. 16).

## Implementation notes

- History and frameskip: 3 and 5 for PointMaze, Reacher, Push-T and PushObj; 1 and 5 for Wall and WallRandom; 1 and 1 for Rope and Granular (source: Table 11, p. 18).
- Push-T data are expert demonstrations replayed with noise; the maze, wall, rope and granular sets are random-action data (source: App. A.1, p. 13).
- Predictor code is based on https://github.com/lucidrains/vit-pytorch; DreamerV3 baseline on https://github.com/NM512/dreamerv3-torch (source: App. A.9, pp. 17-18).
- CEM population, elite count and executed actions per replan for the main results are not all given (source: App. A.5.1, p. 15).

## Limitations / open questions

- Authors: needs offline data with enough coverage and needs ground-truth actions; planning in raw action space only, no hierarchy (Sec. 5, p. 8).
- Internal inconsistency: Fig. 1c gives DreamerV3's granular Chamfer distance as 1.04, Table 1 as 1.05 (p. 3, p. 6).
- Internal inconsistency: Sec. 4.5 cites Table 5 for the unseen-configuration results, which are in Table 3 (pp. 7-8).
- Internal inconsistency: Rope and Granular trajectories have 20 time steps in App. A.1 and 5 in Table 11 (p. 13, p. 18).
- Internal inconsistency: DINO-WM's Push-T success is 0.90 in Table 1 and 0.92 in Tables 5-7 (C1, C6-C8) (p. 6, pp. 14-15).
- The paper does not say how the 45% and 56% of C2 are computed.
- Open question: results come without seeds or intervals, and the deformable tasks use 10 instances.

## Related

- uses [[oquab2024dinov2]]: the frozen patch features are the observation model.
- related [[hafner2024mastering]]: DreamerV3 trained without reward is a baseline (C1).
- related [[hansen2024tdmpc2]]: TD-MPC2 without reward scores zero success as a baseline (C1).
- related [[nair2022r3m]]: R3M is one of the compared encoders (C3).
- related [[sobal2025rewardfree]]: also plans to goals in a reward-free latent model, but learns the encoder too.
- related [[bardes2024feature]]: latent prediction in the same family; cited as a pretrained video encoder, not tested.
- related [[assran2025vjepa]]: the same recipe (frozen encoder, action-conditioned latent predictor, CEM) with a video encoder on robot data.
- related [[gao2025adaworld]]: also plans to goal images by CEM in a learned latent model, on Procgen.
- related [[wu2023slotformer]]: also learns dynamics on frozen visual features (slots rather than patches).
- related (our setting), untested: predicting a frozen encoder's features from discrete buttons on game
  frames is a cheap experiment to consider for a shmup model; 14x14 patches may lose small bullets, and
  53 s planning is far from a 60 Hz budget.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

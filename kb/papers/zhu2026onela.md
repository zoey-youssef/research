---
id: zhu2026onela
title: "OneLA: Learning Many Worlds from Latent Actions"
authors: [Ziyu Zhu, Zhaoxu Sun, Fan Jiang, Chiyu Wang, Junfeng Ni, Mu Xu]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2610.20160
arxiv: 2610.20160
doi:
pdf_sha256: a2d6d53bdee276f9f33d20a76fbbf0a5cd54c2ab39a87170a0d871e7b1addb15
tags: [latent-actions, world-model, inverse-dynamics, diffusion, cross-domain]
area: world-models
area2: imitation-from-video
status: read
read: 2026-12-19
---

# OneLA: Learning Many Worlds from Latent Actions

## TL;DR

A latent action model with an orthonormal (QR) dictionary, trained on 1.79M action-free clips from
games, navigation, driving and robots, gives one 32-d action space that small MLPs map native
controls into; a shared video diffusion world model then runs on it, mostly ahead of baselines.

## Problem

Action interfaces differ across games, navigation, driving and robots, and much video has no action
labels. Latents learned by prediction can keep scene-specific change, and video-derived codes
describe what happened while commands only ask for it (Sec. 1, pp. 1-2).

## Method

### Setup

- Pretraining: 1,793,552 clips without action labels, sampled frame pairs; egocentric, games (18.58%,
  ABot-World), driving, object-centric, scene, cinematic, robot and handheld sources (Sec. 3.2,
  p. 4, Table 6, p. 18).
- World model: 11 sources; native action labels for ABot-World, AgiBot, nuScenes and RT-1, an
  expected 13.41% of samples (App. A.3, pp. 19-20, Table 7).

### Architecture and sizes

- LAM: spatiotemporal transformer with an action token, diagonal Gaussian posterior over 32
  coefficients; width 1024, patch 16, 16 heads, 24 encoder and 24 decoder blocks, 709.8M
  parameters (Sec. 3.3, p. 5, App. A.2, p. 19).
- The 32 directions are the Q of a reduced QR of a trainable matrix; Qz is added to every patch of
  the current frame and a spatial transformer predicts the next frame (Eq. 3-4, p. 5).
- One MLP per control interface (2 linear layers, SiLU, width 256) maps 8 keyboard, 6 driving, 14
  AgiBot or 7 RT-1 inputs to 32 dimensions (App. A.3, p. 20).
- World model: the Wan2.2-TI2V-5B DiT from an ABot-World checkpoint, with an additive adapter; four
  32-d actions concatenated per video-latent step (Sec. 3.4, p. 5, App. A.3-A.4, pp. 20-21).

### Objective

- LAM: next-frame L2 reconstruction + β KL to N(0, I) + (λ/d) L1 of the posterior mean, β = 1e-6,
  λ = 0.01 (Eq. 6, p. 5, App. A.2, p. 19).
- MLP alignment: SmoothL1 + 0.1 cosine to frozen LAM means (App. A.3, p. 20).
- World model: video flow matching + 0.05 × latent-action prediction loss (Eq. 7, p. 6).

### Training and compute

- LAM: 16 GPUs, AdamW, batch 640 pairs, 5e-5 cosine to 5e-6, default schedule up to 50,000 updates
  (App. A.2, p. 19).
- MLPs: 20,000 updates on 4 GPUs. World model: 6,000 updates, 16 GPUs, batch 16 clips of 121
  frames, 1e-5 (App. A.3, p. 20). Wall-clock time: not stated.

### Design choices

- Orthonormal dictionary, so coefficient regularisation has a fixed scale (C7) (Sec. 3.3, p. 5).
- One objective for all domains, no auxiliary supervision or alignment target (Table 1, p. 3).
- Latent-action conditioning on unlabelled clips (C8) and joint action prediction (C9)
  (Sec. 4.3, p. 8).
- Depth, data amount and data mixture (C10, C11, C12) (Sec. 4.3, pp. 8-9).

## Assumptions

- A1: Next-frame prediction over mixed domains yields codes whose directions are reusable across
  them (reader's inference, Sec. 1, p. 2).
- A2: Labelled trajectories exist for each control interface to fit its MLP (Sec. 3.1, p. 4).
- A3: The world model starts from a large pretrained video diffusion backbone (App. A.3, p. 20).
- A4: Action information is judged by probing frozen codes for the datasets' action labels, with
  labelled data to fit the probes (App. B.1, pp. 21-22).
- A5: Baselines use their released LAM weights, and the world-model baselines are fine-tuned with
  the same backbone, data and settings (Sec. 4.1, p. 7).

## Claims

- C1: Linear-probe macro-F1, OneLA vs best baseline: Game 67.08 vs 61.78, MIND 89.21 vs 81.41,
  nuScenes 87.53 vs 87.22, AgiBot 54.53 vs 48.90; second on Sekai (53.60 vs 53.84) and RT-1 (60.85
  vs 61.58) [A1, A4, A5] (Table 2, p. 7).
- C2: With one latent dimension per action label, OneLA is best on Game 65.26, Sekai 56.91, MIND
  77.98 and AgiBot 45.90 and second on RT-1 (59.48 vs 59.75) [A1, A4, A5] (Table 2, p. 7).
- C3: A probe fit on one MIND viewpoint and applied to the other, without target labels, scores
  78.31 (first to third) and 72.88 (third to first), 10.66 and 5.53 points over the best baseline
  [A1, A4, A5] (Table 2, p. 7, Sec. 4.2, p. 7).
- C4: Video prediction from native commands: on nuScenes OneLA has the best PSNR 16.13 and SSIM 0.625
  and second LPIPS 0.533 (OLaF 0.525); on RT-1 it is second on all three (17.78, 0.771, 0.338 vs
  OLaF 18.78, 0.785, 0.321) [A2, A3, A5] (Table 3, p. 8).
- C5: On MIND, OneLA has the lowest translation and rotation pose error (0.037, 0.553° vs best
  baseline 0.044, 0.598°), with image quality 61.19 below AdaWorld's 62.30 [A2, A3, A5]
  (Table 3, p. 8).
- C6: Over 40 transfer-and-return cycles between game and real scenes, OneLA's pose errors are
  0.077 and 0.373° vs OLaF's 0.092 and 0.496° (reported as 15.5% and 24.8% lower) [A1, A3, A5]
  (Table 3, p. 8, Sec. 4.2, p. 7).
- C7: With QR, the gap between same- and different-action cosine similarity of action prototypes
  rises from 0.715 to 0.836 across MIND views and from 0.140 to 0.181 across robots [A1, A4]
  (Sec. 4.3, p. 7, Fig. 4, p. 8).
- C8: Giving unlabelled clips LAM-inferred actions instead of zero vectors during world-model
  training improves real-scene HPSv3 4.94 to 5.95, MIND rotation error 0.665 to 0.553 and nuScenes
  PSNR 13.65 to 16.13 [A2, A3] (Sec. 4.3, p. 8, Fig. 5, p. 9).
- C9: Adding the latent-action prediction loss cuts human-judged collisions from 18/50 to 11/50 cases
  [A3] (Fig. 5, p. 9, App. C.1, p. 23).
- C10: At the same update budget, 6, 12 and 24 blocks per stack give F1 Game 55.94 / 62.38 / 65.35,
  nuScenes 71.29 / 81.59 / 84.02, RT-1 57.81 / 59.16 / 60.05 [A1, A4] (Table 4, p. 9).
- C11: More training (1×, 2×, 3× = 6.4M, 12.8M, 19.2M pairs) helps all three, but Game peaks at 2×
  (64.04, 67.60, 66.06) [A1, A4] (Table 4, p. 9, App. A.2, p. 19).
- C12: Going from game-only data to the full mixture raises F1 on all six sets (Game 58.41 to 66.34,
  AgiBot 39.18 to 54.42), while Sekai falls from 55.60 to 53.87 once robot data is added [A1, A4]
  (Table 5, p. 9).
- C13: The orthonormal constraint is only a property of the embedding: it does not fix how a
  nonlinear decoder responds, nor identify a unique physical basis [] (App. D, p. 23).

## Implementation notes

- Frames at height 240, width at most 864; mostly 16 FPS with offsets {0,1,2,4,8,16} (RT-1 3 FPS,
  {0,1,2,3,6}) (source: App. A.2, p. 19).
- AdamW weight decay 0.01, gradient clip 0.3 for the LAM and 1.0 for the world model; action
  conditioning dropped with probability 0.1 (source: App. A.2-A.3, pp. 19-21).
- Inference: 50 denoising steps, guidance 3 (source: App. C.1, p. 22).

## Limitations / open questions

- The authors leave longer-horizon planning, closed-loop interaction and adaptation to new
  environments and embodiments to future work (Sec. 5, p. 10).
- Qz preserves distances, but a rotation of the basis gives the same actions (App. D, p. 23).
- Reader's observation: the released baselines' LAMs were trained on other data, so C1 to C3 compare
  models and data together (Sec. 4.1, p. 7).
- Reader's observation: the number of updates of the LAM checkpoint used in Table 2 is not given
  (App. A, p. 18, App. B.1, p. 21).
- Reader's observation: no ablation of the L1 term or of QR on probe F1 or video metrics, and only
  one seed (42) is stated, with no repeats or intervals (Sec. 4.3, pp. 7-9, pp. 19, 20, 22).
- Reader's observation: the games evaluated are navigation-like (keyboard movement); nothing tests
  a policy acting in the learned space.

## Related

- related [[gao2025adaworld]]: baseline; the β-VAE latent action world model this follows.
- related [[jiang2026olaf]]: the strongest baseline, which aligns latents to video-feature changes
  where OneLA uses only reconstruction.
- related [[colombo2026decodable]]: probes AdaWorld and Olaf-World, this paper's main baselines, and
  finds action labels decode in seen games but drop on held-out games (its C7). C1 and C2 here fit a
  probe per dataset and C3 transfers only across MIND viewpoints, so that case is not tested.
- uses [[bruce2024genie]]: the spatiotemporal-transformer latent action encoder (Sec. 3.3, p. 5).
- related [[ye2025latent]]: latent actions from video for policy pretraining.
- related (our setting, untested): a shared latent action space for many games is close to our
  multi-game goal, but this needs a large video backbone and 16 GPUs and tests no game agent.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

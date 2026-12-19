---
id: bar2025navigation
title: "Navigation World Models"
authors: [Amir Bar, Gaoyue Zhou, Danny Tran, Trevor Darrell, Yann LeCun]
year: 2025
venue: CVPR 2025
url: https://arxiv.org/abs/2412.03572
arxiv: 2412.03572
doi:
pdf_sha256: 33b6532143148b60d991f7cfc0c6ff2c168a54c8dcd285e4dbee5eec84c51a5e
tags: [world-model, video-generation, diffusion, diffusion-transformer, navigation, planning, mpc, goal-conditioned]
area: world-models
area2: model-based-rl
status: read
read: 2026-12-19
---

# Navigation World Models

## TL;DR

A 1B-parameter diffusion transformer (CDiT, linear in context length) predicts the next view from
past frames and a motion command, across robot datasets. Planning with it to a goal image beats the
GNM and NoMaD policies on most datasets; it loses context in unfamiliar places.

## Problem

Supervised navigation policies have fixed behaviour: new constraints can't be added after training
and they can't spend more compute on hard cases. The paper builds a world model to plan with or to
rank a policy's trajectories (Sec. 1, p. 2).

## Method

Version read: arXiv v2 (11 Apr 2025), 17 pages with the supplement; the CVPR version was not read.

### Setup

- Inputs: VAE latents of past egocentric frames, an action (translation in 2D and yaw change) and a
  time shift k of up to plus or minus 16 s; output: the latent of the frame k away (Sec. 3.1, p. 3).
- Data: SCAND, TartanDrive, RECON and HuRoN with actions from robot poses; unlabelled Ego4D clips
  (time shift only); Go Stanford held out (Sec. 4.1, p. 5, App. 8.1, pp. 12-13).

### Architecture and sizes

- CDiT: self-attention only over the target frame's tokens, cross-attention to the context frames,
  so cost grows linearly with context; conditioning (action, time shift, diffusion step) summed and
  applied by AdaLN (Sec. 3.2, Eq. 3, p. 4).
- Default CDiT-XL, about 1B parameters, context of 4 frames, Stable Diffusion VAE (Sec. 4.1, p. 5).

### Objective

- DiT's diffusion training: mean squared error to the clean latent plus a variational bound term for
  the noise covariance, with DiT's noise schedule (Sec. 3.2, p. 4).
- Planning energy: negative perceptual similarity (LPIPS) of the decoded final state to the goal
  image plus penalties for invalid actions or unsafe states (Eq. 4, Eq. 5, p. 5).

### Training and compute

- AdamW, learning rate 8e-5, batch 1024 with 4 goals each (4096), on 8 machines of 8 H100s; training
  duration is not stated (Sec. 4.1, p. 5).

### Design choices

- CDiT instead of DiT (C1). Four goals per sample, four context frames, action plus time (C2, C3).
- Unlabelled video to help unfamiliar environments (C9).
- Planning: CEM, 120 candidates, one iteration, each scored 3 times; the unconstrained trajectory is
  a straight line cut into 8 steps of 0.25 s with the yaw applied at the end (App. 7, p. 12).

## Assumptions

- A1: Data is egocentric navigation video with agent poses giving 3-DoF actions on a flat surface (Sec. 3.1, p. 3, footnote 2).
- A2: Planning is done in environments the model has seen in training (Sec. 3.3, p. 4).
- A3: The goal is given as an image (Sec. 4.4, p. 7).
- A4: Step sizes are normalised per agent and backward motion is removed (Sec. 4.1, p. 5).
- A5: Unconstrained planning optimises only the end point of a straight trajectory over 2 s (App. 7, p. 12).
- A6: Navigation is evaluated offline against recorded trajectories, on the 100 per dataset that straight-ahead motion predicts worst (App. 8.1, p. 13).

## Claims

- C1: CDiT predicts RECON frames 4 s ahead better (lower LPIPS) than DiT while using fewer FLOPs (4x fewer than a standard DiT per the introduction), and CDiT-L is about 4x faster than the similarly sized DiT-XL and better [A1] (Fig. 5, Sec. 1, Sec. 4.2, p. 2, pp. 5-6).
- C2: More goals per training sample and more context frames improve RECON 4 s prediction: from 1 to 4 goals LPIPS 0.312 to 0.296, from 1 to 4 context frames 0.304 to 0.296 [A1] (Table 1, p. 6).
- C3: Conditioning on time shift only is far worse (LPIPS 0.760) than action only (0.318); action plus time is best (0.295) [A1, A4] (Table 1, p. 6).
- C4: On RECON, NWM's autoregressive predictions have lower FID and LPIPS than DIAMOND's up to 16 s; the 1 FPS model is better early and the 4 FPS model after 8 s, and 16 s video FVD is 200.97 vs 762.73 [A1] (Fig. 4, Fig. 6, Sec. 4.3, pp. 6-7).
- C5: 16 s videos at 4 FPS have lower FVD than DIAMOND on all four in-domain datasets (e.g. TartanDrive 494.2 vs 2289.7) [A1, A2] (Table 6, p. 13).
- C6: Planning alone with NWM over 2 s beats GNM and NoMaD in trajectory error on RECON (ATE 1.13 vs 1.87 and 1.95), TartanDrive (5.63 vs 6.65 and 6.32) and SCAND (1.28 vs 2.12 and 2.24), but on HuRoN its ATE 4.12 is worse than both (3.71, 3.73) [A1, A2, A3, A4, A5, A6] (Table 7, p. 14).
- C7: Ranking NoMaD's samples with NWM lowers error on RECON (ATE 1.95 to 1.88 with 16 samples, 1.79 with 32), with small or no changes on the other datasets [A1, A2, A3, A4, A6] (Table 7, p. 14).
- C8: Planning respects imposed motion constraints at some cost against unconstrained planning: final position error changes by -0.03 to +0.36 and yaw by +0.20 to +0.61 [A1, A2, A3, A5] (Table 3, Sec. 4.4, p. 7).
- C9: Adding unlabelled Ego4D video improves prediction slightly on the unseen Go Stanford (LPIPS 0.658 to 0.652) and SCAND (0.403 to 0.398) but worsens it on RECON (0.295 to 0.368), HuRoN (0.250 to 0.377) and TartanDrive (0.414 to 0.430) [A1] (Table 4, Table 5, p. 8, p. 13).
- C10: In unfamiliar environments the model gradually loses context and drifts towards training-like content, and it struggles with moving things such as pedestrians [A1] (Fig. 10, Sec. 5, p. 8).
- C11: Simulating one trajectory takes 30.3 s on an RTX 6000 Ada, 14.7 s skipping every other step, 0.4 s with 6-step distillation; 4-bit quantisation to 0.1 s is an estimate, not run [A1] (Table 8, App. 8.2, p. 14).
- C12: Fine-tuning NWM for 2k steps on trajectories from the unseen environment slightly improves its prediction there (LPIPS 0.652 to 0.650) [A1] (Table 9, App. 8.2, p. 14).

## Implementation notes

- CEM starts with zero mean for lateral motion and yaw and variance 0.1; the forward mean and variance are set per dataset, e.g. (-0.1, 0.02) on RECON (source: App. 8.2, p. 14).
- Five samples per model for reported means and deviations (source: Sec. 4.1, p. 5).
- DIAMOND is run at 56x56 with an upsampler to 224x224 and a linear embedding for continuous actions (source: Sec. 4.1, p. 5).
- Distillation uses https://github.com/hao-ai-lab/FastVideo (source: App. 8.2, footnote 3, p. 14).

## Limitations / open questions

- Authors: mode collapse out of distribution, weak temporal dynamics, 3-DoF actions only (Sec. 5, p. 8).
- Internal inconsistency: the introduction says CDiT needs 4x fewer FLOPs than DiT; Sec. 4.2 says it performs better with under 2x FLOPs (C1) (p. 2, p. 6).
- Internal inconsistency: NoMaD's RECON ATE is 1.93 in Table 2 and 1.95 in Table 7 (p. 7, p. 14).
- Internal inconsistency: Table 7's caption says NWM improves every metric over NoMaD and GNM, and HuRoN ATE shows otherwise (C6) (p. 14).
- Internal inconsistency: Sec. 4.5 says unlabelled data helps by all metrics; it does on Go Stanford but hurts the known RECON (p. 8).
- Open question: no closed-loop run on a robot, so ATE against recorded paths is the only navigation evidence.

## Related

- related [[alonso2024diffusion]]: DIAMOND is the diffusion world-model baseline (C4, C5).
- related [[zhou2025dinowm]]: also plans to goal images with CEM, on frozen features with no pixel decoding.
- related [[assran2025vjepa]]: action-conditioned prediction in a latent space for robot planning, without diffusion.
- related [[nvidia2025cosmos]]: larger diffusion video world models with action and camera post-training.
- related [[gao2025adaworld]]: also plans to goal images with a learned world model, on Procgen games.
- related [[wang2026audiovisual]]: AV-CDiT starts from this model, adds audio and uses it as the visual baseline.
- related (our setting), untested: ranking a policy's action sequences with a learned simulator could be
  tried on games, but we have the exact emulator, and 0.4 s per trajectory is far beyond 60 Hz.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

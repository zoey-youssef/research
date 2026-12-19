---
id: sobal2025rewardfree
title: "Learning from Reward-Free Offline Data: A Case for Planning with Latent Dynamics Models"
authors: [Vlad Sobal, Wancong Zhang, Kyunghyun Cho, Randall Balestriero, Tim G. J. Rudner, Yann LeCun]
year: 2025
venue: NeurIPS 2025
url: https://arxiv.org/abs/2502.14819
arxiv: 2502.14819
doi: 10.52202/085713-1465
pdf_sha256: 5491927bbbc966953cfa17ff24e1208349c8e344921aa0dad2363b16d8456ccf
tags: [world-model, jepa, latent-prediction, planning, mpc, offline, reward-free, goal-conditioned, generalization]
area: model-based-rl
area2: offline-in-context-rl
status: read
read: 2026-12-19
---

# Learning from Reward-Free Offline Data: A Case for Planning with Latent Dynamics Models

## TL;DR

On offline, reward-free navigation data, compares five model-free methods with PLDM: a JEPA latent
dynamics model planned over with MPPI. PLDM generalises best to unseen maze layouts and new tasks;
GCIQL and HILP stitch trajectories better, and all do well when data is plentiful and good.

## Problem

Learning goal reaching and other tasks from offline trajectories without rewards: it was unclear
how goal-conditioned or zero-shot offline RL compares with planning in a learned model as data
quality, quantity, trajectory length and environment variety change (Sec. 1, pp. 1-2).

## Method

### Setup

- Deterministic MDP; data are state-action sequences with no rewards; at test time the agent gets a
  goal observation, or a changed planning cost (Sec. 3.1, p. 3).
- Two-Rooms: 64x64 two-channel top-down images, 2D displacement actions; default 3M transitions,
  episodes of 91 steps (Sec. 4.1, p. 6). Diverse PointMaze: RGB 64x64 maze view plus velocity, 2D
  accelerations, 1M transitions over 5 to 40 layouts (Sec. 4.8, p. 9, App. C.2, p. 18). Ant-U-Maze:
  29D state, 8D action, 5M transitions from a directional expert with noise (App. C.3, p. 19).

### Architecture and sizes

- PLDM: encoder h(s) and latent predictor f(z, a) applied recursively, optionally an ensemble of K
  predictors (Eq. 1, Eq. 2, p. 4).
- Two-Rooms: Impala-small encoder (1.43M parameters) and 2-layer GRU of width 512 (0.79M), K=5
  (App. D.1.3, p. 20, Table 13, p. 28).
- PointMaze: convolutional encoder and predictor on a spatial latent, 53,666 parameters, K=1
  (App. D.1.4, pp. 20-21, Table 15, p. 29). Ant: MLPs, 3-layer predictor, K=5 (App. D.1.5, p. 21).
- Baselines: GCIQL, HIQL, HILP, CRL, GCBC (Sec. 3.2, p. 4).

### Objective

- Sum over predictors and the horizon of the squared distance between predicted and encoded latents
  (Eq. 3, p. 5), plus VICReg-style variance (over time) and covariance terms, a temporal smoothness
  term and an inverse dynamics term, each with its own weight (App. D.1.1, pp. 19-20).
- Planning cost: distance from predicted latents to the goal's latent over the horizon, plus
  ensemble-variance penalty (Eq. 4-7, p. 5).

### Training and compute

- Adam with cosine schedule, batch 64 to 128, prediction horizon 16; learning rate and loss weights
  tuned per environment and per dataset (App. J.2, pp. 28-29).
- Planner: MPPI with 500 samples, replanning every step by default (every 4 steps for PointMaze)
  (Sec. 3.3, p. 5, App. D.1.4, p. 21, Table 13, p. 28).
- One V100 per run, up to a day; the authors estimate 500 to 2000 GPU days in total (App. K, p. 30).

### Design choices

- No reconstruction; predict latents. Ablated against reconstruction, DreamerV3 and TD-MPC2 (C10).
- Variance and covariance terms against collapse (C11); ensemble uncertainty penalty (C12).
- Replanning interval trades compute for success (C13).

## Assumptions

- A1: Transition dynamics are deterministic (Sec. 3.1, p. 3).
- A2: Environments are navigation tasks (point mass or ant); no manipulation (App. L, p. 30).
- A3: Environments are fully observable (App. L, p. 30).
- A4: The task is given as a goal state, or as a cost on distance to a given state (Sec. 3.1, Sec. 4.6, p. 3, pp. 7-8).
- A5: The offline data holds the actions taken, with no rewards (Sec. 3.1, p. 3).
- A6: Hyperparameters are tuned per environment and dataset for the methods compared (App. J, pp. 25-29).
- A7: Test-time compute for sampling-based planning is available (App. F, App. L, p. 22, p. 30).
- A8: Unseen layouts come from the same generator as the training ones (4x4 grids), and dynamics are unchanged (App. C.2, p. 18).

## Claims

- C1: With 3M good-quality Two-Rooms transitions, success is high for all methods: HILP 100, GCIQL 98.0, PLDM 97.8, HIQL 96.4, CRL 89.3, GCBC 86.0 (3 seeds) [A1, A2, A3, A4, A5, A6, A7] (Table 2, Sec. 4.2, pp. 5-6).
- C2: As Two-Rooms data shrinks to a few thousand transitions, PLDM and GCIQL keep the highest success (near 80%, which for PLDM depends on the planning penalty, C12); HILP needs the most data [A1, A2, A3, A4, A5, A6, A7] (Fig. 4, Sec. 4.3, p. 6).
- C3: With episodes cut from 91 to 16 steps at 3M transitions, GCIQL and HILP stay high and PLDM stays well above the other goal-conditioned model-free methods, which degrade [A1, A2, A3, A4, A5, A6, A7] (Fig. 4, Sec. 4.4, pp. 6-7).
- C4: When no training trajectory crosses the door, success is HILP 100, GCIQL 99.6, PLDM 34.4, HIQL 26.3, CRL 14.7, GCBC 8.4 [A1, A2, A3, A4, A5, A6, A7] (Table 2, Sec. 4.4, p. 5, p. 7).
- C5: On mixes dominated by random-policy trajectories, HILP, GCIQL and PLDM outperform CRL, GCBC and HIQL [A1, A2, A3, A4, A5, A6, A7] (Fig. 4, Sec. 4.5, p. 7).
- C6: In a chaser-avoidance task solved by inverting the planning objective with the model trained on optimal data, PLDM evades better than HILP with its skill direction inverted; success for both falls toward zero as the chaser gets faster [A1, A2, A3, A4, A5, A7] (Fig. 5, Sec. 4.6, pp. 7-8).
- C7: In Ant-U-Maze, PLDM and HILP reach about 97-100% with training trajectories of 25 to 100 steps, and HIQL about 49% at 25 and about 100% from 50 (read off the figure), where CRL, GCBC and GCIQL mostly fail (10 trials each) [A1, A2, A3, A4, A5, A6, A7] (Fig. 6, Sec. 4.7, p. 8).
- C8: On held-out PointMaze layouts, PLDM succeeds at close to 100% even trained on 5 layouts, well above the model-free methods at 5 to 40 training layouts, and it degrades least as test layouts move away from the training ones [A1, A2, A3, A4, A5, A6, A7, A8] (Fig. 2, Sec. 4.8, p. 3, p. 9).
- C9: On a single fixed maze layout every method reaches 0.97 to 1.00 [A1, A2, A3, A4, A5, A6] (Table 4, App. C.2.3, p. 19).
- C10: On good-quality Two-Rooms data, planning with reconstruction-trained models does poorly (DreamerV3 adapted 24.0, a reconstruction variant of PLDM 26.2, against PLDM 97.4), and TD-MPC2 without reward prediction collapses to 0 (35.0 with inverse dynamics added, one seed); the authors note the DreamerV3 adaptation is outside its design [A1, A2, A3, A4, A5] (Table 6, App. G, pp. 23-24).
- C11: Removing the variance term drops success from 98.0 to 13.4 (Two-Rooms) and 98.7 to 11.4 (PointMaze), removing covariance to 29.2 and 7.8; removing temporal smoothness gives 71.0 and 95.6, removing inverse dynamics 98.0 and 75.5 [A1, A2, A3, A4, A6] (App. D.1.2, p. 20).
- C12: Removing the ensemble-variance planning penalty changes Two-Rooms results by under about 10 points except at about 5K transitions, where success is about 43% without it and 81% with it (read off the figure), and Ant-U-Maze success falls far below the roughly 100% with it [A1, A2, A3, A7] (Fig. 9, App. E, p. 22).
- C13: In Two-Rooms, replanning every 4 steps cuts PLDM's time per 200-step episode from 16.0 s to 4.8 s (GCIQL 3.6 s, HIQL 4.0 s) at 0.95 of the success; every 32 steps gives 2.2 s at 0.62 [A1, A2, A3, A7] (Table 5, App. F, pp. 22-23).
- C14: Welch tests find PLDM better than CRL, GCBC and HIQL throughout, and better than GCIQL and HILP on the maze-layout sweeps, but not better than GCIQL in the pooled sequence-length, random-data and dataset-size sweeps, nor than HILP in the first two [A1, A2, A3, A6] (Table 7, Table 8, App. H, pp. 24-25).

## Implementation notes

- Planner: MPPI noise 5, temperature 0.005 (Two-Rooms) or 0.0025; uncertainty weight 0.0001 and discount 0.9 in Two-Rooms, 1 and 0.9 in Ant (source: Table 13, Table 15, Table 17, pp. 28-29).
- Two-Rooms loss weights vary by dataset, e.g. variance 4.0, covariance 6.9, smoothness 0.75 at the default setting; inverse dynamics weight 0 (source: Table 13, Table 14, p. 28).
- PointMaze appends velocity as constant feature planes instead of stacking frames; action repeat 4 (source: App. C.2, App. D.1.4, pp. 18-21).
- Layer normalisation on encoder and predictor outputs in Two-Rooms (source: App. D.1.3, p. 20).
- Code: https://github.com/vladisai/PLDM, commit not recorded (source: App. A, p. 17).

## Limitations / open questions

- Authors: navigation only, no partial observability; PLDM is about 4x slower at inference (App. L, p. 30).
- Internal inconsistency: Sec. 4.7 says HIQL reaches 100% with short Ant-U-Maze trajectories; Fig. 6 shows about 49% at length 25 (p. 8).
- Internal inconsistency: the abstract calls PLDM's stitching comparable to leading model-free methods; with no crossing trajectories it scores 34.4 against HILP's 100 and GCIQL's 99.6 (C4) (p. 1, p. 5).
- Internal inconsistency: Table 2 reports 3 seeds, App. H speaks of 5 (p. 5, p. 24).
- Internal inconsistency: the Ant model's listed total (1,080,615) is not the sum of its encoder (9,120) and predictor (1,072,007) counts (App. D.1.5, p. 21).
- Open question: the model-free baselines got grid searches and PLDM got per-dataset loss weights; how much each method's ranking depends on tuning effort is not measured.
- Open question: none of the environments has stochastic or independently moving elements except the chaser at test time.

## Related

- related [[hansen2024tdmpc2]]: TD-MPC2 stripped of reward prediction is a baseline and collapses here (C10).
- related [[hafner2024mastering]]: DreamerV3 adapted to reward-free planning is a baseline (C10).
- related [[assran2025vjepa]]: also plans to image goals in a JEPA latent, on a frozen pretrained encoder rather than one learned with the dynamics.
- related [[gao2025adaworld]]: also plans to goal images with a learned world model, on Procgen game scenes (its C12).
- related (our setting), untested: a reward-free latent model learned from recorded play could be tried
  for goal reaching; our games have discrete buttons, many independently moving objects and score as the
  target, none of which the paper tests.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

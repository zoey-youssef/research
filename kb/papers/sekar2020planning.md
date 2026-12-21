---
id: sekar2020planning
title: Planning to Explore via Self-Supervised World Models
authors: [Ramanan Sekar, Oleh Rybkin, Kostas Daniilidis, Pieter Abbeel, Danijar Hafner, Deepak Pathak]
year: 2020
venue: ICML 2020
url: https://arxiv.org/abs/2005.05960
arxiv: 2005.05960
doi:
pdf_sha256: 7f039730e17e0483531d3633cfdb80a2604af175173424fb8d589ea9b7e57ff5
tags: [intrinsic-motivation, world-model, disagreement, reward-free, dreamer]
area: exploration
area2: model-based-rl
status: read
read: 2026-12-21
---

# Planning to Explore via Self-Supervised World Models

<!-- Read: arXiv v2 (30 Jun 2020). Venue from the arXiv comment ("Accepted at ICML 2020") and the
PDF's first-page footer (Proceedings of Machine Learning Research vol. 119, 2020). -->

## TL;DR

Plan2Explore explores reward-free by training a Dreamer policy, in a learned latent world model, to
maximise the disagreement of an ensemble of one-step predictors. The model is then reused for
downstream tasks on 20 DM Control tasks from pixels: zero-shot average 563.6 against 694.8 for Dreamer.

## Problem

Task-specific RL is sample-inefficient, and curiosity methods are retrospective: they reward novelty
after the agent has reached a state, and their policies are model-free, so they need many samples to
adapt to a new task (Sec. 1, pp. 1-2). The paper wants a reward-free explorer that seeks future
novelty and leaves a reusable world model (Sec. 1, p. 2).

## Method

### Setup

- Two phases: task-agnostic exploration with no reward (Alg. 1), then adaptation to a downstream
  task given as a reward function, zero-shot or few-shot (Alg. 2, p. 3).
- DM Control Suite from 64x64x3 pixels only, episodes of 1000 steps, action repeat 2 (Sec. 4, p. 5;
  App., p. 11). Three seeds per experiment (Sec. 4, p. 5).

### Architecture and sizes

- World model: PlaNet's latent dynamics (CNN encoder, RSSM posterior and prior, reward predictor,
  image decoder), trained as a VAE by ELBO; Dreamer's actor and value in latent space (Sec. 2, p. 3).
- GRU hidden size raised to 400 and deterministic and stochastic latent parts to 60, applied to all
  baselines (Sec. 4, p. 5).
- Latent disagreement: an ensemble of 5 one-step predictors, 2-hidden-layer MLPs on the RNN state and
  action, predicting the 1024-d encoder features (Sec. 4, p. 5; App., p. 11).

### Objective

- Intrinsic reward = variance over the ensemble's predicted means,
  D(s_t, a_t) = Var{μ(w_k, s_t, a_t)} (Eq. 4, p. 4), argued to approximate the expected information
  gain I(h_{t+1}; w | s_t, a_t) when the ensemble's predictive variances are fixed (Eq. 5-10,
  pp. 4-5). The reward is scaled by 10 000 for the final policy, with no reward normalisation
  (App., p. 11).
- The exploration policy maximises the expected sum of this reward over imagined latent rollouts,
  with gradients propagated through the model (Fig. 2, p. 2; Alg. 1, p. 3).

### Training and compute

- Exploration phase: 3.5M environment steps for zero-shot (Table 1, p. 12), 1M for few-shot followed by
  150K task steps (Table 2, p. 12); the paper counts environment steps, which are twice the agent steps
  because of action repeat 2. Hardware and wall-clock time are not stated in the text read.
- Task adaptation: Dreamer in imagination on the frozen model; for zero-shot no new environment
  data, the stored data is labelled with the task reward and a reward predictor is trained (Alg. 2,
  p. 3; Sec. 5.1, p. 6).

### Design choices

- Planning in imagination rather than retrospective novelty: a one-step "Retrospective Disagreement"
  agent is worse (C5).
- Ensemble disagreement over single-model prediction error (C6); ensemble members trained on the
  encoder features, chosen over 3 other variants predicting the deterministic, stochastic or combined
  RSSM states (App., p. 11).

## Assumptions

- A1: Tasks are DM Control Suite continuous-control tasks from 64x64 RGB images, 1000-step episodes,
  action repeat 2 (Sec. 4, p. 5).
- A2: The downstream task's reward function is available at adaptation time, to label stored data
  and train a reward predictor; "zero-shot" means no new environment interaction, not no reward
  (Alg. 2, p. 3, Sec. 5.1, p. 6).
- A3: Exploration is long: 1M to 3.5M environment steps (1000 to 3500 episodes) reward-free
  (Table 1, Table 2, p. 12).
- A4: All methods share the Dreamer base agent with identical model sizes and hyperparameters
  (Sec. 4, p. 5).
- A5: Environment stochasticity that the ensemble could mistake for novelty is not tested: the paper's
  argument is that disagreement falls to zero as the one-step models converge to the mean (reader's
  inference, Sec. 1, p. 2).
- A6: The new tasks come from the same environment as the exploration (new reward functions for the
  same Cheetah body), not a new environment (Sec. 5.3, p. 7).
- A7: Three seeds, standard deviation shown (Sec. 4, p. 5).

## Claims

- C1: Zero-shot, from pixels, after 3.5M reward-free environment steps, the task average over the 20
  DMC tasks is 563.58 for Plan2Explore, 489.26 for Curiosity (Pathak et al. 2017, adapted to the
  model-based setting), 342.11 for random exploration, and 694.77 for supervised Dreamer trained with
  3.5M task-specific steps; Plan2Explore has the highest score of the no-reward agents on 10 of 20
  tasks (Curiosity 6, Random 4); MAX and Retrospective were run on 8 tasks only [A1, A2, A3, A4, A7]
  (Table 1, p. 12, Fig. 3, p. 5).
- C2: Zero-shot, random exploration is the best unsupervised agent on 4 tasks: Cartpole Balance
  (963.40 against 950.97), Finger Spin (676.5 against 655.4), Finger Turn Easy (495.21 against
  401.64) and Finger Turn Hard (464.01 against 270.83); Plan2Explore is far below Dreamer on
  Quadruped Walk (182.87 against 921.25) and Reacher Hard (66.76 against 438.34) [A1, A2, A3, A4]
  (Table 1, p. 12).
- C3: Few-shot, after 1M reward-free steps plus 150K task-specific steps on 8 tasks, the task
  average is 643.73 for Plan2Explore against 700.27 for Dreamer (1.15M task steps), 537.95
  Curiosity, 155.23 Random, 210.46 MAX and 258.78 Retrospective; Plan2Explore is best of the
  unsupervised agents on 6 of 8 tasks and ahead of Dreamer on Hopper Hop (307.16 against 163.32)
  [A1, A2, A3, A4, A7] (Table 2, p. 12, Fig. 4, p. 6).
- C4: In Cheetah, a Dreamer agent trained on the run-forward task fails to solve run backward, flip
  forward and flip backward zero-shot (about the level of random exploration), while Plan2Explore
  does well on all of them; the authors take it as evidence that its model is global [A1, A2, A4, A6]
  (Sec. 5.3, p. 7, Fig. 5, p. 7).
- C5: Planning to maximise expected future novelty beats the one-step Retrospective Disagreement
  agent in both zero-shot and few-shot settings; Retrospective was run on the 8 tasks of Fig. 3 and
  Fig. 4 only, with 3 seeds [A1, A2, A4, A7] (Sec. 5.4, pp. 7-8, Fig. 3, p. 5,
  Fig. 4, p. 6).
- C6: The disagreement reward is argued to approximate expected information gain and to fall to
  zero on stochastic inputs once the ensemble members converge to the mean prediction; the paper
  gives this as derivation and intuition and runs no experiment with a noise source [A5] (Sec. 1,
  p. 2, Sec. 3.2, pp. 4-5).
- C7: The exploration policy is optimised entirely in imagined latent rollouts of the world model,
  so planning to explore adds no environment interaction beyond the data collection itself [A4]
  (Sec. 1, p. 2, Alg. 1, p. 3).

## Implementation notes

- Dreamer's original hyperparameters, except hidden GRU 400 and latent parts 60 (source: Sec. 4, p. 5).
- Ensemble: 5 MLPs with 2 hidden layers on [RNN state, action], target the 1024-d encoder features
  (source: App., p. 11).
- Reward scaled by 10 000, no reward normalisation (source: App., p. 11).
- Curiosity baseline uses the full RSSM loss as the intrinsic reward, which the authors found best, and
  which needs ground-truth data and a separate reward predictor to use in imagination (source:
  App., p. 11).
- Curves smoothed over the last 20 points (5 for Fig. 5) (source: App., p. 11).
- Reported performance is the mode of the actor without action noise, averaged over the last 20
  episodes (source: Table 1, p. 12).

## Limitations / open questions

- The paper's discussion states no limitations (Sec. 7, p. 8). Its MAX baseline was adapted by the
  authors to image observations (Sec. 4, p. 5).
- Zero-shot average stays below the supervised oracle (563.58 against 694.77) although the abstract says it
  "almost matches" it (Abstract, p. 1, Table 1, p. 12).
- Open question: all tasks are DM Control continuous control with dense, smooth physics; whether
  ensemble disagreement still explores in a game with discrete actions, hard resets and many small
  moving objects is not tested.
- Open question: no noisy-TV experiment, so C6 is untested here (see
  [[burda2019largescale#C10]] for the failure of prediction-error curiosity).
- The paper relies on the ground-truth reward function at adaptation time (A2), so it doesn't
  remove the need to define a reward per task.

## Related

- uses [[pathak2017curiosity]]: ICM-style Curiosity is the main unsupervised baseline, adapted to Dreamer's
  model-based setting (Sec. 4, p. 5; App., p. 11).
- related [[burda2019largescale]]: cited in Sec. 6, p. 8 among the prediction-error curiosity approaches;
  the retrospective-novelty criticism that this paper tries to fix is made in Sec. 1, p. 2, with Pathak
  et al. 2017 as the example (its "Burda et al., 2018" there is RND, reference list, p. 9).
- related [[hafner2022spectrum]]: runs Plan2Explore without reward on Crafter, where it beats random on
  some achievements and trails it on others (Wake Up, Collect Sapling, Place Plant)
  ([[hafner2022spectrum#C3]]).
- related [[hafner2022director]]: uses Plan2Explore as a baseline on Visual Pin Pad, where it gets
  little reward with five pads and none with six ([[hafner2022director#C2]]).
- related [[hafner2024mastering]]: DreamerV3 is a later version of the Dreamer agent that Plan2Explore is
  built on (this paper uses the original Dreamer, Sec. 2, p. 3).
- related (our setting, untested): Plan2Explore removes the need for rewards during exploration but
  not for a reward function at adaptation (A2); in a shmup that function would be the per-game
  reward we want to avoid, or the single procedure's outcome terms (reader's note). It needs
  1M-3.5M environment steps of reward-free play (A3) and its tests are continuous-control tasks
  with no game-over (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

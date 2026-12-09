---
id: salimans2018learning
title: "Learning Montezuma's Revenge from a Single Demonstration"
authors: [Tim Salimans, Richard Chen]
year: 2018
venue: NeurIPS 2018 Deep RL Workshop
url: https://arxiv.org/abs/1812.03381
arxiv: 1812.03381
doi:
pdf_sha256: 87e1134a528da3ab6c5598e357a2755c29fb590f3545f75fe2c2ae0accd0f147
tags: [demonstration, reset-curriculum, montezuma, sparse-reward, ppo]
area: exploration
area2: imitation-from-video
status: read
read: 2026-12-09
---

# Learning Montezuma's Revenge from a Single Demonstration

## TL;DR

Starts RL episodes from states of one demonstration, moving the start back from its end towards
its beginning as the agent succeeds. Cuts a toy task from exponential to quadratic run time and
reaches 74,500 on Montezuma's Revenge with PPO, at 128 GPUs for 2 weeks.

## Problem

Model-free RL needs random actions to hit a reward; when the first reward needs a precise
sequence of N actions the chance falls like exp(-N) (Sec. 1, p. 1). In Montezuma's Revenge uniform
random actions earn the first key reward about once in half a million steps (Sec. 1, p. 1).
Imitation-learning approaches need several, high-quality demonstrations and copy the demonstrator
rather than maximise the score (Sec. 1, p. 2; Sec. 3.2, p. 5).

## Method

### Setup

- Input: one recorded demonstration, a sequence of (state, action, reward, next state, done)
  tuples, and an environment that can be reset to any state of it (Sec. 2, p. 2; Alg. 1, p. 3).
- Output: an RNN policy trained with an off-the-shelf RL method (PPO in the experiments) on the
  game score, not on matching the demonstration (Sec. 2, p. 2; Sec. 4.2, p. 7).
- The demonstration is one tool-assisted human play of Montezuma's Revenge, score 71,500, about
  15 minutes; the tool let the authors reverse game time and fix mistakes (Sec. 4.2, p. 6).

### Architecture and sizes

- M parallel rollout workers share one RNN policy and send batches to a central optimizer, which
  runs the RL update and owns the central reset point τ (Sec. 2, p. 2; Alg. 1-2, p. 3).
- Each episode starts at a local point τ* sampled uniformly from {τ-D, ..., τ}. To warm up the
  RNN state, the worker first replays K demonstration steps up to τ* (copying the demonstration's
  actions, rewards and dones); the policy acts from τ* on (Alg. 1, p. 3).
- The replayed warm-up steps are masked out of the training data (`m_i = FALSE`) so they give no
  gradient (Sec. 2, p. 2; Alg. 1, p. 3).
- At episode end a worker counts a success when its return from τ* is at least the
  demonstration's return from τ*. The optimizer moves τ back by Δ when the fraction of successful
  episodes is at least ρ; training ends when τ reaches 0 (Alg. 1 line 23, Alg. 2, p. 3).
- Montezuma's Revenge network: grayscale 105×80 input; a 2D conv (7×5 kernel, stride 2×2, 64
  channels) followed by 4 3D convolutions with spatial kernels 5×5, 5×5, 5×5, 5×3, time kernel 2
  and time stride 2^l at layer l, channels doubled at every layer (Wavenet-style causal time
  convolutions). The authors call it much larger than usual Atari networks and say a large
  network was necessary to beat the long demonstration (Sec. 4.2, p. 6).
- Toy task: blind cliff walk of N states, tabular policy, 2 actions, reward only at the last state
  (Sec. 4.1, p. 5; Fig. 2, p. 5).

### Objective

- The RL method's own objective on the environment reward; no imitation loss and no KL or other
  pull towards the demonstrator's actions (Sec. 2, p. 2; Sec. 3.2, p. 5).

### Training and compute

- Montezuma: PPO, ρ = 20%, 128 GPUs with 8 workers each (M = 1024 workers), about 50 billion
  frames, 2 weeks (Sec. 4.2, pp. 6-7).
- Cliff walk: a standard policy gradient optimizer, geometric mean over 20 seeds, steps to solve
  with 95% probability (Fig. 3, p. 6).

### Design choices

- Gradually moving the start back, rather than resetting to demonstration states without a
  curriculum, is what the authors say makes the demonstration useful (C5; Sec. 3.1, p. 4).
- The reset point is adjusted dynamically from the success rate, not by a schedule fixed per
  task (C5; Sec. 3.1, p. 4).
- Interpreting it as dynamic programming: each stage must learn only the next short stretch, so a
  sequence of N actions takes time quadratic in N (C1; Sec. 2, p. 2).
- The local start window {τ-D..τ} is for diversity (Sec. 2, p. 2).

## Assumptions

- A1: The environment can be reset to any state of the demonstration, so start states can be
  chosen along it (Sec. 3.2, p. 5, Sec. 2, p. 2).
- A2: The game is deterministic, and its score is the training reward; evaluation noise is small
  and not standardized across papers (Sec. 4.2, p. 7).
- A3: One successful demonstration, stored with its states, rewards and dones, is available and
  runs from the start of the task to its end (Sec. 2, p. 2, Alg. 1, p. 3, Sec. 4.1, p. 6).
- A4: In the cliff walk the policy is tabular and cannot generalize across states (Sec. 4.1, p. 5).
- A5: The entropy bonus, learning rate and reward scaling are tuned per game, and the policy
  network is large (Sec. 4.2, p. 6, p. 8).

## Claims

- C1: On the blind cliff walk, a standard policy-gradient optimizer needs steps that grow
  exponentially in the problem size N from the initial state (fit 6.0·2^N) and quadratically from
  demonstration states chosen by the algorithm (fit 47·N²), for N up to 18, geometric mean over 20
  seeds, until the policy solves it with 95% probability [A1, A3, A4] (Fig. 3, p. 6, Sec. 4.1, p. 6).
- C2: On Montezuma's Revenge the trained agent reaches a final score of 74,500, above the
  demonstration's 71,500 and above every method in the paper's Table 1 (best listed: 41,098), with
  sampling from a low-entropy trained policy [A1, A2, A3, A5] (Sec. 4.2, Table 1, p. 7).
- C3: The agent exceeds the demonstration by collecting more diamonds and by using a key that
  re-appears after some time, a game feature the authors did not know of [A1, A2, A3] (Sec. 4.2,
  p. 7).
- C4: The trained policy is not very robust to noise: with sticky actions (repeat probability
  0.25) it scores 10,000 on average, with random actions at probability 0.01 (4 frameskipped steps)
  8,400 on average; starts with 0-30 random no-ops did not significantly hurt, with most rollouts
  at least matching the demonstration's final score [A1, A2, A5] (Sec. 4.2, p. 7).
- C5: Moving the start point gradually back through the demonstration was "vitally important": the
  authors report that resetting to demonstration states without that curriculum gave no benefit
  ("vitally important for deriving any benefit"), and that adjusting the start dynamically was crucial against a predefined per-task
  schedule on hard tasks. No numbers are shown for either comparison [A1, A3] (Sec. 3.1, p. 4).
- C6: Reaching the reported score took 128 GPUs for 2 weeks, so the reliability of the algorithm
  across runs was not measured [] (Sec. 4.2, p. 7).
- C7: The method worked well on Montezuma's Revenge and much less well on some other Atari games
  (Gravitar, Pitfall), where the authors found no hyperparameters that trained the full curriculum
  [A1, A3, A5] (Sec. 4.2, pp. 7-8).
- C8: The agent often cannot reproduce the exact state from later in the demonstration when it
  starts earlier, because it plays at a different frameskip than the recording and its actions are
  random, so it has to generalize between similar states [A1, A2, A3] (Sec. 4.2, p. 7).

## Implementation notes

- Values not given: D, K, L, Δ, learning rate, entropy coefficient, reward scaling, PPO epochs and
  batch sizes (source: assumption).
- The warm-up replay reuses the demonstration's recorded dones and rewards, and its transitions
  are masked out of the loss (source: Alg. 1, p. 3).
- A success compares the return from τ* with the demonstration's return from the same τ*, not
  with its total score (source: Alg. 1 line 23, p. 3).
- Frameskip of the agent differs from that of the demonstration recording (source: Sec. 4.2, p. 7).
- The authors say they open-sourced the tool used to record the demonstration, without a URL in
  the paper (source: Sec. 4.2, p. 6).
- Batches are collected asynchronously by M workers that fetch the latest policy and τ before each
  batch (source: Alg. 1, p. 3).

## Limitations / open questions

- No systematic study of reliability across runs, because one run cost 128 GPUs for 2 weeks
  (Sec. 4.2, p. 7).
- Scores in Montezuma's Revenge are not comparable across papers: the game is deterministic and
  each method adds its own action noise (Sec. 4.2, p. 7).
- Fails to generalize at human level; policies are brittle to noise (Sec. 4.2, p. 7).
- Hyperparameter-sensitive: entropy bonus, learning rate and reward scaling needed careful tuning
  (Sec. 4.2, p. 8).
- Open question: Table 1 compares scores under different noise protocols and different amounts of
  game frames, so it shows a ranking only loosely.
- Open question: how many demonstration states the curriculum actually needs, and the effect of
  D, K and Δ, which are not ablated.

## Related

- uses [[schulman2017proximal]]: PPO is the RL method trained on the curriculum (Sec. 4.2, p. 7).
- related [[hester2018demonstrations]]: DQfD (4,739.6 in Table 1) is an imitation-plus-RL baseline on Montezuma's Revenge.
- related [[aytar2018youtube]]: imitation from a YouTube video (41,098 in Table 1), the previous best the paper compares against.
- related [[ecoffet2021return]]: Go-Explore also returns to stored states and later reports far higher Montezuma scores ([[ecoffet2021return#C6]]).
## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

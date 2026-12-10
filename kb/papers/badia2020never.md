---
id: badia2020never
title: "Never Give Up: Learning Directed Exploration Strategies"
authors: [Adrià Puigdomènech Badia, Pablo Sprechmann, Alex Vitvitskyi, Daniel Guo, Bilal Piot, Steven Kapturowski, Olivier Tieleman, Martín Arjovsky, Alexander Pritzel, Andew Bolt, Charles Blundell]
year: 2020
venue: ICLR 2020 conference
url: https://arxiv.org/abs/2002.06038
arxiv: 2002.06038
doi:
pdf_sha256: 15066bee4a8e268eb7841a6f9e983e51b96d52113eaa8626c9c9b09ab5e1b730
tags: [exploration, intrinsic-motivation, episodic-memory, atari, distributed-rl]
area: exploration
area2:
status: read
read: 2026-12-10
---

# Never Give Up: Learning Directed Exploration Strategies

## TL;DR

NGU multiplies a within-episode kNN novelty over learned "controllable" embeddings by a slow RND
factor and trains 32 reward mixtures on one R2D2 network. The authors report the first score above
zero on Pitfall! without demonstrations, at 35 B frames per run.

## Problem

Intrinsic rewards that fade once a state is familiar leave the agent without a reason to revisit
useful states, and without novelty an agent falls back to undirected exploration. Exploration
bonuses also get mixed into the policy being optimised, so the final policy is never purely
exploitative (Sec. 1, p. 2; Sec. 3, p. 5).

## Method

### Setup

- Atari (full 57 games, with the six hard-exploration games reported separately) under the R2D2
  protocol, 3 seeds, 35 B frames, same data consumption as R2D2 (Sec. 4.2, p. 6; Table 5, p. 19).
- Atari preprocessing: grayscale, 4 action repeats, no frame stacking, no sticky actions, up to 30
  random no-ops, full action set, 30-minute episode cap (Table 8, p. 22).
- A controlled gridworld, Random Disco Maze (21x21, wall colours resampled every step), with no
  extrinsic reward (Sec. 4.1, p. 6).

### Architecture and sizes

- Reward is r = r_e + beta * r_i, with r_i = r_episodic * min(max(alpha, 1), L), L = 5 (Eq. 1, p. 3).
- Episodic novelty: an embedding network f (a Siamese net trained by inverse dynamics, predicting
  the action between two consecutive frames) gives a "controllable state"; the episodic memory M
  holds the embeddings of the current episode, emptied at each episode start; reward is
  1 / sqrt(sum of kernel similarities to the k nearest neighbours + c), with an inverse kernel
  (Eq. 2-3, p. 4). k = 10, c = 0.001, memory capacity 30,000 (ring buffer) (Table 6, p. 21).
- Life-long novelty: alpha = 1 + (err - mean) / std of an RND predictor's error (p. 4).
- Agent: R2D2 (dueling, LSTM core of 512, conv torso 32/64/64 channels) with a universal value
  function Q(x, a, beta_i) over N = 32 mixtures; the input also gets the one-hot beta_i,
  previous action, and previous intrinsic and extrinsic rewards (Sec. 3, p. 5; Fig. 17, p. 26).
- beta_i runs from 0 (exploitative) to beta = 0.3 along a sigmoid-spaced schedule, with discounts
  gamma_i from 0.997 down to 0.99, log-spaced (App. A, pp. 14-15).

### Objective

- Transformed Retrace double Q-learning loss (App. E, pp. 19-20); one Q-network learns all
  mixtures; action prediction loss and RND loss use the last 5 frames of each replayed sequence
  (App. A, p. 14).

### Training and compute

- 256 actors (each about 260 environment steps per second), one GPU learner doing about 5
  updates per second on batches of 64 sequences of length 80; 35 B frames per run (App. A,
  p. 14; Table 5, p. 19). The paper says runs take "several days" of wall-clock time (Sec. 5, p. 10).
- Time cost of the episodic bonus is O(M * N) in memory size and frames; space is constant (App.
  A.2, p. 15).
- Hyperparameters were chosen by a grid on 8 games with 3 seeds (App. F.1, p. 21).

### Design choices

- Episodic plus life-long novelty, versus RND alone (R2D2+RND) or one policy NGU(N=1): C3, C4, C5.
- Learned controllable states versus random projections: C1.
- A family of N policies with shared weights, versus N = 1: C5, C6.
- Memory reset per episode, or per small "meta-episode" of several episodes: C10.

## Assumptions

- A1: Pixel Atari with random no-ops but no sticky actions, full action set, 4 action repeats, a
  single frame (no stacking), no zero discount on life loss and a 30-minute episode cap
  (Table 8, p. 22); that makes the dynamics close to deterministic (reader's inference).
- A2: A massively parallel setting: 256 actors, 35 B frames per run and a replay buffer of 5e6
  sequences (Table 5, p. 19, Table 6, p. 21).
- A3: The inverse-dynamics embedding captures what matters for novelty; in an environment where
  the consequences of actions take more than two consecutive steps to show, it may not be the
  right signal (Sec. 5, p. 10).
- A4: The exploitative and exploratory policies are similar enough to share one parameterisation;
  this can fail where they are almost adversarial (Surround, Ice Hockey) (Sec. 5, p. 10).
- A5: beta is matched to the scale of the extrinsic reward; environments with very different
  extrinsic scales may need a different beta (Sec. 5, p. 10).
- A6: Hyperparameters were selected on a set of 8 games and then fixed for all 57 (Sec. 4.2, p.
  7, App. F.1, p. 21).
- A7: Episodes are long enough that an episodic memory matters but short enough to fit its
  30,000-entry ring buffer (reader's inference, Table 6, p. 21).
- A8: The episodic memory is empty at the beginning of every episode (or of a meta-episode of a
  few episodes in App. I.2) (Sec. 2, p. 3, App. I.2, p. 27).
- A9: Random Disco Maze: a fully observable 21x21 maze with five random wall colours resampled at
  every step, no extrinsic reward, and the episode ends when the agent steps into a wall (Sec. 4.1, p. 6).

## Claims

- C1: In Random Disco Maze (no extrinsic reward, wall colours resampled every step), an agent
  whose embedding is trained by the action-prediction (inverse dynamics) loss explores most
  maze positions with a depth-first-like strategy, while a fixed random projection and a
  baseline RND explore few [A3, A9] (Sec. 4.1, Fig. 2, p. 6).
- C2: NGU(N=32) scores 14.1k, 10.4k, 8.4k, 100.0k, 4.9k, 1.7k on Gravitar, Montezuma's Revenge,
  Pitfall!, Private Eye, Solaris and Venture; the best of the earlier baselines (R2D2, DQN+PixelCNN,
  DQN+CTS, RND, PPO+CoEx) is 15.7k, 11.6k, 0.0, 11k, 5.5k, 2.0k [A1, A2, A6] (Table 1, p. 8).
- C3: NGU is, per the authors, the first algorithm to get a positive score on Pitfall! with no
  demonstrations, hand-crafted features or state manipulation: NGU(N=32) 8.4k and NGU(N=1)-RND
  15.2k with a large spread (±9.4k), against R2D2(Retrace) at -3.5 [A1, A2] (Abstract, Table 1, p.
  8, Sec. 5, p. 9).
- C4: In Fig. 3's ablations on 8 games, removing RND is harmful on hard-exploration games (on
  average, lower human-normalised score than the full agent), removing the extrinsic reward is
  worst there, and beta = 0.3 is best on average over the hard-exploration games of Fig. 3 (beta = 0.2 and 0.5
  are worse there), but on Gravitar, Solaris and Venture beta = 0.2 scores higher (6.4k on Solaris,
  2.3k on Venture, 14.2k on Gravitar against 4.9k, 1.7k, 14.1k) and beta = 0.5 scores higher on Solaris
  and Venture (5.5k, 2.0k); on the 5 dense-reward games every change except dropping r_e has little
  effect, error bars overlapping [A1, A2, A5, A6] (Sec. 4.2, Fig. 3, p. 7, Table 4, p. 18).
- C5: Using more mixtures helps hard-exploration games on average (N = 2 and N = 8 have lower mean
  human-normalised score than N = 16 or 32 on the 3 hard games of Table 3), and sharing data
  across mixtures (CMR = 0.5) slightly hurts them, which the authors read as the benefit coming
  from shared weights rather than shared data; CMR = 0.5 scores best on Montezuma's Revenge (12.0k
  against 10.4k) [A1, A4] (Sec. 4.2, p. 7, App. C.1, pp. 17-18, Table 3).
- C6: On Pitfall! and Beam Rider the exploitative policy (beta_0 = 0) outscores the exploratory
  one (beta_31 = 0.3), and the authors say the exploitative policy benefits from the exploratory
  one's learning on Pitfall!, while on Montezuma's Revenge the exploratory policy does better than
  the exploitative one; the authors tie this to the need for very long credit assignment
  [A1, A4] (Sec. 4.2, p. 9, Fig. 6, p. 10).
- C7: NGU(N=1) fails catastrophically on some dense-reward games (Pong -9.4±2.6 against 21.0 for
  R2D2), because the intrinsic reward can be misaligned with the goal and there is no purely
  exploitative mode; NGU(N=32) recovers Pong (19.6±0.1) but stays below R2D2 on Breakout (532.8 vs
  837.7) and Beam Rider (68.7k vs 188.2k) [A1, A4] (Sec. 4.2, Table 2, pp. 8-9, App. B, p. 16).
- C8: Over all 57 Atari games NGU reaches a median human-normalised score of 1354.4% (text),
  against 95% for the Nature DQN, 191.8% for IMPALA, 1920.6% for R2D2 and 1451.8% for R2D2 with
  Retrace; it is above human level on 51 of 57 games [A1, A2, A6] (Sec. 4.2, p. 9).
- C9: Costs: 256 actors and 35 B frames per run (R2D2 baselines the same; DQN+PixelCNN and
  DQN+CTS use 150 M and 1 actor, RND 16 B or 2 B and PPO+CoEx 2 B, both with 1024 actors), "several days" of wall-clock time, with a
  single GPU learner at about 5 updates per second [A2] (Table 5, p. 19, App. A, p. 14, Sec. 5, p. 10).
- C10: With hand-crafted controllable states (position, room, level, keys from RAM) and a
  meta-episode memory that is reset only after a few episodes, NGU(N=1) with long-term novelty and
  extrinsic reward reaches close to 15,000 average return on Montezuma's Revenge, with 25 rooms per
  episode on average; three of five seeds reach the second level and one the third level with about
  50 rooms; with no extrinsic reward the agent still explores more than 20 rooms [A1, A2, A8]
  (App. I.2, pp. 27-28).
- C11: In Montezuma's Revenge a linear probe on the learned controllable state predicts the
  player's (x, y) position with an error of the order of 12 units (under 10% of the range) and the
  room id with error slightly above 20% (chance 96%) [A1] (App. I.1, pp. 26-27).
- C12: On Pitfall! NGU(N=32) learns an exploratory policy that explores about 46 rooms per episode,
  crossing 14 rooms before the first extrinsic reward, and RND makes it less data-efficient there,
  while RND helps greatly on Montezuma's Revenge; the authors give aliased rooms, a timer in the
  observation and agents interacting with danger as hypotheses [A1, A2, A6] (Sec. 4.2, p. 8, Fig. 5, p. 9).
- C13: In the meta-episode setting with the number of keys in the hand-crafted state, at the end of
  training the first episode after wiping the memory scores 14,660±196 and the third 34,040±9,835,
  with more than 30 rooms on average and consistently reaching the second level; with learned
  controllable states the agent doesn't pick different key-door combinations across episodes
  [A1, A2, A8] (App. I.2, p. 28).

## Implementation notes

- Embedding memory is pre-allocated and acts as a ring buffer when an episode exceeds 30,000
  steps (source: App. A.2, p. 15; Table 6, p. 21).
- The distance moving average d_m^2 normalises kernel distances; the cluster distance xi = 0.008 is
  subtracted from every normalised distance (floored at 0), and the reward is 0 above max similarity s_m = 8 (source:
  Alg. 1, p. 16; Table 6, p. 21).
- Replay: sequences of 80 steps overlapping by 40, never crossing episode boundaries, stored with
  beta_i and the initial recurrent state; prioritised, priority exponent 0.9, capacity 5e6 (source:
  App. A, p. 14; Table 6, p. 21).
- Actor j uses beta_h with h = j mod (N - 1) and epsilon-greedy; Table 6 lists evaluation and target epsilon
  0.01 and no separate actor epsilon (source: App. A, p. 14; Table 6, p. 21).
- Disco Maze uses a smaller setup: memory 5000, kernel epsilon 0.01, beta 0.5, 16 and 32 filters
  (source: Table 7, p. 22).

## Limitations / open questions

- Very high sample complexity: several days of wall-clock time on 256 actors (Sec. 5, p. 10).
- Controllable states from inverse dynamics may not be the right signal where effects take more
  than two steps (Sec. 5, p. 10).
- The shared parameterisation can be limiting when the two kinds of policy are almost
  adversarial (Sec. 5, p. 10); beta depends on the scale of extrinsic reward (Sec. 5, p. 10).
- The shared representations still interfere a little with the exploitative policy (Breakout, Beam
  Rider), which the authors hypothesise non-shared representations would fix (Sec. 4.2, p. 9).
- Internal inconsistencies: the abstract says a median human-normalised score of 1344.0% and
  Sec. 4.2 says 1354.4% (p. 1, p. 9); the kernel epsilon is 1e-3 in the text (Eq. 3, p. 4) and
  0.0001 in Table 6 (p. 21); the replay priority exponent is 1.0 in App. A (p. 14)
  and 0.9 in Table 6 (p. 21); Disco Maze's beta is 0.3 in Sec. 4.1 (p. 6) and 0.5 in Table 7 (p. 22).
- Open question: all evidence is on Atari at 35 B frames; whether the episodic bonus helps at the
  sample budgets of a single-machine PPO run is not tested.
- Open question: the hard-exploration scores have large standard errors (Pitfall! 8.4k±4.5k with
  3 seeds), so the ranking of NGU(N=1)-RND against NGU(N=32) on that game is not settled.

## Related

- uses [[kapturowski2019recurrent]]: the agent is R2D2 with a recurrent state, prioritised sequence replay and a universal value function on top.
- uses [[burda2019exploration]]: RND provides the slow life-long modulator.
- related [[ecoffet2021return]]: the paper's meta-episode analysis cites Go-Explore's detachment problem and gets diverse routes from an episodic memory instead.
- related [[badia2020agent57]]: the follow-up that adds a meta-controller over the same family of exploration policies.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

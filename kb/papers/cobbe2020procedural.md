---
id: cobbe2020procedural
title: Leveraging Procedural Generation to Benchmark Reinforcement Learning
authors: [Karl Cobbe, Christopher Hesse, Jacob Hilton, John Schulman]
year: 2020
venue: ICML 2020 (arXiv v2 read)
url: https://arxiv.org/abs/1912.01588
arxiv: 1912.01588
doi:
pdf_sha256: f69f8a1e657fcf2afbe7b2e6fed121f1a3f067660044dda1c2a7f03a4bbaf521
tags: [procgen, benchmark, generalization, procedural-generation, ppo, rainbow, visual-rl, evaluation-protocol]
area: generalization
area2: rl-algorithms
status: read
read: 2026-12-08
---

# Leveraging Procedural Generation to Benchmark Reinforcement Learning

## TL;DR

Procgen is 16 procedurally generated games with train/test level splits for sample efficiency and
generalization. PPO overfits small level sets and needs up to 10,000 levels to close the gap; fixed
level sequences give agents that learn almost nothing general; wider IMPALA CNNs help both.

## Problem

Studies had shown agents overfitting even large training sets, and the Arcade Learning Environment
puts little weight on generalization: agents keep meeting near-identical states. Earlier
generalization studies covered too few environments to support general conclusions (Sec. 1, p. 1).

## Method

### Setup

- 16 games (CoinRun, StarPilot, CaveFlyer, Dodgeball, FruitBot, Chaser, Miner, Jumper, Leaper, Maze,
  BigFish, Heist, Climber, Plunder, Ninja, BossFight). Procedural generation controls level layout,
  assets, entity locations and spawn times; state transitions are deterministic (Chaser's enemy AI
  draws pseudorandomly from the level seed) (Sec. 2, p. 2, App. A, pp. 10-12).
- Shared spaces: 64×64×3 RGB observations, 15 discrete actions (some games have no-ops). More than
  99% of levels are believed solvable; not guaranteed (Sec. 2.1, p. 2).
- Two distribution modes, easy and hard; hard is the default for reported results. Difficulty is a
  property of the level distribution; single levels vary widely (Sec. 2.1, p. 2).
- Variants: 8 games have a hand-picked hard-exploration level seed (single level, no generalization
  measured); 6 games have a memory mode (larger world, pruning logic removed or observation cropped to
  a patch around the agent) (App. B, pp. 12-13).
- Protocols: sample efficiency trains and tests on the full level distribution. Generalization trains
  on a finite level set (500 for hard, 200 recommended for easy) and tests on the full distribution,
  described elsewhere as held-out or unseen levels (Sec. 2.2, pp. 2-3, Sec. 3.3, p. 5).
- Aggregate score: mean over games of (R − R_min)/(R_max − R_min), per-game constants in a table
  (Sec. 2.2, p. 3, App. C, p. 13).

### Architecture and sizes

- Default agent: PPO with the IMPALA convolutional network, no frame stack, no LSTM (Sec. 2.3, p. 3,
  Table 1, p. 14).
- Model-size study: IMPALA-CNN with channels ×1, ×2, ×4 (parameters grow about k²) and the Nature-CNN
  of Mnih et al. (Sec. 4, p. 5). Parameter counts: not stated.
- Rainbow uses the IMPALA network, 64 parallel environments per replay buffer, gradients averaged over
  8 workers (Sec. 5, p. 6).

### Objective

- PPO's and Rainbow's objectives; the paper adds no loss of its own. Reward normalisation for PPO, no
  reward clipping for Rainbow (App. D, p. 14).

### Training and compute

- PPO hard / easy: 200M / 25M timesteps, 4 / 1 workers × 64 environments, 256-step rollouts, 3 epochs,
  8 minibatches, γ 0.999, λ 0.95, entropy 0.01, clip 0.2, Adam, lr 5e-4 (Table 1, p. 14).
- Rainbow (hard only): 200M timesteps, γ 0.99, lr 2.5e-4, 8 workers × 64 environments, 64 environment
  steps per update per worker, batch 512 per worker, distributional range [0, R_max] (−5 minimum for
  FruitBot) (Table 2, p. 14).
- One game: about 24 GPU-hours and 60 CPU-hours for 200M steps of PPO (hard); about 3 GPU-hours for
  25M steps (easy). Environments run at thousands of steps per second on one CPU core, rendering
  included (Sec. 2.1-2.2, pp. 2-3). GPU model: not stated.

### Design choices

- IMPALA over Nature-CNN as the default: smaller networks often fail to train on diverse levels (C6).
- No frame stack: it changes performance little (C9).
- 500 training levels for the hard benchmark: near where generalization starts to take effect
  (Sec. 3.3, p. 5, C3).
- Mean, not median, of normalised scores: a better signal, and games were designed to be of similar
  difficulty so a few can't dominate (Sec. 2.2, p. 3).
- Rainbow changed from its defaults, which learned nothing useful: 8-worker gradient averaging, then
  16× larger batch and 16× less frequent updates with 4× the learning rate for wall-clock (Sec. 5, p. 6).

## Assumptions

- A1: Procgen's 16 two-dimensional games: 64×64 RGB observations, 15 discrete actions, deterministic
  transitions, train and test levels drawn from the same game's generator (Sec. 2, p. 2).
- A2: Hard distribution mode (Sec. 2.1, p. 2).
- A3: PPO with the authors' hyperparameters, 200M timesteps per game (Sec. 2.2, p. 2, Table 1, p. 14).
- A4: IMPALA-CNN encoder (×1 unless the claim varies it), no frame stack or recurrence (Sec. 2.3,
  p. 3).
- A5: Easy distribution mode (Sec. 3.2, p. 4).
- A6: Rainbow as adapted by the authors for Procgen (Sec. 5, p. 6, Table 2, p. 14).
- A7: Across network sizes only the learning rate changes: IMPALA-CNN with channels ×k uses the ×1 rate
  times 1/√k and Nature-CNN uses the ×1 rate (Sec. 4, p. 5).

## Claims

- C1: PPO overfits small training sets strongly in almost all of the 16 games; closing the train-test
  gap needs as many as 10,000 levels (training sets of 100 to 100,000 levels, 4 seeds) [A1, A2, A3, A4]
  (Sec. 3.1, p. 4, Fig. 2, p. 3).
- C2: In many games, past a threshold, training performance rises as the training set grows, the
  reverse of the usual supervised trend; the paper attributes this to an implicit curriculum across
  levels [A1, A2, A3, A4] (Sec. 3.1, p. 4, Fig. 2, p. 3).
- C3: With 500 training levels most games show much overfitting (3 seeds); where the gap is small it is
  only because train and test performance are both poor [A1, A2, A3, A4] (Sec. 3.3, p. 5,
  Fig. 4, p. 5).
- C4: Aggregated over games, PPO with 500 training levels ends near 0.52 mean normalised score on train
  and 0.28 on test (values read from the chart; 3 seeds) [A1, A2, A3, A4] (Fig. 4, p. 5).
- C5: Trained on a fixed sequence of levels (restarting at level 1 after a failure), agents become
  competent on the first several levels in most games, rarely pass the 20th, and on randomised level
  sequences have learned almost nothing (4 seeds) [A1, A3, A4, A5] (Sec. 3.2, p. 4, Fig. 3, p. 4).
- C6: Wider IMPALA-CNNs significantly improve both sample efficiency and generalization, fairly
  consistently, some games benefiting more; Nature-CNN almost completely fails to train (3 seeds)
  [A1, A2, A3, A7]
  (Sec. 4, p. 5, Fig. 5, p. 6).
- C7: Final mean normalised score on the full distribution is about 0.13 (Nature-CNN), 0.75 (×1), 0.81
  (×2), 0.85 (×4); test score after 500 training levels about 0.0, 0.28, 0.42, 0.50, with train about
  0.17, 0.52, 0.68, 0.77 (values read from the chart) [A1, A2, A3, A7] (Fig. 5, p. 6).
- C8: Trained and tested on the full distribution, PPO performs much more consistently than the
  adapted Rainbow, which still improves significantly on it in several games (3 seeds)
  [A1, A2, A3, A4, A6] (Sec. 5, p. 6, Fig. 6, p. 7).
- C9: A frame stack of 4, or an LSTM, performs fairly comparably to the single-frame CNN baseline;
  the LSTM is better on Jumper and notably unstable on Leaper and Ninja [A1, A2, A3]
  (App. H, p. 18, Fig. 11, p. 18).
- C10: Training on one hand-picked hard level in each of 8 games, a random agent is extraordinarily
  unlikely to see reward and the baseline PPO gets mean return 0 in all 8 after 200M steps
  [A1, A2, A3, A4] (App. B.1, p. 12).
- C11: Procgen's default games need little to no memory: non-recurrent policies reach about the same
  performance as recurrent ones [A1, A2, A3] (App. B.2, p. 13).

## Implementation notes

- Per-game R_min / R_max in hard mode (source: App. C, p. 13): CoinRun 5/10, StarPilot 1.5/35,
  CaveFlyer 2/13.4, Dodgeball 1.5/19, FruitBot −0.5/27.2, Chaser 0.5/14.2, Miner 1.5/20, Jumper 1/10,
  Leaper 1.5/10, Maze 4/10, BigFish 0/40, Heist 2/10, Climber 1/12.6, Plunder 3/30, Ninja 2/10,
  BossFight 0.5/13.
- Per-game R_min / R_max in easy mode, same order (source: App. C, p. 13): 5/10, 2.5/64, 3.5/12,
  1.5/19, −1.5/32.4, 0.5/13, 1.5/13, 3/10, 3/10, 5/10, 1/40, 3.5/10, 2/12.6, 4.5/30, 3.5/10, 0.5/13.
- R_min is the score of a policy trained with masked-out observations; R_max is the theoretical or
  practical maximum, estimated from generated levels (CaveFlyer, Chaser, Climber), or for StarPilot and
  FruitBot PPO's score after 8 billion steps at 8× batch (source: App. C, p. 13).
- For wider IMPALA networks, scale the learning rate by 1/√k (source: Sec. 4, p. 5).
- The CoinRun here no longer paints velocity into the observation, so it is much harder than the earlier
  release (source: App. A.1, p. 10).
- Code: https://github.com/openai/procgen, training code
  https://github.com/openai/train-procgen (source: Sec. 1, p. 1, App. B.1, p. 12).
- Easy mode needs about 8× fewer resources than hard (source: Sec. 2.1, p. 2).
- How many test episodes or levels each test point averages over is not stated (source: assumption
  that it is the running episodic return on a separate full-distribution environment).

## Limitations / open questions

- Hyperparameters are shared across games, and only the learning rate is varied across network sizes
  (Sec. 4, p. 5).
- The paper cannot diagnose the instability behind Rainbow's low scores on some games (Sec. 5,
  p. 6).
- Only 3 or 4 seeds, with results given as curves; no final per-game or aggregate table (reader's
  reading of Fig. 2-6, pp. 3-7).
- Internal wording difference: the test set is "the full distribution of levels" (Sec. 2.2, p. 3,
  Fig. 13, p. 19) and also "held out" or "unseen" levels (Sec. 3.1, p. 4, Sec. 3.3, p. 5). Open
  question: whether training seeds are excluded from test sampling.
- Open question: test levels come from the same generator as training levels, so the benchmark measures
  generalization to new samples of one distribution, not to a shifted one (reader's observation).
- The easy-mode results with 200 training levels are curves only, with no aggregate and no discussion
  (Fig. 13, p. 19).

## Related

- uses [[schulman2017proximal]]: PPO is the default agent.
- uses [[espeholt2018impala]]: IMPALA's convolutional network is the default encoder.
- uses [[mnih2015human]]: the Nature-CNN is the small network in the model-size study.
- related [[kirk2023survey]]: survey of zero-shot generalisation that covers Procgen's protocol.
- related [[raileanu2021automatic]]: a later augmentation method evaluated on the easy mode with 200
  training levels.
- related [[agarwal2021deep]]: re-analyses Procgen comparisons and their score normalisation.
- related [[jiang2023importance]]: a later study of how train and test returns relate across PPO-based
  methods on these games.
- related [[mediratta2024generalization]]: Procgen generalization for offline learners, with online PPO
  as the reference.
- related [[hafner2024mastering]]: reports hard-mode Procgen with unlimited levels at 50M frames, a
  shorter budget than the 200M here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

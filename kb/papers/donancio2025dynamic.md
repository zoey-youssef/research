---
id: donancio2025dynamic
title: "Dynamic Learning Rate for Deep Reinforcement Learning: A Bandit Approach"
authors: [Henrique Donâncio, Antoine Barrier, Leah F. South, Florence Forbes]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2410.12598
arxiv: 2410.12598
doi:
pdf_sha256: 5b6c880c02e5c7ddf6954fb355917e81f63072ddb06c81c7e1a5a2a01f21730a
tags: [learning-rate-schedule, bandit, dqn, iqn, ppo, atari, mujoco]
area: training-tuning
area2: rl-algorithms
status: read
read: 2026-12-24
---

# Dynamic Learning Rate for Deep Reinforcement Learning: A Bandit Approach

## TL;DR

LRRL picks the learning rate from a small set with a bandit fed by recent return. On a few Atari and
MuJoCo tasks it is competitive with, sometimes better than, the best fixed rate and decay schedules;
it tends to choose high rates early and low ones later.

## Problem

The best learning rate changes during RL training, and decay schedules that depend only on the step
count can adjust too early or late when progress plateaus or regresses (Sec. 1, pp. 1-2).

## Method

### Setup

- Arms are candidate learning rates; the bandit is updated every κ environment interactions (κ = 1
  episode in RL) and the chosen rate is used for the network updates until the next choice (Sec. 3.1,
  Alg. 1, pp. 3-4).

### Architecture and sizes

- DQN and IQN from Dopamine (network widths 32, 64, 64), PPO from TorchRL (64, 64) (Sec. 4,
  Table 2, Table 3, p. 5, p. 21).

### Objective

- Bandit (Exp3 with time decay δ): the feedback is the average reward per environment interaction
  since the last choice (Alg. 1, p. 4), minus the mean of the past j such feedbacks; arm weights and
  softmax probabilities follow Eq. 3 and Eq. 4 (Sec. 3.2, p. 4). δ = 0.9, j = 5, step size α = 0.2
  (App. C.1, App. E, pp. 18-20).

### Training and compute

- Atari: 6 games (3 more for some studies), 100 iterations of 250,000 environment steps, sticky
  actions 0.25, γ 0.99, mini-batch 32, update every 4 steps, V100; 5 seeds (Sec. 4, Table 2, p. 5,
  p. 21). Adam β1 0.9, β2 0.999, ε 1.5e-4 (DQN), 3.125e-4 (IQN) (Table 2, p. 21).
- MuJoCo: 5 tasks, PPO, 1M frames, 10 seeds, γ 0.99, GAE 0.95, 10 epochs, mini-batch 64, clip 0.2,
  entropy 0 (Sec. 4.3, Table 3, p. 7, p. 21).

### Design choices

Learning rates and schedules used (Sec. 4.1, Sec. 4.2, App. E, pp. 5-6, pp. 19-20):

| Experiment | Rates |
|---|---|
| Atari DQN fixed and LRRL | 1.5625e-5, 3.125e-5, 6.25e-5, 1.25e-4, 2.5e-4 and three-rate subsets |
| Atari DQN schedulers | η0 e^(−dn) with η0 = 6.25e-5 and d = 1, 2 or 3 × 1e-7 |
| Atari IQN | 2.5e-5, 5e-5, 1e-4 |
| MuJoCo PPO | arms 1.2e-4, 1.8e-4, 2.5e-4; AdamRel and initial rate 3e-4 |

- A time-decayed adversarial bandit (Exp3) rather than a stochastic one (MOSS) (C8).
- Return improvement, not the training loss, as feedback, since the RL loss tracks performance poorly
  (App. C.2, p. 18).

## Assumptions

- A1: Off-policy value-based agents (DQN or IQN) with replay, on sticky-action Atari at about 25M
  environment steps (Sec. 4, Table 2, p. 5, p. 21).
- A2: PPO on MuJoCo state-based continuous control at 1M frames (Sec. 4.3, p. 7).
- A3: The candidate set contains rates that work on the task (Sec. 4.1, p. 5).
- A4: Episodes end often enough for their return to be a timely signal (reader's inference, Sec. 4.2,
  p. 6).

## Claims

- C1: LRRL over 3 to 5 rates stays competitive with the best single fixed rate of DQN on six Atari
  games, even with failing rates in the set; the ranking of candidate sets varies by game
  [A1, A3, A4] (Sec. 4.1, Fig. 1, p. 5).
- C2: With DQN and Adam at fixed rates, too large a rate often ends lower (2.5e-4 and, on several games,
  1.25e-4) and small ones learn more slowly; the best rate differs between games [A1]
  (App. B.1, Fig. 7, p. 14).
- C3: In most games LRRL picks higher rates early and lower ones later, resembling a decay that
  nobody fixed in advance [A1, A3, A4] (Sec. 4.1, Fig. 2, pp. 5-6).
- C4: Constant 6.25e-5 is generally slightly weaker than the best exponential decay scheduler from the
  same initial rate, by maximum average return [A1] (Sec. 4.2, Fig. 3, Fig. 4, pp. 6-7).
- C5: LRRL choosing among three decay schedules gains clearly on two of six games (Breakout,
  Seaquest) and is competitive on the others [A1, A3, A4] (Sec. 4.2, Fig. 3, pp. 6-7).
- C6: How often the bandit updates (κ = 1, 5, 10 episodes) has a task-dependent effect; κ = 1 is a
  robust choice [A1, A3, A4] (Sec. 4.2, Fig. 4, pp. 6-7).
- C7: In PPO on MuJoCo, LRRL gets higher returns than AdamRel and cyclical rates on two of five tasks,
  and stronger or comparable ones than cyclical rates on most [A2, A3, A4]
  (Sec. 4.3, Fig. 5, pp. 7-8).
- C8: Exp3 performs better overall than the stochastic bandit MOSS, and the step size α is the most
  sensitive setting [A1, A3, A4] (App. B.2, App. C.1, Fig. 8, pp. 14-15, p. 18).
- C9: With DQN on three more games, LRRL with Adam is strongest overall; with RMSProp plus Nesterov
  momentum it starts faster but converges more slowly and is worse than the baseline on two of three
  [A1, A3, A4] (App. B.3, Fig. 9, pp. 14-16).
- C10: With IQN, LRRL improves on or matches fixed rates on three Atari games; fixed 1e-4 stalls on
  two of them [A1, A3, A4] (App. B.4, Fig. 10, pp. 15-16).
- C11: With SGD on non-convex test functions, LRRL combines rates or settles on the best one, and at
  its best ρ reaches the minimum in fewer steps than cyclical rates on all four functions tabled []
  (Sec. 4.4, Table 1, p. 8, p. 17).

## Implementation notes

- Read off Fig. 7 at iteration 100, the best fixed DQN rate is 3.125e-5 on Asteroids, 1.5625e-5 on
  Breakout, 6.25e-5 on Seaquest and Video Pinball; 6.25e-5 and 3.125e-5 about tie on Qbert, and
  three rates on Beam Rider (source: Fig. 7, p. 14, read by eye).
- Read off Fig. 3 and Fig. 4, the best scheduler's maximum average return exceeds constant 6.25e-5's
  by about 1 to 10% on Asteroids, Beam Rider, Qbert and Video Pinball (source: Fig. 3, Fig. 4, p. 7,
  read by eye).
- "Iterations" of 250,000 steps follow Dopamine; whether a step is an agent step or a frame is not
  stated (source: assumption).
- The decay counter n is described as policy updates, i.e. bandit rounds (one per episode). If it
  counted episodes, about 10,000 of them would decay the rate by only about 0.3%; if it counted
  gradient steps (about 6M), d = 1e-7 would end near 0.54 and d = 3e-7 near 0.15 of η0
  (source: Sec. 4.2, p. 6; the arithmetic is the reader's).
- The "Hand-tuned Scheduler" curve of Fig. 5 is not defined; probably TorchRL's default linear decay
  (source: assumption).

## Limitations / open questions

- LRRL needs a predefined candidate set, and there are no theoretical guarantees (Sec. 5, App. C.4,
  p. 9, p. 18).
- Results are figures only, with no final scores in tables; bands are half a standard deviation
  (Sec. 4, p. 5).
- On Qbert LRRL over schedulers learns much more slowly than each scheduler alone and ends below them
  (Fig. 3, p. 7).
- The footnote says AdamRel runs without decay, so Fig. 5 is no clean constant-against-decay test of
  Adam (Sec. 4.3, p. 7).
- Open question: how the learned schedule behaves in runs of hundreds of millions of steps; nothing
  here goes past about 25M.

## Related

- related [[andrychowicz2021matters]]: its C27 measures linear decay in on-policy MuJoCo PPO; this paper
  cites it for decay helping a little.
- uses [[kingma2015adam]]: Adam is the optimiser in most experiments.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

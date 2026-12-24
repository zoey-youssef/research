---
id: lyle2024normalization
title: Normalization and effective learning rates in reinforcement learning
authors: [Clare Lyle, Zeyu Zheng, Khimya Khetarpal, James Martens, Hado van Hasselt, Razvan Pascanu, Will Dabney]
year: 2024
venue: NeurIPS 2024
url: https://arxiv.org/abs/2407.01800
arxiv: 2407.01800
doi: 10.52202/079017-3378
pdf_sha256: 278a00c9ed034223763503ffc1c057aba9cbb8b3ea406b12a621ffe2aa9d630b
tags: [layer-norm, effective-learning-rate, learning-rate-schedule, plasticity, rainbow, atari]
area: training-tuning
area2: rl-algorithms
status: read
read: 2026-12-24
---

# Normalization and effective learning rates in reinforcement learning

## TL;DR

With normalisation, weight-norm growth is a hidden learning-rate decay. Normalize-and-Project (NaP)
holds norms fixed, so the schedule is explicit; Rainbow on Atari then needs a linear decay to do well.
Ending it halfway beats a constant effective rate; its interval overlaps plain LayerNorm's.

## Problem

Normalisation makes the preceding weights scale-invariant, so the effective step size falls as their
norm grows. The paper asks what this implicit schedule does in continual learning and deep RL
(Sec. 1, Sec. 2.2, pp. 2-3).

## Method

### Setup

- Toy experiments on CIFAR-10 (random labels, coupled twin networks), supervised vision and language
  benchmarks, and Rainbow on 57 Atari games plus a sequential 10-game variant (Sec. 4, Sec. 5,
  pp. 6-9).

### Architecture and sizes

- NaP inserts layer normalisation before every nonlinearity and periodically rescales each layer's
  weights to their initial norm; bias terms are removed (Alg. 1, Sec. 3.3, pp. 5-6). Scale and offset
  parameters can be projected jointly, decayed towards 1 and 0, or left free (Sec. 3.3, App. D, p. 6,
  p. 25).
- Toy network: two pairs of convolutions (32, 64 channels) and a 512-unit layer; language: 400M
  parameter transformer (App. B, pp. 19-20).

### Objective

- Each task's own loss; effective learning rate is η/‖θ‖² for gradient descent and η/‖θ‖ for
  normalised-gradient updates (Def. 1 in Sec. 2.2, p. 3).

### Training and compute

- Atari: DQN Zoo Rainbow defaults, 200M frames per game, 4 seeds (App. B.2, Fig. 5, p. 9, p. 19).
  Sequential: 10 games of 20M frames, twice, optimizer and cosine schedule restarted per game, 1000
  warmup steps, end value 1e-6 (Sec. 5.3, App. B.2, p. 9, p. 19).
- Continual classification: Adam at a constant 1e-4, 20M steps, 200 relabellings (Sec. 5.1,
  App. B.4, p. 8, p. 20).

### Design choices

Learning rates on Atari (Sec. 4.2, App. B.2, App. C.1, pp. 7, 19-20):

| Variant | Learning rate |
|---|---|
| Rainbow and Rainbow + LayerNorm | codebase default, constant |
| NaP unscheduled | constant effective rate at the default |
| NaP scheduled | linear from 6.25e-5 to 1e-6, ending at 100M frames of 200M |

- The global rate is rescaled, not per layer, since the two give close dynamics (C4).
- Weight projection every step or every 1000 steps (C11).

## Assumptions

- A1: The network has normalisation layers, so the preceding layers are scale-invariant and their
  norm sets the effective learning rate (Sec. 2.2, Sec. 3.2, pp. 3-4).
- A2: The optimiser is adaptive (Adam or RMSProp), so tiny gradients still give sizeable steps
  (Sec. 3.1, p. 4).
- A3: The agent is Rainbow, value-based with replay, on Atari at 200M frames (App. B.2, p. 19).
- A4: The learning problem is nonstationary with changing targets or tasks (Sec. 5.1, Sec. 5.3,
  pp. 8-9).
- A5: At every task change the optimizer state and the learning-rate schedule are reset, which the
  paper calls an idealized setup (Sec. 5.3, p. 9).

## Claims

- C1: Layer normalisation before a nonlinearity passes some gradient to saturated ReLU units, which
  Adam or RMSProp can use to revive them [A1, A2] (Prop. 1, Sec. 3.1, p. 4).
- C2: In normalised networks parameter-norm growth lowers the effective learning rate, so unbounded
  growth eventually slows learning [A1] (Sec. 3.2, pp. 4-5).
- C3: On repeatedly relabelled CIFAR-10, re-normalising the weights after each task keeps the
  performance of a fresh initialisation over hundreds of tasks [A1, A4] (Fig. 1, Sec. 3.2, pp. 4-5).
- C4: A norm-projected network with per-layer rates rescaled to its unprojected twin's effective rate
  has identical dynamics; a global rescaling is close and no rescaling leaves a gap [A1]
  (Sec. 4.1, Fig. 2, pp. 6-7).
- C5: Rainbow with NaP at a constant effective rate is often worse than with unconstrained
  parameters and in some games makes no progress [A1, A2, A3] (Sec. 4.2, Fig. 3, p. 7).
- C6: A linear decay from 6.25e-5 to 1e-6 ending halfway closes that gap and in several games clearly
  beats the implicit schedule, with a sharp gain near the end of the decay [A1, A2, A3]
  (Sec. 4.2, Fig. 3, p. 7).
- C7: Over 57 games NaP with the linear schedule outperforms Rainbow, Rainbow with LayerNorm and
  unscheduled NaP (IQM and median, 4 seeds) [A1, A2, A3] (Sec. 5.3, Fig. 5, p. 9).
- C8: Among linear decays of different length, faster ones give fast early progress and often a lower
  plateau, decay over the whole run starts slowly and picks up late, and ending halfway is the best
  balance of four; the authors conclude that decay over the whole run leaves too little time to use the
  low rate. The sweep covers every third game (19 panels), not all 57 [A1, A2, A3]
  (App. C.1, Fig. 6, pp. 20-21).
- C9: Changing where the decay ends often shifts the learning curve along the x-axis, suggesting that
  reaching a particular rate is needed for some aspects of a game [A1, A2, A3]
  (Sec. 4.2, p. 7).
- C10: In continual classification NaP improves nearly every plasticity method (ReDo excepted) and
  narrows the gaps between them [A1, A2, A4] (Sec. 5.1, Fig. 4, p. 8).
- C11: In Rainbow, projecting weights every 1000 steps or every step gives nearly identical results
  [A1, A3] (Sec. 3.3, p. 6).
- C12: In sequential Atari, NaP on the second visit to each game performs comparably to a fresh
  network and far better than Rainbow with or without LayerNorm [A1, A2, A3, A4, A5]
  (Sec. 5.3, Fig. 5, p. 9).
- C13: On stationary supervised benchmarks NaP matches the baseline (CIFAR-10 94.64 vs 94.65,
  ImageNet 77.26 vs 77.08, where LayerNorm alone reaches 77.45) and is slightly better on six language
  benchmarks [A1]
  (Sec. 5.2, Table 1, pp. 8-9).

## Implementation notes

- Read off Fig. 5 (IQM, 95% intervals): Rainbow about 2.3 (1.97 to 2.33), LayerNorm 2.7 (2.67 to
  2.83), unscheduled NaP 2.0 (1.93 to 2.27), scheduled NaP 2.9 (2.7 to 3.15)
  (source: Fig. 5, p. 9, read by eye).
- "Halfway" is 100M of 200M frames, about 25M agent steps at 4 frames each (source: Fig. 3, p. 7; the
  agent-step figure assumes the usual frame skip, assumption).
- Adam's epsilon is not stated beyond the DQN Zoo defaults (source: App. B.2, p. 19).
- Removing the offset parameters helps in several, though not all, Atari games (source: App. D, p. 25).

## Limitations / open questions

- RL results are Rainbow on Atari only; the statement that many PPO implementations decay the rate is
  background, not an experiment here (Sec. 4.2, p. 7).
- Inconsistency: the default rate is 6.25e-5 in Sec. 4.2 (p. 7) but 0.000625 in App. B.2 and C.1
  (pp. 19-20); the stated factor of 60 down to 1e-6 fits 6.25e-5.
- Inconsistency: Fig. 6's schedule panel starts the 25M and 50M decays near 1.55e-4 and the 100M and
  200M ones at 6.25e-5, so C8 compares schedules that differ in starting rate as well as length
  (Fig. 6, p. 21).
- Fig. 5's IQM and median panels look identical (p. 9).
- The interval of scheduled NaP overlaps plain LayerNorm's; the clear gaps in C7 are against Rainbow
  and unscheduled NaP (Fig. 5, p. 9, read by eye).
- Open question: C7's gain from the schedule is against a constant effective rate under NaP; no
  scheduled LayerNorm-only or plain Rainbow run separates the schedule from the projection.

## Related

- related [[andrychowicz2021matters]]: linear learning-rate decay in PPO at 1-2M steps, a small gain.
- related [[juliani2024plasticity]]: LayerNorm and weight-norm control against plasticity loss in PPO.
- related [[dohare2024plasticity]]: loss of plasticity with growing weights, in supervised learning
  and PPO.
- related [[donancio2025dynamic]]: a bandit that picks the learning rate from return, on DQN and IQN.
- related [[sokar2023dormant]]: ReDo, one of the plasticity methods compared under NaP.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

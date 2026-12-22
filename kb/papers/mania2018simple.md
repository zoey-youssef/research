---
id: mania2018simple
title: "Simple random search provides a competitive approach to reinforcement learning"
authors: [Horia Mania, Aurelia Guy, Benjamin Recht]
year: 2018
venue: arXiv preprint
url: https://arxiv.org/abs/1803.07055
arxiv: 1803.07055
doi:
pdf_sha256: de4aac6f93ac392ca601674949041c46a41ef5cc6557560e72e96b9d3e44ac36
tags: [random-search, linear-policy, mujoco, survival-bonus, reward-design, seeds]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-21
---

# Simple random search provides a competitive approach to reinforcement learning

## TL;DR

Random search over linear policies learns the MuJoCo locomotion tasks, often with fewer samples
than the methods compared but not everywhere. The Gym survival bonus was removed in training because
policies stood still.

## Problem

RL methods had grown complicated and fragile and were compared on few seeds; how simple can a
model-free method be on the continuous-control benchmarks (Sec. 1, pp. 1-2)?

## Method

### Setup

- OpenAI Gym v0.9.3 MuJoCo locomotion: Swimmer, Hopper, HalfCheetah, Walker2d, Ant, Humanoid,
  default rewards at evaluation, averaged over 100 rollouts (Sec. 4.2, p. 9).
- Also a 3-dimensional linear quadratic regulator with unknown, unstable dynamics (Sec. 4.3,
  pp. 15-16).

### Architecture and sizes

- A linear map from state to action, no neural network; V2 normalizes states by the running mean
  and standard deviation (C9) (Sec. 3, pp. 6-8, Alg. 2, p. 6).

### Objective

- Episode return, optimised in parameter space: try the weights plus and minus noise in N
  directions and step along the reward differences (C2) (Alg. 2, p. 6).

### Training and compute

- Grids over step size α, noise ν, directions N and top directions b per task, tuned on 3 seeds;
  Humanoid uses N 230 (App. A.2, Tables 8-9, p. 22).

### Design choices

- Augmented Random Search (ARS): scale the step by the standard deviation of the collected rewards
  (C2), normalize states (C9), and optionally use only the b best directions (C3) (Sec. 3, pp. 6-8).
- For Hopper, Walker2d, Ant and Humanoid, subtract the survival bonus from the reward during
  training; evaluate with it (C1) (Sec. 4.2, pp. 9-10).

## Assumptions

- A1: Whole rollouts can be collected in number, only their returns driving the update (Sec. 2,
  p. 5, Alg. 2, p. 6).
- A2: Low-dimensional state observations of continuous control tasks (reader's inference,
  Sec. 4.2, p. 9).
- A3: Deterministic policies, explored in parameter space (Sec. 2, p. 4).
- A4: Hyperparameters can be tuned per task (Sec. 4.2, p. 10).
- A5: Policies are static linear maps from state to action (Sec. 3, p. 6).
- A6: The survival bonus is constant per step and the episode ends on falling, which is what makes
  standing still pay (Sec. 4.2, p. 9).

## Claims

- C1: The Gym survival bonus (5 per step on Humanoid, so about 5,000 for standing still 1,000 steps)
  makes ARS find policies that stand still, likely local optima, because the bonus discourages
  exploring policies that fall early, which is needed to discover locomotion; the authors remove the
  bonus during training, and suggest it was meant for stochastic policies, which keep moving.
  Stated, with no numbers or curve for training with the bonus [A1, A2, A3, A5, A6] (Sec. 4.2, pp.
  9-10).
- C2: ARS V1 (step scaled by reward standard deviation) learns all tasks to their thresholds but
  Humanoid [A1, A2, A3, A4, A5] (Table 1, p. 10).
- C3: Keeping only the best directions helps: V2-t needs 24,000 episodes on Walker2d and 20,800 on
  Ant, against 89,600 and 60,533 for V2. Not everywhere: no gain on Swimmer (427 and 427) or
  Humanoid (142,600 both). With b = N allowed, tuned V2-t cannot do worse than V2 [A1, A2, A3, A4,
  A5] (Table 1, p. 10, Sec. 3.3, p. 8).
- C4: Episodes to threshold (3 seeds, others' numbers from their papers): ARS V2-t needs fewer than
  natural-gradient and TRPO on Swimmer, Hopper, HalfCheetah and Ant; TRPO needs fewer on Walker2d
  (14,250 against 24,000), and on Humanoid natural-gradient needs fewer (about 130,000, estimated
  from that paper's curves, against 142,600) [A1, A2, A3, A4, A5] (Table 1, p. 10).
- C5: ARS is not best at every budget: at 1M steps on Walker2d it scores 894 against PPO's about
  3,500; at 10M steps on HalfCheetah it scores 5,024 against SAC's about 11,500, SQL's 8,000 and
  DDPG's 6,500, and on Ant 2,072 against SAC's about 2,500 (others' numbers approximated from their
  papers' figures) [A1, A2, A3, A4, A5] (Table 2, p. 11, Table 3, p. 12).
- C6: Over 100 seeds with the tuned hyperparameters, ARS learns a good policy about 70% of the time
  on every task but Walker2d, where it does so 20% of the time [A1, A2, A3, A4, A5] (Sec. 4.2, p.
  13, Fig. 3, p. 13).
- C7: Over all hyperparameter settings tried, success rates look like those across seeds, while
  median performance drops only on Ant and Humanoid [A1, A2, A3, A5] (Sec. 4.2, p. 14, Fig. 4, p.
  14).
- C8: On Humanoid, ARS reaches reward 6,000 in a median 21 minutes on 48 CPUs; Evolution Strategies
  took 10 minutes on 1,440 CPUs, about 15 times the CPU time [A1, A2, A3, A4, A5] (Sec. 4.4, Table
  6, p. 17).
- C9: The authors could not train a linear policy for Humanoid without state normalization [A1, A2,
  A3, A4, A5] (Sec. 3.2, p. 8).
- C10: On the linear quadratic regulator, estimating the dynamics and solving the control problem is
  orders of magnitude more sample-efficient than ARS or LSPI; ARS also needs far more samples than
  LSPI to find a stabilizing controller, though LSPI needs an initial controller that stabilizes a
  discounted version of the problem. ARS does find nearly optimal solutions for this instance [A1,
  A5] (Abstract, Sec. 1, p. 3, Sec. 4.3, Fig. 5, p. 16).
- C11: ARS also wins much of the comparison: at 1M steps it beats PPO, A2C, CEM and TRPO on Swimmer,
  Hopper and HalfCheetah; at the larger budgets it beats SAC, DDPG, SQL and TRPO on Hopper and
  Walker2d; and it needs fewer steps than Evolution Strategies on all four tasks compared (others'
  numbers from their papers) [A1, A2, A3, A4, A5] (Table 2, p. 11, Table 3, p. 12, Table 4, p. 12).

## Implementation notes

- Workers share a table of noise and exchange indices instead of perturbations (source: Sec. 4.1,
  p. 9).
- Code: github.com/modestyachts/ARS, not opened (source: p. 2).

## Limitations / open questions

- Hyperparameters were picked on the 3 seeds that Tables 1-4 report (reader's observation,
  Sec. 4.2, p. 10).
- The authors say their own sample-efficiency numbers are flattered by tuning: adding V2-t improved
  them, and the tuning rollouts aren't counted (Sec. 5, p. 18).
- Table 5's maxima are over all settings and seeds, so they are not typical scores (Table 5, p. 15).
- The survival-bonus effect is reported in prose, without a table comparing with and without.
- Read: arXiv v1. NeurIPS 2018's paper list has a differently titled version, "Simple random
  search of static linear policies is competitive for reinforcement learning", which was not read.

## Related

- related [[henderson2018matters]]: the reproducibility problem with few seeds that this measures
  over 100.
- related [[andrychowicz2021matters]]: a large ablation of on-policy settings on MuJoCo, including
  observation normalization, without which the authors could not train a linear policy for Humanoid.
- related [[schulman2017proximal]]: PPO is one of the methods compared, from its paper's figures.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

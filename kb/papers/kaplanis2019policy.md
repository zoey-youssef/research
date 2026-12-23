---
id: kaplanis2019policy
title: Policy Consolidation for Continual Reinforcement Learning
authors: [Christos Kaplanis, Murray Shanahan, Claudia Clopath]
year: 2019
venue: ICML 2019
url: https://arxiv.org/abs/1902.00255
arxiv: 1902.00255
doi:
pdf_sha256: 1befeb630f634bbc46ef3fac245b2bc8601fda6ea4a24e48bbe564d8e479c7bd
tags: [continual-learning, forgetting, policy-consolidation, ppo, kl-regularization, self-play, continuous-control]
area: rl-algorithms
area2:
status: read
read: 2026-12-23
---

# Policy Consolidation for Continual Reinforcement Learning

<!-- Read: arXiv v2 (17 Jun 2019), all 13 pages including the supplementary material. Page numbers
are this PDF's. -->

## TL;DR

Policy consolidation extends PPO with a cascade of hidden copies of the policy at slower
timescales, tied to each other by KL terms. It beats PPO baselines on average in alternating-task,
single-task and self-play continuous control, without task boundaries.

## Problem

RL data drifts at unpredictable timescales, even within one task, as the policy changes; methods
that consolidate at task boundaries do not apply, and pulling weights toward old values need not
keep behaviour (Sec. 1, pp. 1-2, Sec. 3.1, p. 3).

## Method

### Setup

- Continuous states and actions, trained with PPO variants (Sec. 2.1-2.3, p. 2).
- Three settings: two similar tasks alternating every 1M steps (20M total); one task (20M or 50M
  steps); self-play in RoboSumo-Ant-vs-Ant (600M steps) (Sec. 4, p. 4, Sec. 4.1.1, p. 5,
  Table S1, p. 12).
- Task pairs: Walker2d with and without a big leg, HalfCheetah likewise, Humanoid small and big leg;
  single tasks include Walker2d, HalfCheetahBigLeg and RoboschoolHumanoid (Fig. 2, p. 6).
- No task identifier is given (App. A.1, p. 11).

### Architecture and sizes

- Policy: MLP with two hidden layers of 64 ReLUs; value function shares parameters with it
  (Sec. 4.1.1, p. 5, App. A.1, p. 11).
- A cascade of N = 8 policies: the visible one that acts and 7 hidden ones, all initialised the same
  (Sec. 4.1.1, p. 5, App. A.1, p. 11).

### Objective

- `L_PC = L_PG(π1) + L_PPO(π) + L_CASC(π)` (Eq. 7, p. 4).
- `L_PPO = −E[Σ_k β ω^(k−1) KL(π_k || π_k,old)]`: each policy is held near its own previous
  version, more strongly the deeper it is (Eq. 8, p. 4).
- `L_CASC = −E[ω_1,2 KL(π1 || π2,old) + Σ_{k≥2} (ω KL(π_k || π_{k−1,old}) +
  KL(π_k || π_{k+1,old}))]`, with `π_{N+1,old} := π_N` (Eq. 9, p. 4).
- The KL terms are on action distributions at states `s ~ ρ1`, those the visible policy visits
  (Eq. 6, p. 3).
- The KL direction is reversed from PPO's: KL(π || π_old) (Sec. 3.2, p. 3, App. B, p. 11).

### Training and compute

- Single agent: horizon 2048, 10 epochs, 64 minibatches, one environment, γ 0.99, GAE λ 0.95, Adam
  step `ω^(1−k)·3e-4` (or `·3e-5`) for the k-th policy; β 0.5, ω 4, ω_1,2 1 (Table S1, p. 12).
- Self-play: horizon 8192, 6 epochs, 32 minibatches, 16 environments, γ 0.995, β 0.1,
  ω_1,2 0.25, step `ω^(1−k)·1e-4` (Table S1, p. 12).
- Means and standard deviations over 3 runs per setting (Fig. 2, p. 6).
- Hardware, wall-clock and the cost of the extra networks: not stated.

### Design choices

- Consolidating behaviour (KL between policies) rather than parameters (Sec. 3.1-3.2, p. 3); no
  comparison with the parameter-space cascade.
- Reverse KL (App. B, p. 11).
- Cascade length and maximum timescale (C5).
- Each policy tied to the old versions of its neighbours, for a stable update (Sec. 3.2, p. 4); no
  ablation.

## Assumptions

- A1: On-policy policy-gradient RL with PPO-style updates, continuous actions, and a small MLP
  policy (Sec. 2, p. 2, Sec. 4.1.1, p. 5).
- A2: Several extra copies of the policy network can be kept and trained (Sec. 3.2, pp. 3-4).
- A3: Consolidation is applied only on states the current policy visits (Eq. 6, p. 3).
- A4: Alternating-task results: pairs of similar tasks, different enough that baselines mostly
  forget (Sec. 4.1.1, p. 5).
- A5: Self-play results: RoboSumo ants trained only against the current version of themselves
  (Sec. 2.4, p. 2, Sec. 4.2.1, p. 5).

## Claims

- C1: Alternating two tasks every 1M steps, the PC agent's reward on the current task is better on
  average than fixed-KL, adaptive-KL and clipped PPO baselines, most on Humanoid, where no baseline
  learns both tasks and PC keeps improving on each: PC's late peaks are about 4,000-4,600 with
  baselines mostly near or below 1,000, and on HalfCheetah it ends about 6,500 against about 5,000
  for the best baseline (read from the plots) [A1, A2, A3, A4] (Sec. 4.1.2, Fig. 2, pp. 5-6).
- C2: In single-task training PC does as well as or better than the PPO baselines on all tasks,
  with strikingly low variance on Humanoid. PC ends about 4,500 on Walker2d (level with fixed KL
  at β 20 and 50), 7,400 on HalfCheetahBigLeg (best baselines about 6,500) and 2,100 on Humanoid
  (about 1,800); several baselines rise and then decline, on Walker2d fixed KL β 10 from about
  4,000 to below 1,000 (read from the plots) [A1, A2, A3] (Sec. 4.1.2, Fig. 2, pp. 5-6).
- C3: In self-play, the final PC agents beat almost all their historical selves (a few very late
  ones marginally beat them); low-β fixed-KL and adaptive-KL agents lose to many of their past
  selves and clipped PPO is volatile, signs of forgetting [A1, A2, A3, A5] (Sec. 4.2.2, Fig. 3,
  pp. 5-7).
- C4: Against baselines at equal training stages, some baselines beat PC early, and PC is better on
  average than all of them by the end; its edge over adaptive KL is marginal. Fixed KL with β 2 or
  5 showed little forgetting but was inferior to PC [A1, A2, A3, A5] (Sec. 4.2.2, Fig. 3,
  pp. 5-7).
- C5: On alternating Humanoid, N = 8 with ω 4 was best; shortening the deepest timescale hurts far
  more than using fewer networks (N 4 or 2) over the same range [A1, A2, A3, A4] (Sec. 4.3.2,
  Fig. 4, pp. 7-8).
- C6: On alternating Humanoid, tested on one task alone, every policy in the cascade, hidden ones included, drops quickly
  each time training moves to the other task, and the visible policy is better than all hidden ones
  almost always [A1, A2, A3, A4] (Sec. 4.3.1, Fig. 4, pp. 6-8).
- C7: On alternating Humanoid, PC still learns both tasks with slower switching schedules but
  struggles with a much faster one; a fixed-KL (β 10) baseline could not learn continually under any tested schedule, losing on
  both tasks over time under slow switching [A1, A2, A3, A4] (Sec. 4.3.3, App. C, Fig. S2, p. 7,
  pp. 11-13).
- C8: KL(π || π_old) gave better continual learning than PPO's KL(π_old || π), and PC's
  qualitative gains over baselines hold with either [A1, A2, A3] (App. B, Fig. S1, p. 11, p. 13).

## Implementation notes

- Built on OpenAI Baselines' distributed PPO, inputs normalised by running mean and variance,
  gradient norm clipped at 0.5 (source: App. A, App. A.1, p. 11)
- Hidden policies start equal to the visible one, which over-consolidates the initial weights and
  slows early learning (source: App. A.1, p. 11)
- The signs in Eq. 8-9 make `L_PC` a quantity to maximise with the policy gradient (source:
  Eq. 7-9, p. 4)
- Storage is the policy network 8 times, plus the old copies used by the KL terms (source:
  assumption)

## Limitations / open questions

- Every state's action distribution is consolidated equally; prioritising important states is left
  for future work (Sec. 6, p. 8).
- Trajectory-level KL was tried early and had too much variance (Sec. 4.3.1, pp. 6-7).
- More comparisons with other continual-learning methods, more tasks and a fuller hyperparameter
  study are left open (Sec. 6, p. 8).
- Baselines are PPO variants only; no EWC, replay or task-boundary method is compared.
- Reader's note: the alternating-task curves show only the task being trained, so they measure
  recovery more than retention; C6 shows the policy still drops on the idle task (Sec. 4.1.1,
  p. 5, Fig. 2, p. 6).
- Internal inconsistency: Table S1 gives ω_1,2 = 1 for single-agent runs, while the self-play text
  says β and ω_1,2 were lowered "from 0.5 and 4 to 0.1 and 0.25" (Sec. 4.2.1, p. 5, Table S1,
  p. 12).
- Capacity, the authors' explanation and not a test: the trouble with fast switching may be that
  the two tasks' policies cannot easily be represented in the same network at once, which a task id
  or a recurrent model might remedy (Sec. 4.3.3, p. 7).
- Open question: states the current policy no longer reaches get no consolidation (A3); does the
  cascade then keep behaviour there?

## Related

- related [[kirkpatrick2017overcoming]]: consolidates weights at task boundaries; this consolidates
  behaviour at all times.
- related [[rolnick2019experience]]: the other boundary-free method, cloning the past policy on
  replayed states instead of on current ones.
- uses [[schulman2017proximal]]: the fixed-KL, adaptive-KL and clipped forms of PPO are the base
  method and baselines; that paper found the KL penalty weaker than clipping
  ([[schulman2017proximal#C4]]).
- uses [[rusu2016policy]]: the distillation between networks that the cascade's KL terms borrow.
- related [[teh2017distral]]: distillation in both directions, there for multi-task transfer.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

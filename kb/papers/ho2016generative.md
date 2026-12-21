---
id: ho2016generative
title: Generative Adversarial Imitation Learning
authors: [Jonathan Ho, Stefano Ermon]
year: 2016
venue: NeurIPS 2016 conference
url: https://arxiv.org/abs/1606.03476
arxiv: 1606.03476
doi:
pdf_sha256: 38d271dd45aa6c72de514b9afc465a866c9d71d04e45c3a92e12474da9ef49aa
tags: [imitation-learning, adversarial, discriminator-reward, inverse-rl, occupancy-measure, trpo]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Generative Adversarial Imitation Learning

<!-- Read: arXiv v1 (10 Jun 2016); its PDF carries no venue line. NeurIPS 2016 from the venue's
proceedings page (https://proceedings.neurips.cc/paper_files/paper/2016 lists the title);
Crossref and OpenReview's API did not answer. The whole PDF (14 pages) was read; Table 3 was
rechecked on a render. -->

## TL;DR

RL on a regularised max-causal-entropy IRL cost is occupancy-measure matching; GAIL's regulariser gives the
Jensen-Shannon divergence to the expert, optimised by a discriminator plus a TRPO step. Large gains
on most of 5 MuJoCo tasks; ties or mixed on classic control; behavioural cloning wins on Reacher.

## Problem

Imitation from expert trajectories alone (no expert queries, no reward) with behavioural cloning
needs a lot of data because of compounding error; IRL avoids that but learns a cost, not a
policy, and runs RL in an inner loop (Sec. 1, p. 1). Earlier apprenticeship learning scales but
only matches the expert if its cost class contains an explanation of the expert (Sec. 4, p. 5).

## Method

### Setup

- Input: a set of expert trajectories from π_E in a known-state environment; the learner may
  query the environment but not the expert; no reward (Sec. 1, p. 1).
- Finite state and action spaces for the theory, discounted infinite horizon; the experiments run
  in continuous control (Sec. 2, p. 2).
- 9 OpenAI Gym tasks (Cartpole, Acrobot, Mountain Car, Reacher, HalfCheetah, Hopper, Walker, Ant,
  Humanoid); experts are TRPO policies trained on the true cost; each trajectory is about 50
  state-action pairs (Sec. 6, p. 7, Table 1, p. 13).

### Architecture and sizes

- Policy and discriminator are each an MLP with two hidden layers of 100 tanh units, the same for
  all tasks and for the baselines (Sec. 6, p. 7).
- Value function with the same architecture, GAE with γ = 0.995, λ = 0.97 to reduce variance
  (App. B, p. 13).

### Objective

- Max-causal-entropy IRL with a convex cost regulariser ψ; RL∘IRL_ψ(π_E) = arg min_π −H(π) +
  ψ*(ρ_π − ρ_πE) (Eq. 3-4, pp. 2-3).
- ψ_GA(c) = E_πE[g(c)] for c < 0, with g(x) = −x − log(1 − e^x), else +∞; its conjugate is the
  optimal negative log-loss of a classifier between π's and π_E's state-action pairs (Eq. 13-14,
  p. 6).
- Final problem: min_π D_JS(ρ_π, ρ_πE) − λH(π) (Eq. 15, p. 6). Saddle-point form:
  E_π[log D] + E_πE[log(1 − D)] − λH(π) (Eq. 16, p. 6).

### Training and compute

- Algorithm 1: sample trajectories from π_θ; an Adam step on the discriminator (Eq. 17); a TRPO
  step on θ with cost log D_w(s,a) (Eq. 18) (Alg. 1, p. 7).
- Per task, 200 to 1500 iterations of 5,000 (classic control) or 50,000 state-action pairs;
  Humanoid has 1500 iterations (Table 2, p. 13). The same interaction budget for FEM, GTAL and
  GAIL (Sec. 6, p. 7).
- Entropy weight λ = 0 except the Reacher study (λ = 10^-3 or 10^-2) (Sec. 6, p. 7, Fig. 1b,
  p. 8). Wall-clock time and hardware are not stated.

### Design choices

- ψ_GA over the indicator regularisers δ_C of linear apprenticeship learning: it is an average
  over expert data and allows any negative cost function, not a fixed span of basis functions
  (Sec. 5, p. 6; C3, C4).
- Policy step with a trust region (TRPO), so noisy discriminator costs don't move the policy too
  far (Sec. 5, p. 6).
- Causal entropy term: used only on Reacher (Sec. 6, p. 7; C8).

## Assumptions

- A1: Expert trajectories come from an optimal-ish stationary policy in the same environment
  and dynamics the learner acts in (Sec. 1-2, pp. 1-2).
- A2: The cost class for IRL is all functions on states × actions, with a convex regulariser ψ
  (Sec. 3, p. 2).
- A3: Finite state and action spaces, discounted infinite horizon, for the theorems (Sec. 2,
  p. 2).
- A4: Expert state-action pairs (with actions) are available, not just observations
  (reader's inference, Sec. 1, p. 1, Eq. 17, p. 7).
- A5: The learner can interact with the environment for many steps; the number needed is
  comparable to training the expert with RL from its reward (Sec. 7, p. 8).
- A6: Expert data is small: 1-25 trajectories of about 50 pairs (80-240 for Humanoid) (Sec. 6,
  p. 7, Table 3, p. 14).
- A7: The discriminator-policy saddle point is found by alternating single gradient steps; the
  paper gives no convergence statement (reader's inference, Alg. 1, p. 7).
- A8: Experts are TRPO policies that solve the tasks near-optimally, and performance is scaled so
  the expert is 1 and a random policy is 0 (Sec. 6, p. 7, Fig. 1, p. 8, Table 1, p. 13).

## Claims

- C1: With a constant regulariser ψ, RL after IRL recovers a policy whose occupancy measure
  equals the expert's; in general RL∘IRL_ψ(π_E) = arg min_π −H(π) + ψ*(ρ_π − ρ_πE) [A2, A3]
  (Prop. 3.2, p. 3).
- C2: IRL is the dual of an occupancy-measure matching problem; the learned cost is the dual
  optimum and the RL step recovers the primal optimum [A2, A3] (Sec. 3, p. 4).
- C3: Apprenticeship learning (feature expectation matching, MWAL, LPAL) is the case ψ = δ_C and
  generally fails to recover an expert-like policy unless the cost class C is expressive enough
  to explain the expert [A2, A3] (Sec. 4, Eq. 11, p. 5).
- C4: For ψ_GA, ψ*_GA(ρ_π − ρ_πE) equals the optimal negative log-loss of a discriminator
  separating π's and π_E's state-action pairs, which is the Jensen-Shannon divergence up to a
  constant, so the objective is a true metric between occupancy measures [A2, A3] (Eq. 14-15,
  p. 6, App. A.2, p. 12).
- C5: In Algorithm 1 the policy is trained with TRPO using cost log D_w(s,a), the discriminator
  being the learned cost, and the discriminator and policy are updated alternately [A4, A5, A7]
  (Sec. 5, p. 6, Alg. 1, p. 7).
- C6: On the five MuJoCo tasks HalfCheetah, Hopper, Walker, Ant and Humanoid, GAIL nearly always
  reaches at least 70% of expert performance at every dataset size; FEM and GTAL are worse than
  a uniformly random policy on Ant, and behavioural cloning reaches at most 60% on Humanoid where
  GAIL matches the expert. The spreads are over 50 trajectories of one trained policy, with no
  training-seed variation for these five tasks (App. B, p. 13) [A1, A4, A5, A6, A8] (Sec. 6,
  pp. 7-8, Fig. 1a, p. 8, Table 3, p. 14).
- C7: On Humanoid GAIL's means are 10,200, 10,120 and 10,362 at 80, 160 and 240 trajectories,
  above the expert's 9,575, against FEM and GTAL near 5,100-5,400; one trained policy per cell,
  no training-seed variation [A1, A4, A5, A6, A8] (Table 1, p. 13, Table 3, p. 14, App. B, p. 13).
- C8: On Reacher, behavioural cloning is more sample-efficient than GAIL; with 4 trajectories,
  λ = 10^-3 improves GAIL over λ = 0 (mean −32.4 vs −67.2, one-sided Wilcoxon p = .05), and
  λ = 0's mean is below the random policy's −43.2. FEM and GTAL have no Reacher results
  [A1, A4, A5, A6, A8] (Sec. 6, p. 7, Fig. 1b, p. 8, Table 1, p. 13, Table 3, p. 14).
- C9: On classic control, behavioural cloning is less data-efficient than FEM and GTAL, which
  mostly reach near-expert; the paper says GAIL is always better than all three baselines, but
  Cartpole is effectively a tie (FEM, GTAL and GAIL all within 0.3 of 200), FEM's mean is higher on Acrobot
  at 10 trajectories and Mountain Car at 1, 4 and 10, and GTAL's is higher than GAIL's on Walker
  at 4 trajectories (4,945.90 vs 4,877.98), all within one standard deviation [A1, A4, A5, A6, A8]
  (Sec. 6, p. 7, Table 3, p. 14).
- C10: GAIL is sample-efficient in expert data but not in environment interaction: the samples
  needed to estimate the gradient are comparable to those for TRPO training of the expert
  [A5] (Sec. 7, p. 8).

## Implementation notes

- Discriminator and policy both two 100-unit tanh layers; the same net for all baselines
  (source: Sec. 6, p. 7).
- Per-iteration batch of 5,000 state-action pairs for classic control and 50,000 for the rest
  (source: Table 2, p. 13).
- Behavioural cloning baseline: 70/30 train/validation split, Adam, batch 128, early stopping
  on validation error (source: Sec. 6, p. 7).
- Policy-gradient step with the causal entropy gradient from Lemma A.1 (source: Eq. 54, p. 12).
- Initialise the policy by behavioural cloning to cut environment interaction (the authors'
  suggestion, not tested) (source: Sec. 7, p. 8).
- Learning rates, TRPO step size and discriminator update counts are not stated (source:
  assumption; check the authors' code at https://github.com/openai/imitation, not read).

## Limitations / open questions

- Model-free, so it needs many environment interactions during training; no expert interaction
  as in DAgger (Sec. 7, p. 8).
- The paper's text claims GAIL always beats FEM and GTAL on classic control; Table 3 shows four
  cells with a higher FEM mean (C9, reader's count).
- The MuJoCo-task spreads are over 50 trajectories, with 7 random initialisations only for the classic tasks and Reacher (App. B, p. 13).
- Text says Humanoid GAIL gets "exact expert performance"; Table 3 gives means about 6-8% above
  the expert's (Table 3, p. 14).
- Reacher: GAIL is worse than BC and, with λ = 0 and 4 trajectories, below a random policy (C8).
- Open question: the discriminator cost log D is a learned, non-stationary reward; the paper
  reports no analysis of what the policy does where D is wrong or saturated (reader's question).
- Open question: no test with actions missing; GAIL needs expert (s, a) pairs (reader's question).

## Related

- related [[ross2011reduction]]: the compounding-error argument against behavioural cloning that
  this paper cites (Sec. 1, p. 1).
- related [[stadie2017thirdperson]]: builds on this adversarial-cost recipe, adding domain
  confusion for third-person demos.
- related [[liu2018context]]: reports GAIL (and TPIL) at 0% success on its four simulated
  third-person tasks, a setting this paper doesn't cover (its C2).
- related [[brown2019extrapolating]]: T-REX beats GAIL on 7 of 8 Atari games (its C2), the KB's
  Atari evidence on GAIL, which this paper never tests.
- related [[ng1999policy]]: a fixed state potential keeps optimal policies (its C1, A8); a
  discriminator cost isn't a fixed potential.
- related [[christiano2017deep]]: a learned reward whose training distribution moves with the policy
  (its C6), as the discriminator's does.
- related [[aytar2018youtube]]: also imitates from demonstration video, without a discriminator;
  its C16 reports GAIL with domain confusion making no progress on long YouTube demos.
- related (our setting, untested): GAIL's cost is a discriminator trained against the current
  policy, so the reward moves with the policy and is bounded by what the discriminator sees. It
  also needs expert state-action pairs for every game, which the fixed-weight outcome terms
  don't. Ng's potential-based guarantee is for a fixed potential, which a discriminator isn't.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

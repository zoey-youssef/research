---
id: ghosh2018divide
title: Divide-and-Conquer Reinforcement Learning
authors: [Dibya Ghosh, Avi Singh, Aravind Rajeswaran, Vikash Kumar, Sergey Levine]
year: 2018
venue: ICLR 2018
url: https://arxiv.org/abs/1711.09874
arxiv: 1711.09874
doi:
pdf_sha256: ba4c63394c78d0e1fe00420ffc1162a54305878bd5e06e5e1f707c9be50219ba
tags: [distillation, policy-distillation, trpo, continuous-control, ensemble, mujoco, manipulation]
area: rl-algorithms
area2: distillation-compression
status: read
read: 2026-12-07
---

# Divide-and-Conquer Reinforcement Learning

<!-- Read: arXiv v2 (27 Apr 2018), all 14 pages with appendices A-D. Venue: arXiv's comment and
the page header ("Published as a conference paper at ICLR 2018"). Videos at the paper's link were
not opened. This note paraphrases. -->

## TL;DR

Splits a task's initial states into 4 contexts, trains one TRPO policy per context with pairwise KL
penalties, periodically distils them into one global policy and resets them to it. On five MuJoCo
tasks the global policy has the highest final return against TRPO, Distral and ablations.

## Problem

Tasks whose initial or goal states vary widely give high-variance policy-gradient estimates, so
direct model-free RL often fails on them (Abstract, Sec. 1, p. 1).

## Method

### Setup

Continuous-state, continuous-action episodic MDPs. Initial states are partitioned into contexts
ω_i by k-means on 10,000 sampled initial states; each state goes to the nearest centre
(Sec. 3, Sec. 4.2, pp. 3-4, App. C, p. 13). Local policy π_i acts only in context i; the global
policy π_c sees the raw state and no context (Sec. 3, p. 3, Sec. 4.1, p. 3). Algorithm: initialise
π_c; repeat {set every π_i = π_c; for R iterations collect data per context and take one gradient
step per local policy; fit π_c to the local policies} until convergence (p. 5).

### Architecture and sizes

Gaussian policies: the mean is an MLP with hidden layers of 150, 100 and 50 units; a learned
diagonal covariance initialised to I (App. A, p. 11). One architecture is given and each π_i is
set to π_c. State / action dimensions: Picker 34/7, Lobber 40/7, Catcher 34/7, Ant Position 146/8,
Stairs 41/6 (App. A, p. 11).

### Objective

- Intended: maximise return of the local family minus α E[KL(π ‖ π_c)], bounded by Jensen as a sum
  of pairwise KLs `Σ_ij ρ(ω_i)ρ(ω_j) E_{π_i}[KL(π_i ‖ π_j)]` (Eq. 1, p. 4).
- Local update: TRPO surrogate per context plus α times that pairwise KL sum; each π_i is thereby
  constrained on its own contexts' data and on the others' (Eq. 3-4, p. 4).
- Distillation: maximum likelihood, `Σ_i ρ(ω_i) E_{π_i}[−log π_c(s, a)]`, on samples from the local
  policies (Eq. 5, p. 5).

### Training and compute

Per local iteration 30,000 steps (manipulation) or 50,000 (Ant, Stairs); 1000, 1000, 750, 750,
1000 iterations and distillation period R = 100, 100, 100, 50, 100 for Picker, Lobber, Catcher,
Ant, Stairs; TRPO step size .01, .02, .02, .01, .02 (App. A, p. 11). α swept over five values per
task and method, step size over {.0025, .005, .01, .02, .04}; 5 seeds (Sec. 5, p. 6, App. A,
p. 11). Hardware and time: not stated.

### Design choices

- Four contexts (C9).
- Pairwise KL between local policies instead of KL to one central policy (C4).
- Periodic distillation and reset (C4, C8).
- Keep one global policy rather than the local ensemble (C7).
- TRPO as the base method, argued as the strongest policy gradient here; the procedure is said to
  extend to others (Sec. 4.2, p. 4, App. A, p. 11).

## Assumptions

- A1: Continuous control tasks with wide, structured variation in initial or goal states (Sec. 1,
  p. 1, Sec. 4.2, p. 4)
- A2: k-means on the raw initial state splits the task into contexts that are each easier to
  learn (Sec. 4.2, p. 4, App. C, p. 13)
- A3: Training can collect trajectories restricted to a chosen context, i.e. the simulator's
  initial state can be controlled (reader's inference, Sec. 4.1, p. 3)
- A4: Simulated MuJoCo tasks designed by the authors: Jaco-arm picking, lobbing and catching, ant
  position and planar biped stairs, with low-level torque control (Sec. 5, p. 5, Sec. 6, p. 6,
  Sec. 7, p. 8)
- A5: Local and global policies share the same architecture and observation, so a local policy can
  be reset to the global one (reader's inference, p. 5, App. A, p. 11)
- A6: On-policy trust-region policy gradient (TRPO) optimises the local policies (Sec. 4.2, p. 4)
- A7: The KL weight α is picked per task and method by highest final reward (App. A, p. 11)
- A8: The number of contexts is small (about 5-10), as the penalty terms grow quadratically
  (Sec. 4.2, p. 5)

## Claims

- C1: Final average return of the global policy over 5 seeds (mean ± SD), Picker / Lobber / Catcher
  / Ant / Stairs: DnC 55.3±6.3 / 41.3±0.4 / 48.9±1.0 / 146.3±1.3 / 1137.6±71.5; TRPO 0.5±0.2 /
  23.5±1.2 / 6.6±1.3 / 23.7±3.0 / 563.7±61.2; Distral (ported to TRPO) 23.0±5.0 / 31.4±0.7 /
  36.9±4.5 / 137.5±1.5 / 616.0±121.3; unconstrained DnC 16.9±5.2 / 32.3±0.8 / 40.2±2.9 / 138.8±4.2 /
  1087.0±196.8; centralized DnC 37.2±8.7 / 31.8±0.5 / 46.6±3.5 / 138.6±4.4 / 1018.1±207.1. DnC has
  the highest mean on all five [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 8)
- C2: TRPO given the same total batch as all local policies together solves none of the three
  manipulation tasks, with success rates below 10% [A1, A4, A6] (Sec. 5, Sec. 6, pp. 5-6)
- C3: DnC's success rate on picking is 16% higher than the next best method (an ablated variant of DnC), and
  on lobbing it places the object three times closer to the goal
  [A1, A2, A3, A4, A5, A6, A7] (Sec. 6, p. 8)
- C4: Both the pairwise KL penalty and the periodic reset appear crucial; pairwise terms exchange
  information better than sharing only through a global policy
  [A1, A2, A4, A5, A6, A7] (Sec. 6, p. 8)
- C5: TRPO can solve the Ant Position task but needs 400 million samples, whereas the DnC variants
  solve it with a tenth [A1, A4, A6] (Sec. 7, p. 8)
- C6: On Stairs, DnC learns a striding gait on short stairs and a jumping gait on tall ones that
  share structure; the other partitioning methods learn hopping that is weaker on short stairs
  (qualitative) [A1, A2, A4, A5, A6] (Sec. 7, p. 9)
- C7: Distilling into the global policy loses little: global vs final local ensemble chosen by
  oracle, Picker 55.3±6.3 vs 56.6±6.4, Lobber 41.3±0.4 vs 41.2±0.4, Catcher 48.9±1.0 vs 50.2±0.7,
  Ant 146.3±1.3 vs 146.6±0.5, Stairs 1137.6±71.5 vs 1170.0±68.4
  [A1, A2, A3, A4, A5, A6, A7] (App. D, p. 14)
- C8: Dropping the periodic distillation (final local ensemble, oracle choice) gives Picker
  30.2±6.8 vs 55.3±6.3, Lobber 40.6±1.0 vs 41.3±0.4, Catcher 20.3±2.7 vs 48.9±1.0, Ant 69.8±1.4 vs
  146.3±1.3, Stairs 919.5±28.2 vs 1137.6±71.5; the paper reports DnC significantly ahead on three
  tasks and equivalent on two [A1, A2, A3, A4, A5, A6, A7] (App. D, p. 14)
- C9: With sample count held fixed, four k-means contexts are best or close to best:
  2 / 4 / 4 manual / 8 contexts give Picker 14.7±2.2 / 55.3±6.3 / 44.5±6.8 / 51.0±4.3, Lobber
  42.0±0.7 / 41.3±0.4 / 42.2±0.7 / 40.6±0.6, Catcher 39.2±9.4 / 48.9±1.0 / 35.8±4.1 / 43.8±3.7, Ant
  145.2±1.5 / 146.3±1.3 / 81.7±1.8 / 133.4±3.3, Stairs 1040.8±44.2 / 1137.6±71.5 / 1218.2±27.8 /
  1084.9±41.0 [A1, A2, A3, A4, A5, A6, A7] (App. C, p. 13)
- C10: The number of contexts trades sharing within a context against gradient noise: with two the
  contexts are large and noisy like TRPO's, and with eight similar states can only share through
  the KL constraint [A1, A2, A6] (App. C, p. 13)
- C11: The quadratic number of pairwise KL penalties adds minimal overhead to the TRPO update
  for 5-10 contexts (asserted, no timing) [A6, A8] (Sec. 4.2, p. 5)
- C12: DnC performs comparably to centralized DnC (an oracle gives the context, constraint through
  a central policy) on catching and Ant, and outperforms all others by a wide margin on picking,
  lobbing and stairs
  [A1, A2, A4, A5, A6, A7] (Fig. 1, p. 7)
- C13: On catching, the DnC variants that distil every 100 iterations all do well, while Distral,
  which never distils and resets, stays in a poor local optimum (an unstable grasp)
  [A1, A2, A4, A5, A6, A7] (Sec. 6, p. 8)

## Implementation notes

- α values (five per task and method) are not listed (source: assumption: sweep log-spaced
  weights).
- How π_c is fit (optimiser, epochs, and whether data is only the latest iteration or all of the
  period's) is not stated; the pseudocode says previously sampled states (source: p. 5,
  assumption).
- π_c is "randomly initialised" and the locals are copies of it at the start of every period
  (source: p. 5).
- Rewards, per task: picking and catching 1 when the object is in the air within 8 cm of the
  gripper; lobbing t_air + 40 max(0, 1 − d') at landing; ant 1 − d' − 0.01‖a‖ − 0.001‖c‖; stairs
  v_x − 0.5‖a‖ + 0.01 (source: App. B, p. 12).
- TRPO baseline: B×N steps per iteration, B per local policy and N policies (source: App. A, p. 11).

## Limitations / open questions

- Training an ensemble adds complexity, and information passes only through the KL terms, with no
  shared representation (Sec. 8, p. 9).
- k-means is sensitive to state scaling; the authors recommend other partitioning for more
  intricate stochasticity (Sec. 4.2, p. 4, App. C, p. 13).
- C8 and its table disagree in places: Stairs differs by 218 (919.5±28.2 vs 1137.6±71.5), yet only
  three tasks are called significant, and four show gaps of that kind (Picker, Catcher, Ant,
  Stairs); only Lobber is nearly equal. The paper does not name the three (reader's observation,
  App. D, p. 14).
- Reader's observation: on Stairs the "wide margin" of C12 is 1137.6±71.5 against unconstrained
  DnC's 1087.0±196.8 (Table 1, p. 8).
- The ablations of C7 and C8 compare against ensembles that an oracle selects from, which have
  information the global policy lacks (App. D, p. 14).
- The paper's "100 iterations" for distillation is 50 on Ant Position (Sec. 6, p. 8, App. A, p. 11).
- The tasks were designed for this paper to be harder than standard benchmarks (Sec. 5, p. 5).
- The α of each method is picked on the final reward being reported (App. A, p. 11).
- Open question: the global and local policies are equal-sized, so nothing here says how a global
  policy smaller or larger than its specialists would do.

## Related

- related [[teh2017distral]]: the main baseline, ported to TRPO and continuous control; DnC
  differs by pairwise constraints and periodic distil-and-reset.
- related [[czarnecki2019distilling]]: distillation of local policies is the supervised
  maximum-likelihood form, on local-policy trajectories.
- related [[rusu2016policy]]: also distils several single-task policies into one, once and with
  per-game output heads, where DnC repeats it and sends the result back.
- related [[parisotto2016actor]]: another route from per-task experts to one multitask network.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

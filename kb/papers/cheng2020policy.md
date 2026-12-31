---
id: cheng2020policy
title: Policy Improvement via Imitation of Multiple Oracles
authors: [Ching-An Cheng, Andrey Kolobov, Alekh Agarwal]
year: 2020
venue: NeurIPS 2020
url: https://arxiv.org/abs/2007.00795
arxiv: 2007.00795
doi:
pdf_sha256: 48adfe62d08531bcd40320c7cdc49d4d79bbad3ab2bf1374848f29149b764557
tags: [imitation-learning, multiple-teachers, policy-improvement, online-learning, critic, theory]
area: rl-algorithms
area2: distillation-compression
status: read
read: 2026-12-31
---

# Policy Improvement via Imitation of Multiple Oracles

<!-- Read: arXiv v2 (6 Dec 2020), all 26 pages with appendices A-D. Venue: the p. 1 footer. Curve values
marked "read from the plot" are approximate; the paper gives them in no table. -->

## TL;DR

Learns from several suboptimal teacher policies by improving on the state-wise maximum of their
values (MAMBA: learned teacher critics, GAE-style gradient). Proves a regret-based bound against that
maximum; on four continuous-control tasks more teachers often help, though not always.

## Problem

With one teacher ("oracle") its return is an obvious benchmark. With several, which may disagree in a
state and none of which need be best everywhere, the paper says there was no benchmark and no
principled way to outperform them (Abstract, Sec. 1, pp. 1-2).

## Method

### Setup

Finite-horizon MDP, rewards in [0, 1], time part of the state, discrete or continuous spaces. The
learner has K oracle policies; the framework gives it rewards, not oracle actions. Roll-in-roll-out (RIRO): run the
learner to a switching time, then an oracle to the end (Sec. 2, p. 3).

The benchmark is the max-aggregated baseline `f^max(s) = max_k V^k(s)` (Eq. 5, p. 4). Two policies
use it: max-following `π•`, which runs the oracle of highest value in the current state (Eq. 3), and
`π^max`, which takes the action of largest one-step advantage over `f^max` (Eq. 6, pp. 4-5). `π^max`
is the imitation benchmark, and needs no oracle actions (Sec. 3.1, p. 5).

### Architecture and sizes

Gaussian policy, mean from a (128, 128) fully connected net, state-independent diagonal standard
deviation; one (256, 256) value net per oracle; tanh, linear output; policy and values separate
(App. D.1, p. 20).

### Objective

Online loss per round, λ in [0, 1] (Eq. 12, p. 7):
`ℓ_n(π; λ) = −(1−λ) T E_{s~d^πn}[A_λ(s, π)] − λ E_{s~d0}[A_λ(s, π)]`, where `A_λ` is the
λ-weighted sum of i-step advantages over `f^max`. λ = 0 is one-step imitation (AggreVaTe's loss
when K = 1), λ = 1 the RL objective.

Gradient (Eq. 17-18, p. 8; ascent direction, the loss gradient of Eq. 17 has a minus sign):
log-probability gradient times `Σ_τ λ^(τ−t) Â(s_τ, a_τ)`, with
`Â = r + f̂max(s') − f̂max(s)` and `f̂max(s) = max_k V̂^k(s)`, on the learner's own rollouts.

Critics (Alg. 1, p. 6, Alg. 2, p. 20): first each oracle runs full episodes from the start states
(16 or 512 rollouts) to fit its `V̂^k` by Monte Carlo regression. Then each iteration samples the
switch time and one oracle k uniformly, runs the learner to the switch and `π^k` after it, adds the
part after the switch to `D^k` with importance weight, and refits `V̂^k`. So a critic's online data
are the oracle's continuations from states the learner reached.

### Training and compute

Per iteration H = 8 rollouts (CartPole, DoubleInvertedPendulum) or 256 (HalfCheetah, Ant): for the
imitation methods half update critics and half the gradient; PG-GAE uses all for the learner.
Critic fit: 100 or 800 ADAM steps, batch 128, step 0.001. `D^k` keeps 100 or 2 iterations. Policy
optimiser ADAM (CartPole) or natural gradient (the rest) (Sec. 5, p. 8, App. D.1, p. 20). Iterations
100, 200, 1000 and 400; horizons 1000, 1000, 500 and 500. CPU only: 27-45 min per CartPole seed,
110-125 min DIP, 19.5-30.7 h HalfCheetah and 8-12 h Ant on 8 cores (App. D.1, p. 21).

### Design choices

- Maximum of values as baseline rather than a fixed mixture or product of teachers: argued, not
  tested (C5).
- Improve on the baseline (`π^max`) rather than follow the best teacher (C1-C3).
- λ > 0 to go past one-step improvement and damp critic error (C8, C9, C10).
- Critics fitted from learner roll-ins, not oracle-only data: no ablation.

## Assumptions

- A1: Episodic finite-horizon MDP, with fixed but unknown start distribution, dynamics and rewards in
  [0, 1] (Sec. 2, p. 3)
- A2: The task's reward is observed during training (Sec. 2, p. 3)
- A3: In training the learner can run its own policy to any time step and then hand the episode to any
  oracle (Sec. 2, p. 3)
- A4: The oracles' value functions, and for constructing `π•` and `π^max` the MDP, are known exactly
  (Sec. 3.1, p. 4)
- A5: The online learner is first-order with expected regret at most O(βN + √(νN)), β and ν being
  the bias and variance of the gradient estimate (Thm. 1, p. 6)
- A6: Oracles behave meaningfully rather than, for example, uniformly at random (App. B, p. 14)
- A7: Low-dimensional continuous-control tasks (state 4 to 111, action 1 to 8 dimensions), one
  learner per task (Sec. 5, p. 8, App. D.1, p. 21)
- A8: Oracles are suboptimal, partially trained neural networks, their returns estimated from 8 rollouts
  (Sec. 5, p. 9, App. D.1, p. 21)
- A9: On HalfCheetah and Ant the imitation learners start from behaviour cloning of the best oracle
  (Fig. 1, footnote 7, p. 2, p. 20)
- A10: All oracles and the learner act in one MDP (Sec. 2, p. 3)

## Claims

- C1: The max-following policy `π•` is at least as good as every oracle in every state
  (`V^π•(s) ≥ max_k V^k(s)`) [A1, A4, A10] (Prop. 1, Sec. 3.1, p. 4)
- C2: `π^max`, greedy one-step improvement on `f^max`, is also at least as good as every oracle in
  every state [A1, A4, A10] (Sec. 3.1, p. 5)
- C3: `π•` and `π^max` are not ordered in general; when one oracle dominates all others `π•` just
  returns it, while `π^max` is its one-step improvement [A1, A4, A10] (Sec. 3.1, App. A, p. 5, p. 13)
- C4: Picking an oracle by its return from the start can lose: in a tree MDP two oracles each score
  1/2, switching between them once scores 3/4 and twice the optimal 1 [A1, A10] (Fig. 4, App. A, p. 13)
- C5: A fixed weighted mixture of oracles can be quite bad even if only one oracle is bad, and a
  product of action probabilities fails to combine two deterministic oracles [] (Sec. 3, pp. 3-4)
- C6: No-regret learning on the one-step loss gives
  `E[max_n V^πn(d0)] ≥ E_d0[max_k V^k(s)] + E[Δ_N − ε_N(Π)] − O(β + √ν N^−1/2)`, with Δ_N ≥ 0 and
  ε_N ≥ 0 the policy class's shortfall against `π^max` (zero when it holds `π^max`)
  [A1, A2, A3, A5, A10] (Thm. 1, Sec. 3.2, pp. 5-6)
- C7: With one oracle `f^max` has an unbiased Monte-Carlo estimate, though the gradient's variance is
  T times the policy gradient's; with several it has none, since the best oracle in a state is unknown,
  so it must be a function approximator, and learning it is hard because every oracle's value function
  must be approximated uniformly well [A1, A3, A10] (Sec. 3.2, p. 6)
- C8: With the λ-weighted loss the same guarantee holds except that ε_N can be negative for λ > 0, so
  the learner can improve on the oracles by more; larger λ also raises the gradient variance
  [A1, A2, A3, A5, A10] (Thm. 2, Sec. 4.1, p. 7)
- C9: Given `f̂max`, the approximate gradient of the λ-weighted loss (Eq. 17) can be estimated without
  bias from the learner's own rollouts, with no roll-in-roll-out; λ regulates how much the critic error
  `f̂max − f^max` biases it against the loss's true gradient [A1, A2, A10] (Lemma 4, Sec. 4.2, p. 8)
- C10: CartPole, one oracle (the best): AggreVaTeD (λ = 0) improves faster than PG-GAE and well past
  the oracle but not to the optimum; MAMBA does best at λ = 0.9 and worst at λ = 0.5. Read from the
  plot, the MAMBA and AggreVaTeD runs end near 650-850 and PG-GAE at 1000
  [A2, A3, A6, A7, A8, A10] (Fig. 2, Sec. 5, pp. 8-9)
- C11: The authors report that MAMBA improves on several very suboptimal oracles to reach optimal
  performance faster than PG-GAE and AggreVaTeD; the highlighted runs use 8, 4, 2 and 2 oracles on
  CartPole, DoubleInvertedPendulum, HalfCheetah and Ant [A2, A3, A6, A7, A8, A9, A10]
  (Fig. 1, Sec. 5, p. 2, p. 9)
- C12: DoubleInvertedPendulum, λ = 0.9, read from the plot: with 2, 4 or 8 oracles MAMBA reaches about
  10000 by iteration 100; with the best oracle alone it ends near 5700, close to AggreVaTeD (5300) and
  below PG-GAE (9500); the best oracle scores about 4244 [A2, A3, A6, A7, A8, A10]
  (Fig. 3a, footnote 5, p. 9)
- C13: HalfCheetah and Ant, λ = 0.9, read from the plot: MAMBA with 2 oracles ends highest (about 3300
  and 1900), with 1 and 4 close (about 2900 and 3000; 1800 and 1650), against AggreVaTeD at about
  1900 and 950 and the best oracle at 1726 and 1051; PG-GAE ends near 2400 and 0, the Ant failure
  being put down to a fixed number of trajectories per iteration [A2, A3, A6, A7, A8, A9, A10]
  (Fig. 3b, Fig. 3c, footnote 6, p. 9)
- C14: The benefit of more oracles shrinks in higher-dimensional tasks; the authors attribute it to
  each oracle's critic being learned separately on a fixed interaction budget [A2, A3, A6, A7, A8, A9, A10]
  (Sec. 5, p. 9)
- C15: CartPole with 8 oracles of return 9.78 to 89.04, read from the plot: at λ = 0.9, 8 and 4 oracles
  reach 1000 by about iteration 30 and PG-GAE near 38, while 1 and 2 stall near 830-850; at λ = 0
  only the 4-oracle run reaches 1000 [A2, A3, A6, A7, A8, A10] (Fig. 6, p. 22)
- C16: With stronger oracles (CartPole returns up to 411), every MAMBA setting, λ from 0 to 0.9 with 1
  to 8 oracles, reaches 1000 before PG-GAE, and λ matters less [A2, A3, A6, A7, A8, A10]
  (Fig. 7, App. D.2.2, p. 23)
- C17: With stronger oracles, adding oracles beyond some number slows MAMBA, since a fixed rollout
  budget is split among more critics and the added oracles are strictly weaker; visible on
  DoubleInvertedPendulum [A2, A3, A6, A7, A8, A10] (Fig. 9, App. D.2.3, p. 24, p. 25)
- C18: AggreVaTeD with the highest-return oracle does not always give the best learner: read from the
  plots, CartPole oracles 2 and 5 reach 1000 while oracle 0 ends near 660, and on
  DoubleInvertedPendulum oracle 1 reaches about 10000 against oracle 0's 5400
  [A2, A3, A6, A7, A8, A10] (Fig. 6e, Fig. 8e, App. D.2.1, p. 22, p. 24)
- C19: With the oracle order randomised (CartPole, weak oracles; 32 seeds for MAMBA and AggreVaTeD, 8 for PG-GAE), one-oracle runs degrade
  and AggreVaTeD ends near 320; MAMBA with λ = 0.9 still reaches 1000 with one oracle, later than
  PG-GAE, and with 2, 4 or 8 oracles sooner than PG-GAE [A2, A3, A6, A7, A8, A10]
  (Fig. 10, App. D.3, pp. 24-26)
- C20: DoubleInvertedPendulum with weak oracles, read from the plot: at small λ more oracles can hurt,
  the 8-oracle run ending near 500 against 3900 with one at λ = 0, and near 2800 against 3900 at
  λ = 0.1; the authors say the benefit of more oracles shows particularly at higher λ
  [A2, A3, A6, A7, A8, A10] (Fig. 8a, Fig. 8b, App. D.2.3, p. 23, p. 24)

## Implementation notes

- Switch time: geometric with mean equal to the learner's average trajectory length (0 at first),
  importance weight `1/(T p(t_e))`, in place of the uniform draw of Alg. 1
  (source: App. D.1, Alg. 2, pp. 19-20)
- Policy inputs are whitened by running moments, and the gradient uses one-step importance sampling to
  the re-whitened policy (source: Alg. 2, pp. 19-20)
- Natural gradient: ADAM-style adaptive form, β2 = 0.99, step 0.1; ADAM: step 0.001
  (source: App. D.1, p. 20)
- Returned policy: the best of π_1..π_N, evaluated with extra rollouts (8 or 256); the plotted curves
  are that best-so-far value (source: Alg. 2, App. D.1, p. 20; Fig. 1, p. 2)
- The authors' code is at https://github.com/microsoft/MAMBA, not fetched
  (source: Sec. 5, p. 9)

## Limitations / open questions

- No experiment compares against an average or mixture of teachers, or against earlier multi-teacher
  methods; the case against mixtures is argument only (reader's observation, Sec. 3, pp. 3-4)
- No experiment measures or controls whether the teachers are good in different states: they are
  partly trained networks ranked by one return, and only the tree MDPs (C3, C4) show the case by
  construction. The authors credit part of the gain in Fig. 10b to the teachers' diversity, without
  testing that (App. D.3, p. 25)
- The paper does not test whether critics fitted on a teacher's own states are enough. That data is
  collected only before training, but is refitted on while it stays in `D^k` (100 iterations on
  CartPole, of 100 run, and on DoubleInvertedPendulum, of 200; 2 on the others), alongside oracle
  continuations from learner-reached states. The experiments mix the two sources and cannot separate
  them; the gradient queries the critics at learner states (reader's reading of Alg. 2, p. 20,
  App. D.1, p. 21, Eq. 17, p. 8; that the first batch ages out like an iteration's data is assumed)
- The state-wise guarantees (C1, C2) use exact values; with learned critics only the bound from the
  start distribution remains, degraded by the gradient bias β (reader's inference, Thm. 1, p. 6)
- Each oracle needs its own critic, trained without sharing; the authors leave off-policy and shared
  networks to future work (Sec. 5, p. 9)
- The text says MAMBA "greatly outperforms" PG-GAE and AggreVaTeD in all environments even with one
  oracle (p. 9); Fig. 3a shows the one-oracle run below PG-GAE at the end on
  DoubleInvertedPendulum, and Fig. 2 below it on CartPole
- Footnote 5 gives CartPole oracle scores of 87 and 9 (p. 9) where Fig. 6f has 89.04 and 9.78 (p. 22),
  and 2440 as the worst on DoubleInvertedPendulum, where Fig. 8f goes down to 712.61 and 2440.19 is
  the fourth of eight (p. 24); the Fig. 7d legend says 0.5 where its caption says λ = 0.9 (p. 23)
- One-oracle MAMBA at λ = 0 is AggreVaTeD with the best oracle, yet on DoubleInvertedPendulum they
  end near 3900 (Fig. 8a) and 5400 (Fig. 8e); the one-oracle λ = 0.9 run ends near 5700 in Fig. 3a
  and 6100 in Fig. 8d. This spread between runs matters for C12's 5700 against 5300 (read from the
  plots, p. 9, p. 24)
- Fig. 1 shows for each task the best number of oracles of those tried (p. 9)
- On HalfCheetah and Ant MAMBA and AggreVaTeD are warm-started by cloning and PG-GAE is not, so the
  gap to PG-GAE there may be partly initialisation (reader's inference, footnote 7, p. 20)
- That cloning uses the best oracle's actions, which the framework does not otherwise need
  (reader's inference, Sec. 2, p. 3, p. 20)
- Open question: for a student of a multi-task teacher with per-game specialists, is a max over
  critics still useful when the critics' errors differ, since the max picks up overestimates, as it does over action
  values ([[vanhasselt2016double#C1]], [[vanhasselt2016double#C3]])?

## Related

- related [[czarnecki2019distilling]]: its V-gated cloning and teacher-value bootstrapping use one
  teacher's critic on the student's states; here the maximum of several.
- related [[schmitt2018kickstarting]]: its several teachers are one expert per task, picked by task
  identity, not several teachers of one task as here; it uses distillation losses, not values.
- related [[barreto2017successor]]: generalised policy improvement takes a max of action values over
  policies; this paper's `π^max` takes one step on the max of state values (Sec. 3.1, p. 5 compares
  with the authors' later generalised-update paper).
- uses [[schulman2016generalized]]: the gradient is GAE with the critic replaced by the max of the
  oracles' critics, and PG-GAE is the RL baseline (Sec. 4.2, Sec. 5, p. 8).
- related [[ross2011reduction]]: DAgger, the reduction of imitation to online learning that this
  analysis follows; it copies actions, this uses values (Sec. 3.2, p. 5, App. B, p. 14).
- related [[uchendu2023jump]]: also switches between two policies within an episode, in the opposite
  order (a guide first, then the learner).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

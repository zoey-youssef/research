---
id: kumar2020conservative
title: Conservative Q-Learning for Offline Reinforcement Learning
authors: [Aviral Kumar, Aurick Zhou, George Tucker, Sergey Levine]
year: 2020
venue: NeurIPS 2020 (arXiv v3 read)
url: https://arxiv.org/abs/2006.04779
arxiv: 2006.04779
doi:
pdf_sha256: 2bae51a0b45635ab714df39446cd656a9f4f1c503f512d6d0ce1eec3198d1716
tags: [offline-rl, cql, q-learning, d4rl, atari, behaviour-cloning]
area: offline-in-context-rl
area2: rl-algorithms
status: read
read: 2026-12-08
---

# Conservative Q-Learning for Offline Reinforcement Learning

## TL;DR

CQL adds a regulariser (push Q down under a chosen action distribution, up on dataset actions) to
SAC or QR-DQN so that the learned policy value lower-bounds the true one. It mostly beats prior
offline RL on D4RL and 1%/10% DQN-replay Atari, and BC on most but not all D4RL tasks.

## Problem

Off-policy RL trained on a fixed dataset overestimates values of out-of-distribution actions,
because Bellman targets use actions from the learned policy while the Q-function is trained only
on behaviour-policy actions, and no interaction can correct the error (Sec. 2, p. 2). Earlier
offline methods constrain the policy and mostly need an estimate of the behaviour policy
(Sec. 5, p. 7).

## Method

### Setup

- Input: a fixed dataset of (s, a, r, s') from a behaviour policy; no interaction. Bounded
  rewards |r| <= Rmax (Sec. 2, p. 2).
- Continuous control: D4RL Gym-MuJoCo, AntMaze, Adroit (24-DoF hand, limited human data) and
  Franka kitchen. Discrete: image Atari (Pong, Breakout, Q*bert, Seaquest, Asterix) from the
  DQN-replay dataset (Sec. 6, pp. 7-9).

### Architecture and sizes

- Q-learning or actor-critic form. Continuous control is built on SAC (RLkit), keeping twin
  Q-functions and soft target updates; Atari is built on the QR-DQN code of Agarwal et al. with
  no parameter tuned (Sec. 4, p. 6, App. F, p. 28, pp. 29-30).
- Network sizes and image resolution: not stated.

### Objective

- Evaluation: Bellman error plus alpha times (E under mu(a|s) of Q minus E under the dataset
  behaviour policy of Q), states from the dataset (Eq. 2, p. 3). Without the second (data) term
  it is Eq. 1 (p. 3).
- Family CQL(R): min over Q, max over mu, plus a regulariser R(mu) (Eq. 3, p. 4). CQL(H) uses
  entropy, giving alpha * E_s[log sum_a exp Q(s,a) - E_data-action Q(s,a)] (Eq. 4, p. 4).
  CQL(rho) uses a KL term to a prior rho, evaluated with rho = the previous policy
  (Sec. 3.2, pp. 4-5, App. A, p. 14).
- CQL-Lagrange tunes alpha by dual gradient descent against a target gap tau: alpha goes toward 0
  when the Q gap is below tau and grows when above (Eq. 30, App. F, pp. 28-29).

### Training and compute

- D4RL: 1M gradient steps; Q learning rate 3e-4, policy learning rate 3e-5 (SAC's default is
  higher); 4 seeds (App. F, pp. 29-30).
- Continuous actions: log-sum-exp by importance sampling with 10 uniform and 10 policy action
  samples per state; discrete actions: exact (App. F, p. 29).
- Atari: fixed alpha = 1.0 (10% data), 4.0 (1% data), 0.5 (first-20% data, Fig. 1); returns
  after "5X" gradient steps for Table 3 (App. F, pp. 29-30).
- Hardware, wall-clock time and batch size: not stated.

### Design choices

- Lower-bound only the expected policy value (Eq. 2) rather than every Q(s,a) (Eq. 1): tighter
  bound (C2) and better returns (C14).
- Maximise under the dataset action distribution specifically: other choices lose the bound
  guarantee (C5).
- CQL(H) over CQL(rho) in general, CQL(rho) for high-dimensional action spaces (C13).
- Lagrange-tuned alpha over fixed alpha (C15). No behaviour-policy model or policy constraint is
  needed (Sec. 4, p. 6).

## Assumptions

- A1: The theorems' Q-function is tabular (each iterate represented exactly); the linear and
  NTK-linearised cases are separate theorems in the appendix (Sec. 3.1, p. 4, App. D.1, pp. 20-23).
- A2: Rewards and transitions satisfy concentration bounds (error of order 1/sqrt(count)) and
  every action has positive empirical behaviour probability at dataset states (Sec. 3.1, p. 3,
  App. D.3, p. 25).
- A3: alpha is large enough for the sampling or approximation error at hand (Thm. 3.2, p. 4,
  App. C, pp. 16-17).
- A4: D4RL results use the D4RL datasets, normalised return, 4 seeds and 1M gradient steps; the
  SAC, BC, BEAR and BRAC columns of the Gym table are copied from the D4RL paper, not rerun
  (Sec. 6, p. 7, App. F, pp. 29-30).
- A5: D4RL alpha is tuned by the Lagrange rule with tau = 10 (Gym) or 5 (kitchen and Adroit)
  (App. F, p. 29); the AntMaze rows of the alpha ablation are labelled tau = 10 (Table 7,
  p. 31).
- A6: Atari data are DQN-replay subsets of one online DQN agent's samples: the first 20%, or 1%
  or 10% of all samples (Sec. 6, p. 9).
- A7: Atari uses a fixed alpha chosen per data setting (1.0, 4.0, 0.5) on a QR-DQN base
  (App. F, pp. 29-30).

## Claims

- C1: With tabular Q, Eq. 1 with a large enough alpha gives a Q-function that lower-bounds Q^pi
  at every dataset state-action with probability >= 1 - delta; with no sampling error any
  alpha > 0 suffices [A1, A2, A3] (Thm. 3.1, p. 3).
- C2: Adding the dataset-action maximisation term (Eq. 2, mu = pi) gives a value V that
  lower-bounds V^pi in expectation under pi, tighter than Eq. 1 but not a pointwise Q bound; the
  alpha required shrinks as state-action counts grow [A1, A2, A3] (Thm. 3.2, Sec. 3.1, p. 4).
- C3: With linear features, and for neural networks under an NTK linearisation, the expected
  value after a CQL step lower-bounds the tabular iterate for a suitably chosen alpha; deep
  networks beyond this are not analysed [A3] (Thm. D.1, Thm. D.2, Sec. 7, pp. 20-23, p. 10).
- C4: CQL policy iterates are optimised against lower bounds if the policy changes slowly
  relative to the soft-optimal policy of Q, and CQL expands the gap between in-distribution and
  out-of-distribution Q-values for large enough alpha (both stated without sampling error, which
  the paper says can be incorporated as in App. C) [A1, A3] (Thm. 3.3, Thm. 3.4, p. 5).
- C5: Among distributions used in the maximisation term, only the behaviour policy guarantees a
  lower bound for every target policy (analysis without sampling or approximation error) [A1]
  (Thm. D.3, App. D.2, pp. 23-24).
- C6: The CQL policy maximises empirical-MDP return minus alpha/(1-gamma) times a divergence
  from the empirical behaviour policy, and is a zeta-safe improvement over that behaviour policy
  in the true MDP, with the sampling-error part of zeta shrinking as state counts grow [A1, A2]
  (Thm. 3.5, Thm. 3.6, Eq. 6, p. 6).
- C7: Table 1 (D4RL Gym-MuJoCo, 18 tasks, normalised return, 4 seeds): CQL(H) has the highest
  score of SAC, BC, BEAR, BRAC-p, BRAC-v and CQL on 12 tasks; it is not highest on
  hopper-random, halfcheetah-medium, walker2d-medium, halfcheetah-expert, hopper-expert and
  hopper-medium-expert [A4, A5] (Table 1, p. 8).
- C8: Table 1: CQL(H) scores above BC on 16 of the 18 Gym tasks, the exceptions being
  halfcheetah-expert (104.8 vs BC 107.0) and hopper-medium-expert (111.0 vs 111.9); on
  hopper-expert the two are close (109.9 vs 109.0) [A4, A5] (Table 1, p. 8).
- C9: Table 1, multi-policy datasets: CQL(H) against the best of the other five columns is
  92.5 vs 53.0, 91.1 vs 2.7 and 110.5 vs 11.1 on halfcheetah, walker2d and hopper
  random-expert; 48.6 vs 25.3 on hopper-mixed and 26.7 vs 11.3 on walker2d-mixed, but only
  46.2 vs 45.9 on halfcheetah-mixed and 111.0 vs 111.9 on hopper-medium-expert [A4, A5]
  (Table 1, p. 8).
- C10: Table 2, AntMaze (D4RL normalised score, 4 seeds): CQL(H) scores 61.2, 53.7, 15.8 and
  14.9 on medium-play, medium-diverse, large-play and large-diverse, where BC, SAC and BRAC
  score 0.0 and BEAR 0.0 except 8.0 on medium-diverse; on umaze CQL(H) 74.0 vs BEAR 73.0 and BC
  65.0, on umaze-diverse 84.0 vs BRAC-v 70.0 and BC 55.0 [A4, A5] (Table 2, p. 8).
- C11: Table 2, Adroit (24-DoF hand, human or cloned data, 4 seeds): on the four human tasks
  both CQL variants beat BC (pen 37.5 and 55.8 vs 34.4; hammer 4.4 and 2.1 vs 1.5; door 9.9 and
  9.1 vs 0.5; relocate 0.20 and 0.35 vs 0.0), mostly at very low scores; on pen-cloned BC (56.9)
  beats CQL (39.2, 40.3) and on relocate-cloned all three score -0.1 [A4, A5] (Table 2, p. 8).
- C12: Table 2, Franka kitchen (4 seeds): CQL(H) 43.8, 49.8, 51.0 vs BC 33.8, 33.8, 47.5 on
  complete, partial and undirected; CQL(rho) 50.1 and 52.4 on partial and undirected but 31.3 on
  complete, below BC [A4, A5] (Table 2, p. 8).
- C13: CQL(H) returns beat CQL(rho) on three MuJoCo tasks (raw return 7234.5 vs 3995.6, 1227.2 vs
  812.7, 1866.1 vs 1166.1), while in high-dimensional action spaces such as Adroit the sampled
  log-sum-exp has high variance and CQL(rho) tends to do better and trains more stably [A4, A5]
  (Table 5, Table 2, p. 30, p. 8).
- C14: Dropping the dataset-action maximisation term (Eq. 1) lowers raw return: hopper-mixed
  864.6 vs 1563.2, hopper-medium 1028.4 vs 1866.1, hopper-medium-expert 3610.3 vs 3628.4
  [A4, A5] (Table 6, p. 31).
- C15: Lagrange-tuned alpha (tau = 10) vs fixed alpha = 5.0: on five Gym tasks returns are
  comparable except hopper-mixed (1866.1 vs 1002.8); on three AntMaze tasks the tuned version is
  far better (0.53 vs 0.21, 0.15 vs 0.02, 0.14 vs 0.05) [A4] (Table 7, p. 31).
- C16: The value CQL(H) predicts minus the policy's true discounted return is negative on
  hopper-medium-expert, hopper-mixed and hopper-medium (-43.20, -10.93, -7.48), more negative
  for the Eq. 1 variant (-151.36, -22.87, -156.70), and positive for minimum-of-ensemble (2 to
  20 members, from 2.47e3 to 26.03e12) and BEAR (65.93, 1399.46, 4.32) [A4, A5]
  (Table 4, p. 9).
- C17: Atari with 1% of an online DQN agent's samples (alpha 4.0, seed count and resolution not
  stated): CQL(H) vs best of QR-DQN and REM is Pong
  19.3 vs -6.9, Breakout 61.1 vs 11.0, Q*bert 14012.0 vs 383.6, Seaquest 779.4 vs 672.9, Asterix
  592.4 vs 386.5 (about 36x on Q*bert and 6x on Breakout); BC is not compared [A6, A7]
  (Table 3, p. 9).
- C18: Atari with 10% of the samples (alpha 1.0, seed count and resolution not stated): CQL(H) is highest on Pong (18.5), Breakout (269.3) and
  Q*bert (13855.6) but below REM on Seaquest (3674.1 vs 3936.6) and below QR-DQN on Asterix
  (156.3 vs 189.2); BC is not compared [A6, A7] (Table 3, p. 9).
- C19: With the first 20% of samples (alpha 0.5), CQL generally achieves similar or better
  performance than QR-DQN and REM (the paper's wording); it learns stably on 3 of the 4 games
  plotted, and on Seaquest it degrades less steeply than QR-DQN but ends below REM [A6, A7]
  (Fig. 1, Sec. 6, p. 9).
- C20: With policy-constraint BEAR, the largest Q over uniformly sampled actions exceeds the Q of
  dataset actions on hopper-expert and hopper-medium, and on hopper-expert its performance later
  collapses; CQL keeps that gap negative and shows no collapse over as many steps [A4, A5]
  (Eq. 10, Fig. 2, App. B, pp. 15-16).
- C21: Overall claim: CQL outperforms prior offline RL, often by 2-5x final return, especially
  on complex multi-modal data, and is implementable in under 20 added lines on SAC or QR-DQN
  [A4, A5, A6, A7] (Abstract, Sec. 4, p. 1, p. 6).
- C22: The paper states that on D4RL human-demonstration domains CQL variants are the only
  methods that improve over BC, with Adroit scores 2-9x the next best offline RL method and over
  40 on every kitchen task (the Table 2 values behind this are in C11 and C12, with exceptions)
  [A4, A5] (Table 2, Sec. 6, pp. 8-9).

## Implementation notes

- tau = 2.0 drove alpha up to the order of millions and Q-values down to about -1e6 on all
  domains; on kitchen and Adroit tau = 10.0 failed to stop overestimation in several cases
  (Q above 1e6), so 5.0 was used (source: App. F, pp. 29-30).
- The paper says these choices used only predicted Q on dataset state-actions, no online
  evaluation (source: App. F, p. 30). How the Atari alpha values were chosen is not said
  (source: App. F, p. 29).
- Policy learning rate: 3e-5 default for all environments; 1e-4 looked better on
  hopper-medium and antmaze-medium-play but bad on human-demonstration data (source: App. F,
  p. 29).
- Optional max-backup (max over 10 sampled next actions) did better in some kitchen and AntMaze
  environments than the reported actor-critic numbers (source: App. F, p. 30).
- AntMaze's tau is not in App. F's choice-of-alpha paragraph (p. 29); Table 7 labels its AntMaze
  rows tau = 10.0 (source: Table 7, p. 31).
- Alpha may be worst-case bounded by clamping Q to [-2Rmax/(1-gamma), 2Rmax/(1-gamma)]
  (source: App. C, p. 17).

## Limitations / open questions

- The lower-bound proofs cover tabular, linear and a subset of non-linear cases, not deep
  networks in general; offline RL can overfit and has no early-stopping rule (Sec. 7, p. 10).
- Atari: five games, no behaviour cloning baseline, no seed count stated (Sec. 6, p. 9).
- Inconsistencies: the Table 2 caption says CQL is the only method with non-zero returns on the
  harder mazes, but BEAR scores 8.0 on antmaze-medium-diverse (p. 8); Table 3's caption says
  setting (1) where the text says setting (2) (p. 9); CQL(H) on hopper-mixed is 1563.2 in
  Table 6 and 1866.1 in Table 7 (p. 31).
- Reader's observation: Table 7 gives hopper-mixed and hopper-medium the same Lagrange value,
  1866.1, possibly a copied cell (p. 31).
- In Table 1 all five baseline columns are identical for walker2d-medium-expert and
  walker2d-mixed (1.9, 11.3, 10.8, -0.3, 0.9), which looks like a copied row (reader's
  observation, p. 8).
- Reader's observation: the C22 wording does not hold for every cell of Table 2: CQL(rho) scores
  31.3 on kitchen-complete (below 40 and below BC), and SAC beats BC on door-human (3.9 vs 0.5)
  (Table 2, p. 8).
- Open question: D4RL dataset versions are not stated (Fig. 2 labels say v0, p. 16).

## Related

- related [[agarwal2020optimistic]]: source of the DQN-replay data, the Atari protocol and the
  QR-DQN and REM code that CQL is compared with (Sec. 6, p. 9).
- related [[bellemare2016increasing]]: CQL's gap-expanding backup (C4) is likened to its
  gap-increasing operators (Sec. 5, p. 7).
- related [[chen2021decision]]: takes this paper's CQL numbers as its D4RL and Atari baseline
  ([[chen2021decision#A13]]).
- related [[lee2022multigame]]: a CQL variant (C51 plus a BC loss) as a multi-game Atari
  baseline ([[lee2022multigame#C3]]).
- related [[mediratta2024generalization]]: on unseen Procgen levels BC beats CQL
  ([[mediratta2024generalization#C1]]), a generalization setting this paper does not test.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

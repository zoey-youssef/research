---
id: schwarz2018progress
title: "Progress & Compress: A scalable framework for continual learning"
authors: [Jonathan Schwarz, Jelena Luketina, Wojciech M. Czarnecki, Agnieszka Grabska-Barwinska, Yee Whye Teh, Razvan Pascanu, Raia Hadsell]
year: 2018
venue: ICML 2018
url: https://arxiv.org/abs/1805.06370
arxiv: 1805.06370
doi:
pdf_sha256: ca1ce4c9c8955a7eab14a3fbb7d2b5069167f28472379e04b6a31f1e289a4810
tags: [continual-learning, forgetting, ewc, online-ewc, distillation, progressive-networks, atari, omniglot, actor-critic]
area: rl-algorithms
area2: distillation-compression
status: read
read: 2026-12-23
---

# Progress & Compress: A scalable framework for continual learning

<!-- Read: arXiv v2 (2 Jul 2018), all 13 pages including the supplementary material. Page numbers
are this PDF's. -->

## TL;DR

Learns each task in an active column, then distils it into a fixed-size knowledge base under online
EWC. Ahead after five Omniglot passes (82.8 vs online EWC 79.2) and on several Atari games; the
uncompressed active column transfers forward on Atari where both EWC variants transfer negatively.

## Problem

Fine-tuning transfers but forgets, EWC's accumulating penalties over-constrain later tasks and grow
with the number of tasks, and progressive networks do not forget but grow with every task (Sec. 1,
p. 1, Sec. 3, p. 3).

## Method

### Setup

- Tasks in sequence, possibly revisited; no access to or storage of earlier data; the learner knows
  when the task changes (Abstract, p. 1, Sec. 6, p. 8).
- Omniglot: 50 alphabets, one task each; Atari: Space Invaders, Krull, Beamrider, Hero,
  Stargunner, Ms. Pac-man; eight 3D mazes (Sec. 5, p. 5).
- RL: a distributed actor-critic from pixels, policy and value sharing a conv encoder; 4 seeds;
  68% bootstrap intervals (Sec. 5, p. 5).

### Architecture and sizes

- Two columns, a knowledge base and an active column, with layerwise adaptors from the first into
  the second (MLPs, or 1x1 convolutions):
  `h_i = σ(W_i h_{i−1} + α_i ⊙ U_i σ(V_i h^KB_{i−1} + c_i) + b_i)` (Sec. 2, Eq. 1, p. 2).
- Atari and mazes: the network of Mnih et al. 2013 with linear policy and value layers; inputs
  84x84x3, action repeat 4 (App. C.2, p. 12).
- Omniglot: 4 blocks of 64 3x3 convolutions; 28x28 inputs (App. C.1, p. 12).
- Parameters on Omniglot: fine-tuning and LwF 217K, online EWC 446K, P&C 659K, EWC 11,100K,
  progressive networks 108,000K, one model per task 5,680K (Table 2, p. 8).

### Objective

- Progress: the active column learns the new task with no constraint; the knowledge base is fixed
  (Sec. 2.1, p. 2).
- Compress: `E[KL(π_k(·|x) || π^KB(·|x))] + 1/2 ||θ^KB − θ^KB_{k−1}||²_{γF*_{k−1}}`, over states
  from the active column (Eq. 2, p. 3).
- Online EWC: one anchor (the latest solution) and one running Fisher `F*_i = γF*_{i−1} + F_i`,
  γ < 1, with each task's Fisher normalised (Sec. 4, Eq. 8, Eq. 9, pp. 4-5).

### Training and compute

- Atari: 50M frames per visit, 5 visits per game, 1.5B frames in all (Fig. 4, p. 8).
- Atari: RMSProp (ε 0.1), batch 20, unroll 20, learning rate 0.0006 annealed to 0, entropy 0.01,
  discount 0.99, rewards clipped to 1 (App. C.2, p. 12).
- EWC λ chosen from 500-3000, online EWC within P&C from 25-175; 100 minibatches for the Fisher
  (App. C.2, pp. 12-13).
- Omniglot: SGD, batch 32, 2500 updates, rate 0.1 (0.05 when distilling), distillation
  temperature 2 (App. C.1, p. 12).
- Hardware and wall-clock: not stated.

### Design choices

- Online EWC instead of one penalty per task (C1, C9).
- Re-initialising the active column and adaptors for diverse tasks (C4).
- Distillation as the compress loss, whose scale does not depend on the reward (Sec. 2.2, p. 2).
- Normalising each Fisher so tasks are protected equally (Sec. 4, p. 5); no ablation.
- Forgetting on purpose through γ (C7).

## Assumptions

- A1: Task changes are known to the learner; task identities are not needed (Sec. 4, p. 5, Sec. 6,
  p. 8).
- A2: Distinct tasks in sequence, each trained for a long stretch, with a second column of the same
  size available while learning (Sec. 2, pp. 2-3).
- A3: RL results: actor-critic from pixels with a small conv network on Atari and 3D mazes
  (Sec. 5, p. 5, App. C.2, p. 12).
- A4: Supervised results: sequential Omniglot alphabets, or permuted MNIST with a small MLP
  (Sec. 5, p. 5, App. A, p. 11).

## Claims

- C1: On Omniglot, keeping accuracy on the first alphabet while 49 more are learnt, online EWC
  shows no significant difference from EWC, and online EWC inside P&C is comparable; fine-tuning
  drops to about 0.1 of single-task performance, LwF holds well up to 5 tasks and then declines,
  and even the best methods end near 0.6-0.7 (read from the plot) [A1, A2, A4] (Sec. 5.1, Fig. 2,
  p. 6).
- C2: Omniglot test accuracy on all 50 alphabets after 1 / 5 passes (± std over task orders):
  fine-tuning 26.20±4.6 / 60.74±3.8, LwF 62.06±2.0 / 66.48±3.3, EWC 67.32±4.7 / 75.96±3.2, online
  EWC 69.99±3.2 / 79.15±1.9, P&C 70.32±3.3 / 82.84±1.4; one model per task 88.34 and progressive
  networks 86.50±0.9 (one pass). The authors call online EWC competitive [A1, A2, A4] (Sec. 5.3,
  Table 2, pp. 7-8).
- C3: In a held-out maze after seven others, P&C's active column (before compression) learns as
  fast as fine-tuning and both gain over from-scratch training; online EWC also transfers positively but less [A1, A2, A3] (Sec. 5.2,
  Fig. 3, p. 6).
- C4: Atari score on a new game after 1 to 5 earlier games, as % of single-task training. P&C's
  figures are its active column's, before compression into the knowledge base: re-initialised 127,
  129, 125, 129, 128; kept 131, 127, 114, 106, 101;
  fine-tuning 117, 125, 117, 105, 98; EWC 55, 53, 53, 50, 54; online EWC 53, 53, 49, 50, 57
  [A1, A2, A3] (Sec. 5.2, Table 1, p. 6).
- C5: Both EWC variants show strong negative transfer on the diverse Atari set (final performance
  over 40% lower on average), and the authors read this as accumulated Fisher penalties tending to
  over-constrain the parameters [A1, A2, A3] (Sec. 5.2, pp. 6-7).
- C6: Over six Atari games visited five times, the P&C knowledge base is significantly better than
  EWC and online EWC on several games and comparable or slightly worse on the rest. Normalised
  score at the end, P&C vs the EWC variants: beam rider about 1.6 vs 0.85-0.9, star gunner 1.4 vs
  0.55-0.65, ms pacman 1.0 vs 0.65; krull 1.9 vs 1.7-2.0; space invaders 1.3 vs EWC 1.65 and online
  EWC 1.3; hero 0.8 vs 1.2 (read from the plots) [A1, A2, A3] (Sec. 5.3, Fig. 4, pp. 7-8).
- C7: With tasks revisited, allowing more forgetting (lower γ) can give higher overall
  performance, since a revisit recovers the score and the penalty constrains less [A1, A2, A3]
  (Sec. 5.3, p. 7).
- C8: On Omniglot no method, progressive networks included, ends above the accuracy of a
  dedicated model per alphabet, but P&C learns new alphabets faster after pretraining on a few,
  the gain levelling off beyond 4 tasks [A1, A2, A4] (Sec. 5.2, App. B, Fig. 7, p. 7,
  pp. 11-12).
- C9: On permuted MNIST with a 30-30-10 MLP, EWC keeps the first task better than online EWC, and
  both better than plain SGD; with 500 or 1000 steps per task EWC is better on all old tasks, and
  at 10,000 steps online EWC at this high learning rate keeps old tasks poorly, though still better
  than no penalty, while EWC's hold on the first parameters makes the most recent tasks harder to
  retain [A1, A4] (App. A, Fig. 5, Fig. 6, p. 11).

## Implementation notes

- Online EWC keeps one set of anchor weights and one Fisher sum, updated by Eq. 9 after each task
  (source: Sec. 4, Eq. 8, Eq. 9, pp. 4-5)
- The adaptor gain α is initialised from U(0, 0.1) (source: Sec. 2.1, p. 2)
- The rule used to normalise a task's Fisher is not given (source: Sec. 4, p. 5)
- Within one task, a PPO run would have to pick the moments to anchor and re-estimate the Fisher
  itself, for instance per checkpoint; the paper does not test it (source: assumption)

## Limitations / open questions

- Task boundaries are assumed known; detecting them or handling gradual drift is future work
  (Sec. 6, p. 8).
- Re-centring the penalty on the latest solution has unclear effects for nonlinear networks and
  should remember older tasks less well (Sec. 4, p. 4).
- The regularisation strengths of P&C and the EWC variants are not comparable, as the losses differ
  in scale (Sec. 5.3, p. 7).
- Network size is not varied in RL, so the paper does not show whether a larger network would
  forget less.
- Capacity, the authors' explanation and not a test here: with fixed capacity, forgetting older
  tasks is needed to make room for new ones, and EWC without it misbehaves when capacity runs out
  (citing the EWC paper); the gain from lower γ (C7) is tied to weaker capacity issues (Sec. 4,
  p. 5, Sec. 5.3, p. 7).
- Reader's note: in the Atari curves the P&C knowledge base falls while other games are trained
  and recovers at revisits, while the EWC curves are smoother (Fig. 4, p. 8).
- Reader's note: the Krull curve of P&C has a gap marked "data loss" (Fig. 4, p. 8).
- Open question: does distilling a frozen copy of one's own policy under a Fisher penalty keep a
  skill that the current policy rarely practises?

## Related

- extends [[kirkpatrick2017overcoming]]: replaces EWC's per-task penalties with one running,
  decayed Fisher and one anchor.
- related [[rolnick2019experience]]: reruns this Atari protocol and reports CLEAR ahead on three of
  six games, using stored experience that this method avoids.
- uses [[rusu2016policy]]: the policy distillation that compresses the active column.
- related [[teh2017distral]]: also distils into a shared policy; the maze tasks here follow its
  experiments.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

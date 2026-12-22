---
id: schaul2015universal
title: Universal Value Function Approximators
authors: [Tom Schaul, Dan Horgan, Karol Gregor, David Silver]
year: 2015
venue: ICML 2015
url: https://proceedings.mlr.press/v37/schaul15.html
arxiv:
doi:
pdf_sha256: f2cbf7b9e07f54cf04d70e221ce0b068fe397550799c164fd7e74c5a2918a00f
tags: [value-functions, goal-conditioned, matrix-factorization, horde, transfer-learning]
area: rl-algorithms
area2: generalization
status: read
read: 2026-12-21
---

# Universal Value Function Approximators

## TL;DR

One value network V(s, g) over states and goals, fitted by factorising a state × goal value table. On
small gridworlds unseen goals get policy quality about 0.2 to 0.25 in two tests (random 0, optimal
1); the Ms Pacman result is qualitative, with no numbers.

## Problem

A general value function covers one goal (one pseudo-reward and pseudo-discount); a Horde of them
learns each separately and shares nothing across goals (Sec. 1, pp. 1-2). The paper wants one
approximator that generalises over goals too.

## Method

### Setup

- Goal g defines a pseudo-reward R_g(s,a,s') and a pseudo-discount γ_g(s); the dynamics are the same
  for every goal (Sec. 2, p. 2, Sec. 6, p. 8).
- Unless said otherwise goals are states: reward 1 on entering g, discount 0 at g (Sec. 4, p. 4).
- Domains: a 4-room gridworld, LavaWorld (deadly lava, doors that teleport, only the current room
  observed), and Atari Ms Pacman with one goal per pellet (Sec. 4, p. 4, Sec. 5.2, p. 7).

### Architecture and sizes

- Concatenated F(s,g), or two streams φ(s) and ψ(g) of dimension n joined by h, mostly a dot product;
  their first layers can be shared, and φ = ψ with a symmetric h when V is symmetric
  (Sec. 3, pp. 2-3).
- MLPs with two layers of 128 ReLUs; Ms Pacman demons are DQN-style convnets on 4 frames of 84×84,
  and its goal network has 4 layers of 100 (Sec. 3, p. 3, App. B-C of the supplement).

### Objective

- End to end: squared error to the true value (Sec. 3.1, p. 3).
- Two-stage: factorise the sparse state × goal value matrix into rank-n embeddings (OptSpace, or
  SGD), then regress φ and ψ onto them; optional end-to-end fine-tuning (Sec. 3.1, p. 3).
- From reward: Horde demons fill the matrix (Alg. 1, p. 6), or direct Q-learning bootstrapping at
  random goals (Eq. 1, p. 7).

### Training and compute

- Adam, minibatch 20, learning rate 0.005 for the small domains (App. B of the supplement, cited from
  Sec. 3, p. 3); compute and wall-clock time: not stated.

### Design choices

- Factorise then regress, instead of end to end: about ten times faster in training steps (C1).
- Small rank is enough for the policy (C2).
- A distance-based h = γ^‖a−b‖ for direct bootstrapping, which is otherwise prone to instability; it
  uses the knowledge that pseudo-rewards lie in [0,1] (Sec. 5.3, p. 7).

## Assumptions

- A1: Every goal is defined on the same states, actions and dynamics; a goal changes only the pseudo-reward and pseudo-discount (Sec. 6, p. 8).
- A2: A goal is given to the network as an input whose representation makes similar goals have similar values (Sec. 1, p. 1, Sec. 4.3, p. 5).
- A3: Ground-truth optimal values are available for the training state-goal pairs (supervised experiments) (Sec. 4, p. 3).
- A4: The domains are small gridworlds, apart from Ms Pacman (Sec. 4, p. 4).
- A5: Goals are states, mostly reached for a reward of 1 (Sec. 4, p. 4).

## Claims

- C1: On a 2-room 7×7 LavaWorld, two-stage factorised training learns about an order of magnitude faster than end-to-end training (10 seeds) [A1, A3, A4, A5] (Sec. 3.1, p. 3, Fig. 3, p. 4).
- C2: In tabular completion, policy quality reaches optimal at low rank while value error keeps falling with rank; LavaWorld embeddings recover the room's topology [A1, A3, A4, A5] (Sec. 4.1, p. 5, Fig. 2, p. 3, Fig. 5, p. 4).
- C3: Matrix completion infers V(s,g) for pairs never seen together, with quality falling as more are hidden: at rank 7, from about 0.8 with all values to about 0 with 80% hidden (read off the chart) [A1, A3, A4, A5] (Sec. 4.1, p. 5, Fig. 6, p. 5).
- C4: Trained on half the goals of a 1-room 7×7 LavaWorld, policy quality on the other half is about 0.2 against about 0.95 on training goals (0 is a random policy, 1 optimal; read off the chart), which the authors call useful [A1, A2, A3, A4, A5] (Sec. 4.2, p. 5, Fig. 7, p. 5).
- C5: Trained on goals in three of four rooms, a UVFA sharing features between states and goals reaches fourth-room goals with policy quality 24% ± 8% [A1, A2, A3, A4, A5] (Sec. 4.3, pp. 5-6, Fig. 8, p. 6).
- C6: In supervised training on ground-truth values, initialising on training goals speeds learning on
  test goals: good performance with 1000 samples rather than 100000 from scratch (3-room 7×7 LavaWorld, n = 15) [A1, A2, A3, A4, A5] (Fig. 12, p. 8, Sec. 7, p. 8).
- C7: A UVFA built from 12 Horde demons on a 3-room LavaWorld predicts 25 unseen goals' values with MSE 0.4, against 0.6 on the 12 training goals, with an overfitting trend at many updates [A1, A2, A4, A5] (Fig. 9, p. 6, Sec. 5.1, pp. 6-7).
- C8: In Ms Pacman, a UVFA from demons for 29 pellet goals yields value maps at 5 unseen pellets that the authors judge to approximate those of directly trained demons; no error or score is reported. The supplement adds, also without numbers, that an agent following
  a pellet goal's policy consistently reaches it while avoiding ghosts, for a UVFA trained on all 150
  goals, so not on unseen ones [A1, A2, A5] (Sec. 5.2, p. 7, Fig. 10, p. 7, App. C).
- C9: Direct bootstrapping with the distance-based h does not reach full policy quality, but generalises well when trained on about a quarter of state-goal pairs or more (2-room 10×10 LavaWorld). The supplement's embedding comparison on a LavaWorld of the same size
  reports policy quality 1.0 for an asymmetric distance and 0.95 for a symmetric one
  [A1, A2, A4, A5] (Sec. 5.3, pp. 7-8, Fig. 11, p. 7, App. D).

## Implementation notes

- Fig. 5's domain is not named; it is presumably the 4-room grid of Fig. 4 (source: assumption).
- Policy quality is the true discounted return of a softmax policy (temperature 0.05 in the supplement)
  averaged over start states, normalised to 0 for uniform random and 1 for optimal (source: Sec. 4,
  pp. 3-4).
- Ms Pacman demons train on a modified game that resets when the pellet is eaten, with Pacman placed
  at random (source: App. C of the supplement, Sec. 5.2, p. 7).
- Ms Pacman uses a rank-10 SVD, a tabular state stream and a network on the pellet's (x, y) for the
  goal (source: App. C of the supplement, Sec. 5.2, p. 7).
- The supplement places Pacman for the value maps by writing an emulator memory location; how pellet
  presence is read for the pseudo-reward is not stated (source: App. C of the supplement, Sec. 5.2, p. 7).

## Limitations / open questions

- Where goals come from and how they are represented is set aside (Sec. 4, p. 4).
- Bootstrapping while generalising over goals is prone to instability (Sec. 5.3, p. 7).
- Internal oddity: in C7 the error is lower on unseen goals than on training goals (Fig. 9, p. 6).
- The paper on changed dynamics: "a task may have different MDP dynamics, whereas a goal only changes
  the reward function", and for tasks it points to other methods, parameterised skills and policies
  parameterised by the task (Sec. 6, p. 8).
- Reader's reading (not the paper's claims), which results need the same dynamics: all of them. V_g(s)
  is an optimal value under one transition function, and the factorised table has one row per state
  shared by all goals. With other dynamics the values and the state embeddings are no longer valid; at
  most the description of a goal's reward carries over.
- Reader's reading: the reverse case (one reward, many worlds) would be V(s, world) with a world
  descriptor in place of g. The paper has no such experiment, and its generalisation already is weak
  across goals in one world (C4, C5).

## Related

- related [[chen2018hardware]]: conditions one policy on a robot hardware vector, i.e. on what changes
  the dynamics rather than the goal.
- related [[barreto2017successor]]: factorises value into a state part and a task part by the reward's linearity rather than by fitting a value table.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: vanseijen2017hybrid
title: Hybrid Reward Architecture for Reinforcement Learning
authors: [Harm van Seijen, Mehdi Fatemi, Joshua Romoff, Romain Laroche, Tavian Barnes, Jeffrey Tsang]
year: 2017
venue: NIPS 2017
url: https://arxiv.org/abs/1706.04208
arxiv: 1706.04208
doi:
pdf_sha256: a426ffa7f29e5178abdaeedbef2dcc6e1d401fc9150c3d2517e28ac9fb6659cc
tags: [reward-decomposition, value-functions, horde, atari, ms-pacman, object-features]
area: rl-algorithms
area2: object-centric
status: read
read: 2026-12-21
---

# Hybrid Reward Architecture for Reinforcement Learning

## TL;DR

Splits the reward by object, learns one value per part and sums them. Ms Pac-Man reaches 25,304 points
with object positions, hand-built value functions and added exploration; no run there isolates the
split. On a toy fruit grid the split, with a random-policy target, beats DQN.

## Problem

When the optimal value function is too complex for a low-dimensional representation, deep RL learns
slowly and unstably (Abstract, p. 1, Sec. 1, p. 2). The paper swaps the training target for one that
is easier to learn, at the price of optimality (Sec. 1, p. 2, Sec. 3.1, p. 4).

## Method

### Setup

- The environment reward is written as R_env = Σ_k R_k; each part should depend on only a few state
  variables. The split is an input to the method, given by a person (Abstract, p. 1, Sec. 3.1, p. 4).
- Fruit collection: 10×10 grid, 5 fruits on 10 possible locations, reward 1 per fruit; one reward
  function per location (Sec. 4.1, p. 5).
- Ms Pac-Man: reward is the game's points plus −1000 for touching a ghost; one reward function per
  object on screen (pellet, fruit, ghost, blue ghost) (Sec. 4.2, p. 7).
- Ms Pac-Man inputs: object positions extracted from the cropped screen into 11 binary 40×40
  channels (4-pixel accuracy), and Ms. Pac-Man's heading; how they are extracted is not stated, and no
  read of the console's memory is mentioned (Sec. 4.2, p. 7).

### Architecture and sizes

- One head per part, sharing lower layers or not; act greedily on Σ_k Q_k (Eq. 5, p. 4).
- Fruit: 110 binary inputs, one hidden layer of 250, 10 heads of 4 (Sec. 4.1, pp. 5-6).
- Ms Pac-Man: no network. Tabular general value functions (GVFs), one per visited map position per
  map, value of reaching it over states (position, heading); about 1,800 GVFs, about 14M entries
  (App. A.2, p. 13, Sec. 5, p. 9).
- An object's Q-values are those of the GVF at its current position times a weight; absent objects
  give 0. Weights: pellet 10, power pellet 50, fruit 200, edible ghost 1,000, ghost −1,000, later −10
  with normalised score heads (App. A.2, pp. 13-14).
- Extra heads: random values in the first 50 steps (diversification), a count-based bonus, and for one
  experiment a memory of action sequences that cleared a level (Sec. 4.2, p. 8, App. A.2, pp. 14-15).

### Objective

- Per head, one-step targets with its own reward: max (Q*, Eq. 7, p. 4) or the mean over actions
  (value of the random policy, Eq. 8, p. 5); squared errors summed (Eq. 6, p. 4).
- Ms Pac-Man GVFs: off-policy one-step bootstrapping, α = 1, γ = 0.99 (App. A.2, p. 13).

### Training and compute

- Ms Pac-Man: 5,000 episodes, about 150 million frames; the A3C baselines 800 million (Sec. 4.2, p. 8).
- Runs or seeds for Ms Pac-Man, hardware and wall-clock time: not stated.

### Design choices

- Split the reward so each head sees few variables (C1, C2).
- Random-policy targets for the fruit heads rather than optimal ones: better performance, though only
  semi-consistent (Sec. 4.1, p. 6).
- Domain knowledge per head (only relevant inputs, terminal states, pseudo-rewards) (C3).
- Diversification, score-head normalisation and count bonus, each shown on Ms Pac-Man (C6).
- No deep network for the GVFs: it hurt on the small problems of the fruit task (Sec. 5, p. 9).

## Assumptions

- A1: A decomposition of the reward into parts, each depending on few state variables, is given (Sec. 3.1, p. 4, Abstract, p. 1).
- A2: Object identities and positions are available to the agent (Sec. 4.2, p. 7).
- A3: A state for reaching a position is small enough to tabulate, and GVFs learned at α = 1 are accurate, which fits near-deterministic movement (reader's inference, App. A.2, p. 13).
- A4: The fruit task is a 10×10 gridworld trained on random-policy data (Sec. 4.1, pp. 5-6).
- A5: The Ms Pac-Man results use the game's points as reward, plus a penalty for ghost contact (Sec. 4.2, p. 7).

## Claims

- C1: On fruit collection with the same network, HRA on the random-policy target needs clearly fewer
  steps than DQN on the optimal-value target, each with its own tuned step size and discount (about 70
  against 110 at 5,000 episodes, read off the chart) [A1, A4] (Sec. 4.1, p. 6, Fig. 3, p. 6).
- C2: The sum of the random policy's per-part values equals its value under the full reward; the sum of per-part optimal values is generally not optimal; the authors found the former gives good greedy policies in many navigation domains [A1] (Sec. 3.1, pp. 4-5).
- C3: Removing irrelevant inputs per head helps HRA but hurts DQN on the same network; adding terminal
  states, which makes each head's input one-hot so the authors drop the hidden layer (tabular),
  brings HRA to about 30 steps within about 45 episodes, and adding pseudo-rewards gets there by
  about 15 (read off the chart) [A1, A4] (Sec. 4.1, pp. 6-7, Fig. 3, p. 6, Sec. 5, p. 9).
- C4: On Ms Pac-Man HRA scores 25,304 (fixed start) and 23,770 (random start), against best reported 6,673 and 2,251 and human 15,693 and 15,375 [A1, A2, A3, A5] (Table 1, p. 8, Table 4, p. 13).
- C5: Object channels instead of pixels do not significantly change A3C: 2,423 against 2,168 (fixed start), 589 against 626 (random start) [A2, A5] (Table 1, p. 8, Sec. 4.2, p. 8).
- C6: In HRA on Ms Pac-Man, with none of diversification, normalisation or count bonus the score stays near 500; diversification alone peaks near 11,000 then falls to about 8,500; adding normalisation and then the count bonus reaches about 13,000 and 16,000 at 1,000 episodes (read off the chart) [A1, A2, A3, A5] (Fig. 8, p. 14, App. A.2, pp. 13-15).
- C7: With a head that replays action sequences that cleared a level, HRA reaches the maximum score 999,990 in under 3,000 episodes, fixed start only; the authors say this memory does not generalise [A1, A2, A3, A5] (Sec. 4.2, p. 8, App. A.2, p. 15, Fig. 6, p. 9).
- C8: Without that head, all nine score and ghost discount pairs from {0.95, 0.97, 0.99} learn well, higher ghost discounts tending to do better [A1, A2, A3, A5] (App. A.4, p. 16, Fig. 9, p. 15).

## Implementation notes

- GVFs are created online as new positions and pellets are discovered (source: Sec. 4.2, p. 7).
- Main text and appendix differ on the weights: "the reward received when the object is eaten"
  against fixed 200 for every fruit and 1,000 for every edible ghost, though fruits give 100-5,000
  and ghosts 200-1,600 (source: Sec. 4.2, p. 7, App. A.2, p. 13, Table 3, p. 13).
- Code is linked for the fruit experiment only (source: footnote 1, p. 5).

## Limitations / open questions

- The aggregated target is not consistent with the environment's optimal values (Sec. 3.1, p. 4).
- No Ms Pac-Man run isolates the reward split: HRA differs from A3C in the split, the hand-made GVFs
  and tabular states, exploration heads and normalisation at once. So how much of 25,304 comes from
  the split is not reported; object input alone gave A3C no gain (C5) (Table 1, p. 8).
- A −1,000 penalty added to the reward is shaping that the paper doesn't show to preserve the optimal
  policy (reader's note, Sec. 4.2, p. 7).
- Reader's reading (not the paper's claims), which results need the same dynamics: each head's values,
  optimal or random-policy, and each GVF depend on the transitions; the paper itself learns separate
  GVFs for each of the four maps (Sec. 4.2, p. 7). The identity in C2 is linearity of expectation and
  holds in any one world.
- Reader's reading: with a shared set of reward parts and weights across different worlds, what would
  carry over is the list of parts, the weights (here not fitted: partly from the points, the ghost and fruit weights set by hand) and the
  way of combining them; every value function would be relearned per world. The paper tests one game.

## Related

- related [[schaul2015universal]]: also builds on a Horde; generalises over goals, where HRA splits one task's reward (Sec. 2, p. 2).
- uses [[mnih2015human]]: DQN is the fruit-task baseline and its loss the base of each head's (Sec. 3.1, p. 3).
- uses [[mnih2016asynchronous]]: A3C is the Ms Pac-Man baseline (Sec. 4.2, p. 7).
- related [[vanhasselt2016magnitude]]: also learns Ms Pac-Man from unclipped points, with normalised targets; its Pop-Art score of 4,964 is one of the compared numbers (Table 4, p. 13).
- related [[ng1999policy]]: cited for potential-based shaping keeping the optimal policy (Sec. 1, p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

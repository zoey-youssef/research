---
id: silver2018general
title: "A general reinforcement learning algorithm that masters chess, shogi and Go through self-play"
authors: [David Silver, Thomas Hubert, Julian Schrittwieser, Ioannis Antonoglou, Matthew Lai, Arthur Guez, Marc Lanctot, Laurent Sifre, Dharshan Kumaran, Thore Graepel, Timothy Lillicrap, Karen Simonyan, Demis Hassabis]
year: 2018
venue: Science 2018
url: https://discovery.ucl.ac.uk/id/eprint/10069050/1/alphazero_preprint.pdf
arxiv: 1712.01815
doi: 10.1126/science.aar6404
pdf_sha256: 9e298fbfbcfbb50c46379707cc77a9eaec303e9d310dbbb85a31d04896da4b5f
tags: [alphazero, mcts, self-play, policy-value-network, board-games]
area: model-based-rl
area2: game-agents
status: read
read: 2026-12-20
---

# A general reinforcement learning algorithm that masters chess, shogi and Go through self-play

<!-- Read: the authors' accepted manuscript of the Science 2018 paper from UCL Discovery (32 pp,
with Methods and supplementary tables). The arXiv id is the earlier preprint (1712.01815, another
title), which was not read. -->

## TL;DR

AlphaZero: one network with policy and value heads plus MCTS, trained by self-play from random
play with only the game rules; the same setup beats Stockfish (chess), Elmo (shogi) and AlphaGo
Zero (Go).

## Problem

The strongest chess and shogi programs were alpha-beta searchers with handcrafted, game-specific
evaluation and heuristics (pp. 1-2). AlphaGo Zero learnt Go from self-play but used Go's
symmetries and binary outcome (p. 3). The question is whether one algorithm, with no human
knowledge beyond the rules, can reach superhuman play in several games (p. 2).

## Method

### Setup

- Input: an N x N x (MT+L) stack of planes for the last T = 8 positions plus constant planes,
  oriented to the player to move: 17 planes in Go, 119 in chess, 362 in shogi (p. 17, Table S1, p. 26).
- Output: move probabilities p and a scalar value v, the expected outcome z in {-1, 0, +1}
  (p. 2, p. 3). Moves: 8x8x73 planes in chess (4,672), 9x9x139 in shogi (11,259), 362 in Go;
  illegal moves are masked and the rest renormalised (p. 18).
- Data: self-play games only; the rules simulate positions, end games and score them (p. 16).

### Architecture and sizes

- Body: one convolution then 19 residual blocks, 256 filters of 3x3, batch norm and ReLU (p. 18).
- Policy head: one more convolution, then 73 (chess) or 139 (shogi) filters, or a linear layer of
  362 (Go). Value head: a 1x1 convolution with 1 filter, a 256-unit layer, a tanh output (p. 18).
- Search: MCTS with PUCT selection; each simulation ends at a leaf, which the network evaluates,
  and the value is averaged up the path (p. 17).
- One evaluation costs 1.5 GFlop (chess), 1.9 (shogi), 8.5 (Go) (Table S4, p. 27).

### Objective

- l = (z - v)^2 - pi . log p + c ||theta||^2: squared error to the game outcome, cross-entropy to
  the search's visit distribution pi, and L2 (Eq. 1, p. 3).

### Training and compute

- 700,000 steps with batches of 4,096; 800 simulations per move; 5,000 first-generation TPUs for
  self-play and 16 second-generation TPUs for training (p. 4, p. 19).
- 9 h (chess), 12 h (shogi), 13 days (Go); 44, 24 and 140 million games; about 40, 80 and 200 ms
  of search per move in training (Table S3, p. 27).
- Learning rate 0.2, dropped to 0.02, 0.002 and 0.0002 (p. 19).
- Matches: one machine with 4 first-generation TPUs and 44 CPU cores (p. 4).

### Design choices

- One continually updated network generates self-play; no best-player gating as in AlphaGo Zero.
  No ablation; it is part of the setup behind C1-C3 (p. 3).
- Expected outcome instead of win probability, for games with draws; behind C1 and C2 (p. 3).
- No symmetry augmentation (C8).
- Same hyperparameters for all games except exploration noise (Dirichlet alpha 0.3, 0.15, 0.03)
  and the learning-rate schedule (p. 4, p. 19); behind C1-C3.
- Moves sampled in proportion to root visit counts in training, greedy in evaluation (p. 19); no
  ablation.
- MCTS averaging instead of alpha-beta's minimax: the authors speculate that averaging cancels
  network approximation errors, where minimax carries the largest ones to the root (p. 16). No
  ablation; see C5 for the evaluation counts it works with.

## Assumptions

- A1: The agent has the exact rules as a simulator: search simulates the resulting positions,
  detects game end and scores terminal states (p. 16).
- A2: The games are two-player, alternating, deterministic and fully observed, with a final
  win, draw or loss outcome (reader's inference, p. 2, p. 3).
- A3: Training runs at the paper's scale: 5,000 TPUs of self-play, 16 training TPUs, 700,000
  steps of batch 4,096, tens to hundreds of millions of games (p. 4, Table S3, p. 27).
- A4: Matches run on one machine with 4 TPUs at tournament time controls (3 h per game plus 15 s
  per move unless stated) (p. 4, p. 20).
- A5: The action set is discrete and states and moves are laid out on the board's grid (p. 16).

## Claims

- C1: In 1,000 games from the initial position AlphaZero beats Stockfish 8, winning 155 and
  losing 6 (as white 29.0% won, 70.6% drawn, 0.4% lost; as black 2.0%, 97.2%, 0.8%)
  [A1, A2, A3, A4, A5] (p. 5, Fig. 2, p. 7).
- C2: In shogi AlphaZero beats Elmo, winning 91.2% of games overall (98.2% as black, 84.2% as
  white) [A1, A2, A3, A4, A5] (p. 5, Fig. 2, p. 7).
- C3: In Go AlphaZero wins 61% of games against the published AlphaGo Zero (68.9% as white,
  53.7% as black) [A1, A2, A3, A4, A5] (p. 5, Fig. 2, p. 7).
- C4: With less thinking time than the opponent it still beats Stockfish with 1/10 of the time
  (searching about 1/10,000 as many positions) and wins 46% of games against Elmo with 1/100 of
  the time [A1, A2, A3, A4, A5] (p. 5, Fig. 2B, p. 7).
- C5: In chess, strength falls as AlphaZero's time is cut: at 1/30 and 1/100 of Stockfish's time
  its bars show more losses than wins (read off the chart; the text does not say this)
  [A1, A2, A3, A4, A5] (Fig. 2B, p. 7).
- C6: AlphaZero searches about 63k (chess), 58k (shogi) and 16k (Go) positions per second against
  Stockfish's 58.1M and Elmo's 25.1M [A1, A4] (Table S4, p. 27, p. 5).
- C7: During training (Elo from 1 s per move games) it first passes Stockfish after 4 h (300k
  steps), Elmo after 2 h (110k steps) and AlphaGo Lee after 30 h (74k steps)
  [A1, A2, A3, A5] (p. 4, Fig. 1, p. 4).
- C8: Without using Go's symmetries AlphaZero recovers the performance of the symmetry-exploiting
  AlphaGo Zero; it generates about 1/8 as many positions per training step, so needs about eight
  times the wall-clock time of the symmetry-augmented versions [A1, A2, A3] (p. 5, Fig. S1, p. 22).
- C9: Training is repeatable: 6 chess runs of 400,000 steps reach similar Elo, and the authors
  report similar repeatability in shogi and Go [A1, A2, A3] (p. 4, Fig. S3, p. 24).
- C10: A flat move distribution for chess and shogi instead of the plane encoding gave an almost
  identical final result with slightly slower training [A1, A3, A5] (p. 18).
- C11: AlphaZero also wins by a large margin against the latest development Stockfish, Stockfish
  with an opening book, the shogi program Aperyqhapaq and Elmo at 2017 CSA time controls
  [A1, A2, A3, A4] (p. 5, Fig. 2C, p. 7).

## Implementation notes

- Selection is argmax of Q(s,a) + C(s) P(s,a) sqrt(N(s)) / (1 + N(s,a)) with
  C(s) = log((1 + N(s) + c_base) / c_base) + c_init; new edges start at Q = 0 (source: p. 17).
- c_base and c_init are not printed; the pseudocode in the supplementary data, not read here,
  holds them (source: p. 13).
- Positions from parallel self-play games are batched for network evaluation (source: p. 19).
- Match play: move time is 1/20 of the remaining time, no pondering, resignation at value -0.9
  (source: p. 20).
- Games are cut off at 512 steps (chess, shogi, scored as draws) or 722 (Go, Tromp-Taylor)
  (source: p. 17).

## Limitations / open questions

- The paper reports no strength of the policy network without search and no sweep of the number
  of training simulations; 800 is used throughout (reader's observation, p. 19).
- Thinking-time scaling (C4, C5) varies play-time search only; the trained network is fixed.
- The text rounds Table S4's speeds to 60,000, 60 million and 25 million (p. 5, Table S4, p. 27).
- The authors suggest, without testing it, that AlphaZero "may compensate" for evaluating far
  fewer positions by using the network to focus on the most promising variations (p. 5).
- Open question: how much of the strength is the value head and how much the policy head? No
  ablation separates them.

## Related

- related [[schrittwieser2020mastering]]: MuZero keeps this search and training loop and replaces
  the rules with a learned model.
- related [[hubert2021learning]]: extends the same policy iteration to large and continuous
  action spaces by searching sampled actions.
- related [[ye2021mastering]]: EfficientZero applies this family of search and policy/value
  heads with a learned model to Atari 100k.
- related [[cowling2012information]]: MCTS where the state is hidden, outside this paper's fully
  observed games (A2).
- related [[almamun2026placement]]: ablates where a learned model sits in a timed search (prior,
  leaf evaluator).
- related (our setting, untested): a real-time pixel shmup at 15 decisions/s has no exact rules
  simulator for a learned model to match (A1), about 67 ms per decision, one RTX 3080 and a
  16 GB Mac, far below A3 and A4. What may carry over is the shape (policy and value heads, search
  visits as the policy target, outcome as the value target), not the simulation counts or results.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

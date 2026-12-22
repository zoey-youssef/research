---
id: resnick2019backplay
title: "Backplay: \"Man muss immer umkehren\""
authors: [Cinjon Resnick, Roberta Raileanu, Sanyam Kapoor, Alexander Peysakhovich, Kyunghyun Cho, Joan Bruna]
year: 2019
venue: AAAI 2019 Workshop on Reinforcement Learning in Games
url: https://arxiv.org/abs/1807.06919
arxiv: 1807.06919
doi:
pdf_sha256: a2c438686545b0382b64fea2bff0c6b09f74424ed50fdab682e27f2f4b326441
tags: [reverse-curriculum, state-reset, demonstrations, sparse-reward, ppo, pommerman]
area: rl-algorithms
area2: game-agents
status: read
read: 2026-12-21
---

# Backplay: "Man muss immer umkehren"

## TL;DR

Start PPO episodes near the end of one demonstration and move a hand-scheduled start window back.
It wins clearly on sparse-reward Pommerman; in mazes, and with item rewards on 4 maps, simpler
baselines come close or do better.

## Problem

Sparse-reward RL takes very many trials; a single, possibly suboptimal, demonstration and state
resets can shorten it (Sec. 1, p. 1, Sec. 3, p. 3).

## Method

### Setup

- Maze: 24 x 24 grids with 120 walls, +1 at the goal and -0.03 per step, at most 200 steps; 100
  mazes (Sec. 4.2, pp. 6-7, Table 2, p. 7).
- Pommerman free-for-all against three copies of one scripted competition winner: +1 win, -1
  otherwise (sparse), plus 0.1 per item collected (dense); at most 800 steps (Sec. 4.3, pp. 7-8).

### Architecture and sizes

- Maze: 2 convolutions of 32 channels and two 128-unit layers. Pommerman: 4 convolutions, 256
  channels, then 1024 and 512 units (App. A.3, p. 14, App. A.6, p. 16).

### Objective

- PPO with γ 0.99 in the maze and 1.0 in Pommerman, GAE 0.95, entropy 0.01 (App. A.3, p. 14, App.
  A.6, p. 16).

### Training and compute

- Maze: 60 workers, 102,400 interactions per epoch, learning rate 1e-3. Pommerman: learning rate
  3e-4, 72 hours, about 50M frames (App. A.3, p. 14, App. A.6, p. 16).

### Design choices

- Each episode starts at a state drawn uniformly from a window of steps before the demonstration's
  end; windows change at epochs fixed by hand (C6) (Sec. 3, p. 3, App. A.1, p. 13).
- Pommerman 4 maps: windows [0, 32), [24, 64), [56, 128), [120, 256), [248, 512), [504, 800), then
  the true start, at epochs 0, 50, 100, 150, 200, 250, 300 (App. A.1, Table 4, p. 13).

## Assumptions

- A1: The environment can be reset to any state of the demonstration (Sec. 3, p. 3).
- A2: A demonstration's state sequence that is good enough exists; actions aren't needed (Sec. 2,
  p. 2, Table 1, p. 6).
- A3: The start state isn't so random that one demonstration covers little of it (Sec. 3.2, p. 6).
- A4: The demonstration doesn't lead away from much better solutions near the start (Sec. 3.2,
  p. 5, Fig. 2).
- A5: For the analysis only: a state's value depends only on its distance to the goal
  (Sec. 3.1, p. 3).
- A6: For the analysis only: the process projected onto that distance is well described by a Markov
  chain (Sec. 3.1, p. 4).

## Claims

- C1: Under simplifying assumptions on a graph, Backplay's sample cost grows polynomially where
  plain RL's grows exponentially with the graph's diameter [A1, A2, A5, A6] (Sec. 3.1, Thm. 3.1, p. 4).
- C2: Pommerman, sparse reward, 5 seeds: Backplay following the winner learns to win (about 0.75 on
  100 maps and 0.85 on 4 at epoch 800). Its weakest case is following the runner-up on 4 maps, ending
  near 0.5 with a very wide band. Training from the start stays near 0; uniform resets over the
  demonstration stay near 0 on 100 maps but reach about 0.33 following the winner on 4 (read from
  the plots) [A1, A2, A3] (Fig. 3, p. 8).
- C3: With the item reward on 4 maps, plain PPO from the start ends close to Backplay when following
  the winner (about 0.85 against 0.88) and behind it when following the runner-up; on 100 maps it
  still fails (read from the plots) [A1, A2, A3] (Fig. 4, p. 8).
- C4: Maze: plain PPO learns nothing; Backplay and uniform resets both reach the goal within 5 steps
  of optimal on over 90% of mazes; with demonstrations 5 steps longer than optimal, uniform beats
  Backplay (51% against 37% optimal, 98% against 94% within 5) [A1, A2] (Table 2, p. 7).
- C5: In the maze, behavioural cloning imitated the demonstrations perfectly but reward-driven
  training afterwards did not improve on them, for reasons the authors can only guess
  [A2] (Sec. 4.2, p. 7).
- C6: Advancing the window too fast hurts, while too slow only costs time. A high success rate isn't
  needed before advancing: advancing on a success threshold worked but was too slow, and the authors
  guess that enough exposure to the states is what matters. Infrequently, success fell to zero where
  the window moved back to the initial state; some models recovered and others did not (qualitative,
  no numbers) [A1, A2] (App. A.9, pp. 17-18).
- C7: The 100-map agent wins 416 of 1,000 games on 10 held-out maps [A1, A2] (Sec. 4.3, p. 8).
- C8: Maze, against reverse curriculum generation (Florensa et al., no demonstration): it reaches
  within 5 steps of optimal on 51%, 77% and 69% of mazes, Backplay on 100%, 94% and 99% (optimal,
  5- and 10-step-suboptimal demonstrations) [A1, A2] (Table 2, p. 7).
- C9: Agents can outperform the demonstrator: with demonstrations 5 or 10 steps longer than optimal,
  Backplay finds an optimal path on 37% and 54% of mazes [A1, A2] (Table 2, p. 7, Sec. 5, p. 9).

## Implementation notes

- Success falling when the window moves back is described as normal in effective training (source:
  App. A.1, p. 13).

## Limitations / open questions

- The window schedule is hand-tuned; the paper asks for a better rule (Sec. 5, p. 9).
- C7's total doesn't match the ten per-map rates listed beside it, whose mean is 52.9%; the paper
  doesn't say the maps got unequal numbers of games (reader's recount, Sec. 4.3, p. 8).
- Table 6 lists 24, 26, 6, 5, 5 maps at 90% to 50% win, which doesn't fit its own caption (over
  half the maps above 80%, all above 50%); don't quote it (reader's recount, App. A.8, p. 17).
- For maze methods other than Backplay the table reports the best score, not all seeds (Table 2
  caption, p. 7).
- The version read is arXiv v5, headed as under review at ICLR 2019.

## Related

- related [[salimans2018learning]]: the same idea on Montezuma's Revenge, concurrent; it advances
  the start on a success threshold.
- related [[tao2024reverse]]: a later reverse curriculum that advances per demonstration on recent
  successes.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: campos2021behavior
title: "Beyond Fine-Tuning: Transferring Behavior in Reinforcement Learning"
authors: [Víctor Campos, Pablo Sprechmann, Steven Hansen, Andre Barreto, Steven Kapturowski, Alex Vitvitskyi, Adrià Puigdomènech Badia, Charles Blundell]
year: 2021
venue: ICML 2021 Workshop on Unsupervised Reinforcement Learning
url: https://arxiv.org/abs/2102.13515
arxiv: 2102.13515
doi:
pdf_sha256: 0ff04053810c04483fe9776a459340a54884363398738d0a84796093d8263429
tags: [unsupervised-pretraining, policy-transfer, intrinsic-motivation, fine-tuning, atari, r2d2, hard-exploration]
area: exploration
area2: hierarchical-rl
status: read
read: 2026-12-19
---

# Beyond Fine-Tuning: Transferring Behavior in Reinforcement Learning

## TL;DR

Behavior Transfer (BT) keeps a reward-free pretrained policy frozen and uses it to explore while a
new policy learns the task, through random multi-step flights and an extra "ask the old policy"
action. On Atari with R2D2 it beats scratch baselines, most on hard-exploration games.

## Problem

Transfer after unsupervised RL pretraining mostly copies network weights, which speeds up learning
of features but leaves exploration unstructured: fine-tuning a pretrained exploratory policy
quickly forgets its behaviour (Sec. 1, pp. 1-2; Sec. 3, p. 3). The paper asks how to reuse the
behaviour itself, as a black-box policy (Sec. 3, p. 4). The first arXiv version (2021-02-24,
"Coverage as a Principle for Discovering Transferable Behavior in Reinforcement Learning") calls
the method Coverage Pre-training for Transfer (CPT); this note describes the third (2021-06-08),
which calls the transfer method BT.

## Method

### Setup

- Reward-free MDP for a long pretraining stage, then downstream MDPs with the same dynamics and
  different rewards; only interaction with reward is counted as cost (Sec. 2, p. 3).
- Atari, R2D2 agents, 3 seeds (Sec. 5, p. 5). Pretraining 16 B frames; transfer up to 5 B frames
  (1.25 B RL steps), far above the usual 100 k interactions (Sec. 5, p. 6, Fig. 2, p. 6).

### Architecture and sizes

- The Agent57 Q-network: convolutional torso, LSTM, dueling head (Sec. 5, p. 5; App. B, p. 16).
  The paper gives no layer widths.
- The pretrained policy π_p is frozen; the downstream policy is a separate network over the action
  set plus one extra action (Sec. 3, p. 4; Fig. 7, p. 16).

### Objective

- Pretraining maximises the NGU intrinsic reward: per-episode kNN novelty in an inverse-dynamics
  embedding, multiplied by a clipped RND life-long novelty term (Eq. 1, p. 5; App. G, pp. 22-23).
  RND alone is a second pretraining reward (Sec. 5, p. 6).
- Transfer maximises the task reward with Q-learning (Peng's Q(λ), λ = 0.7; pretraining used
  Retrace, λ = 0.95) (Table 1, p. 16).
- Behaviour during transfer: with probability ε_levy at a step, a flight starts and π_p acts for
  its whole length, drawn from a Zeta distribution with µ = 2; otherwise ε-greedy over the
  expanded action set A ∪ {a+}, where a+ takes one action from π_p (Alg. 1, p. 4; Sec. 3, p. 4).
- Choosing a+ has the same outcome as choosing π_p's action, so its return trains both Q values
  (Sec. 3, p. 4); the learner duplicates such transitions (App. F, p. 21).

### Training and compute

- 256 CPU actors, one GPU learner; actors share one policy with different ε (Sec. 5, p. 5;
  App. F, p. 21).
- Sequence length 160 without burn-in, replay of 12.5×10^4 part-overlapping sequences, batch 64,
  Adam at 2×10^-4, discount 0.99, ε_levy drawn log-uniformly from [0, 0.1] (Table 1, p. 16).
- Wall-clock time and hardware beyond this are not stated.

### Design choices

- NGU as the pretraining reward, because it does not vanish over a long pretraining run and gives
  complex behaviour (Sec. 4, p. 5); compared with RND and a constant reward (C1).
- Keep π_p frozen and separate, to prevent forgetting (Sec. 3, p. 4).
- Both flights and the extra action (C6).
- Weight initialisation is orthogonal to BT: partial (torso and LSTM) or full (C8, C9).

## Assumptions

- A1: downstream tasks share the pretraining environment's dynamics and differ only in the reward
  function (Sec. 2, p. 3).
- A2: reward-free interaction is cheap or can be amortised over many tasks, so only interaction
  with reward counts (Sec. 2, p. 3).
- A3: the pretrained policy behaves in an exploratory way (Sec. 3, p. 3).
- A4: a flight can be started from any state and still produce meaningful behaviour (Sec. 7, p. 9).
- A5: the downstream agent is off-policy and learns from experience that π_p collected (Sec. 3,
  p. 4).
- A6: Atari with discrete actions, a distributed R2D2 (256 actors) and billions of frames
  (Sec. 5, p. 5, App. F, p. 20).

## Claims

- C1: Unsupervised NGU policies reach the highest reward-free median human-normalised score on
  Atari-57 (81.72, RND 40.86), and NGU and RND policies end above GPI VISR (8.99) and APT (33.41),
  which also used 100 k supervised interactions [A6] (Sec. 5, p. 6, Fig. 2, p. 6, Table 2, p. 18).
- C2: A longer pretraining improves transfer on Montezuma's Revenge even though the policy's own
  score does not rise; on Pong the score after transfer does not depend on it [A1, A3, A4, A5, A6]
  (Sec. 5, p. 6, Fig. 2, p. 6).
- C3: Without weight transfer, R2D2+BT beats R2D2 and R2D2 with εz-greedy in median
  human-normalised score at 5 B frames: 538.50 (NGU) and 571.57 (RND) against 490.12 and 418.41
  [A1, A3, A4, A5, A6] (Table 3, p. 19, Fig. 3, p. 7).
- C4: The gains are largest on the six hard-exploration games: at 5 B frames median 193.15 (NGU) and
  144.78 (RND) against 103.62 for εz-greedy and 32.49 for R2D2 [A1, A3, A4, A5, A6] (Sec. 5, p. 6,
  Table 3, p. 19).
- C5: The greedy policy's use of the extra action peaks early in training and then decays [A1, A3,
  A4, A5, A6] (Sec. 5, p. 7, Fig. 4, p. 7).
- C6: On 12 games, BT with NGU has median 368 against 196 for R2D2; removing either the extra
  action or the flights lowers it to 224 [A1, A3, A4, A5, A6] (Sec. 5, p. 7).
- C7: One task-agnostic NGU policy per game helps several tasks: on sparse and deceptive-reward
  variants of Ms Pacman and Hero, BT scores above R2D2, εz-greedy and fine-tuning, although π_p
  itself scores low or negative there (e.g. Ms Pacman hard: 7,868 against 4,018 for the next best,
  π_p −898) [A1, A3, A4, A5, A6] (Sec. 5, p. 7, Fig. 5, p. 8, Table 10, p. 27).
- C8: Initialising from the NGU weights speeds early learning with or without BT, with the largest
  gains on dense-reward games; on hard-exploration games weights alone are not enough (median 109.33
  partial, 104.98 full, against 193.15 for BT from scratch) [A1, A3, A4, A5, A6] (Sec. 5, p. 8,
  Table 4, p. 19, Fig. 6, p. 9).
- C9: Partial initialisation (torso and LSTM, random head) does better than full initialisation:
  full-suite median 668.80 against 507.58 without BT and 626.34 against 529.78 with it; the
  authors hypothesise it is more robust to misalignment between π_p and the task [A1, A3, A4, A5, A6]
  (Sec. 5, p. 8, Table 4, p. 19).
- C10: On the modified-reward tasks, pretrained weights often give faster learning but lower end
  scores, while BT is crucial on sparse and deceptive rewards [A1, A3, A4, A5, A6] (Sec. 5, p. 8,
  Fig. 6, p. 9).
- C11: BT combined with NGU weight initialisation adds gains on the hard-exploration games (median
  200.32 with partial init, against 193.15 for BT from scratch and 109.33 for partial init alone)
  but not on the full-suite median, where partial init alone is higher (668.80 against 626.34)
  [A1, A3, A4, A5, A6] (Abstract, Table 4, p. 19).

## Implementation notes

- The flight probability ε_levy is sampled once per episode (source: App. F, p. 21).
- NGU's action-prediction and RND losses use only the last 5 frames of each sampled sequence
  (source: App. F, p. 21).
- Replay prioritisation follows R2D2; sequences never cross episode boundaries (source: App. F,
  p. 21).
- The εz-greedy baseline scores below the published one because this setup uses grey-scale
  frames, frame stacking and a different network and replay size (source: App. B, p. 17).
- No code is linked in the paper (source: assumption from reading the whole PDF).

## Limitations / open questions

- BT assumes flights can be started from any state and still behave meaningfully (Sec. 7, p. 9).
- Handing control to several pretrained policies, or choosing when to hand over, is left to future
  work (Sec. 7, p. 9).
- The abstract says combining BT with fine-tuning gives additional benefits, without saying that
  the full-suite median is an exception (C11) (Table 4, p. 19).
- At 5 B frames the RND variant of BT has a lower mean capped score than εz-greedy (92.03 against
  92.49) (Table 3, p. 19).
- Inconsistency: several cells of the "flights" column in the ablation table equal the full-BT
  column of the 57-game table (asterix, bank heist, ms pacman, pong, up n down), while the ablation
  table's full-BT asterix (618,352.67) differs from it (630,663.91) (Table 6, p. 24; Table 9,
  p. 27).
- The first version differs: its main runs train the new network from random weights (sharing the
  pretrained convolutional torso is shown as an option), it reports CPT beating fine-tuning
  (12-game median 362.88 against 266.02) and a full-suite median of 561.98 at 5 B, against 538.50
  for BT with NGU here (arXiv v1, Fig. 4 and Table 1, p. 6).
- Open question: how much of the gain survives at budgets far below billions of frames. At 1 B
  frames BT with NGU still leads R2D2 (273.49 against 229.75 on the full suite, 100.89 against
  31.07 on hard exploration) (Table 3, p. 19); the first version also reports superhuman scores in
  under 50 M frames with 16 actors and the pretrained torso (arXiv v1, p. 7).

## Related

- uses [[badia2020never]]: the NGU intrinsic reward for pretraining.
- uses [[kapturowski2019recurrent]]: R2D2 as the agent in both stages.
- uses [[badia2020agent57]]: its Q-network.
- uses [[burda2019exploration]]: RND, as NGU's life-long term and as a second pretraining reward.
- uses [[bellemare2016increasing]]: the set of hard-exploration games.
- related [[uchendu2023jump]]: also rolls a fixed prior policy into training episodes, there as a
  start-of-episode guide with a shrinking horizon.
- related [[schwarzer2021pretraining]]: compares against CPT's reward-free median (0.809), quoted
  from the first version; the third keeps 80.92 on the 26-game subset (Table 2, p. 18).
- related [[ecoffet2021return]]: another route to hard-exploration Atari games.
- related (our setting, untested): a frozen scripted or earlier-trained policy could be offered to
  our PPO as flights or as an extra action when a new game version or reward is introduced. PPO is
  on-policy, so the off-policy step (A5) does not carry over as written, and the evidence is at
  billions of Atari frames.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: schaul2016prioritized
title: Prioritized Experience Replay
authors: [Tom Schaul, John Quan, Ioannis Antonoglou, David Silver]
year: 2016
venue: ICLR 2016 (read as arXiv v4)
url: https://arxiv.org/abs/1511.05952
arxiv: 1511.05952
doi:
pdf_sha256: c944277af1beef1567e1d0f9d87a263f2d5a5b272b9d79be94f578ec2191e3b3
tags: [prioritized-replay, experience-replay, importance-sampling, dqn, double-dqn, atari]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Prioritized Experience Replay

## TL;DR

Replays transitions in proportion to their TD-error priority, with importance-sampling correction.
On Atari (human starts) it raises tuned Double DQN's median normalised score from 111% to 128% and
mean from 418% to 551% (proportional variant, 57 games).

## Problem

Uniform replay repeats transitions as often as they were experienced, whatever their value for
learning (Sec. 1, p. 1).

## Method

- Sampling P(i) = p_i^alpha / sum p^alpha (Eq. 1, p. 4); alpha = 0 is uniform.
- Proportional: p_i = |delta_i| + epsilon, sum-tree. Rank-based: p_i = 1/rank(i), sampled by k
  equal-probability segments, one per minibatch element (p. 4, App. B.2.1, pp. 13-14).
- New transitions get maximal priority; priorities update only when replayed (Alg. 1, p. 5).
- Importance weights w_i = (1/N * 1/P(i))^beta, divided by max w, beta annealed linearly to 1
  (Sec. 3.4, p. 5).
- Atari: DQN or tuned Double DQN with only the sampling changed and the step size divided by 4;
  replay 10^6, minibatch 32, one update per 4 transitions, rewards and TD errors clipped to [-1, 1]
  (Sec. 4, p. 6). Double DQN: alpha 0.7, beta 0.5 to 1 (rank); 0.6, 0.4 to 1 (proportional). DQN
  rank-based: alpha 0.5 annealed to 0, beta 0 (Table 3, p. 14).
- Evaluation: human starts, 100 evaluations of 30 minutes of the best agent found in training;
  score (agent - random) / |human - random| (App. B.2.3, Eq. 4, p. 14). Evaluation epsilon: DQN
  0.05, DQN rank-based 0.01, all Double DQN 0.001 (Table 5, p. 15). One training run per game for
  the tables (Table 6, p. 20).

**Table 1** (human starts) (Table 1, p. 7), rows recounted from Tables 6 and 7 (pp. 20-21):

| Agent | Games | Median | Mean | > baseline | > human |
|---|---|---|---|---|---|
| DQN | 49 | 48% | 122% | - | 15 |
| DQN rank-based | 49 | 106% | 355% | 41 | 25 |
| Double DQN (tuned) | 57 | 111% | 418% | - | 30 |
| Double rank-based | 57 | 113% | 454% | 38 | 33 |
| Double proportional | 57 | 128% | 551% | 42 | 33 |

**Reader's recomputation from raw scores** (Table 7, p. 21): all medians and means reproduce (47.5/122.1,
105.5/355.0, 110.7/418.3, 112.9/454.1, 127.6/550.9). DQN has 14 games strictly above 100%; 15 counts
Time Pilot (99.6%, printed as 100%). DQN rank-based vs DQN: 41 wins, 8 ties or losses. Proportional
vs rank-based: 30 wins, 1 tie, 26 losses.

**Video Pinball** has a human score below random; the paper takes the absolute value (p. 14), giving
7221% / 5727% / 7367% for Double DQN baseline / rank / proportional (Table 6, p. 20). Without it
(57-game columns, reader's recount): mean / median 296.8 / 106.3, 359.9 / 111.5, 429.2 / 120.4.

**Against the dueling paper** ([[wang2016dueling]], reader's check): its human-start random, human,
DDQN and "Prior." raw scores equal this paper's random, human, Double DQN baseline and rank-based
Double DQN columns on all 57 games. Its normalised Video Pinball cells differ (1892.3% vs 5727% for
rank-based), so its mean for that column is 386.7% against 454% here.

## Assumptions

- A1: Atari through ALE from pixels, one agent per game, one hyperparameter setting across games
  (Sec. 4, p. 6)
- A2: discrete actions and Q-learning with a replay memory (reader's inference)
- A3: the replay memory's contents are given; only which transitions to replay is chosen (Sec. 3, p. 2)
- A4: human-starts evaluation of the best agent found in training (App. B.2.3, p. 14)
- A5: rewards and TD errors clipped to [-1, 1] (Sec. 4, p. 6)
- A6: Blind Cliffwalk: tabular or linear Q-learning, one rewarding sequence, replay holding all
  action sequences (App. B.1, p. 13)
- A7: MNIST with 99% of digits 0-4 removed from training, test set unchanged (Sec. 6, p. 8)

## Claims

- C1: In Blind Cliffwalk an oracle choosing replay order needs exponentially fewer updates than
  uniform replay [A6] (Fig. 1, p. 3)
- C2: Greedy TD-error prioritization, and both stochastic variants, greatly reduce the updates needed
  in Blind Cliffwalk [A6] (Fig. 2, pp. 3-4)
- C3: Rank-based prioritized DQN beats uniform DQN on 41 of 49 games, median 48% to 106% [A1, A2,
  A4, A5] (p. 7, Table 1)
- C4: Over tuned Double DQN on 57 games, proportional prioritization raises median 111% to 128% and
  mean 418% to 551%; rank-based gives 113% and 454% [A1, A2, A4, A5] (Table 1, p. 7)
- C5: The gain from prioritization is complementary to that from Double Q-learning [A1, A2, A4, A5]
  (p. 7)
- C6: On aggregate learning is twice as fast; rank-based and proportional reach Double DQN's median
  of maximum score at 47% and 38% of training, and of mean score at 41% and 43% [A1, A2, A5]
  (Fig. 4, p. 7)
- C7: The two variants perform similarly in practice, which the authors suspect is due to reward and
  TD-error clipping removing outliers [A1, A2, A5] (Sec. 5, p. 8)
- C8: Prioritization shortens the delay before learning starts on games such as Battlezone, Zaxxon
  and Frostbite [A1, A2, A5] (p. 7)
- C9: Full importance correction (beta = 1) learns more slowly at first than none, with less risk of
  premature convergence and sometimes better ultimate results (the uncorrected run at a quarter of
  the step size), and is on average better than uniform replay, on a few selected games
  [A1, A2, A5] (Fig. 12, p. 19)
- C10: Rank-based prioritization adds 2-4% running time and negligible memory [A1] (App. B.2.1, p. 13)
- C11: On imbalanced MNIST, prioritized sampling (alpha 1, beta 0) with no knowledge of the imbalance
  beats uniform sampling and approaches the informed reweighted baseline (median of 3 seeds) [A7]
  (Sec. 6, Fig. 5, pp. 8-9)
- C12: Using the change in |delta| as priority did not beat |delta| in preliminary tests, and
  asymmetric positive and negative priorities were inconclusive [A1, A2] (App. A, p. 12)

## Implementation notes

- Algorithm 1 uses the Double DQN target and sets p_j = |delta_j| (source: Alg. 1, p. 5)
- The proportional epsilon has no value in the paper (source: assumption)
- Rank-based uses an array binary heap as an approximate sorted array, re-sorted every 10^6 steps
  (source: App. B.2.1, p. 13)
- alpha and beta were searched over the sets in Table 2 (source: Table 2, p. 14)
- Licence: arXiv non-exclusive distribution licence 1.0; this note paraphrases and quotes numbers only
  (source: https://arxiv.org/abs/1511.05952)

## Limitations / open questions

- Mean score is unreliable because Video Pinball dominates it, as the paper says (p. 7).
- Internal inconsistency: the tuning subset is "8 games" in Sec. 4 (p. 6) but App. B.2.2 lists 7
  (p. 14).
- Internal inconsistency: the text says Seaquest reaches human level for the first time (p. 7);
  Table 6 gives at most 97% (p. 20).
- The DQN comparison also changes evaluation epsilon (0.05 vs 0.01) and anneals alpha, not beta, so
  C3 is not a sampling-only change at evaluation (reader's observation, Table 5, p. 15).
- Tables use a single training run per game; Fig. 8 shows substantial variability over 8 seeds on
  selected games (p. 17, p. 20).

## Related

- uses [[vanhasselt2016double]]: the tuned Double DQN baseline and its scores.
- uses [[nair2015massively]]: the human-starts protocol; Gorila scores are tabled.
- extends [[mnih2015human]]: replaces DQN's uniform replay sampling.
- related [[wang2016dueling]]: cited as concurrent work; reuses the rank-based scores.
- related bellemare2016increasing: cited among Atari methods; not on main yet.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

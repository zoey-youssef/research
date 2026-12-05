---
id: nair2015massively
title: Massively Parallel Methods for Deep Reinforcement Learning
authors: [Arun Nair, Praveen Srinivasan, Sam Blackwell, Cagdas Alcicek, Rory Fearon, Alessandro De Maria, Vedavyas Panneershelvam, Mustafa Suleyman, Charles Beattie, Stig Petersen, Shane Legg, Volodymyr Mnih, Koray Kavukcuoglu, David Silver]
year: 2015
venue: ICML 2015 Deep Learning Workshop (read as arXiv v2)
url: https://arxiv.org/abs/1507.04296
arxiv: 1507.04296
doi:
pdf_sha256: b71fd4f22ee71776f4da733fe5fb28485871eda80191da187ef7ebcd1740bff9
tags: [distributed-rl, dqn, atari, evaluation-protocol, human-starts]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Massively Parallel Methods for Deep Reinforcement Learning

## TL;DR

Gorila distributes DQN over parallel actors, learners, replay memories and a parameter server. On 49
Atari games it beats single-GPU DQN on 41 under the human-starts evaluation, which this paper defines,
with up to 6 days of training against 12-14.

## Problem

DQN had only run on one machine, taking 12-14 days on a GPU per Atari game (Sec. 1, p. 1).

## Method

- Four parts: actors with a Q-network copy; replay memory, local per actor or global; learners that
  send gradients; a sharded parameter server applying asynchronous SGD (Sec. 4, pp. 3-4, Fig. 2).
- Experiments use bundled mode: one actor, local replay and learner per bundle (p. 4).
- Stability: gradients older than a threshold are discarded, as are those whose absolute loss exceeds
  the running mean plus several standard deviations; AdaGrad (Sec. 4.2, p. 5).
- Settings: 31 parameter-server machines, 100 learners and 100 actors, replay "D = 1 million
  frames", epsilon 1 to 0.1 over the first million global updates, target sync every 60K parameter
  updates (Sec. 5.1, p. 6). DQN's preprocessing, network and 4-frame action repeat (pp. 5-6).
- Hyperparameters chosen informally on Breakout, Pong and Seaquest; 5 runs per game; each run keeps
  its best periodically evaluated network; the 5 final evaluations are averaged (Sec. 5.2, p. 6).

**Evaluation protocols** (Sec. 5.2, p. 6):
- Null-op starts: 30 episodes, a random number of no-op frames first, until game end or 18,000 frames
  (5 minutes).
- Human starts: 100 starting points per game sampled from a human professional's play; from each,
  play until game end or a total of 108,000 frames (30 minutes) counting the frames the human played
  to reach the start. Only the score the agent itself gains counts; these are averaged.
- Normalisation: 0 = random agent, 100 = professional human. The random agent picks uniformly at
  10 Hz and is evaluated from the same starting states as the agents, for both protocols.

**Recount** (reader's, 49 games, from Tables 3 and 4, 100 * (score - random) / |human - random|):

| Protocol, agent | Mean | Median | >= 75% | >= 100% | Mean, median without Video Pinball |
|---|---|---|---|---|---|
| Human starts, DQN | 122.0 | 47.5 | 19 | 14 | 124.7, 52.0 |
| Human starts, Gorila | 293.0 | 78.0 | 25 | 19 | 259.4, 74.7 |
| Null-op, DQN | 241.2 | 93.5 | 29 | 23 | 193.4, 93.1 |
| Null-op, Gorila | 495.2 | 96.4 | 31 | 24 | 222.7, 92.0 |

The paper reports no means or medians itself. Tables 1 and 2 use the absolute-value denominator, which
matters for Video Pinball, whose human score is below random under human starts (-4.65% DQN, 1904.86%
Gorila) (Table 2, p. 12; Table 3, p. 13).

## Assumptions

- A1: Atari 2600 through ALE, 49 games, one agent per game from pixels, score changes as reward,
  the same hyperparameters across games (p. 5)
- A2: discrete actions (reader's inference)
- A3: the emulator is deterministic, so evaluation needs varied start states (Sec. 5.2, p. 6)
- A4: Gorila bundled mode with 100 actors, 100 learners and 31 parameter-server machines (p. 6)
- A5: human-starts evaluation: 100 professional-play starts, 108,000-frame cap (p. 6)
- A6: null-op evaluation: 30 episodes, 18,000-frame cap (p. 6)
- A7: Gorila trains up to 6 days, single-GPU DQN 12-14 days; the two differ in compute and data
  (p. 6)

## Claims

- C1: Under human starts Gorila DQN beats single-GPU DQN on 41 of 49 games with roughly half the
  training time [A1, A2, A4, A5, A7] (Sec. 6, p. 6)
- C2: Under null-op starts Gorila beats single-GPU DQN on 31 of 49 games [A1, A2, A4, A6, A7]
  (Sec. 6, p. 6)
- C3: Under human starts Gorila's score is double DQN's on 22 games and 5 times higher on 11 [A1, A2,
  A4, A5, A7] (Sec. 6, p. 6)
- C4: Gorila reaches 75% of the human score or more on 25 games under human starts [A1, A2, A4, A5]
  (p. 7)
- C5: Gorila passes single-GPU DQN's best score on 19 games in 6 hours, 23 in 12, 30 in 24 and 38 in
  36, roughly an order of magnitude less wall time [A1, A2, A4, A5, A7] (Fig. 5, pp. 7-8)
- C6: Some games reach their best score within two days, but most keep improving with longer training
  [A1, A4, A5] (p. 8)
- C7: Relative to DQN, Gorila does better under human starts than under null-op starts, which the
  authors take to suggest better generalisation to unseen states; a possible reason offered is the
  many more states seen by 100 actors, not tested [A1, A4, A5, A6] (pp. 6-7, Fig. 4)

## Implementation notes

- Learner targets use the reward alone on terminal states, max over the target network otherwise
  (source: Alg. 1, p. 5)
- The gradient-staleness threshold, the number of standard deviations, the AdaGrad step size,
  minibatch size and discount are not given (source: assumption)
- Licence: arXiv non-exclusive distribution licence 1.0; this note paraphrases and quotes numbers only
  (source: https://arxiv.org/abs/1507.04296)

## Limitations / open questions

- Compute and data are not matched against the DQN baseline (reader's observation, p. 6).
- Internal inconsistency: C3 against Table 2: the DQN-normalised column has 20 games at 200 or more
  and 8 at 500 or more; raw score ratios give 15 and 7 (reader's count, Table 2, p. 12; Table 3,
  p. 13).
- Fig. 4 and the DQN-normalised column set the random score to 0 for games where DQN is below random
  (p. 8).
- Some random scores in Table 3 differ from those Schaul et al. later table for human starts
  (Asteroids 877.1 vs 871.3, Q*Bert 271.8 vs 183.0, Freeway 0.2 vs 0.1), so recomputed percentages
  can differ slightly between papers (reader's comparison, p. 13).

## Related

- extends [[mnih2015human]]: distributes DQN and reuses its setup and baseline scores.
- related [[vanhasselt2016double]]: later evaluates with the human starts defined here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: brown2019extrapolating
title: "Extrapolating Beyond Suboptimal Demonstrations via Inverse Reinforcement Learning from Observations"
authors: [Daniel S. Brown, Wonjoon Goo, Prabhat Nagarajan, Scott Niekum]
year: 2019
venue: ICML 2019 conference
url: https://arxiv.org/abs/1904.06387
arxiv: 1904.06387
doi:
pdf_sha256: 0b77abfb6322ef2748ed42e976c876c63ab3ea93daa25182511d27ea5b3b8243
tags: [reward-learning, ranked-demonstrations, t-rex, atari, learning-from-observation]
area: imitation-from-video
area2: rl-algorithms
status: read
read: 2026-12-21
---

# Extrapolating Beyond Suboptimal Demonstrations via Inverse Reinforcement Learning from Observations

<!-- Read from arXiv v5 (9 Jul 2019, the ICML 2019 camera-ready, 23 pages incl. appendix). -->

## TL;DR

T-REX fits a per-frame reward to ranked observation-only demos (Bradley-Terry loss), then runs PPO.
From 12 early PPO checkpoints per game ranked by true score, it beats the best demo on 7 of 8 Atari
games (Pong still negative, Hero 0), and on 3 of 5 games with human novice demos.

## Problem

Inverse RL looks for a reward that makes the demonstrator look near-optimal, so a poor
demonstrator caps the learned policy; behavioural cloning has the same cap (Sec. 1, p. 1). Methods
that beat a suboptimal demonstrator needed hand-built features, action labels or thousands of
active preference queries (Sec. 2.3, Sec. 2.4, pp. 3-4). The paper asks for a reward that
explains the ranking of demos, so it can extrapolate past the best one (Sec. 1, p. 2).

## Method

### Setup

- Input: m trajectories ranked worst to best, τ1 ≺ … ≺ τm; observations only, no actions and no
  access to the MDP's reward or to the environment during reward learning. The ranking comes from
  any source: ground-truth returns, pairwise human labels, or time order (Sec. 3, p. 4).
- Output: a reward network r̂θ(s) and then a policy trained on it with RL (Sec. 4, p. 4).
- Atari data: 12 full-episode trajectories per game, from PPO checkpoints (every 50 updates;
  Seaquest every 5th; Enduro every 50th from step 3,100), ranked by true return (Sec. 5.2.1, p. 6).
- MuJoCo data: PPO checkpoint trajectories of length 1,000, split into overlapping stages of
  increasing quality (3 for HalfCheetah and Hopper, 2 for Ant) (Sec. 5.1.1, p. 5).

### Architecture and sizes

- Atari reward net: 4 conv layers (7×7, 5×5, 3×3, 3×3; strides 3, 2, 1, 1; 16 filters each,
  LeakyReLU), a 64-unit dense layer, a scalar output; input a stack of 4 frames, pixels in [0,1]
  (Sec. 5.2.2, p. 6). Score, lives and some other game-specific displays are masked (App. D, p. 11).
- MuJoCo reward net: 3 dense layers of 256 ReLU units, an ensemble of 5, outputs normalised by their
  standard deviation, averaged, plus the standard control (torque) penalty (Sec. 5.1.2, p. 5).
- Policy: OpenAI Baselines PPO with default hyperparameters; for Atari the reward is passed through
  a sigmoid (Sec. 5.1.1, Sec. 5.2.2, pp. 5-6).

### Objective

- Pairwise preference probability P(Ĵ(τi) < Ĵ(τj)) as a softmax over the summed predicted rewards
  of the two trajectories; cross-entropy loss over ranked pairs (Eq. 1-3, p. 4).
- Training uses random partial-trajectory pairs rather than full trajectories, giving noisy but
  numerous labels; the partial trajectories carry the label of their full trajectories (Sec. 4, p. 4).

### Training and compute

- Atari: 6,000 subtrajectory pairs of 50-100 observations, Adam at 5e-5 for 30,000 steps; Enduro
  instead 2,000 pairs of down-sampled full trajectories, 10,000 steps (Sec. 5.2.2, p. 6, App. D, p. 11).
  PPO then runs for 50 M frames (Sec. 5.2.2, p. 6), on an NVIDIA TITAN V with 9 workers (App. D, p. 11).
- MuJoCo: 5,000 pairs of length 50, Adam at 1e-4, batch 64, 10,000 steps (Sec. 5.1.2, p. 5).
- Demonstration generation: 500 PPO steps (64,000 simulation steps) for MuJoCo (Sec. 5.1.1, p. 5).

### Design choices

- Subtrajectory pairs where the start of the worse trajectory's piece is not after the start of the
  better one's: reported to beat random subtrajectory pairs, because it removes pairs that compare a
  late part of a worse trajectory with an early part of a better one and favours rewards that grow
  with progress; no numbers are given (Sec. 5.2.2, p. 6; C11).
- Ranking, not matching: the degenerate all-zero reward fits any demos but cannot satisfy a strict
  ranking (Sec. 1, p. 2).
- Masking the score and lives so the net cannot read the reward off the display (App. D, p. 11; C1).
- Ensemble of 5 in MuJoCo against overfitting (Sec. 5.1.2, p. 5).

## Assumptions

- A1: A ranking over the demonstrations is available, from ground-truth returns, human labels or
  time order, and it reflects the true reward (Sec. 3, p. 4).
- A2: Demonstrations are state-only; no action labels are needed for T-REX (Sec. 3, p. 4).
- A3: The reward is a function of the observation (a 4-frame stack in Atari), summed over a
  trajectory (Sec. 4, p. 4, Sec. 5.2.2, p. 6).
- A4: Atari demonstrations are 12 full episodes per game from early PPO checkpoints (trained on the
  true reward), ranked by ground-truth score (Sec. 5.2.1, p. 6).
- A5: The reward net does not see the score or lives display (App. D, p. 11).
- A6: Features correlated with ranking are also correlated with the true reward outside the
  demonstrated range, so that extrapolation works (reader's inference, Sec. 5.2.3, p. 7).
- A7: Policy evaluation uses the game's ground-truth score, and PPO runs on the learned reward for
  50 M frames (Sec. 5.2.2, p. 6).
- A8: Ranking noise is modest: in Hopper up to about 15% of pairwise errors (Sec. 5.3, p. 7).
- A9: In MuJoCo the policy trains on the learned reward plus the standard hand-written control
  (torque) penalty, not on the learned reward alone (Sec. 5.1.2, p. 5).
- A10: MuJoCo demonstrations are checkpoints of a PPO agent trained on the true reward, sorted into
  stages of increasing quality (Sec. 5.1.1, p. 5).
- A11: In C8 the rankings come from Mechanical Turk workers' pairwise labels, not from ground truth
  (Sec. 5.3, p. 7, App. F.2, p. 14).

## Claims

- C1: On 8 Atari games, with demos that are early PPO checkpoints ranked by true score, T-REX beats
  the best demonstration on 7 (all but Hero, where it scores 0): more than double on Beam Rider
  (3,335.7 vs 1,332), Breakout (221.3 vs 32), Enduro (586.8 vs 84) and Q*bert (32,345.8 vs 800);
  Seaquest 747.3 vs 600, Space Invaders 1,032.5 vs 600, and Pong −2.0 vs −6 (still a negative
  score). Best average over 3 seeds, 30 trials each [A1, A2, A3, A4, A5, A7] (Table 1, p. 7).
- C2: T-REX beats both BCO and GAIL on 7 of 8 games; on Hero BCO scores 2,167 against 0. GAIL
  uses actions and was trained on 10 demos from the best-demo checkpoint; BCO and T-REX get all 12
  demos without actions. BCO is below the average demo on every game [A1, A2, A4, A7] (Table 1, p. 7).
- C3: In MuJoCo, T-REX beats the best demo in all three stages of HalfCheetah (46.90, 61.56, 143.40
  vs 12.52, 44.98, 89.87) and Hopper (15.13, 10.10, 15.80 vs 3.70, 5.40, 7.95), and in Ant stage 1
  (4.93 vs 1.56) but not stage 2 (7.34 vs 54.64); it beats BCO and GAIL except Hopper stage 2
  (GAIL) and Ant stage 2 (BCO). Hopper stage 3 reaches 15.80 against 15.94 for PPO on the true
  reward [A1, A2, A3, A9, A10] (Table 1, p. 12, Fig. 2, p. 5).
- C4: The learned reward extrapolates, with predicted return tracking ground truth beyond the
  demos' range, in Beam Rider, Breakout, Enduro, Seaquest and Space Invaders; less in Pong,
  Q*bert and Hero [A3, A4, A5, A6] (Fig. 4, p. 8, Sec. 5.2.3, p. 7).
- C5: Where it falls short: on Pong the reward overfits the suboptimal demos and prefers longer
  games that end without a significant win or loss; on Hero T-REX scores nothing, which the authors
  attribute to poor extrapolation and a more complex game. On Q*bert the learned reward also
  extrapolates poorly (Fig. 4), yet PPO beats the demo by finding a repeatable way to score,
  inducing Coily (an enemy) to jump off the edge, a behaviour not in the demos; the paper reports
  this as a surprise, not as an exploit of the reward [A3, A4, A5, A6] (Sec. 5.2.3, p. 7).
- C6: On real novice human demos from the Atari Grand Challenge data (12 per game, ranked by game
  score), T-REX beats the best human demo on Q*bert (6,869.2 vs 875), Space Invaders (1,092 vs
  470) and Video Pinball (20,000.2 vs 4,210) but not on Montezuma's Revenge (0 vs 2,600) or Ms
  Pacman (550.7 vs 1,360) [A1, A2, A3, A5, A7] (Table 3, p. 15, Sec. 5.2.4, p. 7, App. F.1, p. 14).
- C7: In Hopper stage 1, performance degrades gracefully with pairwise ranking noise, and T-REX is
  relatively robust to about 15% pairwise errors, in the authors' words (mean over 9 runs per noise
  level) [A3, A8, A9, A10] (Fig. 5, p. 8, Sec. 5.3, p. 7).
- C8: With rankings from Amazon Mechanical Turk (6 labels per pair, majority vote, ties and "Not
  Sure" dropped), label accuracy against ground truth ranges 58.6-88.1% over the 8 games, and T-REX beats the best demo on 5 of 8 games (Beam Rider, Breakout, Q*bert,
  Seaquest, Space Invaders), failing on Enduro, Hero and Pong [A2, A3, A4, A5, A7, A11] (Table 4, p. 15,
  Sec. 5.3, pp. 7-8).
- C9: Ranking by the time order in which PPO produced the MuJoCo demos, with no explicit ranking,
  gives results the paper calls comparable to ground-truth ranking on most stages (e.g. HalfCheetah
  stage 3 154.67 (std 57.43) vs 143.40 (std 3.84) with true ranks); the paper also says it beats BCO and
  GAIL on all stages except Ant stage 2 (see Limitations) [A1, A2, A3, A9, A10]
  (Fig. 5, p. 8, Table 1, p. 12, Sec. 5.3.1, p. 8).
- C10: Against DQfD with active preference queries (DQfD+A, Ibarz et al.): T-REX needs at most 66
  comparisons (12 demos) against DQfD+A's 3.4K queried labels and 4-7 action-labelled demos, but
  DQfD+A's demos are on average 38 times better than T-REX's. The paper says T-REX surpasses
  DQfD+A on Q*bert and Seaquest; Table 2 also has T-REX ahead on Breakout (221.3 vs 85) and DQfD+A
  ahead on Beam Rider (4,100 vs 3,335.7), Enduro (1,200 vs 586.8), Hero (35,000 vs 0) and Pong
  (19 vs −2.0); DQfD+A surpasses its demos on 3 of 9 games [A1, A2, A4] (Table 2, p. 15, App. E, p. 13).
- C11: Pairing a random piece of the worse trajectory with a piece of the better one that starts no
  earlier trains better rewards than random subtrajectory pairs; the paper states this without a
  table [A3] (Sec. 5.2.2, p. 6).

## Implementation notes

- Code and videos: https://github.com/hiwonjoon/ICML2019-TREX (source: footnote 1, p. 1, App. A, p. 11).
- Mask the game score, lives and other counters before the reward net: score area black, plus
  per-game masks (Beam Rider sector and enemy count, Enduro dashboard, Seaquest divers and oxygen,
  Hero power and inventory) (source: App. D, p. 11).
- Enduro needs full down-sampled trajectories (every x-th frame with x in 3-6, after cropping 0-5
  initial frames), as short partial trajectories could not score (source: App. D, p. 11).
- Normalise each MuJoCo ensemble member by its standard deviation, average, add a control penalty
  (source: Sec. 5.1.2, p. 5); Atari passes the output through a sigmoid before PPO (source: Sec. 5.2.2, p. 6).
- Sticky actions and no-op starts are not stated for the T-REX Atari runs (source: assumption).
- The reward net sees a stack of 4 frames with pixels in [0,1] (source: Sec. 5.2.2, p. 6).

## Limitations / open questions

- Reported Atari numbers are the best of 3 PPO seeds, each averaged over 30 trials (Table 1, p. 7),
  so a single run's expected value is lower than the table's.
- GAIL's hyperparameters were tuned on Breakout and Pong with expert demonstrations, and it was
  given only 10 demos (Sec. 5.2.3, p. 7, Sec. 5.2.2, p. 6).
- The text says human-label accuracy was 63-88% (Sec. 5.3, p. 8), but Table 4 lists 58.6% for Enduro
  (p. 15).
- Table 2 lists T-REX's best demos as 1,188 (Beam Rider) and 33 (Breakout), Table 1 as 1,332 and 32
  (Table 1, p. 7, Table 2, p. 15); and the text names Q*bert and Seaquest as the DQfD+A wins but
  Table 2 also has Breakout (App. E, p. 13).
- Fig. 5 (left): the mean falls from about 13.5 at 100% correct to about 7 at 85%, with wide
  intervals, though above the best demo's 3.70; figure readings are approximate (Fig. 5, p. 8).
- Table 1 (MuJoCo) has GAIL at 12.63 above time-ordered T-REX at 11.17 on Hopper stage 3, while
  the text says the time-ordered policies beat BCO and GAIL on all stages except Ant stage 2 (Table 1,
  p. 12, Sec. 5.3.1, p. 8).
- The paper admits T-REX cannot yet handle maze-like games with several objectives (Montezuma's
  Revenge, Ms Pacman, Hero) (App. F.1, p. 14).
- Atari demos are early PPO checkpoints ranked by true score, and DQfD+A's demos were on average 38
  times better (App. E, p. 13); human novices are the only non-synthetic case (5 games), and time
  order, which the paper calls a noisy ranking, is tested only on MuJoCo (Sec. 5.3.1, p. 8).
- Open question (reader's): the paper's reward could still read residual game information
  (unmasked indicators); the attention maps suggest it attends to game objects (App. G, pp. 14-23),
  but no test with a shuffled display is given.
- Open question (reader's): how much of the Atari gain is due to evaluating the learned policy on
  the ground-truth score with a reward that is monotone in progress?
- Open question (reader's): the only shooters tested are Beam Rider, Seaquest and Space Invaders;
  no vertically scrolling shooter is tested.

## Related

- related [[aytar2018youtube]]: also builds an RL reward from demo video without actions; this paper
  says that reward only imitates, while T-REX's ranking-based reward extrapolates (Sec. 2.4, p. 3).
- related [[zakka2021xirl]]: also an RL reward from action-free demonstrations, via embedding
  distance to the goal rather than a ranking.
- related [[ng1999policy]]: cited for how hard reward design is and how it can lead to unintended
  behaviour (Sec. 1, p. 1, Sec. 2.3, p. 3).
- related [[hester2018demonstrations]]: the DQfD method that DQfD+A (the baseline in Table 2) extends;
  it needs action-labelled demonstrations (App. E, p. 13).
- related [[klissarov2024motif]]: also a reward model fitted to pairwise preferences, over NetHack
  messages with an LLM as labeller instead of ranked demos.
- related [[ma2024eureka]]: another route to a task reward without a hand-written one, by LLM-written reward code.
- related (our setting): untested, reader's view. A game-general reward needs a ranking over
  episodes. Ranking our own checkpoints by in-game score already uses the score as the signal, so
  it is not reward-free. Routes that are closer: human recordings (C6, 3 of 5 games, but ranked by
  game score in the paper's data), human pairwise rankings (C8, 5 of 8, label accuracy 58.6-88.1%),
  or time order (C9, MuJoCo only, no Atari result). The evidence on shooters is three games
  (Beam Rider, Seaquest, Space Invaders) with 12 demos each. The one farming-like risk the paper
  reports is Pong's preference for longer games (C5); it reports no exploit of the learned reward
  on Q*bert. Christiano et al. 2017 (christiano2017deep) is the interactive version of the idea.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

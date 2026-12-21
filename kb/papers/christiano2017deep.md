---
id: christiano2017deep
title: "Deep Reinforcement Learning from Human Preferences"
authors: [Paul F Christiano, Jan Leike, Tom B Brown, Miljan Martic, Shane Legg, Dario Amodei]
year: 2017
venue: NeurIPS 2017 conference
url: https://arxiv.org/abs/1706.03741
arxiv: 1706.03741
doi:
pdf_sha256: 4c2b5a0ff6f9cd6696d3e9c8263efbbe701123d4fa09f22bf28d6ef861b73a2a
tags: [reward-learning, human-preferences, bradley-terry, atari, mujoco, reward-hacking]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Deep Reinforcement Learning from Human Preferences

<!-- Read from arXiv v4 (17 Feb 2023, 17 pages incl. appendix). -->

## TL;DR

Fits a reward network to a human's (or oracle's) comparisons of 1-2 second clips of the agent's
behaviour while the agent trains on that reward. 700 labels nearly match RL on true reward
on 8 MuJoCo tasks; on 7 Atari games 3,300-5,500 labels work well on some games and fail on others.

## Problem

Many tasks have no well-specified reward, and a simple proxy reward is optimised in ways that miss
what we want (Sec. 1, p. 1). Using human feedback directly as reward is too expensive for RL that
needs hundreds or thousands of hours of experience, and demonstrations are hard to give for some
behaviours (Sec. 1, pp. 1-2). The paper wants a way for non-experts to specify a goal by comparisons,
using feedback on a small fraction of the agent's experience (Sec. 1, p. 2).

## Method

### Setup

- At each step the agent gets an observation and sends an action; no environment reward is
  given. A human compares two trajectory segments (short clips) and says which is better, equal, or
  can't tell; "can't tell" pairs are dropped (Sec. 2.1, Sec. 2.2.2, pp. 3-5).
- Three asynchronous processes: the policy trains on the predicted reward; pairs of segments from its
  trajectories are sent for comparison; the reward predictor is fitted to all comparisons so far
  (Sec. 2.2, p. 4, Fig. 1, p. 2).
- Clip length: 1-2 s; 25 timesteps (1.7 s at 15 fps with frame skip) in Atari, 1.5 s (15-60
  timesteps) in MuJoCo (Sec. 2.2.2, p. 5, App. A.1, App. A.2, pp. 14-15).
- Variable-length episodes are removed, so termination cannot leak information: the Gym MuJoCo
  tasks' terminations become a penalty, and in Atari life-loss and episode-end signals are not sent
  to the agent (App. A, p. 14). With synthetic oracle feedback in Atari, episode ends are replaced
  by a penalty in all games except Pong, which the agent must learn (App. A, p. 14).

### Architecture and sizes

- Policy: A2C (synchronous A3C) for Atari, TRPO for MuJoCo (Sec. 2.2.1, p. 4).
- MuJoCo predictor: 2 layers of 64 leaky-ReLU units; Atari predictor: 4 conv layers (7×7, 5×5, 3×3,
  3×3; strides 3, 2, 1, 1; 16 filters, batch norm, dropout 0.5), a 64-unit dense layer and a scalar,
  on 84×84 frames, 4 stacked (App. A.1, p. 14, App. A.2, p. 15).
- An ensemble of 3 predictors, each normalised; the estimate is their average (Sec. 2.2.3, p. 5, App. A, p. 14).

### Objective

- Bradley-Terry: P̂[σ1 ≻ σ2] = exp Σ r̂(σ1) / (exp Σ r̂(σ1) + exp Σ r̂(σ2)), with cross-entropy loss
  against the human label distribution μ (Eq. 1, Sec. 2.2.3, p. 5).
- Modifications: 10% chance the human answers uniformly at random; 1/e of the data held out for
  validation with ℓ2 regularisation tuned so validation loss stays 1.1-1.5 × training loss; dropout
  in some domains (Sec. 2.2.3, p. 5).
- Predicted rewards normalised to zero mean and constant standard deviation before the RL step
  (Sec. 2.2.1, p. 5).

### Training and compute

- Labels: MuJoCo 350-1,400 synthetic, 700 for the ablations, 750 human; Atari 3,300, 5,600, 10,000
  synthetic and 5,500 human. Contractors answered in 3-5 s per query, 30 minutes to 5 hours of
  human time per run (Sec. 3.1, p. 6, Fig. 2, Fig. 3, pp. 7-8).
- Atari: 50 M timesteps, 16 workers; the predictor trains asynchronously on about 1 label per 10 RL
  timesteps over a buffer of the last 3,000 labels (App. A.2, p. 15).
- Cost: about one day on 16 CPUs and one K80 GPU, roughly $25 of compute, against about 5 hours of
  labelling (about $36 at US minimum wage) for 5,000 labels (footnote 6, p. 11).

### Design choices

- Short clips rather than single frames or whole trajectories: single frames need far more
  comparisons and longer clips give more context per query (Sec. 3.3, p. 10; C8).
- Comparisons rather than scores: humans are more consistent and, on continuous control, regression
  to scores works worse (Sec. 3.3, p. 10; C7).
- Ensemble disagreement picks the queries; the paper calls it crude and says it hurts in some tasks
  (Sec. 2.2.4, p. 6; C9).
- Labels are collected during training and their rate annealed (about 1/T), because with an offline
  predictor maximising the partial reward can lead to bizarre behaviour (Sec. 3.3, pp. 9-10; App. A, p. 14; C6).
- 25% (MuJoCo) or 500 (Atari) comparisons from a random initial policy, and 200 epochs of Atari
  predictor pretraining, so the first policy is not trained on an untrained predictor (App. A, p. 14,
  App. A.1, App. A.2, pp. 14-15).

## Assumptions

- A1: Preferences are generated by a latent per-step reward summed over a clip (Bradley-Terry), with
  at most a constant 10% chance of random answers (Sec. 2.2.3, p. 5).
- A2: A human (or oracle) can judge which of two 1-2 s clips is better, given a 1-2 sentence goal
  description, and Atari raters first play the game for 5 minutes (Sec. 3.1, p. 6, App. B.2, p. 16).
- A3: The agent can be queried during training and labels arrive continuously while it learns
  (Sec. 2.2, p. 4).
- A4: Episode termination is not informative: variable-length episodes and life-loss signals
  are removed (App. A, p. 14).
- A5: The Atari score display is blanked out in the predictor's input (and the Beam Rider enemy
  ship count and the Enduro speedometer) (App. A.2, p. 15).
- A6: The Atari reward depends on the last 4 observations, MuJoCo's on observation and action
  (Sec. 2.1, footnote 1, p. 4).
- A7: The policy learner is a policy-gradient method (A2C, TRPO), chosen as robust to a
  non-stationary reward (Sec. 2.2.1, p. 4).
- A8: Atari rewards are clipped to [−1, 1], so comparisons carry mainly the sign (Sec. 3.3, p. 10, App.
  A.2, p. 15).
- A9: Learning is judged against the true task reward (oracle labels) or by qualitative goals (Sec.
  2.1, p. 4, Sec. 3.1, p. 6).
- A10: In Atari, the synthetic oracle ranks clips by the true score plus an episode-end penalty
  (all games except Pong) that the agent must learn (App. A, p. 14).

## Claims

- C1: On 8 MuJoCo tasks, 700 synthetic-oracle labels nearly match RL on the true reward and 1,400
  labels do slightly better, perhaps because the learned reward is better shaped; training on a
  learned reward is less stable with higher variance [A1, A3, A4, A6, A7, A9] (Sec. 3.1.1, Fig. 2, p. 7).
- C2: Real human feedback on MuJoCo is typically only slightly less effective than synthetic
  (from half as efficient to equal depending on the task), and on Ant it beats the oracle because
  humans were asked to prefer an upright robot, a useful shaping; the human runs are single runs, and
  an author gave the Reacher and Cheetah feedback [A1, A2, A3, A4, A6, A7] (Sec. 3.1.1, Fig. 2, p. 7).
- C3: On 7 Atari games, Beam Rider and Pong with 3,300 synthetic labels match or come close to RL;
  Seaquest and Q*bert eventually come near RL but learn more slowly; Space Invaders and Breakout
  never match RL but "improve substantially", with Breakout at 20 or, with enough labels, 50. Fig. 3
  readings, approximate, at 50 M steps: Q*bert about 11,000-13,000 with 5.6k-10k labels and about
  4,500 with 3.3k against about 16,000 for RL; Seaquest only the 10k-label run reaches RL's level
  (about 1,800); Space Invaders about 800-900 against about 3,000; Breakout 20-50 (text) against
  about 600 for RL [A1, A3, A4, A5, A6, A7, A8, A9, A10] (Sec. 3.1.2, Fig. 3, pp. 7-8).
- C4: Human Atari feedback (5,500 labels, one run) is typically similar to or slightly worse than
  synthetic feedback with the same labels and often comparable to synthetic with 40% fewer; it fails
  to beat the first Q*bert level, and on Enduro, where A3C does not learn and synthetic labels
  fail, human labels reward progress such as passing cars and outperform A3C, comparable to
  DQN [A1, A2, A3, A4, A5, A6, A7, A8] (Sec. 3.1.2, Fig. 3, p. 8).
- C5: Novel behaviours learned with the authors' feedback: a Hopper backflip in 900 queries in under
  an hour; Half-Cheetah moving forward on one leg in 800 queries in under an hour; keeping alongside
  other cars in Enduro with about 1,300 queries and 4 M frames, where the agent stays almost exactly
  even with other cars for a substantial fraction of the episode although it "gets confused by
  changes in background" [A1, A2, A3, A4, A6, A7] (Sec. 3.2,
  Fig. 4, pp. 8-9).
- C6: Because the occupancy distribution is non-stationary, a predictor trained on labels gathered
  only at the start (no online queries) captures only part of the true reward, and maximising it
  "can lead to bizarre behavior"; on Pong offline training "sometimes" leads the agent to avoid
  losing points but not to score, which "can" result in extremely long volleys. The figures do not
  show a uniform failure: in Fig. 6 the no-online-queries Pong curve averages roughly +13, and in
  Fig. 5 it is the best Ant curve [A1, A3, A10] (Sec. 3.3, pp. 9-10, Fig. 5, Fig. 6).
- C7: For continuous control, predicting comparisons worked much better than regressing to total
  rewards (the "target" ablation); in Atari, with clipped rewards, neither was consistently better
  [A1, A8, A10] (Sec. 3.3, p. 10, Fig. 5, p. 9, Fig. 6, p. 10).
- C8: Single frames instead of 1-2 s clips gave large drops on continuous control (not tested on
  Atari); longer clips were significantly more helpful per clip and less per frame, human
  evaluation time being roughly linear in clip length for longer clips [A2, A6] (Sec. 3.3, p. 10,
  footnote 5).
- C9: Choosing queries by ensemble disagreement is a crude approximation that, in some tasks,
  impairs performance relative to random queries [A1, A3] (Sec. 2.2.4, p. 6).
- C10: Feedback is needed on less than 1% of the agent's interactions and, by the authors' cost
  estimate, human labelling for an Atari run (about $36) costs about as much as the compute (about
  $25), so further sample-efficiency gains hit diminishing returns [A1, A2, A3, A9] (Abstract, p. 1,
  Sec. 4, p. 10, footnote 6, p. 11).

## Implementation notes

- Use an ensemble of 3 predictors, trained on bootstrap samples of the label database, with a
  1/e hold-out; draw 10 times more candidate pairs than are shown and show the maximum-variance ones
  (source: Sec. 2.2.3, p. 5, App. A, p. 14).
- Normalise predicted rewards to unit standard deviation (MuJoCo) or 0.05 (Atari), since the scale is
  arbitrary (source: App. A.1, p. 14, App. A.2, p. 15).
- Atari trains the predictor on only the last 3,000 labels in a loop, so new labels keep weight as the
  count grows (source: App. A.2, p. 15).
- MuJoCo: TRPO with γ = 0.995, λ = 0.97, entropy bonus 0.01 (0.001 for swimmer); Atari A2C with
  entropy β = 0.01, learning rate 0.0007 decayed to zero by 80 M steps, γ = 0.99 (source: App. A.1, p. 14,
  App. A.2, p. 15).
- Label rate after T frames: 2·10^6/(T + 2·10^6) in MuJoCo, 5·10^6/(T + 5·10^6) in Atari (source:
  App. A.1, p. 14, App. A.2, p. 15).
- Contractor instructions per game and task, plus "play 5 minutes first" for Atari (source: App. B,
  pp. 15-17).
- Atari environment wrappers: 0-30 no-ops, frame max-pool, 4-frame stack, frame skip 4, reward clip
  (source: App. A.2, p. 15).

## Limitations / open questions

- The authors note that the Atari method has more difficulty matching RL than the MuJoCo tasks
  (Sec. 3.1.2, p. 7), and human feedback failed on Q*bert, perhaps because short clips are confusing
  (Sec. 3.1.2, p. 8).
- Human feedback runs are single runs; the MuJoCo oracle curves average 5 runs, Atari oracle 3
  (Fig. 2, Fig. 3, pp. 7-8). The Reacher and Cheetah human feedback came from an author, not contractors
  (Fig. 2, p. 7).
- Fig. 2's legend says 750 human queries while the text says 700 labels (Sec. 3.1.1, p. 6, Fig. 2, p. 7).
- The Atari text speaks of 350, 700 or 1,400 synthetic queries (Sec. 3.1.2, p. 7), while Fig. 3's legend
  has 3.3k, 5.6k and 10k labels (Fig. 3, p. 8).
- Open question (reader's): the Atari life-loss handling is described two ways: no life-loss or
  episode-end signal reaches the agent (App. A, p. 14), yet the wrapper list includes life loss
  ending an episode "but not resetting the environment" (App. A.2, p. 15).
- Open question (reader's): the synthetic oracle answers exactly by the true reward (Sec. 3.1, p. 6);
  the 10% random-answer rate is the predictor's model of a human (Sec. 2.2.3, p. 5). No result tests a
  labeller who is systematically wrong, so exploitation of a biased labeller is not measured.
- Open question (reader's): query cost scales with clip length and the number of games; there is no
  number for one reward model shared across games.

## Related

- related [[brown2019extrapolating]]: replaces online preference queries by a fixed set of ranked
  observation-only demos with the same Bradley-Terry loss; compares against DQfD+A, which
  adds this paper's active preference learning to DQfD.
- related [[ng1999policy]]: the paper attributes gains to a "better shaped" learned reward (C1,
  C2); the potential-based theorem says which shaping can't change the optimal policy.
- uses [[mnih2016asynchronous]]: A3C in synchronous form (A2C) is the Atari learner (Sec. 2.2.1, p. 4).
- related [[hester2018demonstrations]]: cited as bootstrapping RL from demonstrations (Sec. 1.1, p. 3),
  a route that needs action-labelled demos instead of comparisons.
- related [[klissarov2024motif]]: the same preference-to-reward-model recipe, with an LLM as the
  labeller of NetHack message pairs instead of a human (reader's reading of its note).
- related (our setting): untested, reader's view. It runs on Atari without a per-game reward, but it
  needs a labeller (hundreds to thousands of labels per game, C1, C3, C4) and falls well short of RL
  on several games, Space Invaders and Breakout among them (C3). Its offline-predictor failure (C6)
  shows that a learned reward may need labels or checks as the agent's behaviour shifts, which bears
  on any game-general reward. A fixed-weight outcome reward could play the labeller's role, as the
  synthetic oracle does, but then one could train on that reward directly; the paper gives no
  reason a learned model would do better except shaping (C1, C2). Not tested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: nachum2018hierarchical
title: "Data-Efficient Hierarchical Reinforcement Learning"
authors: [Ofir Nachum, Shixiang Gu, Honglak Lee, Sergey Levine]
year: 2018
venue: NeurIPS 2018
url: https://arxiv.org/abs/1805.08296
arxiv: 1805.08296
doi:
pdf_sha256: 2c69b72c17cb317996b88b51443460b35fa10e9c5373754620e1ea1a1bed082f
tags: [hierarchical-rl, goal-conditioned, off-policy, td3, continuous-control]
area: hierarchical-rl
area2:
status: read
read: 2026-12-19
---

# Data-Efficient Hierarchical Reinforcement Learning

## TL;DR

HIRO trains two policy levels off-policy: the high one sets state-change goals, the low one is
rewarded for reaching them, and old goals are relabelled. In 10M steps it does far better than
its HRL baselines on Ant navigation and pushing tasks.

## Problem

Hierarchical RL methods mostly need task-specific design and on-policy training, which costs many
environment samples (Sec. 1, p. 2). Off-policy training of the higher level is non-stationary,
because the lower-level policy it commands keeps changing (Sec. 1, p. 2, Sec. 3.3, p. 5).

## Method

### Setup

- Continuous control: state s in R^ds, action a in R^da, unknown reward and transitions (Sec. 2,
  p. 3).
- Tasks on a simulated MuJoCo ant: Gather (apples +1, bombs −1), Maze, Push and Fall; 500-step
  episodes; navigation reward is negative L2 distance to a target (Sec. 5, p. 7, App. B, p. 13).

### Architecture and sizes

- The higher-level policy picks a goal g every c steps; in between a fixed function
  h(s, g, s') = s + g − s' keeps the same absolute target (Sec. 3.1, p. 4, Eq. 2, p. 5).
- The lower-level policy acts on (s, g) (Sec. 3.1, p. 4).
- Goals cover the positional observations only: root position and joints (Sec. 3.2, p. 5).
- Both levels use TD3 with the TD3 networks at layer sizes (300, 300) (App. C.1, p. 14).

### Objective

- Lower-level reward: −‖s + g − s'‖₂ (Eq. 3, p. 5), trained with a goal-conditioned DDPG-style loss
  (Eq. 4, p. 5) under TD3 (Sec. 2.1, p. 3).
- Higher level: transitions (s, g, sum of c rewards, s') with g relabelled to the candidate that
  makes the logged low-level actions most likely, log-probability proportional to minus half the
  summed squared action error (Eq. 5, p. 6). Candidates: the old goal, s' − s, and 8 samples from a
  Gaussian at s' − s with standard deviation half of half the goal range, clipped (Sec. 3.3, p. 6,
  App. C.3, p. 15).

### Training and compute

- 10M environment steps, 10 seeds (Table 1, p. 7). γ 0.99; Adam, actor 1e-4, critic 1e-3; τ 0.005;
  buffers of 200,000; low level updated every step, high level every 10 steps; reward scale 1.0
  (low) and 0.1 (high); exploration noise σ 1.0 on both (App. C.2, p. 14).
- Evaluation every 50,000 steps over 50 episodes (App. C.4, p. 15). Hardware: not stated.

### Design choices

- Raw observations as goals instead of a learned goal embedding, so the low level gets a reward
  signal from the start (C7, C11) (Sec. 3.2, p. 5).
- Off-policy relabelling of high-level actions (C4) (Sec. 5.2, p. 9).
- Joint training instead of a pre-trained, frozen low level (C5) (Sec. 5.2, p. 9).
- Relabelled candidates over importance weighting (C10) (App. A, pp. 12-13).

## Assumptions

- A1: Actions are continuous and both levels are trained with a deterministic-policy off-policy
  algorithm with Gaussian exploration (Sec. 2, p. 3, Sec. 3.3, p. 6).
- A2: The observation is a low-dimensional, fully observed state vector (App. D.1, p. 15).
- A3: Some observation dimensions, here positions and joint angles, make meaningful goals when
  compared by L2 distance (reader's inference, Sec. 3.2, p. 5).
- A4: The task's difficulty is locomotion plus simple object interaction in simulation, with
  distance-based or apple-and-bomb rewards (reader's inference, App. B, p. 13).

## Claims

- C1: Best policy within 10M steps (mean ± standard error, 10 seeds), Ant Gather / Maze / Push /
  Fall: HIRO 3.02 ± 1.49 / 0.99 ± 0.01 / 0.92 ± 0.04 / 0.66 ± 0.07; best other on each: SNN4HRL
  1.92 ± 0.52, FuN cos similarity 0.16 ± 0.33, FuN transition PG 0.56 ± 0.39, FuN cos similarity
  0.07 ± 0.22 [A1, A2, A3, A4] (Table 1, p. 7).
- C2: A single non-hierarchical policy makes almost no progress on these tasks, unlike HIRO
  [A1, A2, A3, A4] (Sec. 5.2, p. 9, Fig. 4).
- C3: HIRO needs only a few million environment steps, a few days of real-time interaction, to do
  well on the navigation tasks [A1, A2, A3, A4] (Abstract, Fig. 4, p. 8).
- C4: The off-policy correction gives a significant benefit on Ant Push and Ant Fall; without it the
  hierarchy still does quite well on the easier tasks [A1, A2, A3, A4] (Sec. 5.2, p. 9, Fig. 4).
- C5: Pre-training the low level for 2M steps and freezing it hurts on the harder navigation tasks
  and helps significantly on Ant Gather [A1, A2, A3, A4] (Sec. 5.2, p. 9, Fig. 4).
- C6: Relabelling low-level goals at random speeds up early training, but performance soon plateaus
  [A1, A2, A3] (Sec. 5.2, p. 8, Fig. 4).
- C7: Adding FuN's components (learned goal representation, transition policy gradient, cosine
  reward) does not learn well; except on Gather, HIRO is significantly better, and the learned
  representation gives almost no progress [A1, A2, A3, A4] (Sec. 5.1, p. 8, Table 1).
- C8: VIME is the only baseline competitive with HIRO, only on Ant Gather and only with much more
  experience (25M+ transitions) [A1, A2, A4] (App. D.3, p. 16, Fig. 5).
- C9: Continuous-action variants of option-critic did not work on these tasks [A1, A2, A4]
  (Sec. 5.1, p. 8, App. D.4, p. 17).
- C10: In preliminary experiments, plain importance correction of the high-level target is unbiased but too high-variance to
  work here, and the model-based relabelling variants did not beat action relabelling [A1, A2]
  (App. A, pp. 12-13).
- C11: Rewarding the low level on raw observation changes, not a learned representation, lets it
  learn before the task reward supervises the high level, and gives substantially better results
  [A2, A3] (Sec. 3.2, p. 5).

## Implementation notes

- The goal period c and the minibatch size are not stated in the paper (source: Sec. 3.1, App. C,
  pp. 4, 14).
- Code: the paper points to tensorflow/models, research/efficient-hrl (source: footnote 2).
- Goal ranges: ±10 for relative x, y, ±0.5 for z, ±1 for torso orientation, limb ranges from
  ant.xml; low-level actions ±30 (source: App. C.1, p. 14).

## Limitations / open questions

- The authors call the results still far from perfect and ask for better stability (Sec. 6, p. 9).
- The off-policy correction is approximate, and C5 suggests it leaves room (Sec. 5.2, p. 9).
- Reader's observation: HIRO's Gather interval (3.02 ± 1.49) overlaps SNN4HRL's (1.92 ± 0.52), though
  the text calls HIRO best (Table 1, p. 7).
- Reader's observation: the FuN comparisons are the authors' variants of HIRO, not FuN itself
  (Sec. 5.1, p. 7).
- Reader's observation: Push and Fall use one fixed target each, and Maze is evaluated on one, so
  generalisation over goals is not measured there (App. B.2, p. 14).
- Open question: how well does the idea carry to pixel observations and discrete actions? Neither is
  tested.

## Related

- related [[vezhnevets2017feudal]]: FuN, the manager-worker design it compares against and whose
  learned goal space it replaces with raw state (Sec. 4, p. 6).
- related [[hafner2022director]]: a later goal-setting hierarchy, from pixels with learned goals.
- related [[bacon2017option]]: option-critic, extended to continuous actions as a baseline that did
  not work (C9).
- related [[hejna2020morphological]]: reuses a goal-emitting high level across bodies, retraining the
  goal-reaching low level.
- related (our setting, untested): weak. It assumes a vector state whose entries are goals and
  continuous actions; our games are pixels and discrete buttons, so only the relabelling idea
  would carry over.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

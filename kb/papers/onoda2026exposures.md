---
id: onoda2026exposures
title: "How Many Exposures Does a World Model Need? Learning Mechanics in Unseen Games at Test Time"
authors: [Ku Onoda, Haruto Kawano, Shota Takashiro, Kohei Hayashi]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2611.12324
arxiv: 2611.12324
doi:
pdf_sha256: f4126d132b036aac8306c29307585859027f4cd617c03d0b46e92b94b09144bc
tags: [world-model, test-time-training, arc-agi-3, pretraining, games, evaluation, transfer]
area: world-models
area2: generalization
status: read
read: 2026-12-21
---

# How Many Exposures Does a World Model Need? Learning Mechanics in Unseen Games at Test Time

## TL;DR

Scores, per game rule, how fast a next-frame model learns unseen ARC-AGI-3 puzzle games. Pretraining
on other games plus a weight update after every move averages 73.8% over a rule's first 100 uses,
against 36.8% from random weights and 18.4% pretrained but not updated.

## Problem

Task score mixes learning the rules with exploration and finding the goal, and whole-frame or
changed-cell accuracy is dominated by frequent effects; nothing measured how much experience a world
model needs to predict each rule of a new game (Sec. 1, p. 2, Sec. 4, p. 3).

## Method

### Setup

- Games: turn-based, deterministic, 64x64 grids in 16 colours; actions are up to five keys, a cell
  click and in some games undo (Sec. 3, p. 3).
- MechEval: an annotator reverse-engineered from the game programs logs which of 69 "mechanics" fire
  at each step and which cells they change, in 20 of the 25 public games; 279 human recordings, up
  to the first completion of level 2: 29,893 transitions, about 107 per recording (reader's
  division) (Sec. 4, p. 3, Table 4, p. 14).
- A model predicts each next frame of a recording before training on it (Sec. 4, p. 3). Metrics:
  LCA@k, the mean accuracy on a mechanic's changed cells over exposures 0 to k; Reached@k, the share
  of mechanics whose LCA stays at or above 70% from k on (Sec. 4, p. 4).

### Architecture and sizes

- WARC: a vision transformer from VARC (width 512, 10 blocks, 8 heads) on the last 3 frames and
  actions, actions entering through adaptive layer norm; 35.3M parameters, 15.8M of them in the
  adaptive layer norm and 3.1M in the patch embedding (Table 6, p. 18, App. B, p. 13).

### Objective

- Per-cell cross-entropy of the next frame (Eq. 5, p. 4).

### Training and compute

- Pretraining: three folds of the 25 games; each model trains on human recordings of the 16 or 17
  games outside its fold, 90k to 123k transitions, each in 51 augmented copies, 30 epochs, 13 to
  20 h per fold on six GPUs (App. B, p. 13, Table 7, p. 18).
- Test time: per recording, from the pretrained checkpoint, 20 gradient steps after every valid
  transition on batches of 8 from recent and replayed ones, rotations as augmentation; all
  parameters (App. B, p. 18). One RTX PRO 6000 (Table 7, p. 18).

### Design choices

- Three frames of history and actions through adaptive layer norm (Fig. 9, p. 19).
- No task token: removing it did not lower accuracy in preliminary tests (Sec. 5.2, p. 4).
- Update after every transition (C5); update all parameters (C6); weights rather than a recurrent
  state (C2).
- The test-time recipe was picked on the 5 public games outside MechEval (App. B, p. 18).

## Assumptions

- A1: deterministic, discrete, turn-based grid games whose frame shows nearly the whole state
  (Sec. 3, p. 3, Sec. 8, p. 8)
- A2: the model is scored on recorded human trajectories and chooses no actions (Sec. 4, p. 3)
- A3: compute between actions is unbounded (20 gradient steps per transition on a workstation GPU)
  (reader's inference, App. B, p. 18)
- A4: pretraining and test games come from one benchmark with a shared grid, palette and action set,
  designed so that each game is novel (Sec. 1, p. 2, Sec. 6.1, p. 5)
- A5: a mechanic recurs within a recording, so it can be learned from its earlier uses (Sec. 4, p. 3)

## Claims

- C1: On unseen games WARC brings half of the 69 mechanics to the 70% criterion within 36 exposures
  and 62% within 100, more than twice the share of any baseline (AdaJEPA, DreamerV3, episodic
  retrieval, an LLM) [A1, A2, A3, A4, A5] (Sec. 6.2, p. 5, Fig. 2, p. 5)
- C2: LCA@10 / LCA@100 in percent: WARC 53.1 / 73.8; the same pretrained model with no test-time
  updates 17.5 / 18.4; with a recurrent state instead of updates 21.5 / 23.8; updates from random
  weights 16.4 / 36.8 [A1, A2, A3, A4, A5] (Table 1, p. 6)
- C3: Averaged per recording instead of on recording-averaged curves, the LCA@100 figures are lower
  for WARC (63.2) and from scratch (27.2) and unchanged frozen (18.4)
  [A1, A2, A3, A4, A5] (Table 9, p. 22)
- C4: When the transitions in which one target mechanic fires are kept out of the replay buffer,
  with the number of updates unchanged, its accuracy stays close to the frozen model's (32 target
  mechanics) [A1, A2, A3, A5] (App. F, p. 29, Fig. 21, p. 29)
- C5: At a fixed number of gradient steps, updating every 5 transitions instead of every one gives
  LCA@10 49.6 and LCA@100 72.6 [A1, A2, A3, A5] (Table 2, p. 7)
- C6: Updating only part of the model gives LCA@10 / LCA@100 of 55.3 / 72.2 with rank-64 LoRA
  (3.3M added parameters), 47.2 / 69.5 with the last two blocks and 43.5 / 63.9 with only the
  adaptive layer norms (15.8M of 35.3M parameters) [A1, A2, A3, A4, A5] (Table 2, p. 7, App. F, p. 28)
- C7: After updating, a change seen before is predicted much better than a new one: LCA@100 96.2 for
  repeated moves, 90.4 from a new position, 71.4 in a new direction; 72.9 for repeated clicks, 52.8
  at a new cell, 34.3 on a new object [A1, A2, A3, A5] (Table 10, p. 27)
- C8: Having learned how an object moves, the updated model at first predicts it moving through an
  obstacle: at the first blocked moves 58% of cells that should stay are predicted unchanged,
  against 89% for the frozen model [A1, A2, A3, A5] (App. E, p. 26, p. 27)
- C9: In closed-loop play on the 20 games within 1,000 actions, ranking a graph explorer's untried
  actions with WARC raises level-1 clears from 30.0% (explorer alone) to 46.0% and the official
  efficiency score from 0.17 to 0.52 on a 0-100 scale; frozen WARC gives 32.0% and 0.21, the true
  next frame 61.0% and 1.44 [A1, A3, A4] (Table 3, p. 7)
- C10: With five games held out and a model variant, after 1,000 test-time transitions exact-frame
  error (frames with any wrong cell) falls as pretraining games are added from 2 to 20, while
  changed-cell error falls from 35.2% to 31.5% with 8 games and then flattens. At similar data
  sizes more games give lower exact-frame error than more recordings per game, except at the
  smallest size; before updating no model predicts more than 3% of frames exactly (one pretraining
  seed) [A1, A2, A3, A4] (App. G, p. 30, Fig. 22, p. 30)

## Implementation notes

- Click positions are rotated with the frames and the four movement keys relabelled, which assumes
  the keys move in four directions (source: App. B, p. 18)
- Code (source: authors' code github.com/third-intelligence/WARC, not read here)

## Limitations / open questions

- One benchmark of deterministic, discrete grid games; per-step updating is untested on continuous
  or stochastic dynamics (Sec. 8, p. 8).
- Reaching the criterion on recorded transitions is weaker than learning the rule; the action
  selector is hand-designed (Sec. 8, p. 8). Goal inference is not measured (Sec. 8, p. 8).
- The study of pretraining scale used a recipe tuned on its five evaluation games (App. G, p. 30).
- 21 of the 69 mechanics are step or budget bars, 19 of which reach the criterion, against 18 of the
  31 direct key and click mechanics (Table 5, p. 14, Fig. 12, p. 23, Fig. 14, p. 24).
- Open question: would a tuned from-scratch recipe close part of the gap in C2? The test-time recipe
  was selected with pretrained fold models (App. B, p. 18) (reader's question).
- Open question: there is no arm that fits only a small per-game code; C6's smallest part is still
  millions of parameters (reader's observation).

## Related

- related [[xu2023crosstask]]: pretraining world models on other games, scored by play on Atari.
- uses [[hafner2024mastering]]: DreamerV3's world model is a baseline.
- related [[gao2025adaworld]]: world models adapted to unseen environments from few interactions.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: sun2019realtime
title: Real-time Policy Distillation in Deep Reinforcement Learning
authors: [Yuxiang Sun, Pooyan Fazli]
year: 2019
venue: NeurIPS 2019 workshop (ML for Systems)
url: https://arxiv.org/abs/1912.12630
arxiv: 1912.12630
doi:
pdf_sha256: 3f5a5c6b402f3d0009a6bde67bc624faf2f756706a1499dc97d2c58f41a0ede8
tags: [distillation, policy-distillation, online-distillation, dqn, atari, model-compression, reverse-kl]
area: distillation-compression
area2: rl-algorithms
status: read
read: 2026-12-07
---

# Real-time Policy Distillation in Deep Reinforcement Learning

<!-- Read: arXiv v1 (29 Dec 2019), all 6 pages. Venue: arXiv's comment (the Workshop on ML for
Systems at NeurIPS 2019); the p. 1 footer names NeurIPS 2019. This note paraphrases. -->

## TL;DR

Trains a DQN teacher and smaller students at once on the teacher's replay (loss: KL plus own DQN).
On 7 Atari games, students of 3.7-25% of the parameters often stay near the teacher's score; on 3
games one of 1.7% reaches 79-100% (mean).

## Problem

Policy distillation after the teacher has converged takes long, fails on some games, and is
limited by student capacity (Abstract, Sec. 1, p. 1).

## Method

### Setup

Atari 2600, 7 games (Ms.Pacman, Q*bert, Beamrider, Pong, Space Invaders, Breakout, Enduro). Only
the teacher acts; its experience goes into a replay buffer, and each iteration teacher and
student(s) train on the same sampled batch, updating independently (Sec. 2, p. 2, Sec. 3, p. 4).
Several students of different sizes share one teacher in the same graph (Sec. 3, p. 4). Settings
are DQN's except for the null-op option (Sec. 3, p. 4).

### Architecture and sizes

DQN-style, each model with a target and a prediction network (Sec. 2, p. 2). Written as
{three conv filter counts, FC units}, with compression ratio by total parameters (Sec. 3, p. 4,
p. 5):
- Teacher {32, 64, 64, 512}.
- Net1 {16, 32, 32, 256}, 25.2%. Net2 {16, 16, 16, 128}, 6.7%. Net3 {16, 16, 16, 64}, 3.7%.
- Net4 {8, 8, 16, 64}, 3.2%. Net5 {8, 16, 8, 64}, 1.7%.

### Objective

- Teacher: the DQN Bellman loss (Eq. 2, p. 2).
- Student: `L_KL + L_DQN`, with no weighting coefficient (Eq. 3, p. 2). `L_KL` is the KL from
  `softmax(q^T/τ)` to `softmax(q^S/τ)` (Eq. 1, p. 2).
- "Imitation" target: the teacher's target network picks the next action, the student's target
  network values it, `r + γ Q^S(s', argmax_a Q^T(s', a))`. "No-imitation" uses the student's
  own max, in the form of Eq. 4 (Eq. 4-5, Sec. 2.1, pp. 2-3).
- Reverse-KL (RKL) variant: reverse cross-entropy minus the student's entropy, in place of the
  forward KL (FKL) (Eq. 6, Sec. 2.2, p. 3).

### Training and compute

100 epochs of 25,000 updates; evaluation after every epoch on up to 30 episodes. Average training
time 200 hours per experiment; hardware not stated (Sec. 3, p. 4).

### Design choices

- Distil while the teacher trains, instead of afterwards (C1).
- Keep a "self-learning" DQN loss in the student, argued as extra guidance when distillation is
  uninformative; no ablation of the term is reported (Sec. 2, p. 2).
- Imitation target (C6).
- Reverse KL under high action uncertainty (C4, C7).

## Assumptions

- A1: Discrete actions, with a value-based (DQN) teacher whose Q-values the student reads (Sec. 2,
  p. 2)
- A2: Teacher and student train at the same time on one replay buffer filled by the teacher's
  actions only (Sec. 2, p. 2)
- A3: The student has the environment's rewards and computes its own DQN loss on that data
  (Eq. 3, p. 2)
- A4: Atari 2600 games with DQN's training and evaluation settings except the null-op option
  (Sec. 3, p. 4)
- A5: Scores are percentages of the teacher's score; "Max" compares maxima over training and
  "Mean" averages the percentages of the last 10 of 100 epochs (Sec. 3, p. 4)
- A6: Students use the imitation target (Table 1, p. 4)
- A7: Students are smaller DQN-style networks seeing the same input as the teacher (reader's
  inference, Sec. 3, p. 4)

## Claims

- C1: The abstract states that distilling while the teacher trains cuts distillation time to half
  the original or less [A1, A2] (Abstract, p. 1)
- C2: Real-time distillation with the imitation target gives almost 100% distillation on most
  games, especially in mean values, and also lets extremely small students reach expert-level
  skill [A1, A2, A3, A4, A5, A6, A7] (Abstract, Sec. 3, p. 1, p. 4)
- C3: Forward-KL mean percent of teacher for Net1 / Net2 / Net3 (25.2 / 6.7 / 3.7%): Ms.Pacman
  112.0 / 92.3 / 58.2, Q*bert 234.0 / 320.7 / 101.9, Beamrider 35.8 / 37.0 / 15.91, Pong
  97.5 / 100.7 / 99.1, Space Invaders 95.1 / 100.5 / 95.4, Breakout 100.1 / 97.3 / 91.1, Enduro
  116.4 / 105.1 / 120.3 [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 4)
- C4: Reverse-KL mean percent of teacher for Net1 / Net2 / Net3: Ms.Pacman 112.9 / 111.5 / 99.2,
  Q*bert 306.7 / 229.3 / 233.7, Beamrider 108.6 / 83.6 / 59.1, Pong 113.3 / 114.4 / 100.5, Space
  Invaders 93.7 / 97.4 / 98.4, Breakout 106.9 / 101.3 / 107.7, Enduro 104.0 / 104.3 / 103.6
  [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 4)
- C5: Real-time distillation is less affected by student capacity; even the smallest of Net1-3
  (Net3, 3.7%) performs comparably to Net1 [A1, A2, A3, A4, A5, A6, A7] (Sec. 3, pp. 4-5)
- C6: On Ms.Pacman, Space Invaders and Breakout with forward KL, the imitation target improves
  distillation for Net4 and Net5. Percent of teacher Max/Mean, imitation vs no-imitation. Net4:
  Ms.Pacman 91.7/74.8 vs 81.0/63.9, Space Invaders 99.8/116.4 vs 94.9/106.6, Breakout 96.3/102.2
  vs 81.0/103.0. Net5: Ms.Pacman 96.0/79.1 vs 84.4/73.7, Space Invaders 94.2/86.0 vs 87.9/89.3,
  Breakout 92.1/100.4 vs 87.5/100.0 [A1, A2, A3, A4, A5, A7] (Table 2, Sec. 3, p. 5)
- C7: Forward vs reverse KL matters by game: games more aware of state values, such as Space
  Invaders, are less affected, while games where each action decides the outcome, such as
  Ms.Pacman, distil better with reverse KL when uncertainty is high; the paper says the reverse-KL
  runs verify its benefit [A1, A2, A3, A4, A5, A6, A7] (Sec. 2.2, Sec. 3, pp. 3-5)
- C8: When all actions are near equiprobable in the teacher, the reverse-KL gradient depends only
  on the student's entropy, so a catastrophically degraded teacher affects the student less
  [A1] (Eq. 7, Sec. 2.2, p. 3)
- C9: Policies distil to student models with compression ratios up to 1.7% of the parameters
  (smallest) with full distillation in most games [A1, A2, A3, A4, A5, A7] (Abstract, p. 1)

## Implementation notes

- The temperature τ is not given (source: assumption; check the DQN-distillation value of
  [[rusu2016policy]], which applies it to the teacher only).
- Replay size, batch size, optimiser and exploration follow DQN (source: Sec. 3, p. 4,
  [[mnih2015human]]).
- The student's DQN term and the KL term are added with weight 1 each (source: Eq. 3, p. 2).
- Which settings the RKL runs share with the FKL runs is read as all but the KL direction,
  including the imitation target (source: Table 1, p. 4).

## Limitations / open questions

- The PD columns are quoted from [[rusu2016policy]] as "only as a rough reference": different
  training length, and its own evaluation protocol. The paper sets RTPD's mean beside PD's single
  figure, labelled Max (Table 1, Sec. 3, p. 4).
- No seeds, standard deviations or absolute scores are reported (Table 1, Table 2, pp. 4-5).
- Reader's recount of Table 1 means at or above 100%: FKL 4, 4 and 2 of 7 games for Net1, Net2,
  Net3; RKL 6, 5 and 4 of 7. Reverse KL has the higher mean in 15 of 21 game-size pairs
  (Table 1, p. 4).
- Reader's recount of Table 2: imitation is higher on 6 of 6 Max values and 4 of 6 Mean values
  (Table 2, p. 5).
- The smallest students are evaluated on only 3 games, and some are well below the teacher
  (Ms.Pacman means 74.8 and 79.1), which limits C9's "most games" (Table 2, p. 5).
- Mean and Max disagree sharply (Q*bert FKL Net2: Max 76.5, Mean 320.7). Open question: did the
  teacher's score fall late in training, making the percentages large (Table 1, p. 4)?
- Training stopped at 100 epochs for compute reasons; more iterations after the teacher converges
  may help (Sec. 3, p. 4).
- C1's time saving rests on epoch count: no timing comparison is tabulated or measured (reader's
  observation, Sec. 3, p. 4).
- C5's "comparable to Net1" has large gaps in Table 1 (reader's reading, means, Net3 vs Net1). FKL:
  Ms.Pacman 58.2 vs 112.0, Beamrider 15.91 vs 35.8, Q*bert 101.9 vs 234.0. RKL is closer except
  Beamrider 59.1 vs 108.6 and Q*bert 233.7 vs 306.7 (Table 1, p. 4).
- Reader's check of Eq. 7: for a uniform teacher, the gradient of the reverse KL by the student's
  logit would be p_i (ln p_i + H) / τ, which is not the printed form; no derivation is given
  (Eq. 7, p. 3).

## Related

- extends [[rusu2016policy]]: runs distillation during teacher training and adds a student DQN
  loss; its net1-3 sizes and results are the comparison.
- uses [[mnih2015human]]: DQN teacher, architecture and settings.
- uses [[vanhasselt2016double]]: the double-estimator idea behind the imitation target.
- related [[hinton2014distilling]]: cited only among image-classification distillation techniques
  (prediction regression); the loss used here is credited to [[rusu2016policy]].
- related [[green2019distillation]]: also distils Atari policies into students of about 25% and 6-7%,
  from a finished PPO teacher where this one distils during DQN training.
- related [[parisotto2016actor]]: cited among prior policy distillation methods.
- related [[czarnecki2019distilling]]: student here is fed only teacher-sampled data, one cell of
  its sampling-policy taxonomy.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: tao2024reverse
title: "Reverse Forward Curriculum Learning for Extreme Sample and Demo Efficiency"
authors: [Stone Tao, Arth Shukla, Tse-kai Chan, Hao Su]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2405.03379
arxiv: 2405.03379
doi:
pdf_sha256: eaf9baa1ad22fa3c6afa360d9eea44d5cd274fd1247b2106d994986bd737dfc3
tags: [reverse-curriculum, state-reset, demonstrations, sparse-reward, sac, manipulation]
area: rl-algorithms
area2: exploration
status: read
read: 2026-12-21
---

# Reverse Forward Curriculum Learning for Extreme Sample and Demo Efficiency

## TL;DR

Start episodes near the end of each demonstration and walk the start back as the agent succeeds,
then train from the normal starts. Large gains from 5 demonstrations on MetaWorld and ManiSkill2,
small ones on Adroit; needs state resets.

## Problem

Sparse-reward RL with few demonstrations: earlier methods need many demonstrations or fail to
explore (Sec. 1, p. 2).

## Method

### Setup

- 21 fully observed manipulation tasks in MetaWorld, Adroit and ManiSkill2; reward +1 on success
  states, 0 otherwise; 5 demonstrations in the main results (Sec. 5, p. 7).
- Needs simulator state resets to demonstration states (Sec. 6, p. 9).

### Architecture and sizes

- Soft Actor-Critic with 10 critics; actor and critic MLPs of 256, 256, 256 (App. C, p. 21).

### Objective

- Standard SAC, with half of each batch from an offline buffer: the demonstrations in stage 1, a new
  offline buffer filled with stage 1's data in stage 2 (Sec. 4.1, p. 4, Sec. 4.2, p. 5, App. C,
  p. 21).

### Training and compute

- γ 0.99 on most tasks, 0.9 on some ManiSkill2 tasks and 0.95 on PlugCharger; update-to-data ratio
  10; reverse step δ of 4 or 8 demonstration steps; advance after the last m = 3 frontier episodes
  all succeed (App. C, p. 21, p. 22).
- Time to 90% success on three MetaWorld tasks: 104 to 180 GPU minutes on an RTX 2080, 38 to 47
  with faster settings (App. D, Table 6, p. 22).

### Design choices

- One reverse curriculum per demonstration, each with its own start step t_i (C3) (Sec. 4.1, p. 5).
- A demonstration is drawn with probability t_i / T_i, so those that have progressed less are drawn
  more; the reset is t_i plus a geometrically distributed offset (Sec. 4.1, p. 5).
- A demonstration's start moves back by δ only when the last m episodes started exactly at its
  frontier all succeeded (Sec. 4.1, p. 5).
- Episode time limit set from the steps the demonstration still needs, 1 + (T_i - t) / φ (C3)
  (Sec. 4.1, p. 5).
- Stage 2 keeps the networks, resets the online buffer, keeps stage 1's data as the offline buffer
  and samples normal starts, favouring those that succeed sometimes (Sec. 4.2, pp. 5-6).

## Assumptions

- A1: The simulator can be reset to any state in a demonstration (Sec. 6, p. 9).
- A2: Demonstrations succeed, so starting at their end gives reward at once (Sec. 4.1, p. 5).
- A3: Success is a clear event, and reward is 0 otherwise (Sec. 3.1, p. 3).
- A4: Demonstration start states are close to the normal start distribution (Sec. 4.2, p. 6).
- A5: The learner is off-policy and replays demonstration data (Sec. 4, p. 4).

## Claims

- C1: With 5 demonstrations and 1M steps (ManiSkill2 2M), mean success or score is: Adroit 62.3
  against RLPD's 56.4, MetaWorld 95.2 against 65.7, ManiSkill2 70.5 against 0.0
  [A1, A2, A3, A4, A5] (Fig. 1, p. 1, Sec. 5.1, p. 7).
- C2: PlugCharger with 10 demonstrations and 10M steps reaches 39.4% success, RLPD 0.0%; in
  PegInsertionSide and PlugCharger one seed fails [A1, A2, A3, A4, A5] (Fig. 1, p. 1, Fig. 4, p. 7).
- C3: ManiSkill2, 5 demonstrations, steps (×10^4) to about 100% success from the demonstrations'
  start states: uniform resets over demonstration states never within 100, one shared curriculum
  41.5 ± 10.8, per-demonstration 33.5 ± 3.0 without and 24.1 ± 5.9 with the dynamic time limit (95%
  intervals, 5 seeds). The shared curriculum also has another advance rule, the mean success of the
  last v episodes passing a threshold (v tuned) [A1, A2, A3, A5] (Sec. 5.2, Table 1, p. 8, p. 9).
- C4: With very few demonstrations the forward stage matters: it helps on PickCube with 1, StackCube
  with 5 or fewer and PegInsertionSide with 10 or fewer [A1, A2, A3, A4, A5]
  (Sec. 5.2, Fig. 5, p. 8).
- C5: In the ManiSkill2 demonstration ablation, the forward curriculum without the reverse stage
  stays at 0 except with 20 demonstrations, where it reaches about 100% on PickCube and about 33% on
  StackCube (PegInsertionSide stays at 0; read from the plots) [A1, A3, A5] (Fig. 5, p. 8).
- C6: On PegInsertionSide the demonstration set matters: one of the five sets gave no success in the
  main run, and 2 of 5 new seeds solve it with that set. Over 30 seeds with their own demonstration
  sets, 1 fails to pass 80% after 6M steps [A1, A2, A3, A5] (App. A.1, p. 14, App. A.2, pp. 15-16).
- C7: Weak cases: on the two easier Adroit tasks RFCL ends below RLPD, close on door (about 78
  against 82) but well short on pen (about 52 against 77); with 1 demonstration StackCube stays at 0
  and PegInsertionSide near 0 (read from the plots) [A1, A2, A3, A4, A5] (Fig. 5, p. 8,
  Fig. 8, p. 15).

## Implementation notes

- To reuse the curriculum: keep a start pointer per demonstration, draw demonstrations in
  proportion to how much is left, and advance on a short run of successes at the frontier
  (source: Sec. 4.1, p. 5, App. C, p. 21).
- Code: github.com/stonet2000/rfcl, not opened (source: p. 10).

## Limitations / open questions

- Stated: needs state resets, so training is in simulation (Sec. 6, p. 9).
- The ablation is on ManiSkill2 with 5 seeds, and the intervals of the shared and per-demonstration
  curricula overlap (41.5 ± 10.8 against 33.5 ± 3.0) (reader's observation from Table 1).
- The shared-curriculum row of C3 differs from the per-demonstration rows in two ways, what is
  shared and the advance rule (reader's observation).
- All learners are off-policy SAC; the paper does not test the curriculum with an on-policy learner.

## Related

- extends [[salimans2018learning]]: a reverse curriculum from demonstration states, here one per
  demonstration and followed by a forward stage.
- related [[uchendu2023jump]]: JSRL reaches intermediate starts by rolling a guide policy, with no
  state reset; it is one of the baselines.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

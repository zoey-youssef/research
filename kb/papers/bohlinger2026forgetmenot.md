---
id: bohlinger2026forgetmenot
title: "Forget-Me-Not: Long-horizon Visual Memory for Humanoid Control with Large-Scale Reinforcement Learning"
authors: [Nico Bohlinger, Jan Peters, Carmelo Sferrazza]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.12774
arxiv: 2612.12774
doi:
pdf_sha256: 5cc0f46795dc24b0dc5ca5a0ab65fa268eb48779a9f04e3ab15d08b76d709eca
tags: [visual-memory, ppo, transformer-xl, attention-eviction, humanoid, pomdp, auxiliary-losses]
area: memory
area2: rl-algorithms
status: read
read: 2026-12-17
---

# Forget-Me-Not: Long-horizon Visual Memory for Humanoid Control with Large-Scale Reinforcement Learning

## TL;DR

A PPO humanoid policy from depth images with a Transformer-XL memory that evicts by accumulated
attention, tags entries with age and estimated pose, and adds auxiliary heads. It nears a privileged
oracle and remembers terrain for minutes, where recurrent and sliding-window baselines fail.

## Problem

Humanoid policies must remember what left the camera's view seconds or minutes ago, but long
Transformer contexts are costly across thousands of environments, recurrent states compress
everything, and Transformer-XL's first-in-first-out memory and short rollouts cap the horizon
(Sec. I, pp. 1–2).

## Method

### Setup

- A POMDP: proprioception, a task command and a 72×42 depth image at 10 Hz; joint position targets
  at 50 Hz; Unitree G1 (Sec. III, p. 3, App. A, p. 12).

### Architecture and sizes

- A CNN (16, 32, 32 channels) and a memory encoder make one 256-wide latent per camera frame; a
  6-layer, 8-head Transformer-XL reads memory; a residual 50 Hz encoder bypasses it; an MLP head
  (512, 256, 128) outputs the action mean; 6.72M policy parameters (Sec. III-A, p. 3, Table II,
  p. 12, Table IV, p. 14).
- Memory: 40 recent entries (4 s) plus 160 long-term ones. An entry's score is decayed and
  increased by the mean first-layer attention it receives at each frame; an entry leaving the recent
  window replaces the lowest-scoring long-term entry only if its score is higher. Half-life 132 s
  (stones), 25 s (tracking) (Sec. III-B, pp. 3–4, Eq. 3, App. A, p. 12).
- Each entry carries log(age) minus a learned offset, and its pose in the robot's current frame,
  updated by a separate GRU odometer (Sec. III-B, p. 4, Sec. III-D, p. 5).

### Objective

- PPO's clipped loss plus weighted auxiliary losses predicting privileged targets (velocity, height
  samples, task and box state, contacts) from the memory readout; the odometer has its own
  supervised loss and gets no policy gradient (Eq. 5, p. 5, Sec. III-D, p. 5).

### Training and compute

- 8192 environments, rollouts of 512 steps (10.24 s), 4 epochs of 32 minibatches, 6000 iterations,
  25.2 billion steps; γ 0.99, GAE λ 0.7 (stones) or 0.95 (tracking), clip 0.1; MuJoCo XLA with the
  Warp backend, 8 L40S GPUs, 50–65 hours, two seeds (Sec. IV-B, p. 6, Table III, p. 13).

### Design choices

- Attention-based eviction and pose tags: removing either costs the most capacity (C6).
- Transformer memory rather than a fixed-size state (C7).
- Logarithmic age tag to extrapolate waiting times (C9).
- Record which entries were evicted during the rollout and replay the same removals in every PPO
  epoch, so the importance ratio compares the same memories (Sec. III-B, p. 4, App. C, p. 13).
- Asymmetric critic with its own memory (Sec. III-E, p. 5).

## Assumptions

- A1: training is large-scale on-policy RL in a parallel simulator, billions of steps on 8 GPUs
  (Sec. IV-B, p. 6)
- A2: privileged simulator state is available for the critic and the auxiliary targets
  (Sec. III-C, p. 5, Sec. III-E, p. 5)
- A3: the scenes to remember are mostly static (Sec. V, p. 8)
- A4: the observation is depth plus proprioception for one humanoid embodiment with continuous
  joint actions (Sec. III, p. 3)
- A5: the robot's planar motion can be estimated from proprioception, for the pose tags and
  reference tracking (Sec. III-D, p. 5)
- A6: the four baselines match the parameter count within 2% but lack the learned odometer, pose
  tags, auxiliary losses, critic memory and mirrored batches, so a gap to them mixes the memory
  design with these extras (App. D, p. 13)
- A7: transfer to the real G1 rests on domain randomisation in simulation (App. G, p. 17)

## Claims

- C1: In stepping stones (2–10 stones, waits up to 30 s) the method reaches the oracle's final
  curriculum difficulty while GRU, teacher-student, history-window and 20 s Transformer-XL
  baselines stay far below [A1, A2, A3, A4, A6] (Sec. IV-C, p. 6, Fig. 4, p. 5)
- C2: Success stays near 100% over 0–30 s waits and about 80% at 60 s, double the training range,
  where the oracle drops past 40 s [A1, A2, A3, A4] (Sec. IV-C, p. 7, Fig. 5a, p. 6)
- C3: It matches the oracle up to 18 stones and succeeds over 85% at 20; every baseline is below
  20% by 10 stones and at 0% past 12 [A1, A2, A3, A4, A6] (Sec. IV-C, p. 7, Fig. 5b, p. 6)
- C4: Carrying a box that partly or fully blocks the camera, it matches the oracle at all corridor
  lengths, 85–95% inside the training range [A1, A2, A3, A4] (Sec. IV-D, p. 8, Fig. 5d, p. 6)
- C5: Over 10 minutes of motion tracking (4× training length) median drift is about 1.2 m in an
  empty room against 3.5–9 m for baselines, and about 3.5 m, like the oracle, in cluttered rooms
  [A1, A4, A5, A6] (Sec. IV-E, p. 8, Fig. 5e, Fig. 5f)
- C6: Removing attention-based selection or pose tags costs the most capacity and fails completely
  by 16 stones under occlusion; dropping mirroring hurts generalisation; without critic memory,
  auxiliary losses or age tag it still solves up to 18 stones [A1, A2, A3, A4]
  (Sec. IV-F, p. 8, Fig. 5c, p. 6, App. E, p. 14)
- C7: With the memory backbone replaced by parameter-matched GRU, LSTM, Mamba-2 or DeltaNet,
  success drops sharply at the end of the training range; a 20 s Transformer-XL inside the method
  still fails by 18 stones [A1, A2, A3, A4] (Sec. IV-F, p. 8, Table IV, p. 14)
- C8: It avoids walking backwards into an obstacle seen 13.5–133.5 s earlier in nearly 100% of
  episodes, baselines near 0%; removing the long-term entries first drops it to 0%
  [A1, A3, A4, A5, A6] (Sec. IV-E, p. 8, Fig. 5g, p. 6)
- C9: The non-periodic log-age tag keeps leaving-time error near zero to 60 s; without it the robot
  leaves late, and a sinusoidal code leaves early and fails by 40 s [A1, A4]
  (App. E, p. 14, Fig. 13, p. 15)
- C10: The policy still learns the full curriculum when depth is invalidated from the wait to the
  episode's end; blind throughout, it plateaus near 0.12 [A1, A2, A3, A4]
  (Sec. IV-C, p. 6, App. E, p. 14, Fig. 14, p. 15)
- C11: After a 30 s wait, removing the way-out entries or neutralising pose tags gives 0 of 126
  successes and shifting pose tags 0.3 m gives 16, while removing recent or waiting entries gives
  125 and 124 (unchanged: 125) [A3, A4, A5] (Fig. 17, p. 17, App. F, p. 14)
- C12: Beyond training, way-out entries stay stored up to 1800 s; over 80% of episodes still walk
  back after 120 s and about 30% after 300 s, longer waits failing mostly by not leaving
  [A1, A4, A5] (App. F, pp. 14–15, Fig. 18, p. 17)
- C13: Growing memory from 200 to 440 entries extends capacity: near 80% at 32 stones trained on
  2–10, above 90% over 2–32 when trained on that range [A1, A2, A3, A4]
  (App. F, p. 15, Fig. 19, p. 17)
- C14: On a real G1 with onboard compute: 5/5 stone trials at each of 10, 30 and 60 s waits, 6/6
  with each box, 3/3 10-minute tracking chains (final drift 22 ± 2 cm) and 5/5 persistence trials
  [A4, A5, A7] (Table I, p. 8, Sec. IV-G, p. 8)
- C15: Fewer environments (1024, 2048 on 1–2 GPUs) learn slightly faster per step but much more
  slowly per hour than 4096 or 8192 [A1] (App. C, p. 13, Fig. 9, p. 13)
- C16: Peak training memory per GPU in stepping stones is 31 GB, against 18 for the Transformer-XL
  baseline, 14 for the GRU baseline and 34 for the Mamba-2 backbone [A1] (Fig. 10, p. 14)

## Implementation notes

- Gradients flow only through entries of the current rollout (at most 62 of the 160 long-term
  ones); older entries are constants, and selection, pose tags and age-offset inputs get no policy
  gradient (source: App. A, p. 12).
- Pose features: 24 dims from heading, scaled direction and multi-scale sinusoids of x and y; they
  bias attention logits, with projections initialised to zero (source: App. A, p. 12).
- Tracking keeps at least one long-term entry older than 100 s (source: App. A, p. 12).
- PPO: entropy 0.002 (stones) or 0.001 (tracking), lr 4e-4 to 1e-5 cosine, gradient norm 3, Adam,
  mixed precision, mirrored samples (source: Table III, p. 13, Sec. III-E, p. 5).
- Project page: forget-me-not-rl.github.io (source: p. 1; not read).

## Limitations / open questions

- Environments are mostly static; moving objects, hour-long navigation, harder manipulation and
  other sensors are future work (Sec. V, p. 8).
- Success falls sharply beyond 20 stones with 160 long-term slots (Sec. IV-C, p. 7).
- Odometer heading drifts (30° median over 10 minutes in simulation), mostly from angular
  velocity bias (App. B, p. 12).
- Two seeds per policy; real-world trials are 3–6 per setting (Sec. IV-B, p. 6, Table I, p. 8).
- Open question: how much of the eviction result survives at a far smaller budget than 25.2
  billion steps, or with RGB game frames and discrete actions?

## Related

- extends [[dai2019transformerxl]]: replaces its first-in-first-out memory with attention-scored
  eviction and adds age and pose tags.
- related [[parisotto2020stabilizing]]: transformer memory for RL, there with gating.
- related [[pleines2025memorygym]]: there GRU beats sliding-window Transformer-XL PPO on endless
  tasks; here recurrent backbones fail past the training range and scored eviction does not.
- related [[cherepanov2026recurrent]]: another bounded transformer memory that chooses what to
  keep, there with a retention valve in offline RL.
- related (our setting): the closest of this batch to us: PPO from images with long memory, with
  attention-scored eviction, replayed eviction masks, auxiliary heads on the memory and an
  asymmetric critic; its 25.2 billion steps on 8 L40S are far past our budget, and it is untested
  on 2D games or discrete actions (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: xiao2022masked
title: Masked Visual Pre-training for Motor Control
authors: [Tete Xiao, Ilija Radosavovic, Trevor Darrell, Jitendra Malik]
year: 2022
venue: arXiv preprint
url: https://arxiv.org/abs/2203.06173
arxiv: 2203.06173
doi:
pdf_sha256: 0acf4d055e4ce3bdd56f14f088b8ee6877d437c88ea7de09a376d3945f8d58aa
tags: [visual-pretraining, masked-autoencoder, frozen-encoder, ppo, robot-manipulation, egocentric-video]
area: representation-learning
area2:
status: read
read: 2026-12-19
---

# Masked Visual Pre-training for Motor Control

## TL;DR

Pretrains a ViT by masked autoencoding on real-world images, freezes it, and trains PPO controllers
on top for 8 simulated manipulation tasks (PixMC). It beats a supervised ImageNet ViT on 7 of 8
tasks, nears a state-based oracle on 5, and hand-object video frames beat ImageNet on 7 of 8.

## Problem

Training a policy from pixels end to end is slow and sample-hungry and tends to overfit its scene
and objects; auxiliary self-supervised objectives still learn only from the environment's own data
(Sec. 1, p. 2). The paper asks whether one encoder self-supervised on real-world images, never
touched by the task, can serve many motor control tasks.

## Method

### Setup

- Input per step: a wrist-camera image and the robot's joint positions and velocities; output:
  delta joint angles. Position control in joint space at 60 Hz (Sec. 2.2, Sec. 3.4, Sec. 4, pp. 3–5).
- PixMC, a new IsaacGym benchmark: 8 tasks (reach, cabinet, pick, move, each with a Franka arm and
  parallel gripper and with a Kuka arm and 16-DoF Allegro hand), hand-designed dense rewards and
  reward-independent success metrics (Sec. 3, p. 4, Fig. 5, p. 5).
- Pretraining data: ImageNet, or HOI, about 700k frames from Epic-Kitchens (1 fps),
  Something-Something (0.3 fps) and 100 Days of Hands (100k), no labels or temporal information
  (Sec. 2.1, p. 3, Sec. 4, p. 5).

### Architecture and sizes

- ViT-S/16: hidden 384, 6 heads, MLP ratio 4, 12 blocks, 224×224 input, 4.6 GFLOPs, about 1.2× a
  ResNet-50 (Sec. 4, p. 5). A ViT-B (18 GFLOPs) is tried on the pick tasks (Sec. 5.3, p. 8).
- The dummy classification token gives the image feature, projected linearly to 128 dimensions and
  concatenated with a 128-d linear projection of proprioception (Sec. 4, p. 5).
- Policy: MLP with hidden layers 256, 128, 64 and SeLU; the critic has the same shape and shares no
  weights with it (Sec. 2.2, p. 3, Sec. 4, p. 5).

### Objective

- Pretraining: MAE, reconstructing the pixels of masked patches, with a high masking ratio (the
  paper's example is 75%), heavy encoder and light decoder (Sec. 2.1, p. 3).
- Control: PPO on the task's dense reward, the encoder frozen (Sec. 2.2, p. 3).

### Training and compute

- MAE: 1600 epochs on 16 GPUs for HOI and for ImageNet; crop ratio [0.1, 0.75] for HOI and
  [0.2, 1.0] for ImageNet. The supervised baseline trains on ImageNet for 400 epochs (Sec. 4, p. 5).
- PPO: 256 environments × 32 steps per iteration, 10 epochs of 4 minibatches (2048 samples); 500
  iterations for reach, 1000 for cabinet, 2000 for pick and move; cosine learning-rate decay; Adam
  (0.9, 0.999), gradient norm 1, initial noise std 1.0 (Sec. 4, p. 5).
- For each task and model, learning rates {0.0005, 0.001, 0.0015} with 5 seeds each (15 runs); the
  best rate is reported unless stated (Sec. 4, p. 5).
- Image models train in about 5 hours (about 8 million steps) on one 2080 Ti, against about
  12 minutes for state-based oracle models (Sec. 3.2, p. 4).

### Design choices

- Frozen encoder rather than end-to-end: argued to prevent overfitting to the task and to save
  memory and time (Sec. 2.2, p. 3); unfreezing gave zero success on Franka pick (C6).
- Self-supervised rather than supervised pretraining (C1); human-object interaction frames rather
  than ImageNet (C3); ViT-S rather than ViT-B (C9); MAE rather than MoCo-v3 (C12).

## Assumptions

- A1: The tasks are simulated robot-arm manipulation (PixMC, IsaacGym) with continuous joint-angle
  actions and hand-designed dense rewards (Sec. 3, p. 4).
- A2: The policy also receives the robot's proprioceptive state alongside the image features (
  Sec. 2.2, p. 3).
- A3: Observations come from a single wrist-mounted first-person camera at 224×224 (Sec. 3.4,
  Sec. 3.6, p. 4).
- A4: The encoder stays frozen; reinforcement learning (PPO) trains only the layers on top (
  Sec. 2.2, p. 3).
- A5: The pretraining images are about 700k frames dominated by human hand-object interaction,
  much of it first person (Sec. 4, p. 5, Sec. 5.3, p. 6).
- A6: Learning rate is picked per task and model from three values, and success is that rate's
  result over 5 seeds (Sec. 4, p. 5).
- A7: Environment steps are a fixed budget of about 4 to 16 million per task (Sec. 4, Fig. 5, p. 5).

## Claims

- C1: The frozen MVP encoder (MAE on HOI), one encoder for all tasks with no fine-tuning, state
  estimation or demonstrations, significantly outperforms a supervised ImageNet ViT-S on 7 of 8
  PixMC tasks and matches it on the 8th, by up to 80% absolute success rate
  [A1, A2, A3, A4, A5, A6, A7] (Abstract, Sec. 5.1, p. 6, Fig. 5, p. 5).
- C2: At convergence MVP closely matches the oracle policy on ground-truth object, goal and robot
  state on 5 of the 8 tasks; the supervised baseline stays at zero success on the pick and move
  tasks of both robots [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.1, p. 6, Fig. 5, p. 5).
- C3: MAE pretraining on HOI frames gives better control than MAE pretraining on ImageNet on 7 of
  the 8 tasks [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.3, p. 6, Fig. 8, p. 7).
- C4: A randomly initialised frozen ViT-S gives zero or near-zero success on 6 of the 8 tasks
  [A1, A2, A3, A4, A7] (Sec. 5.3, p. 7, Fig. 9, p. 7).
- C5: On the reach tasks MVP's success is far less sensitive to the learning rate and seed than the
  supervised encoder's, over 3 rates × 5 seeds [A1, A2, A3, A4, A5] (Sec. 5.3, p. 7, Fig. 10, p. 7).
- C6: Training the ViT-S end to end with PPO on Franka pick (8 GPUs, 3 seeds, learning rate lowered
  until training no longer diverged) gave zero success for every seed, both from a random
  initialisation and from the MAE weights [A1, A2, A3, A7] (Sec. 5.3, p. 7).
- C7: Trained on picking a blue box, the frozen-feature policy loses only marginally when a
  distractor of another colour or shape is added at test time, but falls to about 50% with a larger
  box of the same colour [A1, A2, A3, A4, A5] (Sec. 5.2, p. 6, Fig. 6, p. 6).
- C8: With the controller retrained per object, the Kuka hand picks up a box, can, mug and banana
  with at least 50% success each [A1, A2, A3, A4, A5] (Sec. 5.2, p. 6, Fig. 7, p. 6).
- C9: A ViT-B encoder does not improve on ViT-S on the two pick tasks in this preliminary study
  [A1, A2, A3, A4, A5, A7] (Sec. 5.3, p. 8, Fig. 11, p. 8).
- C10: For a fixed number of steps on the pick tasks, MVP outperforms the authors' reimplementations
  of CURL and RAD (PPO, ViT-S, encoder trained on environment data) while using 1 GPU against 8
  [A1, A2, A3, A4, A5, A7] (Sec. 5.4, p. 8, Fig. 12, p. 8).
- C11: MVP's ViT-S beats a frozen CLIP ViT-B on the two pick tasks; the authors call the comparison
  imperfect, since data and encoder differ [A1, A2, A3, A4, A5, A7] (Sec. 5.4, p. 8, Fig. 13, p. 8).
- C12: With ImageNet pretraining, MoCo-v3 in place of MAE reaches good success on one of the two
  pick tasks and non-trivial success on the other [A1, A2, A3, A4, A7] (Sec. 5.4, p. 8, Fig. 14,
  p. 8).

## Implementation notes

- Masking ratio 75% (source: Sec. 2.1, p. 3, where it is given as an example, "e.g.").
- A dummy classification token is added to MAE so the same token can be read out downstream
  (source: Sec. 4, p. 5).
- The paper says code, models and the benchmark are released on its project page (source: Sec. 1,
  p. 2; the code was not read).
- Success rates in Fig. 5-14 exist only as plots; no table gives the numbers (source: Fig. 5, p. 5).

## Limitations / open questions

- The size distractor defeats the policy; the authors attribute it to the scale ambiguity of a
  single first-person camera (Sec. 5.2, p. 6).
- Larger encoders and more pretraining data are left to future work (Sec. 5.3, p. 8).
- The authors say training on enough environment data might outperform their image pretraining
  (Sec. 5.4, p. 8).
- Reader's note: C1's comparison changes both the data (HOI against ImageNet) and the objective (MAE
  against labels). C3 separates the data for MAE; no plot puts MAE on ImageNet next to the
  supervised ImageNet ViT.
- Reader's note: in Fig. 7 the Franka gripper's success on the can, mug and banana is well below the
  Kuka's, which C8's sentence about generalising does not cover.
- Open question: C6's failure is a ViT-S at 3 seeds on one task; [[hansen2023pretraining#C2]]
  finds a small CNN trained end to end comparable on most PixMC tasks, so how much of MVP's margin
  over learning from scratch comes from the ViT being hard to train this way?

## Related

- uses [[he2021masked]]: the masked autoencoder is the pretraining method.
- uses [[dosovitskiy2021image]]: the encoder is a ViT.
- uses [[schulman2017proximal]]: PPO trains the controller.
- related [[parisi2022pvr]]: also freezes a vision encoder pretrained off the task, evaluated by
  behaviour cloning rather than RL.
- related [[nair2022r3m]]: also pretrains on human video for robot control and freezes the encoder;
  contrastive and language objectives, imitation learning.
- related [[srinivas2020curl]]: CURL, which trains the encoder on environment data, is a baseline
  here (reimplemented on a ViT-S).
- related [[hansen2023pretraining]]: counter-evidence on this benchmark. With PPO on PixMC, a
  shallow ConvNet trained from scratch, with or without augmentation, is comparable to the frozen
  encoders on most of the 8 tasks ([[hansen2023pretraining#C2]]); the end-to-end comparisons here
  train a ViT-S (C6, C10).
- related [[stooke2021decoupling]]: the other route, a frozen encoder pretrained by self-supervision
  on data from the environments themselves.
- related (our setting, untested): a frozen image-pretrained encoder could stand in for the trained
  Nature or IMPALA CNN in our PPO on games, but this evidence is wrist-camera manipulation at
  224×224 with proprioception, pretrained on real hand-object video; it says nothing about game
  frames, discrete actions or a ViT-S's cost at our frame rates.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

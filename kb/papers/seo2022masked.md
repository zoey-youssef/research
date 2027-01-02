---
id: seo2022masked
title: Masked World Models for Visual Control
authors: [Younggyo Seo, Danijar Hafner, Hao Liu, Fangchen Liu, Stephen James, Kimin Lee, Pieter Abbeel]
year: 2022
venue: CoRL 2022
url: https://arxiv.org/abs/2206.14244
arxiv: 2206.14244
doi:
pdf_sha256: 00346f86ac539966e2772ee914c9b2c4e46e822dd75370db36bdc3e2aa7f6e09
tags: [world-models, masked-image-modeling, model-based-rl, reward-prediction, small-objects, dreamer, vision-transformer, robotic-manipulation]
area: model-based-rl
area2: representation-learning
status: read
read: 2027-01-01
---

# Masked World Models for Visual Control

## TL;DR

A masked ViT over conv features learns pixels and reward; a DreamerV2-style model runs on its outputs.
Pixel-patch MAE examples misplace small objects, so conv features are masked instead. It reports 81.7%
success on 50 Meta-world tasks against DreamerV2's 67.9%.

## Problem

World models trained end to end trade representation learning against dynamics learning and struggle to
model robots touching small objects (Sec. 1, p. 1). Learning representations separately can lose
task-relevant or dynamics-friendly information, and plain MAE pixel-patch masking often misses detail
inside patches, such as object positions (Sec. 1, p. 1, Sec. 4.1, p. 4, App. B.1, p. 15).

## Method

### Setup

- Visual control as a POMDP: 64×64×3 images in, actions out, online RL from the agent's own replay
  buffer (Sec. 3, p. 3, Sec. 5, p. 5, Alg. 1, p. 17).
- Three loops: update the autoencoder, update the latent dynamics model, collect data; behaviour is
  DreamerV2's actor-critic trained in imagination (Sec. 4, p. 4, App. A, p. 15, Alg. 1, p. 17).

### Architecture and sizes

- Convolution stem: three 4×4 stride-2 conv layers and one 1×1 conv, giving 8×8×256 features, the same
  grid as 8×8 pixel patches (App. E.1, p. 17).
- Masking ratio m = 0.75 applied to the conv features; ViT encoder of 4 layers and decoder of 3, 4
  heads, 256 units (App. E.1, p. 17, Table 1, p. 19).
- Reward head: one extra mask token in the decoder and a linear output (Sec. 4.1, p. 5).
- Dynamics: DreamerV2's discrete RSSM, with the CNN encoder and decoder replaced by 2-layer ViTs of
  128 units; dense hidden and state size raised from 200 to 1024 (App. E.2, p. 18).
- Its input and target are all of the autoencoder's representations with no masking (8×8×256), not
  only the CLS token (Sec. 4.2, p. 5, App. E.2, p. 18).
- MWM has 25.9M parameters, DreamerV2 33.2M (App. F, p. 19).

### Objective

- Autoencoder: negative log-likelihood of the whole image and of the reward given the masked features;
  the loss covers all pixels because pixels are not masked; described as MSE for MAE (Eq. 13, p. 17,
  App. E.1, p. 17, Sec. 3, p. 4).
- Dynamics: reconstruct the frozen representations, predict reward, and a KL term weighted by β
  (Eq. 14, p. 17). The autoencoder is not updated during dynamics learning (Fig. 1, p. 2).
- β is 0.1 on RLBench and 1.0 otherwise (Table 1, p. 19). No extra weight on small or rare regions is
  described.

### Training and compute

- Autoencoder initialised with 5000 gradient steps (2500 of linear warm-up) on random-exploration data,
  then updated every 5 timesteps; batch 1024, learning rate 3e-4 (App. E.1, p. 18, Table 1, p. 19).
- World model batch 50 (16 on DMC), sequence length 50; 5000 random environment steps (Table 1, p. 19).
- Meta-world: 500K, 1M, 2M or 3M environment steps by difficulty, action repeat 2 (App. F, p. 18).
- 5.5 hours per 500K environment steps, against DreamerV2's 3.5 (App. F, p. 19). Hardware: not stated.

### Design choices

- Decouple representation from dynamics learning (C1); mask conv features, not pixel patches (C5);
  a high masking ratio against shortcuts through the conv layers' overlap (C6); predict reward in the
  autoencoder (C7); give the dynamics model all representations, not CLS (C8).
- Warm-up initialisation helps sample efficiency on easy tasks, not significantly on complex ones, and
  is not needed with more frequent updates; no figure is given (App. E.1, p. 18).

## Assumptions

- A1: Observations are single-camera 64×64 RGB renders of simulated control tasks (Sec. 5, p. 5, Sec. 6, p. 9).
- A2: A reward signal, shaped or dense enough to carry task information, is available during
  representation training (Sec. 5.4, p. 8, Sec. 5.2, pp. 6-7).
- A3: The agent learns online, and the autoencoder keeps training on the agent's own new data (Alg. 1, p. 17).
- A4: Control is continuous-action robot manipulation or locomotion; no discrete-action task is tested
  (reader's inference, Sec. 5, p. 5).
- A5: The scenes are visually simple: fixed camera and a few objects, as in Meta-world (reader's
  inference, App. I, p. 21).
- A6: Agents are built on DreamerV2's latent dynamics model and imagination learning (Sec. 5, pp. 5-6).
- A7: The details that matter, such as object positions, lie within 8×8 pixel patches of a 64×64
  image, with objects about that size or smaller; smaller patches are set aside for their compute cost
  (reader's inference, Sec. 4.1, p. 4, App. E.1, p. 17).

## Claims

- C1: Over all 50 Meta-world tasks MWM reaches 81.7% success against DreamerV2's 67.9% (Fig. 4a plots
  the mean with stratified bootstrap intervals over 250 runs) [A1, A2, A3, A4, A5, A6] (Abstract, Fig.
  4a, p. 7, p. 1).
- C2: On six selected Meta-world tasks with small objects (Coffee Pull, Hand Insert, Pick Place, Push,
  Shelf Place, Sweep) MWM clearly beats DreamerV2 in sample efficiency and final success, e.g. over
  80% on Pick Place where DreamerV2 barely succeeds (5 runs) [A1, A2, A3, A4, A5, A6] (Sec. 5.1, Fig.
  3, p. 6).
- C3: On RLBench Reach Target and Push Button, with dense or shaped rewards, MWM clearly beats
  DreamerV2: under 20% for DreamerV2 against over 80% for MWM on Reach Target (8 runs) [A1, A2, A3,
  A4, A5, A6] (Sec. 5.2, Fig. 4b, Fig. 4c, p. 7).
- C4: On DeepMind Control, MWM is competitive with DreamerV2 on the Quadruped tasks and better on
  Reach Duplo, the one shown with a small target object (8 runs); more tasks have "similar" trends
  [A1, A2, A3, A4, A5, A6] (Sec. 5.3, Fig. 5, Fig. 10, p. 7, p. 21).
- C5: Masking conv features beats masking pixel patches (MAE), both with reward prediction: on three
  Meta-world tasks the final aggregate success is about 85 against about 50 (DreamerV2 about 55; curve
  readings, 12 runs). The final gap is in the two Coffee tasks (Pull about 85 against 37, Push about
  82 against 22); on Peg Insert Side (about 97 against 95) pixel masking is slower but ends about
  level [A1, A2, A3, A4, A5, A6, A7] (Sec. 5.4, Fig. 6a, Fig. 12, p. 8, p. 22).
- C6: A 0.75 masking ratio does better than 0.25 and 0.5, and 0.9 does worse than 0.75 (three tasks, 12
  runs); in Fig. 6b the 0.5, 0.75 and 0.9 curves end close together, and 0.25 ends slightly lower
  [A1, A2, A3, A4, A5, A6] (Sec. 5.4, Fig. 6b, p. 8).
- C7: Removing the reward prediction from the autoencoder drops performance to about DreamerV2's (three
  tasks, 12 runs), so reconstruction alone may not learn enough task information [A1, A2, A3, A4, A5,
  A6] (Sec. 5.4, Fig. 6c, p. 8).
- C8: Feeding the dynamics model all autoencoder representations beats feeding only the CLS one, which
  ends a little below DreamerV2 (curve reading, about 48 against 55 with overlapping bands; three
  tasks, 12 runs) [A1, A2, A3, A4, A5, A6] (App. I, Fig. 11a, p. 21).
- C9: Autoencoder sizes of 2/2, 4/3 and 6/4 encoder/decoder layers show no significant difference on
  three Meta-world tasks [A1, A2, A3, A4, A5, A6] (App. I, Fig. 11b, p. 21).
- C10: DreamerV2 with its CNNs swapped for ViTs trains very unstably and largely fails on the three
  tasks, so MWM's gain is not only from using a ViT; the authors conjecture ViT needs more data or
  regularisation to train end to end [A1, A3, A4, A5, A6] (App. I, Fig. 11c, p. 21).
- C11: DreamerV2 given 6M steps on Hand Insert and Shelf Place still does not outperform MWM (5 runs)
  [A1, A2, A3, A4, A5, A6] (App. J, Fig. 13, p. 23).
- C12: A dynamics model on frozen VAE representations fails on most of Reach, Push and Pick Place (4
  runs), so the representation method matters for decoupling [A1, A3, A4, A5, A6] (App. K, Fig. 14, p.
  23).
- C13: DreamerV2 with a contrastive representation loss beats DreamerV2 with reconstruction, and MWM
  still beats it especially on Pick Place, where only MWM succeeds (4 runs) [A1, A2, A3, A4, A5, A6]
  (App. K, Fig. 14, p. 23).
- C14: Frozen representations trained on Push with reward prediction, used on Pick Place, Push Back
  and Drawer Open, are reported similar to or better than MWM trained from scratch (4 runs); in Fig.
  15c the frozen version is slower on Drawer Open [A1, A2, A4, A5, A6] (App. L, Fig. 15, p. 24).
- C15: A regression from frozen Push-trained representations to the simulator's proprioceptive states
  has lower error when they were trained with reward prediction, on Push and on unseen Pick Place (4
  runs) [A1, A2, A4, A5] (App. L, Fig. 16, p. 24).
- C16: The latent model of MWM predicts the red target block's position on Reach Target, which
  DreamerV2's fails to, and ignores other blocks although the autoencoder reconstructs them
  (qualitative) [A1, A2, A3, A4, A5, A6] (Sec. 5.5, Fig. 7, pp. 8-9).
- C17: MWM takes 1.57 times DreamerV2's training time (5.5 against 3.5 hours per 500K steps) despite
  fewer parameters, because the ViT runs both with and without masking [A1, A6] (App. F, p. 19).
- C18: An MAE with pixel-patch masking, reconstructing from masked input, misplaces objects such as a
  cup or a block inside masked patches (example frames from Coffee Pull and Peg Insert Side;
  qualitative, no metric) [A1, A5, A7] (App. B.1, Fig. 8, pp. 15-16).

## Implementation notes

- The 8×8 conv-feature grid is masked at 0.75 per token; how the masked positions are drawn (per
  frame, per sequence) is not stated (source: assumption).
- Image normalisation uses ImageNet mean and std (source: Table 1, p. 19).
- Reward normalisation is on except for DMC (source: Table 1, p. 19).
- The paper calls the MAE target MSE, and writes MWM's loss as a log-likelihood; a unit-variance
  Gaussian decoder, which makes them the same, is a guess (source: assumption).
- Code is linked at the project site https://sites.google.com/view/mwm-rl, not read here
  (source: Abstract, p. 1).

## Limitations / open questions

- Performance depends heavily on the reward-prediction objective; the authors suggest the autoencoder
  lacks temporal information. One camera and RGB only, and training from scratch is still too
  sample-inefficient for real robots (Sec. 6, p. 9).
- RLBench results are preliminary and not comparable with earlier ones (Sec. 5.2, p. 7, Fig. 4, p. 7).
- Internal tension: Sec. 5.1 says MWM is similar or better on most tasks, and Fig. 9 shows it below
  DreamerV2 on some, e.g. Push Wall, Dial Turn and Stick Push (reader's curve reading, Fig. 9, p. 20);
  Fig. 10 likewise has DreamerV2 ahead on Cheetah Run and Hopper Hop (p. 21).
- The small-object argument rests on examples (Fig. 7, Fig. 8) and on task success; no metric of
  small-object reconstruction or position error is reported for conv against pixel masking (reader's
  observation).
- C18 tests reconstruction from masked input only: whether the unmasked features, which the dynamics
  model gets (App. E.2, p. 18), lose object positions is not tested, and the masking ratio behind Fig.
  8 is not stated (reader's observation).
- Open question: how much of C5 is the conv stem and how much the masking level? No conv stem with
  pixel-patch masking, and no unmasked autoencoder, is compared. MWM also takes its loss on all
  pixels, unlike MAE (pp. 5, 17), and the paper does not say which loss the pixel-patch arm used.

## Related

- uses [[he2021masked]]: the MAE autoencoder, changed to mask conv features instead of pixel patches.
- related [[xiao2022masked]]: the closest work: RL on frozen MAE features, here without pretraining.
- related [[zhou2025dinowm]]: also learns dynamics on frozen visual features, there pretrained DINOv2.
- related [[hafner2024mastering]]: the Dreamer line this builds on (DreamerV2 here, not V3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

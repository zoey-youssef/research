---
id: weissenbacher2024symmetry
title: "SiT: Symmetry-Invariant Transformers for Generalisation in Reinforcement Learning"
authors: [Matthias Weissenbacher, Rishabh Agarwal, Yoshinobu Kawahara]
year: 2024
venue: ICML 2024
url: https://arxiv.org/abs/2406.15025
arxiv: 2406.15025
doi:
pdf_sha256: 79b8964143b044475b886853816cf5901b8fe616d053a5e0a3caa93f9106621b
tags: [vision-transformer, equivariance, visual-rl, ppo, impala, procgen, generalization, attention]
area: generalization
area2: rl-algorithms
status: read
read: 2027-01-01
---

# SiT: Symmetry-Invariant Transformers for Generalisation in Reinforcement Learning

## TL;DR

A vision transformer whose attention shares weights by grid symmetry (local and global), trained with
RL on MiniGrid and Procgen. It reports far better generalisation than a plain small ViT, which mostly
fails there, and results comparable to CNNs, at 2-5x the ViT's runtime.

## Problem

Image-based RL agents generalise poorly to new or transformed levels. Data augmentation can help but is
sample inefficient and can destabilise learning, and plain self-attention is permutation invariant
until position embeddings break that (Sec. 1, Sec. 2, p. 1, p. 3). The authors also state that ViTs
generally perform badly in RL, with two named exceptions (Sec. 5.2, p. 6).

## Method

### Setup

- MiniGrid LavaCrossing: fully observable, observations 14×14 pixels, actions changed to move in four
  directions; train on difficulty 1 and 2, test on difficulty 3, rotations and new goal positions
  (Sec. 5.1, App. F.1, p. 5, p. 21).
- Procgen: train on 200 levels, test on the full level distribution; PPO with DrAC crop augmentation
  (Sec. 5.2, App. F.2, p. 6, p. 21).

### Architecture and sizes

- Graph Symmetric Attention (GSA): shared graph-matrix weights replace position embeddings; attention
  scores are symmetrised; local (pixel-level, within a patch neighbourhood) and global (patch-level)
  layers (Sec. 3, Sec. 4, Eq. 3, pp. 3-4).
- Procgen models: SiT variants with 2 local and 2 global GSA layers, 64 channels, about 65.7k weights,
  with one initial convolution with shared weights and max pooling; ViT baseline with 4 attention layers,
  64 channels, 216k weights; CNN baseline a 3-block ResNet with channels [4, 8, 16], 79.4k weights; all
  with hidden size 64 (Table 1, Table 2, p. 7, p. 23).
- MiniGrid: embedding 64, 8 heads; global window 14×14 = 196 patches, local 5×5; ViT and SiT use
  residual skips and, following Beyer et al., no MLP after the attention layers; CNN baseline two
  convolution and two fully connected layers (App. F.1, p. 21).

### Objective

- Standard RL losses of the base algorithm; no auxiliary or self-supervised loss term is added. The
  "self-supervised" symmetry is learned through the weights being free to break the symmetries during
  training (Sec. 3, p. 4).

### Training and compute

- Procgen: 25M steps, 4 seeds, scores averaged over test steps 23M-25M, min-max normalised (App. F.2,
  p. 21, Table 1, p. 7). PPO batch size 96 "instead 8" and 2 PPO epochs "instead 3" compared with the
  ResNet baseline, after the same limited search for SiT and ViT (Sec. 5.2, p. 6).
- MiniGrid: IMPALA (torchbeast) with the CNN baseline's hyperparameters, no tuning for SiT or ViT;
  results at 20M steps over 200 test episodes (App. F.1, App. G.2, p. 21, p. 24).
- Full Procgen (16 games) with a 41k SieT and a 40k CNN, 18M steps, 4 seeds (Sec. 5.4, Fig. 8, p. 9).
- SiTs run 2-5x slower than ViTs of comparable size, which the authors blame on their custom layers
  (Sec. 4.1, p. 5).
- Hardware and wall-clock: not stated.

### Design choices

- Symmetric graph matrices in place of position embeddings (C8).
- A directed-triangle term keeps rotation symmetry but breaks flips, so left and right actions stay
  distinct (Sec. 3, Eq. 4, p. 4).
- Local attention windows larger than one patch, and local GSA, which the authors call significant for
  the gains (Sec. 4, Sec. 5.5, p. 5, p. 7).
- Depth-wise convolutions implement the shared graph matrices to save memory (Sec. 4.1, App. F.5, p. 5,
  pp. 22-23).

## Assumptions

- A1: The observation's 2D grid has symmetries, such as rotations and flips, that the task largely
  respects (Sec. 1, Sec. 5.5, pp. 1-2, p. 7)
- A2: Small models, tens to hundreds of thousands of weights (Table 1, Table 2, p. 7, p. 23)
- A3: On-policy or actor-learner RL: PPO with DrAC crop augmentation on Procgen, IMPALA on MiniGrid
  (Sec. 5.1, Sec. 5.2, p. 6)
- A4: Baselines and SiTs get only a limited hyperparameter search (Sec. 5.2, App. F.1, p. 6, p. 21)
- A5: Procgen's 200-level training split and full-distribution test (Sec. 5.2, p. 6)
- A6: Fully observable observations and discrete actions (reader's inference, App. F.1, p. 21)
- A7: Supervised CIFAR-10 classification, not RL (Sec. 5.3, p. 7)
- A8: Off-policy Rainbow on Atari at 100k actions (App. F.4, p. 22)
- A9: Off-policy SAC on DM-control from pixels (App. F.3, p. 22)

## Claims

- C1: On MiniGrid LavaCrossing at 20M steps, a CNN solves 96% (easy) and 69% (medium) of training
  levels, a plain ViT 23% and 25%, and SiT 94% and 84% [A1, A2, A3, A4, A6] (Table 4, p. 25).
- C2: Out of distribution on LavaCrossing, SiT averages 91% on rotations (CNN 0%, ViT 15%), 71% on the
  two fixed moved goals (CNN 8%, ViT 20-21%) and 24% on a random goal (CNN 7%, ViT 15%), but on the
  unseen harder difficulty (hard-N3) the CNN is ahead: 54% against SiT's 46% and ViT's 19% [A1, A2,
  A3, A4, A6] (Table 4, Sec. 5.1, p. 6, p. 25).
- C3: A permutation-invariant ViT reaches about 1% on all LavaCrossing tasks [A2, A3, A6] (Table 4,
  p. 25).
- C4: Running a hyperparameter sweep on ViTs did not improve their MiniGrid performance by more than a
  factor of two (reported qualitatively) [A2, A3, A4, A6] (App. F.1, p. 21).
- C5: On four Procgen games (CaveFlyer, StarPilot, Fruitbot, Chaser) at 25M steps, the plain 4-layer
  ViT averages 5.9% min-max normalised score, against 30.4% for the CNN, 49.1% for SiT and 51.7% for
  SieT (the ViT is -1.8% on CaveFlyer) [A1, A2, A3, A4, A5] (Table 1, p. 7).
- C6: The authors attribute ViTs' generally poor RL performance to their being less sample efficient
  than CNNs and needing different hyperparameters, with an extensive search impractical at their
  compute cost [A2, A3, A4] (Sec. 5.2, pp. 6-7).
- C7: SiT, SeT and SieT of about 70k weights substantially outperform a CNN and an E2CNN with similar
  weight counts, and perform comparably to a UCB-DrAC ResNet with 620k weights, on the four Procgen
  games [A1, A2, A3, A4, A5] (Table 1, p. 7, Sec. 5.2, p. 6).
- C8: On CIFAR-10 (supervised, not RL) removing the ViT's position embedding gives 56% test accuracy,
  the position embedding 76% and graph symmetric attention 80% [A7] (Sec. 5.3, p. 7).
- C9: SiTs and SieTs reach the ViT's CIFAR-10 accuracy in 2-5x fewer training epochs [A7] (Sec. 5.3, Fig. 7b,
  p. 7, p. 8).
- C10: In single-task RL with the same training and test tasks, SiTs seem comparable to CNNs; the
  benefit shows on unseen tasks [A1, A2, A3] (Sec. 5.5, p. 7).
- C11: Averaged over all 16 Procgen games at 18M steps, a 41k-weight SieT has higher test reward than a
  40k-weight CNN; in the curves the CNN leads early [A1, A2, A3, A4, A5] (Fig. 8, Sec. 5.4, p. 7, p. 9).
- C12: With Rainbow on Atari 100k (off-policy, 3 seeds) a SieT of about 309k weights and a CNN of
  about 880k score alike: SpaceInvaders 366 vs 344, Breakout 4.97 vs 4.3, Pong -20.04 vs -19.07
  [A2, A8] (Table 3, Fig. 14, p. 23, p. 24).
- C13: With SAC on DM-control Walker-walk (500k steps, no data augmentation, no change to the Procgen
  hyperparameters or backbone), SieT performs comparably to a ViT baseline of over 1M weights [A2, A9]
  (Sec. 5.2, App. F.3, p. 6, p. 22).
- C14: On CIFAR-10 (supervised), the authors find SieT accuracy relatively insensitive to patch size:
  after 25 epochs 58-67% across the tried settings at 32×32 pixels and 66-70% at 128×128 [A7]
  (App. H.1, Table 6-7, p. 24, p. 25).

## Implementation notes

- The patch size of the Procgen ViT baseline is not stated; the text points to Hansen and Wang (2021) for
  the ViT layers (source: Table 2, p. 23).
- Where the layer norm sits: the GSA layer applies LayerNorm to its input and adds a skip connection
  (source: Fig. 9, p. 14). Whether the ViT baseline does the same is not stated (source: assumption).
- Learning rate, warm-up, initialisation and entropy settings are not stated; they come from the DrAC and
  CNN-baseline papers (source: Sec. 5.2, App. F.1).
- The ResNet baseline is Raileanu et al.'s with channels [4, 8, 16] and hidden size 64 (source:
  App. F.2, p. 21).

## Limitations / open questions

- Local attention costs memory and compute, which limits scaling (Sec. 5.5, Sec. 4.1, p. 5, p. 7).
- Only CaveFlyer among the tested Procgen games has strong symmetry, which the authors note (Sec. 5.5,
  p. 7).
- Table 4 prints standard deviations of 13.0 and 42.0 on success rates (SiT, easy and random goal),
  evidently misprints (Table 4, p. 25).
- SieT and the CNN do not learn BossFight very well; the CNN starts to learn it well once convolutional
  layers are added (Sec. 5.5, p. 8).
- Internal inconsistency: Sec. 5.1 calls IMPALA "deep Q-learning" while IMPALA is an actor-critic method
  (Sec. 5.1, p. 6).
- Internal inconsistency: the text says SiT "almost doubles" the UCB-DrAC ResNet on CaveFlyer, but
  Table 1 has 59.7% against 18.0% (Sec. 5.2, Table 1, p. 6, p. 7).
- The ViT baseline is 3x the weights of SiT and the CNN (216k against 66-79k), and its patch size and
  learning rate are not stated (Table 1, p. 7).
- Open question: how much of the ViT's failure is the missing MLP (MiniGrid variant), the optimiser
  settings or the patch embedding.

## Related

- related [[tao2022evaluating]]: also finds a small plain ViT behind a CNN, there with SAC.
- related [[hansen2021stabilizing]]: the ViT baseline follows it (Table 2, p. 23).
- uses [[raileanu2021automatic]]: DrAC crop augmentation with PPO, and its UCB-DrAC ResNet as the larger baseline (Sec. 5.2,
  p. 6).
- related [[dosovitskiy2021image]]: the ViT architecture this modifies (Sec. 3, p. 3).
- related [[cobbe2020procedural]]: the Procgen benchmark and its 200-level protocol (Sec. 5.2, p. 6).
- related [[espeholt2018impala]]: the MiniGrid agent (Sec. 5.1, p. 6).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

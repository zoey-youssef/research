---
id: trumpp2025impoola
title: "Impoola: The Power of Average Pooling for Image-Based Deep Reinforcement Learning"
authors: [Raphael Trumpp, Ansgar Schäfftlein, Mirco Theile, Marco Caccamo]
year: 2025
venue: RLC 2025
url: https://arxiv.org/abs/2503.05546
arxiv: 2503.05546
doi:
pdf_sha256: 7d2f50d051885e2a4929c98e4ef6b1ae7ac9d39fa26996af97e7e63456359fcb
tags: [impala-cnn, global-average-pooling, network-scaling, procgen, ppo]
area: rl-algorithms
area2: generalization
status: read
read: 2026-12-30
---

# Impoola: The Power of Average Pooling for Image-Based Deep Reinforcement Learning

## TL;DR

Puts global average pooling in place of flattening at the end of Impala-CNN. On Procgen it
generalises better with far fewer parameters, most in games whose view is not centred on the agent.
Each game is trained separately.

## Problem

Image-RL work scales Impala-CNN's width, but its flattened output feeds a linear layer holding most
of the weights, where dormant neurons concentrate (Sec. 1, p. 2). Encoder design for deep RL is
little explored (Abstract, p. 1).

## Method

### Setup

- Procgen, all 16 games: 3×64×64 RGB, 15 discrete actions, no frame stacking, no memory setting
  (App. A, p. 13).
- Generalization track: train on 200 (easy) or 1000 (hard) levels, test on the full
  distribution; efficiency track: train on the full distribution (Sec. 5, p. 5).
- One agent per game; scores normalised and aggregated by IQM (Sec. 5, p. 5).

### Architecture and sizes

- Impala-CNN: three ConvSequences (convolution, max pooling, two residual blocks), channels
  16, 32, 32 times a width scale τ, then a linear layer to 256 (Sec. 3.2, p. 4, Sec. 4, p. 5).
- Unscaled (τ = 1) Impala at 64x64 has 626,256 parameters, 83.76% of them in the linear layer
  (Sec. 1, p. 2).
- Impoola-CNN: the same with global average pooling after the last convolution (Sec. 4, p. 4).
- PPO actor (15 outputs) and critic (1) are linear heads on the shared encoder
  (Table C.6-C.7, p. 17).
- τ = 2 parameters: Impala 1,441,680, of which 1,048,832 (72.75%) in the linear layer; Impoola
  409,488, of which 16,640 (4.06%) (Table C.6-C.7, p. 17). Multiply-adds 118.26M and 117.23M.

### Objective

- PPO with clipping (value coefficient 0.5, entropy 0.01) and DQN with double Q-learning,
  multi-step returns and simplified prioritised replay (Sec. 5, p. 5, Table B.4, p. 15).

### Training and compute

- 25M steps (easy) or 100M (hard), 5 seeds per game (Sec. 5, p. 5).
- PPO: 64 environments, 256 steps, batch 2048, 3 epochs, gamma 0.99, lambda 0.95, clip 0.2, max
  gradient norm 0.5, Adam, linear annealing in hard (Table B.4, p. 15, Fig. 3, p. 6).
- DQN: 128 environments, batch 512, replay 1M (Table B.5, p. 15).
- Learning rate at τ = 2: 3.5e-4 (PPO), 1e-4 (DQN), scaled as τ/2 (Sec. 4, p. 5).
- Hardware and wall-clock: - not stated.

### Design choices

- Pooling to 1×1 by average rather than 2×2, max, depthwise convolution or a fourth block (C8).
- Fewer linear-layer weights and less translation sensitivity as the reasons (C9, C10).

## Assumptions

- A1: Each observation is a single small RGB image and the game needs no memory (App. A, p. 13).
- A2: Each network is trained on one game only (reader's inference, Sec. 5, p. 5).
- A3: Procgen's procedurally generated games, with discrete actions (Sec. 5, p. 5, App. A, p. 13).
- A4: A deep residual encoder with many channels, as Impala-CNN is (App. D, p. 18).
- A5: On-policy PPO with a shared actor-critic encoder (Sec. 5, p. 5).

## Claims

- C1: At τ = 2, Impoola has 409,488 parameters against Impala's 1,441,680, with nearly the same
  multiply-adds [A1, A4] (Table C.6-C.7, p. 17).
- C2: On testing levels (easy, PPO, 25M steps), the largest Impoola tested (τ = 4) has 17% higher
  IQM with 35% fewer parameters than the largest Impala tested (τ = 3)
  [A1, A2, A3, A4, A5] (Fig. 1, Sec. 5.1, p. 2, p. 6).
- C3: On easy, τ = 2, Impala trails Impoola only a little on training levels but generalises worse
  to testing levels [A1, A2, A3, A4, A5] (Sec. 5.1, Fig. 3, p. 6).
- C4: On hard (100M steps), Impoola is better than Impala on both training and testing levels
  [A1, A2, A3, A4, A5] (Sec. 5.1, Fig. 3, p. 6).
- C5: In the efficiency track, Impoola beats Impala on easy and hard, and drops less from easy to
  hard, despite about 3x fewer parameters [A1, A2, A3, A4, A5] (Sec. 5.1, Fig. 4a, p. 6).
- C6: With DQN on easy, Impoola beats Impala on training and testing levels, though both DQN agents
  are far below PPO [A1, A2, A3, A4] (Sec. 5.1, Fig. 4b, pp. 6-7).
- C7: On easy testing levels, τ = 2, gradual magnitude pruning and ReDo do not improve Impala,
  SoftMoE with 10 experts does, and Impoola improves most [A1, A2, A3, A4, A5]
  (Sec. 5.2, Fig. 5, p. 7).
- C8: On a 10-game subset (easy testing), final IQM is about 0.61 for Impoola, 0.58 for
  AvgPool(2,2), 0.54 for global max pooling, 0.51 with a fourth block, 0.50 for Impala and 0.48
  with a depthwise convolution [A1, A2, A3, A4, A5] (Fig. 7, p. 8).
- C9: In Bigfish, shifting the foreground entities changes Impoola's action probabilities much less
  than Impala's [A1, A2, A3, A4, A5] (Fig. 6, Sec. 5.3, pp. 7-8, App. B.3, p. 16).
- C10: The authors infer that lower translation sensitivity is a main cause of the gain: the
  depthwise variant has the same linear-layer size as the pooled ones, yet is sensitive and does
  much worse [A1, A2, A3, A4, A5] (Sec. 5.3, p. 8).
- C11: The gain is largest in games whose view is not centred on the agent; Impala does well early
  in Coinrun and Ninja (not Caveflyer), and in hard the two end comparably on agent-centred games
  [A1, A2, A3, A4, A5] (Sec. 5.3, Fig. 7, p. 8, Fig. 8, p. 9).
- C12: AvgPool(2,2) falls short of Impoola in games not centred on the agent but beats Impala there
  and matches it in agent-centred ones [A1, A2, A3, A4, A5] (Sec. 5.3, p. 9).
- C13: Dormant neurons fall during training in both, but in the second convolution Impala's
  fraction rises while Impoola's falls [A1, A2, A3, A4, A5] (Sec. 5.3, Fig. 9, p. 9).
- C14: Global average pooling does not help the shallow Nature-CNN, whose τ = 2 size it cuts from
  342,448 to 96,688 parameters; the authors call this inconclusive [A1, A2, A3, A5]
  (App. D, Fig. D.3, p. 18).
- C15: Per game on testing levels at τ = 2 (values read from the plots), Impoola is far ahead of
  Impala on Starpilot (hard about 0.57 against 0.18, easy about 0.8 against 0.58) and also ahead
  on Plunder and Bigfish, all games not centred on the agent; on Bossfight, also not centred,
  hard reverses (about 0.57 against 0.69) while easy slightly favours Impoola (about 0.54 against
  0.45) [A1, A2, A3, A4, A5] (App. E, Table A.1, p. 14, Fig. E.6-E.7, p. 20).

## Implementation notes

- The layer is an adaptive average pool to 1×1 before the linear layer (source: Table C.7, p. 17).
- The learning rate was searched at τ = 2, then tested on scaled versions, from which the authors
  took the τ/2 scaling rule (source: Sec. 4, p. 5).
- Code (source: authors' code https://github.com/raphajaner/impoola, commit not recorded).

## Limitations / open questions

- Only Procgen; Atari and real-world tasks are left to future work (Sec. 6, p. 9).
- The explanation by translation sensitivity is a hypothesis; the map is measured on one game
  (Sec. 5.3, pp. 7-8, App. B.3, p. 16).
- Absolute position helps some agent-centred games early (Sec. 5.3, pp. 8-9).
- The supplement says it was not necessarily peer reviewed (p. 13).
- Open question: does pooling to 1×1 still help when one network plays several games? Not tested;
  per game, the games not centred on the agent mostly gain, Bossfight on hard excepted (C15).

## Related

- related [[obandoceron2024mixtures]]: benchmarked here as a way to scale Impala; its tokenized
  output also removes the large linear layer.
- uses [[cobbe2020procedural]]: the benchmark, the tracks and the score normalisation.
- uses [[espeholt2018impala]]: the encoder it modifies.
- related [[sokar2023dormant]]: the dormant-neuron measure and the ReDo baseline.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

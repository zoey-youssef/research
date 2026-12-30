---
id: obandoceron2024mixtures
title: Mixtures of Experts Unlock Parameter Scaling for Deep RL
authors: [Johan Obando-Ceron, Ghada Sokar, Timon Willi, Clare Lyle, Jesse Farebrother, Jakob Foerster, Gintare Karolina Dziugaite, Doina Precup, Pablo Samuel Castro]
year: 2024
venue: ICML 2024
url: https://arxiv.org/abs/2402.08609
arxiv: 2402.08609
doi:
pdf_sha256: 285761fe2815129c9abf1b7c42bb7a9844ab4c46aad2655b62e362c789fa6cb5
tags: [mixture-of-experts, network-scaling, value-based-rl, atari]
area: rl-algorithms
area2:
status: read
read: 2026-12-30
---

# Mixtures of Experts Unlock Parameter Scaling for Deep RL

## TL;DR

Replaces the penultimate dense layer of value-based Atari agents with a mixture of experts. A soft
mixture gains with more experts, where widening the dense layer loses; hard top-1 routing does not
scale. All agents are single-task, one network per game.

## Problem

In deep RL, adding parameters often lowers final performance, so there are no scaling laws like
those of supervised learning (Sec. 1, p. 1). The paper asks whether MoE modules let value-based
networks use more parameters (Sec. 1, p. 2).

## Method

### Setup

- Value-based agents from stacked Atari frames: DQN and Rainbow online, CQL and CQL+C51 offline,
  DrQ(ε) and DER in the low-data regime; Dopamine, ALE with sticky actions (Sec. 4, p. 4;
  Sec. 5.1-5.2, p. 7). Observations are 84x84 with 4 frames stacked (Table 4, p. 16).
- 20 games for most experiments, 26 for the 100k-benchmark agents, 60 for one check
  (App. A, p. 14); 17 games offline (Sec. 5.1, p. 7). One agent is trained per game.

### Architecture and sizes

- Encoder: mostly Impala, also the DQN CNN; then dense layers of width 512 (Sec. 4, p. 4;
  Table 2, p. 15).
- The penultimate layer is replaced by n experts, each a copy of that layer (same dimension), so
  the layer's width grows n times; n = 1, 2, 4, 8 (Sec. 3, p. 3; Fig. 1, p. 1).
- Tokens: the encoder output (h × w × d) is split into h × w tokens of size d ("PerConv"); a
  linear projection after each expert keeps size d (Sec. 3, p. 4).
- Soft MoE: dispatch and combine weights are softmaxes of XΦ, with Φ learned, so every expert
  runs on a weighted mix of all tokens. Top1-MoE: a learned router sends each token to one
  expert (Sec. 2.2, p. 3; Sec. 4.2, pp. 5-6).

### Objective

- The base agent's loss, unchanged. Load-balancing and importance losses are added only in the
  Top1-MoE ablation (Sec. 4.2, p. 6).

### Training and compute

- 200M frames, 5 seeds, IQM of human-normalised score with 95% stratified bootstrap intervals
  (Sec. 4, p. 4); 50M for DrQ(ε) and DER (Fig. 12, p. 8); 200 iterations of 62,500 updates
  offline on 5%, 10% or 50% of a DQN's replay (Sec. 5.1, p. 7).
- Tesla P100; about 4 days per run (Sec. 4, p. 4).
- Batch 32, Adam at 6.25e-5 for DQN and Rainbow, replay 1M, update every 4 steps
  (Table 2, p. 15).

### Design choices

- MoE in place of the penultimate layer rather than widening it (C1, C2).
- Soft over hard routing (C3, C5); load balancing does not rescue Top1 (C5).
- PerConv tokens over per-feature or whole-output tokens (C7).
- A learned Φ over a random one (C8).
- One feed-forward layer per expert, not whole-network experts or an MoE at every layer (C13).
- No ℓ2 normalisation in the MoE layer for this small-token setup (Sec. 5.3, p. 7; C13).

## Assumptions

- A1: The agents are value-based and learn off-policy from a replay buffer or a fixed dataset
  (Sec. 7, p. 8).
- A2: Single-task learning: each network learns one game (Sec. 7, p. 8).
- A3: Discrete-action Atari games seen as pixels (Sec. 4, p. 4).
- A4: Training runs for tens of millions of frames or more (Sec. 5.2, p. 7).
- A5: A convolutional encoder whose spatial output can be cut into tokens (reader's inference,
  Sec. 3, p. 4, App. F, p. 21).
- A6: Dense-only networks on MuJoCo continuous-control tasks, the setting of the PPO and SAC
  runs (App. F, p. 21).

## Claims

- C1: With Soft MoE in the penultimate layer, performance holds or rises as experts go from 1 to
  8; in Rainbow, 1 to 8 experts gives about a 20% IQM gain (Impala encoder, 200M frames, 20
  games) [A1, A2, A3, A4, A5] (Sec. 4.1, Fig. 1, pp. 4-5).
- C2: Widening the baseline's penultimate layer by the same factor lowers performance; in Rainbow,
  a multiplier of 8 instead of 1 loses around 40% [A1, A2, A3, A4] (Sec. 4.1, p. 5, Fig. 1, p. 1).
- C3: Top1-MoE helps in Rainbow but not DQN, and does not improve with more experts
  [A1, A2, A3, A4, A5] (Sec. 4.1, p. 5, Fig. 1, p. 1).
- C4: Dividing each Soft MoE expert's dimension by the number of experts, so parameters are about
  those of the baseline, keeps Rainbow's performance without a significant loss
  [A1, A2, A3, A4, A5] (Sec. 4.2, Fig. 5, p. 3, p. 5).
- C5: The load and importance losses do not bring Top1-MoE with 8 experts up to the baseline on
  DQN or Rainbow [A1, A2, A3, A4, A5] (Sec. 4.2, Fig. 9, pp. 5-6).
- C6: With replay ratio raised from 0.25 to 2, Soft MoE (8 experts) stays well above the baseline
  in DQN and Rainbow [A1, A2, A3, A5] (Fig. 4, p. 3, Sec. 4.1, p. 5).
- C7: In Rainbow with 8 experts, Soft MoE does best with PerConv tokens and Top1-MoE with
  per-feature tokens; a single token per input is worst for both [A1, A2, A3, A4, A5]
  (Fig. 6, p. 4, Sec. 4.2, p. 5).
- C8: Soft MoE with a random, fixed Φ does worse than with a learned Φ (Rainbow, Impala, 8
  experts) [A1, A2, A3, A4, A5] (Fig. 8, Sec. 4.2, p. 5).
- C9: Soft MoE still beats the baseline with the DQN CNN encoder, and Rainbow with Impala and 8
  experts beats it over all 60 games [A1, A2, A3, A4, A5] (Fig. 7, p. 4, Fig. 8, Sec. 4.2, p. 5).
- C10: In Rainbow on three games (Asterix, Pong, SpaceInvaders) over 50M frames, MoE networks have
  higher empirical NTK rank, negligible dormant neurons and smaller feature norms than the
  baseline; the authors do not claim this causes the gain [A1, A2, A3, A5]
  (Sec. 4.3, Fig. 10, p. 6).
- C11: Offline on 17 games, Soft MoE with CQL or CQL+C51 gets the best final aggregate; Top1-MoE
  improves CQL+C51 but not CQL. The ranking depends on the data fraction: with 50% of the data,
  CQL+C51 with Soft MoE ends below its baseline [A1, A2, A3, A5]
  (Sec. 5.1, p. 7, Fig. 11, p. 8, Fig. 17, p. 19).
- C12: At 100k interactions DrQ(ε) and DER show no real difference between variants; trained to
  50M frames both gain with Soft MoE, DER more [A1, A2, A3, A4, A5] (Sec. 5.2, p. 7, Fig. 12, p. 8).
- C13: Among Soft MoE variants, ℓ2 normalisation helps whole-network experts (in DQN beating the
  regular setup), and a separate MoE at every layer gives little gain and, with normalisation,
  does not learn at all [A1, A2, A3, A5] (Sec. 5.3, p. 7, Fig. 13, p. 9).
- C14: On wall-clock time Soft MoE and the baseline do not differ noticeably and Top1-MoE is
  slightly faster (Rainbow, 20 games, 3 runs) [A1, A2, A3] (App. E, p. 20).
- C15: In initial experiments with PPO (9 MuJoCo-Brax environments) and SAC (28 MuJoCo
  environments), whose networks are dense only, Soft MoE gives no significant gain or loss; top-k
  MoE hurts PPO [A2, A6] (App. F, p. 21).
- C16: In Rainbow, Soft MoE with a single expert already gives a statistically significant gain over
  the baseline; in DQN a single expert scores below the baseline [A1, A2, A3, A4, A5]
  (Sec. 4.2, Sec. 7, Fig. 1, p. 1, p. 5, p. 8).

## Implementation notes

- Impala encoder sizes: Table 4 lists 32, 64, 64 channels with 8x8, 4x4, 3x3 filters for both
  encoders, while App. D says Impala's default filter is 3x3; take the sizes from the code, not
  the table (source: Table 4, p. 16; App. D, p. 20).
- Code is in Dopamine under `dopamine/labs/moes` (source: authors' code
  https://github.com/google/dopamine/tree/master/dopamine/labs/moes, as cited by
  Trumpp et al. 2025, arXiv:2503.05546, App. B.2; commit not recorded).
- Expert hidden layout and the Φ initialisation are not given (source: assumption).

## Limitations / open questions

- The setting is narrow: the penultimate layer of value-based agents, off-policy, single-task
  (Sec. 7, p. 8).
- App. F offers two possible reasons for no gain on MuJoCo: dense-only networks, or saturated
  scores; neither is tested (App. F, p. 21).
- App. A says results are reported at 40M steps unless stated otherwise, while Sec. 4 says 200M
  (p. 4, p. 14).
- The text says 10% of the offline data gives similar improvements and points to Fig. 17; there,
  Soft MoE ends above the baseline with 10% but below it with 50% (Sec. 5.1, p. 7, Fig. 17, p. 19).
- Fig. 11 does not state its data fraction; by elimination it is 5% (reader's inference,
  Sec. 5.1, p. 7).
- Open question: does the gain come from the experts or from not flattening the encoder output?
  Sec. 7 says likely both sparsity and the modules, and a single expert already helps Rainbow but
  not DQN (C16); Trumpp et al. 2025 cite a later paper that attributes it to tokenization.
- Open question: nothing here routes by task or game. PPO on image games is not tested in this
  paper; [[trumpp2025impoola#C7]] reports Soft MoE (10 experts) improving PPO with Impala on
  Procgen, one network per game.

## Related

- related [[evci2020rigging]]: the paper reads MoE as a form of structured sparsity and cites it.
- related [[espeholt2018impala]]: the encoder used in most experiments.
- uses [[sokar2023dormant]]: its dormant-neuron measure, in the analysis of why MoE helps.
- related [[lee2022multigame]]: how score grows with model size, there for one network over many
  Atari games trained offline.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

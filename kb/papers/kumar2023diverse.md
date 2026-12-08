---
id: kumar2023diverse
title: Offline Q-Learning on Diverse Multi-Task Data Both Scales And Generalizes
authors: [Aviral Kumar, Rishabh Agarwal, Xinyang Geng, George Tucker, Sergey Levine]
year: 2023
venue: ICLR 2023 (arXiv v2 read)
url: https://arxiv.org/abs/2211.15144
arxiv: 2211.15144
doi:
pdf_sha256: a2905427fb2f3b649e46df665a9098c17c590f088016253f7e26c41c96624a7d
tags: [offline-rl, atari, multi-game, cql, scaling, fine-tuning, dqn-replay]
area: offline-in-context-rl
area2: game-agents
status: read
read: 2026-12-08
---

# Offline Q-Learning on Diverse Multi-Task Data Both Scales And Generalizes

## TL;DR

CQL with group-norm ResNets, a C51 cross-entropy TD loss and unit-norm features trains one policy on
40 Atari games: 77.8% IQM human-normalised on suboptimal replay (data 51%, DT 30.6%) and 114.1% on
full replay (DT 111.8%). Its encoder also fine-tunes to new games and variants.

## Problem

Offline Q-learning had mostly been small and single-task, and scaling its networks was reported to
destabilise it; a prior multi-game study found CQL with IMPALA networks did not improve with size.
Broad generalising policies came mainly from supervised (BC, return-conditioned) methods
(Sec. 1, Sec. 2, pp. 1-3).

## Method

### Setup

- DQN-replay data for the 40 training games of Lee et al. (2022), collected with sticky actions.
  Suboptimal: first 20% of each game's run (10M transitions per game, 400M total, behaviour IQM
  51%). Near-optimal: all 50M per game (2B total, behaviour IQM 93.5%) (Sec. 3, p. 4, App. B.3,
  p. 18).
- Evaluation: online, without sticky actions, epsilon-greedy 0.001, average return over 125K
  steps; IQM and median human-normalised score; main experiments one seed (Sec. 3, p. 4, App. B.3,
  p. 18).
- Frames 84x84 grey, 4 stacked, frame skip 4, rewards clipped to [-1, 1], terminal on game over,
  108K frames max, discount 0.99 (Table B.1, p. 19).

### Architecture and sizes

- ResNet-34/50/101/152 (the scaling sweep, IMPALA included, is said to span 1M to 100M
  parameters) with group norm (group size 4) instead of batch norm, a learned spatial embedding multiplied into the
  feature map instead of global pooling, then a 2048-unit layer with layer norm and three
  1024-unit ReLU layers, features divided by their l2 norm (gradients pass through), and one linear
  head per game (|A| x 51 logits for C51) (Sec. 4, p. 5, Sec. 5.1, p. 6, App. B.1, pp. 17-18).
- The main model is ResNet-101, about 80M parameters (Table C.1, p. 20, Fig. 6, p. 7).

### Objective

- CQL: alpha * E[log sum_a exp Q(s,a) - Q(s, a_data)] plus a TD error; C51 cross-entropy (51 atoms
  on [-20, 20]) in the main results, mean-squared error as the ablation (Eq. 1, p. 4, App. B.2,
  p. 18).
- alpha = 0.05 for C51, 0.1 for MSE (Sec. 3, p. 4, Table B.1, p. 19). n-step returns with n = 3.

### Training and compute

- ResNet-101: 10M gradient steps, batch 512 (128 game indices sampled with replacement, 4
  transitions each), learning rate 2e-4, target update every 2000 steps; still improving at the end
  (App. B.3, p. 18).
- Cloud TPU v3 (64/128 cores), per-device batch 4 (App. A.3, p. 16). Wall-clock time: not stated.
- Offline fine-tuning: 1% uniformly subsampled data of a held-out game, encoder transferred,
  feed-forward part reinitialised, batch 32, lr 5e-5, alpha 0.05, 300k steps (Sec. 5.2, p. 7,
  App. B.4, p. 18).
- Online fine-tuning: C51 with n = 3, Dopamine settings, lr the better of {1e-5, 5e-5} per game,
  3M frames (App. B.4, p. 18, Fig. 8, p. 9).

### Design choices

- C51 cross-entropy over MSE (C7); feature normalisation (C8); learned spatial embedding (C9);
  keeping CQL's pessimism (C10, C11); ResNets over IMPALA (C6). Group over batch norm is argued
  from the per-device batch of 4, without an ablation (App. A.3, p. 16).

## Assumptions

- A1: ALE Atari with DQN-replay data collected with sticky actions, 40 training games, evaluated
  without sticky actions (Sec. 3, p. 4, App. B.3, p. 18).
- A2: The "suboptimal" data are the first 20% of an online DQN run per game and the
  "near-optimal" data the whole run (Sec. 3, p. 4).
- A3: Main results use one seed; aggregates are IQM or median human-normalised scores over games
  (Sec. 3, p. 4).
- A4: The model is scaled QL (CQL, ResNet with group norm and spatial embeddings, feature
  normalisation, one head per game, C51 unless stated) (Sec. 4, p. 5).
- A5: Baseline numbers (DT, CPC, multi-task IMPALA DQN, CQL with IMPALA, IMPALA scaling) come from
  Lee et al. 2022, not rerun here; DT uses data augmentation, scaled QL does not (Sec. 5, p. 6,
  Sec. 5.2, p. 8, App. B.5, p. 19, Sec. 6, p. 10).
- A6: New-game fine-tuning uses 5 held-out games (Alien, MsPacman, Pong, SpaceInvaders,
  StarGunner), 1% of each game's replay, and DQN-normalised scores (Sec. 5.2, p. 7, Fig. 7, p. 7).
- A7: New-variant fine-tuning uses the modes Freeway m1d0, Hero m1d0 and Breakout m12d0 of games
  in the training set, with 2 runs (Sec. 5.2, p. 8, Fig. 8, p. 9).

## Claims

- C1: On the suboptimal 40-game data (400M transitions; 84x84 grey frames, evaluation without sticky
  actions, one seed), scaled QL with 80M parameters reaches
  77.8% IQM human-normalised against 51% for the dataset trajectories, about 2.5x DT's 30.6%, though
  DT (200M) has over twice the parameters and uses augmentation; superhuman on about 40% of games
  [A1, A2, A3, A4, A5] (Fig. 2, Fig. 5, Sec. 5, p. 3, p. 6).
- C2: On the same suboptimal data behaviour cloning (same architecture, 80M) and DT are far below
  the dataset's own score, while scaled QL exceeds it [A1, A2, A3, A4, A5] (Fig. 2, Fig. 5,
  p. 3, p. 6).
- C3: Table C.1 (suboptimal data, raw scores, 84x84 frames, no sticky actions at evaluation, one seed): scaled QL beats BC (80M) on 31 of 40 games, DT
  (200M) on 28, DT (40M) on 27 and the online multi-task DQN on 19; it is above the human score on
  17 [A1, A2, A3, A4, A5] (Table C.1, p. 20).
- C4: On near-optimal data (2B transitions; 84x84 frames, no sticky actions at evaluation, one seed)
  scaled QL (80M) reaches 114.1% IQM and 98.9% median,
  against 111.8% and 78.2% for DT (200M); the IQM gap is small [A1, A2, A3, A4, A5] (Fig. 5,
  Fig. A.2, p. 6, p. 15).
- C5: Table C.2 (near-optimal data, 84x84 frames, no sticky actions at evaluation, one seed): scaled QL beats BC (200M) on 29 of 40 games, DT (200M) on 24,
  DT (40M) on 25 and the online multi-task DQN on 24 [A1, A2, A3, A4, A5] (Table C.2, p. 21).
- C6: On near-optimal 40-game data (one seed), performance of scaled QL rises with ResNet size
  (ResNet-34 to -152 with MSE; ResNet-50 to -101 with C51), whereas CQL with three IMPALA widths
  stays flat or falls; the paper attributes poor scaling largely to the IMPALA architecture [A1, A2,
  A3, A4, A5] (Fig. 6, Sec. 5.1, pp. 6-7).
- C7: Table 1, 40 games, one seed, median human-normalised: C51 beats MSE TD error, ResNet-50 53.5% vs 41.1%
  and ResNet-101 98.9% vs 59.5% [A1, A3, A4] (Table 1, p. 9).
- C8: Table 2, 6-game setting on the first 20% data, median human-normalised, with vs without
  feature normalisation: ResNet-34 78.0% vs 50.9%, ResNet-50 83.5% vs 73.9%, ResNet-101 98.0% vs
  80.4% [A1, A2, A3, A4] (Table 2, Sec. 5.3, p. 9).
- C9: Table A.1, 40 games, ResNet-101, one seed: learned spatial embedding gives median 98.9% and IQM 114.1%
  against 54.9% and 68.9% without, and is better on 27 of 40 games [A1, A3, A4] (Table A.1,
  p. 16).
- C10: Table A.3, 40 games, ResNet-101, one seed: removing CQL's regulariser (alpha = 0) drops the median from
  98.9% to 11.1% and IQM from 114.1% to 13.5%, worse than random on many games; 6 of 40 games are
  slightly better without it [A1, A3, A4] (Table A.3, App. A.4, p. 17).
- C11: Table A.2, 6 games, ResNet-50, 100 epochs on the whole replay: with CQL IQM is 223.4%,
  without 188.3%; Asterix alone is better without (38000 vs 35200), Seaquest and SpaceInvaders more
  than double with it [A1, A3, A4] (Table A.2, App. A.4, pp. 16-17).
- C12: Offline fine-tuning to 5 unseen games on 1% of their data (300k steps, batch 32, DQN-normalised
  score, ResNet-101): scaled QL pretraining beats other
  methods by 82% on average and scaled QL from scratch by 45%; it is not best on every game (DT
  pretrained is higher on StarGunner) [A1, A4, A5, A6] (Fig. 7, p. 7).
- C13: Self-supervised pretraining (CPC, and MAE with an 80M ViT-Base frozen encoder under the
  scaled QL head and loss) does not give good offline fine-tuning on average [A1, A4, A5, A6]
  (Fig. 7, Sec. 5.2, pp. 7-8).
- C14: The paper reports positive transfer to new games from Q-learning pretraining, in contrast to
  negative transfer seen in mostly online multi-game Atari work [A1, A4, A6] (Sec. 5.2, p. 8).
- C15: Online fine-tuning for 3M frames on Freeway, Hero and Breakout variants (ResNet-101, 2 runs): pretrained scaled
  QL beats scaled QL from scratch and a single-game DQN trained for 50M frames (16x the data); MAE
  frozen features do poorly [A1, A4, A7] (Fig. 8, Sec. 5.2, pp. 8-9).
- C16: Online fine-tuning to an entirely new game (SpaceInvaders) did not work well for any of the
  pretrained representations [A1, A4] (Sec. 6, Fig. A.1, p. 10, p. 15).
- C17: Discrete BCQ also scales from ResNet-34 (31M) to ResNet-50 (60M) in the 6-game setting at
  100 epochs (6.25M steps), though below CQL in IQM [A1, A3] (Fig. A.3, App. A.2, pp. 15-16).

## Implementation notes

- Which dataset Tables 1, A.1 and A.3 use is not stated in their captions; their 98.9% median and
  114.1% IQM equal the near-optimal results (source: assumption).
- Figure 8 values, read from the chart and approximate: Freeway about 24 (scratch 0, single-game
  DQN 7), Hero 7000 (5400, 1600), Breakout 155 (36, 68) (source: Fig. 8, p. 9).
- Figure 6 values, approximate: MSE IQM about 53, 63, 75, 75% at 31M to 95M; C51 about 66% (60M)
  and 114% (80M); CQL with IMPALA about 38, 38, 35% at 30, 60, 120M (source: Fig. 6, p. 7).
- Fine-tuning CQL alpha tried {0.02, 0.05, 0.07, 0.1}; 0.05 was best (source: App. B.4, p. 18).
- C51 support was widened to [-20, 20] to give CQL room; dataset Q-values stay around 8-9
  (source: App. B.2, p. 18).
- MAE: 2 epochs over the multi-task data on 84x84x4 inputs, Scenic library (source: App. B.4,
  pp. 18-19).
- BCQ threshold tau = 0.3 after a sweep over {0.05, 0.1, 0.3} (source: App. A.2, pp. 15-16).

## Limitations / open questions

- One seed for the main experiments, from compute cost (Sec. 3, p. 4); online fine-tuning has 2
  runs (Fig. 8, p. 9).
- The recipe is not claimed optimal; no data augmentation; online fine-tuning to a new game failed
  (Sec. 6, p. 10). Whether C51 helps by being distributional or categorical is open, as are other
  feature normalisations (Sec. 5.3, p. 9).
- Evaluation turns sticky actions off although the data were collected with them, to match Lee et
  al. (App. B.3, p. 18).
- Inconsistency: the introduction says more than 100% human-level on most games for the suboptimal
  setting (p. 2), while Fig. 2 says superhuman on 40% of games (p. 3) and Table C.1 gives 17 of 40
  above human (p. 20).
- Inconsistency: the "6 game" ablation text lists five games (p. 9); Table A.2 adds Q*bert (p. 17).
- Reader's observations: in Fig. 2 the suboptimal-data median of scaled QL (about 57%) is near the
  behaviour line and below the online DQN, unlike the IQM (p. 3); the C51 scaling trend rests on two
  sizes, and the MSE median dips from ResNet-34 to ResNet-50 (Fig. 6, p. 7).
- Inconsistency: the text says BC uses scaled QL's architecture (p. 5), but the near-optimal BC
  columns are labelled 200M against scaled QL's 80M (p. 15, p. 21).
- Reader's observation: Fig. 7 has an unlabelled grey bar, probably a from-scratch baseline (p. 7).

## Related

- uses [[kumar2020conservative]]: the CQL regulariser, here with a C51 TD loss (Eq. 1, p. 4).
- uses [[agarwal2020optimistic]]: DQN-replay data (Sec. 3, p. 4).
- uses [[agarwal2021deep]]: IQM and performance profiles (Sec. 3, p. 4).
- contradicts [[lee2022multigame]]: C6 puts CQL's failure to scale down to the IMPALA
  architecture and gets scaling with ResNets, against lee2022multigame#C5's attribution of CQL's
  inverse scaling to TD instability with larger models (Sec. 5.1, pp. 6-7).
- related [[kumar2022prefer]]: same group; the theory that offline RL wins on suboptimal data that
  this setting probes.
- related [[cheng2025jointly]]: uses Scaled QL (80M) as a baseline on 15 games with 10% data and
  held-out fine-tuning, a smaller-data setting than here ([[cheng2025jointly#C1]]).
- related [[pan2026mhwa]]: lists Scaled-QL among its multi-game Atari baselines.
- related [[he2016deep]]: the ResNet backbone, with group norm (Sec. 4, p. 5).
- related [[espeholt2018impala]]: the IMPALA CNN that does not scale here (Sec. 5.1, p. 6).
- related [[hessel2019popart]]: cited on gradient interference between games and adaptive
  normalisation (Sec. 4, p. 5).
- related [[farebrother2020generalization]]: source of the game variants used for online
  fine-tuning (Sec. 5.2, p. 8).
- related [[machado2018revisiting]]: the sticky-action and game-mode protocol (Sec. 5.2, p. 8).
- related [[reed2022generalist]]: the supervised (BC) generalist it is contrasted with (Sec. 2,
  p. 3).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

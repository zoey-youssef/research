---
id: xu2023crosstask
title: On the Feasibility of Cross-Task Transfer with Model-Based Reinforcement Learning
authors: [Yifan Xu, Nicklas Hansen, Zirui Wang, Yung-Chieh Chan, Hao Su, Zhuowen Tu]
year: 2023
venue: ICLR 2023
url: https://arxiv.org/abs/2210.10763
arxiv: 2210.10763
doi:
pdf_sha256: 0f42789aa31fd37c6c08cce6231f4bd8a767f2090f81b672e9159c29a3683e26
tags: [atari, transfer, pretraining, efficientzero, world-model, sample-efficiency, shooter]
area: model-based-rl
area2: cross-domain-transfer
status: read
read: 2026-12-21
---

# On the Feasibility of Cross-Task Transfer with Model-Based Reinforcement Learning

## TL;DR

XTRA pretrains a world model on other Atari games and tunes it online with their data kept. On 5
shooters at 100k steps its mean ratio to small-network EfficientZero is 1.36; with pretraining only
1.02, data only 1.11; its own larger network from scratch gets 0.69.

## Problem

Model-based RL learns each Atari game from scratch. Pretraining had mostly been used for the same
task or frozen encoders; whether a world model pretrained on different games speeds online RL on a
new one was open, and naive fine-tuning was found to fail or hurt (Sec. 1, p. 2).

## Method

### Setup

- Source games give fixed datasets of (frames, action, reward); the target gives 100k online
  environment steps (Sec. 2, p. 3, Sec. 4, p. 5). Observations are 96x96, 4 stacked frames, frame
  skip 4, reward clipping, episode ends on life loss (Table 8, p. 19).
- Similar-game setting: for each of 5 shooters (Assault, Carnival, Centipede, Demon Attack, Phoenix)
  and 5 maze games (Alien, Amidar, Bank Heist, Ms Pacman, Wizard of Wor), pretrain on the other 4 of
  its category (Table 1, p. 6).
- Diverse setting: one model pretrained on Carnival, Centipede, Phoenix, Pooyan, Riverraid, Video
  Pinball, Wizard of Wor and Yars' Revenge, tuned on Assault, BattleZone, Hero, Krull, Seaquest
  (Table 9, p. 21).

### Architecture and sizes

- EfficientZero: encoder h, latent dynamics g and reward, policy, value heads f, with MCTS (Sec. 2,
  p. 3). The default "-L" variant has 4 residual blocks per stage in h instead of 1; g and f are
  unchanged (Sec. 4, p. 6, App. J, p. 18). The larger encoder has 4 times the parameters; counts
  are not stated (Sec. 4, p. 6).

### Objective

- EfficientZero's reward, policy, value and latent-consistency losses (Eq. 3, p. 14). During tuning:
  target-game loss (weight 1) plus a weighted loss per source game (Eq. 1, p. 4).
- A source game's weight is the share of the last N steps in which the cosine similarity of its
  gradient and the target's exceeded 0.1; weights start at 1 until 10k steps (Eq. 2, Eq. 4, p. 14).

### Training and compute

- Source data: 64 trajectories from each of 12 EfficientZero checkpoints (every 10k of 120k training
  steps), about 1M transitions per game on average (636k for Assault) (App. F, p. 16).
- Pretraining: an offline "teacher" per source game, then one student distilled from the teachers'
  policy and value outputs and the logged rewards (Sec. 3.1, p. 4).
- Tuning: 100k environment steps, batch 256 target plus 256 source (Table 8, p. 19). The extra 20k
  gradient steps of EfficientZero are used only in Table 2 (App. K, p. 19). Hardware and wall-clock
  time are not stated.

### Design choices

- Distil teachers instead of multi-game offline RL, which did not learn (C14).
- Keep training on source data while tuning, to stop forgetting (C5).
- Re-weight source games by gradient similarity (C6).
- Larger encoder for XTRA (C3, C15).

## Assumptions

- A1: Atari 2600 games from pixels with discrete actions (at most 18), a 4-frame stack treated as
  the state (Sec. 2, p. 3, Table 8, p. 19, App. N, p. 20)
- A2: the target budget is 100k environment steps (Sec. 4, p. 5)
- A3: the learner is model-based (EfficientZero with search) (Sec. 4, p. 6)
- A4: the source games' data is kept and trained on alongside the target (Sec. 3.2, p. 4)
- A5: source data comes from agents of the same algorithm that learned each source game, early to
  late in training (App. F, p. 16)
- A6: source and target share a game category as the authors assigned it by mechanics; no
  similarity is measured (Sec. 4, p. 6, App. N, p. 20)

## Claims

- C1: In the similar-game setting XTRA scores, relative to EfficientZero at 100k steps (mean of
  per-game ratios, 5 seeds, 32 episodes), mean 1.36 and median 1.28 on the 5 shooters, 1.11 and 1.14
  on the 5 maze games, 1.23 and 1.25 over all 10 [A1, A2, A3, A4, A5, A6] (Table 1, p. 6)
- C2: Per game XTRA beats EfficientZero on 8 of 10, from Centipede +71% to Amidar -18% (Wizard of
  Wor -5%); the 5 shooters are +26% Assault, +28% Carnival, +71% Centipede, +23% Demon Attack, +33%
  Phoenix [A1, A2, A3, A4, A5, A6] (Fig. 14a, p. 20, Table 1, p. 6)
- C3: From scratch, the larger encoder that XTRA uses does worse than the small one (mean 0.69 on
  shooters, 0.90 on mazes, against 1.00), and XTRA beats this same-size scratch baseline on all 10
  games, by 6% to 375% [A1, A2, A3, A4, A5, A6] (Table 1, p. 6, Fig. 14b, p. 20)
- C4: With no pretraining but the source games' data still trained on during tuning, shooters score
  mean 1.11, median 0.82 (maze 0.82 and 0.88, all 0.96 and 0.85); on Centipede this beats full XTRA
  (6322.7 against 5681.4) [A1, A2, A3, A4, A5, A6] (Table 1, p. 6)
- C5: Pretraining followed by plain fine-tuning (no source data) scores mean 1.02, median 1.15 on
  shooters and 1.06, 1.11 on mazes, against 1.36 and 1.11 mean with the source data
  [A1, A2, A3, A5, A6] (Table 1, p. 6)
- C6: With all source weights fixed at 1 instead of re-weighted, shooters score higher than full
  XTRA (mean 2.06, median 1.65, mostly Demon Attack 51045.9 and Phoenix 22873.9) and mazes much lower
  (0.70, 0.64) [A1, A2, A3, A4, A5, A6] (Table 1, p. 6)
- C7: Pretrained on 4 maze games and tuned on the 5 shooters, the aggregate curve ends near 0.73 of
  EfficientZero's 100k score (read off the figure): about the same-size scratch baseline (near 0.69)
  and well below the small one (1.0), against 1.36 from shooters. Up to about 60k steps it is at or
  above the small one and falls behind after. The text calls it similar to EfficientZero from
  scratch [A1, A2, A3, A4, A5] (Fig. 6a, p. 7, Sec. 4.1, p. 8)
- C8: Loading only parts of the pretrained model, shooters end (read off the figure) near 0.69 with
  none, 0.87 with the encoder, 1.05 with encoder and dynamics, 1.05 with all; the authors say
  encoder plus dynamics give most of the gain and the heads add none to sample efficiency
  [A1, A2, A3, A5, A6] (Fig. 7, p. 8, Sec. 4.1, p. 8)
- C9: With the pretrained encoder frozen, shooter scores are above scratch early and end below it
  (near 0.6 against 1.0, read off the figure) [A1, A2, A3, A5, A6] (Fig. 6b, p. 7, Sec. 4.1, p. 8)
- C10: Zero-shot on shooters XTRA's mean is 0.29 and median 0.24 of EfficientZero's 100k score
  (multi-game behaviour cloning 0.02, 0.01); Phoenix alone reaches 8073.4 (scratch at 100k: 10954.9),
  while Assault, Centipede and Demon Attack score below a random policy
  [A1, A3, A5, A6] (Table 1, p. 6, Table 3, p. 15)
- C11: In the diverse setting XTRA's mean human-normalised score on 5 targets is 1.87 against
  EfficientZero's published 1.29 (median 0.35 against 0.33); it is higher on Assault, BattleZone,
  Hero and Krull and lower on Seaquest [A1, A2, A3, A4, A5] (Table 2, p. 7)
- C12: In the diverse setting the mean human-normalised score rises with the number of source games:
  1.23 with 0, 1.65 with 2, 1.74 with 4, 1.87 with 8 [A1, A2, A3, A4, A5] (Table 7, p. 18)
- C13: The same pretrain-then-fine-tune scheme on model-free CURL does not help consistently: mean
  relative to EfficientZero goes from 0.44 to 0.39 on shooters and 1.05 to 1.04 on mazes; in the
  diverse setting mean human-normalised score goes from 0.75 (CURL's published figure) to 0.60,
  median from 0.36 to 0.40 [A1, A2, A5, A6] (Table 5, p. 17, Table 4, p. 17, Sec. 4.1, p. 7)
- C14: One model trained by offline RL on 4 games together achieves low scores, while the distilled
  student is comparable to single-game offline models on 3 of the 4 [A1, A3, A5] (Fig. 10, p. 15,
  App. C, p. 15)
- C15: Doubling the from-scratch larger model's batch to 512 (target data only) does not change its
  aggregate performance significantly (which games is not said), so the authors rule out batch size
  [A1, A2, A3] (Fig. 13, p. 20, App. L, p. 20)
- C16: In the diverse setting mean human-normalised score is 1.87 for full XTRA, 1.50 without
  source data while tuning, 1.43 without pretraining and 1.66 without re-weighting (medians 0.35,
  0.30, 0.26, 0.23), against 1.23 (median 0.22) for the same-size network from scratch and
  EfficientZero's published 1.29 (0.33) [A1, A2, A3, A4, A5] (Table 6, p. 17, Table 7, p. 18)
- C17: In the diverse setting the three targets whose categories no source has, BattleZone (tank),
  Hero and Krull (adventure), score 1.45, 1.56 and 1.38 times the same-size network from scratch
  (5%, 14% and 37% over published EfficientZero), while Seaquest, a shooter like most sources,
  does not gain [A1, A2, A3, A4, A5] (Table 7, p. 18, Table 9, p. 21, Fig. 14c, p. 20)

## Implementation notes

- Weight updates start at 10k steps; a source counts as similar at cosine similarity above 0.1
  (source: App. B, p. 14)
- The re-weighting period T and window N are not given (source: Sec. 3.2, p. 5)
- Code is linked from the project page nicklashansen.github.io/xtra, not read here
  (source: footnote on p. 1)

## Limitations / open questions

- The paper presents itself as a feasibility study (Sec. 6, p. 9).
- Table 9 marks 6 of the 8 "diverse" source games as shooters (Carnival, Centipede, Phoenix, Pooyan,
  Riverraid, Yars' Revenge) and 2 of the 5 targets (Assault, Seaquest), although the text says these
  games have no discernible properties in common (Sec. 4.1, p. 7, Table 9, p. 21). So the diverse
  set is mostly shooters as sources, but the three targets in other categories gain (C17), which is
  in tension with reading C7 as showing that the source must share the target's genre (reader's
  reading).
- The diverse comparison uses EfficientZero numbers from its paper, not rerun (Table 2, p. 7); Krull
  (5.75 against 3.81 human-normalised) makes up about two thirds of the 0.58 mean gap (reader's
  calculation).
- Reader's reading of C3 to C5, on the 5 shooters against the same-size scratch network (mean 0.69,
  median 0.83 of the small one): pretraining alone (1.02, 1.15) beats it on mean, median and all 5
  games (1.20 to 3.52 times); source data alone (1.11, 0.82) beats it on the mean and 4 games but
  not on the median; both together (1.36, 1.28) have the highest mean and median of the three.
  On mazes (scratch 0.90, 0.92) pretraining alone is above it and data alone below (Table 1, p. 6).
- Open question: which part matters for unrelated sources? The ablations with and without
  pretraining are run on the similar and the diverse sets (C4, C5, C16), not on maze to shooter.
- Open question: Fig. 7's full load ends near 1.05, close to C5, not to XTRA's 1.36; whether the
  component study kept the source data is not stated.
- Table 1 gives no spread for the baselines or ablations; XTRA's per-seed scores are in Table 3
  (Demon Attack from 8051 to 27574) and Figs. 1, 7, 11 and 12 show 95% intervals (Table 3, p. 15).
- All 5 shooters are fixed-screen games with the player's gun at or near the bottom (reader's
  observation of Fig. 16, p. 23). No scrolling shooter is a target; River Raid, which scrolls
  vertically (reader's knowledge), is one of the diverse sources.

## Related

- uses [[ye2021mastering]]: EfficientZero is the backbone, the baseline and the source-data agent.
- related [[parisotto2016actor]]: distils per-game teachers into one net, then learns a new game.
- related [[lee2022multigame]]: multi-game pretraining then fine-tuning on held-out games, offline.
- related [[schwarzer2021pretraining]]: there, pretraining a model-free learner's representation on
  other games' frames mostly lowered fine-tuned scores ([[schwarzer2021pretraining#C10]]).
- related [[taiga2023pretraining]]: transfer across variants of one game rather than across games.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

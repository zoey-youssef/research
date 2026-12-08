---
id: jiang2021prioritized
title: "Prioritized Level Replay"
authors: [Minqi Jiang, Edward Grefenstette, Tim Rocktäschel]
year: 2021
venue: ICML 2021 conference paper (read as arXiv v4)
url: https://arxiv.org/abs/2010.03934
arxiv: 2010.03934
doi:
pdf_sha256: ee6fc8b57fb78601ff45b1cdfb02e8d521bf6562fa5dc61555bbff65f5c4ee54
tags: [curriculum, level-replay, procedural-generation, procgen, minigrid, generalization, ppo, td-error]
area: generalization
area2: exploration
status: read
read: 2026-12-08
---

# Prioritized Level Replay

<!-- Read from arXiv v4 (26 PDF pages): main text pp. 1-9, references pp. 9-11 (p. 10 as text), appendices A-C pp. 12-26. Per-game curves (Fig. 11-18) were read for their captions and stars, not for values. -->

## TL;DR

PLR picks the next level by the agent's last value error on it, mixed with staleness. On Procgen easy
PPO's mean uniform-normalised test return rises to 128.3% (176.4% with UCB-DrAC); on MiniGrid it raises
ObstructedMazeGamut test return and speeds learning on MultiRoom.

## Problem

In procedurally generated (PCG) environments agents overfit, and methods to improve generalisation
sample training levels uniformly, independently of the policy, though what a level can teach depends
on the current policy (Abstract, p. 1, Sec. 1, p. 1). Curriculum methods that alter levels need
control of the generator, which a black-box PCG environment does not give (Sec. 2, p. 3).

## Method

### Setup

- A PCG environment returns a level for an identifier such as a random seed. PLR needs (i) levels
  that share latent dynamics, (ii) levels sampled in an identifiable way, (iii) the ability to set
  the environment to a given level; no ordering by difficulty and no control of the generator
  (Sec. 1, p. 2, Sec. 2, p. 3).
- Procgen: 16 games, 64x64x3 observations, 15 discrete actions; normalised return
  (R - Rmin) / (Rmax - Rmin) with Cobbe et al.'s constants (App. A.1, p. 12).
- MiniGrid: 7 discrete actions, modified to observe the full grid; MultiRoom-N4-Random (4
  difficulties), ObstructedMazeGamut-Easy (3) and -Medium (6) (App. A.2, pp. 12-14).

### Architecture and sizes

- Per visited level: a score S_i and the episode count C_i at its last sampling (Sec. 3, p. 3).
- Each new episode: a replay decision d from P_D; either a new unseen level (uniform) or a level
  from P_replay = (1 - rho) P_S + rho P_C (Eq. 1, Alg. 2, p. 3). P_D(d = 1) is annealed as the
  fraction of training levels seen (Sec. 3, p. 3).
- P_S(l_i) proportional to h(S_i)^(1/beta) with rank prioritisation h = 1 / rank(S_i) (Eq. 3, p. 4).
- P_C(l_i) proportional to staleness c - C_i, c the episodes sampled so far (Eq. 4, p. 4).
- Policy: Procgen, the ResBlock network of Cobbe et al.; MiniGrid, a 3-layer CNN (16, 32, 32
  channels, 2x2 kernels, stride 1; 64 channels in the last layer for ObstructedMazeGamut) with a
  hidden layer of 64 (Sec. 4, p. 5, App. A.2, p. 13).
- With T-step rollouts, partial-episode scores are stored and stitched (Alg. 3-4, pp. 25-26).

### Objective

- The learner is unchanged PPO with GAE; PLR replaces only experience collection (Sec. 3, p. 3,
  Sec. 4, p. 5).
- Score of a level: mean absolute GAE over the latest trajectory on it,
  S_i = (1/T) sum_t |sum_{k>=t} (gamma lambda)^(k-t) delta_k|, equivalent to the L1 value loss
  (Eq. 2, p. 4); gamma and lambda as in PPO (App. A.1, p. 12).

### Training and compute

- Procgen easy: 200 training levels, 25M steps, tested on the full level distribution; gamma 0.999,
  lambda 0.95, rollout 256, 3 epochs, 8 minibatches, 64 workers, Adam 5e-4; PLR beta 0.1, rho 0.1
  (App. A.1, Table 3, pp. 12-13).
- Procgen hard: 500 levels, 200M steps, 5 runs, the easy-setting hyperparameters; 128 environments on
  one actor, so minibatches are half those of Cobbe et al. and Wang et al. (App. A.1, p. 12).
- MiniGrid: 4,000 / 3,000 / 6,000 training levels (MultiRoom / Easy / Medium), 4 epochs, Adam 7e-4,
  rho 0.3 (Table 3, App. A.2, p. 13).
- PLR hyperparameters were searched on Procgen easy: every scoring function with rank and
  proportional prioritisation, beta in {0.1, 0.5, 1.0, 1.4, 2.0}, rho in {0.1, 0.3, 1.0}, 4 trials
  per setting over all 16 games, judged by mean unnormalised test return (App. A.1, p. 12).
- Hardware and wall-clock time: not stated.

### Design choices

- L1 value loss (GAE magnitude) over entropy, least-confidence, min-margin, 1-step TD error and
  signed GAE (Table 1, p. 5; C7).
- Rank over proportional prioritisation (C6); greedy prioritisation also tends to do worse
  (Sec. 3.1, p. 4).
- Mixing in staleness (C8).

## Assumptions

- A1: a seeded or indexed simulator that can be reset to a chosen level, with levels sharing latent
  dynamics (Sec. 1, p. 2)
- A2: Procgen easy: 200 training levels, 25M steps, test on the full distribution (App. A.1, p. 12)
- A3: PPO with GAE as the learner, with the hyperparameters of Table 3 (Sec. 4, p. 5, Table 3, p. 13)
- A4: PLR's scoring function, prioritisation, beta and rho were chosen by test return on the Procgen
  games that the results are reported on (App. A.1, p. 12)
- A5: Procgen hard: 500 levels, 200M steps, 128 environments, easy-setting hyperparameters
  (App. A.1, p. 12)
- A6: MiniGrid with full-grid observations and levels in a few discrete difficulties (App. A.2, pp. 12-14)

## Claims

- C1: Procgen easy (25M steps), final test return over 100 unseen levels, mean over 10 runs, Uniform
  / PLR / UCB-DrAC+PLR: BigFish 3.7/10.9/14.3, BossFight 7.7/8.9/8.8, CaveFlyer 5.4/6.3/6.8, Chaser
  5.2/6.9/8.0, Climber 5.9/6.3/6.8, CoinRun 8.6/8.8/9.0, Dodgeball 1.7/1.8/10.3, FruitBot
  27.3/28.0/27.6, Heist 2.8/2.9/4.9, Jumper 5.7/5.8/5.9, Leaper 4.2/6.8/8.7, Maze 5.5/5.5/7.2, Miner
  8.7/9.6/10.0, Ninja 6.0/7.2/7.0, Plunder 5.1/8.7/7.7, StarPilot 26.8/27.9/29.6 [A1, A2, A3, A4]
  (Table 2, p. 7)
- C2: Procgen easy (25M steps), test return as a percentage of uniform sampling's, averaged over 16
  games (mean ± std over 10 runs): TSCL 103.0 ± 3.6, mixreg 113.8 ± 2.8, UCB-DrAC 129.8 ± 8.2, PLR
  128.3 ± 5.8, UCB-DrAC+PLR 176.4 ± 6.1 [A1, A2, A3, A4] (Table 2, p. 7)
- C3: PLR with rank prioritisation (beta 0.1, rho 0.1) significantly improves final test return or
  sample efficiency along the test curve over uniform sampling on 10 of 16 Procgen easy games
  (Welch t-test, p < 0.05, 10 runs); UCB-DrAC+PLR does on 14 [A1, A2, A3, A4]
  (Sec. 5.1, Fig. 2, p. 6, Fig. 16, p. 22)
- C4: PLR alone has the largest significant gains in mean normalised train and test return and the
  largest reduction of the train-test gap among single methods on Procgen easy, while matching
  UCB-DrAC in test improvement over PPO [A1, A2, A3, A4] (Sec. 5, p. 5, Sec. 5.1, p. 5, Fig. 2, p. 6)
- C5: PLR significantly reduces the generalisation gap on 7 of 16 Procgen easy games, UCB-DrAC+PLR on
  10, TSCL on only 2 (10 runs) [A1, A2, A3, A4] (Fig. 15, p. 21)
- C6: With proportional instead of rank prioritisation PLR gains significantly on 11 games instead of
  10 (adding CoinRun), with comparable mean normalised return; rank gives higher mean unnormalised
  test return and a significantly smaller gap [A1, A2, A3, A4] (Sec. 5.1, p. 5, Fig. 3, p. 6,
  App. B.1, p. 14)
- C7: Scoring by TD-error or classifier-uncertainty alternatives to the L1 value loss helps some
  Procgen games (BigFish) and not or negatively others (Ninja), consistently across the grid search
  (Fig. 3's examples use rank prioritisation, beta 0.1, rho 0.3)
  [A1, A2, A3] (Sec. 5.1, p. 6, Fig. 3, p. 6)
- C8: Gains on Procgen easy appear only when the replay distribution mixes both: rho = 1 (staleness
  only) or rho = 0 (scores only) is considerably worse than uniform level sampling
  [A1, A2, A3] (App. B.1, p. 14, Fig. 16-17, p. 22, p. 23)
- C9: The best TSCL Window variant uses no staleness, is inconsistent across games and significantly
  worse on StarPilot [A1, A2, A3] (Sec. 5.1, p. 6, Fig. 2, p. 6)
- C10: PLR matches or improves training sample efficiency where it improves test performance, but
  reduces it on two games where it does not improve generalisation [A1, A2, A3]
  (App. B.1, p. 14, Fig. 18, p. 24)
- C11: Procgen hard (200M steps), test return as a percentage of uniform's (5 runs): TSCL 103.9 ±
  3.5, mixreg 110.6 ± 3.9, UCB-DrAC 126.6 ± 3.0, PLR 135.0 ± 6.1, UCB-DrAC+PLR 182.9 ± 8.2; the PLR
  methods significantly beat the others in mean normalised train and test return and are the only
  ones to significantly reduce the gap [A1, A3, A4, A5] (Table 4, Fig. 10, p. 16)
- C12: Procgen hard (200M steps), Uniform / PLR / UCB-DrAC+PLR test returns (5 runs): BigFish
  9.7/15.3/15.5, BossFight 9.6/9.7/9.5, CaveFlyer 3.5/6.4/8.0, Chaser 5.9/6.8/7.6, Climber
  5.3/7.4/7.6, CoinRun 4.5/6.8/7.1, Dodgeball 3.9/7.4/12.4, FruitBot 11.9/16.7/12.9, Heist
  1.5/1.3/2.6, Jumper 3.2/3.5/3.3, Leaper 7.1/7.4/8.2, Maze 3.6/4.0/6.2, Miner 12.8/11.3/15.3, Ninja
  5.2/6.1/6.9, Plunder 3.2/8.6/17.5, StarPilot 5.5/5.4/12.3 [A1, A3, A4, A5] (Table 4, p. 16)
- C13: MiniGrid final test return, uniform / PLR (rho 0.3): MultiRoom-N4-Random 0.80 ± 0.04 / 0.81 ±
  0.01, ObstructedMazeGamut-Easy 0.53 ± 0.04 / 0.85 ± 0.04, -Medium 0.65 ± 0.01 / 0.73 ± 0.07;
  normalised 100.0 ± 2.5 / 124.3 ± 4.7 (3 runs per Table 2's caption, 4 for MultiRoom per Fig. 4's);
  the paper says PLR significantly improves sample efficiency and generalisation, but on MultiRoom
  the gain is in sample efficiency, with near-equal final return [A1, A3, A6] (Sec. 5.2, Table 2,
  p. 7, Fig. 4, p. 8)
- C14: On MiniGrid, PLR's sampling shifts over training from easier to harder levels without access to
  the difficulty labels; on ObstructedMazeGamut-Medium it struggles to find a curriculum for about
  the first 4,000 updates [A1, A3, A6] (Sec. 5.2, p. 6, Fig. 4, p. 8, Fig. 8, p. 15)
- C15: With 6,000 training levels PLR reaches higher mean test return on ObstructedMazeGamut-Medium
  than uniform sampling over the full set of about 4 billion levels (3 runs)
  [A1, A3, A6] (Sec. 5.2, p. 7, Fig. 4, p. 8)
- C16: With an unbounded level set, PLR keeping a buffer of the M highest-scoring levels beats uniform
  sampling of the full distribution on MultiRoom-N4-Random (M hardly matters) and
  ObstructedMazeGamut-Easy (all M but 500; smaller M is worse) (3 runs) [A1, A3, A6]
  (App. B.3, Fig. 9, p. 15)
- C17: PLR works with any RL algorithm's experience collection and assumes nothing about how the
  policy is updated, so it combines with methods such as data augmentation [A1] (Sec. 1, p. 2)

## Implementation notes

- Level score and timestamp start at 0 on first sampling and are updated at each episode end
  (source: Alg. 2, p. 3).
- Baselines on Procgen easy: UCB-DrAC with the best reported hyperparameters of Raileanu et al.;
  mixreg alpha 0.01 after its own search; TSCL Window epsilon-greedy, K 10, learning rate 1.0,
  epsilon 0.5 (source: App. A.1, Table 3, pp. 12-13).
- The unbounded-level runs use P_D Bernoulli with p 0.5 (MultiRoom) and 0.95 (Easy)
  (source: Fig. 9, p. 15).
- Time limits per episode and frame skip are not given for either suite (source: assumption that
  the environments' defaults were used).
- Code: https://github.com/facebookresearch/level-replay, not read (source: footnote 1, p. 2).

## Limitations / open questions

- Needs environment resets to a chosen level; not available in, for example, continual learning
  without episode boundaries, and not every domain fits seed-based simulation (Sec. 7, p. 9).
- The authors expect better scoring functions than the L1 value loss exist, and leave the combination
  with exploration methods to future work (Sec. 7, p. 9).
- Reader's note: hyperparameters were selected on test return of the same games (App. A.1, p. 12), so
  the held-out levels are not held out from the choice of PLR's settings.
- Reader's note: in Fig. 16 the rho = 1 curves look close to uniform on most games, which reads
  weaker than "considerably worse" (App. B.1, p. 14, Fig. 16, p. 22).
- Internal inconsistency: Sec. 5.1 calls 176.4 a 28% improvement over UCB-DrAC, while Table 2's
  176.4 and 129.8 differ by a factor of about 1.36 (p. 5, p. 7; the ratio is the reader's arithmetic).
- Internal inconsistency: the MiniGrid run counts are 3 in Table 2's caption and 4 for MultiRoom in
  Fig. 4's (p. 7, p. 8); App. A.2 describes an "ObstructedMazeGamut-Hard" with the six difficulties
  while the tables call it Medium (p. 14, p. 7).
- Table 2 bolds only PLR on MultiRoom, where the means are 0.80 and 0.81 (p. 7).
- Open question: the Value Correction Hypothesis (value-loss priority gives a curriculum on sparse
  reward) is supported only on the two MiniGrid families with known difficulty (Sec. 3.1, p. 4,
  Sec. 5.2, p. 6).

## Related

- uses [[cobbe2020procedural]]: the benchmark, its network, its easy and hard protocols and its
  normalisation constants.
- extends [[raileanu2021automatic]]: combines UCB-DrAC with PLR; reruns UCB-DrAC at 129.8 ± 8.2 where
  that paper reports 139.7 mean, and that paper's Table 1 lists PLR's 128.3.
- related [[zhang2026balanced]]: uses PLR with absolute GAE as a baseline in massively parallel robot
  control, where its own method beats it.
- related [[jiang2023importance]]: also targets Procgen generalisation, by exploration rather than by
  choosing levels.
- related [[kirk2023survey]]: a survey of zero-shot generalisation that names PLR.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

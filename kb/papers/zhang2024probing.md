---
id: zhang2024probing
title: "Light-weight probing of unsupervised representations for Reinforcement Learning"
authors: [Wancong Zhang, Anthony GX-Chen, Vlad Sobal, Yann LeCun, Nicolas Carion]
year: 2024
venue: RLC 2024
url: https://arxiv.org/abs/2208.12345
arxiv: 2208.12345
doi:
pdf_sha256: 18c3d58dd99345a177b2c98c34c57e0234ac5c648ceb4c65f9b886b81029c2d5
tags: [linear-probing, representation-evaluation, self-supervised, atari, atari-100k, pretraining, reward-prediction, frozen-encoder]
area: representation-learning
area2: rl-algorithms
status: read
read: 2027-01-01
---

# Light-weight probing of unsupervised representations for Reinforcement Learning

## TL;DR

Linear probes on frozen encoders (does a state give reward; the expert's action) rank self-predictive
pretraining recipes. Reward-probe F1 rank-correlates with frozen-encoder Atari 100k IQM (r = 0.93, 9
setups); action probing is weaker (r = 0.66 over 10, one of them collapsed).

## Problem

Judging a pretrained representation for RL by training agents on it is expensive and high-variance,
which blocks exploring pretraining design choices; earlier state-variable probes are domain-specific and
had not been shown to track RL performance consistently (Sec. 1, pp. 1-2, Sec. 2.2, p. 3).

## Method

### Setup

- Pretrain an encoder on reward-free trajectories with actions, then freeze it and fit linear probes;
  RL trains only on top of the frozen encoder (Sec. 3, pp. 4-5, Sec. 5.1, p. 8).
- DQN replay data with sticky actions, 9 Atari games: pretraining uses 1.5M frames from steps 3.5M to
  5M; reward probing 100k frames from 1M to 1.1M (near-random play); action probing the last 100k
  (trained agent); probe splits 4:1 (Sec. 5.1, p. 8, App. G.1, p. 25).
- Observations: 84×84 grayscale, 4 stacked frames, rewards clipped to [-1, 1] (Table 6, p. 19).

### Architecture and sizes

- Encoders from SGI: ResNet-M (groups of 32, 64, 64 channels, 3 blocks each, output 64×7×7) and
  ResNet-L (48, 96, 96; 5 blocks; 96×7×7; about 5× the parameters) (App. A.1, p. 17).
- Transition models, used in pretraining only: two 64-channel 3×3 convs; a deterministic GRU (hidden
  600); an RSSM-like latent GRU with 32 categoricals of 32 (App. A.2, p. 17).

### Objective

- Self-prediction of future representations: BYOL, or a Barlow Twins loss with a balance
  μ·L(ŷ, ỹ.detach()) + (1 − μ)·L(ŷ.detach(), ỹ); prediction depth 10 (Sec. 4.2, pp. 6-7, Alg. 1,
  p. 7, Table 6, p. 19).
- Optional inverse-dynamics and goal-conditioned RL losses (Sec. 4.3, p. 7, App. A.7, p. 20).
- Reward probe: logistic regression for whether reward occurs, scored by binary F1. Action probe:
  linear softmax with focal loss, scored by class-weighted F1. Both averaged over games
  (Sec. 3.2, pp. 4-5, Sec. 5.1, p. 8).

### Training and compute

- Pretraining 20 epochs on one AMD MI50, 2 to 8 days (Sec. 5.1, p. 8).
- Reward probe: up to 300 solver steps (MISO with QNING), no augmentation, 10 minutes. Action probe:
  12 epochs of SGD, learning rate 0.2, batch 256 (Sec. 5.1, p. 8).
- RL: Rainbow for 100k steps, frozen encoder, Q head only, no SSL losses, ε-greedy instead of noisy
  layers; 8 to 12 hours a run, 10 seeds, 100 evaluation episodes (Sec. 5.1, p. 8). The learning rate
  is tuned per setup on Frostbite, Assault, Gopher and Demon Attack (Table 9, p. 20).

### Design choices

- Probe reward and expert action as domain-agnostic tasks (C1, C3, C6).
- Latent-variable GRU forward model with Barlow objective (C8); higher learning rate on the prediction
  branch (C9); keep inverse dynamics, goal loss optional (C10); larger encoder (C11).

## Assumptions

- A1: Data with known, not too sparse rewards, or with expert actions, is available for the probes
  (App. H, p. 26).
- A2: Reward prediction is neither trivial nor equally easy for all models; otherwise F1 cannot rank
  them (App. H, p. 26).
- A3: Downstream RL keeps the pretrained encoder frozen and trains only the head, without SSL losses
  (Sec. 5.1, p. 8).
- A4: The setting is Atari 100k on 9 games chosen at random among those with at least 1% of states
  rewarded (Sec. 5.1, p. 8, App. G, p. 24).
- A5: The compared representations are self-predictive pretraining setups on SGI's ResNet encoders,
  trained on DQN replay trajectories with actions (Sec. 4, p. 5, Sec. 5.1, p. 8).

## Claims

- C1: Reward-probe F1 rank-correlates with RL IQM human-normalised score across 9 pretraining setups
  (the points of Fig. 1 and rows of Table 12; Sec. 5.4 says 7): Spearman r = 0.933, p = 0.0002 by
  permutation test (50,000 samples) [A1, A2, A3, A4, A5] (Fig. 1, p. 3, Sec. 5.4, p. 10, App. D, p.
  22).
- C2: With one extra, poorly probing model added (10 points) r = 0.952, and the same r = 0.952 when
  the reward probe uses trained-agent data instead of near-random data [A1, A2, A3, A4, A5] (Fig. 5,
  Fig. 6, p. 22, App. D.1, p. 23).
- C3: Expert-action F1 correlates more weakly but positively: r = 0.66, p = 0.019 (10 points, including
  the collapsed model) [A1, A3, A4, A5] (Sec. 5.4, p. 10, Fig. 5, p. 22).
- C4: Probing ranks models with much lower variance and cost than RL: probe F1 varies by at most 1e-2
  between runs, RL intervals need many seeds to separate, and one probe run is about 600× cheaper than
  10 RL seeds (the probe is "10 CPU minutes" in footnote 2, 10 minutes on a GPU in Sec. 5.1) [A1, A2,
  A3, A4, A5] (Sec. 5.1, footnote 2, p. 8, Fig. 1, p. 3, App. D.2, p. 23).
- C5: Correlation holds across the set of games, not in each one: only Boxing, Seaquest and Assault
  reach p < 0.01 alone, and the per-game coefficient shows no pattern with reward sparsity; Frostbite
  and Asterix have coefficients at or below zero [A1, A2, A3, A4, A5] (App. G.2, Fig. 9, pp. 25-26).
- C6: On the 4 games shared with AtariARI, reward probing tracks RL IQM better than AtariARI's mean
  state-variable F1: r = 0.782 (p = 0.003) against 0.527 (p = 0.058) [A1, A2, A3, A4, A5] (Table 13,
  App. E, p. 24).
- C7: Probing cannot fully replace RL evaluation, as the rankings do not match perfectly, and a rank
  correlation does not predict by how much one model beats another [A3, A4, A5] (Sec. 5.4, pp. 10-11,
  Sec. 6, p. 11, App. D, p. 21).
- C8: The GRU-latent model with Barlow gives the best overall probe scores (reward 67.5, action 26.2)
  of the Table 1 combinations (the deterministic GRU with BYOL has a higher action score, 26.8);
  moving from BYOL to Barlow raises the latent model's reward F1 (63.4 to 67.5) and lowers the
  deterministic conv model's (64.9 to 52.7; the latent step also drops the goal loss, see Limitations)
  [A4, A5] (Table 1, Sec. 5.2, p. 9).
- C9: Barlow with a 7:3 prediction-to-target learning-rate ratio probes better in reward F1 (67.5)
  than equal rates or no target gradient (both 65.0); a frozen random target gets the highest (67.7)
  [A4, A5] (Table 2, Sec. 5.2, pp. 9-10).
- C10: Without the inverse-dynamics loss BYOL partly collapses (reward F1 57.3 to 25.9, action 22.6 to
  5.9) while Barlow drops less (67.5 to 56.2); adding the goal loss helps BYOL (57.3 to 63.4) and
  slightly hurts Barlow (67.5 to 66.5) [A4, A5] (Table 4, Sec. 5.3, p. 10).
- C11: ResNet-L probes better than ResNet-M (reward F1 69.0 against 67.5, and 70.3 against 67.7 with
  random targets; action 27.7 against 26.2, and 26.7 against 25.8) [A4, A5] (Table 5, Sec. 5.3, p.
  10).
- C12: For predictions 5 and 10 steps ahead, the latent GRU with Barlow 7:3 probes best of Table 10
  (39.5 and 30.2; Table 11's equal-rate Barlow has 40.2 at 5 steps), and the deterministic GRU is
  below the conv model; a random target gives lower prediction probes than other Barlow variants [A4,
  A5] (Table 10, Table 11, App. B, pp. 20-21).
- C13: Decoding pixels from frozen states, both the deterministic and the latent GRU lose enemy
  positions in Demon Attack, while in Gopher only the latent one predicts a plausible position of a
  randomly moving enemy (qualitative) [A4, A5] (Fig. 3, p. 7).

## Implementation notes

- The 600× counts about 10 GPU hours × 10 seeds against one 10-minute probe; pretraining is not
  included (source: footnote 2, p. 8).
- Inverse-dynamics head: 2-layer MLP, 256 bottleneck; SSL projections 1024-d (source: App. A.3, p. 17).
- BYOL weight 1, target EMA 0.99; Barlow weight 0.002, λ = 0.0051; latent KL weight 0.1, balance 0.95
  (source: Table 7, Table 8, p. 19).
- Augmentations in pretraining and RL: 4-pixel random crop and intensity jitter (source: App. A.6, p. 20).
- The action probe's focal loss γ and α are not stated (source: Sec. 5.1, p. 8).

## Limitations / open questions

- Needs reward labels or expert actions; useless when reward prediction is too easy; tested only on
  Atari (App. H, p. 26). How the quality of the "expert" affects action probing is not studied
  (footnote 3, p. 10).
- Internal inconsistencies (reader's observations): Sec. 5.4 says 7 setups, while Table 3 and Table 12
  (pp. 9, 21) list 9. Table 3 gives 67.4, 26.9 and 24.8 where Table 1 gives 67.5, 26.8 and 24.9.
  Footnote 2 says a probe takes 10 CPU minutes, Sec. 5.1 says 10 minutes on an MI50 GPU.
- In C8 the latent model's BYOL-to-Barlow step (63.4 to 67.5) also drops the goal loss; with it on
  both sides the step is 63.4 to 66.5. The conv step (64.9 to 52.7) has it on both sides (reader's
  observation, Table 3, p. 9, Table 4, p. 10).
- A near-tie in probe score cannot rank: random-target and 7:3 Barlow on ResNet-M differ by 0.3 reward
  F1, less than the run-to-run variation of up to 1e-2 (1 point if F1 is read as a fraction, an
  assumption), yet their IQM is about 0.83 against 0.49 (read off Table 3, p. 9) (reader's
  observation, Sec. 5.1, p. 8).
- The action correlation leans on the collapsed model: over the 9 setups of Table 3 without it,
  Spearman r is about 0.53 (reader's recomputation from Table 3's F1 and the IQM order read off its
  plot, p. 9).
- Open question: does the correlation survive when the head is trained with the encoder fine-tuned, or
  in games with other reward structure? Only frozen encoders were tested.

## Related

- uses [[schwarzer2021pretraining]]: SGI's pretraining recipe, encoders and Atari 100k protocol.
- related [[anand2019unsupervised]]: AtariARI's state-variable probes, compared against.
- uses [[lin2017focal]]: focal loss for the action probe.
- uses [[agarwal2021deep]]: IQM and stratified bootstrap intervals.
- uses [[agarwal2020optimistic]]: the DQN replay dataset.
- related [[seo2022masked]]: also reads state from frozen representations with a regression, there to
  compare reward prediction on and off.
- related [[stooke2021decoupling]]: in its C12 the pretraining loss's own accuracy did not track RL
  performance strongly; here a probe for reward does.
- related [[colombo2026decodable]]: probes controller actions from frozen encoders, without an RL test.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: raileanu2021automatic
title: Automatic Data Augmentation for Generalization in Reinforcement Learning
authors: [Roberta Raileanu, Max Goldstein, Denis Yarats, Ilya Kostrikov, Rob Fergus]
year: 2021
venue: NeurIPS 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2006.12862
arxiv: 2006.12862
doi:
pdf_sha256: 0d2d2e8d9a0992736c3039deb6776c23f477754e5cab3923f991d3da9c2f5fb6
tags: [data-augmentation, generalization, procgen, ppo, visual-rl, bandit, dmcontrol]
area: generalization
area2: rl-algorithms
status: read
read: 2026-12-07
---

# Automatic Data Augmentation for Generalization in Reinforcement Learning

## TL;DR

DrAC adds policy and value invariance losses to PPO instead of augmenting its training data, and
UCB-DrAC picks the augmentation with a bandit during training. On Procgen's held-out levels UCB-DrAC
has a PPO-normalized mean test return of 139.7% (median 118.5%) over 16 games.

## Problem

Different tasks benefit from different augmentations, and choosing one needs expert knowledge or
trying many (Sec. 1, p. 1). Augmenting PPO's observations naively also breaks the importance-sampling
estimate of its policy objective (Sec. 3.1, p. 3).

## Method

### Setup

- A distribution of POMDPs per game; train on a fixed set of levels, test on the full distribution
  (Sec. 2, p. 2).
- Procgen, 16 games, easy mode: 64×64×3 observations, 15 discrete actions, 200 training levels
  (seeds 1-200), tested on levels with random seeds (Sec. 2, p. 2, Sec. 4, p. 4).
- DeepMind Control from pixels: Cartpole Balance, Finger Spin, Walker Walk, Cheetah Run, with default,
  simple (synthetic) and natural (Kinetics video) backgrounds; in the last two a background video is
  drawn from a list each episode (Sec. 4.2, p. 6).
- Eight transformations: crop, grayscale, cutout, cutout-color, flip, rotate, random convolution,
  color-jitter, from RAD's implementation, except crop: pad 12 px per side, random 64×64 crop
  (Sec. 4, p. 4).

### Architecture and sizes

- PPO (Kostrikov's PyTorch code) with IMPALA's ResNet, shared by policy and value; no LSTM, no frame
  stack on Procgen (App. E, p. 14, Table 3, p. 15).
- UCB-DrAC: bandit over the eight augmentations, value of each is the mean return of its last K = 10
  uses, exploration c = 0.1 (Eq. 6, p. 4, App. D, p. 13, App. E, p. 15).
- RL2-DrAC: an LSTM (hidden 32) picks the augmentation, trained with REINFORCE; Meta-DrAC: MAML learns
  the weights of one 3→3 channel conv layer (kernel 3) used as the augmentation, buffer split 90/10
  (App. D, p. 14, App. E, p. 15).

### Objective

- J_DrAC = J_PPO − α_r (G_π + G_V), with G_π = KL[π(a|s) ‖ π(a|f(s, ν))] and
  G_V = (V(s) − V(f(s, ν)))², maximised; α_r = 0.1 (Eq. 3-5, p. 3, App. E, p. 15).
- Augmented observations enter only these two terms; gradients flow only through the augmented branch
  (Sec. 3.2, p. 3, App. E, p. 14, p. 15).

### Training and compute

- Procgen: 25M steps per game, 64 environments, 256-step rollouts, 3 epochs, 8 minibatches, γ 0.999,
  λ 0.95, entropy 0.01, clip 0.2, Adam, lr 5e-4, reward normalisation; 10 seeds (Table 3, p. 15,
  Table 1, p. 5).
- DMC: 1M environment steps, 5 seeds, 3 stacked frames, 2048-step rollouts, 1 process, γ 0.99, linear
  lr decay; epochs, minibatches, entropy and lr tuned per task; crop was the best augmentation
  (App. K, p. 23, Fig. 2, p. 6).
- Hardware, wall-clock time and the overhead of the extra losses: not stated.

### Design choices

- Regularise instead of augmenting the PPO data: keeps the importance weights correct (C1, C2).
- Regularise both actor and critic, not one (C6).
- Pick the augmentation with UCB rather than at random, with meta-learning, or fixed crop (C7, C8).
- Value estimates from only the last K returns, because learning makes the bandit nonstationary
  (Sec. 3.3, p. 4).

## Assumptions

- A1: The augmentation is optimality-invariant: it preserves both policy and value,
  π(a|s) = π(a|f(s, ν)) and V(s) = V(f(s, ν)) (Sec. 3.2, p. 3).
- A2: An actor-critic method with an importance-sampled policy gradient (PPO here) (Sec. 3.1, p. 3,
  App. B, p. 13).
- A3: Procgen easy mode: visual observations, 15 discrete actions, 200 training levels, 25M steps, test
  levels from the same game's distribution (Sec. 4, p. 4, App. E, p. 15).
- A4: PPO with the IMPALA ResNet and Procgen's easy-mode hyperparameters (App. E, p. 14).
- A5: The candidate set contains augmentations that suit the task; the automatic methods choose among
  them (reader's inference, Sec. 3.3, p. 4).
- A6: DMC with PPO from 3 stacked frames, 1M steps, per-task tuned hyperparameters (App. K, p. 23).
- A7: On Procgen, each game's "best" augmentation is picked by performance on the test levels
  (Table 4-5, App. H, p. 17).

## Claims

- C1: Augmenting observations inside PPO's policy objective is not a sound estimate, since nothing
  keeps π(a|f(s)) close to π(a|s) and the ratio can become arbitrarily large; the argument covers
  TRPO, PPO, IMPALA and ACER [A2] (Sec. 3.1, p. 3, App. B, p. 13).
- C2: On the test levels of Chaser, Miner and StarPilot, naive augmentation (RAD) with grayscale or
  random convolution does much worse than PPO, while DrAC with the same augmentations is comparable
  or better (curves to 25M steps) [A1, A3, A4] (Fig. 3, p. 6, Sec. 4.3, p. 7).
- C3: UCB-DrAC over the 16 games (PPO-normalized, PPO = 100, 10 seeds) gets mean / median test return
  139.7 / 118.5 (std 8.4) and train 118.9 / 102.3: about 40% better than PPO on test and 19% on train
  by the mean, which the paper calls a new state of the art [A1, A3, A4, A5] (Table 1, p. 5,
  Sec. 6, p. 8).
- C4: Test mean / median of the compared generalisation methods: PPO 100 / 100, Rand-FM 78.0 / 91.6,
  IBAC-SNI 102.9 / 86.2, Mixreg 114.6 / 105.9, PLR 128.3 / 107.1; UCB-DrAC (139.7 / 118.5) is above
  all of them [A1, A3, A4, A5] (Table 1, p. 5, Sec. 4.1, p. 5).
- C5: With each game's best augmentation, DrAC beats RAD: test mean / median 138.1 / 118.5 vs
  131.3 / 114.2, train 119.6 / 114.0 vs 109.1 / 103.7 (std about 10) [A1, A3, A4, A5, A7]
  (Table 1, p. 5, Sec. 4.1, p. 5).
- C6: Regularising both actor and critic beats either alone: test mean / median DrAC 138.1 / 118.5,
  actor only (DrA) 126.6 / 110.8, critic only (DrC) 115.4 / 110.6, each with the best augmentation
  [A1, A3, A4, A7] (Table 1, p. 5, Sec. 4.1, p. 6, Fig. 9, p. 21).
- C7: UCB-DrAC does about as well as DrAC with the best augmentation per game (test 139.7 / 118.5 vs
  138.1 / 118.5), and beats uniform random choice (Rand-DrAC 103.4 / 102.4), crop everywhere
  (Crop-DrAC 132.7 / 114.0) and UCB without regularisation (UCB-RAD 125.9 / 103.0)
  [A1, A3, A4, A5, A7] (Table 1, p. 5, Sec. 4.1, p. 6).
- C8: Meta-learned selection (RL2-DrAC test 105.3 / 99.1) and meta-learned augmentation weights
  (Meta-DrAC 101.2 / 101.7) are well below UCB-DrAC [A1, A3, A4, A5] (Table 1, p. 5,
  Sec. 4.1, p. 6).
- C9: No single augmentation is best across Procgen: by the per-game table the best on test is crop
  for 9 games, color-jitter for 3, random convolution for 2, flip and rotate for 1 each; grayscale,
  cutout and cutout-color for none [A1, A3, A4, A7] (Table 4-5, App. H, p. 17, Sec. 4.4, p. 7).
- C10: On Ninja and Dodgeball, the two games shown, UCB converges to the game's best augmentation:
  color-jitter on Ninja only after about 15M steps, crop on Dodgeball much earlier; c = 0 can lock onto a worse one and a large c converges too slowly
  [A3, A4, A5, A7] (Fig. 4, p. 7, Fig. 5, p. 16, App. F, p. 16).
- C11: Between a training observation and the same layout with another background theme, UCB-DrAC's
  policies differ less (Jensen-Shannon divergence mean 0.16, vs RAD 0.19, PPO 0.25) and its features
  are more cycle-consistent (2-way 27.7% vs 24.4% and 20.5%; 3-way 17.3% vs 15.9% and 12.7%), averaged
  over all games [A3, A4] (Table 2, p. 7, Sec. 4.5, p. 8).
- C12: On the four DMC tasks with natural video backgrounds, UCB-DrAC's return after 1M steps is above
  PPO and RAD with its best augmentation (curves, 5 seeds); the paper states the same for default and
  simple backgrounds, which the default-background curves do not show on every task (see Limitations)
  [A1, A6] (Fig. 2, p. 6, Sec. 4.2, p. 6, Fig. 12-13, App. K, p. 23).

## Implementation notes

- Algorithms for UCB-DrAC, RL2-DrAC and Meta-DrAC (source: Alg. 2-4, App. D, p. 13, p. 14).
- Evaluation: each game's score is the mean over 100 episodes and 10 seeds at the end of training,
  divided by PPO's score on that game, then aggregated over 16 games (source: Sec. 4, p. 5).
- Searches: α_r over {1e-4, 0.01, 0.05, 0.1, 0.5, 1.0}, c over {0, 0.1, 0.5, 1, 5}, K over {10, 50, 100}
  (source: App. E, p. 15).
- Cycle-consistency uses the penultimate layer's features and counts a return within one step (source:
  App. C, p. 13).
- Code: https://github.com/rraileanu/auto-drac (source: Abstract, p. 1).
- RL2-DrAC and Meta-DrAC cost more to tune: the paper says UCB is more stable, easier to implement and
  needs less tuning (source: Sec. 4.1, p. 6).

## Limitations / open questions

- The "best augmentation" per game, used by DrAC (best), RAD (best), DrA and DrC, is chosen by test
  performance (Table 4-5, p. 17), so those rows are an optimistic bound; the paper calls DrAC (best)
  an upper bound for the automatic methods (Sec. 4, p. 5).
- No compute or wall-clock figures for the regularisers or the selection methods.
- Internal inconsistency: Table 1's caption says UCB-DrAC is best on train and test, but DrAC (best)
  is higher on train (119.6 / 114.0 vs 118.9 / 102.3) (Table 1, p. 5).
- Internal inconsistency: the text says crop is best for half, or eight, of the games, while Tables 4-5
  list nine (p. 5, p. 6, p. 17).
- Internal inconsistency: Table 7 gives PPO 11.7±0.3 on Dodgeball test levels, far above its train
  score 4.2±0.5 (Table 6) and its test curve of about 1.6 (Fig. 7) (p. 18, p. 19). Open question:
  likely a typo; whether Table 1's aggregates used it is unknown.
- IBAC-SNI's test scores exceed its train scores by wide margins on some games (Heist 9.8 vs 4.8,
  Leaper 6.8 vs 2.7) (Table 6-7, p. 18); the paper does not explain this.
- A 76% gain over PPO for PLR combined with UCB-DrAC is reported from Jiang et al. 2020, not measured
  here (Sec. 4.1, p. 5).
- DMC results are given as curves only, with overlapping shaded deviations (reader's reading of
  Fig. 2 and 12-13, p. 6, p. 23).
- With default backgrounds, RAD (best) ends level with or above UCB-DrAC on Finger Spin, and PPO ends
  within the deviation band of it on Cheetah Run, although Fig. 12's caption says UCB-DrAC outperforms
  both (reader's reading of Fig. 12, p. 23).
- DMC: no held-out background split is described, so Fig. 2 and 13 show learning under distractors
  rather than transfer to unseen videos (Sec. 4.2, p. 6).
- Future work: a more expressive function class for meta-learned augmentations (Sec. 6, p. 8).

## Related

- uses [[schulman2017proximal]]: PPO is the base algorithm; the regularisers are added to its objective.
- uses [[espeholt2018impala]]: the encoder is IMPALA's ResNet.
- related [[hansen2021stabilizing]]: the same problem for off-policy Q-learning, where augmentation is
  kept out of the bootstrap target; both find that the best augmentation depends on the setting (C9,
  [[hansen2021stabilizing#C11]]).
- related [[jiang2023importance]]: a later Procgen study, improving generalisation through exploration
  instead of invariance.
- related [[mediratta2024generalization]]: Procgen generalisation for offline learners, with online PPO
  as the reference.
- related [[kirk2023survey]]: survey of zero-shot generalisation that covers augmentation.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

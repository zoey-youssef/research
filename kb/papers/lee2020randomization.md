---
id: lee2020randomization
title: "Network Randomization: A Simple Technique for Generalization in Deep Reinforcement Learning"
authors: [Kimin Lee, Kibok Lee, Jinwoo Shin, Honglak Lee]
year: 2020
venue: ICLR 2020 (arXiv v3 read)
url: https://arxiv.org/abs/1910.05396
arxiv: 1910.05396
doi:
pdf_sha256: 1825a63b9b57dd0699e742db22118eef8f46bf51af350bd1fe9f8197496708f7
tags: [generalization, domain-randomization, random-convolution, data-augmentation, ppo, visual-rl, coinrun, invariance]
area: generalization
area2:
status: read
read: 2026-12-08
---

# Network Randomization: A Simple Technique for Generalization in Deep Reinforcement Learning

## TL;DR

PPO trained on observations passed through a freshly re-drawn random conv layer, with a feature-
matching loss to the clean input, transfers far better to unseen visual styles (CoinRun, DeepMind Lab,
robot block lifting) than regularisers or standard augmentations.

## Problem

Agents trained from images often fail on environments that differ only in appearance (backgrounds,
floors, objects). Domain randomisation helps but needs a simulator whose rendering can be changed
(Sec. 1, pp. 1-2).

## Method

### Setup

- Zero-shot test, without fine-tuning, in environments with unseen visual styles (Sec. 2, p. 3,
  Sec. 4, p. 5).
- Small-scale CoinRun: one level with two moving obstacles; train on one background, test on 26 other
  backgrounds (Sec. 4.2, p. 5, App. E, pp. 14-15).
- Large-scale CoinRun: a fixed set of 500 levels using half the themes (17 of 34 backgrounds, 3 of 6
  grounds, 2 of 5 player themes, and half the obstacle themes); test on 1,000 different levels with the
  unseen themes (Sec. 4.2, p. 7, App. F, pp. 15-17).
- DeepMind Lab: collect goals for 90 s in a fixed small maze (10 points each); train on one wall and
  floor style, test on 36 unseen combinations (6 floors × 6 walls); averaged over 10 random layouts
  (Sec. 4.3, p. 8, App. G, p. 17).
- Surreal robotics Block Lifting (Sawyer arm): train on one table and block style, test on 5 unseen
  ones; 84×84 images plus proprioception, continuous Gaussian actions (Sec. 4.3, p. 8, App. I, p. 19).

### Architecture and sizes

- CoinRun and DMLab: IMPALA's CNN, 64×64 input (DMLab resized from 320×240). CoinRun has no LSTM and
  paints two boxes encoding x and y velocity; whether the DMLab policy is recurrent is not stated.
  DMLab uses 8 discrete actions (Sec. 4.1, p. 5, App. C, p. 13, App. G, p. 18).
- Surreal: CNN-LSTM policy, distributed PPO with two actors (Sec. 4.1, p. 5, App. I, p. 19).
- Random network: one conv layer, kernel 3, output the same shape as the input, placed before the
  policy network (Sec. 3.1, p. 4, Sec. 4.1, p. 5).
- Its weights are re-drawn every training iteration from a mixture: the identity kernel with
  probability α = 0.1, otherwise N(0, sqrt(2 / (n_in + n_out))) (Xavier normal) (Sec. 3.1, p. 4,
  Sec. 4.1, p. 5, Alg. 1, p. 21).
- Test time: average the policy over M = 10 random draws per observation (Sec. 3.2, p. 4,
  Sec. 4.1, p. 5).

### Objective

- Policy loss on the randomised input, plus β times the feature-matching loss
  ||h(f(s; φ)) − h(s)||², h the penultimate layer of the policy; β = 0.002 (Eq. 1-3, p. 3,
  Sec. 4.1, p. 5).

### Training and compute

- PPO: γ 0.999, GAE λ 0.95, entropy 0.01, 256-step rollouts, 3 epochs, 8 minibatches, Adam from lr
  5e-4, 32 environments (App. C, p. 13).
- Small-scale CoinRun 100M steps; large-scale about 250M, DMLab 100M and Block Lifting 30,000
  "timesteps" (read from the curve axes); three runs; the paper states testing in the unseen
  environments every 10M steps (Sec. 4.1-4.2, p. 5, Fig. 5, p. 7, Fig. 13, p. 19).
- Hardware, wall-clock time and the cost of the extra passes (feature matching, M test draws): not
  stated.

### Design choices

- Random layer at the input rather than deeper (C8).
- Feature matching on top of randomised inputs (C2).
- Keep a fraction α = 0.1 of clean inputs, since randomised-only training can complicate training (C9).
- M = 10 Monte Carlo draws at test (C7).
- Baselines: dropout 0.1, L2 1e-4, batch norm; cutout, grayout, colour inversion and colour jitter,
  with augmentation parameters fixed within an episode; oracle = PPO trained on the unseen themes
  (Sec. 4.1, p. 5, App. C, p. 13, footnote 9, p. 7).

## Assumptions

- A1: Test environments differ from training only in visual appearance (and, in large-scale CoinRun,
  the level seeds); the semantics and task are the same (Sec. 1, pp. 1-2, Sec. 4, p. 5).
- A2: The task-relevant information survives a random 3×3 convolution: objects aren't told apart by
  colour or texture alone (App. K, p. 21).
- A3: PPO from images with the paper's settings (Sec. 4.1, p. 5, App. C, p. 13).
- A4: CoinRun with velocity painted into the observation and a memoryless CNN policy (App. C, p. 13).
- A5: DeepMind Lab goal collection in small mazes with a fixed layout, where active exploration plus
  recognising the goal scores highly (Sec. 4.3, p. 8).
- A6: Surreal Block Lifting with proprioceptive inputs alongside images (App. I, p. 19).
- A7: The shift is in dynamics parameters over low-dimensional state inputs, and the random layer is a
  random diagonal scaling (App. J, pp. 19-20).

## Claims

- C1: Small-scale CoinRun after 100M steps: every method scores 93-100% on the seen background, but on
  unseen backgrounds PPO gets 34.6 ± 4.5%, dropout 25.3, L2 34.1, batch norm 31.5, cutout 41.9,
  inversion 37.5, grayout 26.9, colour jitter 43.1, the random layer 76.7 ± 1.3 and random layer plus
  feature matching 78.1 ± 3.5 (3 runs) [A1, A2, A3, A4] (Table 2, p. 6).
- C2: Adding the feature-matching loss raises unseen success further (76.7 to 78.1) and seen success
  from 95.0 to 100 [A1, A2, A3, A4] (Table 2, p. 6, Sec. 4.2, pp. 5-6).
- C3: Features align better across backgrounds: in small-scale CoinRun after 100M steps, 2-way / 3-way
  cycle-consistency between seen and unseen trajectories collected by human demonstrators is 18.9 / 4.4% for PPO, 32.2 / 15.6% for the best baseline (colour jitter) and
  67.8 / 43.3% for random layer plus feature matching [A1, A2, A3, A4] (Table 2, p. 6, Fig. 3, p. 6).
- C4: In small-scale CoinRun, Grad-CAM activation-map entropy, seen / unseen, is 2.28 / 2.44 for the method against 2.77 /
  3.54 for PPO: PPO's attention spreads out in unseen environments [A1, A2, A3, A4] (Sec. 4.2, p. 7).
- C5: Large-scale CoinRun (500 training levels, unseen themes): the method beats all regularisation
  and augmentation baselines by a large margin, raising success from 39.8% with cutout to 58.7%
  [A1, A2, A3, A4] (Sec. 4.2, p. 7, Fig. 5, p. 7).
- C6: On DeepMind Lab and Block Lifting, trained in a single environment, the method scores 358.2 ± 81.5
  and 356.8 ± 15.4 in unseen environments, a significant gain over all baselines; on DeepMind Lab the
  baselines learn the seen environment but fail to adapt (3 runs) [A1, A2, A3, A5, A6]
  (Sec. 4.3, p. 8, Table 3, p. 8, Fig. 5, p. 7, Fig. 6c, p. 12).
- C7: Monte Carlo averaging at test improves performance and lowers its variance, saturating around
  10 samples (small-scale CoinRun, 50 evaluations) [A1, A2, A3, A4] (Sec. 4.2, p. 6, Fig. 3d, p. 6).
- C8: In large-scale CoinRun without feature matching, unseen performance drops as the random layer is
  placed higher in the network; placing it in the residual branches helps but not more than at the
  input [A1, A2, A3, A4] (App. D, p. 13, Fig. 8, p. 14).
- C9: Among clean-input fractions α from 0 to 1 (1 = plain PPO), α = 0.1 gives the best unseen success
  in large-scale CoinRun [A1, A2, A3, A4] (App. L, p. 21, Fig. 16d, p. 21).
- C10: One-environment training with the method beats PPO trained with domain randomisation: DeepMind
  Lab 358.2 ± 81.5 against 218.3 ± 99.2 on 16 seen environments (55.4 ± 33.2 on one); Block Lifting
  356.8 ± 15.4 against 168.8 ± 155.8 on 25 (59.2 ± 31.9 on one) [A1, A2, A3, A5, A6] (Table 3, p. 8,
  Sec. 4.3, p. 8).
- C11: Under an FGSM attack (ε = 0.01) on training environments the method loses less than PPO:
  small CoinRun −12.0% vs −38.5%, large CoinRun −15.3% vs −19.5%, DeepMind Lab −50.0% vs −53.6%
  [A2, A3, A4, A5] (App. B, pp. 12-13, Table 4, p. 13).
- C12: In a colour-conditioned CoinRun (collect gold coins, avoid silver) the method still learns the
  seen environment, which the paper attributes to other cues such as location, and does much better
  than PPO on unseen backgrounds [A1, A3, A4] (App. K, Fig. 16b, Fig. 16c, p. 21).
- C13: Randomly rescaling state inputs improves performance under unseen dynamics parameters while
  staying comparable in the training environment: CartPole (PPO; unseen force, length and mass) and
  Hopper (TRPO; unseen mass), 3 runs [A7] (App. J, pp. 19-20, Fig. 15, p. 20).
- C14: On a biased dogs-vs-cats split (train bright dogs and dark cats, test the opposite), ResNet-18
  test accuracy is 40.3 ± 1.2% plain, 70.9 grayout, 41.2 cutout, 47.1 ± 15.1 inversion, 43.5 colour
  jitter and 84.4 ± 4.5% with the random layer (train 91-96%, 3 runs) [A2] (Table 1, p. 4).

## Implementation notes

- Code: https://github.com/pokaxpoka/netrand (source: Abstract, p. 1).
- A new random layer is drawn per training iteration, shared by all actors in that iteration's
  rollouts and update (source: Alg. 1, p. 21).
- Cutout: 0-5 boxes of random colour and size, drawn per timestep (but see Limitations); colour jitter: brightness, contrast and
  saturation in [0.5, 1.5]; inversion with probability 50% (source: App. C, p. 13).
- Domain randomisation: DeepMind Lab 4 floor × 4 wall themes; Block Lifting 5 table × 5 block colours
  (source: App. G, p. 17, App. I, p. 19).
- Dynamics variant: each state dimension is multiplied by a factor from U(0.8, 1.2), re-drawn every
  iteration (source: App. J, p. 19).
- Dogs-vs-cats: 10,047 / 1,000 / 5,738 train / validation / test images, ResNet-18 from scratch, SGD,
  100 epochs (source: App. H, pp. 18-19).
- Success rate in CoinRun is coins collected over levels played, with a 1,000-step limit (source:
  Sec. 4.2, p. 5).

## Limitations / open questions

- The method would fail where good and bad objects differ only in colour; the paper argues the
  clean-sample fraction can be tuned for such cases (App. K, p. 21). Its keys-and-doors case is an
  argument, not an experiment (App. K, p. 21).
- Large-scale CoinRun, DeepMind Lab and Block Lifting comparisons with the baselines are mostly curves;
  the oracle, trained on the unseen themes, stays above the method at the end (Fig. 5, p. 7).
- On the seen environment, the method learns more slowly than the baselines on Block Lifting and
  somewhat on DeepMind Lab (reader's reading of Fig. 13, p. 19, and Fig. 6c, p. 12).
- Internal inconsistency: the introduction gives 55.4 and 31.3 as the cutout agents' DeepMind Lab and
  Surreal scores, but Table 3's 55.4 is plain PPO trained on one environment (Sec. 1, p. 2,
  Table 3, p. 8).
- The 76.7 vs 78.1 gap behind C2 is within one standard deviation over 3 runs (reader's reading of
  Table 2, p. 6).
- Internal inconsistency: cutout's boxes are said to be chosen at every timestep, and the augmentations'
  parameters to be fixed within an episode (App. C, p. 13).
- A method using the bias labels and ImageNet pretraining reaches 90.3% on the dogs-vs-cats split,
  above the method's 84.4% (footnote 6, p. 4).
- The domain-randomisation comparison uses at most 16 or 25 training styles; it says nothing about
  many more (reader's observation on Table 3, p. 8).

## Related

- uses [[espeholt2018impala]]: IMPALA's CNN is the policy network.
- uses [[schulman2017proximal]]: PPO is the base algorithm.
- uses [[aytar2018youtube]]: cycle-consistency measures how well features align across environments.
- related [[cobbe2020procedural]]: the later Procgen benchmark; its CoinRun drops the painted velocity
  used here.
- related [[raileanu2021automatic]]: reports this method, with feature matching, below plain PPO on Procgen easy-mode
  test levels ([[raileanu2021automatic#C4]]), a different split from the unseen themes here.
- related [[hansen2021stabilizing]]: uses a random convolution as a strong test of augmentation in
  off-policy control.
- related [[hansen2023pretraining]]: augmentation against frozen pretrained encoders under random
  colours and video backgrounds.
- related [[kirk2023survey]]: survey of zero-shot generalisation that covers augmentation and
  domain randomisation.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

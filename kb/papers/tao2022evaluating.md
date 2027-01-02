---
id: tao2022evaluating
title: Evaluating Vision Transformer Methods for Deep Reinforcement Learning from Pixels
authors: [Tianxin Tao, Daniele Reda, Michiel van de Panne]
year: 2022
venue: arXiv preprint
url: https://arxiv.org/abs/2204.04905
arxiv: 2204.04905
doi:
pdf_sha256: ea3e3d63f0bab24a5fe90d4438df07aec76840f348e9cf8634e6b964dadbd395
tags: [vision-transformer, visual-rl, sac, off-policy, self-supervised, masked-autoencoder, data-augmentation, dmcontrol]
area: representation-learning
area2: rl-algorithms
status: read
read: 2027-01-01
---

# Evaluating Vision Transformer Methods for Deep Reinforcement Learning from Pixels

## TL;DR

Trains a small ViT encoder from pixels with SAC on six DMControl tasks, alone or with a Data2Vec, MAE or
contrastive auxiliary loss. The authors find the losses help, reconstruction ones most (mixed by task
in their table), but a CNN with random crop (RAD) is best on 4 of 6 tasks at 100K and 500K steps.

## Problem

Vision transformers had shown strong results in supervised vision, but it was open whether image-based
RL would gain from them compared with CNN encoders (Sec. I, p. 1). The authors also note that ViTs
usually need much more data to train (Sec. I, p. 1).

## Method

### Setup

- Input is a stack of 3 frames, rendered at 100×100 and randomly cropped to 84×84; six DMControl Suite
  tasks with continuous control (App. B, Table I, Table II, p. 4, pp. 5-6).
- RL is Soft Actor-Critic for every method; the encoder's output feeds the policy and critic and the
  auxiliary loss (Fig. 1, Sec. IV, p. 3, p. 4).

### Architecture and sizes

- ViT: patch size 12×12, depth 4, MLP dimension 128, 8 heads, latent dimension 128; SAC MLP hidden
  units 1024 (Table II, p. 6).
- The ViT was chosen to have parameter count of the same order as the CNN (Sec. III, p. 2). Counts are
  not stated.
- MAE decoder: a 2-layer ViT with 64 hidden units and 4 heads; Data2Vec decoder: 2-layer MLP with ReLU
  (App. B, p. 6).
- Contrastive queries and keys come from a projection head separate from the RL one (App. B, p. 6).

### Objective

- SAC critic and actor losses (Eq. 4, Eq. 5, p. 5).
- Plus one auxiliary loss, trained jointly: Data2Vec (Smooth L1 between a masked-input prediction and a
  momentum encoder's target, β = 2.0, K = 2), MAE (mean squared error on masked patches, pixels
  normalised per patch), or InfoNCE with a bilinear product over two crops (Sec. III, Eq. 1-3,
  pp. 2-4).
- The actor's gradient is blocked from the shared encoder and only the critic updates it (the SAC+AE
  setup) (App. B, p. 6).

### Training and compute

- Replay 100,000; 1,000 initial steps; batch 512 for SAC and 128 for the contrastive loss; Adam; encoder,
  actor and critic learning rate 1e-3, temperature 1e-4; critic update frequency 2; γ = 0.99; action
  repeat 2 (finger spin, walker walk), 8 (cartpole swing), 4 otherwise (Table II, App. B, p. 6).
- Curves run to 0.6M environment steps; scores reported at 100K and 500K, averaged over 5 seeds
  (Sec. IV, Fig. 3, pp. 4-5).
- Hardware and wall-clock time: not stated.

### Design choices

- Random crop augmentation in every experiment; other augmentations are not studied (Sec. IV, App. C,
  p. 4, p. 6).
- Masking ratios tried: 30, 40, 50, 60, 75%; 40% chosen for Data2Vec and 75% for MAE (App. B, p. 6).
- A small contrastive batch (128) stabilises training (App. B, p. 6).
- Joint training of the encoder with auxiliary tasks rather than pretraining; pretraining is left to
  future work (C7).

## Assumptions

- A1: Off-policy learning with Soft Actor-Critic and a replay buffer (Sec. IV, App. A, p. 4, p. 5)
- A2: Continuous-control DMControl Suite tasks from stacked images (Sec. IV, Table I, p. 4)
- A3: Random-crop augmentation on the RL inputs for every method (Sec. IV, p. 4)
- A4: The encoder is trained from scratch inside RL, with no pretraining on other data (reader's
  inference, Sec. V, p. 4)
- A5: A small ViT (4 layers, 128-wide, 12-pixel patches on 84×84 inputs) with a parameter count of the
  same order as the CNN's (Sec. III, Table II, p. 2, p. 6)
- A6: Auxiliary-loss hyperparameters taken from their original papers, except the masking ratio
  (Sec. IV, p. 4)

## Claims

- C1: At 100K steps the CNN baseline RAD has the highest mean reward on 4 of 6 tasks (cartpole swing,
  reacher easy, cheetah run, walker walk); ViT with MAE has it on finger spin (899 vs 823) and cup catch
  (946 vs 662) [A1, A2, A3, A4, A5, A6] (Table I, p. 4).
- C2: At 500K steps RAD has the highest mean on 4 of 6 tasks (cartpole, reacher, cheetah, walker); a ViT
  variant has it on finger spin (Data2Vec, 976 vs 844) and cup catch (MAE, 974 vs 925) [A1, A2, A3, A4,
  A5, A6] (Table I, p. 4).
- C3: Plain ViT (no auxiliary loss) is far below RAD on finger spin (293 vs 823), reacher easy (126 vs
  898), walker walk (563 vs 875), cup catch (172 vs 662) and cheetah run (264 vs 584) at 100K, and close
  only on cartpole (853 vs 872) [A1, A2, A3, A4, A5] (Table I, p. 4).
- C4: Even at 500K, plain ViT stays far below RAD on reacher easy (230 vs 910), cheetah run (480 vs 837)
  and cup catch (486 vs 925), while it nearly matches on cartpole (862 vs 872) [A1, A2, A3, A4, A5]
  (Table I, p. 4).
- C5: The authors conclude that adding any of the three auxiliary losses improves learning over plain
  ViT (see Limitations) [A1, A2, A3, A4, A5, A6]
  (Sec. IV, Abstract, p. 1, p. 4).
- C6: The authors conclude that the reconstruction-based losses (Data2Vec, MAE) are clearly better than
  contrastive learning with ViT, which they suspect is held back by little diversity among the agent's
  images (see Limitations) [A1, A2, A3, A4, A5, A6] (Sec. IV, Sec. V, p. 4).
- C7: The authors conclude that ViTs with auxiliary losses still fall short of what CNNs reach with RAD
  [A1, A2, A3, A4, A5, A6] (Sec. VI, p. 4).

## Implementation notes

- 84×84 inputs with 12-pixel patches give 7×7 = 49 patches (source: assumption).
- Norm placement, initialisation, learning-rate warm-up, optimiser betas and gradient clipping are not
  stated (source: assumption).
- SAC code is Yarats and Kostrikov's pytorch_sac (source: App. B, p. 6).

## Limitations / open questions

- Every result is from SAC with a replay buffer, not an on-policy learner (Sec. IV, p. 4).
- The effect of augmentation choice with ViT is left open; only random crop is used (App. C, p. 6).
- Pretraining datasets for ViT in control are left as open future work (Sec. V, p. 4).
- Internal inconsistency: the text says any auxiliary loss improves on plain ViT, but at 100K Data2Vec is
  below it on cartpole (722 vs 853), MAE on walker walk (264 vs 563), contrastive on walker walk (378 vs
  563) and cartpole (844 vs 853); at 500K contrastive is below it on cheetah run (443 vs 480) and
  cartpole (853 vs 862) (Table I, Sec. IV, p. 4).
- Internal inconsistency: the text says reconstruction is clearly better than contrastive, but at 100K
  contrastive is above Data2Vec on finger spin (850 vs 647), cartpole (844 vs 722), reacher (441 vs
  186) and cup catch (804 vs 411) and above MAE on reacher (441 vs 384) and walker walk (378 vs 264);
  at 500K it is above both on reacher (540 vs 234 and 362) and above MAE on walker walk (892 vs 844)
  (Table I, Sec. IV, p. 4).
- Internal inconsistency: the text says MAE beats Data2Vec in most environments except walker walk, but
  at 500K Data2Vec is also ahead on finger spin (976 vs 952) (Table I, Sec. IV, p. 4).
- Standard deviations are large (plain ViT cup catch 486 ± 395 at 500K) and there are 5 seeds
  (Table I, p. 4).
- The text calls the reported points "100K and 500K gradient update scores" while the table and figure
  say steps (Sec. IV, Table I, Fig. 3, p. 4, p. 5).
- Open question: how the ViT would fare with an on-policy learner, where each sample is used a few times.

## Related

- related [[hansen2021stabilizing]]: also trains a small ViT from scratch by off-policy RL on
  DMControl-style tasks (its C13, C14 and C16).
- related [[srinivas2020curl]]: the contrastive auxiliary loss follows CURL's design (Sec. III, p. 3).
- related [[kostrikov2021augmentation]]: pixel SAC gets worse with larger encoders until the input is augmented (its C1); here the ViT
  and the CNN both get random crop.
- related [[dosovitskiy2021image]]: the ViT architecture used here (App. A, p. 5).
- related [[he2021masked]]: the MAE auxiliary loss (Sec. III, p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

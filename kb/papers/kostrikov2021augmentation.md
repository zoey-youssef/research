---
id: kostrikov2021augmentation
title: "Image Augmentation Is All You Need: Regularizing Deep Reinforcement Learning from Pixels"
authors: [Ilya Kostrikov, Denis Yarats, Rob Fergus]
year: 2021
venue: ICLR 2021 (arXiv v4 read)
url: https://arxiv.org/abs/2004.13649
arxiv: 2004.13649
doi:
pdf_sha256: 5860ea8ff5584b78010d55952caa9ab7e5c8d71b2e3a336b7288406098fccef4
tags: [data-augmentation, random-shift, drq, sac, dqn, visual-rl, sample-efficiency, dmcontrol, atari-100k]
area: rl-algorithms
area2: representation-learning
status: read
read: 2026-12-08
---

# Image Augmentation Is All You Need: Regularizing Deep Reinforcement Learning from Pixels

## TL;DR

DrQ adds small random image shifts, with Q-targets and Q-losses averaged over several shifts, to
off-policy RL from pixels. It lets SAC learn DeepMind control from images, and raises DQN's Atari 100k
median. It targets a single domain and task, not generalization between domains.

## Problem

Training a convolutional encoder jointly with a policy from limited interaction overfits: unmodified
SAC from pixels does worse the larger the encoder, and fails on harder tasks (Sec. 1, p. 1, Fig. 1a,
p. 2). Auxiliary losses and world models were the existing remedies (Sec. 1, p. 2).

## Method

### Setup

- Image POMDP turned into an MDP by stacking frames; off-policy learning from a replay buffer
  (Sec. 2, p. 3).
- DMControl: three stacked 84×84 RGB frames scaled to [0, 1]; the PlaNet benchmark (6 tasks, per-task
  action repeat 2-8) and the Dreamer benchmark (15 tasks, action repeat 2). Sparse-reward tasks that
  need multi-step returns (e.g. Acrobot, Quadruped) are excluded; two sparse cartpole tasks are among
  the 15 (Sec. 4.1, pp. 6-7, App. B.5, p. 16, Table 2, p. 15, Fig. 4, p. 8).
- Atari 100k, 26 games: grey 84×84, 4 stacked frames, action repeat 4, reward clipping, life loss as
  terminal; 100k training steps, then 125k evaluation steps (Table 4, p. 17).
- Train and test environment are the same; no held-out visual variation (Sec. 5, p. 9).

### Architecture and sizes

- SAC encoder (from Yarats et al.'s autoencoder-based SAC): four 3×3 conv layers of 32 channels, stride 2 then 1, then a 50-d linear
  layer with LayerNorm and tanh. Actor and critics are 3-layer MLPs of width 1024 with clipped double Q.
  Actor and critic share conv weights, updated only by the critic loss (App. B.1-B.2, p. 15).
- Atari: DQN with double Q, dueling and 10-step returns ("Efficient DQN"); conv 32, 64, 64 (8×8, 4×4,
  3×3; strides 4, 2, 1), 512 hidden units (Sec. 4.2, p. 7, Table 4, p. 17).

### Objective

- Random shift: pad 4 px per side by repeating border pixels, crop back to 84×84 (a ±4 px shift),
  drawn anew each time an image is sampled from replay; not used when collecting data
  (Sec. 3.1, p. 3).
- Targets averaged over K shifts of the next state (Eq. 1, p. 4); critic loss averaged over M
  independent shifts of the state (Eq. 3, p. 4); the actor update uses augmented samples too
  (Alg. 1, p. 5).
- [K, M] = [2, 2] for DMControl, [1, 1] for Atari, where random shift is combined with an intensity
  jitter (Sec. 3.3, p. 4, Sec. 4.2, p. 7, Table 4, p. 17).

### Training and compute

- DMControl: Adam lr 1e-3, batch 512 (128 for ablations), γ 0.99, τ 0.01, actor and target updates
  every 2 critic updates, replay 100,000, 1,000 random seed steps, one update per observation
  (Table 3, p. 16, App. B.3, p. 15).
- Atari: Adam lr 1e-4, batch 32, γ 0.99, target period 1, ε decay 5000 steps (Table 4, p. 17).
- 10 seeds on DMControl, evaluated every 10,000 environment steps over 10 episodes; 5 seeds on Atari
  (Sec. 4, p. 6, Sec. 4.2, p. 7).
- Hardware and wall-clock time: not stated.

### Design choices

- Random shift over cutout, flips, rotation and intensity: best on DMControl (C7).
- Target and Q averaging on top of augmentation (C2, C8).
- [K, M] = [2, 2] as a balance between performance and compute (App. F, p. 20).
- Augment only replayed samples, not collection (Sec. 3.1, p. 3).
- One set of hyperparameters for all tasks apart from the benchmark's action repeat (Sec. 4.1, p. 7).

## Assumptions

- A1: The image transformation is optimality-invariant: Q(s, a) = Q(f(s, ν), a) for all s, a and ν
  (Sec. 3.2, p. 4).
- A2: Off-policy value-based or actor-critic learning from a replay buffer (Sec. 3.3, p. 4).
- A3: DeepMind control suite from pixels with the paper's SAC setup (84×84, 3-frame stacks)
  (App. B, pp. 15-16).
- A4: The tasks can be learned with single-step SAC returns; sparse-reward tasks that need multi-step
  returns are left out (Sec. 4.1, p. 7).
- A5: Atari 100k with discrete actions and the DQN setup of Table 4 (Sec. 4.2, p. 7, Table 4, p. 17).
- A6: A limited-interaction regime: about 100k to 2M environment steps (reader's inference, p. 1,
  Sec. 3, p. 3, Fig. 4, p. 8).
- A7: Evaluation in the environment trained in (Sec. 5, p. 9).

## Claims

- C1: Unmodified SAC from pixels performs worse as the encoder grows (0.22M to 2.4M parameters) on
  Cartpole Swingup and Finger Spin and is mediocre with every encoder on Walker Walk; with random
  shifts the five encoders perform about the same and much better [A1, A2, A3, A6, A7] (Fig. 1,
  p. 2, Sec. 3, p. 3, Sec. 3.1, p. 3).
- C2: Each of the three regularisers (shift, target averaging, Q averaging) adds gains over plain SAC
  (Cheetah Run, Reacher Easy, Walker Walk; batch 128) [A1, A2, A3, A6, A7] (Fig. 2, p. 5,
  App. B.6, p. 16).
- C3: On the PlaNet benchmark at 500k steps DrQ scores highest of the pixel methods on all 6 tasks
  (e.g. Cheetah Run 660 ± 96 vs the next best, SLAC, 629 ± 74; Walker Walk 921 ± 45 vs 906 ± 56), and at 100k on 5 of
  6 (SLAC leads Cheetah Run, 391 vs 344, with 100k extra uncounted exploration steps) (10 seeds;
  baselines' numbers from their authors) [A1, A2, A3, A6, A7] (Table 1, p. 6, Sec. 4, p. 6).
- C4: DrQ matches SAC trained on the internal state on several PlaNet tasks [A1, A2, A3, A6, A7]
  (Fig. 3, p. 6, Table 1, p. 6).
- C5: On the Dreamer benchmark DrQ, with fixed hyperparameters, beats Dreamer on 12 of 15 tasks;
  Dreamer is better on Walker Run, Cartpole Swingup Sparse and Pendulum Swingup
  [A1, A2, A3, A4, A6, A7] (Sec. 4.1, p. 7, Fig. 4, p. 8).
- C6: On Atari 100k, DrQ raises Efficient DQN's median human-normalised score from 0.058 to 0.268,
  above SimPLe 0.144, OTRainbow 0.204, Data-Efficient Rainbow 0.161 and CURL 0.248 (5 seeds; CURL's
  3) [A1, A2, A5, A6, A7] (Fig. 5, p. 9, Table 5, p. 18).
- C7: Among random shift, cutout, flips, rotation and intensity jitter on six DMControl tasks, random
  shift is the most effective [A2, A3, A6, A7] (App. E, p. 18, Fig. 6, p. 19).
- C8: Larger K, M generally help, especially on harder tasks such as Cheetah Run ([1, 1] to [8, 8])
  [A1, A2, A3, A6, A7] (App. F, p. 20, Fig. 7, p. 20).
- C9: DrQ is largely insensitive to batch size {128, 256, 512}, learning rate {1e-4 to 5e-3} and initial
  temperature {0.005 to 0.1} on Walker Walk, Cartpole Swingup and Finger Spin (3 seeds)
  [A1, A2, A3, A6, A7] (App. G, p. 20, pp. 21-22).
- C10: At 100k steps, 4 updates of batch 128 per environment step instead of 1 of 512 improves DrQ's
  sample efficiency but worsens overfitting of unaugmented SAC on some tasks (3 tasks)
  [A1, A2, A3, A6, A7] (App. H, p. 22, Fig. 9, p. 22).
- C11: The method is easy to implement, adds negligible computation, and needs no auxiliary loss or
  world model; wall-clock time compares favourably with the other methods (no timings given)
  [] (Sec. 4.1, p. 7, Sec. 6, p. 9).
- C12: Unlike datasets and domain-randomisation methods aimed at generalization between domains (such as
  synthetic to real, or different game levels), the work focuses on a single domain and task []
  (Sec. 5, p. 9).

## Implementation notes

- DrQ [K=1, M=1] is image augmentation alone, equal to RAD up to hyperparameters and augmentation type
  (source: Sec. 3.3, p. 4).
- Augmentations given as Kornia code: `ReplicationPad2d(4)` + `RandomCrop(84)`; intensity multiplies an
  image by 1 + s·clip(r, −2, 2), r ~ N(0, 1), with s = 0.05 (source: App. E, p. 19).
- Atari shift size: not given separately; take the 4 px of DMControl (source: assumption).
- Tanh-Gaussian actor, log-std in [−10, 2] (source: App. A, p. 14, Table 3, p. 16).
- Target entropy: the background section gives −|A| as the usual practice and the experiment setup
  does not restate it; use −|A| (source: assumption).
- PlaNet action repeats: Cartpole Swingup 8; Reacher Easy, Cheetah Run, Ball in Cup 4; Finger Spin,
  Walker Walk 2. Steps are counted in true environment steps (source: Table 2, p. 15, Sec. 4.1, p. 6).
- Code: https://sites.google.com/view/data-regularized-q (source: Abstract, p. 1).

## Limitations / open questions

- No zero-shot generalisation is measured (C12). Nothing here says shifts transfer to new backgrounds or
  colours; a later study does measure DrQ on held-out colours and video backgrounds
  ([[hansen2021stabilizing#C5]], [[hansen2021stabilizing#C8]]).
- In the ablation figure the three curves are nested combinations, run at batch 128, and a gain from
  adding target and Q averaging to the shift is clearly visible on Cheetah Run only (reader's reading
  of Fig. 2, p. 5, App. B.6, p. 16).
- The chosen augmentation was selected on the reported tasks (App. E, p. 18).
- Atari: by the per-game table DrQ has the highest score on 3 of 26 games (BattleZone, DemonAttack,
  Kangaroo), and is above Efficient DQN on 24 (not on Assault or PrivateEye); its lead is in the median
  (reader's count of Table 5, p. 18).
- Compute claims (C11) have no timings or hardware.
- The "12 of 15" in C5 is not backed by a table; in the curves Dreamer also ends above DrQ on Hopper
  Hop and Hopper Stand, and no DrQ curve is visible in the Cartpole Swingup Sparse panel (reader's
  reading of Fig. 4, p. 8).
- Internal inconsistency: the intensity jitter's scale is σ = 0.1 in the text and 0.05 in the code
  (App. E, pp. 18-19). The rotation range is printed as [−5, −5] (App. E, p. 18).
- Sparse-reward DMControl tasks that need multi-step returns are excluded (Sec. 4.1, p. 7).

## Related

- uses [[vanhasselt2016double]]: double Q-learning in the Atari agent and clipped double Q in SAC.
- related [[mnih2015human]]: the DQN whose conv layer sizes the Atari agent here reuses (the paper cites
  the 2013 DQN preprint).
- related [[srinivas2020curl]]: the main contrastive baseline; the CURL Atari median quoted here
  (0.248) is higher than the 17.5% in the CURL version noted there ([[srinivas2020curl#C6]]).
- related [[raileanu2021automatic]]: carries augmentation-invariance regularisation to on-policy PPO.
- related [[hansen2021stabilizing]]: takes DrQ as its baseline, measures it on held-out colours and
  video backgrounds, and studies how stronger augmentations destabilise its targets.
- related [[hansen2023pretraining]]: random shift as the augmentation of a learning-from-scratch
  baseline against frozen pretrained encoders.
- related [[liu2025prototypes]]: uses DrQ trained from scratch as the reference for pre-trained
  encoders on DeepMind control.
- related [[lee2020randomization]]: input perturbation aimed at zero-shot visual transfer, which DrQ
  does not test.
- related [[cobbe2020procedural]]: cited as a generalization benchmark, a question DrQ leaves aside.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

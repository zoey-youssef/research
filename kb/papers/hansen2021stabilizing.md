---
id: hansen2021stabilizing
title: Stabilizing Deep Q-Learning with ConvNets and Vision Transformers under Data Augmentation
authors: [Nicklas Hansen, Hao Su, Xiaolong Wang]
year: 2021
venue: NeurIPS 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2107.00644
arxiv: 2107.00644
doi:
pdf_sha256: c1f297c1bd8f9beb2e92c30d519af8055060f0386b6f2744ab61e878605e6d4a
tags: [data-augmentation, generalization, visual-rl, off-policy, vision-transformer, dmcontrol]
area: generalization
area2: rl-algorithms
status: read
read: 2026-12-07
---

# Stabilizing Deep Q-Learning with ConvNets and Vision Transformers under Data Augmentation

## TL;DR

SVEA augments only the current state's Q-prediction, never the Q-target or the actor's input, and
trains on clean and augmented copies together. Under strong augmentation it learns much like the
unaugmented agent and is competitive or better on unseen colours and video backgrounds in DMControl.

## Problem

Strong augmentation can improve visual generalisation in RL but lowers sample efficiency and can
make off-policy learning diverge, so choosing it takes trial and error (Sec. 1, p. 1). The paper
names two causes: augmenting the bootstrap target, and optimising the Q-function only on augmented
data, which it calls over-regularisation (Sec. 4, p. 4).

## Method

### Setup

- Image-based RL: the state is a stack of 3 RGB frames of 84×84×3 (96×96×3 for ViT) (Sec. 6, p. 7,
  App. H, p. 21).
- Agents train in one fixed environment and are tested on perturbed visuals: DMControl-GB
  (`color_hard`, `video_easy`, `video_hard`), the Distracting Control Suite (DistractingCS) and 3
  simulated Kinova Gen3 manipulation tasks (reach, reach moving target, push) (Sec. 6, p. 6,
  Sec. 6.3, p. 10, App. E, p. 19).
- Generalisation tasks: walker walk, walker stand, cartpole swingup, ball_in_cup catch, finger spin;
  the 6-augmentation stability study uses cartpole balance instead of ball_in_cup (Table 1, p. 8,
  Fig. 4, p. 7).
- Augmentations: random shift, random convolution (`conv`: a randomly initialised conv layer applied
  to the image), overlay (blend with outside images, from SODA), cutout, Gaussian blur,
  affine-jitter, rotation (Sec. 6, p. 7, App. C, p. 17, Fig. 13, p. 18).

### Architecture and sizes

- Base algorithm SAC with random shift applied to all methods, equal to DrQ with K=1, M=1 (Sec. 6, p. 7).
- CNN encoder: 11 conv layers, 32 filters of 3×3, first stride 2, output 32×21×21; separate linear
  projections, then actor and critic with 3 fully connected layers of width 1024 (App. H, p. 21).
- ViT encoder: 144 non-overlapping 8×8×3k space-time patches, 128-dim tokens, 4 layers, 8 heads,
  learned position encoding and class token, 489,600 parameters, trained from scratch (App. H, p. 22,
  Table 6, p. 22). It is sized to roughly match the CNN's parameter count (Sec. 6.2, p. 9).

### Objective

- Q loss: α·MSE(Q(f(s), a), q_tgt) + β·MSE(Q(f(s_aug), a), q_tgt), with q_tgt computed only from the
  unaugmented next state by an EMA target network (Eq. 3-4, p. 5, Eq. 2, p. 3).
- For α = β the two streams are one batched forward pass, concatenated along the batch (Eq. 5-7, p. 6).
- Default α = β = 0.5 (all CNN experiments); the actor loss sees only unaugmented states and a
  stop-gradient keeps it out of the encoder (Sec. 5.2, p. 6, App. H, p. 21).
- ViT uses α = β = 1 on walker, α = 1, β = 0.5 on push, 0.5 and 0.5 otherwise (Table 6, p. 22).

### Training and compute

- 500k frames for DMControl-GB and DistractingCS, 5 seeds; batch 128, replay 500k, Adam, learning
  rate 1e-3, γ 0.99, action repeat 2 (finger), 8 (cartpole), 4 (others) (Sec. 6, p. 7, Table 5, p. 22).
- ViT: 300k frames, batch 512, replay 300k, random shift up to ±6 px (±4 px for CNN) (Table 5-6, p. 22).
- Robot tasks: 50-step episodes, dense rewards, 2D position control (App. G, p. 19, p. 20); the curves
  run to 50k frames (reach tasks) and 300k (push) (Fig. 9, p. 10).
- About 24 h on one NVIDIA V100 per CNN run and about 6 days per ViT run (App. H, p. 21, p. 22).

### Design choices

- No augmentation in the target: augmenting it makes the target depend on the sampled augmentation
  and raises its variance (C1); ablation rows in Table 3 (C10).
- Mixing clean and augmented data (data-mixing): counters over-regularisation (C2, C10).
- Actor trained on clean states only, generalising through the shared encoder (Sec. 5.1, p. 5); the
  `mix-all` row, which also augments the actor and target, tests worse (C10).
- Learned α, β or schedules are left to future work (Sec. 5.2, p. 6).

## Assumptions

- A1: The augmentation is optimality-invariant: Q(s, a) = Q(τ(s, ν), a) for all states, actions and
  augmentation parameters (Sec. 4, p. 3).
- A2: Test environments differ from training only in the observations (colours, backgrounds, camera,
  lighting): same actions, dynamics and reward (Sec. 3, p. 3).
- A3: Training is on one fixed environment with no visual variation (Sec. 6, p. 6, App. E, p. 19).
- A4: Continuous-control tasks learned with SAC (or SAC with RAD's crop): DMControl tasks and
  simulated robot manipulation (Sec. 6, p. 7, App. D, p. 17).
- A5: The base agent already applies a weak augmentation (random shift or crop) to every method, so
  "unaugmented" means without the strong augmentations (App. H, p. 22, p. 23).
- A6: Off-policy learning with a replay buffer and bootstrapped Q-targets from a slowly updated target
  network (Sec. 3, p. 3, Sec. 5.1, p. 5).

## Claims

- C1: With `conv` augmentation, mean Q-target variance over 500k frames climbs to several units for
  DrQ (augmented targets) but stays near zero for SVEA; mean of 5 seeds over 5 DMControl-GB tasks
  (read from the plot) [A4, A5, A6] (Fig. 1, p. 4).
- C2: In converged DrQ agents trained with shift only, augmenting an observation changes the predicted
  Q by a mean absolute error that is large for overlay, `conv` and affine-jitter (about 16-19),
  smaller for rotation (about 13), cutout (about 9) and blur (about 6), and about 1 for shift (bar
  chart; 5 seeds, 5 tasks) [A4, A5] (Fig. 1, p. 4).
- C3: Across 6 augmentations × 5 DMControl tasks, naively augmented DrQ loses much sample efficiency
  for most augmentations, depending strongly on task and augmentation; SVEA improves sample efficiency
  in 27 of 30 cases, stated in the appendix as all 27 cases where DrQ is impaired (CNN, 5 seeds)
  [A4, A5, A6] (Sec. 6.1, p. 8, App. B, p. 15, Fig. 11, p. 16).
- C4: Raising DrQ's number of augmented copies K, M (with `conv`) improves its sample efficiency, but
  it needs about 6× SVEA's wall-clock time to match it [A4, A5] (Fig. 6, Sec. 6.1, p. 8).
- C5: On `color_hard` (random colours; 500k frames, 5 seeds), SVEA (`conv`) has the best mean return on
  all 5 tasks: walker walk 760±145 (DrQ 520±91, best prior SODA 697±66), walker stand 942±26 (DrQ
  770±71, SODA 930±12), cartpole swingup 837±23 (586±52, 831±21), ball_in_cup catch 961±7 (365±210,
  949±19), finger spin 977±5 (776±134, 901±51) [A2, A3, A4] (Table 1, p. 8).
- C6: On `video_easy` (natural video backgrounds), SVEA (overlay) beats the prior methods on 4 of 5
  tasks: walker walk 819 (best prior SODA overlay 768), walker stand 961 (955), cartpole swingup 782
  (758), finger spin 808 (SODA 695), but ball_in_cup 871±106 vs SODA 875±56 [A2, A3, A4]
  (Table 1, p. 8).
- C7: On `video_easy`, SVEA with `conv` instead of overlay is below SODA (overlay) on 4 of 5 tasks
  (612 vs 768, 795 vs 955, 606 vs 758, 659 vs 875; finger spin 764 vs 695); the paper notes that
  generalisation depends on the choice of augmentation and test environment [A2, A3, A4]
  (Table 1, p. 8, Sec. 6.1, p. 9).
- C8: On `video_hard` (floor and background replaced by video), SVEA (overlay) vs SODA (overlay):
  walker walk 377 vs 381, walker stand 834 vs 771, cartpole swingup 393 vs 429, ball_in_cup 403 vs
  327, finger spin 335 vs 302; DrQ gets only 71-289 [A2, A3, A4] (Table 4, p. 21).
- C9: Counting the three DMControl-GB settings, SVEA outperforms all compared methods (CURL, RAD,
  DrQ, PAD, SODA) in 12 of 15 task-setting cases, and at lower compute than CURL, PAD and SODA, which
  learn auxiliary tasks [A2, A3, A4] (Sec. 6.1, p. 9, Table 1, p. 8,
  Table 4, p. 21).
- C10: Both parts matter on walker walk `color_hard` test return (CNN): full SVEA 760±145; with an
  augmented target 605±148; `mix-all` (augmented target and actor too) 599±214; plain Q objective
  with augmented prediction and clean target 569±139; no strong augmentation and clean target
  498±196; DrQ 520±91; DrQ with `conv` 569±139 (the table prints the same value for this row and the
  plain-Q row, see Limitations) [A2, A3, A4, A5] (Table 3, App. A, p. 15, Fig. 5, p. 7).
- C11: SVEA's training stability is similar for all 6 augmentations, but `color_hard` test return
  depends strongly on the choice: `conv`, overlay and affine-jitter generalise best (and cause the
  most instability in naive DrQ), rotation worst (curves for 3 tasks, 5 seeds) [A2, A3, A4]
  (Fig. 12, App. C, p. 17).
- C12: On DistractingCS (camera pose, background and colours change through the episode), SVEA
  improves on DrQ by 42% at low intensity (which SVEA augmentation is not stated) and degrades more slowly at higher intensity, averaged over
  5 tasks and 5 seeds; per task it beats DrQ at every intensity except ball_in_cup at the highest
  [A2, A3, A4] (Sec. 6.1, p. 9, Fig. 6, p. 8, Fig. 14, p. 18).
- C13: With a ViT encoder trained from scratch by RL, DrQ (shift only) overfits the training scene:
  walker walk train return 920±36 but `color_hard` 94±18, against 520±91 with a CNN; adding `conv`
  to DrQ gives 470±67 test but only 286±225 train [A2, A3, A4, A5] (Table 3, App. A, p. 15).
- C14: SVEA with `conv` and the ViT reaches 877±54 on walker walk `color_hard`, above SVEA's CNN
  760±145, with training return 918±57 vs 833±91; the ViT run has 300k frames, 96×96 inputs and batch
  512, the CNN run 500k, 84×84 and 128 [A2, A3, A4] (Table 3, p. 15, Table 6, p. 22, Sec. 6.2, p. 9).
- C15: Robot manipulation, CNN, success rate over 25 randomised test scenes (camera pose, colours,
  lighting, background; 5 seeds): SVEA `conv` 0.89 / 0.96 / 0.48 (reach / moving target / push) vs
  DrQ 0.60 / 0.69 / 0.26 and DrQ+`conv` 0.77 / 0.89 / 0.12; training success 1.00 / 1.00 / 0.72
  (SVEA), 1.00 / 1.00 / 0.76 (DrQ), 0.59 / 0.60 / 0.13 (DrQ+`conv`) [A2, A3, A4] (Table 2,
  Sec. 6.3, p. 10).
- C16: Same tasks with the ViT: test success SVEA 0.71 / 0.81 / 0.17, DrQ 0.14 / 0.16 / 0.05,
  DrQ+`conv` 0.67 / 0.82 / 0.07; training success SVEA 0.98 / 1.00 / 0.82, DrQ+`conv` 0.26 / 0.48 /
  0.08 [A2, A3, A4] (Table 2, p. 10).
- C17: With RAD (random crop) as the base algorithm instead of DrQ, SVEA gives similar stability and
  `color_hard` generalisation benefits; RAD is more unstable than DrQ under `conv`
  [A2, A3, A4, A6] (App. D, p. 17, Fig. 15, p. 19).

## Implementation notes

- Algorithm and Python pseudo-code of the update (actor, target from clean next state, concatenated
  clean and augmented critic batch) (source: Alg. 1, p. 6, App. H, p. 23).
- Augmented outputs are clipped or squashed by a logistic function to stay in [0, 1) (source: App. C,
  p. 17).
- Target EMA update every 2 steps, momentum 0.05 (encoder) and 0.01 (critic); SAC temperature learned
  with learning rate 1e-4 and Adam β1 0.5 (source: Table 5, p. 22).
- DistractingCS is modified: distractors update every second simulation step, not every step, to
  account for action repeat (source: App. E, p. 19).
- Robot success: in the success state for at least 50% of steps (reach tasks) or 25% (push) (source:
  App. G, p. 20).
- Overlay's image source and blend weight are not given here (source: assumption: as in SODA, which
  the paper cites for it).
- Code: https://github.com/nicklashansen/dmcontrol-generalization-benchmark (source: Sec. 6, p. 6).

## Limitations / open questions

- Generalisation depends on the augmentation and the test shift (Sec. 6.1, p. 9); the headline
  comparison takes the better of `conv` and overlay per benchmark, and `video_hard` reports only
  overlay (Table 1, p. 8, Table 4, p. 21).
- No per-method compute figures support the lower-cost statement against CURL, PAD and SODA (C9).
- CURL, RAD, PAD and SODA numbers are copied from the SODA paper, not rerun (Table 1, p. 8, Table 4,
  p. 21).
- `video_hard` is far from solved (the better of SVEA and SODA gets about 335-430 on 4 of 5 tasks) (Table 4, p. 21).
- Internal inconsistency: Sec. 6.2 gives DrQ's CNN test return on walker walk as 569, but Table 3's
  default DrQ CNN is 520±91 and 569±139 is DrQ with `conv` (Sec. 6.2, p. 9, Table 3, p. 15).
- Table 3's rows 5 (SVEA ablation, plain Q objective, `conv`, clean target) and 10 (DrQ with `conv`)
  print an identical test return, 569±139, with different training returns (596±55, 560±158) (Table 3,
  p. 15). Open question: possibly a copy error in the table.
- Internal inconsistency: Sec. 6.2 says SVEA ViT improves generalisation over DrQ by 706% (walker walk)
  and 233% (cartpole swingup), but Table 3's walker values 877 vs 94 give about 830%; the cartpole
  numbers appear only as curves (Sec. 6.2, p. 9, Fig. 7, p. 9, Table 3, p. 15).
- Internal inconsistency: App. E says SVEA beats DrQ at all DistractingCS intensities and tasks;
  Fig. 14's caption excepts ball_in_cup at the highest intensity (p. 19, p. 18).
- ViT and CNN runs differ in frames, resolution, batch size and, on some tasks, α and β, so the ViT
  comparison does not isolate the architecture (Table 5-6, p. 22).
- Open question: does the clean-target recipe help discrete-action DQN, or on-policy PPO (which has no
  Q-target)? Only SAC-based agents are tested.

## Related

- related [[hansen2023pretraining]]: later DMControl-GB study (same first author) where strong
  augmentation from scratch beats frozen pretrained encoders and the choice of augmentation matters
  ([[hansen2023pretraining#C11]]), as in C7 and C11 here.
- uses [[srinivas2020curl]]: CURL is a compared baseline; its test numbers come via the SODA paper.
- related [[liu2025prototypes]]: another route to visual shift on DMControl, a frozen pretrained
  encoder tested with an unseen background colour ([[liu2025prototypes#C6]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

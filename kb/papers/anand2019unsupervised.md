---
id: anand2019unsupervised
title: Unsupervised State Representation Learning in Atari
authors: [Ankesh Anand, Evan Racah, Sherjil Ozair, Yoshua Bengio, Marc-Alexandre Côté, R Devon Hjelm]
year: 2019
venue: NeurIPS 2019
url: https://arxiv.org/abs/1906.08226
arxiv: 1906.08226
doi:
pdf_sha256: 5ba7be92223d79029da5aa491c474f7e36bf4fec53d265e23ac38ac755c4c759
tags: [atari, atariari, linear-probe, st-dim, contrastive, random-baseline, ram-labels, state-representation]
area: representation-learning
area2: object-centric
status: read
read: 2026-12-08
---

# Unsupervised State Representation Learning in Atari

## TL;DR

AtariARI labels game states from the RAM of 22 Atari games and scores frozen encoders by linear-probe
F1. The paper's contrastive method ST-DIM averages 0.68 on random-agent data, against CPC 0.61,
pixel prediction 0.58, a random CNN 0.44, VAE 0.40 and a supervised bound of 0.82.

## Problem

Unsupervised state representations mostly relied on pixel reconstruction (VAEs, frame prediction),
which has no incentive to capture abstract factors (Sec. 1, p. 1), and there was no general measure
of whether a representation captures an environment's underlying factors (Sec. 3, p. 4).

## Method

### Setup

- Atari 2600 games in ALE. AtariARI (Atari Annotated RAM Interface) reads state variables from the
  128-byte RAM, located with commented disassemblies or source code, and returns a label for every
  frame through a gym wrapper. RAM labels are probe targets (and train the supervised bound); the
  unsupervised encoders learn from observations alone (Sec. 3, Sec. 5, p. 4, p. 6).
- 22 games, 308 labelled variables by Table 1: agent localisation 39, small-object localisation 27,
  other localisation 124, score/clock/lives/display 49, miscellaneous 70 (Table 1, p. 5).
- Frames: full 210×160, grayscale, 4 action repeats, max-pool over the last 2, no frame stacking,
  life loss ends the episode, no-op reset (Table 5, App. B, p. 15, p. 17).
- Data from a random agent, or from a PPO agent trained for 50M steps, sampled from its policy with
  a random action with probability 0.2; 8 differently initialised workers (Sec. 5.1, p. 6).
- Probing: one 256-way linear softmax classifier per variable on the frozen 256-D representation,
  trained with cross-entropy on 35,000 frames, 5,000 for validation, 10,000 for test. Variables with
  entropy below 0.6 are dropped and no frame is in both train and test. Early stopping and a
  plateau learning-rate schedule. The score is the mean F1 (Sec. 3, Sec. 5.3, App. A, p. 5, p. 7,
  p. 15).
- Compared: random CNN (untrained), VAE, next-step pixel prediction, CPC, ST-DIM, a supervised
  encoder trained end to end on the labels, and a majority classifier predicting the training mode
  (Sec. 5.2, App. A, p. 7, p. 15).

### Architecture and sizes

- Shared encoder: conv 8×8 stride 4 (32), 4×4 stride 2 (64), 4×4 stride 2 (128), 3×3 stride 1 (64),
  each with ReLU, then a 256-unit fully connected layer, on 160×210 input (Fig. 4, p. 16).
- VAE and pixel prediction add one 256-wide fully connected layer and a transposed-convolution
  decoder; ST-DIM adds a 256×256 bilinear layer (App. A, p. 15).

### Objective

- ST-DIM maximises InfoNCE between observations at t and t+1, negatives being non-consecutive
  observations from the same minibatch, with bilinear scores (Sec. 2.1, Eq. 1, pp. 3-4).
- Two losses summed over spatial positions (m, n) of an intermediate feature map whose receptive
  field is 1/16 of the frame: global-local (global feature at t against local at t+1) and
  local-local (same location at t and t+1) (Sec. 2.1, Eq. 2-3, pp. 3-4).

### Training and compute

- Encoder training 80,000 steps, batch 64, learning rate 3e-4 (probe also 3e-4), CPC sequence
  length 100, plateau scheduler (Table 5, App. B, p. 15, p. 17).
- P100 and V100 GPUs; run time not stated (App. B, p. 15). Number of seeds and error bars: not
  stated.

### Design choices

- Several small patch-level mutual-information objectives instead of one large one, because bounds
  are loose for large mutual information (Sec. 2.1, p. 3).
- Spatial as well as temporal contrast (ablation Global-T-DIM, C9) and InfoNCE over a JSD-type loss
  (ablation JSD-ST-DIM, C8) (Sec. 7, p. 8).
- Linear probes only, measuring how explicit a factor is (Sec. 3, p. 5).

## Assumptions

- A1: the environments are Atari 2600 games in ALE whose state variables could be located and
  verified in RAM (22 games) (Sec. 3, p. 4)
- A2: each target is a single RAM byte treated as a 256-way class, and only variables with entropy of
  at least 0.6 are probed (Sec. 5.3, footnote 3, p. 7)
- A3: representation quality means what a linear classifier on a frozen 256-D feature recovers, with
  35,000 training frames (Sec. 3, Sec. 5.3, p. 5, p. 7)
- A4: observations come from a random agent, or in the PPO tables from a 50M-step PPO agent with
  0.2 random actions (Sec. 5.1, App. C, p. 6, p. 15)
- A5: every method uses the same small CNN on full-size grayscale single frames with a 256-D output
  (Sec. 5.2, Table 5, p. 7, p. 17)
- A6: encoders are trained and probed one game at a time (reader's inference, Table 2, App. D, p. 7,
  p. 16)
- A7: consecutive frames share underlying factors, so telling t+1 from other frames is informative
  (reader's inference, Sec. 2, p. 2)

## Claims

- C1: On random-agent data, mean probe F1 over 22 games is: majority 0.14, random CNN 0.44, VAE
  0.40, pixel prediction 0.58, CPC 0.61, ST-DIM 0.68, supervised 0.82; ST-DIM largely outperforms the
  other unsupervised methods
  (encoders trained 80,000 steps; no seeds or error bars reported) [A1, A2, A3, A4, A5, A6, A7] (Sec. 6, Table 2, pp. 7-8)
- C2: Contrastive methods (ST-DIM, CPC) generally do better at these probes than generative ones
  (VAE, pixel prediction) [A1, A2, A3, A4, A5, A6, A7] (Sec. 6, Table 2, pp. 7-8)
- C3: The random CNN is a strong prior on Atari (0.44 mean F1 against majority's 0.14, and above
  VAE's 0.40), possibly due to the CNN's inductive bias [A1, A2, A3, A4, A5, A6] (Sec. 6, Table 2,
  pp. 7-8)
- C4: On PPO-collected data the trend is similar, with means: majority 0.11, random CNN 0.38, VAE
  0.38, pixel prediction 0.54, CPC 0.56, ST-DIM 0.62, supervised 0.78
  (encoders trained 80,000 steps; no seeds or error bars reported)
  [A1, A2, A3, A4, A5, A6, A7] (App. C, Table 6, p. 15, p. 17)
- C5: ST-DIM stays well below the supervised bound (0.68 against 0.82 on random-agent data), leaving
  room for better unsupervised methods [A1, A2, A3, A4, A5, A6, A7] (Sec. 6, Table 2, pp. 7-8)
- C6: By category on random-agent data (random CNN / VAE / pixel prediction / CPC / ST-DIM /
  supervised): small object 0.19 / 0.18 / 0.31 / 0.42 / 0.51 / 0.66; agent 0.31 / 0.32 / 0.48 / 0.43 /
  0.58 / 0.81; other localisation 0.50 / 0.39 / 0.61 / 0.66 / 0.69 / 0.80; score etc. 0.58 / 0.54 /
  0.76 / 0.83 / 0.87 / 0.91; miscellaneous 0.59 / 0.63 / 0.70 / 0.71 / 0.75 / 0.83. ST-DIM captures
  small objects much better, likely because generative models are barely penalised for missing the
  few pixels of one
  (80,000 encoder steps; no seeds reported) [A1, A2, A3, A4, A5, A6, A7] (Sec. 7, Table 3, pp. 8-9)
- C7: On PPO data by category ST-DIM is again the best unsupervised method: small object 0.41, agent
  0.54, other 0.61, score etc. 0.80, miscellaneous 0.67 (random CNN 0.13, 0.34, 0.47, 0.44, 0.53)
  (80,000 encoder steps; no seeds reported)
  [A1, A2, A3, A4, A5, A6, A7] (Table 7, p. 18)
- C8: InfoNCE beats the JSD-type (NCE) loss in ST-DIM: mean F1 0.68 against 0.58 on random-agent
  data
  (80,000 encoder steps; no seeds reported) [A1, A2, A3, A4, A5, A6, A7] (Sec. 7, Fig. 3a, Table 8, p. 8, p. 18)
- C9: Spatio-temporal contrast beats temporal contrast alone in every category: ST-DIM against
  Global-T-DIM is small object 0.51 / 0.37, agent 0.58 / 0.43, other 0.69 / 0.53, score etc. 0.87 /
  0.76, miscellaneous 0.75 / 0.66, mean 0.68 / 0.55
  (80,000 encoder steps; no seeds reported) [A1, A2, A3, A4, A5, A6, A7] (Sec. 7,
  Table 8, Table 9, p. 8, p. 18)
- C10: Static-DIM, which has no temporal contrast (negatives from another game), averages 0.26 mean
  F1 against ST-DIM's 0.68
  (80,000 encoder steps; no seeds reported) [A1, A2, A3, A4, A5, A6] (App. D, Table 8, p. 16, p. 18)
- C11: Contrastive methods can saturate on an easy high-entropy feature: in Boxing, CPC, Global-T-DIM
  and ST-DIM predict the clock well (0.79, 0.81, 0.92), but the paper says only ST-DIM also encodes
  scores and positions (ST-DIM player x / y 0.56 / 0.37 against CPC 0.19 / 0.04)
  (80,000 encoder steps; no seeds reported)
  [A1, A2, A3, A4, A5, A6, A7] (Sec. 7, Table 4, p. 9)
- C12: Pixel prediction does not suffer from this: it is worst on high-entropy features (Boxing clock
  0.27, player score 0.32) and, the paper says, slightly better than ST-DIM on large low-entropy ones
  such as player and enemy locations (player y 0.43 against 0.37, enemy y 0.42 against 0.38). The paper concludes that contrastive methods prefer
  high-entropy features and generative ones large objects, which suggests hybrids
  (80,000 encoder steps; no seeds reported)
  [A1, A2, A3, A4, A5, A6] (Sec. 7, Table 4, p. 9)
- C13: Features of PPO agents trained 50M steps (called frames in App. E) probe poorly, a preliminary result: mean F1 0.27 against 0.38
  for the random CNN and 0.11 for majority, with probes trained on the PPO agent's data
  (no seeds reported)
  [A1, A2, A3, A4, A5, A6] (App. E, Table 10, p. 16, p. 19)
- C14: With percent accuracy instead of F1 the random-agent means are: majority 0.24, random CNN
  0.48, VAE 0.44, pixel prediction 0.60, CPC 0.62, ST-DIM 0.69, supervised 0.82
  (80,000 encoder steps; no seeds reported)
  [A1, A2, A3, A4, A5, A6, A7] (App. F, Table 11, p. 17, p. 19)

## Implementation notes

- From Table 2, row by row: ST-DIM has the highest unsupervised F1, ties included, in 18 of 22 games;
  it trails in Berzerk, Frostbite (CPC 0.76 against 0.75), Ms. Pacman and River Raid. The random CNN
  beats pixel prediction in Hero and Yars' Revenge and CPC in Freeway (source: Table 2, p. 7).
- On PPO data ST-DIM is highest, ties included, in 15 of 22 games (source: Table 6, p. 17).
- PPO features beat the random CNN only in Tennis (0.66 against 0.25), tie it in Asteroids, and fall
  below majority in Montezuma's Revenge (0.07 against 0.08, with the agent's mean reward 0)
  (source: Table 10, Table 6, p. 19, p. 17).
- The F1 averaging (macro, micro or weighted), how per-variable scores combine into a category and
  game score, and the entropy's units are not stated (source: Sec. 3, Sec. 5.3, p. 5, p. 7; check the
  code at https://github.com/mila-iqia/atari-representation-learning).
- "Encoder training steps 80000" is not defined as frames or updates, and the frames used to train
  the encoders are not counted; whether PPO-table encoders were trained on PPO data is not said
  outright (source: Table 5, Sec. 5.1, App. C, p. 6, p. 15, p. 17).
- The loss weights of the two ST-DIM terms are not given; summing them unweighted is a guess
  (source: assumption).
- For our probes: RAM labels are targets for the probe only, never an input to the encoder or agent;
  report the majority classifier and an untrained copy of the same encoder beside every number
  (source: Sec. 5, Sec. 5.2, pp. 6-7; the rule for our use is an assumption).

## Limitations / open questions

- Probes measure only explicit (linear) information (Sec. 3, p. 5).
- The PPO-agent probing is preliminary, one policy and architecture (App. E, p. 16).
- Internal inconsistency: Table 1's Asteroids row sums to 42 across categories but prints 41, so the
  category totals add to 309 while the overall total is 308 (Table 1, p. 5).
- Internal inconsistency: the text announces six variable categories and lists five (Sec. 3, pp. 4-5).
- Internal inconsistency: C11 says only ST-DIM does well on the other Boxing variables, but pixel
  prediction is higher on both y positions and Global-T-DIM on the enemy score (Table 4, p. 9).
- Internal inconsistency: pixel prediction is said to beat ST-DIM slightly on player and enemy
  locations, but only on the y coordinates; on both x coordinates ST-DIM is higher (Table 4, p. 9).
- Open question (reader): no seeds, variance or confidence intervals are reported for any score.
- Open question (reader): no probe training-set size sweep and no control task, so how much of the
  random CNN's score depends on 35,000 labelled frames is untested (compare [[zhang2018language]]).
- Open question (reader): random-agent data rarely leaves early screens in games such as Montezuma's
  Revenge, so the scores may not describe later states.

## Related

- uses [[alain2017probes]]: scores representations by linear classifier probes.
- uses [[vandenoord2019contrastive]]: the InfoNCE bound, and CPC as a compared method
  ([[vandenoord2019contrastive#C2]]).
- related [[zhang2018language]]: also reports that an untrained encoder probes well.
- related [[hewitt2019control]]: separates what a probe reads from what it learns itself, a control
  these probes do not run.
- related [[delfosse2024ocatari]]: also reads Atari object state from RAM, and reports that AtariARI
  lacks information needed to play 8 of its games ([[delfosse2024ocatari#C7]]).
- related [[srinivas2020curl]]: also reads state from pixels with a probe, regressing proprioceptive
  state, whose error tracks RL performance ([[srinivas2020curl#C13]]).
- related [[stooke2021decoupling]]: uses ST-DIM as a pretraining baseline for RL, where ATC matches
  or outperforms it ([[stooke2021decoupling#C4]]).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: colombo2026decodable
title: "Decodable, Not Transferable: Latent Actions Across Worlds"
authors: [Alessio Colombo, May Lee, Elyanne Oey, Isabelle A. Kampono, Stipe Frkovic, Dheeraj Varghese, Cees G. M. Snoek]
year: 2026
venue: NeurIPS 2026 Workshop PTA
url: https://arxiv.org/abs/2612.06101
arxiv: 2612.06101
doi:
pdf_sha256: e2a460ec6d344028471fce2e49055cafb63f74e88e2c462562a7becefac735ac
tags: [latent-actions, probing, evaluation, cross-game-transfer, adaworld, olaf-world, video-tokenizer, sparse-autoencoder, stable-retro]
area: imitation-from-video
area2: generalization
status: read
read: 2026-12-19
---

# Decodable, Not Transferable: Latent Actions Across Worlds

## TL;DR

Probes AdaWorld, Olaf-World and a video tokenizer on 193 retro platformers (the two action models
also on 15 3D games): controller labels decode in games the probe has seen (MLP-2 70-82% on retro),
but on 39 games held out from the probe the MLP-2 falls to 41-51%, and the tokenizer leads within games.

## Problem

Latent action models (LAMs) infer a latent action from a visual transition, and are often read as
learning reusable action primitives. That needs a latent's meaning to stay the same across states
and environments, which the authors say had not been tested systematically across many games
(Sec. 1, p. 2). The paper asks three nested questions about "action information", meaning the
controller label of a transition: how is it encoded (Q1), is it decodable inside a seen
environment (Q2), and does the same decoder transfer to an unseen one (Q3) (Sec. 1, p. 2).

## Method

### Setup

- Retro: 193 platformer games on Stable Retro (98 NES, 63 SNES, 24 Master System, 7 Game Boy, 1
  Atari 2600), hand-picked from what the collection script produced; 20 rollouts of 4,000 steps
  per game from a scripted random controller that idles 16 frames, then holds one action for 4
  (Sec. 2.2, p. 3, App. A.2, p. 11).
- Retro labels: right, left, crouch, jump (four classes, unbalanced). A cycle whose button has no
  mapping in a game is left unlabelled; that a mapped button has its named visual effect is not
  checked (Sec. 2.2, p. 3, App. A.2, p. 11).
- Retro frame pairs for the LAMs are non-consecutive and bracket the action's effect, with
  class-dependent spacing: 11 frames for jump, 7 for right and left, 4 for crouch. All main-text
  Retro numbers use this (App. A.3, pp. 11-12).
- P2P (Open Pixels2Play, 3D games): 291 sessions at 640×480, 999,720 frame pairs, 15 games,
  10 keys, multi-label, split 80/20; `w` is 42.76% of samples and the top three games 68%
  (Sec. 2.2, p. 3, App. A.4, pp. 12-13, Table 7).
- Probes: linear and MLP-d (d hidden layers). Pooled probes train on all games with an 80/20
  within-environment split; per-game probes train and test on one game (Sec. 2.3, pp. 3-4).
- Transfer split: 39 games drawn once and held out; one probe trained on 80% of the labelled
  samples of the other 154, scored on their remaining 20% (within) and on all labelled samples
  of the 39 (cross) (Sec. 2.3, p. 4, App. A.5, p. 13). LAM sample counts: 302,677 train, 75,669
  within, 101,942 cross (Table 8, p. 13).

### Architecture and sizes

- AdaWorld: released checkpoint; spatiotemporal Transformer encoder and spatial decoder, 16+16
  blocks, 1024 channels, 16 heads, ~500M parameters, β-VAE bottleneck, 32-d latent from 2 frames
  at 256×256 (Sec. 2.1, p. 3, Table 5, p. 11).
- Olaf-World: released `align` checkpoint; same depths, width and heads, causal temporal
  attention, 32-d latent; trained at 272×480, evaluated at 256×256 on Retro and 272×480 on P2P
  (Sec. 2.1, p. 3, Table 5, p. 11).
- VideoFlexTok: a video tokenizer (286.7M, 18 blocks) repurposed as a LAM. The latent frame
  aligned with the 4 action frames gives the first 32 or all 256 tokens × 6, continuous pre-FSQ
  values (192-d or 1536-d); it takes 17 frames. Retro only (Sec. 2.1, Sec. 2.2, p. 3, Table 5,
  p. 11). Which width each main-text number uses is not said; Table 1 and Table 15 show the
  Retro ones are 1536-d (p. 4, p. 19).

### Objective

- No model is trained; only probes and sparse autoencoders (SAEs) on frozen latents (Sec. 2.3,
  pp. 3-4).
- SAE: one linear+ReLU encoder layer, linear decoder, top-k mask, mean squared error
  reconstruction, input mean subtracted and added back; k = 1-64; 256 features for the LAMs,
  512 for the 192-d tokenizer latent (App. B.1, pp. 14-15).

### Training and compute

- Experiments ran on the Snellius supercomputer (Acknowledgments, p. 9).
- Probe optimiser and epochs for the main results: - not stated. Table 10's probes used Adam,
  50 epochs, depths 0 and 3 (p. 17).

### Design choices

- Null-transition control (both frames identical): checks that action accuracy comes from the
  transition (C1).
- Per-game probes, which cannot use game identity, beside pooled ones (C6).
- One probe scored on within and cross test sets, so weights, data and order are identical (C7).
- Class-dependent frame spacing, because a press takes different times to show; checked against a
  fixed 4-frame spacing (C9).
- Top-k SAEs to test whether action information is superposed, with game labels as a positive
  control (C4).

## Assumptions

- A1: the action label is the controller input (button or key) of the transition, taken from a
  small fixed set (4 classes on Retro, 10 keys on P2P) (Sec. 1, p. 2, Sec. 2.2, p. 3)
- A2: Retro data comes from a scripted random controller that idles 16 frames, then holds one
  action for 4, so each action's visual effect is isolated and strongly correlated with it
  (Sec. 2.2, p. 3, Sec. 6, p. 8)
- A3: what a representation holds about actions is what the probes used (linear and shallow MLPs
  on a frozen latent) can read from it (reader's inference, Sec. 2.3, p. 3)
- A4: the latents come from released pretrained checkpoints, used frozen: AdaWorld and Olaf-World
  (two closely related LAMs) and VideoFlexTok (Sec. 2.1, p. 3, App. A.1, p. 11)
- A5: the environments are video games: 2D retro platformers, and for P2P results 3D games
  (Sec. 2.2, p. 3, Sec. 6, p. 8)
- A6: the two Retro frames are spaced by the action label (11 frames jump, 7 right and left, 4
  crouch), which can itself cue a probe (Sec. 6, p. 8, App. A.3, p. 12)
- A7: held-out games are unseen by the probe, not necessarily by the encoder: AdaWorld's
  pretraining used 1000 Gym Retro ROMs ([[gao2025adaworld#A2]]), which may include some of the 193
  titles; the paper doesn't discuss this (reader's inference)

## Claims

- C1: On pairs with two identical frames, action accuracy sits at the majority baseline for every
  encoder and probe depth (29.3-30.7% on Retro) while game accuracy stays 98.7-99.2% (MLP-2);
  real latents beat it (linear: AdaWorld 45.1%, Olaf-World 48.7%, VideoFlexTok 65.6%), so the
  label is read from the transition [A1, A2, A3, A4, A5, A6] (Sec. 3, p. 4, Table 1, Table 2, p. 6)
- C2: The LAM latents are low-rank on Retro: 99% of variance needs 4 of 32 components for
  AdaWorld and 16 of 32 for Olaf-World (1 and 14 on null pairs), against 1218 of 1536 for
  VideoFlexTok (1180 on null pairs); the authors read them as state descriptors with a thin
  transition-dependent residual [A2, A4, A5, A6] (Sec. 3, p. 5, Table 1, p. 4)
- C3: No single raw coordinate separates the four Retro actions (best Fisher ratio 0.097
  AdaWorld, 0.132 Olaf-World, 0.401 VideoFlexTok); the LAMs' action class centroids are 0.22-0.43
  apart, less than two samples differing only in action (0.80 and 1.07) [A1, A2, A4, A5, A6]
  (Sec. 3, p. 5, Table 1, p. 4, Table 20, p. 22)
- C4: At fixed frame spacing, top-k SAEs make game identity coordinate-aligned but recover no comparably sparse action
  basis on Retro: linear action accuracy on the codes is flat in k for the LAMs and at most a
  fraction of a point above raw, the LAMs' linear-to-MLP gap stays open and action Fisher stays
  near zero (at most 0.071 on a LAM feature) [A1, A2, A3, A4, A5] (Sec. 3, p. 5, Fig. 2,
  App. B.2, p. 15, Table 10, p. 17, Table 11, p. 18)
- C5: Within seen environments, pooled probes decode actions well above the majority baseline
  (30.6-31.0%) and depth helps: Retro linear / MLP-1 / MLP-2 is 45.1 / 57.5 / 70.4% AdaWorld,
  48.7 / 64.5 / 73.9% Olaf-World, 65.6 / 82.1 / 82.2% VideoFlexTok; P2P exact match linear →
  MLP-2 is 26.0 → 56.8% AdaWorld and 43.9 → 63.9% Olaf-World. These probes can also use game
  identity (linear game accuracy 75.8-99.2%) [A1, A2, A3, A4, A5, A6] (Sec. 4, pp. 5-6, Table 2)
- C6: Per-game probes reach mean accuracy 0.48 / 0.59 (linear) and 0.70 / 0.76 (MLP-2) for
  AdaWorld / Olaf-World, and 0.84 at both for the 1536-d VideoFlexTok; per-game values range
  widely (AdaWorld linear 0.24-1.00) [A1, A2, A3, A4, A5, A6] (Sec. 4, p. 6, Table 12, p. 18)
- C7: On 39 games the probe never saw, the same probes drop: linear within → cross is 45.3 → 42.2% AdaWorld,
  49.5 → 45.0% Olaf-World, 66.5 → 53.2% VideoFlexTok; MLP-2 is 71.1 → 40.8, 74.5 → 41.3, 82.6 →
  50.9%. So depth adds accuracy inside training games and loses a few points outside them, for
  every encoder (cross majority baseline 29.4-29.5%) [A1, A2, A3, A4, A5, A6, A7] (Sec. 5, pp. 6-7,
  Table 3, Table 8, p. 13)
- C8: The MLP-2 transfer failure is spread over the held-out games: per-game mean / median is
  40.8 / 36.9% AdaWorld, 41.5 / 39.3% Olaf-World, 51.3 / 49.6% VideoFlexTok, range 23.4-96.4%;
  the probe beats a game's own majority class on 85% of them (LAMs) and 95% (VideoFlexTok)
  [A1, A2, A3, A4, A5, A6, A7] (Sec. 5, p. 7, Table 4, p. 8)
- C9: The drop also appears with a fixed 4-frame spacing for every action: MLP-2 change on
  held-out games is -23.90 points AdaWorld and -25.12 Olaf-World (per-action spacing: -29.81,
  -32.05; these fits precede Table 3's row-matching correction and differ from it by up to 1.1
  points), linear -2.03 and -1.68; the authors suggest spacing does not account for the gap
  [A1, A2, A3, A4, A5, A7] (Sec. 6, p. 8, App. A.3, p. 12, Table 6)
- C10: On Retro, changing the game moves a latent more than changing the action: the ratio of
  (same action, different game) to (different action, same game) distance is 1.18 AdaWorld, 1.34
  Olaf-World, 1.38 VideoFlexTok; on P2P it is 1.00 and 0.93, which the authors put down to a P2P
  action looking broadly the same in every game [A1, A2, A4, A5, A6] (Sec. 5, p. 7, Table 4, p. 8,
  Table 20, p. 22)
- C11: Olaf-World decodes better than AdaWorld on every probe experiment but has the higher
  Retro entanglement ratio and the larger MLP-2 transfer drop (-33.1 vs -30.3 points): better
  within-environment decodability does not guarantee better transfer [A1, A2, A3, A4, A5, A6, A7]
  (Sec. 6, p. 8, Table 3, p. 7, Table 4, p. 8)
- C12: VideoFlexTok, with no inverse-dynamics objective and no action supervision, decodes Retro
  actions better than either LAM at every probe depth; the authors report this as an observation,
  not an architectural result, since objective, latent width, input window and training corpus
  all differ, and note that a width-only control narrows the gap [A1, A2, A3, A4, A5, A6]
  (Sec. 6, p. 8, App. C.2, Table 2, p. 6)
- C13: Along VideoFlexTok's token prefix, game identity is already decoded at 98.6% from 8 tokens
  while action accuracy keeps rising with width: linear 43.7% (48-d), 48.1% (192-d), 65.6%
  (1536-d); MLP-2 67.8, 73.4, 82.4% [A1, A2, A3, A4, A5, A6] (App. C.2, p. 19, Table 15)
- C14: Colour, low-resolution reconstruction and optical flow decode from the latents better than
  from random input (MSE ratios 2.8-11.7 on Retro for all three encoders, 1.7-2.8 on P2P for the
  two LAMs): the latents keep substantial visual content [A4, A5] (App. D.4, p. 23, Table 21)

## Implementation notes

- Checkpoints: `Little-Podi/AdaWorld`, `YuxinJ/Olaf-World`, `EPFL-VILAB/videoflextok_d18_d28` on
  Hugging Face (source: App. A.1, p. 11)
- The collection agent is GenieRedux's `random_action_agent` (source: App. A.2, p. 11)
- VideoFlexTok jump windows are shifted 10 frames later than the other actions' windows, so they
  hold the jump's effect (source: App. A.3, pp. 11-12)
- The 39 held-out games are marked in the paper's game list (source: Table 9, pp. 13-14)
- A project page is linked from arXiv, https://sland0r.github.io/decodable-not-transferable/; it
  and any code were not read (source: assumption that it may hold probe settings)
- Not stated: main-probe optimiser, learning rate, epochs and hidden width; seeds; how frames of
  different consoles are resized to 256×256 (source: assumption after a full read)

## Limitations / open questions

- Authors: two closely related LAMs, video games only; robotics is untested (Sec. 6, p. 8)
- Authors: a Retro label such as jump need not give the same visual change in every game or state
  (Sec. 6, p. 8)
- Authors: the controls remove the transition (null pairs) but don't separate an action from its
  visual consequence, so a probe may read the visual change rather than an action code; the
  16-idle / 4-action design strengthens that correlation (Sec. 6, p. 8)
- Authors: class-dependent frame spacing can cue the probe; the fixed-spacing control also changes
  which frame pairs are compared, so it doesn't isolate spacing (Sec. 6, p. 8)
- Authors: the SAE results don't carry over to P2P in a way they trust, since `none` is one of the
  action classes (App. B.2, p. 15)
- Inconsistency: Table 2 gives VideoFlexTok MLP-2 as 82.2% (MLP-1 82.1%), Table 15's full-width
  row gives MLP-2 82.4, MLP-3 82.2 and MLP-1 81.9 (p. 6, p. 19)
- Inconsistency: Fig. 1's Q1 and Q2 linear bars (45, 50, 67) and Q2 MLP-2 bars (71, 74, 83) match
  Table 3's 154-game within column, not the all-games numbers of Table 1 and Table 2 (p. 2, p. 4,
  p. 6, p. 7)
- Inconsistency: App. B.2 says SAE action accuracy is never more than a fraction of a point above
  raw on all three encoders; Table 10 has VideoFlexTok linear 0.515 at k = 64 against raw 0.483
  (p. 15, p. 17)
- Table 10's probes differ from Table 2's (MLP-3, Adam, fixed spacing), so its raw rows (e.g.
  Olaf-World linear action 0.402) are not comparable with Table 2 (p. 17)
- Open question (reader): the tokenizer's lead depends on width. At 32 tokens (192-d) its pooled
  linear and MLP-2 accuracy (48.1, 73.4%) is about Olaf-World's (48.7, 73.9%), though it still
  leads at MLP-1 (71.8 vs 64.5%) and per game (linear 0.73 vs 0.59) (Table 2, p. 6, Table 12,
  p. 18, Table 15, p. 19)
- Open question (reader): how much of the MLP-2 drop is spacing? A fixed spacing shrinks it by
  about 6-7 points (Table 6, p. 12)
- Open question (reader): no error bars or repeated held-out splits are reported, and the 39 games
  were drawn once (App. A.5, p. 13)

## Related

- uses [[gao2025adaworld]]: probes its released checkpoint; where its [[gao2025adaworld#C3]]
  reports same-action clustering across Habitat, Minecraft and DMLab (UMAP), this paper reports
  Retro latents clustering by game, not action (Fig. 10, p. 23), on a different set of environments
- uses [[jiang2026olaf]]: probes its released `align` checkpoint; its cross-context alignment
  claims ([[jiang2026olaf#C2]], [[jiang2026olaf#C3]]) are on two viewpoints of one engine, while
  here the transfer drop across games is no smaller for it than for AdaWorld
- related [[schmidt2024actions]]: reports latent actions clustering by true action within most of the 16
  Procgen games ([[schmidt2024actions#C1]]); this paper's concern is whether one mapping holds across games
- related [[ye2025latent]]: claims codes of consistent motion meaning across embodiments
  ([[ye2025latent#C7]]), qualitative, in a robot setting this paper does not test
- related [[alain2017probes]]: the linear-probe method used here
- related [[hewitt2019control]]: probe capacity can inflate apparent encoding, as the MLP-2
  within/cross gap shows here; it argues for control tasks, which this paper doesn't run
- related (our setting, untested): our shmup experiment
  (`2026-11-25-adaworld-shmup-latents`, AdaWorld on 4 Atari fixed shooters) points the same way
  (within-game macro-F1 0.31, cross-game 0.11, chance about 0.17; verdict inconclusive, within-game
  F1 being below the plan's 0.40), but none of this paper's claims
  was tested by it; a pooled or deep probe score on games it has seen would overstate what a
  latent-action interface gives us on a new game

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

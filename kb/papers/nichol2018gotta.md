---
id: nichol2018gotta
title: "Gotta Learn Fast: A New Benchmark for Generalization in RL"
authors: [Alex Nichol, Vicki Pfau, Christopher Hesse, Oleg Klimov, John Schulman]
year: 2018
venue: arXiv preprint
url: https://arxiv.org/abs/1804.03720
arxiv: 1804.03720
doi:
pdf_sha256: fbd364947963bbc5d9e1799d0184e4b7469e97d7b06df5067ea30ca63ebdcda3
tags: [benchmark, sonic, genesis, gym-retro, train-test-split, few-shot, transfer, ppo, rainbow]
area: generalization
area2: rl-algorithms
status: read
read: 2026-12-19
---

# Gotta Learn Fast: A New Benchmark for Generalization in RL

## TL;DR

A Gym Retro benchmark on three Sonic games: 47 training and 11 test levels, 1M timesteps per test level. Joint
PPO pretraining then fine-tuning scores best (3128, averaged over the whole run), barely above Rainbow from
scratch (2749) and far below humans (7438).

## Problem

RL benchmarks such as the ALE evaluate on the environments trained on, and its games are too unlike each other for large transfer gains; a benchmark with a train/test split over similar tasks was missing (Sec. 1, p. 1, Sec. 2, p. 2).

## Method

### Setup

- Gym Retro (libretro emulators behind the Gym interface). 58 level-start save states from Sonic The Hedgehog, Sonic 2 and Sonic 3 & Knuckles; 11 test levels, one random act from each of 11 randomly chosen multi-act zones, so test levels mostly reuse training textures and objects with new layouts (Sec. 3.1-3.3, pp. 3-4).
- Observations are 320×224 RGB; actions are binary button vectors, with eight essential combinations. Frame skip 4 (a timestep is about 1/15 s), and with probability 0.25 an action is delayed one frame (sticky frame skip) (Sec. 3.4, Sec. 3.6-3.7, pp. 4-6).
- Reward: proportional to horizontal offset, 9000 at the level's end, plus a completion bonus from 1000 falling linearly to 0 at 4500 timesteps. Episodes end on completion, a lost life or 4500 timesteps; boss fights are left out (Sec. 3.5, Sec. 3.8, pp. 5-6).
- Metric: use the training set freely; play each test level separately for 1M timesteps; average episode reward per level, then over levels (Sec. 3.9, p. 6).

### Architecture and sizes

- PPO uses the Atari CNN of the PPO paper; Rainbow keeps its original architecture. No layer sizes are given (Sec. 4.2, p. 8, Sec. 4.4, p. 9).
- JERK is a scripted search that ignores observations and replays its best action sequences more often as time passes (Sec. 4.3, p. 9, Alg. 1, p. 14).

### Objective

- Standard PPO and Rainbow losses. Training uses a modified reward that pays only for new maximum x-position within the episode, so backtracking isn't punished; PPO rewards are also scaled by 0.005 (Sec. 4.2, pp. 8-9, Sec. 4.4, p. 9).

### Training and compute

- PPO from scratch: 1 worker, horizon 8192, 4 epochs, minibatch 8192, γ 0.99, λ 0.95, clip 0.2, entropy 0.001 (Sec. 4.4, p. 9).
- Joint PPO: 188 workers over the training levels with averaged gradients, hundreds of millions of timesteps, then fine-tuning per test level (Sec. 4.5, p. 10).
- Joint Rainbow: 32 GPUs, each a worker with its own replay buffer and 8 environments, batch 256 (Sec. 4.6, p. 11, Alg. 2, p. 15).
- Wall-clock time is not stated.

### Design choices

- A 1M-timestep test limit, chosen so transfer matters but modern RL can still progress (Sec. 3.9, p. 7).
- Sticky frame skip against trivial scripted solutions (Sec. 3.4, p. 4).
- Rainbow changes: V_max 200, replay 0.5M, no hyper-parameter schedules, seven actions (Sec. 4.2, p. 8).
- Max-x reward preprocessing (C7).

## Assumptions

- A1: The tasks are levels of three similar Sonic games with shared rules, and test levels mostly contain training-set textures and objects in new layouts (Sec. 3.2-3.3, pp. 3-4).
- A2: Reward is dense horizontal progress and boss fights are excluded (Sec. 3.5, Sec. 3.8, pp. 5-6).
- A3: Each test level gets 1M timesteps, evaluated separately with no information flowing between test levels (Sec. 3.9, p. 6).
- A4: Every episode restarts from the level's same save state, with only mild randomness from sticky frame skip (Sec. 3.4-3.5, pp. 4-5).

## Claims

- C1: Mean episode reward averaged over each test level's whole 1M-timestep run, then over levels: Joint PPO 3127.9 ± 116.9, Joint Rainbow 2969.2 ± 170.2, Rainbow 2748.6 ± 102.2, JERK 1904.0 ± 21.9, PPO 1488.8 ± 42.8. The separate Final Score columns give 3926.3 ± 78.1, 3704.2 ± 151.1, 3706.3 ± 192.7, 2306.8 ± 74.0 and 1755.1 ± 65.2 [A1, A2, A3, A4] (Sec. 3.9, Table 1, Table 2-6, p. 6, p. 8, pp. 17-19).
- C2: Humans, four subjects with two hours' practice on training levels and one hour per test level, average 7438.2 ± 624.2, far above every learned baseline [A1, A2, A3] (Sec. 4.1, p. 7, Table 1, p. 8).
- C3: Joint PPO pretraining on the training levels scores about twice as high on test levels as PPO from scratch, so useful information transfers [A1, A2, A3] (Sec. 4.5, p. 10).
- C4: The best transfer results are not much better than the best from-scratch results, and all are far from the 9000-10000 maximum [A1, A2, A3] (Sec. 5, p. 11).
- C5: After roughly 50M timesteps of joint PPO training, further gains on the training levels stop improving test performance, and zero-shot test score barely rises after the first few million [A1, A2, A3] (Sec. 4.5, Fig. 4, p. 10).
- C6: JERK, which ignores observations, scores above PPO from scratch, likely because of its perfect memory and tailored exploration [A1, A2, A3, A4] (Sec. 4.3, p. 9).
- C7: Rewarding only new maximum x-position gives a sizable performance boost (no numbers reported) [A1, A2] (Sec. 4.2, p. 9).
- C8: Although Rainbow beats PPO from scratch, Joint Rainbow does not beat Joint PPO [A1, A2, A3] (Sec. 4.6, p. 11, Table 1, p. 8).

## Implementation notes

- Training-set size is 47 levels, 58 minus the 11 test levels; Tables 8 and 9 list 47 (source: Table 8, p. 20).
- The eight essential actions are none, left, right, left+down, right+down, down, down+B and B; Rainbow and PPO drop the empty one (source: Sec. 3.7, p. 6).
- JERK: β 0.25, J_n 4, J_p 0.1, R_n 100, L_n 70 (source: Alg. 1, p. 14).

## Limitations / open questions

- Possible problems the authors list: a level may be solvable well under 1M timesteps without transfer; Sonic-specific tricks may beat general methods; exploration that works here may not generalise; memorisation may matter too much (Sec. 5, pp. 11-12).
- Three seeds for the test curves; Table 9's training scores use two runs, Table 8's three (Fig. 3, p. 8, Table 8, p. 20, Table 9, p. 21).
- The Final Score columns of the test tables are not defined in the text (Table 2-6, pp. 17-19).
- Reader's open question: the Joint PPO versus Joint Rainbow gap (159) is about the size of their spreads, so C8's ordering is weak.
- Reader's open question: the audio track, which the emulator produces, is not part of the observation; [[nadeem2021musical]] adds it.

## Related

- related [[cobbe2020procedural]]: another train/test-split benchmark for generalization, with procedurally generated levels instead of hand-made ones.
- related [[farebrother2020generalization]]: also measures transfer across game variants under fine-tuning.
- related [[nadeem2021musical]]: reruns a cut-down version of this setup with emulator audio and compares with its human and joint PPO figures.
- related (our setting): untested. Closest use for us: a small, fixed train/test level split with a per-level timestep budget and a human reference, for games run from pixels; the 188-worker and 32-GPU joint training is beyond our hardware.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

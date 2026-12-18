---
id: yang2026phase
title: "PHASE: History-Aware Perception for Memory-Dependent Robot Manipulation"
authors: [Zhiwei Yang, Qingda Hu, Wanruo Zhang, Bingqian Wu, Shanshuai Yuan, Hanwen Huang, Bobin Niu, Zihan Li, Moyang Liu, Ziwei He, Jieru Zhao, Wenchao Ding]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.24579
arxiv: 2612.24579
doi:
pdf_sha256: 283e3dd69eb0aefd36bce7e6ef9083ba406749abc4e83c8e04d439a4b417d3fc
tags: [robot-memory, vla, visual-history, frozen-encoder, imitation-learning, in-context-imitation]
area: memory
area2:
status: read
read: 2026-12-17
---

# PHASE: History-Aware Perception for Memory-Dependent Robot Manipulation

## TL;DR

Gives an imitation policy memory by caching one frozen-encoder token per past frame and adding what
the current frame retrieves to the policy's own visual tokens. It improves all five host policies on
a memory benchmark (X-VLA 12.8 → 58.2%) and a real arm (20.0 → 72.5%).

## Problem

In memory-dependent tasks the same view recurs and calls for different actions. Earlier memories
feed history to a planner, backbone or action head, often with extra labels or staged training, and
a trainable encoder over long histories is expensive (Sec. 1, p. 2, Sec. 2, p. 3).

## Method

### Setup

- Behaviour cloning of action chunks from image, instruction and proprioception; only the visual
  tokens are made to depend on the past (Sec. 3.1, pp. 3–4).

### Architecture and sizes

- A frozen encoder writes each sampled frame's global token (DINO CLS) into a cache; the history is
  every s-th frame plus the current one (s = 3), with rotary embeddings of the environment step,
  cleared at episode reset (Eq. 1, p. 4, Sec. 3.3, p. 4).
- The readout is added to the native tokens: broadcast (a one-layer causal transformer over the
  history, its output at the current frame added to all tokens) or cross-attention (each visual
  token queries the history); the output projection starts at zero (Eq. 2-4, p. 4).
- Five hosts: PHASE-VM (138.3M, own visuomotor policy), TurboVLA, X-VLA, QwenOFT, OpenWAM
  (Sec. 3.4, p. 4, App. A, p. 12). Added trainable parameters on X-VLA 2.8M, QwenOFT 6.7M,
  OpenWAM 7.1M (Table S1, p. 13).

### Objective

- The host's own loss (L1, ACT, flow or joint video-action denoising) on demonstrated actions; no
  auxiliary loss or label for the memory (Eq. 5, p. 4).

### Training and compute

- RMBench: 9 tasks trained jointly on 50 demonstrations each, 100 rollouts per task; PHASE-X-VLA
  50k updates at batch 64; per-host budgets 50k–150k updates or 30 epochs (Sec. 4.1, p. 5,
  Table S1, p. 13).
- Caching RMBench's 277k frames takes 15 minutes on one GPU and 0.85 GB (Sec. 3.3, p. 4).

### Design choices

- Residual on the tokens rather than appended tokens (C7).
- Cross-attention when PHASE is the only memory, broadcast with the host's visual anchors (C6).
- Frozen memory encoder, so the native encoder can be tuned or frozen independently (C9, C11).
- Stride 3 instead of every frame (C7); joint instead of staged training (C8).

## Assumptions

- A1: the policy is learned by imitating demonstrations, with actions predicted in chunks
  (Sec. 3.1, p. 3)
- A2: what must be remembered is visible in past frames; past actions are not stored
  (Sec. 3.2, p. 4, Sec. 5, p. 8)
- A3: the memory encoder is frozen, so history tokens are written once (Sec. 3.3, p. 4)
- A4: simulated results are on the RMBench and RoboTwin 2.0 bimanual tasks in clean or
  randomised scenes (Sec. 4.1, p. 5)
- A5: each configuration is one trained model, with no seed variance reported (reader's inference,
  Table 1, p. 6)
- A6: baselines are reported numbers, not reruns: the RMBench rivals come from RMBench, EventVLA,
  MemoryWAM or the original papers (X-VLA retrained with PHASE-X-VLA's recipe), and the RoboTwin
  X-VLA from the leaderboard (Table 1, p. 6, Table 2, p. 6, Table S4, p. 14)

## Claims

- C1: On RMBench the history readout raises every host over the same recipe without it: PHASE-VM
  14.8 → 55.8, TurboVLA 4.3 → 67.7, X-VLA 12.8 → 58.2, OpenWAM 26.0 → 61.6, and QwenOFT with visual
  anchors 73.1 → 77.1 [A1, A2, A4, A5] (Table 1, p. 6, Table S3, p. 13)
- C2: PHASE-QwenOFT's 77.1 is the best RMBench average among VLA policies without extra labels;
  methods with labels or video world models reach up to 96.0 [A4, A5, A6] (Table 1, p. 6, Sec. 4.2, p. 5)
- C3: The gain comes from the history: the same module reading only the current frame gets 13.7,
  against 12.8 without it and 58.2 with the history [A4, A5] (Fig. 3, p. 7, Table S2, p. 13)
- C4: In a closed-loop swap on Put Back Block, the policy returns the block to its own mat 20 of 20
  times with its own history, and with another episode's history goes to the donor's mat 14 times
  and places nowhere valid 6 times [A1, A2] (Sec. 4.4, p. 6, Fig. 3, p. 7, App. B, p. 14)
- C5: On the 50 RoboTwin 2.0 tasks PHASE raises X-VLA from 68.0 to 82.8 clean and 21.0 to 23.9
  randomised; 40 clean tasks improve, 23 by 10 points or more, 6 drop by at most 6
  [A1, A4, A5, A6] (Table 2, p. 6, Table S4, p. 14)
- C6: With history alone, cross-attention before the image–text encoder is best (58.2 against
  48.3–49.9); with three native visual anchors, broadcast before it is best (69.3); anchors alone
  get 59.0 [A4, A5] (Fig. 4, p. 7, Table S2, p. 13)
- C7: Adding the readout as a residual is at least as good as appending tokens (58.2 against 57.6
  cross-attention, 48.3 against 38.1 broadcast), and stride 3 beats stride 1 (58.2 against 53.8)
  [A4, A5] (Table S2, p. 13, App. B, p. 14)
- C8: At equal updates, joint training beats a staged memory/policy schedule: 49.9 against 32.3
  [A4, A5] (Sec. 4.4, p. 7, Table S2, p. 13)
- C9: Whether to freeze the native encoder depends on the host: freezing raises PHASE-X-VLA with
  anchors 69.3 → 73.4 and lowers PHASE-QwenOFT 77.1 → 73.9 [A3, A4, A5] (Table 1, p. 6)
- C10: On a real xArm7 (4 tasks, 50 demonstrations and 20 trials each) PHASE-X-VLA succeeds 72.5%,
  X-VLA 20.0%, MemoryVLA 43.8% [A1, A2, A5] (Fig. 5, p. 8, Sec. 4.7, p. 8)
- C11: With cached history a training step costs 21% more on PHASE-VM and 8% more on X-VLA, against
  orders of magnitude for a trainable encoder run online [A3] (Sec. 4.5, p. 7, Fig. 4, p. 7)
- C12: PHASE-X-VLA makes a 30-step chunk in 97 ms against 88 ms without the readout on an RTX 4090,
  unchanged from 1 s to 100 s into an episode (1,001 cached tokens, 5.9 MiB) [A3]
  (Sec. 4.5, pp. 7–8, Fig. 4, p. 7)
- C13: On 3 held-out LIBERO-Object tasks, one RGB demonstration raises an instruction-only X-VLA
  from 15.3 to 50.2, and to 66.9 reading history then demonstration; ICRT gets 44.4 and ICLR 70.9,
  both also reading demonstration actions and states [A1, A5] (Table 3, p. 8, Sec. 4.6, p. 8)

## Implementation notes

- Broadcast readout: width 768, 12 heads, MLP ratio 2, DINOv2 ViT-B/14 at 224×224; readout
  learning rate 1e-4 from the first update (source: App. A, p. 12).
- PHASE-X-VLA freezes the VLM and transformer core for the first 1k updates and reads history from
  the head camera (source: App. A, p. 12).
- The write-once cache holds one token per third frame; keys and values are appended as frames
  arrive (source: Sec. 3.3, p. 4).

## Limitations / open questions

- The memory holds past observations only; writing past actions is future work, expected to help
  counting tasks such as Press Button (Sec. 5, p. 8).
- The in-context imitation study is a first demonstration (Sec. 5, p. 8), and the sequential
  readout drops to 14.7 on one task where demonstration-only gets 89.3 (Table 3, p. 8).
- The RoboTwin X-VLA baseline is the leaderboard's number, not a rerun (Table S4, p. 14).
- The two sections give the online encoder's slowdown unclearly (92× and 213×) (Sec. 3.3, p. 4,
  Sec. 4.5, p. 7).
- Open question: would a write-once CLS cache serve an online RL agent, where no demonstrations
  show what to retrieve?

## Related

- related [[pleines2025memorygym]]: memory tasks for RL agents, where PHASE is tested only under
  imitation.
- related [[hansen2023pretraining]]: its C8 also finds that precomputed frozen features cut training
  time by an order of magnitude or more, here for a history cache (C11).
- related (our setting): a write-once cache of frozen-encoder tokens is cheap enough for a small
  GPU budget, but this is imitation, not reinforcement learning, and in shmups the current frame
  carries most of the state. Untested (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

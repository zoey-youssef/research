---
id: deng2024implicit
title: "From Explicit CoT to Implicit CoT: Learning to Internalize CoT Step by Step"
authors: [Yuntian Deng, Yejin Choi, Stuart Shieber]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2405.14838
arxiv: 2405.14838
doi:
pdf_sha256: 9a657a2eb8edcb72c400c7c8681be37ae63bb9e9fc3cb66038d5305bf6970103
tags: [implicit-cot, chain-of-thought, curriculum-learning, latent-reasoning, language-model, inference-latency]
area: memory
area2:
status: read
read: 2026-12-05
---

# From Explicit CoT to Implicit CoT: Learning to Internalize CoT Step by Step

## TL;DR

Stepwise Internalization removes chain-of-thought tokens a few at a time while finetuning, so the
model answers without them. GPT-2 Small reaches 0.99 on 9x9 multiplication (No CoT: 0.00); Mistral 7B
reaches 0.51 on GSM8K without CoT (explicit CoT: 0.68).

## Problem

Explicit chain-of-thought (CoT) buys accuracy with many generated tokens. Implicit CoT (reason in
hidden states, produce no steps at inference, but use steps as training supervision) had been done by
distilling a teacher's hidden states (ICoT-KD), which was more complex and weaker (Sec. 1-2, pp. 1-2).

## Method

- Train on input x, CoT tokens z_1..z_m and answer y: minimise -log P(y, z | x). Then remove (up to)
  s(t) CoT tokens from the front and keep finetuning, with linear schedule s(t) = floor(Δ t / T), T the
  optimiser steps per epoch and Δ the tokens removed per epoch; once s(t) exceeds m all are gone (Sec. 3,
  p. 3, Fig. 1).
- Optimiser state is reset whenever one more token is removed (Sec. 3, p. 3).
- Removal smoothing: remove s(t)+o tokens, o a non-negative integer with P(o) ∝ exp(-λ o) (Sec. 3, p. 4).
- At inference the model emits only the answer. There is no extra recurrence or feedback of hidden
  states: the computation is one ordinary transformer pass per answer token (reader's inference from
  Sec. 2-3).
- Data: K-by-K multiplication (digits reversed) for K = 4, 5, 7, 9 (808k train, 1k dev, 1k test;
  median CoT length 46, 74, 148, 246 tokens); GSM8K with ICoT-KD's augmented training data (378k,
  0.5k, 1.3k; median CoT 19-24) (Sec. 4.1, Table 1, p. 4).

## Assumptions

- A1: supervision with ground-truth reasoning steps is available in training (Sec. 2, p. 2)
- A2: the model is first fit with the full CoT, then finetuned through the removal schedule (Sec. 3, p. 3)
- A3: tasks are multi-digit multiplication or grade-school math word problems; others are untested
  (Sec. 1, p. 2)
- A4: pretrained language models (GPT-2, Phi-3 3.8B, Mistral 7B) are the starting point (Sec. 4.2, p. 5)
- A5: the hyperparameters of App. A: AdamW, λ = 4, effective batch 32, one H100, up to 200 epochs or
  24 hours (App. A, p. 12)
- A6: speed is examples per second at batch size 1 on an H100 (Sec. 4.3, p. 5)
- A7: the multiplication data are synthetic, with 808k training examples per task (Sec. 4.1, Table 1, p. 4)
- A8: both operands of a K-by-K multiplication have exactly K digits, with no lower-digit examples
  (footnote 1, p. 4)
- A9: multiplication digits are written in reversed order, CoT steps included (Sec. 2, p. 2)
- A10: multiplication is trained and tested at the same digit count (reader's inference, Table 1, p. 4)

## Claims

- C1: GPT-2 Small (117M) exact-match accuracy on 4x4 / 5x5 / 7x7 / 9x9 multiplication: Stepwise
  Internalization (ICoT-SI) 1.00 / 0.95 / 0.95 / 0.99; explicit CoT 1.00 on all four; No CoT
  0.29 / 0.01 / 0.00 / 0.00; the number of seeds is not stated, and 9x9 training can fail on one seed
  and succeed on another (C9) [A1, A2, A3, A4, A5, A7, A8, A9, A10] (Table 2, App. B, p. 5, p. 12)
- C2: ICoT-KD (numbers from its paper) gets 0.97 on 4x4 and 0.10 on 5x5, with relative speeds 0.67
  and 0.71; its speeds are not all measured on this paper's setup (recomputed relative to No CoT where
  its paper lacks them) [A1, A3, A4] (Table 2, Sec. 4.3, p. 5)
- C3: ICoT-SI runs at No-CoT speed (1.00-1.02 relative), while explicit CoT runs at 0.17 / 0.14 / 0.12
  / 0.09 of it on 4x4 to 9x9, so ICoT-SI is about 11 times faster than explicit CoT on 9x9 at similar
  accuracy [A1, A2, A3, A4, A5, A6, A7, A8, A9, A10] (Table 2, Sec. 5, pp. 5-7)
- C4: GSM8K accuracy, explicit CoT / No CoT / ICoT-SI: GPT-2 Small 0.41/0.13/0.30, GPT-2 Medium
  0.44/0.17/0.35, Phi-3 3.8B 0.74/0.28/0.31, Mistral 7B 0.68/0.38/0.51; ICoT-KD gets 0.20 and 0.22 on
  the two GPT-2s [A1, A2, A3, A4, A5] (Table 3, p. 5)
- C5: Finetuned Mistral 7B with ICoT-SI (0.51) beats 5-shot-prompted GPT-4 without CoT (0.44); the
  comparison is finetuned against prompted [A1, A2, A3, A4, A5] (Table 3, Sec. 5, pp. 5-6)
- C6: Implicit CoT still lags explicit CoT in accuracy on GSM8K (Mistral 0.51 against 0.68; Phi-3 0.31
  against 0.74) [A1, A2, A3, A4, A5] (Table 3, Sec. 5, pp. 5-7)
- C7: Partially internalised checkpoints trade accuracy for speed: on 11x11 with GPT-2 Small, where full
  internalisation fails (accuracy 0), a checkpoint exceeds 0.7 accuracy at about four times explicit
  CoT's speed [A1, A2, A3, A6, A7, A8, A9, A10] (Fig. 2a, Sec. 6.1, pp. 6-7)
- C8: On 7x7, removing the smoothing, the optimiser reset, or removing from the right instead of the
  left, or Δ = 16 instead of 8, each does worse than the full method and none recovers to solve the task
  after all tokens are removed [A1, A2, A3, A5, A7, A8, A9, A10] (Fig. 3, Sec. 6.2, pp. 7-8)
- C9: Even at the default Δ = 8 behind Table 2, two 9x9 runs differing only in seed diverge, one solving
  the task after full removal and one staying at zero; the paper calls such schedules aggressive
  [A2, A3, A5, A7, A8, A9, A10] (Fig. 4, App. B, Sec. 8, p. 9, p. 12)
- C10: Training cost grows with CoT length, because each removal needs finetuning and removing too
  fast prevents convergence [A2] (Sec. 8, p. 9)
- C11: GPT-2 Small has 12 layers, far fewer than the reasoning steps in the 9x9 CoT, yet is trained to
  solve it without them [A1, A2, A3, A5, A7, A8, A9, A10] (Sec. 8, p. 9)
- C12: Keeping the original position ids after removal trained more stably with similar performance (no
  stability numbers given); a
  binary-tree CoT format also performed similarly (0.95 on 9x9, fails 11x11) [A1, A2, A3, A7, A8, A9, A10] (App. C, p. 12)
- C13: Against published No-CoT results, CoT supervision beats scale on 5x5 multiplication: ICoT-SI with
  GPT-2 Small gets 0.95, MathGLM-100M 0.56 and MathGLM-2B 0.90; the setups differ, and the authors only
  say the supervision is the likely reason [A1, A3, A4, A7, A8, A9, A10] (Table 2, Sec. 5, Sec. 7, pp. 5-6, p. 8)

## Implementation notes

- Δ = 8 and learning rate 5e-5 for multiplication; GSM8K: GPT-2 Small/Medium lr 5e-5, Δ = 1; Phi-3 and
  Mistral lr 1e-5, Δ = 8, bfloat16, batch 16 with 2 accumulation steps (source: App. A, p. 12)
- GSM8K training keeps sequences of at most 150 tokens and removes all CoT once 39 or more tokens are
  scheduled for removal (source: App. A, p. 12)
- λ = 4 gives o = 0 with probability 0.98 (source: Sec. 6.2, Fig. 2b, pp. 6-8)
- Code, data and models: https://github.com/da03/Internalize_CoT_Step_by_Step, not read (source:
  Sec. 1, p. 2)
- Test-time sampling settings and the number of seeds behind Tables 2-3 are not stated (source:
  Sec. 4.3, p. 5)

## Limitations / open questions

- Only two task families; broader generality is "still under investigation" (Sec. 1, p. 2)
- Intermediate steps are no longer readable (Sec. 8, p. 9)
- The paper says the multiplication chain grows quadratically with the digit count in Sec. 4.1 (p. 4)
  and exponentially in Sec. 8 (p. 9); Table 1 (46, 74, 148, 246) fits quadratic (reader's check)
- The full-method 7x7 curve in Fig. 3 ends near 0.6 validation accuracy at its last point, while Table 2
  reports 0.95; the paper does not say whether they are the same run or training length (p. 5, p. 7)
- Open question: there is no test-time knob for more computation; the speed-accuracy trade-off comes
  from choosing among checkpoints trained with different amounts of internalised CoT (Sec. 6.1, p. 7).
- Open question: a fixed-size answer pass cannot scale with problem length, so how far this goes
  beyond the trained digit counts is untested (no length extrapolation is reported).
- Open question (game policy): constant per-action latency suits real time, but it needs a source of
  reasoning traces over game states.

## Related

- Sibling batch, not on main yet: Coconut (Hao et al. 2024), which replaces removed steps with
  continuous thought states in a similar staged curriculum
- Sibling batch, not on main yet: filler tokens (Pfau et al. 2024), cited here as an alternative to
  CoT tokens, and pause tokens (Goyal et al. 2023)

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: zhang2026kdaplus
title: "KDA+: Understanding and Mitigating Recurrent State Instability"
authors: [Xichong Zhang, Xixuan Hao, Zhichen Liu, Le Zhou, Zeyu Zhang, Boyu Chen, Mingfei Lu, Zehao Lin, Bo Tang, Yonggang Zhang, Linyun Liu, Feiyu Xiong, Jianlin Su, Zhiyu Li]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2611.34051
arxiv: 2611.34051
doi:
pdf_sha256: 9aa1658e91c9f29c3c419cb7c093dce5ad15ac8d83202d8594156fd15237855d
tags: [linear-attention, delta-rule, state-stability, long-context, training-instability]
area: memory
area2:
status: read
read: 2026-12-17
---

# KDA+: Understanding and Mitigating Recurrent State Instability

## TL;DR

Gated DeltaNet-2's channel-wise erase gate makes a non-normal erase matrix that can grow the
recurrent state exponentially, and its 64K-context training can hit NaN. KDA+ erases symmetrically,
adds a decay-scaled residual write, and bounds the state norm by O(√T).

## Problem

Delta-rule linear attention keeps history in a fixed-size matrix state. GDN-2 gives erasing and
writing separate channel-wise gates, but reads for erasure along b⊙k and modifies along k, and
suffers training failures at long context (Abstract, p. 1, Sec. 1, pp. 1–2).

## Method

### Setup

- A linear-attention head with key and query in R^dk (L2-normalised), value in R^dv and state
  S_t in R^(dk×dv) (Sec. 2.1, pp. 2–3).
- GDN-2: S_t = [I − k_t(b_t⊙k_t)ᵀ] D_t S_{t−1} + k_t(w_t⊙v_t)ᵀ, with diagonal decay D_t and
  sigmoid gates b_t (erase) and w_t (write) (Eq. 4, p. 3).

### Architecture and sizes

- KDA+: u_t = √b_t ⊙ k_t, z_t = w_t ⊙ v_t, r_t = √(1 − d_t²) ⊙ (k_t − u_t), and
  S_t = (I − u_t u_tᵀ) D_t S_{t−1} + (u_t + r_t) z_tᵀ (Eq. 11-14, pp. 5–6).
- Chunkwise parallel training keeps one unit lower-triangular C×C solve per chunk (Sec. 4.3, p. 7).
- Models: 20 layers, hidden 2,304, FFN 6,208, 16 heads of dk = dv = 128; all linear-attention
  (1.60B) or hybrid, three linear then one full-attention layer, five times (1.55B)
  (Sec. 5.1.3, p. 8).

### Objective

- Next-token prediction over all non-padding tokens (Sec. 5.1.1, p. 8).

### Training and compute

- ProLong data repacked into 64K sequences, about 82.78B tokens, one epoch: 39,473 steps, batch 32,
  AdamW (0.9, 0.95), weight decay 0.1, clip 1.0, lr warmed up linearly over 500 steps and then
  constant at 3e-4, BF16 with activation recomputation, 16 H800 GPUs per run; init seed 42, data
  seed 2026 (Sec. 5.1, p. 8).
- Wall-clock time: not stated.

### Design choices

- Symmetric erasure (√b on both key factors) instead of GDN-2's one-sided gate: non-expansive
  transitions (C4).
- A residual write, because symmetric erasure also suppresses the write as b → 0 (C9).
- Scaling the residual by √(1 − d²): needed for the O(√T) bound (C5, C6, C9).

## Assumptions

- A1: keys are L2-normalised and every erase and write gate entry is in [0, 1] (Sec. 2.1, p. 3,
  Sec. 2.2, p. 3, Sec. 4.1, p. 5)
- A2: the state starts at zero and every value has ‖v_t‖ ≤ V (Sec. 4.2, p. 6)
- A3: statements about the state norm are about the recurrence itself, not its finite-precision or
  chunkwise implementation (reader's inference, Sec. 4.2, p. 6)
- A4: GDN-2 failures are observed in language-model training at 64K sequences with BF16 mixed
  precision, on 1.6B models with ProLong or ChatQA2 data (Sec. 3.2, p. 4, App. B.1, p. 16)
- A5: benchmark comparisons are one run per method and architecture (one seed pair), at 1.6B
  parameters (Sec. 5.1.3, p. 8)

## Claims

- C1: One GDN-2 erasure A = I − k(b⊙k)ᵀ with ‖k‖ = 1 and dk ≥ 2 has spectral norm above 1 unless
  b⊙k is collinear with k, so it can raise state energy without any write; GDN's and KDA's scalar
  gate keeps it at 1 [A1] (Thm. 3.1, p. 4, App. A.1, p. 15)
- C2: Some sequence of admissible GDN-2 keys and gates grows ‖S_t‖ without bound after one write,
  even with decay below 1: the construction with d = 0.99 multiplies it by λ^(1/2) per token,
  λ ≈ 1.0775 [A1, A3] (Sec. 3.1, p. 4, App. A.2, pp. 15–16)
- C3: GDN-2 reaches NaN loss in 3 of 8 pretraining and 4 of 8 post-training runs (recurrent 1/4 and
  1/4, hybrid 2/4 and 3/4), and in 0 of 5 post-training runs started from a successful
  pretraining [A4] (Table 1, p. 5, Sec. 3.2, p. 4)
- C4: KDA+'s erase operator has norm at most 1, so ‖A D‖ ≤ max d ≤ 1 and the state cannot grow
  without new writes [A1, A3] (Prop. 4.1, p. 6)
- C5: With the decay-regulated residual, ‖S_T‖_F ≤ √(3T/2)·V for every T, without decay having
  to stay below 1 [A1, A2, A3] (Prop. 4.2, p. 7, App. C.2, p. 18)
- C6: Without the √(1 − d²) factor the transitions stay non-expansive but no O(√T) bound with a
  gate-independent constant holds [A1, A3] (App. C.3, p. 18)
- C7: A completed GDN-2 run can still hold huge states: the largest entry reaches 3.157e36 in one
  finished pretraining, near FP32's 3.403e38, with no sign in the loss [A4]
  (Table 4, App. B.3, p. 17, Sec. 3.2, p. 5)
- C8: In the replayed failure (NaN at step 2,058) GDN-2's state overflows at token 52,736, keeps
  growing after writes are zeroed while GDN and KDA decay, and its effective rank falls to about 1;
  in one layer and head, 89.58% of transitions have norm above 1, maximum 1.135 [A4]
  (Fig. 2, p. 5, App. B.2, pp. 16–17, Fig. 5, p. 17)
- C9: Ablation, recurrent model: without the residual write, nine-task accuracy falls 50.39 → 49.43
  and NIAH mean 25.43 → 22.22; without decay regulation they fall to 49.18 and 13.53 [A5]
  (Fig. 4, p. 11, Sec. 5.2, p. 10)
- C10: Recurrent setting, average RULER at 32K/64K/128K: KDA+ 17.35/16.34/11.62, KDA
  16.51/14.55/9.96, β-Guard 16.29/15.27/10.82, D-Clip 17.34/11.94/7.02, GDN-2 15.85/12.95/4.82
  [A5] (Table 3, p. 10)
- C11: Hybrid setting, average RULER at 32K/64K/128K: KDA+ 31.72/18.69/8.78, β-Guard
  27.40/19.13/10.52, D-Clip 30.37/18.65/8.85, GDN-2 25.39/15.50/8.57, KDA 24.31/14.49/8.20, so
  KDA+ is best only at 32K [A5] (Table 3, p. 10)
- C12: Nine-task zero-shot average: recurrent KDA+ 50.39, tying GDN-2 (KDA 49.02); hybrid 50.53
  against GDN-2 49.91 and KDA 50.36 [A5] (Table 2, p. 9)
- C13: WikiText perplexity: in the recurrent setting KDA+ (7.801–7.759 over 8K–64K) beats GDN-2,
  D-Clip and β-Guard but not KDA (7.697–7.677); in the hybrid setting KDA+ is slightly worse than
  GDN-2, D-Clip and KDA [A5] (Table 2, p. 9)
- C14: KDA+ trains stably at long context [A1, A4, A5] (Abstract, p. 1, Sec. 7, p. 11)
- C15: KDA+ keeps chunkwise parallel training: one unit lower-triangular C×C solve per chunk, with
  extra matrix products for the residual write, and cost linear in sequence length for fixed chunk
  and head sizes [] (Abstract, p. 1, Sec. 4.3, pp. 7–8)

## Implementation notes

- Decay is exponential with softplus-constrained rates and the gates are sigmoid projections, as in
  GDN-2; u_t and r_t are not re-normalised (source: Sec. 4.1, p. 6).
- The chunk's residual contribution J·Z does not depend on the incoming state and enters the same
  triangular solve (source: Sec. 4.3, p. 7, Eq. 19-24).
- The baselines D-Clip (cap decay at 1/‖A‖) and β-Guard (shrink the gate's spread) are the other
  two stabilisers compared (source: Sec. 5.1.2, p. 8).
- State accumulation in FP32 with states saved across chunks in BF16 (source: App. B.2, p. 17).

## Limitations / open questions

- No failure counts or state magnitudes are reported for KDA+ (or D-Clip, β-Guard), so C14 rests
  on the bounds and on the reported runs completing (reader's observation, Table 1, p. 5,
  Table 4, p. 17).
- Table 1's Hybrid seed-2 post-training failure is a repeat run; the first run with those seeds
  completed (App. B.1, p. 16).
- In the recurrent setting KDA+ is well behind GDN-2 on LAMBADA perplexity (9.333 against 7.856)
  (Table 2, p. 9).
- Open question: with one seed per method, are the 0.1–1.6 point accuracy gaps more than noise?

## Related

- related [[pascanu2013difficulty]]: exploding gradients from products of per-step Jacobians; here
  the product is of per-token state transitions.
- related [[hochreiter1997long]]: an additive recurrent state whose growth gates must control.
- related (our setting): none concrete; it would matter only if we replaced the LSTM core with
  delta-rule linear attention (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

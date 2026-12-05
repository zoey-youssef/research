---
id: dehghani2019universal
title: Universal Transformers
authors: [Mostafa Dehghani, Stephan Gouws, Oriol Vinyals, Jakob Uszkoreit, Łukasz Kaiser]
year: 2019
venue: ICLR 2019
url: https://arxiv.org/abs/1807.03819
arxiv: 1807.03819
doi:
pdf_sha256: d4b8c752b7ad28b6df67bab764ba6744c575ffe8e2f09879c750b05c7daf3e90
tags: [transformer, recurrent-depth, weight-tying, adaptive-computation-time, latent-reasoning, algorithmic-tasks]
area: memory
area2:
status: read
read: 2026-12-05
---

# Universal Transformers

## TL;DR

Applies one shared self-attention plus transition block recurrently over depth, optionally halting
each position with ACT. Beats a fixed-depth Transformer on bAbI, agreement, LAMBADA and most algorithmic and
execution tasks (ties on Addition execution), and by 0.9 BLEU on WMT14 En-De.

## Problem

The Transformer's fixed stack of distinct layers lacks the recurrent inductive bias of RNNs, and
generalises poorly to inputs longer than those seen in training (e.g. copying strings); its number of
sequential computation steps does not grow with the input (Sec. 1, pp. 1-2, App. B, p. 13).

## Method

- Encoder state `H^t` (one d-vector per position) is revised for T steps by the same block:
  `A^t = LN(H^{t-1}+P^t + MHSA(H^{t-1}+P^t))`, `H^t = LN(A^t + Transition(A^t))` (Eq. 4-5, p. 3).
  Weights are tied across positions and steps; recurrence is over depth, not over time (Sec. 2.1, pp. 2-3).
- `P^t` is a fixed sinusoidal (position, step) embedding added at every step (Eq. 6-7, p. 3).
- Transition: a position-wise two-layer ReLU network or a separable convolution, by task (p. 3).
- Decoder: same recurrent block with cross-attention to the final encoder state; autoregressive,
  teacher-forced in training, one symbol sampled or argmaxed at a time (p. 4).
- Dynamic halting: per-position Adaptive Computation Time (Graves 2016). A sigmoid unit on the state
  gives a halting probability; a position stops once the sum passes a threshold, and its state is then
  copied forward until all halt or a maximum step count (Sec. 2.2, pp. 4-5; App. C, p. 14).
- With a fixed T it is a Transformer with weights tied across layers (Sec. 4, p. 9).
- Nothing is sampled between recurrent steps: the intermediate "thinking" is entirely in the
  per-position hidden vectors (reader's summary of Sec. 2.1).

## Assumptions

- A1: the number of recurrent steps can be chosen as a function of the input length, with sufficient
  memory (App. B, p. 13, Sec. 4, p. 9)
- A2: finite precision, for the argument that the fixed-depth Transformer is not universal (App. B, p. 13)
- A3: supervised sequence-to-sequence or next-token training on the task's targets (reader's
  inference, Sec. 3)
- A4: bAbI inputs are one embedding per fact, built with a learned multiplicative positional mask, and
  results are the best of 10 initialisations by validation (Sec. 3.1, p. 5)
- A5: algorithmic tasks use decimal-digit strings, training length 40 and test length 400; the UTs
  (the paper says this of UTs only) are trained with randomised position offsets (Sec. 3.4, pp. 7-8)
- A6: the LTE datasets use the mix generation strategy, memorisation length at most 55, program tasks
  nesting 2 and length 5 (Sec. 3.5, Table 5-6, p. 8)
- A7: WMT14 En-De with the Vaswani et al. 2017 setup, 8 P100 GPUs, base models with equal parameter
  counts (Sec. 3.6, Table 7, pp. 8-9)

## Claims

- C1: Given sufficient memory and a step count that depends on input length, the UT is computationally
  universal; a Transformer, whose sequential depth is constant, is not (argued, not formally proved:
  a Neural GPU is obtained by making attention the identity, the transition a convolution and T the
  input length) [A1, A2] (Sec. 4, App. B, p. 9, p. 13)
- C2: bAbI 10K, best of 10 seeds: average error (failed tasks of 20, failure = over 5% error)
  train-single Transformer 15.2 (10), UT 0.23 (0), UT with halting 0.21 (0); train-joint 22.1 (12),
  0.47 (0), 0.29 (0) [A3, A4] (Table 1, Sec. 3.1, p. 5)
- C3: bAbI 1K, same protocol: train-single Transformer 21.8 (5), UT 5.31 (5), UT with halting 4.55 (3);
  train-joint 26.8 (14), 8.50 (8), 7.78 (5) [A3, A4] (Table 1, p. 5)
- C4: With halting, mean ponder time rises with the supporting facts a bAbI task needs: 2.3±0.8 (one),
  3.1±1.1 (two), 3.8±2.2 (three) [A3, A4] (Sec. 3.1, p. 6)
- C5: Subject-verb agreement, total accuracy: Transformer 0.962, UT 0.992, UT with ACT 0.992, equal to
  the best prior 0.992; with 5 attractors ACT reaches 0.907 against a best prior 0.880, and its margin
  grows from 2 to 5 attractors (+0.002, +0.009, +0.016, +0.027; -0.008 at 1) [A3] (Table 2, Sec. 3.2, pp. 6-7)
- C6: LAMBADA language modelling, test perplexity (accuracy): Transformer 7321 (0.0), LSTM 5174 (0.0),
  UT 6 fixed steps 319 (0.17), UT with halting 142 (0.19) [A3] (Table 3, p. 7)
- C7: LAMBADA reading comprehension, test accuracy: Transformer 0.3988, LSTM 0.2007, UT 6 steps 0.5216,
  UT with halting 0.5625, best prior 0.5569; on the control set UT 6 steps (0.4801) beats halting
  (0.4603) [A3] (Table 3, p. 7)
- C8: The halting model averaged 8.2±2.1 steps, yet fixed 8- and 9-step UTs (test perplexity 202 and
  239) beat the 6-step one but not the halting model (142); the authors suggest halting regularises
  [A3] (Table 3, Sec. 3.3, p. 7)
- C9: Trained on length 40 and tested on 400 without curriculum, char / sequence accuracy: Copy LSTM
  0.45/0.09, Transformer 0.53/0.03, UT 0.91/0.35; Reverse 0.66/0.11, 0.13/0.06, 0.96/0.46; Addition
  0.08/0.0, 0.07/0.0, 0.34/0.02. A Neural GPU gets 1.0 on all, but with a special curriculum [A3, A5]
  (Table 4, Sec. 3.4, pp. 7-8)
- C10: LTE memorisation (Copy, Double, Reverse): UT scores 1.0 char and sequence accuracy on all three,
  without curriculum; the Transformer's sequence accuracy is 0.63, 0.55, 0.26 [A3, A6] (Table 5, p. 8)
- C11: LTE program evaluation, sequence accuracy: Program LSTM 0.12, Transformer 0.29, UT 0.63; Control
  0.21, 0.66, 1.0; Addition 0.11, 1.0, 1.0 (UT only ties the Transformer on Addition) [A3, A6]
  (Table 6, p. 8)
- C12: WMT14 En-De BLEU: UT base (fully-connected transition, no ACT) 28.9, Transformer base 28.0,
  Weighted Transformer 28.4, UT small 26.8 [A3, A7] (Table 7, Sec. 3.6, pp. 8-9)
- C13: Dynamic halting marginally degraded machine translation results (no number given) [A3, A7]
  (Sec. 1, p. 2)

## Implementation notes

- Halting loop: `p = sigmoid(dense(state, 1))`; a position halts when its cumulative probability
  exceeds the threshold; the remainder weights its last update; the output state is the accumulated
  interpolation of transformed states (source: App. C, p. 14)
- The halting threshold and maximum step count are hyper-parameters given no values, and the paper never
  mentions a ponder-cost penalty (source: App. C, p. 14)
- Model sizes, step counts outside LAMBADA (6, 8, 9) and optimiser settings are not stated (source:
  Table 3, Sec. 3, p. 7)
- bAbI attention figures show 4 heads and 4 steps (source: App. F, pp. 18-20)

## Limitations / open questions

- A standard Transformer overfits bAbI at every size tried, so that baseline is weak there (footnote 2,
  p. 5)
- Table 1 is the best of 10 seeds; seed averages are much worse (0.73, 1.12, 6.34, 11.21 for 10K
  single, 10K joint, 1K single, 1K joint, against 0.21, 0.29, 4.55, 7.78) (App. E, p. 17)
- Ambiguity: App. E is headed "Best seed run for each task (out of 10 runs)" and its averages equal
  Table 1's halting row, so the best seed may have been picked per task and the train-joint numbers may
  not come from one model (App. E, p. 17)
- Algorithmic length generalisation is far from perfect: Addition sequence accuracy 0.02 (Table 4, p. 8)
- The prose says copied states are used after a position halts, while the Listing 2 code feeds the
  transformed state to the next step and keeps the weighted state separately (Sec. 2.2, App. C, p. 5,
  p. 14)
- Open question: no experiment varies the step count at test time independently of training, so extra
  test-time compute is not measured; App. B only says weight sharing makes it possible (p. 13).
- Open question: how the model is backpropagated through many steps (memory cost, truncation) is not
  discussed; reader's inference that it is full backpropagation through all steps.
- Open question (game policy): per-position halting gives input-dependent latency; a real-time policy
  would need the maximum step count to fit its frame budget.

## Related

- extends [[vaswani2017attention]]: ties one Transformer block across depth and adds per-position halting
- related [[bulatov2022recurrent]]: recurrence over sequence segments through memory tokens, not over depth
- Sibling batch, not on main yet: recurrent-depth latent reasoning (Geiping et al. 2025) and continuous
  thought (Coconut, Hao et al. 2024)

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

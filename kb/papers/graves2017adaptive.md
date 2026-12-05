---
id: graves2017adaptive
title: Adaptive Computation Time for Recurrent Neural Networks
authors: [Alex Graves]
year: 2017
venue: arXiv preprint
url: https://arxiv.org/abs/1603.08983
arxiv: 1603.08983
doi:
pdf_sha256: 34e793f2e1908c510b4fbe24afcf418978fa87d11396d0e24e132da0f7042e82
tags: [adaptive-computation, pondering, halting, recurrent-networks, lstm, latent-reasoning]
area: memory
area2:
status: read
read: 2026-12-05
---

# Adaptive Computation Time for Recurrent Neural Networks

## TL;DR

ACT lets an RNN learn how many internal updates to run per input, using a sigmoid halting unit and a
probability-weighted mean of the intermediate states and outputs. It helps greatly on synthetic
parity, logic and addition, less on sorting, and little on Wikipedia character prediction.

## Problem

The computation an RNN spends on an input is fixed by its architecture and sequence length, so the
experimenter has to choose it in advance (Sec. 1, pp. 1-2). The paper wants the network to choose it
per input, differentiably and without sampling noise.

## Method

- Version read: v6 (21 Feb 2017), the arXiv preprint first posted in March 2016.
- At input step t the same cell is applied N(t) times, each step's state fed to the next; the input
  is repeated with a binary flag marking the first update. No token or output is sampled between
  updates: the thinking is entirely in the hidden state (Eq. 3-4, p. 3).
- A sigmoid halting unit reads each intermediate state (Eq. 5). N(t) is the first n whose summed
  halting values reach 1 − ε (ε = 0.01); the last step gets the remainder R(t) = 1 − the earlier
  sum (Eq. 6-8, p. 3).
- The state passed to the next input step and the output are both the means of the intermediates
  weighted by these halting probabilities (Eq. 9, p. 3; Fig. 2, p. 4).
- Loss is the task loss plus τ times the ponder cost Σ_t (N(t) + R(t)) (Eq. 10-12, p. 5). N(t) is
  treated as constant in the gradient, so only the remainder is minimised (Sec. 2.2, pp. 5-6), and
  training is ordinary backpropagation through time (p. 6).
- Safeguards: a positive initial halting bias and a cap M on N(t) (Eq. 13, p. 5).
- A stochastic variant (sample the halting step) is rejected to avoid noisy gradients (pp. 2-3).

## Assumptions

- A1: The network is recurrent, with the same transition, output and halting weights shared by all
  intermediate updates (Sec. 2, p. 3).
- A2: States and outputs are approximately linear, so a weighted mean of them is meaningful
  (Sec. 2, pp. 3-4).
- A3: Training is supervised, with discrete targets and cross-entropy loss (Sec. 3, p. 6).
- A4: The time penalty τ is chosen by a logarithmic grid search per task, 20 networks per value
  (Sec. 3, p. 7).
- A5: The synthetic tasks pack sequential work into one input vector, so that extra internal steps
  are needed to unpack it; sorting is the exception (Sec. 3.4, p. 12).
- A6: Training and test difficulty come from the same distribution (reader's inference, Sec. 3, p. 6).

## Claims

- C1: The halting distribution makes ACT deterministic and differentiable, adding no sampling noise
  to the gradients [A1] (Abstract, Sec. 2, p. 3).
- C2: Without a limit or cost on computation the network will tend to ponder each input as long as
  it can; the ponder cost counters this [A1] (Sec. 2.1, p. 5).
- C3: When halting probabilities are defined as a stochastic stopping distribution and the expected
  (not total) ponder time is penalised, networks learn to cheat: they pay a low penalty while
  inflating the magnitude of the late states so these still dominate [A1, A2] (footnote 1, p. 5).
- C4: Behaviour is quite sensitive to τ, and no obvious way to choose it is given [A1, A4]
  (Sec. 2.1, p. 5, Sec. 4, p. 17).
- C5: On parity of 64-element vectors, an RNN of 128 tanh units without ACT averages almost 40%
  error (chance 50%), while low-τ ACT networks reach a few percent [A3, A4, A5, A6] (Sec. 3.1,
  Fig. 4, pp. 7-8).
- C6: On parity, networks with intermediate τ ponder roughly linearly longer as the number of bits
  grows; without ACT or with high τ, ponder stays flat and error rises sharply with difficulty. Even
  the best networks' error rises somewhat with difficulty, and some low-τ ones ponder sharply more
  past about 32 bits [A4, A5, A6] (Sec. 3.1, Fig. 6, pp. 8-9).
- C7: On the logic task an LSTM of 128 cells reaches about 0.2 sequence error without ACT and
  virtually zero with ACT for all τ ≤ 0.01 [A3, A4, A5, A6] (Sec. 3.2, Fig. 8, pp. 9-10).
- C8: On addition (512-cell LSTM, M = 20) ACT networks solve the task for every τ in the grid, while
  the networks without ACT average above 0.4 sequence error [A3, A4, A5, A6] (Sec. 3.3, Fig. 12,
  Fig. 13, p. 12).
- C9: On addition, ponder time grows roughly linearly with the number of digits, with slope near 1
  for the highest-τ networks [A4, A5, A6] (Sec. 3.3, Fig. 14, pp. 12-13).
- C10: On sorting 2-15 numbers presented one per step, ACT cuts sequence error from around 12% to
  around 6% at the best τ, but the best networks use roughly 9 times the computation [A3, A4, A6]
  (Sec. 3.4, Fig. 17, Fig. 18, pp. 13-14).
- C11: Sorting networks ponder far more at one step near the end of the input sequence than
  elsewhere, with a higher spike for longer sequences [A3, A6] (Sec. 3.4, Fig. 20, p. 13, p. 15).
- C12: On Wikipedia byte prediction (1500-cell LSTM), error is similar with and without ACT and
  across τ, with mean ponder between 1 and about 1.5, though ACT learning curves suggest somewhat
  better data efficiency; errors are measured on the training set [A3, A4] (Sec. 3.5, Fig. 21,
  Fig. 22, pp. 15-16).
- C13: Character models with ACT consistently ponder longer at spaces and at boundary characters
  such as commas and full stops [A3] (Sec. 3.5, Fig. 23, pp. 15-16).
- C14: ACT does not add computation on unpredictable stretches such as ID numbers, where loss and
  entropy are high [A3] (Sec. 3.5, Fig. 24, pp. 16-17).

## Implementation notes

- Adam, learning rate 1e-4, Hogwild asynchronous training with 16 threads; initial halting bias 1;
  ε = 0.01; no early stopping (source: Sec. 3, pp. 6-7).
- 1M iterations (per thread) on synthetic tasks, 10K on Wikipedia (source: Sec. 3, pp. 6-7).
- τ grid i × 10^-j, i in 1-10, j in 1-4 (j in 1-3 for Wikipedia); M = 100 except addition's 20
  (source: Sec. 3, p. 7; Sec. 3.3, p. 12).
- Batch sizes: parity 128, logic 16, addition 32, sort 16 (source: Sec. 3.1-3.4, p. 7, p. 9, pp. 12-13).
- Wikipedia: 500-byte training sequences, state reset at each (source: Sec. 3.5, p. 15). Its batch
  size is not stated.
- In batched or real-time use, per-example N(t) means masking halted examples, and M bounds the
  worst-case latency per step (source: assumption).

## Limitations / open questions

- Sensitivity to τ; the paper asks for an automatic trade-off (Sec. 4, p. 17).
- The ponder cost is discontinuous where N(t) changes; the gradient ignores this (Sec. 2.2, p. 5).
- The text says parity error is below 5% "for penalties of 0.03 and below", but Fig. 4 shows about
  0.2 at τ = 0.03 and values near or under 0.05 only from about 0.003 down; probably a typo for
  0.003 (reader's observation, Sec. 3.1, Fig. 4, pp. 7-8).
- All results are on one recurrent cell per task; no transformer or RL experiment.
- Open question: nothing tests extrapolation beyond the training difficulty range.
- Open question (for a real-time game policy): learned halting spends compute unevenly across
  steps, so a frame deadline is set by M, not by the mean ponder; can τ or M be tuned to a budget?

## Related

- uses [[hochreiter1997long]]: LSTM is the cell in every task but parity (Sec. 3, p. 6).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

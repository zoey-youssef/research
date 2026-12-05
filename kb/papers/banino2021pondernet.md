---
id: banino2021pondernet
title: "PonderNet: Learning to Ponder"
authors: [Andrea Banino, Jan Balaguer, Charles Blundell]
year: 2021
venue: ICML 2021 AutoML workshop
url: https://arxiv.org/abs/2107.05407
arxiv: 2107.05407
doi:
pdf_sha256: 2562cc63cb06bcf474e98102ef2116df097df35d207ee6e4846b217694fc2dfb
tags: [adaptive-computation, pondering, halting, extrapolation, universal-transformer, latent-reasoning]
area: memory
area2: generalization
status: read
read: 2026-12-05
---

# PonderNet: Learning to Ponder

## TL;DR

PonderNet recasts ACT's halting as a probabilistic stop decision per step, trains on the expected
loss over stop times plus a KL to a geometric prior, and samples the stop at test time. It beats ACT
on parity, including extrapolation, and matches or beats baselines on bAbI and paired inference.

## Problem

Graves's ACT (see [[graves2017adaptive]]) is, the authors say, unstable, sensitive to its cost
weight, and gets a biased gradient for the computation cost; REINFORCE-based alternatives have high
variance (Sec. 1, pp. 1-2).

## Method

- A step function maps (input x, state h_n) to (prediction y_n, next state h_{n+1}, halt
  probability λ_n) and is applied up to N times; it may be an MLP, LSTM or transformer. The state
  carried between steps is latent; nothing is sampled into it (Sec. 2.2, p. 2).
- λ_n is the probability of halting at step n given no earlier halt, so the unconditional
  probability is p_n = λ_n Π_{j<n}(1 − λ_j) (Eq. 1-2, p. 3).
- Leftover mass at the cap is renormalised or given to step N. In training, N is the first step
  whose cumulative halting probability passes 1 − ε (ε = 0.05); at test, N is a constant or
  unlimited (Sec. 2.3, p. 3).
- Loss = Σ_n p_n · task loss(y, y_n) + β · KL(p_n ‖ geometric prior with parameter λ_p, truncated at
  N) (Eq. 3, p. 4).
- At test time the stop is sampled from Bernoulli(λ_n) at each step and that step's prediction is
  returned (Sec. 2.5, p. 4).

## Assumptions

- A1: Supervised learning of a function from inputs to targets (Sec. 2.1, p. 2).
- A2: Every step emits a prediction that can be scored against the target (Eq. 3, Sec. 2.4, pp. 3-4).
- A3: The halting prior is geometric with a chosen λ_p (Sec. 2.4, p. 4).
- A4: A maximum number of steps is acceptable in training (Sec. 2.3, p. 3).
- A5: Parity results use a 128-unit tanh RNN on the parity task of ACT (Sec. 3.1, App. B.1, p. 4,
  p. 10).
- A6: bAbI and paired-associative results use Universal-Transformer-style architectures, with
  hyperparameter search over the ranges listed (App. C, App. D, pp. 11-14).

## Claims

- C1: PonderNet is fully differentiable with low-variance, unbiased gradients, unlike REINFORCE
  (variance) and ACT (bias; the authors say its cost gradient only reaches the last step) [A1, A2]
  (Sec. 1, p. 2).
- C2: On parity interpolation PonderNet is more accurate than ACT with fewer ponder steps (read off
  the chart: about 0.97 vs 0.96 accuracy, 2.7 vs 3.1 steps; 10 seeds) [A5] (Sec. 3.1, Fig. 1a,
  pp. 4-5).
- C3: PonderNet uses less total training computation than ACT and reaches a higher score; an RNN
  without adaptive compute does not solve the task [A5] (Fig. 1c, Sec. 3.1, pp. 4-5).
- C4: PonderNet's median parity accuracy is at chance only at λ_p = 0.9 (prior mean about 1 step),
  though some seeds fail at other values; at λ_p = 0.1 (prior mean 10) it settles at roughly 3 steps
  [A3, A5] (Sec. 3.1, Fig. 2b, Fig. 2c, pp. 4-5).
- C5: ACT solves parity only for a few values of τ, with large variance across seeds; the authors
  call PonderNet's λ_p robust and easier to interpret than τ [A3, A5] (Fig. 2a, pp. 4-5).
- C6: Trained on 96-element parity vectors with 1-48 nonzero entries and tested with 49-96,
  PonderNet is near-perfect (chart: about 0.9) while ACT stays at chance; PonderNet raises its mean
  steps to about 5, almost twice its interpolation value [A3, A5] (Sec. 3.1, Fig. 1b, pp. 5-6).
- C7: On joint 10k bAbI, transformer+PonderNet solves 20/20 tasks with 0.15 ± 0.9 average error,
  against 0.29 ± 1.4 (20 tasks) for the Universal Transformer, 3.8 ± 0.6 (18) for DNC and 4.2 ± 0.2
  (17) for Memory Networks [A6] (Table 1, p. 6).
- C8: To solve the 20 bAbI tasks PonderNet takes 1658 steps and the Universal Transformer with ACT
  10161 [A6] (Sec. 3.2, p. 6).
- C9: On paired associative inference (A-C trials) PonderNet reaches 97.86 (3.78) over 3 seeds,
  near MEMO's 98.26 (0.67) and above the Universal Transformer's 85.60 [A6] (Table 2, pp. 6-7).
- C10: Chaining several PonderNet modules makes the training computation grow exponentially with
  their number (the loss must condition on each module's halting step), while ACT modules chain
  linearly [A2] (App. A.2, p. 10).
- C11: For sequences, the authors suggest pondering over the whole sequence at once rather than
  per item [] (App. A.1, p. 9).

## Implementation notes

- Parity: Adam 3e-4, batch 128, N = 20 for both methods, β = 0.01; 10 λ_p values in (0, 1], 19 τ
  values in [2e-4, 2e-2] plus 0 (source: App. B.1, pp. 10-11).
- bAbI: 'universal_transformer_small' settings, Adam 3e-4, embedding 128, 8 heads, N = 10,
  β = 0.01, batch 128, 2e4 epochs of 100 updates (source: App. C, Table 3, pp. 11-12).
- PAI: ponder steps are the number of encoder layers applied, with the decoder applied the same
  number of times; the step function sees the input only through its state (source: App. D.2,
  pp. 13-14).
- PAI: Adam, polynomial weight decay, max learning rate 3e-4, one epoch linear warm-up, batch 128;
  λ_p in (0, 0.5], N in [7, 10] (source: App. D.2, Table 6, p. 14).
- For a deterministic real-time policy one would stop at a λ threshold or fixed step count instead
  of sampling the stop; the paper tests neither (source: assumption).

## Limitations / open questions

- Chaining modules is exponentially costly in training (App. A.2, p. 10).
- The claim that ACT's cost gradient reaches only the last step (Sec. 1, p. 2) disagrees with Eq. 14
  of [[graves2017adaptive]] (p. 5), where ∂P/∂h is −1 for every step before the last and 0 at the
  last (reader's observation).
- Section 2.3 defines the training N by cumulative halting probability, while App. B.1 and Table 3
  give fixed N values (reader's observation, p. 3, p. 11, p. 12).
- The "almost perfect" extrapolation of Sec. 3.1 reads as about 0.9 in Fig. 1b, and Fig. 2b shows
  seeds at chance for several λ_p besides 0.9, which qualifies the robustness claim (reader's
  observation, pp. 5-6).
- Table 1's error is "over 5 seeds"; App. C.1 says over the best 5 hyperparameter settings
  (reader's observation, p. 6, p. 11).
- bAbI and PAI baselines are numbers taken from other papers (App. C.1, App. D.3, p. 11, p. 15).
- Open question: extrapolation is shown only on parity.

## Related

- extends [[graves2017adaptive]]: new halting distribution, loss and test-time sampling for ACT.
- uses [[vaswani2017attention]]: the attention in the bAbI and PAI step function (Table 3, p. 12).
- The Universal Transformer (Dehghani et al. 2018), its bAbI and PAI baseline, is not on main yet.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

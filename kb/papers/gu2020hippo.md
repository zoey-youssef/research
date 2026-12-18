---
id: gu2020hippo
title: "HiPPO: Recurrent Memory with Optimal Polynomial Projections"
authors: [Albert Gu, Tri Dao, Stefano Ermon, Atri Rudra, Christopher Ré]
year: 2020
venue: NeurIPS 2020
url: https://arxiv.org/abs/2008.07669
arxiv: 2008.07669
doi:
pdf_sha256: c207f881aa09c2b81e32bd7d882185b75b6e0cb206f45e2d10a15813aabd1827
tags: [hippo, recurrent-memory, orthogonal-polynomials, long-range-dependencies, linear-recurrence]
area: memory
area2:
status: read
read: 2026-12-17
---

# HiPPO: Recurrent Memory with Optimal Polynomial Projections

## TL;DR

Casts memory as online projection of a signal's history onto polynomials under a time-weighting
measure, giving linear recurrences for the coefficients. The new LegS measure weights all history
uniformly, needs no timescale setting, and reaches 98.3% on permuted MNIST.

## Problem

A recurrent model has to summarise a growing history in bounded storage, updated online. RNNs
forget (vanishing gradients), and earlier remedies need priors on sequence length or timescale and
mostly lack guarantees on how far back they capture dependencies (Sec. 1, p. 1).

## Method

### Setup

- Input: a function f(t), or a sequence read as samples of it; at every t keep N coefficients of
  the best degree-below-N polynomial approximation of f on [0, t] under a measure over the past
  (Sec. 2.1, Sec. 2.2, pp. 2–3).

### Architecture and sizes

- Coefficients in the orthogonal-polynomial basis of the measure obey dc/dt = A(t)c + B(t)f, which
  is discretised into c_{k+1} = A_k c_k + B_k f_k (Sec. 2.2, Sec. 2.4, pp. 3–5).
- LegT (uniform on the last θ steps) is the Legendre Memory Unit's update, LagT decays the past
  exponentially (Thm. 1, pp. 4–5). LegS is uniform on [0, t]: c_{k+1} = (I − A/k) c_k + B f_k / k,
  with A_nk = √(2n+1)√(2k+1) below the diagonal, n+1 on it, 0 above, B_n = √(2n+1)
  (Thm. 2, pp. 5–6).
- With N = 1, discretised LagT with an input-dependent step size is a gated RNN, the GRU cell being
  a special case (Sec. 2.5, p. 5).
- In the RNN, a learned linear map turns the hidden state h (size d) into one number f_t fed to
  hippo, and a gated update reads [c_{t−1}, x_t]; N = d (Fig. 6, Eq. 31, p. 41).

### Objective

- The projection minimises the L2 error under the measure at each t (Sec. 2.2, p. 3); no learning
  is involved in A and B. The networks around it train with cross-entropy, or MSE for
  Mackey-Glass (App. F.1, p. 40, App. F.7, p. 45).

### Training and compute

- Adam at 0.001 unless stated, PyTorch 1.5 on an Nvidia P100 (App. F.1, p. 41).
- Permuted MNIST: hidden size 512, 50 epochs, batch 100, 3 seeds (App. F.2, p. 42). Character
  Trajectories: 2858 series of length up to 182, 256 units, 100 epochs (App. F.4, p. 43).

### Design choices

- Scaled measure (LegS) instead of a sliding window: no window length or step size to set (C2,
  C6, C7).
- The derived A and B rather than random matrices (C9).
- Bilinear discretisation for LegS: forward and backward Euler are less accurate (Fig. 4,
  pp. 21–22).

## Assumptions

- A1: the history is summarised by its best polynomial approximation of degree below N in L2 under
  the chosen measure; the input to hippo is a scalar signal (Sec. 2.2, p. 3)
- A2: the input is read as samples of an underlying continuous function, and the measure is
  uniform over the whole history (LegS) (Sec. 2.4, p. 5, Sec. 3, p. 5)
- A3: the input function is differentiable, L-Lipschitz or with bounded k-th derivative, for the
  error rates (Prop. 6, p. 6)
- A4: the state size N is held constant as the length grows (Prop. 7, p. 37)
- A5: results are from simple RNNs on the paper's sequence tasks (permuted MNIST, copying, Character
  Trajectories, IMDB, Mackey-Glass, synthetic white noise), with no reinforcement-learning or
  large-scale task (reader's inference, Sec. 4, pp. 7–9)

## Claims

- C1: The LegT instance reproduces the LMU update from first principles; it also shows the LMU
  approximates f(t−θ), no longer available, from the current coefficients [A1]
  (Sec. 2.3, p. 5, App. D.1, p. 28)
- C2: LegS is timescale-equivariant: dilating the input dilates the coefficients and does not
  change them, and the discrete recurrence does not depend on the step size [A1, A2]
  (Prop. 3, p. 6, App. B.3, p. 21)
- C3: Each LegS step costs O(N) under any generalised bilinear discretisation, instead of the
  O(N²) of a general matrix [A2] (Prop. 4, p. 6, App. E.2, p. 36)
- C4: The gradient of the LegS coefficients at time t1 with respect to the input at an earlier time
  has norm Θ(1/t1) [A2, A4]
  (Prop. 5, p. 6, App. E.3, p. 37)
- C5: LegS projection error is O(tL/√N) for an L-Lipschitz input and O(t^k N^(−k+1/2)) with
  bounded order-k derivatives [A1, A2, A3] (Prop. 6, p. 6)
- C6: Permuted MNIST validation accuracy (3 seeds): LegS 98.34, LagT 98.15 at Δt=1.0 (96.44 at 0.1,
  90.71 at 0.01), LegT 98.0 at θ=200 and 91.75 at θ=20, LMU 97.08, expRNN 94.67, GRU 93.04, LSTM
  92.54, MGU 89.37, RNN 52.98; test accuracy 98.3 for LegS against literature values up to 97.58
  recurrent and 98.13 non-recurrent (TrellisNet) [A5] (Table 4, p. 42, Table 5, p. 43)
- C7: Character Trajectories at unseen timescales: LegS gets 88.8 (100→200 Hz), 90.1 (200→100 Hz),
  94.5 and 94.9 (missing values, up and down), against best baselines of 44.7 (NCDE), 64.6 (GRU),
  63.9 and 69.7 (NCDE); without shift all methods reach at least 95 [A2, A5] (Table 2, p. 9, p. 8)
- C8: Reconstructing a 10^6-step white-noise signal with 256 units: MSE 0.02 (LegS), 0.05 (LMU),
  0.25 (LSTM), at 470,000, 41,000 and 35,000 elements per second on one CPU core [A2, A5]
  (Table 3, p. 9, App. F.5, p. 44)
- C9: With random A and B in the same architecture, permuted MNIST drops to 69.93 (LegS 98.34)
  [A5] (Table 4, p. 42)
- C10: On the copying task (length 200) LegS solves almost perfectly and fastest; LegT depends
  strongly on θ (20 or 2000 instead of 200 slows convergence drastically); RNN and LSTM stay near
  the guessing loss [A5] (Fig. 7, p. 44, App. F.3, p. 43)
- C11: IMDB test accuracy: HiPPO variants 87.4–88.0 (LegS 87.8) but 82.9 for HiPPO-Rand with random
  matrices, LSTM 87.3, LMU 87.7, expRNN 84.3, RNN 67.4, so on par with the LSTM on a task not
  centred on memory [A5] (Table 6, p. 45)
- C12: Mackey-Glass, 15 steps ahead, 4-layer stacks: test NRMSE 0.04752 for LegS, 0.06862 for the
  LSTM+LMU hybrid, 0.09722 LMU, 0.10123 LSTM [A5] (Fig. 8, p. 46, App. F.7, p. 45)
- C13: With N = 1, discretised LagT with an adaptively chosen step size is a gated RNN, the GRU
  update cell being a special case [] (Abstract, p. 1, Sec. 2.5, p. 5)

## Implementation notes

- Each LegS step is a triangular solve written as cumulative sums and products over N (source:
  App. E.2, pp. 36–37); the authors used C++ with a PyTorch binding (source: Sec. 4.3, p. 9).
- A gradient norm of Θ(1/t1) means polynomial decay, not exponential (reader's gloss) (source:
  Prop. 5, p. 6).
- A_nk and B_n for LegS in the orthonormal basis (source: Thm. 2, p. 6).
- LegT and the Fourier and Chebyshev variants drop or reconstruct f(t−θ) from the coefficients
  (source: App. D.1, p. 27, App. D.4, pp. 32–33, App. D.5, p. 35).
- Code: github.com/HazyResearch/hippo-code (source: Sec. 1, p. 2; not read).

## Limitations / open questions

- The sliding-window measures (LegT, the LMU) need the timescale θ; a θ slightly below the
  sequence length gives huge error near the start (Fig. 9, p. 47, App. F.8, p. 46).
- Efficiency for other measures is only conjectured (App. A.1.2, p. 16).
- The abstract's "25-40%" margin on trajectory classification is smaller than the 100→200 Hz gap in
  Table 2 (88.8 against 44.7) (Abstract, p. 1, Table 2, p. 9).
- Open question (reader): LegS weights all history equally, so each new input counts as 1/t of the
  memory. In a long game episode, is recent detail then too diluted for control without a second,
  short-window memory?

## Related

- related [[gu2022efficiently]]: S4 builds its state matrix from HiPPO; its C16 reports that a random
  matrix of the same form does clearly worse, as C9 does here for the RNN.
- related [[hochreiter1997long]]: the gated RNN baseline; Sec. 2.5 derives gating as the N = 1 case (C13).
- related [[chung2014empirical]]: the GRU, a special case of the adaptive-step LagT update (C13).
- related [[pascanu2013difficulty]]: the vanishing-gradient problem that C4 bounds for LegS.
- related (our setting): a fixed, weight-free linear memory that could be a cumulative-sum GPU
  kernel and sit beside or replace the LSTM core of our PPO agents; LegS spreads over the whole
  history, so recent input may be diluted in long episodes; no connection to the graphics work.
  Untested (reader's inference); the paper runs no reinforcement learning and names it as future
  work (Sec. 5, p. 10).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

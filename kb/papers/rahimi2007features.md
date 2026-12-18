---
id: rahimi2007features
title: Random Features for Large-Scale Kernel Machines
authors: [Ali Rahimi, Benjamin Recht]
year: 2007
venue: NIPS 2007
url: https://proceedings.neurips.cc/paper/2007/hash/013a006f03dbc5392effeb8f18fda755-Abstract.html
arxiv:
doi:
pdf_sha256: c29d8a08451da883afaf5f4bb6e052e7554889407ae79b2cd50f6757527a0971
tags: [kernel-methods, random-features, fourier-features, monte-carlo, large-scale-learning]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Random Features for Large-Scale Kernel Machines

## TL;DR

Replaces a kernel method by a random low-dimensional feature map whose dot products approximate the
kernel, then trains a plain linear model on it. Gives random Fourier and random binning features,
uniform error bounds for both, and competitive error and speed on five large datasets.

## Problem

A kernel method measures similarity between pairs of inputs through a kernel function, which costs
memory and time that grow badly with the number of training examples (Sec. 1, p. 1). Predicting with
a trained kernel machine also costs O(Nd) for N examples of dimension d (Sec. 1, p. 2). Linear
models are fast but only draw straight boundaries. The paper builds, for a chosen kernel k, a map z
from R^d to a modest number of dimensions with z(x)'z(y) close to k(x, y), so that a linear model on
z(x) imitates the kernel machine and predicts in O(D + d) (Eq. 1, p. 1, p. 2). Unlike factorising
the kernel matrix, the map does not depend on the data (Sec. 1, p. 1).

## Method

### Setup

- Input: a positive definite shift-invariant kernel k(x, y) = k(x − y), one that depends only on the
  difference of the two inputs (Sec. 3, p. 2, Alg. 1, p. 4).
- Key tool: Bochner's theorem, a continuous such kernel is positive definite exactly when it is the
  Fourier transform of a non-negative measure; properly scaled, that measure is a probability
  distribution p(ω) over frequencies (Thm. 1, p. 2, Sec. 3, p. 3).

### Architecture and sizes

- Random Fourier features: draw D frequencies ω_1..ω_D from p, and output the cosines and sines of
  ω_j'x scaled by 1/√D, a 2D-dimensional vector (Alg. 1, p. 4). One feature √2·cos(ω'x + b) with b
  uniform on [0, 2π] also has the right expectation (Sec. 3, p. 3).
- Kernels and their p(ω): Gaussian exp(−‖Δ‖²/2) with a Gaussian p; Laplacian exp(−‖Δ‖₁) with a
  product of Cauchy densities; a Cauchy kernel with p ∝ exp(−‖ω‖₁) (Fig. 1, p. 3).
- Random binning features: lay a grid of random pitch δ and random shift over the input, encode the
  bin an input falls in as an indicator vector (hashed, unoccupied bins dropped), and concatenate P
  independent grids scaled by √(1/P). Two points share a bin with probability k(x, y) (Sec. 4,
  p. 4, p. 5, Alg. 2, p. 5).
- Binning needs a kernel that factorises over coordinates, each factor a mixture of "hat" kernels
  max(0, 1 − |Δ|/δ), with pitch density p(δ) = δ·k''(δ) (Sec. 4, p. 4, Lemma 1, p. 7).
- Sizes used: D from 50 to 5000, P from 10 to 350 (Table 1, p. 6).

### Objective

- Ridge regression on the features (least squares with an L2 penalty λ), used for both regression
  and classification (Sec. 5, p. 5, p. 6).

### Training and compute

- Five datasets of 6,500 to 4,900,000 instances with 21 to 127 input dimensions (Table 1, p. 6).
  Times are reported per method; the hardware is not stated.

### Design choices

- Averaging many independent random features lowers the variance of the kernel estimate (C1, C4).
- Frequencies are drawn from the kernel's own Fourier transform, which makes each feature pair an
  unbiased estimate (Eq. 2, p. 3).
- Two maps with different strengths: smooth Fourier features for interpolation, binning for tasks
  where locality matters (C9).

## Assumptions

- A1: The kernel is continuous, positive definite, shift-invariant and scaled so that its Fourier
  transform is a probability distribution (Sec. 3, p. 2, p. 3, Thm. 1).
- A2: The inputs lie in a compact set M of finite diameter (Sec. 3, p. 3, Sec. 4, p. 5).
- A3: The frequencies (or grid pitches and shifts) are drawn independently from the stated
  distributions (Alg. 1, p. 4, Alg. 2, p. 5).
- A4: σ_p·diam(M)/ε ≥ 1 and diam(M) ≥ 1, where σ_p² = E[ω'ω] must be finite (App. A, p. 8, Sec. 3,
  p. 3).
- A5: The kernel is a product over coordinates of one-dimensional kernels, each with p(δ) = δ·k''(δ)
  a probability distribution on δ ≥ 0, which rules out the Gaussian kernel (Sec. 4, p. 4, p. 5).
- A6: α·diam(M) ≥ 1, where α = E[1/δ], and the kernel is Lipschitz in the L1 norm with constant L_k
  (Sec. 4, p. 5, App. A, p. 8).
- A7: The task is supervised regression or classification fitted by ridge regression on the features
  (Sec. 5, p. 5).

## Claims

- C1: For Algorithm 1's cos/sin features and one fixed pair of points, D random Fourier features
  miss the kernel value by ε or more with probability at most 2·exp(−Dε²/2) [A1, A3] (Sec. 3, p. 3).
- C2: For Algorithm 1's cos/sin features, over all pairs of points in M at once, the probability
  that the Fourier approximation errs by ε or more is at most
  2^8·(σ_p·diam(M)/ε)²·exp(−Dε²/(4(d+2))) [A1, A2, A3, A4] (Sec. 3, p. 3).
- C3: For Algorithm 1's cos/sin features, D of order (d/ε²)·log(σ_p·diam(M)/ε) features suffice for
  uniform error at most ε with any constant probability [A1, A2, A3, A4] (Sec. 3, p. 3).
- C4: For random binning with P grids, the estimate at a fixed pair of points converges to k(x, y)
  exponentially fast in P [A3, A5] (Sec. 4, p. 5).
- C5: Over all pairs in M, binning errs by at most ε with probability at least
  1 − 36·d·P·α·diam(M)·exp(−(Pε²/8 + ln(ε/L_k))/(d+1)); for the Laplacian kernel α = 1 and
  L_k = 1 [A2, A3, A5, A6] (Sec. 4, p. 5).
- C6: Evaluating a trained model on these features takes O(D + d) operations and storage, against
  O(Nd) for a kernel machine that is not very sparse [] (Sec. 1, p. 2).
- C7: Fourier features with ridge regression (test error, train time) get CPU 3.6% in 20 s,
  Census 5% in 36 s, Adult 14.9% in 9 s, Forest Cover 11.6% in 71 min, KDDCUP99 7.3% in 1.5 min.
  The Core Vector Machine gets 5.5% in 51 s, 8.8% in 7.5 min, 14.8% in 73 min, 2.3% in 7.5 h and
  6.2% (18% after shuffling) in 1.4 s (20 s) [A7] (Table 1, p. 6).
- C8: Binning features get CPU 5.3% in 3 min, Census 7.5% in 19 min, Adult 15.3% in 1.5 min, Forest
  Cover 2.2% in 25 min, KDDCUP99 7.3% in 35 min. The "exact SVM" column, from several solvers, is
  11% in 31 s, 9% in 13 min, 15.1% in 7 min, 2.2% in 44 h and 8.3% (SVM on a sample) in under 1 s
  [A7] (Table 1, p. 6).
- C9: Fourier features do better on tasks that rest largely on interpolation; binning does better on
  memorisation tasks (those where a standard SVM needs many support vectors), most clearly on Forest
  Cover [A7] (Sec. 5, p. 6).
- C10: On Forest Cover with binning, doubling the training set cuts test error by up to 40%, error
  falls quickly as P grows and training time grows slowly with P [A7] (Fig. 3, p. 6).

## Implementation notes

- The variables are ridge regression weights w, solved on the feature matrix Z as
  min ‖Z'w − y‖² + λ‖w‖²; λ is not reported (source: Sec. 5, p. 6).
- Kernel bandwidth: the listed kernels have unit width; for a non-isotropic kernel the data may
  be whitened first (source: Fig. 1, p. 3); rescaling the data for another width is an addition here
  (source: assumption).
- For the Gaussian kernel exp(−γ‖x − y‖²), σ_p² = 2dγ (source: Sec. 3, p. 3).
- For the Laplacian kernel the binning pitch is Gamma distributed, δ·exp(−δ) (source: Sec. 4,
  p. 4).
- The bandwidth and λ used for Table 1 would have to be tuned by the reimplementer (source:
  assumption).

## Limitations / open questions

- Binning does not apply to the Gaussian kernel (Sec. 4, p. 4).
- Fourier features are weak on Forest Cover (11.6% error against 2.2 to 2.3%) (Table 1, p. 6).
- The abstract says the features beat state-of-the-art kernel machines, but in Table 1 the Core
  Vector Machine has lower error on Adult (14.8% against 14.9%) and KDDCUP99 (6.2% against 7.3%),
  and is faster on KDDCUP99 (Abstract, p. 1, Table 1, p. 6).
- Times come from different programs with no hardware named; the KDDCUP99 footnote says that
  dataset is solvable from a sample of 50 examples (Sec. 5, p. 5).
- The introduction states D = O(d·ε⁻²·log(1/ε²)), while Claim 1 states Ω((d/ε²)·log(σ_p·diam(M)/ε))
  (Sec. 1, p. 2, Sec. 3, p. 3).
- Reader's observation: in Fig. 1 the listed Cauchy pair is not normalised: exp(−‖ω‖₁) integrates
  to 2 per coordinate and the kernel ∏ 2/(1+Δ²) equals 2^d at Δ = 0 (Fig. 1, p. 3).
- Reader's observation: Alg. 1 writes the Fourier transform with the one-dimensional constant 1/(2π)
  (Alg. 1, p. 4).
- Open question: how tight are the constants in C2, and is the single-cosine form with a random
  phase better or worse than the cosine and sine pair of Alg. 1? The paper does not compare them.

## Related

- related [[li2018hyperband]]: its [[li2018hyperband#C8]] uses random-features kernel classification as a tuning benchmark,
  with the number of features as the resource Hyperband allocates.
- related [[katharopoulos2020transformers]]: its linear attention ([[katharopoulos2020transformers#C7]]) needs an explicit feature map for
  its similarity; this paper builds approximate ones, but only for shift-invariant kernels, which
  the softmax (exponential dot-product) similarity is not.
- related (our setting): untested; a fixed random feature map is a cheap, training-free baseline
  for small non-pixel state vectors with a linear head on a small GPU budget. No demonstrated link
  to game agents from pixels, PPO, long-horizon memory or splat graphics; the paper only tests
  supervised regression and classification.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

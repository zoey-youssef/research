---
id: halko2011structure
title: "Finding Structure with Randomness: Probabilistic Algorithms for Constructing Approximate Matrix Decompositions"
authors: [Nathan Halko, Per-Gunnar Martinsson, Joel A. Tropp]
year: 2011
venue: SIAM Review 53(2) 2011, survey article
url: https://arxiv.org/abs/0909.4061
arxiv: 0909.4061
doi: 10.1137/090771806
pdf_sha256: d5d99d95b3d9657de6413f4c26d635238103ef9cf1a28ff1b7fde531cf11f6be
tags: [randomized-linear-algebra, low-rank-approximation, svd, random-projection, compression]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-17
---

# Finding Structure with Randomness: Probabilistic Algorithms for Constructing Approximate Matrix Decompositions

<!-- Read as arXiv 0909.4061v2. Page numbers here are that PDF's pages 1-74, not the printed pages
217-288 of SIAM Review 53(2). -->

## TL;DR

Survey with new analysis: multiply a matrix by a few random vectors to find the subspace that holds
most of its action, then factor the much smaller matrix restricted to that subspace. With a little
oversampling, the error is provably close to the best possible low-rank error.

## Problem

Many tasks need a low-rank approximation A ≈ BC of a large matrix: a partial SVD (singular value
decomposition, the standard split into ranked directions), PCA, least squares (Sec. 1.1, pp. 2-3).
The best rank-j approximation has spectral-norm error σ_{j+1}, the (j+1)th singular value (Eq. 3.1,
p. 19). Classical methods assume fast random access and many passes, which is poor for huge,
out-of-core or parallel settings (Sec. 1, p. 2, Sec. 3.3, p. 20).

## Method

### Setup

- Input: an m × n matrix A and either a target rank k with oversampling p, or an error tolerance ε
  (Sec. 1.3.1, pp. 4-5).
- Output: a matrix Q with orthonormal columns such that A ≈ QQ*A, then standard factorizations
  (Sec. 1.2, pp. 3-4). ‖·‖ is the spectral (largest singular value) norm, ‖·‖F the Frobenius norm
  (Sec. 3.1, p. 17).

### Architecture and sizes

- Stage A, range finder (Alg. 4.1, p. 22): draw an n × ℓ Gaussian matrix Ω with ℓ = k + p, form
  Y = AΩ, orthonormalise Y to get Q.
- Stage B (Alg. 5.1, p. 29): form B = Q*A (small, ℓ × n), take its SVD B = ŨΣV*, set U = QŨ.
- Variants: adaptive rank by error estimates (Alg. 4.2, p. 25), power iteration Y = (A A*)^q AΩ with
  re-orthonormalisation between products (Algs. 4.3 and 4.4, pp. 26-27), a structured random test
  matrix (SRFT, a subsampled random Fourier transform) that applies fast (Alg. 4.5, pp. 27-28),
  cheaper row-extraction, Hermitian, Nyström and single-pass versions of Stage B (Sec. 5,
  pp. 29-35).

### Objective

- Minimise ‖A − QQ*A‖ with few columns (Eq. 1.3, p. 4). Nothing is trained.

### Training and compute

- Not a learned model. Timings are on a 3.2 GHz Pentium IV with 2 GB RAM, in Fortran 90 (Rem. 7.1,
  p. 45).

### Design choices

- Oversample by a few columns instead of iterating (C2, C13).
- Power iteration when singular values decay slowly (C7, C9, C17).
- Structured test matrices to speed up dense inputs (C12, C16).
- Matrix-matrix products so that the work blocks and parallelises (Sec. 6.4, p. 38).

## Assumptions

- A1: A is real and arithmetic is exact in the Gaussian error analysis (Sec. 1.5, p. 8, Sec. 10,
  p. 55, Thm. 10.5).
- A2: Ω is standard Gaussian, entries independent with mean 0 and variance 1 (Sec. 4.1, p. 22).
- A3: Target rank k ≥ 2, oversampling p ≥ 2 and k + p ≤ min{m, n} (Thm. 10.5, p. 56).
- A4: For the tail bounds, also p ≥ 4 (and u, t ≥ 1) (Thm. 10.7, p. 58, Thm. 10.8, p. 59).
- A5: Ω is an SRFT sqrt(n/ℓ)·DFR with 4[√k + sqrt(8 log(kn))]²·log k ≤ ℓ ≤ n (Thm. 11.2, p. 62,
  Eq. 4.6, p. 27).
- A6: Ω₁ = V₁*Ω has full row rank, V₁ being the top k right singular vectors of A (Thm. 9.1, p. 51).
- A7: For the headline randomized SVD bound, 2 ≤ k ≤ 0.5·min{m, n} and the factorization has rank
  2k (Thm. 1.2, pp. 9-10).
- A8: The error estimator uses B real, independent standard Gaussian probes and α > 1 (Lemma 4.1, p. 24).
- A9: Stage B is given a Q with ‖A − QQ*A‖ ≤ ε (Eq. 5.1, p. 29).
- A10: The single-pass eigenvalue scheme is for a Hermitian A (Sec. 5.5, p. 34).
- A11: Results of the numerical examples hold for the matrices tested there (reader's inference,
  Sec. 7, p. 38).

## Claims

- C1: Deterministic bound for any test matrix: ‖(I − P_Y)A‖² ≤ ‖Σ₂‖² + ‖Σ₂Ω₂Ω₁†‖², in spectral or
  Frobenius norm, where P_Y projects onto the range of Y = AΩ, Σ₂ holds the singular values after
  the kth, Ω₂ = V₂*Ω and † is the pseudoinverse [A6] (Thm. 9.1, p. 51).
- C2: With a Gaussian Ω, E‖A − QQ*A‖ ≤ [1 + 4·sqrt(k+p)/(p−1)·sqrt(min{m,n})]·σ_{k+1}
  [A1, A2, A3] (Thm. 1.1, p. 8).
- C3: The expected Frobenius error is at most (1 + k/(p−1))^(1/2) times the best rank-k Frobenius
  error (Σ_{j>k} σ_j²)^(1/2) [A1, A2, A3] (Thm. 10.5, p. 56).
- C4: The expected spectral error is at most (1 + sqrt(k/(p−1)))·σ_{k+1} +
  (e·sqrt(k+p)/p)·(Σ_{j>k} σ_j²)^(1/2), so it also pays for the tail of the spectrum
  [A1, A2, A3] (Thm. 10.6, p. 57).
- C5: (Corollary 10.9) With failure probability at most 6e^(−p), ‖(I − P_Y)A‖ ≤ (1 +
  17·sqrt(1+k/p))·σ_{k+1} + (8·sqrt(k+p)/(p+1))·(Σ_{j>k} σ_j²)^(1/2) [A1, A2, A3, A4] (Sec. 10.3, p.
  59).
- C6: The simplified bound [1 + 11·sqrt(k+p)·sqrt(min{m,n})]·σ_{k+1} holds with probability at
  least 1 − 6·p^(−p) "under very mild assumptions on p", which the authors say justifies
  p as small as 5 [A1, A2, A3, A4] (Sec. 1.5, p. 8).
- C7: Power scheme: with B = (A A*)^q A and Z = BΩ, ‖(I − P_Z)A‖ ≤ ‖(I − P_Z)B‖^(1/(2q+1)), so the
  excess factor of the bound shrinks exponentially fast in q [] (Thm. 9.2, p. 54, Sec. 9.3, p. 54).
- C8: Gaussian power scheme: E‖(I − P_Z)A‖ ≤ [(1 + sqrt(k/(p−1)))·σ_{k+1}^(2q+1) +
  (e·sqrt(k+p)/p)·(Σ_{j>k} σ_j^(2(2q+1)))^(1/2)]^(1/(2q+1)) [A1, A2, A3] (Sec. 10.4, p. 60).
- C9: Randomized SVD with rank 2k and q power steps has E‖A − UΣV*‖ ≤
  [1 + 4·sqrt(2·min{m,n}/(k−1))]^(1/(2q+1))·σ_{k+1}. Keeping only k singular values adds at most
  σ_{k+1}, and the authors find that extra term pessimistic in practice [A1, A2, A7]
  (Thm. 1.2, pp. 9-10, Eq. 1.11, p. 10, Thm. 9.3, p. 54).
- C10: A cheap probabilistic check of any basis: ‖B‖ ≤ α·sqrt(2/π)·max over r Gaussian probes of
  ‖Bω‖, except with probability α^(−r). With B = (I − QQ*)A this gives an adaptive range finder
  whose guarantee holds with probability at least 1 − min{m,n}·10^(−r) (e.g. r = 10) [A8]
  (Lemma 4.1, p. 24, Alg. 4.2, p. 25).
- C11: Computing B = Q*A and factoring it adds no error to the basis's ε, while the faster row
  extraction has bound [1 + sqrt(1 + 4k(n−k))]·ε [A9] (Eq. 5.2, p. 29, Lemma 5.1, p. 30).
- C12: With an SRFT test matrix, spectral and Frobenius errors are at most sqrt(1 + 7n/ℓ) times
  the best rank-k errors with failure probability O(1/k). The log k factor in the sample count
  cannot generally be removed [A5] (Thm. 11.2, p. 62, p. 63, Sec. 11.1, p. 62).
- C13: In practice p = 5 or 10 is adequate for Gaussian test matrices and p > k rarely helps.
  SRFTs have weaker guarantees, but ℓ = k + 20 is found adequate in almost all applications
  [A11] (Sec. 4.2, p. 23, Sec. 11.2, p. 63).
- C14: For rank k, a dense matrix in memory costs O(mn log k + k²(m+n)) flops with SRFT and row
  extraction, against about kmn for rank-revealing QR. With fast matrix-vector products the cost
  is 2(k+p)·T_mult + O(k²(m+n)). Out of core, the randomized methods need a constant number of
  passes against O(k) for classical ones [] (Sec. 6, pp. 35-37, Sec. 1.4.3, p. 7).
- C15: Single-pass algorithms can be much less accurate: in the worst case the error grows by a
  factor 1/τ_min, τ_min being the smallest singular value of Q*Ω. Oversampling improves this
  [A10] (Sec. 5.5, pp. 34-35).
- C16: On Gaussian n × n test matrices, time for a partial SVD with ℓ = 80, n = 4096 is 12.0 s
  (classical), 5.43 s (Gaussian), 2.08 s (SRFT), against 690 s for a full SVD. At ℓ = 1280 the
  SRFT version (403 s) is slower than the classical one (240 s) [A11] (Table 7.1, p. 45).
- C17: For slowly decaying spectra (a 9025 × 9025 image-patch graph matrix and a 98 304 × 7254
  face-image matrix), q = 0 approximates poorly and small q improves it greatly; for the faces the
  spectrum estimates show essentially no improvement after the first 3 to 5 passes [A11] (Sec. 7.2,
  p. 42, Sec. 7.3, p. 43).
- C18: On a 200 × 200 integral-operator matrix the adaptive range finder stays close to σ_{ℓ+1}
  over 2000 trials, though its actual error drifts slowly away from the optimal error as ℓ
  increases; its error estimate is pessimistic by a factor of about ten, the estimator's built-in
  10× safety margin [A11] (Sec. 7.1, pp. 39-40, Fig. 7.3).

## Implementation notes

- Orthonormalise Y stably: Gram-Schmidt with double orthogonalisation, or Householder or Givens;
  pivoting gains little (source: Sec. 4.1, p. 22).
- Orthonormalise between each product with A and A* in the power scheme, otherwise singular values
  below about μ^(1/(2q+1))·‖A‖ (μ the machine precision) are lost (source: Rem. 4.3, p. 26).
- Rank unknown: start with 32 samples and double, or add blocks in Alg. 4.2 (source: Sec. 4.3,
  p. 24, Rem. 4.2, p. 25).
- q = 1 or 2 usually suffices (source: Sec. 1.6, p. 9).
- For positive semidefinite A, the Nyström form is typically much more accurate than
  Alg. 5.3 at about the same cost (source: Sec. 5.4, pp. 32-33).
- The quality of the random number generator matters very little (source: Sec. 4.1, p. 22).

## Limitations / open questions

- A single pass without power iteration is not accurate enough when the spectrum decays slowly
  (Sec. 1.4.3, pp. 7-8).
- Krylov (Lanczos, Arnoldi) methods sometimes get more accuracy for the same budget (Sec. 1.4.2,
  p. 7, Sec. 6.2, p. 36).
- Structured test matrices are not well understood, and it is not known whether power iteration
  can keep O(mn log k) cost (Sec. 4.6, p. 28, Rem. 4.7, p. 29).
- The effect of truncating to rank k is less damaging in practice than its bound, without a
  complete theory (Rem. 9.1, p. 55).
- Reader's observation: Theorem 9.2 writes B = (A*A)^q A, whose sizes do not match for a
  non-square A; its proof and Sec. 9.3 use (A A*)^q A, which C7 follows (Thm. 9.2, p. 54).
- Open question: how the timings change on GPUs, where the paper's hardware is a single-core
  desktop of its day (Rem. 7.1, p. 45).

## Related

- related [[rahimi2007features]]: the survey cites it among the machine-learning uses of building
  sparse approximations by random sampling (Maurey's technique, Sec. 2.2.5, p. 17).
- related [[han2016compression]]: it compares a truncated SVD of network weight matrices against
  pruning and quantization ([[han2016compression#C6]]); this note is a cheap way to compute such a
  truncation, and the survey itself does not treat neural networks.
- related [[staniszewski2026transform]]: its one-off calibration takes a randomized SVD with 8
  power iterations of LLM key-value caches, the technique of this note.
- related (our setting): untested; a randomized range finder is a cheap way to run PCA or low-rank
  compression of large feature or activation matrices on a small GPU, since it needs only
  matrix products and one small factorization, which suit GPU kernels. No demonstrated link to
  game agents from pixels, PPO, long-horizon memory or splat graphics; the paper tests physics,
  image and face matrices.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: cuturi2013sinkhorn
title: "Sinkhorn Distances: Lightspeed Computation of Optimal Transport"
authors: [Marco Cuturi]
year: 2013
venue: NeurIPS 2013
url: https://papers.nips.cc/paper/2013/hash/af21d0c97db2e27e13572cbf59eb343d-Abstract.html
arxiv: 1306.0895
doi:
pdf_sha256: ec3bb83fc9cc12be1c703d0b1bf99c170eb19c08a585ad910a696f25f596c78b
tags: [optimal-transport, entropic-regularisation, sinkhorn, distances, gpu]
area: representation-learning
area2:
status: read
read: 2026-12-17
---

# Sinkhorn Distances: Lightspeed Computation of Optimal Transport

<!-- Read: the NeurIPS proceedings PDF (9 pages, with its appendix). arXiv 1306.0895v1 is an earlier
version with other experimental settings and figures (Limitations). -->

## TL;DR

Smooths optimal transport between histograms with an entropy term, so that Sinkhorn's matrix scaling
computes it with matrix products, several orders of magnitude faster than transport solvers, on CPU
or GPU. On MNIST, an SVM on the smoothed distance beats one on the exact transport distance.

## Problem

Optimal transport (earth mover's) distances compare histograms through a ground cost matrix, but
exact solvers scale at least as O(d³ log d) in the histogram dimension d; a few hundred bins can
take seconds per pair, and faster methods need special ground metrics (Sec. 1, p. 1).

## Method

### Setup

- Input: histograms r and c in the d-simplex and a d×d cost matrix M. Output: a transport cost,
  from a joint table P with row sums r and column sums c (Sec. 2, p. 2).

### Architecture and sizes

- No learned model. Sinkhorn's fixed point: with K = exp(−λM), iterate (u, v) ← (r./Kv, c./K'u),
  or u ← r./K(c./K'u) (Sec. 4, p. 5).
- Algorithm 1 runs one r against N targets at once: it drops zero entries of r, keeps a d×N
  scaling matrix u, iterates until a stopping rule, then returns sum(u .* ((K .* M) v))
  (Alg. 1, p. 5).
- MNIST experiment: d = 400 (20×20 pixels) (Sec. 5, p. 6); speed experiments: d from 64 to 2048
  (Fig. 4, p. 7).

### Objective

- Exact transport: d_M(r, c) = min over P in U(r, c) of ⟨P, M⟩ (Eq. 1, p. 2).
- Sinkhorn distance d_{M,α}: the same minimum over tables with KL(P‖rc^T) ≤ α, equivalently
  h(P) ≥ h(r) + h(c) − α (Sec. 3, p. 3).
- Dual-Sinkhorn divergence d^λ_M = ⟨P^λ, M⟩ where P^λ minimises ⟨P, M⟩ − h(P)/λ; the entropy term
  is not part of the returned value (Eq. 2, p. 4).

### Training and compute

- No training. Matlab implementation against mex/C EMD solvers, CPU on one 2.66 GHz Xeon core, GPU
  on an NVIDIA Quadro K5000 (Sec. 5, p. 7).

### Design choices

- Entropic smoothing: it makes the problem strictly convex and solvable by matrix scaling (C5), and
  keeps the plan away from the sparse vertices of the polytope, which the author argues is a better
  basis for a distance (Sec. 3, p. 3).
- Use the penalised form d^λ rather than the constrained d_{M,α}, which would need a search over λ
  (Sec. 4, p. 5).
- Vectorise over targets for GPUs (C8).
- A fixed iteration count instead of tracking convergence (C12).

## Assumptions

- A1: r and c are probability histograms (non-negative, total mass 1) over d bins, with one d×d cost matrix (Sec. 2, p. 2)
- A2: M is a symmetric metric matrix: zero exactly on the diagonal and satisfying triangle inequalities (Sec. 2, p. 2, Sec. 3, p. 4)
- A3: M is a Euclidean distance matrix in the paper's sense, m_ij = ‖φ_i − φ_j‖² for some points φ (footnote 1, Sec. 3, p. 3)
- A4: No entry of exp(−λM) underflows to zero in the arithmetic used (Fig. 1, p. 4)
- A5: The task is MNIST digit classification with 400-bin intensity histograms and the Euclidean distance between pixel positions as cost (Sec. 5, p. 6)
- A6: Distances are used in SVM kernels exp(−d/t), with a diagonal term added to matrices that are not positive definite (Sec. 5, p. 6)
- A7: Histograms are drawn uniformly on the simplex and M holds shortest-path distances of a random graph, scaled to median 1 (Sec. 5, p. 7)
- A8: Timings compare Matlab Sinkhorn with mex/C EMD solvers on a single 2.66 GHz Xeon core, and a Quadro K5000 GPU (Sec. 5, p. 7)

## Claims

- C1: For every α ≥ 0, d_{M,α} is symmetric and satisfies all triangle inequalities, and
  1_{r≠c} d_{M,α} satisfies all three distance axioms; the proof uses a gluing lemma for tables
  under the entropy constraint [A1, A2] (Thm. 1, Lemma 1, p. 3, p. 4, p. 8).
- C2: For α large enough, d_{M,α} equals the exact transport distance d_M [A1] (Sec. 3, p. 3).
- C3: At α = 0, d_{M,0} = r^T M c; for Euclidean distance matrices M it is a negative definite kernel
  and exp(−t d_{M,0}) is positive definite for all t > 0 [A1, A3] (Sec. 3, p. 3, p. 8).
- C4: d_{M,α} alone is not a metric: for α small enough, d_{M,α}(r, r) > 0 whenever h(r) > 0
  [A1, A2] (Sec. 3, p. 3).
- C5: For λ > 0 the regularised plan P^λ is unique and equals diag(u) exp(−λM) diag(v), with u, v
  unique up to a factor, computed by Sinkhorn's fixed-point iteration [A1] (Lemma 2, p. 5).
- C6: The scaling vectors converge linearly, at a rate bounded by κ(K)² (a result of Franklin and
  Lorenz that the paper cites); the bound tends to 1 as λ grows, and convergence is observed to slow
  as P^λ nears the optimal vertex [A1, A4] (Sec. 4, p. 5).
- C7: Convergence to the exact optimal plan as λ → ∞ holds in theory but not numerically: beyond a
  problem-dependent λmax some entries of exp(−λM) are stored as zeros [A1] (Fig. 1, p. 4).
- C8: The distances from one histogram to N others are computed at once with matrix-matrix products
  on a d×N scaling matrix, which suits GPUs in a way the author says network simplex has not
  achieved [A1] (Sec. 4, Alg. 1, p. 5).
- C9: d^λ_M is never below d_M and the gap shrinks as λ grows: over 40² pairs of MNIST images the
  median relative gap is 3.4% at λ = 50 and 1.2% at λ = 100 [A4, A5] (Sec. 5, Fig. 3, p. 6).
- C10: On MNIST subsets (1/4 train, 3/4 test, 4 folds × 6 repeats), an SVM with the dual-Sinkhorn
  divergence (20 iterations, λ chosen per fold, mostly 9/q50(M)) has lower test error "by a safe
  margin" than with total variation, χ², Hellinger, squared Euclidean, the independence kernel or
  the exact EMD [A5, A6] (Sec. 5, Fig. 2, p. 6).
- C11: Dual-Sinkhorn divergences are computed several orders of magnitude faster than with transport
  solvers, the advantage growing with d; the GPU gives about one more order of magnitude, and one of
  the two EMD implementations cannot run above d = 512 [A4, A7, A8] (Abstract, Sec. 5, Fig. 4, p. 7).
- C12: The iterations needed for a 1e-4 relative tolerance grow with λ but do not seem to depend on
  d, consistent with the O(d²) time observed; a fixed iteration count can work well
  [A4, A7] (Sec. 5, Fig. 5, p. 7).
- C13: On preliminary evidence, dual-Sinkhorn divergences do no worse than the EMD and may do better,
  no trade-off between speed and accuracy was needed, and reasonably small λ seem to perform better
  than large ones [A5, A6] (Sec. 6, pp. 7-8).

## Implementation notes

- Stop when ‖d_t ./ d_{t−1} − 1‖∞ < 1e-4; the paper uses this for all experiments except the MNIST
  classification, which runs 20 iterations (source: Sec. 5, p. 6).
- Divide K by r once (K̃ = diag(1./r) K) and iterate u = 1./(K̃ (C./(K'u))), after removing the zero
  entries of r (source: Alg. 1, p. 5).
- λ is relative to the cost's scale: the MNIST grid is {5, 7, 9, 11}/q50(M), q50 the median
  pixel distance (source: Sec. 5, p. 6).
- Read off Fig. 5 (mean curves): about 3 iterations at λ = 1, about 32 (d = 64) falling to about 19
  (d = 2048) at λ = 10, about 100 at λ = 50 (source: Fig. 5, p. 7).
- A log-domain or stabilised iteration would be needed for large λ; the paper doesn't describe one
  (source: assumption).

## Limitations / open questions

- Theorem 1 is about d_{M,α}; the experiments use only d^λ, for which the paper states no metric
  property (Sec. 4, p. 5).
- One task (MNIST) supports the accuracy claim, and the author calls the evidence preliminary
  (Sec. 6, p. 7).
- Inconsistency: the text lists subset sizes {3, 5, 12, 17, 25}×10³, but Fig. 2 also plots 8000
  (p. 6).
- Inconsistency: the appendix proof headed "Proof of Property 1" proves Property 2, and writes U_1
  where the set with α = 0 is meant (p. 8).
- The definition of the metric cone on p. 2 doesn't list symmetry, which the proof of Theorem 1 uses
  (p. 4).
- The arXiv v1 (June 2013) differs: it reports gaps to the EMD of about 10% even for large λ
  (axis up to 25), uses another random cost matrix, λ in {1, 9} and tolerance 0.01 in the timings,
  and states speed-ups of more than 100,000 times at large d (arXiv 1306.0895v1, Sec. 5.2-5.3).

## Related

- related [[fickinger2022cross]]: imitation by Gromov-Wasserstein distance; its coupling is solved
  without the entropy regulariser this paper introduces ([[fickinger2022cross#C10]]).
- related [[castro2020scalable]]: bisimulation metrics need a 1-Wasserstein LP per state pair, the
  exact transport problem smoothed here (Eq. 1, p. 2).
- related [[zhang2021invariant]]: avoids solving transport by using the closed-form 2-Wasserstein
  distance between Gaussians.
- related [[caron2021emerging]]: reports that adding Sinkhorn-Knopp scaling, the iteration used
  here, changes DINO's accuracy little ([[caron2021emerging#C9]]).
- related [[liu2025prototypes]]: runs rounds of Sinkhorn-Knopp on a matching matrix in training.
- related [[oquab2024dinov2]]: uses Sinkhorn-Knopp to centre the teacher's outputs.
- related (our setting, untested): the iterations are matrix-vector and matrix-matrix products, a
  small self-contained kernel for our GPUs; our PPO agents use no transport distance today.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

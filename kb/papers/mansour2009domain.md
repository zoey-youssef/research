---
id: mansour2009domain
title: "Domain Adaptation: Learning Bounds and Algorithms"
authors: [Yishay Mansour, Mehryar Mohri, Afshin Rostamizadeh]
year: 2009
venue: COLT 2009 (read as arXiv v3)
url: https://arxiv.org/abs/0902.3430
arxiv: 0902.3430
doi:
pdf_sha256: 59470dd7532a42c706a87bfec71d5d4ecfab1c68eb883f1cec59104b83040a81
tags: [domain-adaptation, theory, discrepancy-distance, generalization-bounds, rademacher, importance-reweighting]
area: cross-domain-transfer
area2:
status: read
read: 2026-12-05
---

# Domain Adaptation: Learning Bounds and Algorithms

## TL;DR

Defines the discrepancy distance between input distributions for any loss, bounds target loss and
the stability of regularised learners by it, and reweights source points to minimise it (an LP, a
1-D combinatorial rule, an SDP for square loss). Experiments are synthetic Gaussians only.

## Problem

Train on a source distribution Q, test on a target P, with unlabelled target data. The earlier
d_A-distance bounds of Ben-David et al. cover 0-1 classification only (Sec. 1, pp. 1-2).

## Method

- Notation: L_Q(f, g) = E_{x∼Q} L(f(x), g(x)); labelling functions f_Q, f_P; h*_Q, h*_P the best
  in H for each (Sec. 2.1, p. 2, Sec. 4.1, p. 4).
- **Discrepancy**: disc_L(Q1, Q2) = max over h, h' in H of |L_Q1(h', h) − L_Q2(h', h)|. For 0-1
  loss it is the d_A distance with A = HΔH. Symmetric, obeys the triangle inequality, but can be 0
  for distinct distributions (Sec. 3, p. 3).
- **Regularised learners** minimise empirical loss + λN(h); the paper compares the hypothesis h
  trained on source Q̂ with h' trained on target P̂, point by point (Sec. 4.2, pp. 5-7).
- **Discrepancy minimisation**: choose weights Q̂' on the source sample's support minimising
  disc(P̂, Q̂'), then train on the reweighted sample (Sec. 5, p. 7). 0-1 loss: a linear program,
  O((m0+n0)^{2 VC(H)}) constraints, m0, n0 the distinct source and target points
  (Sec. 5.1, pp. 7-8). 1-D: weight each labelled point by the fraction of unlabelled points in the
  run to its right (Sec. 5.2, p. 8). Square loss with bounded linear or kernel H: an SDP
  (Sec. 5.3, pp. 8-9, App. C, pp. 10-11).

## Assumptions

- A1: the loss is bounded by M (Prop. 1, Prop. 2, p. 3)
- A2: the loss is symmetric and obeys the triangle inequality (Thm. 8, p. 4)
- A3: source and target samples are drawn i.i.d. from Q and P (Sec. 2.1, p. 2, Sec. 3, p. 4)
- A4: H is a set of {0,1}-valued classifiers under 0-1 loss (Thm. 9, p. 5)
- A5: regularised learner with a convex loss, convex H, N = squared norm of the RKHS of a positive-definite kernel with K(x,x) ≤ κ² (Sec. 4.2, p. 5, Thm. 11, p. 6)
- A6: the loss is σ-admissible: |L(h(x),y) − L(h'(x),y)| ≤ σ|h(x) − h'(x)| (Sec. 4.2, Eq. 18, p. 6)
- A7: the target labelling function f_P is in H (Sec. 4.2, p. 5)
- A8: f_P and f_Q coincide on the support of the source sample (Lemma 10, Thm. 11, pp. 5-6)
- A9: square loss with bounded hypotheses and labels (magnitude at most M) (Thm. 12, p. 6, Sec. 4.2, p. 6)
- A10: inputs on the real line, H the half-lines, and no unlabelled point left of the first labelled point (Sec. 5.2, Prop. 3, p. 8)
- A11: H is the bounded linear functions ‖w‖ ≤ 1 or an RKHS, with square loss (Prop. 4, p. 9, Prop. 5, p. 10)

## Claims

- C1: |L_Q(h,f) − L_P(h,f)| ≤ M·l1(Q,P), but this is uninformative in general since l1 can be large in favourable cases [A1] (Prop. 1, p. 3)
- C2: With probability 1 − δ over m samples, disc_L(Q, Q̂) ≤ R̂_S(L_H) + 3M sqrt(log(2/δ)/2m); for L_q losses ≤ 4q R̂_S(H) + 3M sqrt(...); for 0-1 loss ≤ 4 R̂_S(H) + 3 sqrt(...); so disc between P and Q is estimable from samples of both [A1, A3] (Prop. 2, Sec. 3, pp. 3-4)
- C3: For any h in H: L_P(h,f_P) ≤ L_P(h*_P,f_P) + L_Q(h,h*_Q) + disc_L(P,Q) + min{L_Q(h*_Q,h*_P), L_P(h*_Q,h*_P)} [A2] (Thm. 8, p. 4)
- C4: This bound has one error term involving the target function where Ben-David et al.'s has three; with one hypothesis and target it can be about 3 times tighter, though in general the two are incomparable [A2] (Sec. 4.1, pp. 4-5)
- C5: 0-1 loss, probability 1 − δ: regret L_P(h,f_P) − L_P(h*_P,f_P) ≤ L_Q̂(h,h*_Q) + disc(P̂,Q̂) + Rademacher terms of both samples + O(sqrt(log(8/δ)/m)) + O(sqrt(log(8/δ)/n)) + L_Q(h*_Q,h*_P) [A3, A4] (Thm. 9, p. 5)
- C6: Even if f_P and f_Q restrict one labelling function to their supports, f_P can be in H while the source problem is not realisable [] (Sec. 4.2, Fig. 1, p. 5)
- C7: Under the stated conditions, the Bregman divergences between the source-trained h and target-trained h' satisfy B_N(h'‖h) + B_N(h‖h') ≤ 2 disc(P̂,Q̂)/λ (N, L differentiable) [A5, A7, A8] (Lemma 10, pp. 5-6)
- C8: For all x, y: |L(h'(x),y) − L(h(x),y)| ≤ κσ sqrt(disc_L(P̂,Q̂)/λ); this covers SVMs and kernel ridge regression [A5, A6, A7, A8] (Thm. 11, p. 6)
- C9: With f_Q ≠ f_P on the source support and δ² = L_Q̂(f_Q,f_P) small, square loss: the gap is ≤ (2κM/λ)(κδ + sqrt(κ²δ² + 4λ disc)) [A5, A7, A9] (Thm. 12, p. 6)
- C10: Dropping f_P in H, the same bound holds with δ' = sqrt(L_Q̂(h*_P,f_Q)) + sqrt(L_P̂(h*_P,f_P)) in place of δ [A5, A9] (Thm. 13, p. 7)
- C11: Any set holding target-sample points and no source-sample points lower-bounds the achievable discrepancy by its P̂ mass: max over such sets ≤ min over Q̂' of disc [A4] (Sec. 5.2, Eq. 35, p. 8)
- C12: In 1-D the weights Q̂'(s_i) = n_i/n minimise the empirical discrepancy, in O((m+n) log(m+n)) [A4, A10] (Prop. 3, p. 8)
- C13: For square loss the discrepancy-minimising weights solve an SDP: linear case in O(m0² N^2.5 + n0 N²) for dimension N; kernel case in O(m0²(m0+n0)^2.5 + n0(m0+n0)²) from the Gram matrix alone [A11] (Prop. 4, p. 9, Prop. 5, p. 10)
- C14: 1-D Gaussians at −1 (source) and +1 (target), sd 2, target concept [−1,1], half-spaces: unweighted training errs on about half the target points, discrepancy-reweighted training is far better as labelled data grow (unlabelled 10×) [A3, A4, A10] (Sec. 6, Fig. 3, p. 9)
- C15: Ridge regression on shifted Gaussians in 16 dimensions: reweighting lowers target MSE from the unweighted level toward, not to, that of training on target data; the SDP took about 15 s with several thousand points on one 3 GHz core [A3, A9, A11] (Sec. 6, Fig. 4, pp. 9-10)

## Implementation notes

- Rademacher complexity here is (2/m) E sup |Σ σ_i h(x_i)|, twice the common 1/m convention (source: Sec. 2.2, Eq. 1, p. 2)
- LP: minimise δ subject to |Q̂'(a) − P̂(a)| ≤ δ for one representative a of each distinct labelling of the sample, Q̂' a distribution on source points (source: Sec. 5.1, Eq. 30-33, pp. 7-8)
- SDP: min λ s.t. λI ∓ M(z) ⪰ 0, 1ᵀz = 1, z ≥ 0, M(z) = Σ P̂(x)xxᵀ − Σ z_i s_i s_iᵀ; the authors cite SeDuMi (source: Sec. 5.3, Eq. 41-44, p. 9, Sec. 6, pp. 9-10, App. D, p. 11)
- Figure readings (approximate): 1-D accuracy ≈ .50 unweighted vs ≈ .83 reweighted at 100 points; 16-D MSE ≈ .103 unweighted, ≈ .102 falling to ≈ .094 reweighted, ≈ .09 target-trained, over 1000-2500 points (source: Fig. 3b, Fig. 4b, p. 9)
- Ridge λ and the 16-D construction are not specified beyond "extended to 16 dimensions" (source: Sec. 6, p. 9)
- Games as domains: disc under the policy's 0-1 or cross-entropy loss could be estimated between games' state embeddings by training two heads to disagree on one game and agree on the other (source: assumption)

## Limitations / open questions

- The authors call the experiments preliminary and ask for more efficient, possibly approximate, algorithms for large scale (Sec. 6, Sec. 7, pp. 9-10)
- Every bound has a labelling-function term (C3, C9, C10) that reweighting inputs cannot reduce (reader's note)
- Reweighting stays on the source support, so target regions without source points bound the discrepancy from below (Sec. 5.2, p. 8)
- Inconsistency: the single-hypothesis comparison says 2L_Q + L_P exceeds 3L_P "when L_Q ≤ L_P"; the inequality needs L_Q ≥ L_P (p. 5)
- Inconsistency: the text gives the 1-D minimum discrepancy as a min over unlabelled regions, while Eq. 35's bound, which it says is reached, is a max (p. 8)
- Reader's check: Theorem 9 carries a q from the L_q corollaries although it is stated for 0-1 loss (Thm. 9, p. 5)
- Pages 13-15 are uncaptioned figures after the references, apparently variants of Figs. 3-4 (pp. 13-15)
- Open question: nothing here uses learned representations; with a trainable encoder the discrepancy changes with it, and [[zhao2019invariant]]'s trade-off applies

## Related

- related [[ganin2016domain]]: DANN minimises a learned-feature analogue of the distribution distance studied here
- related [[zhao2019invariant]]: a later bound with a labelling-shift term and a lower bound for aligned features
- related [[arjovsky2020invariant]]: invariance across environments instead of a source-target distance
- related [[kirk2023survey]]: train-test context shift in RL

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

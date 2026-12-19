---
id: johansson2019support
title: Support and Invertibility in Domain-Invariant Representations
authors: [Fredrik D. Johansson, David Sontag, Rajesh Ranganath]
year: 2019
venue: AISTATS 2019
url: https://arxiv.org/abs/1903.03448
arxiv: 1903.03448
doi:
pdf_sha256: 5f1c5f7f78ce615214b8c99b4f68891d3a19485fd674d2c8d9651cff334c89d2
tags: [domain-adaptation, domain-invariance, generalization-bounds, dann]
area: cross-domain-transfer
area2: maths-foundations
status: read
read: 2026-12-19
---

# Support and Invertibility in Domain-Invariant Representations

## TL;DR

Domain-invariant representations can have zero training objective and maximal target error: old
bounds hold for a fixed representation and ignore information lost by it. Gives a bound for any
representation using lack of source support instead of density distance, plus DANN label-shift tests.

## Problem

Unsupervised domain adaptation with domain-invariant features is justified by bounds that hold for a
fixed representation, while invariance is stricter than transfer needs (Sec. 1, pp. 1-2).

## Method

### Setup

- Labelled source samples and unlabelled target samples; covariate shift p_s(Y|X) = p_t(Y|X);
  binary labels and zero-one loss unless stated (Sec. 2, p. 2).
- The representation-learning objective: source risk of f∘φ plus α times a distance between the
  source and target distributions of Z = φ(X) (Eq. 6, Sec. 2.3, p. 3).

### Architecture and sizes

- Experiments use DANN (adversarial domain classifier), based on the tf-dann implementation
  (Sec. 6, p. 7). Layer sizes: not stated.

### Objective

- DANN trained on 2(1 − |α − 0.5|)((1 − α)·source risk + α·d): α = 0 is ERM, 0.5 standard DANN,
  above 0.5 favours invariance, with α in 0.0 to 0.6 (Sec. 6.2, pp. 7-8, Fig. 4).

### Training and compute

- MNIST as source; target is MNIST or MNIST-M with digit classes removed one after another from
  the target only (Sec. 6.2, p. 7). Sample counts, steps, hardware and time: not stated.

### Design choices

- Support instead of density distance: penalise only target mass where source density is below ε
  (C5, C8) (Sec. 4.2, Sec. 5, pp. 4-5).
- Importance weights q/p where p ≥ ε and 1 elsewhere; small ε moves the bound's weight to the
  observed term and raises variance (Eq. 11, p. 5, p. 6).
- Suggested, not tested: hinge-loss surrogate for the support divergence, regularising only where
  source density is far below target density, and a reconstruction loss to limit information loss
  (Sec. 7, p. 8, App. B).

## Assumptions

- A1: covariate shift: source and target share p(Y|X) (Sec. 2, p. 2)
- A2: the representation is a deterministic function of the input and induces a density, without
  atoms (Sec. 2.3, p. 3)
- A3: the loss is bounded by a constant M for every input, label and hypothesis (Thm. 2, p. 6)
- A4: the expected loss given the representation belongs to a known function family L (Thm. 3, p. 7)
- A5: DANN on MNIST-based digit tasks, label shift made by removing digit classes from the target
  only (Sec. 6.2, p. 7)

## Claims

- C1: For representations φ, the divergence on Z is at most that on X, but the joint ideal error λ
  on Z is at least that on X, so minimising the DANN-style objective minimises neither side bound:
  the unobservable λ may grow [A2] (Prop. 1, Sec. 4.1, p. 4)
- C2: In a 2-D example two single-variable representations both give zero source error and zero
  domain divergence, one with zero target error and the other with target error 1, so the objective
  says nothing about target risk although a correct invariant representation exists [A1] (Sec. 4.1,
  Fig. 1, p. 4)
- C3: Covariate shift need not hold given the representation even when it holds given X; equality of
  p(Y|Z) across domains holds for general densities only if φ is invertible [A1, A2] (Sec. 4.1, p. 4)
- C4: Existence of an invariant representation from which the label is predictable is necessary
  for invariant-representation learning to be consistent, but not sufficient for consistent
  adaptation by it or any other method [A1] (Sec. 4.1, p. 4)
- C5: Density distances can rank problems wrongly: RBF-kernel MMD is smaller for a pair where part
  of the target lacks source support (B) than for one where the source covers the target (A), at
  the bandwidths shown; the support divergence with ε = 0.2 is 0 for A and 0.33 for B [A1]
  (Sec. 4.2, Fig. 2, p. 5)
- C6: The support sufficiency divergence lies in [0, 1], both ends attained, is 0 for equal
  distributions and is not symmetric [] (Sec. 5, p. 5, App. A.1)
- C7: For any φ, f and ε > 0, target risk ≤ weighted source risk + M × support divergence between
  the source and target representations + an unobservable excess target information loss η
  [A1, A2, A3] (Thm. 2, p. 6)
- C8: The C7 bound is tight when p_s(X) = p_t(X), unlike bounds from the triangle inequality, and is
  uninformative when the two representation supports are disjoint [A1, A2, A3] (Sec. 5, p. 6)
- C9: η is zero for invertible φ; if it were always zero, existence of an invariant representation
  predicting the label would suffice for identification [A1, A2] (Sec. 5, p. 6)
- C10: With the loss restricted to a family L, an integral-probability-metric support divergence
  gives a tighter bound than C7 [A1, A2, A3, A4] (Thm. 3, Sec. 5.1, p. 7)
- C11: MNIST→MNIST-M cannot have sufficient support (MNIST-M colour images have measure zero in
  MNIST), yet published accuracies (>55% source only, >80% with unlabelled target, >95% with
  labelled) support that an invariant representation with a nearly realisable label exists
  [] (Sec. 6.1, p. 7)
- C12: MNIST→MNIST with digits removed from the target: DANN's target error rises as more are
  removed, most for the largest α, while source-only training stays near 0.02 [A5] (Sec. 6.2,
  Fig. 4a, p. 8)
- C13: MNIST→MNIST-M with the same removal: DANN helps at small label shift but eventually does no
  better than source-only training [A5] (Sec. 6.2, Fig. 4b, p. 8)
- C14: A head refitted with target labels on DANN's frozen representation is almost as good as full
  target training, so the adversarial loss had little effect on whether the target label is
  realisable from the representation [A5] (Sec. 6.2, Fig. 4b, p. 8)
- C15: Under label shift, DANN's embeddings separate classes worse than with equal label marginals
  [A5] (Sec. 6.2, Fig. 4c, p. 8, App. C)
- C16: Domain invariance is often too strong a requirement, with or without overlap: overlapping
  support suffices for transfer and equal densities are not necessary [A1] (Sec. 7, p. 8)

## Implementation notes

- "Tuned" means φ from DANN held fixed and f fitted on target labels; it bounds what the
  representation allows (source: Sec. 6.2, pp. 7-8).
- A kernel estimator of the support divergence is given (source: App. A.4).
- Fig. 4 values quoted as "near" are read from the plot (source: Fig. 4, p. 8).

## Limitations / open questions

- η depends on target labels, so the bound cannot be evaluated from unlabelled target data
  (Sec. 5, Thm. 2, p. 6).
- The authors conjecture that less invertible φ gives larger η under smoothness; not proved (Sec. 5,
  p. 6).
- No algorithm from the new bounds is trained or tested (Sec. 7, p. 8).
- Internal inconsistency: Example 1 gives one threshold f(z) = 1[z > 0] as achieving zero source
  risk for both representations, and then states both R_t(f∘φ2) = 0 and that every f has
  R_t(f∘φ2) ≥ 1; by the example's geometry φ1 needs 1[z < 0] and is the one with target error 1
  (p. 4).
- Internal inconsistency: the argument order of the support divergence is p_t‖p_s in Lemma 1 (p. 5)
  and p_s‖p_t in Theorem 2 (p. 6).
- Theorem 1 here states the Ben-David bound under covariate shift (p. 3); the original assumes no
  shared labelling function ([[bendavid2010theory#C5]]). Its missing factor ½ is only a definition:
  Eq. 3 defines the divergence without the factor 2 (footnote 1, p. 2), so the bounds agree.
- arXiv v4 was read; the proceedings version was not compared.

## Related

- contradicts [[ganin2016domain]]: domain-invariant DANN features can give high target error; under
  label shift DANN is worse than source only on MNIST→MNIST, and no better on MNIST-M once the shift
  is large.
- related [[bendavid2010theory]]: the bound criticised for holding only for a fixed representation.
- related [[zhao2019invariant]]: concurrent work with similar observations (footnote on p. 3).
- related [[mansour2009domain]]: triangle-inequality bound, not tight when densities are equal.
- related [[arjovsky2020invariant]]: also rejects matching feature marginals as the goal, and notes that
  the joint error term depends on the representation ([[arjovsky2020invariant#C16]]).
- related (our setting), untested: two looks of one game may have nearly disjoint pixel support, where
  this bound says nothing; forcing features invariant across looks could drop information one look
  needs, and a per-look head fitted on labels is a cheap diagnostic of the shared features.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

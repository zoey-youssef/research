---
id: bendavid2010theory
title: A theory of learning from different domains
authors: [Shai Ben-David, John Blitzer, Koby Crammer, Alex Kulesza, Fernando Pereira, Jennifer Wortman Vaughan]
year: 2010
venue: Machine Learning 2010
url: http://www.alexkulesza.com/pubs/adapt_mlj10.pdf
arxiv:
doi: 10.1007/s10994-009-5152-4
pdf_sha256: c336df242bfb99437732d685c00158228475dcba575b268fc0aeafc08ad43bd3
tags: [domain-adaptation, learning-theory, generalization-bounds, multi-source]
area: maths-foundations
area2: cross-domain-transfer
status: read
read: 2026-12-19
---

# A theory of learning from different domains

## TL;DR

Bounds a binary classifier's target error by its source error, a divergence between the domains
estimable from unlabelled data, and the joint error of the best hypothesis; also bounds training on
a weighted mix of source and target labels, and shows which weight minimises that bound.

## Problem

Standard uniform-convergence theory assumes training and test data share a distribution. The paper
asks when a source-trained classifier works on a different target, and how to combine a little
labelled target data with much labelled source data (Sec. 1, pp. 2-3).

## Method

### Setup

- A domain is an input distribution D with a labelling function f: X → [0,1]; hypotheses are binary;
  error is the expected |h − f| under D (Sec. 3, p. 4).
- Source and target samples are i.i.d.; no relation between the two distributions is assumed, so the
  bounds are relative to the best joint predictor (Sec. 2, p. 4).

### Architecture and sizes

- Theory holds for a hypothesis class H of VC dimension d. H-divergence: 2 sup over h in H of the
  difference in probability, under D and D', of the set where h = 1 (Def. of Sec. 4.1, p. 5).
- HΔH is the class of pairwise disagreements (XORs) of hypotheses in H (Sec. 4.2, p. 7).
- λ is the sum of source and target error of the ideal joint hypothesis h* (Sec. 4.2, p. 6).
- Experiments: signed linear classifiers on 1,600 unigram and bigram counts, L1-normalised
  (Sec. 7.1, p. 13).

### Objective

- Minimise the empirical α-error α·ε̂_T(h) + (1 − α)·ε̂_S(h), α in [0,1] (Sec. 5, p. 8).
- In the experiments: a weighted hinge loss (target instances scaled by α/β, source by
  (1−α)/(1−β), β the target fraction) (Sec. 7.2, p. 15); the domain classifier for the divergence
  uses a Huber loss with SGD (Sec. 7.1, p. 13).

### Training and compute

- Amazon product reviews, 1-2 stars negative and 4-5 positive, 3 stars dropped; 1,600 labelled and
  5,000 to 6,000 unlabelled documents per domain (Sec. 7.1, pp. 12-13). Apparel is always the
  target (Sec. 7.2, p. 14). Hardware and time: not stated.

### Design choices

- HΔH-divergence instead of L1 (variation) distance: L1 cannot be estimated from finite samples and
  is larger than needed (C2) (Sec. 4, p. 5).
- A convex α-mix of the two errors, rather than source only, target only or uniform pooling (C10)
  (Sec. 5, p. 8, p. 10).
- Divergence in the experiments is approximated by a linear source-vs-target classifier, ζ, which
  only lower-bounds the empirical H-divergence, itself below the HΔH one; chosen for simplicity, and
  λ and the finite-sample terms are dropped (Sec. 7.2, pp. 13-14).

## Assumptions

- A1: binary classification: hypotheses are binary, labels come from a labelling function into
  [0,1] and error is the expected absolute difference (Sec. 3, p. 4)
- A2: the hypothesis class has finite VC dimension d (Thm. 2, p. 7)
- A3: samples are drawn independently from their domain's distribution (Sec. 2, p. 4)
- A4: some hypothesis in H has low combined error λ on source and target (Sec. 1, p. 2, Sec. 4.2, p. 8)
- A5: the training set is m labelled points, βm from the target and (1−β)m from the source, each
  labelled by its own domain's function, and the learner returns the exact minimiser of the
  empirical α-error (Sec. 5, p. 8, Thm. 3, p. 10)
- A6: H is symmetric (contains 1 − h for every h) (Lemma 2, p. 6)
- A7: the experimental setting: sentiment of Amazon reviews across product types, bag-of-n-grams
  features, linear classifiers, and λ small enough to ignore (Sec. 7, pp. 13-14)
- A8: N sources, each with its own distribution and labelling function, and domain weights α fixed
  in advance; of m labelled points β_j m come from source j, and the learner returns the exact
  minimiser of the empirical α-weighted error (Sec. 8, p. 15, Thm. 4, p. 16, Thm. 5, p. 17)

## Claims

- C1: For any h, ε_T(h) ≤ ε_S(h) + d1(D_S, D_T) + min of the expected |f_S − f_T| under D_S or
  under D_T, where d1 is the variation divergence [A1] (Thm. 1, p. 5)
- C2: The L1 divergence cannot be accurately estimated from finite samples of arbitrary
  distributions, whereas the H-divergence can for finite-VC H and is never larger than L1
  [A2] (Sec. 4, Sec. 4.1, p. 5)
- C3: With probability 1 − δ over samples of size m, d_H(D, D') ≤ the empirical d_H + 4 sqrt((d
  log 2m + log(2/δ))/m) [A2, A3] (Lemma 1, p. 6)
- C4: The empirical H-divergence follows from the minimum error of a classifier separating the two
  unlabelled samples; exact minimisation is intractable for most classes, but classifiers trained on
  convex surrogates approximate it [A6] (Lemma 2, Sec. 4.1, p. 6)
- C5: With probability 1 − δ over m' unlabelled samples from each domain, every h in H has
  ε_T(h) ≤ ε_S(h) + ½ empirical d_HΔH + 4 sqrt((2d log(2m') + log(2/δ))/m') + λ
  [A1, A2, A3] (Thm. 2, p. 7)
- C6: If λ is large no classifier does well on both domains, so source training cannot be expected
  to give a good target hypothesis; for small λ, source error and unlabelled HΔH-divergence are the
  important quantities [A1, A4] (Sec. 4.2, p. 8)
- C7: |ε_α(h) − ε_T(h)| ≤ (1 − α)(½ d_HΔH(D_S, D_T) + λ) [A1] (Lemma 4, p. 8)
- C8: The empirical α-error concentrates with Pr[deviation ≥ ε] ≤ 2 exp(−2mε²/(α²/β +
  (1−α)²/(1−β))), so the estimate gets less reliable as α moves away from β
  [A1, A3, A5] (Lemma 5, p. 9, p. 10)
- C9: With probability 1 − δ the α-error minimiser has target error at most that of the best target
  hypothesis, plus 4 sqrt(α²/β + (1−α)²/(1−β)) times a VC term of order sqrt(d log m / m), plus
  2(1−α) times (½ empirical d_HΔH + unlabelled VC term + λ) [A1, A2, A3, A5] (Thm. 3, p. 10)
- C10: At the optimal α the bound of C9 is at least as tight as with α = 0 (source only) or α = 1
  (target only), and also than equal weighting of all instances [A1, A2, A3, A5] (Sec. 1, p. 2,
  Sec. 5, p. 10)
- C11: The bound-minimising α is 1 when m_T ≥ D² = d/A² and min(1, ν) otherwise, where A is the
  total source-target divergence term and ν depends on m_T, m_S and D; so it is 0 with no target
  data, 1 with no source data, and β when A = 0 [A1, A2, A3, A5] (Sec. 6, Eq. 2, p. 11)
- C12: With enough target data (m_T ≥ d/A²) using any source data makes the bound worse, however
  much there is; for d = 1,601 and A = 0.715 the threshold is about 3,130 target instances
  [A1, A2, A3, A5] (Sec. 6, p. 11, Fig. 1, p. 12)
- C13: A linear source-vs-target classifier's approximation of the H-distance correlates well with
  the loss from training in one domain and testing in another: more distant sources give higher
  target error [A1, A7] (Sec. 7, p. 12, Sec. 7.2, p. 15, Fig. 3a)
- C14: Empirical test error against α is essentially convex like the bound, and the α that minimises
  the bound also gives low test error; more target data lowers error and raises the best α
  [A1, A7] (Sec. 7.2, p. 15, Fig. 3)
- C15: With enough labelled target data (2,500 instances) using only target data is preferred
  whatever the amount of source data [A1, A7] (Sec. 7.2, p. 15, Fig. 3c)
- C16: With several sources, the minimiser's target error is bounded by the best target error plus a
  term in Σ α_j²/β_j and Σ α_j (2λ_j + d_HΔH(D_j, D_T)), where λ_j is the pairwise joint error;
  the Σ α_j λ_j term can be small even with no single hypothesis good on all heavily weighted
  sources [A1, A2, A3, A8] (Thm. 4, Sec. 8.2, p. 16)
- C17: A second bound uses the divergence between the target and the α-mixture of sources plus that
  mixture's joint error; it needs one hypothesis good on both, and can be much tighter when a
  mixture approximates the target better than any single source
  [A1, A2, A3, A8] (Thm. 5, Sec. 8.3, p. 17, Sec. 8, p. 16)
- C18: Rényi divergence is infinite when source and target supports differ, while HΔH-divergence is
  large only when the differing regions coincide with classifier disagreement regions, so
  distributions can have low HΔH and infinite Rényi divergence [] (Sec. 8.4, p. 18)
- C19: On sentiment classification, non-trivial settings of α perform better than source only,
  target only and equal weighting of instances [A1, A7] (Sec. 1, p. 3)

## Implementation notes

- Divergence estimate: train a source-vs-target classifier on unlabelled data and apply Lemma 2
  (source: Sec. 4.1, p. 6, Sec. 7.2, p. 13).
- The plotted approximation is sqrt((C/m)(α²/β + (1−α)²/(1−β))) + (1−α)ζ with C = 1,601 (source:
  Sec. 7.2, Eq. 3, p. 14). It is not a numerical upper bound on error (source: Sec. 7.2, p. 15).
- Vocabulary: the 1,600 most frequent unigrams and bigrams (source: Sec. 7.1, p. 13).

## Limitations / open questions

- The experiments' data are much too small for Theorem 3 itself to give meaningful numbers, so only
  an approximation is compared (Sec. 7, p. 12).
- Open problems the authors name: tighter data-dependent or other divergence measures than VC-based
  ones, and algorithms that pick the source mixture minimising Theorem 5 (Sec. 9, p. 18).
- Internal inconsistency: Theorem 3's last log term is log(8/δ) in the body (p. 10) and log(4/δ) in
  the appendix (p. 20); Theorems 4 and 5 have different constants and log terms in the body
  (pp. 16-17) than in the appendix (pp. 22-23).
- Open question: λ involves target labels, so how would one tell beforehand that it is small? The
  experiments assume it (Sec. 7.2, pp. 13-14).

## Related

- related [[mansour2009domain]]: generalises the H-divergence bound to other losses and compares the two.
- related [[ganin2016domain]]: DANN takes this H-divergence bound as its motivation.
- related [[zhao2019invariant]]: argues matching feature distributions can raise λ, a term this bound holds fixed.
- related (our setting), untested: between two looks of one game, pixel inputs may barely overlap,
  making the divergence term large for an expressive class; the theory is binary classification with
  fixed input distributions, not a policy that changes the states it sees.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

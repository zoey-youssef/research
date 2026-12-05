---
id: zhao2019invariant
title: On Learning Invariant Representation for Domain Adaptation
authors: [Han Zhao, Remi Tachet des Combes, Kun Zhang, Geoffrey J. Gordon]
year: 2019
venue: ICML 2019 (read as arXiv v2)
url: https://arxiv.org/abs/1901.09453
arxiv: 1901.09453
doi:
pdf_sha256: 9d359c0d73cff25ceb8c8bae52894d7d9d85181de74e98e3343359680490f7cd
tags: [domain-adaptation, domain-invariance, theory, lower-bound, label-shift, conditional-shift, dann]
area: cross-domain-transfer
area2: representation-learning
status: read
read: 2026-12-05
---

# On Learning Invariant Representation for Domain Adaptation

## TL;DR

Aligned source and target features plus low source error do not guarantee low target error. The
paper gives an upper bound with a labelling-function shift term, and a lower bound on joint error
when label distributions differ more than the aligned features do.

## Problem

Domain-invariant representation methods ([[ganin2016domain]]) minimise source error and a feature
divergence, justified by the Ben-David bound ε_T ≤ ε̂_S + ½ d_HΔH + λ* + sample terms, where λ* is
the best joint error. Are the first two terms enough? (Sec. 1, p. 2, Thm. 2.1, p. 4).

## Method

- Setting: a domain is an input distribution D and a labelling function f: X → [0,1]; representation
  g: X → Z, hypothesis h on Z; error is E|h − f|. d_H(D, D') = sup over supports A of hypotheses of
  |Pr_D(A) − Pr_D'(A)| (no factor 2) (Sec. 2, pp. 3-4).
- **Counterexample** (Sec. 4.1, p. 6, Fig. 1): D_S = U(−1,0), D_T = U(1,2), threshold labels; the
  piecewise shift g maps both to U(0,1), where the two labellings are complementary.
- **Upper bound** (Thm. 4.1, p. 7; proofs App. A, pp. 17-20), with
  H̃ = {sgn(|h − h'| − t) : h, h' in H, t in [0,1]}.
- **Lower bound** (Sec. 4.3, pp. 9-11): data-processing inequality on X → Z → Ŷ plus the triangle
  inequality of the Jensen-Shannon (JS) distance d_JS = sqrt(D_JS).
- **Experiments**: DANN with gradient reversal between MNIST, USPS and SVHN digits, target test
  accuracy over training (Sec. 5, pp. 11-12; App. C, p. 21).

## Assumptions

- A1: binary labels and a hypothesis class with values in [0,1] (or {0,1}) (Sec. 2, p. 3, Thm. 4.1, p. 7)
- A2: unsupervised domain adaptation: labelled i.i.d. source samples and unlabelled i.i.d. target samples (Sec. 2.1, p. 3)
- A3: the lower bound's labels are a deterministic function Y = f(X) in {0,1} in each domain and the prediction Ŷ is in {0,1} (Lemma 4.7, p. 10, Sec. 2, p. 3)
- A4: one hypothesis h on Z is shared by both domains, with X → Z → Ŷ a Markov chain (Sec. 4.3, p. 10)
- A5: the label-marginal JS distance is at least the feature-marginal JS distance, d_JS(D_S^Y, D_T^Y) ≥ d_JS(D_S^Z, D_T^Z) (Thm. 4.3, p. 11)
- A6: source and target samples each of size n (Thm. 4.2, p. 9)
- A7: digit experiments: 10 classes, 16×16 grayscale inputs, a small 2-conv-layer network, DANN (Sec. 5, p. 11)
- A8: the Theorem 2.1 background bound needs a class of finite VC dimension d (Thm. 2.1, p. 4)

## Claims

- C1: A constant representation makes any distance between source and target feature distributions zero, yet domains exist where every h on it has target error at least 1/2 [A1] (Sec. 4, p. 5)
- C2: In the 1-D example some h has zero error on both domains in input space, but after a g that aligns the two feature distributions exactly, every h has ε_S + ε_T = 1, so lower source error means higher target error; λ* goes from 0 to 1 [A1, A4] (Sec. 4.1, p. 6, Fig. 1)
- C3: For any H of [0,1]-valued functions and any h: ε_T(h) ≤ ε_S(h) + d_H̃(D_S, D_T) + min{E_{D_S}|f_S − f_T|, E_{D_T}|f_S − f_T|} [A1] (Thm. 4.1, p. 7)
- C4: Finite-sample form: ε_T(h) ≤ ε̂_S(h) + d_H̃(D̂_S, D̂_T) + 2 Rad_S(H) + 4 Rad_S(H̃) + the same min term + O(sqrt(log(1/δ)/n)) [A1, A2, A6] (Thm. 4.2, p. 9)
- C5: Under covariate shift (same P(Y|X)) the third term vanishes, so matching marginals with small source error suffices; in general the labelling functions must also be close [A1] (Sec. 4.2, p. 8)
- C6: The third term does not depend on H, unlike λ*; the authors state their bound is tighter than Theorem 2.1 on the Fig. 1 input-space example (min term 1/2 vs λ* = 1 for the class "0 on an interval") [A1, A8] (Sec. 4.2, p. 8)
- C7: For binary deterministic labels, d_JS(D^Y, D^Ŷ) ≤ sqrt(ε(h∘g)), hence d_JS(D_S^Y, D_T^Y) ≤ d_JS(D_S^Z, D_T^Z) + sqrt(ε_S(h∘g)) + sqrt(ε_T(h∘g)) [A1, A3, A4] (Lemma 4.7, Lemma 4.8, p. 10)
- C8: ε_S(h∘g) + ε_T(h∘g) ≥ ½ (d_JS(D_S^Y, D_T^Y) − d_JS(D_S^Z, D_T^Z))²; so with exactly invariant features and differing label marginals the joint error is bounded away from zero [A1, A3, A4, A5] (Thm. 4.3, p. 11)
- C9: The same lower bound holds with separate source and target encoders g_S, g_T, so asymmetric encoders do not help when label marginals differ [A1, A3, A5] (Sec. 4.3, p. 11)
- C10: When label marginals differ significantly, minimising the feature divergence and source error "will only increase the target error" (the authors' reading of the lower bound) [A1, A3, A4, A5] (Sec. 4.3, p. 11)
- C11: The lower bound is not tight: in the Sec. 4.1 example both JS distances are 0, so it gives 0 while the joint error is 1 [A1, A3, A4] (Sec. 4.3, p. 11)
- C12: On four DANN tasks among MNIST, USPS and SVHN, target accuracy rises rapidly, in under 10 iterations, and declines after its peak (negative least-squares slope) while source training accuracy keeps rising; the authors conclude over-training the features and discriminator can hurt when label distributions differ [A2, A7] (Sec. 5, p. 12, Fig. 3)
- C13: With the MNIST source artificially label-unbalanced (70% of digits 0-4 removed; or 70% of zeros and all classes above 2 removed, target restricted to match the classes), DANN's target accuracy falls over training and stays below no adaptation; mean of 5 seeds [A2, A7] (App. C, p. 21, Fig. 4)
- C14: The authors suggest adaptation methods should also align label distributions, or conditional distributions, when learning invariant representations (a recommendation, not tested) [] (Sec. 1, p. 2, Sec. 6, p. 13)

## Implementation notes

- Network: two 5×5 conv layers (10 and 20 channels), a 1280-unit layer to 100 units, 10-way softmax; discriminator takes the conv output, 500 × 100 fully connected, one output (source: Sec. 5, pp. 11-12)
- Optimiser, learning rate, batch size, adaptation weight and what one "training iteration" is are not stated (source: Sec. 5, pp. 11-12)
- Figure 3 readings (approximate): USPS→MNIST peak ≈ .55, end ≈ .50, no adaptation ≈ .45; USPS→SVHN ≈ .217, ≈ .20, ≈ .19; SVHN→MNIST ≈ .61, ≈ .56, ≈ .56; SVHN→USPS ≈ .59, ≈ .50, ≈ .52, with the highest point near iteration 15, later than the rapid rise (source: Fig. 3, p. 12)
- Before aligning features across games, measure the action (label) marginals per game: C8's right side can be computed from them and the encoder's feature divergence, and a large gap warns against forcing invariance (source: assumption)
- Games differ in which actions exist and how often they fire, and often in the state-to-action rule itself (conditional shift), so both failure modes are plausible for cross-game transfer (source: assumption)

## Limitations / open questions

- The authors leave open which feature maps reduce conditional shift and when label distributions can be aligned without target labels (Sec. 6, p. 13)
- The upper bound's min term needs both labelling functions, so it can't be computed from unlabelled target data (reader's note) (Thm. 4.1, p. 7)
- Reader's check on C6: with h = 0 on an interval and 1 elsewhere, taking the interval [1.5, 2] gives target error 0 and source error 0.5, so λ* ≤ 0.5 for that class, not 1; the tighter-bound example doesn't hold as written (p. 8, p. 6)
- Reader's check: footnote 1 drops the factor 2 from d_H, yet Theorem 2.1 keeps ½ d_HΔH, which would halve that term relative to Ben-David's bound (p. 3, p. 4)
- C10 is stronger than C8: a lower bound on joint error does not show that target error rises monotonically (reader's note) (p. 11)
- In Fig. 3, USPS→MNIST and USPS→SVHN stay above no adaptation despite the decline; no run isolates label shift as the cause there (figure reading) (p. 12)
- Binary-label theory against 10-class experiments (p. 3, p. 11)
- Open question: for domain generalisation with no target data (our setting) the bounds apply per source-target pair but no multi-source statement is given

## Related

- contradicts [[ganin2016domain]]: low source error and domain-indistinguishable features can coexist with high target error
- related [[arjovsky2020invariant]]: independently argues marginal feature matching fails under label shift
- Mansour et al. 2009 (mansour2009domain, same batch): discrepancy-distance bounds cited as the general-loss counterpart
- related [[kirk2023survey]]: shift between train and test contexts is the RL form of this problem

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

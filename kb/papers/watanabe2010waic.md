---
id: watanabe2010waic
title: "Asymptotic Equivalence of Bayes Cross Validation and Widely Applicable Information Criterion in Singular Learning Theory"
authors: [Sumio Watanabe]
year: 2010
venue: JMLR 11:3571-3594, 2010
url: https://jmlr.org/papers/v11/watanabe10a.html
arxiv: 1004.2316
doi:
pdf_sha256: d9675fff30dbc348b15349560837a4510f1adfb6789048273abfc031ec3ae714
tags: [theory, singular-learning-theory, model-selection, cross-validation, bayesian]
area: maths-foundations
area2: generalization
status: read
read: 2026-12-17
---

# Asymptotic Equivalence of Bayes Cross Validation and Widely Applicable Information Criterion in Singular Learning Theory

<!-- Cited pages are PDF pages: PDF p. 7 is printed p. 3577. -->

## TL;DR

For Bayesian models, including singular ones such as neural networks, leave-one-out cross-
validation and WAIC (computed from training data alone) are asymptotically the same number. At
β = 1 their error plus the true generalisation error equals 2λ/n up to o_p(1/n).

## Problem

How well will a fitted model predict new data? For regular models (one best parameter, curved
loss around it) leave-one-out cross-validation was known to match the classical AIC criterion.
Many learning machines, including neural networks and mixtures, are singular: many parameters
give the same distribution, the classical theory fails, and the behaviour of cross-validation
there was unknown (Sec. 1, pp. 1-2).

## Method

### Setup

- Data X_1..X_n drawn i.i.d. from a true density q; model p(x|w), parameters w in W ⊂ R^d, prior
  φ(w); posterior raised to an inverse temperature β (β = 1 is ordinary Bayes); prediction is the
  posterior average of p(x|w) (Eq. 1-2, Sec. 2.1, p. 3).
- Generalisation loss B_gL(n) is minus the expected log of that prediction on new data; training
  loss B_tL(n) is the same on the training data (Eq. 3-4, p. 4).
- A true distribution is "regular" for a model if the best parameter is a single point with
  positive definite Hessian, otherwise "singular"; "realizable" if the model can express it
  exactly (Sec. 2.2, p. 6).

### Architecture and sizes

- WAIC(n) = B_tL(n) + (β/n) V(n), where the functional variance V(n) is the sum over training
  points of the posterior variance of log p(X_i|w) (Eq. 5-6, p. 4).
- Cross-validation loss C_vL(n): minus the mean log predictive density of each X_i under the
  posterior fitted without it (Eq. 16-17, p. 8).
- λ, the real log canonical threshold: minus the largest pole of the zeta function
  ∫K(w)^z φ(w) dw, K(w) the average log-likelihood ratio; a model-geometry constant that equals
  d/2 in the regular realizable case (Eq. 29, pp. 13-14). ν, the singular fluctuation, is the
  limit of (β/2) E[V(n)] (Eq. 30, p. 14).

### Objective

- none

### Training and compute

- Illustration only: a network y = Σ a_h tanh(b_h·x) with x, y in R^3, fitted model H = 3 units
  (18 parameters), true H = 1; n = 200; 100 training sets; posterior by Metropolis sampling, 10
  chains per set of 100,000 iterations, 2,000 parameter samples per set (Sec. 5.4, pp. 19-20).

### Design choices

- Prove both quantities are expansions in the derivatives of one generating function of the
  posterior (the "functional cumulants"), then compare term by term (C1) (Sec. 4, pp. 9-13).

## Assumptions

- A1: Training and test samples are independent draws from one true distribution (Sec. 2.1, p. 3)
- A2: The parameter set is compact with non-empty interior and analytic boundary, and the prior is
  a non-negative analytic function times a positive smooth one (Sec. 2.3.1, pp. 6-7)
- A3: The log-likelihood ratio f(x,w) depends analytically on w as a function with finite s-th
  moment, s ≥ 8 (Sec. 2.3.1, p. 7)
- A4: E[f] ≥ c E[f^2] near the optimal parameters; automatic if the truth is regular for or
  realizable by the model, and not always true otherwise (Eq. 13, Sec. 2.3.1, p. 7)
- A5: A parameter minimising the expected log loss exists and all minimisers give the same
  density (Sec. 2.2, p. 5)
- A6: The posterior averages are computed exactly, or precisely enough (Sec. 5.2, p. 17)
- A7: The number of samples n is large: statements are asymptotic (Sec. 3, p. 9)

## Claims

- C1: For any 0 < β < ∞, C_vL = −Y1 + ((2β−1)/2) Y2 − ((3β²−3β+1)/6) Y3 + O_p(1/n²) and WAIC is
  the same except that the Y3 coefficient is −1/6, Y_k being the k-th functional cumulants
  [A1, A2, A3, A4, A5, A7] (Thm. 1, p. 11)
- C2: Hence C_vL = WAIC + O_p(n^(-3/2)) for any β, and + O_p(n^(-2)) for β = 1; the leading
  differences are ((β−β²)/2) Y3, and (1/12) Y4 at β = 1
  [A1, A2, A3, A4, A5, A7] (Sec. 4.2, p. 13)
- C3: So model selection and hyperparameter optimisation by cross-validation or by WAIC are
  asymptotically equivalent, also for singular models [A1, A2, A3, A4, A5, A7]
  (Abstract, Sec. 6, p. 22)
- C4: lim n E[C_v] = (λ−ν)/β + ν, and generalisation error plus cross-validation error is
  (β−1) V(n)/n + 2λ/(βn) + o_p(1/n) [A1, A2, A3, A4, A5, A7] (Thm. 2, p. 15)
- C5: At β = 1 the sum B_g + C_v is 2λ/n + o_p(1/n), a non-random leading term, so a training set
  with smaller cross-validation error has larger generalisation error, and the two have equal
  variances [A1, A2, A3, A4, A5, A7] (Eq. 34, Sec. 4.3, pp. 15-16)
- C6: At β = 1, minimising cross-validation (or WAIC) lowers the generalisation loss on average but does not
  ensure the minimum generalisation loss [A1, A2, A3, A4, A5, A7] (Sec. 5.5, p. 22)
- C7: Importance-sampling leave-one-out (one posterior, reweighted) equals refitting n posteriors
  when the posterior is exact, and is then equivalent to WAIC; with a poor approximation the
  three may differ [A1, A2, A3, A4, A5] (Sec. 5.2, p. 17)
- C8: At β = 1, the deviance information criteria DIC1 and DIC2 in general do not match the Bayes
  generalisation error on average when the truth is singular for or unrealizable by the model; in
  the regular realizable case DIC1, DIC2, cross-validation and WAIC agree on average
  [A1, A2, A3, A4, A5, A7] (Sec. 5.3, pp. 18-19)
- C9: In the network experiment (errors relative to the true density's loss) average ± std were:
  generalisation 0.0264 ± 0.0120, importance-sampling cross-validation (CV2; exact refitting
  was not run) 0.0298 ± 0.0137, WAIC 0.0278 ± 0.0134,
  training −0.0511 ± 0.0165, DIC1 −35.1077 ± 19.1350, DIC2 0.0415 ± 0.0235, generalisation +
  cross-validation 0.0562 ± 0.0071 [A1, A6] (Table 2, p. 21)
- C10: Over the 100 training sets, CV2 and WAIC correlate at 0.996, while each
  correlates negatively with the generalisation error (−0.854 and −0.873) [A1, A6]
  (Table 3, p. 21)
- C11: The experiment's estimates λ ≈ 5.6 and ν(1) ≈ 7.9 are not the d/2 = 9 of a regular model,
  and ν'(1) ≈ 3.6 is not 0 [A1, A6] (Sec. 5.4, p. 20)
- C12: Training loss plus a known constant 2ν/n (an AIC-like estimate) had larger variance than
  CV2 or WAIC in the experiment [A1, A6] (Sec. 5.4, p. 20)

## Implementation notes

- The experiment's noise level is σ = 0.1, inputs x ~ N(0, 2²I), prior N(0, 10²I) (treated as
  effectively compact), Metropolis proposal N(0, 0.005²I), acceptance about 0.35
  (source: Sec. 5.4, pp. 19-20)

## Limitations / open questions

- Asymptotic only: no finite-n error bounds (Sec. 4, pp. 11-15)
- Several facts used (limits of n E[B_g], n E[B_t] and of the variance) are proved in the
  author's earlier papers, not here (Lemma 1, p. 7, Lemma 3, p. 14)
- With a non-compact parameter set posterior averages can have infinite variance
  (Sec. 5.2, p. 17)
- λ and ν are unknown when the truth is both singular for and unrealizable by the model, and
  little is known about ν in general (Sec. 4.3.1, p. 14, Sec. 5.5, p. 22)
- The experiment uses a prior without compact support, which the theorems exclude
  (Sec. 5.4, p. 20)

## Related

- related (our setting): none (untested). WAIC and leave-one-out need samples from a Bayesian
  posterior over the weights and independent data points; our agents are single networks trained by
  gradient steps on correlated game experience.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: peters2016causal
title: "Causal inference using invariant prediction: identification and confidence intervals"
authors: [Jonas Peters, Peter Bühlmann, Nicolai Meinshausen]
year: 2016
venue: Journal of the Royal Statistical Society, Series B 2016
url: https://arxiv.org/abs/1501.01332
arxiv: 1501.01332
doi: 10.1111/rssb.12167
pdf_sha256: c3b8a1cb63a666f3cd598cdab4ce56d11a59f08df270c96072e746d35f6156b1
tags: [causal-discovery, invariance, invariant-prediction, confidence-intervals]
area: maths-foundations
area2: generalization
status: read
read: 2026-12-19
---

# Causal inference using invariant prediction: identification and confidence intervals

## TL;DR

Invariant causal prediction: keep every predictor set whose conditional model of the target is not
rejected as differing across environments, and intersect them; the result contains only causal
predictors with probability 1 − α, with identifiability results for Gaussian structural models.

## Problem

Causal discovery usually needs a known graph structure or identifiability assumptions and gives no
valid confidence statements; a causal model predicts the same under interventions, a non-causal one
may not (Abstract, Sec. 1, pp. 1-4).

## Method

### Setup

- i.i.d. samples of predictors X ∈ R^p and a target Y from several environments (observational,
  interventional or otherwise different), intervention targets unknown (Sec. 1.1, p. 3, Sec. 1.2,
  p. 4).

### Architecture and sizes

- Linear model Y = μ + Xγ* + ε, support S* (Assumption 1 in Sec. 2, p. 5). No learned network.

### Objective

- For each subset S test H0,S: some γ and noise distribution fit every environment. Estimate Ŝ as
  the intersection of accepted sets; the confidence set for γ* is the union of the accepted sets'
  intervals (Eq. 12-14, Sec. 3, p. 10).
- Method I: Chow test of each environment against the rest, Bonferroni over environments; Gaussian
  errors (Sec. 3.1, p. 13). Method II: one pooled regression, then t-test and F-test on residual
  means and variances per environment; faster and approximate (Sec. 3.1, p. 14).

### Training and compute

- Brute force over subsets grows super-exponentially; prescreen variables or bound the set size
  (Sec. 3.4, p. 16).
- Simulations: 100 random linear Gaussian SEM settings, 1,000 datasets each; 100 to 500 samples per
  environment, 5 to 40 nodes (Sec. 7.1, p. 27, App. G, p. 51). Yeast: 6,170 genes, 160
  observational and 1,479 single-deletion samples (Sec. 7.2, p. 31). Education: 4,739 pupils
  (Sec. 7.3, p. 35). Hardware and time: not stated.

### Design choices

- Use only invariance of Y given X_S, not the intervention targets or a graph (Sec. 1.2, p. 4).
- Pool environments for the coefficient intervals: more power, fewer identifiable predictors when
  environments are merged (C5) (Sec. 3.2, pp. 14-15).
- Gene study: L2-boosting preselects 10 candidates, sets of size at most 3, Method II, three folds
  of interventions, and no prediction unless some set has p-value above 0.1 (Sec. 7.2, p. 32).

## Assumptions

- A1: invariant prediction: a vector γ* exists with Y = μ + Xγ* + ε in every environment, ε
  independent of X_S*, mean zero, finite variance and the same distribution everywhere
  (Sec. 2, p. 5)
- A2: samples are independent, i.i.d. within each known environment (Sec. 3.1, p. 12)
- A3: the test of each H0,S has level α (and the interval level 1 − α) (Thm. 1, p. 11)
- A4: no intervention acts on Y, and Y's causal mechanism and error distribution do not change
  (Prop. 1, p. 7, Sec. 6.2, p. 25)
- A5: the data come from a linear Gaussian acyclic SEM with all variables observed (Sec. 4.1, p. 17)
- A6: generic model: all non-zero parameters drawn from a density, the youngest parent of Y has an
  edge from every other parent, and it is the one intervened variable, by a do-value other than its
  mean or a noise change with E(A²) ≠ 1 or a non-zero mean shift (Thm. 3, pp. 20-21)
- A7: hidden-variable setting: Y = Xγ* + g(H, ε), linear in X with the hidden variables' effect
  additive, and a binary instrument I, independent of the other noise and with no direct effect
  on Y (Sec. 5, Eq. 23, pp. 21-22)
- A8: the distribution is faithful to the graph augmented with an environment variable
  (Prop. 5, App. C, p. 45)
- A9: design matrices have full rank and errors are Gaussian, for Method I's test (Sec. 3.1, p. 13)
- A10: linear Gaussian SEM simulations with one observational and one noise-intervention
  environment, which also changes the linear coefficients with probability 1/3
  (Sec. 7.1, p. 27, App. G, pp. 50-51)
- A11: a linear acyclic SEM in which Y's noise is independent of its ancestors' noise, so no hidden
  confounding of Y (Prop. 1, p. 7)

## Claims

- C1: In a linear SEM whose environments intervene on variables other than Y (do- or
  soft-interventions), the parents of Y satisfy the invariance assumption
  [A4, A11] (Prop. 1, p. 7)
- C2: The identifiable predictors S(E) are a subset of S*, grow as environments are added, and are
  empty with a single environment [A1] (Sec. 2.1, p. 9)
- C3: With level-α tests, P(Ŝ ⊆ S*) ≥ 1 − α, and with valid intervals the set for γ* has coverage
  at least 1 − 2α, for any set of environments [A1, A2, A3] (Thm. 1, p. 11)
- C4: Coverage still holds if environments are misgrouped as mixtures, or if one observational
  dataset is split by any function of a non-descendant of Y; pooling can lose identifiability, and
  what splitting identifies is left open [A1, A2, A3] (Sec. 3.2, Sec. 3.3, pp. 14-15)
- C5: All parents of Y are identified in a linear Gaussian SEM if every other variable has a single
  do-intervention to a value other than its mean, or a single noise intervention that changes its
  second moment (or shifts it), or under simultaneous noise interventions on all of them whose
  factors have densities, finite second moments and are independent of each other and of all other
  variables (or the corresponding shifts) [A4, A5] (Thm. 2, p. 19)
- C6: These conditions matter: a do-value equal to the mean, or a noise factor with E(A²) = 1 under
  the variance-only test, can leave the empty set accepted [A5] (Sec. 4.3, p. 20)
- C7: Generically, one intervention on the youngest parent of Y identifies all parents, with
  probability one, if it is a do-intervention to a value other than its mean, or a noise
  intervention with E(A²) ≠ 1 (finite) or a non-zero mean shift [A4, A5, A6] (Thm. 3, pp. 20-21)
- C8: With hidden confounding, testing that the residual distribution is the same across instrument
  values keeps P(Ŝ ⊆ S*) ≥ 1 − α [A3, A7] (Prop. 2, p. 23)
- C9: If the instrument only adds a full-rank-covariance, mean-zero shift to X, γ* and S* are
  identified, even for multivariate X and no shift in E(X|I), given a test with power one
  [A3, A7] (Prop. 3, p. 23)
- C10: In nonlinear models S is invariant iff Y given X_S has the same conditional distribution in
  all environments, and valid tests give the same coverage; suitable tests are not developed
  [A2, A3, A4] (Sec. 6.1, pp. 24-25)
- C11: Under model violations S(E) still contains only ancestors of Y (no descendants), given a
  faithful augmented graph; with Y intervened on, no set is invariant
  [A8] (Prop. 5, App. C, pp. 44-45, Sec. 6.3, p. 26)
- C12: If prescreening keeps S* with probability 1 − α, searching only subsets of it keeps coverage
  at least 1 − 2α [A1, A3] (Sec. 3.4, p. 16)
- C13: In simulations the method keeps the familywise error rate at or below 0.05, while GES, GIES,
  LiNGAM and regressions reach 0.4 or higher [A10] (Sec. 7.1, p. 31, Fig. 5, p. 30)
- C14: Exact recovery of the parents: of 100 settings the best method was LiNGAM in 54, invariant
  prediction in 23, GIES with known targets in 14 and GES in 3 [A10] (Sec. 7.1, p. 31)
- C15: On the yeast data Method II's 8 significant effects include 6 true ones; among each method's
  8 strongest effects Method I has 6, GIES 2, IDA 2 and marginal correlation 1 and 2
  (observational, pooled), where random guessing gives 2 at its 95% quantile [A1, A2, A4] (Table 1, Sec. 7.2, p. 34)
- C16: Under varied preselection, cutoffs and subsample counts, the gene study's true-positive rate
  stayed above random guessing (0.43 to 1.00, on as few as 1 decision) [A1, A2, A4]
  (Sec. 7.2, p. 34)
- C17: In the education data, only the test score (positive) and the father lacking a college
  degree (negative) have 90% intervals excluding zero [A1, A2, A4] (Fig. 7, Sec. 7.3, p. 36)

## Implementation notes

- R package InvariantCausalPrediction (source: Sec. 1.4, p. 5).
- Method II's two p-values are combined by twice the smaller (source: Sec. 3.1, p. 14).
- The search can stop once the empty set is accepted, or two accepted sets are disjoint (source:
  Sec. 3.4, p. 16).
- Logistic regression: test equal residual means across environments (source: Sec. 3.1, p. 14).
- "True positive" in the gene study: the deletion moves the target outside the 1% tails of its
  observational distribution; about 9.2% of pairs qualify (source: Sec. 7.2, p. 31).

## Limitations / open questions

- The result can be empty: it makes no causal claim where the environments do not differ enough
  (Sec. 3, p. 11, Sec. 3.3, p. 15).
- Tests for nonlinear and feedback models, and efficient computation, are left open (Sec. 8, p. 37).
- The authors expect the model to be violated in the gene data and add the goodness-of-fit cutoff to
  guard against it (Sec. 7.2, p. 32).
- Internal inconsistency: the sensitivity text describes a cutoff of 0.1 "instead of 0.01" and then
  0.01 instead of 0.1; the default given earlier is 0.1 (pp. 32, 34).
- Internal inconsistency: the four best-method counts in C14 sum to 94 of 100 settings (p. 31).
- Open question: App. G says the simulated intervention set can include Y, which breaks A4; how
  those settings were scored is not stated (p. 51).
- arXiv v3 (24 Nov 2015) was read; the journal version was not compared.

## Related

- related [[arjovsky2020invariant]]: IRM carries invariant prediction to learned representations.
- related (our setting), untested: ports or looks of one game are environments in this sense, but
  pixels are not causal variables and a policy's own actions change the data, so the guarantees do
  not transfer as stated.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

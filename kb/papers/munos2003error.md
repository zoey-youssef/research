---
id: munos2003error
title: Error Bounds for Approximate Policy Iteration
authors: [Rémi Munos]
year: 2003
venue: ICML 2003
url: https://cdn.aaai.org/ICML/2003/ICML03-074.pdf
arxiv:
doi:
pdf_sha256: e8ec2b6b1de39c6c53bea3167ec45d14324f3e93c941272bff88878a3cb8e4da
tags: [error-propagation, approximate-policy-iteration, concentrability, lp-bounds, bellman-residual, linear-function-approximation, theory]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Error Bounds for Approximate Policy Iteration

## TL;DR

Replaces the sup-norm loss bound of approximate policy iteration by bounds in weighted quadratic
norms of the evaluation error or Bellman residual, under policy-dependent state distributions, and
applies them to linear Bellman-residual and TD policy evaluation under a bounded-density condition.

## Problem

The known API bound (Bertsekas and Tsitsiklis 1996) is limsup ||V* - V^pi_k||_inf <=
2 gamma/(1-gamma)^2 sup_k ||V_k - V^pi_k||_inf (Eq. 1, p. 2), but most approximators minimise a
weighted quadratic norm, and norm equivalence costs a factor sqrt(N) for N states (p. 2).

## Method

- API: evaluate pi_k by V_k, then take pi_{k+1} greedy with respect to V_k (Sec. 1, p. 1).
- e_k = V_k - V^pi_k, g_k = V^pi_{k+1} - V^pi_k, loss l_k = V* - V^pi_k, residual
  b_k = V_k - T^pi_k V_k (App. A, p. 6).
- Componentwise recursion (Lemmas 2-4, p. 6): l_{k+1} <= gamma P^pi* l_k +
  gamma [P^pi_{k+1} (I - gamma P^pi_{k+1})^-1 (I - gamma P^pi_k) - P^pi*] e_k, with
  (I - gamma P^pi_k) e_k = b_k giving the residual form (Eq. 12, Eq. 13).
- Taking limsup and absolute values gives two stochastic matrices (Cor. 1 and 2, p. 7); Jensen
  turns them into the distributions of Theorem 1 (p. 7):
  Q_k = (1-gamma)^2/2 (I - gamma P^pi*)^-1 [P^pi_{k+1} (I - gamma P^pi_{k+1})^-1 +
  P^pi* (I - gamma P^pi_k)^-1], and
  Q~_k = (1-gamma)^2/2 (I - gamma P^pi*)^-1 [P^pi_{k+1} (I - gamma P^pi_{k+1})^-1
  (I + gamma P^pi_k) + P^pi*] (Thm. 1, p. 2).
- Linear evaluation V_alpha = Phi alpha, fitted under a distribution rho_k, three ways: best
  projection of V^pi_k; quadratic residual (QR) solution, minimising ||V_alpha - T^pi_k
  V_alpha||_rho_k; TD solution, the fixed point of Pi_rho_k T^pi_k (Eq. 4, Eq. 5, Sec. 3.1, p. 3).
- Candidate rho_k: steady state of pi_k; a constant mu_bar; the restart mixture rho^lambda =
  (1-lambda) mu_bar (I - lambda P^pi_k)^-1; the convex mixture rho^delta = (1-delta) mu_bar +
  delta steady-state (pp. 3-4).

## Assumptions

- A1: discounted infinite-horizon MDP with N states, finitely many actions and gamma in [0,1);
  Remark 1 says the analysis carries over to continuous spaces (Sec. 1, p. 1, p. 4)
- A2: each pi_{k+1} is exactly greedy for V_k, using the true rewards and transitions
  (Sec. 1, p. 1)
- A3: approximation hypothesis: for every policy pi, inf_alpha ||V_alpha - V^pi||_rho_pi <= eps
  (Sec. 3.1, p. 4)
- A4: uniform stochasticity: P^pi(i,j) <= C mu_bar(j) for all policies, i and j; always true with
  uniform mu_bar and C = N (Eq. 8, p. 4)
- A5: linear function class with linearly independent features (Sec. 3.1, p. 3)
- A6: V_k is the exact quadratic-residual minimiser in the rho_k norm (Sec. 3.2, p. 4)
- A7: V_k is the exact TD fixed point, which exists only if I - gamma Pi_rho_k P^pi_k is
  invertible (Sec. 3.3, p. 5)
- A8: each policy has a steady-state distribution rho_bar_pi (Sec. 3.1, p. 3)
- A9: every steady-state distribution is bounded below: rho_bar_pi >= mu_bar / kappa
  (Thm. 3, p. 6)

## Claims

- C1: For any distribution mu: limsup ||V* - V^pi_k||_mu <= 2 gamma/(1-gamma)^2 limsup
  ||V_k - T^pi_k V_k||_mu_k, with mu_k = mu Q_k [A1, A2] (Thm. 1, Eq. 2, p. 2)
- C2: For any distribution mu: limsup ||V* - V^pi_k||_mu <= 2 gamma/(1-gamma)^2 limsup
  ||V_k - V^pi_k||_mu~_k, with mu~_k = mu Q~_k [A1, A2] (Thm. 1, Eq. 3, p. 2)
- C3: The quadratic-norm result is stronger than the sup-norm bound, which follows from C2
  [A1, A2] (p. 2)
- C4: Under uniform stochasticity, mu_k <= C mu_bar, whatever the policies [A1, A4]
  (Lemma 1, p. 4, p. 7)
- C5: The QR solution has residual ||V_k - T^pi_k V_k||_rho_k <= |||I - gamma P^pi_k|||_rho_k eps
  [A1, A3, A5, A6] (Eq. 6, p. 4)
- C6: QR solution with rho^lambda, lambda in [0,1): limsup ||V* - V^pi_k||_inf <=
  2 gamma/(1-gamma)^2 sqrt(C/(1-lambda)) (1 + gamma sqrt(min(C/(1-lambda), 1/lambda))) eps
  [A1, A2, A3, A4, A5, A6] (Thm. 2, p. 5)
- C7: QR solution with rho^delta, delta in [0,1): limsup ||V* - V^pi_k||_inf <=
  2 gamma/(1-gamma)^2 sqrt(C/(1-delta)) (1 + gamma sqrt(C)) eps
  [A1, A2, A3, A4, A5, A6, A8] (Thm. 2, p. 5)
- C8: With rho_k the steady state of pi_k, |||P^pi_k||| = 1 in its norm and the TD error obeys
  ||V_k - V^pi_k|| <= eps/(1-gamma) [A1, A3, A5, A7, A8] (Eq. 11, p. 5)
- C9: With another rho_k the TD error is hard to bound: eigenvalues of Pi_rho_k P^pi_k close to
  1/gamma can make ||e_k|| and the Bellman residual arbitrarily large relative to eps (examples
  said easy to build, none shown) [A1, A3, A5, A7] (Sec. 3.3.1, p. 5)
- C10: The paper believes TD is in general less stable and predictable than QR for policy
  iteration, though TD may be preferable in model-free RL where unbiased estimates of the QR
  system must come from observed data [A1, A5] (Sec. 3.3.1, p. 6)
- C11: TD solution with steady-state rho_k: limsup ||V* - V^pi_k||_inf <=
  2 gamma/(1-gamma)^3 sqrt(kappa C) eps [A1, A2, A3, A4, A5, A7, A8, A9] (Thm. 3, p. 6)
- C12: The bounds of C6, C7 and C11 do not depend on the number of states
  [A1, A2, A3, A4, A5] (Sec. 4, p. 6)

## Implementation notes

- QR solves A alpha = b with A = Phi^T (I - gamma P)^T D_rho (I - gamma P) Phi and
  b = Phi^T (I - gamma P)^T D_rho r; the paper says A is invertible
  (source: Eq. 4, p. 3)
- TD solves A alpha = b with A = Phi^T D_rho (I - gamma P) Phi and b = Phi^T D_rho r; A need not
  be invertible (source: Eq. 5, p. 3)
- Estimating the QR system without bias from sampled transitions is not covered here; a single
  next-state sample per state biases the squared residual (source: assumption)
- The paper has no experiments (source: Sec. 4, p. 6)

## Limitations / open questions

- The bounds are asymptotic (limsup); no finite-iteration or finite-sample statement is given
  (Thm. 1, p. 2).
- mu_k and mu~_k depend on the unknown pi* and on pi_k, pi_{k+1} (p. 4 calls mu_k "rather
  unknown").
- With uniform mu_bar, C = N whenever a transition is deterministic (reader's inference from
  Eq. 8, p. 4); a useful bound needs C much smaller than N (p. 4).
- Remark 2 states without proof a weaker condition giving mu_k <= C1 C2^2 mu from bounded
  incoming probabilities (p. 4).
- Internal inconsistency: the introduction pairs mu_k with the approximation error (p. 2);
  Theorem 1 pairs mu_k with the residual and mu~_k with the error (p. 2).
- Reader's note: the proof of Lemma 1 says the whole resolvent (1-gamma)(I - gamma P)^-1 is
  below C mu_bar, which fails for its identity term; the lemma still holds because every term of
  Q_k and Q~_k contains at least one transition matrix (p. 7).
- Reader's objection to C1 and C2, not checked by anyone else: Corollary 1 puts the limsup
  inside (I - gamma P^pi*)^-1, but Corollary 2 and Theorem 1 evaluate the whole matrix and the
  errors at the same k (p. 7). The recursion mixes errors of earlier iterations, so that step is
  not justified when policies keep changing. It does not affect bounds that use one eps and one
  dominating distribution for all iterations (C6, C7, C11), nor is a counterexample given here.
- Where it is used: Antos et al. 2008 (antos2008learning, not on main yet) builds its fitted
  policy iteration analysis on this recursion (reader's inference); Munos 2007 (munos2007bounds,
  not on main yet) is the value iteration counterpart; Farahmand, Munos and Szepesvari 2010
  (farahmand2010propagation, not on main yet) refines the API propagation with per-iteration
  weights. farahmand2011action (not on main yet) inherits this line through them
  (reader's inference).

## Related

- Munos 2007 (munos2007bounds, not on main yet): Lp analysis of approximate value iteration.
- Farahmand 2010 (farahmand2010propagation, not on main yet): later, finer API and AVI
  propagation.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

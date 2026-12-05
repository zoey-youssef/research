---
id: munos2007bounds
title: Performance Bounds in Lp norm for Approximate Value Iteration
authors: [Rémi Munos]
year: 2007
venue: SIAM J. Control Optim. 2007
url: https://inria.hal.science/inria-00124685v1
arxiv:
doi: 10.1137/040614384
pdf_sha256: 77fa3653c75286edd58c62d801244ab62d5f5ad8511991b314647c48251de583
tags: [error-propagation, approximate-value-iteration, concentrability, lp-bounds, bellman-residual, theory]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Performance Bounds in Lp norm for Approximate Value Iteration

## TL;DR

Extends the sup-norm performance bounds of approximate value iteration to weighted Lp norms of the
per-iteration regression errors, through componentwise bounds and concentration coefficients that
measure how far future-state distributions can drift from the regression distribution.

## Problem

Classical AVI bounds use the sup norm of the approximation error, while most supervised learners
(least squares and others) control an Lp error (Sec. 1, p. 3). Norm equivalence gives an Lp bound
only with a factor N^(1/p) for N states, which is loose for large problems (p. 3).

## Method

- Finite MDP with N states, finite actions, discount gamma < 1; T is the Bellman operator
  (pp. 4-5). AVI: V_{n+1} = A T V_n for an approximation operator A (Eq. 1.1, p. 2).
- Error eps_n = T V_n - V_{n+1} (Eq. 2.1, p. 5); pi_n is greedy with respect to V_n.
- Known sup-norm bound: if ||eps_n||_inf <= eps then limsup ||V* - V^pi_n||_inf <=
  2 gamma eps / (1-gamma)^2 (Eq. 2.2, p. 5), from ||V* - V^pi_n||_inf <=
  2 gamma/(1-gamma) ||V* - V_n||_inf (Eq. 2.3, p. 6).
- Key step: bound the error componentwise, then use Jensen: if u <= Q v with Q stochastic and
  nu Q <= C mu, then ||u||_{p,nu} <= C^(1/p) ||v||_{p,mu} (Sec. 5, p. 9).
- Lemma 4.1 proof (pp. 7-8): two one-step inequalities, V* - V_{k+1} <= gamma P^pi* (V* - V_k)
  + eps_k and V* - V_{k+1} >= gamma P^pi_k (V* - V_k) + eps_k. Unrolled, the upper bound carries
  powers of P^pi* (Eq. 4.2) and the lower bound the products P^pi_{n-1} ... P^pi_{k+1} of the
  greedy policies (Eq. 4.3). Then (I - gamma P^pi_n)(V* - V^pi_n) <=
  gamma (P^pi* - P^pi_n)(V* - V_n), and the inverse of I - gamma P^pi_n is positive (Lemma 4.2).
- Concentration coefficients (Def. 5.1, p. 10): C(mu) = max over x, a, y of p(x,a,y)/mu(y);
  c(m) = max over policy sequences pi_1..pi_m and y of (nu P^pi_1 ... P^pi_m)(y)/mu(y), c(0)=1;
  C1(nu,mu) = (1-gamma) sum_{m>=0} gamma^m c(m);
  C2(nu,mu) = (1-gamma)^2 sum_{m>=1} m gamma^(m-1) c(m).
- Continuous states: C(mu) is the sup of the density dP(x,a,.)/dmu; C1, C2 as before
  (Sec. 7.1, p. 18).
- Theorem 5.2 proof weights (pp. 11-12): alpha_k = (1-gamma) gamma^(n-k-1)/(1-gamma^(n+1)) for
  k < n, alpha_n = (1-gamma) gamma^n/(1-gamma^(n+1)), summing to 1.

## Assumptions

- A1: discounted MDP with finite state and action spaces, gamma < 1; the paper says the results
  extend to countable and continuous state spaces (p. 5)
- A2: each pi_n is exactly greedy for V_n under the true Bellman operator T (p. 5, p. 7)
- A3: every iteration's error is bounded by the same eps in the Lp norm under one fixed
  distribution mu: ||eps_n||_{p,mu} <= eps for all n >= 0, p >= 1 (Thm. 5.2, p. 11)
- A4: the transition coefficient C(mu) is finite (Sec. 5.1, p. 10)
- A5: the discounted future-state coefficients C1(nu,mu), C2(nu,mu) are finite, for which a
  strictly positive mu suffices (p. 10)
- A6: the AVI sequence V_n converges (p. 12)
- A7: sup-norm bound on the Q-function errors at every iteration: ||Q_{n+1} - R Q_n||_inf <= eps,
  R the Bellman operator on Q (Thm. 6.1, p. 17)

## Claims

- C1: Componentwise AVI propagation (Lemma 4.1): limsup (V* - V^pi_n) <= limsup
  (I - gamma P^pi_n)^-1 sum_{k<n} gamma^(n-k) [(P^pi*)^(n-k) + P^pi_n P^pi_{n-1} ...
  P^pi_{k+1}] |eps_k| [A1, A2] (Lemma 4.1, Eq. 4.1, pp. 7-8)
- C2: For any V and pi greedy for V, componentwise V* - V^pi <= [(I - gamma P^pi*)^-1 +
  (I - gamma P^pi)^-1] |T V - V|; the classical 2/(1-gamma) ||T V - V||_inf bound follows
  [A1, A2] (Lemma 4.3, Eq. 4.6, p. 8)
- C3: limsup ||V* - V^pi_n||_inf <= 2 gamma/(1-gamma)^2 C(mu)^(1/p) eps; letting p go to infinity
  recovers the sup-norm bound [A1, A2, A3, A4] (Thm. 5.2, Eq. 5.4, p. 11)
- C4: limsup ||V* - V^pi_n||_{p,nu} <= 2 gamma/(1-gamma)^2 C2(nu,mu)^(1/p) eps
  [A1, A2, A3, A5] (Thm. 5.2, Eq. 5.5, p. 11)
- C5: For any V and greedy pi: ||V* - V^pi||_inf <= 2/(1-gamma) C(mu)^(1/p) ||T V - V||_{p,mu}
  [A1, A2, A4] (Thm. 5.3, Eq. 5.7, p. 13)
- C6: For any V and greedy pi: ||V* - V^pi||_{p,nu} <= 2/(1-gamma) C1(nu,mu)^(1/p)
  ||T V - V||_{p,mu} [A1, A2, A5] (Thm. 5.3, Eq. 5.8, p. 13)
- C7: If AVI converges, the residual bounds apply to its limit, with coefficient 2/(1-gamma) in
  place of 2 gamma/(1-gamma)^2, which is better whenever gamma > 1/2 [A1, A2, A6] (p. 12)
- C8: Choosing mu = nu A, the average of the discounted future-state distributions of pi and pi*
  from nu, gives ||V* - V^pi||_{p,nu} <= 2/(1-gamma) ||T V - V||_{p,mu}, with no coefficient
  [A1, A2] (Eq. 5.10, pp. 13-14)
- C9: With uniform mu, C(mu) <= N, and C(mu) = N if any transition is deterministic; then the
  p = 1 case of C3 is no better than the sup-norm bound with ||.||_inf <= N ||.||_1 [A1] (p. 14)
- C10: With nu and mu uniform, C1 and C2 range from 1 (uniform transitions, or policies that
  permute states, where C(mu) = N) to N (one policy sends every state to one state)
  [A1] (pp. 14-15)
- C11: On the N-state chain walk with a linear value fit a1 + a2 x from V_0 = 0, the errors at
  every iteration are 1/2 (sup), 2/N (L1, N > 4) and sqrt(2N-4)/N (L2); C(mu) = N but c(m) <=
  1 + 0.9 m, so C1, C2 are bounded independently of N, and the Lp bound of C4 is O(1/N) (p=1) or
  O(N^-1/2) (p=2) against O(1) from the sup-norm bound [A1, A2, A5] (Sec. 5.5, pp. 15-16)
- C12: For AVI on Q-functions and pi'_n greedy for Q_n: limsup ||Q* - Q^pi'_n||_inf <=
  2 gamma eps/(1-gamma)^2 [A1, A7] (Thm. 6.1, p. 17)
- C13: On the optimal replacement problem (cosine-basis least squares, C(mu) about 6), the error
  terms ||eps_n||_inf, C(mu) ||eps_n||_1, sqrt(C(mu)) ||eps_n||_2 are 12.4, 0.367, 1.16 with 200
  points and 20 basis functions, and 12.4, 0.0552, 0.897 with 2000 points and 40
  [A1, A4] (Table 7.1, p. 20)
- C14: There the L1 and L2 errors tend to 0 as the numbers of points and basis functions grow,
  while the sup error cannot fall below half the largest jump of the discontinuous cost, so the
  Lp bound can be arbitrarily tighter [A1, A4] (p. 20)

## Implementation notes

- Chain walk: states 1 and N absorb, interior states move left or right with probability 0.9 and
  stay with 0.1; reward 1 in states 1 and N, else 0 (source: Fig. 5.1, Sec. 5.5, p. 15)
- Replacement problem: gamma 0.6, beta 0.6, C_replace 50, C_dead 70, x_max 10, uniform mu,
  points x_k = k x_max/K, V_0 = 0, 20 iterations, basis cos(m pi x/x_max) for m = 1..M
  (source: Sec. 7.2, pp. 19-20)
- The numeric maintenance and jump costs of the replacement problem are not given
  (source: pp. 18-19)
- Model-free variant: regress r + gamma max_b Q_n(y,b) on (x,a); when A is linear in the targets
  the fit is an unbiased estimate of A R Q_n (source: Sec. 6, p. 17)
- A policy greedy for Q_n differs from the policy greedy for V_n = max_a Q_n; similar bounds hold,
  shown only in sup norm (source: Sec. 6, p. 17)

## Limitations / open questions

- The coefficients may be hard to estimate in general; classes of problems where they can be are
  left to future work (Sec. 8, p. 20).
- The AVI bounds are asymptotic (limsup) and use a uniform bound over iterations (A3); the
  finite-n inequality is only inside the proof (Eq. 4.4, p. 8).
- Reader's notes on slips, which do not change Lemma 4.1: Eq. 4.3 prints its initial-error
  product as P^pi_n ... P^pi_1, where the recursion gives P^pi_{n-1} ... P^pi_0 (p. 7);
  Theorem 5.2 writes eps_n = V_{n+1} - T V_n, the opposite sign of Eq. 2.1 (p. 11); Table 7.1
  labels its second row N = 2000 where K is meant (p. 20); Eq. 4.4 and the A_n of the Theorem 5.2
  proof print the initial-error product as P^pi_n P^pi_n ..., with P^pi_n twice (p. 8, p. 12).
- Table 7.1 does not say at which iteration the errors are measured (p. 20).
- Link to Farahmand 2011 (farahmand2011action, not on main yet): its Theorem 2 proof says it
  proceeds "similar to Lemma 4.1" (its p. 7). What it writes there is the first (upper) half, the
  P^pi* recursion of Eq. 4.2, in Q-form.
- Reader's inference on that link, not checked by anyone else: Lemma 4.1 needs the lower half
  too, whose products involve the greedy policies, not pi*. A two-sided bound on |Q* - Q_K|
  does not follow from the pi* half alone, and rho* (P^pi*)^m = rho* does not simplify the
  greedy-policy products.

## Related

- Farahmand 2011 (farahmand2011action, not on main yet): its AVI Theorem 2 borrows the first step
  of Lemma 4.1 and the change-of-measure argument.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

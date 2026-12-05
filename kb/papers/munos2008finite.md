---
id: munos2008finite
title: Finite-Time Bounds for Fitted Value Iteration
authors: [Rémi Munos, Csaba Szepesvári]
year: 2008
venue: JMLR 2008
url: https://www.jmlr.org/papers/v9/munos08a.html
arxiv:
doi:
pdf_sha256: d862ce880a3bdfa840efcabfc8a78c796e067f599c6956e6cb7ed9b93219a8ea
tags: [fitted-value-iteration, finite-sample-bounds, concentrability, lp-bounds, error-propagation, generative-model, theory]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Finite-Time Bounds for Fitted Value Iteration

## TL;DR

High-probability finite-sample Lp loss bounds for sampling-based fitted value iteration with a
generative model, in terms of a discounted-average concentrability coefficient, the function
class's inherent Bellman error and its capacity; fresh and reused samples are both covered.

## Problem

FVI can diverge even with exact backups and a class containing V* (p. 2). Earlier analyses mostly
used sup norms, or (Munos 2003, 2005) finite known models without sampling effects; supervised
learners control weighted Lp errors from finite samples (pp. 3-4).

## Method

- Draw N basepoints X_i from mu; for each action draw M next states and rewards; target
  Vhat(X_i) = max_a (1/M) sum_j [R_j + gamma V_k(Y_j)]; V_{k+1} = argmin over f in F of
  sum_i |f(X_i) - Vhat(X_i)|^p (Eq. 1, Sec. 3, p. 7). Multi-sample draws anew each iteration
  (K N M basepoint-draws per action); single-sample reuses one set (Eq. 6, Eq. 7, p. 13).
- Loss ||V* - V^pi_K||_{p,rho}, pi_K greedy for V_K; rho is user-chosen (pp. 13-14).
- Approximation error d_{p,mu}(TV, F) = inf_f ||f - TV||_{p,mu}; inherent Bellman error
  d_{p,mu}(TF, F) = sup_{g in F} d_{p,mu}(Tg, F) (p. 8, p. 16).
- C_mu = sup_{x,a} ||dP(.|x,a)/dmu||_inf (p. 15). c(m) = sup over policy sequences of
  ||d(rho P^pi_1 ... P^pi_m)/dmu||_inf (Eq. 8); C_rho,mu = (1-gamma)^2 sum_{m>=1} m
  gamma^(m-1) c(m) (p. 15). c(m) <= C_mu (p. 15).
- Per-iteration error: Pollard's inequality for the basepoints, Hoeffding for the M next-state
  draws (App. A, pp. 29-32).
- Propagation (Lemma 3, Eq. 20, pp. 33-34): with eps_k = T V_k - V_{k+1}, V* - V_{k+1} is at most
  gamma P^pi* (V* - V_k) + eps_k and at least gamma P^pi_k (V* - V_k) + eps_k, giving
  V* - V^pi_K <= (I - gamma P^pi_K)^-1 {sum_{k<K} gamma^(K-k) [(P^pi*)^(K-k) + P^pi_K ...
  P^pi_{k+1}] |eps_k| + gamma^(K+1) [(P^pi*)^(K+1) + P^pi_K ... P^pi_0] |V* - V_0|}.
- Lp step (Lemma 4, pp. 34-36): weights alpha_k = (1-gamma) gamma^(K-k-1)/(1-gamma^(K+1)),
  alpha_K = (1-gamma) gamma^K/(1-gamma^(K+1)), Jensen twice, then change of measure by c(m).

## Assumptions

- A1: continuous state space, a bounded closed subset of R^d; finite actions; 0 < gamma < 1;
  |r| <= R_max, reward samples in [-Rhat_max, Rhat_max] (Sec. 2, p. 7)
- A2: a generative model gives independent next states and rewards at any state-action, and
  basepoints are i.i.d. from mu (Sec. 3, p. 7)
- A3: F consists of functions bounded by V_max = R_max/(1-gamma), with V_0 in F
  (Lemma 1, Thm. 2, p. 11, p. 16)
- A4: each iterate is an exact minimiser over F of the empirical p-norm loss (Sec. 4, p. 9)
- A5: uniformly stochastic transitions: C_mu is finite (p. 14, p. 15)
- A6: C_rho,mu is finite (p. 15)
- A7: the executed policy is exactly greedy for V_K under the true model (Sec. 5, p. 13)
- A8: multi-sample: fresh samples at every iteration (Sec. 5, p. 13)
- A9: F has finite pseudo-dimension (Prop. 1, p. 10, p. 17)
- A10: rewards and transitions (total variation) are Hoelder-alpha in the state, 0 < alpha <= 1
  (Sec. 7, p. 19)
- A11: a universal approximation class F_n whose truncation to V_max has pseudo-dimension growing
  sublinearly in n (Sec. 7, p. 20)

## Claims

- C1: One iteration, fixed V in the V_max ball: ||V' - TV||_{p,mu} <= d_{p,mu}(TV,F) + eps with
  probability >= 1-delta if N > 128 (8 V_max/eps)^(2p) (log(1/delta) + log(32 N_0(N))) and
  M > 8 (Rhat_max + gamma V_max)^2/eps^2 (log(1/delta) + log(8 N |A|)), where N_0 is the covering
  number of F at radius (1/8)(eps/4)^p [A1, A2, A3, A4] (Lemma 1, Eq. 4, Eq. 5, p. 11)
- C2: When metric entropy does not depend on N, N x M scales as eps^-(2p+2) up to logs, against
  eps^-2p for regression; the extra factor pays for the bias of the max of sample means
  [A1, A2, A3, A4] (p. 9, p. 11)
- C3: C1 extends to a random V in F built from the same samples, with N depending on the
  covering number of F_T- = {f - Tg: f, g in F} and M on that of F
  [A1, A2, A3, A4] (Lemma 2, pp. 12-13)
- C4: A5 implies A6 with C_rho,mu <= C_mu; A6 also holds when the top-Lyapunov exponent
  limsup (1/m) log c(m) is below log(1/gamma), and in every finite MDP
  [A1] (p. 4, p. 15, p. 16)
- C5: Main result, multi-sample: for any eps, delta > 0 there are K (linear in log(1/eps),
  log V_max, log(1/(1-gamma))) and polynomially large N, M such that with probability >= 1-delta
  ||V* - V^pi_K||_{p,rho} <= 2 gamma/(1-gamma)^2 C_rho,mu^(1/p) d_{p,mu}(TF,F) + eps
  [A1, A2, A3, A4, A6, A7, A8] (Thm. 2, p. 16)
- C6: Under uniform stochasticity instead: ||V* - V^pi_K||_inf <= 2 gamma/(1-gamma)^2
  C_mu^(1/p) d_{p,mu}(TF,F) + eps [A1, A2, A3, A4, A5, A7, A8] (Thm. 2, p. 16)
- C7: C5 and C6 also hold for the single-sample variant, with N depending on the covering number
  of F_T- and M on that of F [A1, A2, A3, A4, A6, A7] (Thm. 2, p. 16)
- C8: Per-iteration errors bounded by eps in L^p(mu) for all k < K give
  ||V* - V^pi_K||_{p,rho} <= 2 gamma/(1-gamma)^2 C_rho,mu^(1/p) eps + eta, with K linear in
  log(1/eta) and log V_max (and the C_mu, sup-norm analogue under A5)
  [A1, A3, A6, A7] (Lemma 4, Eq. 23, Eq. 24, p. 34)
- C9: With finite pseudo-dimension V_F+, for any N, M, K, with probability >= 1-delta the loss is
  at most 2 gamma/(1-gamma)^2 C_rho,mu^(1/p) d_{p,mu}(TF,F) + O(gamma^K V_max) +
  O((V_F+/N (log N + log(K/delta)))^(1/(2p)) + ((log(N|A|) + log(K/delta))/M)^(1/2))
  [A1, A2, A3, A4, A6, A7, A8, A9] (Eq. 9, p. 17)
- C10: For a budget of n = K N M samples, the best choice gives estimation error
  (n/(K V_F+))^(-1/(2p+2)) for multi-sample and (n/(V_F- V_F+))^(-1/(2p+2)) for single-sample
  (logs dropped), so reuse has the better bound when K > V_F-; K of order 1/(1-gamma) is
  optimal, so reuse gains as gamma tends to 1 [A1, A2, A3, A4, A6, A7, A9] (p. 17)
- C11: The estimation rate O(n^(-1/(2(p+1)))) is n^(-1/6) at p = 2, against n^(-1/4) for
  regression by a similar technique [A1, A2, A3, A4, A9] (p. 17)
- C12: A randomised policy that estimates action values with M' fresh draws at each state, with
  alpha = (1-gamma) eps/8, lambda = eps (1-gamma)/(8 V_max) and
  M' = O(|A| Rhat_max^2 log(|A|/lambda)/alpha^2), has loss at most
  4 gamma/(1-gamma)^2 C_rho,mu^(1/p) d_{p,mu}(TF,F) + eps with probability >= 1-delta
  [A1, A2, A3, A4, A6, A8] (Thm. 3, p. 18)
- C13: Sieve consistency: for Hoelder MDPs and a universal class, for large enough n there are
  polynomial K, N, M with ||V* - V^pi_K||_{p,rho} <= eps with probability >= 1-delta (sup norm
  under A5); the smoothness constants need not be known
  [A1, A2, A4, A6, A7, A8, A10, A11] (Sec. 7, p. 19, p. 20)
- C14: With a fixed F the method is not consistent: the guaranteed limit loss is
  2 gamma/(1-gamma)^2 C_rho,mu^(1/p) d_{p,mu}(TF,F) [A1, A2, A3, A4, A6, A7] (Sec. 7, p. 19)
- C15: In the FVI divergence counterexamples of Baird and of Tsitsiklis and Van Roy, the inherent
  Bellman error is infinite although the target is exactly representable [] (p. 3)
- C16: Replacement problem, polynomial fits, K = 20, 100 runs: ||V* - V_K||_inf first falls and
  then rises with degree; read off the plot, the minima are about 1.5 near degree 5
  (N=100, M=10), 0.7 near degree 9 (N=100, M=100) and 1 near degrees 10-15 (N=1000, M=10)
  [A1, A2, A8] (Fig. 3, pp. 26-27)
- C17: Same problem, degree 5, N = 100, K = 10, 50 runs, equal totals: single-sample (M = 100) is
  preferable to multi-sample (M = 10): bias grows little, variance drops significantly
  [A1, A2] (Fig. 4, pp. 27-28)

## Implementation notes

- Replacement problem: keep moves y >= x with density 0.5 exp(-0.5 (y-x)), replace draws y from
  0.5 exp(-0.5 y); r(x,keep) = -4x, r(x,replace) = -30 - 4*0; gamma 0.6; V* is closed form with
  threshold 4.8665 (source: Sec. 9.1-9.2, pp. 24-25)
- State space cut to [0, 10]: a next state beyond it triggers an immediate replacement draw; mu
  uniform, C_mu = 5; fits are truncated to V_max (source: Sec. 9.2, p. 25)
- Least squares (p = 2) was used; the experiments report ||V* - V_K||_inf, not the policy loss
  (source: Sec. 9.2, p. 26)
- Polynomial basis, scaling and solver are not stated; use a well-conditioned basis such as
  Legendre on [0, 10] (source: assumption)

## Limitations / open questions

- FVI suffers the curse of dimensionality except under special structure; adaptive methods and
  tight lower bounds are left open (Sec. 10, pp. 28-29).
- Whether finite inherent Bellman error is necessary, and whether the stochastic-stability
  conditions can be relaxed, is open (Sec. 10, p. 28).
- A5 excludes fully or partly deterministic MDPs (p. 15).
- The PDF's running header reads "Journal of Machine Learning Research 1 (2008)" (p. 1); the
  volume is 9, as in the url.
- Internal inconsistency: Eq. 9 writes the finite-K term as O(gamma^K V_max) (p. 17); the proof
  of Lemma 4 puts gamma^K (2 V_max)^p inside the p-th power, i.e. order gamma^(K/p) in the norm
  (p. 36).
- Internal inconsistency: Lemma 2 writes N = O(V_max^2 (1/eps)^(2p) ...) (p. 12), Lemma 1 has
  V_max^(2p) (p. 11).
- Internal inconsistency: Theorem 3 states its bound in L_{p,mu} (p. 18); the proof bounds
  L_{p,rho} (p. 38).
- Reader's notes on slips: the proof of Theorem 2 writes C_rho,mu in the sup-norm case where
  C_mu is meant (p. 38); p. 4 credits Munos 2003 with error propagation for approximate value
  iteration, and that paper treats policy iteration (munos2003error).
- How it underpins later work (reader's inference): Lemma 3 and Lemma 4 are the finite-K form of
  the AVI analysis of Munos 2007 (munos2007bounds, not on main yet), whose C2 is C_rho,mu here;
  Farahmand 2010 (farahmand2010propagation, not on main yet) uses the same alpha_k weights and
  replaces the sup density ratios by L2 ones and one eps by per-iteration errors;
  farahmand2011action (not on main yet) uses only the P^pi* half of the recursion, while Lemma 3
  here needs the greedy-policy lower half as well.

## Related

- uses [[munos2003error]]: componentwise Lp error propagation and the uniform stochasticity
  condition.
- Munos 2007 (munos2007bounds, not on main yet): asymptotic Lp AVI bounds without sampling.
- Antos, Szepesvari, Munos 2008 (antos2008learning, not on main yet): single-trajectory,
  policy-iteration counterpart.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

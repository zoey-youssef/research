---
id: farahmand2010propagation
title: Error Propagation for Approximate Policy and Value Iteration
authors: [Amir-massoud Farahmand, Rémi Munos, Csaba Szepesvári]
year: 2010
venue: NeurIPS 2010
url: https://papers.nips.cc/paper_files/paper/2010/hash/65cc2c8205a05d7379fa3a6386f710e1-Abstract.html
arxiv:
doi:
pdf_sha256: 9e78e17b6a0304005e1c580d436718555a03c4b21ae52e78b2ef76d60f0b483f
tags: [error-propagation, approximate-value-iteration, approximate-policy-iteration, concentrability, lp-bounds, theory]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Error Propagation for Approximate Policy and Value Iteration

## TL;DR

Bounds the Lp loss of approximate policy and value iteration by weighted L2p errors of each
iteration, with expected-squared (not sup) density-ratio coefficients and weights that discount
early errors geometrically.

## Problem

Earlier bounds use sup norms, or Lp norms with only the largest error over iterations and sup
density ratios (quoted as Prop. 1, p. 2). They do not say whether early or late errors matter
more, or whether the sup ratio is intrinsic (pp. 2-3).

## Method

- Finite-action discounted MDP, measurable state space, |expected reward| <= R_max (Sec. 2,
  p. 3). rho is the evaluation distribution, nu the data distribution (p. 4).
- API: pi_k greedy for Q_{k-1}; error is the Bellman residual Q_k - T^pi_k Q_k (Eq. 1) or
  the evaluation error Q_k - Q^pi_k (Eq. 2, p. 4). AVI: eps_k = T* V_k - V_{k+1} (Eq. 3,
  p. 5).
- Coefficients (Def. 2, pp. 4-5): L2(nu) norms of the density d(mu)/d(nu), for mu = rho followed
  by a few specified policy kernels. For AVI, c_VI(m1, m2; pi) uses rho (P^pi)^m1 (P^pi*)^m2;
  for API, three variants start with powers of P^pi* or one step of it.
- Weights alpha_k = (1-gamma) gamma^(K-k-1)/(1-gamma^(K+1)), k < K (p. 5); the supplement adds
  alpha_K = (1-gamma) gamma^K/(1-gamma^(K+1)) (supp. p. 5).
- Aggregate error: E(r) = sum_{k<K} alpha_k^(2r) ||eps_k||_{2p,nu}^(2p), r in [0,1] free.
- Proofs are only in the supplement (a longer version of the paper, 14 pages): componentwise
  recursion, Jensen, Cauchy-Schwarz change of measure, then Hoelder with exponents s = s' = 2
  (supp. pp. 5-10). The supplement lists the authors as Munos, Farahmand, Szepesvari, unlike the
  proceedings order (supp. p. 1). The AVI proof cites Lemmas 4.1 and 4.2 of Munos 2007 (supp. p. 9).

## Assumptions

- A1: discounted MDP with finite actions, 0 <= gamma < 1, expected rewards bounded by R_max
  (Sec. 2, p. 3)
- A2: all iterates are bounded by Q_max or V_max <= R_max/(1-gamma) (Thm. 3, p. 5, Thm. 4, p. 6)
- A3: the relevant future-state distributions are absolutely continuous with respect to nu with
  square-integrable density, so the coefficients are finite; nu is dominated by Lebesgue measure
  (Sec. 3, pp. 4-5)
- A4: API improves by the exactly greedy policy and AVI outputs an exactly greedy policy
  (Sec. 3, p. 4, Sec. 4, p. 5)
- A5: finite state space with N states and uniform nu (Sec. 5.2, p. 7)

## Claims

- C1: API with Bellman residuals: ||Q* - Q^pi_K||_{p,rho} <= 2 gamma/(1-gamma)^2 [inf_r
  C_PI(K;r)^(1/(2p)) E(r)^(1/(2p)) + gamma^(K/p - 1) R_max], for p >= 1 and integer K > 0
  [A1, A2, A3, A4] (Thm. 3, p. 5)
- C2: The same form holds with policy-evaluation errors Q_k - Q^pi_k and its own
  coefficient C_PI [A1, A2, A3, A4] (Thm. 3, p. 5)
- C3: AVI: ||V* - V^pi_K||_{p,rho} <= 2 gamma/(1-gamma)^2 [inf_r C_VI(K;r)^(1/(2p))
  E(r)^(1/(2p)) + 2/(1-gamma) gamma^(K/p) R_max], where C_VI = ((1-gamma)/2)^2 sup_pi'
  sum_k alpha_k^(2(1-r)) (sum_m gamma^m (c_VI(m, K-k; pi') + c_VI(m+1, K-k-1; pi')))^2
  [A1, A2, A3, A4] (Thm. 4, p. 6)
- C4: The loss depends on the nu-expectation of the squared density ratio, not its supremum, so a
  large ratio on a set of small nu-probability costs little [A1, A3] (Sec. 5.2, p. 6)
- C5: Errors of later iterations contribute more; the effect of an early error decays
  exponentially [A1, A2, A3, A4] (Abstract, Sec. 5.3, p. 1, p. 7)
- C6: On an N-state chain walk whose policy drifts to state 1, with uniform nu, the sup density
  ratio tends to N and the L2 one to sqrt(N), a ratio of order sqrt(N) [A5] (Sec. 5.2, p. 7)
- C7: With 1000 states, rho uniform on states 400-600 and uniform nu, both coefficients stay flat
  at first, then rise; the expectation-based one grows less and ends much lower (read from the
  plot: about 5 to 850 for sup, 2.2 to 27 for L2) [A5] (Fig. 1a, pp. 6-7)
- C8: In general, for N states and uniform nu, sup ratio <= N and L2 ratio <= sqrt(N); the paper
  concludes its bound scales as O(N^(1/4)) sup_k ||eps_k||_{2,nu} against O(N^(1/2)) from
  Prop. 1, both for ||Q* - Q^pi_K||_{1,rho} [A1, A3, A5] (Sec. 5.2, p. 7)
- C9: AVI with a lookup table on a 100-state, 2-action chain: with about equal total samples,
  fresh samples every 20 iterations in growing numbers (c k^gamma) end with lower
  ||Q* - Q_k||_{1,nu} at iteration 200 than a fixed number; from the plot, about 0.25 against
  0.6, though the growing schedule is worse until about iteration 175 [A1] (Fig. 1b, Sec. 5.3,
  p. 7)
- C10: Each coefficient in C_PI and C_VI involves only one or two policies, and the sup over
  policies is outside the sum over iterations (K+1 free policies for API, one for AVI), unlike
  Prop. 1's coefficient; the paper says an MDP can be built where the order of the sup makes an
  arbitrarily large ratio (not shown) [A1, A3] (Sec. 5.4, p. 8)
- C11: When rho is the stationary distribution of pi*, the API coefficients no longer depend on
  the number of leading pi* steps [A1, A3] (Sec. 5.4, p. 8)

## Implementation notes

- Q norms average |Q(.,a)|^p uniformly over actions (source: Sec. 2, p. 4)
- The chain-walk transition probabilities, rewards, discount, sample counts and constant c of the
  two illustrations are not given (source: pp. 6-7)
- The coefficients are hard to compute for general MDPs (source: Remark 1, p. 8)

## Limitations / open questions

- How the coefficients behave with m1, m2 and the transition kernel, and how each error term
  behaves, are left open (Sec. 6, p. 8).
- The errors are in L_{2p,nu}, a stronger norm than the L_{p,nu} of Prop. 1: the price of the
  L2 density ratio (reader's reading, p. 2, p. 5).
- Reader's note on C5: the decay sits in E(r) only for r > 0; the coefficient carries
  alpha_k^(2(1-r)) instead (pp. 5-6).
- Reader's objection to C8, not checked by anyone else: at p = 1, Thm. 3 raises C to 1/2, and C
  is quadratic in the c's, so the bound is linear in c <= sqrt(N): O(N^(1/2)) times
  ||eps||_{2,nu}, not O(N^(1/4)). Prop. 1 at p = 1 gives N times ||eps||_{1,nu}.
- Reader's objection to the proof of C3, not checked by anyone else (supp. pp. 9-10): the
  recursion shown (Eq. 9) bounds V* - V_K only from above, with powers of P^pi*, but Eq. 11 also
  uses those powers to bound V_K - V*. Munos 2007 Lemma 4.1 uses the greedy policies there
  ([[munos2007bounds#C1]]). The pi* version of that lower side is false in general: from x,
  action a (optimal) leads to absorbing z and action b (reward -d) to absorbing y, all other
  rewards 0; V_0 = 0, V_1(y) = M, then an exact backup with gamma M > d gives V_2(x) > V*(x)
  although pi* from x never meets the error at y. This breaks the step, not necessarily the
  theorem. The one-policy coefficient of C3 and the "one for AVI" in C10 rest on it.
- Same point for farahmand2011action (not on main yet), which uses only the upper recursion.
- Internal inconsistency: Sec. 4 says pi_K is greedy for V_{K-1} (p. 5); the proof takes it
  greedy for V_K (supp. p. 9).
- Internal inconsistency: A3 has nu dominated by Lebesgue measure (pp. 4-5), but the Sec. 5.2
  illustrations take finitely many states and uniform nu (p. 7).
- Internal inconsistency: the "exponential" schedule of C9 is written c k^gamma, which is a power
  of k (p. 7).
- Link to farahmand2011action (not on main yet): its Theorem 2 says it is "based on Theorem 3" of
  this paper (its p. 7). In this version Thm. 3 is API and the AVI result is Thm. 4.
- Reader's reading of that link: 2011 compares its E^((1+zeta)/(2+zeta)) with E^(1/2) here, which
  is Thm. 4 at p = 1, r = 1/2 (E = sum alpha_k ||eps_k||_2^2). 2011 reuses the alpha_k, but its
  coefficient is a sup density ratio for one stationary policy against rho*, not the L2 ratios
  here, and it measures Q-errors under rho* instead of a free nu.

## Related

- extends [[munos2007bounds]]: Lp AVI analysis with L2 density ratios and per-iteration weights.
- Farahmand 2011 (farahmand2011action, not on main yet): adds an action-gap condition to this
  kind of AVI bound.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

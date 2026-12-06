---
id: farahmand2011action
title: Action-Gap Phenomenon in Reinforcement Learning
authors: [Amir-massoud Farahmand]
year: 2011
venue: NIPS 2011
url: https://papers.nips.cc/paper_files/paper/2011/hash/013d407166ec4fa56eb1e1f8cbe183b9-Abstract.html
arxiv:
doi:
pdf_sha256: 5f9385d69241d34a74cc4ca8b3aadeb94bdcfc425708cd8f5edaf8df42a61425
tags: [action-gap, error-bounds, approximate-value-iteration, low-noise-condition, theory]
area: rl-algorithms
area2:
status: read
read: 2026-12-05
---

# Action-Gap Phenomenon in Reinforcement Learning

## TL;DR

For two-action discounted MDPs whose optimal action gap is rarely near zero (exponent zeta), the
greedy policy's loss is bounded by the Q-error to the power 1+zeta (sup norm), faster than classical
bounds. An error-propagation bound for approximate value iteration is also given.

## Problem

Greedy policies are often near-optimal while the estimated action values are still far from Q*.
Classical bounds make the loss shrink only as fast as the value error (Sec. 1, p. 1). The paper
borrows the low-noise (margin) condition of classification to explain this (p. 2).

## Method

- Setting: finite-action discounted MDP with a measurable state space; the analysis takes two
  actions (Sec. 2, Sec. 3, p. 3). rho* is the stationary distribution of pi*, rho a user-chosen
  evaluation distribution (pp. 3-4).
- Loss(pi; rho) = integral of V* - V^pi under rho (Eq. 1, p. 4).
- Action gap: g(x) = |Q*(x,1) - Q*(x,2)| (p. 4). It is a property of the true Q*, not of an estimate.
- The paper's Assumption A1 (here A3): P_rho*(0 < g(X) <= t) <= c_g t^zeta for all t > 0, with
  c_g > 0 and zeta >= 0. States with zero gap are excluded. A larger zeta means near-ties are rarer.
  The polynomial form is a modelling choice (pp. 4-5).
- Concentrability: c(m; pi) is the sup density of rho (P^pi)^m with respect to rho*, and
  C(rho, rho*) = sup over pi of sum_m gamma^m c(m; pi) (Def. 1, p. 5).
- Proof idea for Theorem 1 (p. 6, p. 7): the loss obeys F = F1 + gamma P^pihat F, where F1 is the
  one-step cost of the wrong action, so the loss is at most C times rho* F1 (Eq. 2). F1 is zero when
  the greedy action is right. With sup error eps, a wrong action implies g <= 2 eps, so
  rho* F1 <= 2 eps c_g (2 eps)^zeta. For Lp, a threshold t on the gap is split with Holder and
  Markov inequalities and then chosen to balance the terms.
- Approximate value iteration (AVI): Q_{k+1} approximates T* Q_k with error
  eps_k = T* Q_k - Q_{k+1} (Eq. 3, p. 7). Weights alpha_k, proportional to gamma^(K-k) and summing
  to 1, favour late iterations (p. 7).

## Assumptions

- A1: discounted MDP with a finite action set and 0 <= gamma < 1 (Sec. 2, p. 3)
- A2: exactly two actions (Sec. 3, p. 3)
- A3: action-gap condition: P_rho*(0 < g(X) <= t) <= c_g t^zeta for all t > 0, with c_g > 0 and
  zeta >= 0, where g is the gap of Q* (p. 4)
- A4: finite concentrability coefficient C(rho, rho*) (Thm. 1, p. 5)
- A5: the gap condition, the Lp error and concentrability are measured under rho* (pp. 3-5)
- A6: the policy evaluated is greedy with respect to the estimate, ties broken deterministically
  (p. 3, p. 5)
- A7: zeta > 0, a non-trivial action-gap regularity (p. 7)
- A8: all AVI iterates are bounded by Qmax (Thm. 2, p. 7)
- A9: Q* is also bounded by Qmax, needed for the 2 Qmax term (reader's inference, p. 8)
- A10: rho* is the stationary distribution induced by pi* (p. 3). The paper defines rho* this way
  throughout, but only the proof of Theorem 2 uses stationarity (p. 8); the proof of Theorem 1 uses
  rho* only as the reference measure of a change of measure (reader's inference, p. 6)

## Claims

- C1: For any estimate Q of Q*, the greedy policy has Loss <= 2^(1+zeta) c_g C(rho, rho*)
  ||Q - Q*||_inf^(1+zeta) [A1, A2, A3, A4, A5, A6] (Thm. 1, p. 5, p. 6)
- C2: For 1 <= p < inf, Loss <= 2^(1 + p(1+zeta)/(p+zeta)) c_g^((p-1)/(p+zeta)) C(rho, rho*)
  ||Q - Q*||_{p,rho*}^(p(1+zeta)/(p+zeta)) [A1, A2, A3, A4, A5, A6] (Thm. 1, pp. 5-7)
- C3: If the Q-error in Lp (1 < p <= inf) has an upper bound O(n^-beta) (beta typically in
  (0, 1/2]), the loss has a faster-converging upper bound when zeta > 0
  [A1, A2, A3, A4, A5, A6, A7] (p. 7)
- C4: zeta = 0 with c_g = 1 is the same as making no action-gap assumption [A2] (p. 5)
- C5: By a slight modification of the proof (not shown), ||V* - V^pihat||_inf <=
  2^(1+zeta) c_g / (1-gamma) ||Q - Q*||_inf^(1+zeta) [A1, A2, A3, A6] (p. 7)
- C6: With zeta = 0 and c_g = 1 that sup-norm bound is similar to the classical
  2 gamma/(1-gamma) ||V - V*||_inf (up to a factor gamma, and Q-error in place of V-error); with
  zeta > 0 it is significantly better [A1, A2, A3, A6, A7] (p. 7)
- C7: AVI error propagation: for p >= 1, integer K > 0 and any bounded iterates, Loss of the greedy
  policy of Q_K <= 2 (2/(1-gamma))^(p(1+zeta)/(p+zeta)) c_g^((p-1)/(p+zeta)) C(rho, rho*)
  [sum_{k<K} alpha_k ||eps_k||_{p,rho*}^p + alpha_K (2 Qmax)^p]^((1+zeta)/(p+zeta))
  [A1, A2, A3, A4, A5, A6, A8, A9, A10] (Thm. 2, pp. 7-8)
- C8: With E = sum_{k<K} alpha_k ||eps_k||_{2,rho*}^2, the loss depends on E^((1+zeta)/(2+zeta)),
  against E^(1/2) in the earlier analysis without the gap (Farahmand et al. 2010): faster for
  zeta > 0, the same for zeta = 0 [A1, A2, A3, A4, A5, A6, A8, A9, A10] (p. 8)
- C9: Value iteration on a 500-state stochastic 1-D chain walk (gamma 0.95, up to 100 iterations):
  the sup Q-error decays as O(gamma^k) while the loss ||V* - V^pihat||_1 decays at about
  O(gamma^(1.85k)) [A1] (Fig. 1, p. 1, p. 2)
- C10: In that chain walk the probability under rho* of a gap close to zero is very small
  [A1, A5, A10] (Fig. 3, p. 5)

## Implementation notes

- Chain walk: a slight modification of the example in Sec. 9.1 of Lagoudakis and Parr's LSPI paper;
  the modification, transition probabilities and rewards are not given (source: p. 1)
- c_g, zeta and C(rho, rho*) are not estimated for the chain walk or any other problem
  (source: p. 5)
- The Q norm for p < inf averages |Q(.,a)|^p uniformly over actions, then takes the p-th root
  (source: p. 3)

## Limitations / open questions

- Only two actions; the multi-action extension is future work (Sec. 5, p. 8).
- How zeta relates to the transition kernel and rewards is left for study (Sec. 5, p. 8).
- All results are upper bounds. They depend on how the gaps are distributed (zeta, c_g), not on one
  gap size (reader's reading, pp. 4-5).
- Reader's note: at p = 1 the exponent p(1+zeta)/(p+zeta) equals 1, so the gap gives no faster
  rate; C3 accordingly says p > 1 (pp. 5-7).
- Reader's objection to C5, not checked by anyone else: A3 bounds a probability, so it cannot
  control a sup over states. Take two states and two actions with P(.|x,a) = (d, 1-d) for every
  x and a, 0 < d < 1, so rho* = (d, 1-d) is the unique stationary distribution, and rewards
  r(1,1) = d, r(1,2) = 0, r(2,1) = 1, r(2,2) = 0. The gaps are d and 1, so A3 holds with zeta = 1,
  c_g = 1. A sup Q-error just above d/2 can pick the wrong action in state 1 only, with loss there
  d (1 + gamma d/(1-gamma)). That exceeds the C5 bound of about d^2/(1-gamma). Theorem 1
  (rho-weighted) is not affected by this example.
- Reader's concern about the printed proof of C7 and C8 (pp. 7-8), confirmed in part by the
  review of [[farahmand2010propagation]]: the proof bounds Q* - Q_K from above only, then uses the
  bound for |Q* - Q_K|. That review hand-checked a counterexample to the same pi*-chain step in the
  2010 proof Theorem 2 builds on (V_2(x) > V*(x) although pi* from x never meets the error), so
  the step fails as printed. Also, the proof uses rho* (P^pi*)^m = rho*, although the norm averages
  over both actions and the first transition after a non-optimal action need not preserve rho*.
  No counterexample to Theorem 2 itself was built.
- Internal inconsistency: Sec. 4 introduces the AVI loss as ||Q^pihat - Q*||_{1,rho}, but Theorem 2
  bounds Loss, defined with V (p. 4, p. 7).
- Link to action-gap operators (Bellemare et al. 2016, [[bellemare2016increasing]]):
  that paper cites this one for the benefit of a larger gap under approximation or estimation error
  (its p. 1) and for the quality of greedy policies under Q-value interpolation (its p. 4).
- Reader's note on that link: this paper proposes no operator. Its gap is that of Q*, fixed by the
  MDP, and its error is measured to Q*. Operators that lower suboptimal values converge to something
  other than Q* there, so Theorem 1 does not directly bound their benefit.
- Open question: what replaces A3 and Theorem 1 for the gap of an operator's own fixed values, or
  for more than two actions (for example Atari's action sets)?

## Related

- related [[farahmand2010propagation]]: Theorem 2 is "based on Theorem 3" of that paper (this
  paper's p. 7), which is Theorem 4 in the proceedings version; the reuse of its proof step is the
  concern under Limitations.
- related [[bellemare2016increasing]]: cites this paper (its pp. 1, 4) to motivate gap-increasing
  operators.
- related [[wang2016dueling]]: its claim C10 measures a small average action gap relative to state values in
  Seaquest.
- related [[vanhasselt2016double]]: another study of how value-estimation error affects greedy
  action selection.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: audibert2007plugin
title: Fast learning rates for plug-in classifiers
authors: [Jean-Yves Audibert, Alexandre B. Tsybakov]
year: 2007
venue: Annals of Statistics 2007
url: https://arxiv.org/abs/0708.2321
arxiv: 0708.2321
doi: 10.1214/009053606000001217
pdf_sha256: 4a88d698af7711f5bdf073bfe512a45ca29d8dae9847fac13a0d7e0547c6f1d5
tags: [margin-condition, low-noise-condition, plug-in-classifiers, minimax-rates, classification, theory]
area: maths-foundations
area2:
status: read
read: 2026-12-05
---

# Fast learning rates for plug-in classifiers

## TL;DR

Under the margin (low-noise) condition, plug-in binary classifiers can converge faster than n^-1/2
and even n^-1. Gives matching lower bounds in several regimes, and comparison lemmas turning
regression error into excess risk with exponent above 1.

## Problem

Fast rates under the margin condition had been shown for empirical-risk-minimisation (ERM)
classifiers. This suggested that n^-1 is the best fast rate and that plug-in rules are slower
than ERM (Abstract, pp. 4-5). A statistics paper about classification, not about RL.

## Method

- Binary classification: i.i.d. (X, Y) in R^d x {0,1}, eta(x) = P(Y=1|X=x), Bayes rule
  1{eta >= 1/2}, excess risk E R(f_n) - R(f*) = E |2 eta - 1| 1{f_n != f*} (Eq. 1.1, pp. 1-2).
- Plug-in rule: 1{eta_n >= 1/2} for a regression estimate eta_n (Eq. 1.2, p. 2).
- Margin Assumption (MA): P_X(0 < |eta(X) - 1/2| <= t) <= C0 t^alpha for all t > 0, with C0 > 0
  and alpha >= 0; alpha = 0 is called no assumption (Eq. 1.7, p. 4).
- Key argument: a wrong decision implies |eta - 1/2| <= |eta_n - eta|; split at a threshold on
  the margin (Eq. 1.8, pp. 4-5).
- Classes: Hoelder Sigma(beta, L, R^d) (p. 6); (c0, r0)-regular sets, mild density assumption
  (bounded density on a compact regular support) and strong density assumption (density also
  bounded away from 0) (Sec. 2, pp. 6-7). P_Sigma: MA, Hoelder, strong density (p. 10);
  P'_Sigma: mild density instead (p. 13); P0_Sigma: supports in a compact, no density (p. 15).
- Estimator for strong density: local polynomial of order floor(beta), kernel satisfying
  Eq. 3.3-3.6, projected to [0,1], set to 0 when the smallest eigenvalue of the local design
  matrix is below 1/log n (p. 9).
- Without density bounds: ERM over the plug-in rules of an eps_n-net of the regression class
  (a sieve, Eq. 4.1, p. 14).
- Lower bounds by Assouad's lemma on a hypercube of distributions (Sec. 6.2, pp. 22-24).

## Assumptions

- A1: binary classification from n i.i.d. pairs (X, Y), X in R^d, Y in {0,1} (Sec. 1, p. 1)
- A2: margin assumption: P_X(0 < |eta(X) - 1/2| <= t) <= C0 t^alpha for all t > 0 (Eq. 1.7, p. 4)
- A3: eta belongs to the Hoelder class Sigma(beta, L, R^d) (Sec. 2, p. 6)
- A4: strong density: P_X has a density in [mu_min, mu_max], mu_min > 0, on a compact
  (c0, r0)-regular support (Sec. 2, p. 7)
- A5: mild density: as A4 with only the upper bound mu_max (Sec. 2, p. 7)
- A6: eta lies in a class whose eps-entropy in L_p(C, P_X) is at most A eps^-rho (p. 2, p. 15)
- A7: supports of all P_X lie in a fixed compact set (p. 15)
- A8: exponential inequality: P(|eta_n(x) - eta(x)| >= delta) <= C1 exp(-C2 a_n delta^2) for all
  delta > 0, almost every x, uniformly over the class (Lemma 3.1, p. 8)
- A9: hard margin ("alpha = infinity"): P_X(0 < |eta(X) - 1/2| <= t0) = 0 for some t0 > 0
  (Eq. 3.9, p. 12)

## Claims

- C1: Both conjectures from earlier work are false: plug-in classifiers can attain not only fast
  rates but rates faster than n^-1 [A1, A2, A3, A4] (Abstract, p. 1)
- C2: Under the exponential inequality and MA, the plug-in rule has excess risk <=
  C a_n^(-(1+alpha)/2) uniformly over the class [A1, A2, A8] (Lemma 3.1, pp. 8-9)
- C3: For Hoelder eta and strong density, the local polynomial estimator satisfies the
  exponential inequality with a_n = n^(2 beta/(2 beta+d)) at h = n^(-1/(2 beta+d))
  [A1, A3, A4] (Thm. 3.2, p. 10)
- C4: Over P_Sigma that plug-in rule has excess risk <= C n^(-beta(1+alpha)/(2 beta+d)) for all
  n >= 1 [A1, A2, A3, A4] (Thm. 3.3, p. 10)
- C5: The paper states this rate is fast (beats n^-1/2) when alpha beta > d/2, and super-fast
  (beats n^-1) when alpha beta > d [A1, A2, A3, A4] (p. 10)
- C6: P_Sigma is non-empty with super-fast rates: P_X uniform on a ball and eta = 1/2 -
  C ||x||^2 satisfy MA with alpha = d/2, for d >= 3 and large beta [A1, A2, A3, A4] (p. 11)
- C7: If alpha min(1, beta) > 1, no P in P_Sigma has eta crossing 1/2 inside the support, so
  super-fast rates need a regression function that does not cross there (proof in another paper)
  [A1, A2, A3, A4] (Prop. 3.4, p. 11)
- C8: Minimax lower bound over P_Sigma: for alpha beta <= d every classifier has worst-case
  excess risk >= C n^(-beta(1+alpha)/(2 beta+d)) [A1, A2, A3, A4] (Thm. 3.5, p. 11)
- C9: Under the hard margin, any plug-in rule has excess risk <= P(|eta_n(X) - eta(X)| > t0)
  [A1, A9] (Lemma 3.6, p. 12)
- C10: Under hard margin, Hoelder (any beta > 0) and strong density, a fixed small bandwidth
  gives excess risk <= C4 exp(-C5 n) [A1, A3, A4, A9] (Prop. 3.7, p. 13)
- C11: Without the lower density bound, every classifier has worst-case excess risk over
  P'_Sigma >= C n^(-(1+alpha) beta/((2+alpha) beta+d)); this still approaches n^-1 as alpha
  grows, but is n^-1/2 at alpha = d/beta [A1, A2, A3, A5] (Thm. 4.1, p. 14)
- C12: The sieve classifier has excess risk <= C n^(-(1+alpha)/(2+alpha+rho)) for entropy in
  L_inf, and C n^(-(1+alpha)p/((2+alpha)p+rho(p+alpha))) for L_p, 1 <= p < inf, with no density
  assumption [A1, A2, A6] (Thm. 4.2, p. 15)
- C13: Over P0_Sigma the sieve classifier attains C n^(-(1+alpha) beta/((2+alpha) beta+d)),
  which is therefore the optimal rate there [A1, A2, A3, A7] (Thm. 4.3, p. 15)
- C14: Comparison, sup norm: for any estimate eta_bar and its plug-in rule f_bar, R(f_bar) -
  R(f*) <= 2 C0 ||eta_bar - eta||_inf^(1+alpha) [A1, A2] (Lemma 5.1, Eq. 5.1, p. 16)
- C15: Also P_X(f_bar != f*, eta != 1/2) <= C0 ||eta_bar - eta||_inf^alpha
  [A1, A2] (Lemma 5.1, Eq. 5.2, p. 16)
- C16: Comparison, Lp(P_X), 1 <= p < inf, alpha > 0: R(f_bar) - R(f*) <= C1(alpha,p)
  ||eta_bar - eta||_p^(p(1+alpha)/(p+alpha)), with C1 = 2 (alpha+p)/p (p/alpha)^(alpha/(alpha+p))
  C0^((p-1)/(alpha+p)) [A1, A2] (Lemma 5.2, Eq. 5.3, p. 17)
- C17: Going through an L2 regression rate and Lemma 5.2 gives n^(-(2 beta/(2 beta+d))
  (1+alpha)/(2+alpha)), which is suboptimal when alpha != 0, so that lemma is not the tool for
  sharp plug-in rates [A1, A2, A3] (p. 18)
- C18: Under strong density, Lemma 5.1 with sup-norm regression rates recovers C4 up to a log
  factor: (n/log n)^(-beta(1+alpha)/(2 beta+d)) [A1, A2, A3, A4] (Sec. 5, pp. 16-17)
- C19: For d = 1 and eta of bounded total variation, the sieve rate n^(-(1+alpha)p/((2+alpha)p+
  p+alpha)) with p > 2 beats the n^(-2(1+alpha)/(3(2+alpha))) proved earlier for a boosting
  procedure [A1, A2, A6] (Eq. 5.7, p. 18)

## Implementation notes

- Kernel conditions: K bounded below near 0, integrates to 1, with the moment and decay bounds of
  Eq. 3.3-3.6; no specific kernel is chosen (source: Eq. 3.3-3.6, p. 9)
- The estimators need beta (bandwidth, polynomial order) and, for the sieve, rho, alpha and a net
  of the class; no adaptive choice is given (source: p. 9, p. 14)

## Limitations / open questions

- Super-fast rates occur only for very particular distributions: alpha and beta cannot both be
  very large (pp. 10-11).
- The lower bound of C8 does not cover alpha beta > d (p. 12).
- Reader's objection to C5, by arithmetic: beta(1+alpha)/(2 beta+d) > 1 is equivalent to
  alpha beta > beta + d, not alpha beta > d (example: beta = 2, alpha = 1, d = 1 gives 0.8). The
  fast-rate condition alpha beta > d/2 is right. C1 still holds (C6, C10).
- Internal inconsistency: the optimality remark after Thm. 4.3 cites Theorems 3.5 and 4.3, where
  the P'_Sigma lower bound is Theorem 4.1 (p. 15).
- Link to farahmand2011action (not on main yet; reader's mapping): its action-gap condition is
  MA with |eta - 1/2| replaced by the gap |Q*(x,1) - Q*(x,2)|, P_X by rho*, alpha by zeta and
  C0 by c_g; it says the condition is inspired by the classification one (its p. 5) and its
  proof uses similar techniques (its p. 6).
- Reader's mapping, continued: the sup and Lp parts of its Theorem 1 follow Lemmas 5.1 and 5.2
  (C14, C16): same exponents 1+zeta and p(1+zeta)/(p+zeta), same Hoelder-Markov split. Its Lp
  constant differs, and it adds concentrability C(rho, rho*) for the multi-step MDP. Its AVI
  Theorem 2 inherits these exponents by applying Theorem 1.
- Reader's check: with gamma = 0, Q(x,1) = eta, Q(x,2) = 1 - eta and rho = rho* = P_X (so C = 1),
  the gap is 2|eta - 1/2| and c_g = C0 2^-zeta; its sup bound then equals 2 C0 eps^(1+alpha), C14.
- At p = 1 the Lp exponent is 1, so the margin gives no rate gain (reader's reading of C16).

## Related

- Farahmand 2011 (farahmand2011action, not on main yet): carries the margin condition and the
  comparison lemmas over to action values.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

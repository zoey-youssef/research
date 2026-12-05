---
id: antos2008learning
title: Learning near-optimal policies with Bellman-residual minimization based fitted policy iteration and a single sample path
authors: [András Antos, Csaba Szepesvári, Rémi Munos]
year: 2008
venue: Machine Learning 2008
url: https://hal.science/hal-00830201v1
arxiv:
doi: 10.1007/s10994-007-5038-2
pdf_sha256: 41d490e9a5607fe4a6447acf52c64a4237d4e5aabb0645864f7ad27122dc0790
tags: [fitted-policy-iteration, bellman-residual, finite-sample-bounds, concentrability, off-policy, beta-mixing, lstd, theory]
area: rl-algorithms
area2: offline-in-context-rl
status: read
read: 2026-12-05
---

# Learning near-optimal policies with Bellman-residual minimization based fitted policy iteration and a single sample path

## TL;DR

Fitted policy iteration from one off-policy trajectory, with a modified Bellman-residual loss that
is unbiased with single next-state samples (equal to LSTD for linear classes), and a
finite-sample bound with N^(-1/4) estimation error under mixing and concentrability conditions.

## Problem

Learning a controller from a fixed trajectory of a behaviour policy. The squared Bellman
residual averaged along a trajectory is biased, and earlier finite-sample off-policy control
results with function approximation covered only finite-horizon problems with independent
trajectories (p. 4, p. 31).

## Method

- Data {(X_t, A_t, R_t)} from pi_b; iterate Q_k = PEval(greedy(Q_{k-1})) over a class F^L, one
  function per action, L actions (Fig. 1, Sec. 3, p. 10).
- Naive loss has expectation (f - T^pi f)^2 + Var[R + gamma f(Y, pi(Y))], a smoothness penalty
  that never vanishes (p. 12).
- Modified loss L(f,h;pi) = ||f - T^pi f||_nu^2 - ||h - T^pi f||_nu^2 (Eq. 5, p. 12); empirical:
  (1/(NL)) sum_t sum_j I{A_t=a_j}/pi_b(a_j|X_t) [(f(X_t,a_j) - y_t)^2 - (h(X_t,a_j) - y_t)^2],
  y_t = R_t + gamma f(X_{t+1}, pi(X_{t+1})); Q = argmin_f sup_h (Eq. 7, Eq. 8, p. 13).
- Norms weight actions uniformly: ||f||_{p,nu}^p = (1/L) sum_j ||f_j||_{p,nu}^p (Eq. 3, p. 9).
- c_rho,nu(m) = sup over policies of ||d(rho P^pi_1...P^pi_m)/dnu||_inf, C_rho,nu = (1-gamma)^2
  sum_{m>=1} m gamma^(m-1) c(m); C_nu = sup_{x,a} dP(.|x,a)/dnu, a state density; the paper says
  C_rho,nu <= C_nu, which depends on how the density in c(m) is read (p. 18, p. 19; see
  Limitations).
- VC-crossing dimension V_Fx: VC dimension of the sets {x: f1(x) >= f2(x)}, f1, f2 in F; it
  controls the capacity of F composed with greedy policies (Sec. 4, p. 20).
- Approximation: E_inf = sup over greedy pi of inf_Q ||Q - T^pi Q||_nu; E_1 = sup over greedy pi
  and Q of inf_Q' ||Q' - T^pi Q||_nu; E^2 = E_inf^2 + E_1^2 (pp. 21-22).
- Dependent data: Yu's blocking with independent ghost blocks, then Pollard
  (Lemma 5, p. 24, p. 25).
- Propagation (Lemma 13, pp. 28-30): following Munos 2003 Lemma 4, Q* - Q^pi_{k+1} <=
  gamma P^pi* (Q* - Q^pi_k) + gamma E_k eps_k with eps_k = Q_k - T^pi_k Q_k and E_k =
  P^pi_{k+1}(I - gamma P^pi_{k+1})^-1 - P^pi*(I - gamma P^pi_k)^-1; weights alpha_k =
  (1-gamma) gamma^(K-k-1)/(1-gamma^(K+1)), Jensen, change of measure. The loss is nonnegative,
  so this one-sided recursion suffices (reader's reading).

## Assumptions

- A1: discounted MDP, compact state space in R^s, L actions, gamma in (0,1), bounded random and
  expected rewards (Sec. 2, p. 7)
- A2: one trajectory of a stationary stochastic behaviour policy, states strictly stationary
  with law nu and exponentially beta-mixing, beta_m <= beta_bar exp(-b m^kappa)
  (Sec. 4, p. 18)
- A3: the behaviour policy picks every action in every state with probability at least
  pi_b0 > 0 (Sec. 4, p. 18)
- A4: the behaviour policy's action probabilities are known and used as weights (p. 11)
- A5: F is bounded by Q_max <= R_max/(1-gamma) and has finite VC-crossing dimension
  (p. 21, Thm. 4, p. 22)
- A6: each min-max problem is solved exactly over F^L (Eq. 8, p. 13)
- A7: each policy is exactly greedy for the previous Q (Sec. 4.2, p. 28)
- A8: C_rho,nu is finite (p. 18)
- A9: C_nu is finite (p. 19)
- A10: linearly parameterised class (Prop. 2, p. 16)
- A11: regression case: F bounded with finite pseudo-dimension, exact least-squares fit
  (Sec. 4.1, p. 27)

## Claims

- C1: The modified empirical loss is an unbiased estimate of L(f,h;pi) for any fixed f, h, pi
  [A2, A3, A4] (Lemma 1, p. 13, p. 14)
- C2: With linearly parameterised functions the modified Bellman-residual solution coincides
  with LSTD, and the algorithm with LSPI [A4, A10] (Prop. 2, p. 16)
- C3: V_F+ <= V_Fx; for a vector space both equal its dimension; some classes with finite V_Fx
  lie in no finite-dimensional space; some with finite pseudo-dimension have infinite V_Fx
  [] (Prop. 3, p. 21)
- C4: With probability at least 1-delta, ||Q* - Q^pi_K||_rho <= 2 gamma/(1-gamma)^2
  [C_rho,nu^(1/2) (E(F^L) + (Lambda_N(delta/K) (Lambda_N(delta/K)/b v 1)^(1/kappa) /
  (C2 N))^(1/4)) + gamma^(K/2) R_max]; Lambda_N(delta) = (V/2) log N + log(e/delta) +
  log+(C1 C2^(V/2) v beta_bar), V = 3 L V_F+ + L(L-1) V_Fx, C2 = (1/2)(L pi_b0/(32 R^2))^2,
  R = (1+gamma) Q_max + Rhat_max. Depends on the reading of C_rho,nu; see Limitations
  [A1, A2, A3, A4, A5, A6, A7, A8] (Thm. 4, pp. 22-23)
- C5: The same bound holds in sup norm with C_nu in place of C_rho,nu. Its proof uses a lemma
  step that fails; see Limitations
  [A1, A2, A3, A4, A5, A6, A7, A9] (Thm. 4, p. 23)
- C6: The estimation term is of order ((V log N + log(K/delta))^(1+1/kappa)/N)^(1/4), so reusing
  the data over K iterations costs only log K; the authors think the exponent is a proof
  artifact and 1/sqrt(N) seems possible with (1+alpha) E(F^L)
  [A1, A2, A3, A4, A5, A6, A7, A8] (p. 23)
- C7: Evaluation step, with a possibly data-dependent greedy policy: ||f' - T^pi f'||_nu^2 <=
  E_inf^2 + E_1^2 + sqrt(Lambda_N(delta)(Lambda_N(delta)/b v 1)^(1/kappa)/(C2 N)) with
  probability at least 1-delta [A1, A2, A3, A4, A5, A6] (Lemma 11, p. 27)
- C8: Regression corollary (gamma = 0, one action): least squares on a stationary exponentially
  beta-mixing sequence has ||f' - r||_nu^2 within the same square-root term of
  inf_f ||f - r||_nu^2 [A1, A2, A11] (Sec. 4.1, p. 27)
- C9: For any sequence Q_k bounded by Q_max, 0 <= k < K, and p >= 1:
  ||Q* - Q^pi_K||_{p,rho} <= 2 gamma/(1-gamma)^2 [C_rho,nu^(1/p) max_k ||eps_k||_{p,nu} +
  gamma^(K/p) R_max], and the sup-norm analogue with C_nu. See the objection under
  Limitations [A1, A7, A8, A9] (Lemma 13, p. 28, p. 30)
- C10: The error propagation extends Munos 2003, which needed C_nu finite, to the weaker
  C_rho,nu finite [A1, A8] (Sec. 5, p. 32)
- C11: C_rho,nu is finite when limsup (1/m) log c_rho,nu(m) <= 0, and C_rho,nu <= C_nu. The
  inequality fails if c(m) is a state-action density; see Limitations [A1] (pp. 18-19)
- C12: Exponential mixing gives polynomial estimation rates; with algebraic mixing the bound
  would decay only logarithmically in the sample size [A2] (p. 4)

## Implementation notes

- The trajectory needs N+1 states: y_N uses X_{N+1} (source: Eq. 7, p. 13)
- For linear classes solve the LSTD normal equations with weights I{A_t=a_j}/pi_b(a_j|X_t)
  instead of the min-max (source: Eq. 14, p. 16)
- Start from any Q_{-1} in F^L; the first policy is greedy for it (source: Sec. 3, p. 10)
- How to solve the min-max for nonlinear classes is not given; it can be hard (source: p. 17)
- No experiments or code (source: assumption)

## Limitations / open questions

- Open: VC-crossing dimension of trees and networks, choosing function sets adaptively,
  continuous actions, unbounded classes (Sec. 6, pp. 32-33).
- Stationarity is assumed for simplicity; the authors believe it can be relaxed (p. 4).
- Reader's objection to C4, C5, C9 and C11 (inference). rho P^pi_1...P^pi_m is a measure on
  state-action pairs (p. 9), nu is a state measure, and Def. 2 does not say which density it
  means (p. 18). Reading (a), state-action density against nu extended uniformly over the L
  actions (Eq. 3, p. 9): the step bounding rho A_k holds (p. 29) and so does Eq. 21 (the
  rho-norm half of C9), but c(m) >= L for m >= 1, so C_rho,nu >= L and C_rho,nu <= C_nu (C11,
  p. 19) fails when C_nu < L; in general only C_rho,nu <= L C_nu follows. Reading (b), density of
  the state marginal against nu: C_rho,nu <= C_nu holds, but rho A_k puts its action mass on
  the policy's action while nu spreads it over L actions, so Eq. 21 needs L C_rho,nu in place
  of C_rho,nu. C4 rests on Eq. 21.
- The same objection for sup norm: Eq. 22 (C9's other half) needs L C_nu in place of C_nu under
  either reading. Its proof also takes rho a Dirac at each state (p. 28), which bounds only the
  action-averaged norm (Eq. 3), so the supremum over actions can cost a further L^(1/p).
  C5 rests on Eq. 22.
- Counterexample (reader's inference): one state, L actions, reward 1 on a1 only, every policy
  picks a2 (ties broken to a2), Q_k = 0 except Q_k(a1) = -d for small d > 0. Then
  ||eps_k||_{2,nu} = (1+d)/sqrt(L), C_nu = 1, and C_rho,nu is L under (a) and 1 under (b).
  ||Q* - Q^pi_K|| = gamma/(1-gamma) on every action. For large L and K this exceeds Eq. 22
  under both readings and Eq. 21 under (b), not Eq. 21 under (a).
- Reader's note: the bound quoted before Eq. 24, Q* - Q^pi_0 <= 2 R_max/(1-gamma), is looser
  than Eq. 24 needs (p. 29). Immediate rewards cancel in Q* - Q^pi, which gives
  2 gamma R_max/(1-gamma) and hence Eq. 24 as stated; nothing is lost.
- Reader's note: A5 needs a bounded class, while C2 is about linear spaces; the paper says all
  results transfer to LSTD/LSPI (p. 17) without treating truncation.
- Internal inconsistency: pi_{k+1} is greedy for Q_k (p. 22, p. 28), but the proof of Theorem 4
  takes pi_K greedy for Q_K (p. 30).
- How it underpins later work (reader's inference): Farahmand 2010 (farahmand2010propagation,
  not on main yet) quotes a Prop. 1 of this form as its API baseline; whether its version
  carries the same factor-L gap was not checked here. farahmand2011action (not on main yet)
  inherits the line through those AVI and API analyses.

## Related

- extends [[munos2003error]]: finite-sample, single-trajectory version of its API error
  propagation.
- related [[munos2008finite]]: value iteration counterpart with a generative model, same
  concentrability coefficient.
- Munos 2007 (munos2007bounds, not on main yet): AVI counterpart of the propagation.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

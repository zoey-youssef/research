---
id: skalse2022defining
title: Defining and Characterizing Reward Hacking
authors: [Joar Skalse, Nikolaus H. R. Howe, Dmitrii Krasheninnikov, David Krueger]
year: 2022
venue: NeurIPS 2022
url: https://arxiv.org/abs/2209.13085
arxiv: 2209.13085
doi:
pdf_sha256: d9a8567f6d5bc9fa23754b93391b02aac7750c29240b86a89c5248b048cbe8fc
tags: [reward-hacking, reward-misspecification, proxy-reward, theory, goodharts-law]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Defining and Characterizing Reward Hacking

## TL;DR

Defines a proxy as hackable when two policies are ranked oppositely by proxy and true reward, and
proves no non-trivial, non-equivalent unhackable pair exists on all stationary policies (or any set with an open
subset). On finite policy sets unhackable pairs always exist; simplifications need a dimension condition.

## Problem

"Reward hacking" (optimising an imperfect proxy reward lowers the true reward) had examples but no
formal definition, so there was no way to say when optimising a proxy is safe (Sec. 1, p. 1). The
paper asks when improving a policy under the proxy could ever make it worse under the true reward,
without assuming anything about the path the optimiser takes (Sec. 1, pp. 1-2).

## Method

Pure theory; no model is trained. The note's claims are the paper's theorems and worked examples.

### Setup

- Finite MDP without reward, (S, A, T, I, γ); reward functions R(s, a, s') are compared through
  the expected discounted return J of policies (Sec. 4.1, p. 4).
- A policy's discounted visit counts F^π(s, a) embed it in Euclidean space, and J(π) = ⟨R, F^π⟩ is
  linear in them (Sec. 4.1, p. 4; App. B, p. 14).
- Definition 1: R1 and R2 are hackable on a policy set Π if there are π, π' in Π with J1(π) < J1(π')
  and J2(π) > J2(π'); otherwise unhackable. The relation is symmetric, and not transitive (Sec. 4.2,
  p. 5).
- Definition 2: R2 is a simplification of R1 on Π if R1's strict inequalities become weak ones in R2
  (and R1's equalities stay equalities) and R2 equates at least one pair that R1 separates;
  simplification is an asymmetric special case of unhackability (Sec. 4.2, p. 5).
- Two reward functions are equivalent on Π if they order Π identically, and a reward is trivial if
  it is constant on Π (Sec. 4.2, p. 5).

### Architecture and sizes

- none (no learned model). The finite-case results were computed with a released software suite
  for the two-state example (Sec. 5.2, p. 8; App. D.3, p. 22).

### Objective

- none (no optimisation is run). The quantity analysed is the ordering of policies by J (Sec. 4.2,
  p. 5).

### Training and compute

- none; the checklist says no model training was done (checklist, p. 13).

### Design choices

- Hackability is defined over all pairs in a policy set, with no assumption about the optimiser's
  path; the paper argues this fits deep RL, where optimisation is poorly understood (Sec. 1, p. 2).
  It is strict by design, and the paper says it is "arguably too strict" (Sec. 6.1, p. 9).
- Because the definition is symmetric, the paper notes restricting to monotonically improving
  sequences or to ε-suboptimal policies does not change the main result (Sec. 4.2, p. 5; C1).
- Policy sets matter: the results are given separately for all stationary policies, sets with an
  open subset, and finite sets (Sec. 5, p. 5).

## Assumptions

- A1: The environment is a finite MDP (finite S and A, |A| > 1, all states reachable) and rewards are
  Markov functions R(s, a, s') with finite mean (Sec. 4.1, p. 4, Sec. 6.1, p. 9).
- A2: Policies are compared by expected discounted return, with no assumption about which path
  through policy space the optimiser follows (Sec. 1, p. 2, Sec. 4.2, p. 5).
- A3: Return is linear in the policy's discounted state-action visit counts (Sec. 4.1, p. 4).
- A4: The policy set is the one the claim names: all stationary policies, or a set containing an open
  set of them, or a finite set with at least two policies of distinct visit counts, or (C8) an infinite set
  without an open subset (Sec. 5, p. 5).
- A5: Hackability is a property of an environment and policy set, not of how likely a hacking policy
  is to be found; improbable hackable pairs count the same as likely ones (Sec. 6.1, p. 9).

## Claims

- C1: On the set of all stationary policies, any two reward functions that are unhackable and
  non-trivial are equivalent. The same holds on any policy set containing an open set, hence on
  the sets of ε-suboptimal policies and of δ-deterministic policies, and on all non-stationary
  policies [A1, A2, A3, A4] (Thm. 1, Sec. 5.1, pp. 6-7).
- C2: A simplification (non-trivial) of a reward is therefore impossible on any policy set with an
  open subset, as it is a special case of unhackability [A1, A2, A3, A4] (Sec. 5.1, p. 6).
- C3: For any finite set of policies containing at least two with distinct visit counts (deterministic
  policies are a special case), and any reward R1, there is a non-trivial reward R2 such that R1 and
  R2 are unhackable but not equivalent [A1, A2, A3, A4] (Thm. 2, Sec. 5.2, p. 7).
- C4: On a finite policy set, R1 has a non-trivial simplification iff
  dim(Z1 ∪ … ∪ Zm) ≤ dim(F(Π)) − 2, where the Z are the visit-count differences within each set of
  equal-valued policies; in particular any R with at least two policies and no two equal in value
  has one [A1, A2, A3, A4] (Thm. 3, Sec. 5.2, p. 7, Sec. 5.2, p. 8).
- C5: Not every reward has a non-trivial simplification on the deterministic policies. In the paper's
  two-state example (2 states, 2 actions, γ = 0.5, four deterministic policies) of the 24 strict
  orderings 12 are realisable by some reward, and setting three policies equal always forces the
  fourth equal, leaving only trivial simplification [A1, A2, A3, A4] (Sec. 5.2, p. 8, App. D.1, pp. 19-20).
- C6: In the cleaning-robot example (a policy is the set of rooms cleaned, J = sum of room rewards)
  a proxy and true reward are hackable iff there are two room sets whose proxy values and true
  values are ordered oppositely. With true [1, 1, 1], dropping a room (proxy [1, 1, 0]) is
  unhackable but proxy [1, 0, 0] is hackable. With true [1, 1.5, 2] the flattened proxy [1, 1, 1] is
  unhackable, but with true [1, 1.5, 3] it is hackable. This holds because a policy here is a deterministic
  set of rooms; over all stationary policies C1 makes a non-equivalent proxy hackable [A1, A3, A4] (Sec. 2, pp. 2-3, Fig. 1, p. 2,
  App. D.2.1, pp. 20-21).
- C7: Narrowing a reward does not by itself keep it safe: a step function approximating a Gaussian
  reward over a one-dimensional state is hackable, because a 50/50 mix of two neighbouring states
  can beat staying put under the Gaussian and lose under the step [A1, A3] (Fig. 3, Sec. 5.1, p. 6).
- C8: For infinite policy sets without open subsets the outcome varies: for three policies A, B, C
  with J1(C) < J1(B) < J1(A) and J2(C) = J2(B) < J2(A), R2 simplifies R1 on one constructed set (Π_a,
  Fig. 5a) and does not on another (Π_b, Fig. 5b, where R2 swaps the order of two policies X and Y)
  [A1, A3, A4] (Sec. 5.3, Fig. 5, p. 8).
- C9: In any rewardless MDP any policy is optimal under some reward function (R = 0 on actions in the
  policy's support, -1 elsewhere), so a reward can specify any behaviour [A1] (Prop. 3, App. C,
  p. 19).
- C10: The paper concludes that reward hacking has to be prevented by limiting the set of possible policies or
  controlling (for example limiting) optimisation, or by approaches not based on optimising a reward (it names
  imitation learning, constrained RL, quantilizers and incentive management). On learned rewards it says they are
  "almost certainly hackable, and so cannot be safely optimized", and recommends using such approaches as a means of
  learning a policy in a safe, controlled setting that is then validated before deployment. It reads a narrow-task
  reward used as a proxy for broad human values as invariably hackable. The authors caution against strong
  conclusions because of the strictness of their definition [A1, A2, A5] (Sec. 7, p. 10, Sec. 6.2, p. 10,
  Sec. 6.1, p. 9).
- C11: Potential-based shaping: with R'(s, a, s') = R(s, a, s') + γΦ(s') − Φ(s) and E[Φ(S0)] = 0 over the initial
  state, J'(π) = J(π) for all policies, which the paper recalls from Ng et al. 1999 in the proof of its Prop. 2.
  Reader's inference, not stated in the paper: for a fixed Φ with a different E[Φ(S0)], J' differs from J by the constant
  −E[Φ(S0)] (the shaping terms telescope), so shaped and unshaped rewards order all policies the same, are
  equivalent, and hence unhackable against each other. A Φ that changes during learning is outside this
  statement [A1, A2] (App. B.1, p. 15).

## Implementation notes

- The software that computes representable policy orderings, simplifications and reward functions
  for a finite environment and policy set is at github.com/nikihowe/reward-hacking-paper
  (source: App. D.3, p. 22).
- The Markov-reward results are stated for stationary policies. For non-stationary policies and
  non-Markov rewards, an analogous construction is described for the "any policy can be optimal"
  statement (source: footnote 3, p. 4; App. C, p. 19).
- Hackability of a given pair on a finite policy set can be tested by comparing J1 and J2 over all
  pairs; the paper doesn't give a procedure for large or continuous policy classes (source:
  assumption).

## Limitations / open questions

- Only finite MDPs and Markov rewards; conditions for simplification are "somewhat opaque", and the
  infinite policy set case is incomplete (Sec. 6.1, p. 9).
- The definition is strict, and symmetric: a policy that is good under the true reward but bad under
  the proxy counts as hacking, though complex ones of that kind are unlikely to be found during
  optimisation. Approximate and probabilistic versions are left for future work (Sec. 6.1, p. 9).
- Unhackability guarantees no hacking, but hackable pairs do not imply hacking in practice; the paper
  says empirical work is needed on what drives its occurrence and severity (Sec. 6.1, p. 9).
- Open question: Theorem 1 says non-trivial unhackable pairs need a restricted policy set. How small a
  restriction (for example, a bound on the divergence from a reference policy) is enough in
  practice is not studied.
- The printed definitions of Π_a and Π_b in Sec. 5.3 (p. 8) are identical text, so the sets can only
  be told apart from Fig. 5 (typo in the paper, reader's reading).
- The paper mentions potential shaping only inside a proof (App. B.1, p. 15), not as a result about hackability;
  the equivalence of a fixed-Φ shaped reward in C11 is the reader's inference. Whether a state potential learned
  during training keeps this is not answered here.

## Related

- related [[burda2019largescale]]: its Pong result (episode length grows while returns plateau, C13)
  is an empirical instance of optimising a signal that diverges from the intended one.
- related [[klissarov2024motif]]: the oracle-task hallucination hack there (C7) is an instance of the
  hackable-proxy situation C1 formalises.
- related Pan et al. 2022 (pan2022effects, on this branch, not on main yet): the empirical study of
  hacking in proxies that this paper's Sec. 3 calls the first peer-reviewed work on it.
- related [[ng1999policy]]: this paper recalls its shaping result in the proof of Prop. 2 (App. B.1, p. 15, C11) and
  cites it for reward equivalence by policy ordering (Sec. 3, p. 4); a fixed-Φ shaped reward is equivalent in
  J up to a constant (reader's inference), so adds no hackability, while a Φ that changes during learning
  (ng1999policy A8) is outside both statements.
- related [[christiano2017deep]]: a learned reward from human preferences is the kind of proxy C10 says cannot be
  safely optimised (the paper cites Christiano 2019 and Stiennon et al. 2020, not this paper, Sec. 6.2, p. 10).
- related [[brown2019extrapolating]]: a learned reward from ranked demonstrations, the kind of proxy C10 says
  should not be optimised as if it were a specification.
- our setting (untested): our design is outcome terms with fixed weights plus a learned resource value. C1 says that
  against the set of all stationary policies no non-equivalent proxy is unhackable, so reward design alone cannot be
  what rules out hacking; the paper's prescriptions are to limit the policy set, control optimisation, validate a
  policy trained on a learned reward before deployment, or avoid optimising a reward (C10). A fixed-Φ shaping term
  would add no hackability (C11, reader's inference); a learned potential that changes while the agent trains is
  not covered. Whether the fixed terms are hackable by a shmup agent in practice is not answered by this paper (A5).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

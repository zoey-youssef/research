---
id: dick2026korobov
title: "Quasi-polynomial tractability of the star discrepancy via Korobov's p-sets"
authors: [Josef Dick, Friedrich Pillichshammer]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.23944
arxiv: 2612.23944
doi:
pdf_sha256: 669af3377cfecc3db13a86a5265f158e1aa0f7e9bbdfe10a22a8ace73c70d70b
tags: [discrepancy, quasi-monte-carlo, sampling, tractability, number-theory, theory]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# Quasi-polynomial tractability of the star discrepancy via Korobov's p-sets

## TL;DR

Shows that explicit number-theoretic point sets (Korobov's p-sets) reach star discrepancy ε in
dimension s with a number of points quasi-polynomial in s and 1/ε, via low-order projections and a
truncated inclusion-exclusion. Constants are astronomically large; no numerics.

## Problem

Point sets with star discrepancy polynomial in the dimension exist by a probabilistic argument, but
no explicit construction is known; classical explicit sets need exponentially many points in s for
the unweighted discrepancy (Sec. 1, p. 2).

## Method

### Setup

- A prime p; points in [0,1)^s. P_{p,s} = {({n/p}, {n²/p}, …, {n^s/p}) : 0 ≤ n < p}, p points;
  Q_{p²,s} uses n/p² with p² points; R_{p²,s} = {({k/p}, {ak/p}, …, {a^(s−1)k/p})}, p² points
  (Sec. 2, p. 4).
- Measured: star discrepancy, the largest gap between the empirical and uniform measure over boxes
  anchored at 0 (Sec. 2, p. 4).

### Architecture and sizes

- L_M = (2/π) log M + 7/5 and c_0 = 3.5911…, the root of c(log c − 1) = 1 (Sec. 2, p. 5).

### Objective

- Bound D*_N(P) by ε with N as small as possible: quasi-polynomial tractability means
  N_min(ε, s) ≤ C exp(t (1 + log s)(1 + log 1/ε)) (Sec. 2, p. 4).

### Training and compute

- none

### Design choices

- Bound the projections of every order d by exponential sums (Weil bound for P, a p²-adic
  splitting for Q, zero counting for R) (C6).
- Transfer them to the whole star discrepancy by truncating inclusion-exclusion at order
  k ≈ c_0 log(1/ε) instead of s (C5).

## Assumptions

- A1: p is a prime at least 3 and the points are one of Korobov's three p-sets (Sec. 2, p. 4, Thm. 2, p. 5)
- A2: Product weights 1 ≥ γ_1 ≥ γ_2 ≥ … > 0 with finitely many above ε (Sec. 3, p. 6)
- A3: Every projection of order at most min(k, s) of an N-point multiset has discrepancy at most A L^order, with A > 0 and L ≥ 1 (Eq. 2, Sec. 4, p. 9)

## Claims

- C1: Classical-type bounds: D*(P_{p,s}) ≤ (s/√p) L_p^s, D*(Q_{p²,s}) ≤ (2s/p) L_{p²}^s and
  D*(R_{p²,s}) ≤ (s/p) L_p^s [A1] (Thm. 2, p. 5).
- C2: For every k < s the dimension exponent s is replaced by k at the price of an additive
  (e+1) e^(−k/c_0): e.g. D*(P_{p,s}) ≤ (e+1)e^(−k/c_0) + (s/√p)(e s L_p / k)^k, and likewise for
  Q and R [A1] (Thm. 2, p. 5).
- C3: Every prime with log p ≥ 50(1 + log s)(1 + log 1/ε) gives D*(P_{p,s}) ≤ ε, and such a
  prime at most 4 e^(x_0) exists, x_0 the right-hand side; Q and R reach ε for every prime with
  log(p²) ≥ x_0, and one with N = p² ≤ 16 e^(x_0) exists.
  So the star discrepancy is quasi-polynomially tractable with exponent t ≤ 50 by explicit
  deterministic sets [A1] (Sec. 2, p. 5, p. 11).
- C4: For every prime p ≥ 3, D*(P_{p,s}) ≤ 5 exp(−log p / (4 c_0 log(e s L_p))) + s/p^(1/4), with
  matching bounds for Q and R in N = p², so the dimension enters the exponent of p only through
  log s [A1] (Sec. 2, p. 5).
- C5: Transfer principle: under the projection bound, D*_N ≤ A L^s when k ≥ s, and when k < s,
  D*_N ≤ (1 + 1/e) ε + A (e s L / k)^k for every k ≥ c_0 (1 + log 1/ε) [A3] (Thm. 10, p. 9, p. 10).
- C6: A projection of P_{p,s} on coordinates v with largest index d has extreme discrepancy at
  most |v|/p + ((d−1)/√p)(L_p^|v| − 1), with analogous bounds for Q and R [A1] (Prop. 8, p. 7).
- C7: The weighted star discrepancy of P_{p,s} is at most max(ε, D*(P_{p,min(s,s_ε)})), s_ε the
  number of weights above ε, so one prime at most 4 exp(50(1 + log max(1, s_ε))(1 + log 1/ε))
  reaches ε in every dimension [A1, A2] (Sec. 3, p. 6).
- C8: With γ_j ≤ C j^(−α) for some C ≥ 1 and α > 0, weighted star discrepancy ε needs at most
  exp(κ(C,α)(1 + log 1/ε)²) points, independently of s [A1, A2] (Sec. 3, p. 6).

## Implementation notes

- The points are cheap to generate: coordinate j of point n of P_{p,s} is n^j mod p, divided by p,
  so an iterative modular product per coordinate suffices (source: Sec. 2, p. 4).
- Compute the powers in integers wide enough for products mod p, or mod p² for Q (source:
  assumption).

## Limitations / open questions

- Admitted: the dependence on s is quasi-polynomial, not polynomial, so the explicit-construction
  problem in its polynomial form stays open (Sec. 1, p. 3).
- Reader's observation: x_0 ≥ 50 for every s and ε, so the guaranteed prime is beyond about e^50
  even in one dimension; the bounds say nothing about point sets of practical size (p. 5).
- No numerical computation of any discrepancy.
- Proofs not checked by the reader.
- The authors declare that Claude Opus 5.5 and chatGPT-6.1 Terra were used in preparing the
  article and that they verified the generated mathematics (p. 14).

## Related

- related [[godbole2024playbook]]: advises low-discrepancy sequences for quasi-random hyperparameter
  search ([[godbole2024playbook#C6]]); this paper's guarantees apply only at sizes far beyond that use.
- related [[dick2013quasi]]: survey of quasi-Monte Carlo; it reports that point sets with star
  discrepancy at most C sqrt(s/n) exist, without a construction ([[dick2013quasi#C8]]), the gap
  this paper narrows with explicit sets.
- related (our setting, untested): weak only; it touches quasi-random hyperparameter search, but
  its guarantees start beyond about e^50 points, so they say nothing about our runs.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

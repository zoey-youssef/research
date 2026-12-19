---
id: takens1981turbulence
title: "Detecting strange attractors in turbulence"
authors: [Floris Takens]
year: 1981
venue: "Dynamical Systems and Turbulence, Warwick 1980 (Lecture Notes in Mathematics 898), 1981"
url: https://math.ucdavis.edu/~saito/data/synchrosqueezing/takens_detect-strange-attractors-turbulence.pdf
arxiv:
doi: 10.1007/BFb0091924
pdf_sha256: 20603bb2151fb5db8a4cc5cee032482a095754e60d6d9712e0f00540740170af
tags: [delay-embedding, dynamical-systems, takens-theorem, attractor, state-reconstruction, partial-observability, chaos, theory]
area: maths-foundations
area2: memory
status: read
read: 2026-12-17
---

# Detecting strange attractors in turbulence

<!-- Version read: a scan of the published chapter (pp. 366-381 of the volume). Page references are PDF
pages (printed page - 365). -->

## TL;DR

For a generic pair of deterministic dynamics and scalar measurement on a compact m-dimensional state
space, 2m+1 successive readings pin down the state (an embedding), so the attractor's dimension and
entropy can be computed from that one time series.

## Problem

Turbulence experiments record one quantity over time, such as one velocity component at one point of
a fluid between rotating cylinders (pp. 1-2). The question was whether such data come from a "strange
attractor", a fractal long-run set of a chaotic finite-dimensional system, as Ruelle and Takens had
proposed, rather than the Landau-Lifschitz picture of ever more superposed frequencies; a power
spectrum doesn't settle it (pp. 1-3). Applying the theory to the fluid rests on a hypothesis that the
data are meant to test: its infinite-dimensional state space has a smooth finite-dimensional invariant
attracting manifold carrying the long-run motion (p. 2).

## Method

### Setup

- A compact manifold M (a smooth, finite-sized state space) of dimension m; dynamics either a smooth
  invertible map φ (discrete time) or the flow of a vector field X (continuous time); an observable
  y: M → ℝ, one number read from each state (p. 4).
- "Generic" means true on an open and dense set of the choices: typical, not every case (Thm. 1, pp. 4-6).

### Architecture and sizes

- The delay map Φ(x) = (y(x), y(φ(x)), ..., y(φ^2m(x))), 2m+1 numbers (Thm. 1, p. 4). An embedding is
  a smooth one-to-one map with a smooth inverse onto its image, so the vector identifies the state.
- From samples a_i = y(φ_iα(p)) taken every α time units: a greedy set of windows (a_i, ..., a_i+n),
  each at least ε from the earlier ones in the largest-difference distance; C_n,ε is how many there
  are (Sec. 4, p. 12).

### Objective

- Limit capacity D(S): how fast the number of ε-separated points of a set S grows as ε shrinks,
  lim inf of ln s(S,ε) / (-ln ε); it can be a non-integer (Sec. 3, pp. 9-11).
- Topological entropy: the exponential growth rate, in orbit length n, of the number of orbits that can
  be told apart at resolution ε, then ε → 0 (p. 13).

### Training and compute

- none

### Design choices

- Work on the data itself, not on its power spectrum, which the author doubts holds the information
  (p. 1).
- Delay samples (C1, C2) rather than time derivatives (C3, stated for completeness and not used
  further) (pp. 6-7).
- Limit capacity instead of Hausdorff dimension; that it was chosen because it is computable from
  separated points is the reader's inference (Sec. 3, pp. 9-10).

## Assumptions

- A1: The state lives on a compact manifold of finite dimension m, or a non-compact one with proper
  observables (p. 4, p. 6).
- A2: The evolution is deterministic and autonomous, a fixed diffeomorphism or vector field with no
  inputs and no noise (p. 4).
- A3: The observable is a smooth real function of the state, at least C² (C^(2m+1) for derivatives)
  (p. 4, p. 7).
- A4: The pair (dynamics, observable) is generic (p. 4).
- A5: The readings are exact, without measurement noise (reader's inference, p. 14).
- A6: The starting point p lies in its own positive limit set L⁺(p) (the states it keeps returning
  near), its samples φ_iα(p) are dense in L⁺(p) and (φ_α, y) is generic (Sec. 4, p. 11).
- A7: The whole infinite sequence of samples is available (p. 12).

## Claims

- C1: For a smooth diffeomorphism φ and observable y on a compact m-manifold, it is a generic property
  that x → (y(x), y(φ(x)), ..., y(φ^2m(x))) is an embedding into ℝ^(2m+1)
  [A1, A2, A3, A4] (Thm. 1, p. 4).
- C2: The same holds for a generic vector field and observable with samples one time unit apart
  [A1, A2, A3, A4] (Thm. 2, p. 6).
- C3: The same holds with y and its first 2m time derivatives in place of delayed samples
  [A1, A2, A3, A4] (Thm. 3, p. 7).
- C4: For any vector field and point p there is a residual (generic) set of sampling intervals α for
  which the sampled map and the continuous flow have the same positive limit set of p
  [A1, A2] (Thm. 4, p. 8).
- C5: (Corollary 5) For generic (X, y, p, α), meaning generic (X, y) and α satisfying generic
  conditions that depend on X and p, L⁺(p) is mapped by an embedding of M one-to-one onto the set of
  limit points of the delay vectors of length 2m+1 sampled every α [A1, A2, A3, A4] (Sec. 2, p. 9).
- C6: Distances in M and between the corresponding delay vectors have ratios bounded above and away
  from zero, so metric properties such as dimension carry over [A1, A2, A3, A4] (p. 9).
- C7: The limit capacity of L⁺(p) equals lim over n → ∞ of lim inf over ε → 0 of ln C_n,ε / (-ln ε),
  and the limit is reached for every n ≥ 2m [A1, A2, A3, A4, A5, A6, A7] (Sec. 4, p. 12).
- C8: The topological entropy of φ_α on L⁺(p) equals the limit over ε → 0 of the lim sup over n of
  ln C_n,ε / n [A1, A2, A3, A4, A5, A6, A7] (Sec. 4, pp. 12-13).
- C9: If the dimension estimate keeps growing with n, describing the evolution on a finite-dimensional
  manifold is a mistake; a non-integer limit is evidence for a strange attractor; if the data don't
  show both limits existing and finite, the Landau-Lifschitz and Ruelle-Takens pictures are both
  rejected [A1, A2, A3, A4, A5, A6] (p. 14).
- C10: With N samples, the count over the first N-n of them is proposed as an approximation of C_n,ε
  when it differs by only about 1 or 2% from the count over half that range, and is reliable only for
  ε well above the measurement errors (a heuristic, not proved) [A2, A6] (pp. 13-14).
- C11: Computing time probably increases rapidly with dimension for this scheme, as it does in the
  calculations of Yorke and others with a different scheme [] (p. 14).

## Implementation notes

- The distance between windows is the largest absolute difference over their n+1 entries, and the
  greedy set starts with index 0 (source: Sec. 4, p. 12).
- The entropy formula on p. 12 prints "n → 0" under the lim sup; the proof uses n → ∞, which C8 follows
  (source: p. 12, p. 13).
- The paper gives no rule for choosing the sampling interval α or the range of ε in finite noisy data
  (source: p. 8, p. 14).

## Limitations / open questions

- Genericity says nothing about a particular observable; with symmetries it must be read within the
  symmetric class, which the theorems here don't treat (p. 2).
- It is not known whether the lim inf and lim sup in the two formulas can be replaced by limits (p. 14).
- Whether limit capacity and Hausdorff dimension can differ on limit sets of smooth flows seems open
  (p. 11).
- Parts of the embedding problem had been treated independently by others (Aeyels; Packard et al.),
  as the author notes (p. 4).
- Open question (reader): 2m+1 is sufficient; how many samples does a given game observation need?

## Related

- related [[hausknecht2015deep]]: studies replacing a window of 4 frames with a recurrent layer under
  partial observability; this theorem is a condition under which a window suffices, for systems without
  inputs.
- related [[mnih2015human]]: stacks the last 4 frames as the network input, a delay vector of
  image observations without the past actions.
- related [[kalman1960filtering]]: the linear, noisy, known-model counterpart of recovering a hidden
  state from a history of measurements.
- related [[lusch2018universal]]: learns coordinates for nonlinear dynamics from data; compare its
  input assumptions with A1-A5.
- related (our setting): untested. Frame stacking is a delay embedding, and this is the classic reason
  to expect short windows to recover velocities and phases, such as bullet motion. It does not cover
  our games as they stand: player actions and random numbers are inputs (against A2), sprites appearing
  and vanishing make the state map non-smooth and its dimension variable (against A1, A3), pixels are
  quantised, and anything off screen for longer than the window needs memory. The 2m+1 bound also
  concerns a single scalar, and m for a shmup screen is large.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

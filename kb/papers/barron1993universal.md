---
id: barron1993universal
title: "Universal Approximation Bounds for Superpositions of a Sigmoidal Function"
authors: [Andrew R. Barron]
year: 1993
venue: IEEE Transactions on Information Theory 39(3):930-945, 1993
url: http://www.stat.yale.edu/~arb4/publications_files/UniversalApproximationBoundsForSuperpositionsOfASigmoidalFunction.pdf
arxiv:
doi: 10.1109/18.256500
pdf_sha256: a62ff05de58e165aa35505b4f2b9cc80e48c611f6db7aa589aa26440ec0e72de
tags: [theory, approximation-theory, universal-approximation, curse-of-dimensionality]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# Universal Approximation Bounds for Superpositions of a Sigmoidal Function

## TL;DR

A network with one hidden layer of n sigmoid units can reach squared error of order 1/n on
functions whose Fourier transform has a finite first moment; n fixed basis functions cannot do
better than order 1/n^(2/d) in the worst case (d inputs). Existence results, not a fast algorithm.

## Problem

It was already known that one-hidden-layer sigmoidal networks can approximate any continuous
function on a compact set (Cybenko; Hornik et al.), but not how the error falls as units are
added, nor how that depends on the input dimension d (Sec. I, p. 1). Classical expansions
(polynomials, splines, trigonometric series) need a number of parameters exponential in d
(Sec. II, p. 2).

## Method

### Setup

- Target f on R^d, approximated on a bounded set B (for example a ball of radius r) in squared
  error averaged over any probability measure on B (Sec. I, p. 1; Sec. III, p. 4).
- Smoothness class: f has a Fourier representation whose magnitude distribution has a finite
  first moment, C_f = integral of |ω| over it; in words, f does not wiggle too much on average
  (Eq. 2-3, Sec. I, p. 1). For a general set B the class Γ_{C,B} bounds the integral of
  sup over x in B of |ω·x| by C (Eq. 10, Sec. III, p. 4).

### Architecture and sizes

- f_n(x) = sum over k of c_k φ(a_k·x + b_k), plus c_0: one hidden layer of n sigmoidal units,
  (d+2)n+1 parameters (Eq. 1, Sec. I, p. 1).
- A sigmoidal φ is bounded, measurable, tends to 1 at +∞ and to 0 at −∞ (Sec. I, p. 1).

### Objective

- Integrated squared error between f and f_n; on data, the sum of squared errors at the sample
  points (Eq. 5, Sec. I, p. 1; Eq. 7, Sec. II, p. 3).

### Training and compute

- none

### Design choices

- Adapt the basis functions (the weights a_k, b_k), not only the output weights: this is what
  separates the 1/n upper bound from the fixed-basis lower bound (C1, C3, C4) (Sec. II, p. 2).
- Proof idea: f is an average (infinite convex combination) of sinusoids, each close to a sum of
  step functions, each a limit of sigmoids; a random sample of n of them already gives error
  order 1/n (Lemma 1, attributed to Maurey; Sec. IV, pp. 5-6).
- Add units one at a time (Jones's greedy step) so that each step searches only one unit's
  parameters (C7) (Sec. VIII, p. 9).

## Assumptions

- A1: The target has a Fourier representation on B with C_{f,B} ≤ C, the first moment of the
  Fourier magnitude distribution measured by sup over B of |ω·x| (Sec. III, Eq. 10, p. 4)
- A2: Error is squared error averaged under a probability measure on a bounded set B containing
  the origin (the centre can be moved) (Sec. III, p. 4, Sec. V, p. 7)
- A3: The units are sigmoidal: bounded, measurable, with limits 1 and 0 (Sec. I, p. 1)
- A4: The inner weights a_k may be arbitrarily large (Sec. VI, p. 7)
- A5: The optimisation over unit parameters is solved: exactly, or per added unit to within a
  stated tolerance (Sec. VIII, Thm. 5, p. 9)
- A6: C_f grows only moderately with the input dimension (Sec. II, p. 3)
- A7: The lower bound is for the uniform measure on the cube [0,1]^d and basis functions fixed
  without looking at f (Sec. X, p. 13)
- A8: For the estimation bound, the sigmoid meets a smoothness condition and the network's
  parameters are bounded, as in the author's companion paper (Sec. II, p. 3)
- A9: The sigmoid takes values in [0,1] (Thm. 3, p. 7)

## Claims

- C1: For every f in Γ_{C,B}, every sigmoidal φ, every probability measure and every n ≥ 1 there
  is a one-hidden-layer network of n units with squared error ≤ (2C)^2/n, output weights summing
  in absolute value to ≤ 2C and c_0 = f(0); on a ball of radius r this is (2 r C_f)^2/n
  [A1, A2, A3, A4] (Thm. 1, p. 4, Prop. 1, p. 1)
- C2: A note added in proof improves the constant: for a sigmoid with range [0,1] the bound is
  C_{f,B}^2/n; choices with limits ±1 also satisfy it, with output weights summing to ≤ C when
  C_{f,B} ≤ C [A1, A2, A3, A4, A9] (p. 15)
- C3: For any n fixed basis functions, some f in Γ_C has L2 error at least
  κ (C/d) (1/n)^(1/d), κ a universal constant ≥ 1/(8π e^(π−1)); squared error therefore cannot be
  uniformly smaller than order 1/n^(2/d) [A1, A7] (Thm. 6, Eq. 59, p. 13)
- C4: Hence for d ≥ 3 adaptive sigmoidal bases beat fixed bases over the class Γ_C, for any C
  [A1, A3, A4, A7] (Sec. I, p. 2, Sec. II, pp. 2-3)
- C5: The dimension can still enter through C_f: if it is exponentially large in d, an
  exponentially large n is needed; bounded derivatives guarantee finite C_f but not a
  non-exponential one [A1] (Sec. II, p. 3)
- C6: With inner-weight scale at most τ, the error is ≤ 2C (n^(-1/2) + δ_τ), δ_τ measuring the
  sigmoid's distance from a step; for the logistic sigmoid τ ≥ n^(1/2) ln n keeps order n^(-1/2)
  [A1, A2, A3, A9] (Thm. 3, Eq. 28-32, p. 7)
- C7: Adding one unit at a time with earlier units' parameters fixed reaches squared error ≤ c'/n,
  if each step is optimised to within ε_n ≤ ρc'/(n(n+ρ)) of the best, where c' ≥ b^2 − ||f||^2,
  ρ = c'/(b^2 − ||f||^2) − 1 and b bounds the norm of the candidate units; this attains the
  bounds of Thm. 1, 3 and 4 [A1, A2, A3, A5] (Thm. 5, Eq. 42-45, p. 9)
- C8: The curse of dimensionality is avoided in accuracy, not computation: it is not known whether
  any algorithm can be proven to produce accurate estimates for this class in time polynomial
  in d [] (Sec. II, p. 4)
- C9: A network fitted by least squares on N sample points has training error ≤ c'_f/n
  [A1, A3, A4, A5] (Sec. II, Eq. 7, p. 3)
- C10: Citing the author's companion paper: mean squared error of the estimated network is bounded
  by a constant times C_f^2/n + (nd/N) log N, giving order C_f ((d/N) log N)^(1/2) at
  n ~ C_f (N/(d log N))^(1/2) [A1, A8] (Sec. II, p. 3)
- C11: The network needs order nd parameters where series expansions need order n^d, which the
  author says permits satisfactory estimators even in moderately high dimensions
  [A1, A6] (Sec. XI, p. 14)
- C12: The same bound holds for functions on a Hilbert space, so it does not depend on a finite
  dimension; a Gaussian-process characteristic function with unit variance has C_f ≤ 1 and error
  ≤ 4/n on the unit ball [A1, A3, A4] (Thm. 4, Eq. 36-39, p. 8)
- C13: C_f is moderate for some families (a Gaussian: ≤ d^(1/2); ridge functions: independent of
  d) and typically exponential in d for radial functions [A1] (Sec. IX, pp. 10-11)
- C14: Continuous partial derivatives of order floor(d/2)+2 are sufficient for f to be in the
  class on every bounded set, though the resulting bound on C_f can be large [] (Sec. IX, p. 12)
- C15: The 1/n bound is not the best rate for sigmoidal networks: for d = 1 standard methods give (r C_f/n)^2, and for
  d > 1 the worst-case rate of sigmoidal networks cannot be better than (1/n)^(1+2/d) (cited); the exact rate for each
  d is open [A1] (Sec. II, p. 3)

## Implementation notes

- none

## Limitations / open questions

- The results say a good network exists; finding it is a multimodal search with no known
  polynomial-time algorithm (Sec. II, pp. 3-4, Sec. VIII, p. 9)
- There is a gap between the upper rate 1/n and the known lower rate for sigmoidal networks
  (Sec. II, p. 3)
- C_{f,B} depends on how f is extended outside B; finding the best extension is open
  (Sec. II, p. 3)
- Only one hidden layer is analysed; closure properties show some deeper sigmoidal networks are
  also in the class (Sec. IX, p. 12)
- Open question: whether the functions our agents must learn from pixels (policies, value
  functions) have a small C_f is unknown; the paper says nothing about them.

## Related

- related (our setting): none concrete (untested). It bounds how well a wide one-layer network can
  fit a smooth function in principle, not how PPO or a convolutional encoder trains on a small
  GPU. The loosest analogy (reader's inference) is that adapting where basis functions sit, as
  Gaussian splatting does, can beat a fixed basis; the theorems cover neither Gaussians nor images.
- related [[munos2008finite]]: its loss bounds for fitted value iteration carry the function class's
  approximation error as a term; this paper bounds such a term for one network class, in squared
  error and for smooth targets only (reader's inference).
- related [[antos2008learning]]: the same kind of approximation-error term in fitted policy
  iteration (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

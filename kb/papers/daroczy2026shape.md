---
id: daroczy2026shape
title: "The Shape of Memory: Topological Realization Theory for State-Affine Systems"
authors: [Bálint Daróczy, Juan-Pablo Ortega, Mihály Petreczky, Florian Rossmannek]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.26108
arxiv: 2612.26108
doi:
pdf_sha256: b9cccb9c956be3206008eee62e3a84b8b71d339dc29f7b180786768feb8df643
tags: [state-affine-systems, reservoir-computing, fading-memory, realization-theory, echo-state-networks]
area: memory
area2:
status: read
read: 2026-12-17
---

# The Shape of Memory: Topological Realization Theory for State-Affine Systems

## TL;DR

Proves that an input/output map of an infinite past is realisable by a stable state-affine system
exactly when it forgets distant inputs, and by a contractive one when it forgets exponentially;
contractive echo state networks then have exact, in general infinite-dimensional, affine versions.

## Problem

Reservoir computing works with functionals of semi-infinite input sequences, whose realisations
are stable systems, possibly with infinite-dimensional states. Classical realization theory for
state-affine systems (Sontag) works with finite input words and algebraic notions, so it does not
say which such functionals a stable system realises or what its canonical form is (Sec. 1, pp. 1–3).

## Method

### Setup

- A state-affine system (SAS) is x_t = f(x_{t−1}, u_t) with f(·, u) continuous affine in the state
  for every input u, on a locally convex space X; with a continuous affine readout h it is a SAS
  with outputs. The inputs may enter f arbitrarily (Sec. 2, p. 3).
- Stable: composing f over an ever longer input history converges, from any start, to a state
  functional H_f; the output functional is h∘H_f (Sec. 2, p. 3).

### Architecture and sizes

- Canonical state spaces are built as spaces of functions of (input history, time) with values in
  the output space, under pointwise convergence (universal system) or weighted sup norms joined
  by an inductive limit (regular envelope) (Sec. 4, p. 8, Sec. 5, p. 10).
- Nothing is implemented or measured.

### Objective

- none

### Training and compute

- none

### Design choices

- Span-reachability is defined with closures of affine spans, needed in infinite dimensions
  (Sec. 2, p. 4).
- Regular (contractive, bounded-inhomogeneity) systems get their own canonical object because
  universal systems cannot live on normable infinite-dimensional spaces (C3).

## Assumptions

- A1: the input sequences are semi-infinite, discrete-time, and the set of histories is closed
  under removing and appending inputs (Sec. 1, p. 3)
- A2: the systems are state-affine, with time-invariant state and output maps that are continuous
  in the state (Sec. 2, p. 3)
- A3: the output space is a Banach space (Sec. 5, p. 10)
- A4: the output space is finite-dimensional (Sec. 2, p. 6)
- A5: the input set is compact and every sequence over it is admissible; the state space is
  finite-dimensional (App. E, p. 14)
- A6: inputs are deterministic sequences; stochastic inputs are left to future work (Sec. 6, p. 11)

## Claims

- C1: A map of input histories has the input forgetting property (the effect of the older inputs
  vanishes) iff it is the output functional of a stable SAS with outputs, equivalently of a
  universal one [A1, A2] (Thm. 4.2, p. 8, Sec. 4, p. 9)
- C2: Among span-reachable stable realisations there is a universal one that receives a morphism
  from each; it is observable and unique up to unique isomorphism, and in finite dimensions
  universal means span-reachable, observable and stable [A1, A2] (Thm. 2.12, Prop. 2.10,
  Prop. 2.16, pp. 4–5)
- C3: With finite-dimensional output, a universal system with a normable state space is
  finite-dimensional [A1, A2, A4] (Prop. 2.17, p. 6)
- C4: In infinite dimensions span-reachable, observable and regular is not enough for
  universality or for being a regular envelope: an explicit system on ℓ^p is all three and
  neither [A1, A2] (Sec. 3, pp. 7–8)
- C5: A bounded map has the uniform input forgetting property iff it is realised by a uniformly
  stable SAS with bounded inhomogeneity, with a Banach state space when the output space is
  Banach [A1, A2] (Prop. 4.6, p. 9)
- C6: A map forgets exponentially and uniformly iff it is realised by a regular (contractive) SAS,
  equivalently by a regular envelope, which is observable and unique up to isomorphism
  [A1, A2, A3] (Thm. 5.3, p. 10, Prop. 3.8, p. 7)
- C7: An echo state network σ(Ax + Cu + ζ) with A of spectral radius below 1, a bounded (into [−1,
  1]^n) 1-Lipschitz σ and Lipschitz readout has an exact realisation by a regular SAS, in general
  infinite-dimensional [A1, A3] (Sec. 5, p. 11, Sec. 1, p. 3)
- C8: A finite-dimensional stable SAS with jointly continuous state map and compact inputs is
  regular, that is contractive in some norm [A1, A2, A5] (Prop. E.4, p. 14)

## Implementation notes

- none

## Limitations / open questions

- Canonicalisation and model-reduction algorithms from these constructions are left as future
  work (Sec. 6, p. 11).
- The authors do not suggest using infinite-dimensional SAS in place of recurrent networks
  (Sec. 5, p. 10).
- Example 5.6 states spectral radius below 1 with a 1-Lipschitz σ (p. 11); contraction in some norm
  of Ax alone does not obviously give it after a componentwise σ (reader's question, not checked).
- Open question: how large a finite state approximates the exact realisation of a given network?

## Related

- related [[zhang2026kdaplus]]: its delta-rule updates are affine in the state, so it is a SAS
  (reader's observation); it is contractive only under uniform strict decay (its App. C.4,
  p. 18) and otherwise merely non-expansive, while C6 needs contraction for exponential forgetting.
- related (our setting): none; it is theory with no concrete link to our agents, kernels or
  graphics work (reader's inference).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

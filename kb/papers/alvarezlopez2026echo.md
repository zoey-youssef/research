---
id: alvarezlopez2026echo
title: Echo states, synchronization, and universality for continuous-time recurrent neural networks
authors: [Antonio Álvarez-López, Juan-Pablo Ortega, Florian Rossmannek]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.30242
arxiv: 2612.30242
doi:
pdf_sha256: fac0f0694c604445bc9e57b64a4fa4843258675fd9e41817901a852b76fd59ae
tags: [reservoir-computing, echo-state-property, fading-memory, recurrent-networks, dynamical-systems]
area: maths-foundations
area2: memory
status: read
read: 2026-12-27
---

# Echo states, synchronization, and universality for continuous-time recurrent neural networks

## TL;DR

Theory of when a continuous-time recurrent system's state is fixed by its input history alone, forgets
its initial state, and recovers the state of the system it observes. Contraction suffices but is not
necessary, and contracting networks can still approximate any fading-memory filter.

## Problem

Echo-state and fading-memory theory is mostly discrete-time, and outside the contracting case the
uniqueness of the state, its continuity in the history and the forgetting of initial states are
different properties whose relations were not clear. No result gave contracting continuous-time RNNs
with affine readouts that approximate every fading-memory filter (Sec. 1, p. 2, p. 5).

## Method

### Setup

- Inputs u are continuous, bounded by M, from a class closed under time shifts; u- is the history up
  to now, and U- the set of histories (Sec. 2.1, p. 5).
- A reservoir is ẋ = f(x, u) with state in R^d, f continuous and locally Lipschitz in x, and a
  continuous readout y = h(x) (Sec. 2.3, p. 7).
- The bounded-past echo state property (ESP): for every history there is exactly one state trajectory
  over the past that stays bounded; its value now is the state functional H_f (Sec. 2.3,
  Eq. 17, p. 8).
- Fading memory (FMP): the input-output functional is continuous for uniform convergence on finite
  windows, so the distant past matters little (Sec. 2.2, p. 6).
- Pullback attraction: start from any bounded state ever further back and arrive at the same state
  now. Forward forgetting: two starts driven by the same input approach each other (Sec. 2.4, p. 9).

### Architecture and sizes

- The CTRNN is ẋ = -αx + σ(Ax + Bu + b), y = Cx + c, with one leak rate α > 0 and σ globally
  Lipschitz, applied per unit; its forward-Euler steps with αΔ in (0, 1] are the leaky echo state
  network (Eq. 38-39, Sec. 3.4.3, p. 18).
- No state dimension or size is fixed in the universality result (Thm. 5.4, p. 36).

### Objective

- none

### Training and compute

- none

### Design choices

- Only past boundedness is required of the selected trajectory: requiring boundedness over all time
  can select a state that depends on future input (Eq. 17, p. 8).
- ESP is defined as uniqueness, not through contraction, which is only a sufficient condition (C5,
  C10).

### In plain words

- The state "depends only on the input history" when, of all trajectories the same past inputs could
  produce from different starting states, only one stays bounded (ESP). It "forgets where it
  started" when runs started further and further back agree now (pullback) or runs from two starts
  converge as time goes on (forward): the paper shows these differ without the extra conditions of
  C2-C3 (C6, C7).

## Assumptions

- A1: Inputs are continuous and uniformly bounded, from a shift-invariant class (Sec. 2.1, p. 5).
- A2: The system is a deterministic ODE ẋ = f(x, u), continuous and locally Lipschitz in x, with no
  time dependence beyond the input (Sec. 2.3, p. 7).
- A3: The echo state property is the bounded-past one: among trajectories bounded over the whole
  past (Eq. 17, p. 8).
- A4: The system is radially dissipative (large states are pulled inward, ⟨x, f(x, v)⟩ ≤ -κ‖x‖² +
  c0‖x‖), or is forward complete with a uniformly absorbing ball of radius R* (Thm. 3.3, p. 11,
  Sec. 3.2, p. 12).
- A5: The set of input histories is compact for uniform convergence on finite windows, for example
  equi-Lipschitz inputs (Sec. 2.1, p. 6, Prop. 3.4, p. 12).
- A6: The system is contracting: a one-sided Lipschitz bound with rate λ > 0 holds for all states and
  inputs (Prop. 3.6, p. 13).
- A7: The input is a continuous observation ω of an autonomous flow on a compact space (Sec. 4.1,
  p. 20).
- A8: The observed system lives on a compact smooth n-dimensional manifold without boundary, with a
  C² vector field (Sec. 4.3, p. 23).
- A9: The reservoir's contraction rate exceeds the rate β at which the observed flow expands
  backwards in time (Prop. 4.11, p. 24).
- A10: The observed flow has finitely many equilibria, each with n distinct eigenvalues (Sec. 4.4,
  p. 30).
- A11: The activation σ is C¹, 1-Lipschitz, with σ(0) = 0 and σ'(0) = 1 (Thm. 4.14, p. 27).
- A12: The recurrent system is a CTRNN with a single scalar leak rate (Sec. 3.4.3, p. 18).
- A13: The observed flow and observation are backward distinguishable: distinct states give distinct
  input histories (Eq. 54, p. 24).
- A14: They are backward infinitesimally distinguishable: every nonzero tangent vector changes some
  past observation to first order (Eq. 55, p. 24).
- A15: The reservoir is uniformly exponentially incrementally stable: two states under one input
  approach at least as fast as K e^(-λt) times their initial gap, with K ≥ 1, λ > 0; this is weaker
  than A6 (Eq. 18, p. 9).
- A16: The selected past states have one common bound over all input histories (Eq. 20, p. 9).
- A17: The activation σ is bounded (Prop. 3.16, p. 19).
- A18: Either A10 holds or the observation has at least 2n+1 channels (Prop. 4.25, p. 32).

## Claims

- C1: If the bounded-past ESP holds and the selected past states have one common bound over all
  histories, the state is continuous in the input history (fading memory), so every continuous
  readout gives a fading-memory filter; no contraction is needed [A1, A2, A3, A16]
  (Prop. 3.1, p. 9).
- C2: A dissipative system has at least one bounded past solution for every history, every one of
  norm at most c0/κ (with an absorbing ball and forward completeness instead of dissipativity, at
  most R*; Remark 3.5, p. 12); a past solution is pullback attracting exactly when it is the only bounded one,
  and the ESP then gives fading memory [A1, A2, A3, A4] (Thm. 3.3, p. 11).
- C3: With dissipativity, the ESP and a compact history set, pullback and forward attraction are
  uniform over histories and bounded sets of initial states, so initial states are forgotten
  uniformly [A1, A2, A3, A4, A5] (Prop. 3.4, p. 12).
- C4: A contracting system forgets initial states exponentially at rate λ, has the ESP and fading
  memory, its echo state stays within sup‖f(0, v)‖/λ, and if f is Lipschitz in the input the state's
  change is bounded by the input differences weighted by e^(-λr) at lag r [A1, A2, A3, A6]
  (Prop. 3.6, p. 13).
- C5: The bounded-past ESP can hold without exponential forgetting: ẋ = -x + tanh(x + u) has the ESP,
  pullback attraction and fading memory but no exponential incremental stability [A1, A3]
  (Sec. 3.4.3, p. 19, p. 20).
- C6: Without dissipativity, neither the ESP nor pullback attraction implies the other, and pullback
  attraction, ESP and fading memory together do not imply forward forgetting (scalar
  counterexamples) [A1, A2, A3] (Sec. 3.3, p. 14, p. 15).
- C7: Without a compact history set, ESP, fading memory and dissipativity do not give uniform
  forgetting (constant inputs approaching zero) [A1, A2, A3] (Sec. 3.3, p. 15).
- C8: A linear system ẋ = Ax + Bu has the bounded-past ESP exactly when every eigenvalue of A has
  negative real part [A1, A3] (Sec. 3.4.1, p. 16).
- C9: For state-affine systems ẋ = A(u)x + b(u), uniform exponential stability of the homogeneous
  part gives the ESP and fading memory; a common quadratic Lyapunov matrix suffices for it, while
  every A(v) being Hurwitz separately does not [A1, A3] (Prop. 3.12, p. 16, p. 17).
- C10: A CTRNN with α > Lip(σ)‖A‖ is contracting at rate α - Lip(σ)‖A‖, so has the ESP, pullback
  attraction and fading memory [A1, A3, A12] (Sec. 3.4.3, p. 19).
- C11: A CTRNN with bounded activation has a bounded past solution for any weights and any α > 0,
  with every unit within sup|σ|/α, but not necessarily only one: ẋ = -x + tanh(ax) has three
  equilibria for a > 1 [A1, A3, A12, A17] (Prop. 3.16, p. 19).
- C12: A damped oscillator's position and momentum can be identical after two different force
  histories, so no readout of them separates the two; adding the contact-action coordinate to the
  state makes a target that depends on it linear [A1, A3] (Sec. 3.4.2, p. 17, p. 18).
- C13: With the ESP and a continuous state functional on the observed histories, there is exactly
  one synchronisation map Ψ from observed state to reservoir state, and exponential incremental
  stability makes it attract every bounded set of initial states uniformly [A2, A3, A7, A15]
  (Prop. 4.2, p. 21).
- C14: Under dissipativity or an absorbing ball, the ESP on observed histories holds exactly when
  such a synchronisation map exists and attracts all bounded sets uniformly [A2, A3, A4, A7]
  (Sec. 4.2, p. 22).
- C15: The ESP alone gives neither a differentiable synchronisation map nor one stable under small
  changes of the system; even among contracting reservoirs the derivative changes without bound as
  the contraction rate approaches zero [A2, A3, A7] (Sec. 4.3, p. 23).
- C16: If the reservoir (with C¹ f and ω) contracts faster than the observed flow expands backwards,
  Ψ is C¹ and depends continuously on the reservoir and the observation; a C¹ embedding then needs
  distinct states to have distinct input histories, and every infinitesimal state change to show in
  some past observation [A6, A7, A8, A9] (Prop. 4.11, p. 24, p. 25).
- C17: For d ≥ 2n+1 and C² observations, a CTRNN contracting faster than β (α - ‖A‖ > β) whose
  synchronisation map is a C¹ embedding of the observed manifold (so its state can be recovered)
  exists exactly when the two observability conditions hold; at fixed leak rate the C¹ embedding
  survives small changes of the weights and small C¹ changes of the observation
  [A7, A8, A9, A11, A12, A13, A14] (Thm. 4.14, p. 27).
- C18: With a connected manifold, a synchronisation map that is a C¹ embedding, and exponential
  stability, the error in the recovered state is at most twice the Lipschitz constant of Ψ⁻¹ times
  the sum of the decayed initialisation error and the measurement error [A7, A8, A15]
  (Prop. 4.16, p. 28).
- C19: Feeding a readout back as input, contraction of the driven reservoir does not by itself make
  the reconstructed manifold attracting in closed loop [A7, A8] (Sec. 4.3, p. 28, p. 29).
- C20: A fixed linear reservoir with eigenvalue real parts below -2β and reachable subspace of
  dimension at least 2n+1 embeds the observed manifold for an open dense set of C¹ or C²
  observations, with no condition on periodic orbits [A7, A8, A10] (Thm. 4.21, p. 31).
- C21: A chain of d ≥ 2n+1 identical leaky filters with leak above 2β, fed one scalar signal, embeds
  the manifold for generic observations (a continuous-time Takens analogue) [A7, A8, A10]
  (Sec. 4.4, p. 33).
- C22: Every C² observation meeting the two observability conditions admits a (2n+1)-dimensional
  CTRNN with α - ‖A‖ > β and a C¹ embedding synchronisation map; its weights may depend on the
  observation [A7, A8, A9, A11, A12, A13, A14] (Thm. 4.14, p. 27, Sec. 4.4, p. 33).
- C23: CTRNNs with affine readouts and any globally Lipschitz non-affine activation approximate any
  fading-memory functional uniformly on a compact history set, with any prescribed contraction
  margin α - Lip(σ)‖A‖ > μ; the state dimension is not bounded [A1, A5, A12] (Thm. 5.4, p. 36).
- C24: A function of the observed state can be approximated by such a network's readout exactly when
  states with the same input history give it the same value [A1, A7, A12] (Sec. 5, p. 39).
- C25: In the construction of Theorem 4.14, a small input gain η keeps the embedding but multiplies
  the coefficient of the measurement error in C18's bound by 1/η relative to rescaled coordinates, so
  recovery is more sensitive to noise [A7, A8, A9, A11, A12, A13, A14] (Prop. 4.16, p. 28).
- C26: Generic existence: for k = 1 or 2, the observations that admit a (2n+1)-dimensional CTRNN
  with α - ‖A‖ > β and a C¹ embedding synchronisation map form an open dense subset of the C^k
  observations [A7, A8, A9, A11, A12, A18] (Sec. 4.4, p. 33).
- C27: A C¹ observation meets the two observability conditions exactly when finitely many past
  sampling times, not necessarily equally spaced and possibly depending on the observation, give
  delay coordinates that are a C¹ embedding of the manifold [A7, A8] (Prop. 4.18, p. 29).

## Implementation notes

- Sufficient check for a leaky tanh or ReLU network in this continuous form: compare the leak α with
  the largest singular value of the recurrent matrix A (Lip(σ) = 1); α larger gives C10 for every
  input. It is not necessary (source: Sec. 3.4.3, p. 19).
- The bounded activation alone gives existence of a bounded state, not uniqueness, so it is no
  evidence of forgetting (source: Prop. 3.16, p. 19).
- To test a trained network empirically, drive it with one input sequence from two or more initial
  states and follow the distance between the states; this can show failure to forget but cannot
  prove the property for all histories (source: assumption).
- A discrete-time recurrent core (a GRU or LSTM, or an Euler step) is not covered by these theorems
  except through the Euler correspondence, which the paper gives for the equation only, not for the
  properties (source: Sec. 3.4.3, p. 18).

## Limitations / open questions

- Theory only: no experiments, and nothing about what training does to the weights.
- Open in the paper: whether a fixed nonlinear CTRNN embeds generic observations; whether the
  reconstructed manifold attracts in closed loop with trained readouts; how state dimension relates
  to accuracy, contraction and memory decay in the universality theorem; stochastic inputs and
  numerical discretisation (Sec. 6, p. 40).
- The embedding and universality results are existence statements: the constructions use small gains,
  large leak rates and copies of blocks, and give no size bounds (reader's reading, Thm. 4.14, p. 27,
  Thm. 5.4, p. 38).
- Inputs come from an autonomous flow in Sec. 4, so the reconstruction results do not cover an agent
  whose own actions change what it observes (reader's reading, Sec. 4.1, p. 20).
- The authors say they used ChatGPT, Claude and Gemini to develop and check arguments and verified
  them independently (p. 40).

## Related

- extends [[takens1981turbulence]]: a fixed linear reservoir, such as a chain of 2n+1 leaky filters,
  takes the place of delay coordinates for generic observations (C20, C21).
- related [[daroczy2026shape]]: the discrete-time side of the same question, which input-output maps a
  stable recurrent system realises and how that depends on how fast they forget inputs.
- related [[zhang2026oscillations]]: a contracting state forgets old inputs exponentially (C4), while
  that paper argues that holding order favours modes that do not decay (C13 there).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: lusch2018universal
title: Deep learning for universal linear embeddings of nonlinear dynamics
authors: [Bethany Lusch, J. Nathan Kutz, Steven L. Brunton]
year: 2018
venue: Nature Communications 2018
url: https://www.nature.com/articles/s41467-018-07210-0
arxiv:
doi: 10.1038/s41467-018-07210-0
pdf_sha256: 04f977dbce9c42a23925a5eafb0a913153834e1219d5afe5f8473d895dceb3c3
tags: [koopman, linear-latent-dynamics, autoencoder, dynamical-systems, continuous-time]
area: world-models
area2:
status: read
read: 2026-12-17
---

# Deep learning for universal linear embeddings of nonlinear dynamics

<!-- Read from the publisher's open-access PDF (10 pages) and Supplementary Information
(supp.pdf, 3 pages); the brief's PubMed Central page PMC6251871 is the same article. -->

## TL;DR

Trains an autoencoder whose latent state advances by a linear map, approximating Koopman
eigenfunctions; an auxiliary network lets the eigenvalues vary with the latent state, so systems
with a continuous spectrum (pendulum, cylinder wake model) fit in two or three latent variables.

## Problem

Koopman eigenfunctions give coordinates in which nonlinear dynamics are linear, but they are hard
to find and represent; learned versions were large and hard to interpret (p. 2).
Systems with a continuous spectrum, such as the pendulum whose frequency falls as energy rises,
need many harmonics in a fixed linear model (p. 3, p. 4).

## Method

### Setup

- Discrete-time system x_{k+1} = F(x_k), often a continuous system sampled every Δt (Eq. 1, p. 3).
- Data: trajectories from random initial conditions, solved with MATLAB's ode45; 5000 for test,
  5000 for validation, 5000 to 20,000 for training (p. 8).
- Output: encoder y = φ(x), decoder x = φ⁻¹(y) and a linear map K with y_{k+1} = K y_k (p. 4).

### Architecture and sizes

- Fully connected ReLU encoder, decoder and auxiliary network with linear output layers (p. 8).
- Hidden layers × width, discrete spectrum / pendulum / fluid on manifold / fluid off manifold:
  2×30, 2×80, 1×105, 1×130; auxiliary network 3×10, 1×170, 1×300, 2×20 (Table 3, p. 8).
- K is block diagonal; each complex pair μ ± iω gives the 2×2 block
  exp(μΔt)·[[cos ωΔt, −sin ωΔt], [sin ωΔt, cos ωΔt]] (Eq. 4, p. 4).
- The auxiliary network maps y_j² + y_{j+1}² to (μ, ω) for a complex pair, and y_j to λ for a real
  eigenvalue (p. 8).

### Objective

- α1(L_recon + L_pred) + L_lin + α2·L_∞ + α3‖W‖² (Eq. 11, p. 8).
- L_recon: MSE of decoding the encoded first state; L_pred: MSE in state space of m-step
  predictions through K^m, m = 1..S_p; L_lin: MSE between φ(x_{m+1}) and K^m φ(x_1) in latent
  space over the whole trajectory; L_∞ penalises the worst-case error (Eq. 12-15, p. 8).
- α1 / α2 / α3: 0.1 / 1e-7 / 1e-15 (discrete), 0.001 / 1e-9 / 1e-14 (pendulum),
  0.1 / 1e-7 / 1e-13 (fluid 1), 0.1 / 1e-9 / 1e-13 (fluid 2); S_p = 30 for all four
  (Table 4, p. 8).
- With eigenvalues that vary along a trajectory, K^m is the product K(λ_1)…K(λ_m) (p. 8).

### Training and compute

- TensorFlow, Adam at learning rate 0.001, early stopping on validation error (p. 8).
- One NVIDIA K80: 2 h for the discrete-spectrum model, 6 h for each of the others (p. 8).
- Training trajectories × length, batch: discrete 5000×51, 256; pendulum 15,000×51, 128; fluid 1
  15,000×121, 256; fluid 2 20,000×101, 128 (Table 2, p. 8).
- Pendulum and fluid models are first pretrained for 5 minutes as plain autoencoders (p. 8).
- A random hyperparameter search per system; the model with the lowest validation error is
  reported (p. 8, p. 9).

### Design choices

- Auxiliary network for state-dependent eigenvalues, instead of a larger fixed model (C3).
- Eigenvalues of the pendulum and fluid models parameterised by the latent radius, imposed after
  the unconstrained network failed to converge to a unique, interpretable solution (C4).
- Multi-step losses in both state and latent space (Eq. 13-14, p. 8); no ablation reported.
- ReLU rather than sigmoid activations: the authors report much faster training (p. 8).

## Assumptions

- A1: The dynamics are autonomous and deterministic, with no control input: the next state is a
  function of the current state (Eq. 1, p. 3).
- A2: The full state is observed, noise-free, from numerical solutions of the system's equations
  (reader's inference, p. 8).
- A3: The intrinsic dynamics are very low-dimensional (two or three latent variables in every
  example) (reader's inference, p. 5, p. 8).
- A4: The number of latent coordinates and the eigenvalue types (real or complex) are chosen by
  hand from knowledge of the system (p. 4, p. 7).
- A5: The training data covers the region and the transients the model is asked to predict
  (p. 6, p. 8).

## Claims

- C1: Mean-squared errors are of order 1e-7 to 1e-6 on all four datasets, with test error close
  to training error: test 1.5e-7 (discrete spectrum), 1.1e-7 (pendulum), 5.5e-7 (fluid on the
  slow manifold), 2.9e-6 (fluid off it) [A1, A2, A3, A4, A5] (Table 1, p. 5).
- C2: On a two-state system with a discrete spectrum, the model recovers coordinates that flatten
  the slow manifold and the true eigenvalues −0.05 and −1, even when the eigenvalues are free to
  vary with the state [A1, A2, A3, A4, A5] (Fig. 3, p. 5).
- C3: With the auxiliary network, the nonlinear pendulum's continuous spectrum is captured by one
  conjugate pair of eigenfunctions, where networks without it would need a harmonic expansion, a
  larger and less interpretable model (argued, not ablated) [A1, A2, A3, A4, A5]
  (p. 5).
- C4: Without a constraint on how eigenfunctions and eigenvalues vary in space, the pendulum
  network did not converge to a unique, interpretable solution; requiring radial symmetry in the
  latent coordinates fixed this [A1, A3] (p. 5).
- C5: The pendulum model's prediction horizon (steps until 10% relative error) shortens as the
  initial energy rises, while predictions stay quite accurate [A1, A2, A3, A4, A5]
  (Fig. 4c, p. 5).
- C6: On the mean-field model of cylinder flow at Reynolds number 100, the learned frequency stays
  very close to the constant −1 while the damping varies strongly with the latent radius and
  changes sign outside the limit cycle [A1, A2, A3, A4, A5] (p. 6).
- C7: The fluid model predicts trajectories that start off the attractor from the initial
  condition alone, so nonlinear transients are captured when the training data represents them
  enough [A1, A2, A3, A4, A5] (Fig. 6c, p. 6).

## Implementation notes

- Initial weights are uniform in [−1/√a, 1/√a] for input dimension a; biases start at 0
  (source: p. 8).
- Sampling times: t = 0 to 1 in steps of 0.02 (discrete, pendulum), 0 to 6 in steps of 0.05
  (fluid on manifold), 0 to 1 in steps of 0.01 (fluid off manifold) (source: p. 8).
- System constants: μ = −0.05, λ = −1 for the discrete example; μ = 0.1, ω = 1, A = −0.1,
  λ = 10 for the fluid model (source: p. 5, p. 6).
- Code: github.com/BethanyL/DeepKoopman, not checked by the reader (source: p. 9).

## Limitations / open questions

- The authors list: need for much diverse data and computation, doubtful generalisation beyond
  the training data, choosing the latent dimension and classifying the spectrum by hand, and
  only relatively low-dimensional examples (p. 7).
- "High-dimensional" flow is represented by the three-state mean-field model that generates the
  training trajectories; the flow fields are shown as modes of those states (reader's
  observation, Eq. 8-10, p. 5, Fig. 6a, p. 7).
- No baseline or ablation is run against this model, so the gain from the auxiliary network is
  argued rather than measured (reader's observation).
- Open question: how to add actions; nothing here covers controlled systems, though the authors
  name nonlinear control as a future direction (p. 8).

## Related

- related [[hafner2024mastering]]: also learns latent dynamics, but from pixels and actions with a
  nonlinear recurrent transition; here the transition is forced to be linear and has no actions.
- related (our setting): untested, ours: a linear latent step is one matrix-vector product, an
  easy GPU kernel, but the paper has no actions, no pixels and only two or three latent variables.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

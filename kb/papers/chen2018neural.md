---
id: chen2018neural
title: Neural Ordinary Differential Equations
authors: [Ricky T. Q. Chen, Yulia Rubanova, Jesse Bettencourt, David Duvenaud]
year: 2018
venue: NeurIPS 2018
url: https://arxiv.org/abs/1806.07366
arxiv: 1806.07366
doi:
pdf_sha256: 32195e2c86f3886279395e93b8b99f2e5d242cb6306eaf2b239ed68b66bce151
tags: [neural-ode, continuous-time, adjoint-method, normalizing-flows, time-series]
area: world-models
area2:
status: read
read: 2026-12-17
---

# Neural Ordinary Differential Equations

<!-- arXiv v6 (9 Oct 2026) read. v6 corrects the function-evaluation counts of Fig. 3c (footnote 1,
p. 4). Its acknowledgements also thank a reader for pointing out an unsupported claim about
parameter efficiency (p. 10). -->

## TL;DR

Defines a network by the derivative of its hidden state, evaluated by a black-box ODE solver and
trained with the adjoint method in constant memory in depth. Shows it on MNIST classification,
continuous normalizing flows and a latent model of irregularly sampled toy time series.

## Problem

Residual networks, RNN decoders and flows compose discrete steps (Eq. 1, p. 1). Backpropagating
through an ODE solver costs much memory and adds numerical error (p. 2); RNNs need observations
binned into fixed intervals (p. 2, p. 6); normalizing flows pay a cubic cost for the Jacobian
determinant (p. 4).

## Method

### Setup

- Hidden state defined by dh/dt = f(h(t), t, θ); the output is the solution at time T from h(0),
  the input layer (Eq. 2, p. 1).
- A loss on the solver's output is differentiated by solving a second ODE backwards in time for
  the adjoint a(t) = ∂L/∂z(t), recomputing z(t) alongside it; no access to solver internals
  (Eq. 4-5, Alg. 1, p. 2, p. 3).
- A loss at several observation times splits the backward solve into one segment per interval,
  adding each observation's gradient to the adjoint (Fig. 2, p. 2, p. 3).

### Architecture and sizes

- MNIST ODE-Net: a small residual net that downsamples twice, with its 6 residual blocks replaced
  by one ODE solve; 0.22M parameters against the ResNet's 0.60M (p. 3, Table 1).
- Continuous normalizing flow (CNF): planar dynamics with M hidden units summed, parameters and a
  gate σ_n(t) per unit depending on time (Eq. 9-10, p. 5).
- Latent ODE: an RNN (25 units) read backwards in time gives q(z_0); 4-d latent; dynamics and
  decoder each one hidden layer of 20 units (p. 6, p. 7).

### Objective

- Classification: the supervised loss on the solver output (p. 3).
- Density matching: KL(q‖p) to a known target; density estimation: maximum likelihood (p. 5, p. 6).
- Latent ODE: variational autoencoder ELBO with prior z_0 ~ N(0, 1) (p. 6, App. E, p. 19).
- Optionally an inhomogeneous Poisson-process likelihood on observation times (p. 7).

### Training and compute

- Supervised experiments: implicit Adams from LSODE/VODE via scipy, dynamics on GPU in
  TensorFlow, adjoint in autograd (p. 3).
- CNF density matching: 10,000 Adam iterations, against 500,000 RMSprop iterations for the
  discrete flow baseline (p. 5).
- Latent ODE data: 1000 2-d spirals of 100 equally spaced steps, half clockwise, with Gaussian
  noise; 30, 50 or 100 points sampled per trajectory (p. 7).
- Solver tolerances: default 1.5e-8 for sequence models; 1e-3 (classification) and 1e-5 (density
  estimation) without loss of performance (p. 8, p. 9).
- Batch sizes, epochs, wall-clock times and GPU type: - not stated.

### Design choices

- Adjoint gradients instead of backpropagating through the solver: the comparison is RK-Net,
  which backpropagates through a Runge-Kutta integrator (C2).
- Black-box adaptive solver, so tolerance trades accuracy for time (C3).
- Trace instead of log-determinant allows wide single flow layers (C6, C7).
- Time-invariant latent dynamics, so one latent state fixes the whole trajectory (motivation for A5, p. 6).

## Assumptions

- A1: The dynamics are uniformly Lipschitz in z and continuous in t, so the initial value problem
  has a unique solution; finite weights with tanh or relu satisfy this (Thm. 1, p. 4, p. 8).
- A2: Integrating backwards recovers the forward trajectory closely enough for the gradients;
  otherwise checkpoints are needed (p. 9).
- A3: The classification evidence is MNIST with one small architecture (reader's inference, p. 3).
- A4: The flow and time-series evidence uses synthetic low-dimensional data: 2-d densities and
  noisy 2-d spirals (reader's inference, p. 5, p. 7).
- A5: A series is a deterministic latent trajectory from its initial state under time-invariant
  dynamics shared by all series, with noise only in the observations (p. 6).

## Claims

- C1: The adjoint method gives gradients through any ODE solver without storing the forward
  pass's intermediate values, at memory constant in depth and cost linear in problem size
  [A1, A2] (p. 1, Sec. 2, p. 2).
- C2: On MNIST the ODE-Net reaches 0.42% test error with 0.22M parameters, against 0.41% with
  0.60M for the ResNet, 0.47% with 0.22M for RK-Net and 1.60% with 0.24M for a 1-layer MLP (from
  LeCun et al.) [A1, A2, A3] (Table 1, p. 3).
- C3: In a trained ODE-Net the solver tolerance controls the numerical error, and forward time is
  proportional to the number of function evaluations, so accuracy can be lowered at test time
  [A1, A3] (Fig. 3a, Fig. 3b, p. 3, p. 4).
- C4: The backward pass needs somewhat fewer function evaluations than the forward one, a median
  ratio of about 0.8 for tolerances 1e-5 to 1e-1, which the authors say suggests the adjoint
  method can be, in this setting, slightly more computationally efficient than backpropagating
  through the integrator [A1, A2, A3]
  (Fig. 3c, footnote 1, p. 4).
- C5: The number of function evaluations per forward pass rises over training, which the authors
  take to be adaptation to the model's growing complexity [A3] (Fig. 3d, p. 4).
- C6: For dz/dt = f(z(t), t), the log density changes at rate −tr(df/dz), so no determinant is
  needed and f need not be bijective [A1] (Thm. 1, Eq. 8, p. 4, p. 5).
- C7: Because the trace is linear, a flow of M summed hidden units costs O(M) rather than the
  O(M³) of a wide discrete flow layer [A1] (Eq. 10, p. 5).
- C8: On density matching, a planar CNF with M units generally reaches lower loss than a planar
  discrete flow with K = M layers, despite 10,000 against 500,000 iterations (different
  optimisers) [A4] (Fig. 4, p. 5).
- C9: With maximum likelihood (64 units against 64 one-unit layers), the CNF's transformation is
  smooth and the discrete flow has difficulty fitting the two-moons data; the continuous flow
  trains this way without partitioning or ordering the data dimensions [A4]
  (Abstract, Fig. 5, p. 1, p. 6).
- C10: Predictive RMSE with 30 / 50 / 100 observed points out of 100 is 0.1642 / 0.1502 / 0.1346
  for the latent ODE against 0.3937 / 0.3202 / 0.1813 for an RNN [A4, A5] (Table 2, p. 7, p. 8).
- C11: The latent ODE's trajectories separate the two spiral directions, and decoding changes
  smoothly from clockwise to counter-clockwise as the initial latent state varies [A4, A5]
  (Fig. 8c, Fig. 9, p. 8).
- C12: Batching by concatenating states into one ODE could in principle need up to K times more
  evaluations for a batch of K, but in practice the count did not rise substantially [A1]
  (Sec. 6, p. 8).

## Implementation notes

- A latent ODE training step: run the RNN, sample z_0, solve for all times, maximise the ELBO
  (source: App. E, p. 19).
- Gradients with respect to the start and end times come from the extended algorithm
  (source: App. C, Alg. 2, p. 17).
- The authors' PyTorch solvers are at github.com/rtqichen/torchdiffeq, not checked by the reader
  (source: p. 3).
- The RNN of Table 2 is presumably the plain 25-unit one; the text also describes a variant fed
  the time gap and doesn't say which the table reports (source: assumption).

## Limitations / open questions

- The authors list: awkward minibatching, the Lipschitz requirement for uniqueness, choosing
  solver tolerances for both passes, and extra error when the backward reconstruction diverges
  (Sec. 6, p. 8, p. 9).
- The solver used here is an implicit method that makes direct backpropagation difficult, while
  RK-Net backpropagates through Runge-Kutta, so Table 1 compares solvers as well as gradient
  methods (reader's observation, p. 3).
- Table 1 has one number per model with no seeds or spread (reader's observation).
- Open question: how this behaves with controls or discontinuities (events, collisions); the
  paper's dynamics have no inputs and are Lipschitz.

## Related

- related [[lusch2018universal]]: also continuous-time dynamics learned in a latent space; there
  the latent flow is constrained to be linear, here it is any network integrated numerically.
- related [[dehghani2019universal]]: another network whose amount of computation adapts to each
  input, through a learned halting rule instead of solver error control.
- related [[bai2019equilibrium]]: the other implicit-layer route to constant memory in depth,
  solving for a fixed point instead of integrating an ODE, with a similar tolerance trade-off.
- related [[gu2022efficiently]]: also a continuous-time formulation of a sequence model, with
  linear state dynamics discretised at a chosen step size instead of solved adaptively.
- related (our setting): untested, ours: no direct use seen. The adjoint method's constant
  memory could matter on small GPUs, but an input-dependent evaluation count gives uneven cost
  per frame, and our games tick at a fixed rate, so irregular-time modelling isn't needed.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

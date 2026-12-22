---
id: kirchmeyer2022context
title: Generalizing to New Physical Systems via Context-Informed Dynamics Model
authors: [Matthieu Kirchmeyer, Yuan Yin, Jérémie Donà, Nicolas Baskiotis, Alain Rakotomamonjy, Patrick Gallinari]
year: 2022
venue: ICML 2022
url: https://arxiv.org/abs/2202.01889
arxiv: 2202.01889
doi:
pdf_sha256: 079cfdc06c5cc98a33750b9ac1024801978216b5bf7e1e5ea913ddb7d3ecfc74
tags: [dynamics-model, adaptation, context-vector, hypernetwork, meta-learning, physics]
area: cross-domain-transfer
area2: world-models
status: read
read: 2026-12-21
---

# Generalizing to New Physical Systems via Context-Informed Dynamics Model

## TL;DR

CoDA learns shared dynamics weights plus a linear map from a tiny per-system vector to weight
changes; a new system fits only the vector, from one trajectory. It beats meta-learning baselines on
four ODE and PDE families; no baseline learns the new system alone.

## Problem

Models trained by plain risk minimisation fail on systems with the same equations but other
parameters, and gradient-based meta-learning overfits with little adaptation data (p. 1, p. 2).

## Method

### Setup

- Environments share one parametrised ODE or PDE and differ in coefficients; training uses several,
  adaptation gets N trajectories of a new one and forecasts 32 others from their initial conditions
  (Sec. 2.2, p. 2, Sec. 5.2, p. 6).
- Lotka-Volterra, glycolytic oscillator (9 training environments each), Gray-Scott (4), Navier-Stokes
  (5); 4 adaptation environments per system in Table 1 (App. F.1, p. 17, p. 18).

### Architecture and sizes

- Weights of environment e are shared weights plus a shared matrix W times a context vector
  (Eq. 6, p. 3). The context has as many entries as parameters that vary: 1 or 2 in every test on
  new systems; 4 only in an in-domain study (Sec. 5.2, p. 6, Sec. 5.3, p. 6, Fig. 4, p. 7).
- 4-layer MLPs of width 64 (ODEs), a 4-layer 64-channel ConvNet (Gray-Scott), a Fourier neural
  operator (Navier-Stokes) (App. F.2, p. 18).

### Objective

- Squared error of integrated trajectories plus penalties on the context and on W, in an L2 or a
  row-sparse L1 version (Eq. 10, Eq. 11, p. 5).

### Training and compute

- Adam at 0.001 with early stopping, one Titan Xp; steps and wall-clock time are not stated
  (App. F.2, p. 18).

### Design choices

- Low-rank adaptation through a linear hypernetwork (Prop. 2, p. 4; C4).
- A locality penalty keeping changes small (C3).

## Assumptions

- A1: all environments follow one parametrised differential equation and differ only in parameter
  values or forcing (p. 2, Sec. 2.1, p. 2)
- A2: the full state is observed, without noise, from simulators (Sec. 2.2, p. 3, App. F.1, p. 17)
- A3: new environments' parameters are near the training ones (Sec. 5.5, p. 7)
- A4: several training environments are available, their number at least matching the directions of
  variation (reader's inference, App. F.1, p. 17, p. 18)
- A5: the dynamics are linear in the state inputs and in the system parameters (p. 8)
- A6: the dynamics model and the hypernetwork are linear (p. 8)
- A7: each environment's parameters are unique (p. 8)
- A8: the context has as many entries as parameters that vary (p. 8)
- A9: the system parameters of the training dynamics, spanning a basis, are known (p. 8)

## Claims

- C1: With one adaptation trajectory CoDA-L1 has the lowest test error of the compared methods on
  all four systems, for example 1.24e-5 on Lotka-Volterra against 6.26e-5 for CAVIA-Concat and
  3150e-5 for MAML, and 9.65e-4 on Navier-Stokes against 22.6e-4 for CAVIA-FiLM
  [A1, A2, A3, A4] (Table 1, p. 6)
- C2: CoDA's error on new environments is about the same as on training environments, while the
  baselines' is often much worse [A1, A2, A3, A4] (Table 1, p. 6, Sec. 5.5, p. 7)
- C3: The L2 locality penalty lowers in-domain error when all layers adapt (2.28 to 1.52 on LV,
  2.98 to 2.45 on GO); which single layer is best to adapt depends on the system
  [A1, A2] (Table 2, p. 7, Sec. 5.6, p. 7)
- C4: In-domain error is lowest when the context has as many entries as parameters that vary;
  fewer is clearly worse and more slightly worse [A1, A2] (Fig. 4, p. 7, Sec. 5.6, p. 8)
- C5: On Lotka-Volterra, error over a 51x51 grid of new parameters is very low inside the hull of
  the training ones, stays low nearby and rises beyond (into the 5% to 20% range at one corner of
  the figure) [A1, A2, A3, A4] (Fig. 3, p. 7, Sec. 5.5, p. 7)
- C6: Going from 1 to 10 adaptation trajectories leaves CoDA's error flat (1.24e-5 to 1.20e-5)
  while MAML's falls from 3150e-5 to 173e-5 [A1, A2, A3] (Table 3, p. 8)
- C7: With the training systems' parameters known, a linear correspondence from context vectors
  estimates new parameters with a mean absolute percentage error of 0.30% to 0.65% overall on
  three systems [A1, A2, A3, A4, A9] (Table 4, p. 8, Sec. 5.8, p. 8)
- C8: Under linear dynamics, a linear model and hypernetwork and known training parameters, new
  parameters are identified exactly (given unique parameters and a context of matching size)
  [A1, A5, A6, A7, A8, A9] (Prop. 3, p. 8, p. 9)

## Implementation notes

- Context starts at zero; exponential scheduled sampling stabilises training
  (source: Alg. 1, p. 6, Sec. 4, p. 5)
- Code: github.com/yuan-yin/CoDA, not read here (source: Sec. 4, p. 5)

## Limitations / open questions

- No compared method trains on the new environment alone or fine-tunes all weights of a pretrained
  single model with enough data, so the gain over learning from scratch is not measured (reader's
  observation, Sec. 5.4, p. 6).
- Exact identification is proved only for linear cases; the nonlinear result is local (Prop. 4, p. 9).
- Every environment has the same equations; nothing tests a new term or interaction (reader's
  observation, App. F.1, p. 17).

## Related

- related [[killian2017hidden]]: a per-task latent code for dynamics, there also updating the shared
  weights.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

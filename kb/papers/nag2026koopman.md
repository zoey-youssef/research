---
id: nag2026koopman
title: "MoK: A Mixture of Koopman Operators for Learning Visuomotor Policies"
authors: [Sujosh Nag, Kaito Namatame, Riad Ahmed, Moniruzzaman Akash, Meisam Khorshidi, Momotaz Begum]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.00968
arxiv: 2612.00968
doi:
pdf_sha256: 0c7743ba8c8b3b74051f369765dfc57b5d1426a5aaf7d28b5d7608ddc18b0b89
tags: [koopman, imitation-learning, switched-linear-dynamics, open-loop, robotics]
area: world-models
area2:
status: read
read: 2026-12-17
---

# MoK: A Mixture of Koopman Operators for Learning Visuomotor Policies

## TL;DR

An imitation policy that observes once and then rolls a learned latent forward, composing at each
step a gated mixture of five contracting Koopman operators. On seven simulated tasks it averages
85.5% success against 79.9% for Diffusion Policy (run closed loop), and leads on long robot tasks.

## Problem

Koopman policies fit one linear operator for a whole task, which fits poorly when a long skill
switches regimes; unconstrained operators can stretch errors, and raw state copied into the latent
drifts over an open-loop rollout (Sec. I, p. 1, p. 2).

## Method

### Setup

- Robots: simulated Adroit and LIBERO, and a Franka FR3 arm with an Inspire hand (p. 5).
- Demonstrations are (point cloud, robot state, action) per step; the action is the joint
  setpoint (Sec. II-A, p. 2, p. 3).
- At deployment the policy gets one observation at the start and produces every later action
  open loop (Sec. II-A, p. 3).

### Architecture and sizes

- PointNet-style encoder (per-point MLP, then mean), 75.6K parameters (p. 3, Table II, p. 6).
- Lift MLP g maps (visual feature, robot state, previous action) to a wider latent z (Eq. 1, p. 3).
- A bank of J+1 = 5 operators; K_j = P_j·D_j·P_jᵀ plus a translation, D_j rotating d_z/2 planes
  and shrinking by r_j in (0, 1), P_j the exponential of a skew matrix; K_0 only shrinks
  (Eq. 3-5, p. 3, p. 4).
- A gate MLP on z gives sparsemax weights; each operator is applied by that fraction, in order
  (Eq. 6-7, p. 4).
- Decoder with spectrally normalised heads for visual feature, robot state and action (p. 4).
- Latent and feature widths, layer sizes: - not stated.

### Objective

- L = L_pred + λ_lat·L_lat + λ_geo·L_geo + λ_sep·L_sep (Eq. 13, p. 5).
- L_pred: decoded error over an H-step rollout per block; L_lat: relative error to the
  stop-gradient lift of the later observation; L_geo: hinge keeping each feature channel's spread
  above s*; L_sep: squared cosine between operator generators (Eq. 9-12, p. 4, p. 5).
- The λ values, temperature τ and s*: - not stated.

### Training and compute

- 50 demonstrations per simulated task (Adroit ones from a DAPG RL agent), 25 teleoperated per
  real task (p. 5).
- H is one third of the longest demonstration of the task, starting at any demonstration frame
  (p. 5).
- Three training seeds; the best checkpoint of each run, then three evaluation seeds of 100
  episodes; 20 rollouts per real task (p. 5).
- Optimiser, learning rate, batch, steps, hardware and training time: - not stated.

### Design choices

- A gated bank instead of one operator (C4).
- Contraction fixed by construction instead of clipping a fitted spectrum (C1, C7).
- State-free lift, no raw state or action in the latent (C5).
- Point cloud instead of an RGB frame (C6).

## Assumptions

- A1: A manipulation skill is piecewise linear in a learned latent: a few linear operators cover
  its regimes (Sec. II-D, p. 2, p. 3).
- A2: Imitation from demonstrations of one task, with one bank trained per task (p. 3, p. 5).
- A3: The scene evolves predictably from the first observation: no occlusion, slipped grasp or
  displaced object that the policy would have to see (Sec. IV, p. 8).
- A4: Continuous joint-setpoint actions with a low-level controller tracking them (p. 3).
- A5: Depth-camera point clouds of the workspace and the robot's joint state are available
  (p. 2, p. 5).
- A6: The comparisons are across control modes: MoK and the Koopman baselines run open loop from
  one initial observation, Diffusion Policy and DP3 closed loop per their published protocols
  (p. 5).

## Claims

- C1: The linear part of every composed operator has spectral norm equal to the product of
  r_j^w_j, at most max r_j < 1, for any gate weights; this does not bound the deployed nonlinear
  map, the translation or the latent's size [] (Prop. 1, p. 4, Sec. IV, p. 7, p. 8).
- C2: Over seven simulated tasks MoK averages 85.5% success, against 79.9 (Diffusion Policy),
  53.0 (DP3), 51.6 (K-UBM), 40.1 (KOROL) and 24.6 (KODex); per task it leads or ties on door,
  hammer and all four LIBERO tasks, and KOROL beats it on relocate (81.7 vs 78.3)
  [A2, A3, A4, A5, A6] (Table I, p. 6).
- C3: On the four LIBERO tasks (164 to 517 steps) MoK scores 100.0 / 74.3 / 68.0 / 78.0, where
  KOROL scores 0 on all four and K-UBM falls from 97.7 on the shortest to 0 on the two longest;
  on the short Adroit tasks one operator can suffice [A2, A3, A4, A5, A6] (Table I, p. 6).
- C4: Replacing only the bank by one identity-initialised operator on book caddy drops success
  from 74.3 to 51.1; J = 1 to 6 give 60.8 / 69.2 / 71.7 / 74.3 / 73.1 / 73.7
  [A1, A2, A3, A4, A5] (Fig. 5, p. 6, p. 7).
- C5: On mug microwave, with a single operator, a learned-lift-only latent scores 25.3 ± 5.8 and
  one that also carries raw state and action 7.7 ± 2.3 (the full bank scores 68.0 ± 6.6)
  [A2, A3, A4, A5] (Table III, p. 6, p. 7).
- C6: On book caddy at J = 4, an RGB frame through an 11.2M-parameter ResNet-18 scores
  41.3 ± 4.2 against 74.3 ± 4.1 for the 75.6K-parameter point-cloud encoder [A2, A3, A4, A5]
  (Table II, p. 6).
- C7: The other Koopman policies' operators have mean spectral radius above one (1.014, 1.050,
  1.011 for KODex, KOROL, K-UBM) against 0.9983 for MoK, with compounded factors of 8.1,
  2.0e4, 89 and 0.65 [A2] (Table IV, p. 7).
- C8: On four real tasks (374 to 630 steps), success for KOROL / K-UBM / DP / DP3 / MoK is
  0/40/60/95/90 (cereal pouring), 0/45/50/55/65 (pipe inserting), 0/15/0/25/70 (cup stacking,
  full task) and 0/0/0/5/70 (kitchen preparation, full task), 20 rollouts each; KODex is left
  out because it needs online object state [A2, A3, A4, A5, A6] (Fig. 7, p. 5, p. 7).
- C9: Inference per step is 0.97 ms for MoK against 11.77 (Diffusion Policy), 27.91 (DP3),
  0.091 (K-UBM) and 0.048 (KOROL); arm RMS jerk is 4.39 against 7.57, 9.69, 4.02 and 102.04
  [A2, A4, A6] (Fig. 4, p. 6, p. 7).
- C10: The trained gate shifts with the task's regimes without phase labels: from the first to
  the last third of an episode the weight on the shrink-only operator falls by more than half and
  more operators become active [A1, A2] (Fig. 8, p. 7).

## Implementation notes

- A fractional operator is exp(a·X_j) of a (d_z+1)-square generator holding log r_j·I + Ω_j and
  a translation; r_j comes from a sigmoid (source: Eq. 4-5, p. 3, p. 4).
- The point cloud is voxel-downsampled to a fixed number of points, not given (source: p. 3).
- How the best checkpoint is selected isn't said; presumably by simulated success
  (source: assumption).
- No code is linked (source: assumption).

## Limitations / open questions

- The authors list: the bound covers only the linear part of each composed operator, rebuilding
  it between steps doesn't model an impact within a step, and the single observation can't
  register occlusions, slips or displaced objects (Sec. IV, p. 7, p. 8).
- The abstract and conclusion credit the bound with a distinct part of the result, but no
  ablation removes it: Table IV is an audit of spectra (reader's observation, p. 7, p. 8).
- On book caddy, mug microwave and both moka, MoK's margin over the best baseline (0.3 to 3.3
  points) is within the reported standard deviations (reader's observation, Table I, p. 6).
- The abstract's "one matrix-vector product" per step describes Koopman policies in general;
  MoK composes a bank and costs about ten times K-UBM per step (reader's observation,
  Fig. 4, p. 6).
- On cereal pouring DP3 scores above MoK, 95 against 90 (Fig. 7, p. 7).
- Internal inconsistency: the text says the published operators compound by one to four orders of
  magnitude, while Table IV gives 8.1 for KODex (p. 6, Table IV, p. 7).
- Open question: would the gated bank help a world model that keeps receiving observations, as a
  game agent does?

## Related

- related [[lusch2018universal]]: learns the observables and a linear operator jointly; MoK
  switches between several operators where that paper lets one operator's eigenvalues vary.
- related [[gu2022efficiently]]: also a linear latent recurrence parameterised for stability;
  cited by the authors among such parameterisations.
- related (our setting): untested, ours: a gated bank of contracting linear operators might
  serve as a cheap world-model transition for long imagined rollouts. The open-loop,
  one-observation policy itself does not fit shmups.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: vengurlekar2026eikonal
title: "Eikonal Splines: Efficient Inverse Rendering of Time-Varying Refractive Media"
authors: [Omkar Vengurlekar, Hiroyuki Kubo, Suren Jayasuriya]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.09289
arxiv: 2612.09289
doi:
pdf_sha256: 5856a651654abe039f369edbfc1a6063d2fb64760cea4627ee150a7c8c7aea77
tags: [inverse-rendering, refraction, schlieren-tomography, b-spline, adjoint-method, neural-field, gpu-kernels]
area: graphics
area2:
status: read
read: 2026-12-17
---

# Eikonal Splines: Efficient Inverse Rendering of Time-Varying Refractive Media

## TL;DR

Recovers a time-varying refractive-index field by tracing curved rays through a cubic B-spline whose
coefficients a feature-plane network generates, with an adjoint gradient and fused GPU kernels. It
matches or beats grid and neural baselines on unseen views and trains faster than the neural ones.

## Problem

Inverse rendering through refractive media must trace and differentiate curved rays through the
unknown field. Neural fields regularise but are costly per ray sample; directly optimised trilinear
grids have gradients that jump between cells and overfit with few views (Sec. 1, pp. 1-2).

## Method

### Setup

- Unknown: the index η(x, t) in a volume with ambient η₀; observations are exit positions or
  directions of rays, or what they see (Eq. 1, Sec. 3.1, p. 3).
- Three uses: background-oriented schlieren (BOS) tomography of heated air and hot water, an
  object seen through moving water, and design of gradient-index (GRIN) volumes (Sec. 4, Sec. 5,
  pp. 5-8).
- Rigs: six monochrome 1280×1024 cameras (air), three of them on a water tank (hot water), three
  1600×1200 colour cameras looking down into water (Sec. 4.2, pp. 5-6).

### Architecture and sizes

- Six 2D feature planes (xy, xz, yz, xt, yt, zt) are multiplied in complementary pairs, projected
  and, with Fourier-encoded coordinates, fed to an MLP that outputs one B-spline coefficient per
  lattice node and frame (Eq. 4-5, pp. 3-4).
- Field: η₀ plus a cubic B-spline in space, linear in time (Eq. 6, p. 4). Default lattice 97³ × 8
  frames per step, first-layer width 128 (Table 1, p. 5); the kernel benchmark uses R = 64,
  F = 32 and three hidden layers of width 128 (Fig. 9, p. 16). The main text's 70 ms against
  664 ms for a generator pass uses a smaller generator (R = 40, F = 20, L_f = 3) than the
  appendix's 85 ms against 1.01 s (Sec. 3.5, p. 5, footnote 1, p. 14).
- Rays: symplectic Euler on Hamilton's equations (Eq. 3, p. 3); the backward pass retraces each
  ray, storing no states, with double-precision ray state and single-precision field (App. B,
  p. 13).

### Objective

- A per-ray loss on the exit state: Huber (δ about one pixel) on background displacement for BOS
  (App. C.1, p. 13); colour L1 + 0.1 mask BCE + 0.1 eikonal term through NeuS for shape through
  water (Eq. 18, p. 14); mean squared image error for caustics (Eq. 21, p. 14); exit-ray error for
  the lens (Eq. 23, p. 14).
- Total-variation and H¹ priors, and a prior pinning never-deflecting nodes to the ambient index;
  their weights are not stated. Hot water uses only a prior on the sign of the index change
  (Sec. 5.1, p. 6, App. E.1, p. 17).

### Training and compute

- One 24 GiB RTX 4090. Training takes minutes: 15 on the simulated flame (Table 2, p. 6), about 10
  on real heated air (Table 7, p. 18), 19 on hot water at 97³ (Table 3, p. 6).
- Optimiser settings, iteration counts (except 6,000 updates for the caustic display, Sec. 5.3,
  p. 8) and rays per step (except a 65,536-ray hot-water batch, App. D, p. 15): not stated.

### Design choices

- Generate the lattice with a network rather than optimise it directly (C3).
- Cubic rather than quadratic or trilinear interpolation, so gradient and Hessian are both
  continuous (C4).
- Curved rays rather than straight-ray integration (C5).
- Evaluate the network once per lattice node per step, reuse tables across nodes and fuse the
  kernels (C6).
- A discrete adjoint, the exact transpose of the integrator (App. B, p. 13).

## Assumptions

- A1: The medium is purely refractive: no absorption, scattering or emission (Sec. 6, p. 8).
- A2: Light crosses the volume much faster than the field changes, so each frame is static for
  its rays (Sec. 3.1, p. 3).
- A3: The field is smooth enough for a lattice of at most about 129 nodes per axis and linear
  interpolation in time (Sec. 6, p. 8).
- A4: Cameras, background pattern and volume are calibrated and deflections can be measured by
  optical flow against a known background (App. E.1, pp. 15-17).
- A5: Refraction is weak, as in the real captures (|Δη| up to about 10⁻³) (Sec. 6, p. 8).

## Claims

- C1: On a simulated flame it has the lowest error in Δη with 5, 4 and 3 of 6 cameras: relative ℓ2
  .153 / .184 / .230 against .189 / .227 / .282 for He et al. and .338 / .389 / .437 for Teh et
  al.'s grid with time [A1, A2, A3, A4] (Table 2, p. 6).
- C2: On real heated air it has the lowest residual on held-out views with 1, 2 and 3 cameras held
  out: .191 / .214 / .220 px, against .193 / .234 / .233 for Lu et al., .266 / .305 / .315 for He
  et al. and .355 / .380 / .392 for the grid [A1, A2, A3, A4, A5] (Table 7, p. 18).
- C3: Generalisation to unseen views comes mainly from the generator: a directly optimised cubic
  B-spline grid fits its training views about as well or more tightly, but the generator lowers
  held-out residual on heated air by more than 30%, and the grid's error is about twice on the
  flame and eight times on the lens [A1, A3, A4] (App. F.3, p. 17, Table 7, p. 18, Table 10,
  p. 24, Table 11, p. 25).
- C4: With the same generator, cubic B-splines give the lowest held-out residual at every camera
  count (1 held out: .191 px against .195 quadratic and .204 trilinear) and the lowest lens error
  (.019 against .022 and .032); on hot water trilinear leaves a grid pattern and quadratic faint
  streaks; Sec. 5.4 puts quadratic and trilinear at 3% and 7% more held-out residual and 18% and
  68% more lens error [A3] (Sec. 5.4, p. 8, Table 7, Fig. 11, p. 18, Table 10, p. 24).
- C5: On a simulated growing Luneburg lens (rays bent by up to 1.47 rad) curved-ray tracing gets
  relative ℓ2 .019, against .949 for the same generator with a straight-ray (quasi-linear) model,
  .103 for the grid and .223 for He et al.; the straight-ray index is too high throughout the
  lens, yet its rays still meet near the rim (focus error 4.07% of the radius, against 1.08% for
  ours, 4.35% for the grid and 13.83% for He et al.) [A1, A2, A3] (Table 5, Sec. 5.3, p. 7,
  Table 10, p. 24).
- C6: Its fused kernels run a generator forward and backward pass on a 97³ × 8 lattice 7 to 13
  times faster than checkpointed PyTorch over the lattice sizes tried (85 ms against 1.01 s for
  the default, a larger generator than the main text's 70 ms one), and its CUDA adjoint tracer is
  19 to 233 times faster over the batch sizes where checkpointed PyTorch fits in 24 GiB, with
  per-ray memory independent of the number of steps [] (App. D, pp. 14-15, Fig. 9, p. 16).
- C7: It trains faster than the neural baselines (He et al. 35 min against 15 on the flame; 39:07
  against 6:11 on the lens), except on hot water at 129³ (40 min against He et al.'s 37); Teh et
  al.'s directly optimised grid is faster still (4:22 on the lens), the cubic B-spline grid not
  (31:10 there) [] (Table 2, Table 3, Table 5, pp. 6-7, Table 10, p. 24).
- C8: On hot water, where all three views supervise, the per-frame grid fits tightest (R = .172 at
  97³); ours reaches .190 at 129³ with 9.5M parameters against 270M for the grid at that size
  [A1, A2, A3, A4] (Table 3, p. 6).
- C9: On three real objects under moving water it beats NeuS, temporal-median NeuS and NeRFrac on
  every image metric, and the two NeuS baselines on Chamfer distance and F@1 except the octopus's
  Chamfer distance (2.03 mm against NeuS's 1.88), against still-water references
  [A1, A2, A3, A4] (Table 4, p. 6).

## Implementation notes

- Outside the volume rays are straight; the forward pass counts the steps each ray takes and the
  backward pass reverses exactly that many, or spurious gradient reaches the outer coefficients
  (source: App. B, p. 13).
- Nodes beyond the lattice take the nearest edge node's value in lookup and splat alike
  (source: App. B, p. 13).
- Separable first-layer projections: cache one table per axis and add four rows per node
  (source: App. D, Eq. 24, Fig. 8, pp. 14-15).
- Code and data are promised, not released at this version (source: Sec. 1, p. 2).

## Limitations / open questions

- Strong refraction is shown only in simulation; optical flow fails when refraction blurs or folds
  the background (Sec. 6, p. 8).
- Dense lattice generation limits resolution to about 129 nodes per axis on one 4090; flames,
  smoke and turbid water are out of scope (Sec. 6, p. 8).
- On hot water at 129³ it takes 40 min, more than He et al.'s 37 (Table 3, p. 6).
- Internal inconsistency: Sec. 5.4 gives the B-spline grid's held-out residual on heated air as
  0.334 px against 0.213 for ours; Table 7 has .298-.319 against .191-.220 (Sec. 5.4, p. 8,
  Table 7, p. 18).

## Related

- related (our setting), untested: the GPU kernel techniques may carry over to other kernels
  (cached per-axis tables, a fused network over lattice tiles, a backward pass that retraces
  instead of storing states); no link to game agents or RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

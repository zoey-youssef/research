---
id: greengard1987particle
title: A Fast Algorithm for Particle Simulations
authors: [L. Greengard, V. Rokhlin]
year: 1987
venue: Journal of Computational Physics 1987 (73(2):325-348)
url: https://archive.org/details/DTIC_ADA169294
arxiv:
doi: 10.1016/0021-9991(87)90140-9
pdf_sha256: 91815870cec7d9373bc1a6178bef3eb1f018447ba47a70090c992a25b2788697
tags: [fast-multipole, n-body, hierarchical-algorithms, numerical-methods, foundational]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# A Fast Algorithm for Particle Simulations

<!-- Read: the April 1986 Yale report YALEU/DCS/RR-459 (DTIC ADA169294, a microfiche scan from
the Internet Archive), NOT the 1987 journal text, which may differ. PDF page = printed page + 4;
claims cite PDF pages. Table 1 and the figures follow the references. -->

## TL;DR

The fast multipole method: all pairwise Coulomb or gravity interactions of N particles in 2D,
to a chosen precision, in work proportional to N rather than N^2, using a tree of boxes and
series expansions for far-away groups.

## Problem

Long-range forces make every particle interact with every other, O(N^2). Mesh methods cost
O(N log N) but lose resolution on non-uniform distributions; a tree method with centre-of-mass
approximations (Appel) is less efficient when the distribution is relatively uniform and the
required precision is high (Sec. 1, pp. 5-6).

## Method

### Setup

- N point charges in the plane; the potential of a unit charge is -log|x - x0|, written as
  Re(log(z - z0)) in complex form (Sec. 2, p. 6).
- Far particles only need their field's series: outside a disc containing the charges,
  phi(z) = Q log z + sum_k a_k / z^k (multipole expansion, Thm. 2.1, p. 7). Inside a disc far
  from the charges it is a Taylor series (local expansion, Lemma 2.4, p. 9).

### Architecture and sizes

- A unit square is refined into 4^l boxes at level l, down to n about log4 N levels
  (Sec. 3, pp. 11-12).
- Two sets are well separated if each lies within radius r of a centre and the centres are more
  than 3r apart (p. 8). A box's interaction list is the children of its parent's neighbours that
  are well separated from it, at most 27 (p. 12, p. 14).
- Upward pass: expand each finest box, then shift children's expansions to the parent (Lemma 2.3).
  Downward pass: convert interaction-list multipoles to local expansions (Lemma 2.4) and shift
  them to children (Lemma 2.5); evaluate at particles; add the 9 near boxes directly
  (Sec. 3, pp. 12-14).

### Objective

- Evaluate the potential or force at all particles to precision eps relative to the total charge
  (not pointwise), with p terms, p about -log2(eps) (p. 8, p. 15).

### Training and compute

- none

### Design choices

- Expansions about hierarchical box centres, so each interaction is handled at the coarsest
  level where it is well separated (p. 13).
- Force from the analytic derivative of the expansion, no numerical differentiation (p. 14).

## Assumptions

- A1: The long-range interaction is Coulombic or gravitational, here the 2D logarithmic
  potential, so the far field is harmonic (Sec. 1, Sec. 2, pp. 5-6).
- A2: Expansions are used only between well-separated groups (the c = 2 case of the error
  bounds) (Sec. 3, p. 11).
- A3: Particles are distributed reasonably homogeneously; the direct near-field cost depends on
  the number per finest box (Sec. 3, p. 15).
- A4: The precision eps, relative to the total charge and not pointwise, is fixed, so p is a
  constant (p. 8).
- A5: For periodic boundaries the cell has no net charge (for potentials), and the two
  conditionally convergent lattice sums are fixed by physical conventions (Sec. 4, pp. 15-17).

## Claims

- C1: The potential and force fields of all N particles are evaluated, to within round-off
  (the chosen precision being relative to the total charge), with work proportional to N [A1, A3, A4] (Abstract, p. 4).
- C2: Truncating a multipole expansion after p terms for charges inside radius r, at |z| = c r,
  errs by at most (A/(c-1)) (1/c)^p, A the sum of |q_i| (a bound that scales with total charge,
  not a pointwise relative one) [A1] (Thm. 2.1, p. 7).
- C3: Shifting a truncated multipole expansion to a new centre loses no precision
  [A1] (Lemma 2.3, p. 9).
- C4: Converting a multipole expansion to a local one, sources of radius R at distance over
  (c+1)R, errs by less than A(4e(p+c)(c+1) + c^2) / (c(c-1)) times (1/c)^(p+1), for
  p >= max(2, 2c/(c-1)) [A1] (Lemma 2.4, p. 9).
- C5: For two well-separated sets of m sources and n targets, p-term expansions cost
  O(m) + O(n) instead of nm [A1, A2, A4] (Sec. 2, p. 8).
- C6: The running time is estimated as N(-2a log2 eps + 56b (log2 eps)^2 + 4.5 d k_n + e), k_n
  the particles per finest box and a-e machine constants [A1, A3, A4]
  (Sec. 3, pp. 14-15).
- C7: An adaptive version that refines only crowded regions keeps the accuracy and speed
  (stated, not described) [A1, A4] (p. 15).
- C8: Periodic boundary conditions keep the algorithm's structure and complexity
  [A1, A3, A5] (Sec. 4, pp. 15-18).
- C9: With p = 20, in single precision on a VAX-8600 with periodic boundaries and random charges,
  the largest relative errors were 0.9e-5 to 7.2e-5 for N = 100 to 12,800, comparable to direct
  summation's 1.8e-5 to 7.3e-5 [A1, A3] (Table 1, p. 21, Sec. 5, p. 18).
- C10: Time grows linearly in N, somewhat erratically: 0.6 s at N = 100, 60.9 s at 12,800
  [A1, A3] (Table 1, p. 21, p. 18).
- C11: It is about 40 times faster than direct summation at N = 1,600 (6.6 s vs 272 s) and nearly
  300 times at 12,800 (60.9 s vs an estimated 17,920 s) [A1, A3] (Table 1, p. 21, p. 18).
- C12: Extending the method to three dimensions is fairly straightforward (not shown here)
  [A1] (Sec. 6, p. 19).

## Implementation notes

- Coefficients: Q = sum q_i, a_k = -sum q_i z_i^k / k (source: Eq. 2.3, p. 7).
- The text of Sec. 3 writes p about log2(eps); with eps < 1 the sign must be minus, as Sec. 2
  and Sec. 4 write it (source: p. 8, pp. 11-12, p. 15).
- Step 5 of the algorithm says to evaluate the multipole expansion Phi at particle positions;
  from the surrounding text it must be the local expansion Psi (source: assumption).
- Step 4 cites "lemma 3" for the multipole-to-local conversion; this is Lemma 2.4
  (source: assumption).
- Lattice sums: sum over well-separated images of 1/z0 is 0 and of 1/z0^2 is pi
  (source: pp. 16-17).

## Limitations / open questions

- Only the 2D version is described (p. 19).
- The operation count assumes near-uniform particles (p. 15).
- Table 1's N = 12,800 direct time is scaled from 100 particles (p. 18).
- The 12,800-particle errors are estimated from 100 particles (p. 18).

## Related

- related (our setting, untested): no direct link to game-playing agents, PPO or memory; we also
  see no need for it in the splat graphics work, assuming each splat affects only nearby pixels.
- related (our setting, untested): the upward and downward passes over a quadtree are a
  GPU-friendly pattern if a kernel ever needs a smooth all-pairs field (e.g. in particle
  effects); the paper itself only covers 2D Coulomb and gravity.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

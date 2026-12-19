---
id: zecchina2026spin
title: From Spin Glass Theory to Optimization in High Dimensions and Modern Artificial Neural Networks
authors: [Riccardo Zecchina, Gianmarco Perrupato]
year: 2026
venue: From Quantum Fields to Spin Glasses (Cambridge University Press) 2026 book, ch. 13, pp. 273-302
url: https://arxiv.org/abs/2611.34713
arxiv: 2611.34713
doi: 10.1017/9781009709620.014
pdf_sha256: 62d1a33cd87ee88757db6cc50658a4c14eae414bc66e1a76855257ff5567e8a4
tags: [statistical-physics, replica-symmetry-breaking, loss-landscape, flat-minima, overparametrization, survey, optimization]
area: maths-foundations
area2: training-tuning
status: read
read: 2026-12-17
---

# From Spin Glass Theory to Optimization in High Dimensions and Modern Artificial Neural Networks

## TL;DR

A review chapter for Giorgio Parisi: replica and cavity methods, from spin glasses through matching,
TSP and random K-SAT to neural networks. Its thread is that rare, dense, high-local-entropy regions
of solutions, not the typical ones, are what efficient algorithms reach.

## Problem

Why different non-convex optimisation and learning problems are easy or hard, and why simple
algorithms find solutions that generalise in networks with more parameters than constraints
(Sec. 1, pp. 1–2, Sec. 4, p. 16).

## Method

### Setup

- A survey, chapter 13 of a volume edited by R. Aloisio et al., with no new experiments. It covers the Sherrington-Kirkpatrick spin glass, random
  matching and travelling salesman problems, random K-SAT, the binary perceptron, a two-layer
  random feature model and an asymmetric recurrent network (Sec. 2-4, pp. 2–23).
- A problem is read as a physical system: solutions are configurations, the cost or number of
  errors is the energy, and a Gibbs-Boltzmann weight at inverse temperature β is studied (Sec. 2,
  p. 5, Sec. 4, p. 16).

### Architecture and sizes

- Replica method: average n copies and continue to n → 0; below a temperature the replica-symmetric
  ansatz fails and Parisi's symmetry breaking is needed (Eq. 4-7, Sec. 2, pp. 3–4).
- Cavity method: the same results from self-consistent messages; on sparse random factor graphs
  the one-step RSB version gives survey propagation, and survey-inspired decimation fixes the most
  polarised variables in turn (Sec. 3.1, pp. 11–14).
- Binary perceptron f(ξ) = sign(W·ξ) with W in {±1}^N, in the storage and teacher-student
  settings (Sec. 4, p. 16).
- Random feature model: a fixed Gaussian N×D first layer with sign units and a binary second layer,
  fit to a binary teacher perceptron's labels (Eq. 38-40, Sec. 4, pp. 19–20).
- Asymmetric recurrent network s ← sign(J_D s + J s) with independent ±1/√N couplings (Eq. 41,
  Sec. 4, p. 22).

### Objective

- Minimise the energy (violated constraints or training errors); the large-deviation free energy
  reweights reference solutions by the number of other solutions at Hamming distance dN, to the
  power y (Eq. 35-36, Sec. 4, p. 17).

### Training and compute

- none

### Design choices

- Local entropy rather than the flat measure over solutions, because typical solutions are
  isolated and do not explain what algorithms find (C3).

## Assumptions

- A1: The large-size limit, with the ratio of constraints to variables held fixed (Sec. 4, p. 16).
- A2: Instances are random draws from a specified ensemble: i.i.d. couplings, clauses, inputs and
  labels (Sec. 3.1, p. 10, Sec. 4, p. 16).
- A3: Variables, or the weights being learned, are binary (Sec. 4, p. 16, p. 19).
- A4: The replica or cavity ansatz used (replica symmetric or one-step broken) is valid. The chapter
  says some results were confirmed rigorously (the replica predictions, p. 4, random link matching,
  p. 8, much of the large-K K-SAT picture, p. 15) and the rest are taken here as not proven
  (reader's inference, p. 4, p. 8, p. 15).
- A5: Inputs are unstructured Gaussians, or in the random feature model a fixed random projection
  of them, with random or teacher labels (Sec. 4, p. 16, pp. 19–20).
- A6: "Continuous models" is a closing remark that names no model or ensemble (reader's inference,
  Sec. 5, p. 23).

## Claims

- C1: Distinct aspects of replica symmetry breaking matter for distinct questions: information
  theory to the dominant states, hardness of optimisation to freezing in sub-dominant states, and
  learning to entropy maximisation and rare regions of high local entropy [A1, A2] (Sec. 1,
  pp. 1–2).
- C2: The chapter reports from refs. [82]-[86] and the large-deviation analysis that in the binary
  perceptron typical solutions are isolated and O(N) apart and local minima are exponentially many,
  trapping detailed-balance Monte Carlo, while the solutions relevant to algorithms sit in
  sub-dominant dense clusters [A1, A2, A3, A4, A5] (Sec. 4, p. 17).
- C3: It reports from refs. [88]-[91] that these entropic clusters attract a large class of local
  distributed algorithms, and states that they generalise well [A1, A2, A3, A4, A5] (Sec. 4, p. 17).
- C4: It relays from ref. [77] (Baldassi et al. 2015) the conjecture that below a density α_U (about
  0.77 for storage, 1.1 for teacher-student) the densest clusters are connected, and above it they
  fracture and learning is hard even for good algorithms although exponentially many solutions
  remain [A1, A2, A3, A4, A5] (Sec. 4, pp. 17–18, Fig. 4).
- C5: It reports from ref. [105] (Baldassi et al. 2022) that in the random feature model enough
  overparametrisation makes learning easy because a rare connected structure of high local entropy
  appears, and that between that transition and interpolation solutions exist but are isolated or
  in disconnected clusters and are conjectured hard to find [A1, A2, A3, A4, A5]
  (Sec. 4, pp. 19–20, Fig. 5).
- C6: It reports from the same work, [105], that even in the easy phase poorly generalising isolated
  solutions dominate the flat measure, and algorithms that target them need time exponential in N
  [A1, A2, A3, A4, A5] (Sec. 4, p. 20).
- C7: It reports from earlier work (refs. [67], [69], [73], [77]-[79]) that in random K-SAT, for
  large K, there is a range of clause densities where instances are typically satisfiable but the
  best known algorithms fail; success is expected to need unfrozen, possibly sub-dominant states,
  which is not sufficient [A1, A2, A3, A4] (Sec. 3.1, p. 15).
- C8: It reports from ref. [109] (Badalotti et al. 2026) that in the asymmetric recurrent network,
  stable fixed points in rare dense regions can be found by efficient algorithms for
  J_c < J_D < J_alg (about 0.1 and 0.8) although the naive dynamics is chaotic; below J_c they are
  expected to be out of reach of local algorithms [A1, A2, A3, A4] (Sec. 4, p. 23).
- C9: For continuous models the picture can be more involved, with full replica symmetry breaking
  playing a crucial role [A6] (Sec. 5, p. 23).

## Implementation notes

- Survey-inspired decimation: iterate survey propagation at large y, fix a fraction of the most
  biased variables, simplify, satisfy unit clauses, repeat (source: Sec. 3.1, p. 14).
- For algorithms this geometry inspired, the chapter cites refs. 97-99 (by their titles: robust
  ensembles, Entropy-SGD and sharpness-aware minimisation) without describing them
  (source: Sec. 4, p. 19).

## Limitations / open questions

- The results are for stylised models with random data; nothing is shown for deep networks with
  continuous weights trained by gradient descent (reader's observation, Sec. 4, Sec. 5, p. 23).
- The algorithmic thresholds tied to geometry are conjectures (Sec. 4, p. 18, p. 20).
- Relayed reference values: perceptron capacity α_c ≈ 0.833 and teacher-student threshold ≈ 1.25
  (p. 16); random 3-SAT α_d ≈ 3.921 and α_c ≈ 4.267 (p. 13).
- Open question: does anything like the local-entropy picture hold for policy networks, whose data
  distribution moves with the parameters? The chapter says nothing about reinforcement learning.

## Related

- related (our setting): none. Nothing concrete for pixel-based game agents, shmups, long-horizon
  memory, PPO, our GPU kernels or PPU and splat graphics; a flat-minima optimiser for our training
  would be a loose, untested idea.
- related [[frankle2020connectivity]]: measures connectedness between trained deep networks' solutions,
  an empirical cousin of the connected clusters of C4 and C5.
- related [[frankle2019lottery]]: another account of why overparametrised networks train.
- related [[yang2021transfer]]: a different high-dimensional limit theory of networks, by width.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

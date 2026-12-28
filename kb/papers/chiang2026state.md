---
id: chiang2026state
title: Bringing Back State to State-Space Models
authors: [Po-Han Chiang]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.41031
arxiv: 2612.41031
doi:
pdf_sha256: 6bf9898eb5354d3fccd9b2498bd8b75c810436ad6e21e685b2fd223c5e2e2132
tags: [state-space-model, state-tracking, recurrence, parallel-training, synaptic-delay, extrapolation]
area: memory
area2:
status: read
read: 2026-12-27
---

# Bringing Back State to State-Space Models

## TL;DR

Feeds a diagonal SSM layer's outputs back to its units after a delay, so iterated parallel scans
can equal serial running. One such layer tracks A5 beyond its training length in 7 of 8 blocks;
training beats serial when a few iterations suffice, not when each step needs one.

## Problem

A dense nonlinear recurrence can track the state of any finite group but is trained serially;
diagonal SSMs train in parallel but, at fixed depth, cannot track a non-solvable group such as
A5, and transformers are bound the same way; deeper models fit the training length with
shortcuts (p. 1). Other fixes replace the diagonal transition or solve implicit steps (p. 2).

## Method

### Setup

- Layer: u_t = x_t + Γ(y_{t−τ}, x_{t−τ}), h_t = A(u_t)h_{t−1} + b(u_t), y_t = F(h_t, u_t, x_t),
  with Γ a "connectome" among the units and delay τ ≥ 1 (Eq. 1, p. 3).
- Tasks: word problems of A5, A4, Z5 and A4×Z5; local A5 (A5 with reset tokens, at most 8
  elements between resets); rotation over 1 s of Blackbird quadrotor gyroscope data; BEND gene
  finding, nine classes per nucleotide (p. 5, p. 7, p. 9, p. 11).

### Architecture and sizes

- Eight blocks: LRU, S5, S6, Mamba, LinOSS-IM, D-LinOSS, LrcSSM and LrcSSM-BN (same cell,
  batch norm, one linear readout, S5 initialisation) (p. 3, p. 20).
- One layer, 128 units, state size 16 (32 for S5); Γ is a gated linear unit of 2(H² + H)
  parameters in six blocks, an MLP in the LrcSSM ones (Eq. 5, pp. 18–19). Base models stack up
  to 9 blocks; the transformer control has width 128, 4 heads, rotary embeddings (p. 19).

### Objective

- Task loss (cross-entropy, or Huber geodesic error); with K below ⌈T/τ⌉ a convergence loss on
  the last iterates, weight 800 (Eq. 4, p. 15, p. 19, p. 22).

### Training and compute

- Multi-Transmission Loop: Y^(k) = G(d + S_τ Γ(Y^(k−1))), k = 1..K, each iteration one scan
  over the whole sequence; deployment evaluates each token once (Eq. 2, p. 4, Alg. 1, p. 16).
- A5 word problems: train length 16, K = 16, test length 512, batch 512, Adam, up to 200,000
  steps (pp. 18–19). Local A5: train 1,024, test 4,096 and 65,536, K = 5 or 10 (p. 20).
  Rotation: 40,000 steps on crops of 1,000 samples, K = 8 or 16 (pp. 21–22). Genes: up to 100
  epochs, K = 16 (p. 23). One H200 GPU for timing (p. 24).

### Design choices

- A delay rather than an instantaneous loop: without one each step is an implicit equation that
  needs a solver at every token (Prop. 2, p. 5) (C1).
- Learned per-unit delays in rotation and gene tasks, straight-through over one logit per step
  (p. 15), against a fixed one-step delay (C13, C15).

## Assumptions

- A1: A diagonal or block-diagonal SSM layer with an intra-layer connectome whose every
  connection is delayed by at least one step (p. 3, p. 16).
- A2: Training runs K parallel iterations, exact only when K ≥ ⌈T/τ⌉; with smaller K it
  approximates and relies on the convergence loss (p. 15).
- A3: The state is that of a group word problem over tokens drawn uniformly and independently
  (p. 18).
- A4: The label depends on a bounded span: resets leave at most eight elements (p. 7, p. 20).
- A5: Reported word-problem results are the best seed (of three) and learning rate, chosen on
  validation sequences longer than training ones (p. 19).
- A6: Rotation and gene results are one seed per setting, except the rotation depth and
  augmentation ladders, which use three (p. 22, p. 23, p. 25).
- A7: The layer's transition is linear (diagonal, or fixed block-diagonal; not LrcSSM's
  nonlinear cell) and computed at O(log T)-bit precision (Thm. 3), or the run is finite-state
  with exact arithmetic (Thm. 4) (p. 17).

## Claims

- C1: With delay τ ≥ 1, iterate k equals the serial model on the first kτ positions, and after ⌈T/τ⌉
  iterations outputs and gradient equal the serial model's, for any weights, with no contraction
  assumption (the gradient needs G and Γ differentiable; in the LrcSSM blocks only one position per
  iteration is guaranteed, whatever the delay) [A1] (Thm. 1, p. 4, pp. 15–16, p. 18, p. 24).
- C2: A fixed number of iterations cannot solve the A5 word problem at all lengths unless
  TC0 = NC1; in finite-state runs iterate K tracks only groups of derived length at most K, and
  with real positive diagonals (S6, Mamba) only the trivial group [A1, A7] (Thm. 3, Thm. 4, p. 17).
- C3: On A5 trained at length 16, base models do not extrapolate at any depth up to nine layers
  (n90, the longest prefix with accuracy at least 0.9 everywhere, of 12–17 at nine where they
  learn), nor does a transformer of up to nine layers (at most 18) [A3, A5] (Fig. 3, pp. 5–6).
- C4: One layer with the connectome learns A5 and extrapolates in seven of eight blocks: n90 of
  512 in LRU and LinOSS-IM, 34–201 in S5, S6, Mamba, D-LinOSS and LrcSSM-BN; official LrcSSM
  stays at chance [A1, A3, A5] (Fig. 3, pp. 5–6).
- C5: It does not make every group learnable: on Z5 only LRU, S6, Mamba and LrcSSM-BN
  extrapolate (the last only to 38), on A4 LinOSS-IM reaches only 19, and on A4×Z5 only S6 and
  Mamba extrapolate (143, 95)
  [A1, A3, A5] (p. 5, p. 7).
- C6: Where every token changes the state, a one-step delay needs K = ⌈T/τ⌉ = T iterations, and
  at length 16, the only one timed, a parallel training step takes 1.5–3.9 times as long as
  serial training of the same model
  [A1, A2, A3] (p. 7).
- C7: On local A5, K = 10 lets one layer learn in seven of eight blocks (test accuracy at least
  0.999999) and keep at least 0.99999 to length 65,536, 64 times training; K = 5 does so in S6,
  Mamba and LinOSS-IM, not in LRU, S5 or D-LinOSS (0.905–0.978); the LrcSSM blocks were not
  run with K = 5 [A1, A2, A3, A4, A5] (Fig. 4, pp. 7–8).
- C8: On local A5 base models need several layers (four in LRU, S6, Mamba, D-LinOSS, eight in
  S5 and LinOSS-IM; none up to eight in LrcSSM-BN) and transformers of one to eight layers never
  reach 0.999; at four layers 0.995 to position 1,024 and 0.758 over 4,096. The base models that
  learn also keep their accuracy to 65,536, so the connectome's gain here is one layer instead of
  four or eight, with fewer parameters, not longer extrapolation [A3, A4, A5]
  (Fig. 4, pp. 7–9).
- C9: At length 1,024 a parallel step with ten iterations takes 11.8–55.0 ms, 3.5–11.6 times
  faster than serial training and 0.74–1.09 times an eight-layer base model's, though four
  layers already learn in LRU, S6, Mamba and D-LinOSS; the ranges include official LrcSSM, where
  the connectome model does not learn
  [A1, A2, A4] (Fig. 4m, pp. 7–9).
- C10: In official LrcSSM on local A5 the connectome model fails (0.432) while an eight-layer
  base model reaches 0.985 (below the 0.999 counted as learned), and with the connectome the same
  cell learns once the block is changed
  [A1, A2, A3, A4, A5] (p. 7).
- C11: In rotation tracking the connectome model beats both its base model and a
  parameter-matched wider one in all eight blocks, on seen and unseen flights, in all four
  budget-and-cap settings [A1, A2, A6] (Fig. 5b, Fig. 5c, pp. 9–10).
- C12: On unseen flights five of eight base models are worse than summing the rotations without
  order (11.2°), while every connectome model beats it, closing 39–70% of the gap to in-order
  integration (0.67°) [A1, A2, A6] (p. 9, p. 21).
- C13: In rotation tracking a learned delay beats a one-step delay in every block at both budgets
  (by 1.03–9.04 times) and beats depth in seven of eight; learned medians are 14–24 steps at K = 16
  [A1, A2, A6] (p. 10, p. 11).
- C14: In BEND gene finding the connectome with learned delays raises MCC over both base models in
  every block under either delay cap, from 0.13–0.58 (base) to 0.47–0.75, above a from-scratch
  ResNet's 0.46; AUGUSTUS, a hidden Markov model, reaches 0.80, above every connectome model, and a
  pretrained-embedding network 0.68, which only Mamba passes [A1, A2, A6] (Fig. 6b, p. 11).
- C15: With the delay fixed at one step the connectome is below the widened base in LRU, and a
  learned delay is better in six of eight blocks, by 0.02–0.17 MCC [A1, A2, A6] (p. 11).
- C16: Parallel training of the gene model is 4.9–16.3 times faster than serial, but where the
  base step cost does not depend on the weights (six blocks) takes 3.4–9.1 times the base
  model's time; serial deployment on one CPU thread takes 1.43–1.83 times the base model's time
  per token, under either delay cap [A1, A2, A6] (Fig. 6d, Fig. 6e, p. 12).

## Implementation notes

- A LayerNorm without parameters sits on the connectome input in the six gated-unit blocks, and
  one dropout mask is shared by all iterations of a training step (source: p. 15).
- Serial state holds the delayed connectome values, max τ_i long; in the gene task 8,512–14,080
  numbers under cap 32 against 320–5,888 with a one-step delay (source: p. 25).
- Theorem 1 needs a causal layer; bidirectional gene models run each direction serially
  (source: p. 23).
- The code is said to be released; no URL is in the text read (source: p. 26).

## Limitations / open questions

- No dedicated kernel, so measured training cost is an upper bound (p. 14). Language modelling
  is not tested (p. 14).
- Nothing explains which blocks learn which group; each architecture needs its own recipe,
  including the iteration budget (p. 14).
- In gene finding the gains are in errors governed by a held state; untranslated regions
  labelled intron rise in some blocks and forbidden transitions fall in only half (p. 13).
- National Yang Ming Chiao Tung University has filed patent applications on the framework, with
  the author as inventor (p. 26).
- Open question (reader): for an agent that must remember, the results separate two cases. A state
  that depends on the whole history needs ⌈T/τ⌉ iterations, as many as steps with a one-step delay
  (C6), slower than serial training where timed; one that resets or spans a short window needs a
  fixed few (C7). Both limits: more precisely ⌈T/τ⌉ iterations for delay τ, and the slowdown was
  timed only at length 16 with τ = 1. Nothing here tests an RL agent, partial observations or noisy
  state.

## Related

- uses [[gu2024mamba]]: its Mamba block is one of the eight the connectome is added to (p. 3).
- related [[gu2022efficiently]]: the parallel-trained linear state-space layer this line of
  diagonal models continues.
- related [[hochreiter1997long]]: a dense nonlinear recurrence that can track such states but is
  trained serially (p. 1).
- related [[fan2021feedback]]: the same limit seen in transformers, a bounded number of state
  updates per layer stack, fixed by feeding state back (its C1).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

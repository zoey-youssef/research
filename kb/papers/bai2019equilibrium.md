---
id: bai2019equilibrium
title: Deep Equilibrium Models
authors: [Shaojie Bai, J. Zico Kolter, Vladlen Koltun]
year: 2019
venue: NeurIPS 2019
url: https://arxiv.org/abs/1909.01377
arxiv: 1909.01377
doi:
pdf_sha256: 731b37714d475497f02af65f85024bed2deb733b4aaecb757179909fd147916c
tags: [deep-equilibrium, implicit-layers, fixed-point, weight-tying, constant-memory, transformer, latent-reasoning]
area: memory
area2:
status: read
read: 2026-12-05
---

# Deep Equilibrium Models

## TL;DR

DEQ replaces a weight-tied sequence network by its fixed point, found with a root solver, and
backpropagates by implicit differentiation, so training memory does not grow with depth. On language
modelling it matches layer-based models with much less memory, but runs slower.

## Problem

Deep networks store every layer's activations for backpropagation, which limits depth. Weight-tied
sequence models often tend toward a fixed point, so the limit can be solved for directly (Sec. 1,
Sec. 3, pp. 1-3).

## Method

- Solve z* = f(z*; x) for the whole sequence, with the input injected at every application, from
  z = 0, using any root solver on g = f(z; x) − z (Eq. 2-6, pp. 2-4).
- Gradient: by implicit differentiation, dl/d(·) = −dl/dz* · J_g^{-1} · df/d(·), independent of the
  solver path (Thm. 1, Eq. 8, p. 4; App. A, p. 13).
- Both passes use Broyden's method; the backward one solves a linear system using vector-Jacobian
  products (Eq. 10-11, pp. 4-5).
- Two cells: a gated TrellisNet convolution and a weight-tied (Universal-Transformer-style)
  self-attention block with layer norm, relative positions and history padding from the previous
  segment's equilibrium (Sec. 4, p. 6).
- Nothing is sampled between solver steps: the iterate is a continuous hidden sequence.

## Assumptions

- A1: The cell is stable and constrained, so an equilibrium exists and can be found reliably
  (Sec. 3.2, p. 5).
- A2: The cell is weight-tied with the input injected at each application (Sec. 3, Eq. 3, p. 3).
- A3: The solver reaches the equilibrium closely enough for the implicit gradient to be accurate
  (Sec. 5, p. 9).
- A4: The model is causal sequence prediction on the tasks tested: copy memory, Penn Treebank,
  WikiText-103 (Sec. 2, Sec. 5, p. 2, pp. 6-7).
- A5: The cell's weights start with a small operator norm (Sec. 5, p. 8).
- A6: The equilibrium is unique and I − ∂f/∂z* is invertible there, since the gradient uses the
  inverse Jacobian (reader's inference, Thm. 1, App. A, p. 4, p. 13).

## Claims

- C1: Training needs constant memory in effective depth: only z*, the input and f are stored
  [A1, A3] (Sec. 3.2, p. 5).
- C2: The equilibrium and its gradient do not depend on which root solver is used or its path
  [A1, A3, A6] (Thm. 1, Sec. 3.1.2, Sec. 3.2, pp. 4-5).
- C3: Stacking several DEQs adds no representational power over one [A1] (Thm. 2, App. B, p. 5,
  p. 13).
- C4: Any "traditional" L-layer network z[i+1] = σ[i](W[i] z[i] + b[i]), z[0] = x, can be written
  as a weight-tied, input-injected one of the same depth whose state stacks z[1] to z[L] (width the
  sum of the layers' widths); the original output is the last block [] (Thm. 3, App. C, p. 14).
- C5: Trained weight-tied TrellisNets tend to converge with depth; weight-tied transformers tend to
  oscillate around a fixed point that Newton-type solvers find much more easily [A2] (App. D,
  Fig. 4, pp. 14-15).
- C6: Copy memory at T = 400: DEQ-Transformer loss 3.5e-6 (14K parameters), TCN 2.7e-5, LSTM 0.0501,
  GRU 0.0491 [A1, A3, A4] (Table 1, p. 7).
- C7: Penn Treebank: DEQ-TrellisNet perplexity 57.1 at 1.2GB, 60-layer TrellisNet 57.0 at 8.5GB
  (both 24M parameters) [A1, A3, A4] (Table 2, p. 7).
- C8: WikiText-103, perplexity (memory), DEQ against layer-based at matched size: TrellisNet 29.0
  (3.3GB) vs 29.2 (24.7GB; 5.2GB with checkpointing); medium Transformer 24.2 (2.7GB) vs
  Transformer-XL 24.3 (8.5GB); adaptive medium 23.2 (3.7GB) vs 23.6 (9.0GB); small 32.4 (1.1GB) vs
  34.9 weight-tied (6.8GB) and 35.8 4-layer (4.8GB) [A1, A3, A4] (Table 3, p. 8).
- C9: Against deep or weight-tied layer-based baselines, DEQ cuts model training memory (excluding
  embeddings) by 84-87% (PTB TrellisNet 86%, WT103 TrellisNet 87%, small weight-tied Transformer
  84%), and it uses less than gradient checkpointing; against the others the cut is 59-77%
  [A1, A4] (Table 2, Table 3, Sec. 5, pp. 7-8).
- C10: DEQ is slower: 2.82× training and 1.76× inference time of an 18-layer Transformer, 2.40× and
  1.64× of a 70-layer TrellisNet, on WikiText-103 [A1, A4] (Table 4, p. 9).
- C11: Broyden iterations grow gradually over training; backward needs fewer than forward [A1, A4]
  (Fig. 2, Sec. 5, pp. 8-9).
- C12: Looser tolerance or fewer iterations trade accuracy for speed: ε < 0.1 or a 30-iteration cap
  (length 75) is generally enough, and too large a tolerance makes perplexity diverge [A1, A3, A4]
  (Fig. 3, Sec. 5, p. 9).
- C13: After 12 epochs, iterating the weight-tied transformer oscillates while the quasi-Newton
  solver still converges on the DEQ [A1, A4] (Fig. 2, Sec. 5, pp. 8-9).
- C14: Dropout slows solver convergence; weight normalisation gives more stable parameters and
  slower growth of iterations [A1] (App. E, p. 15).

## Implementation notes

- Tolerance ε: √T·1e-5 forward and √T·1e-8 backward in training, √T·1e-2 at inference (source:
  Sec. 5, p. 7); Fig. 2's legend shows forward eps = 1e-6 (p. 8).
- Broyden starts from B = −I and stops on the tolerance or an iteration cap (source: Sec. 3.1.3,
  p. 5).
- Initialise f's parameters from N(0, 0.05) (source: Sec. 5, p. 8).
- Warm up by pretraining a shallow (e.g. 2-layer) weight-tied stack (source: App. E, p. 15).
- Sequences over 1000 steps may be split into subsequences in both passes (source: App. E, p. 15).
- Batched solving waits for the slowest sequence (source: App. E, p. 15).
- Code: https://github.com/locuslab/deq (source: Abstract, p. 1); not read here.
- A streaming policy could initialise the solver with the previous frame's equilibrium instead of
  zero (source: assumption).

## Limitations / open questions

- DEQs are typically slower, and runtime depends on the solver's iterations (Sec. 5, Table 4, p. 9).
- The text's "over 80% (up to 88%)" memory reduction (p. 8) holds only against deep or weight-tied
  baselines, and no row of Tables 2-3 reaches 88% (reader's arithmetic, pp. 7-8).
- No guarantee of an equilibrium for an arbitrary f; stability is needed (Sec. 3.2, p. 5).
- Auxiliary losses have no obvious equivalent without layers (App. E, p. 15).
- The abstract says computational requirements are similar to existing models, while Table 4 shows
  1.6-2.8× the time (reader's observation, p. 1, p. 9).
- Against non-weight-tied Transformer-XL the text says memory falls by over 60%; the adaptive pair
  in Table 3 is about 59% (reader's arithmetic, p. 8).
- Penn Treebank DEQ does not beat every baseline (DARTS 55.7) (Table 2, p. 7).
- Open question: the paper tests no extrapolation to harder problems by solving longer.

## Related

- uses [[vaswani2017attention]]: self-attention in the DEQ-Transformer cell.
- related [[chang2022object]]: implicit differentiation of a fixed point applied to slot attention.
- Universal Transformer (Dehghani et al. 2018), one of the two cell families, is not on main yet.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

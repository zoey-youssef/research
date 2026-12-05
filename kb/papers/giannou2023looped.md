---
id: giannou2023looped
title: Looped Transformers as Programmable Computers
authors: [Angeliki Giannou, Shashank Rajput, Jy-yong Sohn, Kangwook Lee, Jason D. Lee, Dimitris Papailiopoulos]
year: 2023
venue: ICML 2023
url: https://arxiv.org/abs/2301.13196
arxiv: 2301.13196
doi:
pdf_sha256: e3f11f6989757a0924d574a2c11d1a6afd21394111449ae27654dbd0c313b3ab
tags: [looped-transformer, recurrent-depth, expressivity, turing-completeness, in-context-learning, latent-reasoning, theory]
area: memory
area2:
status: read
read: 2026-12-05
---

# Looped Transformers as Programmable Computers

## TL;DR

Hand-sets the weights of a shallow (at most 13-layer) transformer whose output sequence is fed back
as input, so it runs a program given in that input: a one-instruction computer, a calculator, linear
algebra and SGD. Purely constructive: nothing is trained or run.

## Problem

Earlier constructions showed transformers can simulate Turing machines or particular algorithms, but
not how to run chosen higher-level programs without depth growing with the program or the number of
iterations (Sec. 1-2, pp. 2-5).

## Method

- Looped transformer: for i = 1..T, X <- TF(W; X), the whole d x n output matrix becomes the next
  input (Alg. 1, p. 6). Nothing is sampled or discretised into tokens between iterations.
- Input columns are split into scratchpad, read/write memory and instructions, with binary ±1
  positional encodings used as pointers and a program counter (Sec. 3-4.1, pp. 7-9).
- Layers are Attn(X) = X + sum V X softmax(X' K' Q X) then a ReLU feed-forward layer (Eq. 1, p. 6).
- Hand-built blocks: read/write by high-temperature softmax pointer matching, binary addition and
  branching by ReLU layers, sigmoid-sum function approximation and matrix products by the softmax
  (Sec. 4, Sec. 6, App. A, pp. 8-13, pp. 24-26, pp. 42-52).
- SUBLEQ (subtract and branch if <= 0) is generalised to FLEQ: mem[c] = f_m(mem[a], mem[b]); if
  mem[flag] <= 0 goto p, with f_m from M hardcoded blocks. One instruction per loop iteration
  (Sec. 5, Eq. 8, App. D, pp. 14-23, pp. 56-62).

## Assumptions

- A1: weights are chosen by hand to implement the construction; no learning is involved (Sec. 1, pp. 3-4)
- A2: the inputs are d-dimensional vectors in a prescribed format, not language tokens (Sec. 3, pp. 5-7)
- A3: the softmax temperature is high enough, and the linearisation constants chosen well enough, that
  read/write and matrix-product errors are small (Sec. 4.2, App. B, p. 10, pp. 52-55)
- A4: the loop runs for as many iterations as the program executes instructions (Sec. 5, p. 15,
  Thm. 2, p. 20)
- A5: width may grow with input length (logarithmically), data dimension and, for approximated
  functions, the accuracy wanted (Table 1, p. 4, Sec. 6.1, pp. 24-25)
- A6: finite integer range and memory for the emulated computer; universality needs unbounded memory
  (Sec. 5.1, Lemma 4, pp. 14-15)
- A7: matrices that are multiplied have norm at most 1, assumed by normalising all errors by the maximum
  matrix norm to the power T, so an error bound is relative to that normalisation (App. B, footnote 3, p. 54)
- A8: layers have exactly the form of Eq. 1: encoder layers with a freely set softmax temperature, no
  attention mask and no layer normalisation (the absence of mask and normalisation is the reader's
  inference from Eq. 1) (Abstract, Eq. 1, p. 1, p. 6)

## Claims

- C1: A looped transformer with 9 layers, 2 heads and width O(log n + N) runs SUBLEQ programs on N-bit
  integers, n being proportional to program plus memory length [A1, A2, A3, A4, A6, A8] (Lemma 4, p. 15)
- C2: The restricted SUBLEQ used (instructions separate from memory) is Turing complete given
  unbounded memory, by translation from Minsky machines [A6] (App. C, footnote 2, pp. 55-56, p. 14)
- C3: With M function blocks of l_i layers and h_i heads, a transformer with 9 + max l_i layers, sum of
  h_i heads and width O(Md + log n), looped T times, runs T FLEQ instructions
  [A1, A2, A3, A4, A5, A8] (Thm. 2, p. 20)
- C4: Transformer depth does not grow with program length or iteration count; the loop count, and so
  compute, does. Without the loop, depth would have to scale with the program
  [A1, A4] (Sec. 5.1, p. 15)
- C5: A 12-layer, m-head, width O(log n) transformer implements a calculator (add, subtract, multiply,
  inverse, square root, percentage), with inverse error O(1/sqrt(m)) and square-root error O(1/m) on
  stated operand ranges [A1, A2, A3, A4, A5, A8] (Thm. 4, p. 27)
- C6: For any ε > 0, 13-layer, 1-head, width O(d) transformers emulate Newton matrix inversion and,
  with T = O(log 1/ε), power iteration, to error ε [A1, A2, A3, A4, A5, A7, A8]
  (Lemma 12, Lemma 13, pp. 30-32)
- C7: 13-layer, 1-head, width O(log D + d) transformers run T iterations of SGD over D points to error
  ε, for linear models and for two-layer networks (sigmoid activation in the program)
  [A1, A2, A3, A4, A5, A7, A8] (Lemma 14, Lemma 15, pp. 33-37)
- C8: General losses or activations are approximated by sigmoid sums needing poly(TD) heads
  [A1, A3, A5, A8] (Sec. 9, pp. 33-35)
- C9: Backpropagation through a deeper emulated network needs code, and loop cycles, proportional to
  its depth [A1, A4] (Sec. 9, p. 37)
- C10: Read/write error falls below ε when λ > log(G d n^3 / ε), entries bounded by G; error after T
  operations stays below ε if each operation's error is at most ε/T [A3, A7, A8] (App. B, pp. 52-55)
- C11: A program ends in an EOF instruction that jumps to itself, so further iterations leave the final
  state unchanged [A1, A3, A8] (Sec. 5.1, p. 19)
- C12: Only scratchpad columns need global attention, so a layer's attention cost can drop from
  O(n^2 d) to O(nd) [A1, A8] (Sec. 5.2, p. 23)
- C13: Attention computes x^2 in essentially 2 layers, while a ReLU network needs depth proportional to
  log(1/ε) (cited result) [A1, A3, A8] (Sec. 6.3, p. 26)

## Implementation notes

- Positional encodings: log n dimensional ±1 binary column index, concatenated to each column (source:
  Sec. 4.1, p. 8)
- After soft reads/writes, an error-correcting ReLU layer snaps values in {-1, 0, 1} back, given error
  below 0.5 (source: Sec. 5.1, p. 19)
- Concrete temperature, large constants C and numerical precision are not given as values (source:
  App. B, pp. 52-55)
- No code is linked in the version read, arXiv v1 (source: reader's check of Sec. 1, pp. 1-4)

## Limitations / open questions

- The constructions share nothing with how language models are trained, so they are no evidence of
  what trained models do (Sec. 1, p. 4)
- Implementing the constructions and measuring their errors is left to future work (Sec. 8, p. 30);
  training smaller networks on them is an open problem (Sec. 10, p. 38)
- Informal Theorem 1 says "less than 13 layers" while Table 1 and the lemmas use 13 (Thm. 1, p. 3,
  Table 1, p. 4)
- Caveat on the transpose comparison: its 1-layer figure applies only to input already given in
  transposed form; in general it takes 4 layers, as in Lemma 6 (Lemma 6, Sec. 8, pp. 25-26, p. 30)
- Open question: nothing shows gradient descent can find such weights, including how to backpropagate
  through many loop iterations.
- Open question (game policy): the result bounds what a looped network can express per frame, not what
  it can learn; compute per answer is proportional to the instructions executed.

## Related

- related [[dehghani2019universal]]: cited earlier work using recursion; UT is trained, this is hand-built
- related [[vaswani2017attention]]: the layer form the constructions use
- Sibling batch, not on main yet: recurrent-depth latent reasoning (Geiping et al. 2025), a trained
  model with a looped block

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

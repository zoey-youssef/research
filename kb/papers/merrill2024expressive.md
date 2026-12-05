---
id: merrill2024expressive
title: "The Expressive Power of Transformers with Chain of Thought"
authors: [William Merrill, Ashish Sabharwal]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2310.07923
arxiv: 2310.07923
doi:
pdf_sha256: 4017f54b9b7357d6da491e2edd5c315b75b1d0659c4844e5c06e1ab22a2be20c
tags: [chain-of-thought, expressivity, theory, complexity, transformer, test-time-compute, recurrence]
area: memory
area2:
status: read
read: 2026-12-05
---

# The Expressive Power of Transformers with Chain of Thought

## TL;DR

Theory: a decoder transformer's power grows with its number of intermediate tokens t(n): O(log n)
stays within log-space, Θ(n) gains all regular languages, polynomial gives exactly P. Lower bounds are
constructions with idealised attention and a generalised pre-norm; nothing is shown about learning.

## Problem

Transformers that answer right after reading the input provably cannot solve some sequential problems
(automata simulation, graph connectivity); whether, and with how many steps, chain of thought or a
scratchpad removes these limits was not characterised (Sec. 1, p. 1).

## Method

- Model: a decoder reads n tokens, then takes t(n) intermediate steps, each consuming the token it
  generated at the previous step and attending to all earlier hidden states. CoT(t(n)) is the class of
  languages some such transformer recognises (Sec. 2, p. 4).
- Precision is logarithmic: at most c·log(n + t(n)) bits (Sec. 2.1, p. 5).
- Constructions use saturated ("averaging hard") attention, strict causal masking (position i does not
  see itself) and projected pre-norm, a linear projection before each layer norm
  (Sec. 2.1, p. 5, App. A.1).
- Layer-norm hash: φ(x, y) = layer_norm(x, y, −x, −y) is scale invariant, so counts with different
  denominators can be compared for equality by attention (Sec. 3.1, p. 6, App. C).
- Automaton simulation emits one state token per step; Turing-machine simulation emits one "diff"
  token (state, writes, head moves) per step and reconstructs tape contents by attending to the most
  recent write (Thm. 1, Thm. 2, pp. 6-8).
- Upper bounds: simulate the forward passes on a multitape Turing machine (time), or store the
  generated tokens and rerun a log-space transformer (space) (Sec. 4, pp. 8-9).

## Assumptions

- A1: Intermediate steps feed back one token from a finite alphabet (discrete CoT), not a continuous
  vector (Sec. 2, p. 4).
- A2: Log precision: O(log(n + t(n))) bits per number (Sec. 2.1, p. 5).
- A3: Saturated attention, strict causal masking and projected pre-norm (Sec. 2.1, p. 5).
- A4: Standard complexity conjectures (TC0 ≠ NC1, and NL and P not collapsing to L) (p. 2).
- A5: Expressivity over arbitrary input lengths with ideal, hand-built parameters; learnability is not
  considered (Sec. 5, p. 9).

## Claims

- C1: TIME(t(n)) ⊆ CoT(t(n)): t(n) intermediate steps simulate t(n) steps of a multitape Turing machine,
  for at most polynomial t(n) (stated as Corollary 2.1), the input starting with a `$` (beginning-of-sequence) token
  [A1, A2, A3, A5] (Thm. 2, footnote 8, pp. 7-8).
- C2: For any regular language there is such a transformer that decides membership with |x| + 1 decoding
  steps; strict causal masking is not needed for this one [A1, A2, A3, A5] (Thm. 1, footnote 7, p. 6).
- C3: Assuming TC0 ≠ NC1, linear intermediate steps are strictly more powerful than none, since without
  them log-precision transformers cannot recognise all regular languages [A1, A2, A3, A4, A5]
  (Sec. 3.2, p. 7).
- C4: CoT(t(n)) ⊆ Õ-TIME(n² + t(n)²), the time bound holding up to log factors
  [A1, A2, A5] (Thm. 3, pp. 8-9).
- C5: CoT(t(n)) ⊆ SPACE(t(n) + log n) [A1, A2, A5] (Thm. 4, p. 9).
- C6: With O(log n) steps, transformers recognise only languages in L, so (under standard conjectures)
  they cannot solve NL- or P-complete problems such as directed graph connectivity; they might solve
  L-complete problems [A1, A2, A4, A5] (Sec. 4, p. 9).
- C7: With Θ(n) steps they recognise all regular languages and at most context-sensitive ones
  [A1, A2, A3, A5] (Sec. 1.1, p. 3).
- C8: With polynomially many steps they recognise exactly P [A1, A2, A3, A5] (Sec. 1.1, p. 3).
- C9: O(n²) steps suffice for directed graph connectivity by simulating depth-first search; whether
  fewer suffice is open [A1, A2, A3, A5] (Sec. 3.3, p. 8).
- C10: The upper bounds hold with or without the lower bounds' architectural assumptions
  [A1, A2, A5] (Sec. 1.1, p. 3).
- C11: The authors found no concrete reasoning problem where a logarithmic number of steps helps
  [A1, A2, A5] (p. 4).
- C12: The time lower bound and space upper bound are nearly tight: improving either by more than a
  log t(n) factor would be a fundamental complexity-theory advance
  [A1, A2, A3, A5] (Sec. 1.1, p. 3, Sec. 4, p. 9).
- C13: With O(n) steps, transformers cannot recognise all context-free languages unless those can be
  parsed in soft quadratic time [A1, A2, A5] (Sec. 1.1, p. 3).

## Implementation notes

- Multi-pre-norm with k norms, used in the proofs, is simulated by k + 1 projected pre-norm layers
  (source: Prop. 1, p. 5, App. A.1).
- The constructions work with or without positional encodings (source: Thm. 1, Thm. 2, pp. 6-7).
- The layer-norm hash has zero mean, so RMS norm suffices for it (source: App. C, p. 14).

## Limitations / open questions

- Lower bounds do not imply a transformer can learn to use intermediate steps (Sec. 5, p. 9).
- A polynomial number of forward passes through a large model is likely intractable in practice (p. 3).
- Standard pre-norm is not covered by the constructions; whether projected pre-norm is needed is not
  settled (reader's observation from Sec. 2.1, p. 5).
- The logarithmic and linear regimes are not strictly separated (Sec. 5, p. 9).
- Open question (reader's): none of the results covers feeding back a hidden vector. The space upper
  bound's proof stores finite tokens (p. 9), so it does not transfer to continuous thought as written.
  Looping layers on fixed positions is a different resource again.

## Related

- uses [[vaswani2017attention]]: the decoder architecture formalised.
- related: Giannou et al. 2023, looped transformers (giannou2023looped, not on main yet): computation
  by iterating layers instead of emitting tokens.
- related [[zhu2026superposition]]: continuous rather than sampled thought,
  analysed through training dynamics.
- related: Pfau et al. 2024 (pfau2024dot, not on main yet): computation carried by filler tokens.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

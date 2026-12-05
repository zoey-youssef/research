---
id: pfau2024dot
title: "Let's Think Dot by Dot: Hidden Computation in Transformer Language Models"
authors: [Jacob Pfau, William Merrill, Samuel R. Bowman]
year: 2024
venue: COLM 2024
url: https://arxiv.org/abs/2404.15758
arxiv: 2404.15758
doi:
pdf_sha256: c9519c14f56b4901980b1f043e3c8961af733c9725ca21c4f1f6bfd9af5534b6
tags: [filler-tokens, latent-reasoning, chain-of-thought, expressivity, transformer, thinking-tokens]
area: memory
area2:
status: read
read: 2026-12-05
---

# Let's Think Dot by Dot: Hidden Computation in Transformer Language Models

## TL;DR

Small transformers can use filler tokens in place of chain of thought (meaningless "...." for 3SUM;
for 2SUM-Transform the permuted inputs repeated with dots) to solve synthetic tasks they fail to
answer immediately, but only if training includes parallelizable chain-of-thought supervision.

## Problem

Is the benefit of chain of thought (CoT) due to human-like task decomposition, or just to the extra
computation the tokens allow? Commercial LLMs had shown no gain from filler tokens (Sec. 1, p. 1,
p. 2).

## Method

- 3SUM: given n tuples in Z_10^d, say whether three distinct ones sum to zero mod 10 (Eq. 1, p. 5).
- 2SUM-Transform: count pairs summing to zero, with every digit shifted by one of 10 random
  transforms that is named only after the inputs (Sec. 3.2, Eq. 2, p. 7).
- Intermediate tokens for 3SUM: filler dots matching one-to-one the tokens of a parallelizable CoT
  that lists all pairwise sums; or an "instance-adaptive" serial CoT whose later steps depend on
  earlier results (Sec. 3.1, p. 6, App. A, p. 14).
- 2SUM filler repeats the permuted inputs interleaved with dots, not dots alone (Sec. 3.2, p. 7).
- Model: randomly initialised 34M-parameter Llama, 4 layers, width 384, 6 heads; 10M training and
  2000 test samples; the per-run maximum validation accuracy is reported (Sec. 4.1, p. 7, p. 8).
- The filler condition trains on a 50/50 mix of CoT and filler sequences and tests on filler only
  (Sec. 4.2, p. 8, p. 9).

## Assumptions

- A1: The task's solution decomposes into subproblems that are independent across tokens (parallelizable), with no step depending on an earlier token's result (Sec. 4.3, p. 10, p. 11)
- A2: For 3SUM, training includes CoT sequences with that same parallel decomposition, aligned one-to-one with the filler positions, mixed with filler sequences (Sec. 4.2, p. 9, Sec. 4.3, p. 10)
- A3: The model is a small (34M, 4-layer) transformer trained from scratch on one synthetic task (Sec. 4.1, p. 7)
- A4: Inputs are given as multi-hot vectors with hard-coded positional values through a learned linear layer (Sec. 3.1, p. 6, Sec. 4.1, p. 7)
- A5: Positional encodings let the construction compute modular functions of positions (footnote 2, p. 4)
- A6: The number of filler tokens is polynomial in the input size (Sec. 2, p. 4)
- A7: Accuracies are the best over epochs (and, for 2SUM, over 5 seeds) (Sec. 4.1, p. 8, Table 1, p. 11)
- A8: For 2SUM-Transform, training is a uniform mix of CoT sequences (listing each permuted input and its original) and filler sequences (the permuted inputs repeated, interleaved with dots), not aligned one-to-one (Sec. 3.2, p. 7)
- A9: The expressivity bound is for log-precision transformers (Sec. 2, p. 3)

## Claims

- C1: On dimension-3 3SUM, length 6 is solved with or without filler; as length grows to 12 the immediate-answer model falls to 66% while the filler model stays at 100% (immediate-answer models trained 5× longer) [A1, A2, A3, A4, A7] (Fig. 2, p. 3, Sec. 4.2, p. 9)
- C2: At length 8, raising tuple dimension opens the same gap at 6 and 7 dimensions (no-filler about 60% and 55%, filler 100%); at 3-5 dimensions the no-filler baseline, trained on a 50/50 mix of CoT and immediate-answer data, stays at about 94-98%, while one trained on immediate answers only is lower (about 78% at dimension 4 and 67% at 5) [A1, A2, A3, A4, A7] (Fig. 5, p. 10, Sec. 4.2, p. 8, p. 9, Fig. 8, p. 15)
- C3: At length 10, against a no-filler baseline trained on a 50/50 mix of instance-adaptive CoT and immediate-answer data, the gap is large at dimensions 3 and 4 (filler 100% at dimensions 2-4), but at dimension 5 the filler model also fails (under 60%) [A1, A2, A3, A4, A7] (App. B, p. 16, Fig. 7, p. 15)
- C4: On the length-14, dimension-3 model, with earlier layers frozen and only the final attention layer refit, 3SUM accuracy is flat from 5% to 10% of the filler tokens kept (about 72%), then rises with the fraction, to about 99% at 60%, so filler representations hold task-relevant computation [A1, A2, A3] (Fig. 4, p. 8, Sec. 4.2, p. 9)
- C5: In the control (length 10, dimension 1, solvable without filler), the same probe reaches 100% with 2% of the filler tokens [A3] (Sec. 4.2, p. 9)
- C6: Training on filler-only sequences (length 14, dimension 3) stays at about 71% over three seeds, the immediate-answer level [A3, A4] (Sec. 4.3, p. 10)
- C7: Training on a mix of filler and serial instance-adaptive CoT sequences shows no clear transfer to filler tokens: best accuracy per seed is about 76-79% for all 4 length-12 and 3 length-14 seeds, and about 78% and over 95% for the 2 length-10 seeds; the one high seed of the 9 still got 93.0% with only 10% of the filler tokens, so barely uses them [A3, A4] (Sec. 4.3, p. 10, App. A.2, p. 15, Fig. 6, p. 14)
- C8: 2SUM-Transform best of 5 runs, with filler that repeats the permuted inputs interleaved with dots: CoT 95.1%, filler 93.6%, no intermediate tokens 78.7%, majority class 63%; filler recovers about 90% of CoT's gain. CoT and filler accuracies come from the same model on disjoint test subsets [A3, A4, A7, A8] (Table 1, Sec. 5, p. 11, Sec. 3.2, p. 7)
- C9: Transformers with polynomially many filler tokens remain in TC^0, so unlike CoT they cannot be expected to solve problems outside it, such as graph connectivity [A6, A9] (Sec. 2, p. 4, p. 2)
- C10: A problem of quantifier depth k can be expressed with n^k filler tokens by enumerating the quantified values [A5, A6, A9] (Sec. 2, p. 4)
- C11: The results suggest filler tokens extend expressive power within TC^0 (3SUM is conjectured, not proven, to be out of reach without them) [A1, A3] (p. 2, Sec. 3, p. 5)
- C12: Expected, not tested: filler-token use would emerge in LLMs if natural language contains token-parallelizable problems and gives parallelizable supervision [] (Sec. 6, p. 11)

## Implementation notes

- Adam, lr 1e-4; filler and CoT runs use weight decay 0.01 and clip norm 1; immediate-answer runs use 0.1 and 0.5 to avoid loss spikes (source: Sec. 4.1, p. 8).
- 5 epochs for filler and CoT runs, 25 for immediate-answer, 10 for instance-adaptive (source: Sec. 4.1, p. 8, App. A.2, p. 15).
- Filler count is quadratic in the sequence length, so it does not change with tuple dimension (source: Sec. 3.1, p. 6, Fig. 5, p. 10).
- To shorten CoT, one character of each pair is dropped at random (source: footnote 6, p. 6).
- Code: https://github.com/JacobPfau/fillerTokens, not inspected (source: footnote 1, p. 1).

## Limitations / open questions

- Learning, not expressivity, is the obstacle: filler computation cannot be densely supervised and
  CoT data is usually serial (Sec. 4.3, p. 10).
- The authors expect integer addition to be too poor a task to show the effect in large models
  (Sec. 4.2, p. 9), and say length-8 immediate-answer accuracy is probably underestimated
  (App. C, p. 16).
- Inconsistencies: Sec. 4.2 describes Fig. 5's no-filler baseline as trained on filler plus
  instance-adaptive CoT on p. 9, but as CoT plus immediate-answer on p. 8 (as Fig. 7 does); the
  Fig. 4 model has 184 filler tokens while Sec. 3.1 gives n² (196 at length 14).
- Inconsistency: Sec. 4.3 says instance-adaptive-trained models stay at or below the
  immediate-answer baseline on filler sequences, but Fig. 6 (p. 14) has about 76-79% at lengths 12
  and 14, above the 66% (length 12, Fig. 2) and about 71% (length 14, Sec. 4.3) given for that
  baseline.
- Open question (reader's): a game policy would need a parallel decomposition to supervise, which
  play data does not provide by itself.

## Related

- related [[goyal2024pause]]: learned pause tokens with a changed objective; this paper asks when an unmodified next-token objective learns to use filler (Sec. 2, p. 4).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

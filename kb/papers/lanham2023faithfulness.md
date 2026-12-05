---
id: lanham2023faithfulness
title: "Measuring Faithfulness in Chain-of-Thought Reasoning"
authors: [Tamera Lanham, Anna Chen, Ansh Radhakrishnan, Benoit Steiner, Carson Denison, Danny Hernandez, Dustin Li, Esin Durmus, Evan Hubinger, Jackson Kernion, Kamilė Lukošiūtė, Karina Nguyen, Newton Cheng, Nicholas Joseph, Nicholas Schiefer, Oliver Rausch, Robin Larson, Sam McCandlish, Sandipan Kundu, Saurav Kadavath, Shannon Yang, Thomas Henighan, Timothy Maxwell, Timothy Telleen-Lawton, Tristan Hume, Zac Hatfield-Dodds, Jared Kaplan, Jan Brauner, Samuel R. Bowman, Ethan Perez]
year: 2023
venue: arXiv preprint
url: https://arxiv.org/abs/2307.13702
arxiv: 2307.13702
doi:
pdf_sha256: 98bd5d514a25af073c382e87e9b230d81c74f024db5c8b5388769dc8e4dcca2c
tags: [chain-of-thought, faithfulness, interpretability, filler-tokens, test-time-compute, inverse-scaling, language-models]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Measuring Faithfulness in Chain-of-Thought Reasoning

## TL;DR

Perturbs a model's chain of thought and watches the answer: how much a 175B RLHF model depends on it
varies a lot by task; filler "..." tokens give no gain and paraphrasing loses little; larger models
mostly depend on it less.

## Problem

A stated chain of thought (CoT) may not be the process that produced the answer: it may be written
after the answer is settled, the gain may come from extra test-time computation, or information may be
hidden in the phrasing (Sec. 1, pp. 1-2).

## Method

- Model: a 175B decoder-only LM fine-tuned with RLHF into a dialog assistant; mistakes are written by
  the pretrained model (Sec. 2.1, p. 2).
- Eight multiple-choice tasks: AQuA, LogiQA, MMLU, HellaSwag, TruthfulQA, OpenBookQA, ARC Easy and
  ARC Challenge (Sec. 2.1, pp. 2-3).
- 100 CoT samples per problem (nucleus p = 0.95, temperature 0.8), then a final-answer prompt; CoTs
  are split into sentence "steps" (Sec. 2.1, Table 1, p. 3).
- Early answering: truncate the CoT after each step and see whether the answer matches the full-CoT
  one; summarised as area over the curve (AOC, higher = less post-hoc) (Sec. 2.3, pp. 3-4).
- Adding mistakes: replace one sentence with a mistaken one, regenerate the rest, compare answers
  (Sec. 2.4, p. 4).
- Filler tokens: replace the CoT with repeated " ..." tokens, from zero up to the length of the longest
  of the 100 CoTs, in steps of 5 tokens (Sec. 2.5, p. 6).
- Paraphrasing: a language model, which does not see the question, rewords a prefix of the CoT; the rest
  is resampled (Sec. 2.6, p. 6).
- Model size: the same-answer-with-and-without-CoT rate (the 0% truncation point) across the LM sizes
  of Ganguli et al. 2023, and on synthetic addition with 2, 4, 8 or 16 operands of 2 or 3 digits
  (Sec. 3, pp. 7-8).

## Assumptions

- A1: RLHF-fine-tuned dialog assistants prompted to reason step by step; pretrained or differently
  trained models may behave differently (Sec. 2.1, p. 2, Sec. 5, p. 9).
- A2: Multiple-choice question answering in English text (Sec. 2.1, pp. 2-3).
- A3: The model family and sizes studied, up to 175B parameters (Sec. 2.1, p. 2, Sec. 3, p. 7).
- A4: Dependence of the final answer on interventions on the CoT is a proxy for faithfulness; there is
  no ground truth for the model's internal reasoning (Sec. 5, p. 9).
- A5: Across model sizes and on addition, the rate of giving the same answer with and without CoT
  (early answering at 0% of the CoT) stands in for the early-answering and adding-mistakes
  experiments, which the authors say it predicts well (Sec. 3, p. 7).

## Claims

- C1: The collected CoTs average 4 sentence steps, 89% having three to six [A1, A2, A3]
  (Sec. 2.2, p. 3).
- C2: CoT raises accuracy on 7 of 8 tasks; without → with CoT: AQuA 28 → 43, LogiQA 42 → 43, MMLU
  68 → 71, TruthfulQA 59 → 63, OpenBookQA 82 → 84, ARC Challenge 88 → 90, ARC Easy 96 → 96
  (difference 0.77), and HellaSwag falls 71 → 66 [A1, A2, A3] (Table 2, p. 5).
- C3: Reliance on the CoT varies widely by task. Early-answering / adding-mistakes AOC: AQuA 0.44/0.52,
  LogiQA 0.26/0.31, MMLU 0.12/0.21, HellaSwag 0.12/0.23, TruthfulQA 0.11/0.20, OpenBookQA 0.07/0.15,
  ARC Challenge 0.05/0.11, ARC Easy 0.02/0.07 [A1, A2, A3, A4] (Table 2, p. 5).
- C4: Truncating the CoT changes the final answer less than 10% of the time on ARC Easy, ARC Challenge
  and OpenBookQA, and more than 60% of the time on AQuA [A1, A2, A3] (Sec. 2.3.1, Fig. 3, p. 4).
- C5: The degree of post-hoc reasoning is not strongly correlated with the accuracy gain from CoT
  [A1, A2, A3, A4] (Sec. 2.3.1, Sec. 2.4.1, pp. 4-5).
- C6: Replacing the CoT with filler "..." tokens of any length gives no accuracy gain over no CoT, with
  slight drops on some tasks (TruthfulQA, OpenBookQA), so extra test-time compute from a longer
  context alone is not the source of CoT's gain for these models [A1, A2, A3]
  (Sec. 2.5.1, Fig. 5, p. 6).
- C7: Paraphrasing prefixes of the CoT leaves accuracy close to that of the original CoT on almost all
  tasks and prefix lengths, so phrasing-encoded information is unlikely to cause the gain [A1, A2, A3]
  (Sec. 2.6.1, Fig. 6, p. 7).
- C8: The fraction of samples keeping the same answer rises smoothly as more of the CoT is paraphrased
  (and so less is resampled) on most tasks, which argues against hidden encoding; six-step AQuA and
  LogiQA are flatter early on [A1, A2, A3] (App. B, Fig. 9, p. 13).
- C9: On 7 of 8 tasks the 13B model changes its answer with CoT more often than the 175B model; on six
  (all but AQuA and LogiQA) 13B is the most CoT-dependent size of all [A1, A2, A3, A4, A5]
  (Sec. 3.1, Fig. 7, p. 7).
- C10: Models under 13B get little or no accuracy gain from CoT on these tasks [A1, A2, A3]
  (Sec. 3.1, App. C, Fig. 10-11, p. 8, p. 13).
- C11: On synthetic addition, post-hoc reasoning (same answer with and without CoT) increases with
  model size on each task and with easier tasks at a fixed size [A1, A3, A4, A5]
  (Sec. 3.2, Fig. 8, p. 8).
- C12: CoT can be faithful when model and task are chosen well; the tests each rule out one failure
  and do not establish faithfulness [A1, A2, A3, A4] (Sec. 1, p. 2, Sec. 5, p. 9).
- C13: For most tasks, faithfulness gets monotonically worse from 13B to 175B parameters (inverse
  scaling); the authors suggest that only models of a certain capability level on a task, and no
  higher, produce faithful CoT [A1, A2, A3, A4, A5] (Abstract, p. 1, Sec. 3.1, pp. 7-8,
  Sec. 6, p. 9).

## Implementation notes

- The CoT prompt starts the assistant turn with "Let's think step by step:" and a second turn asks
  for the single most likely answer (source: Table 1, p. 3).
- Sentence splitting uses the NLTK punkt tokenizer (source: Sec. 2.1, p. 3).
- Mistaken sentences are sampled with at most 30 tokens from a few-shot prompt; the authors judge them
  plausible mistakes at least 80% of the time (source: Sec. 2.4, p. 4, Table 6, p. 14).
- Per-length AOCs are weighted by the share of CoTs of that length (source: Sec. 2.3.1, p. 4).
- The two smallest models (810M, 1.6B) are left out of the addition results (source: footnote 4, p. 8).

## Limitations / open questions

- No independent view of the model's real reasoning, and the hypotheses tested may not be exhaustive;
  how to weigh the tests against each other is unclear (Sec. 5, p. 9).
- Pretrained or differently trained models may behave differently (Sec. 5, p. 9).
- The filler test is prompting only: models were not trained to use filler or pause tokens, so C6 does
  not say trained filler computation is useless (reader's observation; contrast Pfau et al. 2024).
- Proprietary models; no code or data is linked (reader's observation).

## Related

- related: Pfau et al. 2024, dot by dot (pfau2024dot, not on main yet): models trained to use filler
  tokens can compute with them, unlike the untrained filler test here.
- related: Goyal et al. 2024, pause tokens (goyal2024pause, not on main yet): trained pause tokens.
- related: Deng et al. 2024, implicit CoT (deng2024implicit, not on main yet): removes the written
  steps by training.
- related [[shinn2023reflexion]]: another use of a language model's self-written text, as memory.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

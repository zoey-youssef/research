---
id: yu2024chainofnote
title: "Chain-of-Note: Enhancing Robustness in Retrieval-Augmented Language Models"
authors: [Wenhao Yu, Hongming Zhang, Xiaoman Pan, Peixin Cao, Kaixin Ma, Jian Li, Hongwei Wang, Dong Yu]
year: 2024
venue: EMNLP 2024
url: https://arxiv.org/abs/2311.09210
arxiv: 2311.09210
doi:
pdf_sha256: 850b8a55d53101bee66cbbd67fe2bda3f2aa0ba2fcbb5007a655bea5bfee25ee
tags: [rag, reading-strategy, chain-of-note, robustness, abstention, fine-tuning, qa]
area: memory
area2: llm-agents
status: read
read: 2026-12-05
---

# Chain-of-Note: Enhancing Robustness in Retrieval-Augmented Language Models

<!-- Read: arXiv v2 (3 Oct 2024, "Accepted to EMNLP 2024"), all 14 PDF pages (pp. 9-11 are
     references). v1 was not read. Authors are as printed; arXiv's metadata lists six, without
     Peixin Cao and Jian Li. -->

## TL;DR

The reader writes a note on each retrieved document, judging relevance, before answering. With a
fine-tuned LLaMA-2 7B this gains about 2 EM points on open-domain QA and about 8 when every document
is noise, at about 20 times the decoding time; with GPT-4 it is slightly above chain-of-thought.

## Problem

Retrieved documents can be irrelevant or untrustworthy, mislead the reader and override what it
already knows, and standard readers rarely say "unknown" (Sec. 1, pp. 1–2).

## Method

- Output is one reading note per retrieved document, then a final answer (Sec. 2.3, p. 4).
- Three intended behaviours: answer from a document that answers directly; combine contextual
  documents with the model's own knowledge; if documents are irrelevant and knowledge is
  insufficient, answer "unknown" (Sec. 2.3.1, p. 4, Fig. 2, p. 3).
- Training data: GPT-4 writes notes for 10k questions sampled from the NQ training set, with
  instructions and in-context examples; humans check a small subset. LLaMA-2 7B is then fine-tuned
  on prompt (instruction, question, documents) to notes and answer (Sec. 2.3.2, p. 4).
- Hybrid training: half the training time on answer-only targets and half on notes, with different
  prompt words; inference uses the answer-only prompt (Sec. 2.3.3, p. 4).
- GPT-4 experiments are zero-shot, changing only the prompt (Sec. 3.1.2, p. 5).
- Baselines: fine-tuned QA without retrieval, SAIL, and Retrieve-Read (same training set, answer
  only) (Sec. 3.1.2, p. 5, Table 2, p. 6).
- Evaluation: DPR retrieval from Wikipedia; NQ (3,610 test), TriviaQA (7,993, Wikipedia dev) and
  WebQ (2,032), plus RealTimeQA questions after May 2023 for unknown robustness (Sec. 3.1.1,
  Table 1, p. 5, footnote 1, p. 2, App. A.4, p. 12).
- Noise ratio r: of k documents, k·r are non-golden and k·(1−r) golden, on the subset of questions
  for which DPR retrieved a relevant document (2,086 / 7,074 / 1,231) (Sec. 3.1.1, p. 5, Table 1).
- Metrics: EM and token F1; substring accuracy for GPT-4; reject rate (rejected / all questions)
  (Sec. 3.1.3, pp. 5–6, Sec. 3.4, pp. 7–8).

## Assumptions

- A1: The task is short-answer factual QA over a few retrieved Wikipedia passages (DPR)
  (Sec. 3.1.1, p. 5, App. A.4, p. 12)
- A2: A strong model (GPT-4) can write usable note-taking training data (Sec. 2.3.2, p. 4)
- A3: The fine-tuned reader is LLaMA-2 7B trained on 10k NQ questions (Sec. 2.3.2, p. 4)
- A4: The prompted reader is GPT-4-1106, zero-shot (Table 2, p. 6, Sec. 3.1.2, p. 5)
- A5: Noise conditions are built by choosing golden and non-golden documents with known labels
  (Sec. 3.1.1, p. 5)
- A6: The RealTimeQA questions date from after May 2023, so lie beyond LLaMA-2's pretraining data
  (footnote 1, p. 2, Sec. 3.4, p. 7)

## Claims

- C1: LLaMA-2 7B, full test sets, EM / F1, Retrieve-Read to Chain-of-Note: NQ 47.39 / 55.81 to
  48.92 / 57.53, TriviaQA 74.92 / 81.53 to 76.27 / 82.25, WebQ 29.58 / 43.51 to 32.33 / 46.68; the
  paper's printed average gain is +1.97 / +1.81 [A1, A2, A3] (Table 2, p. 6)
- C2: Without retrieval the fine-tuned LLaMA-2 gets EM 28.80 / 63.19 / 28.30 (NQ, TriviaQA, WebQ),
  below Retrieve-Read on all three [A1, A3] (Table 2, p. 6)
- C3: GPT-4 accuracy, no retrieval / Retrieve-Read / +CoT / +Chain-of-Note: NQ 54.0 / 61.8 / 63.6 /
  63.8; TriviaQA 74.2 / 70.6 / 71.2 / 74.6; WebQ 56.2 / 56.8 / 58.4 / 58.8; average 61.5 / 63.1 /
  64.4 / 65.7 [A1, A4] (Table 2, p. 6)
- C4: With 100% noise documents, LLaMA-2 EM goes from 34.28 / 55.30 / 29.58 to 41.83 / 64.30 /
  36.85 (NQ, TriviaQA, WebQ), average +7.94 EM and +7.63 F1
  [A1, A2, A3, A5] (Table 3, p. 7)
- C5: At 80, 60, 40, 20 and 0% noise the average EM gain is +3.18, +2.20, +2.07, +2.78, +2.72;
  per dataset the EM gain is positive in every cell, and F1 gain too except TriviaQA at 0% noise
  (-0.50)
  [A1, A2, A3, A5] (Table 3, p. 7)
- C6: On RealTimeQA, Chain-of-Note raises the reject rate from 6.1 to 13.0 with EM / F1 about
  unchanged (15.6 / 19.9 to 15.7 / 20.3) [A1, A2, A3, A6] (Table 4, p. 7)
- C7: Decoding takes 12.0192 s per example with notes against 0.6104 s for Retrieve-Read (8 A100
  GPUs) [A3] (Table 5, p. 8)
- C8: Hybrid training decodes in 0.6074 s and keeps from part to all of the gain. NQ EM,
  Retrieve-Read / full notes / hybrid, by noise ratio: 100% 34.3 / 41.8 / 36.3; 80% 54.3 / 56.6 /
  55.8; 60% 61.4 / 63.4 / 63.6; 40% 64.6 / 65.9 / 65.2; 20% 67.2 / 70.0 / 70.1; 0% 69.2 / 73.3 /
  73.1
  [A1, A2, A3, A5] (Fig. 3, p. 8, Table 5, p. 8)
- C9: On NQ the EM gain is +1.2 where DPR retrieves a relevant document and +2.3 where it does not
  [A1, A2, A3] (Sec. 3.2, p. 6)

## Implementation notes

- k is 5 passages (source: App. A.5, p. 13, the Chain-of-Note instruction)
- Instructions for the three readers (standard, CoT, notes) are printed; the note one asks to
  summarise key points, discuss relevance, answer from relevant passages, else answer directly
  without them (source: App. A.5, p. 13)
- That instruction does not mention answering "unknown", and the GPT-4 data-generation prompt and
  its in-context examples are not printed (source: App. A.5, p. 13)
- Fine-tuning: 3 epochs, batch 128, learning rate 5e-6 (picked from 1e-6 to 2e-5), DeepSpeed ZeRO,
  bfloat16, greedy decoding (source: App. A.4, pp. 12–13)
- The set used to pick the learning rate, and how "golden" and rejected answers are detected, are
  not stated (source: App. A.4, pp. 12–13)

## Limitations / open questions

- Notes add inference cost and response time, and quality depends on the notes being concise and
  relevant (Sec. 6, p. 8).
- Internal inconsistency: three Average rows of Table 2 don't match their own columns. Means of
  the three datasets (reader's computation) are, EM / F1: no retrieval 40.10 / 49.64 (printed
  35.98 / 44.27), Retrieve-Read 50.63 / 60.28 (48.49 / 56.97), Chain-of-Note 52.51 / 62.15
  (50.46 / 58.78), a gain of 1.88 / 1.87 rather than 1.97 / 1.81 (Table 2, p. 6).
- Internal inconsistency: the text claims a reject-rate gain "exceeding +10.5"; Table 4 gives
  13.0 - 6.1 = 6.9 (p. 2, Sec. 3.4, p. 7, Table 4, p. 7).
- Internal inconsistency: Sec. 3.3 says both readers fall below no retrieval on fully noisy
  documents, citing Table 2. Against Table 2's no-retrieval EM, Table 3's 100% row has
  Retrieve-Read above on NQ and WebQ and below only on TriviaQA, and Chain-of-Note above on all
  three (41.83 vs 28.80, 64.30 vs 63.19, 36.85 vs 28.30); the two tables use different question
  sets (Table 2, p. 6, Table 3, p. 7, Sec. 3.3, p. 7).
- Internal inconsistency: the Fig. 3 caption and Sec. 3.5 say hybrid training is slightly less
  robust across noise ratios, but it is above full notes at 60% (63.6 vs 63.4) and 20% (70.1 vs
  70.0) (p. 8).
- Unexplained gap: the subset sizes are below IR recall times full size (reader's computation: NQ
  about 2,665 vs 2,086, TriviaQA 7,190 vs 7,074, WebQ 1,305 vs 1,231); the recall's k is not
  stated (Table 1, p. 5).
- Reader's observation: no repeated runs or significance tests; the GPT-4 margin over CoT is 0.2 on
  NQ and 0.4 on WebQ. Reject rate is not paired with a measure of wrong rejections.

## Related

- related [[wu2025longmemeval]]: LongMemEval adopts Chain-of-Note as its reading strategy for
  long-term chat memory.
- related [[trivedi2023interleaving]]: the paper names it as the closest chain-of-X work.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

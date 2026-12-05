---
id: lewis2020bart
title: "BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension"
authors: [Mike Lewis, Yinhan Liu, Naman Goyal, Marjan Ghazvininejad, Abdelrahman Mohamed, Omer Levy, Ves Stoyanov, Luke Zettlemoyer]
year: 2020
venue: ACL 2020 (arXiv v1 read)
url: https://arxiv.org/abs/1910.13461
arxiv: 1910.13461
doi: 10.18653/v1/2020.acl-main.703
pdf_sha256: c884c393e817e408e581a3ac219263f54e086b0703e0b079e41c2f2e71f63195
tags: [bart, language-model-pretraining, seq2seq, denoising, summarization, text-generation, machine-translation]
area: memory
area2: llm-agents
status: read
read: 2026-12-05
---

# BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension

## TL;DR

BART pretrains a Transformer encoder-decoder to rebuild corrupted text (best: span infilling plus
sentence shuffling). It matches RoBERTa on most SQuAD and GLUE tasks and leads summarisation,
dialogue and long-form QA, by about 6 ROUGE points on XSum.

## Problem

Masked language model pretraining had been tuned to particular end tasks (span prediction,
generation), limiting applicability; BERT predicts masked tokens independently and cannot easily
generate, and GPT conditions only on the left (Sec. 1, p. 1, Fig. 1).

## Method

- A denoising autoencoder: bidirectional encoder over corrupted text, left-to-right decoder with
  cross-attention that outputs the original; loss is its negative log-likelihood (Sec. 2, p. 2).
- Standard seq2seq Transformer with GeLU and N(0, 0.02) initialisation; base 6+6 layers, large
  12+12; no extra feed-forward layer before word prediction as BERT has; about 10% more parameters
  than the equally sized BERT (Sec. 2.1, p. 2).
- Noising (composable): token masking; token deletion; text infilling (spans with Poisson(3)
  lengths, each replaced by one `[MASK]`, length 0 inserting a mask); sentence permutation;
  document rotation to a random start token (Sec. 2.2, pp. 2-3, Fig. 2).
- Fine-tuning: classification feeds the input to both encoder and decoder and classifies the last
  decoder state of an end token; token classification uses the top decoder states; generation is
  ordinary seq2seq (Sec. 3.1-3.3, p. 3, Fig. 3a).
- Translation: a new randomly initialised source encoder replaces BART's encoder embedding layer.
  First most of BART is frozen (only the new encoder, positional embeddings and the first encoder
  layer's self-attention input projection train), then everything for a few iterations (Sec. 3.4,
  p. 3, Fig. 3b).
- Objective comparison: re-implemented language model, permuted LM, masked LM (15%), multitask
  masked LM and masked seq2seq (a 50% span), against BART variants, on base-size models
  (Sec. 4.1, pp. 3-4).

## Assumptions

- A1: Pretraining is large-scale monolingual (English) text: books and Wikipedia for 1M steps in
  the base comparison; 160 GB of news, books, stories and web text for the large model
  (Table 1, p. 5, Sec. 5.1, pp. 5-6)
- A2: The model is fine-tuned on supervised data for each end task (Sec. 3, p. 3)
- A3: Large-model results need the RoBERTa training scale: batch 8000 for 500,000 steps (Sec. 5.1,
  p. 5)
- A4: The base comparison holds data, code base and fine-tuning fixed, with learning rate and layer
  normalisation tuned per objective; the other objectives are simplified re-implementations
  (Sec. 4.1, pp. 3-4, Table 1, p. 5)
- A5: Translation also uses back-translation data (Sec. 5.4, p. 7)

## Claims

- C1: Base models, SQuAD 1.1 F1 / MNLI accuracy: BART with text infilling 90.8 / 84.0, infilling
  plus sentence shuffling 90.8 / 83.8, token masking and token deletion 90.4 / 84.1; against masked
  LM 90.0 / 83.5, language model 76.7 / 80.1, BERT Base (published) 88.5 / 84.3 [A1, A2, A4]
  (Table 1, p. 5)
- C2: Base perplexity (ELI5 / XSum / ConvAI2 / CNN-DM), lower is better: BART text infilling
  24.26 / 6.61 / 11.05 / 5.83; infilling plus shuffling 24.17 / 6.62 / 11.12 / 5.41; language model
  21.40 / 7.00 / 11.51 / 6.56; masked seq2seq 23.40 / 6.80 / 11.43 / 6.19; masked LM
  24.77 / 7.87 / 12.59 / 7.06 [A1, A2, A4] (Table 1, p. 5)
- C3: Document rotation and sentence shuffling alone perform poorly (SQuAD 77.2 and 85.4, CNN-DM
  perplexity 10.59 and 7.89); the successful objectives use token masking, deletion or
  self-attention masks [A1, A2, A4] (Table 1, Sec. 4.3, p. 5)
- C4: Objectives without left-to-right pretraining (masked and permuted LM) are weaker on
  generation, and deletion appears to beat masking there [A1, A2, A4] (Sec. 4.3, p. 5)
- C5: A pure language model is best on ELI5, the one generation task where others beat BART, which
  suggests BART is less effective when the output is only loosely constrained by the input
  [A1, A2, A4] (Sec. 4.3, p. 5)
- C6: No objective wins everywhere; apart from ELI5, BART with text infilling is the most
  consistently strong [A1, A2, A4] (Sec. 4.3, p. 5)
- C7: Large BART against RoBERTa: SQuAD 1.1 EM/F1 88.8/94.6 vs 88.9/94.6; SQuAD 2.0 86.1/89.2 vs
  86.5/89.4; MNLI matched/mismatched 89.9/90.1 vs 90.2/90.2; the paper reads this as comparable
  [A1, A2, A3] (Table 2, Sec. 5.2, p. 6)
- C8: Large BART vs RoBERTa accuracy on SST 96.6/96.4, QQP 92.5/92.2, QNLI 94.9/94.7, STS-B
  91.2/92.4, RTE 87.0/86.6, MRPC 90.4/90.9; CoLA (Mcc) 62.8/68.0 [A1, A2, A3] (Table 2, p. 6)
- C9: CNN/DailyMail ROUGE-1 / 2 / L: BART 44.16 / 21.28 / 40.90; UniLM 43.33 / 20.21 / 40.51;
  BERTSumExtAbs 42.13 / 19.60 / 39.18; Lead-3 40.42 / 17.62 / 36.67 [A1, A2, A3]
  (Table 3, p. 6)
- C10: XSum ROUGE-1 / 2 / L: BART 45.14 / 22.27 / 37.25 against the best earlier BERTSumExtAbs
  38.81 / 16.50 / 31.27, roughly 6 points on each [A1, A2, A3] (Table 3, Sec. 5.3, p. 6)
- C11: ConvAI2 validation F1 / perplexity: BART 20.72 / 11.85; best system 19.09 / 17.51; seq2seq
  with attention 16.02 / 35.07 [A1, A2, A3] (Table 4, p. 6)
- C12: ELI5 ROUGE-1 / 2 / L: BART 30.6 / 6.2 / 24.3; best earlier (Seq2Seq Multitask)
  28.9 / 5.4 / 23.1; the task stays hard because the question only weakly specifies the answer
  [A1, A2, A3] (Table 5, Sec. 5.3, p. 7)
- C13: WMT16 Romanian-English BLEU with back-translation: Transformer-large baseline 36.80, BART
  frozen (first step) 36.29, tuned 37.96 (the paper says 1.1 points over the baseline)
  [A1, A2, A3, A5] (Table 6, Sec. 5.4, p. 7, Sec. 1, p. 2)
- C14: Preliminary: the translation scheme was less effective without back-translation data and
  prone to overfitting [A1, A2] (Sec. 5.4, p. 7)
- C15: XSum-tuned summaries of later WikiNews articles are fluent, highly abstractive and generally
  factually accurate, but can add unsupported content (a study attributed to the journal Science)
  [A1, A2, A3] (Sec. 6, p. 7, Table 7, p. 8)

## Implementation notes

- Large model: hidden 1024, GPT-2 byte-pair encoding, 30% of tokens masked per document by
  infilling and all sentences permuted; dropout off for the final 10% of training (source:
  Sec. 5.1, pp. 5-6).
- Base models: hidden 768, 6+6 layers (source: Sec. 4, p. 3).
- Generation: label smoothing 0.1 in fine-tuning; beam 5, duplicate trigrams removed, min length,
  max length and length penalty tuned on validation (source: Sec. 5.3, p. 6).
- Translation: 6-layer source encoder; beam 5, length penalty 1 (source: Sec. 5.4, p. 7).
- For the comparison models, source-as-encoder-input worked better for BART and
  source-as-decoder-prefix for the others (source: Sec. 4.1, p. 4).
- Learning rates, optimiser and fine-tuning schedules are not given (source: Sec. 4-5, pp. 3-7).

## Limitations / open questions

- Re-implemented objectives are simplified; the permuted LM is weaker than XLNet, probably for lack
  of its other architecture features (Sec. 4.3, p. 5).
- Future work: new corruption methods, perhaps tailored to end tasks (Sec. 8, p. 8).
- Reader: Table 6's gain over the baseline is 37.96 - 36.80 = 1.16, quoted as 1.1 (Table 6, p. 7).
- Reader: SQuAD and GLUE "comparable" includes a 5.2-point CoLA gap to RoBERTa (Table 2, p. 6).
- Reader: no seeds or variance are reported.

## Related

- related [[guu2020realm]]: contrasting route to knowledge: REALM adds retrieval to masked
  pretraining, while BART changes the corruption and adds a decoder
- related [[lewis2020retrieval]]: uses BART-large as its
  generator

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

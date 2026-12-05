---
id: guu2020realm
title: "REALM: Retrieval-Augmented Language Model Pre-Training"
authors: [Kelvin Guu, Kenton Lee, Zora Tung, Panupong Pasupat, Ming-Wei Chang]
year: 2020
venue: ICML 2020 (arXiv v1 read)
url: https://arxiv.org/abs/2002.08909
arxiv: 2002.08909
doi:
pdf_sha256: 0ec1a7ab3de5514c6d3baa8af0322816d4ee7cd4c14b9f2c450cbc9da9e6b363
tags: [retrieval, dense-retrieval, language-model-pretraining, question-answering, mips, latent-variable]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# REALM: Retrieval-Augmented Language Model Pre-Training

## TL;DR

REALM pretrains a dense retriever jointly with a masked language model, marginalising over retrieved
Wikipedia chunks and refreshing the index asynchronously. Fine-tuned for open-domain QA it reaches
40.4 / 40.7 / 46.8 exact match (best variant per set) on NQ-Open / WebQuestions / CuratedTrec.

## Problem

Masked language models such as BERT store world knowledge implicitly in their weights: it is hard to
inspect, and covering more facts needs a larger network. Earlier retrieval-augmented systems used
non-learned or fixed retrievers; learning retrieval end to end during pretraining means considering
millions of documents per step and backpropagating through the choice (Sec. 1, pp. 1-2).

## Method

- Retrieve-then-predict: `p(y|x) = Σ_z p(y|z,x) p(z|x)` over documents z of a knowledge corpus Z
  (Eq. 1, p. 3). Pretraining: x is a masked sentence, y the masked tokens. Fine-tuning: x is a
  question, y the answer (Sec. 3.1, p. 3).
- Retriever: `p(z|x)` is a softmax of `f(x,z) = Embed_input(x)ᵀ Embed_doc(z)`; each embedding is a
  BERT-style Transformer's `[CLS]` vector followed by a linear projection; documents are embedded
  from title and body (Sec. 3.2, p. 3).
- Knowledge-augmented encoder: a second Transformer reads x and the document body joined, giving
  cross-attention. Pretraining predicts each `[MASK]` token; QA scores answer spans s in z with an
  MLP on the start and end vectors, summed over all matching spans (Sec. 3.2, pp. 3-4).
- Training maximises `log p(y|x)`; the sum is truncated to the top-k documents by inner product,
  found with maximum inner product search (MIPS) (Sec. 3.3, p. 4).
- Asynchronous refresh: an index-builder job re-embeds and re-indexes all documents from a parameter
  snapshot while the trainer keeps training, then hands the new index back. The stale index only
  picks the top k; `p(z|x)` and its gradient are recomputed with fresh parameters (Sec. 3.3,
  pp. 4-5, Fig. 3).
- Retriever gradient: `Σ_z r(z) ∇f(x,z)`, `r(z) = [p(y|z,x)/p(y|x) - 1] p(z|x)`, so a document is
  pushed up when it predicts y better than expected (Sec. 3.3, p. 5; derivation App. A, p. 11).
- Pretraining biases (Sec. 3.4, p. 5): salient span masking (one named entity, from a CoNLL-2003
  BERT tagger, or date per sentence); an empty null document added to the top k; the document the
  sentence came from is excluded; retriever warm-started with the Inverse Cloze Task (ICT, find the
  document a sentence came from), encoder warm-started from BERT-base uncased (12 layers, 768 units).
- Retrieval utility `RU(z|x) = log p(y|z,x) - log p(y|∅,x)` measures a document's use against the
  null document (Eq. 2, App. D, p. 11).

## Assumptions

- A1: A text knowledge corpus holding the needed facts is available at pretraining, fine-tuning and
  inference (here English Wikipedia, 20 Dec 2018, in chunks of up to 288 wordpieces, just over 13
  million) (Sec. 4.3, pp. 6-7)
- A2: The probability over documents is concentrated enough that summing the top k approximates the
  full marginal (Sec. 3.3, p. 4)
- A3: In QA fine-tuning the answer appears as a contiguous token span in some retrieved document
  (Sec. 3.2, p. 4)
- A4: The task is open-domain QA with short answers scored by exact match with any reference answer
  (regular-expression answers on CuratedTrec); question writers did not already know the answer
  (Sec. 4.1, p. 6)
- A5: Retriever and encoder start from warm starts (ICT, BERT-base), avoiding a cold start in which
  the encoder learns to ignore retrievals (Sec. 3.4, p. 5)
- A6: Large-scale pretraining compute is available: 200k steps, batch 512, 64 TPUs for the trainer
  and 16 TPUs for document embedding (Sec. 4.3, p. 7)

## Claims

- C1: Test exact match (NQ-Open / WebQuestions / CuratedTrec): REALM pretrained on Wikipedia
  39.2 / 40.2 / 46.8; pretrained on CC-News (knowledge corpus still Wikipedia) 40.4 / 40.7 / 42.9;
  330M parameters [A1, A3, A4, A5, A6] (Table 1, p. 7)
- C2: Earlier systems in the same table: BERT baseline 26.5 / 17.7 / 21.3; ORQA 33.3 / 36.4 / 30.1;
  T5-11B (11,318M parameters) 34.5 / 37.4 / not run; PathRetriever 32.6 on NQ; GraphRetriever
  31.8 / 31.6 [A4] (Table 1, p. 7)
- C3: REALM beats all previous systems on the three sets; the paper gives the margin as 4-16 points
  of absolute accuracy (see Limitations) and says it beats T5-11B while being about 30 times smaller
  [A1, A3, A4, A5, A6] (Abstract, Sec. 4.4, Table 1, p. 7)
- C4: Against ORQA, whose fine-tuning setup, hyperparameters and training data are identical, the
  paper attributes the improvement purely to better pretraining [A1, A3, A4, A6] (Sec. 4.4, p. 7)
- C5: REALM gets the best overall result retrieving only 5 documents at inference, where other
  retrieval systems often read 20 to 80; fine-tuned inference fits one machine with a 12 GB GPU
  [A1, A3, A4] (Sec. 4.3, Sec. 4.4, p. 7)
- C6: Ablation on NQ dev (exact match / zero-shot retrieval recall@5, i.e. gold answer in the top 5
  before fine-tuning): full REALM 38.2 / 38.5; REALM retriever with baseline encoder 37.4 / 38.5;
  baseline retriever with REALM encoder 35.3 / 13.9; baseline (ORQA) 31.3 / 13.9. Both parts gain
  separately and the best needs both [A1, A3, A4, A5, A6] (Table 2, p. 7, Sec. 4.5, p. 8)
- C7: Masking matters: random uniform token masks give 32.3 / 24.2 and random span masks
  35.3 / 26.1, against 38.2 / 38.5 with salient span masking [A1, A3, A4, A5, A6] (Table 2, p. 7,
  Sec. 4.5, p. 8)
- C8: Index staleness hurts: with the normal refresh about every 500 training steps REALM gets
  38.2 / 38.5; a 30 times staler index gets 28.7 / 15.1, which is below the ORQA baseline's
  31.3 exact match [A1, A3, A4, A5, A6] (Table 2, p. 7, Sec. 4.5, p. 8)
- C9: Asynchronous refreshing gives stable optimisation provided refreshes are frequent enough
  [A1, A2, A5] (Sec. 3.3, p. 4)
- C10: Retrieval utility rises over pretraining and with salient span masking ends near 2, against
  about 1 for random span and about 0.6 for uniform masking (read off the plot); the paper says it
  predicts downstream Open-QA performance better than log-likelihood (no numbers) [A1, A5]
  (App. D, p. 11, Fig. 4, p. 12)
- C11: Swapping in a newer Wikipedia after pretraining can change predictions to match the new facts
  (one example), but the encoder still holds some knowledge itself, so not every prediction follows
  the corpus [A1] (App. C, p. 11, Table 4, p. 12)
- C12: Example: for a masked "Fermat", BERT gives 1.1e-14, REALM 1.0 conditioned on one retrieved
  document and 0.129 marginalised over the top 8 [A1] (Table 3, p. 8)

## Implementation notes

- Pretraining: 200k steps, batch 512, learning rate 3e-5, BERT's default optimiser; 8 candidates per
  example including the null document; one index refresh about every 500 steps (source: Sec. 4.3,
  p. 7, Sec. 4.5, p. 8).
- Fine-tuning builds the index once from the pretrained parameters and freezes `Embed_doc`, while
  `Embed_input` is still trained; top 5 candidates at inference (source: Sec. 3.3, p. 5, Sec. 4.3,
  pp. 6-7).
- Other fine-tuning hyperparameters are those of ORQA (Lee et al. 2019), not repeated here (source:
  Sec. 4.3, p. 6).
- Pretraining corpora: Wikipedia (same as the knowledge corpus) or the authors' reproduction of
  CC-News (source: Sec. 4.3, p. 7).
- The projection dimension d, the MIPS algorithm and the ICT warm-start settings are not given here
  (source: Sec. 3.2-3.4, pp. 3-5).
- NQ-Open keeps only short answers of at most five tokens and does not give the model the suggested
  Wikipedia page; splits are NQ 79k/4k, WebQuestions 3k/2k, CuratedTrec 1k/1k train/test (source:
  Sec. 4.1, p. 6, Table 1, p. 7).
- "30x stale" presumably means one refresh per about 15,000 steps (source: assumption).

## Limitations / open questions

- Reader: the stated margin of 4-16 points does not match Table 1. Against the best earlier number
  per set (34.5, 37.4, 30.1) the better REALM row leads by 5.9, 3.3 and 16.7 points (reader's
  computation). Against ORQA alone the leads are 7.1, 4.3 and 16.7, so "4-16" is probably the
  authors' basis, truncated (reader's inference) (Abstract, Table 1, p. 7).
- Reader: the text says T5 gains roughly 5 points from Base to 11B; Table 1 gives 7.5 on NQ and 8.3
  on WebQuestions (Sec. 4.4, Table 1, p. 7).
- T5 also saw SQuAD reading-comprehension data (100,000+ examples) in pretraining, which REALM did
  not use (Sec. 4.4, p. 7).
- T5 is not evaluated on CuratedTrec, whose answers are regular expressions (Sec. 4.1, p. 6).
- The document index is not refreshed in fine-tuning; the authors say refreshing might help more
  (footnote 3, p. 5).
- Future work named: structured knowledge, multilingual and multimodal retrieval (Sec. 6, p. 9).
- Open question: no seeds or variance are reported; the ablations are single runs on dev as far as
  the paper says.

## Related

- related [[karpukhin2020dense]]: DPR trains a dual encoder supervised on QA pairs instead of by
  pretraining; its note compares with REALM
- related [[lewis2020retrieval]]: uses retrieval with a
  seq2seq generator
- related [[xiong2021approximate]]: also refreshes a dense
  index asynchronously during training

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

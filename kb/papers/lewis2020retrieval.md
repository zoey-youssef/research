---
id: lewis2020retrieval
title: "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
authors: [Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, Sebastian Riedel, Douwe Kiela]
year: 2020
venue: NeurIPS 2020 (arXiv v4 read)
url: https://arxiv.org/abs/2005.11401
arxiv: 2005.11401
doi:
pdf_sha256: 23e3249e9a1e75418d82efecab0ea8c4d033b89c93742f63208d47ce01f21233
tags: [retrieval, rag, dense-retrieval, question-answering, seq2seq, bart, fact-verification, question-generation]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks

## TL;DR

RAG fine-tunes a DPR query encoder and a BART generator end to end, marginalising over the top-k
Wikipedia passages per sequence (RAG-Sequence) or per token (RAG-Token). It reaches NQ exact match
44.5 against DPR's 41.5, beats BART at generation, and its knowledge can be swapped with the index.

## Problem

Pretrained models hold knowledge only in their weights: it is hard to revise, gives no provenance
and can be hallucinated. Retrieval hybrids (REALM, ORQA) had only been used for extractive
open-domain QA (Sec. 1, pp. 1-2).

## Method

- Retriever `p(z|x) ∝ exp(d(z)ᵀ q(x))`: DPR's BERT-base document and query encoders, initialised
  from a DPR retriever trained with retrieval supervision on TriviaQA and Natural Questions; top-k
  by maximum inner product search (Sec. 2.2, p. 3).
- Generator: BART-large; the input and a retrieved passage are concatenated (Sec. 2.3, p. 3).
- RAG-Sequence: one passage conditions the whole output,
  `p(y|x) ≈ Σ_z p(z|x) Π_i p(y_i|x,z,y_<i)` over the top-k z (Sec. 2.1, p. 3).
- RAG-Token: marginalise at each token, `p(y|x) ≈ Π_i Σ_z p(z|x) p(y_i|x,z,y_<i)` (Sec. 2.1,
  p. 3). For a length-one target (classification) the two are the same.
- Training: Adam on the negative marginal log-likelihood of the target, with no supervision on
  which passage to retrieve. The document encoder and index stay fixed; the query encoder and
  BART are fine-tuned (Sec. 2.4, pp. 3-4).
- Decoding: RAG-Token uses an ordinary beam decoder over the mixture. RAG-Sequence beam-searches
  per passage; "Thorough" decoding runs extra forward passes to score each hypothesis under every
  passage, "Fast" decoding treats a hypothesis as probability 0 under passages whose beam missed
  it (Sec. 2.5, p. 4).
- Index: December 2018 Wikipedia in disjoint 100-word chunks (21M), FAISS HNSW; k ∈ {5, 10} in
  training, test k set on dev (Sec. 3, p. 4).
- Tasks (Sec. 3.1-3.4, pp. 4-5): open-domain QA (NQ, TriviaQA, WebQuestions, CuratedTREC; exact
  match; WQ and CT start from the NQ model); MS MARCO NLG v2.1 without its gold passages
  (Rouge-L, BLEU-1); Jeopardy question generation from the answer entity (SearchQA splits;
  Q-BLEU-1 and pairwise human judgements); FEVER 3-way and 2-way label accuracy without evidence
  supervision.

## Assumptions

- A1: the external knowledge is a fixed index of December 2018 English Wikipedia in 100-word
  chunks, embedded once by the DPR document encoder (Sec. 2.4, Sec. 3, pp. 3-4)
- A2: the retriever starts from DPR weights trained with retrieval supervision on NQ and TriviaQA
  (Sec. 2.2, p. 3, Sec. 4.1, p. 5)
- A3: the generator is BART-large (Sec. 2.3, p. 3)
- A4: input-output pairs for the target task are available to fine-tune on (Sec. 2.4, p. 3)
- A5: the task benefits explicitly from factual knowledge; on story generation retrieval
  collapsed (reader's inference, App. H, p. 19)

## Claims

- C1: Test exact match (NQ / TriviaQA standard / TriviaQA-Wiki / WQ / CT): RAG-Token
  44.1/55.2/66.1/45.5/50.0; RAG-Sequence 44.5/56.8/68.0/45.2/52.2; DPR (extractive)
  41.5/57.9/-/41.1/50.6; REALM 40.4/-/-/40.7/46.8; closed-book T5-11B+SSM 36.6/-/60.5/44.7/-
  [A1, A2, A3, A4] (Table 1, p. 6)
- C2: The authors claim state of the art without a reranker, extractive reader or REALM-style
  pretraining; on the standard TriviaQA test set DPR's 57.9 stays above both RAG models, and on CT
  RAG-Token (50.0) is below DPR (50.6) [A1, A2, A3, A4] (Sec. 4.1, p. 5, Table 1, p. 6)
- C3: On NQ, RAG answers 11.8% correctly in cases where no retrieved passage contains the answer,
  where an extractive model scores 0 [A1, A2, A3, A4] (Sec. 4.1, p. 6)
- C4: MS MARCO NLG test Rouge-L / BLEU-1: BART 38.2/41.6, RAG-Token 40.1/41.5, RAG-Sequence
  40.8/44.2; the state of the art, which uses gold passages, is 49.8/49.9
  [A1, A2, A3, A4] (Table 2, p. 6, Sec. 4.2, p. 6)
- C5: Jeopardy generation test BLEU-1 / Q-BLEU-1: BART 15.1/19.7, RAG-Token 17.3/22.2,
  RAG-Sequence 14.7/21.4 [A1, A2, A3, A4] (Table 2, Sec. 4.3, p. 6)
- C6: Human judges on 452 BART vs RAG-Token pairs, factuality / specificity: BART better
  7.1/16.8%, RAG better 42.7/37.4%, both good 11.7/11.8%, both poor 17.7/6.9%, no majority
  20.8/20.1% [A1, A2, A3, A4] (Table 4, p. 8, Sec. 4.3, p. 6)
- C7: FEVER label accuracy 3-way / 2-way: BART 64.0/81.1, RAG 72.5/89.5, state of the art
  76.8/92.2 (the 2-way model is given gold evidence); RAG uses no evidence supervision
  [A1, A2, A3, A4] (Table 2, Sec. 4.4, p. 6, p. 7)
- C8: On FEVER the top retrieved passage is from a gold-evidence article in 71% of cases and a
  gold article is in the top 10 in 90% [A1, A2, A3, A4] (Sec. 4.4, p. 7)
- C9: Ratio of distinct to total trigrams, MS MARCO / Jeopardy: gold 89.6/90.0%, BART 70.7/32.4%,
  RAG-Token 77.8/46.8%, RAG-Sequence 83.5/53.8% [A1, A2, A3, A4] (Table 5, p. 8, Sec. 4.5, p. 7)
- C10: Learning the query encoder beats freezing it on dev (frozen to learned, NQ exact match:
  RAG-Token 37.8 to 43.5, RAG-Sequence 41.2 to 44.0; FEVER-3 72.9 to 74.5); every listed metric is
  equal or higher [A1, A2, A3, A4] (Table 6, p. 8, Sec. 4.5, p. 7)
- C11: Replacing dense retrieval with BM25 lowers dev QA scores sharply (NQ RAG-Token /
  RAG-Sequence 29.7/31.8 vs 43.5/44.0; CT 33.1/33.8 vs 51.9/53.4) but BM25 is best on FEVER
  (75.1/91.6 vs 74.5/90.6 for 3-way/2-way), perhaps because claims are entity-centric
  [A1, A2, A3, A4] (Table 6, p. 8, Sec. 4.5, p. 7)
- C12: Swapping the index updates knowledge without retraining: on 82 world leaders who changed
  between December 2016 and 2018, the NQ model answers 70% with the 2016 index on 2016 leaders and
  68% with the 2018 index on 2018 leaders, but 12% (2018 index, 2016 leaders) and 4% (2016 index,
  2018 leaders) when mismatched [A1, A2, A3, A4] (Sec. 4.5, pp. 7-8)
- C13: Training with 5 or 10 retrieved passages makes no significant difference. At test time more
  passages steadily improve NQ exact match for RAG-Sequence, while RAG-Token peaks at 10; on
  MS MARCO more passages raise RAG-Token's Rouge-L at the cost of BLEU-1
  [A1, A2, A3, A4] (Sec. 4.5, p. 8, Fig. 3, p. 8)
- C14: RAG has 626M trainable parameters (two 110M encoders, one of them not trained, and 406M
  BART); T5-large (770M), the closest closed-book size, scores 28.9 NQ exact match against 44.5
  [A1, A2, A3] (App. G, pp. 18-19)
- C15: In preliminary tasks such as story generation the retriever collapsed to the same passages
  whatever the input, the generator ignored them and RAG behaved like BART
  [A2, A3] (App. H, p. 19)
- C16: A "null document" option (three ways of scoring it) did not improve performance
  [A1, A2, A3, A4] (App. F, p. 18)

## Implementation notes

- Test settings: QA uses 15 passages (RAG-Token) or 50 (RAG-Sequence, Thorough decoding), greedy.
  MS MARCO and Jeopardy use 10 passages, beam 4, Fast decoding for RAG-Sequence
  (source: App. A, p. 17)
- Fairseq, mixed precision, 8 V100 32 GB GPUs; index on CPU, about 100 GB, or 36 GB with FAISS
  compression (source: App. C, p. 17)
- Code was ported to HuggingFace Transformers after submission, with equivalent performance
  (source: App. C, p. 17)
- NQ and WQ train on each (question, answer) pair separately; TriviaQA drops answers not in the
  top 1000 passages; CT targets are the most frequent regex match there
  (source: App. D, p. 18)
- The TriviaQA standard test set is the public Web dev split; TriviaQA-Wiki is the official Wiki
  test set used by T5 (source: App. D, p. 18)
- FEVER: the model re-generates the claim and classifies from the final hidden state, then
  marginalises over passages (source: App. E, p. 18)
- Learning rate, batch size and epochs are not given; take them from the released code, which was
  not read here (source: assumption)
- Instances train/dev/test: NQ 79169/8758/3611, TriviaQA 78786/8838/11314, WQ 3418/362/2033, CT
  635/134/635, Jeopardy 97392/13714/26849, MS MARCO 153726/12468/101093 (hidden subset scored),
  FEVER-3 145450/10000/10000, FEVER-2 96966/6666/6666 (source: Table 7, p. 19)

## Limitations / open questions

- Wikipedia or any external source will not be entirely factual or free of bias (p. 10).
- Some MS MARCO questions cannot be answered without the gold passages or from Wikipedia alone
  (Sec. 3.2, p. 5).
- FEVER's evidence extraction sub-task is not attempted; FEVER uses a different Wikipedia dump
  (App. E, p. 18).
- Internal inconsistency: the abstract claims state of the art on three open-domain QA tasks,
  Sec. 4.1 on all four (only on the T5-comparable TriviaQA split) (Abstract, p. 1, p. 5).
- Internal inconsistency: the text says both models were factual in a further 17% of pairs; Table 4
  gives both good 11.7% and both poor 17.7% (Sec. 4.3, p. 6, p. 8).
- Table 4's specificity column sums to 93.0%, the factuality column to 100.0% (reader's sum,
  p. 8).
- The index is described as 21M 728-dimensional vectors with 15.3B values; the total matches 728
  (21M x 728), while BERT-base vectors are 768-dimensional, so 728 may be an error carried into
  the total, or the count differs (reader's inference, App. G, p. 19).
- Open question: MS MARCO dev scores in Table 6 (Rouge-L about 56) are far above the test scores in
  Table 2 (about 40); the paper does not say why (p. 6, p. 8).
- Open question: Sec. 3.4 says FEVER labels are single output tokens trained as claim-class pairs,
  App. E describes a hidden-state classifier (p. 5, p. 18).
- Open question: no latency or cost is reported for 15-50 passage decoding.

## Related

- uses [[karpukhin2020dense]]: the DPR retriever RAG starts from and compares against.
- related [[jimenezgutierrez2024hipporag]]: a later retrieval method for multi-hop questions over a
  built index.
- related [[yu2024chainofnote]]: adds per-passage reading notes to retrieval-augmented answering.
- related [[sarthi2024raptor]]: a later retrieval index of recursive summaries.
- related [[sen2026grep]]: compares vector retrieval with lexical search inside agent harnesses.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

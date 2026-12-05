---
id: karpukhin2020dense
title: "Dense Passage Retrieval for Open-Domain Question Answering"
authors: [Vladimir Karpukhin, Barlas Oğuz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, Wen-tau Yih]
year: 2020
venue: EMNLP 2020 (arXiv v3 read)
url: https://arxiv.org/abs/2004.04906
arxiv: 2004.04906
doi:
pdf_sha256: 3e67fc1a9977715acf722d85f0b7d124b03715e975f6310a4d6c12094190912f
tags: [retrieval, dense-retrieval, dual-encoder, contrastive, question-answering, bm25, in-batch-negatives]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Dense Passage Retrieval for Open-Domain Question Answering

## TL;DR

DPR fine-tunes two BERT encoders (question, passage) so their dot product ranks the relevant
passage first, with in-batch and one BM25 negative. It beats BM25 at passage retrieval on four of
five QA sets (not SQuAD), and a retrieve-then-read system built on it reaches new best exact match.

## Problem

Open-domain QA retrieves a few passages from millions before a reader extracts the answer, and
retrieval was usually sparse keyword scoring such as BM25. Dense retrieval was believed to need
much labelled data; ORQA had beaten BM25 only with costly extra pretraining, and its passage
encoder was not fine-tuned on question-answer pairs (Sec. 1, pp. 1-2).

## Method

- Two independent BERT-base uncased encoders; the `[CLS]` vector (d = 768) is the embedding.
  Score `sim(q,p) = E_Q(q)ᵀ E_P(p)` (Eq. 1, Sec. 3.1, p. 3).
- Passages are embedded offline and indexed with FAISS; at run time the question is embedded and
  the top-k nearest passages returned (Sec. 3.1, p. 3).
- Loss: negative log-likelihood of the positive passage against n negatives, softmax over dot
  products (Eq. 2, p. 3).
- Negative types: random, BM25 (top BM25 passages without the answer), gold (positives of other
  questions). In-batch training scores all B×B question-passage pairs of a mini-batch, giving each
  question B−1 negatives (Sec. 3.2, pp. 3-4).
- Corpus: English Wikipedia dump of 20 December 2018, cleaned with DrQA's code (tables,
  infoboxes, lists and disambiguation pages removed), cut into disjoint 100-word passages,
  21,015,324 in all, each prefixed with the article title and `[SEP]` (Sec. 4.1, p. 4).
- Datasets (train / used for DPR training / dev / test questions): Natural Questions
  79,168 / 58,880 / 8,757 / 3,610; TriviaQA 78,785 / 60,413 / 8,837 / 11,313; WebQuestions
  3,417 / 2,474 / 361 / 2,032; CuratedTREC 1,353 / 1,125 / 133 / 694; SQuAD v1.1
  78,713 / 70,096 / 8,886 / 10,570 (Table 1, p. 4).
- Positives: for TREC, WebQuestions, TriviaQA the top BM25 passage containing the answer (question
  dropped if none in the top 100); for SQuAD and NQ the pool passage matching the gold passage
  (Sec. 4.2, p. 4).
- Main model: batch 128, in-batch negatives plus one BM25 negative per question; up to 40 epochs
  (NQ, TriviaQA, SQuAD) or 100 (TREC, WQ); Adam, lr 1e-5, linear schedule with warm-up, dropout
  0.1 (Sec. 5, p. 5). "Multi" trains one encoder on all datasets except SQuAD.
- Hybrid: union of BM25's and DPR's top 2000, reranked by `BM25(q,p) + λ·sim(q,p)`, λ = 1.1 tuned
  on dev. BM25 is Lucene with b = 0.4, k1 = 0.9, tuned on dev (Sec. 5, p. 5, footnote 9).
- Reader: BERT-base over the top k (up to 100) passages; scores passage selection and answer span
  (start × end probability); answers with the best span of the best passage. Training uses 1
  positive and 23 negatives (m̃ = 24) from the top 100; batch 16 (large sets) or 4 (small); k tuned
  on dev (Eq. 3-5, Sec. 6.1, p. 7).

## Assumptions

- A1: extractive, factoid QA: the answer is a span in some passage of the corpus (Sec. 2, p. 2)
- A2: the corpus is the English Wikipedia of December 2018 as 100-word title-prefixed passages
  (Sec. 4.1, p. 4)
- A3: question-passage (or question-answer) training pairs from the target dataset, or from the
  other datasets in Multi, are available (Sec. 4.2, p. 4, Sec. 5, p. 5)
- A4: retrieval quality is the share of questions whose top-k passages contain an answer span
  (Sec. 2, p. 2)
- A5: speed figures are for one CPU server (Xeon E5-2698 v4, 512 GB) with a FAISS HNSW index, and
  8 GPUs for embedding (Sec. 5.4, p. 7, footnote 10)

## Claims

- C1: Test top-20 accuracy (NQ / TriviaQA / WQ / TREC / SQuAD): BM25 59.1/66.9/55.0/70.9/68.8;
  DPR single 78.4/79.4/73.2/79.8/63.2; DPR multi 79.4/78.8/75.0/89.1/51.6. DPR beats BM25 on all
  but SQuAD, by 8.9 to 19.3 points for single-dataset training (the abstract says 9-19)
  [A1, A2, A3, A4] (Table 2, p. 5, Sec. 5.1, p. 5, Abstract)
- C2: Test top-100 accuracy: BM25 73.7/76.7/71.1/84.1/80.0; DPR single 85.4/85.0/81.4/89.1/77.2;
  DPR multi 86.0/84.7/82.9/93.9/67.6 [A1, A2, A3, A4] (Table 2, p. 5)
- C3: BM25+DPR helps only in some cases. Top-20 single: 76.6/79.8/71.0/85.2/71.5; multi:
  78.0/79.9/74.7/88.5/66.2. Top-100 single: 83.8/84.5/80.5/92.7/81.3; multi:
  83.9/84.4/82.3/94.1/78.6 [A1, A2, A3, A4] (Table 2, Sec. 5.1, p. 5)
- C4: Multi-dataset training helps TREC (the smallest) greatly in top-20, NQ and WQ modestly, and
  hurts TriviaQA slightly [A1, A2, A3, A4] (Sec. 5.1, p. 5, Table 2, p. 5)
- C5: On NQ dev, DPR trained on 1,000 examples already beats BM25, and accuracy keeps rising up to
  all 59k (figure only) [A1, A2, A3, A4] (Fig. 1, p. 5, Sec. 5.2, p. 6)
- C6: With separate negatives (n = 7, no in-batch), random, BM25 and gold negatives are close for
  k ≥ 20 on NQ dev (top-20 64.3/63.3/63.1). In-batch gold negatives at n = 7 give 69.1, and rise
  with batch size to 70.8 (31) and 73.0 (127) [A1, A2, A3, A4] (Table 3, Sec. 5.2, p. 6)
- C7: One extra BM25 negative per question, shared across the batch, helps a lot: top-5/20/100 at
  31+32 are 65.0/77.3/84.4 and at 127+128 65.8/78.0/84.9; two (31+64) give 64.5/76.4/84.0, no
  better [A1, A2, A3, A4] (Table 3, Sec. 5.2, p. 6)
- C8: Training on BM25-found answer-bearing positives instead of gold ones costs about 1 point on
  NQ dev: top-1/5/20/100 43.9/65.3/77.1/84.4 vs 44.9/66.8/78.1/85.0
  [A1, A2, A3, A4] (Table 5, App. A, p. 12)
- C9: Neither similarity nor loss matters much on NQ dev: dot product with NLL gives top-20 78.1,
  dot with triplet 77.2, L2 with NLL 76.1, L2 with triplet 78.1; the text adds that L2 and dot are
  both better than cosine (no cosine numbers) [A1, A2, A3, A4] (Table 6, p. 12, Sec. 5.2, p. 6)
- C10: NQ-trained DPR applied without fine-tuning reaches top-20 69.9 on WQ and 86.3 on TREC,
  against 75.0 and 89.1 for the best fine-tuned model and 55.0 and 70.9 for BM25
  [A1, A2, A4] (Sec. 5.2, p. 6)
- C11: Qualitatively, BM25 is sensitive to selective keywords and DPR captures lexical variation
  and meaning better but can miss rare salient phrases (two examples)
  [A1, A2, A3] (App. C, p. 12, Table 7, p. 13)
- C12: DPR with FAISS answers 995.0 questions per second at top-100, against 23.7 per CPU thread
  for Lucene BM25; but embedding 21M passages takes about 8.8 hours on 8 GPUs and building the
  FAISS index 8.5 hours, against about 30 minutes for the Lucene index
  [A2, A5] (Sec. 5.4, p. 7)
- C13: End-to-end test exact match (NQ / TriviaQA / WQ / TREC / SQuAD): BM25 32.6/52.4/29.9/24.9/
  38.1; DPR single 41.5/56.8/34.6/25.9/29.8; BM25+DPR single 39.0/57.0/35.2/28.0/36.7; DPR multi
  41.5/56.8/42.4/49.4/24.1; BM25+DPR multi 38.8/57.9/41.1/50.6/35.8. In every case but SQuAD, DPR
  answers beat BM25 answers [A1, A2, A3] (Table 4, p. 8, Sec. 6.2, p. 8)
- C14: The DPR systems beat the previous best on four of five datasets (not SQuAD: PathRetriever
  56.5); the text states margins of 1% to 12% (see Limitations)
  [A1, A2, A3] (Sec. 6.2, Table 4, p. 8)
- C15: Joint training of question encoder and reader (passage encoder fixed) does not beat the
  separate pipeline: both give 39.8 exact match on NQ dev [A1, A2, A3] (App. D, pp. 12-13)
- C16: On NQ, k = 50 passages is best for the reader and k = 10 loses little (40.8 vs 41.5 exact
  match); reading 100 passages in one batch on a 32 GB GPU takes about the same latency as one
  (about 20 ms) [A1, A2] (Sec. 6.2, p. 8)

## Implementation notes

- Code and trained models: https://github.com/facebookresearch/DPR (source: footnote 1, p. 1)
- FAISS: HNSW on CPU, 512 neighbours per node, construction search depth 200, search depth 128
  (source: footnote 10, p. 7)
- Fixed-length passages did better than natural paragraphs, and overlapping passages brought no
  advantage (source: footnote 3, p. 2, footnote 5, p. 4)
- The analysis runs in Tables 5 and 6 use a better hyper-parameter setting than Table 3, given
  only in the code release (source: App. B, p. 12)
- Triplet loss margin 1 (source: App. B, p. 12)

## Limitations / open questions

- On SQuAD DPR is worse than BM25; the authors conjecture high lexical overlap (annotators saw the
  passage) and a biased sample of only 500+ articles (Sec. 5.1, p. 5).
- Dense index building is far slower than an inverted index (Sec. 5.4, p. 7).
- The reader sees more passages than ORQA's, so throughput is not directly comparable
  (Sec. 6.2, p. 8).
- Margins over prior work: against the best earlier number in Table 4 for each dataset, the best
  DPR row leads by 1.1 (NQ), 1.9 (TriviaQA), 1.7 (WQ) and 3.8 (TREC) points (reader's
  computation), not the "1% to 12%" of the text (Sec. 6.2, p. 8).
- The text says DPR outperforms ORQA and REALM on both NQ and TriviaQA, but Table 4 has no REALM
  TriviaQA number (Sec. 6.2, Table 4, p. 8).
- The main text says the pipeline outperforms the joint run (39.8 exact match); App. D says both
  give 39.8 on NQ dev. The apparent gap is against the 41.5 test score (reader's inference)
  (Sec. 6.2, p. 8, App. D, p. 13).
- The introduction's top-5 65.2 vs 42.9 does not name its split and matches no table row
  (Sec. 1, p. 2).

## Related

- related [[sen2026grep]]: compares dense (vector) with lexical (grep) retrieval inside agent
  harnesses
- related [[yu2024chainofnote]]: Chain-of-Note retrieves with DPR
- related [[sarthi2024raptor]]: RAPTOR has DPR as a retrieval baseline
- related [[xu2022goldfish]]: uses a DPR bi-encoder over past dialogue

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

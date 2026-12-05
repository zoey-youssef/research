---
id: xiong2021approximate
title: "Approximate Nearest Neighbor Negative Contrastive Learning for Dense Text Retrieval"
authors: [Lee Xiong, Chenyan Xiong, Ye Li, Kwok-Fung Tang, Jialin Liu, Paul Bennett, Junaid Ahmed, Arnold Overwijk]
year: 2021
venue: ICLR 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2007.00808
arxiv: 2007.00808
doi:
pdf_sha256: 3ffc05cd484c56e33fc8806b17df9607043b336dd5c6c6ede83cd87955d23f1f
tags: [retrieval, dense-retrieval, dual-encoder, contrastive, hard-negatives, question-answering, bm25]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Approximate Nearest Neighbor Negative Contrastive Learning for Dense Text Retrieval

## TL;DR

ANCE trains a dense retriever with hard negatives taken from its own index of the whole corpus,
re-encoded asynchronously as training runs. It beats in-batch, BM25 and DPR-style negatives (MARCO
MRR@10 0.330 vs 0.311) and DPR on NQ/TriviaQA coverage, at about 100x less latency than reranking.

## Problem

Dense retrievers trained with random or in-batch negatives often trailed BM25: training negatives
did not look like the irrelevant documents the model must reject at test time (Sec. 1, pp. 1-2).

## Method

- Analysis (Sec. 3, pp. 3-4): under importance-sampled SGD the variance-minimising negative
  distribution is proportional to per-instance gradient norm (Eq. 10); a negative with near-zero
  loss has near-zero gradient (Eq. 11-12). With batch size and the number of informative negatives
  both far below the corpus size, in-batch negatives almost never include an informative one.
- ANCE (Eq. 13, p. 4): negatives are the top documents retrieved by the current model, minus the
  relevant ones, with dot product and negative log-likelihood loss.
- Asynchronous refresh (Fig. 2, p. 4, Sec. 4, p. 5): every m batches an Inferencer re-encodes the
  whole corpus with a recent checkpoint f_k and rebuilds the index, while the Trainer goes on
  using negatives from the f_(k-1) index.
- Encoder (App. A.1, p. 12): one RoBERTa-base shared by query and document, `[CLS]`, a 768×768
  projection and layer norm.
- Long documents: FirstP (first 512 tokens) or MaxP (up to four 512-token passages, max score)
  (Sec. 5, p. 5).
- Settings (Sec. 5, p. 5): Faiss IndexFlatIP; refresh every 10k batches; 1:1 Trainer:Inferencer
  GPUs; batch 8, accumulation 2, 4 GPUs; one negative per positive, uniform from the top 200.
- Warm start: BM25 negatives on MS MARCO; the released DPR checkpoints for OpenQA (p. 5).
- Evaluation (Sec. 5, p. 5, App. A.1, p. 12): TREC 2019 Deep Learning passage and document tasks
  (NDCG@10; MARCO dev passage MRR@10 and Recall@1k); NQ and TriviaQA in DPR's setting with
  Coverage@20/100 (answer in the top passages); a commercial search engine.

## Assumptions

- A1: a fixed corpus that can be re-encoded in full repeatedly during training
  (Sec. 4, p. 5)
- A2: compute for an Inferencer alongside the Trainer, so the index lags only moderately
  (Sec. 4, p. 5, App. A.3, p. 13)
- A3: supervised query-relevant document pairs are available, with the unlabelled rest of the
  corpus treated as irrelevant (reader's inference, Sec. 2, p. 2, Sec. 4, p. 4)
- A4: training is warm-started (BM25-negative training for web search, DPR checkpoints for
  OpenQA) (Sec. 5, p. 5)
- A5: informative negatives are very few relative to the corpus, and the batch is much smaller
  than the corpus (Sec. 3, p. 4)
- A6: TREC DL labels pooled from sparse-retrieval runs fairly judge dense runs (reader's
  inference, App. A.2, p. 13)

## Claims

- C1: MARCO dev passage MRR@10 / Recall@1k: BM25 0.240/0.814; random 0.261/0.949; in-batch hardest
  (NCE) 0.256/0.943; BM25 negatives 0.299/0.928; BM25+random (DPR-style) 0.311/0.952; with BM25
  warm-up, random 0.280/0.948, NCE 0.279/0.942, BM25+random 0.306/0.939; ANCE FirstP 0.330/0.959
  [A1, A2, A3, A4] (Table 1, p. 6)
- C2: TREC DL NDCG@10, passage retrieval: BM25 0.506, best TREC traditional 0.554, DPR-style
  0.600, ANCE 0.648; passage reranking: ANCE 0.677 vs BERT reranker 0.742
  [A1, A2, A3, A4, A6] (Table 1, p. 6)
- C3: TREC DL document retrieval NDCG@10: BM25 0.519, best DeepCT 0.554, best traditional 0.549,
  best other dense 0.566, ANCE FirstP 0.615, MaxP 0.628; BERT reranker 0.646 (reranking)
  [A1, A2, A3, A4, A6] (Table 1, p. 6)
- C4: ANCE has the smallest gap between its reranking and retrieval scores among the dense models,
  and its retrieval "nearly matches" the BERT cascade (see C2 and C3 for the gaps)
  [A1, A2, A3, A4, A6] (Sec. 6.1, p. 6, Table 1, p. 6)
- C5: Coverage@20/100, single-task NQ and TriviaQA: BM25 59.1/73.7 and 66.9/76.7; DPR 78.4/85.4
  and 79.4/85.0; BM25+DPR 76.6/83.8 and 79.8/84.5; ANCE 81.9/87.5 and 80.3/85.3
  [A1, A2, A3, A4] (Table 2, p. 6)
- C6: Multi-task: DPR 79.4/86.0 (NQ) and 78.8/84.7 (TriviaQA); BM25+DPR 78.0/83.9 and 79.9/84.4;
  ANCE 82.1/87.9 and 80.3/85.2 [A1, A2, A3, A4] (Table 2, p. 6)
- C7: Putting ANCE retrieval under the same readers raises exact match: NQ 46.0 (RAG-Token reader
  on top 20) against 44.1 for RAG-Token, TriviaQA 57.5 (DPR reader on top 100) against 56.8 for
  DPR [A1, A2, A3, A4] (Table 4, p. 7, App. A.1, p. 12)
- C8: Changing a production first-stage retriever's training to ANCE gives relative gains of 18.4%
  (250M corpus, 768 dim, exact search), 14.2% (8B, 64 dim, exact) and 15.5% (8B, 64 dim,
  approximate); the metric is not named [A1, A2, A3] (Table 3, Sec. 6.1, p. 6)
- C9: For one query and 100 documents, dense retrieval takes 11.6 ms (2.6 ms query encoding, 9 ms
  batched search) against 1.42 s for BM25 plus BERT reranking, about 100x; offline corpus encoding
  is 10 h (4.5 ms per document) [A1] (Table 5, p. 7, Sec. 6.1, p. 6)
- C10: In training, negative construction takes 72 ms and backpropagation 19 ms per batch, the
  index build 10 s, and re-encoding the corpus 10 h
  [A1, A2] (Table 5, p. 7)
- C11: Local negatives (NCE, random) have zero overlap with the top 100 scored negatives; BM25
  negatives 15%; ANCE starts at 63% and reaches 100% by design
  [A1, A3, A4, A5] (Sec. 6.2, p. 7, Fig. 3, p. 7)
- C12: After warm-up, local-negative runs have near-zero training loss and gradient norms, while
  ANCE keeps a high loss and gradient norms larger by orders of magnitude
  [A1, A2, A3, A4, A5] (Sec. 6.2, p. 7, Fig. 4, p. 8)
- C13: A high learning rate or rare refresh makes training fluctuate; refreshing every 5k batches
  is smooth but needs twice the Inferencer GPUs; 1:1 allocation with a suitable rate is enough
  [A1, A2] (App. A.3, p. 13, Fig. 5, p. 13)
- C14: Dense runs overlap BM25's top 100 by under 25% and have high unjudged "hole" rates at 10:
  ANCE FirstP 14.8% (passage) and 13.3% (document) vs BM25 5.9% and 0.2%; TREC recall of ANCE is
  below BM25 (passage Recall@1k 0.661 vs 0.685, document Recall@100 0.266 vs 0.387)
  [A6] (Table 6, p. 12, App. A.2, p. 13)
- C15: Of 43 TREC DL document queries ANCE beats BM25 on 29, loses on 13 and ties on 1
  [A1, A2, A3, A4, A6] (App. A.5, p. 14)
- C16: Cosine similarity with BCE or hinge loss gave smaller gradient norms on local negatives and
  not much better accuracy (no numbers) [A1, A3, A5] (Sec. 6.3, p. 7)

## Implementation notes

- Code and models: https://aka.ms/ance (source: Sec. 1, p. 2)
- LAMB optimiser, lr 5e-6 (document) or 1e-6 (passage), linear warm-up and decay after 5000
  steps; 1-2 h per ANCE epoch (one index refresh), about 10 epochs (source: App. A.1, p. 12)
- New negatives replace old ones as soon as they are ready (source: App. A.1, p. 12)
- Sweep, learning rate / top-k / refresh steps to score. Passage (dev MRR@10): 1e-6/200/10k 0.33,
  1e-6/500/10k 0.31, 2e-6/200/10k 0.29, 2e-7/500/20k 0.303, 2e-7/1000/20k 0.302. Document (test
  NDCG@10): 1e-5/100/10k 0.58, 1e-6/100/20k 0.59, 1e-6/100/5k 0.60, 5e-6/200/10k 0.614,
  1e-6/200/10k 0.61 (source: Table 7, p. 13)
- IndexFlatIP is an exhaustive inner-product index, so the "ANN" search in these experiments is
  exact (source: assumption)
- Timings: one V100 32 GB, Xeon Platinum 8168, 650 GB RAM (source: Sec. 5, p. 5)

## Limitations / open questions

- Encoding the corpus dominates training compute; asynchronous refresh mitigates but does not
  remove it (Sec. 6.1, p. 6).
- The low overlap between dense and sparse results is not understood (Sec. 6.3, p. 7).
- Failures include related but wrong documents and missing domain knowledge (App. A.5, p. 15).
- Hyperparameter exploration was limited, mostly judged by training and MARCO dev loss
  (App. A.4, p. 14).
- C4's "nearly matches" holds by Table 1 for documents (NDCG@10 0.628 vs 0.646, a gap of 0.018)
  but not for passages (0.648 vs 0.742, a gap of 0.094) (reader's computation, Table 1, p. 6).
- Internal inconsistency: Table 5's sparse total is 1.42 s, but 37 ms plus 1.15 s is 1.187 s
  (reader's sum, p. 7).
- The text says ANCE is the only dense method to robustly exceed sparse retrieval on documents,
  though some others in Table 1 also score slightly above the sparse runs (e.g. 0.566 vs 0.554)
  (reader's observation, Sec. 6.1, p. 6).
- Table 4 gives RAG-Sequence TriviaQA 56.1, where [[lewis2020retrieval#C1]] has 56.8 (p. 7).
- Table 4 gives DPR TriviaQA 56.8, as [[karpukhin2020dense#C13]] does, while RAG's Table 1 lists DPR
  at 57.9, which is [[karpukhin2020dense#C13]]'s BM25+DPR multi-dataset figure (reader's observation,
  p. 7).
- Open question: ANCE samples uniformly from the top 200 without the importance weight of Eq. 4,
  so the variance argument motivates it rather than describes it (reader's inference).
- Open question: unlabelled relevant documents among the top results would be trained against.

## Related

- uses [[lewis2020retrieval]]: RAG-Token is the NQ reader placed on ANCE retrieval.
- related [[sen2026grep]]: compares dense with lexical retrieval inside agent harnesses.
- uses [[karpukhin2020dense]]: DPR is the main baseline and the OpenQA warm start.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: sarthi2024raptor
title: "RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval"
authors: [Parth Sarthi, Salman Abdullah, Aditi Tuli, Shubh Khanna, Anna Goldie, Christopher D. Manning]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2401.18059
arxiv: 2401.18059
doi:
pdf_sha256: 01319e2e6e6ecfd504ee1bbda41d023f9e060bd3505ab3c161baa1d6d696cf75
tags: [retrieval, rag, summarization, clustering, long-documents, qa]
area: memory
area2: llm-agents
status: read
read: 2026-12-05
---

# RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval

<!-- Read: arXiv v1 (31 Jan 2024, the ICLR 2024 text), all 23 PDF pages (pp. 10-15 are mostly
     references). Code not read. -->

## TL;DR

Builds a tree over a long document by repeatedly clustering chunks and summarising each cluster,
then retrieves from all levels at once. Over flat BM25, DPR or SBERT chunk retrieval adding the
tree gains about 0.3-4.4 points on three long-document QA sets with the same small reader.

## Problem

Retrieving a few short contiguous chunks misses document-level structure, so thematic questions
that need many parts of a text are hard; earlier recursive summarisation groups only adjacent
text (Sec. 1, p. 1, Sec. 2, p. 3).

## Method

- Leaves: chunks of 100 tokens, a sentence that would overflow moving whole to the next chunk,
  embedded with SBERT `multi-qa-mpnet-base-cos-v1` (Sec. 3, p. 3).
- Layers: soft clustering by Gaussian mixture models on UMAP-reduced embeddings, global clusters
  then local ones (by varying UMAP's `n_neighbors`); the number of clusters chosen by BIC; a
  cluster whose text exceeds the summariser's limit is re-clustered (Sec. 3, pp. 3–4).
- Each cluster is summarised by `gpt-3.5-turbo`, the summary re-embedded, and the cycle repeated
  until clustering is infeasible (Sec. 3, pp. 3–4).
- Querying, tree traversal: top-k by cosine at the root layer, then top-k among their children,
  layer by layer; all selected nodes are concatenated (Sec. 3, pp. 4–5).
- Querying, collapsed tree (used): rank every node of every layer by cosine and add nodes up to a
  token budget: 2000 tokens (about top-20), or 400 for UnifiedQA, with the same budget for the
  baselines (Sec. 3, pp. 5–6).
- Data: NarrativeQA story task (1,572 books and movie transcripts; ROUGE-L, BLEU-1, BLEU-4,
  METEOR), QASPER (5,049 questions over 1,585 NLP papers; F1) and QuALITY (multiple choice over
  passages of about 5,000 tokens, with a HARD subset; accuracy) (Sec. 4, p. 6).
- Readers: UnifiedQA-3B, GPT-3, GPT-4. DPR is `dpr-single-nq-base`, except
  `dpr-multiset-base` in Tables 1-2 (Sec. 4, pp. 6–7, footnote 2).

## Assumptions

- A1: Questions are asked about long documents that can be indexed in advance, and may need
  information at several levels of abstraction (Sec. 1, p. 1)
- A2: A language model can summarise clusters of chunks reliably (Sec. 3, p. 4)
- A3: A Gaussian mixture over reduced embeddings is an adequate model for grouping text, though
  the paper says the Gaussian assumption may not fit text well (Sec. 3, p. 4)
- A4: The reader gets a fixed token budget of retrieved context, equal across methods
  (Sec. 3, p. 6)
- A5: The three single-document QA benchmarks above, with offline summaries by gpt-3.5-turbo
  (Sec. 4, p. 6, Sec. 3, p. 4)

## Claims

- C1: Collapsed-tree retrieval beats tree traversal on 20 QASPER stories, best at 2000 tokens
  (F1 read from a plot; at the largest context the curves cross) [A1, A2, A3, A4, A5] (Fig. 3, p. 6,
  Sec. 3, p. 5)
- C2: With UnifiedQA-3B, adding the RAPTOR tree improves SBERT, BM25 and DPR on NarrativeQA on
  all four metrics. ROUGE-L with vs without: SBERT 30.87 vs 29.26, BM25 27.93 vs 23.52, DPR 30.94
  vs 29.56; METEOR 19.20 vs 18.15, 17.03 vs 13.98, 19.05 vs 18.44 [A1, A2, A3, A4, A5]
  (Table 1, p. 7)
- C3: Same reader on QuALITY accuracy, with vs without the tree: SBERT 56.6 vs 54.9, BM25 52.1 vs
  49.9, DPR 54.7 vs 53.1; QASPER answer F1: 36.70 vs 36.23, 27.00 vs 26.47, 32.23 vs 31.70
  [A1, A2, A3, A4, A5] (Table 2, p. 8)
- C4: QASPER F1 for title+abstract / BM25 / DPR / RAPTOR (SBERT): GPT-3 25.2 / 46.6 / 51.3 / 53.1;
  GPT-4 22.2 / 50.2 / 53.0 / 55.7; UnifiedQA 17.5 / 26.4 / 32.1 / 36.6
  [A1, A2, A3, A4, A5] (Table 3, p. 8)
- C5: QuALITY dev accuracy for BM25 / DPR / RAPTOR: GPT-3 57.3 / 60.4 / 62.4, UnifiedQA 49.9 /
  53.9 / 56.6 [A1, A2, A3, A4, A5] (Table 4, p. 8)
- C6: RAPTOR + GPT-4 reaches QASPER F1 55.7, above CoLT5 XL (53.9) and LongT5 XL (53.1)
  [A1, A2, A3, A5] (Table 5, p. 8)
- C7: RAPTOR + GPT-4 reaches 82.6 on the QuALITY test set and 76.2 on HARD, against the previous
  best CoLISA's 62.3 and 54.7 [A1, A2, A3, A5] (Table 7, p. 9, Sec. 4, p. 8)
- C8: On NarrativeQA, RAPTOR + UnifiedQA has the best METEOR (19.1 vs at most 11.1) and beats
  recursive book summarisation on all metrics, but is below Retriever + Reader on ROUGE-L (30.8 vs
  32.0), BLEU-1 (23.5 vs 35.3) and BLEU-4 (6.4 vs 7.5) [A1, A2, A3, A5] (Table 6, p. 9)
- C9: In single-story QuALITY layer ablations, searching all layers is best for stories 1, 3 and 5
  (73.68, 83.3, 68.4 against 57.9, 66.6, 57.9 for leaves only), but not for story 2 (all layers
  47.1, leaves 58.8, layers 1 and 0 64.7) or story 4 (all layers 89.4, leaves 94.7)
  [A1, A2, A3, A5] (Table 8, p. 9, Table 14, p. 21, Table 15, Table 16, Table 17, p. 22)
- C10: In collapsed-tree retrieval, 18.5% to 57% of retrieved nodes are summaries (non-leaf):
  NarrativeQA 57.36 / 36.78 / 34.96% (DPR / SBERT / BM25), QuALITY 32.28 / 24.41 / 32.36%,
  QASPER 22.93 / 18.49 / 22.76% [A2, A3, A4, A5] (App. I, Table 18, p. 22)
- C11: GMM clustering beats a balanced tree over contiguous windows of 7 chunks: QuALITY accuracy
  56.6 vs 55.8 with SBERT and UnifiedQA [A1, A2, A4, A5]
  (App. B, p. 16, Table 9, p. 17)
- C12: Tree building scales linearly with document length in tokens spent and in time (empirical;
  time measured on an M1 Mac with 16 GB, 12,500 to 78,000 tokens) [A2, A3, A5]
  (App. A, pp. 15–16, Fig. 5, Fig. 6)
- C13: On average a summary is 131 tokens over 6.7 children of 85.6 tokens, a summary to children
  length ratio of 0.28 [A2, A3, A5] (App. C, Table 10, p. 17)
- C14: 6 of 150 hand-checked summary nodes from 40 stories (4%) had some form of hallucination,
  generally minor; these did not propagate to parents or discernibly affect QA [A2, A5] (App. E, pp. 17–18)

## Implementation notes

- Summarisation prompt: system "You are a Summarizing Text Portal"; user "Write a summary of the
  following, including as many key details as possible: {context}:"
  (source: App. D, Table 11, p. 17)
- NarrativeQA scoring changes AllenNLP's script: BLEU smoothing, BLEU-4 weights 0.25 each instead
  of 4-grams only, and tokenisation before METEOR (source: App. H, pp. 20–21)
- UMAP dimension and neighbour values, GMM membership threshold, BIC search range and the stopping
  rule are not given (source: Sec. 3, pp. 3–4)
- The GPT-3 and GPT-4 versions are not named (source: Sec. 6, p. 10)
- Use cosine similarity and descend to children, as the text says, not the pseudocode's dot
  product (source: Sec. 3, pp. 4–5)
- Code: https://github.com/parthsarthi03/raptor, announced as to be released, not opened
  (source: footnote 1, p. 2, the link's target)

## Limitations / open questions

- The paper has no limitations section; it notes that collapsed-tree search compares the query
  with every node (Sec. 3, p. 6).
- Internal inconsistency: SBERT + RAPTOR is called best, but DPR + RAPTOR is slightly higher on
  NarrativeQA ROUGE-L, BLEU-1 and BLEU-4 (Table 1, p. 7, Sec. 4, p. 7).
- Internal inconsistency: Table 3's caption says at least 5.3 points over BM25; the smallest gap
  in the table is 5.5 (p. 8).
- Internal inconsistency: the NarrativeQA margins over BM25 and DPR in the text cite Table 6,
  which has no DPR row. The BM25 margin of 7.3 ROUGE-L matches Table 1 instead (SBERT with RAPTOR
  30.87 minus BM25 without 23.52 = 7.35); the DPR margin of 2.7 matches no table (Table 1 gives
  30.87 - 29.56 = 1.31) (p. 7, p. 9).
- Internal inconsistency: Sec. 4.1 generalises from Story 1 to the importance of the full tree, and
  App. I.1 says Tables 14–17 validate the multi-layer structure. But on Story 2 (47.1 vs 58.8,
  though layers 1 and 0 reach 64.7) and Story 4 (89.4 vs 94.7) the full tree is below leaves only
  (p. 9, pp. 21–22).
- Internal inconsistency: the pseudocode uses dot product, doesn't restrict traversal to children,
  and counts skipped nodes against the token budget (App. F, pp. 18–19).
- Reader's observation: GPT-4 results have no flat-retrieval control on QuALITY, so C7 doesn't
  isolate the tree's share from the reader's.
- Reader's observation: NarrativeQA uses a modified scorer, so BLEU and METEOR may not be
  comparable with the published rows of Table 6.
- Reader's observation: no repeated runs or error bars; several tree gains are about 0.5 points.

## Related

- related [[jimenezgutierrez2024hipporag]]: HippoRAG uses RAPTOR as a baseline.
- related [[jimenezgutierrez2025nonparametric]]: HippoRAG 2 uses RAPTOR as a baseline.
- related [[xiang2026graphs]]: GraphRAG-Bench includes RAPTOR among the methods it measures.
- related [[trivedi2023interleaving]]: iterative retrieval instead of a pre-built summary index.
- related [[chevalier2023adapting]]: compresses long context into summary vectors instead of text.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: xiang2026graphs
title: "When to use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation"
authors: [Zhishang Xiang, Chuanjie Wu, Qinggang Zhang, Shengyuan Chen, Zijin Hong, Xiao Huang, Jinsong Su]
year: 2026
venue: ICLR 2026
url: https://arxiv.org/abs/2506.05690
arxiv: 2506.05690
doi:
pdf_sha256: 616fdaafce36cbca0d03be044ce554db9a34ffd97c753cc3662d45ce9531cafa
tags: [graph-rag, retrieval, benchmark, knowledge-graph]
area: llm-agents
area2:
status: read
read: 2026-12-05
---

# When to use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation

<!-- Read: arXiv v3 (22 Feb 2026), the ICLR 2026 version. The benchmark is GraphRAG-Bench. -->

## TL;DR

GraphRAG-Bench: 11 graph RAG systems vs chunk RAG on medical and novel text. Plain RAG matches
them on fact lookup; the best graph system leads on harder tasks, by much on novels (reasoning,
summaries), little on medical (except creative generation); graph prompts can be far longer.

## Problem

Reports conflicted on whether GraphRAG beats plain RAG, and existing benchmarks mixed narrow task
types with sparsely connected corpora and scored only final answers (Sec. 1, p. 2, Sec. 2.2,
pp. 3–5).

## Method

- Corpora: NCCN cancer guidelines (explicit hierarchy) and pre-20th-century Project Gutenberg
  novels (loose structure) (App. C.1, p. 20).
- Four levels: fact retrieval, complex reasoning, contextual summarization, creative generation
  (Table 1, p. 4); 4076 questions, 47 / 30.5 / 19.2 / 3.3% by level (Table 14, Fig. 9, p. 24).
- Construction: GPT-4.1 builds ontologies, evidence subgraphs set difficulty, questions are
  generated from them, checked against the corpus by "advanced models combined with human
  checking", then refined by GPT-4.1 (App. C, pp. 20–23).
- Metrics: graph node and edge counts, degree, clustering; evidence recall and context relevance;
  ROUGE-L, answer accuracy (0.75 factual correctness F1 + 0.25 embedding similarity),
  faithfulness and evidence coverage (Sec. 3.3, pp. 6–7, App. F, pp. 25–26).
- Setup: GPT-4o-mini generation, bge-large-en-v1.5 embeddings, temperature 0.7; plain RAG uses
  256-token chunks, top-5, with or without bge-reranker-large; graph systems keep their default
  configurations (App. H.2, pp. 29–31).
- Systems differ in what they index: entity graphs (HippoRAG), community summaries
  (MS-GraphRAG), summary trees (RAPTOR) and others (Table 18, p. 28).
- Nothing addresses updating the index, provenance or stale knowledge.

## Assumptions

- A1: The corpus is text only: NCCN medical guidelines and old novels (Sec. 3.2, p. 5, App. J,
  p. 33)
- A2: Questions are LLM-generated from ontologies built over the corpus (App. C, pp. 20–23)
- A3: Graph systems run with their default configurations, untuned (App. H.2, p. 29)
- A4: The generator is GPT-4o-mini unless stated (App. G.2, p. 26)
- A5: The automatic answer and retrieval metrics are valid measures of correctness
  (reader's inference, App. F, pp. 25–26)
- A6: The corpus is static while queried (reader's inference, Sec. 3.2, p. 5)

## Claims

- C1: Fact retrieval accuracy: on novels RAG with rerank (60.92) beats every graph system (best
  HippoRAG2 60.14); on medical HippoRAG2 (66.28) is above RAG with rerank (64.73)
  [A1, A2, A3, A4, A5, A6] (Table 3, Sec. 4.1, p. 7)
- C2: The authors conclude basic RAG is comparable to or better than GraphRAG on simple fact
  retrieval, and GraphRAG has a clear advantage on complex reasoning, summarization and creative
  tasks [A1, A2, A3, A4, A5, A6] (Sec. 4.1, pp. 7–8)
- C3: Complex reasoning accuracy, best graph vs RAG with rerank: novels HippoRAG2 53.38 vs 42.93;
  medical HippoRAG2 61.98 vs 58.64 [A1, A2, A3, A4, A5, A6] (Table 3, p. 7)
- C4: Summarization accuracy, best graph vs RAG with rerank: novels MS-GraphRAG local 64.40 vs
  51.30; medical Fast-GraphRAG 67.88 vs 65.75 [A1, A2, A3, A4, A5, A6] (Table 3, p. 7)
- C5: Creative generation accuracy, best graph vs best plain RAG: novels HippoRAG2 48.28 vs
  41.52; medical HippoRAG2 68.05 vs 60.61; on novels RAG with rerank has the highest evidence
  coverage (40.04) [A1, A2, A3, A4, A5, A6] (Table 3, Sec. 4.1, pp. 7–8)
- C6: Fact-level evidence recall is 83.21 (novels) and 87.83 (medical) for RAG with rerank, the
  highest in the main table [A1, A2, A3, A4, A5] (Table 4, Sec. 4.2, p. 8)
- C7: For levels 2-3 on novels, HippoRAG has the highest evidence recall (87.91, 90.95) and
  HippoRAG2 the highest context relevance (85.75, 87.82) among the main-table systems
  [A1, A2, A3, A4, A5] (Table 4, Sec. 4.2, p. 8)
- C8: Index graphs differ greatly: HippoRAG2 is densest (average degree 8.75 novels, 13.31
  medical; MS-GraphRAG 1.48, 1.82) [A1, A3, A4] (Table 5, Fig. 5, Sec. 4.3, p. 9)
- C9: Average prompt tokens (novels / medical): plain RAG 879 / 954, HippoRAG2 1008 / 1020,
  RAPTOR 3441 / 3510, Fast-GraphRAG 4204 / 4298, HippoRAG 7208 / 7342, MS-GraphRAG local
  38707 / 39821, LightRAG 100832 / 100310, MS-GraphRAG global 331375 / 332881
  [A1, A3, A4] (Table 6, Table 7, Sec. 4.4, p. 9)
- C10: Indexing one ~56k-token novel takes 32.01 s and 89,215 tokens (KGP) to 710.32 s
  (LightRAG); MS-GraphRAG uses 654,673 tokens, HippoRAG2 96.71 s and 329,993
  [A1, A3, A4] (Table 15, App. G.3, pp. 26–27)
- C11: With Qwen2.5 generators on medical, average accuracy over the four levels rises from 3B to
  14B by 57.08 to 63.91 for HippoRAG2 and 56.13 to 59.10 for RAG, so graph retrieval depends
  more on model capability; the authors suggest 7B as a minimum
  [A1, A2, A3, A5] (Table 16, App. G.4, p. 27)
- C12: Over novel corpora of 56k, 603k and 1132k tokens HippoRAG2 is roughly stable and, at 603k
  and 1132k, above plain RAG in every cell but one (creative, 603k: 50.06 vs 52.54); the authors'
  "RAG degrades" rests on a 56k RAG row copied from the medical results, and against Table 3's
  novel RAG-with-rerank row RAG is flat or rising (complex reasoning 42.93, 41.33, 43.20) except
  for a slight drop on fact retrieval (60.92, 58.43, 58.04)
  [A1, A2, A3, A4, A5] (Table 3, p. 7, Table 17, App. G.5, pp. 27–28)
- C13: Guidance: graphs are not for single-retrieval QA or tight speed or context limits; they
  suit well-structured, tightly connected corpora, multi-hop reasoning and summarization; more
  edges do not mean better performance [A1] (Fig. 7, App. B, p. 19)

## Implementation notes

- Per-framework configurations are listed (source: App. H.2, pp. 29–31)
- No repeated runs or error bars are reported (source: Sec. 4, pp. 7–9)
- The judge model for accuracy and retrieval metrics is not named in the pages describing them
  (source: App. F, pp. 25–26)
- Code and data: github.com/GraphRAG-Bench/GraphRAG-Benchmark, not read
  (source: App. A.1, p. 17)

## Limitations / open questions

- Text only; no multimodal data (App. J, p. 33).
- The "clear advantage" (C2) is carried by few systems on some medical tasks. Of the 11 graph
  systems in Table 9, those above RAG with rerank in accuracy number, novels / medical: 0 / 1
  (fact), 8 / 3 (complex reasoning), 7 / 1 (summarization), 9 / 7 (creative) (reader's count,
  Table 9, p. 20).
- Internal inconsistency: Table 17's RAG row at 56k (64.73, 58.64, 65.75, 60.61), on novels,
  equals Table 3's medical RAG-with-rerank accuracies, not the novel ones (60.92, 42.93, 51.30,
  38.26). With the novel row as the 56k baseline, RAG's fact retrieval goes 60.92, 58.43, 58.04;
  complex reasoning 42.93, 41.33, 43.20; summarization 51.30, 62.06, 62.43; creative generation
  38.26, 52.54, 47.19, so the reported degradation (App. G.5) is not supported. Table 17 does not
  say whether its RAG reranks (reader's observation, Table 3, p. 7, Table 17, p. 28).
- Internal inconsistency: the StructRAG novel row of Table 10 repeats seven of the eight numbers
  of the StructRAG medical row of Table 9 (reader's observation, pp. 20–21).
- Internal inconsistency: Sec. 4.4 gives MS-GraphRAG global "up to 4×10^4" tokens (and 7,800 to
  40,000 across levels) and LightRAG about 10^4; Tables 6-7 give 3.3×10^5 and 10^5 (p. 9).
- Internal inconsistency: Obs. 3 calls RAPTOR's 70.85 the highest novel faithfulness; HippoRAG
  is 71.53 and MS-GraphRAG global 75.15 (Table 3, Table 9, p. 8, p. 20).
- Obs. 5 says medical "reinforces" the level 2-3 trend, but plain RAG has the higher context
  relevance there (85.56, 91.35) (Table 4, p. 8).
- Internal inconsistency: HippoRAG2 with Qwen2.5-14B on medical differs between Table 11
  (64.50, 64.05, 64.71, 60.77) and Table 16 (65.98, 62.62, 64.95, 62.09) (pp. 23, 27).
- Open question: do any of these apply to a few hundred hand-linked notes, where links are
  written rather than extracted?

## Related

- related [[sen2026grep]]: compares grep and vector retrieval inside agent loops.
- related [[skarlinski2024synthesis]]: uses the citation graph and LLM re-ranking over papers.
- related [[xu2025amem]]: LLM-built links between memory notes, retrieved by embedding.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

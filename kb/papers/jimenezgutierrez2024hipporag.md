---
id: jimenezgutierrez2024hipporag
title: "HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models"
authors: [Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su]
year: 2024
venue: NeurIPS 2024
url: https://arxiv.org/abs/2405.14831
arxiv: 2405.14831
doi:
pdf_sha256: 14671c78fc7de99d83bb9e52e2d5b335d4756066925e67df1a25c0e272133aad
tags: [retrieval, knowledge-graph, personalized-pagerank, rag, multi-hop-qa, long-term-memory]
area: memory
area2: llm-agents
status: read
read: 2026-12-05
---

# HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models

<!-- Read: arXiv v3 (14 Jan 2025), PDF pp. 1-10 and 15-31; pp. 11-14 are references (checked only in
     the text layer). The code was not read. -->

## TL;DR

Builds an LLM-extracted open knowledge graph over passages and ranks passages by Personalized
PageRank seeded at the query's entities. In one retrieval step it beats baselines clearly on
2WikiMultiHopQA and slightly on MuSiQue, not on HotpotQA, far cheaper than iterative retrieval.

## Problem

RAG encodes each passage in isolation, so it struggles to join facts across passages; iterative
retrieval helps but is costly and fails when many paths lead from the query (Sec. 1, pp. 1–2).

## Method

- Analogy to hippocampal memory indexing theory: an LLM as neocortex, retrieval encoders as
  parahippocampal regions, a graph with PPR as hippocampus (Sec. 2.1-2.2, pp. 3–4).
- Indexing: per passage, one-shot LLM named-entity recognition, then OpenIE with those entities in
  the prompt, giving noun-phrase nodes and relation edges. Phrase pairs with embedding cosine
  above a threshold get synonym edges. A phrase-by-passage count matrix P records occurrences
  (Sec. 2.3, p. 4, Fig. 9, p. 31).
- Retrieval: the LLM extracts the query's named entities; each is linked to its most similar graph
  node. PPR runs from these query nodes with equal probability, each multiplied by node
  specificity (1 / number of passages the node came from, a local stand-in for IDF). Passage
  scores are the resulting node probabilities multiplied through P (Sec. 2.3, pp. 4–5).
- Setup: GPT-3.5-turbo-1106 at temperature 0 for NER and OpenIE; Contriever or ColBERTv2 as
  encoder; synonym threshold 0.8 and PPR damping 0.5, tuned on 100 MuSiQue training examples
  (Sec. 3.4, p. 6).
- Data: 1,000 validation questions each from MuSiQue (answerable), 2WikiMultiHopQA and HotpotQA,
  over the pooled supporting and distractor passages: 11,656, 6,119 and 9,221 passages
  (Sec. 3.1, p. 5, Table 1, p. 5).
- Graph sizes (nodes / unique triples): 91,729 / 107,448 (MuSiQue), 42,694 / 50,671 (2Wiki),
  82,157 / 98,709 (HotpotQA) (Table 1, p. 5).
- Baselines: BM25, Contriever, GTR, ColBERTv2, Propositionizer, RAPTOR; IRCoT for multi-step.
  Metrics: passage recall@2 and @5, QA exact match and F1 (Sec. 3.2-3.3, p. 5).
- QA reads the top 5 passages with a one-shot chain-of-thought prompt; IRCoT retrieves 10 per step,
  at most 2 steps (HotpotQA, 2Wiki) or 4 (MuSiQue) (App. H, p. 29).
- Uncertainty ensemble (optional variant): when a query-to-node similarity is below a threshold,
  average normalised HippoRAG and dense passage scores (App. F.2, pp. 26–27).

## Assumptions

- A1: The corpus is a set of short text passages from which the retrieval index is built
  (Sec. 2.3, p. 4)
- A2: An LLM can extract usable entities and triples from passages and queries
  (Sec. 2.3, p. 4, App. F, p. 25)
- A3: The facts a question needs are linked through named entities or noun phrases, rather than
  through other context in the query (App. F.2, p. 26)
- A4: Single-turn multi-hop QA over a fixed corpus pooled from 1,000 dataset questions
  (Sec. 3.1, p. 5)
- A5: GPT-3.5-turbo-1106 as the indexing and query LLM, unless a claim names another
  (Sec. 3.4, p. 6)

## Claims

- C1: Single-step recall@2 / @5, HippoRAG (ColBERTv2) vs ColBERTv2: MuSiQue 40.9 / 51.9 vs 37.9 /
  49.2; 2Wiki 70.7 / 89.1 vs 59.2 / 68.2; HotpotQA 60.5 / 77.7 vs 64.7 / 79.3; average 57.4 / 72.9
  vs 53.9 / 65.6 [A1, A2, A3, A4, A5] (Table 2, p. 6)
- C2: HippoRAG beats every single-step baseline on MuSiQue and 2Wiki. Contriever version vs the best
  baseline per column (reader's differences): MuSiQue 41.0 / 52.1, +3.1 / +2.0; 2Wiki 71.5 / 89.5,
  +11.3 / +21.3 (the paper says about 3, 11 and 20). On HotpotQA it is below ColBERTv2
  [A1, A2, A3, A4, A5] (Sec. 4, p. 6, Table 2, p. 6)
- C3: Used as IRCoT's retriever, HippoRAG (ColBERTv2) raises recall@5 over IRCoT + ColBERTv2:
  MuSiQue 57.6 vs 53.7, 2Wiki 93.9 vs 74.4, HotpotQA 83.0 vs 82.0
  [A1, A2, A3, A4, A5] (Table 3, p. 6)
- C4: QA EM / F1 with ColBERTv2 retrieval vs HippoRAG: MuSiQue 15.5 / 26.4 to 19.2 / 29.8; 2Wiki
  33.4 / 43.3 to 46.6 / 59.5; HotpotQA 43.4 / 57.7 to 41.8 / 55.0 (worse); average 30.8 / 42.5 to
  35.9 / 48.1 [A1, A2, A3, A4, A5] (Table 4, p. 7)
- C5: IRCoT with HippoRAG has the best QA scores: EM / F1 21.9 / 33.3, 47.7 / 62.7, 45.7 / 59.2
  (average 38.4 / 51.7) vs IRCoT with ColBERTv2 19.1 / 30.5, 35.4 / 45.1, 45.5 / 58.4 (average
  33.3 / 44.7) [A1, A2, A3, A4, A5] (Table 4, p. 7)
- C6: Single-step HippoRAG is on par with or above IRCoT on average QA (48.1 vs 44.7 F1), though
  below it on HotpotQA (55.0 vs 58.4 F1) and MuSiQue F1 (29.8 vs 30.5)
  [A1, A2, A3, A4, A5] (Sec. 4, p. 7, Table 4, p. 7)
- C7: Online retrieval for 1,000 queries costs $0.1 and 3 minutes for HippoRAG against $1-3 and
  20-40 minutes for IRCoT (ColBERTv2: $0, 1 minute): 10-30 times cheaper and 6-13 times faster
  [A2, A4, A5] (App. G, p. 28, Table 17, p. 28)
- C8: Offline indexing of 10,000 passages takes 60 minutes and $15 with GPT-3.5-turbo-1106,
  against 7 minutes and no API cost for ColBERTv2 or IRCoT; local Llama-3.1 8B / 70B take 120 /
  250 minutes on 4 H100s [A1, A2] (App. G, p. 28, Table 18, p. 28)
- C9: All supporting passages are in the top 5 for 22.4 / 75.7 / 57.9% of MuSiQue / 2Wiki /
  HotpotQA queries with HippoRAG vs 16.1 / 37.1 / 59.0% with ColBERTv2
  [A1, A2, A3, A4, A5] (Table 6, p. 8)
- C10: Replacing LLM OpenIE with REBEL drops average recall@5 from 72.9 to 58.4
  [A1, A3, A4] (Sec. 5.1, p. 7, Table 5, p. 7)
- C11: Llama-3.1-70B indexing matches GPT-3.5 (average R@2 / R@5 57.1 / 72.5 vs 57.4 / 72.9);
  8B is lower (54.4 / 67.8), mostly on 2Wiki [A1, A3, A4] (Sec. 5.1, p. 7, Table 5, p. 7)
- C12: PPR matters: scoring only the query nodes gives average R@2 / R@5 50.7 / 56.2, and adding
  their direct neighbours without PPR 42.2 / 59.2, against 57.4 / 72.9
  [A1, A2, A3, A4, A5] (Sec. 5.1, p. 8, Table 5, p. 7)
- C13: Removing node specificity gives 54.7 / 70.9 (mostly hurting MuSiQue and HotpotQA);
  removing synonym edges gives 56.2 / 70.5 (mostly hurting 2Wiki)
  [A1, A2, A3, A4, A5] (Sec. 5.1, p. 8, Table 5, p. 7)
- C14: Of 100 HippoRAG errors on MuSiQue, 48% come from the NER-only query design dropping
  context, 28% from wrong or missing OpenIE and 24% from PPR
  [A1, A2, A4, A5] (App. F.1, p. 25, Table 11, p. 26)
- C15: GPT-3.5 OpenIE degrades on longer passages: F1 71.8 on the 10 shortest vs 53.9 on the 10
  longest annotated passages [A5] (App. F.4, p. 27, Table 16, p. 28)
- C16: The uncertainty ensemble raises single-step average recall@5 from 72.9 to 74.6 (ColBERTv2),
  with HotpotQA at 80.0, but can lower it, e.g. 2Wiki with Contriever 89.5 to 87.2
  [A1, A2, A4, A5] (App. F.2, pp. 26–27, Table 13, p. 26)
- C17: On a few hand-built "path-finding" questions, where many entities match each clue,
  HippoRAG retrieves the target and ColBERTv2 does not; IRCoT mostly does not (qualitative)
  [A1, A2, A3] (Sec. 5.3, p. 9, App. E, pp. 24–25, Table 10, p. 25)
- C18: New knowledge can be integrated by adding edges to the graph, without repeating a
  summarisation process; no experiment tests incremental updates
  [A1, A2] (Sec. 6.1, p. 9)

## Implementation notes

- PPR is python-igraph's; BM25 is Elasticsearch (source: App. H, p. 29)
- One-shot prompts for passage NER, query NER and OpenIE are printed
  (source: Fig. 7, p. 29, Fig. 8, p. 30, Fig. 9, p. 31)
- IRCoT with HippoRAG replaces IRCoT's BM25 and keeps each passage's best score over a beam search
  (source: App. H, p. 29, footnote 8)
- The ensemble threshold θ is not given (source: App. F.2, p. 26)
- The QA reader model is not named in the setup; GPT-3.5-turbo-1106 is likely
  (source: assumption)
- Code and data: https://github.com/OSU-NLP-Group/HippoRAG, not read (source: footnote 1, p. 1)

## Limitations / open questions

- Components are off the shelf; most errors come from NER and OpenIE; relations don't guide graph
  traversal; OpenIE is less consistent on long documents (Sec. 7, p. 10).
- Scalability beyond these benchmark sizes is not shown (Sec. 7, p. 10).
- Entity-centric extraction ignores contextual cues in the query (App. F.2, p. 26).
- HotpotQA is argued to be a weak multi-hop test because its distractors are weak
  (Sec. 3.1, p. 5, App. B, p. 23).
- Internal inconsistency: online cost is "10-20 times cheaper" in the abstract and "10-30" in the
  text (p. 1, p. 2, p. 28).
- Reader's observation: hyperparameters were tuned on MuSiQue; no repeated runs or error bars.

## Related

- related [[wu2025longmemeval]]: maps HippoRAG onto its indexing, retrieval and reading framework.
- related [[jimenezgutierrez2025nonparametric]]: HippoRAG 2 extends this method with
  query-to-triple linking, LLM triple filtering and passage nodes, and compares against it.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

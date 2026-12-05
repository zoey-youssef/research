---
id: chhikara2025mem0
title: "Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory"
authors: [Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav]
year: 2025
venue: ECAI 2025
url: https://arxiv.org/abs/2504.19413
arxiv: 2504.19413
doi: 10.3233/FAIA251160
pdf_sha256: bec870b657aa73405275a6d8fe27bcd4271799e028bc62986ab9c4cd27a3712d
tags: [agent-memory, long-term-memory, memory-update, knowledge-graph, retrieval]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory

<!-- Read: arXiv v1 (28 Apr 2025), all 23 PDF pages. The ECAI version was not read. -->

## TL;DR

An LLM extracts facts from each message pair and chooses ADD, UPDATE, DELETE or NOOP against
similar memories; a graph variant marks relations invalid instead. On LoCoMo it scores below full
context (J 66.9 / 68.4 vs 72.9), with Mem0 at about a tenth of its p95 latency.

## Problem

LLMs lose information outside the context window; resending the whole history costs tokens and
latency (Sec. 1, pp. 1–3).

## Method

- Mem0 extraction: for each new message pair, an LLM gets an asynchronously refreshed
  conversation summary plus the last m = 10 messages and extracts salient facts from the pair
  (Sec. 2.1, pp. 3–5).
- Mem0 update: for each fact, fetch the top s = 10 similar memories; the LLM picks by tool call
  ADD (nothing equivalent), UPDATE (adds complementary information), DELETE (the memory is
  contradicted) or NOOP (Sec. 2.1, p. 4).
- Algorithm 1: not similar gives ADD, else contradiction gives DELETE, else augmentation gives
  UPDATE, else NOOP. UPDATE replaces the old memory (same id) only if the new fact holds more
  information; DELETE removes the memory (Alg. 1, App. B, p. 21).
- Mem0g (graph): an LLM extracts typed entities and then relation triplets; nodes have a type,
  embedding and creation timestamp, and are reused when embedding similarity exceeds a
  threshold t. A conflict detector finds conflicting relations and an LLM update resolver marks
  obsolete ones invalid rather than removing them, to allow temporal reasoning
  (Sec. 2.2, pp. 5–6).
- Mem0g retrieval: (i) find the query's entities' nodes and collect incoming and outgoing
  relations; (ii) match the query embedding against text encodings of all triplets, keeping
  those over a threshold. Neo4j store (Sec. 2.2, p. 6).
- All LLM steps use GPT-4o-mini (Sec. 2.1, p. 5, Sec. 2.2, p. 6).
- Answer prompts tell the model to read timestamps, prefer the most recent memory on
  contradiction, and answer in under 5-6 words (App. A, pp. 19–20).
- Evaluation: LoCoMo, 10 conversations of about 600 dialogues and 26,000 tokens, about 200
  questions each; single-hop, multi-hop, temporal, open-domain; adversarial excluded for lack
  of ground truth (Sec. 3.1, pp. 6–7).
- Metrics: F1, BLEU-1, and J, a binary LLM judge (mean and std over 10 runs); retrieved context
  tokens (cl100k_base); p50/p95 search and total latency (Sec. 3.2, p. 7, App. A, p. 18).
- Baselines: published LoCoMo, ReadAgent, MemoryBank, MemGPT and A-Mem numbers, a rerun of
  A-Mem at temperature 0, LangMem, Zep's platform, RAG (chunks 128 to 8192 tokens, k = 1 or 2,
  text-embedding-small-3), full context, and ChatGPT memory, which is given all its generated
  memories rather than retrieved ones (Sec. 3.3, pp. 7–9).

## Assumptions

- A1: The task is short-answer QA over long, timestamped two-person conversations (LoCoMo),
  without unanswerable questions (Sec. 3.1, pp. 6–7)
- A2: Quality is measured by a lenient LLM judge that accepts an answer touching the gold
  answer's topic, or by word overlap (App. A, p. 18, Sec. 3.2, p. 7)
- A3: GPT-4o-mini does extraction, update decisions and answering (Sec. 2.1, p. 5,
  Sec. 3.3, p. 8)
- A4: Latency and token figures depend on the deployment and on each baseline's
  implementation as run by these authors (reader's inference, Sec. 3.3, pp. 8–9)
- A5: The conversation fits in the model's context, so full context is a baseline
  (Sec. 3.3, p. 8)
- A6: Question categories are labelled as Mem0 assigns them to LoCoMo questions; other papers'
  labelling may differ (reader's inference, Table 1, p. 9)

## Claims

- C1: Overall J: full context 72.90, Mem0g 68.44, Mem0 66.88, Zep 65.99, best RAG 60.97
  (k=2, 256 tokens), LangMem 58.10, OpenAI 52.90, A-Mem 48.38
  [A1, A2, A3, A4, A5] (Table 2, p. 11)
- C2: Mem0 scores about 26% (relative) above OpenAI memory in J, and Mem0g about 2% above Mem0
  [A1, A2, A3] (Abstract, Table 2, p. 1, p. 11)
- C3: Single-hop J: Mem0 67.13, Mem0g 65.71, next best OpenAI 63.79 (F1 38.72 / 38.09)
  [A1, A2, A3, A6] (Table 1, p. 9)
- C4: Multi-hop J: Mem0 51.15, next LangMem 47.92, Mem0g 47.19; the graph does not help
  [A1, A2, A3, A6] (Table 1, Sec. 4.1, pp. 9–10)
- C5: Temporal J: Mem0g 58.13, Mem0 55.51, next A-Mem rerun 49.91; OpenAI 21.71, which the
  authors put down to missing timestamps in its memories
  [A1, A2, A3, A6] (Table 1, Sec. 4.1, pp. 9–10)
- C6: Open-domain J: Zep 76.60 beats Mem0g 75.71 and Mem0 72.93
  [A1, A2, A3, A6] (Table 1, Sec. 4.1, pp. 9–10)
- C7: p95 total latency: Mem0 1.440 s and Mem0g 2.590 s vs 17.117 s for full context
  [A1, A4, A5] (Table 2, Sec. 4.3, p. 11, p. 13)
- C8: Search latency p50/p95: Mem0 0.148/0.200 s, lowest of all methods; Mem0g 0.476/0.657 s;
  Zep 0.513/0.778; A-Mem 0.668/1.485; LangMem 17.99/59.82 [A1, A4] (Table 2, p. 11)
- C9: Retrieved context per query: Mem0 1,764 tokens, Mem0g 3,616, Zep 3,911, OpenAI 4,437,
  full context 26,031 [A1, A4] (Table 2, p. 11)
- C10: Stored memory per conversation: about 7k tokens (Mem0), 14k (Mem0g), over 600k for Zep's
  graph, vs 26k raw [A1, A4] (Sec. 4.5, p. 14)
- C11: Zep retrieval just after ingestion often failed and was considerably better hours later;
  Mem0 graph construction finishes in under a minute even in the worst case
  [A4] (Sec. 4.5, p. 14)
- C12: No RAG setting reaches Mem0's J; k=1 ranges 36.84 to 50.15 and k=2 48.57 to 60.97
  [A1, A2, A3] (Table 2, p. 11)
- C13: The conclusion claims 5%, 11% and 7% relative gains on single-hop, temporal and multi-hop
  over the best other method; from Table 1's J (reader's arithmetic), single-hop is Mem0 67.13 vs OpenAI 63.79 (+5.2%)
  and multi-hop Mem0 51.15 vs LangMem 47.92 (+6.7%); the 11% matches base Mem0 55.51 vs the A-Mem
  rerun 49.91 (+11.2%), while Mem0g's 58.13 is +16.5% over it
  [A1, A2, A3, A6] (Sec. 5, p. 14, Table 1, p. 9)

## Implementation notes

- m = 10 recent messages, s = 10 similar memories (source: Sec. 2.1, p. 5)
- Node similarity threshold t and the triplet relevance threshold have no stated values
  (source: Sec. 2.2, pp. 5–6)
- Mem0's embedding model, the number of memories retrieved at answer time and the summary
  refresh period are not stated (source: Sec. 2.1, pp. 3–5)
- No extraction or update prompts are given; only judge, answer and ChatGPT prompts
  (source: App. A, pp. 18–20)
- Code: https://mem0.ai/research; not read (source: Abstract, p. 1)

## Limitations / open questions

- Future work: lower Mem0g's latency, hierarchical memory, better consolidation, and domains
  beyond conversation (Sec. 5, pp. 14–15).
- Internal inconsistency: the abstract says the methods beat all existing memory systems in all
  four categories, but Zep leads open-domain J and F1, and LangMem leads multi-hop BLEU-1
  (Table 1, p. 9).
- Internal inconsistency: Fig. 4 labels the best RAG bar (61.0%) "K=2, 8192"; in Table 2 that
  score and its latencies are the 256-token row, and 8192 scores 60.53 (Fig. 4, p. 12).
- The "more than 90%" token saving holds for Mem0 (1,764 of 26,031) but not Mem0g (3,616, about
  86%) (Abstract, Table 2, p. 11; reader's arithmetic).
- Metric description and prompt differ: J is said to assess several dimensions, but the prompt
  is a generous CORRECT/WRONG label (Sec. 3.2, p. 7, App. A, p. 18).
- Reader's observation: the published A-Mem and LoCoMo rows sit under permuted category
  headings. The A-Mem paper's Table 1 (p. 6, gpt-4o-mini) has Multi Hop 27.02/20.09, Temporal
  45.85/36.67, Open Domain 12.14/12.00 and Single Hop 44.65/37.06 (F1/BLEU-1); this table prints
  those under Single Hop, Temporal, Multi-Hop and Open Domain. A-Mem's own text and tables also
  disagree on labels ([[xu2025amem#A6]]), so treat cross-paper LoCoMo category numbers with care
  (Table 1, p. 9).
- Internal inconsistency: the text says OpenAI's temporal scores are below 15%, but only its F1
  and BLEU-1 are; its J is 21.71 (Sec. 4.1, p. 10, Table 1, p. 9).
- Reader's observation: DELETE in Alg. 1 removes the contradicted memory and does not itself add
  the contradicting fact; whether a following ADD happens is not said (Alg. 1, p. 21).
- No ablation of the four operations and no measurement of how often extraction or an update
  decision is wrong; deleted memories leave no history in base Mem0 (reader's observation).
- The authors sell Mem0 and ran the competing systems themselves (reader's observation).

## Related

- uses: LoCoMo (Maharana et al. 2024), no note yet.
- related [[rasmussen2025zep]]: evaluated as a baseline; also invalidates graph facts.
- related [[xu2025amem]]: A-Mem, a baseline.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: rasmussen2025zep
title: "Zep: A Temporal Knowledge Graph Architecture for Agent Memory"
authors: [Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2501.13956
arxiv: 2501.13956
doi:
pdf_sha256: d26f7eb599540e8b14d75e7efda58a07661abbb1b864e58323b5768475a15d42
tags: [agent-memory, knowledge-graph, temporal-validity, retrieval, long-term-memory]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Zep: A Temporal Knowledge Graph Architecture for Agent Memory

<!-- Read: arXiv v1 (20 Jan 2025), all 12 PDF pages. -->

## TL;DR

A memory service whose LLM-built knowledge graph (Graphiti) keeps raw episodes, entities and
dated facts, and closes a contradicted fact's validity instead of deleting it. On LongMemEval_s it
beats full context (71.2% vs 60.2%, gpt-4o) with 1.6k context tokens; on DMR the gain is tiny.

## Problem

RAG mostly serves static document collections; agents need memory over continually changing
conversations and business data, where facts change over time (Sec. 1, pp. 1–2).

## Method

- Graph in three tiers: episode nodes (raw message, text or JSON, kept without loss), semantic
  entity nodes and fact edges, and community nodes summarising clusters of entities; episodic
  edges link episodes to their entities (Sec. 2, p. 2).
- Provenance: episodes and derived semantic edges have two-way indices, so a fact can be traced
  to its source episode and back; not examined in the experiments (Sec. 2.1, p. 3).
- Entities: extracted from the current message with the last n = 4 messages as context, then a
  reflection step against hallucinations. Names are embedded (1024-d); cosine and full-text
  search give candidates and an LLM decides on duplicates, writing a new name and summary.
  Writes use predefined Cypher queries, not LLM-generated ones (Sec. 2.2.1, p. 3).
- Facts: edges between entity pairs, one fact possibly spanning several entities; deduplicated
  by an LLM over a hybrid search restricted to edges between the same entity pair
  (Sec. 2.2.2, p. 3).
- Bi-temporal model: timeline T orders events, T' orders ingestion. Each fact edge holds
  t'_created and t'_expired (system time) and t_valid and t_invalid (when the fact held),
  extracted relative to the message's reference timestamp (Sec. 2.1, p. 2, Sec. 2.2.3, p. 3).
- Invalidation: an LLM compares a new edge with semantically related existing edges; on a
  temporally overlapping contradiction it sets the old edge's t_invalid to the new edge's
  t_valid. Newer ingested information (T') always wins. Old facts stay as history
  (Sec. 2.2.3, p. 3).
- Communities: label propagation, chosen over Leiden because a new node can simply join its
  neighbours' plurality community and update the summary; these drift from a full run, so
  periodic refreshes are still needed (Sec. 2.3, p. 4).
- Retrieval: search (cosine, BM25 full-text, breadth-first over n hops, which can be seeded
  from recent episodes), then rerank (reciprocal rank fusion, MMR, episode-mention frequency,
  node distance, or an LLM cross-encoder), then build a text context of facts with their
  validity dates, entity names and summaries, and community summaries (Sec. 3, pp. 4–5).
- Experiments: history ingested through Zep's APIs; BGE-m3 for embedding and reranking;
  gpt-4o-mini-2024-07-18 builds the graph; gpt-4o-mini or gpt-4o-2024-11-20 answers, plus
  gpt-4-turbo-2024-04-09 for DMR. Only part of the search functionality is used
  (Sec. 4, Sec. 4.1, p. 5).
- DMR: 500 conversations, 5 sessions each, up to 12 messages per session, one question each,
  LLM judge. LongMemEval_s: about 115,000 tokens of history per question, six question types,
  judged by GPT-4o with the benchmark's prompts (Sec. 4.2, Sec. 4.3, pp. 6–7).

## Assumptions

- A1: Memory is built from timestamped messages with a known speaker; the experiments use only
  conversation messages, not business data (Sec. 2.1, p. 2)
- A2: The task is question answering after a whole history has been ingested, scored by an LLM
  judge (Sec. 4, p. 5, Sec. 4.2, Sec. 4.3, pp. 6–7)
- A3: LLM calls extract and resolve entities and facts correctly enough; their error rates are
  not measured (reader's inference, Sec. 2.2, p. 3)
- A4: History is ingested in chronological order, so the fact ingested later is the current one
  when two contradict (reader's inference, Sec. 2.2.3, p. 3)
- A5: The history fits in the answering model's context window, so a full-context baseline
  exists (Sec. 4.3, p. 6)

## Claims

- C1: On DMR with gpt-4-turbo, Zep scores 94.8% vs 94.4% for full conversation, 78.6% for
  session summaries, and the reported 93.4% for MemGPT and 35.3% for recursive summarisation
  [A1, A2, A3, A5] (Table 1, Sec. 4.2, p. 6)
- C2: On DMR with gpt-4o-mini, Zep scores 98.2% vs 98.0% for full conversation and 88.0% for
  session summaries [A1, A2, A3, A5] (Table 1, p. 6)
- C3: DMR is inadequate for evaluating memory: 60 messages per conversation fit in current
  context windows, questions are single-turn fact retrieval and often ambiguously phrased, and
  full-context baselines already score high [] (Sec. 4.2, p. 6)
- C4: On LongMemEval_s, Zep vs full context scores 63.8% vs 55.4% with gpt-4o-mini and 71.2% vs
  60.2% with gpt-4o, stated as 15.2% and 18.5% relative improvements
  [A1, A2, A3, A4, A5] (Table 2, Sec. 4.3.2, p. 7)
- C5: Zep's average context is 1.6k tokens against 115k, and latency is 3.20 s vs 31.3 s
  (gpt-4o-mini) and 2.58 s vs 28.9 s (gpt-4o), about 90% lower, even though only Zep's runs
  include network latency to AWS us-west-2 from a laptop in Boston
  [A2, A5] (Table 2, p. 7, Sec. 4.3, pp. 6–7)
- C6: With gpt-4o, Zep beats full context on five of six question types: preference 56.7 vs
  20.0, temporal reasoning 62.4 vs 45.1, multi-session 57.9 vs 44.3, knowledge update 83.3 vs
  78.2, single-session user 92.9 vs 81.4; it loses on single-session assistant, 80.4 vs 94.6
  [A1, A2, A3, A4, A5] (Table 3, p. 7)
- C7: With gpt-4o-mini, Zep wins on four of six types (preference 53.3 vs 30.0, temporal 54.1
  vs 36.5, multi-session 47.4 vs 40.6, user 92.9 vs 81.4) and loses on single-session assistant
  (75.0 vs 81.8) and knowledge update (74.4 vs 76.9)
  [A1, A2, A3, A4, A5] (Table 3, p. 7)
- C8: Updating communities incrementally by one label-propagation step saves latency and LLM
  calls, but the communities gradually diverge from a full recomputation
  [] (Sec. 2.3, p. 4)
- C9: With gpt-4o-mini, Zep's largest relative gains over full context are on single-session
  preference (77.7%), temporal reasoning (48.2%) and multi-session (16.7%), ahead of
  single-session user (14.1%) [A1, A2, A3, A4, A5] (Sec. 4.3.2, Table 3, p. 7)

## Implementation notes

- n = 4 previous messages as extraction context (source: Sec. 2.2.1, p. 3)
- Prompts for entity extraction, entity and fact resolution, fact extraction and date
  extraction are given; the date prompt sets valid_at to the reference time for present-tense
  facts and forbids inferring dates from related events (source: App. 6.1, pp. 8–10)
- No prompt for the contradiction (invalidation) check is given (source: App. 6.1, pp. 8–10)
- Number of results retrieved: 20 edges and entity nodes in the setup text, "top 10" nodes and
  edges in the DMR paragraph (source: Sec. 4, p. 5, Sec. 4.2, p. 6)
- Which search methods and rerank strategy the benchmark runs combined is not stated; the
  reranker model is BGE-m3 (source: Sec. 4, Sec. 4.1, p. 5)
- Code: Graphiti, github.com/getzep/graphiti; not read (source: Sec. 1, p. 2, p. 11)

## Limitations / open questions

- Single-session-assistant accuracy drops (17.7% gpt-4o, 9.06% gpt-4o-mini; these percentages
  are relative to Zep's score) and needs more work (Sec. 4.3.2, p. 8, Table 3, p. 7).
- Weaker models may not make good use of the temporal data (Sec. 4.3.2, p. 7).
- MemGPT could not be run on LongMemEval, and its DMR number could not be reproduced with
  gpt-4o-mini (Sec. 4.3.1, p. 7, Sec. 4.2, p. 6).
- No existing benchmark tests combining conversations with structured business data
  (Sec. 5, p. 8).
- Internal inconsistency: 71.2 over 60.2 is an 18.3% relative gain, not the stated 18.5%
  (Table 2, p. 7; reader's recomputation).
- No ablation of temporal fields, invalidation, communities, search methods or rerankers, and no
  measurement of how often invalidation or deduplication is wrong (reader's observation,
  Sec. 4, pp. 5–8).
- No error bars or repeated runs; ingestion cost and latency are not reported (reader's
  observation).
- Open question: how is a late-ingested but older fact handled, given that newer ingestion wins?

## Related

- related [[xu2025amem]]: another LLM-built agent memory.
- related [[hu2026memory]]: a survey of agent memory.
- uses [[shinn2023reflexion]]: a reflexion-inspired step checks entity extraction.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

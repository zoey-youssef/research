---
id: sen2026chronos
title: "Chronos: Temporal-Aware Conversational Agents with Structured Event Retrieval for Long-Term Memory"
authors: [Sahil Sen, Elias Lumer, Anmol Gulati, Vamse Kumar Subbiah]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2603.16862
arxiv: 2603.16862
doi:
pdf_sha256: a6a75d611a381ba8e244c77601c21ad4567e39e2e97426c85999a0cea21ae738
tags: [agent-memory, temporal-reasoning, event-extraction, agentic-search, long-term-memory]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Chronos: Temporal-Aware Conversational Agents with Structured Event Retrieval for Long-Term Memory

<!-- Read: arXiv v1 (17 Mar 2026), all 15 PDF pages (pp. 13-14 are references). -->

## TL;DR

Keeps raw turns plus LLM-extracted, dated events in two indexes, and answers with a tool-calling
agent given per-question retrieval guidance. Reports 92.6% (GPT-4o) and 95.6% (Claude Opus 4.6)
on LongMemEval_s; in a 116-question GPT-4o ablation, removing events costs 34.5 points.

## Problem

Graph memories build large structures whatever the query needs; plain turn retrieval has no
structured time for date arithmetic and cross-session aggregation (Sec. 1, pp. 1–2).

## Method

- Event extraction: per session, batches of at most 25 turns with 5 overlapping; an LLM emits
  subject-verb-object events with ISO 8601 start and end datetimes covering every time the event
  could have occurred (relative to the turn's timestamp), and 2-4 paraphrase aliases in other
  words (Sec. 3.1, p. 5).
- Two "calendars": events and raw turns, each embedded with text-embedding-3-large and indexed
  separately (Sec. 3.1, p. 5).
- Dynamic prompting: once per question, Gemini 3 Flash writes 1-5 bullets on what to retrieve,
  added to the agent's system prompt (Sec. 3.2, p. 6).
- Initial retrieval: top 100 turns by cosine, Cohere Rerank v3 to 15, each expanded by one turn
  either side, grouped by session with date headers (Sec. 3.3, p. 6).
- Agent: ReAct loop with vector search and grep over turns and events; it picks k, can filter by
  datetime range; dense results are reranked against the original question
  (Sec. 3.4, pp. 6–7).
- No update or invalidation step: each mention of a changed attribute is its own timestamped
  event, and the agent takes the most recent (reader's observation that there is no such step;
  Sec. 4.3, pp. 9–10).
- Evaluation: LongMemEval_s, 500 questions in six categories, the benchmark's LLM judge;
  temperature 0. Chronos Low answers with GPT-4o, High with Claude Opus 4.6; baseline numbers
  are other systems' reports (Sec. 3.5, Sec. 4, Sec. 4.1, p. 7).

## Assumptions

- A1: History is timestamped multi-session conversation and the question carries its own date
  (Sec. 3.1, p. 5, Sec. 3.3, p. 6)
- A2: Performance is accuracy on LongMemEval_s as scored by its LLM judge
  (Sec. 3.5, p. 7, Sec. 4.1, p. 7)
- A3: The extractor yields correct events and date ranges; its error rate is not measured
  (reader's inference, Sec. 3.1, p. 5)
- A4: When values of an attribute differ, the most recently dated one is the current one
  (Sec. 4.3, pp. 9–10)
- A5: Answering uses frontier commercial models with tool calling (Sec. 4, p. 7)

## Claims

- C1: Chronos Low scores 92.60% vs reported EmergenceMem Internal 86.00, Mastra 84.80,
  Hindsight 83.60, Supermemory 81.60, Zep 71.20 and full context 60.20, and Honcho 90.40 (on
  Claude Haiku 4.5); Hindsight used other actor and judge models
  [A1, A2, A5] (Table 1, Sec. 4.2, p. 8)
- C2: By category, Low scores knowledge update 96.15, multi-session 91.73, single-session
  assistant 100, preference 80.00, user 94.29, temporal 90.23; it trails Honcho on preference
  (90.00), and on user trails EmergenceMem and Mastra (98.57), Supermemory (97.10) and Hindsight
  (95.70) [A1, A2, A4, A5] (Table 1, p. 8)
- C3: Chronos High scores 95.60% vs reported Mastra 92.80, Honcho 92.60, Hindsight 91.40 (other
  judge) and Supermemory 85.20; Honcho, Hindsight and Mastra used Gemini 3 Pro and Supermemory
  GPT-5 [A1, A2, A4, A5] (Table 2, Sec. 4.2, pp. 8–9)
- C4: Over seven answering models accuracy ranges 88.60 (Claude Code Sonnet) to 95.60: GPT-5-mini
  and Claude Sonnet 4.5 94.20, Haiku 4.5 94.00, GPT-5.2 93.80, GPT-4o 92.60
  [A1, A2, A5] (Table 4, App. A, p. 15)
- C5: Ablations on a stratified 116-question subset, Low: full 93.1; no initial retrieval 76.7;
  no dynamic prompting 78.4; no rerank 81.0; no date filter 78.4; grep only 77.6; vector only
  80.2; turns only (no events) 58.6 [A1, A2, A3, A4, A5] (Table 3, Sec. 4.4, pp. 10–11)
- C6: Same ablations, High: full 94.8; no initial retrieval 91.4; no dynamic prompting 94.8; no
  rerank 92.2; no date filter 92.2; grep only 87.1; vector only 83.6; turns only 92.2; the paper
  calls High's performance change more modest, and the vector-only drop is similar (11.2 points,
  12.9 for Low)
  [A1, A2, A3, A4, A5] (Table 3, Sec. 4.4, pp. 10–11)
- C7: Retrieval failures are 1.8% (Low) and 1.6% (High) of the 500 questions, and counting
  errors fall from 2.4% to 0.8%; 1.4% and 1.0% are put down to benchmark problems
  [A1, A2, A5] (Fig. 3, Sec. 4.3, p. 10)
- C8: LongMemEval has reference-answer errors and LLM-judge variability, shown with two example
  questions [A2] (Sec. 3.5, p. 7)
- C9: Low improves on EmergenceMem by 7.67% and on Honcho by 2.43% (relative), against Honcho
  "while using a weaker model" [A1, A2, A5] (Sec. 4.2, p. 8)
- C10: Persistent conversational agents do not need comprehensive knowledge-graph construction for
  long-horizon memory; fine-grained temporal events plus the preserved dialogue suffice
  [A1, A2, A3, A4, A5] (Sec. 6, p. 12)

## Implementation notes

- Rerank candidates k = 100, 15 kept, ±1 turn (source: Sec. 3.3, p. 6)
- The extraction model is only called "efficient small models" (source: Sec. 5, p. 11)
- No prompts for extraction, the meta-prompt or the agent, no step limit and no event schema
  beyond the fields named are given; no code link (source: Sec. 3, pp. 5–7)
- Sec. 3.5 does not name the judge model; the table footnotes imply the official LongMemEval
  GPT-4o judge for all but Hindsight (source: Sec. 3.5, p. 7, Table 1, Table 2, p. 8)

## Limitations / open questions

- Two indexes need more storage; extraction adds indexing cost; two-calendar retrieval adds
  query-time complexity. None is quantified (Sec. 5, p. 11).
- Internal inconsistency: Low's Fig. 3 error bars sum to 8.4% of questions, but 92.60% accuracy
  leaves 7.4%; High's sum to 4.4%, which matches (p. 8, p. 10).
- Internal inconsistency: retrieval failure is called the most common error for both models,
  but for Low counting/arithmetic (2.4%) exceeds it (1.8%) (Fig. 3, p. 10).
- Internal inconsistency: the text says Low matches EmergenceMem on single-session user; the
  table has 94.29 vs 98.57 (Table 1, p. 8).
- Internal inconsistency: the abstract's "15.5% and 22.3%" gains for the other components do not
  reproduce from Table 3 (Low: full over ablated is 14.9% to 21.4% relative); the 58.9% events
  figure does (93.1/58.6) (p. 1, p. 11; reader's recomputation).
- Reader's observation: ablation categories are small (preference n = 7 in 116), the subset's
  scores differ from the full run's, and there are no repeats (Table 3, p. 11).
- Reader's observation: the title claim of temporal awareness rests on recency ordering; stale
  events stay in the index unmarked, and update errors are not analysed.
- Internal inconsistency: the abstract says Low alone surpasses prior approaches under their
  strongest model configurations, but Mastra's 92.80 is above Low's 92.60 and Honcho's 92.60 ties
  it (Abstract, p. 1, Table 2, p. 8).
- Internal inconsistency: the abstract says the evaluation uses 8 LLMs, open and closed source;
  Table 4 has 7 answering models, all closed APIs (p. 1, p. 15).
- Internal inconsistency: moving Low to High is called a halving of counting and arithmetic
  errors; Fig. 3 shows 2.4% to 0.8%, a third (Sec. 4.3, p. 10).
- Internal inconsistency: removing events is said to almost halve accuracy; 93.1 to 58.6 is a 37%
  drop (Sec. 4.4, p. 10, Table 3, p. 11).

## Related

- related [[rasmussen2025zep]]: baseline; invalidates facts at write time, unlike Chronos.
- related [[chhikara2025mem0]]: updates or deletes memories at write time, unlike Chronos.
- related [[sen2026grep]]: Is Grep All You Need?, by overlapping authors.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

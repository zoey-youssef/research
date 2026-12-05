---
id: packer2024memgpt
title: "MemGPT: Towards LLMs as Operating Systems"
authors: [Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2310.08560
arxiv: 2310.08560
doi:
pdf_sha256: 9f674bcff69c86f11c813dcfad613d8841f5f8ed17979e3c4df06a91df7762e0
tags: [agent-memory, memory-hierarchy, function-calling, long-context, retrieval]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# MemGPT: Towards LLMs as Operating Systems

<!-- Read: arXiv v2 (12 Feb 2024), all 13 PDF pages (pp. 9-10 are references). The code and the
     unabridged prompts at research.memgpt.ai were not read. -->

## TL;DR

An LLM pages its own context like an operating system, using function calls to edit a working block
and to search recall and archival stores. With GPT-4 models it far outscores summary-only baselines
on recalling past chats, and solves nested key lookups; on document QA its edge is small.

## Problem

Fixed context windows limit long conversations and the analysis of large documents; longer contexts
are costly and used unevenly (Sec. 1, p. 1).

## Method

- Two memory types: main context (the prompt tokens) and external context (outside the window),
  which must be moved into main context by function calls to be read (Sec. 2, p. 2).
- Main context: read-only system instructions; working context, a fixed-size unstructured text
  block writable only by functions (user facts, persona); and a FIFO queue of messages, system
  messages and function calls, whose first entry is a recursive summary of evicted messages
  (Sec. 2.1, p. 2).
- Recall storage: database of all messages, written by the queue manager, searched by functions.
  Archival storage: read/write database of arbitrary-length text objects
  (Sec. 2.2, pp. 2–3, Fig. 3, p. 3).
- Queue manager: past a warning count (e.g. 70% of the window) it inserts a "memory pressure"
  message so the LLM can save information; past a flush count (e.g. 100%) it evicts messages (e.g.
  50% of the window) and writes a new recursive summary. Evicted messages stay in recall storage
  (Sec. 2.2, p. 3).
- Function executor: completions are parsed as function calls; results and errors are fed back.
  Memory edits and retrieval are self-directed, guided by system instructions and function
  schemas; retrieval is paginated (Sec. 2.3, p. 3).
- Control flow: events (user messages, system warnings, uploads, timers) trigger inference. A
  function can request an immediate follow-up inference (chaining); otherwise the system yields
  until the next event (Sec. 2.4, p. 4, Fig. 3, p. 3).
- Models: gpt-4-1106-preview (128,000), gpt-4-0613 (8,192), gpt-3.5-turbo-1106 (16,385), each as
  baseline and under MemGPT (Sec. 3, p. 4).
- Deep memory retrieval (DMR): Multi-Session Chat (Xu et al.; human-written, five sessions of about
  a dozen messages) plus a sixth session with one question about earlier sessions, written by an
  LLM so that persona summaries don't answer it. Baselines see a lossy summary of the five
  sessions; MemGPT searches the full history. Scored by an LLM judge and ROUGE-L recall
  (Sec. 3.1, pp. 4–5, Sec. 3.1.1, p. 5, App. 6.1.1-6.1.3, pp. 11–12).
- Conversation opener: the agent's first message of a new session, compared by similarity with the
  gold persona labels (SIM-1, SIM-3) and the human opener (SIM-H) (Sec. 3.1.2, p. 5, Table 3, p. 5).
- Document QA: 50 NaturalQuestions-Open questions over a late-2018 Wikipedia dump;
  text-embedding-ada-002 retrieval (pgvector, HNSW) shared by all methods; baselines get the top K
  documents, truncated to fit; an LLM judge also requires the answer to come from a document
  (Sec. 3.2.1, pp. 6–7, App. 6.1.5, pp. 12–13).
- Nested KV retrieval: 140 UUID key-value pairs (about 8k tokens), values that may be keys, 30
  orderings (Sec. 3.2.2, pp. 7–8).

## Assumptions

- A1: The LLM can call functions reliably and follow the memory instructions
  (Sec. 3.2.1, p. 7, Sec. 2.3, p. 3)
- A2: The OpenAI models of Sec. 3, as of that time (Sec. 3, p. 4)
- A3: Correctness is an LLM judge's verdict (Sec. 3.1.1, p. 5, App. 6.1.2, p. 11, App. 6.1.5, p. 12)
- A4: DMR: MSC-style chats of five short sessions, one narrow-answer question about them, against
  baselines that see only a summary (Sec. 3.1, p. 5)
- A5: Document QA with one shared embedding retriever over late-2018 Wikipedia
  (Sec. 3.2.1, pp. 6–7)
- A6: The lookup can be done by repeated text search over exact keys (reader's inference,
  Sec. 3.2.2, pp. 7–8)

## Claims

- C1: DMR accuracy / ROUGE-L recall, baseline to MemGPT: GPT-3.5 Turbo 38.7% / 0.394 to 66.9% /
  0.629; GPT-4 32.1% / 0.296 to 92.5% / 0.814; GPT-4 Turbo 35.3% / 0.359 to 93.4% / 0.827
  [A1, A2, A3, A4] (Table 2, p. 5)
- C2: MemGPT's conversation openers score about as well as, sometimes above, the human openers:
  SIM-1 / SIM-3 / SIM-H are 0.830 / 0.812 / 0.817 (GPT-3.5 Turbo), 0.868 / 0.843 / 0.773 (GPT-4),
  0.857 / 0.828 / 0.767 (GPT-4 Turbo), human 0.800 / 0.800 / 1.000
  [A1, A2] (Sec. 3.1.2, pp. 5–6, Table 3, p. 5)
- C3: On document QA, MemGPT's accuracy does not depend on the number of retrieved documents,
  because it pages through retriever results itself: about 0.72 with GPT-4 or GPT-4 Turbo and
  0.40 with GPT-3.5 (read from the figure) [A1, A2, A3, A5] (Sec. 3.2.1, p. 7, Fig. 5, p. 6)
- C4: Truncating documents to fit more into a fixed context lowers baseline accuracy: GPT-4 peaks
  near 0.70 at 10 documents and falls to about 0.12 at 200; GPT-4 Turbo stays about 0.54-0.68 from
  5 to 200; GPT-3.5 Turbo peaks near 0.56 (read from the figure)
  [A2, A3, A5] (Sec. 3.2.1, p. 7, Fig. 5, p. 6)
- C5: MemGPT's document QA is much worse with GPT-3.5, attributed to its limited function calling,
  and best with GPT-4 [A1, A2, A3, A5] (Sec. 3.2.1, p. 7)
- C6: MemGPT often stops paging through search results before exhausting them, so it does not
  reach the gold document in every case where paging could
  [A1, A5] (Sec. 3.2.1, p. 7)
- C7: Nested KV accuracy at nesting levels 0 to 3: MemGPT with GPT-4 stays at 1.0; MemGPT with
  GPT-4 Turbo is about 1.0, 1.0, 0.7, 0.6; MemGPT with GPT-3.5 about 1.0, 0.2, 0.1, 0.0
  (read from the figure) [A1, A2, A6] (Sec. 3.2.2, p. 8, Fig. 7, p. 7)
- C8: Without MemGPT, all three models reach 0 by 3 nesting levels: GPT-3.5 at level 1 already,
  GPT-4 about 0.9, 0.3, 0.1, 0.0 and GPT-4 Turbo about 1.0, 0.5, 0.2, 0.0
  [A2] (Sec. 3.2.2, p. 8, Fig. 7, p. 7)

## Implementation notes

- Warning, flush and eviction sizes are given only as examples: 70%, 100%, 50%
  (source: Sec. 2.2, p. 3)
- Function set and exact prompts are not in the paper; prompts are abridged, and examples show
  working_context.append and replace, recall_storage.search and archival_storage.search
  (source: Fig. 1-2, p. 2, Fig. 4, p. 4, Fig. 6, p. 6, App. 6.1, p. 11)
- DMR judge is told to be generous: any answer on the gold answer's topic that includes it counts
  (source: App. 6.1.2, p. 11)
- The judge model is not named; GPT-4 is cited as agreeing well with humans
  (source: Sec. 3.1.1, p. 5)
- Code and data: https://research.memgpt.ai, not read (source: Abstract, p. 1)

## Limitations / open questions

- The paper has no limitations section. It reports weak GPT-3.5 function calling, early stopping
  in search, and embedding retrieval often ranking the gold document beyond the first dozen
  (Sec. 3.2.1, p. 7).
- Reader's observation: DMR compares full-history search with a lossy summary only; there is no
  full-context or plain-retrieval baseline, though five short sessions are small (Sec. 3.1.1, p. 5).
- Reader's observation: the DMR question count is not stated, and the opener table has no
  non-MemGPT model baseline; SIM-1 and SIM-3 are not defined (Sec. 3.1, pp. 4–5, Table 3, p. 5).
- Reader's observation: MemGPT's 0.72 on document QA is close to GPT-4's 0.70 at 10 documents,
  and MemGPT with GPT-3.5 (0.40) is below the GPT-3.5 baseline's peak (0.56); 50 questions, no
  error bars (Fig. 5, p. 6).
- Internal inconsistency: nesting levels are said to run from 0 to 4; Fig. 7 shows 0 to 3
  (p. 7, p. 8).
- Internal inconsistency: MemGPT with GPT-3.5 is said to start dropping at 2 levels; Fig. 7 shows
  about 0.2 at level 1 (p. 7, p. 8).
- No component ablation (working context vs recall vs archival), token cost or latency is
  reported (reader's observation).

## Related

- related: rasmussen2025zep (not on main yet): uses MemGPT's DMR as a benchmark and baseline,
  and argues DMR is inadequate.
- related: chhikara2025mem0 (not on main yet): lists MemGPT numbers among its baselines.
- related [[wu2025longmemeval]]: later, larger long-term memory benchmark.
- related: xu2025amem (not on main yet): a later agent memory system.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

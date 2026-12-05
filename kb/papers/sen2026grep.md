---
id: sen2026grep
title: "Is Grep All You Need? How Agent Harnesses Reshape Agentic Search"
authors: [Sahil Sen, Akhil Kasturi, Elias Lumer, Anmol Gulati, Vamse Kumar Subbiah]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2605.15184
arxiv: 2605.15184
doi:
pdf_sha256: 5c72968b6536458cfbe1e7f4d78c83d3794d7c73dd59db5b112c96a0974fd45c
tags: [agentic-search, retrieval, grep, agent-harness, long-term-memory]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Is Grep All You Need? How Agent Harnesses Reshape Agentic Search

## TL;DR

Grep vs vector search inside agent loops on 116 LongMemEval questions, over four harnesses and
five LLMs. With inline results grep beat vector in all 10 harness-model pairs; with file-based
results the order often flipped, and the harness mattered about as much as the retriever.

## Problem

Lexical and dense retrieval had mostly been compared in fixed pipelines, apart from the agent loop
that chooses queries and when to stop. The paper asks how retriever, agent harness, how tool
results reach the model, and added irrelevant text interact (Sec. 1, p. 1).

## Method

- Data: a 116-question "representative" subset of LongMemEval-S, each with oracle sessions plus
  distractor sessions; six categories: knowledge-update, multi-session, single-session-assistant,
  -preference, -user, temporal-reasoning (Sec. 3.1, p. 3).
- Corpus per question: the dialogue turns plus structured temporal events (dates, intervals)
  extracted by the authors' Chronos preprocessing (Sec. 3.2.1, p. 3).
- Grep tool: regex over raw text fields of turns and events, scored by match count; no index
  (Sec. 3.2.2, p. 3).
- Vector tool: turns and events embedded into a per-question index; approximate nearest
  neighbour, then a reranker; the agent chooses k (Sec. 3.2.3, p. 3).
- Harnesses: Chronos (custom, LangChain) with category-dependent prompts and an initial block of
  top-15 vector results before the tool loop; Claude Code, Codex CLI and Gemini CLI calling
  grep/vector wrapper scripts from bash (Sec. 3.3, pp. 3–4).
- Delivery: inline (results into the context) or programmatic (results written to a file that the
  agent must read or search) (Sec. 3.4, p. 4).
- Models: Claude Opus 4.6, Claude Haiku 4.5, GPT-5.4, Gemini 3.1 Pro, Gemini 3.1 Flash-Lite
  (Sec. 3.5, p. 4).
- Score: fraction of questions a GPT-4o grader judges correct, with category-specific rules
  (Sec. 3.6, p. 4).
- Experiment 1: retriever × harness-model × delivery on the full haystack. Experiment 2: cap the
  sessions per question at 5, 10, 20, 30 or full (39–66); oracle sessions are always kept and
  distractors resampled per cap, identically for both retrievers; inline only (Sec. 4, pp. 4–7).

## Assumptions

- A1: The task is long-memory conversational QA over multi-session chat, where answers often rest
  on literal spans (dates, counts, preferences, user facts) (Sec. 5, p. 7)
- A2: The corpus holds per-question dialogue turns plus pre-extracted structured temporal events,
  stored locally (Sec. 3.1, Sec. 3.2.1, p. 3)
- A3: Correctness is a single GPT-4o binary judgement per question (Sec. 3.6, p. 4)
- A4: The results belong to the named model and CLI harness versions of spring 2026, whose internal
  prompting and context handling are opaque (reader's inference, Sec. 2.2.2, p. 2)
- A5: In Chronos rows the agent gets category-conditioned prompts and a top-15 vector block first,
  in grep-only as in other settings (reader's inference, Sec. 3.3.1, pp. 3–4)

## Claims

- C1: Inline, full haystack: grep beats vector for all 10 harness-model pairs; the margin runs from
  1.7 points (Claude Code, Opus 4.6: 76.7 vs 75.0) to 23.3 (Chronos, Flash-Lite: 86.2 vs 62.9)
  [A1, A2, A3, A4, A5] (Table 1, Sec. 4.1.3, pp. 4–5)
- C2: On Chronos, inline grep scores 83.6–93.1% across the five models and inline vector 62.9–83.6%
  [A1, A2, A3, A4, A5] (Table 1, p. 5)
- C3: With file-based delivery, vector beats grep on 5 of the 10 pairs (Chronos Opus; Claude Code
  Opus; Codex GPT-5.4; Gemini CLI Pro and Flash-Lite) and grep stays ahead on the other 5
  [A1, A2, A3, A4, A5] (Table 1, Sec. 4.1.3, pp. 4–5)
- C4: Codex with GPT-5.4 falls from 93.1% (inline grep) to 55.2% (file-based grep), with file-based
  vector at 67.2% and inline vector at 75.9% [A1, A2, A3, A4] (Table 1, p. 5)
- C5: The same model differs by harness: Opus 4.6 inline grep scores 93.1% on Chronos and 76.7% on
  Claude Code, a gap comparable to swapping retrievers within one harness
  [A1, A2, A3, A4, A5] (Table 1, Sec. 4.1.3, pp. 4–5)
- C6: Claude Haiku 4.5 on Claude Code scores 55.2% inline grep, 44.0% inline vector, 37.1%
  file-based grep and 32.8% file-based vector [A1, A2, A3, A4] (Table 1, p. 5)
- C7: In the session-cap sweep, grep accuracy is not monotone in the number of sessions (e.g.
  Claude Code Opus 91.4, 94.0, 95.7, 90.5, 94.0 at 5, 10, 20, 30, full)
  [A1, A2, A3, A4, A5] (Table 2, Sec. 4.2.3, pp. 6–7)
- C8: In the sweep, which retriever leads depends on harness: Claude Code favours grep for Opus and
  Haiku at every cap, Gemini CLI with Gemini Pro favours vector at every cap, and Chronos shows
  crossings [A1, A2, A3, A4, A5] (Table 2, Table 3, Sec. 4.2.3, pp. 6–7)
- C9: Averaged over the plotted runs, accuracy degrades little from 5 sessions to full and grep
  stays above vector (83.6% vs 78.4% at full) [A1, A2, A3, A4, A5] (Fig. 1, p. 6)
- C10: Per category (Chronos, grep-only, full haystack), multi-session is 69.3–83.9% across the
  five models while single-session-assistant is 92.3–100% [A1, A2, A3, A5] (Table 4, p. 9)
- C11: The authors do not claim grep beats vector in general, only that it can win end to end on
  this task distribution and corpus; where evidence is rarely literal (paraphrased scientific
  abstracts, visual documents, code semantics) dense or hybrid retrieval may look different [A1]
  (Sec. 5, p. 7)

## Implementation notes

- The embedding model, reranker, ANN index, chunking beyond "per turn and per event", and decoding
  settings are not named (source: Sec. 3.2.3, p. 3)
- The Chronos preprocessing and agent are described in a separate paper, arXiv 2603.16862, not
  read here (source: Sec. 3.2.1, p. 3)
- No token, cost or latency figures and no repeated runs or error bars are reported
  (source: Sec. 4, pp. 4–7)
- One question is 0.86 points of accuracy at n = 116 (source: assumption, arithmetic on Sec. 3.1)

## Limitations / open questions

- Conclusions are tied to long-memory conversational QA (Sec. 5, p. 7).
- Sweep rows are incomplete: no Codex grep row, Codex vector only at full; neither table prints a
  Codex row. Mid-grid peaks may come from the distractor resample (Sec. 4.2.4, p. 7).
- Internal inconsistency: "full" inline values in Tables 2–3 differ widely from Table 1 for the
  same named setting, unexplained. Chronos Opus is 93.1/83.6 (grep/vector) in Table 1 and
  89.7/92.2 in Tables 2–3; Gemini CLI Flash-Lite is 87.1/67.2 and 70.7/74.1 (Table 1, Table 2,
  Table 3, pp. 5–7). In Table 3, vector leads grep at full on 5 of the 9 pairs (reader's count),
  against 0 of 10 in Table 1.
- Internal inconsistency: Table 4 is described as programmatic tool calling in Sec. 4.1.3 (p. 4)
  and as inline in App. A (p. 9).
- Internal inconsistency: the means of Tables 2–3 at full over the 9 printed rows are 83.6 (grep)
  and 79.0 (vector); Fig. 1 prints 78.4 for vector (reader's arithmetic, Fig. 1, p. 6). The text
  also gives Chronos grep at 5 sessions as 83.2–89.7, while Table 2 has 83.2–89.3 (p. 6).
- The conclusion's "grep consistently yields higher accuracy" (Sec. 6, pp. 7–8) is narrower in the
  tables: it holds for inline delivery in Table 1, not for file-based delivery (C3).
- Open question: with a vector block preloaded in Chronos, how much of its "grep-only" accuracy
  comes from vector retrieval?
- Open question: does any of this hold on a few hundred curated markdown notes, not chat logs?

## Related

- related [[shinn2023reflexion]]: an agent memory kept as plain text in the prompt, without search.
- related [[wang2024voyager]]: retrieves stored skills by embedding similarity.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

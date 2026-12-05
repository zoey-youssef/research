---
id: xu2025amem
title: "A-Mem: Agentic Memory for LLM Agents"
authors: [Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, Yongfeng Zhang]
year: 2025
venue: NeurIPS 2025
url: https://arxiv.org/abs/2502.12110
arxiv: 2502.12110
doi:
pdf_sha256: fec32b521c4a1f793442bf1aeb26139c583078350d1cd4ab8f4eccc54a0694f0
tags: [agent-memory, zettelkasten, memory-linking, retrieval, long-term-memory]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# A-Mem: Agentic Memory for LLM Agents

<!-- Read: arXiv v11 (8 Oct 2025). -->

## TL;DR

An LLM turns each memory into a note (keywords, tags, context), links it to similar notes and
rewrites those neighbours' attributes; retrieval is embedding top-k. On LoCoMo QA it uses about
1.1k-2.5k tokens vs 16.9k for full context, but does not beat it on every GPT category.

## Problem

Existing agent memory systems rely on developer-defined storage structures, fixed operations and,
for graph-based ones, predefined schemas, which limits adaptation (Sec. 1, pp. 1–2).

## Method

- Flat set of atomic notes: content c, timestamp t, LLM keywords K, tags G, contextual
  description X, embedding e, links L (Eq. 1, Sec. 3.1, p. 4). No hierarchy levels; groups of
  linked notes are "boxes", and a note may be in several (Fig. 2, p. 3).
- Construction: an LLM prompt yields K, G, X from content and time (Eq. 2); e encodes
  content, K, G and X concatenated (Eq. 3, p. 4).
- Link generation: take the top-k existing notes by cosine similarity to the new note, then an
  LLM decides which to link (Eq. 4-6, Sec. 3.2, p. 4).
- Memory evolution: for each of those neighbours the LLM decides whether to update its context,
  keywords and tags; the evolved note replaces the old one (Eq. 7, Sec. 3.3, pp. 4–5).
- Retrieval: embed the query, return the top-k notes by cosine similarity (Eq. 8-10, Sec. 3.4,
  p. 5). The Fig. 2 caption adds that notes linked in the same box are accessed too (p. 3).
- Evaluation: LoCoMo (conversations of about 9K tokens, up to 35 sessions; 7,512 QA pairs;
  single-hop, multi-hop, temporal, open-domain, adversarial) and DialSim (TV-show dialogues,
  about 350,000 tokens). Baselines: LoCoMo (whole conversation in the prompt), ReadAgent,
  MemoryBank, MemGPT. Metrics: F1 and BLEU-1, plus ROUGE, METEOR, SBERT similarity
  (Sec. 4.1, pp. 5–6, App. A.1, p. 14).
- all-minilm-l6-v2 embeddings; k = 10 by default, tuned per category and model (Sec. 4.2, p. 6;
  Table 8, p. 18: GPT-4o and 4o-mini use 40 or 50).

## Assumptions

- A1: The task is QA over a long multi-session conversation, scored by word-overlap or
  embedding similarity with a reference answer (Sec. 4.1, pp. 5–6)
- A2: Retrieval k is chosen per question category and per model (Sec. 4.2, p. 6, Table 8, p. 18)
- A3: The writing LLM can produce the structured note, link and evolution outputs; note quality
  and links depend on its capability (Sec. 6, p. 9)
- A4: Memories are text (Sec. 6, p. 9)
- A5: Stored memories are not contradicted or invalidated in a way the answers depend on; no
  mechanism for that is defined or tested (reader's inference, Sec. 3.3, pp. 4–5)
- A6: The per-category column labels in Tables 1, 3 and 5–7 are right as printed; the text gives
  the Temporal column's numbers as Multi-Hop ones (reader's inference, Sec. 4.3, p. 6,
  App. A.3, pp. 15–16)

## Claims

- C1: On LoCoMo, for the four small local models (Qwen2.5 1.5B/3B, Llama 3.2 1B/3B) A-Mem has
  the highest F1 and BLEU-1 in all five categories [A1, A2, A3, A4] (Table 1, Sec. 4.3, p. 6)
- C2: With GPT-4o-mini, F1 for A-Mem vs full-context LoCoMo is: multi-hop 27.02 vs 25.02,
  temporal 45.85 vs 18.41, open-domain 12.14 vs 12.04, single-hop 44.65 vs 40.36, adversarial
  50.03 vs 69.23 [A1, A2, A3, A4, A6] (Table 1, p. 6)
- C3: With GPT-4o, full context beats A-Mem on single-hop (61.56 vs 48.43 F1) and adversarial
  (52.61 vs 36.35); A-Mem leads on multi-hop (32.86), temporal (39.41) and open-domain (17.10)
  [A1, A2, A3, A4, A6] (Table 1, p. 6)
- C4: A-Mem answers with 1,126–2,520 tokens on average across the six models, vs about 16,900
  for full context and MemGPT, which the authors give as an 85–93% reduction
  [A1, A2, A4] (Table 1, Sec. 4.3, pp. 6–7)
- C5: A memory operation costs under $0.0003 with commercial APIs and takes 5.4 s with
  GPT-4o-mini, 1.1 s with Llama 3.2 1B on one GPU [A4] (Sec. 4.3, p. 7)
- C6: On DialSim, A-Mem's F1 is 3.45 vs 2.55 (LoCoMo) and 1.18 (MemGPT), and it leads on all
  six metrics; SBERT similarity is 19.51 vs 15.76 and 8.54 [A1, A3, A4] (Table 2, p. 7)
- C7: Ablation, GPT-4o-mini, F1 (no links or evolution / links only / full): multi-hop 9.65 /
  21.35 / 27.02; temporal 24.55 / 31.24 / 45.85; open-domain 7.77 / 10.13 / 12.14; single-hop
  13.28 / 39.17 / 44.65; adversarial 15.32 / 44.16 / 50.03 [A1, A2, A3, A4, A6]
  (Table 3, Sec. 4.4, p. 7)
- C8: Raising k from 10 to 50 generally improves GPT-4o-mini scores, with gains that plateau and
  sometimes reverse [A1, A3] (Fig. 3, Sec. 4.5, pp. 7–8)
- C9: Retrieval time grows from 0.31 µs at 1,000 memories to 3.70 µs at 1,000,000 (MemoryBank:
  0.24 to 1.91 µs; ReadAgent: 43.62 to 120,069.68 µs), with the same linear memory use for all
  three, 1.46 to 1464.84 MB [] (Table 4, Sec. 4.6, p. 8)
- C10: t-SNE plots show A-Mem's memory embeddings more clustered than without links and
  evolution (qualitative) [A3] (Fig. 4, Sec. 4.7, p. 9)
- C11: With DeepSeek-R1-32B, Claude 3.0 Haiku and Claude 3.5 Haiku, A-Mem beats LoCoMo and
  MemGPT on F1 in all categories except DeepSeek adversarial (27.92 vs MemGPT 30.77)
  [A1, A3, A4, A6] (Table 7, p. 17)

## Implementation notes

- Prompts: note construction asks for at least three keywords and tags and a one-sentence
  context; the evolution prompt's actions are "strengthen" and "update_neighbor", though its JSON
  example lists "strengthen", "merge", "prune" (source: App. B.1-B.3, pp. 19–20)
- The link-generation prompt shown only asks whether the memory should be evolved
  (source: App. B.2, p. 19)
- The k used for link and evolution neighbours is not stated (source: Sec. 3.2, p. 4)
- Whether evolution may change the raw content c is not said; Eq. 7 text names context,
  keywords and tags only (source: Sec. 3.3, pp. 4–5)
- No version history, source pointer or invalidation for rewritten notes is described
  (source: Sec. 3, pp. 3–5)
- Code: github.com/WujiangXu/AgenticMemory (benchmark) and WujiangXu/A-mem-sys; not read
  (source: Abstract, p. 1)

## Limitations / open questions

- Organisation quality depends on the underlying LLM; text only (Sec. 6, p. 9).
- No error bars or significance tests, because of API cost (p. 25).
- Internal inconsistency: the text's "multi-hop" examples are the numbers in the tables'
  Temporal columns (ROUGE-L 44.27 vs 18.09 with 4o-mini, 27.23 vs 4.68 with Qwen2.5 1.5B), so
  the "at least two times better on multi-hop" claim does not match Table 1's Multi Hop column;
  category labels may be swapped. Claims above follow the tables' labels (Sec. 4.3, p. 6,
  App. A.3, pp. 15–17).
- Internal inconsistency: App. A.3 says A-Mem beats all baselines on all metrics for non-GPT
  models, but for Qwen2.5 3B open-domain MemGPT is higher on ROUGE-2 (1.90 vs 1.51) and ROUGE-L
  (7.90 vs 7.51), with A-Mem's values bolded (Table 5, p. 16).
- Internal inconsistency: the text gives about 1,200 tokens per operation, while GPT-4o-mini's
  average token length is 2,520 (Table 1, Sec. 4.3, pp. 6–7).
- k is tuned per category with no stated validation split, and at k = 10 GPT-4o-mini's scores
  are much lower in several categories (Fig. 3, p. 8; reader's observation).
- The ablation has no "evolution without links" row, so evolution is only measured on top of
  links (Table 3, p. 7; reader's observation).
- DialSim scores are very low for every method (F1 under 4) (Table 2, p. 7).
- Open question: how often does an LLM rewrite of a neighbour introduce errors? Not measured.

## Related

- related [[shinn2023reflexion]]: stores LLM-written text from past trials, without links.
- related [[zhao2024expel]]: distils experience into a flat list of LLM-written insights.
- related [[wang2024voyager]]: embedding-keyed retrieval of LLM-described entries.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

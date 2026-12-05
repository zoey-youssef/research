---
id: huang2026harness
title: "Harness the Memory: A Holistic Evaluation of Memory Substrates in Memory Agents"
authors: [Wei-Chieh Huang, Weizhi Zhang, Yuchen Wu, Yankai Chen, Eric Hanchen Jiang, Wooseong Yang, Yiwei Yang, Henry Peng Zou, Hanrong Zhang, Ying Nian Wu, Haolun Wu, Kai-Wei Chang, Philip S. Yu, Xue Liu, Aylin Caliskan]
year: 2026
venue: NeurIPS 2026 Evaluations and Datasets
url: https://arxiv.org/abs/2608.15008
arxiv: 2608.15008
doi:
pdf_sha256: 45ad40d11259ee3955c5a4b2cfee268bc4fa9305ee1b1b233c06a166295f231a
tags: [agent-memory, benchmark, evaluation, retrieval, cost-accounting, llm-judge]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Harness the Memory: A Holistic Evaluation of Memory Substrates in Memory Agents

<!-- Read: arXiv v2 (4 Nov 2026), all 54 PDF pages (pp. 11-18 are references). -->

## TL;DR

Runs 11 memory methods in one harness (3 backbones, 4 benchmark suites, 26 metrics, including
write, read and management LLM costs). No method wins everywhere: a graph leads long dialogue QA,
other designs lead agentic tasks, and deeper retrieval helps QA but hurts ALFWorld.

## Problem

Of 52 surveyed memory systems, 62% of benchmark uses are LoCoMo or LongMemEval, only 21% report
any efficiency metric and 81% use GPT backbones (Sec. 1, p. 2, App. A.2, p. 19).

## Method

- Substrates, each with representation, write, read and management (Table 4, App. B, pp. 21-26):
  M1 dense and M2 BM25 indices (no management); M3 gist index (ReadAgent; text de-dup);
  M4 linked notes (A-Mem; rewrites neighbours); M5 entity-relation graph plus chunk vectors
  (LightRAG; periodic batch rebuild); M6 summary tree (RAPTOR; de-dup and decay of superseded
  summaries); M7 distilled strategies (ReasoningBank; merge or prune; agentic only); M8 skill
  bundles (MemSkill; merge, prune, cap 12); M9 LoRA adapter (not on Gemma); M10 full context
  (drops oldest); M11 episode re-prefill at 25% budget (EpiCache).
- M8 and M11 approximate their references: M8 replaces the trained controller with a zero-shot
  LLM over all bundles; M11 re-prefills utterances instead of editing the KV cache
  (Sec. 2, p. 4, App. B.3-B.4, pp. 25-26).
- Fixed frame: Qwen3-8B, Qwen3-32B-AWQ, Gemma-4-26B; GPT-4o-mini as auxiliary LLM and judge;
  text-embedding-3-small; 500-word chunks; temperature 0; other settings from each reference,
  no per-benchmark tuning; M1, M2, M4 and M6 read k = 10 on LoCoMo (App. B.2, pp. 22-23,
  Table 6, p. 24).
- Benchmarks: LoCoMo (1,986 questions); MemoryAgentBench accurate retrieval (labelled LME-S,
  300 questions over five histories of about 355K tokens), long-range understanding (LRU,
  detective_qa), test-time learning (TTL, icl_banking77), conflict resolution (CR,
  factconsolidation_sh_6k); ALFWorld unseen (134 tasks, shared bank of 100 successes and 100
  failures); BigCodeBench-Hard (148 tasks).
  M10 is omitted from both agentic benchmarks (Sec. 3, pp. 4-5, App. C.1, p. 27,
  App. F.2, p. 40).
- Mem0, Zep and MemGPT are not in the main comparison (App. B.5, p. 26).
- Scores below: P4 is the judge's share correct; TSR is ALFWorld task success.

## Assumptions

- A1: Substrates run with their reference hyperparameters in a shared harness, so retrieved
  token budgets differ between them (App. B.2, pp. 22-23)
- A2: These three backbones, with GPT-4o-mini as memory writer and manager (Sec. 3, p. 5)
- A3: QA scores come from a GPT-4o-mini judge that sees only question, gold and answer
  (App. D.2, p. 32)
- A4: Main tables are single greedy runs (App. D.4, p. 34)
- A5: User-centric histories are written in full before any question; no benchmark tests
  deletion or self-correction of stored memory (App. C.3, pp. 28-30)
- A6: Latency and wall clock are for vLLM on 4 H200 GPUs plus an API auxiliary LLM
  (App. D.3, p. 33)
- A7: M8 and M11 stand for harness approximations of MemSkill and EpiCache, not the reference
  systems (Sec. 2, p. 4, App. B.3-B.4, pp. 25-26)
- A8: Agentic memory is a pre-built offline bank (100 successes and 100 failures for ALFWorld, a
  cross-task pool for BigCodeBench-Hard), not memory the agent accumulates
  (App. C.1, p. 27, App. C.3, pp. 29-30)
- A9: One shared encoder (text-embedding-3-small) and 500-word chunks, with no chunk-size sweep
  (App. B.2, pp. 23-24)

## Claims

- C1: M5 has the best P4 on LoCoMo and LME-S on all three backbones: LoCoMo 0.648, 0.683, 0.719
  and LME-S 0.537, 0.627, 0.667 (8B, 32B, Gemma) [A1, A2, A3, A4, A9] (Table 1, p. 6)
- C2: On other capabilities the P4 (judge) leader changes: LRU M10 0.676 (8B), M3 0.775 (32B) and
  0.720 (Gemma); TTL M3 0.640 (8B) and 0.850 (32B), M1 and M8 0.770 (Gemma); CR M5 0.440 (8B), M8
  and M11 0.320 (32B), M5 0.550 (Gemma). Under SubEM, MAB's native metric, M8 leads TTL on all
  three (0.960, 0.940, 0.950), M5 leads CR on all three (0.500, 0.440, 0.660), and M1 and M2 lead
  LRU on Gemma (0.662, where M3 has 0.352)
  [A1, A2, A3, A4, A5, A7, A9] (Table 1, Sec. 4.1, pp. 5-6, App. F.2, p. 40, Table 19, p. 43)
- C3: M5's judge lead does not show on other metrics: LoCoMo recall@k is 0.455, the lowest of
  those with a retrieval set (M6 0.797, M1 0.696), and its LME-S substring match is within 0.02
  of M1 [A1, A2, A3, A4, A9] (Table 16, Table 19, p. 40, p. 43)
- C4: ALFWorld TSR leaders: M11 11.9 (no memory 5.7) on 8B; M7 32.1 (22.4) on 32B; M1, M3, M6
  10.4 (7.5) on Gemma. Only M7 vs M2 on 32B is tested: 32.1 [24.6, 40.3] vs 21.6 [14.9, 29.1],
  McNemar p = 0.016; the authors make no claim that M7 beats M1
  [A1, A2, A4, A7, A8] (Table 2, Table 10, p. 7, p. 34, App. E.1, p. 35)
- C5: BigCodeBench-Hard Pass@1 leaders: M5 15.5 on 8B (no memory 8.1), M2 19.6 on 32B (17.6),
  M5 20.9 on Gemma (14.2); the authors read these small gaps as descriptive
  [A1, A2, A4, A8] (Table 2, Sec. 4.2, p. 7)
- C6: Deeper retrieval helps LoCoMo (8B: k = 20 beats k = 1 for every swept substrate) and hurts
  ALFWorld (32B: M7 falls about 7 points from k = 1 to 5; M1 and M2 drop below no memory)
  [A2, A3, A4, A8, A9] (Fig. 4, Sec. 5.2, pp. 8-9)
- C7: An attention probe (8B, M1) shows larger k moving attention from task context to retrieved
  text on both tasks, consistent with, not a test of, C6's drop; from k = 1 to 5 on ALFWorld
  Context only goes 0.19 to 0.17, while Retrieved goes 0.34 to 0.44, mostly from System (0.11 to
  0.07) and Cue (0.36 to 0.32) [A2] (Fig. 5, Sec. 5.2, p. 9)
- C8: On CR (32B), from 6K to 262K tokens M8 rises 0.32 to 0.51 and M5 0.31 to 0.47, M10 0.27 to
  0.48, M9 stays 0.17-0.22; M8 latency grows from about 1 s to 98 s, M4, M5, M10 reach 60-75 s,
  and flat indices stay under 10 s [A1, A2, A3, A4, A6, A7] (Fig. 6, Sec. 5.3, pp. 9-10)
- C9: On CR, M4's judge score is not depressed (P4 0.290 vs M1 0.300 on 32B; 0.460, equal to M1
  and M2, on Gemma), but its substring match is 0.140 (32B) and 0.080 (Gemma), which the authors
  put down to evolved notes not keeping the serial-number recency cue; on Gemma M11's is lower
  still (0.050), and the SubEM collapse could be answer form (reader's inference)
  [A1, A2, A3, A4, A5] (Table 1, p. 6, App. F.2, p. 40, Table 19, p. 43)
- C10: Per-query latency on LME-S (32B): M2 7.31 s, M1 12.0, M5 194, M4 234; M4 scores below M2
  (0.490 vs 0.497). M4 spends most of its run time writing
  [A1, A2, A3, A6] (Table 1, Sec. 5.1, p. 6, p. 9)
- C11: On LoCoMo, LLM tokens across phases: M1, M2 none; M6 0.51M; M8 4.64M; M4 7.75M (3.16M of
  it management); M3 8.54M; M5 50.8M (13,840 calls) [A1, A2] (Table 18, p. 41)
- C12: Mem0, Zep and MemGPT on a full LoCoMo run took 8,984, 7,624 and 2,739 auxiliary calls and
  11.8, 23.1 and 16.3 h, against about 10 minutes for BM25
  [A2, A6] (Table 7, App. B.5, p. 26)
- C13: Fresh judge calls agree with the production labels 95.8% (kappa 0.89), GPT-4.1-mini
  92.6%, GPT-4.1-nano 91.0%, GPT-5-nano 83.6% (0.67), on 595 label-balanced answers; no human
  or other-provider check; rankings were not recomputed under the other
  judges, and four-judge kappa is lowest on LoCoMo (0.68, vs 0.89 on LME-S, 0.76 on CR)
  [A3] (Table 11, App. E.2, pp. 35-36)
- C14: Reruns reproduce M2 and M10 exactly and other substrates within 0.02
  [A2] (App. E.1, p. 35)
- C15: A per-query router (LoCoMo, 8B) reaches 0.671 vs 0.648 for the best fixed method
  (p = 0.032), but 0.661 (p = 0.22) with conversation-grouped folds and 0.649 leaving one
  conversation out; a per-instance oracle reaches 0.93
  [A1, A2, A3, A4] (Table 12-13, App. E.3, pp. 36-37)
- C16: Choosing a substrate per regime beats any fixed one, an in-sample comparison
  [A1, A2, A3, A4] (App. E.3, p. 37)
- C17: On MemoryArena (8B), where later sessions depend on earlier ones, all methods score low:
  best maths success 0.225 (M10), BM25 baseline 0.150; travel soft progress 2.6-4.0%
  [A2, A4] (Table 15, App. E.5, pp. 38-39)
- C18: On Qwen3-32B the QA and agentic latency-quality Pareto frontiers share no substrate: M5 tops
  QA at 10-30 times the baseline latency, while the agentic frontier ends at M2 on
  BigCodeBench-Hard (+2.0% at 1.28 times overhead) and at M9 (+7.5% at 1.05 times) and M7 (+9.7%
  at 1.34 times) on ALFWorld; on BigCodeBench-Hard M5, M9 and M11 pay 3.7-8.0 times the overhead
  and land below no memory (-1.4% to -4.1% Pass@1)
  [A1, A2, A3, A4, A6, A7, A8, A9] (Fig. 3, Sec. 5.1, pp. 8-9)
- C19: With an ideal per-instance selector, two substrates add 0.098-0.123 coverage over the best
  single one on the three dialogue benchmarks and 7.5 points on each agentic one; three close the
  whole gap to the full pool on BigCodeBench-Hard and MAB CR; M4, never a per-model leader, enters
  the LoCoMo, ALFWorld and BigCodeBench-Hard portfolios
  [A1, A2, A3, A4, A7, A8, A9] (App. E.4, Table 14, p. 38)

## Implementation notes

- Greedy decoding, top-p 1.0, at most 512 new tokens, seed 42 (source: App. B.2, p. 22)
- LoRA rank 8; M11 keeps 4 episodes at 25% of utterances; M4 consolidates every 100 evolutions
  (source: Table 6, p. 24)
- M6 builds its tree at the first read, which inflates its mean latency
  (source: App. B.3, p. 25, App. F.2, p. 42)
- Judge templates and prompts are only in the code, https://github.com/Jasonya/SubMem; not read
  (source: App. D.2, p. 32)

## Limitations / open questions

- Mem0, Zep and MemGPT are outside the comparison, so M3 and M5 are not results for them; M8 and
  M11 are approximations; a shared harness can disadvantage methods with their own controllers
  (App. B.5, p. 26, App. H, p. 53).
- The judge is also the memory writer, checked only against same-provider judges
  (App. H, p. 53).
- No chunk-size sweep (App. B.2, p. 24).
- CR signals recency by serial numbers, not dates (App. C.3, p. 29).
- Reader's observation: CR scores are low for every method (best P4 0.55), and update or
  invalidation behaviour is never inspected directly, only through answers.
- Reader's observation: most between-method differences have no significance test.

## Related

- related [[rasmussen2025zep]]: excluded from the main comparison; cost reported.
- related [[chhikara2025mem0]]: excluded likewise; source of the binary judge rubric.
- related [[jimenezgutierrez2025nonparametric]]: another graph memory; not one of the 11.
- uses [[xu2025amem]]: A-Mem, as M4.
- related [[hu2026memory]]: a survey it cites; its external/internal partition is instead taken
  from another survey (Huang et al., ref. [17]; App. B.1, p. 21).
- related [[wang2024voyager]]: a skill library, an instance of distilled procedural memory.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

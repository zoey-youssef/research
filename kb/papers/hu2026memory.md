---
id: hu2026memory
title: "Memory in the Age of AI Agents: A Survey"
authors: [Yuyang Hu, Shichun Liu, Yanwei Yue, Guibin Zhang, Boyang Liu, Fangyi Zhu, Jiahang Lin, Honglin Guo, Shihan Dou, Zhiheng Xi, Senjie Jin, Jiejun Tan, Yanbin Yin, Jiongnan Liu, Zeyu Zhang, Zhongxiang Sun, Yutao Zhu, Hao Sun, Boci Peng, Zhenrong Cheng, Xuanbo Fan, Jiaxin Guo, Xinlei Yu, Zhenhong Zhou, Zewen Hu, Jiahao Huo, Junhao Wang, Yuwei Niu, Yu Wang, Zhenfei Yin, Xiaobin Hu, Yue Liao, Qiankun Li, Kun Wang, Wangchunshu Zhou, Yixin Liu, Dawei Cheng, Qi Zhang, Tao Gui, Shirui Pan, Yan Zhang, Philip Torr, Zhicheng Dou, Ji-Rong Wen, Xuanjing Huang, Yu-Gang Jiang, Shuicheng Yan]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2512.13564
arxiv: 2512.13564
doi:
pdf_sha256: 10de3c050903bfa1113c9a954380e2786f42d25a9ea24478bf6cc69fef2e2b42
tags: [survey, agent-memory, memory-taxonomy, forgetting, retrieval]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Memory in the Age of AI Agents: A Survey

<!-- Read: arXiv v2 (13 Jan 2026), subtitle "Forms, Functions and Dynamics". PDF pp. 1-77 read;
     pp. 78-107 are references. Claims are the survey's own statements, not re-checked against
     the works it cites. -->

## TL;DR

Survey of LLM-agent memory by form (token-level, parametric, latent), function (factual,
experiential, working) and dynamics (formation, evolution, retrieval), with benchmark and
framework tables. It reports no comparative results or error rates.

## Problem

Work called "agent memory" differs in aims, implementations and assumptions, and long/short-term
taxonomies no longer cover it (Abstract, p. 1, Sec. 1, p. 5).

## Method

- Formalism: a memory state M updated by formation F and evolution E, read by retrieval R, with
  no imposed internal structure (Sec. 2.2, pp. 7–8).
- Forms (Sec. 3, pp. 12–31):
  - Token-level: discrete, inspectable units outside the weights; flat (1D, no links), planar
    (2D: one layer of graph, tree or table) or hierarchical (3D: linked layers) (pp. 13–22).
  - Parametric: in the model's own weights, or in added modules such as adapters (pp. 22–25).
  - Latent: hidden states, KV caches, embeddings; generated, reused or transformed (pp. 26–29).
- Functions (Sec. 4, pp. 31–46):
  - Factual (user facts; environment facts such as documents, code, shared team state).
  - Experiential: cases (raw episodes), strategies (insights, workflows, patterns), skills
    (code, APIs, MCP tools), and hybrids.
  - Working: single-turn input condensation; multi-turn state consolidation, hierarchical
    folding and planning.
- Dynamics (Sec. 5, pp. 46–65):
  - Formation: semantic summarization, knowledge distillation, structured construction, latent
    representation, parametric internalization (Table 7, p. 49).
  - Evolution: consolidation (local merge, cluster fusion, global integration), updating
    (external store or model editing), forgetting (by time, access frequency or importance).
  - Retrieval: timing and intent, query decomposition or rewriting, search (lexical, semantic,
    graph, generative, hybrid), re-ranking/filtering and compression (Fig. 10, p. 61).
- Resources: Table 8 lists 40 benchmarks (26 memory or lifelong oriented, 14 other); Table 9
  lists 25 framework rows, 8 with a named evaluation benchmark (reader's counts, pp. 66, 68).
- No literature search or inclusion protocol is described (reader's observation, Sec. 1,
  pp. 4–6).

## Assumptions

- A1: Scope is memory serving an agent's persistent, evolving behaviour; KV-cache management and
  architecture changes for long context alone are excluded as "LLM memory" (Sec. 2.3.1,
  pp. 9–10)
- A2: The boundary with RAG and context engineering is blurred, drawn mainly by task domain and
  persistence (Sec. 2.3.2, Sec. 2.3.3, pp. 10–12)
- A3: Statements about what a method or class does rest on the cited works, without new
  experiments by the authors (reader's inference, Sec. 3, Sec. 4, Sec. 5)

## Claims

- C1: Token-level memory is the most common form and has the most work; being explicit, it is
  transparent, editable and traceable to concrete units [A1, A3] (Sec. 3.1, p. 13, Sec. 3.4,
  p. 30)
- C2: Flat memory is cheap to append or prune, but relevance depends on retrieval quality, and
  redundancy and noise accumulate as it grows [A3] (Sec. 3.1.1, p. 20)
- C3: Planar (single-layer graph or tree) memory supports traversal beyond similarity search,
  but puts everything in one module and has high construction and search costs
  [A3] (Sec. 3.1.2, p. 21)
- C4: Hierarchical memory supports queries within and across abstraction levels, but its
  complexity challenges retrieval efficiency, and keeping every memory meaningful and choosing
  the layout remain hard [A3] (Sec. 3.1.3, p. 22)
- C5: Internal parametric memory adds no inference overhead but needs retraining to update, which
  is costly and prone to forgetting; added modules allow modular updates and rollback, with only
  indirect influence on the model [A3] (Sec. 3.2, pp. 24–25)
- C6: Latent memory is compact but not human-readable; generating or transforming it can lose
  information, and generated states can drift or accumulate errors over read-write cycles
  [A3] (Sec. 3.3, pp. 28–29, Sec. 5.1.4, p. 54)
- C7: Summarization loses detail, limiting evidence-critical use; structured construction helps
  relational queries but has rigid schemas and typically high extraction and maintenance cost
  [A3] (Sec. 5.1.1, p. 50, Sec. 5.1.3, p. 53)
- C8: Simply appending new entries ignores dependencies, contradictions and temporal validity;
  hence consolidation, updating and forgetting [A1, A3] (Sec. 5.2, p. 55)
- C9: Consolidation reduces redundancy but can smooth away outliers and exceptions
  [A3] (Sec. 5.2.1, p. 57)
- C10: External updating has moved from LLM-chosen replace/delete, which erases history, to
  marking conflicting facts invalid by timestamp (Zep), to a fast online write with offline
  merging and conflict resolution, to learned update policies [A3] (Sec. 5.2.2, pp. 57–58)
- C11: The key update problem is stability versus plasticity: when to overwrite and when to
  treat new information as noise; wrong updates degrade knowledge and reasoning
  [A3] (Sec. 5.2.2, p. 58)
- C12: Forgetting limits noise and delay, but pruning, e.g. least-recently-used, can drop rare
  essential knowledge, so many systems avoid deleting some memories when storage allows
  [A3] (Sec. 5.2.3, pp. 58–59)
- C13: Semantic top-k is the default retrieval in most agentic memory frameworks and often
  brings noise and spurious recall; lexical matching is precise but misses rephrasings; hybrids
  combine them [A3] (Sec. 5.3.3, pp. 63–64)
- C14: Letting the agent decide when to retrieve risks a silent failure: it overrates its own
  knowledge, does not retrieve, and may hallucinate [A3] (Sec. 5.3.1, p. 61)
- C15: Open (retrieval vs generation): the authors expect memory generated on demand to grow in
  importance and ask that it adapt to context, fuse heterogeneous signals and be learned
  [A1] (Sec. 7.1, pp. 69–70)
- C16: Open (automation): systems still rest largely on hand-made rules or narrow objectives;
  proposed are memory operations as the agent's own tool calls and self-organising structures
  [A1, A3] (Sec. 7.2, p. 70)
- C17: Open (RL): the authors expect fully RL-driven memory, designing its own formats and
  covering formation, evolution and retrieval, to be the next stage; current RL work covers
  parts of the lifecycle [A1] (Sec. 7.3, pp. 71–72)
- C18: Open (multimodal, multi-agent): no system gives truly omnimodal memory; naive shared
  memory suffers clutter, write contention and no role or permission control
  [A1, A3] (Sec. 7.4, Sec. 7.5, p. 73)
- C19: Open (world models): the authors see a shift from fixed buffers to actively maintained
  state, via fast/slow dual systems and active memory policies [A1] (Sec. 7.6, p. 74)
- C20: Open (trust): privacy, explainability and hallucination robustness; users cannot yet
  trace which memories were retrieved or how they shaped output, and the authors envision
  version-controlled, auditable memory [A1, A3] (Sec. 7.7, pp. 75–76)
- C21: Open (cognition): most systems retrieve stored text verbatim; the authors propose offline
  "sleep-like" consolidation, active forgetting and reconstructive memory
  [A1, A3] (Sec. 7.8, p. 76)
- C22: The survey argues that long/short-term taxonomies no longer capture the diversity and
  dynamics of agent memory, and proposes classifying it by form (token-level, parametric,
  latent), function (factual, experiential, working) and dynamics (formation, evolution,
  retrieval) [A1] (Abstract, p. 1, Sec. 1, p. 5)

## Implementation notes

- Nothing here is a method to implement; for a given mechanism go to the cited paper
  (source: assumption)
- Method lists per category are Tables 1–7 and Figs. 9–10 (source: pp. 15–61)
- Reading list kept by the authors: github.com/Shichun-Liu/Agent-Memory-Paper-List, not read
  (source: p. 1)

## Limitations / open questions

- No benchmark scores, error rates, costs or head-to-head comparisons; Table 8 gives features
  and sizes only (reader's observation, Sec. 6, pp. 65–69).
- Provenance and staleness get no category of their own; they appear in passing under updating,
  environment memory and trust (reader's observation, pp. 36, 57–58, 75).
- Check citations before reuse: p. 58 cites ROME as "Tan et al., 2025b" and MemoryLLM as
  "Xu et al., 2025c" (the key used for A-Mem); pp. 49 and 54 give ROME as Meng et al. and p. 49
  gives MemoryLLM as Wang et al. (reader's observation).
- Tension: latent memory is said to encode with "minimal information loss" (Sec. 3.4, p. 31),
  while C6 reports information loss (reader's observation).
- The claim that active memory management "significantly outperforms" static retrieval cites no
  study (Sec. 7.6.2, p. 74).
- Table 9 has two rows named ReMe (p. 68).
- Open question for a research-note store: which update rule keeps claims correct, and how
  would one measure it? The survey names the problem (C11) but no metric.

## Related

- related [[xu2025amem]]: surveyed here as planar, note-and-link token-level memory.
- related [[xiang2026graphs]]: measures when graph indexes beat chunk retrieval.
- related [[sen2026grep]]: measures lexical against vector retrieval inside agent loops.
- related [[zhao2024expel]]: surveyed here as case-plus-insight experiential memory.
- related [[wang2024voyager]]: surveyed here as skill memory stored as code.
- related [[shinn2023reflexion]]: surveyed here as insight memory from self-reflection.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

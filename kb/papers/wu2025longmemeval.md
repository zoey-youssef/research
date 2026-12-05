---
id: wu2025longmemeval
title: "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory"
authors: [Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu]
year: 2025
venue: ICLR 2025
url: https://arxiv.org/abs/2410.10813
arxiv: 2410.10813
doi:
pdf_sha256: 05c5d055201466a241a56e082cdd02d39ad566fa04b3804891983e4e069a3fda
tags: [agent-memory, benchmark, long-term-memory, retrieval, llm-judge]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory

<!-- Read: arXiv v2 (4 Mar 2025), headed "Published as a conference paper at ICLR 2025", all 28 PDF
     pages (pp. 11-16 are statements and references). The released data and code were not read. -->

## TL;DR

A benchmark of 500 curated questions over long user-assistant chat histories (about 115k or 1.5M
tokens), judged by GPT-4o. Long-context LLMs and commercial memory assistants lose much accuracy;
round-level memory, fact-expanded keys, time filtering and extract-then-answer reading help.

## Problem

Earlier long-term memory benchmarks use human-human or non-task-oriented chats, short histories of
fixed length, and do not cover recall of assistant-provided information, reasoning over updated
user information, or all of the abilities below (Sec. 1, pp. 1–2, Table 1, p. 3).

## Method

- Instance: timestamped sessions given to the system one by one, then a question with its date and
  an answer, which is a short phrase or, for open-ended questions, a rubric (Sec. 3.1, p. 4).
- Five abilities: information extraction, multi-session reasoning, knowledge updates, temporal
  reasoning, abstention. Seven question types: single-session-user, single-session-assistant,
  single-session-preference, multi-session, knowledge-update, temporal-reasoning and abstention;
  abstention is 30 questions drawn from the other types and turned into false-premise questions
  (Sec. 3.2, p. 4).
- Type shares from the pie chart (six types, no abstention slice; no counts are printed):
  temporal-reasoning 27%, multi-session 27%, knowledge-update 16%, single-session-user 14%,
  single-session-assistant 11%, single-session-preference 6% (Fig. 9a, p. 19).
- Evidence needs up to six sessions; most questions require evidence from multiple sessions, and
  most evidence sits in a session's first round (App. A.3, Fig. 9, p. 19).
- Questions: from an ontology of user attributes (164, in five categories), an LLM writes
  user backgrounds; Llama 3 70B (also GPT-4o for temporal, multi-session and preference) proposes
  question-answer pairs; experts filter and rewrite most of them (about 1000 generated per type,
  about 5% yield), split each answer into evidence statements and add timestamps
  (Sec. 3.2, pp. 4–5, App. A.1, pp. 17–18).
- Evidence sessions: one self-chat per evidence statement (Llama 3 70B, at most 10 rounds), the
  user mentioning the fact indirectly. Experts check that the evidence is present, that no other
  evidence leaks, that the style is colloquial and the chat ends properly; about 70% of sessions
  are human-edited; unfixable ones are discarded. Evidence positions are annotated
  (Sec. 3.2, p. 5, App. A.1, pp. 18–19).
- Annotation: mainly three expert annotators (in-house NLP researchers), who discuss uncertain
  cases; about 400 hours on dataset construction (Ethics Statement, p. 11).
- Histories: evidence sessions shuffled among irrelevant ones drawn 25% ShareGPT, 25% UltraChat,
  50% simulated from non-conflicting attributes, with order fixed where needed and timestamps
  assigned afterwards. LongMemEval_S has about 115k tokens per question; LongMemEval_M has 500
  sessions, about 1.5M tokens (Sec. 3.2, p. 5, App. A.2, p. 19).
- Metrics: answer accuracy judged yes/no by gpt-4o-2024-08-06 with type-specific prompts;
  Recall@k and NDCG@k against annotated evidence locations (Sec. 3.3, pp. 5–6).
- Judge leniency: temporal questions forgive off-by-one counts of days, weeks or months;
  knowledge-update accepts old information alongside the required new answer; preference answers
  need not cover the whole rubric (Fig. 10, p. 20).
- Memory framework: a key-value store with indexing, retrieval and reading stages and four control
  points: value, key, query, reading strategy (Sec. 4, pp. 7–8, Fig. 4, p. 7).
- Experiments: readers GPT-4o, Llama 3.1 70B and 8B; dense retriever Stella V5 1.5B; Llama 3.1 8B
  extracts summaries, keyphrases, user facts and events; session or round keys use user utterances
  only; retrieved items are sorted by timestamp; Chain-of-Note with JSON by default in Sec. 5.2-5.4
  (Sec. 5.1, p. 8).
- Time-aware retrieval: values are also indexed by the dates of events they contain, and an LLM
  infers a time range from the query to filter candidates (Sec. 5.4, p. 9, App. D, p. 23).

## Assumptions

- A1: Histories are text chats between one user and an assistant, synthetic evidence sessions mixed
  with unrelated public and simulated sessions chosen not to conflict with them
  (Sec. 3.2, p. 5, App. A.2, p. 19)
- A2: Correctness is the GPT-4o judge's yes/no verdict with the type-specific prompts
  (Sec. 3.3, pp. 5–6, Fig. 10, p. 20)
- A3: The reference answers and evidence-location labels are correct (reader's inference)
- A4: Questions are asked once, after all sessions, each with its own history
  (Sec. 3.1, p. 4)
- A5: The memory setup of the experiments: Stella V5 retriever, user-side-only keys, Llama 3.1 8B
  extraction, time-sorted retrieved items (Sec. 5.1, p. 8)

## Claims

- C1: On 97 questions with 3-6 session histories, entered by hand through the web interfaces,
  accuracy is 0.5773 (ChatGPT, GPT-4o), 0.7113 (ChatGPT, GPT-4o-mini), 0.3299 (Coze, GPT-4o) and
  0.2474 (Coze, GPT-3.5-turbo), against 0.9184 for GPT-4o reading the whole history offline
  [A1, A3, A4] (Sec. 3.4, p. 6, Fig. 3a, p. 6)
- C2: The authors report that ChatGPT tends to overwrite or alter recorded information as the chat
  goes on, while Coze mostly fails to record information, especially indirectly given
  [A1] (Sec. 3.4, p. 6, App. B, p. 21)
- C3: Without Chain-of-Note, accuracy drops from evidence-sessions-only to LongMemEval_S: GPT-4o
  0.870 to 0.606, Llama 3.1 70B 0.744 to 0.334, 8B 0.710 to 0.454, Phi-3 14B 0.702 to 0.380,
  Phi-3.5 Mini 0.660 to 0.342 [A1, A2, A3, A4] (Fig. 3b, p. 6)
- C4: With Chain-of-Note the same drop stays: GPT-4o 0.924 to 0.640, Llama 70B 0.848 to 0.286, 8B
  0.710 to 0.420, Phi-3 14B 0.722 to 0.344, Phi-3.5 Mini 0.652 to 0.324
  [A1, A2, A3, A4] (Fig. 3b, p. 6)
- C5: The GPT-4o judge agrees with human experts on more than 97% of cases: on 30 questions per
  type, 0.98 on GPT-4o answers and 0.97 on Llama 3.1 8B answers; the lowest cells are 0.90
  (preference for GPT-4o, abstention for Llama) [A2] (Sec. 3.3, p. 6, Table 6, p. 21)
- C6: Storing rounds instead of sessions improves LongMemEval_M accuracy with a GPT-4o reader and is
  similar with Llama 3.1 8B [A1, A2, A3, A4, A5] (Sec. 5.2, p. 8, Fig. 5, p. 8)
- C7: Replacing sessions or rounds with extracted summaries or facts lowers accuracy, except that
  fact values consistently help multi-session questions
  [A1, A2, A3, A4, A5] (Sec. 5.2, pp. 8–9, Fig. 5, p. 8)
- C8: Llama 3.1 8B accuracy falls sharply beyond 3k retrieved tokens, while GPT-4o keeps improving
  past 20k [A1, A2, A3, A4, A5] (Sec. 5.2, p. 9, Fig. 5, p. 8)
- C9: Summaries, keyphrases or facts used alone as keys do not improve recall over using the value
  as key, except session values with fact keys at recall@10 (0.814 vs 0.783)
  [A1, A3, A4, A5] (Sec. 5.3, p. 9, Table 3, p. 9)
- C10: Concatenating extracted user facts to the value as the key improves recall@k by 9.4% and QA
  accuracy by 5.4% on average (the table's ratios, so relative gains). Round values, recall@5 /
  @10: 0.582 / 0.692 to 0.644 / 0.784; GPT-4o top-10 QA: 0.670 to 0.720
  [A1, A2, A3, A4, A5] (Sec. 5.3, p. 9, Table 3, p. 9)
- C11: Merging fact keys into one key beats keeping them as separate keys merged by rank
  [A1, A2, A3, A4, A5] (App. E.3, p. 26, Table 10, p. 27)
- C12: With GPT-4o inferring time ranges, time filtering raises temporal-reasoning recall by 11.3%
  on average with round values and 6.8% with session values (relative means; round K = V recall@10
  falls 0.499 to 0.495); round values with fact keys, recall@10 0.550 to 0.722 [A1, A3, A4, A5] (Sec. 5.4, p. 9, Table 4, p. 10)
- C13: Llama 3.1 8B infers time ranges poorly, often inventing one for questions with no time
  reference, so recall mostly falls [A1, A3, A5] (Sec. 5.4, pp. 9–10, App. E.4, p. 27,
  Table 4, p. 10)
- C14: With only evidence sessions given, Chain-of-Note on JSON-formatted items is best: GPT-4o
  0.924 vs 0.822 (JSON, direct), Llama 70B 0.848 vs 0.744-0.800 for the others, 8B 0.756 vs
  0.710-0.746 [A1, A2, A3, A4] (Sec. 5.5, p. 10, Fig. 6, p. 10)
- C15: On five further small models (1B to Mistral-Nemo), LongMemEval_S long-context reading is far
  below evidence-only reading, and fact-expanded keys beat value keys with every model on both
  LongMemEval_S and _M [A1, A2, A3, A4, A5] (App. E.1, p. 26, Table 8, p. 26)
- C16: Both dense retrievers (Contriever, Stella V5) beat BM25 in most settings
  [A1, A3, A4] (App. E.2, p. 26, Table 9, p. 27)
- C17: With the best design (round values, fact keys, top-10, Chain-of-Note, JSON), the shares
  "retrieval right, answer wrong" are 13.2% (GPT-4o), 14.6% (Llama 70B) and 24.6% (8B), against
  64.0%, 62.6% and 52.6% right on both; about 90% of correct answers had correct retrieval
  [A1, A2, A3, A4, A5] (App. E.5, pp. 27–28, Fig. 14, p. 28)

## Implementation notes

- Reading uses greedy decoding with at most 800 generated tokens (source: App. D, p. 23)
- Fact extraction sees only user messages, with ten in-context examples; the time-range prompt also
  has ten (source: App. D, p. 23, Fig. 11, p. 24, Fig. 12, p. 24)
- Judge and reading prompts are printed (source: Fig. 10, p. 20, Fig. 13, p. 25)
- Abstention questions have no judge prompt of their own in the printed figure (source: Fig. 10, p. 20)
- Data and code: https://github.com/xiaowu0162/LongMemEval, not read (source: Abstract, p. 1)
- Exact per-type question counts are not in the paper; read them from the released data
  (source: assumption)

## Limitations / open questions

- On reference-label quality the paper reports only the construction process (expert filtering and
  editing, discussion of uncertain cases). It gives no inter-annotator agreement, no independent
  second pass and no estimated error rate for reference answers; its agreement study covers the
  judge, not the references (App. A.1, pp. 18–19, App. A.4, p. 20, p. 11). Reader's observation:
  so it neither supports nor rules out sen2026chronos's report of reference errors (not on main yet).
- Commercial study: temporal questions needing metadata, single-session-assistant and abstention
  were not evaluated; five annotators judged by hand (App. B, p. 21).
- Internal inconsistency: the text gives a 30-60% long-context drop; Fig. 3b has 66.3% for Llama 70B
  with Chain-of-Note (p. 6). The abstract's "30% accuracy drop" and the intro's 30-70% accuracy for
  commercial systems also differ from Fig. 3a's 0.2474 to 0.7113 (p. 1, p. 2, p. 6).
- Internal inconsistency: App. E.5 says "correct retrieval, wrong generation" is 15-19% of all
  instances and 40-50% of errors; Fig. 14's legend gives 13.2-24.6% (46-57% of errors, reader's
  computation); 14.8-18.8% is the "wrong, wrong" slice (pp. 27–28).
- Internal inconsistency: Stella V5 rows for the same setting differ between Table 9 and Table 3
  (round K = V recall@5 0.660 vs 0.582; session K = V + fact NDCG@5 0.520 vs 0.620) (p. 9, p. 27).
- Table 9 is said to show fact expansion "consistently" helping; its own Stella round recall@5
  (0.660 to 0.644) and session NDCG@10 (0.615 to 0.552) fall (pp. 26–27, reader's reading).
- Fact keys are not uniformly better in Table 3: session values, Llama 70B top-5 0.592 to 0.588.
- Reader's observation: Fig. 3b's no-Chain-of-Note oracle numbers don't all match Fig. 6's direct
  prediction ones (GPT-4o 0.870 vs 0.862 or 0.822) (p. 6, p. 10).
- Reader's observation: about 1000 proposals per type at 5% yield gives about 50 per type, which
  does not match shares of 27% of 500 (p. 18, p. 19).
- No repeated runs or error bars are reported.

## Related

- related: LoCoMo (Maharana et al. 2024), the human-human memory benchmark it compares against; not
  on main yet.
- related: HippoRAG (Gutiérrez et al. 2024), one of the nine systems mapped onto its framework
  (Table 2).
- related: sen2026chronos (not on main yet): reports scores on this benchmark and example reference
  errors.
- related: rasmussen2025zep (not on main yet): evaluates on LongMemEval_S.
- related: huang2026harness (not on main yet): compares memory methods in one harness.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

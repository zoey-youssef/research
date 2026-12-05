---
id: trivedi2023interleaving
title: "Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions"
authors: [Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot, Ashish Sabharwal]
year: 2023
venue: ACL 2023
url: https://arxiv.org/abs/2212.10509
arxiv: 2212.10509
doi:
pdf_sha256: 8bb43c0bd11fafc8bdac7655eef0649b28fd9fbb44fca877b1d31d7b4527759a
tags: [retrieval, chain-of-thought, rag, multi-hop-qa, few-shot-prompting]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions

<!-- Read: arXiv v2 (23 Jun 2023, "ACL'23 Camera Ready"), all 22 PDF pages; pp. 10-12 are mostly
     references and pp. 17-22 the written chain-of-thought listings (skimmed). Code not read. -->

## TL;DR

IRCoT alternates writing one chain-of-thought sentence and retrieving with that sentence as the
query. On four multi-hop QA sets it beats one-step BM25 retrieval in recall, and few-shot answer F1
on all but IIRC with GPT-3; no training, but one LM call per reasoning step.

## Problem

A single retrieval with the question as query misses evidence for later reasoning steps: what to
retrieve depends on what has been derived, which depends on what was retrieved (Sec. 1, pp. 1–2).

## Method

- Initial step: retrieve K paragraphs with the question. Then alternate "reason" (generate the next
  CoT sentence from the question, all collected paragraphs and the sentences so far; only the first
  generated sentence is kept) and "retrieve" (K more paragraphs with that last sentence as query)
  (Sec. 3.1, pp. 3–4, Fig. 2, p. 4).
- Stops when a sentence contains "answer is:" or after 8 steps; at most 15 paragraphs are collected
  (Sec. 3.1, p. 4, footnote 4, footnote 5).
- In-context demonstrations: the gold supporting paragraphs plus M random ones, shuffled, then
  question and full CoT (Sec. 3.1, p. 4).
- A separate reader then answers from the collected paragraphs, by CoT prompting (GPT-3) or direct
  prompting (Flan-T5); it uses the same LM as the reason step (Sec. 3.2, p. 4, Sec. 4.1, p. 5).
- Setup: BM25 in Elasticsearch as base retriever; GPT-3 code-davinci-002 (8K context) or Flan-T5
  (base to XXL, context limited to 6K) as LM (Sec. 4.1, p. 5).
- Data: HotpotQA, 2WikiMultihopQA, answerable MuSiQue and answerable IIRC, 100 dev questions for
  tuning and 500 test questions each (Sec. 4, pp. 4–5).
- Corpora: HotpotQA's Wikipedia corpus (5,233,329 paragraphs); for the others, all paragraphs
  attached to the dataset pooled: 2Wiki 430,225, MuSiQue 139,416, IIRC 1,882,415
  (App. A, p. 13, footnote 18).
- 20 hand-written CoTs per dataset; 3 demonstration sets of 15 sampled from them; results are mean
  and standard deviation over the 3 (Sec. 4.1, p. 5).
- Tuning: K per step in {2, 4, 6, 8}, M in {1, 2, 3}; the one-step baseline (OneR) picks K in
  {5, 7, 9, 11, 13, 15}; recall settings maximise dev recall, QA settings dev answer F1
  (Sec. 4.1, p. 5).
- Retrieval metric: recall of gold paragraphs within the unranked set of at most 15, which the
  paper calls fixed-budget optimal recall; rank metrics don't apply (Sec. 4.1, p. 5, footnote 7).
- IIRC: the main passage is always given; the LM first proposes Wikipedia page titles and
  retrieval is scoped to those pages (App. B, p. 13).
- Baselines: NoR (no retrieval) and OneR with the same LMs (Sec. 4.1, p. 5).

## Assumptions

- A1: The LM can generate chain-of-thought sentences zero- or few-shot (p. 9)
- A2: The LM accepts inputs long enough for many paragraphs plus demonstrations (p. 9)
- A3: A few questions with hand-written reasoning chains and supporting paragraphs are available
  (Sec. 3.1, p. 3)
- A4: Questions are factual multi-hop questions answerable from a fixed paragraph corpus, with
  Wikipedia-based datasets (Sec. 4, pp. 4–5)
- A5: The base retriever is BM25 (Sec. 4.1, p. 5)
- A6: K and M are tuned per dataset and LM on 100 dev questions with the first demonstration set
  (Sec. 4.1, p. 5), and the reader's prompting style is chosen per LM family (App. E, p. 15)

## Claims

- C1: With GPT-3, IRCoT's recall (at most 15 paragraphs) vs OneR is HotpotQA 72.8 vs 61.5, 2Wiki
  90.7 vs 68.1, MuSiQue 57.1 vs 44.6, IIRC 57.2 vs 36.0: gains of 11.3, 22.6, 12.5 and 21.2 points
  [A1, A2, A3, A4, A5, A6] (Sec. 5, p. 6, Fig. 3)
- C2: With Flan-T5-XXL, recall is 69.4 vs 61.5, 82.4 vs 68.1, 48.1 vs 44.6 and 48.6 vs 38.4 (same
  order): gains of 7.9, 14.3, 3.5 and 10.2 points [A1, A2, A3, A4, A5, A6] (Sec. 5, p. 6, Fig. 3)
- C3: GPT-3 answer F1 for NoR / OneR / IRCoT: HotpotQA 47.5 / 53.6 / 60.7, 2Wiki 41.2 / 54.8 /
  68.0, MuSiQue 25.2 / 29.4 / 36.5, IIRC 52.1 / 49.8 / 49.9; on IIRC retrieval gains don't improve
  QA and no retrieval is best [A1, A2, A3, A4, A5, A6] (Fig. 4, p. 6, Table 4, p. 14)
- C4: Flan-T5-XXL answer F1 for NoR / OneR / IRCoT: 25.3 / 49.7 / 59.1, 32.7 / 51.2 / 66.5,
  13.7 / 25.8 / 30.8, 28.9 / 40.0 / 42.5 (HotpotQA, 2Wiki, MuSiQue, IIRC)
  [A1, A2, A3, A4, A5, A6] (Fig. 4, p. 6, Table 4, p. 14)
- C5: Out of distribution (demonstrations from one of HotpotQA, 2Wiki, MuSiQue, evaluation on
  another, its corpus; all 6 pairs, Flan-T5-XXL and GPT-3), IRCoT beats OneR in recall and OneR
  and NoR in answer F1 [A1, A2, A3, A4, A5] (Sec. 5, p. 6, Fig. 5, Fig. 6, p. 7)
- C6: In manual annotation of GPT-3 CoTs on 40 questions per dataset, the number with at least one
  factual error (NoR / OneR / IRCoT) is HotpotQA 15 / 10 / 5, 2Wiki 29 / 23 / 14, MuSiQue
  28 / 27 / 23, IIRC 15 / 14 / 11 [A1, A2, A3, A4, A5, A6] (Fig. 7, p. 7, Sec. 5, pp. 6–7)
- C7: IRCoT's recall beats OneR at every LM size tried, Flan-T5 base to XXL and GPT-3, on
  HotpotQA, 2Wiki and MuSiQue; the gap only roughly grows with size (XXL is below XL)
  [A1, A2, A3, A4, A5, A6] (Fig. 8, p. 8)
- C8: IRCoT QA beats OneR QA at all those sizes except the smallest, and with Flan-T5-XL (3B) beats
  OneR and NoR with GPT-3 (175B) on those three datasets (F1 56.7, 55.1, 32.3 vs OneR GPT-3 53.6,
  54.8, 29.4) [A1, A2, A3, A4, A5, A6] (Fig. 9, p. 8, Sec. 5, p. 8)
- C9: IRCoT QA with GPT-3 reports EM / F1 of 49.3 / 60.7 (HotpotQA), 57.7 / 68.0 (2Wiki), 26.5 /
  36.5 (MuSiQue), 45.8 / 58.5 (HotpotQA bridge questions) and 34.2 / 43.8 (2-hop MuSiQue), above
  the five earlier LLM systems of Table 1 on the metrics each reports; not head-to-head (different LLMs, sources and test samples)
  [A1, A2, A3, A4, A5, A6] (Table 1, p. 8, Table 3, p. 14, App. C, pp. 13–14)
- C10: Against later numbers (as of 25 May 2023), DSP is higher on HotpotQA (51.4 / 62.9) and a
  newer DecomP higher in F1 on 2Wiki (70.8); IRCoT stays highest on MuSiQue
  [A4, A6] (Table 3, p. 14, App. C, p. 14)
- C11: IRCoT QA > OneR QA > NoR QA holds with either reader prompting style except for GPT-3 on
  IIRC (F1 NoR / OneR / IRCoT: direct 40.9 / 40.1 / 47.9, CoT 52.1 / 49.8 / 49.9); direct
  prompting suits Flan-T5-XXL better and CoT prompting GPT-3 [A1, A2, A3, A4, A5, A6]
  (Table 4, p. 14, App. E, p. 15)
- C12: Taking the answer from the retrieval CoT instead of a separate reader hurts Flan-T5-XXL
  (F1 52.6, 60.9, 24.9, 40.3 vs 59.1, 66.5, 30.8, 42.5); for GPT-3 it is mixed: 61.0 and 70.4 vs
  60.7 and 68.0 on HotpotQA and 2Wiki, 31.5 and 48.4 vs 36.5 and 49.9 on MuSiQue and IIRC
  [A1, A2, A3, A4, A5, A6] (Table 6, p. 15, App. F, p. 15)
- C13: The gains cost more compute: one separate LM call per CoT sentence [A1] (p. 9)

## Implementation notes

- Reason-step prompt: "Wikipedia Title: …" blocks for the paragraphs, then "Q: …" and "A: …"
  (source: Sec. 3.1, p. 3)
- Flan-T5 prompts prefix the question with "Answer the following question by reasoning
  step-by-step." (CoT) or "Answer the following question." (direct) (source: App. G, pp. 15–16)
- The CoT annotations are printed (source: App. G, pp. 17–22); the demonstrations' paragraphs and
  code are at https://github.com/stonybrooknlp/ircot, not read (source: footnote 1, p. 1,
  footnote 20)
- If a CoT reader's output lacks "answer is: …", the whole generation is the answer
  (source: Sec. 3.2, p. 4)
- How paragraphs are ordered or de-duplicated across steps, and which are dropped at the cap of
  15, is not stated; appending unseen paragraphs until full is a guess (source: assumption)

## Limitations / open questions

- Needs a CoT-capable LM with long input; costs a call per sentence (p. 9).
- code-davinci-002 was deprecated after submission, so the GPT-3 results are hard to reproduce;
  the Flan-T5 ones remain reproducible (p. 10).
- Internal inconsistency: the abstract and introduction give retrieval gains of "up to 21" and
  "11-21" points, but the GPT-3 2Wiki gain is 22.6 (p. 1, p. 2, Sec. 5, p. 6).
- Internal inconsistency: the smallest model is 0.2B in places (text, Fig. 8 caption) and 0.3B in
  others (Fig. 8 and Fig. 9 captions and axes) (p. 8).
- Internal inconsistency: the Table 4 caption and App. E say IRCoT > OneR > NoR holds with either
  reader style, but in the GPT-3 IIRC column NoR beats OneR with both, and beats IRCoT with the
  CoT reader (Table 4, p. 14, App. E, p. 15).
- Internal inconsistency: App. F says a separate reader is always better or close; GPT-3 2Wiki
  is 2.4 F1 better without it (Table 6, p. 15).
- Reader's observation: recall is over a set whose size varies by method and question, so it is not
  comparable to recall@k in later work such as HippoRAG's.

## Related

- related [[jimenezgutierrez2024hipporag]]: HippoRAG uses IRCoT as its multi-step baseline and plugs
  its own retriever into it.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: shao2024wikipedia
title: "Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models"
authors: [Yijia Shao, Yucheng Jiang, Theodore A. Kanell, Peter Xu, Omar Khattab, Monica S. Lam]
year: 2024
venue: NAACL 2024
url: https://arxiv.org/abs/2402.14207
arxiv: 2402.14207
doi: 10.18653/v1/2024.naacl-long.347
pdf_sha256: dae3d662c85488ce41f3fbae8f66224431acb8ab6a5a5fb3ae3bb5c84b0d0f0b
tags: [knowledge-synthesis, retrieval, question-asking, citations, long-form-writing]
area: llm-agents
area2:
status: read
read: 2026-12-05
---

# Assisting in Writing Wikipedia-like Articles From Scratch with Large Language Models

<!-- Read: arXiv v2 (8 Apr 2024), all 27 PDF pages (pp. 10-13 are references; pp. 23-27 are one
generated example article, skimmed). -->

## TL;DR

STORM researches a topic by simulating multi-perspective question-asking conversations grounded
in web search, then writes a cited article. It beats outline-driven RAG on recall and some ratings;
a Mistral 7B judge finds 15% of sentences unsupported (47% of a checked sample lack any citation).

## Problem

Writing a long grounded article needs research and outlining first; earlier Wikipedia generation
assumed the references or outline were given, or produced one paragraph
(Sec. 1, pp. 1–2, Table 1, p. 3).

## Method

- Perspectives: list related topics, take their Wikipedia tables of contents, and have the LLM
  derive N perspectives, plus a fixed "basic fact writer" (Sec. 3.1, p. 4).
- Conversations: per perspective, an LLM writer asks one question per round (up to M rounds); an
  LLM expert splits it into search queries, drops untrustworthy sources by a rule-based filter
  following Wikipedia's reliable-sources guideline, and answers from the rest; the sources join
  the reference set R (Sec. 3.2, pp. 4–5, Alg. 1, p. 17).
- Outline: draft from the topic alone, then refine with the conversations (Sec. 3.3, p. 5).
- Article: per section, retrieve from R by Sentence-BERT similarity to its headings, write with
  citations in parallel, then delete repetition and add a lead section (Sec. 3.4, p. 5).
- FreshWiki: from the 100 most-edited pages of each month, Feb 2022 to Sep 2023, those of
  B-class or better; experiments use 100 articles under 3,000 words (Sec. 2.1, p. 3,
  Sec. 4.1, p. 5).
- N = M = 5; gpt-3.5-turbo asks questions, gpt-3.5-turbo-instruct does the other steps, GPT-4
  optionally drafts and refines the outline; final articles use GPT-4 only; You.com search with
  the target article excluded; temperature 1.0, top_p 0.9; DSPy zero-shot prompts
  (Sec. 4.4, pp. 5–6).
- Metrics: heading soft recall and heading entity recall for outlines; ROUGE, entity recall,
  a 1-5 rubric graded by the Prometheus 13B evaluator, and citation recall and precision judged
  by Mistral 7B-Instruct (Sec. 2.2, p. 3, Sec. 4.2, p. 5). Baselines: Direct Gen, RAG,
  outline-driven RAG (oRAG) (Sec. 4.3, p. 5).

## Assumptions

- A1: Topics are recent English Wikipedia-style subjects with web sources available, and the
  output is plain text capped at 4,000 tokens (Sec. 2.1, p. 3, Sec. 4.1, p. 5, p. 9)
- A2: Human-written Wikipedia articles are the reference for coverage (Sec. 2.2, p. 3)
- A3: The OpenAI models and You.com search of the setup (Sec. 4.4, pp. 5–6)
- A4: The LLM evaluators (Prometheus, Mistral 7B) judge quality and support reliably enough
  (Sec. 4.2, p. 5)
- A5: The source pages are trustworthy and current enough; sources are screened only by a rule
  (Sec. 3.2, pp. 4–5, p. 9)
- A6: The topic has related topics whose Wikipedia articles have tables of contents, from which
  perspectives are discovered (Sec. 3.1, p. 4, Alg. 1, p. 17)

## Claims

- C1: Outline heading soft / entity recall with GPT-4: STORM 92.73 / 45.91, RAG-expand
  91.36 / 43.53, RAG 89.55 / 42.38, Direct Gen 87.66 / 34.78; with GPT-3.5: STORM
  86.26 / 40.52 vs best baseline Direct Gen 80.23 and RAG 33.85; the paired t-test marks (p < 0.05)
  both GPT-3.5 STORM scores but only GPT-4's soft recall, not its entity recall (45.91 vs 43.53)
  [A1, A2, A3, A6] (Table 3, p. 6)
- C2: Removing conversation hurts outline recall more than removing perspectives: GPT-3.5
  86.26 / 40.52 full, 84.49 / 40.12 without perspectives, 77.97 / 31.98 without conversation;
  GPT-4 92.73 / 45.91, 92.39 / 42.70, 88.75 / 39.30
  [A1, A2, A3, A6] (Table 3, Sec. 5.2, pp. 6–7)
- C3: STORM collects 99.83 unique references on average, vs 54.36 without perspectives and 39.56
  without conversation [A1, A3, A6] (Table 5, p. 7)
- C4: Article scores, STORM vs oRAG: ROUGE-1 45.82 / 44.26, ROUGE-L 16.70 / 16.51, entity recall
  14.10 / 12.57, interest 3.99 / 3.90, organization 4.82 / 4.79, relevance 4.45 / 4.09,
  coverage 4.88 / 4.70; only entity recall, interest, relevance and coverage are marked
  significant (p < 0.05) [A1, A2, A3, A4] (Table 2, p. 6)
- C5: Dropping the outline stage lowers entity recall from 14.10 to 7.39 and ROUGE-1 from 45.82
  to 26.77 [A1, A2, A3, A4] (Table 2, p. 6)
- C6: Citation recall is 84.83% and precision 85.18% [A1, A3, A4] (Table 4, p. 7)
- C7: Of unsupported sentences in 10 sampled articles, checked by an author: lacking citation
  47%, false negative 15%, improper inferential linking 14%, wrong sentence split 12%,
  inaccurate paraphrase 7%, irrelevant source 4%, other 1%
  [A1, A3, A4] (Fig. 6, App. C.3, p. 17, p. 19)
- C8: In 20 article pairs each rated by 2 editors (10 in total), on a 1-7 scale STORM vs oRAG:
  interest 4.03 / 3.63, organization 4.00 / 3.25, relevance 4.15 / 3.93, coverage 4.00 / 3.58,
  verifiability 3.80 / 3.85; preferred 26 vs 14 times; only organization has p < 0.05
  [A1, A3] (Table 6, Sec. 6, p. 7)
- C9: 25 percentage points more STORM articles than oRAG articles rate at least 4 on
  organization (70.0% vs 45.0%) and 10 more on coverage (67.5% vs 57.5%)
  [A1, A3] (Table 6, pp. 7–8)
- C10: Editors' comments on STORM articles name emotional or non-neutral wording 12 times, red
  herrings or unrelated links 11, missing information 6, time-sensitive information handled
  badly 5, section organization 5 [A1, A3] (Table 11, App. E, p. 19, p. 21)
- C11: All 10 editors agree STORM would help their pre-writing; 80% that it would help them edit
  an article on a new topic; 70% that it could be useful to the community
  [A1, A3] (Fig. 3, p. 8)
- C12: 7 of 10 editors said STORM articles sound emotional or unneutral, attributed to bias and
  tone carried over from internet sources [A1, A3, A5] (Sec. 6, p. 8)
- C13: Of 14 pairwise responses preferring oRAG, excluding 3 whose preference did not match the
  ratings, editors gave STORM lower verifiability in over half, from red herrings or
  over-speculation (unverifiable connections between pieces of information)
  [A1, A3, A5] (Sec. 6, p. 8)

## Implementation notes

- Full pseudocode and DSPy prompts are given (source: Alg. 1, p. 17, App. B, pp. 14–16)
- The soft-recall metric embeds headings with paraphrase-MiniLM-L6-v2 (source: App. C.1, p. 14);
  the retrieval encoder is only called Sentence-BERT (source: Sec. 3.4, p. 5)
- Prometheus input trimmed to 2,000 words, no reference answer (source: App. C.2, p. 17)
- How many sources each query returns and each section retrieves is not stated
  (source: Sec. 3, pp. 4–5)
- Code: https://github.com/stanford-oval/storm; not read (source: footnote 1, p. 2)

## Limitations / open questions

- Quality trails revised human articles, in neutrality and verifiability; sources carry bias and
  promotion; there is no post-processing of retrieved content (p. 9).
- Only free text, only English (p. 9).
- The LLM evaluator may overrate machine text (Sec. 5.1, p. 6).
- Editor agreement is low (Krippendorff's alpha 0.22 to 0.39) (footnote 11, p. 7).
- Internal inconsistency: Sec. 5.2 says removing the outline stage deteriorates all metrics, but
  organization is higher without it (4.87 vs 4.82) (Table 2, p. 6, p. 7).
- The limitations section says STORM significantly outperforms baselines in human evaluation;
  only organization reaches p < 0.05 (Table 6, p. 7, p. 9; reader's observation).
- Reference collection is one-off per article: nothing updates, dates or invalidates collected
  information (reader's observation).
- Internal inconsistency: the text names improper inferences and inaccurate paraphrasing as the
  main sources of unsupported sentences, but Fig. 6 has lacking a citation 47%, judge false
  negatives 15%, improper inferential linking 14% and inaccurate paraphrase 7%
  (Sec. 5.1, p. 7, App. C.3, Fig. 6, p. 17, p. 19).

## Related

- related [[jimenezgutierrez2025nonparametric]]: also organises retrieved text before answering.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: skarlinski2024synthesis
title: Language agents achieve superhuman synthesis of scientific knowledge
authors: [Michael D. Skarlinski, Sam Cox, Jon M. Laurent, James D. Braza, Michaela Hinks, Michael J. Hammerling, Manvitha Ponnapati, Samuel G. Rodriques, Andrew D. White]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2409.13740
arxiv: 2409.13740
doi:
pdf_sha256: 7d45adf85d98a9a2f4e619f4f6c0e380c8ad842d678d50497ab5a20b6ae79f9c
tags: [literature-agent, agentic-rag, citation-faithfulness, contradiction-detection, claim-extraction]
area: llm-agents
area2:
status: read
read: 2026-12-05
---

# Language agents achieve superhuman synthesis of scientific knowledge

<!-- Read: arXiv v2 (26 Sep 2024). The system is PaperQA2. -->

## TL;DR

PaperQA2, an agentic RAG system over papers, beats PhD-level annotators on QA precision (85.2 vs
73.8%); its WikiCrow articles do better than Wikipedia, where 13.5 vs
24.9% of graded statements were cited but unsupported; ContraCrow finds contradictions in papers that experts confirm 70% of the time.

## Problem

LLMs hallucinate, and literature benchmarks used abstracts, a fixed corpus or a given paper,
with little direct comparison with humans (Sec. 1, p. 1).

## Method

- No persistent knowledge store: an agent (GPT-4-Turbo) holds the papers and evidence it gathers
  for one query, using four tools in an order it chooses (Fig. 1a, p. 2, Sec. 8.1, p. 12):
  - Paper Search: keyword query with a year range (e.g. via Semantic Scholar, 12 candidates by
    default); papers are parsed, chunked and embedded (text-embedding-3-large concatenated with
    a 256-dim hashed keyword vector) (Sec. 8.1.1, p. 14).
  - Gather Evidence: top-k chunks by cosine similarity (k = 30), then per chunk an LLM writes a
    query-specific summary with a 0-10 relevance score and re-ranks ("RCS"); source metadata
    such as citation count is injected (Sec. 2, p. 3, Sec. 8.1.1, p. 14).
  - Citation Traversal: one hop of references and citers from papers whose summaries score at
    least 8, keeping those shared by enough source papers (overlap fraction 1/3, limit 12)
    (Alg. 1, Sec. 8.1.1, pp. 15–16).
  - Generate Answer: answer from the top summaries (15 by default) with citation keys, or "I
    cannot answer" (Sec. 8.1.1, p. 15).
- Hierarchy and links: the only structure used is the papers' citation graph (Sec. 2, p. 3).
- WikiCrow: four PaperQA2 queries (structure, function, interactions, clinical significance) plus
  an LLM overview make a cited gene article (Fig. 3a, p. 6, Sec. 8.3, p. 19).
- ContraCrow: LLM extracts claims from a paper's chunks, a filter LLM keeps those scoring at
  least 8/10, and each claim goes to PaperQA2 (Claude 3.5 Sonnet) with a contradiction prompt
  that returns reasoning and an 11-point agreement-to-contradiction grade; 8 or more counts as
  contradicted (Fig. 4, p. 8, Sec. 8.4, p. 21).
- LitQA2: 248 expert-written multiple-choice questions on recent papers, answerable from the body
  but not the abstract, with an "insufficient information" option. Precision = correct among
  answered; accuracy = correct among all; recall = cited the source DOI (Sec. 2, pp. 2–3).

## Assumptions

- A1: Questions and statements are about biology literature: LitQA2, human gene articles and
  biology papers (Sec. 4, p. 5, Sec. 5, p. 7)
- A2: Each LitQA2 answer sits in one paper's main text, ideally only there, and the question is
  multiple choice (Sec. 2, p. 2)
- A3: The system can obtain the full text of relevant papers; others are skipped (Sec. 8.1, p. 12)
- A4: The agent, summary and answer models are frontier LLMs of mid-2024 (Sec. 8.1, p. 12,
  Sec. 3, p. 5)
- A5: Statement correctness is judged by contracted experts against the cited sources only, not
  global truth (Sec. 8.3, p. 19)

## Claims

- C1: On LitQA2 (3 runs) PaperQA2 has precision 85.2 ± 1.1% and accuracy 66.0 ± 1.2% (mean ± SD),
  answering "insufficient information" on 21.9 ± 0.9%, using 14.5 ± 0.6 papers per question
  [A1, A2, A3, A4] (Sec. 2, p. 3)
- C2: Annotators (9; PhD or in a PhD programme; any online tools, about a week, paid per
  question) reached precision 73.8 ± 9.6% and accuracy 67.7 ± 11.9%; PaperQA2 is higher in
  precision (p = 0.0036) and not significantly different in accuracy (p = 0.66)
  [A1, A2, A3, A4] (Sec. 2, p. 3, Sec. 8.2.1, p. 17)
- C3: Precision/accuracy of other systems: Perplexity Pro 69.7/52.0, Elicit 40.9/25.9 (147
  questions only), Gemini 1.5 Pro 51.7/12.1, GPT-4o 44.6/20.2, GPT-4-Turbo 43.6/13.7, Claude
  Sonnet 3.5 37.7/8.1, Claude Opus 23.6/5.2 (the last five without retrieval) [A1, A2, A4]
  (Fig. 2b, p. 4, Sec. 8.2.2, pp. 17–18)
- C4: Removing the agent (fixed search, gather, answer sequence) lowers accuracy (50.9%,
  p = 0.015) [A1, A2, A3, A4] (Fig. 2c, p. 4, Sec. 3, p. 3)
- C5: Removing citation traversal lowers accuracy to 60.3% (not significant, p = 0.069) and
  significantly lowers source-DOI recall (p = 0.022) [A1, A2, A3, A4]
  (Fig. 2c, Fig. 2d, Sec. 3, p. 5)
- C6: LLM re-ranking and summarising raises accuracy over inserting raw chunks (55.4%) only with
  a strong enough model; with GPT-3.5-Turbo (53.2%) or Llama3 70B (32.0%) it is worse than none
  [A1, A2, A4] (Fig. 2c, p. 4, Sec. 3, p. 5)
- C7: Accuracy rises with the number of chunks re-ranked: 45.3% at 1, 57.1% at 5, 62.9% at 10,
  with small gains up to the default 30 [A1, A2, A4] (Fig. 2c, Sec. 3, p. 5)
- C8: Parser (Grobid vs PyMuPDF) and larger chunk sizes did not significantly change LitQA
  precision, accuracy or recall [A1, A2] (Sec. 3, p. 5, Fig. 6, p. 18)
- C9: Experts graded 375 statements from 240 paired gene articles blind. Of valid statements
  (WikiCrow 171, Wikipedia 169), cited-and-unsupported were 13.5% vs 24.9% (p = 0.0075),
  uncited 3.5% vs 13.6%, cited-and-supported 83.0% vs 61.5% [A1, A4, A5]
  (Fig. 3c, p. 6, Sec. 4, p. 5)
- C10: Precision among cited statements was 86.1% for WikiCrow vs 71.2% for Wikipedia
  (p = 0.0013) [A1, A4, A5] (Fig. 3c, Sec. 4, p. 5)
- C11: Among unsupported statements (WikiCrow 23, Wikipedia 42), reasoning errors were 12 vs 26
  (p = 0.0144), attribution errors 10 vs 16 (p = 0.21) and trivial 1 vs 0 [A1, A4, A5]
  (Fig. 3d, Sec. 4, p. 6)
- C12: WikiCrow articles averaged 1219 words, 491.5 ± 324.0 s and $4.48 ± 1.02 each; PaperQA2
  costs $1 to $3 per query [A1, A4] (Sec. 4, p. 5, Sec. 6, p. 9)
- C13: On ContraDetect (LitQA2 turned into true and false statements) ContraCrow has AUC 0.842
  and at threshold 8 accuracy 73%, precision 88%, recall 53%, false-positive rate 7% [A1, A4]
  (Fig. 4c, Sec. 5, p. 7)
- C14: On 42 hand-written statements with no literature evidence, ContraCrow answered "lack of
  evidence" 98% of the time [A1, A4] (Sec. 5, p. 7)
- C15: Over 93 random biology papers (3,180 claims), ContraCrow marked 6.85% of claims as
  contradicted, 2.34 ± 1.99 per paper [A1, A3, A4] (Sec. 5, p. 7, Fig. 4d, p. 8)
- C16: Experts shown ContraCrow's reasoning and cited chunks agreed on 70% of 100 flagged claims,
  equally for score 8 and 9-10, giving 1.64 validated contradictions per paper
  [A1, A3, A4] (Sec. 5, p. 7, Sec. 8.4.2, p. 21)
- C17: Without seeing its reasoning (30 claims, 5 experts), experts agreed with each other on
  75.5 ± 13.43% but with ContraCrow on only 60.42 ± 5.99% (p = 0.015); the authors suspect
  ContraCrow is overconfident [A1, A3, A4] (Sec. 5, pp. 8–9)
- C18: A detected contradiction does not mean the claim is wrong: claims can be contextually
  valid and findings are updated over time [] (Sec. 5, p. 9)

## Implementation notes

- Defaults: 15 summaries in the answer, 30 chunks re-ranked (25 for WikiCrow), chunk overlap 750
  characters, temperature 0, MMR lambda 1.0 for LitQA and 0.9 for WikiCrow
  (source: Sec. 8.1, p. 13)
- The headline 85.2/66.0 is the "answer cutoff 5" configuration; the cutoff-15 baseline has
  precision 87.2 and accuracy 64.1 (source: Fig. 2c, p. 4, Fig. 5, p. 18)
- Chunks are about 2,250 tokens; summaries 200-400 tokens (source: Sec. 8.1.1, p. 14)
- LitQA2 answers are extracted by GPT-4-0613 and graded against the key
  (source: Sec. 8.2.2, p. 17)
- Code: the paperqa package, which omits Grobid parsing, non-local search and citation
  traversal; not read (source: Sec. 8.1, p. 12)

## Limitations / open questions

- Search depends on licensed full-text access (Sec. 8.1, p. 12).
- New 101 questions: accuracy matched the older 147, but precision was lower in all three models
  tabled (GPT-4-Turbo 91.3 to 81.8, Claude Opus 93.9 to 82.6, Gemini 93.2 to 83.0), which the
  text does not mention (Table 2, p. 18, Sec. 2, p. 3).
- Some of the first 147 questions leaked to web search; those human answers in a third quiz round
  were excluded (Sec. 8.2.1, p. 17).
- Of 40 WikiCrow/Wikipedia statements graded twice, graders agreed on 31 (77.5%) (p. 20).
- "Cited and unsupported" mixes false statements with bad citations (Sec. 4, pp. 5–6).
- The 70% validation shows experts the model's reasoning, which the authors worried could bias
  them (Sec. 5, p. 8).
- Internal inconsistency: 3,180 claims over 93 papers is 34.2 per paper, not the stated
  35.16 (reader's arithmetic, Sec. 5, p. 7).
- Open question: what is the unsupported rate for a store that persists claims and is re-read,
  rather than regenerated per query?

## Related

- related [[shinn2023reflexion]]: another LLM-agent loop whose memory is text, not weights.
- related [[wang2024voyager]]: admits stored entries only after a check, here none persist.
- related [[sen2026grep]]: compares grep and vector retrieval in agent loops.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

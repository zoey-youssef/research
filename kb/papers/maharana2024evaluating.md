---
id: maharana2024evaluating
title: "Evaluating Very Long-Term Conversational Memory of LLM Agents"
authors: [Adyasha Maharana, Dong-Ho Lee, Sergey Tulyakov, Mohit Bansal, Francesco Barbieri, Yuwei Fang]
year: 2024
venue: ACL 2024
url: https://arxiv.org/abs/2402.17753
arxiv: 2402.17753
doi: 10.18653/v1/2024.acl-long.747
pdf_sha256: 218188e1d66a553afe324491e3e5e5d0af107196c9ff32c65bb3640ebf638539
tags: [benchmark, long-term-memory, dialogue, question-answering, retrieval-augmented-generation, locomo]
area: memory
area2: llm-agents
status: read
read: 2026-12-05
---

# Evaluating Very Long-Term Conversational Memory of LLM Agents

<!-- Read: arXiv v1 (27 Feb 2024, 19 pp.), all pages. The ACL 2024 version was not read; its
numbers and dataset may differ. Venue and DOI from the ACL Anthology landing page.
Parts marked "authors' code (post-v1 release), not the paper" come from text files of
github.com/snap-research/locomo at commit 3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376
(CC BY-NC 4.0), written snap-research/locomo@3eb6f2c below; no data was downloaded. -->

## TL;DR

LoCoMo: long, LLM-generated, human-edited two-speaker chats (about 300 turns, 9K tokens) with QA in
five categories, event summarisation and multimodal reply tasks. Long context and RAG raise QA F1
over truncated-context models but stay far below the human score (v1: 50 chats, 7,512 questions).

## Problem

Long-term open-domain dialogue evaluation covered at most five sessions (about 1K tokens), and
long-context LLMs and RAG were untested on much longer dialogues (Abstract, Sec. 1, p. 1).

## Method

- Generation: two gpt-3.5-turbo agents, each with a persona expanded from an MSC persona and a
  temporal graph of up to 25 causally linked events over 6–12 months (made with
  text-davinci-003); agents use session summaries, retrieved per-turn "observations" and can
  share and react to images. Annotators then fix inconsistencies, remove or replace images and
  align dialogue with events: nearly 15% of turns edited, about 19% of images removed or replaced
  (Sec. 3.1-3.4, pp. 4–5).
- Statistics (Table 5, p. 16): 50 conversations; 19.3 sessions each; 15.8 turns per session;
  9,209.2 tokens per conversation; 24.2 ground-truth events; 32.3 images. 304.9 turns per
  conversation (Table 1, p. 2); up to 35 sessions (Abstract).
- QA categories, as defined (Sec. 4.1, p. 5), in the order the text and Tables 2, 3 and 5 list
  them (Sec. 1, p. 3; Table 2-3, p. 7; Table 5, p. 16), with Table 5's counts:

  | Sec. 4.1 number | Category | Definition (paraphrased) | Questions | Printed share |
  |---|---|---|---|---|
  | (1) | Single-hop | answer based on a single session | 2,705 | 36% |
  | (2) | Multi-hop | synthesises information from several different sessions | 1,104 | 14.6% |
  | (3) | Temporal reasoning | temporal reasoning over time cues in the conversation | 1,547 | 20.6% |
  | (4) | Open-domain knowledge | speaker's information plus commonsense or world facts | 285 | 3.9% |
  | (5) | Adversarial | designed to mislead; should be identified as unanswerable | 1,871 | 24.9% |

  The counts sum to the printed total, 7,512. Sec. 4.1 (p. 5) numbers the categories (1) to (5)
  in the table's order. These are **not** the integers of the released `category` field (see
  Limitations); the paper does not describe the released data's fields.
  Open-domain is also called "commonsense or world knowledge" (Sec. 1, p. 3, Fig. 2, p. 2).
- QA scoring: answers are normalised and scored by F1; the text first says "F1 score for exact
  matches", then that the "F1 partial match" metric is used. Gold answers use the conversation's
  wording where possible and models are told to reuse it. Each question is annotated with the
  turn ids holding the answer, used for retrieval recall@k (Sec. 4.1, p. 5).
- QA settings (Sec. 5, p. 6; App. C.1, pp. 16–17): Base (Mistral-7B, Llama-2-70B-chat,
  gpt-3.5-turbo, gpt-4-turbo; earlier dialogue dropped to fit, task description after the
  history); long context (gpt-3.5-turbo-16k); RAG (DRAGON retriever, gpt-3.5-turbo-16k reader)
  over dialogue turns, observations (assertions about speakers) or session summaries.
- Event summarisation: summarise a speaker's events in a time frame, compared with the event graph
  by ROUGE and a FactScore adapted to atomic-fact precision, recall and F1. Base and long-context
  models only, summarising incrementally session by session, with one in-context example
  (Sec. 4.2, Sec. 5, p. 6; App. C.1, p. 17).
- Multimodal dialogue generation: MiniGPT-5 from an MMDialog checkpoint, trained 10 epochs on 50
  separately generated, unfiltered conversations: turns only, plus summaries, or plus
  observations; scored by BLEU, ROUGE-L and MM-Relevance (Sec. 4.3, Sec. 5, p. 6, App. C.2, p. 17).
- Images are replaced by BLIP-2 captions for QA and summarisation (Sec. 5, p. 6).

## Assumptions

- A1: The conversations are English, between two LLM agents (gpt-3.5-turbo) driven by personas and
  event graphs, then edited by human annotators (Sec. 3, pp. 4–5, Sec. 8, p. 9)
- A2: QA and summarisation see text only, with images replaced by BLIP-2 captions
  (Sec. 5, p. 6)
- A3: QA is scored by F1 word overlap with short reference answers drawn from the conversation's
  wording where possible, per the paper; the released code scores adversarial questions by option
  match instead (see Implementation notes) (Sec. 4.1, p. 5)
- A4: Models are the early-2024 versions listed, with temperature 0 and top_p 1, one inference run
  each (Sec. 5, p. 6, App. C.2, p. 17)
- A5: RAG uses the DRAGON retriever with gpt-3.5-turbo-16k as reader (Sec. 5, p. 6)
- A6: Base and truncated settings omit the earliest dialogue to fit the context window
  (App. C.1, p. 16)
- A7: Event summaries are judged against the generating event graph by ROUGE and an adapted
  FactScore, with incremental summarisation (Sec. 4.2, Sec. 5, p. 6)
- A8: The per-category columns of Tables 2 and 3 are labelled correctly (reader's inference,
  Table 2-3, p. 7)
- A9: The multimodal model is MiniGPT-5 from an MMDialog checkpoint, trained on 50 generated
  conversations without human filtering (Sec. 5, p. 6)

## Claims

- C1: QA F1 (0–100; here and below listed as single-hop / multi-hop / temporal / open-domain /
  adversarial / overall): human performance is 95.1 / 85.8 / 92.6 / 75.4 / 89.4 / 87.9
  [A1, A2, A3, A8] (Table 2, p. 7)
- C2: Base models, overall: Mistral-Instruct-7B (8K) 13.9, Llama-2-70B-chat 17.9, gpt-3.5-turbo
  22.4, gpt-4-turbo 32.1 (the last three at 4,096 tokens) [A1, A2, A3, A4, A6] (Table 2, p. 7)
- C3: gpt-3.5-turbo (4,096) per category: 29.9 / 23.3 / 17.5 / 29.5 / 12.8 / 22.4; gpt-4-turbo:
  23.4 / 23.4 / 10.4 / 24.6 / 70.2 / 32.1 [A1, A2, A3, A4, A6, A8] (Table 2, p. 7)
- C4: gpt-3.5-turbo-16k overall rises with context 4K / 8K / 12K / 16K: 24.1 / 25.2 / 33.5 / 37.8
  [A1, A2, A3, A4, A6] (Table 2, p. 7)
- C5: gpt-3.5-turbo-16k at 16K scores 56.4 / 42.0 / 20.3 / 37.2 / 2.1 / 37.8: adversarial F1
  falls as context grows (13.1, 8.4, 6.4, 2.1 from 4K to 16K), which the authors read as long
  context inviting hallucination, notably giving one speaker's events to the other
  [A1, A2, A3, A4, A6, A8] (Table 2, p. 7, Sec. 1, p. 3, Sec. 6.1, p. 7)
- C6: RAG over dialogue turns, k = 5 / 10 / 25 / 50: overall 31.7 / 34.6 / 35.8 / 34.8, vs 22.4
  with no retrieval; at k = 25 per category 48.1 / 36.1 / 26.2 / 43.4 / 23.4
  [A1, A2, A3, A4, A5, A8] (Table 3, p. 7)
- C7: RAG over observations, k = 5 / 10 / 25 / 50: overall 41.4 / 38.8 / 38.0 / 37.8, the best
  setting being k = 5 at 44.3 / 30.6 / 41.9 / 40.2 / 44.7; more observations lower the overall
  score, which the authors take as a signal-to-noise effect
  [A1, A2, A3, A4, A5, A8] (Table 3, Sec. 6.1, p. 7)
- C8: RAG over session summaries, k = 2 / 5 / 10: overall 29.9 / 32.5 / 31.5 despite overall
  recall 61.5 / 75.1 / 90.7; the authors suggest summarising loses information
  [A1, A2, A3, A4, A5] (Table 3, Sec. 6.1, p. 7)
- C9: Overall retrieval recall@k for k = 5 / 10 / 25 / 50: dialogue turns 58.8 / 67.5 / 79.9 /
  84.8; observations 49.6 / 57.1 / 66.0 / 71.1 [A1, A2, A5] (Table 3, p. 7)
- C10: The authors conclude temporal and open-domain questions are the hardest: LLMs struggle with
  time concepts, and imperfect retrieval can degrade parametric open-domain knowledge
  [A1, A2, A3, A4, A8] (Sec. 6.1, p. 7)
- C11: The introduction's summary: long context and RAG improve QA by 22–66% but lag humans by
  56%, and by 73% on temporal reasoning; long-context LLMs are 83% below the base model on
  adversarial questions [A1, A2, A3, A4, A5, A8] (Sec. 1, p. 3)
- C12: Event summarisation FactScore precision / recall / F1: Mistral-7B 27.1 / 19.8 / 23.0;
  Llama-2-70B 36.3 / 22.7 / 28.3; gpt-4-turbo 51.6 / 41.8 / 45.1; gpt-3.5-turbo 45.3 / 46.5 /
  45.9 [A1, A2, A4, A6, A7] (Table 4, p. 8)
- C13: Long context does not help summarisation: gpt-3.5-turbo-16k gets 42.3 / 37.8 / 39.9, 3.0
  precision and 8.7 recall points below 4K gpt-3.5-turbo
  [A1, A2, A4, A6, A7] (Table 4, Sec. 6.2, p. 8)
- C14: Summary errors fall into five kinds: missing information, hallucination, misread dialogue
  cues, wrong speaker, and trivia treated as salient (manual analysis, no frequencies)
  [A1, A7] (Sec. 6.2, p. 8, Table 7, p. 19)
- C15: MiniGPT-5 with 5 retrieved observations beats the turns-only base: BLEU-1/2 59.7/35.1 vs
  57.1/34.2, ROUGE-L 13.6 vs 12.4, MM-Relevance 57.8 vs 56.1 [A1, A9] (Table 6, p. 18)
- C16: Summary context helps only at k = 1 (MM-Relevance 56.9 vs 56.1; 55.1 and 55.2 at k = 2 and
  5), and observations weaken as k grows (57.8, 57.1, 56.5 at k = 5, 10, 25)
  [A1, A9] (Table 6, p. 18)
- C17: MM-Relevance falls as dialogue history lengthens, and retrieval augmentation reduces the
  drop somewhat [A1, A9] (Fig. 4, p. 8, Sec. 6.3, p. 9)

## Implementation notes

- QA prompts, the answer normalisation and how an "unanswerable" adversarial answer is scored are
  not given in the paper (source: Sec. 4.1, p. 5); the released code's handling is below
- The Fig. 2 adversarial example offers two options, a plausible answer or "Not answerable";
  whether all adversarial questions are asked this way is not said in the paper
  (source: Fig. 2, p. 2)
- Every category 5 question is posed as a two-option "(a)/(b)" choice between the stored answer and
  "Not mentioned in the conversation" (GPT) or "No information available" (Hugging Face), in random
  order (source: authors' code (post-v1 release), not the paper: snap-research/locomo@3eb6f2c,
  `task_eval/gpt_utils.py` lines 245-252, `task_eval/hf_llm_utils.py` lines 254-261)
- Category 5 is scored 1 or 0, not by F1: 1 if the output contains "no information available" or
  "not mentioned", ignoring case (source: authors' code (post-v1 release), not the paper:
  snap-research/locomo@3eb6f2c, `task_eval/evaluation.py` lines 216-221)
- Category 1 (multi-hop) is scored by partial F1 over sub-answers; categories 2, 3 and 4 by F1 on
  the whole answer (source: authors' code (post-v1 release), not the paper:
  snap-research/locomo@3eb6f2c, `task_eval/evaluation.py` lines 208-214)
- Category 3 gold answers are cut at the first ";" (source: authors' code (post-v1 release), not the
  paper: snap-research/locomo@3eb6f2c, `task_eval/evaluation.py` lines 203-204)
- Category 2 questions get the suffix "Use DATE of CONVERSATION to answer with an approximate date."
  (source: authors' code (post-v1 release), not the paper: snap-research/locomo@3eb6f2c,
  `task_eval/gpt_utils.py` lines 243-244, `task_eval/hf_llm_utils.py` lines 252-253)
- How questions were written and assigned to categories, and how the human row was measured, are
  not described (source: Sec. 4.1, p. 5)
- The paper does not state how "Overall" is aggregated (source: Table 2-3, p. 7)
- In the released code, Overall is the sum of per-question scores over the number of questions, i.e.
  weighted by category count (source: authors' code (post-v1 release), not the paper:
  snap-research/locomo@3eb6f2c, `task_eval/evaluation_stats.py` lines 94-108)
- Temperature 0, top_p 1, OpenAI and Hugging Face APIs as of January 2024
  (source: App. C.2, p. 17)
- Code and data are announced at snap-research.github.io/locomo, under CC BY-NC 4.0 (source:
  footnote 1, p. 1; App. B.2, p. 15). Some of the repository's code and its README were read, the
  data was not (source: authors' code (post-v1 release), not the paper:
  github.com/snap-research/locomo@3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376)

## Limitations / open questions

- Admitted: mostly LLM-written data that may miss real conversations' nuances; web images without
  personal visual consistency; English only; closed-source generators; long-form answers are hard
  to score automatically (Sec. 8, p. 9).
- **Category-to-column mapping, the paper:** it gives names, definitions, counts and the numbers
  (1) single-hop, (2) multi-hop, (3) temporal, (4) open-domain, (5) adversarial (Sec. 4.1, p. 5),
  but no mapping from the released data to names.
- **Category-to-column mapping, the released data** (source: authors' code (post-v1 release), not
  the paper; snap-research/locomo@3eb6f2c): the `category` integers are **1 = multi-hop, 2 = temporal,
  3 = open-domain, 4 = single-hop, 5 = adversarial**, so the paper's (2) is multi-hop while the
  data's 2 is temporal. Three places agree: `task_eval/evaluation.py` lines 208-217 (comments on
  categories [2, 3, 4], [1] and [5]); `task_eval/hf_llm_utils.py` line 251 ("Temporal (2) and
  Adversarial (5)"), with the same suffix for category 2 in `task_eval/gpt_utils.py` lines
  243-244; and `task_eval/evaluation_stats.py` line 98, whose print order [4, 1, 2, 3, 5] is the
  paper's table order only under this mapping. Repository issues #3, #5 and #6 (open) and #29
  (closed as a duplicate of #6) raise the question; no maintainer reply was seen, so the mapping
  rests on the code, not on an author statement.
- **For A-Mem ([[xu2025amem]]):** its column order (multi-hop, temporal, open-domain,
  single-hop, adversarial) is categories 1 to 5 in integer order, so its table labels match the
  code's mapping. Its text's "multi-hop" examples use the Temporal column's numbers, as would
  happen if id 2 were read with the paper's (2) = multi-hop. This supports
  [[xu2025amem#A6]] (tables right, text wrong). Reader's inference: A-Mem's code was not checked.
- **Public data is a subset** (source: authors' repository (post-v1 release), not the paper;
  snap-research/locomo@3eb6f2c, `README.MD` Note 1): `data/locomo10.json` holds 10 of the 50
  conversations, sampled to keep the longest with high-quality annotations. Table 5's counts and
  the 7,512 total therefore don't describe what is evaluated on that file.
- Internal inconsistency: Table 5's shares for multi-hop (14.6%) and open-domain (3.9%) differ
  from the counts' ratios (1,104/7,512 = 14.7%; 285/7,512 = 3.8%) (Table 5, p. 16).
- Internal inconsistency: the text gives gpt-4-turbo's overall F1 as 32.4, Table 2 as 32.1
  (Sec. 6.1, Table 2, p. 7). Reader's inference: count-weighting, as the released code does (see
  Implementation notes), gives 32.4 for that row, so Table 2's 32.1 looks like the typo.
- Internal inconsistency: the text reports a 5% gain with top-5 observations; Table 3 shows 41.4
  vs 22.4 without retrieval, and 37.8 for 16K long context. The most literal comparison, top-5
  observations (41.4) vs top-5 dialog turns (31.7), is 9.7 points (Sec. 6.1, Table 2-3, p. 7).
- Internal inconsistency: gpt-4-turbo's precision lead over gpt-3.5-turbo is given as 5.3%;
  Table 4 has 51.6 vs 45.3, 6.3 points (Sec. 6.2, Table 4, p. 8).
- Table 3 prints multi-hop recall@10 for dialogue retrieval as 247.4, impossible for a
  percentage (Table 3, p. 7).
- C11's percentages come without a formula. Reader's check: 83% matches 2.1 vs 12.8 and 73%
  matches temporal 25.0 vs 92.6 (long context, not RAG's 42.1); the 14% summarisation gap in the
  same list is about 13% by Table 4's F1 (Sec. 1, p. 3).
- C10 vs Table 2: adversarial, not temporal or open-domain, is lowest for long context, and
  observation RAG lifts temporal to about 42 (reader's observation, Table 2-3, p. 7).
- Reader's check: weighting the categories by Table 5's counts gives "Overall" within 0.5 points
  for Table 3's retrieval rows, but 91.1 for the human row (printed 87.9) and 32.6 for 16K long
  context (printed 37.8). The released code is count-weighted too (see Implementation notes), so the
  human and 16K rows stay unexplained (Table 2-3, p. 7).
- Single run per model; no error bars or significance tests (App. C.2, p. 17).

## Related

- related [[xu2025amem]]: A-Mem evaluates on LoCoMo QA and reports per-category scores
  whose text and tables disagree on multi-hop vs temporal.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

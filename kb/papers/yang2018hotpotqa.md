---
id: yang2018hotpotqa
title: "HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering"
authors: [Zhilin Yang, Peng Qi, Saizheng Zhang, Yoshua Bengio, William W. Cohen, Ruslan Salakhutdinov, Christopher D. Manning]
year: 2018
venue: EMNLP 2018 (arXiv v1 read)
url: https://arxiv.org/abs/1809.09600
arxiv: 1809.09600
doi:
pdf_sha256: 1ff47fefeb264db40b96dd9044835bf3c400d318d3272eb86cf6cc3d35697023
tags: [benchmark, question-answering, multi-hop-qa, retrieval, supporting-facts, wikipedia]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# HotpotQA: A Dataset for Diverse, Explainable Multi-hop Question Answering

## TL;DR

112,779 crowd-written Wikipedia questions needing two paragraphs, with gold supporting sentences,
in distractor (2 gold + 8) and full-wiki settings. An RNN baseline gets answer F1 58.28 (distractor
dev) but 34.36 (full wiki); annotator performance on 1,000 samples is 91.40.

## Problem

Earlier QA datasets mostly allowed single-paragraph reasoning (SQuAD, TriviaQA, SearchQA), or built
multi-hop questions from knowledge-base schemas that limit diversity (QAngaroo,
ComplexWebQuestions), and gave no supervision on which text supports the answer (Sec. 1, pp. 1-2).

## Method

Collection (Sec. 2, pp. 2-3, Alg. 1, p. 3, App. A, p. 11):
- Corpus: English Wikipedia dump of 1 October 2017, WikiExtractor, CoreNLP 3.8.0 tokenisation.
- A directed hyperlink graph over first paragraphs. A bridge question is written about an edge
  (a, b) with b drawn from a curated set B of pages (591 WikiProject categories were curated and
  the ones likely to permit multi-hop questions kept).
- A comparison question is written about two entities sampled from one of 42 curated lists.
  Question-type ratio: bridge 0.75; among comparisons, yes/no 0.5 and span answer 0.5.
- Amazon Mechanical Turk workers (ParlAI interface) write question and answer and mark the
  supporting sentences. Answers are text spans of the context, or yes/no.

Splits (Sec. 3, pp. 3-4, Table 1, p. 4): train-easy 18,089 (mostly single-hop, taken from sampled
questions of top-contributing workers); train-medium 56,814 (multi-hop questions a baseline model
answered correctly with high confidence in 3-fold cross-validation, 60% of the multi-hop rest);
train-hard 15,661; dev, test-distractor and test-fullwiki 7,405 each (all hard). Total 112,779.
The three train splits are used together.

Two settings (Sec. 3, p. 4):
- Distractor: 8 paragraphs retrieved by bigram tf-idf with the question as query, shuffled with
  the 2 gold paragraphs.
- Full wiki: only the question; the model must find the paragraphs among the first paragraphs of
  all Wikipedia articles. It has its own test set so that gold paragraphs seen in the distractor
  test set don't leak.

Metrics (Sec. 5.2, p. 7), computed per example and averaged:
- answer exact match (EM) and F1;
- supporting-fact EM and F1 on the set of predicted sentences against the gold set;
- joint: P_joint = P_ans·P_sup, R_joint = R_ans·R_sup, joint F1 their harmonic mean; joint EM is
  1 only if both are exact.

Baseline (Sec. 5.1, pp. 6-7, Fig. 3, p. 7): a reimplementation of Clark and Gardner (2017) with
character and word embeddings, bi-attention and self-attention RNNs, a 3-way yes/no/span output,
and a per-sentence supporting-fact classifier trained jointly. Full wiki: an inverted-index filter
returns at most 5,000 candidate paragraphs, bigram tf-idf picks the top 10, and the
distractor-trained model reads them (Sec. 5.2, p. 7, App. C.1, pp. 11-12, Alg. 2, p. 12).

## Assumptions

- A1: the corpus is the first paragraphs of English Wikipedia articles from the 1 October 2017
  dump (Sec. 3, p. 4, App. A.1, p. 11)
- A2: answers are text spans from the context, or yes/no (Sec. 2, p. 2, Sec. 5.1, p. 6)
- A3: each question is built from a pair of paragraphs, either hyperlinked through a curated
  bridge page or drawn from a curated list of similar entities (Sec. 2, pp. 2-3)
- A4: questions name entities completely, so most are unambiguous without the gold paragraphs
  (Sec. 3, footnote 5, p. 4)
- A5: dev and test hold only "hard" examples, those the 2018 baseline did not answer with high
  confidence in cross-validation (Sec. 3, pp. 3-4)
- A6: the model results are for the paper's RNN reading model with supporting-fact supervision,
  and in full wiki for its top-10 tf-idf retrieval (Sec. 5.1-5.2, pp. 6-7)

## Claims

- C1: The dataset has 112,779 valid examples: 90,564 training (18,089 easy, 56,814 medium, 15,661
  hard) and 7,405 each of dev, test-distractor and test-fullwiki (reader's sum for training)
  [A1, A2, A3] (Table 1, p. 4, Sec. 3, p. 3)
- C2: Answer types in a 100-example sample: person 30%, group/organisation 13, location 10, date 9,
  number 8, artwork 8, yes/no 6, adjective 4, event 1, other proper noun 6, common noun 5
  [A2, A3] (Table 2, p. 5, Sec. 4, p. 5)
- C3: Reasoning types in 100 dev/test examples: bridge entity then second hop (Type I) 42%,
  comparison 27%, answer entity satisfying several properties (Type II) 15%, property inferred
  through a bridge entity (Type III) 6%, other with more than two supporting facts 2%; 6% are
  single-hop and 2% unanswerable [A3, A5] (Table 3, p. 6, Sec. 4, p. 6)
- C4: In 100 train-medium and train-hard examples: Type I 38%, Type II 29%, comparison 20%, other
  7%, Type III 2%, single-hop 2%, unanswerable 2% [A3] (Sec. 4, p. 6)
- C5: Manual analysis finds a similar multi-hop share in train-medium and dev (93.3% vs 92.0%) but
  more Type II in train-medium (32.0% vs 15.0%) [A3, A5] (Sec. 3, p. 4)
- C6: Baseline in the distractor setting, dev / test: answer EM 44.44/45.46, F1 58.28/58.99;
  supporting-fact EM 21.95/22.24, F1 66.66/66.62; joint EM 11.56/12.04, F1 40.86/41.37
  [A1, A2, A3, A5, A6] (Table 4, p. 8)
- C7: Baseline in full wiki, dev / test: answer EM 24.68/25.23, F1 34.36/34.40; supporting-fact EM
  5.28/5.07, F1 40.98/40.69; joint EM 2.54/2.63, F1 17.73/17.85
  [A1, A2, A3, A4, A5, A6] (Table 4, p. 8)
- C8: Full-wiki retrieval, dev / test: MAP 43.93/43.21, mean rank of the two gold paragraphs
  314.71/314.05, Hits@2 39.43/38.67, Hits@10 56.06/55.88; the authors believe the full-wiki drop is
  largely due to the difficulty of retrieving both entities
  [A1, A3, A4, A5, A6] (Table 5, Sec. 5.2, p. 8)
- C9: By question source on dev, bridge vs comparison EM / F1: distractor 43.41/59.09 vs
  48.55/55.05; full wiki 19.76/30.42 vs 43.87/50.70, so bridge questions drop much more
  [A1, A2, A3, A5, A6] (Table 6, Sec. 5.2, p. 8)
- C10: Distractor dev ablation (answer EM / F1): full model 44.44/58.28; without supporting-fact
  supervision 42.79/56.19; also without self-attention 41.59/55.19, or without the character model
  41.66/55.25 [A2, A5, A6] (Table 7, p. 8)
- C11: Without supporting-fact supervision, dropping train-easy gives 41.61/55.12 and dropping
  train-easy and train-medium 31.07/43.61, against 42.79/56.19 with all three
  [A2, A5, A6] (Table 7, p. 8)
- C12: With oracle context, distractor dev answer EM / F1 rise from 44.44/58.28 to 48.38/63.58
  (gold paragraphs only) and 51.95/66.98 (supporting sentences only)
  [A2, A5, A6] (Table 7, Sec. 5.2, p. 8)
- C13: On 1,000 dev/test samples, the original annotator scored against the references of at least
  three new ones, taking per example the reference that maximizes F1:
  answer EM / F1 83.60/91.40, supporting facts 61.50/90.04, joint 52.30/82.55; taking the best
  worker pair per example as an upper bound
  (each worker in turn as the prediction against the others): 96.80/98.77, 87.40/97.56, 84.60/96.37
  [A2, A5] (Sec. 5.3, p. 8, Table 8, p. 9)
- C14: On the same samples the baseline gets, gold paragraphs only: answer 65.87/74.67,
  supporting facts 59.76/90.41, joint 41.54/68.15; distractor: 60.88/68.99, 30.99/74.67,
  20.06/52.37; the paper does not say which references these model rows are scored against (see
  Limitations before comparing with Table 4 or Table 7)
  [A2, A5, A6] (Table 8, p. 9)
- C15: Crowd workers agree less on supporting facts than on answers, which the authors say may
  mean the task is more subjective [A2] (Sec. 5.3, p. 9)
- C16: Retrieval on 1,000 samples each is about as hard for train-medium as for dev and test: MAP
  41.89/42.79/45.92, mean rank 288.19/304.30/286.20, rank of the answer-holding gold paragraph
  82.76/97.93/74.85 [A1, A3, A4, A6] (App. C.2, Table 9, p. 12)

## Implementation notes

- Data and code: https://HotpotQA.github.io (source: Sec. 1, p. 2).
- The paper does not describe answer normalisation (case, articles, punctuation) or how yes/no
  answers score in F1; it says only that EM and F1 follow SQuAD. Use the official evaluation
  script from the project page; not read here (source: assumption).
- Gold paragraphs missing from the candidate pool get rank |S_cand| + 1, so the authors call MAP
  and mean rank upper bounds (source: App. C.1, p. 12).
- Candidate filter: keep documents sharing at least C unigrams/bigrams with the question, raising
  C until at most N = 5,000 remain (source: Alg. 2, p. 12).
- The baseline's training hyperparameters are not given (source: Sec. 5.1, pp. 6-7).

## Limitations / open questions

- About 6% of sampled dev/test questions are answerable from one paragraph and 2% unanswerable
  (Sec. 4, p. 6).
- Table 8's distractor row (answer F1 68.99) and gold-only row (74.67) are far above the same
  model's dev scores (58.28 in Table 4, 63.58 gold only in Table 7). Table 8 is on 1,000 sampled
  examples with newly collected references, and the paper does not say how the baseline is scored
  there; max-F1 scoring over several references, as for the human row, would raise it (reader's
  inference) (Table 4, Table 7, p. 8, Sec. 5.3, p. 8, Table 8, p. 9).
- Internal inconsistency: the text puts the model-to-human gap with distractors at about 30% for
  EM and F1; from Table 8 it is 22.72 (answer EM), 22.41 (answer F1), 30.51 (supporting EM) and
  15.37 (supporting F1) points (reader's computation) (Sec. 5.3, Table 8, p. 9).
- The text calls Type I's 42% "a majority"; it is the largest share, not a majority (Sec. 4, p. 5).
- A mean rank that scores a missing paragraph at |S_cand| + 1 would understate the true rank, so
  "upper bound" fits MAP but not mean rank (reader's inference, App. C.1, p. 12).
- Open question: the dev set is shared by both settings and its gold paragraphs are public through
  the distractor setting; only the test sets are kept apart.
- Open question: "hard" is defined relative to a 2018 model, so it says little about difficulty
  for later models.

## Related

- related [[shinn2023reflexion]]: evaluates reflection on 100 HotpotQA questions.
- related [[zhao2024expel]]: uses 100 distractor-dev questions to test experience reuse.
- related [[jimenezgutierrez2024hipporag]]: uses HotpotQA as a multi-hop retrieval benchmark.
- related [[jimenezgutierrez2025nonparametric]]: HotpotQA is one of its multi-hop sets.
- related [[trivedi2023interleaving]]: evaluates interleaved retrieval and reasoning on HotpotQA.
- related [[yao2023react]]: acts with a Wikipedia API on HotpotQA.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

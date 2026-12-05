---
id: yao2022webshop
title: "WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents"
authors: [Shunyu Yao, Howard Chen, John Yang, Karthik Narasimhan]
year: 2022
venue: NeurIPS 2022 (arXiv v4 read)
url: https://arxiv.org/abs/2207.01206
arxiv: 2207.01206
doi:
pdf_sha256: 131e93080bc8d9ff801ff40bf69b7d12bfd9db018c223fdf03e622928f7ec032
tags: [webshop, benchmark, web-agents, imitation-learning, reinforcement-learning, sim-to-real, language-grounding]
area: llm-agents
area2:
status: read
read: 2026-12-05
---

# WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents

## TL;DR

A simulated shop with 1,181,436 Amazon products and 12,087 instructions: the agent searches, clicks
and buys, scored automatically on attributes, options, price and type. Best learned agents succeed
about 29% of the time (rule baseline 9.6%, human experts 59.6%) and transfer to Amazon and eBay.

## Problem

Interactive grounding benchmarks either lacked real-world language or needed much human effort to
scale, and web tasks were shallow or relied on human feedback (Sec. 1, pp. 1-2, Sec. 2, p. 3).

## Method

Environment (Sec. 3, pp. 3-5, App. A, pp. 16-19):
- A POMDP with deterministic transitions over four page types: search, results, item, item detail.
- Actions: `search[query]` (only on the search page) and `choose[button]` (back to search,
  prev/next, product, option, description/overview, previous, buy) (Table 1, p. 4).
- Two observation modes, HTML (used by humans) and `simple` text (used by all models).
- Search: Pyserini BM25 over title, description, overview and options; deterministic; top 50, 10
  per page (Sec. 3.2, p. 5, App. A.3, p. 16).
- Products: scraped from five Amazon categories; 842,849 unique options, 670 hidden attributes
  (mined as TF-IDF bigrams, filtered by hand), 3.1 attributes and 0.67 options per product on
  average (Sec. 3.2, p. 5, Table 6, p. 16).
- Instructions: crowd workers describe a sampled goal product; vocabulary 9,036, mean 15.9 words.
  Each carries attributes `U_att`, options `U_opt` and a price bound above the target's price.

Reward at `buy` (Eq. 1, p. 5), in [0, 1]:
`r = r_type · (|U_att ∩ Y_att| + |U_opt ∩ Y_opt| + 1[y_price ≤ u_price]) / (|U_att| + |U_opt| + 1)`.
`r_type` comes from the coarse category, fine category and a string match of the nouns and proper
nouns of the two titles (Eq. 6, App. A.5, pp. 16-18; see Limitations).

Metrics (Sec. 3.1, p. 5): task score = 100 × mean reward; success rate (SR) = share of
instructions with r = 1, which can be reached with a product other than the goal.

Splits (Sec. 5.1, p. 7): i.i.d. train / dev / test of 10,587 / 1,000 / 500 instructions; 1,012
training and 54 dev human demonstrations, and human trajectories on all 500 test instructions.

Agents (Sec. 4, pp. 6-7): rule (search the instruction, buy the first result); imitation (IL: BART
writes queries, BERT with cross-attention and ResNet-50 image features scores buttons); RL; IL+RL
(policy gradient on the choice model with the BART queries frozen as top-10 candidates).

## Assumptions

- A1: the environment is a fixed scraped catalogue with deterministic BM25 search and
  transitions (Sec. 3.1-3.2, pp. 4-5)
- A2: success is judged by the automatic reward's string matching of hidden attributes, options,
  price and type (Sec. 3.1, p. 5, App. A.7, pp. 18-19)
- A3: instructions are English, written from one goal product, with attributes, options and a price
  bound (Sec. 3.1, p. 4, App. E, p. 21)
- A4: scores are averaged over the 500 i.i.d. test instructions unless said otherwise
  (Sec. 5.1, p. 7)
- A5: learned agents read the `simple` text mode; humans used HTML (Sec. 3.1, p. 4)
- A6: models are 2022-era fine-tuned BART, BERT and RNN agents trained on the human
  demonstrations and/or the reward, not prompted language models (Sec. 4, pp. 6-7)

## Claims

- C1: Test score / SR (3 trials): rule 45.6/9.6, IL 59.9/29.1, IL+RL 62.4/28.7, human expert
  82.1/59.6, average human 75.5/50.0 [A1, A2, A3, A4, A5, A6] (Fig. 4, p. 8, Sec. 5.2, p. 7)
- C2: RL fine-tuning after IL raises score and lowers SR slightly, shortening trajectories and
  lowering the option sub-score from 45.2 to 38.9 [A1, A2, A3, A4, A6]
  (Sec. 5.3, p. 9, Table 2, p. 8)
- C3: Ablations, score / SR: IL without a pretrained choice model 45.8/10.6, without the
  generated search (instruction as query) 56.0/26.3, RL without IL 52.5/11.2, RNN RL 55.2/17.6
  [A1, A2, A3, A4, A6] (Fig. 4, p. 8, Sec. 5.2, pp. 7-8)
- C4: Adding one past observation and the last five actions to IL lowered the score from 59.9 to
  57.3 [A1, A2, A3, A4, A6] (Sec. 5.2, p. 8)
- C5: Sub-scores att / option / type / price: rule 66.6/0.0/80.5/86.0, IL 69.3/45.2/86.4/84.0,
  IL+RL 74.0/38.9/89.7/88.7, human expert 81.8/73.9/94.4/97.7; the largest human gap is on options
  [A1, A2, A3, A4, A5, A6] (Table 2, p. 8, Sec. 5.3, p. 8)
- C6: Average states visited / items checked / searches: IL 9.4/1.6/1.3, IL+RL 4.5/1.0/1.0, human
  expert 11.3/1.9/1.4 [A1, A4, A5, A6] (Table 2, p. 8)
- C7: Using the instruction as the query, the goal item is on page 1 32.2% of the time, on pages
  2-5 11.7%, and not in the top 50 56.1% [A1, A3] (Fig. 2, p. 4, App. A.3, p. 16)
- C8: A choice oracle that knows the hidden reward and tries every returned item and option gets
  score / SR 94.9/85.4 with the instruction as query, 94.5/84.2 with the IL BART query, 94.5/85.6
  with the expert's first and 95.5/87.8 with the expert's last query, so choosing is a larger
  bottleneck than querying [A1, A2, A3, A4] (Table 4, Sec. 5.3, p. 9)
- C9: Zero-shot on 100 test instructions, manually scored, Amazon score / SR: rule 45.8/19%, IL
  61.5/27%, IL+RL 65.9/25%, human 88.2/65% [A2, A3, A6] (Table 5, Sec. 5.4, p. 10)
- C10: The same on eBay: rule 31.7/7%, IL 58.2/21%, IL+RL 62.3/21%, human 79.7/40%
  [A2, A3, A6] (Table 5, p. 10)
- C11: On Amazon humans take 815 s per episode on average, the IL and IL+RL agents under 8 s
  [A6] (Sec. 5.4, p. 10)
- C12: The automatic reward under-scores relative to manual re-scoring of 100 trajectories each:
  average workers 74.9 vs 76.3 (Pearson 0.856), experts 81.5 vs 89.9 (0.773); 87.0% of automatic
  scores of average workers are within 10% of manual; manual scores are never lower
  [A1, A2, A3] (App. A.7, pp. 18-19, Table 8, p. 19)
- C13: At test time, taking the top-1 query instead of sampling from the top 5 slightly helps
  (score / SR 61.96/30.80 vs 60.56/29.00), while taking the top-1 button instead of sampling hurts
  a lot (45.10/24.93) [A1, A2, A3, A4, A6] (Table 9, App. C.3, p. 20)
- C14: Removing images from IL barely changes score / SR (60.3/28.4 vs 60.6/29.0) and lowers the
  variance across 3 seeds; instructions and reward use only text
  [A1, A2, A3, A4, A6] (Table 10, App. C.4, p. 20)
- C15: Human performance varies widely: among 8 evaluated workers the best scores 87.4 (SR 69.5%)
  and the worst 45.8 (SR 10%) [A1, A2, A3, A5] (App. A.6, p. 18)

## Implementation notes

- Code, data and demos: https://webshop-pnlp.github.io (source: footnote on p. 1)
- IL: batch 1 with 32 accumulation steps, lr 2e-5, 10 epochs; about 2 h on an RTX 2080
  (source: App. C.1, p. 19)
- RL: 4 environments, 100,000 steps, BPTT every 8, Adam lr 1e-5 (Transformer) or 5e-4 (RNN); about
  27 h on an RTX 3090 (source: App. C.2, p. 20)
- IL data: 1,421 instruction-query pairs and 9,558 click samples from the 1,012 training
  trajectories (source: Sec. 4.2, p. 6)
- No episode step limit is stated in the paper; take it from the environment code or the paper
  being reproduced (source: assumption)
- The exact `TextMatch` and `r_type` rules should be taken from the released code, not read here
  (source: assumption)

## Limitations / open questions

- Attribute labels are hand-filtered and may carry the labeller's bias; catalogue is US, English
  (App. E, pp. 21-22).
- Attributes can be too generic and options so specific that an agent can follow them and ignore
  the rest of the instruction; images and reviews are unused (App. E, p. 22).
- Eq. 6 as printed gives r_type = 0.5 for a title match above 0.2 with both categories matching and
  1 "otherwise", which looks wrong (reader's inference, Eq. 6, p. 17).
- Internal inconsistency: the text says RL from pretrained BERT is worse than the rule baseline,
  but Fig. 4 shows RL 52.5/11.2 above rule 45.6/9.6 (Sec. 5.2, p. 8, Fig. 4, p. 8).
- Internal inconsistency: IL+RL trajectory length is 4.8 in the text and 4.5 in Table 2 (p. 9,
  p. 8); the human Amazon score is 88.0 in the text and 88.2 in Table 5 (p. 10).
- Internal inconsistency: 113 sub-category queries in Sec. 3.2, 313 sub-categories in App. A.1;
  the five categories include "makeup" in one and "beauty" in the other (p. 5, p. 16).
- The abstract's "over 1,600" demonstrations exceeds 1,012 + 54 + 500 = 1,566 (reader's sum,
  Abstract, p. 1, Sec. 5.1, p. 7).
- The abstract's best SR of 29% is IL (29.1); the introduction's best agent is IL+RL, by score
  (62.4, SR 28.7) (p. 1, p. 3).
- Open question: v4 changes the choice-oracle result according to the arXiv comment, so numbers
  quoted from earlier versions of Table 4 may differ.

## Related

- related [[shinn2023reflexion]]: tests reflection on 100 WebShop requests, with little gain.
- related [[zhao2024expel]]: reuses experience on 100 WebShop tasks with a modified deterministic
  version of the environment.
- related [[shridhar2021alfworld]]: the other interactive text benchmark these agent papers use.
- related [[yao2023react]]: acts in WebShop with an LLM.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

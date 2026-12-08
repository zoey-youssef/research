---
id: hao2023reasoning
title: "Reasoning with Language Model is Planning with World Model"
authors: [Shibo Hao, Yi Gu, Haodi Ma, Joshua Jiahua Hong, Zhen Wang, Daisy Zhe Wang, Zhiting Hu]
year: 2023
venue: EMNLP 2023
url: https://arxiv.org/abs/2305.14992
arxiv: 2305.14992
doi:
pdf_sha256: 3babff1eb4eb47d19dd9eb5a5bb11d433c34370e308c0be9ad75ea7d8ab76dfe
tags: [llm-reasoning, mcts, llm-world-model, planning, self-evaluation]
area: llm-agents
area2: model-based-rl
status: read
read: 2026-12-08
---

# Reasoning with Language Model is Planning with World Model

## TL;DR

RAP runs MCTS where a frozen LLM proposes actions and predicts next states, rewarded by likelihood,
confidence or self-evaluation. It beats chain-of-thought on Blocksworld, GSM8K and PrOntoQA; on
2-6 step Blocksworld, LLaMA-33B with RAP is reported 33% (relative) above GPT-4 CoT.

## Problem

Chain-of-thought produces a chain autoregressively, with no model of the state the steps lead
to, no reward to steer by and no way to explore alternatives (Sec. 1, pp. 1-2).

## Method

### Setup

- A reasoning task is cast as an MDP of states and actions in text; the LLM samples actions from
  one prompt and, with another prompt, predicts the next state, without interacting with any
  external environment (Sec. 3.1, pp. 3-4). For maths one prompt does both (App. C.2, p. 16).
- Blocksworld: state = block configuration; actions = the currently valid stack, unstack, put and
  pickup instructions, generated from the domain rules rather than the LLM; the LLM predicts the
  changed conditions (Sec. 4.1, p. 6).
- GSM8K: action = a new sub-question, state = intermediate values obtained by answering it
  (Sec. 4.2, p. 7). PrOntoQA: state = the fact in focus, action = a rule to apply (Sec. 4.3, p. 8).
- The three tasks have one agent and no hidden information or opponent (reader's reading of
  Sec. 4, pp. 6-8).

### Architecture and sizes

- MCTS with four phases per iteration: selection by UCT, Q(s,a) + w sqrt(ln N(s) / N(child));
  expansion by sampling d actions and predicting their next states (Blocksworld instead takes the
  currently valid actions from the domain rules, Sec. 4.1, p. 6); simulation to a terminal
  state, taking at each step the candidate with the largest local reward (cheap reward parts
  only); back-propagation of rewards into Q (Sec. 3.3, pp. 4-6, Eq. 1, p. 5, Alg. 1, p. 14).
- Changes from classic MCTS: a fixed number of sampled actions when they cannot be enumerated,
  and unvisited actions get a Q estimate from lightweight local rewards before UCT (App. A, p. 13).
- The output trace is chosen after a fixed number of iterations; the highest-reward iteration's
  path often works best (Sec. 3.3, p. 6). RAP-Aggregation combines the answers of several traces
  where only the final answer matters (Sec. 3.4, p. 6).
- Rewards: log-probability of the action, confidence (share of the most frequent sampled state),
  self-evaluation (probability of "Yes" to "Is this reasoning step correct?") and task heuristics
  (Sec. 3.2, p. 4).
- Budgets: 10 or 20 iterations on Blocksworld, 1 to 10 on GSM8K, 20 on PrOntoQA, 10 on the full
  Blocksworld; baselines include CoT pass@10 and self-consistency with 10 samples (GSM8K) and 20
  (PrOntoQA); demonstrations are 4-shot where stated; 6-step search spaces can reach 5^6
  (Table 1, p. 7, Table 2, Fig. 5, Sec. 4.3, p. 8, Sec. 5.1, p. 9).
- d, depth limit L, w, LLM calls, tokens and latency per problem are not reported (reader's
  reading of Sec. 4, pp. 6-8, Alg. 1, p. 14).

### Objective

- No training. Blocksworld reward: action log-probability and goal conditions met, with a very
  large reward when all are met (Sec. 4.1, p. 6). GSM8K: r = self-eval^α × confidence^(1-α), and
  Q is the maximum over futures of the mean reward (Sec. 4.2, pp. 7-8, Eq. 2, p. 8). PrOntoQA:
  self-evaluation, same Q (Sec. 4.3, p. 8).

### Training and compute

- No weight updates. LLaMA-33B by default, Llama-2 70B for the full Blocksworld, GPT-4 as a
  baseline; sampling temperature 0.8, generation cut at 2048 tokens or a newline; 4 NVIDIA A5000
  24 GB GPUs (Sec. 4, p. 6, Sec. 5.1, p. 9, App. B, p. 13).

### Design choices

- Predicting states, not only actions, so that valid actions can be recognised and dead ends
  backed up (Sec. 4.1, p. 7, Sec. 4.3, p. 9). No ablation removes the state prediction.
- Combined rewards (C6, C7).
- Reward computed with the history hidden: the current state is posed as a new problem
  (Sec. 4.1, p. 7). No ablation.
- Demonstrations truncated to match the remaining difficulty (adaptive prompting) on the full
  Blocksworld (App. E, p. 19). No ablation.

## Assumptions

- A1: The task is a single-agent, fully observed reasoning or planning problem that can be written
  as states and actions in text (reader's inference, Sec. 3.1, pp. 3-4).
- A2: A frozen LLM predicts next states well enough from a prompt with demonstrations (Sec. 3.1, p.
  4, p. 10).
- A3: A reward usable at each step can be computed (from the LLM or a task heuristic) (Sec. 3.2,
  p. 4).
- A4: In Blocksworld the valid actions and the goal test come from the domain's rules (Sec. 4.1,
  p. 6).
- A5: The model exposes token probabilities, which the action-likelihood and self-evaluation rewards
  are computed from; an API without them could not compute these rewards as defined (reader's
  inference, Sec. 3.2, p. 4).

## Claims

- C1: Blocksworld (at most 5 blocks) with LLaMA-33B and 4-shot prompts, success on 2/4/6-step cases
  (30/57/114): CoT 0.17/0.02/0.00, CoT
  pass@10 0.23/0.07/0.00, GPT-4 CoT 0.50/0.63/0.40, RAP with 10 iterations 1.00/0.86/0.26, RAP with
  20 iterations 1.00/0.88/0.42 [A1, A2, A3, A4, A5] (Table 1, p. 7, Sec. 4.1, pp. 6-7).
- C2: RAP averages 64% success over those cases, a 33% relative gain over GPT-4 CoT, finding a
  plan for 42% of 6-step cases within 20 iterations [A1, A2, A3, A4, A5] (Sec. 4.1, p. 7, Abstract).
- C3: GSM8K accuracy with LLaMA-33B and the same 4-shot examples for all methods: CoT 29.4 (46.8
  with 10-sample self-consistency), least-to-most 25.5 (42.5), RAP 40.0 at 1 iteration and 48.6 at
  10, 51.6 with aggregation [A1, A2, A3, A5] (Table 2, p. 8).
- C4: At every number of samples or iterations from 1 to 10 on GSM8K, RAP with aggregation beats
  the CoT and least-to-most baselines, with LLaMA-33B [A1, A2, A3, A5]
  (Fig. 5, Sec. 4.2, p. 8, Sec. 4, p. 6).
- C5: PrOntoQA with LLaMA-33B ("true" ontology, random rule order, 500 examples, 3-5 hops, 20
  iterations): prediction / proof accuracy is 87.8/64.8
  for CoT, 89.8/- for CoT with 20-sample self-consistency and 94.2/78.8 for RAP [A1, A2, A3, A5]
  (Table 3, Sec. 4.3, p. 8, Sec. 4, p. 6).
- C6: Blocksworld reward ablation (success): likelihood + heuristic 0.88, with self-evaluation
  added 0.91, likelihood only 0.46, heuristic only 0.21, self-evaluation only 0.14, none 0.02; the
  likelihood reward is called essential for plan generation [A1, A2, A3, A4, A5]
  (Table 5, App. F, pp. 19-20, Sec. 5.2, p. 9).
- C7: GSM8K reward ablation with LLaMA-33B on the first 300 examples (1 iteration / 10 /
  aggregated): confidence + self-evaluation 0.410/0.450/0.503, confidence only 0.350/0.447/0.490,
  confidence + likelihood 0.373/0.423/0.443; the likelihood reward hurts at more iterations [A1, A2,
  A3, A5] (Table 6, App. F, pp. 19-20, Sec. 4, p. 6).
- C8: Full Blocksworld (a 602-case set, less the demonstration pool; Llama-2 70B; 4-shot from that
  pool; 10 iterations), overall success CoT vs RAP: 0.08 vs 0.65 when demonstrations are matched to
  the known minimum plan length (Easy), 0.05 vs 0.51 when drawn from all lengths (Hard). Only RAP
  also uses the adaptive prompting of App. E [A1, A2, A3, A4, A5]
  (Table 4, Sec. 5.1, p. 9, App. E, p. 19).
- C9: In that study CoT drops severely on cases needing six or more steps while RAP maintains a
  relatively high success rate; at 12 steps RAP has 0.32 (Easy) and 0.09 (Hard), CoT 0.00
  [A1, A2, A3, A4, A5] (Table 4, Sec. 5.1, p. 9).
- C10: RAP is a general framework that improves LLM reasoning whatever the model's intrinsic
  ability, shown on plan generation, maths and logic [A1, A2, A3, A5] (Sec. 5.1, p. 9, Sec. 6, p.
  9).
- C11: Self-evaluation helps where errors are easier to spot than to avoid, as in maths; the
  likelihood reward is indicative where a step is short and formulaic, as in Blocksworld, and noisy
  where steps are free text [A3, A5] (App. F, p. 20).

## Implementation notes

- Terminal nodes skip expansion and go straight to back-propagation; nodes end when the goal is met
  or the depth limit is reached (source: Sec. 3.3, p. 5, Sec. 4.1, p. 6).
- How Blocksworld backs rewards into Q is not given beyond aggregating future rewards; the max of
  mean future reward is stated for GSM8K and PrOntoQA (source: Sec. 3.3, p. 6, Eq. 2, p. 8).
- The paper gives no values for d, L, w or α; the authors' code was not read
  (source: assumption).
- Prompts for each task are printed (source: App. C, pp. 13-18).

## Limitations / open questions

- Frozen LLMs, whose abilities may bound the world model; fine-tuning and external tools are left
  to future work (p. 10).
- The GSM8K text gives 48.8% for RAP where Table 2 gives 48.6 (Sec. 4.2, Table 2, p. 8).
- Table 5 does not say which problems or iteration count it uses (App. F, p. 19). Its first row,
  0.88, equals Table 1's 4-step value for 20 iterations, so it may be that setting (reader's
  inference, Table 1, p. 7, App. F, p. 20).
- Failure modes the authors name: the likelihood reward is not reliable for a distant goal
  (Sec. 4.1, p. 6), and self-evaluation helps little in Blocksworld, where judging an action itself
  needs multi-step reasoning (App. F, p. 20).
- Open question: RAP's search spends many LLM calls against one for plain CoT; cost per solved
  problem is not compared.
- Open question: nothing separates the value of the LLM's own state prediction from the search; no
  run uses exact transitions as a control.
- Open question: the setting has no opponent, chance or hidden state, so UCT with deterministic
  child states says nothing about games with them.

## Related

- related [[schrittwieser2020mastering]]: MCTS with a learned model; RAP uses a prompted LLM as the
  model instead (App. D, p. 19).
- related [[karten2025pokechamp]]: puts an LLM inside game-tree search, with a simulator for
  transitions where RAP asks the LLM for them.
- related [[shinn2023reflexion]]: also uses the LLM's own evaluation as feedback (cited, Sec. 2,
  p. 2).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

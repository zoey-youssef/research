---
id: zhang2026generalist
title: "Towards Generalist Game Agents: A Survey of Foundation Models in Virtual Worlds"
authors: [Kuan Zhang, Dongchen Liu, Qiyue Zhao, Tianyu Xin, Yue Su, Haisheng Wang, Han Yin, Hongbo Ma, Peize Li, Tianjun Gu, Xiangnan Wu, Xinran Zhang, Yongxuan Li, Zirong Chen, Yiming Li]
year: 2026
venue: TMLR 2026
url: https://arxiv.org/abs/2605.09965
arxiv: 2605.09965
doi:
pdf_sha256: f7035bef714b1a9a38dd9916bebea676ef78b388c6f863894d5a5c033991938b
tags: [survey, foundation-models, video-games, generalization, benchmark]
area: game-agents
area2: llm-agents
status: read
read: 2026-12-19
---

# Towards Generalist Game Agents: A Survey of Foundation Models in Virtual Worlds

## TL;DR

A survey of LLM, VLM, VLA and world-model game agents in four pillars (data, model, harness,
benchmark). It argues generality claims need coverage and transfer measured under a declared
protocol, and finds no step of its roadmap passed yet.

## Problem

Past game AI produced specialists; whether foundation-model agents are generalists is unclear
because data, harness and evaluation choices all shape the measured score (Abstract, Sec. 1,
pp. 1-3).

## Method

### Setup

- Window January 2024 to April 2026, with targeted updates to 21 October 2026; expert-curated
  with citation snowballing, not a systematic query; 263 cited works (Sec. 1.1, p. 4).
- No new gameplay or training experiments; its numbers are recomputed from published scores
  (Sec. 8.2, p. 51).
- The claims below are the survey's own assertions and recomputations; surveyed papers' results
  belong in their own notes.

### Architecture and sizes

- Four eras: symbolic, deep RL, foundation models, and a prospective "creator" that generates
  worlds (Table 2, pp. 7-8).
- Models in four classes: LLM, VLM, VLA and world action models (WAM) (Sec. 4, pp. 15-16).
- Harness in six parts: perception, action, reasoning, real-time reactivity, memory, adaptive
  learning (Sec. 5, pp. 22-29).
- Benchmarks in five levels by the least model class the interface admits: rules, reasoning,
  social, visual agency, cross-game generalisation (Sec. 6.1, pp. 31-32).

### Objective

- A goal-conditioned POMDP. Competence is the score normalised between a stated lower anchor and
  a human or expert anchor, averaged over goals (Eq. 2, p. 6).
- An (ε, δ)-generalist reaches competence 1-ε on at least a 1-δ share of games, with weights and
  harness fixed across them (Definition 1, Eq. 3, p. 6).
- Train-test gap: the difference of mean competence between the two game distributions
  (Eq. 4, p. 7).

### Training and compute

- none

### Design choices

- The deployed model plus harness is the policy that is evaluated (Sec. 2.2, p. 6).
- Cross-benchmark scores are not pooled; four benchmarks are compared each on its own scale
  (Sec. 6.4, pp. 40-43).

## Assumptions

- A1: An expert-curated, English-language corpus with the cutoffs above; many systems are
  preprints or release notes, not reproduced (Sec. 1.1, Sec. 8.2, p. 4, p. 51).
- A2: Recomputed figures inherit their sources' prompts, interfaces, budgets and sampling noise
  (Sec. 8.2, p. 51).
- A3: Roadmap priorities are hypotheses for experiments, not causal findings (Sec. 7.2, p. 46).

## Claims

- C1: Scoring many games does not show transfer to unseen ones, and a mean score can hide games
  that fail, so competence depth and the share of games above a threshold should both be
  reported, with a declared train-test split [] (Sec. 2.2, pp. 6-7).
- C2: On OmniGameArena's seven solo games a model can have the higher mean but the lower coverage
  (0.392 and 2/7 at 0.5 against 0.375 and 3/7), and none of ten VLMs reaches 0.9 on any of them
  [A1, A2] (Sec. 6.4, Table 9, pp. 40-42).
- C3: GameVerse's reflection gains are adaptation on the same tasks with fixed weights, not
  transfer; recomputed means rise from 30.26 to 36.76 for Gemini-2.5-Pro [A2] (Sec. 6.4,
  Table 9, pp. 40-41).
- C4: State APIs change the observation channel and semantic skills the action space, so their
  gains belong to the model-harness system; fair tests swap models in one harness and ablate
  harness parts in one model, with matched budgets [] (Sec. 5.6, p. 29).
- C5: Generality "depends on support over decisions, not only the number of titles"; more hours may
  therefore improve frequent motor patterns without covering rare goals or unfamiliar mechanics
  (said of NitroGen's extracted actions) [A1] (Sec. 3.4, p. 15).
- C6: A shared input or output format does not establish shared action semantics across games;
  motor reuse, key remapping and changed mechanics should be tested separately [] (Sec. 4.4,
  p. 22).
- C7: VLM agents that act through generated code, APIs or skill libraries are confined to
  slow planning by latency and coarse control [A1] (Sec. 4.2, p. 19).
- C8: World action models for games are largely underexplored [A1] (Sec. 4.4, p. 22).
- C9: Differences between broad and deep systems illustrate design choices and do not show that
  breadth costs depth; that needs one architecture trained on progressively broader game sets
  [A1] (Sec. 7.1.2, p. 45).
- C10: Five trade-offs recur: data scale, fidelity and diversity; breadth and depth; reasoning and
  reaction time; harness and end-to-end model; code engine and world model [A1] (Sec. 7.1,
  pp. 44-46).
- C11: Real-time 3D games other than Minecraft, continuous-control games and social games over
  long time spans lack large annotated data [A1] (Sec. 3.3, p. 13).
- C12: Current evidence does not show any of the five roadmap steps (one game, related games,
  different games, adaptation to unknown games, generated worlds) as passed [A1, A3]
  (Table 11, Sec. 7.2, pp. 46-50).
- C13: Success on local tasks does not give reliable long-horizon completion: GameHorizon's strongest
  model passes 41 of 62 Minecraft subtasks but 9 of 20 long tasks (different formats, so the rates
  can't be subtracted) [A1, A2] (Sec. 6.4, Table 9, pp. 41-42, Sec. 8.1, p. 51).
- C14: The action interface changes measured performance, and semantic commands don't uniformly
  help: GameWorld's Qwen3.8-Flash-Next succeeds on 29.80% of tasks with semantic commands and
  36.86% with computer-use actions [A1, A2] (Sec. 6.4, Table 10, pp. 42-43).

## Implementation notes

- Reporting checklist for an evaluation: goals, seeds, co-players, memory reset rules,
  observation and action access, step and wall-clock budgets, and whether the game pauses
  (source: Sec. 2.2, p. 6).
- Coverage needs per-game scores with both anchors; a random baseline alone does not give the
  expert-normalised scale (source: Sec. 6.3.2, p. 40).

## Limitations / open questions

- The authors name heterogeneous evidence, coverage narrower than generalisation, and curatorial
  choices (Sec. 8.2, p. 51).
- Reader's observation: GameVerse, one of the four compared benchmarks, shares authors with the
  survey.
- Reader's observation: Sec. 7.1.3 sets VideoGameBench's 0.48% in real time against 1.6% with
  pausing; those are different game sets (10 test games, 3 Lite games), see
  [[zhang2026videogamebench]] (p. 45).
- Reader's observation: C11 counts Minecraft as well covered, so the gap is about other games.

## Related

- related [[zhang2026gameverse]]: the same group's benchmark, used here to measure reflection; its
  C7 has semantic actions scoring above GUI, while C14 here reports GameWorld going the other way.
- related [[zhang2026videogamebench]]: cited for latency and the knowing-doing gap.
- related [[simateam2025sima]]: surveyed as a VLA agent with RL self-improvement.
- related [[wang2024voyager]]: surveyed as a skill-library agent.
- related [[magne2026nitrogen]]: surveyed as the broadest gamepad data and model.
- related [[wang2025gametars]]: surveyed as a game VLA.
- related [[cheng2025jointly]]: surveyed (JOWA) as a step towards world action models.
- related [[reed2022generalist]]: cited for fixed-weight generality against adaptation.
- related (our setting, untested): its measures fit our many-game setting: report per-game
  scores normalised to random and human, the share of games above a threshold, and held-out
  games separately. It gives no training method for small policies.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

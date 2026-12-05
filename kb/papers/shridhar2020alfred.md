---
id: shridhar2020alfred
title: "ALFRED: A Benchmark for Interpreting Grounded Instructions for Everyday Tasks"
authors: [Mohit Shridhar, Jesse Thomason, Daniel Gordon, Yonatan Bisk, Winson Han, Roozbeh Mottaghi, Luke Zettlemoyer, Dieter Fox]
year: 2020
venue: CVPR 2020 (arXiv v2 read)
url: https://arxiv.org/abs/1912.01734
arxiv: 1912.01734
doi:
pdf_sha256: 84b314c06de82f5a1ff853676d391e05394a2e517986b03faadcbca325c9ee0b
tags: [alfred, benchmark, embodied-agents, instruction-following, vision-language, imitation-learning, ai2-thor]
area: llm-agents
area2: rl-algorithms
status: read
read: 2026-12-05
---

# ALFRED: A Benchmark for Interpreting Grounded Instructions for Everyday Tasks

## TL;DR

ALFRED is a benchmark of household tasks in AI2-THOR: 25,743 language directives over 8,055 expert
demonstrations, acted on from egocentric frames with 13 discrete actions plus pixel masks. A
seq2seq baseline stays at 4% task success or less on every split; humans reach 91% on unseen test.

## Problem

Language-to-action benchmarks were mostly navigation or question answering, in static scenes or
with class-label object choice. ALFRED asks for long, compositional tasks with object interaction,
irreversible state changes, partial observability and both high-level goals and step-by-step
instructions written by people (Sec. 1-2, pp. 1-3, Table 1).

## Method

- Seven task types: Pick & Place, Stack & Place, Pick Two & Place, Clean & Place, Heat & Place,
  Cool & Place, Examine in Light. A task is parameterised by type, object, destination, scene and,
  for Stack, a base object (Sec. 3.1, p. 3, Fig. 2; App. A.1, p. 11).
- 58 object classes, 26 receptacle classes, 120 scenes (30 each of kitchens, bathrooms, bedrooms,
  living rooms). 2,685 parameter sets, three demonstrations each, 8,055 in all (Sec. 3.1, p. 3).
- Experts come from a PDDL planner with full observability and metadata the agent never sees;
  demonstrations that fail are dropped, and the rest are checked by replay (Sec. 3.1, pp. 3-4,
  App. A.1, p. 11). Parameter sampling greedily balances under-represented entities (App. A.1).
- Language: at least three Mechanical Turk annotators per demonstration write one instruction per
  PDDL sub-goal segment and one goal; at least two further workers validate, with a possible
  tie-breaker, and a directive judged most different is re-annotated (Sec. 3.2, p. 4).
- Actions: MoveAhead, RotateRight, RotateLeft, LookUp, LookDown; Pickup, Put, Open, Close,
  ToggleOn, ToggleOff, Slice (each with a pixelwise mask; the object is chosen by IoU with true
  masks); Stop (Sec. 4.1, p. 5, footnote 1).
- Episodes end after more than 1000 steps or more than 10 failed actions (wall bumps, interactions
  with incompatible objects) (Sec. 5, p. 6).
- Task Success: 1 if object positions and states satisfy all the task's goal-conditions at the end,
  else 0. Goal-Condition Success: the fraction of goal-conditions met at the end, averaged over
  episodes; tasks average 2.55 goal-conditions. Example: slicing a potato and moving a slice to the
  counter without heating it scores 2 of 4 (Sec. 5.1, p. 6).
- Path-weighted score `p_s = s · L* / max(L*, L̂)`, L̂ the agent's action count and L* the expert's
  (Eq. 6, Sec. 5.1, pp. 6-7).
- Sub-goal evaluation: replay the expert up to a sub-goal, then let the agent complete only that
  sub-goal from the full directive and current frame; tasks average 7.5 sub-goals (Sec. 5.2, p. 7).
- Baseline Seq2Seq: frozen ResNet-18 features, bidirectional LSTM over goal plus instructions,
  attention, LSTM decoder, action head and deconvolution mask head; imitation of expert actions and
  masks (Sec. 4.1, pp. 4-6, Fig. 4). +PM adds auxiliary progress (`t/T`) and completed-sub-goal
  (`c_t/C`) predictors (Eq. 4-5, Sec. 4.2, p. 6).

## Assumptions

- A1: The world is the AI2-THOR 2.0 simulator, with its household scenes and the seven templated
  task types; demonstrations replay deterministically (Sec. 3, Sec. 3.1, p. 3)
- A2: The agent sees only egocentric RGB frames and the language directive (partial observability)
  and picks from 13 discrete actions, with a pixel mask for interactions (Sec. 3.1, p. 4,
  Sec. 4.1, p. 5)
- A3: Episodes are capped at 1000 steps and 10 failed actions (Sec. 5, p. 6)
- A4: Learned agents are trained by imitation of PDDL-planner trajectories, without student forcing
  (Sec. 4.1, p. 4)
- A5: The learned agent is the CNN-LSTM seq2seq family with no maps, object segmentations or
  explicit object-state tracking (Sec. 6, p. 7)

## Claims

- C1: The dataset has 25,743 English directives for 8,055 demonstrations averaging 50 action steps
  (428,322 image-action pairs), with goals and step-by-step instructions [A1] (Sec. 1, p. 1,
  Sec. 3, p. 3)
- C2: Splits (directives, train / val seen / val unseen / test seen / test unseen): 21,023 / 820 /
  821 / 1,533 / 1,529; scenes 108 / 88 / 4 / 107 / 8. Seen scenes are a subset of train's; unseen
  ones are distinct from train and from each other [A1] (Table 2, p. 4)
- C3: Seq2Seq task success (goal-condition success) in %, val seen / val unseen / test seen / test
  unseen: 2.4 (9.4) / 0.1 (6.8) / 2.1 (7.4) / 0.5 (7.1); with both progress monitors
  3.7 (10.0) / 0.0 (6.9) / 4.0 (9.4) / 0.4 (7.0) [A1, A2, A3, A4, A5] (Table 3, p. 7)
- C4: Path-weighted task (goal-condition) success for the same cells: Seq2Seq 1.1 (5.7) / 0.0 (4.7)
  / 1.0 (4.7) / 0.2 (4.5); +PM both 2.1 (7.0) / 0.0 (5.1) / 2.0 (6.3) / 0.1 (4.3)
  [A1, A2, A3, A4, A5] (Table 3, p. 7)
- C5: A random agent (uniform action and random mask) gets 0% on all folds even without the failed
  action limit [A1, A2] (Sec. 6.1, p. 7)
- C6: Test unseen task / goal-condition success: No Language 0.2 / 6.6, No Vision 0.2 / 6.6,
  Goal-only 0.2 / 6.9, Instructions-only 0.5 / 7.2, Seq2Seq 0.5 / 7.1. The paper concludes both
  modalities are needed, the goal alone is not enough, and instructions alone do about as well as
  both [A1, A2, A3, A4, A5] (Table 3, p. 7, Sec. 6.2-6.3, pp. 7-8)
- C7: Progress monitors help marginally (the text: success from about 1% to about 2%, and higher
  path-weighted scores) [A1, A2, A3, A4, A5] (Sec. 6.3, p. 8, Table 3, p. 7)
- C8: Agents take more steps than the expert and generalise poorly to unseen scenes
  [A1, A2, A3, A4, A5] (Sec. 6.3, p. 8)
- C9: Five people doing 20 tasks each (100 random unseen-test directives, same actions and limits)
  reach 91.0% task success (85.8 path-weighted) and 94.5% goal-condition (87.6), which the paper
  takes to show the directives match the demonstrations [A1, A2, A3] (Sec. 6.4, p. 8, Table 3, p. 7)
- C10: Path-weighted sub-goal success on validation, order Goto / Pickup / Put / Cool / Heat /
  Clean / Slice / Toggle (average). Seen: No Language 28/22/71/89/87/64/19/90 (59), S2S
  49/32/80/87/85/82/23/97 (67), S2S+PM 51/32/81/88/85/81/25/100 (68). Unseen: 17/9/31/75/86/13/8/4
  (30), 21/20/51/94/88/21/14/54 (45), 22/21/46/92/89/57/12/32 (46) [A1, A2, A4, A5]
  (Table 4, p. 8)
- C11: Cool and Heat sub-goals succeed about 90% because they are largely object-agnostic, while
  navigation and Pickup are much harder, especially in unseen scenes [A1, A2, A4, A5]
  (Sec. 6.5, p. 8)
- C12: The No Vision model gets under 2% on all sub-goals [A1, A2, A4, A5] (Table 4, p. 8)
- C13: S2S+PM validation task success by type, seen: Pick 7.0, Stack 0.9, Pick Two 0.8, Clean 1.8,
  Heat 1.9, Cool 4.0, Examine 9.6; every type is 0.0 unseen [A1, A2, A3, A4, A5]
  (Table A1, App. C.1, p. 13)
- C14: After three annotations per demonstration, each further annotator adds fewer than 10 new
  unique tokens on average (over 700 demonstrations with up to six) [A1]
  (App. A.2, p. 11, Fig. F3)

## Implementation notes

- Images are saved at 300x300 and resized to 224x224; text is lower-cased (source: App. B, p. 12).
- Network sizes: ResNet-18 conv5 512x7x7, 1x1 convolutions to 64 channels, 2500-d visual feature;
  language BiLSTM hidden 100 from scratch; decoder LSTM 512; mask decoder three deconvolution
  layers to 1x300x300 (source: App. B, p. 12).
- Training: Adam, learning rate 1e-4, dropout 0.3 on visual features and decoder state, equal
  action and mask loss weights, auxiliary losses weighted 0.1, mask loss rebalanced for sparsity;
  checkpoint chosen by lowest loss on validation seen (source: Sec. 4.1, p. 6, App. B, p. 13).
- Batch size and number of epochs are not given (source: App. B, pp. 12-13).
- Number of seeds is not reported; treat the tables as single runs (source: assumption).

## Limitations / open questions

- Student forcing is hard because re-planning can be impossible after an irreversible action
  (Sec. 4.1, pp. 4-5).
- Planner experts are not guaranteed optimal and do not explore, so path weighting is relative to
  them (Sec. 5.1, pp. 6-7).
- Reader: Table 2's split counts sum to 25,726, not the 25,743 stated (21,023 + 820 + 821 + 1,533 +
  1,529) (Table 2, p. 4, Sec. 3, p. 3).
- Reader: C7's "about 1% to 2%" and "consistently higher path-weighted scores" hold on seen folds;
  on unseen folds PM task success is lower or equal to Seq2Seq's (0.0 vs 0.1, 0.4 vs 0.5)
  (Table 3, p. 7).
- Reader: the random-agent appendix counts 12 actions (12^50), the main text 13 (App. B, p. 13,
  Sec. 4.1, p. 5).
- Open question: the unseen folds have only 4 and 8 scenes, so unseen numbers may vary much with
  the choice of scene.

## Related

- related [[shridhar2021alfworld]]: pairs these tasks
  with TextWorld games and reuses the goal-condition metric
- related Côté et al. 2018 (TextWorld, cote2018textworld, not on main yet): the text engine
  ALFWorld combines with these tasks

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: shridhar2021alfworld
title: "ALFWorld: Aligning Text and Embodied Environments for Interactive Learning"
authors: [Mohit Shridhar, Xingdi Yuan, Marc-Alexandre Côté, Yonatan Bisk, Adam Trischler, Matthew Hausknecht]
year: 2021
venue: ICLR 2021 (arXiv v2 read)
url: https://arxiv.org/abs/2010.03768
arxiv: 2010.03768
doi:
pdf_sha256: 4be2e61e875ca34f19befa92e8a117347fc380a2076d6e829e22e2a4c03dc9e1
tags: [alfworld, benchmark, text-games, embodied-agents, imitation-learning, dagger, zero-shot-transfer]
area: llm-agents
area2: cross-domain-transfer
status: read
read: 2026-12-05
---

# ALFWorld: Aligning Text and Embodied Environments for Interactive Learning

## TL;DR

ALFWorld pairs TextWorld text games with ALFRED's visual household tasks (six types; 3,553 train,
140 seen, 134 unseen). The BUTLER agent, trained by DAgger on text, transfers zero-shot to the
visual world: 19% seen / 10% unseen success on all tasks (26% unseen with oracle vision/control).

## Problem

Embodied agents need to plan abstractly and act concretely, but no environment offered the same
tasks both as an interactive text world and as a physical simulation, so abstract policies could
not be learned by interaction and then grounded (Sec. 1, pp. 1-2).

## Method

Environment (Sec. 2, pp. 2-3, App. C, pp. 16-17):
- Each ALFRED scene (THOR simulator) is described in PDDL; TextWorld plus the Fast Downward
  planner gives the matching text game, with observations from templates.
- Goal descriptions only (ALFRED's step-by-step instructions are dropped), templated or human.
- Text actions: `goto`, `take from`, `put in/on`, `open`, `close`, `toggle`, `clean with`,
  `heat with`, `cool with` (a receptacle); App. G also lists `inventory` and `examine`. A failed
  or no-effect action returns "Nothing happens" (p. 3, App. G, p. 18).
- Task types, train / seen / unseen instances (Table 1, p. 2): Pick & Place 790/35/24; Examine in
  Light 308/13/18; Clean & Place 650/27/31; Heat & Place 459/16/23; Cool & Place 533/25/21; Pick
  Two & Place 813/24/17; all 3,553/140/134. Slicing tasks and portable containers are excluded
  (footnote 2, p. 3).
- 120 rooms (30 each of kitchens, bedrooms, bathrooms, living rooms). Seen: known
  {task type, object, receptacle, room} instances in training rooms with new object locations,
  quantities and appearances. Unseen: new instances, always in unseen rooms (p. 3).

BUTLER (Sec. 3, pp. 3-5, App. A-B, pp. 14-16, App. D-E, p. 17):
- Brain: a small Transformer encoder-decoder (hidden 64, frozen BERT embeddings, pointer
  softmax, GRU memory, queue of recent observations plus the first one) that writes actions token
  by token; trained with DAgger against a rule-based expert. At evaluation, beam search supplies
  alternatives after a failed action.
- Vision: Mask R-CNN detections turned into template sentences.
- Body: A* navigation over a pre-built grid map, and ALFRED API manipulation with detector masks.

Training and selection (Sec. 4.1, p. 5, Table 4, p. 8): agents are trained independently on each
task type and jointly on all six, with 8 random seeds, and the reported agent is picked by score.

Metrics: task success rate, and ALFRED's goal-condition success (share of a task's goal
conditions met) (Sec. 4.1, p. 5, footnote 3).

## Assumptions

- A1: tasks are the six ALFRED types in the listed THOR household scenes, without slicing or
  portable containers (Sec. 2, pp. 2-3, footnote 2)
- A2: the world has a symbolic PDDL description from which the text game is built
  (Sec. 2, p. 3, Sec. 7, p. 9)
- A3: goals are templated sentences, except where human-annotated goals are named
  (App. H.1, p. 19, Sec. 4.3, p. 6)
- A4: a rule-based expert is available to supervise training (Sec. 5.1, p. 7, App. E, p. 17)
- A5: embodied navigation has a pre-built grid map with each receptacle's viewpoint
  (Sec. 3.3, p. 5)
- A6: policies are BUTLER's small token-generating network, not a pretrained language model
  (reader's inference, App. A, pp. 14-15)
- A7: each per-type result comes from an agent trained on that task type only, and All Tasks from
  one agent trained jointly on all six (Sec. 4.1, p. 5, Table 4, p. 8)
- A8: the reported agent is the best of 8 seeds: for Table 2 by TextWorld evaluation score, picked
  separately for the seen and unseen splits; for Table 4's seen and unseen scores by final
  training score (Sec. 4.1, p. 5, Table 4, p. 8)

## Claims

- C1: BUTLER::Brain evaluated in TextWorld, success seen / unseen: Pick 69/50, Examine 69/39,
  Clean 67/74, Heat 88/83, Cool 76/91, Pick Two 54/65, All Tasks 40/35
  [A1, A2, A3, A4, A6, A7, A8] (Table 2, p. 6)
- C2: Zero-shot embodied BUTLER, success (goal-condition) seen then unseen: Pick 30 (30), 24 (24);
  Examine 10 (26), 0 (15); Clean 32 (46), 22 (39); Heat 17 (38), 16 (39); Cool 5 (21), 19 (33);
  Pick Two 15 (33), 8 (30); All 19 (31), 10 (20) [A1, A2, A3, A4, A5, A6, A7, A8] (Table 2, p. 6)
- C3: Against a Seq2Seq agent cloned from as many expert episodes, BUTLER's success is higher on
  five of seven unseen rows (tie on Examine, lower on Cool, 19 vs 21) and on six seen rows with
  Clean tied at 32; the text says all seen types improve. All Tasks: Seq2Seq 6/5 vs 19/10
  [A1, A2, A3, A4, A5, A6, A7, A8] (Sec. 4.1, p. 6, Table 2, p. 6)
- C4: With oracle detection and a teleporting controller, success rises to seen / unseen Pick
  53/31, Examine 22/12, Clean 44/41, Heat 60/60, Cool 41/27, Pick Two 32/29, All 37/26, still
  below TextWorld; the authors attribute the gap to domain differences (e.g. object sizes), and
  also name misdetections and navigation collisions [A1, A2, A3, A4, A6, A7, A8]
  (Sec. 4.2, p. 6, Table 2, p. 6)
- C5: With human-annotated goals (66 unseen verbs, 189 unseen nouns) BUTLER gets seen / unseen All
  Tasks 8/3 (goal-condition 17/12); Pick 20/10 [A1, A2, A4, A5, A6, A7, A8]
  (Sec. 4.3, p. 6, Table 2, p. 6)
- C6: Training 50K episodes on All Tasks, evaluated embodied with oracle perception and control
  (train/seen/unseen success; episodes per second): embodied-only 21.6/33.6/23.1; 0.9;
  TextWorld-only 23.1/27.1/34.3; 6.1; hybrid (75% text) 11.9/21.4/23.1; 0.7. Text training
  generalises better to unseen rooms and is about 7 times faster, but is lower on seen
  [A1, A2, A3, A4, A6] (Table 3, Sec. 4.4, p. 7)
- C7: Reinforcement learning with reward on goal completion made no meaningful progress, since the
  agent must generate valid commands token by token [A1, A6] (Sec. 5.1, p. 7)
- C8: In TextWorld, train/seen/unseen success on All Tasks is BUTLER 16/40/37, greedy without beam
  search 16/19/22, Seq2Seq 9/10/9 (train scores are without beam search)
  [A1, A2, A3, A4, A6, A7, A8] (Table 4, p. 8)
- C9: Per type, BUTLER's TextWorld train/seen/unseen success is Pick 54/61/46, Examine 59/39/22,
  Clean 37/44/39, Heat 60/81/74, Cool 46/60/100, Pick Two 27/29/24, using the seeds with the best
  training score [A1, A2, A3, A4, A6, A7, A8] (Table 4, p. 8)
- C10: Replacing the text state with visual features (All Tasks, embodied, seen/unseen success):
  BUTLER 18.8/10.1, ResNet-18 10.0/6.0, Mask R-CNN FPN 11.4/4.5, action-only 0.0/0.0
  [A1, A3, A4, A5, A6] (Table 5, Sec. 5.2, p. 8)
- C11: More training games generalise better, while few games are overfitted and score zero in
  evaluation; keeping the first observation and recurrence also helps in places (curves only)
  [A1, A4, A6] (Fig. 4, p. 8, Sec. 5.3, pp. 8-9)
- C12: Agents given engine-provided candidate commands overfitted without learning preconditions
  and had zero embodied transfer; command templates were infeasible, with thousands per step
  [A1, A2, A6] (App. I, pp. 19-20)
- C13: The expert succeeds more often in TextWorld than embodied with oracle perception, and least
  with BUTLER's perception; 1000 expert episodes also take far less wall time in text (bar charts,
  no printed values) [A1, A4, A5] (App. F, Fig. 6, p. 17)

## Implementation notes

- Code and data: ALFWorld.github.io (source: p. 1)
- Adam, lr 0.001, gradient clip 5; DAgger batch of 10 games, replay of 500K episodes, expert
  share annealed 100% to 1% over 50K episodes, update every 5 steps with 64 samples
  (source: App. B, pp. 15-16)
- Episode limit 50 steps; action limit 20 tokens; observation queue 5; beam width 10 with the top
  5 tried in order after a failure; 8 seeds (source: App. B, p. 16)
- Detector: Mask R-CNN pretrained on MSCOCO, tuned 4 epochs on 50K ALFRED frames, batch 8, lr
  5e-4, 73 classes (source: App. D, p. 17)
- Goal templates: two per task type, sampled equally (source: Table 7, p. 19)
- The 50-step limit and success criterion are BUTLER's setup; later LLM-agent papers set their own
  step limits, so take those from the paper being reproduced (source: assumption)

## Limitations / open questions

- The pre-built grid map is "a strong prior assumption" (Sec. 3.3, p. 5).
- State estimator and navigator are template-based and hand-built; text engines for new domains
  need PDDL state descriptions (Sec. 7, p. 9).
- TextWorld allows placements that are physically impossible embodied (Sec. 4.2, p. 6).
- Selection caveat: Table 2 uses, per split, the agent from 8 seeds with the best TextWorld
  evaluation score on that split (then averages three evaluation runs); Table 4 says seeds with
  the best training score; Table 3 and Table 5 report peak performance per split
  (Sec. 4.1, p. 5, Table 4, p. 8, Sec. 4.4, p. 7, Sec. 5.2, p. 8).
- Internal inconsistency: Sec. 5.1 says the Brain trains 100K episodes, App. B that all text
  agents train 50,000 (p. 7, p. 16).
- Open question: Table 2 and Table 4 All Tasks TextWorld numbers agree (40 seen) but unseen is 35
  against 37; the selection rules above may explain it (reader's inference).

## Related

- related [[shinn2023reflexion]]: evaluates on 134 ALFWorld tasks, the size of the unseen set.
- related [[zhao2024expel]]: reports ALFWorld success per task type on 134 tasks.
- related [[huang2026harness]]: runs memory designs on ALFWorld unseen.
- related [[yao2023react]]: acts in ALFWorld with an LLM.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

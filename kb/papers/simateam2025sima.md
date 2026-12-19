---
id: simateam2025sima
title: "SIMA 2: A Generalist Embodied Agent for Virtual Worlds"
authors: [SIMA Team, Adrian Bolton, Alexander Lerchner, Alexandra Cordell, Alexandre Moufarek, Andrew Bolt, Andrew Lampinen, Anna Mitenkova, Arne Olav Hallingstad, Bojan Vujatovic, Bonnie Li, Cong Lu, Daan Wierstra, Daniel P. Sawyer, Daniel Slater, David Reichert, Davide Vercelli, Demis Hassabis, Drew A. Hudson, Duncan Williams, Ed Hirst, Fabio Pardo, Felix Hill, Frederic Besse, Hannah Openshaw, Harris Chan, Hubert Soyer, Jane X. Wang, Jeff Clune, John Agapiou, John Reid, Joseph Marino, Junkyung Kim, Karol Gregor, Kaustubh Sridhar, Kay McKinney, Laura Kampis, Lei M. Zhang, Loic Matthey, Luyu Wang, Maria Abi Raad, Maria Loks-Thompson, Martin Engelcke, Matija Kecman, Matthew Jackson, Maxime Gazeau, Ollie Purkiss, Oscar Knagg, Peter Stys, Piermaria Mendolicchio, Raia Hadsell, Rosemary Ke, Ryan Faulkner, Sarah Chakera, Satinder Singh Baveja, Shane Legg, Sheleem Kashem, Tayfun Terzi, Thomas Keck, Tim Harley, Tim Scholtes, Tyson Roberts, Volodymyr Mnih, Yulan Liu, Zhengdong Wang, Zoubin Ghahramani]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2512.04797
arxiv: 2512.04797
doi:
pdf_sha256: a12ecfd60003a02d1039d2f137cb43b5d829a491c8c451fd2651b3fad3226cd2
tags: [generalist-agent, vision-language-action, behaviour-cloning, reinforcement-learning, self-improvement]
area: game-agents
area2: llm-agents
status: read
read: 2026-12-19
---

# SIMA 2: A Generalist Embodied Agent for Virtual Worlds

## TL;DR

A Gemini Flash-Lite model fine-tuned on gameplay, then RL, plays 3D games by keyboard and mouse from
720p frames. It roughly doubles SIMA 1's success (65% vs 33% by human rating; humans 76%) and
improves itself in a held-out game with Gemini as task setter and reward.

## Problem

Foundation models understand but don't act well; SIMA 1 followed only short instructions, could not
reason or reply in language, and generalised poorly (Sec. 1, p. 2).

## Method

### Setup

- Input: a stream of 720p RGB frames with history of instructions, reasoning and replies. Output:
  chunks of actions as structured text parsed into 96 keys, mouse clicks and discretised relative
  mouse moves, plus dialogue and reasoning. No game state (Sec. 3.2, p. 7).
- Training environments: Construction Lab, Playhouse, WorldLab and Goat Simulator 3, Hydroneer, No
  Man's Sky, Satisfactory, Space Engineers, Valheim, Wobbly Life. Held out: ASKA, MineDojo (50
  tasks, 15 seeds), and qualitatively The Gunk and Genie 3 worlds (Sec. 3.1, pp. 5-6).

### Architecture and sizes

- Gemini Flash-Lite, chosen for latency (Sec. 3.3, p. 7, Sec. 4.4, p. 21). Parameter count, context
  length and action-chunk length: not stated.
- Optional hierarchy: Gemini Pro reads recent video every k steps, issues instructions and keeps a
  text summary as memory (Sec. 4.4, p. 21).

### Objective

- Supervised fine-tuning on gameplay mixed with Gemini pretraining data (Sec. 3.3, p. 7).
- Then online RL from verifiable rewards on (state, instruction, verifier) tasks, with some shaped
  rewards, only in training environments (Sec. 3.3.3, pp. 9-10). The algorithm: not stated.

### Training and compute

- Human gameplay with language labels, from single-player post-hoc annotation, setter-solver pairs
  and task episodes; the bulk of the data (Sec. 3.3.1, p. 8).
- Bridge data: a small set of good trajectories annotated with reasoning and dialogue by Gemini Pro,
  including no-ops after completion (Sec. 3.3.2, p. 9).
- Data volume, steps, batch size and hardware: not stated.

### Design choices

- Mixing in pretraining data to keep vision, dialogue and reasoning (C6) (Sec. 3.3, p. 7).
- Bridge data to join language and action (Sec. 3.3.2, p. 9).
- RL after SFT (Sec. 3.3.3, p. 9).
- Gemini as task setter and as reward model scoring videos 0-100 by rubric, success at 50, the
  prompt calibrated on human preference pairs (Sec. 4.5, p. 23).
- No ablation of bridge data, RL or the pretraining mix is reported.

## Assumptions

- A1: Environments are 3D games or worlds driven by keyboard and mouse, with tasks given as text
  (Sec. 3.2, p. 7).
- A2: A large pretrained multimodal foundation model is the starting point (Sec. 3.3, p. 7).
- A3: Large amounts of licensed, language-annotated human gameplay exist for the training
  environments (Sec. 3.3.1, p. 8).
- A4: Task success is judged by ground truth, programmatic screen checks or five human raters, under
  time limits (Sec. 3.4, pp. 10-11).
- A5: Gemini's video ratings track task success well enough to serve as reward and metric (reader's
  inference, Sec. 4.5, p. 23).

## Claims

- C1: On training environments, SIMA 2 roughly doubles SIMA 1's average success: 65% vs 33% under
  human rating and 66% vs 30% automatic, against humans at 76% and 78% with the same timeouts and
  86% without [A1, A2, A3, A4] (Fig. 6, p. 14).
- C2: It gains over SIMA 1 in every training environment and nearly matches humans in many, but still
  struggles with combat and resource gathering [A1, A2, A3, A4] (Fig. 7, p. 14, Fig. 8, Fig. 9,
  p. 15, p. 16).
- C3: In held-out ASKA and MineDojo, SIMA 2 beats SIMA 1 by over 10 points (about 14% and 13% vs
  about 2% and near 0, read off), completing tasks in 26 of 50 MineDojo categories [A1, A2, A3, A4]
  (Fig. 10, p. 16, p. 18).
- C4: Naive human players with written instructions reach about 32% on ASKA (25 tasks) and 19% on
  MineDojo (16 tasks) on a representative subset, so SIMA 2's zero-shot ability approaches theirs,
  with different failure types; the authors word this as "suggest" and caution against
  over-reading the direct comparison [A1, A4] (p. 18).
- C5: Gemini Flash-Lite and Pro without SIMA fine-tuning score only 3.2% and 7.0% on the programmatic
  tasks of the 10 training environments, despite prompt engineering [A1, A2, A4] (Sec. 4.3, p. 20).
- C6: Against base Gemini, relative score changes on LiveCodeBench, AIME and GPQA Diamond are -4.0,
  -25.5, -16.3% after SFT and -8.4, -15.4, -19.5% after RL, which the authors call a minor
  regression with no significant extra loss from RL [A2] (Table 1, Sec. 4.3, p. 21).
- C7: SIMA 2 follows instructions it was not trained on in that form: other languages and emoji
  despite English-only embodied data, multi-step instructions, and sketches or images (examples
  only) [A1, A2, A3] (Sec. 4.1, pp. 12-13).
- C8: In ASKA on a fixed task set, iterating on self-generated, Gemini-scored experience raises the
  average score from below 25 to above the human reference (about 80, read off), and success from
  under a quarter of tasks to all of them [A1, A2, A3, A5] (Fig. 15, p. 24, Sec. 4.5.1, p. 24).
- C9: With the Gemini task setter too, the self-improved agent, trained only on self-generated ASKA
  data, progresses, when manually instructed, far further up the tech tree within an hour (about
  16 milestones vs 4 for SIMA 2 and 2 for SIMA 1, read off) [A1, A2, A3, A5] (Fig. 16b, p. 25,
  pp. 24-25).
- C10: Self-improving on urban Genie 3 navigation tasks raises scores on nearly all of them, often by
  25 points or more, and on most held-out natural-environment tasks [A1, A2, A3, A5] (Sec. 4.5.2,
  Fig. 17, pp. 25-26).
- C11: With Gemini Pro instructing it, the system follows a drawn multi-step guide, keeps an earlier
  "do the opposite" instruction and plays 21 questions by exploring (examples only) [A1, A2, A3]
  (Sec. 4.4, p. 22, App. B, pp. 38-39).
- C12: Given manual instructions, SIMA 2 plays the first 15 to 20 minutes of the unseen game The
  Gunk (one demonstration); it also navigates to goals in Genie 3 photorealistic worlds [A1, A2, A3]
  (Sec. 4.2.2, pp. 18-20, Fig. 12, Fig. 13).

## Implementation notes

- Success thresholds: programmatic tasks require on-screen text to persist, some limit actions after
  completion, and sequential tasks need every step, so SIMA 1 scores lower than in the SIMA 1 paper
  (source: Sec. 3.4, pp. 10-11).

## Limitations / open questions

- Very long-horizon tasks, multi-step reasoning and goal verification remain hard; the context window
  is kept short for latency; precise low-level actions and complex 3D perception are open (Sec. 5,
  pp. 26-27).
- Reader's observation: per-environment and held-out numbers are only in bar charts, with no
  intervals or seeds.
- Reader's observation: the authors call Table 1 a minor regression, but AIME and GPQA lose 15 to 25%
  relative (Table 1, p. 21).
- Reader's observation: C8 and C10 are scored by the same kind of Gemini judge that provides the
  training reward, with no human check of the improved agent's scores reported (Sec. 4.5, p. 23).

## Related

- extends [[simateam2024instructable]]: SIMA 1, the direct predecessor and baseline; its evaluations
  are made stricter here.
- related [[zhang2026videogamebench]]: cited among long-horizon game work (Sec. 2, p. 3); its VLMs
  without action training barely progress, as C5's base Gemini models do.
- related [[wang2025gametars]]: another VLM fine-tuned on game trajectories (Sec. 2, p. 3).
- related [[magne2026nitrogen]]: another generalist game agent from large-scale behaviour cloning, on
  gamepad games.
- related [[bruce2024genie]]: the world-model line whose Genie 3 supplies held-out worlds.
- related [[tan2025cradle]]: a prompted LMM agent for commercial games (Sec. 2, p. 3).
- related (our setting, untested): the clearest example of SFT then RL for a multi-game agent, but it
  depends on a Gemini base and large human data we don't have; the self-improvement loop with a
  model as judge is the piece a small project could try.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

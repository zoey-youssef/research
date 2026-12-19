---
id: zhang2026videogamebench
title: "VideoGameBench: Can Vision-Language Models complete popular video games?"
authors: [Alex L. Zhang, Thomas L. Griffiths, Karthik R. Narasimhan, Ofir Press]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2505.18134
arxiv: 2505.18134
doi:
pdf_sha256: 082f81ca15e49879c5a44a855d3b205996ce7bc9b680f26814d3993791819bbf
tags: [benchmark, vision-language-model, video-games, real-time]
area: llm-agents
area2: game-agents
status: read
read: 2026-12-19
---

# VideoGameBench: Can Vision-Language Models complete popular video games?

## TL;DR

A benchmark of 1990s Game Boy and MS-DOS games that VLM agents play from raw frames, in real time
or with the emulator paused (Lite). Frontier VLMs barely start: at best 0.48% of the test games,
1.6% on the Lite subset.

## Problem

VLMs do well on maths and coding, but perception, navigation and memory in tasks easy for people
are little tested; earlier game benchmarks use simpler environments, short tasks, or add
game-specific scaffolding (Sec. 1, p. 1, Sec. 5.2, p. 9).

## Method

### Setup

- 23 games, 13 dev and 10 test, 3 of the test games secret on a private server (Sec. 2.3, pp. 3-4,
  Table 1).
- Input: the raw game screen plus the objective and controls in text; no overlays, game state,
  rewards or hints. Output: language actions, single, sequences or timed key presses (Sec. 2.2,
  p. 3).
- Score: per game, the walkthrough timestamp of the furthest checkpoint frame reached, as a share
  of the walkthrough; games weigh equally. Frames are matched by perceptual hash and Hamming
  distance, threshold below 12, tuned per checkpoint (Sec. 2.6, p. 5, App. C.5, p. 30).
- Lite: the emulator pauses while the agent thinks. Its test games are Doom II, Kirby's Dream Land
  and Link's Awakening (Sec. 2.5, pp. 4-5).

### Architecture and sizes

- VG-Agent: a ReAct agent with a textual scratchpad it rewrites each step, the last few frames and
  observations in context (Sec. 3, pp. 5-6). Appendix D.1 gives the context window as 20 steps.
- Models: GPT-4o, Claude Sonnet 3.7, Gemini 2.5 Pro, Gemini 2.0 Flash, Llama 4 Maverick, QwenVL2.5
  7B and 32B; temperature 0.7, at most 2048 output tokens (Sec. 3, p. 6).
- Real-time setting: one frame half a second after an action; key presses last a fraction of a
  second. Lite: Game Boy gets the latest frame, DOS five frames 0.1 s apart (Sec. 3, pp. 5-6).

### Objective

- none

### Training and compute

- No training. One run per model per game, for budget reasons (Sec. 4, p. 6).
- API cost per run from $0.01 to $30.00 (App. D.2, p. 32, Table 8).

### Design choices

- Raw frames only, to test visual processing (Sec. 2.2, p. 3).
- Secret games, to reward agents that generalise (Sec. 2.4, p. 4).
- Lite, to separate reasoning from inference latency (C3) (Sec. 2.5, p. 4).
- Early ending of stuck runs (same screen for over 100 steps, $30 without a new checkpoint, and
  others) instead of the benchmark's limit of 20 times the walkthrough length (App. A, p. 17,
  App. D.1, p. 32).

## Assumptions

- A1: The agent gets only raw frames and a text description of objectives and controls, with no
  tools, overlays, game state or game-specific hints beyond that (Sec. 2.2, p. 3).
- A2: The agent is the paper's VG-Agent scaffold with the model snapshots listed (GPT-4o is
  gpt-4o-2024-08-06) (Sec. 3, pp. 5-6).
- A3: Runs are ended early by the budget rules (App. D.1, p. 32).
- A4: Each model is run once per game (Sec. 4, p. 6).

## Claims

- C1: On the test split (7 public and 3 secret games), Gemini 2.5 Pro and Claude Sonnet 3.7 score
  0.48% and GPT-4o 0.09%; Llama 4, Gemini 2.0 Flash and both QwenVL models score 0% [A1, A2, A3, A4]
  (Table 2, p. 6).
- C2: No model passes a first checkpoint in more than one game of the test split: Gemini 2.5 Pro and
  Sonnet 3.7 only in Kirby's Dream Land (4.8%), GPT-4o only in Pokemon Crystal (0.9%), and no model
  in the secret games [A1, A2, A3, A4] (Table 2, p. 6).
- C3: On Lite (three games), GPT-4o, Sonnet 3.7 and Gemini 2.5 Pro each score 1.6%, all from
  Kirby's first checkpoint (4.8%), and the other four models 0% [A1, A2, A3, A4] (Table 3, p. 7).
- C4: Inference latency is a major limitation in real time: by the time a VLM answers, the game has
  moved on; every model does considerably better on Lite, but even then stays low [A1, A2]
  (Sec. 2.5, p. 4, Sec. 4.1, p. 7).
- C5: By the authors' hand-matched furthest point (public test games), real-time overall scores are
  Sonnet 3.7 1.07%, GPT-4o 1.05%, Gemini 2.5 Pro 1.00%, QwenVL 32B 0.69%, Llama 4 and Gemini Flash
  0.67%, QwenVL 7B 0.49%; on Lite, Gemini 2.5 Pro 2.15%, Sonnet 2.07%, GPT-4o 1.99%, QwenVL 32B
  1.44% [A1, A2, A3, A4] (Table 10, Table 11, p. 33).
- C6: On three practice games (250 actions), Sonnet 3.7 and Gemini 2.5 Pro complete location
  clicking (100%), no model gets past 1 of 10 dragging levels, and 2D navigation reaches at best 80%
  (Sonnet), though a co-author completes all three through the same interface [A1, A2]
  (Table 4, p. 7, p. 8).
- C7: Models often know what to do but press wrong actions, for example repeating "down" without
  aligning with a door [A1, A2] (Sec. 4.2, p. 8, App. E.1, p. 33).
- C8: Perception errors derail runs, for example firing at a dead enemy until out of ammunition, or
  believing an NPC was spoken to [A1, A2] (Sec. 4.2, p. 8, App. E.2, pp. 34-35).
- C9: The scaffold loses track of state and goals: overwriting the scratchpad makes it walk back and
  forth or forget its errand [A1, A2] (Sec. 4.2, p. 8, App. E.3, p. 36).
- C10: Run-to-run variance is low: five Gemini 2.5 Pro reruns give the first Kirby checkpoint 4 of 5
  times and nothing on Doom II or The Incredible Machine [A1, A2, A3] (App. D.3, Table 9, p. 32,
  p. 33).

## Implementation notes

- The MS-DOS system prompt describes a grid overlay and dots that were not shown in any experiment
  (source: App. B.1, p. 17).
- Human check: authors passed the first checkpoint of Kirby and Doom II seeing one frame per
  action with at least 0.5 s delay (source: App. C.2, p. 28).
- Emulators: PyBoy for Game Boy, DOSBox or JS-DOS with Playwright for DOS (source: Sec. 2.1, p. 2).

## Limitations / open questions

- Mostly 1990s games; checkpoint detection is coarse; secrecy and splits can still be bypassed since
  walkthroughs are in training corpora (Sec. 6, p. 9).
- A 0% score does not mean no progress (Sec. 4.1, p. 7).
- Reader's observation: C4's "every model" is not visible in Table 3, where only GPT-4o's checkpoint
  score rises; the hand-matched Table 11 rises for most models and games, not all (Table 2, p. 6,
  Table 3, p. 7, p. 33).
- Reader's observation: App. E.1 says the agent sees all previous frames and actions, App. D.1 that
  its context is 20 steps (p. 32, p. 33).
- Reader's observation: the abstract speaks of 10 games, which is the test split of 23 (Sec. 2.3,
  p. 3).

## Related

- uses [[yao2023react]]: VG-Agent is a ReAct agent (Sec. 3, p. 5).
- uses [[shinn2023reflexion]]: cited for keeping information in context (Sec. 1, p. 2).
- related [[tan2025cradle]]: an LMM agent on commercial games, with more scaffolding than allowed
  here.
- related [[wang2025gametars]]: a VLM post-trained on game trajectories, the trained counterpart to the
  untuned VLMs measured here.
- related [[simateam2024instructable]]: a trained agent from pixels and text in 3D games.
- related (our setting, untested): as an outside benchmark for real-time play from pixels it shows
  that current VLMs don't play in real time; our agents are small trained policies, so it bears on
  any plan to use a VLM as a live player or teacher.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

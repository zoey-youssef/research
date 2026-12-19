---
id: zhang2026gameverse
title: "GameVerse: Can Vision-Language Models Learn from Video-based Reflection?"
authors: [Kuan Zhang, Dongchen Liu, Qiyue Zhao, Jinkun Hou, Xinran Zhang, Qinlei Xie, Miao Liu, Yiming Li]
year: 2026
venue: ICML 2026
url: https://arxiv.org/abs/2603.06656
arxiv: 2603.06656
doi:
pdf_sha256: 97980d2ae446caaf385b2c139a7e2765e45055e94e102b1246a535bdf30e1bbd
tags: [benchmark, vision-language-model, video-games, reflection, video]
area: llm-agents
area2: game-agents
status: read
read: 2026-12-19
---

# GameVerse: Can Vision-Language Models Learn from Video-based Reflection?

## TL;DR

A 15-game benchmark where a VLM agent plays, then retries after reflecting on video of its own
failure and of an expert. Reflection helps a little (humans far more); hard 3D games stay near
the floor, and GUI (pixel) control is weaker than semantic actions.

## Problem

Game benchmarks for VLM agents mostly measure one attempt ("fire-and-forget") and not whether an
agent improves by studying its failures and tutorials, as people do (Abstract, Sec. 1, pp. 1-2).

## Method

### Setup

- 15 games in five groups of three: Markov grid; non-real-time linear and non-linear; real-time
  linear and non-linear; each with easy, medium and hard (Table 2, p. 4, Table 11, p. 20).
- Two action spaces: semantic (8 games) and GUI mouse and keyboard (all 15) (Table 2, p. 4,
  Table 6, p. 14). The main results use GUI (Table 3, p. 6).
- Scores on a 100-point scale: the game's own score (8 games) or the share of milestones reached
  (7 games) (Sec. 3.3, p. 4, Sec. 4.1, p. 5).
- Milestones are extracted from expert walkthroughs and matched against the agent's frames by
  Gemini-3-pro, then verified by hand (Sec. 3.3, p. 4, App. A.4, pp. 15-18).
- 3 to 10 trials per game, with per-game step or time limits (Table 2, p. 4, App. D, pp. 21-73).

### Architecture and sizes

- Zero-shot agent for 10 games: current screenshot plus the last step's screenshot and action
  (Sec. 4.1, p. 5, App. A.1, p. 13).
- Memory agent for 5 long games: a 500-600 word summary updated from the last five steps, plus a
  vector store queried by similarity (top 3, threshold 0.4) (App. A.1, pp. 13-14).
- Models: Qwen3-VL 8B and 32B, GPT-4o, GPT-4o-mini, Seed-1.8, Gemini-2.5-Pro and Flash
  (Sec. 4.1, p. 5).

### Objective

- none

### Training and compute

- No training. Reflection adds text to the prompt (Sec. 3.2, p. 4, App. A.3, pp. 14-15).

### Design choices

- Reflection: after a failed attempt the VLM diagnoses its own failure video, then, guided by that,
  summarises an expert video; the text goes into the system prompt for one retry (Sec. 3.2, p. 4,
  App. A.3, p. 14).
- Expert videos are top search results, either walkthroughs or skill tutorials; models without
  video input get frames at 1 fps (App. A.3, p. 15, Table 7).
- Baselines: random actions, human rookie (plays, watches the same tutorial, replays) and human
  expert; 37 participants, 458 sessions (Sec. 4.1, p. 5, App. B, p. 18).

## Assumptions

- A1: The seven VLM snapshots listed, with screenshot (or video frame) input (Sec. 4.1, p. 5,
  App. A.1, p. 13, App. A.3, p. 15).
- A2: Reflection is one retry with a single failure video and one public expert video for the
  game, both read by a VLM (Sec. 3.2, p. 4, App. A.3, pp. 14-15).
- A3: Semantic actions are available through a per-game wrapper (Table 2, p. 4, Sec. 4.2, p. 5).
- A4: Milestone scores rely on Gemini-3-pro's matching of the agent's discrete frames
  (App. A.4, pp. 15-18).
- A5: Actions go through the GUI mouse and keyboard space (App. A.2, p. 14, Table 3, p. 6).

## Claims

- C1: Averaged over games, reflection raises the Human Rookie by 20.47 points and the models by
  between 6.47 (Gemini-2.5-Pro) and 0.67 (Gemini-2.5-Flash) [A1, A2, A4, A5] (Fig. 3, Table 3, p. 5,
  p. 6).
- C2: Gemini-2.5-Pro has the best model average rank (7.5 with reflection, 9.2 without); the human
  expert ranks 1.6 and the rookie with reflection 2.2 [A1, A2, A4, A5] (Table 3, p. 6).
- C3: The authors report that gains are larger for stronger models and smaller for real-time games
  (1.7% against 4.4% non-real-time), and call it rich-get-richer; the model order is not monotone
  (Qwen3-VL-8B gains 4.00, 32B 3.00, Flash 0.67) [A1, A2, A5] (Sec. 4.2, Fig. 3, p. 5, Fig. 4, p. 6).
- C4: Of 120 model-game trials, 20.0% gain over 10 points, 30.8% gain less, 35.0% do not change,
  13.3% lose a little and 0.8% lose over 10 [A1, A2, A4, A5] (Fig. 4, p. 6).
- C5: In hard games the models sit far below the human rookie without reflection: Scene
  Investigators at most 8.3 against 70.4, Red Dead Redemption 2 at most 13.4 against 58.4 (83.1
  with reflection) [A1, A4, A5] (Table 3, p. 6).
- C6: Without reflection all seven models score exactly 14.3 (one of seven milestones) in Genshin
  Impact, and in every memory or reflection variant [A1, A4, A5] (Table 3, p. 6, Table 26, p. 67).
- C7: On the four games of Table 4 (Tic-Tac-Toe, Angry Birds, Slay the Spire, Plants vs. Zombies),
  four models before reflection average 50.5 in semantic mode against 33.5 in GUI mode; the paper
  gives reflection gains of about 8.7% semantic against 3.75% GUI [A1, A2, A3, A5] (Sec. 4.2,
  Table 4, pp. 5-6).
- C8: In semantic mode on three games, reflecting on both failure and tutorial beats either alone
  on average: GPT-4o-mini 45.6 none, 50.8 failure, 61.9 tutorial, 65.5 both; Qwen3-VL-32B 61.0,
  72.0, 62.9, 76.7 (not on every game) [A1, A2, A3] (Table 5, p. 7).
- C9: GPT-4o-mini does worse with reflections written by Qwen3-VL-32B than with its own (59.1
  against 65.5), so the authors place the bottleneck in using the insight, not extracting it
  [A2, A3] (Sec. 4.3, Table 5, p. 7).
- C10: Under paused, slowed and real-time play on Plants vs. Zombies, reasoning models
  (Gemini-2.5-Pro, Seed-1.8) fall from about 85 to about 35 while GPT-4o and Qwen3-VL-8B stay near
  57, 55 and 49 [A1, A3] (Fig. 5, p. 6, App. A.5, pp. 16-18).
- C11: For Qwen3-VL-32B the share of errors that are perception errors is 16.7% on Markov grid
  games and 39.8% on real-time non-linear games, not rising steadily between (3.3, 26.8, 38.6%);
  error counts rise from 36 to between 83 and 181 in the other groups [A1] (Sec. 4.6, Fig. 7,
  p. 8).
- C12: On seven games Gemini-3-pro's milestone scores differ from human scoring by at most 14.2% on
  agent frames and 5.6% on continuous human video; representativeness of the extracted milestones
  is rated 0.78 to 1.00, hallucination rate 0% to 17% [A4] (Table 8, Table 9, pp. 16-18).

## Implementation notes

- Mini Metro agents also get station coordinates found by OpenCV contour detection, because VLM
  GUI grounding was too coarse (source: App. D.13.2, p. 63).
- Plants vs. Zombies latency levels: a 5 s pause after input (slow), or the game paused during
  inference (stop); Snake uses 10 s and 20 s timeouts or a static board (source: App. A.5,
  pp. 16-18).
- Qwen3-VL click accuracy improved when the game window was normalised to 1000x1000
  (source: App. D.9.3, p. 48).

## Limitations / open questions

- The authors name single-turn passive reflection and the single-VLM milestone pipeline
  (Sec. 5, p. 9).
- Few trials per game and large standard deviations in many cells of Table 3 (reader's
  observation).
- Reader's observation: Sec. 4.2 says model scores on Scene and RDR2 collapse to 0, but Table 3
  gives 7.2 to 13.4 on RDR2 (pp. 5-6).
- Reader's observation: Sec. 4.6 says reasoning and execution errors are each above 15% in every
  group; Fig. 7 shows 7.2% for execution in real-time linear games (p. 8).
- Reader's observation: recomputed from Table 3, mean gains are 0.97 for Gemini-2.5-Flash (Fig. 3:
  0.67) and 4.08 and 3.08 for Qwen3-VL-8B and 32B (4.00, 3.00); recomputed from Table 4, gains are
  8.2 semantic and 4.2 GUI (text: 8.7, 3.75) (pp. 5-6).
- Reader's observation: C4's 120 trials are 8 x 15, so seem to include the Human Rookie (p. 6).
- Reader's observation: Table 15's "Joint" reflection is described as written from another model's
  videos (App. D.5, p. 36); its numbers match Table 5's "Other" row, not "Self" (p. 7).
- Reader's observation: a gain could partly be a second attempt or the tutorial alone; no
  retry-without-reflection control is reported.

## Related

- related [[zhang2026videogamebench]]: an earlier VLM game benchmark with one attempt per game, cited
  for comparison (Table 1, p. 2).
- related [[shinn2023reflexion]]: verbal reflection between attempts, here from video.
- related [[tan2025cradle]]: a general agent with self-reflection on commercial games.
- related [[wang2024voyager]]: experience accumulated as text and code across attempts.
- related [[simateam2025sima]]: a trained agent that practises to improve, against prompt-only
  reflection here.
- related [[wang2025gametars]]: a VLM post-trained on game trajectories, the trained alternative to
  prompt-only reflection.
- related [[zhang2026generalist]]: the same group's survey, which recomputes this benchmark's mean
  scores.
- related (our setting, untested): none for training our policies; it is evidence that prompt-only
  reflection gives VLMs small gains in control games, so it would not by itself make a VLM a
  usable teacher for real-time pixel play.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: wang2026selftaught
title: "Self-Taught Policy Improvement for Vision-Language Game Agents"
authors: [Zhengcheng Wang, Jiahao Wu, Ka Yiu Lee, Xianliang Wang, Wenhao Yu, Xinyi Yang, Wentao Zhou, Zhe Ni, Hanlin Yang, Liwen Zhu, Weiming Liu, Stefano V. Albrecht, Yitao Liang, Haobo Fu]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.38204
arxiv: 2612.38204
doi:
pdf_sha256: b8f5cce946a37c7c0ad12bdc7b0ffe7c365cdd2a729e84d350f1044f5acba6c3
tags: [vision-language-models, privileged-information, self-distillation, game-agents, procgen, minihack, crafter]
area: game-agents
area2: distillation-compression
status: read
read: 2026-12-27
---

# Self-Taught Policy Improvement for Vision-Language Game Agents

<!-- Read from arXiv v1 (2026-12-23), all 25 PDF pages; pp. 10-13 are references, pp. 13-25 appendices. -->

## TL;DR

A VLM plays with the true game state in its prompt; reasoning and actions that pass a filter are
cloned into the same model without it. On bigfish, MiniHack and Crafter it beats action cloning and
two RL methods; cloning only the actions does far worse, though on MiniHack it still tops both RL ones.

## Problem

VLMs answer questions about images but act badly in games from pixels. Imitation needs expert
action data and, the authors say, overfits it; RL on sparse rewards gives the reasoning little
guidance; earlier self-taught methods are mostly language-only, with no grounding in the
environment's state (Sec. 1, pp. 1-2, Sec. 2, p. 3).

## Method

### Setup

- A POMDP: the observation is the current screenshot and a basic text prompt; MiniHack adds a
  five-step action-outcome history; no past images. The true state is available in training only
  (Sec. 3.1, p. 3, App. A.3, p. 21).
- Games: ProcGen bigfish (9 actions, 512×512 frame), ten MiniHack tasks (8-12 actions, 9×9 tile
  crop upscaled to 288×288), Crafter in its Craftax classic reimplementation (17 actions)
  (App. A.3, pp. 21-22).
- The privileged text: for bigfish, size bucket, direction and distance of the nearest smaller and
  larger fish, the fastest approaching and escaping move and a safe direction; for MiniHack, a
  language rendering of view, vitals, inventory and last message; for Crafter, player, inventory,
  nearby entities and affordances such as "can make wood pickaxe" (App. A.1, p. 15, App. A.3, p. 21).

### Architecture and sizes

- One Qwen3-VL-8B-Instruct, fine-tuned whole; teacher and student are the same weights, the
  teacher only having the extra prompt (Sec. 3.3, p. 4, Table 5, p. 24).

### Objective

- Roll out the privileged policy: it writes reasoning then an action. If the action fails, it gets
  the next frame and writes outcome, reflection, new reasoning and action (Eq. 2, p. 5).
- Keep a sample if the state parsed from the reasoning (by the fixed pretrained VLM) matches the
  simulator's attributes at rate Q ≥ τ = 0.7 and the action succeeds (Eq. 3, p. 5).
- Strip the state from the prompt and minimise the negative log-likelihood of the whole target,
  reasoning included (Eq. 4, p. 5), mixed with a replay sample of earlier rounds at rate
  α β^(k−j−1), α = 0.2, β = 0.8 (Sec. 3.5, p. 5, Table 5, p. 24).
- At test the model sees no state; reflection runs after a failed action (Sec. 3.6, p. 6).

### Training and compute

- Eight rounds are plotted (0-7, round 0 the untrained model); retained samples about 15k (bigfish),
  18k (MiniHack), 30k (Crafter) (Fig. 3, p. 8, Table 1, p. 7).
- AdamW, bf16, cosine schedule with 0.1 warm-up, batch 4 per device, rollout temperature 0.7,
  8 NVIDIA H20 GPUs; lr 1e-5 (bigfish), 1e-6 (others), shared by all trained methods
  (Table 4, p. 23, Table 5, p. 24, Table 6, p. 24).
- Baselines: zero-shot Qwen3-VL-8B and Gemini-3.5-flash; SFT on action tokens from rule-based
  experts or a PPO-RNN (Crafter); GRPO and GiGPO for 50 epochs with a 0.04 KL penalty. STPI, GRPO and
  GiGPO get failed-action feedback at test; SFT does not (Sec. 4.1, p. 6, Table 5, p. 24,
  App. A.4, p. 23).
- Checkpoint per method chosen by validation reward on 8 seeds (SFT: the final one); test on 32
  episodes (bigfish), 16 (Crafter), 16 per task (MiniHack) (Sec. 4.1, p. 7, App. A.4, p. 23).

### Design choices

- Privileged state in the rollouts (C10); reasoning rather than action tokens as the target (C5).
- Reflection, reasoning filter and replay (C11).
- MiniHack's privileged prompt tells the teacher to describe what it sees as a player would, without
  field names or raw numbers, so the text stays reachable from pixels (App. A.1, p. 19); not ablated.

## Assumptions

- A1: The training environment exposes the true state, and attributes and hints derived from it,
  which are put into the teacher's prompt (Sec. 3.3, p. 4, App. A.3, p. 21).
- A2: The games have small game-specific discrete action sets and wait for the model's reasoning
  and action at each step (reader's inference, App. A.3, pp. 21-22).
- A3: The pretrained model, given the state as text, already plays better than it does from pixels
  (Sec. 3.3, p. 4, Fig. 3, p. 8).
- A4: The environment reports whether each action succeeded, in training and at test
  (Sec. 3.4, p. 5, Sec. 3.6, p. 6).
- A5: The state claims in a reasoning trace can be parsed and matched against simulator attributes
  (Sec. 3.4, p. 5).
- A6: One policy per game, evaluated on held-out seeds of that game (Sec. 4.1, p. 6, Sec. 5, p. 10).
- A7: The prompts carry hand-written strategy lists for each game (App. A.1, pp. 14-19,
  App. A.4, p. 23).
- A8: A policy that scores higher on the proxy of reasoning match and action success also gets a
  higher return, which the paper calls its ordering assumption (Sec. 3.2, p. 4).

## Claims

- C1: Bigfish, test: full STPI scores reward 13.88 (std 18.12), wins 31.3% and survives 271 steps,
  against 5.41 for SFT, 7.97 (6.3% wins) for GRPO, 7.31 for GiGPO, 3.00 for Gemini-3.5-flash and
  0.56 for the untrained Qwen3-VL [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 7).
- C2: MiniHack, ten tasks: STPI wins 58.1% (reward 0.52, action success 94.1%), against SFT 53.8%,
  Gemini 50.0%, GRPO 36.9%, GiGPO 32.5% and untrained Qwen3-VL 13.8%
  [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 7).
- C3: Crafter (Craftax classic, shaped reward): STPI scores 27.9 and 7.5 achievements, against
  GiGPO 20.5 and 4.9, GRPO 16.3 and 4.2, SFT 16.9 and 2.2, untrained Qwen3-VL 12.1 and 3.3; it is
  the only agent reaching coal, a stone pickaxe, a wood sword and a skeleton kill
  [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 7, Sec. 4.2, p. 8).
- C4: STPI's reasoning misstates the state less than every trained baseline's (14.6% vs at least
  37.3% on bigfish, 26.2% vs 34.1% on MiniHack, 28.91% vs 41.64% on Crafter); zero-shot Gemini is
  lower on MiniHack (24.5%) [A1, A2, A3, A5, A6, A7] (Table 1, p. 7).
- C5: Cloning only the action tokens of the same kind of privileged rollouts does far worse than
  cloning reasoning too, which the authors describe as the gain largely vanishing: reward 5.38
  (bigfish, no wins), 0.26 and 38.1% wins (MiniHack) and 15.2 (Crafter), against 13.88, 0.52, 58.1%
  and 27.9 with reasoning, and 0.56, −0.16, 13.8% and 12.1 for the untrained model
  [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 7, Sec. 4.2, p. 8).
- C6: On Crafter, action-only SFT on a PPO-RNN expert's pairs (about 100k) reaches 2.2 achievements,
  below the untrained model's 3.3, though its reward is higher (16.9 vs 12.1) [A2, A6, A7]
  (Table 1, p. 7).
- C7: Training cost: STPI uses 23k, 25k and 47k environment interactions and 43, 48 and 80 GPU hours
  on 8 H20s (bigfish, MiniHack, Crafter), against 120k-242k and 180-420 for GRPO, 127k-230k and
  190-440 for GiGPO, and 5-30 GPU hours for SFT on collected data [A1, A2, A6] (Table 6, p. 24).
- C8: The same weights with the privileged prompt out-score the pixel-only prompt in mean validation
  reward at every round in all three games; read from the plot, the untrained model goes from about
  1, -0.2 and 10 without the state to about 14, 0.67 and 25 with it (bigfish, MiniHack, Crafter)
  [A1, A2, A3, A6, A7] (Fig. 3, p. 8).
- C9: Pixel-only validation reward rises in early rounds, peaks at round 3 (bigfish), 6 (MiniHack)
  and 4 (Crafter), and in places declines after, staying below the privileged prompt's
  [A1, A2, A3, A4, A5, A6, A7] (Fig. 3, p. 8, Sec. 4.2, p. 8).
- C10: Rollouts without the privileged state lose the most of any ablation: reward down 5.9, 0.23 and
  10.9, progress down 25.0 points, 18.1 points and 3.6 achievements, hallucination up 12.4, 9.9 and
  29.4 points (bigfish, MiniHack, Crafter) [A1, A2, A3, A4, A5, A6, A7]
  (Table 3, p. 9, Sec. 4.4, p. 9).
- C11: Removing reflection (training and test), reasoning filtering or replay lowers reward in all
  three games (by 0.04 to 6.8 in each game's own units); without filtering hallucination rises by
  4.2-6.5 points in every game, while without reflection or replay it falls in some games
  [A1, A2, A3, A4, A5, A6, A7] (Table 3, p. 9).
- C12: On 100 Crafter test states, training lowers the pixel-only model's per-token NLL of a
  privileged-prompt reasoning trace from 1.363 to 1.272 (mean; median 1.366 to 1.271), with 0.381
  for the model given the state [A1, A3, A7] (Table 2, p. 9).
- C13: Over three training seeds on bigfish, STPI's test reward is 13.88, 15.41 and 12.81 and SFT's
  5.41, 4.28 and 5.94 [A1, A2, A3, A4, A5, A6, A7] (Table 7, p. 25).
- C14: STPI beats SFT on bigfish at Qwen3-VL 2B (8.13 vs 4.35), 8B (13.88 vs 5.41) and 32B (14.91 vs
  5.78) [A1, A2, A3, A4, A5, A6, A7] (Table 8, p. 25).
- C15: With a fixed rollout buffer, some accepted samples and the state-distribution gradient
  dropped, the filtered cloning loss's gradient is proportional to a one-step REINFORCE surrogate
  with reward 1 for accepted samples; that this raises the game return rests on A8 [A8]
  (App. A.2, p. 20).

## Implementation notes

- The number of episodes and steps per round, and SFT epochs per STPI round, are not stated
  (source: assumption; Table 5, p. 24 marks the STPI epoch entry as not applying).
- The match-rate attributes per game and their numeric tolerances are not listed
  (source: assumption; Sec. 3.4, p. 5 only says a predefined set).
- Whether the Table 6 costs cover all rounds or stop at the selected one is not stated
  (source: assumption).
- A test-time reflection needs the environment to say an action failed; for bigfish success means
  eating a fish or, for a move, changing position (source: App. A.3, p. 21).
- Each round starts from the previous round's weights (source: Alg. 1, p. 4).

## Limitations / open questions

- Needs privileged state in training; single-frame input stays short of human level; one policy per
  game with no transfer; later rounds can forget (Sec. 5, p. 10).
- The teacher is given more than hidden state: bigfish's block names a safe direction and the best
  escaping move (App. A.3, p. 21).
- The SFT comparison is not like for like: STPI and the RL baselines get failed-action feedback at
  test and SFT does not (Sec. 4.1, p. 6, App. A.4, p. 23). Removing reflection, in training and test,
  costs STPI 6.8 reward on Crafter (Table 3, p. 9), so it can matter.
- MiniHack is an exception to the action-only result: it wins 38.1% (reward 0.26), above GRPO's 36.9%
  (0.23) and GiGPO's 32.5% (0.22), and keeps over half of the gain from the untrained 13.8% to the
  full 58.1% (reader's arithmetic, Table 1, p. 7).
- The RL baselines' convergence rests on training-rollout curves with wide bands (Fig. 4, p. 25).
- Test spreads are large (bigfish 13.88 ± 18.12) and only bigfish has several training seeds
  (Table 1, p. 7, Table 7, p. 25).
- The text calls STPI's reasoning-trace NLL drop evidence that pixels now reach what needed
  privileged input; the drop is small beside the gap to the reference (C12) (reader's view).
- Open question: would a small non-language policy gain from the same scheme? The result that
  actions alone transfer little is for a VLM with reasoning text.

## Related

- related [[rusu2016policy]]: distils a teacher's policy into a student; here teacher and student share weights and differ in input.
- related [[shinn2023reflexion]]: also reflects in words after a failure; here the reflections are also training targets.
- related [[ross2011reduction]]: also alternates the current policy's rollouts with supervised learning on a better-informed labeller's output.
- related [[pinto2018asymmetric]]: also uses simulator state in training only, for the critic instead of a teacher prompt.
- related [[hafner2022spectrum]]: defines Crafter; this paper runs a Craftax reimplementation with its own weighted reward.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

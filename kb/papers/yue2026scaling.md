---
id: yue2026scaling
title: "Scaling Behavior Cloning Improves Causal Reasoning: An Open Model for Real-Time Video Game Playing"
authors: [Yuguang Yue, Irakli Salia, Samuel Hunt, Chris Green, Wenzhe Shi, Jonathan J Hunt]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2601.04575
arxiv: 2601.04575
doi:
pdf_sha256: 0ea20ed7a664e5e599195184c26dc122b56084da2f52a775a6f94c7bdf59a80a
tags: [behavior-cloning, pixels-to-actions, keyboard-mouse, causal-confusion, scaling-laws, open-p2p]
area: game-agents
area2: imitation-from-video
status: read
read: 2026-12-21
---

# Scaling Behavior Cloning Improves Causal Reasoning: An Open Model for Real-Time Video Game Playing

<!-- Version read: arXiv v2 (28 Jan 2026), 27 pages. The model is called Pixels2Play (P2P); the
release is "Open-P2P" (p. 1, p. 3). -->

## TL;DR

Releases Pixels2Play (P2P): a 150M-1.2B decoder-only transformer from 192x192 frames (and optional
text) to keyboard and mouse actions at 20 Hz, behavior-cloned on 8,300+ hours of released human
gameplay (44 titles). Test loss is power-law in data size; a causality score generally rises with scale.

## Problem

Game agents from RL need per-game environments and reward design (Sec. 1, p. 1). Behavior
cloning (BC) could generalise across games but suffers distribution shift and causal confusion
(copying correlates such as brake lights, or past actions) (Sec. 1, p. 1). Earlier multi-game
systems did not release code or data (Sec. 6, p. 9). The paper provides an open recipe, data and
checkpoints for keyboard-and-mouse games on desktop computers, and studies how scale changes causal behaviour.

## Method

### Setup

- Data: human gameplay recorded at 20 FPS as (frame, keyboard+mouse action) pairs; >8,300 hours,
  ~600M pairs after filtering (Sec. 2.1, p. 2). Fig. 8 titles the annotated set "8351 hours"
  (p. 14). Games: 44 titles listed in App. A.1 (p. 13), including the two Godot test games; the hour shares are in Fig. 8.
  12 of them are Roblox games; Doom 10.2%, Need for Speed 8.2% (Fig. 8, p. 14).
- Text annotations: a commercial VLM writes goal-level instructions with start/end times for
  segments; one prompt for all games (Sec. 2.1.1, p. 2; App. A.4, p. 15-16). Text is used only in
  the instruction-following evaluation (Sec. 4, p. 6).
- Correction data: a human takes over when the deployed policy gets stuck; loss is masked on the
  agent's own actions; <1% of the annotated data (Sec. 2.1.2, p. 3).
- Two Godot test games (Hovercraft, Simple-FPS) are collected and used for automatic
  evaluation (Sec. 2.1.3, p. 3; App. A.5, p. 17).
- Unlabeled video (117,639 hours, public sources) is described in App. B (p. 17-18); not
  released for copyright (p. 17).
- Output: keyboard (up to 4 keys) and mouse (x, y, 2 buttons) per frame (Sec. 3, p. 3).

### Architecture and sizes

- Per timestep: a text token (a default null token when unannotated), image token(s), an
  optional "reasoning" token, a ground-truth-action block and one action-prediction token
  `a_in`; token count `N_i + N_a + 3` (Sec. 3, p. 3-4; Fig. 2a, p. 4).
- Image encoder: first six layers of EfficientNet, linear projection to `N_i` tokens
  ({1..4} in the text, 1 in Table 2); trained jointly, which gave lower train and validation
  perplexity than frozen (Sec. 3, p. 3; App. C.1, Fig. 11, p. 18-19; Table 2, p. 20).
  Input 192x192 (Sec. 3, p. 3).
- Text: EmbeddingGemma embeddings, mean-pooled, precomputed (Sec. 3, p. 4).
- Policy transformer is decoder-only, from scratch, RoPE, sliding-window KV cache; a 3-layer
  action decoder expands `a_in` autoregressively into 8 action tokens (4 keys, 2 mouse, 2
  buttons), giving one policy-transformer pass per step and ~5x faster inference than predicting
  all action tokens in the backbone (Sec. 3, p. 3-4; Table 2, p. 20).
- Attention mask: `a_in` cannot see the same-step ground-truth action; no token attends to
  `a_in` (Fig. 2b, p. 4).
- Sizes (Table 2, p. 20): 150M 10 layers/1024 hidden; 300M 20/1024; 600M 9/2048; 1.2B 22/2048;
  16 query and 16 KV heads; history 200 frames.

### Objective

- Cross-entropy on action tokens (the paper reports "perplexity of keys" as test loss and trains
  the IDM with cross-entropy; the policy loss is not written as an equation) (Sec. 4 footnote 2,
  p. 6; App. D.8.1, p. 25-26). Loss is masked on the agent's actions in correction data (p. 3).
- Mouse: quantile-binned discretisation; at inference a truncated normal fitted per axis
  (`mu`=0, `sigma_x`=96, `sigma_y`=22) is sampled within the predicted bin (Sec. 3.1, p. 5-6).

### Training and compute

- 8xH100; mixed precision (bf16 activations, fp32 params), z-loss and query/key normalisation; AdamW lr 1e-4
  (3e-5 for 1.2B), wd 1e-4, batch 5-10 (Table 2); lr picked from {1e-4, 3e-4, 3e-5} on the full
  data (App. D.1, D.3, p. 19-20). Total steps and wall-clock are not stated.
- Inference on an RTX 5090 (a second GPU renders the game): 80/64/62/40 FPS for
  150M/300M/600M/1.2B (Table 1, p. 6; App. D.1, p. 19).
- Scaling study: a static ~500M-frame (~7,000 h) subset at 100/50/25/12/6% (Sec. 5, p. 7).

### Design choices

- Conditioning on ground-truth previous actions during training, with the masking above, gave
  more human-like action persistence than frames alone; without an action decoder, or with little
  data, causal confusion (action copying) was pronounced (Sec. 3, p. 4). No ablation table is
  given for this; it is the authors' observation, shown with qualitative videos (Sec. 3, p. 4).
- Training-inference gap: lossy compression at recording and resizing; RGB resizing gave a smaller
  gap than YUV, identical resize code in training and inference closed another gap, and data
  augmentation (Table 3, p. 20) reduced it further (Sec. 3.1, Fig. 3, p. 5).
- Unlabeled-data pretraining (IDM pseudo-labels, ~10x the labeled data) lowers test loss but did
  not make the 600M policy preferred by humans (App. D.8, Fig. 16, p. 25-27) (C8).

## Assumptions

- A1: Gameplay is recorded at 20 FPS from expert human players, filtered by an automated and a
  human quality check (Sec. 2.1, p. 2, App. A.3, p. 14).
- A2: Keyboard-and-mouse games on desktop computers viewed as 192x192 RGB frames; one policy handles all games
  (Sec. 1, p. 1, Sec. 3, p. 3).
- A3: Scaling and causality results use a static ~500M-frame subset, models trained for multiple
  epochs until overfitting or no improvement, i.e. a data-constrained regime (Sec. 5, p. 7).
- A4: Held-out test loss and the causality score are measured on the same game mixture as the
  training data; the paper does not describe the split (reader's inference, Sec. 5, p. 7).
- A5: The causality score perturbs image frames only, by swapping in a frame from another scene of
  the same game, with C=10 chunks, p=0.5, B=32 (Sec. 5.2, pp. 8-9).
- A6: Checkpoints for scaling and causality plots are chosen by lowest test loss (Sec. 5.2, p. 9,
  App. D.7, p. 25).
- A7: Human evaluators are unspecified and blinded to the model; they count six faults per video
  (wall hits, shooting into the air, missed targets, non-human movement, idling, jitter), normalised
  by video length; the 20 videos per model are 6 DOOM/Quake checkpoints x 3 repeats plus 2 Roblox
  videos (1-2 minutes each) (Sec. 4.2, p. 6, App. D.4, p. 19).
- A8: Inference uses an RTX 5090-class GPU with a separate GPU rendering the game (Sec. 1, p. 1,
  App. D.1, p. 19).
- A9: Every game used in the evaluations (DOOM, Quake, Be a Shark, Hypershot, Hovercraft, Simple-FPS)
  is in the training list; no held-out game and no fine-tuning to a new game is reported (reader's
  inference, App. A.1, p. 13, Sec. 4, p. 6).
- A10: The toy task is trained with SGD, batch size 1, a fixed learning rate and optimal-behaviour
  data only (Sec. 5.1.1, p. 8).

## Claims

- C1: Four model sizes (150M-1.2B) on two Godot games, 16 runs each: Hovercraft loop time
  41.1±8.8, 41.7±8.2, 38.1±4.2, 36.8±2.9 s (150M/300M/600M/1.2B, lower is better); Simple-FPS
  hits minus hits received 25.3±6.5, 25.1±5.6, 26.5±10.4, 26.6±3.7. The 1.2B model has the best
  mean in both, but every gap between 1.2B and a smaller model (Hovercraft 4.3, 4.9 and 1.3 s;
  Simple-FPS 1.3, 1.5 and 0.1 hits) is within the smaller model's standard deviation [A2, A8, A9] (Table 1, Sec. 4.1, p. 6).
- C2: Human evaluators counted faults per video (rubric in A7) on 20 videos per model (6 DOOM/Quake
  checkpoints x 3 repeats plus 2 Roblox); Fig. 4a reports "preference" rates between sizes, larger
  preferred: 1.2B over 600M 65%/30% (5% ties), over 300M 70%/25%, over 150M
  80%/20%; 600M over 300M 55%/40%; 600M over 150M 65%/35%; 300M over 150M 70%/25% (percent
  as printed on Fig. 4a) [A7, A9] (Fig. 4a, Sec. 4.2, p. 7, Table 4, pp. 20-22).
- C3: With the text instruction "press the red button" in a Quake maze (5 runs per condition) the
  success rate was 80% (1.2B), 40% (600M), 80% (300M), 40% (150M); without the instruction 20% for
  1.2B and 300M and no bar shown for 600M and 150M; the paper says the model "actively
  conditions" on text, but only for simple instructions like those in training [A2, A9] (Fig. 4b,
  Sec. 4.2.1, p. 7).
- C4: Test loss falls with data size as a power law `L(D) = L_inf + (D_c/D)^alpha`; for 1.2B the
  fit is `L_inf`=1.111, `alpha`=0.2336, `D_c`=17 over 30M-500M frames (the loss spans only about
  1.146-1.129, and it is keyboard perplexity only, mouse excluded); the paper says larger models
  benefit more from extra data when data is plentiful (50-100%); in Fig. 13 the size order holds only
  at 500M frames (600M is highest at 30M-250M) and the curves cross [A3, A4] (Sec. 5, Fig. 5, footnote 2, pp. 6-8, Fig. 13-14, App. D.6, pp. 23-24).
- C5: In a toy task with a causal feature (obstacle) and a spurious one (previous-step brake
  light), a linear policy trained with SGD makes no progress toward the causal solution, while
  MLPs learn it and deeper MLPs learn it faster [A10] (Fig. 6, Sec. 5.1.1, p. 8).
- C6: The causality score (KL between outputs on original and frame-perturbed inputs) generally
  increases with model size and dataset size, except at the smallest dataset (30M frames), where
  (read from Fig. 7, approximate) 600M is highest (about 0.0117, close to its own 500M score), then
  150M (about 0.0097), 300M (about 0.0090) and 1.2B (about 0.0089); at 500M frames 1.2B is highest
  (about 0.0135) while 150M, 300M and 600M are nearly equal (about 0.0117-0.0118, a gap of the order of
  the stated standard deviation, ~1e-4) [A3, A5, A6, A9] (Fig. 7, Sec. 5.2, pp. 8-9).
- C7: The causality score rises through training even after test loss overfits, and a 600M model
  trained on 30M frames can exceed one trained on 500M at intermediate steps, so the paper says
  loss and causality score should be read together [A3, A5, A9] (Fig. 15, App. D.7, p. 25, Sec.
  5.2, p. 9).
- C8: Pretraining the 600M model on IDM-pseudo-labeled unlabeled video (~10x the labeled data) then
  fine-tuning lowers test loss at equal frames, but Godot scores change only incrementally
  (Hovercraft 38, Simple-FPS 24 vs 38.1, 26.5) and the human evaluation did not significantly
  prefer it [A2, A3, A9] (Fig. 16, Table 5, App. D.8.3-D.8.5, pp. 26-27).
- C9: Data augmentation and a bitwise-identical resize function between training and inference
  reduce the offline-online gap; RGB resizing gives a smaller gap than YUV, and the gap grows as
  the compression quality drops [A2] (Fig. 3, Sec. 3.1, p. 5).
- C10: The model runs at 80/64/62/40 frames per second for 150M/300M/600M/1.2B on an RTX 5090,
  above the 20 Hz needed [A8] (Table 1, p. 6, Sec. 3, p. 3).
- C11: The Abstract asserts that the best model "achieves performance competitive with human players"
  across a variety of 3D games; the results give model-vs-model fault counts and two Godot scores,
  with no human-player baseline (see Limitations) [A7, A9] (Abstract, p. 1, Sec. 4, pp. 6-7).
- C12: The authors release all data (8,300+ hours), training and inference code and pretrained
  checkpoints under an open license [] (Abstract, p. 1, Sec. 1, p. 1).

## Implementation notes

- Release: data, code and checkpoints under an open license at https://elefant-ai.github.io/open-p2p/
  (source: Abstract, p. 1, footnote 1). The unlabeled data is not released (source: App. B.1, p. 17).
- Text conditioning uses frozen precomputed EmbeddingGemma embeddings; unannotated frames get a
  default null text token (source: Sec. 3, p. 3-4; Fig. 2a, p. 4).
- Mouse sampling: quantile-binned classes, then a truncated normal with `mu`=(0, 0),
  `sigma`=(96, 22) bounded by the predicted bin (source: Sec. 3.1, p. 5-6).
- Camera/sensitivity settings per game affect performance: Roblox 0.52, Quake 3.5 with smoothing
  off, DOOM 22% (source: App. D.2, p. 19).
- Quality filter: no key held >60% of frames, <=6 keys at once, minimum interaction, low
  action-model likelihood flagged for human review (source: App. A.3, p. 14).
- Causality score code: `C=10`, `p=0.5`, `B=32`; the perturbed frame comes from another scene of
  the same game in the batch (source: Sec. 5.2, p. 8-9).
- Total training steps, epochs and wall-clock hours are not given (source: assumption, not stated
  in App. D.1, p. 19).

## Limitations / open questions

- It follows only simple instructions similar to its training instructions; the text data is
  small and not diverse (Sec. 4.2.1, p. 7).
- Online evaluation is mostly human review of videos with small samples (20 videos per model; the
  Godot games use 16 runs), and Be-a-Shark and Hypershot are excluded from the fault rubric because
  their environments are not controllable (App. D.4, p. 20). No game score, progress or completion is
  measured on real games. The Abstract's "competitive with human players" has no human-player
  baseline in the results (Abstract, p. 1, Sec. 4, pp. 6-7). (Reader's reading.)
- Every evaluated game is a training game (A9): nothing shows transfer to an unseen game. (Reader's
  reading.)
- The Fig. 4a "preference" bars look derived from the fault counts: counting the lower Table 4 score
  over the 18 DOOM/Quake runs per pair gives win/tie/loss 11/1/6, 12/1/5, 14/0/4, 10/1/7, 12/0/6,
  12/1/5, and two Roblox videos per pair can reproduce all six printed rows (e.g. 13/1/6 of 20 =
  65/5/30). The paper does not say how the bars were computed. (Reader's reading, from Table 4, pp.
  20-22.)
- The causality score measures sensitivity to frame perturbation, not task success; the paper does
  not show that a higher score gives better play (Sec. 5.2, p. 8-9). (Reader's reading.)
- Scaling and causality use a single 500M-frame subset, one seed per cell as far as stated, and the
  test-loss range is narrow (about 1.129-1.147, Fig. 13, p. 23), so the model-size ordering at fixed
  data is small. (Reader's reading.)
- Table 2 lists 9 layers for the 600M model and 10 for 150M, with hidden size 2048 for 600M
  (fewer layers than the 300M's 20); the table is as printed (Table 2, p. 20).
- Annotated hours: ">8,300" in the text vs "8351" in Fig. 8 (p. 2, p. 14); consistent but
  differently rounded.
- Open question: do the causality-score trends hold for pixels-to-actions policies with a
  different conditioning design (no ground-truth-action tokens)? The paper has no such ablation.
- Open question: the 600M model was the only one tested with unlabeled-data pretraining.

## Related

- related [[baker2022video]]: VPT, the earlier IDM-pseudo-label pipeline that this paper's
  unlabeled-data pretraining and 20 FPS recording follow (App. D.8.1, p. 25).
- related [[magne2026nitrogen]]: a contemporaneous open multi-game model, for controller-based
  console games; this paper targets keyboard and mouse (Sec. 6, p. 9).
- related [[tuyls2024scaling]]: scaling laws for imitation (loss against model and data size); this
  paper fits only data-size power laws and leaves the compute-optimal question open (Sec. 5, p. 7).
- related [[lee2022multigame]]: Multi-Game Decision Transformers, an offline multi-game model that
  scales with size; this one uses keyboard-and-mouse 3D games and BC only.
- related [[wang2025gametars]]: a generalist game agent also evaluated by human comparison.
- related [[reed2022generalist]]: Gato, an earlier multi-game generalist agent (Sec. 6, p. 9).
- related (our setting, untested): a released multi-game pixels-to-actions policy at 20 Hz is a
  candidate multi-game transformer baseline for our harness; whether its results (human-judged,
  mostly Roblox/FPS/racing games) transfer to our games, action spaces or metrics has not been
  tested, and the paper tests no unseen game.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

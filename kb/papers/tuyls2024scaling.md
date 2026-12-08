---
id: tuyls2024scaling
title: Scaling Laws for Imitation Learning in Single-Agent Games
authors: [Jens Tuyls, Dhruv Madeka, Kari Torkkola, Dean P. Foster, Karthik Narasimhan, Sham Kakade]
year: 2024
venue: TMLR 2024 (arXiv v3 read)
url: https://arxiv.org/abs/2307.09423
arxiv: 2307.09423
doi:
pdf_sha256: e14c8978e8392fd4174d6c4adbd5acb504bde037e7e4d7ce0da58a33adc173dd
tags: [scaling-laws, behaviour-cloning, atari, nethack, compute-optimal, isoflop, context-length]
area: game-agents
area2: offline-in-context-rl
status: read
read: 2026-12-08
---

# Scaling Laws for Imitation Learning in Single-Agent Games

<!-- Read from arXiv v3 (2024-12-19), all 32 PDF pages: pp. 1-12 paper, pp. 13-15 acknowledgements and references, pp. 16-32 appendices A-L (Figs. 9-17 are the per-game Atari fits, read from page images). PDF and printed page numbers agree. The code was not read. -->

## TL;DR

Fits isoFLOP scaling laws to behaviour cloning of bot and RL experts on 8 Atari games and NetHack:
loss and return improve as power laws in compute. A forecast-sized NetHack model scores 7,784, 1.7×
the best prior offline result but well below its expert.

## Problem

Imitation learners are often reported to fall short of the policy that made the data, even in single-
agent games, but the role of model and data size had not been studied closely, unlike in language
models (p. 1). The question is how compute, split into model and data size, affects behaviour-cloning
loss and return (p. 3).

## Method

### Setup

- Behaviour cloning on state-action trajectories from one expert policy, without rewards (p. 3).
- Atari: Battle Zone, Q*bert, Name This Game, Phoenix (from the Atari-5 subset), Space Invaders, Bank
  Heist, Boxing, Breakout (random picks, Montezuma's Revenge excluded) (p. 4, p. 19). A CNN expert is
  trained with PPO per game, and about 1B samples of its rollouts are collected (p. 4).
- Atari observations are 84×84 images; action sets of 4 to 18 per game (p. 32).
- NetHack: NLD-AA (about 3B samples of the rule-based bot AutoAscend), extended to about 55B
  (NLD-AA-L) with more AutoAscend rollouts (p. 4). Dungeon and inventory glyphs are regenerated so the
  learner sees what the expert uses (p. 17).
- Held-out loss is on about 100 trajectories (Atari) or 10k (NetHack); return is averaged over 100
  rollouts (Atari) or at least 500 (NetHack) (p. 4, p. 6).

### Architecture and sizes

- Atari: three conv layers (8×8/4, 4×4/2, 3×3/1) and one linear policy head; all widths scaled, up to
  12 sizes from 1k to 5M parameters (p. 4, p. 16).
- NetHack BC: encoders for the dungeon (10 conv layers), message, status lines, inventory, previous
  action and a 9×9 crop, a two-layer MLP and a Transformer with policy and value heads; 10 sizes from
  200k to 200M parameters, scaling width and depth (p. 4, pp. 17-18).
- NetHack RL: an LSTM in place of the Transformer, no inventory features; 9 sizes from 100k to 50M
  trained with IMPALA (pp. 17-18, p. 22).
- Reported FLOPs and parameters count only the scaled parts ("effective" counts) (p. 4).

### Objective

- Cross-entropy of the expert's action given a history h_t (Eq. 1, p. 3).
- For each FLOP budget, the best model size is read from a fitted parabola; N_opt, D_opt and L_opt (or
  the inverse-power return R_opt = (a_R C^γ + b_R)^-1) are then regressed on the budget C (Eq. 2,
  p. 4, Eq. 6, p. 7). A second, parametric fit is quadratic in log N and log D, minimised under
  6ND = C (Eq. 3-5, p. 6).

### Training and compute

- Atari BC: Adam, learning rate 1e-4, batch 128, unroll 32, 30 data workers; PPO experts: Stable
  Baselines3, 5e7 timesteps, learning rate 2.5e-4, batch 256, entropy 0.01, γ 0.99, GAE 0.95, clip 0.2;
  runs took about 1-2 days on RTX 3090, 2080 Ti, A5000 and A6000 GPUs (p. 19).
- NetHack BC: AdamW, learning rate 5e-4, batch 32, unroll 8192, H100 GPUs; RL: RMSprop, learning rate
  2e-4, batch 32, unroll 80, 90 actors, V100s (p. 20).
- FLOP budgets from 1e14 to 5e18 across domains (p. 4); RL budgets 1e13 to 1e17 (p. 22).
- Backward pass counted as twice the forward; 6ND FLOPs for the NetHack Transformer (8ND for RL)
  (pp. 18-19).

### Design choices

- A constant learning rate, so snapshots of one run give several budgets (p. 10); 5e-4 was best among
  constant rates, cosine was better for the forecast runs (Fig. 8, p. 21).
- NetHack width-to-depth aspect ratio (hidden size / layers) kept a little over 100 (p. 20, Fig. 8,
  p. 21).
- Inventory glyphs and long context for parity with the expert (C14, C15).
- Games with relatively dense reward, so that score tracks progress (p. 9).

## Assumptions

- A1: Single-agent games with relatively dense rewards, where the score tracks learning progress
  (p. 3, p. 9).
- A2: All demonstrations come from one expert policy, with its actions recorded: PPO agents in Atari,
  the rule-based AutoAscend bot in NetHack; no human data (p. 3, p. 4, p. 12).
- A3: Data are not the binding constraint: a fast simulator and cheap expert give about 1B samples per
  Atari game and about 55B for NetHack (p. 4, p. 10).
- A4: Atari: the 8 listed games, 84×84 image observations and a small CNN, scaled in width (p. 4,
  p. 16, p. 32).
- A5: NetHack: the Transformer architecture of p. 17-18, AutoAscend data and the Human Monk role in
  the evaluation tables (p. 9, p. 17).
- A6: Scaling fits use a constant learning rate and the sizes and budgets listed, counting only the
  scaled parts of the network (p. 4, p. 10).
- A7: Atari is mostly Markovian and the learner sees the same pixels as the expert; NetHack is partially
  observed (p. 11).
- A8: One training run per point, with no seed spread for the paper's own agents (reader's inference,
  Table 3, p. 17, Fig. 4, p. 8).

## Claims

- C1: For every compute budget the held-out loss against model size is a concave-up curve with a clear
  minimum, in all games, and the best loss falls as the budget grows; loss-optimal model size, data
  size and loss follow power laws (plus a constant) in FLOPs [A1, A2, A3, A4, A5, A6, A8] (pp. 4-6,
  Fig. 1, p. 2).
- C2: NetHack loss-optimal scaling: N ∝ C^0.61 (95% CI 0.52-0.71) and D ∝ C^0.39 (0.29-0.48) from
  isoFLOP profiles, and 0.590 / 0.410 from the parametric fit, in agreement; L = 26647.69·C^-0.32 +
  0.11 [A2, A3, A5, A6, A8] (Table 1, p. 6, Fig. 1, p. 2).
- C3: Atari loss fits, exponents of N / D / L per game: Bank Heist 0.60 / 0.50 / -0.49, Battle Zone
  0.58 / 0.51 / -0.17, Boxing 0.77 / 0.34 / -0.24, Breakout 0.74 / 0.46 / -0.31, Name This Game
  0.68 / 0.50 / -0.25, Phoenix 0.79 / 0.40 / -0.26, Q*bert 0.69 / 0.49 / -0.20, Space Invaders
  0.79 / 0.42 / -0.10 [A1, A2, A3, A4, A6, A7, A8] (Fig. 10-12, pp. 24-26).
- C4: Mean return against model size is concave-down with a clear maximum at each budget, and the best
  return, model size and data size improve with FLOPs as power laws (return as the inverse of a power
  law plus a constant) [A1, A2, A3, A4, A5, A6, A8] (pp. 6-7, Fig. 2, p. 5).
- C5: Atari return fits, exponents of N / D, and the exponent γ of C in R = (a·C^γ + b)^-1, per game: Bank Heist 0.61 / 0.47 / -1.15,
  Battle Zone 0.76 / 0.36 / -0.46, Boxing 0.63 / 0.45 / -0.83, Breakout 0.88 / 0.35 / -0.57, Name This
  Game 0.63 / 0.53 / -0.56, Phoenix 0.21 / 0.84 / -0.83, Q*bert 0.77 / 0.43 / -0.99, Space Invaders
  0.50 / 0.63 / -0.28; every model-size slope but Phoenix's is statistically significant
  [A1, A2, A3, A4, A6, A7, A8] (Fig. 14-16, pp. 28-30).
- C6: NetHack return-optimal scaling: isoFLOP N ∝ C^0.51 (0.43-0.59), D ∝ C^0.49 (0.41-0.57);
  parametric 0.605 / 0.395, so the two methods disagree somewhat for return; the return fit is
  R = (3.88e4·C^-0.49 + 1.53e-4)^-1 [A2, A3, A5, A6, A8] (p. 7, Table 1, p. 6, Fig. 2, p. 5).
- C7: In Atari the return laws hold up to expert performance: agents reached the expert return in all
  games except Space Invaders, where budgets were too small [A1, A2, A3, A4, A6, A7, A8] (p. 7, p. 8,
  p. 22).
- C8: In NetHack the fitted return law levels off well before the expert's score of about 17k, which more
  FLOPs and perhaps other improvements would be needed to reach; partial observability is one possible
  reason [A2, A3, A5, A6, A8] (p. 7, p. 9).
- C9: Loss-optimal held-out loss and mean return are highly correlated in all games, well fit by
  R = (a·(1/L)^δ + b)^-1, so return rises smoothly as loss falls [A1, A2, A3, A4, A5, A6, A8]
  (p. 7, Fig. 3, p. 7, Fig. 17, p. 31).
- C10: Forecast tests on NetHack: the predicted sizes were 138M (loss at 40B samples), 32M (return at
  40B) and 45M (return at 55B); the loss law matched the trained model almost perfectly and the return
  models did a bit better than predicted, possibly because forecasts used a cosine schedule (about 5
  and 6.5 days of training) [A2, A3, A5, A8] (p. 8, Fig. 5, p. 9).
- C11: On NetHackChallenge-v0 with the Human Monk, the scaled BC agent scores 7,784 (one seed), 1.7× the
  4,504 for the next best offline method (diff History LM, with a pretrained start), 1,974 BC
  Transformer, 1,058 BC CDGPT5, 201 IQL, 56 CQL and 0.0 DQN; the AutoAscend data average is 17,274,
  and BC with online fine-tuning and kickstarting reaches 10,588 [A2, A3, A5, A8] (Table 2, p. 9,
  Table 3, p. 17).
- C12: In NetHack RL (IMPALA on NetHackScore-v0) the compute-optimal agent grows both model size and
  environment interactions with FLOPs: isoFLOP N ∝ C^0.43, D ∝ C^0.56, R ∝ C^0.32; parametric 0.6 and
  0.4 after dropping low budgets [A5, A6, A8] (p. 7, Fig. 4, p. 8, p. 22).
- C13: Forecast from those fits for reaching average human NetHack score (127k) from scratch: isoFLOP
  4.4B parameters and 13.2T samples, parametric 67B and 0.93T; untested [A5, A6, A8] (Table 6, p. 21,
  p. 22).
- C14: NetHack BC loss improves considerably with context length up to 4,096 steps and only marginally
  beyond [A2, A5, A7] (Fig. 6a, p. 10, p. 11).
- C15: Including the inventory features, which the expert uses, lowers NetHack validation loss, so
  information parity with the expert appears necessary to model it [A2, A5, A7] (Fig. 6b, p. 10,
  p. 11).
- C16: Expert quality changes the ceiling that the scaling laws converge to, not whether they exist;
  p. 12 says they converge to the expert's mean return in all Atari games, but by p. 8 and p. 22
  Space Invaders' budgets never reached it (C7) [A1, A2, A4, A6] (p. 12, p. 8, p. 22).
- C17: For simple games like Atari the laws usually indicate that under 1B samples are needed, while a
  slow simulator or an expensive (e.g. human) expert can make data the bottleneck [A1, A2, A3, A6]
  (p. 10).

## Implementation notes

- Atari FLOPs per conv layer: 2·h_out·w_out·c_out·p with p = k²·c_in; all layers counted (source:
  p. 18).
- NetHack effective parameters: the MLP before the sequence model, the sequence model and the heads
  (source: pp. 18-19).
- Frame stacking, action repeat, sticky actions and the PPO experts' scores in numbers are not given for
  Atari; only the figures' expert lines show the expert scores (source: Fig. 14, p. 28).
- Reward density, expert steps per reward: NetHack 95, Phoenix 76, Battle Zone 20, Breakout 10, Bank
  Heist 8, Name This Game, Space Invaders and Boxing 5, Q*bert 3 (source: App. L, p. 32).
- NLD-AA is released under the NetHack General Public License (source: p. 20).
- Code: https://github.com/princeton-nlp/il-scaling-in-games (source: footnote 1, p. 1).

## Limitations / open questions

- Constant instead of per-budget learning rates add uncertainty to the coefficients; coefficients were
  not compared across environments or architectures; sparse-reward games were not tested (p. 9, p. 10).
- Human data (e.g. NLD-NAO, which lacks actions) were not studied; the experts are bots and PPO agents
  (p. 12).
- Inconsistency: the contributions say the best agent beats prior neural NetHack agents "by at least
  1.7x in all settings" (p. 3), but Table 2's offline-plus-online BC with fine-tuning and kickstarting
  scores 10,588 against 7,784; the abstract and conclusion limit the 1.7× to the offline setting (p. 1,
  Table 2, p. 9, p. 12).
- Inconsistency: p. 12 says the Atari laws converge exactly to the expert return in all games, while
  Space Invaders never reached it (p. 8, p. 22). Reader's reading: the fits' asymptotes 1/b_R need not
  equal the expert either, e.g. Battle Zone 1/1.19e-5 ≈ 84,000 against an expert line near 58,000, and
  NetHack 1/1.53e-4 ≈ 6,500, below the 7,784 the forecast-sized agent reached (Fig. 2, p. 5, Fig. 14,
  p. 28).
- Inconsistency: p. 19 lists a GPU mix including RTX cards for Atari, p. 20 says Atari BC ran on A5000
  and A6000.
- Table 6 gives the RL forecast without column labels; the first number is read here as parameters
  (p. 21, p. 22).
- The Atari fits are given as figure legends only, without tables or intervals (Fig. 10-16, pp. 24-30).
- Open question: do the same exponents hold when data come from human players of mixed skill (the
  paper leaves multi-expert data aside, p. 12)?

## Related

- uses [[schulman2017proximal]]: PPO trains the Atari experts that generate the data.
- uses [[espeholt2018impala]]: IMPALA for the NetHack RL scaling study and its architecture.
- related [[baker2022video]]: the authors name Video PreTraining as a method that depends on cloning
  expert data well.
- related [[lee2022multigame]]: also finds higher Atari scores with larger offline models, many games
  at once on RL replay data; its multi-game BC rises with size too ([[lee2022multigame#C3]]).
- related [[reed2022generalist]]: normalised return also improves with model size at a fixed number of
  training tokens ([[reed2022generalist#C7]]).
- related [[zhang2020atarihead]]: attributes better behaviour-cloning scores on human Atari data to
  its scale and quality, without isolating either.
- related [[hester2018demonstrations]]: reports imitation far below its small human demonstration
  sets' best episodes; this paper asks how much of such a gap scale closes with far more expert data.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

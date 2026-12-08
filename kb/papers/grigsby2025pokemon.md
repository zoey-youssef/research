---
id: grigsby2025pokemon
title: "Human-Level Competitive Pokémon via Scalable Offline Reinforcement Learning with Transformers"
authors: [Jake Grigsby, Yuqi Xie, Justin Sasek, Steven Zheng, Yuke Zhu]
year: 2025
venue: RLC 2025 (Reinforcement Learning Journal)
url: https://arxiv.org/abs/2504.04395
arxiv: 2504.04395
doi:
pdf_sha256: d116150cb198b3a34d81e710001fc973365e08ef364ad365f4ca7298575a6d1d
tags: [pokemon, offline-rl, imitation-learning, self-play, transformer, imperfect-information]
area: offline-in-context-rl
area2:
status: read
read: 2026-12-08
---

# Human-Level Competitive Pokémon via Scalable Offline Reinforcement Learning with Transformers

## TL;DR

Metamon turns spectator replays into first-person data and trains search-free Transformer policies
(up to 200M) by BC, offline RL and self-play data for Gen 1-4 OverUsed singles. RL beats BC; the
best model reaches 64-77% GXE on the human ladder, and beats PokéLLMon (GPT-4o) at 92-99%.

## Problem

Strong Pokémon bots rely on heuristic tree search or online self-play; the decade of human
replays on Pokémon Showdown is recorded from a spectator's view, so it could not train an agent's
partially observed policy (Abstract, Sec. 1, p. 2). The paper asks how far a sequence model with
memory gets without search or a dynamics model.

## Method

### Setup

- Formats: Competitive Pokémon Singles, Generations 1-4, tiers OU, UU, NU and Ubers (16 rulesets),
  evaluated on OU. These generations have no team preview and long battles (Sec. 2, pp. 3-4,
  Sec. 5.5, p. 11). Doubles is not studied.
- Dataset: more than 475k reconstructed human battles back to 2014, two point-of-view trajectories
  each (about 950k, 38M timesteps), cutoff September 2024; 77.1% of demonstrations are unrated
  (Sec. 3, pp. 4-5, Fig. 3, p. 4). Reconstruction simulates each turn, infers never-revealed team
  details from usage statistics and similar replays, backfills them, and discards ambiguous
  trajectories (Sec. 3, p. 4, App. D, pp. 21-23).
- Observation: 87 words of semi-readable text plus 48 numbers per turn, showing only the opponent's
  active Pokémon; actions: 9 (4 moves, 5 switches); reward: damage, status and faint shaping plus
  100 for a win (Sec. 4, p. 6, Fig. 5, p. 7, App. E.1, p. 27).
- Hidden information: no explicit belief or search; the sequence model must infer the opponent's
  team and tendencies from the battle history. The opponent's policy is treated as part of the
  unknown transition, a Bayesian or meta-RL view (Sec. 4, pp. 5-6).
- Simultaneous moves: players mostly choose simultaneously (Sec. 2, p. 3); the policy outputs one
  action with no game-theoretic solving.
- LLMs are not part of the agent; one LLM agent is a baseline (Sec. 5.4, p. 10).

### Architecture and sizes

- A turn encoder Transformer with summary tokens, then a causal Transformer with actor and critic
  heads (Fig. 4, p. 6). Small 15M, Medium 50M, Large 200M; causal layers 3/6/9, width
  512/768/1280, context 200/200/128; 4 critics (Sec. 5, p. 7, Table 3, p. 28).
- Several discount heads trained in parallel; evaluations act with the one for γ = .999
  (Sec. 5.2, p. 8).
- Models: IL; offline RL with exponential or binary advantage-weighted actor losses, optionally
  with a Q-maximising term; SyntheticRL (SynRL) V0, V1, V1+SelfPlay, V1++ and V2, Large models
  with 2M to 5M trajectories including self-play data (Table 1, p. 6, Sec. 5.3, pp. 8-9, Table 4,
  p. 29).
- Inference: one forward pass per decision; no latency figure, but time limits are called a
  non-issue and a random delay was added to hide the speed (App. F.4, pp. 32-33).

### Objective

- Actor: weighted BC, -w(h,a) log π(a|h), minus λ E[Q(h,a)]; w is 1 (IL), exp(β A) clipped, or
  1[A > 0]; λ > 0 for the MaxQ variants (Eq. 2, Table 1, p. 6).
- Critic: one-step temporal-difference Q learning; SynRL-V2 predicts value by two-hot
  classification with 96 bins over [-110, 110] (Sec. 4, p. 6, Table 4, p. 29).

### Training and compute

- Learning rate 1e-4, TD loss coefficient 10, batch 32/40/48 sequences (96 for synthetic-data
  models), at least 1M gradient steps on one machine with 8 NVIDIA A5000 GPUs (Table 3, p. 28,
  Table 4, App. E.4, p. 29). Wall-clock time is not stated.
- Self-play data come from a local Showdown ladder of mixed checkpoints on a deliberately diverse
  team set, so the model cannot mistake it for human play (Sec. 5.3, pp. 8-9).

### Design choices

- Model-free sequence policy with memory instead of search or opponent prediction (Sec. 4,
  pp. 5-6); context length matters (C11).
- An RL loss that can fall back to BC, for a noisy mixed-skill dataset (Sec. 4, p. 6; C1, C2).
- Long planning horizon (C10).
- Only the opponent's active Pokémon in the observation, to avoid shift over the revealed team
  (Sec. 4, p. 6). Not ablated.
- Out-of-distribution self-play teams over realistic ones (C7).
- Better labels for unrevealed actions (C12).

## Assumptions

- A1: The game is Pokémon singles of Generations 1-4 without team preview (Sec. 2, pp. 3-4).
- A2: A large set of human battle replays exists for the formats (Sec. 3, pp. 4-5).
- A3: The spread of teams and playstyles in historical data is close enough to the current one; the
  paper calls this false but possibly close enough (Sec. 4, p. 5).
- A4: Usage statistics and similar replays can fill in unrevealed team details (Sec. 3, p. 4).
- A5: The policy sees the whole battle history, up to its context length (Sec. 4, p. 6).
- A6: Ladder statistics against matchmade humans between December 2024 and March 2025 measure
  strength (Sec. 5.5, pp. 10-11).

## Claims

- C1: Offline RL updates significantly outperform pure BC Transformers against the best BC-RNN, with
  little difference between the RL variants; model size tracks performance more clearly for BC than
  for RL [A1, A2, A3, A5] (Sec. 5.2, p. 8, Fig. 29, p. 32).
- C2: Head-to-head against Large-IL on the Replay Team Set (500 battles per generation, best
  checkpoint), the bars averaged over Gens 1-4, read off the chart, are about 47-54% for IL, 61-68%
  for replay-data RL and 75-87% for synthetic-data RL, the top being SynRL-V2 [A1, A2, A3] (Fig. 9,
  p. 9).
- C3: In Gen 1 OU self-play on replay teams (500 battles), SynRL-V2 beats Large-IL 88%, Large-RL
  88%, SynRL-V1 72%, V1+SelfPlay 61% and V1++ 64% [A1, A3] (Fig. 10, p. 9).
- C4: Against the Foul Play search engine on the Replay Team Set (300 battles per generation),
  SynRL-V2 outperforms the best version of the bot in Gens 1 and 2 and draws it in Gens 3 and 4 [A1,
  A2, A3] (Fig. 11a, Sec. 5.4, pp. 9-10).
- C5: Against PokéLLMon with a GPT-4o backend and custom Gen 1-4 prompts on the Competitive Team Set
  (75 battles per generation), wins-losses in Gens 1/2/3/4 are 61-14, 44-31, 46-29, 49-26 for
  Small-RL (15M) and 74-1, 72-3, 69-6, 70-5 for SynRL-V2 [A1, A2, A3] (Fig. 11b, p. 10).
- C6: On the public ladder (4-8 day periods) GXE in Gens 1/2/3/4 is: SynRL-V2 77/68/64/66, Large-RL
  58/53/42/41, Large-IL 47/42/35/38, with the PokéEnv heuristic 27/none/22/32; Large-RL's 41-58% is
  called an intermediate player; values are those at each agent's final battle, Gen 1 for V1++ and
  V2 is deflated by a tournament, and the heuristic was run over fewer battles [A1, A2, A3, A6]
  (Fig. 12, Sec. 5.5, pp. 10-11, Sec. 1, p. 2, App. C, p. 20, footnote 4, p. 11).
- C7: Fine-tuning on realistic self-play gives a model that beats SynRL-V1 (63.6/59.6/61.4/59% in
  Gens 1-4 at 1.2M steps, 500 games) but improves inconsistently against humans (ladder GXE
  70/63/58/53 against V1's 74/63/51/62); replays show it believes it is playing SynRL-V1. The
  control, V1 continued to 1.2M steps on its original data, scores 50/53.8/48.4/48.2%
  [A1, A3, A6] (Sec. 5.3, p. 9, Table 5, p. 32, Fig. 12, p. 10).
- C8: SynRL-V2 is estimated at the 95.8th, 90.9th, 90.1st and 88.7th percentile of known active
  players in Gens 1-4; the paper calls this the top decile across generations and says the best
  agents climb into the top 10%. The population is usernames from Feb-Mar 2025 replays with a
  Glicko-1 deviation of at most 100: 2,661, 1,227, 8,944 and 5,170 players in Gens 1-4
  [A1, A2, A3, A6] (Sec. 5.5, p. 10, Fig. 14, p. 11, Abstract).
- C9: SynRL-V1 and V2 reached peak global rankings #46 and #31 in Gen 1 OU, V2 was twice in the top
  300 in Gen 3 OU, all RL models are inside the top 500 in Gen 2 OU, and the authors know of no
  earlier AI reaching SynRL-V2's ratings in these tiers [A1, A6] (Sec. 5.5, p. 11).
- C10: Acting with longer-horizon value heads wins more: a 50M RL model against BC-RNN rises from
  about 32-50% at γ = .1 to 52-67% at γ = .999 (read off; competitive teams, 1M steps), with .99
  and .999 close in Gen 2 [A1, A3, A5] (Fig. 8, Sec. 5.2, p. 8).
- C11: Memory matters: SynRL-V1 limited in context wins about 12% at 4 steps, 42% at 32 and 49% at
  64 against itself with full battle recall (read off) [A1, A5] (Fig. 13, p. 11).
- C12: Filling unrevealed action labels with a more accurate model lifts the 15M IL model's
  heuristic score from 65 to 76 and its win rate against BC-RNN from 48% to 62%, above Large-IL,
  while they find no evidence that the new labels impact the RL policies [A1, A2] (Fig. 20, App.
  D.1, p. 23).
- C13: The agents sometimes make nonsensical decisions in long battles, particularly against rare
  teams or uncommon strategies [A1, A3] (Sec. 5.5, p. 11).
- C14: PP-stall losses are the final policies' most noticeable flaw and the leading cause of invalid
  actions (PP counts are left out of the observation), though SynRL-V2 does demonstrate some ability
  to play around PP limits [A1] (App. E.2, p. 27).
- C15: There is some qualitative evidence of models exploiting the shaped reward terms, for example
  clinging on in clearly lost positions with recovery moves [] (App. E.1, p. 27).
- C16: RL policies on average pick a valid action 97-99% of the time against heuristics and 95-98%
  against humans, without action masking [A1] (footnote 5, p. 23).
- C17: Masking invalid actions at test time, added after the experiments, made little difference
  [A1] (App. D.1, p. 23).
- C18: A long-horizon critic is calibrated well enough to identify lost positions during ladder play
  (one 24-hour sample of the Large-RL model, 76 wins and 71 losses) [A1] (Fig. 31, App. F.4,
  p. 33).
- C19: The PokéLLMon LLM agent is uncompetitive over the long horizons of Gens 1-4, where its weak
  long-term planning shows more than in the random battles of its own paper [A1] (Sec. 1, p. 2,
  Sec. 5.4, p. 10).
- C20: A raw ladder win rate near 50% is expected in modern generations through matchmaking unless a
  player is well below human level, so win rates without Glicko-1 or GXE do not control for it
  [] (App. A.3, p. 19).
- C21: A heuristic that does comparatively better in modern random battles (GXE 39.7-41.2) is far
  weaker in early-generation OU against humans (21.8-31.6), and players recognised it as a bot
  [A6] (Fig. 17, App. C, pp. 20-21, Sec. 2, p. 4).
- C22: Heuristic-opponent scores decline from OU to the NU tier, which has far fewer replays
  [A1, A2] (Fig. 7, Sec. 5.1, p. 8).
- C23: Spectator replays can be reconstructed into each player's first-person view: the pipeline
  gave more than 475k human battles (about 950k trajectories, 38M timesteps) usable to train
  policies that are deployed on the live server [A2, A4] (Sec. 3, pp. 4-5, Abstract).

## Implementation notes

- Invalid actions are replaced by a random valid one (source: App. E.3, p. 28).
- Missing actions are masked in the BC-RNNs and filled by a BC model in the Transformers; the last
  three RL models use the better labels (source: App. D.1, p. 23).
- Team sets for evaluation: Variety (1k diverse teams per format), Replay (inferred from top
  players) and Competitive (10-20 forum sample teams) (source: Sec. 5, p. 7).
- The default checkpoint is 40 (1M steps); V1+SelfPlay and V2 use 48 (source: App. E.4, pp. 29-30).
- Exponential weights use β = .5, clipped to [1e-5, 50] (source: Table 4, p. 29).
- Code, checkpoints and datasets: https://github.com/UT-Austin-RPL/metamon, not read and no data
  downloaded; check docs/data-sources.md before using any replays (source: Sec. 6, p. 11).

## Limitations / open questions

- Reconstructed trajectories can misstate what the human knew, since unrevealed team details are
  sampled from statistics (App. D.1, p. 22).
- Ratings are noisy; Gen 1 numbers for V1++ and V2 are deflated by a tournament that brought top
  players onto new accounts. V2 stood at 79.9% GXE after more than 100 battles before declining;
  the figures give the final values (Sec. 5.5, p. 11, footnote 4).
- The percentile estimate comes from reconstructed usernames, and players often use several
  (Sec. 5.5, pp. 10-11).
- The 88.7th percentile in Gen 4 is just outside the top decile the text states (C8)
  (Fig. 14, p. 11).
- The text gives at least 400 ladder battles per evaluation, but several rows of the win-loss table
  total fewer over the four tiers (Small IL 378, SynRL-V0 389, V1++ 386)
  (Sec. 5.5, p. 10, Table 7, p. 34).
- Large-IL, which appears in the ladder figures, has no row in the win-loss table; and a footnote
  says SynRL-V2 played 613 human battles, while its row totals 603, 243 of them in Gen 1
  (footnote 4, p. 11, Table 7, p. 34).
- The introduction gives win rates of 64-80% for the agents trained with self-play data; the final
  GXE of SynRL-V2 is 64-77%. The 80% appears to match footnote 4's Gen 1 GXE of 79.9% before the
  tournament deflation; the figures report the final value (reader's reading, Sec. 1, p. 2,
  Fig. 12, p. 10, footnote 4, p. 11).
- Model-free training against a mixed population has no guarantee of reaching an equilibrium
  (App. B, p. 20).
- Open question: usernames are visible, so humans could adapt to a given model over repeat games
  (App. F.4, p. 32); how much that moved the ratings is unknown.

## Related

- uses [[grigsby2024amago]]: the AMAGO implementation and its multi-horizon actor-critic are the
  training code (Sec. 4, p. 6).
- related [[hu2024pokellmon]]: runs PokéLLMon with GPT-4o as a baseline (C5), and notes its 49%
  ladder win rate ([[hu2024pokellmon#C7]]) comes without GXE or Glicko-1 (App. A.3, p. 19).
- related [[karten2025pokechamp]]: concurrent LLM-plus-search work on Gen 8 and Gen 9; its search
  would need non-trivial changes for early generations (App. A.3, p. 19).
- related [[mediratta2024generalization]]: compares offline RL with BC on test performance, there on
  unseen Procgen levels, with BC ahead ([[mediratta2024generalization#C1]]), here on one game
  with human data, with RL ahead.
- related [[kumar2022prefer]]: theory and tests of when offline RL should beat BC, including noisy
  suboptimal data with long horizons.
- related [[chen2021decision]]: another sequence model for offline RL, conditioned on return rather
  than trained with an actor-critic.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

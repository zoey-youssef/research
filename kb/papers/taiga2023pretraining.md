---
id: taiga2023pretraining
title: Investigating multi-task pretraining and generalization in reinforcement learning
authors: [Adrien Ali Taïga, Rishabh Agarwal, Jesse Farebrother, Aaron Courville, Marc G. Bellemare]
year: 2023
venue: ICLR 2023 conference
url: https://openreview.net/forum?id=sSt9fROSZRO
arxiv:
doi:
pdf_sha256: 29e06659550c9a6355c86d0d706f2c30ec71f0d0ff431e9bf98269d6b852a999
tags: [multi-task-rl, pretraining, fine-tuning, atari-variants, impala, resnet, transfer]
area: generalization
area2: game-agents
status: read
read: 2026-12-21
---

# Investigating multi-task pretraining and generalization in reinforcement learning

<!-- Read: the 23-page PDF the user supplied (ICLR 2023 camera-ready; header "Published as a
conference paper at ICLR 2023"). There is no arXiv version; OpenReview forum sSt9fROSZRO
(ICLR 2023 poster per OpenReview's API) is the venue source. -->

## TL;DR

Pretrains one IMPALA agent on many variants of one Atari game, then tests zero-shot and after 200M
frames of fine-tuning on 3 unseen variants (4 games). Pretraining helps most on Asteroids and Space
Invaders; ResNets beat IMPALA's CNN only after pretraining, shown on those two games.

## Problem

Multi-task RL agents are often worse than single-task ones (negative interference), and a DQN
pretrained on one game variant transferred poorly to its other variants (Sec. 1, p. 2). The paper
revisits this with IMPALA, bigger networks and pretraining on many variants of the same game,
which limits interference, to ask when RL generalises to unseen variants (Sec. 1, p. 2).

## Method

### Setup

- Games: Space Invaders (32 variants), Asteroids (66), Breakout (24), Bank Heist (32), each
  variant a "mode and difficulty" of the same ALE game. Each game's variants are split into a
  train set and a test set of 3 unseen variants (random split, except Space Invaders, which reuses
  Farebrother et al. 2018's test set) (Sec. 3, p. 4, App. B.2, p. 16).
- ALE protocol of Machado et al. 2018: sticky actions 0.25, no life-loss signal, full 18-action
  set, default Atari preprocessing (Sec. 3, p. 4, Table 1, p. 16).
- Pretraining: 15B frames by default, split among actors so each variant gets at least 200M
  frames; the agent is not told the mode or difficulty (Sec. 3, p. 4).
- Evaluation: zero-shot on the 3 test variants, and fine-tuning for 200M frames on them with
  10 seeds (Sec. 3, p. 4). Score is IMPALA-normalised: 1 is an IMPALA agent trained 200M frames
  (from scratch), 0 a random agent; aggregate is the interquartile mean (IQM) over the test
  variants' runs with 90% stratified bootstrap CIs (Sec. 3, p. 4).
- Pretraining subsets are nested (each a superset of the smaller ones) to limit the effect of any
  one variant (Sec. 4.1, p. 5, App. B.3, p. 17).

### Architecture and sizes

- IMPALA (V-trace actor-critic) with one policy and value network shared by all variants, not a
  head per task (Sec. 3, p. 4). The default network has 15 layers and under 2M parameters
  (Sec. 4.2, p. 8).
- ResNet-18, -34, -50, -101: 11.4M, 21.5M, 23.9M and 42.8M parameters; IMPALA x2 and x4 (wider):
  2.4M and 5.5M (Sec. 4.2, p. 8, Sec. 4.3, p. 9).

### Objective

- IMPALA's V-trace actor-critic loss, original hyperparameters kept, with Adam (3e-4) instead of
  RMSProp; baseline loss 0.5, entropy 0.01, discount 0.99, unroll 19, batch 128 (App. B.1, p. 15,
  Table 1, p. 16).

### Training and compute

- Pretraining on 32 TPU v3 cores with 6400 actors; fine-tuning on 8 TPU v2 cores with 900 actors
  (App. B.1, p. 15). No hyperparameter tuning (App. B.1, p. 15).

### Design choices

- Pretrain on variants of one game, not many games, to reduce interference: C1, C2 (Sec. 1, p. 2).
- No mode or difficulty id in the observation, since it could hurt generalisation (Sec. 3, p. 4).
- Fine-tune for 200M frames rather than the usual 10M, to see whether the pretraining benefit
  lasts: C2 (Sec. 3, p. 4).
- Larger networks, to test whether capacity helps in the multi-task regime: C5, C6 (Sec. 4.2, p. 8).

## Assumptions

- A1: The tasks are variants of one Atari 2600 game (same dynamics largely, discrete modifications to
  layout, objects or controls); transfer is within a game, never across games (Sec. 1, p. 2,
  Sec. 3, p. 4).
- A2: Each game has only 3 test variants, and pretraining subsets are one random nested sequence
  per game; the number of pretraining runs per setting is not stated, and the 10 seeds are
  fine-tuning runs, so the CIs may not cover pretraining variance (reader's inference, Sec. 3,
  p. 4, Sec. 4.1, p. 5, App. B.3, p. 17).
- A3: Pretraining uses billions of frames (15B by default, 850M to 7.5B in the data ablation) on 32
  TPU v3 cores with 6400 actors (Sec. 3, p. 4, App. B.1, p. 15, App. C.1, p. 18).
- A4: A single policy and value network is shared by all variants, with no task identity in the
  observation, under sticky actions (Sec. 3, p. 4).
- A5: Scores are normalised by an IMPALA agent trained from scratch for 200M frames, 0 being a
  random agent (Sec. 3, p. 4).
- A6: The network-size results use only Asteroids and Space Invaders, because pretraining ResNets is
  costly (Sec. 4.2, p. 8).
- A7: The RL algorithm is IMPALA, an off-policy actor-critic with V-trace, with Adam instead of
  RMSProp, not PPO (Sec. 3, p. 4, App. B.1, p. 15).
- A8: Unless stated (C5, C6), the network is the 15-layer IMPALA CNN with under 2M parameters
  (Sec. 4.2, p. 8).

## Claims

- C1: Zero-shot, pretrained policies are far above an untrained agent on all four games (Fig. 2,
  orange; 0 modes is about 0%). They are above the from-scratch 200M-frame IMPALA (100%) on
  Asteroids (about 260% at 4 modes, 315% at 16, 195% at 63) and Space Invaders (about 500% at 4
  modes, 240% at 8, 525% at 29), and about level on Bank Heist (about 88-107%) and Breakout (about
  113%, 68%, 120% at 11, 16, 21 modes), all read off. The paper's wording is "highly beneficial on
  all games", with the baseline comparison made for Asteroids and Space Invaders only. Space Invaders
  pretrained on 1 mode is near random zero-shot; Asteroids at 1 mode already starts fine-tuning at
  about 240%, like 63 modes [A1, A2, A3, A4, A5, A7, A8] (Fig. 2, p. 5, Fig. 4, p. 7, Sec. 4.1.1,
  p. 5).
- C2: After 200M fine-tuning frames, pretrained agents beat a from-scratch IMPALA on Asteroids (about
  300% against 100%, about equal for 1, 2, 4, 16 and 63 modes) and Space Invaders (3x to 6x
  higher, but the plotted values vary between figures, see Limitations). On Breakout and Bank
  Heist they match it (about 91-110% on Bank Heist, about 100% on Breakout, against 100%), so
  there is no final-score gain, but they learn much faster early [A1, A2, A3, A4, A5, A7, A8]
  (Fig. 3, p. 6, Fig. 4, p. 7, Fig. 5, p. 8, Sec. 4.1.2, p. 7).
- C3: On Breakout and Bank Heist the zero-shot pretrained agent is already about at the level of a
  from-scratch IMPALA after 200M frames, with no fine-tuning: about 88-107% on Bank Heist (4 to
  29 modes) and 68-120% on Breakout, where it is not monotone in modes (about 113%, 68%, 120% at
  11, 16, 21), read off [A1, A2, A3, A4, A5, A7, A8] (Fig. 2, p. 5, Fig. 4, p. 7).
- C4: The paper claims that, for a fixed pretraining budget, agents trained on more variants
  generalise better (Abstract, p. 1). The plots support it weakly: Asteroids zero-shot peaks at
  16 modes and falls at 63 (about 315% to 195%), Asteroids fine-tuned scores are about equal from 1 mode
  up, Space Invaders is non-monotone (Fig. 2, Fig. 5), and Bank Heist and Breakout are flat
  [A1, A2, A3, A4, A5, A7, A8] (Abstract, p. 1, Fig. 2, p. 5, Fig. 5, p. 8).
- C5: More pretraining data helps and there is no sign of the overfitting seen with DQN: fine-tuning
  scores on unseen variants improve with checkpoints at 850M to 15B pretraining frames, for
  Asteroids and Space Invaders (nested-mode runs, 4 to 63 or 29 modes); Space Invaders with 4
  and 15 modes dips slightly from 7.5B to 15B (read off). The DQN overfitting concerned zero-shot
  performance, this test is on fine-tuned scores [A1, A2, A3, A4, A5, A7, A8] (Fig. 7, p. 18,
  App. C.1, p. 18).
- C6: Without pretraining, ResNets are worse than IMPALA's CNN on Asteroids and Space Invaders, and
  the paper says performance falls as capacity grows (Fig. 5, p. 8; in Fig. 5 the Space Invaders
  0-mode line is nearly flat). With pretraining, ResNet-18 reaches about 3.1x IMPALA's CNN on
  Asteroids (63 modes) and 4.3x on Space Invaders (29 modes), but only about 1.9x and 1.7x at 4
  modes (read off); the paper states "3-4x" and that most of the gain is at ResNet-18 [A1, A2,
  A3, A4, A5, A6, A7] (Fig. 5, Sec. 4.2, p. 8).
- C7: In separate single-game runs without pretraining over 5 seeds (Fig. 8: Qbert, Seaquest,
  Asterix, Ms Pacman, not test variants), only Asterix and Ms Pacman show every ResNet well below
  IMPALA's CNN at 200M frames; the paper states deeper networks "perform worse", but on Qbert
  ResNet-50 (about 15,300) and ResNet-34 (about 13,300) end above IMPALA (about 12,000), and
  on Seaquest ResNet-34 and ResNet-101 end above ResNet-18 [A7, A8] (Fig. 8, App. C.2, p. 19).
- C8: Wider IMPALA (x2, x4) improves returns with and without pretraining, but fine-tuned pretrained
  ResNet-18 scores almost twice as much on Asteroids and about 1770% against 1050% for x4 on
  Space Invaders (read off). When pretraining on 29 Space Invaders variants the small IMPALA CNN
  focuses on one variant (m0d0) and underperforms the rest [A1, A2, A3, A4, A5, A6, A7] (Fig. 6,
  Sec. 4.3, p. 9, Fig. 9, p. 20, Fig. 10, App. C.3, p. 21).

## Implementation notes

- Fine-tuning initialises both the policy and the value network from the pretrained model, and
  continues with an IMPALA agent (source: Sec. 3, p. 4).
- Variant ids are mXdY; test sets are listed per game, nested pretraining subsets in App. B.3
  (source: App. B.2, p. 16; App. B.3, p. 17).
- 200M-frame fine-tuning over 10 seeds; pretraining seeds not stated (source: Sec. 3, p. 4).
- Actors on the pretraining job are split across variants so each gets at least 200M frames
  (source: Sec. 3, p. 4).
- Pretrained models are announced as to-be-released ("would open-source"); no URL is given
  (source: Sec. 5, p. 9).

## Limitations / open questions

- Stated: results are from four games and 3 test variants each, within one game; the paper calls for
  more data and bigger networks but says much remains to be done (Sec. 5, p. 9).
- Stated: ResNet runs are limited to Asteroids and Space Invaders for cost (Sec. 4.2, p. 8).
- Reader: the Fig. 2 caption says more modes "consistently" improve zero-shot and fine-tuning "for
  most games"; per C4, that holds weakly. Asteroids zero-shot peaks at 16 modes (about 315%) and
  falls to about 195% at 63, which a reader of the other three games would miss.
- Reader: the Fig. 3 caption says pretrained policies "significantly outperform" the baseline "on all
  games except Breakout", but the plot has Bank Heist at about 91%, 110%, 110%, 88%, 105% against
  100% (p. 6); C2 follows the plot.
- Reader: figures disagree for Space Invaders, IMPALA CNN, 15B pretraining and 200M fine-tuning: 29
  modes about 620% (Fig. 2), 475% (Fig. 4), 440% (Fig. 5), 340% (Fig. 7); 4 modes about 610% (Fig. 2),
  890% (Fig. 5), 380% (Fig. 7); 29 modes before fine-tuning about 525% (Fig. 2) against 110% at the
  first point of Fig. 4. No explanation was found in the paper; C2's "3x to 6x", C4 and C5 sit inside
  this spread.
- Reader: the high Space Invaders IQM comes mostly from one of the 3 test variants (about 2000%, the
  others about 350% and 150%, Fig. 3, p. 6). The near-0 crosses on Bank Heist are at 8 and 15
  modes only, not the baseline.
- Reader: the ResNet comparison pretrains with IMPALA's loss on much more data than the from-scratch
  runs (15B vs 200M frames), so the pretrained gain is partly a data-size effect.
- Reader: the paper has no comparison with pretraining on other games, so interference is argued, not
  measured. The 1-mode pretraining runs are single-variant agents at the same 15B budget (Figs. 4-5).
- Reader: the paper's pretrained models are not shown to transfer to pixels of a different game;
  A1 bounds the claims. The text gives 66 Asteroids variants (p. 4) and "63 flavours" (p. 16, the
  training set).

## Related

- related [[farebrother2020generalization]]: the DQN pretrained on one variant that transferred poorly to its variants (the paper's "Farebrother et al. 2018"; Space Invaders test set reused); this paper revisits with IMPALA, many variants, ResNets.
- related [[espeholt2018impala]]: the algorithm used; its single deep agent on all 57 Atari games is the multi-task setting this paper restricts to variants of one game.
- related [[machado2018revisiting]]: the ALE protocol and the modes and difficulties this paper uses.
- related (our setting, untested): our harness trains PPO per game and studies distilling and fine-tuning across games and looks (`lib/gthrl`, `docs/style-pairs.md`). This paper uses IMPALA on 4 Atari games' own variants, 200M-frame fine-tuning and 15B pretraining frames; none of C1-C8 is tested with PPO, a per-game head, other games or our budgets. The nearest to ours are C2 and C5 (a pretrained init lasts through 200M frames) and C6 (capacity pays only with pretraining, on two games).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

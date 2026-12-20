---
id: campese2026multimodal
title: "From Offline Trajectories to Online Adaptation: A Multimodal JEPA Pretraining Study on Pokemon Red"
authors: [Stefano Campese, Alessandro Moschitti]
year: 2026
venue: ICML 2026 Workshop on Decision-Making from Offline Datasets to Online Adaptation
url: https://arxiv.org/abs/2612.24160
arxiv: 2612.24160
doi:
pdf_sha256: fbdce7f9e763b1d3e8a09cb41b22cf2fb609dd1f1aafb5421d13990283bcaf7e
tags: [jepa, pokemon-red, frozen-encoder, ppo, multimodal, ram-state, preprint]
area: representation-learning
area2: game-agents
status: read
read: 2026-12-20
---

# From Offline Trajectories to Online Adaptation: A Multimodal JEPA Pretraining Study on Pokemon Red

<!-- Read from arXiv v1 (15 Dec 2026), 10 PDF pages (6 of body and references, 4 of appendix). An
arXiv preprint: the arXiv comment says it was accepted at the workshop named in the venue (full
name: "...Decision-Making from Offline Datasets to Online Adaptation: Black-Box Optimization to
Reinforcement Learning"); no proceedings were found, so treat it as a non-archival workshop paper. Code and the 48-state OOD suite: github.com/sirCamp/jepa-pokemon-red. -->

## TL;DR

Pretrains a JEPA encoder on 5M Pokemon Red frames (pixels plus a 423-dim RAM vector), then trains PPO
on it. Frozen, it beats fine-tuned and generic encoders on 48 unseen start states (3 seeds); with
DINOv3 init its mean reward is comparable to DreamerV3's (n = 3, CIs overlap). Preprint, one game.

## Problem

Pokemon Red is a long-horizon, partially observable game: episodes span thousands of frames,
reward is sparse and hand-coded, and key state (party HP, event flags, items) is in RAM, not on
screen (Sec. 1, p. 1). End-to-end world-model RL (DreamerV3) is costly and varies a lot across
seeds. The paper separates representation learning from the online learner and asks (Q1) which
self-supervised objective transfers, and whether pixels plus symbolic state help, (Q2) how the
data-collection policy shapes the representation, (Q3) whether to freeze or fine-tune the encoder
(Sec. 1, p. 1).

## Method

### Setup

- Environment: the original Pokemon Red ROM in PyBoy. Observations are the 144x160x3 framebuffer
  and a 423-dim vector parsed from known WRAM addresses (party, position, badges, event flags, bag,
  battle state; Table 4, p. 7). Actions: 7 discrete (d-pad, A, B, START; SELECT masked)
  (Sec. 3, p. 2).
- Pretraining data: 5M frames from 32 hand-made start save-states, rolled out by a biased-random
  behaviour policy ("multistate" data) (Sec. 3, pp. 2-3).
- Downstream: PPO for 5M env steps, start states sampled from the same 32 saves. Evaluation: 11
  in-distribution states and 48 held-out OOD states (never seen in training, spread over game
  progression, human-reached and checked); T = 2048 steps per state, 3 seeds (42, 43, 44)
  (Sec. 3, p. 3).
- Reward for PPO and DreamerV3: 4.0 per newly set event-flag bit, 5.0 per gym badge, 0.01 for the
  first visit of each (map, x, y) tile in an episode (App. J, pp. 9-10).

### Architecture and sizes

- Vision: ViT with 16x16 patches, output 384-d; optionally initialised from DINOv3 ViT-S
  (LVD-1689M). RAM: 3-layer GELU MLP 423 -> 256 -> 256 -> 128. Fusion: concatenate and a linear
  map to a 512-d latent z (Sec. 3, pp. 2-3).
- PPO heads: policy pi(a|z) = softmax(W2 tanh(W1 z)) with W1 in R^{256x512}, W2 in R^{7x256}, and a
  matching value head; heads are always trained, the encoder is frozen or fine-tuned (Sec. 3, p. 3).
- Baselines: JEPA from scratch (frozen), JEPA with DINO init (frozen), raw frozen DINOv3, random-init
  encoder, JEPA fine-tuned end to end during PPO, and the r2dreamer DreamerV3 at its default 64x64
  resolution (Sec. 3, p. 3).

### Objective

- JEPA pretraining is the sum of three losses, with no pixel reconstruction: inverse dynamics
  (predict the action from (z_t, z_t+1)), a sigma-regularisation term against embedding collapse,
  and a latent-prediction loss from a small action-conditioned predictor, g(z_t, a_t) ~ z_t+1.
  Loss weights are not given (Sec. 3, p. 3).

### Training and compute

- JEPA pretraining: about 4 h on 8x RTX 5090 (about 32 GPU-h). PPO about 6 h on one RTX 5090;
  DreamerV3 about 24 h on the same GPU, so frozen-encoder PPO is about 4x cheaper downstream, and
  the pretraining cost is amortised after about 2 downstream tasks (App. I, p. 9).

### Design choices

- Parsed RAM features rather than raw RAM bytes: dense, cheap and stable across the three regional
  cartridge revisions (Sec. 3, p. 2).
- Freeze the encoder during PPO (C1, C3, C4).
- Initialise the visual ViT from DINOv3 (C2).
- Pretrain on diverse start states under a random policy rather than on expert play (C6).

## Assumptions

- A1: The environment is Pokemon Red only, with a three-term shaped reward (events, badges, new
  tiles), 7 discrete actions and T = 2048 steps per evaluation state (Sec. 3, p. 3, App. J, p. 9).
- A2: The agent sees both the screen and a hand-parsed 423-dim RAM vector; the RAM encodes party,
  flags and items that pixels miss (Sec. 3, p. 2, Table 4, p. 7).
- A3: The OOD set is 48 start states never seen in pretraining or PPO, reached by a human player
  (Sec. 3, p. 3).
- A4: Three seeds per condition, so cross-seed spread and the small differences are uncertain
  (Sec. 4.2, p. 3, App. F, p. 8).
- A5: Frozen features come from a pretrained encoder with a trainable policy and value MLP on top
  and PPO as the online learner; results are not shown for other learners (Sec. 3, p. 3).
- A6: DreamerV3 runs at 64x64 resolution while JEPA agents use 144x160; this favours JEPA if
  anything, as the paper reads it (App. F, p. 8).
- A7: Per Sec. 3 the default pretraining data is 5M frames from 32 start states under a biased-random
  policy ("multistate"), but Table 1's scratch row (1.63 reward, 23.7 coordinates) equals Table 3's
  "Multistate + Puffer" row, not its "Multistate-only" row (2.48, 18.1), so which data each Table 1
  JEPA row (the DINO-init one included) was pretrained on is uncertain (reader's inference, Sec. 3,
  pp. 2-3, Table 1, p. 3, Table 3, p. 4).
- A8: The fine-tuned arm uses a recipe the paper doesn't state: no encoder learning rate, schedule or
  PPO hyperparameters are given, an encoder learning rate equal to the heads' is not ruled out, and
  no layer-wise learning rate or partial freeze was tried (Sec. 3, p. 3, Sec. 4.3, p. 4).
- A9: The expert data comes from a released PufferLib checkpoint whose observation format could not
  be reproduced, and the authors suspect an environment-format mismatch in their rollouts (App. D,
  p. 8, App. C, p. 7).

## Claims

- C1: On the 48 OOD states, frozen multimodal JEPA beats every other frozen encoder: mean OOD
  reward 4.48 (DINO-init) and 1.63 (from scratch), against raw DINOv3 0.81 and random init 0.42
  (3 seeds, T = 2048) [A1, A2, A3, A4, A7] (Table 1, p. 3).
- C2: JEPA initialised from DINOv3 and frozen reaches OOD reward 4.48 +- 0.15, comparable in mean to
  end-to-end DreamerV3's 4.19 +- 0.80 (confidence intervals overlap, the paper calls it a
  reproducibility result, not parity); cross-seed std is about 5x smaller [A1, A2, A3, A4, A6, A7]
  (Table 1, Sec. 4.2, p. 3, Table 5, p. 7).
- C3: Fine-tuning the pretrained JEPA encoder during PPO collapses OOD reward to 0.21 +- 0.00,
  below random init (0.42), and below frozen JEPA (4.48 DINO-init, 1.63 scratch) [A1, A2, A3, A4, A5, A7, A8]
  (Table 1, p. 3).
- C4: Fine-tuning damages the representation (linear probes on features, held-out slice): event
  count MSE rises 3.7x (24.3 to 89.3), party-HP MSE rises from 0.041 to 0.069 (+68%), map-id
  accuracy falls from 0.913 to 0.856; battle state and badge count change little. The frozen-PPO
  encoder is bit-identical to the pretrained one, as a sanity check (but the table's frozen-PPO map-id accuracy is 0.919 against 0.913, see
  Limitations) [A1, A2, A5, A8] (Table 2, Sec. 4.3, p. 4).
- C5: The fine-tuned collapse is consistent across seeds (std 0.002 on OOD reward), which the paper
  reads as structural rather than seed noise; it notes probes cannot rule out the policy and value
  heads contributing [A1, A4, A5, A8] (Sec. 4.3, p. 4, Table 5, p. 7).
- C6: Pretraining on diverse random-policy "multistate" data gives higher OOD reward (2.48) than
  expert PufferLib-policy data (1.82) or the mixture (1.63), with the same 5M frames and start
  states, and adding expert data degrades the representation, on reward only: the mixture has the most OOD
  coverage (23.7 unique tiles against 18.1 for multistate-only), Table 3 reports no spread, and 1.82
  against 1.63 is well inside Table 1's scratch seed std (0.37); the Puffer rows are confounded by an
  unreproducible observation format [A1, A3, A4, A9] (Table 3, Sec. 4.4, p. 4, App. D,
  pp. 7-8).
- C7: In the authors' environment the released Puffer checkpoint's rollouts cover little of the game:
  from the canonical start they visit 91 unique tiles in 50K frames (324 for the random policy),
  never enter battle and put 63% of actions on one direction (left). The paper calls this "not the
  behavior expected of a trained Pokemon Red policy" and attributes it to a likely observation-format
  mismatch, not to expert play [A1, A9] (Table 6, p. 8, App. D, p. 8, App. C, p. 7).
- C8: Frozen-encoder DINO-init JEPA explores less than DreamerV3 and frozen scratch JEPA: 10.6 unique
  tiles per episode against 22.3 (DreamerV3) and 23.7 (JEPA scratch) [A1, A4, A7] (Table 1, p. 3).
- C9: JEPA scratch has a large ID-to-OOD gap: 7.79 +- 1.65 ID against 1.63 +- 0.37 OOD (4.78x drop),
  DreamerV3 8.58 +- 2.32 against 4.19 +- 0.80 (2.05x); the paper says this gap motivates DINO init
  and leaves the DINO-init ID numbers to follow-up [A1, A3, A4, A7] (App. E, p. 8).
- C10: Frozen-encoder PPO costs about 4x less downstream compute than DreamerV3 (6 h against 24 h on
  one RTX 5090), plus a one-off 32 GPU-h pretraining [A1, A5] (App. I, p. 9).

## Implementation notes

- RAM features: the 423-d layout and normalisations are in Table 4: 320 event-flag bits from the 40
  bytes at 0xD747 onward, 8 badge bits, party (6 slots) species/HP ratio/level/status/4 moves,
  position, map id, direction, money, 20 bag slots (source: Table 4, p. 7).
- Warm start: DINOv3 ViT-S weights for the visual tower (source: Sec. 3, p. 3).
- Step definition: one button press plus 24 emulator ticks (source: Sec. 3, p. 3).
- PPO hyperparameters, the JEPA loss weights, the predictor architecture, optimiser and the pretraining
  schedule are not stated in the paper (source: assumption).
- DreamerV3 is the r2dreamer reimplementation with default settings, same shaped reward (source:
  Sec. 3, pp. 2-3, App. J, p. 10).
- For released RL checkpoints the paper recommends publishing the observation dtype and byte layout,
  an env-config hash or commit pin, and one canonical (state, action, reward) rollout (source:
  App. D, p. 8).

## Limitations / open questions

- Admitted: one environment; DreamerV3 run at 64x64 against 144x160 for JEPA; reward is sparse on
  badges and small on exploration, and DreamerV3 also learns a reward predictor; three seeds
  (App. F, p. 8).
- Admitted: the Puffer data comes from a public checkpoint whose observation format could not be
  reproduced (the closest reconstruction misses by 1,664 bytes), so the Puffer-only and mixed rows
  of Table 3 may reflect an environment mismatch, not expert-policy data (App. D, pp. 7-8).
- Admitted: probes cannot rule out the policy and value heads contributing to the collapse;
  partial-freeze ablations are left out (Sec. 4.3, p. 4). The mean-parity with DreamerV3 is stated
  as a reproducibility result since n = 3 is too small to rule out a difference (Sec. 4.2, p. 3).
- Reader's note: Table 1's "JEPA frozen (scratch)" row equals Table 3's "Multistate + Puffer" row, not
  "Multistate-only", although the text says multistate is the default (A7; Table 1, p. 3, Table 3,
  p. 4). The paper doesn't say which data the other JEPA rows used.
- Reader's note: the abstract's and F1's "2-8x" is the scratch variant's Table 1 ratio to DINOv3
  (1.63/0.81 = 2.0x), random init (3.9x) and fine-tuned JEPA (7.8x); the DINO-init variant's ratios
  are 5.5x, 10.7x and 21x (Abstract, Sec. 1, Table 1, pp. 1-3).
- Reader's note: the text says the frozen-PPO encoder is bit-identical to the pretraining checkpoint
  and Fig. 1 draws its probe scores as 1.0, yet Table 2 gives map-id accuracy 0.919 against 0.913;
  probe randomness is the likely cause, not stated (Table 2, p. 4, Fig. 1, p. 9).
- Reader's question: the OOD reward is summed over only 2048 steps with a shaped reward; does the
  ordering hold for progress measured in badges, or for longer horizons? The paper doesn't report
  badges or ID numbers for the DINO-init variant.

## Related

- uses [[assran2023joint]]: JEPA (I-JEPA) is the pretraining family; the encoder here is a ViT
  trained with an inverse-dynamics, sigma-regularisation and latent-prediction loss.
- uses [[schulman2017proximal]]: PPO is the downstream learner on top of the frozen encoder.
- related [[bardes2024feature]]: V-JEPA, the video JEPA the paper cites as part of the JEPA family.
- related [[schwarzer2021pretraining]]: pretrain-then-fine-tune on Atari finds naive fine-tuning
  ruins the pretrained representation, but fine-tuning with reduced learning rates beats a frozen
  encoder there (median HNS 0.679 against 0.499, [[schwarzer2021pretraining#C8]]). C3 covers only
  this paper's unstated recipe (A8).
- related [[yuan2022pretrained]]: fine-tuning the pretrained encoder instead of freezing it lowers
  sample efficiency and generalisation ([[yuan2022pretrained#C10]]), consistent with C3.
- related [[stooke2021decoupling]]: encoder trained apart from the RL gradient matches end-to-end
  RL ([[stooke2021decoupling#C1]]); the same decoupling as the frozen encoder here.
- related [[anand2019unsupervised]]: probes of an unsupervised game encoder against RAM-derived state variables
  (AtariARI), the same kind of probing as Table 2 here, with the RAM vector also an input here.
- related [[hafner2024mastering]]: DreamerV3, the end-to-end world-model baseline.
- related [[kirk2023survey]]: the paper's ID/OOD gap relates to the context-MDP generalisation
  survey it cites.
- related (our setting, untested): a frozen pretrained image-plus-state encoder under PPO on a game
  is the setup of our encoder-for-RL questions. C3 shows that fine-tuning a pretrained encoder
  under PPO with the paper's (unstated) recipe can collapse it; a reduced learning rate is untested
  there, so "freeze, don't fine-tune" isn't settled. C6's data-diversity result and the unreproduced Puffer
  rows are worth testing before relying on either. Single game, three seeds, a RAM vector we may
  not have in other games.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

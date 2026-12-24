---
id: sokar2023dormant
title: "The Dormant Neuron Phenomenon in Deep Reinforcement Learning"
authors: [Ghada Sokar, Rishabh Agarwal, Pablo Samuel Castro, Utku Evci]
year: 2023
venue: ICML 2023
url: https://arxiv.org/abs/2302.12902
arxiv: 2302.12902
doi:
pdf_sha256: b4c284de0c66f20210985bdd1e532a8a4131cf16f18b8125bd64eee6ac834f4a
tags: [plasticity, dormant-neurons, network-capacity, replay-ratio, redo, dqn, atari]
area: rl-algorithms
area2: training-tuning
status: read
read: 2026-12-23
---

# The Dormant Neuron Phenomenon in Deep Reinforcement Learning

## TL;DR

In DQN, DrQ and SAC, ever more neurons stop activating as training goes on, faster with more updates
per step. Reinitialising them now and then (ReDo) softens the collapse at high replay ratios, gains
little or nothing at DQN's default ratio or on SAC, and at ratio 1 beats a 2 to 4 times wider DQN.

## Problem

Networks trained by RL lose the ability to fit new targets over training even when over-parameterised.
Resetting whole layers or networks recovers it but throws away what was learned (Sec. 1, p. 1).

## Method

### Setup

- DQN on 17 Atari games (ALE), DrQ(ε) on the 26 Atari 100K games, SAC on four MuJoCo tasks
  (Sec. 5, p. 5, App. A, pp. 13-14). No on-policy policy-gradient algorithm is tested.
- Metric: the score of neuron i in layer l is its mean absolute activation over a batch divided by the
  layer's average of that; it is τ-dormant if the score is at most τ (Eq. 1, p. 2). The phenomenon is
  a steady rise in the number of τ-dormant neurons; the analyses use τ = 0 (Sec. 3, p. 3).

### Architecture and sizes

- DQN's Nature CNN (channels 32, 64, 64, 512 hidden) and the IMPALA ResNet; SAC actor and critic with
  2 hidden layers of 256 (Table 1, p. 13, Table 4, p. 14). Widths of 2× and 4× for the DQN CNN
  (Sec. 5.3, p. 6). Parameter counts are not stated.

### Objective

- The host algorithm's loss, unchanged. ReDo, every F steps: for each τ-dormant neuron, reinitialise
  its incoming weights from the original distribution and set its outgoing weights to zero
  (Alg. 1, p. 5).

### Training and compute

- DQN: 10M frames in the replay-ratio studies (200M is the usual), up to 40M in analyses; replay
  ratios 0.25 (default), 0.5, 1, 2, with the target update period scaled down; replay buffer 10⁶
  (Sec. 5.1, p. 6, Tables 1-2, p. 13). DrQ(ε): 400K steps, ratios 1, 2, 4, 8 (Sec. 5.1, p. 6).
- ReDo: period 1,000, τ = 0.1 (Table 1 also gives 0.025 for the default setting), scores from 64
  samples; SAC: period 200,000, τ = 0 (Table 1, p. 13, Table 4, p. 14).
- 5 seeds for DQN, 10 for DrQ and SAC; IQM of human-normalised score with 95% intervals (Sec. 5, p. 5).
  Hardware and time cost are not stated.

### Design choices

- Zero outgoing weights: random ones change the output and do worse (C12) (App. C.2, p. 18).
- Choose the neurons by low activation: recycling random or the most active ones collapses (C11).
- τ and the period were picked on five games with DQN at replay ratio 1 (App. A, p. 13, p. 15).

## Assumptions

- A1: The learning targets are non-stationary, as with bootstrapped value targets (Sec. 3, pp. 3-4).
- A2: The learner is off-policy with a replay buffer: DQN, DrQ(ε) or SAC (reader's inference,
  Sec. 5, p. 5, App. A, pp. 13-14).
- A3: Networks are the ones tested: small CNNs, the IMPALA ResNet for DQN, or 2-layer MLPs for SAC
  (Sec. 5, p. 5, Table 4, p. 14).
- A4: The Atari results are for short runs, mostly 10M frames or 100K-style budgets, not 200M
  (Sec. 5.1, p. 6).

## Claims

- C1: The share of dormant neurons (τ = 0) rises steadily through training in DQN after an initial dip:
  from about 4% to 27% on DemonAttack and 31% on Asterix over 6 million gradient steps. It also rises
  in DrQ(ε), ending about 5% to 14% on five games, and in SAC's actor and critic (Ant: about 10% and
  17%) (read from the plots) [A1, A2, A3] (Sec. 3, p. 3, Fig. 2, App. B, Fig. 17-18, p. 16).
- C2: On CIFAR-10 the dormant share falls with fixed labels (about 9% to 1%) and jumps up each time the
  labels are reshuffled (every 20 epochs), peaking near 45% and ending near 33% (read from the plot);
  in offline RL the phenomenon persists with a fixed dataset. The authors
  conclude target non-stationarity is the main source and input non-stationarity is not a primary one
  [A1, A3] (Sec. 3, pp. 3-4, Fig. 3, Fig. 4).
- C3: Dormant neurons tend to stay dormant (the overlap with those dormant earlier rises to about 70-80%
  in DQN, read from the plot), and pruning them during training doesn't change the return, in DQN and in
  SAC [A2, A3] (Sec. 3, p. 4, Fig. 5, Fig. 6, App. B, Fig. 19, p. 16).
- C4: A higher replay ratio makes dormancy grow faster, and it goes with lower return: DQN on
  DemonAttack at 40M frames has about 10% dormant and return about 4,000 at ratio 0.25, about 48% and
  under 1,000 at ratio 2 (read from the plot) [A1, A2, A3, A4] (Sec. 3, p. 4, Fig. 7, App. A,
  Fig. 16, p. 15).
- C5: A network pretrained at replay ratio 1, with many dormant neurons, fits a fixed distillation
  target (another DQN's outputs) worse than a freshly initialised one: its loss rises while the fresh
  one's falls, and its dormant share rises to near 100%. The fresh one's stays at about 48% while it
  learns the target, so a share near 50% is not by itself a sign of failure here (read from the plot;
  5 seeds, DemonAttack) [A2, A3] (Sec. 3, p. 4, Fig. 8).
- C6: DQN, 17 games, 10M frames, IQM at replay ratios 0.25, 0.5, 1, 2 (read from the plot): without ReDo
  0.41, 0.48, 0.30, 0.09; with ReDo 0.40, 0.58, 0.63, 0.54. ReDo gives nothing at the default ratio and
  still falls from ratio 1 to 2 [A1, A2, A3, A4] (Sec. 5.1, p. 6, Fig. 10).
- C7: The pattern holds with 3-step returns, with the IMPALA ResNet (IQM without and with ReDo, read
  from the plot: 0.79 and 0.84 at ratio 0.25, 0.22 and 0.53 at ratio 2) and with DrQ(ε) on Atari 100K
  (0.35 and 0.52 at ratio 8). ReDo slows the fall but the ResNet and DrQ agents with ReDo still lose
  performance at the highest ratios [A1, A2, A3, A4] (Sec. 5.1, p. 6, Fig. 10).
- C8: Dividing the learning rate by four at replay ratio 1 reduces dormancy and raises IQM (about 0.30 to
  0.52) but doesn't remove the problem; ReDo at the default learning rate is better (about 0.63)
  [A1, A2, A3, A4] (Sec. 5.2, pp. 6-7, Fig. 11).
- C9: Widening the DQN network at replay ratio 1 helps at most mildly: IQM about 0.30, 0.38, 0.33 at
  widths 1, 2, 4, against 0.63 for ReDo at width 1; ReDo itself improves with width (about 0.70 and
  0.71). On DemonAttack, the one game shown, the dormant share is about 47% at width 1 and 52-55% at
  widths 2 and 4 [A1, A2, A3, A4] (Sec. 5.3, pp. 6-7,
  Fig. 12).
- C10: At replay ratio 1, ReDo beats periodic resets of the last layer and weight decay on DQN (IQM about
  0.62, against 0.32 for resets, 0.42 for weight decay, 0.30 plain) [A1, A2, A3, A4] (Sec. 5.4, p. 7,
  Fig. 13).
- C11: Recycling the same number of neurons chosen at random, or the most active ones, collapses the
  return (DemonAttack, Asterix; DQN, replay ratio 1, τ = 0.1) [A2, A3, A4] (Sec. 5.5, p. 7, Fig. 15,
  App. C, p. 17).
- C12: Reinitialising outgoing weights randomly does worse than zeroing them (the main text says
  "similar or worse"; in the five-game plot the gap shows only on DemonAttack and Seaquest); scaling
  new incoming weights to the norm of live neurons does about the same as the initial distribution; the
  dormant share measured with batches of 32 to 1,024 is about the same (DQN, replay ratio 1, τ = 0.1)
  [A2, A3, A4] (Sec. 4, p. 5, App. C, p. 17, App. C.2, App. C.3, p. 18, Fig. 22-24).
- C13: Leaky ReLU slightly lowers the dormant share but doesn't solve it or the performance drop, so dead
  ReLUs are not the whole cause (DQN, DemonAttack, replay ratio 1, τ = 0.1) [A2, A3, A4] (App. C, p. 17,
  App. C.1, pp. 17-18, Fig. 21).
- C14: On SAC, ReDo keeps performance where resets and weight decay often lower it, but gives no gain;
  the authors hypothesise the low-dimensional state leaves the usual network over-parameterised
  [A2, A3] (Sec. 5.4, p. 7, App. B, p. 16, Fig. 20).
- C15: With half and quarter width SAC on Ant (5 seeds), ReDo gives small gains: 2,016 ± 102 to
  2,115 ± 212 at quarter width, 3,964 ± 953 to 4,472 ± 648 at half; the stated intervals overlap at
  both widths [A2, A3] (App. B, Table 6, p. 17).
- C16: With gradient steps held fixed (ratio 0.25 for 10M frames, 1 for 2.5M), ReDo at ratio 1 comes
  close to ratio 0.25 (IQM about 0.41 and 0.40) while plain DQN drops to about 0.21 [A1, A2, A3, A4]
  (App. C.5, p. 19, Fig. 26).
- C17: ReDo raises the effective rank of the penultimate features on DemonAttack, 449.2 ± 5.77 to
  470.8 ± 1.16 (DQN, replay ratio 1, τ = 0.1, 5 seeds; called preliminary) [A2, A3, A4] (App. C, p. 17,
  App. C.5, p. 19, Table 7, p. 20).
- C18: Choosing the neurons to recycle by Continual Backprop's utility instead of ReDo's activation
  score gives similar returns, on a fixed recycling schedule (DQN, replay ratio 1) [A2, A3, A4]
  (App. C.4, pp. 18-19, Fig. 25).

## Implementation notes

- Logging the signal: per layer, over one batch, the fraction of neurons with score at most τ, with τ = 0
  for the diagnosis (source: Eq. 1, p. 2, Sec. 3, p. 3).
- For a convolutional layer a "neuron" is presumably a filter; the paper doesn't say (source:
  assumption).
- Which layers ReDo resets at output, and what happens to the optimiser state of reset weights, are
  not stated (source: assumption).
- Code: github.com/google/dopamine, dopamine/labs/redo, not opened (source: footnote 2, p. 5).

## Limitations / open questions

- Forgetting is never measured. The introduction says ReDo keeps capacity "without sacrificing previously
  learned knowledge" (p. 2), but no experiment tests whether a given skill survives recycling; the
  evidence is return curves (reader's observation).
- No on-policy algorithm: nothing here shows PPO behaves the same (reader's observation).
- Per game, ReDo at ratio 0.25 is better on some games (DemonAttack, BeamRider) and worse on others
  (Qbert, YarsRevenge, SpaceInvaders), and DrQ at ratio 1 with ReDo is worse on some (Qbert,
  BankHeist, Hero, Kangaroo) (reader's reading of Fig. 27-30, pp. 21-24).
- Stated: ReDo lowers but doesn't remove dormancy, τ needs tuning, and the relation between task
  complexity, network capacity and dormancy is left to further study (Sec. 7, pp. 8-9).
- In Fig. 4 the fixed-target curves also rise, only less than with moving targets (reader's reading,
  p. 3).
- The text says scores sum to 1 within a layer, but Eq. 1 divides by the layer's mean, so they average 1
  (p. 2). Use Eq. 1 when reading τ (reader's inference).
- The main text gives τ = 0.1 unless noted (p. 5); Table 1 gives 0.025 for the default setting (p. 13),
  a value outside the searched grid {0, 0.01, 0.1} (p. 15).

## Related

- related [[taiga2023pretraining]]: its C8 has wider IMPALA (2×, 4×) improving Atari returns, more than
  the mild width effect of C9 here (different algorithm and training).
- related [[schwarzer2021pretraining]]: its C5 has larger networks paying off only with pretraining.
- related [[dohare2024plasticity]]: its C12 has PPO with ReDo and L2 still degrading where continual
  backprop with L2 improves. C18 here finds the two selection metrics similar, but in DQN with a shared
  fixed schedule, not in PPO.
- related [[wolczyk2024forgetting]]: retention of old skills, which this paper does not measure.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

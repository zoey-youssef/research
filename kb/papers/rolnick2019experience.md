---
id: rolnick2019experience
title: Experience Replay for Continual Learning
authors: [David Rolnick, Arun Ahuja, Jonathan Schwarz, Timothy P. Lillicrap, Greg Wayne]
year: 2019
venue: NeurIPS 2019
url: https://arxiv.org/abs/1811.11682
arxiv: 1811.11682
doi:
pdf_sha256: d67eea63e22842c92d9e7f84eb704e3f834bdc5998393853dc4291625d380345
tags: [continual-learning, forgetting, replay, clear, behavioural-cloning, v-trace, impala, dmlab, atari]
area: rl-algorithms
area2:
status: read
read: 2026-12-23
---

# Experience Replay for Continual Learning

<!-- Read: arXiv v2 (26 Nov 2019), all 14 pages including appendices. Page numbers are this
PDF's. -->

## TL;DR

CLEAR trains an IMPALA actor-critic on new and replayed unrolls and clones its own past policy and
value on the replayed ones. On cycled DMLab tasks it nearly removes forgetting; on six Atari games
it is comparable to Progress & Compress, without task boundaries.

## Problem

In sequential RL, new tasks overwrite old ones; earlier fixes mostly protect weights and need task
identities or boundaries, and replay had been little used against forgetting (Sec. 1-2, pp. 1-3).

## Method

### Setup

- One network trained on tasks presented one after another, cyclically; the actors switch task
  together after a set number of episodes (Sec. 4.1, p. 4, App. A.6, p. 13).
- DMLab: three tasks (explore_object_locations_small, rooms_collect_good_objects,
  rooms_keys_doors_puzzle), 900M environment frames; a fourth task as a probe (Sec. 4.1, p. 4,
  Sec. 4.3, p. 5, Sec. 4.5, p. 7).
- Atari: the six-game sequence, time per task, network and hyperparameters of Progress & Compress,
  about 1.5B frames (Sec. 4.6, pp. 7-8, Fig. 7).
- All tasks are evaluated throughout by separate test actors that do not learn (App. A.5,
  pp. 12-13). Three independent runs per experiment (App. A.6, p. 13).

### Architecture and sizes

- IMPALA's distributed actor-learner with V-trace. DMLab uses its shallower network without the
  text LSTM; Atari uses the Progress & Compress network (App. A.1, App. A.2, p. 12). Parameter
  counts: not stated.
- Each actor holds its share of the replay buffer, storing observations, logits, value, action and
  reward per unroll (App. A.3, p. 12).

### Objective

- On new and replayed data: policy gradient, value and entropy losses of IMPALA, with weights 1,
  0.5 and about 0.005 (Sec. 3, p. 3, App. A.4, p. 12).
- On replayed data only: policy cloning `Σ_a μ(a|h) log(μ(a|h)/π_θ(a|h))` (weight 0.01) and value
  cloning `||V_θ(h) − V_replay(h)||²` (weight 0.005), where μ and V_replay are those stored when
  the data was generated (Sec. 3, p. 3, App. A.4, p. 12). The KL direction keeps π_θ nonzero
  wherever the old policy was (Sec. 3, p. 3).

### Training and compute

- Mix of new and replayed unrolls in the learner batch, 50-50 by default, 75-25 new-replay on
  Atari (Sec. 3, p. 3, Sec. 4.6, p. 8, App. A.1, p. 12).
- Buffer capped by default at half the frames trained on (450M of 900M in DMLab); once full,
  reservoir sampling keeps a uniform sample of all unrolls so far (App. A.3, p. 12, Sec. 4.5,
  p. 7).
- Actors run on CPU; hardware totals and wall-clock time: not stated (App. A.1, p. 12).

### Design choices

- Off-policy learning on replay for stability and on-policy learning on new data for plasticity
  (C4, C5).
- Behavioural cloning of the past self on replayed data (C3).
- 50-50 new to replay (C4).
- Reservoir sampling for a small buffer (C7).

## Assumptions

- A1: Off-policy actor-critic in the IMPALA setup, whose V-trace corrects for the old behaviour
  policies of replayed data; the paper notes replayed actions come from out-of-date policies
  (Sec. 3, p. 3).
- A2: Past experience (observations, old policy logits and values) can be stored, as a uniform
  sample over everything seen (Sec. 4.5, p. 7, App. A.3, p. 12).
- A3: The tasks do not conflict: keeping the old policy stays right (the action space keeps its
  meaning), and one network can do all of them (reader's inference, Sec. 4.1, Sec. 5, pp. 4-5,
  p. 9).
- A4: DMLab results: three tasks cycled over 900M frames with IMPALA's shallower network
  (Sec. 4.1, p. 4, App. A.2, p. 12).
- A5: Atari results: six games in the Progress & Compress protocol and network (Sec. 4.6,
  pp. 7-8).

## Claims

- C1: In the three DMLab tasks, one network trained on all at once does about as well as separate
  networks (little interference), while sequential training loses a task as soon as training moves
  on; cumulative score, separate / simultaneous / sequential: 29.24 / 32.35 / 17.99, 8.79 / 8.81 /
  5.01, 19.91 / 20.56 / 10.87 [A3, A4] (Sec. 4.1, Fig. 3, pp. 4-5).
- C2: CLEAR (50-50) on the sequence reaches cumulative scores 31.40, 8.00 and 18.13, close to
  separate and simultaneous training, and a returning task resumes about where it left off [A1,
  A2, A3, A4] (Sec. 4.2, Fig. 2, Fig. 3, pp. 4-5).
- C3: Without the cloning terms replay alone still reduces forgetting but less: 28.66, 7.79 and
  16.63 [A1, A2, A3, A4] (Sec. 4.2, Fig. 2, Fig. 3, pp. 4-5).
- C4: 75-25 new-replay removes most but not all forgetting (30.28, 7.83, 17.86); all-replay is very
  resistant but loses some performance, mostly early on the keys-doors task (31.09, 7.48, 13.39);
  50-50 is the authors' trade-off, and performance is not very sensitive to the ratio [A1, A2, A3,
  A4] (Sec. 3, p. 3, Sec. 4.4, Fig. 5, pp. 6-7, Fig. 3, p. 5).
- C5: With 100% replay the network still improves on each task, even while new experience comes
  from another one, but a task introduced late is learnt markedly worse, because it is a small
  share of the buffer [A1, A2, A3, A4] (Sec. 4.3, Sec. 4.4, Fig. 4, pp. 6-7).
- C6: With new and replayed data mixed, the score reached on a probe task does not depend on when
  in the sequence it is introduced or on which tasks came before [A1, A2, A3, A4] (Sec. 4.3,
  Fig. 4, pp. 5-6).
- C7: Buffers of 5M and 50M frames (reservoir sampled) do about as well as 450M on 900M frames:
  30.33, 8.00, 18.07 and 30.82, 7.99, 18.21; the 5M buffer is slightly less robust, possibly from
  over-fitting to its few examples [A1, A2, A3, A4] (Sec. 4.5, Fig. 3, p. 5, Fig. 6, p. 7).
- C8: On six Atari games, cumulative score CLEAR (75-25 new-replay) / P&C / EWC / plain: space invaders 426.72 /
  455.34 / 549.22 / 346.47; krull 8845.12 / 7025.40 / 5352.92 / 5512.36; beam rider 585.05 /
  743.38 / 432.78 / 952.72; hero 8106.22 / 3433.10 / 4499.35 / 2737.32; star gunner 991.74 /
  1261.86 / 704.20 / 1065.20; ms pacman 1222.82 / 924.52 / 639.75 / 753.83. The authors call
  CLEAR slightly better than P&C and significantly better than EWC [A1, A2, A3, A5] (Sec. 4.6, Fig. 7, p. 8).
- C9: CLEAR needs no task identities or boundaries, unlike EWC and P&C [A1, A2] (Sec. 1, p. 2,
  Sec. 4.6, pp. 7-8).
- C10: Plain sequential training forgets heavily but regains its level quickly on returning to a
  task, which lets it beat EWC in cumulative score on some games [A5] (Sec. 4.6, Fig. 7,
  pp. 8-9).

## Implementation notes

- The buffer is split equally among actors and sized in environment frames; unrolls are stored or
  dropped whole (source: App. A.3, p. 12)
- Reservoir sampling: each unroll gets a random number in [0,1] and a rising threshold keeps the
  number above it equal to the capacity (source: App. A.3, p. 12)
- Each actor queues a new and a replayed unroll as a pair and the learner takes one of each pair
  by the ratio (source: App. A.1, p. 12)
- For PPO, the cloning terms would be a KL from the stored behaviour distribution and an L2 to the
  stored value on rehearsed data; the paper tests only V-trace, and PPO's on-policy advantage
  estimate has no correction for old data (source: assumption)

## Limitations / open questions

- The paper's intuitions for why cloning helps are left for further study (Sec. 5, p. 9).
- Fitting the old policy could hurt if a task's action space changed; forgetting on purpose may be
  needed (Sec. 5, p. 9).
- Memory-hungry; where storing a buffer is impossible, weight protection may suit better
  (Sec. 5, p. 9).
- Network size is not varied. Insufficient capacity is named only as a possible cause of
  interference (Sec. 4.1, p. 5).
- Internal inconsistency: the 5M buffer is said to store 1 in 200 experiences, but 5M of 900M is 1
  in 180 (Fig. 6, p. 7).
- The text does not say whether the cloning terms were on in the Atari comparison (App. A.4,
  p. 12).
- Reader's note: in the Atari curves CLEAR stays nearly flat on beam rider, and on star gunner
  rises only from about 600 to about 1,200 while plain training reaches about 1,700, a cost in
  plasticity the text does not discuss (read from the plots) (Fig. 7, p. 8).
- The authors call V-trace effective at off-policy correction for small shifts between present and
  past policies, and say Q-function methods such as Retrace may prove more powerful (Sec. 5,
  p. 9).
- Reader's count from the Atari table: CLEAR is above P&C on 3 games of 6, above EWC on 5 and
  above plain sequential training on 4 (Fig. 7, p. 8).
- Reader's note: scores are cumulative averages over training, not final performance (Sec. 4.2,
  p. 5).
- Open question: all forgetting tested is across tasks; does rehearsal keep a skill inside one
  task that the current policy reaches less often?

## Related

- related [[kirkpatrick2017overcoming]]: the weight-penalty baseline; in this IMPALA setting EWC's
  cumulative score is below plain sequential training on four games of six and below CLEAR on five.
- related [[wolczyk2024forgetting]]: replay and cloning against forgetting within one fine-tuning
  task, where cloning is the stronger of the two.
- uses [[espeholt2018impala]]: the actor-learner setup, V-trace and the DMLab network; it already found replay
  helps V-trace on single DMLab tasks ([[espeholt2018impala#C4]]).
- related [[schmitt2018kickstarting]]: the same cross-entropy pull in IMPALA, towards a separate
  teacher instead of the agent's own past.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

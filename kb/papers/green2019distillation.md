---
id: green2019distillation
title: Distillation Strategies for Proximal Policy Optimization
authors: [Sam Green, Craig M. Vineyard, Çetin Kaya Koç]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1901.08128
arxiv: 1901.08128
doi:
pdf_sha256: 5ee6d0d5345ff59dfcfcb5423d1d33d89f3721994fdbb2f9306146a54841282e
tags: [distillation, policy-distillation, ppo, atari, model-compression, fine-tuning]
area: distillation-compression
area2: rl-algorithms
status: read
read: 2026-12-07
---

# Distillation Strategies for Proximal Policy Optimization

<!-- Read: arXiv v2 (30 Apr 2019), all 6 pages. Venue lookup inconclusive: arXiv gives no journal
reference or comment, the PDF prints no venue and Crossref has no item with this title. This note
paraphrases. -->

## TL;DR

Distils the action probabilities of a PPO teacher into smaller students (25% and 6-7% of the body
parameters) on 10 Atari games, with no temperature. Distilled students reach 94% and 85% of the
teacher (geometric mean); 10 epochs of distillation plus PPO fine-tuning reaches 100% and 89%.

## Problem

Large networks cost latency, power and silicon at inference. DQN distillation
([[rusu2016policy]]) transfers Q-values; the paper adapts it to the actor-critic PPO, whose policy
already outputs action probabilities (Abstract, p. 1, Sec. 3, p. 4).

## Method

### Setup

Three phases: train a teacher with PPO; let the trained teacher play and store state observations
and its action probabilities in a replay buffer; train a randomly initialised student on that
buffer by mini-batch SGD. Optionally the student then learns in the environment with an
actor-critic algorithm (here PPO) (Fig. 1, p. 1, Sec. 3, p. 4). Inputs are 84×84×4 frames; ALE
through OpenAI Gym; 10 games (Sec. 4, p. 4, Table 2, p. 4).

### Architecture and sizes

Three convolutions, one fully connected layer (Table 2; the caption says two), then a policy head
(3-18 units) and a critic head; channels / FC units (Table 2, p. 4):
- High (teacher): 32-64-64 / 512, body 1,683,456 parameters.
- Medium student: 16-32-32 / 256, body 422,912 (25%).
- Low student: 8-16-16 / 128, body 106,752 (6% in Table 2, 7% in Table 1).

### Objective

Distillation: KL from the teacher's policy to the student's,
`Σ_a π_t(a|s) log(π_t(a|s) / π_θ(a|s))`, both softmaxes of policy logits, with no temperature
(Eq. 3, Sec. 3, Sec. 4, p. 4). Teacher, directly trained baselines and fine-tuning use PPO.

### Training and compute

- PPO: 75×10⁶ environment steps per game for teacher and baselines; 16 parallel agents, 2048 steps
  each per update; GAE with γ = 0.99, τ = 0.95; 10 epochs, batch size 32, clip 0.1, Adam 3×10⁻⁴
  (Sec. 4, p. 4).
- Distillation: 10-400 epochs over the replay buffer, chosen per game (Table 3, p. 5). Buffer
  size, distillation batch size and learning rate: not stated.
- Fine-tuning: 10 epochs of distillation, then 20×10⁶ PPO steps (Sec. 5.3, p. 6).
- Evaluation: 10⁶ environment steps per agent and game, 4-56 episodes (Sec. 5.1, p. 5).
- Hardware and wall-clock time: not stated.

### Design choices

- No temperature, unlike DQN distillation's τ = 0.01: the authors argue it is unneeded because the
  teacher's policy is already stochastic; no comparison is run (C9).
- Hyperparameters were selected by tuning on Beamrider, Enduro, Breakout and Riverraid
  (Sec. 4, pp. 4-5).
- Fine-tuning in the environment after distillation (C6).

## Assumptions

- A1: A trained PPO teacher exists for each game and can be run to collect observations and its
  action probabilities (Sec. 3, p. 4)
- A2: Discrete actions (reader's inference, Table 2, p. 4)
- A3: Atari 2600 games through ALE and OpenAI Gym, 10 games (Sec. 4, p. 4)
- A4: The student sees the same 84×84×4 input as the teacher (Table 2, p. 4)
- A5: The distillation data is the teacher's own play; the student collects none while distilling
  (Sec. 3, p. 4)
- A6: The student can go on training in the environment with PPO after distillation (Sec. 3, p. 4,
  Sec. 5.3, p. 6)
- A7: Scores come from 10⁶ evaluation steps per agent and are summarised as ratios of geometric
  means of per-game mean scores (Table 3, Sec. 5.1, p. 5)
- A8: Each game's distilled-only student uses its own number of distillation epochs, 10 to 400
  (Table 3, p. 5)

## Claims

- C1: PPO agents trained directly for 75×10⁶ steps score, as a percentage of the DQN teacher
  scores reported by [[rusu2016policy]] (geometric means), 169% (high), 150% (medium) and 141%
  (low capacity) [A2, A3, A7] (Table 1, Table 3, p. 3, p. 5)
- C2: Trained directly with PPO, medium and low capacity agents reach 88% and 84% of the high
  capacity agent's geometric mean over 10 games [A2, A3, A4, A7] (Table 3, p. 5)
- C3: High capacity PPO policies in general reach higher scores, and sooner, than lower capacity
  ones over 75×10⁶ steps [A2, A3, A4] (Fig. 2, p. 3)
- C4: Distilled students reach 94% (medium, 25% body parameters) and 85% (low, about 6%) of the
  PPO teacher's geometric mean over 10 games, 160% and 144% of the DQN teacher scores; per-game
  mean scores, medium / low, against teacher: Beamrider 6284 / 5489 vs 7500, Breakout 248 / 201 vs
  277, Enduro 656 / 611 vs 722, Freeway 34 / 33 vs 34, Ms.Pacman 3413 / 3390 vs 3410, Pong
  20 / 19 vs 21, Q*bert 28554 / 23019 vs 28367, Riverraid 13080 / 11256 vs 13916, Seaquest
  2572 / 2219 vs 2471, Space Invaders 1432 / 1382 vs 1653 [A1, A2, A3, A4, A5, A7, A8]
  (Table 3, Sec. 5.1, p. 5)
- C5: The paper states that distilled students significantly exceed or meet equal-capacity agents
  trained directly in the environment; geometric means are 94% vs 88% of teacher (medium) and 85%
  vs 84% (low), and the abstract says "generally able to outperform" for the low capacity case;
  per-game means: medium ahead on 4 of 10 games, low on 5 of 10 (no significance test)
  [A1, A2, A3, A4, A5, A7, A8] (Abstract, Table 3, Sec. 5.1, p. 1, p. 5)
- C6: Distilling for 10 epochs and then training with PPO for 20×10⁶ steps (27% of the direct
  training budget) reaches 100% of the teacher's geometric mean for the medium student and 89% for
  the low one, above the distilled-only students' 94% and 85%
  [A1, A2, A3, A4, A5, A6, A7] (Table 3, Sec. 5.3, pp. 5-6)
- C7: The number of distillation epochs needed depends on the game: Pong and Freeway reach teacher
  performance with 10, others such as Breakout and Ms.Pacman need hundreds
  [A1, A2, A3, A4, A5] (Sec. 5.2, p. 5)
- C8: Higher capacity students in general distil to higher final scores than lower capacity ones;
  medium leads low at few epochs and the gap often shrinks as epochs grow to 200-400 (Beamrider,
  Enduro, Breakout, Riverraid; each point a freshly initialised student)
  [A1, A2, A3, A4, A5, A7] (Fig. 3, Sec. 5.2, pp. 4-5)
- C9: The paper argues that distilling a PPO actor needs no temperature sharpening of the
  teacher's probabilities, because the teacher policy is stochastic [A1, A2]
  (Sec. 3, Sec. 4, p. 4)
- C10: Distilled student performance plateaus and generally does not drop as distillation epochs
  increase [A1, A2, A3, A5] (Sec. 6, Fig. 3, p. 4, p. 6)

## Implementation notes

- Collection-phase size (transitions in the replay buffer) is not given; it must be chosen
  (source: assumption).
- Distillation optimiser settings are not given; the PPO ones (Adam, 3×10⁻⁴) are a starting guess
  (source: assumption).
- The critic head is not part of the distillation loss (Eq. 3), so a fine-tuned student starts
  with an untrained critic unless something else is done; the paper does not say (source: assumption).
- Whether evaluation samples from the policy or takes the argmax is not stated (source: assumption).
- Network shapes: kernels 8, 4, 3 and strides 4, 2, 1; Table 2 prints stride 3 for the medium
  student's second convolution (source: Table 2, p. 4).
- The authors used PPO and distillation reference code by Kostrikov and by Polino et al.
  (source: Sec. 4, p. 4).

## Limitations / open questions

- Reader's recount of mean scores: the distilled medium student beats the directly trained medium
  agent on 4 of 10 games (Breakout, Freeway, Q*bert, Seaquest) and trails on 6; the low one beats
  its counterpart on 5 (Breakout, Ms.Pacman, Q*bert, Riverraid, Space Invaders) and trails on 5.
  So C5's "significantly exceed or meet" holds for the geometric means, not game by game
  (Table 3, p. 5).
- The per-game epoch count of the distilled-only students varies from 10 to 400; how it was chosen
  is not said (Table 3, p. 5). Open question: if chosen on evaluation scores, C4 and C5 are
  optimistic.
- C9 is asserted, not tested: the students use no temperature and no run with one is reported
  (Sec. 3, Sec. 4, p. 4).
- No variation over seeds or significance test: the ± values are over evaluation episodes
  (Table 3, p. 5).
- The DQN comparison takes scores from [[rusu2016policy]], measured under that paper's own
  evaluation protocol, so "% of DQN" is not a like-for-like comparison (reader's observation,
  Table 1, p. 3).
- Table 3's caption calls the "% of DQN" reference the scores from DQN distillation; Section 5.1
  calls it the DQN teacher scores (p. 5).
- Table 1 gives the low network 7% of the parameters, Table 2 6% (p. 3, p. 4).
- Fig. 2 shows an exception to C3: on Enduro the high capacity agent learns much more slowly
  (reader's reading of the plot, Fig. 2, p. 3).
- The comparison of C6 mixes setups: distilled-only students use up to 400 epochs, fine-tuned ones
  start from 10 (Table 3, Sec. 5.3, pp. 5-6). There is no tuned-from-scratch run at 20×10⁶ steps.
- Continuous actions and early stopping of distillation are left to future work (Sec. 6, p. 6).
- Student-driven data during distillation is never tried (reader's observation, Sec. 3, p. 4).

## Related

- extends [[rusu2016policy]]: moves its teacher-data distillation from DQN Q-values to PPO action
  probabilities, with no temperature; its DQN teacher scores are the "% of DQN" reference.
- uses [[schulman2017proximal]]: PPO trains the teacher, the baselines and the fine-tuning.
- uses [[hinton2014distilling]]: the soft-target KL loss.
- related [[czarnecki2019distilling]]: this is the teacher-sampled cross-entropy case of its
  taxonomy.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

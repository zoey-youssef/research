---
id: mnih2016asynchronous
title: Asynchronous Methods for Deep Reinforcement Learning
authors: [Volodymyr Mnih, Adrià Puigdomènech Badia, Mehdi Mirza, Alex Graves, Tim Harley, Timothy P. Lillicrap, David Silver, Koray Kavukcuoglu]
year: 2016
venue: ICML 2016
url: https://arxiv.org/abs/1602.01783
arxiv: 1602.01783
doi:
pdf_sha256: f56a70559364254c4d60d9b697e7345add402ae1de081075aaddc060c5cbe964
tags: [reinforcement-learning, actor-critic, a3c, asynchronous, parallel-actors, entropy-regularization, atari, continuous-control, on-policy]
area: rl-algorithms
area2:
status: read
read: 2026-12-08
---

# Asynchronous Methods for Deep Reinforcement Learning

<!-- Read from arXiv v2 (2016-06-16), 19 PDF pages, all read; pp. 9-10 are references, pp. 11-19 the supplement (Sec. 7-9, Alg. S2-S3, Fig. S5-S11, Table S3). The PDF lists Harley before Lillicrap, the arXiv metadata the other way round; the frontmatter follows the PDF. -->

## TL;DR

Parallel CPU actor-learner threads that update shared weights asynchronously replace experience
replay and stabilise four deep RL methods. Their actor-critic (A3C, with an entropy bonus) beat
prior Atari agents on mean, not median, human-normalised score after 4 days on 16 CPU cores.

## Problem

Online RL with deep networks was thought unstable because consecutive observations are
non-stationary and correlated. Experience replay fixes this but costs memory and computation per
interaction and restricts methods to off-policy learning (Sec. 1, p. 1). Previous large-scale
approaches relied on GPUs or on many machines with a parameter server (Sec. 1-2, pp. 1-2).

## Method

### Setup

- Discounted-return RL; a thread acts in its own copy of the environment (Sec. 3-4, pp. 2-3).
- Four methods: asynchronous one-step Q-learning, one-step Sarsa, n-step Q-learning and advantage
  actor-critic (A3C) (Sec. 4, pp. 3-4, Alg. 1, p. 3, Alg. S2-S3, pp. 13-14).
- Domains: Atari 2600 (ALE), TORCS car racing, MuJoCo continuous control and Labyrinth, a new 3D
  maze environment (Sec. 5, pp. 4-6).

### Architecture and sizes

- Subset Atari and TORCS experiments: conv 16 filters 8×8 stride 4, conv 32 filters 4×4 stride 2,
  fully connected 256, ReLU; actor-critic has a softmax policy head and a linear value head on
  shared layers (Sec. 8, p. 12, Sec. 4, p. 4).
- 57-game evaluation: a feedforward agent "with the same architecture" as Mnih et al. 2015 and
  Nair et al. 2015, and a recurrent one with 256 LSTM cells after the last hidden layer
  (Sec. 5.1, p. 5).
- MuJoCo: one hidden layer of 200 ReLU units (state) or two convolutions without non-linearity or
  pooling (pixels), then 128 LSTM cells; Gaussian policy with linear mean and softplus variance
  (spherical covariance); policy and value networks share no parameters (Sec. 9, p. 12).

### Objective

- Actor: ∇ log π(a_t|s_t) (R − V(s_t)), with R an n-step return bootstrapped from V, up to t_max
  steps; critic: squared error (R − V(s_t))² (Sec. 4, p. 4, Alg. S3, p. 14).
- The actor's gradient adds the entropy term β ∇H(π(s_t)) (Sec. 4, p. 4); Alg. S3 omits it.
- Value-based methods: squared TD error with a slowly updated shared target network (Sec. 4,
  p. 3).
- Each update in the n-step methods uses the longest n-step return available for every state in
  the segment (Sec. 4, p. 4).

### Training and compute

- Subset Atari and TORCS: 16 threads on one machine, no GPU; update every 5 actions (t_max = 5);
  shared RMSProp with decay 0.99; γ = 0.99; action repeat 4; target network every 40,000 frames;
  actor-critic entropy weight β = 0.01 (Sec. 8, p. 12).
- Value methods draw each thread's ε from three values with probabilities 0.4, 0.3, 0.3, annealed
  from 1 to 0.1, 0.01 and 0.5 over the first 4 million frames (Sec. 8, p. 12).
- Initial learning rate LogUniform(1e-4, 1e-2), annealed to 0; 50 runs per game for five Atari
  games and every TORCS level (Sec. 8, p. 12).
- 57 games: 16 CPU cores for 4 days, evaluated with the final weights; learning rate and gradient-norm clipping tuned on six games,
  then fixed (Sec. 5.1, p. 5).

### Design choices

- Parallel actor-learners instead of replay (C1, C10).
- Different exploration policies per thread (C9).
- Entropy bonus in the actor objective (C8); no ablation of it is reported.
- Shared RMSProp statistics (C11).
- Forward-view n-step returns, chosen as easier to train with momentum methods and
  backpropagation through time (Sec. 4, p. 4).
- Lock-free (Hogwild!) updates, and gradients accumulated over several steps to reduce
  overwriting between threads (Sec. 4, pp. 3-4, Sec. 7, p. 11).

## Assumptions

- A1: Many independent instances of the environment can be run at once, so that parallel actors see different states (Sec. 1, p. 1, Sec. 4, p. 3)
- A2: The actor-learners are CPU threads of one multi-core machine that update shared parameters asynchronously without locks (Sec. 4, p. 3, Sec. 7, p. 11)
- A3: Updates use forward-view n-step returns over short segments (up to t_max steps) or one-step targets, with no replay memory (Sec. 4, pp. 3-4)
- A4: The Atari subset and TORCS settings: 16 threads, t_max = 5, shared RMSProp, γ = 0.99, actor-critic entropy weight 0.01, learning rate annealed from a LogUniform(1e-4, 1e-2) draw (Sec. 8, p. 12)
- A5: Results shown for the subset experiments are averages over the best few of 50 runs with random learning rates (5 best in Fig. 1 and Fig. S6, 3 best in Fig. 3, Fig. 4, Fig. S9 and Fig. S10) (Fig. 1, p. 5, Fig. 3, p. 8, Fig. S6, p. 15)
- A6: Atari: discrete actions from pixels with the preprocessing of Mnih et al. 2015 and an action repeat of 4 (Sec. 8, p. 12)
- A7: The 57-game comparison uses human-start evaluation of final weights, with learning rate and gradient-norm clipping tuned on six games and then fixed (Sec. 5.1, p. 5)
- A8: The baselines' numbers come from their own papers, trained on Nvidia K40 GPUs or, for Gorila, 100 machines (Sec. 5.1, p. 5, Table S3, p. 19)
- A9: Continuous control: Gaussian policy, separate policy and value networks, whole episodes per update without bootstrapping, entropy-cost multiplier 1e-4 (Sec. 9, pp. 12-13)
- A10: One agent per task, trained from scratch on that task (reader's inference, Sec. 5, pp. 4-7)
- A11: The policy is a softmax over discrete actions with a value head sharing all non-output layers (Sec. 4, p. 4)

## Claims

- C1: Parallel actor-learners have a stabilising effect that lets all four asynchronous methods (one-step Q, one-step Sarsa, n-step Q, actor-critic), on-policy or off-policy, train neural networks without experience replay [A1, A2, A3] (Abstract, p. 1, Sec. 6, p. 7).
- C2: Running different actors in parallel decorrelates the data into a more stationary process, so they take over the stabilising role of replay [A1] (Sec. 1, p. 1, Sec. 4, p. 3).
- C3: On five Atari games (Beamrider, Breakout, Pong, Q*bert, Space Invaders), the asynchronous methods on 16 CPU cores tend to learn faster than DQN on one Nvidia K40 GPU, much faster on some games; DQN averages 5 seeds with fixed hyperparameters, each asynchronous method the best 5 of 50 learning-rate draws [A1, A2, A3, A4, A5, A6, A10] (Sec. 5.1, p. 5, Fig. 1, p. 5).
- C4: In the same five-game comparison n-step methods learn faster than one-step methods on some games, and advantage actor-critic significantly outperforms all three value-based methods [A1, A2, A3, A4, A5, A6, A10, A11] (Sec. 5.1, p. 5, Fig. 1, p. 5).
- C5: On 57 Atari games (human starts), mean / median human-normalised scores are: A3C feedforward 1 day on CPU 344.1% / 68.2%, A3C feedforward 4 days 496.8% / 116.6%, A3C LSTM 4 days 623.0% / 112.6%, against DQN (8 days GPU) 121.9% / 47.5%, Gorila (4 days, 100 machines) 215.2% / 71.3%, Double DQN 332.9% / 110.9%, Dueling Double DQN 343.8% / 117.1% and Prioritized DQN 463.6% / 127.6% (8 days GPU each) [A1, A2, A3, A6, A7, A8, A10, A11] (Table 1, p. 5).
- C6: A3C improves the state-of-the-art mean score over 57 games in half the training time of the other methods, on 16 CPU cores and no GPU; by median, 4-day A3C feedforward (116.6%) stays below Prioritized DQN (127.6%) and Dueling Double DQN (117.1%) in the same table [A1, A2, A6, A7, A8, A10, A11] (Sec. 5.1, p. 5, Table 1, p. 5).
- C7: After one day of training, feedforward A3C matches Dueling Double DQN's mean human-normalised score on 57 games (344.1% vs 343.8%) and almost reaches Gorila's median (68.2% vs 71.3%) [A1, A2, A6, A7, A8, A10, A11] (Sec. 5.1, p. 5, Table 1, p. 5).
- C8: Adding the policy's entropy to the actor objective (weight β) improves exploration by discouraging premature convergence to suboptimal deterministic policies [A11] (Sec. 4, p. 4).
- C9: Giving each thread a different exploration policy (here ε-greedy with ε sampled periodically) helps robustness and generally improves performance through better exploration [A1, A2, A3] (Sec. 4, pp. 3-4).
- C10: Parallel actor-learners give a training-time reduction roughly linear in their number [A1, A2] (Sec. 4, p. 3).
- C11: Shared-statistics RMSProp tends to be more robust to learning rate and initialisation than per-thread RMSProp, which is more robust than momentum SGD (n-step Q and A3C on Breakout, Beamrider, Seaquest, Space Invaders, 50 runs each) [A1, A2, A3, A6, A10] (Sec. 7, p. 11, Fig. S5, p. 15).
- C12: Average speed-up to a fixed reference score over seven Atari games (Beamrider, Breakout, Enduro, Pong, Q*bert, Seaquest, Space Invaders) with 1, 2, 4, 8, 16 threads: one-step Q 1.0, 3.0, 6.3, 13.3, 24.1; one-step Sarsa 1.0, 2.8, 5.9, 13.1, 22.1; n-step Q 1.0, 2.7, 5.9, 10.7, 17.2; A3C 1.0, 2.1, 3.7, 6.9, 12.5 [A1, A2, A3, A4, A6, A10, A11] (Table 2, p. 6, Sec. 5.5, p. 6).
- C13: One-step Q-learning and Sarsa show superlinear speed-ups and often need less data to reach a score with more threads; the authors believe parallel threads reduce the bias of one-step methods [A1, A2, A3, A4, A5, A6, A10] (Sec. 5.5, p. 6, Fig. 3, p. 8).
- C14: For each method and game there is usually a range of learning rates giving good scores, and almost no zero scores inside it, so all four methods are fairly robust to learning rate and initial weights and do not collapse or diverge once learning (five Atari games, 50 learning rates and initialisations) [A1, A2, A3, A4, A6, A10, A11] (Sec. 5.6, p. 7, Fig. 2, p. 7, Fig. S11, p. 18).
- C15: On TORCS from RGB frames, A3C is the best of the four methods, reaching roughly 75% to 90% of a human tester's score on all four car-speed and opponent settings in about 12 hours of training; n-step Q and A3C learn better policies much faster than one-step methods [A1, A2, A3, A4, A5, A10, A11] (Sec. 5.2, pp. 5-6, Fig. S6, p. 15).
- C16: On the MuJoCo continuous-control tasks, A3C found good solutions in under 24 hours, typically in a few hours, from physical state or (pendulum, pointmass2D, gripper) from pixels, on CPU only; no baseline is compared [A1, A2, A9, A10] (Sec. 5.3, p. 6, Sec. 9, pp. 12-13).
- C17: On most MuJoCo tasks a wide range of learning rates drawn from LogUniform(1e-5, 1e-1) gives good performance [A1, A2, A9, A10] (Fig. S7, p. 16, Sec. 9, p. 13).
- C18: An A3C LSTM agent with only 84×84 RGB input scores about 50 on Labyrinth's randomly generated mazes (apples +1, portals +10, 60 s episodes), showing a reasonable exploration strategy [A1, A2, A10, A11] (Sec. 5.4, p. 6).

## Implementation notes

- The entropy bonus is β = 0.01 on Atari and TORCS and the continuous-case cost multiplier 1e-4 on every MuJoCo task, where it is on the Gaussian's differential entropy (source: Sec. 8, p. 12, Sec. 9, p. 13).
- The 57-game learning rate and gradient-norm clipping values, t_max and the thread count for that run are not stated beyond "16 CPU cores" (source: Sec. 5.1, p. 5, Sec. 8, p. 12; Sec. 8 states its settings for the subset and TORCS experiments only).
- Gradient clipping is by norm, and the relative weight of the value loss is not stated (source: Sec. 5.1, p. 5, Alg. S3, p. 14).
- The RMSProp update is the non-centred one, g = αg + (1 − α)Δθ², θ ← θ − ηΔθ/√(g + ε); ε is not given (source: Eq. 1, p. 4, Sec. 7, p. 11).
- Alg. S3 bootstraps with V(s_t) when the segment ends at a non-terminal state and uses 0 at terminal states; each thread syncs its local copy of the weights before each segment (source: Alg. S3, p. 14).
- In MuJoCo each episode is one update, without bootstrapping, since episodes are at most several hundred steps (source: Sec. 9, p. 12).
- Videos: TORCS https://youtu.be/0xo1Ldx3L5Q, MuJoCo https://youtu.be/Ajjc08-iPx8, Labyrinth https://youtu.be/nMR5mjCFZCw (source: Sec. 5.2-5.4, p. 6).
- For a modern synchronous learner, "A2C" is the usual name for the synchronous variant, which is not in this paper; [[schulman2017proximal#C16]] reports it did the same or better in their tests (source: [[schulman2017proximal]]).

## Limitations / open questions

- The entropy bonus (C8) and the per-thread exploration diversity (C9) are stated as findings without an ablation in the paper.
- The five-game curves average the best runs out of 50 learning-rate draws, against fixed hyperparameters for DQN, so Fig. 1 favours the asynchronous methods in an unmatched way (Fig. 1, p. 5).
- The comparison in Table 1 differs in hardware and training time per method (CPU vs GPU, 1 to 8 days), and does not report frames or samples consumed (Table 1, p. 5).
- Experience replay might still improve data efficiency by reusing old data; GAE and other advantage estimates might improve A3C; both are left open (Sec. 6, p. 7).
- Hyperparameters and architectures differ between experiment groups: the Sec. 8 network (16 and 32 filters, 256 units, from Mnih et al. 2013) is not the one named for the 57-game runs (Mnih et al. 2015) (Sec. 5.1, p. 5, Sec. 8, p. 12).
- Open question (reader's observation): Table 1 gives Prioritized DQN a mean of 463.6% and a median of 127.6%, while [[schaul2016prioritized]]'s note has 550.9% and 127.6% for proportional prioritized Double DQN on 57 games with human starts; the version of that paper or the evaluation behind 463.6% was not checked.
- Table 1 and the text differ in baseline training time: the table says 8 days on GPU, the text 8 to 10 days (p. 5).
- Rewards and performance on MuJoCo are not comparable with Lillicrap et al. for most tasks because the contact model changed (Sec. 9, p. 12).
- Open question: C12 measures wall-clock speed-up on one machine; how it extends to more than 16 threads or to GPU learners is not tested here.

## Related

- uses [[mnih2015human]]: Atari preprocessing and the DQN architecture, and DQN as a baseline.
- related [[schulman2017proximal]]: its A2C is the synchronous variant, and [[schulman2017proximal#C16]] reports it matched or beat A3C.
- related [[schulman2016generalized]]: the advantage estimator this paper names as a possible improvement to A3C (Sec. 6).
- related [[espeholt2018impala]]: a later distributed actor-learner design that compares against A3C.
- related [[jaderberg2017population]]: its RL members are A3C-style agents, with learning rate and entropy cost among the hyperparameters population based training tunes.
- uses [[nair2015massively]]: Gorila's scores are a baseline in Table 1, and its distributed parameter-server design is the contrast to threads on one machine.
- uses [[vanhasselt2016double]]: Double DQN scores are a baseline, and its training and evaluation protocol is largely followed (Sec. 5.1).
- uses [[wang2016dueling]]: Dueling Double DQN scores are a baseline in Table 1.
- uses [[schaul2016prioritized]]: Prioritized DQN scores are a baseline in Table 1.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

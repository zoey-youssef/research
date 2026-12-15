---
id: burda2019exploration
title: "Exploration by Random Network Distillation"
authors: [Yuri Burda, Harrison Edwards, Amos Storkey, Oleg Klimov]
year: 2019
venue: ICLR 2019 (read as arXiv v1)
url: https://arxiv.org/abs/1810.12894
arxiv: 1810.12894
doi:
pdf_sha256: 07ceae9300d9ba5871578e0e720b1cb3bec5c4d0aa894f9ee442f9e107761366
tags: [exploration, intrinsic-motivation, random-network-distillation, atari, montezumas-revenge, sparse-reward, ppo, sticky-actions]
area: exploration
area2: rl-algorithms
status: read
read: 2026-12-08
---

# Exploration by Random Network Distillation

<!-- Read from arXiv v1 (17 PDF pages): main text pp. 1-10, references pp. 11-13, appendix A pp. 14-17. Linked videos and code were not read. -->

## TL;DR

RND rewards the agent with the error of a trained network predicting a fixed random network's
features of the observation, and gives that intrinsic reward its own PPO value head. With sticky
actions it reaches 8,152 on Montezuma's Revenge, but finds no positive reward on Pitfall!.

## Problem

RL works with dense rewards but tends to fail when they are sparse (Sec. 1, p. 1). Count, pseudo-count
and prediction-gain bonuses are hard to scale to many parallel environments (Sec. 1, p. 2), and
forward-dynamics error is drawn to stochastic transitions (the "noisy TV" problem, Sec. 2.2.1, p. 4).
Without demonstrations or emulator-state access, the best methods found about half the rooms of
Montezuma's Revenge (Sec. 1, p. 2).

## Method

### Setup

- Input: Atari frames, grey-scaled and resized to 84x84, 4-frame skip with max, sticky actions with
  probability 0.25, extrinsic reward clipped to [-1, 1], at most 18K frames per episode, no
  terminal on loss of life, no random starts (Table 2, p. 15). The policy sees 4 stacked frames
  scaled to [0, 1]; target and predictor see 1 frame (Table 3, Table 4, p. 15).
- Needs nothing from the environment beyond observations, rewards and episode ends; no
  demonstrations and no emulator state (Abstract, p. 1).

### Architecture and sizes

- Target network f: observation to R^k, randomly initialised and frozen. Predictor f-hat of the
  same output size, trained on the agent's data (Sec. 2.2, p. 3).
- Two policies: CNN and RNN (GRU), both with the convolutional encoder of the DQN paper, sized to
  have closely matching parameter counts; target and predictor use the same encoder plus dense
  layers (App. A.5, p. 16). k and layer widths: in the released code only.
- PPO with two value heads, V_E and V_I, summed into V (Sec. 2.3, pp. 4-5).

### Objective

- Intrinsic reward i_t = ||f-hat(s_{t+1}) - f(s_{t+1})||^2; the predictor minimises the same error
  (Alg. 1, p. 14, Sec. 2.2, p. 3).
- Extrinsic returns are episodic and intrinsic returns non-episodic (not cut at "game over"), each
  with its own value head and discount; advantages are summed (Sec. 2.3, pp. 4-5, Alg. 1, p. 14).
- Advantage coefficients: extrinsic 2, intrinsic 1; gamma_E 0.999, gamma_I 0.99; GAE lambda 0.95;
  entropy coefficient 0.001; clip range [0.9, 1.1] (Table 5, p. 15).
- The intrinsic reward is divided by a running estimate of the standard deviation of intrinsic
  returns and is not clipped (Sec. 2.4, p. 5, Table 2, p. 15).
- Target and predictor inputs are whitened with running mean and standard deviation and clipped to
  [-5, 5]; the statistics are initialised with a random agent; the policy input is not whitened
  (Sec. 2.4, p. 5).

### Training and compute

- Most experiments: 30K rollouts of length 128 in 128 parallel environments, 1.97 billion frames
  (Sec. 3, p. 5). 4 minibatches, 4 epochs, Adam, learning rate 1e-4 (Table 5, p. 15).
- The predictor trains on a random 0.25 of the experience at 128 environments (0.125 at 256,
  0.03125 at 1,024), holding its effective batch at that of 32 environments (App. A.4, p. 15).
- Seeds per figure: Fig. 2: 10; Fig. 3, 4, 6, 8, 9: 5; Fig. 5: 10; Fig. 7: 3; shading is the
  standard error (Table 6, p. 17).
- Hardware and wall-clock time: not stated.

### Design choices

- A deterministic target that the predictor class can represent removes the stochasticity and
  misspecification sources of prediction error (Sec. 2.2.1, pp. 3-4); against forward dynamics: C9.
- Non-episodic intrinsic returns (C2, C3).
- Two value heads: required to mix episodic and non-episodic streams; no gain over one head when
  both are episodic (C4).
- gamma_E 0.999 with gamma_I 0.99 (C5).
- Observation normalisation, called "crucial" with a frozen target; no ablation (Sec. 2.4, p. 5).
- Many parallel environments with the predictor's batch held fixed (C6).

## Assumptions

- A1: Atari 2600 with Table 2's preprocessing, including sticky actions with probability 0.25 and an
  18K-frame episode cap (Table 2, p. 15)
- A2: observations are images in which the novelty that matters changes what the predictor can
  predict of a random embedding (reader's inference, Sec. 2.2, p. 3)
- A3: experience comes from many parallel copies of a simulator, on the order of billions of frames
  per game (Sec. 3, p. 5)
- A4: PPO is the base learner, with the hyperparameters of Table 5 unless stated (App. A.4, p. 15)

## Claims

- C1: On MNIST, a predictor distilling a random network, trained on a mix of zeros and one other
  digit with a fixed total size, has test error on held-out examples of that digit that falls as
  its number of training examples grows (10 seeds) [] (Sec. 2.2, Fig. 2, p. 5, Table 6, p. 17)
- C2: On Montezuma's Revenge with intrinsic reward only (5 seeds), the non-episodic agents find more
  rooms and score more than the episodic one (gamma_I 0.99); non-episodic gamma_I 0.999 finds more
  rooms than 0.99, one run reaching 21 rooms, and 4 of its 5 runs reach a best return of 6,700
  [A1, A3, A4] (Sec. 3.1, p. 6, Fig. 3, p. 5)
- C3: With extrinsic reward and gamma_I = gamma_E = 0.99 on Montezuma's Revenge (5 seeds),
  non-episodic intrinsic with episodic extrinsic reward finds more rooms than both streams
  episodic, with similar mean return; the difference is larger for RNN than for CNN policies
  [A1, A3, A4] (Sec. 3.2, Fig. 4, p. 6)
- C4: In the all-episodic setting two value heads showed no benefit over one head on the combined
  return, contrary to the authors' expectation [A1, A4] (Sec. 3.2, Fig. 4, p. 6)
- C5: On Montezuma's Revenge, raising gamma_E from 0.99 to 0.999 at gamma_I 0.99 greatly improves
  return, and also raising gamma_I to 0.999 hurts. CNN policy; 5 seeds per footnote 1 but 10 per
  Table 6; the authors say these runs used an earlier code version and that results on this game are
  dominated by outliers [A1, A3, A4] (Sec. 3.3, Fig. 5, p. 7, footnote 1, p. 8, Table 6, p. 17)
- C6: On Montezuma's Revenge, 32, 128 and 1,024 parallel environments (0.5, 2 and 16B frames at an
  equal number of updates; 5 seeds) give higher mean return with more environments, for CNN and
  RNN policies; the effect seems to saturate earlier for the CNN [A1, A3, A4] (Sec. 3.4, Fig. 6, p. 7)
- C7: Longer or larger RNN runs on Montezuma's Revenge: 32 environments reach mean return 7,570 after
  1.6B frames, one run visiting all 24 rooms of level 1 and passing it once (best return 17,500);
  1,024 environments end at mean return 10,070, one run having mean return 14,415 [A1, A3, A4]
  (Sec. 3.4, p. 7)
- C8: Final mean training return of RNN policies at gamma_E 0.999 (3 seeds), RND / PPO / forward
  dynamics: Gravitar 3,906 / 3,426 / 3,371; Montezuma's Revenge 8,152 / 2,497 / 400; Pitfall!
  -3 / 0 / 0; Private Eye 8,666 / 105 / 33; Solaris 3,282 / 3,387 / 3,246; Venture
  1,859 / 0 / 1,712. Listed beside them, previous best: 2,209, 3,700, 0, 15,806, 12,380, 1,813;
  average human: 3,351, 4,753, 6,464, 69,571, 12,327, 1,188. The frame budget is not stated for
  Table 1; the default for most experiments is 1.97B frames [A1, A3, A4]
  (Sec. 3, p. 5, Sec. 3.6, Table 1, p. 9, Fig. 7, p. 8, Table 6, p. 17)
- C9: The paper, citing Fig. 7, reports the forward-dynamics bonus significantly worse than RND on
  Montezuma's Revenge, Private Eye and Solaris and similar on Venture, Pitfall! and Gravitar (its
  text says "the same CNN policy" but Fig. 7 is labelled RNN, see Limitations; Table 1 has Solaris
  at 3,246 against RND's 3,282). On Montezuma's Revenge at convergence the agent oscillates between
  two rooms, where sticky actions make the room transition irreducibly unpredictable (the noisy-TV
  problem); the authors report similar behaviour in Private Eye and Pitfall! [A1, A4]
  (Sec. 3.6, Fig. 7, p. 8, p. 9)
- C10: With RNN policies, RND is above the listed previous best on Gravitar, Montezuma's Revenge and
  Venture, and above average human on those three; on Gravitar it does not consistently exceed PPO,
  on Solaris it is comparable to PPO, and on Private Eye it exceeds PPO but not the previous best
  (budget not stated for these runs; default 1.97B frames) [A1, A3, A4] (Sec. 3, p. 5, Sec. 3.6,
  p. 8, Table 1, p. 9)
- C11: On Pitfall! neither RND nor PPO finds any positive reward (budget not stated for these runs;
  default 1.97B frames) [A1, A3, A4] (Sec. 3, p. 5, Sec. 3.6, p. 8, Table 1, p. 9)
- C12: The authors say RND achieves better than average human score on Montezuma's Revenge without
  demonstrations or access to the underlying state, to their knowledge the first to do so, and
  occasionally completes level 1; the best agent often finds 22 of its 24 rooms [A1, A3, A4]
  (Abstract, p. 1, Sec. 1, p. 2)
- C13: Pure exploration (no extrinsic reward) consistently finds more than half the rooms of
  Montezuma's Revenge [A1, A3, A4] (Sec. 1, p. 2)
- C14: With the CNN policy at gamma_E 0.999, a bonus from autoencoder reconstruction error does worse
  than RND on Montezuma's Revenge but better than plain PPO (5 seeds) [A1, A3, A4]
  (Fig. 8, App. A.6, p. 16)
- C15: With CNN policies (5 seeds), RND significantly outperforms PPO on Montezuma's Revenge, Private
  Eye and Venture; the paper also says RNN policies beat CNN ones across games more often than the
  reverse (budget not stated for Fig. 9; default 1.97B frames) [A1, A3, A4]
  (Sec. 3, p. 5, Fig. 9, p. 17, Sec. 3.5, p. 8)
- C16: On Montezuma's Revenge, RNN policies are worse than CNN ones at gamma_E 0.99 but better at
  every scale at gamma_E 0.999 [A1, A3, A4] (Sec. 3.5, pp. 7-8)
- C17: Failure mode: after collecting the extrinsic rewards it can get reliably, the agent keeps
  interacting with dangerous objects (jumping over a skull, laser gates, disappearing bridges), also
  seen in Pitfall!; a qualitative observation [A1] (Sec. 3.7, p. 9)
- C18: RND handles local exploration (such as whether to interact with an object) but not global
  exploration over long horizons: on Montezuma's Revenge level 1 it rarely saves keys for the final
  two doors, getting too little intrinsic reward for doing so [A1] (Sec. 5, p. 10)
- C19: The bonus needs one forward pass of a network on a batch of experience and can be used with any
  policy optimisation algorithm [] (Sec. 1, p. 2)

## Implementation notes

- Observation statistics are updated from random-agent steps before training and then from each
  rollout batch; reward statistics from each intrinsic reward (source: Alg. 1, App. A.2, p. 14).
- The number of initial random steps M, the output size k and the dense layers are not in the paper
  (source: App. A.2, p. 14, App. A.5, p. 16, which point to the authors' code; not read here).
- Table 5's default policy is the CNN, while Table 1 summarises the RNN runs (source: Table 5, p. 15,
  Sec. 3.6, p. 8).
- The scores are mean training episode returns at the end of training, not a separate evaluation
  phase (source: Table 1, p. 9, which says "final training performance" in the text above it).
- Table 1's runs were probably at the default 1.97B frames: Fig. 7's axis runs to about 480K updates,
  which is 30,000 rollouts x 4 epochs x 4 minibatches (source: assumption, from Fig. 7, p. 8 and
  Table 5, p. 15).
- 1.97B frames is 30,000 x 128 steps x 128 environments x 4-frame skip (source: assumption, arithmetic
  on Sec. 3, p. 5 and Table 2, p. 15).

## Limitations / open questions

- Global exploration is out of reach (Sec. 5, p. 10).
- Table 1 has 3 seeds per method and no spread; the previous-best row comes from other papers under
  their own protocols and budgets (Table 1, p. 9, Table 6, p. 17).
- Footnote 1 reports a large discrepancy when 10 seeds were run for a setting averaged over 5,
  attributes it partly to outliers and an earlier code version, and says later work should compare
  with the Fig. 6 results (footnote 1, p. 8).
- Internal inconsistencies: footnote 1 gives 5 seeds for Fig. 5 and 10 for the rerun "for Figure 6",
  while Table 6 gives 10 for Fig. 5 and 5 for Fig. 6 (footnote 1, p. 8, Table 6, p. 17); the
  forward-dynamics paragraph cites Fig. 7 (RNN policies) but says "the same CNN policy" (p. 9).
- Sec. 3.3 notes that gamma_I 0.999 hurting is at odds with Fig. 3, where it did not (p. 7).
- Open question: the bonus's value for observations whose novelty is irrelevant to the task (a
  changing background) is not tested.

## Related

- related [[badia2020agent57]]: its NGU base uses RND as the long-term novelty factor of its
  intrinsic reward, and keeps intrinsic and extrinsic values apart with two networks.
- uses [[machado2018revisiting]]: follows its sticky-actions recommendation (App. A.3, p. 14).
- related [[gan2020noisy]]: reuses RND's two value heads and normalised intrinsic reward, and takes RND
  as a baseline for an auditory-event bonus.
- related [[aytar2018youtube]]: reaches higher Montezuma's Revenge and Pitfall! scores with
  demonstration videos and without sticky actions, so the numbers don't compare directly.
- related [[hester2018demonstrations]]: gets positive reward on Pitfall! using human demonstrations,
  where RND here finds none.

## Experiments

<!-- kb:begin experiments -->
- [2026-12-15-gunbird-gamma](../../experiments/2026-12-15-gunbird-gamma/plan.md) (proposed): tests C16
<!-- kb:end experiments -->

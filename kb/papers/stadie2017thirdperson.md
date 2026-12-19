---
id: stadie2017thirdperson
title: "Third-Person Imitation Learning"
authors: [Bradly C. Stadie, Pieter Abbeel, Ilya Sutskever]
year: 2017
venue: ICLR 2017 conference paper (read as arXiv v2)
url: https://arxiv.org/abs/1703.01703
arxiv: 1703.01703
doi:
pdf_sha256: 8157b27b07b5dbd0d04e781e4a47a2c5367602ad5683d259b46c66dc921faf80
tags: [third-person-imitation, imitation-learning, adversarial-imitation, gail, domain-confusion, gradient-reversal, viewpoint]
area: cross-domain-transfer
area2: imitation-from-video
status: read
read: 2026-12-19
---

# Third-Person Imitation Learning

<!-- Read from arXiv v2 (2019-09-22; its arXiv comment says only the abstract changed), 16 PDF
pages, all read (pp. 11-14 hold references). Figure values are read off 270 dpi crops. -->

## TL;DR

An agent learns a task from image demonstrations seen in a different environment (viewpoint,
colour, arm length), with GAIL whose discriminator features are made domain-agnostic by gradient
reversal. It works on three simple MuJoCo tasks, where domain confusion proves essential.

## Problem

Inverse RL and imitation usually assume first-person demonstrations, in the learner's own
observation space. A plain GAIL discriminator would instead separate expert from learner by the
difference between their environments (Sec. 1, p. 1; Sec. 5.1, p. 4).

## Method

### Setup

- Two MDPs, the expert's and the learner's. Demonstrations are image observation sequences from the
  expert environment; no reward, no actions, no state correspondence (Sec. 4, p. 4; Abstract).
- The expert-domain set holds both successful and failed rollouts; the learner's on-policy rollouts
  are the non-expert, novice-domain class (Sec. 5.1, p. 5; Alg. 1, p. 7).
- Environments (MuJoCo): pointmass (target colour and camera angle differ), 2-DOF reacher (camera
  angle, arm length, target colour), inverted pendulum (pole colour only) (Sec. 6.1, p. 7).

### Architecture and sizes

- Shared feature extractor on 50x50 RGB images: 2 convolutional layers, each with max-pooling of
  size 2, described as "5 filters of size 3 each" (App. B, p. 16).
- Class head (expert against non-expert) on the features of o_t and o_{t+4} concatenated; domain
  head on the features of o_t. Each head: two layers of 128, a 2-unit layer and softmax
  (Fig. 2, p. 6; App. B, p. 16).
- Policy trained with TRPO from rllab (App. B, p. 16).

### Objective

- Cross-entropy of the class head plus λ times cross-entropy of the domain head, with a gradient
  reversal layer between the features and the domain head (Eq. 5, p. 5; Alg. 1, p. 7).
- Policy reward from the class head's probability that (o_t, o_{t+4}) came from the expert
  (Alg. 1, p. 7); the text writes it as -log D_R (Sec. 5.2, p. 6).

### Training and compute

- Alternating discriminator and policy updates; Adam at learning rate 0.001 for the discriminator
  (Sec. 5.2, p. 6; App. B, p. 16).
- Curves run 10 to 30 iterations (Fig. 3, Fig. 5, p. 8); those of Fig. 3 are averaged over 5 trials.
- Demonstration counts, batch sizes, rollouts per iteration, hardware and time: not stated.

### Design choices

- Domain confusion on the discriminator's features (Sec. 5.1, p. 5; C3, C4).
- Two frames, t and t+n with n = 4, because a single image says little about progress (p. 5; C5, C6).
- Failed demonstrations in the expert domain, so the class signal is not only the domain (p. 5).
  No ablation.

## Assumptions

- A1: The demonstrator and the learner act in different environments (two MDPs) with the same task goal (Sec. 4, p. 4)
- A2: Demonstrations are raw image sequences without actions or a correspondence to learner states (Abstract, Sec. 4, p. 4)
- A3: Both successful and failed rollouts are available from the demonstrator's environment (Sec. 5.1, p. 5)
- A4: The learner can interact with its own environment and be trained by reinforcement learning on the learned reward (Sec. 5.2, p. 6)
- A5: The environments differ only in camera angle, colours and arm length, in MuJoCo reaching and balancing tasks (Sec. 6.1, p. 7)
- A6: Features with the domain removed still hold what separates expert from non-expert behaviour (reader's inference, Sec. 6.1, p. 7, Sec. 6.2, p. 9)
- A7: Episodes run for a fixed horizon and do not end when the pendulum falls (Sec. 6.1, pp. 7-8)

## Claims

- C1: Third-person imitation recovers reasonable policies on the pointmass, reacher and pendulum tasks from third-person image demonstrations without correspondences [A1, A2, A3, A4, A5, A6, A7] (Sec. 6.2, p. 8, Fig. 3, p. 8).
- C2: Training is quite unstable at first, because domain confusion disrupts the learned cost, and after several iterations the spread of the reward shrinks substantially [A1, A2, A3, A4, A5, A6] (Sec. 6.2, p. 8, Fig. 3, p. 8).
- C3: The features used are domain-agnostic; read off Fig. 4 (domain classification accuracy axis), accuracy in the later iterations is roughly 0.4 to 0.7, after starting near 0.95 on reacher [A1, A2, A3, A5] (Fig. 4, p. 8, Sec. 6.2, p. 8).
- C4: Domain confusion is essential for strong performance in all three tasks, compared with the same method without it, with or without the two-frame input [A1, A2, A3, A4, A5, A6, A7] (Fig. 5, p. 8, Sec. 6.2, p. 8).
- C5: Adding the second time step to the input only marginally improves the results [A1, A2, A3, A4, A5] (Fig. 5, p. 8, Sec. 6.2, p. 8).
- C6: The domain-confusion weight λ has a middle optimum: too low gives slower learning and features that are not invariant, too high destroys information and no accurate cost can be recovered; read off Fig. 6 (reward against λ), the best λ is about 0.1 on reacher, 0.15 on pendulum and 0.2 on point [A1, A2, A3, A4, A5, A6] (Fig. 6, p. 9, Sec. 6.2, p. 9).
- C7: No look-ahead n is optimal on every task and n = 4 does well on all; too small a window shows little change and too large a one does worse than single frames; read off Fig. 7 (reward axis), peaks are near 6, 4 and 6 frames on reacher, pendulum and point [A1, A2, A3, A4, A5] (Fig. 7, p. 9, Sec. 6.2, p. 9).
- C8: Final reward falls as the camera-angle difference grows, fairly linearly on point and more noisily on reacher; read off Fig. 8 (reward axis), about -400 at 0° to -790 at 37° on point and -4.45 at 0° to a low of -6.2 at 16° on reacher (back to about -5.8 at the last point, about 17.6°), after 20 epochs [A1, A2, A3, A4, A5] (Fig. 8, p. 10).
- C9: First-person imitation (GAIL) outperforms third-person, which stays competitive; read off Fig. 9 (reward axis, last points), point is about -450 for RL on true state, -800 first-person and -1000 third-person, and reacher about -5.7, -5.2 and -6.6 [A1, A2, A3, A4, A5, A7] (Fig. 9, p. 10, Sec. 6.2, p. 11).
- C10: A policy trained on first-person data and applied in the third-person environment fails; read off Fig. 9 (reward axis), about -4400 at the last visible point marker (the legend hides the end of that curve) and -9.4 at the last reacher point; read off Fig. 12 (reward axis), about -4600 on point at iteration 10 [A1, A5] (Fig. 9, p. 10, Fig. 12, p. 15, Sec. 6.2, p. 11).
- C11: On the pendulum, also changing the camera angle left the domain-invariant representation too little information, since there is no target point, and the method failed [A1, A2, A5, A6] (Sec. 6.1, p. 7).

## Implementation notes

- "5 filters of size 3" is read as 5 channels of 3x3 kernels per layer (source: assumption).
- The final read-offs for the pendulum (Fig. 10, iteration 10) are about 45 RL, 38 first-person, 30 third-person and 20 first-person-on-third, with wide overlapping error bars (source: Fig. 10, p. 14).
- Authors' code: https://github.com/bstadie/third_person_im, not checked (source: Sec. 7, p. 11).

## Limitations / open questions

- Shown only on simple tasks with small visual differences; pixel-level reuse of features between policy and cost is left to future work (Sec. 7, p. 11).
- Internal inconsistencies: Fig. 1 says the point and reacher cameras differ by about 40°, while Fig. 8 sweeps only to about 18° on reacher (p. 2, p. 10); the inverted pendulum is called an inverted double pendulum on p. 9 and in the Fig. 10 panel titles; the text points to Fig. 9 for domain-agnostic features, which are shown in Fig. 4 (p. 8).
- Internal inconsistency: the last third-person point reward reads about -1000 in Fig. 9 and about -800 in Fig. 12 (p. 10, p. 15).
- Internal inconsistency: the text says too large a window does worse than single frames, but in Fig. 7 that holds only on the pendulum; at 20 frames reacher (about -6.52 against -6.62 at 0) and point (about -1310 against -1720) still beat 0 frames (p. 9).
- Curves for the ablations and baselines have no error bars in Fig. 5 and Fig. 9; per-curve variance is in App. A (p. 11, pp. 14-15).
- Open question: on the pendulum, is the first-person policy's "failure" real? Its curve rises and its error bars come near the third-person ones (Fig. 10, p. 14).
- Open question: with two domains that differ in more than looks, does removing domain information also remove what tells good behaviour from bad?

## Related

- uses [[ganin2016domain]]: takes the gradient reversal layer to make the discriminator's features domain-agnostic.
- related [[liu2018context]]: reports this method (TPIL) and GAIL at 0% success on its four harder simulated tasks, and translates viewpoints instead.
- related [[kim2020domain]]: finds TPIL succeeds with a 30° viewpoint offset and fails at 180°.
- related [[aytar2018youtube]]: reports that GAIL with domain confusion made no progress on long YouTube demonstrations.
- related [[tzeng2017adversarial]]: a parallel adversarial method for classification with untied encoders and a GAN loss; this paper instead borrows domain confusion from Tzeng et al. 2014 and gradient reversal from Ganin and Lempitsky (p. 2, p. 5).
- related [[gupta2017invariant]]: learns a shared state space from paired proxy-skill states, the supervision this method does without.
- related [[zakka2021xirl]]: rewards from action-free cross-embodiment video through a time-cycle embedding, without an adversary.
- related [[raychaudhuri2021crossdomain]]: cross-domain imitation from unpaired state-only demos, also with a domain-confused latent.
- related [[franzmeyer2022matters]]: matches selected expert-state features adversarially instead of removing domain information from images.
- related [[fickinger2022cross]]: cross-domain imitation by Gromov-Wasserstein distance, with no shared space.
- related (our setting, untested): learning a game from recordings in another look (port or version) with a domain-confused discriminator; our games differ far more than a camera angle, and the paper's tasks are tiny.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

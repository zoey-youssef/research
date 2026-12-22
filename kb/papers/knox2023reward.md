---
id: knox2023reward
title: Reward (Mis)design for Autonomous Driving
authors: [W. Bradley Knox, Alessandro Allievi, Holger Banzhaf, Felix Schmitt, Peter Stone]
year: 2023
venue: Artificial Intelligence 2023
url: https://arxiv.org/abs/2104.13906
arxiv: 2104.13906
doi: 10.1016/j.artint.2022.103829
pdf_sha256: f724822c0d44f8efea6f1816827d2ec377907a890bc00b43079999b0e7376323
tags: [reward-design, sanity-checks, reward-shaping, reward-hacking, preference-ordering, autonomous-driving]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Reward (Mis)design for Autonomous Driving

<!-- Read: the arXiv v2 (2022-03-11), all 27 pages. The journal version was not compared. -->

## TL;DR

Gives 8 sanity checks for a hand-made reward (4 that show a flaw, 4 that warn) and applies them to
published driving rewards, two of them by hand-computed returns. Of 9 rewards that allow it, 7 prefer
a certain crash halfway to never setting off. No training is run.

## Problem

Reward design gets little attention and there is no accepted way to judge a reward function apart
from training agents on it and looking at what they do, which mixes the reward with the learner
(Sec. 1, p. 1, Sec. 3, p. 3).

## Method

### Setup

- A reward function, or any trajectory-level utility, is judged by its formula and by hand-built
  abstract trajectories; no policy is trained (Sec. 2, pp. 2-3, App. C.1, p. 20).
- Survey: 19 publications on RL for autonomous driving, 10 of them "arbitrarily" designated
  "focus papers" whose reward,
  discount, time step and termination were collected, partly from the authors (Sec. 4, p. 4, App. A,
  pp. 15-19).

### Architecture and sizes

- The 8 checks (Table 1, p. 4). Failing one of 1-4 identifies a problem; 5-8 are warnings:
  1. unsafe reward shaping;
  2. the reward's preference order differs from people's;
  3. its risk tolerance, read at indifference points, differs from people's;
  4. loopholes that learned policies exploit;
  5. missing attributes;
  6. redundant (overlapping) attributes;
  7. trial-and-error design;
  8. incomplete statement of the problem (reward, termination, discount, step length).
- Preference check: for trajectories ranked by people, the returns must rank them the same way
  (Sec. 4.2, p. 6).
- Indifference check: for crash < idle < success, solve G(idle) = p·G(success) + (1-p)·G(crash)
  for p, and compare with a human value (Eq. 1, Sec. 4.3, p. 6; App. C, p. 20).
- Loophole check: estimate the return of a trajectory with the bad behaviour and of the same one
  minimally changed to remove it; if the bad one scores more, a loophole likely exists (Sec. 4.4, p. 8).

### Objective

- none

### Training and compute

- none

### Design choices

- Judge the reward with undiscounted returns: the paper takes discounting to be part of the solution,
  not of the problem, in episodic tasks (Sec. 4.2, p. 6).
- Shaping, if used, is kept apart from the true reward, and both returns are reported (Table 1, p. 4,
  Sec. 4.1, p. 5).
- A collision weight that grows as the policy improves is offered as temporary shaping, so that a
  strict true reward need not stop early learning; it is argued, not tested (Sec. 4.3, p. 7).
- Trial and error is acceptable for shaping terms, or when watching behaviour changes what the
  designer thinks the task's metric is (Sec. 4.5, p. 9).

## Assumptions

- A1: People (one person or a body of stakeholders) agree on which of two trajectories is better, and
  the reader of the reward knows that order (Sec. 4.2, p. 6).
- A2: The task is episodic and its problem statement is undiscounted, so returns are plain sums of
  reward (Sec. 4.2, p. 6).
- A3: The hand-built trajectories and the values assumed for them (speed, path length, time limit,
  events) stand for what each reward would really pay (App. C.1, p. 20).
- A4: The surveyed rewards and their details are as the authors report them, partly from private
  correspondence (App. A, p. 15).

## Claims

- C1: Of 19 surveyed driving-RL publications the authors are confident 13 shape the reward, 2 more
  arguably do and 4 do not [A4] (Sec. 4.1, p. 5, App. B, p. 19).
- C2: None of the 8 focus papers that shape the reward described how the shaping is separated from the
  true reward, or discussed policy invariance or another safety guarantee; 2 acknowledged shaping and
  1 of those discussed its bad effects [A4] (Sec. 4.1, pp. 5-6).
- C3: Of the 9 focus rewards for which both returns can be estimated, 7 give a drive that crashes
  halfway a higher return than staying parked, and 2 do not [A1, A2, A3, A4] (Sec. 4.2, p. 6,
  Fig. 3, p. 7).
- C4: None of those 9 rewards demands driving as safe as a legally drunk US 16 to 17 year old's; the
  most risk-averse one would accept a policy that crashes about 2000 times as often. The authors call
  the human figures "very rough bounds" on society's indifference point, and the drunk driver's is a
  rough estimate from a 37x risk factor. One of the 9 is a racing game, which they say real-world
  standards should not judge [A1, A2, A3, A4] (Sec. 4.3, Fig. 3, p. 7).
- C5: A progress reward that pays equal amounts for equal distances gives the same expected value to
  a policy that always stops halfway and to one that arrives half the time and otherwise never starts;
  the authors say the two do not seem equivalent and that they would prefer the second [A1, A2]
  (Sec. 5.2, p. 10).
- C6: The authors found no blatantly catastrophic loophole in the driving-RL literature, and suggest
  this may be because trial-and-error design removes them; they do give one learned loophole there,
  the limitation Jaritz et al. discussed [A4] (Sec. 4.4, p. 8).
- C7: All 8 publications whose authors described their design process used a linear reward and tuned
  weights or attributes by trial and error until the agent did well [A4] (Sec. 4.5, p. 9).
- C8: Only 1 of the 10 focus papers stated reward, discount, termination and step length in full [A4]
  (Sec. 4.5, p. 9).

## Implementation notes

- Indifference point as a probability: p = (G(idle) - G(crash)) / (G(success) - G(crash)), valid when
  crash < idle < success (source: App. C.2, p. 21).
- Driving only: km per collision at p is (p/(1-p) + 0.5) × path length (source: App. C, p. 20).
- Outside driving, choose as "idle" whatever safe default can be had for certain, and as the other two
  the good and bad results of a risky departure from it (source: Sec. 4.3, p. 6).
- A game example the paper gives for that triple: die on the time limit while chasing points, finish
  without the extra points, finish with them (source: Sec. 4.3, p. 6).

## Limitations / open questions

- A failed preference comparison does not by itself say how severe the flaw is, though severity is
  implied when one trajectory is strongly preferred (Sec. 4.2, p. 6).
- The checks were applied to driving only; the authors list other tasks as future work (Sec. 6, p. 11).
- The returns are estimates from assumed trajectories, not from runs; the authors expect other
  assumptions would not change the qualitative results, without testing that (App. C, p. 20).
- One may argue that penalising collisions enough to pass check 3 traps learning in not moving; the
  paper answers by argument, with no experiment (Sec. 4.3, p. 7).
- Passing all checks is not claimed to make a reward right; the paper does not claim to solve reward
  design (Sec. 1, p. 2).
- Open question: how to apply check 3 when discounting is what training really optimises; the paper
  sets discounting aside (A2).

## Related

- related [[pan2022effects]]: measures what happens when a misspecified reward is optimised, which
  these checks try to catch before training.
- related [[ng1999policy]]: the potential-based form, the main safe shaping method of check 1.
- related [[skalse2022defining]]: a formal account of when a proxy reward can be hacked.
- related [[christiano2017deep]]: learning the reward from preferences instead of writing it, which
  the paper names as an alternative the checks can partly evaluate (Sec. 5.4, p. 11).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

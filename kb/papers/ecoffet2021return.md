---
id: ecoffet2021return
title: "First return, then explore"
authors: [Adrien Ecoffet, Joost Huizinga, Joel Lehman, Kenneth O. Stanley, Jeff Clune]
year: 2021
venue: Nature 590, 580-586, 2021 (read as arXiv v6 preprint)
url: https://arxiv.org/abs/2004.12919
arxiv: 2004.12919
doi: 10.1038/s41586-020-03157-9
pdf_sha256: e293b9f72b0ed95277eb356ff543db8011ede976ba07e628cf2fa81e16a027f3
tags: [exploration, go-explore, atari, montezumas-revenge, pitfall, state-restore, goal-conditioned, learning-from-demonstrations, robotics, sticky-actions]
area: exploration
area2: rl-algorithms
status: read
read: 2026-12-08
---

# First return, then explore

<!-- Read from arXiv v6 (47 PDF pages): main text pp. 1-12, references pp. 12-15 and 22-23 (pp. 13-14 as text), Methods pp. 16-22, Extended Data pp. 24-33, Supplementary Information pp. 34-47. The authors' note (p. 1) says the published Nature version is updated; it was not read, nor were the videos or code. Both are cited by page. -->

## TL;DR

Go-Explore archives visited cells, returns to one (restoring simulator state, or by a goal-conditioned
policy), then explores. With restores plus learning from its own demonstrations it beats average human
on 11 hard or unsolved Atari games under sticky actions (Montezuma 43,791, Pitfall! 6,954).

## Problem

RL struggles with sparse and deceptive rewards. The authors hypothesise two causes: "detachment"
(losing track of how to reach promising areas) and "derailment" (exploratory noise preventing a
return to a state before exploring from it) (p. 2, pp. 34-36).

## Method

### Setup

- Atari through OpenAI Gym: sticky actions, 400K-frame episode limit (Gym default), episode ends when
  all lives are lost, action repeat 4, max pool over 2 frames (4 for Gravitar and Venture) (p. 31).
  For the exploration phase only the length limit, end of episode and action repeat apply (p. 31).
- A simulated Fetch arm (MuJoCo) must put an object in one of four shelves, two behind latched doors;
  reward only on success in the target shelf; all nine joints controlled (p. 8, Fig. 4, p. 9).
- Frame counts are raw Atari frames (p. 20).

### Architecture and sizes

- **Archive.** States grouped into cells; a cell keeps one state and its trajectory, replaced by a
  better one (for example higher-scoring or shorter) (p. 3, Fig. 1, p. 4).
- **Downscaled cells (no domain knowledge).** Greyscale, area resize to w <= 160, h <= 210, d <= 255
  pixel levels; w, h, d re-optimised from a sample of up to 10,000 recent frames to maximise
  normalised cell-use entropy divided by a penalty for missing a target cell count (Eq. 1-3,
  pp. 16-17).
- **Domain-knowledge cells.** Pitfall!: room (of 255) and discretised x, y; Montezuma's Revenge: also
  keys held (with the room where found) and level; read from pixels by small hand-written
  classifiers, not RAM (p. 17). Robotics: gripper position in 0.5 m voxels, touch and grasp flags,
  object in target, door and latch positions, from MuJoCo's internal state (pp. 17-18).
- **Selection.** Probability proportional to a weight W = 1 / sqrt(C_seen + 1) (policy-based:
  1 / (0.5 C_steps + 1)); Montezuma's with domain knowledge also weights horizontal neighbours,
  keys and level (Eq. 4-5, p. 18, p. 31).
- **Explore step.** Random actions for 100 steps (robotics 30) or until episode end, repeating the
  previous action with probability 95% (robotics 90%); cells chosen in batches of 100 (p. 18).
- **Robustification.** Modified "backward algorithm": start near a demonstration's end, run PPO,
  move the start earlier as performance matches; 10 demonstrations from 10 different exploration
  runs (shortest among the highest-scoring end-of-episode trajectories) plus a virtual one from the
  game start, with self-imitation learning (SIL) (p. 31, pp. 43-44).
- **Atari policy.** 4 RGB frames at 80x105 (12 channels), 3 conv layers (64, 128, 128), FC 800,
  GRU 800 (p. 24).
- **Policy-based Go-Explore.** A goal-conditioned PPO policy follows the archived trajectory cell by
  cell (soft order, window of 10), then explores by sampling the policy towards new goals or by
  random actions; entropy rises when stuck; includes SIL (pp. 20-22).

### Objective

- Exploration phase: no learned parameters in the restore variant (p. 3).
- Robustification and policy-based: PPO with value, entropy, L2 and SIL terms (Eq. 7-16, pp. 41-42).
  Rewards are rescaled so the demonstrations' mean absolute value is 10, not clipped (Eq. 17-18,
  p. 44). Policy-based: environment reward clipped to [-2, 2] plus trajectory rewards 1 per sub-goal
  and 3 at the last cell (pp. 20-21).
- Discount 0.999 (robustification, Atari), 0.99 (robotics, policy-based) (p. 31).

### Training and compute

- Downscaled Atari: exploration 2B frames (extended to 5B for Pitfall! and Skiing, 15B for Private
  Eye), demonstrations always taken at 2B; robustification 10B (Solaris 20B). Domain knowledge:
  exploration 1B, robustification 10B (Pitfall! 15B). Robotics exploration 20M (p. 20).
- 30B frames in total per game for the downscaled variant (40B Solaris), against Agent57's 100B (p. 45).
- Runs averaged: exploration, 50 (11 focus games), 5 (others), 100 (domain knowledge);
  robustification, 5 (downscaled), 10 (domain knowledge) (p. 19).
- Machines: exploration run, 1 with 44 CPUs and 96 GB; robustification, 8 each with 11 CPUs and
  1 GPU; policy-based, 16 each with 11 CPUs and 1 GPU (p. 46).
- Robustification Atari: 256 actors plus 16 SIL actors, 128 steps per batch (p. 31).

### Design choices

- Return before exploring, by restore or policy, against derailment and detachment; count-based
  intrinsic-motivation control in robotics (C8).
- Domain-knowledge cells (C5, C6); neighbour-aware selection helps Montezuma's Revenge much and
  Pitfall! little (p. 8).
- Sampling the goal-conditioned policy rather than random actions (C10).
- Reward scaling instead of clipping, so Pitfall! and Skiing reward magnitudes survive (p. 44).

## Assumptions

- A1: the exploration phase can save and restore the simulator's inner state, so returning costs no
  frames and needs no policy (p. 3, p. 45)
- A2: the exploration phase runs without sticky actions, in an environment where a stored
  trajectory's actions reproduce its states (reader's inference, p. 31, p. 37)
- A3: a state-to-cell mapping that groups states so that new cells mean progress (p. 3, pp. 16-18)
- A4: hand-chosen features of the game state, extracted by hand-written classifiers, are available
  (p. 17)
- A5: a robustification phase can start episodes from points along a demonstration and train for
  billions of frames (p. 20, p. 43)
- A6: Atari with sticky actions (0.25) and random no-ops at test time, 400K-frame episode limit (p. 31,
  p. 41)
- A7: a simulator is available for training, as opposed to real-world interaction (p. 3, p. 8)

## Claims

- C1: Robustified Go-Explore with downscaled cells (no domain knowledge), mean test score per game
  as exploration / robustified (state of the art; average human): Berzerk 131,216 / 197,376 (1,383;
  2,630); Bowling 247 / 260 (69; 160); Centipede 613,815 / 1,422,628 (10,166; 12,017); Freeway 34 /
  34 (34; 30); Gravitar 13,385 / 7,588 (3,906; 3,351); Montezuma's Revenge 24,758 / 43,791 (11,618;
  4,753); Pitfall! 6,945 / 6,954 (0; 6,463); Private Eye 60,529 / 95,756 (26,364; 69,571); Skiing
  -4,242 / -3,660 (-10,386; -4,336); Solaris 20,306 / 19,671 (3,282; 12,326); Venture 3,074 / 2,281
  (1,916; 1,187). Robustified scores average 5 runs under sticky actions and no-ops; exploration
  scores average 50 runs, without sticky actions. Budgets: exploration 2B frames before
  demonstrations were taken (run on to 5B for Pitfall! and Skiing, 15B for Private Eye), then 10B
  frames of robustification (Solaris 20B); the paper doesn't state which exploration budget its
  exploration column reflects for those three games (see Limitations) [A1, A2, A3, A5, A6] (Fig. 2,
  p. 6, p. 19, p. 20, p. 31, p. 41)
- C2: On those 11 games the robustified policy is above average human on all and above the state of
  the art on all but Freeway, where both reach the maximum; on Private Eye it reaches the highest
  possible score in 4 of 5 runs; demonstrations came from 2B frames of exploration, followed by 10B
  frames of robustification (Solaris 20B) [A1, A2, A3, A5, A6] (p. 5, Fig. 2, p. 6, p. 20)
- C3: The "state of the art" compared against is the best per-game score among 23 algorithms and
  variants from seven papers, excluding no-op-only evaluations and maximum-only reports, so Agent57
  and other non-sticky results are left out [] (p. 16, p. 45)
- C4: The exploration phase finds trajectories with above-human scores on all 55 OpenAI Gym Atari
  games, and in 83.6% of games higher than state-of-the-art algorithms; these are the highest
  end-of-episode scores found in the exploration phase, to which sticky actions don't apply, not a
  policy's test scores. Exploration ran 2B frames, extended to 5B for Pitfall! and Skiing and 15B
  for Private Eye to exceed human on all games [A1, A2, A3] (p. 7, Fig. 3, p. 7, p. 18, p. 20,
  p. 31, p. 33)
- C5: With domain-knowledge cells the exploration phase finds all 255 rooms of Pitfall! and reaches
  the end of level 3 of Montezuma's Revenge (exploration 1B frames) [A1, A2, A3, A4] (pp. 7-8, p. 20)
- C6: Robustified from domain-knowledge demonstrations (10 runs, sticky actions), the mean score is
  1,731,645 on Montezuma's Revenge (above the 1.2M human world record, about 150 times the previous
  state of the art) and 102,571 on Pitfall! (maximum 112,000); the Montezuma score needs the
  authors' patch of an ALE score-overflow bug and is capped by the 400K-frame limit. Budgets:
  exploration 1B frames, robustification 10B (Pitfall! 15B)
  [A1, A2, A3, A4, A5, A6] (p. 8, p. 19, p. 20, p. 46)
- C7: With the 400K-frame limit removed, one robustified Montezuma's Revenge agent frequently scores
  over 40 million after 12.5M frames [A1, A3, A4, A5] (p. 8)
- C8: Simulated robotics pick-and-place with domain-knowledge cells: the exploration phase reaches a
  successful trajectory for all four shelves (50 runs each, 20M frames), and robustification
  succeeds in 198 of 200 runs (99%); PPO (5 runs per shelf, 1B frames) and PPO with count-based
  intrinsic reward on the same cells (10 runs per shelf, 2B frames) find no reward
  [A1, A3, A4, A5, A7] (p. 10, p. 19, p. 20, p. 28)
- C9: Policy-based Go-Explore, with no state restore, domain-knowledge cells and sticky actions,
  reaches a mean reward to the best cell of 97,728 on Montezuma's Revenge (12B frames) and 20,093 on
  Pitfall! (10B frames), above the state of the art and average human, still rising at the end; on
  Montezuma's Revenge, unlike elsewhere, each episode ends at the first death (an ALE bug workaround)
  [A3, A4, A6] (p. 11, Fig. 5, p. 11, p. 22, p. 38, p. 46)
- C10: In policy-based Go-Explore, sampling the goal-conditioned policy after returning finds over
  four times as many cells as random actions on both games (the two equal at first), and returning
  itself finds about twice as many as random exploration [A3, A4, A6] (pp. 11-12, p. 30)
- C11: Policy-based Go-Explore beats DTSIL at 3.2B frames by about 18,000 points on Montezuma's
  Revenge and 6,000 on Pitfall!, although DTSIL ran without sticky actions [A3, A4, A6]
  (p. 38, p. 40)
- C12: Compared with Agent57 (evaluated without sticky actions), robustified downscaled Go-Explore is
  higher on 7 of 11 games and lower on Gravitar (7,588 vs 19,214), Pitfall! (6,954 vs 18,756),
  Solaris (19,671 vs 44,200) and Venture (2,281 vs 2,628). The authors give Go-Explore's total as 30B
  frames of training data (40B for Solaris) against Agent57's 100B [A1, A2, A3, A5, A6] (pp. 45-46)
- C13: Robustified policies often score higher than the exploration phase's trajectories, because
  robustification optimises reward more finely and learns from 10 runs' demonstrations
  [A1, A2, A3, A5] (p. 7)
- C14: A restore-based exploration phase can find trajectories that rely on lucky action sequences
  that no policy can reliably follow in a stochastic environment; policy-based Go-Explore can detect
  this. The authors say it was not a major roadblock in their experiments, and no experiment tests it
  [A1] (p. 10, pp. 37-38)
- C15: Removing sticky actions greatly simplified the problem for policy-based Go-Explore in
  preliminary experiments [A3, A4] (p. 40)

## Implementation notes

- Exploration-phase score: the highest end-of-episode score, kept in a virtual end-of-episode cell,
  because negative rewards make the best cell's score misleading (source: pp. 18-19).
- Robustified score: checkpoints every 100 iterations (13,926,400 frames), the best candidates tested
  on 100 episodes, the winner retested on 1,000 new episodes (source: p. 19).
- Policy-based score: stored checkpoints tested 100 times returning to the highest-scoring cell; the
  number of independent runs is not stated (source: p. 40).
- Policy-based episodes end after 1,000 steps without progress; Montezuma's Revenge also ends at the
  first death, to avoid an ALE last-life bug (source: p. 22, p. 46).
- The downscaling target T is "a fixed fraction" of the sample's cells and the re-optimisation
  interval is given only as regular; neither value is printed (source: p. 5, pp. 16-17).
- Backward-algorithm settings: allowed lag 50, extra frame coefficient 7, window 160 frames, move
  threshold 0.1, SIL-from-start probability 0.3 (source: p. 31).
- Code: https://github.com/uber-research/go-explore, not read (source: p. 22).

## Limitations / open questions

- Restoring state needs a restorable simulator; policy-based Go-Explore drops that need but was
  tested only on Montezuma's Revenge and Pitfall! with domain-knowledge cells, so it can't be
  compared fairly with Agent57's sample efficiency (p. 10, p. 45).
- Frames skipped by restoring are not counted; the authors argue they would be skipped in practice
  (p. 45).
- Robustification was run only on the 11 focus games for cost (p. 5, p. 7).
- Internal inconsistency: the Supplementary Information says every Go-Explore score is evaluated
  with sticky actions and no-ops (p. 41), while the Extended Data say sticky actions don't apply to
  the exploration phase (p. 31), whose scores are reported too.
- Internal inconsistency: the full score table gives exploration scores of 131,417 (Berzerk), 7,875
  (Pitfall!), 69,976 (Private Eye) and -4,185 (Skiing) against Fig. 2's 131,216, 6,945, 60,529 and
  -4,242 (p. 6, p. 33). Longer runs for three of them (p. 20) may explain part (reader's guess).
- Reader's recount of the full table's 55 rows: exploration is strictly above the state of the art on
  45 games, tied on 2 (Freeway, Pong), below on 8; 45/55 is 81.8%, not the 83.6% printed.
  83.6% is 46/55, which would count one of the two ties as a win (reader's arithmetic, p. 7, p. 33).
- The authors' total of 30B frames (40B for Solaris) doesn't follow from one run's 2B of exploration
  plus 10B of robustification (20B for Solaris) (p. 20, p. 45). Reader's guess: it counts the 2B of
  each of the 10 demonstration runs (p. 43); the paper doesn't say. Don't read 30B as 2B + 10B.
- Internal inconsistency: Fig. 2's caption part says "10 focus games" for an 11-row table (p. 6);
  the robustification-curves caption swaps which panel used domain knowledge (p. 27); the
  intrinsic-motivation control is "1 billion frames" in the main text and 2 billion in Methods
  (p. 10, p. 19).
- Internal inconsistency: Methods says exploration at 2B frames was slightly below human on
  Pitfall!, Skiing and Private Eye (p. 20), but Fig. 2 shows Pitfall! and Skiing above it (p. 6).
- Open question: how much of C1 and C6 depends on resets to demonstration states in a game or
  simulator that cannot save and load state.

## Related

- related [[burda2019exploration]]: RND is among the state-of-the-art sources (p. 16); it handles
  exploration by a bonus instead of returning, and finds no positive reward on Pitfall!.
- related [[badia2020agent57]]: concurrent superhuman result on the Atari hard games, without sticky
  actions and with 100B frames.
- related [[aytar2018youtube]]: also learns these games from demonstrations (YouTube videos there,
  self-found trajectories here), without sticky actions.
- related [[machado2018revisiting]]: the source of the sticky-actions evaluation protocol.
- related [[hester2018demonstrations]]: learning from demonstrations, which robustification replaces
  with Go-Explore's own trajectories.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

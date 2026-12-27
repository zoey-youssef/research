---
id: 2026-12-27-two-games-taught
title: two-games-taught - does one network learn Gunbird and Gunhed in fewer frames when our single-game agents teach it?
claims: []
assumptions: []
status: proposed
gpu: yes
budget_wall_min: 480
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# two-games-taught - does one network learn Gunbird and Gunhed in fewer frames when our single-game agents teach it?

- **What:** two agents, each one network for both games, as in `2026-12-27-two-games`. New: for each picture, the stored agent of that game gives its button probabilities, and the network is pulled towards them. The pull fades to nothing.
- **Compared with:** tonight's untaught pair, at equal frames.
- **Tonight:** the first 20M frames of each game, about 3.5 hours from about 02:45. Going on to 40M is decided afterwards.
- **What two agents a side can show:** a gain of about 25%. At 15% it is a coin toss.
- **Teachers aren't quite what Zoey asked for:** that was "data generators rather than strict teachers". This run tests teachers, since the code for them mostly exists.
- **Not counted in the frames:** the teachers' own training, 80M frames for Gunbird and 40M or 80M for Gunhed.

## Hypothesis

**I expect the taught pair to lose fewer ships at 10M frames of each game, with a smaller lead at 20M.** No paper's claim is under test: those are other games, other algorithms and mostly far more frames.

## Premises

- P1: One network taught by single-task experts scored 44.8, 51.0, 61.3 and 73.8 at 0.5, 1, 2 and 10 billion frames, against 24.1, 31.1, 37.5 and 51.9 from scratch [[schmitt2018kickstarting#C9]]
- P2: Teachers together with the student's own reward beat teachers alone [[schmitt2018kickstarting#C11]]
- P3: Straight fades from weight 1 that ended at 10, 20 and 40% of the training scored 59.4, 60.8 and 53.1, against 51.9 without a teacher [[schmitt2018kickstarting#C6]] (prior: one teacher for all tasks there)
- P4: Copying a teacher, then PPO for 27% of the usual frames, reached the teacher's level [[green2019distillation#C6]]
- P5: P1 to P4 carry over in direction, not in size (prior: untested)
- P6: Two agents trained alike differ by about 5.5% in ships lost a minute at 40M frames (prior: our own pairs, reviewed; 2 to 6% at 10M and 20M)
- P7: At weight 1 a fresh network's pull is about 3 to 4 times as long as the reward's gradient, in both games (prior: measured on 2026-12-27 on the real games, in the first updates of two agents, 2.5 to 5.4 times)
- P8: The taught run has at least 60% of the untaught one's speed (prior: untested, the speed test measures it)

## Success criteria

No claim is tested, so there are no verdict lines. These marks are fixed now. They advise; Zoey decides.

**The number:** ships lost a minute over 100 test games of each game, with the same seeds for all agents, Gunbird in stage 1. Each game is read by itself.

- **Gain:** the taught pair's mean is at least 15% lower, and both taught agents are under both untaught ones.
- **Worse:** the same the other way round.
- **Not readable:** everything else.

**20M frames a game decides; 10M is shown beside it.** The odds of reading a gain in one game, simulated with 5.5% of luck between agents and 5% from the test games:

| True difference | none | 10% fewer | 15% fewer | 20% fewer | 25% fewer |
|---|---|---|---|---|---|
| Reads "gain" | 1.5% | 22% | 49% | 79% | 95% |

**The price in frames:** after how many frames of a game was the untaught pair as good? It comes from the training logs, as a range. For Gunhed it is coarse, since the stored agents hardly improved between 8M and 24M.

| At 20M frames a game | I would propose |
|---|---|
| A gain in one or both, worse in none | Go on to 40M, to see whether the lead lasts |
| Worse in either | Stop, and look at that game's play first |
| Not readable, or anything else | Don't go on: a gain is too small for two agents to show |

### Tolerances

- tolerance single_game_differences: 0
- tolerance untaught_differences: 0

Numbers that differ from the old code on a one-game run, and from the untaught build at weight 0.

## Method

**Everything else is as in the untaught pair,** seeds 1 and 2 and the learning rate over the full 80M frames of both games together included. The network isn't told which game it plays.

- **Teachers:** agent 1 learns from the stored agents with seed 1, agent 2 from those with seed 2. A teacher sees only its own game's pictures, never plays and never changes.
  - **Gunbird:** the 80M agents of `2026-12-25-color-timing`.
  - **Gunhed, the rule:** both 80M agents of `2026-12-27-gunhed-longer` if both are on the PC, whole, when this run's speed test starts. Otherwise both 40M agents of `2026-12-26-gunhed-color`. Never one of each, and whatever that run's result is.
- **The pull:** the KL divergence from teacher to student, averaged over a game's decisions in a step, times the weight.
- **The weight starts at 1 and falls in a straight line to 0 at 16M frames, 8M of each game.** That is 20% of the full training, as in the best fade of P3. No other setting is tried.
- **The student's own reward** counts in full from the first step.

**What our scaling does to the pull**

- **The reward's size doesn't change it,** as it compares probabilities. The advantages are scaled for each game too, so at the start weight 1 means about the same in both games (P7).
- **It takes room, it adds none.** It goes into its game's gradient before that is cut to 0.5, and nearly every step is cut. So a strong pull shrinks the reward's and the critic's part of the step.
- **It may act less in Gunhed later:** the critic's gradient there was 2 to 7 times as long as in Gunbird after 2M frames. The log shows it; the weight isn't changed for it.
- **The paper's weight 1 stood in another algorithm.** The shape of the fade carries over, the strength is a guess.

**Logged for each game:** the pull's weight, distance and gradient length, and all that the untaught pair logs. The teachers' work has its own time.

**Checks before the training,** each also tried with a planted fault:

- At weight 0 the numbers equal the untaught build's bit for bit.
- A teacher that is the student gives a pull of 0.
- Each picture gets its own game's teacher.
- The stored agents load exactly, on the PC's card too.
- A run that is killed or paused during the fade goes on exactly.

**What stops it**

- **Before the start:** under 60% of the untaught pair's speed, over 9 GB on the card with the teachers, or no clean code review by 02:30.
- **Early, by itself:** at 4M frames (about 25 minutes), over the last 50 updates, the distance must be under three quarters of what a network that presses every button equally often would have on the same pictures, in both games and both agents. If not, both runs stop and wait for a person.
- **Later:** only faults. The runs pause by themselves while the PC is used in full screen. What isn't done by the morning goes on the next night.

**Saved:** a network every 10M frames, and at 40M everything needed to go on to 80M (both games together).

**What it can't say:** whether another weight or fade is better, whether a gain lasts to 40M frames of each game, or how much comes from the teachers' habits.

## Budget

| | |
|---|---|
| Checks and speed test on the PC | about 15 min |
| Training, two agents of 40M frames side by side | 3.2 h at the untaught pair's speed, 3.5 h if 25% slower while taught, 4.1 h at the 60% limit |
| Test games on the Mac, 12 sets of 100 | 2.4 to 3.6 h, some beside the training |
| Smoke and checks on the Mac | about 30 min |

- **12 sets:** 8 for the taught pair, and 4 for the untaught pair at 10M, which its own plan doesn't play.
- **The card is needed. No downloads. No reproduction run,** as for the untaught pair; the checks are reproduced on the Mac.

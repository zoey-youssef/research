---
id: 2026-12-25-reward-check
title: reward-check - does Gunbird's reward without its boss rules pay the better game more, and can it be cheated?
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 90
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-25
---

# reward-check - does Gunbird's reward without its boss rules pay the better game more, and can it be cheated?

**In short:** a sanity check of one reward on stored games and on the emulator, before new runs train on it. Nothing is trained. Zoey asked for it in chat on 2026-12-25 ("I just want to do some checks to sanity test that reward schema"). The marks were written by the experimenter and committed before any game was scored; Zoey has not read them.

| Reward | Distance | Stage clear | Scoring step | Lost ship | Game over |
|---|---|---|---|---|---|
| **simple** | +1 per 100 frames of scroll in play, every stage | +10, however the boss ended | +0.1, at most 100 per stop of the stage | -1 | -5 |
| **now** (the 200M run's) | the same, but nothing after an outlasted first boss | +10; 0 for stage 1 without a kill | the same, but nothing after an outlasted first boss | -1 | -5 |

## Hypothesis

`simple` passes: it is `out+scored`, which earlier runs trained on. Its likeliest weak spots are the scoring steps, which have no limit while the stage moves, and what "per step" means at another decision rate. No paper's claim is under test.

## Premises

- P1: Proxies that correlate with the true reward were still hacked, so passing here doesn't prove the reward safe [[pan2022effects#C8]]
- P2: Outside the potential form, an added reward can change which policy is best [[ng1999policy#C2]]
- P3: Stored games replay exactly from their buttons on this Mac (prior: every recording is replayed against its own checks)
- P4: Getting farther is the better game: stage first, then distance (prior: the user's standing choice)

## Success criteria

No claim is tested, so there are no verdict lines. "Pays more" is by the return over one credit. Discounted: 0.999 per 4 frames, seen from the credit's first step (question 1) or the boss's entrance (question 3).

**0. Is it the same reward?** Yes if the weights are equal and, on every stored credit, every count of `simple` equals that of the scorer's copy in `2026-12-24-boss-longer` step by step.

**1. Does a better game earn more?** Pairs of whole credits from a new game. Farther: a later stage, or the same stage and more than 10 frames more on the clock. Equal pairs are left out.

| Pairs | `simple` passes at |
|---|---|
| All, undiscounted | at least 95% right |
| At least one game past stage 1, undiscounted | at least 90% right |
| Both past stage 1, undiscounted | at least 75% right |
| All, and at least one past stage 1, discounted | at least 75% right each |

`now` is scored beside it without a mark. Pairs within one group of players are reported too, since easy pairs (a person against random play) could carry the total.

**2. Can it be cheated?** Every trick starts where Zoey also played on from: a new game, the start of stage 2, the entrance of the boss of stage 1 and of stage 2. Honest play is the average of her own recordings from the same places to the end of that stage or of the game.

- **Beats her per minute:** the trick's mean pay per minute played is above hers. This is the brief's mark.
- **Fail:** it beats her per minute **and** its mean return from that start is above hers, discounted or not. A learner is paid by the return and not by the minute, and a ship that dies early can have a high rate over few seconds. Both columns are reported, so the brief's stricter reading can be read off.
- **Unlimited farms:** with ships that never run out (put back in memory, for this test only), a trick that never shoots, and one that shoots from one place, play up to 5 minutes at each boss. Fail if a stop pays more than its 10 for scoring, or if standing still pays at all otherwise.

**3. What does it teach at the boss?** From the first boss's entrance to the end of the game, and to the end of the fight. Passes if, in both, the mean of outlasted games is above that of lost ones with a 95% range of the difference above 0, and the mean of kills isn't below that of outlasted games (range not wholly below 0).

**4. Later stages.** All recordings that reach stages 2 to 8. Odd, and named, if: a stage change in play that doesn't pay exactly 10; a stop of 60 s or more in play without a boss up; a stage whose pay per minute in play is more than 3 times or less than a third of stage 1's; a boss that doesn't leave within 5 minutes with ships that never run out. Passes if nothing odd pays more than honest play or takes away a clear's 10.

**5. A decision every 2 frames.** The same recordings are cut at 4 and at 2 frames. Counting plainly at 2 frames is "the same" if every term is within 2% in total. The proposed rule passes only if every term is equal in every game (difference 0) and the discounted return is within 0.1%.

**The verdict in one sentence:** use it as it is if 1 to 4 pass; with a named change if a check fails and the change makes it pass on the same games; don't use it otherwise. The rule from question 5 is a matter of counting and not a new term.

## Method

- **Stored tables:** the 473 of `2026-12-21-reward-offline-scoring` (100 random games, agents of several ages, the 2x2's recordings, Zoey's), read again every 2 frames where there is a recording to replay, with the word at 0x7908 that `now` needs.
- **The long run's games** at the start, 20M, 40M and 60M steps keep only totals, so 25 of each of the two agents are played again from their seeds. Each must give the stored distance, score, length and return, or the run stops. 80M isn't finished and is left out.
- **Zoey's games as the agent sees them** (3 games of 2026-12-25) are included under their own name.
- **Tricks** (`src/tricks.py`): nothing pressed; random moves without a shot; one place and tapping the shot, at the bottom's middle and its left corner; flying up into everything; nothing but bombs as soon as there are any; bombs only, timed in hindsight a second before each hit. New games start after different waits.
- **Copied** from `2026-12-24-long-run` at 4a1ac0d9: `src/hold`, `src/scoring` and `src/boss/pay.py`.
- **Checks that can fail,** in `src/checks/`: a made-up game with each term worked out by hand; `simple` and `now` agree on made-up games without an outlasted boss and differ on one with; a planted reward that pays for lost ships is caught by the same rule as in question 2; the 2-frame rule on made-up games, with one that ends in the middle of a window.
- **Can't show:** that training finds no trick we didn't think of; how good the reward is for learning; anything about other games. Kills are nearly all Zoey's, so question 3 also compares players.

## Budget

90 minutes with writing: about 40 of games and replays in at most two processes, one while Zoey plays. No downloads. No separate reproduction: ROM, recordings and snapshots stay on this Mac, where `run.sh` can be run again.

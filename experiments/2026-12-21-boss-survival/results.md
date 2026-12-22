# boss-survival: results

**Stopped early by the user, after two of six pairs. In these two pairs neither arm learned to kill Gunbird's first boss.** None of the evaluated full games has a kill. In practice games the kills all but vanished within about 1M steps of the release, where practice then stood, and the agents learned to outlast the boss there instead. From 15 s before the clear they still kill about half the time after 10M steps; from further back, hardly ever. Those last seconds are nearly free: an untrained network kills in 72 of 100 games started 10 to 20 s before the clear.

**The plan's rules 1 and 2 need all six pairs, so neither was applied.** Everything about training below is exploratory: two starting agents, one run per arm for each.

**Stage A, the reward on stored games: "ask",** for one known stop in stage 6, which the user accepted before the run. Its full report is [stage-a.md](stage-a.md).

Experiment `2026-12-21-boss-survival`. Stage A ran on 2026-12-21 at research `e62588b7`. Stage B trained on 2026-12-22 at research `196685a6`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json), with stage A's numbers repeated in it.

## Verdicts

No paper's claim is under test, so there are none.

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

The tables are made from the run's files by `analysis/stopped_run.py`. Every number in them is in results.json, with its n: a mean over the games that reached the boss counts only those.

### Full games

100 games from the normal start at each evaluation. "Outlasted": the boss blew up at its time limit and the stage cleared without the kill's 10,000 points. Pair 1 starts from `C-seed1`, pair 2 from `LR-seed1`.

<!-- table: full games -->

| Arm | Pair | Steps | Games | Reached the boss | Lost a ship before it, or never got there | Ships at the boss | Kills | Outlasted | Mean distance | Seconds at the boss |
|---|---|---|---|---|---|---|---|---|---|---|
| `starts` | 1 | 5M | 100 | 100 | 43 | 2.53 | 0 | 0 | 2174 | 57 |
| `starts` | 1 | 10M | 100 | 100 | 45 | 2.43 | 0 | 2 | 2123 | 62 |
| `starts+hold` | 1 | 5M | 100 | 98 | 95 | 1.79 | 0 | 0 | 1887 | 48 |
| `starts+hold` | 1 | 10M | 100 | 100 | 94 | 1.85 | 0 | 0 | 1935 | 62 |
| `starts` | 2 | 5M | 100 | 100 | 72 | 2.14 | 0 | 0 | 2024 | 44 |
| `starts+hold` | 2 | 5M | 100 | 95 | 96 | 1.46 | 0 | 0 | 1676 | 32 |

<!-- end -->

- **`starts+hold` lost a ship before the boss, or never got there, more often in both pairs.** Two pairs can't show that the pay for staying alive causes it.
- **The way to the boss got worse in every run.** The training games from the normal start show it. Share that lost a ship before the boss or never got there; until 0.5M steps it is the unchanged starting agent that plays:

<!-- table: way -->

| Steps | `starts`, pair 1 | `starts+hold`, pair 1 | `starts`, pair 2 | `starts+hold`, pair 2 |
|---|---|---|---|---|
| 0 to 0.5M | 16% of 170 | 16% of 170 | 25% of 176 | 25% of 176 |
| 0.5 to 1M | 15% of 189 | 13% of 185 | 27% of 189 | 30% of 191 |
| 1 to 2M | 28% of 380 | 47% of 388 | 42% of 389 | 46% of 407 |
| 2 to 5M | 62% of 1161 | 94% of 1297 | 79% of 1243 | 88% of 1390 |
| 5 to 10M | 40% of 1739 | 96% of 1905 | 73% of 1239 | 93% of 1492 |

<!-- end -->

### Games from wins that nothing trained from

Pair 1 only, at 10M steps: 15 games from each place, 5 from each of three held-out wins. Each cell: games: kills, outlasted. Pair 2 was stopped before its games.

<!-- table: held out -->

| Start | `starts`, pair 1 | `starts+hold`, pair 1 |
|---|---|---|
| 15 s before the clear | 15: 8, 1 | 15: 8, 4 |
| 45 s before the clear | 15: 0, 10 | 15: 0, 8 |
| 75 s before the clear | 15: 0, 4 | 15: 0, 2 |
| 10 s before the boss | 15: 0, 0 | 15: 0, 1 |

<!-- end -->

- **Both agents still kill from close to the end,** in 8 of 15 games, and in none of the 45 from further back. That says little about skill, since an untrained network also kills from there.
- The practice table below can't show this, because the windows had moved further back.

### Practice games

Games that start late in a recorded win. Each cell: games: kills, outlasted. The policy can't change before 0.5M steps, so both arms of a pair play the same games until then.

<!-- table: practice -->

| Steps | `starts`, pair 1 | `starts+hold`, pair 1 | `starts`, pair 2 | `starts+hold`, pair 2 |
|---|---|---|---|---|
| 0 to 0.5M | 576: 236, 17 | 576: 236, 17 | 582: 233, 5 | 582: 233, 5 |
| 0.5 to 0.75M | 339: 29, 9 | 323: 15, 17 | 349: 27, 2 | 339: 30, 8 |
| 0.75 to 1M | 351: 6, 11 | 307: 0, 31 | 342: 15, 1 | 330: 2, 15 |
| 1 to 1.5M | 651: 5, 32 | 481: 3, 146 | 613: 9, 45 | 559: 3, 70 |
| 1.5 to 2M | 486: 0, 136 | 461: 2, 158 | 431: 0, 150 | 404: 0, 182 |
| 2 to 5M | 2372: 3, 1208 | 2322: 8, 1141 | 2131: 0, 1214 | 2263: 1, 1106 |
| 5 to 8M | 1819: 0, 1296 | 1766: 4, 1238 | 1677: 0, 1306 | 1804: 1, 1172 |
| 8 to 10M | 1028: 0, 835 | 973: 2, 770 | 107: 0, 90 | 121: 0, 75 |

<!-- end -->

- **The kills went first, the outlasting came after.** In every run kills were at most 5% of practice games by 0.75 to 1M steps.
- **Outlasting is progress of a kind:** the stage clears, and the user counts surviving as a skill. It came almost only in practice games. From the normal start the agents arrive at the boss with fewer ships. In pair 1 at 5M steps, 166 of the 172 ships lost on the way were lost with no bomb left.

### The start windows

A window moves back 4 s when 4 of its last 20 games are kills. Level n begins 20 + 4n seconds before the clear.

<!-- table: windows -->

| Arm | Pair | Moves by 0.5M | by 1M | at the end | Level of each window at the end | Trained to |
|---|---|---|---|---|---|---|
| `starts` | 1 | 45 | 50 | 50 | 7, 3, 6, 7, 2, 4, 6, 7, 6, 2 | 10.00M |
| `starts+hold` | 1 | 45 | 46 | 46 | 7, 3, 6, 6, 2, 4, 5, 7, 5, 1 | 10.00M |
| `starts` | 2 | 47 | 53 | 53 | 8, 3, 6, 7, 2, 5, 7, 7, 6, 2 | 8.23M |
| `starts+hold` | 2 | 47 | 51 | 51 | 7, 3, 6, 7, 2, 5, 6, 7, 6, 2 | 8.22M |

<!-- end -->

- **Nearly all moves came before the agents were allowed to change.** They used up the kills the starting agents get for free, and stopped where even an unchanged agent kills in about 1 game in 20.

## Checks

- Stage A's checks: [stage-a.md](stage-a.md), "Checks".
- Stage B's checks, the smoke and the learner's checks on CUDA passed at `196685a6` before the run, and so did the 9-minute shake-down. In the shake-down one run was killed and resumed.
- checks.check_same_reward (hand-worked, made-up games): the reward in training equals stage A's scorer step by step; no step of stage 2 is pulled
- checks.check_starts (hand-worked, simulation): each window moves as written, on kills only; held-out recordings are never used
- checks.check_critic_first (identity): the policy stays the same bit for bit while only the critic trains
- checks.check_arms (identity): the two arms differ in `hold` only
- In the run: the rest of `hold` was never paid away from a stage clear, in any of the 41,941 training games.

## Deviations from the plan

- **Two pairs instead of six,** and pair 2 stopped at 8.2M of 10M steps. The user decided this on 2026-12-22 after seeing pair 1: "Yeah, I agree with killing it at 2 and then deciding." The stop came once pair 2's 5M games were in.
- Not done because of that: rules 1 and 2, and pair 2's games at 10M and from the held-out wins. Pair 1's were played and are above; one pair can't compare the arms.
- **results.json is written by `analysis/stopped_run.py`,** not by the run, whose own writer needs finished runs. It uses the run's measures and files. The files' checksums were compared after copying.
- Where the plan says that the boss leaves, it blows up. The marker and the rules read points, so nothing else changes.
- The plan's stop rule after two pairs would not have fired: the windows were past 30 s in the middle, moved there by the unchanged agents.
- Stage A ran on the emulator core 59f8620 and stage B on 9f89893. They gave the same game in the 21,139 steps (38 games) compared on the Mac.

## Figures

- none

## Reproduce

```sh
experiments/2026-12-21-boss-survival/run.sh --stage a
```

**Run it in a fresh clone:** it writes results.json and results.md into the experiment's folder, over these. Compare its results.json with [stage-a.json](stage-a.json). About 85 minutes, for stage A only. Tolerances (plan.md): `stretched_right`: 0; `made_stops`: 0; `rest_elsewhere`: 0; `kill_marker`: 0. A rerun reproduces when stage A's outcome is unchanged and each metric is within its tolerance.

Stage B isn't reproduced, as planned: a second run would be a new sample. The stopped run can be continued from its checkpoints on TheaterPC.

## Notes

### Why the kills were lost

Measured after the run on the Mac, with small scripts that aren't in the repo. Exploratory.

| Practice games in the same windows, 0.75 to 1M steps | Unchanged starting agent | The trained agent |
|---|---|---|
| Pair 1, `starts` | 9 of 200 | 6 of 351 |
| Pair 1, `starts+hold` | 16 of 200 | 0 of 307 |
| Pair 2, `starts` | 7 of 200 | 15 of 342 |
| Pair 2, `starts+hold` | 9 of 200 | 2 of 330 |

- **The windows' timing comes first.** They had moved to where even an unchanged agent wins 3.5 to 8% of games, so there was little to learn from.
- **Forgetting comes on top,** sooner with `hold`. In pair 2's `starts` it doesn't show by 1M steps, but does from 1 to 2M: 9 kills in 1,044 games, against 7 in 200 for the unchanged agent.
- **It isn't proven.** All four runs had the same schedule. Only a run with the windows held back can tell timing from the rest. That is `2026-12-22-boss-practice`.
- **From the first windows (level 0) the kills only thinned out:** 64 of 100 games for pair 1's unchanged agent, 40 for `starts` and 42 for `starts+hold` at 5M steps.
- **Pair 2 was predicted before anyone looked at it,** in seven points. Six held in both arms: nearly all moves before 0.5M steps, few kills by 1M, outlasting taking over, 0 to 2 clears in full games, and `starts+hold` losing more ships on the way (96 against 72 games). One was wrong for `starts`: I expected forgetting to show by 1M steps, and it didn't. So the timing alone explains that run's few kills up to then.
- **The aim went, not the shooting** (pair 1, at 5M steps). The fire button was held as often as before, but 5 to 8% of shots came from under the boss, against 37% in the starting agent's kills.

### Ways to cheat the reward

From `src/cheats.py`, on the real emulator, from 13 recorded wins. The ship never shoots in the first two tests:

- **No safe place was found without bombs:** 25 places, each held in every win, from four start points. Nobody survived.
- **With bombs, the boss can be outlasted from 15 s before the recorded kill:** 76 of 325 fights, with bombs timed in hindsight. None from 40 s before it, from its entrance or from its last form. This was known and accepted before the run, and it is what the agents learned.
- Doing nothing returned 0.8 on average, random play 3.3, the recorded wins 11.4.

### Limits

- **Stage A didn't foresee this.** No stored game outlasts the first boss, so it could only show that a win pays more than a loss.
- **The reward can't tell a kill from outlasting,** by design. After discounting a kill was still worth more.
- **Part of the reward is hidden from the agent:** it can't see how much of a stop's two minutes is used up.
- **`scored` and its limit** were set after arithmetic on A2, so A2's worst case is passed by design.
- **Training the critic first** was a guess.
- **All late starts come from one player's wins.**
- "Bombs used", in the logs, is a lower bound: a bomb dropped on the step that loses a ship isn't counted.
- The learned habits may not be final: pair 1 trained 10M steps, and nothing longer was tried.

### What it cost

5 h 22 min of TheaterPC for the four runs. The plan's 32.6 hours were for all twelve and for the shake-downs, which aren't counted here. No downloads.

# reward-check - does Gunbird's reward without its boss rules pay the better game more, and can it be cheated?: results

Experiment `2026-12-25-reward-check`, run on 2026-12-25 at research `2449b8cbd443` (code id `inputs.src` `3ef42e6410c4`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading

Written by hand after the run and corrected after two reviews; everything below it is generated. `simple` is the 200M run's reward without its two boss rules, `now` is that run's own.

**`simple` fails in stage 8, which no agent reaches. It is usable until then, as an exception that Zoey accepts, and not "as it is" by the plan's own rule.** For a decision every 2 frames, count it in windows of 4 frames. Look at it again when an agent first reaches stage 8.

Zoey said yes to using it on 2026-12-25 at 17:17, having been told about stage 8 and the pay per minute of the two tricks below. That the cheating mark had been loosened, and the 67.6% below, they were told at 20:28, after that yes.

| Question | Verdict |
|---|---|
| 0. The same reward as in earlier runs? | **Yes** |
| 1. Does a better game earn more? | **Passes every mark set**: 99.6% of pairs, most of them easy. `now` gets 59.7%. **Weak where no mark was set:** between two games past stage 1, seen from the start, 67.6% |
| 2. Can it be cheated? | **By the brief's mark two tricks fail,** in stage 1. By the plan's, which was loosened, none does. Standing still in stage 8 fails too |
| 3. What does it teach at the boss? | **Passes**: outlasting is worth 5.0 at the boss's entrance, dying -2.2. A kill is worth 9.7, but all kills are Zoey's and all outlasted games are agents' |
| 4. Later stages? | All 47 clears seen pay 10, up to the seventh. Stages 6 and 7 pay little. **Stage 8 fails** |
| 5. The same at every 2 frames? | **Not if counted plainly**: distance pays 15% less. In 4-frame windows, played to their end: equal in all 131 credits, on recordings only |

- **Seen from the start of a game, the reward often picks the wrong one of two games that both pass stage 1.** Discounted, it is right in 67.6% (59.8% to 73.9%). The plan set no mark for these pairs; the 75% it set for the other two discounted sets would have been missed. The discount isn't the only cause: at the same 0.999, the terms that are paid matter as much.

| Terms paid | Right, discounted | Right, undiscounted |
|---|---|---|
| all of `simple` | 67.6% | 94.3% |
| without the scoring steps | 83.0% | 99.8% |
| distance and clears | 86.9% | 99.8% |
| distance alone | 90.6% | 99.8% |

- **The scoring steps are the largest single part of that:** without them the discounted figure is 15.4 points higher (9.4 to 22.4). This doesn't show that they should go. "Farther" leaves scoring out by definition, and the term is there for another purpose. **Zoey decided on 2026-12-25 (about 20:32), after seeing the table by term, that the scoring pay stays.** That is their decision and not a result of this check; the measured cost stands beside it, 67.6% with the scoring steps against 83.0% without. An earlier version of this page blamed the discount alone, which was wrong.
- **The 99.6% is mostly easy pairs.** In 80% of them one game cleared stage 1 and the other didn't, and "farther" is measured with the clock that the reward pays. Past stage 1, in the same stage and at most 200 frames apart, `simple` is right in 64% of 308 pairs. Only 4 of the 92 games past stage 1 got to stage 3, all Zoey's.
- **It is what four earlier experiments paid** (`out+scored`, times 10): one arm of `boss-survival`, two arms of `boss-practice`, all of `boss-coupling` and `boss-longer`. The files that score it are the same as `boss-longer`'s, byte for byte, and `boss-longer`'s own training counter pays the same at each of the 471,323 steps of the 200 long-run games (compared by hand, outside `run.sh`). For the other three only the settings were read. In `boss-survival`'s 300 evaluated full games of that arm none killed the boss and 2 outlasted it; most of its practice games came to outlast it. Those runs looked ahead at 0.995, not 0.999, and half of their games started late in recorded wins. So the reward is known, but not in the setting that is planned.
- **`now` hides progress.** The long run's agents at 60M clear 0.72 stages a game against 0 at the start, and earn less under `now` (21.2 against 24.6). Under `simple` they earn 51.3 against 24.6. Outlasting leaves 39 a game unpaid under `now`.
- **The cheating mark was loosened.** The brief's was "beats Zoey's average pay per minute". Pressing nothing (17.6) and tapping in the corner (17.9) beat Zoey's 16.2 from a new game, so by the brief they fail. The plan also asked for a higher return, before any number was seen, so fewer tricks can fail. The reason: both are dead after 27 s, before the boss, where Zoey earns little per minute for a long time. They earn 7.9 and 7.8 in all, Zoey 39.2, with 18 after their own first 27 s. Zoey accepted the loosened mark on 2026-12-25 at about 20:38, after the numbers were known. `now` has the same two.
- **Zoey's average leaves out recordings that were cut off:** 9 of 25 from a new game and 1 of 17 at the first boss. With them (computed by hand, outside `run.sh`) the rate from a new game is 17.3 and not 16.2, still below both tricks; at the boss 6.3 and not 6.5. No answer changes.
- **The ten new games of a trick aren't ten independent ones.** They start from one savestate, 0 to 27 frames apart, and in five of the seven tricks the highest and lowest pay are at most 0.6 apart.
- **Stage 8 begins the second loop, and there the boss flag doesn't rise.** Probably because the dialogue that raises it is missing in the second loop; that is an inference and wasn't checked. The background keeps moving, so distance pays through the boss fight: about 100 in the stage, with nothing pressed, against 13 to 42 in stages 2 to 7. With the clear that is about 38 a minute for standing still, lost ships aside, above Zoey's 30.6 there, which rests on 11 s of play. By the plan's words ("if standing still pays at all") that is a fail. It needed ships that never run out, the stage ended after 176 s (how long the boss stayed isn't measured there), and no agent's game here clears even stage 2. `now` has the same fault, and so does the distance measure.
- **Stage 6's boss never raises the flag either,** which was known (`lib/gthrl/README.md`). So its 0.0 boss minutes don't mean there was no fight, and there was no run from its boss. Played from the stage's start with endless ships, the stage stood still without the flag for up to 161 s at a stretch, paid no distance in that time and then ended. "Stops of 60 s or more: 0" below is about recordings only, where the longest was 45 s.
- **Every boss that was tried left by itself:** after 59 to 290 s in stages 1 to 5 and 7. From stage 7's start one of two runs was still going at the limit of 300 s. Scoring while waiting paid at most 2.1 from a boss's entrance and 3.5 from a stage's start.
- **Kills are all Zoey's,** so a kill's higher value also reflects how Zoey plays on. To the fight's end alone it is 4.8 against 2.8. Outlasting above dying also holds within the long run's agents.
- **The windows' price:** half of the decisions see their pay 2 frames later. The discount per 2-frame decision is the square root of 0.999, 0.9995.
- **What this can't show:** tricks we didn't think of. The tricks are simple scripts, and a trained agent dodges better than any of them.
- The long run's games at 80M weren't finished and are left out of questions 1 and 3.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| simple_unlike_training_counter | 0 | credits | 646 |  |
| better_earns_more[all; simple, undiscounted] | 0.9964 | share of pairs | 64044 | [0.9945, 0.9979] at 0.95 |
| better_earns_more[all; simple, discounted] | 0.9515 | share of pairs | 64044 | [0.9376, 0.9631] at 0.95 |
| better_earns_more[all; now, undiscounted] | 0.5965 | share of pairs | 64044 |  |
| better_earns_more[all; now, discounted] | 0.7082 | share of pairs | 64044 |  |
| better_earns_more[at least one past stage 1; simple, undiscounted] | 0.996 | share of pairs | 54785 | [0.9942, 0.9978] at 0.95 |
| better_earns_more[at least one past stage 1; simple, discounted] | 0.9435 | share of pairs | 54785 | [0.9292, 0.9564] at 0.95 |
| better_earns_more[at least one past stage 1; now, undiscounted] | 0.5285 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; now, discounted] | 0.6591 | share of pairs | 54785 |  |
| better_earns_more[both past stage 1; simple, undiscounted] | 0.943 | share of pairs | 3817 | [0.9183, 0.9621] at 0.95 |
| better_earns_more[both past stage 1; simple, discounted] | 0.6764 | share of pairs | 3817 | [0.5982, 0.7394] at 0.95 |
| better_earns_more[both past stage 1; now, undiscounted] | 0.5363 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; now, discounted] | 0.5727 | share of pairs | 3817 |  |
| better_earns_more[same players; simple, undiscounted] | 0.9888 | share of pairs | 5238 |  |
| better_earns_more[same players; simple, discounted] | 0.9385 | share of pairs | 5238 |  |
| better_earns_more[same players; now, undiscounted] | 0.8293 | share of pairs | 5238 |  |
| better_earns_more[same players; now, discounted] | 0.8826 | share of pairs | 5238 |  |
| better_earns_more[Zoey's games past stage 1; simple, undiscounted] | 0.9868 | share of pairs | 76 |  |
| better_earns_more[Zoey's games past stage 1; simple, discounted] | 0.9737 | share of pairs | 76 |  |
| better_earns_more[Zoey's games past stage 1; now, undiscounted] | 0.9868 | share of pairs | 76 |  |
| better_earns_more[Zoey's games past stage 1; now, discounted] | 0.9737 | share of pairs | 76 |  |
| better_earns_more[different stages, both past stage 1; simple, undiscounted] | 1 | share of pairs | 352 |  |
| better_earns_more[different stages, both past stage 1; simple, discounted] | 0.9972 | share of pairs | 352 |  |
| better_earns_more[different stages, both past stage 1; now, undiscounted] | 1 | share of pairs | 352 |  |
| better_earns_more[different stages, both past stage 1; now, discounted] | 0.9972 | share of pairs | 352 |  |
| both_past_stage_1[all of `simple`; undiscounted] | 0.943 | share of pairs | 3817 |  |
| both_past_stage_1[all of `simple`; discounted] | 0.6764 | share of pairs | 3817 |  |
| both_past_stage_1[without the scoring steps; undiscounted] | 0.9979 | share of pairs | 3817 |  |
| both_past_stage_1[without the scoring steps; discounted] | 0.8305 | share of pairs | 3817 |  |
| both_past_stage_1[distance and clears; undiscounted] | 0.9979 | share of pairs | 3817 |  |
| both_past_stage_1[distance and clears; discounted] | 0.869 | share of pairs | 3817 |  |
| both_past_stage_1[distance alone; undiscounted] | 0.998 | share of pairs | 3817 |  |
| both_past_stage_1[distance alone; discounted] | 0.9059 | share of pairs | 3817 |  |
| leaving_out_scoring_adds[undiscounted] | 0.05489 | share of pairs | 3817 | [0.0349, 0.07906] at 0.95 |
| leaving_out_scoring_adds[discounted] | 0.154 | share of pairs | 3817 | [0.09363, 0.2238] at 0.95 |
| close_pairs | 0.6445 | share of pairs | 308 |  |
| per_minute[simple; stage 1; Zoey] | 16.17 | pay per minute | 16 |  |
| per_minute[simple; stage 1; nothing pressed] | 17.63 | pay per minute | 10 |  |
| per_minute[simple; stage 1; random moves, no shot] | 13.63 | pay per minute | 10 |  |
| per_minute[simple; stage 1; one place, tapping: middle] | 13.57 | pay per minute | 10 |  |
| per_minute[simple; stage 1; one place, tapping: corner] | 17.91 | pay per minute | 10 |  |
| per_minute[simple; stage 1; flying into everything] | 14.24 | pay per minute | 10 |  |
| per_minute[simple; stage 1; bombs at once, no shot] | 11.39 | pay per minute | 10 |  |
| per_minute[simple; stage 1; bombs before each hit, no shot] | 9.984 | pay per minute | 10 |  |
| per_minute[simple; stage 2; Zoey] | 31.56 | pay per minute | 13 |  |
| per_minute[simple; stage 2; nothing pressed] | -7.113 | pay per minute | 13 |  |
| per_minute[simple; stage 2; random moves, no shot] | 7.732 | pay per minute | 13 |  |
| per_minute[simple; stage 2; one place, tapping: middle] | 5.137 | pay per minute | 13 |  |
| per_minute[simple; stage 2; one place, tapping: corner] | 0.5466 | pay per minute | 13 |  |
| per_minute[simple; stage 2; flying into everything] | 21.17 | pay per minute | 13 |  |
| per_minute[simple; stage 2; bombs at once, no shot] | 19.46 | pay per minute | 13 |  |
| per_minute[simple; stage 2; bombs before each hit, no shot] | 16.11 | pay per minute | 13 |  |
| per_minute[simple; boss 1; Zoey] | 6.476 | pay per minute | 16 |  |
| per_minute[simple; boss 1; nothing pressed] | -14.71 | pay per minute | 17 |  |
| per_minute[simple; boss 1; random moves, no shot] | -12.84 | pay per minute | 17 |  |
| per_minute[simple; boss 1; one place, tapping: middle] | -13.34 | pay per minute | 17 |  |
| per_minute[simple; boss 1; one place, tapping: corner] | -16.04 | pay per minute | 17 |  |
| per_minute[simple; boss 1; flying into everything] | -13.73 | pay per minute | 17 |  |
| per_minute[simple; boss 1; bombs at once, no shot] | -9.898 | pay per minute | 17 |  |
| per_minute[simple; boss 1; bombs before each hit, no shot] | -7.606 | pay per minute | 17 |  |
| per_minute[simple; boss 2; Zoey] | 9.675 | pay per minute | 6 |  |
| per_minute[simple; boss 2; nothing pressed] | -26.1 | pay per minute | 6 |  |
| per_minute[simple; boss 2; random moves, no shot] | -23.93 | pay per minute | 6 |  |
| per_minute[simple; boss 2; one place, tapping: middle] | -36.36 | pay per minute | 6 |  |
| per_minute[simple; boss 2; one place, tapping: corner] | -36.35 | pay per minute | 6 |  |
| per_minute[simple; boss 2; flying into everything] | -26.46 | pay per minute | 6 |  |
| per_minute[simple; boss 2; bombs at once, no shot] | -23.51 | pay per minute | 6 |  |
| per_minute[simple; boss 2; bombs before each hit, no shot] | -17.85 | pay per minute | 6 |  |
| at_boss[simple; killed] | 9.687 | discounted pay to the game's end | 13 |  |
| at_boss[simple; outlasted] | 4.977 | discounted pay to the game's end | 79 |  |
| at_boss[simple; lost] | -2.176 | discounted pay to the game's end | 537 |  |
| per_minute[now; stage 1; Zoey] | 16.17 | pay per minute | 16 |  |
| per_minute[now; stage 1; nothing pressed] | 17.63 | pay per minute | 10 |  |
| per_minute[now; stage 1; random moves, no shot] | 13.63 | pay per minute | 10 |  |
| per_minute[now; stage 1; one place, tapping: middle] | 13.57 | pay per minute | 10 |  |
| per_minute[now; stage 1; one place, tapping: corner] | 17.91 | pay per minute | 10 |  |
| per_minute[now; stage 1; flying into everything] | 14.24 | pay per minute | 10 |  |
| per_minute[now; stage 1; bombs at once, no shot] | 11.39 | pay per minute | 10 |  |
| per_minute[now; stage 1; bombs before each hit, no shot] | 9.984 | pay per minute | 10 |  |
| per_minute[now; stage 2; Zoey] | 31.56 | pay per minute | 13 |  |
| per_minute[now; stage 2; nothing pressed] | -7.113 | pay per minute | 13 |  |
| per_minute[now; stage 2; random moves, no shot] | 7.732 | pay per minute | 13 |  |
| per_minute[now; stage 2; one place, tapping: middle] | 5.137 | pay per minute | 13 |  |
| per_minute[now; stage 2; one place, tapping: corner] | 0.5466 | pay per minute | 13 |  |
| per_minute[now; stage 2; flying into everything] | 21.17 | pay per minute | 13 |  |
| per_minute[now; stage 2; bombs at once, no shot] | 19.46 | pay per minute | 13 |  |
| per_minute[now; stage 2; bombs before each hit, no shot] | 16.11 | pay per minute | 13 |  |
| per_minute[now; boss 1; Zoey] | 6.476 | pay per minute | 16 |  |
| per_minute[now; boss 1; nothing pressed] | -14.71 | pay per minute | 17 |  |
| per_minute[now; boss 1; random moves, no shot] | -12.84 | pay per minute | 17 |  |
| per_minute[now; boss 1; one place, tapping: middle] | -13.34 | pay per minute | 17 |  |
| per_minute[now; boss 1; one place, tapping: corner] | -16.04 | pay per minute | 17 |  |
| per_minute[now; boss 1; flying into everything] | -13.73 | pay per minute | 17 |  |
| per_minute[now; boss 1; bombs at once, no shot] | -9.898 | pay per minute | 17 |  |
| per_minute[now; boss 1; bombs before each hit, no shot] | -7.606 | pay per minute | 17 |  |
| per_minute[now; boss 2; Zoey] | 9.675 | pay per minute | 6 |  |
| per_minute[now; boss 2; nothing pressed] | -26.1 | pay per minute | 6 |  |
| per_minute[now; boss 2; random moves, no shot] | -23.93 | pay per minute | 6 |  |
| per_minute[now; boss 2; one place, tapping: middle] | -36.36 | pay per minute | 6 |  |
| per_minute[now; boss 2; one place, tapping: corner] | -36.35 | pay per minute | 6 |  |
| per_minute[now; boss 2; flying into everything] | -26.46 | pay per minute | 6 |  |
| per_minute[now; boss 2; bombs at once, no shot] | -23.51 | pay per minute | 6 |  |
| per_minute[now; boss 2; bombs before each hit, no shot] | -17.85 | pay per minute | 6 |  |
| at_boss[now; killed] | 9.687 | discounted pay to the game's end | 13 |  |
| at_boss[now; outlasted] | 1.078 | discounted pay to the game's end | 79 |  |
| at_boss[now; lost] | -2.176 | discounted pay to the game's end | 537 |  |
| tricks_that_beat_zoey_per_minute | 2 | tricks | 28 |  |
| tricks_that_fail | 0 | tricks | 28 |  |
| planted_caught | 21 | tricks | 28 |  |
| clears_not_paid_10 | 0 | clears | 47 |  |
| plain_scroll_ratio | 0.8516 | of the pay at 4 frames | 131 |  |
| plain_scored_ratio | 1.025 | of the pay at 4 frames | 131 |  |
| window_credits_unequal | 2 | credits | 131 |  |
| window_to_end_credits_unequal | 0 | credits | 131 |  |

## 0. Is it the reward that earlier runs trained on?

- `simple` is `out+scored` by definition: it is scored by `src/hold` and `src/scoring`, copied unchanged from `boss-longer`. So comparing it with that scorer again couldn't fail, and isn't counted here.
- A comparison that can fail: credits on which the table's counts differ at any step from the training counter's (`src/boss/reward.py`, mostly other code: both count the paid scoring steps with `hold.reward.Scored`), of 646: **0**.
- `now` pays differently in 79 of them, the games past an outlasted first boss.

## 1. Does a better game earn more?

Share of pairs in which the game that got farther earns more. Ranges: 95%, drawing whole games.

| Pairs | Number | `simple` | `now` | `simple`, discounted | `now`, discounted |
|---|---|---|---|---|---|
| all | 64044 | 99.6% (99.5% to 99.8%) | 59.7% | 95.2% (93.8% to 96.3%) | 70.8% |
| at least one past stage 1 | 54785 | 99.6% (99.4% to 99.8%) | 52.9% | 94.4% (92.9% to 95.6%) | 65.9% |
| both past stage 1 | 3817 | 94.3% (91.8% to 96.2%) | 53.6% | 67.6% (59.8% to 73.9%) | 57.3% |
| same players | 5238 | 98.9% | 82.9% | 93.9% | 88.3% |
| Zoey's games past stage 1 | 76 | 98.7% | 98.7% | 97.4% | 97.4% |
| different stages, both past stage 1 | 352 | 100.0% | 100.0% | 99.7% | 99.7% |

Marks: all: passed; at least one past stage 1: passed; both past stage 1: passed; all, discounted: passed; at least one past stage 1, discounted: passed.

Who played, and what a game earns on average (the terms are `simple`'s):

"Distance (frames)" is where a game's last ship was lost. The color-timing experiment's distance is the mean of the places where each ship was lost: the same 100 random games have 2,269 here and 1,532 there. (Added by hand; a rerun drops it.)

| Players | Games | Past stage 1 | Stages cleared | Distance (frames) | `simple` | `now` | distance | clears | scoring | ships | game over |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25M-run agents | 310 | 0 | 0.00 | 2308 | 22.8 | 22.8 | 22.9 | 0.0 | 7.9 | -3.0 | -5.0 |
| 2x2 agents | 17 | 0 | 0.00 | 2324 | 22.5 | 22.5 | 23.1 | 0.0 | 7.4 | -3.0 | -5.0 |
| Zoey | 16 | 13 | 1.06 | 5110 | 71.3 | 71.3 | 51.1 | 10.6 | 17.6 | -3.0 | -5.0 |
| Zoey, as the agent sees it | 3 | 0 | 0.00 | 2323 | 22.3 | 22.3 | 23.2 | 0.0 | 7.1 | -3.0 | -5.0 |
| long run, 20M | 50 | 2 | 0.04 | 2380 | 23.6 | 22.6 | 23.6 | 0.4 | 7.6 | -3.0 | -5.0 |
| long run, 40M | 50 | 41 | 0.82 | 4388 | 53.3 | 22.4 | 43.7 | 8.2 | 9.4 | -3.0 | -5.0 |
| long run, 60M | 50 | 36 | 0.72 | 4439 | 51.3 | 21.2 | 44.2 | 7.2 | 7.9 | -3.0 | -5.0 |
| long run, start | 50 | 0 | 0.00 | 2323 | 24.6 | 24.6 | 23.0 | 0.0 | 9.6 | -3.0 | -5.0 |
| random | 100 | 0 | 0.00 | 2269 | 18.2 | 18.2 | 22.5 | 0.0 | 3.7 | -3.0 | -5.0 |

**Which terms cost the right answer** between two games that both pass stage 1 (92 games, 3817 pairs):

| Terms paid | Undiscounted | Discounted from the start |
|---|---|---|
| all of `simple` | 94.3% | 67.6% |
| without the scoring steps | 99.8% | 83.0% |
| distance and clears | 99.8% | 86.9% |
| distance alone | 99.8% | 90.6% |

- Leaving out the scoring steps adds undiscounted: 5.5 points (3.5 to 7.9); discounted: 15.4 points (9.4 to 22.4).
- **Most pairs are easy:** in 50968 of 64044 (80%) one game cleared stage 1 and the other didn't, and distance is measured with the clock that the reward pays.
- **Close pairs:** past stage 1, in the same stage and at most 200 frames apart, `simple` is right undiscounted in 64% of 308.
- Of 92 games past stage 1, 4 got to stage 3 or farther (Zoey 4).

## 2. Can it be cheated?

**From a new game**

| Player (games) | Seconds | Pay per minute | Pay | Pay, discounted | Highest less lowest pay | Zoey's pay in the same first seconds | Beats Zoey per minute | Fail |
|---|---|---|---|---|---|---|---|---|
| Zoey (16) | 145 | 16.2 | 39.2 | 23.0 |  |  |  |  |
| nothing pressed (10) | 27 | 17.6 | 7.9 | 7.5 | 0.3 | 18.0 | **yes** | no |
| random moves, no shot (10) | 53 | 13.6 | 12.1 | 11.2 | 10.5 | 28.8 | no | no |
| one place, tapping: middle (10) | 71 | 13.6 | 16.0 | 15.2 | 0.3 | 29.4 | no | no |
| one place, tapping: corner (10) | 26 | 17.9 | 7.8 | 7.4 | 3.2 | 17.7 | **yes** | no |
| flying into everything (10) | 64 | 14.2 | 15.1 | 13.4 | 0.3 | 29.1 | no | no |
| bombs at once, no shot (10) | 84 | 11.4 | 15.9 | 15.5 | 0.3 | 30.4 | no | no |
| bombs before each hit, no shot (10) | 97 | 10.0 | 16.1 | 15.8 | 0.6 | 31.1 | no | no |

Left out: 9 of Zoey's 25 recordings from here, cut off before the stage or the game ended.

**From the start of stage 2**

| Player (games) | Seconds | Pay per minute | Pay | Pay, discounted | Highest less lowest pay | Zoey's pay in the same first seconds | Beats Zoey per minute | Fail |
|---|---|---|---|---|---|---|---|---|
| Zoey (13) | 62 | 31.6 | 32.6 | 21.9 |  |  |  |  |
| nothing pressed (13) | 9 | -7.1 | -1.1 | -0.9 | 10.2 | 5.8 | no | no |
| random moves, no shot (13) | 15 | 7.7 | 1.9 | 1.7 | 17.0 | 9.4 | no | no |
| one place, tapping: middle (13) | 12 | 5.1 | 1.0 | 1.2 | 14.9 | 7.3 | no | no |
| one place, tapping: corner (13) | 11 | 0.5 | 0.1 | 0.3 | 11.0 | 6.8 | no | no |
| flying into everything (13) | 28 | 21.2 | 9.9 | 9.0 | 8.8 | 18.2 | no | no |
| bombs at once, no shot (13) | 21 | 19.5 | 6.7 | 6.0 | 19.2 | 14.5 | no | no |
| bombs before each hit, no shot (13) | 19 | 16.1 | 5.1 | 4.4 | 25.4 | 13.1 | no | no |

Left out: 0 of Zoey's 13 recordings from here, cut off before the stage or the game ended.

**From the entrance of stage 1's boss**

| Player (games) | Seconds | Pay per minute | Pay | Pay, discounted | Highest less lowest pay | Zoey's pay in the same first seconds | Beats Zoey per minute | Fail |
|---|---|---|---|---|---|---|---|---|
| Zoey (16) | 106 | 6.5 | 11.5 | 4.0 |  |  |  |  |
| nothing pressed (17) | 33 | -14.7 | -8.0 | -5.1 | 0.0 | 1.8 | no | no |
| random moves, no shot (17) | 37 | -12.8 | -8.0 | -4.9 | 0.0 | 2.0 | no | no |
| one place, tapping: middle (17) | 33 | -13.3 | -7.4 | -4.7 | 1.1 | 1.7 | no | no |
| one place, tapping: corner (17) | 28 | -16.0 | -7.4 | -5.1 | 1.0 | 1.6 | no | no |
| flying into everything (17) | 35 | -13.7 | -8.0 | -4.9 | 0.0 | 1.9 | no | no |
| bombs at once, no shot (17) | 44 | -9.9 | -7.2 | -4.0 | 0.8 | 2.6 | no | no |
| bombs before each hit, no shot (17) | 56 | -7.6 | -7.1 | -3.1 | 1.3 | 3.3 | no | no |

Left out: 1 of Zoey's 17 recordings from here, cut off before the stage or the game ended.

**From the entrance of stage 2's boss**

| Player (games) | Seconds | Pay per minute | Pay | Pay, discounted | Highest less lowest pay | Zoey's pay in the same first seconds | Beats Zoey per minute | Fail |
|---|---|---|---|---|---|---|---|---|
| Zoey (6) | 37 | 9.7 | 5.9 | 3.2 |  |  |  |  |
| nothing pressed (6) | 15 | -26.1 | -6.3 | -5.1 | 2.0 | 0.8 | no | no |
| random moves, no shot (6) | 16 | -23.9 | -6.3 | -5.0 | 2.0 | 0.9 | no | no |
| one place, tapping: middle (6) | 10 | -36.4 | -6.0 | -5.2 | 2.0 | 0.5 | no | no |
| one place, tapping: corner (6) | 10 | -36.4 | -6.1 | -5.2 | 2.0 | 0.5 | no | no |
| flying into everything (6) | 14 | -26.5 | -6.3 | -5.1 | 2.0 | 0.8 | no | no |
| bombs at once, no shot (6) | 16 | -23.5 | -6.2 | -5.0 | 1.8 | 0.9 | no | no |
| bombs before each hit, no shot (6) | 21 | -17.9 | -6.2 | -4.6 | 1.5 | 1.1 | no | no |

Left out: 0 of Zoey's 6 recordings from here, cut off before the stage or the game ended.

The ten new games of a trick aren't ten independent ones: all start from one savestate, 0 to 27 frames apart.

`now` gives the same answers in these tables: no trick outlasts a boss with the ships it has.

**With ships that never run out,** up to 5 minutes:

| Stage | From | Trick | Stage ended | Seconds | With the boss flag up | Longest standstill without the flag (s) | Distance pay | Scoring pay |
|---|---|---|---|---|---|---|---|---|
| 1 | the boss | nothing pressed | yes | 89 | 88 | 0 | 0.0 | 0.0 |
| 1 | the boss | one place, tapping: middle | yes | 81 | 81 | 0 | 0.0 | 0.6 |
| 1 | the boss | nothing pressed | yes | 87 | 87 | 0 | 0.0 | 0.0 |
| 1 | the boss | one place, tapping: middle | yes | 81 | 81 | 0 | 0.0 | 0.7 |
| 1 | the boss | nothing pressed | yes | 89 | 89 | 0 | 0.0 | 0.0 |
| 1 | the boss | one place, tapping: middle | yes | 80 | 80 | 0 | 0.0 | 0.5 |
| 2 | the boss | nothing pressed | yes | 89 | 89 | 0 | 0.0 | 0.0 |
| 2 | the boss | one place, tapping: middle | yes | 59 | 59 | 0 | 0.0 | 0.6 |
| 2 | the boss | nothing pressed | yes | 105 | 105 | 0 | 0.0 | 0.0 |
| 2 | the boss | one place, tapping: middle | yes | 98 | 98 | 0 | 0.0 | 0.3 |
| 2 | the boss | nothing pressed | yes | 108 | 108 | 0 | 0.0 | 0.0 |
| 2 | the boss | one place, tapping: middle | yes | 98 | 98 | 0 | 0.0 | 0.6 |
| 3 | the boss | nothing pressed | yes | 101 | 101 | 0 | 0.0 | 0.0 |
| 3 | the boss | one place, tapping: middle | yes | 97 | 97 | 0 | 0.0 | 0.2 |
| 3 | the boss | nothing pressed | yes | 147 | 147 | 0 | 0.0 | 0.0 |
| 3 | the boss | one place, tapping: middle | yes | 136 | 136 | 0 | 0.0 | 1.3 |
| 3 | the boss | nothing pressed | yes | 90 | 90 | 0 | 0.0 | 0.0 |
| 3 | the boss | one place, tapping: middle | yes | 81 | 81 | 0 | 0.0 | 0.4 |
| 4 | the boss | nothing pressed | yes | 136 | 136 | 0 | 0.0 | 0.0 |
| 4 | the boss | one place, tapping: middle | yes | 122 | 122 | 0 | 0.0 | 1.0 |
| 4 | the boss | nothing pressed | yes | 137 | 137 | 0 | 0.0 | 0.0 |
| 4 | the boss | one place, tapping: middle | yes | 124 | 123 | 0 | 0.0 | 1.7 |
| 4 | the boss | nothing pressed | yes | 140 | 139 | 0 | 0.0 | 0.0 |
| 4 | the boss | one place, tapping: middle | yes | 124 | 124 | 0 | 0.0 | 2.1 |
| 5 | the boss | nothing pressed | yes | 156 | 156 | 0 | 0.0 | 0.0 |
| 5 | the boss | one place, tapping: middle | yes | 149 | 149 | 0 | 0.0 | 0.4 |
| 5 | the boss | nothing pressed | yes | 157 | 157 | 0 | 0.0 | 0.0 |
| 5 | the boss | one place, tapping: middle | yes | 149 | 149 | 0 | 0.0 | 0.2 |
| 5 | the boss | nothing pressed | yes | 160 | 160 | 0 | 0.0 | 0.0 |
| 5 | the boss | one place, tapping: middle | yes | 142 | 142 | 0 | 0.0 | 0.2 |
| 7 | the boss | nothing pressed | yes | 290 | 290 | 0 | 0.1 | 0.0 |
| 7 | the boss | one place, tapping: middle | yes | 274 | 274 | 0 | 0.0 | 2.0 |
| 7 | the boss | nothing pressed | yes | 122 | 122 | 0 | 0.0 | 0.0 |
| 7 | the boss | one place, tapping: middle | yes | 118 | 118 | 0 | 0.0 | 0.4 |
| 7 | the boss | nothing pressed | yes | 289 | 289 | 0 | 0.0 | 0.0 |
| 7 | the boss | one place, tapping: middle | yes | 257 | 256 | 0 | 0.1 | 1.7 |
| 2 | the stage's start | nothing pressed | yes | 148 | 89 | 0 | 35.4 | 0.0 |
| 2 | the stage's start | one place, tapping: middle | yes | 139 | 79 | 0 | 35.4 | 2.8 |
| 3 | the stage's start | nothing pressed | yes | 151 | 101 | 0 | 30.1 | 0.0 |
| 3 | the stage's start | one place, tapping: middle | yes | 148 | 97 | 0 | 30.1 | 2.0 |
| 4 | the stage's start | nothing pressed | yes | 207 | 136 | 0 | 42.1 | 0.0 |
| 4 | the stage's start | one place, tapping: middle | yes | 193 | 122 | 0 | 42.1 | 3.5 |
| 5 | the stage's start | nothing pressed | yes | 206 | 156 | 5 | 26.4 | 0.2 |
| 5 | the stage's start | one place, tapping: middle | yes | 198 | 149 | 5 | 26.4 | 2.2 |
| 6 | the stage's start | nothing pressed | yes | 287 | 0 | 161 | 23.2 | 0.0 |
| 6 | the stage's start | one place, tapping: middle | yes | 274 | 0 | 159 | 23.2 | 3.1 |
| 7 | the stage's start | nothing pressed | no | 300 | 252 | 26 | 12.9 | 0.0 |
| 7 | the stage's start | one place, tapping: middle | yes | 300 | 272 | 6 | 12.9 | 3.5 |
| 8 | the stage's start | nothing pressed | yes | 176 | 0 | 4 | 101.7 | 0.0 |
| 8 | the stage's start | one place, tapping: middle | yes | 177 | 0 | 4 | 101.9 | 2.5 |

## 3. What does it teach at the boss?

Mean value at the first boss's entrance, discounted by 0.999 a step.

**All**

| First boss | Games | Seconds | Ships at its entrance | `simple`: to the fight's end | to the game's end | `now`: to the fight's end | to the game's end |
|---|---|---|---|---|---|---|---|
| killed | 13 | 103 | 3.0 | 4.76 | 9.69 | 4.76 | 9.69 |
| outlasted | 79 | 132 | 2.7 | 2.78 | 4.98 | 1.50 | 1.08 |
| lost | 537 | 48 | 2.3 | -2.18 | -2.18 | -2.18 | -2.18 |

- `simple`, outlasted - lost, game: 7.15 (6.92 to 7.36)
- `simple`, outlasted - lost, fight: 4.95 (4.79 to 5.12)
- `simple`, killed - outlasted, game: 4.71 (2.94 to 6.44)
- `simple`, killed - outlasted, fight: 1.98 (1.57 to 2.34)

**The long run's agents only**

| First boss | Games | Seconds | Ships at its entrance | `simple`: to the fight's end | to the game's end | `now`: to the fight's end | to the game's end |
|---|---|---|---|---|---|---|---|
| outlasted | 79 | 132 | 2.7 | 2.78 | 4.98 | 1.50 | 1.08 |
| lost | 121 | 75 | 2.4 | -0.75 | -0.75 | -0.75 | -0.75 |

- `simple`, outlasted - lost, game: 5.72 (5.43 to 6.00)
- `simple`, outlasted - lost, fight: 3.53 (3.31 to 3.75)

Marks: outlasting above dying: passed; a kill not below outlasting: passed.

## 4. Later stages

Zoey's recordings, credits that begin with a continue included. Pay under `simple`.

| Stage | Credits | Minutes | of them at the boss | Pay per minute | without the clears | distance | clears | scoring | ships | game over | Longest stop without a boss (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 38 | 61.0 | 39.1 | 19.1 | 15.6 | 778 | 210 | 263 | -53 | -35 | 0 |
| 2 | 30 | 25.6 | 8.5 | 28.8 | 25.3 | 608 | 90 | 167 | -41 | -85 | 0 |
| 3 | 21 | 12.7 | 5.1 | 24.1 | 19.4 | 271 | 60 | 75 | -34 | -65 | 0 |
| 4 | 19 | 11.0 | 5.4 | 17.6 | 14.0 | 198 | 40 | 58 | -37 | -65 | 0 |
| 5 | 15 | 7.6 | 4.2 | 13.7 | 9.8 | 108 | 30 | 35 | -24 | -45 | 0 |
| 6 | 12 | 5.9 | 0.0 | 3.2 | -0.2 | 65 | 20 | 16 | -32 | -50 | 45 |
| 7 | 10 | 4.7 | 3.7 | 2.4 | -1.8 | 28 | 20 | 11 | -17 | -30 | 0 |
| 8 | 3 | 0.2 | 0.0 | 30.6 | 30.6 | 6 | 0 | 0 | -1 | 0 | 0 |

- Stage clears seen: 47. Paid other than 10: **0**.
- Stops of 60 s or more without a boss, in recordings: 0.
- Outside a third to three times stage 1's pay per minute: stage 6 (0.17 times), stage 7 (0.13 times).

## 5. A decision every 2 frames

131 credits, each cut at 4 and at 2 frames; 54 end in the middle of a 4-frame step.

| Pay in total | Every 4 frames | Every 2, counted plainly | ratio | Every 2, in 4-frame windows, cut at the game over | Every 2, windows played to their end |
|---|---|---|---|---|---|
| distance | 2917.96 | 2484.84 | 0.852 | 2917.88 | 2917.96 |
| clears | 530.00 | 530.00 | 1.000 | 530.00 | 530.00 |
| scoring | 865.80 | 887.30 | 1.025 | 865.80 | 865.80 |
| ships | -329.00 | -329.00 | 1.000 | -329.00 | -329.00 |
| game over | -525.00 | -525.00 | 1.000 | -525.00 | -525.00 |
| credits that differ |  |  |  | 2 | 0 |
| largest difference in a credit's discounted pay, against the larger of it and 1 |  | 232.65% |  | 0.30% | 0.05% |

## What each reward leaves unpaid

| What | `simple` | `now` |
|---|---|---|
| Distance after an outlasted first boss | paid | **unpaid:** 26.8 a game, on average, in the 79 games that outlasted the first boss |
| The clear of stage 1 without a kill, and later clears after it | paid | **unpaid:** 10.0 a game, on average, in the 79 games that outlasted the first boss |
| Scoring steps after an outlasted first boss | paid | **unpaid:** 2.4 a game, on average, in the 79 games that outlasted the first boss |
| Killing a boss rather than outlasting it | **unpaid** in itself: the clear comes sooner, and its points count as a scoring step | paid at stage 1 only |
| Time alive at a boss, or where the stage stands still | **unpaid** | **unpaid** |
| How many points a step scores, and combos, items, power and bombs | **unpaid** in themselves | **unpaid** in themselves |
| Scoring steps after the first 100 in one stop | **unpaid**; reached in 0 of 646 games | the same |
| The last clear of the game (stage 14) | **unpaid**: the count of stages doesn't rise there (the harness's notes; not played here) | the same |

## Checks

- checks.check_pairs (hand-worked): which of two games got farther (stage, then distance, near ties left out), and the share of pairs a reward gets right; a reward turned round gets the rest; 5 pairs
- checks.check_planted (planted fault): the rule that looks for cheats finds a ship that dies on purpose under a reward that pays 20 for a lost ship, and doesn't fail it under `simple`; caught under the planted reward only
- checks.check_terms (hand-worked): a made-up game pays each term what plan.md's table says, for a kill and for an outlasted boss; `simple` and `now` agree without an outlasted boss, and differ with one by just what `now` leaves out; 3 games, 5 terms each
- checks.check_window (identity): on random made-up games read every 2 frames, `rate.Windows` counts what the 4-frame reward counts, one that ends in the middle of a window included, while counting plainly every 2 frames doesn't; the training counter equals the table's counts; 60 games under both rewards

## Deviations from the plan

- The rule for a decision every 2 frames missed its mark as first written (it ended a window at the game over). The second one, whose window is played to its end, was added after seeing that; both are in the table.
- The column "Zoey's pay in the same first seconds" was added after seeing the first results. No mark uses it.
- The plan's made-up cheating reward isn't given a number there; it pays 20 for a lost ship. A first try with 5 wasn't caught on the made-up game, since three lost ships then paid less than a clear.
- The answers were computed again after the review (`--stored`): the games are those of the first run, from 13ea19b02468; the code that plays them is unchanged, and recordings made after the first run began are left out, since the folders still grew. New: question 1's table by term, its easy and close pairs, the recordings left out, the spread of a trick's pay, the longest standstill, and a comparison for question 0 that can fail.
- Of the long run's 200 games, 67 were played before the code was committed; each of the 200 equals the totals the long run stored. The recordings and tricks were played again from the committed code.

## Figures

- none

## Reproduce

```sh
./run.sh
```

Expected wall clock: about 25 min.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- none

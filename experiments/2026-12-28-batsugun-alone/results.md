# batsugun-alone - can our agent learn Batsugun Special Version from nothing?: results

**By the plan's marks: unclear.** After 40M frames the two agents lose 2.18 and 2.04 ships a minute in 100 test games each. "It learns" needs both at most 1.92, "it doesn't" both over 2.48.

**Beside the marks, both are clearly better than any ship we found that doesn't look:** they reach the first boss in 74 and 81 of 100 games and pass stage 1 in 20 and 38, each time by beating the boss. The second number is probably a good draw: in training it was 26. The best blind ship reaches the boss in 32 and never passes the stage; no random or blind game of ours ever did. Two agents give a lead, not a finding.

![Ships lost a minute, in the test games and in training](figures/answer.png)

Experiment `2026-12-28-batsugun-alone`, two agents (seeds 1 and 2) from nothing to 40M frames each, trained on 2026-12-28 at research `4ff3f8f6`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## The marks

|  | It learns | It doesn't | Agent 1 | Agent 2 |
| --- | --- | --- | --- | --- |
| Ships lost a minute | both at most 1.92 | both over 2.48 | 2.18 (2.09 to 2.28) | 2.04 (1.95 to 2.13) |
| Reaches the first boss, of 100 games | both at least 50 |  | 74 | 81 |

The ranges are 95%, for luck in the test games alone. The best blind ship loses 2.75, random play 3.65. So the agents lose 0.79 and 0.74 times as many as the blind ship; the mark is 0.70.

- **The plan expected this:** for agents at 0.7 to 0.9 times the blind ship, "unclear" is the answer in 72 to 93% of cases.
- **The early stop didn't fire:** from 18M to 20M frames they lost 2.57 and 2.51 in training; both over 2.80 would have stopped them.

**What follows, by the plan:** Batsugun still joins the three games, and this pair is the comparison at 40M frames. The three-game network is only called better or worse than it, never "has learned Batsugun".

## On the way

| Frames | Ships lost a minute, tests | In training, the 2M frames before | Reaches the boss | Passes stage 1 | Return | Score |
| --- | --- | --- | --- | --- | --- | --- |
| 10M | 2.98 and 2.74 | 3.06 and 2.97 | 21 and 31 | 0 and 2 | 51.5 and 55.5 | 34,221 and 38,447 |
| 20M | 2.52 and 2.48 | 2.57 and 2.51 | 44 and 56 | 8 and 7 | 61.4 and 61.2 | 44,490 and 44,824 |
| 30M | 2.49 and 2.43 | 2.29 and 2.26 | 57 and 53 | 1 and 14 | 61.2 and 63.2 | 44,082 and 49,887 |
| 40M | 2.18 and 2.04 | 2.18 and 2.11 | 74 and 81 | 20 and 38 | 70.7 and 77.4 | 56,522 and 68,364 |
| Best blind ship | 2.75 |  | 32 | 0 | 43.1 | 30,058 |
| Random play | 3.65 |  | 1 | 0 | 36.3 | 25,303 |

**Whether more frames would help is open.** The test games were better at 40M frames than at 30M, for both agents, but agent 1's network at 30M was a weak one (below). In training nearly all of the gain came before about 33M frames, and from 32M on it was about level:

| In training, the 2M frames to | 28M | 30M | 32M | 34M | 36M | 38M | 40M |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ships lost a minute, agent 1 | 2.42 | 2.29 | 2.30 | 2.20 | 2.19 | 2.16 | 2.18 |
| Ships lost a minute, agent 2 | 2.33 | 2.26 | 2.27 | 2.16 | 2.16 | 2.22 | 2.11 |
| First boss beaten, of 100 games, agent 1 | 8 | 12 | 15 | 19 | 18 | 23 | 21 |
| First boss beaten, of 100 games, agent 2 | 14 | 16 | 21 | 24 | 25 | 21 | 26 |

8M frames are too few to call it a standstill.

**Agent 2's 38 stage passes at 40M are probably a good draw.** In the training just before it passed the stage in 26 of 100 games; agent 1's 20 fit its 21.

![The test games](figures/tests.png)

![The training](figures/training.png)

## The first boss, beside Gunbird

Of 100 test games, how many reach the first boss and how many beat it and pass stage 1. The first Gunbird pair was trained with Batsugun's settings, so **it is the one to compare with**.

| Frames | Batsugun: reach | Batsugun: pass | Gunbird, same settings: reach | Gunbird, same settings: pass |
| --- | --- | --- | --- | --- |
| 20M | 44 and 56 | 8 and 7 | 100 and 100 | 0 and 0 |
| 40M | 74 and 81 | 20 and 38 | 100 and 100 | 0 and 0 |
| 80M | not trained | not trained | 99 and 100 | 27 and 13 |

Gunbird's two other pairs were trained otherwise and stand beside it:

| Gunbird pair | Settings | Pass at 20M | at 40M | at 80M |
| --- | --- | --- | --- | --- |
| 1 | as Batsugun's: a decision every 4 frames | 0 and 0 | 0 and 0 | 27 and 13 |
| 2 | a decision every 2 frames | 0 and 0 | 0 and 0 | 20 and 4 |
| 3 | as Batsugun's, but in training half of the new ships had a stronger shot | 0 and 0 | 0 and 0 | not tested |

**Batsugun's agents beat their first boss much earlier than Gunbird's did.** That is shown. Gunbird's agents reach theirs in 98 to 100 of 100 games at 20M and 40M frames, more often than Batsugun's, so they fail in the fight itself. It doesn't show that Batsugun's agents learn better: the bosses, the bombs and the way there differ, and we haven't measured which fight is harder.

## Why the test games stood still from 20M to 30M frames

Asked after the results, outside the marks. Training fell from 2.57 and 2.51 ships a minute to 2.29 and 2.26, while the test games went from 2.52 and 2.48 to 2.49 and 2.43.

**For agent 1, because a test plays one saved network, and its network at 30M was a weak one.** The games' luck isn't the reason there. Agent 2's smaller gap can still be luck. A general gap between training and tests there isn't.

**Shown:**

- **The two are played alike.** Both play whole games from the first stage, with the same random wait of up to 30 frames before the first move, the same 25% of repeated buttons, and buttons drawn by chance from the network's odds. A lost ship ends no game in either. The one difference is the longest game, 10 minutes in the tests and 80 in training, and no test game was cut. A sameness check on loading found the network's outputs equal to within 0.00001.
- **There is no general gap.** For 30 stored networks we set the test games against the log around the same frames. Gunbird's third pair is left out, as its training had stronger shots than its tests:

| Game | Networks | Tests against the log, on average | Spread | Spread from luck alone |
| --- | --- | --- | --- | --- |
| Batsugun | 8 | +0.8% | 5.3% | 2.6% |
| Gunbird | 12 | -0.3% | 3.4% | 2.8% |
| Gunhed | 10 | -1.0% | 4.2% | 2.9% |

- **It is agent 1's network, not its 100 games.** We played both 30M networks again on 100 starts these agents had not been tested on. There agent 1's lost 8.5% more ships than in the training around it, about 4 times the luck of that comparison:

| Network at 30M | Training around it | The test games | Fresh starts | Both together |
| --- | --- | --- | --- | --- |
| agent 1 | 2.23 | 2.49 | 2.42 | 2.45 (2.39 to 2.53) |
| agent 2 | 2.32 | 2.43 | 2.41 | 2.42 (2.32 to 2.51) |

- **The boss tells the same:** agent 1's network at 30M passed stage 1 in 7 of these 200 games, while the training around it did in 16 of 100. Agent 2's did in 29 of 200, its training in 16 of 100.
- **One other network lies clearly further off than luck explains:** Gunhed's agent 1 at 80M frames, 10% better in the tests than in its log. Without it and agent 1's network at 30M the spread in Gunhed and Batsugun is what luck gives. Gunbird is borderline.

**A guess:** the network swings from update to update, and the log, an average over the networks of about 240 updates, hides that. We save too seldom to see it. Why agent 1's was weak at just that moment we can't say.

**How far 100 games can tell:** their luck is 2 to 3% in ships lost a minute, so 5% between two networks can be chance. For passing stage 1 it is wide: 8 and 7 of 100 at 20M frames can't be told from 14.

**What it means for this reading:** little. At 40M frames tests and training agree in ships lost, 2.18 and 2.04 against 2.18 and 2.11, and both read "unclear". For later marks, testing two or three networks saved close together would be safer than one.

## What this can't say

- **That they learned Batsugun, or that they can't.** By the plan neither is shown.
- **Whether they dodge.** Beating the boss without looking has never happened in our games, but fewer ships lost can also come from a good place and well-used bombs.
- **Whether more frames would help.** In training both agents were about level from 32M frames on (above).
- **Whether a better blind ship exists** than the one that sets the marks.

## Verdicts

| Claim | Verdict | Evidence |
| --- | --- | --- |

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
| --- | --- | --- | --- | --- |
| ships_per_min[agent 1, 10M] | 2.976 | lost ships a minute of play | 100 | [2.853, 3.105] at 0.95 |
| return[agent 1, 10M] | 51.49 | reward of a game | 100 | [49.2, 53.7] at 0.95 |
| score[agent 1, 10M] | 3.422e+04 | points a game | 100 | [3.266e+04, 3.581e+04] at 0.95 |
| bombs[agent 1, 10M] | 8.74 | a game | 100 | [8.65, 8.83] at 0.95 |
| reached_boss[agent 1, 10M] | 21 | games | 100 |  |
| past_stage_1[agent 1, 10M] | 0 | games | 100 |  |
| boss_beaten[agent 1, 10M] | 0 | games | 100 |  |
| cut_off[agent 1, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 1, 20M] | 2.52 | lost ships a minute of play | 100 | [2.408, 2.642] at 0.95 |
| return[agent 1, 20M] | 61.36 | reward of a game | 100 | [58.75, 64.07] at 0.95 |
| score[agent 1, 20M] | 4.449e+04 | points a game | 100 | [4.09e+04, 4.828e+04] at 0.95 |
| bombs[agent 1, 20M] | 8.65 | a game | 100 | [8.54, 8.76] at 0.95 |
| reached_boss[agent 1, 20M] | 44 | games | 100 |  |
| past_stage_1[agent 1, 20M] | 8 | games | 100 |  |
| boss_beaten[agent 1, 20M] | 8 | games | 100 |  |
| cut_off[agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[agent 1, 30M] | 2.489 | lost ships a minute of play | 100 | [2.392, 2.592] at 0.95 |
| return[agent 1, 30M] | 61.24 | reward of a game | 100 | [59.14, 63.34] at 0.95 |
| score[agent 1, 30M] | 4.408e+04 | points a game | 100 | [4.133e+04, 4.728e+04] at 0.95 |
| bombs[agent 1, 30M] | 8.56 | a game | 100 | [8.44, 8.68] at 0.95 |
| reached_boss[agent 1, 30M] | 57 | games | 100 |  |
| past_stage_1[agent 1, 30M] | 1 | games | 100 |  |
| boss_beaten[agent 1, 30M] | 1 | games | 100 |  |
| cut_off[agent 1, 30M] | 0 | games | 100 |  |
| ships_per_min[agent 1, 40M] | 2.182 | lost ships a minute of play | 100 | [2.093, 2.283] at 0.95 |
| return[agent 1, 40M] | 70.71 | reward of a game | 100 | [67.53, 73.89] at 0.95 |
| score[agent 1, 40M] | 5.652e+04 | points a game | 100 | [5.185e+04, 6.145e+04] at 0.95 |
| bombs[agent 1, 40M] | 8.53 | a game | 100 | [8.42, 8.64] at 0.95 |
| reached_boss[agent 1, 40M] | 74 | games | 100 |  |
| past_stage_1[agent 1, 40M] | 20 | games | 100 |  |
| boss_beaten[agent 1, 40M] | 20 | games | 100 |  |
| cut_off[agent 1, 40M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 10M] | 2.741 | lost ships a minute of play | 100 | [2.625, 2.863] at 0.95 |
| return[agent 2, 10M] | 55.52 | reward of a game | 100 | [53.27, 57.76] at 0.95 |
| score[agent 2, 10M] | 3.845e+04 | points a game | 100 | [3.628e+04, 4.091e+04] at 0.95 |
| bombs[agent 2, 10M] | 8.63 | a game | 100 | [8.53, 8.72] at 0.95 |
| reached_boss[agent 2, 10M] | 31 | games | 100 |  |
| past_stage_1[agent 2, 10M] | 2 | games | 100 |  |
| boss_beaten[agent 2, 10M] | 2 | games | 100 |  |
| cut_off[agent 2, 10M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 20M] | 2.475 | lost ships a minute of play | 100 | [2.367, 2.593] at 0.95 |
| return[agent 2, 20M] | 61.2 | reward of a game | 100 | [58.54, 63.85] at 0.95 |
| score[agent 2, 20M] | 4.482e+04 | points a game | 100 | [4.149e+04, 4.862e+04] at 0.95 |
| bombs[agent 2, 20M] | 8.69 | a game | 100 | [8.59, 8.79] at 0.95 |
| reached_boss[agent 2, 20M] | 56 | games | 100 |  |
| past_stage_1[agent 2, 20M] | 7 | games | 100 |  |
| boss_beaten[agent 2, 20M] | 7 | games | 100 |  |
| cut_off[agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 30M] | 2.426 | lost ships a minute of play | 100 | [2.3, 2.559] at 0.95 |
| return[agent 2, 30M] | 63.23 | reward of a game | 100 | [59.94, 66.58] at 0.95 |
| score[agent 2, 30M] | 4.989e+04 | points a game | 100 | [4.545e+04, 5.457e+04] at 0.95 |
| bombs[agent 2, 30M] | 8.57 | a game | 100 | [8.45, 8.68] at 0.95 |
| reached_boss[agent 2, 30M] | 53 | games | 100 |  |
| past_stage_1[agent 2, 30M] | 14 | games | 100 |  |
| boss_beaten[agent 2, 30M] | 14 | games | 100 |  |
| cut_off[agent 2, 30M] | 0 | games | 100 |  |
| ships_per_min[agent 2, 40M] | 2.04 | lost ships a minute of play | 100 | [1.952, 2.13] at 0.95 |
| return[agent 2, 40M] | 77.41 | reward of a game | 100 | [73.73, 81.32] at 0.95 |
| score[agent 2, 40M] | 6.836e+04 | points a game | 100 | [6.235e+04, 7.47e+04] at 0.95 |
| bombs[agent 2, 40M] | 8.71 | a game | 100 | [8.61, 8.8] at 0.95 |
| reached_boss[agent 2, 40M] | 81 | games | 100 |  |
| past_stage_1[agent 2, 40M] | 38 | games | 100 |  |
| boss_beaten[agent 2, 40M] | 38 | games | 100 |  |
| cut_off[agent 2, 40M] | 0 | games | 100 |  |
| ships_per_min_fresh_starts[agent 1, 30M] | 2.421 | lost ships a minute of play | 100 | [2.329, 2.525] at 0.95 |
| past_stage_1_fresh_starts[agent 1, 30M] | 6 | games | 100 |  |
| ships_per_min_fresh_starts[agent 2, 30M] | 2.407 | lost ships a minute of play | 100 | [2.276, 2.549] at 0.95 |
| past_stage_1_fresh_starts[agent 2, 30M] | 15 | games | 100 |  |
| entry_differences | 0 | values | 93010 |  |
| reward_differences | 0 | steps | 83707 |  |
| single_game_differences | 0 | values | 48 |  |

## Checks

- **The smoke** passed on the Mac and on the PC at the commit that trained.
- **On the real games** (`--stage look`, on the Mac, at that commit): passed. 0 differences to the code and harness that trained Gunbird's and Gunhed's agents, in 48 games; 0 Batsugun steps paid otherwise than the rule, worked out a second time; 0 reads that differ from the harness's own, over all 14 stages.
- **On the PC's card:** the pause with a made-up watcher, then the save, load and resume, bit for bit, and the speed test at 1,652 decisions a second, 92% of two Gunbird runs.
- **Both buttons, pressed on the PC in the first minutes:** after the pause button both runs were off the card in 3 seconds. After the other both trained again within 12 seconds, with 0 iterations lost.
- **The pause with the PC's own watcher hasn't passed.** Zoey put that test off on 2026-12-27. Leaving the card was seen live that day; the return after 5 idle minutes never was.
- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute or the reading differ.

## Deviations from the plan

- **The live test of the pause was put off,** and the training began without it. The training's own records say so.
- **Added after the results:** 200 games of the two 30M networks on starts 1100 to 1199. No mark reads them.
- **The early stop's mark rested on eight agents of other games, two of which had stronger shots in training.** It should have rested on six. Those lost 1.20 times as many ships in the logs at 20M as in the tests at 40M, not 1.22; the mark by the plan's rule would then be 2.73, not 2.80. It changes nothing here: the agents were at 2.57 and 2.51.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). Its `inputs` are those of the commit that trained. After it only a comment in run.sh changed. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

- [answer.png](figures/answer.png), [tests.png](figures/tests.png) and [training.png](figures/training.png), above.

## Reproduce

```sh
python3 experiments/2026-12-28-batsugun-alone/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-28-batsugun-alone/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in about a minute. The training isn't repeated. The checks are `./run.sh --smoke`, about 15 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --old-harness <a built checkout of the harness at 993122e2>`, about 10 minutes, with the plan's tolerances: `single_game_differences` 0, `reward_differences` 0 and `entry_differences` 0.

## Notes

- **Training:** 3.4 hours for both agents, no fault, one pause (16 seconds, the test of the buttons). Peak on the card 7.9 GB.
- **Test games:** 800, none cut off at 10 minutes.
- **Downloads:** the harness's new version, a few MB.

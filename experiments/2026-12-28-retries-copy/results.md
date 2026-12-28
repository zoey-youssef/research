# retries-copy - does an agent improve by learning from its own games with retries, more than from its plain games?: results

<!-- after.py: short -->

**Learning from its own games with retries didn't make the agent better in either game. The plan's reading is "no use for copying", and the test ended after round one, as its rule says.**

- **Retry side against plain side, ships lost a minute:** Gunbird 1.50 against 1.42, Gunhed 1.30 against 1.28. Lower is better.
- **Neither side came out better than the agent it started from** (1.38 and 1.22).
- **No sign of hiding:** at the same places the retry side earned 1.04 times the plain side's points in Gunbird and 0.97 times in Gunhed.
- **Very unlikely now, by a simulation that guesses how much trainings differ:** a gain of 20% or more in both games, for this way of learning. The test had one agent a game and one training a side.
- **Still open:** a small gain, other ways of learning from retries than copying their buttons, and retries from more varied games. The retry side learned from 36 games, the plain side from 90, with equally many decisions.

<!-- end: short -->

Experiment `2026-12-28-retries-copy`, run on 2026-12-28 at research `bf1b986e94ef` (code id `inputs.src` `5788febed885`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| playback_differences | 0 | 1 | 4 |  |
| gunbird_ships_times | 1.057 | 1 | 200 | [0.9678, 1.153] at 0.95 |
| gunbird_points_same_places_times | 1.036 | 1 | 200 | [0.9717, 1.106] at 0.95 |
| gunbird_points_stretch_times | 1.066 | 1 | 200 | [0.9655, 1.178] at 0.95 |
| gunbird_plain_gain | 0.9754 | 1 | 200 |  |
| gunbird_plain_over_agent | 1.029 | 1 | 200 |  |
| gunbird_retry_1_ships_per_min | 1.505 | 1/min | 100 |  |
| gunbird_plain_1_ships_per_min | 1.424 | 1/min | 100 |  |
| gunbird_agent_ships_per_min | 1.383 | 1/min | 100 |  |
| gunbird_random_ships_per_min | 3.009 | 1/min | 100 |  |
| gunhed_ships_times | 1.016 | 1 | 200 | [0.9572, 1.078] at 0.95 |
| gunhed_points_same_places_times | 0.965 | 1 | 200 | [0.9059, 1.03] at 0.95 |
| gunhed_points_stretch_times | 0.9184 | 1 | 200 | [0.8153, 1.038] at 0.95 |
| gunhed_plain_gain | 0.9524 | 1 | 200 |  |
| gunhed_plain_over_agent | 1.047 | 1 | 200 |  |
| gunhed_retry_1_ships_per_min | 1.299 | 1/min | 100 |  |
| gunhed_plain_1_ships_per_min | 1.278 | 1/min | 100 |  |
| gunhed_agent_ships_per_min | 1.221 | 1/min | 100 |  |
| gunhed_random_ships_per_min | 2.426 | 1/min | 100 |  |
| gunhed_blind_ships_per_min | 2.047 | 1/min | 100 |  |

## The reading

**No use for copying** after 1 round(s) of training. All ratios are the retry side's over the plain side's.

| | Ships a minute | Points a minute, same places | Every retry network under every plain one | Fewer ships than the agent | Plain side's gain | Plain side's ships, times the agent's | Blind player as good |
|---|---|---|---|---|---|---|---|
| Gunbird | 1.06 (0.97 to 1.15) | 1.04 (0.97 to 1.11) | no | no | 0.98 | 1.03 | none played |
| Gunhed | 1.02 (0.96 to 1.08) | 0.97 (0.91 to 1.03) | no | no | 0.95 | 1.05 | no |

## Beside the marks

No mark reads these.

| | Points a minute on the stretch, any place | Ships a minute on the stretch | Ships, starts that the games with retries have | Ships, other starts | Minutes that count at the same places |
|---|---|---|---|---|---|
| Gunbird | 1.07 (0.97 to 1.18) | 1.11 (0.99 to 1.26) | 0.99 (0.89 to 1.11), 61 starts | 1.17 (1.01 to 1.35), 39 starts | 100% |
| Gunhed | 0.92 (0.82 to 1.04) | 1.01 (0.94 to 1.09) | 0.99 (0.91 to 1.07), 61 starts | 1.06 (0.97 to 1.16), 39 starts | 96% |

<!-- after.py: means -->

## What it means

Written after the reading was known. No mark reads any of it.

**What training on costs by itself.** Ships a minute, times those of the agent that both sides started from:

| | Retry side | Plain side | Both together |
|---|---|---|---|
| Gunbird | 1.09 (0.99 to 1.19) | 1.03 (0.93 to 1.13) | 1.06 (0.97 to 1.15) |
| Gunhed | 1.06 (1.01 to 1.12) | 1.05 (0.99 to 1.11) | 1.06 (1.01 to 1.10) |

- **The agent itself lost the fewest ships in both games.** The plain side's games hold nothing it doesn't already do, so its number is the price of training on: by these games about 3 and 5%. Its ranges include 1, so the price could also be zero.
- **In Gunhed the retry side lost more ships than the agent,** by more than luck between games explains, and so do both sides together. The other ranges include 1. No range covers luck between trainings.
- **A gain had to pay that price first.** "Improve" also asks for fewer ships than the agent. Retries that really save about 5% would only bring the retry side back to about the agent's level.
- **Retry side over plain side is the effect of the retries only if training on costs both the same.** One training a side can't show that.
- **Longer training didn't help in Gunbird.** The button error on the games kept aside was lowest at the first look: retry side 2.432 at update 250, 2.478 at the end; plain side 2.882 at update 250, 2.912 at the end.

**The retry side learned from less varied games, and that may be why copying didn't help.** It had 36 games whose starts wait in 14 different ways, the plain side 90 games with 28 (without the games kept aside). Both had equally many decisions. Ships a minute, retry side over plain side, on test games that begin like a game with retries and on the others:

| | Starts the games with retries have | Other starts | Other over known |
|---|---|---|---|
| Gunbird | 0.99 (0.89 to 1.11) | 1.17 (1.01 to 1.36) | 1.18 (0.98 to 1.42) |
| Gunhed | 0.99 (0.91 to 1.07) | 1.06 (0.97 to 1.16) | 1.07 (0.95 to 1.21) |

- **A hint only.** On known starts the two sides are level, on the others the retry side does worse. But both ranges in the last column include 1.
- **It limits what this test says about retries.** They may teach something that didn't show because the games were too few and too alike. The test can't tell that from retries that teach nothing.

**What the test rules out.** How often it would end like this, after round one, for a true effect that is the same in both games:

| True effect of the retries | Trainings alike differ by 3 to 10% (the plan's guess) | By 15 to 20% |
|---|---|---|
| None | 24 to 25% | 24 to 25% |
| 10% fewer ships lost | 0 to 6% | 10 to 13% |
| 20% fewer ships lost | 0% | 2 to 5% |
| 30% fewer ships lost | 0% | 0 to 1% |

- **A gain of 20% or more in both games is very unlikely.**
- **A gain of about 10% is unlikely, but not ruled out.** Smaller ones are more open still. With no effect at all the test ends this early only in about one of four cases, so "no use" is a reading by the plan's rule, not proof of no effect.
- **The wider column** is there because agents trained alike from fresh weights turned out to differ by 5 to 27% (`2026-12-27-two-games-taught`). Whether that holds for networks that train on from the same weights is open: here each side was trained only once a game.

**What the plan expected:** "no use" at about 45% and "unclear" at 35%, because most decisions in these games are the agent's own, unselected. That is how it came out.

**What it doesn't test:**

- **Other ways of learning from retries:** only the tries that live most often, as places to start practice from, or with rewards instead of copied buttons.
- **Retries from more games with more different starts.**
- **Other agents, or fresh weights.** This was one agent a game, with 40 games with retries each.

<!-- end: means -->

## The test games

| | Ships a minute | On the stretch: ships a minute | points a minute | shot down | Score a game | Minutes a game | Past the stretch |
|---|---|---|---|---|---|---|---|
| Gunbird, retry-1 | 1.50 | 1.46 | 18854 | 52.3% | 37164 | 2.0 | 13% |
| Gunbird, plain-1 | 1.42 | 1.31 | 17683 | 52.4% | 36536 | 2.1 | 27% |
| Gunbird, agent | 1.38 | 1.27 | 16842 | 52.5% | 35701 | 2.2 | 28% |
| Gunbird, random | 3.01 | 3.01 | 20449 | 50.0% | 20389 | 1.0 | 0% |
| Gunhed, retry-1 | 1.30 | 1.27 | 9391 | 56.6% | 26159 | 2.7 | 6% |
| Gunhed, plain-1 | 1.28 | 1.26 | 10225 | 56.5% | 29302 | 2.8 | 5% |
| Gunhed, agent | 1.22 | 1.22 | 10125 | 56.5% | 30416 | 3.0 | 1% |
| Gunhed, random | 2.43 | 2.42 | 8032 | 50.0% | 10737 | 1.3 | 4% |
| Gunhed, blind | 2.05 | 2.05 | 4903 | 55.7% | 7186 | 1.5 | 0% |

## Distance to the agent

| | Lowest error at update | Button error: before | played | From the agent, on retry games | on plain games | Weights moved |
|---|---|---|---|---|---|---|
| Gunbird, retry-1 | 250, averaged | 2.3500 | 2.4784 | 0.1434 | 0.1234 | 19.8% |
| Gunbird, plain-1 | 250, averaged | 2.8082 | 2.9124 | 0.1691 | 0.0966 | 19.4% |
| Gunhed, retry-1 | 3750, averaged | 3.1632 | 3.1848 | 0.0321 | 0.0531 | 24.1% |
| Gunhed, plain-1 | 3750, trained | 3.0743 | 3.1004 | 0.0336 | 0.0275 | 24.0% |

## The free check

| | Points a minute | Times plain | Times plain, same places | Shot held | Shot down | Shot down, times plain | New presses a minute | Ships a minute |
|---|---|---|---|---|---|---|---|---|
| Gunbird, plain | 18064 | 1 | 1 | 52.5% | 52.5% | 1 | 207 | 1.32 |
| Gunbird, retries, own | 13958 | 0.77 (0.64 to 0.91) | 0.99 (0.83 to 1.15) | 55.3% | 55.2% | 1.05 (1.04 to 1.07) | 203 | 0.02 |
| Gunbird, retries, pushed | 14795 | 0.82 (0.69 to 0.95) | 1.04 (0.89 to 1.20) | 55.1% | 55.1% | 1.05 (1.04 to 1.06) | 202 | 0.00 |
| Gunbird, retries, both | 14377 | 0.80 (0.70 to 0.90) | 1.01 (0.90 to 1.13) | 55.2% | 55.2% | 1.05 (1.04 to 1.06) | 202 | 0.01 |
| Gunhed, plain | 10497 | 1 | 1 | 56.5% | 56.6% | 1 | 207 | 1.20 |
| Gunhed, retries, own | 12660 | 1.21 (1.07 to 1.37) | 1.16 (1.04 to 1.31) | 61.8% | 61.8% | 1.09 (1.07 to 1.11) | 199 | 0.10 |
| Gunhed, retries, pushed | 12596 | 1.20 (1.07 to 1.35) | 1.20 (1.08 to 1.33) | 62.5% | 62.6% | 1.11 (1.08 to 1.13) | 195 | 0.02 |
| Gunhed, retries, both | 12629 | 1.20 (1.09 to 1.34) | 1.18 (1.07 to 1.30) | 62.1% | 62.2% | 1.10 (1.08 to 1.12) | 197 | 0.06 |

## Checks

- checks.check_batches (second way): the same batches in the same order from a fast playback with a slow training and from a slow playback with a fast one, each picture with its own decision; the playback is made up, the stock is the training's; 60 batches of 8 equal
- checks.check_counting (examples): points, ships and the shot on the stretch against sums by hand; the same places against a made-up case where only the place differs; a job that fails stops the rest, and too little free disk stops a stage; all equal, all stops seen
- checks.check_deal (Hypothesis): both sides get equally many decisions, whole starts are kept aside, the smaller side loses nothing, rounds are dealt differently, and decisions that two games share are found; 100 examples
- checks.check_marks (examples): every reading, the stop rule, the guard, the blind rule and the comparison with the agent, at and beside each limit; a missing or non-finite number is refused; 24 cases, both ways round; 13 missing numbers refused
- checks.check_shift (second way): each picture stack is moved by its own rows and columns with the edge repeated, as padding and cutting does; 40 stacks equal
- checks.check_sticky (known values): the copied SplitMix64 gives its published first numbers for seed 1234567, and a quarter of the frames keep the buttons of the frame before; 5 numbers equal, share kept 0.2496 of 200000 frames
- checks.check_stops (examples): after SIGTERM and after SIGKILL no process of a run writes on, not even one started by a job; a second run beside the first is refused; a start over old results is refused and touches nothing; both signals, a second run and a refused start
- playback Gunbird, own (stored games): every counter after every decision equals the stored one; 20 games, 92385 decisions, 60 ships. 18 of 20 planted wrong draws changed a counter and were caught. The agent played 20 of the games again with the same random numbers: every button equal
- playback Gunbird, pushed (stored games): every counter after every decision equals the stored one; 20 games, 98553 decisions, 60 ships. 17 of 20 planted wrong draws changed a counter and were caught. The agent played 20 of the games again with the same random numbers: every button equal
- playback Gunhed, own (stored games): every counter after every decision equals the stored one; 20 games, 146197 decisions, 105 ships. 12 of 20 planted wrong draws changed a counter and were caught. The agent played 20 of the games again with the same random numbers: every button equal
- playback Gunhed, pushed (stored games): every counter after every decision equals the stored one; 20 games, 169516 decisions, 80 ships. 15 of 20 planted wrong draws changed a counter and were caught. The agent played 20 of the games again with the same random numbers: every button equal

## Deviations from the plan

<!-- after.py: stop -->

- **The run was stopped once and resumed.** In the first step the Mac's free disk fell to the plan's limit of 4.5 GB, and the run ended itself after 26 minutes, before any training. `--resume` went on after room was made. The list of invocations shows that first part with 0 seconds, so the true wall clock is about 26 minutes longer than recorded.

<!-- end: stop -->

## Figures

- none

## Reproduce

```sh
./run.sh
```

- needs `--stored`, `--data-dir` and `--rom-dir` (run.sh's header), and the Mac's graphics card for the training

Expected wall clock: about 6.5 h.
Tolerances (plan.md): `playback_differences: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

<!-- after.py: again -->

- **Run it on commit 8b3b099d, not on today's main.** The experiment pins the code in `experiments/2026-12-26-gunhed-color/src`, and refuses to start since main corrected how that code counts Gunhed's power-ups (cff70270). In a clean checkout: `git checkout --detach 8b3b099d && git checkout main -- experiments/2026-12-28-retries-copy && git commit -m rerun`, then `run.sh`.
- **The correction changes nothing here.** The smoke was run on 8b3b099d and, with the pin moved, on the newer code: every metric, network and test game was the same. The pin itself stays, so that these results still belong to the code that made them.
- **This page:** the run writes everything but the parts between `after.py` marks. For those, after the run and from the repository's root: `runs/2026-12-28-retries-copy/.venv/bin/python -I -B experiments/2026-12-28-retries-copy/analysis/after.py <the --stored folder> runs/2026-12-28-retries-copy`. Its words fit only this reading, and it refuses another one.
- **The 6.5 hours are for two rounds.** This run ended after one and took about 3.6 hours.
- **Not run a second time, by decision.** The numbers were counted again from the raw records of all 900 test games, and the playback check is exact. A second run would be a new training a side, about 3 to 7 hours, because the graphics card isn't exact to the bit. With Gunhed at 1.02 it could go on to round two and turn "no use" into "unclear". Both keep these games out of the training pile, so nothing that follows would change.

<!-- end: again -->

## Notes

- Ranges redraw whole games: luck between games, not between trainings
- The harder yardstick in Gunhed: a ship that stands still with the shot held lost 1.18 a minute on other starts (2026-12-27), no more than the agent. No rule reads it

# family-psikyo - does a network that knows Gunbird learn Strikers 1945 faster from reward alone?: results

**The stored Gunbird networks are level with agents from nothing at 10M frames: no big help at first. By the plan's marks: no (level). The gain is 2% (-4% to 8%, Welch's 95% range), 6 of 8 sources ahead; in frames, no frames are saved.**

**The stored Gunbird networks are level with agents from nothing at 20M frames. By the plan's marks: no (level). The gain is 1% (-5% to 5%, Welch's 95% range), 4 of 8 sources ahead; in frames, no frames are saved.**

**Together: no big help at either length.**

**Stage 0, untrained: neither.**

Experiment `2026-12-31-family-psikyo`, run on 2027-01-01 at research `227eeb34514b` (code id `inputs.src` `b9f92e2bb014`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| stage0_source_under_twin | -0.00107 | 1 minus the sources' ships lost a minute in stage 1 over their blind twins', means of logarithms, 100 games a player | 16 |  |
| stage0_twin_under_random | 0.04678 | 1 minus the blind twins' over random play's | 9 |  |
| stage0_source_over_random | -0.04576 | the sources' over random play's, minus 1 | 9 |  |
| carried_differences | 0 | numbers of the eight started networks that differ, on the card, from their source files' | 8 |  |
| gain_from_logs | 0.02103 | 1 minus the sources' ships lost a minute in stage 1 over the fresh agents', 8M to 10M frames (the log's rows from 7.78M to 9.83M), means of logarithms | 16 | [-0.03812, 0.07681] at 0.95 |
| sources_ahead[faster] | 6 | of 8 sources, under the fresh agents' mean | 8 |  |
| gain_by_kinds[faster] | 0.02103 | the four kinds' means as four numbers against the eight fresh agents; no mark | 12 | [-0.03084, 0.07029] at 0.95 |
| moving_sources[faster] | 8 | of 8 source agents, with no direction in under 0.24 of their decisions | 8 |  |
| ships_per_min[four-seed11, faster] | 3.007 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed12, faster] | 2.808 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed13, faster] | 2.702 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed14, faster] | 2.702 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed15, faster] | 2.605 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed16, faster] | 2.499 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed17, faster] | 2.602 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed18, faster] | 2.497 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed21, faster] | 2.892 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed22, faster] | 2.891 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed23, faster] | 2.624 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed24, faster] | 2.757 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed25, faster] | 2.661 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed26, faster] | 2.661 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed27, faster] | 2.808 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[four-seed28, faster] | 2.57 | ships lost a minute in stage 1 of training's own games, 8M to 10M frames | 1 |  |
| lasting_gain_from_logs | 0.005588 | 1 minus the sources' ships lost a minute in stage 1 over the fresh agents', 18M to 20M frames (the log's rows from 17.61M to 19.66M), means of logarithms | 16 | [-0.04543, 0.05412] at 0.95 |
| sources_ahead[lasts] | 4 | of 8 sources, under the fresh agents' mean | 8 |  |
| gain_by_kinds[lasts] | 0.005588 | the four kinds' means as four numbers against the eight fresh agents; no mark | 12 | [-0.0548, 0.06252] at 0.95 |
| moving_sources[lasts] | 8 | of 8 source agents, with no direction in under 0.24 of their decisions | 8 |  |
| ships_per_min[four-seed11, lasts] | 2.496 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed12, lasts] | 2.232 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed13, lasts] | 2.223 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed14, lasts] | 2.362 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed15, lasts] | 2.361 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed16, lasts] | 2.244 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed17, lasts] | 2.444 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed18, lasts] | 2.105 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed21, lasts] | 2.333 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed22, lasts] | 2.305 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed23, lasts] | 2.304 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed24, lasts] | 2.44 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed25, lasts] | 2.191 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed26, lasts] | 2.331 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed27, lasts] | 2.284 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |
| ships_per_min[four-seed28, lasts] | 2.364 | ships lost a minute in stage 1 of training's own games, 18M to 20M frames | 1 |  |

## Faster at first: 8M to 10M frames

| Agent | Began from | Ships lost a minute in stage 1 | Against the fresh mean | No direction | Ships a minute, whole game | First bosses reached a game | Return a game | Score a game |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| four-seed11 | A1 (no rule changed) | 3.01 | -10% | 0.12 | 3.01 | 0.97 | 21.1 | 58047 |
| four-seed12 | B2 (the critic's limit off) | 2.81 | -3% | 0.10 | 2.81 | 0.98 | 21.1 | 59246 |
| four-seed13 | C1 (the stronger shot half the time) | 2.70 | 1% | 0.09 | 2.71 | 0.96 | 20.3 | 52829 |
| four-seed14 | D2 (paid by points) | 2.70 | 1% | 0.09 | 2.70 | 0.98 | 21.2 | 59802 |
| four-seed15 | A2 (no rule changed) | 2.61 | 5% | 0.09 | 2.62 | 0.98 | 21.8 | 60887 |
| four-seed16 | B1 (the critic's limit off) | 2.50 | 8% | 0.09 | 2.51 | 0.96 | 21.7 | 62068 |
| four-seed17 | C2 (the stronger shot half the time) | 2.60 | 5% | 0.08 | 2.61 | 0.99 | 20.3 | 52351 |
| four-seed18 | D1 (paid by points) | 2.50 | 9% | 0.10 | 2.51 | 0.96 | 20.2 | 50339 |
| four-seed21 | nothing | 2.89 |  | 0.07 | 2.89 | 0.99 | 21.3 | 59741 |
| four-seed22 | nothing | 2.89 |  | 0.08 | 2.89 | 0.99 | 21.6 | 60238 |
| four-seed23 | nothing | 2.62 |  | 0.12 | 2.63 | 0.99 | 21.4 | 60891 |
| four-seed24 | nothing | 2.76 |  | 0.11 | 2.76 | 0.97 | 21.4 | 60300 |
| four-seed25 | nothing | 2.66 |  | 0.09 | 2.66 | 0.97 | 21.5 | 61798 |
| four-seed26 | nothing | 2.66 |  | 0.09 | 2.66 | 1.01 | 21.7 | 63041 |
| four-seed27 | nothing | 2.81 |  | 0.08 | 2.81 | 0.99 | 21.6 | 61533 |
| four-seed28 | nothing | 2.57 |  | 0.11 | 2.57 | 0.99 | 20.0 | 49650 |

- **What the number reads:** nearly every game ends with all ships lost in stage 1 (0.7% of the games cleared stage 1; 0.11% of the frames were played past it), so ships lost a minute is close to how long a game lasts. The marks read stage 1 alone; the other columns are beside it, without a mark, and empty where a log doesn't hold the count.
- **The agents from nothing differ by 4.5% an agent** (the spread of their logarithms). The plan's odds for this question were worked out at 8.3%, 4.0% and 12.0%; the row at 4.0% is the nearest one.
- **The range in frames,** by the slope of the fresh agents' own curve there: from about 0.9M frames behind to about 1.9M frames ahead.
- **By the sources' seed in Gunbird,** without a mark: the four of seed 1 lose 2% fewer ships, the four of seed 2 lose 2% fewer ships.

- **The rows of the log that are read** end from 8.19M to 9.83M frames: they come every 409,600. It is the same for all sixteen agents.
- **By kind,** without a mark: no rule changed -2%, the critic's limit off 3%, the stronger shot half the time 3%, paid by points 5%. The range with the four kinds' means as four numbers is -3% to 7%, which includes 0.
- **Parking:** 8 of the 8 source agents chose no direction in under 0.24 of their decisions.

## Added after the numbers: what the result rules out, the gain over the frames, other measures

**Exploratory: the plan names none of this and no mark reads it.** It was asked for after the numbers were known, and is read out of the same stored logs.

- **What the range rules out.** The measured gain is 2.1%; the 95% range of the true gain is -3.8% to 7.7%. Of true gains of 5, 10, 15 and 20%: ruled out 10%, 15%, 20%; not ruled out 5%. Of harms of those sizes: ruled out 5%, 10%, 15%, 20%; not ruled out none.
- **So:** a true help of 7.7% or more, and a true harm of 3.8% or more, at 8M to 10M frames don't fit these numbers; anything between does, no effect included.
- **The spread that was measured.** The eight agents from nothing differ by 4.5% an agent and the eight source agents by 6.2% (standard deviations of logarithms). The plan's table assumed 8.3%.
- **The odds at that spread,** how often each mark comes out in 100 runs of eight against eight, by the true gain; 20000 draws a row, without the look at 5M, which the plan's table counts in:

| True gain | Yes | Harm | No | Unclear | At each side's own spread: yes / harm / no / unclear | At the plan's 8.3%: yes / harm / no / unclear |
| --- | --- | --- | --- | --- | --- | --- |
| none | 1 | 1 | 96 | 2 | 2 / 2 / 83 / 13 | 2 / 3 / 25 / 70 |
| 5% | 46 | 0 | 48 | 6 | 38 / 0 / 41 / 22 | 20 / 0 / 15 / 65 |
| 10% | 99 | 0 | 1 | 0 | 94 / 0 / 2 / 4 | 64 / 0 / 2 / 34 |
| 15% | 100 | 0 | 0 | 0 | 100 / 0 / 0 / 0 | 95 / 0 / 0 / 5 |
| 20% | 100 | 0 | 0 | 0 | 100 / 0 / 0 / 0 | 100 / 0 / 0 / 0 |
| 15% more ships lost | 0 | 100 | 0 | 0 | 0 / 100 / 0 / 0 | 0 / 87 / 0 / 12 |

- **What the table says of this result:** with no true effect the marks read "no" in 96 of 100 runs if both sides spread as the agents from nothing do, and in 83 at each side's own spread; with a true gain of 5% they read "yes" in 46 and "no" in 48, or 38 and 41. Either way a "no" here can't tell no effect from a gain of about 5%; the range above says which sizes it can.

### The gain over the frames

The same number and range as the question's, at every stretch of 2M frames, moved by 1M. The stretches overlap and 19 ranges are read, so a single one that excludes 0 proves little. The plan's look read 3M to 5M at 99%; the 95% ranges here are narrower than that one.

| Frames | Sources, ships a minute | From nothing | Gain | 95% range | Sources ahead |
| --- | --- | --- | --- | --- | --- |
| 0M to 2M | 4.13 | 4.39 | 5.9% | -1.5% to 12.8% | 6 of 8 |
| 1M to 3M | 3.76 | 4.00 | 6.1% | -1.1% to 12.7% | 6 of 8 |
| 2M to 4M | 3.55 | 3.76 | 5.8% | -1.5% to 12.5% | 6 of 8 |
| 3M to 5M | 3.25 | 3.49 | 7.0% | 0.3% to 13.3% | 7 of 8 |
| 4M to 6M | 3.09 | 3.29 | 6.0% | -0.9% to 12.4% | 7 of 8 |
| 5M to 7M | 2.88 | 3.03 | 4.7% | -3.0% to 11.8% | 5 of 8 |
| 6M to 8M | 2.80 | 2.95 | 5.1% | -1.8% to 11.5% | 6 of 8 |
| 7M to 9M | 2.75 | 2.86 | 3.8% | -3.5% to 10.6% | 5 of 8 |
| 8M to 10M | 2.67 | 2.73 | 2.1% | -3.8% to 7.7% | 6 of 8 |
| 9M to 11M | 2.59 | 2.64 | 2.0% | -3.2% to 6.9% | 5 of 8 |
| 10M to 12M | 2.49 | 2.58 | 3.2% | -3.7% to 9.6% | 6 of 8 |
| 11M to 13M | 2.48 | 2.55 | 2.5% | -4.1% to 8.8% | 6 of 8 |
| 12M to 14M | 2.46 | 2.48 | 0.7% | -4.7% to 5.7% | 4 of 8 |
| 13M to 15M | 2.45 | 2.46 | 0.4% | -5.6% to 6.1% | 3 of 8 |
| 14M to 16M | 2.41 | 2.44 | 1.4% | -4.3% to 6.9% | 5 of 8 |
| 15M to 17M | 2.36 | 2.42 | 2.2% | -3.8% to 7.8% | 5 of 8 |
| 16M to 18M | 2.34 | 2.38 | 1.4% | -4.9% to 7.4% | 4 of 8 |
| 17M to 19M | 2.33 | 2.34 | 0.4% | -4.4% to 5.1% | 4 of 8 |
| 18M to 20M | 2.31 | 2.32 | 0.6% | -4.5% to 5.4% | 4 of 8 |

- **The largest gain** is 7.0% at 3M to 5M frames; at 18M to 20M it is 0.6%. The range excludes 0 at 3M to 5M.

### Other measures of the same games, 8M to 10M frames

From the counters of training's own games. The change is the sources' mean over the fresh agents', minus 1, with Welch's 95% range; means are of logarithms.

| Measure | Sources | From nothing | Change | 95% range | Sources on the better side |
| --- | --- | --- | --- | --- | --- |
| Ships lost a minute in stage 1 (the plan's number) | 2.67 | 2.73 | -2.1% | -7.7% to +3.8% | 6 of 8 |
| Ships lost on the way to the first boss, a game | 0.91 | 0.72 | +26.3% | +6.0% to +50.6% | 0 of 8 |
| Frames at the first boss for each ship lost there | 863.66 | 763.16 | +13.2% | -0.9% to +29.3% | 7 of 8 |
| Ships lost in stage 1, a game | 2.98 | 3.00 | -0.5% | -1.0% to -0.0% |  |
| First bosses reached a game | 0.98 | 0.99 | -1.2% | -2.5% to +0.1% | 1 of 8 |
| Score a game | 56791 | 59509 | -4.6% | -12.2% to +3.7% | 3 of 8 |
| Return a game | 20.96 | 21.30 | -1.6% | -4.5% to +1.4% | 2 of 8 |
| Bombs used a game | 6.53 | 6.52 | +0.1% | -1.7% to +2.0% |  |

- **Eight measures are read here and none was named beforehand,** so a range that excludes 0 among them is a thing to test, not a finding.
- **Stage 1 cleared, a game, by agent:** the source agents 50 times in 4124 games (each agent, of 100 games: 0.0, 0.6, 0.8, 0.2, 2.4, 1.5, 1.2, 3.5); the agents from nothing 9 times in 4194 games (each agent, of 100 games: 0.0, 0.2, 0.6, 0.0, 0.0, 0.4, 0.2, 0.4). Rank test, eight against eight: p 0.022; 5 of the 8 sources lie above every agent from nothing. Clears go with the plan's number (rank correlation -0.76 over the sixteen agents), so this isn't a second sign beside it.
- **Ships lost on the way to the first boss, a game:** sources 0.91, from nothing 0.72: +26.3% (95% range +6.0% to +50.6%; p 0.015; 0 of 8 sources better).
- **Frames at the first boss for each ship lost there:** sources 864, from nothing 763: +13.2% (95% range -0.9% to +29.3%; p 0.065; 7 of 8 sources better).
- **The way and the boss are one finding, not two.** A game, as plain means over a side's agents: the way to the boss takes 2175 frames for the sources and 2180 for the agents from nothing, and the time at the boss is 1803 against 1731. Of a game's three ships the sources lose 0.91 on the way and 2.07 at the boss, and 0.02 are left; the agents from nothing 0.74, 2.26 and 0.00.
- **So:** a ship lost on the way can't be lost at the boss. Where the time at the boss a game is about level, as the frames above say, frames at the boss for each ship lost there is that time over the ships that are left to lose, and follows from the ships lost on the way (the two go together at a rank correlation of 0.45 over the sixteen agents). The two measures are one trade: they can't tell a ship that lasts longer at the boss from the same boss time shared by fewer ships.
- **Two of the three, uncorrected:** a difference at 0.05 shows in stage 1 cleared and in ships lost on the way. No p here is corrected for three measures; the smallest, times three, is 0.045. The ranges and p of the way and the boss are of logarithms, as everywhere on this page.
- **The plan's number and cleared games:** a game that clears leaves stage 1 with ships unlost, so the number falls for the side that clears more. Ships lost in stage 1 a game: sources 2.984, from nothing 2.999. The gain is 2.10%; fewer ships lost a game alone would give 0.51%, and with as many lost a game on both sides it would be 1.61%. The mark reads the number as planned.
- **How to read them:** found after the numbers, among about eight looks, so each is a thing to test, not a finding. The plan names them for 18M to 20M.
- **Dodging** as we measure it elsewhere (the share of threatening bullets that miss) needs played games with the bullets stored. Training's logs don't hold them, so it isn't shown; the way and the boss above are the nearest counts here.

## Does it last: 18M to 20M frames

| Agent | Began from | Ships lost a minute in stage 1 | Against the fresh mean | No direction | Ships a minute, whole game | First bosses reached a game | Return a game | Score a game |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| four-seed11 | A1 (no rule changed) | 2.50 | -8% | 0.11 | 2.52 | 1.01 | 23.0 | 65396 |
| four-seed12 | B2 (the critic's limit off) | 2.23 | 4% | 0.11 | 2.24 | 1.00 | 24.7 | 68256 |
| four-seed13 | C1 (the stronger shot half the time) | 2.22 | 4% | 0.10 | 2.27 | 0.98 | 24.4 | 66684 |
| four-seed14 | D2 (paid by points) | 2.36 | -2% | 0.11 | 2.38 | 1.00 | 22.8 | 65004 |
| four-seed15 | A2 (no rule changed) | 2.36 | -2% | 0.10 | 2.39 | 0.98 | 22.9 | 65309 |
| four-seed16 | B1 (the critic's limit off) | 2.24 | 3% | 0.10 | 2.30 | 0.99 | 23.7 | 64692 |
| four-seed17 | C2 (the stronger shot half the time) | 2.44 | -5% | 0.10 | 2.46 | 0.98 | 22.4 | 61957 |
| four-seed18 | D1 (paid by points) | 2.11 | 9% | 0.09 | 2.23 | 0.98 | 25.4 | 61018 |
| four-seed21 | nothing | 2.33 |  | 0.10 | 2.36 | 0.98 | 23.3 | 69158 |
| four-seed22 | nothing | 2.31 |  | 0.08 | 2.35 | 0.99 | 24.2 | 69835 |
| four-seed23 | nothing | 2.30 |  | 0.15 | 2.33 | 1.00 | 23.2 | 66561 |
| four-seed24 | nothing | 2.44 |  | 0.10 | 2.44 | 1.00 | 22.4 | 66797 |
| four-seed25 | nothing | 2.19 |  | 0.12 | 2.25 | 1.00 | 24.2 | 67153 |
| four-seed26 | nothing | 2.33 |  | 0.12 | 2.37 | 0.98 | 23.2 | 65862 |
| four-seed27 | nothing | 2.28 |  | 0.12 | 2.30 | 0.99 | 24.5 | 68508 |
| four-seed28 | nothing | 2.36 |  | 0.12 | 2.36 | 1.00 | 21.6 | 61107 |

- **What the number reads:** most games end with all ships lost in stage 1, but not nearly all: 7.5% of the games cleared stage 1; 1.26% of the frames were played past it. So ships lost a minute is how long a game lasts only roughly here, and a side that clears more has a lower number for that alone (the cleared-games line below gives the size). The marks read stage 1 alone; the other columns are beside it, without a mark, and empty where a log doesn't hold the count.
- **The agents from nothing differ by 3.1% an agent** (the spread of their logarithms). The plan's odds for this question were worked out at 6.5%, 4.7% and 8.2%; the row at 4.7% is the nearest one.
- **The range in frames,** by the slope of the fresh agents' own curve there: from about 3.3M frames behind to about 4.1M frames ahead.
- **By the sources' seed in Gunbird,** without a mark: the four of seed 1 lose 2% fewer ships, the four of seed 2 lose 1% more ships.

- **The rows of the log that are read** end from 18.02M to 19.66M frames: they come every 409,600. It is the same for all sixteen agents.
- **By kind,** without a mark: no rule changed -5%, the critic's limit off 3%, the stronger shot half the time -1%, paid by points 4%. The range with the four kinds' means as four numbers is -5% to 6%, which includes 0.
- **Parking:** 8 of the 8 source agents chose no direction in under 0.24 of their decisions.

## Named before its numbers: three measures at 18M to 20M

Beside the marks; none of them changes a yes or a no.

- **What the range rules out at 18M to 20M** (added with the first question's review, as for 8M to 10M): the measured gain is 0.6%; the 95% range of the true gain is -4.5% to 5.4%. Of true gains of 5, 10, 15 and 20%: ruled out 10%, 15%, 20%; not ruled out 5%. Of harms of those sizes: ruled out 5%, 10%, 15%, 20%; not ruled out none.
- **Stage 1 cleared, a game, by agent:** the source agents 332 times in 3607 games (each agent, of 100 games: 5.4, 9.5, 10.8, 4.0, 5.7, 11.9, 4.9, 22.9); the agents from nothing 211 times in 3598 games (each agent, of 100 games: 4.6, 8.6, 6.0, 0.4, 12.1, 6.6, 9.1, 0.0). Rank test, eight against eight: p 0.442; 1 of the 8 sources lie above every agent from nothing. Clears go with the plan's number (rank correlation -0.90 over the sixteen agents), so this isn't a second sign beside it.
- **Ships lost on the way to the first boss, a game:** sources 0.71, from nothing 0.50: +40.8% (95% range +6.9% to +85.3%; p 0.019; 0 of 8 sources better).
- **Frames at the first boss for each ship lost there:** sources 1068, from nothing 962: +11.0% (95% range -5.0% to +29.8%; p 0.164; 5 of 8 sources better).
- **The way and the boss are one finding, not two.** A game, as plain means over a side's agents: the way to the boss takes 2177 frames for the sources and 2179 for the agents from nothing, and the time at the boss is 2295 against 2330. Of a game's three ships the sources lose 0.74 on the way and 2.16 at the boss, and 0.10 are left; the agents from nothing 0.52, 2.42 and 0.06.
- **So:** a ship lost on the way can't be lost at the boss. Where the time at the boss a game is about level, as the frames above say, frames at the boss for each ship lost there is that time over the ships that are left to lose, and follows from the ships lost on the way (the two go together at a rank correlation of 0.83 over the sixteen agents). The two measures are one trade: they can't tell a ship that lasts longer at the boss from the same boss time shared by fewer ships.
- **One of the three, uncorrected:** a difference at 0.05 shows in ships lost on the way. No p here is corrected for three measures; the smallest, times three, is 0.056. The ranges and p of the way and the boss are of logarithms, as everywhere on this page.
- **The plan's number and cleared games:** a game that clears leaves stage 1 with ships unlost, so the number falls for the side that clears more. Ships lost in stage 1 a game: sources 2.896, from nothing 2.938. The gain is 0.56%; fewer ships lost a game alone would give 1.42%, and with as many lost a game on both sides it would be -0.87%. The mark reads the number as planned.
- **How to read them:** the plan named these three before any number of this stretch was read (added on 2027-01-01); they have no mark.

## Beside the marks

- **The look after the first pass:** at 3M to 5M frames the sources lose 7% fewer ships a minute in stage 1 (99% range of the gain -2% to 16%), 7 of 8 ahead. It stopped nothing.
- **The game check:** the agents from nothing lost 4.72 ships a minute in stage 1 in their first 0.4M frames and 3.49 at 3M to 5M.
- **Began sure of itself** (entropy of choices under 2.0 over the first 0.4M frames): no source agent. The agents from nothing began at 3.48; the sources at 2.82, 2.82, 2.88, 2.98, 2.98, 3.03, 2.97, 3.12.
- **New games inside a piece** (after a pause, a kill or a fault; every agent also begins new games at each 5M mark): sources four-seed11 0, four-seed12 0, four-seed13 0, four-seed14 0, four-seed15 0, four-seed16 0, four-seed17 0, four-seed18 0; agents from nothing four-seed21 0, four-seed22 0, four-seed23 0, four-seed24 0, four-seed25 0, four-seed26 0, four-seed27 0, four-seed28 0.
- **Passes and the straight run:** a run in passes is the run straight through to the bit on the made-up game of the checks; on the real game that isn't shown. Every agent, of both sides, began new games at the same marks.
- **The encoder's drift,** 1 minus the cosine of its features on stored Gunbird pictures against where the run began:

| Agent | 0.1M | 0.5M | 1.0M | 5.0M | 10.0M | 20.0M |
| --- | --- | --- | --- | --- | --- | --- |
| four-seed11 | 0.018 | 0.072 | 0.095 | 0.327 | 0.406 | 0.530 |
| four-seed12 | 0.035 | 0.051 | 0.094 | 0.276 | 0.391 | 0.637 |
| four-seed13 | 0.016 | 0.061 | 0.070 | 0.260 | 0.241 | 0.407 |
| four-seed14 | 0.033 | 0.145 | 0.114 | 0.369 | 0.468 | 0.543 |
| four-seed15 | 0.016 | 0.106 | 0.158 | 0.303 | 0.468 | 0.623 |
| four-seed16 | 0.055 | 0.076 | 0.123 | 0.287 | 0.388 | 0.486 |
| four-seed17 | 0.042 | 0.070 | 0.095 | 0.221 | 0.527 | 0.480 |
| four-seed18 | 0.027 | 0.102 | 0.176 | 0.373 | 0.511 | 0.393 |
| four-seed21 | 0.412 | 0.515 | 0.569 | 0.649 | 0.713 | 0.692 |
| four-seed22 | 0.507 | 0.520 | 0.531 | 0.561 | 0.597 | 0.676 |
| four-seed23 | 0.521 | 0.512 | 0.522 | 0.518 | 0.579 | 0.643 |
| four-seed24 | 0.685 | 0.655 | 0.664 | 0.724 | 0.644 | 0.682 |
| four-seed25 | 0.462 | 0.393 | 0.403 | 0.440 | 0.532 | 0.577 |
| four-seed26 | 0.577 | 0.559 | 0.569 | 0.659 | 0.599 | 0.711 |
| four-seed27 | 0.399 | 0.471 | 0.514 | 0.588 | 0.588 | 0.573 |
| four-seed28 | 0.646 | 0.618 | 0.609 | 0.698 | 0.673 | 0.636 |

## Stage 0: the stored networks play Strikers 1945 untrained

**Neither.** Against their blind twins the sources' mean is 0% over (5 of 8 under their own twin); against random play the twins' mean is 5% under (5 of 8 under it) and the sources' mean is 5% under (0 of 8 over it).

- **The marks:** sees at once at 5% under the twins and 6 of 8; habit helps at 5% under random play and 6 of 8; starts worse at 10% over random play and 6 of 8.
- **How much is luck,** from 2000 resamples of the eight sources and of every player's games (95% ranges): sources under twins -5% to 4%; twins under random play -0% to 9%; sources over random play -7% to -2%. The readings hold in 0% (sees at once), 33% (habit helps) and 0% (starts worse) of the resamples.

| Player | Ships lost a minute in stage 1 | No direction | Shot pressed anew a second | Score a minute | Games past stage 1 |
| --- | --- | --- | --- | --- | --- |
| A1 | 4.89 | 0.10 | 3.5 | 55351 | 0 |
| B2 | 4.59 | 0.08 | 3.2 | 54501 | 0 |
| C1 | 4.73 | 0.12 | 3.6 | 62694 | 0 |
| D2 | 4.93 | 0.13 | 3.6 | 58911 | 0 |
| A2 | 4.72 | 0.10 | 3.5 | 62243 | 0 |
| B1 | 4.84 | 0.15 | 3.6 | 60628 | 0 |
| C2 | 4.58 | 0.13 | 3.6 | 60072 | 0 |
| D1 | 4.70 | 0.09 | 3.7 | 58164 | 0 |
| random | 4.97 | 0.11 | 3.7 | 62075 | 0 |
| parked | 11.67 | 1.00 | 7.4 | 17508 | 0 |
| parked-left | 11.67 | 0.95 | 7.0 | 16107 | 0 |
| parked-right | 11.77 | 0.95 | 7.0 | 14323 | 0 |
| A1-blind | 5.09 | 0.10 | 3.7 | 56828 | 0 |
| B2-blind | 4.71 | 0.08 | 3.2 | 52093 | 0 |
| C1-blind | 5.10 | 0.12 | 3.7 | 62396 | 0 |
| D2-blind | 4.47 | 0.13 | 3.7 | 56085 | 0 |
| A2-blind | 4.50 | 0.10 | 3.7 | 62291 | 0 |
| B1-blind | 5.12 | 0.14 | 3.7 | 62559 | 0 |
| C2-blind | 4.21 | 0.12 | 3.7 | 57894 | 0 |
| D1-blind | 4.82 | 0.09 | 3.7 | 56097 | 0 |

- 100 games a player and 800 of random play, under training's rules; nothing was trained. These readings change no mark of the training.
- **The best parked ship** is "parked" at 11.67 ships a minute.
- How much luck is in each number is what the ranges above say. A blind twin copies how often each action comes, not when.
- The games took 107 minutes of play in all, each game's own time added up; on two processes that is about half as long by the clock.

## Checks

- checks.check_answer (planted fault): after the first pass a look that reads neither goes on, an early yes is noted and goes on (with the parking rule's words when under 6 source agents move), an early harm stops, agents from nothing that aren't learning stop, and so does a run that began otherwise; after 10M comes the break, with the plan's advice for each reading; at 20M and at a later end nothing is decided; logs that don't reach a stretch give no reading of it and none of the other is lost; the logs gathered from state folders, and stored for the repository, give the same answers; the whole game's columns by hand, and rows without them; a yes with a rider doesn't lead to the pair's sentence; new games inside a piece are counted per agent and those at a mark aren't; fifteen agents, or a pair with two sources, give nothing; 23 cases of what the job decides and of the readings from the logs
- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_batsugun (hand-worked, planted fault): the third button in place of the shot in every action and nothing else, with the other games' 36 actions; the entry on made-up memory of a fight, a new round, CONTINUE? and the demo; a boss counts as beaten up to 20 s before its stage ends; a new ship's bombs are no item; made-up games paid by the training and by the rule worked out a second time; 40 made-up games paid as the rule says: {'ground': 99764, 'stage': 145, 'scored': 29007, 'lost': 117, 'over': 38}
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_family (hand-worked, planted fault): the eight sources are eight files of four kinds, two each, in the plan's order, and no file twice; of a pair, the first run alone gets a file, and every weight of it; a missing or other file, or no folder, begins nothing; what is carried has no default; a run trains in pieces that end at every mark of 5M frames and at its pass's end, the same pieces whether it trains straight through, in passes or from a checkpoint between two marks, and a later end only adds pieces; 8 sources, 11 cases of the pairs' starts, 9 of the pieces
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 8e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; a start with the file's encoder and new action and value layers, and one with every weight: the carried part bit for bit, the rest a run from nothing's, 13 other starts refused; a run from a stored network goes on from its checkpoint as the one that stayed: bit for bit; a run in three passes is the one that stayed and began new games at the same marks: bit for bit; the encoder's drift: 0 at the start, 0.26 after 3 iterations, and measuring it changes nothing
- checks.check_longer (reference, planted fault): every file but the ones named here is 2026-12-28-batsugun-alone's, and every setting that shapes the training but the game equals the one in its file, for every pair and pass, and a changed one is noticed; the eight pairs, their seeds, sources and passes are the plan's, and a later end is a setting; a damaged, changed or other agent's stored whole state begins nothing; a pair's time limit is its own, is kept over starts and doesn't count pauses; 55 files as they were, 0 changed settings in 8 pairs of 3 passes, a later end as a setting, 13 bad starts from whole states refused, the time limit
- checks.check_marks (reference, hand-worked, planted fault): an agent's number is the ships lost a minute in stage 1 over the rows of a stretch and nothing else, and a log with a missing row there gives none; yes, harm, no and unclear on both sides of each condition (5%, the range and 0, 6 of 8, within 10%), a result that meets yes and no reads yes; the look's marks (10%, the 99% range, 7 of 8); the game check on both sides; the parking rule at 0.24 and 6 of 8, and the share of decisions without a direction read off the game's own action table; the kinds' range and the headline; the entropy mark at 2.0; the frames saved, middle to middle, at both borders (the same curve 0, there from the first stretch over 8M); every reading at 10M advises going on; Welch's range by hand; 381 cases of the numbers and the marks
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_more (planted fault): a range rules out the sizes outside it and no other; the odds' quick range is Welch's as the marks have it, the odds answer to a planted gain and to the spread, and repeat to the bit; the gain over the frames is the question's own reading at the question's stretch and shows a planted early lead; a measure where more is better counts the better side the other way round; the way and the boss are read a game and a ship; clears are read by agent, with an exact rank test that is right on worked cases; the part of the gain that is cleared games is the ships lost a game; a log without the counters gives no row; the page says it is exploratory; 36 cases of the looks added after the numbers
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps who and when for the records, never the words; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's (and power-habit's) but the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): the three readings and the early stop on both sides of their marks, for either agent; no stop from a log with a hole; the reading at the last mark only, that it waits for whole logs, and that another pair's or game's files are refused; parking on made-up traces; the two buttons and one turn for the test games; the time log and the measuring of two games; 14 cases of the marks
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- checks.check_zero (hand-worked, planted fault): a blind twin picks each action as often as it was told, to within the luck of its draws, and never one that it was told 0 of; a stored network played twice with one seed gives the same game, and with another seed another; a game's row counts its decisions, those without a direction and the shot's presses as counted by hand; stage 0 cut off after some games goes on with the rest and plays none twice; a parked ship steers 12 decisions and then only taps the shot, in Strikers 1945's own table left and right are the joypad's; random play has eight times a player's games, each hundred on the others' starts with draws of its own; sees at once, habit helps, neither and starts worse on both sides of 5%, 10% and 6 of 8; the ranges from drawing players and games again exclude 0 for a clear difference and hold it for none, are the seed's, and are wider with one hundred of random play; a player short of a game gives no reading; 4 cases of the draws, 8 of the parked ships' buttons, 54 games on the made-up game, 19 cases of the readings, 6 of their ranges

## Deviations from the plan

- **The PC read a file wrongly three times, and each was caught before anything trained on it.** On 2027-01-01 the start of pair 2's second pass refused a stored Gunbird network, which ended the training's job; the file and every kept state were then read 451 times more, all right and all alike, and the same training was queued again at the same commit. It went on from the kept states and no pass was cut. Twice more, on the way to 20M, a run refused its own kept state at the start of a pass and loaded the same file rightly about 15 seconds after (both agents from nothing, in two pairs): no frame was lost: the start was repeated at a 5M mark, where every agent begins new games anyway. What such a fault might change inside a running process no check sees. Nothing ties it to a side, though the two later ones both met agents from nothing.
- **The training stopped at the break after 10M,** as the plan has it, and this page's first question was read and reviewed there. It waited there for 2.8 hours and went on to 20M on Zoey's decision, on 2027-01-01; every agent began new games at that mark as at every other. The second question is read from the same logs, by the same code.
- **What was spent:** the training took about 850 minutes on the PC's card (442 to 10M in two jobs, 408 from 10M to 20M) against 840 planned, and the whole of this run's share about 1,110 minutes against 1,030: over the plan by a twelfth, mostly two full sets of checks on the PC after review fixes, and well under the twice at which the plan says to stop and ask. No downloads.
- **The section added after the numbers** is not in the plan: the supervisor asked for it once the first reading was known. It is marked as exploratory and no mark reads it.
- **Three measures were named for 18M to 20M after the approval** (plan.md, added on 2027-01-01), before any number past 10M was read. They have no mark.
- **The live test of the pause** on the PC was put off by Zoey on 2026-12-27 and hasn't run; the made-up one passed. No run was paused.

## Figures

- ![Each agent's ships lost a minute in stage 1 over the frames, and the gain with its range](figures/answer.png)

## Reproduce

```sh
./run.sh
```

`./run.sh` runs the checks and reads the stored logs in `src/stored/` again; nothing is trained. The rest isn't reproduced: `./run.sh --stage zero --data-dir <the harness's data folder> --rom-dir <the ROMs> --sources <the stored networks' folder>` plays stage 0 on the Mac, `--stage look` the checks on the real game, and on TheaterPC `--stage pause`, `card`, `measure`, then `--stage train --pair <pair> --end <5M, 10M, 20M> --exploratory --gates-clear` and `--stage decide --end <the pass's end>` (chain/pc/job.sh.in has the order).

Expected wall clock: about 5 min.
Tolerances (plan.md): `carried_differences: 0`; `gain_from_logs: 0`; `lasting_gain_from_logs: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **Read the gain with its range, not the word "no":** the section added after the numbers says which true gains the range leaves.
- **Stage 0's parked ships** steer only the first ship of a game: the left place and the middle are the same frames in every game. Their rows are a yardstick for a ship that doesn't dodge, no more.
- **What held of the first page's later finds, and what didn't:** the three measures named for 18M to 20M are in their own section, which also says how many of the three show a difference and that none is corrected for three. A named measure that shows a difference again is a lead worth its own test, not yet a finding; one that doesn't show again was chance or a passing lead, and the logs can't say which.
- **What this says about agents that know two games:** nothing directly. One earlier game of the same maker gave no help of a tenth or more at either length, so a test of two earlier games needs at least this size to see the smaller gains that are left open, and a level result here doesn't say which way it would go.
- **Dodging** needs played games with the bullets stored, which training's logs don't hold.
- **On the real game, a run in passes isn't shown to equal the run straight through;** both sides ran in the same passes.

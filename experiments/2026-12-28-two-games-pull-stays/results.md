# two-games-pull-stays - does the drop stay away if the teachers' pull doesn't end?: results

**By the plan's marks, yes: it stays away.** With the teachers' pull kept at a quarter, both agents still play Gunhed at their teachers' level after 20M frames of it. In the stored run, whose pull ended at 8M, that level was gone by 10M. They are level with their teachers, not better, and they still play much like them. **So this shows that the pull holds them there, not that the skill is their own.** Two agents give a lead, not a finding.

100 test games for each agent, after 20M frames of the game. Fewer ships lost is better.

|  | This run, agents 1 and 2 | Stored run, agents 1 and 2 | Teachers |
|---|---|---|---|
| **Gunhed**, ships lost a minute | **1.07, 1.00** | 1.51, 1.29 | 0.93, 1.01 |
| Gunhed, games that reach the first mini-boss | **50, 41** | 5, 0 | 54, 55 |
| Gunbird, ships lost a minute in stage 1 | 1.24, 1.50 | 1.69, 1.78 | 1.32, 1.33 |

The teachers are crossed: agent 1's is the second number, agent 2's the first. Agent for agent the students are a little behind in Gunhed: they reach the mini-boss in 50 games against 55 and in 41 against 54, and earn 57.4 a game against 64.8 and 69.0 against 78.2.

**In Gunhed neither number shows play beyond a parked ship.** A ship that never moves and only shoots loses 1.00 ships a minute, about as few as these agents and their teachers; it reaches the mini-boss more often than any of them, in 74 of 100 games, and earns more, 79.9 a game. So "their teachers' level" isn't a high one there. For better play Gunbird is the stronger evidence: fewer ships lost than in the stored run, and stage 1 passed in 20 and 16 of 100 games (stored run: 0 and 0). By the plan it can't say whether the drop stays away.

**What the plan proposes next:** let go. Go on from the states stored here with a slow fade of the pull to 0, beside the same agents with the pull kept. Only that shows whether the skill is theirs. Zoey decides.

![Ships lost a minute in both games, in the test games and in training](figures/answer.png)

Experiment `2026-12-28-two-games-pull-stays`, two agents (seeds 1 and 2) from scratch to 40M frames each, 20M of each game, trained on 2026-12-28 at research `6108aacd`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## The marks

### 1. Does the drop stay away?

"Lower" needs a mean at least 15% under the stored pair's, and both agents under both of its agents. "Held" in Gunhed needs that, and both agents at the first mini-boss in at least 30 of 100 games. A parked ship that only shoots would pass both parts, with 74 games at the mini-boss, so "held" says that the level stayed, not that it is good play.

| Game | Frames of it | This run | Stored run | This run against the stored | Reach the mini-boss | Reading |
|---|---|---|---|---|---|---|
| Gunhed | 10M | 1.03, 1.01 | 1.47, 1.92 | 60% (57 to 64%) | 63, 41 | **held** |
| Gunhed | 20M | 1.07, 1.00 | 1.51, 1.29 | 74% (70 to 78%) | 50, 41 | **held** |
| Gunbird | 10M | 1.44, 1.60 | 1.66, 2.18 | 79% (75 to 83%) | - | lower |
| Gunbird | 20M | 1.24, 1.50 | 1.69, 1.78 | 79% (74 to 84%) | - | lower |

The ranges are 95%, for luck in the test games alone, not for luck between agents.

- **Held at both marks is the plan's "it stays away".** If the drop were to come as before, the plan's odds for this reading are 0%; if half of the lead were lost, also 0%.
- **Gunbird can't answer the question,** as the plan says: its drop was small. It is there to warn if the pull costs something, and it gives no warning: the agents lose fewer ships there than the stored ones, and get past stage 1 in 20 and 16 of 100 games (stored run: 0 and 0).

### 2. Better than the teachers, or level?

**Level in both games, as far as two agents can tell.** "Better" in Gunhed needs a mean of at most 0.82 and both agents past the first mini-boss in at least 10 of 100 games; it is 1.03, and 5 and 1 games. In Gunbird it needs a mean of at most 1.13; it is 1.37.

### 3. Do they still play like their teachers?

**Yes: close.** Over the last 1M frames before each mark the distance to the teacher in Gunhed is 0.25, 0.26 at 10M and 0.22, 0.22 at 20M, as a share of what even buttons would have. The plan calls up to 0.35 close. It is measured in the training's own games, not in the test games. From 6M on it stays between 0.22 and 0.27 in every stretch of 1M frames; in the stored run it had risen to 0.45 and 0.43 when the pull ended.

By the plan's table that means: they are held at the teachers' level. Whether they would keep it alone stays open.

## The training's own games

No mark reads this. The agents change while they play these games, so the numbers aren't a test's. Ships lost a minute in Gunhed, agent 1 / agent 2:

| Frames of the game | 4M to 6M | 6M to 8M | 8M to 10M | 10M to 12M | 12M to 14M | 14M to 16M | 16M to 18M | 18M to 20M |
|---|---|---|---|---|---|---|---|---|
| This run | 1.08 / 1.02 | 1.12 / 1.03 | 1.10 / 1.01 | 1.06 / 1.00 | 1.10 / 1.05 | 1.06 / 1.03 | 1.06 / 1.02 | 1.07 / 1.02 |
| Stored run | 1.08 / 1.02 | 1.17 / 1.03 | 1.52 / 1.33 | 1.43 / 1.60 | 1.36 / 1.46 | 1.35 / 1.46 | 1.43 / 1.37 | 1.50 / 1.42 |

- **After 8M frames no stretch of 1M frames was worse than 1.11 and 1.06** in this run; the stored run's worst were 1.58 and 1.63.
- **The early look at 10M frames** let the runs go on: 1.10 and 1.04 ships a minute from 9M to 10M. It stops them at 1.35 for both.

## Do they just park? (counted after the marks were read)

No mark reads this. From the steps of the stored test games of Gunhed, 100 each, agents 1 and 2; a step is 4 frames.

|  | Steps in which the ship stays where it is | Time spent within 16 pixels for 5 s or longer | Longest such stay | Time in the bottom right corner |
|---|---|---|---|---|
| This run, 10M | 18%, 20% | 0.1%, 0.0% | 5 s, 3 s | 23%, 73% |
| **This run, 20M** | 19%, 20% | 0.2%, 0.0% | 6 s, 4 s | 27%, 75% |
| Stored run, 10M | 35%, 28% | 0.9%, 10.3% | 8 s, 14 s | 33%, 61% |
| Stored run, 20M | 32%, 30% | 8.5%, 13.0% | 26 s, 50 s | 60%, 78% |
| Teachers | 20%, 21% | 0.0%, 0.6% | 6 s, 14 s | 74%, 27% |

- **The gain over the stored run isn't longer parking.** At 20M the agents whose pull ended stand still more, and are in the corner more.
- **Agent 2 is in the bottom right corner 75% of the time,** as its teacher is (74%). So it may play much like a slowly moving parked ship there; that isn't tested.

## What this can't say

- **Whether the skill is the agents' own.** Copying the teacher alone would look the same: level with them and close to them.
- **Whether another strength of the pull would do as well or better.** Only a quarter was tried.
- **Anything about new agents.** These are the same two seeds, two agents a side.
- **Whether they play Gunhed better than a parked ship.** One that never moves and only shoots loses 1.00 ships a minute, reaches the first mini-boss in 74 of 100 games, never passes it, and earns 79.9 a game; these agents earn 57.4 and 69.0. So neither part of "held" shows better play than that. The plan's guard is the distance to the teacher: it shows that they play like their teachers, not that this is good play.
- **Whether teachers are worth their own training,** 80M frames each.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[gunhed, agent 1, 10M] | 1.034 | lost ships a minute of play | 100 | [0.9821, 1.098] at 0.95 |
| return[gunhed, agent 1, 10M] | 65.28 | reward of a game | 100 | [59.44, 70.75] at 0.95 |
| score[gunhed, agent 1, 10M] | 3.885e+04 | points a game | 100 | [3.426e+04, 4.353e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 10M] | 63 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 10M] | 2 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 10M] | 0 | games | 100 |  |
| distance_to_teacher[gunhed, agent 1, 10M] | 0.2472 | share of even buttons' distance | 1 |  |
| ships_per_min[gunhed, agent 2, 10M] | 1.006 | lost ships a minute of play | 100 | [0.9696, 1.047] at 0.95 |
| return[gunhed, agent 2, 10M] | 66.73 | reward of a game | 100 | [61.9, 71.21] at 0.95 |
| score[gunhed, agent 2, 10M] | 7.419e+04 | points a game | 100 | [6.517e+04, 8.347e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 10M] | 41 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 10M] | 3 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 10M] | 0 | games | 100 |  |
| distance_to_teacher[gunhed, agent 2, 10M] | 0.2576 | share of even buttons' distance | 1 |  |
| stays_over_stored[gunhed, 10M] | 0.6025 | share of the stored pair's ships lost a minute | 4 | [0.5707, 0.6362] at 0.95 |
| ships_per_min[gunhed, agent 1, 20M] | 1.071 | lost ships a minute of play | 100 | [1.006, 1.146] at 0.95 |
| return[gunhed, agent 1, 20M] | 57.37 | reward of a game | 100 | [51.68, 63.17] at 0.95 |
| score[gunhed, agent 1, 20M] | 3.319e+04 | points a game | 100 | [2.845e+04, 3.783e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 20M] | 50 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 20M] | 5 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| distance_to_teacher[gunhed, agent 1, 20M] | 0.2193 | share of even buttons' distance | 1 |  |
| ships_per_min[gunhed, agent 2, 20M] | 0.9987 | lost ships a minute of play | 100 | [0.9655, 1.036] at 0.95 |
| return[gunhed, agent 2, 20M] | 69.01 | reward of a game | 100 | [64.62, 73.05] at 0.95 |
| score[gunhed, agent 2, 20M] | 7.573e+04 | points a game | 100 | [6.776e+04, 8.341e+04] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 20M] | 41 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 20M] | 1 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| distance_to_teacher[gunhed, agent 2, 20M] | 0.2217 | share of even buttons' distance | 1 |  |
| stays_over_stored[gunhed, 20M] | 0.739 | share of the stored pair's ships lost a minute | 4 | [0.7018, 0.7783] at 0.95 |
| ships_per_min[gunbird, agent 1, 10M] | 1.441 | lost ships a minute of play | 100 | [1.371, 1.512] at 0.95 |
| return[gunbird, agent 1, 10M] | 22.68 | reward of a game | 100 | [21.79, 23.77] at 0.95 |
| score[gunbird, agent 1, 10M] | 2.646e+04 | points a game | 100 | [2.527e+04, 2.768e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 10M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 10M] | 6 | games | 100 |  |
| cut_off[gunbird, agent 1, 10M] | 0 | games | 100 |  |
| distance_to_teacher[gunbird, agent 1, 10M] | 0.251 | share of even buttons' distance | 1 |  |
| ships_per_min[gunbird, agent 2, 10M] | 1.603 | lost ships a minute of play | 100 | [1.493, 1.721] at 0.95 |
| return[gunbird, agent 2, 10M] | 22.82 | reward of a game | 100 | [21.85, 23.96] at 0.95 |
| score[gunbird, agent 2, 10M] | 3.643e+04 | points a game | 100 | [3.488e+04, 3.806e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 10M] | 98 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 10M] | 8 | games | 100 |  |
| cut_off[gunbird, agent 2, 10M] | 0 | games | 100 |  |
| distance_to_teacher[gunbird, agent 2, 10M] | 0.3049 | share of even buttons' distance | 1 |  |
| stays_over_stored[gunbird, 10M] | 0.7921 | share of the stored pair's ships lost a minute | 4 | [0.7506, 0.8343] at 0.95 |
| ships_per_min[gunbird, agent 1, 20M] | 1.243 | lost ships a minute of play | 100 | [1.167, 1.323] at 0.95 |
| return[gunbird, agent 1, 20M] | 26.01 | reward of a game | 100 | [24.28, 27.93] at 0.95 |
| score[gunbird, agent 1, 20M] | 2.607e+04 | points a game | 100 | [2.517e+04, 2.706e+04] at 0.95 |
| reached_boss[gunbird, agent 1, 20M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 20M] | 20 | games | 100 |  |
| cut_off[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| distance_to_teacher[gunbird, agent 1, 20M] | 0.2236 | share of even buttons' distance | 1 |  |
| ships_per_min[gunbird, agent 2, 20M] | 1.498 | lost ships a minute of play | 100 | [1.378, 1.623] at 0.95 |
| return[gunbird, agent 2, 20M] | 25.21 | reward of a game | 100 | [23.51, 27.09] at 0.95 |
| score[gunbird, agent 2, 20M] | 3.702e+04 | points a game | 100 | [3.541e+04, 3.873e+04] at 0.95 |
| reached_boss[gunbird, agent 2, 20M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 20M] | 16 | games | 100 |  |
| cut_off[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| distance_to_teacher[gunbird, agent 2, 20M] | 0.2432 | share of even buttons' distance | 1 |  |
| stays_over_stored[gunbird, 20M] | 0.7899 | share of the stored pair's ships lost a minute | 4 | [0.7448, 0.8374] at 0.95 |
| untaught_differences | 0 | values | 24 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 105528 |  |
| entry_differences | 0 | reads | 104512 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; and one network on two games, with teachers of weight 0, against the untaught build, which a weight of 0.001 is told from; and with a pull that falls to a floor of 0 against the stored taught build, which this plan's floor equals up to where the line reaches it, and not after; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference; two games at weight 0: 24 iterations without a difference from the untaught build; a pull with a floor of 0: 24 iterations without a difference from the stored taught build; with a quarter, none before the line reaches it
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): each picture is taught by its own game's teacher, whose part goes into that game's gradient before its cut; a teacher that is the student pulls with nothing; the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a stored teacher's outputs are the stored ones within 0; a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 8e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit; each picture has its own game's teacher; the taught step is by hand within 9e-07; the student as its own teacher: a distance of 0; a loaded run goes on bit for bit from the falling pull to its floor
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps it for the records; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): the taught pair against the untaught one on both sides of the marks, from made-up folders, and a price that waits for a whole training log; each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; the price in frames on made-up curves, with the luck between agents in its range; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game; 11 cases of the marks, 9 prices
- checks.check_stays (hand-worked, planted fault): the early stop on both sides of its mark, for both agents and for one, from the right game and the right frames only, and never from a log that isn't whole; the scheduler's word for it, once; a network that is the stored one, and one whose last bit differs; another run's teachers are refused; the stop on 11 pairs of logs; one bit in a network is seen; 3 other sets of teachers are refused
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_teaching (hand-worked, planted fault): the weight at the start, half way and from the floor on, as the training is given it; both 80M agents or both 40M ones, never one of each, also when a file is cut off or missing; teachers that load, and others that don't give their outputs or come for other games; the early look on both sides of its limit; one run that fails only gives an alarm, a game that fails in both runs pauses them, once, and doesn't take over from another pause; the pull comes to its floor at 12M frames, which are 3M decisions; the rule with whole, cut off, spoilt and missing files; the early look on both sides; an alarm for one run, a pause when a game fails in both
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- checks.check_unheard (planted fault): a missing, an old and a broken report of the PC's watcher, each: no speed test and no training begins; an alarm at 5 min and no pause before 15; then a pause that ends 5 min after the watcher is back, and that a use of the PC or the button takes over; a short gap or a PC that slept does nothing; the speed test ends; 3 kinds of silence in 3 places, 9 starts refused
- **It is the stored run up to where the pulls part:** at 10M frames in all, 5M of each game, every number of both networks is the stored run's. Neither run was ever paused or restarted. The pulls part at 12M.
- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in 48 new games, and none in the pay of 1,016 stored Gunbird credits.
- **The speed test on the PC's card:** 1,277 decisions a second, 100% of the stored run's 1,283; the limit was 80%. Card 7.9 GB of at most 9.
- **The pause with a made-up watcher, on the PC's card:** passed. **Both pause buttons,** in a start of the training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test was put off. No pause came during this training.
- **The rules** (`python3 analysis/marks.py check`) give the thresholds that the plan prints, and read the stored run as "it comes anyway". No reading here changes with the stored run's unrounded numbers.

## Deviations from the plan

Nothing in the training, the pull or the marks changed after the approval.

- **Three things the plan left open** were fixed while the runs trained, before the first test game: the distance that belongs to a reading is the one at the last mark played; it is the sum of the distances over the sum of the even buttons'; and the stored run's numbers are the plan's rounded ones.
- **The stored run's distance from 7M to 8M is 0.45 and 0.43 when counted so,** not 0.44 and 0.42 as the plan says. The plan's come from a coarser log, with a row every 0.2M frames of the game, whose rows don't end at 7M and 8M. It changes no reading.
- **Added after the marks were read,** with no mark of its own: the section on parking (`analysis/parking.py`).
- **The test games at 10M frames were played while the training still ran.** Nothing in the training was changed after them.
- **The checks on the real games ran at the trained commit only after the training.**
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Budget"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

One, at the top of the page.

## Reproduce

```sh
python3 experiments/2026-12-28-two-games-pull-stays/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-28-two-games-pull-stays/analysis/figures.py
```

That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about 8 minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0.

## Notes

- **Training:** 4.4 hours, no fault, no pause, no restart. Peak on the card 7.9 GB. No downloads.
- **Test games:** 800, 0 cut off at 10 minutes.
- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of both agents at 5M, 10M and 20M frames of each game.

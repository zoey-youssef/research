# two-games - what does it cost to train one network on Gunbird and Gunhed together?: results

**By the plan's marks, sharing one network cost nothing readable in Gunhed. In Gunbird the reading is "some loss or a split, size not readable with two agents". Both Gunbird agents were worse than both agents that learned it alone, by 13% on average (no mark; agent 1 only just).** Two agents give a lead, not a finding.

Ships lost a minute in 100 test games, after 40M frames of that game. Lower is better.

| Game | Both games, agents 1 and 2 | Alone, 40M | The plan's reading |
|---|---|---|---|
| Gunbird, stage 1 | 1.72, 1.91 | 1.66, 1.55 | **Some loss or a split, size not readable** |
| Gunhed | 1.05, 1.15 | 1.22, 1.18 | **No loss** |

**"Not readable" doesn't mean a small loss.** In Gunbird this reading fits a true loss of 10 to 21% best: by the plan's table 68 to 82% of such runs read so, and 13% with no loss. A loss as large as from half the frames would have been called heavy only 28% of the time, so it isn't ruled out.

Two limits belong beside these numbers:

- **The shared network had twice as many updates for each frame of a game.** So this is the cost of this way of training together, not of sharing alone. Beside agents alone with as many updates (80M frames, so twice the practice of the game too) Gunbird is clearly behind: 1.32 and 1.33 there, in stage 1. Gunhed's were 0.93 and 1.01, and agent 1 is within luck of the second. No mark reads this.
- **Ships lost a minute is a weak measure in Gunhed.** A ship that never moves and only shoots loses 1.00 a minute: about as many as agent 1 and fewer than agent 2. (That number comes from one set of 100 games and has no range.) Alone, the measure also hardly moves from 8M to 28M frames. "No loss" says that they are no worse than the agents alone, not that they play well.

Experiment `2026-12-27-two-games`, two agents (seeds 1 and 2) from scratch to 80M frames each, 40M of each game, trained on 2026-12-27 and 28 at research `003be3d5`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

![Ships lost a minute in both games, in the test games and in training](figures/answer.png)

## The marks

| Game | No loss: both at most | Heavy loss: both at least | Gain: both at most | Agent 1 | Agent 2 |
|---|---|---|---|---|---|
| Gunbird | 1.77 | 1.96 | 1.36 | 1.72 (1.67 to 1.77) | 1.91 (1.84 to 1.97) |
| Gunhed | 1.32 | 1.45 | 1.02 | 1.05 (1.00 to 1.12) | 1.15 (1.11 to 1.20) |

The ranges are 95%, for luck in the test games alone. How much luck lies in a training run, two agents can't show.

- **Gunbird:** agent 1 is within the "no loss" mark, agent 2 is between the marks, so no reading fits. That both are worse than both agents alone is no mark, and agent 1's gap is within luck.
- **Gunhed:** both agents are better than both agents alone, by 8% on average (no mark). The plan's "gain" needs both at 1.02 or less, so it isn't one.
- **Half way,** at 20M frames a game, the plan reads no mark: Gunbird 2.43 and 2.12 (alone 2.02 and 1.90), Gunhed 1.55 and 1.30 (alone 1.43 and 1.47).

## The price in frames

How many frames the agents alone needed to be as good, read from the training logs. The range holds the 5.5% by which two agents trained alike differ. The factor is 40M over those frames: above 1, sharing cost frames.

| Game | Agent | As good as after | Factor |
|---|---|---|---|
| Gunbird | 1 | 24M to 32M frames alone | 1.25 to 1.67 |
| Gunbird | 2 | 20M to 28M frames alone | 1.43 to 2.00 |
| Gunhed | 1 | 48M to 76M frames alone | 0.53 to 0.83 |
| Gunhed | 2 | 36M to 60M frames alone | 0.67 to 1.11 |

- **The ranges are the plan's and probably too narrow** (added after the results): this run's own pairs differ by 10% in Gunbird and 9% in Gunhed, not by 5.5%. With 11%, Gunbird's are 1.00 to 2.00 and 1.11 to 2.00; Gunhed's are at most 0.91 with an open lower end, and 0.67 to 1.25.
- **What "no loss" looks like here** (added after the results): an agent that learned alone, priced the same way, gets 0.77 to 1.25 and 0.67 to 1.25 in Gunbird, and 0.67 to 1.11 and 0.67 to 1.11 in Gunhed. So Gunbird's price leans to a loss, and Gunhed's shows no difference.
- **For the budget** the plan takes the upper end: Gunbird needed up to 2 times the frames.
- **Gunhed's price says little.** The logs alone are nearly level for long stretches, so a small difference in ships moves it by many frames. It uses `2026-12-27-gunhed-longer`'s log to 80M frames, as planned. With the log to 40M that the run had, it said "more than 40M frames alone" and "36M to over 40M frames alone".

## How far they get

| Gunhed, of 100 test games | Reach the first mini-boss | Get past it | Return | Score |
|---|---|---|---|---|
| Both games, agent 1 | 52 | **8** | 61.2 (55.3 to 67.4) | 76,924 |
| Both games, agent 2 | 16 | **0** | 57.1 (52.3 to 61.5) | 53,626 |
| Alone, 40M, agent 1 | 6 | 0 | 48.3 | 32,401 |
| Alone, 40M, agent 2 | 25 | 0 | 61.2 | 47,888 |
| A ship that never moves | 74 | 0 | 79.9 | 80,560 |

- **Agent 1 got past the first mini-boss in 8 of 100 games, agent 2 in none.** Alone, none did by 40M frames; at 60M they did in 1 and 6 games, at 80M in 3 and 3. So 8 isn't more than one agent alone has shown, though it came at fewer frames of the game. One agent of two; no mark reads it.
- **The ship that never moves is ahead** on return and score, and reaches the mini-boss more often.
- **Gunbird:** they reach the first boss in 99 and 100 of 100 games and get past stage 1 in none, like the agents alone at 40M. Alone at 80M frames, those got past it in 27 and 13 games.

## Do the games pull against each other?

**They don't pull against each other, but they don't pull together either.** Between the games the cosine is about 0 (-0.001 and 0.004). Two halves of one game agree a little more (0.02 to 0.06), so by the plan's rule the wider angle counts: a step for one game does about nothing for the other. It shows mainly in the critic's parts. For the policy's parts even the yardstick is too near 0 to tell. The parts as they are used at every step agree a little, by 0.027 and 0.048.

![Agreement between the games' gradients and between two halves of one game](figures/both-agreement.png)

## What the plan expected, and what follows

- **Expected:** a loss in at least one game. Gunbird leans that way, but its size isn't readable. The plan called this the likeliest answer.
- **What follows,** by the plan's table (its last row): go on planning with the price's range, with its upper end for the budget. A third game may follow. Two more agents only if a decision hangs on the size.

## What this can't say

- **Anything about a loss or gain under about 15%,** and in Gunbird not even that a loss of 21% isn't there (above). Gunbird's 13% and Gunhed's 8% are both under it.
- **What the loss in Gunbird would come from:** the shared weights, the shared optimizer, the smaller half batches, one critic output for two ranges of return, the lower learning rate at equal frames of a game, or too small a network.
- **What happens with more games,** or with games that are less alike.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| ships_per_min[gunbird, agent 1, 20M] | 2.433 | lost ships a minute of play | 100 | [2.361, 2.519] at 0.95 |
| return[gunbird, agent 1, 20M] | 19.36 | reward of a game | 100 | [19.05, 19.62] at 0.95 |
| score[gunbird, agent 1, 20M] | 2.406e+04 | points a game | 100 | [2.292e+04, 2.525e+04] at 0.95 |
| bombs[gunbird, agent 1, 20M] | 6.22 | a game | 100 | [6.11, 6.33] at 0.95 |
| reached_boss[gunbird, agent 1, 20M] | 97 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 1, 40M] | 1.718 | lost ships a minute of play | 100 | [1.671, 1.771] at 0.95 |
| return[gunbird, agent 1, 40M] | 21.23 | reward of a game | 100 | [20.96, 21.45] at 0.95 |
| score[gunbird, agent 1, 40M] | 3.093e+04 | points a game | 100 | [2.956e+04, 3.242e+04] at 0.95 |
| bombs[gunbird, agent 1, 40M] | 6.54 | a game | 100 | [6.42, 6.65] at 0.95 |
| reached_boss[gunbird, agent 1, 40M] | 99 | games | 100 |  |
| past_stage_1[gunbird, agent 1, 40M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 1, 40M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 20M] | 2.123 | lost ships a minute of play | 100 | [2.051, 2.204] at 0.95 |
| return[gunbird, agent 2, 20M] | 19.75 | reward of a game | 100 | [19.5, 19.95] at 0.95 |
| score[gunbird, agent 2, 20M] | 2.366e+04 | points a game | 100 | [2.252e+04, 2.483e+04] at 0.95 |
| bombs[gunbird, agent 2, 20M] | 6.27 | a game | 100 | [6.18, 6.36] at 0.95 |
| reached_boss[gunbird, agent 2, 20M] | 99 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunbird, agent 2, 40M] | 1.905 | lost ships a minute of play | 100 | [1.845, 1.967] at 0.95 |
| return[gunbird, agent 2, 40M] | 20.35 | reward of a game | 100 | [20.21, 20.51] at 0.95 |
| score[gunbird, agent 2, 40M] | 2.611e+04 | points a game | 100 | [2.49e+04, 2.729e+04] at 0.95 |
| bombs[gunbird, agent 2, 40M] | 6.25 | a game | 100 | [6.15, 6.34] at 0.95 |
| reached_boss[gunbird, agent 2, 40M] | 100 | games | 100 |  |
| past_stage_1[gunbird, agent 2, 40M] | 0 | games | 100 |  |
| cut_off[gunbird, agent 2, 40M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 20M] | 1.549 | lost ships a minute of play | 100 | [1.465, 1.642] at 0.95 |
| return[gunhed, agent 1, 20M] | 33.95 | reward of a game | 100 | [29.62, 38.68] at 0.95 |
| score[gunhed, agent 1, 20M] | 2.053e+04 | points a game | 100 | [1.609e+04, 2.545e+04] at 0.95 |
| bombs[gunhed, agent 1, 20M] | 10.52 | a game | 100 | [9.92, 11.18] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 20M] | 8 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 1, 40M] | 1.052 | lost ships a minute of play | 100 | [0.9971, 1.118] at 0.95 |
| return[gunhed, agent 1, 40M] | 61.19 | reward of a game | 100 | [55.27, 67.45] at 0.95 |
| score[gunhed, agent 1, 40M] | 7.692e+04 | points a game | 100 | [6.486e+04, 8.901e+04] at 0.95 |
| bombs[gunhed, agent 1, 40M] | 17.02 | a game | 100 | [15.58, 18.52] at 0.95 |
| reached_mini_boss[gunhed, agent 1, 40M] | 52 | games | 100 |  |
| past_mini_boss[gunhed, agent 1, 40M] | 8 | games | 100 |  |
| past_stage_1[gunhed, agent 1, 40M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 1, 40M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 20M] | 1.298 | lost ships a minute of play | 100 | [1.24, 1.363] at 0.95 |
| return[gunhed, agent 2, 20M] | 43.77 | reward of a game | 100 | [39.05, 48.65] at 0.95 |
| score[gunhed, agent 2, 20M] | 3.142e+04 | points a game | 100 | [2.607e+04, 3.723e+04] at 0.95 |
| bombs[gunhed, agent 2, 20M] | 11.8 | a game | 100 | [11.13, 12.52] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 20M] | 7 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 20M] | 0 | games | 100 |  |
| ships_per_min[gunhed, agent 2, 40M] | 1.153 | lost ships a minute of play | 100 | [1.108, 1.202] at 0.95 |
| return[gunhed, agent 2, 40M] | 57.13 | reward of a game | 100 | [52.26, 61.54] at 0.95 |
| score[gunhed, agent 2, 40M] | 5.363e+04 | points a game | 100 | [4.636e+04, 6.121e+04] at 0.95 |
| bombs[gunhed, agent 2, 40M] | 13.67 | a game | 100 | [12.94, 14.43] at 0.95 |
| reached_mini_boss[gunhed, agent 2, 40M] | 16 | games | 100 |  |
| past_mini_boss[gunhed, agent 2, 40M] | 0 | games | 100 |  |
| past_stage_1[gunhed, agent 2, 40M] | 0 | games | 100 |  |
| cut_off[gunhed, agent 2, 40M] | 0 | games | 100 |  |
| single_game_differences | 0 | values | 48 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |
| reward_differences | 0 | steps | 105528 |  |
| entry_differences | 0 | reads | 104512 |  |
| gradient_cosine[agent 1, gunbird against gunhed] | -0.001 | cosine | 195 |  |
| gradient_cosine[agent 1, two halves of gunbird] | 0.0405 | cosine | 195 |  |
| gradient_cosine[agent 1, two halves of gunhed] | 0.0571 | cosine | 195 |  |
| gradient_cosine_each_step[agent 1] | 0.0273 | cosine, the parts as they are used | 195 |  |
| gradient_cosine[agent 2, gunbird against gunhed] | 0.0037 | cosine | 195 |  |
| gradient_cosine[agent 2, two halves of gunbird] | 0.019 | cosine | 195 |  |
| gradient_cosine[agent 2, two halves of gunhed] | 0.059 | cosine | 195 |  |
| gradient_cosine_each_step[agent 2] | 0.0475 | cosine, the parts as they are used | 195 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by power-habit's (a game as Gunbird) and gunhed-color's (one as Gunhed): the same pictures, pay, counts, losses and weights, bit for bit; toy: 8 games and 24 iterations without a difference; toy-back: 8 games and 24 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): the step of two games is the mean of the gradients that each gives alone, and one gradient for both is another; a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit; two games' step is the mean of each one's own within 4e-07 of its length (one gradient for both: 0.072); a loaded run of two games goes on bit for bit
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_put_off (planted fault): the gate before the card takes a live pause test that somebody put off, says that it hasn't passed and keeps it for the records; without who, when, words or what was seen it is refused, as is a made-up test that was put off, is of other code or wasn't on the card; a live test that was put off is taken and said; 20 others aren't
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_same (reference, planted fault): every setting equals 2026-12-26-gunhed-color's but the games, the saves, the end and the test games' marks, and a changed one is noticed; a card that Zoey's game fills before the watcher sees it, on both sides of the time limit; 0 changed settings, 3 full cards
- checks.check_shared (hand-worked, planted fault): a reading waits for a whole training log; each game's gradient apart in the time log, on a made-up card; the measuring takes every practice game, in two halves that share none, where the old choice left out half; the marks of both games on both sides; the price in frames on made-up curves, with the luck between agents in its range; the stored agents' logs give the numbers of their own games; games whose buttons differ are refused; the groups of environments play the games in turn; the policy has one head and no input for the game; 12 cases of the marks, 9 prices
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. 0 differences to the single-game code in 48 new games of both; 0 in the pay of 1,016 stored Gunbird credits (1,493,721 steps); in Gunhed no step paid otherwise than the rule, and none paid on ground covered before.
- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed:** Zoey put that test off on 2026-12-27. Seen live that day: both runs left the card 2 seconds after the watcher said busy. Never seen live: their return after 5 idle minutes.
- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute differ.

## Deviations from the plan

- **The live test of the pause was put off,** and the training began without it. The training's own records say so.
- **The checks on the real games ran at the trained commit only after the training,** with the result above. Before it they had passed at an earlier commit, `c91521eb`, without stored Gunbird games. Between the two the training code gained only measurements. The full smoke ran at `c3e32bfd`, whose only difference to the trained code is the gate for the pause test.
- **The time:** the training took 8.0 hours, against 6.4 planned at the single-game speed. The speed test had said 7.6, at 81% of that speed.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

Gunbird's distance: the older games held another measure (where their ships were lost, on average), so the grey points are counted anew as new ground.

Every graph of the live page, with its axes. The agents that learned one game alone are grey.

![Gunbird: the test games](figures/gunbird-tests.png)

![Gunbird: the newest test games by shot level](figures/gunbird-newest.png)

![Gunbird: the training](figures/gunbird-training.png)

![Gunbird: what a game earns, and shooting, bombs and power-ups](figures/gunbird-pay-and-hands.png)

![Gunhed: the test games](figures/gunhed-tests.png)

![Gunhed: the newest test games by shot level](figures/gunhed-newest.png)

![Gunhed: the training](figures/gunhed-training.png)

![Gunhed: what a game earns, and shooting, bombs and power-ups](figures/gunhed-pay-and-hands.png)

![The run itself: agreement at every step, learning rate, bonus, speed](figures/both-run.png)

## Reproduce

```sh
python3 experiments/2026-12-27-two-games/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-27-two-games/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 9 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about 7 minutes, with the plan's tolerances: `single_game_differences` 0 and `reward_differences` 0. `reward_differences` counts Gunhed's steps and the stored Gunbird credits together.

## Notes

- **Training:** no fault, no pause, no restart. Peak on the card 8.3 GB. No downloads.
- **Test games:** 800, none cut off at 10 minutes.
- **Worth running next:** two more agents if Gunbird's size matters; Gunbird alone with 8 games a run would show whether the smaller half batches cost as much without a second game.

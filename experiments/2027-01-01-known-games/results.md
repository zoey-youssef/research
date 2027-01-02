# known-games - does an agent that has learnt two games learn a third of the same maker faster?: results

**The test: do networks that learnt Gunbird and then Strikers 1945 still know Gunbird? No Gunbird skill can be seen in how they play, as little as in networks that never played it. Up to about 11% of the old skill could be missed. How fast they would learn it again wasn't tested.**

**They lose 2.89 ships a minute in Gunbird, networks that never played it 2.89, the networks they came from 2.17 and random play 3.02. Against the networks that never played it that is 0.0% fewer, 95% range -2.8 to 2.6% (below 0 is more).**

**The plan's own number is 15% (95% range 7% to 25%), on a scale from random play at 0 to the networks they came from at 100%; its rule says: has learnt two games and plays one. Networks that never played Gunbird stand at 15% (6% to 25%) on that scale, so the 15% isn't shown to be Gunbird skill.**

**The experiment ended after this test, so the question in the title has no answer here.**

Experiment `2027-01-01-known-games`, run on 2027-01-01 at research `30667e6c6ba9` (code id `inputs.src` `5cda3cffb672`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| old_skill_beyond_strikers | -0.0006205 | of what the Gunbird networks have over networks that never played it: 0 none of it is left, 1 all; the range's upper end is what could be missed | 24 | [-0.1171, 0.107] at 0.95 |
| gunbird_left | 0.1534 | from random play (0) to the networks they came from (1); not by itself Gunbird skill, see never_played_left | 8 | [0.06776, 0.2475] at 0.95 |
| never_played_left | 0.154 | from random play (0) to the networks they came from (1); not by itself Gunbird skill, see never_played_left | 8 | [0.06386, 0.2543] at 0.95 |
| two_under_never_played | -0.0001545 | 1 minus the two-game networks' ships lost a minute over those of networks that never played Gunbird | 16 | [-0.02767, 0.02556] at 0.95 |
| ships_two_games | 2.886 | ships lost a minute in stage 1 of Gunbird, the networks' mean by logarithms | 8 |  |
| ships_gunbird_only | 2.167 | ships lost a minute in stage 1 of Gunbird, the networks' mean by logarithms | 8 |  |
| ships_never_played | 2.886 | ships lost a minute in stage 1 of Gunbird, the networks' mean by logarithms | 8 |  |
| ships_random | 3.016 | ships lost a minute in stage 1 of Gunbird | 400 |  |

## Before and after Strikers 1945

Ships lost a minute in stage 1 of Gunbird; lower is better. 100 games a network and 400 of random play, untrained, under training's rules.

| Network | After Gunbird | The same, after 20M frames of Strikers 1945 | Between random play (0) and before (100%) |
| --- | --- | --- | --- |
| A1 (no rule changed) | 2.06 | 2.93 | 9% |
| A2 (no rule changed) | 1.95 | 2.92 | 9% |
| B1 (the critic's limit off) | 1.87 | 2.89 | 11% |
| B2 (the critic's limit off) | 2.12 | 2.92 | 11% |
| C1 (the stronger shot half the time) | 2.45 | 2.86 | 28% |
| C2 (the stronger shot half the time) | 2.48 | 2.95 | 12% |
| D1 (paid by points) | 2.10 | 2.81 | 22% |
| D2 (paid by points) | 2.39 | 2.81 | 33% |
| **Mean** | **2.17** | **2.89** | **15%** |
| Random play | 3.02 |  |  |

- **The last column isn't skill kept.** It is random play's number minus the network's, over random play's minus that of the network it came from. Networks that never played Gunbird stand at 5% to 32% on it, each against the mean of the eight before.
- **The means** are of logarithms; each network counts once.
- **The ranges** draw the networks, every network's games and random play's again, 2000 times. The plan's number was half or more in 0% of them.

## Networks that never played Gunbird

Eight networks that learnt Strikers 1945 alone for 20M frames, 100 games each.

| Network's seed | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | **Mean** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ships lost a minute | 2.87 | 2.84 | 2.97 | 2.97 | 2.74 | 2.95 | 2.89 | 2.86 | **2.89** |

## What the measure sees

All 2,800 games ended in stage 1, with the last ship lost. No game shows what a network would still know of later stages.

So the number says how long the ships last in stage 1, and no more. The score, which no rule here uses, stands beside it:

| Networks | Seconds a game | Points a game |
| --- | --- | --- |
| After Gunbird | 83 | 30,509 |
| The same, after Strikers 1945 | 62 | 21,545 |
| Never played Gunbird | 62 | 22,228 |
| Random play | 60 | 20,893 |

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
- checks.check_known (hand-worked, planted fault): what is left of the old skill is a hand-worked number, and the page's words change at half; the first sentence hangs on the comparison with networks that never played it, on both sides of its range; a stored network played twice with one seed gives the same games; a test that was cut off goes on without a game twice; a player short of a game gives no reading; a changed file or another network's is refused; parents that don't beat random play give no reading; 12 cases of the rule, 13 of its range, 56 games on the made-up game, 3 of the files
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

- **The training wasn't run.** The approved plan had two known games against none, and then two against one, on Samurai Aces. Zoey put it off on 2027-01-01, before any code of its own was written: the next experiment trains the known games along with the new one. So the question in this page's title and the plan's marks have no answer here, and the tolerances below are of numbers that were never measured.
- **Eight networks that never played Gunbird were added** to the test, 800 games, while the plan's games were played and before any number was read. The plan's rule doesn't use them.
- **Time:** 68 minutes for the plan's 2,000 games at 4 processes, 80 planned, and 26 for the added ones. No downloads, no graphics card.
- **The code for the training is still here,** as it was copied from 2026-12-31-family-psikyo. Nothing on this page comes from it.

## Figures

- none

## Reproduce

```sh
./run.sh
```

**What a rerun must match:** the plan's tolerances are of numbers that were never measured, so they decide nothing here. Read from `src/stored/games.csv`, these 8 metrics of results.json must come out exactly equal, with their ranges: `old_skill_beyond_strikers`, `gunbird_left`, `never_played_left`, `two_under_never_played`, `ships_two_games`, `ships_gunbird_only`, `ships_never_played`, `ships_random`.

`./run.sh` runs the checks and reads the stored games again. `--stage known`, with the folders that run.sh's header names, plays them anew (about 95 minutes at 4 processes); the stored networks aren't in the repository. The games have the seeds 7000 to 7099, random play each of them four times; the ranges' draws have seed 0.

Expected wall clock: about 15 min.
Tolerances (plan.md): `carried_differences: 0`; `lead_from_logs: 0`; `two_against_one_from_logs: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **What they have above random play** is no more than what Strikers 1945 gives by itself: networks that never played Gunbird have as much.
- **Relearning wasn't tested.** Whether they would learn Gunbird again faster than a new agent is open.
- **The test agrees with the training's own logs:** the eight Gunbird networks' numbers lie within 7% of what each lost at 18M to 20M frames of its training (2026-12-31-family-psikyo's plan, "The sources").
- **One case:** 20M frames of each game, in this order, with nothing done to keep the first. Whether playing the old game along with the new one keeps it is the next experiment's question.
- **The games were played** on 2027-01-01 at research 1ba93dcb (the plan's 2,000) and 5688dbbd (the added 800), harness 664eaab2, on the Mac's processor.

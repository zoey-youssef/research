# survival-measures - do the long run's agents dodge the first boss, and why are they worse in stage 2?: results

Experiment `2026-12-25-survival-measures`, run on 2026-12-25 at research `dba15d6b65ab` (code id `inputs.src` `89bfbb2a07c0`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## In short

- **The first boss: they dodge, and they have a favourite corner.** Within 12 pixels, balls come 0.23 to 0.37 times as often as they would if the ship moved as it does with no ball near. The starting agents dodge much less: 0.82 and 0.85, or about 0.47 if a hit isn't counted as a close ball (measurement 2). The ship also spends about 40% of the fight in the bottom right corner, and games of one snapshot follow similar routes.
- **They survive the boss, they don't kill it.** All 469 wins of the trained agents are the boss's time limit, after 120 to 139 seconds. None is a kill.
- **Without bombs far fewer games get past it: "Carried by bombs" by the plan's marks, for all six.** This is from the fair test, which lets go of the button and keeps everything else. C-seed1 still gets past in 12, 16 and 34 of 100 games, GLR-seed3 in none.
- **What the bombs do at the boss is save the next ship\*.** Until they lose a ship there, both agents lose ships about as often without bombs as with them (0.8 to 1.35 times the rate). After that, a new ship whose bombs work drops one within 5 seconds in 88 to 98% of cases, and most of these ships last the fight. One whose bombs don't go off is mostly lost within seconds, in both agents.
- **Why GLR-seed3 never gets past without bombs\*:** it loses a ship at the boss in every game that gets there, and in 299 of 300 with bombs. C-seed1 gets through without losing one in 9 of 62, 14 of 55 and 28 of 92 games without bombs, and those are most of its wins.
- **Stage 2: they got better at it, not worse.** From equal starts they lose 0.4 to 0.6 times as many ships per minute as the starting agents. At 80M about two thirds of their ships there go at stage 2's boss.

Ranges in brackets are 95%, from drawing whole games. Marked * : worked out after the run from the same games ([analysis/after_run.py](analysis/after_run.py), [after_run.json](analysis/after_run.json)), so not fixed in advance.

### 1. Full games, with and without bombs (100 each)

"Without" is the fair test, added to the plan after the first results and before its games (plan.md, "Added after the results"): the agent chooses as always, its move and shot are kept, and only the bomb button is let go before the game gets it.

| Agent | Past the boss: with bombs | without | Ships lost per minute before the boss: with | without | at the boss: with | without | Reading by the plan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 0 | 0 | 0.2 | 3.1 (2.8 to 3.3) | 2.9 | 2.8 (2.6 to 3.0) |  |
| C-seed1 40M | 74 | 12 | 0.7 | 3.9 (3.5 to 4.3) | 0.7 | 0.8 (0.6 to 0.9) | Carried by bombs |
| C-seed1 60M | 69 | 16 | 1.2 | 4.2 (3.8 to 4.7) | 0.5 | 0.6 (0.4 to 0.7) | Carried by bombs |
| C-seed1 80M | 81 | 34 | 1.2 | 2.6 (2.3 to 2.8) | 0.4 | 0.6 (0.5 to 0.7) | Carried by bombs |
| GLR-seed3 start | 0 | 0 | 0.3 | 3.6 (3.3 to 4.0) | 2.6 | 2.8 (2.5 to 3.2) |  |
| GLR-seed3 40M | 83 | 0 | 0.3 | 1.2 (1.0 to 1.4) | 0.8 | 2.0 (1.9 to 2.1) | Carried by bombs |
| GLR-seed3 60M | 80 | 0 | 0.7 | 1.9 (1.6 to 2.2) | 0.7 | 1.6 (1.5 to 1.7) | Carried by bombs |
| GLR-seed3 80M | 82 | 0 | 0.9 | 3.8 (3.4 to 4.2) | 0.6 | 1.3 (1.2 to 1.5) | Carried by bombs |

- **The rates at the boss don't show who needs bombs there.** They mix the time before and after the first ship is lost, which differ (next table). C-seed1 mostly comes with one ship when it has no bombs, so little time after a loss enters its rate.
- **On the way to the boss,** where they normally drop their bombs, both lose 2.2 to 5.9 times as many ships a minute as with them. So they come to the boss with fewer ships, and some games never get there.

**The boss fight before and after the first ship lost there\*** (ships lost per minute):

| Agent | Until the first ship is lost: with bombs | without | After it: with bombs | without | Games that lose a ship there: with | without |
| --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 2.2 (2.1 to 2.2) | 2.3 (2.2 to 2.4) | 3.6 (3.4 to 3.9) | 12.7 (10.8 to 14.7) | 100 of 100 | 86 of 86 |
| C-seed1 40M | 0.8 (0.7 to 0.8) | 0.6 (0.5 to 0.8) | 0.7 (0.5 to 0.9) | 2.6 (1.7 to 3.9) | 94 of 100 | 53 of 62 |
| C-seed1 60M | 0.4 (0.3 to 0.5) | 0.5 (0.4 to 0.6) | 0.7 (0.5 to 1.0) | 3.0 (1.7 to 5.5) | 67 of 100 | 41 of 55 |
| C-seed1 80M | 0.4 (0.4 to 0.5) | 0.4 (0.4 to 0.5) | 0.5 (0.3 to 0.7) | 3.7 (2.3 to 6.0) | 69 of 100 | 64 of 92 |
| GLR-seed3 start | 2.1 (1.9 to 2.2) | 2.3 (2.0 to 2.5) | 3.1 (2.9 to 3.4) | 9.5 (6.9 to 13.2) | 100 of 100 | 68 of 68 |
| GLR-seed3 40M | 0.9 (0.9 to 0.9) | 1.0 (0.9 to 1.1) | 0.6 (0.4 to 0.7) | 9.5 (8.6 to 10.5) | 100 of 100 | 98 of 98 |
| GLR-seed3 60M | 0.8 (0.8 to 0.8) | 0.9 (0.9 to 1.0) | 0.5 (0.4 to 0.7) | 9.2 (7.9 to 10.6) | 100 of 100 | 95 of 95 |
| GLR-seed3 80M | 0.8 (0.8 to 0.9) | 1.1 (1.0 to 1.2) | 0.3 (0.2 to 0.5) | 11.7 (10.0 to 13.3) | 99 of 100 | 69 of 69 |

**The ships that come back during the boss fight\*** (seconds from the first moment they can be steered):

| Agent | With bombs: ships | first bomb goes off after (median) | bomb within 1 s | lost there | Without: ships | lost there | after (median of those lost) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 189 | 0.2 s | 189 | 189 | 24 | 24 | 2 s |
| C-seed1 40M | 124 | 0.2 s | 121 | 56 | 21 | 18 | 11 s |
| C-seed1 60M | 67 | 0.3 s | 59 | 31 | 13 | 11 | 7 s |
| C-seed1 80M | 75 | 0.2 s | 63 | 25 | 31 | 25 | 7 s |
| GLR-seed3 start | 178 | 0.1 s | 174 | 178 | 24 | 24 | 3 s |
| GLR-seed3 40M | 131 | 1.0 s | 64 | 48 | 127 | 127 | 4 s |
| GLR-seed3 60M | 122 | 0.6 s | 85 | 42 | 86 | 86 | 4 s |
| GLR-seed3 80M | 106 | 0.7 s | 73 | 25 | 16 | 16 | 4 s |

- **The first ship:** the trained agents lose it at 0.8 to 1.35 times the rate without bombs, the most for GLR-seed3 at 80M. None of these reaches the 1.5 that counts as a difference.
- **After it:** 3.8 to 8.1 times the rate for C-seed1 and 17 to 37 times for GLR-seed3. The time after a loss without bombs is short: 4 to 7 minutes in all for C-seed1, 1 to 13 for GLR-seed3.
- **New ships and the button:** in the normal games the agent holds it from the first moments on, and half of the new ships have dropped a bomb after 0.2 to 1.0 seconds. In the fair test it presses just as soon, and nothing happens.
- **What can't be told apart:** whether the new ship is lost for want of the bomb's blast, or because the agent sees bombs that don't go off.

**The same games by how many ships they had when the boss came\*** (games past the boss of games that arrived):

| Agent | 3 ships: with bombs | without | 2 ships: with | without | 1 ship: with | without |
| --- | --- | --- | --- | --- | --- | --- |
| C-seed1 40M | 50 of 60 | - | 24 of 37 | 5 of 23 | 0 of 3 | 7 of 39 |
| C-seed1 60M | 33 of 38 | 1 of 1 | 30 of 43 | 6 of 17 | 6 of 19 | 9 of 37 |
| C-seed1 80M | 29 of 34 | 2 of 3 | 46 of 57 | 17 of 40 | 6 of 9 | 15 of 49 |
| GLR-seed3 40M | 74 of 79 | 0 of 39 | 9 of 20 | 0 of 49 | 0 of 1 | 0 of 10 |
| GLR-seed3 60M | 54 of 59 | 0 of 27 | 26 of 37 | 0 of 32 | 0 of 4 | 0 of 36 |
| GLR-seed3 80M | 40 of 46 | - | 42 of 51 | 0 of 16 | 0 of 3 | 0 of 53 |

- **C-seed1, the way there or the fight?** If its games without bombs had won as often as those with bombs that arrived with the same number of ships, it would have about 15, 24 and 68 wins at 40M, 60M and 80M. It has 12, 16 and 34. So at 40M and 60M most of the lost wins come from arriving with fewer ships, or not at all, and at 80M most come from the fight. This is rough: the wins with one ship and bombs rest on 3 to 19 games.
- **GLR-seed3** never gets past, whatever it arrives with.

**With bombs, most of the boss fight passes without any\*.** The agents arrive with none, and drop those of a new ship soon after it comes. 89 to 95% of the fight passes with no bomb in hand and none dropped in the last 5 seconds. Ships lost per minute in that time alone: C-seed1 start 3.6 (3.4 to 3.8), C-seed1 40M 0.8 (0.7 to 0.9), C-seed1 60M 0.5 (0.4 to 0.6), C-seed1 80M 0.4 (0.3 to 0.5), GLR-seed3 start 3.0 (2.8 to 3.2), GLR-seed3 40M 0.7 (0.7 to 0.8), GLR-seed3 60M 0.7 (0.6 to 0.8), GLR-seed3 80M 0.6 (0.6 to 0.7).

**The first games without bombs, called "bomb actions left out" from here on, get no reading.**

- They left out every action with the bomb button and drew from the rest. The agents hold that button for 40 to 53% of the steps of the boss fight, bomb or no bomb, and their choice of it is tied to their choice of the move*: at 40M, C-seed1 drifts up and left on the steps with the button, and down and right on those without.
- So the ship was also steered differently. On the 32 frames stored with each snapshot, it changes the chosen move in 75% of the draws on average for C-seed1's trained snapshots (63 to 85% by snapshot) and in 19% for GLR-seed3's (10 to 32%)*.
- **What the difference makes:** C-seed1 got past the boss in 2, 1 and 1 of 100 of those games, against 12, 16 and 34 in the fair test. GLR-seed3 got past in none of either.

### 2. Where the ship sits in the boss fight (the 100 games with bombs)

| Agent | Share of time in its best 48 x 48 square | Two games' ships apart at the same second (same snapshot) | Reading by the plan |
| --- | --- | --- | --- |
| C-seed1 start | 18% | 48 px | Neither shown |
| C-seed1 40M | 40% | 22 px (20 to 24) | Both |
| C-seed1 60M | 37% | 24 px (22 to 28) | Dodging |
| C-seed1 80M | 37% | 18 px (16 to 18) | Both |
| GLR-seed3 start | 18% | 42 px | Neither shown |
| GLR-seed3 40M | 42% | 20 px (18 to 22) | Both |
| GLR-seed3 60M | 42% | 22 px (20 to 24) | Both |
| GLR-seed3 80M | 39% | 24 px (22 to 26) | Dodging |

**How often a ball comes close, over how often it would have if the ship had moved as it does with no ball near.** Below 1 is dodging:

| Agent | Within 12 px (the plan's), a hit counts as close | within 12 px, distance only* | Within 16 px, a hit counts as close* | within 16 px, distance only* |
| --- | --- | --- | --- | --- |
| C-seed1 start | 0.82 (0.77 to 0.88) | 0.47 (0.41 to 0.53) | 0.89 (0.84 to 0.93) | 0.71 (0.66 to 0.75) |
| C-seed1 40M | 0.31 (0.28 to 0.34) | 0.22 (0.19 to 0.25) | 0.47 (0.44 to 0.50) | 0.43 (0.40 to 0.46) |
| C-seed1 60M | 0.23 (0.20 to 0.26) | 0.18 (0.16 to 0.21) | 0.40 (0.38 to 0.43) | 0.38 (0.36 to 0.41) |
| C-seed1 80M | 0.37 (0.34 to 0.40) | 0.32 (0.29 to 0.35) | 0.54 (0.51 to 0.56) | 0.51 (0.49 to 0.54) |
| GLR-seed3 start | 0.85 (0.79 to 0.92) | 0.46 (0.40 to 0.52) | 0.88 (0.83 to 0.92) | 0.69 (0.64 to 0.74) |
| GLR-seed3 40M | 0.23 (0.20 to 0.26) | 0.15 (0.13 to 0.18) | 0.47 (0.45 to 0.49) | 0.44 (0.42 to 0.46) |
| GLR-seed3 60M | 0.25 (0.23 to 0.28) | 0.18 (0.16 to 0.21) | 0.51 (0.48 to 0.53) | 0.48 (0.46 to 0.51) |
| GLR-seed3 80M | 0.30 (0.27 to 0.32) | 0.23 (0.20 to 0.26) | 0.57 (0.55 to 0.58) | 0.54 (0.52 to 0.56) |

- **The rule about hits:** my measure counts every hit as a close ball, whatever the distance. The plan doesn't say so. A borrowed path can't be hit, so the rule makes the number larger. Without it the number is too small, since 12 px misses about half of the real hits and a path ends at its hit. The truth lies between the two.
- **It decides the starting agents' reading.** With the rule they read "Neither shown", by the plan's words alone "Dodging". So they dodge too, but much less than the trained agents, which holds in all four columns.
- **The size depends on the distance:** at 16 px the trained agents are at 0.38 to 0.57.
- **"Both" and "Dodging" are the same picture here.** The mark for a route is 24 px. The two agents that miss it are at 24.5 px, and their ranges span the mark.
- **The corner** (the square's middle is 192 across, 268 down) is the same for every trained agent. Over the whole fight the ship is 73 to 77 px from the boss across on average, and in line to hit it 37 to 43% of the time, against 51 to 59% for the starting agents. The corner misses the plan's mark for "one place" (50%).
- **C-seed1's 32 clean games at 60M** all came to the boss with no bomb. They used the same corner and much the same route as its other 37 wins, but fewer balls came within 12 px (hits counted): 0.16 (0.13 to 0.20) against 0.25 (0.21 to 0.28).
- **GLR-seed3 has one spot it can't get through*:** 96, 100 and 97 of its 100 games lose a ship between 60 and 90 seconds into the fight. For C-seed1 it is 62, 39 and 43. That goes with GLR-seed3's 1 clean game in 300.

### 3. Stage 2 from equal starts (100 games each, 3 ships, 2 bombs)

| Agent | Ships lost per minute, all of stage 2 | before its boss | at its boss* | Games that reach its boss | For comparison: stage 1 before its boss |
| --- | --- | --- | --- | --- | --- |
| C-seed1 start | 4.2 (4.0 to 4.5) | 4.0 | 7.3 (6.8 to 7.8) | 23 | 0.2 |
| C-seed1 40M | 2.5 (2.4 to 2.6) | 1.7 | 5.6 (5.4 to 5.9) | 91 | 0.7 |
| C-seed1 60M | 2.3 (2.2 to 2.3) | 1.3 | 5.0 (4.8 to 5.2) | 97 | 1.2 |
| C-seed1 80M | 2.0 (1.9 to 2.0) | 1.0 | 3.7 (3.5 to 3.8) | 100 | 1.2 |
| GLR-seed3 start | 4.5 (4.2 to 4.8) | 4.4 | 7.8 (7.3 to 8.3) | 18 | 0.3 |
| GLR-seed3 40M | 2.9 (2.7 to 3.0) | 2.4 | 5.5 (5.3 to 5.8) | 65 | 0.3 |
| GLR-seed3 60M | 2.5 (2.4 to 2.6) | 1.7 | 6.0 (5.7 to 6.3) | 91 | 0.7 |
| GLR-seed3 80M | 2.0 (1.9 to 2.0) | 1.1 | 3.5 (3.4 to 3.6) | 95 | 0.9 |

- **Why it looks worse than stage 1:** on the way to stage 2's boss, the 80M agents lose about as many ships per minute as on stage 1's way. At that boss they lose 3.5 to 3.7 a minute, against 0.4 to 0.6 at the first one. One game of 800 with bombs gets past it.
- **What they arrive with isn't the reason for the rate.** In full games they come to stage 2 with 1.4 to 1.8 ships and hardly a bomb, and still lose fewer ships per minute there than from equal starts (0.7 to 0.8 times). Fewer ships do end the game sooner.
- **Stage 1's way got worse** while the rest got better: from 0.2 to 1.2 ships per minute for C-seed1, and from 0.3 to 0.9 for GLR-seed3.

**Without bombs, the button let go** (same places and seeds):

| Agent | Ships lost per minute in stage 2: with bombs | without | on stage 1's way, without | Games that reach stage 2's boss: with | without | Reading by the plan |
| --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 4.2 | 5.3 (5.1 to 5.4) | 3.1 | 23 | 0 |  |
| C-seed1 40M | 2.5 | 3.1 (3.0 to 3.3) | 3.9 | 91 | 43 | Neither shown |
| C-seed1 60M | 2.3 | 3.2 (3.0 to 3.4) | 4.2 | 97 | 46 | Neither shown |
| C-seed1 80M | 2.0 | 2.6 (2.5 to 2.7) | 2.6 | 100 | 83 | Neither shown |
| GLR-seed3 start | 4.5 | 5.9 (5.7 to 6.0) | 3.6 | 18 | 0 |  |
| GLR-seed3 40M | 2.9 | 5.0 (4.6 to 5.5) | 1.2 | 65 | 13 | Stage 2 itself |
| GLR-seed3 60M | 2.5 | 4.6 (4.3 to 4.9) | 1.9 | 91 | 9 | Stage 2 itself |
| GLR-seed3 80M | 2.0 | 3.4 (3.2 to 3.6) | 3.8 | 95 | 42 | Neither shown |

- **At 60M, where the plan reads it:** for GLR-seed3, stage 2 costs 2.4 times (2.0 to 3.0) as many ships per minute as stage 1's way, both without bombs: "Stage 2 itself". For C-seed1 it costs 0.8 times (0.7 to 0.9), so "Neither shown".
- **At 80M** that is gone for GLR-seed3 too (0.9 times), mostly because its stage 1 way got worse without bombs.
- **Bombs matter in stage 2 for GLR-seed3** by the plan's mark (1.7 to 1.8 times as many ships lost without them), and less for C-seed1 (1.3 to 1.4 times).

## What this can't show

- **How they would play if they had learned without bombs.** An agent whose bomb button is dead plays a game it never trained on. It sees bombs in hand on 40 to 97% of the steps that don't go off when it presses, which it hardly met in training. So some of the loss without bombs may be confusion, not need.
- **A dodge from a well-learned route.** The balls follow the same pattern in every game, so ships that react to them end up in similar places. The measure of dodging says that the ship moves away from balls that are there, not that it would do so in a new pattern.
- **Why the corner.** It may be safer, or just where dodging ends up. No game was started with the ship elsewhere.
- **Training luck.** There are two runs. The ranges cover the luck of the games only.
- **Stage 2 in general.** All of its games start from 13 places of one level, so its ranges are somewhat too narrow.
- Missiles and the boss's own body count as neither balls nor dodges.

## Verdicts

No paper's claim was tested.

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| C_seed1_start_full_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| C_seed1_start_full_way_lost_per_min | 0.1696 | 1/min | 100 | [0.07706, 0.2776] at 0.95 |
| C_seed1_start_full_boss_lost_per_min | 2.935 | 1/min | 100 | [2.825, 3.068] at 0.95 |
| C_seed1_start_full_nobomb_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| C_seed1_start_full_nobomb_way_lost_per_min | 3.069 | 1/min | 100 | [2.786, 3.37] at 0.95 |
| C_seed1_start_full_nobomb_boss_lost_per_min | 3.061 | 1/min | 100 | [2.814, 3.285] at 0.95 |
| C_seed1_start_equal_two_lost_per_min | 4.217 | 1/min | 100 | [3.961, 4.524] at 0.95 |
| C_seed1_start_equal_two_boss_share | 0.23 | 1 | 100 | [0.15, 0.31] at 0.95 |
| C_seed1_start_equal_two_nobomb_lost_per_min | 5.368 | 1/min | 100 | [5.206, 5.524] at 0.95 |
| C_seed1_start_equal_two_nobomb_boss_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| C_seed1_40M_full_past_share | 0.74 | 1 | 100 | [0.65, 0.82] at 0.95 |
| C_seed1_40M_full_way_lost_per_min | 0.6626 | 1/min | 100 | [0.508, 0.8327] at 0.95 |
| C_seed1_40M_full_boss_lost_per_min | 0.7269 | 1/min | 100 | [0.6398, 0.8155] at 0.95 |
| C_seed1_40M_full_two_lost_per_min | 1.668 | 1/min | 100 | [1.529, 1.808] at 0.95 |
| C_seed1_40M_full_nobomb_past_share | 0.02 | 1 | 100 | [0, 0.05] at 0.95 |
| C_seed1_40M_full_nobomb_way_lost_per_min | 4.955 | 1/min | 100 | [4.518, 5.445] at 0.95 |
| C_seed1_40M_full_nobomb_boss_lost_per_min | 1.233 | 1/min | 100 | [1.012, 1.482] at 0.95 |
| C_seed1_40M_full_nobomb_two_lost_per_min | 5.629 | 1/min | 100 | [4.86, 6.687] at 0.95 |
| C_seed1_40M_equal_two_lost_per_min | 2.492 | 1/min | 100 | [2.424, 2.568] at 0.95 |
| C_seed1_40M_equal_two_boss_share | 0.91 | 1 | 100 | [0.85, 0.96] at 0.95 |
| C_seed1_40M_equal_two_nobomb_lost_per_min | 3.739 | 1/min | 100 | [3.537, 3.951] at 0.95 |
| C_seed1_40M_equal_two_nobomb_boss_share | 0.21 | 1 | 100 | [0.13, 0.29] at 0.95 |
| C_seed1_60M_full_past_share | 0.69 | 1 | 100 | [0.6, 0.78] at 0.95 |
| C_seed1_60M_full_way_lost_per_min | 1.248 | 1/min | 100 | [1.018, 1.464] at 0.95 |
| C_seed1_60M_full_boss_lost_per_min | 0.4745 | 1/min | 100 | [0.3898, 0.5712] at 0.95 |
| C_seed1_60M_full_two_lost_per_min | 1.744 | 1/min | 100 | [1.602, 1.897] at 0.95 |
| C_seed1_60M_full_nobomb_past_share | 0.01 | 1 | 100 | [0, 0.03] at 0.95 |
| C_seed1_60M_full_nobomb_way_lost_per_min | 3.452 | 1/min | 100 | [3.118, 3.819] at 0.95 |
| C_seed1_60M_full_nobomb_boss_lost_per_min | 1.285 | 1/min | 100 | [1.158, 1.422] at 0.95 |
| C_seed1_60M_full_nobomb_two_lost_per_min | 1.35 | 1/min | 100 | [1.35, 1.35] at 0.95 |
| C_seed1_60M_equal_two_lost_per_min | 2.256 | 1/min | 100 | [2.198, 2.317] at 0.95 |
| C_seed1_60M_equal_two_boss_share | 0.97 | 1 | 100 | [0.93, 1] at 0.95 |
| C_seed1_60M_equal_two_nobomb_lost_per_min | 3.768 | 1/min | 100 | [3.568, 3.981] at 0.95 |
| C_seed1_60M_equal_two_nobomb_boss_share | 0.19 | 1 | 100 | [0.11, 0.27] at 0.95 |
| C_seed1_80M_full_past_share | 0.81 | 1 | 100 | [0.73, 0.88] at 0.95 |
| C_seed1_80M_full_way_lost_per_min | 1.155 | 1/min | 100 | [0.9842, 1.34] at 0.95 |
| C_seed1_80M_full_boss_lost_per_min | 0.4425 | 1/min | 100 | [0.3675, 0.5332] at 0.95 |
| C_seed1_80M_full_two_lost_per_min | 1.574 | 1/min | 100 | [1.461, 1.686] at 0.95 |
| C_seed1_80M_full_nobomb_past_share | 0.01 | 1 | 100 | [0, 0.03] at 0.95 |
| C_seed1_80M_full_nobomb_way_lost_per_min | 2.57 | 1/min | 100 | [2.397, 2.752] at 0.95 |
| C_seed1_80M_full_nobomb_boss_lost_per_min | 1.907 | 1/min | 100 | [1.69, 2.131] at 0.95 |
| C_seed1_80M_full_nobomb_two_lost_per_min | 6.948 | 1/min | 100 | [6.948, 6.948] at 0.95 |
| C_seed1_80M_equal_two_lost_per_min | 1.966 | 1/min | 100 | [1.92, 2.016] at 0.95 |
| C_seed1_80M_equal_two_boss_share | 1 | 1 | 100 | [1, 1] at 0.95 |
| C_seed1_80M_equal_two_nobomb_lost_per_min | 3.657 | 1/min | 100 | [3.428, 3.902] at 0.95 |
| C_seed1_80M_equal_two_nobomb_boss_share | 0.26 | 1 | 100 | [0.18, 0.35] at 0.95 |
| GLR_seed3_start_full_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| GLR_seed3_start_full_way_lost_per_min | 0.3391 | 1/min | 100 | [0.2005, 0.4779] at 0.95 |
| GLR_seed3_start_full_boss_lost_per_min | 2.643 | 1/min | 100 | [2.53, 2.77] at 0.95 |
| GLR_seed3_start_full_nobomb_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| GLR_seed3_start_full_nobomb_way_lost_per_min | 3.761 | 1/min | 100 | [3.384, 4.158] at 0.95 |
| GLR_seed3_start_full_nobomb_boss_lost_per_min | 2.966 | 1/min | 100 | [2.689, 3.268] at 0.95 |
| GLR_seed3_start_equal_two_lost_per_min | 4.472 | 1/min | 100 | [4.193, 4.763] at 0.95 |
| GLR_seed3_start_equal_two_boss_share | 0.18 | 1 | 100 | [0.11, 0.26] at 0.95 |
| GLR_seed3_start_equal_two_nobomb_lost_per_min | 5.962 | 1/min | 100 | [5.677, 6.259] at 0.95 |
| GLR_seed3_start_equal_two_nobomb_boss_share | 0.01 | 1 | 100 | [0, 0.03] at 0.95 |
| GLR_seed3_40M_full_past_share | 0.83 | 1 | 100 | [0.75, 0.9002] at 0.95 |
| GLR_seed3_40M_full_way_lost_per_min | 0.339 | 1/min | 100 | [0.2155, 0.4777] at 0.95 |
| GLR_seed3_40M_full_boss_lost_per_min | 0.7564 | 1/min | 100 | [0.6792, 0.8403] at 0.95 |
| GLR_seed3_40M_full_two_lost_per_min | 2.257 | 1/min | 100 | [2.11, 2.424] at 0.95 |
| GLR_seed3_40M_full_nobomb_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| GLR_seed3_40M_full_nobomb_way_lost_per_min | 2.197 | 1/min | 100 | [1.981, 2.402] at 0.95 |
| GLR_seed3_40M_full_nobomb_boss_lost_per_min | 2.613 | 1/min | 100 | [2.364, 2.883] at 0.95 |
| GLR_seed3_40M_equal_two_lost_per_min | 2.88 | 1/min | 100 | [2.747, 3.024] at 0.95 |
| GLR_seed3_40M_equal_two_boss_share | 0.65 | 1 | 100 | [0.55, 0.74] at 0.95 |
| GLR_seed3_40M_equal_two_nobomb_lost_per_min | 5.741 | 1/min | 100 | [5.384, 6.097] at 0.95 |
| GLR_seed3_40M_equal_two_nobomb_boss_share | 0.03 | 1 | 100 | [0, 0.07] at 0.95 |
| GLR_seed3_60M_full_past_share | 0.8 | 1 | 100 | [0.72, 0.88] at 0.95 |
| GLR_seed3_60M_full_way_lost_per_min | 0.6937 | 1/min | 100 | [0.5241, 0.8634] at 0.95 |
| GLR_seed3_60M_full_boss_lost_per_min | 0.7036 | 1/min | 100 | [0.6363, 0.7757] at 0.95 |
| GLR_seed3_60M_full_two_lost_per_min | 1.8 | 1/min | 100 | [1.693, 1.923] at 0.95 |
| GLR_seed3_60M_full_nobomb_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| GLR_seed3_60M_full_nobomb_way_lost_per_min | 2.482 | 1/min | 100 | [2.154, 2.852] at 0.95 |
| GLR_seed3_60M_full_nobomb_boss_lost_per_min | 3.275 | 1/min | 100 | [3, 3.561] at 0.95 |
| GLR_seed3_60M_equal_two_lost_per_min | 2.494 | 1/min | 100 | [2.433, 2.563] at 0.95 |
| GLR_seed3_60M_equal_two_boss_share | 0.91 | 1 | 100 | [0.85, 0.96] at 0.95 |
| GLR_seed3_60M_equal_two_nobomb_lost_per_min | 4.767 | 1/min | 100 | [4.491, 5.057] at 0.95 |
| GLR_seed3_60M_equal_two_nobomb_boss_share | 0.06 | 1 | 100 | [0.02, 0.11] at 0.95 |
| GLR_seed3_80M_full_past_share | 0.82 | 1 | 100 | [0.74, 0.89] at 0.95 |
| GLR_seed3_80M_full_way_lost_per_min | 0.8783 | 1/min | 100 | [0.7092, 1.048] at 0.95 |
| GLR_seed3_80M_full_boss_lost_per_min | 0.624 | 1/min | 100 | [0.5574, 0.701] at 0.95 |
| GLR_seed3_80M_full_two_lost_per_min | 1.291 | 1/min | 100 | [1.204, 1.385] at 0.95 |
| GLR_seed3_80M_full_nobomb_past_share | 0 | 1 | 100 | [0, 0] at 0.95 |
| GLR_seed3_80M_full_nobomb_way_lost_per_min | 4.141 | 1/min | 100 | [3.718, 4.646] at 0.95 |
| GLR_seed3_80M_full_nobomb_boss_lost_per_min | 2.738 | 1/min | 100 | [2.416, 3.06] at 0.95 |
| GLR_seed3_80M_equal_two_lost_per_min | 1.962 | 1/min | 100 | [1.895, 2.038] at 0.95 |
| GLR_seed3_80M_equal_two_boss_share | 0.95 | 1 | 100 | [0.9, 0.99] at 0.95 |
| GLR_seed3_80M_equal_two_nobomb_lost_per_min | 4.753 | 1/min | 100 | [4.458, 5.073] at 0.95 |
| GLR_seed3_80M_equal_two_nobomb_boss_share | 0.08 | 1 | 100 | [0.03, 0.13] at 0.95 |
| C_seed1_start_place_square | 0.1833 | 1 | 100 | [0.1754, 0.1913] at 0.95 |
| C_seed1_start_place_square_each | 0.1833 | 1 | 100 | [0.1754, 0.1913] at 0.95 |
| C_seed1_start_place_each | 48.5 | px | 100 | [46.5, 49.5] at 0.95 |
| C_seed1_start_place_five | 0.1162 | 1 | 100 | [0.1099, 0.1234] at 0.95 |
| C_seed1_start_place_same | 48.5 | px | 100 | [46.5, 49.5] at 0.95 |
| C_seed1_start_place_other | 92.5 | px | 100 | [91.5, 94.5] at 0.95 |
| C_seed1_start_place_across | 45.52 | px | 100 | [44.36, 46.61] at 0.95 |
| C_seed1_start_place_line | 0.5873 | 1 | 100 | [0.573, 0.6023] at 0.95 |
| C_seed1_start_place_closer | 0.818 | 1 | 100 | [0.7657, 0.8768] at 0.95 |
| C_seed1_start_place_moved | 44.3 | px | 100 | [43.4, 45.12] at 0.95 |
| C_seed1_start_place_moved_free | 49.25 | px | 100 | [48.93, 49.56] at 0.95 |
| C_seed1_40M_place_square | 0.3986 | 1 | 100 | [0.3878, 0.4082] at 0.95 |
| C_seed1_40M_place_square_each | 0.3986 | 1 | 100 | [0.3878, 0.4082] at 0.95 |
| C_seed1_40M_place_each | 21.5 | px | 100 | [20.5, 23.5] at 0.95 |
| C_seed1_40M_place_five | 0.4124 | 1 | 100 | [0.4028, 0.421] at 0.95 |
| C_seed1_40M_place_same | 23.5 | px | 100 | [21.5, 24.5] at 0.95 |
| C_seed1_40M_place_other | 90.5 | px | 100 | [87.5, 92.5] at 0.95 |
| C_seed1_40M_place_across | 72.83 | px | 100 | [72.39, 73.26] at 0.95 |
| C_seed1_40M_place_line | 0.4258 | 1 | 100 | [0.4162, 0.435] at 0.95 |
| C_seed1_40M_place_closer | 0.3111 | 1 | 100 | [0.2835, 0.3393] at 0.95 |
| C_seed1_40M_place_moved | 37 | px | 100 | [36.44, 37.61] at 0.95 |
| C_seed1_40M_place_moved_free | 37.09 | px | 100 | [36.75, 37.41] at 0.95 |
| C_seed1_60M_place_square | 0.37 | 1 | 100 | [0.3584, 0.3804] at 0.95 |
| C_seed1_60M_place_square_each | 0.37 | 1 | 100 | [0.3587, 0.3804] at 0.95 |
| C_seed1_60M_place_each | 24.5 | px | 100 | [21.5, 28.5] at 0.95 |
| C_seed1_60M_place_five | 0.4692 | 1 | 100 | [0.4618, 0.476] at 0.95 |
| C_seed1_60M_place_same | 29.5 | px | 100 | [26.5, 33.5] at 0.95 |
| C_seed1_60M_place_other | 85.5 | px | 100 | [83.5, 87.5] at 0.95 |
| C_seed1_60M_place_across | 74.21 | px | 100 | [73.86, 74.56] at 0.95 |
| C_seed1_60M_place_line | 0.4089 | 1 | 100 | [0.4004, 0.4165] at 0.95 |
| C_seed1_60M_place_closer | 0.227 | 1 | 100 | [0.2003, 0.256] at 0.95 |
| C_seed1_60M_place_moved | 37.99 | px | 100 | [37.51, 38.48] at 0.95 |
| C_seed1_60M_place_moved_free | 37.13 | px | 100 | [36.79, 37.47] at 0.95 |
| C_seed1_60M_clean_place_square | 0.3945 | 1 | 32 | [0.3841, 0.4059] at 0.95 |
| C_seed1_60M_clean_place_square_each | 0.3945 | 1 | 32 | [0.3841, 0.4059] at 0.95 |
| C_seed1_60M_clean_place_each | 21.5 | px | 32 | [17.5, 29.52] at 0.95 |
| C_seed1_60M_clean_place_five | 0.4825 | 1 | 32 | [0.4738, 0.4914] at 0.95 |
| C_seed1_60M_clean_place_same | 26.5 | px | 32 | [21.5, 32.5] at 0.95 |
| C_seed1_60M_clean_place_other | 84.5 | px | 32 | [81.5, 86.5] at 0.95 |
| C_seed1_60M_clean_place_across | 74.1 | px | 32 | [73.66, 74.56] at 0.95 |
| C_seed1_60M_clean_place_line | 0.421 | 1 | 32 | [0.4118, 0.4291] at 0.95 |
| C_seed1_60M_clean_place_closer | 0.1642 | 1 | 32 | [0.1294, 0.1997] at 0.95 |
| C_seed1_60M_clean_place_moved | 38.06 | px | 32 | [37.34, 38.71] at 0.95 |
| C_seed1_60M_clean_place_moved_free | 37.01 | px | 32 | [36.46, 37.52] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_square | 0.3854 | 1 | 37 | [0.3755, 0.3955] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_square_each | 0.3854 | 1 | 37 | [0.3755, 0.3955] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_each | 25.5 | px | 37 | [20.5, 30.5] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_five | 0.4732 | 1 | 37 | [0.4641, 0.483] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_same | 28.5 | px | 37 | [24.5, 31.5] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_other | 82.5 | px | 37 | [79.5, 86.5] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_across | 73.79 | px | 37 | [73.29, 74.3] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_line | 0.4252 | 1 | 37 | [0.4158, 0.4336] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_closer | 0.2457 | 1 | 37 | [0.2136, 0.2787] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_moved | 37.28 | px | 37 | [36.58, 37.94] at 0.95 |
| C_seed1_60M_past_but_not_clean_place_moved_free | 36.72 | px | 37 | [36.16, 37.27] at 0.95 |
| C_seed1_60M_all_not_clean_place_square | 0.3565 | 1 | 68 | [0.3407, 0.3704] at 0.95 |
| C_seed1_60M_all_not_clean_place_square_each | 0.3565 | 1 | 68 | [0.3437, 0.3719] at 0.95 |
| C_seed1_60M_all_not_clean_place_each | 26.5 | px | 68 | [22.5, 31.5] at 0.95 |
| C_seed1_60M_all_not_clean_place_five | 0.4619 | 1 | 68 | [0.4523, 0.4709] at 0.95 |
| C_seed1_60M_all_not_clean_place_same | 32.5 | px | 68 | [28.5, 35.5] at 0.95 |
| C_seed1_60M_all_not_clean_place_other | 84.5 | px | 68 | [81.5, 86.5] at 0.95 |
| C_seed1_60M_all_not_clean_place_across | 74.27 | px | 68 | [73.81, 74.77] at 0.95 |
| C_seed1_60M_all_not_clean_place_line | 0.4022 | 1 | 68 | [0.3906, 0.4128] at 0.95 |
| C_seed1_60M_all_not_clean_place_closer | 0.2701 | 1 | 68 | [0.2364, 0.3076] at 0.95 |
| C_seed1_60M_all_not_clean_place_moved | 37.94 | px | 68 | [37.32, 38.67] at 0.95 |
| C_seed1_60M_all_not_clean_place_moved_free | 37.22 | px | 68 | [36.75, 37.73] at 0.95 |
| C_seed1_80M_place_square | 0.3702 | 1 | 100 | [0.36, 0.3786] at 0.95 |
| C_seed1_80M_place_square_each | 0.3702 | 1 | 100 | [0.36, 0.3786] at 0.95 |
| C_seed1_80M_place_each | 17.5 | px | 100 | [15.5, 18.5] at 0.95 |
| C_seed1_80M_place_five | 0.5084 | 1 | 100 | [0.5014, 0.5146] at 0.95 |
| C_seed1_80M_place_same | 19.5 | px | 100 | [18.5, 21.5] at 0.95 |
| C_seed1_80M_place_other | 98.5 | px | 100 | [96.5, 101.5] at 0.95 |
| C_seed1_80M_place_across | 74.59 | px | 100 | [74.18, 74.97] at 0.95 |
| C_seed1_80M_place_line | 0.4187 | 1 | 100 | [0.4109, 0.4256] at 0.95 |
| C_seed1_80M_place_closer | 0.3722 | 1 | 100 | [0.343, 0.4035] at 0.95 |
| C_seed1_80M_place_moved | 36.92 | px | 100 | [36.46, 37.44] at 0.95 |
| C_seed1_80M_place_moved_free | 37.51 | px | 100 | [37.15, 37.9] at 0.95 |
| GLR_seed3_start_place_square | 0.1824 | 1 | 100 | [0.1741, 0.1907] at 0.95 |
| GLR_seed3_start_place_square_each | 0.1824 | 1 | 100 | [0.1741, 0.1907] at 0.95 |
| GLR_seed3_start_place_each | 42.5 | px | 100 | [41.5, 43.5] at 0.95 |
| GLR_seed3_start_place_five | 0.1069 | 1 | 100 | [0.1014, 0.1132] at 0.95 |
| GLR_seed3_start_place_same | 42.5 | px | 100 | [41.5, 43.5] at 0.95 |
| GLR_seed3_start_place_other | 104.5 | px | 100 | [102.5, 106.5] at 0.95 |
| GLR_seed3_start_place_across | 52.34 | px | 100 | [51.53, 53.14] at 0.95 |
| GLR_seed3_start_place_line | 0.5082 | 1 | 100 | [0.4994, 0.5167] at 0.95 |
| GLR_seed3_start_place_closer | 0.8511 | 1 | 100 | [0.7886, 0.9185] at 0.95 |
| GLR_seed3_start_place_moved | 44.25 | px | 100 | [43.14, 45.27] at 0.95 |
| GLR_seed3_start_place_moved_free | 47.54 | px | 100 | [47, 48.09] at 0.95 |
| GLR_seed3_40M_place_square | 0.4171 | 1 | 100 | [0.405, 0.4282] at 0.95 |
| GLR_seed3_40M_place_square_each | 0.4171 | 1 | 100 | [0.405, 0.4282] at 0.95 |
| GLR_seed3_40M_place_each | 20.5 | px | 100 | [18.5, 22.5] at 0.95 |
| GLR_seed3_40M_place_five | 0.4069 | 1 | 100 | [0.3983, 0.4157] at 0.95 |
| GLR_seed3_40M_place_same | 23.5 | px | 100 | [21.5, 25.5] at 0.95 |
| GLR_seed3_40M_place_other | 103.5 | px | 100 | [100.5, 106.5] at 0.95 |
| GLR_seed3_40M_place_across | 77.22 | px | 100 | [76.7, 77.76] at 0.95 |
| GLR_seed3_40M_place_line | 0.3765 | 1 | 100 | [0.3698, 0.3833] at 0.95 |
| GLR_seed3_40M_place_closer | 0.2282 | 1 | 100 | [0.2029, 0.2553] at 0.95 |
| GLR_seed3_40M_place_moved | 32.87 | px | 100 | [32.27, 33.52] at 0.95 |
| GLR_seed3_40M_place_moved_free | 36.17 | px | 100 | [35.71, 36.72] at 0.95 |
| GLR_seed3_60M_place_square | 0.4151 | 1 | 100 | [0.4015, 0.4263] at 0.95 |
| GLR_seed3_60M_place_square_each | 0.4151 | 1 | 100 | [0.4015, 0.4263] at 0.95 |
| GLR_seed3_60M_place_each | 21.5 | px | 100 | [19.5, 24.5] at 0.95 |
| GLR_seed3_60M_place_five | 0.4298 | 1 | 100 | [0.4204, 0.4377] at 0.95 |
| GLR_seed3_60M_place_same | 30.5 | px | 100 | [27.5, 34.5] at 0.95 |
| GLR_seed3_60M_place_other | 101.5 | px | 100 | [99.5, 104.5] at 0.95 |
| GLR_seed3_60M_place_across | 76.74 | px | 100 | [76.28, 77.17] at 0.95 |
| GLR_seed3_60M_place_line | 0.3702 | 1 | 100 | [0.3638, 0.3765] at 0.95 |
| GLR_seed3_60M_place_closer | 0.253 | 1 | 100 | [0.2296, 0.2778] at 0.95 |
| GLR_seed3_60M_place_moved | 32.2 | px | 100 | [31.62, 32.81] at 0.95 |
| GLR_seed3_60M_place_moved_free | 35.82 | px | 100 | [35.37, 36.34] at 0.95 |
| GLR_seed3_80M_place_square | 0.3944 | 1 | 100 | [0.3817, 0.4056] at 0.95 |
| GLR_seed3_80M_place_square_each | 0.3944 | 1 | 100 | [0.3817, 0.4056] at 0.95 |
| GLR_seed3_80M_place_each | 24.5 | px | 100 | [21.5, 26.5] at 0.95 |
| GLR_seed3_80M_place_five | 0.4339 | 1 | 100 | [0.4251, 0.442] at 0.95 |
| GLR_seed3_80M_place_same | 25.5 | px | 100 | [23.5, 27.5] at 0.95 |
| GLR_seed3_80M_place_other | 102.5 | px | 100 | [100.5, 105.5] at 0.95 |
| GLR_seed3_80M_place_across | 75.8 | px | 100 | [75.34, 76.23] at 0.95 |
| GLR_seed3_80M_place_line | 0.3762 | 1 | 100 | [0.3705, 0.3817] at 0.95 |
| GLR_seed3_80M_place_closer | 0.2977 | 1 | 100 | [0.2735, 0.3231] at 0.95 |
| GLR_seed3_80M_place_moved | 31.98 | px | 100 | [31.48, 32.53] at 0.95 |
| GLR_seed3_80M_place_moved_free | 34.4 | px | 100 | [33.94, 34.9] at 0.95 |

## 1. Full games with bombs, and with the bomb actions left out

| Agent | Bombs | Past the boss | Past it with no ship lost and no bomb dropped | Ships lost per minute: before the boss | at the boss | in stage 2 | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | with | 0% (0 to 0) | 0% (0 to 0) | 0.2 (0.1 to 0.3) | 2.9 (2.8 to 3.1) | never there |  |
| C-seed1 start | bomb actions left out | 0% (0 to 0) | 0% (0 to 0) | 3.1 (2.8 to 3.4) | 3.1 (2.8 to 3.3) | never there |  |
| C-seed1 40M | with | 74% (65 to 82) | 6% (2 to 11) | 0.7 (0.5 to 0.8) | 0.7 (0.6 to 0.8) | 1.7 (1.5 to 1.8) |  |
| C-seed1 40M | bomb actions left out | 2% (0 to 5) | 1% (0 to 3) | 5.0 (4.5 to 5.4) | 1.2 (1.0 to 1.5) | 5.6 (4.9 to 6.7) | none |
| C-seed1 60M | with | 69% (60 to 78) | 32% (23 to 41) | 1.2 (1.0 to 1.5) | 0.5 (0.4 to 0.6) | 1.7 (1.6 to 1.9) |  |
| C-seed1 60M | bomb actions left out | 1% (0 to 3) | 0% (0 to 0) | 3.5 (3.1 to 3.8) | 1.3 (1.2 to 1.4) | 1.3 (1.3 to 1.3) | none |
| C-seed1 80M | with | 81% (73 to 88) | 31% (22 to 40) | 1.2 (1.0 to 1.3) | 0.4 (0.4 to 0.5) | 1.6 (1.5 to 1.7) |  |
| C-seed1 80M | bomb actions left out | 1% (0 to 3) | 1% (0 to 3) | 2.6 (2.4 to 2.8) | 1.9 (1.7 to 2.1) | 6.9 (6.9 to 6.9) | none |
| GLR-seed3 start | with | 0% (0 to 0) | 0% (0 to 0) | 0.3 (0.2 to 0.5) | 2.6 (2.5 to 2.8) | never there |  |
| GLR-seed3 start | bomb actions left out | 0% (0 to 0) | 0% (0 to 0) | 3.8 (3.4 to 4.2) | 3.0 (2.7 to 3.3) | never there |  |
| GLR-seed3 40M | with | 83% (75 to 90) | 0% (0 to 0) | 0.3 (0.2 to 0.5) | 0.8 (0.7 to 0.8) | 2.3 (2.1 to 2.4) |  |
| GLR-seed3 40M | bomb actions left out | 0% (0 to 0) | 0% (0 to 0) | 2.2 (2.0 to 2.4) | 2.6 (2.4 to 2.9) | never there | none |
| GLR-seed3 60M | with | 80% (72 to 88) | 0% (0 to 0) | 0.7 (0.5 to 0.9) | 0.7 (0.6 to 0.8) | 1.8 (1.7 to 1.9) |  |
| GLR-seed3 60M | bomb actions left out | 0% (0 to 0) | 0% (0 to 0) | 2.5 (2.2 to 2.9) | 3.3 (3.0 to 3.6) | never there | none |
| GLR-seed3 80M | with | 82% (74 to 89) | 1% (0 to 3) | 0.9 (0.7 to 1.0) | 0.6 (0.6 to 0.7) | 1.3 (1.2 to 1.4) |  |
| GLR-seed3 80M | bomb actions left out | 0% (0 to 0) | 0% (0 to 0) | 4.1 (3.7 to 4.6) | 2.7 (2.4 to 3.1) | never there | none |

## What the agents bring to the first boss and to stage 2 (full games with bombs)

| Agent | Games that reach stage 2 | Ships on arrival | Bombs on arrival | Bombs dropped | Games that come to the first boss with 0, 1, 2 or more bombs | Minutes seen: before the boss | at the boss | in stage 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 0 | - | - | 682 | 100, 0, 0 | 65 | 98 | 0 |
| C-seed1 40M | 74 | 1.4 | 0.1 | 700 | 100, 0, 0 | 65 | 206 | 64 |
| C-seed1 60M | 69 | 1.8 | 0.2 | 659 | 97, 3, 0 | 65 | 207 | 69 |
| C-seed1 80M | 81 | 1.6 | 0.2 | 688 | 99, 1, 0 | 65 | 212 | 83 |
| GLR-seed3 start | 0 | - | - | 678 | 100, 0, 0 | 65 | 105 | 0 |
| GLR-seed3 40M | 83 | 1.6 | 0.0 | 683 | 99, 1, 0 | 65 | 196 | 58 |
| GLR-seed3 60M | 80 | 1.4 | 0.1 | 692 | 100, 0, 0 | 65 | 202 | 63 |
| GLR-seed3 80M | 82 | 1.5 | 0.0 | 643 | 99, 1, 0 | 65 | 199 | 92 |

## 2. Where the ship sits during the boss fight

| Games | Number | Best 48 x 48 square holds | with a square per snapshot | Five commonest 16 x 16 squares hold | Two games' ships apart at the same second | two games of one snapshot | at unrelated seconds | Path? | Place? | Moves? | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 100 | 18% (18 to 19) | 18% (18 to 19) | 12% (11 to 12) | 48 px (46 to 50) | 48 px (46 to 50) | 92 px (92 to 94) | no | no | no | **Neither shown** |
| C-seed1 40M | 100 | 40% (39 to 41) | 40% (39 to 41) | 41% (40 to 42) | 24 px (22 to 24) | 22 px (20 to 24) | 90 px (88 to 92) | yes | no | yes | **Both** |
| C-seed1 60M | 100 | 37% (36 to 38) | 37% (36 to 38) | 47% (46 to 48) | 30 px (26 to 34) | 24 px (22 to 28) | 86 px (84 to 88) | no | no | yes | **Dodging** |
| C-seed1 60M, clean | 32 | 39% (38 to 41) | 39% (38 to 41) | 48% (47 to 49) | 26 px (22 to 32) | 22 px (18 to 30) | 84 px (82 to 86) | yes | no | yes | **Both** |
| C-seed1 60M, past but not clean | 37 | 39% (38 to 40) | 39% (38 to 40) | 47% (46 to 48) | 28 px (24 to 32) | 26 px (20 to 30) | 82 px (80 to 86) | no | no | yes | **Dodging** |
| C-seed1 60M, all not clean | 68 | 36% (34 to 37) | 36% (34 to 37) | 46% (45 to 47) | 32 px (28 to 36) | 26 px (22 to 32) | 84 px (82 to 86) | no | no | yes | **Dodging** |
| C-seed1 80M | 100 | 37% (36 to 38) | 37% (36 to 38) | 51% (50 to 51) | 20 px (18 to 22) | 18 px (16 to 18) | 98 px (96 to 102) | yes | no | yes | **Both** |
| GLR-seed3 start | 100 | 18% (17 to 19) | 18% (17 to 19) | 11% (10 to 11) | 42 px (42 to 44) | 42 px (42 to 44) | 104 px (102 to 106) | no | no | no | **Neither shown** |
| GLR-seed3 40M | 100 | 42% (40 to 43) | 42% (40 to 43) | 41% (40 to 42) | 24 px (22 to 26) | 20 px (18 to 22) | 104 px (100 to 106) | yes | no | yes | **Both** |
| GLR-seed3 60M | 100 | 42% (40 to 43) | 42% (40 to 43) | 43% (42 to 44) | 30 px (28 to 34) | 22 px (20 to 24) | 102 px (100 to 104) | yes | no | yes | **Both** |
| GLR-seed3 80M | 100 | 39% (38 to 41) | 39% (38 to 41) | 43% (43 to 44) | 26 px (24 to 28) | 24 px (22 to 26) | 102 px (100 to 106) | no | no | yes | **Dodging** |

## Does it move out of the way of balls?

| Games | Moments with a ball near | A ball came within 12 px | It would have, moving as without a ball | The first over the second | Moved in half a second, ball near | no ball near, same place | Moments that could be matched |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 7906 | 24% (22 to 26) | 29% (28 to 30) | 0.82 (0.77 to 0.88) | 44 px (43 to 45) | 49 px (49 to 50) | 100% (100 to 100) |
| C-seed1 40M | 30397 | 6% (5 to 7) | 19% (19 to 20) | 0.31 (0.28 to 0.34) | 37 px (36 to 38) | 37 px (37 to 37) | 100% (100 to 100) |
| C-seed1 60M | 33008 | 4% (4 to 5) | 19% (19 to 20) | 0.23 (0.20 to 0.26) | 38 px (38 to 38) | 37 px (37 to 37) | 100% (100 to 100) |
| C-seed1 60M, clean | 12991 | 3% (2 to 4) | 19% (18 to 19) | 0.16 (0.13 to 0.20) | 38 px (37 to 39) | 37 px (36 to 38) | 100% (100 to 100) |
| C-seed1 60M, past but not clean | 13734 | 5% (4 to 6) | 20% (19 to 20) | 0.25 (0.21 to 0.28) | 37 px (37 to 38) | 37 px (36 to 37) | 100% (100 to 100) |
| C-seed1 60M, all not clean | 20013 | 5% (5 to 6) | 20% (19 to 20) | 0.27 (0.24 to 0.31) | 38 px (37 to 39) | 37 px (37 to 38) | 100% (100 to 100) |
| C-seed1 80M | 32649 | 7% (7 to 8) | 20% (19 to 20) | 0.37 (0.34 to 0.40) | 37 px (36 to 37) | 38 px (37 to 38) | 100% (100 to 100) |
| GLR-seed3 start | 7719 | 21% (19 to 23) | 24% (23 to 26) | 0.85 (0.79 to 0.92) | 44 px (43 to 45) | 48 px (47 to 48) | 100% (100 to 100) |
| GLR-seed3 40M | 30008 | 5% (4 to 5) | 21% (21 to 22) | 0.23 (0.20 to 0.26) | 33 px (32 to 34) | 36 px (36 to 37) | 100% (100 to 100) |
| GLR-seed3 60M | 32146 | 5% (5 to 6) | 20% (20 to 20) | 0.25 (0.23 to 0.28) | 32 px (32 to 33) | 36 px (35 to 36) | 100% (100 to 100) |
| GLR-seed3 80M | 30883 | 6% (5 to 7) | 20% (19 to 20) | 0.30 (0.27 to 0.32) | 32 px (31 to 33) | 34 px (34 to 35) | 100% (100 to 100) |

## The ship and the boss

| Games | Middle of the best square (across, down) | Distance to the boss across | Time in line with the boss | Shots fired in line | Points per shot in line | out of line |
| --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | 88, 268 | 46 px (44 to 47) | 59% (57 to 60) | 59% (58 to 61) | 160 (150 to 170) | 111 (100 to 124) |
| C-seed1 40M | 192, 268 | 73 px (72 to 73) | 43% (42 to 44) | 43% (42 to 44) | 61 (55 to 67) | 49 (43 to 55) |
| C-seed1 60M | 192, 268 | 74 px (74 to 75) | 41% (40 to 42) | 40% (39 to 41) | 60 (56 to 65) | 36 (31 to 41) |
| C-seed1 60M, clean | 192, 268 | 74 px (74 to 75) | 42% (41 to 43) | 41% (40 to 43) | 53 (48 to 58) | 28 (22 to 34) |
| C-seed1 60M, past but not clean | 192, 268 | 74 px (73 to 74) | 43% (42 to 43) | 43% (41 to 44) | 61 (55 to 69) | 38 (31 to 45) |
| C-seed1 60M, all not clean | 192, 268 | 74 px (74 to 75) | 40% (39 to 41) | 39% (38 to 41) | 65 (59 to 72) | 40 (34 to 47) |
| C-seed1 80M | 192, 268 | 75 px (74 to 75) | 42% (41 to 43) | 41% (40 to 42) | 61 (58 to 65) | 37 (33 to 41) |
| GLR-seed3 start | 80, 268 | 52 px (52 to 53) | 51% (50 to 52) | 52% (51 to 53) | 146 (135 to 157) | 89 (79 to 101) |
| GLR-seed3 40M | 192, 268 | 77 px (77 to 78) | 38% (37 to 38) | 37% (36 to 38) | 56 (50 to 64) | 40 (35 to 45) |
| GLR-seed3 60M | 192, 268 | 77 px (76 to 77) | 37% (36 to 38) | 38% (37 to 39) | 54 (50 to 58) | 37 (34 to 39) |
| GLR-seed3 80M | 192, 268 | 76 px (75 to 76) | 38% (37 to 38) | 40% (39 to 41) | 74 (65 to 84) | 53 (47 to 59) |

## 3. Stage 2 from equal starts

| Agent | Bombs | Ships lost per minute in stage 2 | in stage 1 before the boss (full games) | in stage 2 before its boss | First ship lost after (median) | Lasts, or until stage 3 (mean) | Reaches stage 2's boss | Reaches stage 3 | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-seed1 start | with | 4.2 (4.0 to 4.5) | 0.2 (0.1 to 0.3) | 4.0 (3.7 to 4.4) | 8 s | 43 s (40 to 45) | 23% (15 to 31) | 0% (0 to 0) |  |
| C-seed1 start | bomb actions left out | 5.4 (5.2 to 5.5) | 3.1 (2.8 to 3.4) | 5.4 (5.2 to 5.5) | 5 s | 34 s (33 to 35) | 0% (0 to 0) | 0% (0 to 0) |  |
| C-seed1 40M | with | 2.5 (2.4 to 2.6) | 0.7 (0.5 to 0.8) | 1.7 (1.6 to 1.9) | 26 s | 72 s (70 to 74) | 91% (85 to 96) | 0% (0 to 0) |  |
| C-seed1 40M | bomb actions left out | 3.7 (3.5 to 4.0) | 5.0 (4.5 to 5.4) | 3.5 (3.3 to 3.8) | 10 s | 48 s (46 to 51) | 21% (13 to 29) | 0% (0 to 0) | none |
| C-seed1 60M | with | 2.3 (2.2 to 2.3) | 1.2 (1.0 to 1.5) | 1.3 (1.2 to 1.4) | 32 s | 80 s (78 to 82) | 97% (93 to 100) | 0% (0 to 0) |  |
| C-seed1 60M | bomb actions left out | 3.8 (3.6 to 4.0) | 3.5 (3.1 to 3.8) | 3.6 (3.3 to 3.9) | 11 s | 48 s (45 to 50) | 19% (11 to 27) | 0% (0 to 0) | none |
| C-seed1 80M | with | 2.0 (1.9 to 2.0) | 1.2 (1.0 to 1.3) | 1.0 (0.9 to 1.2) | 29 s | 92 s (89 to 94) | 100% (100 to 100) | 0% (0 to 0) |  |
| C-seed1 80M | bomb actions left out | 3.7 (3.4 to 3.9) | 2.6 (2.4 to 2.8) | 3.5 (3.2 to 3.8) | 8 s | 49 s (46 to 53) | 26% (18 to 35) | 0% (0 to 0) | none |
| GLR-seed3 start | with | 4.5 (4.2 to 4.8) | 0.3 (0.2 to 0.5) | 4.4 (4.0 to 4.7) | 7 s | 40 s (38 to 43) | 18% (11 to 26) | 0% (0 to 0) |  |
| GLR-seed3 start | bomb actions left out | 6.0 (5.7 to 6.3) | 3.8 (3.4 to 4.2) | 6.0 (5.7 to 6.3) | 5 s | 30 s (29 to 32) | 1% (0 to 3) | 0% (0 to 0) |  |
| GLR-seed3 40M | with | 2.9 (2.7 to 3.0) | 0.3 (0.2 to 0.5) | 2.4 (2.2 to 2.7) | 24 s | 63 s (60 to 66) | 65% (55 to 74) | 0% (0 to 0) |  |
| GLR-seed3 40M | bomb actions left out | 5.7 (5.4 to 6.1) | 2.2 (2.0 to 2.4) | 5.7 (5.4 to 6.1) | 5 s | 31 s (30 to 33) | 3% (0 to 7) | 0% (0 to 0) | none |
| GLR-seed3 60M | with | 2.5 (2.4 to 2.6) | 0.7 (0.5 to 0.9) | 1.7 (1.5 to 1.8) | 39 s | 72 s (70 to 74) | 91% (85 to 96) | 0% (0 to 0) |  |
| GLR-seed3 60M | bomb actions left out | 4.8 (4.5 to 5.1) | 2.5 (2.2 to 2.9) | 4.7 (4.4 to 5.0) | 7 s | 38 s (36 to 40) | 6% (2 to 11) | 0% (0 to 0) | none |
| GLR-seed3 80M | with | 2.0 (1.9 to 2.0) | 0.9 (0.7 to 1.0) | 1.1 (0.9 to 1.3) | 45 s | 91 s (88 to 95) | 95% (90 to 99) | 1% (0 to 3) |  |
| GLR-seed3 80M | bomb actions left out | 4.8 (4.5 to 5.1) | 4.1 (3.7 to 4.6) | 4.7 (4.4 to 5.1) | 7 s | 38 s (35 to 40) | 8% (3 to 13) | 0% (0 to 0) | none |

## Stage 2: what is compared ("left out": every action with the bomb button left out)

| Agent | Stage 2 over stage 1's way, left out | Stage 2 as it arrives over equal starts, with bombs | Left out over with bombs | Against the starting agent, with bombs | the same, left out | the same on stage 1's way, left out |
| --- | --- | --- | --- | --- | --- | --- |
| C-seed1 40M | 0.8 times (0.7 to 0.9): no difference that counts | 0.7 times (0.6 to 0.7): no difference that counts | 1.5 times (1.4 to 1.6): more | 0.6 times (0.5 to 0.6): fewer | 0.7 times (0.7 to 0.7): no difference that counts | 1.6 times (1.4 to 1.8): more |
| C-seed1 60M | 1.1 times (1.0 to 1.2): no difference that counts | 0.8 times (0.7 to 0.8): no difference that counts | 1.7 times (1.6 to 1.8): more | 0.5 times (0.5 to 0.6): fewer | 0.7 times (0.7 to 0.7): no difference that counts | 1.1 times (1.0 to 1.3): no difference that counts |
| C-seed1 80M | 1.4 times (1.3 to 1.6): no difference that counts | 0.8 times (0.7 to 0.9): no difference that counts | 1.9 times (1.7 to 2.0): more | 0.5 times (0.4 to 0.5): fewer | 0.7 times (0.6 to 0.7): no difference that counts | 0.8 times (0.7 to 0.9): no difference that counts |
| GLR-seed3 40M | 2.6 times (2.4 to 2.9): more | 0.8 times (0.7 to 0.9): no difference that counts | 2.0 times (1.8 to 2.2): more | 0.6 times (0.6 to 0.7): fewer | 1.0 times (0.9 to 1.0): no difference that counts | 0.6 times (0.5 to 0.7): fewer |
| GLR-seed3 60M | 1.9 times (1.7 to 2.2): more | 0.7 times (0.7 to 0.8): no difference that counts | 1.9 times (1.8 to 2.0): more | 0.6 times (0.5 to 0.6): fewer | 0.8 times (0.7 to 0.9): no difference that counts | 0.7 times (0.6 to 0.8): fewer |
| GLR-seed3 80M | 1.1 times (1.0 to 1.3): no difference that counts | 0.7 times (0.6 to 0.7): fewer | 2.4 times (2.3 to 2.6): more | 0.4 times (0.4 to 0.5): fewer | 0.8 times (0.7 to 0.9): no difference that counts | 1.1 times (0.9 to 1.3): no difference that counts |

## Checks

- checks.check_count (hand-worked, reference): ships lost and minutes of a written-out game fall in the right part of it, a bomb pressed, one taken by touching an enemy and one that goes with a ship are told apart; rates and their ranges; every reading of the plan comes out for numbers made for it; without bombs no bomb is ever drawn and the other actions keep their proportions; changed ships, bombs and power change nothing else in a savestate, and unequal starts are refused; 2000 draws
- checks.check_place (planted signal, hand-worked): a planted fixed path is found as one, a ship that stays put as one place, and one that wanders as neither; a path or a place of its own for each of four snapshots is found too; a planted dodger moves out of the way, and a wanderer, a path and a place that never look don't; the best square, the distance between paths and the closest ball by hand; 12 made-up fights of each kind
- in the run: 800 full games with bombs came out exactly as the long run stored them (steps, frames, points, ships and bombs lost at the boss, seconds there)
- in the run: in 1600 games without bombs none was pressed or dropped; touching an enemy took 3378 bombs, 0 of them while the ship had power
- in the run: game i of stage 2 began with the same memory for all 8 agents and both kinds, from 13 places, with 3 ships, 2 bombs and power 0; so did the full games (8)

## Deviations from the plan

- **Without bombs:** the plan says that the button does nothing. The code left out every action with the button and drew from the others, as the long run does. That also changes the moves (measurement 1, at its end). It touches every number of the games called "bomb actions left out" in measurement 1 and in the detailed tables, and the readings of measurements 1 and 3 that rest on them. Those readings were taken out here. results.json, which is as the run wrote it, still has them under `readings`: `bombs` and `stage 2` there are void.
- **80M was added** as the plan allows: its snapshots came before the games ended.
- **After the run:** the columns marked * and the kills were worked out from the same stored games, after the results were seen. The kills agree with the long run's own files, which say "outlasted" for all 469 wins.
- **The run was stopped once** for the long run's test games and went on 3 hours later with the same code. One worker of four played on while Zoey used the Mac.
- **The fair test without bombs** was asked for after the results, written into the plan before its games, and played on 1,600 games in 36 minutes. It isn't in results.json. Its numbers are in [analysis/let_go.json](analysis/let_go.json).
- **A hit counts as a close ball,** whatever the distance. The plan doesn't say so (measurement 2).

## Figures

- ![Where the ship was during the boss fight, darker for more time: C-seed1 start, C-seed1 40M, C-seed1 60M, C-seed1 80M, GLR-seed3 start, GLR-seed3 40M, GLR-seed3 60M, GLR-seed3 80M](figures/places.png)

## Reproduce

```sh
./run.sh
```

The numbers marked * and the fair test come from two scripts beside it, with the run's own venv:

```sh
python analysis/let_go.py play <folders>; python analysis/let_go.py report <folders>
python analysis/after_run.py GAMES_DIR SNAPSHOTS_DIR analysis/after_run.json
```

`GAMES_DIR` is `runs/<id>/games`; after_run.py also reads the fair test's games beside it, so it comes second, and stops if they aren't there. `SNAPSHOTS_DIR` must hold `snapshots/` AND the `start-<agent>.pt` files: it reads every `.pt` below it, so without the latter the starting agents drop out of its `snapshots` table without a message. let_go.py's docstring lists its folders. Its games were played by the version in commit 7d14d9cb; the version here gives the same report from them.

Expected wall clock: about 1.7 h for `run.sh`, 40 min for let_go.py.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- C-seed1 at 60M, bombs in hand when the boss came: clean games: 32 with 0; other games past the boss: 34 with 0, 3 with 1. Touching an enemy took a bomb in 0 of the clean fights.
- Games: 94 minutes with 4 processes.

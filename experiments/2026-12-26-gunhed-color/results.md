# gunhed-color - does the Gunbird color setup, unchanged but for one reward rule, learn a second shooter from scratch?: results

**At 40M frames the plan's reading is: learns, but doesn't get past the mini-boss. Both agents play clearly better than random play. Neither passed the first mini-boss in any of 100 test games, and both are still behind a ship that never moves and only shoots.**

Experiment `2026-12-26-gunhed-color`, two agents (seeds 1 and 2), trained on 2026-12-26 and 27 at research `a70fc787a9a3`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](analysis/games.csv), [training.json](analysis/training.json), [fights.json](analysis/fights.json) and [places.json](analysis/places.json).

## Reading at 40M frames

100 test games per agent, on the same 100 seeds. Ranges are 95%, for luck in the games alone.

| Player | At the mini-boss | Past it | At Area 1's boss | Return | Score | New ground | Ships lost a minute |
|---|---|---|---|---|---|---|---|
| Agent 1 | 6 | 0 | 0 | 48.3 (43.8 to 52.7) | 32,401 (27,443 to 37,612) | 4,753 (4,373 to 5,144) | 1.22 (1.18 to 1.27) |
| Agent 2 | 25 | 0 | 0 | 61.2 (56.2 to 65.8) | 47,888 (41,375 to 54,391) | 5,780 (5,371 to 6,180) | 1.18 (1.14 to 1.24) |
| Random play | 5 | 0 | 0 | 21.3 | 11,110 | 2,452 | 2.35 |
| Never moves, holds the shot ("the still ship") | 74 | 0 | 0 | 79.9 | 80,560 | 7,297 | 1.00 |

New ground is how many frames the stage scrolled onto places not reached before in that game. The last two players are the plan's, measured before the training.

- **Past the mini-boss: 0 and 0 of 100.** The mark was 10 in both agents. With 0 of 100, an agent's true share is most likely under 4%.
- **Learns: yes, both.** The mark was a mean return of 28 over the training games of about the last 2M frames. They have 47.9 (194 games) and 60.0 (170 games); random play has 21.3.
- **But the bar was low.** The still ship is ahead of both agents on return, score, new ground and ships lost. So nothing here shows that they play better than holding the shot would.
- **No hiding.** The agents spent 0.2% and 1.1% of their play at the mini-boss, and no game was cut off at 10 minutes.
- **Area 1's boss** was never reached.

### What the plan expected

- About 75% that both agents learn: **they did.**
- About 10% that both get past the mini-boss often enough: **neither got past it once.**
- That they get stuck at the mini-boss: **only partly right.** Most games end before it. It was reached in 6 and 25 of 100 games.
- That they might hide there: **no sign of it.**

## On the way: 10M, 20M and 40M

| Agent | Frames | At the mini-boss | Return | Score | New ground | Where ships are lost | Ships lost a minute | Bombs a game | Shot level |
|---|---|---|---|---|---|---|---|---|---|
| Agent 1 | 10M | 4 | 37.1 (33.1 to 41.4) | 15,884 (12,951 to 19,061) | 3,813 (3,490 to 4,137) | 2,924 | 1.52 (1.46 to 1.58) | 10.7 | 0.39 |
| Agent 1 | 20M | 1 | 30.3 (27.2 to 33.6) | 16,504 (13,459 to 20,208) | 3,271 (3,021 to 3,548) | 2,614 | 1.43 (1.38 to 1.49) | 10.0 | 0.27 |
| Agent 1 | 40M | 6 | 48.3 (43.8 to 52.7) | 32,401 (27,443 to 37,612) | 4,753 (4,373 to 5,144) | 3,751 | 1.22 (1.18 to 1.27) | 11.6 | 0.48 |
| Agent 2 | 10M | 1 | 25.2 (23.3 to 27.3) | 10,646 (9,327 to 12,443) | 2,876 (2,711 to 3,073) | 2,325 | 1.48 (1.43 to 1.53) | 9.1 | 0.07 |
| Agent 2 | 20M | 2 | 29.7 (26.9 to 32.8) | 10,249 (8,833 to 11,811) | 3,313 (3,071 to 3,572) | 2,604 | 1.47 (1.42 to 1.52) | 9.3 | 0.11 |
| Agent 2 | 40M | 25 | 61.2 (56.2 to 65.8) | 47,888 (41,375 to 54,391) | 5,780 (5,371 to 6,180) | 4,325 | 1.18 (1.14 to 1.24) | 13.6 | 0.74 |

- **Where ships are lost** is the mean place of a game's lost ships, on the same scale as new ground. The shot level goes from 0 to 6, before the mini-boss.
- **At 20M the pair went on,** because the agents' new ground (3,271 and 3,313) reached the stop's mark of 3,000.
- **Agent 1 fell back between 10M and 20M** (return 37.1 to 30.3).
- **Both improved strongly from 20M to 40M,** on return, score and new ground by more than luck in the games explains.

## Correction: the power-ups

Found on 27 December 2026, after the results. The count of power-ups that appeared in the test games was about twice too high. No mark, no other number here or on the live page and nothing in the training used it.

- **Where it stood:** in the notes on the test games, and on the live page as "Power-ups taken" (the graph's share and the table). This page didn't state it.
- **Why:** the reader took only the low byte of each item's place. One that crossed the picture's 255th pixel, or left below, began again as a new one.
- **How it was counted anew:** all 600 games were played again from their stored decisions and ended as stored. The old way of reading gives the old numbers exactly; the right way gives these (the script and the code behind these counts come with the later write-up on longer Gunhed training). This section is added by hand: a rerun of `analysis/reading.py` writes the page without it.

| Test games | Appeared: before | Appeared: now | Taken: before | Taken: now | Share taken: before | Share taken: now |
|---|---|---|---|---|---|---|
| Agent 1, 10M | 1,491 | 761 | 219 | 245 | 15% | 32% |
| Agent 1, 20M | 1,709 | 838 | 185 | 218 | 11% | 26% |
| Agent 1, 40M | 2,763 | 1,362 | 407 | 492 | 15% | 36% |
| Agent 2, 10M | 1,099 | 518 | 68 | 77 | 6% | 15% |
| Agent 2, 20M | 987 | 461 | 55 | 76 | 6% | 16% |
| Agent 2, 40M | 3,300 | 1,721 | 644 | 680 | 20% | 40% |

Counted: items for the shot that appeared before the first mini-boss. "Taken" stays rough: an item that goes while the ship is within 24 pixels counts.

## The learning curves

Means over the training games that ended in each stretch of 4M frames.

| Up to | Agent 1: return | Agent 1: score | Agent 1: new ground | Agent 1: ships lost a minute | Agent 1: critic | Agent 2: return | Agent 2: score | Agent 2: new ground | Agent 2: ships lost a minute | Agent 2: critic |
|---|---|---|---|---|---|---|---|---|---|---|
| 4M | 18.7 | 6,153 | 2,347 | 1.82 | 92.1% | 19.9 | 6,550 | 2,461 | 1.79 | 92.5% |
| 8M | 24.4 | 8,306 | 2,846 | 1.55 | 98.1% | 21.5 | 7,028 | 2,626 | 1.55 | 98.6% |
| 12M | 34.7 | 15,844 | 3,637 | 1.49 | 97.8% | 24.6 | 9,687 | 2,864 | 1.53 | 98.7% |
| 16M | 30.4 | 13,341 | 3,279 | 1.48 | 98.0% | 27.6 | 10,717 | 3,118 | 1.53 | 98.5% |
| 20M | 32.0 | 16,402 | 3,424 | 1.51 | 98.0% | 28.7 | 9,803 | 3,230 | 1.45 | 98.7% |
| 24M | 34.3 | 18,784 | 3,597 | 1.43 | 98.2% | 29.9 | 12,036 | 3,338 | 1.46 | 98.2% |
| 28M | 36.8 | 21,892 | 3,798 | 1.38 | 98.7% | 31.6 | 12,984 | 3,437 | 1.46 | 98.2% |
| 32M | 43.5 | 28,113 | 4,328 | 1.33 | 98.8% | 39.1 | 19,989 | 4,016 | 1.38 | 97.9% |
| 36M | 47.4 | 32,111 | 4,669 | 1.25 | 98.5% | 55.5 | 36,218 | 5,305 | 1.25 | 98.0% |
| 40M | 49.0 | 31,548 | 4,829 | 1.23 | 98.7% | 56.1 | 40,082 | 5,354 | 1.24 | 98.2% |

- **Critic** is the share of the returns that the agent's own estimate explains.
- **Both rose strongly until about 34M to 36M frames.** From there to 40M the change is within luck.

### The last 16M frames, and a longer run

The training return in steps of 2M frames. The ranges are 95% for luck in the games, taken from the spread of the agent's 100 test games at 40M.

| Up to | 26M | 28M | 30M | 32M | 34M | 36M | 38M | 40M |
|---|---|---|---|---|---|---|---|---|
| Agent 1 | 34.2 ± 2.9 | 39.7 ± 3.1 | 42.7 ± 3.1 | 44.3 ± 3.1 | 49.0 ± 3.4 | 45.4 ± 3.6 | 50.2 ± 3.4 | 47.9 ± 3.3 |
| Agent 2 | 31.0 ± 2.9 | 32.3 ± 3.0 | 37.6 ± 3.1 | 40.8 ± 3.2 | 51.7 ± 3.5 | 60.3 ± 4.0 | 52.6 ± 3.5 | 60.0 ± 3.7 |

- **What can be read:** both agents earn clearly more at the end than at 26M frames. Most of that gain came before 34M to 36M.
- **What can't:** whether they were still learning at the end. Between the last two stretches of 4M frames the return went from 47.4 to 49.0 and from 55.5 to 56.1. Each of these numbers can be off by up to 2.6 by luck. Agent 2's numbers in the table also swing by about 8 from one step to the next, more than luck in the games explains, so the agent itself goes up and down. A curve that has gone flat fits as well as one that still rises.
- **So these curves are no argument for a longer run, and none against it.** They don't say how much it would bring, or whether it would get past the mini-boss.

## How ships are lost at the mini-boss

Looked at after the results were known; no mark reads it. The 6 and 25 games that got there hold 6 and 33 fights. Each was played again from its stored decisions and ended as stored ([fights.py](analysis/fights.py)).

- **Every fight ends with a lost ship, usually very soon.** The median is 2.2 and 2.3 seconds. In 28 of 39 it took at most 2.6 seconds; the longest lasted 11.
- **Most are lost in the bottom right corner:** 6 of 6 and 27 of 33. The corner is about the last 64 pixels at the right and the last 60 at the bottom of the 256x240 picture; what counts is the ship's last place alive.
- **For Agent 1 that is a habit of the whole game, not an answer to the mini-boss.** It spends 80% of all its play in that corner, and loses 75% of its other ships there. Agent 2 spends 35% there and loses 27% of its other ships there, so for Agent 2 the corner is more common at the mini-boss than elsewhere.
- **Most were in the corner already as the fight began:** 4 of 6 and 22 of 33.
- **By eye only, from pictures of 28 of the fights:** the mini-boss hangs left of the corner, many of the shots pass beside it, some hit it, and its bullets come at the ship. No shot or bullet was counted.
- **No ship had a bomb left as the fight began,** in all 39. In all their play at 40M, a new ship's first bomb was gone after 1.4 and 1.4 seconds (median).
- **The 6 ships lost elsewhere** lasted 1.7, 2.1, 4.2, 8.8, 9.8 and 11.1 seconds. That is too few to say that the corner is the reason.

## A lead, seen after the fact: the critic's pull is long in Gunhed

**This wasn't in the plan and was found by looking at the finished runs. It is an idea to test, not a result.** Policy and critic share most of one network. The log has the length of each one's pull on all weights (its gradient), each side's own last layer included. The critic's part includes its weight of 0.5, the policy's the randomness bonus. Gunbird's runs are the two 4-frame agents of `2026-12-25-color-timing`, with the same settings, up to 40M frames.

| Up to | Gunhed, Agent 1: critic / policy | Gunhed, Agent 1: KL | Gunhed, Agent 1: entropy | Gunhed, Agent 2: critic / policy | Gunhed, Agent 2: KL | Gunhed, Agent 2: entropy | Gunbird, Agent 1: critic / policy | Gunbird, Agent 1: KL | Gunbird, Agent 1: entropy | Gunbird, Agent 2: critic / policy | Gunbird, Agent 2: KL | Gunbird, Agent 2: entropy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4M | 5.04 | 0.0020 | 2.53 | 4.45 | 0.0018 | 2.53 | 2.51 | 0.0022 | 2.45 | 4.01 | 0.0022 | 2.59 |
| 8M | 2.54 | 0.0019 | 2.52 | 1.91 | 0.0021 | 2.42 | 0.75 | 0.0032 | 2.20 | 0.75 | 0.0027 | 2.43 |
| 12M | 5.06 | 0.0022 | 2.46 | 2.27 | 0.0020 | 2.53 | 0.61 | 0.0040 | 2.23 | 0.63 | 0.0034 | 2.31 |
| 16M | 3.78 | 0.0018 | 2.56 | 2.23 | 0.0022 | 2.48 | 0.64 | 0.0053 | 2.15 | 0.53 | 0.0052 | 2.12 |
| 20M | 3.84 | 0.0017 | 2.55 | 2.08 | 0.0026 | 2.37 | 0.47 | 0.0069 | 1.99 | 0.42 | 0.0064 | 1.95 |
| 24M | 4.95 | 0.0018 | 2.56 | 3.76 | 0.0026 | 2.33 | 0.46 | 0.0080 | 1.90 | 0.48 | 0.0066 | 1.89 |
| 28M | 3.49 | 0.0017 | 2.50 | 3.39 | 0.0026 | 2.31 | 0.39 | 0.0084 | 1.80 | 0.39 | 0.0070 | 1.87 |
| 32M | 3.29 | 0.0021 | 2.32 | 3.79 | 0.0026 | 2.27 | 0.42 | 0.0089 | 1.80 | 0.35 | 0.0074 | 1.78 |
| 36M | 3.78 | 0.0021 | 2.33 | 3.52 | 0.0028 | 2.10 | 0.39 | 0.0096 | 1.76 | 0.36 | 0.0074 | 1.77 |
| 40M | 3.33 | 0.0021 | 2.32 | 3.79 | 0.0029 | 2.13 | 0.41 | 0.0097 | 1.70 | 0.31 | 0.0079 | 1.70 |

- **Critic / policy** is how many times as long the critic's pull is, a mean over each stretch of 4M frames. **KL** is how much an update changes the policy. **Entropy** is the randomness of move and shot; 2.89 is pure chance.
- **For it:** in the stretches from 4M frames on, the critic's pull is on average 1.91 to 5.06 times as long as the policy's in Gunhed, and 0.31 to 0.75 times in Gunbird. Single log rows vary more: from 8M on they go from 0.38 to 11.2 in Gunhed, and 7 of 156 are under 1. Gunhed's updates also change the policy less (KL 0.0017 to 0.0029 against 0.0027 to 0.0097), and at 40M its agents are still more random (entropy 2.32 and 2.13 against 1.70 and 1.70).
- **The likeliest reason is the size of the critic's errors.** They are about 5.5 times as large in Gunhed as in Gunbird (0.82 and 0.68 against 0.14 and 0.13, from 8M to 40M), and the critic's pull is about 5.5 times as long. The policy's side is scaled to a fixed size, the critic's isn't. So larger rewards alone can make this picture, also in Agent 2, whose ratio grew as its return grew.
- **Measured before the limit on the gradient.** Both parts share one limit of 0.5, which cut 98% and 96% of the update's steps in Gunhed and 99% and 100% in Gunbird. Under one limit, a long critic part leaves less room for the policy's part.
- **Measured before each update, with the old weights, on at most 512 decisions.** During the update the whole gradient is shorter: 2.0 and 1.5 on average in Gunhed, against 4.2 and 3.8 in this measurement (Gunbird: 1.3 and 1.3 against 1.8 and 1.7). So the ratio probably isn't as high through the update. Its split there isn't logged.
- **It doesn't stop learning:** both agents improved strongly from 20M to 40M frames. In Agent 2 the ratio even grew, from 2.1 (16M to 20M) to 3.8 (36M to 40M), while its training return rose from 29 to 56. That doesn't show that it costs nothing: slower learning would still rise.
- **What it can't show:** cause. It compares two games, not two settings, with two agents each. The optimizer (Adam) also rescales every step, so a longer gradient isn't simply a larger step.
- **A test** on Gunhed would compare today's setup with scaled returns, and with another weight for the critic. That needs a plan of its own.

## What this can't say

- **Two agents are a lead, not a finding.** The ranges cover luck in the test games, not luck in the training; the two agents differ clearly (new ground 4,753 and 5,780).
- Whether Gunhed is learned better or worse than Gunbird, or whether any setting is a good one.
- What more than 40M frames would bring.
- Whether the agents look at the game: playing without looking wasn't run. The plan keeps it for curves that stop near the still ship's 7,297 frames of new ground, and the agents' new ground is well below it. Whether the curves have stopped can't be told.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| past_mini_boss[agent 1, 10M] | 0 | games | 100 |  |
| reached_mini_boss[agent 1, 10M] | 4 | games | 100 |  |
| reached_area1_boss[agent 1, 10M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 10M] | 0 | games | 100 |  |
| test_return[agent 1, 10M] | 37.11 | reward of a game | 100 | [33.11, 41.41] at 0.95 |
| score[agent 1, 10M] | 1.588e+04 | points a game | 100 | [1.295e+04, 1.906e+04] at 0.95 |
| new_ground[agent 1, 10M] | 3813 | frames of scrolling a game | 100 | [3490, 4137] at 0.95 |
| lost_at[agent 1, 10M] | 2924 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 1, 10M] | 1.516 | lost ships a minute of play | 100 | [1.459, 1.578] at 0.95 |
| bombs[agent 1, 10M] | 10.68 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 1, 10M] | 0.3923 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 10M] | 0.0057 | share of the play | 100 |  |
| cut_off[agent 1, 10M] | 0 | games | 100 |  |
| past_mini_boss[agent 1, 20M] | 0 | games | 100 |  |
| reached_mini_boss[agent 1, 20M] | 1 | games | 100 |  |
| reached_area1_boss[agent 1, 20M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 20M] | 0 | games | 100 |  |
| test_return[agent 1, 20M] | 30.3 | reward of a game | 100 | [27.21, 33.64] at 0.95 |
| score[agent 1, 20M] | 1.65e+04 | points a game | 100 | [1.346e+04, 2.021e+04] at 0.95 |
| new_ground[agent 1, 20M] | 3271 | frames of scrolling a game | 100 | [3021, 3548] at 0.95 |
| lost_at[agent 1, 20M] | 2614 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 1, 20M] | 1.432 | lost ships a minute of play | 100 | [1.382, 1.486] at 0.95 |
| bombs[agent 1, 20M] | 9.96 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 1, 20M] | 0.2739 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 20M] | 0.0004 | share of the play | 100 |  |
| cut_off[agent 1, 20M] | 0 | games | 100 |  |
| past_mini_boss[agent 1, 40M] | 0 | games | 100 |  |
| reached_mini_boss[agent 1, 40M] | 6 | games | 100 |  |
| reached_area1_boss[agent 1, 40M] | 0 | games | 100 |  |
| past_area1_boss[agent 1, 40M] | 0 | games | 100 |  |
| test_return[agent 1, 40M] | 48.3 | reward of a game | 100 | [43.83, 52.74] at 0.95 |
| score[agent 1, 40M] | 3.24e+04 | points a game | 100 | [2.744e+04, 3.761e+04] at 0.95 |
| new_ground[agent 1, 40M] | 4753 | frames of scrolling a game | 100 | [4373, 5144] at 0.95 |
| lost_at[agent 1, 40M] | 3751 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 1, 40M] | 1.219 | lost ships a minute of play | 100 | [1.176, 1.27] at 0.95 |
| bombs[agent 1, 40M] | 11.62 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 1, 40M] | 0.4807 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 1, 40M] | 0.0016 | share of the play | 100 |  |
| cut_off[agent 1, 40M] | 0 | games | 100 |  |
| past_mini_boss[agent 2, 10M] | 0 | games | 100 |  |
| reached_mini_boss[agent 2, 10M] | 1 | games | 100 |  |
| reached_area1_boss[agent 2, 10M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 10M] | 0 | games | 100 |  |
| test_return[agent 2, 10M] | 25.22 | reward of a game | 100 | [23.29, 27.31] at 0.95 |
| score[agent 2, 10M] | 1.065e+04 | points a game | 100 | [9327, 1.244e+04] at 0.95 |
| new_ground[agent 2, 10M] | 2876 | frames of scrolling a game | 100 | [2711, 3073] at 0.95 |
| lost_at[agent 2, 10M] | 2325 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 2, 10M] | 1.48 | lost ships a minute of play | 100 | [1.433, 1.528] at 0.95 |
| bombs[agent 2, 10M] | 9.14 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 2, 10M] | 0.0694 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 10M] | 0.0004 | share of the play | 100 |  |
| cut_off[agent 2, 10M] | 0 | games | 100 |  |
| past_mini_boss[agent 2, 20M] | 0 | games | 100 |  |
| reached_mini_boss[agent 2, 20M] | 2 | games | 100 |  |
| reached_area1_boss[agent 2, 20M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 20M] | 0 | games | 100 |  |
| test_return[agent 2, 20M] | 29.68 | reward of a game | 100 | [26.94, 32.76] at 0.95 |
| score[agent 2, 20M] | 1.025e+04 | points a game | 100 | [8833, 1.181e+04] at 0.95 |
| new_ground[agent 2, 20M] | 3313 | frames of scrolling a game | 100 | [3071, 3572] at 0.95 |
| lost_at[agent 2, 20M] | 2604 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 2, 20M] | 1.472 | lost ships a minute of play | 100 | [1.422, 1.523] at 0.95 |
| bombs[agent 2, 20M] | 9.34 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 2, 20M] | 0.1113 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 20M] | 0.0028 | share of the play | 100 |  |
| cut_off[agent 2, 20M] | 0 | games | 100 |  |
| past_mini_boss[agent 2, 40M] | 0 | games | 100 |  |
| reached_mini_boss[agent 2, 40M] | 25 | games | 100 |  |
| reached_area1_boss[agent 2, 40M] | 0 | games | 100 |  |
| past_area1_boss[agent 2, 40M] | 0 | games | 100 |  |
| test_return[agent 2, 40M] | 61.19 | reward of a game | 100 | [56.18, 65.78] at 0.95 |
| score[agent 2, 40M] | 4.789e+04 | points a game | 100 | [4.138e+04, 5.439e+04] at 0.95 |
| new_ground[agent 2, 40M] | 5780 | frames of scrolling a game | 100 | [5371, 6180] at 0.95 |
| lost_at[agent 2, 40M] | 4325 | mean place of a game's lost ships, frames of new ground | 100 |  |
| ships_per_min[agent 2, 40M] | 1.183 | lost ships a minute of play | 100 | [1.135, 1.237] at 0.95 |
| bombs[agent 2, 40M] | 13.62 | a game | 100 |  |
| shot_level_before_the_mini_boss[agent 2, 40M] | 0.7382 | 0 to 6 | 100 |  |
| play_at_mini_boss[agent 2, 40M] | 0.0106 | share of the play | 100 |  |
| cut_off[agent 2, 40M] | 0 | games | 100 |  |
| training_return_last_2M[agent 1] | 47.9 | reward of a training game | 194 |  |
| training_return_last_2M[agent 2] | 59.98 | reward of a training game | 170 |  |
| fights_at_mini_boss[agent 1, 40M] | 6 | fights | 6 |  |
| fight_seconds_median[agent 1, 40M] | 2.195 | s until the ship is lost | 6 |  |
| fights_at_mini_boss[agent 2, 40M] | 33 | fights | 33 |  |
| fight_seconds_median[agent 2, 40M] | 2.27 | s until the ship is lost | 33 |  |
| gunbird_reward_differences | 0 | values | 1040 |  |
| pay_on_covered_ground | 0 | steps | 47830 |  |

## Checks

- checks.check_arms (reference, planted fault): the same buttons through both arms give the same memory, pictures, pay and counts after every 4 frames of whole made-up games; another button in one arm is noticed; the trainer's stack holds the pictures of now and 2, 4 and 6 frames ago, oldest first, and a game's first picture fills it; a last ship lost inside 4 frames still gets all 4 played and counted, in both arms; 24 games and 2436 comparisons without a difference; 183 stacks picture by picture; 29 of 40 games lost inside 4 frames
- checks.check_blind (reference, planted fault): the shuffled one chooses every button as often as the agent did; the displaced one plays stretches of the agent's other games in their order, never of the same one; and in a made-up test that only looking can solve, an agent that looks gets more than 500 further than both versions of itself, and one that only has habits doesn't; new ground with and without looking: 6212 and [169, 156] for the one that looks, 160 and [156, 171] for the one that doesn't
- checks.check_control (reference, planted fault): whole random games and a short training of both frame rates, by this code and by theirs: the same pictures, pay, counts, losses and weights, bit for bit; 8 games and 24 iterations without a difference
- checks.check_course (hand-worked): the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end; 15 values, 10 refusals and 6 line-ups
- checks.check_games (hand-worked): ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point; the sums, 3 snapshots in order, and without looking only when asked for, 2 videos, the places of 3 lost ships
- checks.check_ground (reference, hand-worked, planted fault): whole games of the made-up game that sets ships back: the pay of every step is what the rule gives for the stored game, nothing is paid on covered ground, a stop never pays more than its best try scored, nor over 100 steps; a ship lost while the stage moves, half-way in the mini-boss, at its end and after it; a better try is paid for what it adds; a ship that comes back in place goes on; a rule without the furthest point is noticed; 6 made-up cases, 3476 steps of whole games, 1636 of them on covered ground, 44 stops
- checks.check_learner (reference, planted fault): a minibatch in two halves has the gradient of one piece, and halves normalised by themselves don't; a saved and loaded run goes on bit for bit in both arms; the learning rate and the bonus are the plan's at every iteration, and a change of course begins at its frame; what is only measured changes nothing; the arms' settings are equal per frame of play; on cpu: a minibatch in two halves has the gradient of one piece within 5e-07 of its length; a loaded run goes on as the one that stayed: bit for bit, bit for bit, bit for bit, bit for bit; a change of course begins at its frame; measuring the entropy's and the gradient's parts left the weights as they were, bit for bit
- checks.check_meters (hand-worked): presses, bombs, power-ups and lost ships of a made-up game as counted by hand, by part and by stage; a bomb without its button isn't a bomb used, a new ship's stock isn't a bomb found; the reward pays every clear 10, also after a boss that wasn't killed, and distance and scoring after it; a game of 12 units and one of 58
- checks.check_reading (hand-worked, planted fault): the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; the return of the training games before a snapshot; hiding, in the test games and in training; a pair is read only at the end, once both agents' games are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand; 40 cases of the marks, a stop on its way, a made-up trace
- checks.check_tail (reference): the last rows, and a log cut back to an iteration, against reading the whole file, at every block size, with a torn last line, empty and missing files, rows longer than a block, several rows an iteration and headers without one; a cut log goes on without a gap or a repeat; 1202 cases
- checks.check_truth (reference, hand-worked): the returns against the sum written out; made-up games cut into rollouts anywhere give the score computed on whole games, and that of their steps on covered ground apart; a perfect critic scores 1, one off by a constant scores 1 with that bias, one that says the mean scores 0; an unfinished game counts for nothing; the learner hands over its own rollouts; 35 games in 15 rollouts
- **On real games** (`--stage look`, before the training): 0 differences to `power-habit`'s pay in stored Gunbird games, and 0 steps paid on covered ground in Gunhed. It ran at research `b77f2aed`, one commit before the training's; the two differ in an import of the smoke test only.
- **games.csv against the games' own summaries:** `analysis/reading.py` stops if the counts or the ships lost a minute differ.

## Deviations from the plan

- **Two lines of plan.md changed after the approval,** neither read by a mark: the place of the lost ships joined the graph of new ground, and the PC was noted to have the game's file.
- **Three parts of this page aren't in the plan** and were added after the results: the fights at the mini-boss with the time spent in the corner, the return in steps of 2M frames, and the critic's pull with Gunbird's logs beside it.
- **results.json is marked exploratory,** since the training isn't repeated (plan.md, "Tolerances"). `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.

## Figures

- none

## Reproduce

```sh
python3 experiments/2026-12-26-gunhed-color/analysis/reading.py
```

That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated. The checks on real games are `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, 3 to 5 minutes on the Mac, with the plan's tolerances: `gunbird_reward_differences` 0 and `pay_on_covered_ground` 0.

## Notes

- **Time:** 3.1 hours of training for the pair; the PC smoke and the speed test took about 12 minutes before it. The plan expected 3.1 hours. No downloads for the training or the test games.
- **Worth trying next,** each with a plan of its own: scaled returns and the critic's weight, as above; and what keeps Agent 1 in the corner. A longer run would answer whether the agents go on learning, which these curves leave open.

# The delay after a bomb, and the waits with it

Added after the review, from stored games. Written by `bomb_delay.py`. A step is 4 frames, 1/15 s. **These waits and shares replace the `usable` and `wait` columns in results.md,** which take the shortest gap ever seen, 26 steps, as the delay of every bomb.

## The delay

After every bomb in the stored games that left another one, I tapped the button every other frame and pressed nothing else until the next bomb came. That took **25.2 to 36.8 steps**, median 31.8, 5% to 95%: 27.2 to 34.8 (466 bombs; 12 more where the ship was lost first count with the player's usual delay).

## The waits

In steps, with each bomb's own delay: median, 90%. `a ship's first bomb` has no delay before it. `by chance`: from random moments to the player's next fresh press. The agents' presses follow each other, so this is a rough comparison.

| Player | Ready, of all steps | All waits | by chance | after its own bomb | a ship's first bomb | Kept a second or more | Ready and not dropped |
|---|---|---|---|---|---|---|---|
| C-seed1 | 6% | 2, 6 | 2, 5 | 1, 4 (83) | 3, 7 (82) | 0% | 10 |
| LR-seed1 | 7% | 2, 7 | 2, 6 | 2, 4 (86) | 3, 7 (84) | 0% | 6 |
| later+pull-pair1 | 5% | 3, 7 | 2, 6 | 2, 5 (90) | 3, 8 (85) | 0% | 3 |
| later+pull-pair2 | 6% | 2, 7 | 2, 7 | 2, 4 (87) | 3, 8 (88) | 0% | 5 |
| later-pair1 | 5% | 2, 7 | 2, 6 | 2, 4 (91) | 3, 8 (79) | 0% | 6 |
| Zoey | 99% | 20, 106 | 531, 1318 | 114, 114 (1) | 20, 30 (11) | 58% | 42 |

5 bombs came before the tapping says they could; they count as a wait of 0.

## The same stretch for everyone

Zoey's games are the whole of stage 1, the agents' start near the boss. Here only the steps with the boss there count. The agents have fewer bombs when it comes, so it still isn't quite the same.

| Player | Steps | Bombs when the boss comes, mean | A bomb ready |
|---|---|---|---|
| C-seed1 | 10674 | 2.2 | 6% |
| LR-seed1 | 11093 | 2.2 | 7% |
| later+pull-pair1 | 14301 | 2.2 | 5% |
| later+pull-pair2 | 12028 | 2.2 | 6% |
| later-pair1 | 16378 | 2.2 | 5% |
| Zoey | 18814 | 2.8 | 99% |

## The direction of the icons' effect

From results.json, by the plan's rule. results.md prints a direction only for a link, and no agent has one. A ratio of 1.25 or 0.8 would matter; these are far from it.

| Agent | 3 shown | 0 shown | Ratio | Direction |
|---|---|---|---|---|
| C-seed1 | 55.5% | 51.4% | 0.93 (0.90 to 0.95) | more sparing with fewer bombs |
| LR-seed1 | 57.0% | 54.7% | 0.96 (0.94 to 0.98) | more sparing with fewer bombs |
| later+pull-pair1 | 49.2% | 49.6% | 1.01 (0.99 to 1.02) | mixed |
| later+pull-pair2 | 51.2% | 51.1% | 1.00 (0.98 to 1.03) | mixed |
| later-pair1 | 50.3% | 50.9% | 1.01 (0.99 to 1.03) | mixed |

## Check

A made-up player in a game whose delay varies from 26 to 34 steps: all 720 waits come back exactly.

The commit and the inputs' SHA-256 are in bomb-delay.json.

---
id: 2026-12-23-sees-bombs
title: sees-bombs - do the Gunbird agents see how many bombs are left, and does it change when they drop one
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 60
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-23
---

# sees-bombs - do the Gunbird agents see how many bombs are left, and does it change when they drop one

The game shows the bombs left as icons in the bottom left corner. The network sees only the picture. If the icons don't change what it does, either they are lost on the way (picture, encoder) or training never gave a reason to use them.

## Hypothesis

No link: changing the icons changes the bomb action's chance by less than a quarter. With 0 bombs the button does nothing and costs nothing, and the reward pays nothing for bombs kept, so little in training teaches the count. Finding no link is the strong result, so the design has to be able to find one.

## Premises

- P1: What a linear read-out finds in a network must be compared with an untrained one, because random layers already keep much of the input [[alain2017probes#C1]]
- P2: Features of agents trained with PPO can hold less readable game state than random ones [[anand2019unsupervised#C13]]
- P3: The reward pays nothing for bombs, held or dropped (prior: read in the training code of 2026-12-22-boss-practice)
- P4: A gradient near 0 doesn't show that an input is unused, since units can be saturated (prior: common knowledge)

## Success criteria

No claim of the knowledge base is tested. The rules below were fixed before any network output was looked at. Only the drawing had been tried: setting the bomb count in memory and running one agent step changed 39 to 124 of the picture's 17,920 pixels, all in the icons' box, in 9 of 9 states.

**The smallest effect that matters** is a factor of 1.25 in the bomb action's chance (0.223 in log-odds), and 0.1 of the value's standard deviation over the states. Intervals are 95%, from 10,000 resamples of whole groups (a group: one recorded win with every agent game that started from it).

For each agent, over all states and for each count b of 0, 1, 2 against 3:
- `ratio[b]`: mean chance at b over mean chance at 3.
- `size[b]`: mean absolute change of the log-odds. It also finds changes that cancel between states.

| Outcome | When |
|---|---|
| **can't tell** | the positive control fails: moving the ship doesn't give a `size` whose interval is above 0.223 |
| **no link** | the control passes, and for every b the interval of `ratio` is inside 0.8 to 1.25 and that of `size` below 0.223 |
| **link** | the control passes, and for some b the interval of `ratio` is outside 0.8 to 1.25, or that of `size` above 0.223 |
| **unclear** | anything else |

A link gets its direction: more sparing with fewer bombs if the interval of `ratio[0]` is below 1, less sparing if above 1, else mixed. It counts as being about the icons only if `size[0]` is above that of the same-size control (interval of the paired difference above 0). The value is judged the same way with 0.1 standard deviations. The way and the boss, with and without danger, are reported apart with 99% intervals; one of them outside the limits is named beside a "no link".

**Where it is lost.** Bombs read out linearly, 4 classes, chance 25%: "still there" if the interval of the accuracy is above 50%, "lost" if below 35%, else "partly".

| Picture | 256 features | Effect | Reading |
|---|---|---|---|
| lost | | | the input picture |
| there | lost | none | the encoder |
| there | there | none | training or reward |
| there | there | link | it sees and uses them |
| other combinations | | | said to be unclear |

## Method

**What was approved:** the outline of the four looks, given in chat on 2026-12-23 (this Mac, no training). Zoey hadn't seen the text of this plan, so its limits, controls and numbers are the experimenter's.

- **Agents:** `C-seed1`, `LR-seed1` (before the boss practice), `later+pull-pair1`, `later+pull-pair2`, `later-pair1` (after it), and `untrained-2`, a network with random weights. No training.
- **States:** at least 300, from stage 1. From the 13 recorded wins, every 2 s on the way and every 4 s at the boss; from the five agents' recorded boss games, two each at random (seed 0). Not used: within 4 s after a bomb, or while no ship is in play.
- **Danger:** the ship is hit within 1.5 s if no button is held.
- **Look 1, change it and see.** The game runs on from each state for five agent steps with the recorded buttons, without the bomb. Each of the last four steps is run again from the same moment with the count set in memory to 0, 1, 2 and 3, and drawn by the game. The network gets those four pictures as in training (160x112, grey, no sticky buttons). The change must stay inside the icons' box, or the state is dropped and counted.
  - Positive controls, same code: the ship set 24 pixels toward the middle in memory; and a bullet painted in, coming at the ship.
  - Same-size controls: the three icons painted into the bottom right corner; and the pictures one step earlier.
  - The truth, by playing on for 1.5 s from the states in danger: how often the ship is hit with the bomb pressed at 0 and at 3 bombs, and with nothing pressed.
- **Look 2, is it still there.** Ridge classifiers on the pictures with the count set (balanced, so chance is exact) read the bombs, and the ships in the same way (1 to 3, chance 33%), from the input, each of the three encoder stages and the 256 features. Five folds by group; the penalty is chosen inside the fit games.
- **Look 3, saliency.** The gradient of the bomb action's log-odds and of the value on the input, absolute, summed over the four pictures. The share in the icons' box against every other box of that size, for the trained agents and the untrained one. Maps of 6 moments: the way and the boss, calm and in danger, plus one with 0 bombs and one with 1 ship.
- **Look 4:** the network's picture beside the game's at 6x.
- **Checks:** the count set to what it was changes no pixel; a planted link of known size is found and a network blind to the box gets "no link"; the gradient agrees with finite differences; the intervals and the read-out on made-up data. The smoke runs every look on made-up pictures, without the game.

## Budget

No GPU and nothing downloaded: the packages are in the local cache and the harness is already built. About 5 minutes of drawing, 10 for the networks and read-outs, 5 for the smoke and checks, and as much again for a reproduction, with a margin. At most 4 processes. The game's files and the agents stay outside the repo; `run.sh` takes their folders as arguments.

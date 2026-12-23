# How often the bomb is pressed as training goes on

Not in the plan: added after the first full run. Written by `bomb_over_training.py` from stored games, networks and logs, with no new play. A coin flip is 50%. A run's own games are played, so they hold the button's sticky repeats.

## At the start: after imitating Zoey, before any reward training

| Rests on | Presses |
|---|---|
| `stack-kick-seed1`: 1 run, 1 recorded game | 1.1% |
| `lstm-kick-seed3`: 1 run, its network watching 13 of Zoey's games, 800 steps each; between games 0.1% to 0.3% | 0.2% |
| Zoey in the same 13 stretches | 0.1% |

## During training

The pull toward the imitating network fades until 2.5M steps.

| Steps | `stack-kick-seed1`, 1 game each | `lstm-kick-seed3`, 1 game each | `lstm-kick-seed3` watching 13 games: mean (between games) |
|---|---|---|---|
| 1M | 2.1% |  |  |
| 2M | 3.0% | 2.4% | 1.6% (1.4% to 1.9%) |
| 3M | 34% | 20% | 31% (29% to 33%) |
| 4M |  | 43% | 62% (60% to 63%) |
| 5M |  | 50% | 54% (53% to 55%) |
| 6M |  | 48% | 44% (41% to 45%) |
| 8M | 55% | 50% | 49% (48% to 51%) |
| 10M | 47% | 48% | 53% (51% to 54%) |
| 15M |  | 50% | 47% (45% to 49%) |
| 20M |  | 52% | 51% (49% to 54%) |
| 25M |  | 49% | 52% (51% to 53%) |

## At the end

| Rests on | Presses |
|---|---|
| 10M steps, began with imitation: 6 runs, 1 game each | 43% to 49% |
| 10M steps, began from nothing: 6 runs, 1 game each | 47% to 54% |
| The boss practice, 20M to 22M steps: 6 runs, every action of the training | 47% to 53% (fifths of a run) |

In 2026-12-15-gunbird-gamma (18 runs that began with imitation, 100 games each) a new ship dropped its first bomb 5.7 steps after it could be steered at 10M steps (runs: 4.8 to 7.2) and 5.6 at 20M (4.7 to 6.6).

The code's last commit and the inputs' SHA-256 are in bomb-over-training.json, added after the numbers, without computing them again. No made-up check covers this script.

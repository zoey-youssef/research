# sees-bombs - do the Gunbird agents see how many bombs are left, and does it change when they drop one: results

**In plain words, with the pictures: [summary.md](summary.md).**

Experiment `2026-12-23-sees-bombs`, run on 2026-12-23 at research `2d186af93328` (code id `inputs.src` `b5d39d8650d7`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| chance[C-seed1] | 0.5554 | 1 | 944 | [0.5467, 0.5642] at 0.95 |
| ratio[C-seed1,0] | 0.9252 | 1 | 944 | [0.9042, 0.9481] at 0.95 |
| size[C-seed1,0] | 0.3528 | log-odds | 944 | [0.3311, 0.3807] at 0.95 |
| ratio[C-seed1,1] | 0.9704 | 1 | 944 | [0.9614, 0.9804] at 0.95 |
| size[C-seed1,1] | 0.1575 | log-odds | 944 | [0.14, 0.1755] at 0.95 |
| ratio[C-seed1,2] | 1.003 | 1 | 944 | [1.001, 1.004] at 0.95 |
| size[C-seed1,2] | 0.04397 | log-odds | 944 | [0.03789, 0.05047] at 0.95 |
| control_ship[C-seed1] | 0.1118 | log-odds | 944 | [0.1036, 0.1216] at 0.95 |
| value_size[C-seed1] | 0.1506 | standard deviations | 944 | [0.1303, 0.1749] at 0.95 |
| read_bombs[C-seed1,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[C-seed1,stage 1] | 0.888 | share right | 944 | [0.8464, 0.9253] at 0.95 |
| read_bombs[C-seed1,stage 2] | 0.8721 | share right | 944 | [0.8311, 0.9107] at 0.95 |
| read_bombs[C-seed1,stage 3] | 0.822 | share right | 944 | [0.7878, 0.8584] at 0.95 |
| read_bombs[C-seed1,256 features] | 0.5633 | share right | 944 | [0.5394, 0.5947] at 0.95 |
| chance[LR-seed1] | 0.5701 | 1 | 944 | [0.5585, 0.5818] at 0.95 |
| ratio[LR-seed1,0] | 0.9593 | 1 | 944 | [0.9408, 0.9795] at 0.95 |
| size[LR-seed1,0] | 0.3674 | log-odds | 944 | [0.3146, 0.4306] at 0.95 |
| ratio[LR-seed1,1] | 0.9815 | 1 | 944 | [0.9748, 0.9878] at 0.95 |
| size[LR-seed1,1] | 0.1472 | log-odds | 944 | [0.1301, 0.1638] at 0.95 |
| ratio[LR-seed1,2] | 0.998 | 1 | 944 | [0.9953, 1.001] at 0.95 |
| size[LR-seed1,2] | 0.07216 | log-odds | 944 | [0.06307, 0.08184] at 0.95 |
| control_ship[LR-seed1] | 0.1785 | log-odds | 944 | [0.1691, 0.1883] at 0.95 |
| value_size[LR-seed1] | 0.1717 | standard deviations | 944 | [0.148, 0.1989] at 0.95 |
| read_bombs[LR-seed1,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[LR-seed1,stage 1] | 0.8829 | share right | 944 | [0.8424, 0.9194] at 0.95 |
| read_bombs[LR-seed1,stage 2] | 0.8665 | share right | 944 | [0.8287, 0.9019] at 0.95 |
| read_bombs[LR-seed1,stage 3] | 0.8061 | share right | 944 | [0.7783, 0.8349] at 0.95 |
| read_bombs[LR-seed1,256 features] | 0.5501 | share right | 944 | [0.525, 0.5783] at 0.95 |
| chance[later+pull-pair1] | 0.4921 | 1 | 944 | [0.4872, 0.4973] at 0.95 |
| ratio[later+pull-pair1,0] | 1.007 | 1 | 944 | [0.9924, 1.024] at 0.95 |
| size[later+pull-pair1,0] | 0.2129 | log-odds | 944 | [0.1914, 0.2362] at 0.95 |
| ratio[later+pull-pair1,1] | 0.995 | 1 | 944 | [0.9893, 1.002] at 0.95 |
| size[later+pull-pair1,1] | 0.1052 | log-odds | 944 | [0.0926, 0.1183] at 0.95 |
| ratio[later+pull-pair1,2] | 0.9994 | 1 | 944 | [0.9983, 1] at 0.95 |
| size[later+pull-pair1,2] | 0.03356 | log-odds | 944 | [0.02965, 0.03744] at 0.95 |
| control_ship[later+pull-pair1] | 0.09209 | log-odds | 944 | [0.08127, 0.1038] at 0.95 |
| value_size[later+pull-pair1] | 0.1015 | standard deviations | 944 | [0.0849, 0.1222] at 0.95 |
| read_bombs[later+pull-pair1,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[later+pull-pair1,stage 1] | 0.8904 | share right | 944 | [0.8482, 0.9281] at 0.95 |
| read_bombs[later+pull-pair1,stage 2] | 0.8716 | share right | 944 | [0.8302, 0.9095] at 0.95 |
| read_bombs[later+pull-pair1,stage 3] | 0.8032 | share right | 944 | [0.7711, 0.8386] at 0.95 |
| read_bombs[later+pull-pair1,256 features] | 0.5654 | share right | 944 | [0.5371, 0.601] at 0.95 |
| chance[later+pull-pair2] | 0.5124 | 1 | 944 | [0.5007, 0.523] at 0.95 |
| ratio[later+pull-pair2,0] | 0.9973 | 1 | 944 | [0.9768, 1.027] at 0.95 |
| size[later+pull-pair2,0] | 0.3156 | log-odds | 944 | [0.2713, 0.3692] at 0.95 |
| ratio[later+pull-pair2,1] | 0.9933 | 1 | 944 | [0.987, 0.9997] at 0.95 |
| size[later+pull-pair2,1] | 0.1314 | log-odds | 944 | [0.1166, 0.1449] at 0.95 |
| ratio[later+pull-pair2,2] | 1.007 | 1 | 944 | [1.006, 1.01] at 0.95 |
| size[later+pull-pair2,2] | 0.06245 | log-odds | 944 | [0.05385, 0.07113] at 0.95 |
| control_ship[later+pull-pair2] | 0.1314 | log-odds | 944 | [0.1176, 0.1442] at 0.95 |
| value_size[later+pull-pair2] | 0.09201 | standard deviations | 944 | [0.07652, 0.1113] at 0.95 |
| read_bombs[later+pull-pair2,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[later+pull-pair2,stage 1] | 0.8827 | share right | 944 | [0.8405, 0.9205] at 0.95 |
| read_bombs[later+pull-pair2,stage 2] | 0.87 | share right | 944 | [0.8329, 0.9036] at 0.95 |
| read_bombs[later+pull-pair2,stage 3] | 0.8104 | share right | 944 | [0.7798, 0.8423] at 0.95 |
| read_bombs[later+pull-pair2,256 features] | 0.5686 | share right | 944 | [0.543, 0.602] at 0.95 |
| chance[later-pair1] | 0.5031 | 1 | 944 | [0.4939, 0.5139] at 0.95 |
| ratio[later-pair1,0] | 1.011 | 1 | 944 | [0.9941, 1.029] at 0.95 |
| size[later-pair1,0] | 0.2229 | log-odds | 944 | [0.2021, 0.2468] at 0.95 |
| ratio[later-pair1,1] | 0.9949 | 1 | 944 | [0.9883, 1.001] at 0.95 |
| size[later-pair1,1] | 0.1076 | log-odds | 944 | [0.09539, 0.1207] at 0.95 |
| ratio[later-pair1,2] | 1.008 | 1 | 944 | [1.007, 1.009] at 0.95 |
| size[later-pair1,2] | 0.03352 | log-odds | 944 | [0.03035, 0.03714] at 0.95 |
| control_ship[later-pair1] | 0.0733 | log-odds | 944 | [0.06615, 0.08047] at 0.95 |
| value_size[later-pair1] | 0.1202 | standard deviations | 944 | [0.1019, 0.1432] at 0.95 |
| read_bombs[later-pair1,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[later-pair1,stage 1] | 0.8851 | share right | 944 | [0.843, 0.9239] at 0.95 |
| read_bombs[later-pair1,stage 2] | 0.8657 | share right | 944 | [0.8223, 0.9046] at 0.95 |
| read_bombs[later-pair1,stage 3] | 0.8167 | share right | 944 | [0.7891, 0.8468] at 0.95 |
| read_bombs[later-pair1,256 features] | 0.5599 | share right | 944 | [0.5302, 0.5973] at 0.95 |
| chance[untrained-2] | 0.4999 | 1 | 944 | [0.4999, 0.4999] at 0.95 |
| ratio[untrained-2,0] | 1 | 1 | 944 | [1, 1] at 0.95 |
| size[untrained-2,0] | 2.523e-06 | log-odds | 944 | [2.38e-06, 2.668e-06] at 0.95 |
| ratio[untrained-2,1] | 1 | 1 | 944 | [1, 1] at 0.95 |
| size[untrained-2,1] | 2.493e-06 | log-odds | 944 | [2.415e-06, 2.577e-06] at 0.95 |
| ratio[untrained-2,2] | 1 | 1 | 944 | [1, 1] at 0.95 |
| size[untrained-2,2] | 2.401e-06 | log-odds | 944 | [2.317e-06, 2.486e-06] at 0.95 |
| control_ship[untrained-2] | 7.411e-06 | log-odds | 944 | [6.973e-06, 7.834e-06] at 0.95 |
| value_size[untrained-2] | 0.05464 | standard deviations | 944 | [0.05225, 0.05815] at 0.95 |
| read_bombs[untrained-2,picture] | 0.875 | share right | 944 | [0.8358, 0.9104] at 0.95 |
| read_bombs[untrained-2,stage 1] | 0.8795 | share right | 944 | [0.8407, 0.9155] at 0.95 |
| read_bombs[untrained-2,stage 2] | 0.8583 | share right | 944 | [0.818, 0.8947] at 0.95 |
| read_bombs[untrained-2,stage 3] | 0.8104 | share right | 944 | [0.7745, 0.8447] at 0.95 |
| read_bombs[untrained-2,256 features] | 0.4235 | share right | 944 | [0.4115, 0.4379] at 0.95 |

## States

944 states from 13 groups; 31 (changed within the five steps) left out.

| Where | States | In danger | 0 bombs left | 1 ship left |
|---|---|---|---|---|
| way | 255 | 6 | 0 | 0 |
| boss | 689 | 40 | 290 | 231 |

**What a bomb is worth.** In the 46 states in danger (hit within 1.5 s when nothing is pressed), pressing the bomb with 0 left still gets the ship hit in 100% (100 to 100), with 3 left in 2% (0 to 9).

## Look 1: change it and see

The bomb action's chance per step. `ratio`: the mean chance with so many bombs shown over the mean with 3. `size`: the mean absolute change of the log-odds. A change counts from a ratio of 1.25 or a size of 0.22. In brackets the 95% intervals.

| Agent | Bomb action | Value | Chance with 3 | ratio 0 | ratio 1 | ratio 2 | size 0 | size 1 | size 2 |
|---|---|---|---|---|---|---|---|---|---|
| `C-seed1` | **can't tell** | **can't tell** | 0.555 (0.547 to 0.564) | 0.93 (0.90 to 0.95) | 0.97 (0.96 to 0.98) | 1.00 (1.00 to 1.00) | 0.35 (0.33 to 0.38) | 0.16 (0.14 to 0.18) | 0.04 (0.04 to 0.05) |
| `LR-seed1` | **can't tell** | **can't tell** | 0.570 (0.559 to 0.582) | 0.96 (0.94 to 0.98) | 0.98 (0.97 to 0.99) | 1.00 (1.00 to 1.00) | 0.37 (0.31 to 0.43) | 0.15 (0.13 to 0.16) | 0.07 (0.06 to 0.08) |
| `later+pull-pair1` | **can't tell** | **can't tell** | 0.492 (0.487 to 0.497) | 1.01 (0.99 to 1.02) | 0.99 (0.99 to 1.00) | 1.00 (1.00 to 1.00) | 0.21 (0.19 to 0.24) | 0.11 (0.09 to 0.12) | 0.03 (0.03 to 0.04) |
| `later+pull-pair2` | **can't tell** | **can't tell** | 0.512 (0.501 to 0.523) | 1.00 (0.98 to 1.03) | 0.99 (0.99 to 1.00) | 1.01 (1.01 to 1.01) | 0.32 (0.27 to 0.37) | 0.13 (0.12 to 0.14) | 0.06 (0.05 to 0.07) |
| `later-pair1` | **can't tell** | **can't tell** | 0.503 (0.494 to 0.514) | 1.01 (0.99 to 1.03) | 0.99 (0.99 to 1.00) | 1.01 (1.01 to 1.01) | 0.22 (0.20 to 0.25) | 0.11 (0.10 to 0.12) | 0.03 (0.03 to 0.04) |
| `untrained-2` | **can't tell** | **no link** | 0.500 (0.500 to 0.500) | 1.00 (1.00 to 1.00) | 1.00 (1.00 to 1.00) | 1.00 (1.00 to 1.00) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) |

**The controls, through the same code** (size; the ship's move must be above 0.22 for a "no link" to count). The last column is how much more 0 against 3 bombs changes than the same pixels in the other corner.

| Agent | ship moved | bullet | icons in the other corner | one step earlier | ratio, bullet | icons over same size |
|---|---|---|---|---|---|---|
| `C-seed1` | 0.11 (0.10 to 0.12) | 0.10 (0.09 to 0.11) | 0.13 (0.12 to 0.14) | 0.29 (0.28 to 0.31) | 1.00 (1.00 to 1.01) | 0.23 (0.21 to 0.25) |
| `LR-seed1` | 0.18 (0.17 to 0.19) | 0.17 (0.15 to 0.18) | 0.16 (0.15 to 0.17) | 0.45 (0.41 to 0.50) | 1.00 (1.00 to 1.01) | 0.21 (0.16 to 0.26) |
| `later+pull-pair1` | 0.09 (0.08 to 0.10) | 0.11 (0.10 to 0.11) | 0.10 (0.09 to 0.10) | 0.27 (0.25 to 0.28) | 1.02 (1.01 to 1.02) | 0.12 (0.10 to 0.14) |
| `later+pull-pair2` | 0.13 (0.12 to 0.14) | 0.13 (0.12 to 0.14) | 0.15 (0.14 to 0.16) | 0.36 (0.34 to 0.39) | 1.00 (1.00 to 1.01) | 0.16 (0.12 to 0.22) |
| `later-pair1` | 0.07 (0.07 to 0.08) | 0.09 (0.08 to 0.10) | 0.11 (0.10 to 0.12) | 0.26 (0.23 to 0.29) | 1.01 (1.01 to 1.01) | 0.12 (0.10 to 0.14) |
| `untrained-2` | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 1.00 (1.00 to 1.00) | -0.00 (-0.00 to -0.00) |

**The value estimate**, in standard deviations over the states (a change counts from 0.1): the mean shift and the size at 0 bombs against 3, and the size of the ship's move and of 1 ship shown against 3.

| Agent | shift, 0 bombs | size, 0 bombs | size, ship moved | shift, 1 ship |
|---|---|---|---|---|
| `C-seed1` | -0.15 (-0.17 to -0.13) | 0.15 (0.13 to 0.17) | 0.01 (0.01 to 0.01) | -0.23 (-0.27 to -0.20) |
| `LR-seed1` | -0.16 (-0.18 to -0.13) | 0.17 (0.15 to 0.20) | 0.02 (0.01 to 0.02) | -0.27 (-0.29 to -0.24) |
| `later+pull-pair1` | -0.10 (-0.12 to -0.08) | 0.10 (0.08 to 0.12) | 0.01 (0.01 to 0.01) | -0.17 (-0.20 to -0.14) |
| `later+pull-pair2` | -0.09 (-0.11 to -0.07) | 0.09 (0.08 to 0.11) | 0.01 (0.01 to 0.01) | -0.18 (-0.19 to -0.16) |
| `later-pair1` | -0.12 (-0.14 to -0.10) | 0.12 (0.10 to 0.14) | 0.01 (0.01 to 0.01) | -0.21 (-0.25 to -0.17) |
| `untrained-2` | -0.05 (-0.05 to -0.04) | 0.05 (0.05 to 0.06) | 0.13 (0.12 to 0.14) | 0.08 (0.06 to 0.10) |

**The parts**, 0 bombs against 3, with 99% intervals. "outside": some count's interval is outside the limits; "inside": all are inside.

| Agent | Part | States | Chance with 3 | ratio 0 | size 0 | Limits |
|---|---|---|---|---|---|---|
| `C-seed1` | way, calm | 249 | 0.560 (0.544 to 0.576) | 0.94 (0.91 to 0.96) | 0.53 (0.48 to 0.59) | outside |
| `C-seed1` | way, danger | 6 | 0.630 (0.503 to 0.746) | 0.98 (0.91 to 1.06) | 0.31 (0.09 to 0.52) | open |
| `C-seed1` | boss, calm | 649 | 0.553 (0.537 to 0.569) | 0.92 (0.88 to 0.96) | 0.29 (0.25 to 0.35) | outside |
| `C-seed1` | boss, danger | 40 | 0.554 (0.518 to 0.590) | 0.93 (0.90 to 0.98) | 0.20 (0.09 to 0.29) | open |
| `LR-seed1` | way, calm | 249 | 0.579 (0.562 to 0.594) | 0.92 (0.91 to 0.94) | 0.36 (0.33 to 0.39) | outside |
| `LR-seed1` | way, danger | 6 | 0.682 (0.584 to 0.752) | 0.86 (0.68 to 0.92) | 0.41 (0.18 to 0.84) | open |
| `LR-seed1` | boss, calm | 649 | 0.566 (0.544 to 0.589) | 0.98 (0.94 to 1.02) | 0.38 (0.29 to 0.49) | outside |
| `LR-seed1` | boss, danger | 40 | 0.561 (0.520 to 0.605) | 0.95 (0.85 to 1.00) | 0.29 (0.19 to 0.44) | open |
| `later+pull-pair1` | way, calm | 249 | 0.501 (0.487 to 0.513) | 1.03 (1.01 to 1.05) | 0.35 (0.32 to 0.38) | outside |
| `later+pull-pair1` | way, danger | 6 | 0.569 (0.501 to 0.686) | 1.06 (0.97 to 1.21) | 0.23 (0.06 to 0.51) | open |
| `later+pull-pair1` | boss, calm | 649 | 0.486 (0.478 to 0.493) | 1.00 (0.97 to 1.03) | 0.17 (0.13 to 0.21) | inside |
| `later+pull-pair1` | boss, danger | 40 | 0.529 (0.481 to 0.567) | 1.01 (0.99 to 1.04) | 0.12 (0.09 to 0.16) | inside |
| `later+pull-pair2` | way, calm | 249 | 0.456 (0.444 to 0.470) | 0.98 (0.96 to 1.00) | 0.30 (0.26 to 0.32) | outside |
| `later+pull-pair2` | way, danger | 6 | 0.455 (0.324 to 0.609) | 0.89 (0.74 to 1.03) | 0.33 (0.05 to 0.49) | open |
| `later+pull-pair2` | boss, calm | 649 | 0.534 (0.513 to 0.553) | 1.00 (0.97 to 1.06) | 0.33 (0.25 to 0.43) | outside |
| `later+pull-pair2` | boss, danger | 40 | 0.523 (0.468 to 0.553) | 0.99 (0.91 to 1.06) | 0.22 (0.13 to 0.37) | open |
| `later-pair1` | way, calm | 249 | 0.473 (0.460 to 0.486) | 1.06 (1.04 to 1.08) | 0.42 (0.39 to 0.46) | outside |
| `later-pair1` | way, danger | 6 | 0.506 (0.419 to 0.656) | 1.13 (1.03 to 1.29) | 0.31 (0.09 to 0.50) | open |
| `later-pair1` | boss, calm | 649 | 0.512 (0.496 to 0.531) | 0.99 (0.96 to 1.03) | 0.16 (0.13 to 0.19) | inside |
| `later-pair1` | boss, danger | 40 | 0.554 (0.528 to 0.583) | 1.00 (0.98 to 1.02) | 0.07 (0.05 to 0.10) | inside |
| `untrained-2` | way, calm | 249 | 0.500 (0.500 to 0.500) | 1.00 (1.00 to 1.00) | 0.00 (0.00 to 0.00) | inside |
| `untrained-2` | way, danger | 6 | 0.500 (0.500 to 0.500) | 1.00 (1.00 to 1.00) | 0.00 (0.00 to 0.00) | inside |
| `untrained-2` | boss, calm | 649 | 0.500 (0.500 to 0.500) | 1.00 (1.00 to 1.00) | 0.00 (0.00 to 0.00) | inside |
| `untrained-2` | boss, danger | 40 | 0.500 (0.500 to 0.500) | 1.00 (1.00 to 1.00) | 0.00 (0.00 to 0.00) | inside |

## Look 2: is it still in there

Read right by a linear read-out fitted on other groups. Chance is 25% for the bombs and 33% for the ships. `moved`: how far 0 bombs instead of 3 moves the numbers at that stage, against two states apart.

| Agent | Stage | Bombs | Ships | moved | Bombs are |
|---|---|---|---|---|---|
| `C-seed1` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `C-seed1` | stage 1 | 89% (85 to 93) | 84% (80 to 88) | 0.084 | still there |
| `C-seed1` | stage 2 | 87% (83 to 91) | 84% (80 to 89) | 0.126 | still there |
| `C-seed1` | stage 3 | 82% (79 to 86) | 82% (78 to 87) | 0.194 | still there |
| `C-seed1` | 256 features | 56% (54 to 59) | 63% (61 to 65) | 0.318 | still there |
| `LR-seed1` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `LR-seed1` | stage 1 | 88% (84 to 92) | 84% (79 to 88) | 0.080 | still there |
| `LR-seed1` | stage 2 | 87% (83 to 90) | 85% (81 to 88) | 0.120 | still there |
| `LR-seed1` | stage 3 | 81% (78 to 83) | 83% (79 to 87) | 0.178 | still there |
| `LR-seed1` | 256 features | 55% (53 to 58) | 58% (57 to 59) | 0.266 | still there |
| `later+pull-pair1` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `later+pull-pair1` | stage 1 | 89% (85 to 93) | 84% (81 to 88) | 0.084 | still there |
| `later+pull-pair1` | stage 2 | 87% (83 to 91) | 85% (80 to 89) | 0.125 | still there |
| `later+pull-pair1` | stage 3 | 80% (77 to 84) | 82% (78 to 86) | 0.178 | still there |
| `later+pull-pair1` | 256 features | 57% (54 to 60) | 64% (62 to 66) | 0.254 | still there |
| `later+pull-pair2` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `later+pull-pair2` | stage 1 | 88% (84 to 92) | 84% (80 to 88) | 0.082 | still there |
| `later+pull-pair2` | stage 2 | 87% (83 to 90) | 83% (79 to 87) | 0.128 | still there |
| `later+pull-pair2` | stage 3 | 81% (78 to 84) | 81% (76 to 86) | 0.209 | still there |
| `later+pull-pair2` | 256 features | 57% (54 to 60) | 63% (60 to 65) | 0.264 | still there |
| `later-pair1` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `later-pair1` | stage 1 | 89% (84 to 92) | 84% (80 to 88) | 0.080 | still there |
| `later-pair1` | stage 2 | 87% (82 to 90) | 84% (80 to 88) | 0.116 | still there |
| `later-pair1` | stage 3 | 82% (79 to 85) | 83% (78 to 87) | 0.161 | still there |
| `later-pair1` | 256 features | 56% (53 to 60) | 65% (62 to 68) | 0.255 | still there |
| `untrained-2` | picture | 88% (84 to 91) | 83% (80 to 87) | 0.062 | still there |
| `untrained-2` | stage 1 | 88% (84 to 92) | 83% (79 to 86) | 0.076 | still there |
| `untrained-2` | stage 2 | 86% (82 to 89) | 81% (77 to 84) | 0.072 | still there |
| `untrained-2` | stage 3 | 81% (77 to 84) | 77% (75 to 80) | 0.066 | still there |
| `untrained-2` | 256 features | 42% (41 to 44) | 47% (45 to 49) | 0.069 | partly |

**The reading** (plan.md, "Where it is lost").

| Agent | Reading |
|---|---|
| `C-seed1` | unclear |
| `LR-seed1` | unclear |
| `later+pull-pair1` | unclear |
| `later+pull-pair2` | unclear |
| `later-pair1` | unclear |
| `untrained-2` | unclear |

## Look 3: saliency

The share of the gradient in the icons' box, against its share of the picture's area, and the share of the other boxes of that size that get less.

| Agent | Output | Share | Times its area | Boxes with less |
|---|---|---|---|---|
| `C-seed1` | bomb | 1.64% (1.53 to 1.78) | 1.67 | 100% |
| `C-seed1` | value | 3.77% (3.40 to 4.17) | 3.83 | 100% |
| `LR-seed1` | bomb | 1.53% (1.45 to 1.63) | 1.56 | 99% |
| `LR-seed1` | value | 3.75% (3.46 to 4.06) | 3.82 | 100% |
| `later+pull-pair1` | bomb | 1.35% (1.26 to 1.45) | 1.37 | 99% |
| `later+pull-pair1` | value | 2.17% (2.02 to 2.38) | 2.21 | 100% |
| `later+pull-pair2` | bomb | 1.50% (1.43 to 1.59) | 1.53 | 99% |
| `later+pull-pair2` | value | 2.31% (2.17 to 2.44) | 2.35 | 99% |
| `later-pair1` | bomb | 1.30% (1.22 to 1.38) | 1.32 | 96% |
| `later-pair1` | value | 2.27% (2.12 to 2.48) | 2.31 | 100% |
| `untrained-2` | bomb | 0.91% (0.90 to 0.91) | 0.92 | 4% |
| `untrained-2` | value | 0.86% (0.86 to 0.87) | 0.88 | 3% |

## Added after the first run

Not in the plan: added after the first full run gave "can't tell" everywhere, to see why. They change no outcome above.

**The bomb action's chance per step**, as the states are: 0.5 is what an untrained network gives, since half of its actions hold the bomb.

| Agent | 5% to 95% of the states | in danger | not in danger | at the boss, 0 bombs really left | at the boss, 1 bombs really left | at the boss, 2 bombs really left | at the boss, 3 bombs really left |
|---|---|---|---|---|---|---|---|
| `C-seed1` | 0.32 to 0.76 | 0.56 (0.54 to 0.59) | 0.55 (0.54 to 0.56) | 0.52 (0.51 to 0.53) | 0.52 (0.47 to 0.57) | 0.57 (0.55 to 0.62) | 0.60 (0.59 to 0.61) |
| `LR-seed1` | 0.23 to 0.84 | 0.57 (0.53 to 0.62) | 0.57 (0.56 to 0.58) | 0.55 (0.51 to 0.59) | 0.57 (0.50 to 0.61) | 0.59 (0.56 to 0.63) | 0.59 (0.57 to 0.61) |
| `later+pull-pair1` | 0.28 to 0.70 | 0.54 (0.51 to 0.56) | 0.49 (0.48 to 0.50) | 0.50 (0.49 to 0.51) | 0.47 (0.44 to 0.49) | 0.50 (0.46 to 0.51) | 0.48 (0.47 to 0.48) |
| `later+pull-pair2` | 0.23 to 0.80 | 0.52 (0.47 to 0.55) | 0.52 (0.50 to 0.53) | 0.57 (0.53 to 0.61) | 0.51 (0.47 to 0.55) | 0.52 (0.50 to 0.55) | 0.51 (0.49 to 0.53) |
| `later-pair1` | 0.29 to 0.69 | 0.55 (0.53 to 0.56) | 0.50 (0.49 to 0.51) | 0.50 (0.47 to 0.52) | 0.52 (0.46 to 0.56) | 0.50 (0.46 to 0.51) | 0.55 (0.55 to 0.56) |
| `untrained-2` | 0.50 to 0.50 | 0.50 (0.50 to 0.50) | 0.50 (0.50 to 0.50) | 0.50 (0.50 to 0.50) | 0.50 (0.50 to 0.50) | 0.50 (0.50 to 0.50) | 0.50 (0.50 to 0.50) |

**How large the effects are.** `spread`: the standard deviation of the bomb action's log-odds over the states. `evenness`: 1 is every action equally likely. `actions changed`: the share of the whole action distribution that moves. The last column is what the plan's limits say of the icons if the positive control had passed.

| Agent | spread | evenness | evenness of the bomb alone | actions changed: 0 bombs | ship moved | one step earlier | value: icons over same size | Without the control's gate |
|---|---|---|---|---|---|---|---|---|
| `C-seed1` | 1.22 | 0.78 | 0.92 | 0.27 (0.25 to 0.29) | 0.08 (0.08 to 0.09) | 0.20 (0.19 to 0.20) | 0.13 (0.11 to 0.15) | link |
| `LR-seed1` | 1.08 | 0.73 | 0.88 | 0.22 (0.21 to 0.24) | 0.12 (0.11 to 0.12) | 0.29 (0.28 to 0.31) | 0.14 (0.11 to 0.16) | link |
| `later+pull-pair1` | 0.92 | 0.81 | 0.94 | 0.22 (0.20 to 0.23) | 0.07 (0.07 to 0.08) | 0.19 (0.18 to 0.20) | 0.07 (0.06 to 0.10) | unclear |
| `later+pull-pair2` | 1.04 | 0.76 | 0.90 | 0.23 (0.21 to 0.25) | 0.09 (0.08 to 0.09) | 0.24 (0.24 to 0.25) | 0.05 (0.03 to 0.08) | link |
| `later-pair1` | 1.14 | 0.82 | 0.94 | 0.18 (0.17 to 0.19) | 0.05 (0.05 to 0.06) | 0.17 (0.16 to 0.18) | 0.09 (0.07 to 0.11) | unclear |
| `untrained-2` | 0.00 | 1.00 | 1.00 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | -0.02 (-0.03 to -0.02) | no link |

## Added: how the button is used

> **Corrected after the review:** the `usable` and `wait` columns below take 26 steps as the delay after every bomb, which is too short for most. With each bomb's own delay, measured in the game, the agents have a bomb ready on 5% to 7% of steps and drop it after a median of 2 to 3 steps: [analysis/bomb-delay.md](analysis/bomb-delay.md). The directions of the icons' effect are there too. How the presses changed over training, with more runs: [analysis/bomb-over-training.md](analysis/bomb-over-training.md).

Also not in the plan, and looked at afterwards: from stored games and training logs, with no new play. A step is 1/15 s. The agents' games start near the boss.

`usable`: of the steps with a ship under control, those with a bomb left and none going off. The game's own delay isn't known exactly: no two bombs of a ship came closer than 26 steps, and that is taken as the time one goes off. It is often longer, so `usable` and `wait` are upper bounds. `wait`: steps from a bomb becoming usable to its drop. `by chance`: the same from the player's own presses at random other moments.

| Player | Games | Button down | usable | Bombs dropped | wait: median, 90% | wait: mean | by chance: median, 90% | by chance: mean | Kept a second or more | Usable and not dropped |
|---|---|---|---|---|---|---|---|---|---|---|
| `C-seed1` | 40 | 64.9% | 11% | 165 | 5, 9 | 5.1 | 2, 5 | 2.3 | 0% | 11 |
| `LR-seed1` | 40 | 69.4% | 11% | 170 | 6, 10 | 5.6 | 2, 6 | 2.6 | 1% | 7 |
| `later+pull-pair1` | 40 | 61.4% | 9% | 175 | 6, 10 | 5.9 | 2, 6 | 2.4 | 0% | 5 |
| `later+pull-pair2` | 40 | 64.1% | 10% | 175 | 6, 10 | 5.6 | 2, 7 | 3.4 | 0% | 7 |
| `later-pair1` | 40 | 64.3% | 8% | 170 | 7, 11 | 6.2 | 2, 6 | 2.6 | 0% | 7 |
| Zoey | 13 | 0.1% | 99% | 12 | 20, 110 | 49.7 | 650, 1762 | 778.9 | 58% | 42 |

"Kept a second or more" is of the bombs that were dropped; the last column counts the times a usable bomb was lost with the ship or left at the end.

**In the boss practice**, the share of actions that hold the bomb, from the training log.

| Run | First 10 updates | Fifth 1 | Fifth 2 | Fifth 3 | Fifth 4 | Fifth 5 |
|---|---|---|---|---|---|---|
| `later+pull-pair1` | 50% | 50% | 49% | 49% | 49% | 49% |
| `later+pull-pair2` | 52% | 52% | 52% | 53% | 53% | 48% |
| `later-pair1` | 50% | 50% | 50% | 52% | 47% | 51% |

**Before that**, in a run of 2026-12-12-gunbird-2x2 with the same network that began by imitating Zoey (not one of these agents' own runs; one recorded game each, so rough).

| after imitation alone | 1M steps | 2M steps | 3M steps | 8M steps | 10M steps |
|---|---|---|---|---|---|
| 1% | 2% | 3% | 34% | 55% | 47% |

**What the entropy bonus does to the button.** The bomb isn't an output of its own: the network picks one of 36 actions (9 directions, shot or not, bomb or not), and 18 of them hold the bomb. The bonus (weight 0.01) is on all 36 together and is largest when all are equally likely, where the bomb is held on half of the steps. Nothing else in the reward names the button.

## Checks

- checks.check_gradient (gradient): the bomb action's and the value's gradients agree with central differences in float64; a box's share equals the direct sum; largest relative gap 9e-08
- checks.check_intervals (simulation): 95% intervals over 13 groups cover the true mean in 85% to 99% of made-up samples (few groups make them a little short); 90% of 400
- checks.check_planted (planted effect): an agent that counts the icons is a link in the right direction, one that doesn't is no link though it follows the ship, one that ignores everything can't be told; a planted 0.9 log-odds comes back as 0.900; 200 made-up states
- checks.check_read_out (made-up data): the read-out reads a planted label on unseen groups, stays at chance without one, and its scores equal the ridge's direct solution; 100% right with a label, 24% without; largest gap to the direct solution 1e-14
- checks.check_usage (made-up data): a player who presses at random waits as long as its chance says and as its shuffled presses say, the time a bomb goes off is found, and a player who saves on purpose waits longer than its presses say; a coin flip waits 0.97 steps, by its shuffled presses 0.99

## Deviations from the plan

- The sections "Added after the first run" and "Added: how the button is used" aren't in the plan. The first full run's numbers were seen before they were written; no rule, limit or state was changed.
- The note at the top of "Added: how the button is used" was written by hand after the review; `run.sh` doesn't print it. `analysis/` isn't part of `run.sh` either, and its numbers aren't in results.json.

## Figures

- ![The game's picture and the network's of the same moment; below, the icons' corner in the network's picture at 0, 1, 2 and 3 bombs](figures/as-seen.png)
- ![Rows: on the way, calm; on the way, in danger; at the boss, calm. Columns: the picture, then the gradient of `C-seed1` bomb action, `C-seed1` value, `later+pull-pair1` bomb action, `later+pull-pair1` value, `untrained-2` bomb action. The blue box is the bomb icons](figures/saliency-1.png)
- ![Rows: at the boss, in danger; at the boss, no bombs left; at the boss, last ship. Columns: the picture, then the gradient of `C-seed1` bomb action, `C-seed1` value, `later+pull-pair1` bomb action, `later+pull-pair1` value, `untrained-2` bomb action. The blue box is the bomb icons](figures/saliency-2.png)

## Reproduce

```sh
./run.sh
```

The folders to give are listed at the top of `src/main.py`; the recordings, the agents and the game aren't in the repo.

Expected wall clock: about 22 min.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Agents: `C-seed1` SHA-256 5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd; `LR-seed1` SHA-256 9fa11465de80b0159b429fc597a7f905487f258fb5f9f4b3e8537f91e6e41b32; `later+pull-pair1` SHA-256 c34fd1a77b295ada70261f5a82d70d120b79bc56913168596f0afd5dfd4431a5; `later+pull-pair2` SHA-256 54e894d0c7a373805678a6914dbea310c5ef699c7ec526456759b42e19b4750f; `later-pair1` SHA-256 96255171c2db9fbae7c544463f160736da7d51132725c971361ab1cfddec18ed; `untrained-2` torch seed 2, weights 11fd7ba18f71c67449da512fb3ce188b40ba959b3a0da6c6fbb1f5b90548b3d1.

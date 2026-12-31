# shared-units - do the stored three-game and two-game networks use the same units for their games?: results

**In the networks that teachers pulled, Gunbird and Gunhed lean on different units.** Of the 51 units each game leans on most, 0 to 4 are the same in all four taught networks. Chance would give about 10, an untrained network has 36 to 40 in common, and the untaught two-game networks 18 to 21. (Counted by the results review from the run's stored outputs, after the run; the run's own index says the same and is below.)

**What was measured:** whether the units one game leans on most matter to another game. Switch off game A's 51 most used units and see how much game B's odds move, against switching off B's own. That is the index: near 0 when A's units don't matter to B, near 1 when they matter as much as B's own.

**By the plan's marks:**

- **Three games, teachers pulling at a quarter:** switching off reads "side by side" in both agents.
- **Two games, the pull kept:** "side by side" in both agents.
- **Two games, untaught:** "mixed" in both agents: both pairs read "between".
- **Reading across gave no answer** in any network (the mark's word is "no more than the floors"): the floors read as well as the networks. See below.

**How to read it:**

- **"Side by side" is sound for the taught networks, and between Gunbird and Gunhed it is understated.** 12 of their 16 pairs lie under the whole range of units drawn by chance: one game's units hurt the other less than random units do. The other 4 lie inside that range (three of them Gunhed with Batsugun in the three-game networks, where the count of units in common is at chance, 9 and 12). The mark gives both the same word.
- **The top of the scale isn't "shared", it is "not told apart".** Untrained networks read 0.77 to 0.99, and so does a game a network never trained on (Batsugun on the two-game networks reads 0.51 to 0.86 with Gunbird). A high index is what a network reads before training pulls its games apart. So the untaught networks' "mixed" (0.42 to 0.57) means less pulled apart than the taught ones (0.03 to 0.16), not partly shared; they are two agents, and they also play worse. The plan's hypothesis, "shared", couldn't have been told from "learned nothing of its own for a game".
- **The column "the made-up network reads the same at a share of" is no estimate of how much a real network shares.** The known share is a share of the read-out's weights in a made-up network, not of use: at a share of 0.5, three of its pairs have 3 to 4 of 153 units in common (chance 30) and read 0.04 to 0.08. The index follows the units in common at every share. The column stays in the table as the plan's change of 2026-12-31 asked; it should not be read as "half shared".
- **Reading across is a measure that gave no answer, not a finding.** The read-out reads the picture more than what was learned: an untrained network's own read-out of "a ship is lost within 2 seconds" reaches 0.68 to 0.82, the made-up network's 0.86 to 0.88, the trained ones' 0.72 to 0.87. The bar is the largest of three floors in every draw and the ranges are 0.23 to 0.61 wide; by the point values 5 of the 20 trained pairs are above all three floors, none with its range. The plan has no case in which reading across must succeed, so nothing shows it could have. Beside it: three read-outs carried to another game score under chance (0.38, 0.42, 0.43), which leans the same way as the switching off.
- **The third stage's channels column is empty by a fault of the code,** the two "0.00" in it included; see "Deviations".

**The instrument passed its test** with the ranking by own damage: a game's units are those whose switching off, one at a time, changes its odds most. It reads 0 on a made-up network that shares nothing, at least 0.92 on a game's two halves, and follows a known share. **The test's middle row was changed on 2026-12-31 by the supervisor,** after a rehearsal of the made-up network on 4 stored games a game and before any real network was read: "rises at every step" became "no step falls by more than 0.05", and the ranking by own damage carries the reading alone. The wording was chosen with the rehearsal's six rows in view. **Nothing hangs on the change:** in this run all six curves rise at every step, so they pass the plan's first words too, and the ranking is the one the first rule would have taken, since the ranking by activity fails. For this ranking "nothing shared" is 0 by construction and a game's halves pass for any steady ranking, so the middle row is its whole test. The ranking by activity stands beside, without marks.

These describe what is inside the stored networks. They are no test of transfer and can't say whether a skill is shared. The marks advise; Zoey decides.

Experiment `2026-12-31-shared-units`, run on 2026-12-31 at research `213e0afc3db5` (code id `inputs.src` `d156903b01ef`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| instrument_nothing_shared_max_activity | 0.7786 | 1 | 6 |  |
| instrument_halves_min_activity | 0.9041 | 1 | 28 |  |
| instrument_passed_activity | 0 | 1 | 1 |  |
| instrument_nothing_shared_max_own_damage | 0 | 1 | 6 |  |
| instrument_halves_min_own_damage | 0.9214 | 1 | 28 |  |
| instrument_passed_own_damage | 1 | 1 | 1 |  |
| index_three-games-1_gunbird_to_gunhed | 0.06801 | 1 | 1000 |  |
| index_three-games-1_gunbird_to_batsugunsp | 0.1509 | 1 | 1000 |  |
| index_three-games-1_gunhed_to_gunbird | 0.1422 | 1 | 1000 |  |
| index_three-games-1_gunhed_to_batsugunsp | 0.3446 | 1 | 1000 |  |
| index_three-games-1_batsugunsp_to_gunbird | 0.1532 | 1 | 1000 |  |
| index_three-games-1_batsugunsp_to_gunhed | 0.2576 | 1 | 1000 |  |
| carried_share_three-games-1_batsugunsp_to_gunbird | -0.2289 | 1 | 1 |  |
| carried_share_three-games-1_batsugunsp_to_gunhed | 0.346 | 1 | 1 |  |
| carried_share_three-games-1_gunbird_to_batsugunsp | 0.4394 | 1 | 1 |  |
| carried_share_three-games-1_gunbird_to_gunhed | 0.3047 | 1 | 1 |  |
| carried_share_three-games-1_gunhed_to_batsugunsp | 0.03581 | 1 | 1 |  |
| carried_share_three-games-1_gunhed_to_gunbird | 0.123 | 1 | 1 |  |
| index_three-games-2_gunbird_to_gunhed | 0.04926 | 1 | 1000 |  |
| index_three-games-2_gunbird_to_batsugunsp | 0.1463 | 1 | 1000 |  |
| index_three-games-2_gunhed_to_gunbird | 0.1211 | 1 | 1000 |  |
| index_three-games-2_gunhed_to_batsugunsp | 0.2301 | 1 | 1000 |  |
| index_three-games-2_batsugunsp_to_gunbird | 0.09413 | 1 | 1000 |  |
| index_three-games-2_batsugunsp_to_gunhed | 0.1523 | 1 | 1000 |  |
| carried_share_three-games-2_batsugunsp_to_gunbird | 0.03407 | 1 | 1 |  |
| carried_share_three-games-2_batsugunsp_to_gunhed | 0.3076 | 1 | 1 |  |
| carried_share_three-games-2_gunbird_to_batsugunsp | 0.2454 | 1 | 1 |  |
| carried_share_three-games-2_gunbird_to_gunhed | 0.06253 | 1 | 1 |  |
| carried_share_three-games-2_gunhed_to_batsugunsp | 0.1503 | 1 | 1 |  |
| carried_share_three-games-2_gunhed_to_gunbird | -0.2092 | 1 | 1 |  |
| index_pull-kept-1_gunbird_to_gunhed | 0.02866 | 1 | 1000 |  |
| index_pull-kept-1_gunbird_to_batsugunsp | 0.5073 | 1 | 1000 |  |
| index_pull-kept-1_gunhed_to_gunbird | 0.1632 | 1 | 1000 |  |
| index_pull-kept-1_gunhed_to_batsugunsp | 0.1166 | 1 | 1000 |  |
| index_pull-kept-1_batsugunsp_to_gunbird | 0.658 | 1 | 1000 |  |
| index_pull-kept-1_batsugunsp_to_gunhed | 0.1703 | 1 | 1000 |  |
| carried_share_pull-kept-1_batsugunsp_to_gunbird | -0.1137 | 1 | 1 |  |
| carried_share_pull-kept-1_batsugunsp_to_gunhed | 0.1126 | 1 | 1 |  |
| carried_share_pull-kept-1_gunbird_to_batsugunsp | 0.1262 | 1 | 1 |  |
| carried_share_pull-kept-1_gunbird_to_gunhed | -0.08131 | 1 | 1 |  |
| carried_share_pull-kept-1_gunhed_to_batsugunsp | -0.04776 | 1 | 1 |  |
| carried_share_pull-kept-1_gunhed_to_gunbird | 0.2403 | 1 | 1 |  |
| index_pull-kept-2_gunbird_to_gunhed | 0.1049 | 1 | 1000 |  |
| index_pull-kept-2_gunbird_to_batsugunsp | 0.6918 | 1 | 1000 |  |
| index_pull-kept-2_gunhed_to_gunbird | 0.144 | 1 | 1000 |  |
| index_pull-kept-2_gunhed_to_batsugunsp | 0.0896 | 1 | 1000 |  |
| index_pull-kept-2_batsugunsp_to_gunbird | 0.6312 | 1 | 1000 |  |
| index_pull-kept-2_batsugunsp_to_gunhed | 0.1171 | 1 | 1000 |  |
| carried_share_pull-kept-2_batsugunsp_to_gunbird | 0.2093 | 1 | 1 |  |
| carried_share_pull-kept-2_batsugunsp_to_gunhed | 0.02317 | 1 | 1 |  |
| carried_share_pull-kept-2_gunbird_to_batsugunsp | -0.03481 | 1 | 1 |  |
| carried_share_pull-kept-2_gunbird_to_gunhed | 0.2021 | 1 | 1 |  |
| carried_share_pull-kept-2_gunhed_to_batsugunsp | 0.05097 | 1 | 1 |  |
| carried_share_pull-kept-2_gunhed_to_gunbird | -0.3362 | 1 | 1 |  |
| index_untaught-1_gunbird_to_gunhed | 0.4462 | 1 | 1000 |  |
| index_untaught-1_gunbird_to_batsugunsp | 0.8434 | 1 | 1000 |  |
| index_untaught-1_gunhed_to_gunbird | 0.4503 | 1 | 1000 |  |
| index_untaught-1_gunhed_to_batsugunsp | 0.4524 | 1 | 1000 |  |
| index_untaught-1_batsugunsp_to_gunbird | 0.7721 | 1 | 1000 |  |
| index_untaught-1_batsugunsp_to_gunhed | 0.4148 | 1 | 1000 |  |
| carried_share_untaught-1_batsugunsp_to_gunbird | -0.08685 | 1 | 1 |  |
| carried_share_untaught-1_batsugunsp_to_gunhed | 0.2454 | 1 | 1 |  |
| carried_share_untaught-1_gunbird_to_batsugunsp | 0.268 | 1 | 1 |  |
| carried_share_untaught-1_gunbird_to_gunhed | 0.429 | 1 | 1 |  |
| carried_share_untaught-1_gunhed_to_batsugunsp | 0.2223 | 1 | 1 |  |
| carried_share_untaught-1_gunhed_to_gunbird | 0.06875 | 1 | 1 |  |
| index_untaught-2_gunbird_to_gunhed | 0.5672 | 1 | 1000 |  |
| index_untaught-2_gunbird_to_batsugunsp | 0.7807 | 1 | 1000 |  |
| index_untaught-2_gunhed_to_gunbird | 0.4159 | 1 | 1000 |  |
| index_untaught-2_gunhed_to_batsugunsp | 0.421 | 1 | 1000 |  |
| index_untaught-2_batsugunsp_to_gunbird | 0.858 | 1 | 1000 |  |
| index_untaught-2_batsugunsp_to_gunhed | 0.6717 | 1 | 1000 |  |
| carried_share_untaught-2_batsugunsp_to_gunbird | 0.1613 | 1 | 1 |  |
| carried_share_untaught-2_batsugunsp_to_gunhed | 0.2513 | 1 | 1 |  |
| carried_share_untaught-2_gunbird_to_batsugunsp | 0.4061 | 1 | 1 |  |
| carried_share_untaught-2_gunbird_to_gunhed | 0.2954 | 1 | 1 |  |
| carried_share_untaught-2_gunhed_to_batsugunsp | 0.1642 | 1 | 1 |  |
| carried_share_untaught-2_gunhed_to_gunbird | 0.4474 | 1 | 1 |  |

## The instrument test

| Ranking | Nothing shared: largest index (at most 0.2) | Known share: index at shares 0, 0.25, 0.5, 0.75, 1, worst pair | A game's halves: smallest index (at least 0.8) | Silenced (0 by construction) | Passed |
|---|---|---|---|---|---|
| by activity | 0.78 | 0.78 0.63 0.40 0.33 0.33 (Gunbird to Batsugun) | 0.90 | 0 | no |
| by own damage | 0.00 | 0.00 0.22 0.60 0.69 0.69 (Gunbird to Batsugun) | 0.92 | 0 | yes |

## The made-up network at known shares

| From, to | By own damage, at shares 0, 0.25, 0.5, 0.75, 1 | The same with sets of a fifth of one teacher's units | By activity (beside) |
|---|---|---|---|
| Gunbird to Gunhed | 0.00 0.08 0.46 0.87 0.90 | 0.00 0.08 0.45 0.57 0.58 | 0.45 0.47 0.66 0.91 1.02 |
| Gunbird to Batsugun | 0.00 0.22 0.60 0.69 0.69 | 0.00 0.11 0.31 0.32 0.33 | 0.78 0.63 0.40 0.33 0.33 |
| Gunhed to Gunbird | 0.00 0.00 0.04 0.27 0.90 | 0.00 0.01 0.04 0.32 0.55 | 0.50 0.50 0.49 0.54 0.70 |
| Gunhed to Batsugun | 0.00 0.03 0.23 0.70 0.88 | 0.00 0.03 0.22 0.59 0.64 | 0.61 0.62 0.68 0.88 1.05 |
| Batsugun to Gunbird | 0.00 0.01 0.08 0.51 1.00 | 0.00 0.01 0.12 0.66 0.76 | 0.57 0.58 0.64 0.84 1.01 |
| Batsugun to Gunhed | 0.00 0.01 0.06 0.44 1.00 | 0.00 0.01 0.09 0.62 0.78 | 0.48 0.47 0.53 0.96 1.83 |

**The index isn't the share.** With half of a game's odds read from another game's units the index can still be near 0, so beside every index of a real network stands the known share at which the made-up network reads the same.

## Switching off, ranking by own damage

| Network | From, to | Index | The made-up network reads the same at a share of | Random floor, middle 95% | Untrained floor | Reads | By activity (beside) | A tenth | Two fifths | Set to 0 | Third stage's channels |
|---|---|---|---|---|---|---|---|---|---|---|---|
| three-games-1 | Gunbird to Gunhed | 0.07 | 0.20 | 0.17 to 0.55 | 0.98 | side by side: no more than the made-up network at a share of 0.20 | 0.15 | 0.08 | 0.22 | 0.08 | none |
| three-games-1 | Gunbird to Batsugun | 0.15 | 0.17 | 0.13 to 0.66 | 0.95 | side by side: no more than the made-up network at a share of 0.17 | 0.24 | 0.14 | 0.25 | 0.25 | none |
| three-games-1 | Gunhed to Gunbird | 0.14 | 0.62 | 0.22 to 0.41 | 0.99 | side by side: no more than the made-up network at a share of 0.62 | 0.18 | 0.14 | 0.21 | 0.16 | none |
| three-games-1 | Gunhed to Batsugun | 0.34 | 0.56 | 0.14 to 0.61 | 0.90 | side by side: no more than the made-up network at a share of 0.56 | 0.50 | 0.42 | 0.41 | 0.65 | none |
| three-games-1 | Batsugun to Gunbird | 0.15 | 0.54 | 0.22 to 0.41 | 0.90 | side by side: no more than the made-up network at a share of 0.54 | 0.14 | 0.15 | 0.25 | 0.17 | none |
| three-games-1 | Batsugun to Gunhed | 0.26 | 0.63 | 0.18 to 0.59 | 0.89 | side by side: no more than the made-up network at a share of 0.63 | 0.39 | 0.30 | 0.40 | 0.35 | none |
| **three-games-1** | | | | | | **side by side** | | | | | |
| three-games-2 | Gunbird to Gunhed | 0.05 | 0.15 | 0.11 to 0.42 | 0.98 | side by side: no more than the made-up network at a share of 0.15 | 0.26 | 0.03 | 0.22 | 0.04 | none |
| three-games-2 | Gunbird to Batsugun | 0.15 | 0.17 | 0.21 to 0.56 | 0.95 | side by side: no more than the made-up network at a share of 0.17 | 0.36 | 0.04 | 0.25 | 0.19 | none |
| three-games-2 | Gunhed to Gunbird | 0.12 | 0.59 | 0.15 to 0.34 | 0.99 | side by side: no more than the made-up network at a share of 0.59 | 0.16 | 0.06 | 0.22 | 0.16 | none |
| three-games-2 | Gunhed to Batsugun | 0.23 | 0.50 | 0.20 to 0.64 | 0.90 | side by side: no more than the made-up network at a share of 0.50 | 0.29 | 0.08 | 0.46 | 0.30 | none |
| three-games-2 | Batsugun to Gunbird | 0.09 | 0.51 | 0.15 to 0.33 | 0.90 | side by side: no more than the made-up network at a share of 0.51 | 0.13 | 0.10 | 0.26 | 0.09 | none |
| three-games-2 | Batsugun to Gunhed | 0.15 | 0.56 | 0.17 to 0.46 | 0.89 | side by side: no more than the made-up network at a share of 0.56 | 0.20 | 0.04 | 0.35 | 0.14 | none |
| **three-games-2** | | | | | | **side by side** | | | | | |
| pull-kept-1 | Gunbird to Gunhed | 0.03 | 0.09 | 0.19 to 0.50 | 0.98 | side by side: no more than the made-up network at a share of 0.09 | 0.31 | 0.01 | 0.24 | 0.03 | none |
| pull-kept-1 | Gunbird to Batsugun | 0.51 | 0.44 | 0.14 to 0.32 | 0.95 | (not trained on both) | 0.68 | 0.50 | 0.62 | 0.65 | none |
| pull-kept-1 | Gunhed to Gunbird | 0.16 | 0.64 | 0.27 to 0.44 | 0.99 | side by side: no more than the made-up network at a share of 0.64 | 0.17 | 0.12 | 0.26 | 0.16 | none |
| pull-kept-1 | Gunhed to Batsugun | 0.12 | 0.36 | 0.13 to 0.34 | 0.90 | (not trained on both) | 0.12 | 0.04 | 0.28 | 0.14 | none |
| pull-kept-1 | Batsugun to Gunbird | 0.66 | 0.83 | 0.26 to 0.47 | 0.90 | (not trained on both) | 0.73 | 0.75 | 0.63 | 0.65 | none |
| pull-kept-1 | Batsugun to Gunhed | 0.17 | 0.57 | 0.21 to 0.51 | 0.89 | (not trained on both) | 0.32 | 0.10 | 0.32 | 0.17 | none |
| **pull-kept-1** | | | | | | **side by side** | | | | | |
| pull-kept-2 | Gunbird to Gunhed | 0.10 | 0.26 | 0.14 to 0.41 | 0.98 | side by side: no more than the made-up network at a share of 0.26 | 0.26 | 0.11 | 0.20 | 0.08 | none |
| pull-kept-2 | Gunbird to Batsugun | 0.69 | 1 or more | 0.12 to 0.30 | 0.95 | (not trained on both) | 0.68 | 0.41 | 0.67 | 0.56 | none |
| pull-kept-2 | Gunhed to Gunbird | 0.14 | 0.62 | 0.19 to 0.39 | 0.99 | side by side: no more than the made-up network at a share of 0.62 | 0.16 | 0.07 | 0.21 | 0.14 | none |
| pull-kept-2 | Gunhed to Batsugun | 0.09 | 0.32 | 0.12 to 0.31 | 0.90 | (not trained on both) | 0.10 | 0.06 | 0.19 | 0.08 | none |
| pull-kept-2 | Batsugun to Gunbird | 0.63 | 0.81 | 0.19 to 0.39 | 0.90 | (not trained on both) | 0.48 | 0.55 | 0.69 | 0.69 | none |
| pull-kept-2 | Batsugun to Gunhed | 0.12 | 0.54 | 0.15 to 0.42 | 0.89 | (not trained on both) | 0.33 | 0.05 | 0.35 | 0.12 | none |
| **pull-kept-2** | | | | | | **side by side** | | | | | |
| untaught-1 | Gunbird to Gunhed | 0.45 | 0.49 | 0.15 to 0.32 | 0.98 | between | 0.42 | 0.43 | 0.49 | 0.51 | none |
| untaught-1 | Gunbird to Batsugun | 0.84 | 1 or more | 0.13 to 0.39 | 0.95 | (not trained on both) | 0.77 | 0.73 | 0.90 | 0.83 | 0.00 |
| untaught-1 | Gunhed to Gunbird | 0.45 | 0.82 | 0.15 to 0.35 | 0.99 | between | 0.36 | 0.49 | 0.47 | 0.48 | none |
| untaught-1 | Gunhed to Batsugun | 0.45 | 0.62 | 0.14 to 0.38 | 0.90 | (not trained on both) | 0.34 | 0.39 | 0.49 | 0.59 | 0.00 |
| untaught-1 | Batsugun to Gunbird | 0.77 | 0.88 | 0.16 to 0.36 | 0.90 | (not trained on both) | 0.75 | 0.70 | 0.88 | 0.85 | none |
| untaught-1 | Batsugun to Gunhed | 0.41 | 0.73 | 0.16 to 0.34 | 0.89 | (not trained on both) | 0.39 | 0.51 | 0.44 | 0.56 | none |
| **untaught-1** | | | | | | **mixed** | | | | | |
| untaught-2 | Gunbird to Gunhed | 0.57 | 0.56 | 0.22 to 0.45 | 0.98 | between | 0.60 | 0.39 | 0.64 | 0.56 | none |
| untaught-2 | Gunbird to Batsugun | 0.78 | 1 or more | 0.14 to 0.32 | 0.95 | (not trained on both) | 0.72 | 0.77 | 0.90 | 0.75 | none |
| untaught-2 | Gunhed to Gunbird | 0.42 | 0.81 | 0.18 to 0.37 | 0.99 | between | 0.39 | 0.43 | 0.55 | 0.42 | none |
| untaught-2 | Gunhed to Batsugun | 0.42 | 0.60 | 0.14 to 0.34 | 0.90 | (not trained on both) | 0.32 | 0.43 | 0.62 | 0.37 | none |
| untaught-2 | Batsugun to Gunbird | 0.86 | 0.93 | 0.17 to 0.36 | 0.90 | (not trained on both) | 0.89 | 0.77 | 0.84 | 0.83 | none |
| untaught-2 | Batsugun to Gunhed | 0.67 | 0.85 | 0.22 to 0.43 | 0.89 | (not trained on both) | 0.56 | 0.56 | 0.63 | 0.66 | none |
| **untaught-2** | | | | | | **mixed** | | | | | |

## Reading across

| Network | From, to | Own read-out's area | Across | Carried share | Floors' shares (untrained, untrained, made-up) | Share less the larger floor, 95% range | Reads |
|---|---|---|---|---|---|---|---|
| three-games-1 | Batsugun to Gunbird | 0.864 | 0.417 | -0.23 | 0.00, 0.13, 0.31 | -0.70 to -0.37 | no more than the floors |
| three-games-1 | Batsugun to Gunhed | 0.829 | 0.614 | 0.35 | 0.22, 0.22, 0.23 | -0.24 to +0.24 | no more than the floors |
| three-games-1 | Gunbird to Batsugun | 0.852 | 0.655 | 0.44 | 0.04, 0.49, 0.30 | -0.27 to +0.17 | no more than the floors |
| three-games-1 | Gunbird to Gunhed | 0.829 | 0.600 | 0.30 | 0.51, 0.21, 0.23 | -0.40 to -0.04 | no more than the floors |
| three-games-1 | Gunhed to Batsugun | 0.852 | 0.513 | 0.04 | 0.02, 0.00, -0.06 | -0.23 to +0.16 | no more than the floors |
| three-games-1 | Gunhed to Gunbird | 0.864 | 0.545 | 0.12 | -0.00, -0.24, 0.34 | -0.42 to -0.01 | no more than the floors |
| **three-games-1** | | | | | | | **no more than the floors** |
| three-games-2 | Batsugun to Gunbird | 0.838 | 0.512 | 0.03 | 0.00, 0.13, 0.31 | -0.43 to -0.13 | no more than the floors |
| three-games-2 | Batsugun to Gunhed | 0.794 | 0.591 | 0.31 | 0.22, 0.22, 0.23 | -0.26 to +0.21 | no more than the floors |
| three-games-2 | Gunbird to Batsugun | 0.870 | 0.591 | 0.25 | 0.04, 0.49, 0.30 | -0.42 to -0.08 | no more than the floors |
| three-games-2 | Gunbird to Gunhed | 0.794 | 0.518 | 0.06 | 0.51, 0.21, 0.23 | -0.74 to -0.14 | no more than the floors |
| three-games-2 | Gunhed to Batsugun | 0.870 | 0.556 | 0.15 | 0.02, 0.00, -0.06 | -0.08 to +0.25 | no more than the floors |
| three-games-2 | Gunhed to Gunbird | 0.838 | 0.429 | -0.21 | -0.00, -0.24, 0.34 | -0.71 to -0.40 | no more than the floors |
| **three-games-2** | | | | | | | **no more than the floors** |
| pull-kept-1 | Batsugun to Gunbird | 0.874 | 0.457 | -0.11 | 0.00, 0.13, 0.31 | -0.58 to -0.27 | (not trained on both) |
| pull-kept-1 | Batsugun to Gunhed | 0.827 | 0.537 | 0.11 | 0.22, 0.22, 0.23 | -0.47 to +0.04 | (not trained on both) |
| pull-kept-1 | Gunbird to Batsugun | 0.798 | 0.538 | 0.13 | 0.04, 0.49, 0.30 | -0.58 to -0.12 | (not trained on both) |
| pull-kept-1 | Gunbird to Gunhed | 0.827 | 0.473 | -0.08 | 0.51, 0.21, 0.23 | -0.81 to -0.40 | no more than the floors |
| pull-kept-1 | Gunhed to Batsugun | 0.798 | 0.486 | -0.05 | 0.02, 0.00, -0.06 | -0.29 to +0.10 | (not trained on both) |
| pull-kept-1 | Gunhed to Gunbird | 0.874 | 0.590 | 0.24 | -0.00, -0.24, 0.34 | -0.26 to +0.05 | no more than the floors |
| **pull-kept-1** | | | | | | | **no more than the floors** |
| pull-kept-2 | Batsugun to Gunbird | 0.853 | 0.574 | 0.21 | 0.00, 0.13, 0.31 | -0.27 to +0.07 | (not trained on both) |
| pull-kept-2 | Batsugun to Gunhed | 0.767 | 0.506 | 0.02 | 0.22, 0.22, 0.23 | -0.52 to -0.06 | (not trained on both) |
| pull-kept-2 | Gunbird to Batsugun | 0.758 | 0.491 | -0.03 | 0.04, 0.49, 0.30 | -0.76 to -0.27 | (not trained on both) |
| pull-kept-2 | Gunbird to Gunhed | 0.767 | 0.554 | 0.20 | 0.51, 0.21, 0.23 | -0.54 to -0.09 | no more than the floors |
| pull-kept-2 | Gunhed to Batsugun | 0.758 | 0.513 | 0.05 | 0.02, 0.00, -0.06 | -0.24 to +0.22 | (not trained on both) |
| pull-kept-2 | Gunhed to Gunbird | 0.853 | 0.381 | -0.34 | -0.00, -0.24, 0.34 | -0.87 to -0.48 | no more than the floors |
| **pull-kept-2** | | | | | | | **no more than the floors** |
| untaught-1 | Batsugun to Gunbird | 0.837 | 0.471 | -0.09 | 0.00, 0.13, 0.31 | -0.51 to -0.27 | (not trained on both) |
| untaught-1 | Batsugun to Gunhed | 0.797 | 0.573 | 0.25 | 0.22, 0.22, 0.23 | -0.39 to +0.18 | (not trained on both) |
| untaught-1 | Gunbird to Batsugun | 0.811 | 0.583 | 0.27 | 0.04, 0.49, 0.30 | -0.39 to -0.05 | (not trained on both) |
| untaught-1 | Gunbird to Gunhed | 0.797 | 0.627 | 0.43 | 0.51, 0.21, 0.23 | -0.32 to +0.13 | no more than the floors |
| untaught-1 | Gunhed to Batsugun | 0.811 | 0.569 | 0.22 | 0.02, 0.00, -0.06 | -0.01 to +0.32 | (not trained on both) |
| untaught-1 | Gunhed to Gunbird | 0.837 | 0.523 | 0.07 | -0.00, -0.24, 0.34 | -0.42 to -0.13 | no more than the floors |
| **untaught-1** | | | | | | | **no more than the floors** |
| untaught-2 | Batsugun to Gunbird | 0.796 | 0.548 | 0.16 | 0.00, 0.13, 0.31 | -0.36 to +0.04 | (not trained on both) |
| untaught-2 | Batsugun to Gunhed | 0.719 | 0.555 | 0.25 | 0.22, 0.22, 0.23 | -0.32 to +0.21 | (not trained on both) |
| untaught-2 | Gunbird to Batsugun | 0.790 | 0.618 | 0.41 | 0.04, 0.49, 0.30 | -0.32 to +0.17 | (not trained on both) |
| untaught-2 | Gunbird to Gunhed | 0.719 | 0.565 | 0.30 | 0.51, 0.21, 0.23 | -0.50 to +0.11 | no more than the floors |
| untaught-2 | Gunhed to Batsugun | 0.790 | 0.548 | 0.16 | 0.02, 0.00, -0.06 | -0.11 to +0.31 | (not trained on both) |
| untaught-2 | Gunhed to Gunbird | 0.796 | 0.633 | 0.45 | -0.00, -0.24, 0.34 | -0.11 to +0.34 | no more than the floors |
| **untaught-2** | | | | | | | **no more than the floors** |

## Beside

| Network | Units that fire, of 256: Gunbird, Gunhed, Batsugun | The critic's number alone, area: Gunbird, Gunhed, Batsugun |
|---|---|---|
| three-games-1 | 256, 227, 179 | 0.783, 0.645, 0.663 |
| three-games-2 | 250, 215, 194 | 0.701, 0.587, 0.656 |
| pull-kept-1 | 252, 222, 239 | 0.760, 0.638, 0.495 |
| pull-kept-2 | 256, 232, 251 | 0.621, 0.589, 0.374 |
| untaught-1 | 230, 243, 216 | 0.746, 0.593, 0.362 |
| untaught-2 | 251, 250, 245 | 0.715, 0.583, 0.396 |
| untrained-1 | 212, 233, 218 | |
| untrained-2 | 222, 224, 238 | |

The floors' own read-outs, area in each game: untrained-1 Gunbird 0.773, Gunhed 0.724, Batsugun 0.824; untrained-2 Gunbird 0.797, Gunhed 0.676, Batsugun 0.770; made-up Gunbird 0.863, Gunhed 0.856, Batsugun 0.882.

## What this doesn't show

- **Transfer.** Units can be shared and a new game still learned no faster.
- **Sharing below the last layer.** The third stage's channels were meant to stand beside; their column is empty by a fault of the code.
- **Sharing that isn't along single units.** A network could mix its games in directions that no set of units shows; then "side by side" here would be wrong, and reading across is the only guard.
- **A shared skill.** Reading across shows at most one direction that serves several games, and the networks' one value layer for all games makes that likely.
- **Anything but danger** in reading across: one label, a ship lost within 2 seconds, as the teacher's play met it.
- **The networks on their own play.** The pictures are the teachers'.
- **Cause.** If taught and untaught networks differ, they also differ in how well they play.
- **A second run.** None is planned, so nothing here was reproduced.

## Checks

- checks.check_marks (hand-worked): every row of the marks of both measures at each limit and beside it, the count of pairs, the agents' agreement, the three rows of the instrument test, and the rule between the two rankings; 9 failing cases of the instrument test, each failing its own row alone; all rows of both tables
- checks.check_measure (hand-worked): the damage against the formula written out; the index, the random floor and both rankings on made-up layers: two blocks that share nothing, one block for both, a mix by a known share, busy units that nothing reads, a large unit that tells nothing, units that never fire; that switching off a channel changes nothing before its layer; the index is 0 for two blocks, 1 for one, and follows a known share until it levels off (0.00 0.21 0.87 1.05 1.03); busy units fool activity alone
- checks.check_readout (hand-worked): the label on made-up ship counts, with a loss in the first decisions and at the last; the area under the curve against a count by hand, with ties and with rows counted several times; the carried share; the read-out on made-up features that carry over and on ones that don't; areas equal to the hand count on 60 rows with ties and on 5 draws; a read-out that carries reads 0.97 across, one that doesn't 0.51

## Deviations from the plan

- **The instrument test's middle row and the rule between the rankings were changed on 2026-12-31,** by the supervisor, after approval and before any real network was read (plan.md, "Changed on 2026-12-31"). No outcome hangs on it: this run's six curves pass the plan's first words too, and the first rule would have taken the same ranking.
- **The third stage's channels gave no number** ("none" in nearly every row; the two "0.00" are the same fault, not measurements). The code ranks channels by their mean output and keeps those above 0, as for units; but a channel's output there is taken before the layer that cuts off at 0, and nearly all channels have a mean at or under 0, so nearly every set was empty. The column stood beside without a mark; no reading depends on it. The check tried sets given by hand and so missed it.
- **A game's set holds only units the game uses** (a unit with no own damage never stands in one), and the made-up network's sets are a fifth of its 768 units; both are choices made while building, not in the plan.
- **Time:** the run took 70 minutes, and with its smokes and rehearsals about 82; the budget was 80. A network took 0.010 to 0.013 s a picture (0.0127 for Gunbird, 0.0114 for Gunhed, 0.0095 for Batsugun, which ran partly alone), against the plan's guess of 0.003.
- **A rehearsal on 4 stored games a game** ran the instrument test before the run; it is what prompted the change above. It read no real network.

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `--teachers GAME=STATE ... --games <the teachers' stored games, a folder a game> --three-games STATE --pull-kept STATE --untaught STATE --data-dir <the harness's data folder> --rom-dir <the ROMs>`: none of it is in the repo. No second run is planned (plan.md, "Tolerances").

Expected wall clock: about 60 min (this run took 70).
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Gunbird: 14930 pictures of 60 stored games (the ship count was checked in all 100), 684 of them with a ship lost within 2 seconds.
- Batsugun: 9884 pictures of 60 stored games (the ship count was checked in all 100), 675 of them with a ship lost within 2 seconds.
- Gunhed: 25553 pictures of 60 stored games (the ship count was checked in all 100), 798 of them with a ship lost within 2 seconds.

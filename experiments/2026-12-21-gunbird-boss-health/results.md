# gunbird-boss-health - can the first boss's health be read from Gunbird's memory, and if not, does the picture show the damage: results

Experiment `2026-12-21-gunbird-boss-health`, run on 2026-12-21 at research `b1a46b45c474` (code id `inputs.src` `e34e23adfd07`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| kills_sooner | 2 | savestates | 16 |  |
| falls_without_shots | 0.003521 | share | 284 |  |
| falls_with_shots | 0.2394 | share | 284 |  |
| wins_emptied | 8 | fights | 8 |  |
| losses_not_emptied | 0 | fights | 3 |  |
| leaving_counted | 0 | fights | 8 |  |
| pixel_rate_without_shots | 0.1237 | ratio | 284 |  |
| pixel_losses_below | 3 | fights | 3 |  |
| pixel_longest_flat_s | 1.838 | s | 8 |  |
| readout_parts | 10 | addresses | 449 |  |

## Outcome

**not found**, by the rule in plan.md.

## The readout

| Offset in work RAM | Kind | Bytes | Order | Reads as | Starting value, in fights | Largest usual hit | Points when destroyed | Marker while in the fight | Fights without shots: its counter is |
|---|---|---|---|---|---|---|---|---|---|
| 0x1e5c0 | turret | 2 | le | health left | 50 in 2, 75 in 1, 800 in 1 | 25 | 400 within 1 frames | - | cleared in 2, never there in 2, stands in 1 |
| 0x2d2 | core | 1 | - | health left | 3 in 5 | 1 | not known | - | cleared in 5 |
| 0x1f3c0 | turret | 2 | le | health left | 10 in 1, 50 in 1, 250 in 1, 300 in 1 | 13 | 200 within 1 frames | - | never there in 5 |
| 0x1fe20 | turret | 1 | - | health left | 5 in 4 | 5 | 200 within 53 frames | - | cleared in 4, never there in 1 |
| 0x1ffc0 | turret | 2 | le | health left | 250 in 1, 300 in 2 | 25 | 600 within 1 frames | - | never there in 5 |
| 0x1e8c0 | turret | 2 | le | health left | 50 in 2, 75 in 1, 250 in 1 | 11 | 400 within 1 frames | - | never there in 5 |
| 0x1fe22 | turret | 2 | le | health left | 26160 in 2, 27528 in 1 | 26160 | 200 within 53 frames | - | cleared in 1, never there in 4 |
| 0x1f322 | turret | 2 | le | health left | 26160 in 2 | 26160 | 200 within 37 frames | - | never there in 5 |
| 0x1f320 | turret | 1 | - | health left | 5 in 4 | 5 | 200 within 37 frames | - | cleared in 3, never there in 2 |
| 0x1f3ce | turret | 1 | - | health left | 3 in 3 | 3 | 200 within 1 frames | - | cleared in 4, never there in 1 |

0x1f3c0 brings the stage clear sooner, but it is no core: a hit destroyed it in only 3 of 5 search fights.

0x1fe20 brings the stage clear sooner, but it is no core: a hit destroyed it in only 4 of 5 search fights.

0x1fe22 brings the stage clear sooner, but it is no core: a hit destroyed it in only 2 of 5 search fights.

0x1f322 brings the stage clear sooner, but it is no core: a hit destroyed it in only 2 of 5 search fights.

0x1f320 brings the stage clear sooner, but it is no core: a hit destroyed it in only 4 of 5 search fights.

0x1f3ce brings the stage clear sooner, but it is no core: a hit destroyed it in only 2 of 5 search fights.

**Starting value not the same in every fight: 0x1e5c0, 0x1f3c0, 0x1ffc0, 0x1e8c0, 0x1fe22.** Where it is another one, the part never joins.

Parts whose counter still stands at the end of a fight without shots, with no marker found: 0x1e5c0. Either they never leave, or it can't be seen.

Parts whose points aren't known, so that a kill and a departure are told apart by the size of the last fall: 0x2d2. A bomb that kills one reads as leaving.

## The search

First pass: 139 windows used, 30 dropped because the ship was hit, 1050 numbers fit, 449 tested, 998 untested.

| Offset | Bytes | Order | With shots it | Windows with shots | Without | Refills | Dies at the next hit | Frames to the clear, lowered by 1 to set to 1 | A part |
|---|---|---|---|---|---|---|---|---|---|
| 0x2b8 | 4 | be-swap16 | falls | 28 | 1 | 2 | 0 of 3 | 4108 to 4798; 4139 to 4685; 4606 to 4660 | no |
| 0x2b6 | 4 | be-swap16 | falls | 26 | 1 | 1 | 0 of 3 | 4936 to 4798; 4973 to 4685; 5267 to 4660 | no |
| 0x2b8 | 1 | - | falls | 24 | 1 | 1 | 0 of 3 | 4936 to 4798; 4973 to 4685; 5267 to 4660 | no |
| 0xf7ce | 1 | - | rises | 17 | 1 | 0 | 0 of 3 | 5678 to 5678; 5390 to 5390; 7420 to 7420 | no |
| 0x1e5be | 4 | be-swap16 | falls | 16 | 0 | 3 | 0 of 3 | 1788 to 1788; 7535 to 7085; 7780 to 7780 | no |
| 0x6bda | 4 | be-swap16 | falls | 15 | 2 | 2 | 0 of 3 | 4010 to 4010; 3780 to 3780; 4642 to 4642 | no |
| 0x66b9 | 1 | - | falls | 15 | 0 | 3 | 0 of 3 | 5888 to 5888; 5645 to 5645; 8000 to 8000 | no |
| 0x1f0c1 | 1 | - | falls | 15 | 0 | 3 | 0 of 3 | 3741 to 3213; 390 to 390; 1698 to 1698 | no |
| 0x35a5 | 1 | - | falls | 14 | 0 | 3 | 0 of 3 | 6632 to 6632; 6528 to 6528; 7721 to 7721 | no |
| 0x69cd | 1 | - | falls | 14 | 0 | 3 | 0 of 3 | 5762 to 5762; 5519 to 5519; 7898 to 7898 | no |
| 0x828 | 1 | - | falls | 13 | 1 | 3 | 0 of 3 | 5339 to 5339; 4616 to 4616; 8000 to 8000 | no |
| 0x898 | 1 | - | rises | 13 | 0 | 3 | 0 of 3 | 4578 to 4578; 4612 to 4612; 6878 to 6878 | no |
| 0x1e5c0 | 2 | le | falls | 13 | 0 | 3 | 3 of 3 | 1788 to 1769; 7535 to 6719; 7780 to 7798 | yes |
| 0x1f3be | 4 | be-swap16 | falls | 12 | 0 | 2 | 1 of 3 | 5995 to 5887; 5509 to 5581; 4868 to 5727 | no |
| 0xfd | 1 | - | falls | 12 | 2 | 3 | 0 of 3 | 5317 to 5317; 5010 to 5010; 3753 to 3753 | no |
| 0x6bda | 1 | - | rises | 12 | 1 | 3 | 0 of 3 | 4029 to 4029; 3790 to 3790; 5327 to 5327 | no |
| 0x1fb0a | 1 | - | falls | 12 | 0 | 3 | 0 of 3 | 8000 to 8000; 8000 to 8000; 8000 to 8000 | no |
| 0x2d2 | 1 | - | falls | 11 | 0 | 0 | 0 of 3 | 7213 to 6127; 7233 to 6009; 6911 to 6087 | yes |
| 0xff | 1 | - | falls | 11 | 2 | 1 | 0 of 3 | 8000 to 8000; 4969 to 4969; 7417 to 7417 | no |
| 0x6bde | 4 | be-swap16 | falls | 11 | 1 | 1 | 0 of 3 | 4010 to 4010; 3780 to 3780; 4642 to 4642 | no |
| 0x6bda | 1 | - | falls | 11 | 1 | 2 | 0 of 3 | 3909 to 3909; 3565 to 3565; 5075 to 5075 | no |
| 0x1ecc1 | 1 | - | falls | 11 | 0 | 2 | 0 of 3 | 5597 to 6636; 5571 to 5571; 7682 to 7682 | no |
| 0x1ffbe | 4 | be-swap16 | falls | 11 | 0 | 2 | 0 of 3 | 5482 to 5482; 5521 to 5695; 3532 to 5357 | no |
| 0x8c4 | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 4600 to 4600; 4611 to 4611; 6505 to 6505 | no |
| 0x91c | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 4853 to 4853; 4611 to 4611; 7798 to 7798 | no |
| 0x957 | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 4853 to 4853; 4103 to 4103; 7721 to 7721 | no |
| 0x95c | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 4629 to 4629; 4368 to 4368; 7794 to 7794 | no |
| 0x19c5 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 2955 to 2955; 2358 to 2358; 6353 to 6353 | no |
| 0x1c45 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 2415 to 2415; 2163 to 2163; 2358 to 2358 | no |
| 0x1d5d | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 2569 to 2569; 629 to 629; 2364 to 2364 | no |
| 0x333a | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 3027 to 3027; 4509 to 4509; 7479 to 7479 | no |
| 0x333b | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 3027 to 3027; 4509 to 4509; 7479 to 7479 | no |
| 0x35a2 | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 5672 to 5672; 4856 to 4856; 7744 to 7744 | no |
| 0x35a3 | 1 | - | rises | 11 | 0 | 3 | 0 of 3 | 5672 to 5672; 4856 to 4856; 7744 to 7744 | no |
| 0x1e8b6 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 6477 to 6567; 7802 to 7802; 7733 to 7733 | no |
| 0x1ea37 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 5840 to 5840; 5200 to 8000; 5969 to 5969 | no |
| 0x1fcbe | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 5662 to 6881; 5055 to 5055; 7495 to 7459 | no |
| 0x1fcc4 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 6731 to 6779; 5092 to 6526; 7537 to 7459 | no |
| 0x1fcc6 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 6881 to 6827; 6364 to 8000; 7465 to 7489 | no |
| 0x1fcc7 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 6773 to 6689; 6814 to 5055; 7465 to 7501 | no |
| 0x1fcce | 1 | - | falls | 11 | 0 | 3 | 1 of 3 | 7229 to 6701; 6298 to 6376; 7081 to 7465 | no |
| 0x1fe37 | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e8be | 4 | be-swap16 | falls | 11 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f812 | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f813 | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f820 | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f822 | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f83b | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1c75 | 1 | - | falls | 10 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f3c0 | 2 | le | falls | 10 | 0 | 2 | 3 of 3 | 5995 to 5131; 5509 to 4153; 4868 to 5715 | yes |
| 0x1f836 | 2 | le | falls | 10 | 0 | 2 | 0 of 3 | not run | no |
| 0x86c | 1 | - | rises | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x930 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x1aa8 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x1bad | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x66bd | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e88a | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e890 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f196 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x814 | 2 | le | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x91c | 2 | le | rises | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x6bde | 1 | - | rises | 9 | 1 | 1 | 0 of 3 | not run | no |
| 0x6be0 | 1 | - | falls | 9 | 1 | 1 | 0 of 3 | not run | no |
| 0xfd | 1 | - | rises | 9 | 1 | 2 | 0 of 3 | not run | no |
| 0x69c9 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe12 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe13 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe20 | 1 | - | falls | 9 | 0 | 2 | 3 of 3 | 8000 to 5299; 8000 to 4366; 8000 to 4993 | yes |
| 0x1fe22 | 1 | - | falls | 9 | 0 | 2 | 1 of 3 | not run | no |
| 0x1fe23 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x764 | 2 | le | falls | 9 | 1 | 2 | 0 of 3 | not run | no |
| 0x7e8 | 2 | le | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ffc0 | 2 | le | falls | 9 | 0 | 2 | 3 of 3 | 3988 to 5219; 5521 to 5509; 3532 to 5027 | yes |
| 0x4b8 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x4b8 | 1 | - | rises | 9 | 2 | 3 | 0 of 3 | not run | no |
| 0x670 | 1 | - | falls | 9 | 2 | 3 | 0 of 3 | not run | no |
| 0x899 | 1 | - | rises | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x8f0 | 1 | - | rises | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x904 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x934 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1a58 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1af8 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1b70 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1c9d | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1dfd | 1 | - | falls | 9 | 0 | 3 | 0 of 2 | not run | no |
| 0x1e55 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e337 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e537 | 1 | - | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x86c | 2 | le | falls | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x36ac | 2 | le | rises | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e8c0 | 2 | le | falls | 9 | 0 | 3 | 3 of 3 | 6913 to 6487; 6729 to 6519; 7413 to 7419 | yes |
| 0x1fe22 | 2 | le | falls | 9 | 0 | 3 | 2 of 3 | 8000 to 4366; 8000 to 4993; 138 to 138 | yes |
| 0x7900 | 1 | - | falls | 8 | 1 | 1 | 0 of 3 | not run | no |
| 0x583 | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e808 | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x70c | 2 | le | falls | 8 | 1 | 2 | 0 of 3 | not run | no |
| 0x6bdc | 2 | le | falls | 8 | 1 | 2 | 0 of 3 | not run | no |
| 0x7900 | 2 | le | rises | 8 | 1 | 2 | 0 of 3 | not run | no |
| 0x800 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x82c | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x854 | 1 | - | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x974 | 1 | - | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x9e0 | 1 | - | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0xa1e | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ad0 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ced | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x3232 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x3233 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x35a2 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x35a3 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x36aa | 1 | - | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x36ab | 1 | - | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e808 | 1 | - | rises | 8 | 2 | 3 | 0 of 3 | not run | no |
| 0x1ec71 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f922 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f923 | 1 | - | falls | 8 | 0 | 3 | 1 of 3 | not run | no |
| 0x1fc37 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x738 | 2 | le | falls | 8 | 1 | 3 | 0 of 3 | not run | no |
| 0x8c4 | 2 | le | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1fe46 | 2 | le | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f042 | 4 | be-swap16 | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x6be2 | 1 | - | rises | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x1e3c1 | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e8be | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e8c4 | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e8c6 | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e8c7 | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e8ce | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e342 | 4 | be-swap16 | falls | 7 | 0 | 1 | 1 of 3 | not run | no |
| 0x5af | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x8c5 | 1 | - | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x9a0 | 1 | - | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x9e7 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0xa1c | 1 | - | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0xa3f | 1 | - | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0xace | 1 | - | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1a80 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1b39 | 1 | - | rises | 7 | 2 | 2 | 0 of 3 | not run | no |
| 0x69d5 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x69d9 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e5be | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e5c4 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e5c6 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e5c7 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e5ce | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e837 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ef3c | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ef3e | 1 | - | falls | 7 | 1 | 2 | 0 of 3 | not run | no |
| 0x1ef3f | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fc96 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x948 | 2 | le | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x9cc | 2 | le | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0xa48 | 4 | be-swap16 | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0xa74 | 4 | be-swap16 | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe42 | 4 | be-swap16 | falls | 7 | 0 | 2 | 1 of 3 | not run | no |
| 0x583 | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x750 | 1 | - | rises | 7 | 1 | 3 | 0 of 3 | not run | no |
| 0x767 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x77c | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x77c | 1 | - | rises | 7 | 1 | 3 | 0 of 3 | not run | no |
| 0x790 | 1 | - | rises | 7 | 2 | 3 | 0 of 3 | not run | no |
| 0x858 | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x86d | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x904 | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x944 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x988 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x98c | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x9bb | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x9c8 | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x9f0 | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0xa0a | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0xa4a | 1 | - | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e18 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x69d1 | 1 | - | falls | 7 | 1 | 3 | 0 of 3 | not run | no |
| 0x1ea76 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ea96 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ec5d | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ecc3 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f096 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1fd71 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ff37 | 1 | - | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x70c | 2 | le | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x8f0 | 2 | le | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x974 | 2 | le | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x333c | 2 | le | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f322 | 2 | le | falls | 7 | 0 | 3 | 2 of 2 | 8000 to 4833; 8000 to 5377 | yes |
| 0xa1c | 4 | be-swap16 | falls | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0xa94 | 4 | be-swap16 | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ee46 | 4 | be-swap16 | falls | 7 | 0 | 3 | 1 of 3 | not run | no |
| 0x101 | 1 | - | rises | 6 | 1 | 1 | 0 of 3 | not run | no |
| 0x8cf | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x927 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x1bc0 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x3816 | 1 | - | falls | 6 | 2 | 1 | 0 of 3 | not run | no |
| 0x1e4c1 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e80a | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x1ef37 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x1fb46 | 4 | be-swap16 | rises | 6 | 1 | 1 | 0 of 2 | not run | no |
| 0x4a4 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x4a5 | 1 | - | falls | 6 | 0 | 2 | 1 of 3 | not run | no |
| 0x4bc | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x4bc | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x542 | 1 | - | falls | 6 | 0 | 2 | 0 of 2 | not run | no |
| 0x65c | 1 | - | rises | 6 | 2 | 2 | 0 of 3 | not run | no |
| 0x7f3 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x840 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x9b4 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x9cc | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x9f8 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0xa20 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0xa24 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0xa74 | 1 | - | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1a6d | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1a80 | 1 | - | rises | 6 | 2 | 2 | 0 of 3 | not run | no |
| 0x1a82 | 1 | - | rises | 6 | 2 | 2 | 0 of 3 | not run | no |
| 0x1c01 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1c50 | 1 | - | falls | 6 | 2 | 2 | 0 of 3 | not run | no |
| 0x1d00 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1d50 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e96 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e97 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe44 | 1 | - | falls | 6 | 0 | 2 | 1 of 3 | not run | no |
| 0x1fe46 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe47 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe5d | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ff20 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ff22 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ff23 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ffbe | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ffc4 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ffc6 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ffc7 | 1 | - | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x4a4 | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x4a4 | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x65c | 2 | le | falls | 6 | 1 | 2 | 0 of 3 | not run | no |
| 0x9a0 | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x9e6 | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e446 | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ef3e | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f346 | 2 | le | falls | 6 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ff22 | 2 | le | rises | 6 | 2 | 2 | 0 of 2 | not run | no |
| 0x1ffc6 | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0xac0 | 4 | be-swap16 | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fa46 | 4 | be-swap16 | falls | 6 | 0 | 2 | 1 of 3 | not run | no |
| 0x50e | 1 | - | falls | 6 | 1 | 3 | 0 of 3 | not run | no |
| 0x56e | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x648 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x674 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x70c | 1 | - | falls | 6 | 1 | 3 | 0 of 3 | not run | no |
| 0x764 | 1 | - | falls | 6 | 1 | 3 | 0 of 3 | not run | no |
| 0x791 | 1 | - | rises | 6 | 2 | 3 | 0 of 3 | not run | no |
| 0x7e8 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x840 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x91d | 1 | - | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x957 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x960 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x988 | 1 | - | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x998 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x9c4 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0xaa2 | 1 | - | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x192d | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1955 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1a21 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1cd8 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1d91 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1df0 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x333a | 1 | - | falls | 6 | 0 | 3 | 1 of 3 | not run | no |
| 0x333b | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1ea5d | 1 | - | falls | 6 | 1 | 3 | 0 of 2 | not run | no |
| 0x1f312 | 1 | - | falls | 6 | 0 | 3 | 0 of 2 | not run | no |
| 0x1f320 | 1 | - | falls | 6 | 0 | 3 | 2 of 3 | 5203 to 5203; 8000 to 4833; 8000 to 5377 | yes |
| 0x1f422 | 1 | - | falls | 6 | 0 | 3 | 1 of 3 | not run | no |
| 0x1f423 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x630 | 2 | le | falls | 6 | 1 | 3 | 0 of 3 | not run | no |
| 0x840 | 2 | le | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x840 | 2 | le | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x91c | 2 | le | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x9ba | 2 | le | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1e5c6 | 2 | le | falls | 6 | 1 | 3 | 0 of 3 | not run | no |
| 0x1ee46 | 2 | le | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f422 | 2 | le | rises | 6 | 1 | 3 | 0 of 2 | not run | no |
| 0x1ff46 | 2 | le | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0xa68 | 4 | be-swap16 | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0xaa0 | 4 | be-swap16 | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0xac0 | 4 | be-swap16 | rises | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1f942 | 4 | be-swap16 | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1fc3e | 4 | be-swap16 | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0x1fe3e | 4 | be-swap16 | rises | 6 | 2 | 3 | 0 of 3 | not run | no |
| 0x6e0 | 1 | - | rises | 5 | 2 | 0 | 0 of 3 | not run | no |
| 0x68cc | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x68cd | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x68d0 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x68d1 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1f80f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1f823 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x4ff | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x607 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x61e | 1 | - | falls | 5 | 0 | 1 | 1 of 3 | not run | no |
| 0x793 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x7eb | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x8c7 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x94b | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xa48 | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xacc | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x62a9 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x63ac | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x63ad | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x63b1 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xa2da | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xa2db | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xa2de | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0xa2df | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x17e81 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e344 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e346 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e347 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e444 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e446 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e447 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e465 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e4b1 | 1 | - | falls | 5 | 0 | 1 | 1 of 3 | not run | no |
| 0x1e7bb | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e86c | 1 | - | falls | 5 | 1 | 1 | 0 of 3 | not run | no |
| 0x1ea71 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1ec44 | 1 | - | falls | 5 | 0 | 1 | 1 of 3 | not run | no |
| 0x1ec47 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1ef44 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ef46 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1ef47 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f3be | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f3c4 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f3c6 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f3c7 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1f3ce | 1 | - | falls | 5 | 0 | 1 | 2 of 3 | 5916 to 5886; 7586 to 4969; 4146 to 3396 | yes |
| 0x1f837 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1fb5d | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1fb76 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1fe76 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1ef22 | 2 | le | rises | 5 | 1 | 1 | 0 of 2 | not run | no |
| 0x1fc22 | 2 | le | rises | 5 | 2 | 1 | 0 of 3 | not run | no |
| 0x1e542 | 4 | be-swap16 | falls | 5 | 0 | 1 | 1 of 3 | not run | no |
| 0x4af | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x4ff | 1 | - | rises | 5 | 1 | 2 | 0 of 3 | not run | no |
| 0x516 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x557 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x5c6 | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x5e3 | 1 | - | rises | 5 | 1 | 2 | 0 of 3 | not run | no |
| 0x5f2 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x633 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x64a | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x65d | 1 | - | rises | 5 | 2 | 2 | 0 of 3 | not run | no |
| 0x6f8 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x70d | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x73b | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x76f | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x8f3 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x91d | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x948 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x949 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x975 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x9db | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0xa76 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0xa97 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0xaa4 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1c4d | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1c60 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1c88 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1dc8 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e68 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x36aa | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x36ab | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x64b5 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x67bd | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e81 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e82 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e83 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e88 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e89 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e8e | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e8f | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e91 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17e92 | 1 | - | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e376 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e512 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e513 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e520 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e522 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e523 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e53c | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x1e53e | 1 | - | falls | 5 | 1 | 2 | 0 of 3 | not run | no |
| 0x1e53f | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e612 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e613 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e620 | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x1e622 | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x1e623 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e637 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ee46 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ee47 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ee71 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f944 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f947 | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x1f996 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f9c3 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fa5d | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fd5d | 1 | - | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x1fd76 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe3c | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe3e | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1fe3f | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1ff94 | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x974 | 2 | le | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x9e6 | 2 | le | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0xaf4 | 2 | le | rises | 5 | 1 | 2 | 0 of 3 | not run | no |
| 0x1e646 | 2 | le | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f146 | 2 | le | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1f3c6 | 2 | le | falls | 5 | 0 | 2 | 0 of 2 | not run | no |
| 0x1fe3e | 2 | le | rises | 5 | 2 | 2 | 0 of 3 | not run | no |
| 0x17e72 | 4 | be-swap16 | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x1e474 | 4 | be-swap16 | falls | 5 | 2 | 2 | 1 of 3 | not run | no |
| 0x1e476 | 4 | be-swap16 | falls | 5 | 1 | 2 | 1 of 3 | not run | no |
| 0x1f076 | 4 | be-swap16 | falls | 5 | 2 | 2 | 0 of 3 | not run | no |
| 0x1f142 | 4 | be-swap16 | falls | 5 | 0 | 2 | 1 of 3 | not run | no |
| 0x510 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x604 | 1 | - | rises | 5 | 2 | 3 | 0 of 3 | not run | no |
| 0x605 | 1 | - | falls | 5 | 0 | 3 | 1 of 3 | not run | no |
| 0x605 | 1 | - | rises | 5 | 2 | 3 | 0 of 3 | not run | no |
| 0x630 | 1 | - | falls | 5 | 1 | 3 | 0 of 3 | not run | no |
| 0x631 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x6a0 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x765 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x841 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x86c | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x8f0 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x91c | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x970 | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x983 | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x998 | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x9a7 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x9af | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x9b4 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x9bb | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0xa36 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0xa8a | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0xaa0 | 1 | - | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x19b8 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x19e0 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x19f9 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x1b61 | 1 | - | rises | 5 | 1 | 3 | 0 of 3 | not run | no |

**Untested, so parts may be missing:**

- 450: past the 600 addresses tested (0x1b98, 0x1e40, 0x354a, 0x354b, 0x35a8, 0x17e84, 0x17e85, 0x17e86, 0x17e87, 0x17e87, 0x17e93, 0x17e96, 0x17e97, 0x1e53c, 0x1e53e, 0x1e53f, 0x1e595, 0x1e895, 0x1e995, 0x1f836, ...)
- 19: it held 3 or more before a fall in 1 fights only (0x3600, 0x7809, 0x7805, 0x33f0, 0x3550, 0x32e8, 0x3398, 0x1e522, 0x1ef3e, 0x780d, 0x1ff12, 0x1ffce, 0x1e8c6, 0x1f313, 0x1e53e, 0x1fb74, 0x67c1, 0x1ee44, 0x1ee74)
- 129: it held 3 or more before a fall in 0 fights only (0x3600, 0x1c08, 0x1c0a, 0x6bd5, 0x1b88, 0x32e8, 0xe2c9, 0x1a50, 0x1a52, 0x333a, 0x35a2, 0x1f810, 0x35a8, 0x3658, 0xe211, 0xe291, 0x1f197, 0x1fb95, 0x1a28, 0x1a2a, ...)
- 400: failed the turret test, and the core tests' limit was reached (0x1fe37, 0x1e8be, 0x1f812, 0x1f813, 0x1f820, 0x1f822, 0x1f83b, 0x1c75, 0x1f836, 0x86c, 0x930, 0x1aa8, 0x1bad, 0x66bd, 0x1e88a, 0x1e890, 0x1f196, 0x814, 0x91c, 0x6bde, ...)

The turret tests took 628050 frames, the core tests 1607291.

## The held-out fights

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit |
|---|---|---|---|---|---|---|---|---|---|---|
| 89547 | 1 | won | 126 | 1.1% | 0.0% | 0.0% | 5 / 3 / 0 / 2 | 21.4 | 5 | 0 |
| 90168 | 1 | won | 114 | 49.6% | 0.0% | 0.0% | 5 / 1 / 0 / 4 | 36.2 | 1 | 0 |
| 90595 | 1 | won | 114 | 50.0% | 0.0% | 0.0% | 5 / 1 / 0 / 4 | 14.3 | 3 | 1 |
| 91209 | 1 | won | 103 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 8.7 | 0 | 0 |
| 90956 | 1 | won | 110 | 0.3% | 0.0% | 0.0% | 5 / 0 / 0 / 5 | 47.8 | 2 | 2 |
| 93936 | 1 | won | 92 | 0.2% | 0.0% | 0.0% | 2 / 0 / 0 / 8 | 7.9 | 0 | 1 |
| 97374 | 1 | won | 106 | 49.9% | 0.0% | 0.0% | 4 / 1 / 0 / 5 | 46.0 | 2 | 4 |
| 1745 | 1 | won | 102 | 49.9% | 0.0% | 0.0% | 5 / 0 / 0 / 5 | 6.4 | 0 | 2 |
| 89507 | 1 | not won | 45 | 0.2% | 0.0% | 0.0% | 2 / 0 / 3 / 5 | 12.3 | 0 | 3 |
| 20499 | 1 | not won | 93 | 0.0% | 0.0% | 0.0% | 2 / 0 / 0 / 8 | 53.2 | 1 | 0 |
| 5263 | 1 | not won | 99 | 50.0% | 0.0% | 0.0% | 7 / 0 / 0 / 3 | 32.6 | 1 | 4 |

Every part that left in these fights:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| 89547 | 1 | 0x1ffc0 | turret | 4995 | 84.2 | 62 | emptied |
| 89547 | 1 | 0x1ffc0 | turret | 7053 | 119.0 | 100 | emptied |
| 89547 | 1 | 0x1f322 | turret | 2781 | 46.9 | 26160 | emptied |
| 89547 | 1 | 0x1f320 | turret | 2781 | 46.9 | 5 | emptied |
| 89547 | 1 | 0x1f320 | turret | 4128 | 69.6 | 5 | emptied |
| 89547 | 1 | 0x1f3ce | turret | 362 | 6.1 | 3 | emptied |
| 89547 | 1 | 0x1f3ce | turret | 4751 | 80.1 | 3 | emptied |
| 90168 | 1 | 0x1f3ce | turret | 792 | 13.4 | 3 | emptied |
| 90595 | 1 | 0x1f320 | turret | 4539 | 76.6 | 5 | emptied |
| 90595 | 1 | 0x1f320 | turret | 5182 | 87.4 | 5 | emptied |
| 90595 | 1 | 0x1f320 | turret | 5772 | 97.4 | 5 | emptied |
| 90956 | 1 | 0x1f3ce | turret | 450 | 7.6 | 3 | emptied |
| 90956 | 1 | 0x1f3ce | turret | 787 | 13.3 | 3 | emptied |
| 97374 | 1 | 0x1f3ce | turret | 648 | 10.9 | 3 | emptied |
| 97374 | 1 | 0x1f3ce | turret | 5905 | 99.6 | 3 | emptied |
| 20499 | 1 | 0x1fe20 | turret | 4679 | 78.9 | 5 | emptied |
| 5263 | 1 | 0x1f3ce | turret | 421 | 7.1 | 3 | emptied |

**Parts that never joined a fight that was won** (they may start from another value there): 0x1f3c0, 0x1fe22 in 89547; 0x1f3c0, 0x1ffc0, 0x1f322, 0x1f320 in 90168; 0x1fe20, 0x1ffc0, 0x1e8c0, 0x1fe22 in 90595; 0x1e5c0, 0x1f3c0, 0x1fe20, 0x1ffc0, 0x1e8c0, 0x1fe22, 0x1f322, 0x1f320, 0x1f3ce in 91209; 0x1f3c0, 0x1fe20, 0x1ffc0, 0x1fe22, 0x1f322 in 90956; 0x1e5c0, 0x1f3c0, 0x1fe20, 0x1ffc0, 0x1fe22, 0x1f322, 0x1f320, 0x1f3ce in 93936; 0x1e5c0, 0x1fe20, 0x1ffc0, 0x1e8c0, 0x1fe22 in 97374; 0x1e5c0, 0x1fe20, 0x1ffc0, 0x1e8c0, 0x1fe22 in 1745.

## Changing the health in the held-out wins

Frames from the savestate to the stage clear.

| Recording | Frame | Set to 1 | Lowered by 1 | Unchanged | Doubled | Set to 1, no shots |
|---|---|---|---|---|---|---|
| 89547 | 4807 | 5290 | 5386 | 5386 | none by 8000 | 5757 |
| 89547 | 7290 | 2492 | 2831 | 2873 | 2879 | 3180 |
| 90168 | 4571 | 5213 | 5213 | 4871 | none by 8000 | 5823 |
| 90168 | 6817 | 2649 | 2649 | 2649 | none by 8000 | 3019 |
| 90595 | 4586 | 5292 | 4523 | 5094 | none by 8000 | 5970 |
| 90595 | 6848 | 2976 | 2964 | 2832 | none by 8000 | 3481 |
| 91209 | 4363 | 4076 | 4076 | 4076 | 4076 | 6375 |
| 91209 | 6401 | 2038 | 2038 | 2038 | 2038 | 3704 |
| 90956 | 4495 | 5685 | 5685 | 5685 | 5685 | 5959 |
| 90956 | 6665 | 2170 | 3395 | 2170 | 3395 | 3789 |
| 93936 | 4140 | 4783 | 4783 | 4783 | 4783 | 6239 |
| 93936 | 5955 | 3118 | 3118 | 3118 | 3118 | 3349 |
| 97374 | 4414 | 5054 | 5066 | 4177 | none by 8000 | 6110 |
| 97374 | 6502 | 2076 | 2076 | 2089 | none by 8000 | 3125 |
| 1745 | 4345 | 5254 | 5308 | 4041 | none by 8000 | 6047 |
| 1745 | 6366 | 2020 | 2020 | 2020 | 2020 | 3389 |

## The held-out wins played without shots

51 parts left in these 8 games.

| Recording | Frames | Damage counted, by part | Destroyed | Gone | Still there | Not yet there |
|---|---|---|---|---|---|---|
| 89547 | 8000 | none | 0 | 5 | 0 | 5 |
| 90168 | 8000 | none | 0 | 6 | 0 | 4 |
| 90595 | 8000 | none | 0 | 4 | 0 | 6 |
| 91209 | 8000 | none | 0 | 1 | 0 | 9 |
| 90956 | 8000 | none | 0 | 3 | 0 | 7 |
| 93936 | 8000 | none | 0 | 5 | 0 | 5 |
| 97374 | 8000 | none | 0 | 1 | 0 | 9 |
| 1745 | 8000 | none | 0 | 3 | 0 | 7 |

When each part left:

| Part | Departures | Seconds after the entrance | Within 5 s of each other |
|---|---|---|---|
| 0x2d2 | 8 | 47.1 to 47.1 | yes |
| 0x1e5c0 | 2 | 12.2 to 12.5 | yes |
| 0x1e8c0 | 2 | 12.0 to 16.8 | yes |
| 0x1f320 | 13 | 20.0 to 132.6 | **no** |
| 0x1f322 | 1 | 72.6 to 72.6 | yes |
| 0x1f3ce | 17 | 12.0 to 124.8 | **no** |
| 0x1fe20 | 6 | 25.0 to 84.2 | **no** |
| 0x1fe22 | 2 | 72.6 to 72.6 | yes |

Every part that left in these games:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| 89547 | - | 0x1e5c0 | turret | 725 | 12.2 | 50 | emptied |
| 89547 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 89547 | - | 0x1fe20 | turret | 4304 | 72.6 | 5 | emptied |
| 89547 | - | 0x1fe22 | turret | 4304 | 72.6 | 26160 | emptied |
| 89547 | - | 0x1f3ce | turret | 717 | 12.1 | 3 | emptied |
| 89547 | - | 0x1f3ce | turret | 999 | 16.8 | 3 | emptied |
| 89547 | - | 0x1f3ce | turret | 1319 | 22.2 | 3 | emptied |
| 90168 | - | 0x1e5c0 | turret | 741 | 12.5 | 50 | emptied |
| 90168 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 90168 | - | 0x1fe20 | turret | 1483 | 25.0 | 5 | emptied |
| 90168 | - | 0x1fe20 | turret | 2128 | 35.9 | 5 | emptied |
| 90168 | - | 0x1fe20 | turret | 2757 | 46.5 | 5 | emptied |
| 90168 | - | 0x1fe20 | turret | 4991 | 84.2 | 5 | emptied |
| 90168 | - | 0x1fe22 | turret | 4304 | 72.6 | 26160 | emptied |
| 90168 | - | 0x1f320 | turret | 3791 | 63.9 | 5 | emptied |
| 90168 | - | 0x1f320 | turret | 4409 | 74.4 | 5 | emptied |
| 90168 | - | 0x1f3ce | turret | 3519 | 59.4 | 3 | emptied |
| 90168 | - | 0x1f3ce | turret | 4055 | 68.4 | 3 | emptied |
| 90168 | - | 0x1f3ce | turret | 4772 | 80.5 | 3 | emptied |
| 90168 | - | 0x1f3ce | turret | 5723 | 96.5 | 3 | emptied |
| 90595 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 90595 | - | 0x1fe20 | turret | 2794 | 47.1 | 5 | emptied |
| 90595 | - | 0x1f320 | turret | 1183 | 20.0 | 5 | emptied |
| 90595 | - | 0x1f320 | turret | 1729 | 29.2 | 5 | emptied |
| 90595 | - | 0x1f320 | turret | 3567 | 60.2 | 5 | emptied |
| 90595 | - | 0x1f3ce | turret | 1457 | 24.6 | 3 | emptied |
| 90595 | - | 0x1f3ce | turret | 2796 | 47.2 | 3 | emptied |
| 90595 | - | 0x1f3ce | turret | 3280 | 55.3 | 3 | emptied |
| 91209 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 90956 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 90956 | - | 0x1f320 | turret | 2794 | 47.1 | 5 | emptied |
| 90956 | - | 0x1f3ce | turret | 709 | 12.0 | 3 | emptied |
| 90956 | - | 0x1f3ce | turret | 1007 | 17.0 | 3 | emptied |
| 93936 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 93936 | - | 0x1e8c0 | turret | 709 | 12.0 | 50 | emptied |
| 93936 | - | 0x1e8c0 | turret | 999 | 16.8 | 50 | emptied |
| 93936 | - | 0x1f322 | turret | 4304 | 72.6 | 26160 | emptied |
| 93936 | - | 0x1f320 | turret | 4304 | 72.6 | 5 | emptied |
| 93936 | - | 0x1f320 | turret | 7155 | 120.7 | 5 | emptied |
| 93936 | - | 0x1f320 | turret | 7864 | 132.6 | 5 | emptied |
| 93936 | - | 0x1f3ce | turret | 7402 | 124.8 | 3 | emptied |
| 97374 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 1745 | - | 0x2d2 | core | 2794 | 47.1 | 3 | emptied |
| 1745 | - | 0x1f320 | turret | 3511 | 59.2 | 5 | emptied |
| 1745 | - | 0x1f320 | turret | 4587 | 77.4 | 5 | emptied |
| 1745 | - | 0x1f320 | turret | 6668 | 112.5 | 5 | emptied |
| 1745 | - | 0x1f320 | turret | 7524 | 126.9 | 5 | emptied |
| 1745 | - | 0x1f3ce | turret | 2295 | 38.7 | 3 | emptied |
| 1745 | - | 0x1f3ce | turret | 3195 | 53.9 | 3 | emptied |
| 1745 | - | 0x1f3ce | turret | 4313 | 72.7 | 3 | emptied |
| 1745 | - | 0x1f3ce | turret | 4832 | 81.5 | 3 | emptied |

## What agents leave

40 different agent games replayed, 40 reach the boss, 2 left out.

Core left at the end: least 0.0%, median 0.0%, most 100.0%.

Damage done: least 0.0%, median 0.0%, most 0.2%.

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit |
|---|---|---|---|---|---|---|---|---|---|---|
| agent/000 | 1 | not won | 58 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 9.1 | 0 | 0 |
| agent/001 | 1 | not won | 36 | 0.0% | 33.3% | 33.3% | 1 / 0 / 1 / 8 | 6.6 | 0 | 0 |
| agent/002 | 1 | not won | 48 | 0.0% | 66.7% | 66.7% | 0 / 1 / 4 / 5 | 12.6 | 0 | 0 |
| agent/003 | 1 | not won | 49 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 14.9 | 0 | 0 |
| agent/004 | 1 | not won | 53 | 0.0% | 0.0% | 0.0% | 2 / 0 / 1 / 7 | 19.5 | 2 | 0 |
| agent/005 | 1 | not won | 32 | 0.1% | 66.7% | 66.7% | 2 / 0 / 1 / 7 | 10.9 | 0 | 0 |
| agent/006 | 1 | not won | 44 | 0.1% | 0.0% | 0.0% | 2 / 1 / 2 / 5 | 13.9 | 2 | 0 |
| agent/007 | 1 | not won | 54 | 0.1% | 0.0% | 0.0% | 2 / 0 / 4 / 4 | 10.0 | 0 | 1 |
| agent/008 | 1 | not won | 20 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 9 | 19.7 | 0 | 0 |
| agent/009 | 1 | not won | 25 | 0.0% | 100.0% | 100.0% | 1 / 0 / 1 / 8 | 24.7 | 0 | 0 |
| agent/010 | 1 | not won | 36 | 0.0% | 66.7% | 66.7% | 1 / 2 / 1 / 6 | 36.4 | 0 | 0 |
| agent/011 | 1 | not won | 35 | 0.0% | 33.3% | 33.3% | 1 / 0 / 1 / 8 | 6.4 | 0 | 0 |
| agent/012 | 1 | not won | 21 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 9 | 20.8 | 0 | 0 |
| agent/013 | 1 | not won | 38 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 6.3 | 0 | 0 |
| agent/014 | 1 | not won | 44 | 0.0% | 0.0% | 0.0% | 2 / 1 / 2 / 5 | 6.7 | 1 | 0 |
| agent/015 | 1 | not won | 64 | 0.1% | 0.0% | 0.0% | 4 / 0 / 0 / 6 | 10.8 | 2 | 0 |
| agent/016 | 1 | not won | 29 | 0.0% | 66.7% | 66.7% | 1 / 0 / 2 / 7 | 1.9 | 0 | 0 |
| agent/017 | 1 | not won | 39 | 0.1% | 0.0% | 0.0% | 4 / 0 / 2 / 4 | 7.9 | 0 | 0 |
| agent/019 | 1 | not won | 44 | 0.0% | 0.0% | 0.0% | 3 / 1 / 0 / 6 | 10.4 | 2 | 0 |
| agent/020 | 1 | not won | 46 | 0.1% | 0.0% | 0.0% | 2 / 0 / 0 / 8 | 13.3 | 0 | 1 |
| agent/021 | 1 | not won | 36 | 0.1% | 0.0% | 0.0% | 3 / 1 / 0 / 6 | 7.8 | 1 | 0 |
| agent/022 | 1 | not won | 33 | 0.0% | 33.3% | 33.3% | 1 / 1 / 1 / 7 | 6.9 | 0 | 0 |
| agent/023 | 1 | not won | 51 | 0.0% | 0.0% | 0.0% | 1 / 0 / 2 / 7 | 8.0 | 0 | 0 |
| agent/024 | 1 | not won | 56 | 0.1% | 0.0% | 0.0% | 2 / 1 / 0 / 7 | 8.6 | 1 | 1 |
| agent/025 | 1 | not won | 74 | 0.1% | 0.0% | 0.0% | 4 / 2 / 0 / 4 | 30.8 | 2 | 0 |
| agent/026 | 1 | not won | 49 | 0.0% | 0.0% | 0.0% | 2 / 0 / 1 / 7 | 13.4 | 0 | 0 |
| agent/027 | 1 | not won | 42 | 0.0% | 0.0% | 0.0% | 1 / 1 / 4 / 4 | 7.9 | 1 | 0 |
| agent/028 | 1 | not won | 26 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 9 | 26.2 | 0 | 0 |
| agent/029 | 1 | not won | 56 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 12.9 | 0 | 0 |
| agent/030 | 1 | not won | 62 | 0.0% | 0.0% | 0.0% | 1 / 0 / 1 / 8 | 5.7 | 0 | 0 |
| agent/031 | 1 | not won | 66 | 0.0% | 0.0% | 0.0% | 2 / 0 / 0 / 8 | 6.7 | 0 | 0 |
| agent/032 | 1 | not won | 60 | 0.1% | 0.0% | 0.0% | 2 / 2 / 0 / 6 | 11.8 | 2 | 0 |
| agent/033 | 1 | not won | 60 | 0.0% | 0.0% | 0.0% | 3 / 0 / 0 / 7 | 9.4 | 1 | 0 |
| agent/035 | 1 | not won | 31 | 0.0% | 66.7% | 66.7% | 1 / 0 / 1 / 8 | 0.7 | 0 | 0 |
| agent/036 | 1 | not won | 28 | 0.0% | 66.7% | 66.7% | 0 / 1 / 1 / 8 | 28.3 | 1 | 0 |
| agent/037 | 1 | not won | 33 | 0.2% | 33.3% | 33.3% | 1 / 0 / 1 / 8 | 14.2 | 0 | 0 |
| agent/038 | 1 | not won | 33 | 0.0% | 33.3% | 33.3% | 0 / 0 / 2 / 8 | 13.7 | 0 | 0 |
| agent/039 | 1 | not won | 39 | 0.0% | 33.3% | 33.3% | 2 / 0 / 1 / 7 | 12.5 | 0 | 0 |
| agent/040 | 1 | not won | 39 | 0.0% | 33.3% | 33.3% | 1 / 0 / 2 / 7 | 8.0 | 1 | 0 |
| agent/041 | 1 | not won | 71 | 0.0% | 0.0% | 0.0% | 2 / 2 / 0 / 6 | 26.2 | 3 | 0 |

Every part that left in these games:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| agent/002 | 1 | 0x2d2 | core | 2589 | 43.7 | 2 | emptied |
| agent/004 | 1 | 0x1f3ce | turret | 371 | 6.3 | 3 | emptied |
| agent/004 | 1 | 0x1f3ce | turret | 2688 | 45.3 | 3 | emptied |
| agent/006 | 1 | 0x1f3ce | turret | 390 | 6.6 | 3 | emptied |
| agent/006 | 1 | 0x1f3ce | turret | 2440 | 41.2 | 3 | emptied |
| agent/010 | 1 | 0x1e5c0 | turret | 782 | 13.2 | 50 | emptied |
| agent/010 | 1 | 0x1e8c0 | turret | 508 | 8.6 | 50 | emptied |
| agent/014 | 1 | 0x1f3ce | turret | 659 | 11.1 | 3 | emptied |
| agent/015 | 1 | 0x1f3ce | turret | 512 | 8.6 | 3 | emptied |
| agent/015 | 1 | 0x1f3ce | turret | 802 | 13.5 | 3 | emptied |
| agent/019 | 1 | 0x1f320 | turret | 2036 | 34.3 | 5 | emptied |
| agent/019 | 1 | 0x1f3ce | turret | 728 | 12.3 | 3 | emptied |
| agent/021 | 1 | 0x1f3ce | turret | 794 | 13.4 | 3 | emptied |
| agent/022 | 1 | 0x1e8c0 | turret | 802 | 13.5 | 50 | emptied |
| agent/024 | 1 | 0x1e8c0 | turret | 714 | 12.0 | 10 | emptied |
| agent/025 | 1 | 0x1fe20 | turret | 3231 | 54.5 | 5 | emptied |
| agent/025 | 1 | 0x1fe22 | turret | 3231 | 54.5 | 26160 | emptied |
| agent/027 | 1 | 0x1f3ce | turret | 336 | 5.7 | 3 | emptied |
| agent/032 | 1 | 0x1f322 | turret | 3099 | 52.3 | 26160 | emptied |
| agent/032 | 1 | 0x1f320 | turret | 3099 | 52.3 | 5 | emptied |
| agent/033 | 1 | 0x1f3ce | turret | 365 | 6.2 | 3 | emptied |
| agent/036 | 1 | 0x1f3ce | turret | 354 | 6.0 | 3 | emptied |
| agent/040 | 1 | 0x1f3ce | turret | 693 | 11.7 | 3 | emptied |
| agent/041 | 1 | 0x1f320 | turret | 2589 | 43.7 | 5 | emptied |
| agent/041 | 1 | 0x1f3ce | turret | 461 | 7.8 | 3 | emptied |
| agent/041 | 1 | 0x1f3ce | turret | 689 | 11.6 | 3 | emptied |

## Later bosses

The first boss's readout on the next boss:

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit | Follows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 90068 | 2 | won | 40 | 0.6% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 3.8 | 0 | 1 | False |
| 90491 | 2 | won | 47 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 47.2 | 0 | 0 | False |
| 31818 | 2 | won | 42 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 41.8 | 0 | 0 | False |
| 91209 | 2 | won | 42 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 42.0 | 0 | 0 | False |

No part left there.

A search of its own for the next boss:

First pass: 15 windows used, 11 dropped because the ship was hit, 596 numbers fit, 419 tested, 553 untested.

| Offset | Bytes | Order | With shots it | Windows with shots | Without | Refills | Dies at the next hit | Frames to the clear, lowered by 1 to set to 1 | A part |
|---|---|---|---|---|---|---|---|---|---|
| 0x1c7be | 4 | be-swap16 | falls | 12 | 0 | 1 | 0 of 2 | 1399 to 1399; 1592 to 1592 | no |
| 0x1c7c0 | 2 | le | falls | 11 | 0 | 1 | 2 of 2 | 1399 to 2840; 1592 to 1592 | yes |
| 0xf7ae | 1 | - | rises | 8 | 0 | 1 | 0 of 2 | 2028 to 2028; 2498 to 2498 | no |
| 0x325c | 2 | le | rises | 6 | 0 | 2 | 0 of 2 | 2199 to 2199; 1301 to 1301 | no |
| 0x1c7b4 | 1 | - | falls | 5 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x3259 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | 2183 to 4158; 1242 to 1242 | no |
| 0x3261 | 1 | - | rises | 5 | 0 | 2 | 0 of 2 | 1619 to 1619; 1242 to 1242 | no |
| 0x3264 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | 4158 to 4158; 1242 to 1242 | no |
| 0x3265 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | 4158 to 4086; 1242 to 1222 | no |
| 0x3268 | 1 | - | rises | 5 | 0 | 2 | 0 of 2 | 3036 to 4146; 1242 to 1242 | no |
| 0x3281 | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | 2175 to 2175; 1234 to 1234 | no |
| 0xe59f | 1 | - | falls | 5 | 0 | 2 | 0 of 2 | 4158 to 4158; 1242 to 1242 | no |
| 0x3264 | 2 | le | rises | 5 | 0 | 2 | 0 of 2 | 4158 to 4158; 1242 to 1242 | no |
| 0x8f7 | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 424 to 424; 1471 to 1471 | no |
| 0x19cd | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 1810 to 1810; 2009 to 3072 | no |
| 0x1ab5 | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 1037 to 1037; 1156 to 1156 | no |
| 0x1abd | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 1037 to 1037; 1278 to 1278 | no |
| 0x2fa1 | 1 | - | rises | 5 | 0 | 3 | 0 of 2 | 2093 to 2093; 755 to 755 | no |
| 0x3258 | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 2214 to 2214; 1316 to 1316 | no |
| 0x3262 | 1 | - | rises | 5 | 0 | 3 | 0 of 2 | 2214 to 2214; 2151 to 3214 | no |
| 0x3266 | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 2214 to 2214; 2151 to 3334 | no |
| 0x3278 | 1 | - | rises | 5 | 0 | 3 | 0 of 2 | 1619 to 1619; 1242 to 1242 | no |
| 0x1e4bb | 1 | - | falls | 5 | 0 | 3 | 0 of 2 | 1096 to 1096; 2509 to 3692 | no |
| 0x3278 | 2 | le | rises | 5 | 0 | 3 | 0 of 2 | 2214 to 2214; 1316 to 1316 | no |
| 0x1cbc0 | 2 | le | falls | 4 | 0 | 0 | 1 of 2 | 818 to 818; 1502 to 1502 | no |
| 0x74c | 1 | - | rises | 4 | 0 | 1 | 0 of 2 | 580 to 580; 616 to 616 | no |
| 0x7fc | 1 | - | rises | 4 | 0 | 1 | 0 of 2 | 556 to 556; 736 to 736 | no |
| 0x1c602 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 8000; 8000 to 8000 | no |
| 0x1c603 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 5055; 8000 to 5055 | yes |
| 0x1c605 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c606 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 8000; 8000 to 8000 | no |
| 0x1c607 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 8000; 8000 to 8000 | no |
| 0x1c609 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 8000 to 8000 | no |
| 0x1c60b | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 8000; 8000 to 8000 | no |
| 0x1c630 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 8000 to 8000; 8000 to 1604 | no |
| 0x1c684 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c686 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c687 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c692 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c6a2 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c6b4 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | 1411 to 1411; 1604 to 1604 | no |
| 0x1c6b5 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c702 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c703 | 1 | - | falls | 4 | 0 | 1 | a copy of 0x1c603 | not run | no |
| 0x1c705 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c709 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c70b | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c730 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c784 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c786 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c787 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c78a | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c792 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c7a2 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c7b5 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb86 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x802 | 1 | - | rises | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1a65 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1b2d | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1b35 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e2d | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x3258 | 1 | - | rises | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0xf479 | 1 | - | rises | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0xf4a9 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c690 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c733 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb09 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e007 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f768 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f769 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f8c | 2 | le | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f98 | 2 | le | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cfba | 4 | be-swap16 | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e090 | 4 | be-swap16 | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e438 | 4 | be-swap16 | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x1fd90 | 4 | be-swap16 | falls | 4 | 0 | 2 | 0 of 2 | not run | no |
| 0x8aa | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x8ac | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x8ff | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x983 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x9ff | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x19a5 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1a95 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1c4d | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1c88 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1d54 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x2f87 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3261 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3262 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3264 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3265 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3266 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3268 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3278 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3280 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3281 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf331 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf401 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf401 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf411 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf431 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf4d9 | 1 | - | rises | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf4f9 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0xf5d1 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x17f85 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1eb09 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x1eb8e | 4 | be-swap16 | falls | 4 | 0 | 3 | 0 of 2 | not run | no |
| 0x3290 | 1 | - | falls | 3 | 0 | 0 | 0 of 2 | not run | no |
| 0xf2a9 | 1 | - | rises | 3 | 0 | 0 | 0 of 2 | not run | no |
| 0x77e | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x7fa | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x90a | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x92e | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x930 | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0xa90 | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0xaa0 | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0xaa4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0xab6 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0xabc | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1a1d | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c9d | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cb0 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c640 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c642 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c643 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c70a | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c906 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1c90a | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cb0a | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc02 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc03 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc05 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc06 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc07 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc09 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc0b | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc30 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1cc33 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc86 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc8c | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cca2 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ccb4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ccb5 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd86 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd8c | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd02 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd03 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd05 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd0b | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd30 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1dd6c | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd6e | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd86 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dd92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dda2 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ddb4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ddb5 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de02 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de03 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de05 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de06 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de09 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de30 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de33 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de86 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1de87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1de92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1dea2 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1deb4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1deb5 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e08a | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e090 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1e0b6 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb02 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb03 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb05 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb06 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb30 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb67 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb68 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb6c | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb6e | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eb92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1eba2 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ebb4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1ebb5 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1f084 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1f086 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1f087 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1f092 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1f609 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb02 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb03 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb05 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb06 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb09 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb0b | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb30 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1fb84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb86 | 1 | - | falls | 3 | 0 | 1 | 1 of 2 | not run | no |
| 0x1fb87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fb92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fba2 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fbb4 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fbb5 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fd84 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fd86 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fd87 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1fd92 | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cc8e | 4 | be-swap16 | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1cd8e | 4 | be-swap16 | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x1f1be | 4 | be-swap16 | falls | 3 | 0 | 1 | 0 of 2 | not run | no |
| 0x776 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x778 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x77e | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x854 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x8d6 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x8d8 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x902 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x904 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x988 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa07 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa64 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa74 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1a45 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1d85 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e40 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x2fc3 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xf389 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xf4d9 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xf559 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f75 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f8c | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f8d | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x17f90 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c884 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c886 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c887 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c890 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c902 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c903 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c907 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c930 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c984 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c986 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c987 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c98a | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c992 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c9a2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c9b4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1c9b5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca02 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca03 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca05 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca06 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca09 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca0b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca30 | 1 | - | falls | 3 | 0 | 2 | 1 of 2 | not run | no |
| 0x1ca33 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca84 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca86 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca87 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca92 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1caa2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cab4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cab5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb02 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb03 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb06 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb07 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb0b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb30 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb84 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb86 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb87 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb92 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cba2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cbb4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cbb5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd02 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd03 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd05 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd06 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd07 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd09 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd0b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd30 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cd33 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cda2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cdb4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cdb5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf02 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf03 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf06 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf07 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf09 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf0b | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf30 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cf33 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cfa2 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cfb4 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cfb5 | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1dd09 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1de0b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e002 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e003 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e005 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e006 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e009 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e00b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e030 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e033 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e037 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e065 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e084 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e086 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e087 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e08e | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e092 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e0a2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e0b4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e0b5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e86c | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e86e | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1eb0b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1eb87 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ed37 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1edb6 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f10a | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f569 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f702 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f703 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f705 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f707 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f70b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f730 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f784 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f786 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f787 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f792 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f7a2 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f7b4 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f7b5 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1fb33 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa32 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e004 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e008 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e00a | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e086 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f704 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f70a | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f786 | 2 | le | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa60 | 4 | be-swap16 | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xa8c | 4 | be-swap16 | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xac0 | 4 | be-swap16 | rises | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1ca8e | 4 | be-swap16 | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1cb8e | 4 | be-swap16 | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1e868 | 4 | be-swap16 | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0x1f78e | 4 | be-swap16 | falls | 3 | 0 | 2 | 0 of 2 | not run | no |
| 0xed | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x4b6 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x4b8 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x4be | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x616 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x618 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x69c | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x6c8 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x752 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x778 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x828 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x8d8 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x9f0 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x9f4 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa06 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa07 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa3f | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa4a | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa5f | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa62 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa6b | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa76 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa78 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa8a | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xaaa | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1a6d | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1af8 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x349d | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xf2d7 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xf489 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xf4a9 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xf599 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x17f98 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x17f99 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1c805 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1c905 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1c933 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1ca07 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1cb05 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1cb33 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1cf05 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1cf09 | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1e509 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1ed8e | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1f733 | 1 | - | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1f708 | 2 | le | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0xa94 | 4 | be-swap16 | rises | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1dd8e | 4 | be-swap16 | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1de8e | 4 | be-swap16 | falls | 3 | 0 | 3 | 0 of 2 | not run | no |
| 0x1fb8e | 4 | be-swap16 | falls | 3 | 0 | 3 | 0 of 2 | not run | no |

**Untested, so parts may be missing:**

- 32: it held 3 or more before a fall in 1 fights only (0x1e0bb, 0x1bd4, 0x1ca3a, 0x1dd61, 0x1e061, 0x1d54, 0x1d39, 0x1c861, 0x1cabb, 0x1c73a, 0x1dea6, 0x1e03b, 0x8b2, 0x94f, 0x9d3, 0x66bd, 0xe569, 0x1c8a6, 0x1c8bb, 0x1c9a6, ...)
- 144: it held 3 or more before a fall in 0 fights only (0xd6, 0xe259, 0x1ca0, 0xda, 0xe241, 0x1cb61, 0x1ae4, 0x1ae8, 0x66c9, 0x66cd, 0x1c634, 0x1c693, 0x1c6a6, 0x1c6bb, 0x1c6d0, 0x1c734, 0x1c793, 0x1c7a6, 0x1c7d0, 0xda, ...)
- 377: failed the turret test, and the core tests' limit was reached (0x1c6b5, 0x1c702, 0x1c705, 0x1c709, 0x1c70b, 0x1c730, 0x1c784, 0x1c786, 0x1c787, 0x1c78a, 0x1c792, 0x1c7a2, 0x1c7b5, 0x1eb86, 0x802, 0x1a65, 0x1b2d, 0x1b35, 0x1e2d, 0x3258, ...)

The turret tests took 396264 frames, the core tests 435132.

| Offset in work RAM | Kind | Bytes | Order | Reads as | Starting value, in fights | Largest usual hit | Points when destroyed | Marker while in the fight | Fights without shots: its counter is |
|---|---|---|---|---|---|---|---|---|---|
| 0x1c7c0 | turret | 2 | le | health left | 900 in 1, 1100 in 1 | 34 | 1000 within 1 frames | - | never there in 2 |
| 0x1c603 | core | 1 | - | health left | 40 in 2 | 40 | not known | - | cleared in 2 |

**Starting value not the same in every fight: 0x1c7c0.** Where it is another one, the part never joins.

Parts whose points aren't known, so that a kill and a departure are told apart by the size of the last fall: 0x1c603. A bomb that kills one reads as leaving.

On the next boss's test fights (4 states, 17 windows): kills_sooner 2, falls_without_shots 0.1176, falls_with_shots 0.1176, wins_emptied 2, leaving_counted 2.

The first boss's readout on the older recordings:

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit | Follows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| older/20261206T005248Z-14083-0013 | 1 | won | 59 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 59.2 | 0 | 0 | False |
| older/20261206T005248Z-14083-0013 | 2 | not won | 38 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 37.9 | 0 | 0 | None |
| older/20261209T223006Z-29928-0000 | 3 | won | 54 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 54.2 | 0 | 0 | False |
| older/20261209T223006Z-29928-0000 | 4 | not won | 94 | 0.6% | 100.0% | 100.0% | 3 / 0 / 0 / 7 | 20.9 | 0 | 8 | None |
| older/20261209T223805Z-29928-0002 | 5 | won | 61 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 61.0 | 0 | 0 | False |
| older/20261209T223805Z-29928-0002 | 7 | not won | 32 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 32.3 | 0 | 0 | None |
| older/20261209T224306Z-29928-0003 | 7 | not won | 49 | 0.1% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 0.0 | 0 | 1 | None |
| older/20261209T224306Z-29928-0003 | 7 | won | 73 | 0.1% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 4.4 | 0 | 1 | False |
| older/20261210T131215Z-24107-0001 | 1 | won | 72 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 72.0 | 0 | 0 | False |
| older/20261210T131215Z-24107-0001 | 2 | won | 44 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 43.7 | 0 | 0 | False |
| older/20261210T131215Z-24107-0001 | 3 | not won | 32 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 5.4 | 0 | 0 | None |
| older/20261210T131717Z-24107-0002 | 3 | won | 73 | 0.0% | 100.0% | 100.0% | 2 / 0 / 0 / 8 | 73.3 | 2 | 0 | False |
| older/20261210T131717Z-24107-0002 | 4 | won | 107 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 5.1 | 0 | 0 | False |
| older/20261210T132217Z-24107-0003 | 5 | won | 94 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 94.1 | 1 | 0 | False |
| older/20261210T132217Z-24107-0003 | 1 | won | 34 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 34.4 | 0 | 0 | False |
| older/20261210T132717Z-24107-0004 | 2 | won | 46 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 45.7 | 0 | 0 | False |
| older/20261210T132717Z-24107-0004 | 3 | won | 52 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 52.1 | 0 | 0 | False |
| older/20261210T132717Z-24107-0004 | 4 | not won | 55 | 0.0% | 100.0% | 100.0% | 1 / 0 / 0 / 9 | 14.8 | 0 | 0 | None |
| older/20261210T133217Z-24107-0005 | 4 | won | 25 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 25.2 | 0 | 0 | False |
| older/20261210T133217Z-24107-0005 | 5 | not won | 68 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 67.7 | 0 | 0 | None |
| older/20261210T133217Z-24107-0005 | 1 | won | 78 | 0.0% | 0.0% | 0.0% | 3 / 0 / 0 / 7 | 19.6 | 0 | 0 | True |
| older/20261210T133717Z-24107-0006 | 2 | won | 40 | 0.0% | 100.0% | 100.0% | 0 / 1 / 0 / 9 | 39.8 | 1 | 0 | False |
| older/20261210T133717Z-24107-0006 | 3 | won | 26 | 0.0% | 100.0% | 100.0% | 2 / 0 / 0 / 8 | 1.7 | 0 | 0 | False |
| older/20261210T133717Z-24107-0006 | 4 | won | 77 | 49.3% | 100.0% | 100.0% | 2 / 0 / 0 / 8 | 7.9 | 0 | 0 | False |
| older/20261210T134217Z-24107-0007 | 5 | won | 61 | 0.0% | 100.0% | 100.0% | 0 / 1 / 0 / 9 | 60.7 | 0 | 0 | False |
| older/20261210T134217Z-24107-0007 | 7 | not won | 34 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 9 | 34.1 | 0 | 0 | None |
| older/20261210T134717Z-24107-0008 | 7 | not won | 25 | 0.3% | 100.0% | 100.0% | 2 / 0 / 0 / 8 | 18.8 | 0 | 3 | None |
| older/20261210T134717Z-24107-0008 | 7 | won | 72 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 71.7 | 0 | 0 | False |
| older/20261210T180932Z-24107-0010 | 1 | won | 54 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 54.5 | 0 | 0 | False |
| older/20261210T180932Z-24107-0010 | 2 | won | 41 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 41.2 | 0 | 0 | False |
| older/20261210T180932Z-24107-0010 | 3 | not won | 24 | 0.0% | 100.0% | 100.0% | 1 / 1 / 0 / 8 | 1.5 | 1 | 0 | None |
| older/20261210T181544Z-24107-0011 | 3 | won | 15 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 15.2 | 0 | 0 | False |
| older/20261210T181544Z-24107-0011 | 1 | won | 71 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 70.8 | 0 | 0 | False |
| older/20261210T181544Z-24107-0011 | 2 | not won | 66 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 9 | 9.0 | 0 | 0 | None |
| older/20261210T182044Z-24107-0012 | 2 | won | 36 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 35.6 | 0 | 0 | False |
| older/20261210T182044Z-24107-0012 | 3 | won | 47 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 46.7 | 0 | 0 | False |
| older/20261216T184939Z-30393-0001 | 1 | won | 56 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 55.8 | 0 | 0 | False |
| older/20261216T185235Z-30393-0002 | 1 | won | 56 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 55.7 | 0 | 0 | False |
| older/20261216T185235Z-30393-0002 | 2 | not won | 23 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 10 | 23.5 | 0 | 0 | None |

Every part that left there:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| older/20261210T131717Z-24107-0002 | 3 | 0x1f320 | turret | 3107 | 52.4 | 5 | emptied |
| older/20261210T131717Z-24107-0002 | 3 | 0x1f3ce | turret | 3474 | 58.6 | 3 | emptied |
| older/20261210T132217Z-24107-0003 | 5 | 0x1f3ce | turret | 1166 | 19.7 | 3 | emptied |
| older/20261210T133717Z-24107-0006 | 2 | 0x1f3ce | turret | 1730 | 29.2 | 3 | emptied |
| older/20261210T134217Z-24107-0007 | 5 | 0x1ffc0 | turret | 1164 | 19.6 | 300 | emptied |
| older/20261210T180932Z-24107-0010 | 3 | 0x1f3ce | turret | 656 | 11.1 | 3 | emptied |

0 older recordings left out.

## The picture test

*Added by hand after the run:* the pass comes from the boss's death being counted, and the signal isn't shown to measure damage. See "The picture signal" in the Notes.

**Usable**, by the rule in plan.md. Settings, from the search set: {'filled': 0.5, 'flat': 1.2818350480688143, 'level': 96, 'rate': 0.09933866740681829, 'weight': 0.0}.

| Recording | Result | Signal's total | Seconds since the boss entered | Points since then |
|---|---|---|---|---|
| 89547 | won | 54425.0 | 126 | 42600 |
| 90168 | won | 51959.0 | 114 | 50000 |
| 90595 | won | 41157.0 | 114 | 49000 |
| 91209 | won | 47118.0 | 103 | 50800 |
| 90956 | won | 42040.0 | 110 | 48200 |
| 93936 | won | 39769.0 | 92 | 47200 |
| 97374 | won | 49752.0 | 106 | 49200 |
| 1745 | won | 45683.0 | 102 | 46200 |
| 89507 | not won | 7221.0 | 45 | 24200 |
| 20499 | not won | 37071.0 | 93 | 38000 |
| 5263 | not won | 36423.0 | 99 | 37000 |

## Checks

- checks.check_leaving (table): a part that leaves is never damage and a hit always is: on the made-up game the damage counted equals what the hits took, with turrets that roll away with any health left, hits of any size and a misleading byte beside the core, and with a boss that flies off itself; and each state change of a part; 22 courses; 15 fights in which 35 turrets left, 24 more in which 12 left with one hit's health, 15 without shots; hits never seen before, with a misleading byte as marker too; the boss flying off in 2 fights without shots and 14 with
- checks.check_memory (table): every number format reads and writes what Python's struct does, including a 68000's RAM kept as the host's words; 192 numbers in 7 formats
- checks.check_rule (table): each row of plan.md's two rules, and the values either side of each bar; 50 cases
- checks.check_search (Hypothesis): on a made-up game the search keeps exactly the real health numbers, tells core from turret, and keeps nothing when there are none: in every width, byte order and direction, filled in late, in 13 parts, and with an address that moves; 22 games, 7 of them with no health number; one with 13 parts; one whose health moves, reported as such
- checks.check_split (table): no held-out recording opens before the frozen file is there and matches its hash; 5 refusals, 2 openings
- checks.check_store (table): finished items are kept and not made again, and the memory, disk and time limits stop a run after the item that crossed them; 5 stops, 5 items kept
- checks.check_windows (replay): on the real game: both arms start from equal memory, a state and its inputs always give the same memory, what is written to a savestate reads back, and the arms differ once shots are removed; 8 states; 0 of them go on differently from the recording after a load (P3: counted, and still used)

## Deviations from the plan

- The plan says the run reports it when the boss's addresses differ between fights. This run didn't, because the code looks for
  that only when no address passes, and ten did. The tables above point to it all the same (see Notes). The outcome would be
  "not found" either way.

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `UV_OFFLINE=1` it fails rather than download a package that isn't cached. The inputs' places are in src/gunbird.py (`PATHS`).

Expected wall clock: about 112 min.
Tolerances (plan.md): `kills_sooner: 1`; `falls_without_shots: 0.01`; `falls_with_shots: 0.02`; `wins_emptied: 0`; `losses_not_emptied: 0`; `leaving_counted: 0`; `pixel_rate_without_shots: 0.02`; `pixel_losses_below: 0`; `pixel_longest_flat_s: 1`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

**Written after the fact.** These notes interpret the run and change no outcome. They were checked only against what the run itself
saved (the tables above and its stored search data), without a new run. So they are leads, not findings.

"Not found" means that none of the addresses tested follows the fight. It doesn't mean that Gunbird has no boss health in memory, nor
that no fixed address could hold it: of the 1,050 numbers that fit, 598 were never tested, and 400 more failed the turret test and
never got the core test.

**The bars behind the outcome:**

- *Missed:* `kills_sooner` (2 of 16 savestates, 13 needed), `falls_with_shots` (0.24, 0.5 needed) and `losses_not_emptied` (0 of 3, all 3 needed).
- *Met, but showing nothing:*
  - `wins_emptied` (8 of 8). The "core", 0x2d2, also reads 0 at the end of all three fights that weren't won, so it can't tell a win from a loss.
  - `leaving_counted` (0). It holds for these ten addresses only, not for the boss's real parts.

**The picture signal is "usable" by the rule, but don't use it as a measure of damage.**

- The rule was fixed before the run, so the outcome stands. But the three fights not won end below every win only because a win's total runs
  past the kill, and so includes the boss's death.
- The review of these results showed this after the run. The reviewer replayed the 11 held-out fights, took the kill as the frame that pays
  10,000 points, and split the run's saved picture signal there. `run.sh` doesn't make these numbers:

| Recording | Result | Signal's total | Total before the kill | Points | Points before the kill |
|---|---|---|---|---|---|
| 93936 | won | 39,769 | 35,569 | 47,200 | 37,200 |
| 90595 | won | 41,157 | 36,621 | 49,000 | 39,000 |
| 90956 | won | 42,040 | 37,818 | 48,200 | 38,000 |
| 1745 | won | 45,683 | 41,051 | 46,200 | 36,000 |
| 91209 | won | 47,118 | 43,181 | 50,800 | 40,800 |
| 97374 | won | 49,752 | 45,289 | 49,200 | 39,000 |
| 90168 | won | 51,959 | 47,851 | 50,000 | 40,000 |
| 89547 | won | 54,425 | 49,933 | 42,600 | 32,400 |
| 20499 | not won | 37,071 | - | 38,000 | - |
| 5263 | not won | 36,423 | - | 37,000 | - |
| 89507 | not won | 7,221 | - | 24,200 | - |

- Up to the kill, `pixel_losses_below` would be 1 of 3, and the bar (all 3) would be missed. About 3,900 to 4,600 of each win's total comes
  after the kill, more than the whole margin over the highest fight not won (2,698).
- So the signal doesn't show that a lost fight was further from winning than a won one. Points don't either: they separate the fights only
  with the points paid at the kill.
- With the death counted, that bar is met narrowly: the lowest win ends 7% above the highest fight not won, with 8 wins and 3 others. The
  other two bars aren't close (0.124 where 0.2 is allowed, 1.8 s where 15 s is).
- The chosen weight is 0, so only the hit flashes count, not lasting changes.

**A stage clear alone doesn't prove a kill.** With the readout set to 1 and no shots fired, the stage still cleared from all 16 savestates,
after 3,019 to 6,375 frames. So the plan's question, whether the boss dies unaided, can't be answered from the clear. The eight held-out wins
were kills: in the reviewer's replay each has the 10,000-point payment.

**Reading 1: 0x2d2, the "core of 3", counts the parts left in the first phase, and isn't health.**

- *For:* in the five search fights it falls from 3 to 0 in steps of 1, 15 falls in all. Each comes on the very frame in which 6,000
  points are paid. That fits three large parts being destroyed.
- *For:* without shots it goes from 3 to 0 in one step, at the same moment (frame 2,794, 47.1 s) in all 8 held-out games. That fits a phase that times out.
- *For:* it reads 0 at the end of all 11 held-out fights, lost ones too, so the fight goes on after it is empty.
- *Not shown:* that the three things counted are turrets, or which ones; and whether points are paid at the time-out, since the run
  didn't save the score there.
- *What follows if it holds:* "Core left" says nothing about the boss's health, for the agents' games either.
- *A follow-up would need to:* find the three parts' own health (reading 2), set one to 1 and see 0x2d2 fall by 1 when that part dies;
  and set 0x2d2 itself to 0 and see the next phase start with the parts alive.

**Reading 2: the game keeps each enemy in a record that lands in another slot each fight, with its health at a fixed place in it.**

- *For:* 0x1e5c0, 0x1e8c0, 0x1f3c0 and 0x1ffc0, and the second boss's 0x1c7c0, all end in 0xc0 and are read as 2 bytes. Each passed the
  turret test in every state tried. They were all the 2-byte numbers ending in 0xc0 that were tested on the first boss.
  On the second there was one more, 0x1cbc0, which passed in 1 of 2.
- *For:* one address holds different enemies in different fights. In its three test states 0x1e5c0 held 800, 50 and 75.
- *For:* in the held-out wins, about half of the ten parts never join, because their starting value never shows up at that address.
- *Not shown:* the size of a record (the last two digits fit 256 bytes or a multiple of it), where the table starts and ends, or
  which record is the boss's main body.
- *What follows if it holds:* a search by fixed address can't follow a part, so this method had to fail whatever the bars. It would fail
  in any game that stores enemies this way.
- *A follow-up would need to:* read the number at 0xc0 of every slot at once, and find a field in the record that says which enemy it
  is, on the search fights. Then set the main body's health to 1, wherever it sits, and run the same held-out test. The 11 held-out
  fights are used up for this, since their results are printed here, so a test on human play needs new recordings; scripted games could
  serve for the rest.

Another caution:

- **"Damage done" isn't usable.** 0x1fe22 and 0x1f322, with a starting value of 26,160, dominate the sum, and nothing shows that they
  are health.

**These leads aren't being followed:** Zoey has decided against more boss-health runs, and the follow-up, `exp-gunbird-boss-table`, was abandoned.

From the run:

- It took 55 min, and the reproduction 62. The 112 min under Reproduce is the plan's upper limit.
- Peak memory 0.53 GB.
- 71 held-out windows were dropped because the ship was hit. In the others without shots, 20 parts left; that isn't counted as damage.

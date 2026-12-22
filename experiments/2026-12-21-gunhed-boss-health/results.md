# gunhed-boss-health - does the search for a boss's health work on a second game, and what does a new game cost: results

Experiment `2026-12-21-gunhed-boss-health`, run on 2026-12-21 at research `4ce6f9611379` (code id `inputs.src` `f974752b8eac`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| kills_sooner | 13 | savestates | 16 |  |
| falls_without_shots | 0.03371 | share | 178 |  |
| falls_with_shots | 0.1348 | share | 178 |  |
| wins_emptied | 7 | fights | 8 |  |
| losses_not_emptied | 8 | fights | 8 |  |
| leaving_counted | 8 | fights | 8 |  |
| pixel_rate_without_shots | 0.1846 | ratio | 178 |  |
| pixel_losses_below | 7 | fights | 8 |  |
| pixel_longest_flat_s | 7.105 | s | 8 |  |
| readout_parts | 2 | addresses | 132 |  |

## Outcome

**not found**, by the rule in plan.md.

## Is it repeatable?

**not shown**, by the rule in plan.md.

Added beside settings and players:
- `Watch` and `GunhedMachine` in gunhed.py: an adapter that remembers whether a boss was killed or left, since no single byte says so once the area ends

The shared code is a copy of `src/bosshealth` at b1a46b4, unchanged (`check_shared`).

## What this game cost

| Work | Minutes |
|---|---|
| start | 2 |
| settings | 6 |
| player | 1 |
| looking | 5 |
| code | 10 |
| checks | 17 |
| fixing | 8 |
| report | 0 |
| all | 50 |

The work was done by an AI agent: a person would take longer. From src/worklog.tsv, up to the last code change, with the smokes and the fixes after review and without the wait for a reviewer. The run then took 4 minutes to the frozen readout.

**Gunhed had a head start.** The harness already mapped its score, ships, area and mode, and documented the invincibility byte. A game with none of that needs it first.

| Setting | Where it came from |
|---|---|
| Score, ships, stage, mode, buttons, reset | in the harness |
| Invincibility byte (a timer that must be refilled) | in the harness; that it is a timer was found here |
| Phase of a fight, parts left, leaving flag, which boss it is, ship hit | found here |
| Panels hidden from the picture test, number formats, frame rate | found here, or from the console |

| New file | What it holds | Lines |
|---|---|---|
| gunhed.py | settings, files, adapter and scripted players | 340 |
| extras.py | reported extras | 220 |
| main.py | entry point | 91 |
| smoke.py | smoke | 161 |

## The games played

| Set | Seed | Player | Result |
|---|---|---|---|
| search | 0 | sweeper | used |
| search | 1 | sweeper | used |
| search | 2 | sweeper | used |
| search | 3 | sweeper | used |
| search | 4 | sweeper | used |
| win | 100 | sweeper | used |
| win | 101 | sweeper | used |
| win | 102 | sweeper | used |
| win | 103 | sweeper | used |
| win | 104 | random | the boss was left |
| win | 108 | random | used |
| win | 105 | random | the boss was left |
| win | 109 | random | the boss was left |
| win | 110 | random | used |
| win | 106 | random | the boss was left |
| win | 111 | random | the boss was left |
| win | 112 | random | used |
| win | 107 | random | the boss was left |
| win | 113 | random | the boss was left |
| win | 114 | random | used |
| loss | 200 | random | lost within 313 frames |
| loss | 208 | random | used |
| loss | 201 | random | used |
| loss | 202 | random | lost within 488 frames |
| loss | 209 | random | used |
| loss | 203 | random | used |
| loss | 204 | random | used |
| loss | 205 | random | used |
| loss | 206 | random | used |
| loss | 207 | random | used |

The savestates of the held-out changes are at 0.17 and 0.33 of each fight.

A win is a game in which the player won, so the random player's wins are its better games: the shares over the held-out windows describe won and lost fights, not all random play.

## How Area 1's boss leaves

Never shot, in the search games:

| Game | Seconds until it ends | The boss | Parts left of | Lives gained | Bombs gained | Points gained |
|---|---|---|---|---|---|---|
| sweeper-0-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |
| sweeper-1-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |
| sweeper-2-area1 | 92 | left | 3 of 3 | 11 | 20 | 150040 |
| sweeper-3-area1 | 92 | left | 2 of 3 | 0 | 0 | 170 |
| sweeper-4-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |

Shot at for the first 8 s, then left alone:

| Game | Seconds until it ends | The boss | Parts left of | Lives gained | Bombs gained | Points gained |
|---|---|---|---|---|---|---|
| sweeper-0-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |
| sweeper-1-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |
| sweeper-2-area1 | 92 | left | 1 of 3 | 0 | 0 | 120 |
| sweeper-3-area1 | 92 | left | 1 of 3 | 0 | 0 | 230 |
| sweeper-4-area1 | 92 | left | 3 of 3 | 11 | 20 | 150050 |

Shot until its first part was gone, then left alone:

| Game | Seconds until it ends | The boss | Parts left of | Lives gained | Bombs gained | Points gained |
|---|---|---|---|---|---|---|
| sweeper-0-area1 | 92 | left | 2 of 3 | 0 | 0 | 30 |
| sweeper-1-area1 | 92 | left | 1 of 3 | 0 | 0 | 140 |
| sweeper-2-area1 | 41 | ended without the leaving mark | 0 of 3 | 1 | 0 | 50030 |
| sweeper-3-area1 | 92 | left | 2 of 3 | 0 | 0 | 110 |
| sweeper-4-area1 | 92 | left | 2 of 3 | 0 | 0 | 30 |

**A lost ship ends the fight:** hit at frame 365 of the fight, the game went back to a checkpoint 270 frames later. A game without a known invincibility byte would need another way to stay alive.

5 frames of its fight were written to figures/local/ to look for a health bar.

## Mini-bosses that halt the scroll

Up to Area 4. A fight halts the scroll if its length varies between games while the time from its end to the next approach doesn't.

| Area | Kind | Seconds it took | Frames from its end to the next | Results |
|---|---|---|---|---|
| 1 | mini-boss | 6, 22 | 8178, 8178 | killed, killed |
| 1 | boss | 19, 17 | 11491, 11491 | killed, killed |
| 2 | mini-boss | 37, 30 | 6934, 6955 | killed, killed |
| 2 | boss | 29, 42 | 12196, 12196 | killed, killed |
| 3 | boss | 22, 143 | 7956, 7956 | killed, killed |
| 4 | mini-boss | 8, 9 | 4671, 4671 | killed, killed |
| 4 | boss | 100, 44 | -, - | killed, killed |

Each left alone for up to 12000 frames (201 s), the ship in a corner:

| Area | Kind | Seconds until it ends | The boss | Parts left of | Lives gained | Bombs gained | Points gained |
|---|---|---|---|---|---|---|---|
| 1 | mini-boss | never | stayed | 8 of 8 |  |  |  |
| 1 | boss | 92 | left | 3 of 3 | 11 | 20 | 150130 |
| 2 | mini-boss | 124 | ended without the leaving mark | 0 of 1 | 0 | 0 | 30000 |
| 2 | boss | never | stayed | 1 of 1 |  |  |  |
| 3 | boss | never | stayed | 1 of 1 |  |  |  |
| 4 | mini-boss | never | stayed | 8 of 8 |  |  |  |
| 4 | boss | never | stayed | 1 of 1 |  |  |  |

The boss's readout on the first mini-boss:

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit | Follows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sweeper-0-area1 | 1 | won | 6 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 1 | 1.0 | 0 | 0 | False |
| sweeper-1-area1 | 1 | won | 22 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 1 | 5.9 | 0 | 0 | False |
| sweeper-2-area1 | 1 | won | 16 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 1 | 7.0 | 0 | 0 | False |
| sweeper-3-area1 | 1 | won | 21 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 1 | 10.2 | 0 | 0 | False |
| sweeper-4-area1 | 1 | won | 26 | 0.0% | 0.0% | 0.0% | 1 / 0 / 0 / 1 | 3.0 | 0 | 0 | False |

A search of its own on the first mini-boss:

First pass: 34 windows used, 0 dropped because the ship was hit, 469 numbers fit, 350 tested, 385 untested.

| Offset | Bytes | Order | With shots it | Windows with shots | Without | Refills | Dies at the next hit | Frames to the clear, lowered by 1 to set to 1 | A part |
|---|---|---|---|---|---|---|---|---|---|
| 0x1338 | 4 | le | falls | 22 | 0 | 0 | 2 of 3 | 351 to 3175; 855 to 6000; 1402 to 6000 | yes |
| 0xbb | 1 | - | falls | 18 | 0 | 0 | 0 of 3 | 313 to 169; 426 to 170; 1259 to 171 | no |
| 0x72 | 2 | le | rises | 18 | 0 | 0 | 0 of 2 | 1195 to 1195; 1435 to 1435 | no |
| 0x72 | 1 | - | rises | 17 | 0 | 1 | 0 of 3 | 345 to 345; 842 to 842; 943 to 943 | no |
| 0x1128 | 4 | be | falls | 17 | 0 | 1 | 2 of 3 | 318 to 6000; 6000 to 6000; 6000 to 6000 | yes |
| 0x1308 | 4 | be | falls | 17 | 0 | 1 | 1 of 3 | 318 to 318; 597 to 517; 372 to 372 | no |
| 0x11e8 | 4 | le | falls | 16 | 0 | 0 | 0 of 3 | 318 to 318; 781 to 781; 974 to 974 | no |
| 0x1308 | 4 | le | falls | 16 | 0 | 1 | 0 of 3 | 261 to 261; 781 to 725; 974 to 1078 | no |
| 0x1309 | 4 | le | falls | 16 | 0 | 1 | 0 of 3 | 174 to 174; 581 to 525; 318 to 438 | no |
| 0x17b8 | 4 | be | falls | 16 | 0 | 2 | 1 of 3 | 343 to 335; 781 to 701; 974 to 798 | no |
| 0x11e9 | 4 | le | falls | 15 | 0 | 0 | 0 of 3 | 318 to 318; 781 to 781; 974 to 974 | no |
| 0x17b9 | 4 | le | falls | 15 | 0 | 1 | 0 of 3 | 335 to 303; 781 to 757; 974 to 878 | no |
| 0x17b8 | 4 | le | falls | 15 | 0 | 2 | 0 of 3 | 335 to 343; 781 to 701; 974 to 798 | no |
| 0x13e0 | 1 | - | falls | 15 | 0 | 3 | 0 of 3 | 90 to 90; 680 to 680; 1095 to 1095 | no |
| 0x12a8 | 4 | le | falls | 14 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x1578 | 4 | le | falls | 14 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x17e8 | 4 | le | rises | 14 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x130a | 4 | le | falls | 14 | 0 | 1 | 0 of 3 | 229 to 237; 811 to 811; 1001 to 1337 | no |
| 0x17b9 | 4 | be | falls | 14 | 0 | 1 | 0 of 3 | 303 to 279; 781 to 701; 974 to 878 | no |
| 0x11ea | 4 | le | falls | 13 | 0 | 0 | 0 of 3 | 318 to 318; 811 to 811; 988 to 988 | no |
| 0x12a9 | 4 | le | falls | 13 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x1579 | 4 | le | falls | 13 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x17e9 | 4 | le | rises | 13 | 0 | 0 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x1159 | 4 | le | falls | 13 | 0 | 1 | 0 of 3 | 723 to 723; 140 to 140; 140 to 140 | no |
| 0x1429 | 4 | le | falls | 13 | 0 | 1 | 0 of 3 | 723 to 723; 140 to 140; 140 to 140 | no |
| 0x1609 | 4 | le | falls | 13 | 0 | 1 | 0 of 3 | 6000 to 6000; 6000 to 6000; 6000 to 6000 | no |
| 0x112c | 4 | be | falls | 13 | 0 | 1 | 0 of 3 | 174 to 6000; 6000 to 6000; 6000 to 6000 | no |
| 0x130c | 4 | be | falls | 13 | 0 | 1 | 0 of 3 | 174 to 182; 580 to 580; 318 to 318 | no |
| 0x12d9 | 4 | le | falls | 13 | 0 | 2 | 0 of 3 | 318 to 318; 781 to 781; 974 to 974 | no |
| 0x17ba | 4 | le | falls | 13 | 0 | 2 | 0 of 3 | 318 to 254; 811 to 779; 988 to 988 | no |
| 0x12d8 | 4 | le | falls | 13 | 0 | 3 | 0 of 3 | 318 to 318; 554 to 554; 372 to 372 | no |
| 0x12d8 | 4 | le | rises | 13 | 0 | 3 | 0 of 3 | 345 to 345; 781 to 781; 974 to 974 | no |
| 0x12d9 | 4 | le | rises | 13 | 0 | 3 | 0 of 3 | 345 to 345; 808 to 808; 1001 to 1001 | no |
| 0x15a9 | 4 | be | falls | 13 | 0 | 3 | 0 of 3 | 341 to 341; 781 to 781; 985 to 985 | no |
| 0x133c | 2 | le | falls | 12 | 0 | 0 | 0 of 3 | 285 to 1317; 953 to 4233; 1517 to 6000 | no |
| 0x11e7 | 4 | le | falls | 12 | 0 | 0 | 0 of 3 | 318 to 318; 597 to 597; 372 to 372 | no |
| 0x12ac | 4 | le | falls | 12 | 0 | 0 | 0 of 3 | 288 to 288; 842 to 842; 1435 to 1435 | no |
| 0x157c | 4 | le | falls | 12 | 0 | 0 | 0 of 3 | 288 to 288; 842 to 842; 1435 to 1435 | no |
| 0x1157 | 4 | be | falls | 12 | 0 | 0 | 0 of 3 | 318 to 318; 597 to 597; 372 to 372 | no |
| 0x1307 | 4 | be | falls | 12 | 0 | 0 | 1 of 3 | 345 to 225; 628 to 580; 399 to 519 | no |
| 0x1427 | 4 | be | falls | 12 | 0 | 0 | 0 of 3 | 318 to 318; 597 to 597; 372 to 372 | no |
| 0x112c | 4 | le | falls | 12 | 0 | 1 | 1 of 3 | 6000 to 6000; 806 to 6000; 1408 to 6000 | no |
| 0x130b | 4 | le | falls | 12 | 0 | 1 | 0 of 3 | not run | no |
| 0x130c | 4 | le | falls | 12 | 0 | 1 | 0 of 3 | not run | no |
| 0x17b7 | 4 | le | falls | 12 | 0 | 1 | 0 of 3 | not run | no |
| 0x17bc | 4 | le | falls | 12 | 0 | 1 | 0 of 3 | not run | no |
| 0x15a7 | 4 | be | falls | 12 | 0 | 2 | 0 of 3 | not run | no |
| 0x17ba | 4 | be | falls | 12 | 0 | 2 | 1 of 3 | not run | no |
| 0x15a7 | 4 | le | falls | 12 | 0 | 3 | 0 of 3 | not run | no |
| 0x15a7 | 4 | le | rises | 12 | 0 | 3 | 0 of 3 | not run | no |
| 0x15ab | 4 | le | falls | 12 | 0 | 3 | 0 of 3 | not run | no |
| 0x11eb | 4 | le | falls | 11 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ec | 4 | le | falls | 11 | 0 | 0 | 0 of 3 | not run | no |
| 0x12aa | 4 | le | falls | 11 | 0 | 0 | 0 of 3 | not run | no |
| 0x157a | 4 | le | falls | 11 | 0 | 0 | 0 of 3 | not run | no |
| 0x130a | 2 | be | falls | 11 | 0 | 1 | 1 of 3 | not run | no |
| 0x115a | 4 | le | falls | 11 | 0 | 1 | 0 of 3 | not run | no |
| 0x142a | 4 | le | falls | 11 | 0 | 1 | 0 of 3 | not run | no |
| 0x12da | 4 | le | falls | 11 | 0 | 2 | 0 of 3 | not run | no |
| 0x17bb | 4 | le | falls | 11 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ab | 4 | be | falls | 11 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ac | 4 | be | falls | 11 | 0 | 2 | 0 of 3 | not run | no |
| 0x12da | 4 | le | rises | 11 | 0 | 3 | 0 of 3 | not run | no |
| 0x12da | 4 | be | falls | 11 | 0 | 3 | 0 of 3 | not run | no |
| 0x12da | 4 | be | rises | 11 | 0 | 3 | 0 of 3 | not run | no |
| 0x12a7 | 4 | le | falls | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ab | 4 | le | falls | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x1577 | 4 | le | falls | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x157b | 4 | le | falls | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x17e7 | 4 | le | rises | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x1607 | 4 | be | falls | 10 | 0 | 0 | 0 of 3 | not run | no |
| 0x130a | 2 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ac | 2 | le | rises | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x112c | 2 | be | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x1309 | 2 | be | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x130c | 2 | be | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x115b | 4 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x115c | 4 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x142b | 4 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x142c | 4 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x160c | 4 | le | falls | 10 | 0 | 1 | 0 of 3 | not run | no |
| 0x17bb | 4 | be | falls | 10 | 0 | 2 | 0 of 3 | not run | no |
| 0x1358 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x13e2 | 1 | - | falls | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x13e6 | 1 | - | falls | 10 | 0 | 3 | 1 of 3 | not run | no |
| 0x15a7 | 4 | be | rises | 10 | 0 | 3 | 0 of 3 | not run | no |
| 0x112c | 2 | le | falls | 9 | 0 | 0 | 1 of 3 | not run | no |
| 0x11e8 | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x11e9 | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ea | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ec | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x12aa | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ac | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x1309 | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x130c | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x157a | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x157c | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x17b9 | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bc | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x17ea | 2 | le | rises | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x1156 | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x1306 | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x1426 | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x130b | 2 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x17b8 | 2 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x17ba | 2 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x12d9 | 2 | be | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ac | 2 | be | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x160a | 4 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x160b | 4 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x15a6 | 4 | be | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x1119 | 1 | - | falls | 9 | 0 | 2 | 1 of 3 | not run | no |
| 0x12f9 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x1419 | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12d9 | 2 | le | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12da | 2 | le | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12da | 2 | le | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a8 | 2 | le | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a9 | 2 | le | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15aa | 2 | le | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x17ba | 2 | le | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12da | 2 | be | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12da | 2 | be | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a8 | 2 | be | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a9 | 2 | be | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15aa | 2 | be | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12db | 4 | be | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x12db | 4 | be | rises | 9 | 0 | 3 | 0 of 3 | not run | no |
| 0x11eb | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x12a8 | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x12a9 | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x133d | 2 | le | falls | 8 | 0 | 0 | 3 of 3 | 317 to 1925; 953 to 6000; 1517 to 6000 | yes |
| 0x1578 | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x1579 | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bb | 2 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x17e8 | 2 | le | rises | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x17e9 | 2 | le | rises | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x157d | 4 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x160d | 4 | le | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x1606 | 4 | be | falls | 8 | 0 | 0 | 0 of 3 | not run | no |
| 0x12d9 | 2 | le | rises | 8 | 0 | 1 | 0 of 3 | not run | no |
| 0x15a8 | 2 | le | falls | 8 | 0 | 1 | 0 of 3 | not run | no |
| 0x130b | 2 | be | falls | 8 | 0 | 1 | 1 of 3 | not run | no |
| 0x15a8 | 2 | be | rises | 8 | 0 | 1 | 0 of 3 | not run | no |
| 0x17bd | 4 | le | falls | 8 | 0 | 1 | 0 of 3 | not run | no |
| 0x111d | 1 | - | falls | 8 | 0 | 2 | 2 of 3 | 224 to 6000; 811 to 6000; 1454 to 6000 | yes |
| 0x12fd | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x135a | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x135b | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x135c | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x13bc | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x13e4 | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x141a | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x141b | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x141c | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x141d | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x141e | 1 | - | falls | 8 | 0 | 2 | 1 of 3 | not run | no |
| 0x141f | 1 | - | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a9 | 2 | le | rises | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15aa | 2 | le | rises | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ab | 2 | le | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x12d9 | 2 | be | rises | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a9 | 2 | be | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15aa | 2 | be | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ab | 2 | be | rises | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15a6 | 4 | be | rises | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x13e7 | 1 | - | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x12db | 4 | le | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x12db | 4 | le | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x12dc | 4 | le | falls | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x12dd | 4 | le | rises | 8 | 0 | 3 | 0 of 3 | not run | no |
| 0x130b | 1 | - | falls | 7 | 0 | 0 | 1 of 3 | not run | no |
| 0x133c | 1 | - | falls | 7 | 0 | 0 | 3 of 3 | 208 to 208; 735 to 735; 563 to 563 | yes |
| 0x12ab | 2 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ae | 2 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x157b | 2 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x157e | 2 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x17be | 2 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bb | 2 | be | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x115d | 4 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x160e | 4 | le | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x1359 | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x135d | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x135f | 1 | - | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x13ec | 1 | - | falls | 7 | 0 | 1 | 1 of 3 | not run | no |
| 0x112d | 2 | le | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x130d | 2 | le | falls | 7 | 0 | 1 | 1 of 3 | not run | no |
| 0x15ad | 2 | le | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x112e | 2 | be | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x130e | 2 | be | falls | 7 | 0 | 1 | 1 of 3 | not run | no |
| 0x15ad | 2 | be | rises | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ad | 4 | le | falls | 7 | 0 | 1 | 0 of 3 | not run | no |
| 0x135e | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x13b9 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x13ba | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x13bb | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x13bf | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x13e3 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x12de | 2 | le | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ab | 2 | le | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x12de | 2 | be | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ab | 2 | be | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ac | 2 | be | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x12dc | 4 | le | rises | 7 | 0 | 3 | 0 of 3 | not run | no |
| 0x112d | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x112f | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x130d | 1 | - | falls | 6 | 0 | 0 | 1 of 3 | not run | no |
| 0x130f | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bf | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ed | 2 | le | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ee | 2 | le | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ad | 2 | le | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x157d | 2 | le | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x420 | 4 | le | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x115e | 4 | le | falls | 6 | 0 | 0 | 1 of 3 | not run | no |
| 0x13b8 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x13be | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x13e5 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x13e8 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x13eb | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x13ee | 1 | - | falls | 6 | 0 | 1 | 1 of 3 | not run | no |
| 0x112e | 2 | le | falls | 6 | 0 | 1 | 1 of 3 | not run | no |
| 0x130e | 2 | le | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x138e | 2 | le | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x17bd | 2 | le | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x112d | 2 | be | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x12dd | 2 | be | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x130d | 2 | be | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ae | 4 | le | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x12dd | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x12de | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ac | 2 | le | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ad | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ae | 2 | le | rises | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ae | 2 | be | falls | 6 | 0 | 2 | 0 of 3 | not run | no |
| 0xb2 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x416 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x420 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x42f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x452 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x45b | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x461 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x462 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x463 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x464 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x465 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x466 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x542 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x112c | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x112e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1158 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1159 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115b | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115c | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11e8 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11e9 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11eb | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ec | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ed | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ee | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x11ef | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ab | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ac | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ad | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12ae | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12af | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12d9 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12db | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12dd | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12de | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12df | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1308 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1309 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x130a | 1 | - | falls | 5 | 0 | 0 | 2 of 3 | 345 to 289; 581 to 581; 399 to 399 | yes |
| 0x130c | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x130e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x133f | 1 | - | falls | 5 | 0 | 0 | 3 of 3 | 200 to 168; 900 to 900; 1509 to 1509 | yes |
| 0x1428 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1429 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142b | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142c | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x157d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15a8 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15a9 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ab | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ac | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ad | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ae | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15af | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160b | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160c | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17b8 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17b9 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bb | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bc | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17bd | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17be | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17eb | 1 | - | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1157 | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1427 | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15a7 | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1159 | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115c | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x115f | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12db | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12df | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x1429 | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142c | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15af | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160c | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160f | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x18af | 2 | be | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x127d | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12db | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12dd | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12de | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12df | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ab | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ac | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x115a | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x115c | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x115d | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x142a | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x142c | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x142d | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x142e | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x160a | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x160c | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x160d | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x112c | 2 | be | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12df | 2 | be | falls | 5 | 0 | 1 | 1 of 3 | not run | no |
| 0x130c | 2 | be | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x127d | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x13bd | 1 | - | falls | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ae | 4 | le | rises | 5 | 0 | 2 | 0 of 3 | not run | no |
| 0x17a8 | 1 | - | falls | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x112c | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x112d | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x112e | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x130c | 2 | le | rises | 5 | 0 | 3 | 1 of 3 | not run | no |
| 0x130d | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |

**Untested, so parts may be missing:**

- 43: it held 3 or more before a fall in 0 fights only (0x1380, 0x1381, 0x1383, 0x1382, 0x1384, 0x1387, 0x1386, 0x12dd, 0x1385, 0x443, 0x448, 0x138d, 0x3eb, 0x12de, 0x1388, 0xb0, 0x157b, 0x157c, 0x157e, 0x157f, ...)
- 303: failed the turret test, and the core tests' limit was reached (0x130b, 0x130c, 0x17b7, 0x17bc, 0x15a7, 0x17ba, 0x15a7, 0x15a7, 0x15ab, 0x11eb, 0x11ec, 0x12aa, 0x157a, 0x130a, 0x115a, 0x142a, 0x12da, 0x17bb, 0x15ab, 0x15ac, ...)
- 4: it held 3 or more before a fall in 1 fights only (0x138d, 0x142c, 0x15a7, 0x12ff)
- 35: the turret tests' limit was reached (0x130e, 0x115a, 0x11ea, 0x12a8, 0x12a9, 0x12aa, 0x12da, 0x142a, 0x1578, 0x15aa, 0x1608, 0x1609, 0x160a, 0x17ba, 0x17e8, 0x17e9, 0x17ea, 0x18ac, 0x1607, 0x1609, ...)

The turret tests took 501422 frames, the core tests 336273.

| Offset in work RAM | Kind | Bytes | Order | Reads as | Starting value, in fights | Largest usual hit | Points when destroyed | Marker while in the fight | Fights without shots: its counter is |
|---|---|---|---|---|---|---|---|---|---|
| 0x1338 | turret | 4 | le | health left | 33686020 in 1, 67372040 in 3, 101058060 in 1 | 16777216 | 500 within 27 frames | - | never there in 2, stands in 3 |
| 0x1128 | turret | 4 | be | health left | 387323528 in 1, 394794496 in 1, 394823680 in 1, 394823816 in 2 | 385875968 | 10 within 5 frames | - | never there in 5 |
| 0x133d | turret | 2 | le | health left | 516 in 1, 1032 in 3, 1548 in 1 | 256 | 500 within 2 frames | - | never there in 2, stands in 3 |
| 0x111d | turret | 1 | - | health left | 32 in 5 | 32 | 10 within 7 frames | - | cleared in 1, stands in 4 |
| 0x133c | turret | 1 | - | health left | 4 in 3, 6 in 1 | 1 | 200 within 2 frames | - | never there in 2, stands in 3 |
| 0x130a | turret | 1 | - | health left | 146 in 5 | 144 | 200 within 38 frames | - | stands in 5 |
| 0x133f | turret | 1 | - | health left | 4 in 3, 6 in 1 | 1 | 200 within 2 frames | - | never there in 2, stands in 3 |

**No part is a core, so the share left counts all parts.**

**Starting value not the same in every fight: 0x1338, 0x1128, 0x133d, 0x133c, 0x133f.** Where it is another one, the part never joins.

Parts whose counter still stands at the end of a fight without shots, with no marker found: 0x1338, 0x133d, 0x111d, 0x133c, 0x130a, 0x133f. Either they never leave, or it can't be seen.

## The readout

| Offset in work RAM | Kind | Bytes | Order | Reads as | Starting value, in fights | Largest usual hit | Points when destroyed | Marker while in the fight | Fights without shots: its counter is |
|---|---|---|---|---|---|---|---|---|---|
| 0x17bc | turret | 4 | le | health left | 1280 in 2, 327680 in 2, 83886080 in 1 | 327680 | not known | - | never there in 5 |
| 0xbb | core | 1 | - | health left | 3 in 5 | 1 | not known | - | cleared in 5 |

0x17bc brings the stage clear sooner, but it is no core: a hit destroyed it in only 4 of 5 search fights.

**Starting value not the same in every fight: 0x17bc.** Where it is another one, the part never joins.

Parts whose points aren't known, so that a kill and a departure are told apart by the size of the last fall: 0x17bc, 0xbb. A bomb that kills one reads as leaving.

## The search

First pass: 41 windows used, 0 dropped because the ship was hit, 178 numbers fit, 132 tested, 127 untested.

| Offset | Bytes | Order | With shots it | Windows with shots | Without | Refills | Dies at the next hit | Frames to the clear, lowered by 1 to set to 1 | A part |
|---|---|---|---|---|---|---|---|---|---|
| 0x133e | 1 | - | falls | 23 | 0 | 0 | 0 of 3 | 941 to 941; 941 to 933; 1400 to 1400 | no |
| 0x13cc | 2 | le | falls | 19 | 0 | 3 | 0 of 3 | 942 to 894; 998 to 1102; 1486 to 1486 | no |
| 0x110b | 1 | - | falls | 17 | 0 | 1 | 0 of 3 | 587 to 6000; 484 to 6000; 822 to 6000 | no |
| 0x12eb | 1 | - | falls | 17 | 0 | 3 | 0 of 3 | 587 to 587; 483 to 483; 822 to 678 | no |
| 0x13fd | 1 | - | falls | 17 | 0 | 3 | 0 of 3 | 902 to 998; 1014 to 1078; 1486 to 1486 | no |
| 0x139f | 1 | - | falls | 15 | 0 | 3 | 0 of 3 | 942 to 942; 998 to 998; 1470 to 2750 | no |
| 0x131c | 1 | - | falls | 14 | 0 | 0 | 0 of 3 | 1002 to 1002; 1009 to 825; 1656 to 1656 | no |
| 0x15ac | 4 | le | falls | 14 | 0 | 2 | 0 of 3 | 859 to 859; 967 to 967; 1402 to 1402 | no |
| 0x17bc | 4 | le | falls | 14 | 0 | 2 | 0 of 3 | 6000 to 566; 6000 to 427; 869 to 869 | yes |
| 0x12dc | 4 | le | falls | 13 | 0 | 2 | 0 of 3 | 526 to 526; 315 to 315; 869 to 869 | no |
| 0x139b | 4 | be | falls | 13 | 0 | 3 | 0 of 3 | 662 to 662; 718 to 742; 1206 to 1046 | no |
| 0xbb | 1 | - | falls | 12 | 0 | 0 | 0 of 3 | 521 to 169; 294 to 166; 608 to 168 | yes |
| 0x157c | 4 | le | falls | 12 | 0 | 0 | 0 of 3 | 633 to 633; 494 to 494; 936 to 936 | no |
| 0x160d | 4 | le | falls | 12 | 0 | 0 | 0 of 3 | 6000 to 6000; 6000 to 6000; 6000 to 6000 | no |
| 0x17ec | 4 | le | rises | 12 | 0 | 0 | 0 of 3 | 633 to 657; 494 to 494; 936 to 6000 | no |
| 0x13fe | 1 | - | falls | 12 | 0 | 3 | 0 of 3 | 566 to 566; 662 to 662; 1142 to 1142 | no |
| 0x15ad | 4 | be | rises | 12 | 0 | 3 | 0 of 3 | 101 to 101; 967 to 967; 1486 to 1486 | no |
| 0x112b | 4 | be | falls | 11 | 0 | 0 | 0 of 3 | 634 to 6000; 495 to 6000; 937 to 6000 | no |
| 0x130b | 4 | be | falls | 11 | 0 | 0 | 0 of 3 | 633 to 1289; 494 to 6000; 936 to 1352 | no |
| 0x112e | 2 | be | falls | 11 | 0 | 1 | 1 of 3 | 566 to 6000; 427 to 6000; 210 to 6000 | no |
| 0x130e | 2 | be | falls | 11 | 0 | 1 | 0 of 3 | 566 to 6000; 427 to 6000; 426 to 6000 | no |
| 0x13ff | 1 | - | falls | 11 | 0 | 2 | 0 of 3 | 598 to 838; 654 to 654; 1246 to 1038 | no |
| 0x15ad | 2 | le | rises | 11 | 0 | 2 | 0 of 3 | 849 to 849; 427 to 427; 1486 to 1486 | no |
| 0x15ae | 2 | be | rises | 11 | 0 | 2 | 0 of 3 | 859 to 859; 427 to 427; 1486 to 1486 | no |
| 0x139e | 1 | - | falls | 11 | 0 | 3 | 0 of 3 | 662 to 662; 718 to 726; 1206 to 1206 | no |
| 0x13ff | 2 | be | falls | 11 | 0 | 3 | 0 of 3 | 662 to 662; 718 to 718; 1206 to 1206 | no |
| 0x157e | 2 | le | falls | 10 | 0 | 0 | 0 of 3 | 633 to 633; 494 to 494; 493 to 493 | no |
| 0x17ee | 2 | le | rises | 10 | 0 | 0 | 0 of 3 | 633 to 633; 494 to 494; 493 to 397 | no |
| 0x160e | 4 | le | falls | 10 | 0 | 0 | 0 of 3 | 6000 to 6000; 6000 to 6000; 6000 to 6000 | no |
| 0x139d | 1 | - | falls | 10 | 0 | 1 | 0 of 3 | 662 to 654; 718 to 726; 1206 to 1206 | no |
| 0x17a2 | 1 | - | falls | 10 | 0 | 2 | 0 of 3 | 720 to 720; 762 to 762; 1264 to 1264 | no |
| 0x17a4 | 1 | - | falls | 10 | 0 | 2 | 0 of 3 | 573 to 573; 1147 to 1147; 955 to 955 | no |
| 0x17a5 | 1 | - | falls | 10 | 0 | 2 | 0 of 3 | 411 to 411; 573 to 573; 1159 to 1159 | no |
| 0x12de | 2 | le | falls | 10 | 0 | 2 | 0 of 3 | 566 to 566; 427 to 427; 426 to 426 | no |
| 0x145d | 2 | le | rises | 10 | 0 | 2 | 0 of 3 | 630 to 630; 491 to 491; 933 to 933 | no |
| 0x15ae | 2 | le | falls | 10 | 0 | 2 | 0 of 3 | 859 to 859; 967 to 967; 1402 to 1402 | no |
| 0x12de | 2 | be | rises | 10 | 0 | 2 | 0 of 3 | 566 to 566; 427 to 6000; 426 to 498 | no |
| 0x15ad | 2 | be | falls | 10 | 0 | 2 | 0 of 3 | 849 to 849; 997 to 997; 1388 to 1388 | no |
| 0x15ad | 2 | be | rises | 10 | 0 | 2 | 0 of 3 | 101 to 101; 944 to 944; 1486 to 1486 | no |
| 0x157d | 2 | le | falls | 9 | 0 | 0 | 0 of 3 | 633 to 633; 494 to 494; 936 to 936 | no |
| 0x17ed | 2 | le | rises | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x142b | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ab | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x160b | 4 | be | falls | 9 | 0 | 0 | 0 of 3 | not run | no |
| 0x1416 | 1 | - | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x12dd | 2 | le | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x112d | 2 | be | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x130d | 2 | be | falls | 9 | 0 | 1 | 0 of 3 | not run | no |
| 0x14cb | 1 | - | falls | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x119b | 2 | le | falls | 9 | 0 | 2 | 0 of 2 | not run | no |
| 0x14ca | 2 | le | rises | 9 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ad | 2 | le | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ae | 2 | be | falls | 8 | 0 | 2 | 0 of 3 | not run | no |
| 0x112d | 1 | - | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x130d | 1 | - | falls | 7 | 0 | 0 | 0 of 3 | not run | no |
| 0x13b5 | 1 | - | falls | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x15ae | 4 | le | rises | 7 | 0 | 2 | 0 of 3 | not run | no |
| 0x112f | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x130f | 1 | - | falls | 6 | 0 | 0 | 0 of 3 | not run | no |
| 0x13b6 | 1 | - | falls | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x145d | 1 | - | rises | 6 | 0 | 1 | 0 of 3 | not run | no |
| 0x1e7 | 1 | - | falls | 6 | 0 | 3 | 0 of 3 | not run | no |
| 0xb2 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x3e6 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x45d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x461 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x462 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x463 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x464 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x465 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x466 | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x112e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12dd | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12de | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x12df | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x130e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x145d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x145e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x145f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ad | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ae | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160d | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160e | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160f | 1 | - | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17ed | 1 | - | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17ee | 1 | - | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x17ef | 1 | - | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x112c | 2 | le | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x130c | 2 | le | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x142c | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x14a0 | 2 | le | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x15ac | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160c | 2 | le | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x14a2 | 2 | be | falls | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x160f | 2 | be | rises | 5 | 0 | 0 | 0 of 3 | not run | no |
| 0x40c | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12de | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12df | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x13e6 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1417 | 1 | - | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x145e | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ad | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ae | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15af | 1 | - | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x112c | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x1235 | 2 | le | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x142d | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15ac | 2 | le | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x160d | 2 | le | rises | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x12df | 2 | be | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x15af | 2 | be | falls | 5 | 0 | 1 | 0 of 3 | not run | no |
| 0x112d | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x112e | 2 | le | rises | 5 | 0 | 3 | 0 of 3 | not run | no |
| 0x453 | 1 | - | falls | 4 | 0 | 0 | 0 of 3 | not run | no |
| 0x13b7 | 1 | - | falls | 4 | 0 | 0 | 0 of 3 | not run | no |
| 0x17a6 | 1 | - | falls | 4 | 0 | 0 | 0 of 2 | not run | no |
| 0x131a | 2 | le | rises | 4 | 0 | 0 | 0 of 3 | not run | no |
| 0x1387 | 1 | - | falls | 4 | 0 | 1 | 0 of 2 | not run | no |
| 0x13e5 | 1 | - | falls | 4 | 0 | 1 | 0 of 3 | not run | no |
| 0x42b | 1 | - | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x48f | 1 | - | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x13e7 | 1 | - | falls | 3 | 0 | 0 | 0 of 2 | not run | no |
| 0x17a3 | 1 | - | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x14a3 | 2 | le | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x14a4 | 2 | le | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x16da | 2 | le | falls | 3 | 0 | 0 | 0 of 2 | not run | no |
| 0x1713 | 2 | le | falls | 3 | 0 | 0 | 0 of 3 | not run | no |
| 0x15bb | 1 | - | falls | 3 | 0 | 1 | 0 of 3 | not run | no |
| 0x161b | 1 | - | falls | 3 | 0 | 1 | 0 of 3 | not run | no |

**Untested, so parts may be missing:**

- 31: it held 3 or more before a fall in 0 fights only (0x11bf, 0x12dd, 0x442, 0x13fe, 0x62, 0x13fc, 0x12de, 0x139c, 0x3dc, 0x73, 0x2bc, 0x119b, 0x1832, 0x3e8, 0x446, 0x1831, 0xb0, 0x124d, 0x157d, 0x157e, ...)
- 92: failed the turret test, and the core tests' limit was reached (0x17ed, 0x142b, 0x15ab, 0x160b, 0x1416, 0x12dd, 0x112d, 0x130d, 0x14cb, 0x119b, 0x14ca, 0x15ad, 0x15ae, 0x112d, 0x130d, 0x13b5, 0x15ae, 0x112f, 0x130f, 0x13b6, ...)
- 4: it held 3 or more before a fall in 1 fights only (0x15ab, 0x12f7, 0x13b7, 0x17a7)

The turret tests took 186898 frames, the core tests 346033.

## The held-out fights

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit |
|---|---|---|---|---|---|---|---|---|---|---|
| sweeper-100-area1 | 1 | won | 23 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 5.2 | 0 | 0 |
| sweeper-101-area1 | 1 | won | 25 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 2.9 | 0 | 0 |
| sweeper-102-area1 | 1 | won | 20 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 2.4 | 0 | 0 |
| sweeper-103-area1 | 1 | won | 35 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 8.7 | 0 | 0 |
| random-108-area1 | 1 | won | 90 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 29.3 | 0 | 0 |
| random-110-area1 | 1 | won | 89 | 100.0% | 66.7% | 66.7% | 1 / 1 / 0 / 0 | 1.1 | 0 | 0 |
| random-112-area1 | 1 | won | 76 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 35.6 | 0 | 0 |
| random-114-area1 | 1 | won | 85 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 52.8 | 0 | 0 |
| random-208-area1 | 1 | not won | 9 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 9.2 | 0 | 0 |
| random-201-area1 | 1 | not won | 14 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 13.9 | 0 | 0 |
| random-209-area1 | 1 | not won | 14 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 14.2 | 0 | 0 |
| random-203-area1 | 1 | not won | 9 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 8.9 | 0 | 0 |
| random-204-area1 | 1 | not won | 14 | 100.0% | 33.3% | 33.3% | 1 / 0 / 1 / 0 | 3.3 | 0 | 0 |
| random-205-area1 | 1 | not won | 14 | 0.0% | 66.7% | 66.7% | 0 / 0 / 1 / 1 | 13.7 | 0 | 0 |
| random-206-area1 | 1 | not won | 11 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 10.5 | 0 | 0 |
| random-207-area1 | 1 | not won | 13 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 12.9 | 0 | 0 |

Every part that left in these fights:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| random-110-area1 | 1 | 0xbb | core | 5149 | 86.1 | 2 | emptied |

## Changing the health in the held-out wins

Frames from the savestate to the stage clear.

| Recording | Frame | Set to 1 | Lowered by 1 | Unchanged | Doubled | Set to 1, no shots |
|---|---|---|---|---|---|---|
| sweeper-100-area1 | 383 | 743 | 1055 | 1127 | none by 6000 | none by 6000 |
| sweeper-100-area1 | 609 | 517 | 829 | 901 | none by 6000 | none by 6000 |
| sweeper-101-area1 | 407 | 1039 | 1079 | 1247 | none by 6000 | none by 6000 |
| sweeper-101-area1 | 657 | 789 | 829 | 997 | none by 6000 | 1205 |
| sweeper-102-area1 | 357 | 761 | none by 6000 | 993 | none by 6000 | 1649 |
| sweeper-102-area1 | 555 | 563 | none by 6000 | 795 | none by 6000 | 1227 |
| sweeper-103-area1 | 510 | 792 | 1240 | 1760 | none by 6000 | 2168 |
| sweeper-103-area1 | 862 | 440 | 888 | 1408 | none by 6000 | 1080 |
| random-108-area1 | 1055 | 1223 | none by 6000 | 4487 | none by 6000 | 3751 |
| random-108-area1 | 1953 | 325 | none by 6000 | 3589 | none by 6000 | 2589 |
| random-110-area1 | 1042 | 2252 | none by 6000 | 4420 | none by 6000 | none by 6000 |
| random-110-area1 | 1926 | 1368 | none by 6000 | 3536 | none by 6000 | none by 6000 |
| random-112-area1 | 915 | 1347 | none by 6000 | 3787 | none by 6000 | none by 6000 |
| random-112-area1 | 1673 | 589 | none by 6000 | 3029 | none by 6000 | none by 6000 |
| random-114-area1 | 1003 | 491 | none by 6000 | 4227 | none by 6000 | none by 6000 |
| random-114-area1 | 1849 | 221 | 221 | 3381 | none by 6000 | none by 6000 |

## The held-out wins played without shots

3 parts left in these 8 games.

| Recording | Frames | Damage counted, by part | Destroyed | Gone | Still there | Not yet there |
|---|---|---|---|---|---|---|
| sweeper-100-area1 | 6000 | 0xbb: 3 | 1 | 0 | 0 | 1 |
| sweeper-101-area1 | 6000 | 0xbb: 3 | 1 | 0 | 0 | 1 |
| sweeper-102-area1 | 6000 | 0xbb: 1 | 0 | 1 | 0 | 1 |
| sweeper-103-area1 | 6000 | 0xbb: 1 | 0 | 1 | 0 | 1 |
| random-108-area1 | 6000 | 0xbb: 1 | 0 | 1 | 0 | 1 |
| random-110-area1 | 6000 | 0xbb: 3 | 1 | 0 | 0 | 1 |
| random-112-area1 | 6000 | 0xbb: 3 | 1 | 0 | 0 | 1 |
| random-114-area1 | 6000 | 0xbb: 3 | 1 | 0 | 0 | 1 |

When each part left:

| Part | Departures | Seconds after the entrance | Within 5 s of each other |
|---|---|---|---|
| 0xbb | 3 | 92.0 to 92.0 | yes |

Every part that left in these games:

| Recording | Boss | Part | Kind | Frame after the entrance | Seconds | Health left | Shown by |
|---|---|---|---|---|---|---|---|
| sweeper-102-area1 | - | 0xbb | core | 5502 | 92.0 | 2 | emptied |
| sweeper-103-area1 | - | 0xbb | core | 5502 | 92.0 | 2 | emptied |
| random-108-area1 | - | 0xbb | core | 5502 | 92.0 | 2 | emptied |

## Later bosses

The first boss's readout on the next boss:

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit | Follows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| area2/sweeper-0-area2 | 2 | won | 29 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 28.8 | 0 | 0 | False |
| area2/sweeper-1-area2 | 2 | won | 42 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 42.0 | 0 | 0 | False |

No part left there.

A search of its own for the next boss:

First pass: 25 windows used, 0 dropped because the ship was hit, 43 numbers fit, 29 tested, 14 untested.

| Offset | Bytes | Order | With shots it | Windows with shots | Without | Refills | Dies at the next hit | Frames to the clear, lowered by 1 to set to 1 | A part |
|---|---|---|---|---|---|---|---|---|---|
| 0x133f | 1 | - | falls | 17 | 0 | 0 | 0 of 2 | 1317 to 317; 2083 to 315 | yes |
| 0x242 | 1 | - | rises | 6 | 0 | 0 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x181f | 1 | - | falls | 6 | 0 | 0 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x21d | 2 | be | falls | 6 | 0 | 2 | 0 of 2 | 1182 to 1182; 1738 to 1738 | no |
| 0x21e | 1 | - | rises | 6 | 0 | 3 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x2b6 | 1 | - | rises | 6 | 0 | 3 | 0 of 2 | 1719 to 1719; 2511 to 2511 | no |
| 0x2b3 | 4 | be | falls | 6 | 0 | 3 | 0 of 2 | 1191 to 1191; 1747 to 1747 | no |
| 0x182a | 1 | - | rises | 5 | 0 | 2 | 0 of 2 | 1718 to 1718; 2512 to 2512 | no |
| 0x1828 | 1 | - | rises | 5 | 0 | 3 | 0 of 2 | 1720 to 1720; 2512 to 2512 | no |
| 0x1829 | 1 | - | rises | 5 | 0 | 3 | 0 of 2 | 1720 to 1720; 2512 to 2512 | no |
| 0x243 | 2 | le | falls | 4 | 0 | 0 | 0 of 2 | 887 to 887; 1315 to 1315 | no |
| 0x244 | 1 | - | rises | 4 | 0 | 1 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x246 | 1 | - | rises | 4 | 0 | 1 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x248 | 1 | - | rises | 4 | 0 | 1 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x247 | 2 | le | rises | 4 | 0 | 1 | 0 of 2 | 1192 to 1192; 1748 to 1748 | no |
| 0x130e | 2 | le | falls | 4 | 0 | 1 | 0 of 2 | 100 to 100; 98 to 98 | no |
| 0x17a1 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | 842 to 842; 167 to 167 | no |
| 0x1828 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | 621 to 621; 1848 to 1848 | no |
| 0x1829 | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | 889 to 889; 1440 to 1440 | no |
| 0x182a | 1 | - | falls | 4 | 0 | 2 | 0 of 2 | 992 to 992; 1456 to 1456 | no |
| 0x1111 | 1 | - | falls | 4 | 0 | 3 | 0 of 2 | 842 to 6000; 167 to 6000 | no |
| 0x140b | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | 71 to 71; 2218 to 2218 | no |
| 0x140b | 1 | - | rises | 3 | 0 | 1 | 0 of 2 | 290 to 290; 2398 to 2398 | no |
| 0x179b | 1 | - | falls | 3 | 0 | 1 | 0 of 2 | 247 to 247; 2328 to 2328 | no |
| 0x128b | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | 290 to 290; 2398 to 2398 | no |
| 0x1592 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | 285 to 285; 235 to 235 | no |
| 0x1593 | 1 | - | falls | 3 | 0 | 2 | 0 of 2 | 247 to 247; 230 to 230 | no |
| 0x179b | 1 | - | rises | 3 | 0 | 2 | 0 of 2 | 290 to 290; 2398 to 2398 | no |
| 0x110b | 1 | - | rises | 3 | 0 | 3 | 0 of 2 | 6000 to 290; 6000 to 2398 | yes |

**Untested, so parts may be missing:**

- 14: it held 3 or more before a fall in 0 fights only (0x442, 0x1229, 0x1229, 0x1230, 0x446, 0x12eb, 0x73, 0x1710, 0x89, 0x119b, 0x3df, 0x3eb, 0x179a, 0x12c3)

The turret tests took 27724 frames, the core tests 167613.

| Offset in work RAM | Kind | Bytes | Order | Reads as | Starting value, in fights | Largest usual hit | Points when destroyed | Marker while in the fight | Fights without shots: its counter is |
|---|---|---|---|---|---|---|---|---|---|
| 0x133f | core | 1 | - | health left | 30 in 2 | 1 | not known | - | stands in 2 |
| 0x110b | core | 1 | - | damage done, up to 42 | 42 in 2 | 42 | not known | - | stands in 2 |

Parts whose counter still stands at the end of a fight without shots, with no marker found: 0x133f, 0x110b. Either they never leave, or it can't be seen.

Parts whose points aren't known, so that a kill and a departure are told apart by the size of the last fall: 0x133f, 0x110b. A bomb that kills one reads as leaving.

On the next boss's test fights (0 states, 0 windows): kills_sooner 0, falls_without_shots none, falls_with_shots none, wins_emptied 0, leaving_counted 0.

The first boss's readout on the older recordings:

| Recording | Boss | Result | Seconds | Damage done | Core left at its last damage | Core left at the end | Parts destroyed / gone / there / not yet there | Longest stretch without damage (s) | Parts that left with one usual hit's health or less | Falls larger than a usual hit | Follows |
|---|---|---|---|---|---|---|---|---|---|---|---|
| area3/sweeper-0-area3 | 3 | won | 22 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 22.5 | 0 | 0 | False |
| area4/sweeper-0-area4 | 4 | won | 100 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 100.4 | 0 | 0 | False |
| area3/sweeper-1-area3 | 3 | won | 143 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 142.8 | 0 | 0 | False |
| area4/sweeper-1-area4 | 4 | won | 44 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 44.3 | 0 | 0 | False |
| user/20261206T003216Z-8064-0006 | 1 | not won | 12 | 0.0% | 100.0% | 100.0% | 0 / 0 / 1 / 1 | 11.8 | 0 | 0 | None |
| user/20261206T003716Z-8064-0007 | 1 | won | 14 | 100.0% | 0.0% | 0.0% | 2 / 0 / 0 / 0 | 3.5 | 0 | 0 | False |
| user/20261207T002215Z-13413-0004 | 2 | won | 37 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 36.5 | 0 | 0 | False |
| user/20261210T183607Z-18336-0000 | 2 | not won | 1 | 0.0% | 100.0% | 100.0% | 0 / 0 / 0 / 2 | 1.2 | 0 | 0 | None |

No part left there.

0 older recordings left out.

## The picture test

**Not usable**, by the rule in plan.md. Settings, from the search set: {'filled': 1.0, 'flat': 0.7188231360748913, 'level': 48, 'rate': 0.045668058455114825, 'weight': 0.0}.

| Recording | Result | Signal's total | Seconds since the boss entered | Points since then |
|---|---|---|---|---|
| sweeper-100-area1 | won | 424.0 | 23 | 50040 |
| sweeper-101-area1 | won | 328.0 | 25 | 50030 |
| sweeper-102-area1 | won | 296.0 | 20 | 50040 |
| sweeper-103-area1 | won | 337.0 | 35 | 50070 |
| random-108-area1 | won | 358.0 | 90 | 50150 |
| random-110-area1 | won | 205.0 | 89 | 50150 |
| random-112-area1 | won | 280.0 | 76 | 50010 |
| random-114-area1 | won | 312.0 | 85 | 50000 |
| random-208-area1 | not won | 25.0 | 9 | 0 |
| random-201-area1 | not won | 0.0 | 14 | 0 |
| random-209-area1 | not won | 0.0 | 14 | 0 |
| random-203-area1 | not won | 69.0 | 9 | 0 |
| random-204-area1 | not won | 155.0 | 14 | 0 |
| random-205-area1 | not won | 105.0 | 14 | 0 |
| random-206-area1 | not won | 225.0 | 11 | 0 |
| random-207-area1 | not won | 2.0 | 13 | 0 |

## Checks

- checks.check_held (table): no held-out seed is played before the readout is frozen, a game that doesn't fit its set is replaced by the next unused seed and logged, and a game read back is the game played; 2 refusals, 26 games, 5 of them replaced
- checks.check_leaving (table): a part that leaves is never damage and a hit always is: on the made-up game the damage counted equals what the hits took, with turrets that roll away with any health left, hits of any size and a misleading byte beside the core, and with a boss that flies off itself; and each state change of a part; 22 courses; 15 fights in which 35 turrets left, 24 more in which 12 left with one hit's health, 15 without shots; hits never seen before, with a misleading byte as marker too; the boss flying off in 2 fights without shots and 14 with
- checks.check_memory (table): every number format reads and writes what Python's struct does, including a 68000's RAM kept as the host's words; 192 numbers in 7 formats
- checks.check_play (table): on scripted memory: a lost fight's recording stops 300 frames before GAME OVER, a game over after a paid kill or a departure doesn't undo it, the shared steps are set from the facts a game gives, either side of 45 s, and a reported step that fails is noted while a limit before the search ends the run; 4 games, 2 lengths of fight, 6 steps
- checks.check_players (Hypothesis): a seed always gives the same moves, no player presses Run, Select or the bomb, the shot is always held, and the arm without shots keeps the directions and the invincibility; 200 players' games of 1,500 frames
- checks.check_rule (table): each row of plan.md's three rules, and the values either side of each bar; 56 cases
- checks.check_search (Hypothesis): on a made-up game the search keeps exactly the real health numbers, tells core from turret, and keeps nothing when there are none: in every width, byte order and direction, filled in late, in 13 parts, and with an address that moves; 22 games, 7 of them with no health number; one with 13 parts; one whose health moves, reported as such
- checks.check_shared (table): src/bosshealth is the Gunbird experiment's at b1a46b4, by git's id of the folder, and a changed copy is refused; tree b14f87d2d4d9
- checks.check_split (table): no held-out recording opens before the frozen file is there and matches its hash; 5 refusals, 2 openings
- checks.check_store (table): finished items are kept and not made again, and the memory, disk and time limits stop a run after the item that crossed them; 5 stops, 5 items kept
- checks.check_watch (table): the adapter tells a killed boss from one that left, whichever way the game shows it, also across a savestate, reads the score's decimal digits, and keeps mini-bosses apart; 370 frames in 6 courses
- checks.check_windows (replay): on the real game: the savestate holds the work RAM, both arms start from equal memory, a state and its inputs always give the same memory, a written value reads back alone, the arms differ once shots are removed, a boss that left isn't beaten, also from a savestate, a lost ship is seen and ends the fight, and the invincible ship survives what kills it otherwise; 8 states; 0 of them go on differently from the game after a load (counted, and still used)

## Deviations from the plan

- The run went beside other experiments on the Mac. The plan's budget has it start after Gunbird's ends. That changes the time taken, not
  the results: the emulator is deterministic.
- The time log stops at the last code change. This run (15 minutes) and the writing of these notes aren't in the 50 minutes.

## Figures

- none

## Reproduce

```sh
./run.sh
```

With `UV_OFFLINE=1` it fails rather than download a package that isn't cached. The inputs' places are in src/gunhed.py (`PATHS`).

Expected wall clock: about 55 min by the plan's estimate. This run took 15 min.
Tolerances (plan.md): `kills_sooner: 1`; `falls_without_shots: 0.01`; `falls_with_shots: 0.02`; `wins_emptied: 0`; `losses_not_emptied: 0`; `leaving_counted: 0`; `pixel_rate_without_shots: 0.02`; `pixel_losses_below: 0`; `pixel_longest_flat_s: 1`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

**Written after the fact.** These notes interpret the run and change no outcome. They were checked only against what the run saved, without
a new run. One number, in note 4, comes from elsewhere and is marked. So they are leads, not findings.

"Not found" means that this search left no readout that passes. It doesn't mean that Gunhed has no boss health in memory.

**1. The readout's core, 0xbb, counts the parts that are left. It isn't health.**

- The boss has three parts, two wings and a body (seen in the frames in figures/local/). 0xbb goes from 3 to 0 in steps of 1. It had been
  noted as "parts left" before the run, while the settings were written.
- So it is flat while a part takes hits: the readout falls in 24 of 178 windows with shots, where the bar asks for half.
- The other number, 0x17bc, started at three different values in the five search fights, and never joined the eight won fights played without shots. Nothing shows
  that it is health.
- **The bars that were met don't show that it is health:**
  - `kills_sooner` (13 of 16) compares "set to 1" with "lowered by 1". In 9 of the 13 the lowered game never cleared the area within 6,000 frames, though the
    unchanged game did. So lowering this count seems to stop the boss from being beaten, which health wouldn't do. Setting it to 1 does have a
    real effect: 12 of 16 clear at least 300 frames sooner than the unchanged game.
  - `wins_emptied` (7 of 8) is nearly automatic for a count of parts left. The win that misses it is random-110, whose count went from 2 to 0 at once and was read as leaving.
  - `losses_not_emptied` (8 of 8) says little: these fights last 9 to 14 s, and in 6 of them no part was lost.

**2. The boss loses parts without a shot being fired, so two bars may be out of reach here for any readout.**

- In all 8 held-out wins played without shots 0xbb fell, and in 5 of them to 0. One of the five search fights without shots also lost a part.
- With the ship parked in a corner, the boss kept all 3 parts. So the likely cause is the invincible ship touching it. The run doesn't show the
  touch itself.
- If so, these falls are real damage, and `leaving_counted` (8, bar 0) counts it against the readout. The same goes for `falls_without_shots`: 6 of 178 windows,
  where the bar allows 3. If so, a readout of the true health would probably fail them too. It would then be
  "not found" by the rule, whatever the search had kept. If it failed only `leaving_counted`, it would be "partly".
- The plan's amendment names this risk. The bars stay as approved, and so does the outcome.

**3. Where the health may be: a byte for each enemy at 0x1338 to 0x133f.**

- *Area 2's boss, 0x133f:* starts at 30 and falls by 1 a hit, never without shots. Set to 1, the area was cleared 1,000 and 1,768 frames sooner, in both
  states tried. It had no held-out test.
- *Area 1's mini-boss, 0x133c and 0x133f:* start at 4 or 6. Set to 1, the next hit paid 200 points, in all three states tried of each. That fight counts 8 parts, and
  there are 8 bytes here.
- *Area 1's boss, 0x133e:* of the numbers tested it fell in the most search windows, 23 of 41, never without shots and with no refill. It stood at 16 in
  all three states tried.
- *Why the search dropped 0x133e:* it keeps a number if, set to 1, the next hit pays points or the area is cleared sooner. Neither happened. A part that pays nothing
  and leaves two others alive would pass neither test, even if the number is its health. Whether that is so here isn't shown.
- *A follow-up would need to:* set each of these bytes to 1 on the search fights and see whether 0xbb falls at the next hit. Then run a held-out test on new
  seeds, with a ship that stays clear of the boss. The held-out fights here are used up.
- **This lead isn't being followed:** Zoey has decided against more boss-health runs.

**4. Does a fall ever land on the frame in which a ship is lost?** On Gunbird one did. Here no fall can be tied to a lost ship, but the run hardly tests it:

- the search games and the 8 wins are played invincible, so no ship is lost;
- the 8 lost fights stop 300 frames before GAME OVER, and the last ship seems to be hit later than that: 77 frames before it, in games
  played while the settings were written. **That number isn't in this run's saved output,** and the held-out losses weren't checked for it;
- in the user's recordings, the lost fight has no fall. Her won fight has some. A lost ship sends the game back to a checkpoint and ends the fight, so a fight that is
  won shouldn't contain one. The run didn't save the frames of her ship losses, so that is an inference.

**5. What the user said about the game:**

- **Area 1's boss leaves after 92 s: true in every fight in which it lived that long.** With all 3 parts left it gives 11 ships, 20 bombs and about 150,000 points. With a part gone it gave none
  of that. A kill pays 50,000. For reward work: a reward for lives or score would teach an agent to wait.
- **Mini-bosses halt the scroll: true for the ones in Areas 1, 2 and 4.** Area 3 has none. The next fight comes a fixed time after each ends (within 21 frames for Area 2's).
- **No other boss left within 200 s,** up to Area 4, in one game. Area 2's mini-boss ended by itself after 124 s, without the leaving mark, with no part left and 30,000 points paid: as after a kill, with no shot fired.
  This corrects the plan's amendment, which says that each was left alone for 200 s and none left. Why it ended isn't known. The amendment also says that touching this mini-boss hurts it, so touch
  is possible, but the ship was parked in a corner and this wasn't tested.
- The boss's readout doesn't follow the first mini-boss, nor any later boss.

**6. The picture test failed one bar of three.** One lost fight (random-206) has a higher total, 225, than the lowest win (random-110), 205.

**7. No health bar** shows in the three frames that show Area 1's boss, of the five written. The other two come after the fight.

**8. The 50 minutes bought a search that found nothing.** So they aren't yet the price of a game whose boss health is mapped.

From the run:

- Peak memory 0.13 GB.
- 0 held-out windows were dropped because the ship was hit. In the others without shots, 0 parts left; that isn't counted as damage.

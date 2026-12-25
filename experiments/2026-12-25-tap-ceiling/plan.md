---
id: 2026-12-25-tap-ceiling
title: tap-ceiling - can Gunbird's first boss be killed through the agent's controls before it leaves
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 120
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrun]
approved: Zoey 2026-12-25
---

# tap-ceiling - can Gunbird's first boss be killed through the agent's controls before it leaves

**Question.** Holding the shot fires once, so it must be tapped, and our agents tap less and less: 3.6 new presses a second at the boss at the
start of the long run, 2.2 and 1.9 at 60M steps. Left alone, the boss leaves after about 2 minutes 20. Can a player that fires through the
agent's controls kill it before that, and how much does the way of firing decide it? Nothing is trained.

## Hypothesis

On and off by turns kills in time in most fights. For the coin flip I have no firm expectation, which is why it is measured. No paper's claim is under test.

## Premises

- P1: A scripted player that taps 3 frames on and 3 off, aims at the boss and gets lost ships back killed it in 16 of 16 games, 96 to 127 s after it enters (prior: development games of 2026-12-21-gunbird-boss-table, from the game's start and partly with bombs)
- P2: The table of enemies in the game's memory gives each part's place and health (prior: the same plan, "What the development fights showed")
- P3: Each lost ship takes 1/8 of the health that the boss's last form has left (prior: the same plan, so a player that gets its ships back is helped by dying)
- P4: 10,000 points in a step together with a change of the word at 0x7908 say that the boss was killed (prior: right on 219 of 221 kills and on all 87 outlasted bosses, 2026-12-24-long-run)

## Success criteria

No claim is tested, so there are no verdict lines. The reading was fixed by the brief before any fight. "In time" means before the boss leaves by itself.

| Outcome | Reading |
|---|---|
| `flip48` kills in time in under 10% of fights, and `turns15` in over 50% | The controls or the firing are the limit. A fire action that taps by itself comes first |
| `flip48` kills in time in over 50% of fights | Firing isn't the limit. Look at position |
| Anything else | The numbers are reported, without a reading |

Both starts (below) count together, and each is also shown alone. If they fall into different rows, the results say so.

- tolerance killed[flip48]: 0
- tolerance killed[turns15]: 0

## Method

**The player.** It starts from the moment the boss enters in each of Zoey's 13 recorded wins. It stays under the boss's biggest part (the one that started with the most
health, of equals the one with the least left), 64 pixels from the bottom. It never dodges and never bombs. When a ship is lost, it is given back. The move is chosen every
4 frames in every arm, by the same rule and without stickiness, so that only the firing differs.
**It is an upper bound that no careful dodger reaches:** it sits under the boss, and P3 helps it. How much of the last form went by lost ships is therefore reported.

**The firing.** Sticky as in training: on every frame, not on every decision, the last frame's button is repeated with a chance of 0.25.

| Arm | Decisions a second | Shot | Sticky |
|---|---|---|---|
| `flip48`, `flip37` | 15 | A coin flip, down with 0.48 or 0.37 | Yes |
| `C-start`, `GLR-start`, `C-60M`, `GLR-60M` | 15 | What the agent chose at the same moment of its own fights | Yes |
| `turns15`, `turns15-clean` | 15 | On, off, on, off | Yes, no |
| `three` | 60 | 3 frames on, 3 off | No |
| `flip60`, `turns60` | 60 | A coin flip at 0.48; on, off by turns | Yes |
| `places` | 15 | `flip48`'s, but the ship goes where the 60M agents were at that moment of their fights | Yes |
| `never` | - | Never: a check, one seed | - |

**The agents' shots and paths.** Only one game a stage was filmed, but every measured game can be played again exactly. The first 13 full games of each of the four
agents are played again, and each must give its stored result. Where a fight was shorter than ours, the agent's next one that lasted so long goes on from the same moment.

**The starts.** Each fight is played from two: full power (level 3), and as just after a lost ship (level 0). Both are written into the game's memory.

**How many.** 13 wins, 2 starts, 3 seeds: 78 fights an arm. A seed sets the coin flips, the stickiness, the agent's game and a wait of 1 to 30 frames, the same for every arm.
Ranges (95%) draw whole recordings, 10,000 times.

**Measured:** share killed in time (`killed[arm]`), time to the kill, the big parts destroyed, points, the last form's health left and what lost ships took of it, ships lost, and new presses a second: as
chosen, which is how the agents' numbers are counted, and as the game saw them.

**Checks that can fail:** a recorded win's own presses, fed through this experiment's player, kill on the recording's frame; `never` never kills; stickiness changes the presses at the rate it should.

## Budget

2 hours with everything, at most two processes at once on the Mac, 3 GB of memory and 1 GB of disk. About 1,000 fights at an estimated 6 s are 50 minutes. No downloads and no GPU.

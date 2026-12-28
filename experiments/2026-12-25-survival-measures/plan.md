---
id: 2026-12-25-survival-measures
title: survival-measures - do the long run's agents dodge the first boss, and why are they worse in stage 2?
claims: []
assumptions: []
status: done
gpu: no
budget_wall_min: 270
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-25
---

# survival-measures - do the long run's agents dodge the first boss, and why are they worse in stage 2?

**In short**

- **Question:** the agents of `2026-12-24-long-run` learned to survive Gunbird's first boss in full games. Is that dodging, or a safe place in one pattern? And why do they lose more ships in stage 2?
- **Three measurements on saved agents, nothing is trained:** full games without bombs; where the ship sits during the boss fight; stage 2 from equal starts, with and without bombs.
- **Agents:** the two starting agents, and both runs at 40M and 60M steps. 80M too, if its snapshots arrive before the games end.
- Zoey approved the outline in chat on 2026-12-25 ("Lets run those measurements on the mac"). The marks below were fixed before any game was played.

## Hypothesis

None held firmly. For dodging: at 60M, 32 of `C-seed1`'s 100 full games pass the boss with no ship and no bomb lost. Against it: from places in the middle of recorded wins, without bombs, the same agents still lose 4.7 and 7.8 ships a minute. No paper's claim is under test.

## Premises

- P1: The games repeat the last action by chance, with probability 0.25, so a fixed list of buttons can't be a route: the ship must be steered by what is seen (prior: the long run's setting, in training and in these games)
- P2: Standard RL can learn one route and fail when something is put in its way [[eysenbach2022maximum#C7]]
- P3: A stored full game is played again exactly from its seed on this Mac (prior: checked in the run on every game with bombs)
- P4: Marion's shots go straight up, so they can only hit what is above the ship (prior: the harness's notes on Gunbird; stars that seek enemies come at power 2 and 3)

## Success criteria

No claim is tested, so nothing here gives a verdict on one. **A difference counts** only if its 95% range leaves out "no difference" and it is at least this large: 15 of 100 games for a share of games, a factor of 1.5 for ships lost per minute.

**1. Without bombs** (per agent at 40M and 60M; the button does nothing, which is `nobomb` in the long run):

| Reading | When |
|---|---|
| **Doesn't need bombs** | the share of games past the boss falls by less than 15 of 100, and ships lost per minute at the boss are at most half the starting agent's, both without bombs |
| **Carried by bombs** | fewer than half as many games get past the boss as with bombs |
| **Partly** | anything else |

**2. Where the ship sits** (per agent, over the boss fight of its 100 full games with bombs):

| Question | Yes when |
|---|---|
| **One path?** | at the same moment of the fight, the ships of two games are at most 24 pixels apart (median over pairs and moments; the ship is about 32 wide, the picture 224 x 320). First for games of the same snapshot, then for all games of the agent; one of the two is enough |
| **One place?** | one square of 48 x 48 pixels holds at least half of the time. First with a square of its own for every snapshot, then with one for all; one of the two is enough |
| **Moves out of the way?** | balls come within 12 pixels at most 0.8 times as often as they would have if the ship had moved as it does from the same place without a ball near, and the range stays under 1 |

- **Dodging:** no path, no place, and it moves out of the way. **A safe place or route:** a path or a place, and it doesn't move out of the way. **Both:** a path or place, and it moves. **Neither shown:** the rest.
- **Why per snapshot:** an agent at 40M or 60M is four networks. Each could have a route of its own, which the pooled numbers would hide. (Settled on 2026-12-25 after the code review, before any game was played.)
- The clean games (past the boss, no ship lost and no bomb dropped there) of `C-seed1` at 60M are set beside the rest in the same way, and beside its other games past the boss. They ended with 0 or 1 bomb, so "no bomb dropped" partly means "none to drop": the results say how many bombs each agent has when the boss comes.

**3. Stage 2 from equal starts** (per agent at 60M), ships lost per minute:

| Reading | When |
|---|---|
| **Stage 2 itself** | without bombs, stage 2 costs at least 1.5 times as many ships per minute as stage 1's way to the boss, and the range stays above 1 |
| **What it arrives with** | not the first, and in the full games stage 2 costs at least 1.5 times as many as from equal starts with bombs, and the range stays above 1 |
| **Neither shown** | anything else |

- **Whether stage 2 play got better** since the start: 60M against the starting agent, the same mark. If stage 1 got better and stage 2 didn't, what was learned doesn't carry over.
- **Whether bombs matter there:** with against without, the same mark.

## Method

**Games.** The long run's settings: one decision in 4 frames, the last action repeated by chance 0.25, up to 30 frames of waiting at the start, actions drawn as in training. An agent at 40M or 60M is its four snapshots (37 to 40, 57 to 60), 25 games each, as in the long run.

| Set | Games per agent | Start |
|---|---|---|
| Full, with bombs | 100 | a new game, the long run's own seeds. Its files hold only totals, so the games are played again to get the positions. Each must come out as stored, and is compared as soon as it ends; a difference stops the run |
| Full, no bombs | 100 | the same seeds |
| Stage 2, with bombs | 100 | below |
| Stage 2, no bombs | 100 | the same places and seeds |

- **Equal starts:** the first moment of stage 2 in which the ship can be steered, cut from Zoey's 13 recorded wins. Ships, bombs and power are set to a new game's: 3, 2 and 0. The 100 games go round the 13 places, the same ones with the same seeds for every agent. A game ends when the ships are gone or stage 3 begins.
- **Stage 1 to compare with:** a new game has the same 3 ships, 2 bombs and power 0, so the full games are that comparison.
- **Order:** rounds of 20 games of every set of every agent. If the time for games ends early, the whole rounds are reported with their number, and `--resume --games-min <more>` goes on.
- **Ships lost per minute:** ships lost over minutes in play, over all games. It mixes early and late moments, so the median time to the first lost ship is given too.
- **How far:** seconds until the last ship, and the share that reaches stage 2's boss.

**Kept per step of the boss fight:** the ship's place, whether it can be steered, the shot and bomb, ships, bombs, points, the boss's parts and all balls (the long run's sprite codes 3597 to 3617). They come from the game's memory; no agent sees them.

**The ship's place**

- **Spread:** squares of 16 x 16 pixels: the share of time in the five commonest, and in the best 48 x 48 square.
- **Paths:** every second of the fight up to 120, all pairs of games with a ship in play. Beside it, the distance at unrelated moments: a path shows as a much smaller distance at the same moment.
- **Distance to the boss across,** and **in line:** the ship is below a part of the boss that is on the picture, so that a shot straight up would meet it. Checked by the points per shot in line and out of line.
- **Balls near:** a ball within 48 pixels, the ship steerable, no bomb going off. Movement over the next 8 steps (half a second) is compared with moments without one, at the same place (16-pixel square) and with the same last move.
- **Moving out of the way:** for each such moment the closest that any ball really comes in those 8 steps, against the closest it would have come to the path that the ship took from the same square, after the same last move, with no ball near, in another game.

**Ranges:** 2,000 draws of whole games, with the same seeds drawn for every condition compared. They cover the luck of the games, not that of training: there are two runs.

**Checks that can fail,** in `src/checks/`: a planted fixed path and a planted place are found, a planted wanderer is not; a planted dodger moves out of the way, and one that wanders without looking doesn't; phases, rates and ranges by hand. In the run: every full game with bombs equals the long run's stored file; no game without bombs ever drops one; all agents' stage 2 games begin with the same memory, byte for byte, per place and seed, and with 3 ships, 2 bombs and power 0.

### What it can't show

- How well an agent trained without bombs would play. These learned with bombs, and without them they meet situations they never practised.
- Whether stage 2 is harder than stage 1 for anyone. Stage 2 has other enemies, so a higher loss there may be the stage and not the agent. Only the change since the starting agent speaks about learning.
- The 100 stage 2 games share 13 places, and the ranges draw single games, so those against stage 1 are somewhat too narrow. All agents get the same places.
- Missiles and the boss's body count as neither balls nor dodges.
- Anything about another game or character.

### Added after the results: the button let go

Written on 2026-12-25 after the first results were known, and before any game of this test was played. Asked for by the supervisor.

- **Why:** the first games without bombs left out every action with the bomb button and drew from the rest. That also threw away the moves that come with the button, so they don't show whether these agents need bombs.
- **The change** (`analysis/let_go.py`): the agent chooses as always, with the same draws. Its move and shot are kept, and only the bomb button is let go before the game gets it.
- **Games:** the same seeds and the same stage 2 starts, 100 of each. First the full games of both starting agents (the mark compares with them) and everything at 60M and 80M. Then 40M and the starting agents' stage 2, if there is time. At most 86 minutes, what the plan's 180 had left.
- **Marks:** those of measurements 1 and 3, unchanged, with these games in place of the first ones "without". Measurement 1 for each agent at 40M, 60M and 80M; measurement 3 is the plan's at 60M, and is given at 40M and 80M too.
- **Checks on every game, as it ends:** the same move and shot as chosen on every step; no step on which the game gets the bomb, read from the buttons that the harness held; until the agent first chooses a bomb, the game equals the normal one of its seed, and all of it if it never does. A fault stops the run.
- **The bomb count can still fall** without the button: touching an enemy at power 0 takes a bomb. A fall at a higher power counts as a fault.
- **What it still can't show:** how an agent would play that had learned without bombs. The agent now sees bombs in hand that don't go off when it presses, which it hardly met in training.
- The first games stay in the results, called what they are: "bomb actions left out". They get no reading.

## Budget

- **180 minutes of games,** four processes, 4 GB of memory, 1.5 GB of disk. The stored games took 8 to 18 seconds each, so 2,400 games should take about 130 minutes. 80M adds about 800 games and is played last, only if it fits.
- Checks, trials and analysis: about 90 minutes. No downloads, no GPU. No separate reproduction is planned: snapshots, recordings and ROM stay on this Mac, where `run.sh` can be run again.
- The games wait until the tapping test has reported and the long run's own test games are done.

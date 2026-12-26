---
id: 2026-12-26-strong-shot
title: strong-shot - why do the color agents lose their ship sooner when its shot is stronger?
claims: []
assumptions: []
status: done
gpu: no
budget_wall_min: 180
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-26
---

# strong-shot - why do the color agents lose their ship sooner when its shot is stronger?

**In short:** a measurement on two trained agents (4-frame, color, 80M). Nothing is trained. Zoey asked for it in chat on 2026-12-26; the arms and marks are the experimenter's, committed before any scored game, and she hasn't read them.

**Seen before this plan was written.** The stored games of `2026-12-26-points-pay`: at the boss seed 2's ship lasts far shorter with the strong shot (18 pairs), seed 1's doesn't clearly (9 pairs). And trials of the mechanics on game seeds 5000 to 5002, which are not scored: with nobody firing and the ship on the same path, enemy bullets fly 0.5 pixels a frame faster at shot levels 2 and 3 than at 0 and 1 (2.0 becomes 2.5, 3.5 becomes 4.0). So cause D below was already likely. How much of the shorter life it explains was not known.

## Hypothesis

The game makes enemy bullets faster for a ship at level 2 or 3, and that explains at least half of the shorter life, at the boss and before it.

## Premises

- P1: Small errors away from the states a policy was trained on can add up over a game, so an unfamiliar strong ship is a real rival cause [[ross2011reduction#C1]]
- P2: The stronger shot shortens these agents' ships' lives (prior: the pairs of `2026-12-26-points-pay`, 8 s against 35 s for the first ship, both agents together)
- P3: The first boss has forms that end by health or by a timer (prior: measured in `2026-12-25-tap-ceiling`)

## Success criteria

No paper's claim is tested, so there are no verdict lines. Each agent is judged by itself, at the boss and before it. Ranges are 95%, from drawing whole games (all draws of a game together).

**Life:** seconds from the change to that ship's loss, counted up to 60 s at the boss (or the stage's end), and up to the boss's entrance before it. **Drop:** mean life of `weak` minus that of `strong`. There is something to explain only where the drop's range is above 0; elsewhere every cause is "nothing to explain".

An arm's **share** is the part of the drop that it gives back (arms made from `strong`) or brings about (arms made from `weak`). For each cause:

- **yes:** a share of at least 0.5 with a range above 0;
- **no:** the share's range lies below 0.5;
- **open:** anything else. Where a cause has two arms, both must say the same, or it is open.

| Cause | Arms |
|---|---|
| A. The fight changes: more damage | `strong, weak's damage` and `weak, strong's damage` |
| B. Thrown off by the look of a strong ship and its shot | `strong, slow bullets, weak's damage`: what is still missing to `weak` is B's share |
| C. Only the suddenness | `strong early`: the level set as the boss enters, 19 s sooner. Before the boss the level is set at the first step, so nothing is sudden there |
| D. The game's own answer to the shot's level: faster bullets | `strong, slow bullets` and `weak, fast bullets` |

Also reported, without a mark: `strong, no fire` against `weak, no fire`; how far the action chances move between the weak and the strong picture of one moment; bullets and enemies by level on one path; the 20M and 40M snapshots; Zoey's ships by level.

**Enough pairs:** 40 games with 3 draws each at the boss, 60 with 2 before it. With a spread of a factor 2 in life, a halved life is about 5 standard errors from none, if only the games count.

## Method

- **The branches.** The agent plays game seeds 1000 and up as in its tests, to the moment of the change: 280 decisions after the first boss enters, first ship still there (the first 40 such games; fewer if 100 seeds don't have them), or the first decision in play. The emulator's state is kept. Every arm goes on from that same state with the same seeds for sticky buttons and choices. The level is written into memory (level 3 lasts 900 frames of firing, then 2; before the boss the level is 2).
- **Bullets.** Each new enemy bullet's speed is changed by 0.5 pixels a frame along its own direction, at most 2 frames after it appears. "Slow" and "fast" hold whatever the level becomes later.
- **Damage.** An unhittable twin of the other arm plays on from the same state with the same seeds, and its enemies' health is recorded. After each decision the arm's enemies get the health of the twin's at that moment (same record, same starting health; at least 1). Before the boss this can't be done well, as most enemies die from one hit, so A is judged only at the boss.
- **No fire.** The shot button is let go in every action; the bomb stays.
- **Checks that can fail.** The agent's game up to the change equals the stored one. The same arm played twice, with others between, is the same. Writing back unchanged values changes nothing. With no fire the score doesn't rise and the enemies' health doesn't fall. On one path without fire, strong with slow bullets has the bullets of weak within 2 pixels, and weak with fast ones those of strong. The written health is read back, and a boss part set to 1 dies at the next hit. The analysis finds a planted cause in made-up lives and none where none was planted.

**Changed before the games before the boss (09:20, none of them played yet).** More trials on unscored seeds showed that before the boss level 2 makes no bullet faster (level 3 does); at the boss levels 2 and 3 both do. So `strong, slow bullets` and `weak, fast bullets` would test nothing there, and D's answer before the boss is "no" by the game's own rule. They are replaced by `strong, tougher enemies` for cause A, with the same marks: every enemy gets 1.5 (seed 1) or 3 times (seed 2) its health as it appears, the factor at which as many enemies are on screen as with the weak shot, set on 12 unscored games an agent. B has no arm there; what A leaves unexplained can be B or something else.

**Corrected after the games (10:55).** The "no" for D before the boss was wrong: a ship that starts at level 2 collects power-ups and is at level 3 for part of the time, where bullets are faster. D before the boss is open. No mark was changed.

### The look test

Added on 2026-12-26 at 11:46, after the results and their first review, and written before any scored game of it. The arms above couldn't tell whether the strong ship's look costs life in the harder fight.

**The harder moments.** From each game's moment of the change an unhittable strong ship with slow bullets fights on. Two moments are kept: **one part left** (of the boss's first three parts; the bullets pile up from there) and **second form** (its parts have appeared).

**The arms,** from the same moment with the same seeds: `weak look` (level 0) and `strong look` (level 3), both with slow bullets; and `weak look, fast bullets`, to show that the test finds an effect that is known. In every arm the boss's parts get their full health back after every 2 frames, so the damage is the same (none) and the fight stays where it is. No ship can be hit in the first second. Life counts up to 60 s.

**Number:** the 37 (seed 1) and 40 (seed 2) boss games above, 3 draws each, every draw with its own way to the moments. **Cost** is 1 less the mean life of `strong look` over that of `weak look`; ranges as above. The gap to explain was 43% (seed 1) and 50% (seed 2).

**Marks,** each agent by itself, at **one part left**:

- **the look costs much:** a cost of at least 25% with a range above 0;
- **it doesn't:** the range lies below 25%;
- **open:** anything else.

**The second form** is judged one way only. Trials showed that the game fires up to 15% more bullets there at levels 2 and 3, which slowing doesn't undo (8 to 11% of the bullets have no partner, and the 2% limit of the other checks fails; at one part left it is 0%). That can only hurt the strong look, so a range below 25% says "it doesn't", and anything else is open.

Cause B at the boss becomes **no** for an agent if both moments say "it doesn't", **yes** if one part left says "costs much", and stays **open** otherwise.

**What it can't show:** the strong look has been there since the change, while the weak look is new at the moment, so a cost of any sudden change falls on the weak look and could hide some of the strong one's.

**Seed 1 at level 0.** Its 5 games that came to the boss at level 0 got little back when damage and bullets were undone. New seeds 1100 to 1299 are played, and each that is at level 0 at the change gets `weak`, `strong` and `strong, slow bullets, weak's damage`, 3 draws. The mark is cause B's above, on the new games alone; with about 10 games "open" is likely.

## Budget

180 minutes in all, writing included. A decision takes about 6 ms, so the arms take about 60 minutes of play on up to three processes. No GPU and no downloads.

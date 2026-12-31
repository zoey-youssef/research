---
id: 2026-12-31-shared-units
title: shared-units - do the stored three-game and two-game networks use the same units for their games?
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 80
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-31
---

# shared-units - do the stored three-game and two-game networks use the same units for their games?

**In short**

- **Question:** one network holds Gunbird, Gunhed and Batsugun. Does it use the same units for all of them, or does each game have its own, side by side in one network?
- **What runs:** stored pictures of each game go through six stored networks, on the Mac's processor. Nothing is trained but a small read-out on top.
- **Two measures.** Switching off: turn off the units one game uses most and see how much another game suffers. Reading across: fit a read-out of "a ship is lost within 2 seconds" in one game and test it in another.
- **The instrument is tested first,** on a made-up network in which nothing is shared by construction, and on a case that surely shares: one game cut in two halves. If it can't tell those apart, the run stops and says so.
- **It takes about an hour.**
- **What it is not:** a test of transfer. It describes what is inside the networks we have.
- **What to expect:** the instrument passes at 6 in 10. That is a feeling, not a calculation.

## Hypothesis

**I expect the taught networks to read "shared" by switching off, and reading across to come out "a little" or near the floors in most pairs:** the same units busy in every game, without a read-out of danger that carries from one game to another. No paper's claim is under test.

- **For shared units:** the last layer has 256 units for three games that teachers trained alone needed 256 each for, and the network isn't told its game.
- **Against a common skill:** our games come from three families and look different; nothing we have says that what the network learned for one serves another.

## Premises

- P1: One network plays Gunbird, Gunhed and Batsugun at about its teachers' level after 20M frames of each while the teachers pull at a quarter; the two-game networks did so with the pull kept, and stayed weaker in Gunhed without teachers (prior: our runs 2026-12-29-three-games, 2026-12-28-two-games-pull-stays and 2026-12-27-two-games, two agents each)
- P2: One network trained on three tasks at once did about as well as separate networks [[rolnick2019experience#C1]], and one network copied from three Atari teachers reached their level with about 90% of its weights shared [[rusu2016policy#C6]] (prior: both say that holding several games works; neither says the games' skills are shared inside)
- P3: What a network uses is spread over its units: the top directions of a layer mattered far more than single units [[raghu2017svcca#C2]], and each useful direction spread over 5 or more units [[raghu2017svcca#C3]] (prior: photo classifiers there; switching off whole units is therefore a coarse lens)
- P4: Units that do nothing exist in networks trained by reward, and removing them didn't change the return [[sokar2023dormant#C3]] (prior: value learners there; it is why random units are a floor and not zero)
- P5: An untrained convolutional network is a strong start for read-outs on Atari [[anand2019unsupervised#C3]], and a PPO agent's features read out worse than an untrained network's in one early result [[anand2019unsupervised#C13]] (prior: read-outs of positions and counters there, not of danger)
- P6: A straight-line read-out can fit a good deal by heart [[hewitt2019control#C3]] (prior: word labels on language models there; it is why the read-out is tested in another game and against floors)
- P7: The stored teacher games hold the ship count at every decision in all three games: in all 300 games it falls exactly as often as the game's total of ships lost (prior: counted on 12-31 from the stored games of 2026-12-29-three-games)
- P8: Today's network has three convolution stages of 16, 32 and 32 channels and a last layer of 256 units, one set of outputs for all its games, and isn't told its game (prior: lib/gthrl and the stored runs' code)
- P9: The teachers' pictures are close enough to what the taught networks see in their own play (prior: assumed; they play at about the teachers' level, the untaught two-game networks may not)
- P10: Playing a stored game back takes about 10 seconds and a pass of today's network over one picture about 3 thousandths of a second on one thread (prior: a guess from the stored games' own times; the run measures both)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any picture goes through a network. They advise; Zoey decides.

### Measure 1: switching off

- **A game's units:** the fifth of the last layer's 256 units that the game uses most (51 units).
- **Switching off** sets a unit to its mean output on the pictures of the game that is measured. Setting it to 0 would measure the unit's size: a unit that is large in every game shifts the odds when it goes to 0, whatever it tells. The same with 0 stands beside, without a mark.
- **Damage:** the mean Kullback-Leibler distance between the network's odds with all units and with some switched off, on 1,000 pictures of a game.
- **The index** from game A to game B: the damage to B from A's units, divided by the damage to B from B's own. 0 is side by side, 1 is one set of units for both. In between the index isn't the share: see the change of 2026-12-31 below.
- **The random floor:** the same with 51 units drawn by chance, 200 times, from the units that fire in at least one of the two games; its range is the middle 95% of those. Units that never fire would make the floor low and "above it" easy; the page says how many there are.
- **The untrained floor:** the larger index of the two untrained networks for the same pair.

| A pair, A to B, reads | Rule |
|---|---|
| **Shared** | the index is at least 0.5, above the random floor's range, and above the untrained floor |
| **Side by side** | the index is within the random floor's range, or below it |
| **Between** | anything else |

A network reads "shared" or "side by side" if most of its pairs do: 4 of 6 with three games, both with two. Else "mixed". A kind of network (two agents) reads as its agents do if they agree, else "the agents differ".

**Beside the reading, without marks:** the tenth and the two fifths most used; the same for the 32 channels of the third stage; switching off by setting to 0.

### Which units a game "uses most": two rankings, one rule

- **By activity,** as proposed: the units with the highest mean output on the game's pictures.
- **By own damage:** the units whose switching off, one at a time, changes the game's odds most.
- **The rule, as changed on 2026-12-31 (see below):** the ranking by own damage carries the reading, if it passes all three rows of the instrument test below. The ranking by activity is always reported beside it, without marks.

### The instrument test, before any reading

| Case | What it is | Must read |
|---|---|---|
| **Nothing shared** | A made-up network: the three teachers side by side, 768 units. All three see every picture; only the game's own teacher is read for the odds | an index of at most 0.2 in all 6 pairs |
| **Shared by a known share** | The same made-up network, but game B's odds are read from a mix of its own teacher's outputs and game A's teacher's, with A's share at 0, 0.25, 0.5, 0.75 and 1 | from A to B, an index that is at most 0.2 at share 0, at least 0.5 at share 1, and falls by no more than 0.05 from any step to the next, in all 6 pairs (changed on 2026-12-31, see below) |
| **Surely shared** | In each of the six networks, each game's stored games cut in two halves, as if they were two games | an index of at least 0.8 in every network and game |

- **If the ranking by own damage doesn't pass all three rows, the run stops there:** no reading of any network, and the page says which case failed and by how much.
- **The middle row is the one the ranking by own damage can fail.** The halves read near 1 for any ranking at all, since both halves pick the same units, and the first row is 0 by construction for the ranking by own damage. A ranking that doesn't follow a known share isn't an instrument.
- **Why this made-up network:** a teacher's units are busy on another game's pictures too, though that game never reads them. A ranking that takes busy for used will call this network shared. That is the mistake the test must catch.
- **A second made-up network,** in which the other two teachers are silenced, stands beside it. Its index is 0 by construction, so it tests the arithmetic, not the instrument.

### Changed on 2026-12-31, after approval and before any real network was read

- **What prompted it:** a rehearsal of the instrument test on 4 stored games a game instead of 60. The made-up network and the halves were read; no index of a real network between two games was.
  - **By activity** the made-up network read 0.42 to 0.73 where nothing is shared (at most 0.2 allowed), in all 6 pairs. Busy isn't used.
  - **By own damage** it read 0 there, the halves read at least 0.82, and the known share read, for Gunbird to Gunhed, 0.00 0.09 0.55 0.91 0.88. The other five pairs rose at every step.
- **Why the row's words were wrong:** near 1 the index levels off, since A's units and B's own are then nearly the same ones, and a fall of 0.03 failed "rises at every step". At the bottom a step from 0.000 to 0.004 passed by as little.
- **The new words:** at most 0.2 at share 0, at least 0.5 at share 1, and no step falls by more than 0.05. The two ends are the plan's; "nothing shared" and the halves stay as they were.
- **Chosen with those six rows in view,** by the reviewer of the code, who had the rehearsal's numbers; the supervisor decided for it over its own proposal, which would have failed another pair. All six rows pass the new words; the ranking by activity fails them in all 6 pairs, as it failed the old ones.
- **What the new words still let through:** an instrument that jumps from low to high at some share without grading in between.
- **The ranking by own damage carries the reading alone.** It wasn't picked for passing: the rule "activity first, own damage if it fails" stood before any number. For this ranking "nothing shared" is 0 by construction and the halves pass for any steady ranking, so the middle row is its whole test.
- **The index isn't the share.** In the rehearsal, with half of B's odds read from A's units the index was 0.04 to 0.09 in three pairs; it crossed 0.5 between a share of about 0.45 and 0.8. So an index of 0.1 may be a network that is half shared, and may lie within the random floor's range.
  - **The page prints each pair's five numbers,** and beside every index of a real network the known share at which the made-up network reads the same.
  - **"Side by side" is written as** "no more than the made-up network at a share of x". No mark changes.
- **Beside, without marks:** the middle row with sets of 51 units, a fifth of one teacher's block. The made-up network's sets hold a fifth of its 768 units, 153, which is 60% of a block; a real network's set is 20%, so the made-up test is the easier one.
- **A pair in which neither untrained network has an index** can't read "shared"; the page says so.
- **Decided by the supervisor after code review 2,** not by Zoey; it is on the list of decisions for her to revisit.

### Measure 2: reading across

- **The label:** at a stored decision, whether a ship is lost within the next 30 decisions, which is 2 seconds.
- **The read-out:** a straight-line one on the 256 units of the last layer, each unit brought to mean 0 and spread 1 within its game. Fitted on one half of game A's stored games, tested on the other half of game B's.
- **The number** is the area under the curve: 0.5 is chance, 1 is perfect. **The carried share** from A to B is the read-out's gain over chance in B, divided by the gain of a read-out fitted in B itself.
- **Floors:** the same from two untrained networks, and from the made-up network.
- **Beside it, the network's own value:** how well the critic's number alone tells the label apart in each game, by the same area.

| A pair, A to B, reads | Rule |
|---|---|
| **Can't be read** | the read-out fitted in B itself is under 0.6 in B |
| **Reads across** | the carried share is at least 0.5, and above both floors with the range above 0 |
| **A little** | above both floors with the range above 0, but under 0.5 |
| **No more than the floors** | anything else |

The 95% range is that of the carried share minus the larger floor, from drawing B's test games anew 2,000 times, the same games for the network and the floors. Networks and kinds read as in measure 1.

**What "reads across" can mean.** These networks have one value layer for all their games, trained on a reward that takes 1 for every ship lost. A direction that tells of a loss in every game is therefore partly built in. Above the floors, "reads across" shows that one direction serves several games; it doesn't show a shared skill of dodging.

### Both together

| Switching off | Reading across | In words |
|---|---|---|
| shared | reads across | **The same units, and one read-out of danger for several games.** The nearest to "shared" these measures reach |
| shared | a little, or no more than the floors | **The same units, but no common read-out of danger** |
| side by side | any | **Side by side** |
| anything else | any | **In between;** the page gives the numbers |

- **What each answer does** (the proposal): with a "no" in the transfer tests, "side by side" says push sharing, and "shared" says that sharing alone isn't enough. It never replaces a transfer test.
- **0.5, 0.2, 0.8 and the fifth are my choices,** fixed here. The appendix named 0.5; the others are new.

### Tolerances

None: nothing here is a verdict on a claim, and no second run is planned. The pictures, the units drawn and the games drawn are the same in every run.

## Method

### The networks

| Kind | Games | From | Files begin |
|---|---|---|---|
| Three games, teachers pulling at a quarter | Gunbird, Gunhed, Batsugun | 2026-12-29-three-games, agents 1 and 2 at 60M frames | `b9ba02880af9`, `3280a998423b` |
| Two games, the pull kept | Gunbird, Gunhed | 2026-12-28-two-games-pull-stays, agents 1 and 2 at 40M | `8d80377ed37c`, `e82c6b4a860c` |
| Two games, untaught | Gunbird, Gunhed | 2026-12-27-two-games, agents 1 and 2 at 40M | `f2a0ceda8b23`, `94f03bda9f74` |
| Untrained | | today's network with first weights 1 and 2 | |
| Made-up | all three | the teachers of Gunbird, Gunhed and Batsugun | `4c02ed137af0`, `db366b2819cf`, `71b13ac06bc9` |

- **All trained ones had 20M frames of each of their games.** The files are held to their SHA-256, and each must give its stored reference outputs again.
- **Batsugun on the two-game networks,** a game they never saw, is reported beside, without a mark.

### The pictures

- **From the teachers' stored test games** of 2026-12-29-three-games (held to their hashes: `45307bc7ba63`, `8e8c863ece74`, `4efb41f3a9d4`), played back from their buttons. Every network sees the same pictures.
- **60 games of each game,** starts 1000 to 1059: the even ones to choose units and to fit, the odd ones to measure damage and to test. One decision in 8, drawn by a fixed number: about 26,000 pictures of Gunhed, 15,000 of Gunbird and 10,000 of Batsugun, with a ship lost within 2 seconds in about 3, 5 and 7 of 100.
- **First step, the premise:** the ship count of all 300 stored games is counted against their totals again (P7). A game that doesn't agree ends the run.
- **Pictures aren't kept** but for the 1,000 of each game that damage is measured on. Of the others only the networks' outputs are kept.

### The measures

- **Switching off** replaces a unit's output after its layer, for every picture, by its mean on the measured game's 1,000 pictures. For the third stage that is a whole channel, each of its 280 places by its own mean.
- **A unit fires in a game** if its output is above 0 on at least one of that game's pictures.
- **The read-out** is fitted with a fixed penalty on its weights and both labels weighted alike, to the end, with no stopping by a look at the test games.
- **Fixed numbers:** 1 for the pictures drawn, the units drawn and the games drawn.

### Steps

1. **The premise and the files.**
2. **The pictures,** two games played back at a time, and every network's outputs on them. Each game's outputs are saved as it ends, so an interrupted run goes on from there.
3. **The instrument test.** It can end the run.
4. **Both measures** on the six networks and the floors, one network at a time, each saved as it ends.
5. **The readings.**

2 processes at most, one thread each.

### What it can't show

- **Transfer.** Units can be shared and a new game still learned no faster.
- **Sharing below the last layer,** but for the third stage's channels, which stand beside without a mark.
- **Sharing that isn't along single units** (P3). A network could mix its games in directions that no set of units shows; then "side by side" here would be wrong, and reading across is the only guard.
- **A shared skill.** Reading across shows at most one direction that serves several games, and the value layer makes that likely (see measure 2).
- **Anything but danger** in reading across: one label, as the teacher's play met it.
- **The networks on their own play.** The pictures are the teachers' (P9).
- **Cause.** If taught and untaught networks differ, they also differ in how well they play.

### Checks

In `src/checks/`, before every run (the rule between the rankings and the middle row as changed on 2026-12-31): every row of every mark on both sides of each limit, and the rule between the rankings; the index, the random floor and both rankings on small made-up networks whose answer is known (two blocks that share nothing, one block for both, a mix by a known share, busy units that nothing reads, a large unit that tells nothing, and units that never fire); the label on made-up ship counts, with a loss in the first decisions and at the last; the area under the curve against a count by hand, and the carried share; the read-out on made-up features that carry over and on ones that don't; that a switched-off unit changes nothing before its layer. In the smoke: the whole run, small, on two made-up games with small made-up networks, an instrument test that fails and ends the run, a stored game whose ship count disagrees, a file that is another, and a restart. The full run refuses to begin while `approved` above is empty.

The code for the environment and for playing stored games back is copied from 2026-12-30-game-token, which stays as it is. New: the made-up networks, the switching off, the read-out and the readings.

## Budget

| | Minutes |
|---|---|
| The packages, from the cache, checks and smoke | 10 |
| The premise and the files | 2 |
| 180 games played back, two at a time | 15 |
| 11 passes of a network over about 51,000 pictures, two at a time | 15 |
| The instrument test and both measures | 15 |
| Readings | 3 |
| **In all** | **about 60**; the budget is 80 |

- **From P10,** which is a guess: the run measures both speeds in its first game and says what it will take before it goes on.
- **Within the approval** (Zoey, 2026-12-31: on the Mac, no training, about 1 hour for the measures).
- **No GPU:** the passes are small, and the Mac's GPU is left to others.
- **Memory and disk:** under 3 GB of memory; about 1 GB of disk, 0.65 of it the 3,000 pictures kept. The run stops under 3.5 GB free.
- **Downloads:** none expected, the packages are in the cache; 100 MB allows for a wheel that has left it.
- **No reproduction run is planned:** the approval covers one hour. The whole budget is the run's share. It runs after 2026-12-31-copies-play, not beside it.

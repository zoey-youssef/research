# How sure the agents are where they've rarely been

From the test games of ../dodge, played again with the network's output kept; no training. Added after the plan and used by none of its marks.

**The question:** a network that has hardly seen a place could still be sure of itself there, and then it tries little and learns slowly. Is it so here?

**The reading, fixed before the numbers:** the idea has a case if the agents are at least as sure (entropy no higher) in stage 2 as in stage 1, although they've been there far less. It has little if they're clearly less sure there already.

**What that reading gives, at 80M frames:** at least as sure in 2 of 4 agents, clearly less sure in the other 2. Entropy of stage 2 less stage 1, within the games that reached stage 2:

| Agent | Stage 2 less stage 1 | Trained in stage 2 | First 10 s of stage 2 | 10 to 20 s | 20 to 40 s | Games |
|---|---|---|---|---|---|---|
| 4 frames, seed 1 | -1.33 (-1.50 to -1.21) | 92 min | 0.34 | 0.92 | 1.21 | 27 |
| 2 frames, seed 1 | -1.26 (-1.45 to -1.11) | 141 min | 0.14 | 1.13 | 1.60 | 20 |
| 4 frames, seed 2 | +0.12 (+0.08 to +0.16) | 30 min | 1.93 | 2.04 | 2.02 | 13 |
| 2 frames, seed 2 | +0.40 (+0.24 to +0.46) | 11 min | 1.97 | 2.16 | 2.18 | 4 |

The training up to there was about 22,400 minutes of play for each. No agent reaches stage 2 at 20M or 40M. More in [results.md](../../results.md), "Added later: how sure the agents are".

**This doesn't show "sure where rarely been":**

- **The two sure agents practised there the most.** The two that had hardly been there are the unsure ones.
- **They are surest in the first 10 seconds,** where every visit begins, and less and less sure further on, where they've been least. Being sure of an opening they have practised fits at least as well. Four agents can't decide between the two.
- **What remains:** later in stage 2 they are still surer than in stage 1, and 141 of 22,400 minutes is little practice.
- **No sign of harm, but weak evidence:** the sure two lose 5.6 and 2.6 ships a minute in stage 2, the other two 8.6 and 5.9; those rest on 13 and 5 ships.

**Limits**

- One agent per row, and 4 to 27 games. Later places are reached by fewer still: past 10 seconds, one game each for the two unsure agents.
- Games that get past the first boss are surer at that boss than the rest. Comparing them with all games would make stage 1 look less sure than it was for them, and so stage 2 too sure. That is why the stages are compared within the same games.
- Low entropy says the agent is sure, not why. Nothing here changes how sure an agent is and watches what follows.
- The ranges are the middle 95% of 2,000 draws of whole games: luck in the games, not in the training.

**What is measured**

- **Entropy** of move and shot together, given whether the agent bombs, as the training logs it. 2.89 is pure chance, 0 a single choice. Decisions with a ship to steer only.
- **Place:** stage 1 before the boss, at the boss, stage 2 before its boss, every 300 frames of scrolling, and the seconds since stage 2 began for the ship.
- **Trained there:** minutes of play in the training's own counts up to the mark.
- **Critic's error:** the root of the mean squared gap between its value and the discounted reward that followed.

Some games had been traced before the output was kept: seeds 1000 to 1019 at 20M and 40M, and up to 1054 or 1059 at 80M. Those of them that reached stage 2 were played once more into another folder, `again` in the places
file. They count for stage 2 and for the comparison of the stages, but not in the averages of stage 1, which rest on 80 games an agent at 20M and 40M and on 40 to 45 at 80M.

```
record.py agent four-seed1 80M 1020 1100 1   # OUT/traces and OUT/sure; the same places file as ../dodge, in DODGE_PLACES
by_place.py                                  # OUT/certainty.json
test_by_place.py                             # made-up answers with known entropies
../reading.py added OUT/measured.json OUT/certainty.json   # ../../added.json, and the results from it
```

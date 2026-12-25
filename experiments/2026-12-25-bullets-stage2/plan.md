---
id: 2026-12-25-bullets-stage2
title: bullets-stage2 - can the long run's agents see bullets in stage 2 as well as in stage 1?
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 240
budget_downloads_mb: 0
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-25
---

# bullets-stage2 - can the long run's agents see bullets in stage 2 as well as in stage 1?

**In short**

- **Question:** the agents of `2026-12-24-long-run` lose 1.8 ships a minute in stage 2, and 0.5 to 0.7 at the first boss. Did their network learn to tell bullets from stage 1's background only?
- **How:** a simple read-out answers "is a bullet near the ship?" from what each layer of the network puts out. It is fitted on stage 1 and tried on stage 2, then fitted anew on stage 2.
- **The background on its own:** I also paint the same bullet, at the same places around the ship, into pictures of both stages. Then only what is behind it differs.
- **Nothing is trained,** and the agents aren't changed. Zoey approved the outline in chat on 2026-12-25 ("sure!"). The painted bullets are the outline's "if cheap, separate the two".

## Hypothesis

I hold none firmly. For the worry: agents trained on few backgrounds can break when the look changes (P1, P2). Against it: the bullets themselves look the same in both stages (P3), and by 60M steps the agents have seen a good deal of stage 2 (P4).

No paper's claim is under test.

## Premises

- P1: Recolouring Breakout takes a PPO agent that sees pixels from 391 points to 4 [[delfosse2025intelligence#C9]]
- P2: Plain PPO solves about 35% of CoinRun levels with unseen backgrounds, and 77% when the look is varied in training [[lee2020randomization#C1]]
- P3: Stage 2's bullets are the orange balls of stage 1, sprite codes 3597 to 3617 (prior: seen on pictures of ten games made while planning; checked again below on other games)
- P4: The agents have reached stage 2 regularly since some time between 20M and 37M steps (prior: 1 of 25 full games at 20M and 18 or more of 25 at 37M, from the long run's own games)

## Success criteria

No claim is tested, so no criterion gives a verdict on one. These marks were fixed before any score of stage 2 was seen.

**The score:** take one frame with a bullet near and one without; how often does the read-out give the first one the higher number? 0.5 is a guess, 1 is perfect. It doesn't depend on how many frames have a bullet near.

**Three numbers per layer and agent:** `1 to 1` (fitted and tested on stage 1), `1 to 2` (fitted on stage 1, tested on stage 2), `2 to 2`. Always tested on games that the fit hasn't seen.

**The reading, per agent, at the 256 units** (the last layer, all that the choice of action sees), in this order:

| Reading | When |
|---|---|
| **Carried as it is** | `1 to 2` is at most 0.05 below `1 to 1`, and above the untrained network's `1 to 2` with its whole 95% range |
| **Carried in another form** | not the first, but `2 to 2` is at most 0.05 below `1 to 1`, and above the untrained network's `2 to 2` with its whole range |
| **Carried poorly** | neither, and `2 to 2` is more than 0.05 below `1 to 1` |
| **No clear answer** | anything else, or a drop whose 95% range holds both 0 and 0.10 |

- **Two tests get this reading:** the bullets of the games as they came, and the painted ones. Only the painted ones answer the question about the background. The games' own frames also differ in the number of bullets, their distance and the enemies.
- **The answer to the question** is that of the agents at 40M and 60M, four in all: a reading counts if at least three share it. Otherwise the answer is "mixed".
- **Against the hypothesis of a blind network, the picture counts too:** if the picture itself scores as much lower in stage 2 as the network does, the frames are harder and the network isn't to blame. So every table shows the picture and the untrained network.

## Method

**Frames.** One set for all agents: games played by the snapshots at 38M, 40M, 58M and 60M of both runs, 10 games each. Half are full games. The other half begin at the last stored moment before the clear of one of Zoey's ten recorded wins, so stage 2 is also reached with more ships. Every 6th step is a candidate, with a ship in play. From each stage I take up to 2,400, spread evenly over the games. Both starting agents and the 20M snapshots reach stage 2 too rarely to play here, so all frames show how later agents play.

**Labels.** "Near" as in the long run: the middle of a bullet is within 48 pixels of the ship's, on a picture of 224 x 320. The list of sprites in the game's memory says where they are; no agent sees it.

- A bullet counts while its middle is on the picture. This was added after the first check by eye and before any score of stage 2: the list also names bullets that have just left the picture.
- **Check by eye:** 200 pictures around the ship, from games that the labelling didn't use, half of them labelled near. I write down what I see before looking at the labels. Under 95% agreement, I stop and say so. After the change above, 80 fresh pictures decide.
- What isn't an orange ball isn't counted: missiles, and what the second boss sends. Any such thing found in the check is listed.

**Read-out.** The long run's: a ridge regression, its strictness chosen inside the fitting games. Layers: the picture (four frames), the three convolution stages, the 256 units. Three rounds, each leaving out a third of the games, and the same number of fitting frames in both stages.

**Painted bullets.** For frames of either stage with no bullet within 72 pixels:

- A real bullet's path over the last 4 steps, cut from the games, is painted into the game's own pictures before they are shrunk to what the agent sees. Once so that it ends within 48 pixels of the ship, once 72 to 150 pixels away.
- Paths, distances and directions are drawn from one list for both stages. Up to 800 frames per stage, two pictures each.
- Here the score is for the pair: how often does the picture with the bullet near get the higher number? Everything else in the two pictures is the same, so nothing but the bullet can help.
- The read-outs are fitted on the painted frames too, in the same three ways. As a second look, the read-outs fitted on the games' own frames are tried on them.

**Matching.** A second score weights stage 2's frames so that what isn't the background is spread as in stage 1: the ship's place, the number of bullets on the screen and, in the games' own frames, the distance of the nearest. The ship's place matters because "near the ship" is easier to read off while the ship stays in one spot. If the matched score changes a reading, the results say so.

**Agents:** both starting agents; both runs at 20M, 40M and 60M, and 80M if it arrives in time; three untrained networks, averaged.

**Ranges:** 1,000 draws of whole games, with the read-outs kept as they are. Differences between agents and between stages use the same draws. They don't cover the luck of training: there are two runs.

**Checks that can fail,** in `src/checks/`: a planted signal is found and shuffled labels give 0.5; the score by hand, weights included; a painted bullet changes only its own pixels, and the shrunk picture equals the harness's own; no game is in both the fit and the test. In the run: the long run's own numbers for stage 1 come out again from its stored frames (0.90 and 0.91 for the starting agents), and shuffled labels on the real frames.

### What it can't show

- That the agent uses what can be read. An agent may see a bullet and still not move.
- Whether it would dodge better with other training.
- Anything about another game or character.

## Budget

- **240 minutes in all, no downloads, no GPU.** The games take about 15 minutes with two processes, the read-outs about 60, building and checking the rest. No separate reproduction is planned: the snapshots, frames and ROM stay on this Mac, and the same `run.sh` can be run again there.
- At most two processes, 3 GB of memory and 2 GB of disk, since the long run plays its own games on the same Mac.

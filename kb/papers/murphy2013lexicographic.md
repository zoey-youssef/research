---
id: murphy2013lexicographic
title: "The First Level of Super Mario Bros. is Easy with Lexicographic Orderings and Time Travel . . . after that it gets a little tricky."
authors: [Tom Murphy VII]
year: 2013
venue: SIGBOVIK 2013
url: http://www.cs.cmu.edu/~tom7/mario/mario.pdf
arxiv:
doi:
pdf_sha256: f4ff4e8a63d93b721da719cdf7d185bbc1f299c0980d104d6ec39c83ccaa986e
tags: [game-general-objective, ram, demonstrations, save-states, search, nes]
area: game-agents
area2: exploration
status: read
read: 2026-12-21
---

# The First Level of Super Mario Bros. is Easy with Lexicographic Orderings and Time Travel . . . after that it gets a little tricky.

## TL;DR

From one short human recording, find RAM byte orderings that rarely decrease, weight them, and
search inputs with save states to raise them. Plays some NES games past the recording and fails on
others; evidence is anecdotal, and waiting, and probably pausing, can score.

## Problem

Play NES games without game-specific knowledge, with an objective derived from a player's inputs
(Sec. 1, p. 1).

## Method

### Setup

- A deterministic NES emulator (FCEUX) with its 2,048 bytes of RAM and save states (Sec. 1.1,
  p. 1, p. 2, Sec. 3.1, p. 7).

### Architecture and sizes

- No learned network. The objective is a weighted set of lexicographic orderings of RAM locations;
  the player model is 10-frame input chunks ("motifs") counted in the recording (Sec. 2, pp. 2-7).

### Objective

- Find orderings that never decrease on slices of the recording's memory (the whole run, tenths,
  and evenly spaced samples); weight each by how far its value rises from start to end, negative
  weights set to 0 (C1) (Sec. 2.2, pp. 4-6).

### Training and compute

- Objectives come from one recording. Playing is search: random-motif "futures" from each state,
  40 of them, with periodic backtracking over saved checkpoints (Sec. 3, pp. 7-13).

### Design choices

- Commit 10 frames at a time, chosen from the futures' openings and scored by what all futures then
  reach (C2) (Sec. 3.3-3.5, pp. 8-10).
- Cap each motif's weight and keep some futures fully random, so that pressing nothing doesn't take
  over (C5) (Sec. 3.5, p. 10).

## Assumptions

- A1: A human recording of the same game is available (Sec. 2, p. 4).
- A2: Winning shows as RAM values going up, as unsigned bytes (Sec. 2, p. 2, Sec. 6, p. 20).
- A3: The game is deterministic and can be saved and restored at any frame (Sec. 1.1, p. 2, Sec.
  3.1, p. 7).

## Claims

- C1: The method derives orderings of RAM bytes from a recording without being told which hold score
  or position, and plots them over the Mario recording: the ones from evenly spaced samples rise
  overall but are noisy, and many from single tenths fall back to zero at World 1-2; it doesn't
  check which game facts they hold [A1, A2] (Sec. 2, pp. 2-6, Fig. 3, p. 3, Fig. 4, p. 4, Sec. 3.6,
  p. 11).
- C2: On Mario, picking the single best next input by the objective fails (he twitches in place),
  and picking the best motif is not much better than random motifs; judging a state by random
  futures greatly improves play (no numbers) [A1, A2, A3] (Sec. 3.2, p. 8, Sec. 3.3, p. 8).
- C3: On Super Mario Bros. it clears World 1-1 every time, has beaten 1-2 on each of about three
  tries and has limited success on 1-3 [A1, A2, A3] (Sec. 5.1, p. 17).
- C4: With Mario's settings unchanged, results across games (one run each) range widely: Bubble
  Bobble passes more levels than the recording, Adventure Island beats several levels, Pac-Man dies
  on the first level with 13 dots left, Karate Kid ends farther than the recording but still loses,
  and in Tetris it clears no line [A1, A2, A3] (Sec. 5, p. 16, Sec. 5.2-5.7, pp. 17-20).
- C5: Waiting usually raises some objective (frame counters, the music cursor), and during
  development futures sometimes all collapsed to pressing nothing [A1, A2, A3] (Sec. 3.5, p. 10).
- C6: It uses the pause button when things look bad, which it can only because Start is among the
  motifs taken from the recording (Bubble Bobble and Tetris both need Start to begin): in Bubble
  Bobble it waits paused until a good future turns up, probably scored as progress because the music
  cursor advances; in Tetris it pauses just before the game is lost and stays paused [A1, A2, A3]
  (Sec. 5.5, p. 19, Sec. 5.7, p. 20, Fig. 16, p. 21).
- C7: A value that must fall to win, such as an opponent's health, can't be expressed, since only
  increases are tracked [A2] (Sec. 5.4, p. 18).
- C8: Correcting a bug in the weighting, so that a weight is the value at the end minus the value at
  the start, was a large gain in play quality (qualitative) [A1, A2, A3] (Sec. 2.2, p. 6, Sec.
  3.6, p. 13).
- C9: The backtracking added to escape a local maximum in World 1-2 did not fix it [A1, A2, A3]
  (Sec. 3.6, p. 13).
- C10: Play takes about an hour of wall-clock time on a high-end desktop (12 hardware threads) per
  1,000 frames (16 seconds of game) [A1, A3] (Sec. 4, p. 14, Fig. 8, p. 16).
- C11: It exploits game bugs, for example stomping a Goomba from below on Mario, because any
  downward movement counts as a stomp [A1, A2, A3] (Sec. 1, p. 1, Fig. 9, p. 16, Sec. 7, p. 22).
- C12: A death can cost the objective little: after finishing 1-2, Mario jumps into the first pit of
  1-3, which the author believes was the best future, since being set back one screen is a small
  loss and lives aren't in the objective; in Bubble Bobble, Bub wastes his early lives, where
  respawning looks like a fast way to warp [A1, A2, A3] (Fig. 7, p. 13, Sec. 5.5, p. 19).
- C13: Early versions stuck on a coin ledge in World 1-2 until time ran out: coins raise many
  orderings, and little screen scrolls from a game bug, the frame counter and the music cursor kept
  Mario from leaving the local maximum [A1, A2, A3] (Sec. 3.6, p. 11).

## Implementation notes

- Emulator steps are cached by state and input, since most CPU time is emulation (source: Sec. 4.1,
  p. 14).
- Code is linked from tom7.org/mario, not opened (source: Sec. 1, p. 1).

## Limitations / open questions

- A SIGBOVIK (humorous venue) paper: one author, no baselines, no numbers beyond those above, few
  runs.
- The constants were tuned on Mario: the objective constants by eye (Sec. 2.2, p. 4), the settings
  on the game itself (Sec. 5, p. 16).
- No licence was seen in the PDF; quote little and copy no figures.
- Open question: how much of the recording's behaviour comes from the objective and how much from
  the motifs taken from the same recording (reader's question).

## Related

- related [[ecoffet2021return]]: also uses emulator save states to search and return to earlier
  states.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

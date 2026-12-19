---
id: gaina2019audio
title: "\"Did You Hear That?\" Learning to Play Video Games from Audio Cues"
authors: [Raluca D. Gaina, Matthew Stephenson]
year: 2019
venue: CoG 2019 conference
url: https://arxiv.org/abs/1906.04027
arxiv: 1906.04027
doi: 10.1109/cig.2019.8848088
pdf_sha256: 8a3576df64a646904849557e43f8baf22565016e3da1a0779de7efb18f9cb794
tags: [audio, game-sound, gvgai, vgdl, q-learning, audio-games, benchmark, accessibility]
area: audio-visual-agents
area2:
status: read
read: 2026-12-19
---

# "Did You Hear That?" Learning to Play Video Games from Audio Cues

## TL;DR

Adds sound to the GVGAI framework with three audio-only games, and runs tabular-style Q-learning agents on the
sounds alone. Results are preliminary: in Aliens they win 49% and 37% against 32% for random; in Labyrinth and
Bloodshed they do not solve the game consistently.

## Problem

Game-playing research used visual or symbolic input, though sound carries gameplay information, for example about things not yet visible (Sec. I, p. 1).

## Method

### Setup

- GVGAI games in VGDL gain audio on sprite movement, USE actions, beacons (every tick, volume by proximity) and interactions; `.wav` only (Sec. III, p. 2).
- An audio agent gets only an array of audio observations ordered by proximity to the avatar, each with proximity and the sound file's bytes, fingerprint, amplitudes and spectrogram (Sec. III, p. 2).
- Three games: Aliens, Labyrinth (exit beacon and wall bumps) and Bloodshed (from an existing audio game) (Sec. III-A, p. 2).

### Architecture and sizes

- Q-learning with a state made of the audio observations of the tick. A HashMap knowledge base maps sound type (Q-KBS), or sound type and intensity (Q-KBI), to a weight (Sec. IV, p. 3).

### Objective

- Score is not observable, so the reward is the change in a heuristic state value, the average of the heard sounds' weights; weights are updated after each game from the state-action trace and the win (1) or loss (-1) (Sec. IV, Eq. 1, p. 3).

### Training and compute

- Bloodshed points are over 1000 runs of its first level; Table I's Labyrinth knowledge bases are after 100 runs of the first level, and Fig. 2 trains on levels 0-4 and on all levels. The level behind the Aliens win rates is not stated. Hyper-parameters and compute are not stated (Sec. IV, p. 3, Table I, Fig. 2, p. 4).

### Design choices

- Built on GVGAI to reuse its games, agents and level format (Sec. II-B, p. 2).
- Adding intensity to the knowledge base, to be specific about nearby dangers (C1, C2).

## Assumptions

- A1: The agent observes only the sounds triggered in the game, not the screen (Sec. III, p. 2).
- A2: Which sound is which, and how close it is, are given to the agent rather than inferred from a mixed waveform (reader's inference, Sec. III, p. 2, Sec. IV, p. 3).
- A3: Small VGDL games with few distinct sounds; Bloodshed's points and Labyrinth's Table I are on the first level, and the Aliens level is not stated (reader's inference, Sec. III-A, p. 2, Sec. IV, p. 3).

## Claims

- C1: In Aliens both learning agents beat a random agent from audio alone: win rate 49% (Q-KBI) and 37% (Q-KBS) against 32%, far from planning agents' 100% [A1, A2, A3] (Sec. IV, p. 3).
- C2: In Bloodshed all agents win 0%; over 1000 runs of level 1 the mean points are 1.552 (Q-KBI), 1.314 (Q-KBS) and 1 (random) [A1, A2, A3] (Sec. IV, p. 3).
- C3: In Labyrinth after 100 runs, Q-KBI learns negative weights for being far from the exit and for wall bumps and positive weights when close, while Q-KBS weights the exit beacon negatively [A1, A2, A3] (Sec. IV-A, p. 3, Table I, p. 4).
- C4: The preliminary results indicate that learning from audio shows promise and should be developed further [A1, A2] (Sec. IV, p. 3, Sec. V, p. 4).
- C5: In Labyrinth, Q-KBI's knowledge-base growth over 100 runs (on levels 0-4 individually and on all levels) suggests that using more than one level helps to develop the knowledge [A1, A2, A3] (Sec. IV-A, Fig. 2, p. 4).

## Implementation notes

- Code: https://github.com/rdgain/GVGAI-Sound (source: footnote 2, p. 2).
- Learning rate, discount and exploration policy are not given (source: Eq. 1, p. 3).

## Limitations / open questions

- Stated as work in progress; better learning algorithms and exploration are needed (Sec. IV-A, p. 4, Sec. V, p. 4).
- The text gives Q-KBS a 0.08% Labyrinth win rate "after 100 runs", which 100 runs cannot produce; the denominator is not stated (Sec. IV-A, p. 3).
- Number of runs for the Aliens win rates, and any spread, are not reported (Sec. IV, p. 3).

## Related

- related [[silva2019dark]]: an agent that acts from sound alone, by transfer from an image-trained policy.
- related [[hegde2021listen]]: game audio as learned policy input, from raw waveforms.
- related [[woubie2019hearing]]: audio beside vision for goal finding.
- related (our setting): none concrete (untested). Audio-only play with sound identities given is far from agents acting from pixels.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

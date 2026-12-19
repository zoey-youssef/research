---
id: gan2020look
title: "Look, Listen, and Act: Towards Audio-Visual Embodied Navigation"
authors: [Chuang Gan, Yiwei Zhang, Jiajun Wu, Boqing Gong, Joshua B. Tenenbaum]
year: 2020
venue: ICRA 2020 conference
url: https://arxiv.org/abs/1912.11684
arxiv: 1912.11684
doi: 10.1109/icra40945.2020.9197008
pdf_sha256: 0f24ca85409b8234f8c5035f89d578fa96ee8f6ba6c56af5eb7bf08a135d8b0e
tags: [audio-visual, navigation, embodied-ai, sound-localization, spatial-memory, path-planning, spectrogram, ai2-thor]
area: audio-visual-agents
area2:
status: read
read: 2026-12-19
---

# Look, Listen, and Act: Towards Audio-Visual Embodied Navigation

## TL;DR

A modular agent for reaching a sound source in unseen AI2-THOR apartments: a visual mapper, a supervised sound
localiser and a Dijkstra planner. It succeeds 67.6-70.8% of the time with prior exploration and 57.8-59.8%
without, against at most about 34% for the A3C baselines.

## Problem

Navigating to a sounding goal needs audio and vision together, plus memory of the layout; audio-visual embodied navigation was under-explored (Sec. I, pp. 1-2).

## Method

### Setup

- AI2-THOR (Unity) scenes joined by hand into 7 multi-room apartments on a 0.5 m grid of about 150-200 cells; spatial audio from the Resonance Audio SDK, stereo, mainly continuous sources (Sec. III, pp. 2-3).
- At each step: egocentric RGB and sound; actions are back, forward, rotate left, rotate right, stop (Sec. III-C, p. 3).
- Two settings: explore-and-act (400 random-walk steps first) and non-exploration (Sec. III-C, p. 3, Sec. V-B, p. 5).
- Visual-Audio Room data: 2 training and 5 test apartments, 3 sounds (ring tone, alarm, clock), 3,728 RGB images and 75,720 audio clips; 100 test episodes per sound, apparently per apartment, 5 source positions × 20 starts (reader's reading); metrics success rate and SPL (Sec. V-A, Sec. V-B, p. 5).

### Architecture and sizes

- Explore-and-act mapper: ImageNet-pretrained ResNet features stored with coordinates in a key-value memory; the agent's position is the mean of the 3 nearest entries (Sec. IV-A, p. 3).
- Non-exploration mapper: a CNN predicts free space in a 5×5 window from RGB, fused into a top-down occupancy map by Bayes' rule (Sec. IV-A, p. 3).
- Sound module: stereo audio resampled (see Implementation notes), STFT spectrogram, 5-layer CNN predicting the source's relative position; a separate classifier decides when to stop (Sec. IV-B, pp. 3-4).
- Planner: Dijkstra on the partial graph towards the estimated source, replanned each step (Sec. IV-C, p. 4).

### Objective

- The localiser is trained with mean squared error on relative position, supervised; the occupancy network on ground-truth maps of the training apartments (Sec. IV-A, Sec. IV-B, pp. 3-4).

### Training and compute

- Training data come from the 2 training apartments. Training steps of the modules and of the A3C baselines, and hardware, are not stated (Sec. IV-B, p. 4, Sec. V-C, p. 5).

### Design choices

- Modules with a planner rather than A3C; the authors speculate that separating perception from planning generalises better (C4; Sec. V-D, p. 6).
- Explicit memory and exploration (C3).

## Assumptions

- A1: A discretised grid world in which the agent's moves are cell steps and 90-degree turns, so a graph planner applies (reader's inference, Sec. III, p. 2, Sec. IV-C, p. 4).
- A2: Ground-truth source positions and occupancy maps are available in the training apartments to supervise the modules (Sec. IV-A, Sec. IV-B, pp. 3-4).
- A3: One static, continuously sounding source of one of three sound categories (Sec. III-B, p. 3, Sec. V-A, p. 5).
- A4: Test environments are five simulated apartments built from AI2-THOR rooms, with sound rendered by Resonance Audio (Sec. III, pp. 2-3, Sec. V-A, p. 5).

## Claims

- C1: Averaged over the five test apartments, the method with exploration reaches success % / SPL of 69.6/51.0 (ring), 67.6/49.5 (alarm) and 70.8/54.4 (clock), almost double the best baseline [A1, A2, A3, A4] (Table I, p. 6).
- C2: Without exploration it reaches 58.4/38.8, 57.8/38.4 and 59.8/40.0, still above every baseline, including those that explored [A1, A2, A3, A4] (Table I, Sec. V-D, p. 6).
- C3: The best baseline, A3C with vision, audio, LSTM memory and occupancy map, reaches 33.8/23.5, 34.0/23.2 and 33.4/23.4; A3C with vision only 9/8.4, 8.4/7.6 and 8.8/8.0; with audio added 18.4/14.5, 18/14.9 and 20.2/16.1 [A1, A2, A3, A4] (Table I, p. 6).
- C4: The state-of-the-art deep RL baselines generalise poorly to unseen apartments, while the modular agent generalises to new targets and environments [A1, A2, A3, A4] (Sec. V-D, Sec. VI, p. 6).
- C5: Greedy movement towards the localiser's estimate, without vision, succeeds only 10.2-12.6% of the time, slightly above random walk (6.8-7.4%), because straight-line distance is not path distance [A1, A2, A3, A4] (Table I, Sec. V-D, p. 6).

## Implementation notes

- A3C (V+A) takes the concatenated features of the visual and sound perception networks of the method (source: Sec. V-C, p. 5).
- The resampling rate is printed as "16 HZ"; 16 kHz is the reader's reading (source: assumption).
- Each sound lasts 1 s per step (source: Sec. V-B, p. 5).

## Limitations / open questions

- No spread or seed count is reported (Table I, p. 6).
- The supplementary material the text mentions for more qualitative results was not read; it is not in the arXiv PDF (Sec. V-D, p. 6).
- Reader's open question: test sounds are the three categories used in training, so new sounds are untested; [[chen2020soundspaces]] studies heard and unheard sounds.
- Reader's open question: the method uses supervised modules and a planner that the A3C baselines lack, so C4 mixes architecture with supervision.

## Related

- related [[chen2020soundspaces]]: concurrent audio-visual navigation work, on Habitat, trained end to end with PPO.
- related [[chen2021waypoints]]: picks waypoints over an acoustic memory and plans to them with Dijkstra; reports this method as a baseline it beats.
- related [[chen2021semantic]]: audio-visual navigation to intermittent, semantic sounds; also compares against this method.
- related [[wang2026audiovisual]]: audio-visual world model for navigation planning.
- related (our setting): none concrete (untested). It depends on a 3D simulator with ground-truth maps and source positions, which emulated games do not give.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: woubie2019hearing
title: "Do Autonomous Agents Benefit from Hearing?"
authors: [Abraham Woubie, Anssi Kanervisto, Janne Karttunen, Ville Hautamaki]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1905.04192
arxiv: 1905.04192
doi:
pdf_sha256: ff2eed8c649fe7e632d87f96a31582c6fe64bdf303ccc789349f994271fc01f7
tags: [audio, multimodal, vizdoom, dqn, navigation, pitch, raw-audio, game-sound]
area: audio-visual-agents
area2:
status: read
read: 2026-12-19
---

# Do Autonomous Agents Benefit from Hearing?

## TL;DR

A DQN on ViZDoom gets a speech sample whose pitch encodes distance to the goal, beside 40×40 frames. With
the goal in any of five rooms, test success rises from 38% (vision) to 91-93% with audio (Table 1; the text
says 43% to 86-87%).

## Problem

Deep RL agents act from pixels only and cannot sense targets outside their view; the paper asks whether audio as extra state helps in reach-the-goal tasks (Sec. 1, p. 1).

## Method

### Setup

- A custom ViZDoom map of a big room and further rooms; the agent starts in the big room's centre facing a random way and must reach a red pillar. Actions: turn left, turn right, forward, backward. Reward +1 on reaching the goal, -1 per tick otherwise (Sec. 4.1, pp. 2-3).
- Audio is a speech sample played to the agent with each image, its pitch set from the distance to the goal and updated every step (higher is closer) (Sec. 3.3, p. 2).
- Two audio features: pitch over 30 ms windows with 10 ms step (114 values), or 100 raw samples (Sec. 3.3, p. 2).

### Architecture and sizes

- Two CNNs of the same form, one per input: 8 filters 3×3 stride 2, then 16 filters 3×3 stride 2; outputs concatenated into 128 units, then 4 action values. Images are downsampled from 640×480 to 40×40 RGB (Sec. 4.3, p. 3, Fig. 2, p. 2).

### Objective

- DQN with replay and target network; ε-greedy from 1.0 to 0.1 in training, 0.05 in testing (Sec. 2, p. 2, Sec. 4.3, p. 3).

### Training and compute

- 600,000 training steps, RMSProp, batch 64, learning rate 0.00025, γ 0.99, replay of 10,000 steps, frame skip 10 (285 ms) (Sec. 4.3, p. 3).
- Timeout 1000 (goal in big room) or 2100 (all rooms). One Nvidia RTX 2080 Ti; wall-clock time not stated (Sec. 4, p. 2, Sec. 4.3, p. 3).

### Design choices

- Raw access to audio instead of speech recognition, which might miss non-speech sounds (Sec. 1, p. 1).
- Pitch features as a sanity check that distance information helps (Sec. 3.3, p. 2); compared with raw samples (C1, C2).
- No recurrence, on purpose: the aim is to measure what audio adds, not to solve the task (Sec. 4.1, p. 3).

## Assumptions

- A1: The audio signal encodes the distance to the goal in its pitch: it is a signal constructed for the task, not sound produced by the environment (Sec. 3.3, p. 2).
- A2: The policy has no memory of which rooms it has searched (Sec. 1, p. 1).
- A3: One ViZDoom map with a single goal-reaching task, the goal spawned in the big room or in any of five rooms (Sec. 5, p. 3).

## Claims

- C1: With the goal in any of five rooms, 100 test episodes give success % / steps of 38/1502 (vision), 91/588 (vision + raw audio) and 93/514 (vision + pitch) [A1, A2, A3] (Table 1, p. 4).
- C2: With the goal in the big room, all three inputs succeed 99% of the time and audio cuts steps: random goal 132 (vision), 98 (raw), 95 (pitch); fixed goal 164, 138, 98 [A1, A2, A3] (Table 1, p. 4).
- C3: In training with the goal in the big room, vision averages -150 reward over the last 100 episodes and vision with audio -100 [A1, A2, A3] (Sec. 5, p. 3).
- C4: Giving audio only with probability 20% or 50% per step still beats vision alone, but is worse than the always-on five-room runs of Fig. 4 (about -1000 versus -800 mean reward in the last episodes) [A1, A2, A3] (Sec. 5, Fig. 4, Fig. 5, p. 4).
- C5: In training with the goal in any of five rooms, reward in the last episodes is about -750 with vision and audio and -1500 with vision only [A1, A2, A3] (Sec. 5, Fig. 4, p. 3, p. 4).

## Implementation notes

- Which speech sample is played, its sample rate and the distance-to-pitch mapping are not given; a reimplementation must pick them (source: Sec. 3.3, p. 2).
- The paper says results are averaged over five experiment runs and, in the same sentence, that each curve point is averaged over five episodes (source: Sec. 4.4, p. 3).
- Fig. 5 does not say where the goal spawns; C4 takes the five-room setting, since the paper compares it with Fig. 4 (source: assumption).

## Limitations / open questions

- The text's figures for the all-rooms test (success 43%, 87%, 86%; steps 1420, 751, 614) disagree with Table 1 (38, 91, 93; 1502, 588, 514). C1 uses the table (Sec. 5, p. 4, Table 1, p. 4).
- The five-room reward with audio every step is given as -750 (p. 3) and as -800 (Sec. 5, p. 4).
- The goal spawned inside a wall, unreachable, 2-3% of the time (Sec. 5, p. 4).
- One map and task; other environments and higher-fidelity audio are future work (Sec. 6, p. 4).
- Reader's open question: the audio is in effect a distance-to-goal readout, so the result shows that such a signal helps, not that natural game audio does.

## Related

- related [[hegde2021listen]]: audio policy input in ViZDoom with real spatial sound rather than a distance-coded sample.
- related [[chen2020soundspaces]]: audio-visual goal navigation with acoustically simulated sound.
- related [[gan2020look]]: audio-visual navigation to a sound source, with a supervised sound localiser.
- related (our setting): none concrete (untested). The audio is a constructed distance signal, which the games we train on do not provide.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

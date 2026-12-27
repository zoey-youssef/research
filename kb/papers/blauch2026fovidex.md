---
id: blauch2026fovidex
title: "FOVI-Dex: Foveation enables efficient perceptive learning of dexterous manipulation in simulation"
authors: [Nicholas M. Blauch, Nicolas Moenne-Loccoz, Jayjun Lee, Patrick Yin, Asif Rana, Mohak Bhardwaj, Jessica Yin, Sam Mady, Marilyn Reeb, Karl Van Wyk, Nathan Ratliff, Jae-Hyun Jung, Ruth Rosenholtz, Ankur Handa, Gavriel State]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.35975
arxiv: 2612.35975
doi:
pdf_sha256: a2153542b4b9e76398f8feac103c709aa4f1b49992a0290e2522e02135cbb949
tags: [foveation, foveated-rendering, active-perception, sim-to-real, dexterous-manipulation, reinforcement-learning]
area: graphics
area2: cross-domain-transfer
status: read
read: 2026-12-27
---

# FOVI-Dex: Foveation enables efficient perceptive learning of dexterous manipulation in simulation

## TL;DR

A robot trained in simulation looks through an image sharp where it gazes and coarse elsewhere. That
and an evenly coarse image both use about 9× fewer pixels than full resolution; at this equal cost
the sharp-centred one does better on a cluttered task (real robot: 78% vs 26% success).

## Problem

Training a robot policy directly from camera images in simulation needs rendering and encoding many
images, so teams usually train on simulator state first and copy that "teacher" into a vision policy
(Sec. 1, p. 1, p. 2). The paper asks whether human-like foveation (sharp where you look, coarse
elsewhere) makes direct training from pixels affordable (Sec. 1, p. 2).

Plain example: told "pick up the boot", the policy first sees the table in a coarse periphery,
moves its sharp centre onto a likely boot, then reaches for it (Fig. 6a, p. 7).

## Method

### In plain words

The camera picture is cut into small patches and the network turns each into a list of numbers, a
"visual token". Fewer tokens mean less work, so the paper counts its saving in them; one extra token,
"CLS", summarises the whole image. The policy reads the tokens with the spoken-style instruction and
outputs where to look next and how to move arm and hand. It learns by trial and error in a simulator
(reinforcement learning), plus a hint about where to look.

### Setup

- A language instruction names one of five objects on a table, all the same blue (three of them
  similar shoes in the transfer benchmark); an arm with a dexterous hand must pick it up and hold it
  at a raised goal (Sec. 4, Sec. 5.1, p. 4).
- Success measure "ISR": share of evaluation time the target is within 10 cm of the goal
  (Sec. 4, p. 4).
- Observations: the images, tactile sensing, proprioception and controller state; the motor policy
  learns by PPO (proximal policy optimisation, a standard reinforcement-learning algorithm) with a critic that also sees simulator state (Sec. 3.2, p. 4, App. B.3, p. 14).

### Architecture and sizes

- A square grid of rays is warped so samples crowd near the gaze: eccentricity
  r(ρ) = a[(1 + r_max/a)^ρ − 1], ρ in [0, 1]; smaller `a` means stronger foveation
  (Sec. 3.1, Eq. 1, p. 3).
- Main model: a = 3.483°, 128×128, circular 96.7° field, 64 visual tokens. "Uniform active" is the
  same with a ≈ 9.67×10⁴° (near-uniform). "Uniform fixed (high-res)" is a 300×480 rectangle, no
  gaze, standard DINOv3-S+, 570 tokens (Sec. 4, p. 4).
- Frozen DINOv3-S+, pre-adapted over a range of `a` with LoRA (small added weights trained while the originals stay fixed); two four-head cross-attention layers
  with precomputed language embeddings; a four-channel spatial projection; a policy LSTM with
  separate gaze (2 values) and arm/hand (29 values) heads (Sec. 3.2, Fig. 2, p. 3, p. 4).
- In training, Isaac Lab / Omniverse RTX traces the foveated rays directly through lookup textures;
  on the robot, software picks the same directions from a fixed fisheye camera image, so the camera
  never moves (Sec. 3.1, App. A.2-A.4, p. 3, pp. 12-13).

### Objective

- PPO on dense rewards (reach, move to goal, lift shaping, finger posture) plus a random network
  distillation exploration bonus (App. B.3, p. 14).
- Gaze is supervised by a "look-at" teacher that knows the instructed object's simulated position;
  the policy must infer it from its own inputs at deployment (Sec. 3.2, p. 4, App. A.5, p. 13).

### Training and compute

- Four or eight L40S GPUs for 72 hours, three seeds per configuration; per-GPU environment counts set
  for about 45 GB peak memory: 1,248 for the active models, 208 for high-res (Sec. 4, p. 4).
- Gaze updates once per four-step chunk (15 Hz); control runs at 60 Hz (Sec. 3.2, p. 4,
  App. A.5, p. 13).
- Difficulty rises by automatic domain randomisation to level 50 (App. C, p. 15).

### Design choices

- The warped-Cartesian sampling rather than an isotropic one: a 2D image the RTX renderer supports;
  some peripheral warping. The authors report minimal advantage for the isotropic mode, with no
  numbers (Sec. 3.1, App. A.1, p. 3, p. 12).
- Intermediate foveation strength (C6).
- Teacher-supervised gaze rather than pure PPO (C11).

## Assumptions

- A1: The task needs fine shape discrimination anywhere in a wide field, with distractors (five
  same-coloured objects in clutter) (Sec. 4, Sec. 5.1, p. 4, p. 5).
- A2: Gaze is trained against a teacher that knows the target's true position in the simulator
  (Sec. 3.2, p. 4).
- A3: Configurations are compared at matched per-GPU memory (about 45 GB) and a fixed 72-hour
  wall-clock budget, so cheaper observations buy more environments (Sec. 4, p. 4).
- A4: A table-top arm-and-hand grasping task with one calibrated fisheye camera, and software gaze
  applied exactly, without actuator lag (Sec. 3.2, Sec. 4, p. 4).
- A5: The visual encoder is pretrained and frozen, and adapted to foveated inputs beforehand for the
  active models (Sec. 3.2, p. 3, p. 4).
- A6: The high-resolution baseline differs in more than sampling: fixed view without gaze or gaze
  teacher, rectangular 300×480 image, standard encoder (Sec. 4, Fig. 3B, p. 4, p. 5).
- A7: Real-robot results are one checkpoint per model, 50 trials, 3D-printed same-coloured objects in
  one lab setup (Sec. 5.1, App. E, p. 5, p. 18).
- A8: Training images are ray traced, so rendering cost falls with the number of rays traced
  (reader's inference, Sec. 3.1, p. 3).

## Claims

- C1: Against the fixed high-resolution baseline, the foveated model uses 8.9× fewer visual tokens
  (64 vs 570) and 8.8× fewer primary rays/pixels, runs 6.0× more environments per GPU (1,248 vs 208)
  and gets 4.4× the training throughput on eight L40S (20,760 vs 4,685 control steps/s)
  [A3, A5, A6, A8] (Sec. 5.1, Fig. 3A, p. 4, p. 5).
- C2: The uniform low-resolution active model has the same token count and environment count as the
  foveated one and nearly the same memory and throughput (20,178 vs 20,760 control steps/s on eight
  GPUs, 10,774 vs 10,762 on four) [A3, A5] (Fig. 3A, p. 5).
- C3: Mean best ISR at difficulty level 50 over three seeds (each seed's best evaluation, picked
  afterwards): foveated 61.0%, uniform active 55.1%, high-res 52.1% on eight GPUs; 61.8% and 52.3%
  for the two active models on four, where no high-res result qualifies
  [A1, A2, A3, A4, A5, A6, A8] (Fig. 3A, Sec. 5.1, p. 4, p. 5, App. D.1, p. 16).
- C4: Time to reach level 50 is 17.23 h (foveated), 18.01 h (uniform active) and 27.74 h (high-res) on
  eight GPUs; 18.22 h and 18.60 h on four, where no four-GPU high-res seed gets there in 72 h
  [A1, A2, A3, A4, A5, A6, A8] (Fig. 3A, Sec. 5.1, p. 4, p. 5).
- C5: Trial success on the three-shoe benchmark, simulation (2,000 trials) then real robot (50):
  foveated 87.6% and 78%, uniform active 53.8% and 26%, high-res 64.2% and 24%; on the matched 50
  simulated trials 90%, 52% and 64%, a 12-point sim-to-real gap for the foveated model
  [A1, A2, A3, A4, A5, A6, A7, A8] (Sec. 5.1, Fig. 4D, Abstract, p. 1, p. 5, p. 6).
- C6: In a sweep of the foveation strength (three seeds, four GPUs), intermediate values do best: mean
  per-seed peak ISR 60.5% at a = 0.604° and 61.8% at the main a = 3.483°, against 52.7% at the
  strongest foveation and 51.7-51.9% at the two near-uniform settings
  [A1, A2, A3, A4, A5] (Sec. 5.1, Fig. 5, p. 5, p. 6).
- C7: With one object and no clutter, the paper finds no effect of foveation strength in its four-GPU
  sweep, and on eight GPUs the fixed high-res model has the highest mean best ISR (seeds 64.4, 68.4,
  68.3%; foveated 65.4, 65.3, 64.9%; uniform active 61.6, 63.5, 62.0%)
  [A2, A3, A4, A5, A6] (Fig. 5, Fig. S2, App. D.2, p. 5, p. 6, p. 17).
- C8: Swapping in activations from another instruction, the gaze change transfers 0.67 through the
  four spatial channels against 0.36 through the final CLS token, and 0.95 through the new LSTM state
  against 0.05 through the direct input path (317 scenes, four swaps each)
  [A1, A2, A4, A5] (Sec. 5.2, Fig. 6, p. 7).
- C9: Among successful searches that start on background, a non-target object is fixated before the
  target in 38.5% (shoe targets) and 41.6% (non-shoe); shoe targets tend to draw errors onto other
  shoes and non-shoe targets onto other non-shoes
  [A1, A2, A4, A5] (Sec. 5.2, Fig. 6e, p. 7, p. 8).
- C10: The same vision and fusion design with robot-specific controllers reaches 90.2% on 2,000 trials
  on a stereo humanoid (Galbot G1, on the same three-shoe trials) and 91.4% over 512 episodes, from cached training reset states, on
  an SO-101 vial placement task; both in simulation only
  [A2, A5] (Sec. 5.3, App. G, p. 8, p. 22).
- C11: Training the gaze policy by PPO alone gave inconsistent performance and struggled to credit good
  fixations; distilling from the oracle teacher worked, alone or with vision PPO
  [A1, A4] (Sec. 6, p. 8).

## Implementation notes

- No ray or token count is reported for the deployment computer, nor inference latency; the savings
  reported are training-side (source: Sec. 5.1, p. 4, p. 5).
- The renderer traces one sample per grid cell and still renders the masked square corners, so cost
  includes them (source: App. A.4, p. 13, p. 14).
- At deployment each foveated pixel is the nearest source pixel, with no pooling, of a 1920×1200
  60 Hz fisheye frame (source: App. A.3, p. 12, App. E, p. 18).
- The code path named is the open-source fovi toolbox and Isaac Lab's FoveatedCamera sensor
  (3.1 and later); the training workflows are only planned for release (source: Sec. 7, p. 9).

## Limitations / open questions

- Only table-top dexterous manipulation is studied, and gaze training needs the oracle teacher
  (Sec. 6, p. 8).
- What saves the compute here: the uniform low-resolution model is just as cheap (C2). Foveation's
  part is to keep accuracy at that budget when the task needs detail (C3, C5, C6, C7). This reading
  is the note reader's, from those claims.
- "No effect of foveation" with one object rests on the four-GPU sweep (Sec. 5.1, Fig. 5, p. 5, p. 6).
  In the eight-GPU runs every foveated seed (64.9-65.4%) beats every uniform-active seed
  (61.6-63.5%), about 2.8 points on the means (Fig. S2, p. 17), so an evenly coarse image is not
  shown to be just as good on easy scenes (reader's observation).
- Not shown (reader): that moving the gaze helps (both low-resolution models move it), or that
  foveation beats high resolution at equal experience (high-res had 6× fewer environments, A3).
- The high-res comparison mixes sampling with gaze, encoder and image shape (A6), so only the
  foveated-against-uniform-active comparison isolates the sampling.
- p. 5 says the best seed of each model goes to the robot; p. 18 uses seed 51 for uniform active,
  whose best ISR (56.0) is just under seed 47's (56.1) (Fig. S1, p. 16).
- Open question (reader): for a small game agent that reads pixels from a 2D game, is there a gaze
  teacher to be had (a simulator's target position), and is the token count the bottleneck?
  Neither is tested here: this is 3D ray-traced robotics.
- Small game agents that must see the whole screen (reader's view, not the paper's): foveation fits
  when the fine detail needed at any moment is in one place and the blurry edge is enough to find it.
  With several distant things to watch, the agent must look at them in turn and remember, and may
  miss fast events. If the frame is already small there is little to save, so try an evenly coarse
  whole-screen model at the same token count first. Gaze also needs a teacher that knows the target;
  reward alone gave inconsistent gaze (C11).

## Related

- related [[guenter2012foveated]]: foveated rendering for a human viewer with a tracked gaze; here the gaze is a policy's and the image is its input
- related [[mnih2014recurrent]]: an agent that learns where to take small glimpses, so compute does not grow with image size
- related [[pramod2026foveation]]: its C3 predicts foveation helps most when detail is needed only in places; compare C3 and C7 here
- related [[tobin2017domain]]: the same route from randomised simulated renders to a real robot

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

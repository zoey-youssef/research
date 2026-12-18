---
id: tobin2017domain
title: "Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World"
authors: [Josh Tobin, Rachel Fong, Alex Ray, Jonas Schneider, Wojciech Zaremba, Pieter Abbeel]
year: 2017
venue: IROS 2017
url: https://arxiv.org/abs/1703.06907
arxiv: 1703.06907
doi: 10.1109/IROS.2017.8202133
pdf_sha256: 3fc98c5f4cea050686d45858e647e1b704492121fdae80f8fcd5d560c107f11f
tags: [domain-randomization, sim-to-real, object-localization, synthetic-data, robotics, visual-transfer]
area: cross-domain-transfer
area2: generalization
status: read
read: 2026-12-17
---

# Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World

## TL;DR

Trains an object-position regressor only on renders with random non-realistic textures, lights,
camera and distractors. On real webcam images it is accurate to about 1.5 cm on average, enough
to grasp in clutter (38 of 40 trials), with no real training data.

## Problem

Simulators give cheap labelled data, but their physics and rendering differ from reality (the
"reality gap"), and tuning a simulator to match is slow and error-prone (Sec. 1, p. 1). Domain
adaptation needs data from the target domain; the paper asks whether enough random variation in
simulation lets a model transfer with no adaptation at all (Sec. 1, Sec. 2, pp. 1-2).

## Method

### Setup

- Input: one monocular RGB webcam image, downsized to 224×224. Output: the (x, y, z) position of
  an object of interest (Sec. 3, Fig. 2, p. 3, p. 4).
- Randomised per sample: number and shape of distractors (0 to 10); position and texture of all
  table objects; textures of table, floor, skybox and robot; camera position (within a
  10×5×10 cm box), viewing angle (up to 0.1 rad each way) and field of view (up to 5%); number,
  position, orientation and specularity of lights; type and amount of image noise (Sec. 3,
  pp. 3-4).
- Textures are a random RGB value, a gradient between two random colours, or a checker of two
  random colours, so the detector never sees an object's true colour (Sec. 3, p. 3).
- Rendering uses MuJoCo's built-in renderer, which is not photo-realistic (Sec. 3, p. 3).

### Architecture and sizes

- VGG-16 convolutional layers, then smaller fully connected layers of 256 and 64, no dropout;
  ReLU, max pooling between convolution groups (Sec. 3, Fig. 2, p. 4).
- Convolutions start from ImageNet weights in most experiments (Sec. 3, p. 4).
- A separate detector is trained for each of eight geometric objects (Sec. 4, p. 4).

### Objective

- L2 loss between predicted and true object position (Sec. 3, p. 4).

### Training and compute

- Adam, learning rate about 1e-4 (not the usual 1e-3) to avoid a local optimum that maps every
  object to the table centre (Sec. 3, p. 4).
- Per experiment, a small search over learning rates 1e-4 and 2e-4 and batch sizes 25, 50 and
  100, reporting the best network (Sec. 4, p. 4).
- Up to about 50,000 rendered samples help (Sec. 4, p. 5); the Table II models use 20,000
  (footnote 4, p. 6).
- Training steps, hardware and wall-clock time: not stated.

### Design choices

- Many random textures instead of realistic ones: under about 1,000 textures error degrades a
  lot (C4).
- ImageNet pre-training is not needed with enough data (C3).
- Distractors in training, for robustness to clutter (C5); camera randomisation, a smaller gain
  (C6); image noise, negligible effect on real error but easier convergence (C7).

## Assumptions

- A1: The simulator can render the task's objects (meshes), with a camera placed by hand to
  roughly match the real viewpoint and field of view (Sec. 3, Sec. 4, p. 4).
- A2: The real images differ from simulation in appearance that the randomisation is wide enough
  to cover (Sec. 1, p. 1).
- A3: The table height is fixed, so monocular localisation is in effect a 2D problem (Sec. 3, p. 3).
- A4: The task is perception of one frame with labels free in simulation; no policy or dynamics is
  transferred (reader's inference, Sec. 3, p. 3).
- A5: The targets are simple rigid shapes (and one food can) on a tabletop (reader's inference,
  Sec. 4, pp. 4-6).

## Claims

- C1: Trained only on randomised renders, the detectors localise real objects with about 1.5 cm
  error on average, alone, among distractors and under partial occlusion; per-cell means over
  the eight objects run from 0.6 to 3.2 cm on 480 real images [A1, A2, A3, A4, A5] (Sec. 4,
  Table I, pp. 4-5).
- C2: The detectors over-fit the simulated data: error there is 0.3 to 0.5 cm, below the real
  error [A1, A2, A3, A4, A5] (Sec. 4, p. 5).
- C3: With enough simulated data, random initialisation transfers nearly as well as ImageNet
  pre-training, and the best detector for an object was often the one trained from scratch;
  with little data pre-training helps a lot [A1, A2, A3, A4, A5] (Fig. 4, Table I, pp. 4-5).
- C4: At 10,000 training images, real error degrades significantly with fewer than 1,000 unique
  textures, and with 1,000 textures the 10,000 images do about as well as only 1,000 images; in
  this low-data regime texture variety matters more than object-position variety [A1, A2, A3, A4, A5]
  (Fig. 5, Sec. 4, p. 5).
- C5: Without distractors in training, error (object alone / distractors / occlusion) goes from
  1.3 / 1.8 / 2.4 cm to 1.5 / 7.2 / 7.4 cm, at 20,000 training samples [A1, A2, A3, A4, A5]
  (Table II, p. 6).
- C6: Without camera randomisation the same errors are 2.0 / 2.4 / 2.9 cm: randomising the camera
  gives a small consistent gain, and reasonable accuracy is possible without it [A1, A2, A3, A4, A5]
  (Table II, Sec. 4, pp. 5-6).
- C7: Without image noise the errors are 1.4 / 1.9 / 2.4 cm, a negligible difference; the authors
  find a little training noise helps convergence [A1, A2, A3, A4, A5] (Table II, Sec. 4, pp. 5-6).
- C8: With two of the most consistently accurate detectors, off-the-shelf motion planning on a Fetch
  robot picked up the target in 38 of 40 trials in increasingly cluttered scenes, using only shape
  and size, not colour [A1, A2, A3, A4, A5] (Sec. 4, p. 6).
- C9: A detector for a textured food can, trained with geometric distractors, ignored unseen food
  items as distractors and picked up the target in 9 of 10 trials [A1, A2, A3, A4, A5]
  (Sec. 4, p. 6).

## Implementation notes

- One network per target object, output one (x, y, z) (source: reader's reading of Sec. 4, p. 4;
  Sec. 3, p. 3 writes the detector as returning all objects).
- Real test set: 60 images per object, 20 alone, 20 with distractors, 20 also occluded, camera
  fixed, lighting uncontrolled, 70 to 105 cm away (source: Sec. 4, pp. 4-5).
- Table I marks the categories where the from-scratch detector was best: 13 of its 24 cells by
  the reader's count (source: Table I, p. 4).

## Limitations / open questions

- The authors name contact-rich and higher-precision tasks as not yet reached, and suggest higher
  resolution, more randomisation, several views or depth, and combination with domain adaptation
  (Sec. 5, p. 6).
- The "1.5 cm" figure is an average: some cells of Table I are higher (up to 3.2 ± 5.8 cm), and
  the Table II full method has 2.4 ± 3.0 cm under occlusion (Table I, Table II, p. 4, p. 6).
- Open question: the reported networks are the best of the hyperparameter search, while the
  authors assume no real validation data (footnote 2, p. 5); which set picked them isn't said.
- Open question: whether randomising appearance helps a closed-loop policy as it helps a
  position regressor is not tested here.

## Related

- related [[lee2020randomization]]: randomises the look of game frames inside the network, for RL,
  where this randomises the renderer for a supervised detector.
- related [[geirhos2019imagenettrained]]: training on randomised textures there shifts CNNs toward
  shape; here objects' colours carry no information, so shape and size are what is left.
- related [[ganin2016domain]]: domain adaptation needs unlabelled target data; this uses none.
- related [[hansen2021stabilizing]]: the visual-augmentation route to the same robustness for
  pixel control.
- related [[zhang2020correspondence]]: the other sim-to-real route, learning a correspondence from
  unpaired real data.
- related (our setting): the closest link for pixel game agents and a sprite renderer is that
  appearance can be randomised at the source (palettes, backgrounds, decoys) when the renderer is
  ours; the paper shows this for static localisation only.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

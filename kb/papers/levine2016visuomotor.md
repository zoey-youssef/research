---
id: levine2016visuomotor
title: "End-to-End Training of Deep Visuomotor Policies"
authors: [Sergey Levine, Chelsea Finn, Trevor Darrell, Pieter Abbeel]
year: 2016
venue: JMLR 2016
url: https://arxiv.org/abs/1504.00702
arxiv: 1504.00702
doi:
pdf_sha256: 28ad13a058680cbf5c007c7fdf2f66330bef4b3efa7d1c06169680bc81758f41
tags: [guided-policy-search, visuomotor, spatial-softmax, privileged-training, robotics, distillation]
area: representation-learning
area2: distillation-compression
status: read
read: 2026-12-17
---

# End-to-End Training of Deep Visuomotor Policies

## TL;DR

Guided policy search trains a 92k-parameter pixel-to-torque CNN by supervised learning from local
controllers that see the full state. Training vision and control together beats freezing
pose-trained vision layers on four PR2 manipulation tasks.

## Problem

Policy search in robotics relied on hand-built perception and low-level control; direct
reinforcement learning of a large image-input policy needs far too many samples, and vision
trained apart from control is not adapted to the task (Sec. 1, pp. 1-2).

## Method

### Setup

- Observation at test time: a monocular RGB image (240×240) plus joint angles, velocities and
  end-effector pose; action: 7 joint torques at 20 Hz on a PR2 arm (Sec. 5.1, Fig. 2, App. B.2,
  p. 7, p. 13, p. 33).
- At training time the full state x (including the target object's pose, typically held in the
  other gripper) is known; the policy never gets it (Sec. 5.2, p. 14).

### Architecture and sizes

- Three convolutions (64 filters 7×7 stride 2, 32 filters 5×5, 32 filters 5×5, ReLU, no
  pooling), giving 32 maps of 109×109 (Fig. 2, Sec. 5.1, p. 7, pp. 13-14).
- A spatial softmax per channel and the expected (x, y) image position give one feature point per
  channel; the points are joined to the robot configuration (39 values) and go through two
  40-unit layers and a linear output (Sec. 5.1, Fig. 2, p. 7, p. 14).
- About 92,000 parameters, 86,000 of them convolutional (Sec. 5.1, p. 14).

### Objective

- Constrained problem: minimise expected cost subject to the policy matching a guiding
  distribution p, solved with BADMM; the constraint is kept only on the expected action
  (Eq. 1-3, Sec. 4.1, pp. 8-10).
- p is a set of time-varying linear-Gaussian controllers, one per initial state, fitted by
  LQR under a KL trust region with locally linear dynamics and a Gaussian-mixture prior
  (Sec. 4.2, App. A.3, pp. 10-11, pp. 28-29).
- The policy step is a weighted regression (by the controller's precision) on the guiding
  actions from observations, with a Lagrange term, trained by SGD (Sec. 4.3, p. 12).

### Training and compute

- Pretraining: about 1000 images from random arm motions train a pose regressor with the same
  vision layers (first layer from ImageNet weights); controllers get 15 iterations with a small
  state-input network; then the fully connected layers are trained alone before end-to-end
  (Sec. 5.2, p. 15).
- 3 to 4 hours per policy, of which about 15 minutes is robot trials; 2 to 4 guided policy
  search iterations; 156 to 288 five-second trials (Sec. 6.6, Table 4, p. 24, p. 26).
- Caffe; hardware not stated (Sec. 6.6, p. 24).

### Design choices

- Spatial softmax and expected position instead of a fully connected readout (C3).
- No pooling, to keep position information (Sec. 5.1, p. 13).
- Train the upper layers before end-to-end so large early errors do not erase the pretrained
  features (Sec. 5.2, p. 15).
- Cover the holding arm with cloth so the policy cannot read the object pose off it (Sec. 5.2,
  p. 14).

## Assumptions

- A1: The full state is observable during training, though not at test time (Sec. 3.2, Sec. 7,
  p. 6, pp. 26-27).
- A2: Episodes are finite, with continuous actions, a given differentiable cost and resettable
  initial states (Sec. 3.1, Sec. 4.2, Sec. 6.2,
  App. A.4, p. 5, p. 11, p. 20, p. 30).
- A3: Dynamics are locally linear enough, and noise small or Gaussian, for time-varying
  linear-Gaussian controllers (Sec. 4.1, Sec. 4.2, pp. 9-10).
- A4: Each visual feature is present at all times and occurs once per image (Sec. 6.5, p. 24).
- A5: The camera is fixed and test scenes differ only moderately from training (Sec. 7,
  App. B.2, p. 26, p. 33).

## Claims

- C1: On PR2 tasks the end-to-end policies succeed at training / new positions / with
  distractors in 100/100/100% (hanger), 96.3/91.7/87.5% (shape cube), 91.1/86.7/78.3%
  (hammer), 88.9/83.3/62.5% (bottle cap) [A1, A2, A3, A4, A5] (Fig. 9, p. 24).
- C2: Freezing pose-trained vision is much worse: using its feature points gives 70.4/83.3/40%
  on the cube and 55.6/58.3/27.5% on the bottle; feeding the predicted pose to the control layers
  gives 0/0% on the cube and 8.9/18.3% on the hammer (training / new positions) and succeeds only
  on the hanger [A1, A2, A3, A4, A5] (Fig. 9, Sec. 6.4, pp. 23-24).
- C3: On pose estimation from about 1000 images, spatial softmax with feature points errs 1.30 cm
  against 2.59 (softmax plus fully connected), 4.75 (fully connected) and 3.71 cm (max pooling
  plus fully connected); weight decay and dropout did not close the gap [A1, A4, A5] (Table 3,
  Sec. 6.3, p. 15, p. 21, p. 33).
- C4: In simulation, training linear-Gaussian controllers for peg insertion, octopus arm and
  swimming, the trajectory optimiser learns better controllers from fewer samples than REPS, RWR,
  CEM and PILCO; the prior methods did not insert the peg, PILCO also learned a swimming gait (about
  50 minutes per iteration) and it was not run on the octopus arm [A1, A2, A3] (Fig. 4, Sec. 6.1,
  pp. 17-18, footnote 1).
- C5: Real-robot linear-Gaussian controllers for nine manipulation tasks need about 20 to 25
  samples each, about ten minutes of which 3 to 4 are interaction [A2, A3] (Fig. 7, Sec. 6.2,
  pp. 19-20).
- C6: The policies tolerate distractors that are visually separate from the target, which the
  authors credit partly to the softmax suppressing weaker activations, and fail under drastic
  backdrop changes or adjacent or occluding distractors [A4, A5] (Sec. 5.1, Sec. 6.4, Sec. 7,
  p. 14, p. 23, p. 26).
- C7: End-to-end training moves the feature points toward the target object and arm and away
  from background, compared with the pose-prediction network [A1, A4, A5] (Sec. 6.5, p. 24,
  Fig. 10, p. 25, Fig. 11).
- C8: Training neural-network policies for peg insertion and walking, a dual-gradient-descent
  variant of guided policy search (not BADMM), compared with RWR and CEM only, was the only method
  to find a successful strategy at both the training and the unseen hole positions and to walk
  consistently, although RWR eventually inserted the peg into one of four holes in 2D [A1, A2, A3]
  (Fig. 5, Sec. 6.1, p. 19, footnote 2).

## Implementation notes

- BADMM step size 0.1; penalty weights start at 0.01, doubled where the policy-controller KL is
  above average and halved where it is two standard deviations or more below (source: App. A.1,
  pp. 27-28).
- Cost: squared and log distance of three end-effector points to targets plus a torque penalty,
  weights 1e-3, 1.0 and 1e-2 (source: App. B.2, p. 33).
- Dynamics prior from three earlier iterations; at least 40 samples per mixture element, at most
  20 elements (source: App. A.3, p. 29).
- Earlier iterations' observations are reused with importance weights (source: Sec. 4.3, p. 12).
- Fig. 9's trial counts differ by test: 18/24/18, 27/36/40, 45/60/60, 27/12/40 (source: Fig. 9,
  p. 24).

## Limitations / open questions

- Needs full state at training time; freely moving objects would need instrumentation such as
  motion capture (Sec. 7, pp. 26-27).
- One instance of each feature, always present; no memory, so heavy occlusion is not handled
  (Sec. 6.5, Sec. 7, pp. 24-27).
- Table 2 (perturbed targets) shows 0/5 on ring-on-peg at 2 cm for the controllers trained
  without noise, while the text says controllers often succeed at 2 cm (Table 2, Sec. 6.2,
  pp. 20-21).

## Related

- related [[ross2011reduction]]: the same concern that supervised training must see the policy's
  own state distribution; here the teacher is also adapted toward the policy.
- related [[rusu2016policy]]: another supervised distillation of a pixel policy from stronger
  teachers, there with the same input as the student.
- related [[czarnecki2019distilling]]: which distillation updates are well behaved, on tabular
  policies.
- related [[zhang2026balanced]]: distils RGB students from state-input teachers, the same split
  between what the trainer sees and what the policy sees.
- related [[gupta2017invariant]]: reuses this paper's spatial-softmax feature-point encoder.
- related (our setting): an emulator exposes game state, so a state-input teacher distilled into a
  pixel policy is this recipe's shape. The feature-point readout assumes one instance per channel,
  which a screen full of bullets breaks. Only the privileged-teacher split carries over: the
  linear-Gaussian controllers and the BADMM step need continuous actions and locally linear
  dynamics, which button games with collisions break.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: tzeng2020visuomotor
title: "Adapting Deep Visuomotor Representations with Weak Pairwise Constraints"
authors: [Eric Tzeng, Coline Devin, Judy Hoffman, Chelsea Finn, Pieter Abbeel, Sergey Levine, Kate Saenko, Trevor Darrell]
year: 2020
venue: WAFR 2016 (Algorithmic Foundations of Robotics XII, Springer 2020; read as arXiv v5)
url: https://arxiv.org/abs/1511.07111
arxiv: 1511.07111
doi: 10.1007/978-3-030-43089-4_44
pdf_sha256: 73024383b6d3023c52e777be0d8cc1e521c63c35b1fc64b17ad884ce1f780448
tags: [domain-adaptation, sim-to-real, domain-confusion, weak-pairing, visuomotor, pose-estimation, robot-manipulation]
area: cross-domain-transfer
area2: representation-learning
status: read
read: 2026-12-19
---

# Adapting Deep Visuomotor Representations with Weak Pairwise Constraints

<!-- Read from arXiv v5 (2017-05-25), 16 PDF pages, all read (pp. 14-16 hold the references). Often
cited as "Tzeng et al. 2016" (the WAFR year). -->

## TL;DR

Adapts simulator-trained visual features to real images by pairing each real image with its nearest
synthetic one and pulling the pairs together, plus domain confusion. With 100 unlabeled real images
a PR2 hooks a rope loop 76.2% of the time, against 38.1% with synthetic data only.

## Problem

Labels are cheap in simulation and costly on a real robot, and simulated images look different
(Sec. 1, pp. 1-2). Distribution-alignment methods ignore that rendered and real images of the same
configuration could be paired; earlier paired methods need hand-made alignments (Abstract, p. 1).

## Method

### Setup

- A large labeled synthetic set x_S and a small unlabeled real set x_T; the label is an object pose
  (Sec. 3, p. 5).

### Architecture and sizes

- The deep spatial feature point network of Levine et al. for pose regression, with a domain
  classifier; weights shared between domains (Fig. 2, p. 6, Sec. 5.1, p. 10). Layer sizes are not
  restated.
- Policy: 2 layers of 40 units on the feature points and joint state, outputting joint efforts
  (Sec. 5, p. 9).

### Objective

- Pose regression loss on source and, through transferred labels, on target, plus λ times domain
  confusion (cross-entropy against a uniform domain distribution) plus ν times a pairwise loss,
  half the squared feature distance of each pair (Eq. 1-6, pp. 5-8).
- λ = 0.1 and ν = 0.01 at the third convolutional layer after ReLU; both halved when used together
  (Sec. 5.1, p. 10).

### Training and compute

- Pretrain on source (task loss, optionally confusion), pair each target image with its nearest
  source image in conv1 feature space, then train the full loss with the pairs fixed (Alg. 1, p. 9).
- Hook task: 4,000 synthetic renderings, 100 unlabeled real images (Sec. 5.2, p. 11, Table 3,
  p. 13).
- Policy by guided policy search (BADMM) on the real robot, 4 hook positions, 5 trajectories each
  per iteration, visual features frozen (Sec. 5, p. 9, Sec. 5.3, p. 13).
- Caffe. Iterations of the vision training, batch size, hardware and time: not stated.

### Design choices

- Pairwise loss without the contrastive push-apart term, since unlabeled similar pairs would be
  pushed apart (Sec. 4, p. 8).
- Pairing from a source-trained low-level feature, which attends to what the task needs (Sec. 4,
  p. 8; C5, C7).
- Confusion for the overall distribution, pairs for specific correspondences (Sec. 4, p. 6; C4).

## Assumptions

- A1: Unsupervised target: labeled simulator images and a small set of unlabeled real images (Sec. 3, p. 5)
- A2: A simulator can render the task in enough configurations that a real image has a matching synthetic one (Sec. 1, p. 2, Sec. 3, p. 5)
- A3: Features of a source-trained network are good enough to match a real image to a synthetic image with a similar label (Sec. 4, p. 8)
- A4: The pose experiment uses exactly paired images, made by replaying the real robot's joint angles in Gazebo, with 5 labeled real examples (Sec. 5.1, p. 10, Table 1, p. 10)
- A5: The policy itself is learned on the real robot, with the hook position known during training, so differences in physics are not crossed (Sec. 5, p. 9, Sec. 6, p. 14)
- A6: The evidence is from one PR2 robot, gripper pose estimation and one hook-the-loop task (Sec. 5, pp. 8-13)

## Claims

- C1: The synthetic-to-real shift is large on gripper pose estimation: training on 1005 synthetic images only gives 25.37±1.18 cm error against 0.90±0.13 cm for 1000 labeled real images [A4, A6] (Table 1, p. 10).
- C2: Pooling synthetic images with 5 labeled real ones is worse than using the 5 real ones alone (7.74±3.90 against 4.43±0.23 cm) [A4, A6] (Table 1, p. 10, Sec. 5.1, p. 11).
- C3: Domain confusion alone (6.68±0.01 cm) does not close the gap, because it can't learn the specific viewpoint differences between the domains [A1, A4, A6] (Table 1, p. 10, Sec. 5.1, p. 11).
- C4: Domain confusion with exact pairwise constraints is best (3.98±0.02 cm, against 5.21±2.48 for the pairwise loss alone and 4.43 for real only), averaged over 3 trials [A2, A4, A6] (Table 1, p. 10).
- C5: Pairing by nearest neighbour in conv1 features puts the paired hook positions far closer than random pairing: 5.9 against 22.7 cm with a static camera and 10.9 against 23.9 cm with head motion (oracle 4.1 and 4.9) [A1, A2, A3, A6] (Table 2, p. 11).
- C6: Adding the confusion loss while learning the pairing features changes the pairing error little (6.1 against 5.9 cm static, 10.6 against 10.9 cm with head motion) [A1, A2, A3, A6] (Table 2, p. 11).
- C7: The pairs match the hook position and largely ignore the arm, which is irrelevant to the task [A2, A3, A6] (Fig. 4, p. 12, Sec. 5.2, p. 12).
- C8: Hook-loop success: weakly paired alignment with 100 unlabeled real images gives 76.2±16%, against synthetic only 38.1±8%, random pairs 33.3±16%, autoencoder features 28.6±25% (100 images) and 33.2±15% (500) [A1, A2, A3, A5, A6] (Table 3, p. 13).
- C9: The adapted features perform as well as an oracle trained on 500 labeled real images (76.2±16% against 71.4±14%) [A1, A2, A3, A5, A6] (Table 3, p. 13, Sec. 5.3, p. 13).
- C10: A deep spatial autoencoder's feature points tend to model the robot arm's position rather than the hook, since nothing pushes them to model the hook [A5, A6] (Sec. 5.3, p. 13).
- C11: The controller learns to use the hook position only if the feature points are consistent; with inconsistent ones, as in many baselines, it places the loop at a possible hook position but not the current one [A5, A6] (Sec. 5.3, pp. 13-14).

## Implementation notes

- "Same feature extractor for both domains" means shared weights (source: Fig. 2, p. 6).
- Minibatches hold equal numbers of real and synthetic images in the pose experiment (source: Table 1 caption, p. 10).
- The hook policy is tested 14 times per trial, twice at each of 7 positions, 4 of them used in training (source: Sec. 5.3, p. 13).

## Limitations / open questions

- Physics mismatch is not handled; training whole policies in simulation is future work (Sec. 6, p. 14).
- Internal inconsistency: the text says guided policy search ran 13 iterations, the Table 3 caption says 12 (Sec. 5.3, p. 13).
- The Table 1 caption claims a 20% relative improvement without saying over which row (p. 10).
- The success rates have wide intervals over 3 repeats, so 76.2% against 71.4% does not rank the two (Table 3, p. 13; reader's reading).
- Code and data were to be released on acceptance (Sec. 4, p. 8).
- Open question: nearest-neighbour pairs are only as good as the source features on target images; what happens when the gap is large enough that pairing is near random?

## Related

- uses [[levine2016visuomotor]]: builds on its spatial feature point network and guided policy search pipeline.
- uses [[ganin2016domain]]: cites its domain-classifier confusion with Tzeng et al. 2015 as the distribution-alignment loss.
- related [[tzeng2017adversarial]]: the same authors' later unpaired, untied-encoder adversarial method.
- related [[long2015adaptation]]: MMD alignment, cited as the other distribution-level approach.
- related [[bousmalis2017pixellevel]]: adapts synthetic images to real in pixel space with no pairs.
- related [[tobin2017domain]]: randomises the simulator so that no real images are needed.
- related [[zhang2020correspondence]]: learns correspondences across domains for control from unpaired data, with dynamics as the constraint instead of nearest-neighbour pairs.
- related (our setting, untested): pairing frames of two looks of one game by the nearest source features, then pulling pairs together, is cheap to try where the same inputs can't be replayed in both.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

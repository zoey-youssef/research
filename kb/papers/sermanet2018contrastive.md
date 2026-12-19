---
id: sermanet2018contrastive
title: "Time-Contrastive Networks: Self-Supervised Learning from Video"
authors: [Pierre Sermanet, Corey Lynch, Yevgen Chebotar, Jasmine Hsu, Eric Jang, Stefan Schaal, Sergey Levine]
year: 2018
venue: ICRA 2018 conference paper (read as arXiv v3)
url: https://arxiv.org/abs/1704.06888
arxiv: 1704.06888
doi: 10.1109/icra.2018.8462891
pdf_sha256: a1be44788d8bf87a25ea1470439a2fa49f90532211c191964f77cfc17906ab9d
tags: [time-contrastive, self-supervised, video, multi-view, third-person-imitation, triplet-loss, robot-manipulation, reward-learning]
area: imitation-from-video
area2: representation-learning
status: read
read: 2026-12-19
---

# Time-Contrastive Networks: Self-Supervised Learning from Video

<!-- Read from arXiv v3 (2018-03-20), 15 PDF pages, all read, appendix included (pp. 10-15;
p. 9 is references). Tables I, II and IV were read from 270 dpi crops; figure values are read
off and marked. The supplementary videos were not watched. -->

## TL;DR

Learns an image embedding from unlabeled video: frames from two views at the same moment attract,
frames nearby in time repel. It serves as an RL reward that teaches a real robot to pour from one
human video, and lets a robot mimic human poses without pose labels.

## Problem

Imitating a person from third-person video needs features that keep what matters (contact, pose,
liquid level) and ignore viewpoint, background and embodiment, without labels or a given
correspondence (Sec. I, pp. 1-2).

## Method

### Setup

- Unlabeled videos: synchronized pairs from two smartphones (multi-view), or one video
  (single-view) (Sec. III-A, p. 3).
- Imitation input: a single human video from a random viewpoint; output: a robot policy
  (Sec. III-B, p. 4).

### Architecture and sizes

- ImageNet-pretrained Inception up to layer Mixed_5d, then 2 convolutional layers, a spatial
  softmax and a fully connected layer giving a 32-d embedding (Sec. IV-A2, p. 5).
- Pose imitation adds a joint decoder with 2 fully connected layers (128, then 8 joint values)
  (App. D2, p. 11).

### Objective

- Triplet loss: ||f(anchor) - f(positive)||² + margin < ||f(anchor) - f(negative)||², margin 0.2
  (Sec. III-A, p. 3, Sec. IV-A2, p. 5). Multi-view: the positive is the same instant in the other
  view; negatives are other times in the same sequence.
- Single-view: positive within 0.2 s of the anchor, negatives outside a margin range of 2 times
  the positive range (Sec. III-A, p. 3, Fig. 3).
- RL reward: -α||w_t - v_t||² - β sqrt(γ + ||w_t - v_t||²), v the demonstration's embeddings and w
  the robot camera's (Sec. III-B, p. 4).
- Pose: L2 regression of joints from self-observation and/or human imitation data (App. D2, p. 11).

### Training and compute

- Pouring attributes: 133 training sequences of about 5 s (about 11 minutes), 17 validation, 30
  test (Sec. IV-A1, p. 5); training iterations 47k to 938k (Table I, p. 5, Table IV, p. 10).
- Robot pouring: about 1 hour of multi-view video: about 20 minutes of human pouring, 20 of other
  cup handling and 20 of robot arms handling cups (Sec. IV-B1, pp. 6-7).
- Pose: about 2 hours of human and 3 hours of robot motion for the time-contrastive signal, 40
  minutes of human supervision (App. D1, p. 11, App. D2, p. 12).
- Policy: PILQR (LQR updates plus path-integral corrections) on a KUKA 7-DoF arm; the state is
  joint angles, velocities and the TCN features (Sec. III-B, p. 4, App. B, p. 10).
- Hardware, batch size, learning rate, α, β, γ and wall-clock time: not stated.

### Design choices

- Time as the contrast, anchored by a second view, so the model must explain what changes over
  time and ignore what changes with view (Sec. III-A, p. 3; C1, C2).
- Robot-arm clips in the training data, needed for the embedding to match human and robot pouring
  (Sec. IV-B1, p. 7). No ablation number.
- Triplet loss; npairs and lifted-structure losses are comparable (Sec. IV-A2, p. 5; C4).

## Assumptions

- A1: Multi-view training video: synchronized cameras see the same events from different viewpoints (Sec. III-A, p. 3)
- A2: The scene's task-relevant state changes over time, so frames far apart in time differ and near ones are similar (reader's inference, Sec. III-A, p. 3)
- A3: The network starts from ImageNet-pretrained Inception features (Sec. IV-A2, p. 5)
- A4: One embedding is trained per task, on video of that task's setting including failures and other interactions (App. A, p. 10)
- A5: The robot imitation data include the robot's own arm (Sec. IV-B1, p. 7)
- A6: The pouring evaluation is small: short sequences of one activity, labeled keyframes, clear cups only at test (Sec. IV-A1, p. 5, Sec. IV-A5, p. 6)
- A7: The reward compares robot and demonstration frames at the same time step, so the demonstration's timing suits the robot (reader's inference, Sec. III-B, p. 4)
- A8: Policies are trajectory-centric time-varying linear-Gaussian controllers trained on the real or simulated robot, with joint state available (App. B, p. 10)
- A9: The robot can record its own joints together with its own images (Sec. III-C, p. 4)
- A10: Models are selected by validation loss, without labels, unless a claim says otherwise (Sec. IV-A3, p. 5)

## Claims

- C1: On pouring, multi-view TCN (triplet) has alignment error 18.8% and attribute classification error 21.4%, against single-view TCN 25.8% and 24.3%, shuffle & learn 22.8% and 27.0%, ImageNet-Inception 29.8% and 51.9%, random 28.1% and 54.2% [A1, A2, A3, A4, A6, A10] (Table I, p. 5).
- C2: Single-view TCN and shuffle & learn are on par for classification but not for alignment [A2, A3, A4, A6, A10] (Sec. IV-A5, p. 6, Table I, p. 5).
- C3: Off-the-shelf ImageNet-Inception features do much worse than the learned embeddings, close to random on both metrics [A6] (Table I, p. 5, Sec. IV-A5, p. 6).
- C4: npairs and lifted-structure losses give results comparable to the triplet loss (multi-view: alignment 18.1% and 18.0%, classification 22.2% and 19.6%) [A1, A3, A6, A10] (Table I, p. 5, Sec. IV-A2, p. 5).
- C5: Selecting models by validation loss is only slightly worse than selecting by a small labeled validation set, except for shuffle & learn [A1, A3, A6] (Sec. IV-A3, p. 5, Table I, p. 5, Table IV, p. 10).
- C6: With label-based model selection, multi-view TCN beats single-view models on the same data with about 15x less training (47k iterations against 738k; alignment 17.5% against 26.6%) [A1, A2, A3, A6] (Table IV, p. 10, Sec. IV-A4, p. 5).
- C7: With one third-person human demonstration, the robot using the multi-view TCN reward learns to pour beads in 10 PILQR iterations of 10 roll-outs, while single-view TCN, shuffle & learn and ImageNet-Inception rewards fail; read off Fig. 7 (weight axis), about 145 g of a 189 g maximum at iteration 10, over 4 runs [A1, A2, A3, A4, A5, A7, A8, A10] (Fig. 7, p. 7, Sec. IV-B2, p. 7).
- C8: With a different human demonstration the pattern repeats over 20 iterations; read off Fig. 12 (weight axis), multi-view TCN ends near 120 g and the others near 0 [A1, A2, A3, A4, A5, A7, A8, A10] (Fig. 12, p. 12, Sec. IV-B2, p. 7).
- C9: In simulation the robot learns to move a plate between dish racks from third-person VR demonstrations in 10 iterations of 10 roll-outs (shown qualitatively, without baselines) [A1, A2, A3, A4, A7, A8] (Sec. IV-B3, p. 7, Fig. 5, p. 6).
- C10: Human pose imitation, joint distance error: the self-supervised TC + Self model (32.1±0.3%) beats human supervision (33.4±0.4%) and self-regression alone (38.8±0.1%); random joints give 42.4±0.1% and all signals together 29.5±0.2% [A1, A3, A9] (Table III, p. 8, App. D3, p. 12).
- C11: Adding time-contrastive supervision to any other signal significantly lowers imitation error, and the error keeps falling with more unlabeled sequences [A1, A3, A9] (App. D3, p. 12, Table III, p. 8, Fig. 15, p. 13).
- C12: Per joint, the unsupervised TC + Self model is almost as good as TC + Human + Self on every joint but shoulder pan, where it is worse than random [A1, A3, A9] (Fig. 16, p. 13, App. D4, p. 12).
- C13: At camera angles and distances not seen in training (3 fixed viewpoints), the pose error of TC + Human + Self rises but the model does not break down and stays competitive [A1, A3, A9] (App. E, p. 13, Fig. 19, Fig. 20, p. 14).
- C14: Before training the embedding clusters by view and by agent; after training each view and agent spreads over the whole manifold [A1, A3, A9] (Fig. 17, Fig. 18, p. 14, App. F, p. 13).

## Implementation notes

- Multi-view capture uses two operators, one holding a fixed viewpoint and one moving freely (source: Sec. III-A, p. 3).
- shuffle & learn baseline: tmax 60, tmin 15, negative ratio 0.75, no motion-biased sampling for either method (source: Sec. IV-A2, p. 5).
- Initial exploration is set higher on the wrist joint for pouring, for all compared methods (source: Sec. IV-B1, p. 7).
- Code and data are announced at sermanet.github.io/imitate, not checked (source: Abstract, p. 1).

## Limitations / open questions

- Needs multi-view video, which is much rarer than ordinary video (App. A, p. 10).
- A separate TCN per task; a shared multi-task embedding is future work (App. A, p. 10).
- The pose error is a weak measure: people imitate the robot differently and perfect imitation is impossible (Sec. IV-C, p. 8, App. D1, p. 11).
- Internal inconsistency: the 15x shorter training holds in Table IV (label-selected) only; in Table I (loss-selected) multi-view triplet took 397k iterations and single-view 266k (p. 5, p. 10).
- Internal inconsistency: the means of Table II's five attributes give 22.6% for multi-view npairs and 52.5% for ImageNet-Inception, where Table I has 22.2% and 51.9% (p. 5, p. 6).
- On "recipient has liquid", shuffle & learn (28.0%) beats multi-view TCN with triplet (31.5%) and npairs (35.5%) (Table II, p. 6).
- The text says the error keeps falling with more unlabeled sequences, but Fig. 15 is flat from 20 to 30 (TC + Self about 32.0, then 32.1) (p. 13).
- Fig. 19 and Fig. 20 plot an L2 error on a 0 to 0.2 scale, not the percentage of Table III, so the appendix's comparison with the human-supervised model can't be checked from them (pp. 13-14).

## Related

- related [[stadie2017thirdperson]]: third-person imitation by adversarial domain confusion, which this paper cites as prior work; here the invariance comes from paired views.
- related [[liu2018context]]: translates demonstrations between viewpoints and excludes human-to-robot shift, which this paper targets.
- related [[aytar2018youtube]]: learns a time-based self-supervised embedding from single videos and rewards an agent with it.
- related [[dwibedi2019cycle]]: temporal cycle-consistency, a correspondence signal across videos compared with TCN.
- related [[zakka2021xirl]]: uses TCN as a reward baseline across embodiments and beats it with a cycle-consistency embedding.
- related [[nair2022r3m]]: uses a time-contrastive loss on large human video for frozen control features.
- related (our setting, untested): two looks of one game replaying the same inputs would give exact cross-view pairs for a time-contrastive loss; a single recording gives only the weaker single-view form.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

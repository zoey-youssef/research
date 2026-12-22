---
id: zhu2023transfer
title: "Transfer Learning in Deep Reinforcement Learning: A Survey"
authors: [Zhuangdi Zhu, Kaixiang Lin, Anil K. Jain, Jiayu Zhou]
year: 2023
venue: IEEE TPAMI 2023
url: https://arxiv.org/abs/2009.07888
arxiv: 2009.07888
doi: 10.1109/tpami.2023.3292075
pdf_sha256: 00ae71e786af1e27f96fd54570f4feb44c85eda2b2e6ad5816f8a1379fba8832
tags: [survey, transfer-learning, reward-shaping, successor-representation, policy-distillation]
area: cross-domain-transfer
area2: rl-algorithms
status: read
read: 2026-12-21
---

# Transfer Learning in Deep Reinforcement Learning: A Survey

## TL;DR

Survey that sorts deep RL transfer mainly by what is transferred. Reward enters as something shaped,
learned from demonstrations, or the thing that differs between tasks; it calls transfer of learned
representations to other dynamics an open question. No experiments of its own.

## Problem

Earlier transfer-in-RL surveys predate the deep-RL work of the last decade (Sec. 1, p. 1,
Sec. 4, p. 5).

## Method

### Setup

- A literature survey of arXiv v7 (July 2023). Transfer: learn a target MDP's policy from information
  about source MDPs plus the target's own (Sec. 2.3, p. 3).
- Source and target may differ in S, A, R, T, initial states or episode length (Sec. 3.2.1, p. 4).

### Architecture and sizes

- Five questions to sort methods: what is transferred, which RL frameworks fit, how source and target
  differ, what is available in the target, and sample efficiency (Sec. 3.1, p. 4).
- Sections by category: reward shaping, learning from demonstrations, policy transfer (distillation,
  reuse), inter-task mapping, representation transfer (reuse, disentangling) (Sec. 5, pp. 5-14).
- Where the reward sits: an auxiliary reward F added to R (Eq. 1, p. 5); a discriminator's output as
  reward in demonstration methods (Sec. 5.2, pp. 7-8); a mapped state distance as shaping reward
  (Sec. 5.4, p. 10); the difference between tasks in successor features and UVFA, with r = φ·w or a
  goal (Sec. 5.5.2, pp. 11-13).

### Objective

- none

### Training and compute

- none

### Design choices

- Organise mainly by the transferred knowledge (C1).

## Assumptions

- none

## Claims

- C1: The survey's organising question is what knowledge is transferred, with further groups by how transfer happens (inter-task mapping, representation learning) [] (Sec. 1, p. 2, Sec. 5, p. 5).
- C2: Reward shaping transfers external knowledge as an added reward, which changes the target MDP's reward function [] (Sec. 5.1, p. 5).
- C3: In its reward-shaping table, five of the six rows keep source and target MDPs equal; the sixth differs in states and actions [] (Table 1, p. 7).
- C4: In its policy-transfer table, the four distillation works are listed as differing in S and A, and the two reuse works in R [] (Table 3, p. 11).
- C5: In its representation-transfer table, the four network-reuse works are listed as differing in S and A, and the five successor or universal-value works in R only [] (Table 5, p. 14).
- C6: Successor representations with GPI for multiple tasks rest on a stronger assumption, rewards linear in a shared feature set; a later extension drops linearity at the cost of a looser lower bound [] (Sec. 5.5.2, p. 12).
- C7: A learned successor representation might not transfer to an MDP with different transition dynamics, because its occupancy distribution may no longer hold; the authors suggest model-based methods or a state representation trained across dynamics as possible routes, untested [] (Sec. 5.5.3, p. 13).
- C8: Drastic reward differences are unresolved: good policies for one reward may be harmful for another, and how many and which sub-tasks make a general enough basis is not clear [] (Sec. 5.5.3, p. 13).
- C9: Methods that allow dynamics or state distributions to change are important future work for disentangled representations [] (Sec. 5.5.3, p. 13).

- C10: Among its future directions, the survey says some disentanglement solutions for meta and
  multi-task RL hinge on strict assumptions, such as linear dependence among domain dynamics or
  learning goals [] (Sec. 7, pp. 14-15).

## Implementation notes

- none

## Limitations / open questions

- The text and tables don't fully agree: Distral is described as handling different dynamics and
  rewards but listed as S, A; a latent-model method is said to transfer across rewards on shared
  dynamics but listed as S, A (Sec. 5.3.2, p. 9, Table 3, p. 11, Sec. 5.5.1, p. 11, Table 5, p. 14).
- No row of Tables 1, 3, 4 or 5 names T as what differs, though Sec. 3.2.1 lists it as possible
  (Table 1, p. 7, Table 3, p. 11, Table 4, p. 12, Table 5, p. 14).
- The survey's nearest case to one reward in different worlds: modular policy networks (its [52],
  Devin et al.) reuse a task-specific module across different robots doing the same task; what is
  shared is a policy module, not a model of the reward (Sec. 5.5.1, p. 11).
- Reader's reading (not the survey's claims): the survey has no category for one reward split shared by
  tasks whose dynamics differ. Its reward-centred methods (successor features, UVFA) assume equal
  dynamics, and what it lists for other differences transfers policies, representations or mappings,
  not a model of the reward.

## Related

- related [[barreto2017successor]]: the successor-feature and GPI method its Sec. 5.5.2 builds on.
- related [[barreto2018transfer]]: the extension beyond linear rewards it cites (C6).
- related [[schaul2015universal]]: UVFA, described as the other disentangling route (Sec. 5.5.2, p. 12).
- related [[ng1999policy]]: potential-based shaping, the base of its reward-shaping section (Sec. 5.1, p. 5).
- related [[kirk2023survey]]: the zero-shot generalisation survey it sends readers to for meta-RL (Sec. 2.4, p. 4).
- related [[serrano2024crossdomain]]: a survey of transfer across different state and action spaces.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

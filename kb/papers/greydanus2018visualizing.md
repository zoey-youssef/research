---
id: greydanus2018visualizing
title: Visualizing and Understanding Atari Agents
authors: [Sam Greydanus, Anurag Koul, Jonathan Dodge, Alan Fern]
year: 2018
venue: ICML 2018
url: https://arxiv.org/abs/1711.00138
arxiv: 1711.00138
doi:
pdf_sha256: 85449caa5fb87ecc6a2d8f891e0ef0d4f7e4aa487ed97d775930bac6d77d5e63
tags: [saliency, perturbation-saliency, interpretability, atari, a3c, user-study]
area: rl-algorithms
area2: representation-learning
status: read
read: 2026-12-23
---

# Visualizing and Understanding Atari Agents

## TL;DR

Saliency maps for A3C Atari agents made by blurring one patch of the current frame and measuring
how far the policy or value output moves. Read by eye, they separate agents trained to cheat on
planted hint pixels from controls; the strategies read from strong agents are not tested further.

## Problem

It is often unclear what strategy a deep RL agent uses. Jacobian saliency, the main tool in earlier
work on deep RL agents, gave maps the authors found hard to interpret (Sec. 1, Sec. 2, p. 1, p. 2).

## Method

### Setup

- Input: a trained recurrent actor-critic agent and a frame of its episode. Output: one map for the
  policy and one for the value estimate, drawn in blue and red (Sec. 3, p. 3, p. 4).
- Six Atari 2600 games: Pong, Breakout, SpaceInvaders (strong agents), MsPacman, Frostbite, Enduro
  (agents below human) (Sec. 1, Sec. 4.6, p. 1, p. 7).

### Architecture and sizes

- Agent input: the current frame, grayscale, downsampled by 2, cropped to 80×80, in [0, 1]. 4 conv
  layers (32 filters, 3×3, stride 2, padding 1), an LSTM of 256 units, a linear layer of n+1 outputs
  (n actions and the value) (Sec. 4.1, p. 4).
- Perturbation: the frame is blended with a Gaussian blur of itself (σ = 3) through a Gaussian mask
  (σ² = 25) centred on pixel (i, j) (Sec. 3, Eq. 1, p. 3).
- Policy score: half the squared distance between the action logits with and without the
  perturbation of frame t only; value score: the same for the value estimate (Eq. 2-4, p. 3, p. 4).
- Scores are computed every k = 5 pixels, upsampled and added to a colour channel (Sec. 3, p. 4).

### Objective

- The agents: A3C, discount 0.99, generalised advantage estimation with λ = 1.0 (Sec. 4.1, p. 4).
- Overfit and control agents: supervised prediction of a strong expert's policy (Sec. 4.4, p. 6).

### Training and compute

- Strong agents: 40 million frames each, 20 CPU processes, shared Adam, learning rate 1e-4
  (Sec. 4.1, p. 4).
- Overfit and control agents: stopped after 3×10^6 frames (Sec. 4.4, p. 6).
- Wall-clock time and the cost of a map are not stated.

### Design choices

- Blur instead of a constant-colour patch, which would add colour and edge information
  (Sec. 2, p. 3); no ablation.
- Logits instead of softmax probabilities: sharper maps (C11).
- Perturbation instead of the Jacobian: the authors hypothesise that staying near meaningful images
  is what makes the maps readable (C1) (Sec. 3, p. 4).

## Assumptions

- A1: The agent is a recurrent CNN-LSTM actor-critic that sees one downsampled grayscale frame per
  step (Sec. 3, Sec. 4.1, p. 3, p. 4).
- A2: The environment is an Atari 2600 game with a discrete action set (Sec. 4.1, p. 4).
- A3: Blurring a region removes information there without introducing new information
  (Sec. 2, Sec. 3, p. 3).
- A4: What a map shows is judged by a person looking at frames or videos, not by a score
  (reader's inference, Sec. 4.2, p. 4).
- A5: The information that matters is visible in the current frame at a place a local blur can
  disturb (reader's inference, Sec. 3, p. 3).
- A6: The agent was trained by reinforcement learning with A3C (Sec. 3, Sec. 4.1, p. 3, p. 4).
- A7: The agent was trained by supervised prediction of an expert's policy, on frames carrying a
  planted cue that encodes the expert's action (controls: a random cue) (Sec. 4.4, p. 6).

## Claims

- C1: Jacobian saliency maps of these agents are of generally poor quality, while the blur-based maps
  are easier to interpret (shown as a visual comparison on a Breakout frame) [A1, A3, A4, A6] (Sec. 1,
  Fig. 1, p. 1, p. 2).
- C2: A strong Pong agent (wins over 95% of the time) attends to little besides its own paddle, not
  even the ball, while the ball approaches, and only to the ball after its winning shot; the authors
  take this as evidence that it exploits the deterministic opponent and is not robust
  [A1, A3, A4, A5, A6] (Sec. 4.2, Fig. 3a, p. 4).
- C3: Maps of a strong SpaceInvaders agent show an aiming strategy: first the actor, then the critic
  highlight one target before it is shot [A1, A3, A4, A6] (Sec. 4.2, p. 5).
- C4: A strong Breakout agent enters and leaves a tunneling mode within a single frame: 20 frames
  after a quiet frame the value map turns to the far left of the wall and stays there for the next
  70 frames [A1, A3, A4, A6] (Sec. 4.2, p. 5).
- C5: Over 40 million frames of training, what the agents' maps highlight changes significantly: in
  Breakout and SpaceInvaders from an initial lack of focus, while in Pong it only appears to shift
  slightly to favor the ball; the regions most salient to the actor are generally very different
  from the critic's [A1, A3, A4, A6] (Sec. 4.3, Fig. 4, p. 5, p. 6).
- C6: Agents trained to copy an expert from frames carrying its action as planted hint pixels, and
  controls given random hint pixels, both reach human-baseline reward or better and cannot be told
  apart by behaviour, but the maps differ clearly in all three games (Pong, SpaceInvaders, Breakout)
  [A1, A3, A4, A5, A7] (Sec. 4.4, Fig. 5, p. 6, p. 7).
- C7: In a study of 31 students shown Breakout videos of one overfit and one control agent, the share
  choosing the control as the more robust rose from 35.5% to 58.1% when saliency was added; those
  choosing the overfit one fell from 48.4% to 25.8%, and 16.1% could not tell either way
  [A1, A3, A4, A7]
  (Sec. 4.5, Table 1, p. 7).
- C8: Asked what the agent mainly uses, 67.7% named the hint pixels for the overfit agent once they
  saw saliency; for the control agent the share naming the ball fell from 41.9% to 32.3%, probably
  because the maps show it tracking several objects [A1, A3, A4, A7] (Sec. 4.5, p. 7).
- C9: In MsPacman, Frostbite and Enduro, where the agents never passed human baselines, the maps show
  them ignoring what they should track (ghosts and Pac-Man, the destination platform, other cars)
  and attending to distractors; the authors find that a ghost hit gives zero reward in MsPacman
  [A1, A3, A4, A6] (Sec. 4.6, Fig. 6, p. 7, p. 8).
- C10: Shrinking the LSTM cell state by 1% moves the policy most just before the ball hits the paddle
  in Pong and Breakout (less clear in SpaceInvaders); the authors call this preliminary, since the
  policy may be most sensitive to any perturbation then [A1, A6] (Sec. 4.7, Fig. 7, p. 8).
- C11: Taking the difference in logits gives sharper maps than taking it in softmax probabilities
  [A1, A3, A4, A6] (footnote 3, p. 3).
- C12: The authors conclude the method gives effective visualisations that help non-experts, but that
  explanations satisfying human users will need many techniques, not one [A1, A2, A4, A6]
  (Sec. 5, p. 8).
- C13: In the three games' example frames the overfit agents' maps light up on the hint pixels and
  the controls' do not; the authors say this validates the method, in that it can pinpoint regions
  already known to be important [A1, A3, A4, A5, A7] (Sec. 4.4, Fig. 5, p. 7).

## Implementation notes

- The blur is applied to the preprocessed frame the agent sees, inferred from the perturbation being
  defined on the agent's input frames (source: assumption).
- The maps are computed on fully trained agents' game frames when training stages are compared
  (source: Fig. 4, p. 6).
- How the scores are scaled for display is not stated (source: Sec. 3, p. 4).
- Authors' code, not read here: github.com/greydanus/visualize_atari (source: footnote 1, p. 1).

## Limitations / open questions

- The memory experiment is preliminary and the authors say other visualisation tools may be needed
  (Sec. 4.7, p. 8).
- Reader's observation: the only comparison with an untrained network is qualitative (Fig. 4,
  leftmost column, single frames, no similarity score). The untrained maps look clearly different
  from the trained ones in Breakout and SpaceInvaders, and much alike in Pong, where the ball and
  both paddles already light up (p. 5, p. 6).
- Reader's observation: no experiment changes a highlighted object and checks the action, so C2-C4
  and C9 are readings of pictures. In C9 the link from the zero ghost reward to the failure is the
  authors' explanation, not an intervention.
- Reader's observation: the hint-pixel test (C6, C13) is a known-answer test in both directions,
  lit for overfit agents and dark for controls, but for one planted cue, on single example frames,
  with use inferred from how the agents were trained and not measured by changing the hints. It
  does not show that a lit or dark natural screen element is used or unused.
- Reader's observation: every participant saw the videos without saliency first and with it second,
  with no control group or significance test (C7, C8).
- Open question: a blur changes nothing on a flat background, so does the map of any network,
  trained or not, light up on small high-contrast objects such as score digits and icons?

## Related

- uses [[mnih2016asynchronous]]: the agents are trained with A3C (Sec. 3, p. 3).
- related [[wang2016dueling]]: the Jacobian saliency maps of value and advantage streams that this
  work cites as prior practice (Sec. 1, p. 1).
- related [[stooke2021decoupling]]: reads what Breakout encoders attend to (its claim C11), used
  there to compare a weak and a strong encoder.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

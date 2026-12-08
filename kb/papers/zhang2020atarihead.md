---
id: zhang2020atarihead
title: "Atari-HEAD: Atari Human Eye-Tracking and Demonstration Dataset"
authors: [Ruohan Zhang, Calen Walshe, Zhuode Liu, Lin Guan, Karl S. Muller, Jake A. Whritner, Luxin Zhang, Mary M. Hayhoe, Dana H. Ballard]
year: 2020
venue: AAAI 2020 (arXiv v2 read)
url: https://arxiv.org/abs/1903.06754
arxiv: 1903.06754
doi: 10.1609/aaai.v34i04.6161
pdf_sha256: e91049dd960ddd955ca433670f994817a3f7cd848dd9b3a8062d4e507de3b2f2
tags: [dataset, human-demonstrations, eye-tracking, behaviour-cloning, attention, atari]
area: game-agents
area2: rl-algorithms
status: read
read: 2026-12-08
---

# Atari-HEAD: Atari Human Eye-Tracking and Demonstration Dataset

<!-- Read from arXiv v2 (2019-09-07), all 13 PDF pages: pp. 1-8 paper, pp. 8-9 references, pp. 10-13 appendix (games, gaze network, gaze and accuracy tables, networks, score table). The dataset and tools were not downloaded or inspected. -->

## TL;DR

A public dataset of 117 hours of human play on 20 Atari games with actions and eye gaze, recorded
with the game pausing for each key press. Behaviour cloning on it is the baseline; masking the
input with predicted gaze (AGIL) raises action accuracy on all 20 games and score on 19.

## Problem

Imitation results are hard to reproduce because each study collects its own human data, with
uncontrolled skill, setup, tools and size, and sub-optimal demonstrations can make behaviour cloning
perform badly (p. 1). Human gaze, a signal of visual attention, was missing from game demonstration
datasets; the Atari Grand Challenge data came from crowdsourced players of mixed skill (p. 2).

## Method

### Setup

- ALE with a randomly generated seed per human game (ALE is deterministic given the seed); 20 games
  chosen for varied dynamics, visuals, reward and difficulty (p. 2). Games: Alien, Asterix, Bank
  Heist, Berzerk, Breakout, Centipede, Demon Attack, Enduro, Freeway, Frostbite, Hero, Montezuma's
  Revenge, Ms. Pacman, Name This Game, Phoenix, River Raid, Road Runner, Seaquest, Space Invaders,
  Venture (Fig. 1, p. 10).
- Recorded per frame: image, keystroke action, human decision time, gaze positions and immediate
  reward (p. 2). Gaze at 1000 Hz with an EyeLink 1000; screen 64.6×40.0 cm (1280×840 pixels) at
  78.7 cm, 44.6×28.5 visual degrees (pp. 2-3). Published images are RGB (p. 4).
- Semi-frame-by-frame mode: the game pauses at every frame until the player acts; holding a key runs
  it continuously at 20 Hz (p. 3).
- Subjects: 4 amateur players familiar with the games. Trials last 15 minutes with at least 15
  minutes' rest; the game restarts each trial. For each game one player also played until game over
  or a 2-hour limit (p. 3).

### Architecture and sizes

- Gaze network: 4 stacked grayscale frames, three conv layers (32 8×8 stride 4; 64 4×4 stride 2; 64
  3×3 stride 1), three deconv layers mirroring them (64, 32, 1 channels), softmax to a saliency map
  (Fig. 2, p. 10).
- Behaviour cloning network: one grayscale frame, the same three conv layers, a 512-unit layer and 18
  actions (Fig. 4, p. 12).
- AGIL: two such conv stacks, one on the frame and one on the frame multiplied by the predicted gaze
  map, averaged before the 512-unit layer (Fig. 5, p. 12).
- Input resolution: not stated.

### Objective

- Gaze: KL divergence to the human gaze distribution, ε = 1e-10; gaze points are blurred with a
  Gaussian of σ = 1 visual degree to make the target (Eq. 2, p. 4, p. 6).
- Imitation: negative log-likelihood of the human action over the 18 actions (Eq. 4, p. 7).
- Metrics: NSS, AUC, KL and CC for gaze; action-matching accuracy and game score for imitation
  (pp. 4-7).

### Training and compute

- A separate gaze network per game, 80% of the data for training and 20% for testing (p. 6). The
  authors advise splitting before shuffling, since neighbouring frames are highly correlated (p. 4).
- Imitation scores: 500 episodes per game, each with a random seed, cut off after 108K frames; the
  action is sampled from a softmax over the network's action probabilities with temperature 1
  (Table 3, p. 13).
- Optimiser, learning rate, batch size, epochs, hardware and time: not stated.

### Design choices

- Pausing per frame so each state is paired with the action meant for it, and players are less
  tired and less affected by inattentive blindness (p. 3, C4); no controlled comparison with
  60 Hz play.
- Gaze network rather than optical flow or bottom-up saliency (C5).
- A gaze-masked second input channel for imitation (C6, C8).
- Dropout raised action accuracy but lowered game score (C11).

## Assumptions

- A1: Demonstrations are recorded in semi-frame-by-frame mode, where the player has unlimited time per
  decision (p. 3).
- A2: The data come from 4 amateur players who know the games, mostly in 15-minute trials that restart
  the game (p. 3).
- A3: ALE Atari games with discrete actions (18), a random seed per game, on the 20 listed titles
  (p. 2, p. 7).
- A4: Gaze is recorded with a calibrated laboratory eye tracker and a fixed viewing geometry
  (pp. 2-3).
- A5: One model per game, trained on that game's data (reader's inference, p. 6).
- A6: Imitation scores come from softmax-sampled actions over 500 seeded episodes cut off at 108K
  frames (Table 3, p. 13).
- A7: Human scores from other papers and the community records come from different platforms and
  play modes, matched only to the authors' best knowledge (Table 1, p. 5).

## Claims

- C1: The dataset holds 117.07 hours of play by 4 subjects on 20 games, with 7,937,159 action
  demonstrations and 328,870,044 usable gaze samples [A1, A2, A3, A4] (p. 3).
- C2: Mean gaze position error at the end of a trial, over 471 trials, is 0.40 visual degrees
  (2.94 pixels or 0.56 cm), under 1% of the stimulus size [A4] (p. 3).
- C3: In the 2-hour mode the players reach comparable or better scores than the community world
  records on 8 games; on 6 others the 2-hour limit was reached and the authors say the players could
  pass the record by continuing; these 2-hour scores are above those reported by earlier human
  datasets and studies [A1, A2, A3, A7] (p. 4, Table 1, p. 5).
- C4: Frame-by-frame play pairs state s_t with action a_t at every step; in continuous play the
  250-300 ms human reaction delay mismatches them, which harms supervised learning [A1] (p. 3,
  Fig. 2, p. 3).
- C5: Per-game gaze networks predict human gaze much better than optical flow and Itti-Koch
  bottom-up saliency on all four metrics averaged over 20 games, with mean AUC 0.971 (minimum 0.945
  Ms. Pacman, maximum 0.988 Enduro) [A3, A4, A5] (p. 6, Fig. 6, p. 6, Table 1, p. 11).
- C6: Adding predicted gaze (AGIL) raises action-matching accuracy over behaviour cloning on all 20
  games, by 7 percentage points on average (printed as 7%; means 0.589 to 0.661); the largest absolute
  gains are Name This Game +0.195, Alien +0.185, Seaquest +0.160, Ms. Pacman +0.123, Asterix +0.122
  and Frostbite +0.120, games with many task-relevant objects on screen at once
  [A1, A2, A3, A4, A5] (p. 7, Table 2, p. 11).
- C7: Behaviour cloning on Atari-HEAD scores higher than the imitation results reported on the Hester
  and Kurin datasets: in Table 3, on 12 of the 13 games with a correctly attributed Hester-IL score
  (Breakout is lower, 1.3 against 3.5) and on all 3 games with a Kurin-IL score; the authors attribute
  this to their data's scale and quality [A1, A2, A3, A5, A6, A7] (p. 7, Fig. 8, p. 8, Table 3,
  p. 13).
- C8: AGIL improves game score over behaviour cloning on 19 of the 20 games (not Enduro), by 115.26%
  on average [A1, A2, A3, A4, A5, A6] (p. 7, Table 3, p. 13).
- C9: Mean scores of behaviour cloning / AGIL: Alien 1081.5 / 2296.4, Asterix 411.5 / 592.4, Bank
  Heist 129.3 / 256.1, Berzerk 398.0 / 476.6, Breakout 1.3 / 16.1, Centipede 6169.2 / 9655.7, Demon
  Attack 2290.4 / 4465.5, Enduro 417.9 / 394.8, Freeway 30.1 / 30.2, Frostbite 2126.6 / 3233.4, Hero
  17134.7 / 17171.9, Montezuma's Revenge 970.2 / 1979.7, Ms. Pacman 1167.5 / 1475.8, Name This Game
  5396.6 / 8557.0, Phoenix 4255.3 / 6483.3, River Raid 2639.6 / 4106.4, Road Runner 28311.2 /
  42539.4, Seaquest 205.6 / 841.0, Space Invaders 247.1 / 248.2, Venture 286.0 / 400.0
  [A1, A2, A3, A5, A6] (Table 3, p. 13).
- C10: Action accuracy and game score need not move together: about 1% more accuracy on Breakout goes
  with a 1138% higher score, while 9% more on Space Invaders goes with a minor 0.45% gain (Table 2's
  accuracy differences are +0.009 and +0.085) [A1, A2, A3, A5, A6] (p. 7, Table 2, p. 11).
- C11: Adding dropout to the policy network improves human action prediction accuracy but hurts game
  performance [A1, A2, A3, A5, A6] (p. 7).
- C12: A large gap remains between the imitation agents and the human scores, partly from behaviour
  cloning's covariate shift [A1, A2, A3, A5, A6] (p. 7).
- C13: Human 15-minute-trial average / best / 2-hour scores: Alien 27,923 / 34,980 / 107,140,
  Asterix 110,133.3 / 135,000 / 1,000,000, Bank Heist 5,631.3 / 6,503 / 66,531, Berzerk 6,799 /
  7,950 / 55,220, Breakout 439.7 / 554 / 864, Centipede 45,064 / 55,932 / 415,160, Demon Attack
  7,097.3 / 10,460 / 107,045, Enduro 336.4 / 392 / 4,886, Freeway 31.1 / 33 / 33, Frostbite 31,731.5 /
  50,630 / 453,880, Hero 59,999.8 / 77,185 / 541,640, Montezuma's Revenge 38,715 / 46,000 / 270,400,
  Ms. Pacman 28,031 / 36,061 / 93,721, Name This Game 7,661.5 / 8,870 / 21,850, Phoenix 30,800.5 /
  40,780 / 485,660, River Raid 20,048 / 22,590 / 59,420, Road Runner 78,655 / 99,400 / 99,400,
  Seaquest 52,774 / 64,710 / 585,570, Space Invaders 3,527 / 5,130 / 49,340, Venture 8,335 / 11,800 /
  28,600 [A1, A2, A3] (Table 1, p. 5).
- C14: Letting players take their time gives a stronger human baseline for RL agents than earlier
  60 Hz human play; the authors say humans keep an edge in games needing multitasking and attention,
  and on hard games such as Montezuma's Revenge remain far above AI [A1, A2, A3, A7] (p. 4).

## Implementation notes

- The dataset is at https://zenodo.org/record/2603190, with tools for optical flow, Itti-Koch
  features and a video player (source: footnote 1, p. 2, p. 8). Licence: not stated in the paper.
- Per-game data volume is not given; an even split would be about 5.9 hours and 397,000
  action labels per game (source: reader's division of p. 3's totals).
- Actions are labelled every emulator frame, not every 4th as in action-repeat agents, so counts are
  not comparable with transition counts of 4-frame-skip datasets (source: assumption, from p. 3's
  pause at every frame).
- 7,937,159 actions over 117.07 hours is about 18.8 actions per second of recorded time; at one action
  per emulator frame that is about 36.7 hours of game play at 60 Hz, so the 117 hours include the
  players' paused decision time (source: assumption, from p. 3's totals).
- Gaze networks use 80/20 splits; the imitation networks' split is presumably the same
  (source: assumption).
- Unweighted means over the 20 games of Table 2: action accuracy 0.395 majority class, 0.589 behaviour
  cloning, 0.661 AGIL; random guessing 0.056 (source: Table 2, p. 11, reader's means).

## Limitations / open questions

- Better use of memory, motion or semantic inputs for gaze prediction, weighting states by decision
  time or reward, and learning from the options that key holding produces are named as future work
  (p. 6, p. 8).
- The human data was recorded in a paused mode, and the authors say it should not be submitted to
  gaming communities for competition (Table 1, p. 5).
- Reader's finding: the Hester-IL column of Table 3 gives Phoenix 3745.3 and Name This Game no value,
  but Hester et al. did not run Phoenix, and 3745.3 is their imitation score for Name This Game
  ([[hester2018demonstrations]], Table 2); Fig. 8 repeats it (Table 3, p. 13, Fig. 8, p. 8).
- Reader's reading of Table 3: on Breakout the cloning score, 1.3, is below Hester-IL's 3.5, so C7
  does not hold on every compared game. The comparison also changes the evaluation protocol and
  network along with the data, and nothing isolates scale or quality (Table 3, p. 13).
- Reader's reading of Table 1: the ordinary 15-minute best score is below Hester et al.'s best human
  score on 7 of the 14 games both report (Bank Heist, Enduro, Hero, Ms. Pacman, Name This Game, River
  Raid, Seaquest); only the 2-hour scores are above them on all 14 (Table 1, p. 5).
- Reader's check: the 20 printed percentage gains average 115.38, not 115.26; Breakout's +1138.46%
  carries much of it (mean 61.5 without Breakout, median 52.2) (Table 3, p. 13).
- Score standard deviations over episodes are large, often over half the mean, and one training run
  per game is implied (reader's inference, Table 3, p. 13).
- On Frostbite behaviour cloning's accuracy (0.520) equals the majority-class baseline (Table 2,
  p. 11).
- No RL or pretraining-plus-RL result on this data (p. 7 proposes it).
- Open question: how many of the 7.9 million actions are no-ops or held keys? Majority-class accuracy
  is 0.8 on Breakout (Table 2, p. 11).

## Related

- uses [[hester2018demonstrations]]: its human best scores and imitation scores are compared in
  Tables 1 and 3 (Hester-IL on Phoenix is misattributed, see Limitations).
- related [[ross2011reduction]]: cites behaviour cloning's covariate shift as part of the gap to humans.
- related [[mnih2015human]]: the professional human tester's scores in Table 1 are much lower.
- related [[wang2016dueling]]: its human average scores are another Table 1 baseline.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

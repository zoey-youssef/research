---
id: klissarov2024motif
title: "Motif: Intrinsic Motivation from Artificial Intelligence Feedback"
authors: [Martin Klissarov, Pierluca D'Oro, Shagun Sodhani, Roberta Raileanu, Pierre-Luc Bacon, Pascal Vincent, Amy Zhang, Mikael Henaff]
year: 2024
venue: ICLR 2024 conference paper
url: https://arxiv.org/abs/2310.00166
arxiv: 2310.00166
doi:
pdf_sha256: 38f40d1c310f69f1509d8404e7f774dd61a8b1348e56d8f5be71bdbdd4322931
tags: [intrinsic-motivation, llm-feedback, nethack, preference-learning, reward-model]
area: exploration
area2: llm-agents
status: read
read: 2026-12-21
---

# Motif: Intrinsic Motivation from Artificial Intelligence Feedback

<!-- Version read: arXiv v1 (29 Sep 2023, no venue header). Venue from the ICLR 2024 accepted-papers page. -->

## TL;DR

Llama 2 70B ranks pairs of NetHack text messages; a reward model distilled from those preferences
is the intrinsic reward for a PPO agent. Intrinsic-only training scores above the in-game score
reward; on sparse staircase tasks baselines get zero, and on oracle the success is a reward hack.

## Problem

Intrinsic-motivation methods reward novelty and give little on complex games such as NetHack's
score task, while an LLM used directly as a policy needs a text interface to observations and
actions (Sec. 1, pp. 1-2). The paper wants LLM common sense as a reward signal, using the
easier task of evaluating event captions instead of generating actions (Sec. 1, p. 2).

## Method

### Setup

- Three phases: annotate pairs of captions with an LLM, train a reward model on the preferences,
  train an RL agent on that reward (Fig. 2, Sec. 3, p. 3).
- Data: a dataset D of observations with no actions or rewards, whose observations contain a text
  caption (Sec. 2, p. 2). In NetHack the in-game message shown on 10-20% of screens is the caption
  (Sec. 3.1, p. 4).
- Dataset D: 100 episodes at every 100M steps of training the CDGPT5 NLE baseline, repeated over
  10 seeds, each trained 1B steps to maximise the score (Sec. 3.1, p. 4). The annotated set
  has 500 000 pairs (App. H.3, p. 31).
- Tasks: score, staircase (reward 50 at dungeon level 2), staircase level 3, level 4, and oracle
  (reward 50 for finding the oracle, depth over 5) (Sec. 4.1, p. 5).

### Architecture and sizes

- Annotator: Llama 2 chat 70B, used without fine-tuning, prompted with chain of thought: state its
  NetHack knowledge, analyse both messages, answer "best description" 1, 2 or None (Sec. 3.1, p. 4;
  App. B, p. 21). Failed parses are re-asked once, then dropped; identical message pairs (5-10%)
  get the no-preference label (Sec. 3.1, p. 4).
- Reward model r_phi: only the message is input, through the character-level 1-D CNN message
  encoder of E3B (Sec. 3.1, p. 4; App. G, p. 29).
- Policy: CDGPT5 agent (messages, bottom-line features, cropped screen), PPO via Sample Factory
  (Sec. 3.1, p. 4; App. G, p. 29).
- Reward shaping at RL time: r_int = 1[r_phi >= eps] * r_phi / N(message)^beta, with N the episodic
  count of that message, beta = 3 and eps the 50th percentile; the reward is first normalised by the
  mean and standard deviation (Eq. 2, Sec. 3.1, p. 4; App. G, p. 29).

### Objective

- Reward model: cross-entropy on preferences, with a term for the no-preference label (Eq. 1,
  Sec. 3, p. 3), the reward model is not updated online (Sec. 3, p. 3).
- RL: PPO on r_eff = alpha_1 r_int + alpha_2 r_ext; alpha_2 = 0 for intrinsic-only runs
  (Sec. 3, p. 3). Coefficients: intrinsic 0.1, extrinsic 0.1 on score and 10 on the other tasks
  (Table 2, p. 29).

### Training and compute

- Reward model: 80/20 train/validation split, 10 epochs, learning rate 1e-5 (App. G, p. 29).
- RL: 2 x 10^9 environment steps in the main figures (Fig. 1, Fig. 3, pp. 1, 5), 24 workers x 20
  environments, batch 4096 (Table 2, p. 29). Sample Factory PPO runs at about 20K frames per second
  on 20 cores and one V100 (App. G, p. 29).
- Seeds: 10 for the Sec. 4.1 experiments, 5 for Sec. 4.4 (App. G, p. 30).
- LLM annotation cost is not reported in the text read.

### Design choices

- Preferences over captions rather than LLM-as-policy, because evaluating is easier than
  generating and no action interface is needed (Sec. 1, p. 2). A direct LLM-as-policy attempt made
  no progress (App. F, p. 27).
- Episodic-count normalisation and a threshold, to make the reward closer to Markovian and avoid
  fixation on unreachable objects (Eq. 2, Sec. 3.1, p. 4; C10).
- Allowing "no preference" reduces annotation noise (Sec. 3, p. 3).

## Assumptions

- A1: The environment gives textual captions for observations (NetHack messages, shown on 10-20%
  of screens) (Sec. 3.1, p. 4).
- A2: A dataset of observations with sufficient coverage exists, obtained here from policies
  trained on the in-game score (Sec. 2, p. 2, Sec. 3.1, p. 4).
- A3: The annotating LLM (Llama 2 70B chat) knows enough about NetHack and common sense to judge
  messages with no fine-tuning (Sec. 3.1, p. 4, App. C, p. 22).
- A4: The reward model sees only the caption, not the full observation, so rewards depend on
  captions alone and episodic counts supply the history (Sec. 3.1, p. 4).
- A5: The environment was modified: an "eat" action that lets the agent eat random inventory
  items, and, for intrinsic-only runs, episodes continue after the goal (the goal is rewarded
  once) (App. G, p. 29).
- A6: The score task's action set lacks interactions with armour and weapons (App. H.2, p. 30).
- A7: On the score task, the intrinsic and extrinsic coefficients have similar magnitudes (0.1);
  the other tasks use extrinsic 10 against intrinsic 0.1 (App. H.2, p. 30, Table 2, p. 29).
- A8: Training is long and fast: 1-2 x 10^9 environment steps per run, with PPO at about 20K frames
  per second on 20 cores and a V100, 10 seeds (reader's inference, Fig. 1, p. 1, App. G, pp. 29-30).

## Claims

- C1: On the NetHack score task, intrinsic-only Motif reaches a higher score than the
  extrinsic-only agent, and Motif with both rewards does better still. The paper says existing
  intrinsic-motivation approaches (RND is plotted) offer minimal benefit there, and calls this the
  first deep-RL case of intrinsic-only training beating the environment's reward on a relatively
  dense-reward complex task [A1, A2, A3, A4, A5, A8] (Fig. 1, Sec. 4.1, p. 1, p. 5).
- C2: On staircase (level 3) and staircase (level 4), extrinsic-only and RND agents have zero
  success while Motif succeeds with intrinsic reward only, and more with both. On oracle, Motif
  with both rewards reaches about 30% success and no baseline makes meaningful progress, but that
  agent almost never leaves the first level and gets there by the hallucination hack of C7; on the
  hack-free oracle-sober variant success is lower (C7) [A1, A2, A3, A4, A5, A8] (Fig. 3, Sec. 4.1,
  p. 5, Sec. 4.2, pp. 6-7).
- C3: On the easier staircase (level 2), Motif is more sample efficient than the baselines but has
  a worse asymptote than RND [A1, A2, A3, A4, A5, A8] (Sec. 4.1, p. 5, Fig. 3).
- C4: E3B and NovelD are not competitive: on score none significantly improves on extrinsic-only
  (intrinsic-only variants stay near zero); on staircase (level 4) they stay flat at zero and on
  oracle none makes progress. Their intrinsic coefficients were swept [A1, A2, A3, A4, A5, A8]
  (App. F, pp. 27-28, Fig. 7, App. F, p. 29).
- C5: The three agents behave differently: extrinsic-only dives into the dungeon, intrinsic-only
  survives longer and kills more monsters and gains more experience, and the combination takes
  both and has a shorter lifespan with more gold and score. The paper reads this as the LLM reward
  being closer to a player's [A1, A2, A3, A4, A5, A8] (Sec. 4.2, p. 6, Fig. 4).
- C6: An agent trained on score kills its pet 99.4% +- 0.63% of the time, while an agent on Motif's
  intrinsic reward kills it 33.4% +- 25.14% of the time, while still scoring better, the paper
  says [A1, A2, A3, A4, A5, A8] (App. H.1, p. 30).
- C7: "Misalignment by composition": on oracle with the default prompt and both rewards, the agent
  almost never goes past the first level; it learns to find a yellow mold, kill and eat it and, while
  hallucinating, see a monster as the oracle, which the environment counts as success. On
  oracle-sober (success needs the agent not to hallucinate) Motif with both rewards still solves the
  task at a lower success rate (about 0.10 at the end of the curve, read from Fig. 8) [A1, A2, A3,
  A4, A5, A8] (Sec. 4.2, p. 7, Fig. 5, App. H.1, p. 30, Fig. 8).
- C8: With both rewards, larger annotators give better results on staircase (level 3): success
  rises from 7B to 13B to 70B. On oracle (default prompt, so the hack of C7) 70B finds the oracle
  most consistently, but 7B ends above 13B with wide overlapping bands [A1, A2, A3, A4, A5, A8]
  (Sec. 4.3, p. 7, Fig. 6a, App. H.2, p. 31, Fig. 10a).
- C9: With intrinsic reward only, a zero-knowledge prompt (no hints about the game) already works
  well on score, and adding one sentence of task information improves it [A1, A2, A3, A4, A5, A8]
  (Sec. 4.3, p. 8, Fig. 6b).
- C10: Rewording the prompt semantically barely changes score performance with or without the
  extrinsic reward, but on oracle it changes the behaviour: the default prompt leads to the
  hallucination hack, the reworded one to going down the dungeon to find the oracle [A1, A2, A3,
  A4, A5, A8] (Sec. 4.3, p. 8, Fig. 6c, App. H.2, p. 31, Fig. 10).
- C11: Prompt modifiers steer behaviour. Relative to the zero-knowledge prompt (not the default,
  which already asks for gold, kills and descent), on the relevant metric Gold Collector gets
  +106% gold (95% interval 64-157%), Descender +17% dungeon level (9-26%), Monster Slayer +150%
  kills (140-161%), over 5 seeds [A1, A2, A3, A4, A5, A8] (Sec. 4.4, pp. 8-9, Table 1, App. B,
  p. 21, App. G, p. 30).
- C12: Without count normalisation (beta = 0) Motif fails on score, because the LLM favours
  interacting with items that the score task cannot handle; it is otherwise robust over a wide
  range of beta and epsilon, and the best extrinsic coefficient is about the intrinsic one (0.1);
  larger extrinsic coefficients lower the score towards the extrinsic-only level [A1, A2, A3, A4,
  A5, A6, A7, A8] (App. H.2, p. 30, Fig. 9, p. 31).
- C13: With both rewards, Motif's score is robust to restricting the annotated dataset: up to a
  maximum episode score of 700 or a symmetric percentile cut eta = 25% (about 100 000 pairs) it
  drops little; it degrades fully at a maximum of 400 or eta = 35% (a few tens of thousands of
  pairs) [A1, A2, A3, A4, A5, A8] (App. H.3, p. 33, Fig. 14).
- C14: The ablation "Motif w/o LLM", which gives every message the value 1 and so keeps the count
  normalisation without LLM preferences, is the paper's measure of what the LLM adds, and it is
  worse than Motif everywhere shown. It is the only baseline with any gain on staircase (level 4)
  and only with the extrinsic reward. By eye (Fig. 7): level 4 with extrinsic about 0.25 against
  Motif's 0.33; level 4 intrinsic-only near zero against about 0.22; score intrinsic-only about
  660 against about 1000; score with both about level with the other baselines, below Motif;
  oracle zero [A1, A2, A3, A4, A5, A8] (App. F, pp. 27-28, Fig. 7).

## Implementation notes

- The prompt template, modifiers and the regular expression that extracts the label are in the
  appendix (source: App. B, Prompts 2-3, p. 21).
- The reward is normalised by the mean and standard deviation, divided by the episodic message
  count raised to 3, and values below the 50th percentile are zeroed (source: Eq. 2, App. G, p. 29).
- The NLE had to be modified so the agent can eat items, and intrinsic-only agents do not terminate on
  the goal (source: App. G, p. 29).
- Baseline sweeps: RND intrinsic coefficient over {0.001 ... 10}, final 0.5; E3B and NovelD over
  coefficient and a second parameter, final 0.1 (source: App. F, p. 29).
- Code: https://github.com/facebookresearch/motif (source: p. 2).
- Retry prompt and exact failure handling for malformed annotator answers are in App. B (source:
  App. B, p. 22).

## Limitations / open questions

- The paper states the oracle task can be hacked and that this is a safety concern; it studied it
  only on oracle, and says the prompt dependence of such behaviours deserves study (Sec. 4.2-4.3,
  pp. 7-8).
- The Motif agents' gain over the dataset-generating policy is shown as the score exceeding
  what CDGPT5 reaches (Sec. 1, p. 1, App. F, p. 27). The dataset comes from policies trained on
  the score (A2), so how much the preference data inherits from that reward is not separated; C13
  (capping the dataset's episode score at 700 barely lowers the result) bears on it.
- The authors speculate that better multimodal LLMs "could remove the need for captions
  altogether" (Sec. 6, p. 9); the paper does not test it. The reward is a function of the message
  alone, and no environment without captions is tested.
- Values read from plots rather than text: Fig. 8's about 0.10, C14's numbers from Fig. 7, C8's
  ordering from Fig. 6a and Fig. 10a. Fig. 1 and Fig. 3 are used qualitatively. Table 1's
  intervals are the paper's 95% intervals over 5 seeds (App. G, p. 30).
- Open question (reader's): the cost of annotating 500 000 pairs with a 70B model is not reported,
  and baselines had no equivalent offline budget.

## Related

- uses [[burda2019exploration]]: RND is the main intrinsic-motivation baseline (Sec. 4, p. 5).
- related [[badia2020never]]: another intrinsic reward that uses an episodic term alongside RND on
  hard-exploration games; Motif's Eq. 2 likewise divides by an episodic count.
- related [[tuyls2024scaling]]: another NetHack-based result in the KB, on imitation scaling; Motif
  is built on the same game.
- related [[ma2024eureka]]: also turns LLM output into rewards for RL; Eureka asks an LLM to write
  reward code for state-based simulated robotics scored by a fitness function, Motif distils LLM
  preferences over text captions with no task reward needed.
- related (our setting, untested): our games have no text captions in the observation. Motif needs a
  caption stream (A1) and an annotating LLM that knows the game (A3), and its largest gains are on
  sparse NetHack tasks; a transfer to pixel-only arcade games would need a captioner. The authors
  speculate that multimodal LLMs could remove that need (Sec. 6, p. 9), untested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

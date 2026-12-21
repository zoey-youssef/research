---
id: rafailov2023direct
title: "Direct Preference Optimization: Your Language Model is Secretly a Reward Model"
authors: [Rafael Rafailov, Archit Sharma, Eric Mitchell, Stefano Ermon, Christopher D. Manning, Chelsea Finn]
year: 2023
venue: NeurIPS 2023
url: https://arxiv.org/abs/2305.18290
arxiv: 2305.18290
doi:
pdf_sha256: 92cb3a2b71362acda98a789b03d88688fd33cf5fcf13f81d2b1de30ee7d3b67a
tags: [reward-learning, human-preferences, bradley-terry, direct-alignment, offline, rlhf]
area: rl-algorithms
area2:
status: read
read: 2026-12-21
---

# Direct Preference Optimization: Your Language Model is Secretly a Reward Model

<!-- Read from arXiv v3 (29 Jul 2024, 27 pages incl. appendix). -->

## TL;DR

DPO trains a language model directly on preference pairs against a frozen reference model with one
loss, no RL. It beats PPO on sentiment (scored by the classifier that made the labels) and summaries (GPT-4
judge); dialogue is mixed; on new-domain news it beats PPO but both mostly lose to the reference.

## Problem

RLHF fits a reward model to human preference pairs and then runs RL against it under a KL penalty to a
reference model: several models, sampling in the training loop, and often unstable (Sec. 1, pp. 1-2,
Sec. 3, pp. 3-4). The paper wants the same objective optimised with a supervised loss.

## Method

### Setup

- Data: a fixed set of triples (prompt x, preferred completion y_w, dispreferred y_l). Completion pairs are
  sampled from a reference model, normally the supervised fine-tuned (SFT) model, and labelled by
  preference (Sec. 4, p. 5).
- If no SFT model exists, the reference is fitted by maximum likelihood to the preferred completions, to
  reduce the shift from the unknown sampling distribution (Sec. 4, p. 5).
- Preferences are assumed to come from a latent reward through the Bradley-Terry model (Eq. 1, p. 3); a
  Plackett-Luce form covers rankings of more than two (App. A.3, pp. 16-17).

### Architecture and sizes

- The policy is the language model itself, initialised from the reference; no extra head or value network
  (Sec. 4, pp. 4-5). Sentiment: GPT-2-large. Summarization: a GPT-J SFT model. Dialogue: Pythia-2.8B
  fine-tuned on preferred completions. Models up to 6B parameters (Sec. 1, p. 2, Sec. 6.2, p. 9,
  App. C.1, p. 20).

### Objective

- RLHF objective: max E[r(x,y)] − β KL(π ‖ π_ref) (Eq. 3, p. 3), whose optimum is
  π*(y|x) ∝ π_ref(y|x) exp(r(x,y)/β) (Eq. 4, p. 4).
- DPO loss: −E log σ(β log π(y_w|x)/π_ref(y_w|x) − β log π(y_l|x)/π_ref(y_l|x)) (Eq. 7, p. 4), with
  implicit reward r̂ = β log π/π_ref.

### Training and compute

- β = 0.1 (0.5 for summarization), batch 64, RMSprop, learning rate 1e-6 with linear warmup over 150 steps
  (App. B, p. 20).
- Sentiment data: 25,000 IMDb prefixes, 4 completions each, 6 pairs per prefix (App. C.1, p. 20). Dialogue
  uses the Anthropic HH set of 170k dialogues (Sec. 6, p. 7). Hardware and wall-clock time: not stated.

### Design choices

- Reparameterise the reward as β log π/π_ref, so the partition function cancels in Bradley-Terry and the
  policy is optimised directly (C2, C3).
- Per-pair weighting by how wrong the implicit reward is: it comes out of the gradient, and dropping it
  (unlikelihood training) is associated with degenerate output (C4).
- β is the only setting the paper varies per task, and it says it did not meaningfully tune it (Sec. 6.2,
  p. 9).

## Assumptions

- A1: Preferences follow the Bradley-Terry (or Plackett-Luce) model of a latent reward over (prompt,
  completion) (Sec. 3, Eq. 1, p. 3, App. A.3, p. 16).
- A2: The problem is a single step: a prompt, then a whole completion scored as one choice; the prompt
  distribution does not depend on the policy and the two completions compared share the prompt
  (reader's inference, Sec. 3, Eq. 3, p. 3).
- A3: The reference model gives positive probability to every completion and β > 0 (App. A.6, p. 18).
- A4: The closed-form optimum is over a general non-parametric policy class (App. A.1, p. 15).
- A5: Preference pairs are sampled from the reference model, or one close to it (Sec. 4, p. 5).
- A6: The policy and reference are pretrained language models of up to 6B parameters (Sec. 1, p. 2).
- A7: Win rates are judged by GPT-4 (gpt-4-0314) as a stand-in for people, with the order of the pair
  randomised (Sec. 6, p. 7, App. C.2, p. 20).
- A8: In the sentiment task both the preference labels and the evaluated reward come from one sentiment
  classifier, so the true reward is known and noise-free (Sec. 6, p. 7, App. C.1, p. 20).

## Claims

- C1: The optimum of reward maximisation with a KL penalty of weight β to a reference policy is
  π*(y|x) = π_ref(y|x) exp(r(x,y)/β) / Z(x) [A2, A3, A4] (Eq. 4, p. 4, App. A.1, p. 15).
- C2: Substituting r = β log π/π_ref into Bradley-Terry cancels Z(x), giving a binary cross-entropy loss on
  the policy that fits the preference data by maximum likelihood with no explicit reward model and no RL;
  its optimum is the RLHF-optimal policy for the implicit reward [A1, A2, A3, A4] (Sec. 4, Eq. 6, Eq. 7, p. 4,
  Sec. 5.1, p. 5).
- C3: Every equivalence class of rewards consistent with Plackett-Luce (rewards differing by a function of
  x only) can be written as β log π/π_ref, with a unique representative in each class, so the
  reparameterisation loses no generality [A1, A2, A3, A4] (Thm. 1, p. 6, Prop. 1, p. 18).
- C4: The gradient raises the likelihood of y_w and lowers that of y_l, weighted by how much higher the
  implicit reward rates y_l; a naive version without that weight can make the model degenerate (the table
  cited shows unlikelihood training repeating one word) [A1, A2] (Sec. 4, p. 5, Table 3, p. 22).
- C5: The DPO reward needs no baseline or value function: the normalisation term that PPO-style RLHF
  leaves to a learned value function or a one-sample human-completion baseline, at the risk of
  high-variance policy gradients, is built into the reparameterisation (an argument, not an experiment)
  [A1, A2, A3] (Sec. 5.2, p. 6).
- C6: On controlled sentiment generation DPO reaches the highest reward at every KL from the reference, a
  better reward-KL frontier than PPO even when PPO is given the ground-truth reward (22 runs across
  methods and settings) [A2, A5, A6, A8] (Sec. 6.1, pp. 8-9, Fig. 2, p. 7).
- C7: On Reddit TL;DR summarization DPO's win rate against reference summaries is about 61% at
  temperature 0, against PPO's 57% at its best temperature (0), and its maximum is above best-of-N's.
  DPO holds up better than PPO as temperature rises, but at temperature 1.0 it falls to about 0.39, below
  best-of-128's about 0.47, and PPO to about 0.07 (values past temperature 0 read by eye) [A2, A5, A6, A7]
  (Sec. 6.2, p. 9, Fig. 2, p. 7).
- C8: On one-turn Anthropic HH dialogue DPO is the only computationally efficient method tested that beats
  the dataset's preferred responses, and is similar to or better than best-of-128 at each method's best
  temperature; at temperature 0.25 it is below 50% (about 0.37 against best-of-128's 0.54, read by eye). No
  working PPO baseline was obtained; best-of-128 stands in for it [A2, A6, A7] (Sec. 6.2, p. 9, Fig. 3, p. 8).
- C9: On CNN/DailyMail news, a shift from the Reddit training posts, DPO beats PPO (win rate 0.36 against
  0.26 at temperature 0, 0.31 against 0.23 at 0.25), though both lose to the reference summaries most of
  the time; DPO does not use the unlabeled Reddit prompts PPO trains on. The authors call this initial
  evidence [A2, A6, A7] (Sec. 6.3, p. 9, Table 1, p. 9).
- C10: On TL;DR, GPT-4 agrees with people about as often as people agree with each other (GPT-4 concise
  prompt against human: 67, 79, 85 percent for the DPO, SFT and PPO-temperature-1.0 comparisons; human
  against human: 65 and 87 for the DPO and PPO-1.0 ones, none for SFT); people preferred DPO (temp. 0.25)
  over PPO (temp. 0) 58% of the time, GPT-4 54% with the concise prompt but 47% with the simple one, that
  is, preferring PPO [A6, A7] (Sec. 6.4, p. 10, Table 2, p. 10).
- C11: DPO is stated to be stable and computationally light: it needs no sampling from the model during
  fine-tuning and no significant hyperparameter tuning. No time or memory measurements are reported
  [A6] (Abstract, p. 1, Sec. 7, p. 10).

## Implementation notes

- Loss: with per-completion summed log-probabilities under policy and reference,
  −logsigmoid(β · ((π_w − π_l) − (ref_w − ref_l))); the reference is frozen, and β(π − ref) is logged as the
  implicit reward (source: App. B, p. 20).
- Initialise the policy from the reference; with no SFT model, first fit the reference to the preferred
  completions (source: Sec. 4, p. 5).

## Limitations / open questions

- The paper leaves open whether reward over-optimisation appears in DPO, asking whether the slight fall
  late in training on the dialogue curve is an instance, and how DPO generalises out of distribution
  compared with an explicit reward model (Sec. 7, p. 10, Fig. 3, p. 8).
- Evaluation is largely by GPT-4, whose win rates depend on the prompt: it favours longer, more repetitive
  summaries than people do under the simple prompt (Sec. 6.4, Sec. 7, p. 10). The human study covers TL;DR
  only.
- One judged example shows GPT-4 preferring a wrong dataset answer over a verbose DPO response whose sum
  was right, and another shows DPO inventing facts in a long answer (Table 9, Table 10, p. 26).
- Figure 3's caption says DPO is the only method that improves over the chosen responses, but best-of-128 in
  the same figure is also above 50%; the text says "only computationally efficient" (Sec. 6.2, p. 9,
  Fig. 3, p. 8).
- The text says SFT for sentiment was run until convergence, the appendix says for 1 epoch on a subset
  (Sec. 6, p. 7, App. C.1, p. 20).
- The appendix gradient derivation writes the loss with y_w and y_l swapped (Eq. 21) and weights by
  σ of the winner minus the loser, the reverse of the main text's loser-minus-winner; the main text's is
  the one that matches Eq. 7 (App. A.4, p. 17, Sec. 4, p. 5).
- Open question (reader's): C6 has a noise-free classifier for both labels and score (A8), so it says nothing
  about wrong or biased labels.

## Related

- related [[christiano2017deep]]: the same Bradley-Terry comparison data, but fitted to an explicit reward
  model that an RL agent then maximises online; DPO folds reward and policy into one offline loss.
- related [[brown2019extrapolating]]: also learns from fixed rankings offline with a Bradley-Terry loss, but
  fits a reward and then runs RL, and needs no reference policy.
- related [[gao2023scaling]]: measures over-optimisation of an explicit reward model by best-of-n and PPO;
  DPO leaves open whether its implicit reward does the same.
- related [[skalse2022defining]]: a learned implicit reward is still a proxy for the labeller's preference,
  so its optimum can be hackable in that sense (reader's inference).
- related [[klissarov2024motif]]: preference pairs labelled by an LLM, fitted to an explicit reward model and
  used in online RL; a labeller that is neither a person nor a score.
- related [[baker2022video]]: keeps RL finetuning close to a policy behaviour-cloned from recordings with a KL
  loss (its C11), the same kind of reference-policy anchor DPO's β term is.
- related (our setting): untested, reader's view. Preferences could come from the user's own recordings
  (her ratings of pairs) or be ranked automatically by a progress measure, as brown2019extrapolating ranks
  by score; the reference would be a policy behaviour-cloned from her recordings. The loss needs only stored
  pairs, so it can train offline, but it compares two completions of the same prompt (A2): two gameplay
  clips from different starting states are not such a pair, so it needs restarts from one saved state, or a
  sequential version such as CPL. On a one-credit run, what a choice leads to may lie far beyond a clip.
  Having no reward model leaves two separate risks: (a) flaws in the ranking or labels are learned (reader's
  inference; this paper does not test it); (b) the policy drifts to behaviour the pairs do not cover, which
  needs no flaw in the ranking (not studied here; see the over-optimisation and CPL notes,
  rafailov2024scaling and hejna2024contrastive). β and the stopping point are the controls. Not tested.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

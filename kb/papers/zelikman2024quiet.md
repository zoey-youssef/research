---
id: zelikman2024quiet
title: "Quiet-STaR: Language Models Can Teach Themselves to Think Before Speaking"
authors: [Eric Zelikman, Georges Harik, Yijia Shao, Varuna Jayasiri, Nick Haber, Noah D. Goodman]
year: 2024
venue: COLM 2024
url: https://arxiv.org/abs/2403.09629
arxiv: 2403.09629
doi:
pdf_sha256: 3dd74be14ad29e5dbec1c454d1ac57d54219f57745510fb89d627602536bdae8
tags: [thought-tokens, chain-of-thought, reinforce, self-taught-reasoning, meta-tokens, language-model, test-time-compute]
area: memory
area2:
status: read
read: 2026-12-05
---

# Quiet-STaR: Language Models Can Teach Themselves to Think Before Speaking

## TL;DR

Mistral 7B learns by REINFORCE to sample a short text "thought" after every token of web text to
predict what follows. Zero-shot, GSM8K rises 5.9% to 10.9% and CommonsenseQA 36.3% to 47.2%; longer
training-time thoughts help more, at a large compute overhead.

## Problem

STaR learns rationales only on curated question-answering data. Reasoning is implicit in ordinary
text, so the model could learn to think from language modelling itself. Obstacles: the cost of
generating thoughts at every position, no initial ability to use them, and rewards beyond the next
token (Sec. 1, pp. 1-2).

## Method

- Think: after each token of a sequence, sample r thoughts of t tokens between learned
  start/end-of-thought tokens, for all positions in parallel with one forward call per thought token,
  using an attention mask where a thought token sees its prefix text and its own thought only
  (Sec. 4.2, pp. 5-6, Fig. 3).
- Talk: a mixing head (3-layer ReLU MLP on the concatenated hidden states with and without thought)
  outputs a scalar that interpolates the two next-token logit sets (Sec. 4.3, p. 6, App. A, p. 16).
- Learn: loss on the n_true following tokens, which are teacher-forced after the thought (non-myopic).
  Reward = log-likelihood of those tokens under a rationale's mixed prediction minus the log of the
  average across that position's rationales; REINFORCE on the thought tokens, keeping only positive
  rewards; plus the ordinary NLL (Sec. 4.4, pp. 6-7, Alg. 1, p. 4).
- Thoughts are sampled discrete tokens in the model's vocabulary; no hidden state is fed back
  unsampled (reader's summary of Alg. 1). Gradients reach thought generation only through the
  REINFORCE term, not by backpropagating through the sampled tokens (reader's inference).
- Start/end token embeddings are initialised to that of the em dash and get a larger gradient weight
  (Sec. 4.4.1, p. 6).

## Assumptions

- A1: continued training of a pretrained 7B model (Mistral 7B base) (Sec. 5, p. 8)
- A2: training text in which some tokens benefit from reasoning, mostly OpenWebMath (Sec. 5, p. 8)
- A3: a discrete-token model that can already produce language, so that sampled thoughts are partly
  meaningful (reader's inference, Sec. 5.4, p. 9)
- A4: downstream evaluation is zero-shot and direct, without task finetuning, scoring the answer
  tokens' probability (App. A, p. 16)
- A5: the hyperparameters of App. A, including greedy thoughts at evaluation and a 256-token training
  span, on eight 80 GB H100s (App. A, p. 16)
- A6: compute for many thought forward passes per text token is affordable (Sec. 6, p. 10)

## Claims

- C1: After continued training on OpenWebMath, zero-shot direct GSM8K accuracy goes from 5.9% (base) to
  10.9% and CommonsenseQA from 36.3% to 47.2%, with no finetuning on either task. These are the
  (24 thought, 12 ahead) model at step 100; shorter settings (8,4) to (12,4) end lower, about 8.6-9.9%
  and 41-44% (read from Fig. 2) [A1, A2, A4, A5, A6]
  (Abstract, Sec. 1, Sec. 5.1, Fig. 2, pp. 1-3, p. 8)
- C2: Training on the same data without thoughts gives no such gain: its curve stays near 6% on GSM8K
  and falls to about 34% on CommonsenseQA (read from the figure) [A1, A2, A4, A5] (Fig. 2, p. 3)
- C3: Across models trained with (thought, ahead) lengths (8,4), (10,4), (12,4), (16,8) and (24,12),
  the paper says accuracy "consistently increases"
  with length; at step 100 CommonsenseQA is strictly ordered, but on GSM8K (16,8) and (24,12) are tied
  at about 10.9% ((24,12) peaks about 11.2% at step 80; read from Fig. 2); the two lengths vary together [A1, A2, A4, A5, A6]
  (Fig. 2, Sec. 5.1, p. 3, p. 8)
- C4: Several curves peak and then deteriorate; the authors expect this is because the downstream tasks
  are not trained on [A1, A2, A4] (Sec. 5.1, p. 8)
- C5: On C4 text (16 thought tokens, 4 ahead) the gains are smaller: GSM8K 5.9% to 8.1%, CommonsenseQA
  36.3% to 42.6% [A1, A4, A5, A6] (Sec. 5.1, p. 8)
- C6: Thoughts barely change average token prediction but help disproportionately on hard (high-loss)
  tokens [A1, A2] (Sec. 5.2, App. G, Fig. 7, p. 9, p. 24)
- C7: Using the 8-thought-token model's silent thoughts inside zero-shot chain-of-thought, majority vote
  over 8 samples on 128 GSM8K test items rises from 40.6% to 47.7% (temperature 0.7) [A1, A2, A5, A6]
  (Sec. 5.3, p. 9, Fig. 5)
- C8: At 12 thought and 4 ahead tokens, rewarding against the average of several thoughts beats a
  with-versus-without-thought reward by about 0.5% (GSM8K) and 3% (CommonsenseQA); more than two
  thoughts adds only 0.1-0.3% [A1, A2, A4, A5] (App. D, pp. 16-17)
- C9: Supervising more than one token ahead helps by 0.3% (GSM8K) and 3.1% (CommonsenseQA); with 12
  thought tokens, more than two ahead did not help further [A1, A2, A4, A5] (App. D, p. 17)
- C10: Without the mixing head, using only the post-thought prediction, the model quickly learned to
  ignore thoughts and showed no downstream generalisation [A1, A3, A5] (App. I, p. 25)
- C11: Separate think and talk heads, and a Gumbel-softmax straight-through estimator, did not work
  (instability, vanishing gradients); early value-function attempts were not promising [A1, A3, A5]
  (App. I, pp. 25-26)
- C12: Thinking is a general way to spend more compute on next-token prediction, at a substantial
  overhead; the implementation cannot decide dynamically when to start or end a thought [A6]
  (Sec. 6, p. 10)
- C13: The paper finds reasoning in language "significantly more helpful" than a single pause token and
  says Quiet-STaR outperforms pause-token finetuning; the comparison uses Goyal et al.'s published
  numbers, whose setup also finetunes on the downstream tasks, unlike this one [A1, A4]
  (Sec. 2.3, Sec. 5.1, p. 5, pp. 8-9)

## Implementation notes

- AdamW, 20 warmup steps, lr 1e-6, weight decay 0.001, batch 8; thought-token embedding gradient
  weight 1e2; "policy weight" 1e6 (meaning not explained) (source: App. A, p. 16)
- Thoughts sampled at temperature 1 in training, REINFORCE loss computed at temperature 3 as
  importance samples, greedy at evaluation (source: App. A, p. 16)
- Parallel sampling memory can be cut by computing only the diagonal thought attention (source:
  App. B, p. 16)
- Training length shown in Fig. 2 is 100 steps (source: Fig. 2, p. 3)
- Code is not linked in the version read (source: reader's check of the PDF, p. 1)

## Limitations / open questions

- Only a pretrained 7B model; training from scratch is untested (Sec. 6, p. 10)
- Large overhead; compute-normalised curves are given in Fig. 6 (Sec. 6, App. C, p. 10, pp. 16-17)
- Absolute zero-shot accuracies stay low on GSM8K (10.9%) (Sec. 5.1, p. 8)
- Faithfulness of the written rationales to the model's computation cannot be known (p. 11)
- The pause-token comparison uses Goyal et al.'s published numbers from a different setup (Sec. 5.1,
  p. 8)
- Open question: no experiment varies thought length at test time for a fixed model, so C3 is a
  training-setting effect, not a test-time compute curve.
- Open question (game policy): sampling t tokens before each action costs at least t sequential
  forward steps; the idea of using a mixing weight to skip thoughts (Sec. 6-7, p. 10) is not implemented.

## Related

- related [[deng2024implicit]]: the opposite direction, removing written reasoning from inference
- related [[mu2023learning]]: learned meta-tokens that control attention and downstream behaviour
- Sibling batch, not on main yet: pause tokens (Goyal et al. 2023), a one-token special case of
  thoughts in this paper's framing (Sec. 5.1)

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: zhang2018personalizing
title: "Personalizing Dialogue Agents: I have a dog, do you have pets too?"
authors: [Saizheng Zhang, Emily Dinan, Jack Urbanek, Arthur Szlam, Douwe Kiela, Jason Weston]
year: 2018
venue: ACL 2018 (arXiv v5 read)
url: https://arxiv.org/abs/1801.07243
arxiv: 1801.07243
doi: 10.18653/v1/P18-1205
pdf_sha256: 91ee43dd228853d7ca63474259f2d51ef75799cc10814e3c79386774aca73fad
tags: [dialogue, persona, dataset, crowdsourcing, memory-networks, retrieval, personalization]
area: llm-agents
area2: memory
status: read
read: 2026-12-05
---

# Personalizing Dialogue Agents: I have a dog, do you have pets too?

## TL;DR

PERSONA-CHAT is 162,064 crowdsourced chit-chat utterances in which each speaker plays a short text
persona and gets to know the partner. Giving models their own persona usually improves next-utterance
prediction, more with original than with reworded personas; human ratings of the gain are mixed.

## Problem

Chit-chat models lack a consistent personality and long-term memory and give non-specific replies;
the authors blame in part the lack of a good public chit-chat dataset (Sec. 1, p. 1).

## Method

Data, collected on Amazon Mechanical Turk (Sec. 3, pp. 3-4):
- Personas: 1,155, each at least 5 profile sentences (workers asked for 5, at most 15 words each,
  no real personal information); 100 set aside for validation and 100 for test (Sec. 3.1, p. 3).
- Revised personas: other workers rewrote each sentence into a related trait the same person might
  have (rephrase, generalisation or specialisation) to cut word overlap; copying a non-stop word
  drew a warning (Sec. 3.2, pp. 3-4).
- Chats: two workers, each given a different random original persona, told to chat naturally, get
  to know each other, and both ask and answer questions. Turn-based, at most 15 words per message,
  at least 6 to 8 turns each (drawn at random). String matching rejected copying persona text;
  bonus for quality (Sec. 3.3, p. 4).
- Size: 162,064 utterances in 10,907 dialogues, of which validation 15,602 in 1,000 and test
  15,024 in 968 (Sec. 3, p. 3). Remainder for training: 131,438 utterances in 8,939 dialogues, and
  955 personas (reader's subtraction).

Tasks and metrics: predict the next utterance from the history, conditioned on no persona, own
("self"), partner's ("their") or both, original or revised. Metrics: perplexity, F1, and hits@1
among the true reply and 19 distractors from other dialogues (Sec. 3.4, p. 5). A second task,
predicting profiles from dialogue, gets a preliminary study (Sec. 5.3, p. 8, App. D, p. 11).

Models (Sec. 4, pp. 5-6):
- IR: finds the most similar training message by tf-idf cosine and returns its response.
- Starspace: learned bag-of-words embeddings, margin ranking loss with negative sampling. IR and
  Starspace append the profile to the query.
- Ranking Profile Memory Network: Starspace plus attention over profile sentences,
  `q+ = q + Σ s_i p_i`, `s_i = softmax(sim(q, p_i))`.
- Key-Value Profile Memory: a second hop over (training dialogue history, next reply) pairs; uses
  the Profile Memory weights, applied only at test time.
- Seq2Seq: LSTM encoder-decoder with GloVe; the persona is prepended to the input.
- Generative Profile Memory: the decoder attends over encoded profile sentences, words weighted by
  inverse term frequency.

Human evaluation: workers chat with a model without knowing it is one, then rate fluency,
engagingness and consistency (1-5) and pick the partner's persona out of two. 100 dialogues each
for the best generative and ranking models with no and self persona; test-pool personas
(Sec. 5.2, p. 8, App. C, p. 11).

## Assumptions

- A1: two-party, text, get-to-know-you chit-chat between speakers who do not know each other
  (Sec. 3.3, p. 4, Sec. 5.2, p. 8)
- A2: personas are artificial, about 5 short sentences, fixed for the dialogue and given as text
  (Sec. 3.1, p. 3)
- A3: dialogues come from crowdworkers under these instructions, with 15-word messages and
  copying of persona text discouraged (Sec. 3.3, p. 4)
- A4: next-utterance quality is measured against 19 random distractors from other dialogues, or by
  perplexity and F1 (Sec. 3.4, p. 5)
- A5: human scores come from crowdworkers chatting live, 100 dialogues per model (Sec. 5.2, p. 8)
- A6: the learned ranking models in Table 3 (and the Table 6 rows quoted with them) are trained on
  revised personas, because Table 6's training-on-revised rows equal Table 3's numbers
  (reader's inference, Table 6, p. 12)

## Claims

- C1: hits@1 with no / original self / revised self persona: IR 0.214/0.410/0.207, Starspace
  0.318/0.491/0.322, ranking Profile Memory 0.318/0.509/0.354, KV Profile Memory
  0.349/0.511/0.351
  [A1, A2, A3, A4, A6] (Table 3, p. 7)
- C2: Generative models, perplexity / hits@1: Seq2Seq no persona 38.08/0.092, original self
  40.53/0.084, revised 40.65/0.082; Profile Memory 38.08/0.092, 34.54/0.125, 38.21/0.108. So only
  Profile Memory gains from its persona; Seq2Seq gets worse on both
  [A1, A2, A3, A4] (Table 3, p. 7)
- C3: Ranking models are far better than generative ones at ranking replies (hits@1 up to 0.511
  against 0.125) [A1, A3, A4, A6] (Sec. 5.1, p. 6, Table 3, p. 7)
- C4: Among rankers Starspace beats IR, and Profile Memory's attention over profiles beats
  Starspace with a self persona (0.509 vs 0.491 original, 0.354 vs 0.322 revised); KV beats
  Profile Memory with no persona (0.349 vs 0.318) and is about equal with one
  [A1, A2, A3, A4, A6] (Sec. 5.1, p. 6, Table 3, p. 7)
- C5: Revised personas are much harder to use; Profile Memory still gains over none (0.354 vs
  0.318) [A1, A2, A3, A4, A6] (Sec. 5.1, p. 7, Table 3, p. 7)
- C6: Training on revised rather than original personas helps on both original and revised test
  personas (self, original/revised: Starspace 0.491/0.322 vs 0.481/0.295; Profile Memory
  0.509/0.354 vs 0.473/0.302) [A1, A2, A3, A4] (Table 6, p. 12, Sec. 5.1, p. 7)
- C7: The partner's persona helps less than one's own. Rankers with "their" persona score below no
  persona (original; rows trained on revised: Starspace 0.271, Profile Memory 0.299, KV 0.291, IR 0.181); generative
  Profile Memory still beats none (0.105 vs 0.092, perplexity 36.42 vs 38.08). Both personas:
  ranking hits@1 below self alone (e.g. Profile Memory trained on revised, 0.467 vs 0.509)
  [A1, A2, A3, A4, A6] (Table 5, Table 6, p. 12, Sec. 5.1, p. 7)
- C8: Human ratings, fluency / engagingness / consistency / persona detection: human 4.31/4.25/
  4.36/0.95; Seq2Seq 3.17/3.18/2.98/0.51; generative Profile Memory (self) 3.08/3.13/3.14/0.72;
  KV Memory 3.81/3.88/3.36/0.59; KV Profile Memory (self) 3.97/3.50/3.44/0.81. Standard
  deviations of the 1-5 scores are 0.92-1.45 for these rows (0.92-1.54 across all of Table 4) [A1, A2, A3, A5] (Table 4, p. 7)
- C9: A persona makes a model identifiable by its partner (detection 0.72 and 0.81 against 0.51
  and 0.59) while keeping fluency and consistency; models with their own persona are rated more
  consistent but not more engaging [A1, A2, A3, A5] (Sec. 5.2, p. 8, Sec. 6, p. 8, Table 4, p. 7)
- C10: Models trained on PERSONA-CHAT are rated more engaging (3.13-3.88 vs 1.75-2.22) and more
  consistent (2.98-3.44 vs 1.95-2.15) than Twitter or OpenSubtitles models; those use no persona
  [A1, A5] (Table 4, p. 7, Sec. 6, p. 8)
- C11: Profiles can be predicted from dialogue with the IR model against 100 negative profiles:
  profile-level error for the human's profile from the human's utterances is 0.057 (stated as
  94.3% accuracy) in chats with the KV Profile model; for the model's profile from its own
  utterances 0.011 with the profile and 0.512 without
  [A1, A2, A3] (Table 13, p. 15, Sec. 5.3, p. 8, App. D, p. 11)
- C12: Profile-prediction error falls as the dialogue lengthens from 1 to 8 utterances, in all
  four speaker-profile pairs (e.g. human from own utterances 0.76 to 0.17; model's from its own
  0.81 to 0.43), over 100 conversations with KV Profile Memory
  [A1, A2, A3] (Table 14, p. 16, App. D, p. 12)

## Implementation notes

- Dataset, collection code and trained models are released in ParlAI, http://parl.ai
  (source: Sec. 3, p. 3)
- Term frequency for the generative profile encoder is estimated from GloVe's word index by Zipf's
  law, `tf = 1e6 / idx^1.07`; word weight `1 / (1 + log(1 + tf))` (source: Sec. 4.5, p. 6,
  footnote 4)
- Multiple attention hops over the profile brought no significant gain
  (source: Sec. 4.2, p. 5)
- For the Twitter and OpenSubtitles baselines a language model (decoder only) is used instead of
  Seq2Seq (source: Sec. 4.4, p. 6)
- Embedding sizes, layer sizes and optimiser settings are not given; they would have to come from
  the ParlAI release (source: assumption)

## Limitations / open questions

- Automatic dialogue metrics are poor, and human-score differences between the PERSONA-CHAT
  models are obscured by high variance (Sec. 5.2, p. 8).
- The data is particularly suited to the opening of a conversation between strangers
  (Sec. 5.2, p. 8).
- The small effect of the partner's persona may come from the instructions: speakers tend to talk
  about themselves (Sec. 5.1, p. 7).
- The text says all PERSONA-CHAT models differ from the OpenSubtitles and Twitter ones in fluency
  too, but both generative models (Seq2Seq 3.17, Profile Memory 3.08) are below the Twitter LM
  (3.21)
  (Sec. 5.2, Table 4, p. 7, p. 8).
- "More consistent but not more engaging" rests on small gaps: consistency 3.36 to 3.44 (KV) and
  2.98 to 3.14 (generative); engagingness 3.88 to 3.50 and 3.18 to 3.13 (Table 4, p. 7).
- App. A says the partner's persona does not help; Table 5's generative Profile Memory improves on
  no persona with it (Table 5, p. 12).
- Sec. 5.3 gives 23% for predicting from the model's dialogue with KV Profile as if an accuracy;
  Table 13's matching 0.234 is an error rate for the model's profile from the human's utterances,
  while the human's profile from the model's utterances has error 0.254
  (Sec. 5.3, p. 8, Table 13, p. 15).
- Open question: Table 14's length-8 errors (0.17, 0.25, 0.43, 0.43) differ widely from Table 13's
  KV Profile ones (0.057, 0.234, 0.254, 0.011); the paper does not explain the difference.
- Open question: a profile error near 0.5 for the model without a profile suggests the error is
  pairwise, true profile against each negative (reader's inference, App. D, p. 11).

## Related

- related [[xu2022goldfish]]: Multi-Session Chat takes its first session and personas from
  PERSONA-CHAT

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

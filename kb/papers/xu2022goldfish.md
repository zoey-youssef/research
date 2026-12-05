---
id: xu2022goldfish
title: "Beyond Goldfish Memory: Long-Term Open-Domain Conversation"
authors: [Jing Xu, Arthur Szlam, Jason Weston]
year: 2022
venue: ACL 2022
url: https://arxiv.org/abs/2107.07567
arxiv: 2107.07567
doi: 10.18653/v1/2022.acl-long.356
pdf_sha256: 5f4a25c5482adef205a8aeb81fce0e5dcca14793043a0613539a4126a69701ba
tags: [dialogue, long-term-memory, multi-session-chat, dataset, summarization, retrieval]
area: memory
area2:
status: read
read: 2026-12-05
---

# Beyond Goldfish Memory: Long-Term Open-Domain Conversation

<!-- Read: arXiv v1 (15 Jul 2021), all 15 PDF pages (pp. 11-12 are mostly references). The ACL
     2022 version (10.18653/v1/2022.acl-long.356), which sets venue and year, was not read. -->

## TL;DR

Releases Multi-Session Chat (MSC): crowdworker role-play chats resumed hours or days later, up to 5
sessions, with summaries. BlenderBot fine-tuned on it, with summary memory and retrieval, has lower
perplexity and better human ratings than the original; its perplexity gains over long-context tuning are small.

## Problem

Open-domain dialogue models and datasets use short single-session chats (typically 2-15 turns; 128
token truncation), and no public task existed for long-term conversation (Sec. 1, p. 1,
Sec. 2, p. 2).

## Method

Dataset:
- Session 1 is taken from PersonaChat. Later sessions are collected by crowdworkers who play the
  same two personas after a simulated gap of 1-7 hours or 1-7 days; they may be different workers
  from earlier sessions, and are told to chat for 6 turns as if catching up (Sec. 3, p. 2, p. 4).
- Personas: the 1,155 crowdsourced PersonaChat personas; validation and test personas are
  separate from training ones. Workers are told not to reveal real personal information (p. 4).
- A separate crowd task between sessions summarises the important personal points; workers see
  these summaries, not the full history, as their main reference (pp. 4–5).
- Training: 4,000 episodes of 3 sessions and 1,001 of 4. Validation and test go up to 5
  sessions (p. 4).
- Table 1 episodes by session, train / valid / test: S1 8,939 / 1,000 / 1,015; S2 4,000 / 500 /
  501; S3 4,000 / 500 / 501; S4 1,001 / 500 / 501; S5 none / 500 / 501. Utterance totals 236,987 /
  31,456 / 30,382; summary totals 133,290 / 25,459 / 24,375 (Table 1, p. 4).
- A session has up to 14 utterances; 4-session training chats average about 53 utterances, 5-session
  valid and test chats about 66; average context 1,614 BPE tokens (p. 1, p. 5, Table 2, p. 4).

Models (all from BlenderBot BST 2.7B, fine-tuned on MSC):
- Truncation: positional embeddings extended from 128 to 256, 512 or 1024 tokens (Sec. 4.1, p. 6).
- Retrieval: RAG, FiD or FiD-RAG over past dialogue with a DPR bi-encoder; whole sessions as
  documents worked better than utterances; N in {3, 5, 6} chosen on validation
  (Sec. 4.2, pp. 6–7).
- SumMem: a supervised summariser, per turn, emits a summary sentence or `no_summary`; summaries
  form the long-term memory that a generator reads (Sec. 4.3, p. 7, Sec. 5, pp. 9–10). Beam size
  3, minimum length 10 (footnote 2, p. 10).
- Evaluation: perplexity per session and on session openings; human chats as a 5th session with
  summaries of the previous 4, 15 messages each, validation personas, per-turn attribute ticks and
  a final engagingness score out of 5 (Sec. 5.1, p. 10).

## Assumptions

- A1: Long-term conversation is modelled as short sessions with simulated, not elapsed, time gaps
  (Sec. 3, p. 2)
- A2: Speakers are crowdworkers playing PersonaChat personas, possibly different people in
  different sessions (p. 4)
- A3: Perplexity on human responses indicates response quality (reader's inference, Sec. 5, p. 7)
- A4: Models are fine-tuned from BlenderBot BST 2.7B (Sec. 4.1, p. 6)
- A5: Gold summaries written by a separate crowd task are available for training (pp. 4–5)
- A6: Human evaluation follows one protocol: the crowdworker who chats with the bot also rates it,
  with validation personas, one simulated 5th session primed with the previous four sessions'
  summaries, 15 messages per chat and about 650 annotated responses per model (Sec. 5.1, p. 10,
  Table 8, p. 8)

## Claims

- C1: Previous-session dialogue as context lowers validation perplexity on sessions 2-4 against no
  history at 128, 512 and 1024 tokens, e.g. session 4 at 1024: 9.37 to 9.16
  [A1, A2, A3, A4] (Table 3, p. 5, Sec. 5, p. 7)
- C2: Gold summaries as context beat dialogue history (BST 2.7B-1024, validation, sessions 2 / 3 /
  4 / 5): 9.04 / 8.90 / 9.02 / 8.96 vs 9.18 / 9.05 / 9.16 / 9.08, and no history 9.46 / 9.29 /
  9.37 / 9.30 [A1, A2, A3, A4, A5] (Table 4, p. 5)
- C3: History matters far more on session openings: sessions 2 / 3 / 4 / 5 are 9.96 / 10.99 /
  10.69 / 10.46 with none, 7.55 / 8.48 / 8.27 / 7.94 with dialogue, 6.98 / 7.96 / 7.94 / 7.77 with
  gold summaries [A1, A2, A3, A4, A5] (Table 4, p. 5)
- C4: Predicted summaries (5% sampling of `no_summary`) fall between dialogue history and gold
  summaries on sessions 2-5: 9.11 / 8.98 / 9.07 / 9.00
  [A1, A2, A3, A4, A5] (Table 4, p. 5, Sec. 5, p. 10)
- C5: Time-gap features barely matter; dropping either speaker's summary hurts, and both is best
  [A1, A2, A3, A4, A5] (Table 4, p. 5, Sec. 5, p. 8)
- C6: Training on more sessions helps: validation perplexity over sessions 1-4 with training on
  session 1 only / 1-2 / 1-3 / 1-4 is 10.5 / 8.94 / 8.80 / 8.77, with diminishing returns
  [A1, A2, A3, A4, A5] (Table 6, p. 6)
- C7: Test perplexity, sessions 1-5 and openings: original BST 2.7B 8.97 / 9.98 / 10.26 / 10.40 /
  10.50 / 12.92; MSC fine-tune at 128 tokens 8.87 / 8.89 / 9.10 / 9.21 / 9.27 / 8.95; at 1024
  8.25 / 8.76 / 8.93 / 9.07 / 9.16 / 8.09 [A1, A2, A3, A4] (Table 7, p. 7)
- C8: RAG, FiD and FiD-RAG over past sessions are about level with 1024 truncation (FiD-RAG: 8.23 /
  8.75 / 8.93 / 9.04 / 9.11 / 8.03) [A1, A2, A3, A4] (Table 7, p. 7, Sec. 5, p. 10)
- C9: SumMem with FiD-RAG is best or tied best on sessions 2-5 and openings (8.70 / 8.89 / 9.00 /
  9.07 / 7.87), by small margins; session 1 is 8.22, SumMem-FiD 8.20
  [A1, A2, A3, A4, A5] (Table 7, p. 7, Sec. 5, p. 10)
- C10: Human evaluation, engaging-response rate / final rating: BST 2.7B 53.0% / 3.14; MSC-128
  56.5% / 3.29; MSC-1024 54.2% / 3.47; SumMem RAG 62.1% / 3.65, FiD 58.9% / 3.62, FiD-RAG 59.3% /
  3.68. The SumMem figures differ significantly from BST 2.7B (t-test, p < 0.05)
  [A1, A2, A4, A5, A6] (Table 8, p. 8)
- C11: Referencing the partner's earlier topics rises from 14.5% (BST) to 21.8-22.5% with MSC
  truncation models and 26.4-33.8% with SumMem; referencing own topics is 19.9% for BST, 15.0-15.8%
  for truncation and 19.6-24.2% for SumMem [A1, A2, A4, A5, A6] (Table 8, p. 8, Sec. 5.1, p. 10)

## Implementation notes

- The data, models and code are at http://parl.ai/projects/msc, not opened (source: footnote 1,
  p. 2)
- Positional embeddings beyond 128 are new and trained with the rest; the first 128 are kept
  (source: Sec. 4.1, p. 6)
- Summaries are labelled per turn; 42% of turns are `no_summary`, subsampled at K% in training;
  K = 5% is used in comparisons (source: Sec. 5, pp. 9–10)
- Optimiser, learning rate and training length are not given (source: Sec. 4, pp. 6–7)
- The number of human-evaluation conversations is not given, only annotated responses (649-673 per
  model) (source: Table 8, p. 8)

## Limitations / open questions

- The paper has no limitations section; it notes that time gaps are simulated (p. 2) and that
  retrieval gains over 1024 truncation are minimal (p. 10).
- Internal inconsistency: the text says summaries beat dialogue context on all later sessions at all
  lengths, but at 512 tokens sessions 3 and 4 are worse (9.15 vs 9.04, 9.22 vs 9.17)
  (Table 3, p. 5, p. 8).
- Internal inconsistency: the text says all SumMem models beat their retrieval counterparts;
  SumMem-RAG is worse than MSC-RAG on test sessions 1-3 (Table 7, p. 7, p. 10).
- Internal inconsistency: the text calls the self summary slightly more important, but
  partner-only (9.14) scores better than self-only (9.29) on session 2 and the other columns agree
  (Table 4, p. 5, p. 8).
- Internal inconsistency: Table 5's caption defines sparsity as how often a summary is generated,
  but its values rise with more `no_summary` sampling and the gold 42.0% matches the
  `no_summary` share (Table 5, p. 6, p. 9).
- Internal inconsistency: p. 4 and Table 2 give 4,000 training episodes of sessions 1-3 and 1,001
  of 1-4 as separate sets, which would put 5,001 episodes in sessions 2 and 3, but Table 1 gives
  4,000 for each. Table 2's utterances (161,440 + 53,332 = 214,772) also fall short of Table 1's
  236,987 training total (p. 4).
- Possible typo: Table 3's 512-token summary row has session 2 perplexity 8.69, against 9.24 and
  9.05 at 128 and 1024 tokens (p. 5).
- Reader's observation: Table 2's utterances per episode and the "about 66" figure don't follow
  from Table 1's per-session counts (valid session 1 has 7,801 over 1,000 episodes); what each
  table counts is not defined (pp. 4–5).
- Reader's observation: 5-session episodes exist only in validation and test; no factual recall
  test is part of this paper, and human significance tests are only against BST 2.7B.

## Related

- related [[packer2024memgpt]]: MemGPT builds its Deep Memory Retrieval task on MSC.
- related [[wu2025longmemeval]]: LongMemEval, a later long-term chat memory benchmark.
- related [[maharana2024evaluating]]: LoCoMo expands MSC personas into its agents' personas.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

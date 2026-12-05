---
id: goyal2024pause
title: "Think before you speak: Training Language Models With Pause Tokens"
authors: [Sachin Goyal, Ziwei Ji, Ankit Singh Rawat, Aditya Krishna Menon, Sanjiv Kumar, Vaishnavh Nagarajan]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2310.02226
arxiv: 2310.02226
doi:
pdf_sha256: 254aa8d3adee0e33edfb671a774a97a1f771b5847809929004f7d877fdcf477d
tags: [pause-tokens, latent-reasoning, test-time-compute, language-model, transformer, thinking-tokens]
area: memory
area2:
status: read
read: 2026-12-05
---

# Think before you speak: Training Language Models With Pause Tokens

## TL;DR

Appends copies of a learned <pause> token to delay the answer, giving a transformer extra parallel
(not serial) computation. On 1B models it beats standard training on 8 of 9 tasks only when used in
both pretraining and finetuning; finetuning alone gives mixed results.

## Problem

A decoder-only transformer produces token K+1 from exactly K vectors per layer, so the computation
spent on a token is tied to the context length (Sec. 1, p. 1). The paper asks what happens if the
output is delayed by M dummy tokens. Earlier work found that appending periods only at inference
does not help (Sec. 1, p. 2).

## Method

- One new <pause> token outside the vocabulary, repeated for longer delays (Sec. 3.1, p. 4).
- Pause-pretraining: insert M_pt <pause> tokens at uniformly random positions and use next-token
  loss, skipping the terms whose target is <pause> (Eq. 3, Alg. 1, p. 4, p. 19).
- Pause-finetuning: append M_ft copies to the task prefix, ignore outputs until the last one, and
  apply the loss on the target only; M_ft is fixed per task (Sec. 3.1, Alg. 2, p. 4, p. 20).
- Pause-inference: append M_inf copies, then decode as usual; M_inf = M_ft unless stated
  (Sec. 3.2, Alg. 3, p. 5).
- Four variants: standard or pause pretraining (StdPT, PausePT) crossed with standard or pause
  finetuning (StdFT, PauseFT) (Sec. 3.2, p. 5).
- Setup: 1B and 130M decoder-only models on C4 English, 200B tokens; pauses at 10% of the 2048
  positions, then trimmed to the original length, so PausePT sees about 90% as many real tokens
  (Sec. 4.1, p. 5, p. 7). M_ft is 10 or 50 and the consolidated results report the better one;
  mean and std over 5 finetuning runs (Sec. 4.1, p. 5).
- Nine tasks: GSM8k, SQuAD, CoQA, CommonSenseQA, PhysicalIQA, LAMBADA, HellaSwag, WebQuestions,
  NaturalQuestions (Sec. 4.2, p. 5, p. 6).

## Assumptions

- A1: The model is pretrained from scratch with <pause> tokens inserted in the pretraining stream (Sec. 4.1, p. 5, p. 7)
- A2: The same <pause> delay is trained during downstream finetuning as is used at inference (Sec. 3.2, p. 5)
- A3: Models are decoder-only transformers of 130M or 1B parameters pretrained on C4; other sizes, architectures and mixtures were not studied (Sec. 8, p. 9)
- A4: Downstream tasks use bidirectional attention over the whole prefix (Fig. 1, p. 2, p. 8)
- A5: M_ft is chosen per task, as the better of 10 and 50 by the reported score (Sec. 4.1, p. 5)
- A6: The theorem's task is N independent binary operations followed by one aggregation, with each intermediate vector holding one token, each position doing one operation, and at least 2K log K attention parameters with K much larger than the input length (App. J, p. 25, p. 26)
- A7: The wall-clock and FLOP argument assumes enough parallel threads, and hidden sizes much larger than the prompt and pause counts (App. I, p. 22, p. 23)

## Claims

- C1: On the 1B model, PausePT_PauseFT (best of M=10, 50) beats StdPT_StdFT on 8 of 9 tasks; HellaSwag ties at 37.8 (e.g. LAMBADA 18.8 vs 16.4, NaturalQuestions 26.9 vs 23.6, CoQA 31.6 vs 29.9) [A1, A2, A3, A4, A5] (Table 1, p. 15, Fig. 3, p. 6)
- C2: On SQuAD, EM rises from 36.4 ± 2.5 to 55.9 ± 1.0 at M=50 (51.7 ± 2.3 at M=10); the text calls this an 18% gain [A1, A2, A3, A4, A5] (Table 1, p. 15, Sec. 4.3, p. 6)
- C3: CommonSenseQA EM rises from 26.9 ± 2.9 to 34.8 ± 1.2, and GSM8k accuracy only from 7.5 ± 0.5 to 8.5 ± 0.9 [A1, A2, A3, A4, A5] (Table 1, p. 15)
- C4: Pause tokens only at finetuning on a standard-pretrained model (StdPT_PauseFT) give mixed, comparatively small gains, and hurt on some tasks (GSM8k 6.9 and 6.5 vs 7.5) [A2, A3, A4] (Sec. 4.3, p. 6, Table 1, p. 15)
- C5: Pause-pretraining with standard finetuning shows clear gains only on CoQA and PhysicalIQA, from which the authors conclude that on most tasks the PausePT_PauseFT gain comes from delayed computation at inference [A1, A3] (Sec. 4.3, p. 6)
- C6: Appending 10 or 50 periods at inference to a standard model gives no gain [A3] (Sec. 4.3, p. 6, Fig. 4a, p. 7)
- C7: On the 130M model PausePT_PauseFT beats the baseline on 6 of 9 tasks (up to 8 points on CommonSenseQA, about 3 points of GSM8k Rouge1), with no gain on SQuAD [A1, A2, A3, A4, A5] (App. B, p. 14, Fig. 5, p. 15)
- C8: The best number of finetuning pauses depends on the task: on GSM8k 10 is best and 50 falls back to near the baseline, while on SQuAD 10 is sub-optimal [A1, A2, A3, A4] (Sec. 5, p. 7, Fig. 7, p. 16)
- C9: Performance degrades gracefully when M_inf differs from M_ft (M_inf in 5-25 for M_ft=10), except that GSM8k drops sharply for M_ft=50 with fewer inference pauses [A3, A4] (Sec. 5, p. 7, Fig. 8, p. 17)
- C10: With zero pauses at inference the PausePT_PauseFT model breaks down (e.g. SQuAD near zero), though 2 pauses can still be reasonable [A1, A3, A4] (Sec. 5, p. 7, p. 8, Fig. 8, p. 17)
- C11: For PausePT_PauseFT, prepending the pauses still beats the baseline on the six tasks shown but is no better than appending on any of them [A1, A2, A3, A4] (App. C, p. 14, Table 2, p. 16)
- C12: Zero-shot, the pause-pretrained 1B model with pauses gains on some tasks (e.g. GSM8k Rouge1, HellaSwag) but not others (SQuAD and CoQA stay below the standard model), at low absolute scores [A1, A3] (App. D, p. 15, Fig. 6, p. 16)
- C13: Theorem: under the stated capacity assumptions, a 2-layer transformer without pauses represents the task class only for N ≤ L, and with N − L appended dummy tokens for any N ≤ K [A6] (App. J, Thm. J.1, p. 26)
- C14: Argued, not measured: pause tokens add parallel but no serial computation, so with enough parallel threads their wall-clock overhead is minimal, unlike CoT's cost proportional to O(pl) [A7] (App. I.2, p. 22)
- C15: Argued: p = 10 pauses on a 100-token prompt cost at most the FLOPs of 2 extra layers (about 10% more parameters), which the authors argue would not give a gain comparable to the 18% SQuAD EM gain they attribute to those 10 pauses [A7] (App. I.1, p. 21)
- C16: Argued: CoT's autoregressive tokens give computational depth larger by about a factor of M than M pause tokens give [] (Sec. 6, p. 8, p. 9)
- C17: Preliminary: the 1B model benefits more from pauses than the 130M model [A1, A2, A3] (Sec. 6, p. 8)

## Implementation notes

- Pretraining: sequence length 2048, pauses at 10% of positions, trimmed back, 200B tokens (source: Sec. 4.1, p. 5).
- The pause token adds one embedding row (1024 values by the text; Table 5 gives embedding dimension 2048 for the 1B model) (source: Sec. 4.1, p. 5, Table 5, p. 19).
- 1B model: 24 layers, 32 heads, width 2048; 130M: 12 layers, 12 heads, width 768 (source: Table 5, p. 19).
- Finetuning updates all weights and all token embeddings; per-task learning rates, steps and batch sizes (source: Sec. 3.1, p. 5, Table 3, p. 18, Table 4, p. 19).
- Learning rate and batch size are tuned for the standard baseline and reused by every variant (source: Sec. 4.1, p. 5).

## Limitations / open questions

- The authors claim no benefit for every task; some may be better with zero pauses (Sec. 8, p. 9).
- Pause-pretraining is expensive, which is the main limit they name; making delays help a standard
  pretrained model is the stated next step (Sec. 8, p. 9).
- Inconsistency: the "18%" SQuAD gain doesn't match Table 1 (55.9 − 36.4 = 19.5 points).
- Inconsistency: App. I.1 (p. 21) ties that 18% gain to p = 10 pauses, but Table 1 at M=10 gives
  51.7 − 36.4 = 15.3 points (the 19.5 is at M=50); C15's argument rests on that premise.
- Inconsistency: Sec. 5 says performance stays above baseline with half the inference pauses;
  Fig. 8's GSM8k M_ft=50 panels fall below it.
- Inconsistency: App. C calls StdPT_PauseFT prepending and appending equal in wins and losses;
  Table 2 shows appending ahead on 3, prepending on 2, one tie.
- Several gains are within about one std (GSM8k, WebQuestions), and M is picked per task on the
  reported score (reader's observation).
- Open question (reader's): for a real-time policy the extra pauses are one parallel block before
  the action, so latency would grow far less than with sampled CoT; this is argued, not timed.

## Related

- related [[bulatov2022recurrent]]: cites it among memory-token methods; there the extra tokens carry state across segments, here they only add computation (App. K, p. 27).
- related [[darcet2024registers]]: cites register tokens as concurrent appended-token work in ViTs (Sec. 7, p. 9).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

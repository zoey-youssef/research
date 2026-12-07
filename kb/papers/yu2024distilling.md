---
id: yu2024distilling
title: Distilling System 2 into System 1
authors: [Ping Yu, Jing Xu, Jason Weston, Ilia Kulikov]
year: 2024
venue: NeurIPS 2024 Sys2-Reasoning workshop poster (read as arXiv v3)
url: https://arxiv.org/abs/2407.06023
arxiv: 2407.06023
doi:
pdf_sha256: 57ffe53f87a20f24e6b9a69ae2fc9a11abd366f87af67665673333e04504637d
tags: [distillation, chain-of-thought, self-consistency, system-2, language-model, llm-judge, test-time-compute]
area: distillation-compression
area2: memory
status: read
read: 2026-12-05
---

# Distilling System 2 into System 1

## TL;DR

Finetunes an LLM to answer directly using the filtered outputs of its own multi-step prompting
methods on unlabeled inputs. Rephrase-and-respond, System 2 Attention and branch-solve-merge distil
at least as well as the teacher on most metrics; chain-of-thought on GSM8K does not (7% accuracy).

## Problem

"System 2" methods (generating intermediate tokens, often over several prompts) improve accuracy but
cost latency, so production systems mostly answer directly ("System 1") (Sec. 1, p. 1). The paper
asks whether the gain can be compiled back into direct generation, without labels, with the same
model as teacher and student (Sec. 1, Sec. 2.3, pp. 2-3). No latent or recurrent thinking is added:
the student is an ordinary model that emits only the final output.

## Method

(Sec. 3.2, p. 4)
1. Run the System 2 method on unlabeled inputs and keep only its final outputs, dropping the
   intermediate tokens (Eq. 3).
2. Curate by consistency: either a majority vote over N samples (inputs with no majority are
   dropped), or agreement under input perturbations that should not change the answer (e.g. swapped
   option order).
3. Supervised finetuning of the same model, from its current weights, with the loss on the answer
   part only (App. A.2, p. 12).

Base model: Llama-2-70B-chat; the System 1 baseline is its zero-shot generation (Sec. 4.1, p. 4).
Teachers and tasks: 2-step Rephrase and Respond (last-letter concatenation, coin flip; Sec. 4.2),
System 2 Attention (biased TriviaQA from SycophancyEval; Sec. 4.3, curated with universal
self-consistency over 20 samples), Branch-Solve-Merge as a pairwise judge (trained on 19,672 OASST2
inputs, filtered, evaluated on OASST2 validation and MT-bench; Sec. 4.4), and CoT on GSM8K (7461 pairs from a
10-vote majority, whose targets are 56.81% accurate; Sec. 4.5) (pp. 4-8). "#Tokens" counts all
generated tokens, intermediate and final.

## Assumptions

- A1: the model itself can run the System 2 method and be competent at it; the base model is
  Llama-2-70B-chat (Sec. 4.1, p. 4)
- A2: unlabeled inputs from the task's distribution are available for finetuning (Sec. 3.2, p. 4)
- A3: a consistency criterion that needs no labels identifies good teacher outputs: a unique short
  answer, or a decision invariant to a known input perturbation (Sec. 3.2, Sec. 6, p. 4, p. 9)
- A4: one distilled model per task, evaluated on that task or a near neighbour of it (reader's
  inference, Table 5, p. 13)

## Claims

- C1: last-letter concatenation: the distilled model gets 98.0% exact match, against 30.0% for the
  zero-shot model, 44.5% for its 2-step RaR teacher and 69.5% for distilling filtered System 1
  outputs; it generates 25.5 tokens against 41.5 for the teacher and 27.1 zero-shot
  [A1, A2, A3, A4] (Table 1, Sec. 4.2.1, p. 5)
- C2: without the consistency filter the last-letter distillation reaches 87.5% instead of 98%
  [A1, A2, A4] (Sec. 4.2.1, p. 5)
- C3: coin flip: distilled 75.69% against 56.1% zero-shot, 58.5% 1-step and 77.2% 2-step RaR, with
  50.3 generated tokens against 112.4 for 2-step RaR; distilling System 1 outputs gives 54.5%
  [A1, A2, A3, A4] (Table 1, Sec. 4.2.2, pp. 5-6)
- C4: coin flip is less prompt-sensitive after System 2 distillation: over three prompts it scores
  74.49-78.92%, while the zero-shot model ranges 52.89-66.84% and distilled System 1 54.54-63.39%
  [A1, A2, A3, A4] (Table 7, p. 13)
- C5: biased TriviaQA (400 eval examples, 350 biased; mean of 3 seeds): distilled S2A gets 81.3%
  biased and 78.6% unbiased, against 76.0%/69.3% for S2A and 51.6%/73.8% zero-shot, with 56
  generated tokens against 147 and 165 [A1, A2, A3, A4] (Table 2, Sec. 4.3, p. 6)
- C6: dropping universal self-consistency from S2A distillation lowers accuracy to 78.6% biased and
  75.3% unbiased [A1, A2, A4] (Table 2, p. 6)
- C7: as a judge on OASST2 (273 samples), distilled BSM beats its BSM teacher and GPT-4 with CoT:
  58.4% human agreement and 12.2% position-inconsistent, against 49.1%/30.4% (BSM) and 48.7%/28.2%
  (GPT-4 CoT), emitting 4 tokens against 2117.8 for BSM [A1, A2, A3, A4] (Table 3, Sec. 4.4, p. 7)
- C8: on MT-bench (out of distribution) distilled BSM gets 72.4% agreement and 9.1% inconsistent,
  above BSM (64.5%, 21.1%); GPT-4 with CoT agrees slightly more (73.8%, 16.2%)
  [A1, A2, A3, A4] (Table 3, p. 7)
- C9: in the appendix's per-category MT-bench table, finetuning on the bare BSM verdict ("label
  only") scores above finetuning on BSM's full explanation and verdict in 7 of 8 categories
  (humanities is the exception, 74.50% vs 74.94%) [A1, A2, A3, A4] (Table 6, Fig. 13, p. 13, p. 15)
- C10: chain-of-thought on GSM8K does not distil: the distilled model gets 7.13%, 7.13% and 7.35%
  at 1, 5 and 10 votes, below the 8-shot no-CoT baseline (7.58%, 9.40%, 10.31%) and far below
  zero-shot CoT (52.77%, 57.54%, 59.44%) [A1, A2, A3, A4] (Table 4, Sec. 4.5, pp. 8-9)
- C11: majority voting raises GSM8K accuracy and token cost: from 1 to 10 votes 8-shot CoT goes from
  36.39% to 63.84% (297 to 3120 tokens), zero-shot CoT from 52.77% to 59.44% (270 to 2760) and 8-shot
  no-CoT from 7.58% to 10.31% (57 to 620) [A1] (Table 4, p. 8)

## Implementation notes

- Finetuning: cross-entropy on the answer part, dropout 0.1, learning rate 5.5e-6, warmup 1
  (source: App. A.2, p. 12)
- Steps and training tokens per step: last letter 3 and 66k; coin flip 100 and 66k; TriviaQA 350 and
  23k; OASST2 600 and 131k; GSM8K 5000 and 33k (source: Table 5, p. 13)
- Majority vote uses 8 samples for last letter, and 8 per stage for coin flip (source: Sec. 4.2, p. 5)
- S2A uses nucleus sampling, top-p 0.9; when 20 answers don't fit the context, 10 are used or one is
  picked at random (source: App. A.2, p. 12)
- Prompts are given in Figs. 3-10 and 12 (source: App. A.1, pp. 12-14)

## Limitations / open questions

- CoT could not be distilled; the authors say GSM8K needs a very different kind of reasoning and
  leave open when distillation applies (Sec. 4.5, Sec. 6, p. 9).
- Results depend on the chosen filters; other curation strategies were not explored (Sec. 6, p. 9).
- Inconsistency: in Table 6 the rows labelled "gpt-4-0125-preview" and "llama2-70b-chat" appear to be
  the CoT variants (they match Fig. 2's CoT bars by eye), and its "label only" row appears to be the
  Distill BSM of Fig. 2 (p. 8, p. 13). Reader's observation.
- Fig. 2's text says distilled BSM trails GPT-4 in reasoning, coding and extraction and beats it in
  writing, math and STEM; Table 6 also has it slightly behind in humanities and roleplay (p. 8, p. 13).
- Evaluation sets are small (200 last-letter test, 400 TriviaQA, 273 OASST2) (pp. 5-7).
- Open question (reader's): what separates tasks that distil from those that don't? A plausible
  reading is the number of serial steps one forward pass must absorb, but the paper doesn't test it.
- Open question (reader's): for a game policy, this suggests running a slow search or planner offline
  and finetuning the fast policy on its filtered decisions, which costs nothing at act time; the
  filter needs a label-free consistency test, and reactive control may not offer one.

## Related

- related [[deng2023implicit]]: distils CoT into hidden states with a separate emulator, and does get
  some GSM8K gain (13-17% to 20-22%) where this output-only distillation gets none
- related [[laskin2023incontext]]: also learns from a slower process's behaviour, there an RL
  algorithm's learning histories
- related: Deng et al. 2024, From Explicit CoT to Implicit CoT (sibling batch, not on main yet),
  distils CoT by removing steps gradually

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

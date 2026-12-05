---
id: lcmteam2024concept
title: "Large Concept Models: Language Modeling in a Sentence Representation Space"
authors: [LCM team, Loïc Barrault, Paul-Ambroise Duquenne, Maha Elbayad, Artyom Kozhevnikov, Belen Alastruey, Pierre Andrews, Mariano Coria, Guillaume Couairon, Marta R. Costa-jussà, David Dale, Hady Elsahar, Kevin Heffernan, João Maria Janeiro, Tuan Tran, Christophe Ropers, Eduardo Sánchez, Robin San Roman, Alexandre Mourachko, Safiyyah Saleem, Holger Schwenk]
year: 2024
venue: arXiv preprint
url: https://arxiv.org/abs/2412.08821
arxiv: 2412.08821
doi:
pdf_sha256: 986cd29b5f9f49fe596073a6a5910ebf5125585008ca95ac7ed02b92851665b1
tags: [latent-prediction, sentence-embeddings, diffusion, autoregressive, hierarchical, quantization, language-models]
area: memory
area2: representation-learning
status: read
read: 2026-12-05
---

# Large Concept Models: Language Modeling in a Sentence Representation Space

## TL;DR

Autoregressive prediction of the next sentence embedding (frozen SONAR) instead of the next token.
Plain MSE regression works poorly; diffusion heads work best of the variants. A 7B model has mixed
summarisation results against token LLMs and transfers zero-shot to other languages.

## Problem

LLMs read and write at token level, with no explicit higher-level, language-independent unit to
reason or plan over (Sec. 1, pp. 1-2).

## Method

- Text is split into sentences, each encoded by the frozen SONAR encoder to a 1024-float "concept";
  the model predicts the next concepts and a frozen SONAR decoder turns them into text
  (Fig. 1, p. 3, App. A, p. 48). Predicted embeddings are fed back directly, without decoding
  (Fig. 4, p. 8).
- Base-LCM: causal transformer with linear PreNet/PostNet and a robust scaler, MSE to the true next
  embedding (Sec. 2.3.1, Eq. 1-6, p. 8). It stops on similarity above 0.9 to an "End of text."
  embedding or to the previous output (p. 9).
- Diffusion LCMs predict the clean next embedding x0 from noise (T = 100 training steps, 40 sampling
  steps, classifier-free guidance). One-Tower: one 32-layer causal transformer. Two-Tower: a 5-layer
  causal contextualizer once per sentence plus a 13-layer cross-attending denoiser iterated per sample
  (Sec. 2.3.2-2.3.4, pp. 9-14, p. 17).
- Quant-LCM: 64 residual codebooks of 8192 units; predicts the next codebook unit (-d, cross-entropy)
  or the continuous target (-c, MSE) (Sec. 2.3.5, pp. 14-16).
- Ablations: about 1.6B parameters on FineWeb-Edu, 250k steps (p. 16). Scale-up: Two-Tower 7B (5 + 14
  layers, d = 4096), 2.7T tokens / 142.4B sentences, 124k steps on 256 A100s, context 2048 concepts,
  then instruction-tuned for 7 epochs (Sec. 3, pp. 26-27).
- Planning variant (LPCM): one model also predicts paragraph-break and one-concept "plan" tokens, with
  plans written by Llama-3.1-8B-IT (Sec. 4.3, pp. 32-33).

## Assumptions

- A1: A frozen, pretrained sentence autoencoder (SONAR, trained mainly on translation data) provides
  both the input and the output space (Sec. 2.1, p. 5, Sec. 6, p. 37).
- A2: The unit is a sentence of capped length (SaT Capped, 200 characters in the analysis)
  (Sec. 2.2, p. 7).
- A3: Text generation judged by automatic metrics and model-based judges (Sec. 3.1.1, pp. 27-28).
- A4: LCMs are trained on English text only (p. 31, Sec. 8, p. 39).
- A5: Pretrained models are scored teacher-forced: one sentence ahead from a ground-truth context,
  not from their own earlier predictions (Sec. 2.4.1, pp. 17-18, Sec. 2.4.2, p. 20).

## Claims

- C1: Auto-encoding BLEU through SONAR is lower for long sentences; capping segment length fixes much
  of it, with SaT Capped slightly ahead of SpaCy Capped [A1, A2] (Fig. 3, pp. 6-7).
- C2: Base-LCM has the lowest L2 error on all four corpora but near-zero or negative mutual
  information (0.062, -0.105, 0.071, -0.184 against 0.684-1.307 for the diffusion models); the authors
  suggest it averages the plausible continuations [A1, A2, A3, A5] (Table 3, p. 19).
- C3: Diffusion LCMs have higher mutual information than Quant-LCM on all four corpora, with no clear
  contrastive-accuracy gap; One-Tower and Two-Tower show no consistent difference; diffusion models
  also paraphrase the context more [A1, A2, A3, A5] (Table 3, p. 19).
- C4: After instruction tuning on stories, ROUGE-L / coherence are Base 23.69/0.482, One-Tower
  33.40/0.968, Two-Tower 33.64/0.938, Quant-c 30.87/0.847, Quant-d 28.01/0.704; a 1.4B token Llama on
  the same data scores higher on both, 34.88/0.984 [A1, A2, A3] (Table 4, p. 20).
- C5: More denoising steps raise prefix-continuation mutual information with diminishing returns
  (flat from about 60 steps in the figure); more guidance raises both mutual information and L2 error;
  initial noise 0.5-0.7 is best [A1, A3, A5] (Sec. 2.4.2, Fig. 10, pp. 20-21).
- C6: Quadratic noise schedules give the highest mutual information (1.252 vs 1.134 cosine on C4) and a
  wide sigmoid schedule the highest contrastive accuracy (80.3% vs 75.4%) [A1, A3, A5]
  (Table 5, pp. 21-22).
- C7: Clamped-SNR loss weighting does not help; fragility weighting raises contrastive accuracy
  (75.4 → 76.5% on C4) while mutual information falls (1.134 → 1.103) [A1, A3, A5] (Table 6, p. 23).
- C8: In theoretical FLOPs (40 diffusion steps), the LCM's cost grows much more slowly with context
  length than Llama2-7B's; for sentences under about 10 tokens the token LLM is cheaper [A2]
  (Sec. 2.5.1, Fig. 13, pp. 23-24).
- C9: Small perturbations can destroy the decoded meaning of some embeddings; fragility rises with
  length, and a decoder fine-tuned on noised embeddings is more robust (auto-encoding BLEU 75.7 → 87.5
  on C4) [A1] (Sec. 2.5.2, Table 7, Fig. 14, pp. 24-26).
- C10: Quantising SONAR with all 64 codebooks reaches only about 70% of the continuous auto-encoding
  BLEU [A1] (Fig. 9, p. 15).
- C11: Two-Tower-7B-IT's ROUGE-L is 36.47 on CNN/DailyMail (T5-3B 37.56, Mistral 36.06, Llama-3.1
  34.97, Gemma 31.14) and 23.71 on XSum (best), with less repetition, but lower fluency (CoLA
  0.767, 0.683) and low coverage scores (SH-5 0.459, 0.284) [A1, A2, A3, A4] (Table 10, p. 29).
- C12: On long documents (LCFO), Llama-3.1-8B-IT has clearly the best ROUGE-L; the LCM beats Mistral
  and Gemma at 5% and 10% summary length and is below Gemma at 20% (31.74 vs 33.32)
  [A1, A2, A3, A4] (Table 11, pp. 29-30).
- C13: On summary expansion the LCM is much less fluent than the best token LLMs (CoLA 0.474 on
  CNN/DailyMail vs 0.844-0.959; 0.603 on XSum, where Gemma is lower at 0.116)
  [A1, A2, A3, A4] (Table 12, p. 31).
- C14: Zero-shot on XLSum the LCM scores ROUGE-L 23.5 vs Llama-3.1-8B-IT's 20.7 in English and 20.2 vs
  19.7 averaged over six languages both cover; it is not ahead in every language
  [A1, A3, A4] (Sec. 4.2, Fig. 16, pp. 31-32).
- C15: Adding predicted plan concepts raises LLM-judged coherence from 2.74 ± 0.70 to 2.82 ± 0.62
  (paired t-test, 99.9% level); the comparison uses a data mixture more favourable to long-form
  generation than earlier experiments, and Llama-3.1-8B-IT both wrote the plans and judged coherence
  [A1, A3] (footnote 7, p. 33, Table 13, p. 34).
- C16: Next-sentence prediction is much harder than next-token prediction, and diffusion has not yet
  delivered the full benefit; errors can give embeddings that decode to no valid sentence
  [A1, A2] (Sec. 8, pp. 39-40).

## Implementation notes

- Two-Tower sampling defaults: 40 steps, guidance 3, rescale 0.7, initial noise 0.6, epsilon scaling
  1.00045 (source: p. 17).
- Denoiser blocks use AdaLN-Zero conditioning on the timestep and self-attend only to the current
  position (source: Sec. 2.3.4, pp. 13-14).
- Training is on ground-truth embeddings in parallel over positions, so there is no backpropagation
  through the model's own generated concepts (source: assumption, from Eq. 6, p. 8 and Fig. 7-8,
  pp. 13-14).
- 7B optimiser: AdamW (0.9, 0.95), weight decay 0.1, warm-up 10k steps to 3e-4, cosine, clip norm 10;
  fine-tuning starts at 3e-5 (source: Sec. 3, p. 27).
- Code: github.com/facebookresearch/large_concept_model (source: App. B, p. 48; not read).

## Limitations / open questions

- Admitted: SONAR's geometry is local and mismatched to pretraining text; one fixed vector is too small
  for long sentences; sentences are mostly unique (data sparsity); diffusion lacks a contrastive
  objective (Sec. 6, pp. 37-38).
- Admitted: performance is far from flagship LLMs (Sec. 8, p. 40).
- The prose says the LCM has high SH-5 scores on LCFO and glosses this as attribution (p. 29); in
  Table 11 (p. 30) its SH-5 is low (0.183-0.196) and its SH-4, the attribution metric, is high
  (0.613-0.628) (reader's observation; SH-4 is likely meant).
- At contexts under about 3000 tokens, many 7B LCM points in Fig. 13's right panel cost more than
  Llama2-7B (reader's reading of the figure); no wall-clock latency is reported.
- Not a thinking-token method: the latent vectors are the output itself, one per sentence (reader's
  observation).

## Related

- related [[assran2023joint]]: predicting in an embedding space (JEPA); here the space is fixed, not
  learned with the predictor.
- uses [[zeghidour2022soundstream]]: residual vector quantisation for Quant-LCM.
- related [[hafner2022director]]: a higher level that sets targets for a lower one, as plan concepts do.
- related: Hao et al. 2025, Coconut (hao2025continuous, not on main yet): latent vectors as hidden
  reasoning steps, not as outputs.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

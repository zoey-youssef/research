---
id: gladstone2026energy
title: "Energy-Based Transformers are Scalable Learners and Thinkers"
authors: [Alexi Gladstone, Ganesh Nanduru, Md Mofijul Islam, Peixuan Han, Hyeonjeong Ha, Aman Chadha, Yilun Du, Heng Ji, Jundong Li, Tariq Iqbal]
year: 2026
venue: ICLR 2026
url: https://arxiv.org/abs/2507.02092
arxiv: 2507.02092
doi:
pdf_sha256: d65ff7e5a0fa59de08e1b1df5c3044f36681b4644c8bcee424978a49ac7336a3
tags: [energy-based-models, test-time-compute, latent-reasoning, self-verification, best-of-n, transformer, out-of-distribution, scaling]
area: memory
area2: world-models
status: read
read: 2026-12-05
---

# Energy-Based Transformers are Scalable Learners and Thinkers

## TL;DR

A transformer scores (context, candidate) with an energy and predicts by gradient descent on the
candidate, trained by backpropagating through 2-3 such steps. Extra steps and best-of-N by energy
lower perplexity; steeper scaling slopes, but often worse absolute loss at the sizes tried (≤800M).

## Problem

Test-time-compute methods tend to be text- or domain-specific or need rewards or verifiers; the paper
asks whether per-prediction "thinking" can come from unsupervised pretraining alone (Sec. 1, p. 2).

## Method

- E(x, ŷ) scores a context and a candidate. ŷ starts as Gaussian noise and is updated
  ŷ ← ŷ − α ∇ŷE for N steps; the task loss on ŷ_N is backpropagated through the optimisation, which
  needs second-order gradients (Alg. 1, Eq. 1, p. 7). Cross-entropy for language, MSE or smooth L1 for
  images and video (p. 7, p. 12).
- "Thinking longer" runs more steps; "self-verification" draws M candidates and keeps the lowest-energy
  one (Alg. 2, p. 7, Sec. 3.3, p. 8).
- Landscape regularisation: a replay buffer, Langevin noise, randomised step size and step count
  (Sec. 3.3, Eq. 2, p. 7).
- Two variants: S1 (stable; predictions detached between steps, no regularisation, learned step size)
  used for many of the scaling runs; S2 (for thinking; no detach, loss only at the last step, all
  regularisation, fixed step size) (App. C.2, p. 30, App. I.2, p. 43).
- The causal EBT predicts all positions in parallel, each prediction attending to the observed past and
  itself only (Sec. 3.4, p. 8, App. C.3, pp. 30-32).
- Tasks: next token (RedPajama-V2 sample), next video frame in Stable Diffusion XL VAE features
  (Something-Something V2), and bidirectional image denoising (COCO) against a DiT
  (Sec. 4, pp. 8-13).

## Assumptions

- A1: A prediction in a continuous space that gradient descent can refine (token logits relaxed through
  a softmax, or latent frames) (App. I.2, pp. 43-44).
- A2: Small models trained from scratch, at most about 800M non-embedding parameters and 1e21 training
  FLOPs (Sec. 7, p. 17, App. A.8, p. 27).
- A3: A target distribution without many modes per condition; training assumes a locally convex energy
  landscape (Sec. 7, p. 17, App. B.2, p. 29).
- A4: Training with only 2 or 3 optimisation steps (App. A.2, p. 26).
- A5: Language results are measured as perplexity on downstream datasets, not task accuracy
  (Sec. 4, p. 9).
- A6: Many of the pretraining scaling results are from S1 models; the language data and batch-size
  scaling runs of Fig. 4 use the xxs size (App. C.2, p. 30, App. D.1.1, p. 34).
- A7: The language thinking and generalisation results are from xxs S2 models trained at batch size
  128 for 1M steps (App. D.1.2, p. 34).

## Claims

- C1: In language pretraining the EBT's fitted scaling rate beats Transformer++ by 35.98% in data,
  28.46% in batch size, 5.29% in depth, 2.91% in parameters, 2.92% in FLOPs and 0.02% in width
  [A1, A2, A4, A6] (Fig. 4-5, pp. 9-10).
- C2: The EBT starts worse: against parameters and training FLOPs its fitted perplexity stays above
  Transformer++ over the plotted range, and in data and batch size it crosses below Transformer++ only at the larger values
  [A1, A2, A4, A6] (Fig. 4-5, pp. 9-10).
- C3: On FineWeb with a larger setup the data-scaling rate is 35.69% higher and the EBT crosses below
  Transformer++ near 90B tokens (read off Fig. B.3b) [A1, A2, A4, A6] (App. B.1, Fig. B.3, pp. 28-29).
- C4: In video next-frame prediction the scaling rate is about 34% higher (33.66% width, 34.28%
  parameters) while the EBT's loss is higher at every size plotted [A1, A2, A4, A6] (Sec. 4.2, Fig. 9,
  pp. 12-13).
- C5: More forward passes per token plus self-verification lower the EBT's mean OOD perplexity
  increase (degradation vs in-distribution) by up to 29% from its no-thinking value (about 45 to about
  32 in the figure); without thinking it degrades more than Transformer++ (about 38.5), which gains
  nothing from extra passes [A1, A2, A4, A5, A7] (Fig. 6a, Sec. 4.1.2, pp. 10-11).
- C6: Ablation on Dyck data (perplexity gain, thinking longer / plus self-verification): full 7.19/18.7;
  no random step size −1.47/0.19; no random step count 0.00/9.65; no Langevin 17.2/17.0; no replay
  buffer 14.8/17.8 [A1, A2, A4, A5] (Table 2, p. 10).
- C7: The gain from best-of-5 rises with training tokens, from 4-8% to 10-14%, on the Dyck benchmark
  only; the trend was not seen on the other benchmarks [A1, A2, A4, A5, A7] (Fig. 6b, App. D.1.2, p. 11,
  p. 34).
- C8: With less training data, best-of-10 barely beats best-of-2 and is sometimes worse, which the
  authors attribute to low-energy but bad samples; the gap grows with data [A1, A2, A4, A5, A7]
  (Fig. B.1a, App. B.1, p. 28).
- C9: The gain from thinking grows roughly linearly with distribution shift, from about 12% to about 23%
  over five datasets [A1, A2, A4, A5, A7] (Fig. 7, p. 11).
- C10: With slightly worse pretraining perplexity (33.43 vs 31.36) the EBT has lower perplexity on
  GSM8K (43.3 vs 49.6), BigBench math (72.6 vs 79.8) and Dyck (125.3 vs 131.5), not SQuAD (53.1 vs
  52.3) [A1, A2, A4, A5, A7] (Table 3, p. 12).
- C11: In image denoising the EBT beats the DiT in PSNR in distribution (27.25 vs 26.58) and at higher
  noise (23.29 vs 19.56) using 99% fewer forward passes; on that OOD noise both models denoise three
  times recursively at test time because of the distribution shift (3 vs 300 forward passes)
  [A1, A2] (Table 4, Fig. 12, App. D.3, footnote 13, p. 13, p. 15, p. 35).
- C12: Linear probes on ImageNet-1k give top-1 / top-5 of 5.32 / 13.2% for the EBT and 0.31 / 1.36% for
  the DiT [A2] (Table 4, p. 13).
- C13: Energies are higher for harder-to-predict tokens and frames and for an out-of-distribution
  random string (qualitative) [A1, A2] (Fig. 8, Fig. 11, Fig. B.2, p. 12, p. 14, p. 29).
- C14: A two-step S1 training run costs about 6.66 times the FLOPs of a Transformer++ (3.33 per
  step), by the authors' approximate count (S2 costs can be lower or higher) [] (App. D.5, pp. 35-36).
- C15: Training with more than 2-3 optimisation steps was unstable and not achieved []
  (App. A.2, p. 26).
- C16: EBTs struggle with many-mode conditional data: text-to-image attempts gave blurred images
  [A2] (App. B.2, p. 29).
- C17: S2 models scale at the same or a higher rate than S1 models in pretraining, with a higher
  intercept (worse at small scale) [A1, A2, A4] (App. C.2, Fig. C.1, pp. 30-31).
- C18: In image denoising, PSNR improves much faster with more forward passes for the EBT than for
  the DiT [A1, A2] (p. 4, Fig. 12, p. 15).
- C19: The authors claim the first approach to scale faster than Transformer++ in pretraining in both
  continuous and discrete modalities [A1, A2, A4] (Sec. 7, p. 17).

## Implementation notes

- S2 language settings: AdamW lr 0.0012, context 256, 2-3 randomised steps, step size 5 with a random
  factor of 2, Langevin noise 3, replay buffer, softmax-normalised candidate distributions
  (source: Table D.4, p. 36).
- S1 settings: 2 steps, learnable step size 500 (text) or 30,000 (video) (source: Table D.3, p. 35).
- A learned step-index embedding improved stability, mainly for S1; large step sizes were needed
  (source: App. I.1, p. 42).
- Random step sizes are drawn per batch and sequence element, not once per batch (source: App. I.1.3,
  p. 42).
- Pseudocode: gradients with `create_graph=True` inside the step loop (source: App. I.2, pp. 43-45).
- Transformer++ is the Llama 2 implementation; one seed, 33 (source: App. D, p. 33).
- Code: github.com/alexiglad/EBT (source: p. 1; not read).

## Limitations / open questions

- Admitted: extra hyperparameters, unstable if mistuned; costlier training and inference; not tested
  beyond 800M parameters; poor with many modes (Sec. 7, p. 17).
- Admitted: for low-latency serving, where one forward pass is enough, the gradient overhead is not
  worth it (App. A.4, p. 27).
- Foundation-scale advantages are extrapolations from fitted slopes (reader's observation).
- In Fig. 6a "thinking longer" is the single point at 3 forward passes; later points add candidates, so
  thinking far beyond the trained step count is not shown (reader's reading of the figure).
- The prose gives the denoising gain as up to 3.5 PSNR (p. 14); Table 4's OOD gap is 3.73 (p. 13).
- Table D.4 gives model size "Small" while App. D.1.2 says xxs models were used (pp. 34, 36).
- App. C.2 says S1 detaches gradients between steps; App. D.5 describes S1 as without gradient
  truncation (pp. 30, 36); possibly terminology, since D.5 uses "truncate" for S2's last-step-only
  loss (App. D.5, Table D.4, p. 36).
- Open question for a game policy: continuous or relaxed actions could be refined by energy descent
  under a step budget, but each step costs a forward and backward pass (reader's inference; actions are
  only discussed as future work, App. A.3, p. 26).

## Related

- related [[vaswani2017attention]]: the architecture adapted into an energy function.
- related [[alonso2024diffusion]]: iterative denoising per prediction, the diffusion alternative.
- related: Geiping et al. 2025, recurrent depth (geiping2025recurrent, not on main yet): iterates a
  hidden state without an explicit energy.
- related: Dehghani et al. 2019, Universal Transformers (dehghani2019universal, not on main yet):
  adaptive per-position computation.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

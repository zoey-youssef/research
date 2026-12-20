---
id: minixhofer2026implicit
title: "Implicit Neural Tokenizers"
authors: [Benjamin Minixhofer, Clara Meister, Omer Goldman, Anna Korhonen, Edoardo M. Ponti]
year: 2026
venue: arXiv preprint
url: https://arxiv.org/abs/2612.26601
arxiv: 2612.26601
doi:
pdf_sha256: 025c4adfeca5a151be4287acf44eeadf464e1f8cf3ecf8ed05a4337e8087130a
tags: [tokenization, subword, policy-gradient, end-to-end, hypernetwork, preprint]
area: representation-learning
area2:
status: read
read: 2026-12-20
---

# Implicit Neural Tokenizers

<!-- Read from arXiv v1 (16 Dec 2026), 46 PDF pages. Read: pp. 1-12 (body), 20-28, 35-45 as page
images; pp. 29-34 (the proofs of App. E, and App. E-G text) only as extracted text, pp. 13-19 and 46
(acknowledgements, references, the last task example) skipped. An arXiv preprint ("Preprint." header):
no venue on arXiv, on the PDF, in Crossref or in OpenReview's API (checked 2026-12-20). Code and
models: github.com/bminixhofer/implicit-neural-tokenizers. -->

## TL;DR

A network reconstructs a subword tokenizer from a small embedding, trained to mimic 1000 tokenizers;
the embedding is then searched by policy-gradient RL while the LLM trains. Gains on character, code,
Qwen long-context and Llama maths tasks, mostly with finer tokens; more compression in transfer. Preprint.

## Problem

A subword LLM uses one fixed, non-neural tokenizer across pretraining, post-training and inference,
which the authors link to four problems: weak character-level understanding, high cost on
under-represented domains and scripts, the prompt boundary problem at inference, and fixed compute per
token (Sec. 2, p. 3). Latent-tokenization LLMs learn segmentation from bytes but need new
architectures and have serving overhead (Sec. 1, 5, p. 2, 11). The paper wants a tokenizer that is
trainable end to end yet keeps the subword LLM's architecture and efficiency.

## Method

### Setup

- A tokenizer is (V, T): a vocabulary of byte strings and a lossless tokenization function. An INT is a
  pair of networks (F_theta, G_theta) that reconstruct V = F_theta(e) and T = G_theta(e) from a
  tokenizer embedding e in R^k (Sec. 3, p. 4).
- Stage 1: train the INT to mimic N_Ref reference tokenizers from the HuggingFace Hub (1000 of 7624
  after filtering and deduplication), learning an embedding per tokenizer (Sec. 3.2, p. 6, App. C,
  p. 23).
- Stage 2: replace an LLM's tokenizer with the INT. The LLM trains by backpropagation; the tokenizer
  embedding distribution is trained by policy gradient (Sec. 3.3, pp. 6-7).
- Output: a single final tokenizer (vocabulary and predicted embeddings stored); inference needs
  neither the INT nor the hypernetwork (Sec. 3, p. 5).

### Architecture and sizes

- Vocabulary: breadth-first search over a prefix trie; at each node F_Edge predicts the outgoing
  byte edges and F_Token whether an interior node is a token (Sec. 3.1, p. 5, App. D.2, p. 27).
- Tokenization: Uni-context-gram, a Unigram variant scoring each token as s(t, e) plus a bilinear term
  between a token feature k1 and a context feature k2 of the bytes before the token; decoded with
  Viterbi (Sec. 3.1, pp. 5-6). In practice k2 is read only at the longest in-vocabulary suffix of the
  context and c = 8 is much smaller than |V| (Sec. 3.1, p. 6, Table 5, p. 37).
- Backbone: about 95M-parameter byte-level causal network, 12 layers, width 768; each layer is a GRU
  in a small projected state (size 64), a SwiGLU MLP and a per-layer-embedding block conditioned on
  e. Embedding dimension k = 64, maximum token length 128 bytes (Table 5, p. 37, App. D.1, pp. 26-27).
- Hypernetwork f_phi: predicts each vocabulary token's embedding for the LLM from the mean of the
  original embeddings of its constituent tokens plus a hash-embedding residual gated by e
  (Sec. 3.3, p. 6, App. F, pp. 35-36).

### Objective

- INT training: vocabulary cross-entropy along trie paths (weight 20), the log-likelihood of the
  reference tokenization under the Uni-context-gram distribution (weight 1, with a small l2 penalty on
  the potentials), and a normaliser classifier (App. D.3, p. 28).
- End-to-end: reward R = log( L_LM(reference tokenizer) / L_LM(sampled tokenizer) ), the log ratio of
  the LM loss under the original tokenizer to that under the sampled one; the tokenizer embedding is
  drawn from a Gaussian N(mu, Sigma) initialised at the original tokenizer's embedding, and
  (mu, Sigma) is updated by the natural policy gradient (xNES). With temperature beta -> 0 the INT's
  parameters stay fixed at their stage-1 value (Sec. 3.3, p. 7, App. H, pp. 37-38).
- Language transfer adds a compression term: R' = R + lambda log(|tau_Ref| / |tau|), lambda = 2
  (Sec. 4.2, p. 10).

### Training and compute

- INT: 400k steps, batch 4096 trie paths of 128 bytes and up to 1536 texts per batch for the
  tokenization function, Muon for matrices and Adam for the rest, peak LR 1e-3 with 2000 warmup steps,
  bf16; text corpus of 22B bytes (20% English, 70% 300 languages, 10% 50 programming languages),
  including 2B bytes of synthetic word lists (Table 5, p. 37, App. C.2, p. 24). Hardware is not stated beyond
  Google Cloud TPUs in the acknowledgements (p. 13).
- End-to-end: 2k steps per run; 16 tokenizers sampled per step; Llama-3.2-1B and Qwen3-1.7B are fully
  fine-tuned (Adam, LR 1e-5); the extra cost over fixed-tokenizer fine-tuning is one forward pass
  under the original tokenizer, about 4/3 of the LLM compute; no inference overhead (Sec. 3.3, p. 7,
  Table 6-7, pp. 37-38).

### Design choices

- Policy gradient over the embedding rather than backpropagation through the discrete tokenizer; theta
  is held fixed because direct policy-gradient updates are less stable (C8).
- Uni-context-gram keeps Viterbi decoding but can express any prefix-consistent tokenization
  function (C3).
- A hypernetwork lets one LLM use any vocabulary the INT produces (Sec. 3, pp. 4-5).

## Assumptions

- A1: The LLM is a pretrained subword LLM (Llama-3.2-1B or Qwen3-1.7B) trained further on the task
  data; the tokenizer is the only part that changes between arms, with the LLM's weights otherwise
  trained the same way (Sec. 3.3, p. 6, Sec. 4.1, p. 8).
- A2: The four tasks (CUTE-style character tasks, noisy long-context aggregation, digit-heavy GSM-Hard
  arithmetic, fill-in-the-middle code) are chosen as ones where a fixed tokenizer is suboptimal, and
  the end-to-end runs are short (2k steps; the paper says the training sets are up to roughly 1B
  tokens in total) (Sec. 4.1, p. 8, Sec. 6, p. 12, Table 6, p. 37).
- A3: Text only, byte alphabet (UTF-8), vocabularies of at most 262,144 tokens and tokens of at most
  128 bytes (Sec. 2, p. 3, footnote 5, p. 7, Sec. 6, p. 12).
- A4: The tokenizer prior is an INT trained on 1000 HuggingFace tokenizers over 22B bytes; the
  searched tokenizers lie in the space around the original tokenizer's embedding (Sec. 3.2, p. 6,
  App. C, pp. 23-24).
- A5: Reward is the LM loss ratio against the LLM's original tokenizer, with deterministic
  reconstruction (beta -> 0) in the main experiments (Sec. 3.3, p. 7).
- A6: Language-transfer runs use Qwen3-1.7B with LoRA (r = 64) and distillation from the unmodified
  model (Approximate Likelihood Matching), not the LM loss (Sec. 4.2, p. 10, App. H, p. 38).
- A7: Results in Table 1 are means of three seeds with standard errors (Table 1, p. 8).
- A8: The policy-gradient ablation of App. J uses beta = 1 (stochastic reconstruction), single runs
  per row from a sweep of learning rates, on CUTE with Llama-3.2-1B only (App. J, p. 42, Table 9,
  p. 44).

## Claims

- C1: As a drop-in replacement for the original tokenizer of Llama-3.2-1B and Qwen3-1.7B, the INT
  trained on 1000 tokenizers matches boundaries with an average F1 of 99.6% and gets 0.6% higher
  bits-per-byte, over held-out text in 351 languages, 16 Paloma sources and English; the gap is
  largest on code [A3, A4] (Sec. 4, p. 7, App. B, Table 3, pp. 20-22).
- C2: The INT reconstructs its reference tokenizers' vocabularies with F1 98.2-99.1% when trained on
  10 or 100 tokenizers and 94.3% on 1000 (k = 64: 98.3, 99.1, 94.3); at 1000 it is lowest for
  vocabularies up to 64k (93.2%) and 97.8% and 96.9% for 64k-128k and above [A4] (Table 8, p. 39).
- C3: Uni-context-gram with c >= |V| expresses exactly the prefix-consistent tokenization functions
  (BPE, Unigram and WordPiece in their basic form), but the implementation restricts the context and
  c is small, and pre-tokenisation with lookahead, restricted context and unreachable tokens cause the
  gaps [A3] (Thm. 1, Thm. 2, App. E, pp. 29-32, App. B.1, pp. 20-23).
- C4: Training the tokenizer and LLM end to end beats both a fixed tokenizer and a no-reward sampling
  baseline in 6 of 8 task-model cells (by more than two standard errors); character understanding
  rises from 76.3 to 92.1 (Llama) and 81.2 to 92.3 (Qwen) accuracy, with bytes per token falling from
  3.7 and 3.6 to 1.2 [A1, A2, A3, A4, A5, A7] (Table 1, p. 8, Sec. 4.1, p. 9).
- C5: On long context with Thai noise, Qwen3-1.7B rises from 75.9 to 78.0 and the learned tokenizer
  compresses the noise (4.7 to 5.7 bytes per token); Llama-3.2-1B shows no significant difference
  (70.8 fixed, 70.6 learned) [A1, A2, A3, A4, A5, A7] (Table 1, p. 8, Sec. 4.1, p. 9).
- C6: On GSM-Hard maths with random 1-8 digit numbers, Llama-3.2-1B gains 8.6 EM (14.0 to 22.6) by
  learning to split digits individually, while Qwen3-1.7B, whose tokenizer already splits digits,
  loses 2.2 EM (44.6 to 42.4), against -1.9 for the no-reward baseline [A1, A2, A3, A4, A5, A7]
  (Table 1, p. 8, Sec. 4.1, p. 9).
- C7: On fill-in-the-middle Python code, sampling tokenizers around the original without reward already
  adds 7.6 (Llama) and 8.2 (Qwen) pass@1 over fixed-tokenizer training (20.3 to 27.9, 26.1 to 34.3),
  and learning adds a further 4.6 and 6.9 (32.5 and 41.2), with the vocabulary shrinking to 19k
  and 63k tokens [A1, A2, A3, A4, A5, A7] (Table 1, p. 8, Sec. 4.1, p. 9).
- C8: Policy-gradient updates of the INT's own parameters (beta = 1, single runs, best of a learning-
  rate sweep, CUTE with Llama-3.2-1B): with the tokenizer embedding frozen at the original, updating
  only the tokenization function reaches up to 87.2% accuracy (from 76.3%), while vocabulary-only or
  combined updates stay at 75.8-77.0% or diverge; with a trainable embedding, tokenization-function
  and vocabulary-only updates reach 92.6% against 92.1% for the main method, and combined updates
  88.4% or diverge. The paper attributes the vocabulary's instability to harder credit assignment
  [A1, A2, A8] (Table 9, p. 44, App. J, p. 42).
- C9: Tokenizer transfer of Qwen3-1.7B to Greek, Korean, Turkish and Hebrew, trained end to end with
  the compression reward (lambda = 2), more than halves tokens per byte on average, approaches the
  manual-transfer baseline's compression (a 128k BPE tokenizer trained on the language) and matches
  its accuracy on Belebele, Global-MMLU and INCLUDE (49.7 against 49.4 mean) [A1, A3, A4, A6]
  (Sec. 4.2, Fig. 3, pp. 10-11).
- C10: When the original tokenizer is swapped back after training, the end-to-end trained model largely
  keeps its accuracy, while the manual-transfer model loses 8 points on average and up to 15 on
  Greek [A1, A3, A4, A6] (Sec. 4.2, Fig. 3, pp. 10-11).
- C11: The embedding space is usable as a search space: interpolating two reference embeddings turns
  one vocabulary into the other smoothly, and for k >= 8 a CMA-ES search over the embedding of
  held-out tokenizers finds vocabularies closer (F1) to them than the nearest reference tokenizer or
  the best pairwise interpolation, with the gain growing with N_Ref and k; at k = 4 the search ends
  below those baselines (read from Fig. 6) [A4] (App. I, Fig. 5, Fig. 6, pp. 39-41).
- C12: End-to-end training costs about 4/3 of fixed-tokenizer fine-tuning's LLM compute and adds no
  inference overhead, since the final tokenizer and embeddings are stored [A1, A5] (Sec. 3.3, p. 7).

## Implementation notes

- Reference-tokenizer corpus: byte-weighted sampling of (tokenizer, language) pairs with exponent
  alpha_Tokenizer = 2, language smoothing 0.3 (multilingual) and 0.8 (code), and 10x oversampling of
  synthetic Zipf-flattened word lists (source: App. C.2, p. 24).
- Sigma is initialised from a ridge regression of embedding offsets to boundary changes on 32kB of
  task text, with a scale set so that the expected distance of draws from the original embedding is about
  r_min = 5.12, and an integral controller keeps the median change in tokenization (the fraction of
  bytes whose boundary status differs) on a schedule tied to the learning rate (kappa_max = 0.1) (source: App. G, p. 36).
- xNES learning rates are 1/5 of Glasmachers et al.'s defaults (0.2 for the mean, 0.00168 for the
  shape) (source: App. H, p. 38).
- Reconstruction is capped at 128 bytes per token and 262,144 tokens per vocabulary; tokenizers are
  sampled before the LM step so reconstruction and reward overlap (source: footnote 5, p. 7, App. H,
  p. 38).
- Per-task batch: 16 tokenizers per step; texts per tokenizer 64, 2, 32, 16 and sequence length 256,
  16384, 512, 2048 for character, long-context, maths, code (source: Table 7, p. 38).
- Cloud TPUs (TPU Research Cloud) are acknowledged, but accelerator type and count and wall-clock for
  INT training and the runs are not stated (source: p. 13).

## Limitations / open questions

- Admitted: training on relatively few tokens (up to about 1B) and on tasks designed to expose
  tokenization difficulty; no larger-scale or pretraining runs; text only; the INT backbone and its
  connection to the LLM could be improved, and the single scalar LM-loss reward could be replaced by
  denser rewards (Sec. 6, p. 12).
- Admitted: pre-tokenisation with lookahead, the restricted k2 context and unreachable tokens make some
  tokenizers inexact (App. B.1, pp. 20-23); the expressiveness guarantee is for c = |V| only (Sec. 3.1,
  p. 6).
- Reader's note: in the two cells where the learned tokenizer does not help (Llama long context,
  Qwen maths) it is flat (Llama long context) or significantly worse (Qwen maths: fixed 44.6 +- 0.2 against 42.4
  +- 0.5); all arms share hyperparameters that were not tuned per
  task (Table 1, p. 8, App. H, p. 38).
- Reader's note: the paper itself explains the gains by known tokenization fixes (single-digit
  splitting for Llama maths, near-byte-level tokens for character tasks, shorter tokens for fill-in-the-
  middle cuts, Sec. 4.1, p. 9), so the benchmark tasks are ones where such a fix exists.
- Reader's note: Figure 1's Llama vocabulary sizes (405 char, 138k maths, 182k long context, 20k code)
  differ from Table 1's three-seed means (379, 129k, 169k, 19k), probably because Fig. 1 shows one run, which the paper doesn't say
  (Fig. 1, p. 1,
  Table 1, p. 8).
- Reader's question: whether results hold when the LLM is pretrained, not only fine-tuned, with the
  INT; and whether a search distribution tied to one task generalises to unseen texts.

## Related

- related [[sennrich2016subword]]: BPE, one of the subword algorithms whose behaviour the INT mimics and
  can express (prefix-consistent function).
- related (our setting, untested): a learnable, task-specific discretisation of a transformer policy's input
  tokens, searched by policy gradient on the downstream loss, is one way to choose token schemes for
  a game-playing policy. These results are for text tokenizers, with a prior learnt by mimicking about
  1000 existing tokenizers (A4); visual token schemes have no such population to learn from. They
  are fine-tuning runs of pretrained LLMs on narrow tasks and say nothing about visual tokens or RL.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

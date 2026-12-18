---
id: zeng2027cotac
title: "CoTAC: Codec-Prior-Guided Token Triage and Compression for Streaming Video Understanding"
authors: [Yinghao Zeng, Qianyu Wang, Yuanchao Bai, Junjun Jiang, Xianming Liu]
year: 2027
venue: AAAI 2027
url: https://arxiv.org/abs/2612.05248
arxiv: 2612.05248
doi:
pdf_sha256: baa96186d03e036e7d41f6193ef445b5668eb6fb65a9329e29f19644efdd0ead
tags: [streaming-video, token-compression, kv-cache, video-codec, multimodal-llm, long-context]
area: memory
area2: representation-learning
status: read
read: 2026-12-17
---

# CoTAC: Codec-Prior-Guided Token Triage and Compression for Streaming Video Understanding

## TL;DR

Training-free streaming for video LLMs: frame bits decide which frames to encode, motion vectors
which patches to keep, and a type-aware KV cache stays under 6,000 visual tokens. It beats the
other training-free methods on average on StreamingBench and OVO-Bench.

## Problem

Visual tokens accumulate without bound over a video stream. Most streaming methods prune or
compress only after the visual encoder or the LLM prefill has already run, and sample frames
uniformly; offline codec-aware methods need training or whole-video statistics (Sec. 1,
pp. 1-2).

## Method

### Setup

- A causal stream of frames with the codec's frame type, per-frame bit count and macroblock
  motion vectors; a question arrives at an unknown time and is answered from what came before
  (Sec. 3, App. A, pp. 3, 10).
- Backbones: LLaVA-OneVision-7B and Qwen3-VL-8B, unchanged (Sec. 4, p. 5).

### Architecture and sizes

- Sampling: every I-frame is kept with all N = 196 tokens. A P-frame (B-frames are treated the
  same) asks to be sampled when the accumulated bits reach (n_p / r_tok) × fps × mean P-frame
  bits, or when its bits exceed mean + 4σ; it is admitted if the token budget allows n_p = 98
  tokens (Eq. 1-4, App. A, pp. 3-4, p. 10).
- Triage: the top 30% of macroblocks by texture are foreground; the Triangle threshold on motion
  magnitude splits them into dynamic and static detail; the rest is background, reduced to
  cluster representatives; within a type tokens are ranked by attention (Sec. 3, p. 4, Table 5,
  p. 11).
- Static memory: tokens at the same position are clustered by cosine similarity (threshold 0.80)
  and the most central 30% of each cluster kept (Eq. 5-6, pp. 4-5, Table 6, p. 11).
- Dynamic memory: each frame's dynamic tokens form one pose descriptor (mean-pooled), poses are
  grouped into action sequences, and single-pose actions, then low-detour intermediate poses,
  then short actions are removed until the cache fits (Eq. 7-8, p. 5).

### Objective

- none

### Training and compute

- No training. Accuracy on RTX 3090s, efficiency on one A100 80 GB with FP16; codec signals from
  PyNvVideoCodec (Table 7, p. 12).
- About 20 hand-set hyperparameters (Tables 4-6, App. G, p. 11, p. 14); the target token rate
  differs between the backbones, 98 against 392 tokens/s (Table 4, p. 11).

### Design choices

- Sample by bits rather than uniformly at the same token rate (C5).
- Treat token types differently in the cache; triage matters only as input to that (C6).
- One pose per frame although it blends several movers, because per-subject clustering
  fragmented the sequences in preliminary tests (App. G, p. 15).

## Assumptions

- A1: The input is a compressed video whose frame types, bit counts and motion vectors the
  decoder exposes, from an encoder whose bits grow with content change (Sec. 3, p. 3).
- A2: The model is a multimodal LLM with a KV cache over visual tokens and greedy,
  multiple-choice evaluation (Sec. 3, App. B, p. 3, p. 11).
- A3: Motion and texture separate what matters (movers and detail) from redundant background
  (reader's inference, Sec. 3, p. 4).
- A4: Motion-vector magnitudes follow a roughly unimodal distribution, which the Triangle threshold
  splitting dynamic from static detail assumes (Sec. 3, p. 4).
- A5: The native GOP structure keeps I-frame bursts within the maximum token deficit, so keeping
  every I-frame stays within the token rate (App. A, p. 10, Eq. 9, Eq. 10).

## Claims

- C1: On LLaVA-OneVision-7B with 6K tokens, CoTAC scores 74.62 on StreamingBench real-time and
  57.58 OVO-Bench average against 71.34 / 53.35 uncompressed, 72.63 / 56.94 HERMES, 73.75 / 56.64
  CausalMem and 69.22 / 50.75 ReKV [A1, A2, A3, A4, A5] (Table 1, p. 6).
- C2: On Qwen3-VL-8B it scores 81.96 and 62.32 against 78.92 / 57.84 uncompressed and
  81.32 / 60.00 HERMES [A1, A2, A3, A4, A5] (Table 1, p. 6).
- C3: Offline, on LLaVA it beats the uncompressed model on MVBench, EgoSchema and Video-MME
  (57.25 / 64.00 / 58.54 against 57.02 / 59.93 / 57.67); on Qwen3-VL it gains on EgoSchema (70.80
  from 68.80) and loses on MVBench (65.72 from 68.60) and slightly on Video-MME (64.00 from 64.50)
  [A1, A2, A4, A5] (Table 2, p. 7).
- C4: On LLaVA-OneVision-7B (FP16, batch size 1) on one A100, peak GPU memory and time to first
  token stay flat with stream length, up to 8.3% and 26.4% below HERMES at the same 6K budget, and
  the real-time factor is 0.429 in steady state (0.381 over a 1024 s stream) [A1, A2, A4, A5]
  (Fig. 3, p. 7, Table 8, p. 12).
- C5: Replacing bit-triggered sampling by uniform 0.5 fps at about the same token budget lowers
  the OVO-Bench average from 57.58 to 55.34 [A1, A2, A4, A5] (Table 3, p. 7).
- C6: Removing type-aware KV compression lowers it to 51.86, and also removing triage gives
  52.10: the triage labels do little once nothing uses them [A1, A2, A3, A4, A5] (Table 9, App. D, p. 13).
- C7: CoTAC is not best at retrieving past evidence: OVO backward tracing is 46.22 against 48.80
  (HERMES) and 48.15 (CausalMem), with the widest gap on hallucination detection, 19.35 against
  26.34 and 27.42 [A2] (Table 11, App. G, pp. 14-15).

## Implementation notes

- Defaults: minimum / maximum trigger interval 0.25 / 8 s, warm-up 2 s, maximum deficit 784
  tokens, compression checked every 16 sampled frames (source: Table 4, Table 6, p. 11).
- Motion vectors are the list-0 (forward) ones only (source: App. A, p. 10).
- Extracted bits and motion vectors differ slightly across GPU models (source: App. A, p. 11).
- Code: https://github.com/Yinghao-Pro/CoTAC (source: footnote on p. 1).

## Limitations / open questions

- Weak on far-past retrieval and negative evidence; about 20 empirical hyperparameters; one
  pooled pose per frame can cancel the motion of several subjects (App. G, pp. 14-15).
- Each accuracy figure is one benchmark run (App. A, p. 11).
- Open question: how the triage behaves when the whole background scrolls, so that every
  macroblock moves, as in a scrolling game.

## Related

- related [[balazevic2024consolidation]]: keeps a long video in bounded memory by clustering
  activations per segment, in a model fine-tuned with that memory in place, where this trains
  nothing.
- related [[kim2024compressed]]: compressed memory for long context by learned compression,
  where this prunes by rules at inference.
- related [[bolya2023merging]]: token merging by similarity, training-free, within a frame.
- related [[ryoo2021tokenlearner]]: learns a few tokens per frame instead of triaging patches.
- related (our setting): for long-horizon game memory, the split into static (deduplicated by
  position) and moving (thinned along trajectories) content is the usable idea; a renderer or
  emulator could give sprite motion directly instead of codec vectors. Nothing here is tested on
  games or control.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

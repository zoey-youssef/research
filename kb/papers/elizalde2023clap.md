---
id: elizalde2023clap
title: "CLAP: Learning Audio Concepts From Natural Language Supervision"
authors: [Benjamin Elizalde, Soham Deshmukh, Mahmoud Al Ismail, Huaming Wang]
year: 2023
venue: ICASSP 2023 (arXiv v1 read)
url: https://arxiv.org/abs/2206.04769
arxiv: 2206.04769
doi: 10.1109/ICASSP49357.2023.10095889
pdf_sha256: 4850b5a6e5c00187b38e914513136c5277e9480f31e946e9a79def48ed606416
tags: [audio, language, contrastive, zero-shot, audio-classification, captions, clap]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# CLAP: Learning Audio Concepts From Natural Language Supervision

## TL;DR

CLIP-style contrastive training of an audio and a text encoder on 128k audio-caption pairs.
Zero-shot classification by audio-text cosine similarity beats earlier zero-shot results on sound
events (ESC-50 82.6%); it is weak on speech tasks.

## Problem

Audio classifiers tie recordings to a fixed set of class labels, so they need labelled data per
task and cannot predict unseen classes; self-supervised pre-training uses no semantic knowledge
from language (Sec. 1, p. 1).

## Method

### Setup

- Input: an audio clip as a log-mel spectrogram and a text. Output: embeddings of both in one
  space (Sec. 2.1, p. 2).
- Training data: 128,010 audio-text pairs (90,947 unique clips) from FSD50K (captions built from
  title and description), ClothoV2, AudioCaps and MACS (Sec. 3.1, p. 2, App. A, Table 4, p. 7).
- Evaluation: 16 downstream datasets in 8 domains: sound events, music, instruments, acoustic
  scenes, emotion, keywords, vocal sounds, speaker counting (Sec. 3.1, p. 3, Table 5, p. 8).

### Architecture and sizes

- Audio encoder: CNN14, 80.8M parameters, 2048-d output, pre-trained on AudioSet's 2M clips.
  Text encoder: BERT base uncased, 110M parameters, the 768-d [CLS] output, text capped at 100
  characters. Each gets a learned linear projection to 1024-d (Sec. 3.2, p. 3).
- Audio front end: 44.1 kHz, 64 mel bins over 50-8000 Hz, window 1024 and hop 320 (printed as
  "secs"), random 5 s crop or padding (Sec. 3.2, p. 3).

### Objective

- Symmetric cross-entropy over the batch's N×N similarity matrix, averaged over the audio and
  text directions, with a learned temperature initialised to 0.007 and scaled logits clipped at
  100 (Eq. 3, Eq. 4, p. 2, Sec. 3.2, p. 3).

### Training and compute

- 40 epochs with both encoders unfrozen; Adam at 1e-3, reduced 10x on plateau (patience 10);
  8 to 24 V100 16 GB GPUs (Sec. 3.2, p. 3).
- Batch size of the main model: not stated (the sweep's best is 256, Fig. 2, p. 8).
- Supervised uses: 1 or 3 fully connected layers on the frozen encoder (Adam 1e-3) or with the
  audio encoder fine-tuned (1e-4), 30 epochs, no grid search (Sec. 3.3, p. 3).

### Design choices

- Zero-shot by cosine similarity between the clip and each class prompt, softmax or sigmoid
  (Sec. 2.2, p. 2).
- Prompt "This is a sound of [class label]" (C7); other prompts for emotion, keywords and speaker
  counting (Sec. 3.3, p. 3).
- Unfreeze both encoders (C5).
- Batch size (C8); curated captions over noisy AudioSet titles (C9).

## Assumptions

- A1: The audio encoder starts from weights pre-trained with AudioSet class labels (Sec. 3.2,
  p. 3).
- A2: The training text is captions or descriptions that describe the acoustic content, mostly of
  sound events, scenes, actions and objects, with little about human speech (Sec. 4.2, p. 4,
  App. C.2, p. 8).
- A3: The downstream task is clip-level classification (Sec. 3.1, p. 3).
- A4: Zero-shot needs class names that can be put into a text prompt (Sec. 3.3, p. 3).

## Claims

- C1: Zero-shot CLAP beats the earlier zero-shot results on sound events: ESC-50 82.6% vs 69.4%,
  UrbanSound8K 73.24% vs 65.31%, FSD50K mAP 0.3024 vs 0.0302 [A1, A2, A3, A4]
  (Sec. 4.1, p. 4, Table 1, p. 3).
- C2: Zero-shot is above random on all downstream tasks but only slightly on some speech and
  music ones: CREMA-D 17.8% (random 16.7%), RAVDESS 16.0% (12.5%), Speech Commands 10.6% (8.3%),
  music genres 25.2% (10%) [A1, A2, A3, A4] (Sec. 4.1, p. 4, Table 1, p. 3).
- C3: With supervised training on top, CLAP sets the best result on 5 datasets: GTZAN
  music/speech 100%, GTZAN genres 91.3%, Mridangam stroke 97.94% and tonic 95.34%, Vocal Sound
  97.95% [A1, A2, A3] (Sec. 4.2, p. 4, Table 1, p. 3).
- C4: CLAP does better on sound event classification than on speech tasks such as emotion
  recognition and keyword spotting, more clearly zero-shot than supervised; the authors
  hypothesise the cause is captions with little human speech [A1, A2, A3, A4]
  (Sec. 4.2, p. 4, Table 1, p. 3).
- C5: Unfreezing both encoders in contrastive training is best (average zero-shot score over
  tasks 0.3265, ESC-50 82.6%) and freezing both worst (0.2809, 55.55%); unfreezing only the text
  encoder (0.3109, 76.31%) beats unfreezing only the audio encoder (0.2818, 64.15%)
  [A1, A2, A3, A4] (Sec. 4.3, p. 4, Table 2, p. 4).
- C6: CLAP can turn an audio encoder of choice into a zero-shot classifier (suggested from C5) [A1,
  A2, A3, A4] (Sec. 4.3, p. 4).
- C7: The zero-shot prompt matters: on ESC-50 accuracy goes from 78.6% ("i can hear ...") to
  82.6% ("this is a sound of ..."), with the bare label at 81.2% [A1, A2, A3, A4]
  (Sec. 4.4, p. 4, Table 3, p. 4).
- C8: Average zero-shot score rises with batch size from 32 to 256 and drops at 768, which the
  authors suggest may be an anomaly [A1, A2, A3, A4] (App. C.1, Fig. 2, p. 8).
- C9: Adding about 1.7M AudioSet pairs (text built from title and labels) lowers zero-shot
  results overall: ESC-50 82.6 to 67.15%, US8K 73.24 to 70.93%; only Speech Commands improves,
  10 to 15% [A1, A3, A4] (App. C.2, p. 8).
- C10: Zero-shot CLAP scores 100% on GTZAN music/speech, which the authors say beats even
  supervised models (best listed 99.2%) [A1, A2, A3, A4] (Sec. 4.1, p. 4, Table 1, p. 3).

## Implementation notes

- ESC-50 zero-shot uses the prompt "this is a sound of [class label]" (source: Sec. 3.3, p. 3,
  Table 3, p. 4).
- The window and hop of 1024 and 320 are samples, not seconds (source: assumption).

## Limitations / open questions

- No hyperparameter search in the supervised setups, for compute reasons (Sec. 3.3, p. 3).
- Good audio-text pairs are scarce; the authors see large noisy pair sets as the only scalable
  route, though their AudioSet try hurt (App. C.2, p. 8).
- Internal inconsistency: the text says CLAP trails the state of the art by at most 7% on the
  other tasks, but Table 1 gives TUT2017 74.63 vs 84.3 and RAVDESS 64.36 vs 81.82 (Sec. 4.2,
  p. 4, Table 1, p. 3).
- Internal inconsistency: the text says ESC-50 zero-shot beats AudioCLIP by 12 points; the table
  gives 82.6 vs 69.40, 13.2 points (Sec. 4.1, p. 4, Table 1, p. 3).
- Internal inconsistency: the "best supervised" FSD50K value 0.5859 is the fine-tuned one, below
  the frozen-encoder 0.5905 (Table 1, p. 3, Table 6, p. 9).
- Claim C6 is a suggestion from the freezing ablation; only CNN14 is tried as the audio encoder.
- The text calls the best prompt's ESC-50 gain 5%; in Table 3 it is 4 points (78.6 to 82.6),
  about 5% relative (Sec. 4.4, p. 4, Table 3, p. 4).
- Open question: how much of the zero-shot score comes from the AudioSet-supervised starting
  weights? There is no ablation from random audio weights.

## Related

- uses [[vaswani2017attention]]: the text encoder is BERT, a transformer.
- related [[chen2023beats]]: a self-supervised AudioSet encoder used with labels per task, where
  CLAP supervises with text.
- related [[girdhar2023imagebind]]: also classifies audio zero-shot against text, without any
  (audio, text) pairs.
- related (our setting, untested): zero-shot prompts could tag events in game audio without
  labels; captions of real-world sounds may transfer poorly to synthesised game sound.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

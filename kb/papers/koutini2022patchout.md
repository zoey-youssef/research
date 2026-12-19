---
id: koutini2022patchout
title: "Efficient Training of Audio Transformers with Patchout"
authors: [Khaled Koutini, Jan Schlüter, Hamid Eghbal-zadeh, Gerhard Widmer]
year: 2022
venue: Interspeech 2022 (arXiv v3 read)
url: https://arxiv.org/abs/2110.05069
arxiv: 2110.05069
doi: 10.21437/Interspeech.2022-227
pdf_sha256: 6b277d6927e03fcad5a69c1c9886e59f7d26b1b59e1d6eabb32a37edd58c9e4b
tags: [audio, transformer, spectrogram, audio-classification, audioset, patchout, training-efficiency, passt]
area: audio-representation
area2: training-tuning
status: read
read: 2026-12-19
---

# Efficient Training of Audio Transformers with Patchout

## TL;DR

Patchout drops random input patches (or whole time/frequency rows) while training a spectrogram
transformer. PaSST-S reaches AudioSet mAP 0.471 (AST 0.459) at about 4x the training speed and
under a quarter of the GPU memory per sample.

## Problem

Attention cost grows quadratically with sequence length, so audio transformers with overlapping
patches (AST) are expensive to train compared with CNNs; earlier efficiency methods often lose
accuracy (Abstract, Sec. 1, p. 1, Sec. 2.1, p. 2).

## Method

### Setup

- Input: log-mel spectrogram of mono 32 kHz audio, 25 ms window, 10 ms hop, 128 mel bands.
  Output: clip-level tags or a class (Sec. 3.1, p. 3).
- AudioSet: 1,893,693 training and 18,951 evaluation clips, 527 classes (Sec. 3, Sec. 3.1, p. 3).

### Architecture and sizes

- ViT-style: patches are projected, separate time and frequency positional encodings are added,
  Patchout removes patches, then a classification and a distillation token join the sequence; an
  MLP classifies the mean of the two (Fig. 2, Sec. 2, p. 2).
- Base: DeiT B at 384, pre-trained on ImageNet, 87M parameters; PaSST-L removes every other
  block, leaving 7 and 50M (Sec. 2.3.2, Sec. 3.2, p. 3).
- Training sequence length: 1190 without Patchout (B), 790 unstructured (U), 474 structured (S),
  254 structured with no overlap (S-N) (Table 1, p. 3).

### Objective

- Audio tagging and classification; the loss is not stated.

### Training and compute

- AdamW, weight decay 1e-4, maximum learning rate 1e-5, linear decay over epochs 50 to 100 to
  1e-7, then 20 more epochs of fine-tuning; 200k clips sampled per epoch with weights inverse to
  label frequency (Sec. 3.1, p. 3).
- Augmentation: two-level mix-up (waveforms and spectrograms), SpecAugment (up to 48 frequency
  bins and 192 time frames), time rolling, gain within ±7 dB (Sec. 3.3, p. 3).
- PaSST-S trains on one RTX 2080 Ti in 50 hours; S-L and S-N in about 25 hours
  (Sec. 4.1, pp. 3-4). Batch size: not stated.

### Design choices

- Patchout while training, the full sequence at inference; it also regularizes (Sec. 2.2, p. 2; C1).
- Structured (drop whole time frames or frequency bins) over unstructured (C1).
- Disentangled time and frequency encodings: shorter clips just crop the time encoding
  (Sec. 2, p. 2; C3).
- Fewer overlapping patches (N) or fewer blocks (L) for speed (C4).

## Assumptions

- A1: Training starts from an ImageNet-pre-trained vision transformer (Sec. 3.2, p. 3).
- A2: Sound events are spread out in time and frequency in a clip, so part of the patches still
  identifies them (Sec. 2.2, p. 2).
- A3: The tasks are clip-level tagging or classification (Sec. 3, p. 3, Sec. 4.2, p. 4).
- A4: Downstream models are fine-tuned from the AudioSet-pre-trained PaSST-S (Sec. 4.2, p. 4).

## Claims

- C1: On AudioSet (single models, authors' runs) mAP is 0.462 without Patchout, 0.466 with
  unstructured and 0.471 with structured Patchout; AST is 0.459 and the CNN 0.438
  [A1, A2, A3] (Sec. 4.1, p. 3, Table 1, p. 3).
- C2: PaSST-S trains about 4x faster than without Patchout (88.7 vs 23.1 spectrograms/s on a
  Titan RTX) with under 25% of the GPU memory per sample (0.513 vs 2.33), so it fits one consumer
  GPU [A1, A2, A3] (Sec. 4.1, p. 3, Table 1, p. 3).
- C3: PaSST-B reaches 0.462 against AST's 0.459, the only difference between them being the
  disentangled positional encoding [A1, A3] (Sec. 4.1, p. 4, Table 1, p. 3).
- C4: With Patchout, dropping patch overlap (S-N: 0.466, 184.2/s, 0.202 memory) or half the
  blocks (S-L: 0.459, 148.6/s, 0.311) still beats the CNN (0.438, 126.3/s, 0.213) on mAP and
  speed with similar memory [A1, A2, A3] (Sec. 4.1, pp. 3-4, Table 1, p. 3).
- C5: PaSST-S ensembles reach mAP 0.486 (2 models) to 0.496 (9), above AST's 0.485
  [A1, A2, A3] (Table 2, p. 4).
- C6: Fine-tuned PaSST beats the earlier state of the art: OpenMIC mAP 0.843 vs 0.831, ESC-50
  96.8 vs 95.6, DCASE20 scenes 76.3 (without Patchout) vs 73.7, FSD50K mAP 0.653 vs 0.558
  [A1, A2, A3, A4] (Sec. 4.2, p. 4, Table 3, p. 4).
- C7: Patchout in fine-tuning gives 2-4x speedups (up to 8x with S-N) and often better
  generalization, but lowers accuracy on DCASE20 (76.3 without, 75.6 with)
  [A1, A2, A3, A4] (Sec. 4.2, p. 4, Table 3, p. 4).
- C8: Removing overlap (S-N) is better than removing depth (S-L) for fine-tuning: faster, and
  higher on ESC-50, DCASE20 and FSD50K, though not on OpenMIC (0.840 vs 0.841)
  [A1, A2, A3, A4] (Sec. 4.2, p. 4, Table 3, p. 4).

## Implementation notes

- For AudioSet training the number of patches dropped is not stated; the sequence lengths imply
  about 400 (U) and 716 (S) of 1190 (source: assumption, from Table 1, p. 3).
- In fine-tuning with Patchout, roughly half of the input sequence is removed at random (source:
  Sec. 4.2, p. 4).
- The base model's patch stride is 10, and S-N's 16 means no overlap (source: Sec. 4.1, Table 2,
  p. 4; the stride 10 for the base is the reader's inference).
- Code and pre-trained models at the authors' repository, not inspected (source: footnote 1,
  p. 1).

## Limitations / open questions

- Patchout lowers DCASE20 accuracy (Sec. 4.2, p. 4).
- Speed and memory are for training; inference uses the full sequence (Sec. 2.2, p. 2).
- Table 2 prints two "AST (Ensemble-M)" rows, 0.475 and 0.485 (Table 2, p. 4).
- The text says -N does better than -L; OpenMIC in Table 3 is the exception (Sec. 4.2, p. 4).
- Open question: no result from scratch, so it is unknown how much Patchout helps without
  ImageNet weights.

## Related

- extends [[gong2021ast]]: adds Patchout and disentangled positional encodings to AST's
  spectrogram transformer.
- related [[huang2022masked]]: also drops spectrogram patches in training, there as
  self-supervised masking.
- related [[chen2023beats]]: reports ensembles above PaSST's on AudioSet.
- related [[elizalde2023clap]]: its results table takes this paper's 0.471 as the supervised
  AudioSet benchmark.
- related (our setting, untested): dropping input patches in training is a cheap option if we
  train an audio transformer on small hardware; the speed gain does not apply at inference.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

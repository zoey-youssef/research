---
id: zhang2024speechtokenizer
title: "SpeechTokenizer: Unified Speech Tokenizer for Speech Language Models"
authors: [Xin Zhang, Dong Zhang, Shimin Li, Yaqian Zhou, Xipeng Qiu]
year: 2024
venue: ICLR 2024
url: https://arxiv.org/abs/2308.16692
arxiv: 2308.16692
doi:
pdf_sha256: c6b661ac5ac00948ff2d116a77e52e12e369717fd40fb67332b7e48c16534d8e
tags: [audio, speech, tokenizer, rvq, semantic-tokens, acoustic-tokens, distillation, text-to-speech, benchmark]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# SpeechTokenizer: Unified Speech Tokenizer for Speech Language Models

## TL;DR

An RVQ speech codec whose first quantizer is distilled towards HuBERT, so layer 1 holds content and
layers 2-8 the rest. It reconstructs about as well as EnCodec, and a two-part language model on its
tokens beats VALL-E at zero-shot TTS (WER 6.5 vs 7.9, speaker similarity 0.84 vs 0.75).

## Problem

Speech language models use semantic tokens (content, poor audio quality), acoustic tokens (quality,
weak alignment with text) or a slower multi-stage hierarchy of both; neither token kind was designed
for language modelling, and no benchmark measured their suitability (Sec. 1, pp. 1-2).

## Method

### Setup

- 16 kHz speech; tokenizer trained on LibriSpeech with random 3 s crops (Sec. 4.1, p. 6).
- SLMTokBench: text alignment is a mutual-information estimate and WER from a 2-layer 1024-unit BLSTM
  with CTC on the tokens (trained on LibriSpeech train-clean-100, 200k steps, batch 32, lr 1e-4);
  information preservation is Whisper WER and WavLM speaker similarity of resynthesised speech on 300
  LibriSpeech test samples (Sec. 2.1, Sec. 2.2, p. 3).

### Architecture and sizes

- EnCodec's convolutional encoder-decoder with the encoder's LSTM replaced by a two-layer BiLSTM; C =
  32, 4 blocks, strides (2, 4, 5, 8), so 320x downsampling (Sec. 3.1, p. 4; App. D, p. 16).
- RVQ of 8 quantizers (Fig. 2, p. 4; Sec. 3.4, p. 6); EMA codebook updates with decay 0.99 and
  dead-code replacement (App. D, p. 16). Codebook size: not stated.
- Semantic teacher HuBERT, on the first quantizer only (Sec. 3.2, p. 4).
- USLM: an autoregressive model for layer-1 tokens from phonemes and a non-autoregressive one for
  layers 2-8 given an acoustic prompt; each 12-layer, 16 heads, width 1024, FFN 4096 (Sec. 3.4, p. 6;
  Sec. 4.1, p. 6).

### Objective

- L1 waveform, mel L1 + L2 at scales 2^5 to 2^11, hinge adversarial and feature-matching losses
  (MS-STFT, multi-period and multi-scale discriminators), commitment loss, plus a distillation loss;
  the weights are not stated (Sec. 3.3, p. 5).
- Distillation, one of: cosine similarity per feature dimension over all timesteps to HuBERT layer 9
  or the all-layer average, or cross-entropy to HuBERT units (Sec. 3.2, pp. 4-5).

### Training and compute

- Tokenizer: 2 A800 GPUs, 20 epochs, max learning rate 4e-4, batch 20 per GPU (Sec. 4.1, p. 6).
- USLM: English Multilingual LibriSpeech (44K h), 3-14 s clips; 8 A800, 500k steps, lr 5e-4, batch
  7,500 (AR) and 5,000 (NAR) tokens per GPU (Sec. 4.1, p. 6).

### Design choices

- Distil only the first quantizer and let the residuals carry the rest (Sec. 3.2, p. 4): C3, C6.
- Continuous teacher representations over HuBERT units: C5.
- Per-dimension ("D-axis") cosine loss over the usual per-timestep one: C9.
- BiLSTM over LSTM: C10.

## Assumptions

- A1: 16 kHz English speech; the tokenizer is trained on LibriSpeech only (Sec. 4.1, p. 6).
- A2: A HuBERT teacher that carries the content information is available for the language
  (Sec. 3.2, p. 4).
- A3: Non-causal encoding: a bidirectional LSTM in the encoder (reader's inference, Sec. 3.1, p. 4).
- A4: The EnCodec baseline is the released 24 kHz 6 kbps model, not retrained on the same data
  (Sec. 4.1, p. 6).
- A5: Content is measured by ASR word error and speaker identity by WavLM-TDNN similarity
  (Sec. 2.2, p. 3).

## Claims

- C1: Semantic and acoustic tokens trade off: HuBERT L9 units give MI 31.2 and downstream WER 9.88 but
  resynthesis WER 16.26 and speaker similarity 0.77; EnCodec's 8 layers give WER 5.11 and similarity
  0.98 but MI 23.6 and downstream WER 30.91 (its first layer: 16.5, 61.52) [A4, A5]
  (Table 3, p. 8, Sec. 2.3, p. 4).
- C2: Reconstruction on 300 LibriSpeech test samples: SpeechTokenizer WER 5.04, ViSQOL 4.30, MUSHRA
  90.55, against EnCodec's 5.11, 4.37, 79.86 (reference WER 4.58, MUSHRA 91.46) [A1, A4, A5]
  (Table 2, p. 7).
- C3: With the HuBERT-average teacher, the first layer is text-aligned (MI 30.9, downstream WER 15.58,
  against EnCodec layer 1's 16.5 and 61.52), and alone it resynthesises content (WER 9.57) with low
  speaker similarity (0.74); all 8 layers give WER 5.04 and similarity 0.97 [A1, A2, A4, A5]
  (Table 3, p. 8).
- C4: Zero-shot TTS on VCTK with 3 s prompts: USLM on SpeechTokenizer beats VALL-E on EnCodec in WER
  (6.5 vs 7.9), speaker similarity (0.84 vs 0.75), MOS (3.63 vs 3.08) and similarity MOS (3.45 vs 3.31)
  [A1, A2, A5] (Table 4, p. 8).
- C5: As teacher, HuBERT layer 9 beats HuBERT units on every benchmark measure; against the all-layer
  average it aligns better with text (first-layer MI 32.9 vs 30.9, WER 12.68 vs 15.58) but
  resynthesises worse (14.17 vs 9.57 from layer 1) [A1, A2, A5] (Table 3, p. 8, Sec. 5.1, p. 8).
- C6: Voice conversion by taking layer 1 from the source and layers 2 to n from a reference: speaker
  similarity rises 0.72, 0.80, 0.82 for n = 2, 4, 8 while WER rises 2.6, 11.7, 35.4 [A1, A5]
  (Table 5, p. 9).
- C7: Time-pooled layer-1 outputs do not cluster by speaker in t-SNE, while the sum of layers 2-8
  does (5 VCTK speakers, 10 utterances each) [A1] (Fig. 3, p. 9, Sec. 5.2, p. 9).
- C8: Phone-normalised mutual information on TIMIT: 0.71 for SpeechTokenizer layer 1, 0.43 for HuBERT
  units, 0.28 for EnCodec layer 1; over 600 of EnCodec's first-layer codes are never used on speech
  [A1, A2, A4] (Table 8, p. 18, App. F, p. 18).
- C9: The per-dimension distillation loss beats the per-timestep one (first-layer MI 30.9 vs 26.65,
  downstream WER 15.58 vs 21.10, resynthesis WER 9.57 vs 10.75) [A1, A2, A5] (Table 7, p. 15).
- C10: A BiLSTM encoder improves text alignment over an LSTM (first-layer MI 30.9 vs 27.60, downstream
  WER 15.58 vs 20.71), with slightly worse first-layer resynthesis WER (9.57 vs 9.06) [A1, A2, A3]
  (Table 6, p. 14).
- C11: Applied unchanged to German and Chinese, layer 1 keeps content while losing timbre and prosody
  and all 8 layers sound close to the original (qualitative, demo samples) [A2] (App. G, p. 19).

## Implementation notes

- 16000 / 320 = 50 tokens/s per quantizer, 400 tokens/s over 8 (source: assumption, reader's
  arithmetic from App. D, p. 16).
- The reconstruction row of Table 2 (WER 5.04) matches the HuBERT-average teacher in Table 3, so that
  is presumably the headline model (source: assumption).
- Code and models: https://github.com/ZhangXInFD/SpeechTokenizer/ (source: Abstract, p. 1).

## Limitations / open questions

- The paper states no limitations section.
- Layers 2-8 are not free of content, or swapping them in would not damage WER (C6); the split is
  partial (reader's observation).
- Appendix A calls the estimator a vCLUB upper bound and also an unbiased estimate of MI, so MI values
  compare tokenizers rather than measure MI (reader's observation) (App. A, p. 13).
- The baselines differ in sampling rate and training data (A4).
- Open question: what the hierarchy does for non-speech audio; nothing outside speech is tested.

## Related

- uses [[defossez2023encodec]]: the codec architecture and the baseline.
- uses [[hsu2021hubert]]: the semantic teacher.
- uses [[yang2023hificodec]]: the set of discriminators.
- related [[zeghidour2022soundstream]]: the RVQ-GAN codec family.
- related [[borsos2023audiolm]]: keeps semantic and acoustic tokens separate, the design this merges.
- related [[wu2024overview]]: surveys it (its C6 names the layer-9 teacher; see C5 for the choices).
- related [[guo2025discrete]]: review of speech tokens including this kind.
- related [[defossez2024moshi]]: Mimi also distils semantic features into a first quantizer.
- related (our setting): none concrete (untested): it is speech-only and non-causal, and our games
  carry little speech. The transferable idea, distilling a meaningful teacher into one codebook, would
  need a game-sound teacher.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: agostinelli2023musiclm
title: "MusicLM: Generating Music From Text"
authors: [Andrea Agostinelli, Timo I. Denk, Zalán Borsos, Jesse Engel, Mauro Verzetti, Antoine Caillon, Qingqing Huang, Aren Jansen, Adam Roberts, Marco Tagliasacchi, Matt Sharifi, Neil Zeghidour, Christian Frank]
year: 2023
venue: arXiv preprint
url: https://arxiv.org/abs/2301.11325
arxiv: 2301.11325
doi:
pdf_sha256: eed4bb48c6da86c176b157d0588ae9a2b3cced8d6fd7d267b3ecb35c9f5a2008
tags: [audio, music, text-to-audio, audio-language-model, semantic-tokens, acoustic-tokens, joint-embedding, memorization]
area: audio-representation
area2:
status: read
read: 2026-12-19
---

# MusicLM: Generating Music From Text

## TL;DR

AudioLM's semantic then coarse/fine acoustic token stages, conditioned on MuLan music-text
embedding tokens (audio side in training, text side at inference), so training needs no captions.
Beats Riffusion and Mubert on MusicCaps (KLD 1.01; 312 listener wins vs 158 and 97).

## Problem

Text-to-audio systems handled simple scenes over a few seconds, not long music with structure and
several stems, and paired music-text data is scarce (Sec. 1, p. 1). AudioLM gave long coherent audio
but no text conditioning (Sec. 2.2, p. 3).

## Method

### Setup

- Input: a text description (optionally also a hummed, sung, whistled or played melody); output:
  24 kHz mono music (Sec. 3.1, p. 4; Sec. 6, p. 8).
- Training is on audio only: the MuLan audio embedding of the target stands in for text, and the MuLan
  text embedding replaces it at inference (Sec. 1, p. 2; Sec. 4.2, p. 5; Fig. 2, p. 5).
- MusicCaps, released with the paper: 5,521 clips of 10 s from AudioSet with captions and aspect
  lists by ten musicians; a genre-balanced subset of 1,000 (Sec. 4.3, p. 5; App. A, p. 12).

### Architecture and sizes

- Acoustic tokens: SoundStream at 24 kHz, stride 480 (50 Hz), RVQ of 12 quantizers with 1024
  entries: 6 kbps, 600 tokens/s (Sec. 3.1, p. 4).
- Semantic tokens: 7th layer of a 600M-parameter w2v-BERT, k-means with 1024 clusters, 25 tokens/s
  (Sec. 3.1, p. 4).
- Conditioning: MuLan (128-dim joint embedding; ResNet-50 audio tower, BERT text tower), averaged
  over 10 s windows with 1 s stride and quantized by RVQ (12 x 1024) into 12 tokens (Sec. 2.5, p. 3;
  Sec. 3.1, p. 4).
- Stages, each a separate decoder-only Transformer: semantic p(S | S past, M), then acoustic
  conditioned on S and the MuLan tokens M, split into coarse (first 4 RVQ levels) and fine (other 8)
  (Sec. 3.2, p. 4). Each: 24 layers, 16 heads, width 1024, FFN 4096, dropout 0.1, relative positions,
  430M parameters (Sec. 4.1, p. 5).

### Objective

- Stage objectives are autoregressive modelling of the token sequences (Sec. 3.2, p. 4); the losses of
  the pre-trained tokenizers are shown only as labels (Fig. 1, p. 4).

### Training and compute

- SoundStream and w2v-BERT are trained on FMA; the token models on 5M clips, 280k h of 24 kHz music
  (Sec. 4.2, p. 5). MuLan is pre-trained and frozen (Sec. 2.5, p. 3).
- Crops: 30 s semantic, 10 s coarse acoustic, 3 s fine acoustic (Sec. 4.2, p. 5).
- Sampling temperatures: 1.0 semantic, 0.95 coarse, 0.4 fine, picked by ear (Sec. 4.2, p. 5).
- Steps, batch size, hardware and wall-clock: not stated.

### Design choices

- MuLan audio tokens in training instead of captions, to scale data and tolerate noisy text
  (Sec. 3.1, p. 4).
- Quantizing the MuLan embedding, so conditioning and audio share a discrete representation
  (Sec. 3.1, p. 4).
- Separate semantic stage: C3.
- SoundStream as codec, for 24 kHz music at 6 kbps (Sec. 2.1, p. 2).

## Assumptions

- A1: Conditioning comes from a frozen MuLan that embeds music and text in a shared space, so audio
  embeddings can stand in for text embeddings (Sec. 3.1, p. 4).
- A2: Training data is music: 280k h for the token models, FMA for SoundStream and w2v-BERT
  (Sec. 4.2, p. 5).
- A3: Evaluation is on MusicCaps (10 s clips, expert captions); the listening test uses its
  genre-balanced 1k subset (Sec. 4.3, p. 5, Sec. 4.4, p. 6).
- A4: A separate melody embedding model, trained on pairs of audio with matching melodies and
  different acoustics, supplies the melody conditioning (Sec. 6, p. 8).

## Claims

- C1: On MusicCaps MusicLM has FAD_Trill 0.44, FAD_VGG 4.0, KLD 1.01 and MCC 0.51, against Riffusion's
  0.76, 13.4, 1.19, 0.34 and Mubert's 0.45, 9.6, 1.58, 0.32 (lower FAD and KLD, higher MCC better)
  [A1, A2, A3] (Table 1, p. 7).
- C2: In pairwise listening for text match (audio quality to be ignored; 1200 ratings, 600 per source),
  wins were MusicCaps reference 472, MusicLM 312, Riffusion 158, Mubert 97; MusicLM beat the reference
  in 27% of its comparisons with it [A1, A2, A3] (Table 1, p. 7, App. B, p. 14, Fig. 8, p. 15).
- C3: Without the semantic stage (MuLan tokens to coarse acoustic tokens directly) FAD stays
  comparable (Trill 0.42, VGG 4.0) but KLD worsens from 1.01 to 1.05 and MCC from 0.51 to 0.49, with
  degraded long-term structure by ear [A1, A2, A3] (Sec. 5, p. 7).
- C4: Exact copies are rare: with up to a 10 s semantic prompt and greedy 5 s continuation, fewer than
  0.2% of training examples are reproduced token for token [A1, A2] (Sec. 5, p. 7, Fig. 3, p. 8).
- C5: Approximate matches of semantic tokens (histogram optimal-transport cost threshold 0.85, under
  0.01% false positives on permuted pairs) occur even with no prompt and grow with prompt length; the
  lowest-cost matches are low-diversity sequences (1.0 bits of token entropy against 4.6 on average) [A1, A2] (Sec. 4.4, p. 6, Sec. 5, p. 7, Fig. 3, p. 8).
- C6: With text and semantic tokens fixed, resampled acoustic tokens keep genre, rhythm and part of
  the melody but vary acoustics and sometimes instruments; with only text fixed, melody and rhythm
  vary much more (qualitative) [A1, A2] (Sec. 5, p. 7).
- C7: Generating in 15 s steps with 15 s of prefix gives music that stays coherent over several
  minutes, and changing the text every 15 s gives tempo-consistent transitions (qualitative) [A1, A2]
  (Sec. 6, p. 8).
- C8: Adding tokens from a melody embedding to the MuLan tokens generates music that follows an input
  melody in the style of the text (qualitative; no metric reported) [A1, A2, A4] (Sec. 6, p. 8).

## Implementation notes

- Token rates per second: 25 semantic, 200 coarse and 400 fine acoustic (source: assumption,
  reader's arithmetic from Sec. 3.1 and Sec. 3.2).
- Melody model: ViT of 12 layers, 6 heads, width 512, FFN 1024 on mel frames, semi-hard triplet loss,
  192-dim embedding per 4 s; in training three embeddings at 3 s hop from 10 s, RVQ of 24 x 512
  (source: App. C, p. 15).
- No models are released; only MusicCaps is (source: Sec. 8, p. 8).

## Limitations / open questions

- Negations and temporal ordering in captions are not followed, inherited from MuLan (Sec. 7, p. 8).
- MCC is computed with MuLan, which also conditions the model, so it favours MusicLM (Sec. 7, p. 8).
- Lyrics, vocal quality, song structure and higher sample rates are future work (Sec. 7, p. 8).
- Inconsistency: Sec. 8 says about 1% of examples had an approximate match, which matches Fig. 3 only
  at zero prompt length; with 5-10 s prompts Fig. 3 shows above 10% (Sec. 8, p. 8, Fig. 3, p. 8).
- Inconsistency: App. B gives 600 comparisons per source, while Fig. 8's caption gives N = 1200 for the
  "All" column (App. B, p. 14, Fig. 8, p. 15).
- Its account of AudioGen says AudioGen predicts EnCodec codes; [[kreuk2023audiogen]] describes its
  own SoundStream-style codec (Sec. 2.3, p. 3).
- Open question: how C1's FAD compares once Mubert's and Riffusion's training data are matched; neither
  baseline was retrained.

## Related

- extends [[borsos2023audiolm]]: AudioLM's stages plus MuLan conditioning.
- uses [[zeghidour2022soundstream]]: acoustic tokens.
- uses [[chung2021w2vbert]]: semantic tokens.
- related [[kreuk2023audiogen]]: text-to-audio by one autoregressive stage with a T5 text encoder.
- related [[mousavi2025discrete]]: compares tokenizers for text-to-music on MusicCaps (its C15).
- related (our setting): untested, reader's view. None concrete: our agents do not generate music. The
  one loosely useful idea is that low-rate semantic tokens (25 Hz) carry long-term structure.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: singh2022illiterate
title: Illiterate DALL-E Learns to Compose
authors: [Gautam Singh, Fei Deng, Sungjin Ahn]
year: 2022
venue: ICLR 2022
url: https://arxiv.org/abs/2110.11405
arxiv: 2110.11405
doi:
pdf_sha256: b272aec830584ca752487455792fc586adef5f9618afec618f447965531b3d93
tags: [slate, slot-attention, object-centric, transformer-decoder, discrete-vae, compositional-generation, systematic-generalization]
area: object-centric
area2: representation-learning
status: read
read: 2026-12-08
---

# Illiterate DALL-E Learns to Compose

Version read: arXiv v3 (14 Mar 2022), 46 pages including the appendices. The model is SLATE.

## TL;DR

SLATE replaces Slot Attention's pixel-mixture decoder with an autoregressive transformer over discrete
patch tokens. On 7 image datasets (64-128 px) slot recombinations get lower FID than the mixture
baseline on all 7; reconstruction MSE is mixed (4 better, 3 worse); segmentation is judged by eye.

## Problem

Slot autoencoders learn composable parts without text, but their pixel-mixture decoders compose
novel images badly. The paper names two causes: a "slot-decoding dilemma" (a weak decoder is needed
to get slots to bind to objects, and then blurs detail) and pixel independence (each slot's colour
and mask ignore the other slots and pixels, so recombined slots just superpose) (Sec. 2.2, p. 3).
DALL-E composes well but needs text-image pairs (Sec. 2.3, p. 4).

## Method

### Setup

- Input: single images, no supervision or annotations. Output: N slots with attention maps, and a
  reconstructed or newly composed image (Sec. 3, p. 4; Sec. 5, p. 6).
- Seven datasets: 3D Shapes, CLEVR-Mirror (the authors' CLEVR with a mirror; "CLEVR" below),
  Shapestacks, Bitmoji, Textured-MNIST, CelebA, CLEVRTex (Sec. 5, p. 6, App. F, p. 46).

### Architecture and sizes

- A discrete VAE (dVAE) turns each 4x4 patch into one of V classes; image sizes 64, 96 or 128 px
  give 256, 576 or 1024 tokens (App. A.2, p. 16, Table 7-8, p. 20).
- Encoder: token embedding plus learned position embedding, then Slot Attention over the tokens
  (Sec. 3, p. 4). For Textured-MNIST, CelebA and CLEVRTex, a CNN of five 3x3 stride-1 layers of 192
  channels first mixes the token embeddings (App. A.3, Table 3, pp. 16-17).
- Decoder: an Image-GPT-style transformer predicts the token sequence in raster order, conditioned
  on the slots; the dVAE decoder renders the tokens (Sec. 3, pp. 4-5, Fig. 8, p. 16).
- Sizes per dataset (3D Shapes / CLEVR / Shapestacks / Bitmoji / TexMNIST / CelebA / CLEVRTex):
  vocabulary 1024 for 3D Shapes, 4096 otherwise; transformer layers and heads 4 / 8 / 8 / 8 / 4 /
  8 / 8; hidden and slot size 192; slots 3 / 12 / 12 / 8 / 4 / 4 / 12; Slot Attention iterations
  3 / 7 / 7 / 3 / 3 / 3 / 3; slot heads 1, except 4 for Bitmoji (Table 7-8, p. 20).
- Multi-headed Slot Attention (the paper's extension): attention softmax over both slots and heads,
  head results concatenated and projected before the usual GRU and MLP update (App. A.4,
  pp. 17-18).

### Objective

- L = L_ST + L_dVAE, summed with no stated weights, all modules trained jointly: L_ST is the
  cross-entropy of each token given the preceding tokens and the slots; L_dVAE is the squared error
  of patches decoded from relaxed-categorical samples (Sec. 3, pp. 4-5).
- No KL term in the dVAE (beta = 0) (App. A.2, p. 16).

### Training and compute

- Training images (same dataset order): 400K / 200K / 230K / 100K / 175K / 140K / 35K; batch 50;
  peak learning rate 1e-4 (3D Shapes, Bitmoji) or 3e-4; dVAE learning rate 3e-4 without warm-up;
  dVAE temperature 1.0 to 0.1 over 30K steps; dropout 0.1 (Table 7-8, pp. 19-20).
- Slot encoder, transformer and embeddings: linear warm-up over 30K steps, then halve the rate when
  validation loss does not fall for 8 epochs (App. C, p. 20).
- GPU memory and wall clock (same order): 8 GB 11 h; 64 GB 5 days; 14 GB 5 days; 64 GB 3.5 days;
  8 GB 16 h; 64 GB 3 days; 64 GB 3.5 days (Table 7-8, p. 20). Training steps and GPU model are not
  stated.

### Design choices

- A transformer decoder with no built-in scene-composition bias, so slots and pixels interact
  (Sec. 3, p. 4; ablation C10).
- dVAE rather than VQ-VAE: only a reconstruction loss is needed, and DALL-E uses it (App. A.2,
  p. 16).
- Discrete tokens as the Slot Attention input (C10); a CNN over them for textured data (App. A.3,
  p. 16, no ablation reported).
- Dropping the dVAE KL term (C13).
- Multi-headed Slot Attention for complex shapes (C11).
- Visual concept library for composing: K-means over training-set slots (cosine similarity, or IoU
  of attention maps when position matters), one slot drawn per cluster as a "slot prompt"
  (Sec. 3.1, p. 5, App. F, p. 46).

## Assumptions

- A1: Training uses static images only, with no text or annotations; slots come from
  reconstruction (Sec. 5, p. 6, Sec. 3, p. 4).
- A2: The datasets are the paper's seven (mostly rendered or cartoon scenes plus CelebA faces) at
  64-128 px, with 35K-400K training images each (Sec. 5, p. 6, Table 7-8, p. 20).
- A3: The baseline is a Slot Attention encoder with a pixel-mixture (spatial broadcast) decoder,
  not other object-centric decoders (Sec. 5, p. 6, App. E.1, p. 36).
- A4: Composed images come from slot prompts built from a K-means concept library, with
  hand-chosen placement rules for CLEVR, CLEVRTex (minimum distance) and Shapestacks (tower)
  (Sec. 5.1, p. 6, App. F, p. 46).
- A5: The decoder has been trained on a sufficiently diverse set of images to learn the rules of
  composition (Sec. 3, p. 4).
- A6: SLATE's slots attend to 4x4-pixel patch tokens from a jointly trained dVAE (Sec. 3, p. 4,
  App. A.2, p. 16).

## Claims

- C1: Replacing the pixel-mixture decoder by a slot-conditioned Image-GPT decoder greatly improves
  in-distribution and zero-shot (out-of-distribution) image generation while giving qualitatively
  comparable or better slot-attention structure, on the paper's 64-128 px image datasets [A1, A2,
  A3, A5, A6] (Abstract, p. 1, Sec. 6, p. 9).
- C2: Compositional generation, FID over 40000 generated prompts per dataset, mixture baseline vs
  SLATE (and share of human votes for SLATE): 3D Shapes 44.14 vs 36.75 (50.36%), CLEVR 63.76 vs
  41.62 (84.66%), Shapestacks 155.74 vs 51.27 (78.00%), Bitmoji 71.43 vs 15.83 (95.06%), TexMNIST
  245.09 vs 64.15 (84.28%), CelebA 179.07 vs 62.72 (97.34%), CLEVRTex 195.82 vs 93.76 (99.02%);
  the FID gain is much larger on the visually complex datasets than on CLEVR and 3D Shapes
  [A1, A2, A3, A4, A5, A6] (Table 1a, p. 6, Sec. 5.1, pp. 6-7).
- C3: A CNN discriminator trained to tell real from composed images (4000 steps) converges more
  slowly against SLATE's compositions than against the baseline's, which the authors read as more
  realistic generations; by eye, the curves nearly coincide on CLEVRTex and are close on CLEVR [A1, A2, A3, A4, A5, A6] (Fig. 2, p. 7, Sec. 5.1, p. 6).
- C4: Reconstruction on held-out images, MSE baseline vs SLATE: 3D Shapes 47.94 vs 71.79, CLEVR
  29.59 vs 49.95, CelebA 722.62 vs 1047.65 (baseline better); Shapestacks 233.72 vs 111.86,
  Bitmoji 388.72 vs 261.10, TexMNIST 295.20 vs 149.02, CLEVRTex 526.17 vs 498.39 (SLATE better).
  SLATE does not directly minimise pixel MSE [A1, A2, A3, A5, A6] (Table 1b, p. 6, Sec. 5.2, p. 8).
- C5: Reconstruction FID is lower for SLATE on all seven datasets, with a gain that grows with
  visual complexity; SLATE vs baseline: 58.59 vs 58.84 (3D Shapes, near tie), 37.42 vs 55.95,
  30.22 vs 139.72, 11.89 vs 67.66, 55.00 vs 179.95, 34.22 vs 161.25, 58.91 vs 193.04 (CLEVR,
  Shapestacks, Bitmoji, TexMNIST, CelebA, CLEVRTex) [A1, A2, A3, A5, A6] (Table 1b, p. 6, Sec. 5.2, p. 8).
- C6: Out-of-distribution slot recombinations, FID baseline vs SLATE: two towers in Shapestacks
  (trained on one) 172.82 vs 82.38; CLEVR with fewer or more objects than in training (3-6 seen)
  62.44 vs 43.77; Bitmoji hair and face from opposite genders (500 images annotated, 1600 prompts)
  81.66 vs 22.75 [A1, A2, A3, A4, A5, A6] (Table 2, p. 9, Sec. 5.3, p. 9, Fig. 5, p. 8).
- C7: By eye, SLATE's slot attention maps are comparable to the baseline's and clearly better on
  textured images (the baseline merges black hair with a black background in CelebA and fails to
  segment the TexMNIST digit); being over tokens, they are patch-level and may look coarser. No
  segmentation score is reported [A1, A2, A3, A6] (Sec. 5.1, p. 7, Fig. 4, p. 8).
- C8: Mixture decoders suffer a capacity trade-off: swapping the spatial broadcast decoder for a
  powerful CNN makes slots capture several objects, sometimes the whole scene; the authors say the
  transformer decoder removes this trade-off [A1, A2, A3] (Sec. 2.2, p. 3, App. E.1, Fig. 24,
  pp. 36-37).
- C9: Mixture decoders have a colour bias in object discovery on visually complex images: a
  many-coloured object may be split across slots and similarly coloured ones merged; SLATE is more
  robust to it (qualitative, CelebA and TexMNIST) [A1, A2, A3, A6] (App. E.2, pp. 38-39,
  Fig. 30-32, pp. 42-44).
- C10: Ablation on 3D Shapes, compositional-generation FID: SLATE (token input, transformer
  decoder) 36.75; CNN input, transformer decoder 32.07; token input, mixture decoder 174.83; CNN
  input, mixture decoder (baseline) 44.14. The authors conclude the transformer decoder drives
  generation quality; attention maps suggest the token input helps object discovery with it
  [A1, A2, A3, A4, A5, A6] (Table 6, p. 19, App. A.5, p. 19, Fig. 33, p. 45).
- C11: Bitmoji reconstruction MSE: SLATE with 1 slot head and 8 slots 391.15, 1 head and 15 slots
  371.05, 4 heads and 8 slots 136.29; the mixture-decoder baseline gains nothing from heads (394.5
  with 1, 410.1 with 4, 8 slots), its bottleneck being the weak decoder [A1, A2, A3, A6]
  (Table 4-5, p. 18, App. A.4, p. 18).
- C12: Multiple slot heads can hurt disentanglement on datasets with simple objects, with one slot
  collecting several objects; the authors use 1 head on 3D Shapes, CLEVR and Shapestacks [A1, A2,
  A6] (App. A.4, pp. 18-19).
- C13: dVAE training was more stable with a KL coefficient of 0.04 or smaller, including 0, so the
  KL term was dropped [A6] (App. A.2, p. 16).
- C14: Recombining slots, SLATE renders global effects consistently where the mixture decoder does
  not, e.g. shadows in 3D Shapes that match the newly chosen object, and clearer mirror
  reflections in CLEVR (qualitative) [A1, A2, A3, A4, A5, A6] (Sec. 5.1, pp. 7-8, Fig. 5, p. 8).

## Implementation notes

- The tokens fed to Slot Attention are sampled from the dVAE encoder's categorical distribution;
  reconstruction takes the transformer's argmax token at each step (source: Sec. 3, p. 4).
- Attention dropout 0.1 in the transformer and dropout 0.1 after adding the position embedding
  (source: App. C, p. 19).
- The dVAE encoder/decoder layers, the transformer FFN width and the optimiser are not stated
  (source: App. C, pp. 19-20); take them from the code linked in footnote 1, not consulted here
  (source: p. 1, footnote 1).
- The baseline's slot count, iterations and training schedule are not stated; this reader would
  match them to Table 7-8 (source: assumption).
- The CLEVR and Shapestacks position library assigns each slot to the cell of a G x G grid with
  the highest IoU with its attention map (source: App. F, Fig. 34, p. 46); G is not stated.

## Limitations / open questions

- Patch-level slot attention gives coarser segments than attention over full-resolution CNN
  features (Sec. 5.1, p. 7).
- The current model's images are not realistic enough to deceive people (Ethics statement, p. 10).
- Future work: online or non-parametric concept clustering and a slot-level prior for sampling
  scenes (Sec. 6, p. 9).
- No ARI, mBO or other segmentation metric, no seeds or error bars on the table numbers, and no
  protocol for the human study (number of raters and images) are given (Table 1, p. 6).
- Table 1b gives SLATE's Bitmoji MSE as 261.10, while Table 4 gives 136.29 for 4 heads and 8
  slots, the setting Table 7 lists for Bitmoji (Table 1b, p. 6, Table 4, p. 18, Table 7, p. 20).
- Open question: generation uses one autoregressive transformer step per token (up to 1024), so the
  cost of decoding is much higher than a mixture decoder's; the paper measures neither.
- Open question: how SLATE's slots would behave on game frames with many tiny sprites is untested;
  one 4x4 token can hold more than one small object.

## Related

- extends [[locatello2020slot]]: keeps the Slot Attention encoder, swaps the spatial broadcast
  mixture decoder for a slot-conditioned transformer over dVAE tokens
- related [[chang2022object]]: trains SLATE with implicit differentiation of Slot Attention and
  reports lower FID and MSE than vanilla SLATE
- related [[jia2023improving]]: with its BO-QSA slots, the mixture decoder segments synthetic data
  better than the transformer decoder
- related [[seitzer2023bridging]]: measures SLATE as a baseline; on real images it does not beat
  K-Means on DINO features
- related [[yoon2023investigation]]: compares pretrained SLATE slots with other representations for
  RL

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

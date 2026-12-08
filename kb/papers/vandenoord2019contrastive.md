---
id: vandenoord2019contrastive
title: Representation Learning with Contrastive Predictive Coding
authors: [Aaron van den Oord, Yazhe Li, Oriol Vinyals]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1807.03748
arxiv: 1807.03748
doi:
pdf_sha256: 5ef5e1ab47d2273f418f01f66fb8eb1431ba9b185b7cba45e9955f0fee36427d
tags: [contrastive-learning, self-supervised, infonce, mutual-information, predictive-coding]
area: representation-learning
area2: audio-representation
status: read
read: 2026-12-08
---

# Representation Learning with Contrastive Predictive Coding

## TL;DR

CPC encodes observations into latents and trains an autoregressive summary of them to pick the true
future latent out of negatives (the InfoNCE loss, which it relates to a lower bound on mutual
information). Linear probes on speech, ImageNet and text, and an RL auxiliary loss, show gains.

## Problem

Supervised features are specialised to the task that trained them, and generative models that
reconstruct high-dimensional data spend capacity on local detail while often ignoring the context
(Sec. 1, p. 1; Sec. 2.1, pp. 2-3). The paper wants one unsupervised objective that works across
modalities and keeps the information shared between distant parts of a signal.

## Method

### Setup

- Input: a sequence of observations x_t (audio waveform, image-patch rows, sentences, or agent
  frames). Output: latents z_t and context vectors c_t, either of which can be the representation
  (Sec. 2.2, p. 3).
- Audio: a 100-hour subset of LibriSpeech, 251 speakers, phone labels (41 classes) force-aligned
  with Kaldi (Sec. 3.1, pp. 4-5). Images: ILSVRC ImageNet (Sec. 3.2, p. 6). Text: BookCorpus, then
  five sentence-classification sets (Sec. 3.3, p. 7). RL: five DeepMind Lab tasks (Sec. 3.4, p. 9).

### Architecture and sizes

- Encoder z_t = g_enc(x_t), then an autoregressive model c_t = g_ar(z_≤t) (Sec. 2.2, p. 3).
- Score f_k(x_{t+k}, c_t) = exp(z_{t+k}^T W_k c_t), a separate linear W_k per future step k
  (Eq. 3, p. 3).
- Audio: five strided convolutions (strides 5,4,2,2,2; filter sizes 10,8,4,4,4; 512 units, ReLU)
  on 16 kHz audio, total downsampling 160 (one vector per 10 ms), then a GRU with 256 units; 12
  future steps are predicted (Sec. 3.1, p. 5).
- Vision: ResNet-v2-101 without batch norm on each 64×64 crop of a 7×7 grid (32 px overlap) taken
  from a 256×256 image; the third residual block's output is mean-pooled to 1024-d per crop; a
  PixelCNN-style autoregressive model predicts up to five rows ahead (Sec. 3.2, pp. 6-7, Fig. 4).
- Text: 1D convolution + ReLU + mean-pooling per sentence (2400-d), then a 2400-unit GRU predicting
  up to 3 future sentence embeddings (Sec. 3.3, p. 8).
- RL: a batched A2C agent (conv encoder, LSTM) with only linear prediction maps added; unroll 100,
  predictions up to 30 steps ahead (Sec. 3.4, p. 9).

### Objective

- InfoNCE: with a set X of N samples holding one positive from p(x_{t+k}|c_t) and N−1 negatives
  from the proposal p(x_{t+k}), L_N = −E log[f_k(x_{t+k}, c_t) / Σ_{x_j∈X} f_k(x_j, c_t)]
  (Eq. 4, p. 3). It is the cross-entropy of identifying the positive (Sec. 2.3, p. 4).
- Encoder and autoregressive model are trained jointly (Sec. 2.3, p. 3). In RL the loss is an
  auxiliary to A2C (Sec. 3.4, p. 9).

### Training and compute

- Audio: windows of 20480 samples, Adam at 2e-4, 8 GPUs with 8 examples each (negatives drawn from
  the minibatch), about 300,000 updates (Sec. 3.1, p. 5).
- Vision: Adam at 2e-4, 32 GPUs with batch 16 each; the linear probe uses SGD with momentum 0.9,
  learning rate 0.1/0.01/0.001 for 50k/25k/10k updates, batch 2048 (Sec. 3.2, p. 7).
- Text: Adam at 2e-4, 8 GPUs with batch 64 each (Sec. 3.3, p. 8).
- RL: 1 billion frames, no replay buffer; hyperparameters by random search (Sec. 3.4, p. 9).
- Wall-clock time and GPU model: not stated.

### Design choices

- Score a density ratio in latent space instead of generating x_{t+k} (Sec. 2.2, p. 3); C1 and C2
  give its justification.
- Predict many steps ahead rather than the next one (C7).
- Where negatives come from (C8).
- Predict with the contrastive bound rather than optimising the MINE estimator directly (C3).
- Standard encoder and GRU "for simplicity"; other autoregressive models are left open
  (Sec. 2.2, p. 3).

## Assumptions

- A1: The context and the predicted observation share underlying high-level latent information,
  which the paper offers as its hypothesis for why predictive tasks work (Sec. 1, p. 2, Sec. 2.1,
  p. 2).
- A2: The positive is drawn from the conditional p(x_{t+k}|c_t) and the N−1 negatives from the
  proposal p(x_{t+k}) (Sec. 2.3, p. 3).
- A3: The mutual-information derivation uses the optimal score and replaces a sum over negatives by
  (N−1) times its expectation, an approximation that gets more accurate as N grows (App. A.1,
  Eq. 8, p. 13).
- A4: Speech results are on a 100-hour LibriSpeech subset with force-aligned phone labels, windows
  of 20480 samples and the stated conv + GRU architecture (Sec. 3.1, pp. 4-6).
- A5: Image results use ImageNet for both unsupervised training and the linear probe, with a
  ResNet-v2-101 on greyscale 64×64 crops (Sec. 3.2, pp. 6-7).
- A6: Text results transfer from BookCorpus to small sentence-classification sets with logistic
  regression (Sec. 3.3, pp. 7-8).
- A7: RL results are online on-policy A2C with an LSTM, on five 3D DeepMind Lab tasks with the
  CPC loss as an auxiliary (Sec. 3.4, p. 9).

## Claims

- C1: The score that minimises InfoNCE is proportional to the density ratio
  p(x_{t+k}|c_t)/p(x_{t+k}), whatever the number of negatives N−1 [A2] (Sec. 2.3, Eq. 5, p. 4).
- C2: I(x_{t+k}, c_t) ≥ log(N) − L_N, so minimising InfoNCE maximises a lower bound on mutual
  information; the bound gets tighter as N grows, so large N is useful [A2, A3] (Sec. 2.3, App. A.1,
  Eq. 6-11, p. 4, p. 13).
- C3: InfoNCE is also bounded by the MINE estimator (up to a constant), so CPC maximises a lower
  bound on it; optimising MINE directly gave identical performance on non-trivial tasks but was very
  unstable when the target was easy to predict from the context (for example one step ahead with
  target overlapping context); no numbers are shown [A2] (App. A.1, Eq. 12-15, p. 13).
- C4: On a 100-hour LibriSpeech subset, linear phone classification (41 classes) on 256-d GRU
  outputs reaches 64.6% accuracy, against 27.6% for a random-init network, 39.7% for MFCC features
  and 74.6% for the same architecture trained supervised; a single hidden layer instead of linear
  raises CPC to 72.5% [A1, A4] (Table 1, Sec. 3.1, pp. 5-6).
- C5: On a 100-hour LibriSpeech subset, linear speaker identification (251 speakers, same features,
  no averaging over time) reaches 97.4%, against 1.87% random init, 17.6% MFCC and 98.5% supervised
  [A1, A4] (Table 1, Sec. 3.1, pp. 5-6).
- C6: On a 100-hour LibriSpeech subset, accuracy of picking the positive falls as the prediction
  horizon grows from 1 to 20 latent steps (10 ms each, up to 200 ms), from near 1 to under 0.1 as
  read off the figure; the authors say the task is neither trivial nor impossible [A4] (Fig. 3, Sec.
  3.1, p. 5).
- C7: On a 100-hour LibriSpeech subset, linear phone accuracy depends on how many steps are
  predicted: 28.5, 57.6, 63.6, 64.6 and 63.8% for 2, 4, 8, 12 and 16 steps [A1, A4] (Table 2, p. 5).
- C8: On a 100-hour LibriSpeech subset, with 12 steps predicted, linear phone accuracy by negative
  source is: mixed speakers 64.6%, same speaker 65.5%, mixed speakers excluding the current sequence
  57.3%, same speaker excluding it 64.6%, current sequence only 65.2% [A1, A4] (Table 2, Sec. 3.1,
  pp. 5-6).
- C9: With unsupervised pretraining on ImageNet (64×64 crops of 256×256 images), linear top-1 with
  ResNet-v2-101 is 48.7% for CPC against 39.6% colorization, 36.2% relative position, 31.5% exemplar
  and 27.6% motion segmentation (prior numbers from other papers, probed on 3×3×1024 unpooled
  features where CPC pools to 1024-d) [A5] (Table 3, Sec. 3.2, pp. 7-8).
- C10: With unsupervised ImageNet pretraining and a ResNet-v2-101, linear top-5 is 73.6% for CPC
  against 69.3% for the best prior combination of four pretext tasks and 62.5% for colorization
  alone [A5] (Table 4, p. 8).
- C11: Pretrained on BookCorpus and probed with logistic regression on MR / CR / Subj / MPQA / TREC,
  CPC reaches 76.9 / 80.1 / 91.2 / 87.7 / 96.8%, against skip-thought vectors 75.5 / 79.3 / 92.1 /
  86.9 / 91.4 and skip-thought with layer norm 79.5 / 82.6 / 93.4 / 89.0 / none; the authors call it
  very similar to skip-thought, without needing an LSTM word-level decoder and so much faster to
  train [A6] (Table 5, Sec. 3.3, p. 8).
- C12: Adding the CPC auxiliary loss to batched A2C improves 4 of 5 DeepMind Lab tasks
  "significantly" after 1 billion frames (curves, no table or seed count); on
  lasertag_three_opponents_small it neither helps nor hurts, which the authors suspect is because
  the task needs no memory [A7] (Fig. 6, Sec. 3.4, p. 9).
- C13: For text, more advanced sentence encoders did not significantly improve the transfer results,
  and models that learned better relationships in the source books did not necessarily transfer
  better [A6] (Sec. 3.3, p. 8).

## Implementation notes

- N (positives plus negatives) per prediction is not stated for any domain; for audio the negatives
  come from a minibatch of 8 examples per GPU (source: Sec. 3.1, p. 5).
- There is no temperature in the score: the log-bilinear map W_k absorbs scale (source: Eq. 3,
  p. 3; the temperature reading is the reader's, source: assumption).
- Since each term of L_N is a negative log-probability, L_N ≥ 0 and log(N) − L_N can never exceed
  log(N) (source: assumption; the reader's reading of Eq. 4, not stated by the paper).
- Image preprocessing: 256×256 random crop from 300×300, horizontal flip with probability 0.5,
  greyscale; each 64×64 crop takes a random 60×60 subcrop padded back (source: Sec. 3.2, p. 7).
- RL hyperparameters (entropy weight, learning rate, RMSProp epsilon) are from random search and
  the rest follow the IMPALA paper (source: Sec. 3.4, p. 9).

## Limitations / open questions

- Longer audio windows would give better results; the model's context is at most 20480 samples,
  a little over a second (Sec. 3.1, p. 6).
- Not all information in the speech features is linearly accessible (C4).
- The Jigsaw AlexNet number in Table 3 is marked not directly comparable (Table 3, p. 8).
- Better text results exist on these target sets with other source tasks (Sec. 3.3, p. 8).
- Open question: the MI argument rests on an approximation (A3) and on the optimal score; how tight
  log(N) − L_N is in practice is not measured in the paper.
- Open question: the RL comparison gives no seeds, intervals or final scores.

## Related

- related [[vandenoord2017discrete]]: the same first author's earlier discrete-latent encoder with
  autoregressive priors, another route to unsupervised speech representations.
- related [[srinivas2020curl]]: CURL also trains with InfoNCE and a bilinear score for pixel RL, on
  augmented views of one observation instead of future latents; it reports that CPC had given only
  marginal gains on a few DMLab tasks.
- related [[stooke2021decoupling]]: an InfoNCE task over near-future observations to train RL
  encoders without reward, with CPC among its baselines.
- related [[nair2022r3m]]: InfoNCE used as a time-contrastive loss on video for control features.
- related [[girdhar2023imagebind]]: InfoNCE as the cross-modal alignment loss.
- related [[huang2022masked]]: reports that adding InfoNCE to masked reconstruction did not help on
  audio.
- related [[lee2022multigame]]: uses CPC as a representation-pretraining baseline in multi-game Atari.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

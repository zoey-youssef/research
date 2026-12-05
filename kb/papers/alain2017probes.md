---
id: alain2017probes
title: Understanding intermediate layers using linear classifier probes
authors: [Guillaume Alain, Yoshua Bengio]
year: 2017
venue: ICLR 2017 workshop
url: https://arxiv.org/abs/1610.01644
arxiv: 1610.01644
doi:
pdf_sha256: 50bbea37d47d16bd026ed295fdfc68d4cc285b92c3036a1b53bba3f7e979e1c9
tags: [linear-probe, interpretability, diagnostics, image-classification]
area: representation-learning
area2:
status: read
read: 2026-12-05
---

# Understanding intermediate layers using linear classifier probes

## TL;DR

Fits a softmax linear classifier ("probe") on each layer's features, with no gradient into the model,
to measure linear separability. On ResNet-50, Inception v3 and a small MNIST convnet, probe error
falls almost monotonically with depth; probes also expose a dead segment in a deliberately deep net.

## Problem

Intermediate layers of deep networks were hard to inspect: the training loss and error say nothing
about what each layer contributes (Sec. 1, p. 1; Sec. 7, p. 9). A close earlier method, kernel PCA
followed by a linear classifier, was run on shallow convnets with a 10k-sample subset (Sec. 2.1, p. 2).

## Method

- Probe at layer k: f_k(h_k) = softmax(W h_k + b) over the D classes, trained with cross-entropy to
  predict the labels from that layer's features h_k (Sec. 3.2, p. 4).
- The probe must not influence the model: block backpropagation from probe to model (stop-gradient,
  or keep probe parameters separate) (Sec. 3.2, p. 4; App. A, p. 11).
- The problem is convex, so local minima are not an issue; the probe is taken to be optimal, so it
  reflects the best a linear classifier can do with those features (Sec. 3.2, p. 4). In practice an
  approximate minimum is accepted when the measurement is useful (Sec. 3.3, p. 5).
- Report validation rather than training loss where practical; most experiments report
  classification error instead of cross-entropy (Sec. 3.3, p. 5).
- Too many features: (1) a fixed random subset, (2) a learned low-dimensional projection (thought a
  poor idea for its storage), or (3) 2D pooling over height and width, leaving one value per
  channel. Reduction also limits probe overfitting, which would make the measurements meaningless
  (Sec. 3.4, p. 5).
- Probes can target other labels than the model's own, to ask whether a factor is present at a
  layer (Sec. 3.6, p. 6). This is proposed, not tested.
- For a finished model, extracting features to disk once is cheaper: ResNet-50 forward ran at about
  100 samples/s, reading stored features at 6000 samples/s (App. B, p. 12).
- Motivation: by the data processing inequality a deeper layer cannot hold more information about
  the input than its parent, yet it can be a more usable representation (Sec. 3.1, pp. 3-4).

## Assumptions

- A1: probes get no gradient path into the model, so measuring does not change what is measured
  (Sec. 3.2, p. 4)
- A2: each probe is fitted close enough to its optimum for its error to reflect the features
  (Sec. 3.2, Sec. 3.3, pp. 4-5)
- A3: probes do not overfit: the feature count is limited or stopping uses held-out data
  (Sec. 3.4, p. 5, Fig. 3, p. 6)
- A4: the quantity measured is linear separability of the model's own class labels
  (Sec. 1, Sec. 3.2, p. 1, p. 4)
- A5: the models are image classifiers trained with supervision, with cross-entropy on those same
  labels, on MNIST or ImageNet (reader's inference, Sec. 1, p. 1, Sec. 3.1, p. 4)
- A6: each layer's features are reduced as in that experiment (ResNet-50: pooled to channels;
  Inception v3: 1000 random features) (Sec. 3.4, p. 5, App. C, p. 12)

## Claims

- C1: In an MNIST convnet (two conv and two fully connected layers) at random initialisation, probe
  test error falls from about 8% on the input to about 2% on random-feature layers, the biggest drop
  coming at the first ReLU; probes use early stopping on a 10^4-example validation set
  [A1, A2, A3, A4] (Sec. 3.5, Fig. 2, Fig. 3a, pp. 5-6)
- C2: After 10 epochs of training the same convnet, probe test error improves at every layer except
  a minor kink at fc1_preact [A1, A2, A3, A4, A5] (Fig. 3b, p. 6)
- C3: On pretrained ResNet-50 (ImageNet), probe validation error goes from 0.99 at the input to
  0.94, 0.88, 0.76, 0.51 and 0.31 after add_1, add_3, add_7, add_13 and add_16; it falls almost
  monotonically over the 16 residual additions (one rise, add_7 0.76 to add_8 0.77)
  [A1, A2, A4, A5, A6] (Fig. 4, p. 7)
- C4: On Inception v3 after 308230 minibatches (about 2 weeks), probe training error decreases almost
  perfectly monotonically with depth [A1, A2, A4, A5, A6] (Sec. 4.2, Fig. 5, pp. 7-8)
- C5: Inception v3's auxiliary head had slightly lower probe error than the main head during the
  observed training; the authors say this need not hold at the end of training
  [A1, A2, A4, A5, A6] (Sec. 4.2, Fig. 9, p. 8, p. 13)
- C6: In a 128-layer, 128-unit MLP on MNIST made trainable by a skip connection from the start to the
  middle, probes show the bypassed first half stays unused: its weights are non-zero but no useful
  signal passes, after 500 and after 2000 minibatches. The loss alone does not show this
  [A1, A2, A4] (Sec. 5.1, Fig. 6, pp. 8-9)
- C7: The rise of linear separability with depth is a by-product: the loss applies this pressure
  directly only to the last layer [A4, A5] (Sec. 3.1, Sec. 7, p. 4, p. 9)

## Implementation notes

- Optimiser, learning rate, batch size, regularisation and probe training length are not given
  for any experiment (source: assumption, from reading all 13 pages).
- Pooling type (average or max) for ResNet-50 is not given; average pooling is the usual guess
  (source: assumption).
- Inception v3 keeps 1000 random features per probe, the same subset throughout. The authors note
  the unfairness: some layers start with 4000, others with 426,320; 13 of 17 probes have more than
  100,000 features and 11 of those more than 200,000 (source: App. C, p. 12).
- Feature dumps allow many probe epochs on a frozen game encoder without re-running it
  (source: App. B, p. 12).
- For probes on game encoders (our use, not the paper's): fix probe family, input dimension,
  regularisation and example count across the encoders compared, split train/validation by episode
  (or game) rather than by frame, and report a random-encoder baseline and a control task
  (hewitt2019control, not on main yet) (source: assumption).

## Limitations / open questions

- Multi-layer probes lose convexity; the authors call them premature (Sec. 6, p. 9).
- Why error decreases so regularly with depth is left open (Sec. 6, p. 9).
- Only convnets and one pathological MLP; deeper ResNets, VGG and RNNs are future work
  (Sec. 6, p. 8).
- The text points to Sec. 3.4 for the Inception v3 results, which are in Sec. 4.2 (App. C, p. 12).
- The PDF read is arXiv v4 (22 Nov 2018), which cites 2017 work, so it likely differs from the
  workshop version; the venue comes from the task brief, not from the PDF.
- Open question (reader): in C3 the pooled feature count grows with depth (256 to 2048 channels), so
  probe capacity is confounded with depth; error also falls within blocks of equal width, but the
  size of the cross-block drops is not separable.
- Open question (reader): high probe accuracy shows the labels are linearly decodable, not that the
  model uses that information; the paper has no control for what the probe learns by itself.
- Open question (reader): no seeds or error bars are reported.

## Related

- uses [[he2016deep]]: ResNet-50 is one of the probed models.
- related [[kumar2022finetuning]]: linear probing as a transfer method rather than a diagnostic.
- related [[kipf2022conditional]]: probes slots with an MLP for properties not in the training signal.
- related: Hewitt and Liang 2019 (hewitt2019control, not on main yet) adds control tasks to check
  what the probe learns by itself.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

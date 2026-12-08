---
id: kornblith2019similarity
title: Similarity of Neural Network Representations Revisited
authors: [Simon Kornblith, Mohammad Norouzi, Honglak Lee, Geoffrey Hinton]
year: 2019
venue: ICML 2019
url: https://arxiv.org/abs/1905.00414
arxiv: 1905.00414
doi:
pdf_sha256: ed7da67c8a73d90966d91f0d4e9c006e9113d113fe16d77fbde1022a90c38bea
tags: [representation-similarity, cka, cca, interpretability, diagnostics]
area: representation-learning
area2:
status: read
read: 2026-12-05
---

# Similarity of Neural Network Representations Revisited

## TL;DR

Proposes centered kernel alignment (CKA), a similarity index invariant to rotation and uniform scaling
but not to any invertible linear map. It matches corresponding layers across initialisations of a
CIFAR-10 CNN with 99.3% accuracy (linear kernel); CCA-based indexes reach at most 15.1%.

## Problem

Compare representations X (n examples by p1 neurons) and Y (n by p2) of the same examples, within and
across networks (p. 2). CCA-based indexes were in use but found little similarity between
intermediate layers of differently initialised networks (Sec. 7, p. 8).

## Method

- Centre the columns of X and Y (p. 2). Compare inter-example similarity matrices: with K and L the
  kernel matrices, HSIC(K,L) = tr(KHLH)/(n-1)^2, H = I - 11^T/n (Eq. 3, Sec. 3, p. 3).
- CKA(K,L) = HSIC(K,L) / sqrt(HSIC(K,K) HSIC(L,L)) (Eq. 4, p. 3).
- Linear CKA = ||Y^T X||_F^2 / (||X^T X||_F ||Y^T Y||_F), equivalent to the RV coefficient
  (Table 1, Sec. 3, p. 4). RBF CKA uses k = exp(-||xi-xj||^2 / (2 sigma^2)) with sigma a fraction of
  the median distance between examples (Sec. 3, p. 4).
- In eigen-terms, linear CKA sums squared dot products of all pairs of eigenvectors of XX^T and
  YY^T, each weighted by the product of their eigenvalues: like CCA weighted by explained variance
  (Eq. 13-14, Sec. 5, p. 5).
- Regularised "canonical ridge" CCA, suitably normalised, interpolates between R^2_CCA, linear
  regression and linear CKA (Sec. 5, App. D.1, p. 6, pp. 14-16).
- Compared with linear regression R^2, CCA (mean correlation and mean squared correlation), SVCCA,
  PWCCA and linear HSIC (Table 1, Sec. 4, pp. 4-5).
- Sanity check: for two networks of one architecture trained from different initialisations, each
  layer's most similar layer in the other network should be the one at the same depth; accuracy is
  averaged over 10 networks (Sec. 6.1, p. 6).
- Networks: VGG-like CNNs based on All-CNN-C with batch norm: Tiny-10, Plain-(8n+2), Width-n
  (App. E, p. 17); ResNets; Transformer encoders for English-German (App. F.1, p. 18).

## Assumptions

- A1: both representations are computed on the same n examples, in the same order, with centred
  columns (p. 2)
- A2: similarity should be invariant to orthogonal transforms and isotropic scaling but not to
  every invertible linear transform (Sec. 2, pp. 2-3)
- A3: the correct layer correspondence between identically structured networks is the one at equal
  depth, as ground truth for judging an index (Sec. 6.1, p. 6)
- A4: the networks and data are those tested: small CNNs and ResNets on CIFAR-10 or CIFAR-100,
  supervised (Sec. 6, App. E, pp. 6-8, p. 17)
- A5: the Transformer results come from 12-sublayer encoders trained on WMT18 English-German,
  compared on 75,804 tokens (App. F.1, p. 18)
- A6: for RBF CKA, the bandwidth is set as a fraction of the median distance (Table 1, Sec. 3, p. 4)
- A7: representations X and Y have rank equal to the number of examples n (Thm. 1, p. 2)
- A8: the representation has full column rank (p ≤ n, independent columns) (App. B, p. 12)

## Claims

- C1: A similarity index invariant to invertible linear transforms of an argument gives the same
  value for any two representations of rank n (width at least the number of examples), so it cannot
  measure similarity there [A7] (Thm. 1, App. A, p. 2, p. 12)
- C2: Any index invariant to orthogonal transforms can be made invariant to invertible linear
  transforms by orthonormalising the columns first, for full-column-rank inputs
  [A8] (Sec. 2.2, App. B, p. 3, p. 12)
- C3: Invariance: linear and RBF CKA are invariant to orthogonal transforms and isotropic scaling,
  not to invertible linear transforms; CCA is invariant to all three; SVCCA to invertible maps only
  if the retained subspace is unchanged; PWCCA only to isotropic scaling; linear HSIC only to
  orthogonal transforms [A6] (Table 1, p. 4)
- C4: Representations of networks from different initialisations have similar large principal
  components, so an index invariant to invertible linear maps, which ignores scale of directions,
  discards information that is consistent across networks [A4] (Sec. 2.1, Fig. 1, p. 2)
- C5: Layer-identification accuracy over 10 Tiny-10 CNNs (CIFAR-10 training set, logits excluded): CKA linear 99.3, RBF 0.8
  99.3, RBF 0.4 99.1, RBF 0.2 80.6; linear regression 45.4; linear HSIC 22.2; SVCCA 15.1 (squared)
  and 9.9 (mean); PWCCA 11.1; CCA 10.6 (squared) and 1.4 (mean) [A1, A3, A4, A6]
  (Table 2, App. E, p. 6, p. 17)
- C6: No SVCCA variance threshold tried (0.5 to 0.99) reveals the layer structure
  [A3, A4] (Fig. F.3, p. 19)
- C7: On Transformer encoders every index tested identifies sublayers well above chance, and the
  best index depends on where activations are taken: accuracy after layer norm / scale /
  attention-or-FFN / residual is 92.3 / 96.5 / 89.1 / 98.1 for RBF 0.4, 78.6 / 95.6 / 86.0 / 73.6
  for linear CKA, 87.8 / 87.8 / 95.3 / 95.2 for squared CCA, 78.1 / 83.7 / 76.0 / 36.9 for linear
  regression [A3, A5, A6] (Table F.1, p. 18)
- C8: Representations taken after the channel-wise scale (before the attention/FFN op) show, under
  CKA, an attention-vs-FFN checkerboard that the other indexes do not show; CCA cannot, being
  invariant to non-isotropic scaling [A5] (App. F.1, Sec. 6.1, p. 18, p. 6)
- C9: CKA exposes pathological depth: in plain CNNs of 1x, 2x, 4x and 8x depth (accuracy 94.1, 95.0,
  93.2, 91.9) more than half of the 8x network's layers are very similar to its last layer, and an
  L2-regularised logistic probe on each layer plateaus less than halfway through
  [A4] (Sec. 6.2, Fig. 3, pp. 6-7)
- C10: ResNets show no such pathology; CKA instead shows a grid: post-residual activations resemble
  one another, block-interior ones do not [A4] (Sec. 6.2, Fig. 4, p. 7)
- C11: CKA finds meaningful layer correspondence across architectures (plain and residual, different
  depths); the other indexes do not on Tiny-10 versus ResNet-14, even on the training set
  [A4] (Sec. 6.2, Fig. 5, Fig. F.8, p. 7, p. 20)
- C12: Wider layers give more similar representations across initialisations (CKA approaching 1 as
  width grows to 4096), earlier layers saturate at smaller width than later ones, and networks are
  generally closer to others of equal width than to the widest [A4] (Sec. 6.2, Fig. 6, p. 7)
- C13: CIFAR-10 and CIFAR-100 trained networks have similar early layers but diverging later ones,
  and similarity with untrained networks is much lower (though about 0.85 at layer 1 on the plot)
  [A4] (Sec. 6.3, Fig. 7, p. 8)
- C14: Between two initialisations, the similarity matrices act alike only on a subspace of large
  eigenvectors much smaller than the layer width; at the global average pooling layer it is about
  10-dimensional, the number of CIFAR-10 classes [A4] (Sec. 6.4, Fig. 8, p. 8)
- C15: Linear and RBF CKA give similar results in most experiments [A4, A6] (Sec. 3, p. 4)
- C16: Networks with and without batch norm learn similar representations by CKA, differing most at
  the last convolutional layer, and CKA computed within each class resembles CKA over all examples
  [A4] (Fig. F.6, Fig. F.7, p. 19)

## Implementation notes

- Linear CKA needs only the Frobenius norms above on column-centred X and Y; no matrix
  decomposition (source: Sec. 5, Table 1, pp. 4-6).
- Convolutional feature maps: the paper does not say how they are shaped into X; flattening each
  example's whole map into one row is the usual choice (source: assumption).
- For layer matching the asymmetric indexes are symmetrised as S + S^T; SVCCA truncation 0.99
  (source: Table 2, p. 6).
- HSIC's empirical estimator converges at 1/sqrt(n); an unbiased estimator exists (Song et al. 2007)
  but the paper's formula is Eq. 3 (source: Sec. 3, p. 3).
- Minibatch estimation of CKA is not covered; compute on one fixed, full set of examples
  (source: assumption).
- For game encoders (our use): feed the same frames to both encoders, report n and p, fix the frame
  set (games, state coverage) with any CKA number, and compare against a random-weight encoder,
  since untrained networks can already score high in early layers (source: assumption, Fig. 7, p. 8).

## Limitations / open questions

- What aspects a similarity index should focus on is ill-defined; better kernels or other
  weightings of Eq. 14 are left open (Sec. 7, p. 8).
- RBF CKA's invariance to isotropic scaling depends on how sigma is chosen (Table 1, p. 4).
- HSIC is not a mutual-information estimator; mutual information itself is argued to be unhelpful
  between deterministic representations (Sec. 3, Sec. 4, p. 3, p. 5).
- CCA-based indexes are sensitive to the number of examples (Fig. F.8, p. 20).
- Open question (reader): Eq. 14 implies a few large-variance directions can dominate linear CKA, so
  a high value need not mean that low-variance features (e.g. a small bullet's position) are shared,
  and CKA says nothing directly about whether a given variable is decodable.
- Open question (reader): Thm. 1 assumes rank n, but column-centred matrices have rank at most
  n-1; the paper does not discuss this.
- Open question (reader): image classification and translation only; nothing on RL, games,
  self-supervised encoders or comparisons under distribution shift.
- Fig. 6's caption calls its right-hand panel "Middle" (p. 7).

## Related

- related [[alain2017probes]]: per-layer linear probes; here a probe corroborates CKA's depth
  pathology.
- related [[hewitt2019control]]: another check on what a representation comparison actually shows.
- uses [[he2016deep]]: ResNets are among the compared architectures.
- contradicts [[raghu2017svcca]]: kornblith2019similarity#C3 says SVCCA is invariant to invertible
  linear maps only if the retained subspace is unchanged (Table 1, p. 4), against
  raghu2017svcca#C1's unqualified invariance to affine transforms (its Abstract, p. 1).

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

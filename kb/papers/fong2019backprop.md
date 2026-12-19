---
id: fong2019backprop
title: "Backprop as Functor: A compositional perspective on supervised learning"
authors: [Brendan Fong, David Spivak, Rémy Tuyéras]
year: 2019
venue: LICS 2019
url: https://arxiv.org/abs/1711.10455
arxiv: 1711.10455
doi: 10.1109/LICS.2019.8785665
pdf_sha256: 1c5fe132e696e4a6b2d8e9ca8c45ca1c30a65c501e8f45a234548f05e14abb13
tags: [theory, category-theory, backpropagation, compositionality]
area: maths-foundations
area2:
status: read
read: 2026-12-17
---

# Backprop as Functor: A compositional perspective on supervised learning

## TL;DR

Describes a learner as parameters plus three functions (run, update, "request" an input) and
shows learners compose like wired boxes. For a suitable error function, gradient descent turns
composed differentiable functions into the composed learners: backpropagation as a functor.

## Problem

Two learning algorithms for A → B and B → C cannot be chained into one for A → C: the first
needs a training target in B, which nothing supplies. The paper asks for an algebra of
composable learners, and for what structure makes backpropagation work (Sec. I, pp. 1-2).

## Method

A category is a set of objects and composable arrows; "symmetric monoidal" adds side-by-side
composition and wire swapping; a functor is a map that preserves composition (App. C, pp. 16-17).

### Setup

- A learner A → B is (P, I, U, r): parameter set P, implementation I: P×A → B, update
  U: P×A×B → P, request r: P×A×B → A, which returns the input that "would have been more
  helpful", used as the upstream learner's target (Def. II.1, Sec. II, pp. 3-4).
- Learners that differ only by a relabelling of parameters are identified (Sec. II, p. 4).

### Architecture and sizes

- Series composition: parameters P×Q; the downstream learner's request becomes the upstream
  learner's training target. Parallel composition acts componentwise (Sec. II, pp. 4-5).
- Para is the category of differentiable parametrised functions between Euclidean spaces; NNet
  the category of layered neural networks (Def. III.1, p. 5, Def. IV.1, p. 7).

### Objective

- Total error E(p, a, b) = sum over output components of e(I(p,a)_j, b_j) (Thm. III.2, p. 6).
- U = p − ε ∇_p E; r = f_a(∇_a E), f_a the componentwise inverse of ∂e/∂x(a_i, −)
  (Thm. III.2, p. 6). With e = (x−y)²/2: r = a − ∇_a E (Sec. III, p. 6).

### Training and compute

- none

### Design choices

- The request function is what makes composition possible: there is no composite update rule
  without it (Sec. II, p. 4) (C2).
- The error function must have an invertible derivative in its first argument, so a gradient can
  be turned back into a value of the input's type (Thm. III.2, p. 6) (C8).

## Assumptions

- A1: Functions are differentiable, between finite-dimensional Euclidean spaces, with Euclidean
  parameter spaces (Sec. III, p. 5)
- A2: The error e(x, y) is differentiable and ∂e/∂x(x0, −) is invertible for every x0
  (Thm. III.2, p. 6)
- A3: Each update is one plain gradient step with a fixed step size ε > 0 on one training pair
  (Thm. III.2, p. 6)
- A4: The total error is a sum of per-component errors, optionally weighted by a positive factor
  depending on the output dimension (Thm. III.2, p. 6, Thm. A.1, p. 14)
- A5: The activation function is differentiable (Prop. IV.2, p. 7)
- A6: The error is quadratic, (x−y)²/2 (Prop. V.1, p. 8)

## Claims

- C1: Learners, up to relabelling of parameters, form a symmetric monoidal category, Learn
  [] (Prop. II.4, p. 4, App. A, p. 14)
- C2: For fixed ε > 0 and such an e, there is a faithful, injective-on-objects, strong symmetric
  monoidal functor Para → Learn sending a function I to the learner with gradient-descent update
  and backpropagated request [A1, A2, A3, A4] (Thm. III.2, p. 6, App. B, pp. 14-16)
- C3: So gradient descent on a composite equals composing the parts' learners: it can be computed
  by local gradients and message passing, which is backpropagation
  [A1, A2, A3, A4] (Sec. III, p. 6)
- C4: This compositionality holds for all differentiable parametrised functions, not only
  layers of linear maps and activations [A1, A2, A3, A4] (Sec. I, p. 3)
- C5: A differentiable activation gives a functor NNet → Para, so with C2 a network architecture
  defines a learning algorithm compositionally [A1, A2, A3, A4, A5] (Prop. IV.2, p. 7)
- C6: Under quadratic error each Euclidean space in Learn gets a bimonoid: adding wires requests
  (a3 − a2, a3 − a1) and copying a wire requests a2 + a3 − a1
  [A3, A6] (Prop. V.1, p. 8)
- C7: Weight tying is a shared parameter split into two parts; the learner updates it from the sum
  of the requests of both [A1, A3, A6] (Sec. V, p. 9)
- C8: Cross entropy does not meet the theorem's condition as stated (derivative undefined at 0
  and 1); restricted to inputs and targets in range, with averaging and small enough steps,
  request functions can still be defined [A1, A3] (Sec. VII-A, pp. 11-12)
- C9: The category of lenses embeds in Learn, and Learn in open games (citing other work)
  [] (Sec. VII-D, p. 12)
- C10: Nothing in the definition of a learner requires it to converge: the framework describes
  how learners compose, not whether they learn well [] (Sec. VII-D, p. 12)

## Implementation notes

- none

## Limitations / open questions

- Losses with derivatives undefined at points, such as cross entropy, need further work
  (Sec. VII-A, p. 12)
- No convergence or learning-quality conditions are imposed (Sec. VII-D, p. 12)
- Optimisers with state (momentum, Adam) and minibatches are not treated (reader's note)
- The arXiv copy read is the extended version the paper cites as [10], which holds the proofs
  (App. A, App. B, pp. 14-16)

## Related

- related (our setting): none concrete (untested). It restates backpropagation abstractly; it
  gives no faster kernel, training result or memory method. The nearest reading (reader's
  inference) is that hand-written GPU backward kernels compose safely if each passes back the
  right "request", which the ordinary chain rule already says.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

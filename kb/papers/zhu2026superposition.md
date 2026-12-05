---
id: zhu2026superposition
title: "Emergence of Superposition: Unveiling the Training Dynamics of Chain of Continuous Thought"
authors: [Hanlin Zhu, Shibo Hao, Zhiting Hu, Jiantao Jiao, Stuart Russell, Yuandong Tian]
year: 2026
venue: ICLR 2026
url: https://arxiv.org/abs/2509.23365
arxiv: 2509.23365
doi:
pdf_sha256: 0618e8beba581d69a8b8483fc36d8930855935373137d66090116eebb07bb01e
tags: [latent-reasoning, continuous-thought, chain-of-thought, training-dynamics, curriculum, graph-reachability, superposition, theory]
area: memory
area2:
status: read
read: 2026-12-05
---

# Emergence of Superposition: Unveiling the Training Dynamics of Chain of Continuous Thought

## TL;DR

Gradient-flow analysis of a simplified 2-layer transformer on graph reachability: training
"continuous thought" (output fed back unsampled) on one demonstrated path keeps the index-matching
logit bounded if that node's in-degree is below the maximum; an all-node loss diverges.

## Problem

Earlier work by the same group (Zhu et al. 2025, arXiv 2505.12514) constructed parameters with which
a 2-layer transformer using continuous thought solves directed graph reachability by holding several
search traces at once, but did not show that gradient training finds such a solution (Sec. 1, p. 2).

## Method

- Discrete CoT samples a token and appends its embedding; continuous CoT (Coconut, Hao et al. 2025,
  not on this branch) appends the transformer's output vector itself as the next input
  (`h_{t+1} = TF(h)`), then an `<A>` token triggers the answer (Sec. 2, p. 3).
- Task: given an edge list, a root and two candidates, say which candidate is reachable. Prompt length
  3m + 6 for m edges (Sec. 2, p. 3, Fig. 1).
- Two training stages are analysed: thought generation (expand the frontier) and prediction (read the
  answer from the last thought) (Sec. 1, p. 2).
- Curriculum: at stage c+1 the model first generates c thoughts with no loss on them, then is trained
  on the next one (Sec. 3, p. 5).
- Theory model: the first layer's copy mechanism is taken as given; only the second layer, linear
  attention with V = I and a weight matrix reparameterised to one scalar per node μ_v, is trained
  (Sec. 3, Eq. 1-3, pp. 5-6).
- Two thought losses: Coconut-BFS rewards probability mass on every node within c+1 steps (Eq. 5);
  Coconut rewards only the next node p_{c+1} of one demonstrated shortest path (Eq. 6, p. 6). Both are
  averaged over vertex permutations.
- Prediction stage: two scalars, μ_A (carry the last thought into `<A>`) and μ_R (lift the two
  candidates), trained with cross-entropy on the reachable candidate (Sec. 4, Eq. 7-9, p. 8).
- Experiments: GPT-2-style decoder, 2 layers, d = 768, 8 heads, AdamW (0.9, 0.95, weight decay 1e-2),
  lr 1e-4, batch 256; a ProsQA subset with vertex ids permuted in train and test; 150 epochs at stage
  1 and 25 per later stage, 350 in total; earlier-stage data mixed in with probability 0.1
  (Sec. 5, p. 9).
- ProsQA subset: 14785 train / 257 val / 419 test problems, about 22.8 nodes, 36.5 edges and solution
  length 3.5 (Table 3, p. 28).

## Assumptions

- A1: Directed graph reachability with the graph in the prompt, a root and two candidates of which
  exactly one is reachable (Sec. 2, p. 3).
- A2: The first layer's copy mechanism is already formed: each edge token holds its source and target in
  separate subspaces, and the current thought is the normalised superposition of nodes reached so far
  (Sec. 3, Eq. 1, p. 5).
- A3: Orthonormal token embeddings, with source and target subspaces orthogonal (Sec. 3, p. 5).
- A4: The trained second layer is attention only, with linear attention, V = I and the index-matching
  parameterisation of W (cross terms between different nodes set to zero) (Sec. 3, Eq. 2-4, p. 6).
- A5: Gradient flow from zero (symmetric) initialisation on a loss averaged over vertex permutations
  (Sec. 3, p. 7, App. B.2, p. 21).
- A6: Supervision includes a shortest-path demonstration, and thoughts are trained stage by stage
  (Sec. 3, p. 5).
- A7: In the prediction stage the thought distribution is fixed and the training set's weights give a
  positive weight to the reachable candidate (Sec. 4, p. 8, Sec. 5.2, p. 10); the training set is
  linearly separable and the ball size C is large enough to hold each reachable candidate
  (App. C, p. 25, p. 27).

## Claims

- C1: Under the Coconut loss from symmetric initialisation all μ_v stay equal and follow
  dμ/dt = α/(n√K) (d* − F(μ)), where d* is the in-degree of the demonstrated next node from the
  explored set, K the explored set's size, and F is increasing from 0 to the maximum in-degree d_max
  [A1, A2, A3, A4, A5, A6] (Lemma 1, Thm. 4, p. 7, p. 21).
- C2: Under Coconut, if d* < d_max then μ converges to a finite μ*, so attention logits stay bounded;
  if d* = d_max it diverges at least logarithmically [A1, A2, A3, A4, A5, A6] (Thm. 1, p. 7).
- C3: Under Coconut-BFS (loss on every node within c+1 steps), μ grows at least logarithmically
  without bound [A1, A2, A3, A4, A5] (Thm. 1, Lemma 5, p. 7, p. 17).
- C4: With μ > 0, a thought that is any positive superposition of the nodes within c steps yields a next
  thought supported on the nodes within c+1 steps with positive mass on each, on any graph, including
  ones not in training [A1, A2, A3, A4] (Thm. 2, Thm. 5, p. 7, p. 24).
- C5: In the prediction stage a node's logit is μ_A λ_v (if explored) plus μ_R (if a candidate), λ_v
  being its weight in the last thought [A1, A2, A3, A4] (Lemma 2, p. 8).
- C6: Gradient flow sends the norm of (μ_A, μ_R) to infinity in the max-margin direction, and the
  reachable candidate's probability goes to 1 on unseen instances whose last thought has weights
  in (0, 1] on the C-ball N_C and 0 elsewhere, and whose weight gap (largest weight in N_C minus the
  target's) is no bigger than the training set's [A1, A2, A3, A4, A7] (Thm. 3, pp. 8-9, App. C,
  Eq. 18, Lemma 12, pp. 26-27).
- C7: The 2-layer model trained with the Coconut curriculum reaches 96.2% test accuracy on the ProsQA
  subset [A1, A6] (Sec. 5, p. 9).
- C8: The measured proxy for μ (frontier-edge minus other-edge attention logits) at c = 1 rises and
  saturates around 60 after about 125 epochs [A1, A6] (Fig. 3, Sec. 5.1, pp. 9-10).
- C9: Stage 2 establishes a positive μ proxy at c = 2 in far fewer epochs than stage 1 needed, and the
  pattern also appears at c = 3 and 4 before the model was trained to generate more than two thoughts
  [A1, A6] (Fig. 3, Sec. 5.1, p. 10).
- C10: With a frontier-only variant of the BFS loss, the c = 1 proxy keeps rising through stage 1 (to
  roughly 140, read off the figure) without saturating; the gap to Coconut shrinks at c = 3, 4. This
  model scores 99.0% on test [A1, A6] (App. E.2, Fig. 5, pp. 28-29).
- C11: In the prediction stage both proxies rise quickly and plateau after roughly 5 epochs, unlike the
  unbounded growth of the theory; the authors suggest interaction with thought generation as a
  possible reason [A1, A6] (Fig. 4, Sec. 5.2, p. 10).
- C12: Trained models realise the candidate lift through three different attention routes, not only the
  `<R>` route the theory assumes [A1] (App. E.3, Fig. 6, pp. 29-30).
- C13: Single-hyperparameter ablations: accuracy 98.8 at 2 layers, 97.3 at 4, 96.5 at 8, 67.4 at 12;
  62.0 at width 384; 58.1 at lr 2e-4 and 62.1 at lr 5e-5; 4, 8 or 12 heads and weight tying barely
  matter [A1, A6] (Table 4, p. 29).
- C14: Hyperparameters interact: lr 5e-5 with a 300-epoch first stage gives 97.0%, and 12 layers with a
  400-epoch first stage and lr 5e-5 gives 99.6% [A1, A6] (App. F.1, p. 31).
- C15: In a 4-layer model the first layer copies node information into edge tokens and superposed
  representations of reachable nodes appear from layer 2 on [A1, A6] (App. F.2, Fig. 7-8, pp. 31-32).

## Implementation notes

- Thoughts are the raw output vector appended to the input; no token is sampled between steps
  (source: Sec. 2, p. 3).
- At stage c, if c exceeds the demonstration length l, the model answers after l thoughts and `<A>`
  (source: Sec. 5, p. 9).
- Gradients do propagate through earlier thoughts in the experiments, although earlier thoughts carry
  no loss of their own (source: App. E.2, p. 29, which names "gradient propagation across earlier
  thoughts" as a practical factor; that this means full backpropagation, not truncated, is assumption).
- The BFS experiment uses a frontier-only loss (nodes within c+1 but not c steps), not Eq. 5, to avoid
  always predicting the root (source: App. E.2, Eq. 19, p. 28).
- The μ proxy is the logit difference between frontier and non-frontier edges on the test set (source:
  Sec. 5.1, p. 9).
- No code link is given; the setup follows Zhu et al. 2025 (arXiv 2505.12514) (source: Sec. 5, p. 9).

## Limitations / open questions

- The theory is a heavily reduced model (copy layer given, one scalar per head) on one synthetic task
  with tiny graphs; nothing here is about language or control (reader's observation).
- No discrete-CoT or no-thought baseline is trained in this paper, so it shows no accuracy advantage of
  continuous thought; that comparison is in the earlier work (reader's observation).
- The main run reports 96.2% (p. 9) while the ablation table's default row reports 98.8 ("By default,
  other hyper-parameters follow the main experiments", Table 4, p. 29); the paper does not reconcile them.
- No seeds or error bars are reported (reader's observation).
- Bounded logits need d* < d_max, i.e. the demonstrated node is not the best-connected one (Thm. 1,
  p. 7).
- Open question: for a real-time policy, each thought step is one more forward pass appended to the
  sequence; the paper measures no latency and does not vary the step count at test time.

## Related

- uses [[vaswani2017attention]]: the transformer decoder studied.
- related: Hao et al. 2025, Coconut (hao2025continuous, not on main yet): the continuous-thought method
  and curriculum analysed here.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

---
id: zhu2025superposition
title: "Reasoning by Superposition: A Theoretical Perspective on Chain of Continuous Thought"
authors: [Hanlin Zhu, Shibo Hao, Zhiting Hu, Jiantao Jiao, Stuart Russell, Yuandong Tian]
year: 2025
venue: NeurIPS 2025
url: https://arxiv.org/abs/2505.12514
arxiv: 2505.12514
doi:
pdf_sha256: 539a1f13117c35b81e5d4094024393ff83f2998e6c876b3dc7908489dc38a155
tags: [latent-reasoning, continuous-thought, coconut, superposition, hidden-state-feedback, expressivity, graph-reachability, curriculum]
area: memory
area2:
status: read
read: 2026-12-05
---

# Reasoning by Superposition: A Theoretical Perspective on Chain of Continuous Thought

## TL;DR

Proves a 2-layer transformer solves directed-graph reachability with more continuous thoughts than
the diameter, each a superposition of reached nodes (parallel BFS). Trained 2-layer Coconut models reach
near-perfect accuracy on 3-4 hop graphs, where discrete CoT gets about 75% (83% with 12 layers).

## Problem

Coconut-style chains of continuous thought (the output hidden state is appended as the next input,
with no sampling) beat discrete CoT on some tasks, but why was not understood (Sec. 1, pp. 1-2).

## Method

- Chain of continuous thought: the transformer's final-layer output at the last position is the next input
  embedding, with no sampling. An answer token ends the chain and is decoded (Sec. 2-3, pp. 4-5).
- Task: a prompt lists directed edges, two candidate nodes and a root; exactly one candidate is
  reachable (Sec. 3, Fig. 1, pp. 4-5).
- Construction: layer 1 uses five "attention chooser" heads to copy edge endpoints and candidates
  into buffer subspaces; layer 2 lets thought c attend to edges whose source it contains and add the
  targets; a thresholding MLP and layer norm equalise the weights (Sec. 4, Lemma 1, pp. 5-7, App. B).
- Experiments: GPT-2 style, 2 layers, width 768, 8 heads, from scratch, AdamW, learning rate 1e-4,
  on a 3-4 hop subset of ProsQA (14785 train, 257 val, 419 test; about 23 nodes, 36 edges), each
  node its own token (Sec. 5.1, Table 4, p. 8, p. 26).
- **Curriculum** (following Coconut): stage i uses i continuous thoughts and then predicts the i-th
  node of the gold chain; past the chain length it predicts the answer. 25 epochs per stage, 300 in
  total, with previous-stage data mixed in at probability 0.1 (Sec. 5.1, p. 8). The paper does not
  say how gradients flow through earlier thoughts.

## Assumptions

- A1: the task is directed graph reachability with the whole graph in the prompt, a fixed prompt
  format, and exactly one of two candidates reachable (Sec. 3, pp. 4-5)
- A2: every node is its own vocabulary token, with fewer nodes than the vocabulary (Sec. 3, Sec. 5.1,
  p. 5, p. 8)
- A3: the construction's idealisations: orthonormal token embeddings split into content, two buffers
  and position, embedding width O(vocabulary), sinusoidal (or rotary) positions, a bounded sequence
  length, and hand-set weights with step nonlinearities (Sec. 2, Thm. 1, App. B, pp. 3-4, p. 7)
- A4: training has gold step-by-step chains for supervision and a multi-stage curriculum
  (Sec. 5.1, p. 8)
- A5: the experiments' graphs are small (about 23 nodes) with 3-4 reasoning hops
  (Sec. 5.1, Table 4, p. 8, p. 26)

## Claims

- C1: there is a graph-independent two-layer transformer and readout, with width O(vocabulary), that
  answers reachability on any directed graph of at most n_max nodes after C continuous thoughts, for
  any C above the diameter, within a maximum sequence length [A1, A2, A3] (Thm. 1, p. 7)
- C2: in that construction thought c is the normalised sum of the embeddings of all nodes reachable
  from the root within c steps, so each step expands a whole frontier in parallel
  [A1, A2, A3] (Lemma 2, Eq. 1, p. 6)
- C3: the best known result for constant-depth transformers with discrete CoT needs O(n^2) steps;
  no lower bound is proven, so a strict separation is left open [A1] (Sec. 1.1, Sec. 6, p. 3, p. 10)
- C4: trained 2-layer Coconut is near-perfect on ProsQA, while discrete CoT and no CoT with the same
  small model get about 75% (chance 50%) [A1, A2, A4, A5] (Sec. 5.2, Fig. 4, p. 8)
- C5: discrete CoT with a 12-layer, 12-head model improves to 83% but still falls short of 2-layer
  Coconut [A1, A2, A4, A5] (Sec. 5.2, Fig. 4, p. 8)
- C6: in trained models, layer-2 attention concentrates on edges from reachable nodes: at step 1,
  2.12 for reachable against 0.04 for unreachable; at step 4, 0.29 against 0.12, with optimal edges
  at 2.23 and frontier edges 0.61 [A1, A2, A4, A5] (Table 1, p. 10)
- C7: trained thoughts have larger inner products with reachable than unreachable node embeddings,
  larger still with frontier and optimal nodes, consistently over 3 seeds
  [A1, A2, A4, A5] (Fig. 6, Table 5, App. C.2, p. 9, p. 26)
- C8: supervising each stage with a uniformly random frontier node instead of the gold chain's node
  (Coconut-BFS) is also near-perfect and gives similar inner-product patterns, so the superposition
  does not depend on guidance toward the optimal path [A1, A2, A4, A5]
  (Sec. 5.4, Fig. 6, pp. 9-10)

## Implementation notes

- AdamW with betas 0.9 and 0.95, weight decay 1e-2, constant learning rate 1e-4 (source: Sec. 5.1,
  p. 8)
- Each run takes about 24 hours on two A100 80GB GPUs (source: App. C.3, p. 26)
- Code: https://github.com/Ber666/reasoning-by-superposition (source: Abstract, p. 1)
- Batch size and gradient handling across thoughts are not given (source: assumption that the paper
  omits them; Coconut or the code would say)

## Limitations / open questions

- Why training finds this exploration behaviour is unexplained, and benefits in more general settings
  are future work (Sec. 5.4, Sec. 6, p. 10).
- The construction weights nodes uniformly; trained models bias toward frontier and optimal nodes
  (Sec. 4.4, Sec. 5.3, pp. 8-9).
- Overall accuracies are shown as a bar chart with "near-perfect" and approximate values in text; no
  error bars for them (Fig. 4, p. 8; reader's observation).
- No experiment gives a trained model more thoughts than its training used, or larger graphs
  (reader's observation); C1's "any C above the diameter" is about the construction only.
- Open question (reader's): superposition holds a set of candidates in one vector. For a stochastic
  game policy that could mean carrying several plans at once, but the result relies on a
  deterministic set operation (reachability), not on values or probabilities.

## Related

- related [[cheng2024compressed]]: also feeds a hidden state back, from a middle layer and trained to
  imitate CoT states; this paper feeds the final output
- related [[liu2025deliberation]]: latent thoughts produced in parallel, with no chain
- related [[vaswani2017attention]]: the architecture and sinusoidal positions the construction uses
- related: Hao et al. 2024, Coconut, whose method and ProsQA task this analyses (sibling batch, not
  on main yet)

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

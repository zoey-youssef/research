---
id: hewitt2019control
title: Designing and Interpreting Probes with Control Tasks
authors: [John Hewitt, Percy Liang]
year: 2019
venue: EMNLP 2019
url: https://arxiv.org/abs/1909.03368
arxiv: 1909.03368
doi:
pdf_sha256: 5fc41d60b1a9b8974f6a28dae562b9d118ace511e833d0107c6013583945426a
tags: [probing, selectivity, control-tasks, linear-probe, interpretability, nlp]
area: representation-learning
area2:
status: read
read: 2026-12-05
---

# Designing and Interpreting Probes with Control Tasks

## TL;DR

Control tasks give each word type a random label; a probe's selectivity is its accuracy on the real
task minus that on the control. On ELMo, default MLP probes are barely selective (4.5 on tagging) while
linear ones are far more so (26.0) at similar accuracy; dropout does not reliably help.

## Problem

High probe accuracy may mean the representation encodes a property, or that an expressive probe
learned the task itself: on a lossless representation, a strong enough probe with enough data can
learn any task (Sec. 1, p. 1). There was no consensus on probe design (Sec. 1, p. 2).

## Method

- A control task shares the linguistic task's input and output space. Each word type v draws a
  control behaviour C(v) independently at random, and every token of that type gets the output the
  behaviour specifies, whatever the context (Eq. 1, Sec. 2, p. 3).
- Part-of-speech (45 tags): C(v) is a tag, sampled from the empirical tag distribution (Sec. 2.1,
  footnote 2, p. 3).
- Dependency edge prediction (predict each token's head): C(v) is drawn uniformly from attach to
  self, to the first token, or to the last (Sec. 2.2, p. 3).
- The probe can only solve a control task by identifying the word type and memorising C(v). The
  ceiling is the share of evaluation tokens whose type occurs in training, plus chance on the rest
  (Sec. 2.3, pp. 3-4).
- Selectivity = linguistic task accuracy minus control task accuracy (Fig. 2, p. 2).
- Probes: linear softmax(Ah+b) or bilinear softmax(h_{1:T}^T A h_i + b), and MLPs with one or two
  ReLU hidden layers (Eq. 2-5, Sec. 3.1, p. 4).
- Complexity controls swept: rank or hidden size (default 1000; tagging {2,4,10,45}, dependency
  {5,10,50,100}); dropout (default 0; {0.2,...,0.8}); training sentences (default 39832; 4000, 400);
  weight decay (default 0; {0.01,0.1,1,10}); maximum gradient steps (default 100000; 50000 down to
  1500) (Sec. 3.2, pp. 4-5).
- Data: Penn Treebank standard splits, Stanford Dependencies, accuracies on the development set;
  representations from the 5.5B-word pretrained ELMo, mainly the first BiLSTM layer, ELMo1
  (Sec. 3.3, Sec. 3.4, p. 5).
- Layer study: ELMo1, ELMo2 and Proj0 (an untrained BiLSTM over ELMo's character-CNN word
  embeddings), default probes (Sec. 4.1, pp. 7-8).

## Assumptions

- A1: inputs fall into discrete types that recur between probe training and evaluation, so a random
  per-type function can be memorised (Sec. 2, Sec. 2.3, pp. 3-4)
- A2: the type identity can be recovered from the representation the probe reads (reader's
  inference, Sec. 2.3, p. 4)
- A3: the control task has the same output space as the real task, with random behaviour drawn
  independently per type (Sec. 2, Sec. 2.3, p. 3)
- A4: the data are English Penn Treebank part-of-speech and dependency heads (Sec. 3.3, p. 5)
- A5: the representations are ELMo layers, or the untrained Proj0 over ELMo's word embeddings
  (Sec. 3.4, Sec. 4.1, pp. 5-8)
- A6: probes are trained with Adam, learning-rate halving and the stopping rule of Sec. 3.2
  (Sec. 3.2, p. 5)

## Claims

- C1: With default settings (1000-dimensional, no dropout) on ELMo1 tagging, linear, MLP-1 and MLP-2
  probes reach 97.2, 97.3 and 97.3 accuracy but 71.2, 92.8 and 93.2 on the control, giving
  selectivity 26.0, 4.5 and 4.2 [A1, A2, A3, A4, A5, A6] (Table 1, p. 5)
- C2: On default dependency edge prediction, bilinear, MLP-1 and MLP-2 reach 89.0, 92.3 and 93.9
  accuracy and 82.4, 93.0 and 92.0 control, selectivity 6.6, -0.7 and 1.9: MLPs are more accurate
  and less selective [A1, A2, A3, A4, A5, A6] (Table 1, p. 5)
- C3: Linear and bilinear probes themselves have substantial capacity to memorise (control accuracy
  71.2 and 82.4) [A1, A2, A3, A4, A5, A6] (Sec. 3.5, Table 1, p. 5)
- C4: Dropout 0.4 does not consistently raise MLP selectivity: tagging MLP-1 goes 4.5 to 4.1 and
  MLP-2 4.2 to 3.4; dependency MLP-1 -0.7 to 0.7 and MLP-2 1.9 to 1.3. For the linear and bilinear
  probes it rises (26.0 to 29.8, 6.6 to 16.7) [A1, A2, A3, A4, A5, A6] (Table 1, Sec. 3.5, p. 5)
- C5: Smaller MLP hidden states (10 for tagging, 50 for dependencies) raise selectivity while keeping
  accuracy high, so MLP probes with hundreds or 1000 units are over-parameterised
  [A1, A2, A3, A4, A5, A6] (Sec. 3.5, Fig. 4, pp. 5-6)
- C6: Fewer training sentences raise selectivity effectively for tagging; for dependency edges they
  cost significant accuracy [A1, A2, A3, A4, A5, A6] (Sec. 3.5, Fig. 4, p. 6)
- C7: A suitable weight decay can give accurate and selective probes, especially for dependencies,
  but which value to use is not clear in advance [A1, A2, A3, A4, A5, A6] (Sec. 3.5, Fig. 4, p. 6)
- C8: Early stopping, in the range tested, barely changes tagging selectivity but improves it for
  MLP dependency probes [A1, A2, A3, A4, A5, A6] (Sec. 3.5, Fig. 4, p. 6)
- C9: Hand-picked selective probes give, for tagging, linear 97.0 accuracy / 33.0 selectivity, MLP-1
  97.2 / 16.6, MLP-2 97.2 / 15.4; for dependencies, bilinear 91.0 / 7.9, MLP-1 90.5 / 6.2, MLP-2
  92.8 / 3.0 [A1, A2, A3, A4, A5, A6] (Table 1, p. 5)
- C10: Even after complexity control the most selective probes tested are linear or bilinear, and
  need no hyperparameter search for it; yet MLPs stay the most accurate on dependency edges, which
  suggests some syntactic information is not available to a bilinear function
  [A1, A2, A3, A4, A5, A6] (Sec. 3.6, p. 7)
- C11: Comparing ten linear and ten MLP-1 default tagging probes by hand, the largest share of the
  MLP's gain, by far, was on adjective versus noun, while the linear probe was considerably less prone to tag -s proper
  nouns as plural proper nouns; the authors hypothesise the MLP combines spurious cues
  [A4, A5, A6] (Sec. 3.6, p. 7)
- C12: On tagging, ELMo1 beats ELMo2 in accuracy (linear 97.2 vs 96.6) but ELMo2 is more selective
  (31.4 vs 26.0; MLP-1 8.8 vs 4.5), so accuracy alone may reflect how easily word identity is read
  from ELMo1 [A1, A2, A3, A4, A5, A6] (Sec. 4.2, Table 2, p. 8)
- C13: Proj0 matches ELMo2 closely in tagging accuracy (linear 96.3 vs 96.6; MLP-1 97.1 vs 97.0) but
  is less selective (20.6 vs 31.4; 1.6 vs 8.8), which a comparison of accuracies alone would miss
  [A1, A2, A3, A4, A5, A6] (Sec. 4.2, Table 2, p. 8)
- C14: On dependency edges, accuracy / selectivity for bilinear probes are Proj0 79.9 / -4.3, ELMo1
  89.7 / 6.7, ELMo2 84.5 / 6.2, and for MLP-1 86.5 / -9.0, 92.5 / -1.0, 89.5 / 1.4
  [A1, A2, A3, A4, A5, A6] (Table 2, p. 8)

## Implementation notes

- Adam; halve the learning rate on each epoch without a new minimum development loss; stop after 4
  such epochs in a row, or at 100000 steps (about 40 epochs) (source: Sec. 3.2, p. 5).
- Rank constraint: factor the probe matrix A = LR with inner size l; MLP hidden size equals l.
  Weight decay is not normalised by batch size. Dropout applies to the input, and for MLPs also to
  each hidden layer's output (source: Sec. 3.2, pp. 4-5).
- Batch size and initial learning rate are not stated in the paper (source: assumption, from reading
  it). Code and data are on CodaLab (source: Sec. 6, p. 9).
- For game encoders (our use): a "type" must be a recurring discrete identity the encoder can see,
  for example a sprite or object kind; give each a random label from the real task's label set, drawn
  with the real label frequencies. Frames or full states rarely repeat, so a per-frame random label
  is not this control (source: assumption).
- For regression probes (positions, velocities) the paper defines nothing; a random per-type target
  and a difference of R^2 would be our own construction (source: assumption).
- A holdout-game evaluation breaks A1 if the held-out game's types never occur in probe training:
  the control then sits at chance and selectivity is uninformative. Measure selectivity within
  games, and transfer separately (source: assumption).

## Limitations / open questions

- Only English, one treebank, ELMo and two tasks (Sec. 3.3, Sec. 3.4, p. 5).
- No single complexity control works over a broad range of settings (Sec. 3.5, pp. 5-6).
- Internal inconsistency: the text says the default bilinear probe has selectivity 16.7 against
  MLP-2's 1.3; Table 1 gives 6.6 and 1.9 for defaults, and 16.7 and 1.3 are its dropout-0.4 rows
  (Sec. 3.5, Table 1, p. 5).
- Internal inconsistency: Sec. 4.2 says ELMo2 probes are more selective than ELMo1 probes across all
  probes and both tasks; Table 2's bilinear dependency row has ELMo2 lower (6.2 vs 6.7) (p. 8).
- Internal inconsistency: Table 1's caption says all designed tagging probes use rank 10 and MLP-2
  dependency uses rank 50; the text says ranks 10 and 45 for linear and MLP tagging probes and
  weight decay 0.1 for MLP dependency probes (Table 1, Sec. 3.5, pp. 5-6).
- The text says six complexity controls were tried; Sec. 3.2 and Fig. 4 have five (pp. 4-6).
- The text says dropout raised selectivity only for dependency MLP-1; that holds among MLPs only,
  since linear and bilinear probes rose too (Table 1, p. 5).
- A few Table 1 selectivities differ by 0.1 from the difference of the rounded accuracies (p. 5).
- Table 2's ELMo1 dependency figures (89.7 / 6.7, 92.5 / -1.0) differ slightly from Table 1's
  (89.0 / 6.6, 92.3 / -0.7) (pp. 5-8).
- Open question (reader): designed settings were hand-picked by selectivity and reported on the same
  development set; no test-set or seed variance is given.
- Open question (reader): selectivity bounds memorisation of type identity, not other ways a probe
  can compute the task from the representation, and no threshold for "selective enough" is given.

## Related

- related [[kipf2022conditional]]: uses MLP probes on slots without a control task.
- related [[jiang2026olaf]]: compares encoders by linear-probe F1.
- related [[alain2017probes]]: introduced linear probes on
  intermediate layers; this paper asks what such a probe learns by itself.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

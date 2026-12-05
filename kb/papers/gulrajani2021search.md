---
id: gulrajani2021search
title: In Search of Lost Domain Generalization
authors: [Ishaan Gulrajani, David Lopez-Paz]
year: 2021
venue: ICLR 2021 (read as arXiv v1 preprint)
url: https://arxiv.org/abs/2007.01434
arxiv: 2007.01434
doi:
pdf_sha256: 92ea5bb1b5beed6af39f54de49cec2e1acc5450b021410a518cd54cc56e60dd4
tags: [domain-generalization, model-selection, benchmark, domainbed, erm, evaluation-protocol, holdout]
area: generalization
area2:
status: read
read: 2026-12-05
---

# In Search of Lost Domain Generalization

## TL;DR

DomainBed compares 9 domain-generalisation algorithms on 7 image datasets under 3 explicit model
selection methods. A carefully tuned ERM is competitive everywhere: no method beats its average by
more than about one point, and the choice of selection method changes results.

## Problem

Published domain-generalisation results differ in datasets, architectures and hyperparameter
selection, often unstated and possibly using test data, so algorithms can't be compared
(Sec. 1, p. 2, Sec. 3, p. 3). Setup: labelled data from d_tr domains, no data at all from the test
domain (unlike domain adaptation, which has unlabeled test data) (Sec. 2, pp. 2-3, Table 2).

## Method

- **Selection methods** (Sec. 3.1, p. 4):
  - *Training-domain validation*: split each training domain, pool the validation parts, pick the
    most accurate model. Assumes train and test examples are similarly distributed.
  - *Leave-one-domain-out*: for each hyperparameter setting train d_tr models, each holding one
    training domain out; average held-out accuracy; pick the best and retrain on all d_tr domains.
    Assumes domains are drawn from a meta-distribution.
  - *Oracle* (test-domain validation): at most 20 queries per algorithm, one per hyperparameter
    draw, no early stopping (final checkpoint only). The authors do not consider it a valid
    benchmarking method.
- **Recommendations**: (1) an algorithm should specify its own model selection method; (2)
  oracle results must be disclosed as such, with a policy limiting test-domain access (p. 4).
- **Algorithms**: ERM, group DRO, inter-domain Mixup, MLDG, DANN, class-conditional DANN (C-DANN),
  CORAL, MMD, IRM (Sec. 4.2, p. 6).
- **Datasets**: Colored MNIST (3 domains), Rotated MNIST (6), VLCS (4), PACS (4), Office-Home (4),
  Terra Incognita (4), DomainNet (6) (Table 3, p. 5, App. C, p. 24).
- **Protocol**: every leave-one-domain-out split of each dataset is a test configuration; random
  search of 20 trials per algorithm and test domain; each domain split 80/20 (train and final
  evaluation / hyperparameter selection); the whole study repeated 3 times with all random choices
  redrawn; reported mean and standard error; 45,900 networks (Sec. 5, p. 7).
- **Choices**: ImageNet ResNet-50 fine-tuned with batch norm frozen and dropout before the head (a
  small ConvNet for the MNIST sets); crops, flips, colour jitter, 10% grayscale on non-MNIST data;
  Rotated MNIST splits all digits across domains instead of reusing 1000 (Sec. 4.3, p. 6,
  App. D.1, p. 25).

## Assumptions

- A1: image classification with a label set shared by all domains (reader's inference, Sec. 4.1, p. 5)
- A2: no data from the test domain at training time, labelled or not (Sec. 2, p. 3)
- A3: ImageNet-pretrained ResNet-50 for the five non-MNIST datasets, the small ConvNet for the two MNIST ones (App. D.1, p. 25)
- A4: the stated data augmentations on non-MNIST datasets, none on MNIST (Sec. 4.3, p. 6)
- A5: hyperparameters from a 20-trial random search over the distributions of Table 8 (Sec. 5, p. 7, App. D.2, p. 26)
- A6: one domain held out at a time, training on all the others (Sec. 5, p. 7)
- A7: each domain has labelled data to split for training and validation (Sec. 3.1, p. 4)

## Claims

- C1: A domain-generalisation algorithm without a model-selection strategy is incomplete; hyperparameter selection is itself a learning problem needing assumptions about how test data relate to training data [A2] (Sec. 3, pp. 3-4)
- C2: This ERM beats the best previously published average on Rotated MNIST (98.0 vs 97.2), PACS (85.7 vs 84.5), VLCS (77.4 vs 75.9) and Office-Home (67.5 vs 65.5) under training-domain validation, though not on every domain; the authors suspect ResNet-50, augmentation, tuning and (Rotated MNIST) more data, and say this does not refute that prior methods could improve with the same techniques [A1, A2, A3, A4, A5, A6, A7] (Table 1, p. 2, Sec. 5.1, p. 7)
- C3: Training-domain validation, 7-dataset average accuracy: CORAL 67.2, Mixup 67.1, ERM 67.0, MLDG 66.8, MMD 66.8, DANN 66.4, C-DANN 66.1, IRM 66.0, DRO 65.5 [A1, A2, A3, A4, A5, A6, A7] (Table 4, p. 8)
- C4: Leave-one-domain-out selection, same average: MMD 64.7, MLDG 64.2, CORAL 63.9, ERM 63.8, Mixup 63.6, IRM 62.9, DRO 61.8, DANN 61.2, C-DANN 61.1 [A1, A2, A3, A4, A5, A6, A7] (Table 4, p. 8)
- C5: Oracle selection, same average: MMD 69.4, IRM 69.2, MLDG 69.1, CORAL 69.1, Mixup 69.0, ERM 68.9, C-DANN 68.7, DRO 68.4, DANN 68.2 [A1, A3, A4, A5, A6] (Table 4, p. 8)
- C6: Under any one selection method no algorithm improves on ERM's average by more than one point; the authors don't claim these methods can't improve on ERM. Per dataset, margins can be much larger, up to 11.7 points (oracle selection, Colored MNIST: IRM 70.2 vs ERM 58.5; under leave-one-domain-out, MMD 42.6 vs ERM 34.2) [A1, A2, A3, A4, A5, A6, A7] (Table 4, p. 8, Sec. 5.1, p. 7)
- C7: Training-domain validation outperforms leave-one-domain-out across multiple datasets and algorithms (on the 7-dataset average, for all nine: ERM 67.0 vs 63.8), but enabled no algorithm to beat ERM significantly; the better oracle results (about +2 points) suggest headroom [A1, A3, A4, A5, A6, A7] (Sec. 5.1, p. 7, Table 4, p. 8)
- C8: On Colored MNIST's 0.9 test domain (colour correlation reversed), every algorithm scores about 10% under training-domain validation (10.0 to 10.5); under oracle selection IRM reaches 65.2, MMD 50.2, C-DANN 40.5, DRO 37.4 and ERM 30.0 [A1, A2, A5, A6, A7] (App. B.1, p. 17)
- C9: Leave-one-domain-out selection can fail badly for adversarial alignment: on Rotated MNIST DANN averages 89.1±5.5 and C-DANN 96.3±1.0 against ERM's 98.0, with per-domain drops to 78.1±16.5 (DANN, 15°) and 73.7 (C-DANN, 0°); under the other two methods both are near 98 [A1, A5, A6] (Table 4, p. 8, App. B.2, p. 18)
- C10: Data augmentation acts as feature removal: it should improve out-of-distribution results if it cancels the spurious correlations that vary between domains (a conjecture, not tested by ablation) [] (Sec. 6, p. 8)
- C11: Each algorithm assumes a different, untestable invariance, so which works depends on the problem; the authors see promise in test-time self-adaptation [A2] (Sec. 6, p. 9)

## Implementation notes

- Adam for all models (source: App. D.3, p. 26)
- ResNet settings: default lr 5e-5, batch 32; search lr 10^U(-5,-3.5), batch 2^U(3,5.5). Non-ResNet: lr 1e-3, batch 64; search 10^U(-4.5,-3.5), 2^U(3,9). Dropout in {0, 0.1, 0.5}; weight decay 0 on MNIST, else 10^U(-6,-2) (source: Table 8, App. D.2, p. 26)
- DANN/C-DANN: λ 10^U(-2,2), discriminator steps 2^U(0,3), gradient penalty 10^U(-2,1), β1 in {0, 0.5} (source: Table 8, App. D.2, p. 26)
- IRM: λ default 100, search 10^U(-1,5); penalty annealing 500 iterations, search 10^U(0,4). Mixup α 10^U(0,4); DRO η, MMD γ and MLDG β 10^U(-1,1) (source: Table 8, App. D.2, p. 26)
- Training length and checkpoint frequency are not stated; App. E only shows them as per-dataset constants (example 2500 steps, every 300) (source: App. E, p. 27)
- Code: github.com/facebookresearch/DomainBed, marked "coming soon" in this version, not read (source: Sec. 4, p. 5)
- Games-as-domains holdout: report ERM with the same tuning budget next to any invariance method; select on held-out episodes of training games (cheap) and, if affordable, leave-one-game-out inside the training set; never on the test game, or label it oracle and cap the queries (source: assumption)
- A holdout matrix of games x skills needs at least three seeds of the whole sweep, including hyperparameter draws, for the error bars to cover selection noise (source: assumption)
- Leave-one-domain-out costs one model per training domain per hyperparameter draw (source: Sec. 3.1, p. 4)

## Limitations / open questions

- Oracle numbers can be optimistic (test distribution access) or pessimistic (20-query cap) (Sec. 3.1, p. 4)
- It is unclear whether domain generalisation should be expected on these datasets at all (cartoons from photos), what upper bound is reachable, or whether the datasets are realistic (Sec. 6, pp. 8-9)
- Which selection method is right is not settled (Sec. 5.1, p. 7)
- Evidence is image classification only; no sequential decision making, and test performance there depends on the policy's own state distribution (reader's note)
- Inconsistency: App. C gives Colored MNIST domains {0.1, 0.3, 0.9}; the App. B.1 columns are 0.1, 0.2, 0.9 and Table 3 shows +90%, +80%, -90% (p. 5, p. 17, p. 24)
- Inconsistency: App. B.1's first table labels DANN and C-DANN "ADA" and "CondADA" (p. 17)
- Reader's check: the Table 4 averages recompute from its seven columns to within 0.1 (rounding); this version is arXiv v1, so the ICLR version's numbers and algorithm list may differ (Table 4, p. 8)
- Open question: all algorithms share the 20-trial budget, though those with more hyperparameters (DANN, C-DANN) search a larger space; how much of their deficit is that?

## Related

- related [[ganin2016domain]]: DANN is one of the benchmarked algorithms and does not beat ERM on average here
- related [[kirk2023survey]]: the leave-one-domain-out protocols parallel its zero-shot train/test context splits
- uses [[arjovsky2020invariant]]: benchmarks IRMv1 and Colored MNIST
- Zhao et al. 2019 (zhao2019invariant, same batch): cited as a criticism of invariant features

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

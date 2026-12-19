---
id: knowledge-distillation-methods
title: Which general distillation methods transfer the most at a given student size, and under which conditions?
areas: [distillation-compression, rl-algorithms]
queries: [knowledge distillation student teacher soft targets, distilled student smaller retains accuracy of teacher, intermediate features attention transfer hint student, pre-trained student task distillation bert smaller faster, policy distillation loss kl mse student-driven sampling]
updated: 2026-12-07
---

# Which general distillation methods transfer the most at a given student size, and under which conditions?

## Question

At a fixed student size, which method keeps the most of the teacher's score: soft targets, features
or attention, initialising the student first, or, for policies, the output loss and data? What does
each need of teacher, student and data? Our setting: a small per-game 60 Hz pixel student distilled
from a generalist teacher, scored against the teacher.

## Short answer

- **No method wins everywhere; the KB compares methods only inside one paper's setup.** Attention
  transfer and output distillation each win two of four CIFAR-10 pairs ([[zagoruyko2017paying#C2]]).
- **Output distillation is the common baseline.** Soft targets bring a same-size speech model
  to 60.8% frame accuracy against 61.1% for the ensemble it copies ([[hinton2014distilling#C6]]);
  with CIFAR settings, KD did not help an ImageNet ResNet-18 from a ResNet-34 ([[zagoruyko2017paying#C9]]).
- **Hints help small CNN students in FitNets' setup, not everywhere.** At ~30M multiplications hints train
  deeper students than KD can ([[romero2015fitnets#C6]]); on AFLW at 15× fewer multiplications, 2.55% error
  against 4.58% with KD ([[romero2015fitnets#C5]]); at 5 and 11 layers the two are within about 0.2 points
  ([[romero2015fitnets#C7]]). KD beat AT in two of Zagoruyko's four pairs: the same 0.2M student gained more
  from KD with a WRN-16-2 teacher, from AT with a WRN-40-1 ([[zagoruyko2017paying#C1]], [[zagoruyko2017paying#C2]]): open.
- **Small transformer students need a good start, and the task stage matters more in TinyBERT.** A pre-trained
  student learns far more than one that is not (MNLI Tiny 72 against 61, [[turc2019well#C3]]), but in TinyBERT
  dropping task distillation or augmentation costs about 7 points against 3.1 for general distillation
  ([[jiao2020tinybert#C7]]). At 3 to 6 layers of width 384, MiniLM beat TinyBERT and soft-label KD in all nine cells ([[wang2020minilm#C5]]).
- **For policies, from per-game teachers' trajectories:** KL on sharpened Q-values (τ = 0.01) beat NLL and MSE
  with the teacher's architecture on 4 games ([[rusu2016policy#C1]]); a student with 7% of the teacher's
  parameters reached a 101.7% geometric mean over 10 games, per game 49% to 164% ([[rusu2016policy#C4]]). In
  tabular grid worlds, student-driven data recovered returns about 3× faster with a peaked teacher, shrinking
  to nothing as it flattens ([[czarnecki2019distilling#C5]], [[czarnecki2019distilling#C7]]).
- **For our setting it is a conjecture:** feature and attention losses need maps that line up,
  which a generalist teacher of another architecture may not give (block below).

## Evidence

### Output distillation (soft targets)

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[hinton2014distilling#C2]] | On MNIST, a 2×800 net without regularisation made 146 errors; regularised only by matching soft targets (T = 20) of a 2×1200 net (67 errors) it made 74 | [[hinton2014distilling#A1]], [[hinton2014distilling#A2]], [[hinton2014distilling#A3]], [[hinton2014distilling#A5]] | read | - |
| [[hinton2014distilling#C3]] | Students with 300 or more units per layer gave fairly similar results at all T above 8; with 30 units, T from 2.5 to 4 was significantly better | [[hinton2014distilling#A1]], [[hinton2014distilling#A2]], [[hinton2014distilling#A3]], [[hinton2014distilling#A5]] | read | - |
| [[hinton2014distilling#C6]] | Speech, 85M parameters: baseline 58.9% frame accuracy, 10-model ensemble 61.1%, one distilled model of the same architecture 60.8% | [[hinton2014distilling#A1]], [[hinton2014distilling#A2]], [[hinton2014distilling#A3]], [[hinton2014distilling#A5]] | read | - |
| [[hinton2014distilling#C7]] | With 3% of the speech data, soft targets from a model trained on all the data give 57.0% against 44.5% with hard targets (full-data baseline 58.9%) | [[hinton2014distilling#A1]], [[hinton2014distilling#A2]], [[hinton2014distilling#A3]], [[hinton2014distilling#A5]] | read | - |
| [[zagoruyko2017paying#C9]] | KD did not help ImageNet ResNet-18 from ResNet-34: with the CIFAR settings it hurt convergence; a same-architecture run converged much more slowly (not run to the end) | [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |

### Intermediate signals in convolutional students

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[romero2015fitnets#C1]] | On CIFAR-10 a 19-layer FitNet (~2.5M) reaches 91.61%, above its ~9M teacher (90.18%) | [[romero2015fitnets#A1]], [[romero2015fitnets#A2]], [[romero2015fitnets#A3]], [[romero2015fitnets#A4]] | read | - |
| [[romero2015fitnets#C5]] | AFLW (teacher 4.21% error): 15× fewer multiplications, 4.58% with KD and 2.55% with hints; 2.5× fewer, 1.95% and 1.85% | [[romero2015fitnets#A1]], [[romero2015fitnets#A2]], [[romero2015fitnets#A3]], [[romero2015fitnets#A4]] | read | - |
| [[romero2015fitnets#C6]] | At ~30M multiplications, labels alone train no net deeper than 5 layers, KD up to 7, hints also 9 and 11 | [[romero2015fitnets#A1]], [[romero2015fitnets#A2]], [[romero2015fitnets#A3]], [[romero2015fitnets#A4]] | read | - |
| [[romero2015fitnets#C7]] | At ~107M multiplications, 7 layers: 89.45% with KD, 90.1% with hints; at 5 and 11 layers within about 0.2 points (KD ahead at 5) | [[romero2015fitnets#A1]], [[romero2015fitnets#A2]], [[romero2015fitnets#A3]], [[romero2015fitnets#A4]] | read | - |
| [[romero2015fitnets#C9]] | The smallest FitNet (~250K, 36× fewer parameters) is 13.36× faster than the teacher at 89.01% against 90.18% | [[romero2015fitnets#A1]], [[romero2015fitnets#A2]], [[romero2015fitnets#A3]], [[romero2015fitnets#A4]] | read | - |
| [[zagoruyko2017paying#C1]] | CIFAR-10 error, student / AT / full activations / KD / AT+KD / teacher: WRN-16-1 (0.2M) from WRN-16-2 8.77 / 7.93 / 8.51 / 7.41 / 7.51 / 6.31; WRN-16-1 from WRN-40-1 8.77 / 8.25 / 8.62 / 8.39 / 8.01 / 6.58; WRN-16-2 from WRN-40-2 6.31 / 5.85 / 6.24 / 6.08 / 5.71 / 5.23 (pairs 2-4 of four) | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |
| [[zagoruyko2017paying#C2]] | Neither AT nor KD always wins (KD in the first two pairs, AT in the last two); AT+KD beats both in three pairs | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |
| [[zagoruyko2017paying#C3]] | Attention maps give more than FitNets-style L2 transfer of the full activations, whose gain was minimal | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |
| [[zagoruyko2017paying#C7]] | Fine-tuning ResNet-18 from ResNet-34, error on CUB / MIT Scenes: student 28.5/28.2, KD 27/28.1, AT 27/27.1, teacher 26.5/26 | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |
| [[zagoruyko2017paying#C8]] | ImageNet ResNet-18 from ResNet-34 with AT: top-1 error 30.4 to 29.3 (teacher 26.1) | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] | read | - |
| [[zagoruyko2017paying#C11]] | With KD, AT adds very little training cost: the teacher's maps come from the forward pass KD already needs | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A4]] | read | - |

### Small transformer students

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[turc2019well#C3]] | Not pre-training the student costs much: PD / distillation alone, MNLI Tiny 72/61, Mini 78.5/66, Base 84/70 (teacher 86) | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A4]], [[turc2019well#A5]] | read | - |
| [[turc2019well#C4]] | On Amazon reviews Mini with PD matches the teacher (31× smaller, 16× faster); distillation alone needs Base, 10× larger | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A4]], [[turc2019well#A5]], [[turc2019well#A6]] | read | - |
| [[turc2019well#C11]] | At a fixed parameter budget prefer depth to width, above all when pre-trained (SST-2: 2L/768H worse than 6L/512H) | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A4]], [[turc2019well#A5]] | read | - |
| [[turc2019well#C12]] | 6L/768H, transfer set equal to the labelled set, GLUE test: PD 82.1, patient KD 81.7, PF 81.6; dev: PD 84.4, PF 82.8, DistilBERT 82.3 | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A5]] | read | - |
| [[turc2019well#C13]] | Transferring intermediate activations gave only slight gains, smaller than pre-training's and not complementary (no numbers) | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A5]] | read | - |
| [[jiao2020tinybert#C1]] | TinyBERT4 (14.5M) is 7.5× smaller and 9.4× faster than BERT-base, 77.0 against 79.5 on the GLUE test average | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]] | read | - |
| [[jiao2020tinybert#C7]] | Removing task distillation or augmentation costs about 7 points (75.6 to 68.5, 68.4); removing general distillation 3.1, mostly CoLA (50.8 to 40.8) | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]] | read | - |
| [[jiao2020tinybert#C8]] | Removing all Transformer-layer losses drops 75.6 to 56.3, attributed to losing the student's initialisation | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]] | read | - |
| [[jiao2020tinybert#C9]] | Attention matching matters more than hidden-state matching (71.0 without attention, 72.9 without hidden states) | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]] | read | - |
| [[jiao2020tinybert#C16]] | Direct pre-training then task distillation averages 63.6, against 68.4 when initialised by general distillation | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A5]] | read | - |
| [[jiao2020tinybert#C17]] | General distillation alone gives 61.1 against 63.9 for the directly pre-trained BERT-tiny | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A5]] | read | - |
| [[sanh2019distilbert#C8]] | Removing the distillation loss costs 2.96 GLUE points, the cosine hidden-state loss 1.46, the masked-LM loss 0.31 | [[sanh2019distilbert#A1]], [[sanh2019distilbert#A2]], [[sanh2019distilbert#A3]], [[sanh2019distilbert#A4]] | read | - |
| [[sanh2019distilbert#C9]] | Random initialisation instead of copying every other teacher layer costs 3.69 points, the largest drop | [[sanh2019distilbert#A1]], [[sanh2019distilbert#A2]], [[sanh2019distilbert#A3]], [[sanh2019distilbert#A4]] | read | - |
| [[wang2020minilm#C5]] | SQuAD 2.0 / MNLI-m / SST-2, soft-label KD, TinyBERT, MiniLM, same data: 6x384 (22M) 67.9/79.6/89.8, 71.6/81.4/90.2, 72.4/82.2/91.0; 4x384 (19M) 65.3/77.7/88.8, 66.7/79.2/88.5, 69.4/80.3/90.2; 3x384 (17M) 59.9/75.2/88.0, 63.6/77.4/88.4, 66.2/78.8/89.3 | [[wang2020minilm#A1]], [[wang2020minilm#A2]], [[wang2020minilm#A3]], [[wang2020minilm#A4]] | read | - |
| [[wang2020minilm#C9]] | Distilling only the last layer beats the same losses layer to layer with TinyBERT's mapping (6x384: 71.6/81.8/90.6) | [[wang2020minilm#A1]], [[wang2020minilm#A2]], [[wang2020minilm#A3]], [[wang2020minilm#A4]] | read | - |
| [[sun2020mobilebert#C8]] | Without the operational optimisations, feature-map transfer gives the largest gain over a normally pre-trained student, not on every task (MNLI-m 81.1 to 83.8 on top of PD; on SST-2 PD's gain is larger) | [[sun2020mobilebert#A1]], [[sun2020mobilebert#A3]], [[sun2020mobilebert#A4]], [[sun2020mobilebert#A5]] | read | - |

These losses need equal head counts or a teacher built for the student ([[jiao2020tinybert#A1]],
[[wang2020minilm#A2]], [[sun2020mobilebert#A1]]); the last-layer loss frees depth and width only ([[wang2020minilm#C1]]).

### Compatibility: initialise the small transformer student first

The combined statement, conditional on the open rows: a small text transformer distils better
from an initialisation than from none, whether pre-trained ([[turc2019well#C3]]) or general-distilled
([[jiao2020tinybert#C7]], 3.1 points, mostly CoLA), and general distillation beat direct pre-training in TinyBERT's setup ([[jiao2020tinybert#C16]]).

Assume:
- S1: one small text transformer per task, distilled from a fine-tuned BERT-size teacher

| Claim | Assumptions |
|---|---|
| [[turc2019well#C3]] | [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A4]], [[turc2019well#A5]] |
| [[jiao2020tinybert#C7]] | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]] |
| [[jiao2020tinybert#C16]] | [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A5]] |

Union: S1, [[turc2019well#A1]], [[turc2019well#A2]], [[turc2019well#A3]], [[turc2019well#A4]], [[turc2019well#A5]], [[jiao2020tinybert#A1]], [[jiao2020tinybert#A2]], [[jiao2020tinybert#A3]], [[jiao2020tinybert#A4]], [[jiao2020tinybert#A5]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[turc2019well#A4]] / [[jiao2020tinybert#A3]] | unverified | Turc distils on a large unlabelled transfer set; TinyBERT's comparison uses the labelled task set | paper: both initialisations compared on one transfer set |
| [[turc2019well#A4]] / [[jiao2020tinybert#A4]] | unverified | TinyBERT's C7 run distils on augmented task data; Turc's transfer set is not augmented | paper: the initialisation effect with and without augmentation |
| [[turc2019well#A5]] / [[jiao2020tinybert#A1]] | unverified | Turc's students have H/64 heads (Tiny has 2); TinyBERT's need the teacher's head count | paper: an initialisation comparison across head counts |

### Policies: the output loss, the data and the size

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[rusu2016policy#C1]] | Teacher's architecture, 4 games, percent of DQN for MSE / NLL / KL (τ = 0.01): Breakout 33.9 / 77.6 / 94.7, Q*bert 122.2 / 147.6 / 155.0 | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[rusu2016policy#C2]] | τ = 0.01 was best of 1.0 to 0.001 on 4 games: sharpening, not softening, the teacher's Q-values | [[rusu2016policy#A1]], [[rusu2016policy#A4]] | read | - |
| [[rusu2016policy#C4]] | A student with 7% of DQN's parameters reaches 101.7% geometric mean over 10 games, 6 of 10 at or above the teacher | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[green2019distillation#C4]] | PPO teacher's action probabilities on its own play: students at 25% and about 6% of the body parameters reach 94% and 85% geometric mean over 10 games | [[green2019distillation#A1]], [[green2019distillation#A2]], [[green2019distillation#A3]], [[green2019distillation#A4]], [[green2019distillation#A5]], [[green2019distillation#A7]], [[green2019distillation#A8]] | read | - |
| [[rusu2016policy#C10]] | Distillation worked without an iterative scheme and without the student controlling its training data | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] | read | - |
| [[czarnecki2019distilling#C5]] | Tabular grid worlds: student-driven distillation recovers the teacher's returns in about 3× fewer steps than teacher-driven with a peaked teacher; the gain shrinks to nothing as the teacher flattens ([[czarnecki2019distilling#C7]]) | [[czarnecki2019distilling#A2]], [[czarnecki2019distilling#A4]], [[czarnecki2019distilling#A6]], [[czarnecki2019distilling#A7]] | read | - |
| [[czarnecki2019distilling#C6]] | Student-driven sampling matches the teacher better on the student's own states; teacher-driven wins only under the teacher's state distribution | [[czarnecki2019distilling#A2]], [[czarnecki2019distilling#A4]], [[czarnecki2019distilling#A6]], [[czarnecki2019distilling#A7]] | read | - |
| [[czarnecki2019distilling#C10]] | Minimising H×(teacher‖student) replicates the teacher; the reverse drives the student to the teacher's most probable action | [[czarnecki2019distilling#A1]], [[czarnecki2019distilling#A4]] | read | - |
| [[ross2011reduction#C11]] | Super Mario Bros. from a planner expert, linear students: DAgger (student-visited states) beat SMILe and SEARN; training on expert data alone stagnated | [[ross2011reduction#A1]], [[ross2011reduction#A2]] | read | - |
| [[schmitt2018kickstarting#C11]] | A large multi-task student kickstarted from large single-task teachers beats distillation loss alone by a widening margin; own-reward learning is needed to beat the teacher | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A5]], [[schmitt2018kickstarting#A6]] | read | - |
| [[schmitt2018kickstarting#C7]] | Decaying the distillation weight quickly matters | [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]], [[schmitt2018kickstarting#A3]], [[schmitt2018kickstarting#A4]], [[schmitt2018kickstarting#A6]], [[schmitt2018kickstarting#A7]] | read | - |
| [[parisotto2016actor#C10]] | Feature regression speeds up Star Gunner much more than policy regression alone, but can hurt elsewhere | [[parisotto2016actor#A1]], [[parisotto2016actor#A2]], [[parisotto2016actor#A3]], [[parisotto2016actor#A4]] | read | - |

Student-driven gains come from tabular and linear students; kickstarting's needs reward, a decaying
weight and students at least as large as their teachers (the note's limitations). Policy student sizes and speed: the question page `policy-distillation-per-game-student`.

### Compatibility: a per-game pixel student

The combined statement, a **conjecture**: for a small per-game CNN student, adding an
attention-map loss ([[zagoruyko2017paying#C1]]) to a KL loss on sharpened teacher outputs
([[rusu2016policy#C1]]) would raise its score on its game over KL alone. A row conflicts, and in
[[zagoruyko2017paying#C1]]'s WRN-16-1 from WRN-16-2 pair AT+KD lost to KD alone (7.51 against 7.41 error).

Assume:
- S1: the teacher is one multi-game generalist, possibly not a CNN like the student
- S2: the student is a per-game CNN on pixels acting at 60 Hz
- S3: the measure is the student's score on its game against the teacher's

| Claim | Assumptions |
|---|---|
| [[zagoruyko2017paying#C1]] | [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]] |
| [[rusu2016policy#C1]] | [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]] |

Union: S1, S2, S3, [[zagoruyko2017paying#A1]], [[zagoruyko2017paying#A2]], [[zagoruyko2017paying#A3]], [[zagoruyko2017paying#A4]], [[rusu2016policy#A1]], [[rusu2016policy#A2]], [[rusu2016policy#A3]], [[rusu2016policy#A4]], [[rusu2016policy#A5]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[zagoruyko2017paying#A1]] / S1 | conflicts | AT compares spatial maps of two CNNs; a teacher of another architecture has none at the student's resolution | paper: attention or feature transfer from a non-convolutional teacher to a CNN student |
| [[zagoruyko2017paying#A4]] / S1 | unverified | AT's teacher sees the student's input; a generalist may take other inputs (context, game id) | paper: feature transfer between models with different inputs |
| [[zagoruyko2017paying#A3]] / [[rusu2016policy#A1]] | unverified | AT is shown with ground-truth labels in classification; policy distillation has teacher Q-values and no labels | paper: attention transfer in policy distillation |
| [[rusu2016policy#A1]] / S1 | unverified | KL with τ = 0.01 sharpens per-action values; a generalist may give only an action distribution, which [[green2019distillation#C4]] distils with KL alone, comparing no other loss | paper: output-loss comparisons from action distributions |
| [[rusu2016policy#A2]] / S1 | unverified | Rusu's teacher is trained for each game; ours is one teacher for all | experiment: the KL student from a multi-game teacher, scored against that teacher |
| [[rusu2016policy#A3]] / S1 | unverified | Rusu's student sees the teacher's 4-frame input; a generalist may see more context | paper: distillation from a teacher with a longer context than the student |
| [[rusu2016policy#A3]] / S2 | unverified | Rusu trains on teacher trajectories only; our student acts every frame in its own states, where student-driven data helped in tabular and linear settings ([[czarnecki2019distilling#C5]], [[ross2011reduction#C11]]) | paper: teacher- against student-driven data for a pixel policy student |
| [[rusu2016policy#A4]] / S2 | unverified | Atari from human starts with 5% random actions; our games and frame rate differ | experiment: the KL student on one of our 60 Hz games |

## Conflicts

- [[romero2015fitnets#C5]] and [[romero2015fitnets#C1]] have hints giving large gains, while [[zagoruyko2017paying#C3]]
  finds FitNets-style full-activation transfer gained minimally. Possibly setting: Romero's students are thin and
  deeper than KD can train ([[romero2015fitnets#C6]]), Zagoruyko's residual nets as deep as or shallower than their teachers. No note tests both: open.
- [[wang2020minilm#C2]] ranks MiniLM (80.4) above TinyBERT (79.1) at 6x768, while [[jiao2020tinybert#C18]] puts
  TinyBERT6 above MiniLM6's reported numbers on every task. Different setting: MiniLM ran TinyBERT without task
  distillation or augmentation, which TinyBERT's own numbers use (the MiniLM note's Related line).
- [[turc2019well#C13]] finds intermediate-layer transfer adds little to a pre-trained student, while
  [[jiao2020tinybert#C8]] and [[sun2020mobilebert#C8]] find layer losses give the largest gains.
  Partly explained: Jiao blames the lost initialisation, which Turc's students get from pre-training; but
  MobileBERT's was pre-trained too ([[sun2020mobilebert#A1]]). Open.
- [[rusu2016policy#C10]] (teacher-only data suffices) against [[czarnecki2019distilling#C5]]
  (student-driven data is about 3× faster with a peaked teacher): different setting, Atari with a DQN-like student
  ([[rusu2016policy#A3]]) against tabular policies ([[czarnecki2019distilling#A2]]).
- [[zagoruyko2017paying#C9]] (KD did not help on ImageNet) against [[hinton2014distilling#C6]] (KD nearly
  matches an ensemble): different setting, ImageNet on CIFAR settings against same-size speech.
- [[rusu2016policy#C2]] (sharpen, τ = 0.01) against [[hinton2014distilling#C3]] (soften, T above 2.5):
  different setting, Q-values ([[rusu2016policy#A1]]) against class logits ([[hinton2014distilling#A1]]).

## Gaps

- paper: output, hint and attention distillation compared on one student and teacher at several sizes.
- paper: feature or attention transfer in policy distillation from pixels, and across architecture
  families; the only control result is feature regression for transfer ([[parisotto2016actor#C10]]).
- paper: teacher- against student-driven data for a pixel policy student; the KB has it only for
  tabular and linear students ([[czarnecki2019distilling#C5]], [[ross2011reduction#C11]]), and with
  environment rewards added on-policy distillation can oscillate ([[czarnecki2019distilling#C3]]).
- paper: method comparisons at a fixed latency rather than a fixed parameter count; only a
  few claims give speed ([[romero2015fitnets#C9]], [[jiao2020tinybert#C1]], [[turc2019well#C4]]).
- experiment: KL alone against KL plus an attention-map loss for one per-game pixel student, scored against its teacher.

## What it means for us

For a per-game 60 Hz student, the best-supported starting point is output distillation with a KL loss on the
teacher's action outputs: on Atari a student at 7% of the teacher's size reached a 101.7% geometric mean over 10
games, but per game 49% to 164%, and our metric is the score on its one game. That came with a per-game teacher
of the same architecture and teacher-generated data, all unverified for a generalist. Losses on features or
attention need layers that line up, which a generalist of another architecture may not offer. Whether any loss
beyond the outputs, or student-driven data, raises the student's score on its game is untested in the KB: open
questions to measure, not assumptions to build on.

<!-- kb:written-against
czarnecki2019distilling status=read tldr=309907cf related=3ae00285 limitations=84d9073c experiments=d789759b C1=0f46a215 C2=5e54a10b C3=5570f1cb C4=c5418b87 C5=bcaa8433 C6=110ec42e C7=6d79306e C8=ffad415f C9=90526033 C10=08a633c3 C11=327fb600 C12=3ae156d6 C13=b12f4ec4 C14=5f1d64ec C15=8f64fa55 C16=92815fd2 A1=dc06930d A2=50e401fc A3=ac97c79c A4=fd92c62d A5=8744d908 A6=ec0e40e3 A7=42619c53
green2019distillation status=read tldr=8073bb68 related=952eb554 limitations=4593e039 experiments=d789759b C1=dbcdf9ef C2=9b061c86 C3=328321ab C4=2d5a548b C5=653f84bd C6=6fe37bbe C7=4c31a25a C8=1cd1c0a9 C9=e48b53c2 C10=e9f3cca6 A1=b09de38d A2=183f96f5 A3=61b12d59 A4=a42c1d98 A5=016f0324 A6=aa9f62a7 A7=db0b5e78 A8=59385124
hinton2014distilling status=read tldr=07c5ad15 related=d789759b limitations=c032a6f5 experiments=d789759b C1=bb3509c4 C2=e134dafe C3=03b6dc38 C4=3809a5da C5=e6b53ec0 C6=d3b0c27a C7=6e611822 C8=21a2a3f7 C9=2c0c259c C10=89ab95df A1=77cdd94a A2=7934d30f A3=3bca9381 A4=b47794bd A5=90523a14
jiao2020tinybert status=read tldr=41f12b23 related=09e4c8c8 limitations=5192f7e6 experiments=d789759b C1=f3f76048 C2=a3528c59 C3=3e10fa0c C4=68b64fff C5=e89e77a4 C6=d2aca6d8 C7=04ece98a C8=d5fb141d C9=0d1d6023 C10=05d64a7f C11=68c9f987 C12=58161d57 C13=14a8cbb1 C14=6ae9a677 C15=6caf20f4 C16=92f79230 C17=2981bfc6 C18=f8d28f14 A1=d31c17ca A2=dbdf739b A3=9953f77e A4=8f695f35 A5=c260f9a8
parisotto2016actor status=read tldr=8407b24a related=cf618c9b limitations=c0906a12 experiments=d789759b C1=96aa600b C2=194441fc C3=f3eb3753 C4=3cf3af61 C5=2fb5ac2e C6=160b57b5 C7=975aeac2 C8=284de76e C9=53415fb7 C10=c1eb889c C11=02fe0db8 C12=5fdf90f5 C13=311fc861 C14=f492d573 A1=8a0f542c A2=e91b7d6d A3=14cacf26 A4=0c1e2ea0 A5=f8411f55 A6=10e3337d A7=aff1945d A8=b646a0b3
romero2015fitnets status=read tldr=7c166e8c related=0d63ee7b limitations=395a1e1a experiments=d789759b C1=6e554445 C2=74d19729 C3=54ed0cbb C4=592cb3c2 C5=3edb2952 C6=fe3eee85 C7=227a824a C8=3678e4fe C9=b66861fc C10=19db97b7 C11=fca1f036 C12=fea5d8aa C13=04a99191 A1=a8c5c38c A2=f34b68c5 A3=5743d8d9 A4=5a9d788e
ross2011reduction status=read tldr=3bb854c7 related=d789759b limitations=d0c0b0f4 experiments=d789759b C1=c2e65d4a C2=2a538493 C3=469613f4 C4=dd2301cf C5=b35a9752 C6=753cf328 C7=3c5c1cd3 C8=12f4dc4e C9=81fb7149 C10=6f29bee3 C11=6c2965b1 C12=fca40a00 C13=a8000e4b C14=c12f1f90 A1=67b8cc58 A2=ab13d5b7 A3=01b4e3eb A4=1936b52a A5=f6123dcb A6=b43ec050 A7=9bebb7eb A8=b8de426f A9=6b572a13 A10=840682da
rusu2016policy status=read tldr=efc677d3 related=c633c2db limitations=d201294a experiments=d789759b C1=dec9367f C2=e192e146 C3=7df7378e C4=34a2a319 C5=9fa157dc C6=00276092 C7=c8912062 C8=0f01bdfd C9=bc2b417e C10=415cea27 C11=edff7224 A1=ad348f81 A2=7171d9da A3=4ea7a13f A4=26bbdc11 A5=0718709e A6=c97b2287
sanh2019distilbert status=read tldr=7dad0059 related=d9f70da6 limitations=4e27094c experiments=d789759b C1=03ab9f90 C2=a74b37f6 C3=5f5cde30 C4=65bafe6e C5=6f0cba02 C6=ca0e4db0 C7=f3eb3763 C8=865aeb24 C9=7c6153a9 C10=bba8ed7a C11=0e8811d9 C12=7bc42466 A1=fa8ccead A2=6d79d048 A3=9fc07ccc A4=999518f8
schmitt2018kickstarting status=read tldr=1569ad2c related=728e8fa7 limitations=cec7849a experiments=d789759b C1=badc5633 C2=36d49710 C3=8e460f88 C4=3f712069 C5=18e148c3 C6=0529337e C7=806499a2 C8=b3eee604 C9=888e42ea C10=21dbcd2e C11=3172de5f C12=e07e2620 C13=a14922e4 C14=9012551c C15=01deaff2 A1=7fe06a6a A2=a5bb1b95 A3=e138ace7 A4=4aa9f3c6 A5=d8ecc835 A6=4079d486 A7=af8e5080
sun2020mobilebert status=read tldr=451207f3 related=6f667ced limitations=d16f9360 experiments=d789759b C1=14750b34 C2=375ee575 C3=b8b8428b C4=3491c3c3 C5=e374d6bc C6=9820e54b C7=90dd3e38 C8=fea206be C9=072df66a C10=903e7a29 C11=7477005d C12=0f2abfde A1=545a9c60 A2=5124f523 A3=e072f840 A4=68a02c72 A5=f48f3f0c
turc2019well status=read tldr=ae3509c9 related=15d13002 limitations=9139675b experiments=d789759b C1=f1988825 C2=650de32e C3=6da5ddb1 C4=1bce389d C5=9670a2a8 C6=e3a50d8f C7=26ff6fdf C8=005ae35e C9=c28d1b34 C10=4bd9efa7 C11=1da45c9c C12=1761cfad C13=07b489c1 A1=9540b318 A2=80dd50d3 A3=5b388b2e A4=37766795 A5=b47b416f A6=ab45442d
wang2020minilm status=read tldr=ed312d33 related=cf06a95b limitations=9f4cfdd0 experiments=d789759b C1=2b27d2a2 C2=c294aff7 C3=6a8b5eb9 C4=87ab5bb2 C5=f8611ed9 C6=cdd351b9 C7=aee54baa C8=449d6a17 C9=cde3be0d C10=5c38caba C11=2a8d0b8d C12=d38fcc14 A1=512213c6 A2=ed181194 A3=d74a85f4 A4=5a18b016 A5=0bca153e A6=29043094
zagoruyko2017paying status=read tldr=7ab71d43 related=21554205 limitations=d5d282c7 experiments=d789759b C1=5e734ddc C2=6c6ed573 C3=bb8ee222 C4=6e00b124 C5=ca78bc4f C6=7919e104 C7=9a5ea312 C8=e264b26d C9=e52afbe4 C10=1dd9079e C11=80829505 A1=a106710d A2=1824de21 A3=72e303ba A4=0d7ca0aa A5=2d42f3b5
query "knowledge distillation student teacher soft targets": czarnecki2019distilling green2019distillation hinton2014distilling jiao2020tinybert romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm zagoruyko2017paying zhao2026causal
query "distilled student smaller retains accuracy of teacher": fry2026active green2019distillation hinton2014distilling jiao2020tinybert kipf2022conditional romero2015fitnets rusu2016policy schmitt2018kickstarting sun2019realtime sun2020mobilebert turc2019well wang2020minilm zagoruyko2017paying zhang2026balanced
query "intermediate features attention transfer hint student": katharopoulos2020transformers kipf2022conditional romero2015fitnets sun2020mobilebert turc2019well wang2020minilm zagoruyko2017paying
query "pre-trained student task distillation bert smaller faster": jiao2020tinybert sanh2019distilbert sun2020mobilebert turc2019well wang2020minilm
query "policy distillation loss kl mse student-driven sampling": czarnecki2019distilling green2019distillation rusu2016policy schmitt2018kickstarting sun2019realtime turc2019well wang2020minilm
-->

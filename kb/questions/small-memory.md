---
id: small-memory
title: How much can a small memory hold, what is lost, and does it help an agent?
areas: [memory, rl-algorithms]
queries: [recurrent memory tokens long sequence segments, compress long history into fixed number of vectors quality loss, memory tokens reinforcement learning cue recall agent, fixed-size recurrent state capacity memory length]
updated: 2026-12-27
---

# How much can a small memory hold, what is lost, and does it help an agent?

## Question

What does the KB say about squeezing a long history into a fixed set of memory tokens or a
fixed-size recurrent state: how far back it reaches, what gets lost, and whether it helps an agent
(RL and games) or so far only language models? The methods are introduced in the
memory primer (`kb/primers/memory.md`); what each sequence model costs per step is on the question
page `architecture-token-efficiency`; which memory explores and recalls best in games is on
`long-horizon-exploration-shmup`.

Three things called "memory" differ in whether they stay small. A **fixed** memory keeps the same
size however long the history (memory tokens, a recurrent state, a capped store). A **compressed**
one keeps a few vectors per chunk, so it still grows, only slower. A **large** store (cached or
external entries) grows until it is full. This page is about the first; the second is marked.

## Short answer

- **Tens of tokens can stand in for a much longer cache, on the tasks tested.** Memory tokens passed
  between segments stay near perfect on copying where a cache of the same size fails
  ([[bulatov2022recurrent#C1]]), and on WikiText-103 10-25 of them come near a 75-entry cache
  ([[bulatov2022recurrent#C5]]). All of this is supervised sequence prediction
  ([[bulatov2022recurrent#A3]]).
- **It is not unlimited.** With a fixed 60-token memory the copy task degrades beyond about 720
  tokens of source plus target ([[bulatov2022recurrent#C2]]), and in language modelling the gain
  from more memory fades between 5 and 50 tokens ([[bulatov2022recurrent#C6]]).
- **A state that resets can be held far past the training length, on a synthetic task.** A word problem whose resets
  leave at most eight elements: one supervised state-space layer with delayed connections, trained on length 1,024,
  keeps 0.99999 to 65,536 in seven of eight layer types with ten training iterations (best seed;
  [[chiang2026state#C7]]); plain layers that learn it hold as far but need four or eight layers
  ([[chiang2026state#C8]]). Where each token changes the state, training with a one-step delay needs as many
  iterations as steps ([[chiang2026state#C6]]).
- **What gets lost, where it is reported.** Summary vectors drop some information full attention keeps
  ([[chevalier2023adapting#C13]]), a prompt compressed into a few "gist" tokens can lose specific phrases
  ([[mu2023learning#C9]]), and averaging many segments into one memory loses more as they differ
  ([[kim2024compressed#C4]]). In 3D mazes, what a probe reads from a recurrent state falls short of perfect memory,
  and on the largest walls barely beats no memory ([[pasukonis2023mazes#C6]]). In a modified Neural MMO grid world
  (3×3 view, survival reward, spread-out resources), linear probes on a 64-unit LSTM trained by PPO show position
  fading as the agent ages ([[immertreu2026worldmodel#C2]]), while the main water source and the nearest foliage
  seen stay partly readable beyond the current view to age 256 ([[immertreu2026worldmodel#C3]]); beyond the last 32
  views little of the main water is left from age 64 ([[immertreu2026worldmodel#C4]]).
- **A recurrent state under online RL holds a lot in one game test and fails in others.** With PPO on 2D pixel
  games a GRU executes 84-120 commands on an endless recall task where a sliding-window transformer averages 17
  ([[pleines2025memorygym#C4]]). But LSTM agents falter from recall length 250 in a T-maze where transformers solve
  up to 1500 ([[ni2023decoupling#C4]]), and in a humanoid task GRU, LSTM or Mamba-2 memories drop sharply at the
  end of the training range ([[bohlinger2026forgetmenot#C7]]). In the Neural MMO grid world, agents with the
  64-unit LSTM return to their main water more often and live longer than agents whose state is reset every step
  ([[immertreu2026worldmodel#C7]]).
- **Memory tokens and other fixed memories help some agents, shown offline, by imitation or at large scale.** A
  decision transformer with memory tokens plus cached states carries a cue through long corridors, fading at the
  longest ([[cherepanov2026recurrent#C1]], which our toy run left inconclusive). Aggregated over POPGym's 33 memory
  tasks it scores 0.5, against -3.5 for a plain decision transformer and -0.2 for a behaviour-cloned LSTM
  ([[cherepanov2026recurrent#C6]]). A robot policy with 96 memory tokens gains about 10 points of success from keeping
  them ([[ryoo2023turing#C8]]). Growing a humanoid PPO policy's memory from 200 to 440 entries extended its capacity
  ([[bohlinger2026forgetmenot#C13]]).
- **No claim found** for learned memory tokens trained by online on-policy RL on game frames.

## Evidence

### How much a fixed memory holds: language and synthetic tasks

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[bulatov2022recurrent#C1]] | On Copy and Reverse, RMT (no BPTT) stays near perfect as segments grow to 9 and 6 while Transformer-XL with the same memory/cache size (= segment length) falls to the no-memory baseline at 9 segments (copy) | [[bulatov2022recurrent#A1]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A4]], [[bulatov2022recurrent#A5]] | read | - |
| [[bulatov2022recurrent#C2]] | On copy at 360 tokens split into up to 9 segments, RMT stays perfect while Tr-XL fails from 6 segments; with segment 120 and a fixed 60-token memory (Fig. 4b), RMT degrades only beyond about 720 tokens of source+target | [[bulatov2022recurrent#A1]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A4]], [[bulatov2022recurrent#A5]] | read | - |
| [[bulatov2022recurrent#C4]] | On quadratic equations (180 tokens, 6 segments, memory 30) RMT reaches 0.99 +- 0.002 accuracy, equal to the unsegmented baseline's 0.99, while Tr-XL gets 0.93 +- 0.02 | [[bulatov2022recurrent#A1]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A4]], [[bulatov2022recurrent#A5]] | read | - |
| [[bulatov2022recurrent#C5]] | On WikiText-103 with 150-token segments, RMT with memory 10 or 25 (BPTT 3 / 2) reaches perplexity 25.04 / 24.85, comparable to Tr-XL with memory 75 (24.68) and better than MemTr (29.63) and the no-memory baseline (29.95); Tr-XL (ours) with 150 memory gets 24.12 | [[bulatov2022recurrent#A1]], [[bulatov2022recurrent#A2]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A4]], [[bulatov2022recurrent#A5]] | read | - |
| [[bulatov2022recurrent#C6]] | With 50-token segments (more recurrence steps), RMT with memory 1 and BPTT 3 (28.40, Table 5) beats Tr-XL with memory 10 (28.98); RMT with 5 memory tokens is on par with Tr-XL with cache 50, and RMT's gain from more memory fades from 5 to 50 tokens | [[bulatov2022recurrent#A1]], [[bulatov2022recurrent#A2]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A4]], [[bulatov2022recurrent#A5]] | read | - |
| [[bulatov2022recurrent#C7]] | For a fixed memory size, more BPTT unrolls improve RMT perplexity markedly (e.g. memory 10, 50-token segments: 30.69 at 0 unrolls to 26.25 at 4), but the paper observes instabilities and out-of-memory problems for larger memory with deeper unrolls | [[bulatov2022recurrent#A2]], [[bulatov2022recurrent#A3]], [[bulatov2022recurrent#A5]] | read | - |
| [[hutchins2022block#C11]] | PG-19 tokens with 128, 256, 512, 1024, 2048 states: 3.54, 3.535, 3.53, 3.51, 3.55 | [[hutchins2022block#A1]], [[hutchins2022block#A2]], [[hutchins2022block#A3]] | read | - |
| [[hutchins2022block#C16]] | Clearing the state at each segment mostly loses names and titles; the full model recalls a book's title and author over 60,000 tokens or more | [[hutchins2022block#A1]], [[hutchins2022block#A2]], [[hutchins2022block#A3]] | read | - |
| [[hawthorne2022perceiver#C1]] | A 6-layer model with 1,024 latents learns to copy across up to 2^17 - 2 tokens: after 25K steps it predicts the mirrored half of 12 unseen 131,072-token sequences (786,432 tokens) with 100% accuracy | [[hawthorne2022perceiver#A1]], [[hawthorne2022perceiver#A2]], [[hawthorne2022perceiver#A3]] | read | - |
| [[hawthorne2022perceiver#C5]] | With ImageNet reordered so all reds, then greens, then blues come (16 layers, 30K steps), a 1,024-input model gets 4.63 bits per dim against 3.53 with the full 12,289; in raster order both get about the same (3.55, 3.54) | [[hawthorne2022perceiver#A1]], [[hawthorne2022perceiver#A2]], [[hawthorne2022perceiver#A3]] | read | - |
| [[fan2021feedback#C2]] | Corridor RL task (recall a colour at the far end): the transformer's success falls as its memory size shrinks (read off Fig. 3, success against memory size: about 0.49 at 5, 0.86 at 100), while the feedback transformer stays about 0.81 to 0.90 at every size | [[fan2021feedback#A2]], [[fan2021feedback#A3]], [[fan2021feedback#A5]] | read | - |
| [[gu2020hippo#C5]] | LegS projection error is O(tL/√N) for an L-Lipschitz input and O(t^k N^(−k+1/2)) with bounded order-k derivatives | [[gu2020hippo#A1]], [[gu2020hippo#A2]], [[gu2020hippo#A3]] | read | - |
| [[gu2020hippo#C8]] | Reconstructing a 10^6-step white-noise signal with 256 units: MSE 0.02 (LegS), 0.05 (LMU), 0.25 (LSTM), at 470,000, 41,000 and 35,000 elements per second on one CPU core | [[gu2020hippo#A2]], [[gu2020hippo#A5]] | read | - |
| [[ni2023decoupling#C4]] | Transformer (GPT-2) agents consistently solve Passive T-Maze at memory lengths 50 to 1500, which the authors believe may be the longest memory length an RL agent has solved; LSTM agents falter from 250 and fall below the optimal Markovian policy's return of 0.5 | [[ni2023decoupling#A1]], [[ni2023decoupling#A2]], [[ni2023decoupling#A3]], [[ni2023decoupling#A4]], [[ni2023decoupling#A6]], [[ni2023decoupling#A8]] | read | - |
| [[chiang2026state#C6]] | Where every token changes the state, a one-step delay needs K = ⌈T/τ⌉ = T iterations, and at length 16, the only one timed, a parallel training step takes 1.5–3.9 times as long as serial training of the same model | [[chiang2026state#A1]], [[chiang2026state#A2]], [[chiang2026state#A3]] | read | - |
| [[chiang2026state#C7]] | On local A5, K = 10 lets one layer learn in seven of eight blocks (test accuracy at least 0.999999) and keep at least 0.99999 to length 65,536, 64 times training; K = 5 does so in S6, Mamba and LinOSS-IM, not in LRU, S5 or D-LinOSS (0.905–0.978); the LrcSSM blocks were not run with K = 5 | [[chiang2026state#A1]], [[chiang2026state#A2]], [[chiang2026state#A3]], [[chiang2026state#A4]], [[chiang2026state#A5]] | read | - |
| [[zhang2026oscillations#C1]] | Networks trained on 10-symbol sequences recall 5 to 15 symbols; accuracy falls beyond 10 and at 15 symbols is about 0.6 without delays and up to about 0.8 with them (read off the figure), against chance 1/15 | [[zhang2026oscillations#A1]], [[zhang2026oscillations#A2]], [[zhang2026oscillations#A3]] | read | - |

Perceiver AR's latents are computed from the whole input, so they bound compute, not what is stored:
cutting the input it reads hurt when the needed pixels were far back
([[hawthorne2022perceiver#C5]]). The feedback memory keeps one vector per past step, so it grows with
the window ([[fan2021feedback#C18]]); its corridor result is about how small a window it needs. HiPPO's bound is for a scalar signal summarised by
polynomials ([[gu2020hippo#A1]]), not a learned memory. The last three rows are supervised synthetic
tasks, a group word problem ([[chiang2026state#A3]]) and ordered recall ([[zhang2026oscillations#A1]]).

### What gets lost, and compression that still grows

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[chevalier2023adapting#C6]] | kappa=50 summary tokens performs best overall among 20, 50, 70, 100 (6.93 at 6,144 tokens vs 7.00, 6.95, 7.00); more summary vectors do not help, which the authors guess needs a larger training budget | [[chevalier2023adapting#A1]], [[chevalier2023adapting#A2]] | read | - |
| [[chevalier2023adapting#C13]] | Admitted limits: summary vectors drop some information that full attention retains, more vectors do not always help, and accumulation is still quadratic in the number of segments (at a lower rate than full attention) | [[chevalier2023adapting#A1]] | read | - |
| [[mu2023learning#C9]] | Failure cases: gist models can lose specific details (e.g. copying phrases from the instruction) and show runaway generations absent in the positive control; compression loses some nuance | [[mu2023learning#A1]], [[mu2023learning#A2]], [[mu2023learning#A3]] | read | - |
| [[kim2024compressed#C1]] | On MetaICL at step 16 with LLaMA-7B, CCM-merge reaches 69.6% accuracy and CCM-concat 70.0% against full context 70.8%, with context KV length 8 and 128 against 800, and throughput of 69.9 and 24.4 versus 5.3 samples/s on an A100 (maximum batch 950, 300 versus 60) | [[kim2024compressed#A1]], [[kim2024compressed#A2]], [[kim2024compressed#A3]] | read | - |
| [[kim2024compressed#C4]] | CCM-concat is better than merge when each segment carries distinct information (dialogue) and about equal on MetaICL and LaMP, where segments share information; the merge loss grows as diverse information is added | [[kim2024compressed#A4]] | read | - |
| [[zhang2024beacon#C1]] | On LongBench at 32K, Llama-2-7B + Beacon (adaptive x2/x4/x8 by length) scores 34.9 / 27.5 / 25.0 / 61.4 / 57.8 on Single-Doc / Multi-Doc / Summ. / Few-shot / Code, near the fine-tuned uncompressed Full-FT (34.8 / 27.5 / 23.2 / 61.8 / 57.8) and above the 4K Llama-2 (24.7 / 22.4 / 24.6 / 63.2 / 57.7) on Single-Doc, Multi-Doc and Summ., level on Code (57.7) and below on few-shot (63.2) | [[zhang2024beacon#A1]], [[zhang2024beacon#A2]], [[zhang2024beacon#A3]], [[zhang2024beacon#A4]], [[zhang2024beacon#A6]] | read | - |
| [[rae2020compressive#C3]] | By training-set word frequency (>10K, 1K–10K, 100–1K, <100), WikiText-103 perplexity is 7.6, 55.9, 158, 937 against Transformer-XL's 7.8, 61.2, 188, 1,123: the gain is larger on rare words; the paper's relative gains are 2.6%, 9.5%, 21%, 19.9% (5.8% overall) | [[rae2020compressive#A1]], [[rae2020compressive#A2]], [[rae2020compressive#A3]], [[rae2020compressive#A4]] | read | - |
| [[rae2020compressive#C7]] | Test performance is best at an intermediate compressed-memory size: enwik8 bpc 1.01, 0.99, 0.98, 0.97, 1.00 at 512, 1024, 2048, 3072, 4096; WikiText-103 perplexity 18.2, 17.9, 17.6, 17.1, 17.7 at 256, 512, 1024, 1536, 2048 | [[rae2020compressive#A1]], [[rae2020compressive#A3]], [[rae2020compressive#A4]] | read | - |
| [[balazevic2024consolidation#C6]] | Capping memory on Diving48 (MC-ViT-B, K = 512): keeping the last 2 / 3 / 4 / 5 segments gives 81.5 / 85.0 / 87.0 / 87.8, the same number of random tokens from all past segments 84.8 / 86.8 / 87.5 / 87.8; from 5 segments (2560 tokens) up to 7 both stay at 87.8 | [[balazevic2024consolidation#A1]], [[balazevic2024consolidation#A2]], [[balazevic2024consolidation#A3]], [[balazevic2024consolidation#A4]], [[balazevic2024consolidation#A5]], [[balazevic2024consolidation#A6]] | read | - |
| [[hu2026memory#C6]] | Latent memory is compact but not human-readable; generating or transforming it can lose information, and generated states can drift or accumulate errors over read-write cycles | [[hu2026memory#A3]] | read | - |
| [[pasukonis2023mazes#C6]] | Offline probing: models do better than a no-memory VAE but, in the authors' words, "fall short of perfect memory"; wall accuracy 9x9 / 15x15 and object MSE 9x9 / 15x15 are VAE 84.1 / 78.7 / 17.2 / 56.2, RSSM 89.0 / 80.0 / 8.3 / 39.5, VAE+GRU (TBTT) 90.0 / 80.2 / 7.8 / 34.9, RSSM (TBTT) 94.0 / 80.5 / 6.2 / 33.8, oracle 99.7 / 88.5 / 0.3 / 9.2 (constant baseline 80.8 / 78.3 / 23.9 / 64.8); on 15x15 Walls the trained models barely beat the no-memory baseline | [[pasukonis2023mazes#A5]], [[pasukonis2023mazes#A6]] | read | - |
| [[chevalier2023adapting#C3]] | Fine-tuned on 30,720-token Books3 documents, AutoCompressor-2.7B improves from 11.86 (no context) to 11.21 (14,336 tokens) and 11.18 (28,672 tokens); at 1.3B, RMT goes 13.18, 12.50, 12.50 and AutoCompressor 13.21, 12.49, 12.47 at 0, 14,336 and 28,672 tokens; the RMT-2.7B run runs out of memory; AutoCompressor-1.3B uses 38 GB vs RMT's 54 GB, AutoCompressor-2.7B 75 GB | [[chevalier2023adapting#A1]], [[chevalier2023adapting#A2]], [[chevalier2023adapting#A3]], [[chevalier2023adapting#A4]], [[chevalier2023adapting#A5]] | read | - |
| [[immertreu2026worldmodel#C2]] | Where the agent is fades with age: the spawn-offset gain falls from 0.56–0.60 at age 8 to 0.02–0.21 at age 64, position alike, and both then level off | [[immertreu2026worldmodel#A1]], [[immertreu2026worldmodel#A2]], [[immertreu2026worldmodel#A3]], [[immertreu2026worldmodel#A4]], [[immertreu2026worldmodel#A5]], [[immertreu2026worldmodel#A7]], [[immertreu2026worldmodel#A8]], [[immertreu2026worldmodel#A9]] | read | - |
| [[immertreu2026worldmodel#C3]] | Beyond the current view, the main water (the one drunk from most) and the nearest foliage seen keep mean gains of 0.22–0.35 from age 16 to 256 | [[immertreu2026worldmodel#A1]], [[immertreu2026worldmodel#A2]], [[immertreu2026worldmodel#A3]], [[immertreu2026worldmodel#A4]], [[immertreu2026worldmodel#A5]], [[immertreu2026worldmodel#A7]], [[immertreu2026worldmodel#A8]], [[immertreu2026worldmodel#A9]] | read | - |
| [[zhang2026oscillations#C13]] | For telling apart two sequences that swap two items' categories (order), no non-oscillatory mode (real eigenvalue in [0,1]) maximises the separation of the end states; the best stable mode lies on the unit circle with non-zero angle, a sustained oscillation, and the best angle depends on the items' spacing and duration, so covering many needs a bank of frequencies | [[zhang2026oscillations#A4]], [[zhang2026oscillations#A5]], [[zhang2026oscillations#A6]], [[zhang2026oscillations#A7]] | read | - |
| [[alvarezlopez2026echo#C4]] | A contracting system forgets initial states exponentially at rate λ, has the ESP and fading memory, its echo state stays within sup‖f(0, v)‖/λ, and if f is Lipschitz in the input the state's change is bounded by the input differences weighted by e^(-λr) at lag r | [[alvarezlopez2026echo#A1]], [[alvarezlopez2026echo#A2]], [[alvarezlopez2026echo#A3]], [[alvarezlopez2026echo#A6]] | read | - |

AutoCompressor's summaries accumulate ([[chevalier2023adapting#C13]]), and CCM's concatenating variant
([[kim2024compressed#C1]]) and Beacon ([[zhang2024beacon#A5]]) grow with the history too, so their
closeness to full context is not a result about a fixed memory. CCM's merging variant is fixed in
size, tested on up to 16 segments ([[kim2024compressed#A1]]).

The last four rows are about a recurrent state: linear probes in one grid world
([[immertreu2026worldmodel#A2]], [[immertreu2026worldmodel#A5]]), and theory with no training run for
oscillating modes ([[zhang2026oscillations#A4]]) and echo states ([[alvarezlopez2026echo#A1]]).

### Agents: RL, games and robots

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[cherepanov2026recurrent#C1]] | In T-Maze (clue at the first step, trained on corridors up to 900 steps), RATE keeps 100% success on in-distribution corridor lengths and the paper reports good success up to 9,600 inference steps (28,800 tokens); the figures show it declining at the longest lengths (about 0.7 in the last cells of Fig. 6, read off the figure), while DT and LSDT fall to about 50% beyond their context and BC-LSTM generalises when trained on sequences up to 150 but collapses to about 50% when trained on 600 or more | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A2]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A5]], [[cherepanov2026recurrent#A7]] | verified | inconclusive |
| [[cherepanov2026recurrent#C4]] | On Memory Maze (9x9, 1000-step episodes, trained on 90-step subsequences) the average return is 7.64 +- 0.41 for RATE against 7.27 (RMT), 7.12 (TrXL), 6.83 (DT) and 4.75 (BC-LSTM) | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A4]], [[cherepanov2026recurrent#A7]], [[cherepanov2026recurrent#A9]] | verified | - |
| [[cherepanov2026recurrent#C6]] | On the 48 POPGym tasks RATE's aggregated score is 9.5 overall and 0.5 on the 33 memory tasks (DT -3.5, BC-LSTM -0.2), and 9.1 on the 15 reactive tasks, about equal to DT (9.3) and BC-LSTM (9.1) | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A4]] | verified | - |
| [[cherepanov2026recurrent#C8]] | Corrupting memory at inference hurts: in T-Maze, replacing memory embeddings with noise drops success to about 50% (the agent navigates but loses the cue); in ViZDoom, noising memory tokens or cached states each lowers return, with cached states more important for dense continuous feedback and memory tokens for sparse discrete cues | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A2]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A7]] | verified | inconclusive |
| [[cherepanov2026recurrent#C10]] | Trained on corridors of at most 150 with N = 5, K = 30 (not the main N = 3 setup), without MRV T-Maze success decays to about 0.61 at corridor 900 (from 1.00 at 150); MRV-CA-2 holds 0.90, while MRV-G (0.65), MRV-GRU (0.55), MRV-LSTM (0.47) and MRV-CA-1 (0.49) are worse at 900 | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A2]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A7]] | verified | - |
| [[cherepanov2026recurrent#C12]] | Splitting into segments with fixed K_eff = 90 matters: N=1, K=90 collapses to about 0.1 success on long corridors, while N=3, K=30 keeps about 0.9 on long corridors | [[cherepanov2026recurrent#A1]], [[cherepanov2026recurrent#A2]], [[cherepanov2026recurrent#A3]], [[cherepanov2026recurrent#A7]] | verified | supports |
| [[cherepanov2026recurrent#C13]] | RATE uses 1.0-3% fewer parameters than DT, trains up to about 6x faster per epoch in T-Maze (16.2 s vs 95.8 s), and needs about 2.7x less GPU memory there (3,148 vs 8,608 MiB), but trains slower on Memory Maze (110 s vs 83 s) and has similar per-step latency (e.g. 10.35 vs 10.45 ms in ViZDoom) | [[cherepanov2026recurrent#A4]] | verified | - |
| [[immertreu2026worldmodel#C7]] | Agents with memory return to their main water on 36–50% of trips against 18–35% for the memoryless control, more directly (efficiency 0.75–0.85 against 0.60–0.69), and live longer (median 98–108 steps against 64–67) | [[immertreu2026worldmodel#A1]], [[immertreu2026worldmodel#A2]], [[immertreu2026worldmodel#A3]], [[immertreu2026worldmodel#A4]], [[immertreu2026worldmodel#A7]], [[immertreu2026worldmodel#A8]], [[immertreu2026worldmodel#A9]] | read | - |
| [[ryoo2023turing#C6]] | Memory updates: TTM's summarised write 26.34 mAP vs concatenating every input token (Memorizing-Transformer style) 20.97, NTM-style erase-and-add 25.86, and TTM with memory zeroed after each step (same compute) 22.65 | [[ryoo2023turing#A1]], [[ryoo2023turing#A2]], [[ryoo2023turing#A3]], [[ryoo2023turing#A4]], [[ryoo2023turing#A5]], [[ryoo2023turing#A7]] | read | - |
| [[ryoo2023turing#C8]] | On the real robot, TTM averages 89.26% success vs 79.80% (BC-Zero ResNet), 80.08% (BC-Zero EfficientNet) and 79.26% for TTM with zeroed memory, with per-type gains largest on Pick and Upright but TTM lower on Knock than every baseline | [[ryoo2023turing#A1]], [[ryoo2023turing#A2]], [[ryoo2023turing#A3]], [[ryoo2023turing#A6]] | read | - |
| [[bohlinger2026forgetmenot#C13]] | Growing memory from 200 to 440 entries extends capacity: near 80% at 32 stones trained on 2–10, above 90% over 2–32 when trained on that range | [[bohlinger2026forgetmenot#A1]], [[bohlinger2026forgetmenot#A2]], [[bohlinger2026forgetmenot#A3]], [[bohlinger2026forgetmenot#A4]] | read | - |
| [[rae2020compressive#C12]] | On DMLab rooms_select_nonmatching_object (memory and compressed memory 64, 3 seeds), the best compressive agents solve the task at human level, c = 1 does not reach the same proficiency, and c = 4 is best; speed and stability of learning tend to rise with c up to a limit | [[rae2020compressive#A2]], [[rae2020compressive#A3]], [[rae2020compressive#A5]] | read | - |
| [[samsami2024mastering#C2]] | In Memory Length training curves R2I's median reward (Fig. 7) stays at or above about 0.5 up to 91 memory steps (dipping at 41) and falls to about 0.3 at 101, while DreamerV3's drops to about 0.4 at 21-31 steps and near zero from 41; the authors summarize R2I as memorizing up to about 100 steps | [[samsami2024mastering#A1]], [[samsami2024mastering#A2]], [[samsami2024mastering#A3]], [[samsami2024mastering#A5]] | read | - |
| [[pleines2025memorygym#C4]] | In Endless Mortar Mayhem GRU executes 84-120 commands after about 300M steps (best run 140; best mean of 5 runs 115 ± 15) while both TrXL variants average 17 | [[pleines2025memorygym#A1]], [[pleines2025memorygym#A2]], [[pleines2025memorygym#A3]], [[pleines2025memorygym#A6]], [[pleines2025memorygym#A7]] | read | - |
| [[pleines2025memorygym#C9]] | TrXL's weakness is not capacity: varying layers (2-4), dimension (256-512) and window (256-512) does not close the gap, a GRU cut to 2.7M parameters still wins clearly against TrXL's 2.8M, and TrXL's 766-step maximum context does not limit any endless task | [[pleines2025memorygym#A1]], [[pleines2025memorygym#A2]], [[pleines2025memorygym#A3]], [[pleines2025memorygym#A7]] | read | - |
| [[bohlinger2026forgetmenot#C7]] | With the memory backbone replaced by parameter-matched GRU, LSTM, Mamba-2 or DeltaNet, success drops sharply at the end of the training range; a 20 s Transformer-XL inside the method still fails by 18 stones | [[bohlinger2026forgetmenot#A1]], [[bohlinger2026forgetmenot#A2]], [[bohlinger2026forgetmenot#A3]], [[bohlinger2026forgetmenot#A4]] | read | - |
| [[samsami2024mastering#C1]] | R2I learns BSuite Memory Length and Discounting Chain over a wider range of memory steps and reward delays than DreamerV3, which handles dependencies up to about 30 environment steps | [[samsami2024mastering#A1]], [[samsami2024mastering#A2]], [[samsami2024mastering#A3]], [[samsami2024mastering#A5]] | read | - |

[[ryoo2023turing#C6]] is video activity detection, not an agent; it is here for what a memory's
write rule is worth.

The toy run `2026-11-27-memory-token-toys` supports the segmenting result
([[cherepanov2026recurrent#C12]]) and was inconclusive on the other two claims it tested
([[cherepanov2026recurrent#C1]], [[cherepanov2026recurrent#C8]]).

## Conflicts

- **Does more memory help?** More summary tokens (beyond 50) did not help a language model
  ([[chevalier2023adapting#C6]]) and RMT's gain fades past a handful of tokens ([[bulatov2022recurrent#C6]]), while a
  humanoid policy gains from 200 to 440 entries ([[bohlinger2026forgetmenot#C13]]) and a video model from 2 to 5 kept
  segments before flattening ([[balazevic2024consolidation#C6]]). The units differ (tokens, stored entries, segments)
  and so does what must be recalled, which is a likely explanation, not a tested one. Size can also hardly matter or
  overshoot: 128 to 2,048 carried states barely move PG-19 ([[hutchins2022block#C11]]), and a compressed memory is
  best at an intermediate size ([[rae2020compressive#C7]]). A 256-unit LSTM holds more than a 64-unit one at age 32 in
  the Neural MMO grid world, on three maps with one seed each ([[immertreu2026worldmodel#C8]]).
- **Should a state forget?** A contracting system forgets its start exponentially ([[alvarezlopez2026echo#C4]]),
  while in linear theory separating two orders favours an undecaying oscillation ([[zhang2026oscillations#C13]]).
  In our reading these pull apart: a linear system's state is fixed by its input history only if every mode decays
  ([[alvarezlopez2026echo#C8]], stated in continuous time). Neither result trains an agent.
- **RMT on long text.** It stops improving between 14,336 and 28,672 tokens of books, but only
  after a gain: at equal size (1.3B) RMT goes from 13.18 with no context to 12.50 and 12.50, and
  the accumulating AutoCompressor from 13.21 to 12.49 and 12.47
  ([[chevalier2023adapting#C3]]). That study's lower 11.21 to 11.18 is a 2.7B AutoCompressor,
  with no 2.7B RMT to compare (out of memory). Its near-perfect copying elsewhere
  ([[bulatov2022recurrent#C1]]) is a synthetic task, not a disagreement about long text.
- **A recurrent state against a transformer for long recall.** A GRU beats a sliding-window
  transformer on an endless game task ([[pleines2025memorygym#C4]]), and not for want of
  transformer capacity: more layers, width or window don't close the gap
  ([[pleines2025memorygym#C9]]). LSTMs trail transformers in a T-maze
  ([[ni2023decoupling#C4]]), recurrent memories trail an eviction-scored attention memory in a
  humanoid task ([[bohlinger2026forgetmenot#C7]]), and in a Dreamer agent a GRU handles about 30
  steps and a state-space layer about 100 ([[samsami2024mastering#C1]],
  [[samsami2024mastering#C2]]). Tasks, training methods and states differ; more on games is on
  `long-horizon-exploration-shmup`.

## Gaps

- paper: learned memory tokens trained by online on-policy RL on game frames, against an LSTM or
  GRU of equal size.
- paper: a sweep of recurrent state size under online on-policy RL on game frames.
- paper: capacity measured the same way across memory tokens, a recurrent state and a cache, as
  bits or recall against size and history length; each study here uses its own units.
- paper: what a fixed memory drops in control (rare events, positions, counts); the loss results
  here are on text, and the probing ones are recurrent states in 3D mazes and a survival grid world.
- experiment: probe a game policy's recurrent state for past events at increasing delay, to see
  how far back it holds them before choosing a larger memory.

## What it means for us

For a pixel shoot-'em-up trained with PPO on stacked frames or an LSTM, the nearest evidence is a
plain GRU under PPO on 2D pixel games ([[pleines2025memorygym#C4]]), so a small set of memory
tokens is a candidate to test against a recurrent state, not a settled choice; both links to our
setting are untested. How far back the game needs to remember is unknown, and measuring that comes
before sizing a memory.

<!-- kb:written-against
alvarezlopez2026echo status=read tldr=e1bb29e5 related=7f6da7d8 limitations=30055526 experiments=d789759b C1=3c36c37a C2=0b1f26a3 C3=51db6140 C4=e3cfe9cb C5=4d444dd4 C6=8e5168c3 C7=36b64e40 C8=b38a0308 C9=dd321c59 C10=4d7c308b C11=bdf4623f C12=78087911 C13=7845ff6f C14=5ea5fc38 C15=d857222f C16=aeb690cd C17=71465edd C18=98599275 C19=aff39117 C20=99f07f29 C21=e8494e39 C22=39511938 C23=9e89c3ed C24=d67e1448 C25=b5ceefda C26=cc1018db C27=06306847 A1=887b9ad1 A2=73704c4f A3=ef65ac44 A4=46bb5ca4 A5=491eeee3 A6=a677fa0f A7=ae5272d3 A8=b6caf128 A9=9e51121e A10=2e90274e A11=28a24040 A12=2d03d186 A13=f19bd8f3 A14=da758e0d A15=48a881ed A16=cf5d956a A17=174de474 A18=17469091
balazevic2024consolidation status=read tldr=c5a1aee4 related=691d5198 limitations=19e2ad35 experiments=d789759b C1=29dab87a C2=2b7646da C3=5509935d C4=4e586b03 C5=1d00b926 C6=b9d2f681 C7=ee366a30 C8=fda7b8d3 C9=68c4376e C10=79cf9cf1 C11=284d19c1 C12=3e6b424d C13=691e976a C14=e801e48c A1=c525b356 A2=e3194758 A3=3c244341 A4=e548d909 A5=dedb64f2 A6=542bff9d
bohlinger2026forgetmenot status=read tldr=4b22dffc related=27a63f43 limitations=d6e243d2 experiments=d789759b C1=5e30d830 C2=61ffb65a C3=be4d14bb C4=c360fd0b C5=567095cb C6=cd8157ae C7=dfdb648f C8=1310ef84 C9=b9ce6d88 C10=c1d8d6c9 C11=932f3ec5 C12=b1972b6e C13=00b3b483 C14=f94bd433 C15=aff3b7aa C16=5a45df0c A1=3bb47b63 A2=0a6a6dce A3=0dacc5b8 A4=365349e3 A5=21f49633 A6=ce330460 A7=87297e02
bulatov2022recurrent status=read tldr=8566344f related=15c4c143 limitations=de6e88fd experiments=d789759b C1=dfd0e876 C2=e3908a55 C3=86c0f993 C4=fdc4821c C5=7358e328 C6=9b89c0a6 C7=cc204592 C8=543b7254 C9=125b3032 C10=ec0ea013 C11=e21cceb4 A1=1c1eb977 A2=205e78e1 A3=42e4a3ba A4=6b2413f4 A5=872e5090
cherepanov2026recurrent status=verified tldr=a4a1e9f2 related=95740e3b limitations=adbd17b8 experiments=a4bf2fdb C1=8316d908 C2=f70e783b C3=f6dc1eeb C4=88e94400 C5=2007e69a C6=9faa3bd1 C7=7153cf55 C8=4e1f29b6 C9=ce3e413f C10=71c24ceb C11=7548e55c C12=8d23dd53 C13=27e068ef C14=74b8bfa4 A1=578fcbe9 A2=4190e7b5 A3=496ae506 A4=fa077ac2 A5=59d2d78f A6=1c99ef47 A7=b545a3f5 A8=e816de41 A9=545da9e5
chevalier2023adapting status=read tldr=51fb362b related=dcb9c74d limitations=ef2c28c6 experiments=d789759b C1=10727958 C2=16e4bf4c C3=1496ef91 C4=2b5d82d7 C5=6deb6f95 C6=254f792e C7=07878429 C8=18d23e73 C9=8816da15 C10=b19a2858 C11=eadf021d C12=44006f0e C13=52025101 A1=e3583ca8 A2=bc886344 A3=450d333e A4=5227cb14 A5=22a8b939
chiang2026state status=read tldr=f5dde32d related=67e30120 limitations=096bfb0a experiments=d789759b C1=f7681591 C2=641395c0 C3=76a6de0a C4=3e56dd81 C5=5b92b337 C6=db6314b9 C7=ec972652 C8=b5e95cbc C9=c55b6873 C10=9590780e C11=e1f27303 C12=238c9d55 C13=9be8fe56 C14=9648fda0 C15=b0336d4e C16=580dc936 A1=38565be4 A2=f06dc4d8 A3=d0e59e25 A4=a5018885 A5=d4e8d8a7 A6=7fd13ef1 A7=4f9758d8
fan2021feedback status=read tldr=0af01dc5 related=f7463cd4 limitations=ddf15ade experiments=d789759b C1=b1f69bad C2=ce7d31e1 C3=14361017 C4=14c2bf09 C5=d65a4f91 C6=2d626478 C7=e3d8258a C8=1cdbd649 C9=55def03f C10=b67fad52 C11=5dcb896a C12=211c57c6 C13=d671524f C14=8b49af9b C15=95b8e1eb C16=9292dbd4 C17=e5ba31b3 C18=63eb2252 A1=56079673 A2=56d3b8fe A3=8440a486 A4=df4cd8fe A5=1306ada8
gu2020hippo status=read tldr=4581b138 related=f047e0c5 limitations=2044a481 experiments=d789759b C1=0ec33437 C2=14ec6370 C3=f9b691b4 C4=817cd363 C5=417c7062 C6=4d3c4e3f C7=497cf442 C8=297318f9 C9=ae13626b C10=b4d8d7f4 C11=0984691e C12=04f593f2 C13=5e8bb67f A1=048af509 A2=73c71b0d A3=755130be A4=bc720a3d A5=a618d096
hawthorne2022perceiver status=read tldr=b9d854e1 related=e2824f7f limitations=465870b5 experiments=d789759b C1=c34a0b06 C2=7e64f4a7 C3=85ba1890 C4=1de2c5e8 C5=f23383f2 C6=1442a937 C7=0521dc85 C8=bce8f933 C9=724497cf C10=bf83923a C11=5d1a0667 C12=e2a14eec C13=6bc16658 C14=cd7639fb C15=b8fca73a C16=d622fadc C17=bfed65bc C18=e199e1e0 A1=34f9e771 A2=66875469 A3=5cd2edd8 A4=e9c671e7
hu2026memory status=read tldr=4917d6f2 related=719eb47f limitations=0d11cb00 experiments=d789759b C1=d21c2ce9 C2=f627225b C3=f52e5f69 C4=66000029 C5=d2a9c9cf C6=416b287a C7=f13d6414 C8=6bee15d3 C9=430ed0f1 C10=6d4fc89e C11=6ab3a8da C12=790c2913 C13=0e8cae27 C14=74c25ec1 C15=c35c5e2c C16=7d322039 C17=d37ebdb2 C18=2cc76827 C19=54290813 C20=71e0459a C21=b67f568b C22=4146b28f A1=abf622f3 A2=743203f2 A3=902967e7
hutchins2022block status=read tldr=ff93cb10 related=9c63aefa limitations=eb6013e6 experiments=d789759b C1=246449f6 C2=0e0ed407 C3=78e1d732 C4=dfb5ae06 C5=c865ed2a C6=09198245 C7=b53f5b38 C8=2a1bbf63 C9=69cc5cd4 C10=bd492fff C11=99a0abe9 C12=26b69764 C13=0ec5f2da C14=7d153b12 C15=8567ae8a C16=a087b5b5 C17=7916e321 C18=c62a5fb6 A1=ad35e6c5 A2=31bc24db A3=e8a89b92 A4=8e6d7e4d A5=8a816cfb
immertreu2026worldmodel status=read tldr=b88fd19a related=b64c3bef limitations=26d61cf1 experiments=d789759b C1=2b297aea C2=c2399fc5 C3=1ccff6cd C4=7d4901c8 C5=5dc598f2 C6=b7d2a6b5 C7=773d6052 C8=5605f5b2 C9=3c3256ab C10=1c966117 C11=756cc990 C12=6b63d6f9 C13=b31c59d3 C14=c6dd4949 C15=ab0a4653 C16=6d6fde79 C17=e3f74982 C18=89ab17ae C19=f20e9aaf C20=18efe585 C21=4b764bc4 C22=60a05499 C23=664753ca C24=41b0b191 C25=ce2ea183 A1=37c76fe5 A2=06b3906e A3=69359df3 A4=f48ec9ab A5=4b6b4ad2 A6=a0bb388c A7=3d88b95f A8=79703fb6 A9=8b5537bc
kim2024compressed status=read tldr=e88b5d09 related=d28ca6f3 limitations=93fd28ce experiments=d789759b C1=762edeb3 C2=d8a9df00 C3=a4d19584 C4=6ea992bb C5=e738abaf C6=0626d7ef C7=c0f63ac4 C8=0bed61fe C9=554b7c7c C10=05a6da7f C11=dbcda802 C12=b67f1404 C13=8d4a0710 C14=cec16bce A1=fc82ec6a A2=25cf068d A3=da5ef74b A4=e292ccc7 A5=b787f28a A6=8ef0f63a A7=49ff071f
mu2023learning status=read tldr=3ba03bf4 related=f0c6c507 limitations=7192fbd4 experiments=d789759b C1=6149767c C2=1e3cb0d0 C3=ba57c603 C4=9a15c40e C5=b3a3756c C6=7700fbc4 C7=58ec3ba4 C8=84a55cd1 C9=959b9ea3 C10=2328af18 A1=9bfc3aad A2=fe1fe0e8 A3=532e755e A4=bb6a44bf A5=db349d5e
ni2023decoupling status=read tldr=fb08f74c related=49374052 limitations=99da83f0 experiments=d789759b C1=0366e07d C2=e44db97f C3=da422685 C4=259386ee C5=ef593d15 C6=01909771 C7=e6237eda C8=87978079 C9=c9fcab07 C10=3d0b4b09 C11=62692c5c C12=3ab1e449 C13=78483703 C14=c5d1a470 C15=7fca3d44 C16=dccdfae1 A1=603cf8b6 A2=b0680a58 A3=1dffdb0c A4=868b7db6 A5=2b812de1 A6=6c76e0a5 A7=d5d4d248 A8=0c740357 A9=2f395728
pasukonis2023mazes status=read tldr=0987d2b9 related=263b8ab5 limitations=717d5bd4 experiments=d789759b C1=b68dd7f5 C2=de930896 C3=6e6433f7 C4=ce03462b C5=1040d6e7 C6=4af11227 C7=d5bc77f1 C8=af51c7f2 C9=daf4de7f C10=80fffc7b A1=f35ef333 A2=6a2bb5db A3=985e02ea A4=3b469084 A5=8c8992f5 A6=7c1db274 A7=ea00ea72 A8=08713337
pleines2025memorygym status=read tldr=dcdaae76 related=2b4390be limitations=7900de1d experiments=d789759b C1=7abda011 C2=7ec84edd C3=700cc23e C4=804042cb C5=5e3b634d C6=cc466f31 C7=10fb81e1 C8=717e68df C9=9c8dba32 C10=8f52e8a1 C11=00e33677 C12=2111868f C13=c8760a5a C14=4f2aa4eb C15=16f42431 C16=0c7dbbfa C17=54f1f0ea A1=d85d6d80 A2=9d2ecf6e A3=7b925c4f A4=eb774e6a A5=42075158 A6=c594ae13 A7=5e52cb32 A8=649e84ff
rae2020compressive status=read tldr=6815d847 related=e4f4d67a limitations=383bfdaa experiments=d789759b C1=37e32440 C2=c252735a C3=2c7117ce C4=990469ec C5=53f91ad0 C6=870d1933 C7=75f65e37 C8=82791af2 C9=8ebb9634 C10=3c7c095d C11=7b3dd58a C12=5b015d68 C13=36d35895 A1=1dec6065 A2=03ad618f A3=ee429d9f A4=17278583 A5=54ba9792
ryoo2023turing status=read tldr=3138351b related=d4987a52 limitations=ad4b2b60 experiments=d789759b C1=8f0510b8 C2=c321e2d5 C3=1a70f864 C4=5c69308f C5=3e41092d C6=0440c558 C7=8ce81c88 C8=41485845 C9=4c98fdbb C10=c32ec23e A1=5ff6ed33 A2=74436224 A3=1145ed82 A4=5d068c58 A5=f8a3cc58 A6=bc5577d5 A7=181f64f2
samsami2024mastering status=read tldr=2d679e8e related=d83bfd2a limitations=5b61fa31 experiments=d789759b C1=d395ced2 C2=a2e692b3 C3=51922e84 C4=ffd4acc9 C5=3971202b C6=0f351982 C7=3230857c C8=073cb4e2 C9=ad5afe25 C10=cc43093e C11=113cd7b7 C12=fc4cd6ca C13=2045aa9f C14=158f3490 C15=156c713c C16=04412db8 C17=e3e4e6f2 A1=10022e49 A2=d643d45a A3=ac49de95 A4=f5b4c496 A5=a04d94ab A6=82c9eb09 A7=737ed8e6 A8=075d9c6d
zhang2024beacon status=read tldr=c9037abd related=a1bb4231 limitations=a1aa0d11 experiments=d789759b C1=99ac8470 C2=492fc3fa C3=de89e322 C4=a304e836 C5=88b612c9 C6=20a9b407 C7=6b1fa667 C8=cec4e83a C9=136cbbc0 C10=7ee3e236 A1=f3ed7ab1 A2=053d5ef0 A3=26d31ec3 A4=9dfe9fa9 A5=fc4b5a9f A6=fc8ea01f
zhang2026oscillations status=read tldr=f91211a0 related=43b957e3 limitations=cd2a6d37 experiments=d789759b C1=5b25afd9 C2=b58b5d0f C3=2644632a C4=66df21ab C5=6c2d39fd C6=bc23b435 C7=93521ecc C8=2be35094 C9=71956f9f C10=3d4b2ade C11=63b4fed7 C12=e3d16a23 C13=f9157de1 C14=0920b0fa C15=80dcfd43 C16=d861cc8f C17=0794a3fe C18=217fc8ca C19=1cf481d7 A1=c6fc402b A2=a27f691c A3=7f94f5e8 A4=845c3ee5 A5=c43c9533 A6=8de9f690 A7=04a765d4
2026-11-27-memory-token-toys status=done plan=91dfa39c results=e018ea55
query "recurrent memory tokens long sequence segments": balazevic2024consolidation beltagy2020longformer bulatov2022recurrent cherepanov2026recurrent chevalier2023adapting hutchins2022block rae2020compressive wu2022memorizing
query "compress long history into fixed number of vectors quality loss": baisero2022unbiased carlsson2009topology cherepanov2026recurrent chevalier2023adapting chi2026agentgarten gao2025adaworld ni2023decoupling portelli2026multiresolution sloan2002radiance wu2024overview xu2022goldfish zeghidour2022soundstream zhu2018prune
query "memory tokens reinforcement learning cue recall agent": bulatov2022recurrent cherepanov2026recurrent fan2021feedback grigsby2024amago grigsby2025pokemon hu2026memory huang2026harness hutchins2022block omidshafiei2018crossmodal pleines2025memorygym shridhar2021alfworld wu2025longmemeval zhang2026oscillations
query "fixed-size recurrent state capacity memory length": bohlinger2026forgetmenot bulatov2022recurrent dai2019transformerxl dehghani2019universal gu2024mamba hochreiter1997long katharopoulos2020transformers ni2023decoupling pasukonis2023mazes pleines2025memorygym samsami2024mastering shannon1948communication zeng2027cotac zhang2026kdaplus zhang2026oscillations
-->

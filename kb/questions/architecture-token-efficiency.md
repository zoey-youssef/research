---
id: architecture-token-efficiency
title: What do token reduction, recurrent or attention layers and encoder size cost a game policy?
areas: [representation-learning, memory, rl-algorithms]
queries: [gpu inference latency throughput imagenet accuracy, recurrent sequence model linear attention state space efficient inference, impala resnet encoder atari agent network size, mamba throughput inference faster than transformer]
updated: 2026-12-27
---

# What do token reduction, recurrent or attention layers and encoder size cost a game policy?

## Question

Which architecture choices change what each frame costs a policy that reads game frames, and what do
they cost in accuracy or score: fewer vision tokens (merging, run-length, learned tokens), attention
against recurrent and state-space layers, and the size of the encoder? Ours: a per-game student
distilled from a generalist teacher, acting every frame at 60 Hz (16.7 ms) at batch 1 on a desktop
GPU, an Apple-silicon Mac or a phone.

Which backbones fit a frame on which device, and at which precision, is on the question page
`efficient-architectures`.

## Short answer

- **Fewer tokens buy speed for a little accuracy, depending on model and kernel.** Token merging
  without training nears 2× throughput (a V100 at large batch in C3), losing 4.2-4.7 points on
  AugReg ViT-Ti/16 to B/16 and 0.3-0.8 on ViTs at 384 px or more ([[bolya2023merging#C3]],
  [[bolya2023merging#C2]]). On a video ViT-L, run-length tokens give 1.62× for 0.2 points on
  Kinetics-400 and merging 1.68× for 0.5 ([[choudhury2024runlength#C6]]); merging can't use Flash
  Attention ([[choudhury2024runlength#C17]]), and run-length tokens remove few when the camera or
  subject keeps moving ([[choudhury2024runlength#C18]]). Learned tokens' measured speed-up fell
  short of their FLOP ratio ([[ryoo2021tokenlearner#C6]]).
- **Sequence models: cost per step, and no per-step policy timing.** Mamba, S4, an LSTM and causal linear
  attention take constant time per step ([[gu2024mamba#C1]], [[gu2022efficiently#C13]],
  [[hochreiter1997long#C3]], [[katharopoulos2020transformers#C4]]); self-attention costs the length
  squared over a whole sequence ([[vaswani2017attention#C5]]) but beats recurrence below the width
  ([[vaswani2017attention#C6]]), and a softmax transformer that caches keys and values keeps a state
  that grows with the length ([[katharopoulos2020transformers#C5]]). At one step, in our reading,
  softmax attention costs about the length squared when it recomputes every earlier step and is
  linear in the length with cached keys and values. Generating one image at batch 1,
  linear attention takes 7.3 s on GPU against cached softmax's 10.4 s over 784 MNIST pixels, and
  61.3 against 70.4 s over 3,072 CIFAR-10 values ([[katharopoulos2020transformers#C13]]). Divided by
  the steps (our arithmetic), that is about 9.3 and 20.0 ms a step on GPU, and 7.0 and 14.7 ms on
  CPU, for its 8- and 16-layer image models on unstated hardware. The one phone timing is a 125M
  language model's 15.6 ms execution (iPhone 13, ExecuTorch MPS fp16, batch and sequence length
  unstated) ([[liu2024mobilellm#C14]]); none is a game policy. A local window plus a few global
  tokens makes attention linear in the length ([[beltagy2020longformer#C1]]). A feedback memory, which
  computes time steps one after another, trains at the transformer's 22.3K frames/s in maze
  navigation RL (20 CPU cores, 1 GPU). On WikiText-103, at the same model size and attention span, it
  trains at 84.4K against 296K words/s but infers at 2,176 against 592 words/s on 1 GPU (throughputs,
  not the time of one step; [[fan2021feedback#C12]]). A diagonal state-space layer with delayed
  connections between its units takes 1.43-1.83× the base model's time per token run serially (one CPU thread;
  gene labelling, not control; [[chiang2026state#C16]]).
- **Sequence models: accuracy.** On POPGym's small memory tasks under PPO, 15M steps and a state of
  at most 256, GRU leads (mean MMER 0.349), linear attention (POPGym's FART, with a positional
  encoding added) scores 0.138 and the state-space S4D is last (-0.180) ([[morad2023popgym#C3]],
  [[morad2023popgym#C4]]); it is not a frame-by-frame game policy either. In a humanoid PPO task
  from depth images, swapping one method's attention memory for a parameter-matched GRU, LSTM,
  Mamba-2 or DeltaNet made success drop sharply at the end of the training range
  ([[bohlinger2026forgetmenot#C7]]). Outside control, in bits/dim and phoneme error (lower is
  better), linear attention is slightly worse than softmax on MNIST (0.644 against 0.621), better on
  CIFAR-10 at equal training time (3.40 against 3.47) and clearly worse on speech (8.08 against
  5.12), where it beats a bidirectional LSTM (10.94) and takes 824 s a training epoch against its
  1,047 ([[katharopoulos2020transformers#C10]], [[katharopoulos2020transformers#C11]],
  [[katharopoulos2020transformers#C16]]).
- **Bigger game encoders often score higher, depending on data, pretraining and architecture.** A
  deep residual network beats a shallow one on Atari and DMLab ([[espeholt2018impala#C10]]); at 100k
  steps, larger ResNets score below a small CNN without pretraining and above it with
  ([[schwarzer2021pretraining#C5]]); offline on 40 games, Q-learning scores rise with ResNet size,
  but CQL on three IMPALA widths stays flat or falls, which the authors put down largely to the
  IMPALA architecture ([[kumar2023diverse#C6]]); cloning one expert, the return-optimal model size
  grows with compute ([[tuyls2024scaling#C4]]). A CNN picks an Atari action in about 0.1 ms,
  hardware not described ([[guo2014deep#C8]]). Conditionally, a deeper residual encoder still fits a
  60 Hz frame on a desktop GPU (the compatibility block below).

## Evidence

### Fewer vision tokens

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[bolya2023merging#C2]] | Merging without training on large SWAG models: ViT-L/16 at 512 px 88.06 to 87.80 (2.05×, 12.8 to 26.3 im/s), ViT-H/14 at 518 px 88.55 to 88.25 (2.06×); ViT-B/16 at 384 px loses 0.71 at 1.96× | [[bolya2023merging#A1]], [[bolya2023merging#A2]], [[bolya2023merging#A3]], [[bolya2023merging#A4]], [[bolya2023merging#A5]] | read | - |
| [[bolya2023merging#C3]] | Merging without training, near 2× V100 throughput: AugReg B/16 84.57 to 80.38, S/16 81.41 to 77.01, Ti/16 75.50 to 70.79 (1.80×), L/16 −2.27, L/16 at 384 px −0.78; the authors credit depth for the smaller loss in large models | [[bolya2023merging#A1]], [[bolya2023merging#A2]], [[bolya2023merging#A3]], [[bolya2023merging#A4]], [[bolya2023merging#A5]] | read | - |
| [[choudhury2024runlength#C6]] | Inference only, video ViT-L, Kinetics-400 / SSv2: baseline 84.8 / 74.3 at 11.5 clips/s; run-length 84.6 / 74.1 at 18.71 (1.62×); merging (r = 64) 84.3 / 73.6 at 19.3 (1.68×), slightly faster and less accurate | [[choudhury2024runlength#A1]], [[choudhury2024runlength#A3]], [[choudhury2024runlength#A4]], [[choudhury2024runlength#A5]], [[choudhury2024runlength#A6]], [[choudhury2024runlength#A7]] | read | - |
| [[choudhury2024runlength#C17]] | Merging relies on a weighted attention that can't use Flash Attention and similar kernels, which the authors say makes it slower than run-length tokens | [[choudhury2024runlength#A5]] | read | - |
| [[choudhury2024runlength#C18]] | With constant camera or subject motion, run-length tokenization removes few tokens, so count and speed stay near the standard ViT's | [[choudhury2024runlength#A6]] | read | - |
| [[ryoo2021tokenlearner#C6]] | At 512 px, ViT-L/16 with learned tokens measured 2000 images/s against 1400 for the base, less than the FLOP ratio, put down to bottlenecks such as data loading; hardware, batch and variant not stated | [[ryoo2021tokenlearner#A1]], [[ryoo2021tokenlearner#A2]] | read | - |

### Sequence models: cost per step and accuracy

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[gu2024mamba#C1]] | Training compute and memory are linear in sequence length, and autoregressive generation takes constant time per step with no cache of past elements | [[gu2024mamba#A1]] | read | - |
| [[gu2022efficiently#C13]] | Run as a recurrence, S4 needs constant memory and computation per time step, unlike standard autoregressive models whose cost grows with context | [[gu2022efficiently#A1]] | read | - |
| [[hochreiter1997long#C3]] | LSTM's update cost is O(1) per weight and time step (O(W) per step, as BPTT for a fully recurrent net), and its storage is O(W), independent of sequence length: unlike full BPTT it is local in space and time | [[hochreiter1997long#A1]] | read | - |
| [[vaswani2017attention#C5]] | Per layer, self-attention costs O(n²·d) with O(1) sequential operations and O(1) maximum path length, vs O(n·d²), O(n), O(n) for recurrent, O(k·n·d²), O(1), O(log_k n) for (dilated) convolution, and O(r·n·d), O(1), O(n/r) for self-attention restricted to a neighbourhood r | [[vaswani2017attention#A18]] | read | - |
| [[vaswani2017attention#C6]] | Self-attention layers are faster than recurrent ones when the sequence length n is smaller than the representation dimension d, which is most often the case for word-piece and byte-pair sentence representations | [[vaswani2017attention#A6]], [[vaswani2017attention#A18]] | read | - |
| [[beltagy2020longformer#C1]] | The attention cost is linear in the sequence length (window plus a few global tokens), and memory grows linearly where full self-attention runs out of GPU memory on long sequences | [[beltagy2020longformer#A2]] | read | - |
| [[beltagy2020longformer#C2]] | Of the implementations, the chunked one is fastest but uses twice the memory a perfect one would and lacks dilation; the custom CUDA kernel is the most memory-efficient and as fast as optimised full attention | none | read | - |
| [[fan2021feedback#C12]] | Speed, transformer vs feedback: WikiText-103 at fixed model size and attention span trains at 296K vs 84.4K words/s and infers at 592 vs 2,176; WMT En-De with 6 encoder and 2 decoder layers 280K vs 126K and 3,190 vs 5,410; maze-navigation RL (20 CPU cores, 1 GPU) trains at 22.3K frames/s for both; inference on 1 GPU | [[fan2021feedback#A1]], [[fan2021feedback#A3]], [[fan2021feedback#A4]] | read | - |
| [[katharopoulos2020transformers#C4]] | Linear attention at inference takes constant time and memory per prediction; a transformer that recomputes attention for all previous steps costs the square of the current length per step | [[katharopoulos2020transformers#A1]], [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A4]] | read | - |
| [[katharopoulos2020transformers#C5]] | A softmax transformer with cached keys and values is also recurrent, but its state grows with the length and its complexity stays quadratic in it; the linear state is fixed and each step costs the same | [[katharopoulos2020transformers#A1]], [[katharopoulos2020transformers#A2]] | read | - |
| [[katharopoulos2020transformers#C12]] | Batched image generation against cached softmax: 142.8 vs 7.56 images/s on MNIST, 17.85 vs 0.32 on CIFAR-10 | [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A3]], [[katharopoulos2020transformers#A5]], [[katharopoulos2020transformers#A6]] | read | - |
| [[katharopoulos2020transformers#C13]] | One image at batch 1, GPU seconds (MNIST; CIFAR-10): linear 7.3; 61.3, softmax 10.2; 300.1, cached softmax 10.4; 70.4. CPU seconds: linear 5.5; 45.1, softmax 72.6; 8,651.4, cached 7.4; 71.9 | [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A3]], [[katharopoulos2020transformers#A4]], [[katharopoulos2020transformers#A5]] | read | - |
| [[katharopoulos2020transformers#C10]] | MNIST bits/dim and images/s: softmax 0.621 and 0.45, linear 0.644 and 142.8 (317x) | [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A3]], [[katharopoulos2020transformers#A4]], [[katharopoulos2020transformers#A5]], [[katharopoulos2020transformers#A6]] | read | - |
| [[katharopoulos2020transformers#C11]] | CIFAR-10 bits/dim and images/s after 7 days each: softmax 3.47 and 0.004, linear 3.40 and 17.85 (4,462x), with 3 times softmax's epochs | [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A3]], [[katharopoulos2020transformers#A4]], [[katharopoulos2020transformers#A5]], [[katharopoulos2020transformers#A6]], [[katharopoulos2020transformers#A7]] | read | - |
| [[katharopoulos2020transformers#C16]] | WSJ speech, phoneme error rate and seconds per epoch: softmax 5.12 and 2,711, linear 8.08 and 824, Bi-LSTM 10.94 and 1,047 | [[katharopoulos2020transformers#A2]], [[katharopoulos2020transformers#A3]], [[katharopoulos2020transformers#A8]] | read | - |
| [[gu2024mamba#C12]] | Inference throughput is 4-5x that of a similar-sized Transformer at prompt length 2048, since without a KV cache much larger batches fit; an untrained Mamba-6.9B is faster than a Transformer-1.3B | [[gu2024mamba#A1]], [[gu2024mamba#A2]] | read | - |
| [[liu2024mobilellm#C14]] | On an iPhone 13 (iOS 17.2.1, ExecuTorch with MPS, fp16; batch and sequence length not stated; execution time averaged over 50 iterations), load / initialisation / execution: MobileLLM-125M 39.2 / 1361.7 / 15.6 ms; LS-125M 43.6 / 1388.2 / 16.0 ms; a 60-layer unshared model 68.6 / 3347.7 / 29.0 ms. Layer sharing costs 2.2% load-plus-init and 2.6% execution, against 143% and 86% for real extra depth | [[liu2024mobilellm#A5]], [[liu2024mobilellm#A6]] | read | - |
| [[morad2023popgym#C3]] | POPGym, PPO: mean MMER over all environments GRU 0.349, IndRNN 0.259, LSTM 0.255, Elman 0.249, TCN 0.233, LMU 0.229, frame stack 0.190, FART 0.138, FWP 0.112, MLP 0.067, DNC 0.065, PosMLP 0.064, S4D -0.180; without the Labyrinth tasks GRU 0.326 stays best | [[morad2023popgym#A1]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] | read | - |
| [[morad2023popgym#C4]] | Models that beat LSTM and GRU on supervised sequence tasks (IndRNN, LMU, FART, S4D, DNC, TCN) mostly do not in POPGym; S4D is unstable and often crashed from exploding weights; the authors say the cause is unclear | [[morad2023popgym#A1]], [[morad2023popgym#A3]], [[morad2023popgym#A4]], [[morad2023popgym#A5]] | read | - |
| [[bohlinger2026forgetmenot#C7]] | With the memory backbone replaced by parameter-matched GRU, LSTM, Mamba-2 or DeltaNet, success drops sharply at the end of the training range; a 20 s Transformer-XL inside the method still fails by 18 stones | [[bohlinger2026forgetmenot#A1]], [[bohlinger2026forgetmenot#A2]], [[bohlinger2026forgetmenot#A3]], [[bohlinger2026forgetmenot#A4]] | read | - |
| [[chiang2026state#C9]] | At length 1,024 a parallel step with ten iterations takes 11.8–55.0 ms, 3.5–11.6 times faster than serial training and 0.74–1.09 times an eight-layer base model's, though four layers already learn in LRU, S6, Mamba and D-LinOSS; the ranges include official LrcSSM, where the connectome model does not learn | [[chiang2026state#A1]], [[chiang2026state#A2]], [[chiang2026state#A4]] | read | - |
| [[chiang2026state#C16]] | Parallel training of the gene model is 4.9–16.3 times faster than serial, but where the base step cost does not depend on the weights (six blocks) takes 3.4–9.1 times the base model's time; serial deployment on one CPU thread takes 1.43–1.83 times the base model's time per token, under either delay cap | [[chiang2026state#A1]], [[chiang2026state#A2]], [[chiang2026state#A6]] | read | - |

Mamba's figures are on an A100 ([[gu2024mamba#A2]]), chiang2026state's training steps on an H200 (its per-token ratio on one CPU thread), MobileLLM's on an iPhone 13
([[liu2024mobilellm#A6]]); linear attention's one-image times name no hardware, its throughput is
batched generation and its softmax without a cache recomputes every step
([[katharopoulos2020transformers#A4]]); POPGym's rows are scores on small memory tasks, with no
latency. C10, C11 and C16 also give accuracy (lower bits/dim and phoneme error are better) and C16
training time per epoch. Feedback memory's row gives throughputs, not the latency of one step;
[[beltagy2020longformer#C2]] compares implementations' speed and memory; the rest count operations.

### Networks that play games

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C8]] | The CNN takes about 1e-4 s to select an action, while UCT takes seconds on the same computer (hardware not described) | [[guo2014deep#A5]], [[guo2014deep#A7]] | read | - |
| [[espeholt2018impala#C10]] | On both Atari and DMLab the deep residual network scores higher than the shallow one, on Atari with either algorithm (A3C or IMPALA) | [[espeholt2018impala#A3]], [[espeholt2018impala#A4]], [[espeholt2018impala#A5]], [[espeholt2018impala#A6]], [[espeholt2018impala#A7]] | read | - |
| [[schwarzer2021pretraining#C5]] | Pretraining unlocks larger networks: SGI-M/S (3-layer CNN, Mixed 3M) gives only minor benefit (IQM 0.444 vs about 0.38 without pretraining, the latter read off Fig. 3), while without pretraining the medium and large ResNets score lower than the small CNN (IQM about 0.24 and 0.11); with 3M Mixed frames the three reach about 0.45, 0.57 and 0.60, and the large one with 6M reaches 0.745 | [[schwarzer2021pretraining#A1]], [[schwarzer2021pretraining#A2]], [[schwarzer2021pretraining#A4]] | read | - |
| [[tuyls2024scaling#C4]] | Cloning one expert's actions, mean return against model size peaks at each compute budget, and the best return and its model size grow with FLOPs as power laws | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A3]], [[tuyls2024scaling#A4]], [[tuyls2024scaling#A5]], [[tuyls2024scaling#A6]], [[tuyls2024scaling#A8]] | read | - |
| [[kumar2023diverse#C6]] | Offline Q-learning on near-optimal 40-game data (one seed): scores rise with ResNet size, while CQL on three IMPALA widths stays flat or falls; the authors largely blame the IMPALA architecture | [[kumar2023diverse#A1]], [[kumar2023diverse#A2]], [[kumar2023diverse#A3]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]] | read | - |

### Compatibility: a deeper encoder within a 60 Hz frame

Statement, conditional on the open rows: a student can use a deeper residual encoder, which scores
higher on Atari ([[espeholt2018impala#C10]]), and still act within a 60 Hz frame on a desktop GPU,
where 71-79% CNN backbones take under 1 ms at batch 1 ([[vasu2023mobileone#C6]]).

Assume:
- S1: the student acts on every frame at 60 Hz, at batch 1, and shares the 16.7 ms with the emulator
- S2: it runs on our hardware: a desktop NVIDIA GPU, an Apple-silicon Mac or a recent phone
- S3: it reads game frames and is judged by one game's score, distilled from a generalist teacher
- S4: the deeper encoder costs no more at batch 1 than MobileOne-S4 at its input size

| Claim | Assumptions |
|---|---|
| [[espeholt2018impala#C10]] | [[espeholt2018impala#A3]], [[espeholt2018impala#A4]], [[espeholt2018impala#A5]], [[espeholt2018impala#A6]], [[espeholt2018impala#A7]] |
| [[vasu2023mobileone#C6]] | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A8]], [[vasu2023mobileone#A9]] |

Union: S1, S2, S3, S4, [[espeholt2018impala#A3]], [[espeholt2018impala#A4]], [[espeholt2018impala#A5]], [[espeholt2018impala#A6]], [[espeholt2018impala#A7]], [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A8]], [[vasu2023mobileone#A9]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[vasu2023mobileone#A1]] / S2 | unverified | A1 times Core ML on an iPhone 12; our phone and Mac differ | experiment: time the candidate students at batch 1 on our machines |
| [[vasu2023mobileone#A1]] / S1 | unverified | A1 is the minimum over many runs; a frame deadline needs the worst frame | paper: per-frame latency spread on phones |
| [[vasu2023mobileone#A9]] / S1 | unverified | A9 is a median of 100 runs, not the worst frame | experiment: per-frame latency distribution on our GPU |
| [[vasu2023mobileone#A9]] / S2 | unverified | A9 uses TensorRT on an RTX 2080Ti; our GPU and runtime differ | experiment: the same timing, on our desktop GPU |
| [[vasu2023mobileone#A2]] / S2 | unverified | A2 runs in fp16; our runtime may not | experiment: the same timing, at the precision we deploy |
| [[vasu2023mobileone#A3]] / S3 | unverified | A3 is 224 px ImageNet top-1; our input is game frames, our score a game's | paper: efficient backbones measured as game-policy encoders |
| [[vasu2023mobileone#A3]] / [[espeholt2018impala#A5]] | unverified | the latency is for 224 px inputs; the Atari encoder reads App. G's observations, whose size the note doesn't record | paper: read the observation size in [[espeholt2018impala]] App. G |
| S4 / [[espeholt2018impala#A5]] | unverified | only MobileOne was timed; IMPALA's deep network wasn't, and rankings depend on the model mix ([[vasu2023mobileone#A4]]) | experiment: time IMPALA's deep network at batch 1 |
| [[espeholt2018impala#A3]] / S3 | unverified | A3 trains by RL on about 200M frames per game; our student is distilled | paper: encoder depth in policy distillation |
| [[espeholt2018impala#A5]] / S1 | unverified | A5's observation settings may repeat actions; our student acts on every frame | paper: read the action repeat in [[espeholt2018impala]] App. G |

## Conflicts

- Token merging speeds a video ViT-L 2.22× at r = 65 in [[bolya2023merging#C9]], 1.68× at r = 64 in
  [[choudhury2024runlength#C6]], at about the same GFLOPs. The setting explains it: an fp32 V100 at
  its best batch ([[bolya2023merging#A4]]) against one H100 at batch 1 with Flash Attention
  ([[choudhury2024runlength#A5]], [[choudhury2024runlength#A7]]), which merging can't use
  ([[choudhury2024runlength#C17]]).
- Linear attention beats a bidirectional LSTM on speech (phoneme error 8.08 against 10.94,
  [[katharopoulos2020transformers#C16]]) and scores below an LSTM on POPGym (FART 0.138, LSTM 0.255,
  [[morad2023popgym#C3]]). The settings differ: supervised, non-autoregressive speech
  ([[katharopoulos2020transformers#A8]]) against PPO on small partially observed tasks
  ([[morad2023popgym#A1]], [[morad2023popgym#A2]]). That is a likely explanation, not a tested one:
  POPGym sees supervised-task winners mostly fail to beat LSTM and GRU, cause unclear
  ([[morad2023popgym#C4]]).
- GRU leads linear attention and S4D on POPGym ([[morad2023popgym#C3]]), while an attention memory
  with custom eviction and tags beats GRU and Mamba-2 backbones at the end of a humanoid task's training
  range
  ([[bohlinger2026forgetmenot#C7]]). The tasks and the memory differ; no note compares both.
- Bigger ResNets score below a small CNN without pretraining in [[schwarzer2021pretraining#C5]], the
  deep one above the shallow in [[espeholt2018impala#C10]]: 100k agent steps
  ([[schwarzer2021pretraining#A1]]) against about 200M frames a game ([[espeholt2018impala#A3]]).

## Gaps

- paper: efficient backbones (MobileNet, MobileOne, token-reduced ViTs) as encoders of game or
  distilled policies on game frames, depth and size against the teacher's score; all accuracies here
  are ImageNet or video.
- paper: milliseconds per step of small recurrent, state-space and attention policies at batch 1.

## What it means for us

For our per-game 60 Hz student, distilled from a generalist teacher, the one combined statement is
on the desktop: a deeper residual encoder conditionally still fits the frame, so game score rather
than speed could set its size; cloning one PPO expert per Atari game, the return-optimal size grows
with compute ([[tuyls2024scaling#C4]]), while at 100k steps bigger ResNets needed pretraining to
help ([[schwarzer2021pretraining#C5]]). Token reduction is measured on ImageNet and video ViTs, at
large batch or on an H100, so its gain is untested on our devices and on game frames. Recurrent,
state-space and linear-attention layers are counted in operations or timed on language, image and
sequence-labelling models (linear attention only 1.14-1.42x ahead of cached softmax on GPU at batch 1,
[[katharopoulos2020transformers#C13]]), and feedback memory only by throughput
([[fan2021feedback#C12]]), so none has a per-step game-policy timing to choose a student on.

<!-- kb:written-against
beltagy2020longformer status=read tldr=689fb6e2 related=6cf56f0e limitations=c0214f1d experiments=d789759b C1=4b68067d C2=3347db7e C3=97439a13 C4=4edc7dcb C5=8609309e C6=85f0ad98 C7=fc2ad5b1 C8=a69cf4a6 C9=87874210 C10=267740cc C11=fbc9ff11 C12=d4abc017 C13=f7403ffc C14=0eea642d C15=6d1cb920 C16=e3f44f78 A1=bd55047f A2=8cbbb6d6 A3=0025ab42 A4=544bb3c8 A5=23a78c31 A6=f2580b07
bohlinger2026forgetmenot status=read tldr=4b22dffc related=27a63f43 limitations=d6e243d2 experiments=d789759b C1=5e30d830 C2=61ffb65a C3=be4d14bb C4=c360fd0b C5=567095cb C6=cd8157ae C7=dfdb648f C8=1310ef84 C9=b9ce6d88 C10=c1d8d6c9 C11=932f3ec5 C12=b1972b6e C13=00b3b483 C14=f94bd433 C15=aff3b7aa C16=5a45df0c A1=3bb47b63 A2=0a6a6dce A3=0dacc5b8 A4=365349e3 A5=21f49633 A6=ce330460 A7=87297e02
bolya2023merging status=read tldr=aaf0785a related=16475a95 limitations=4a934305 experiments=d789759b C1=678f8399 C2=11674be9 C3=bfb5a4e2 C4=26de280c C5=3a5d7391 C6=89f70aa4 C7=d860e724 C8=c2295ece C9=3715b85d C10=6d11474c C11=0c0a4a2f C12=f7e86ff2 C13=93561678 C14=3fabc020 C15=5075f062 C16=f9a31af8 C17=9951a2be C18=c3700cc9 C19=89f88c9f C20=673b9016 A1=338dc9fd A2=292318de A3=8a153478 A4=2d43bc14 A5=aa68c681 A6=2cda1877 A7=e85b11a7 A8=6cba68af
chiang2026state status=read tldr=f5dde32d related=67e30120 limitations=096bfb0a experiments=d789759b C1=f7681591 C2=641395c0 C3=76a6de0a C4=3e56dd81 C5=5b92b337 C6=db6314b9 C7=ec972652 C8=b5e95cbc C9=c55b6873 C10=9590780e C11=e1f27303 C12=238c9d55 C13=9be8fe56 C14=9648fda0 C15=b0336d4e C16=580dc936 A1=38565be4 A2=f06dc4d8 A3=d0e59e25 A4=a5018885 A5=d4e8d8a7 A6=7fd13ef1 A7=4f9758d8
choudhury2024runlength status=read tldr=bd52a007 related=f4904235 limitations=98eb3c62 experiments=d789759b C1=67d4f356 C2=bd7bba4b C3=9a3e1ed8 C4=47b01158 C5=b4d19d11 C6=c4179080 C7=b2404104 C8=af0953a7 C9=eeabf371 C10=06e9df03 C11=98da3594 C12=87bb5c39 C13=2a36a41a C14=e5e0867e C15=12ec444f C16=3d69cd5f C17=3b5a8e75 C18=ef056115 A1=70bbcf09 A2=c85d009e A3=36703136 A4=0b6b828a A5=f6761568 A6=4ba374fc A7=125f149d A8=c9fb0b85 A9=f1434c7d
espeholt2018impala status=read tldr=ac228451 related=93af43ad limitations=fc29c9b6 experiments=9a7ee2f6 C1=0e663477 C2=0024d2a6 C3=ae0f344c C4=1912205c C5=1aefb8a3 C6=91a14b01 C7=f7f7d375 C8=5fd2f736 C9=9b972c8f C10=ed191518 C11=48ce8f23 C12=9b393fdc C13=5e7a184d C14=73a5b7d8 A1=9b5c1ced A2=ed384bc2 A3=89969d94 A4=e225ae7b A5=b6617b5e A6=1d29b288 A7=8b563bfd A8=202595d1 A9=40fe174b A10=85653845 A11=bb90e4fd
fan2021feedback status=read tldr=0af01dc5 related=f7463cd4 limitations=ddf15ade experiments=d789759b C1=b1f69bad C2=ce7d31e1 C3=14361017 C4=14c2bf09 C5=d65a4f91 C6=2d626478 C7=e3d8258a C8=1cdbd649 C9=55def03f C10=b67fad52 C11=5dcb896a C12=211c57c6 C13=d671524f C14=8b49af9b C15=95b8e1eb C16=9292dbd4 C17=e5ba31b3 C18=63eb2252 A1=56079673 A2=56d3b8fe A3=8440a486 A4=df4cd8fe A5=1306ada8
gu2022efficiently status=read tldr=db34d201 related=39f13f55 limitations=d19f7bc0 experiments=d789759b C1=b1f4d769 C2=d4216f46 C3=833d1f74 C4=085a2b97 C5=dd1255e3 C6=df47eeb8 C7=fa550de6 C8=5bce4a70 C9=5e4f3788 C10=82bf7316 C11=a1d1eca0 C12=1e227ed1 C13=eea84216 C14=75536e6b C15=ad86a2b9 C16=d437c9d5 A1=fcac70a6 A2=7decf208 A3=2b8865f1 A4=f183aefb A5=18d19da2
gu2024mamba status=read tldr=1589c350 related=3bdabb0a limitations=e63ee92a experiments=d789759b C1=ef269127 C2=c661b88f C3=835d75a7 C4=3ce59707 C5=a86c3b27 C6=cb0e80a5 C7=50abc138 C8=1d8dc665 C9=ff9cae19 C10=5398e15e C11=07108ae2 C12=15a5ebd7 C13=3a50b7eb C14=14fa0baf C15=7e27fcdf C16=34978ea2 C17=8380c078 C18=0ae60ebd C19=2ac0646f C20=740a550d A1=8d56fc31 A2=08fdc57d A3=37988f47 A4=1dc2a7aa A5=06d4df88 A6=7d4da9da
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
hochreiter1997long status=read tldr=16366414 related=1375dca8 limitations=f057e95f experiments=d789759b C1=b6874c59 C2=732c2864 C3=bf0483ad C4=8fd99bcc C5=a0060456 C6=f0179ad8 C7=62028da8 C8=b248dc8e C9=0a359016 C10=674d6ca6 C11=80cd82a5 C12=6ef0d1d4 C13=a051a67e C14=11fe75aa C15=a23c8f5d C16=48e03261 C17=e2957354 A1=23dec4d0 A2=590998ba A3=0d051c85 A4=43acebde A5=d7908676
katharopoulos2020transformers status=read tldr=574b1051 related=15f07da5 limitations=0d0d927b experiments=d789759b C1=d8ffa67a C2=270d49e7 C3=1d7b4786 C4=2bc221cd C5=e5f8ad78 C6=0bd7dcd0 C7=51cc1323 C8=241cfb17 C9=f81702e4 C10=d6e5101d C11=2576e622 C12=65ae4387 C13=ad69fb17 C14=a47245b6 C15=a7939615 C16=9a787766 C17=5e08004b A1=b77b74a7 A2=269ada28 A3=92c0b91a A4=46224640 A5=c5d0acac A6=a44158d3 A7=f1ead4a8 A8=e068a9ab A9=26f8e239 A10=262ff036
kumar2023diverse status=read tldr=9338614e related=60af74cf limitations=8a1485f2 experiments=d789759b C1=f648817a C2=d4f01d05 C3=029cfeb9 C4=51e3b14f C5=4d3caad6 C6=3b78e18e C7=1cd7232e C8=193644c2 C9=11a8183a C10=59a73a12 C11=3a3048fd C12=60814270 C13=fcdc3ca8 C14=94d51ee5 C15=0b3278a5 C16=ee2085a0 C17=3777f35c A1=52f738f5 A2=eda4f623 A3=c2705674 A4=b11b2540 A5=43b3bc71 A6=6576714e A7=b37bb743
liu2024mobilellm status=read tldr=d898aed8 related=d2f781b4 limitations=0a565114 experiments=d789759b C1=8d1942b1 C2=940798e3 C3=33b00626 C4=8542f58d C5=0a8f2dbf C6=36044a4d C7=7b19de52 C8=675df026 C9=12531ead C10=91cdfc05 C11=064f1a85 C12=4bdf9684 C13=22f1ba4d C14=8bae9053 C15=5a9e1d5b C16=9f60523c C17=d8de6b55 A1=41b63821 A2=5cf4163d A3=d8ace8ae A4=e9f15283 A5=756830f1 A6=4186e8ba A7=3e4a2601 A8=c4805e77 A9=9538adbd A10=22412ca8 A11=cfbe88c4
morad2023popgym status=read tldr=65707669 related=114b7a15 limitations=ba393da9 experiments=d789759b C1=18b5937e C2=a8e5c1e3 C3=a21a176f C4=29ea8ea3 C5=df027406 C6=863dee15 C7=ed009a4c C8=acca67d7 C9=58cf8ea0 C10=46eeb1da A1=d5a56e07 A2=51276d4f A3=fb231497 A4=97393bfe A5=5eee002e A6=8b7a6d19 A7=1aebf63e
ryoo2021tokenlearner status=read tldr=5d723500 related=cfec67cd limitations=90dc2a57 experiments=d789759b C1=4bcc4ac9 C2=d569e0ed C3=e0a8cb83 C4=0dd963d6 C5=63681731 C6=91b14590 C7=3bab799b C8=2018dd2b C9=783a3c68 C10=dda3b0df C11=cd250b65 C12=b5a1e7f4 C13=f038944b C14=8b2e7cb4 C15=db57865d C16=3713eaf7 C17=9cf9201c C18=f75620c2 C19=15fdbbb4 C20=a8a9a7a8 C21=5607abda A1=d47354d8 A2=2364c272 A3=cb7961e3 A4=bdc67d21 A5=fc722b2a A6=737d11c5
schwarzer2021pretraining status=read tldr=0350398b related=37fc2900 limitations=1ba88fbf experiments=d789759b C1=61cce867 C2=210d8232 C3=c582fe3f C4=0223c8da C5=9d9cb59c C6=feb5c950 C7=2f9c4d7e C8=40f626f6 C9=e68f3edf C10=e82d49cc C11=436ee5b7 A1=499d9712 A2=71b96e07 A3=7e58781e A4=85b0e019 A5=a027412f A6=dc7f3549 A7=72c68d91
tuyls2024scaling status=read tldr=87f82421 related=03659842 limitations=2df3d192 experiments=d789759b C1=2f39da09 C2=76e71456 C3=a39ca27f C4=b3b8e917 C5=85928f6e C6=620963c2 C7=463e683e C8=1102d66f C9=c37d6328 C10=576bb21c C11=3bd4ebfd C12=fe0af4f5 C13=f2fff795 C14=a8349ad6 C15=f2805b64 C16=3b3d6d37 C17=81fe33f5 A1=629cb4f0 A2=b5d36412 A3=eb52f07d A4=0d12683d A5=6bbedf32 A6=e2746a6c A7=2ea216bc A8=2b1b30aa
vasu2023mobileone status=read tldr=5969cbdf related=01a3fa33 limitations=a43cf271 experiments=d789759b C1=8d13a814 C2=4bc5f6b2 C3=afb56d12 C4=04a2915f C5=c3b59120 C6=f6040eba C7=119ccb4b C8=0b5e26b3 C9=a80a80dd C10=5782910d C11=65b9d02a C12=cbf78e9a C13=b0a382be C14=1a9eabb7 C15=03a3e64b C16=9eb90c0b C17=408ef666 C18=be5cf26e C19=12c65368 C20=a2677574 C21=2c5b132a C22=20730acc C23=6927e722 C24=3a1b8a90 C25=2453aefb C26=06ff12c6 C27=f67d0c4d C28=8bc9db89 C29=aa557d4a A1=b6aed923 A2=2f99325b A3=86104479 A4=12aea3a3 A5=d2b39542 A6=06eb16f6 A7=0cfd5f9d A8=0a79190b A9=c9111f93 A10=2d739152
vaswani2017attention status=read tldr=e1320333 related=bd5a386d limitations=34be06b8 experiments=d789759b C1=99a95dd5 C2=8aa31347 C3=e26d0484 C4=a27f73c7 C5=7f8bf092 C6=5ee2dbc4 C7=e17bfe39 C8=5802ddd9 C9=6c0a60d1 C10=d42d8508 C11=2dc9313f C12=e7a25061 C13=040e200a C14=8f181ac7 C15=5c08ac4c C16=f7b56a75 C17=3dca2d01 A1=c95a3ed8 A2=9be30ec1 A3=df179fdb A4=1dd8be88 A5=16580596 A6=da50890c A7=66581977 A8=5e9091cb A9=aec1192f A10=739987a8 A11=c29cbfb4 A12=9f991316 A13=4618d18d A14=594da114 A15=d486a2f9 A16=76c266a2 A17=d74bf2d8 A18=6f411c87
query "gpu inference latency throughput imagenet accuracy": bolya2023merging cai2019proxylessnas choudhury2024runlength dollar2021scaling gu2024mamba jacob2018quantization lee2019gpus li2022efficientformer lin2020space liu2022convnet qin2024mobilenetv4 reddi2022mlperf tan2021efficientnetv2 vasu2023mobileone wu2019edge yang2018netadapt zhao2026causal
query "recurrent sequence model linear attention state space efficient inference": beltagy2020longformer choudhury2024runlength delfosse2023continuity diazortiz2026recurrent fan2021feedback godbole2024playbook gu2022efficiently gu2024mamba hochreiter1997long kapturowski2019recurrent katharopoulos2020transformers radosavovic2020designing vaswani2017attention zhang2026oscillations
query "impala resnet encoder atari agent network size": espeholt2018impala hessel2019popart kapturowski2019recurrent kumar2023diverse lee2022multigame pasukonis2023mazes samsami2024mastering schwarzer2021pretraining sokar2023dormant taiga2023pretraining tuyls2024scaling
query "mamba throughput inference faster than transformer": bohlinger2026forgetmenot chiang2026state choudhury2024runlength gu2024mamba katharopoulos2020transformers liu2022convnet wang2020minilm
-->

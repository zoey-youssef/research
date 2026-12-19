---
id: model-compression
title: What do pruning, quantisation and low-rank methods cost in accuracy at a given size and latency?
areas: [distillation-compression]
queries: [pruning accuracy sparsity parameters, quantization 8-bit accuracy latency, structured pruning filter latency speedup, sparse model latency speedup on-device, SVD low-rank decomposition weight matrix]
updated: 2026-12-19
---

# What do pruning, quantisation and low-rank methods cost in accuracy at a given size and latency?

## Question

How much accuracy does a network lose when pruned, quantised or factorised, and how much
smaller and faster does it get? Setting: a per-game student distilled from a generalist teacher,
acting on each 60 Hz frame (16.7 ms), judged by game score against the teacher's (distilling
into a smaller network: page `policy-distillation-per-game-student`).

## Short answer

- **8-bit quantisation costs little per channel, or fine-tuned from a float checkpoint.** Weights
  shrink 4 times ([[krishnamoorthi2018quantizing#C1]]); per-channel 8 bits after training stay
  within 2.2 points on nine ImageNet CNNs ([[krishnamoorthi2018quantizing#C3]]); per-layer ones
  destroy MobileNets ([[krishnamoorthi2018quantizing#C2]]) unless fine-tuned (within 1.8,
  [[krishnamoorthi2018quantizing#C6]]). Trained with simulated quantisation over a full schedule, from an unstated start
  ([[jacob2018quantization#A3]]), Inception v3 loses 3.0 points
  ([[jacob2018quantization#C3]]; see "Conflicts"). On one Pixel 2 core times fall 1.5 to 2.6 times,
  MobileNet v1 155 to 68 ms ([[krishnamoorthi2018quantizing#C13]]); only the DSP gets it just under
  a frame, 16 ms ([[krishnamoorthi2018quantizing#C14]]).
- **Below 8 bits, at equal width it costs more**: 4-bit weights, fine-tuned, give MobileNet v1 0.65
  against 0.709 ([[krishnamoorthi2018quantizing#C7]]); a wider 4-bit network can reach almost the
  same accuracy at 25% less size ([[krishnamoorthi2018quantizing#C12]]).
- **Unstructured pruning keeps accuracy at large sparsity; speed needs sparse kernels.** FC-heavy
  AlexNet and VGG-16 keep it with 1/9 and 1/13 of their weights ([[han2015connections#C1]]);
  MobileNet at 75% sparsity falls from 70.6 to 67.7, above a dense width-0.5 one that has more
  (1.32M against 1.09M; [[zhu2018prune#C5]], [[zhu2018prune#C6]]), also in MB with index overhead
  ([[zhu2018prune#C13]]); the edge is smaller than in bigger models ([[zhu2018prune#C14]]). Sparse
  kernels make sparse MobileNets and EfficientNet 1.3-2.4 times faster at about equal accuracy on
  one phone core ([[elsen2020sparse#C4]]).
- **Filter pruning gives a smaller dense network**, fast without special libraries
  ([[li2017pruning#C7]]): VGG-16 on CIFAR-10 with 34% fewer FLOPs, error 6.75% to 6.60%
  ([[li2017pruning#C1]]); ResNet-34 on ImageNet loses up to about a point ([[li2017pruning#C4]]).
  Pruned on measured latency, a small MobileNetV1 gets up to 1.7 times faster on a Pixel 1 CPU than
  with multipliers (1.2 on V2), at equal or higher accuracy ([[yang2018netadapt#C1]]).
- **Low-rank: the KB can't answer.** SVD on AlexNet is 5 times smaller at 44.02% error against 42.77% for 9 times
  pruning ([[han2015connections#C10]]) and compresses worse ([[han2016compression#C6]]); projected onto its top k of n
  SVCCA directions a layer keeps about k/n of its parameters and computation, and top CIFAR-10 layers taken one after
  another to 0.35 of their size, in one case, hardly affect accuracy, untimed ([[raghu2017svcca#C14]]); 75% fewer FLOPs can run slower on GPUs, reported from cited work ([[dehghani2022misnomer#C20]]).

## Evidence

### Quantisation: accuracy

| Claim | Says | Assumptions |
|---|---|---|
| [[krishnamoorthi2018quantizing#C6]] | Quantization-aware training brings even asymmetric per-layer 8-bit close to float (MobileNet v1 0.70 against 0.709; largest gap in Table 4 is 1.8 points, ResNet-v2-152) | [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A2]], [[krishnamoorthi2018quantizing#A4]] |
| [[krishnamoorthi2018quantizing#C7]] | At 4-bit weights with 8-bit activations, per-channel fine-tuned networks reach 0.65 (MobileNet v1), 0.62 (v2), 0.732 (ResNet-v1-50), against 0.001, 0.001, 0.54 after training only | [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A2]], [[krishnamoorthi2018quantizing#A4]] |
| [[jacob2018quantization#C3]] | Inception v3 loses more: ReLU6 78.4% float, 75.4% 8-bit, 75.0% 7-bit; ReLU 78.3%, 74.2%, 73.7% | [[jacob2018quantization#A3]], [[jacob2018quantization#A4]] |
| [[ignatov2019benchmark#C11]] | Int8 models are about 4x smaller in size and RAM than 16-bit float (as written) and can run 2-3x faster, at an accuracy cost ranging from small to near-total depending on the task | none |

### Quantisation: size and latency

| Claim | Says | Assumptions |
|---|---|---|
| [[jacob2018quantization#C4]] | Integer MobileNets reach higher ImageNet accuracy than float ones at equal latency; on Snapdragon 835 LITTLE cores at the 33 ms real-time budget the gap is about 10% | [[jacob2018quantization#A1]], [[jacob2018quantization#A2]], [[jacob2018quantization#A3]], [[jacob2018quantization#A4]] |
| [[jacob2018quantization#C5]] | The benefit depends on how fast the chip's float arithmetic is: on Snapdragon 821 the latency reduction is less noticeable | [[jacob2018quantization#A1]], [[jacob2018quantization#A2]] |

### Unstructured pruning: accuracy at a size

| Claim | Says | Assumptions |
|---|---|---|
| [[zhu2018prune#C6]] | Width-1.0 MobileNet pruned 50%, 75%, 90%, 95% (2.13M, 1.09M, 0.46M, 0.25M non-zeros) reaches top-1 69.5, 67.7, 61.8, 53.6; so 75% sparse beats the dense 0.5 model by 4.0 points with fewer non-zeros, and 90% sparse beats dense 0.25 by 11.2 points at the same count | [[zhu2018prune#A1]], [[zhu2018prune#A2]], [[zhu2018prune#A3]], [[zhu2018prune#A4]] |
| [[gale2019sparsity#C10]] | That scheme gives 76.52% top-1 at 80% sparsity, 0.17 points below the dense baseline and 0.41 above AMC's reported result | [[gale2019sparsity#A1]], [[gale2019sparsity#A2]], [[gale2019sparsity#A3]] |
| [[renda2020rewinding#C4]] | ResNet-50 keeps the original ImageNet accuracy at 5.96x compression with iterative learning rate rewinding | [[renda2020rewinding#A1]], [[renda2020rewinding#A2]], [[renda2020rewinding#A3]], [[renda2020rewinding#A4]], [[renda2020rewinding#A5]] |

A collapse at 87.5% recovers with more training ([[zhu2018prune#C4]]); instability at 98% goes if the first conv stays
dense ([[gale2019sparsity#C15]]).

### Unstructured pruning: latency

| Claim | Says | Assumptions |
|---|---|---|
| [[elsen2020sparse#C4]] | The speed-up for about equal accuracy is 1.3-2.4x on Snapdragon 835 | [[elsen2020sparse#A1]], [[elsen2020sparse#A2]], [[elsen2020sparse#A3]], [[elsen2020sparse#A4]], [[elsen2020sparse#A5]], [[elsen2020sparse#A7]] |
| [[elsen2020sparse#C7]] | FLOPs fall much more than time: e.g. MobileNetV1 1120 to 268 MFLOPs for 125 to 58 ms, EfficientNet 730 to 220 for 158 to 110 ms | [[elsen2020sparse#A1]], [[elsen2020sparse#A2]], [[elsen2020sparse#A4]], [[elsen2020sparse#A5]] |

### Compatibility: sparse speed-ups at batch 1

The combined statement: at batch 1, unstructured sparsity gives speed with sparse kernels
([[han2016compression#C9]], [[elsen2020sparse#C4]]); at batch 64 vendor kernels lose it
([[han2016compression#C11]]). Conditional.

Assume:
- S1: the student runs one frame at a time, within 16.7 ms, on hardware not fixed here
- S2: the student is a small CNN on game frames, with whatever kernel sizes and FC layers it needs

| Claim | Assumptions |
|---|---|
| [[han2016compression#C9]] | [[han2016compression#A3]], [[han2016compression#A4]], [[han2016compression#A5]], [[han2016compression#A6]] |
| [[han2016compression#C11]] | [[han2016compression#A4]], [[han2016compression#A5]], [[han2016compression#A6]] |
| [[elsen2020sparse#C4]] | [[elsen2020sparse#A1]], [[elsen2020sparse#A2]], [[elsen2020sparse#A3]], [[elsen2020sparse#A4]], [[elsen2020sparse#A5]], [[elsen2020sparse#A7]] |

Union: S1, S2, [[han2016compression#A3]], [[han2016compression#A4]], [[han2016compression#A5]], [[han2016compression#A6]], [[elsen2020sparse#A1]], [[elsen2020sparse#A2]], [[elsen2020sparse#A3]], [[elsen2020sparse#A4]], [[elsen2020sparse#A5]], [[elsen2020sparse#A7]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[han2016compression#A4]] / [[elsen2020sparse#A1]] | unverified | one times FC layers only, the other 1x1 convolutions only; neither times the other's layers | paper: sparse kernels timed on whole networks with both layer kinds |
| [[elsen2020sparse#A1]] / S2 | unverified | a student's time may not be dominated by 1x1 convolutions | paper: sparse speed-ups for larger convolution kernels |
| [[han2016compression#A6]] / S1 | unverified | 2016 desktop, GPU and Tegra K1 hardware | experiment: time a sparse student per frame on the target hardware |
| [[elsen2020sparse#A5]] / S1 | unverified | one Snapdragon core; the target hardware is not fixed | experiment: as above |
| [[elsen2020sparse#A3]] / S2 | unverified | the sparse models train 4 times longer, or 650 epochs | paper: sparse training at a distillation budget |

### Structured pruning

| Claim | Says | Assumptions |
|---|---|---|
| [[li2017pruning#C4]] | ResNet-34 on ImageNet loses accuracy: A 15.5% fewer FLOPs, top-1 error 26.77% to 27.44%; B 24.2% fewer, 27.83%; C 7.5% fewer, 27.52% (parameters down 7.6%, 10.8%, 7.2%) | [[li2017pruning#A1]], [[li2017pruning#A2]], [[li2017pruning#A3]] |
| [[koutini2022patchout#C4]] | With Patchout, dropping patch overlap (S-N: 0.466, 184.2/s, 0.202 memory) or half the blocks (S-L: 0.459, 148.6/s, 0.311) still beats the CNN (0.438, 126.3/s, 0.213) on mAP and speed with similar memory | [[koutini2022patchout#A1]], [[koutini2022patchout#A2]], [[koutini2022patchout#A3]] |
| [[koutini2022patchout#C8]] | Removing overlap (S-N) is better than removing depth (S-L) for fine-tuning: faster, and higher on ESC-50, DCASE20 and FSD50K, though not on OpenMIC (0.840 vs 0.841) | [[koutini2022patchout#A1]], [[koutini2022patchout#A2]], [[koutini2022patchout#A3]], [[koutini2022patchout#A4]] |

The koutini2022patchout rows drop half the blocks of an audio spectrogram transformer; their speeds are training ones.

### What FLOPs say about time

- Time does not follow operations: on Pixel 1, 81% of the MACs took 129% of the time
  ([[yang2018netadapt#C8]]); a 4 times cut usually gives about 2.6 times on a Snapdragon 820 thread
  ([[zhang2018shufflenet#C12]]); FLOPs need not translate to speed ([[dehghani2022misnomer#C1]]).

### Compatibility: 8-bit quantisation of a per-game student

The combined statement: fine-tuned, an 8-bit CNN stays within 1.8 points ([[krishnamoorthi2018quantizing#C6]]),
runs 1.5 to 2.6 times faster on a phone core ([[krishnamoorthi2018quantizing#C13]]), and at equal
latency an integer MobileNet beats a float one ([[jacob2018quantization#C4]]). Conditional.

Assume:
- S1: the student runs one frame at a time, within 16.7 ms, on hardware not fixed here
- S2: the student is a small CNN on game frames, with whatever kernel sizes and FC layers it needs
- S3: the student is judged by its game score against the teacher's, not by top-1 accuracy
- S4: the student is trained by distillation from the teacher, not on labelled data
- S5: the student is quantised by fine-tuning a float checkpoint

| Claim | Assumptions |
|---|---|
| [[krishnamoorthi2018quantizing#C6]] | [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A2]], [[krishnamoorthi2018quantizing#A4]] |
| [[krishnamoorthi2018quantizing#C13]] | [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A3]] |
| [[jacob2018quantization#C4]] | [[jacob2018quantization#A1]], [[jacob2018quantization#A2]], [[jacob2018quantization#A3]], [[jacob2018quantization#A4]] |

Union: S1, S2, S3, S4, S5, [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A2]], [[krishnamoorthi2018quantizing#A3]], [[krishnamoorthi2018quantizing#A4]], [[jacob2018quantization#A1]], [[jacob2018quantization#A2]], [[jacob2018quantization#A3]], [[jacob2018quantization#A4]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[krishnamoorthi2018quantizing#A1]] / S3 | unverified | ImageNet top-1, not a game score; a small accuracy loss may cost more score | paper: a quantised policy network's game score |
| [[jacob2018quantization#A4]] / S2 | unverified | vision CNNs of MobileNet size and up; small models are said to suffer more ([[jacob2018quantization#C1]]) | paper: quantisation of CNNs well below a million parameters |
| [[krishnamoorthi2018quantizing#A3]] / S1 | unverified | one Pixel 2 core with 2018 integer kernels | experiment: time an 8-bit student per frame on the target hardware |
| [[jacob2018quantization#A1]] / S1 | unverified | Snapdragon CPU cores, not GPU or NPU; float speed sets the gain ([[jacob2018quantization#C5]]) | experiment: as above |
| [[krishnamoorthi2018quantizing#A4]] / [[jacob2018quantization#A3]] | unverified | fine-tuned within 1.8 points, but trained with simulated quantisation over a full schedule (start unstated), Inception v3 loses 3.0 ([[jacob2018quantization#C3]]); fine-tuning beats training from scratch ([[krishnamoorthi2018quantizing#C9]]) | assume: S5 |
| [[jacob2018quantization#A3]] / S5 | unverified | jacob trains quantised over a full schedule (about 10M steps) and doesn't say from what start; ours would fine-tune | paper: quantised from the start against fine-tuned, at small size |
| [[krishnamoorthi2018quantizing#A4]] / S4 | unverified | quantisation-aware training fine-tunes on labelled data; ours would use the teacher's targets | paper: quantisation-aware training with distillation targets |

## Conflicts

- [[li2017pruning#C5]]: the pruned architecture trained from scratch does worse than pruning and retraining;
  [[liu2019rethinking#C1]]: with the large model's budget (Scratch-B) it is above in all 7 L1-pruned models. The budget
  may explain it ([[liu2019rethinking#A2]]; li2017's isn't given); recorded `contradicts`. After structured pruning,
  training afresh roughly matches rewinding ([[renda2020rewinding#C11]]).
- [[gale2019sparsity#C11]]: unstructured masks retrained from scratch fall short of magnitude pruning at 50-98%;
  [[liu2019rethinking#C7]]: close up to 80% on CIFAR. Scale explains much: on ImageNet liu2019's are below in 3 of 4
  ([[liu2019rethinking#C8]]; [[gale2019sparsity#A2]]). A mask changing in sparse training beats pruning, 72.7 against
  69.26 at 96.5%, at 5 times the steps against pruning's 1.5 ([[evci2020rigging#C6]]).
- [[krishnamoorthi2018quantizing#C8]]: 4-bit activations lose more than 4-bit weights (not a fair comparison, says the
  author); [[jacob2018quantization#C11]]: on face attributes at 7-8 bits weights are the more sensitive. At 8 bits they
  agree, since the loss is from weights ([[krishnamoorthi2018quantizing#C4]]); at 4 bits it is open.
- [[krishnamoorthi2018quantizing#C6]]: fine-tuned 8-bit within 1.8 points (its Table 4 gives Inception v3 0.78 against
  0.78 float); [[jacob2018quantization#C3]], [[jacob2018quantization#C2]]: 3.0 and 2.1 points. The setting may explain
  it: a float checkpoint fine-tuned ([[krishnamoorthi2018quantizing#A4]]) beats training from scratch
  ([[krishnamoorthi2018quantizing#C9]]), which jacob's full schedule may be; it doesn't say
  ([[jacob2018quantization#A3]]).
- [[jacob2018quantization#C1]]: post-training quantisation drops small models significantly;
  [[krishnamoorthi2018quantizing#C3]]: MobileNets stay within 2.2 points. Granularity explains it:
  per-layer weights fail ([[krishnamoorthi2018quantizing#C2]]) because folded batch norm spreads
  kernel ranges ([[krishnamoorthi2018quantizing#C5]]); per-channel weights avoid that.
- [[li2017pruning#C6]]: the authors call time saved close to FLOPs saved; [[elsen2020sparse#C7]]:
  FLOPs fall much more. Setting: dense, batch 128, desktop GPU ([[li2017pruning#A4]],
  [[li2017pruning#A5]]) against sparse kernels, one image, phone ([[elsen2020sparse#A4]],
  [[elsen2020sparse#A5]]).

## Gaps

- paper: low-rank factorisation with accuracy and measured latency; the SVD query finds two remarks and one untimed CIFAR-10 result ([[raghu2017svcca#C14]]).
- paper: pruning or quantising a game-playing policy, judged by its score; no claim found
  (queries "compress policy network reinforcement learning prune quantize" and the five above).
- paper: compressing small CNNs on natural images; the smallest here are MobileNet 0.25 (0.46M,
  [[zhu2018prune#C5]]) and 95% sparse (0.25M non-zeros, [[zhu2018prune#C6]]), else MNIST LeNets
  ([[han2015connections#C1]]).
- paper: quantised and sparse latency on current desktop hardware; every time here is 2016-2019.
- paper: pruning and 8-bit quantisation together, with measured latency; Deep Compression's
  quantised model was not timed ([[han2016compression#C13]]).
- experiment: the per-frame latency of a compressed student on the hardware it would run on.

## What it means for us

Our direction is a per-game student acting on every frame at 60 Hz, distilled from a generalist teacher and judged by
its game score against the teacher's. Of these methods, 8-bit quantisation has the strongest support: on vision CNNs,
per channel or fine-tuned from a float checkpoint, it costs at most about two points (trained quantised over a full
schedule from an unstated start, Inception v3 lost 3-4), and cuts a full-size MobileNet's single-core time 1.5 to 2.6
times, still above a 16.7 ms frame (a 25% MobileNetV1 at 128 px takes 4.65 ms on one Pixel 1 core,
[[yang2018netadapt#C8]]). Pruning buys speed by removing whole filters or with sparse kernels; low-rank has one untimed
CIFAR-10 result. None of these results is on a policy or on a network as small as a student, so what each costs in our
student's score, and saves per frame, is unknown.

<!-- kb:written-against
dehghani2022misnomer status=read tldr=d630d144 related=242f8273 limitations=424f680a experiments=d789759b C1=2a61f1a9 C2=08358b3d C3=abb27176 C4=bddce9ae C5=93e3c4c4 C6=bb2814a6 C7=e10131cf C8=2e8204ed C9=4e0e55e7 C10=42c7f6fd C11=07284652 C12=7b795f5d C13=91fc3908 C14=d538c1ef C15=819b7efd C16=c757ac72 C17=95abd3b7 C18=07d84156 C19=4cbf17e0 C20=953aa951 C21=66f6124c A1=f2aff574 A2=9f3055b3 A3=5e953295 A4=4a250fad
elsen2020sparse status=read tldr=49e8fe98 related=70a47cb1 limitations=cfabc36e experiments=d789759b C1=394508c4 C2=2cf85529 C3=282b7755 C4=0e95b754 C5=a632579c C6=d02ea118 C7=8df77be2 C8=282654b3 C9=b6e34061 C10=770b8d92 C11=655196ed C12=d9b65576 C13=89ffa7f3 C14=6187a1bd C15=dce541cf C16=d52ada01 A1=21e8f2ee A2=387479f2 A3=a2e05e5d A4=255ae98d A5=1322de84 A6=353dd2d6 A7=3cc7806b
evci2020rigging status=read tldr=caf88d46 related=1fbf988d limitations=ef8fc152 experiments=d789759b C1=c908acc7 C2=73385893 C3=0e0369fa C4=6ebd51ed C5=a04f6f35 C6=b6f2c1de C7=12cddfd8 C8=462260b6 C9=15169999 C10=39b894ea C11=32b790c1 C12=e80b52b9 C13=e6ae1f39 C14=06366e54 C15=e07ee8f9 C16=37cb4cf2 A1=3eba0681 A2=71eb7961 A3=90170401 A4=d52d8f64
gale2019sparsity status=read tldr=eea22d31 related=f983e6f9 limitations=5b3f7b2f experiments=d789759b C1=7dcf88af C2=5a32c783 C3=60f4d4b6 C4=88ee4d47 C5=dab0e4e6 C6=1461a47e C7=cd396466 C8=7a8d057c C9=3239cd12 C10=42806c51 C11=407e2061 C12=73a12dc7 C13=6f8c50b0 C14=3232ff91 C15=68a7fe85 A1=c3b358f1 A2=4c967e5f A3=4398da8a A4=b7659c73
han2015connections status=read tldr=3c86fa89 related=da57801c limitations=2cc66cf9 experiments=d789759b C1=3246e999 C2=690b999b C3=bb6170bb C4=7c19c145 C5=e497cf9a C6=a8c0372e C7=91c3e1b1 C8=2cecce8c C9=8fc27ad8 C10=f554c302 C11=73d16768 C12=79ee6a55 A1=28e27bc0 A2=3a819139 A3=41684779 A4=044854c4
han2016compression status=read tldr=73329e57 related=d789759b limitations=e05c47ec experiments=d789759b C1=2c309f17 C2=49dbda0b C3=c4064870 C4=489c9027 C5=ae17983e C6=f69bea06 C7=20a69b30 C8=1b9a8102 C9=51468042 C10=4b86903b C11=ecdceafb C12=18305d3d C13=1a280ccc C14=a5b86807 A1=36a784c0 A2=26b9f1d8 A3=b49d11fa A4=c87f127a A5=a41b8e75 A6=1d48dc0c
ignatov2019benchmark status=read tldr=3d72d373 related=aa122ce9 limitations=54d54fbf experiments=d789759b C1=2f40d4d2 C2=ab7c54cc C3=49c39f1c C4=d90264df C5=6b5e9e43 C6=52606c26 C7=b8d18f48 C8=54b94c8c C9=d641d890 C10=ca42c71b C11=a53aa2df C12=7768c702 C13=4a282f12 C14=8d601eee C15=c9ea2e82 C16=e3bb11eb C17=9c3dd7ff A1=cd16fb74 A2=e3b881bd A3=7d5f16b6 A4=38182cc3 A5=5dea9d7f
jacob2018quantization status=read tldr=789e940f related=59106428 limitations=2d4500c6 experiments=d789759b C1=fbe06c5b C2=d4ba6bab C3=68a21972 C4=0db7e65d C5=148b902c C6=acc01fa4 C7=34a9e0f5 C8=2f1e5096 C9=f60c8416 C10=21d72051 C11=e1a18c86 C12=efd2d056 A1=5703d17d A2=e8d6eb05 A3=c191cc4f A4=a9d74ab3
koutini2022patchout status=read tldr=651ab6df related=0fcc196f limitations=9be2c7b3 experiments=d789759b C1=3b66cb39 C2=1c30aeed C3=3ce77513 C4=61c5d90b C5=efff44aa C6=29979039 C7=27a26acb C8=473b5d42 A1=bc04f10a A2=b37b09d7 A3=247bad5e A4=7022cca7
krishnamoorthi2018quantizing status=read tldr=3d9ad02f related=11e148fc limitations=0aa3bf6e experiments=d789759b C1=5f7eb82d C2=fe8e53ee C3=428802de C4=f09c1f38 C5=ef157654 C6=7b3693c9 C7=c34f1033 C8=1fa3902b C9=4c367793 C10=f87668bd C11=74f603f0 C12=cb7c2486 C13=57748df6 C14=e1d356c8 A1=e3361e58 A2=b7cb9dbe A3=cbbf7220 A4=13818caf
li2017pruning status=read tldr=c40258f4 related=4ceec870 limitations=193f0e6d experiments=d789759b C1=6846cf15 C2=d85211cc C3=b919a66e C4=6da30cbe C5=1c920492 C6=5a32134f C7=7050e9fc C8=55dcfbf2 C9=33f1639b C10=ca3d71ad C11=528addf8 C12=f4ed4d5b C13=1c82fc36 A1=3e11ddbe A2=a097ee6c A3=8fab261f A4=df04d0ca A5=bf837507
liu2019rethinking status=read tldr=3025c168 related=10a97ec8 limitations=a850a99f experiments=d789759b C1=51e5da31 C2=93075fdd C3=d924af78 C4=f5a5c849 C5=f9243cd3 C6=c6f3c4a4 C7=3be5154b C8=72a587bb C9=ac2ee24d C10=5cf1324b C11=7ca3303f C12=ced15ec1 C13=fc9c0dd0 C14=811f61db C15=03583fd4 C16=39665bc8 C17=3ed2d2f6 C18=3d04f3b3 C19=a7588635 A1=250f51f4 A2=f915cabc A3=5d3a6a43 A4=c5b177af A5=c18f05c3
raghu2017svcca status=read tldr=7b423dd9 related=c9500dff limitations=3b6f5f8f experiments=d789759b C1=a95b8c0e C2=1d326d6d C3=cee7b74f C4=de740ae6 C5=482204cc C6=9aa84fd3 C7=6c44576a C8=dc240935 C9=69a8c800 C10=2e94ce2d C11=4ba98e55 C12=d3cc540e C13=edb348c5 C14=ad884306 C15=7304426f A1=661e9d91 A2=ca7d7883 A3=44ab85bf A4=07bb2334 A5=09f7b59b A6=a55695b9
renda2020rewinding status=read tldr=a07029a9 related=3ba36641 limitations=52bf20a1 experiments=d789759b C1=be850bd1 C2=7fbca078 C3=1e2e3e20 C4=7429813f C5=e6a36092 C6=c2744bb3 C7=06a86f09 C8=045be454 C9=bb0375bb C10=68f94b0f C11=a10aaeff C12=aff6bd91 C13=87c78a90 A1=81542dbd A2=28486ce1 A3=41de7de4 A4=f6b142b6 A5=b93c3dbc
yang2018netadapt status=read tldr=12b580a5 related=78be5f89 limitations=763f252c experiments=d789759b C1=4b6a2644 C2=ea79038e C3=c1d96842 C4=b1db615b C5=f06263e4 C6=ae77a09f C7=d4b5dfe5 C8=6963eb6f C9=6c9fa5c9 C10=a38bf24e C11=27c787e7 C12=97ac04ad C13=1dd101f8 C14=a0fcbf37 A1=0072c348 A2=4f6af310 A3=f29ecc7a A4=10eef96c A5=68eca123
zhang2018shufflenet status=read tldr=ae7daea9 related=edec79db limitations=d3bfd546 experiments=d789759b C1=5bc1ccbc C2=1b10f977 C3=cad28e0a C4=f0d231c3 C5=2ef919dd C6=4512cb93 C7=a382fd5c C8=fbca8439 C9=ea12e5c9 C10=46943811 C11=eb75e7d6 C12=53328847 C13=d8770a1b A1=8cfd6ad5 A2=5cd3cc06 A3=88b3772a A4=6c774be8 A5=e4c29ef8
zhu2018prune status=read tldr=6eae0689 related=07d23756 limitations=7d309521 experiments=d789759b C1=fafa6e9e C2=5600069a C3=4dfadd7c C4=4ab5f46e C5=29636553 C6=712af60f C7=f045b4be C8=9d6510fa C9=13f72cba C10=22c61cd2 C11=6210f44d C12=586456f5 C13=0296bbc5 C14=5707d2ae A1=87083e47 A2=91b7308f A3=c445d60b A4=6b170ee9
query "pruning accuracy sparsity parameters": elsen2020sparse evci2020rigging frankle2019lottery gale2019sparsity han2015connections han2016compression li2017pruning liu2019rethinking renda2020rewinding zhu2018prune
query "quantization 8-bit accuracy latency": han2016compression ignatov2019benchmark jacob2018quantization krishnamoorthi2018quantizing staniszewski2026transform zeghidour2022soundstream
query "structured pruning filter latency speedup": evci2020rigging frankle2019lottery guenter2012foveated hejna2020morphological koutini2022patchout li2017pruning liu2019rethinking renda2020rewinding simonyan2015very yang2018netadapt zhang2018shufflenet
query "sparse model latency speedup on-device": almeida2026jev baade2022maeast cai2019proxylessnas elsen2020sparse guenter2012foveated han2016compression he2021masked hejna2020morphological koutini2022patchout lee2019gpus li2018hyperband ma2018shufflenet simonyan2015very tan2019mnasnet yang2021transfer zhang2018shufflenet zhou2025dinowm zhu2018prune
query "SVD low-rank decomposition weight matrix": colombo2026decodable dehghani2022misnomer gale2019sparsity gu2022efficiently gupta2022metamorph halko2011structure jiang2026olaf raghu2017svcca sloan2002radiance
-->

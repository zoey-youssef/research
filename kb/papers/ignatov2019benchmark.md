---
id: ignatov2019benchmark
title: "AI Benchmark: All About Deep Learning on Smartphones in 2019"
authors: [Andrey Ignatov, Radu Timofte, Andrei Kulik, Seungsoo Yang, Ke Wang, Felix Baum, Max Wu, Lirong Xu, Luc Van Gool]
year: 2019
venue: arXiv preprint
url: https://arxiv.org/abs/1910.06663
arxiv: 1910.06663
doi:
pdf_sha256: 969c9ffb772df639bae64afce2c66636a0bd17b6512526ed56a9e79c45d5fe3d
tags: [benchmark, on-device, mobile-hardware, neural-processing-unit, digital-signal-processor, mobile-gpu, latency, quantization, nnapi, tensorflow-lite]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-05
---

# AI Benchmark: All About Deep Learning on Smartphones in 2019

<!-- Copy read: arXiv v1 (19 pages: main text pp. 1-16, references to p. 19; no appendix). The
PDF names no venue. Licence: arXiv's non-exclusive distribution licence (abstract page); the note
paraphrases and copies no figures. Authors are from ETH Zurich, Google, Samsung, Huawei,
Qualcomm, MediaTek and Unisoc (p. 1). -->

## TL;DR

Describes the Android AI Benchmark 3.0 app and 2019 phone accelerators, with per-SoC ms for six
float and five int8 CNNs on NPUs, DSPs and GPUs. Best float: Kirin 990 NPU (MobileNet-V2 6 ms);
best int8: Snapdragon 855+ DSP; the authors report >7.5x float and 3.5x int8 gains in a year.

## Problem

Mobile AI accelerators and the Android inference stack changed quickly; the paper surveys the
chips and software and compares measured inference speed across chipsets, with desktop CPUs and
GPUs for reference (Sec. 1, p. 2).

## Method

- Four SoC generations: no NNAPI acceleration (Hexagon 682 and older); NNAPI chips accelerating
  perhaps only float or only int8; chips from late 2018 accelerating all model types; and Kirin
  990, Kirin 810 and Unisoc T710 (Sec. 2, p. 3).
- On Qualcomm NNAPI chips float runs on the Adreno GPU and int8 on the Hexagon DSP
  (Sec. 2.3, p. 5).
- App version 3.0.2: 11 test sections, 21 tests, on TensorFlow Lite with NNAPI or CPU
  (Sec. 4.1, p. 9, p. 10, Table 1). Models (input, parameters): MobileNet-V2 (224², 3.5M),
  Inception-V3 (346², 27.1M), Inception-ResNet-V1 (512², 22.8M), LSTM (84², 3.4M), SRCNN (384²,
  69K), VGG-19/VDSR (256², 665K), SRGAN (512², 1.5M), U-Net (128², 6.6M), ICNet (768×1152,
  6.7M, two in parallel), DPED-ResNet (128×192, 400K), and an SRCNN memory test (200² to 2000²).
- Timing: images are processed within a per-test time limit (20-40 s); with more than two
  images the first two are dropped and the rest averaged, otherwise the last time is used.
  Initialisation time is estimated separately (Sec. 4.1, p. 10).
- Accuracy: L1 loss between target and actual outputs for NNAPI float and int8 runs in sections
  1, 2, 3, 5, 6 (Sec. 4.1, p. 10).
- Score weights: float16 48%, int8 24%, CPU float 12%, CPU int8 6%, float32 4%, parallel 3%,
  initialisation float 2% and int8 1%; geometric mean per category; L1 error penalises runtime
  (exponent 1.5); the memory test multiplies the final score; normalised to the best of
  Snapdragon 855, Kirin 980, Exynos 9820 and Helio P90 (Sec. 4.2, p. 11).
- PRO mode reports single-image and throughput times, standard deviation, L1 error and
  initialisation time; it has an optional sustained-performance mode (Sec. 4.3, p. 11).
- Results come from over 20,000 devices tested in the wild, including prototypes
  (Sec. 5, p. 12).

## Assumptions

- A1: Times are for the paper's TensorFlow Lite models run through the AI Benchmark 3.0 app on
  Android, with each vendor's NNAPI driver or delegate of 2019 (Sec. 4, p. 9, Sec. 4.1, p. 10)
- A2: Each phone time is an average over a 20-40 s window after dropping two warm-up images, not
  a sustained or thermally controlled measurement (reader's inference, Sec. 4.1, p. 10)
- A3: Times collected from uncontrolled user and prototype devices represent the SoC; the paper
  does not say how devices are combined into one per-SoC row (reader's inference, Sec. 5, p. 12)
- A4: Float tables are fp16 on phones; Intel and Nvidia numbers use standard TensorFlow with
  FP32 and batching (Fig. 1, p. 2, Table 2, p. 12)
- A5: The workload is the app's mostly convolutional vision models at their fixed input sizes
  (Table 1, p. 10)

## Claims

- C1: Float fp16 ms (MobileNet-V2 / Inception-V3 / Inc-ResNet-V1 / SRCNN / VGG-19 / DPED; score)
  on NPUs: Kirin 990 6/18/37/36/42/19 (100%); Kirin 810 10/34/82/72/122/42 (47%); Unisoc T710
  13/35/80/76/135/43 (43%); Kirin 980 25/58/117/100/163/71 (28%); Helio P90 APU 2.0
  8.3/101/263/75/309/66 (26%); Kirin 970 43/69/1514/141/235/83 (14%) [A1, A2, A3, A4, A5]
  (Table 2, p. 12)
- C2: Float fp16 ms on flagship GPUs (same order): Snapdragon 855+ (Adreno 640)
  15/56/142/66/182/67 (32%); 855 24/70/170/87/211/82 (25%); 845 27/80/205/98/263/94 (21%);
  Exynos 9825 17/65/151/124/158/67 (28%) and 9820 19/69/162/137/170/74 (26%), both Mali-G76 with
  Samsung OpenCL. Snapdragon 835 with no accelerator: 181/786/1515/1722/3754/1317
  (1%) [A1, A2, A3, A4, A5] (Table 2, p. 12)
- C3: Int8 ms (MobileNet-V2 / Inception-V3 / Inc-ResNet-V1 / SRCNN / VGG-19; score) on DSPs:
  Snapdragon 855+ 4.9/16/40/24/45 (100%); 855 8.2/18/46/30/48 (80%); 675 10/34/73/53/103 (47%);
  730 13/47/90/69/111 (38%); 670 12/48/97/153/116 (32%); 665 13/52/118/94/192 (29%); 845
  11/45/91/71/608 (28%); 710 12/48/95/70/607 (27%) [A1, A2, A3, A5] (Table 3, p. 13)
- C4: Int8 ms on NPUs and APUs (same order): Unisoc T710 5/17/38/20/53 (99%); Kirin 990
  6.5/20/37/38/39 (86%); Helio P90 4/23/38/22/147 (78%); Helio G90T 15/64/139/107/308 (23%);
  Kirin 810 25/98/160/116/172 (21%); Helio P70 26/89/181/163/474 and P60 27/89/181/164/475
  (15%). Snapdragon 835 without acceleration: 136/384/801/563/1525
  (3%) [A1, A2, A3, A5] (Table 3, p. 13)
- C5: Per the text, the best float speed rose more than 7.5x since September 2018 (Kirin 970's
  14% to 100%), and the Discussion gives more than 7.5x float and 3.5x int8 over the second
  NPU generation [A1, A5] (Sec. 5.1, p. 13, Sec. 6, p. 15)
- C6: Third-generation accelerators (Snapdragon 855, Kirin 980, Helio P90, Exynos 9820) perform
  roughly alike on float; the 855+'s overclocked Adreno 640 is about 10-15% ahead of the rest;
  matching 4th-generation NPUs would need GPU inference 2-3x
  faster [A1, A4, A5] (Sec. 5.1, p. 13)
- C7: Arm NN's default OpenCL drivers give atypically slow Mali inference; vendor drivers can be
  up to 10x faster on many architectures: the Exynos 9820's overall float score rose from 6% to
  26% with Samsung's OpenCL [A1, A5] (Sec. 5.1, p. 15, Table 2, p. 12)
- C8: Snapdragon 855+ and Unisoc T710 are nearly identical in all int8 tests and, as the text
  has it, 15-20% faster than Kirin 990, Helio P90 and Snapdragon 855
  [A1, A2, A3, A5] (Sec. 5.2, p. 15)
- C9: Mobile GPUs often accelerate int8 poorly: the best, Exynos 9825 with Samsung OpenCL, is
  about level overall with the Snapdragon 710's Hexagon 685 DSP (both 27%) with model-dependent
  results; mid-range Mali-G72 MP3 Exynos chips did not outperform the Snapdragon 835 CPU
  overall [A1, A5] (Sec. 5.2, p. 15, Table 3, p. 13)
- C10: Per the Discussion, all flagship SoCs of the preceding 12 months perform equivalently to
  or better than entry-level CUDA desktop GPUs and high-end CPUs [A1, A4, A5] (Sec. 6, p. 15)
- C11: Int8 models are about 4x smaller in size and RAM than 16-bit float (as written) and can
  run 2-3x faster, at an accuracy cost ranging from small to near-total depending on the task
  [] (Sec. 3.4.2, p. 8)
- C12: Float and int8 times from different devices should not be compared unless accuracy
  results accompany them [] (Sec. 3.4.3, p. 9)
- C13: Operators a TFLite delegate does not support fall back to the CPU, and passing results
  back may significantly raise inference time [] (Sec. 3.2, p. 7)
- C14: In TFLite 1.14 the NNAPI path was broken (large errors, random outputs on the first two
  inferences) [] (Sec. 3, p. 7)
- C15: The TFLite GPU delegate compiles shaders at load, which can take from milliseconds to
  seconds [] (Sec. 3.3, p. 8)
- C16: GPU inference usually draws 2-4x less power than the same on the CPU (stated, no
  measurement reported) [] (Sec. 5.1, p. 13)
- C17: Per the results text, Snapdragon 855, Kirin 980, Helio P90 and Exynos 9820 approached
  several octa-core Intel CPUs (e.g. i7-7700K, i7-4790K) and entry-level Nvidia GPUs on float;
  Kirin 990 (100%) comes close to a GTX 950 (115%) and significantly outperforms an i7-9700K
  (55%) [A1, A4, A5] (Sec. 5.1, p. 13, Table 2, p. 12)

## Implementation notes

- No per-model FLOPs, activation counts, standard deviations or sample counts are given, and
  Tables 2-3 hold one number per SoC and model (source: Table 1, p. 10, Table 2, p. 12,
  Table 3, p. 13)
- Table 4 (p. 14) gives per-phone times, L1 errors and AI-Score for many phones; its columns are
  coded by test section and mode. Not transcribed here; read the page render before quoting
  (source: Table 4, p. 14)
- Live rankings at ai-benchmark.com change over time; the numbers above are the paper's snapshot
  (source: Abstract, p. 1)
- Other vendor figures quoted, not measured by the app: Exynos 9820 NPU 2.1 / 6.9 TOPS (0% / 75%
  zero weights, 5×5 kernels), 1024 MACs; Helio P90 APU 1.1 TMAC/s; T710 NPU 3.2 TOPS int8 and
  0.5 TFLOPS fp16 (source: Sec. 2.1, p. 4, Sec. 2.4, p. 5, Sec. 2.5, p. 6)

## Limitations / open questions

- The Exynos 9820 NPU and Pixel Visual Core are not measured through NNAPI: the former's drivers
  were due with Android Q, the latter has none (Sec. 2.1, p. 4, Sec. 2.6, p. 6)
- Internal inconsistency (reader's check): 14% to 100% is 7.1x, not "more than 7.5x" (Table 2,
  p. 12, Sec. 5.1, p. 13)
- Internal inconsistency: desktop batch size is 20 in Fig. 1's caption and 10 in Table 2's
  (Fig. 1, p. 2, Table 2, p. 12)
- Internal inconsistency (reader's check on C10): Snapdragon 855 (25%), Helio P90 (26%) and
  Kirin 980 (28%) score below the i7-4790K (30%), i7-7700K (34%) and GT 1030 (53%), though above
  the GT 740 (14%) and GT 710 (10%) (Table 2, p. 12, Sec. 6, p. 15)
- Reader's check on C6: the 855+ score (32%) is 14-28% above the 28%, 26% and 25% of the third
  generation (Table 2, p. 12)
- Reader's check on C8: by score, 855+ over Kirin 990 / P90 / 855 is 16% / 28% / 25%, and single
  models differ more (VGG-19: P90 147 ms against 45) (Table 3, p. 13)
- Reader's check on C9: Exynos 9609 beats the Snapdragon 835 CPU on MobileNet-V2 (50 against
  136 ms) and loses on SRCNN and VGG-19 (Table 3, p. 13)
- The intro says more than 200 devices and 100 SoCs are shown; Sec. 5 says over 20,000 devices
  tested (p. 2, p. 12)
- The p. 8 market-share figures (30 SoCs 51%, about 23% of SoCs with a GPU 2x the CPU) match
  wu2019edge's C1 and C4, but the paper cites no source for them (reader's observation)
- Open question: the authors include chip vendors' employees; how vendor-specific app paths
  affect rankings is not discussed (reader's observation) (p. 1)
- Open question: power and sustained throughput are not measured.

## Related

- uses [[sandler2018mobilenetv2]]: MobileNetV2 is test section 1.
- uses [[ronneberger2015unet]]: U-Net is the bokeh test.
- related [[lee2019gpus]]: describes the TFLite GPU delegate the paper summarises.
- related [[jacob2018quantization]]: cited for int8 quantisation.
- related [[wu2019edge]]: reported few NPUs in 2018 and timed none; this paper times NPUs.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

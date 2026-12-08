---
id: efficient-architectures
title: Which efficient vision and sequence architectures reach a given accuracy at 60 Hz-class latency, on which hardware?
areas: [distillation-compression, representation-learning, memory, rl-algorithms]
queries: [latency on mobile phone imagenet top-1 accuracy, flops do not predict latency, npu dsp mobile gpu latency benchmark, gpu inference latency throughput imagenet accuracy, recurrent sequence model linear attention state space efficient inference, impala resnet encoder atari agent network size, efficient architecture accuracy latency tradeoff, mamba throughput inference faster than transformer]
updated: 2026-12-08
---

# Which efficient vision and sequence architectures reach a given accuracy at 60 Hz-class latency, on which hardware?

## Question

Which vision and sequence models reach a given accuracy within a 60 Hz frame (16.7 ms, shared with
the frame's other work), on which hardware? Ours: a per-game student acting every frame at batch 1 on
a desktop GPU, an Apple-silicon Mac or a phone. Accuracy is ImageNet top-1 unless stated; ours is the game score.

## Short answer

- **The device sets what fits.** On one large Pixel 1-3 core, 72-75% top-1 models take 39-86 ms in float
  (TFLite, one thread, batch 1, 224 px) ([[howard2019mobilenetv3#C1]]). On phone accelerators: MobileOne 71.4-79.4% in 0.79-1.86 ms on an iPhone 12
  (Core ML fp16, minimum, batch 1, 224 px) ([[vasu2023mobileone#C5]]); MobileNetV4 73.8% and 79.9% in 0.6 and 1.1 ms
  on an iPhone 13 (Core ML fp16, single image, batch unstated, 224 and 256 px) ([[qin2024mobilenetv4#C1]]); 2020-21 Android
  NPUs 2.2-4 ms in INT8, 90th percentile, mostly vendor runtimes, input size not stated ([[reddi2022mlperf#C4]], [[reddi2022mlperf#C10]], [[reddi2022mlperf#C12]]).
  On an RTX 2080Ti MobileOne takes 0.56-0.95 ms (TensorRT fp16, median, batch 1, 224 px) ([[vasu2023mobileone#C6]]).
  Precision counts on some NPUs: on a Redmi K70 Pro's NPU (runtime and batch not stated), matrix products at LLM shapes took 0.9-4.1 ms in int8 and 252-3112 ms in fp16 ([[xu2025npus#C4]]).
- **FLOPs and parameters don't rank speed.** FLOPs correlate moderately and parameters weakly with iPhone 12
  latency, hardly at all on a desktop CPU ([[vasu2023mobileone#C1]], [[ma2018shufflenet#C1]], [[dehghani2022misnomer#C1]]);
  a fitted roofline ranks MobileNet latencies better than MACs ([[qin2024mobilenetv4#C8]]); HardSwish took 13× GeLU's
  time on an iPhone 12 (Core ML, precision unstated, batch 1, 224 px) ([[li2022efficientformer#C11]]); a model searched for one platform is slower on
  another ([[cai2019proxylessnas#C9]], [[wu2019fbnet#C11]]), so speed has to be measured on the target.
- **CNN or transformer depends on device and family:** in one paper's iPhone 12 Neural Engine timings (Core ML, precision unstated, mean, batch 1, 224 px), generic transformer, pooling and MLP models take 6.1-24.4 ms, DeiT-Tiny 3.4× EfficientNet-B0's time at similar accuracy, while EfficientFormer-L1, built for that toolchain, reaches 79.2% at 1.6 ms ([[li2022efficientformer#C4]], [[li2022efficientformer#C21]], [[li2022efficientformer#C1]]); MobileOne's paper, timing an fp16 minimum on the same phone, also has its transformers over 4 ms ([[vasu2023mobileone#C9]]).
  Across seven phone targets (Pixel 4 to Pixel 8, iPhone 13, Galaxy S23) only MobileNetV4's CNNs are mostly Pareto-optimal ([[qin2024mobilenetv4#C5]]). On a
  V100 Swin dominates accuracy for time ([[dehghani2022misnomer#C9]]), ConvNeXt matches or beats its
  throughput ([[liu2022convnet#C8]]); token merging nears 2× V100 throughput at large batch ([[bolya2023merging#C3]]).
- **Sequence models: per-step cost, not milliseconds.** Mamba, S4 and an LSTM take constant time per step
  ([[gu2024mamba#C1]], [[gu2022efficiently#C13]], [[hochreiter1997long#C3]]); self-attention costs the length
  squared ([[vaswani2017attention#C5]]) but beats recurrence below the width ([[vaswani2017attention#C6]]).
  The one phone timing is a 125M language model's 15.6 ms execution (iPhone 13, ExecuTorch MPS fp16, batch and sequence length unstated) ([[liu2024mobilellm#C14]]); none is a game policy.

## Evidence

### Phone CPUs, batch 1

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[howard2019mobilenetv3#C1]] | Float, top-1 / MAdds (M) / params / ms on Pixel 1, 2, 3: V3-Large 1.0 75.2 / 219 / 5.4M / 51, 61, 44; V3-Large 0.75 73.3 / 155 / 4.0M / 39, 46, 40; MnasNet-A1 75.2 / 315 / 3.9M / 71, 86, 61; Proxyless 74.6 / 320 / 4.0M / 72, 84, 60; V2 1.0 72.0 / 300 / 3.4M / 64, 76, 56 | [[howard2019mobilenetv3#A1]], [[howard2019mobilenetv3#A3]], [[howard2019mobilenetv3#A4]] | read | - |
| [[howard2019mobilenetv3#C2]] | Float, same columns: V3-Small 1.0 67.4 / 56 / 2.5M / 15.8, 19.4, 14.4; V3-Small 0.75 65.4 / 44 / 2.0M / 12.8, 15.6, 11.7; Mnas-small 64.9 / 65.1 / 1.9M / 20.3, 24.2, 17.2; V2 0.35 60.8 / 59.2 / 1.6M / 16.6, 19.6, 13.9 | [[howard2019mobilenetv3#A1]], [[howard2019mobilenetv3#A3]], [[howard2019mobilenetv3#A4]] | read | - |
| [[howard2019mobilenetv3#C4]] | Quantized, top-1 / ms on Pixel 1, 2, 3: V3-Large 73.8 / 44, 42.5, 31.7; V2 1.0 70.9 / 52, 48.3, 37.0; V3-Small 64.9 / 15.5, 14.9, 10.7; V2 0.35 57.2 / 16.7, 15.6, 11.9 | [[howard2019mobilenetv3#A2]], [[howard2019mobilenetv3#A3]] | read | - |
| [[sandler2018mobilenetv2#C7]] | ImageNet top-1 / parameters / mult-adds / latency: MobileNetV1 70.6 / 4.2M / 575M / 113 ms; NASNet-A 74.0 / 5.3M / 564M / 183 ms; MobileNetV2 72.0 / 3.4M / 300M / 75 ms; MobileNetV2 (1.4) 74.7 / 6.9M / 585M / 143 ms | [[sandler2018mobilenetv2#A4]], [[sandler2018mobilenetv2#A5]] | read | - |
| [[tan2019mnasnet#C2]] | ImageNet top-1 / parameters / mult-adds / latency: MnasNet-A1 75.2% / 3.9M / 312M / 78 ms; A2 75.6% / 4.8M / 340M / 84 ms; A3 76.7% / 5.2M / 403M / 103 ms; all three from one search with T = 75 ms | [[tan2019mnasnet#A1]], [[tan2019mnasnet#A2]], [[tan2019mnasnet#A3]], [[tan2019mnasnet#A5]] | read | - |
| [[cai2019proxylessnas#C4]] | at 78 ms on the Pixel 1, Proxyless-R (mobile) reaches 74.6% top-1, 2.6 points above MobileNetV2 (72.0% at 75 ms) | [[cai2019proxylessnas#A1]], [[cai2019proxylessnas#A2]], [[cai2019proxylessnas#A3]] | read | - |
| [[wu2019fbnet#C4]] | Same phone and engine, ms / top-1 / FLOPs for the baselines: MobileNetV2 1.0, 1.3, 1.4: 21.7 / 72.0 / 300M, 33.8 / 74.4 / 509M, 37.4 / 74.7 / 585M; ShuffleNetV2 1.5, 2.0: 22.0 / 72.6 / 299M, 33.3 / 74.9 / 591M; MnasNet 23.7 / 74.0 / 317M; CondenseNet (G=C=8, 4), on a faster engine: 28.4 / 71.0 / 274M, 28.7 / 73.8 / 529M | [[wu2019fbnet#A2]], [[wu2019fbnet#A3]] | read | - |
| [[wu2019fbnet#C9]] | The smallest FBNet (96 input, 0.35 width) runs in 2.9 ms (345 frames/s) at batch size 1 on the S8, with 50.2% top-1 | [[wu2019fbnet#A2]], [[wu2019fbnet#A3]] | read | - |
| [[jacob2018quantization#C4]] | Integer MobileNets reach higher ImageNet accuracy than float ones at equal latency; on Snapdragon 835 LITTLE cores at the 33 ms real-time budget the gap is about 10% | [[jacob2018quantization#A1]], [[jacob2018quantization#A2]], [[jacob2018quantization#A3]], [[jacob2018quantization#A4]] | read | - |

### Phone accelerators, and batch 1 on the desktop

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[vasu2023mobileone#C5]] | ImageNet top-1 / parameters / FLOPs / iPhone 12 ms: S0 71.4 / 2.1M / 275M / 0.79; S1 75.9 / 4.8M / 825M / 0.89; S2 77.4 / 7.8M / 1299M / 1.18; S3 78.1 / 10.1M / 1896M / 1.53; S4 79.4 / 14.8M / 2978M / 1.86 | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A7]] | read | - |
| [[vasu2023mobileone#C6]] | Same table, ms on iPhone 12 / Xeon CPU / 2080Ti, S0 to S4: 0.79 / 10.55 / 0.56, 0.89 / 13.04 / 0.66, 1.18 / 14.87 / 0.72, 1.53 / 16.47 / 0.76, 1.86 / 26.60 / 0.95 | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A8]], [[vasu2023mobileone#A9]] | read | - |
| [[vasu2023mobileone#C9]] | Transformer variants all take over 4 ms on the phone; S4 matches MobileFormer's 79.3% (79.4%, 1.86 vs 70.76 ms, about 38× faster) | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]] | read | - |
| [[vasu2023mobileone#C19]] | Pixel 6 TPU (int8) vs iPhone 12 (fp16) ms: S0 0.59 / 0.79, S1 0.79 / 0.89, S2 1.07 / 1.18, S3 1.28 / 1.53, S4 2.17 / 1.86; MobileNetV2-1.0 0.77 / 0.98, EfficientNet-B0 2.49 / 1.72 | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A5]] | read | - |
| [[li2022efficientformer#C1]] | EfficientFormer on ImageNet-1K (224×224; iPhone 12 Neural Engine, Core ML, precision not stated, batch 1): L1 79.2% top-1 (80.2% at 1000 epochs) at 1.6 ms, L3 82.4% at 3.0 ms, L7 83.3% at 7.0 ms | [[li2022efficientformer#A1]], [[li2022efficientformer#A3]], [[li2022efficientformer#A4]] | read | - |
| [[li2022efficientformer#C3]] | CNN baselines, top-1 and ms on iPhone 12 NPU / CPU (Core ML, precision not stated, batch 1, 224×224) / A100 (TensorRT, precision not stated, batch 64): MobileNetV2×1.0 71.8%, 1.3 / 8.0 / 5.0; MobileNetV2×1.4 74.7%, 1.6 / 10.7 / 7.3; ResNet50 78.5%, 3.0 / 29.4 / 9.0; EfficientNet-B0 77.1%, 2.7 / 14.5 / 10.0; B3 81.6%, 6.6 / 52.6 / 35.0; B5 83.6%, 23.0 / 258.8 / 141.0 | [[li2022efficientformer#A1]], [[li2022efficientformer#A3]], [[li2022efficientformer#A5]], [[li2022efficientformer#A6]] | read | - |
| [[li2022efficientformer#C5]] | Hybrid baselines, top-1 and iPhone 12 NPU / CPU ms (Core ML, precision not stated, batch 1, 224×224): ConvMixer-768 80.2%, 11.6 / 29.3; LeViT-256 81.6%, 11.9 (with GeLU in place of HardSwish) / 13.5; MobileViT-XS 74.8%, 7.2 / 26.5; MobileFormer-508M 79.3%, 13.2 / 22.2; the latency benchmark's error is under ±0.1 ms | [[li2022efficientformer#A1]], [[li2022efficientformer#A2]], [[li2022efficientformer#A3]], [[li2022efficientformer#A6]] | read | - |
| [[qin2024mobilenetv4#C1]] | MNv4 ImageNet top-1 and latency (ms; Pixel 6 CPU / Pixel 8 EdgeTPU / iPhone 13 Core ML / Pixel 4 Hexagon / Pixel 7 GPU / S23 CPU / S23 GPU; TFLite int8 on CPU, EdgeTPU, DSP, fp16 on GPUs, Core ML fp16; batch not stated): Conv-S (224) 73.8%, 2.4/0.7/0.6/2.4/8.4/1.8/2.0; Conv-M (256) 79.9%, 11.4/1.1/1.1/7.3/18.1/8.6/4.1; Hybrid-M (256) 80.7%, 14.3/1.5/-/F/17.9/10.8/5.9; Conv-L (384) 82.9%, 59.9/2.4/3.0/20.8/37.6/43.0/13.2; Hybrid-L (384) 83.4%, 87.6/3.8/-/F/61.3/61.8/18.1 | [[qin2024mobilenetv4#A1]], [[qin2024mobilenetv4#A2]], [[qin2024mobilenetv4#A3]], [[qin2024mobilenetv4#A8]] | read | - |
| [[qin2024mobilenetv4#C5]] | The MNv4 convolutional models are mostly Pareto-optimal on phone CPUs, GPUs, DSP, Apple Neural Engine and EdgeTPU, which no other tested model family is; MobileNetV3 does well on CPUs but not EdgeTPU, DSP or GPU, FastViT on the Neural Engine but not CPU or GPU, EfficientViT on GPU but not the Neural Engine (devices and runtimes as in C1, batch not stated, each model at its own input size); coverage is incomplete: EfficientViT has no Pixel 6 CPU, EdgeTPU, DSP or Pixel 7 GPU numbers, hybrid models and ConvNeXt-S none on the DSP, MNv4-Hybrid, ConvNeXt-S, FastViT-SA36 and MultiHardware none on Core ML, MultiHardware none on the S23 CPU, NextViT-B none at all | [[qin2024mobilenetv4#A1]], [[qin2024mobilenetv4#A2]], [[qin2024mobilenetv4#A3]], [[qin2024mobilenetv4#A4]], [[qin2024mobilenetv4#A5]], [[qin2024mobilenetv4#A8]] | read | - |
| [[qin2024mobilenetv4#C7]] | Hybrid models (MNv4-Hybrid, FastViT) and ConvNeXt fail on the Pixel 4 Hexagon DSP (TFLite int8); MNv4-Hybrid has no Core ML result because Mobile MQA lacked a PyTorch implementation | [[qin2024mobilenetv4#A1]], [[qin2024mobilenetv4#A2]] | read | - |
| [[xu2025npus#C4]] | MatMul on the Redmi K70 Pro, ms for NPU int8 / CPU int8 / GPU fp16 / NPU fp16 (runtime and batch not stated), by A × B shape: 64×2048 × 2048×2048: 0.9 / 4.2 / 1.7 / 252; ×8192: 1.5 / 6.8 / 4.8 / 986; ×11008: 2.0 / 11.6 / 6.9 / 1207; 32×4096 × 4096×4096: 1.7 / 7.5 / 3.1 / 1054; ×8192: 2.9 / 13.1 / 7.7 / 2009; ×11008: 4.1 / 19.6 / 10.4 / 3112. So NPU fp16 is up to 159× slower than CPU int8 | [[xu2025npus#A1]] | read | - |
| [[lee2019gpus#C11]] | Over about 200 s of repeated MobileNet v1 inference, thermal throttling slows some setups; read off the chart, iPhone Xs TFLite CPU goes from about 20 to 26-27 ms, Xs TFLite GPU from 2.4 to 3.9, Xs MPS GPU from 4.2 to 5.6 and iPhone 7 GPU from 5.6 to 6.5-7 | [[lee2019gpus#A1]], [[lee2019gpus#A3]] | read | - |
| [[lee2019gpus#C12]] | Over the same 200 s of repeated MobileNet v1 inference as C11 (Fig. 8, one chart), Pixel 2 (about 18.5 ms) and Pixel 3 (about 13 ms) TFLite GPU times stay nearly flat, and iPhone Xs CoreML on the NPU stays at about 7-8 ms with more jitter (read off the chart) | [[lee2019gpus#A1]], [[lee2019gpus#A3]] | read | - |
| [[krishnamoorthi2018quantizing#C14]] | On the Qualcomm DSP (HVX, NN-API) quantized MobileNet v1 and v2 take 16 and 15.5 ms | [[krishnamoorthi2018quantizing#A1]], [[krishnamoorthi2018quantizing#A3]] | read | - |
| [[reddi2022mlperf#C4]] | v0.7 single-stream latency (ms), Dimensity 820 / Exynos 990 / Snapdragon 865+: classification 2.96/2.95/4.02; detection 5.21/not labelled/7.5; segmentation 29.75/66.38/29.84; NLP 259.89/123.7/158.95 | [[reddi2022mlperf#A1]], [[reddi2022mlperf#A2]], [[reddi2022mlperf#A3]] | read | - |
| [[reddi2022mlperf#C10]] | On Dimensity 1100, the Neuron delegate against NNAPI: classification 2.23 against 2.48 ms (10.08%), detection 4.77 against 5.05 (5.54%), segmentation 20.02 against 20.56 (2.70%); attributed to NNAPI not fully supporting the dual MDLA | [[reddi2022mlperf#A2]] | read | - |
| [[reddi2022mlperf#C12]] | Nearly all phone submissions use proprietary vendor frameworks; vision runs in INT8, while NLP uses FP16 because most AI engines lack efficient non-vision support | [[reddi2022mlperf#A1]] | read | - |
| [[choudhury2024runlength#C6]] | Same, ViT-L, Kinetics-400 / SSv2: baseline 84.8 / 74.3 at 11.5 clips/s; run-length 84.6 / 74.1 at 18.71 (1.62×); merging (r = 64) 84.3 / 73.6 at 19.3 (1.68×), slightly faster and less accurate | [[choudhury2024runlength#A1]], [[choudhury2024runlength#A3]], [[choudhury2024runlength#A4]], [[choudhury2024runlength#A5]], [[choudhury2024runlength#A6]], [[choudhury2024runlength#A7]] | read | - |
| [[choudhury2024runlength#C17]] | Merging relies on a weighted attention that can't use Flash Attention and similar kernels, which the authors say makes it slower than run-length tokens | [[choudhury2024runlength#A5]] | read | - |
| [[choudhury2024runlength#C18]] | With constant camera or subject motion, run-length tokenization removes few tokens, so count and speed stay near the standard ViT's | [[choudhury2024runlength#A6]] | read | - |

### Desktop GPUs, at batch 8 or more, or throughput

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[cai2019proxylessnas#C8]] | searched for the V100, the model reaches 75.1% top-1 at 5.1 ms, 3.1 and 1.1 points above MobileNetV2 and MnasNet and 1.2× faster than both (6.1 ms) | [[cai2019proxylessnas#A1]], [[cai2019proxylessnas#A2]], [[cai2019proxylessnas#A4]] | read | - |
| [[tan2021efficientnetv2#C5]] | Trained directly on ImageNet, top-1 / params / FLOPs / V100 ms / train hours: V2-S 83.9 / 22M / 8.8B / 24 / 7.1; V2-M 85.1 / 54M / 24B / 57 / 13; V2-L 85.7 / 120M / 53B / 98 / 24 | [[tan2021efficientnetv2#A1]], [[tan2021efficientnetv2#A2]], [[tan2021efficientnetv2#A3]] | read | - |
| [[liu2022convnet#C8]] | V100 inference throughput is comparable or higher than Swin's (images/s: T 774.7 vs 757.9, B 292.1 vs 286.6, B at 384 95.7 vs 85.1); on A100 the advantage is 34-49% | [[liu2022convnet#A3]], [[liu2022convnet#A6]] | read | - |
| [[dehghani2022misnomer#C9]] | Across families on ImageNet, EfficientNet is on the accuracy-parameters and accuracy-FLOPs Pareto frontiers, while Swin Transformer dominates accuracy against msec/example (V100), so no family is clearly the most efficient | [[dehghani2022misnomer#A1]], [[dehghani2022misnomer#A3]] | read | - |
| [[bolya2023merging#C2]] | Merging without training on large SWAG models: ViT-L/16 at 512 px 88.06 to 87.80 (2.05×, 12.8 to 26.3 im/s), ViT-H/14 at 518 px 88.55 to 88.25 (2.06×); ViT-B/16 at 384 px loses 0.71 at 1.96× | [[bolya2023merging#A1]], [[bolya2023merging#A2]], [[bolya2023merging#A3]], [[bolya2023merging#A4]], [[bolya2023merging#A5]] | read | - |
| [[bolya2023merging#C3]] | Merging without training, near 2× V100 throughput: AugReg B/16 84.57 to 80.38, S/16 81.41 to 77.01, Ti/16 75.50 to 70.79 (1.80×), L/16 −2.27, L/16 at 384 px −0.78; the authors credit depth for the smaller loss in large models | [[bolya2023merging#A1]], [[bolya2023merging#A2]], [[bolya2023merging#A3]], [[bolya2023merging#A4]], [[bolya2023merging#A5]] | read | - |

### What predicts speed

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[vasu2023mobileone#C1]] | Spearman correlation with latency (p-value). iPhone 12: FLOPs 0.47 (0.03), parameters 0.30 (0.18). Desktop CPU: FLOPs 0.06 (0.80), parameters 0.07 (0.77). Moderate for FLOPs and weak for parameters on the phone, lower still on CPU | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]], [[vasu2023mobileone#A4]], [[vasu2023mobileone#A8]] | read | - |
| [[vasu2023mobileone#C2]] | Many models with more parameters have lower latency, likewise for FLOPs, and CNNs such as the MobileNets are faster than transformers of similar FLOPs and parameters | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A4]] | read | - |
| [[ma2018shufflenet#C1]] | FLOPs are not an adequate predictor of speed: networks with similar FLOPs differ in speed, and FLOPs count only convolution, while data I/O, shuffle and element-wise operations also take considerable time | [[ma2018shufflenet#A2]], [[ma2018shufflenet#A3]] | read | - |
| [[ding2021repvgg#C3]] | FLOPs do not precisely reflect speed: they miss memory access cost and degree of parallelism; VGG-16 has 8.4× the FLOPs of EfficientNet-B3 yet runs 1.8× faster on a 1080Ti | [[ding2021repvgg#A1]], [[ding2021repvgg#A2]], [[ding2021repvgg#A5]] | read | - |
| [[dollar2021scaling#C4]] | For scaled versions of each of EfficientNet, RegNetY and RegNetZ activations predict epoch time at r = 0.99; pooled across the three r = 0.95, as operations such as ReLU and SiLU differ in runtime; some very large models also run slower than their activations predict (flop bound) | [[dollar2021scaling#A1]], [[dollar2021scaling#A3]], [[dollar2021scaling#A5]] | read | - |
| [[cai2019proxylessnas#C9]] | models optimised for one platform are not fast on the others: the GPU model takes 124 ms on the phone and the CPU model 116 ms against the phone model's 78 ms; the phone model takes 7.2 ms on the GPU against 5.1 ms and 164.1 ms on the CPU against 138.7 ms | [[cai2019proxylessnas#A2]], [[cai2019proxylessnas#A3]], [[cai2019proxylessnas#A4]] | read | - |
| [[wu2019fbnet#C11]] | Searched for each phone, accuracy is similar (FBNet-iPhoneX 73.20%, FBNet-S8 73.27%) but latency isn't portable: iPhoneX net 19.84 ms on iPhone X, 23.33 ms on S8; S8 net 22.12 ms on S8, 27.53 ms on iPhone X, 39% above the iPhone net | [[wu2019fbnet#A2]], [[wu2019fbnet#A3]], [[wu2019fbnet#A4]], [[wu2019fbnet#A6]] | read | - |
| [[ryoo2021tokenlearner#C6]] | At 512 px, ViT-L/16 with learned tokens measured 2000 images/s against 1400 for the base, less than the FLOP ratio, put down to bottlenecks such as data loading; hardware, batch and variant not stated | [[ryoo2021tokenlearner#A1]], [[ryoo2021tokenlearner#A2]] | read | - |
| [[li2022efficientformer#C11]] | L3 pool-only variants by activation (iPhone 12, Core ML, precision not stated, batch 1, 224×224): GeLU 80.3%, 2.5 ms; ReLU 79.3%, 2.5 ms; HardSwish 80.3%, 32.4 ms. LeViT-256 takes 44.5 ms with HardSwish and 11.9 ms with GeLU. The paper concludes that activation latency depends on hardware and compiler | [[li2022efficientformer#A1]], [[li2022efficientformer#A2]], [[li2022efficientformer#A3]], [[li2022efficientformer#A4]] | read | - |
| [[qin2024mobilenetv4#C8]] | A fitted roofline model ranks measured latencies better than MAC counts on high-ridge-point targets, over the MobileNetV1-V4 convolutional models (Fig. 6). Spearman correlation, roofline vs MACs, with fitted ridge point (MACs/byte): Pixel 6 CPU (31.2) 0.973 vs 0.962; S23 CPU (39.7) 0.962 vs 0.940; Pixel 4 DSP (347.3) 0.962 vs 0.758; Pixel 8 EdgeTPU (433.8) 0.973 vs 0.857 (all TFLite int8; batch and input sizes not stated) | [[qin2024mobilenetv4#A1]], [[qin2024mobilenetv4#A3]], [[qin2024mobilenetv4#A6]] | read | - |
| [[qin2024mobilenetv4#C10]] | Operator findings from the authors' correlation analyses: group convolutions and similar multi-path designs can be less efficient despite fewer MACs because of memory access; squeeze-and-excitation, GELU and LayerNorm are poorly supported on DSPs, LayerNorm also lags BatchNorm, and squeeze-and-excitation is slow on accelerators; depthwise and pointwise convolutions, ReLU, BatchNorm and simple attention are efficient and widely compatible. No table of these analyses is given | [[qin2024mobilenetv4#A1]] | read | - |
| [[vasu2023mobileone#C21]] | Top-1 under other recipes: MobileNetV1 with the S0-S1 recipe (CosLR+EMA+PL+AWD) gets 73.7, against 70.6 reported and 72.7 reproduced; the best EfficientNet-B0 row is 77.8 at 1.72 ms (S3: 78.1 at 1.53) and the best MobileNetV2-1.4 row 76.2 at 1.36 ms (S2: 77.4 at 1.18), both their own recipe plus PL and AWD; under the MobileOne recipe EfficientNet-B0, MobileNetV3-L and MixNet-S get 74.9, 72.5 and 75.5, below their reported 77.1, 75.2 and 75.8 | [[vasu2023mobileone#A1]], [[vasu2023mobileone#A3]], [[vasu2023mobileone#A7]] | read | - |

The last row: accuracies mix training recipes, so a point between papers may be the recipe.

### Sequence models: cost per step

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[gu2024mamba#C1]] | Training compute and memory are linear in sequence length, and autoregressive generation takes constant time per step with no cache of past elements | [[gu2024mamba#A1]] | read | - |
| [[gu2022efficiently#C13]] | Run as a recurrence, S4 needs constant memory and computation per time step, unlike standard autoregressive models whose cost grows with context | [[gu2022efficiently#A1]] | read | - |
| [[hochreiter1997long#C3]] | LSTM's update cost is O(1) per weight and time step (O(W) per step, as BPTT for a fully recurrent net), and its storage is O(W), independent of sequence length: unlike full BPTT it is local in space and time | [[hochreiter1997long#A1]] | read | - |
| [[vaswani2017attention#C5]] | Per layer, self-attention costs O(n²·d) with O(1) sequential operations and O(1) maximum path length, vs O(n·d²), O(n), O(n) for recurrent, O(k·n·d²), O(1), O(log_k n) for (dilated) convolution, and O(r·n·d), O(1), O(n/r) for self-attention restricted to a neighbourhood r | [[vaswani2017attention#A18]] | read | - |
| [[vaswani2017attention#C6]] | Self-attention layers are faster than recurrent ones when the sequence length n is smaller than the representation dimension d, which is most often the case for word-piece and byte-pair sentence representations | [[vaswani2017attention#A6]], [[vaswani2017attention#A18]] | read | - |
| [[gu2024mamba#C12]] | Inference throughput is 4-5x that of a similar-sized Transformer at prompt length 2048, since without a KV cache much larger batches fit; an untrained Mamba-6.9B is faster than a Transformer-1.3B | [[gu2024mamba#A1]], [[gu2024mamba#A2]] | read | - |
| [[liu2024mobilellm#C14]] | On an iPhone 13 (iOS 17.2.1, ExecuTorch with MPS, fp16; batch and sequence length not stated; execution time averaged over 50 iterations), load / initialisation / execution: MobileLLM-125M 39.2 / 1361.7 / 15.6 ms; LS-125M 43.6 / 1388.2 / 16.0 ms; a 60-layer unshared model 68.6 / 3347.7 / 29.0 ms. Layer sharing costs 2.2% load-plus-init and 2.6% execution, against 143% and 86% for real extra depth | [[liu2024mobilellm#A5]], [[liu2024mobilellm#A6]] | read | - |

Mamba's figures are on an A100 ([[gu2024mamba#A2]]), MobileLLM's on an iPhone 13 ([[liu2024mobilellm#A6]]); the rest count operations.

### Networks that play games

| Claim | Says | Assumptions | Status | Verdict |
|---|---|---|---|---|
| [[guo2014deep#C8]] | The CNN takes about 1e-4 s to select an action, while UCT takes seconds on the same computer (hardware not described) | [[guo2014deep#A5]], [[guo2014deep#A7]] | read | - |
| [[espeholt2018impala#C10]] | On both Atari and DMLab the deep residual network scores higher than the shallow one, on Atari with either algorithm (A3C or IMPALA) | [[espeholt2018impala#A3]], [[espeholt2018impala#A4]], [[espeholt2018impala#A5]], [[espeholt2018impala#A6]], [[espeholt2018impala#A7]] | read | - |
| [[schwarzer2021pretraining#C5]] | Pretraining unlocks larger networks: SGI-M/S (3-layer CNN, Mixed 3M) gives only minor benefit (IQM 0.444 vs about 0.38 without pretraining, the latter read off Fig. 3), while without pretraining the medium and large ResNets score lower than the small CNN (IQM about 0.24 and 0.11); with 3M Mixed frames the three reach about 0.45, 0.57 and 0.60, and the large one with 6M reaches 0.745 | [[schwarzer2021pretraining#A1]], [[schwarzer2021pretraining#A2]], [[schwarzer2021pretraining#A4]] | read | - |
| [[tuyls2024scaling#C4]] | Cloning one expert's actions, mean return against model size peaks at each compute budget, and the best return and its model size grow with FLOPs as power laws | [[tuyls2024scaling#A1]], [[tuyls2024scaling#A2]], [[tuyls2024scaling#A3]], [[tuyls2024scaling#A4]], [[tuyls2024scaling#A5]], [[tuyls2024scaling#A6]], [[tuyls2024scaling#A8]] | read | - |
| [[kumar2023diverse#C6]] | Offline Q-learning on near-optimal 40-game data (one seed): scores rise with ResNet size, while CQL on three IMPALA widths stays flat or falls; the authors largely blame the IMPALA architecture | [[kumar2023diverse#A1]], [[kumar2023diverse#A2]], [[kumar2023diverse#A3]], [[kumar2023diverse#A4]], [[kumar2023diverse#A5]] | read | - |

### Compatibility: a deeper encoder within a 60 Hz frame

Statement, conditional on the open rows: a student can use a deeper residual encoder, which scores higher on Atari
([[espeholt2018impala#C10]]), and still act within a 60 Hz frame on a desktop GPU, where 71-79% CNN backbones take under 1 ms at batch 1 ([[vasu2023mobileone#C6]]).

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

- [[vasu2023mobileone#C2]] has MobileNets faster than transformers of similar FLOPs and parameters; Swin
  dominates accuracy against time in [[dehghani2022misnomer#C9]], a modern CNN is comparable or faster in
  [[liu2022convnet#C8]]. The setting explains it: an iPhone 12 ([[vasu2023mobileone#A1]]) against V100 and A100
  GPUs ([[dehghani2022misnomer#A1]], [[liu2022convnet#A6]]), and different model families.
- Same iPhone 12 and Core ML: MobileFormer (79.3%) takes 70.76 ms in [[vasu2023mobileone#C9]], 13.2 ms in
  [[li2022efficientformer#C5]]; MobileNetV2 and EfficientNet-B0 0.98 and 1.72 ms in [[vasu2023mobileone#C7]],
  1.3 and 2.7 ms in [[li2022efficientformer#C3]]. An fp16 minimum ([[vasu2023mobileone#A1]], [[vasu2023mobileone#A2]]) against a mean of 1,000 runs
  at unstated precision ([[li2022efficientformer#A1]], [[li2022efficientformer#A3]]) fits the CNN gap, not MobileFormer's 5× the other way; unexplained. vasu's note records no plain-transformer timing, so only MobileFormer can be compared across the two papers.
- MobileNetV2 on one Pixel 1 core is 75 ms in [[sandler2018mobilenetv2#C7]] and [[cai2019proxylessnas#C4]],
  64 ms in [[howard2019mobilenetv3#C1]]; MnasNet-A1 78 ms in [[tan2019mnasnet#C2]], 71 there. All use a large core with TensorFlow Lite ([[sandler2018mobilenetv2#A5]], [[howard2019mobilenetv3#A1]]) or one thread at batch 1 ([[tan2019mnasnet#A1]]); the cause isn't recorded.
- MobileNet v1 takes about 7-8 ms on an iPhone Xs neural engine ([[lee2019gpus#C12]]), 0.95 ms on an iPhone 12's
  ([[vasu2023mobileone#C7]]): 2018 against 2020 chips ([[lee2019gpus#A3]], [[vasu2023mobileone#A1]]), a chart reading
  against an fp16 minimum ([[vasu2023mobileone#A2]]); the Xs GPU took 2.4-3.9 ms ([[lee2019gpus#C11]]), so no claim separates them.
- Token merging speeds a video ViT-L 2.22× at r = 65 in [[bolya2023merging#C9]], 1.68× at r = 64 in [[choudhury2024runlength#C6]], at about the same GFLOPs. The setting explains it: an fp32 V100 at its best batch ([[bolya2023merging#A4]])
  against one H100 at batch 1 with Flash Attention ([[choudhury2024runlength#A5]], [[choudhury2024runlength#A7]]), which merging can't use ([[choudhury2024runlength#C17]]).
- Bigger ResNets score below a small CNN without pretraining in [[schwarzer2021pretraining#C5]], the deep one above the shallow in
  [[espeholt2018impala#C10]]: 100k agent steps ([[schwarzer2021pretraining#A1]]) against about 200M frames a game ([[espeholt2018impala#A3]]).
- [[tan2021efficientnetv2#C6]] gives EfficientNet-B6 and B7 at 84.3% and 84.7%, the original 84.0%
  and 84.3% ([[tan2019efficientnet#C10]]): `contradicts`, same model, data and protocol, unexplained.

## Gaps

- paper: efficient backbones (MobileNet, MobileOne, token-reduced ViTs) as encoders of game or distilled
  policies on game frames, depth and size against the teacher's score; all accuracies here are ImageNet or video.
- experiment: batch-1 latency of candidate students on our machines; the newest devices here are 2021-23 phones ([[qin2024mobilenetv4#C1]]), and no Apple-silicon Mac is timed.
- paper: per-frame latency spread and tail on phones; only [[lee2019gpus#C11]], [[wu2019edge#C24]] and
  reddi's 90th-percentile single stream ([[reddi2022mlperf#C4]]) touch it.
- paper: milliseconds per step of small recurrent, state-space and attention policies at batch 1.
- paper: mobile vision transformers timed with precision and batch stated, and on runtimes besides Core ML and
  TFLite; [[li2022efficientformer#A3]] states no precision, [[qin2024mobilenetv4#A3]] no batch.

## What it means for us

For our per-game 60 Hz student, the one combined statement is on the desktop: ImageNet CNN backbones take
under 1 ms at batch 1 (median), so, conditionally, game score rather than speed could set its size; cloning
one PPO expert per Atari game, the return-optimal size grows with compute ([[tuyls2024scaling#C4]]). On
phones, each paper times its 77-80% ImageNet models under 2 ms on its own Core ML phone (MobileOne and
EfficientFormer on an iPhone 12, MobileNetV4 on an iPhone 13), CNN or transformer; these aren't combined, and
operator support and precision decide what is fast, so a phone student is chosen on its own target. On the iPhone 12 Neural Engine, variants of about 1 ms gain little from shrinking further, since data transfer dominates (Core ML, precision and resolution unstated, batch 1) ([[li2022efficientformer#C15]]).

<!-- kb:written-against
bolya2023merging status=read tldr=aaf0785a related=16475a95 limitations=4a934305 experiments=d789759b C1=678f8399 C2=11674be9 C3=bfb5a4e2 C4=26de280c C5=3a5d7391 C6=89f70aa4 C7=d860e724 C8=c2295ece C9=3715b85d C10=6d11474c C11=0c0a4a2f C12=f7e86ff2 C13=93561678 C14=3fabc020 C15=5075f062 C16=f9a31af8 C17=9951a2be C18=c3700cc9 C19=89f88c9f C20=673b9016 A1=338dc9fd A2=292318de A3=8a153478 A4=2d43bc14 A5=aa68c681 A6=2cda1877 A7=e85b11a7 A8=6cba68af
cai2019proxylessnas status=read tldr=172b4b75 related=8dcdeb42 limitations=e4c43658 experiments=d789759b C1=f7f78554 C2=20705d6f C3=469afe7a C4=8a81c3fb C5=9658f472 C6=b1dc3aa7 C7=96188514 C8=5d69f545 C9=d2bc9878 C10=5ee5244e C11=090deaf9 A1=5b679b41 A2=f7f23ea3 A3=34a62a09 A4=d19e9c3a A5=ccbf87f6
choudhury2024runlength status=read tldr=bd52a007 related=f4904235 limitations=98eb3c62 experiments=d789759b C1=67d4f356 C2=bd7bba4b C3=9a3e1ed8 C4=47b01158 C5=b4d19d11 C6=c4179080 C7=b2404104 C8=af0953a7 C9=eeabf371 C10=06e9df03 C11=98da3594 C12=87bb5c39 C13=2a36a41a C14=e5e0867e C15=12ec444f C16=3d69cd5f C17=3b5a8e75 C18=ef056115 A1=70bbcf09 A2=c85d009e A3=36703136 A4=0b6b828a A5=f6761568 A6=4ba374fc A7=125f149d A8=c9fb0b85 A9=f1434c7d
dehghani2022misnomer status=read tldr=d630d144 related=242f8273 limitations=424f680a experiments=d789759b C1=2a61f1a9 C2=08358b3d C3=abb27176 C4=bddce9ae C5=93e3c4c4 C6=bb2814a6 C7=e10131cf C8=2e8204ed C9=4e0e55e7 C10=42c7f6fd C11=07284652 C12=7b795f5d C13=91fc3908 C14=d538c1ef C15=819b7efd C16=c757ac72 C17=95abd3b7 C18=07d84156 C19=4cbf17e0 C20=953aa951 C21=66f6124c A1=f2aff574 A2=9f3055b3 A3=5e953295 A4=4a250fad
ding2021repvgg status=read tldr=2f8ad137 related=341c3cea limitations=c85a9eed experiments=d789759b C1=6b003e77 C2=8e966a2a C3=c41f53f8 C4=bf5b04d4 C5=57849df2 C6=ac0bdf80 C7=1069440b C8=13e078b4 C9=7c3aaf67 C10=e891970e C11=0314eb90 C12=0f9db42b C13=517968b0 C14=c1446641 C15=6ebf4e63 C16=a89770f6 C17=86969e08 A1=647024fa A2=9b345288 A3=3e0df621 A4=29877263 A5=f4a85045 A6=07592f1b A7=a6cd99f4
dollar2021scaling status=read tldr=b584abfe related=1c4036bc limitations=2d15f8e3 experiments=d789759b C1=9e0ce82f C2=37d093ad C3=873be33f C4=752d5675 C5=7660bdd5 C6=a87c8ece C7=b7f423c9 C8=ac8ec02e C9=2e26b1aa C10=f02b9278 C11=be6b29d0 C12=0efda276 C13=0ca96322 C14=ade82663 C15=b7a3f2b2 C16=ae7c99f6 C17=acdf2227 C18=c6d0780c A1=96556f1c A2=0924c7c1 A3=239e9552 A4=3fc6839f A5=4a5723e9
espeholt2018impala status=read tldr=ac228451 related=93af43ad limitations=fc29c9b6 experiments=d789759b C1=0e663477 C2=0024d2a6 C3=ae0f344c C4=1912205c C5=1aefb8a3 C6=91a14b01 C7=f7f7d375 C8=5fd2f736 C9=9b972c8f C10=ed191518 C11=48ce8f23 C12=9b393fdc C13=5e7a184d C14=73a5b7d8 A1=9b5c1ced A2=ed384bc2 A3=89969d94 A4=e225ae7b A5=b6617b5e A6=1d29b288 A7=8b563bfd A8=202595d1 A9=40fe174b A10=85653845 A11=bb90e4fd
gu2022efficiently status=read tldr=db34d201 related=39f13f55 limitations=d19f7bc0 experiments=d789759b C1=b1f4d769 C2=d4216f46 C3=833d1f74 C4=085a2b97 C5=dd1255e3 C6=df47eeb8 C7=fa550de6 C8=5bce4a70 C9=5e4f3788 C10=82bf7316 C11=a1d1eca0 C12=1e227ed1 C13=eea84216 C14=75536e6b C15=ad86a2b9 C16=d437c9d5 A1=fcac70a6 A2=7decf208 A3=2b8865f1 A4=f183aefb A5=18d19da2
gu2024mamba status=read tldr=1589c350 related=3bdabb0a limitations=e63ee92a experiments=d789759b C1=ef269127 C2=c661b88f C3=835d75a7 C4=3ce59707 C5=a86c3b27 C6=cb0e80a5 C7=50abc138 C8=1d8dc665 C9=ff9cae19 C10=5398e15e C11=07108ae2 C12=15a5ebd7 C13=3a50b7eb C14=14fa0baf C15=7e27fcdf C16=34978ea2 C17=8380c078 C18=0ae60ebd C19=2ac0646f C20=740a550d A1=8d56fc31 A2=08fdc57d A3=37988f47 A4=1dc2a7aa A5=06d4df88 A6=7d4da9da
guo2014deep status=read tldr=92353d30 related=adaf1615 limitations=a9a63cbb experiments=d789759b C1=8648892d C2=5b4d893c C3=d4131ea7 C4=560d1fb9 C5=6e172c4a C6=afe31033 C7=ed5833a6 C8=5ea5e9a4 C9=0d436446 C10=2fe98422 C11=b474fcbb A1=af1538c6 A2=000ef60a A3=47dd5166 A4=37d5bef3 A5=7e6fccef A6=2ddfd82f A7=4ebacd85
hochreiter1997long status=read tldr=16366414 related=1375dca8 limitations=f057e95f experiments=d789759b C1=b6874c59 C2=732c2864 C3=bf0483ad C4=8fd99bcc C5=a0060456 C6=f0179ad8 C7=62028da8 C8=b248dc8e C9=0a359016 C10=674d6ca6 C11=80cd82a5 C12=6ef0d1d4 C13=a051a67e C14=11fe75aa C15=a23c8f5d C16=48e03261 C17=e2957354 A1=23dec4d0 A2=590998ba A3=0d051c85 A4=43acebde A5=d7908676
howard2019mobilenetv3 status=read tldr=1c33f801 related=d40f8bfd limitations=2981a686 experiments=d789759b C1=8d6f824f C2=6f623913 C3=91a16130 C4=e2b6cd7b C5=4cb9c0ef C6=363a0aff C7=1828c928 C8=2e04ef7c C9=a3a8606c C10=bf126f17 C11=3ee5ecd9 C12=cebeb0f8 C13=f263bfe0 C14=f02436b9 C15=732d5ff3 C16=ccb8929a C17=fc09d24b C18=7a2e9ae9 C19=15dc6cbb C20=aa04809d A1=52c26e64 A2=3c34f4f5 A3=b2f1236b A4=142288f3 A5=acf8b3d7 A6=781e8dcb A7=c0ed6a13
jacob2018quantization status=read tldr=789e940f related=59106428 limitations=2d4500c6 experiments=d789759b C1=fbe06c5b C2=d4ba6bab C3=68a21972 C4=0db7e65d C5=148b902c C6=acc01fa4 C7=34a9e0f5 C8=2f1e5096 C9=f60c8416 C10=21d72051 C11=e1a18c86 C12=efd2d056 A1=5703d17d A2=e8d6eb05 A3=c191cc4f A4=a9d74ab3
krishnamoorthi2018quantizing status=read tldr=3d9ad02f related=11e148fc limitations=0aa3bf6e experiments=d789759b C1=5f7eb82d C2=fe8e53ee C3=428802de C4=f09c1f38 C5=ef157654 C6=7b3693c9 C7=c34f1033 C8=1fa3902b C9=4c367793 C10=f87668bd C11=74f603f0 C12=cb7c2486 C13=57748df6 C14=e1d356c8 A1=e3361e58 A2=b7cb9dbe A3=cbbf7220 A4=13818caf
kumar2023diverse status=read tldr=9338614e related=60af74cf limitations=8a1485f2 experiments=d789759b C1=f648817a C2=d4f01d05 C3=029cfeb9 C4=51e3b14f C5=4d3caad6 C6=3b78e18e C7=1cd7232e C8=193644c2 C9=11a8183a C10=59a73a12 C11=3a3048fd C12=60814270 C13=fcdc3ca8 C14=94d51ee5 C15=0b3278a5 C16=ee2085a0 C17=3777f35c A1=52f738f5 A2=eda4f623 A3=c2705674 A4=b11b2540 A5=43b3bc71 A6=6576714e A7=b37bb743
lee2019gpus status=read tldr=fb5ca76c related=9f20d234 limitations=b23db8bf experiments=d789759b C1=e4bbe650 C2=41c0b38c C3=f0c96c25 C4=ad2d20f8 C5=8830e22e C6=a9c1935f C7=82d8f379 C8=1b7554a5 C9=bbf8bb51 C10=33eeb484 C11=b37b0d69 C12=a87bc63b C13=6a332580 C14=1e2d4dce C15=b3a76443 C16=9c28362f C17=c8adaed6 C18=479ba2e4 A1=77f6682b A2=cf8a626f A3=e94163aa A4=5c3ad85d
li2022efficientformer status=read tldr=7ca80b20 related=49006ab1 limitations=5007e5c0 experiments=d789759b C1=6b5d66a2 C2=5b8bd1ae C3=5bb9c3e7 C4=a1a34389 C5=48de5997 C6=7a9b23c8 C7=72d10fff C8=c730ae09 C9=1f1c12e2 C10=766bb9e7 C11=41eb6ec9 C12=f3a0cf10 C13=9e17e6c8 C14=77c65874 C15=12157da6 C16=8bf56bbd C17=84074261 C18=11f62c38 C19=0d55e0eb C20=c836dbeb C21=5c2af581 C22=7e05027b A1=3301f3c4 A2=52166b4d A3=bc9bc675 A4=84f40bbc A5=ce6527b9 A6=22c82030
liu2022convnet status=read tldr=8e311538 related=919f5dbf limitations=73e32882 experiments=d789759b C1=601f6cfd C2=e1b4750d C3=1ba486ae C4=71e3213f C5=2516c0e9 C6=6a93c0c9 C7=a9938361 C8=d9747ad7 C9=07cae422 C10=956cb40c C11=ec775db8 C12=6b83fd92 C13=615dad8b C14=24c89009 C15=e25201f4 C16=6fcd9513 A1=00534b0d A2=119e2816 A3=c740d9ae A4=5ec98aa9 A5=0328b636 A6=e69642a9 A7=b10211f6 A8=3dd6e2d4
liu2024mobilellm status=read tldr=d898aed8 related=d2f781b4 limitations=0a565114 experiments=d789759b C1=8d1942b1 C2=940798e3 C3=33b00626 C4=8542f58d C5=0a8f2dbf C6=36044a4d C7=7b19de52 C8=675df026 C9=12531ead C10=91cdfc05 C11=064f1a85 C12=4bdf9684 C13=22f1ba4d C14=8bae9053 C15=5a9e1d5b C16=9f60523c C17=d8de6b55 A1=41b63821 A2=5cf4163d A3=d8ace8ae A4=e9f15283 A5=756830f1 A6=4186e8ba A7=3e4a2601 A8=c4805e77 A9=9538adbd A10=22412ca8 A11=cfbe88c4
ma2018shufflenet status=read tldr=b5aea24a related=6b3ffd32 limitations=2c9a0d88 experiments=d789759b C1=bf270357 C2=3963332e C3=e040e81c C4=daad7fd9 C5=0022cdfc C6=f89a2721 C7=d8bb67a2 C8=b91eaff5 C9=d8d9cfe0 C10=94b39dae C11=211092c3 C12=47e5408d C13=5d19230c C14=78200d50 C15=8abf12e2 C16=ecaedc4b C17=03c727b0 C18=7afa61b7 C19=a45ce1d5 C20=45812a2e A1=b5ce7e61 A2=d952747f A3=5b72d9f5 A4=f5e6f02a A5=0e7dacce A6=0e123013 A7=eb042dfb
qin2024mobilenetv4 status=read tldr=bdb49871 related=83f75382 limitations=2206503a experiments=d789759b C1=623fbd1e C2=b4258f67 C3=3462b369 C4=4bc1d125 C5=f31de2d3 C6=de6e1ef1 C7=ca25005d C8=5546573b C9=6cbc2ace C10=f77d4f0d C11=ab4ad012 C12=4c0d0b4b C13=9c1b223d C14=be0184b1 C15=a68ad36d C16=947955cc C17=574c3f44 C18=a49a5ede C19=5444b257 C20=4ff13e20 C21=48d64fc3 A1=dc1db53b A2=3ce5b56b A3=1cb9cd9c A4=45d77bdd A5=30738d06 A6=5fd4d5ca A7=ed4144ca A8=fd1e7d9d A9=2d441594 A10=cefab5b8
reddi2022mlperf status=read tldr=5c4cabb4 related=5fa5efaa limitations=379a7997 experiments=d789759b C1=026605e5 C2=a6bcc71b C3=95495a2e C4=780637f6 C5=10574893 C6=f6b21a6c C7=2834a6d3 C8=dc8ac637 C9=b014b2c8 C10=04c84230 C11=3fb470b2 C12=61c0778d C13=13ca90d5 C14=54a3c393 C15=3f5d3941 C16=9b99c911 A1=eba790fe A2=8f656fbb A3=cc893a10
ryoo2021tokenlearner status=read tldr=5d723500 related=cfec67cd limitations=90dc2a57 experiments=d789759b C1=4bcc4ac9 C2=d569e0ed C3=e0a8cb83 C4=0dd963d6 C5=63681731 C6=91b14590 C7=3bab799b C8=2018dd2b C9=783a3c68 C10=dda3b0df C11=cd250b65 C12=b5a1e7f4 C13=f038944b C14=8b2e7cb4 C15=db57865d C16=3713eaf7 C17=9cf9201c C18=f75620c2 C19=15fdbbb4 C20=a8a9a7a8 C21=5607abda A1=d47354d8 A2=2364c272 A3=cb7961e3 A4=bdc67d21 A5=fc722b2a A6=737d11c5
sandler2018mobilenetv2 status=read tldr=62731e48 related=4d4c7b6f limitations=3a5eb25e experiments=d789759b C1=7155b592 C2=28dd7b55 C3=53132835 C4=82223749 C5=6a4b02c6 C6=bfc2da51 C7=446f98c5 C8=71027007 C9=c080fd73 C10=5d0f6ab6 C11=eb337802 C12=6f1c6c94 C13=bac8f920 C14=b84359a0 C15=b179403b C16=deeb6222 C17=21bae862 C18=95ff0de1 C19=7abd2bd6 A1=1148ccf7 A2=306540d9 A3=806bfda1 A4=3205f292 A5=6176d9b8 A6=d29f4936 A7=81e97a59 A8=5cbe3393
schwarzer2021pretraining status=read tldr=0350398b related=37fc2900 limitations=1ba88fbf experiments=d789759b C1=61cce867 C2=210d8232 C3=c582fe3f C4=0223c8da C5=9d9cb59c C6=feb5c950 C7=2f9c4d7e C8=40f626f6 C9=e68f3edf C10=cd96b98c C11=436ee5b7 A1=499d9712 A2=71b96e07 A3=7e58781e A4=85b0e019 A5=a027412f A6=7a71d26b A7=72c68d91
tan2019efficientnet status=read tldr=ab7af24a related=560378c2 limitations=7992eec5 experiments=d789759b C1=0332dff7 C2=ec89d00c C3=f830bec6 C4=df4f2d40 C5=4c9a1a87 C6=75c02a27 C7=fb576161 C8=daeb8974 C9=5b5be894 C10=aa9c8e9a C11=298c67c7 C12=59d1a6e2 C13=1af2ef60 C14=2e870a06 C15=7a6f45ef C16=56022294 A1=9523af60 A2=711f3802 A3=af4b72f1 A4=dbb054fc A5=32285af6 A6=fe7611c2
tan2019mnasnet status=read tldr=9c53fedf related=1baf010e limitations=59272a24 experiments=d789759b C1=baf5e6e2 C2=3385cc70 C3=fe63f649 C4=975159b0 C5=94c63623 C6=5cb3867f C7=b76577fd C8=30888ef9 C9=887ee730 C10=78ad9e45 C11=001c3000 C12=61e1f950 C13=40b9d4a5 C14=4ee1a9f3 C15=e5ee561d A1=26d32c46 A2=2fd1a83d A3=3263b355 A4=b56dbdb8 A5=4a5ffe85
tan2021efficientnetv2 status=read tldr=47eb5157 related=1f659902 limitations=e01713c9 experiments=d789759b C1=0970afdf C2=5563199b C3=7dd22eb8 C4=85c46bf2 C5=465d9e00 C6=edf055fc C7=a9e0fc11 C8=5f1f8266 C9=4285a9ce C10=28db93d0 C11=e275a1a9 C12=b34cf0e5 C13=f9abd751 C14=c43534ef C15=d40b74b5 C16=d80c81a2 C17=477714ee C18=3f01d244 C19=c05b6e22 C20=00190d4d A1=566c37f5 A2=67811e53 A3=176ec3c4 A4=5e05a1ee A5=01634d49 A6=4d3a06b6
tuyls2024scaling status=read tldr=87f82421 related=03659842 limitations=2df3d192 experiments=d789759b C1=2f39da09 C2=76e71456 C3=a39ca27f C4=b3b8e917 C5=85928f6e C6=620963c2 C7=463e683e C8=1102d66f C9=c37d6328 C10=576bb21c C11=3bd4ebfd C12=fe0af4f5 C13=f2fff795 C14=a8349ad6 C15=f2805b64 C16=3b3d6d37 C17=81fe33f5 A1=629cb4f0 A2=b5d36412 A3=eb52f07d A4=0d12683d A5=6bbedf32 A6=e2746a6c A7=2ea216bc A8=2b1b30aa
vasu2023mobileone status=read tldr=5969cbdf related=01a3fa33 limitations=a43cf271 experiments=d789759b C1=8d13a814 C2=4bc5f6b2 C3=afb56d12 C4=04a2915f C5=c3b59120 C6=f6040eba C7=119ccb4b C8=0b5e26b3 C9=a80a80dd C10=5782910d C11=65b9d02a C12=cbf78e9a C13=b0a382be C14=1a9eabb7 C15=03a3e64b C16=9eb90c0b C17=408ef666 C18=be5cf26e C19=12c65368 C20=a2677574 C21=2c5b132a A1=b6aed923 A2=2f99325b A3=86104479 A4=12aea3a3 A5=d2b39542 A6=06eb16f6 A7=0cfd5f9d A8=0a79190b A9=c9111f93 A10=2d739152
vaswani2017attention status=read tldr=e1320333 related=bd5a386d limitations=34be06b8 experiments=d789759b C1=99a95dd5 C2=8aa31347 C3=e26d0484 C4=a27f73c7 C5=7f8bf092 C6=5ee2dbc4 C7=e17bfe39 C8=5802ddd9 C9=6c0a60d1 C10=d42d8508 C11=2dc9313f C12=e7a25061 C13=040e200a C14=8f181ac7 C15=5c08ac4c C16=f7b56a75 C17=3dca2d01 A1=c95a3ed8 A2=9be30ec1 A3=df179fdb A4=1dd8be88 A5=16580596 A6=da50890c A7=66581977 A8=5e9091cb A9=aec1192f A10=739987a8 A11=c29cbfb4 A12=9f991316 A13=4618d18d A14=594da114 A15=d486a2f9 A16=76c266a2 A17=d74bf2d8 A18=6f411c87
wu2019edge status=read tldr=a71d9bc1 related=a5e6bfbe limitations=911e9b5b experiments=d789759b C1=cd543244 C2=2c6518ac C3=724bba9f C4=87bc609e C5=69f5a9a3 C6=21d405f8 C7=9e67e56d C8=9418baef C9=77aca2b2 C10=86bab52c C11=efce10b8 C12=b7c652b2 C13=58f1521f C14=aecd92f5 C15=b659b8d0 C16=8872dbe9 C17=c63a2c41 C18=2976e1b3 C19=9c991c60 C20=1931c9c1 C21=d666c7fc C22=dc80105c C23=e3620b72 C24=a7cc93ee C25=f84bf046 C26=a16f6f5a C27=2658d527 C28=e95e6008 A1=c9c3eb98 A2=342e2977 A3=bafe33d0 A4=08d7e8fd A5=507643b6 A6=a54f7356
wu2019fbnet status=read tldr=9dc0a88c related=025861f4 limitations=bfa4bc1b experiments=d789759b C1=254d61fe C2=b919bce3 C3=af266ddb C4=ad8ba766 C5=8d2d5181 C6=2daa9710 C7=b2a4af95 C8=37a1ee91 C9=ace5c6f8 C10=5bbb13fd C11=88e53078 C12=c824c4ba C13=357be978 A1=27f8dcc9 A2=9f840942 A3=363b61e8 A4=b8807070 A5=ae65bdb5 A6=4c589223 A7=5eed11e5
xu2025npus status=read tldr=f0bda68b related=5a49af5f limitations=74d921e0 experiments=d789759b C1=8ea0f70c C2=5ccfb222 C3=ad672c81 C4=41e30e90 C5=74704c82 C6=17b2723b C7=f8410dfe C8=9ddc732a C9=3290230c C10=87b20c20 C11=508e9a94 C12=cf4cd270 C13=12848da4 C14=5b3bee38 C15=6d41d232 C16=c7efea83 C17=0e402f34 C18=95301842 C19=899bcc5c C20=53b6bf7d C21=93475ab3 C22=019ea640 C23=c1da9138 C24=7d6bac62 C25=d416bddf C26=022f102e C27=574b2ec1 A1=d689e229 A2=bcdf9365 A3=e90a6be8 A4=bf13b66d A5=de765f19 A6=2dd52a94 A7=b6737000 A8=c906ae89 A9=20e05318 A10=0c47a926
query "latency on mobile phone imagenet top-1 accuracy": cai2019proxylessnas howard2019mobilenetv3 hu2018squeeze jacob2018quantization li2022efficientformer qin2024mobilenetv4 sandler2018mobilenetv2 tan2019efficientnet tan2019mnasnet vasu2023mobileone wu2019fbnet xu2025npus yang2018netadapt
query "flops do not predict latency": cai2019proxylessnas dehghani2022misnomer ding2021repvgg dollar2021scaling gladstone2026energy huang2022masked lee2019gpus li2022efficientformer ma2018shufflenet radosavovic2020designing sun2020mobilebert tan2019efficientnet tan2019mnasnet vasu2023mobileone wu2019fbnet zhang2018shufflenet
query "npu dsp mobile gpu latency benchmark": ignatov2019benchmark krishnamoorthi2018quantizing lee2019gpus li2022efficientformer qin2024mobilenetv4 reddi2022mlperf wu2019edge wu2019fbnet xu2025npus
query "gpu inference latency throughput imagenet accuracy": bolya2023merging cai2019proxylessnas choudhury2024runlength dollar2021scaling gu2024mamba jacob2018quantization lee2019gpus li2022efficientformer liu2022convnet qin2024mobilenetv4 reddi2022mlperf tan2021efficientnetv2 wu2019edge yang2018netadapt zhao2026causal
query "recurrent sequence model linear attention state space efficient inference": bulatov2022recurrent chen2021embeddings cherepanov2026recurrent choudhury2024runlength delfosse2023continuity gu2022efficiently gu2024mamba hochreiter1997long hutchins2022block kapturowski2019recurrent radosavovic2020designing vaswani2017attention
query "impala resnet encoder atari agent network size": delfosse2025intelligence espeholt2018impala hessel2019popart kapturowski2019recurrent kumar2023diverse lee2022multigame samsami2024mastering schwarzer2021pretraining tuyls2024scaling
query "efficient architecture accuracy latency tradeoff": cai2019proxylessnas dehghani2022misnomer espeholt2018impala howard2017mobilenets howard2019mobilenetv3 jacob2018quantization liu2019rethinking ni2023decoupling sandler2018mobilenetv2 tan2019efficientnet tan2019mnasnet wu2019fbnet xu2025npus yang2018netadapt
query "mamba throughput inference faster than transformer": bolya2023merging choudhury2024runlength deng2023implicit gu2024mamba lee2019gpus liu2022convnet tan2021efficientnetv2 wang2020minilm
-->

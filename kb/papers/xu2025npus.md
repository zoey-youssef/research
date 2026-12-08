---
id: xu2025npus
title: "Fast On-device LLM Inference with NPUs"
authors: [Daliang Xu, Hao Zhang, Liming Yang, Ruiqi Liu, Gang Huang, Mengwei Xu, Xuanzhe Liu]
year: 2025
venue: ASPLOS 2025
url: https://arxiv.org/abs/2407.05858
arxiv: 2407.05858
doi: 10.1145/3669940.3707239
pdf_sha256: 54693eb89057fc3b39e91129469b62b0c427b7bb0789d750cb1bd2999bec27a3
tags: [on-device-llm, npu, qnn, hexagon, quantization, llm-inference, mobile-latency]
area: distillation-compression
area2:
status: read
read: 2026-12-08
---

# Fast On-device LLM Inference with NPUs

## TL;DR

llm.npu runs LLM prefill on a phone's Hexagon NPU with fixed-size chunk graphs, float handling of
rare activation outliers on the CPU, and out-of-order subgraph scheduling. On two Snapdragon phones
it beats baselines 22.4× on prefill speed and 30.7× on energy; ~1% under fp16 accuracy (likely off-device).

## Problem

On phones, prompt processing (prefill) dominates LLM latency for tasks with long prompts and short
answers, and mobile CPUs and GPUs lack the parallelism (Sec. 1, Sec. 2.1, pp. 2-3). NPUs offer fast
int8 matrix multiplication but take only static shapes, can't do per-group quantised MatMul and are
weak at float, and no engine ran LLMs on them (Sec. 2.2-2.3, pp. 4-5).

## Method

### Setup

- Decoder-only transformer LLMs: Qwen1.5-1.8B, Gemma-2B, Phi-2-2.7B, LLaMA2-Chat-7B, Mistral-7B (Sec. 4.1, p.
  9).
- Phones: Redmi K70 Pro (Snapdragon 8 Gen 3, 24 GB) and Redmi K60 Pro (8 Gen 2, 16 GB), Android 13 (Sec. 4.1,
  p. 9). Fig. 4 and Fig. 8 use a Xiaomi 14 (pp. 5, 7).
- Speed workloads: LongBench (2wikimqa, TriviaQA), DroidTask, Persona-Chat; accuracy: LAMBADA, HellaSwag,
  WinoGrande, OpenBookQA, MMLU (Sec. 4.1, p. 9).

### Architecture and sizes

- Built on MLLM and Qualcomm's QNN software kit, about 10K lines of C/C++ and assembly; adds KVCache, SiLU,
  RMSNorm and rotary-embedding operators; shared buffers between processors; decode runs on MLLM's CPU backend
  (Sec. 4, p. 9).
- Prompt split into fixed chunks (default 256 tokens) processed causally; operators whose shape depends only
  on chunk length (linear, LayerNorm) form shared subgraphs, attention subgraphs are built per chunk (Sec.
  3.2, p. 6).
- Weights and activations quantised to int8 per tensor (symmetric max-min) for NPU MatMul; activation values
  beyond the scale are extracted into a small float tensor, multiplied on the CPU and added back; attention
  and LayerNorm run on CPU/GPU in float (Sec. 3.1, Sec. 3.3, Eq. 1, pp. 6-7).
- A heuristic picks, among ready subgraphs, the one that most shortens NPU stalls (Sec. 3.4, Eq. 5, pp. 8-9).

### Objective

- No training. The scheduler aims to keep the NPU busy; finding the optimal order is NP-hard (Sec. 3.4, p. 8).

### Training and compute

- Offline preparation: quantisation, outlier profiling on large corpora, chunk-graph building and subgraph
  timing (Sec. 3.1, Sec. 3.4, p. 6, p. 9). Its cost is not stated.

### Design choices

- Chunked prefill instead of padding to the maximum length (C8, C9, C23).
- Per-tensor int8 with CPU outlier handling instead of per-group quantisation (C6, C10, C23).
- Pruning outliers in the 85% least important layers, to remove CPU-NPU synchronisation (C11, C21).
- Out-of-order scheduling instead of naive overlap (C12, C23).
- Tensor shapes profiled per linear layer; compute-heavy layers (feed-forward) prioritised for the NPU's
  limited memory region (C13).

## Assumptions

- A1: Phones with Qualcomm Snapdragon 8 Gen 2 or 8 Gen 3 Hexagon NPUs, QNN, Android 13 (Sec. 4, Sec. 4.1, p.
  9).
- A2: The model is a decoder-only transformer, so a prompt can be processed chunk by chunk (Sec. 3.2, p. 6).
- A3: llm.npu runs linear layers in int8 weights and activations on the NPU, float operators and outliers on
  the CPU, and decodes on the CPU (Sec. 3.1, Sec. 4, p. 6, p. 9).
- A4: Workloads where prefill dominates: prompts of hundreds to thousands of tokens and, for most of them,
  short outputs (Sec. 2.1, p. 3).
- A5: Outlier thresholds and pruned layers come from offline profiling on corpora that represent the inputs
  (reader's inference, Sec. 3.3, pp. 7-8).
- A6: Baselines' precision in the speed and energy tests, versions and thread settings are not stated, and
  PowerInfer-V2 figures are copied from its paper (Sec. 4.1, p. 9).
- A7: No other app contends for the processors; the system doesn't detect or handle contention (Sec. 4, p. 9).
- A8: Energy is estimated from the Android power_supply readings every 100 ms, on the rooted K60 Pro (Sec.
  4.1, Sec. 4.2, pp. 9-10).
- A9: The artifact appendix requires an A100 40 GB GPU server to reproduce Sec. 4.4's accuracy results, so
  Table 6's accuracies are likely computed off-device (reader's inference, App. A.1, App. A.3.2, p. 15).
- A10: llm.npu runs at its defaults, an 85% outlier-layer pruning rate and chunk length 256 (Sec. 4, p. 9).

## Claims

- C1: Against the baselines llm.npu averages 22.4× faster prefill and 30.7× energy savings, up to 32.8×
  end-to-end speed-up, and is, to the authors' knowledge, the first to exceed 1,000 prefill tokens/s on a
  billion-parameter model on phones (Snapdragon 8 Gen 2/3, QNN, NPU int8, batch not stated; the >1,000 figure
  is at a 1,024-token prompt, Fig. 14) [A1, A2, A3, A4, A6, A7, A8, A10] (Abstract, Sec. 1, Fig. 14, pp. 1-3,
  p. 10).
- C2: Prefill is 88.3-98.8% of end-to-end latency with llama.cpp on a mobile CPU and 54.2-91.7% on a mobile
  GPU, with TFLite as the "simulation engine", for UI automation, context QA and chat summary (DroidTask,
  LongBench, Persona-Chat), and its share grows with prompt length (phone, precision, batch and the figure's
  per-bar lengths not stated) [A4] (Sec. 2.1, Fig. 1, pp. 3-4).
- C3: Qwen1.5-1.8B on llama.cpp mobile CPU averages 8.1 s per UI-automation step (DroidTask: 505-827 prompt
  tokens, about 3.5 output), 21.7 s per automated email reply (LongBench: 1,168-1,835, about 7.9 output) and
  8.4 s per chat summary (Persona-Chat: 488-584, about 44 output) (phone, precision and batch not stated) [A4]
  (Sec. 2.1, p. 3).
- C4: MatMul on the Redmi K70 Pro, ms for NPU int8 / CPU int8 / GPU fp16 / NPU fp16 (runtime and batch not
  stated), by A × B shape: 64×2048 × 2048×2048: 0.9 / 4.2 / 1.7 / 252; ×8192: 1.5 / 6.8 / 4.8 / 986; ×11008:
  2.0 / 11.6 / 6.9 / 1207; 32×4096 × 4096×4096: 1.7 / 7.5 / 3.1 / 1054; ×8192: 2.9 / 13.1 / 7.7 / 2009;
  ×11008: 4.1 / 19.6 / 10.4 / 3112. So NPU fp16 is up to 159× slower than CPU int8 [A1] (Table 3, Sec. 2.2, p.
  4).
- C5: On QNN, preparing an LLM graph costs far more than running it: Qwen1.5-1.8B build 450 ms, optimise 3.30
  s, execute 149 ms; Gemma-2B build 360 ms, optimise 11.54 s, execute 108 ms (phone, precision, batch and
  sequence length not stated), so rebuilding for each prompt length gives no benefit and is often slower than
  the CPU [A1] (Fig. 2, Sec. 2.3, pp. 4-5).
- C6: Mobile NPUs from Qualcomm, Google and Huawei don't support per-group quantised MatMul (MediaTek: no
  public documentation), so K-Quant and AWQ, split into sub-MatMuls with float sums, make prefill 8.1-10.7×
  slower than per-tensor quantisation (Xiaomi 14, QNN; operand precision, batch and sequence length not
  stated) [A1] (Table 2, Fig. 4, Sec. 2.3, pp. 4-5).
- C7: Per-tensor SmoothQuant loses accuracy: 3.9% and 8.4% drops on HellaSwag for LLaMA-2-7B and Qwen1.5-1.8B
  (model precision and setup not stated; Fig. 4 shows HellaSwag accuracy of these methods on a Xiaomi 14 with
  QNN; Table 6 gives other drops, see Limitations) [] (Sec. 2.3, Fig. 4, p. 5).
- C8: In Qwen1.5-1.8B 120 of 144 subgraphs can be shared across chunks, cutting chunk-graph memory by up to
  75% (7.2 GB) at prompt 1,024 and chunk 256 (phone, precision and batch not stated) [A2] (Sec. 3.2, p. 6).
- C9: On the Xiaomi 14, per-token latency of query-key-value linears and feed-forward layers is lowest at a
  chunk length of 256 for Qwen1.5-1.8B and Gemma-2B (QNN NPU; precision and batch not stated), which llm.npu
  adopts; the authors say other NPUs need their own profiling [A1, A7] (Sec. 3.2, Fig. 8, pp. 6-7).
- C10: Activation outliers are sparse: about 5-15 channels, 0.1-0.3% of channels per layer (Qwen1.5-1.8B on
  wikitext at length 2,048), and under 3% of channel positions account for over 80% of outliers (Qwen1.5-1.8B
  and LLaMA-2-7B) [A5] (Fig. 10, Fig. 11, Sec. 3.3, pp. 7-8).
- C11: Keeping only hot-channel weights in CPU memory cuts shadow-execution memory by 34.3% with negligible
  latency; without pruning, CPU-NPU synchronisation costs 29.7% of end-to-end latency and 20.1% of energy on
  Qwen1.5-1.8B (phone, precision, batch and length not stated); outliers in most layers can be removed with
  little accuracy loss [A3, A5] (Sec. 3.3, Fig. 12, pp. 7-8).
- C12: Naively overlapping CPU and NPU subgraphs leaves large bubbles, 37% of the critical path (schematic;
  model, prompt length, phone, precision and batch not stated) [A3, A7] (Sec. 3.4, Fig. 13, pp. 8-9).
- C13: Tensor shape matters on the NPU: the same linear layer takes 1.62× less time with a 32×32×2048 input
  than 1024×1×2048; the Hexagon NPU can address only about 4 GB, which can be less than the weights (phone,
  precision and batch not stated) [A1] (Sec. 4, p. 9).
- C14: llm.npu prefill, tokens/s at 64 / 256 / 1,024-token prompts (LongBench 2wikimqa, QNN NPU int8 plus CPU
  float, batch not stated), Redmi K70 Pro: Gemma-2B 220 / 420 / 769; Phi-2 155 / 286 / 549; Qwen1.5-1.8B 333 /
  564 / 1106; LLaMA-2-7B 106 / 186 / 362; Mistral-7B 86 / 160 / 286. Redmi K60 Pro: 239 / 425 / 694; 162 / 276
  / 495; 349 / 518 / 1123; 102 / 190 / 384; 87 / 169 / 298 [A1, A2, A3, A7, A10] (Fig. 14, Sec. 4.2, p. 10).
- C15: Baseline prefill tokens/s on the Redmi K70 Pro at 64 / 256 / 1,024 tokens (precision and batch not
  stated): llama.cpp CPU Gemma 46/45/42, Phi-2 33/32/28, Qwen 68/65/57, LLaMA2-7B 14/13/12, Mistral 12/12/10;
  MLC-LLM GPU 13/19/19, 14/17/17, 21/32/33, 8/9/8, 6/6/7; TFLite GPU Gemma 148/322/604, Phi-2 104/196/234; MNN
  CPU Qwen 197/202/151, LLaMA2-7B 40 at 1,024; PowerInfer-V2 NPU LLaMA2-7B 74 at 256 and 68 at 1,024, Mistral
  88 and 87. Missing combinations are unsupported [A1, A6, A7, A10] (Fig. 14, p. 10).
- C16: Baseline prefill tokens/s on the Redmi K60 Pro at 64 / 256 / 1,024 tokens (precision and batch not
  stated): llama.cpp CPU Gemma 39/35/32, Phi-2 26/25/22, Qwen 55/52/45, LLaMA2-7B 10/10/9, Mistral 10/9/8;
  MLC-LLM GPU 12/16/11, 12/14/13, 19/24/19, 7/7/7, 5/5/4; TFLite GPU Gemma 106/312/537, Phi-2 74/167/191; MNN
  CPU Qwen 197/202/151, LLaMA2-7B 40 at 1,024; PowerInfer-V2 NPU LLaMA2-7B 74 and 68 at 256 and 1,024, Mistral
  88 and 87 [A1, A6, A7, A10] (Fig. 14, p. 10).
- C17: At 1,024 tokens llm.npu cuts prefill latency by 18.17-38.4× (llama.cpp CPU), 7.3× (MNN CPU), 32.5-43.6×
  (MLC GPU) and 1.27-2.34× (TFLite GPU) on the K70 Pro, 21.3-41.3×, 7.43×, 37.2-69.3× and 1.3-2.6× on the K60
  Pro, and 3.28-5.32× and 3.4-5.6× against PowerInfer-V2 NPU; gains are much smaller at 64 tokens, where
  padding limits scheduling (NPU int8; batch and baseline precision not stated) [A1, A2, A3, A6, A7, A10]
  (Sec. 4.2, p. 10).
- C18: Prefill energy on the K60 Pro, joules at 64 / 256 / 1,024 tokens, llm.npu (int8 NPU, batch not stated):
  Gemma 0.3/0.7/1.6, Phi-2 0.4/1.0/2.1, Qwen 0.2/0.5/0.9, LLaMA2-7B 0.8/1.7/3.3, Mistral 0.9/1.9/4.3;
  llama.cpp CPU: 3.1/14/58, 4.7/19/89, 2.5/10.7/50, 10.6/44.6/197, 13/56/245; MLC GPU: 5.3/16/97, 5.4/18/75,
  2.4/7.8/39, 8.1/32/135, 10/41/196; TFLite GPU: Gemma 1.0/1.3/3.0, Phi-2 1.5/2.7/9.3 (baseline precision not
  stated) [A1, A2, A3, A6, A7, A8, A10] (Fig. 15, p. 10).
- C19: End-to-end seconds (prefill, decode) on the K70 Pro with llm.npu (NPU int8 prefill, CPU decode, batch
  not stated), LongBench 2wikimqa (1,451-1,672 tokens, 2-4 out): Qwen 1.7 (1.49, 0.24), Gemma 1.9 (1.68,
  0.25), Phi-2 3.1 (2.79, 0.34), LLaMA2-7B 5.3 (4.62, 0.70), Mistral 5.5 (4.61, 0.87); TriviaQA (1,511-1,787,
  5-11 out): 2.0, 2.2, 3.6, 6.2, 6.4; DroidTask (656-827, 1-5 out): 1.4, 1.2, 3.1, 4.8, 4.9; DroidTask
  (505-645, 3-5 out): 1.1, 0.9, 2.4, 3.6, 3.8; Persona-Chat (488-584, 35-57 out): 6.72, 4.2, 5.1, 11.2, 13.2
  [A1, A2, A3, A4, A7, A10] (Table 5, p. 11).
- C20: Geometric-mean end-to-end speed-up of llm.npu on the K70 Pro over MLC GPU / llama.cpp CPU / MNN CPU /
  PowerInfer-V2 NPU / TFLite GPU (precision of baselines and batch not stated): 2wikimqa 34.7 / 21.8 / 4.8 /
  3.7 / 1.7×; TriviaQA 31.0 / 19.6 / 4.4 / 3.4 / 1.6×; DroidTask long 20.2 / 10.8 / 2.4 / 2.4 / 1.7×;
  DroidTask short 19.7 / 10.5 / 2.5 / 2.3 / 1.7×; Persona-Chat 10.5 / 3.5 / 3.1 / 1.1 / 1.1×, the last
  smallest because of its longer outputs and CPU decoding [A1, A2, A3, A4, A6, A7, A10] (Table 5, Sec. 4.3,
  pp. 11-12).
- C21: Pruning more outlier layers trades accuracy for prefill speed on the K70 Pro (NPU int8, batch and
  prompt length not stated): at 0% pruning Qwen 71.3% (LAMBADA) at 156 tokens/s and Gemma 59.6% at 102; at 80%
  Qwen 42.2% at 544 and Gemma 57.4% at 285; at 100% Qwen 8.1% at 596 and Gemma 41.9% at 345 [A1, A2, A3, A5,
  A7] (Sec. 4.4, Fig. 16, p. 12).
- C22: Average accuracy change from fp16 over five models, SmoothQuant / LLM.int8() / K-Quant / llm.npu:
  LAMBADA -14.9 / 0 / -31.3 / -1.2%; HellaSwag -5.7 / -0.1 / -0.8 / -0.0%; WinoGrande -7.4 / +0.3 / +0.7 /
  -0.1%; OpenBookQA -7.6 / -0.3 / -1.1 / -0.5%; MMLU -5.1 / -0.3 / -0.7 / +0.2%. llm.npu's worst single cell
  is -4.7 (Phi-2, LAMBADA); the pruning rate behind this table is not stated [A3, A5, A9, A10] (Table 6, Sec.
  4.4, p. 12).
- C23: Ablation at a 512-token prompt, prefill tokens/s for CPU (llama.cpp) / naive NPU / + chunk graphs / +
  outlier handling / + out-of-order: Gemma-2B 46 / 18 / 91 / 355 / 420; Qwen 65 / 25 / 37 / 395 / 569;
  LLaMA2-7B 13 / 5 / 15 / 133 / 186 (phone, precision and batch not stated), so naive offloading is 2.55-2.68×
  slower than the CPU [A2, A3, A7, A10] (Fig. 19, Sec. 4.7, p. 13).
- C24: Memory at a 512-token prompt on the K60 Pro, GB for llama.cpp CPU / TFLite GPU / TFLite CPU / llm.npu:
  Gemma-2B 2.8 / 3.1 / 3.1 / 3.7; Phi-2 3.8 / 3.9 / 4.1 / 4.1 (int8-weight baselines, batch not stated);
  llm.npu uses up to 1.32× more, its outlier weights being 0.6-1% of the total [A1, A3, A10] (Fig. 17, Sec.
  4.5, p. 13).
- C25: In a simulation (not an implementation) with TFLite as GPU backend, Gemma-2B on the K70 Pro, GPU-NPU
  coordination gives the same prefill speed as CPU-NPU (148 / 322 / 604 tokens/s at 64 / 256 / 1,024) but
  80-90 ms lower end-to-end latency from faster GPU decoding (precision and batch not stated) [A1, A2, A3, A7]
  (Sec. 4.6, Fig. 18, p. 13).
- C26: Prefill energy savings on the Redmi K60 Pro (llm.npu int8 NPU; baseline precision and batch not stated;
  LongBench 2wikimqa): at 1,024 tokens 35.63-59.52× over llama.cpp CPU, 35.21-59.25× over MLC GPU and
  1.85-4.32× over TFLite GPU; at 64 tokens 10.38-14.12×, 10.38-17.79× and 3.22-3.67×; the conclusion gives up
  to 59.5× [A1, A2, A3, A6, A7, A8, A10] (Sec. 4.2, Sec. 7, p. 10, p. 14).
- C27: During prefill the NPU is the critical path: for Qwen1.5-1.8B at a 256-token prompt NPU execution takes
  315 ms, about twice the CPU's (phone, precision and batch not stated) [A1, A3, A7] (Sec. 3.4, p. 9).

## Implementation notes

- Outlier split: x is clipped to [-127, 128] times the scale s for the NPU; the multiple of 128 beyond it goes to the CPU (source: Eq. 1, p. 7).
- Layer outlier importance is the largest outlier over the scale s; the least important 85% of layers drop their outliers (source: Sec. 3.3, Sec. 4, pp. 8-9).
- Scheduler score C: for a CPU/GPU subgraph, the total time of the NPU subgraphs it unblocks; for an NPU subgraph, minus that total; run the highest (source: Eq. 5, p. 9).
- A processor runs one subgraph at a time; cross-chunk dependencies exist for attention, intra-chunk ones for the rest (source: Eq. 2-4, p. 8).
- Code (source: Sec. 1, App. A, p. 3, p. 15): https://github.com/UbiquitousLearning/mllm and https://doi.org/10.5281/zenodo.14392760, not read.
- Artifact appendix: accuracy evaluation needs an A100 40 GB server; performance needs a 24 GB K70 Pro (source: App. A, p. 15).

## Limitations / open questions

- Only prefill is accelerated; decoding runs on the CPU, and GPU decoding is only simulated (Sec. 4.6, Sec. 5, pp. 13-14).
- No contention or thermal handling; the memory overhead comes from MLLM and QNN activation buffers (Sec. 4, Sec. 4.5, p. 9, p. 13).
- Baselines support only some of the models; PowerInfer-V2 numbers aren't re-measured (Sec. 4.1, p. 9).
- Inconsistency: Sec. 1 names the devices Xiaomi 14 and Redmi K60 Pro, Sec. 4.1 the K70 Pro and K60 Pro (pp. 3, 9).
- Inconsistency: Sec. 1 gives the CPU-baseline speed-up at 1,024 tokens as 7.3-18.4×, Sec. 4.2 gives 18.17-38.4× for llama.cpp (pp. 3, 10).
- Inconsistency: the Fig. 18 "CPU-NPU" speeds (148/322/604) equal Fig. 14's TFLite-GPU Gemma speeds on the K70 Pro, not llm.npu's 220/420/769 (pp. 10, 13).
- Inconsistency: Sec. 4.3 gives the LongBench speed-ups as 23.0-46.2× over llama.cpp and 16.5-36.4× over MLC, while Table 5's geometric means put MLC (31-35×) above llama.cpp (20-22×) (pp. 10-11).
- Inconsistency: Table 6 labels the model Gemma2-2B, elsewhere it is Gemma-2B (pp. 9, 12).
- Inconsistency: Sec. 4.4 says up to 70.9 points over K-Quant; the largest Table 6 gap found is 70.7 (86.3 vs 15.6) (p. 12).
- Inconsistency: Sec. 4.4 quotes Qwen LAMBADA 42.2% at 80% pruning, but Fig. 16a plots HellaSwag and WinoGrande for Qwen (p. 12).
- Sec. 4.7 gives outlier handling as 3.91-8.68×; Fig. 19's Qwen bars (37 to 395) give about 10.7× (p. 13).
- Inconsistency: Sec. 2.3 gives SmoothQuant's HellaSwag drop as 3.9% (LLaMA-2-7B) and 8.4% (Qwen1.5-1.8B), while Table 6 has 52.8 to 44.4 (8.4 points) and 43.8 to 40.9 (2.9 points) (p. 5, p. 12).
- The paper doesn't show that Table 6's accuracy and Fig. 14's speeds were measured at the same pruning rate (Sec. 4, Sec. 4.4, p. 9, p. 12).
- Open question: MNN and PowerInfer-V2 speeds are identical on both phones in Fig. 14; were they measured on each?
- Open question: llm.npu is sometimes faster on the older 8 Gen 2 phone than on the 8 Gen 3 one (Fig. 14); the paper doesn't explain it.

## Related

- related [[qin2024mobilenetv4]]: also finds that what runs fast depends on operator support and memory access on each mobile accelerator, there for small vision models.
- related [[ignatov2019benchmark]]: earlier int8 and float timings on phone DSPs and NPUs ([[ignatov2019benchmark#C3]]); this paper shows LLM prefill needs int8 NPU execution (C4).
- related [[lee2019gpus]]: running networks on mobile GPUs, the other accelerator llm.npu compares against.
- related [[wu2019edge]]: reports DSP gains shrinking for memory-bound layers ([[wu2019edge#C16]]).
- related [[jacob2018quantization]]: integer-only int8 inference, also noting that outlier values hurt post-training quantisation ([[jacob2018quantization#C1]]).
- related [[krishnamoorthi2018quantizing]]: per-tensor weight quantisation losing badly to per-channel on small CNNs ([[krishnamoorthi2018quantizing#C2]]), a CNN analogue of the accuracy gap in C7.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

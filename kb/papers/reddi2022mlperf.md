---
id: reddi2022mlperf
title: MLPerf Mobile Inference Benchmark
authors: [Vijay Janapa Reddi, David Kanter, Peter Mattson, Jared Duke, Thai Nguyen, Ramesh Chukka, Ken Shiring, Koan-Sin Tan, Mark Charlebois, William Chou, Mostafa El-Khamy, Jungwook Hong, Tom St. John, Cindy Trinh, Michael Buch, Mark Mazumder, Relja Markovic, Thomas Atta, Fatih Cakir, Masoud Charkhabi, Xiaodong Chen, Cheng-Ming Chiang, Dave Dexter, Terry Heo, Guenther Schmuelling, Maryam Shabani, Dylan Zika]
year: 2022
venue: MLSys 2022 (arXiv v4 read)
url: https://arxiv.org/abs/2012.02328
arxiv: 2012.02328
doi:
pdf_sha256: 078ebeae4f86ee83280edf061704a646ac9c811d94ad82500b635ae2d279b6c1
tags: [benchmark, on-device, mobile-hardware, neural-processing-unit, digital-signal-processor, mobile-gpu, latency, throughput, quantization, reproducibility]
area: distillation-compression
area2: representation-learning
status: read
read: 2026-12-05
---

# MLPerf Mobile Inference Benchmark

<!-- Copy read: arXiv v4, printed as "Proceedings of the 5th MLSys Conference" (18 pages: main
text pp. 1-10, references pp. 11-13, App. A-F pp. 14-18; all read). Licence: CC BY 4.0 (abstract
page). Author names as printed on the PDF (the arXiv listing spells two differently). -->

## TL;DR

An audited, open phone inference benchmark: four tasks, fixed quality targets and run rules, with
vendor backends. Over two rounds (about six months) task latency improved about 2x, up to 12.7x;
no chip won every task, and vendors used different numerics, frameworks and accelerators.

## Problem

Phone ML performance depends on the whole stack (chips, numerics, vendor SDKs, OS delegates, OEM
update cycles), so it is hard to compare fairly; the paper argues existing mobile benchmarks lack
quality targets, transparency, vendor backends or audits (Sec. 1, p. 1, Sec. 2, pp. 2-4).

## Method

- Suite (Table 1, p. 5): image classification (MobileNetEdgeTPU, 4M params, ImageNet 224²,
  98% of FP32); detection (v0.7 SSD-MobileNet v2, 17M, COCO 300², 93%; v1.0 MobileDet-SSD, 4M,
  320², 95%); segmentation (DeepLab v3+ with MobileNet v2, 2M, ADE20K 512², 32 classes, 97%);
  question answering (MobileBERT, 25M, sequence length 384, mini SQuAD v1.1 dev, 93%).
- LoadGen issues queries (Sec. 4, pp. 5-6). Single stream: one sample at a time, reports 90th
  percentile latency over at least 1,024 samples and 60 s. Offline: 24,576 samples in one burst,
  reports average throughput (Sec. 6.1, p. 7). Pre- and post-processing and other CPU work are
  not measured (Sec. 7.2, p. 9).
- Run rules (Sec. 6.1, p. 7): room 20-25 °C, air gap recommended, 0-5 min cooldown between
  tests (10 min between suite repeats recommended), battery powered.
- Model rules (Sec. 5.1, pp. 6-7): start from the frozen FP32 graphs; no channel or filter
  pruning or weight skipping; post-training quantisation with an approved calibration set
  (typically 500 samples); no submitter retraining, though the organisers supply some QAT INT8
  models.
- Audit (Sec. 6.2, p. 8): commercially available devices; logs, models and code reviewed; the
  auditor rebuilds the app on a factory-reset device and must be within 5% of the submitted
  numbers.

## Assumptions

- A1: Results are vendor submissions, each optimised by its submitter with its own backend and
  chosen numerics (Sec. 3.3, p. 5, Sec. 5, p. 6)
- A2: Latency and throughput are measured under the v0.7/v1.0 run rules and quality targets, on
  the benchmark's models (Table 1, p. 5, Sec. 6.1, p. 7)
- A3: Each chip figure comes from the device and software release the vendor submitted; the paper
  names SoCs, not phone models (reader's inference, Sec. 7.1, p. 8)

## Claims

- C1: Between v0.7 and v1.0 (about six months) latency improved about 2x on average; per-task
  averages are classification 2.2x, detection 2.3x, segmentation 5.2x, NLP
  1.8x [A1, A2, A3] (Sec. 7.1, p. 8, Fig. 6)
- C2: Per chip (classification / detection / segmentation / NLP): Dimensity 1100 over 820
  1.7/1.3/1.9/2.3x; Snapdragon 888 over 865+ 3.6/3.0/4.8/1.3x; Exynos 2100 over 990
  2.4/3.6/12.7/1.7x; Core i7-11375H over 1165G7 1.1/1.1/1.3/2.0x [A1, A2, A3] (Fig. 6, p. 8)
- C3: The Exynos 2100's 12.7x segmentation gain is attributed to hardware more than 2x better and
  a software uplift of 6x (scheduling that cuts data transfer between IP blocks)
  [A1, A3] (Sec. 7.1, p. 8, App. C, p. 14)
- C4: v0.7 single-stream latency (ms), Dimensity 820 / Exynos 990 / Snapdragon 865+:
  classification 2.96/2.95/4.02; detection 5.21/not labelled/7.5; segmentation
  29.75/66.38/29.84; NLP 259.89/123.7/158.95 [A1, A2, A3] (Fig. 7, p. 9)
- C5: v0.7 throughput plotted with them (same order): classification 337.84/338.98/248.76 fps;
  detection 191.94/105.6/133.33 fps; segmentation 33.61/15.06/33.51 fps; NLP 3.85/8.08/6.29
  samples/s [A1, A2, A3] (Fig. 7, p. 9)
- C6: Offline classification throughput: Exynos 674.4 fps, Snapdragon 605.37 fps; not every
  submitter ran offline [A1, A2, A3] (Sec. 7.2, p. 8)
- C7: No chip dominates: MediaTek leads detection and segmentation throughput, Samsung classification and
  NLP, Qualcomm is competitive in segmentation and NLP [A1, A2, A3] (Sec. 7.2, p. 8, Fig. 7)
- C8: v0.7 phone paths (Table 2): Dimensity 820 UINT8 via NNAPI neuron-ann on the APU for vision;
  Exynos 990 INT8 via ENN on NPU+CPU (classification, detection) and NPU+GPU (segmentation);
  Snapdragon 865+ UINT8 via SNPE on the HTA, with HTA+HVX offline; all three run NLP in FP16 on
  the GPU [A1, A2] (Table 2, p. 10)
- C9: Offline submissions use several accelerators concurrently (NPU+CPU, HTA+HVX, CPU+GPU on
  the laptop); this is uncommon in single stream because managing them can quickly become a
  bottleneck [A1] (Sec. 7.3, p. 9)
- C10: On Dimensity 1100, the Neuron delegate against NNAPI: classification 2.23 against 2.48 ms
  (10.08%), detection 4.77 against 5.05 (5.54%), segmentation 20.02 against 20.56 (2.70%);
  attributed to NNAPI not fully supporting the dual MDLA [A2] (Sec. 7.4, p. 9, Table 3, p. 10)
- C11: Citing Buch et al., a general framework such as NNAPI can be 10% slower than a vendor
  backend, or 7x slower where operator support is buggy [] (Sec. 1, p. 2, App. D, p. 15)
- C12: Nearly all phone submissions use proprietary vendor frameworks; vision runs in INT8, while
  NLP uses FP16 because most AI engines lack efficient non-vision support
  [A1] (Sec. 7.4, p. 9, Sec. 7.5, p. 9)
- C13: Laptop (Core i7-1165G7) submissions use INT8 throughout via OpenVINO; classification and
  detection run on the CPU, segmentation and NLP on the integrated
  GPU [A1] (Sec. 7.4, p. 9, Table 2, p. 10)
- C14: Of nine other mobile benchmarks compared on five requirements (system level, quality
  target, open source, many backends, industry driven and audited), each misses at least one, and
  none but MLPerf Mobile meets the quality-target or audit ones [] (Table 4, p. 10)
- C15: All quality targets are described as above 93% of FP32; the paper says GeekBenchML times
  int8 models at 52% (detection) and 81% (classification) of FP32
  accuracy [] (Sec. 8, p. 10, App. D, p. 15, App. D, p. 16)
- C16: Submitted latencies and throughputs are reproduced by an independent auditor to within 5%
  to be valid [A2] (Sec. 6.2, p. 8)

## Implementation notes

- Open-source app and backends: github.com/mlcommons/mobile_app_open (branch android-v2),
  archived at doi 10.5281/zenodo.6416132; Android 10+ (source: App. F.1, p. 17, p. 18)
- Reference implementation is TFLite with optional NNAPI and GPU delegates, and is called poorly
  optimised; vendors replace the backend with SNPE, ENN or an NNAPI driver (source: Sec. 3.3,
  p. 5, Sec. 4.1, p. 6)
- Vendor TOPS quoted: Hexagon 698 (865+) 15, Hexagon 780 (888) 26 (source: App. C, p. 14,
  p. 15)
- Fig. 7's throughputs equal 1000 / latency (e.g. 1000 / 2.96 = 337.8), so they are the
  reciprocal of single-stream latency, not offline throughput; by that rule Samsung's unlabelled
  detection latency is about 9.47 ms (source: assumption, reader's arithmetic on Fig. 7)
- Detection latencies of v0.7 (SSD-MobileNet v2) and v1.0 (MobileDet) are for different models,
  so Fig. 6's detection ratios mix a model change with chip and software changes (source:
  Table 1, p. 5; the inference is the reader's)

## Limitations / open questions

- Power is not measured; the authors say most phone chips are capped at 3 W TDP
  (App. E, p. 17)
- Only inference calls are timed, not end-to-end latency; iOS is future work (App. E, p. 17)
- Internal inconsistency: the abstract says offline throughput improved 3x in six months; no
  body result shows it (Abstract, p. 1)
- Internal inconsistency: Sec. 4.2 stops single stream at 1,024 samples "or" 60 s, Sec. 6.1
  requires at least 1,024 samples and 60 s (p. 6, p. 7)
- Internal inconsistency: Table 3's improvement column divides by the NNAPI time for the first
  two tasks (10.08%, 5.54%) and by the Neuron time for the third (2.70%; 2.63% the other way)
  (Table 3, p. 10)
- Reader's observation: MediaTek's segmentation lead (33.61 against 33.51 fps) and Samsung's
  classification lead (338.98 against 337.84) are within the 5% audit tolerance (Fig. 7, p. 9)
- The 93% targets are not "above 93%" (Table 1, p. 5, Sec. 8, p. 10)
- Reader's observation: ignatov2019benchmark describes an L1 output-error check that penalises
  runtime (with no minimum target described) and a separate open-source desktop build, which
  Table 4's ✗ marks on quality target and open source do not mention
  (Table 4, p. 10; ignatov2019benchmark Sec. 4.1, p. 10, Sec. 4.2, p. 11, Sec. 4.4, p. 11)
- Reader's observation: no per-model operation or activation counts, so the times can't be
  related to FLOPs.

## Related

- related [[ignatov2019benchmark]]: AI Benchmark, which Table 4 marks as missing the
  quality-target, open-source, many-backends and audit requirements.
- uses [[sun2020mobilebert]]: MobileBERT is the language reference model.
- uses [[sandler2018mobilenetv2]]: backbone of the v0.7 detector and the segmenter.
- related [[wu2019edge]]: found mobile accelerators barely used in 2018; here vendor-tuned
  accelerator paths are timed.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

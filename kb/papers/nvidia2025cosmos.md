---
id: nvidia2025cosmos
title: "Cosmos World Foundation Model Platform for Physical AI"
authors: [NVIDIA, Niket Agarwal, Arslan Ali, Maciej Bala, Yogesh Balaji, Erik Barker, Tiffany Cai, Prithvijit Chattopadhyay, Yongxin Chen, Yin Cui, Yifan Ding, Daniel Dworakowski, Jiaojiao Fan, Michele Fenzi, Francesco Ferroni, Sanja Fidler, Dieter Fox, Songwei Ge, Yunhao Ge, Jinwei Gu, Siddharth Gururani, Ethan He, Jiahui Huang, Jacob Huffman, Pooya Jannaty, Jingyi Jin, Seung Wook Kim, Gergely Klár, Grace Lam, Shiyi Lan, Laura Leal-Taixe, Anqi Li, Zhaoshuo Li, Chen-Hsuan Lin, Tsung-Yi Lin, Huan Ling, Ming-Yu Liu, Xian Liu, Alice Luo, Qianli Ma, Hanzi Mao, Kaichun Mo, Arsalan Mousavian, Seungjun Nah, Sriharsha Niverty, David Page, Despoina Paschalidou, Zeeshan Patel, Lindsey Pavao, Morteza Ramezanali, Fitsum Reda, Xiaowei Ren, Vasanth Rao Naik Sabavat, Ed Schmerling, Stella Shi, Bartosz Stefaniak, Shitao Tang, Lyne Tchapmi, Przemek Tredak, Wei-Cheng Tseng, Jibin Varghese, Hao Wang, Haoxiang Wang, Heng Wang, Ting-Chun Wang, Fangyin Wei, Xinyue Wei, Jay Zhangjie Wu, Jiashu Xu, Wei Yang, Lin Yen-Chen, Xiaohui Zeng, Yu Zeng, Jing Zhang, Qinsheng Zhang, Yuxuan Zhang, Qingqing Zhao, Artur Zolkowski]
year: 2025
venue: arXiv preprint
url: https://arxiv.org/abs/2501.03575
arxiv: 2501.03575
doi:
pdf_sha256: 3332a4229d71813d7cc1d7ba2ce07fcda8a9dcc3c583f91ac6bafca9f7b44523
tags: [world-model, video-generation, diffusion, autoregressive, tokenizer, foundation-model, post-training, robotics, autonomous-driving]
area: world-models
area2: representation-learning
status: read
read: 2026-12-19
---

# Cosmos World Foundation Model Platform for Physical AI

## TL;DR

A platform report: video curation, causal video tokenizers, and diffusion (7B, 14B) and
autoregressive (4B to 13B) video world models, post-trained for camera, robot and driving control.
Beats the chosen baselines there, but its models still often break physics.

## Problem

Physical AI lacks large data with observations and actions; the authors propose general video world
models, pretrained on large curated video, that developers fine-tune to their own robot or vehicle
(Sec. 1, pp. 1-3).

## Method

Version read: arXiv v3 (9 Jul 2025), 75 pages; pp. 61-75 are references.

### Setup

- A world foundation model predicts future video from past video and a perturbation: text, action,
  camera pose or trajectory (Sec. 2, p. 4).
- Data: about 20M hours of raw video (proprietary and public), split into shots, filtered for
  motion, quality, overlaid text and type, captioned by a 13B VILA model and deduplicated, giving
  about 1e8 clips for pretraining and 1e7 for fine-tuning (Sec. 3, pp. 6-10). Video game footage and
  animation are filtered out (Sec. 3.3.4, p. 9).

### Architecture and sizes

- Tokenizers: causal encoder-decoder over a 2-level Haar wavelet transform; continuous (autoencoder,
  latent 16) and discrete (FSQ, 64,000 codes) at 8x8 or 16x16 per image and 4x8x8, 8x8x8, 8x16x16 per
  video; 77M to 105M parameters (Sec. 4.1, Sec. 4.2, Table 9, pp. 13-17).
- Diffusion models: DiT-style latent diffusion with cross-attention to T5-XXL text, 3D RoPE plus
  learned positions, AdaLN with LoRA; 7B (28 layers, width 4096) and 14B (36 layers, width 5120),
  Text2World then Video2World (Sec. 5.1, Table 11, pp. 19-23).
- Autoregressive models: Llama3-style next-token transformers on 8x16x16 discrete tokens, 4B and 12B
  base (16 and 40 layers), 5B and 13B with text cross-attention; a diffusion decoder, fine-tuned
  from the 7B model, sharpens their output (Sec. 5.2, Table 14, pp. 27-33).

### Objective

- Tokenizers: L1 and VGG perceptual loss, then optical-flow and Gram-matrix losses, with an
  adversarial loss in fine-tuning; no KL or commitment loss (Sec. 4.2, pp. 14-15).
- Diffusion: EDM denoising score matching with learned uncertainty weighting over noise levels
  (Eq. 5-8, p. 19); conditioning frames get augmented noise and no loss (Sec. 5.1.3, p. 23).
- Autoregressive: next-token negative log-likelihood (Eq. 9, p. 27) plus a logit z-loss at 3e-4
  (pp. 28-29).

### Training and compute

- All world models: a cluster of 10,000 H100s over three months (Sec. 5, p. 18). Diffusion trains
  progressively (512p 57 frames, then 720p 121 frames, then fine-tuning) with FSDP and context
  parallelism (Table 12, p. 22, pp. 23-24). Autoregressive trains at 640x1024 in stages of 17 and 34
  frames, then 30,000 cooling-down iterations, with tensor and sequence parallelism (pp. 29-30).

### Design choices

- Causal tokenizer, so images and video share one tokenizer (Sec. 2.2, p. 5) (C3).
- AdaLN-LoRA to cut parameters (C6); z-loss for stability, no ablation shown (p. 28).
- Medusa decoding heads, retraining only the last two layers and output layer (C8).
- Both a diffusion and an autoregressive family: diffusion for quality, autoregressive for possible
  speed (Sec. 9, p. 58).

## Assumptions

- A1: Pretraining data is curated real-world video at about 1e8 clips, with game footage and animation excluded (Sec. 3.1, Sec. 3.3.4, p. 7, p. 9).
- A2: Training compute is at the scale of thousands of H100 GPUs (Sec. 5, p. 18).
- A3: Inputs are natural photographic images and video (reader's inference, Sec. 4.3, p. 16).
- A4: 3D consistency is measured on static scenes only (Sec. 5.3.1, p. 36).
- A5: Physics alignment is measured on eight synthetic rigid-body scenario types with static cameras (Sec. 5.3.2, p. 37).
- A6: Control results come from post-training on data of the target setup, against baselines post-trained for comparison (Sec. 6, pp. 40-52).

## Claims

- C1: On ShotBench, the learned splitters TransNetV2 and AutoShot beat PySceneDetect and Panda70M (F1 on ClipShots 0.726 and 0.711 vs 0.477 and 0.513) [A3] (Table 1, pp. 7-8).
- C2: PyNvideoCodec with hardware codecs raises transcoding from 0.0574 videos/s (ffmpeg libx264, H100) to 0.3702 (L40S), about 6.5x, and FP8 TensorRT raises VILA captioning about 10x [] (Table 2, Table 3, pp. 8-10).
- C3: Continuous 4x8x8 video tokenizer (360p training) reaches DAVIS PSNR 35.85 and TokenBench PSNR 38.42 (rFVD 3.34), above CogVideoX (29.29, 32.06, rFVD 6.97) and Omni-Tokenizer [A3] (Table 5, p. 16).
- C4: The discrete 4x8x8 tokenizer has the best PSNR (32.97 DAVIS, 35.74 TokenBench), but VideoGPT at 4x4x4 has higher SSIM on both (0.850, 0.914) and lower TokenBench rFVD (13.85) [A3] (Table 6, p. 16).
- C5: Per-frame encode plus decode time on an A100 is 34.8 ms for the continuous video tokenizer against 414 (CogVideoX) and 82.9 ms (Omni), and 62.7 ms against 242 (FLUX) for images; discrete video is 51.5 against 53.2 ms [A3] (Table 9, pp. 17-18).
- C6: AdaLN-LoRA cuts the 7B diffusion model from 11B to 7B parameters (36%) with the same performance on all metrics (no table) [A1, A2] (Sec. 5.1.2, p. 21).
- C7: Larger models give richer detail and better motion (14B over 7B, 12B and 13B over 4B and 5B), shown qualitatively [A1, A2] (Fig. 12, Fig. 17, Sec. 5.1.6, Sec. 5.2.6, pp. 25-27, pp. 33-34).
- C8: Nine Medusa heads take token throughput on 8 H100s from 444.95 to 894.67 tokens/s (4B) and 303.61 to 982.77 (5B) [A2] (Table 15, p. 31).
- C9: At 320x512 with Medusa, the 4B model generates 10.08 frames/s on 8 H100s (806.61 tokens/s), i.e. real time at 10 FPS [A2, A6] (Table 17, pp. 31-32).
- C10: Autoregressive failure rates (objects appearing from below) from a single frame are 15% (4B), 7% (5B), 2% (12B) and 3% (13B), and 0 to 2% from 9 frames, over 100 manually inspected inputs [A3] (Table 18, Sec. 5.2.7, pp. 34-36).
- C11: On static RealEstate10K scenes, base models beat VideoLDM on 3D consistency (7B Text2World Sampson error 0.355 vs 0.841, pose success 62.6% vs 4.4%, PSNR 33.02 vs 26.23); 4B and 5B reach pose success of only 35.6% and 27.0% against 56.4% for real videos [A3, A4] (Table 19, pp. 36-37).
- C12: On the rigid-body benchmark, conditioning on 9 frames rather than 1 raises object IoU (7B diffusion 0.332 to 0.592, 14B 0.338 to 0.598, 4B 0.394 to 0.481), and diffusion models predict pixels better than autoregressive ones at 9 frames (PSNR 21.06 and 20.21 vs 18.13 to 18.29) [A5] (Table 20, p. 39).
- C13: Larger models do not do better on physics alignment, and all models struggle with it: objects appear, vanish or deform and gravity is violated [A5] (Sec. 5.3.2, pp. 39-40).
- C14: The camera-conditioned 7B model beats CamCo trained on the same data: pose success 82.0% vs 43.0%, rotation error 1.646 vs 8.277 degrees, FID 14.30 vs 57.49, FVD 120.49 vs 433.24 [A3, A4, A6] (Table 22, p. 43).
- C15: Raters preferred the instruction-conditioned models to VideoLDM overall on 78.3% of pairs for 7B (13.0% for VideoLDM) and 56.5% for 5B (30.4%), with 10 raters and 23 episodes [A6] (Fig. 24, Sec. 6.2.3, pp. 46-48).
- C16: For action-conditioned next-frame prediction on Bridge, the 7B and 5B models beat IRASim: PSNR 21.14 and 19.95 vs 19.13, FVD 190 and 434 vs 593 (100 episodes) [A6] (Table 23, p. 48).
- C17: Multi-view driving post-training beats VideoLDM-MultiView: FID 32.16 vs 60.84, FVD 210.23 vs 884.46, cross-view Sampson error 2.11 (2.02 with trajectory) vs 6.48, real videos 1.71 [A6] (Table 24, p. 52).
- C18: With trajectory conditioning, the front-camera trajectory error is 20.20 cm, under 7 cm above the 13.49 cm measured on real videos [A6] (Table 25, p. 52).

## Implementation notes

- Tokenizer variants: Cosmos-0.1 trains on 49 (continuous) or 17 (discrete) frames at 720p, Cosmos-Tokenize1 on 121 or 49 (source: Sec. 4.2, p. 16).
- Diffusion training scales the loss by 10, keeps FP32 and BF16 weight copies, and uses low AdamW betas (0.9, 0.99) with eps 1e-10 against loss spikes (source: Table 11, Sec. 5.1.3, pp. 21-22).
- Image and video batches alternate; video noise levels are scaled by the square root of the frame count (source: Sec. 5.1.3, pp. 21-22).
- Actions are conditioned through an MLP, into cross-attention (5B) or added to the timestep embedding (7B) (source: Sec. 6.2.2, p. 46).
- Autoregressive inference generating 32 frames on one H100 takes 31 s (4B) to 109 s (13B) without the diffusion decoder, with 29 to 77 GB of VRAM (source: Table 16, p. 32).

## Limitations / open questions

- Authors: no object permanence, inaccurate contact dynamics, inconsistent instruction following, physics violations; human evaluation of physical fidelity is hard, biased and may not track downstream metrics (Sec. 9, p. 58).
- Authors: the paper has no results for using the models in policy evaluation, initialisation, training, planning or synthetic data (Sec. 2.1, p. 5).
- Internal inconsistency: Sec. 4.3 says the tokenizers lead on all video metrics and beat prior work even at higher compression, and are 2x to 12x faster with the smallest size; Table 6 (C4), the 8x16x16 row of Table 5 (27.60 vs CogVideoX 29.29) and Table 9 (discrete video 51.5 vs 53.2 ms, 105M vs 54M) show otherwise (pp. 16-18).
- Internal inconsistency: the driving evaluation found no impossible events in 157 tracked objects, while Sec. 9 lists missing object permanence (p. 53, p. 58).
- Open question: the baselines in the control post-training are older video models; no comparison with a simulator or a latent world model is made.

## Related

- related [[vandenoord2017discrete]]: the VQ-VAE alternative to its FSQ quantiser, which needs no commitment loss (Sec. 4.2, p. 14).
- related [[yu2024tokenizer]]: a causal video tokenizer too, cited among discrete tokenizers (p. 57); the design Cosmos says it builds on is credited to MAGVIT (p. 58).
- related [[assran2025vjepa]]: compares its action-conditioned latent planner against a Cosmos video world model on Franka arms (its C9).
- related [[bruce2024genie]]: video world model from action-free video that infers latent actions; Cosmos adds actions by post-training.
- related [[alonso2024diffusion]]: diffusion world model, there used as the environment for an RL agent.
- related [[zhou2025dinowm]]: the opposite choice, predicting pretrained features and no pixels.
- related (our setting): none for direct use (untested): game footage was filtered out of the pretraining
  data, training and inference are far beyond our hardware, and real time means 10 FPS on 8 H100s.

## Experiments

<!-- kb:begin experiments -->
- none
<!-- kb:end experiments -->

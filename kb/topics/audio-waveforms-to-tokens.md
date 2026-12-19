---
id: audio-waveforms-to-tokens
title: "Audio: from waveforms to tokens"
tags: [audio, self-supervised, neural-codec, tokenizer, audio-language-model, audio-visual, game-sound, reinforcement-learning]
updated: 2026-12-19
---

# Audio: from waveforms to tokens

How models learn from sound, how codecs turn it into tokens, and what the tokens are used for. It draws on the
areas `audio-representation` and `audio-visual-agents`. Each statement about a paper's results cites the claim
(`[[id#Cn]]`); open the claim for its conditions. All of these claims come from reading the papers, and none has
been tested by us.

## Summary

- Two kinds of representation recur. Acoustic tokens (codec codes) rebuild the sound but discriminate phones
  poorly; semantic tokens (from self-supervised speech models) do the reverse [[borsos2023audiolm#C1]] and carry
  the words [[borsos2023audiolm#C4]].
- Codecs keep reaching lower bitrates on their own tests [[zeghidour2022soundstream#C1]],
  [[liu2024semanticodec#C1]], [[siuzdak2024snac#C5]].
- Faithful reconstruction does not by itself make tokens useful downstream [[mousavi2025discrete#C17]].
- In the discrete-token benchmarks here, continuous features still beat tokens for understanding
  [[mousavi2025discrete#C7]], [[mousavi2025discrete#C8]].
- Agents that hear mostly read spectrograms or their own sound features. No note here reports a policy that takes
  codec tokens as input; the nearest is a planner whose world model encodes audio with a SoundStream tokenizer
  ([[wang2026audiovisual]], [[wang2026audiovisual#C7]]).
- The measured benefit of sound depends on the task.

## Learning from sound without tokens

### Speech

- HuBERT predicts k-means ids of masked frames and then fine-tunes for recognition. On English read speech
  (LibriSpeech) its authors report it matching or beating wav2vec 2.0 from 10 minutes to 960 h of labels, with a
  few cells slightly worse [[hsu2021hubert#C1]].
- W2V-BERT learns the targets jointly and reports LibriSpeech test / test-other word error 1.5 / 2.9 with
  pre-training only, all 960 h of labels and no language model [[chung2021w2vbert#C1]].
- The targets need not be good ones when data is plentiful. Labels from a frozen random projection carry far less
  speech information than a trained quantizer's, yet give similar error after pre-training
  [[chiu2022quantizer#C6]]. With little pre-training data the trained quantizer wins [[chiu2022quantizer#C7]].
- CPC, an earlier contrastive method, reaches 64.6% linear phone accuracy on 100 h, against 74.6% supervised
  [[vandenoord2019contrastive#C4]].

### General audio

These models mostly treat a log-mel spectrogram as an image and are scored on clip-level tasks, mainly the
AudioSet tagging set.

- Supervised: AST, a vision transformer on spectrogram patches, gets much of its score from ImageNet
  pre-training [[gong2021ast#C4]]. Dropping patches while training it is about 4x faster at slightly higher
  accuracy [[koutini2022patchout#C1]], [[koutini2022patchout#C2]].
- Reconstruction: masked autoencoding works on spectrograms (Audio-MAE, 47.3 mAP from AudioSet alone)
  [[huang2022masked#C1]], and encoding only the visible patches makes pre-training about 3x faster with 12 encoder
  layers, 1.8x with 6 [[baade2022maeast#C1]].
- Discrete targets: BEATs predicts a self-distilled tokenizer's labels and reaches 48.1 mAP without labels, 48.6
  with AudioSet labels in the tokenizer [[chen2023beats#C1]].
- Two views: BYOL-A matches augmented copies of one segment, with no negatives, and beats the authors'
  contrastive baseline on average over six tasks [[niizumi2021byol#C1]].
- With video: adding an audio-visual contrastive loss to masked reconstruction helps [[gong2023contrastive#C1]],
  and pre-training on both modalities also improves the audio-only score [[gong2023contrastive#C3]].
- With text: CLAP classifies sound events from text prompts without task training (ESC-50 82.6%)
  [[elizalde2023clap#C1]] but is near chance on some speech tasks [[elizalde2023clap#C2]].
- With images only: ImageBind gets zero-shot audio classes without any audio-text pairs (ESC-50 66.9%), far below
  supervised models [[girdhar2023imagebind#C1]].

### Does speech pre-training carry over to other sound?

On a frozen linear-probe benchmark, speech-pretrained models do reasonably on acoustic events
[[laquatra2024benchmarking#C1]] and best on speech [[laquatra2024benchmarking#C6]]. Models pre-trained on
AudioSet do better on music [[laquatra2024benchmarking#C4]], [[laquatra2024benchmarking#C5]].

## Turning sound into tokens

### The codec recipe

An encoder, a vector quantizer and a decoder, trained to reconstruct. VQ-VAE introduced the codebook and already
showed that speech codes keep the text while prosody changes [[vandenoord2017discrete#C8]]. Audio codecs stack
quantizers, each coding what the previous ones left (residual VQ, RVQ), and add adversarial losses.

| Codec | What it adds | Result, on its own test |
|---|---|---|
| SoundStream | One causal model for several bitrates | At 3 kbps beats Opus at 6 kbps [[zeghidour2022soundstream#C1]] |
| EnCodec | New discriminator, loss balancer, open weights | Beats Opus, EVS and Lyra-v2 at 1.5-12 kbps [[defossez2023encodec#C1]] |
| DAC | Better codebook use, one model for 44.1 kHz | Far above EnCodec in a small listening test [[kumar2023rvqgan#C2]] |
| HiFi-Codec | Parallel residual groups | 4 codebooks above EnCodec's 8 and 12 on PESQ, speech [[yang2023hificodec#C1]] |
| SNAC | Each codebook at its own frame rate | Speech at 0.98 kbps rated above EnCodec at 6 kbps [[siuzdak2024snac#C5]] |
| WavTokenizer | One codebook, 40 or 75 tokens/s | At 0.9 kbps rated above DAC at 9 kbps [[ji2025wavtokenizer#C5]] |
| Single-Codec | One codebook plus a speaker vector, speech | At 304 bps beats one-codebook EnCodec at 750 bps [[li2024singlecodec#C1]] |
| Mimi | 12.5 frames/s, causal, speech | Split quantizer: ABX 8.1%, MUSHRA 64.0 [[defossez2024moshi#C3]] |
| SemantiCodec | Semantic codes plus a diffusion decoder | 0.35 kbps rated above EnCodec at 1.5 kbps [[liu2024semanticodec#C3]] |

- Speed: without entropy coding, the 24 kHz EnCodec at 6 kbps runs about 10x faster than real time on one laptop
  CPU thread (1.6x with it) [[defossez2023encodec#C8]], and SoundStream runs in real time on one phone CPU thread
  [[zeghidour2022soundstream#C7]].
- Losses matter: without adversarial losses DAC's codebook use and quality collapse [[kumar2023rvqgan#C8]].
- What gets hard: speech intelligibility at low frame rates [[guo2025discrete#C2]], and environmental sounds for
  DAC [[kumar2023rvqgan#C12]].

### Putting meaning into the tokens

- One option is two token streams, as AudioLM does: semantic tokens at 25 per second, then 600 acoustic tokens
  per second [[borsos2023audiolm#C3]].
- Another is to distil a speech model into the first codebook. SpeechTokenizer then reconstructs about as well as
  EnCodec [[zhang2024speechtokenizer#C2]] with a first layer that follows the text
  [[zhang2024speechtokenizer#C3]]. In Mimi, distillation improves phone discrimination and costs some listening
  quality, and a split quantizer softens the cost [[defossez2024moshi#C3]].
- For general sound, SemantiCodec takes semantic codes from k-means on frozen AudioMAE features. Its tokens
  classify better than codec baselines' but worse than unquantized AudioMAE [[liu2024semanticodec#C4]]. In an
  ablation on 10% of the training data, a learned codebook in place of k-means cuts classification accuracy from
  53.1 to 28.5% [[liu2024semanticodec#C7]].
- Semantic tokens lose things: speaker identity [[borsos2023audiolm#C5]] and pitch and acoustic detail
  [[guo2025discrete#C4]].

For wider comparisons, see the overview of codecs and codec language models [[wu2024overview]], the speech-token
review [[guo2025discrete]] and the seven-tokenizer benchmark [[mousavi2025discrete]].

## What the tokens are good for

### Generation

- AudioLM continues speech in stages (semantic, then acoustic). A language model on acoustic tokens alone babbles
  [[borsos2023audiolm#C2]], while raters tell the staged model's 7 s continuations from SoundStream-compressed
  originals only at chance [[borsos2023audiolm#C7]]. A classifier still tells them from such originals with 98.6%
  accuracy [[borsos2023audiolm#C8]].
- MusicLM conditions the same stages on music-text embeddings, so training needs no captions
  ([[agostinelli2023musiclm#A1]]); it beats Riffusion and Mubert on MusicCaps [[agostinelli2023musiclm#C1]].
- AudioGen, one autoregressive model over codec tokens with a text condition ([[kreuk2023audiogen]]), beats a
  diffusion baseline on AudioCaps [[kreuk2023audiogen#C1]]. Splitting into more token streams speeds it up and
  worsens the audio [[kreuk2023audiogen#C5]].
- Text-to-speech: a language model on SpeechTokenizer's tokens beats VALL-E on EnCodec's
  [[zhang2024speechtokenizer#C4]].
- Dialogue: Moshi generates text, semantic and acoustic tokens in 80 ms steps, with 160 ms theoretical latency
  [[defossez2024moshi#C8]].
- Video to audio, without discrete tokens in the claims cited: MMAudio generates from a whole clip and leads public
  methods on most VGGSound metrics [[cheng2025mmaudio#C1]]. SoundReactor generates game audio frame by frame
  within a 30 FPS budget on one H100 [[saito2025soundreactor#C1]], and lags offline MMAudio on real-world video
  [[saito2025soundreactor#C9]].

### Understanding

- On discrete tokens, semantic ones are far ahead of acoustic ones on speech probing
  [[guo2025discrete#C6]], and no discrete tokenizer reaches continuous WavLM on recognition or intent
  [[mousavi2025discrete#C7]].
- On non-speech probes the gap is larger: 37.0% against 92.9% on ESC-50 sound events [[mousavi2025discrete#C8]].
- Most language-model systems for spoken understanding take continuous features as input [[guo2025discrete#C15]].
- Moshi answers spoken questions clearly worse than its text model does the written ones
  [[defossez2024moshi#C12]].

## Sound for agents

### Acting

- ViZDoom: with a log-FFT of a short window as input, a sound agent beat a separately trained vision-only agent
  53-31 with 16 draws, and with its audio replaced by silence it lost 74-17 with 9 draws to its normal self
  [[hegde2021listen#C5]]. That is one trained agent per condition, with no seeds or intervals
  ([[hegde2021listen]], Limitations), in work its authors call preliminary [[hegde2021listen#C7]].
- Sonic, on training levels: audio plus one frame averages 2031 ± 502 against 1905 ± 287 for a two-frame video
  agent, a 6.6% gap well inside the spread across levels [[nadeem2021musical#C1]], [[nadeem2021musical#A3]]. On
  unseen levels it is 937 ± 221 against 679 ± 238 [[nadeem2021musical#C2]]. Using best checkpoints per level, the
  advantage largely disappears [[nadeem2021musical#C4]]. 30M steps, three seeds.
- When the sound encodes what is hidden from view, the gain is large: a distance-coded signal raises ViZDoom
  success from 38% to over 90% [[woubie2019hearing#C1]], and a sound cue lets an attention agent solve a mining
  task that the version without attention fails [[omidshafiei2018crossmodal#C3]].
- Fusing audio badly can slow learning: in a door puzzle the audio-video learner without attention converged
  slower than the video-only one, while the one with attention converged fastest, on about half the training data
  [[omidshafiei2018crossmodal#C1]].
- A policy trained on images can act from sound through a shared latent space, on two small tasks with simulated
  sound [[silva2019dark#C1]], [[silva2019dark#C3]].
- From sound identities alone, simple Q-learners beat random play in one game [[gaina2019audio#C1]] and win
  nothing in another [[gaina2019audio#C2]].

### Exploring

- Rewarding surprise about whether sound and frame belong together beats future-prediction curiosity in 8 of 12
  Atari games [[dean2020hear#C1]]. Feeding audio to the baselines does not help them
  [[dean2020hear#C5]].
- Rewarding mispredicted sound events beats four intrinsic-reward baselines in 15 of 20 Atari games
  [[gan2020noisy#C1]].
- Both report trouble with some sounds. Dean et al., who left out games with background music
  ([[dean2020hear#A2]]), name periodic background sounds (in SpaceInvaders and BeamRider, two shooters), the same
  sound on every move, and delayed sounds [[dean2020hear#C2]]. The sound-event method falls short where background
  music or noise dominates [[gan2020noisy#C2]].
- From YouTube footage, audio helped learn a visual embedding used for imitation, though the agent hears
  nothing [[aytar2018youtube#C17]].

### Navigating to a sound

- In rendered 3D homes, adding binaural audio to vision helps reach the goal [[chen2020soundspaces#C1]], and the
  spectrogram matters far more than loudness [[chen2020soundspaces#C5]].
- Waypoints plus a map of past loudness beat earlier baselines on heard sounds [[chen2021waypoints#C1]]; a
  modular planner beats its own baselines in unseen apartments [[gan2020look#C1]].
- Sounds unseen in training are harder [[chen2020soundspaces#C7]], and for short, intermittent sounds a memory of
  past observations and a predicted goal helps [[chen2021semantic#C1]].
- The renderer matters: an agent trained with precomputed audio collapses when sound is rendered continuously
  [[chen2022soundspaces#C4]].
- A learned audio-visual world model, which encodes audio with a SoundStream tokenizer ([[wang2026audiovisual]]),
  used for lookahead planning lifts a pretrained agent's path score (SPL) from 45.08 to at best 47.38
  [[wang2026audiovisual#C7]].

## Where the notes disagree

- Best reconstruction is not best for language models [[mousavi2025discrete#C14]]. WavTokenizer, among the weakest
  at reconstruction there, is second on text-to-audio [[mousavi2025discrete#C13]]. For music, higher bitrate and
  sample rate do help [[mousavi2025discrete#C15]].
- How good is WavTokenizer? Its authors' listening test puts it at 0.9 kbps above DAC at 9 kbps and EnCodec at
  6 kbps [[ji2025wavtokenizer#C5]], though on PESQ and STOI it is below DAC [[ji2025wavtokenizer#C4]]. The
  benchmark measures 8.10 word error for it, against 2.72 for DAC and 2.77 for EnCodec, both at 24 kbps
  [[mousavi2025discrete#C6]]. Bitrates and measures differ, so neither settles the other.
- Is a semantic stage needed? Speech continuation babbles without one [[borsos2023audiolm#C2]]; for music,
  removing it changes the metrics only slightly, with worse long-term structure by ear
  [[agostinelli2023musiclm#C3]]. The domains and measures differ.
- Discrete targets or reconstruction? BEATs' authors argue for discrete labels [[chen2023beats#C3]], but their
  AudioSet margin over earlier reconstruction models without labels is under one point
  [[chen2023beats#C1]], [[huang2022masked#C1]], and another paper finds discriminative loss better for general
  audio and generative slightly better for speech [[baade2022maeast#C7]].
- Contrastive plus reconstruction: it helped with audio and video together [[gong2023contrastive#C1]] and did not
  help on audio alone [[huang2022masked#C9]].
- ImageNet initialisation: it helps supervised AST a lot (0.459 against 0.366 from scratch on full AudioSet)
  [[gong2021ast#C4]], and slightly hurts Audio-MAE's self-supervised pre-training [[huang2022masked#C8]].
- AV-WaN's large margin over an earlier baseline on continuous sounds [[chen2021waypoints#C1]] did not appear on
  intermittent semantic sounds [[chen2021semantic#C13]].

## What it means for us (untested)

Our agents learn from game frames. Nothing below has been tried on our games.

- The two agent results closest to our case read a spectrogram or FFT window beside frames
  [[hegde2021listen#C7]], [[nadeem2021musical#C1]], so that is what we would try first, before codec tokens. The
  evidence that it helps is weak: one trained agent per condition in Doom, and a Sonic gain inside its spread that
  largely disappears with best checkpoints [[nadeem2021musical#C4]].
- Repetitive and background sound is a risk. Periodic background sounds were a failure case of one curiosity
  reward in two shooters [[dean2020hear#C2]]; that study had already left out games with background music
  ([[dean2020hear#A2]]), so removing the music would not by itself avoid it. Background music or noise hurt the
  other curiosity reward [[gan2020noisy#C2]], and a Sonic agent attended to the music in ways its author suspects
  are spurious [[nadeem2021musical#C8]].
- Codec tokens would matter if a policy or world model had to predict sound. One world model here already uses a
  SoundStream tokenizer, on rendered ringtones rather than game audio ([[wang2026audiovisual]],
  [[wang2026audiovisual#A1]]). The codecs' own tests use speech, music or recorded sound
  ([[zeghidour2022soundstream#A1]], [[defossez2023encodec#A1]], [[kumar2023rvqgan#A1]],
  [[ji2025wavtokenizer#A1]]).

### Compatibility: a short audio window beside frames for a 2D shooter

Conjecture: a spectrogram or FFT window of game audio, added to a frame-based PPO agent, gives it event cues
that it can use, at a modest cost in speed.

Assume:
- S1: the game is a 2D arcade shooter whose music and effects come mixed together
- S2: the agent learns from frames with PPO on far fewer frames than the Doom work

| Claim | Assumptions |
|---|---|
| [[hegde2021listen#C1]] | [[hegde2021listen#A1]] |
| [[hegde2021listen#C7]] | [[hegde2021listen#A1]], [[hegde2021listen#A2]] |
| [[nadeem2021musical#C1]] | [[nadeem2021musical#A1]], [[nadeem2021musical#A3]], [[nadeem2021musical#A4]], [[nadeem2021musical#A5]] |
| [[nadeem2021musical#C7]] | [[nadeem2021musical#A1]] |

Union: S1, S2, [[hegde2021listen#A1]], [[hegde2021listen#A2]], [[nadeem2021musical#A1]], [[nadeem2021musical#A3]], [[nadeem2021musical#A4]], [[nadeem2021musical#A5]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[hegde2021listen#A1]] / S1 | conflicts | Doom is a 3D first-person game; the target is a 2D shooter | experiment: frames only against frames plus audio on a 2D shooter |
| [[hegde2021listen#A1]] / S2 | conflicts | The Doom agents train for hundreds of millions of frames or more, with a recurrent policy | experiment: the same comparison at our budget |
| [[hegde2021listen#A2]] / S1 | unverified | Doom renders spatial sound from a limited bank; an arcade game mixes in music | experiment: the comparison with and without the game's music |
| [[hegde2021listen#A1]] / [[nadeem2021musical#A1]] | unverified | One result is a 3D first-person game, the other a 2D platformer | experiment: the same encoder on a 2D shooter |
| [[hegde2021listen#A1]] / [[nadeem2021musical#A4]] | unverified | The two ran at very different scales, so one result does not confirm the other | experiment: one audio comparison run to both lengths |
| [[hegde2021listen#A2]] / [[nadeem2021musical#A1]] | unverified | Engine-rendered spatial sound against an emulator's mixed output | experiment: the same encoder on both kinds of audio |
| [[nadeem2021musical#A1]] / S1 | unverified | A platformer's cues may not stand for a shooter's many overlapping effects | experiment: probe whether game events can be read from the audio window |
| [[nadeem2021musical#A3]] / S1 | unverified | The gain is small against a large spread, so it may not appear in another game | experiment: the comparison over several seeds |
| [[nadeem2021musical#A4]] / S2 | unverified | 30M steps with a reduced horizon and worker count may not match our budget | experiment: the comparison at our budget |
| [[nadeem2021musical#A5]] / S1 | unverified | Sonic's reward is progress through a level; a shooter's is not | experiment: the comparison with a shooter's reward |

## Gaps and open questions

- No note feeds audio tokens to an acting policy and compares them with a spectrogram; the planner that uses a
  SoundStream tokenizer ([[wang2026audiovisual]]) makes no such comparison.
- No note here tests a discrete codec on game audio. The nearest are DAC's remark that it models synthesiser
  sounds imperfectly [[kumar2023rvqgan#C12]] and SoundReactor's continuous autoencoder on modern 3D games
  [[saito2025soundreactor#C2]].
- Delay: the low-latency figures are for speech [[defossez2024moshi#C8]] and for generating audio from video
  [[saito2025soundreactor#C1]], not for an agent that must react to what it hears.
- No note compares a pre-trained audio encoder with a small one trained from reward. CPC's authors report an
  auxiliary-loss gain in RL, on frames rather than sound [[vandenoord2019contrastive#C12]].

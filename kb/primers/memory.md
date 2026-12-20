---
id: memory
title: "Memory and sequence models: a primer"
updated: 2026-12-20
---

# Memory and sequence models: a primer

## Key ideas

One screen often doesn't tell an agent everything it needs: a cue has scrolled away, or an enemy has left the screen.
This is partial observability (the problem is a POMDP). A state is Markov when nothing earlier would help predict what
happens next. Memory is whatever lets an agent act on something it saw earlier.

### The baseline with no memory: frame stacking
Stacking the last few frames (DQN used four, [[mnih2015human#C3]]) is not a memory technique. It is part of how the
problem is defined. One frame shows positions; several show velocity and direction too, so a single observation is
closer to a Markov state. This state augmentation is the no-memory baseline, and it is often enough: with every frame
visible, an LSTM on single frames scored, on average, about the same as a 4-frame DQN ([[hausknecht2015deep#C1]]). It
falls short for anything older than the stack. With half of Pong's frames blanked, the LSTM agent far outscores DQN
([[hausknecht2015deep#C2]]), though across ten such flickering games there is no systematic gain
([[hausknecht2015deep#C3]]). Where cues are hidden, stacks of 4 or 16 frames fail ([[pleines2025memorygym#C14]]), and on
the POPGym set of memory puzzles stacking averages well below a GRU ([[morad2023popgym#C3]]).

### Where the past lives
A recurrent memory is a fixed-size state, updated every step. An attention memory keeps past steps as tokens (one vector
each). It matches a query against each token's key, then blends their values by the match.

| Family | What it keeps | Cost per step | What it forgets, and how | How it is trained |
|---|---|---|---|---|
| Recurrent: RNN, LSTM, GRU | one fixed-size state | fixed | what new input overwrites; gates decide | backpropagation through time (BPTT), often truncated |
| State-space: S4, Mamba | a fixed-size state, updated linearly | fixed | old input blends into the state; Mamba chooses per token | whole sequences in parallel; run as a recurrence |
| Attention: transformer on a window | the last N steps as tokens | grows with N | each step, whole, once it leaves the window | all steps of the window in parallel |
| Hybrid: cached segments (Transformer-XL, Compressive) | window plus saved activations of earlier segments | grows with the cache | oldest entries dropped, or compressed first | gradient usually stops at the cache |
| Hybrid: carried state (RMT, Block-Recurrent) | window plus a fixed set of state vectors passed on | window plus the state | what the next segment writes over | gradient through the vectors for a few segments or blocks |
| External memory: Memorizing Transformer | very many past key-value pairs | lookup grows with the store | oldest dropped when the store is full | the store gets no gradient |

### Recurrent: RNN, LSTM, GRU
A plain RNN's training gradient tends to vanish over long gaps ([[pascanu2013difficulty#C2]]) or explode; clipping plus
a regulariser stretched one to 200 steps on a recall task ([[pascanu2013difficulty#C8]]). The LSTM adds a protected
memory cell with learned gates for what to write and read; it bridged lags of 1000 steps on synthetic tasks
([[hochreiter1997long#C8]]). Both it and the leaner GRU beat plain units on speech ([[chung2014empirical#C4]]), with no
overall winner ([[chung2014empirical#C7]]). In RL, replaying a sequence from a zero state misleads the network
([[kapturowski2019recurrent#C1]]). R2D2 stores the state the actor had and adds burn-in, replaying a prefix only to warm
up the state, without training on it. Both together worked best ([[kapturowski2019recurrent#C3]]). On Atari, with frame
stacking too, the LSTM about tripled the median score ([[kapturowski2019recurrent#C7]]).

### State-space models: S4, Mamba
A state-space model (SSM) is a recurrence whose update is linear. Training computes a whole sequence at once, and
running steps through a fixed-size state ([[gu2022efficiently#C13]], [[gu2024mamba#C1]]). Unlike S4, Mamba lets each
input decide what to keep: inside its block, swapping S4's fixed update for this one raised accuracy at copying marked
items from 56 to 99.8 percent ([[gu2024mamba#C2]]). In a Dreamer agent (it practises inside a learned world model), SSMs
recalled across about 100 steps in a toy test, the GRU version about 30 ([[samsami2024mastering#C1]],
[[samsami2024mastering#C2]]). Under PPO, an S4D layer was POPGym's worst and often crashed ([[morad2023popgym#C4]]).

### Attention: transformers over a window
Compute grows with the window squared ([[vaswani2017attention#C5]]), and so does training memory
([[ni2023decoupling#C16]]). In RL plain transformers often learn nothing ([[parisotto2020stabilizing#C1]]). GTrXL moves
the layer norm (a rescaling of activations) and gates each block to start out nearly memoryless
([[parisotto2020stabilizing#C4]], [[parisotto2020stabilizing#C10]]); it beat an LSTM on DMLab-30, mostly on the memory
levels ([[parisotto2020stabilizing#C2]], [[parisotto2020stabilizing#C3]]). AMAGO's transformer outscored a GRU on recall
puzzles ([[grigsby2024amago#C2]]). GRU, LSTM or Mamba-2 in place of a humanoid's attention-evicting Transformer-XL lost
success late in the training range ([[bohlinger2026forgetmenot#C7]]); plain Transformer-XL lagged too
([[bohlinger2026forgetmenot#C1]]). But GRUs beat Transformer-XL on endless memory games ([[pleines2025memorygym#C7]]),
and transformers learned slower than LSTMs on most short-memory tasks ([[ni2023decoupling#C11]]).

### Hybrids: a window that also carries something over
Transformer-XL saves each layer's activations from earlier segments and attends to them, without sending gradient into
them; this helps language modelling ([[dai2019transformerxl#C6]]). The Compressive Transformer squeezes the oldest
entries into a second store instead of dropping them, to further gain ([[rae2020compressive#C1]]). Recurrent Memory
Transformer (RMT) passes a few learned "memory tokens" from each segment to the next; on a copying task it stays near
perfect at 9 segments, where a cache of the same size has failed ([[bulatov2022recurrent#C1]]). Block-Recurrent layers
carry gated state vectors along and beat a Transformer-XL with a much longer window ([[hutchins2022block#C2]]). RATE
(offline RL) uses both and keeps a cue past its training length ([[cherepanov2026recurrent#C1]]).

### Longer histories: less attention, or a richer memory
On byte-level text, Sparse Transformer's fixed pattern trained faster than dense attention at a slightly lower loss,
while its strided pattern failed ([[child2019sparse#C5]]). Longformer's local window plus a few global tokens is linear
in length, if those are few and picked by hand for the task ([[beltagy2020longformer#C1]],
[[beltagy2020longformer#A2]]). A span learned per head keeps one-step inference work nearly constant as the limit grows
([[sukhbaatar2019adaptive#C6]]). Perceiver AR reads the input into fewer "latent" vectors and learned to copy across
about 130,000 tokens ([[hawthorne2022perceiver#C1]]); on books, longer context gave little or nothing
([[hawthorne2022perceiver#C7]], [[hawthorne2022perceiver#C8]]). Feedback memory instead merges each step's states from
all layers into what later steps read, losing parallelism over time. It tracked a position on a grid perfectly, against
a plain transformer's 68% ([[fan2021feedback#C5]]), and earned more reward in a small maze ([[fan2021feedback#C13]]).

## How the papers relate

An SSM is a recurrence that trains in parallel. Linear attention swaps softmax for a simpler match of queries and keys,
making each causally masked layer (one that sees only the past) an RNN with a fixed-size state
([[katharopoulos2020transformers#C3]]). On POPGym such models did badly under PPO ([[morad2023popgym#C4]]). Truncated
BPTT keeps the state but cuts the gradient. Carrying the state across batches, not resetting it, improved Dreamer on 3D
mazes ([[pasukonis2023mazes#C3]]). RMT gains from gradient through more segments, though deep unrolls could be unstable
([[bulatov2022recurrent#C7]]).

### Memory is not credit assignment
Remembering a cue and learning which earlier action earned a later reward are separate problems
([[ni2023decoupling#C3]]). Transformers solved pure recall over 1500 steps where LSTMs faltered from 250
([[ni2023decoupling#C4]]), but both failed when credit had to travel 250 steps ([[ni2023decoupling#C8]]).

### Also filed under memory, but different things
The Memorizing Transformer's external memory keeps paying off up to 262,000 past pairs on maths papers, after finetuning
([[wu2022memorizing#C5]]); its step time grows with the store ([[wu2022memorizing#C9]]). KBLaM's key-value tokens hold prebuilt facts, not the past; memory
grows linearly with them ([[wang2025kblam#C1]]), and synthetic answers are comparable to in-context ones where both run, weakening past 10,000 facts ([[wang2025kblam#C3]]).
Exploration papers' episodic memory, emptied each episode, rewards novelty ([[savinov2019episodic#A3]], [[savinov2019episodic#C1]]). Context compression shrinks old
context ([[chevalier2023adapting]], [[zhang2024beacon]], [[balazevic2024consolidation]]). LLM agent memory keeps text outside the model, with no method best everywhere ([[huang2026harness#C2]]).

## Open problems

- Which family for an agent: rankings change with the task, training setup and tuning ([[grigsby2024amago#C2]],
  [[pleines2025memorygym#C2]], [[pleines2025memorygym#C7]]).
- Unsolved: the largest 3D recall mazes ([[samsami2024mastering#C7]]) and long credit delays ([[ni2023decoupling#C8]]).

## Where our experiments sit

`2026-12-09-first-loop` trains PPO on the shmup Gunbird, one credit, with three arms: the shallow Nature CNN and the
deeper IMPALA CNN, both on 4 stacked frames, and the IMPALA CNN on one frame with a 256-unit LSTM (BPTT over 128-step
rollouts). It asks whether history beyond four frames matters, testing [[hausknecht2015deep#C4]]. Its stacked IMPALA
pilot had not learned at 10M steps, so it stopped before the LSTM arm ran: inconclusive.

`2026-11-27-memory-token-toys` tested RATE-style memory tokens on a toy T-shaped maze. Training in segments carried a
cue far better than one long segment (supports [[cherepanov2026recurrent#C12]]); two other claims were inconclusive, one
seed not learning ([[cherepanov2026recurrent#C1]], [[cherepanov2026recurrent#C8]]).

Open for us: long-horizon memory across a game's several lives (question page `long-horizon-exploration-shmup`).

<!-- kb:written-against
anil2022path status=read tldr=6c4003d9 related=ab513354 limitations=da2108a2 experiments=d789759b C1=cb92418d C2=5625406a C3=f52203a5 C4=86e3cb2c C5=aa7a515b C6=2d17f2bd C7=5f99b8a3 C8=4a07d7b1 C9=04a482d4 C10=e1889fc3 C11=a75bd60c C12=9772589c C13=a9175a7f C14=f63c7d9f C15=7e33d7a2 A1=5f2266cf A2=180fd33a A3=bc636816 A4=bcf0763d A5=79c3400a A6=75401b81 A7=cf34f02e
bai2019equilibrium status=read tldr=3731b6b4 related=b09e1c35 limitations=892149b1 experiments=d789759b C1=2b5f7a0b C2=daf398c5 C3=a576664f C4=d332e07a C5=fb002b52 C6=ce36e1f5 C7=88e01f10 C8=630655e0 C9=33b66dfb C10=6740a950 C11=83d7b4f7 C12=97474b8f C13=566a7bca C14=c3c58a89 A1=cb54d586 A2=32467678 A3=d937f05e A4=07c72a7c A5=754f12b1 A6=46a8f04f
balazevic2024consolidation status=read tldr=c5a1aee4 related=691d5198 limitations=19e2ad35 experiments=d789759b C1=29dab87a C2=2b7646da C3=5509935d C4=4e586b03 C5=1d00b926 C6=b9d2f681 C7=ee366a30 C8=fda7b8d3 C9=68c4376e C10=79cf9cf1 C11=284d19c1 C12=3e6b424d C13=691e976a C14=e801e48c A1=c525b356 A2=e3194758 A3=3c244341 A4=e548d909 A5=dedb64f2 A6=542bff9d
banino2021pondernet status=read tldr=20a9231b related=2d5a6f32 limitations=d3fbfd87 experiments=d789759b C1=a1784d58 C2=cf23ccc2 C3=29e43a81 C4=8200b0a1 C5=1e997d92 C6=2893c748 C7=1b74c757 C8=f82a06f6 C9=6b7b1b77 C10=7a413ed6 C11=1a78c5cc A1=c6f03c31 A2=b4baf438 A3=e5d37c85 A4=27682628 A5=24c4c751 A6=81ade05e
bansal2022overthinking status=read tldr=c133abf8 related=d805d85e limitations=6f037f81 experiments=d789759b C1=8460169c C2=1b484717 C3=f183cc30 C4=e5ccefe4 C5=de79d602 C6=dc22f49d C7=7d74a2ce C8=b3eadc04 C9=94c3a9eb C10=be01defc C11=0ec2fde8 C12=935a9b30 C13=c2de3ec1 C14=981d7583 C15=5686b4fe A1=9d63637c A2=2fa29783 A3=1d07b5e9 A4=01eea448 A5=e583159b A6=e4f262c6 A7=c382813e
beltagy2020longformer status=read tldr=689fb6e2 related=6cf56f0e limitations=c0214f1d experiments=d789759b C1=4b68067d C2=3347db7e C3=97439a13 C4=4edc7dcb C5=8609309e C6=85f0ad98 C7=fc2ad5b1 C8=a69cf4a6 C9=87874210 C10=267740cc C11=fbc9ff11 C12=d4abc017 C13=f7403ffc C14=0eea642d C15=6d1cb920 C16=e3f44f78 A1=bd55047f A2=8cbbb6d6 A3=0025ab42 A4=544bb3c8 A5=23a78c31 A6=f2580b07
bohlinger2026forgetmenot status=read tldr=4b22dffc related=27a63f43 limitations=d6e243d2 experiments=d789759b C1=5e30d830 C2=61ffb65a C3=be4d14bb C4=c360fd0b C5=567095cb C6=cd8157ae C7=dfdb648f C8=1310ef84 C9=b9ce6d88 C10=c1d8d6c9 C11=932f3ec5 C12=b1972b6e C13=00b3b483 C14=f94bd433 C15=aff3b7aa C16=5a45df0c A1=3bb47b63 A2=0a6a6dce A3=0dacc5b8 A4=365349e3 A5=21f49633 A6=ce330460 A7=87297e02
bulatov2022recurrent status=read tldr=8566344f related=15c4c143 limitations=de6e88fd experiments=d789759b C1=dfd0e876 C2=e3908a55 C3=86c0f993 C4=fdc4821c C5=7358e328 C6=9b89c0a6 C7=cc204592 C8=543b7254 C9=125b3032 C10=ec0ea013 C11=e21cceb4 A1=1c1eb977 A2=205e78e1 A3=42e4a3ba A4=6b2413f4 A5=872e5090
cheng2024compressed status=read tldr=0d409640 related=646e34d0 limitations=580bb350 experiments=d789759b C1=dc5ccc11 C2=b995809f C3=8cf6d1df C4=648f3525 C5=280185c0 C6=93c8dbc3 C7=d48ecbfa C8=3ab5d322 A1=82e7b9fd A2=f0b8eb9e A3=90b750b7 A4=737d2e8f A5=9d88e2d8 A6=86e86156
cherepanov2026recurrent status=verified tldr=a4a1e9f2 related=95740e3b limitations=adbd17b8 experiments=a4bf2fdb C1=8316d908 C2=f70e783b C3=f6dc1eeb C4=88e94400 C5=2007e69a C6=9faa3bd1 C7=7153cf55 C8=4e1f29b6 C9=ce3e413f C10=71c24ceb C11=7548e55c C12=8d23dd53 C13=27e068ef C14=74b8bfa4 A1=578fcbe9 A2=4190e7b5 A3=496ae506 A4=fa077ac2 A5=59d2d78f A6=1c99ef47 A7=b545a3f5 A8=e816de41 A9=545da9e5
chevalier2023adapting status=read tldr=51fb362b related=dcb9c74d limitations=ef2c28c6 experiments=d789759b C1=10727958 C2=16e4bf4c C3=1496ef91 C4=2b5d82d7 C5=6deb6f95 C6=254f792e C7=07878429 C8=18d23e73 C9=8816da15 C10=b19a2858 C11=eadf021d C12=44006f0e C13=52025101 A1=e3583ca8 A2=bc886344 A3=450d333e A4=5227cb14 A5=22a8b939
chhikara2025mem0 status=read tldr=6153e6db related=fa53cce8 limitations=1408d6c8 experiments=d789759b C1=ff4ee55c C2=bb79b6b1 C3=d955b5ed C4=137c545e C5=216e0026 C6=260ddc15 C7=eec3bb28 C8=963454e1 C9=d03fbb1f C10=ed690901 C11=ef5edddc C12=c7105030 C13=e98383ce A1=8166d0ce A2=b517cca2 A3=9607c450 A4=dab8982d A5=4cc94e13 A6=d51bd8a1
child2019sparse status=read tldr=11fb19bc related=149396de limitations=d0390d53 experiments=d789759b C1=294e6e2e C2=773ebd05 C3=12d808fc C4=1ec2f117 C5=5a7e6cb6 C6=abb49f9f C7=d3a030ca C8=8bf22930 C9=06868344 C10=6e66fb6e C11=019f78f1 C12=6ffbe3d3 C13=92b35681 A1=26d03ec0 A2=84aa19cc A3=c794ec57 A4=91567c23
chung2014empirical status=read tldr=fb1a640a related=6f696695 limitations=5bb0e462 experiments=d789759b C1=a0847004 C2=d9d55dba C3=77124d3d C4=be9e6cbf C5=359714de C6=7764f2a2 C7=51e2cc95 C8=02adb795 A1=66b856f9 A2=3631a65c A3=93236bbb A4=2686e569 A5=f228b75c
dai2019transformerxl status=read tldr=71abab47 related=32493f4e limitations=b4e65b62 experiments=d789759b C1=5416ecb9 C2=0a4142dc C3=8565102e C4=1d23f0d6 C5=0e7bb124 C6=e79c034c C7=08a63953 C8=84867987 C9=09866364 C10=c7e3404f C11=9b41dfa0 C12=8a17cb8b C13=2bf3c737 C14=56aa5faa A1=1111ff82 A2=0dae927a A3=743a8c3d A4=b885b26f
daroczy2026shape status=read tldr=f50afa95 related=5086782b limitations=cc4c00f1 experiments=d789759b C1=50ae33f2 C2=59cb9e08 C3=9ea0d03d C4=07935085 C5=a85b3cfe C6=12f612f8 C7=39cf8ded C8=2914eb99 A1=de2cd38b A2=6d595b2f A3=88b2303d A4=0470b92f A5=a6c6c343 A6=7eb8d415
dehghani2019universal status=read tldr=ceef7948 related=bafd5f42 limitations=c02827ae experiments=d789759b C1=4a2c3458 C2=4fa73db8 C3=e817b629 C4=e4a75c4a C5=474ebc08 C6=ce43873c C7=903000cc C8=1251c89a C9=b49aa441 C10=77ff16f3 C11=dfbd3a25 C12=4dcd294b C13=98fb2878 A1=a80a2ffd A2=61068d05 A3=5ddf9583 A4=98461437 A5=3b5a734b A6=65d50204 A7=d903daff
deng2023implicit status=read tldr=532bdef7 related=6dcf4689 limitations=67d176c1 experiments=d789759b C1=10fd9c2a C2=54228fef C3=4d2a8ab7 C4=859523ab C5=c67bd7af C6=52751c39 C7=7d094aa5 C8=e44c9ee2 C9=72bc068e A1=ffac1772 A2=9373232e A3=1370b19e A4=deb2e715 A5=0ab7de16
deng2024implicit status=read tldr=10b6e7bd related=cf32aec5 limitations=6718778b experiments=d789759b C1=4174b995 C2=22e1a0ac C3=f8b5340b C4=d6d55be8 C5=9517b329 C6=12870106 C7=2dc96b99 C8=69907699 C9=ea4d4a96 C10=79d53d2c C11=b1c7381c C12=d3ed40bc C13=9ebd3829 A1=4005d44e A2=d03523e2 A3=3229e5c0 A4=95cadbc0 A5=46c107fd A6=bd5b46a5 A7=77e5fb9b A8=cfa18572 A9=c7e57f1a A10=3716b6d3
fan2021feedback status=read tldr=0af01dc5 related=f7463cd4 limitations=ddf15ade experiments=d789759b C1=b1f69bad C2=ce7d31e1 C3=14361017 C4=14c2bf09 C5=d65a4f91 C6=2d626478 C7=e3d8258a C8=1cdbd649 C9=55def03f C10=b67fad52 C11=5dcb896a C12=211c57c6 C13=d671524f C14=8b49af9b C15=95b8e1eb C16=9292dbd4 C17=e5ba31b3 C18=63eb2252 A1=56079673 A2=56d3b8fe A3=8440a486 A4=df4cd8fe A5=1306ada8
geiping2025recurrent status=read tldr=1a61d488 related=bf222d74 limitations=01ff115c experiments=d789759b C1=57dc4f1e C2=78cbcdf9 C3=153a4c07 C4=87005a3a C5=4d81e73a C6=f83541ab C7=dd775d86 C8=b3e519c3 C9=7483bbd0 C10=30396bbc C11=e75c6a89 C12=18ceb495 C13=8f2f68a0 C14=083294db C15=133b6d25 C16=a4981a53 C17=61cb827f C18=72bd5b05 C19=66764ca4 C20=a1b3bd80 A1=2814055b A2=304630f0 A3=ceda7d5d A4=9b6aa11f A5=8327140f
giannou2023looped status=read tldr=b9cda1f8 related=b8456f57 limitations=fe6a7392 experiments=d789759b C1=b954c82a C2=02033916 C3=a1471e9f C4=74cf343b C5=d32c4026 C6=7882acc9 C7=a16fbe87 C8=31a0a288 C9=b04fe4c1 C10=e9d3d881 C11=5a2cc6fa C12=a91076c5 C13=5724dd87 A1=38206114 A2=7e8f8c62 A3=b8136f18 A4=909bc527 A5=a5f416c7 A6=56fb5d03 A7=0769608b A8=0f44b1ec
gladstone2026energy status=read tldr=f89628d3 related=58e92d31 limitations=bbc4c73a experiments=d789759b C1=8a8d42f3 C2=c99edbb0 C3=8bdcf2cc C4=5ce7600d C5=14f39d38 C6=51b8aaec C7=19d5ef59 C8=073095f7 C9=855f8404 C10=aeae3244 C11=2b03fbfc C12=203899ac C13=d6e4efac C14=dfa45c3a C15=65ee2760 C16=4ef80c77 C17=febc15ea C18=307f99f7 C19=1c3dc449 A1=5d08ea9b A2=91af0b49 A3=a6b84077 A4=6fab49b1 A5=b39d7152 A6=34cd9b0a A7=d0d22e37
goyal2024pause status=read tldr=514be8a3 related=3e0c20dc limitations=9c2537a0 experiments=d789759b C1=8e3fbfd2 C2=b8f5da53 C3=4f2dca92 C4=d4a420d1 C5=7fd08e53 C6=2027b120 C7=21f3dc86 C8=e4a373bf C9=7b2b1321 C10=9372fcdc C11=1d6d3b4b C12=563c84e0 C13=116a10a7 C14=d1397cc3 C15=b0905638 C16=888d09b3 C17=cbd0e832 A1=8fd166e9 A2=728f0aa3 A3=8e497192 A4=72afcf8a A5=bc465e2a A6=3e8f90f3 A7=2099cb14
graves2017adaptive status=read tldr=98a6d7df related=84068778 limitations=34be9f9b experiments=d789759b C1=75f683eb C2=a864a2de C3=24d52ded C4=99dacb8f C5=3c914298 C6=fddefc66 C7=cb748843 C8=9fd483da C9=86557369 C10=5b3d821d C11=68f24f70 C12=8a289928 C13=3e6eef33 C14=3b26d00a A1=768aa52f A2=ee903771 A3=2b42123c A4=f1445240 A5=d03e2c8d A6=98740108
grigsby2024amago status=read tldr=2d2c069c related=8b35b133 limitations=dd79d038 experiments=d789759b C1=bb300341 C2=9c7aadff C3=e55696d0 C4=e7c33703 C5=ee65b41d C6=b7a50caf C7=950f0860 C8=a1599d6f C9=7e993106 C10=cb17c983 C11=0835d446 C12=6a9b7482 C13=e3c704d7 C14=14d71032 C15=ae1852d7 C16=9e456ad2 C17=97e988c8 C18=24b2197f C19=48446763 C20=42855ecb A1=dcd8586e A2=13ec36c4 A3=b3a6af84 A4=75a23835 A5=c5c70433 A6=cccacf7c A7=03ce102a A8=401c7cec
gu2020hippo status=read tldr=4581b138 related=f047e0c5 limitations=2044a481 experiments=d789759b C1=0ec33437 C2=14ec6370 C3=f9b691b4 C4=817cd363 C5=417c7062 C6=4d3c4e3f C7=497cf442 C8=297318f9 C9=ae13626b C10=b4d8d7f4 C11=0984691e C12=04f593f2 C13=5e8bb67f A1=048af509 A2=73c71b0d A3=755130be A4=bc720a3d A5=a618d096
gu2022efficiently status=read tldr=db34d201 related=39f13f55 limitations=d19f7bc0 experiments=d789759b C1=b1f4d769 C2=d4216f46 C3=833d1f74 C4=085a2b97 C5=dd1255e3 C6=df47eeb8 C7=fa550de6 C8=5bce4a70 C9=5e4f3788 C10=82bf7316 C11=a1d1eca0 C12=1e227ed1 C13=eea84216 C14=75536e6b C15=ad86a2b9 C16=d437c9d5 A1=fcac70a6 A2=7decf208 A3=2b8865f1 A4=f183aefb A5=18d19da2
gu2024mamba status=read tldr=1589c350 related=3bdabb0a limitations=e63ee92a experiments=d789759b C1=ef269127 C2=c661b88f C3=835d75a7 C4=3ce59707 C5=a86c3b27 C6=cb0e80a5 C7=50abc138 C8=1d8dc665 C9=ff9cae19 C10=5398e15e C11=07108ae2 C12=15a5ebd7 C13=3a50b7eb C14=14fa0baf C15=7e27fcdf C16=34978ea2 C17=8380c078 C18=0ae60ebd C19=2ac0646f C20=740a550d A1=8d56fc31 A2=08fdc57d A3=37988f47 A4=1dc2a7aa A5=06d4df88 A6=7d4da9da
guu2020realm status=read tldr=339a8e22 related=ee902f63 limitations=318dd3bb experiments=d789759b C1=34eb8052 C2=20cbc7e5 C3=3089ca89 C4=42a29385 C5=3704d8c7 C6=5f3fc952 C7=9c3f4af1 C8=b6891dfe C9=0861fa42 C10=9a657878 C11=9326149e C12=33fe7a09 A1=564fa636 A2=921fc5e8 A3=f51c0266 A4=85e47b06 A5=e08b0730 A6=098865e0
hao2025continuous status=read tldr=dea1b297 related=3dfa705c limitations=229abf29 experiments=d789759b C1=621819d0 C2=309d8dfa C3=0bd82447 C4=f1631d20 C5=fe5f22b1 C6=f0c542bf C7=5670f741 C8=5747e343 C9=b8866ec8 C10=a7b4ecf8 C11=152db9a1 C12=e5cc6213 C13=28d00cef C14=aa327d3b C15=9ad4c845 A1=9144d7f6 A2=244e4aba A3=65730ef0 A4=23b70ca0 A5=2e7f1fbb A6=1a8f7f72
hausknecht2015deep status=read tldr=5a6705db related=8037a988 limitations=6282cd6b experiments=caa6fa80 C1=a9ad9d42 C2=41ede016 C3=0ed62b31 C4=ba986882 C5=9cc34cca C6=d1403948 C7=ebf163be C8=29d17a90 C9=9448c82d C10=9364870a C11=b947a547 C12=26546831 A1=7525da95 A2=4491d9e5 A3=e83668c0 A4=6ef49492 A5=f0f6e56b A6=17b73ba9 A7=87e3e288
hawthorne2022perceiver status=read tldr=b9d854e1 related=e2824f7f limitations=465870b5 experiments=d789759b C1=c34a0b06 C2=7e64f4a7 C3=85ba1890 C4=1de2c5e8 C5=f23383f2 C6=1442a937 C7=0521dc85 C8=bce8f933 C9=724497cf C10=bf83923a C11=5d1a0667 C12=e2a14eec C13=6bc16658 C14=cd7639fb C15=b8fca73a C16=d622fadc C17=bfed65bc C18=e199e1e0 A1=34f9e771 A2=66875469 A3=5cd2edd8 A4=e9c671e7
hochreiter1997long status=read tldr=16366414 related=1375dca8 limitations=f057e95f experiments=d789759b C1=b6874c59 C2=732c2864 C3=bf0483ad C4=8fd99bcc C5=a0060456 C6=f0179ad8 C7=62028da8 C8=b248dc8e C9=0a359016 C10=674d6ca6 C11=80cd82a5 C12=6ef0d1d4 C13=a051a67e C14=11fe75aa C15=a23c8f5d C16=48e03261 C17=e2957354 A1=23dec4d0 A2=590998ba A3=0d051c85 A4=43acebde A5=d7908676
hu2026memory status=read tldr=4917d6f2 related=719eb47f limitations=0d11cb00 experiments=d789759b C1=d21c2ce9 C2=f627225b C3=f52e5f69 C4=66000029 C5=d2a9c9cf C6=416b287a C7=f13d6414 C8=6bee15d3 C9=430ed0f1 C10=6d4fc89e C11=6ab3a8da C12=790c2913 C13=0e8cae27 C14=74c25ec1 C15=c35c5e2c C16=7d322039 C17=d37ebdb2 C18=2cc76827 C19=54290813 C20=71e0459a C21=b67f568b C22=4146b28f A1=abf622f3 A2=743203f2 A3=902967e7
huang2026harness status=read tldr=60951b29 related=f5cc28fd limitations=79faf0ed experiments=d789759b C1=5c2da322 C2=67ef5d58 C3=29a54bd0 C4=891e8a3f C5=8f2f4356 C6=db6fb93d C7=2b2000ab C8=1efebd2b C9=d957ff78 C10=6b4b7282 C11=426c05dc C12=105c3348 C13=2ee2153f C14=2e59f7c1 C15=e1ae2795 C16=22554508 C17=3af80f5f C18=3b704493 C19=a41fcfea A1=acf31a17 A2=b7f28c04 A3=445e07bc A4=9c5817d0 A5=344d69b4 A6=bad41b36 A7=e3c1e68a A8=e6bc4f72 A9=a3354cb7
hutchins2022block status=read tldr=ff93cb10 related=9c63aefa limitations=eb6013e6 experiments=d789759b C1=246449f6 C2=0e0ed407 C3=78e1d732 C4=dfb5ae06 C5=c865ed2a C6=09198245 C7=b53f5b38 C8=2a1bbf63 C9=69cc5cd4 C10=bd492fff C11=99a0abe9 C12=26b69764 C13=0ec5f2da C14=7d153b12 C15=8567ae8a C16=a087b5b5 C17=7916e321 C18=c62a5fb6 A1=ad35e6c5 A2=31bc24db A3=e8a89b92 A4=8e6d7e4d A5=8a816cfb
jimenezgutierrez2024hipporag status=read tldr=2c91b172 related=caea4f75 limitations=56c7de6a experiments=d789759b C1=7ed97bb3 C2=44d1f887 C3=854c3599 C4=535e490a C5=1d0671f9 C6=35cdd292 C7=92ec8872 C8=74c3f00e C9=8a01f49d C10=dffeaaac C11=ec2ed531 C12=90c8b0d8 C13=e6ca8440 C14=d006db69 C15=4e9d9720 C16=c879575e C17=811841df C18=c533f310 A1=0ae51c96 A2=2b48e70f A3=47452dbf A4=49cf8dc6 A5=ccb6d9de
jimenezgutierrez2025nonparametric status=read tldr=460b4b27 related=24d3cab7 limitations=e1880dce experiments=d789759b C1=8827df82 C2=29e44eba C3=4ef7b607 C4=1dff629a C5=b2645644 C6=b1f0b0d6 C7=d5ec1b68 C8=5d6e24f2 C9=cff79b32 C10=ca9fe1d4 C11=1dfd8e31 C12=ae94bbe9 C13=44062973 C14=40ee8af7 A1=a2e745be A2=5ee9f222 A3=17b933da A4=caac3b0e A5=4e3d5fdb A6=7edd5b14
kalman1960filtering status=read tldr=d0569961 related=3ec9bf0a limitations=7643254f experiments=d789759b C1=e51d0447 C2=adfbfbae C3=b58cde92 C4=42c3264f C5=5d54c660 C6=8d6a6ee1 C7=135c6e1f C8=701659c5 C9=9d646810 C10=04ff21af C11=ccebbc18 C12=30195846 A1=121af2f9 A2=24905da0 A3=9af6d812 A4=b698ba50 A5=09f02a26 A6=9a38ed70 A7=2a03535d A8=70bdcec8 A9=012bb3d1 A10=bdbf0138
kapturowski2019recurrent status=read tldr=b589e274 related=dbf1d7ac limitations=076f1a78 experiments=d789759b C1=9ddf011c C2=fed4deb4 C3=bca3074d C4=f573d6df C5=5fa9a9c4 C6=03dd7a63 C7=99338773 C8=d09a40ef C9=78568c81 C10=4572a466 C11=466ffa4c C12=edd0e860 C13=74994a38 C14=1844d52f C15=6721b2d5 A1=6e0f5410 A2=522ead4a A3=7af6a7b1 A4=6f5f7418 A5=406bb45f A6=b4587f6c A7=9a10e464 A8=6b9719da A9=ead75c41 A10=2cd72463
karpukhin2020dense status=read tldr=4a735a9b related=455dc09e limitations=4f963e40 experiments=d789759b C1=5db57800 C2=dc33b4f0 C3=b44356ca C4=b78f15f6 C5=44e87c46 C6=bca4afee C7=a0efeba7 C8=4d1ce1c3 C9=5b3b6004 C10=3f1d16be C11=49237d1a C12=d4871b3b C13=bf73bd35 C14=0c489e71 C15=d8942f88 C16=091f11a4 A1=731536f8 A2=f79e380e A3=b86e6d9a A4=044392e6 A5=694b4af7
katharopoulos2020transformers status=read tldr=574b1051 related=15f07da5 limitations=0d0d927b experiments=d789759b C1=d8ffa67a C2=270d49e7 C3=1d7b4786 C4=2bc221cd C5=e5f8ad78 C6=0bd7dcd0 C7=51cc1323 C8=241cfb17 C9=f81702e4 C10=d6e5101d C11=2576e622 C12=65ae4387 C13=ad69fb17 C14=a47245b6 C15=a7939615 C16=9a787766 C17=5e08004b A1=b77b74a7 A2=269ada28 A3=92c0b91a A4=46224640 A5=c5d0acac A6=a44158d3 A7=f1ead4a8 A8=e068a9ab A9=26f8e239 A10=262ff036
kim2024compressed status=read tldr=e88b5d09 related=d28ca6f3 limitations=93fd28ce experiments=d789759b C1=762edeb3 C2=d8a9df00 C3=a4d19584 C4=6ea992bb C5=e738abaf C6=0626d7ef C7=c0f63ac4 C8=0bed61fe C9=554b7c7c C10=05a6da7f C11=dbcda802 C12=b67f1404 C13=8d4a0710 C14=cec16bce A1=fc82ec6a A2=25cf068d A3=da5ef74b A4=e292ccc7 A5=b787f28a A6=8ef0f63a A7=49ff071f
lanham2023faithfulness status=read tldr=bb2ca330 related=9d6701da limitations=972daf47 experiments=d789759b C1=bbcb831f C2=2e4a6539 C3=75022a7a C4=d394f414 C5=7f49b36f C6=b61a2e57 C7=7a61173d C8=e50e4fa3 C9=ca6f515b C10=b2dc5924 C11=0917d3d8 C12=ec3d4979 C13=0bbc9c77 A1=f43ab027 A2=ae89fad4 A3=641ebdc8 A4=b90de372 A5=b32d9f68
lcmteam2024concept status=read tldr=f856ca50 related=e0ac06d3 limitations=ac261beb experiments=d789759b C1=bda6b301 C2=f2990fc0 C3=f0f9cc27 C4=f65f7f4e C5=e093430d C6=5f292794 C7=bcbd9a01 C8=d63ed644 C9=ac78510f C10=1e341c19 C11=fddce365 C12=4f0a2cac C13=1b8b39f9 C14=e037a007 C15=ddcf51ee C16=8453f0bb A1=d39f2f28 A2=2353fd04 A3=63e2709a A4=950d4d12 A5=b3923141
lewis2020bart status=read tldr=b57b609c related=273042de limitations=269fc43b experiments=d789759b C1=3c969ec3 C2=2ee91d14 C3=083a1727 C4=e78c45a0 C5=6fead01e C6=b5727743 C7=b7fd1f5a C8=177145e4 C9=952559a2 C10=79d7cd6f C11=d35c36b3 C12=3a52f1c1 C13=d205178b C14=2f32886b C15=1e2d6f8e A1=06ccf796 A2=dbfb9f99 A3=b4a9466f A4=30932384 A5=2e7fb972
lewis2020retrieval status=read tldr=ebafe0c0 related=6a69fc46 limitations=91145e76 experiments=d789759b C1=f44295fa C2=98ffe8fc C3=80632e42 C4=9f84873b C5=606ceaaa C6=4decd7f8 C7=80762286 C8=ff5b7543 C9=7997906c C10=01e715a8 C11=d1a62748 C12=2efbd19f C13=e6b21184 C14=406efd6a C15=06760617 C16=5cf486df A1=82fced5b A2=1146f928 A3=1cf8af02 A4=e1d774b9 A5=773af857
liu2024mobilellm status=read tldr=d898aed8 related=d2f781b4 limitations=0a565114 experiments=d789759b C1=8d1942b1 C2=940798e3 C3=33b00626 C4=8542f58d C5=0a8f2dbf C6=36044a4d C7=7b19de52 C8=675df026 C9=12531ead C10=91cdfc05 C11=064f1a85 C12=4bdf9684 C13=22f1ba4d C14=8bae9053 C15=5a9e1d5b C16=9f60523c C17=d8de6b55 A1=41b63821 A2=5cf4163d A3=d8ace8ae A4=e9f15283 A5=756830f1 A6=4186e8ba A7=3e4a2601 A8=c4805e77 A9=9538adbd A10=22412ca8 A11=cfbe88c4
liu2025deliberation status=read tldr=9cca722d related=b414e3ea limitations=fe1193d0 experiments=d789759b C1=29578027 C2=a0ca37d3 C3=36747c58 C4=5ce59bf4 C5=34df6205 C6=22c45ecb C7=9e52e67f C8=61019f20 C9=10fbcec3 C10=08698494 C11=417fa439 A1=089014f1 A2=752ae875 A3=6bc59573 A4=0ebf5c40
maharana2024evaluating status=read tldr=f78b84fd related=a054cb63 limitations=863c60bf experiments=d789759b C1=6436de63 C2=5ec01f1e C3=5dfddda1 C4=ab72b2d8 C5=2531b3d3 C6=ad92a6f3 C7=d273a2f8 C8=507e89b4 C9=d70e6151 C10=ae7ae5a9 C11=910c87d2 C12=1aa2f794 C13=261c897f C14=e21864de C15=348d632e C16=20eb9d92 C17=d1724f0a A1=7c04f22f A2=0389d75a A3=25d14039 A4=3e503ab2 A5=cb9e7e7d A6=fe6ab361 A7=9410ae6d A8=f1e766f8 A9=ca1cb4ac
merrill2024expressive status=read tldr=1fdf2284 related=9ab20f64 limitations=ab4be076 experiments=d789759b C1=3fe15eeb C2=1fb6d5f8 C3=160d7d6b C4=175aff83 C5=dd71dc73 C6=a90c77e5 C7=b4ec856d C8=8aad6693 C9=4713ffdf C10=eabb01f9 C11=25e2eb6f C12=13fb1337 C13=bdea5acb A1=0ef5f2b9 A2=a2eac483 A3=55fb2ce0 A4=0c635506 A5=50f45b93
mnih2014recurrent status=read tldr=08494bb2 related=7ce74824 limitations=8d7916e2 experiments=d789759b C1=ef2c998f C2=ae6da377 C3=ea5df3ae C4=6e59b12a C5=d9ba501c C6=c00bbfa8 C7=5bf31ce8 C8=6977a1ef C9=146d13ef A1=45181d70 A2=27c4fba4 A3=7363d35c A4=7c6b8b71
mnih2015human status=read tldr=3e07a3a8 related=49fc12b9 limitations=7e761d15 experiments=d789759b C1=cb9323e3 C2=e4e2eb39 C3=2f63559e C4=790e63bf C5=0971d113 C6=bc21d6a7 C7=5e4c1018 C8=50d5d501 C9=6da9b941 C10=6ca706e1 C11=b6863e68 C12=38c2c3f6 C13=ebc77f48 C14=86c02f34 C15=000f3e2c C16=3959e6f5 C17=8aea4ccf A1=27091eab A2=44ddd134 A3=a55c2266 A4=cb93f754 A5=c22ac887 A6=dd79ebaa A7=7401463a A8=c265766e
morad2023popgym status=read tldr=65707669 related=114b7a15 limitations=ba393da9 experiments=d789759b C1=18b5937e C2=a8e5c1e3 C3=a21a176f C4=29ea8ea3 C5=df027406 C6=863dee15 C7=ed009a4c C8=acca67d7 C9=58cf8ea0 C10=46eeb1da A1=d5a56e07 A2=51276d4f A3=fb231497 A4=97393bfe A5=5eee002e A6=8b7a6d19 A7=1aebf63e
mu2023learning status=read tldr=3ba03bf4 related=f0c6c507 limitations=7192fbd4 experiments=d789759b C1=6149767c C2=1e3cb0d0 C3=ba57c603 C4=9a15c40e C5=b3a3756c C6=7700fbc4 C7=58ec3ba4 C8=84a55cd1 C9=959b9ea3 C10=2328af18 A1=9bfc3aad A2=fe1fe0e8 A3=532e755e A4=bb6a44bf A5=db349d5e
ni2023decoupling status=read tldr=fb08f74c related=49374052 limitations=99da83f0 experiments=d789759b C1=0366e07d C2=e44db97f C3=da422685 C4=259386ee C5=ef593d15 C6=01909771 C7=e6237eda C8=87978079 C9=c9fcab07 C10=3d0b4b09 C11=62692c5c C12=3ab1e449 C13=78483703 C14=c5d1a470 C15=7fca3d44 C16=dccdfae1 A1=603cf8b6 A2=b0680a58 A3=1dffdb0c A4=868b7db6 A5=2b812de1 A6=6c76e0a5 A7=d5d4d248 A8=0c740357 A9=2f395728
packer2024memgpt status=read tldr=ee7f9b5b related=4fe54ef0 limitations=802b8caf experiments=d789759b C1=cc68d930 C2=438acdd8 C3=08dbd860 C4=28d16781 C5=0c910755 C6=fc0bd67e C7=68592c2b C8=21e4eafb A1=57d98f8c A2=e7212575 A3=7b487489 A4=3eb98cbb A5=9b6632a9 A6=27772656
parisotto2020stabilizing status=read tldr=d79eadae related=93307cfd limitations=9f755def experiments=d789759b C1=ee0c8a0a C2=01c8fced C3=10106274 C4=e0457321 C5=e30fa44f C6=9eb32a3a C7=d9705395 C8=3750bc86 C9=dee3276a C10=ae278d0c C11=701773bd C12=d039e157 A1=504e988b A2=a0b65cf2 A3=d45dbb6b A4=c2a829f7 A5=081e4cdd A6=175e5053 A7=c2588b2e A8=64ea5afc A9=8f6af8b6 A10=c0d4ffed A11=0c9a635e A12=f2730a12
pascanu2013difficulty status=read tldr=8bb216bd related=277556c9 limitations=5804989a experiments=d789759b C1=1f1df05b C2=eb538a82 C3=88cf77f8 C4=06f7d704 C5=19150f80 C6=54052cea C7=2fad2dd5 C8=d4aed04b C9=36727cf8 C10=cc7d54c0 C11=2bf48ae2 C12=6ec3f35c C13=76bf5f82 C14=b90fc989 C15=53acc52a A1=75f1eabd A2=be634387 A3=3507f218 A4=ca3353c5 A5=c73c0706 A6=e0081459 A7=7a1643e5
pasukonis2023mazes status=read tldr=0987d2b9 related=263b8ab5 limitations=717d5bd4 experiments=d789759b C1=b68dd7f5 C2=de930896 C3=6e6433f7 C4=ce03462b C5=1040d6e7 C6=4af11227 C7=d5bc77f1 C8=af51c7f2 C9=daf4de7f C10=80fffc7b A1=f35ef333 A2=6a2bb5db A3=985e02ea A4=3b469084 A5=8c8992f5 A6=7c1db274 A7=ea00ea72 A8=08713337
pfau2024dot status=read tldr=882e58c9 related=dc2bd090 limitations=141d5ada experiments=d789759b C1=9ee2cd7d C2=21828807 C3=36daf633 C4=8317d7e5 C5=d04c4d22 C6=65bf3d67 C7=8f9ad95c C8=37a3e7f9 C9=bae0128a C10=f77f14a8 C11=362428e5 C12=81ccc64b A1=189c157f A2=7bb47ee1 A3=0cd2d91d A4=d5c060cc A5=474ea9ab A6=6c2ecded A7=4762710e A8=cf4224a3 A9=fb4784db
pleines2025memorygym status=read tldr=dcdaae76 related=2b4390be limitations=7900de1d experiments=d789759b C1=7abda011 C2=7ec84edd C3=700cc23e C4=804042cb C5=5e3b634d C6=cc466f31 C7=10fb81e1 C8=717e68df C9=9c8dba32 C10=8f52e8a1 C11=00e33677 C12=2111868f C13=c8760a5a C14=4f2aa4eb C15=16f42431 C16=0c7dbbfa C17=54f1f0ea A1=d85d6d80 A2=9d2ecf6e A3=7b925c4f A4=eb774e6a A5=42075158 A6=c594ae13 A7=5e52cb32 A8=649e84ff
rae2020compressive status=read tldr=6815d847 related=e4f4d67a limitations=383bfdaa experiments=d789759b C1=37e32440 C2=c252735a C3=2c7117ce C4=990469ec C5=53f91ad0 C6=870d1933 C7=75f65e37 C8=82791af2 C9=8ebb9634 C10=3c7c095d C11=7b3dd58a C12=5b015d68 C13=36d35895 A1=1dec6065 A2=03ad618f A3=ee429d9f A4=17278583 A5=54ba9792
ramsauer2021hopfield status=read tldr=edd46373 related=ed967854 limitations=3ec005ec experiments=d789759b C1=3917297f C2=c046c0a2 C3=211f6831 C4=c52ac1ac C5=15239498 C6=f128a4da C7=06d12a9e C8=ec3bce37 C9=afcffc85 C10=67c39426 C11=16760bfd A1=66a9f977 A2=b1c0cf37 A3=1d44e901 A4=d1aab2ba A5=eed394ba
rasmussen2025zep status=read tldr=b5d89860 related=faa52307 limitations=9a0722f1 experiments=d789759b C1=e3bfde3c C2=945540b0 C3=3aaa6abf C4=35e31b6f C5=4bcddb5c C6=ad8e82fd C7=8ddb3a69 C8=bffe4075 C9=6f9255e4 A1=77cdbd66 A2=8fc0f45f A3=2f07709a A4=684a993a A5=76ba9a80
ryoo2023turing status=read tldr=3138351b related=d4987a52 limitations=ad4b2b60 experiments=d789759b C1=8f0510b8 C2=c321e2d5 C3=1a70f864 C4=5c69308f C5=3e41092d C6=0440c558 C7=8ce81c88 C8=41485845 C9=4c98fdbb C10=c32ec23e A1=5ff6ed33 A2=74436224 A3=1145ed82 A4=5d068c58 A5=f8a3cc58 A6=bc5577d5 A7=181f64f2
samsami2024mastering status=read tldr=2d679e8e related=d83bfd2a limitations=5b61fa31 experiments=d789759b C1=d395ced2 C2=a2e692b3 C3=51922e84 C4=ffd4acc9 C5=3971202b C6=0f351982 C7=3230857c C8=073cb4e2 C9=ad5afe25 C10=cc43093e C11=113cd7b7 C12=fc4cd6ca C13=2045aa9f C14=158f3490 C15=156c713c C16=04412db8 C17=e3e4e6f2 A1=10022e49 A2=d643d45a A3=ac49de95 A4=f5b4c496 A5=a04d94ab A6=82c9eb09 A7=737ed8e6 A8=075d9c6d
sarthi2024raptor status=read tldr=74d264ee related=7b109acd limitations=c340422c experiments=d789759b C1=c2806b21 C2=25f38b1b C3=52485d41 C4=b60b343e C5=3a23e7f4 C6=06962c63 C7=5fdaad0a C8=d4462612 C9=2209e73c C10=0b69b49f C11=20d043ec C12=7e4b32eb C13=a3aaced5 C14=57a56e89 A1=218f6291 A2=69b2e09e A3=35909438 A4=a6748523 A5=89ac3ea2
savinov2019episodic status=read tldr=27c2ad55 related=59e1d855 limitations=9f9d28b0 experiments=d789759b C1=896adcf9 C2=bdd69891 C3=3efaac47 C4=a327249e C5=594db0d6 C6=cfe4c5ab C7=076d07eb C8=4e3c23a8 C9=2fb0c9b7 C10=0d91ee24 C11=0ebffa00 A1=2d6320df A2=e96a63c5 A3=85ae2bd2 A4=3563714e A5=6937a75a A6=cfc32098 A7=b3caa853
schwarzschild2021algorithm status=read tldr=f3cfde3a related=02725686 limitations=2f9b8e52 experiments=d789759b C1=d00ebd96 C2=281c758c C3=6a589e1f C4=00c435b1 C5=4dd42124 C6=9b948436 C7=b965ad47 C8=de03f858 C9=81600b40 C10=e8724ec2 C11=25bb42d2 C12=600561ee C13=5302e417 C14=ee8d71f7 C15=63de9256 A1=a245f813 A2=61587e56 A3=8a58ce59 A4=34ca538f A5=52373f1a A6=6fcedd08
sen2026chronos status=read tldr=3c2c7fae related=e79a8ecf limitations=77214850 experiments=d789759b C1=7dffcb01 C2=d28aa3d2 C3=f4980f6f C4=a818053a C5=daf820f1 C6=0b13dda3 C7=ae5830e9 C8=e8de44ef C9=a237d077 C10=8a934f5f A1=44154634 A2=e62f3e8c A3=e6427c83 A4=d2de4972 A5=7bb68a65
sen2026grep status=read tldr=103ebd34 related=a7bf3fd9 limitations=f4d40a12 experiments=d789759b C1=a3157ff5 C2=6ea45c1f C3=0f83221d C4=1012936a C5=3be2317f C6=45ce815d C7=b5628cc0 C8=a160180d C9=0d6bd9b8 C10=d34e8540 C11=92614ae0 A1=869e8f95 A2=1242d960 A3=6920be11 A4=3a93731e A5=7cccbb6f
shi2015convolutional status=read tldr=30070e34 related=a5678e3c limitations=892f8c82 experiments=d789759b C1=5f22adfa C2=4ffad8c6 C3=d87bd9a4 C4=482dcc70 C5=caa42af7 C6=75e7057f C7=091a3745 C8=7d6de661 C9=d54a68e8 A1=ef0b0377 A2=d1c0a28d A3=64670ed8 A4=bae09d68 A5=977543d7 A6=63ed74d3
staniszewski2026transform status=read tldr=70e20cd3 related=b6f5b1ed limitations=00283d68 experiments=d789759b C1=44eb5a03 C2=19528500 C3=83dc0748 C4=f864f933 C5=d08ff415 C6=dbd86a95 C7=666777f8 C8=fffa69e1 C9=ee35155b C10=2eac50af C11=ea608688 C12=04bf8900 C13=fbe0e56c C14=99b55799 C15=75f2cb4e C16=4b307a4f C17=a73df2e7 C18=b449d8aa C19=beb2fdf6 C20=d6fdd594 C21=e0a212fc C22=58cae04b C23=5b795573 C24=fd84b871 A1=8f958c2c A2=e24c8a7c A3=f40ebef8 A4=d81b6e7c A5=fce3e573 A6=b289b093 A7=74f438d8
sukhbaatar2019adaptive status=read tldr=ccfe403a related=1d60d8a2 limitations=822c2d72 experiments=d789759b C1=1f4d3b68 C2=dd4c82c2 C3=95ac1530 C4=ce40792d C5=242fbe48 C6=af238915 C7=b7a19d40 C8=c26ce501 C9=edf637fe C10=0be32fec C11=89afbe57 C12=35bccb30 A1=0af8df1a A2=8f8e9617 A3=4c9468d8 A4=bcc83b73
takens1981turbulence status=read tldr=f77eadfb related=a1da968f limitations=3d6b1c9c experiments=d789759b C1=bc50bc44 C2=2c3a5b81 C3=1999a2ac C4=2594fb9a C5=5f630d55 C6=e21e6894 C7=9e8c63f1 C8=07b8699e C9=18e9e666 C10=119b2298 C11=4ec2ced8 A1=680d3ad5 A2=5eca35cc A3=4a2b5085 A4=37cfe2ce A5=759a0203 A6=fc2dfa7e A7=eef910ed
trivedi2023interleaving status=read tldr=ee103d85 related=d03329a2 limitations=a85acafc experiments=d789759b C1=755026fb C2=ecfe9847 C3=7b2b0eef C4=71dd601d C5=47746a46 C6=743a30a9 C7=187682bd C8=e29dbd60 C9=8565da4f C10=5a1bed3c C11=dbfbff25 C12=90ebcfa5 C13=02afe7bd A1=b92f6a4d A2=2acdd4fa A3=de34fb5a A4=2d3c6872 A5=9c5c3b69 A6=16d80135
vaswani2017attention status=read tldr=e1320333 related=bd5a386d limitations=34be06b8 experiments=d789759b C1=99a95dd5 C2=8aa31347 C3=e26d0484 C4=a27f73c7 C5=7f8bf092 C6=5ee2dbc4 C7=e17bfe39 C8=5802ddd9 C9=6c0a60d1 C10=d42d8508 C11=2dc9313f C12=e7a25061 C13=040e200a C14=8f181ac7 C15=5c08ac4c C16=f7b56a75 C17=3dca2d01 A1=c95a3ed8 A2=9be30ec1 A3=df179fdb A4=1dd8be88 A5=16580596 A6=da50890c A7=66581977 A8=5e9091cb A9=aec1192f A10=739987a8 A11=c29cbfb4 A12=9f991316 A13=4618d18d A14=594da114 A15=d486a2f9 A16=76c266a2 A17=d74bf2d8 A18=6f411c87
wang2025kblam status=read tldr=791b7f66 related=f13abe06 limitations=a304ddf4 experiments=d789759b C1=3cf7ac60 C2=042ff922 C3=9335a884 C4=43a232da C5=e6b7d0b3 C6=2f07ea58 C7=6108d996 C8=b6f0fb1c C9=9e7871e2 C10=45ee701d C11=d25266a0 A1=f1b7e864 A2=238daa3b A3=eb1b8137 A4=88b2b7fa A5=550e08a9 A6=13e94c1e
wu2022memorizing status=read tldr=9835f152 related=f18cba08 limitations=ba6be238 experiments=d789759b C1=d979e7e0 C2=9da5c172 C3=4a46b611 C4=bf7889ee C5=ff76df2e C6=1ce585b2 C7=920413b6 C8=91b06a13 C9=18b8ad30 C10=a8e7d317 C11=95f78d07 C12=0484cfeb C13=0b50c823 C14=1abc1a87 A1=9ace61ec A2=6a267673 A3=d5c0e178 A4=1cc1ac63 A5=7ed59421
wu2025longmemeval status=read tldr=3d49ca8a related=bbddee9f limitations=1555e072 experiments=d789759b C1=68bae29e C2=5ee39f63 C3=bfcf4f38 C4=e83f16bc C5=cfebc368 C6=c5daf159 C7=d432dadf C8=525ad91f C9=ae9c9a4d C10=4ce23cdd C11=47902e1c C12=f107c4ae C13=6340912f C14=cd2d7830 C15=e1a2b0ac C16=e3482647 C17=e669ae64 A1=d58371d9 A2=b74c1852 A3=98d7c2b9 A4=923dfd9d A5=9ef1b0ea
xiong2021approximate status=read tldr=2eb130dd related=fc9ac3bd limitations=5fa0041e experiments=d789759b C1=4e10e788 C2=bc274bdd C3=ae8d124a C4=afd54c89 C5=d487af75 C6=d229b996 C7=221d3c1b C8=5f7b9d16 C9=546e0ad2 C10=461181b1 C11=c4193655 C12=9587560e C13=d8e7cad4 C14=48eba158 C15=a308f847 C16=1b551b01 A1=eb854890 A2=aa85cc1c A3=d0583f81 A4=1ca578e7 A5=8b02eb14 A6=b35286aa
xu2022goldfish status=read tldr=1d3eac37 related=972020f9 limitations=b527a106 experiments=d789759b C1=71170c91 C2=c904f64a C3=637c08bc C4=547d5f6c C5=77af884a C6=6d6852f8 C7=06bbc155 C8=b93f3849 C9=6043a208 C10=ceb88250 C11=ada4b595 A1=78e2caf8 A2=eafe05bf A3=f5daacc9 A4=5b898892 A5=b9aca82d A6=c4a051f2
xu2025amem status=read tldr=1deb5f1e related=e9a89b28 limitations=852fdb9e experiments=d789759b C1=9616a63d C2=ee5c6081 C3=ccd49ec8 C4=aee2fdb8 C5=7e2401a5 C6=734fdae2 C7=ebddd251 C8=c0ff803f C9=7f319644 C10=b7cb028e C11=7768893c A1=f970bdc0 A2=2cc2f155 A3=27712ac1 A4=2175ddf8 A5=7ed15ea0 A6=3333a1fd
yang2018hotpotqa status=read tldr=b3146904 related=1c2f4d2e limitations=a5f7bb7f experiments=d789759b C1=ad84bfc9 C2=6baa1ea2 C3=7f52c356 C4=dddf0fa0 C5=9c725914 C6=fe83f111 C7=8c67b16c C8=c8ef9007 C9=93e502fc C10=6d12f236 C11=daf2961e C12=fc5f435d C13=0fcd9c14 C14=b983d749 C15=a3460281 C16=01cb4e43 A1=383c19ce A2=a8b6b5d1 A3=e07ea985 A4=6460354c A5=b03d00dd A6=3c0a10b7
yang2026phase status=read tldr=95bff208 related=6f42ed76 limitations=f945d286 experiments=d789759b C1=74c5802c C2=3653cb77 C3=22a3c8a6 C4=936b1b21 C5=abd3fcd0 C6=da29c4aa C7=cd11994d C8=fb334677 C9=b1912f69 C10=270d71a2 C11=f6aa0951 C12=9041e627 C13=fec94ca1 A1=31261871 A2=c5eece3e A3=963c0679 A4=f178058f A5=059d0dc7 A6=4e49c3a9
yu2024chainofnote status=read tldr=cbdb7521 related=3d83768e limitations=6742b133 experiments=d789759b C1=8d5d9fe5 C2=aec0aee7 C3=0332bf05 C4=04909cfb C5=d0ba2a9b C6=ca804e8d C7=c5ccd4c2 C8=12afa1b7 C9=ed3c9509 A1=bceb41ae A2=622e8171 A3=29d4f0df A4=f677f14c A5=05ccd9dd A6=044e032f
yu2024distilling status=read tldr=91e451c7 related=f74d49be limitations=814d0b0d experiments=d789759b C1=d8a2513d C2=8b09d459 C3=63350999 C4=1e08e310 C5=364954e0 C6=e8473109 C7=54bd0110 C8=16fbfb6f C9=8785b14c C10=d65ea6ef C11=82bcb4a8 A1=ca9b9a96 A2=84d9c95a A3=9883bcb2 A4=e68a1c6f
zelikman2024quiet status=read tldr=f496f5de related=cbd50be3 limitations=c05d87b3 experiments=d789759b C1=1d873b91 C2=ed357795 C3=413e4fe9 C4=c0dcb026 C5=76fdae1d C6=b0512531 C7=f1d0bc02 C8=799a294c C9=b97eddce C10=ebf1e8ac C11=6f40fb15 C12=1a5f3569 C13=4bafb64e A1=abd7840b A2=4abba051 A3=df2f10f6 A4=d50144f2 A5=0084fc4b A6=e478cab2
zeng2027cotac status=read tldr=7b47eb6f related=80e1e8da limitations=7f291d32 experiments=d789759b C1=3d12ce8f C2=70c547e8 C3=4551a4f6 C4=4e4c8c57 C5=d35262ef C6=dee082fb C7=270fac04 A1=9250c913 A2=1fc84670 A3=45ea9db8 A4=8f52bcf0 A5=6bf9c8fa
zhang2018personalizing status=read tldr=85570403 related=dd257034 limitations=2cf48bd1 experiments=d789759b C1=11960725 C2=1bb59bf2 C3=a8c3189c C4=daef3545 C5=249a9b7e C6=289eb161 C7=5f3ae14c C8=e6c7235a C9=19314ba9 C10=17fc245d C11=557f2e70 C12=796bf0a4 A1=def9288b A2=c5c320c4 A3=5afd0cbb A4=89dcf0a4 A5=5b083c86 A6=7587fddd
zhang2024beacon status=read tldr=c9037abd related=a1bb4231 limitations=a1aa0d11 experiments=d789759b C1=99ac8470 C2=492fc3fa C3=de89e322 C4=a304e836 C5=88b612c9 C6=20a9b407 C7=6b1fa667 C8=cec4e83a C9=136cbbc0 C10=7ee3e236 A1=f3ed7ab1 A2=053d5ef0 A3=26d31ec3 A4=9dfe9fa9 A5=fc4b5a9f A6=fc8ea01f
zhang2026kdaplus status=read tldr=930493a5 related=1ce327ea limitations=2945b27c experiments=d789759b C1=873ca893 C2=6b86db55 C3=cab81d8a C4=669d11f4 C5=10bba179 C6=e0d9dfbc C7=0d9d340b C8=3102af0b C9=cfcea5f8 C10=b6ee06fc C11=ad27337f C12=ad47bec8 C13=94e51ad3 C14=e420b21a C15=e6780f6d A1=38a5b3a8 A2=713798a4 A3=9d78b260 A4=a555bf32 A5=a5fd1504
zhu2025superposition status=read tldr=2c0e6302 related=99514139 limitations=543a2691 experiments=d789759b C1=f4ccc0b9 C2=d9c85ef2 C3=a572b00b C4=d0c76c21 C5=fc40b0cd C6=93595377 C7=c12769ee C8=d656d219 A1=1d6468aa A2=4a222d36 A3=4e5c14d5 A4=3d728b5a A5=d6ac3eb7
zhu2026superposition status=read tldr=6073c9c8 related=081a3251 limitations=392162ef experiments=d789759b C1=fb80cbd2 C2=a5663f4f C3=d6682ac9 C4=82556e32 C5=6fb53255 C6=c0b90a33 C7=813824e5 C8=e071f160 C9=2aaff6f2 C10=6ad25b22 C11=197fefa5 C12=ffb8a528 C13=9e4617f5 C14=e38c69f7 C15=f31dc5f9 A1=f06b38ee A2=dba434cc A3=2dc7cff1 A4=f4941f63 A5=21aa81f3 A6=db3bb768 A7=77505125
2026-11-27-memory-token-toys status=done plan=91dfa39c results=e018ea55
2026-12-09-first-loop status=done plan=74d5de2f results=f424d1ce
-->

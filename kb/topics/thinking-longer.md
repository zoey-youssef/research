---
id: thinking-longer
title: "Thinking longer: spending more computation per answer"
tags: [test-time-compute, latent-reasoning, thinking-tokens, recurrent-depth, adaptive-computation, chain-of-thought, real-time]
updated: 2026-12-19
---

# Thinking longer

Some models spend more computation on one answer than a single forward pass. This page covers four ways: hidden
reasoning steps, pause or filler tokens, loops that repeat a block of layers, and learned stopping. What the past
is kept in is a different subject: see the memory primer, `kb/primers/memory.md`.

Two things are easy to mix up. Serial computation runs one step after another, each using the last, so it adds
delay. Parallel computation adds work that can run side by side. And some methods fix the amount of thinking when
they are trained, while others let it change at test time.

## Summary

The table sums up the sections below, which cite the claims.

| Way | What it buys | What it costs | Can change at test time? |
|---|---|---|---|
| Text thoughts | more accurate on some tasks | a forward pass per token | stop early or vote; when to think can be trained |
| Continuous thoughts | part of the gain, fewer steps | a forward pass per thought | partly |
| Pause or filler tokens | gains that vary by task, only if trained for | extra work, little extra delay | within limits |
| Looped blocks | harder problems than trained on | delay per loop | yes |
| Learned stopping | steps follow the input | a penalty to tune | it chooses |

- Iterating more at test time can solve larger problems than the ones trained on, mostly shown on toy problems
  with scale-type difficulty ([[schwarzschild2021algorithm#C1]], [[bansal2022overthinking#C2]]), and more loops also
  help a 3.5B looped language model ([[geiping2025recurrent#C1]]).
- Extra passes don't help a network that wasn't built to use them: an ordinary transformer gains nothing from
  them on shifted data in one study ([[gladstone2026energy#C5]]).
- Hidden reasoning is faster than written reasoning and usually less accurate on arithmetic word problems
  ([[hao2025continuous#C1]], [[hao2025continuous#C14]], [[deng2024implicit#C3]], [[deng2024implicit#C6]],
  [[cheng2024compressed#C1]], [[cheng2024compressed#C2]]). On one graph-search task models trained by Coconut's
  curriculum, with or without thoughts, beat written reasoning ([[hao2025continuous#C3]]), and a small
  continuous-thought model also did ([[zhu2025superposition#C4]]).

## Written and hidden reasoning steps

Chain of thought (CoT) writes the steps out as tokens. It helps unevenly: with dialog models it raised accuracy on
7 of 8 multiple-choice tasks, mostly by a little, and the final answer depends on the written steps far more on
some tasks than on others ([[lanham2023faithfulness#C2]], [[lanham2023faithfulness#C3]]). In theory, assuming a
standard complexity conjecture (TC0 ≠ NC1), a number of intermediate tokens that grows with the input makes a
transformer strictly more powerful than none, under ideal hand-built weights and discrete tokens
([[merrill2024expressive#C3]], [[merrill2024expressive#C8]]). Voting over several sampled answers is another way
to pay more: on GSM8K (grade-school maths problems) ten votes raised accuracy at about ten times the tokens
([[yu2024distilling#C11]]).

Training can make a model write its own short thoughts. Quiet-STaR samples a thought after every token of web text
and raised zero-shot maths and commonsense accuracy, at a large compute overhead
([[zelikman2024quiet#C1]], [[zelikman2024quiet#C12]]). Longer thoughts in training gave mostly better scores, but
this compares separately trained models, not one model given more time ([[zelikman2024quiet#C3]]).

Continuous thought feeds a hidden state back as the next input instead of choosing a word.
- On two logic tasks Coconut (a GPT-2 finetuned this way) matched or beat CoT with far fewer tokens; on GSM8K it
  stayed below CoT ([[hao2025continuous#C1]], [[hao2025continuous#C2]], [[hao2025continuous#C3]]).
- It needs written reasoning chains to learn from: without the staged curriculum it does no better than answering
  directly ([[hao2025continuous#C4]]).
- On GSM8K the chained thoughts beat the same number of pause tokens, so serial compute mattered there; on the
  logic tasks it did not appear to ([[hao2025continuous#C5]]).
- So the logic-task wins mostly don't need latent thoughts. On ProsQA, the same curriculum with no thoughts scored
  95.5, with pause tokens 96.6, and with steps removed and nothing added (iCoT) 98.2, against Coconut's 97.0 and
  CoT's 77.5 ([[hao2025continuous#C3]]). ProntoQA is similar ([[hao2025continuous#C2]]).
- Forcing more thoughts out of the same ProsQA model (a graph-search task) raised accuracy, about 86% to 96%
  ([[hao2025continuous#C10]]). That sits uneasily with the no-thought result above: thoughts matter to a model
  trained to use them, though a model trained without them does nearly as well.
- A thought can hold several options at once, like a breadth-first search: shown by probes
  ([[hao2025continuous#C11]]), by a hand-built construction ([[zhu2025superposition#C2]]) and in a simplified
  training analysis ([[zhu2026superposition#C4]]).
- A middle-layer version on LLaMA2-7B got 18% on GSM8K against CoT's 32%, in a tenth of the time
  ([[cheng2024compressed#C1]], [[cheng2024compressed#C2]]).
- A second model can instead produce the latent vectors in parallel: with a frozen 2B model, 64 of them raised
  GSM8K from 21% to 31% ([[liu2025deliberation#C3]]). Its note records that running it asynchronously is argued,
  not tested ([[liu2025deliberation]]).

The opposite direction moves the reasoning into one forward pass.
- Training on a teacher's hidden states solves 5×5 multiplication at about two thirds to three quarters of the
  speed of answering directly, given a deep enough model ([[deng2023implicit#C1]], [[deng2023implicit#C4]],
  [[deng2023implicit#C5]]).
- Removing written steps a few at a time solves up to 9×9 at the speed of answering directly
  ([[deng2024implicit#C1]], [[deng2024implicit#C3]]); on 11×11 full removal fails, and stopping part way trades
  accuracy for speed ([[deng2024implicit#C7]]).
- On GSM8K the gap to written reasoning stays large ([[deng2023implicit#C3]], [[deng2024implicit#C6]]), and
  copying only the final outputs of CoT gained nothing there ([[yu2024distilling#C10]]).

## Pause and filler tokens

A pause token is an extra input position that gives the model more work before it must answer. The work is mostly
side by side, so the added delay should be small. Its authors argue this without timing it
([[goyal2024pause#C14]]); in one 7B setup on GSM8K, pause tokens took 0.35 to 0.37 s a query against 0.33 s without
([[cheng2024compressed#C3]], [[cheng2024compressed#C2]]).

- Pauses trained in both pretraining and finetuning beat standard training on 8 of 9 tasks for a 1B model
  ([[goyal2024pause#C1]]). Gains vary: small on GSM8K, but SQuAD (question answering) went from 36.4 to 55.9 and
  CommonSenseQA from 26.9 to 34.8 ([[goyal2024pause#C2]], [[goyal2024pause#C3]]). The pause count, 10 or 50, was
  picked per task on the reported score ([[goyal2024pause#A5]]).
- The count can differ somewhat at test time, but with no pauses the trained model breaks down
  ([[goyal2024pause#C9]], [[goyal2024pause#C10]]).
- Added only at finetuning, they give mixed results ([[goyal2024pause#C4]]). Untrained filler gives nothing
  ([[goyal2024pause#C6]], [[lanham2023faithfulness#C6]]).
- On synthetic tasks small models can compute with meaningless dots ([[pfau2024dot#C1]]), but training on dots alone
  doesn't teach it ([[pfau2024dot#C6]]). Ordinary one-step-after-another written steps didn't carry over to dots
  ([[pfau2024dot#C7]]); steps that split the work into parallel parts did ([[pfau2024dot#C8]]).
- Filler adds less power than CoT in theory ([[pfau2024dot#C9]]).

## Loops: repeating a block of layers

A looped model applies the same weights again and again, so the loop count can change after training.

- Trained on short sums and small mazes, convolutional nets that loop solve longer and larger ones with more
  iterations, far better than ordinary deep nets ([[schwarzschild2021algorithm#C4]],
  [[schwarzschild2021algorithm#C9]]). With the fixes in the next point, nets trained on 9×9 mazes solve 97% of
  59×59 ones ([[bansal2022overthinking#C4]]). On chess puzzles the gain is under one point
  ([[schwarzschild2021algorithm#C11]]).
- Too many iterations can destroy the answer. Re-reading the input at every step and training from random
  intermediate states stopped this, up to 512-bit sums from 32-bit training, counting only runs that fit the
  training data ([[bansal2022overthinking#C2]], [[bansal2022overthinking#C8]]).
- What predicts whether more loops help is path independence: ending in the same state from any starting state
  ([[anil2022path#C3]], [[anil2022path#C4]]). On prefix sums, mixed starting states and random depth in
  training improve it ([[anil2022path#C6]]).
- The loops must be used: with only as many test steps as in training, longer problems stay unsolved
  ([[anil2022path#C12]]).
- Huginn, a 3.5B looped language model trained with no CoT data ([[geiping2025recurrent]]), improves with more
  loops ([[geiping2025recurrent#C1]]). At its 180B-token checkpoint it beats a fixed-depth twin of the same size and
  data on all nine tasks tried ([[geiping2025recurrent#C5]]), but at 32 loops against one pass, so compute is far
  from matched ([[geiping2025recurrent]]). Some tasks saturate at 8 to 16 loops, others near 32
  ([[geiping2025recurrent#C7]]). Getting it to use the loops at all depended on normalisation and initialisation
  choices ([[geiping2025recurrent#C12]]).
- A deep equilibrium model (DEQ) solves for the state the loop would settle on. It saves training memory and runs
  slower ([[bai2019equilibrium#C8]], [[bai2019equilibrium#C10]]); a looser solver tolerance trades accuracy for
  speed ([[bai2019equilibrium#C12]]). A neural ODE has a similar tolerance knob ([[chen2018neural#C3]]).
- In principle a shallow looped transformer can run a program, with compute set by the loop count, not the depth.
  The weights are set by hand; nothing is trained ([[giannou2023looped#C4]]).

## Learned stopping

Here the model decides how many steps to take.

- Adaptive computation time (ACT) lets a recurrent net choose its number of updates per input, with a penalty on
  time ([[graves2017adaptive#C2]]). It helped a lot on parity, logic and addition, halved sorting error at about
  nine times the computation, and did little for character prediction on Wikipedia, where errors were measured on
  the training set ([[graves2017adaptive#C5]], [[graves2017adaptive#C7]], [[graves2017adaptive#C8]],
  [[graves2017adaptive#C10]], [[graves2017adaptive#C12]]). The penalty weight is hard to choose
  ([[graves2017adaptive#C4]]).
- PonderNet makes stopping probabilistic. On parity it was slightly more accurate than ACT (about 0.97 against
  0.96) with slightly fewer steps (2.7 against 3.1), and it extrapolated to inputs with more nonzero entries where
  ACT stayed at chance ([[banino2021pondernet#C2]], [[banino2021pondernet#C6]]). On a question-answering suite
  (bAbI) it solved all 20 tasks in 1658 steps against 10161 for a Universal Transformer with ACT
  ([[banino2021pondernet#C7]], [[banino2021pondernet#C8]]).
- The Universal Transformer adds per-position halting to a looped transformer. Halting helped word prediction over
  long contexts ([[dehghani2019universal#C6]]) and slightly hurt translation ([[dehghani2019universal#C13]]).
- A rule added after training can also stop: stop a token when successive loops agree. In Huginn the mean loop count
  differed by category of question ([[geiping2025recurrent#C13]]), with no significant loss on a chat benchmark
  ([[geiping2025recurrent#C14]]), and starting from the previous token's state saved steps
  ([[geiping2025recurrent#C16]]).
- A model can also learn when to write a thought. A game agent trained to think only where acting directly failed
  did better than never thinking on Minecraft, a racing game and 2048, but not on Doom; always thinking was best only
  on 2048 ([[wang2025gametars#C16]]). Its authors report it thinks at decision points and skips routine steps
  ([[wang2025gametars#C17]]). This is not a result under a deadline: the racing game and 2048 pause while the model
  computes, so thinking cost no game time, and for Doom it isn't stated ([[wang2025gametars#A17]],
  [[wang2025gametars#A19]]).

## Other ways to spend compute

- An energy-based transformer refines each prediction by gradient steps. More passes and picking the best of several
  candidates reduce its loss out of distribution ([[gladstone2026energy#C5]], [[gladstone2026energy#C9]]), but its
  loss is often worse than a transformer's at the small sizes tried, and training costs several times more
  ([[gladstone2026energy#C2]], [[gladstone2026energy#C4]], [[gladstone2026energy#C14]]).
- Game agents can spend compute on search. In MuZero on Atari, gains stopped at about 100 simulations per move, and
  the policy alone already plays well ([[schrittwieser2020mastering#C6]], [[schrittwieser2020mastering#C7]]). This
  page doesn't survey search.

## Time budgets in games

- A vision-language model's answer can arrive after the game has moved on
  ([[zhang2026videogamebench#C4]]). In one real-time game, reasoning models lost most of their score compared with
  paused play, while two non-reasoning models stayed level ([[zhang2026gameverse#C10]]).

## Where results disagree

- Do extra tokens help? Trained pauses help ([[goyal2024pause#C1]]); untrained or finetune-only filler mostly does
  not ([[lanham2023faithfulness#C6]], [[hao2025continuous#C6]], [[goyal2024pause#C4]],
  [[cheng2024compressed#C3]]). A likely reason (our reading) is whether the model was trained with them from the
  start, but the setups also differ in task, size and base model. Pause embeddings trained for a frozen 2B model
  gave a small GSM8K gain (22.4 against 21.4) and worse next-token perplexity, where latent vectors reached 26.8
  ([[liu2025deliberation#C5]]).
- Does thinking help small models? Prompted dialog models under 13B gained little from CoT
  ([[lanham2023faithfulness#C10]]); models of 7B and smaller gain when trained for it, by short thoughts
  ([[zelikman2024quiet#C1]]) or by a curriculum, with or without thoughts ([[hao2025continuous#C3]]). The tasks
  differ too. Coconut's GSM8K gain over answering directly shrinks on larger models (31.7 against 26.0 on a 3B,
  43.6 against 42.2 on an 8B; [[hao2025continuous#C15]]).
- Hidden or written steps? On a graph-search task the curriculum-trained models, with or without thoughts, beat
  CoT; on GSM8K CoT beats continuous thought ([[hao2025continuous#C1]], [[hao2025continuous#C3]]). The theory for
  tokens doesn't cover fed-back vectors ([[merrill2024expressive#A1]]).
- Is a stopping rule needed? ACT needs a time penalty or it ponders as long as it can ([[graves2017adaptive#C2]]).
  Nets with input re-reading and random starting states converge and need none ([[bansal2022overthinking#C1]]),
  and there, in preliminary runs, a run-time penalty of another form generalised worse
  ([[bansal2022overthinking#C10]]). The second is for
  fixed inputs with one right answer ([[bansal2022overthinking#A4]], [[bansal2022overthinking#A7]]).
- Does learned stopping pay off? Clearly on synthetic tasks, little or not at all on some language data
  ([[graves2017adaptive#C12]], [[dehghani2019universal#C13]]), though it helped on other language tasks
  ([[dehghani2019universal#C7]]); on the control set of that last test, fixed steps beat halting
  ([[dehghani2019universal#C7]]).

## What it means for us

Untested. None of the test-time loops, pauses, continuous thoughts or learned stopping on this page was measured
with reinforcement learning from pixels. The nearest result that was, on a different way of spending compute, cuts
against expecting much: in MuZero on Atari extra search stopped helping early and the policy alone played well
([[schrittwieser2020mastering#C6]], [[schrittwieser2020mastering#C7]]).

One idea for later: a policy whose core loops, stops early on easy frames, takes more loops on hard ones, and starts
from the last frame's state. That hard frames get more loops, and gain from them, is unsupported: more iterations
solve harder instances of toy problems, where harder means larger or higher rated
([[schwarzschild2021algorithm#C1]]), and the exit rule's step counts differ by category of question without showing
that they follow difficulty ([[geiping2025recurrent#C13]]). The warm start also saved little, 0.2 to 1.2 steps
([[geiping2025recurrent#C16]]). The idea combines results from language modelling and toy problems:

### Compatibility: a policy that thinks longer on hard frames

Assume:
- S1: a new frame arrives at every decision, and the action is due within a fixed time budget
- S2: the policy is trained by PPO from pixels, possibly after imitation of human play
- S3: the output is one action, not an answer the size of the input
- S4: the game is partly observed and more than one action can be right

| Claim | Assumptions |
|---|---|
| [[schwarzschild2021algorithm#C1]] | [[schwarzschild2021algorithm#A1]], [[schwarzschild2021algorithm#A2]], [[schwarzschild2021algorithm#A3]], [[schwarzschild2021algorithm#A4]], [[schwarzschild2021algorithm#A6]] |
| [[geiping2025recurrent#C13]] | [[geiping2025recurrent#A1]], [[geiping2025recurrent#A2]], [[geiping2025recurrent#A3]], [[geiping2025recurrent#A4]] |
| [[geiping2025recurrent#C16]] | [[geiping2025recurrent#A1]], [[geiping2025recurrent#A2]], [[geiping2025recurrent#A3]], [[geiping2025recurrent#A4]] |
| [[bansal2022overthinking#C12]] | [[bansal2022overthinking#A1]], [[bansal2022overthinking#A4]], [[bansal2022overthinking#A7]] |

Union: S1, S2, S3, S4, [[schwarzschild2021algorithm#A1]], [[schwarzschild2021algorithm#A2]], [[schwarzschild2021algorithm#A3]], [[schwarzschild2021algorithm#A4]], [[schwarzschild2021algorithm#A6]], [[geiping2025recurrent#A1]], [[geiping2025recurrent#A2]], [[geiping2025recurrent#A3]], [[geiping2025recurrent#A4]], [[bansal2022overthinking#A1]], [[bansal2022overthinking#A4]], [[bansal2022overthinking#A7]]

| Pair | Status | Gap | What would close it |
|---|---|---|---|
| [[geiping2025recurrent#A1]] / S1 | unverified | step counts vary by token and latency was not measured, so a deadline may be missed | experiment: time the loop with a cap on the loop count |
| [[geiping2025recurrent#A1]] / S2 | unverified | random loop counts and truncated gradients were trained on text, not by RL | experiment: PPO with a looped core and random loop counts |
| [[geiping2025recurrent#A2]] / S2 | conflicts | the result is from language modelling at 3.5B | experiment: the same loop and exit rule in a small game policy |
| [[geiping2025recurrent#A4]] / S2 | unverified | the stabilising choices may not be the ones a small RL net needs | experiment: ablate them in the policy |
| [[schwarzschild2021algorithm#A1]] / S3 | conflicts | the nets are convolutional with outputs shaped like inputs | paper: looped networks with a pooled action head |
| [[schwarzschild2021algorithm#A2]] / S4 | unverified | difficulty is size or rating; nothing says what makes a frame hard | experiment: whether extra loops improve play on any set of frames |
| [[schwarzschild2021algorithm#A3]] / S2 | conflicts | training is supervised with a label at every position | paper: looped networks trained by RL |
| [[schwarzschild2021algorithm#A4]] / S2 | unverified | the answer is picked by the net's confidence, taken to track correctness | experiment: whether policy confidence tracks good actions |
| [[schwarzschild2021algorithm#A6]] / S4 | conflicts | the problems are deterministic, fully observed, with one answer | paper: test-time iteration under partial observation |
| [[bansal2022overthinking#A1]] / S3 | conflicts | the nets are convolutional with outputs shaped like inputs | paper: looped networks with a pooled action head |
| [[bansal2022overthinking#A4]] / S1 | unverified | the input is held fixed within a solve; a frame changes between decisions | experiment: warm-start across frames and measure recovery |
| [[bansal2022overthinking#A7]] / S4 | conflicts | the problems are deterministic, fully observed, with one answer | paper: test-time iteration under partial observation |
| [[geiping2025recurrent#A1]] / [[schwarzschild2021algorithm#A1]] | unverified | harder problems were solved by convolutional nets, early exit shown in a transformer | experiment: compare both cores on one task |
| [[geiping2025recurrent#A1]] / [[bansal2022overthinking#A1]] | unverified | self-correction was shown in convolutional nets, early exit in a transformer | experiment: compare both cores on one task |

While the conflicts are open, the idea is a conjecture. The loops also have to fit the worst case, not the mean
step count, or the action is late.

## Gaps

- paper: adaptive computation or test-time loops in an RL agent, with the decision deadline counted. The nearest
  here: an agent trained from a pixel grid with stacked attention blocks needed more blocks for longer puzzle
  branches and coped with longer chains than trained on, but did not iterate longer at test time
  ([[zambaldi2018relational#C1]], [[zambaldi2018relational#C5]]).
- experiment: whether extra loops improve play on hard frames at all, before learning when to stop.
- experiment: the measured latency of pauses, continuous thoughts and loops at the sizes a game policy uses.
- paper: intermediate supervision for latent reasoning when there is no written chain, as in play data
  ([[hao2025continuous#A1]]).

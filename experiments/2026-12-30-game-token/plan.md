---
id: 2026-12-30-game-token
title: game-token - does a transformer that is told its game copy three teachers in one network better than today's?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 1500
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-30
---

# game-token - does a transformer that is told its game copy three teachers in one network better than today's?

**In short**

- **Question:** today's network copies the teachers of Gunbird, Gunhed and Batsugun worse when it must hold all three, above all Gunhed. Does a transformer without convolutions, told its game by a token, do better?
- **What runs:** both networks learn from the same stored games, six starts each, on the Mac. A trial before it sets the learning rates.
- **"Better"** means at least 0.03 more of the distance to Gunhed's teacher closed, clearly beyond luck, and no real loss in the other two games.
- **It takes about 23 hours.** An early stop can end it after the first start.
- **What it can't say alone:** whether the token is the reason. That needs three more starts of the same transformer with one vector for all games, only if the transformer is better, and only on Zoey's word.
- **What to expect:** one chance in four for "better". That is a feeling, not a calculation.

**Approved by Zoey, 2026-12-30:** one question at a time (six starts each, the token's own test only afterwards), squares of 8x8 pixels because bullets are small, the token in both ways, and the trial for the learning rates.

## Hypothesis

**I expect the transformer to come out "unclear" or "no useful gain" more often than "better".** No paper's claim is under test.

- **For it:** all of its weights but a few hundred numbers are shared, and those tell every layer which game it is; attention over squares did as well as convolutions where one network copied many games (P2).
- **Against it:** transformers without convolutions want much data (P3), our pictures already show which game it is (P6), and 4,000 updates are few.

## Premises

- P1: One network of about a teacher's size, about 90% shared, copied 3 Atari games at 105.1 and 116.9% of single-game agents [[rusu2016policy#C6]] (prior: value learners and small own parts there, so it shows that copying can work, not that ours will)
- P2: On stored play of 41 Atari games transformers gained with size, 56 to 126% from 10M to 200M weights [[lee2022multigame#C3]], and cutting frames into squares did as well as convolutions before the transformer [[lee2022multigame#C16]] (prior: ours has 1M weights, and far less data)
- P3: Without strong regularisation a pure vision transformer on mid-sized data falls a few points below convolutional networks of its size [[dosovitskiy2021image#C7]], and with less data it overfits more [[dosovitskiy2021image#C8]] (prior: photos there, a million pictures and more)
- P4: Learned, 2D and relative positions barely differ, and having no positions is clearly worse [[dosovitskiy2021image#C11]]; reading out from a token or an average works about equally well, at different learning rates [[dosovitskiy2021image#C12]]; smaller squares help steadily [[dosovitskiy2021image#C13]] (prior: photos there)
- P5: A learned vector for each task can steer one network over 80 tasks, better when its length is limited, 54.2 against 46.6 [[hansen2024tdmpc2#C6]]; similar tasks end up with similar vectors [[hansen2024tdmpc2#C5]] (prior: robot control from state vectors, and no comparison without a task vector)
- P6: Agents can mostly infer their task without being told, on 10 robot tasks [[gallouedec2024jack#C10]] (prior: our three games look different, so the picture tells them apart)
- P7: Agents that were told their task still learned under half of 10 and of 50 robot tasks; correcting the gradients helped [[yu2020gradient#C11]], [[yu2020gradient#C10]] (prior: learning from reward and state vectors there, not copying)
- P8: Odds on stored actions correlate at most weakly with play beyond the most basic skills [[simateam2024instructable#C14]] (prior: 3D worlds with human play there)
- P9: Without the large last layer, reading out an average instead, a network of today's kind did better on unseen levels with fewer weights [[trumpp2025impoola#C2]] (prior: one game at a time from reward, so only a hint that we can drop that layer)
- P10: Attention over a picture map was the best or tied on six of seven StarCraft mini-games [[zambaldi2018relational#C8]] (prior: it sat on convolutions there; our own test of that kind on Gunbird was unclear, 1.08 times with a range of 0.97 to 1.20)
- P11: The stored copy test's gap in Gunhed, 0.092 at 4,000 updates, comes from one start; how far two starts differ is unknown, and 0.01 to 0.04 is assumed (prior: our run 2026-12-29-three-games; the spread was never measured)
- P12: An update on 256 pictures takes 0.195 s with today's network and 0.83 s with the transformer (prior: our timing on this Mac, 2026-12-30)
- P13: Warm-up raised the best learning rate of a transformer, and steadied a changed convolutional network [[godbole2024playbook#C16]] (prior: translation and photos there; that it does no harm to today's network is assumed)
- P14: A learning rate chosen on one game and 1,500 updates also suits three games and 4,000 (prior: a stated choice, not tested)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before anything is trained. They advise; Zoey decides.

**The number** is the distance closed: 0 is an untrained network, 1 the teacher itself. It is 1 minus the network's mean Kullback-Leibler distance from the teacher's odds, divided by a fixed yardstick: the stored untrained distances, **1.022 in Gunbird, 0.505 in Gunhed, 0.373 in Batsugun, the same for every network.** It is measured on 1,024 pictures of each game, from 10 games kept aside. The last version counts, after 4,000 updates, not the best look.

### The marks

Gunhed, the mean over the starts. The 95% range uses the spread between starts of all networks that copy three games, taken together (Student's t). It covers luck between starts, not between games: every start is judged on the same 10 games.

| Reading | Rule |
|---|---|
| **The transformer (C) is better than today's network (T)**, the main one | at least 0.03 better, the range above 0, and at most 0.02 worse in Gunbird and in Batsugun. The transformer with one shared vector (B) is better by the same rule |
| **The token helps** (needs B) | C at least 0.02 better than B, and the range above 0 |
| **No useful gain** | not "better", and the range ends below 0.045, half the stored gap |
| **Unclear** | anything else. It isn't "no" |
| **The gap is back** | T at least 0.07 behind today's network on Gunhed alone (T1). **Gone:** at most 0.05 behind. Between: open |

**Early stop.** It stops when C's mean lead over T in Gunhed is no more than 0 after start 1, 0.01 after start 2, or 0.015 after start 3. Then the answer is "no sign of a useful gain", not "no". A number that isn't finite also stops the run.

**The odds,** simulated, with the other two games truly equal:

| Two starts differ by (standard deviation) | 0.01 | 0.02 | 0.03 | 0.04 |
|---|---|---|---|---|
| C closes the whole gap (0.09): "better" | 100% | 92% | 76% | 61% |
| **C closes half (0.045): "better"** | **99%** | **82%** | **49%** | **27%** |
| C is no better: "better" all the same | 0% | 0% | 1% | 2% |
| C is no better: "no useful gain" | 100% | 94% | 65% | 42% |
| The gap is truly 0.092: "back" | 98% | 85% | 75% | 69% |
| It stops early though half the gap is closed | 0% | 9% | 23% | 33% |
| It stops early when C is no better | 97% | 87% | 81% | 78% |

With the stop, "better" for half the gap falls to 99, 77, 44 and 24%.

### Outcomes

The first row that fits counts.

| Result | What it leads to |
|---|---|
| **The trial's stop, or the early stop** | No sign of a useful gain from this transformer with this training. Back to the talk: a small own part for each game, or attention after the convolutions |
| **C better** | A gain, cause open. Then B, three starts on the same pictures (8.6 h), if Zoey wants the cause. The speed and memory test on the PC needn't wait for it |
| **C better, B trained, and the token helps** | C is the candidate: the PC test, then a three-game run. Before that, today's network with the same game vector, three starts: the token may help it as much, at a fraction of the cost |
| **C better, B trained, the token not shown to help** | If B is better than today's too: the transformer is a gain by itself. If not: a gain, cause open. In both cases on with C and its token, which is nearly free |
| **The gap is gone** | Today's network may do, and Gunhed's gap was largely luck. It rests on one start of T1: two more first (0.5 h) |
| **No useful gain** | As the first row. To learn why: the transformer on Gunhed alone (B1), three starts, and two more of T1 (3.4 h). If it is behind T1 too, the transformer copies worse as such, else sharing is the problem |
| **Unclear** | Zoey's decision. I'd stop there |

### Tolerances

None: nothing here is a verdict on a claim, and a second run of 23 hours isn't planned. The pictures and their order are the same in every run; the Mac's GPU doesn't promise the same last digits.

## Method

### Networks

| | Network | Games | Starts |
|---|---|---|---|
| **T** | today's: convolutions and a last layer, 2.4M weights, not told its game | three | 6 |
| **C** | the transformer with a vector for each game, 1.0M weights | three | 6 |
| T1 | today's | Gunhed | 1, beside the first start |
| B | the transformer with one vector shared by all games | three | later, 3, on Zoey's word |
| B1 | the transformer | Gunhed | only to explain "no useful gain", 3, on Zoey's word |

**The transformer** (`gthrl.squares.Squares`): squares of 8x8 pixels, four frames in colour stacked in each; width 128, 4 blocks, attention heads 16 numbers wide; a learned vector for each of the 280 squares. **The game enters in two ways.** Action and value are read only from the token's own final state, which starts as the game's vector. And a second vector of 32 numbers, brought to length 1, scales and shifts both normalizations of every block. A game's own part is 160 numbers. The layers for action and value are today's (`gthrl.policy.ActorCritic`).

**Equal weights would be the wrong yardstick:** 2.3M of today's 2.4M sit in the last layer, which does 1.5% of its arithmetic. The transformer does about twice the multiplications.

### Data and recipe

- **Data:** the 100 stored games of each teacher from 2026-12-29-three-games, with the odds of every decision, held to their hash. Gunbird's and Gunhed's teachers are at 80M frames, Batsugun's at 40M. The pictures come from playing the stored buttons back. Before anything trains, each teacher must say on them what was stored, and an untrained network must stand at the yardstick.
- **Split:** 90 games to learn from, 10 kept aside, the same as in the stored copy test.
- **An update:** 256 pictures of each game, all three games in every one, Adam, the gradients of all games cut to 0.5 together. The transformer learns in parts of 64 pictures, which gives the same gradient.
- **Learning rate:** it rises on a line over the first 200 updates, for all networks alike (P13), and falls on a cosine to 5% at the end.
- **Length:** 4,000 updates.
- **Pairing:** all networks of a start learn from the same pictures in the same order. A start changes the first weights and the order. The order depends only on the start's number and the update's, so B can be trained on the very same pictures weeks later; each reading carries a fingerprint of them. To make that possible, the pictures held in memory (1,024 of each game, each used three times, one decision in six) are thrown away and filled anew every 500 updates.

### Steps

1. **Prepare:** the pictures kept aside, and the two checks of the data.
2. **Memory:** the three networks of the first start for 500 updates. If their memory, drawn on to 4,000 updates, would pass 7.5 GB, the run stops. A single rise isn't drawn on, and after an interruption the step begins again. The guard itself, 7.5 GB at any moment, holds in every step.
3. **Trial:** Gunhed alone, one start of its own, 1,500 updates, the rates 0.0001, 0.0003 and 0.001 for each of the two networks. It learns from 80 games and is judged on **10 other games**, so the marks' games stay unseen.
   - **Today's network keeps 0.0003,** the rate behind the stored gap, unless another is at least 0.05 better.
   - **The transformer takes its best rate;** if 0.0003 is within 0.01 of it, 0.0003. If the best is at an edge, one more step beyond it is tried (0.00003 or 0.003).
   - **Stop and talk** if the transformer, at its rate, is 0.15 or more behind today's network at its own.
4. **Starts 1 to 6,** with the early stop after the first three.
5. **The wrong token,** after each start, on C, at no training cost: each game's pictures with each other game's vector, through both ways at once, then through one at a time. "Used" means at least 0.05 worse in some game. It shows that the network *relies* on the token, not that the token *helps*: only C against B shows that.

**Every step is a process of its own.** It saves itself every 250 updates and when it is told to stop, and goes on from there with the same pictures (the memory check begins again). `./run.sh --pause` frees the graphics card and the memory within seconds, `--go` goes on, `--stop` ends it; the same command as at the start goes on after a stop or a restart of the Mac. A step that dies is started again as long as it gets further each time.

### What it can't show

- **Learning from reward,** where the pictures come from the agent's own play, and the critic, which isn't trained here.
- **How it plays:** odds on stored actions said little about play elsewhere (P8). Nor does anything here test a fourth game.
- **Whether the last 0.08 of Gunhed costs ships.** The three-game run on the PC shows that.

### Checks

In `src/checks/`, before every run: every row of the marks, the stops, the trial's rules and the outcomes; the step in parts against the whole; the learning rate; the order of the pictures, also after a stop; the order of the steps with made-up readings, to each end the plan has; and the whole run, small, on two made-up games, with planted faults. The smoke takes a little over a minute: it starts 15 processes, one after the other, and none of its checks depends on time.

## Budget

| | Hours |
|---|---|
| Prepare, and memory over 500 updates | 0.5 |
| Trial | 1.3, or 1.7 with a step beyond an edge |
| Six starts, 3.6 each, and T1 | 21.6 |
| **In all** | **about 23.5** |
| Stopped after start 1 | 5.7 |

These are sums from P12, with 4% added for looks and waiting.

**Measured on 2026-12-30, after the approval,** over 60 updates on the Mac: 2.98 s for an update of T and C, 3.19 s with T1; 0.69 s for one of the trial with today's network, 2.39 s with the transformer; 11 s for new pictures every 500 updates; at most 6.74 GB. Drawn on, by hand: prepare and memory 0.5 h; trial 1.3 h, or 1.7 h with a step beyond an edge; the first start 3.6 h and the others 3.4 h each. That is **about 22 h in all**, and 5.4 h when it stops after start 1.

No reproduction run is planned. It uses the Mac's GPU for all of it, up to 7.5 GB of memory and about 1 GB of disk, and stops under 3.5 GB free. No downloads: the packages are in the cache.

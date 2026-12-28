---
id: 2026-12-28-retries-copy
title: retries-copy - does an agent improve by learning from its own games with retries, more than from its plain games?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 1000
budget_downloads_mb: 100
ci_smoke: false
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-28
---

# retries-copy - does an agent improve by learning from its own games with retries, more than from its plain games?

**In short**

- **Question:** in a game with retries, an agent that lost a ship went back a few seconds and tried again until a try lived. Does the agent that made these games play better after learning from them, more than after learning from its plain games, when nobody may retry?
- **Test:** in Gunbird and Gunhed, agent 1 learns on from its own weights, once from 40 games with retries and once from 100 plain games, cut to the same number of decisions. Then each plays 100 new games without retries.
- **Before any training:** the games with retries are played back from their stored sticky draws and checked, and points and shooting are compared on the same stretch of the game.
- **One round first.** If the retry side loses at least as many ships a minute in both games, it stops there. Otherwise a second round.
- **A pass is a lead, not a finding:** one agent a game and two trainings a side show only large effects. It takes about 30% fewer ships lost to pass reliably.
- **Three marks changed after the plan's review,** before any training. They are listed below and approved with the plan.

**Words used here**

- **Plain games:** the agent's 100 stored test games, starts 1000 to 1099, no retries.
- **Games with retries:** 40 a game, starts 1000 to 1019, 20 of each kind. In **own** all tries are the agent playing on with fresh chance. In **pushed** every second try also holds one random direction for 0.25 to 1 second.
- **Ships a minute:** ships lost per minute with a ship in play. Lower is better.
- **Sticky buttons:** the test rule that keeps the last frame's buttons on a random quarter of the frames.
- **The same stretch:** Gunbird's stage 1; in Gunhed everything before the first mini-boss.
- **The same places:** the stretch in pieces, 10 seconds each in Gunbird and 200 pixels each in Gunhed. The retry side's points are divided by what the plain side earns in the same time at the same places.
- **Times plain:** the retry side's number over the plain side's.

## Hypothesis

**I expect "no use for copying" or "unclear"** (about 45% and 35%), "teach hiding" 10%, "improve" 10%.

- **For it:** on the same stretch the games with retries lose 81 to 100% fewer ships than plain play, and with other sticky draws the kept buttons live through the same spot in 60 and 61% of replays, against 49 and 43% for the agent's fresh moves.
- **Against it:** that is only somewhat better than what the agent does there anyway. Most decisions in these games are the agent's own, unselected. So the examples that teach something are few among many that don't.
- **The plain side has nothing new to learn:** its buttons are draws from the agent's own probabilities. So it shows what the training itself costs, and it should stay close to the agent.

No paper's claim is under test.

## Premises

- P1: Policies raised on trajectories found by going back were above average human on all 11 hard games tried [[ecoffet2021return#C2]] (prior: 10 billion frames of playing on, not plain copying)
- P2: Search used only to collect the training games raised the median score from 46.7% to 66.7% [[hamrick2021planning#C1]] (prior: another algorithm with a learned model, on mostly deterministic and fully seen tasks; ours has sticky buttons)
- P3: Trajectories found by going back can rest on luck that no policy can follow [[ecoffet2021return#C14]] (prior: argued by the authors, untested)
- P4: A copy that got 91% of the buttons right [[kumar2026brawl#C1]] still won 2 of 300 hard games [[kumar2026brawl#C2]], so the networks are judged by playing
- P5: Saved states of both games go on bit for bit (prior: measured and reviewed on 2026-12-27, 310 restores)
- P6: A copy that learns from buttons alone gets close to its agent in play with the recipe used here (prior: measured on 2026-12-27 from fresh weights, in Gunbird with the agent at 40M frames, ships lost at 0.93 and 0.91 of the way from random play to the agent)
- P7: In Gunhed the mix of buttons alone lowers the ships lost (prior: measured on 2026-12-27, a player that never looks got 0.45 of the agent's gain over random play)
- P8: On the same stretch the games with retries lose 81 to 100% fewer ships a minute than plain play (prior: measured and reviewed on 2026-12-27, two agents a game)
- P9: From the same spots with other sticky draws, the kept buttons live in 60 and 61% of replays and the agent's fresh moves in 49 and 43% (prior: measured and reviewed on 2026-12-27, 48 and 60 losses)

## Success criteria

No claim is tested, so there are no verdict lines. The marks were fixed before anything ran.

**"Times" means the retry side over the plain side.** Ships a minute are counted over whole games, each side the mean of its trainings. Points a minute are read at the same places, all games of a side together.

| Reading | Rule | Then |
|---|---|---|
| **Retries improve the agent that made them** | In both games: ships at most 0.8 times, both retry networks under both plain ones, points at least 0.9 times, **and fewer ships a minute than the agent itself on the same 100 starts** | Next: the same test from fresh weights. Only that decides whether such games go into the training pile. Later: let the improved agent retry, and learn again |
| **They teach hiding** | Ships at most 0.8 times and both retry networks under both plain ones, in both games, but points under 0.9 times in either | Not for copying. Use their later places as practice starts, and their pictures for next-picture practice |
| **No use for copying** | Ships above 0.95 times in both games | The same. First ask whether tries that live most often do better |
| **Unclear** | Anything else | They stay out of the pile. No third round. **It doesn't mean "no gain"** (see the odds) |

**Stop after round one** if the retry side loses at least as many ships a minute in both games. Otherwise round two.

**The order of the rules,** on the networks trained when the test ends:

1. **The guard:** if in either game the plain side gets under half of the agent's gain over random play, in ships a minute, that game says nothing. The reading is "unclear".
2. **The table above.**
3. **The blind player,** in Gunhed: if it loses no more ships a minute than the retry side, "improve" and "hiding" become "unclear". It doesn't touch "no use".

**Changed after the review, and approved with the plan:**

| Change | Before | Why |
|---|---|---|
| Points are read at the same places | On the stretch as a whole | Points a minute fall along Gunbird's stage 1 and rise along Gunhed's way. An agent that only lives longer would read as "hiding" in Gunbird, and real hiding could be covered up in Gunhed. The number for the whole stretch is reported beside it |
| "Improve" also needs fewer ships than the agent itself | Only the plain side is compared | If the training harms both sides, 0.8 times the plain side can still be worse than the agent |
| The guard comes first, and the blind player blocks only "improve" and "hiding" | A game says nothing in both cases, without an order | The stop rule and the guard could contradict each other, and a retry side as bad as the blind player would have turned a clear "no use" into "unclear" |

**Places with little play:** a place counts only if each side has at least 1 minute there with a ship in play. The report says how much of the retry side's time counts.

**What the same places don't even out:** a ship that lives longer keeps a stronger weapon, and so scores more at the same place. In the free check the games with retries earn 1.18 times the points of plain play at Gunhed's same places (1.21 with pieces of 100 pixels, 1.11 with 400), with a mean weapon power of 0.88 against 0.60. So in Gunhed the mark can still miss mild hiding. The share of frames with the shot down is shown beside it.

"No use" means for copying only. As practice starts for an agent that plays on, these games could still be worth a lot.

### What the marks can show

**The odds of each reading,** for the same true effect in both games and equal true points. From the agents' 100 stored plain games (`analysis/odds.py`), with a spread between trainings of 3 to 10%:

| True ships, times plain | Improve | Hiding | No use | Unclear |
|---|---|---|---|---|
| 1.0 | 0% | 0% | 52 to 80% | 20 to 48% |
| 0.9 | 0 to 1% | 0 to 1% | 1 to 12% | 87 to 99% |
| 0.85 | 0 to 5% | 0 to 2% | 0 to 4% | 88 to 100% |
| 0.8 | 17 to 23% | 1 to 8% | 0 to 1% | 74 to 76% |
| 0.75 | 36 to 86% | 3 to 17% | 0% | 11 to 47% |
| 0.7 | 56 to 96% | 4 to 23% | 0% | 0 to 21% |
| 0.6 | 69 to 96% | 4 to 30% | 0% | 0 to 1% |

- **A false "improve" is very rare. A real gain of 10 to 20% mostly reads "unclear".**
- **The spread between trainings is a guess.** Nobody has trained the same recipe twice. The nearest pairs in the copy test differ by 1 to 5%, from fresh weights.
- **True points of 0.9 with ships at 0.7** read "hiding" in 61 to 74% and "improve" in 19 to 26%.
- **An effect in one game only** (0.7 in one, 1.0 in the other) reads "unclear" in at least 98%.
- **The stop rule:** with no effect it stops in about 25%, so expect round two. At a true 0.9 it stops wrongly in 0 to 6%.
- **In Gunbird the 0.8 asks for about a third fewer losses in stage 1.** Who gets past it meets stage 2, where plain play loses 4.8 ships a minute instead of 1.32. In a simple model (`analysis/stage1.py`), 30% fewer losses in stage 1 give 0.81 over whole games, 35% give 0.79. Ships a minute on the stretch are reported beside it.

### Tolerances

Training on the Mac's graphics card doesn't repeat bit for bit, and no criterion has a verdict to reproduce. What must come out again exactly are the checks: every counter of every played-back game.

- tolerance playback_differences: 0

## Method

### The agents and their games

| | Gunbird | Gunhed |
|---|---|---|
| Agent 1 | `four-seed1` of 2026-12-25-color-timing at 80M frames | `four-seed1` of 2026-12-26-gunhed-color at 40M frames |
| Games with retries | 40, 190,938 decisions | 40, 315,713 decisions |
| Plain games | 100, 188,472 decisions | 100, 271,612 decisions |

- They are the agents that made the games with retries. The copy test of 2026-12-27 used Gunbird's agent at 40M frames, so its numbers there aren't this test's baseline.
- Code: the environment, counters and network of 2026-12-26-gunhed-color, imported from that finished experiment at a pinned tree. The 10-minute limit holds in every game.

### Before any training

1. **Playback.** Every game with retries is played from its start with its stored sticky draws. After every decision all counters (score, ships, bombs, place and so on) must equal the stored ones, and score and ships are counted anew.
   - **A planted fault must be caught:** in one game of each kind and each game, one frame at a time gets the other of the two buttons that the sticky rule allows, 20 times.
   - **Some wrong draws change no counter,** for example during a scene, and this comparison can't see them. So the agent itself also plays all 80 games again, with the retry search's own random numbers. Every action and every frame's buttons must be the stored ones. That catches any wrong draw, and shows that the pictures are the ones the agent saw.
2. **Plain games again.** Gunbird's stored test games lack their buttons, so the agent plays all 200 again. Totals must equal the stored ones, and in Gunhed the buttons too.
3. **The free check:** points a minute on the same stretch, games with retries against plain ones. Beside it the shot: the share of decisions that hold it, the share of frames in which it is down, and new presses a minute. Also points at the same places, computed as for the mark. No mark reads the free check itself.

### The training

| | Both sides |
|---|---|
| First weights | The agent's own |
| Learns | The button chosen at each decision. Not the agent's probabilities: they are the same whether a try lived or not |
| Kept aside | A tenth of the starts with all their games: 4 games with retries (own and pushed of 2 starts), 10 plain ones |
| Decisions | The larger side is thinned at random to the smaller side's number |
| Recipe | The copy test's second try: 4,200 updates of 256 decisions, pictures shifted by up to 4 pixels, averaged weights beside the trained ones, learning rate 0.0003 falling to 0 |
| Version played | The averaged weights after the last update |

- **Own and pushed games of one start are the same game** until a pushed try is kept. So whole starts are kept aside, and a check compares the decisions themselves: at most 0.5% of those kept aside may also be learned from. The 40 games hold 167,411 different decisions in Gunbird and 289,286 in Gunhed.
- **One learning rate.** The second try had two and picked 0.0003 in both games, though from fresh weights. The design's time also fits one only.
- **The version with the lowest button error** on the games kept aside is logged, but doesn't play. The two sides could pick it at different times, and then they would differ in training length too.
- **Round two is dealt anew:** other games aside, other thinning, other batches and shifts. "Other first weights" can't be, since both sides start from the agent. The 40 games by one agent stay the same, so the two rounds don't show the luck of the data as a whole.
- **Both sides mix equally many games.** A game with retries is about 2.5 times as long as a plain one, so a playback that finishes one game before the next would give that side's batches fewer different games. Here 16 games a side are open at once, 32 decisions in turn, from saved states. A plain batch still mixes somewhat more games, 24 to 28 against 18 to 20, because plain games end sooner and make room for others.
- **Distance to the agent,** logged for both sides at every look: how far the network's probabilities are from the agent's (KL), on both sides' games kept aside, and how far the weights have moved.
- **Timing** is logged at every look: waiting for pictures, copying, and learning.

### Where this differs from the approved design

- **Marks:** the three changes above, approved since.
- **Training:** one learning rate; the averaged weights at the end play instead of the version with the lowest error; round two has no other first weights.
- **Pictures in memory:** 6,144 a side, always topped up to three quarters, so that a batch doesn't depend on the playback's speed. The second try held 8,192.
- **Blind player:** draws from the shares of round one's learning games, also after round two. The two rounds' shares differ by 0.5% in total.
- **Data:** the larger side is thinned at random. In Gunhed that takes about 12% off the side with retries. In Gunbird the sides are within about 1% of each other.
- **Agents:** Gunbird's at 80M frames, because it made the games with retries.

### The test

- 100 games each on starts 2000 to 2099, sticky buttons on, no retries.
- Beside the networks: the agent, random play, and in Gunhed a **blind player**. It never looks and draws buttons in the shares that the retry side learned from.
- **Shown beside the marks, without a rule:** ships and points a minute on the whole stretch; the plain side's ships over the agent's, as the cost of the training; and ships apart for the 61 test games that begin like a game with retries and the 39 that don't.
- **A harder yardstick than the blind player in Gunhed:** a ship that stands still with the shot held lost 1.18 a minute there on other starts, no more than the agent. No rule reads it. Gunbird needs no blind player: there it lost as many ships as random play.
- Ranges redraw whole games. They cover luck between games, not between trainings.

### Order

```mermaid
flowchart LR
    A[Playback and<br/>its checks] --> B[Free check]
    B --> C[Round 1:<br/>both games]
    C --> D[Test games]
    D --> E{Retry side no better<br/>in both games?}
    E -->|yes| F[Stop, report]
    E -->|no| G[Round 2]
    G --> H[Test games, report]
```

### Checks in `src/checks/`

- **marks:** every reading, the stop rule, the guard, the blind player's rule and the comparison with the agent, on made-up numbers at and beside each limit.
- **deal:** both sides get equally many decisions, whole starts are kept aside, the rounds differ, and decisions that two games share are found (Hypothesis).
- **sticky:** the copied random numbers against known values, and the sticky rule's share.
- **counting:** points, ships and the same places on made-up numbers against sums by hand; a failed job and a full disk stop the run.
- **shift:** the picture shift against a slow one written differently.

### What it can't show

- **Only this agent.** Whether such games help a fresh network is the pile's question, and a later test.
- **The retry side has fewer different starts:** 15 against 28, since a start is only a wait of 1 to 30 frames. In earlier test games that made no difference.
- **It also sees later places** that a network may never reach in the test. Part of its data goes where the test can't look.
- **The kept tries are the first that lived,** not the ones that live most often.

## Budget

- **One full run: about 4 hours with one round, 6 to 7 with two.** Playback, the agent's replays, plain games and free check 50 to 55 minutes on 3 processes. Four pairs of trainings at 45 to 60 minutes each on the Mac's graphics card (300 updates at full size took 0.54 to 0.78 seconds each). About 1,300 test games, 2 hours on 3 processes.
- **1,000 minutes** cover that run, a second full one to reproduce it (up to 7 hours each), and 2.5 hours of smokes and card tests.
- **Downloads:** at most 50 MB a run, for the build tool and the harness's source. Python packages come from the Mac's cache.
- **Disk:** no pictures are stored: they are played back while the networks learn. The run stops before less than 4.5 GB stay free.
- **Memory:** about 5 GB. At most 3 processes work at a time.

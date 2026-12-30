---
id: 2026-12-29-three-games
title: three-games - does one network learn Gunbird, Gunhed and Batsugun together, with our single-game agents as teachers?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 1880
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-29
---

# three-games - does one network learn Gunbird, Gunhed and Batsugun together, with our single-game agents as teachers?

**In short**

- **Question:** can one network learn three games at once, when for each picture the stored agent of that game shows what it would press?
- **What runs:** two agents, 20M frames of each game. Batsugun Special Version is new, so a game's share of each step falls from a half to a third.
- **"Yes"** means: Gunbird and Gunhed about as good as with two games, and Batsugun clearly better than our agents that learned it alone.
- **Expect a coin toss for "yes":** 47% if all goes as well as last time, and 23% "no" by bad luck. The weak part is Batsugun, whose teachers are only 16% better than what it is compared with.
- **What it can miss:** a true loss of 15% in both old games passes as "about as good" in both in 24% of cases.
- **It stops itself half way** if both agents fail in the same game.
- **Memory is tight,** 8.4 to 8.8 of the card's 9 GB by a sum. A 5-minute test on the PC measures it first.

**Approved by Zoey, 2026-12-29:** steps 1 to 3. The night starts by itself only if the copy test says "room enough" and the code review is clean.

**Decided by Zoey, 2026-12-30: the run goes ahead with today's network, although the copy test said "between".** The method and every mark below stay as they were.

- **The copy test, 8,000 updates** (distance to the teacher closed on the 10 games kept aside; one training of each copy). Gunhed missed:

| Game | One network for all three | One network for this game | Gap, at most 0.05 |
|---|---|---|---|
| Gunbird | 0.808 | 0.828 | 0.021 |
| Gunhed | 0.836 | 0.914 | **0.078** |
| Batsugun, 40M teacher | 0.938 | 0.980 | 0.042 |

- After 4,000 updates it was "between" too, with 0.092 in Gunhed. "Between" rules nothing out, so size stays a suspect if a game misses here.
- **What the run is for now:** whether the third game, and with it Gunhed's gap in copying, costs ships in real play. Its numbers are also the yardstick that a transformer would have to beat later.
- **Batsugun's teachers are its 80M agents,** by the rule below: 1.68 and 1.90 ships lost a minute, 1.79 in the mean against 2.11. That is 15% better than the 40M pair, the row of the table that gives "yes" 84%, if teaching works as well as it did with two games. The 47% in this summary was for the 40M pair.

| Step | Cost | What it changes |
|---|---|---|
| **1. Train Batsugun's teachers on to 80M first** (its own task, tonight) | 3.4 h on the PC | If they get no better: nothing, "yes" stays at 47%. 4% better: 60%. 8%: 73%. 15%: 84% |
| **2. Copy test before the night,** at the same time, with Batsugun's 40M teacher | 2.3 h on the Mac | Anything but "room enough" stops everything. Then we talk about another architecture, not only a larger network of this kind |
| **3. The night** | 6.8 h on the PC, 3.4 if it stops itself | The answer |
| **4. Letting the teachers go: not now** | none | `two-games-let-go` ended with "stays in Gunhed, unclear in Gunbird", so the pull stays at a quarter to the end |

## Hypothesis

**I expect all three to be learned, with a small loss in Gunbird and Gunhed that two agents can't show. Batsugun is the likeliest to stay unclear.** No paper's claim is under test.

- **For it:** two games with teachers came close to them (P1), and the games' gradients hardly pull against each other (P2).
- **Against it:** each game now has a third of every step, not half. And without teachers, mixing many games cost others a lot (P3, P4).

## Premises

- P1: With the pull kept at a quarter, two agents reached 1.24 and 1.50 ships lost a minute in Gunbird and 1.07 and 1.00 in Gunhed after 20M frames of each, 3 and 7% behind their teachers (prior: our run 2026-12-28-two-games-pull-stays, 100 test games each)
- P2: The gradients of Gunbird and Gunhed stand at about a right angle to each other, cosine -0.001 and 0.004 (prior: our run 2026-12-27-two-games; Batsugun was never measured beside them)
- P3: One agent on 57 Atari games reached a median of 59.7% of human level [[espeholt2018impala#C11]], single-game agents 191.8% [[espeholt2018impala#C9]] (prior: 200M frames a game and no teachers, so it is a warning, not a forecast)
- P4: On 3 Atari games one network that learned them jointly reached 83.5% of single-game agents, and one that copied teachers 105.1 to 116.9% [[rusu2016policy#C6]] (prior: value learners, and the copying there had no reward of its own)
- P5: With one expert per task, a student on 30 tasks scored 44.8 to 73.8 where one without teachers scored 24.1 to 51.9 [[schmitt2018kickstarting#C9]] (prior: a larger network than its teachers' and billions of frames)
- P6: A pull that never fell ended near the teacher, 41.2 and 40.8 against 39.7, and most pulls that fell to 0 ended higher [[schmitt2018kickstarting#C5]] [[schmitt2018kickstarting#C6]] (prior: constant weights of 1 and 2 there, a quarter here)
- P7: Holding on to a weak older policy can stop an agent from improving [[wolczyk2024forgetting#C10]]
- P8: Batsugun's teachers lose 2.18 and 2.04 ships a minute at 40M frames, against 2.52 and 2.48 at 20M, 2.75 for the best ship that doesn't look and 3.65 for random play; they pass stage 1 in 20 and 38 of 100 games, against 8 and 7 at 20M (prior: our run 2026-12-28-batsugun-alone; the 38 is probably a good draw, in training it was 26)
- P9: One agent's number has a spread of about 14%, and one saved network swings by 4 to 5% (prior: our own eight pairs and 30 stored networks; so few hardly fix a spread)
- P10: More size has gone with better play when many tasks share a network. On 30 tasks a deep network scored 46.5% and a shallow one 37.1% [[espeholt2018impala#C6]]; a large student passed its small teacher of all tasks, 56.9 against 39.7 [[schmitt2018kickstarting#C3]]; ten games were copied into a network of four times the size at 89.3% of the teachers [[rusu2016policy#C7]] (prior: 30 tasks or ten games, two of the three with billions of frames, and the deep networks are another design, not only larger)
- P11: Starting practice at places along a demonstration brought no benefit there unless the start moved back step by step [[salimans2018learning#C5]] (prior: one very long game, and no numbers shown)
- P12: A larger network isn't sure to help either. In one robot task size showed no clear link with forgetting [[wolczyk2024forgetting#C11]]. With a teacher at the start a network of 265M weights beat one of 23M, and from scratch it was far worse [[adaptiveagentteam2023humantimescale#C7]] (prior: neither is our case)
- P13: Scaling the values for each game took one agent on 57 Atari games from a median of 59.7% to 110.7% [[hessel2019popart#C1]] (prior: our critic has one scale for all games, but each game's gradient is already cut by itself, so the gain here is open)
- P14: A network of today's size copied one 40M agent of Gunbird and one of Gunhed from 90 stored games each, closing 0.88 and 0.96 of the distance to the agent's choices (prior: our copy test of 2026-12-27, one training each, exploratory; one game in a network, never several)
- P15: On the PC a pair on two games with teachers takes 3.26 s for an iteration of both runs, 7.9 GB of the card and 15.8 GB of RAM (prior: the logs of 2026-12-28)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now. They advise; Zoey decides.

**The number:** ships lost a minute in test games, at 20M frames of each game. For each agent three saved networks count together, from 19M, 19.5M and 20M frames, 100 games each on the starts used before. One saved network can be a weak one (P9). Gunbird counts in stage 1. The stored runs were tested with one network each.

### 1. The two old games, against the two-game pair

This comes first for Gunbird and Gunhed, because only it shows what the third game does: the two-game pair was taught in the same way, for the same frames.

| Game | Two games, 20M | **Held:** the pair's mean at most | **It costs:** mean at least | and both over |
|---|---|---|---|---|
| Gunbird | 1.24, 1.50 | 1.58 | 1.61 | 1.50 |
| Gunhed | 1.07, 1.00 | 1.19 | 1.22 | 1.07 |

"Held" is at most 1.15 times the two-game pair. It also needs the "learned" mark below. How often each comes out:

| True extra loss | none | 10% | **15%** | 20% | 30% |
|---|---|---|---|---|---|
| One game reads "held" | 93% | 67% | **49%** | 32% | 12% |
| Both read "held" | 87% | 45% | **24%** | 11% | 1% |

- **So "held" means: no large cost seen.** A loss of 15% in both games is missed in both in about one case in four, and of 10% in nearly half.
- **A stricter mark would not help much:** at 1.10 times, a 15% loss is missed in both in 11%, but with no loss at all "held" in both falls from 87 to 71%.
- **These odds take the two-game pair's numbers as true.** Two agents gave them, so they carry luck of their own.

### 2. Every game, against our agents that learned it alone

Without teachers, at the same 20M frames. For Batsugun this is the only comparison, so it comes first there. For the other two it is the floor.

| Game | Alone, 20M | **Learned:** the pair's mean at most | and both agents under | and also, on average of both agents | **Not learned:** mean at least |
|---|---|---|---|---|---|
| Gunbird | 2.02, 1.90 | 1.66 | 1.90 | | 1.86 |
| Gunhed | 1.43, 1.47 | 1.23 | 1.43 | the first mini-boss reached in 25 of 100 games (alone 1 and 2) | 1.38 |
| Batsugun | 2.52, 2.48 | 2.30 | 2.48 | stage 1 passed in 14 of 100 games (alone 8 and 7) | 2.38 |

- **Batsugun's mark lies half way** between the agents alone and its 40M teachers, so passing the stage counts too. It doesn't move with better teachers.
- **"Learned" is not "plays well".** In Gunhed a ship that never moves and only shoots loses 1.00 a minute and reaches the mini-boss in 74 of 100 games. In Batsugun the best ship that doesn't look loses 2.75 and never passes stage 1. Both stand beside the numbers, without a mark.
- **It says "with teachers", not "because of them":** there is no three-game run without teachers.

### 3. The whole answer

The first line that fits counts.

| Answer | Rule |
|---|---|
| **No** | at least one game is not learned; we name it |
| **Yes, at a price** | all three are learned, but the third game costs Gunbird or Gunhed something |
| **Yes** | Gunbird and Gunhed held, Batsugun learned |
| **Unclear** | anything else |

**A cost is named whatever the answer is.** "Yes, at a price" itself will be rare: "it costs" begins at 1.61 and 1.22, and "learned" ends at 1.66 and 1.23. So most costs come out as "unclear, and it costs Gunbird something", or as "no".

**Main odds: Batsugun's students end 5% behind their teachers, as last time (3 and 7%).** Simulated, each agent's luck 14%; in brackets with 11 and 17%.

| If the agents are truly | Yes | At a price | Unclear (of these, with a cost shown) | No |
|---|---|---|---|---|
| **as good as with two games, Batsugun 5% behind its 40M teachers** | **47%** (56, 39) | 1% | 29% (4) | 23% (18, 28) |
| the same, but the two old games 15% worse | 13% | 3% | 54% (35) | 30% |
| the same, but the two old games 30% worse | 1% | 1% | 30% (26) | 69% |
| as good, but Batsugun only as if alone | 13% | 0% | 18% (2) | 69% |
| all only as if alone | 0% | 0% | 3% (3) | **97%** |

**With better teachers for Batsugun, or more luck:**

| If the agents are truly as good as with two games, and Batsugun | Yes | At a price | Unclear | No |
|---|---|---|---|---|
| 5% behind 80M teachers that got no better | 47% (56, 39) | 1% | 29% | 23% |
| ... that got 4% better | 60% (74, 50) | 1% | 26% | 12% |
| ... that got 8% better | **73%** (86, 60) | 2% | 21% | 5% |
| ... that got 15% better | **84%** (94, 73) | 2% | 14% | 0% |
| level with its 40M teachers (the hopeful case) | 64% (77, 53) | 1% | 25% | 10% |

- **Batsugun alone reads "learned"** in 54% of the main case, 73% if level with its 40M teachers, 69, 83 and 97% with teachers that got 4, 8 and 15% better, and 15% if it is only as good as alone.
- **The model:** ships are the true level times a normal draw. Passed stages and reached mini-bosses follow from the ships, by a line through our few stored agents, plus luck in 100 games. So the odds are rough.

### 4. Beside them: distance and slope

They choose the next test. They are no proof of a cause.

- **Distance to the teacher** over the last 1M frames of each game, as a share of what even buttons would have. With two games it was 0.22 and 0.24 in Gunbird, 0.22 and 0.22 in Gunhed. **Far** means: in Gunbird or Gunhed both agents at least 0.08 more than that, so 0.30 and 0.32, and 0.30 for both; in Batsugun both at least 0.40, a limit that comes from the other games. **Everything else is "not far".**
- **It isn't a sign of size.** With two games Gunbird's agent 2 went from 0.31 at 10M to 0.24 at 20M with the same network. Slower learning looks the same as too little room.
- **Slope:** ships lost a minute in training from 16M to 20M frames against 12M to 16M. **Still falling** means that both agents are at least 5% lower; the 5% is a guess. In the two-game run they were only 1 to 3% lower, in both games. The slope stands beside every miss, since a miss may only mean "not yet".

### What we do next

**No second part follows,** since `two-games-let-go` left Gunbird unclear. The first row that fits counts. The rows assume "room enough" in the copy test, as nothing runs without it.

| Reading | I would propose | What stays open |
|---|---|---|
| **1. Stopped half way** | Look at that game's distance and videos. No training | Everything but "not by 10M frames" |
| **2. A game missed "learned" or "held" and is still falling** | On to 40M frames of each game from the saved state, 6.8 hours | Whether it gets there; what slows it |
| **3. Gunbird and Gunhed held, Batsugun missed "learned"** | As row 4, with its teachers' level shown beside it | The third game, weak teachers, the way of teaching, the critic and size |
| **4. Any other "no", "yes, at a price" or "unclear"** | First a change that costs no hours more: either values scaled for each game (P13), or a learning rate half as high again, so that each game moves the network as much as with two. If those don't help, a talk about the architecture | Share of the step, one critic for three sizes of reward, and size: this run can't tell them apart |
| **5. Yes, but far from a teacher in some game** | Look at where the choices differ | Whether the agents have found their own way or lag behind |
| **6. Yes, not far** | See where ships are lost. **If at places that practice rarely reaches, practice from many starting points.** Else longer training | A cost under about 30%; whether the teachers' level is the limit |

- **Row 2 has no "learned" mark at 40M.** No taught pair on two games went that far, and Batsugun alone at 40M is its teachers. It would be read against itself at 20M, and against the marks it missed there: "it gets there, with twice the frames". That is no answer to what the third game costs.
- **No retest of Batsugun alone with its teachers.** It would take about 2 hours, but one more pair could hardly tell the third game from the teaching. Read directly against this run's pair (0.85 times, both agents apart), a true cost of 20% would show in 47% of cases, and no cost at all would look like one in 9%.
- **A larger network of today's kind isn't proposed here.** Zoey wants to weigh another architecture instead, if size turns out to be the limit.
- **What size would cost today's kind:** 1,720 frames a second at three times the size in our speed test, so about 19 hours for 20M frames of each game. Papers speak for more size (P10) and against counting on it (P12).
- **Many starting points aren't sure to help either** (P11): that plan has to say how the starts move.

### Early stop

**When both agents have 10M frames of each game, the PC looks at the training's own games from 8M to 10M. If in any one game both agents are at or over the mark, both runs stop.**

| Ships lost a minute in training, 8M to 10M | Taught, two games | Not taught | Stops at |
|---|---|---|---|
| Gunbird | 1.41, 1.65 | 2.42, 2.58 | **2.05** |
| Gunhed | 1.10, 1.01 | 1.45, 1.42 | **1.35** |
| Batsugun | no such run; 2.43 if it follows as Gunbird did | 3.04, 2.95 (alone) | **2.75** |

| If the agents are truly | It stops (luck 14%; 11 and 17%) |
|---|---|
| on course in all three | 3% (1, 5) |
| 20% worse in all three | 51% |
| on course, but Batsugun as if untaught | 52% (60, 47) |
| on course, but Batsugun still as at 2M to 4M frames alone | 83% |
| as if untaught in all three | 95% |

- **It saves 3.4 hours.** Then the answer is "no, not by 10M frames", with the game's name. The test games at 10M are played all the same, and the saved state could go on.
- **The older look stays:** at 2M frames of each game the distance to the teacher must be under 0.75 of even buttons'. If both agents fail in one game, the runs pause and wait for a person.

### Tolerances

- tolerance two_game_differences: 0
- tolerance single_game_differences: 0
- tolerance reward_differences: 0
- tolerance entry_differences: 0

Numbers that differ from the two-game code on two games, and from the single-game code on one; steps paid otherwise than the rule, worked out a second time; reads that differ from the harness's own.

## Method

### What a game gets is what it got with two

| | Two games | Three games |
|---|---|---|
| Practice games of each kind, for each agent | 8 | 8 |
| Decisions of each game in a step | 256 | 256 |
| Steps for each frame of a game | the same | the same |
| Learning rate | falls from 0.00025 to 0.0001 over 40M frames of each game | the same |
| Pull | from 1 to a quarter over the first 6M frames of each game, then level | the same |
| Each game's gradient | cut to 0.5 by itself, then the mean | the same |
| **A game's share of a step** | **a half** | **a third** |
| Practice games in all, for each agent | 16 | **24** |

The share is part of the price of a third game. It can't be told apart from the rest.

- **The network** is today's, with one set of 36 actions and one critic. It isn't told which game it plays. The shot is each game's own button; in Batsugun the third one, which fires while held.
- **Seeds** 1 and 2. **Harness** 664eaab2, whose Gunbird and Gunhed equal the older version's (checked for `batsugun-alone`).
- **Reward:** the one rule of all three games, unchanged.

### The copy test, before the night

**Question:** has a network of today's size room for the three teachers together?

- **What it is:** a fresh network learns from stored test games how likely each teacher was to choose each of the 36 actions. No reward, no play. Three copies learn one teacher each; one copy learns all three at once.
- **Fair:** the recipe of 2026-12-27, with smaller stores to stay under 2 GB (1,536 pictures of a game held at once, not 8,192; one playing process a game, not three; one decision in 6 kept, not in 3; 1,024 decisions of the games aside looked at, not 3,072): 4,000 updates with 256 decisions of each game, 90 games of each teacher, 10 kept aside. So each game gets the same in both.
- **The teachers** are those of agent 1: Gunbird's and Gunhed's 80M agents with seed 2, and Batsugun's 40M agent with seed 2. Batsugun's 80M agent isn't ready yet. If Batsugun meets a mark by less than 0.02, or misses one, a repeat with the 80M agent is considered before anything follows from it.
- **The number:** distance closed on the 10 games kept aside. 0 is an untrained network, 1 the teacher itself.
- **Where:** the Mac's GPU. **About 1.8 hours** of training (0.27 s an update for 256 decisions, measured then), and half an hour to play the teachers' 300 games again with their probabilities. No PC. Most of the code exists; new are Batsugun and three games in one copy.

| Outcome | Rule | What it rules out | What it doesn't |
|---|---|---|---|
| **Room enough** | in every game the joint copy closes at least 0.80, and at most 0.05 less than the copy of that game alone | That today's network is too small to hold what these teachers do, on their own play | That it is too small to learn it from its own play, to hold better play than theirs, or to hold the critic too, which shares its weights and isn't tested here |
| **Not enough** | in some game at least 0.10 less than alone | That today's size holds all three with this training | That it only needs longer |
| **Between** | anything else | Nothing | |

- **Which version counts:** of the looks every 250 updates, the one with the lowest error on the 10 games kept aside, as before. The learning rate falls from 0.0003 to 5% of that over the 4,000 updates.
- **"Between" or "not enough":** all four copies, not only the joint one, train 4,000 updates more, 1.8 hours. The rate starts again at half of the first one and falls to the same end. The same marks are then read once more, and that reading counts.
- **Still "not enough" or "between":** everything stops, and we talk about the architecture. There is no test at a larger size.
- **I expect "room enough":** our network copied one teacher well (P14), one of about a teacher's size took three Atari games (P4), and with two games ours followed both teachers.
- **One training of each copy,** so no odds: we have never measured how far two copies differ.

**I recommend it.** It costs the PC nothing and can run while the PC trains something else. If it fails, it saves 6.8 hours. If it passes, size is no longer the first suspect for a miss in the night, and row 4 starts elsewhere.

### Teachers

- **Gunbird and Gunhed:** the 80M agents of the two-game run, crossed as there: agent 1 learns from the stored agents with seed 2, agent 2 from those with seed 1.
- **Batsugun:** the agents of `batsugun-alone`, crossed. At 40M, agent 1's teacher loses 2.04 and agent 2's 2.18.

**Are Batsugun's 40M agents good enough?** Good enough to teach, too weak to read the result well.

- **They know more than a student would find alone in 20M frames:** 16% fewer ships lost, and the first boss beaten in 20 and 38 of 100 games instead of 8 and 7.
- **But a pull that stays may hold the student at their level** (P6, P7), and that level is too near the mark: "learned" comes out in about half the cases.

**Zoey chose yes on 2026-12-29.** What spoke for and against:

| | For | Against |
|---|---|---|
| **Yes (recommended), 3.4 hours** and two sets of test games | From 40M to 80M Gunbird's agents came to lose 17% fewer ships and Gunhed's 19%. With 4, 8 or 15% here, "yes" goes from 47 to 60, 73 or 84%. All three games then have 80M teachers | Batsugun's were about level in training from 32M on: the last 6M frames brought them from 2.20 to 2.18 and from 2.16 to 2.11. With no gain "yes" stays at 47% and the false "no" at 23%. The 17 and 19% are other games. One more evening |
| No | The night can come sooner | A false "no" in 23% of cases, and then perhaps 6.8 hours again |

**The rule:** both 80M agents teach if their mean over 100 test games each is under the 40M pair's 2.11. Else both 40M agents do.

### Why 20M frames of each game, not 40M

- **The comparison exists only at 20M.** No two-game run with this pull went further.
- **40M would take about 13.5 hours,** two nights, and could at first be read only against agents alone.
- **It may be early for Gunbird.** With two games its agents still got better: 1.44 and 1.60 at 10M, 1.24 and 1.50 at 20M in the test games, and 4 and 7% better in training's own games. Gunhed's were level from about 4M on. With a third of each step learning may be slower still, so a miss at 20M can mean "not yet". The slope stands beside every miss.
- **The whole state is kept at 20M,** so 40M stays open.

### The pull, after `two-games-let-go`

**The first part doesn't wait for that result.** It keeps the pull at a quarter to 20M in every case. Another line would leave nothing to compare with.

**It has ended since: "stays in Gunhed, unclear in Gunbird", the second row.** So the pull stays at a quarter to the end, and the second part below isn't run. It stays written down for later.

| `two-games-let-go` says | Used here |
|---|---|
| **The skill stays, in both games** | The first part. If it reads "yes" or "yes, at a price", the **second part** goes on from its saved state |
| **It stays in Gunhed and is unclear in Gunbird (this came out)** | The first part only: the pull stays at a quarter to the end, and the whole state is kept |
| **The skill goes, in at least one game** | The same. A quarter stays the rule for now |
| **Unclear** | The same |

**The second part is that experiment's own line,** counted in frames of each game:

| Frames of each game | Pull |
|---|---|
| to 20M (the first part; held at a quarter for 14M) | as above |
| 20M to 20.5M | a quarter |
| 20.5M to 25.5M | falls on a straight line to 0 |
| 25.5M to 29.5M | 0 |

- **Hours:** 9.5M frames of each game are 2,320 rounds of 5.0 s, **3.2 hours**. With the first part, **10.0 hours** for 29.5M frames of each game: two nights, or one long one.
- **Early stop:** as there, at 26.5M, 27.5M and 28.5M, if both agents lose at least 1.25 ships a minute in Gunhed's training games of the last million.

**Its marks are that experiment's too,** read from the networks at 29M and 29.5M, 100 games each:

- **Stays,** in a game: less than 1.20 times the ships that the pair lost at 20M, and each agent still gets far: the first mini-boss in 30 of 100 games of Gunhed, stage 1 passed in 8 of Gunbird and in 10 of Batsugun.
- **Goes:** the ships part fails, and neither agent gets that far. **Unclear:** anything else.
- **One difference, and why:** there the kept side is the comparison. Here there is none, so each agent is compared with itself at 20M. If the kept agents would have gone on getting better, this doesn't see it, and a change from the restart itself can't be told apart. A kept side would cost another 3.2 hours.

| True change in a game | none | 10% worse | 15% worse | 20% worse | 30% worse |
|---|---|---|---|---|---|
| Ships part met | 100% | 99% | 88% | 50% | 1% |

**The whole reading** goes as there: "stays" needs all three games, "goes" one that goes, and anything else is unclear, with the games' names. Batsugun's 10 lies between the 7 and 8 of its agents alone and the 20 and 38 of its teachers.

Simulated with 4.5% for a saved network's swing and 3.3% for luck in 100 games, two networks against three. How far they get isn't in it. **So a loss under 20% mostly passes.** When the pull ended faster in the two-game run, Gunhed went to 1.4 and 1.9 times.

### What it is compared with

| | At 20M frames of the game | For |
|---|---|---|
| Two games, taught, pull at a quarter | Gunbird, Gunhed | mark 1 |
| Alone, without teachers | all three games | mark 2 |
| Two games, not taught | Gunbird 2.43 and 2.12, Gunhed 1.55 and 1.30 | beside the marks |
| The teachers | Gunbird 1.32 and 1.33, Gunhed 0.93 and 1.01, Batsugun 2.18 and 2.04 at 40M | beside the marks |
| Ships that don't look, random play | stored | beside the marks |

All are stored. Only Batsugun's teachers are trained on, in a task of their own.

### Memory first

**By a sum it fits; an earlier note of ours guessed 11 GB, and the logs speak against that.** One agent's process took 2.79 GB at most with one game, 3.00 with two and 2.81 with two and teachers. The number of games hardly counts, as each game's part of a step goes through the network by itself.

| | Two games, taught | Three games |
|---|---|---|
| Stored pictures of a round, one agent | 0.44 GB | 0.66 GB |
| One agent's process | 2.81 GB, measured | about 3.05 GB |
| **The card, both agents and the desktop** | **7.9 GB, measured** | **8.4 to 8.8 GB; the limit is 9** |
| **RAM, both agents** | **15.8 GB, measured, 32 emulators** | **at most 23.7 GB if all of it grows with the emulators, 48; the limit is 24** |

- **The upper number** starts from the two-game run without teachers, which took 8.3 GB on the card.
- **RAM is as tight as the card:** 0.3 GB would be left.
- **Worked out again on 2026-12-29, before any run: about 19 to 21 GB.** The upper number let the two trainers grow with the emulators, and they don't. Pairs with 32 emulators of one game took 13.2 GB (Gunhed), 17.0 (Batsugun) and 17.7 (Gunbird). Half the sum of these three pairs, 24.0, is all 48 emulators and three trainers, one more than there are. A trainer alone takes 4 to 6 GB (6.5 measured in December with more threads). About 1 GB is added for the third game's pictures and teacher. This is a sum, not a measurement.
- **So 1.5 GB must stay free:** the memory test and the speed test fail over 22.5 GB, since at 24 the runs would wait for a person at night. The memory test also says what the trainers and the emulators take.
- **Step 1, about 5 minutes on the PC, before a night is planned:** everything at once. Two trainer processes, each with the network, three teachers, one round of made-up pictures at full size and updates with everything that is measured; and beside them all 48 emulators, 16 of each game, stepped with random buttons. It reads the card, the RAM and the speed together, and also tries 128 pictures at once. It needs no finished trainer. **As built:** the finished trainer does it, with the real games and teachers, 12 iterations at 256 pictures and 12 at 128. The training refuses to begin without its first part passed, and without the smoke and the checks on the real games passed on the same code.
- **Step 2:** the speed test of the finished code, as before every run. Over 9 GB on the card or 24 GB of RAM, nothing starts.

**If it doesn't fit,** in this order:

1. **The card:** 128 pictures at once instead of 256. The gradient is the same but for rounding. It costs a little speed; step 1 measures it.
2. **The card or the RAM:** one agent after the other, about 5.5 hours each by a sum, 11 in all, on two evenings. The marks stay. The early stop then looks after both agents' 10M frames, so each is trained half way first.
3. Fewer practice games of each kind is no fallback: it would change what we compare.

### Batsugun's emulator: not worth speeding up for this run

- **Already profiled** for `batsugun-alone`: 1.6 times Gunbird's work. Two loops that look as if they only wait take about 15% and up to 18% of it.
- **Here it would save about 7 to 10 minutes of 6.8 hours** (a sum). A round with Batsugun alone takes 0.19 s longer than one with the other two, and here it is a third of the play. Most of an iteration is the network's update.
- **As its own task later,** if Batsugun is trained much more, or for a run whose update is shorter: skip the loops in the emulator core, with every picture and all memory identical over all 14 stages. A profile with exact counts first.

### What is measured

- **Every graph of the earlier pages stays,** for each game: return, ships lost a minute, score, randomness, the critic's error, the gradient's parts, the pull's weight and distance, shot and bomb use, stages and bosses.
- **New:** the angles between the gradients of all three pairs of games, beside the angle between two halves of one game.
- **Time, always on:** for every iteration play, each game's update, teachers, step and measuring, on the processor and with the card's own clock, read late. The page says what the timing costs.
- **Whole states** (network, optimizer, random numbers) at 5M, 10M and 20M frames of each game. Networks also at 15M, 19M and 19.5M.
- **Test games on the Mac:** 100 for each network and game, one network at 10M, three at 20M. **Traces** of all of them: every step, and how likely each action was.
- **The Mac's disk is nearly full** (7 GB free on 2026-12-29). A set of 100 games with its traces takes about 17 MB, so all 38 sets about 0.7 GB. Under 5.5 GB free the games stop and say so.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- **The trainer takes 24 practice games.** Today it refuses them: a step has 768 decisions, and it asks for whole multiples of 512. It should ask that of a game's own 256 only.
- **With two games every number is the two-game code's,** bit for bit; with one game the single-game code's.
- The step of three games is the mean of the three gradients that each gives alone; each picture has its own game's teacher, and each agent the teachers of the other seed.
- The pull is a quarter from 6M frames of each game on, the learning rate the same for each frame of a game as with two.
- The marks, the early stop and the second part's marks on made-up logs, on both sides, and that exactly one answer and one next row fit every case.
- 128 pictures at once give the gradient of 256.
- Batsugun's pay and reads, as in `batsugun-alone`.
- Killed, paused and resumed runs go on with exactly the saved state; their practice games begin anew.
- **On the PC's card too:** loading the teachers, saving, loading and resuming, random numbers, the pause.
- **Wrong in the older copy, fixed here:** the pause check waits until the "go on" row is written instead of reading it at once.

### What stops or pauses it

- **Limits:** 9 GB on the card, 24 GB of RAM. It doesn't start under 80% of the speed expected here.
- **The PC in use:** a full-screen game pauses both runs; two buttons do it by hand. **The live test of this hasn't passed.** That the runs leave the card for a real game was seen; that they come back by themselves only with a made-up watcher. Both buttons are pressed in the first minutes.
- **Silence:** if the program that sees the full screen gives no report, no run starts; a running pair sends a message after 5 minutes and leaves the card after 15. If the runs stand idle or write nothing, a watch says so.
- **Faults:** a number that isn't finite, four crashes in a row, too little disk, a load that isn't exact.

### Order

```mermaid
flowchart LR
    T[Batsugun's teachers<br/>to 80M, on the PC] --> B
    K[Copy test on the Mac] -->|not enough room<br/>or between| W[Stop, talk about<br/>the architecture]
    K -->|room enough| B[Memory test, build,<br/>code review]
    B --> C[Pause check, smoke,<br/>speed test on the PC]
    C --> D[To 10M frames<br/>of each game]
    D -->|both agents fail in a game| S[Stop]
    D -->|else| E[To 20M]
    E --> F[Test games, marks]
    F --> H[Zoey decides]
```

### What can be built before `two-games-let-go` ends

Nearly all of it, as the first part doesn't depend on that result:

1. The copy test, which can also run then, and the memory program, which needs the PC for 5 minutes between runs.
2. The trainer for any number of games, from the two-game code and `batsugun-alone`'s: the angles for three pairs, steps of 768 decisions, the schedules in frames of each game, the teachers of three games.
3. The checks above, the early stop, the marks with their simulation, the page.
4. Batsugun's teachers on to 80M need no new training code, only a later end; by its code, `batsugun-alone` kept the whole state at 40M on the PC; that the files are there must be looked at first. They need the PC for an evening.
5. **Not before:** the second part. Its code comes from `two-games-let-go`.

### What it can't say

- **Anything sure from two agents.** They give a lead.
- **Whether the skill is the agents' own,** unless the second part runs.
- **That a third game costs nothing.** A cost under about 30% can be missed; one of 15% is, in both games, in 24% of cases.
- **Why a third game costs something,** if it does: a third of a step instead of a half, the shared weights, or one critic for three sizes of reward. The distance and the angles give hints.
- **What more games would do.**

## Budget

| | Expected | At worst |
|---|---|---|
| Copy test on the Mac | 2.3 h | 4.2 h, with the longer training |
| Memory test, pause check, smoke and speed test on the PC | 60 min | 75 min |
| Batsugun's teachers from 40M to 80M, in a task of their own | 3.4 h | 4.3 h |
| **First part:** 60M frames for each agent, side by side | **6.8 h** | 8.5 h, at 80% of the speed |
| ... if it stops half way | 3.4 h | 4.3 h |
| Second part, not run now | 3.2 h | 4.0 h |
| Test games on the Mac: 24 sets, 2 for the teachers, 12 for the second part | 4 to 6.5 h | 7.6 h |
| Smoke and checks on the Mac | 60 min | 75 min |

- **6.8 hours:** a round of three games is one and a half rounds of two (3.26 s) and 0.1 s for Batsugun's slower emulator, so 5.0 s, 4,883 times.
- **1,880 minutes** are the worst case of every line. **On the PC** it is 7.8 hours for the first part with its checks, 11.2 with the teachers, 14.4 with everything. Many of the test games run beside the training.
- **Downloads:** none expected. 100 MB is the limit, in case the PC lacks a part of the harness.
- **No reproduction run of the training,** as for the last runs: it would be a new sample at the full price. The checks are reproduced on the Mac, about 30 minutes, inside the last line.
- **The card is needed,** and the PC must be free for a whole night.

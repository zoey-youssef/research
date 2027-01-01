---
id: 2026-12-31-family-psikyo
title: family-psikyo - does a network that knows Gunbird learn Strikers 1945 faster from reward alone?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 1070
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-31
---

# family-psikyo - does a network that knows Gunbird learn Strikers 1945 faster from reward alone?

**In short**

- **Question:** does a network that has learned Gunbird learn Strikers 1945 faster than one that starts from nothing? Both games are Psikyo's, on one board, with the same buttons.
- **What runs:** eight stored Gunbird networks, each from its own training run, start on Strikers 1945 with every weight carried over. Against them: eight agents from nothing. Reward alone, no teacher.
- **First, on the Mac, without training:** the eight stored networks play Strikers 1945 as they are, beside a blind player with the same button habits and beside random play.
- **Two questions, each with its own marks:** is it **faster at first**, read at 8M to 10M frames, and **does it last**, read at 18M to 20M. The number is ships lost a minute in stage 1 of training's own games. Every gain is also given as frames saved.
- **Cost:** about 13 to 14 hours on the PC, in four chunks of about 3.5 that run back to back. **The first takes all 16 agents to 5M frames, the second to 10M, the last two from 10M to 20M in one piece.** The first chunk already gives 8 against 8.
- **One break, after 10M: Zoey decides whether the run to 20M starts.** The plan fixes now what each reading at 10M advises: go on, whatever it is. At 5M the chain reads the look by itself: it stops only on an early harm or if the fresh agents aren't learning, and goes on otherwise.
- **Why so long:** at 10M frames Gunbird's agents had made about a quarter of the improvement they reached by 80M, and in our one earlier test a lead of 6 to 8% at 10M was gone at 20M.
- **If Gunbird helps a lot** (15% fewer ships lost, about what 10M more frames of practice gave in Gunbird), we will very likely see it. **If it helps a little** (5%), we will probably miss it. **"No" means no big help, not no help.**
- **This plan is one direction only.** The way back, from Strikers 1945 to Gunbird, is its own plan and its own decision.

**Not approved yet: the training on the PC.**

## Hypothesis

**I expect a gain, and I am not sure of it:** "yes" about 45 in 100, "unclear" 35, "no" 15, "harm" 5.

- **For a gain:** the two games share the board, the picture's size and scale, the 36 actions and the reward rule (P2). Modes of one game are the easiest case of transfer by one argument (P11), and fine-tuning between modes of one Atari game mostly beat a start from nothing (P10).
- **Against:** our one start from another game read unclear (P1). On an entirely new game no pretrained network worked well in one study (P12). PPO that goes on from old weights ended below fresh weights in some changes of task (P14).
- **Harm is possible:** a network that is sure of its choices in Gunbird may explore Strikers 1945 too little.
- **Not a reason:** the shot that must be tapped. The stored Gunbird networks press the shot anew no more often than random play does, and random play already fires at full rate (P20).

No paper's claim is under test: their learners, games and frames differ too much from ours.

## Premises

- P1: Started from an agent of the other game, with every weight carried over, two agents a side read unclear in Gunbird and Gunhed, 8% fewer and 4% more ships lost at 8M to 10M frames, no start collapsed, and the one agent that began with an entropy of 1.79 was the worse of its pair up to 10M (prior: our run 2026-12-28-second-game)
- P2: Strikers 1945 runs in our training code with Gunbird's picture size and scale, the same 36 actions, and one reward rule that paid random play 15.9 a game against Gunbird's 18.9 (prior: lib/gthrl's README, section Strikers 1945, and its checks on the real game on the Mac; nothing of it has run on the PC)
- P3: Random play loses 4.7 ships a minute in Strikers 1945 against 2.8 in Gunbird, and 3 of 6 random games ended before the first boss (prior: six games each in the review of the Strikers 1945 setup, so rough numbers)
- P4: Eight training runs of Gunbird alone are stored with a snapshot at 20M frames, all with a decision every 4 frames and today's network: two with no changed rule, two with the critic's limit off, two whose new ships began with a stronger shot half the time, two paid for scoring by its points (prior: listed on 2026-12-31; the plans of 2026-12-25-color-timing and 2026-12-26-power-habit)
- P5: Those eight runs lost 2.90 ships a minute in stage 1 of training's own games in their first 0.4M frames, 2.74 at 3M to 5M, 2.51 at 8M to 10M and 2.17 at 18M to 20M, with a spread of 3.3% an agent at 3M to 5M and 3.5% at 8M to 10M, and none cleared stage 1 by 20M (prior: their stored training logs, computed on 2026-12-31 and again by two reviewers)
- P6: Agents trained alike differ by 8.3% an agent in ships lost a minute in training's own games at 8M to 10M frames, 95% range 6.4 to 12.0%, over all our games and taught agents too (prior: our stored training curves, 18 groups and 38 agents, computed 2026-12-31 and run again by a reviewer)
- P7: A network of ours has one encoder, one action layer and one value layer, and the code of 2026-12-31-far-rung starts a run from a stored file with the encoder alone or with every weight, as a required choice with checks for both, and takes a run on from a whole saved state to a later end (prior: that experiment's code on its branch, read on 2026-12-31; not merged yet)
- P8: The eight stored runs count as independent sources although the seed-1 runs began from one first network and the seed-2 runs from another (prior: a belief we act on; 20M frames under different rules lie between, four numbers a group can't show a tie, and the page shows the two groups apart)
- P9: Re-initialising the later layers and fine-tuning the rest was generally worse than fine-tuning the whole network [[farebrother2020generalization#C12]] (prior: DQN between modes of one Atari game there, with three exceptions in its own table; PPO between two games here)
- P10: Fine-tuning a regularised network on a new mode mostly beat a start from nothing [[farebrother2020generalization#C9]], while an unregularised one was mixed [[farebrother2020generalization#C10]], and agents pretrained on variants of one game learned unseen variants much faster early [[taiga2023pretraining#C2]] (prior: modes of one Atari game there; ours are two games of one maker and our networks have no such regulariser)
- P11: Modes of one game likely share state representations, so negative transfer should be less likely [[machado2018revisiting#C12]] (prior: an argument without an experiment; that two Psikyo games are close in that sense is our guess)
- P12: Fine-tuning by playing on an entirely new game did not work well for any pretrained network in one study [[kumar2023diverse#C16]], weights from 13 games sped up DQN on 3 new games [[parisotto2016actor#C7]] and made one worse [[parisotto2016actor#C9]], and training too long on the source games hurt transfer there [[parisotto2016actor#C11]] (prior: Atari with other learners, so a direction only; the last has no numbers)
- P13: Sources unrelated to the target bring task interference and negative transfer [[serrano2024crossdomain#C9]] (prior: a survey of robots and simulated bodies with no video game in it; it is the reason to test a family first)
- P14: PPO that goes on from old weights ended below fresh weights in some kinds of change of the task [[juliani2024plasticity#C1]] (prior: rounds of imposed shifts on grid worlds and ProcGen there; ours is one change of game with a falling learning rate, so a risk named and not a forecast)
- P15: A pretrain-then-fine-tune scheme without a learned model did not help consistently on Atari shooters [[xu2023crosstask#C13]] (prior: CURL on fixed-screen shooters there, PPO on scrolling ones here)
- P16: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: TRPO on one MuJoCo task; it is why the unit is the source and why one look only)
- P17: On the PC a pair of Gunbird agents that take turns makes 1,798 decisions a second, so 10M frames each in 46 minutes, a Batsugun pair takes 51, and a pair peaks at 7.9 GB of the card (prior: our timings of 2026-12-22 to 2026-12-30; Strikers 1945 is unmeasured there)
- P18: With our own kernels, a run killed on the PC's card goes on from its saved state with the same weights, optimizer's memory and random numbers, and begins new games, since a saved state holds no game in progress (prior: lib/gthrl's README, section Resuming, and the resume checks of our earlier runs; it holds only with the same PyTorch build, driver and kernel setting; corrected on 2026-12-31, see "New games at every 5M mark")
- P19: In Gunhed a still ship loses 1.00 ships a minute while agents from nothing lost 1.41 to 1.63 at 10M frames and random play loses 1.85, and the stored Gunhed agents chose no direction in at most 0.195 of their decisions, from which the parking mark of 0.24 comes (prior: the plan and results page of our run 2026-12-28-second-game)
- P20: The eight stored Gunbird runs pressed the shot anew in 0.25 of their decisions in their first 0.4M frames, which is chance, and in 0.21 to 0.24 at 18M to 20M, and Gunbird's fire is full from about 3.7 presses a second, which chance gives (prior: their stored logs and the meters' code, read by a reviewer on 2026-12-31; Strikers 1945's fire rate is unmeasured)
- P21: In those eight runs an agent's number at 3M to 5M goes with its number at 8M to 10M at a correlation of 0.57 (prior: eight pairs of numbers from the stored logs, so a rough figure; the simulation of the look uses it)
- P22: The two stored Gunbird runs that went to 80M frames lost 2.99 ships a minute at their start, 2.53 at 8M to 10M, 2.00 at 18M to 20M, 1.58 at 38M to 40M and 1.38 at 77M to 79M, so 28% of that improvement was made by 10M and 61% by 20M, they lost 15% fewer ships from their start to 10M and 21% fewer from 10M to 20M, the eight stored runs lost 3 to 27% fewer between 10M and 20M with a correlation of -0.34 between a run's two numbers, and Gunbird started from Gunhed's networks was 6 and 8% ahead at 5M and 10M and level at 20M (prior: the stored training logs of 2026-12-25-color-timing and 2026-12-26-power-habit, computed on 2026-12-31 by me and by a reviewer; the last stretch is 77M to 79M, and 78M to 80M reads 1.34, which gives 28% and 59%; and the supervisor's reading of 2026-12-28-second-game's logs the same day)
- P23: At 18M to 20M frames agents trained alike differ by 6.5% an agent over our stored runs, 95% range 5.0 to 9.4%, and the eight stored Gunbird runs differ by 8.2% over all and by 4.7 to 4.9% within one training rule, by how the pairs are pooled (prior: the proposal's table of stored curves and the eight logs, computed on 2026-12-31 by me and by a reviewer; two runs a rule, so the last is rough)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any training and before stage 0. They advise; Zoey decides.

### The number

**Ships lost a minute in stage 1 of training's own games,** one number an agent for each question. Stage 1 is its way and its boss. Both sides are read by the same code.

| Question | Read from | Asks |
|---|---|---|
| **Faster at first** | 8M to 10M frames | does knowing Gunbird give a head start? |
| **Does it last** | 18M to 20M frames | is the network still ahead once a fresh one has had 20M frames? |

Each question has its own reading by the same marks. The second is read only if Zoey lets the training go on after 10M.

**The frames, exactly** (noted on 2026-12-31): the log has a row every 409,600 frames, and a stretch is the rows that end in it. So "3M to 5M" is the frames from 2.87M to 4.92M, "8M to 10M" those from 7.78M to 9.83M, "18M to 20M" those from 17.61M to 19.66M, and the "first 0.4M" the first row. It is the same for all sixteen agents, and the code and the page say these numbers.

- **Why stage 1:** it is Gunbird's measure, and it is the same stretch of the game for every agent. An agent that beats the first boss goes on to a harder stage; the whole game's number would punish it for that.
- **What it reads, in plain words: how long a game lasts.** While no agent clears stage 1, every game ends with all ships lost, so the number is the ships of a game over its minutes. The page says so.
- **Why not reward or score:** in Gunbird's stored runs they moved half as far against their spread between 10M and 20M frames as ships lost a minute did.
- **The source run is the unit.** Each source has one new seed, so each source gives one number.
- **The gain** is 1 minus the sources' mean over the fresh agents' mean. Every mean is taken of the logarithms.
- **The range** is the 95% range of that gain (Welch's), 8 sources against 8 fresh agents: where the true gain most likely lies.
- **A source is ahead** if its number is under the fresh agents' mean, and behind if it is over.

### Why these lengths

Gunbird's own curve, from the two stored runs that went to 80M frames (P22):

| Frames | Ships lost a minute | Of the improvement reached by 80M |
|---|---|---|
| start | 2.99 | |
| 5M | 2.67 | 20% |
| 10M | 2.53 | 28% |
| 20M | 2.00 | 61% |
| 40M | 1.58 | 88% |
| 80M | 1.38 | all |

The last row is the stretch from 77M to 79M. From 78M to 80M it reads 1.34, and the shares become 28% and 59%.

- **10M is early.** A fresh agent has made about a quarter of its way. A reading there says "faster at first" and nothing about where the agents end.
- **A lead can fade.** In our one earlier test, Gunbird started from Gunhed's networks was 6 and 8% ahead at 5M and 10M and level at 20M (P22). A head start that is gone at 20M is worth frames only to someone who stops early.
- **20M is where the sources themselves stood in Gunbird,** and it covers about 60% of the improvement. 40M would cover most of the rest at twice the hours again; that is left for after this test.
- **5M is kept as the first chunk's mark:** all 16 agents are there after 3.5 hours, with the look and the game check.

### Frames saved, beside every gain

The question is "faster", so every gain is also given in frames.

- **Frames saved** is 9M minus the frames at which the sources' mean curve first reaches the level the fresh agents have at 8M to 10M. The curve is read in stretches of 2M frames, moved by 1M. "Over 8M" if the sources are there from their first stretch; "none" if they never reach it. A stretch counts at its middle, the fresh agents' as the sources' (noted on 2026-12-31 after the code review): so the same curve is 0 frames ahead of itself, and the first stretch, 0 to 2M, is 8M before 9M.
- **For a harm,** the same the other way: how many frames earlier the fresh agents' curve was where the sources are at 8M to 10M.
- **By Gunbird's stored logs** (P5), until Strikers 1945 has its own curve:

  | Fewer ships lost at 8M to 10M | About as many frames ahead |
  |---|---|
  | 5% | 2M to 4M: the curve is steepest just after 10M |
  | 10% | 7M |
  | 14% | 10M: learning twice as fast |

- All that a fresh Gunbird agent learned by 10M was also about 13%. So a gain of 10% is large here.
- **For the second question** the same from 19M: where the sources' curve first reaches the fresh agents' level of 18M to 20M. By Gunbird's long curve (P22) 5% fewer ships there is about 3M frames ahead, 10% about 6M, and 15% about 12M.

### The marks

| Reading | Rule |
|---|---|
| **Yes** | the gain is at least 5%, the range excludes 0, and at least 6 of 8 sources are ahead |
| **Harm** | the same the other way: at least 5% more ships lost, the range excludes 0, and at least 6 of 8 sources are behind |
| **No** | the whole range lies within 10% either way |
| **Unclear** | anything else |

**Short names, used below for both questions:** "ahead" for yes, "behind" for harm, "level" for no.

**The rows are read in this order.** A result can meet "yes" and "no" at once, such as a gain of 6% with a range of 3 to 9%: it reads "yes", and its size is on the page.

**Three changes from the proposal's marks, with the reason:**

- **5%, not 10%, for "yes".** A mark of 10% on the measured gain makes a true gain of 10% a coin flip, however many agents run: half the time the measured gain falls just under it. With 5% the size of the test decides. The page always gives the gain with its range and in frames, so a small "yes" is seen as small.
- **6 of 8 sources, not 3 of 4.** With four sources the range can only exclude 0 when all four are ahead, so "3 of 4" never decided anything. With eight it does.
- **"No" within 10%, not 15%.** Within 15% would cover a head start of about 10M frames, which is learning twice as fast. A "no" feeds the rule that gives up on carried weights, so it must not include that. Within 10% still covers up to about 7M frames by Gunbird's curve: **"no" means no big help, not no help.** The page gives the range's ends in frames on Strikers' own curve.

### Two words that go before a "yes"

**Parking.** In Gunhed a ship that never moves beats every learner (P19). Whether that holds in Strikers 1945 is unknown until the parked games of stage 0 are played.

- **The rule, from our run second-game:** a "yes" stands only if at least 6 of the 8 source agents chose no direction in under 0.24 of their decisions, over the stretch that is read. Else the reading is **"helps, perhaps only by parking"**.
- **0.24 comes from Gunhed's agents** (P19), a quarter beyond the most still of them. It is borrowed; no Strikers 1945 agent exists yet.
- The field is `no_direction_share`, new in every row of the training log, defined as our parking code defines it. It is not the log's `hold:still`, which counts frames where the background stands.

**Kinds.** The eight sources are four kinds of two (below). If two kinds help and two don't, the average is true of the mix and of neither.

- **A second range is printed beside the first:** the four kinds' means as four numbers against the eight fresh agents.
- **It is no mark.** When the reading is "yes" or "harm" and this second range includes 0, the headline reads **"yes for these eight networks; not shown for Gunbird training in general"** (or "harm for these eight networks; ...").
- The page says which kinds carried the result.

### What it can see

How often each reading comes out, in 100 runs, by the true gain. Simulated before any number, 20,000 draws a row, with the look at 5M counted in: an early harm ends the run and counts as harm, an early yes ends nothing.

**If Strikers' agents differ by 8.3%** (P6, our pooled figure):

| True gain | Yes | Harm | No | Unclear |
|---|---|---|---|---|
| none | 1 | 1 | 14 | 83 |
| 5% | 14 | 0 | 8 | 78 |
| **10%** | **55** | 0 | 1 | 44 |
| 15% | 91 | 0 | 0 | 9 |
| 20% | 100 | 0 | 0 | 0 |
| 15% more ships lost | 0 | 84 | 0 | 16 |

**In other cases:**

| Case | None: no / unclear | 10%: yes / no | 15%: yes | False "yes" or "harm" |
|---|---|---|---|---|
| As above | 14 / 83 | 55 / 1 | 91 | 2 |
| Agents differ by 4%, about Gunbird's own figure (P5) | 97 / 2 | 99 / 0 | 100 | 1 |
| Agents differ by 12%, the top of the range | 1 / 96 | 28 / 0 | 61 | 2 |
| 8.3%, and the two sources of a kind go together as much as a seed's spread | 4 / 89 | 42 / 1 | 75 | **6** |
| 8.3%, and they go together twice as much | 1 / 87 | 29 / 0 | 51 | **12** |
| 4%, and they go together as much as a seed's spread | 82 / 13 | 93 / 2 | 100 | 5 |
| 4%, and twice as much | 39 / 50 | 70 / 5 | 95 | 12 |

- **A clear "no" needs agents that differ little.** At 8.3% no effect reads "unclear" in 83 of 100, which is the truth there: the test can't tell nothing from a few million frames. At 4% it reads "no" in 97.
- **A true 10% now reads "no" in 1 of 100 or fewer.** With 15% it was 15.
- **The spread decides.** Gunbird's stored runs differ by about 3.5% at these frames; the pooled 8.3% includes taught agents and other games. The eight fresh agents measure Strikers' own figure, and the page states which row applies.
- **Kinds that go together make the test weaker and a false answer likelier.** The range counts eight sources as eight. In Gunbird the kinds did differ: their means at 18M to 20M were 2.01, 2.05, 2.36 and 2.28, and the two rules that touched the game made the worse players. Whether that carries into Strikers 1945 is unknown. The second range above is the guard: in the simulation a third to a half of those false answers then carry the cautious headline.
- **Eight sources of one seed against four of two seeds:** the same hours. Eight is the honest count: one source gives one number.

### What the second question can see

The same marks at 18M to 20M, 8 against 8, no look. How often each reading comes out, in 100 runs:

| Agents differ at 18M to 20M by | None: level / unclear | 5%: ahead | 10%: ahead | 15%: ahead | 10% more ships: behind |
|---|---|---|---|---|---|
| 6.5%, our pooled figure there (P23) | 47 / 50 | 22 | 77 | 99 | 69 |
| 4.7%, Gunbird's runs within one rule | 90 / 8 | 38 | 97 | 100 | 93 |
| 8.2%, Gunbird's eight runs over all rules | 15 / 82 | 15 | 56 | 92 | 47 |
| 6.5%, and the two sources of a kind go together as much as a seed's spread | 20 / 74 | | 59 | | |

- **The pooled spread is smaller at 20M than at 10M** (6.5% against 8.3%), so this question is a little sharper than the first by that figure. Gunbird's own runs went the other way, from 3.5% to 4.7% within a rule.
- **A false "ahead" or "behind"** is about 2 in 100 here too, and 6 if kinds go together as much as a seed's spread. Each question has that chance of its own. **Over both questions it is about 4 in 100, and about 12 if kinds go together.**
- The fresh agents' own spread at 18M to 20M says which row applies.

### Four chunks, and the look after the first

**The PC's work is four chunks of about 3.5 hours, queued when ready and run back to back.** The first takes all eight pairs to 5M frames, the second takes all of them on to 10M. Then comes the one break, for Zoey's decision. The last two are one piece: every pair from 10M to 20M. The frames are the same as pair after pair; only the order differs.

**After the first chunk the chain reads the look by itself,** 8 sources against 8 fresh agents, once, on **ships lost a minute in stage 1 from 3M to 5M frames,** with a stricter mark:

| Early reading | Rule | Then |
|---|---|---|
| **Early yes** | gain at least 10%, the 99% range excludes 0, at least 7 of 8 sources ahead | the chain notes it, tells the supervisor and goes on to 10M |
| **Early harm** | the same the other way | the chain stops and tells the supervisor; the states stay, so it can go on later. The repair below is the next question |
| Neither | | the chain goes on to 10M without waiting |

- **Why a yes stops nothing:** the open question is whether a gain lasts. A run that ended on an early yes would leave exactly that unanswered.
- **How often the early yes fires** (at 8.3%): 18 of 100 at a true gain of 10%, 59 at 15%, 92 at 20%; under 1 of 100 with no effect. At 4%: 50 at 10% and all at 15%. This assumes the gain is as large at 5M as at 10M. If it is half as large at 5M, it fires in 2 of 100 at 10% and 18 at 20%.
- **Why 8 against 8 at 5M and not 4 against 4 at 10M:** a head start shows at 5M too. Gunbird's curve falls about as fast before 5M as after it (P5). Eight a side see a true 10% about twice as often as four a side, and Strikers' spread comes from eight fresh agents after the first chunk.
- **The parking rule holds for an early yes too.**
- **An early yes is no reading of its own while the run goes on.** The first question is read at 8M to 10M whatever the look said, so its gain isn't flattered by the look. Of the runs with an early yes at a true 10%, about one in six read "unclear" at 10M; the page then shows both.
- **A harm read at an early stop is flattered:** only large measured harms stop the test. The page says so beside the number.
- **What it does to the odds:** an early yes no longer adds to "yes", so "yes" at a true 10% is 55 in 100 where it was 58 with a stop, and 91 where it was 93 at 15%. A false "yes" is unchanged at about 1 in 100, and the false-answer figures above and for the second question stand. The early harm adds less than 1 in 100 to a false "harm", and at 15% more ships it brings "harm" from 81 to 84.
- No other look is taken. The curves are on the dashboard throughout, and nothing is decided from them.

**If the run ends after the first chunk,** for whatever reason, the rule is fixed now: **only an early yes or an early harm is a reading. Anything else is "no answer yet",** and the numbers at 3M to 5M are shown with their range and without a word on them. The first chunk alone most likely gives no answer.

### The game check, after the first chunk

**The chain reads this by itself too. If the eight fresh agents, on average, lose at least as many ships a minute at 3M to 5M as in their own first 0.4M frames, it stops:** the game isn't being learned from this reward, and the number has no room to show a gain. The chain tells the supervisor, the states stay so that it can go on later, and Zoey decides what follows.

- **The mark is random play, and only that.** An agent's first 0.4M frames are nearly random play, in the same games and under the same rules as the rest of its training. A number measured apart can sit elsewhere (P3, P5).
- **The parked ship stops nothing here.** It stands beside the numbers, and in the parking rule.
- **It can fire, and rarely wrongly.** Gunbird's runs were 5.5% under their start at 3M to 5M (P5). If Strikers' agents learn as much, eight of them fail together in about 4 of 100 cases at a spread of 8.3%, and almost never at 3.5%.
- **Why not after the first pair:** one agent at 5M is too little. In Gunbird about one in ten would have failed while learning well.
- The check is on fresh agents only, so it says nothing about the gain.

### The decision after 10M

After the second chunk the chain stops and the first question is read. **Zoey decides whether the run to 20M starts. The advice is fixed now, and it is the same for every reading: go on.**

| Reading at 8M to 10M | Advice | Why |
|---|---|---|
| **Ahead** | go on | "Does it last" is then the open question, and our one earlier lead faded |
| **Behind** | go on | A harm that fades by 20M is a cost of the start; one that stays calls for the repair. The two lead to different next steps |
| **Unclear** | go on | The second question has its own chance of an answer, and 16 agents at 20M can be read however 10M came out |
| **Level** | go on | See below |

**Why a clear "level" doesn't advise stopping** (P22):

- **Most of the learning in this stretch comes after 10M.** Gunbird's long runs lost 15% fewer ships from their start to 10M and 21% fewer from 10M to 20M. The eight stored runs lost 3 to 27% fewer between the two.
- **Where a run stood at 10M said nothing about 20M:** over the eight runs the two numbers go together at -0.34.
- **"Level" still allows a gain of up to 10%.** With agents that differ by 4%, a true 5% reads "level" in about half the runs.
- **Our one lead that shrank is one case,** with another pair of games. It doesn't show that a gain can't come late.
- **"Level, then level" is worth more than "level, not asked".** The rule that gives up on carried weights rests on a "no", and the doubt behind this length was that 10M is too short for one.
- **A stop would fire where it saves least:** with no effect a clear "level" comes in 14 of 100 if agents differ by 8.3% and in 98 if by 4%, which is the case where the test is sharpest.

- "Ahead, perhaps only by parking" and "ahead for these eight networks" are read as "ahead" here.
- **It is advice. Zoey decides at 10M,** and may stop for any reason. If the training stops there, the page says that the second question wasn't asked.
- The stops by fixed rules stay as they are: stage 0's "starts worse", the game check, the early harm, and the faults.

### What each pair of answers changes

| At 10M | At 20M | What it means | Then |
|---|---|---|---|
| Ahead | Ahead | Knowing Gunbird helps, and the help lasts | We have a ruler. The way back, step 1's second half and a second family are worth their hours |
| Ahead | Level | A head start only: the fresh agents catch up | Carried weights save frames early and don't make a better agent by 20M. Later tests are read at both lengths; a structure that keeps the lead becomes the thing to look for |
| Ahead | Behind | The start helps and then holds the agent back | The repair is the next test: the same sources with new layers |
| Level | Level | No big help at either length | The way back still runs: the stop rule needs both directions |
| Level | Ahead | A gain that came late | Rare by what we know. It is a lead to repeat on the second target, not yet a finding |
| Level | Behind | A harm that came late: the carried weights hold the agent back once the easy part is learned | Unlikely. As "behind, behind", after a repeat on the second target |
| Behind | Ahead | A slow start that pays later | Unlikely. A lead to repeat on the second target; the start is then worth softening |
| Level or other | Not asked | Only the first question is answered | The page says so; "level" at 10M alone doesn't count as a "no" for the stop rule |
| Behind | Level | The start cost frames and the harm faded | Carrying every weight is safe but not useful here; new layers are worth one test |
| Behind | Behind | Carrying every weight harms | The repair, then as "level" |
| Unclear in either | | Read as it stands, each question by itself | One extension is possible, each source's second seed and 8 more fresh agents, as its own decision |

- **A "small" ahead** (under 10%) at both lengths leads only to the way back, as does a headline with "these eight networks" or "parking".
- A fresh agent that clears stage 1 between 10M and 20M still counts by stage 1 alone.

### What comes next, whatever this test shows

**A second target from the same eight sources:** Gunbird 2 or Samurai Aces, both Psikyo's, whichever the speed work brings into training first. One target can't tell "Gunbird helps with Psikyo games" from "Gunbird helps with Strikers 1945". It is its own plan, with marks that know this test's spread, and it doesn't wait for this test's answer.

### Beside the marks, without a reading

- Each source's own gain, the four kinds apart, and the seed-1 sources beside the seed-2 sources (P8). **With two a kind this can only hint.**
- **Movement and a parked ship, beside every number:** each agent's `no_direction_share`, and stage 0's numbers of random play and of the best parked ship.
- **Began sure of itself:** a source agent whose entropy of choices, as the mean over its first 0.4M frames, is under 2.0. The mark is fixed now and stops nothing; the page names those agents. A fresh agent begins at about 3.4, the sources ended Gunbird at 2.4 to 2.8, and the one agent that began at 1.79 in our earlier run was the worse of its pair (P1).
- **In every row of the log, for every agent:** new shot presses a decision, and the share of decisions with a direction, with the shot and with the bomb.
- **The first 0.4M frames, iteration by iteration,** not as one row: ships lost a minute and entropy.
- The whole game's ships lost a minute, the part before the first boss alone, the share of games that reach the first boss, and first bosses beaten. Return and score a game.
- How far each source's encoder moved from its file, on fixed Gunbird pictures, at 1M, 10M and 20M frames.
- The spread of the fresh agents, with the row of the odds table it points to.

### Three measures at 18M to 20M, added on 2027-01-01, before any number at 18M to 20M was read

**Added after the approval, by the supervisor, on the review of the first question's page. They have no mark and can't change a yes or a no.** When this was written pairs 1 and 2 had reached 20M and pair 3 was training; nobody, supervisor or worker, had read a number of theirs past 10M. Each is read over the eight agents of a side, an agent as one number:

1. **Stage 1 cleared, a game, by agent:** a rank test of the eight source agents against the eight from nothing, and how many sources lie above every agent from nothing.
2. **Ships lost on the way to the first boss, a game** (every game gets there or ends on the way), with Welch's 95% range.
3. **Frames at the first boss for each ship lost there,** with Welch's 95% range.

- **Why these:** at 8M to 10M they are what the first question's page showed beside its "no", found after the numbers and so only a thing to test. Here they are named first.
- **Why a game and not a minute:** a game has three ships and the way to the boss is as long for both sides, so a ship lost on the way can't be lost at the boss. Ships a minute at the boss mixes the two.
- **The plan's own number beside them:** it reads how long a game lasts only while nearly every game ends in stage 1. A game that clears leaves stage 1 with ships unlost, which lowers the number of the side that clears more. The page gives the number as planned, and the mark reads that; beside it, marked as added, it says how much of the gain comes from cleared games.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance carried_differences: 0
- tolerance gain_from_logs: 0
- tolerance lasting_gain_from_logs: 0

`carried_differences` counts numbers of a started network that differ, on the card, from its source file's, over the eight sources. `gain_from_logs` is the gain at 8M to 10M and `lasting_gain_from_logs` the gain at 18M to 20M, each computed again from the stored training logs.

## Method

### The sources

| Source | Trained in | Changed rule | Ships a minute at 18M to 20M |
|---|---|---|---|
| A1, A2 | `2026-12-25-color-timing`, agents 1 and 2 | none | 2.10, 1.91 |
| B1, B2 | `2026-12-26-power-habit`, critic's limit off | the critic may move faster | 2.01, 2.09 |
| C1, C2 | the same experiment, stronger shot | half of the new ships began with a stronger shot | 2.38, 2.34 |
| D1, D2 | the same experiment, paid by points | scoring was paid by its points, not by the step | 2.18, 2.37 |

- **Each is the snapshot at 20M frames** of a run of Gunbird alone. They began at 2.90 (P5).
- **What counts as an independent source: one training run from nothing.** Two snapshots of one run are one source. So A1 and A2 are in at 20M, and their later selves at 80M, which taught our other networks, are left out: they would be the same two runs again.
- **Why 20M for all:** one question, "does 20M frames of Gunbird help". Mixing 20M and 80M would make two kinds that differ in frames and in rule at once. Longer training on the source also hurt transfer in one study (P12).
- **The four kinds aren't alike.** B, C and D each carry one changed rule. All eight learned Gunbird, which is the question. D's value layer learned another scale of reward. The second range and its headline are there for that.
- **Cleaner sources aren't a way out:** A and B alone are four runs, where all four must be ahead.
- **Left out:** the two runs with a decision every 2 frames, since their pictures come at another rate.
- **Each file is named in the code by its SHA-256.** Another file is refused.

### Stage 0: the stored networks play Strikers 1945 untrained

On the Mac's processor, before anything runs on the PC. No training, no card. 100 games a player, under training's rules, on training's starts.

| Player | What it is |
|---|---|
| Each of the 8 sources, as stored | the network picks its actions by its own odds, as in training, and learns nothing |
| Its blind twin, one a source | picks each action as often as that source did in its own 100 games here, without seeing the screen |
| Random play | every allowed action equally often |
| Parked ships | a ship that taps the shot and holds one place; the best of a fixed set of places |

**The number** is ships lost a minute in stage 1, as in training. **The readings, fixed now:**

| Reading | Rule | What it changes |
|---|---|---|
| **Sees at once** | the sources' mean is at least 5% under their blind twins', and at least 6 of 8 sources are under their own twin | A lead from the first frame is then seeing, not habit. The page says so beside the training's reading |
| **Habit helps** | the blind twins' mean is at least 5% under random play, and at least 6 of 8 twins are | A "yes" is then worded "at least partly a habit of the buttons", and the same sources with new layers become the next test, which would take the habit away |
| **Neither** | | A gain in training can then only come from learning faster. Nothing else changes |
| **Starts worse** | the sources' mean is at least 10% over random play, and at least 6 of 8 sources are over it | **The training doesn't start without Zoey's word:** every weight against new layers is put to her again, with these numbers |

- "Sees at once" and "habit helps" can both hold.
- **Source over twin is seeing; twin over random is habit.** An early lead in training can't tell the two apart: a ship that sees bullets is ahead at once too.
- **These readings change no mark of the training.** All marks above are fixed before stage 0 is played.
- **Its limits:** 100 games a player leave a few percent of luck in each number, so the rules ask for the mean and for 6 of 8. A blind twin copies how often each action comes, not when.
- Also from these games: the parked ship's number for Strikers 1945, each player's `no_direction_share`, and whether random play fires at full rate there (P20 has it for Gunbird only).

**A change of 2026-12-31, after the approval and before any game of stage 0 was played; decided by the supervisor after the code review and told to Zoey. It makes the measure more exact, not easier: the readings' rules and their marks (5%, 10%, 6 of 8) stay as they are.**

- **Random play gets 800 games, not 100:** eight times the same 100 starts as every other player, each time with draws of its own.
- **Why:** "habit helps" and "starts worse" read eight numbers against random play's one number. If that one number is off by luck, all eight move against it together, and "6 of 8" doesn't guard against it. With 800 games its luck is about a third of what it was.
- **Beside each reading the page gives a range,** from drawing the eight sources (each with its twin) and every player's games again, with replacement, 2,000 times: a 95% range for each of the three differences, and in how many of the draws each reading holds. The range is beside the mark and changes no reading.
- **It takes about 25 minutes more** than the 75 that the budget has for stage 0, by the same unmeasured pace.

### The sides of the training

| Agent | Starts from | Seed |
|---|---|---|
| 8 source agents | one source each, every weight | 11 to 18 |
| 8 fresh agents | nothing | 21 to 28 |

No seed is one that a stored run used.

### Every weight is carried, the action and value layers too

| | Every weight (chosen) | Encoder alone, new action and value layers |
|---|---|---|
| **For** | The buttons mean the same in both games. A family's best chance: a "no" then says more | The agent starts as unsure as a fresh one, so it explores |
| | Re-made later layers did worse than the whole network (P9) | It is what step 1 runs on Batsugun |
| | No random value layer pushes its errors through a trained encoder in the first updates | |
| | It ran without a collapse between Gunbird and Gunhed (P1) | |
| **Against** | A source may be too sure of itself. Entropy at 20M was 2.4 to 2.8, against about 3.4 at a start; the one case we have of a start at 1.79 went badly (P1) | A "no" would leave "the action layer would have helped" open |
| | A gain may be a habit of the buttons, not seeing. Stage 0 tells the two apart | |

**One choice for this test: every weight.** The other is built already (P7) and is the repair if the reading is "harm". Step 1 and this test then differ in the games and in what is carried, so they aren't a near and far pair.

**What begins anew:** the optimizer's memory, frames, iterations and the learning rate, at 0.00025 falling towards 0.0001 at 80M as in every run of ours. Random numbers come from the new seed.

### Pairs, passes and their order

A pair is two agents that take turns on the card. **Each pair holds one source agent and one fresh agent,** so the sides stay even whenever the chain stops.

| Chunk | What runs | Sources, in this order |
|---|---|---|
| First | pairs 1 to 8, each from its start to 5M frames | A1, B2, C1, D2, A2, B1, C2, D1 |
| Second | pairs 1 to 8, each from its state at 5M on to 10M | the same |
| Third and fourth, one piece, if Zoey goes on | pairs 1 to 8, each from its state at 10M on to 20M | the same |

- **A chunk is about 3.3 to 3.7 hours:** 8 half-pairs at 23 to 26 minutes, or 4 pairs at 46 to 51, and their starts.
- **The work isn't tied to evenings or days.** Each chunk is queued when it is ready and the chain runs on by itself. It breaks only where a result has to be read by a person: after 10M.
- **The second question is read once,** when all eight pairs are at 20M.
- **What it costs against pair after pair:** 8 more starts and loads, about a quarter of an hour in all, and little code. A run already saves its whole state at 5M and goes on from a whole state to a later end exactly (P7, P18). New are the chain's order, 24 steps in place of 8, and one check: a run that ended at 5M and at 10M and went on gives the same bits as one that ran straight through.
- **What it does to the readings: nothing.** The agents, their seeds and their frames are the same.
- **After any break the chain goes on exactly** where it stood, with the pairs left over first. The look waits until all eight pairs are at 5M.

### New games at every 5M mark

**A correction of 2026-12-31, found while building, agreed by the supervisor and told to Zoey. It changes the method, not the question or the marks.**

- **What a saved state holds:** the network, the optimizer's memory, the random numbers and the counters. It holds no game in progress.
- **What begins anew when a run goes on from one:** its games. So a run that stops and goes on is not the same, bit for bit, as one that never stopped: P18 as first written said more than is true.
- **The rule, for both sides alike:** every run begins new games at every 5M mark, whether or not a pass ends there. The trainer leaves and enters its loop at each mark. A run in passes and a run straight through then do the same thing at the same frames.
- **What the check of the passes asserts:** the same bits across a break at a mark, on the processor; on the PC's card as exact as the card is, by the line of `2026-12-31-far-rung`'s resume check there.
- **What it costs:** the games in progress, once every 5M frames, for all sixteen agents alike.
- **The stored Gunbird runs** began new games only at their pauses and kills. Their numbers stand as they are; this is one more way in which these runs differ from them, and it is the same for both sides here.
- **A pause, a kill or a fault inside a piece** still begins new games. The page counts them for each agent, both sides beside each other.

### Going on past 20M

**Every run can be taken past 20M frames later, as an exact continuation.**

- **The learning rate has no break.** It falls along one straight line from 0.00025 at the first frame to 0.0001 at 80M, whatever a run's end. At 20M it is 0.000213, 85% of the start. From 80M on it stays at 0.0001. So 20M to 80M is the same run gone on, as 10M to 20M is.
- **The whole state at 20M is kept for all 16 agents, both sides.** A run goes on from it to the same bits as one that never stopped, since every run begins new games at each 5M mark anyway ("New games at every 5M mark"). Noted on 2026-12-31 after the code review: this is shown on the made-up game of the checks; on the real game it is not shown. Every agent of both sides passes the same marks the same way, so neither side gains by it.
- **The chain takes a later end as a setting,** not as a change of code: the end of the last pass is given at the launch, and the marks at which states are saved follow from it.
- **Extending is Zoey's decision, and both sides go on alike:** the same pairs, to the same end. One side alone is never extended.
- **A reading after an extension that was chosen because of the 20M result says so.** The two questions of this plan stay as read at 10M and 20M. A later reading is shown beside them, with the reason it was asked for, and has no mark of this plan.
- **A higher rate for longer is another experiment,** with both sides from the start under that schedule. It is not a change midway: a run whose rate was changed at 20M could no longer be set beside these.

### The chain on the PC

**Conditions of the run:**

- **The speed test comes first** and sets the run's length: a Strikers 1945 pair's pace on the PC's card, after its start-up. Under 70% of Gunbird's pace (P17) nothing starts without the supervisor's word.
- **Hours:** a pair ends itself, in each pass, after twice its measured time of training for that pass, over all its restarts. Pauses don't count. Its state is saved, the chain doesn't go on, and more time is a new decision.
- **Silence:** if a run writes no iteration for 10 minutes while it isn't paused, an alarm goes to the supervisor. After 30 the pair is ended as a fault.
- **The pause while the PC's screen is filled** (a film in a full-screen browser), and the pause by hand. The run goes on by itself when the screen is free again. The checks trip it with a made-up watcher's report, on the Mac and on the PC's card. **With a real full screen the return to the card has never been seen live.** This plan doesn't test that.
- A guard at 24 GB of RAM and a limit of 9 GB on the card.
- Whole states saved at 5M, 10M, 15M and 20M frames; a killed run goes on exactly from its last state (P18). **The states at 20M are kept for all 16 agents,** so that every run can go on later; the fresh agents' states at 10M and 20M are also the sources of the way back.
- **Nothing in a run may depend on where its pass ends.** The learning rate falls along one line to 80M frames whatever the end. The weight of the entropy term is fixed. States are saved and the log's stretches are counted by frames from the run's start, not from a pass's. The check of the passes is there to show all four.
- Started through the launcher (`docs/pc-launcher.md`), with a resume command.
- **Curves for the dashboard** as each iteration ends; the run ids go to the supervisor.
- **Timed in every iteration,** one line in the log: play, the update, waiting for the turn, saving, on the processor and by the card's own timestamps, read late. The speed test also keeps one profiler trace of an update, on the PC only.
- Nothing under `D:\research` is deleted or overwritten. The game's file stays on the PC and the Mac; none of its data goes into the repository.

**What stops it:** stage 0's "starts worse", the game check, an early harm at the look, the break for Zoey's decision after 10M, the hour limit, silence, and faults: a number that is no longer finite, four crashes in a row, a guard, too little disk, a load that isn't exact.

### Checks before the training

Each can fail, and each is tried with a planted fault. The code starts from step 1's (P7).

- **The start:** every number of the network on the card equals the file's bit for bit; the optimizer is empty and the counters are 0.
- **Refused:** a file with one changed bit, another run's file, a file of another shape.
- **All eight real files load,** on the Mac and on the PC's card, and each gives on its own stored pictures the answers stored with it.
- **Strikers 1945 in this code:** the checks of lib/gthrl's README, section Strikers 1945, with this experiment's settings: reward against the harness's events, picture, buttons, ends, replay.
- **The number:** stage 1's ships and frames on made-up logs, with an agent that goes past stage 1, and the edges of the three stretches, 3M to 5M, 8M to 10M and 18M to 20M.
- **The marks** on made-up logs, on both sides of each mark, with "6 of 8"; the early marks with "7 of 8" and the 99% range; a result that meets "yes" and "no" reads "yes".
- **Frames saved** on made-up curves: a hand-worked value, "over 8M", "none", and the harm's side.
- **The parking rule and `no_direction_share`:** on made-up choices the field is the hand-counted share; it is 1 for a ship that only taps the shot and 0 for one that always steers; it reads the action table the game is played by; and a "yes" with 3 agents at 0.24 or over reads "helps, perhaps only by parking".
- **The second range and its headline:** on made-up logs where two kinds help and two don't.
- **The game check:** on made-up logs, on both sides of the mark.
- **The entropy mark:** on made-up logs, on both sides of 2.0, over rows that end at or before 0.4M frames.
- **Stage 0:** a blind twin picks each action as often as it was told, to within the luck of its draws; a stored network played twice with one seed gives the same games; the four readings on made-up numbers, on both sides.
- **Mixed pairs:** a source agent's and a fresh agent's rows are the same bits whether its partner is one or the other.
- **A later end:** the chain given an end past the last mark goes on from the kept states and saves at the marks that follow from it, at the smoke's scale, with no other setting changed.
- **Passes:** a run that ended at each pass's mark and went on gives the same bits as one that ran straight through (both begin new games at every mark, see "New games at every 5M mark"), at the smoke's scale with three marks: the weights, the optimizer's memory, the random numbers, and every log row but its clock. Compared by name are the learning rate and the entropy weight in each row, the frames at which states are saved, and the stretches' counters. A planted fault for each: a rate that falls towards the pass's end, a counter that begins anew with a pass.
- **The chain by itself:** on made-up logs it goes on after a look that reads neither, notes an early yes and goes on, stops on an early harm or a failed game check with a message, goes on from the kept states afterwards, and stops after 10M for the decision.
- **The advice after 10M:** each reading gives the advice of the plan's table, on made-up logs.
- **Resume:** a run killed before its first save starts from the same network again; one killed later goes on exactly.
- **The pause, the guards, the card's limit, the hour limit, and the silence alarm** trip on purpose, with real processes.
- **On the PC's card:** the start, the resume, the passes and the pause checks, the full check set on Windows, the speed test, then a smoke of a few iterations of a mixed pair with speed and memory.

**The training itself starts only after Zoey's yes.**

### What it can't say

- Anything sure about a gain under about 10%, unless the fresh agents differ little.
- Whether a gain shows or fades after 20M frames. By then a fresh Gunbird agent had made about 60% of its way. The runs can go on from their kept states if that is asked.
- Whether the games played well: there are no test games in training, only training's own. The saved networks can be played later.
- Whether the gain is about Gunbird or about these eight networks, when the second range includes 0.
- Whether new layers would do better or worse.
- Anything about games further apart. Strikers 1945 may be so close to Gunbird that a "yes" says little about them.
- Whether Strikers 1945 helps with Gunbird. That is the way back.
- Whether sources trained longer, the 80M ones, carry more.
- Whether a kind of source carries more than another: two a kind can only hint.

### The way back, as its own plan

- **Its own go, after this test is read.** Its sources come out of this one: the eight fresh Strikers 1945 agents, at 10M or 20M frames, are eight independent runs, at no further cost.
- Its fresh side is Gunbird from nothing; the stored Gunbird runs' own logs may serve where their settings are the new ones'.
- Its hours: 3.1 to 6.2, by how many fresh Gunbird agents are new.
- **If this test runs to 20M, its sources have 20M frames as this test's do,** and the two directions match. If it stops at 10M they have 10M, and at an early stop 5M; that plan then says so or trains them on first.
- **Why not together:** it needs these sources first, its marks should know Strikers' spread, and a "harm" here would change how it starts.

### Order

```mermaid
flowchart LR
    A[Plan and reviews] --> B[Zoey decides]
    B --> C[Code, checks,<br/>code review]
    C --> D[Stage 0 on the Mac:<br/>untrained play]
    D --> E[Speed test and<br/>smoke on the PC]
    E --> F[First chunk:<br/>all pairs to 5M]
    F --> G[Game check and the look,<br/>read by the chain]
    G --> H[Second chunk:<br/>all pairs to 10M]
    H --> I[First question read,<br/>Zoey decides]
    I --> J[One piece of two chunks:<br/>all pairs to 20M]
    J --> K[Second question read,<br/>page]
```

### Code this needs

- lib/gthrl's Strikers 1945 module, on the branch this plan stands on.
- The code of `2026-12-31-far-rung` (the start from a file, the reading, the chain), on its own branch. This experiment copies and adapts it, as that one did with its predecessor. If that branch changes in its review, the copy follows before the code review here.
- The frames-saved and parking code of `2026-12-28-second-game`, adapted in this experiment's own `src/`.
- No domain-repo code and nothing vendored.

## Budget

| | Minutes |
|---|---|
| Checks on the Mac's processor | 40 |
| Stage 0 on the Mac: about 1,900 games, unmeasured | 75 |
| The full check set, the device checks, the speed test and the smoke on the PC | 45 |
| Training to 10M: 8 pairs at 51 minutes, Batsugun's pace, with 16 starts | 424 |
| Training from 10M to 20M: 8 pairs at 51 minutes, with 8 starts | 416 |
| Reading and page, twice | 30 |
| **This run's share** | **1,030** |
| **The reproduction's share:** the checks and both readings from the stored logs, no training | 40 |

- **Approved by Zoey, 2026-12-31: the plan, the code and stage 0.** The training on the PC is asked separately, once the code is built and reviewed.
- **The budget of 1,070 minutes** covers both shares. I stop and ask at twice my share.
- **On the PC that is 14 hours of training,** or about 12.7 at Gunbird's pace. To 10M alone it is 7.1, or 6.4. The speed test decides.
- **If Zoey stops after 10M,** the run's share is 604 minutes.
- **No reproduction of the training:** it would be a new sample at the full price.
- **The card is needed:** on the processor the training would take weeks. The PC's slot is asked for the smoke, the speed test and the training.
- **The Mac's card isn't used.** At most 2 processes run there.
- **Downloads:** none expected. 100 MB is the limit, in case the PC lacks a part.
- **Disk on the PC:** 64 whole states, four an agent; the 16 at 20M are kept after the run, about 0.5 GB, and **an extension is budgeted at 6 GB more:** to 80M that is 12 more states an agent, one every 5M, by the same unmeasured size, and the chain checks for the room before it starts one. A whole state holds the network, the optimizer's memory at twice its size and the random numbers: about 30 MB by the network's 10 MB, so **about 2 GB in all,** unmeasured. The speed test saves one, and the chain refuses to start if the disk lacks room for all of them at that size plus the logs. The eight source files are 10 MB each. Nothing large on the Mac.

---
id: 2027-01-01-known-games
title: known-games - does an agent that has learnt two games learn a third of the same maker faster?
claims: []
assumptions: []
status: done
gpu: yes
budget_wall_min: 1150
budget_downloads_mb: 100
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2027-01-01
---

# known-games - does an agent that has learnt two games learn a third of the same maker faster?

**Only the Gunbird test below was run** ("Before the training", added on 2027-01-01). The training that this summary describes was put off; see "What was run" under Method.

**In short**

- **The question:** a computer player learns shooting games by playing them. Does it learn a new game faster when it already knows two games of the same maker than when it knows one, or none?
- **The test, in two steps, on the game Samurai Aces:**
  1. Eight players that learnt two games against eight that know nothing. Each plays 6 million frames, about 28 hours of play. We count the ships they lose per minute.
  2. Only if the first eight are at least 3% better: eight players that know **one** game do the same. Then we compare two games with one.
- **Cost:** 5 to 6 hours on the PC for the first step, 3 more for the second. If the game is learnt slowly, both steps run longer, 15 hours at most.
- **It can end without an answer.** Of our three earlier games only Strikers 1945 was learnt fast enough for the short way. One like Batsugun takes the long way, 9 to 10 hours for the first step. One as slow as Gunbird takes as long and then can't show that two games **don't** help: with no real help, about 84 of 100 tries end there without an answer. A large help would still be found.

| Result | What we do next |
|---|---|
| **Two games don't help,** or make it slower | It stops after the first step. We don't add more games one after the other. This means no **big** help: a small one can be missed |
| **Two help, and more than one does** | More games, or only more practice? That needs a third step of about 10 hours, if Zoey wants it |
| **Two help, and one does as well** | The second game isn't worth its training time. We look for another way to use what a player knows |
| **Unclear,** in either step, or too little learnt to say "no" | The page shows how large the help can be at most. Zoey decides whether it is worth more hours |

- **What it can't say:**
  - **Whether it is the second game or the practice.** The players that know two games have also practised twice as long as those that know one.
  - **Whether a lead lasts.** It looks at the first stretch of learning only.
  - **Anything sure about a small lead.** A true lead of 5%, a little more than I expect, is found in fewer than half of the tries; one of 10% almost always.
- **Before it starts:** our program must learn to read Samurai Aces' progress and its bosses. The PC sometimes reads a stored file wrongly, so its memory is tested first. And Zoey has to approve.

## Hypothesis

**I expect a small early lead, about 4%, give or take 3.** By the marks below the first step then reads "yes" in 37 of 100 tries, "no" in 35, "unclear" in 27 and "harm" in 1. For two against one I expect no clear difference.

- **For a lead:** one known game gave 5.9% over the first 6M frames (P1). Networks that knew two games of other makers led by 5.0% over the same stretch in Batsugun (P2). In one study of Atari games learnt one after the other, going on from two earlier games scored a little higher than from one (P4).
- **Against a large one:** none of our leads was above 9% on any stretch, and the one in Strikers 1945 was gone at 20M. In the same study the gain shrank from the third earlier game on and was gone after five (P4).
- **Forgetting:** the two games were learnt in turn, so the first may be largely lost (P5).

No paper's claim is under test: their learners, games and frames differ too much from ours.

**What the knowledge base doesn't hold:** no claim compares one and two known games of one family at equal frames, and none does it with PPO on scrolling shooters. Searched: number of source games, more tasks against longer training, tasks in turn against at once, a head start that fades.

## Premises

- P1: Eight networks that knew Gunbird, against eight agents from nothing, lost 5.9% fewer ships a minute in Strikers 1945 over the first 6M frames, 95% range 0.5 to 11.0%, and 2.1%, -3.8 to 7.7%, at 8M to 10M, and 0.6%, -4.5 to 5.4%, at 18M to 20M (prior: our run 2026-12-31-family-psikyo; the first number was worked out on 2027-01-01 for this plan from its stored logs, after its results were known)
- P2: Four networks that knew Gunbird and Gunhed lost 7.2% fewer ships a minute in Batsugun at 8M to 10M frames, 95% range 4.0 to 10.4%, and 5.0% fewer over the first 6M, 4 of 4 ahead in both (prior: our run 2026-12-31-far-rung, exploratory; the second number was worked out for this plan from its stored curves; those networks learnt both games at once and began with new action and value layers)
- P3: With a model-based learner the mean score on new Atari games rose with the number of source games, 1.23 with none, 1.65 with 2, 1.74 with 4 and 1.87 with 8 [[xu2023crosstask#C12]], while the same scheme on a learner without a model didn't help consistently [[xu2023crosstask#C13]] (prior: ours has no model, learns from far more frames and learnt its games one after the other, so the first is a reason to ask and not a forecast)
- P4: With plain fine-tuning from game to game on Atari, the score on the next game was 117, 125, 117, 105 and 98% of training on it alone after 1, 2, 3, 4 and 5 earlier games [[schwarz2018progress#C4]] (prior: an actor-critic from pixels as ours is, on unlike games and with far longer training; the note gives no range, so 117 against 125 may be luck)
- P5: Training on tasks in turn lost a task as soon as training moved on, where training on all at once didn't [[rolnick2019experience#C1]] (prior: three tasks in 3D mazes there; whether our networks still play Gunbird is unknown and is measured first)
- P6: PPO that goes on from old weights ended below fresh weights in some kinds of change of the task [[juliani2024plasticity#C1]] (prior: rounds of imposed shifts there; our networks would now go through their second change of game, so a risk named and not a forecast)
- P7: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: another algorithm and a simulated robot there; it is why this has eight a side and reads each question once)
- P8: Eight networks are stored that learnt Gunbird for 20M frames and then Strikers 1945 for 20M, and eight that learnt Strikers 1945 alone for 20M, all with whole states to go on from (prior: the records of our run 2026-12-31-family-psikyo, seeds 11 to 18 and 21 to 28; the 16 files at 20M frames were listed on 2027-01-01 and have the same SHA-256 on the PC and on the Mac)
- P9: Fresh agents' losses had fallen by 30% at 4M to 6M frames and 42% at 8M to 10M in Strikers 1945, by 10 and 19% in Batsugun, and by 5.5% at 3M to 5M and 13% at 8M to 10M in Gunbird (prior: our stored logs, against each game's first 0.4M frames)
- P10: Over the first 6M frames in Strikers 1945 agents trained alike differed by 4.1% an agent and those that knew Gunbird by 6.0%, and at 8M to 10M by 4.5 and 6.2% (prior: the stored logs of 2026-12-31-family-psikyo; Samurai Aces' own spread is unknown)
- P11: Samurai Aces runs at about 2,240 frames a second in one environment on the Mac, and at about 2,510 with its unseen frames hidden, Strikers 1945 at about 2,490, Gunbird at about 2,520 and Gunbird 2 at about 605 (prior: Samurai Aces measured on 2027-01-01, where an earlier 1,390 came from a busy Mac; the others from one measurement of 2026-12-31 with training's settings, best of nine stretches, the first two games' unseen frames skipped)
- P12: On the PC a Strikers 1945 pair made 6,491 frames a second, 51 minutes for 10M frames each, and eight pairs to 10M took 442 minutes with their starts (prior: the speed test and the run of 2026-12-31-family-psikyo)
- P13: In a pair's iteration of 2.53 seconds on the PC each Strikers 1945 run updates for 1.17 and plays for 1.30 while the other updates (prior: the time logs of 2026-12-31-family-psikyo, read by the plan's reviewer)
- P14: Samurai Aces has Gunbird's board, screen and two buttons, a shot that must be tapped, three ships and a lost ship that comes back in place, and its config has a reward table, the stage, ships, bombs, shot level, the ship's place and a sign from a boss's fall until the stage changes, and since 2027-01-01 a sign that a boss is on screen and the scroll (prior: the harness's games/samuraia, and the work on its entry for our training code)
- P15: Our training's reward pays ground gained from the scroll and needs to know when a boss is up, and every game is given both by an entry of its own (prior: the code of 2026-12-31-family-psikyo and lib/gthrl's README, section Strikers 1945)
- P16: The PC read a stored file wrongly three times in our last experiment, each time found by its hash (prior: that experiment's records; the cause isn't known and a memory test is due)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now. They advise; Zoey decides.

### The number

**Ships lost a minute in stage 1 of training's own games,** as in our last run, read by the same code for every side. **The lead is read over the whole stretch from the first frame to the mark,** not at its end.

- **The mark is 6M frames.** One number an agent: the mean of the logarithms of the log's rows that end by 6M, 14 rows of 409,600 frames, up to 5.73M.
- **The gain** of side A over side B is 1 minus A's mean over B's, by logarithms. **The range** is Welch's 95% range.
- **Why the first 6M:** our two earlier leads were seen there. I chose it after seeing them, but on other games; here it is fixed before any number. So it is fair to a "yes". On a game that is learnt slowly it isn't fair to a "no", and the next rule is there for that.

### Has the game been learnt enough to read?

**At 6M the chain first looks at the fresh agents alone.** Their mean at 4M to 6M (the five rows that end from 4.10M to 5.73M) must be at least **15%** under their first 0.4M frames.

| At 6M the fresh agents have improved by | Then |
|---|---|
| 15% or more | the lead is read at 6M, by the marks below |
| under 15% | **nothing is read at 6M.** All 16 go on to **10M**, and the lead is read over the first 10M, 24 rows, by the same marks |

- **At 10M the same 15% is asked,** of the five rows that end from 8.19M to 9.83M. If it isn't reached there either, **only the "no" is withheld.** "Yes" and "harm" are read by the same marks, and anything else is **"unclear: too little learnt"**. The second step follows by its usual rule, a gain of 3% or more, and there too a "no" is withheld.
- **Why:** where little has been learnt there is little to be ahead in, and a small gain would be taken for "no help".
- **By our games' curves** (P9): Strikers 1945 passes at 6M, Batsugun only at 10M, Gunbird at neither. So the longer way is a real chance.
- **It is decided on the fresh side alone,** before the other side is looked at, and the lead is read once. So it isn't a second try for a "yes". Near the border luck leans it a little: fresh agents that did badly are read at 10M, which flatters the other side, and lucky ones at 6M, which does the opposite. Over both, false answers stay at 2 to 3 in 100 each way.
- **What the longer way costs:** 4 hours more in the first step, 2 in the second. Both steps then use 10M.

**On a game as slow as Gunbird,** 100 tries, by its curve and the scatter of our Strikers 1945 logs:

| True lead | Yes | Unclear: too little learnt | No | Unclear otherwise | Harm | The second step runs |
|---|---|---|---|---|---|---|
| none | 2 | **84** | 7 | 3 | 2 | 11 |
| 5% | 46 | 44 | 6 | 4 | 0 | 80 |
| 10% | 97 | 2 | 0 | 1 | 0 | 100 |

- **A large lead is found there as on any game.** What is lost is the "no".
- **Ending there costs 9 to 10 PC hours** for the first step, and the answer is "we can't say".

### The marks

The same for both questions, two games against none and two against one. Read in this order:

| Reading | Rule |
|---|---|
| **Yes** | the gain is at least 3% and the 95% range excludes 0 |
| **Harm** | the same the other way |
| **No** | the gain is under 3% either way, and the whole range lies within 10% either way |
| **Unclear** | anything else |

- **5% is a word, not a mark:** a "yes" of 5% or more is called "big enough to act on", a smaller one "small".
- **"No" means no big help.** A true 5% reads "no" in 21 of 100 tries.
- **How many of the eight are ahead** is shown and decides nothing; the range already says it.
- **Parking, as before:** a "yes" stands only if at least 6 of the 8 knowing agents chose no direction in under 0.24 of their decisions. The mark is borrowed from Gunhed.

### The stop, and the second step

**After the lead is read, the chain goes on by itself:**

| Two games against none | Then |
|---|---|
| gain under 3%, harm included | **it stops** |
| gain of 3% or more | eight agents that know one game train to the same mark, and two against one is read |

- **It can fire:** in 89 of 100 tries if there is no effect, in 21 at a true 5%, in none at 10%. It never costs a "yes", which needs 3% too.
- **It saves** the second step, about 3 of 9 hours.
- **An "unclear" lead of 3% or more goes on too.** Two against one is then read all the same, but it can't show that either of them helps.
- **One game against none** is shown beside them with its range, without a mark.

### What it can see

How often each answer comes out, in 100 tries, simulated with 20,000 draws a row. Eight a side, spreads as in Strikers 1945 (P10). **The rule is a choice for Zoey;** the plan takes the first.

**Two games against none:**

| True lead | 95% range (the plan's): yes / no / unclear / harm | 90% range: yes / no / unclear / harm |
|---|---|---|
| none | 2 / 75 / 21 / 2 | 5 / 76 / 14 / 5 |
| 3% | 19 / 49 / 33 / 0 | 29 / 49 / 21 / 0 |
| **5%** | **44** / 21 / 35 / 0 | **58** / 21 / 21 / 0 |
| 7% | 73 / 5 / 22 / 0 | 84 / 5 / 11 / 0 |
| **10%** | **96** / 0 / 4 / 0 | **99** / 0 / 1 / 0 |
| 10% more ships lost | 0 / 0 / 7 / 92 | 0 / 0 / 3 / 97 |

- **The 90% range finds more and errs more:** 5 false "yes" in 100 in place of 2, and as many false harms. It would be used for both questions, and is chosen now or not at all.
- **No rule makes a lead of 5% a safe find at these hours.** More agents would: 12 a side find it in about 64 of 100. But only eight networks know both games.

**Both steps together,** counted from the start, 100 tries, with the plan's rule on the short way:

| True lead of one / of two | Stops after the first step | Two help, and more than one | Two help, one does as well | Two help, against one unclear | First step unclear: then yes / no / unclear |
|---|---|---|---|---|---|
| 0 / 0% | 88 | 1 | 1 | 1 | 1 / 5 / 4 |
| 5 / 5% | 21 | 2 | 29 | 13 | 0 / 23 / 10 |
| 0 / 5% | 21 | 25 | 4 | 15 | 8 / 8 / 19 |
| 5 / 10% | 0 | 38 | 18 | 41 | 0 / 2 / 2 |
| 0 / 10% | 0 | 88 | 0 | 8 | 2 / 0 / 2 |

- **If the first step is unclear and the second reads "yes",** two games did better than one, but not surely better than none: a lead to repeat, not a finding.
- **If the first step is unclear and the second reads "no",** two and one are about level, and whether either helps stays open. Both cases count as "unclear" in the table at the top.
- **It is clear only if one game gives almost nothing and two give much.** If one gives half of what two give, it is most often unclear.
- **The two-games side goes on because it did well,** which flatters it a second time. If one and two both truly give 5%, that alone makes two look 0.6% better on average. If neither helps, 2.9% in the few runs that go on. The page says so beside the number.

**If the agents differ by other amounts,** two against none, the plan's rule:

| Agents differ by | None: no / unclear | 5%: yes | 10%: yes |
|---|---|---|---|
| 2.2%, Batsugun at 8M to 10M | 99 / 0 | 97 | 100 |
| 4.5% | 82 / 14 | 55 | 99 |
| 8.3%, all our older runs | 24 / 72 | 20 | 64 |
| As Strikers 1945, and sources of one kind go together as much as seeds differ | 44 / 46 | 33 | 79 |

In the last row a false "yes" comes in 5 of 100. Read over the first 10M, the odds are the same as over 6M to within 1 or 2.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance carried_differences: 0
- tolerance lead_from_logs: 0
- tolerance two_against_one_from_logs: 0

`carried_differences` counts numbers of a started network that differ, on the card, from its source's. The other two are the gains, worked out again from the stored logs.

## Method

### What was run (added on 2027-01-01)

**Only the Gunbird test** ("Before the training: do they still know Gunbird?"), with eight more networks that never played Gunbird, added before any number was read. Its result is in [results.md](results.md).

**The training on Samurai Aces was not run,** neither step of it. Zoey put it off on 2027-01-01, before any code of its own was written: the next experiment trains the known games along with the new one. Everything else in this plan stands as it was approved, and its marks were never read.

### The sides

| Side | Starts from | Agents | Seeds |
|---|---|---|---|
| **Two games** | the eight networks that learnt Gunbird for 20M frames, then Strikers 1945 for 20M (P8) | 8 | 31 to 38 |
| **None** | nothing | 8 | 41 to 48 |
| **One game,** second step only | the eight networks that learnt Strikers 1945 alone for 20M (P8) | 8 | 51 to 58 |

- **Every weight comes along,** the action and value layers too, as in our last run. The optimizer's memory, the frame count and the learning rate begin anew.
- **All else is our last run's:** picture, 36 actions, 16 games a run, a decision every 4 frames, the reward's rule, the learning-rate line from 0.00025 towards 0.0001 at 80M.
- **A pair is two agents that take turns on the card.** In the first step it is one of each side, so the sides stay even wherever it stops. In the second it is two that know one game.
- **The eight sources are four kinds of two:** their Gunbird runs had different training rules. The page shows the kinds apart and a second range with the four kinds as four numbers. If a "yes" doesn't hold there, its headline says "for these eight networks".

### "Two games" or "more practice"?

**The second step can't tell them apart.** The two-games side has practised 40M frames, the one-game side 20M.

- **If two aren't better than one,** the question hardly matters: neither the second game nor the extra practice gave a big lead.
- **If two are better,** it is open which of the two did it.
- **What would separate them:** the same eight Strikers 1945 networks, taken on to 40M frames of that game, then trained on Samurai Aces and compared with the two-games side. About 7.3 hours to prepare them and 3.1 to train, **10.4 hours,** as its own decision.
- **Why not straight away:** it is three times as dear as the second step, and is needed only after one of its answers.
- **Why not Gunbird alone at 40M:** only four such runs are on record. Two of them trained under another rule and were stopped and restarted on the way, and the four are the forebears of half of the two-games side.

**Which one game.** Strikers 1945, because eight even networks exist, and it is the game that the two-games side learnt last. So two against one asks: **does having learnt Gunbird first add anything?** Gunbird alone isn't tried, and it might give another answer.

**What stays open even then:** the order of the two games, and from how many games it starts to help. Three known games or more need networks that don't exist.

### Before the training: do they still know Gunbird?

The eight networks learnt Strikers 1945 last. On the Mac, without training, they play 100 games of Gunbird each. Beside them play the eight networks they came from, 100 games each, and random play, 400.

- **The number:** how much of the old skill is left: random play's ships lost a minute minus theirs, over random play's minus their parents'.
- **The rule:** at half or more the page says "knows two games". Under half it says **"has learnt two games and plays one"**.
- **It stops nothing and changes no mark.** Zoey sees it before the training is asked for. It decides what a "no" means, and a tie with one game: if Gunbird is forgotten, the next thing to try is networks that learn both games at once.

### The third game: Samurai Aces

| | **Samurai Aces** (chosen) | Gunbird 2 |
|---|---|---|
| Board | Gunbird's, 1993 | a later one, 1998 |
| Speed of one environment on the Mac | 2,240 frames a second | 605 |
| A pair to 6M on the PC, estimated | 36 to 42 minutes | about 60 |
| Config and reward table on the harness's main branch | yes | yes |
| Sign that a boss is on screen | missing when this was written, there since 2027-01-01 (P14) | there, by the music |
| Scroll | missing when this was written, there since 2027-01-01 (P14) | **missing** |
| Buttons | the same two | a third, a close attack, which our 36 actions would leave out |

- **For Samurai Aces:** the cheapest, and the closest to the two known games. If two known games help anywhere, it should be here.
- **Against it:** it is so close that a "yes" says little about games further apart.
- **For Gunbird 2:** a successor to a game they know, and its boss sign is there. It would need about 13 hours where this needs 8 to 9.

**What was missing when this was written, and what it costs** (the first row is there since 2027-01-01, P14):

| Missing | Why it is needed | Cost |
|---|---|---|
| **The scroll and the boss sign** in the game's memory | our reward pays ground gained, and stops paying it in a fight (P15). The harness's table alone pays stages, ships and points, which isn't the reward the networks learnt from | The same search for Strikers 1945 took an agent about 3 hours, without PC time. It has begun |
| **An entry for our training code,** with its checks on the real game: reward against the harness's own events, picture, buttons, ends, replay | no game trains without it | For Strikers 1945 about 1.5 hours with its review |
| **The order of the stages** | if it changes from game to game, as in Strikers 1945, stage 1 isn't one stretch of play. That is equal for both sides and only widens the spread | part of the same work |
| Faster emulation (skipping the game's wait loops and unseen frames), optional | would bring a pair from 36 to 42 minutes to about 31 | not worth it for this run alone: it saves 1 to 2 hours and needs its own proof |

**If the scroll can't be found,** the plan comes back to Zoey: another reward for this game is another experiment.

### Sizes, and what was left out

| | PC hours | Why not |
|---|---|---|
| **This plan:** two against none, then one | **5 to 6, then 3** | |
| All three sides at once | 8 to 9 | the same hours, and it spends the last 3 even with no lead |
| Two against one only | 5 to 6 | a tie couldn't tell "both help" from "neither helps" |
| The first step taken on to 10M | 4 more | see below |

**What is lost without the stretch from 6M to 10M: whether a lead lasts.** In Strikers 1945 it had faded by 10M. An agent's first 6M and its 8M to 10M go closely together there, so the later stretch is hardly a second sign that a lead is real. **It can be added later:** the whole states at 6M are kept for every agent, and going on costs about 4 hours for the first step's 16 agents.

### The chain on the PC

- **The order:** the first step's eight pairs to 6M, the reading, then the second step's four pairs, back to back. On the longer way the first step's pairs go on to 10M before the reading.
- **If the chain goes past 6M, every agent begins new games there,** because a saved state holds no game in progress. The second step's agents do the same.
- **The whole states at the last mark are kept** for all agents.
- **Before it starts:** the PC's wrong reads are settled by a memory test, every stored file is hashed at each load, and the speed test passes. Under 60% of Strikers 1945's pace (85 minutes a pair for 10M) it doesn't start without the supervisor's word.
- **Taken over from our last run as they are:** the pause when the PC is in use, the guard at 24 GB of memory and 9 GB on the card, whole states and exact restarts, the hour limit of twice the measured time, the alarm on silence, curves for the dashboard.
- **Timed in every iteration,** one line in the log: play, the update, waiting for the turn and saving, by the processor's clock and the card's own timestamps, read late.
- Nothing stored is deleted or overwritten. No game data goes into the repository.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- **The start:** every number on the card equals the source's; a changed file, another run's file, or a network of one side given to the other is refused.
- **Samurai Aces:** the entry's checks on the real game, with this experiment's settings.
- **The number** on made-up logs: 14 and 24 rows, their edges, and a log with a missing row, which gives no number.
- **Learnt enough:** fresh agents at 14 and 16%, at 6M and at 10M; changing the knowing side's numbers doesn't change what is decided.
- **The marks** on both sides of every border: 3%, 10%, the range and 0, parking; the word at 5%.
- **The chain:** made-up logs at 2.9 and 3.1%, a harm, the longer way, and under 15% at 10M, where a "yes" and a "harm" are read and a "no" is withheld, in both steps. The second step starts only after 3% and reads the same stretch as the first. After a stop the kept states can go on.
- **Going on from 6M gives the same bits** as one run with the same mark at 6M, on the made-up game.
- **The Gunbird test:** made-up numbers on both sides of half; a stored network played twice with one seed gives the same games.
- **On the PC's card:** the start, the restart, the pause, the speed test with memory, then a short run of one pair.

### Beside the marks, without a reading

- The gain over every 2M frames, and one game against none with its range.
- Stage 1 cleared, ships lost on the way to the first boss, return and score.
- How sure each agent begins, and how far its picture layers move.
- The spread of the fresh agents, and the row of the odds it points to.

### What it can't say

- Whether a second game helps, or only more practice.
- Whether a lead lasts past the stretch that is read.
- Anything sure about a lead under about 6%.
- Whether Gunbird as the one known game would do as Strikers 1945 does.
- Anything about games of other makers, or about more than two known games.
- Whether learning two games at once would do better than in turn.

### Order

```mermaid
flowchart LR
    A[Plan and its review] --> B[Zoey decides]
    B --> C[Scroll, boss sign<br/>and entry for<br/>Samurai Aces]
    C --> D[Code, checks,<br/>code review]
    D --> E[On the Mac: do they<br/>still know Gunbird?]
    E --> F[PC settled,<br/>speed test]
    F --> G[First step to 6M:<br/>two games, none]
    G -->|fresh agents improved<br/>by 15%| R[The lead is read]
    G -->|less| H[On to 10M]
    H -->|15%| R
    H -->|less| N[The lead is read,<br/>a no is withheld]
    N -->|under 3%| I
    N -->|3% or more| J
    R -->|under 3%| I[Page]
    R -->|3% or more| J[Second step:<br/>one game]
    J --> I
```

### Code this needs

- The scroll, the boss sign and the entry for Samurai Aces: a separate task, in the harness and lib/gthrl.
- The code of 2026-12-31-family-psikyo, adapted in this experiment's own `src/`: the game, the sources, marks at 6M and 10M in place of every 5M, the new reading, the stop and the second step.
- Nothing vendored.

## Budget

| | Minutes |
|---|---|
| Checks on the Mac | 40 |
| The Gunbird test on the Mac: 2,000 games, by the pace of our last run's untrained games | 80 |
| Checks, speed test and short run on the PC | 45 |
| First step: 8 pairs to 6M at 42 minutes, and 4 each for the start | 368 |
| Second step: 4 pairs, the same | 184 |
| Only on the longer way: 12 pairs from 6M to 10M at 28 minutes, and 2 each for the start | 360 |
| Reading and page | 30 |
| **This run's share** | **1,107** |
| **The reproduction's share:** the checks and both readings from the stored logs, no training | 43 |

- **The budget of 1,150 minutes** covers both shares and the longer way. Without that it is 747 minutes for the run, and 563 if it stops after the first step. I stop and ask at twice my share.
- **PC hours of training:** 6.1 for the first step, 9.2 with the second, 15.2 on the longer way. These use 70 minutes a pair for 10M frames; at 60 they are 5.3, 8 and 13.2.
- **Where 60 to 70 come from:** an earlier measurement, on a busy Mac, by which Samurai Aces needed 1.8 times as long a frame as Strikers 1945. If all of the playing half of an iteration (P13) grew with that, a pair would take 71 minutes in place of 51, so 70 is near the worst case by this reckoning. By the newer speed (P11) it would be about 54 minutes; the budget stays as approved. **The speed test on the PC replaces it.**
- **Preparing Samurai Aces isn't in this budget:** it is a separate task, without PC time.
- **The card is needed:** on the processor the training would take weeks.
- **Downloads:** none expected; 100 MB is the limit, in case the PC lacks a part. The stored networks are copied between our own machines.
- **Disk on the PC:** at most 48 whole states of about 30 MB, about 1.5 GB.

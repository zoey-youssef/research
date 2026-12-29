---
id: 2026-12-29-two-games-let-go
title: two-games-let-go - can the teachers go, slowly, without the skill going with them?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 650
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-29
---

# two-games-let-go - can the teachers go, slowly, without the skill going with them?

**In short**

- **Question:** our two agents play Gunbird and Gunhed about as well as their teachers, as long as the teachers keep pulling at a quarter of the first strength. Do they still play that well once the teachers are gone?
- **Two sides, from the same stored agents:** on one the pull falls slowly to 0, and the agents then train 4M frames of each game alone. On the other the pull stays at a quarter. Nothing else differs.
- **Cost:** about 4.6 hours on the PC, 5.8 at worst; about 3.7 if the skill goes as it did before and the run stops itself. Then about 3 hours of test games on the Mac.
- **What each outcome means for the three-game run:**

| Outcome | The three-game run |
|---|---|
| **The skill stays, in both games:** less than 20% worse than with the pull. A small loss could be missed | Its teachers go too, at the same slow rate. Before that it holds the pull at a quarter for 14M frames of each game, as here (a shorter hold is untested), and after it at least 4M frames alone |
| **It stays in Gunhed and is unclear in Gunbird** | Its teachers keep pulling at a quarter to the end |
| **The skill goes, in at least one game** | Its teachers keep pulling at a quarter to the end. We then know that the pull holds the agents up, and the next question is why their own reward doesn't hold the skill |
| **Unclear** | Its teachers keep pulling at a quarter, the only setting that we have seen hold. Letting go can be tried from its stored end |

Two agents a side give a lead, not a finding.

## Hypothesis

**I expect the skill to stay in Gunbird, and I can't call Gunhed.** For staying: the agents have had 14M frames of each game under a weak pull, and this fall is 2.5 times slower than the one that lost the skill. For going: after that faster fall both agents lost it within 2M frames, and their own reward fell too, so their own training led them away from play that paid more.

## Premises

- P1: In the paper on this method, pulls that fell to 0 ended above the teacher (50.3 to 60.8 against 39.7), and constant ones stayed near it (41.2 and 40.8) [[schmitt2018kickstarting#C5]] [[schmitt2018kickstarting#C6]] (prior: other games, a far larger training, and constant weights of 1 and 2, not a quarter)
- P2: The same paper says that the weight should fall quickly [[schmitt2018kickstarting#C7]] (prior: that is about the best final score; we go slowly because our faster fall lost the skill)
- P3: On ten Atari games, students that were first taught and then trained by PPO alone ended at 100% and 89% of the teacher, above the 94% and 85% of those that were only taught [[green2019distillation#C6]] (prior: one game for each student, so nothing there competes for the network)
- P4: Further training without a pull can destroy a skill: in NetHack the score fell from about 5,000 to 647 [[wolczyk2024forgetting#C2]], and in Minecraft training without the pull to the old policy stalled early [[baker2022video#C11]] (prior: those agents trained without any pull from the start of their further training; the main runs in Minecraft had one that faded slowly, by 0.05% an update, and we have no claim on what that did after the pull was gone)
- P5: A pull can also keep an agent from getting better than the policy that it is pulled to [[wolczyk2024forgetting#C10]]
- P6: In our stored run the pull fell from a quarter to 0 over 2M frames of each game, and Gunhed's level was gone 2M frames later: 1.07 and 1.00 ships lost a minute at 5M frames, 1.47 and 1.92 at 10M (prior: our own two agents, 2026-12-27-two-games-taught)
- P7: With the pull kept at a quarter the level held to 20M frames: 1.07 and 1.00 (prior: the same two seeds, 2026-12-28-two-games-pull-stays)
- P8: Two agents trained alike differ, with a spread of about 11 to 14% for one agent, and pairs up to 27% apart (prior: our own few pairs, which began from different random networks; two that go on from the same agent may lie closer, which we haven't measured)
- P9: One saved network differs from its neighbours by about 4 to 5% beyond luck in the games (prior: our own stored networks)

## Success criteria

No claim is tested, so there are no verdict lines. These marks are fixed now. They advise; Zoey decides.

**What is read:** 100 test games of each game for each of the last two saved networks, at 29M and 29.5M frames of each game, with the starts used before. An agent's number is the mean of its two networks. 

**After an earlier stop,** by the run itself or at the time limit, the last two networks that both sides have at the same frames are read. **"Stays" can then not be read, whatever the games say:** only the networks at 29M and 29.5M, after a full 4M frames alone, can show it. The reading is "goes" or "unclear", and the page gives the frames alone up to there.

### 1. Does the skill stay?

| | Ships lost a minute, let go against kept (means of the pairs) | And how far they get, each agent that was let go |
|---|---|---|
| **Gunhed** | less than 1.20 times | reaches the first mini-boss in at least 30 of 100 games |
| **Gunbird** (ships in stage 1) | less than 1.20 times | passes stage 1 in at least 8 of 100 games |

- **Stays,** in a game: both parts are met, the second by both agents.
- **Goes,** in a game: the ships part fails, and neither agent meets the second.
- **Unclear,** in a game: anything else.

**Where the marks come from:**

| | Pull kept, 20M | After the pull had ended, 10M | After the pull had ended, 20M |
|---|---|---|---|
| Gunhed, ships lost a minute | 1.07, 1.00 | 1.47, 1.92 | 1.51, 1.29 |
| Gunhed, games that reach the mini-boss | 50, 41 | 20, 0 | 5, 0 |
| Gunbird, ships lost a minute | 1.24, 1.50 | 1.66, 2.18 | 1.69, 1.78 |
| Gunbird, games that pass stage 1 | 20, 16 | 0, 0 | 0, 0 |

**The whole reading:**

- **The skill stays:** "stays" in both games, at 29M and 29.5M frames.
- **Stays in Gunhed, unclear in Gunbird:** just that, at the same frames.
- **The skill goes:** "goes" in at least one game.
- **Unclear:** anything else.

| If this is true | The skill stays | Stays in Gunhed, unclear in Gunbird | The skill goes | Unclear |
|---|---|---|---|---|
| Nothing is lost | **71 to 78%** | 8 to 11% | 0% | 14 to 19% |
| A quarter of the lead is lost in both | 20 to 23% | 13% | 2 to 3% | 61 to 64% |
| Half is lost in both | 1% | 2% | 32 to 33% | 65% |
| It goes as before in both | 0% | 0% | **97 to 98%** | 2 to 3% |
| Only Gunbird loses half | 16 to 17% | **59 to 62%** | 7% | 13 to 17% |
| Only Gunbird goes as before | 0% | 23 to 25% | **69 to 73%** | 4 to 6% |
| Only Gunhed loses half | 3% | 0% | 28% | 69% |
| Only Gunhed goes as before | 0% | 0% | **90 to 94%** | 6 to 10% |

- **The odds** are simulated, the early stop included, with a spread between agents of 14 and 11% (P8), 4.5% for a network's own swing and 3.3% for luck in 100 games. With 17%, "stays" comes out in 64% of cases if nothing is lost; with 7%, as may be true of agents from one stored state, in 87%.
- **Asking for both games costs power:** if Gunhed alone decided, "stays" would come out in 82 to 86% of cases if nothing is lost. But it would hide a loss in Gunbird, which is our better evidence for good play.
- **One part is assumed:** that an agent's count of games that get far moves by 8 of 100 (Gunhed) and 4 of 100 (Gunbird) beyond luck. Our few numbers can't fix that.
- **A small loss can pass as "stays".** It does in 20 to 23% of cases when a quarter of the lead is lost, which is about 0.12 ships a minute in Gunhed. The page shows the numbers and doesn't call a small difference nothing.
- **Two networks instead of one** guard against a bad moment of one network. They hardly narrow the spread between agents, so a third would cost 1.5 hours of test games for little.

### 2. Is letting go better?

In either game: the pair that was let go loses at most 0.85 times the ships of the kept pair, and both its agents are under both of the others. If they are truly 15% better, this reads in 42 to 45% of cases, if 25% better in 72 to 81%, and if they are equal in 7 to 10%. **So it is a hint at most,** and "not read" doesn't mean that letting go brings nothing.

### 3. Does the restart itself change anything?

Read on the kept side, in the training's own games: ships lost a minute from 20M to 22M frames of each game against the same agent's 18M to 20M. **"Goes on as before":** within 10% in Gunhed and 15% in Gunbird, for both agents. Since 8M frames, neighbouring stretches of 2M differed by at most 5% in Gunhed and 10% in Gunbird.

If it doesn't go on as before, the page says so first. The two sides still had the same restart and can be compared, but "stays" would then mean "as good as agents that a restart has changed".

### What we do next

| Reading | The three-game run | Also |
|---|---|---|
| **The skill stays,** less than 20% worse than with the pull | Pull to a quarter as before, held there for 14M frames of each game, then the slow fall to 0, and at least 4M frames of each game alone: about 29M frames of each game. Its marks are read after that. A shorter hold would be a new guess | The agents keep most of the skill by themselves, as far as two agents and 4M frames can show. A small loss could be missed |
| ... and letting go is better in a game | The same | The pull may have held them back there; whether the fall could begin earlier is then worth a test |
| **It stays in Gunhed and is unclear in Gunbird** | The pull stays at a quarter to the end, and the whole state is kept there | The page says it in these words, and shows Gunbird's numbers first. Letting go is tried from that state, if Zoey wants it |
| **The skill goes, in Gunhed or in both** | The pull stays at a quarter to the end | No slower fall for now. First, from the stored logs: what the agents' own reward pays them for as the skill goes |
| **The skill goes in Gunbird only** | The same: one pull for all games, so the most careful one | Said beside it: how Gunhed reads |
| **Unclear** | The pull stays at a quarter to the end, and the whole state is kept there | Letting go is tried from that state, if Zoey wants it. No more seeds for this question alone |

Batsugun isn't in this experiment, so for the third game each row is a guess from two others.

### Information, never a mark

- **Gunhed's parked ship,** which never moves and only shoots: 1.00 ships lost a minute, the first mini-boss reached in 74 of 100 games and passed in none. It stands beside Gunhed's numbers, with how long our agents stay in one place.
- **The teachers:** 0.93 and 1.01 in Gunhed, 1.32 and 1.33 in Gunbird.
- **The distance to the teacher,** on both sides to the end. It says whether agents that keep the level still play like their teachers (at most 0.35 of even buttons' distance, as in the last plan) or in their own way (at least 0.40).
- **The training's own games,** in stretches of 1M frames: they show when a loss begins and how strong the pull was then.

### Tolerances

- tolerance single_game_differences: 0
- tolerance untaught_differences: 0

Numbers that differ from the old code on a one-game run, and from the untaught build at weight 0.

## Method

**What we don't know from papers:** how slowly a pull must end for a skill to stay, or what a restart with new games does to a trained agent. No claim found (`kb.py related`, seven wordings, and the question pages `keeping-skills-while-training` and `student-past-teacher-own-reward`; no topic page covers teachers). Two things come near, and neither settles it:

- In our own `2026-12-21-boss-survival` the way to the boss got worse as a pull towards the starting agent faded. The reward had changed too, so the cause isn't known.
- In Minecraft the main runs trained under a pull that faded slowly, from 0.2 by 0.05% an update [[baker2022video#A21]]. We have no claim on how those agents did once it was gone.

**Where it starts:** the stored states of both agents at 20M frames of each game (40M in all), whose files are checked by their hashes. Seeds 1 and 2, the same crossed teachers of 80M frames, the same reward, and a learning rate that goes on along its old line.

| Frames of each game | Let go | Kept |
|---|---|---|
| 20M to 20.5M | a quarter | a quarter |
| 20.5M to 25.5M | falls on a straight line to 0 | a quarter |
| 25.5M to 29.5M | **0** | a quarter |

**Why these lengths**

- **The first half million alike:** a restart begins all games anew, so for a while the agents see mostly beginnings. Each of the 8 copies of a game plays about 17 minutes in this time, which is several games. It also gives an exact check: with the same state and the same pull, both sides must have the same network at 20.5M, number by number.
- **A fall over 5M:** the stored run went from a quarter to 0 in 2M frames. This is 2.5 times slower. No paper we have says how slow is slow enough. Twice as slow again would add 2.2 hours and break the limit.
- **4M frames alone:** the stored loss had come 2M frames after the end of the pull. **This is twice the frames, but only about 1.4 times the learning,** since the learning rate has fallen on: it is 0.000154 to 0.000139 here and was 0.000220 to 0.000213 there. A loss that begins later would be missed, and so might one that the lower rate only slows down.

**What going on from a stored state changes**

- **Kept:** the network, the optimizer, the random state, the count of frames and the learning rate. The loaded state is compared with the hash that was saved with it.
- **Not kept:** the games in progress. Both sides begin new games, with the same starts for the same seed.
- **It can't be compared number by number with the old run,** which ended there. So "goes on as before" is checked in three ways:
  - the new code with the pull kept equals the old code, number by number, on a short run from the same state;
  - both sides are equal at 20.5M;
  - mark 3.
- **A pause, at any time,** begins new games on one side only, since the pairs train one after the other. The page lists every pause with its frames. One in the first half million also makes the check at 20.5M say nothing, and the page says that.

**Order:** two runs fit on the card at once. First both agents that are let go, then both that are kept. So an early stop shortens both halves.

**Early stop, by itself:** at 26.5M, 27.5M and 28.5M frames of each game it looks at the training's own Gunhed games of the last million, all of them played without a pull. **If both agents that were let go lose at least 1.25 ships a minute there, they stop, and the kept pair trains only to the same frame.**

- **It doesn't look during the fall.** A stop there would save more hours, but leave the question open: what happens once the pull is gone.
- **It can fire:** the stored run had 1.47 and 1.14 in the first million after its pull ended, and 1.58 and 1.51 in the second. The same here stops both pairs at 27.5M, and the PC's part takes 3.7 hours instead of 4.6. At 26.5M it would be 3.2, at 28.5M 4.1.
- **How often one of the three looks fires** (simulated, with an assumed wobble of 5% from look to look): 0.5 to 1.5% if nothing is lost, 11 to 13% if a quarter of the lead is lost, 40 to 43% if half is, and 84 to 92% if it goes as before. **So a half loss is often cut short,** and then mostly reads "unclear".
- **With the pull kept,** no stretch of 1M frames after 8M was above 1.11 and 1.06.
- **It isn't a reading.** The test games of the last two networks decide by the marks above.
- **There is no early stop for a good result:** the last frames alone are the question.

**Networks** are saved every half million frames of each game, and the whole state at 20.5M, 25.5M and the end, on both sides.

**Code,** copied from the last experiment, with these changes:

- the start from a stored state, with its log, so that the curves go on without a gap;
- the pull's line for each side, and the two sides as four runs in two pairs;
- the early stop, which also sets the kept pair's end;
- the distance to the teacher at weight 0, measured every 16 updates. It must change no number of the training;
- the pause check waits for the row that says "go on" instead of reading it at once. That race made it fail once on a slow machine.

**Checks,** each with a planted fault that it must notice:

- the pull's weight at every turn of the line;
- a wrong or damaged stored state is refused;
- measuring the distance changes nothing;
- the early stop on both sides of its mark, for one agent and for both, never during the fall, and the kept pair's end after it;
- both sides equal while their pulls are equal, and different after;
- the readings, on made-up numbers and on the stored runs, and no "stays" after an earlier stop;
- the older checks that apply, among them the real games on the Mac: the harness that our library uses is newer than the one that trained these agents, so both games must still give the same pictures, memory and pay.

Those that touch the card (load, going on, the random state, both sides equal) also run on the PC's card before the training. A code review comes before anything runs there.

**Running on the PC**

- **A full-screen program pauses the training,** as before, and the two pause buttons work as before. **The live test of that pause still hasn't been done in full:** that the runs come back by themselves was seen only with a made-up watcher. The page will say so.
- **The watch for an idle PC and for silence stays:** the training goes on only once the PC is idle, tells somebody after 5 minutes without a report from the PC's watcher, and pauses after 15.
- **Caps:** 24 GB of memory and 9 GB on the card.
- **Traces:** the time of each part of every update goes into the log as before, on the processor and on the card. Every test game's steps are stored, with a video of the median game.

**Test games on the Mac:** 100 for each of 4 agents, 2 networks and 2 games: 16 sets. The networks at 20M have theirs already.

**The page** shows both games side by side, from the first frame to the last: ships lost a minute in training and in test games, the pull and the distance to the teacher, how far the games get, pay, and shots and moves. Every graph of the earlier two-game pages stays, with the new runs added where they fit.

**What it can't say**

- **Whether the skill would last longer than 4M frames alone,** or at a higher learning rate.
- **Why it stays, if it does:** the slower fall, the 14M frames under a weak pull before it, or the lower learning rate. The stored run had none of the three, and the kept side can't tell them apart.
- **Anything about new agents:** these are the same two seeds.
- **Whether Gunhed's level is good play.** It is about a parked ship's.

## Budget

| | Expected | At worst |
|---|---|---|
| Checks, the pause with a made-up watcher, the speed test, and a trial of the two pause buttons on this run's own folder, on the PC | 26 min | 30 min |
| Training, 9.5M frames of each game for 4 runs, two at a time | 4.2 h | 5.3 h, at the speed limit below |
| ... if it stops itself at 27.5M | 3.3 h | 4.2 h |
| **PC in all** | **4.6 h** | **5.8 h** |
| Test games on the Mac, 16 sets | 2.7 to 3.5 h | 4.2 h |
| Smoke and checks on the Mac | 45 min | 55 min |

- **4.2 h** comes from the last run's own time: 3.27 seconds for an update of both runs, 8,192 frames each.
- **The trial of the buttons** takes about 12 of the 26 minutes, the start's checks included; the pause check took 9 last time and the speed test 4.5. It is a start of its own that is thrown away, so that the runs that count begin without a pause.
- **It doesn't start** below 80% of the last run's speed (1,277 decisions a second), or above 9 GB on the card. The last run took 7.9 GB.
- **At 6 hours of work on the PC it saves and stops,** whatever it has; "stays" can then not be read. Time in a pause isn't counted. Every earlier attempt on the PC counts too, also one of other code or one that failed, and those with their pauses.
- **650 minutes** were the worst case of every line when the plan was approved. The trial of the buttons was named here after that, on 2026-12-29, and adds 5 minutes at worst; the limit of 6 hours on the PC stays. No downloads. No reproduction of the training, as for the last three; the checks are reproduced on the Mac.

**A smaller version: about 2.9 hours on the PC instead of 4.6.** The let-go side is the same, and the kept side trains only its first 2M frames, to check the restart. The let-go agents are then read against their own level at 20M.

- **It answers Gunhed nearly as well:** there the kept level has been flat for 12M frames.
- **It is weaker in Gunbird,** where the kept agents were still getting better (1.44 and 1.60 at 10M, 1.24 and 1.50 at 20M). So there is no fixed level to compare with, and it couldn't say whether letting go is better or worse than keeping the teachers.
- **I recommend the full version.** The three-game run has to choose between exactly these two pulls.

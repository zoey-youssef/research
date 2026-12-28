---
id: 2026-12-28-two-games-pull-stays
title: two-games-pull-stays - does the drop stay away if the teachers' pull doesn't end?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 530
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-28
---

# two-games-pull-stays - does the drop stay away if the teachers' pull doesn't end?

- **Why:** in `2026-12-27-two-games-taught` both agents played Gunhed nearly as well as their teachers while they were taught: 1.07 and 1.00 ships lost a minute at 5M frames of the game, 6 and 8% more than their own teachers. The pull ended at 8M. At 10M it was 1.47 and 1.92.
- **What:** the same two agents again, with one line changed. The pull falls as before, but only to a quarter of its first strength, and stays there.
- **Compared with:** the stored run of the same two agents, whose pull ended.
- **It tests a cause.** It isn't the likeliest way to a better agent: in the paper we know, a pull that never ended did worst.
- **Cost:** about 4.3 hours on the PC, or 2.2 if the drop comes anyway and the run stops itself.
- **It can't be the cheapest version.** The stored networks from 5M hold no optimizer, no games in progress and no random state; those were kept only at 40M frames in all. So it starts fresh, which costs 1.1 of the 4.3 hours. Going on from the bare networks would save that hour, but would need new code and mix the restart into the answer.

## Hypothesis

**I expect the drop in Gunhed to stay away, and the agents to stay level with their teachers, not to pass them.**

## Premises

- P1: In the paper on this method a constant pull did worst. After 10B frames, weight 1 and 2 stood at 41.2 and 40.8, close to the teacher's 39.7; no teacher at all gave 51.9, and the six pulls that fell to 0 gave 50.3 to 60.8 [[schmitt2018kickstarting#C5]] [[schmitt2018kickstarting#C6]] (prior: other games and far more frames; a constant quarter wasn't tried)
- P2: Among those fades from weight 1, ending at 10, 20 and 40% of the training gave 59.4, 60.8 and 53.1, so the middle one did best [[schmitt2018kickstarting#C6]]
- P3: A pull can hold a skill: in NetHack plain further training fell from about 5,000 to 647, and with a pull it rose to 10,588 [[wolczyk2024forgetting#C2]] (prior: that pull began at 0.5 and shrank a little at every step, so it doesn't show that a pull that stays lets an agent improve)
- P4: A pull can also stop a weak older policy from improving [[wolczyk2024forgetting#C10]]
- P5: While the weight fell from 0.25 to 0.12 (6M to 7M frames of Gunhed) the stored agents hardly lost more ships in training, 1.14 and 1.04 a minute against 1.08 and 1.02 before (prior: our own logs, two agents)
- P6: Two agents trained alike lie 5 to 27% apart, so one agent's number has a spread of about 14% (prior: our own eight pairs, 5 to 18% at 20M frames of each game and 7 to 27% at 10M; so few pairs hardly fix a spread)
- P7: The first 12M frames in all, where the pull is the same, give the same networks as the stored run's (prior: on the card a paused run loads exactly what was saved, but begins new games, and the stored run was never paused; a whole second run is untested, and is checked at 10M)
- P8: The same kind of pull failed in Montezuma's Revenge and on a robot task [[wolczyk2024forgetting#C6]]

## Success criteria

No claim is tested, so there are no verdict lines. These marks are fixed now. They advise; Zoey decides.

**The numbers:** ships lost a minute over 100 test games of each game, at 10M and 20M frames of it, with the same starts as before, Gunbird in stage 1. Each game is read by itself. "Lower" means, as in the last plan: the pair's mean at least 15% lower, and both agents under both of the others. "Higher" is the same the other way round.

**The odds** come from [analysis/odds.py](analysis/odds.py), simulated with the spread of all our pairs, 14% (P6). With 11% (pairs at 20M) or 17% (pairs at 10M) "it stays away" comes out in 95 or 82 to 84% if the level holds. Two numbers in a cell: with new luck at each mark, and with the same.

**1. Does the drop stay away? Gunhed decides.**

| Frames of the game | Stored run | "Lower" needs a mean of at most | and both under |
|---|---|---|---|
| Gunhed, 10M | 1.47, 1.92 | 1.44 | 1.47 |
| Gunhed, 20M | 1.51, 1.29 | 1.19 | 1.29 |
| Gunbird, 10M | 1.66, 2.18 | 1.63 | 1.66 |
| Gunbird, 20M | 1.69, 1.78 | 1.47 | 1.69 |

Ships alone are a weak measure in Gunhed, so each mark there also counts the games that reach the first mini-boss. The stored pair reached it in 46 and 43 of 100 at 5M, in 20 and 0 at 10M, and in 5 and 0 at 20M.

- **Held** at a mark: "lower", and both agents reach the mini-boss in at least 30 of 100 games.
- **Lost** at a mark: not "lower", and both agents reach it in fewer than 30.
- Anything else is **unclear** at that mark.

| Reading | Rule | If the level holds | If half is lost | If it drops as before |
|---|---|---|---|---|
| **It stays away** | held at 10M and at 20M | **89 to 90%** | 0% | 0% |
| **It only comes later** | held at 10M, lost at 20M | 0% | 1 to 2% | 0% |
| **It comes anyway** | lost at 10M and at 20M, or lost at 10M and the run stopped itself | 0% | 14 to 21% | **92% or more** |
| **Not readable** | everything else | 10 to 11% | 78 to 84% | at most 8% |

- **Half a lead can't be read.** Then the numbers are shown and no cause is named.
- **The odds for the mini-boss** hold luck in the games, not how far agents differ: truly 45 of 100, both reach 30 in over 99% of cases; truly 35, in 77%; truly 20, in none. So the table is somewhat too sure.
- **Reaching the mini-boss doesn't prove good play either:** a ship that never moves and only shoots reaches it in 74 of 100 games and never passes it. The distance to the teacher (below) guards against that.
- **Gunbird can't answer the question:** its drop was small. If its true level were the one at 5M, it would read "lower" in 43% of cases at 10M and 25% at 20M. It is there to warn: "higher" at 20M means that the pull costs something.

**2. Are they better than their teachers, or only level?** Read at 20M, against the teachers' stored 100 games each.

| | Teachers | "Better" needs | Read as better if they are truly level / 15% / 20% / 25% better |
|---|---|---|---|
| Gunhed | 0.93, 1.01 | a mean of at most 0.82, both under 0.93, **and** the mini-boss mark | 5 / 47 / 71 / 90% for the ships alone; far less for both (below) |
| Gunbird | 1.32, 1.33 | a mean of at most 1.13, both under 1.32 | 6 / 49 / 73 / 91% |
| Gunhed's first mini-boss | passed in 3 and 3 of 100 | both agents pass it in at least 10 of 100 | truly 3%: 0%; 10%: 30%; 15%: 89% |

- **Worse than the teachers:** "higher" than them. If they truly lose 20% more, that reads in 53 to 56% of cases. **Everything else is "level, as far as two agents can tell".**
- **"Better" will hardly ever be read in Gunhed.** With 20% fewer ships lost, and the mini-boss truly passed in 10 of 100 games, both parts are met in 21% of cases; with 15 of 100, in 64%.
- **Why passing the mini-boss:** in Gunhed a ship that never moves loses 1.00 a minute, so ships alone say little near that level. None of the stored students passed it in more than 5 of 100 games.

**3. Do they still play like their teachers?** The learner logs the distance to the teacher for as long as it pulls, so here to the end. It is read in Gunhed over the last 1M frames before each mark, as a share of what even buttons would have. In the stored run it was 0.25 and 0.24 from 4M to 6M frames, 0.25 to 0.29 around the time when the weight was a quarter, and 0.44 and 0.42 from 7M to 8M.

- **Close:** both agents at most 0.35. **Away:** both at least 0.40. **Else:** between, and no cause is named.

| Reading | Close to the teacher | Away from the teacher |
|---|---|---|
| It stays away | They are held at the teachers' level. Whether they would keep it alone stays open | They keep the level with choices of their own |
| It only comes later, or comes anyway | The pull held the choices, and the ships were lost all the same: **something else wears the skill down** | **A quarter is too weak to hold them.** That says nothing about a stronger pull |

**What we do next**

| Reading | I would propose |
|---|---|
| It stays away | Let go: go on from the states stored here with a slow fade to 0, beside the same agents with the pull kept. Only that shows whether the skill is theirs |
| ... and better than the teachers in a game | First go on with the pull as it is to 40M frames of each game |
| It comes later or anyway, close to the teacher | No other pull for now. Look at the critic and the learning rate, from the stored logs first |
| It comes later or anyway, away from the teacher | One run with a floor of a half, from the state stored at 5M frames |
| ... and the distance lies between | Compare the stored states' choices where ships are lost; no training |
| Not readable | No training from this alone. Seeds 3 and 4 of both kinds would be the way to know, and Zoey weighs their hours |
| Gunbird "higher" at 20M | Said beside every other reading: one strength doesn't fit both games |

### Tolerances

- tolerance single_game_differences: 0
- tolerance untaught_differences: 0

Numbers that differ from the old code on a one-game run, and from the untaught build at weight 0.

## Method

**The one change:** the weight is the old line, but never below 0.25. The line reaches 0.25 at 12M frames in all, 6M of each game. Up to there nothing differs. Seeds 1 and 2, the crossed 80M teachers, the reward and everything else are the stored run's.

**Why a floor and not a fade that ends later**

- **Only because it asks about the cause.** With a later end, a level that holds at 20M could still drop afterwards, and a drop would come with the end again, as now.
- **For the best final play the paper speaks against a floor:** its constant pulls ended below every fade, and below no teacher at all (P1). If the aim were the best agent soonest, I would not pick a floor.
- **It doesn't speak clearly for a later end either.** Its fades did best when they ended at 10 to 20% of the training, worse at 40% (P2). Ours ended at 8M frames: 40% of a 20M run, 20% of the 40M a game that the learning rate is set for.
- **A failure doesn't clear the end of the pull by itself:** the weight still falls from 1 to a quarter, and that may be too little. The distance decides what may be said (mark 3).

**Why a quarter:** at that weight, and somewhat below, the stored agents still held their level, but only over 1M frames (P5). Here it has to hold for 14M. It is the only strength tried.

**What a floor means for passing the teacher**

- **It probably caps them.** The agent pays for every step away from the teacher, for as long as it trains. In the paper only pulls that ended let the students get far past the teacher (P1).
- **A quarter caps less than 1 or 2 would,** and the agent's own reward counts from the first step. So passing the teacher isn't ruled out. How strong the cap is, is not known.
- **So "level with the teachers" is the likeliest good outcome,** and a pull that stays gives that almost by itself. If it works, letting go is the next question.

**Early stop, by itself:** when both agents have 10M frames of each game, the runs look at the training's own Gunhed games from 9M to 10M. **If both agents lose at least 1.35 ships a minute there, both runs stop.** In the stored run it was 1.58 and 1.51; from 1M frames on and until the pull ended, no stretch of 1M frames was above 1.19. If the drop comes as before, this stops the run in about 68% of cases (61 to 76%); if the level holds, in under 1 of 100. The stop only saves hours; it isn't a reading. The test games at 10M are played in any case and decide by their own rule. If they don't say "lost", the reading is "not readable". The old look at 4M frames (whether they follow their teachers at all) stays.

**Is it the same run up to there?** At 10M frames in all, the networks are compared with the stored ones, number by number. If they differ, the run goes on and the page says so: then the runs share the seeds, but not their luck.

- **A pause before 10M frames in all makes them differ,** by hand or by a full-screen game: a run that goes on begins new games. Then this comparison says nothing about the code, the results say so, and the other marks still count.
- **The log decides it:** every pause is recorded, with the frames that each run had.
- **So the two pause buttons are tried in a start of its own:** the training begins, both are pressed in its first minutes, it ends, and its folder is set aside. Then the training begins again from zero.

**Code:** the weight's line, the early stop, that comparison, and saving the networks, the optimizer and the random state at 5M, 10M and 20M frames of each game, so that the next question doesn't need a fresh start. The games in progress aren't saved: going on from there begins new ones. Each gets a check that fails with a planted fault. With the floor at 0 every number must be the stored code's. Then a code review, before anything runs on the PC.

**Test games on the Mac:** 100 for each agent and game at 10M and 20M: 8 sets. No new games of the stored run or the teachers are needed.

**What it can't say**

- **Whether the skill is the agents' own.** Level with the teachers and close to them means "held there", not "kept by itself": copying alone would look the same. Only letting go tests that.
- **Whether another floor would be better.**
- **Anything about new agents:** these are the same two seeds, and two agents give a lead, not a finding.
- **Whether teachers are worth their own training,** 80M frames each.

## Budget

| | Expected | At worst |
|---|---|---|
| Checks and speed test on the PC | 15 min | 15 min |
| Training: 40M frames each, side by side, teachers to the end | 4.3 h | 5.4 h, at the limit below |
| If it stops itself at 20M frames in all | 2.2 h | 2.7 h |
| Test games on the Mac, 8 sets | 1.5 to 2 h | 2.5 h |
| Smoke and checks on the Mac | 40 min | 40 min |

- **4.3 h** is the stored run's own time while it was taught, 51.4 minutes for 8M frames, over the whole length.
- **It doesn't start** below 80% of the stored run's speed (1,283 decisions a second), or above 9 GB on the card. The stored run took 8.0 GB.
- **The trial of the pause buttons isn't in the table.** It adds about 10 minutes, at worst 20, so the worst case is about 550 minutes, 20 over the approved 530. If the PC is used during the trial, it waits; that time isn't counted.
- **530 minutes** are the worst case of every line. No downloads. No reproduction run, as for the last two; the checks are reproduced on the Mac.
- **The card is needed,** and the PC must be free for the whole run. A full-screen game still pauses it.
- **The live test of that pause hasn't passed.** That the runs leave the card for a real game was seen live. That they come back by themselves was seen only with a made-up watcher. Zoey put the rest of the live test off. So both pause buttons are pressed in the first minutes of a training that is then begun again ("Is it the same run up to there?").

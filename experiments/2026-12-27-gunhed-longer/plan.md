---
id: 2026-12-27-gunhed-longer
title: gunhed-longer - are the two Gunhed agents still learning between 40M and 80M frames, with nothing changed?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 360
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-27
---

# gunhed-longer - are the two Gunhed agents still learning between 40M and 80M frames, with nothing changed?

**In short**

- **What:** last night's two Gunhed agents train on from 40M to 80M frames. Game, network, reward and settings stay as they are.
- **Why now:** more training is the only thing that has measurably helped so far, and no change has passed a test on the Mac yet. It is a cheap look, not the proven best use of the PC.
- **Cost:** about 3.5 hours on your PC, then about 1.5 hours of test games and counting on the Mac.
- **The question:** are they still learning? It is read from the training log: ships lost a minute and return, 72M to 80M frames against 32M to 40M.
- **Three answers, three next steps:** still learning, flat, or split.
- **What I expect:** about 50% still learning, 35% split, 15% flat. About 10% that both get past the mini-boss often enough. These are guesses.
- **"Still learning" can still be weak play.** Today a ship that never moves and only shoots beats both agents: it loses 1.00 ships a minute and earns 79.9 a game.
- **Nothing stops because of a result,** only because of a fault.
- **To decide:** is the plan all right? Nothing starts before your yes.

## Hypothesis

**I expect them to go on learning, but more slowly, and not to get past the mini-boss.**

| Test games | Agent 1 | Agent 2 |
|---|---|---|
| Ships lost a minute at 20M, against 10M frames | 0.94 times | 0.99 times |
| At 40M, against 20M | 0.85 times | 0.80 times |

- **For it:** the step from 20M to 40M was large in both agents. In Gunbird the same setup still improved from 40M to 80M.
- **Against it:** the return in training was flat from about 34M to 36M frames up to 40M. That stretch is too short to count for or against more training.
- **Against the mini-boss:** none of the 200 test games at 40M got past it. Of the 39 fights there, 28 were lost within 2.6 seconds.

No paper's claim is under test.

## Premises

- P1: Most games keep improving with longer training, and some peak early [[nair2015massively#C6]] (prior: another algorithm and older games, so it only makes a gain plausible)
- P2: More training can raise the reward and still make the real result worse [[pan2022effects#C2]] (prior: so lost ships, return and progress are read side by side)
- P3: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)
- P4: Without any real change, two stretches of 8M frames in the training log differ by about 2.7% in ships lost a minute, and by 3.8% and 8.2% in return (prior: worked out from the log between 24M and 40M frames, with the rise taken out)
- P5: A restart with the same network can go with a lasting jump (prior: seen once, in the shot level of one Gunbird agent at 27.8M frames; the cause is unknown)
- P6: The agents take about as many gems as a ship that stays where it was when the gem appeared (prior: our own count at 40M frames, reviewed)
- P7: The speed stays that of the first 40M frames, 188 minutes for the pair (prior: measured last night on the same PC)

## Success criteria

No claim is tested, so there are no verdict lines. The marks are fixed now, before any further training. They advise; Zoey decides.

### Are they still learning?

**The training log decides.** It holds about 700 finished games for each agent in 8M frames, over many networks. 100 test games show one network, which can be a lucky one.

| Mean over 8M frames | Agent 1, 32M to 40M | Agent 2, 32M to 40M | Clearly better, 72M to 80M | Clearly worse |
|---|---|---|---|---|
| Ships lost a minute | 1.240 | 1.243 | at most 0.95 times | at least 1.05 times |
| Return of a game | 48.2 | 55.8 | at least 1.15 times | at most 0.85 times |

Each agent is compared with itself. The first line that fits counts:

| Reading | When | What I would propose |
|---|---|---|
| **Still learning** | One of the two measures is clearly better in both agents, and the other is clearly worse in neither | Go on to 160M frames, as a new decision for you. Price: about 6.3 hours of the PC |
| **Flat** | Neither measure is clearly better in either agent | Time alone isn't the lever in Gunhed. The PC goes to the first change that passes its Mac test; until one does, it stays free |
| **Split** | Everything else | It is shown as it is. No longer run on this alone: I look at the agents' games first, to see what one does and the other doesn't |

- **Why two measures:** an agent can get further and earn more without losing fewer ships. An agent that hides loses few ships and earns less.
- **Where the marks come from:** the log's own ups and downs (P4). With no real change, ships lost pass by luck in about 3% of tries for one agent, the return in at most 4 to 5%.
- **What they would have said before:** from 16-24M to 32-40M frames "still learning"; from 8-16M to 16-24M "split".

How often each reading comes out, by what a doubling of the training truly brings, alike in both agents:

| Ships lost | Return | Still learning | Split | Flat |
|---|---|---|---|---|
| no change | no change | 0.1% | 10% | 90% |
| 0.95 times | no change | 31% | 51% | 18% |
| 0.90 times | no change | 96% | 4% | 0% |
| no change | 1.1 times | 5% | 42% | 53% |
| no change | 1.2 times | 66% | 33% | 2% |

- **Too good by a little:** slow swings over more than 8M frames aren't in these numbers. Agent 1's return once fell from 35 to 30 between 12M and 16M frames.
- **What the log can't do:** its games may run 80 minutes instead of 10, and the network changes within a stretch. If the test games point the other way, I say so; the reading stays the log's.

### Three questions beside it

They are read from the test games and don't change the reading.

| Question | At 40M | Mark |
|---|---|---|
| **Past the first mini-boss?** | reached in 6 and 25 of 100 games, passed in 0 and 0 | At 80M, at least 10 of 100 games past it, in both agents. The old mark |
| **Do they go for gems?** | 46% on their own path against 43% staying put; 47% against 48% | At 80M, at least 8 points above staying put in both agents, with the range for luck above 0 |
| **Does Agent 1 leave the corner?** | 80% of its play there; Agent 2: 35% | Under 50% for Agent 1, at 60M and 80M together |

- **Staying put:** a ship is imagined that stays where the agent's ship was when a gem appeared. The share of the same gems that it would meet is compared with the share that the agent's real path meets.
- **Gems** are counted at 80M only. If the difference there is between 4 and 12 points for an agent, the 60M games are counted too, and the mean of both decides.
- **The corner share jumps between networks:** 55, 77 and 80% for Agent 1 at 10M, 20M and 40M frames, 73, 70 and 35% for Agent 2. So this is a look, not proof.

### The restart

All 16 practice games begin anew at 40M frames, with new random draws. **What that does by itself can't be separated from the training.** The page shows the curve before and after it. **Every pause is one more restart,** the automatic ones too. The page lists them.

### Tolerances

Nothing is reproduced by a second training. What can be run again is exact.

- tolerance changed_settings: 0
- tolerance gunbird_reward_differences: 0
- tolerance pay_on_covered_ground: 0

## Method

### What stays, and what differs

- **Unchanged:** everything that shapes the training: game, picture, network, reward, 16 games a run, a decision every 4 frames, randomness bonus 0.01.
- **The learning rate stays on the line it has had from the start:** 0.00025 at 0 frames, 0.000175 now, 0.0001 at 80M.
- **At 80M frames both agents stop.** Everything needed to go on is kept. If they ever do, the rate stays at 0.0001.
- **New in the code: more saves.** Networks are also kept at 50M, 60M and 70M frames, as you found sensible on 2026-12-26, and the end is at 80M. That is two lines of settings, plus the experiment's new name. The training code stays as it is.
- **Also new, as you asked: it pauses by itself while you use the PC.** The watcher that is already on the PC says "busy" when a video or game fills the screen, or a game runs.
  - Busy: both agents save and leave the card, usually within about half a minute.
  - Idle for 5 minutes without a break: they go on. Only a pause of this kind ends by itself, never one made by hand or by a fault.
  - If the watcher says nothing, or something old, nothing changes: no pause and no going on.
  - A training started while the PC is busy waits before it touches the card.

| | This plan | The other way |
|---|---|---|
| Code | the small new build | last night's, told to go on to 80M |
| Extra price | a short review, 12 minutes of smoke and speed test on the PC | none |
| Networks after 40M | 50M, 60M, 70M, 80M | only 80M |
| Lost with it | nothing | the 60M look at corner and gems, and any later look between 40M and 80M |

The reading itself would be the same either way.

### Checked on the PC on 2026-12-27, changing nothing

| | |
|---|---|
| Both saved agents | there, at 40,001,536 frames. The files are undamaged, and copies are on the Mac |
| Code, game file, emulator | the same as at last night's speed test |
| Faults, pauses, other jobs | none |
| Windows updates | paused until 2027-01-02, no restart waiting |
| Free disk | 607 GB; the training needs under 1 GB |

Whether the agents load exactly on the card shows only at the start; training refuses to go on otherwise. The same loading passed in last night's speed test.

### Moving the agents to the new build

- **Only the two agents' own folders and the fixed test pictures are copied.** Last night's folder stays untouched.
- **Not copied:** the note that the checks have passed, or the new code's checks would be skipped; and last night's speed test, since the new code needs its own.
- **The run's own record of its starts begins anew,** because a start without one is refused.

### What is measured

- **The training log,** as before.
- **100 normal games** for each agent at 60M and 80M frames: 400 games. They end after 10 minutes at the latest. The 40M games are last night's.
- **For the gems,** the 80M games are played again from their stored button presses, to read where every gem was. A game counts only if it ends as stored.
- **Shown beside the marks:** ships lost a minute, return, score, new ground, bombs and shot level of the test games, with random play and the still ship as lines.
- **Videos** of the median game of each agent at 80M frames, for Zoey's chat only.

### Checks before the training

Each can fail, and each is tried with a planted fault.

- Every setting that shapes the training equals last night's, except the marks and ends above (`changed_settings`).
- On a made-up game: a run ended by the old settings goes on under the new ones. It loads exactly, has no gap or repeated step, keeps the learning rate's line and saves at every mark.
- The automatic pause, with a made-up watcher: busy, a gap of 2 minutes, idle, a pause by hand while busy, an old and a missing report.
- The three readings on both sides of their marks, and on last night's log.
- The gem count and the corner count give last night's reviewed numbers on last night's games.
- The old checks, the reward's on both games among them.
- **On the PC, about 12 minutes:** the smoke and the speed test, with a kill and restart on the card.

### What stops it

**Only faults:** a number that is no longer finite, four crashes in a row, too little memory or disk, a load that isn't exact. An agent that spends over a third of its play at the mini-boss sends a message, and nothing stops. Zoey can pause at any time, by hand or by filling the screen. The pauses are listed with the results.

### The page

**The live Gunhed page goes on at the same address, with all its graphs.** New on it:

- Every graph runs to 80M frames, with a line at 40M: "trained on from here, all games began anew".
- The two stretches that are compared are marked in the curves of return and ships lost a minute.
- Test games at 60M and 80M.
- A graph of the share of play in the bottom right corner, and one of gems met on the agent's own path against staying put.
- The marks and the reading of this plan. Last night's reading stays, with its date.
- **A correction:** "power-ups appeared" was about twice too high, so the share taken was too low. It is mended in the code, last night's results and the page before new numbers join it.

### Order

```mermaid
flowchart LR
    A[Plan: Zoey's yes] --> B[Small build,<br/>checks, review]
    B --> C[Smoke and speed test<br/>on the PC, 12 min]
    C --> D[40M to 80M<br/>on the PC, 3.2 h]
    D --> E[Test games, gems<br/>on the Mac, 1.5 h]
    E --> F[Reading, page]
```

### What it can't say

- **Two agents are a lead, not a finding.**
- Whether more time beats a change to the setup: none is compared here.
- Anything past 80M frames.

## Budget

| | |
|---|---|
| Smoke and speed test on the PC | about 12 min, as last night |
| Copying the agents, starting | about 5 min |
| Training, 40M frames each | about 3.2 h, as last night |
| Test games on the Mac | 4 sets, 12 to 18 min each: 50 to 75 min, half of them beside the training |
| Playing 200 games again for the gems, counting | about 20 min, or 40 if the 60M games are needed |

- **The budget of 360 minutes** is about 5 hours in all, and one for longer games or a crash. I stop and ask when it is used up.
- **Why the test games may take longer:** better agents play longer. The 12 minutes are last night's, the 18 are for games as long as the still ship's.
- **The card is needed:** training on the processor would take weeks.
- **Downloads:** none. **Disk on the Mac:** under 0.5 GB, with about 6 GB free. The copying and the games stop by themselves under 4 GB.
- **No reproduction run:** it would be a new sample at the full price. The checks are reproduced on the Mac, in minutes.

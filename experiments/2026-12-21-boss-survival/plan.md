---
id: 2026-12-21-boss-survival
title: boss-survival - does paying for staying alive while the stage stands still teach Gunbird's first boss, without reading the boss's health
claims: []
assumptions: [salimans2018learning#A1, salimans2018learning#A2, salimans2018learning#A3, salimans2018learning#A5, uchendu2023jump#A6]
status: approved
gpu: yes
budget_wall_min: 2045
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-21
---

# boss-survival - does paying for staying alive while the stage stands still teach Gunbird's first boss, without reading the boss's health

At a boss the stage stops, so a reward for distance stops too. Zoey's idea is to pay for staying alive during that time. The reward needs no
memory address for the boss, so it could serve every game.

**The reward, called `hold` below:**

1. While the stage stands still and the game is in play, each step pays as much as a step of scrolling.
2. One stop pays for two minutes at most. After that it pays nothing.
3. When the stage moves on, whatever is left of the two minutes is paid at once. After a game over it is lost.

**Two stages.** A checks the reward on stored games, on the Mac's CPU. If it passes and the user says go, B trains on TheaterPC: late starts in recorded wins, with and without `hold`.

**Amended 2026-12-21, before stage A's full run,** with the user's approval: a small pay for steps that score, in both arms, and one late-start window per recorded win. See "Amendment 1".

**Chosen by the user at approval, 2026-12-21:** 1 to 6 as recommended. 7 the other way: B waits for the user's go, since it takes TheaterPC for about a day. The go came the same evening: B starts if A passes every line and the PC is free, and comes back to the user otherwise.

| # | Choice | Recommended | Alternatives |
|---|---|---|---|
| 1 | What a stopped second pays | **The same as a scrolling second.** Being alive is then worth the same everywhere, and no new weight is needed. It would be about half of all reward for today's agents | Half as much: about a third of all reward, and a weaker signal at the boss. A quarter: about a fifth |
| 2 | The most one stop can pay | **Two minutes.** Longer than your longest loss (99 s), so a loss can't earn as much as a win | One minute: your longer losses would earn the full amount. Three minutes: more pay for waiting at bosses that never leave |
| 3 | Stops under 10 s | **Paid per second, but without the rest.** Otherwise a bomb that holds the stage for 2 s would earn two minutes' pay | Pay the rest there too, and accept that |
| 4 | The other rewards in B | **Outcome terms only:** distance, stage cleared, game over, small penalty for a lost ship. With today's reward, `hold` would be drowned out by the +1 for every scoring step | Today's reward in both arms: a known setup, but a poor test of `hold` |
| 5 | Where B's runs start | **From six agents trained for 20M steps** that already reach the boss with 2 to 3 ships | From scratch: twice the steps or more, much of it spent on learning to reach the boss |
| 6 | Size of B | **6 pairs of runs, 10M steps each:** about 22 hours of TheaterPC, up to 26 | 3 pairs: about 12 hours, but no result could pass the test. 5M steps: about 12 hours, with less time for the start to move back |
| 7 | When B starts | On its own, if A passes every line. Otherwise it comes back to you | **Always ask after A** (chosen) |

### Amendment 1

| Change | Before | Now |
|---|---|---|
| **The scoring term, `scored`** | None. Choice 4: outcome terms only | +0.01 on a step in play in which the score rises, whatever the size of the rise. Within one stop at most 1.0, so 100 such steps. Outside stops no limit. In both arms |
| **The reward that A judges** | `hold` | `hold+scored`, the one B trains on. Plain `hold` is still reported |
| **Late starts** | One window for all ten wins, moving back on any clear | One window per win, moving back only on clears with the kill's 10,000 points |

**The user's words,** in chat, before A's full run:

- "contra is a running gun, which is, almost like a shmup platformer hybrid. Binding of Isaac is a twin stick, right, which does share a lot of DNA with shmups. So that, I think that the fact that there's research there that shows that we need to do this is a pretty strong signal. So I do think we need to make these changes."
- On the size and the limit: "Yeah, I think in some games, boss farming for points is a legitimate strategy, right? It's not our priority right now ... being able to farm 4 points does indicate amount of skill where you could hopefully survive the level". The supervisor read this as approval and said so.
- On A4, if the known stop in stage 6 is all that fails: "I don't think we need to fix the stage 6 pause right away. ... maybe we need to find a way to detect those, but I don't think it blocks the run." So B may then start although the outcome is "ask".

**Why.** The agents were trained with +1 for every scoring step. Without it nothing pays a shot, and the habit of shooting could fade before the first kill.

| Source | Kind | What it says | What it is worth here |
|---|---|---|---|
| [Zhang et al. 2026](https://arxiv.org/abs/2501.16443), Hollow Knight bosses | Paper, sections read | Pays +1 per hit. Lists earlier boss work, all of which pays per hit | Another genre and learner. It never tests leaving the pay out |
| [Li et al. 2026](https://arxiv.org/abs/2608.09902), Dark Souls bosses | Paper, sections read | PPO with pay for damage learned nothing in 100,000 steps | Weak: far too few steps |
| Contra and Binding of Isaac bosses | Project pages the supervisor found by web search, not reviewed | They pay for damage | Shows common practice, not that it is needed |
| [Tao et al. 2024](https://arxiv.org/abs/2405.03379), robot control | Paper, sections read | One backward curriculum per demonstration | For the windows. Another field |
| [Resnick et al. 2018](https://arxiv.org/abs/1807.06919), mazes and Pommerman | Paper, sections read | Moving the start back too fast hurts, too slow only costs time | For the windows |

- No source tests this on a shooter's boss from the screen. A thesis on Hollow Knight (Lee 2023) could not be reached. The reading is in the task file of the prior-art check, not in the knowledge base.
- **Why a limit:** a win's lead over a lost fight that is waited out was 1.6. Without a limit, 160 scoring steps would undo it.
- **Why 0.01:** at 0.001 all the scoring of a fight, about 60 steps, would be worth less than one lost ship.
- **What was seen first:** scoring steps, their points and the lengths of fights, in the trial's 23 credits. None of A1 to A5 was looked at.

## Hypothesis

- **A: `hold+scored` passes.** In a fight a win always earns the full amount and a loss earns less, however long each took. The plain version without a limit must fail once a loss
  is long enough.
- **B: late starts help, and `hold` adds to them,** with `scored` in both arms. None of the 3,600 final games of the gamma run cleared stage 1, so the stage bonus has taught nothing yet. Late starts make the clear
  reachable. `hold` adds a signal in between: a ship that lives longer earns more.
- **What could go wrong:** the agent learns to dodge and not to shoot. In Gunbird that still clears the stage, because the boss leaves after about 140 s. Elsewhere it might not.

**No paper's claim is under test.** The closest are a stay-alive proxy in Riverraid [[pan2022effects#C6]] and late starts on Montezuma's Revenge [[salimans2018learning#C2]].
Both studied another game, and neither tested this reward.

## Premises

- P1: A stay-alive proxy in Riverraid stayed in line with the score as models grew, but some agents exploited a bug that halts the plane [[pan2022effects#C6]] (prior: so B looks for agents that wait)
- P2: Proxies that correlate with the true reward were still hacked, so stage A can reject `hold` but not approve it [[pan2022effects#C8]]
- P3: Moving the start back step by step through one demonstration beat it on Montezuma's Revenge [[salimans2018learning#C2]], and did much less well on Gravitar and Pitfall [[salimans2018learning#C7]]
- P4: The authors say late starts gave nothing without moving back step by step [[salimans2018learning#C5]], while in another setting random switch points were called quite competitive [[uchendu2023jump#C7]] (prior: we move back step by step, the safer reading)
- P5: A policy trained from demonstration starts lost most of its score under sticky actions [[salimans2018learning#C4]] (prior: ours trains with them, which may help)
- P6: A trained policy with a critic that starts from random values can lose its skill [[uchendu2023jump#C1]] (prior: training the critic first is a guess. The same claim reports a run whose critic was warmed up and whose agent still fell to zero, on Ant Maze with other learners. So the shake-down looks at full games right after the policy is let go)
- P7: A discount of 0.995 drops most of what happens more than about 200 steps, or 13 s, later [[schulman2016generalized#C6]]
- P8: Outside the potential form, an added reward can change which policy is best [[ng1999policy#C2]] (prior: `hold` is not a potential, so progress in full games is the judge)
- P9: Two groups of 5 seeds of the same setting can differ significantly [[henderson2018matters#C6]] (prior: so the runs are paired by starting agent and the margin is large)
- P10: The user's wins at the first boss last 92 to 126 s and the losses 45 to 99 s (prior: measured in our boss-health work)
- P11: Without shots the last form of Gunbird's first boss leaves after 138 to 140 s, pays no points, and the stage clears; a kill pays 10,000 points (prior: 2 development games without shots and 5 recordings, seen while preparing the boss-table experiment)
- P12: The boss's last form loses 1/8 of its health when a ship is lost (prior: the same development fights)
- P13: In Gunbird a bomb or a new ship can hold the boss back for up to 184 frames with the stage stopped, and the fifth stage stands still for up to 324 frames (prior: measured, lib/gthrl/README.md, "Distance")
- P14: Gunbird has no mini-bosses that stop the stage (prior: the user's knowledge of the game)
- P15: The first reward, 94.5% of it a penalty for lost ships, taught delay (prior: our first-loop run, exploratory)
- P16: The gamma run made 360M training steps in 58.2 hours on TheaterPC, evaluations included (prior: measured)
- P17: Game memory feeds the reward and the measurements, never the agent, and one-credit progress is the judge (prior: the user's standing choices)
- P18: Pay for damage or hits is what the boss work found has in common (prior: two papers and some project pages, none on a shooter's boss from the screen; see "Amendment 1")

## Success criteria

No claim is tested, so there are no verdict lines. The rules below are fixed now, and `results.md` records what they give.

### Stage A: may `hold` go on to training?

Stage A copies the scorer, the games and the ranking rule of `2026-12-21-reward-offline-scoring`, at the commit that gets merged (the copy starts from 8985d9b, its reviewed code, and follows any later change before stage A's full run). That rule's 75% bar, tie width and limits stay as they are. **The reward judged is `hold+scored`;** if it is rejected and plain `hold` isn't, that goes back to the user.

| # | Metric | What it is | `hold+scored` passes when |
|---|---|---|---|
| A1 | `hold_rank` | The outcome of that ranking rule for `hold+scored` | "not rejected" |
| A2 | `stretched_right` | Every recorded win against every lost fight, with the lost fight made longer by waiting, to 140 s and to 300 s, once without scoring and once with a scoring step on every step. Share of pairs in which the win earns more from the boss's entrance to the end of the fight (the clear or the game over included), undiscounted | 1.00 |
| A3 | `made_stops` | Stops of 10 s or more, with no boss in them, that begin within 3 s after a bomb or a lost ship, over all stored games | 0 |
| A4 | `rest_elsewhere` | Times the rest is paid anywhere but at a stage clear, over all stored games | 0 |
| A5 | `kill_marker` | Recorded wins with a step of 10,000 points or more in the 12 s before the clear, and lost fights with such a step anywhere | all wins, no losses |

| Outcome, first match | When | What follows |
|---|---|---|
| **The test is too weak** | The uncapped version has a `stretched_right` of 0.75 or more | Stop: A2 is broken. Back to the user |
| **Rejected** | A1 gives "rejected" or "blind at the boss", or A2 fails | No training. Back to the user |
| **Ask** | A3, A4 or A5 fails, or A1 gives "no pairs" | The stops or fights concerned are listed. The user decides |
| **Passed** | Otherwise | The user is asked whether stage B starts |

- **A2 is arithmetic, not evidence.** The stored losses are short, so none shows the plain version's fault. Stretching them does. A failure there means a mistake in the code.
- **The uncapped version may pass A1.** At a discount of 0.995 the old rule barely sees time spent late in a fight. That is why A2 exists. `results.md` reports both.
- **Scoring on every step is far worse than anything seen:** in the trial's fights at most about 1 step in 20 scored.
- **Only `hold+scored` is judged.** The other versions are reported. If one looks better, using it is a new choice for the user.

### Stage B: does it teach the boss?

The arms are `starts` (late starts, with the outcome terms and `scored`) and `starts+hold` (the same plus `hold`). At 5M and 10M steps each run plays 100 full games from the normal start, seeds 1000 to 1099. **The 10M games decide.**

| Metric | What it is |
|---|---|
| `clear_rate` | Share of the 100 full games that clear stage 1. It is 0 for all six starting agents |
| `lead` | `clear_rate` of `starts+hold` minus that of `starts`, averaged over the six pairs |
| `lead_p` | One-sided exact p, over all 64 ways to swap the arms within pairs |
| `kill_share` | Share of an arm's clears in which the boss was killed (A5's marker) and did not leave |

**Rule 1: does `hold` help?** First match.

| Outcome | When | What follows |
|---|---|---|
| **Neither works** | Both arms average below 5% | `hold` and late starts are not enough at this budget. A boss-health term is next, if an address was found |
| **`hold` helps** | `lead` is at least 10 points and `lead_p` at most 0.025 | `hold` goes into the reward, subject to rule 2 |
| **`hold` hurts** | `lead` is -10 points or less and the p in the other direction is at most 0.025 | Drop `hold` |
| **Late starts are enough** | `starts` averages at least 25% | Drop `hold`: the simpler recipe works |
| **Unclear** | Otherwise | Report. More pairs are a new approval |

**Rule 2: can new games skip the boss's memory address?**

| Answer | When |
|---|---|
| **Yes, on Gunbird's evidence** | An arm averages at least 25%, at least 4 of its 6 runs reach 10%, and its `kill_share` is at least 0.5. Try the simplest such arm on a second game before making it the rule |
| **Not yet: it waits** | The same, with a `kill_share` below 0.5. This works only where bosses leave. Test it on a boss that never does |
| **No** | Otherwise |

- 25%, 10% and the margin of 10 points are my choices.
- **What six pairs can show:** `lead_p` passes only if `starts+hold` is ahead in all six pairs. With a true lead of 1, 1.5 or 2 spreads of the pair differences that happens
  35%, 66% or 87% of the time. "Unclear" doesn't mean the arms are equal.
- `results.md` gives every run's numbers, so one lucky run can't hide.

### Tolerances

For stage A, which is exact arithmetic on exact replays. Stage B isn't reproduced.

- tolerance stretched_right: 0
- tolerance made_stops: 0
- tolerance rest_elsewhere: 0
- tolerance kill_marker: 0

### What was already seen

- While planning I worked out `hold`'s size from the gamma run's published totals, the discount table below, and the test's power. I scored no game.
- The scoring experiment's full run was still going. I read its plan, code and task file, not its results.

## Method

### The reward

The outcome terms are the scoring experiment's `out-0.1`: +1 per 1,000 new frames of scroll, +1 per stage cleared, -0.5 at game over, -0.1 per lost ship.

**`scored` adds** 0.01 on every step in play, with a ship, in which the score rises. Three choices of mine in it:

- **In every step in play, not only in stops.** A shot is then paid the same everywhere, and nothing new has to be detected.
- **Only the rise counts, not its size.** A part worth 6,000 points pays what a small enemy does.
- **The limit is per stop of `hold`,** in both arms, so the arms still differ in `hold` only. A new stop starts a new count. A step that ends a stop still belongs to it.

It pays for scoring, not for hitting. In Gunbird the points come from things destroyed or picked up, in fixed sizes (mostly 200, 400 and 500; the boss's parts 6,000), on about 4% of the steps at the
first boss and 7 to 10% elsewhere, though the shot is held on more than half of all steps. So most shots at the boss still earn nothing by themselves. Stage A reports this for all games.

**A game where score can be farmed:** in a stop the most is 1.0. While the stage moves it is limited only by the stage's length. If a player can hold the stage back without stopping it, or the game never ends, farming pays without
limit. Gunbird's stage scrolls by itself.

`hold` adds:

| Part | Value |
|---|---|
| Per step in a stop | 0.004, as for 4 frames of scroll |
| The most per stop | 7.1, as for 120 s of scroll (7,115 frames at 59.29 a second) |
| A stop begins | On a step in play, with a ship, on which the progress clock doesn't move |
| A stop ends | When the clock has moved 120 frames since, or the stage count goes up, or the game is cleared. Shorter moves belong to the stop, so a jerking stage can't collect twice |
| The rest | Paid on the step the stop ends, if it held at least 10 s in play |

**What a new game needs:** progress, lives, game over and stage clear, as for the outcome terms. The clock is the hard part. In Gunbird it needs the stage's position words and the boss
byte, because the background scrolls on during most fights. Any reward for distance needs that too, so `hold` adds nothing to map. But it isn't free.

**How each kind of stop is treated:**

| Stop | Treatment |
|---|---|
| Boss | Paid, with the rest at the clear |
| Boss that leaves | The same as a kill. `hold` can't tell them apart |
| Boss that never leaves | Paid for two minutes, then nothing. From there only the stage bonus and the distance beyond it reward a kill |
| Mini-boss that stops the stage | Its own two minutes, and its own rest |
| Mini-boss that doesn't | Nothing: distance goes on |
| Boss rush | Each fight separate if the stage moves between them, otherwise one stop with one limit |
| Pause, scene between stages, continue screen | Not in play: no pay, and no time used up |
| Lost ship and its replacement | Paid, since the shared memory map can't tell. A living ship earns the same, so dying gains nothing |
| Bomb that holds the stage | Paid per second. If the boss follows, it is part of that stop. Otherwise it is too short for the rest |
| Quiet stretch of 10 s or more | Paid like a boss, the rest included. A4 looks for these |

**The known gap:** a stop beaten in under 10 s doesn't get the rest, so there a faster kill earns less. A lists every stop with its length.

### Is sooner better?

With discount γ, let R be what is left of the 7.1, S the value of clearing (stage bonus and what follows), and r the pay per step. Clearing one step later changes the return by
-(1 - γ)(R + S - r). So with the rest, sooner is never worse, and better whenever R + S exceeds one step's pay.

| Version | Undiscounted | γ = 0.995 (ours) | γ = 0.999 |
|---|---|---|---|
| `hold` | No difference, except the risk of dying | Sooner is better | Sooner is better, but the pull is weaker |
| Limit, but no rest | Waiting pays, up to the limit | Sooner is better if S is above 0.8 | Sooner is better only if S is above 4 |
| No limit, no rest | Waiting always pays | As in the row above, but without end | As in the row above, but without end |

**With `scored`,** let p be 0.01 if the extra step scores, else 0. Clearing one step later then changes the return by p - (1 - γ)(R + S - r), until the stop's 100 scoring steps are used up:

| | γ = 0.995 (ours) | γ = 0.999 |
|---|---|---|
| The extra step doesn't score | Sooner is better | Sooner is better |
| It scores | Waiting is better once R + S is under 2.0. With S = 1, the stage bonus alone, that is after about 103 s | Waiting is better as long as R + S is under 10, so always |
| It scores as often as measured, 1 step in 25 | Sooner is better: 0.0004 against at least 0.005 | Sooner is better: 0.0004 against at least 0.001 |

So an agent that could score on every step would gain by waiting for the last of its 100. What it gains is at most 1.0, and a clear after that still pays more than none: at any length a win earns at least
0.6 more than the longest lost fight that scored all it could. With the 60 scoring steps of a real win the lead is about 1.2.

**But at 0.995 the agent can't see a kill from the boss's entrance.** A win 92 s away counts 0.1%. From there `hold` looks like 0.8 for anyone who survives a minute. So early in the
fight it teaches survival, and only the last 15 to 30 s teach the kill. Late starts begin exactly there, and the critic has to carry that value back. I keep
0.995, since the run at 0.999 didn't separate from the control and its critic started weak.

### How much of the reward is it?

From the gamma run's control, 300 final games per row (boss time measured, scroll taken as 2,320 frames, every ship lost):

| Agents | Full rate | Half | Quarter |
|---|---|---|---|
| At 10M steps | 40% | 25% | 14% |
| At 20M steps | 50% | 33% | 20% |

**This is large, but unlike the first reward's 94.5%.** That was a penalty every game paid in full, so it couldn't tell games apart. `hold` differs between games, and it stops after
two minutes. The two penalties together stay near 13% at the full rate. Stage A reports the measured shares, and B reports them during training.

**`scored`** is about ten times its trial value at 0.001 (1.5% of the agents' reward), so I expect 10 to 15% for the agents and about 10% for people.

### Stage A: steps

1. Build the harness and play the stored agents' 310 games and 100 random games again, as in the scoring experiment. Replay those, the 17 recorded agent games and Zoey's recordings. Its run
   folder isn't used, so stage A repeats from a fresh clone.
2. Find every stop, and score these versions. None but `hold+scored` is judged.

| Version | Why |
|---|---|
| `hold+scored` | The candidate |
| `hold` | The candidate before amendment 1: shows what `scored` changes |
| `hold+scored-0.001` | A tenth of the scoring pay, with the same limit of 100 steps a stop |
| `out+scored` | The reward of B's other arm |
| `out-0.1` | The outcome terms alone |
| `hold-60`, `hold-180` | Other limits |
| `hold-half`, `hold-quarter` | Other rates |
| `hold-norest` | Limit without the rest |
| `hold-plain` | No limit, no rest: should fail A2 |
| `first`, `score` | The scoring experiment's known-bad rewards |

3. Apply the rule. List every stop by stage, length and cause, every fight one by one, and the worst pairs.

**Limits:** no stored agent beats the boss, so every win is Zoey's. Only Gunbird is covered. Gunhed's first boss leaves at 92 s, inside the two minutes, so by arithmetic waiting and killing
earn the same there. Its 11 extra ships earn nothing directly.

### Stage B: training

```mermaid
flowchart TD
  A["stage A passed"] --> G["the user says go"]
  G --> C["code, smoke, code review"]
  C --> S["shake-down on TheaterPC, 2 hours"]
  S -->|"a check fails, or over 27 hours projected"| X["stop, report"]
  S --> P["pairs 1 and 2"]
  P -->|"a stop rule applies"| X
  P --> R["pairs 3 to 6"]
  R --> E["rules 1 and 2, results"]
```

**Shared by both arms:**

| Setting | Value |
|---|---|
| Starting agents | The gamma run's `C` and `LR`, seeds 1 to 3, at 20M steps: 6 agents, one pair each. All reach the boss, at a distance of 2,211 to 2,293, and none clears |
| Network and PPO | The control's (`stack-kick`, γ 0.995, λ 0.95, 128 steps, 16 environments), also for the `LR` agents |
| Steps | 10M, the learning rate falling from 1.25e-4 to 0 |
| Critic first | For the first 0.5M steps only the critic's last layers train, on the arm's own reward. The policy can't move |
| Pull toward the starting agent | 0.5, falling to 0 between 0.5M and 1.5M steps. Only on the way to the first boss |
| Reward size | Everything times 10, so returns are about as large as the critic is used to |
| Seeds | 1 to 6, one per pair, the same for both arms |

The learning rate, the critic's 0.5M steps, the pull and the factor of 10 are guesses, the same in both arms.

**The pull** (narrowed on 2026-12-21, before B was reviewed): it applies only to steps on the way to the first boss, that is in stage 1, with the stage moving and no boss up.

- **Why:** the starting agents know that part. None has beaten the boss or seen stage 2, which late games reach after a clear, so there a pull would only hold the agent back.
- **Strength:** each step it applies to is pulled as hard as before.
- **End:** still 0 from 1.5M steps on. If full games lose the way to the boss in the shake-down, a longer fall is the first thing to try, before the 12 runs.

**Late starts:**

- **From:** Zoey's 13 recorded wins over the first boss. Ten give start points, one every 2 s. The last three (93936, 97374, 1745) are held out for measuring. `lib/gthrl`'s export already
  cuts such points, about 500 in all (guess).
- **How many:** 8 of the 16 environments always start late. The other 8 play full games, so the way to the boss isn't forgotten.
- **Where:** every one of the ten wins has its own window, first 10 to 20 s before its stage clear. As soon as 4 of the window's last 20 games (20%) have killed the boss, that window moves back 4 s. The 20% is
  the value [[salimans2018learning]] used, the rest my guess. Once a window reaches 10 s before the boss, its starts are drawn from the whole fight.
- **What counts:** only games that began at the window's present place. A kill is a clear with the 10,000 points in the 12 s before it. A clear without them, the boss having left, counts neither for nor against,
  and is reported. A game over counts against.
- **Why 20 games and not 50:** each win gets a tenth of the late games. I tried the rule on a made-up learner, with ten windows, fights as long as the recorded ones and 6,000 late games (a guess: half of 10M steps at about 800 a game).
  The table gives how much of the way back to the boss's entrance the windows went. `check_starts` repeats the middle row.

  | Window | A kill in 5% of games (luck) | 20% | 30% |
  |---|---|---|---|
  | 10 games | 34% | 100% | 100% |
  | **20 games** | **5%** | **98%** | **100%** |
  | 50 games | 0% | 42% | 73% |

- **Which win:** a win whose window lags is drawn more often, at most twice as often as one that has arrived. Then a point is drawn evenly within its window. This is a choice: Tao et al. do something like it but never test it by itself.
- **First windows:** the shake-down counts how often the starting agents kill there before the policy moves. If that is most games, it goes to the supervisor before the 12 runs.
- **Pace:** the shake-down projects how many late games a full run gets, and says whether the windows could arrive.
- **After the clear** the game goes on until game over, so the agent also learns what follows.
- **`hold` in a late start** continues the recorded stop: time already spent in it counts as paid. Otherwise a start near the end would earn two minutes' pay for ten seconds.
- **Waiting counts as a success here too,** and is reported apart.

**Order:** both arms of a pair run together. Two at a time was the gamma run's measured best.

### Does it kill or only wait?

The reward can't say, so this is measured beside it:

| Measure | Needs |
|---|---|
| Killed or left, per clear | Points only: the last form's kill pays 10,000, leaving pays none |
| Points at the boss, and parts destroyed by their known points (6,000, 1,000, 10,000) | Points only |
| Time at the boss, and share of fights over 120 s | The clock |
| Shots per second at the boss | The agent's buttons |

- **No health readout:** the boss-table experiment was abandoned (the user, 2026-12-21: no more boss-health work), so points, the clock and shots stand in for it. The picture signal is dropped too: a review found that it had passed on the boss's death explosion.
- The boss's health is never part of the reward or of what the agent sees.
- **Does waiting matter for progress?** Not at this boss: the stage clears either way, and progress is the judge. It matters for games whose bosses never leave. Rule 2 therefore asks for kills.
- **At every evaluation, from the first on:** shots per second at the boss, the share of clears that are kills, and the signs of a cheated reward:
  - every payment of `hold`'s rest, with its stage and whether a boss was up; training logs an alarm when one isn't at a clear;
  - ships lost at the boss, and ships and bombs left at a clear;
  - how often a stop reaches the limit of paid scoring steps;
  - the critic's error over the 5 s before a clear;
  - the longest game, with the cap of 288,000 frames;
  - recordings of all full games, kept on the PC, with the best and the longest named.
- **Warning sign, reported:** `starts+hold` shoots less than half as often at the boss as `starts` and doesn't clear more.

Also reported per run: distance, reach, ships at the boss, how far back each window moved, late clears with and without the kill, each reward term's share, progress against return during training, and 60 games from the held-out wins (15, 45 and
75 s before the clear, and 10 s before the boss, 5 seeds each).

### When it stops

- **Before B:** a starting agent is missing on TheaterPC, or its hash differs from the gamma run's record. I haven't checked.
- **Shake-down:** a savestate from the Mac doesn't load and play on the PC (not tested yet), a check fails, or the projection for B passes 27 hours.
- **After pairs 1 and 2,** with the other four not started: in all 4 runs the middle one of the ten windows (the median of their far ends) is still within 30 s of the clear; or in all 4 the mean distance of the 5M games is under 2,000, so the way to the
  boss was forgotten.
- **Any time:** a loss that isn't finite, a fourth death of one trainer, or twice the budget.
- Poor play stops nothing else. No arm is changed midway.
- **Known weakness, found after the code was reviewed and before the 12 runs; the rule stays as approved.** The first half of the rule after pairs 1 and 2 can hardly fire. A window leaves the 30 s once it has moved three times, and the first windows are nearly free: an untrained network killed the boss in 72 of 100 games there, in 20 of 60 three moves back, and in 2 of 60 six moves back. So a window's first four or five moves don't show learning, and the table's "5% (luck)" doesn't hold for them. The verdicts don't rest on windows: both rules use only full games from the normal start.
- **Correction, 2026-12-22, during the 12 runs: where this plan says that the first boss leaves, it blows up.** At its time limit the last form explodes and the stage clears, as after a kill, but without the kill's 10,000 points. Seen in agents' games and checked against the score. The marker and the rules don't change, since they read the points.
- **At the 5M evaluations,** look first at how many games lose a ship before the boss, then at clears by waiting, both per arm. In the shake-down more games lost a ship on the way once the pull had ended. These are observations, not criteria.

### Assumptions

| Assumption | Here |
|---|---|
| [[salimans2018learning#A1]] the game can be set to any state of the demonstration | **Met** on the Mac. On TheaterPC the shake-down tests it |
| [[salimans2018learning#A2]] a deterministic game, with the score as reward | **Broken on purpose:** sticky actions, and a reward for progress |
| [[salimans2018learning#A3]] a successful demonstration from start to end | **Partly:** complete for stage 1, the only part used, and ten of them |
| [[salimans2018learning#A5]] settings tuned per game, and a large network | **Broken:** untuned, with our usual network. A failure could be due to this |
| [[uchendu2023jump#A6]] simulated tasks with sparse rewards | **Partly:** simulated, but with rewards on most steps |

### Code and checks

New code goes in `src/`: the reward, the late starts, the critic's first steps, the measures and the rules. The scorer is copied, with its commit named. No change to `lib/` or the harness: a reset from a
savestate exists. `run.sh` takes the stage, so A can be repeated alone. The code is written before the scorer is merged. If that run reports its rule as too weak, this one stops.

In `src/checks/`, run first:

- `check_hold` (Hypothesis): on made-up games, a stop never pays more than the limit. A clear after 10 s brings any stop to exactly the limit. A game over forfeits the rest. Pauses and scenes pay nothing. A jerking stage collects once.
- `check_sooner` (SymPy): the formula under "Is sooner better?", and the code against it.
- `check_same_reward`: the reward in training equals the scorer's, step by step, on the same game.
- `check_resume_stop`: a late start carries over the time already spent.
- `check_scored`: the pay for scoring steps, its limit in a stop, and that no limit applies outside.
- `check_starts`: each window moves as written, on kills only, held-out recordings are never used, and 8 environments start late.
- `check_critic_first`: the policy stays the same, bit for bit, while only the critic trains, and the pull reaches only the steps it should. `check_same_reward` covers which steps those are: none in stage 2.
- `check_arms`: the two arms of a pair differ in `hold` only.
- `check_kill`: killed, left and lost on made-up fights.
- `check_rules`: every outcome, on and beside each boundary, and the p over all 64 swaps.

**Smoke:** both stages on a made-up game on the CPU, with a kill and resume, a savestate that doesn't load, a full disk, a memory limit and each stop rule. It needs no ROM, so CI can run it. **Shake-down on
TheaterPC, before B:** the CUDA checks, one pair for 300,000 steps with evaluations, savestates from all ten recordings, and a kill and resume on the GPU.

**Results are marked exploratory,** because B isn't reproduced. A is.

## Budget

**2,045 minutes, about 34 hours: 1,955 for the run and 90 for reproducing stage A.**

| Item | Minutes | Basis |
|---|---|---|
| **Stage A, Mac CPU** | | |
| Harness builds and environment | 10 | Guess. Two builds took under 2 minutes with warm caches |
| Playing 410 games again | 36 | 31 for the agents' 310 measured earlier, 5 guessed |
| Replays, scoring, results | 30 | Guess |
| Margin | 14 | |
| **One run of A** | **90** | |
| Smokes and trials while building | 45 | Guess |
| **Stage B, TheaterPC** | | |
| Cutting the start points, on the Mac | 15 | Guess |
| Shake-down | 120 | Guess, a little under the gamma run's 3 hours |
| Training, 12 runs of 10M steps, usual evaluations included | 1,400 | Measured rate: 1,164 (19.4 hours). Plus 20% for loading savestates and new code, a guess |
| 720 games from held-out starts | 60 | Guess |
| Results | 60 | As the gamma run planned |
| Margin, 10% | 165 | |
| **The run's share** | **1,955** | |
| **Reproduction of A** | **90** | A fresh clone |

- **TheaterPC is busy for about 22 hours if all goes well, 26 in the slow case.** The fans run all that time.
- **B isn't reproduced:** it would cost the same again and give a new sample, not a repeat. The six pairs are the repeats.
- **GPU:** TheaterPC's RTX 3080, for B only. The Mac's GPU isn't used. Nothing is rented.
- **Downloads: none.** Packages come from the caches on both machines. If one is missing, the run stops and says so.
- **Disk:** about 3 GB on the Mac (guess). It refuses to start under 4 GB free.
- **If A fails,** about 135 minutes are spent, and 90 more for its reproduction.

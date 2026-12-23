---
id: 2026-12-22-boss-practice
title: boss-practice - does an agent keep killing Gunbird's first boss in practice games when practice waits for it, when only a kill pays, or when it is held to its old habits there
claims: []
assumptions: [salimans2018learning#A1, salimans2018learning#A2, salimans2018learning#A3, salimans2018learning#A5, schmitt2018kickstarting#A1, schmitt2018kickstarting#A2, schmitt2018kickstarting#A3, schmitt2018kickstarting#A4, schmitt2018kickstarting#A6, schmitt2018kickstarting#A7, uchendu2023jump#A6]
status: approved
gpu: yes
budget_wall_min: 515
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-23
---

# boss-practice - does an agent keep killing Gunbird's first boss in practice games when practice waits for it, when only a kill pays, or when it is held to its old habits there

In `2026-12-21-boss-survival` the agents practised on games that start late in recorded boss fights. They could kill the boss there before training. Within about 1M steps of being allowed to change they had stopped, and later most practice games ended with the boss outlasted. This is a small test of three fixes: six runs of 2M steps.

| Arm | What changes against the stopped run's arm without `hold` |
|---|---|
| **`later`** | Practice doesn't move back until the agent can learn |
| **`later+kill`** | The same, and clearing the first stage without killing the boss earns no stage bonus |
| **`later+pull`** | The same as `later`, and the pull toward the starting agent also applies at the boss, not only on the way there |

The second and third arm each differ from `later` in one thing. Each arm trains once from each of two starting agents. The pay for staying alive (`hold`) is in none of them.

**To decide at approval:**

| # | Choice | Recommended | Alternative |
|---|---|---|---|
| 1 | **The pass rule. This differs from the page of 2026-12-22** | **Kills from three fixed places in the fight,** compared with the agent's own starting agent | The page's rule: kills in at least 1 in 5 practice games at the end. It can't be met, see "Why the pass rule changed" |
| 2 | What `later+pull` adds to | `later`, so the pull is the only difference | `later+kill`: then a pass wouldn't say whether the pull works without the new reward |
| 3 | How long the pull lasts at the boss | As on the way there: full until 0.5M steps, gone at 1.5M. The verdict then comes from an agent that has trained 0.5M steps without it | Kept on to the end: kills could then last only because the agent is held in place |

**Amendment 1, approved by the user on 2026-12-23** (the plan itself on 2026-12-22): a new measure, under "Success criteria". It replaces choice 1 above. The Mac plays the fixed games, and the budget is 515 minutes.

**Nothing trains until** the training logs' time split (branch `gthrl-time-split`) is merged and this branch contains it (the user, 2026-12-22).

## Hypothesis

- **`later` keeps more kills than the stopped run, and may not keep enough.** There, 45 to 47 of the 46 to 53 window moves came while the agent wasn't allowed to change. When it was released, it practised where even an unchanged agent kills in about 1 game in 20. Few kills were left to learn from.
- **Forgetting is a second cause.** From 1 to 2M steps the released agents also killed less often than unchanged agents in the same windows. `later` doesn't prevent that. `later+pull` works against it directly.
- **`later+kill` matters most once outlasting has begun.** Between 1.5 and 2M steps an outlasted practice game returned 10.6 and 11.8 in the two runs without `hold`, and 10 of that was the stage bonus. A lost one returned -6.2. Without the bonus, outlasting would still beat losing, but be worth far less than a kill (17.0 and 18.6 in the early windows).

All of this comes from two starting agents with one run per arm, so it is likely and not proven. No paper's claim is under test.

## Premises

- P1: Moving the start back step by step through one demonstration beat it on Montezuma's Revenge [[salimans2018learning#C2]], and its authors say starts without that gave nothing [[salimans2018learning#C5]]
- P2: The same method did much less well on Gravitar and Pitfall [[salimans2018learning#C7]]
- P3: A constant pull toward a teacher did well early and then levelled off near the teacher [[schmitt2018kickstarting#C5]], and letting it fade quickly mattered [[schmitt2018kickstarting#C7]] (prior: so ours fades to 0 before the agent is judged. Their setting is 30 tasks and billions of frames, so this is a guess here)
- P4: In Minecraft, reinforcement learning without a pull to the pretrained policy stalled, which the authors put down to forgetting [[baker2022video#C11]] (prior: the same may happen at our boss)
- P5: A trained policy with a critic that starts from random values can lose its skill [[uchendu2023jump#C1]] (prior: training the critic alone first is a guess, kept from the stopped run)
- P6: Outside the potential form, a changed reward can change which policy is best [[ng1999policy#C2]] (prior: that is what the kill arm is for, so its new reward is scored on stored games first)
- P7: Two groups of 5 seeds of one setting can differ significantly [[henderson2018matters#C6]] (prior: so one run per cell can't settle a close result, and a pass needs both starting agents)
- P8: Before training, the two starting agents killed the boss in 74% of practice games from level 0, 42% from level 1, 43% from level 3, 28% from level 5 and 17% from level 6 (prior: measured, 1,158 practice games of the stopped run's first 0.5M steps, both agents together. Level n begins 20 + 4n seconds before the stage clear)
- P9: At its time limit the boss blows up and the stage clears without the kill's 10,000 points (prior: seen in agents' games and checked against the score)
- P10: The kill's 10,000 points told every kill at the first boss from every loss there in 434 stored fights (prior: measured in the stopped experiment's stage A)
- P11: Outlasting the boss is a skill too, and progress in one-credit games is the final judge (prior: the user's standing choices)

## Success criteria

No claim is tested, so there are no verdict lines. These rules are fixed now, and `results.md` records what they give.

### Amendment 1: a measure that can tell skill from none

**Proposed 2026-12-22, approved by the user 2026-12-23 as recommended.** It replaces "The measure", "Before training: is the measure able to fail?" and the budget. The arms, what each pattern means and the reward's scoring stay. No arm has been trained.

**Why.** The code review let two untrained networks play the approved 300 games. They killed the boss in 103 and 104, `C-seed1` in 116 and `LR-seed1` in 148. An agent that had lost all its skill would have been graded "kept" against `C-seed1`. These places are too easy for that agent to show anything.

#### New places

200 games per agent at each of levels 3 to 8, on the Mac. A level is used if both starting agents beat the untrained networks there with the 95% interval of the lead above 0. The rule was committed before the games (539e979b).

| Level | Starts at the earliest, before the clear | `C-seed1` kills | `LR-seed1` kills | Untrained, two networks | Used |
|---|---|---|---|---|---|
| 3 | 32 s | 98 | 104 | 68, 64 | **yes** |
| 4 | 36 s | 66 | 68 | 48, 40 | **yes** |
| 5 | 40 s | 44 | 41 | 28, 26 | **yes** |
| 6 | 44 s | 18 | 9 | 9, 7 | no: `LR-seed1` doesn't lead |
| 7 | 48 s | 14 | 9 | 0, 3 | **yes** |
| 8 | 52 s | 12 | 5 | 3, 2 | no: `LR-seed1` doesn't lead |

- Over the four levels both starting agents kill in 28% of games and an untrained network in 17%. **So the skill to be kept is about 10 kills in 100 games.** That is little, and it is why many games are needed.
- **One correction, made with the first outcome known (13eeceb3).** An untrained network plays almost at random, so with shared seeds my two had played the same games. I gave the second one games of its own. The rule stayed, and chose the same four levels both times.

#### New measure

**`skill_kept[run]`** = (run's kill rate - untrained rate) / (starting agent's kill rate - untrained rate), all over the same four levels. It is 1 for an agent as good as before and 0 for one without skill. It replaces `kills_kept`, which is still reported.

- **Games:** 1,052 per agent, 263 at each level. New start points and seeds, not those that chose the levels. The untrained rate comes from two networks with games of their own, 2,104 together.

| Grade of a run, first match | When |
|---|---|
| **Better** | It kills in at least 10 more games of 100 than its starting agent (as before). That is now about twice the skill |
| **Kept** | `skill_kept` is at least 2/3 |
| **Lost** | Otherwise |

An arm still passes when both its runs are "kept" or "better" and practice moved back at least three times in each.

**How sharp it is,** simulated from these kill rates, 20,000 tries. The first number assumes that the starting agents' lead is a quarter smaller than measured, because chosen levels look better than they are. The second takes the lead as measured.

| Skill that a run has left | Graded "kept" or better |
|---|---|
| None | 0%, 0% |
| A quarter | 1%, 0% |
| Half | 19%, 12 to 13% |
| Three quarters | 67%, 71 to 72% |
| All | 96%, 99% |

The bar and the number of games follow from the committed rule: the highest of three bars (3/4, 2/3, 1/2) at which no skill is graded "lost" in 99% of tries and all of it "kept" in 95%, with at most 1,200 games. At 3/4, 1,200 games weren't enough.

#### New test before training

All of these must be graded "lost" against both starting agents. If one isn't, the measure is blind: stop, back to the user.

- **Each untrained network,** with the other one's games as the untrained rate.
- **The stopped run's `starts` agent of pair 1 at 5M steps,** as before.

It also stops if a starting agent doesn't kill more often than the untrained networks.

#### Where the games are played, and the time

**Decided 2026-12-23: the Mac.**

| Choice | TheaterPC is busy | Mac's processor is busy, beyond the scoring |
|---|---|---|
| **The Mac plays all games from fixed places (recommended)** | About 2 h 35 min with the margin. That is less than the 3 hours approved | About 75 min: 35 before the training, 40 after |
| TheaterPC plays them, as approved | About 4.5 to 6.5 hours (guess) | None |

- The Mac plays such a game in 2.3 s with six at once, so 5,260 games before the training and 6,312 after take 35 and 40 minutes. In the stopped run TheaterPC took about 10 s for a similar game beside the training.
- With the Mac, the test before training is done before TheaterPC is touched. All agents are played on the same machine, so none is favoured. The six trained agents are copied over (small files), and each is checked to give the same outputs before it plays.

**New budget: 515 minutes instead of 425.**

| Change | Minutes |
|---|---|
| Games that chose the levels, already played | +40 |
| Fixed games on the Mac | +75 |
| Fixed games on TheaterPC (10 for the test, about 15 of the 20 after the runs) | -25 |

#### What was already seen, added

- The reviewer's 1,200 games at levels 1, 3 and 5: untrained 60, 36, 7 and 61, 36, 7 of 100; `C-seed1` 63, 38, 15; `LR-seed1` 69, 56, 23.
- The 6,000 games that chose the levels, 1,200 of them the replaced ones.
- An earlier test of 60 games each at levels 3, 6, 10 and 15.
- No game of a trained arm, and none of the 5M agent at these places.

#### What it still can't show

- **Skill at the whole boss fight.** The places are its last 32 to 48 seconds, at the earliest.
- **A loss of a quarter to a half** is often not told from none, or from all.

### The measure

*Replaced by Amendment 1. Kept as the record of what was first approved.*

**`kills_kept[run]`**: the agent at 2M steps plays 300 games from fixed places, and so does its unchanged starting agent. The measure is the first one's kills divided by the second one's.

- **Places:** 100 games each at levels 1, 3 and 5, so 24, 32 and 40 s before the clear at the earliest. Start points and seeds are the same for every agent. The games end at the clear or at game over.
- **Why not level 0:** even an untrained network kills in 72 of 100 games there.
- **All games count,** also those in which the boss is outlasted.

| Grade of a run, first match | When |
|---|---|
| **Better** | It kills in at least 10 more games of 100 than its starting agent |
| **Kept** | `kills_kept` is at least 0.75 |
| **Lost** | Otherwise |

**An arm passes** when both its runs are "kept" or "better", and practice has moved back at least three times in each (all ten windows counted together).

- **How sharp it is,** simulated from the levels' kill rates, 3,000 tries: an agent as good as before is graded "kept" or "better" in nearly every try, one that kills half as often in none, one at exactly three quarters in half of them. "Better" is found in 75% of tries when it kills a third more often, and in 99% when half more.
- 0.75 and 10 points are my choices.

### What each pattern means

| `later` | `later+kill` | `later+pull` | What follows |
|---|---|---|---|
| Passes | any | any | **Take `later`.** It is the simplest, and surviving stays paid in full |
| Fails | Passes | Fails | **Take `later+kill`.** Outlasting was crowding out the kill |
| Fails | Fails | Passes | **Take `later+pull`.** Forgetting was the main fault |
| Fails | Passes | Passes | **Take `later+pull`.** It needs no number from the game and leaves surviving paid |
| Fails | Fails | Fails | **Stop.** None of the three is enough alone. Whether to try the last two together is a new question for the user |

- **An arm that passes with one starting agent only counts as failed here, and is named "not settled".** If no arm passes and one is "not settled", the next step is a second training seed for it with both agents: 36 minutes more, which needs a new approval.
- **If another arm is "better" with both agents where the chosen one is only "kept",** `results.md` says so beside the choice, and the user decides.
- **A pass doesn't start a long run.** It shows that kills last for 2M steps in practice, not that the agent beats the boss in a full game. There it arrives with about 2 ships and no bombs. The runs keep the 10M schedule, so a passing one can be continued from its checkpoint, with a plan of its own.

### Before training: is the measure able to fail?

*Replaced by Amendment 1. Kept as the record of what was first approved.*

The stopped run's `starts` agent of pair 1 at 5M steps is known to have lost its kills. It plays the same 300 games. If it isn't graded "lost" against its starting agent, the measure is blind: stop, back to the user.

### Before training: may the new reward be used?

Stage A of the stopped experiment is run again on the Mac for the reward of `later+kill`. The other two arms use `out+scored`, which stage A has already scored.

| # | Metric | What it is | Passes when |
|---|---|---|---|
| A1 | `kill_rank` | The outcome of the old ranking rule for the new reward | "not rejected" |
| A2 | `stretched_right` | Every recorded win against every lost fight made longer by waiting. Share of pairs in which the win earns more | 1.00 |
| A5 | `kill_marker` | Recorded wins with a gain of 10,000 points in the 12 s before the clear, and lost fights with one anywhere | all wins, no losses |
| A6 | `timeout_below_kill` | New. Outlasted games against the recorded kill from the same start point. Share in which the outlasted game returns less, from the start point to the clear, undiscounted | 1.00 |

- **For A6** the stopped run's two 5M agents of pair 1 play 200 practice games on the Mac, in the windows they had reached. I expect about 100 outlasted ones (guess). Under 30 is too few: back to the user.
- **If A1, A2, A5 or A6 fails, `later+kill` doesn't train** and goes back to the user. The other two arms go on, since their reward doesn't change.
- **A1, A2 and A5 should come out as for `out+scored`,** since no stored game outlasts the first boss. They guard against a mistake in the code. A6 is the real test. It can fail: an outlasted game may collect up to 1.0 for scoring steps, as much as the stage bonus it loses.

### Tolerances

For the scoring on stored games, which is exact. The training isn't reproduced: it would be a new sample, not a repeat.

- tolerance stretched_right: 0
- tolerance kill_marker: 0
- tolerance timeout_below_kill: 0

### Why the pass rule changed

The page's rule was: kills in at least 1 in 5 practice games after 1.5M steps. But a window moves back as soon as 4 of its last 20 games are kills, so practice always settles where kills are rare, however good the agent is. I simulated 400 runs per row with `later`'s rule and P8's kill rates (7% at levels 7 and 8, 2% beyond, both rounded from small samples):

| Agent | Practice games won at 1.5 to 2M | Mean level reached | Passes the page's rule |
|---|---|---|---|
| Unchanged | 7.5% | 7.3 | 0 of 400 |
| Kills half as often | 11% | 5.9 | 0 of 400 |
| Kills from 16 s further back | 9% | 11.2 | 0 of 400 |
| Kills from 40 s further back | 14% | 16.9 | 0 of 400 |

So that rule would have failed every arm, and a worse agent could look better than a good one. The share is still reported, beside the levels reached.

### What was already seen

- The stopped run's data, all of it that is on the Mac. The three changes, the levels and the thresholds were chosen with it in view.
- Nothing of any new run. No arm has been trained, not even briefly.

## Method

### The three changes

**`later`, in all arms.** For the first 0.5M steps only the critic's last layer trains, as before. All ten windows stay at level 0 during that time. From then on they move by the old rule, a level back (4 s) when 4 of the last 20 games are kills. Only games that **began** after the release count.

**The kill arm's reward.** When the first stage clears after its boss was up, and no step gained 10,000 points in the 12 s before, the stage bonus of 1 isn't paid.

- Everything else stays: the distance beyond the boss, the pay for scoring steps, and the penalties for a lost ship and for game over. So outlasting is still worth more than losing.
- It applies to the first boss only. The marker hasn't been tested on others.
- **Another game would need its own number,** read off one recorded win, and it can't work where a boss gives no points.

**The pull arm.** So far the pull applied to steps in stage 1 with the stage moving and no boss. Here it applies to every step in play in stage 1. Each pulled step is pulled as hard as before (0.5, fading to 0 between 0.5M and 1.5M steps). In stage 2 there is none, since the starting agents have never been there.

### What stays as in the stopped run

| Setting | Value |
|---|---|
| Starting agents | `C-seed1` and `LR-seed1`, checked by their SHA-256 |
| Training seeds | 1 with `C-seed1`, 2 with `LR-seed1`, as in pairs 1 and 2 |
| Reward | `out+scored`: +1 per 1,000 new frames of scroll, +1 per stage, -0.5 at game over, -0.1 per lost ship, +0.01 per scoring step (at most 100 in one stop), all times 10 |
| Network and PPO | The same, 16 environments, 8 of them always starting late |
| Learning rate | The 10M-step schedule, so it falls from 1.25e-4 to 1.0e-4 by 2M steps. **The run stops at 2,000,896 steps,** and its schedule doesn't know |
| Late starts | The same start points from the same ten recorded wins |

The first 2M steps of the stopped `starts` runs are therefore the comparison "practice as it was": 0 kills in 486 and in 431 practice games at 1.5 to 2M. It is a comparison with earlier runs, on code that has changed since (the time split). That code is tested to leave the training the same bit for bit, so far on the processor only.

### Steps

```mermaid
flowchart TD
  M["time split merged, this branch on top of it"] --> C["code, smoke, code review"]
  C --> A["Mac: score the new reward"]
  A -->|"a line fails"| K["later+kill waits for the user"]
  A --> B["Mac: the measure's own test (Amendment 1)"]
  K --> B
  B -->|"it is blind"| X
  B --> S["TheaterPC: shake-down"]
  S -->|"a check fails"| X["stop, report"]
  S --> T["six runs of 2M steps, two at a time"]
  T --> P["40 full games per run"]
  P --> F["Mac: kills from the fixed places (Amendment 1)"]
  F --> R["grades and pattern"]
```

- **Order of the runs:** `later` and `later+kill` from `C-seed1`, then `later+pull` from both agents, then `later` and `later+kill` from `LR-seed1`. If `later+kill` waits, the rest run in the same order.
- **Shake-down,** 300,000 steps with every mark moved forward in proportion: `later+kill` and `later+pull` together, with a kill and a resume on the card. It covers all three changes, and the learner's checks run on CUDA first.

### What is measured beside the verdict

- **Practice games** per 0.5M steps: kills, outlasted, lost, and the bombs used. Also each window's level.
- **Against forgetting:** the unchanged starting agent plays 100 games in the windows each run had at 1.5 to 2M steps.
- **Full games:** 40 per run at 2M, seeds 1000 to 1039: ships lost before the boss, ships at the boss, kills, outlasted, distance. Too few for a verdict. In the stopped run this skill also fell.
- **The aim at the boss,** as measured on the stopped run: share of shots fired from under it.
- **Signs of a cheated reward:** clears paid without a kill (must be 0 in `later+kill`), 10,000-point gains without a boss, the longest game.
- **Where the time goes:** each iteration's split on the processor and the card, from `gthrl`'s always-on log, with its share in `status.json`. The evaluation runs in processes of its own and is timed apart. The log's overhead is taken from its own measurements on this card and quoted.

### When it stops

- **Before training:** a starting agent's hash differs, a start point doesn't load, the measure can't fail, or the shake-down fails a check or projects more than 216 minutes for the six runs, twice the estimate.
- **Any time:** a loss that isn't finite, a fourth death of one trainer, under 4 GB of disk, or twice the budget.
- **Poor play stops nothing.** No arm is changed midway.

### Assumptions

| Assumption | Here |
|---|---|
| [[salimans2018learning#A1]] the game can be set to any state of the demonstration | **Met:** all start points loaded and played on both machines |
| [[salimans2018learning#A2]] a deterministic game, with the score as reward | **Broken on purpose:** sticky actions, and a reward for progress |
| [[salimans2018learning#A3]] a successful demonstration from start to end | **Partly:** complete for stage 1, the only part used |
| [[salimans2018learning#A5]] settings tuned per game, and a large network | **Broken:** untuned, with our usual network |
| [[schmitt2018kickstarting#A1]] a teacher that can be asked in every state the student visits | **Met,** but at the boss the teacher is weak: from level 10 back it hardly ever kills |
| [[schmitt2018kickstarting#A2]] actor-critic learning, with the same actions for both | **Met** |
| [[schmitt2018kickstarting#A3]] the DMLab-30 tasks, [[schmitt2018kickstarting#A4]] IMPALA at billions of frames, [[schmitt2018kickstarting#A6]] a student of many tasks, [[schmitt2018kickstarting#A7]] a teacher of many tasks | **Broken:** one game, PPO, 2M steps. So the pull's length is a guess |
| [[uchendu2023jump#A6]] simulated tasks with sparse rewards | **Partly:** simulated, but with rewards on most steps |

### Code and checks

The code is copied from `2026-12-21-boss-survival`'s `src/`, with the commit named, and changed in four places: the windows' release, the reward's kill condition, where the pull applies, and a run that ends before its schedule does. New are the games from fixed places, the grades and A6. No change to `lib/` or the harness.

In `src/checks/`, beside the copied ones:

- `check_release`: no window moves before the release. A game that began before it never counts. A resume before, at and after the release gives the same levels.
- `check_kill_pay`: on made-up fights, a kill pays the bonus and an outlasted boss doesn't, on both sides of the 12 s, for the first stage only. Training and scorer agree step by step.
- `check_pull`: which steps are pulled in each arm. None in stage 2, or out of play. With the pull at 0 the update is the same bit for bit in both arms.
- `check_arms`: each arm differs from `later` in its one setting only.
- `check_schedule`: a run that stops at 2M has the learning rates and marks of a 10M run up to there.
- `check_grades`: every grade and every pattern, on and beside each boundary.

**Smoke:** every stage on a made-up game on the CPU, with a kill and resume on each side of the release, a failed A6, a blind measure, a start point that doesn't load, a full disk and a memory limit. It needs no ROM, so CI can run it.

**Results are marked exploratory,** because the training isn't reproduced. The scoring is.

### What this can't show

- **Chance:** one training run per arm and agent. Requiring both agents helps, but two lucky or unlucky runs are possible.
- **Longer training:** in the stopped run outlasting kept growing after 2M steps.
- **One player's wins, one boss, one game.**

## Budget

**515 minutes since Amendment 1: 415 for the run and 100 for reproducing the scoring. TheaterPC is busy for about 2 h 35 min with the margin.** The table below is the first approval's, 425 minutes; Amendment 1 lists what it changes.

| Item | Minutes | Basis |
|---|---|---|
| **Mac, processor only** | | |
| Smokes and trials while building | 45 | Guess |
| Scoring the new reward on stored games | 85 | Measured: stage A took 85 min |
| 200 practice games for A6 | 15 | Guess |
| **TheaterPC** | | |
| Shake-down | 10 | Measured: 9.4 min |
| The measure's own test: 900 games from fixed places, 8 at a time | 10 | Guess |
| Training: 3 times two runs of 2M steps | 108 | Measured speeds of the stopped run, two runs at once: about 1,340 steps/s to 0.5M, 800 to 1.5M, 950 after. 36 min per two runs |
| 240 full games | 10 | Guess: most play beside the training |
| 1,800 games from fixed places, 600 in the runs' windows | 20 | Guess |
| Margin, about 14% | 22 | |
| **The run's share** | **325** | |
| **Reproduction of the scoring,** in a fresh clone | **100** | As above: 85 and 15 |

- **The wider pull** costs nothing extra in this estimate: the starting agent's pass already runs on every step while the pull is on. I haven't measured it with the wider pull.
- **GPU:** TheaterPC's RTX 3080 for the shake-down and the training. The Mac's isn't used. Nothing is rented.
- **Downloads: none.**
- **If no arm but one is "not settled",** the second seed would add 36 minutes. It isn't in this budget.

---
id: 2026-12-21-reward-offline-scoring
title: reward-offline-scoring - which candidate rewards rank stored Gunbird games wrongly, where the bonuses peak, and whether power, bombs and lives predict progress
claims: []
assumptions: [burda2019exploration#A2, gan2020noisy#A1, gan2020noisy#A2, gan2020noisy#A3, ng1999policy#A2]
status: approved
gpu: no
budget_wall_min: 560
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-21
---

# reward-offline-scoring - which candidate rewards rank stored Gunbird games wrongly, where the bonuses peak, and whether power, bombs and lives predict progress

No agent is trained. Stored games are replayed, every candidate reward is computed on them, and we look at
whether the games with more reward are the games that got farther.

**This experiment can only reject a candidate, never approve one.** A reward that ranks stored games well can
still be hacked once an agent optimises it [[pan2022effects#C8]]. "Not rejected" means "allowed into a training
run that also logs one-credit progress", and nothing more.

It answers three open questions of `kb/questions/game-general-reward.md`:

- **A. Ranking:** does a candidate's return rank games as one-credit progress does?
- **B. Bonuses:** do a novelty bonus and a sound bonus peak on new stage parts, or on bombs, explosions and music?
- **C. Resources:** do power, bombs and lives predict the progress still to come, and do they cause it?

**For the user to choose at approval** (the plan is written for the recommended options):

| # | Choice | Recommended | Alternatives |
|---|---|---|---|
| 1 | Sound bonus | **Include it.** It needs a small harness change first: the Rust core can capture audio, but Python can't reach it | Leave it out: no harness work, and the sound part of question B stays open |
| 2 | Bar for a wrong ranking | **Rejected when clearly below 75%** of pairs in the right order | 80% rejects more, 67% less. "What was already seen" below matters here |
| 3 | Boss term | **Start without it** if the boss-health check hasn't reported, and add it later as a new approval | Wait for that check |
| 4 | Agent games | **The Mac's copies only:** one full training run, plus one game each of the 2x2's 12 runs | Also use the gamma run's 18 trained agents, if TheaterPC still has their checkpoints (not checked): a copy step there, and about 3 more hours per full run for 100 games each, at the measured 10 minutes per 100 |

## Hypothesis

- **The current reward fails between players.** It pays +1 for every step that scores, so an agent that shoots at the
  boss until it dies may collect more than Zoey does in a game that beats the boss.
- **Outcome rewards rank whole games well by construction,** since they contain progress. The question for them is
  only what the added terms and the discount spoil.
- **No outcome reward sees the boss fight without a boss term.** Zoey beats the boss after about 87 to 120 s, or 1,290
  to 1,780 agent steps. At gamma 0.995 a reward 1,290 steps away counts 0.16%.
- **Both bonuses peak on the wrong things:** bombs and explosions for novelty, music for sound. Sound prediction fell
  short in games dominated by music or noise [[gan2020noisy#C2]].
- **Lives predict and cause progress. Power and bombs predict it, but for our agents cause little.** At the boss, full
  power gave the second ship points, not clearly more time (+22 ± 15 steps).

**No paper's claim is under test.** The nearest ones are about trained agents ([[pan2022effects#C8]],
[[gan2020noisy#C2]]), and nothing is trained here, so a verdict on them would test an easier neighbour.

## Premises

- P1: Proxies positively correlated with the true reward were still hacked, so a good ranking can't clear a reward [[pan2022effects#C8]]
- P2: With more training, a Riverraid proxy's true reward fell after an initial period of positive correlation [[pan2022effects#C2]] (prior: Riverraid is a shooter like ours, but the study used its own proxies)
- P3: Predicting sound events falls short in games dominated by background music or noise [[gan2020noisy#C2]], and predicting sound also did worse where sounds are periodic or hard to tie to frames, as in Space Invaders and Beam Rider [[dean2020hear#C2]] (prior: Gunbird plays music throughout)
- P4: A random-network bonus falls on inputs like those its predictor was trained on [[burda2019exploration#C1]] (prior: shown on MNIST digits, assumed for our frames)
- P5: A potential-based bonus leaves the optimal policy unchanged, and other forms don't guarantee it [[ng1999policy#C1]], [[ng1999policy#C2]] (prior: so question C asks only whether a potential would have anything to say)
- P6: One-credit progress is the judge, never score (prior: the user's standing choice)
- P7: Picking up a power-up gets no reward of its own, and RAM is read by the reward and the measurements only, never by a policy (prior: the user's standing choices)
- P8: Every agent game ends with all ships lost, so without a discount a life penalty adds the same amount to every game and can't change a ranking (prior: arithmetic, and true of the 310 stored games used here)
- P9: The first reward, of which the life penalty was 94.5%, taught delay, and the current reward tripled the score without more distance (prior: our first-loop and 2x2 runs, exploratory)
- P10: Recordings replay exactly on the FBNeo build that made them (prior: checked on all 26 Marion recordings on 2026-12-17)
- P11: Stage 2 is the same map in every recorded Marion game, and none of the agent games used here reaches it (prior: the 2026-12-17 session report, and the stored totals)
- P12: Stored games come from policies trained on other rewards, so they hold none of the tricks a candidate would teach (prior: common sense, and the main reason a pass means little)

## Success criteria

No claim is tested, so there are no verdict lines. The rules below are fixed now, and `results.md` records what
they give. Intervals are 95%, from 2,000 bootstrap draws over games. They cover the luck of the games, not of training.

### Progress, the yardstick

`distance`: for each ship of a credit, the `ScrollClock` value when it was lost, averaged over the ships. It is the measure
of the earlier runs. `reach`: the clock when the credit ended. Two games within 10 frames of each other are a tie and form
no pair.

**Which one judges** (changed on 2026-12-21 after a trial, "Plan changes"): `reach` for the two whole-credit metrics,
`agree_agent` and `agree_cross`, and `distance` for `disc_agent`. The other choice is reported beside each.

### A. The ranking rule

Agreement is the share of pairs that a reward puts in the same order as progress. A tied reward counts half.
0.5 is a coin flip.

| Metric, per candidate | Pairs | Return |
|---|---|---|
| `agree_agent` | Two agent or random-play games | Whole credit, no discount |
| `agree_cross` | An agent game and a complete Marion credit | Whole credit, no discount |
| `disc_agent` | Two agent or random-play games at the same place (clock 400, 1,000 or 1,600) with the same ships left | From there on, discounted at 0.995 a step, against the progress still to come |
| `agree_boss` | A game that beats the first boss and one that doesn't, both with 3 ships as it enters | From the boss's entrance on, discounted at 0.995 |
| `boss_gap` | The same games | Mean return of the winners minus the losers', in standard deviations of the `disc_agent` returns |
| `loss_share` | Agent games | Life-lost and game-over terms as a share of the reward's total size |

First match:

| Outcome | When |
|---|---|
| **Rejected: wrong order** | The interval of `agree_agent`, `agree_cross` or `disc_agent` lies wholly below 0.75 |
| **Rejected: teaches delay** | `loss_share` is above 0.5, so losing outweighs everything else |
| **Blind at the boss** | `agree_boss`'s interval lies wholly below 0.75, or `boss_gap` is below 0.1. Not usable alone at our wall |
| **No pairs** | `agree_agent`, `agree_cross` or `disc_agent` has too few pairs to judge: fewer than 100, or one game is in more than a quarter of them. Such a metric can't reject either |
| **Not rejected** | Otherwise. If an interval contains 0.75, the results say "unclear" beside it |

**Can the test fail anything?** Two rewards are known to be bad: the first loop's, which taught delay, and the raw score. If
the rule rejects neither, the results open with "the test is too weak", and every "not rejected" is reported as no
information.

### B. The bonus rule

`rnd_new_over_bomb` and `snd_new_over_bomb`: the chance that a step in a new stage part gets a larger bonus than a step
with a bomb going off (0.5 is a coin flip).

| Outcome | When |
|---|---|
| **Rejected: farms bombs** | The interval lies wholly below 0.5 |
| **Not rejected** | The interval lies wholly above 0.5 |
| **Unclear** | Otherwise |

### C. The resource rule

Per resource (`power`, `bombs`, `lives`):

- `<r>_predicts`: how much of the variance in progress still to come is explained on held-out Marion credits by adding
  the resource to a model that has position and the other two. Rows at places no fitted credit reached are left out
  (changed on 2026-12-21 after a trial, "Plan changes"), and the value with every row is reported beside it.
- `<r>_effect_s1`, `<r>_effect_s2`: the change in progress, in frames, when only that resource is set high instead of low
  in a savestate, in stage 1 and in stage 2.

| Outcome | When | What follows |
|---|---|---|
| **Goes on to a potential** | `<r>_predicts` and at least one effect have intervals wholly above 0, and neither effect's is wholly below 0 | Worth proposing a frozen potential. That reopens the choice in P7, so it is the user's call |
| **Marker only** | It predicts, but no effect is shown | Good players hold more of it. Leave it to the critic |
| **Nothing shown** | Otherwise | Leave it to the critic |

### Tolerances

For a rerun on the same Mac. The replays are exact. Only the fitted networks may differ, by rounding.

- tolerance agree_agent: 0.01
- tolerance agree_cross: 0.01
- tolerance disc_agent: 0.01
- tolerance agree_boss: 0.01
- tolerance boss_gap: 0.05
- tolerance loss_share: 0.01
- tolerance rnd_new_over_bomb: 0.05
- tolerance snd_new_over_bomb: 0.05
- tolerance power_predicts: 0.01
- tolerance bombs_predicts: 0.01
- tolerance lives_predicts: 0.01
- tolerance power_effect_s1: 15
- tolerance bombs_effect_s1: 15
- tolerance lives_effect_s1: 15
- tolerance power_effect_s2: 15
- tolerance bombs_effect_s2: 15
- tolerance lives_effect_s2: 15

### What was already seen

While planning, I worked out whole-game agreement from the 25M run's stored totals (310 games, the older
`StageClock`): current reward 0.77, first reward 0.77, raw score 0.77, frames survived 0.76. Among the 100 games at 25M alone
they are 0.59 to 0.62. So:

- `agree_agent` alone will probably reject none of these four at a bar of 0.75. The test's strength rests on the other
  metrics, which nobody has computed.
- Part of the 0.77 only says that later snapshots are better at everything. Agreement within one snapshot is
  reported too.

### Plan changes

**2026-12-21, approved by Zoey after a trial had shown numbers** ("yes, use reach for the whole-game ranking"; the task
file's "User decision (fd5e1e7)"):

- **What changed:** `agree_agent` and `agree_cross` compare the return with `reach`. They used `distance`. The outcome "no
  pairs" is new.
- **What had been seen:** a trial on 17 agent games, 3 of random play and 4 of Zoey's credits, with every metric. There
  `agree_agent` of the outcome rewards was 0.41 by `distance`, and 0.51 over the gamma run's 7,480 totals. The approved rule
  would have rejected them all.
- **Why:** an undiscounted outcome reward sees how far a credit got, not when each ship was lost, and nearly all agent games
  end at the first boss. Their returns then differ by the rounding of the clock.
- **What it costs:** by `reach` the outcome rewards pass the whole-credit metrics nearly by construction, so for them only
  `disc_agent`, `loss_share` and the boss metrics can fail. And `agree_agent` rests on few games: 300 of the 310 stored
  agent games end within 14 frames of the first boss's clock (2,320), 6 end earlier and 4 later. Those give about 3,000
  untied pairs, nearly all with one of the 10, and 8 of the 10 are from the 1.5M snapshot. Of 100 stored random-play
  games of an earlier run, 11 end before the boss.
- **The limits of "no pairs"** (100 pairs, a quarter) are the experimenter's, set after the trial and before the full run.

**2026-12-21, chosen by the experimenter after the trial, and approved by Zoey that evening on a condition** ("Yeah if its
just noise we can remove it"; the task file's "User decision (M2)"):

- **What changed:** `<r>_predicts` leaves out the held-out rows at stage places that no fitted credit reached. The two
  further tests of question C, outside the rule, do the same. An earlier version of this section failed to say so.
- **Why:** the model has no position for those rows and takes them for an average place.
- **What had been seen:** in the trial 22 of 240 rows went, and power moved from -0.67 to -0.75. The rows are the last ones of
  the credits that got farthest, so leaving them out may not be neutral.
- **The condition:** the results give the metric both ways, and the model's typical and mean error on the rows left out beside
  the kept ones. Noise would have a mean error near 0. If rule C's outcome differs between the two, or the mean error on the
  rows left out is clearly not 0 over at least 5 credits, `results.md` says so at the top and the choice goes back to Zoey.

**Other changes to the code after the trial's first run,** none of them to a weight, a bar or a tolerance:

- The frames an agent's recording holds before its first observation no longer count as a step.
- The timer set along with full power is not part of the read-back, since it runs down by itself.
- Recordings are replayed on a newer harness, which captures sound.
- After the code review: a savestate arm in which more than 10% of the games, and at least two, lost the changed value within a
  step is reported as failed, and its resource as "not scored". The limit is the experimenter's. Before, such an arm stopped the run.

## Method

### The games

Measured counts, from the files on the Mac:

| Games | Number | State |
|---|---|---|
| The 25M run (`lstm-kick` seed 3): imitation 30, evaluations at 2M to 9M 80, finals at 10M and 25M 200 | 310 | Totals and snapshots stored, not the inputs. Played again from the snapshots |
| Recorded games of the 2x2: the 12 runs at 10M, 4 early ones and one of imitation alone | 17 | Recordings, in the supervisor's `tmp/`. To be moved to `~/code/research/runs/` before the run |
| Random play, seeds 5000 to 5099 | 100 | Played again |
| Zoey's Marion recordings | 26 | 15 complete credits, 13 of which beat the first boss. The keyboard game 87032 counts if it proves complete. Restarts, one quit game and three with no play are left out of the rankings |
| Zoey's earlier Gunbird recordings, all characters | 21 files | A second held-out set for question C |

The gamma run's 7,480 games exist here only as totals (`games.csv`), which is enough for the whole-credit return of
rewards without a scoring-step term. Those are reported as a check over 18 more training runs, outside the rule.

**No agent game in these sets beats the boss** (in all our training, two early games did). All winners in `agree_cross` and `agree_boss` are Zoey's, so a difference there can also be one of
playing style. Her two complete credits that lose to the boss are listed one by one for that reason.

### Steps

```mermaid
flowchart TD
  S["snapshots of the 25M run"] --> G["play again, recorded"]
  G --> R["one set of recordings: agent, random, Zoey"]
  Z["stored recordings"] --> R
  R --> T["replay: RAM each step, frames, sound"]
  T --> A["A: candidate returns, rankings, worst pairs"]
  T --> B["B: novelty and sound bonus"]
  B --> A
  T --> C1["C: held-out prediction"]
  S --> C2["C: set one resource in a savestate, play on"]
  C1 --> O["results.json, results.md"]
  C2 --> O
  A --> O
```

- **Playing again** uses the 25M run's own code (research `0d8a456`, harness `67031fe`), as its README asks. Recording a
  game reloads its state, which can change how it goes, so these are new games of the same policies. As a check, 10
  games are first played unrecorded and must match the stored ones exactly.
- **Replaying** uses one harness commit for all recordings and the FBNeo build that made them. A desync stops the run.
- **Rewards** are computed per agent step of 4 frames, as in training, from RAM: score, lives, stage, scroll position,
  boss byte.
- **Workers:** 3 processes. Frames are streamed, not stored, except a sample for part B (under 1 GB). The run doesn't start with less
  than 5.5 GB free, and stops at 3 GB free or 16 GB of memory in use.

### The candidates

The outcome terms: **+1 per 1,000 new frames of scroll, +1 per stage cleared, -0.5 at game over.** These weights and the
penalty sizes are my choice, not taken from a paper.

| Name | Reward | Why |
|---|---|---|
| `current` | +1 for a step that scores, -1 for a lost ship, +1 for a stage | The control |
| `first` | Stage +1, lost ship -1, points x 0.00001 | Known bad |
| `score` | Points | Known bad |
| `alive` | +1 a step | What mere survival gives |
| `out-0`, `out-0.1`, `out-0.25`, `out-0.5`, `out-1` | Outcome terms, and that penalty for a lost ship | The size of a "small" penalty |
| `out+sign-0.01`, `out+sign-0.05` | `out-0.1`, and that much for a step that scores | Score as sign only, against none |
| `out+boss` | `out-0.1`, and +1 spread over the boss's health, paid once per new lowest value | A slot, below |
| `out+rnd`, `out+sound` | `out-0.1`, and the bonus, scaled to a quarter of `out-0.1`'s total size over the agent games | Does a bonus spoil the ranking? |

**The boss slot.** The scorer takes a function from RAM to the boss's share of health left. If the boss-health check has
merged an address before this run's code is reviewed, `out+boss` is scored under the same rule. If not, it is reported as "not
scored". Its check uses made-up health curves that heal, so the slot is tested either way.

**Worst pairs.** Per candidate, the 10 pairs with the largest return gap in the wrong order: the games, their progress,
and each term's share of the gap. No game image is committed.

**Also reported, outside the rule:** everything with `reach` alone and with `distance` alone (the rule as first approved), at gamma 0.999, within one snapshot, and for
pairs of Marion credits.

### B. The bonuses

Both are fitted on the CPU to stored games, as a stand-in for what an agent would have met by then.

- **Novelty (RND):** a fixed random network and a trained copy, one 84x84 grey frame, inputs whitened. The copy trains once
  through 20 random games, the 80 games at 2M to 9M and 20 at 10M, in that order. A step's bonus is its error before the copy
  trains on it.
- **Sound:** each step's 67 ms of audio becomes a mel spectrum. K-means (32 classes) on 10,000 clips from random and early
  play gives the sound events. A network predicts the next event from frame and action, and its error is the bonus. The paper's
  sound features aren't given in our notes, so the mel spectrum is a substitute.
- **Where they peak:** Zoey's Marion credits, scored with both networks frozen after the agent games:

| Kind of step | Definition |
|---|---|
| New stage part | Stage 2 or 3 in play, outside the other kinds. The networks have never seen it |
| Bomb | The 2 s after a bomb is used, in stage 1 |
| Explosion | The top 5% of scoring steps by points, in stage 1 |
| Music change | The 5 s after a boss enters or a stage starts |
| Plain | The rest of stage 1 |

The rule compares the first two. The others, and each kind's share of the total bonus against its share of the time, are
reported. Three seeds for the networks. The metric is their mean.

**This favours the bonuses:** the frozen networks have seen stage 1 thousands of times and stage 2 never. A bonus that still
prefers bombs is clearly unsuitable. One that prefers stage 2 has passed an easy test.

### C. The resources

**Prediction.** One row per 100 frames of clock: position in 100-frame bins, lives, power (0 to 3), bombs, and the `reach` still to
come. A ridge regression is fitted on all Marion credits but one and tested on that one, in turn. Two further tests: fitted
on Marion and tested on the earlier recordings, and fitted on the agent's even seeds and tested on its odd ones.
Fifteen credits are few, so expect wide intervals.

**Setting a resource.** Prediction can't separate "power helps" from "good players keep their power". So, as in the 2x2's
power-up report, a game is stopped, one RAM value is changed in a savestate, and the same agent plays on:

| | Stage 1 | Stage 2 |
|---|---|---|
| Start | Clock 600 of the agent's own game, before the hard stretch at 1,200 to 1,599 | The start of stage 2 in Zoey's 13 winning credits, 8 random seeds each |
| Agent | The 4M snapshot, which still loses ships before the boss | The 25M snapshot, which has never seen stage 2 |
| Pairs | 100 | 104 |

- **Arms:** power 0 and 3, bombs 0 and 3, lives 1 and 3, and an unchanged control through the same savestate. Seven arms at two
  starts make 14 sets.
- **Measure:** how far the credit gets. The power and bomb arms play with one ship, so that spare ships don't hide the effect.
- **Why not at the boss:** no agent beats it, so progress can't change there. Power was already tested there.
- **What it can show:** I guess a standard error of 25 to 35 frames, so effects above about 70. It is the value to these agents,
  not to a better player.
- In stage 2, intervals are drawn over the 13 starts, not over the 104 games.

### Harness work needed

One small change in `game-transformer-harness`, as a separate task: expose the Rust core's existing audio capture
(`set_audio_capture`, `take_audio`) on the Python `Core`, with a test on the test core. The run needs its merged commit. Without
it, `out+sound` and `snd_new_over_bomb` are reported as "not scored", and the rest goes ahead. Nothing is vendored.

### Assumptions

| Assumption | Here |
|---|---|
| [[burda2019exploration#A2]] the novelty that matters changes what the predictor can predict | **Tested** by part B |
| [[gan2020noisy#A1]] the game's own sound, in time with the frames | **Met** once the harness change is in |
| [[gan2020noisy#A2]] the predictor sees frames and actions | **Met** |
| [[gan2020noisy#A3]] sounds go with game events | **In doubt:** music plays throughout. Part B measures it |
| [[ng1999policy#A2]] only the reward changes, not the discount | **Met** for a potential, but it protects the discounted optimum. `disc_agent` shows how far that is from progress |

### Correctness checks

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_rewards`: every candidate on hand-worked step tables. `current` equals `gthrl.rewards.ScoreRiseReward`.
- `check_agreement` (Hypothesis): against a brute-force count. Scaling a reward up changes nothing, reversing it gives one minus the
  agreement, ties count half.
- `check_discount` (Hypothesis): returns from a place equal the direct sum.
- `check_boss_slot` (Hypothesis): on health curves that heal, the slot pays at most 1 in total and never twice for one level.
- `check_rule`: every outcome, on and beside each boundary.
- `check_predict`: finds a resource effect planted in made-up data, and none in shuffled data. No credit is in both fit and test.
- `check_bonus`: both networks give a frame seen often less than a new one. A resumed fit equals an unbroken one.
- `check_analysis`: every ranking metric on hand-made games where `reach` and `distance` disagree, the savestate effects, and failed
  arms on both sides of the limit.
- `check_replay`: a bomb on one step is in that step's sound, frame and buttons, and each network gets the right step's.
- `check_stages`: a limit that trips on a stage that has just ended still stops the run with its own message.

In the full run, since they need the ROM: the 10 exact games above, replays without desync, and a read-back of every
changed RAM value (only that value differs, and it lasts the next step).

**Smoke:** made-up step tables, frames and sound on the CPU, through every stage, with a kill and resume, a desync, too
little disk and a missing sound binding. No emulator or ROM, so CI can run it.

## Budget

The whole run is on the Mac's CPU, with 3 workers. **No GPU:** the policies play on the CPU, and the two fitted networks are small.

| Step | Minutes | Basis |
|---|---|---|
| Two harness builds, the venv, checks | 25 | About 10 a build, from `lib/gthrl/check.sh` |
| Playing 310 agent games again | 31 | Measured: about 10 per 100 games with 3 workers |
| 100 random games | 5 | Guess |
| Replaying all games for RAM, frames and sound | 20 | Guess |
| 14 savestate sets | 100 | At the measured rate 140 for full games. Most of these are shorter: a guess |
| Fitting the bonus networks, 3 seeds | 30 | Guess |
| Rankings, intervals, results | 10 | Guess |
| Margin, about 15% | 34 | |
| **One full run** | **255** | |
| Smokes and trial runs while building | 45 | Guess |
| **The run's share** | **300** | |
| **The reproduction's share** | **260** | A full run in a fresh clone |

- **Downloads: none.** Python packages and crates come from the Mac's caches, installed offline, and the harness is cloned from
  the local checkout. A package missing from the cache stops the run. The reproduction uses the same caches.
- **Disk:** about 2 GB of builds and under 1 GB of data per checkout (a guess from the 2x2's folders). 6.6 GB was free on 2026-12-21,
  so the first run's `runs/` is removed before the reproduction.
- **The ROM and the FBNeo build** are read where they are on the Mac and never copied into the repo.

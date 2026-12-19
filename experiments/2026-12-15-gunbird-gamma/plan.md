---
id: 2026-12-15-gunbird-gamma
title: gunbird-gamma - how far back PPO passes credit (gamma, GAE lambda, rollout length) and the critic's value clipping, on stack-kick, 20M steps
claims: [andrychowicz2021matters#C15, andrychowicz2021matters#C16, andrychowicz2021matters#C18, andrychowicz2021matters#C21]
assumptions: [andrychowicz2021matters#A1, andrychowicz2021matters#A2, andrychowicz2021matters#A3, andrychowicz2021matters#A4, andrychowicz2021matters#A5, andrychowicz2021matters#A6, andrychowicz2021matters#A7, andrychowicz2021matters#A8, andrychowicz2021matters#A9, andrychowicz2021matters#A11, schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6, schmitt2018kickstarting#A1, schmitt2018kickstarting#A2]
status: approved
gpu: yes
budget_wall_min: 4860
budget_downloads_mb: 1000
ci_smoke: true
ci_smoke_args: --device cpu --ram-cap-gb 1.2
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-18
---

# gunbird-gamma - how far back PPO passes credit, and the critic's value clipping

Does the agent learn to look further ahead if PPO passes credit further back? Three settings decide how far a reward
reaches back to the step that earned it, and one decides how fast the critic may follow:

- **Gamma** (0.995 now): how much later rewards count at all.
- **GAE lambda** (0.95 now): how much of a later surprise is handed back directly, instead of through the critic.
- **Rollout length** (128 steps, 8.6 s of play, now): GAE stops at the rollout's end and takes the critic's guess there,
  so nothing later than that is handed back directly, whatever lambda is.
- **Value clipping** (on now): the critic's prediction may move by at most 0.1 per update in PPO's value loss.

The 25M run's replays (`2026-12-12-gunbird-2x2/powerups/README.md`, "the power-up report") found that the agent
leaves power-ups at the boss, that a quarter to a half of what power is worth comes more than 10 s later, that the
run's settings hand back 0.7% of a reward 5 s later and none from 10 s, and that the critic reacts to power slowly and
too little. This plan tests whether passing credit further back, or letting the critic move faster, makes the agent
get farther and do better at the boss.

**Stage 1, approved 2026-12-18: six arms, all `stack-kick`, seeds 1 to 3, 20M steps a run: 18 runs, about 63 hours of
TheaterPC expected, up to 73 in the slow case, budget 81.** The plan was proposed with 6 seeds an arm (36 runs, 122
hours). After stage 1 the user decides whether to add seeds 4 to 6, `lstm-kick` or both, from "The interim read" below;
each is a new approval with its own budget. Where the text below speaks of 6 seeds or 36 runs it means the whole design.

| Arm | Gamma | Lambda | Rollout | Value clipping | Credit handed back from 5 s later / 10 s later |
|---|---|---|---|---|---|
| `C`, the control | 0.995 | 0.95 | 128 | on | 0.7% / 0 |
| `L` | 0.995 | **0.99** | 128 | on | 14% / 0 |
| `R` | 0.995 | 0.95 | **512** | on | 1.3% / 0.02% |
| `LR` | 0.995 | **0.99** | **512** | on | 28% / 7.7% |
| `GLR` | **0.999** | **0.99** | **512** | on | 38% / 14% |
| `V` | 0.995 | 0.95 | 128 | **off** | as `C` |

The shares are the power-up report's, averaged over a step's place in the rollout.

**Settled by the user before this plan:** tune gamma and lambda; distance counts more than score; TheaterPC first,
RunPod only if the runs need more than a few days there; new Marion recordings replace the old demo set; no reward for
power-ups; assess every hyperparameter and name those worth trying; consider runs past 10M; the 30M continuation
(ZOE-162) is dropped and the PC goes to this.

**Chosen by the user on 2026-12-18:** `stack-kick`, 20M steps, all six arms, 3 seeds first (choices 1 to 4), and the
imitation set listed under "The imitation set" (choice 8). The other recommendations stand. The table is as proposed.

**For the user to choose** (the plan is written for the recommended options; hours are TheaterPC's, two runs at a time,
expected; the slow case adds about 16%):

| # | Choice | Recommended | Alternatives |
|---|---|---|---|
| 1 | Network | **`stack-kick` only,** `lstm-kick` in the second stage (choice 7). The case and what it loses: "Which network" below | (b) Add `lstm-kick` at 128 steps, arms `C`, `L` and `V`, 6 seeds: 18 more runs, no change to the LSTM's training, about 65 more hours (about 187 in all, 8 days). (c) `lstm-kick` with the 512-step arms too: needs the LSTM trained through 512 steps, untested, about 17% slower a run by our guess; not recommended before (b) |
| 2 | Length | **20M steps**, the learning rate falling to 0 at 20M. Distance judged at 10M, the boss fight at 20M | 10M steps, distance only: about 65 hours. At 10M few first ships reach the boss, so the boss measures say little |
| 3 | Arms | **All 6** | Without `V`: 30 runs, about 103 hours |
| 4 | Seeds | **6 per arm** | 4: about 83 hours, and only effects of about 2.5 seed spreads are found. 8: about 162 hours |
| 5 | Where | **TheaterPC only** | Also RunPod: about half the days, after the one-pod trial of ZOE-171 and its own approval of a spending limit |
| 6 | Reproduction | **None**, results marked exploratory | A second run of everything: 122 to 142 more hours |
| 7 | Second stage, `lstm-kick` | **Decide after the results**: the winner against `C` on `lstm-kick`, 6 seeds each, about 45 hours at 128 steps, about 52 at 512 | Approve now |
| 8 | Imitation set | **Wait for about 40 minutes of usable Marion play; at least 30** | Start with what there is (26 minutes before the new warm-up rule) |
| 9 | When a winner on one measure may be behind on the other | **By no more than the margin** (rule below). A version that won one measure by luck and is truly 1 spread worse on the other still wins 74% of the time at the pooled spread, 85% to 94% at `stack-kick`'s own | Must be ahead on the other too: that slip-through falls to 21% to 31%, but a real gain on one measure alone is found 47% of the time instead of 81% |

## Hypothesis

- **Lambda and rollout length together:** we expect `LR` to get farther than `C` and to do better at the boss, by
  fetching power-ups after a lost ship. Lambda 0.99 at 128 steps (`L`) or 512 steps at lambda 0.95 (`R`) alone hand back
  little of a reward 10 s later, so each alone should do less than both. A large study of on-policy RL found lambda's tuning to bring
  modest gains in continuous control [[andrychowicz2021matters#C15]], and shorter experience fragments and earlier
  bootstrapping to cost performance [[andrychowicz2021matters#C18]]: the first predicts little from lambda, the second
  a gain from 512 steps.
- **Gamma:** 0.999 on top of `LR` (`GLR`) may help further, since a lost ship costs the rest of the game. Gamma was among
  the most important settings in continuous control [[andrychowicz2021matters#C21]]. The risk: the critic's targets
  grow about 2.7 times, and value clipping then slows it more.
- **Value clipping:** without it (`V`) the critic may follow the returns faster. Value-loss clipping hurt PPO at every
  threshold tried in continuous control [[andrychowicz2021matters#C16]].

All four claims come from robots with state vectors, so this asks whether they carry over to an arcade shooter learned
from pictures.

## Premises

- P1: Gamma below 1 biases the policy gradient however good the critic is, while lambda below 1 does so only when the critic is inaccurate [[schulman2016generalized#C2]]
- P2: Gamma below 1 amounts to dropping an action's effects more than about 1/(1 - gamma) steps later [[schulman2016generalized#C6]] (prior: in this game a lost ship's cost does not fade that fast)
- P3: On a simulated 3D biped the best settings were gamma 0.99 to 0.995 and lambda 0.96 to 0.99 [[schulman2016generalized#C8]] (prior: TRPO on robots, so only a hint that lambda 0.99 is not too high)
- P4: Fixing gamma at 0.9999 for every game was unstable in a value-based Atari agent [[badia2020agent57#C12]], so we stop at 0.999
- P5: The agent leaves power-ups at the boss, the gain from power comes over 10 s and more, the run's settings hand back almost none of it directly, and the critic reacts to power slowly and too little (prior: our power-up report on one 25M run, measured, not trained)
- P6: The learning rate changes results strongly [[andrychowicz2021matters#C25]], and annealing it to 0 helps a little [[andrychowicz2021matters#C27]], [[engstrom2020implementation#C2]]
- P7: PPO's clip threshold matters little between 0.1 and 0.3 [[andrychowicz2021matters#C3]] (prior: 0.1 is the usual Atari value and ours since the first pilot)
- P8: Several passes over the data matter [[andrychowicz2021matters#C17]]; the minibatch's size hardly does, the iteration's size does [[andrychowicz2021matters#C19]]
- P9: Advantage normalisation and the gradient clip's threshold matter little [[andrychowicz2021matters#C13]], and no policy regulariser helps much [[andrychowicz2021matters#C28]]
- P10: The pull toward the teacher must fade fast [[schmitt2018kickstarting#C6]], [[schmitt2018kickstarting#C7]] (prior: ours is gone at 2.5M, which the 2x2 used)
- P11: An LSTM trained through 100 steps did much worse than through 40 [[vezhnevets2017feudal#C5]], and hidden states cached over a 512-step rollout may go stale [[pleines2025memorygym#C12]]; hence no LSTM in this stage
- P12: With 3 runs, bootstrap intervals are too narrow [[agarwal2021deep#C6]], and two groups of 5 seeds of one setting can differ significantly [[henderson2018matters#C6]]
- P13: Fixed seeds do not make GPU training runs repeat [[agarwal2021deep#C15]] (prior: shown for JAX, assumed for our PyTorch runs)
- P14: Seeds of one 2x2 cell differ in distance with a pooled standard deviation of 68 frames, 42 for `stack-kick` alone (prior: 12 runs of the 2x2, so itself uncertain)
- P15: Two `stack-kick` runs at once train at about 1,916 steps/s together on TheaterPC, and each holds about 2.4 GB of GPU memory (prior: measured on bare trainers at 128 steps per rollout on the speed branches, without the evaluator and not yet at 512)
- P16: Distance on `ScrollClock` equals the 2x2's in stage 1 when the boss comes on time, and is lower when a bomb or a lost ship delays it (prior: measured in the distance fix on replayed games)
- P17: By 20M a good run's distance nears the boss's 2,324, so distance alone can't tell runs apart there (prior: the 25M run reached 2,297 at 20M and 2,311 at 25M)

## Success criteria

### The measures, fixed now

Each run's checkpoints at **10M and 20M** play the same **100 final games** (environment seeds 1000 to 1099). Per run and
checkpoint:

| Measure | What | Use |
|---|---|---|
| `distance_mean` | Mean over a game's ships of how far each got, on `gthrl.distance.ScrollClock`, asked for by name with Gunbird's `SCROLLS` entry, never the 2x2's `StageClock` | **Decides at 10M** |
| `boss_points` | Points a game makes from the first boss's entrance until the game ends or the stage is cleared | **Decides at 20M** |
| `ships_at_boss` | Ships left as the first boss enters: the mean, and the games with 1, 2 and 3 | Reported, with its own reading below |
| `first_ship_at_boss` | Games whose first ship reaches the boss | Reported |
| `boss_steps_later` | Agent steps a second or third ship lasts at the boss, from control to its loss | Reported |
| `clears` | Games that clear stage 1 | Reported; any clear is named in the results |
| `p_after_loss` | Of the power-ups a lost ship drops, the share the next ship takes, anywhere, by where the loss happened (before the boss, most of them in the hard stretch at 1,200 to 1,599, or at it); and of the second ships at the boss, the share that takes one | Reported: the cause the arms aim at |
| `power_at_boss` | Each ship's shot level as the boss enters, and the share of boss steps at level 0 | Reported |
| `bomb_delay` | Agent steps from a new ship's control to its first bomb | Reported |
| `score_mean` | Points a game | Reported |

Shot level, items and bombs come from the harness's Gunbird RAM readouts, for measuring only; the policy sees frames
alone. A distance is not comparable with the 2x2's when a boss came late (P16); the results count such games.

**Why two deciding measures.** Distance still has room at 10M (the 2x2's `stack-kick` averaged 2,046, the boss stands at
2,324), but not at 20M (P17). What the arms aim at, power-ups after a lost ship, shows at the boss, and there only once
ships reach it: at 10M the 2x2's `stack-kick` first ship got there in 7, 30 and 4 of 100 games.

### The rule

**1. Does an arm beat the control?** For each of the 5 arms against `C`, 6 runs against 6, on each deciding measure: the
difference of the means, and the one-sided exact permutation p over all 924 ways to split the 12 runs.

- It **passes** a measure when it is ahead by at least the margin (50 frames of distance; 2,000 boss points) and p is
  0.025 or less.
- It **wins** when it passes at least one deciding measure and, on the other, isn't behind the control by more than
  that measure's margin (its mean difference is -50 frames or more; -2,000 points or more).

| Outcome | What follows |
|---|---|
| **One or more arms win** | The winner with the larger standardised lead (lead over the control's seed spread, on the measure it passed) becomes `stack-kick`'s setting for further training, and goes to the second stage on `lstm-kick` if approved |
| **None wins** | `stack-kick` keeps `C`'s settings, with the learning rate's new schedule. The readings in step 2 are reported as reasons for more seeds, not to switch |

**2. What each setting does on its own** (reported beside the rule, and used for the claims). With all 36 runs and a
spread pooled over the 6 arms (30 degrees of freedom), 95% t intervals of:

- lambda's effect at 512 steps, where the rollout doesn't cut it off: `LR` against `R` (6 against 6). This one is the
  claim's (C15), since at 128 steps lambda 0.99 hands back nothing from 10 s later and could look useless for that reason
  alone;
- lambda's effect over both lengths: `L` and `LR` against `C` and `R` (12 runs against 12), and at 128 steps alone, `L`
  against `C`;
- the rollout's effect: `R` and `LR` against `C` and `L` (12 against 12);
- gamma's effect: `GLR` against `LR` (6 against 6);
- value clipping's effect: `V` against `C` (6 against 6).

Each on distance at 10M (the claims') and on boss points at 20M (reported). The lambda-by-rollout interaction is
reported too.

**The seeds pair the arms.** The five arms at gamma 0.995 of a seed start from the same phase 1 network. The tests above
treat the runs as unpaired, which stays valid and is conservative if the pairing makes a seed's arms alike. Step 2 also
reports a paired analysis (seed as a block) beside the unpaired one, and the within-seed correlation as a result. The
seed spreads used here (P14) come from the 2x2, whose phase 1s weren't shared.

**What 6 seeds can and can't show,** by simulation with normally distributed seeds (an effect in units of the seed
spread; the throwaway script is reproduced by `check_rule`):

| | |
|---|---|
| A false winner when no arm helps, on one measure, counted over the 5 arms | 9% |
| A false winner on either measure (measures correlated 0.5), over the 5 arms | 15% |
| A true effect of 1 seed spread wins | 35% |
| 1.5 seed spreads | 65% |
| 2 seed spreads | 88% |
| 2.5 seed spreads | 97% |

- **In frames of distance:** with the pooled spread of 68 (P14), 6 seeds find gains of about 135 frames 88% of the time,
  and 100 frames 65%. With `stack-kick`'s own spread of 42 those are 85 and 63 frames.
- **What it would take to find 50 frames** 80% of the time, one arm against the control: about 30 seeds an arm with
  the spread of 68, 12 with 42. That is 180 or 72 runs for six arms, so this plan doesn't aim at gains that small.
- **The effects in step 2** use twice the runs: lambda's and the rollout's 95% intervals are about ±57 frames wide with
  the spread of 68, ±35 with 42.
- **Boss points** have no seed spread yet: the 2x2 replayed the boss fight for one run. The 2x2's score varied by about
  2,500 between `stack-kick` seeds, so the margin of 2,000 is less than one spread; what 6 seeds can find there is known
  only after the runs, and the results give it.
- **Ships at the boss** varied by 0.16 between `stack-kick` seeds (0.20 pooled), so 6 seeds find about 0.3 ships.
- **A false winner isn't guaranteed harmless.** The rule lets a winner be behind on the other measure by up to its
  margin, and 6 seeds can't show a small loss. By simulation (measures correlated 0.5), an arm that truly gains
  nothing on one measure and loses 1 spread on the other wins 1.5% of the time; but **once it has passed the first
  measure by luck, it slips through 74% of the time** with margins of 0.75 spreads (the distance margin against the
  pooled spread of 68), and **85% to 94%** with `stack-kick`'s own spreads, where the margins are 1.19 spreads of
  distance (50 of 42) and 0.8 of boss points (2,000 of about 2,500): 85% when the lucky pass is on distance, 94% when it
  is at the boss. If "worse" needed p of 0.025 it would be 91% at 0.75 spreads; if the winner had to be ahead on both,
  21% at 0.75 spreads and 22% to 31% at `stack-kick`'s. Requiring it to be ahead on both would find a true 2-spread gain on one measure only
  47% of the time instead of 81%. Recommended: the margin, as above (choice 9). The results always report the
  winner's other measure with its interval, and the second stage on `lstm-kick` tests the winner again.
- "None wins" doesn't mean the arms are equal.

### The interim read (stage 1, 3 seeds an arm)

Made once, when all 18 runs have their games at 20M. The rule above doesn't change; this says what it gives at 3 seeds.

- **The rule can't name a winner at 3 seeds.** 3 runs against 3 split in only 20 ways, so the smallest p there is is
  0.05, above the 0.025 the rule asks for. However large an effect is, the rule reads "none wins". That says nothing
  about the arms, and the results must not present it as a finding.
- **So the interim read asks whether an arm separates,** which is a reason to look further, not a win. An arm separates on
  a deciding measure when all 3 of its runs are above all 3 of the control's (p = 0.05), its mean leads by at least the
  margin, and on the other measure it isn't behind by more than that measure's margin. The margins are the rule's.
- **What it can show,** by simulation (normal seeds, the measures correlated 0.5, `check_rule` repeats it): with no
  effect anywhere, at least one of the 5 arms separates 23% to 26% of the time. A true gain on one measure separates
  about 25% of the time at 1 seed spread, 40% at 1.5, 56% at 2 and 77% at 3; a gain on both, about 39%, 61%, 80% and 97%.
  An arm that doesn't separate isn't shown to be equal to the control. The power figures above are for 6 seeds.
- **The effects of step 2** are reported with their intervals (12 degrees of freedom). With the spread of 68 they are
  about ±121 frames wide for 3 runs against 3 and ±86 for 6 against 6; with 42, ±75 and ±53.
- **What follows:** the results list which arms separate, every arm's lead on both measures and the seed spreads. No arm
  becomes `stack-kick`'s setting from this read. If seeds 4 to 6 are added, the rule is applied to all 6 seeds of every arm;
  if only some arms are extended because of this read, their first 3 seeds were picked for being high, and the results
  must say so.

### The claims

Metrics, on distance at 10M, with the t intervals of step 2 (`_lo` and `_hi` their ends; `_clear` the estimate's size
when the interval excludes 0, else 0; `_reach` the larger end, sign ignored). `lambda_` is lambda's effect at 512 steps
(`LR` against `R`), `rollout_` the rollout's over both lambdas, `gamma_` `GLR` against `LR`, `vclip_` `V` against `C`:

- andrychowicz2021matters#C15: supports if lambda_reach < 75; contradicts if lambda_clear >= 75; otherwise inconclusive.
- andrychowicz2021matters#C16: supports if vclip_lo > 0; contradicts if vclip_hi < 0; otherwise inconclusive.
- andrychowicz2021matters#C18: supports if rollout_lo > 0; contradicts if rollout_hi < 0; otherwise inconclusive.
- andrychowicz2021matters#C21: supports if gamma_clear >= 50; contradicts if gamma_reach < 75; otherwise inconclusive.
- tolerance lambda_reach: 80
- tolerance lambda_clear: 80
- tolerance vclip_lo: 80
- tolerance vclip_hi: 80
- tolerance rollout_lo: 60
- tolerance rollout_hi: 60
- tolerance gamma_clear: 80
- tolerance gamma_reach: 80

`vclip_lo > 0` means removing value clipping clearly helps, as C16 says clipping hurts. C18 varies the number of
environments at a fixed iteration size; here the environments stay and the iteration grows four times with the
fragments, and iteration size matters too [[andrychowicz2021matters#C19]]. So C18's outcome can't be pinned on fragment
length: its evidence line names that, whatever it reads. C15's and C21's "supports" and "contradicts" that need an
interval within ±75 frames are reachable with 6 against 6 only if the seeds vary by about 60 or less.

The results are exploratory (choice 6), so every verdict is recorded as `inconclusive`, with the criterion's outcome in
the evidence. That also suits the knowledge base: one shooter shouldn't mark a paper about robots verified. The
tolerances apply only if the user asks for a reproduction.

## Method

### Order

```mermaid
flowchart TD
  A["gthrl-speed-2 and acting-calls merged into main"] --> B["code: src/ from the 2x2's, Mac smoke, code review"]
  B --> S["shake-down on TheaterPC: CUDA checks, every arm for a short run,<br/>speed and GPU memory at 512 steps, kill and resume"]
  S -->|"a check fails, or the projection is over 73 h"| X["stop: report"]
  R["Zoey records Marion play: the set is final"] --> P
  S --> P["phase 1 for seeds 1 to 3 and both gammas: 6 networks, each must pass its check"]
  P --> F["18 runs, two at a time, seed by seed"]
  F --> E["interim read, results.json, results.md"]
```

**Preconditions of the full run, not of this plan:** the imitation set is final (below); `gthrl-speed-2` and
`gthrl-acting-calls` are merged; the shake-down passed. The code and the shake-down can go ahead on the current
recordings, which then don't count.

### Settings

Everything not named here is the 2x2's `stack-kick` (`2026-12-12-gunbird-2x2`, "the 2x2"): game, reward
(`ScoreRiseReward`, no reward for power-ups), the 4-frame IMPALA network, 16 environments in 2 groups, the pull's weight
and its end at 2.5M, phase 1's length and rate, phase 1 counted inside the run's steps, evaluations every 1M (10 games),
and the recorded game. Seeds 1 to 3 in stage 1. The code is `main` after the speed work, with its recorded settings: TF32 off,
`encoder_kernels="fused"`, acting recorded as CUDA graphs, one update at a time between the two runs (`Turns`).

**Changed for every arm, the control included:**

- **20M steps,** and the learning rate falls on a line from 2.5e-4 to 0 at 20M, the run's end. The 2x2 fell to 0 at
  25M and stopped at 10M, where its rate was still 60% of the start; the 25M run had almost no rate left in its last
  millions. Tying the line to the run's end means each checkpoint compared has the same rate in every arm (50% at 10M,
  0 at 20M), and the final one is settled [[andrychowicz2021matters#C27]].
- **The new imitation set** (below), so the control is a new control: no arm is compared with the 2x2's runs.
- **`ScrollClock`** for distance (P16).

**Changed per arm:** the table at the top.

- **512 steps a rollout** (`R`, `LR`, `GLR`): 16 environments of 512 steps, 16 minibatches. A minibatch stays 512 steps
  and an update sees as many steps as before (4 epochs, 16 minibatches per 2,048 steps), but each rollout gives 64
  updates in a row instead of 16, so the last are made on older data. The clip of 0.1 bounds that. Phase 1's 499,712
  steps are 61 rollouts of 8,192 as they are 244 of 2,048, so phase 1 is unchanged.
- **Value clipping off** (`V`): PPO's value loss is the plain squared error (`clip_vloss=False`).
- **Gamma 0.999** (`GLR`): phase 1 teaches the critic returns at 0.999, so `GLR` has its own phase 1 per seed.

**Phase 1 is shared** by the five arms at gamma 0.995 of a seed: the same network, trained once, starts them and is the
teacher they are pulled toward. Phase 1 doesn't depend on lambda, the rollout or value clipping. So the arms of a seed
differ only by their own setting from the same start, and 6 phase 1s are trained in stage 1 (3 seeds, 2 gammas), each judged by
the 2x2's check on held-out play before its runs start.

### Every hyperparameter, and why it is or isn't an arm

| Setting | Now | Call | Why |
|---|---|---|---|
| Gamma | 0.995 | **Arm `GLR`** | P2, P5: a lost ship costs the rest of the game. Only on top of `LR`: the power-up report found gamma alone changes the targets almost not at all at lambda 0.95 (+0.34 to +0.36 for power level 3 against 0) |
| GAE lambda | 0.95 | **Arms `L`, `LR`** | P5. 0.99, not 0.98: at 0.98 a reward 5 s later passes about half as much as at 0.99, and P3's best range reaches 0.99 |
| Rollout length | 128 | **Arms `R`, `LR`** | Nothing later than the rollout's end is handed back directly (P5). 512 steps is 34 s. Longer would put a whole stage in one rollout and multiply the buffer again |
| Environments | 16 | Kept | The CPU and the GPU are set up for 16 in 2 groups (P15). Fewer per rollout would mean fewer games in a batch; C18 found more environments with shorter fragments worse |
| Value clipping | on, 0.1 | **Arm `V`** | P5's slow critic: a prediction may move by 0.1 per update while returns run to about 8 (21 at gamma 0.999). C16 found clipping hurt everywhere |
| Learning rate | 2.5e-4 | Kept, **its line now ends at the run's end** | P6. A rate arm is worth it, but second: the line's end changes the rate at every checkpoint and is applied to all |
| Learning rate's line | to 0 at 25M | **To 0 at 20M** | Above |
| PPO clip | 0.1 | Kept | P7. With 64 updates per rollout in the 512-step arms, a tighter clip is the safer side. A candidate for a later stage, with the rate |
| Epochs | 4 | Kept | P8 |
| Minibatches | 4 of 512 steps | 16 of 512 at 512 steps | P8: the minibatch's size is kept, not their number |
| Entropy weight | 0.01 | Kept | P9. Our policy's entropy is logged; the power-up report found steering, not exploration, the problem |
| Value weight | 0.5 | Kept | With value clipping in `V` the critic's step is the arm; changing both would mix two things |
| Gradient clip | 0.5, shared | Kept | P9. At gamma 0.999 the critic's larger loss takes a larger share of the shared clip: logged as the gradient norm, read if `GLR` loses |
| Advantage normalisation | per minibatch | Kept | P9 |
| Kickstart weight and end | 0.5, gone at 2.5M | Kept | P10. With 20M steps the pull is 12% of the run instead of 25%; it is not lengthened, since the recordings are the human's, not a better teacher |
| Phase 1 | 0.5M steps from 2.5e-4, on the shared line (it falls 2.5% over phase 1) | Kept | Always passed for `stack-kick` in the 2x2. Over a set of about 36,000 steps it makes about 14 passes; the held-out recording picks the network to keep |
| Frameskip, frames, picture | 4, 4 stacked, 160x112 grey, sticky 0.25 | Kept | The recordings are exported at these; changing them changes the game the demos show |
| Reward | `ScoreRiseReward` | Kept | The user's decision: no reward for power-ups |
| Adam epsilon | 1e-5 | Kept | No sign of a problem |

**Worth trying later, in this order:** the learning rate (half and double, at the winner's settings), the clip (0.2),
the entropy weight (0.003 and 0.03), and the critic's returns scaled to unit spread if `GLR` loses with a weak critic.

### The imitation set

- **Marion only, recorded from the agent's reset** (`gth-play gunbird --record-from-reset --rewind-seconds 0`), so every
  recording opens on the agent's stage. The old demo set (other characters, other first stages, phone play) is left
  out, and so is the old Marion play.
- **Warm-up rule (the user's, 2026-12-17), made exact here:** a session starts after a break of an hour or more. Each
  attempt's opening is stage 1 from the reset to the first boss: the ships lost before it and the time to reach it.
  - *Baseline:* the medians of those two over the kept openings of all earlier sessions. The first session (the M30
    session of 2026-12-16 morning) is judged against the medians of all sessions' openings pooled.
  - *Warmed up:* an attempt that reaches the boss with no more ships lost than the baseline's and within the baseline's
    time plus 10 s. An attempt that doesn't reach the boss isn't warmed up.
  - *Kept:* every attempt from the session's first warmed-up one on, failures included. Only the leading attempts are
    dropped, and only by their opening, so nothing later is chosen by its outcome.
  - Also dropped: the runs the user calls inattentive, named before the set is frozen.
  - *Who:* the supervisor applies it by script from the recordings' replays before export; the user confirms the list.
    The kept and dropped recordings, with each opening's numbers, are listed by id in results.md.
  - The rule is fixed now, before the rest of the play is recorded.
- **Two recordings are held out,** the last two exported: one picks which phase 1 update to keep, the other judges it,
  as in the 2x2.
- **Size: about 40 minutes of usable play wanted, at least 30** (about 27,000 steps, the held-out pair apart). If the final
  set has 20 to 30 minutes, the user decides whether to run or record more; under 20, it waits. The length of phase 1
  isn't changed for a smaller set: the held-out pick guards against overfitting it.
- **What changes if more is recorded later:** nothing, once the runs start. The set is frozen with its hashes in
  `results.json` before phase 1, and a later recording waits for another experiment.

**The set, fixed 2026-12-18** (16 recordings, about 55 minutes, listed by the number in their file names; each was replayed
with no desync):

| Session | Kept, in order | Left out |
|---|---|---|
| 2026-12-16 morning | 88658, 89507, 90068, 90491 | 87032 (keyboard), 88401 and 88460 (empty) |
| 2026-12-16 evening | 20499, 31818 | 31134 and 31371 (inattentive, the user's), 20366 (empty) |
| 2026-12-17 morning | 88184, 89547, 90168, 90595, 91209 | 87791 (before the warm-up) |
| 2026-12-17 evening | 90956, 93936, 97374, 1745, 5263 | 89893 and 90321 (before the warm-up), 4803 (a 24 s restart) |

- The held-out pair is the last two: 1745 picks the phase 1 update, 5263 judges it.
- The boss enters 38.7 s after the reset in every attempt that reaches it, and all of those lost no ship before it. So the
  warm-up rule came down to "reaches the first boss without losing a ship".
- 4803 comes after the session's first warmed-up attempt, so the rule keeps it; the user approved leaving it out.

### Which network

**Recommended: `stack-kick` in this stage, `lstm-kick` in the second.** What the 2x2 showed:

| | `stack-kick` | `lstm-kick` |
|---|---|---|
| Distance by seed (10M) | 2,042, 2,089, 2,006: spread 42 | 2,040, 2,013, 2,234: spread 121 |
| Ships left at the boss by seed | 2.03, 2.23, 1.92 | 2.01, 2.00, **2.62** |
| First ships at the boss, of 100 games by seed | 7, 30, 4 | 1, 12, **64** |
| Phase 1 | passed every time at 0.5M | 2 of 3 failed; passed with a longer, gentler 1.5M |
| Speed alone, one run (latest code, the acting-calls head, as P15; steps/s) | 1,280 | 1,190 (7% slower); two at once not measured |
| PC hours for a 20M run, two at a time | about 2.9 | about 3.1 (guess from the 7%) |

- **For `lstm-kick`:** its seed 3 is the best run of the 2x2, still rising at 9M (2,252 in the last 10-game evaluation),
  and at 25M its first ship reached the boss in 97 of 100 games. Without that seed `lstm-kick` is like `stack-kick`
  (2,026 against 2,046). If the LSTM sometimes finds a better way through, that is worth knowing, and on Montezuma's
  Revenge recurrent policies gained more from gamma 0.999 than plain ones [[burda2019exploration#C16]].
- **Against it in this stage:** one seed out of three can't say how often that happens. A spread of 121 means 6 seeds
  find only gains of about 240 frames, near the boss's limit, against about 85 for `stack-kick` (2 spreads). And the
  512-step arms would train the LSTM through 512 steps in one environment per minibatch, against 128 steps in 4 now: an
  LSTM got much worse with a longer window (P11), and our guess is 17% slower a run. Untested either way.
- **What this choice loses:** whether the arms act differently on the LSTM, and the chance that `lstm-kick` gains where
  `stack-kick` doesn't. The second stage tests the winner on `lstm-kick`; if no arm wins, the user may still want
  `lstm-kick`'s own `C`, `L` and `V`.
- **Alternative (b), choice 1:** add `lstm-kick` with the three arms that keep 128 steps (`C`, `L`, `V`), 6 seeds, its
  own 1.5M phase 1 per seed. No change to the LSTM's training. About 65 more hours, 187 in all.

### Running on TheaterPC

- **Two runs at a time** (P15), in pairs of the same seed, in the order `C`+`V`, `L`+`R`, `LR`+`GLR`, then the next
  seed. So each arm meets the machine's drift alike, and pairs at 128 and at 512 steps share a GPU in only one pair.
  The shake-down's `count_runs` checks that 2 is right at 512 steps; a third run at once is used only if it gains over
  3%, which the GPU's 90% busy time makes unlikely.
- **GPU memory:** at 512 steps the rollout's frames on the GPU grow from 147 MB to 588 MB a run: about 2.9 GB a run held,
  about 7.1 GB for two with the desktop (6.2 GB measured at 128 steps), under the 8.5 GB stop and the 9 GB limit. The shake-down measures it.
- **The launcher** (`docs/pc-launcher.md`) runs the scheduler as one resumable job. Runs checkpoint every 100 updates and
  resume after a reboot.

### The shake-down (on TheaterPC, before the recordings are final)

On the current Marion recordings, which don't count:

1. `lib/gthrl/check.sh --cuda` and the experiment's CUDA checks.
2. Every arm for 300,000 steps, in the planned pairs, **with the evaluator running** as in the full run (a 10-game
   evaluation, and a 100-game final set during one pair): speed, GPU memory, RAM and the turns' wait. P15's speed was
   measured on bare trainers.
3. A run killed and resumed, at 512 steps.
4. `count_runs` for the mix of arms.

**Stop and report** if a check fails, the GPU memory of a pair passes 8.5 GB, or the projection for the whole run
(stage 1's 18 runs with the evaluator, phase 1 and results) passes **73 hours**, the slow case below. That leaves 10% of the
81-hour budget for restarts, a failed phase 1 or a trainer's death. Otherwise the full run starts once the recordings
are final, without asking again.

### When it stops

As in the 2x2: a failed phase 1 check, a loss or weight that isn't finite, or a fourth death of one run's trainer stops
that run and reports. Poor play stops nothing. No arm is dropped, added or retuned midway. The rule isn't applied until
all 18 runs of stage 1 have their games at 20M, and then only as the interim read.

### If RunPod is chosen (choice 5)

The runs move as pairs to rented machines through `tools/pods` (`docs/pods.md`), after the one-pod trial of ZOE-171
with its own spending limit. The pod setup, keys, costs and checks are in the first version of this plan (2026-12-15,
in this branch's history) and would come back as a plan change for approval. The Linux emulator's game must first be
shown equal to the Windows one.

### Second stage: `lstm-kick`, a separate yes or no

The winner against `C` on `lstm-kick`, 6 seeds each, 12 runs, about 45 hours (`lstm-kick` pairs are unmeasured; a longer phase 1). If the winner has 512-step rollouts, the
LSTM is trained through 512 steps in one minibatch per environment, against 128 now (P11). That needs its own choice: either
accept it, or cut a rollout into 128-step windows that start from the stored state, a change to `lib/gthrl` of its own.
Recommended: decide after the results.

### Assumptions

| Assumption | Here |
|---|---|
| [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]] MuJoCo tasks, state vectors, small networks with continuous actions | **Broken on purpose:** one arcade shooter, pictures, a CNN, 36 distinct discrete actions. Whether the claims carry over is the question |
| [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]] on-policy data, the PPO loss, parallel environments stepped together | **Met,** with 2,048 or 8,192 steps per iteration from 16 environments |
| [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]] 1M to 2M steps scored over all of training, the best of many random settings, the rest at a base setting | **Broken:** 20M steps scored at two checkpoints, and a small set of arms with everything else fixed |
| [[andrychowicz2021matters#A11]] trained from scratch | **Broken:** kickstarted from recorded play |
| [[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] PPO's conditions | **Met,** as in the 2x2; `V` drops one of the implementation's details, value clipping, on purpose |
| [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]] a trained teacher that can be queried anywhere; actor-critic with shared actions | **Partly** (the teacher is phase 1's network, trained on human play) and **met** |

### Code and checks

`src/` adapts the 2x2's, which stays frozen: the six arms, the shared phase 1, the pairs and their order, the new
measures, the rule and the report. No change to `lib/` is needed for this stage: `PPOConfig` already takes the rollout,
the minibatches, lambda, gamma and value clipping, and `ScrollClock` and the harness's power readouts are merged. The
evaluation's boss measures read RAM through the harness's readouts in `src/`.

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_arms`: the 18 runs differ only in seed and their arm's settings, and everything else equals the 2x2's
  `stack-kick` apart from the changes above.
- `check_gae`: advantages and returns against a sum worked out term by term, at 128 and 512 steps, both lambdas and
  both gammas.
- `check_schedule`: the learning rate is 2.5e-4 at step 0, half at 10M and 0 at 20M, on the one line phase 1 and PPO
  share (phase 1 follows it too, as in the 2x2, so it falls by 2.5% over phase 1's 0.5M steps).
- `check_vclip`: with value clipping off, the value loss equals the plain squared error.
- `check_phase1_shared`: the five arms at gamma 0.995 of a seed start from the same network, bit for bit, and
  `GLR`'s critic learned returns at 0.999.
- `check_measures`: boss points, ships at the boss, the boss steps, power and the power-ups taken, on short made-up
  games with known answers, and on two of the power-up report's stored games against its numbers.
- `check_clock`: the evaluation uses `ScrollClock`, never `StageClock`.
- `check_rule`: every outcome on and beside each boundary, the permutation p by counting all 924 splits (20 at
  3 seeds), the interim read, and the simulated figures above.
- `check_set`: the imitation set's recordings, their hashes, the warm-up list and the held-out pair are those
  recorded in `results.json`.
- Kept from the 2x2: reward, actions, restart, spawned processes, the phase 1 check's ability to fail, and two runs at
  once giving the same weights as each alone.

No loss or gradient is new (value clipping off is a flag `gthrl` tests), so no finite-difference check applies.

**Smoke:** on the CPU with the test core and a made-up recording, all 6 arms run tiny versions of every stage, one and
two at once, with a killed trainer, a resume, a memory-guard trip and a non-finite weight. It takes about 3 minutes on the Mac, over the minute docs/experiments.md asks
for, because each of its dozen stops starts every process again. **On TheaterPC:** the shake-down above.

## Budget

**Wall clock: 4,860 minutes (81 hours)** for stage 1, time passing on TheaterPC, which holds its GPU throughout:

| Item | Expected | Slow case |
|---|---|---|
| Mac smoke | 0.5 | 0.5 |
| Shake-down on TheaterPC | 3 | 3 |
| Phase 1: 6 networks of up to 15 minutes, with their checks and blind controls | 1.5 | 1.5 |
| Training: 9 runs at 128 steps, two at a time at 1,916 steps/s together (P15) | 26 | 26 |
| Training: 9 runs at 512 steps | 26, the same speed | 30, 15% slower |
| The evaluator during training and the 36 sets of 100 final games, on the same CPU | +10%, 5 | +20%, 11 |
| Results | 1 | 1 |
| **Total** | **63** | **73** |
| Margin for restarts, a failed phase 1, a trainer's death: 10% of the slow case | | 8 |
| **Budget** | | **81** |

- **Basis.** Rescaled from the proposal's 36 runs (122, 142 and 157 hours) by the run count; the shake-down, the smoke and
  the results keep their fixed cost. Measured: the 1,916 steps/s, the mean of two 60-second tests of two bare
  `stack-kick` trainers at 128 steps on TheaterPC. Not measured: the 512-step speed, the evaluator's share and phase 1's
  time with the new set.
- **The speed is the bare trainers'.** At the 2x2's old speed the evaluator cost nothing measurable (503 steps/s bare
  against about 514 in its real runs), but the rollout now waits on the games for most of its time, so the evaluator's
  games may cost more. The shake-down measures it and the 512-step arms, and a projection past 73 hours stops before
  the run.
- Per run: about 2.9 hours of training at two at a time, about 3.4 to 3.9 with its share of the rest.
- Seeds 4 to 6 would add about 58 to 69 hours, not approved here.
- **Reproduction: none planned,** so its share is 0. It would take as long again and be a new sample, not a repeat
  (P13). The seeds already repeat each arm.

**Downloads: 1,000 MB at most.** The pinned packages for a new venv on TheaterPC, nearly all in its uv cache already,
and none on the Mac, whose cache holds them. No data is downloaded: the recordings are made here.

**GPU:** TheaterPC's 3080 for stage 1, about 3 days. The Mac's GPU isn't used.

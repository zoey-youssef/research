# reward-offline-scoring - which candidate rewards rank stored Gunbird games wrongly, where the bonuses peak, and whether power, bombs and lives predict progress: results

**The rule catches `first`, known to be bad. It does not reject `score` (not rejected), which is known to be bad too. That `first` would fail on `loss_share` was known before the run: its life penalty was 94.5% of it (plan.md, P9). So its rejection says nothing about the ranking metrics, and nothing here shows that they can catch a bad reward. A reward the rule doesn't reject is allowed into a training run that also logs one-credit progress, and nothing more.**

Experiment `2026-12-21-reward-offline-scoring`, run on 2026-12-21 at research `8985d9b5783e` (code id `inputs.src` `05c943ad9301`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading (written after the run)

Written by hand after the full run and its review. The rest of this page is generated, and the plan's rules use nothing
from here. Figures that aren't in the tables below come from `analysis/reading.py`, which reads the run's stored arrays.

### What "not rejected" doesn't mean

- **It is close to no information.** `score`, known to be bad, passes. So does `alive`, which pays only for surviving, with an
  `agree_boss` of 1.000. The ranking metrics rejected nothing: both rejections come from `loss_share`.
- **The boss metrics and `disc_agent` mostly reward losing fewer ships.** A reward of only -1 per lost ship gets 0.997 on
  `disc_agent` and 0.89 on `agree_boss`. `first`, known to be bad, gets 0.993 and 0.90. So their rise with the penalty, from
  `out-0` to `out-1`, doesn't show that a larger penalty is better.
- **No reward is shown to see the win.** A win comes 1,361 to 1,862 steps after the boss enters, where the discount leaves at most
  0.1% of it. Of the gap between winners and losers under `out-0.1`, 57% is lost ships, 41% the losers' game over, and
  2% the stage and the scroll that follow the win. The plan's expectation that no outcome reward sees the fight
  without a boss term is not refuted.
- **Paying for scoring steps doesn't separate winners from losers at the boss.** Under `out+sign-0.01` both earn 0.083 to 0.084 from
  it, more than the whole gap between them (0.033).
- **All 13 winners are Zoey's games,** and 191 of the 194 losers are agents or random play. So `agree_boss` also compares
  players. Against her own three losses `out-0.1` gets 0.67, `out-0.5` 0.64, `out+sign-0.01` 0.69, `out+sound` 0.59 and
  `out+rnd` 0.51. That is 39 pairs, too few to conclude from, but well below the table's 0.90 to 0.97.
- **Stored games can't show a reward being gamed.** They come from other rewards, so waiting or point farming can't appear.

### What the outcomes depend on

- **`reach` or `distance`:** by the rule as first approved, all five plain outcome rewards are "rejected: wrong order"
  (`agree_agent` 0.557). By `reach`, chosen after the trial, three pass, `out-0` is blind at the boss and `out-1` teaches
  delay. The other candidates come out the same either way. Only 17 of the 427 agent and random games end more than
  14 frames from the boss's clock, and nearly all of `agree_agent`'s 7,100 pairs involve one of them.
- **Which games were drawn:** `boss_gap` has no interval in the rule. Drawing the games again puts `out-0` at 0.086 to 0.111, below the
  limit of 0.1 in 63% of draws, and `out+sign-0.05` at 0.015 to 0.199, below it in 40%. **Both are undecided.** `out-0.1` and
  `out+sign-0.01` never fall below. A rerun on the same games should give the same `out-0`: the replays are exact.
- **The discount:** "blind at the boss" holds at 0.995. At 0.999 every scored candidate passes the boss metrics, `first`
  included, so that table is no argument for 0.999.

### The sound bonus

Its 0.71 doesn't show that it finds new stage parts. It can't tell a bomb from plain play (0.50), so "new over bomb" says no
more than "new over plain" (0.72). The networks never saw stage 2, which the plan calls an easy test. New steps score 0.74 over bombs with no
boss up and 0.59 with one, which would fit new background music, but nothing here separates music from events. It
doesn't peak on bombs. What it does peak on is untested.

### The resources

**"Nothing shown" is about the prediction, not the effects.** Five of the six savestate effects have intervals without 0. Lives
miss the prediction by 0.005 at the lower end, with 16 credits. The table's effects compare a high value with a low one. Against the
games in which only the ships were set to one:

| Set | Stage 1 (frames) | Stage 2 (frames) |
|---|---|---|
| Power 3 | -135 (-236 to -39) | 53 (-12 to 117) |
| Power 0 | -316 (-419 to -215) | 14 (-96 to 111) |
| Bombs 3 | -219 (-321 to -122) | 397 (229 to 576) |
| Bombs 0 | 0 (-27 to 30) | -208 (-325 to -98) |

- **Power in stage 1:** the +181 is power 3 against power 0. Both do worse than the power the agent had, mostly 2 in ten games of
  the same snapshot. So it is not shown that more power helps.
- **Bombs in stage 1:** the agent nearly always has none left by then, so setting 0 changes nothing in 97 of 100 games. The -219 is
  what happens when this early agent, on one ship, is handed three bombs it rarely holds. The cause is unknown. It doesn't show that
  bombs are bad, or what a better player would do with them.
- **Bombs in stage 2:** the effect holds up in both directions.
- **Lives in stage 1:** with three ships 98 of 100 games get to the boss or nearly, where they stop. So 520 is a lower bound. That
  three ships get farther than one is also nearly true by definition.

### The recordings, and what a rerun reads

The run reads stored recordings from live folders, and `inputs` in `results.json` doesn't cover them. `recordings.csv` lists the
63 it used, each with a hash. Two recordings have since arrived in the folder of Zoey's earlier games
(`gunbird-20261222T012103Z-13390-0003` and `gunbird-20261222T012323Z-13390-0005`). **A rerun that includes them should differ in two
places:** 475 recordings replayed instead of 473, and section C's test on the earlier recordings. No rule and no metric with a
tolerance uses those games. A new recording in the Marion folder would change A, B and C.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| agree_agent[current] | 0.9839 | share of pairs | 7100 | [0.9739, 0.9927] at 0.95 |
| agree_cross[current] | 0.9989 | share of pairs | 4269 | [0.9958, 1] at 0.95 |
| disc_agent[current] | 0.8462 | share of pairs | 108116 | [0.8237, 0.8681] at 0.95 |
| agree_boss[current] | 0.546 | share of pairs | 2522 | [0.3759, 0.699] at 0.95 |
| boss_gap[current] | 0.0478 | SD | 207 |  |
| loss_share[current] | 0.03649 | share | 327 |  |
| agree_agent[first] | 0.9656 | share of pairs | 7100 | [0.9437, 0.9843] at 0.95 |
| agree_cross[first] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[first] | 0.993 | share of pairs | 108116 | [0.9908, 0.9949] at 0.95 |
| agree_boss[first] | 0.8957 | share of pairs | 2522 | [0.7839, 0.981] at 0.95 |
| boss_gap[first] | 0.5212 | SD | 207 |  |
| loss_share[first] | 0.8609 | share | 327 |  |
| agree_agent[score] | 0.9656 | share of pairs | 7100 | [0.9437, 0.9843] at 0.95 |
| agree_cross[score] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[score] | 0.7276 | share of pairs | 108116 | [0.6952, 0.7614] at 0.95 |
| agree_boss[score] | 0.8434 | share of pairs | 2522 | [0.6983, 0.9552] at 0.95 |
| boss_gap[score] | 0.3474 | SD | 207 |  |
| loss_share[score] | 0 | share | 327 |  |
| agree_agent[alive] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[alive] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[alive] | 0.8652 | share of pairs | 108116 | [0.841, 0.8899] at 0.95 |
| agree_boss[alive] | 1 | share of pairs | 2522 | [1, 1] at 0.95 |
| boss_gap[alive] | 0.2799 | SD | 207 |  |
| loss_share[alive] | 0 | share | 327 |  |
| agree_agent[out-0] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-0] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-0] | 0.8614 | share of pairs | 108116 | [0.8369, 0.8874] at 0.95 |
| agree_boss[out-0] | 1 | share of pairs | 2522 | [1, 1] at 0.95 |
| boss_gap[out-0] | 0.09769 | SD | 207 |  |
| loss_share[out-0] | 0.1793 | share | 327 |  |
| agree_agent[out-0.1] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-0.1] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-0.1] | 0.9866 | share of pairs | 108116 | [0.9827, 0.99] at 0.95 |
| agree_boss[out-0.1] | 0.9528 | share of pairs | 2522 | [0.8953, 0.9917] at 0.95 |
| boss_gap[out-0.1] | 0.2158 | SD | 207 |  |
| loss_share[out-0.1] | 0.259 | share | 327 |  |
| agree_agent[out-0.25] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-0.25] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-0.25] | 0.9941 | share of pairs | 108116 | [0.992, 0.9959] at 0.95 |
| agree_boss[out-0.25] | 0.9235 | share of pairs | 2522 | [0.8366, 0.9861] at 0.95 |
| boss_gap[out-0.25] | 0.3423 | SD | 207 |  |
| loss_share[out-0.25] | 0.3532 | share | 327 |  |
| agree_agent[out-0.5] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-0.5] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-0.5] | 0.9964 | share of pairs | 108116 | [0.9949, 0.9978] at 0.95 |
| agree_boss[out-0.5] | 0.9104 | share of pairs | 2522 | [0.8132, 0.9834] at 0.95 |
| boss_gap[out-0.5] | 0.4424 | SD | 207 |  |
| loss_share[out-0.5] | 0.4664 | share | 327 |  |
| agree_agent[out-1] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-1] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-1] | 0.9971 | share of pairs | 108116 | [0.9958, 0.9982] at 0.95 |
| agree_boss[out-1] | 0.9013 | share of pairs | 2522 | [0.795, 0.9822] at 0.95 |
| boss_gap[out-1] | 0.4957 | SD | 207 |  |
| loss_share[out-1] | 0.6046 | share | 327 |  |
| agree_agent[out+sign-0.01] | 0.9986 | share of pairs | 7100 | [0.9971, 1] at 0.95 |
| agree_cross[out+sign-0.01] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out+sign-0.01] | 0.9289 | share of pairs | 108116 | [0.9151, 0.942] at 0.95 |
| agree_boss[out+sign-0.01] | 0.8961 | share of pairs | 2522 | [0.7854, 0.9822] at 0.95 |
| boss_gap[out+sign-0.01] | 0.1932 | SD | 207 |  |
| loss_share[out+sign-0.01] | 0.2061 | share | 327 |  |
| agree_agent[out+sign-0.05] | 0.9954 | share of pairs | 7100 | [0.9916, 0.9985] at 0.95 |
| agree_cross[out+sign-0.05] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out+sign-0.05] | 0.8675 | share of pairs | 108116 | [0.8468, 0.8883] at 0.95 |
| agree_boss[out+sign-0.05] | 0.6507 | share of pairs | 2522 | [0.4818, 0.7926] at 0.95 |
| boss_gap[out+sign-0.05] | 0.1103 | SD | 207 |  |
| loss_share[out+sign-0.05] | 0.1135 | share | 327 |  |
| agree_agent[out+rnd] | 0.9982 | share of pairs | 7100 | [0.9954, 1] at 0.95 |
| agree_cross[out+rnd] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out+rnd] | 0.8217 | share of pairs | 108116 | [0.7906, 0.8507] at 0.95 |
| agree_boss[out+rnd] | 0.9675 | share of pairs | 2522 | [0.9377, 0.9897] at 0.95 |
| boss_gap[out+rnd] | 0.2215 | SD | 207 |  |
| loss_share[out+rnd] | 0.2072 | share | 327 |  |
| agree_agent[out+sound] | 0.9997 | share of pairs | 7100 | [0.999, 1] at 0.95 |
| agree_cross[out+sound] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out+sound] | 0.9463 | share of pairs | 108116 | [0.9345, 0.9575] at 0.95 |
| agree_boss[out+sound] | 0.9603 | share of pairs | 2522 | [0.8993, 0.9964] at 0.95 |
| boss_gap[out+sound] | 0.2469 | SD | 207 |  |
| loss_share[out+sound] | 0.2072 | share | 327 |  |
| rnd_new_over_bomb | 0.3305 | chance | 12279 | [0.2795, 0.3765] at 0.95 |
| snd_new_over_bomb | 0.7071 | chance | 12279 | [0.6806, 0.7406] at 0.95 |
| power_predicts | -0.0146 | share of variance | 16 | [-0.02393, -0.008322] at 0.95 |
| bombs_predicts | -0.01056 | share of variance | 16 | [-0.03152, 0.01287] at 0.95 |
| lives_predicts | 0.1097 | share of variance | 16 | [-0.00454, 0.2018] at 0.95 |
| power_effect_s1 | 181.2 | frames | 100 | [102.7, 264.2] at 0.95 |
| power_effect_s2 | 38.46 | frames | 104 | [-108.6, 185.2] at 0.95 |
| bombs_effect_s1 | -218.5 | frames | 100 | [-319.9, -124] at 0.95 |
| bombs_effect_s2 | 604.9 | frames | 104 | [480.2, 741.3] at 0.95 |
| lives_effect_s1 | 520.3 | frames | 100 | [438.2, 596.9] at 0.95 |
| lives_effect_s2 | 1987 | frames | 104 | [1876, 2102] at 0.95 |

## A. The ranking rule

327 agent games, 100 of random play and 16 complete human credits. Shares of pairs in the right order, with 95% intervals over games; the bar is 0.75.

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `current` | **blind at the boss** | 0.984 (0.974 to 0.993) | 0.999 (0.996 to 1.000) | 0.846 (0.824 to 0.868) | 0.546 (0.376 to 0.699) | 0.05 | 0.036 |
| `first` | **rejected: teaches delay** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.993 (0.991 to 0.995) | 0.896 (0.784 to 0.981) | 0.52 | 0.861 |
| `score` | **not rejected** (unclear: disc_agent, agree_boss) | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.728 (0.695 to 0.761) | 0.843 (0.698 to 0.955) | 0.35 | 0.000 |
| `alive` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.865 (0.841 to 0.890) | 1.000 (1.000 to 1.000) | 0.28 | 0.000 |
| `out-0` | **blind at the boss** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.861 (0.837 to 0.887) | 1.000 (1.000 to 1.000) | 0.10 | 0.179 |
| `out-0.1` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.987 (0.983 to 0.990) | 0.953 (0.895 to 0.992) | 0.22 | 0.259 |
| `out-0.25` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.994 (0.992 to 0.996) | 0.923 (0.837 to 0.986) | 0.34 | 0.353 |
| `out-0.5` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.996 (0.995 to 0.998) | 0.910 (0.813 to 0.983) | 0.44 | 0.466 |
| `out-1` | **rejected: teaches delay** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.997 (0.996 to 0.998) | 0.901 (0.795 to 0.982) | 0.50 | 0.605 |
| `out+sign-0.01` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.929 (0.915 to 0.942) | 0.896 (0.785 to 0.982) | 0.19 | 0.206 |
| `out+sign-0.05` | **not rejected** (unclear: agree_boss) | 0.995 (0.992 to 0.999) | 1.000 (1.000 to 1.000) | 0.867 (0.847 to 0.888) | 0.651 (0.482 to 0.793) | 0.11 | 0.113 |
| `out+boss` | not scored | - | - | - | - | - | - |
| `out+rnd` | **not rejected** | 0.998 (0.995 to 1.000) | 1.000 (1.000 to 1.000) | 0.822 (0.791 to 0.851) | 0.967 (0.938 to 0.990) | 0.22 | 0.207 |
| `out+sound` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.946 (0.934 to 0.958) | 0.960 (0.899 to 0.996) | 0.25 | 0.207 |

Whole credits are judged by `reach`, the clock at the credit's end, and returns from a place by `distance`. **The plan first had `distance` for both. Zoey approved the change on 2026-12-21, after a trial on a few of these games had shown numbers:** by `distance`, `agree_agent` of the outcome rewards was 0.41 in the trial and 0.51 over the gamma run's totals, and the rule would have rejected them all (plan.md, "Plan changes"). The table by the first rule is below.

"No pairs" means fewer than 100 pairs, or one game in more than 25% of them. This outcome was added with that change, and its two limits are the experimenter's, set after the trial and before the full run.

Pairs: `agree_agent` 7100, at most 6% with one game; `agree_cross` 4269, at most 8% with one game; `disc_agent` 108116, at most 1% with one game; `agree_boss` 2522, at most 8% with one game.

Human credits that lose to the first boss, to be read one by one: human-gunbird-20261216T135022Z-87032-0000, human-gunbird-20261217T011642Z-20499-0000, human-gunbird-20261218T015855Z-5263-0000.

## Outside the rule

With `distance` for every metric, the rule as first approved (its "no pairs" outcome is new):

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `current` | **blind at the boss** | 0.880 (0.860 to 0.899) | 0.999 (0.995 to 1.000) | 0.846 (0.824 to 0.868) | 0.546 (0.376 to 0.699) | 0.05 | 0.036 |
| `first` | **rejected: teaches delay** | 0.882 (0.862 to 0.900) | 0.998 (0.990 to 1.000) | 0.993 (0.991 to 0.995) | 0.896 (0.784 to 0.981) | 0.52 | 0.861 |
| `score` | **not rejected** (unclear: disc_agent, agree_boss) | 0.882 (0.862 to 0.900) | 0.998 (0.990 to 1.000) | 0.728 (0.695 to 0.761) | 0.843 (0.698 to 0.955) | 0.35 | 0.000 |
| `alive` | **not rejected** | 0.885 (0.866 to 0.904) | 1.000 (1.000 to 1.000) | 0.865 (0.841 to 0.890) | 1.000 (1.000 to 1.000) | 0.28 | 0.000 |
| `out-0` | **rejected: wrong order** | 0.557 (0.517 to 0.598) | 1.000 (1.000 to 1.000) | 0.861 (0.837 to 0.887) | 1.000 (1.000 to 1.000) | 0.10 | 0.179 |
| `out-0.1` | **rejected: wrong order** | 0.557 (0.517 to 0.598) | 1.000 (1.000 to 1.000) | 0.987 (0.983 to 0.990) | 0.953 (0.895 to 0.992) | 0.22 | 0.259 |
| `out-0.25` | **rejected: wrong order** | 0.557 (0.517 to 0.598) | 1.000 (1.000 to 1.000) | 0.994 (0.992 to 0.996) | 0.923 (0.837 to 0.986) | 0.34 | 0.353 |
| `out-0.5` | **rejected: wrong order** | 0.557 (0.517 to 0.598) | 1.000 (1.000 to 1.000) | 0.996 (0.995 to 0.998) | 0.910 (0.813 to 0.983) | 0.44 | 0.466 |
| `out-1` | **rejected: wrong order** | 0.557 (0.517 to 0.598) | 1.000 (1.000 to 1.000) | 0.997 (0.996 to 0.998) | 0.901 (0.795 to 0.982) | 0.50 | 0.605 |
| `out+sign-0.01` | **not rejected** | 0.880 (0.859 to 0.900) | 1.000 (0.998 to 1.000) | 0.929 (0.915 to 0.942) | 0.896 (0.785 to 0.982) | 0.19 | 0.206 |
| `out+sign-0.05` | **not rejected** (unclear: agree_boss) | 0.880 (0.860 to 0.900) | 1.000 (0.998 to 1.000) | 0.867 (0.847 to 0.888) | 0.651 (0.482 to 0.793) | 0.11 | 0.113 |
| `out+boss` | not scored | - | - | - | - | - | - |
| `out+rnd` | **not rejected** (unclear: agree_agent) | 0.777 (0.743 to 0.809) | 1.000 (1.000 to 1.000) | 0.822 (0.791 to 0.851) | 0.967 (0.938 to 0.990) | 0.22 | 0.207 |
| `out+sound` | **not rejected** | 0.837 (0.812 to 0.860) | 1.000 (1.000 to 1.000) | 0.946 (0.934 to 0.958) | 0.960 (0.899 to 0.996) | 0.25 | 0.207 |

With `reach` for every metric:

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `current` | **blind at the boss** | 0.984 (0.974 to 0.993) | 0.999 (0.996 to 1.000) | 0.900 (0.869 to 0.932) | 0.546 (0.376 to 0.699) | 0.05 | 0.036 |
| `first` | **rejected: teaches delay** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.984 (0.972 to 0.993) | 0.896 (0.784 to 0.981) | 0.52 | 0.861 |
| `score` | **not rejected** (unclear: disc_agent, agree_boss) | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.664 (0.509 to 0.803) | 0.843 (0.698 to 0.955) | 0.35 | 0.000 |
| `alive` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) | 0.28 | 0.000 |
| `out-0` | **blind at the boss** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) | 0.10 | 0.179 |
| `out-0.1` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.999 (0.998 to 1.000) | 0.953 (0.895 to 0.992) | 0.22 | 0.259 |
| `out-0.25` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.998 (0.996 to 1.000) | 0.923 (0.837 to 0.986) | 0.34 | 0.353 |
| `out-0.5` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.996 (0.992 to 0.999) | 0.910 (0.813 to 0.983) | 0.44 | 0.466 |
| `out-1` | **rejected: teaches delay** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.992 (0.986 to 0.998) | 0.901 (0.795 to 0.982) | 0.50 | 0.605 |
| `out+sign-0.01` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.997 (0.995 to 1.000) | 0.896 (0.785 to 0.982) | 0.19 | 0.206 |
| `out+sign-0.05` | **not rejected** (unclear: agree_boss) | 0.995 (0.992 to 0.999) | 1.000 (1.000 to 1.000) | 0.984 (0.976 to 0.994) | 0.651 (0.482 to 0.793) | 0.11 | 0.113 |
| `out+boss` | not scored | - | - | - | - | - | - |
| `out+rnd` | **not rejected** | 0.998 (0.995 to 1.000) | 1.000 (1.000 to 1.000) | 0.998 (0.994 to 1.000) | 0.967 (0.938 to 0.990) | 0.22 | 0.207 |
| `out+sound` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.999 (0.998 to 1.000) | 0.960 (0.899 to 0.996) | 0.25 | 0.207 |

With a discount of 0.999:

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `current` | **not rejected** | 0.984 (0.974 to 0.993) | 0.999 (0.996 to 1.000) | 0.867 (0.845 to 0.888) | 1.000 (1.000 to 1.000) | 1.48 | 0.036 |
| `first` | **rejected: teaches delay** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.946 (0.933 to 0.957) | 0.998 (0.993 to 1.000) | 3.21 | 0.861 |
| `score` | **not rejected** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.851 (0.827 to 0.874) | 1.000 (1.000 to 1.000) | 1.56 | 0.000 |
| `alive` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.865 (0.841 to 0.890) | 1.000 (1.000 to 1.000) | 3.03 | 0.000 |
| `out-0` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.864 (0.840 to 0.889) | 1.000 (1.000 to 1.000) | 2.09 | 0.179 |
| `out-0.1` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.918 (0.901 to 0.935) | 1.000 (1.000 to 1.000) | 2.36 | 0.259 |
| `out-0.25` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.936 (0.921 to 0.949) | 1.000 (1.000 to 1.000) | 2.72 | 0.353 |
| `out-0.5` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.945 (0.932 to 0.957) | 1.000 (0.998 to 1.000) | 3.15 | 0.466 |
| `out-1` | **rejected: teaches delay** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.951 (0.939 to 0.963) | 0.999 (0.995 to 1.000) | 3.47 | 0.605 |
| `out+sign-0.01` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.895 (0.876 to 0.914) | 1.000 (1.000 to 1.000) | 2.35 | 0.206 |
| `out+sign-0.05` | **not rejected** | 0.995 (0.992 to 0.999) | 1.000 (1.000 to 1.000) | 0.873 (0.851 to 0.894) | 1.000 (1.000 to 1.000) | 1.98 | 0.113 |
| `out+boss` | not scored | - | - | - | - | - | - |
| `out+rnd` | **not rejected** | 0.998 (0.995 to 1.000) | 1.000 (1.000 to 1.000) | 0.834 (0.807 to 0.861) | 1.000 (1.000 to 1.000) | 2.72 | 0.207 |
| `out+sound` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.880 (0.858 to 0.901) | 1.000 (1.000 to 1.000) | 2.82 | 0.207 |

With the bonus networks frozen after the fit for every game, not only for those they weren't fitted to:

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `out+rnd` | **not rejected** | 0.999 (0.998 to 1.000) | 1.000 (1.000 to 1.000) | 0.904 (0.886 to 0.922) | 0.981 (0.961 to 0.996) | 0.24 | 0.207 |
| `out+sound` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.960 (0.951 to 0.969) | 0.965 (0.906 to 0.998) | 0.26 | 0.207 |

In the rule, a game the networks were fitted to gets each step's error before the network learnt it, and every other game the frozen network's. That is the experimenter's reading of the plan. The first games fitted are random play, so part of their larger bonus may come from the order of the fit. `out+rnd`: the same outcome either way (not rejected). `out+sound`: the same outcome either way (not rejected).

Whole credits, by `reach`:

| Candidate | Two agent games of one snapshot | Two human credits |
|---|---|---|
| `current` | 0.930 (0.865 to 1.000) | 0.952 (0.847 to 1.000) |
| `first` | 0.884 (0.771 to 0.987) | 0.948 (0.855 to 1.000) |
| `score` | 0.884 (0.771 to 0.987) | 0.948 (0.855 to 1.000) |
| `alive` | 1.000 (1.000 to 1.000) | 0.965 (0.887 to 1.000) |
| `out-0` | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) |
| `out-0.1` | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) |
| `out-0.25` | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) |
| `out-0.5` | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) |
| `out-1` | 1.000 (1.000 to 1.000) | 1.000 (1.000 to 1.000) |
| `out+sign-0.01` | 1.000 (1.000 to 1.000) | 0.991 (0.946 to 1.000) |
| `out+sign-0.05` | 0.972 (0.935 to 1.000) | 0.974 (0.900 to 1.000) |
| `out+rnd` | 1.000 (1.000 to 1.000) | 0.983 (0.925 to 1.000) |
| `out+sound` | 1.000 (1.000 to 1.000) | 0.974 (0.910 to 1.000) |

Over 7480 games of other training runs, from their totals:

| Candidate | By `reach` | By `distance` |
|---|---|---|
| `first` | 0.994 | 0.780 |
| `score` | 0.994 | 0.780 |
| `alive` | 1.000 | 0.750 |
| `out-0` | 1.000 | 0.510 |
| `out-0.1` | 1.000 | 0.510 |
| `out-0.25` | 1.000 | 0.510 |
| `out-0.5` | 1.000 | 0.510 |
| `out-1` | 1.000 | 0.510 |

## Worst pairs

Per candidate, the pairs with the largest gap in the wrong order: the first game got farther and was paid less. A term's share is its part of the gap.

| Candidate | Farther | Paid more | Reach | Gap | Shares of the gap |
|---|---|---|---|---|---|
| `current` | agent-1500000-1019 | random-5072 | 1724, 1680 | 20 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 17 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1027 | random-5072 | 1722, 1680 | 15 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1016 | random-5072 | 2323, 1680 | 12 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 12 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1019 | agent-1500000-1005 | 1724, 1380 | 11 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1019 | agent-1500000-1018 | 1724, 1540 | 11 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1019 | agent-1500000-1029 | 1724, 1379 | 11 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1016 | random-5006 | 2323, 1914 | 10 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `current` | agent-1500000-1016 | random-5032 | 2323, 1800 | 10 | scores_alive 1.00, lost 0.00, stage_alive 0.00 |
| `first` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.107 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.103 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1003 | random-5072 | 2323, 1680 | 0.088 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1003 | agent-2000000-1006 | 2323, 1710 | 0.084 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1021 | random-5072 | 2321, 1680 | 0.078 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1021 | agent-2000000-1006 | 2321, 1710 | 0.074 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1016 | random-5072 | 2323, 1680 | 0.071 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1003 | random-5043 | 2323, 1861 | 0.069 | stage 0.00, lost 0.00, points 1.00 |
| `first` | agent-1500000-1019 | agent-1500000-1018 | 1724, 1540 | 0.069 | stage 0.00, lost 0.00, points 1.00 |
| `first` | random-5098 | random-5072 | 1847, 1680 | 0.069 | stage 0.00, lost 0.00, points 1.00 |
| `score` | agent-1500000-1019 | random-5072 | 1724, 1680 | 1.07e+04 | points 1.00 |
| `score` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 1.03e+04 | points 1.00 |
| `score` | agent-1500000-1003 | random-5072 | 2323, 1680 | 8800 | points 1.00 |
| `score` | agent-1500000-1003 | agent-2000000-1006 | 2323, 1710 | 8400 | points 1.00 |
| `score` | agent-1500000-1021 | random-5072 | 2321, 1680 | 7800 | points 1.00 |
| `score` | agent-1500000-1021 | agent-2000000-1006 | 2321, 1710 | 7400 | points 1.00 |
| `score` | agent-1500000-1016 | random-5072 | 2323, 1680 | 7100 | points 1.00 |
| `score` | agent-1500000-1003 | random-5043 | 2323, 1861 | 6900 | points 1.00 |
| `score` | agent-1500000-1019 | agent-1500000-1018 | 1724, 1540 | 6900 | points 1.00 |
| `score` | random-5098 | random-5072 | 1847, 1680 | 6900 | points 1.00 |
| `alive` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 1 | step 1.00 |
| `out-0` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00 |
| `out-0.1` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00 |
| `out-0.25` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00 |
| `out-0.5` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00 |
| `out-1` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00 |
| `out+sign-0.01` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.154 | scroll -0.10, stage 0.00, over 0.00, lost 0.00, scores 1.10 |
| `out+sign-0.01` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.14 | scroll -0.43, stage 0.00, over 0.00, lost 0.00, scores 1.43 |
| `out+sign-0.01` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.124 | scroll 0.03, stage 0.00, over 0.00, lost 0.00, scores 0.97 |
| `out+sign-0.01` | agent-1500000-1027 | random-5072 | 1722, 1680 | 0.11 | scroll -0.36, stage 0.00, over 0.00, lost 0.00, scores 1.36 |
| `out+sign-0.01` | random-5044 | random-5043 | 1890, 1861 | 0.04 | scroll -0.50, stage 0.00, over 0.00, lost 0.00, scores 1.50 |
| `out+sign-0.01` | random-5034 | random-5051 | 1832, 1818 | 0.018 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scores 1.67 |
| `out+sign-0.01` | random-5044 | random-5098 | 1890, 1847 | 0.018 | scroll -1.78, stage 0.00, over 0.00, lost 0.00, scores 2.78 |
| `out+sign-0.01` | random-5093 | random-5051 | 1829, 1818 | 0.012 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scores 1.67 |
| `out+sign-0.01` | random-5044 | random-5039 | 1890, 1842 | 0.006 | scroll -7.33, stage 0.00, over 0.00, lost 0.00, scores 8.33 |
| `out+sign-0.01` | random-5034 | random-5032 | 1832, 1800 | 0.002 | scroll -14.00, stage 0.00, over 0.00, lost 0.00, scores 15.00 |
| `out+sign-0.05` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.94 | scroll -0.06, stage 0.00, over 0.00, lost 0.00, scores 1.06 |
| `out+sign-0.05` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.834 | scroll -0.02, stage 0.00, over 0.00, lost 0.00, scores 1.02 |
| `out+sign-0.05` | agent-1500000-1027 | random-5072 | 1722, 1680 | 0.71 | scroll -0.06, stage 0.00, over 0.00, lost 0.00, scores 1.06 |
| `out+sign-0.05` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.604 | scroll 0.01, stage 0.00, over 0.00, lost 0.00, scores 0.99 |
| `out+sign-0.05` | agent-1500000-1019 | agent-1500000-1018 | 1724, 1540 | 0.37 | scroll -0.49, stage 0.00, over 0.00, lost 0.00, scores 1.49 |
| `out+sign-0.05` | random-5044 | random-5043 | 1890, 1861 | 0.28 | scroll -0.07, stage 0.00, over 0.00, lost 0.00, scores 1.07 |
| `out+sign-0.05` | random-5044 | random-5051 | 1890, 1818 | 0.236 | scroll -0.27, stage 0.00, over 0.00, lost 0.00, scores 1.27 |
| `out+sign-0.05` | random-5044 | random-5032 | 1890, 1800 | 0.22 | scroll -0.36, stage 0.00, over 0.00, lost 0.00, scores 1.36 |
| `out+sign-0.05` | random-5044 | random-5098 | 1890, 1847 | 0.218 | scroll -0.15, stage 0.00, over 0.00, lost 0.00, scores 1.15 |
| `out+sign-0.05` | random-5044 | random-5039 | 1890, 1842 | 0.206 | scroll -0.21, stage 0.00, over 0.00, lost 0.00, scores 1.21 |
| `out+rnd` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.1961 | scroll -0.08, stage 0.00, over 0.00, lost 0.00, rnd 1.08 |
| `out+rnd` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.171 | scroll 0.02, stage 0.00, over 0.00, lost 0.00, rnd 0.98 |
| `out+rnd` | random-5032 | agent-2000000-1006 | 1800, 1710 | 0.08238 | scroll -1.07, stage 0.00, over 0.00, lost 0.00, rnd 2.07 |
| `out+rnd` | random-5093 | agent-2000000-1006 | 1829, 1710 | 0.05055 | scroll -2.22, stage 0.00, over 0.00, lost 0.00, rnd 3.22 |
| `out+rnd` | random-5034 | agent-2000000-1006 | 1832, 1710 | 0.05031 | scroll -2.31, stage 0.00, over 0.00, lost 0.00, rnd 3.31 |
| `out+rnd` | random-5039 | agent-2000000-1006 | 1842, 1710 | 0.03846 | scroll -3.22, stage 0.00, over 0.00, lost 0.00, rnd 4.22 |
| `out+rnd` | random-5051 | agent-2000000-1006 | 1818, 1710 | 0.03175 | scroll -3.28, stage 0.00, over 0.00, lost 0.00, rnd 4.28 |
| `out+rnd` | random-5093 | random-5051 | 1829, 1818 | 0.0188 | scroll -0.43, stage 0.00, over 0.00, lost 0.00, rnd 1.43 |
| `out+rnd` | random-5034 | random-5051 | 1832, 1818 | 0.01857 | scroll -0.65, stage 0.00, over 0.00, lost 0.00, rnd 1.65 |
| `out+rnd` | random-5098 | agent-2000000-1006 | 1847, 1710 | 0.01694 | scroll -8.03, stage 0.00, over 0.00, lost 0.00, rnd 9.03 |
| `out+sound` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.006739 | scroll 0.59, stage 0.00, over 0.00, lost 0.00, sound 0.41 |
| `out+sound` | random-5039 | random-5093 | 1842, 1829 | 0.001856 | scroll -6.47, stage 0.00, over 0.00, lost 0.00, sound 7.47 |

## B. The bonus rule

| Bonus | Outcome | New over bomb | New over explosion | New over music | New over plain |
|---|---|---|---|---|---|
| rnd | **rejected: farms bombs** | 0.330 (0.280 to 0.376) | 0.607 (0.537 to 0.657) | 0.806 (0.773 to 0.842) | 0.824 (0.798 to 0.843) |
| sound | **not rejected** | 0.707 (0.681 to 0.741) | 0.723 (0.684 to 0.770) | 0.648 (0.615 to 0.697) | 0.715 (0.700 to 0.742) |

Human credits, networks frozen after the agent games. An explosion is a step of 4000 points or more.

| Kind of step | Steps | Share of the time | Share of the rnd bonus | Share of the sound bonus |
|---|---|---|---|---|
| new | 12279 | 0.257 | 0.344 | 0.327 |
| bomb | 450 | 0.009 | 0.018 | 0.008 |
| explosion | 74 | 0.002 | 0.002 | 0.001 |
| music | 4144 | 0.087 | 0.078 | 0.087 |
| plain | 30783 | 0.645 | 0.558 | 0.576 |

## C. The resource rule

| Resource | Outcome | Predicts | Effect in stage 1 (frames) | Effect in stage 2 (frames) |
|---|---|---|---|---|
| power | **nothing shown** | -0.0146 (-0.0239 to -0.0083) | 181 (103 to 264) | 38 (-109 to 185) |
| bombs | **nothing shown** | -0.0106 (-0.0315 to 0.0129) | -219 (-320 to -124) | 605 (480 to 741) |
| lives | **nothing shown** | 0.1097 (-0.0045 to 0.2018) | 520 (438 to 597) | 1987 (1876 to 2102) |

**Every held-out row counts, as in the approved plan.** 7 of the 838 lie at places no other credit reached, which the model takes for average ones. After the trial the experimenter had left such rows out, and Zoey decided before the full run that they count. Both ways:

| Resource | Every row (the rule) | Without those rows | Outcome (the rule) | Outcome without those rows |
|---|---|---|---|---|
| power | -0.0146 (-0.0239 to -0.0083) | -0.0138 (-0.0236 to -0.0079) | nothing shown | nothing shown |
| bombs | -0.0106 (-0.0315 to 0.0129) | -0.0068 (-0.0245 to 0.0129) | nothing shown | nothing shown |
| lives | 0.1097 (-0.0045 to 0.2018) | 0.1171 (-0.0044 to 0.2125) | nothing shown | nothing shown |

The outcome of rule C is the same both ways.

The whole model's error, in frames, with intervals over credits:

| Rows | Number | Credits | Typical error (root mean square) | Mean error (predicted less true) |
|---|---|---|---|---|
| At places another credit reached | 831 | 16 | 1857 (1454 to 2178) | -32 (-718 to 842) |
| At places no other credit reached | 7 | 1 | 2645 (2645 to 2645) | 2638 (2638 to 2638) |

The share of the held-out variance each resource adds in two further tests, outside the rule, over every row and without the rows at places no fitted credit reached:

| Resource | Fitted on the human credits, tested on the earlier recordings: every row | Without those rows | Fitted on even seeds, tested on odd ones: every row | Without those rows |
|---|---|---|---|---|
| power | -0.0367 (-0.0918 to -0.0101) | -0.0150 (-0.0497 to 0.0052) | 0.0001 (-0.0001 to 0.0003) | 0.0001 (-0.0001 to 0.0003) |
| bombs | -0.2562 (-0.6060 to -0.1023) | -0.1215 (-0.2587 to -0.0342) | 0.0002 (0.0000 to 0.0004) | 0.0002 (0.0000 to 0.0004) |
| lives | -0.8920 (-2.1592 to -0.2495) | -0.5461 (-1.1877 to -0.0937) | 0.0003 (-0.0005 to 0.0014) | 0.0003 (-0.0005 to 0.0014) |
| everything | -1.7936 (-4.1229 to -0.6663) | -0.6544 (-1.5601 to -0.1288) | 0.9800 (0.9573 to 0.9961) | 0.9800 (0.9573 to 0.9961) |

**Correction, 2026-12-22: the test on the earlier recordings left out the first stage of 8 games, and for the model as a whole the
right numbers point the other way.** The table above stays as the run wrote it. Several of the earlier recordings hold more than one
game. The code knows the place in a stage only once the stage number has risen by one, and in a new game it starts again at the first
stage instead. So 245 rows were missing: the test had 897 rows of 55 credits and should have 1,142 of 56. With them:

| Resource | Every row | Without the rows at places no fitted credit reached |
|---|---|---|
| power | -0.0094 (-0.0254 to -0.0015) | -0.0010 (-0.0104 to 0.0052) |
| bombs | -0.0744 (-0.1770 to -0.0294) | -0.0238 (-0.0643 to -0.0014) |
| lives | -0.2606 (-0.6276 to -0.0757) | -0.1049 (-0.2705 to -0.0148) |
| everything | 0.0308 (-0.8226 to 0.3256) | 0.4686 (0.1211 to 0.5971) |

- **The model as a whole:** at places a fitted credit reached, it now predicts the earlier recordings better than their average does.
  As published it did worse.
- **The resources:** none changes sign. Each still makes this prediction worse, by less than published. The test is outside the rule,
  and the rule's own numbers don't use these recordings, so "nothing shown" stands.
- **Read it with care:** 47 of the 61 credits in this test are continues past stage 1, and 508 of the 1,142 rows lie at places that no
  fitted credit reached.
- `analysis/early_test.py` repeats both versions from the recordings, and gives the published one to every printed digit.

Mean progress after the change, per arm (0 games ended before it; in 2 a hit or a pick-up changed the value within the next step):

| Arm | Frames | Games |
|---|---|---|
| s1 bombs-high | 981 | 100 |
| s1 bombs-low | 1200 | 100 |
| s1 control | 1703 | 100 |
| s1 lives-high | 1720 | 100 |
| s1 lives-low | 1200 | 100 |
| s1 power-high | 1065 | 100 |
| s1 power-low | 884 | 100 |
| s2 bombs-high | 1070 | 104 |
| s2 bombs-low | 466 | 104 |
| s2 control | 1546 | 104 |
| s2 lives-high | 2661 | 104 |
| s2 lives-low | 674 | 104 |
| s2 power-high | 726 | 104 |
| s2 power-low | 688 | 104 |

## Checks

- checks.check_agreement (Hypothesis): agreement, its bootstrap, the owner sums and the AUC equal brute-force counts; 500 examples of each; a 95% interval held the true value in 193 of 200 samples
- checks.check_analysis (hand-worked): every ranking metric, the same-place and boss games, the savestate effects and their failed arms, which held-out rows decide question C, and what the results say of it; 7 games, 6 metrics; failed arms on both sides of the limit
- checks.check_bonus (behaviour, hand-worked): both networks give a frame seen often less than a new one, a resumed fit equals an unbroken one, and steps get the kind the plan says; rnd 1.4 seen, 21 new; sound 6.5e-05 seen, 43 new
- checks.check_boss_slot (Hypothesis): the boss slot pays each level of health once, at most 1 a fight, through healing and unknown values; 1000 examples
- checks.check_discount (Hypothesis): discounted returns from a step equal the direct sum and the recursion; 500 examples
- checks.check_predict (planted effect): the prediction finds a planted resource effect, none in shuffled data, and never fits and tests on one credit; planted effect found; 0 false findings in 60 shuffled tests
- checks.check_replay (hand-worked): a bomb on one step is in that step's row of the spectra, frames and buttons, each network gets the frame and event of the right step, and a set value is read back a whole step later; a bomb on step 6 of 20; 9 steps through both networks
- checks.check_rewards (hand-worked, reference): candidate rewards, the scroll clock, credits and progress; 13 candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock
- checks.check_rule (hand-worked): every outcome of the ranking, bonus and resource rules, on and beside each boundary; 56 cases
- checks.check_stages (behaviour): a limit stops a stage that runs, and one that has just ended by itself, with its own message and no process left; both stopped
- in the run: 10 stored games played again exactly; 473 recordings replayed without a desync, each with the totals its player reported and `current` equal to `gthrl.rewards.ScoreRiseReward` at every step; every savestate change read back at once, with nothing else changed, and again a step later (section C)

## Deviations from the plan

- The run starts with 4.0 GB of disk free, not 5.5: the supervisor's brief for the run sets that. It still stops at 3.0 GB.
- A changed value that is gone a step later, by a hit or a pick-up in that very step, is counted and doesn't stop the run. An arm with more than 10% of them, and at least two, is not scored, and neither is one without a single game to pair with the other arm's. The plan has only the read-back; the limit is the experimenter's.
- The boss term is not scored: no address of the boss's health has been merged. The user chose to start without it.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The Mac's folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`.

**Pin the recordings first.** The run reads live folders, so a plain rerun also picks up whatever
was recorded since: the first reproduction stopped after 86 minutes on a later recording, made
with a newer FBNeo core than the harness replays with. Point `REWARD_SCORING_HOME` at a folder
that holds links to `~/code`, `~/roms` and `~/gth-recordings`, and a `gth-inbox/verified/gunbird`
with links to the recordings in `recordings.csv` only, after checking their SHA-256.

Pinned that way, the run was reproduced on 2026-12-22 (92 min, the same Mac): every outcome and
every metric came out identical, the 89 toleranced values included.

To stop a run, stop its stage processes too: killing only `run.sh`'s process group leaves the
stage's workers running, and a `--resume` then overlaps them.

Expected wall clock: about 100 min.
Tolerances (plan.md): `agree_agent: 0.01`; `agree_cross: 0.01`; `disc_agent: 0.01`; `agree_boss: 0.01`; `boss_gap: 0.05`; `loss_share: 0.01`; `rnd_new_over_bomb: 0.05`; `snd_new_over_bomb: 0.05`; `power_predicts: 0.01`; `bombs_predicts: 0.01`; `lives_predicts: 0.01`; `power_effect_s1: 15`; `bombs_effect_s1: 15`; `lives_effect_s1: 15`; `power_effect_s2: 15`; `bombs_effect_s2: 15`; `lives_effect_s2: 15`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Peak memory of the run and its workers: 2.2 GB.
- Nothing here approves a reward: stored games hold none of the tricks a reward would teach (plan.md).
- Before the code review, src/trial.py ran every stage on 17 agent games, 3 of random play and 4 human credits, so those games' numbers were seen before the full run. What changed after its first run: (1) whole credits are judged by `reach`, approved by Zoey; (2) the outcome "no pairs" is new, and its limits are the experimenter's; (3) `<r>_predicts` and its two further tests left out rows at places no fitted credit reached for a time, and Zoey had that dropped before the full run, so every row counts, as first approved; (4) the frames an agent's recording holds before its first observation no longer count as a step; (5) the timer set along with full power is not part of the read-back, since it runs down by itself; (6) recordings are replayed on a newer harness, which captures sound. After the code review: a failed savestate arm is "not scored" instead of stopping the run, and the read-back is a step after the change, as planned, not a frame. The weights, the bars and the tolerances are as first approved.
- Seeds: networks 0, 1, 2, bootstrap 0.

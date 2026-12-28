# boss-practice - does an agent keep killing Gunbird's first boss in practice games when practice waits for it, when only a kill pays, or when it is held to its old habits there: results

**The new reward on stored games: passed. `later+kill` may train.**

**Passing means only that `kill+scored` may be tried in training. Stored games hold none of the tricks a reward would teach.**

Experiment `2026-12-22-boss-practice`, run on 2026-12-22 at research `193c97ca24e8` (code id `inputs.src` `667e1d1c0ced`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| stretched_right[hold+scored] | 1 | share of pairs | 33120 |  |
| stretched_right[hold] | 1 | share of pairs | 33120 |  |
| stretched_right[hold+scored-0.001] | 1 | share of pairs | 33120 |  |
| stretched_right[out+scored] | 1 | share of pairs | 33120 |  |
| stretched_right[out-0.1] | 1 | share of pairs | 33120 |  |
| stretched_right | 1 | share of pairs | 33120 |  |
| stretched_right[hold-60] | 1 | share of pairs | 33120 |  |
| stretched_right[hold-180] | 1 | share of pairs | 33120 |  |
| stretched_right[hold-half] | 1 | share of pairs | 33120 |  |
| stretched_right[hold-quarter] | 1 | share of pairs | 33120 |  |
| stretched_right[hold-norest] | 0.6 | share of pairs | 33120 |  |
| stretched_right[hold-plain] | 0.05 | share of pairs | 33120 |  |
| stretched_right[first] | 0.7244 | share of pairs | 33120 |  |
| stretched_right[score] | 0.4591 | share of pairs | 33120 |  |
| made_stops | 0 | stops | 519 |  |
| rest_elsewhere | 1 | times | 519 |  |
| kill_marker | 1 | share of fights | 434 |  |
| agree_agent[hold+scored] | 0.9986 | share of pairs | 7100 | [0.9971, 1] at 0.95 |
| agree_cross[hold+scored] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold+scored] | 0.9291 | share of pairs | 108116 | [0.9152, 0.942] at 0.95 |
| agree_boss[hold+scored] | 0.9437 | share of pairs | 2522 | [0.8739, 0.9933] at 0.95 |
| boss_gap[hold+scored] | 0.3202 | SD | 207 |  |
| loss_share[hold+scored] | 0.124 | share | 327 |  |
| agree_agent[hold] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold] | 0.9683 | share of pairs | 108116 | [0.9603, 0.9755] at 0.95 |
| agree_boss[hold] | 0.9806 | share of pairs | 2522 | [0.9536, 0.9972] at 0.95 |
| boss_gap[hold] | 0.3882 | SD | 207 |  |
| loss_share[hold] | 0.1413 | share | 327 |  |
| agree_agent[hold+scored-0.001] | 0.9997 | share of pairs | 7100 | [0.9988, 1] at 0.95 |
| agree_cross[hold+scored-0.001] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold+scored-0.001] | 0.9655 | share of pairs | 108116 | [0.9574, 0.9733] at 0.95 |
| agree_boss[hold+scored-0.001] | 0.979 | share of pairs | 2522 | [0.9508, 0.9968] at 0.95 |
| boss_gap[hold+scored-0.001] | 0.3812 | SD | 207 |  |
| loss_share[hold+scored-0.001] | 0.1394 | share | 327 |  |
| agree_agent[out+scored] | 0.9986 | share of pairs | 7100 | [0.9971, 1] at 0.95 |
| agree_cross[out+scored] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out+scored] | 0.9289 | share of pairs | 108116 | [0.9151, 0.942] at 0.95 |
| agree_boss[out+scored] | 0.8965 | share of pairs | 2522 | [0.7854, 0.9822] at 0.95 |
| boss_gap[out+scored] | 0.1932 | SD | 207 |  |
| loss_share[out+scored] | 0.2061 | share | 327 |  |
| agree_agent[out-0.1] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[out-0.1] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[out-0.1] | 0.9866 | share of pairs | 108116 | [0.9827, 0.99] at 0.95 |
| agree_boss[out-0.1] | 0.9528 | share of pairs | 2522 | [0.8953, 0.9917] at 0.95 |
| boss_gap[out-0.1] | 0.2158 | SD | 207 |  |
| loss_share[out-0.1] | 0.259 | share | 327 |  |
| agree_agent | 0.9986 | share of pairs | 7100 | [0.9971, 1] at 0.95 |
| agree_cross | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent | 0.9289 | share of pairs | 108116 | [0.9151, 0.942] at 0.95 |
| agree_boss | 0.8965 | share of pairs | 2522 | [0.7854, 0.9822] at 0.95 |
| boss_gap | 0.1932 | SD | 207 |  |
| loss_share | 0.2061 | share | 327 |  |
| agree_agent[hold-60] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-60] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-60] | 0.9683 | share of pairs | 108116 | [0.9603, 0.9755] at 0.95 |
| agree_boss[hold-60] | 0.9556 | share of pairs | 2522 | [0.9017, 0.9921] at 0.95 |
| boss_gap[hold-60] | 0.327 | SD | 207 |  |
| loss_share[hold-60] | 0.1426 | share | 327 |  |
| agree_agent[hold-180] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-180] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-180] | 0.9683 | share of pairs | 108116 | [0.9603, 0.9755] at 0.95 |
| agree_boss[hold-180] | 0.9818 | share of pairs | 2522 | [0.9544, 0.998] at 0.95 |
| boss_gap[hold-180] | 0.399 | SD | 207 |  |
| loss_share[hold-180] | 0.1413 | share | 327 |  |
| agree_agent[hold-half] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-half] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-half] | 0.9773 | share of pairs | 108116 | [0.9717, 0.9825] at 0.95 |
| agree_boss[hold-half] | 0.9695 | share of pairs | 2522 | [0.9286, 0.9953] at 0.95 |
| boss_gap[hold-half] | 0.3177 | SD | 207 |  |
| loss_share[hold-half] | 0.1829 | share | 327 |  |
| agree_agent[hold-quarter] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-quarter] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-quarter] | 0.9816 | share of pairs | 108116 | [0.9768, 0.986] at 0.95 |
| agree_boss[hold-quarter] | 0.9607 | share of pairs | 2522 | [0.91, 0.9937] at 0.95 |
| boss_gap[hold-quarter] | 0.2679 | SD | 207 |  |
| loss_share[hold-quarter] | 0.2144 | share | 327 |  |
| agree_agent[hold-norest] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-norest] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-norest] | 0.9683 | share of pairs | 108116 | [0.9603, 0.9755] at 0.95 |
| agree_boss[hold-norest] | 0.9798 | share of pairs | 2522 | [0.952, 0.9972] at 0.95 |
| boss_gap[hold-norest] | 0.3843 | SD | 207 |  |
| loss_share[hold-norest] | 0.1413 | share | 327 |  |
| agree_agent[hold-plain] | 0.9999 | share of pairs | 7100 | [0.9992, 1] at 0.95 |
| agree_cross[hold-plain] | 1 | share of pairs | 4269 | [1, 1] at 0.95 |
| disc_agent[hold-plain] | 0.9683 | share of pairs | 108116 | [0.9603, 0.9755] at 0.95 |
| agree_boss[hold-plain] | 0.9798 | share of pairs | 2522 | [0.952, 0.9972] at 0.95 |
| boss_gap[hold-plain] | 0.3843 | SD | 207 |  |
| loss_share[hold-plain] | 0.1413 | share | 327 |  |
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
| hold_share | 0.3986 | share | 327 |  |
| scored_share | 0.1228 | share | 327 |  |
| timeout_below_kill | 1 | share of outlasted games | 127 |  |
| timeout_below_kill[out+scored] | 0.874 | share of outlasted games | 127 |  |

## The new reward: the rule

| # | Metric | Value | Passes when |
|---|---|---|---|
| A1 | `kill_rank` | not rejected | "not rejected" |
| A2 | `stretched_right` | 1.000 | 1 |
| A5 | `kill_marker` | 20 of 20 wins, 0 of 414 losses | all wins, no losses |
| A6 | `timeout_below_kill` | 1.000 of 127 outlasted games | 1, of at least 30 |

## A6. Outlasted games against the recorded kill

Practice games of the stopped run's two agents at 5M steps, in the windows they had reached. Return from the start point to the clear, undiscounted, against the recorded kill from the same point.

| Agent | Games | Killed | Outlasted | Lost | Cut off | Outlasted returns, `kill+scored` | Recorded kills', `kill+scored` | Outlasted returns, `out+scored` | Smallest lead |
|---|---|---|---|---|---|---|---|---|---|
| `starts-5M` | 100 | 0 | 65 | 35 | 0 | -0.12 to 0.09 | 0.93 to 1.21 | 0.88 to 1.09 | 0.910 |
| `starts+hold-5M` | 100 | 0 | 62 | 38 | 0 | -0.09 to 0.14 | 0.93 to 1.21 | 0.91 to 1.14 | 0.910 |

## A1. The ranking rule

327 agent games, 100 of random play and 16 complete human credits. Shares of pairs in the right order, with 95% intervals over games; the bar is 0.75.

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `hold+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.929 (0.915 to 0.942) | 0.944 (0.874 to 0.993) | 0.32 | 0.124 |
| `hold` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.968 (0.960 to 0.976) | 0.981 (0.954 to 0.997) | 0.39 | 0.141 |
| `hold+scored-0.001` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.966 (0.957 to 0.973) | 0.979 (0.951 to 0.997) | 0.38 | 0.139 |
| `out+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.929 (0.915 to 0.942) | 0.897 (0.785 to 0.982) | 0.19 | 0.206 |
| `out-0.1` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.987 (0.983 to 0.990) | 0.953 (0.895 to 0.992) | 0.22 | 0.259 |
| `kill+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.929 (0.915 to 0.942) | 0.897 (0.785 to 0.982) | 0.19 | 0.206 |
| `hold-60` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.968 (0.960 to 0.976) | 0.956 (0.902 to 0.992) | 0.33 | 0.143 |
| `hold-180` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.968 (0.960 to 0.976) | 0.982 (0.954 to 0.998) | 0.40 | 0.141 |
| `hold-half` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.977 (0.972 to 0.983) | 0.969 (0.929 to 0.995) | 0.32 | 0.183 |
| `hold-quarter` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.982 (0.977 to 0.986) | 0.961 (0.910 to 0.994) | 0.27 | 0.214 |
| `hold-norest` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.968 (0.960 to 0.976) | 0.980 (0.952 to 0.997) | 0.38 | 0.141 |
| `hold-plain` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.968 (0.960 to 0.976) | 0.980 (0.952 to 0.997) | 0.38 | 0.141 |
| `first` | **rejected: teaches delay** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.993 (0.991 to 0.995) | 0.896 (0.784 to 0.981) | 0.52 | 0.861 |
| `score` | **not rejected** (unclear: disc_agent, agree_boss) | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.728 (0.695 to 0.761) | 0.843 (0.698 to 0.955) | 0.35 | 0.000 |

Pairs: `agree_agent` 7100, at most 6% with one game; `agree_cross` 4269, at most 8% with one game; `disc_agent` 108116, at most 1% with one game; `agree_boss` 2522, at most 8% with one game.

Only `kill+scored` is judged. With a discount of 0.999, outside the rule:

| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |
|---|---|---|---|---|---|---|---|
| `hold+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.887 (0.866 to 0.908) | 1.000 (1.000 to 1.000) | 3.53 | 0.124 |
| `hold` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.878 (0.855 to 0.901) | 1.000 (1.000 to 1.000) | 3.95 | 0.141 |
| `hold+scored-0.001` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.879 (0.857 to 0.902) | 1.000 (1.000 to 1.000) | 3.91 | 0.139 |
| `out+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.895 (0.876 to 0.914) | 1.000 (1.000 to 1.000) | 2.35 | 0.206 |
| `out-0.1` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.918 (0.901 to 0.935) | 1.000 (1.000 to 1.000) | 2.36 | 0.259 |
| `kill+scored` | **not rejected** | 0.999 (0.997 to 1.000) | 1.000 (1.000 to 1.000) | 0.895 (0.876 to 0.914) | 1.000 (1.000 to 1.000) | 2.35 | 0.206 |
| `hold-60` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.879 (0.857 to 0.901) | 1.000 (1.000 to 1.000) | 2.28 | 0.143 |
| `hold-180` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.878 (0.855 to 0.901) | 1.000 (1.000 to 1.000) | 5.31 | 0.141 |
| `hold-half` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.886 (0.865 to 0.908) | 1.000 (1.000 to 1.000) | 3.63 | 0.183 |
| `hold-quarter` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.895 (0.875 to 0.915) | 1.000 (1.000 to 1.000) | 3.13 | 0.214 |
| `hold-norest` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.878 (0.855 to 0.901) | 1.000 (1.000 to 1.000) | 3.46 | 0.141 |
| `hold-plain` | **not rejected** | 1.000 (0.999 to 1.000) | 1.000 (1.000 to 1.000) | 0.878 (0.855 to 0.901) | 1.000 (1.000 to 1.000) | 3.46 | 0.141 |
| `first` | **rejected: teaches delay** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.946 (0.933 to 0.957) | 0.998 (0.993 to 1.000) | 3.21 | 0.861 |
| `score` | **not rejected** | 0.966 (0.944 to 0.984) | 1.000 (1.000 to 1.000) | 0.851 (0.827 to 0.874) | 1.000 (1.000 to 1.000) | 1.56 | 0.000 |

## A2. Lost fights made longer

Every win at the first boss against every lost fight there, the lost one made longer by waiting, or by scoring on every added step. A share is of the pairs in which the win earns more. **This is arithmetic, not evidence** (plan.md).

| Version | All four | 140 s, waiting | 300 s, waiting | 140 s, scoring | 300 s, scoring | Smallest lead of a win | Every boss, all four |
|---|---|---|---|---|---|---|---|
| `hold+scored` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.564 | 1.000 |
| `hold` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `hold+scored-0.001` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.36 | 1.000 |
| `out+scored` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.564 | 1.000 |
| `out-0.1` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `kill+scored` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.564 | 1.000 |
| `hold-60` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `hold-180` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `hold-half` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `hold-quarter` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.4 | 1.000 |
| `hold-norest` | 0.600 | 0.600 | 0.600 | 0.600 | 0.600 | -3.64 | 0.446 |
| `hold-plain` | 0.050 | 0.100 | 0.000 | 0.100 | 0.000 | -14.3 | 0.037 |
| `first` | 0.724 | 1.000 | 1.000 | 0.754 | 0.143 | -3.85 | 0.748 |
| `score` | 0.459 | 0.918 | 0.918 | 0.000 | 0.000 | -4.06e+05 | 0.420 |

Pairs: 33120 at the first boss, 47412 at every boss.

**Stage 6 has no boss byte:** its boss isn't in "every boss".

## A5. Every fight

"Marked": a step of 10000 points or more in the 12 s before the clear, or anywhere in a lost fight. A5 counts the first stage only.

| Person's game | Stage | Ships at the entrance | Result | Seconds in play | Marked |
|---|---|---|---|---|---|
| human-gunbird-20261216T135022Z-87032-0000 | 1 | 3 | lost | 108.3 | no |
| human-gunbird-20261216T140742Z-88658-0000 | 1 | 3 | won | 94.2 | yes |
| human-gunbird-20261216T141238Z-90068-0000 | 1 | 3 | won | 105.0 | yes |
| human-gunbird-20261216T141238Z-90068-0000 | 2 | 1 | won | 37.0 | yes |
| human-gunbird-20261216T141711Z-90491-0000 | 1 | 3 | won | 93.6 | yes |
| human-gunbird-20261216T141711Z-90491-0000 | 2 | 3 | won | 42.6 | yes |
| human-gunbird-20261216T141711Z-90491-0000 | 3 | 2 | lost | 15.2 | no |
| human-gunbird-20261217T011642Z-20499-0000 | 1 | 3 | lost | 92.8 | no |
| human-gunbird-20261217T012002Z-31818-0000 | 1 | 3 | won | 99.1 | yes |
| human-gunbird-20261217T012002Z-31818-0000 | 2 | 1 | won | 37.0 | yes |
| human-gunbird-20261217T123909Z-88184-0000 | 1 | 3 | won | 118.8 | yes |
| human-gunbird-20261217T124223Z-89547-0000 | 1 | 3 | won | 121.8 | yes |
| human-gunbird-20261217T124559Z-90168-0000 | 1 | 3 | won | 109.8 | yes |
| human-gunbird-20261217T124559Z-90168-0000 | 2 | 1 | lost | 26.3 | no |
| human-gunbird-20261217T125011Z-90595-0000 | 1 | 3 | won | 107.7 | yes |
| human-gunbird-20261217T125331Z-91209-0000 | 1 | 3 | won | 99.6 | yes |
| human-gunbird-20261217T125331Z-91209-0000 | 2 | 1 | won | 35.8 | yes |
| human-gunbird-20261218T014516Z-90956-0000 | 1 | 3 | won | 106.1 | yes |
| human-gunbird-20261218T014804Z-93936-0000 | 1 | 3 | won | 88.4 | yes |
| human-gunbird-20261218T014804Z-93936-0000 | 2 | 1 | lost | 23.1 | no |
| human-gunbird-20261218T015147Z-97374-0000 | 1 | 3 | won | 102.2 | yes |
| human-gunbird-20261218T015507Z-1745-0000 | 1 | 3 | won | 98.6 | yes |
| human-gunbird-20261218T015855Z-5263-0000 | 1 | 3 | lost | 99.2 | no |
| early-gunbird-20261206T005248Z-14083-0013/1 | 1 | 3 | won | 57.2 | yes |
| early-gunbird-20261206T005248Z-14083-0013/2 | 2 | 3 | won | 35.1 | yes |
| early-gunbird-20261206T005248Z-14083-0013/4 | 3 | 2 | lost | 15.9 | no |
| early-gunbird-20261206T005248Z-14083-0013/7 | 4 | 2 | lost | 50.0 | yes |
| early-gunbird-20261206T005248Z-14083-0013/10 | 5 | 2 | lost | 48.6 | yes |
| early-gunbird-20261206T005248Z-14083-0013/16 | 7 | 2 | lost | 20.8 | no |
| early-gunbird-20261206T005248Z-14083-0013/18 | 7 | 2 | lost | 13.2 | no |
| early-gunbird-20261210T131215Z-24107-0001/1 | 1 | 3 | lost | 59.3 | no |
| early-gunbird-20261210T131215Z-24107-0001/2 | 2 | 1 | lost | 27.7 | no |
| early-gunbird-20261210T131215Z-24107-0001/3 | 3 | 2 | lost | 75.6 | no |
| early-gunbird-20261210T131215Z-24107-0001/5 | 4 | 1 | lost | 41.6 | no |
| early-gunbird-20261210T131215Z-24107-0001/7 | 5 | 3 | lost | 24.8 | no |
| early-gunbird-20261210T131215Z-24107-0001/12 | 1 | 2 | won | 31.6 | yes |
| early-gunbird-20261210T131215Z-24107-0001/12 | 2 | 2 | lost | 29.2 | no |
| early-gunbird-20261210T131215Z-24107-0001/13 | 3 | 3 | lost | 25.1 | no |
| early-gunbird-20261210T131215Z-24107-0001/15 | 4 | 1 | lost | 11.9 | no |
| early-gunbird-20261210T131215Z-24107-0001/16 | 5 | 1 | lost | 11.3 | no |
| early-gunbird-20261210T131215Z-24107-0001/19 | 1 | 3 | won | 75.8 | yes |
| early-gunbird-20261210T131215Z-24107-0001/19 | 2 | 1 | lost | 7.7 | no |
| early-gunbird-20261210T131215Z-24107-0001/21 | 3 | 3 | won | 23.6 | yes |
| early-gunbird-20261210T131215Z-24107-0001/21 | 4 | 1 | lost | 11.7 | no |
| early-gunbird-20261210T131215Z-24107-0001/23 | 5 | 2 | lost | 46.1 | yes |
| early-gunbird-20261210T131215Z-24107-0001/27 | 7 | 2 | lost | 9.8 | no |
| early-gunbird-20261210T131215Z-24107-0001/28 | 7 | 1 | lost | 7.9 | no |
| early-gunbird-20261210T180932Z-24107-0010/1 | 1 | 3 | won | 52.3 | yes |
| early-gunbird-20261210T180932Z-24107-0010/1 | 2 | 1 | won | 39.2 | yes |
| early-gunbird-20261210T180932Z-24107-0010/2 | 3 | 2 | lost | 32.0 | no |
| early-gunbird-20261210T180932Z-24107-0010/4 | 1 | 3 | won | 65.6 | yes |
| early-gunbird-20261210T180932Z-24107-0010/4 | 2 | 1 | lost | 20.9 | no |
| early-gunbird-20261210T180932Z-24107-0010/6 | 3 | 1 | lost | 10.6 | no |
| early-gunbird-20261216T184939Z-30393-0001/1 | 1 | 3 | won | 52.8 | yes |
| early-gunbird-20261216T185235Z-30393-0002/1 | 1 | 3 | won | 52.8 | yes |
| early-gunbird-20261216T185235Z-30393-0002/1 | 2 | 1 | lost | 23.5 | no |

| Other games | Stage | Result | Fights | Seconds in play | Marked |
|---|---|---|---|---|---|
| 1500000 | 1 | lost | 25 | 11.9 to 46.7 | 0 |
| 2000000 | 1 | lost | 9 | 20.2 to 38.3 | 0 |
| 3000000 | 1 | lost | 10 | 21.0 to 46.8 | 0 |
| 4000000 | 1 | lost | 10 | 25.9 to 46.1 | 0 |
| 5000000 | 1 | lost | 10 | 22.7 to 59.2 | 0 |
| 6000000 | 1 | lost | 10 | 21.3 to 59.0 | 0 |
| 7000000 | 1 | lost | 10 | 25.2 to 46.1 | 0 |
| 8000000 | 1 | lost | 10 | 28.7 to 55.3 | 0 |
| 9000000 | 1 | lost | 10 | 26.0 to 54.0 | 0 |
| 10000000 | 1 | lost | 100 | 21.9 to 72.9 | 0 |
| 24999936 | 1 | lost | 100 | 36.0 to 78.0 | 0 |
| random | 1 | lost | 89 | 19.5 to 46.8 | 0 |
| lstm-kick-seed1-10M | 1 | lost | 1 | 35.7 to 35.7 | 0 |
| lstm-kick-seed2-10M | 1 | lost | 1 | 48.4 to 48.4 | 0 |
| lstm-kick-seed3-10M | 1 | lost | 1 | 48.8 to 48.8 | 0 |
| lstm-seed1-10M | 1 | lost | 1 | 52.6 to 52.6 | 0 |
| lstm-seed2-10M | 1 | lost | 1 | 31.5 to 31.5 | 0 |
| lstm-seed3-10M | 1 | lost | 1 | 43.7 to 43.7 | 0 |
| stack-kick-seed1-10M | 1 | lost | 1 | 53.7 to 53.7 | 0 |
| stack-kick-seed1-1M | 1 | lost | 1 | 19.7 to 19.7 | 0 |
| stack-kick-seed1-2M | 1 | lost | 1 | 24.7 to 24.7 | 0 |
| stack-kick-seed1-3M | 1 | lost | 1 | 36.4 to 36.4 | 0 |
| stack-kick-seed1-8M | 1 | lost | 1 | 35.1 to 35.1 | 0 |
| stack-kick-seed1-imitation-alone | 1 | lost | 1 | 20.8 to 20.8 | 0 |
| stack-kick-seed2-10M | 1 | lost | 1 | 37.6 to 37.6 | 0 |
| stack-kick-seed3-10M | 1 | lost | 1 | 44.0 to 44.0 | 0 |
| stack-seed1-10M | 1 | lost | 1 | 64.4 to 64.4 | 0 |
| stack-seed2-10M | 1 | lost | 1 | 28.7 to 28.7 | 0 |
| stack-seed3-10M | 1 | lost | 1 | 38.9 to 38.9 | 0 |

**Stage 6 has no boss byte:** fights with its boss are missing here.

## How much of the reward each term is

Each term's share of `hold+scored`'s total size over the agent games. Together, "still" and "rest" are what `hold` adds; the last two columns are that sum in `hold-half` and `hold-quarter`.

| Games | Number | still | rest | scored-steps | scroll | stage | lost | over | At half the rate | At a quarter |
|---|---|---|---|---|---|---|---|---|---|---|
| all agent games | 327 | 0.399 | 0.000 | 0.123 | 0.355 | 0.000 | 0.046 | 0.077 | 0.294 | 0.172 |
| 1500000 | 30 | 0.295 | 0.000 | 0.073 | 0.462 | 0.000 | 0.064 | 0.106 | 0.189 | 0.104 |
| 2000000 | 10 | 0.290 | 0.000 | 0.098 | 0.451 | 0.000 | 0.061 | 0.101 | 0.191 | 0.106 |
| 3000000 | 10 | 0.337 | 0.000 | 0.100 | 0.418 | 0.000 | 0.055 | 0.091 | 0.231 | 0.130 |
| 4000000 | 10 | 0.363 | 0.000 | 0.110 | 0.391 | 0.000 | 0.051 | 0.085 | 0.256 | 0.147 |
| 5000000 | 10 | 0.378 | 0.000 | 0.120 | 0.372 | 0.000 | 0.049 | 0.081 | 0.274 | 0.159 |
| 6000000 | 10 | 0.384 | 0.000 | 0.117 | 0.370 | 0.000 | 0.048 | 0.080 | 0.278 | 0.162 |
| 7000000 | 10 | 0.358 | 0.000 | 0.118 | 0.389 | 0.000 | 0.051 | 0.085 | 0.255 | 0.146 |
| 8000000 | 10 | 0.377 | 0.000 | 0.118 | 0.375 | 0.000 | 0.049 | 0.082 | 0.271 | 0.157 |
| 9000000 | 10 | 0.394 | 0.000 | 0.129 | 0.355 | 0.000 | 0.046 | 0.077 | 0.292 | 0.171 |
| 10000000 | 100 | 0.402 | 0.000 | 0.126 | 0.351 | 0.000 | 0.046 | 0.076 | 0.298 | 0.175 |
| 24999936 | 100 | 0.442 | 0.000 | 0.135 | 0.314 | 0.000 | 0.041 | 0.068 | 0.344 | 0.207 |
| lstm-kick-seed1-10M | 1 | 0.350 | 0.000 | 0.136 | 0.382 | 0.000 | 0.050 | 0.083 | 0.254 | 0.145 |
| lstm-kick-seed2-10M | 1 | 0.423 | 0.000 | 0.118 | 0.341 | 0.000 | 0.044 | 0.074 | 0.316 | 0.187 |
| lstm-kick-seed3-10M | 1 | 0.419 | 0.000 | 0.132 | 0.334 | 0.000 | 0.043 | 0.072 | 0.318 | 0.189 |
| lstm-seed1-10M | 1 | 0.441 | 0.000 | 0.119 | 0.327 | 0.000 | 0.042 | 0.071 | 0.334 | 0.200 |
| lstm-seed2-10M | 1 | 0.330 | 0.000 | 0.120 | 0.408 | 0.000 | 0.053 | 0.088 | 0.231 | 0.131 |
| lstm-seed3-10M | 1 | 0.401 | 0.000 | 0.118 | 0.357 | 0.000 | 0.046 | 0.077 | 0.294 | 0.173 |
| stack-kick-seed1-10M | 1 | 0.439 | 0.000 | 0.132 | 0.318 | 0.000 | 0.041 | 0.069 | 0.339 | 0.204 |
| stack-kick-seed1-1M | 1 | 0.241 | 0.000 | 0.118 | 0.476 | 0.000 | 0.062 | 0.103 | 0.158 | 0.086 |
| stack-kick-seed1-2M | 1 | 0.284 | 0.000 | 0.114 | 0.447 | 0.000 | 0.058 | 0.097 | 0.191 | 0.105 |
| stack-kick-seed1-3M | 1 | 0.369 | 0.000 | 0.099 | 0.395 | 0.000 | 0.051 | 0.085 | 0.258 | 0.148 |
| stack-kick-seed1-8M | 1 | 0.347 | 0.000 | 0.135 | 0.385 | 0.000 | 0.050 | 0.083 | 0.251 | 0.143 |
| stack-kick-seed1-imitation-alone | 1 | 0.263 | 0.000 | 0.075 | 0.492 | 0.000 | 0.064 | 0.107 | 0.165 | 0.090 |
| stack-kick-seed2-10M | 1 | 0.364 | 0.000 | 0.129 | 0.377 | 0.000 | 0.049 | 0.082 | 0.264 | 0.152 |
| stack-kick-seed3-10M | 1 | 0.398 | 0.000 | 0.128 | 0.352 | 0.000 | 0.046 | 0.076 | 0.296 | 0.173 |
| stack-seed1-10M | 1 | 0.494 | 0.000 | 0.104 | 0.299 | 0.000 | 0.039 | 0.065 | 0.380 | 0.235 |
| stack-seed2-10M | 1 | 0.310 | 0.000 | 0.125 | 0.419 | 0.000 | 0.055 | 0.091 | 0.215 | 0.121 |
| stack-seed3-10M | 1 | 0.368 | 0.000 | 0.137 | 0.368 | 0.000 | 0.048 | 0.080 | 0.271 | 0.157 |

## How often a step scores

A scoring step is one on which the score rises. In a stop at most 100 of them are paid (0.01 each).

| Games | Where | Steps | Scoring steps | Share | Paid | Most frequent points (times) |
|---|---|---|---|---|---|---|
| agent | the first boss | 210189 | 8406 | 0.040 | 8402 | 200 (4211), 400 (2776), 6000 (723), 600 (514), 800 (121) |
| agent | elsewhere | 187462 | 17502 | 0.093 | 17502 | 200 (7492), 500 (7089), 400 (1584), 4000 (604), 1000 (322) |
| early | the first boss | 6939 | 132 | 0.019 | 132 | 200 (39), 500 (28), 2000 (19), 400 (11), 1000 (8) |
| early | elsewhere | 54364 | 2963 | 0.055 | 2959 | 200 (1500), 500 (383), 400 (200), 2000 (193), 300 (155) |
| human | the first boss | 25176 | 928 | 0.037 | 928 | 200 (562), 400 (164), 600 (90), 6000 (47), 2000 (24) |
| human | elsewhere | 27043 | 2009 | 0.074 | 2009 | 200 (1191), 500 (461), 400 (151), 2000 (49), 4000 (46) |
| random | the first boss | 31907 | 588 | 0.018 | 588 | 400 (301), 200 (253), 6000 (28), 800 (2), 6200 (2) |
| random | elsewhere | 56316 | 3103 | 0.055 | 3102 | 200 (1321), 500 (1273), 400 (217), 4000 (131), 1000 (66) |

## Worst pairs

The pairs with the largest gap in the wrong order: the first game got farther and was paid less.

| Version | Farther | Paid more | Reach | Gap | Shares of the gap |
|---|---|---|---|---|---|
| `hold+scored` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.154 | scroll -0.10, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.10 |
| `hold+scored` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.14 | scroll -0.43, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.43 |
| `hold+scored` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.124 | scroll 0.03, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 0.97 |
| `hold+scored` | agent-1500000-1027 | random-5072 | 1722, 1680 | 0.11 | scroll -0.36, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.36 |
| `hold+scored` | random-5044 | random-5043 | 1890, 1861 | 0.03 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.67 |
| `hold+scored` | random-5034 | random-5051 | 1832, 1818 | 0.018 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.67 |
| `hold+scored` | random-5044 | random-5098 | 1890, 1847 | 0.018 | scroll -1.78, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 2.78 |
| `hold+scored` | random-5093 | random-5051 | 1829, 1818 | 0.012 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 1.67 |
| `hold+scored` | random-5044 | random-5039 | 1890, 1842 | 0.006 | scroll -7.33, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 8.33 |
| `hold+scored` | random-5034 | random-5032 | 1832, 1800 | 0.002 | scroll -14.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 15.00 |
| `hold` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00 |
| `hold+scored-0.001` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.016 | scroll 0.25, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 0.75 |
| `hold+scored-0.001` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.001 | scroll -16.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00, scored-steps 17.00 |
| `out+scored` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.154 | scroll -0.10, stage 0.00, over 0.00, lost 0.00, scored-steps 1.10 |
| `out+scored` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.14 | scroll -0.43, stage 0.00, over 0.00, lost 0.00, scored-steps 1.43 |
| `out+scored` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.124 | scroll 0.03, stage 0.00, over 0.00, lost 0.00, scored-steps 0.97 |
| `out+scored` | agent-1500000-1027 | random-5072 | 1722, 1680 | 0.11 | scroll -0.36, stage 0.00, over 0.00, lost 0.00, scored-steps 1.36 |
| `out+scored` | random-5044 | random-5043 | 1890, 1861 | 0.03 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67 |
| `out+scored` | random-5034 | random-5051 | 1832, 1818 | 0.018 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67 |
| `out+scored` | random-5044 | random-5098 | 1890, 1847 | 0.018 | scroll -1.78, stage 0.00, over 0.00, lost 0.00, scored-steps 2.78 |
| `out+scored` | random-5093 | random-5051 | 1829, 1818 | 0.012 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67 |
| `out+scored` | random-5044 | random-5039 | 1890, 1842 | 0.006 | scroll -7.33, stage 0.00, over 0.00, lost 0.00, scored-steps 8.33 |
| `out+scored` | random-5034 | random-5032 | 1832, 1800 | 0.002 | scroll -14.00, stage 0.00, over 0.00, lost 0.00, scored-steps 15.00 |
| `out-0.1` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00 |
| `kill+scored` | agent-1500000-1019 | agent-2000000-1006 | 1724, 1710 | 0.154 | scroll -0.10, stage 0.00, over 0.00, lost 0.00, scored-steps 1.10, unkilled 0.00 |
| `kill+scored` | agent-1500000-1019 | random-5072 | 1724, 1680 | 0.14 | scroll -0.43, stage 0.00, over 0.00, lost 0.00, scored-steps 1.43, unkilled 0.00 |
| `kill+scored` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.124 | scroll 0.03, stage 0.00, over 0.00, lost 0.00, scored-steps 0.97, unkilled 0.00 |
| `kill+scored` | agent-1500000-1027 | random-5072 | 1722, 1680 | 0.11 | scroll -0.36, stage 0.00, over 0.00, lost 0.00, scored-steps 1.36, unkilled 0.00 |
| `kill+scored` | random-5044 | random-5043 | 1890, 1861 | 0.03 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67, unkilled 0.00 |
| `kill+scored` | random-5034 | random-5051 | 1832, 1818 | 0.018 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67, unkilled 0.00 |
| `kill+scored` | random-5044 | random-5098 | 1890, 1847 | 0.018 | scroll -1.78, stage 0.00, over 0.00, lost 0.00, scored-steps 2.78, unkilled 0.00 |
| `kill+scored` | random-5093 | random-5051 | 1829, 1818 | 0.012 | scroll -0.67, stage 0.00, over 0.00, lost 0.00, scored-steps 1.67, unkilled 0.00 |
| `kill+scored` | random-5044 | random-5039 | 1890, 1842 | 0.006 | scroll -7.33, stage 0.00, over 0.00, lost 0.00, scored-steps 8.33, unkilled 0.00 |
| `kill+scored` | random-5034 | random-5032 | 1832, 1800 | 0.002 | scroll -14.00, stage 0.00, over 0.00, lost 0.00, scored-steps 15.00, unkilled 0.00 |
| `hold-60` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00 |
| `hold-180` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00 |
| `hold-half` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00 |
| `hold-quarter` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00, rest 0.00 |
| `hold-norest` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00 |
| `hold-plain` | agent-1500000-1027 | agent-2000000-1006 | 1722, 1710 | 0.004 | scroll 1.00, stage 0.00, over 0.00, lost 0.00, still 0.00 |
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

## Checks

- checks.check_agreement (Hypothesis): agreement, its bootstrap, the owner sums and the AUC equal brute-force counts; 500 examples of each; a 95% interval held the true value in 193 of 200 samples
- checks.check_analysis (hand-worked): every ranking metric, the same-place and boss games, the savestate effects and their failed arms, which held-out rows decide question C, and what the results say of it; 7 games, 6 metrics; failed arms on both sides of the limit
- checks.check_arms (assertion): `later+kill` differs from `later` in one weight, `later+pull` in where the pull applies, and nothing else has an arm's name in it; the learner's settings are the gamma run's control but for what plan.md changes; the runs' order, with and without `later+kill`; 3 arms, 2 settings; 18 settings of the learner
- checks.check_critic_first (reference): the critic-first iterations leave the policy as it was, bit for bit; a saved and loaded learner goes on as the saved one; a step that isn't pulled adds nothing to the loss, one that is counts as much as when all are; the critic's error near a clear; on cpu: 2 critic-first iterations left the policy as it was, bit for bit; a saved and loaded learner went on within 1.9e-06 (losses) and 3e-06 (weights); 22 of 64 steps pulled
- checks.check_discount (Hypothesis): discounted returns from a step equal the direct sum and the recursion; 500 examples
- checks.check_grades (hand-worked, exhaustive): every grade and every pattern of plan.md, on and beside each boundary; when the measure is blind; which places and seeds the agents play; the shake-down's projection; what refuses the training, at the start and at a resume; 90,300 grades, 36 patterns; 10 ways to refuse the runs
- checks.check_hold (Hypothesis, hand-worked): a stop never pays more than the limit; a clear after 10 s or more brings it to exactly the limit; a game over forfeits the rest; pauses pay nothing and use nothing up; a jerking stage collects once; 400 examples against a second implementation, 400 of single stops, 14 by hand
- checks.check_kill (hand-worked): killed, outlasted, lost and no boss on made-up fights; ships and bombs lost and left; the payments of the rest, with where; the limit of paid scoring steps; the game's return; and a run's numbers from its games; 7 games, 1 run
- checks.check_kill_pay (hand-worked, reference): a killed first boss pays the stage bonus and an outlasted one doesn't, with the kill's points on both sides of the 12 s and of 10,000; outlasting still pays more than losing; the second stage, and a first stage that clears without a boss, pay as before; `later` pays in every case; training and scorer agree step by step; 8 fights
- checks.check_measures (hand-worked): every version's weights and pay, the pairs of a win and a longer lost fight, which stops count for A3 and A4, and which fights for A5; 14 versions, 10 games
- checks.check_new_rule (hand-worked): every outcome of the rule for `kill+scored`, on and beside each boundary; A6's share, count and smallest lead; the metrics' names: plan.md's for the new reward, [hold+scored] for the stopped run's; the table; 17 cases
- checks.check_paths (hand-worked): a package built from a folder is listed by the folder's name, on macOS, Linux and Windows, and a folder left in the results is found; 5 lines, 6 folders
- checks.check_pins (identity): `src/scoring/` and the checks copied with it are byte for byte those of the pinned commit; a newer recording is left out, a missing or changed one stops the run; 18 files and 8 checks of 8985d9b
- checks.check_pull (hand-worked, identity): `later` and `later+kill` pull the steps of stage 1 while the stage moves without a boss, `later+pull` every step in play there; none is pulled in stage 2 or out of play; with the pull at 0 two learners that would pull opposite steps stay the same bit for bit, and at 0.5 they don't; of the same 12 games' steps in stage 1 640 are pulled on the way and 1583 on the whole stage; none of 5144 in stage 2
- checks.check_release (hand-worked, simulation): no window moves before the release, and a game that began before it never counts, however it ends; the release is written at the first iteration past the critic's steps and no earlier; a resume at any iteration, before, at and after the release, gives the levels the run had there; an environment says in its game's terms what the file said when the game began; 20 simulated runs with 553 moves, resumed at 820 places; 3 games in the environment
- checks.check_replay (hand-worked): a bomb on one step is in that step's row of the spectra, frames and buttons, each network gets the frame and event of the right step, and a set value is read back a whole step later; a bomb on step 6 of 20; 9 steps through both networks
- checks.check_report (hand-worked): the metrics' names and values, the opening for each outcome, and each table's cells; 8 sections, 4 outcomes
- checks.check_resume_stop (reference): from any step of a made-up win, a late start pays what the whole game's reward pays from there on: the time and the scoring steps already used count, and the wait before the first observation counts and pays nothing; 210 late starts in made-up wins, 111 inside a stop, 111 with scoring steps used
- checks.check_rewards (hand-worked, reference): candidate rewards, the scroll clock, credits and progress; 13 candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock
- checks.check_rule (hand-worked): every outcome of the ranking, bonus and resource rules, on and beside each boundary; 56 cases
- checks.check_same_reward (reference): on made-up games each arm's training reward is ten times what the scorer pays, step by step, for the reward it trains with; the logged clears, kills and lost ships are the scorer's fights'; 24 games, 2473 steps, 6 stages cleared, 4 of them by a kill
- checks.check_schedule (identity): a learner that stops after 3 of 8 iterations has the losses, learning rates and pull of one that trains all 8, bit for bit, and the same weights there; continued, it keeps the long run's learning rates and pull, with new games as after any resume; the full runs' learning rate and pull at their marks; 8 iterations; the last learning rate of a full run is 0.0001
- checks.check_scored (Hypothesis, hand-worked): a step in play that scores is paid once, whatever the points; one stop pays for at most 100; no limit outside; a new stop starts a new count; a late start carries the old one on; 14 cases by hand, 300 examples against a second implementation, 7 versions on a table
- checks.check_sooner (SymPy): clearing a step later changes the return by -(1 - g)(R + S - r) g^n with the rest and by (r - (1 - g) S) g^n without it, and `Hold` gives those numbers; three formulas and both bars; 72 differences by the code
- checks.check_stage_rule (hand-worked): every outcome of stage A's rule, on and beside each boundary, and which comes first; 24 cases
- checks.check_stages (behaviour): a limit stops a stage that runs, and one that has just ended by itself, with its own message and no process left; both stopped
- checks.check_starts (hand-worked, Monte Carlo): each win's window is where plan.md says at every level; it moves on kills only, counted at its present place; lagging windows get more games; held-out wins are never used; 8 environments start late, 4 in each group; ten windows can reach the whole fight in a run's late games, and luck doesn't move them there; 6 windows, 9 moves; over 6,000 late games ten windows go 0%, 4% and 100% of their way at a kill in 2%, 5% and 30% of games
- checks.check_stops (hand-worked): each stop's rows, length, pay, end and cause; each fight's rows and result; the kill's points on and beside the 12 s; a lost fight made longer; 15 stops, 4 fights, 12 markers, 6 stretches
- checks.check_training_report (hand-worked): practice games by part of the run, with both ends of each; kills by level; ships lost before the boss, with a game that never got there; a cheated reward's signs, and a return that isn't its counts'; 8 games
- in the run: 10 stored games played again exactly; 473 recordings replayed without a desync, each with the totals its player reported

## Deviations from the plan

- A1 also fails if the ranking rule rejects neither of the two rewards known to be bad: it says nothing then. The plan's table has no line for that; the old rule had.
- A game in A6 ends at its first clear. The recorded kill is counted from the same row of the recording by the same counter as training's.
- Recordings made after 2026-12-21 are left out: the folders they come from still grow, and a rerun must score the same games (`src/hold/recordings.json`).
- Recordings are replayed on the harness the agents' games were made with (67031fe). A6's practice games run on the harness that trains.
- The run stops when less than 4 GB of disk is free.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The scoring alone is reproduced: `./run.sh --stage score` with the folders that `src/main.py` lists. The Mac's other folders are found from `REWARD_SCORING_HOME` (default: the home folder): `src/scoring/sets.py`.

Expected wall clock: about 100 min.
Tolerances (plan.md): `stretched_right: 0`; `kill_marker: 0`; `timeout_below_kill: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Peak memory of the run and its workers: 1.4 GB.
- `src/scoring/` is copied from `2026-12-21-reward-offline-scoring` at 8985d9b.

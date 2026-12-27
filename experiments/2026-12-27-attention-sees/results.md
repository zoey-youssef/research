# attention-sees - does a network with attention see danger in Gunbird better than today's, at equal size: results

Experiment `2026-12-27-attention-sees`, run on 2026-12-27 at research `5c387b9eb6d2` (code id `inputs.src` `e8d2f36ea544`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| chance_hit_unseen | 0.04151 | 1 | 7210 |  |
| ap_hit_unseen_a | 0.1975 | 1 | 7210 | [0.1836, 0.2372] at 0.95 |
| ap_hit_unseen_a_plus | 0.1972 | 1 | 7210 | [0.1779, 0.2412] at 0.95 |
| ap_hit_unseen_a_plus_place | 0.1829 | 1 | 7210 | [0.1617, 0.2287] at 0.95 |
| ap_hit_unseen_b | 0.2128 | 1 | 7210 | [0.1948, 0.2549] at 0.95 |
| ap_hit_unseen_b_place | 0.1869 | 1 | 7210 | [0.1698, 0.2251] at 0.95 |
| ap_hit_unseen_c | 0.1973 | 1 | 7210 | [0.1765, 0.2431] at 0.95 |
| ap_hit_unseen_bullets | 0.2281 | 1 | 7210 | [0.2103, 0.2541] at 0.95 |
| ap_hit_unseen_place | 0.1258 | 1 | 7210 | [0.1158, 0.1473] at 0.95 |
| ap_hit_unseen_lives | 0.2471 | 1 | 7210 | [0.2293, 0.2788] at 0.95 |
| seed_spread_a | 0.04813 | 1 | 4 |  |
| ap_hit_unseen_pooled_a | 0.1599 | 1 | 7210 |  |
| seed_spread_a_plus | 0.07802 | 1 | 4 |  |
| ap_hit_unseen_pooled_a_plus | 0.1582 | 1 | 7210 |  |
| seed_spread_a_plus_place | 0.1288 | 1 | 4 |  |
| ap_hit_unseen_pooled_a_plus_place | 0.1485 | 1 | 7210 |  |
| seed_spread_b | 0.04286 | 1 | 4 |  |
| ap_hit_unseen_pooled_b | 0.1709 | 1 | 7210 |  |
| seed_spread_b_place | 0.03983 | 1 | 4 |  |
| ap_hit_unseen_pooled_b_place | 0.1511 | 1 | 7210 |  |
| seed_spread_c | 0.09608 | 1 | 4 |  |
| ap_hit_unseen_pooled_c | 0.1619 | 1 | 7210 |  |
| ratio_hit_unseen_b_over_a | 1.078 | 1 | 7210 | [0.9691, 1.197] at 0.95 |
| ratio_hit_unseen_b_over_a_plus | 1.079 | 1 | 7210 | [0.9557, 1.231] at 0.95 |
| ratio_hit_unseen_c_over_a | 0.999 | 1 | 7210 | [0.8796, 1.135] at 0.95 |
| ratio_hit_unseen_c_over_a_plus | 1 | 1 | 7210 | [0.8714, 1.148] at 0.95 |
| ratio_hit_unseen_c_over_a_plus_place | 1.079 | 1 | 7210 | [0.903, 1.284] at 0.95 |
| ratio_hit_unseen_c_over_b_place | 1.056 | 1 | 7210 | [0.9311, 1.191] at 0.95 |
| ratio_hit_unseen_b_place_over_b | 0.8782 | 1 | 7210 | [0.7742, 0.9897] at 0.95 |
| ratio_hit_unseen_a_plus_place_over_a_plus | 0.9275 | 1 | 7210 | [0.7898, 1.089] at 0.95 |
| ratio_hit_unseen_a_plus_over_a | 0.9985 | 1 | 7210 | [0.8888, 1.13] at 0.95 |
| ratio_hit_unseen_a_over_bullets | 0.8657 | 1 | 7210 | [0.7901, 1.017] at 0.95 |
| ratio_hit_unseen_a_over_place | 1.569 | 1 | 7210 | [1.363, 1.86] at 0.95 |
| ratio_hit_unseen_a_plus_over_bullets | 0.8644 | 1 | 7210 | [0.773, 1.029] at 0.95 |
| ratio_hit_unseen_a_plus_over_place | 1.567 | 1 | 7210 | [1.304, 1.89] at 0.95 |
| ratio_hit_unseen_a_plus_place_over_bullets | 0.8017 | 1 | 7210 | [0.704, 0.9815] at 0.95 |
| ratio_hit_unseen_a_plus_place_over_place | 1.453 | 1 | 7210 | [1.21, 1.777] at 0.95 |
| ratio_hit_unseen_b_over_bullets | 0.9329 | 1 | 7210 | [0.8491, 1.087] at 0.95 |
| ratio_hit_unseen_b_over_place | 1.691 | 1 | 7210 | [1.474, 1.963] at 0.95 |
| ratio_hit_unseen_b_place_over_bullets | 0.8193 | 1 | 7210 | [0.7344, 0.966] at 0.95 |
| ratio_hit_unseen_b_place_over_place | 1.485 | 1 | 7210 | [1.261, 1.763] at 0.95 |
| ratio_hit_unseen_c_over_bullets | 0.8648 | 1 | 7210 | [0.7723, 1.047] at 0.95 |
| ratio_hit_unseen_c_over_place | 1.568 | 1 | 7210 | [1.314, 1.917] at 0.95 |
| ratio_hit_unseen_lives_over_bullets | 1.083 | 1 | 7210 | [1.032, 1.157] at 0.95 |
| chance_course_unseen | 0.09239 | 1 | 7210 |  |
| ap_course_unseen_a | 0.5255 | 1 | 7210 | [0.4952, 0.569] at 0.95 |
| ap_course_unseen_a_plus | 0.523 | 1 | 7210 | [0.4943, 0.5658] at 0.95 |
| ap_course_unseen_a_plus_place | 0.5212 | 1 | 7210 | [0.49, 0.5646] at 0.95 |
| ap_course_unseen_b | 0.5554 | 1 | 7210 | [0.5252, 0.6002] at 0.95 |
| ap_course_unseen_b_place | 0.5439 | 1 | 7210 | [0.5094, 0.5849] at 0.95 |
| ap_course_unseen_c | 0.56 | 1 | 7210 | [0.5289, 0.6022] at 0.95 |
| ap_course_unseen_pooled_a | 0.5316 | 1 | 7210 |  |
| ap_course_unseen_pooled_a_plus | 0.5243 | 1 | 7210 |  |
| ap_course_unseen_pooled_a_plus_place | 0.5266 | 1 | 7210 |  |
| ap_course_unseen_pooled_b | 0.5604 | 1 | 7210 |  |
| ap_course_unseen_pooled_b_place | 0.5397 | 1 | 7210 |  |
| ap_course_unseen_pooled_c | 0.561 | 1 | 7210 |  |
| ratio_course_unseen_b_over_a | 1.057 | 1 | 7210 | [0.9999, 1.127] at 0.95 |
| ratio_course_unseen_b_over_a_plus | 1.062 | 1 | 7210 | [1.013, 1.113] at 0.95 |
| ratio_course_unseen_c_over_a | 1.066 | 1 | 7210 | [0.9958, 1.141] at 0.95 |
| ratio_course_unseen_c_over_a_plus | 1.071 | 1 | 7210 | [1.013, 1.128] at 0.95 |
| ratio_course_unseen_c_over_a_plus_place | 1.074 | 1 | 7210 | [1.01, 1.136] at 0.95 |
| ratio_course_unseen_c_over_b_place | 1.029 | 1 | 7210 | [0.9762, 1.094] at 0.95 |
| ratio_course_unseen_b_place_over_b | 0.9793 | 1 | 7210 | [0.9176, 1.038] at 0.95 |
| ratio_course_unseen_a_plus_place_over_a_plus | 0.9965 | 1 | 7210 | [0.9437, 1.054] at 0.95 |
| ratio_course_unseen_a_plus_over_a | 0.9953 | 1 | 7210 | [0.9468, 1.055] at 0.95 |
| chance_hit_seen | 0.03927 | 1 | 1600 |  |
| ap_hit_seen_a | 0.2973 | 1 | 1600 | [0.2733, 0.3746] at 0.95 |
| ap_hit_seen_a_plus | 0.2816 | 1 | 1600 | [0.2711, 0.3635] at 0.95 |
| ap_hit_seen_a_plus_place | 0.301 | 1 | 1600 | [0.2877, 0.3789] at 0.95 |
| ap_hit_seen_b | 0.3033 | 1 | 1600 | [0.2832, 0.382] at 0.95 |
| ap_hit_seen_b_place | 0.2977 | 1 | 1600 | [0.2844, 0.3774] at 0.95 |
| ap_hit_seen_c | 0.3073 | 1 | 1600 | [0.2958, 0.3771] at 0.95 |
| ap_hit_seen_bullets | 0.2408 | 1 | 1600 | [0.223, 0.3049] at 0.95 |
| ap_hit_seen_place | 0.1325 | 1 | 1600 | [0.1234, 0.1912] at 0.95 |
| ap_hit_seen_lives | 0.2672 | 1 | 1600 | [0.2584, 0.3338] at 0.95 |
| ratio_hit_seen_b_over_a | 1.02 | 1 | 1600 | [0.8821, 1.204] at 0.95 |
| ratio_hit_seen_b_over_a_plus | 1.077 | 1 | 1600 | [0.9075, 1.225] at 0.95 |
| ratio_hit_seen_c_over_a | 1.034 | 1 | 1600 | [0.8835, 1.228] at 0.95 |
| ratio_hit_seen_c_over_a_plus | 1.091 | 1 | 1600 | [0.9136, 1.265] at 0.95 |
| ratio_hit_seen_c_over_a_plus_place | 1.021 | 1 | 1600 | [0.8949, 1.164] at 0.95 |
| ratio_hit_seen_c_over_b_place | 1.032 | 1 | 1600 | [0.8923, 1.177] at 0.95 |
| ratio_hit_seen_b_place_over_b | 0.9815 | 1 | 1600 | [0.8461, 1.171] at 0.95 |
| ratio_hit_seen_a_plus_place_over_a_plus | 1.069 | 1 | 1600 | [0.8976, 1.239] at 0.95 |
| ratio_hit_seen_a_plus_over_a | 0.9473 | 1 | 1600 | [0.8379, 1.127] at 0.95 |
| ratio_hit_seen_a_over_bullets | 1.235 | 1 | 1600 | [1.005, 1.527] at 0.95 |
| ratio_hit_seen_a_over_place | 2.243 | 1 | 1600 | [1.679, 2.694] at 0.95 |
| ratio_hit_seen_a_plus_over_bullets | 1.17 | 1 | 1600 | [0.9787, 1.472] at 0.95 |
| ratio_hit_seen_a_plus_over_place | 2.125 | 1 | 1600 | [1.629, 2.586] at 0.95 |
| ratio_hit_seen_a_plus_place_over_bullets | 1.25 | 1 | 1600 | [1.028, 1.553] at 0.95 |
| ratio_hit_seen_a_plus_place_over_place | 2.271 | 1 | 1600 | [1.71, 2.717] at 0.95 |
| ratio_hit_seen_b_over_bullets | 1.26 | 1 | 1600 | [1.034, 1.548] at 0.95 |
| ratio_hit_seen_b_over_place | 2.288 | 1 | 1600 | [1.728, 2.696] at 0.95 |
| ratio_hit_seen_b_place_over_bullets | 1.236 | 1 | 1600 | [1.03, 1.531] at 0.95 |
| ratio_hit_seen_b_place_over_place | 2.246 | 1 | 1600 | [1.702, 2.695] at 0.95 |
| ratio_hit_seen_c_over_bullets | 1.276 | 1 | 1600 | [1.07, 1.546] at 0.95 |
| ratio_hit_seen_c_over_place | 2.318 | 1 | 1600 | [1.731, 2.783] at 0.95 |
| ratio_hit_seen_lives_over_bullets | 1.11 | 1 | 1600 | [1.023, 1.247] at 0.95 |
| chance_course_seen | 0.1031 | 1 | 1600 |  |
| ap_course_seen_a | 0.6256 | 1 | 1600 | [0.5916, 0.692] at 0.95 |
| ap_course_seen_a_plus | 0.6182 | 1 | 1600 | [0.5845, 0.6928] at 0.95 |
| ap_course_seen_a_plus_place | 0.6198 | 1 | 1600 | [0.5843, 0.7036] at 0.95 |
| ap_course_seen_b | 0.6215 | 1 | 1600 | [0.5888, 0.6902] at 0.95 |
| ap_course_seen_b_place | 0.6255 | 1 | 1600 | [0.593, 0.709] at 0.95 |
| ap_course_seen_c | 0.6422 | 1 | 1600 | [0.6099, 0.7138] at 0.95 |
| ratio_course_seen_b_over_a | 0.9934 | 1 | 1600 | [0.9358, 1.053] at 0.95 |
| ratio_course_seen_b_over_a_plus | 1.005 | 1 | 1600 | [0.9305, 1.077] at 0.95 |
| ratio_course_seen_c_over_a | 1.027 | 1 | 1600 | [0.9642, 1.103] at 0.95 |
| ratio_course_seen_c_over_a_plus | 1.039 | 1 | 1600 | [0.9643, 1.134] at 0.95 |
| ratio_course_seen_c_over_a_plus_place | 1.036 | 1 | 1600 | [0.9505, 1.105] at 0.95 |
| ratio_course_seen_c_over_b_place | 1.027 | 1 | 1600 | [0.9508, 1.099] at 0.95 |
| ratio_course_seen_b_place_over_b | 1.006 | 1 | 1600 | [0.9373, 1.092] at 0.95 |
| ratio_course_seen_a_plus_place_over_a_plus | 1.003 | 1 | 1600 | [0.9297, 1.103] at 0.95 |
| ratio_course_seen_a_plus_over_a | 0.9882 | 1 | 1600 | [0.9292, 1.058] at 0.95 |
| share_of_hits_on_course_unseen | 0.5641 | 1 | 1505 |  |
| curve_ratio_b_over_a_0.25 | 0.9692 | 1 | 2 | [0.7876, 1.211] at 0.95 |
| curve_ap_a_0.25 | 0.1535 | 1 | 2 |  |
| curve_ap_b_0.25 | 0.1488 | 1 | 2 |  |
| curve_ratio_b_over_a_0.5 | 0.8875 | 1 | 2 | [0.7101, 1.178] at 0.95 |
| curve_ap_a_0.5 | 0.1962 | 1 | 2 |  |
| curve_ap_b_0.5 | 0.1741 | 1 | 2 |  |
| curve_ratio_b_over_a_1 | 1.031 | 1 | 2 | [0.8932, 1.192] at 0.95 |
| curve_ap_a_1 | 0.2052 | 1 | 2 |  |
| curve_ap_b_1 | 0.2116 | 1 | 2 |  |
| ap_hit_unseen_exact | 0.3236 | 1 | 4 |  |
| ap_course_unseen_exact | 0.984 | 1 | 4 |  |
| runs_diverged_a | 0 | 1 | 4 |  |
| parameters_a | 2.393e+06 | 1 | 1 |  |
| parameters_without_last_layer_a | 9.941e+04 | 1 | 1 |  |
| ms_a_picture_cpu_a | 2.299 | ms | 1 |  |
| ms_a_picture_mps_a | 1.224 | ms | 1 |  |
| ms_an_update_a | 53.7 | ms | 292 |  |
| ms_waiting_for_data_a | 0.05191 | ms | 292 |  |
| ms_gpu_an_update_a | 53.22 | ms | 292 |  |
| best_at_a | 0.91 | 1 | 4 |  |
| ap_hit_human_a | 0.05217 | 1 | 4 |  |
| runs_diverged_a_plus | 0 | 1 | 4 |  |
| parameters_a_plus | 2.486e+06 | 1 | 1 |  |
| parameters_without_last_layer_a_plus | 1.919e+05 | 1 | 1 |  |
| ms_a_picture_cpu_a_plus | 2.734 | ms | 1 |  |
| ms_a_picture_mps_a_plus | 1.51 | ms | 1 |  |
| ms_an_update_a_plus | 58.43 | ms | 292 |  |
| ms_waiting_for_data_a_plus | 0.04937 | ms | 292 |  |
| ms_gpu_an_update_a_plus | 57.95 | ms | 292 |  |
| best_at_a_plus | 0.83 | 1 | 4 |  |
| ap_hit_human_a_plus | 0.0481 | 1 | 4 |  |
| runs_diverged_a_plus_place | 0 | 1 | 4 |  |
| parameters_a_plus_place | 2.486e+06 | 1 | 1 |  |
| parameters_without_last_layer_a_plus_place | 1.919e+05 | 1 | 1 |  |
| ms_a_picture_cpu_a_plus_place | 2.767 | ms | 1 |  |
| ms_a_picture_mps_a_plus_place | 1.609 | ms | 1 |  |
| ms_an_update_a_plus_place | 59.55 | ms | 292 |  |
| ms_waiting_for_data_a_plus_place | 0.04444 | ms | 292 |  |
| ms_gpu_an_update_a_plus_place | 59.08 | ms | 292 |  |
| best_at_a_plus_place | 0.56 | 1 | 4 |  |
| ship_error_px_a_plus_place | 5.165 | game px | 4 |  |
| ap_hit_human_a_plus_place | 0.04047 | 1 | 4 |  |
| runs_diverged_b | 0 | 1 | 4 |  |
| parameters_b | 2.483e+06 | 1 | 1 |  |
| parameters_without_last_layer_b | 1.886e+05 | 1 | 1 |  |
| ms_a_picture_cpu_b | 2.931 | ms | 1 |  |
| ms_a_picture_mps_b | 1.772 | ms | 1 |  |
| ms_an_update_b | 106.1 | ms | 292 |  |
| ms_waiting_for_data_b | 0.04802 | ms | 292 |  |
| ms_gpu_an_update_b | 105.6 | ms | 292 |  |
| best_at_b | 0.91 | 1 | 4 |  |
| ap_hit_human_b | 0.06051 | 1 | 4 |  |
| runs_diverged_b_place | 0 | 1 | 4 |  |
| parameters_b_place | 2.483e+06 | 1 | 1 |  |
| parameters_without_last_layer_b_place | 1.886e+05 | 1 | 1 |  |
| ms_a_picture_cpu_b_place | 2.926 | ms | 1 |  |
| ms_a_picture_mps_b_place | 1.825 | ms | 1 |  |
| ms_an_update_b_place | 105.7 | ms | 292 |  |
| ms_waiting_for_data_b_place | 0.04882 | ms | 292 |  |
| ms_gpu_an_update_b_place | 105.2 | ms | 292 |  |
| best_at_b_place | 0.65 | 1 | 4 |  |
| ship_error_px_b_place | 4.847 | game px | 4 |  |
| ap_hit_human_b_place | 0.05749 | 1 | 4 |  |
| runs_diverged_c | 0 | 1 | 4 |  |
| parameters_c | 2.467e+06 | 1 | 1 |  |
| parameters_without_last_layer_c | 1.728e+05 | 1 | 1 |  |
| ms_a_picture_cpu_c | 3.028 | ms | 1 |  |
| ms_a_picture_mps_c | 2.147 | ms | 1 |  |
| ms_an_update_c | 107.5 | ms | 292 |  |
| ms_waiting_for_data_c | 0.04965 | ms | 292 |  |
| ms_gpu_an_update_c | 106.8 | ms | 292 |  |
| best_at_c | 0.65 | 1 | 4 |  |
| ship_error_px_c | 5.123 | game px | 4 |  |
| ap_hit_human_c | 0.05319 | 1 | 4 |  |
| peak_memory_gb | 3.279 | GB | 1 |  |

## In short

**Can't say whether attention sees danger better.** The gate failed: neither today's network (a) nor
the one with attention (b) clearly beats a simple table that knows only whether a bullet is on course
and how many are near. By the plan, nothing is concluded about attention on Hit.

- **Hit, agents never trained on:** a 0.20, b 0.21, the bullets table 0.23, chance 0.04. b over a is
  1.08 (0.97 to 1.20), which rules out neither no gain nor a useful one.
- **The network with attention learns the second label, "a bullet is on course", about as well as today's
  or a little better:** b 0.56, c 0.56, a 0.53. All three pass the plan's bar of 0.5, so passing it says
  nothing about attention. **Whether b uses its attention wasn't tested:** b starts as exactly a, with
  attention added on the side.
- **No useful gain on that second label was found.** b over a is 1.06 (1.00 to 1.13) and c over a 1.07
  (1.00 to 1.14). The intervals lie below the 1.15 that counts; a gain of a few percent is possible.
- **"Agents never trained on" are few:** two training runs at three ages each, and random play. The
  intervals cover games and seeds, not how a third training run would do.
- **The run wasn't reproduced.** The plan calls it exploratory and asks for no second run.

## Reading

- Hit, agents never trained on: **can't say: a doesn't clearly beat the bullets lookup; b doesn't clearly beat the bullets lookup**.
- On course: the network with attention learns it (0.56, bar 0.50), and so does today's (0.53); no attention network is shown to see bullets on course better than today's.
- Runs that diverged and are left out: none.
- This doesn't show that an agent would play better. It covers one game, stages that were trained on, and only situations that these players got into.

## Hit by agent (average precision)

| Agents | Moments with a hit | a | a+ | a+place | b | b+place | c |
|---|---|---|---|---|---|---|---|
| four-seed2-20M | 215 | 0.216 | 0.230 | 0.199 | 0.215 | 0.197 | 0.212 |
| four-seed2-40M | 215 | 0.216 | 0.213 | 0.210 | 0.284 | 0.164 | 0.201 |
| four-seed2-80M | 215 | 0.142 | 0.132 | 0.119 | 0.155 | 0.117 | 0.127 |
| two-seed2-20M | 215 | 0.220 | 0.223 | 0.217 | 0.230 | 0.224 | 0.220 |
| two-seed2-40M | 215 | 0.159 | 0.149 | 0.142 | 0.174 | 0.155 | 0.158 |
| two-seed2-80M | 215 | 0.133 | 0.130 | 0.124 | 0.133 | 0.140 | 0.146 |
| random | 215 | 0.297 | 0.303 | 0.270 | 0.297 | 0.310 | 0.316 |

## Update with the best weights, by run (looks at 33, 66, 132, 264, 528, 1056, 2112, 3300)

- a: 3300 (last look), 2112, 3300 (last look), 3300 (last look)
- a+: 3300 (last look), 3300 (last look), 3300 (last look), 1056
- a+place: 2112, 1056, 2112, 2112
- b: 3300 (last look), 3300 (last look), 3300 (last look), 2112
- b+place: 1056, 2112, 2112, 3300 (last look)
- c: 2112, 1056, 2112, 3300 (last look)

## Learning rates tried (average precision on validation games)

- a: 0.0001 0.287, 0.0003 0.297, 0.001 0.268; taken 0.0003
- a+: 0.0001 0.287, 0.0003 0.291, 0.001 0.246; taken 0.0003
- a+place: 0.0001 0.248, 0.0003 0.302, 0.001 0.301; taken 0.0003
- b: 0.0001 0.285, 0.0003 0.283, 0.001 0.265; taken 0.0001, at the edge of those tried
- b+place: 0.0001 0.228, 0.0003 0.283, 0.001 0.311; taken 0.001, at the edge of those tried
- c: 0.0001 0.235, 0.0003 0.284, 0.001 0.306; taken 0.001, at the edge of those tried

## Checks

- checks.check_labels (worked cases): the split shares no game number and no agent; hits, bullets on course and what is left out are as worked by hand, on the last ship too; so are the lookup tables and the hidden counters; all as worked
- checks.check_nets (properties): a+ and b are of one size; a network takes pictures only; b starts as a; c's attention sees only offsets from the ship it finds itself; every part of a network learns; parameters a 2393426, a+ 2485906, a+place 2485939, b 2482610, b+place 2482643, c 2466835; a patch moved with the ship changes by 0.591, without it by 5.883
- checks.check_resume (end to end): a run that was stopped and resumed gives the same predictions as one that wasn't; scrambled ship places, bullets and labels leave the predictions as they are; the disk and memory guards stop a run; largest gap after a resume 0, against the CPU 0; both guards stop
- checks.check_score (Hypothesis): weighted average precision equals a hand-worked case, repeated moments and chance for equal scores; draws are weighted to the true sizes; the readings follow plan.md's table; 300 examples

## Deviations from the plan

- 28,010 moments were drawn; the plan's 28,009 was an adding error.
- The run took 3.2 hours of the 4 planned.
- In "Reading", the code's line on On course said "the attention network functions". It now says what was
  measured. The plan's words, "whether attention functions at all (b reaches 0.5)", claim more than that
  bar shows.

## Figures

- none

## Reproduce

```sh
HARNESS_PYTHON=<built harness>/python ./run.sh --places <places.json> --device mps
```

It needs the stored games, Zoey's recordings and the ROMs, which are only on her Mac.

Expected wall clock: about 3.2 h on her Mac.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- 378 of the 28010 drawn moments have a bomb fall within the second; they stay in as they are
- updates a run: 3300

**Why the gate failed: open.** Three reasons are possible, and the run can't tell them apart. The curves for
On course and the 4-seed values below were worked out from the stored predictions after the run.

- **The agents are new to the networks.** On the same 30 game numbers, a and b score 0.30 and 0.30 for the
  agents they were trained on, where the bullets table has 0.24. For new agents they fall to 0.20 and
  0.21, and the table only to 0.23. More games of the same agents may not close that gap; more varied
  agents might.
- **Too little data.** With a quarter of the games, a's training loss falls to about 0: it knows its
  moments by heart. On course keeps rising from a quarter to half to all of the games: a 0.46, 0.49,
  0.54 and b 0.44, 0.50, 0.56 (2 seeds). Hit doesn't show it as clearly: a goes 0.15, 0.20, 0.21 on
  those 2 seeds, but 0.20 with all 4 seeds at full data.
- **Too little training.** a, a+ and b had their best weights at the last look in 3 of 4 runs. The three
  with the ship-place target mostly peaked before the end.

There is room above the networks on both labels. A small model given the exact positions reaches 0.98 on On
course and 0.32 on Hit. It is a reference, not an upper bound.

**What could mislead:**

- The bullets table is a hard bar. It reads the bullets' exact places from memory, and the networks
  must find them in pixels.
- **The learning rates are weakly chosen,** by the same rule for every network. b's 0.0001 beat 0.0003 by
  0.002 on one run each, while its main runs differ by up to 0.019 on the same games. The rates were
  tried at 825 updates and used for 3,300. b ended with a higher training loss than a (0.23 against
  0.13), so it may be undertrained. In which direction this moves the comparison isn't known.
- b+place against b on Hit (0.88, 0.77 to 0.99) also compares learning rates ten times apart, so it
  says nothing clean about the ship-place target.
- The seeds of a+, c and a+place differ more than the 6% guessed (8%, 10% and 13% of the mean).
- The bootstrap intervals sit higher than the point values, because drawing games again repeats
  moments, which lifts average precision. Ratios suffer less from this.
- On the agents that were trained on, b beats the table, and a only just. That is the second test and
  doesn't open the gate.
- On Zoey's games all networks are weak (0.04 to 0.06; 16 recordings, 100 hit moments).

**Worth running next, as a new plan:** ask only about bullets on course, where there is room and every
stored moment has a label.

- Train on more varied agents, not just on more games of the same ones.
- Size: a moment takes about 48 KB. With 6.0 GB free and a stop at 3.5, about 50,000 moments fit beside
  today's 28,000, or about 80,000 without them. More needs a smaller way to store them.
- Both b and c already fall below 1.15 on this label, so the plan must say what smaller gain would matter.
- Keep the weights, and test a trained b with its attention switched off.

**For a playing agent** this run gives no reason to expect better play from attention, and none to rule it
out. It shows only that b trains on these labels without diverging. Learning from reward wasn't touched.

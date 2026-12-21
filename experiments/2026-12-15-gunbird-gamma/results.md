# gunbird-gamma - how far back PPO passes credit (gamma, GAE lambda, rollout length) and the critic's value clipping, on stack-kick, 20M steps: results

Experiment `2026-12-15-gunbird-gamma`, run on 2026-12-21 at research `14de7fc6bd39` (code id `inputs.src` `a172d51c81f5`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|
| andrychowicz2021matters#C15 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; lambda_reach 190.5, lambda_clear 0.0, criterion: supports if lambda_reach < 75; contradicts if lambda_clear >= 75; otherwise inconclusive |
| andrychowicz2021matters#C16 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; vclip_lo -145.7, vclip_hi 223.9, criterion: supports if vclip_lo > 0; contradicts if vclip_hi < 0; otherwise inconclusive |
| andrychowicz2021matters#C18 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; rollout_lo -6.2, rollout_hi 255.2, criterion: supports if rollout_lo > 0; contradicts if rollout_hi < 0; otherwise inconclusive; the iteration grows four times with the rollout here, so this can't be pinned on the fragments' length |
| andrychowicz2021matters#C21 | inconclusive | exploratory run (--exploratory); by the plan: inconclusive; gamma_clear 0.0, gamma_reach 263.6, criterion: supports if gamma_clear >= 50; contradicts if gamma_reach < 75; otherwise inconclusive |

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| C-seed1.10M.distance_mean | 2151 | frames | 100 | [2109, 2190] at 0.95 |
| C-seed1.10M.boss_points | 2.076e+04 | points | 100 | [1.918e+04, 2.229e+04] at 0.95 |
| C-seed1.10M.ships_at_boss | 2.42 | ships | 100 |  |
| C-seed1.10M.first_ship_at_boss | 48 | games | 100 |  |
| C-seed1.10M.clears | 0 | games | 100 |  |
| C-seed1.10M.boss_steps_later | 164.5 | steps | 100 |  |
| C-seed1.10M.p_after_loss | 0.4048 | 1 | 100 |  |
| C-seed1.10M.second_takes_p | 0.3333 | 1 | 100 |  |
| C-seed1.10M.power_at_boss | 1.85 | levels | 100 |  |
| C-seed1.10M.boss_share_at_0 | 0.3898 | 1 | 100 |  |
| C-seed1.10M.bomb_delay | 5.874 | steps | 100 |  |
| C-seed1.10M.score_mean | 4.917e+04 | points | 100 |  |
| C-seed1.20M.distance_mean | 2288 | frames | 100 | [2261, 2310] at 0.95 |
| C-seed1.20M.boss_points | 2.782e+04 | points | 100 | [2.687e+04, 2.866e+04] at 0.95 |
| C-seed1.20M.ships_at_boss | 2.89 | ships | 100 |  |
| C-seed1.20M.first_ship_at_boss | 90 | games | 100 |  |
| C-seed1.20M.clears | 0 | games | 100 |  |
| C-seed1.20M.boss_steps_later | 218.1 | steps | 100 |  |
| C-seed1.20M.p_after_loss | 0.1826 | 1 | 100 |  |
| C-seed1.20M.second_takes_p | 0.1222 | 1 | 100 |  |
| C-seed1.20M.power_at_boss | 2.03 | levels | 100 |  |
| C-seed1.20M.boss_share_at_0 | 0.4367 | 1 | 100 |  |
| C-seed1.20M.bomb_delay | 5.716 | steps | 100 |  |
| C-seed1.20M.score_mean | 5.763e+04 | points | 100 |  |
| V-seed1.10M.distance_mean | 2026 | frames | 100 | [1994, 2053] at 0.95 |
| V-seed1.10M.boss_points | 2.042e+04 | points | 100 | [1.924e+04, 2.156e+04] at 0.95 |
| V-seed1.10M.ships_at_boss | 2.01 | ships | 100 |  |
| V-seed1.10M.first_ship_at_boss | 5 | games | 100 |  |
| V-seed1.10M.clears | 0 | games | 100 |  |
| V-seed1.10M.boss_steps_later | 286.4 | steps | 100 |  |
| V-seed1.10M.p_after_loss | 0.56 | 1 | 100 |  |
| V-seed1.10M.second_takes_p | 0.2 | 1 | 100 |  |
| V-seed1.10M.power_at_boss | 1.62 | levels | 100 |  |
| V-seed1.10M.boss_share_at_0 | 0.4099 | 1 | 100 |  |
| V-seed1.10M.bomb_delay | 4.878 | steps | 100 |  |
| V-seed1.10M.score_mean | 4.884e+04 | points | 100 |  |
| V-seed1.20M.distance_mean | 2026 | frames | 100 | [2014, 2033] at 0.95 |
| V-seed1.20M.boss_points | 2.67e+04 | points | 100 | [2.566e+04, 2.773e+04] at 0.95 |
| V-seed1.20M.ships_at_boss | 1.99 | ships | 100 |  |
| V-seed1.20M.first_ship_at_boss | 0 | games | 100 |  |
| V-seed1.20M.clears | 0 | games | 100 |  |
| V-seed1.20M.boss_steps_later | 367.3 | steps | 100 |  |
| V-seed1.20M.p_after_loss | 0.63 | 1 | 100 |  |
| V-seed1.20M.power_at_boss | 1.92 | levels | 100 |  |
| V-seed1.20M.boss_share_at_0 | 0.3384 | 1 | 100 |  |
| V-seed1.20M.bomb_delay | 5.475 | steps | 100 |  |
| V-seed1.20M.score_mean | 5.655e+04 | points | 100 |  |
| L-seed1.10M.distance_mean | 2029 | frames | 100 | [2004, 2053] at 0.95 |
| L-seed1.10M.boss_points | 1.936e+04 | points | 100 | [1.809e+04, 2.059e+04] at 0.95 |
| L-seed1.10M.ships_at_boss | 2.03 | ships | 100 |  |
| L-seed1.10M.first_ship_at_boss | 7 | games | 100 |  |
| L-seed1.10M.clears | 0 | games | 100 |  |
| L-seed1.10M.boss_steps_later | 176 | steps | 100 |  |
| L-seed1.10M.p_after_loss | 0.5248 | 1 | 100 |  |
| L-seed1.10M.second_takes_p | 0.2857 | 1 | 100 |  |
| L-seed1.10M.power_at_boss | 1.52 | levels | 100 |  |
| L-seed1.10M.boss_share_at_0 | 0.342 | 1 | 100 |  |
| L-seed1.10M.bomb_delay | 4.985 | steps | 100 |  |
| L-seed1.10M.score_mean | 4.701e+04 | points | 100 |  |
| L-seed1.20M.distance_mean | 2068 | frames | 100 | [2042, 2093] at 0.95 |
| L-seed1.20M.boss_points | 2.497e+04 | points | 100 | [2.402e+04, 2.587e+04] at 0.95 |
| L-seed1.20M.ships_at_boss | 2.12 | ships | 100 |  |
| L-seed1.20M.first_ship_at_boss | 15 | games | 100 |  |
| L-seed1.20M.clears | 0 | games | 100 |  |
| L-seed1.20M.boss_steps_later | 313.7 | steps | 100 |  |
| L-seed1.20M.p_after_loss | 0.4826 | 1 | 100 |  |
| L-seed1.20M.second_takes_p | 0.3333 | 1 | 100 |  |
| L-seed1.20M.power_at_boss | 1.68 | levels | 100 |  |
| L-seed1.20M.boss_share_at_0 | 0.4054 | 1 | 100 |  |
| L-seed1.20M.bomb_delay | 5.065 | steps | 100 |  |
| L-seed1.20M.score_mean | 5.399e+04 | points | 100 |  |
| R-seed1.10M.distance_mean | 2261 | frames | 100 | [2240, 2280] at 0.95 |
| R-seed1.10M.boss_points | 2.376e+04 | points | 100 | [2.237e+04, 2.507e+04] at 0.95 |
| R-seed1.10M.ships_at_boss | 2.71 | ships | 100 |  |
| R-seed1.10M.first_ship_at_boss | 72 | games | 100 |  |
| R-seed1.10M.clears | 0 | games | 100 |  |
| R-seed1.10M.boss_steps_later | 200 | steps | 100 |  |
| R-seed1.10M.p_after_loss | 0.1542 | 1 | 100 |  |
| R-seed1.10M.second_takes_p | 0.04167 | 1 | 100 |  |
| R-seed1.10M.power_at_boss | 2 | levels | 100 |  |
| R-seed1.10M.boss_share_at_0 | 0.5281 | 1 | 100 |  |
| R-seed1.10M.bomb_delay | 4.91 | steps | 100 |  |
| R-seed1.10M.score_mean | 5.273e+04 | points | 100 |  |
| R-seed1.20M.distance_mean | 2299 | frames | 100 | [2285, 2311] at 0.95 |
| R-seed1.20M.boss_points | 2.78e+04 | points | 100 | [2.669e+04, 2.881e+04] at 0.95 |
| R-seed1.20M.ships_at_boss | 2.87 | ships | 100 |  |
| R-seed1.20M.first_ship_at_boss | 87 | games | 100 |  |
| R-seed1.20M.clears | 0 | games | 100 |  |
| R-seed1.20M.boss_steps_later | 202.7 | steps | 100 |  |
| R-seed1.20M.p_after_loss | 0.1905 | 1 | 100 |  |
| R-seed1.20M.second_takes_p | 0.1839 | 1 | 100 |  |
| R-seed1.20M.power_at_boss | 2.53 | levels | 100 |  |
| R-seed1.20M.boss_share_at_0 | 0.4425 | 1 | 100 |  |
| R-seed1.20M.bomb_delay | 5.355 | steps | 100 |  |
| R-seed1.20M.score_mean | 5.82e+04 | points | 100 |  |
| LR-seed1.10M.distance_mean | 2200 | frames | 100 | [2164, 2235] at 0.95 |
| LR-seed1.10M.boss_points | 2.285e+04 | points | 100 | [2.154e+04, 2.413e+04] at 0.95 |
| LR-seed1.10M.ships_at_boss | 2.54 | ships | 100 |  |
| LR-seed1.10M.first_ship_at_boss | 59 | games | 100 |  |
| LR-seed1.10M.clears | 0 | games | 100 |  |
| LR-seed1.10M.boss_steps_later | 166.7 | steps | 100 |  |
| LR-seed1.10M.p_after_loss | 0.2536 | 1 | 100 |  |
| LR-seed1.10M.second_takes_p | 0.2373 | 1 | 100 |  |
| LR-seed1.10M.power_at_boss | 2.08 | levels | 100 |  |
| LR-seed1.10M.boss_share_at_0 | 0.4047 | 1 | 100 |  |
| LR-seed1.10M.bomb_delay | 5.427 | steps | 100 |  |
| LR-seed1.10M.score_mean | 5.373e+04 | points | 100 |  |
| LR-seed1.20M.distance_mean | 2284 | frames | 100 | [2263, 2302] at 0.95 |
| LR-seed1.20M.boss_points | 2.767e+04 | points | 100 | [2.667e+04, 2.856e+04] at 0.95 |
| LR-seed1.20M.ships_at_boss | 2.82 | ships | 100 |  |
| LR-seed1.20M.first_ship_at_boss | 82 | games | 100 |  |
| LR-seed1.20M.clears | 0 | games | 100 |  |
| LR-seed1.20M.boss_steps_later | 195.4 | steps | 100 |  |
| LR-seed1.20M.p_after_loss | 0.1296 | 1 | 100 |  |
| LR-seed1.20M.second_takes_p | 0.07317 | 1 | 100 |  |
| LR-seed1.20M.power_at_boss | 2.08 | levels | 100 |  |
| LR-seed1.20M.boss_share_at_0 | 0.4438 | 1 | 100 |  |
| LR-seed1.20M.bomb_delay | 5.342 | steps | 100 |  |
| LR-seed1.20M.score_mean | 5.763e+04 | points | 100 |  |
| GLR-seed1.10M.distance_mean | 2211 | frames | 100 | [2178, 2242] at 0.95 |
| GLR-seed1.10M.boss_points | 2.321e+04 | points | 100 | [2.176e+04, 2.459e+04] at 0.95 |
| GLR-seed1.10M.ships_at_boss | 2.6 | ships | 100 |  |
| GLR-seed1.10M.first_ship_at_boss | 63 | games | 100 |  |
| GLR-seed1.10M.clears | 0 | games | 100 |  |
| GLR-seed1.10M.boss_steps_later | 206.4 | steps | 100 |  |
| GLR-seed1.10M.p_after_loss | 0.1896 | 1 | 100 |  |
| GLR-seed1.10M.second_takes_p | 0.03175 | 1 | 100 |  |
| GLR-seed1.10M.power_at_boss | 2.17 | levels | 100 |  |
| GLR-seed1.10M.boss_share_at_0 | 0.5093 | 1 | 100 |  |
| GLR-seed1.10M.bomb_delay | 7.155 | steps | 100 |  |
| GLR-seed1.10M.score_mean | 5.114e+04 | points | 100 |  |
| GLR-seed1.20M.distance_mean | 2290 | frames | 100 | [2271, 2305] at 0.95 |
| GLR-seed1.20M.boss_points | 2.875e+04 | points | 100 | [2.803e+04, 2.941e+04] at 0.95 |
| GLR-seed1.20M.ships_at_boss | 2.87 | ships | 100 |  |
| GLR-seed1.20M.first_ship_at_boss | 87 | games | 100 |  |
| GLR-seed1.20M.clears | 0 | games | 100 |  |
| GLR-seed1.20M.boss_steps_later | 228.3 | steps | 100 |  |
| GLR-seed1.20M.p_after_loss | 0.1133 | 1 | 100 |  |
| GLR-seed1.20M.second_takes_p | 0.03448 | 1 | 100 |  |
| GLR-seed1.20M.power_at_boss | 2.64 | levels | 100 |  |
| GLR-seed1.20M.boss_share_at_0 | 0.4661 | 1 | 100 |  |
| GLR-seed1.20M.bomb_delay | 6.583 | steps | 100 |  |
| GLR-seed1.20M.score_mean | 5.829e+04 | points | 100 |  |
| C-seed2.10M.distance_mean | 2061 | frames | 100 | [2031, 2089] at 0.95 |
| C-seed2.10M.boss_points | 1.992e+04 | points | 100 | [1.867e+04, 2.114e+04] at 0.95 |
| C-seed2.10M.ships_at_boss | 2.09 | ships | 100 |  |
| C-seed2.10M.first_ship_at_boss | 13 | games | 100 |  |
| C-seed2.10M.clears | 0 | games | 100 |  |
| C-seed2.10M.boss_steps_later | 160 | steps | 100 |  |
| C-seed2.10M.p_after_loss | 0.4631 | 1 | 100 |  |
| C-seed2.10M.second_takes_p | 0.1538 | 1 | 100 |  |
| C-seed2.10M.power_at_boss | 1.66 | levels | 100 |  |
| C-seed2.10M.boss_share_at_0 | 0.3675 | 1 | 100 |  |
| C-seed2.10M.bomb_delay | 5.477 | steps | 100 |  |
| C-seed2.10M.score_mean | 4.852e+04 | points | 100 |  |
| C-seed2.20M.distance_mean | 2257 | frames | 100 | [2225, 2285] at 0.95 |
| C-seed2.20M.boss_points | 2.692e+04 | points | 100 | [2.601e+04, 2.782e+04] at 0.95 |
| C-seed2.20M.ships_at_boss | 2.76 | ships | 100 |  |
| C-seed2.20M.first_ship_at_boss | 78 | games | 100 |  |
| C-seed2.20M.clears | 0 | games | 100 |  |
| C-seed2.20M.boss_steps_later | 195.6 | steps | 100 |  |
| C-seed2.20M.p_after_loss | 0.2019 | 1 | 100 |  |
| C-seed2.20M.second_takes_p | 0.1538 | 1 | 100 |  |
| C-seed2.20M.power_at_boss | 2.34 | levels | 100 |  |
| C-seed2.20M.boss_share_at_0 | 0.4151 | 1 | 100 |  |
| C-seed2.20M.bomb_delay | 5.383 | steps | 100 |  |
| C-seed2.20M.score_mean | 5.651e+04 | points | 100 |  |
| V-seed2.10M.distance_mean | 2256 | frames | 100 | [2226, 2282] at 0.95 |
| V-seed2.10M.boss_points | 2.595e+04 | points | 100 | [2.471e+04, 2.712e+04] at 0.95 |
| V-seed2.10M.ships_at_boss | 2.78 | ships | 100 |  |
| V-seed2.10M.first_ship_at_boss | 79 | games | 100 |  |
| V-seed2.10M.clears | 0 | games | 100 |  |
| V-seed2.10M.boss_steps_later | 165.1 | steps | 100 |  |
| V-seed2.10M.p_after_loss | 0.4424 | 1 | 100 |  |
| V-seed2.10M.second_takes_p | 0.5063 | 1 | 100 |  |
| V-seed2.10M.power_at_boss | 2.26 | levels | 100 |  |
| V-seed2.10M.boss_share_at_0 | 0.3398 | 1 | 100 |  |
| V-seed2.10M.bomb_delay | 5.959 | steps | 100 |  |
| V-seed2.10M.score_mean | 5.519e+04 | points | 100 |  |
| V-seed2.20M.distance_mean | 2312 | frames | 100 | [2295, 2322] at 0.95 |
| V-seed2.20M.boss_points | 2.927e+04 | points | 100 | [2.857e+04, 2.993e+04] at 0.95 |
| V-seed2.20M.ships_at_boss | 2.96 | ships | 100 |  |
| V-seed2.20M.first_ship_at_boss | 96 | games | 100 |  |
| V-seed2.20M.clears | 0 | games | 100 |  |
| V-seed2.20M.boss_steps_later | 190.8 | steps | 100 |  |
| V-seed2.20M.p_after_loss | 0.4667 | 1 | 100 |  |
| V-seed2.20M.second_takes_p | 0.5521 | 1 | 100 |  |
| V-seed2.20M.power_at_boss | 2.16 | levels | 100 |  |
| V-seed2.20M.boss_share_at_0 | 0.2943 | 1 | 100 |  |
| V-seed2.20M.bomb_delay | 6.091 | steps | 100 |  |
| V-seed2.20M.score_mean | 5.98e+04 | points | 100 |  |
| L-seed2.10M.distance_mean | 1969 | frames | 100 | [1926, 2007] at 0.95 |
| L-seed2.10M.boss_points | 1.858e+04 | points | 100 | [1.725e+04, 1.987e+04] at 0.95 |
| L-seed2.10M.ships_at_boss | 1.9 | ships | 100 |  |
| L-seed2.10M.first_ship_at_boss | 3 | games | 100 |  |
| L-seed2.10M.clears | 0 | games | 100 |  |
| L-seed2.10M.boss_steps_later | 196.6 | steps | 100 |  |
| L-seed2.10M.p_after_loss | 0.5248 | 1 | 100 |  |
| L-seed2.10M.second_takes_p | 0 | 1 | 100 |  |
| L-seed2.10M.power_at_boss | 1.54 | levels | 100 |  |
| L-seed2.10M.boss_share_at_0 | 0.3748 | 1 | 100 |  |
| L-seed2.10M.bomb_delay | 6.307 | steps | 100 |  |
| L-seed2.10M.score_mean | 4.663e+04 | points | 100 |  |
| L-seed2.20M.distance_mean | 2035 | frames | 100 | [2034, 2037] at 0.95 |
| L-seed2.20M.boss_points | 2.43e+04 | points | 100 | [2.345e+04, 2.513e+04] at 0.95 |
| L-seed2.20M.ships_at_boss | 2 | ships | 100 |  |
| L-seed2.20M.first_ship_at_boss | 0 | games | 100 |  |
| L-seed2.20M.clears | 0 | games | 100 |  |
| L-seed2.20M.boss_steps_later | 262.2 | steps | 100 |  |
| L-seed2.20M.p_after_loss | 0.505 | 1 | 100 |  |
| L-seed2.20M.power_at_boss | 1.76 | levels | 100 |  |
| L-seed2.20M.boss_share_at_0 | 0.3813 | 1 | 100 |  |
| L-seed2.20M.bomb_delay | 4.88 | steps | 100 |  |
| L-seed2.20M.score_mean | 5.388e+04 | points | 100 |  |
| R-seed2.10M.distance_mean | 2218 | frames | 100 | [2186, 2247] at 0.95 |
| R-seed2.10M.boss_points | 2.403e+04 | points | 100 | [2.287e+04, 2.513e+04] at 0.95 |
| R-seed2.10M.ships_at_boss | 2.63 | ships | 100 |  |
| R-seed2.10M.first_ship_at_boss | 64 | games | 100 |  |
| R-seed2.10M.clears | 0 | games | 100 |  |
| R-seed2.10M.boss_steps_later | 160.1 | steps | 100 |  |
| R-seed2.10M.p_after_loss | 0.1827 | 1 | 100 |  |
| R-seed2.10M.second_takes_p | 0.04688 | 1 | 100 |  |
| R-seed2.10M.power_at_boss | 2.24 | levels | 100 |  |
| R-seed2.10M.boss_share_at_0 | 0.4433 | 1 | 100 |  |
| R-seed2.10M.bomb_delay | 5.56 | steps | 100 |  |
| R-seed2.10M.score_mean | 5.282e+04 | points | 100 |  |
| R-seed2.20M.distance_mean | 2290 | frames | 100 | [2262, 2311] at 0.95 |
| R-seed2.20M.boss_points | 2.914e+04 | points | 100 | [2.825e+04, 2.991e+04] at 0.95 |
| R-seed2.20M.ships_at_boss | 2.89 | ships | 100 |  |
| R-seed2.20M.first_ship_at_boss | 90 | games | 100 |  |
| R-seed2.20M.clears | 0 | games | 100 |  |
| R-seed2.20M.boss_steps_later | 196.5 | steps | 100 |  |
| R-seed2.20M.p_after_loss | 0.07177 | 1 | 100 |  |
| R-seed2.20M.second_takes_p | 0.01111 | 1 | 100 |  |
| R-seed2.20M.power_at_boss | 2.41 | levels | 100 |  |
| R-seed2.20M.boss_share_at_0 | 0.4674 | 1 | 100 |  |
| R-seed2.20M.bomb_delay | 5.515 | steps | 100 |  |
| R-seed2.20M.score_mean | 5.882e+04 | points | 100 |  |
| LR-seed2.10M.distance_mean | 2124 | frames | 100 | [2082, 2162] at 0.95 |
| LR-seed2.10M.boss_points | 1.921e+04 | points | 100 | [1.786e+04, 2.052e+04] at 0.95 |
| LR-seed2.10M.ships_at_boss | 2.34 | ships | 100 |  |
| LR-seed2.10M.first_ship_at_boss | 38 | games | 100 |  |
| LR-seed2.10M.clears | 0 | games | 100 |  |
| LR-seed2.10M.boss_steps_later | 163.9 | steps | 100 |  |
| LR-seed2.10M.p_after_loss | 0.3107 | 1 | 100 |  |
| LR-seed2.10M.second_takes_p | 0.1579 | 1 | 100 |  |
| LR-seed2.10M.power_at_boss | 2.06 | levels | 100 |  |
| LR-seed2.10M.boss_share_at_0 | 0.3861 | 1 | 100 |  |
| LR-seed2.10M.bomb_delay | 5.58 | steps | 100 |  |
| LR-seed2.10M.score_mean | 4.718e+04 | points | 100 |  |
| LR-seed2.20M.distance_mean | 2211 | frames | 100 | [2166, 2251] at 0.95 |
| LR-seed2.20M.boss_points | 2.638e+04 | points | 100 | [2.518e+04, 2.751e+04] at 0.95 |
| LR-seed2.20M.ships_at_boss | 2.66 | ships | 100 |  |
| LR-seed2.20M.first_ship_at_boss | 70 | games | 100 |  |
| LR-seed2.20M.clears | 0 | games | 100 |  |
| LR-seed2.20M.boss_steps_later | 199.9 | steps | 100 |  |
| LR-seed2.20M.p_after_loss | 0.3498 | 1 | 100 |  |
| LR-seed2.20M.second_takes_p | 0.4143 | 1 | 100 |  |
| LR-seed2.20M.power_at_boss | 2.46 | levels | 100 |  |
| LR-seed2.20M.boss_share_at_0 | 0.3514 | 1 | 100 |  |
| LR-seed2.20M.bomb_delay | 5.47 | steps | 100 |  |
| LR-seed2.20M.score_mean | 5.498e+04 | points | 100 |  |
| GLR-seed2.10M.distance_mean | 1915 | frames | 100 | [1864, 1962] at 0.95 |
| GLR-seed2.10M.boss_points | 1.745e+04 | points | 100 | [1.597e+04, 1.888e+04] at 0.95 |
| GLR-seed2.10M.ships_at_boss | 1.888 | ships | 100 |  |
| GLR-seed2.10M.first_ship_at_boss | 4 | games | 100 |  |
| GLR-seed2.10M.clears | 0 | games | 100 |  |
| GLR-seed2.10M.boss_steps_later | 163.1 | steps | 100 |  |
| GLR-seed2.10M.p_after_loss | 0.4826 | 1 | 100 |  |
| GLR-seed2.10M.second_takes_p | 0 | 1 | 100 |  |
| GLR-seed2.10M.power_at_boss | 1.684 | levels | 100 |  |
| GLR-seed2.10M.boss_share_at_0 | 0.3266 | 1 | 100 |  |
| GLR-seed2.10M.bomb_delay | 4.76 | steps | 100 |  |
| GLR-seed2.10M.score_mean | 4.432e+04 | points | 100 |  |
| GLR-seed2.20M.distance_mean | 2033 | frames | 100 | [2011, 2057] at 0.95 |
| GLR-seed2.20M.boss_points | 2.464e+04 | points | 100 | [2.359e+04, 2.561e+04] at 0.95 |
| GLR-seed2.20M.ships_at_boss | 2.13 | ships | 100 |  |
| GLR-seed2.20M.first_ship_at_boss | 13 | games | 100 |  |
| GLR-seed2.20M.clears | 0 | games | 100 |  |
| GLR-seed2.20M.boss_steps_later | 244.1 | steps | 100 |  |
| GLR-seed2.20M.p_after_loss | 0.4428 | 1 | 100 |  |
| GLR-seed2.20M.second_takes_p | 0 | 1 | 100 |  |
| GLR-seed2.20M.power_at_boss | 1.8 | levels | 100 |  |
| GLR-seed2.20M.boss_share_at_0 | 0.3786 | 1 | 100 |  |
| GLR-seed2.20M.bomb_delay | 5.909 | steps | 100 |  |
| GLR-seed2.20M.score_mean | 5.304e+04 | points | 100 |  |
| C-seed3.10M.distance_mean | 2014 | frames | 100 | [1979, 2045] at 0.95 |
| C-seed3.10M.boss_points | 1.866e+04 | points | 100 | [1.743e+04, 1.992e+04] at 0.95 |
| C-seed3.10M.ships_at_boss | 1.97 | ships | 100 |  |
| C-seed3.10M.first_ship_at_boss | 6 | games | 100 |  |
| C-seed3.10M.clears | 0 | games | 100 |  |
| C-seed3.10M.boss_steps_later | 159 | steps | 100 |  |
| C-seed3.10M.p_after_loss | 0.4039 | 1 | 100 |  |
| C-seed3.10M.second_takes_p | 0.1667 | 1 | 100 |  |
| C-seed3.10M.power_at_boss | 1.25 | levels | 100 |  |
| C-seed3.10M.boss_share_at_0 | 0.3702 | 1 | 100 |  |
| C-seed3.10M.bomb_delay | 6.136 | steps | 100 |  |
| C-seed3.10M.score_mean | 4.688e+04 | points | 100 |  |
| C-seed3.20M.distance_mean | 2293 | frames | 100 | [2269, 2312] at 0.95 |
| C-seed3.20M.boss_points | 2.821e+04 | points | 100 | [2.729e+04, 2.903e+04] at 0.95 |
| C-seed3.20M.ships_at_boss | 2.9 | ships | 100 |  |
| C-seed3.20M.first_ship_at_boss | 92 | games | 100 |  |
| C-seed3.20M.clears | 0 | games | 100 |  |
| C-seed3.20M.boss_steps_later | 228.9 | steps | 100 |  |
| C-seed3.20M.p_after_loss | 0.09756 | 1 | 100 |  |
| C-seed3.20M.second_takes_p | 0.08696 | 1 | 100 |  |
| C-seed3.20M.power_at_boss | 2.71 | levels | 100 |  |
| C-seed3.20M.boss_share_at_0 | 0.5002 | 1 | 100 |  |
| C-seed3.20M.bomb_delay | 5.617 | steps | 100 |  |
| C-seed3.20M.score_mean | 5.841e+04 | points | 100 |  |
| V-seed3.10M.distance_mean | 2061 | frames | 100 | [2039, 2084] at 0.95 |
| V-seed3.10M.boss_points | 2.09e+04 | points | 100 | [1.97e+04, 2.208e+04] at 0.95 |
| V-seed3.10M.ships_at_boss | 2.1 | ships | 100 |  |
| V-seed3.10M.first_ship_at_boss | 12 | games | 100 |  |
| V-seed3.10M.clears | 0 | games | 100 |  |
| V-seed3.10M.boss_steps_later | 199.3 | steps | 100 |  |
| V-seed3.10M.p_after_loss | 0.3614 | 1 | 100 |  |
| V-seed3.10M.second_takes_p | 0 | 1 | 100 |  |
| V-seed3.10M.power_at_boss | 1.65 | levels | 100 |  |
| V-seed3.10M.boss_share_at_0 | 0.3797 | 1 | 100 |  |
| V-seed3.10M.bomb_delay | 6.605 | steps | 100 |  |
| V-seed3.10M.score_mean | 4.948e+04 | points | 100 |  |
| V-seed3.20M.distance_mean | 2108 | frames | 100 | [2080, 2136] at 0.95 |
| V-seed3.20M.boss_points | 2.57e+04 | points | 100 | [2.469e+04, 2.667e+04] at 0.95 |
| V-seed3.20M.ships_at_boss | 2.23 | ships | 100 |  |
| V-seed3.20M.first_ship_at_boss | 24 | games | 100 |  |
| V-seed3.20M.clears | 0 | games | 100 |  |
| V-seed3.20M.boss_steps_later | 336.5 | steps | 100 |  |
| V-seed3.20M.p_after_loss | 0.3382 | 1 | 100 |  |
| V-seed3.20M.second_takes_p | 0.04167 | 1 | 100 |  |
| V-seed3.20M.power_at_boss | 1.62 | levels | 100 |  |
| V-seed3.20M.boss_share_at_0 | 0.4813 | 1 | 100 |  |
| V-seed3.20M.bomb_delay | 6.192 | steps | 100 |  |
| V-seed3.20M.score_mean | 5.497e+04 | points | 100 |  |
| L-seed3.10M.distance_mean | 2041 | frames | 100 | [2021, 2059] at 0.95 |
| L-seed3.10M.boss_points | 1.796e+04 | points | 100 | [1.694e+04, 1.896e+04] at 0.95 |
| L-seed3.10M.ships_at_boss | 2.03 | ships | 100 |  |
| L-seed3.10M.first_ship_at_boss | 5 | games | 100 |  |
| L-seed3.10M.clears | 0 | games | 100 |  |
| L-seed3.10M.boss_steps_later | 194.5 | steps | 100 |  |
| L-seed3.10M.p_after_loss | 0.46 | 1 | 100 |  |
| L-seed3.10M.second_takes_p | 0 | 1 | 100 |  |
| L-seed3.10M.power_at_boss | 1.58 | levels | 100 |  |
| L-seed3.10M.boss_share_at_0 | 0.4147 | 1 | 100 |  |
| L-seed3.10M.bomb_delay | 5.795 | steps | 100 |  |
| L-seed3.10M.score_mean | 4.591e+04 | points | 100 |  |
| L-seed3.20M.distance_mean | 2031 | frames | 100 | [2015, 2041] at 0.95 |
| L-seed3.20M.boss_points | 2.22e+04 | points | 100 | [2.111e+04, 2.328e+04] at 0.95 |
| L-seed3.20M.ships_at_boss | 1.99 | ships | 100 |  |
| L-seed3.20M.first_ship_at_boss | 0 | games | 100 |  |
| L-seed3.20M.clears | 0 | games | 100 |  |
| L-seed3.20M.boss_steps_later | 288.5 | steps | 100 |  |
| L-seed3.20M.p_after_loss | 0.5051 | 1 | 100 |  |
| L-seed3.20M.power_at_boss | 1.64 | levels | 100 |  |
| L-seed3.20M.boss_share_at_0 | 0.454 | 1 | 100 |  |
| L-seed3.20M.bomb_delay | 6.212 | steps | 100 |  |
| L-seed3.20M.score_mean | 5.136e+04 | points | 100 |  |
| R-seed3.10M.distance_mean | 2018 | frames | 100 | [1978, 2053] at 0.95 |
| R-seed3.10M.boss_points | 2.013e+04 | points | 100 | [1.888e+04, 2.139e+04] at 0.95 |
| R-seed3.10M.ships_at_boss | 2.02 | ships | 100 |  |
| R-seed3.10M.first_ship_at_boss | 9 | games | 100 |  |
| R-seed3.10M.clears | 0 | games | 100 |  |
| R-seed3.10M.boss_steps_later | 206.2 | steps | 100 |  |
| R-seed3.10M.p_after_loss | 0.3971 | 1 | 100 |  |
| R-seed3.10M.second_takes_p | 0 | 1 | 100 |  |
| R-seed3.10M.power_at_boss | 1.475 | levels | 100 |  |
| R-seed3.10M.boss_share_at_0 | 0.4135 | 1 | 100 |  |
| R-seed3.10M.bomb_delay | 6.533 | steps | 100 |  |
| R-seed3.10M.score_mean | 4.837e+04 | points | 100 |  |
| R-seed3.20M.distance_mean | 2065 | frames | 100 | [2043, 2088] at 0.95 |
| R-seed3.20M.boss_points | 2.503e+04 | points | 100 | [2.397e+04, 2.604e+04] at 0.95 |
| R-seed3.20M.ships_at_boss | 2.12 | ships | 100 |  |
| R-seed3.20M.first_ship_at_boss | 14 | games | 100 |  |
| R-seed3.20M.clears | 0 | games | 100 |  |
| R-seed3.20M.boss_steps_later | 237.7 | steps | 100 |  |
| R-seed3.20M.p_after_loss | 0.5147 | 1 | 100 |  |
| R-seed3.20M.second_takes_p | 0.1429 | 1 | 100 |  |
| R-seed3.20M.power_at_boss | 1.83 | levels | 100 |  |
| R-seed3.20M.boss_share_at_0 | 0.3532 | 1 | 100 |  |
| R-seed3.20M.bomb_delay | 5.578 | steps | 100 |  |
| R-seed3.20M.score_mean | 5.452e+04 | points | 100 |  |
| LR-seed3.10M.distance_mean | 2190 | frames | 100 | [2139, 2235] at 0.95 |
| LR-seed3.10M.boss_points | 2.18e+04 | points | 100 | [2.041e+04, 2.311e+04] at 0.95 |
| LR-seed3.10M.ships_at_boss | 2.59 | ships | 100 |  |
| LR-seed3.10M.first_ship_at_boss | 66 | games | 100 |  |
| LR-seed3.10M.clears | 0 | games | 100 |  |
| LR-seed3.10M.boss_steps_later | 170.1 | steps | 100 |  |
| LR-seed3.10M.p_after_loss | 0.1952 | 1 | 100 |  |
| LR-seed3.10M.second_takes_p | 0.0303 | 1 | 100 |  |
| LR-seed3.10M.power_at_boss | 2.17 | levels | 100 |  |
| LR-seed3.10M.boss_share_at_0 | 0.4629 | 1 | 100 |  |
| LR-seed3.10M.bomb_delay | 5.595 | steps | 100 |  |
| LR-seed3.10M.score_mean | 5.002e+04 | points | 100 |  |
| LR-seed3.20M.distance_mean | 2275 | frames | 100 | [2245, 2299] at 0.95 |
| LR-seed3.20M.boss_points | 2.731e+04 | points | 100 | [2.62e+04, 2.828e+04] at 0.95 |
| LR-seed3.20M.ships_at_boss | 2.84 | ships | 100 |  |
| LR-seed3.20M.first_ship_at_boss | 86 | games | 100 |  |
| LR-seed3.20M.clears | 0 | games | 100 |  |
| LR-seed3.20M.boss_steps_later | 208.6 | steps | 100 |  |
| LR-seed3.20M.p_after_loss | 0.1268 | 1 | 100 |  |
| LR-seed3.20M.second_takes_p | 0.1047 | 1 | 100 |  |
| LR-seed3.20M.power_at_boss | 2.51 | levels | 100 |  |
| LR-seed3.20M.boss_share_at_0 | 0.4806 | 1 | 100 |  |
| LR-seed3.20M.bomb_delay | 4.673 | steps | 100 |  |
| LR-seed3.20M.score_mean | 5.699e+04 | points | 100 |  |
| GLR-seed3.10M.distance_mean | 2152 | frames | 100 | [2110, 2189] at 0.95 |
| GLR-seed3.10M.boss_points | 2.169e+04 | points | 100 | [2.031e+04, 2.304e+04] at 0.95 |
| GLR-seed3.10M.ships_at_boss | 2.38 | ships | 100 |  |
| GLR-seed3.10M.first_ship_at_boss | 44 | games | 100 |  |
| GLR-seed3.10M.clears | 0 | games | 100 |  |
| GLR-seed3.10M.boss_steps_later | 250.4 | steps | 100 |  |
| GLR-seed3.10M.p_after_loss | 0.3938 | 1 | 100 |  |
| GLR-seed3.10M.second_takes_p | 0.02273 | 1 | 100 |  |
| GLR-seed3.10M.power_at_boss | 2.27 | levels | 100 |  |
| GLR-seed3.10M.boss_share_at_0 | 0.4236 | 1 | 100 |  |
| GLR-seed3.10M.bomb_delay | 5.384 | steps | 100 |  |
| GLR-seed3.10M.score_mean | 5.204e+04 | points | 100 |  |
| GLR-seed3.20M.distance_mean | 2263 | frames | 100 | [2237, 2286] at 0.95 |
| GLR-seed3.20M.boss_points | 2.578e+04 | points | 100 | [2.485e+04, 2.666e+04] at 0.95 |
| GLR-seed3.20M.ships_at_boss | 2.78 | ships | 100 |  |
| GLR-seed3.20M.first_ship_at_boss | 79 | games | 100 |  |
| GLR-seed3.20M.clears | 0 | games | 100 |  |
| GLR-seed3.20M.boss_steps_later | 259.8 | steps | 100 |  |
| GLR-seed3.20M.p_after_loss | 0.1667 | 1 | 100 |  |
| GLR-seed3.20M.second_takes_p | 0.1139 | 1 | 100 |  |
| GLR-seed3.20M.power_at_boss | 2.37 | levels | 100 |  |
| GLR-seed3.20M.boss_share_at_0 | 0.5003 | 1 | 100 |  |
| GLR-seed3.20M.bomb_delay | 5.69 | steps | 100 |  |
| GLR-seed3.20M.score_mean | 5.664e+04 | points | 100 |  |
| C.10M.distance_mean | 2075 | frames | 3 |  |
| C.10M.boss_points | 1.978e+04 | points | 3 |  |
| C.10M.ships_at_boss | 2.16 | ships | 3 |  |
| C.10M.first_ship_at_boss | 22.33 | games | 3 |  |
| C.10M.clears | 0 | games | 3 |  |
| C.10M.boss_steps_later | 161.2 | steps | 3 |  |
| C.10M.p_after_loss | 0.4239 | 1 | 3 |  |
| C.10M.second_takes_p | 0.2179 | 1 | 3 |  |
| C.10M.power_at_boss | 1.587 | levels | 3 |  |
| C.10M.boss_share_at_0 | 0.3758 | 1 | 3 |  |
| C.10M.bomb_delay | 5.829 | steps | 3 |  |
| C.10M.score_mean | 4.819e+04 | points | 3 |  |
| C.20M.distance_mean | 2279 | frames | 3 |  |
| C.20M.boss_points | 2.765e+04 | points | 3 |  |
| C.20M.ships_at_boss | 2.85 | ships | 3 |  |
| C.20M.first_ship_at_boss | 86.67 | games | 3 |  |
| C.20M.clears | 0 | games | 3 |  |
| C.20M.boss_steps_later | 214.2 | steps | 3 |  |
| C.20M.p_after_loss | 0.1607 | 1 | 3 |  |
| C.20M.second_takes_p | 0.121 | 1 | 3 |  |
| C.20M.power_at_boss | 2.36 | levels | 3 |  |
| C.20M.boss_share_at_0 | 0.4507 | 1 | 3 |  |
| C.20M.bomb_delay | 5.572 | steps | 3 |  |
| C.20M.score_mean | 5.752e+04 | points | 3 |  |
| V.10M.distance_mean | 2114 | frames | 3 |  |
| V.10M.boss_points | 2.242e+04 | points | 3 |  |
| V.10M.ships_at_boss | 2.297 | ships | 3 |  |
| V.10M.first_ship_at_boss | 32 | games | 3 |  |
| V.10M.clears | 0 | games | 3 |  |
| V.10M.boss_steps_later | 216.9 | steps | 3 |  |
| V.10M.p_after_loss | 0.4546 | 1 | 3 |  |
| V.10M.second_takes_p | 0.2354 | 1 | 3 |  |
| V.10M.power_at_boss | 1.843 | levels | 3 |  |
| V.10M.boss_share_at_0 | 0.3765 | 1 | 3 |  |
| V.10M.bomb_delay | 5.814 | steps | 3 |  |
| V.10M.score_mean | 5.117e+04 | points | 3 |  |
| V.20M.distance_mean | 2149 | frames | 3 |  |
| V.20M.boss_points | 2.723e+04 | points | 3 |  |
| V.20M.ships_at_boss | 2.393 | ships | 3 |  |
| V.20M.first_ship_at_boss | 40 | games | 3 |  |
| V.20M.clears | 0 | games | 3 |  |
| V.20M.boss_steps_later | 298.2 | steps | 3 |  |
| V.20M.p_after_loss | 0.4783 | 1 | 3 |  |
| V.20M.power_at_boss | 1.9 | levels | 3 |  |
| V.20M.boss_share_at_0 | 0.3714 | 1 | 3 |  |
| V.20M.bomb_delay | 5.919 | steps | 3 |  |
| V.20M.score_mean | 5.711e+04 | points | 3 |  |
| L.10M.distance_mean | 2013 | frames | 3 |  |
| L.10M.boss_points | 1.863e+04 | points | 3 |  |
| L.10M.ships_at_boss | 1.987 | ships | 3 |  |
| L.10M.first_ship_at_boss | 5 | games | 3 |  |
| L.10M.clears | 0 | games | 3 |  |
| L.10M.boss_steps_later | 189 | steps | 3 |  |
| L.10M.p_after_loss | 0.5032 | 1 | 3 |  |
| L.10M.second_takes_p | 0.09524 | 1 | 3 |  |
| L.10M.power_at_boss | 1.547 | levels | 3 |  |
| L.10M.boss_share_at_0 | 0.3772 | 1 | 3 |  |
| L.10M.bomb_delay | 5.695 | steps | 3 |  |
| L.10M.score_mean | 4.652e+04 | points | 3 |  |
| L.20M.distance_mean | 2044 | frames | 3 |  |
| L.20M.boss_points | 2.382e+04 | points | 3 |  |
| L.20M.ships_at_boss | 2.037 | ships | 3 |  |
| L.20M.first_ship_at_boss | 5 | games | 3 |  |
| L.20M.clears | 0 | games | 3 |  |
| L.20M.boss_steps_later | 288.1 | steps | 3 |  |
| L.20M.p_after_loss | 0.4975 | 1 | 3 |  |
| L.20M.power_at_boss | 1.693 | levels | 3 |  |
| L.20M.boss_share_at_0 | 0.4136 | 1 | 3 |  |
| L.20M.bomb_delay | 5.386 | steps | 3 |  |
| L.20M.score_mean | 5.308e+04 | points | 3 |  |
| R.10M.distance_mean | 2166 | frames | 3 |  |
| R.10M.boss_points | 2.264e+04 | points | 3 |  |
| R.10M.ships_at_boss | 2.453 | ships | 3 |  |
| R.10M.first_ship_at_boss | 48.33 | games | 3 |  |
| R.10M.clears | 0 | games | 3 |  |
| R.10M.boss_steps_later | 188.8 | steps | 3 |  |
| R.10M.p_after_loss | 0.2447 | 1 | 3 |  |
| R.10M.second_takes_p | 0.02951 | 1 | 3 |  |
| R.10M.power_at_boss | 1.905 | levels | 3 |  |
| R.10M.boss_share_at_0 | 0.4616 | 1 | 3 |  |
| R.10M.bomb_delay | 5.668 | steps | 3 |  |
| R.10M.score_mean | 5.13e+04 | points | 3 |  |
| R.20M.distance_mean | 2218 | frames | 3 |  |
| R.20M.boss_points | 2.732e+04 | points | 3 |  |
| R.20M.ships_at_boss | 2.627 | ships | 3 |  |
| R.20M.first_ship_at_boss | 63.67 | games | 3 |  |
| R.20M.clears | 0 | games | 3 |  |
| R.20M.boss_steps_later | 212.3 | steps | 3 |  |
| R.20M.p_after_loss | 0.259 | 1 | 3 |  |
| R.20M.second_takes_p | 0.1126 | 1 | 3 |  |
| R.20M.power_at_boss | 2.257 | levels | 3 |  |
| R.20M.boss_share_at_0 | 0.421 | 1 | 3 |  |
| R.20M.bomb_delay | 5.483 | steps | 3 |  |
| R.20M.score_mean | 5.718e+04 | points | 3 |  |
| LR.10M.distance_mean | 2171 | frames | 3 |  |
| LR.10M.boss_points | 2.129e+04 | points | 3 |  |
| LR.10M.ships_at_boss | 2.49 | ships | 3 |  |
| LR.10M.first_ship_at_boss | 54.33 | games | 3 |  |
| LR.10M.clears | 0 | games | 3 |  |
| LR.10M.boss_steps_later | 166.9 | steps | 3 |  |
| LR.10M.p_after_loss | 0.2532 | 1 | 3 |  |
| LR.10M.second_takes_p | 0.1418 | 1 | 3 |  |
| LR.10M.power_at_boss | 2.103 | levels | 3 |  |
| LR.10M.boss_share_at_0 | 0.4179 | 1 | 3 |  |
| LR.10M.bomb_delay | 5.534 | steps | 3 |  |
| LR.10M.score_mean | 5.031e+04 | points | 3 |  |
| LR.20M.distance_mean | 2257 | frames | 3 |  |
| LR.20M.boss_points | 2.712e+04 | points | 3 |  |
| LR.20M.ships_at_boss | 2.773 | ships | 3 |  |
| LR.20M.first_ship_at_boss | 79.33 | games | 3 |  |
| LR.20M.clears | 0 | games | 3 |  |
| LR.20M.boss_steps_later | 201.3 | steps | 3 |  |
| LR.20M.p_after_loss | 0.2021 | 1 | 3 |  |
| LR.20M.second_takes_p | 0.1974 | 1 | 3 |  |
| LR.20M.power_at_boss | 2.35 | levels | 3 |  |
| LR.20M.boss_share_at_0 | 0.4252 | 1 | 3 |  |
| LR.20M.bomb_delay | 5.162 | steps | 3 |  |
| LR.20M.score_mean | 5.653e+04 | points | 3 |  |
| GLR.10M.distance_mean | 2093 | frames | 3 |  |
| GLR.10M.boss_points | 2.078e+04 | points | 3 |  |
| GLR.10M.ships_at_boss | 2.289 | ships | 3 |  |
| GLR.10M.first_ship_at_boss | 37 | games | 3 |  |
| GLR.10M.clears | 0 | games | 3 |  |
| GLR.10M.boss_steps_later | 206.6 | steps | 3 |  |
| GLR.10M.p_after_loss | 0.3553 | 1 | 3 |  |
| GLR.10M.second_takes_p | 0.01816 | 1 | 3 |  |
| GLR.10M.power_at_boss | 2.041 | levels | 3 |  |
| GLR.10M.boss_share_at_0 | 0.4199 | 1 | 3 |  |
| GLR.10M.bomb_delay | 5.766 | steps | 3 |  |
| GLR.10M.score_mean | 4.917e+04 | points | 3 |  |
| GLR.20M.distance_mean | 2195 | frames | 3 |  |
| GLR.20M.boss_points | 2.639e+04 | points | 3 |  |
| GLR.20M.ships_at_boss | 2.593 | ships | 3 |  |
| GLR.20M.first_ship_at_boss | 59.67 | games | 3 |  |
| GLR.20M.clears | 0 | games | 3 |  |
| GLR.20M.boss_steps_later | 244.1 | steps | 3 |  |
| GLR.20M.p_after_loss | 0.2409 | 1 | 3 |  |
| GLR.20M.second_takes_p | 0.04947 | 1 | 3 |  |
| GLR.20M.power_at_boss | 2.27 | levels | 3 |  |
| GLR.20M.boss_share_at_0 | 0.4484 | 1 | 3 |  |
| GLR.20M.bomb_delay | 6.061 | steps | 3 |  |
| GLR.20M.score_mean | 5.599e+04 | points | 3 |  |
| lambda_lo | -179.1 | frames | 18 |  |
| lambda_hi | 190.5 | frames | 18 |  |
| lambda_clear | 0 | frames | 18 |  |
| lambda_reach | 190.5 | frames | 18 |  |
| rollout_lo | -6.208 | frames | 18 |  |
| rollout_hi | 255.2 | frames | 18 |  |
| rollout_clear | 0 | frames | 18 |  |
| rollout_reach | 255.2 | frames | 18 |  |
| gamma_lo | -263.6 | frames | 18 |  |
| gamma_hi | 106 | frames | 18 |  |
| gamma_clear | 0 | frames | 18 |  |
| gamma_reach | 263.6 | frames | 18 |  |
| vclip_lo | -145.7 | frames | 18 |  |
| vclip_hi | 223.9 | frames | 18 |  |
| vclip_clear | 0 | frames | 18 |  |
| vclip_reach | 223.9 | frames | 18 |  |
| seed_spread.distance | 103.9 | frames | 18 |  |
| seed_correlation.distance | -0.05667 | 1 | 18 |  |
| effect.lambda.distance | 5.707 | frames | 18 | [-179.1, 190.5] at 0.95 |
| effect.rollout.distance | 124.5 | frames | 18 | [-6.208, 255.2] at 0.95 |
| effect.gamma.distance | -78.78 | frames | 18 | [-263.6, 106] at 0.95 |
| effect.vclip.distance | 39.1 | frames | 18 | [-145.7, 223.9] at 0.95 |
| effect.lambda_both.distance | -28.42 | frames | 18 | [-159.1, 102.3] at 0.95 |
| effect.lambda_128.distance | -62.55 | frames | 18 | [-247.4, 122.3] at 0.95 |
| effect.interaction.distance | 68.25 | frames | 18 | [-193.1, 329.6] at 0.95 |
| seed_spread.boss_points | 1594 | points | 18 |  |
| seed_correlation.boss_points | 0.1066 | 1 | 18 |  |
| effect.lambda.boss_points | -202.7 | points | 18 | [-3038, 2633] at 0.95 |
| effect.rollout.boss_points | 1485 | points | 18 | [-520.2, 3490] at 0.95 |
| effect.gamma.boss_points | -733.3 | points | 18 | [-3569, 2102] at 0.95 |
| effect.vclip.boss_points | -424 | points | 18 | [-3259, 2411] at 0.95 |
| effect.lambda_both.boss_points | -2015 | points | 18 | [-4020, -9.77] at 0.95 |
| effect.lambda_128.boss_points | -3827 | points | 18 | [-6662, -991.3] at 0.95 |
| effect.interaction.boss_points | 3624 | points | 18 | [-385.8, 7634] at 0.95 |
| peak_private_gb | 19.82 | GB | 1 |  |

## Outcome

**Interim read at 3 seeds: no arm separates from the control.**

This isn't a win or a loss for any arm. The plan's rule can't name a winner at 3 seeds, however large an effect is: the smallest p that 3 runs against 3 can give is 0.05, and it asks for 0.025.
An arm separates on a measure when all its runs are above all the control's, its mean leads by the margin (50 frames, 2,000 points), and it isn't behind by more than the margin on the other. With no effect anywhere, at least one of the 5 arms does so about a quarter of the time. An arm that doesn't separate isn't shown to equal the control: a true gain of 2 seed spreads on one measure separates only 56% of the time at 3 seeds.
If only some arms are extended because of this read, their first 3 seeds were picked for being high, and that must be said then.

- Distance decides at 10M, boss points at 20M, each from 100 games a run.
- The spread between seeds, pooled over the arms: 104 frames of distance and 1,594 boss points.
- Games that cleared stage 1: none.
- Games whose first boss came late, so whose distance isn't comparable with the 2x2's: 14 of 3600.

## Reading

For Zoey, before the replan. Each number is the mean of an arm's 3 runs ± the standard deviation between them
(the seed spread), each run's number coming from its 100 final games.

### What is settled, and what isn't

- **No setting wins at 3 seeds, and none could.** The plan's rule needs a p of 0.025 or less, and the smallest 3 runs
  against 3 can give is 0.05. The interim question was whether an arm *separates*: all 3 of its runs above all 3
  of the control's on a measure, ahead by the margin (50 frames of distance, 2,000 boss points) and not behind
  by more than the margin on the other. **None does.** With no real effect anywhere, at least one of the five arms
  would separate by chance 23% to 26% of the time (plan.md, "The interim read"), so a separation would only have
  been a reason to look further. The five arms aren't independent tries: for each seed, `C`, `V`, `L`, `R` and `LR`
  start from the same imitation network (`GLR` from its own, at gamma 0.999, trained on the same data), so a seed
  whose start is good or bad lifts or lowers them together. Here two runs of a seed correlate weakly (-0.06 for
  distance, 0.11 for boss points), so that matters little in this sample.
- **Not settled:** whether any setting helps. Not separating isn't being equal: a true gain of 2 seed spreads
  on one measure separates only 56% of the time at 3 seeds, and on both measures 80%.
- **The one consistent difference is a loss: `L`** (lambda 0.99 at 128 steps). All 3 of its runs score fewer
  boss points than all 3 of the control's: 23,823 ± 1,445 against 27,650 ± 662. Its first ship reaches the
  boss in 15, 0, 0 of 100 games per run, against 90, 78, 92 for the control. The rule only names winners, and the interval for
  lambda at 128 steps (-6,662 to -991 boss points) isn't corrected for being one of 14, so this is the strongest
  pattern, not a proven harm. At 512 steps lambda 0.99 makes no clear difference (`LR` against `R`: -203 boss
  points, -3,038 to +2,633). Over both lengths its interval also excludes 0 (-4,020 to -10 boss points), which is
  mostly `L` again.
- **`V` and `R` against the control, seed by seed:**

  | Measure | Seed | `C` | `V` | `R` |
  |---|---|---|---|---|
  | distance at 10M | 1 | 2,151 | 2,026 | 2,261 |
  | distance at 10M | 2 | 2,061 | 2,256 | 2,218 |
  | distance at 10M | 3 | 2,014 | 2,061 | 2,018 |
  | distance at 20M | 1 | 2,288 | 2,026 | 2,299 |
  | distance at 20M | 2 | 2,257 | 2,312 | 2,290 |
  | distance at 20M | 3 | 2,293 | 2,108 | 2,065 |
  | boss points at 20M | 1 | 27,818 | 26,704 | 27,798 |
  | boss points at 20M | 2 | 26,920 | 29,272 | 29,136 |
  | boss points at 20M | 3 | 28,212 | 25,702 | 25,034 |

  At 20M `V` is behind on seed 1, ahead on seed 2 and behind on seed 3, on both measures. At 10M, where the plan
  judges distance, it is behind on seed 1 and ahead on seeds 2 and 3.
  At 20M `R` is within 32 frames of the control on seeds 1 and 2; its boss points are level on seed 1 and 2,216
  higher on seed 2, more than the 2,000 margin; on seed 3 it is behind on both. At 10M it led by 110 and 157 frames
  on seeds 1 and 2 and was level on seed 3.
- **At 20M the runs fall into two groups.** In 11 runs the first ship reaches the boss in 70 to 96 of 100 games and
  about 2.8 ships arrive; in the other 7 it does in 24 or fewer and about 2.1 arrive. The second group is
  `GLR-seed2`, `L-seed1`, `L-seed2`, `L-seed3`, `R-seed3`, `V-seed1`, `V-seed3`.
  This only describes the runs: the groups are made from how far the first ship gets, which is nearly distance
  itself, so they hold 95% of the variance between runs in distance at 20M almost by construction. On the plan's
  own measures it is 59% (distance at 10M) and 61% (boss points at 20M, where the arms alone hold 50%).
  All 3 `L` runs are in the second group and no `C` or `LR` run is, so the setting may be what decides the group.
  Three seeds can't tell that from luck.
- **`GLR` tests two things at once:** gamma 0.999, and a critic that starts little better than a constant. After phase 1
  its error is 2% and 6% below always guessing the mean return on seeds 1 and 2, and 10% above it on seed 3;
  at gamma 0.995 it is 16% to 20% below. So a weak `GLR` isn't a verdict on gamma 0.999 alone, which matters when
  choosing whether to give it seeds 4 to 6.
- **Longer rollouts may help distance** (512 steps for 128: +124 frames, 95% interval -6 to +255), and lambda's
  effect may differ with the length (+3,624 boss points, -386 to +7,634). Both intervals include 0: hints at most.

### The arms

| Arm | gamma, lambda, steps | Horizon 1/(1 - gamma lambda) | Distance at 10M | Boss points at 20M | Ships at the boss, 20M | Games whose first ship gets there | Steps a ship plays at the boss, 20M | The same, games with 2 ships there (games) | Games with 3 ships there (games) | Steps a ship lasts at the boss (25M write-up's scale) |
|---|---|---|---|---|---|---|---|---|---|---|
| `C` | 0.995, 0.95, 128 | 18 steps (1.2 s) | 2,075 ± 70 | 27,650 ± 662 | 2.85 ± 0.08 | 87 ± 8 | 273 ± 9 | 303 (35) | 267 (260) | 301 ± 9 |
| `V` | 0.995, 0.95, 128 | 18 steps (1.2 s) | 2,114 ± 124 | 27,226 ± 1,841 | 2.39 ± 0.51 | 40 ± 50 | 351 ± 99 | 415 (178) | 254 (120) | 378 ± 98 |
| `L` | 0.995, 0.99, 128 | 67 steps (4.5 s) | 2,013 ± 39 | 23,823 ± 1,445 | 2.04 ± 0.07 | 5 ± 9 | 344 ± 18 | 346 (281) | 306 (15) | 369 ± 18 |
| `R` | 0.995, 0.95, 512 | 18 steps (1.2 s) | 2,166 ± 129 | 27,323 ± 2,092 | 2.63 ± 0.44 | 64 ± 43 | 287 ± 32 | 321 (106) | 266 (191) | 314 ± 31 |
| `LR` | 0.995, 0.99, 512 | 67 steps (4.5 s) | 2,171 ± 42 | 27,120 ± 664 | 2.77 ± 0.10 | 79 ± 8 | 268 ± 5 | 313 (56) | 254 (238) | 296 ± 5 |
| `GLR` | 0.999, 0.99, 512 | 91 steps (6.1 s) | 2,093 ± 157 | 26,387 ± 2,123 | 2.59 ± 0.40 | 60 ± 41 | 318 ± 19 | 346 (120) | 299 (179) | 345 ± 17 |

Mean ± the seed spread over 3 runs; the 2- and 3-ship columns pool an arm's games over its seeds.

**Agent steps a ship lasts at the boss** (Zoey's ask, after she saw `C-seed1` at 19M dodge aimed bullets much
better; added after the plan, informational only, not part of the rule). Per game, the steps the ships play at
the first boss divided by the ships that reached it, averaged over the run's 100 final games.

- **`V` (351) and `L` (344) last longer than the control (273), and fewer ships explains only part of it.** A ship
  lasts longer in games where fewer arrive. Giving the control each arm's own mix of 1-, 2- and 3-ship games would
  add about 16 of `V`'s 79 extra steps and 30 of `L`'s 72. That rests on the control's 35 games with 2 ships.
- In games with 2 ships there, `V` plays 415 steps a ship and `L` 346, against 303. In games with 3, `V` plays 254
  and `L` 306 (only 15 games), against 267. Neither column is a fair test by itself: how a run plays decides which of
  its games reach the boss with 2 ships or 3.
- `GLR` is higher in games with 3 ships on every seed: 297, 291, 303 against the control's 271, 252, 275
  (`GLR`'s seed 2 has only 13 such games). It is one of many comparisons made after seeing the results, so a hint.

The 25M write-up counted the same thing with the wait for the next ship included; this run's measures don't.
On the same 100 games (the 2x2's `lstm-kick` seed 3 at 10M, measured again by this run's code) the one gives
228.7 steps a ship and the other 255.8. Per game the difference is 15.3 + 35.3 steps for each ship after the
first, never off by more than 5.2 (analysis/bridge.json), and the last column adds it. The fit is to that one LSTM
run's games at 10M; that it holds for these arms is an assumption.

Against the 2x2's older runs, on that scale:

- **At 10M there is almost no gain over the same network.** The control lasts 274 steps a ship at 10M; the 2x2's
  `stack-kick` seed 2, one run, lasted 268 (2x2 plan.md, 2026-12-16). No 2x2 `stack-kick` run went on to 20M, so whether the
  control's 301 at 20M beats the older recipe there isn't known.
- `lstm-kick` seed 3 lasted 256 at 10M and 266 at 20M. It is one run, picked by hand as the best of 12, against a mean
  of 3 here. About as many ships arrived at 20M (2.90 a game, 2.85 here), so the ship count isn't the cause.
- The imitation set and the learning rate's schedule differ from both, and the network from `lstm-kick`, so none of
  this says anything about gamma or lambda.

### What the settings mean in time

A step is 4 frames, 0.067 s. 1/(1 - gamma lambda) is the time constant over which an advantage gathers later
rewards: they fade by a factor e over that many steps, they aren't cut off there (schulman2016generalized#C6
says the same of gamma alone). The control's 18 steps (1.2 s) become 67 (4.5 s) with lambda 0.99, and
91 (6.1 s) with gamma 0.999 as well. A rollout of 128 steps is 8.5 s, one of 512 is 34 s.

No claim in the knowledge base settles gamma, lambda or the rollout length for a pixel game: the sweeps behind
them are on simulated robots, and the closest pixel-game results are on Montezuma's Revenge with an exploration
bonus (kb/questions/ppo-settings-pixel-games.md). So these numbers are the only evidence we have for Gunbird.

### What this costs and what doesn't count

- `L` trained at 491 steps a second beside `R`'s 977 in the shake-down. The two take turns on the card by whole
  updates, and an update of `R` covers four times the steps of one of `L`. That is a speed artefact, not a result:
  every run trains for the same 20M steps.
- Eight evaluation workers died (exit code 3) and their games were played again: every run has its 100 final games
  at 10M and at 20M. No trainer died.
- The run took 58.2 h, against the plan's 63 h expected and 73 h limit.

## The six arms against the control

| Arm | Measure | Its runs, by seed | The control's | Lead | Lead / the control's spread | p | Separates | Wins by the rule |
|---|---|---|---|---|---|---|---|---|
| `V` | distance at 10M | 2,026, 2,256, 2,061 | 2,151, 2,061, 2,014 | +39 | 0.56 | 0.300 | no | no |
| `V` | boss points at 20M | 26,704, 29,272, 25,702 | 27,818, 26,920, 28,212 | -424 | -0.64 | 0.700 | no | no |
| `L` | distance at 10M | 2,029, 1,969, 2,041 | 2,151, 2,061, 2,014 | -63 | -0.89 | 0.900 | no | no |
| `L` | boss points at 20M | 24,970, 24,300, 22,200 | 27,818, 26,920, 28,212 | -3,827 | -5.78 | 1.000 | no | no |
| `R` | distance at 10M | 2,261, 2,218, 2,018 | 2,151, 2,061, 2,014 | +90 | 1.29 | 0.150 | no | no |
| `R` | boss points at 20M | 27,798, 29,136, 25,034 | 27,818, 26,920, 28,212 | -327 | -0.49 | 0.650 | no | no |
| `LR` | distance at 10M | 2,200, 2,124, 2,190 | 2,151, 2,061, 2,014 | +96 | 1.37 | 0.100 | no | no |
| `LR` | boss points at 20M | 27,668, 26,382, 27,310 | 27,818, 26,920, 28,212 | -530 | -0.80 | 0.850 | no | no |
| `GLR` | distance at 10M | 2,211, 1,915, 2,152 | 2,151, 2,061, 2,014 | +17 | 0.25 | 0.450 | no | no |
| `GLR` | boss points at 20M | 28,748, 24,636, 25,776 | 27,818, 26,920, 28,212 | -1,263 | -1.91 | 0.850 | no | no |

p is one-sided and exact, over every way to split the runs of the two arms.

## What each setting does on its own

| Setting | Measure | Effect | 95% interval, runs unpaired | 95% interval, seeds as blocks |
|---|---|---|---|---|
| lambda 0.99 for 0.95, at 512 steps (`LR` - `R`) | distance at 10M | +6 | -179 to +191 | -189 to +200 |
| lambda 0.99 for 0.95, at both lengths (`L`, `LR` - `C`, `R`) | distance at 10M | -28 | -159 to +102 | -166 to +109 |
| lambda 0.99 for 0.95, at 128 steps (`L` - `C`) | distance at 10M | -63 | -247 to +122 | -257 to +132 |
| 512 steps for 128 (`R`, `LR` - `C`, `L`) | distance at 10M | +124 | -6 to +255 | -13 to +262 |
| gamma 0.999 for 0.995 (`GLR` - `LR`) | distance at 10M | -79 | -264 to +106 | -273 to +115 |
| no value clipping (`V` - `C`) | distance at 10M | +39 | -146 to +224 | -155 to +233 |
| lambda's effect at 512 steps less that at 128 | distance at 10M | +68 | -193 to +330 | -206 to +343 |
| lambda 0.99 for 0.95, at 512 steps (`LR` - `R`) | boss points at 20M | -203 | -3,038 to +2,633 | -2,943 to +2,538 |
| lambda 0.99 for 0.95, at both lengths (`L`, `LR` - `C`, `R`) | boss points at 20M | -2,015 | -4,020 to -10 | -3,953 to -77 |
| lambda 0.99 for 0.95, at 128 steps (`L` - `C`) | boss points at 20M | -3,827 | -6,662 to -991 | -6,567 to -1,086 |
| 512 steps for 128 (`R`, `LR` - `C`, `L`) | boss points at 20M | +1,485 | -520 to +3,490 | -453 to +3,423 |
| gamma 0.999 for 0.995 (`GLR` - `LR`) | boss points at 20M | -733 | -3,569 to +2,102 | -3,474 to +2,007 |
| no value clipping (`V` - `C`) | boss points at 20M | -424 | -3,259 to +2,411 | -3,165 to +2,317 |
| lambda's effect at 512 steps less that at 128 | boss points at 20M | +3,624 | -386 to +7,634 | -252 to +7,500 |

The unpaired intervals (12 degrees of freedom) are the claims'. The arms of a seed share their phase 1 (`GLR` has its own), so the last column takes the seed out (10 degrees of freedom). The correlation between two runs of a seed is -0.06 for distance and 0.11 for boss points. These intervals aren't corrected for being many.
A rollout of 512 steps also makes an iteration four times as long (8,192 steps for 2,048), so its effect isn't the fragments' length alone.

## The measures by arm

| Arm | At | Distance | Boss points | Ships at the boss | Games whose first ship gets there | Stage 1 cleared | Steps a later ship lasts at the boss | Dropped Ps the next ship takes | Second ships at the boss that take a P | Shot level as the boss enters | Boss steps at level 0 | Steps to a new ship's first bomb | Score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `C` | 10M | 2,075 | 19,780 | 2.16 | 22 | 0 | 161 | 0.42 | 0.22 | 1.59 | 0.38 | 6 | 48,189 |
| `V` | 10M | 2,114 | 22,423 | 2.30 | 32 | 0 | 217 | 0.45 | 0.24 | 1.84 | 0.38 | 6 | 51,167 |
| `L` | 10M | 2,013 | 18,631 | 1.99 | 5 | 0 | 189 | 0.50 | 0.10 | 1.55 | 0.38 | 6 | 46,519 |
| `R` | 10M | 2,166 | 22,639 | 2.45 | 48 | 0 | 189 | 0.24 | 0.03 | 1.90 | 0.46 | 6 | 51,305 |
| `LR` | 10M | 2,171 | 21,287 | 2.49 | 54 | 0 | 167 | 0.25 | 0.14 | 2.10 | 0.42 | 6 | 50,312 |
| `GLR` | 10M | 2,093 | 20,785 | 2.29 | 37 | 0 | 207 | 0.36 | 0.02 | 2.04 | 0.42 | 6 | 49,167 |
| `C` | 20M | 2,279 | 27,650 | 2.85 | 87 | 0 | 214 | 0.16 | 0.12 | 2.36 | 0.45 | 6 | 57,515 |
| `V` | 20M | 2,149 | 27,226 | 2.39 | 40 | 0 | 298 | 0.48 | 0.30 | 1.90 | 0.37 | 6 | 57,106 |
| `L` | 20M | 2,044 | 23,823 | 2.04 | 5 | 0 | 288 | 0.50 | 0.33 | 1.69 | 0.41 | 5 | 53,075 |
| `R` | 20M | 2,218 | 27,323 | 2.63 | 64 | 0 | 212 | 0.26 | 0.11 | 2.26 | 0.42 | 5 | 57,178 |
| `LR` | 20M | 2,257 | 27,120 | 2.77 | 79 | 0 | 201 | 0.20 | 0.20 | 2.35 | 0.43 | 5 | 56,533 |
| `GLR` | 20M | 2,195 | 26,387 | 2.59 | 60 | 0 | 244 | 0.24 | 0.05 | 2.27 | 0.45 | 6 | 55,991 |

Means over the arm's runs. A step is 4 frames, 0.067 s. `P`s are power-ups; the shot's level runs from 0 to 3.

## The measures by run

| Run | At | Distance | Boss points | Ships at the boss | Games whose first ship gets there | Stage 1 cleared | Steps a later ship lasts at the boss | Dropped Ps the next ship takes | Second ships at the boss that take a P | Shot level as the boss enters | Boss steps at level 0 | Steps to a new ship's first bomb | Score | Games with 1/2/3 ships at the boss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `C-seed1` | 10M | 2,151 | 20,760 | 2.42 | 48 | 0 | 165 | 0.40 | 0.33 | 1.85 | 0.39 | 6 | 49,172 | 6/46/48 |
| `V-seed1` | 10M | 2,026 | 20,424 | 2.01 | 5 | 0 | 286 | 0.56 | 0.20 | 1.62 | 0.41 | 5 | 48,836 | 4/91/5 |
| `L-seed1` | 10M | 2,029 | 19,358 | 2.03 | 7 | 0 | 176 | 0.52 | 0.29 | 1.52 | 0.34 | 5 | 47,011 | 4/89/7 |
| `R-seed1` | 10M | 2,261 | 23,758 | 2.71 | 72 | 0 | 200 | 0.15 | 0.04 | 2.00 | 0.53 | 5 | 52,726 | 1/27/72 |
| `LR-seed1` | 10M | 2,200 | 22,850 | 2.54 | 59 | 0 | 167 | 0.25 | 0.24 | 2.08 | 0.40 | 5 | 53,734 | 5/36/59 |
| `GLR-seed1` | 10M | 2,211 | 23,214 | 2.60 | 63 | 0 | 206 | 0.19 | 0.03 | 2.17 | 0.51 | 7 | 51,144 | 3/34/63 |
| `C-seed2` | 10M | 2,061 | 19,916 | 2.09 | 13 | 0 | 160 | 0.46 | 0.15 | 1.66 | 0.37 | 5 | 48,519 | 4/83/13 |
| `V-seed2` | 10M | 2,256 | 25,948 | 2.78 | 79 | 0 | 165 | 0.44 | 0.51 | 2.26 | 0.34 | 6 | 55,187 | 1/20/79 |
| `L-seed2` | 10M | 1,969 | 18,578 | 1.90 | 3 | 0 | 197 | 0.52 | 0.00 | 1.54 | 0.37 | 6 | 46,632 | 13/84/3 |
| `R-seed2` | 10M | 2,218 | 24,032 | 2.63 | 64 | 0 | 160 | 0.18 | 0.05 | 2.24 | 0.44 | 6 | 52,815 | 1/35/64 |
| `LR-seed2` | 10M | 2,124 | 19,214 | 2.34 | 38 | 0 | 164 | 0.31 | 0.16 | 2.06 | 0.39 | 6 | 47,185 | 4/58/38 |
| `GLR-seed2` | 10M | 1,915 | 17,448 | 1.89 | 4 | 0 | 163 | 0.48 | 0.00 | 1.68 | 0.33 | 5 | 44,317 | 15/79/4 |
| `C-seed3` | 10M | 2,014 | 18,664 | 1.97 | 6 | 0 | 159 | 0.40 | 0.17 | 1.25 | 0.37 | 6 | 46,877 | 9/85/6 |
| `V-seed3` | 10M | 2,061 | 20,896 | 2.10 | 12 | 0 | 199 | 0.36 | 0.00 | 1.65 | 0.38 | 7 | 49,478 | 2/86/12 |
| `L-seed3` | 10M | 2,041 | 17,956 | 2.03 | 5 | 0 | 195 | 0.46 | 0.00 | 1.58 | 0.41 | 6 | 45,914 | 2/93/5 |
| `R-seed3` | 10M | 2,018 | 20,128 | 2.02 | 9 | 0 | 206 | 0.40 | 0.00 | 1.47 | 0.41 | 7 | 48,373 | 7/83/9 |
| `LR-seed3` | 10M | 2,190 | 21,796 | 2.59 | 66 | 0 | 170 | 0.20 | 0.03 | 2.17 | 0.46 | 6 | 50,018 | 7/27/66 |
| `GLR-seed3` | 10M | 2,152 | 21,692 | 2.38 | 44 | 0 | 250 | 0.39 | 0.02 | 2.27 | 0.42 | 5 | 52,039 | 6/50/44 |
| `C-seed1` | 20M | 2,288 | 27,818 | 2.89 | 90 | 0 | 218 | 0.18 | 0.12 | 2.03 | 0.44 | 6 | 57,628 | 1/9/90 |
| `V-seed1` | 20M | 2,026 | 26,704 | 1.99 | 0 | 0 | 367 | 0.63 | n/a | 1.92 | 0.34 | 5 | 56,547 | 1/99/0 |
| `L-seed1` | 20M | 2,068 | 24,970 | 2.12 | 15 | 0 | 314 | 0.48 | 0.33 | 1.68 | 0.41 | 5 | 53,987 | 3/82/15 |
| `R-seed1` | 20M | 2,299 | 27,798 | 2.87 | 87 | 0 | 203 | 0.19 | 0.18 | 2.53 | 0.44 | 5 | 58,197 | 0/13/87 |
| `LR-seed1` | 20M | 2,284 | 27,668 | 2.82 | 82 | 0 | 195 | 0.13 | 0.07 | 2.08 | 0.44 | 5 | 57,629 | 0/18/82 |
| `GLR-seed1` | 20M | 2,290 | 28,748 | 2.87 | 87 | 0 | 228 | 0.11 | 0.03 | 2.64 | 0.47 | 7 | 58,286 | 0/13/87 |
| `C-seed2` | 20M | 2,257 | 26,920 | 2.76 | 78 | 0 | 196 | 0.20 | 0.15 | 2.34 | 0.42 | 5 | 56,510 | 2/20/78 |
| `V-seed2` | 20M | 2,312 | 29,272 | 2.96 | 96 | 0 | 191 | 0.47 | 0.55 | 2.16 | 0.29 | 6 | 59,804 | 0/4/96 |
| `L-seed2` | 20M | 2,035 | 24,300 | 2.00 | 0 | 0 | 262 | 0.51 | n/a | 1.76 | 0.38 | 5 | 53,882 | 0/100/0 |
| `R-seed2` | 20M | 2,290 | 29,136 | 2.89 | 90 | 0 | 196 | 0.07 | 0.01 | 2.41 | 0.47 | 6 | 58,823 | 1/9/90 |
| `LR-seed2` | 20M | 2,211 | 26,382 | 2.66 | 70 | 0 | 200 | 0.35 | 0.41 | 2.46 | 0.35 | 5 | 54,984 | 4/26/70 |
| `GLR-seed2` | 20M | 2,033 | 24,636 | 2.13 | 13 | 0 | 244 | 0.44 | 0.00 | 1.80 | 0.38 | 6 | 53,045 | 0/87/13 |
| `C-seed3` | 20M | 2,293 | 28,212 | 2.90 | 92 | 0 | 229 | 0.10 | 0.09 | 2.71 | 0.50 | 6 | 58,407 | 2/6/92 |
| `V-seed3` | 20M | 2,108 | 25,702 | 2.23 | 24 | 0 | 336 | 0.34 | 0.04 | 1.62 | 0.48 | 6 | 54,967 | 1/75/24 |
| `L-seed3` | 20M | 2,031 | 22,200 | 1.99 | 0 | 0 | 288 | 0.51 | n/a | 1.64 | 0.45 | 6 | 51,357 | 1/99/0 |
| `R-seed3` | 20M | 2,065 | 25,034 | 2.12 | 14 | 0 | 238 | 0.51 | 0.14 | 1.83 | 0.35 | 6 | 54,515 | 2/84/14 |
| `LR-seed3` | 20M | 2,275 | 27,310 | 2.84 | 86 | 0 | 209 | 0.13 | 0.10 | 2.51 | 0.48 | 5 | 56,987 | 2/12/86 |
| `GLR-seed3` | 20M | 2,263 | 25,776 | 2.78 | 79 | 0 | 260 | 0.17 | 0.11 | 2.37 | 0.50 | 6 | 56,641 | 1/20/79 |

## Power-ups after a lost ship, by where it was lost

| Arm | At | before 1,200 | in the hard stretch, 1,200 to 1,599 | from 1,600 to the boss | at the boss |
|---|---|---|---|---|---|
| `C` | 10M | 12 of 16 | 153 of 202 | 35 of 42 | 61 of 356 |
| `V` | 10M | 5 of 8 | 160 of 183 | 17 of 21 | 99 of 407 |
| `L` | 10M | 12 of 15 | 252 of 270 | 19 of 22 | 21 of 297 |
| `R` | 10M | 4 of 9 | 102 of 130 | 31 of 34 | 15 of 453 |
| `LR` | 10M | 13 of 17 | 80 of 104 | 31 of 42 | 34 of 462 |
| `GLR` | 10M | 16 of 19 | 138 of 163 | 42 of 55 | 30 of 401 |
| `C` | 20M | 5 of 6 | 20 of 25 | 17 of 20 | 61 of 586 |
| `V` | 20M | 2 of 3 | 153 of 171 | 10 of 14 | 143 of 459 |
| `L` | 20M | 1 of 3 | 252 of 273 | 12 of 14 | 33 of 309 |
| `R` | 20M | 2 of 3 | 81 of 87 | 24 of 30 | 53 of 503 |
| `LR` | 20M | 4 of 9 | 29 of 40 | 16 of 23 | 76 of 552 |
| `GLR` | 20M | 2 of 2 | 94 of 104 | 18 of 23 | 34 of 491 |

Power-ups that the next ship took, of those a lost ship dropped, over all the arm's games.

## During training

| Steps | `C-seed1` | `V-seed1` | `L-seed1` | `R-seed1` | `LR-seed1` | `GLR-seed1` | `C-seed2` | `V-seed2` | `L-seed2` | `R-seed2` | `LR-seed2` | `GLR-seed2` | `C-seed3` | `V-seed3` | `L-seed3` | `R-seed3` | `LR-seed3` | `GLR-seed3` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1M | 1,794 | 1,970 | 1,760 | 1,795 | 1,443 | 1,858 | 1,858 | 1,539 | 1,657 | 1,879 | 1,812 | 1,606 | 1,873 | 1,905 | 1,765 | 1,807 | 1,770 | 1,673 |
| 2M | 1,956 | 1,899 | 1,915 | 1,866 | 1,963 | 1,985 | 2,034 | 1,835 | 1,864 | 1,764 | 1,865 | 1,879 | 1,920 | 2,097 | 1,858 | 1,998 | 1,987 | 1,912 |
| 3M | 1,911 | 1,938 | 1,993 | 2,059 | 1,953 | 1,823 | 1,887 | 1,945 | 1,854 | 2,028 | 1,863 | 1,988 | 1,979 | 1,980 | 1,920 | 2,049 | 2,102 | 1,948 |
| 4M | 2,091 | 1,987 | 1,905 | 1,965 | 2,188 | 2,060 | 2,019 | 1,944 | 1,995 | 2,027 | 1,936 | 1,882 | 2,046 | 2,030 | 1,886 | 1,908 | 2,123 | 2,139 |
| 5M | 1,882 | 2,013 | 1,993 | 1,988 | 2,153 | 2,205 | 2,049 | 2,009 | 2,065 | 2,123 | 1,996 | 1,998 | 1,980 | 2,018 | 1,953 | 2,070 | 2,067 | 2,168 |
| 6M | 1,873 | 2,002 | 2,014 | 1,983 | 2,180 | 2,086 | 2,080 | 2,117 | 2,052 | 2,074 | 2,006 | 1,932 | 2,022 | 2,106 | 2,029 | 2,062 | 2,084 | 2,219 |
| 7M | 2,018 | 2,053 | 2,016 | 2,138 | 2,104 | 2,107 | 2,123 | 2,188 | 2,041 | 2,107 | 2,066 | 1,872 | 2,111 | 2,083 | 2,023 | 1,994 | 2,153 | 2,249 |
| 8M | 2,033 | 2,055 | 2,042 | 2,239 | 2,245 | 2,242 | 2,146 | 2,146 | 2,048 | 2,098 | 2,138 | 1,872 | 2,033 | 2,072 | 1,993 | 2,035 | 2,226 | 2,256 |
| 9M | 2,258 | 2,031 | 2,047 | 2,251 | 2,221 | 2,177 | 2,105 | 2,281 | 2,031 | 2,231 | 2,127 | 1,982 | 2,062 | 2,063 | 1,975 | 2,043 | 2,185 | 2,267 |
| 10M | 2,151 | 2,026 | 2,029 | 2,261 | 2,200 | 2,211 | 2,061 | 2,256 | 1,969 | 2,218 | 2,124 | 1,915 | 2,014 | 2,061 | 2,041 | 2,018 | 2,190 | 2,152 |
| 11M | 2,323 | 1,998 | 2,103 | 2,250 | 2,247 | 2,323 | 2,075 | 2,293 | 2,042 | 2,259 | 2,171 | 2,087 | 2,019 | 2,104 | 2,037 | 2,060 | 2,296 | 2,239 |
| 12M | 2,208 | 2,033 | 2,072 | 2,166 | 2,173 | 2,266 | 2,136 | 2,257 | 1,975 | 2,323 | 2,166 | 2,018 | 2,059 | 2,075 | 2,033 | 2,058 | 2,187 | 2,215 |
| 13M | 2,221 | 2,034 | 2,022 | 2,301 | 2,245 | 2,261 | 2,196 | 2,284 | 2,047 | 2,232 | 2,243 | 1,960 | 2,020 | 2,090 | 2,073 | 1,945 | 2,266 | 2,165 |
| 14M | 2,202 | 2,032 | 2,050 | 2,257 | 2,301 | 2,221 | 2,245 | 2,293 | 2,037 | 2,323 | 2,210 | 1,986 | 2,219 | 2,071 | 2,042 | 2,089 | 2,323 | 2,177 |
| 15M | 2,162 | 2,049 | 2,114 | 2,295 | 2,216 | 2,266 | 2,214 | 2,249 | 2,034 | 2,268 | 2,240 | 2,043 | 2,294 | 2,111 | 2,034 | 2,003 | 2,227 | 2,180 |
| 16M | 2,309 | 2,034 | 2,119 | 2,305 | 2,192 | 2,252 | 2,187 | 2,286 | 2,030 | 2,296 | 2,215 | 1,991 | 2,266 | 2,101 | 2,042 | 2,003 | 2,264 | 2,239 |
| 17M | 2,294 | 2,032 | 2,088 | 2,231 | 2,242 | 2,293 | 2,323 | 2,239 | 2,038 | 2,297 | 2,308 | 2,051 | 2,277 | 2,122 | 2,064 | 2,002 | 2,210 | 2,276 |
| 18M | 2,323 | 2,033 | 2,096 | 2,323 | 2,246 | 2,323 | 2,207 | 2,305 | 2,048 | 2,229 | 2,268 | 2,018 | 2,239 | 2,046 | 2,036 | 1,995 | 2,323 | 2,150 |
| 19M | 2,323 | 2,033 | 2,039 | 2,305 | 2,297 | 2,266 | 2,248 | 2,315 | 2,040 | 2,280 | 2,210 | 2,023 | 2,271 | 2,095 | 2,035 | 2,075 | 2,231 | 2,323 |

The mean distance of 10 games in each place of the table, too few to judge by, and of the 100 final games at 10M.

## The shared phase 1s

| Phase 1 | Starts | Gamma | Check | Best update | Cross-entropy | Best constant guess | Blind control | Network beats blind by | Distance | Score |
|---|---|---|---|---|---|---|---|---|---|---|
| `P995-seed1` | `C`, `V`, `L`, `R`, `LR` | 0.995 | passed | 1,100 | 2.361 | 2.659 | 2.679 | 0.318 [0.227, 0.385] | 1,511 | 19,257 |
| `P999-seed1` | `GLR` | 0.999 | passed | 1,100 | 2.361 | 2.659 | 2.679 | 0.318 [0.227, 0.385] | 1,511 | 19,257 |
| `P995-seed2` | `C`, `V`, `L`, `R`, `LR` | 0.995 | passed | 1,100 | 2.416 | 2.659 | 2.673 | 0.257 [0.147, 0.359] | 1,533 | 21,283 |
| `P999-seed2` | `GLR` | 0.999 | passed | 1,100 | 2.416 | 2.659 | 2.673 | 0.257 [0.147, 0.359] | 1,533 | 21,283 |
| `P995-seed3` | `C`, `V`, `L`, `R`, `LR` | 0.995 | passed | 1,100 | 2.347 | 2.659 | 2.674 | 0.327 [0.222, 0.422] | 1,533 | 21,720 |
| `P999-seed3` | `GLR` | 0.999 | passed | 1,100 | 2.347 | 2.659 | 2.674 | 0.327 [0.222, 0.422] | 1,533 | 21,720 |

All on the judging recording (ending in `-5263-0000`), which neither trained nor picked anything; the update was picked on the one ending in `-1745-0000`. The best constant guess is that recording's own action frequencies. The blind control is the same network, trained from the same start on one unchanging frame. The check: the network beats the constant guess, by more than the control does, with the whole 95% interval of its lead over the control (a bootstrap over blocks of 64 steps) above 0. The games are the network's that had only imitated, 30 each. 45,100 of the recordings' 48,155 valid steps could be learned from.

What phase 1 hands over: the critic's mean squared error beside that of always predicting the training recordings' mean return, and the cross-entropy of the direction and the shot alone beside guessing by the training recordings' frequencies.

| Phase 1 | Critic's error | A constant's error | Direction | Shot |
|---|---|---|---|---|
| `P995-seed1` | 31.19 | 37.05 | 1.698 / 2.013 | 0.650 / 0.650 |
| `P999-seed1` | 529.92 | 539.94 | 1.698 / 2.013 | 0.650 / 0.650 |
| `P995-seed2` | 31.26 | 37.05 | 1.749 / 2.013 | 0.654 / 0.650 |
| `P999-seed2` | 505.87 | 539.94 | 1.749 / 2.013 | 0.654 / 0.650 |
| `P995-seed3` | 29.68 | 37.05 | 1.679 / 2.013 | 0.649 / 0.650 |
| `P999-seed3` | 591.74 | 539.94 | 1.679 / 2.013 | 0.649 / 0.650 |

## The imitation set

| Recording | Session |  | Why, or its size | Opening |
|---|---|---|---|---|
| `gunbird-20261216T140742Z-88658-0000` | 2026-12-16 morning | kept | 192 s, 2,818 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261216T141105Z-89507-0000` | 2026-12-16 morning | kept | 84 s, 1,248 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261216T141238Z-90068-0000` | 2026-12-16 morning | kept | 265 s, 3,905 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261216T141711Z-90491-0000` | 2026-12-16 morning | kept | 315 s, 4,624 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T011642Z-20499-0000` | 2026-12-16 evening | kept | 135 s, 1,956 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T012002Z-31818-0000` | 2026-12-16 evening | kept | 288 s, 4,219 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T123909Z-88184-0000` | 2026-12-17 morning | kept | 187 s, 2,743 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T124223Z-89547-0000` | 2026-12-17 morning | kept | 210 s, 3,089 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T124559Z-90168-0000` | 2026-12-17 morning | kept | 244 s, 3,562 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T125011Z-90595-0000` | 2026-12-17 morning | kept | 180 s, 2,639 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261217T125331Z-91209-0000` | 2026-12-17 morning | kept | 288 s, 4,208 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261218T014516Z-90956-0000` | 2026-12-17 evening | kept | 159 s, 2,337 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261218T014804Z-93936-0000` | 2026-12-17 evening | kept | 217 s, 3,192 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261218T015147Z-97374-0000` | 2026-12-17 evening | kept | 191 s, 2,809 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261218T015507Z-1745-0000` | 2026-12-17 evening | kept | 191 s, 2,755 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261218T015855Z-5263-0000` | 2026-12-17 evening | kept | 141 s, 2,051 steps | no ship lost, the boss at 38.7 s |
| `gunbird-20261216T135022Z-87032-0000` | 2026-12-16 morning | left out | played on the keyboard |  |
| `gunbird-20261216T140609Z-88401-0000` | 2026-12-16 morning | left out | empty |  |
| `gunbird-20261216T140627Z-88460-0000` | 2026-12-16 morning | left out | empty |  |
| `gunbird-20261217T011628Z-20366-0000` | 2026-12-16 evening | left out | empty |  |
| `gunbird-20261217T011906Z-31134-0000` | 2026-12-16 evening | left out | inattentive, the user's word | a ship lost at 25.4 s, never reached the boss |
| `gunbird-20261217T011940Z-31371-0000` | 2026-12-16 evening | left out | inattentive, the user's word | a ship lost at 12.6 s, never reached the boss |
| `gunbird-20261217T123844Z-87791-0000` | 2026-12-17 morning | left out | before the warm-up | a ship lost at 8.9 s, never reached the boss |
| `gunbird-20261218T014410Z-89893-0000` | 2026-12-17 evening | left out | before the warm-up | a ship lost at 12.5 s, never reached the boss |
| `gunbird-20261218T014438Z-90321-0000` | 2026-12-17 evening | left out | before the warm-up | a ship lost at 25.9 s, never reached the boss |
| `gunbird-20261218T015824Z-4803-0000` | 2026-12-17 evening | left out | a 24 s restart, left out with the user's approval | a ship lost at 23.4 s, never reached the boss |

Held out: `gunbird-20261218T015507Z-1745-0000` picks the update of phase 1 to keep, `gunbird-20261218T015855Z-5263-0000` judges it. The set's manifest has SHA-256 `0723928c0c1669eb2a1197edf6d690342486d3c0d6b9470d83c3dc520bde8e87`.

## How it ran

- Random play: 100 games, all as recorded; the first boss entered at clock 2321 to 2324.
- Shake-down, C+V: 819 steps/s and 819 steps/s; 18.2 GB of commit, 6.4 GB of GPU memory; waiting for a turn 0.12 and 0.13 s a rollout.
- Shake-down, L+R: 491 steps/s and 977 steps/s; 18.7 GB of commit, 6.9 GB of GPU memory; waiting for a turn 0.77 and 0.01 s a rollout.
- Shake-down, LR+GLR: 813 steps/s and 813 steps/s; 19.2 GB of commit, 7.4 GB of GPU memory; waiting for a turn 0.67 and 0.61 s a rollout.
- The shake-down projected 3,850 minutes for the whole run.
- The runs ended two at a time (the plan's).
- Evaluation workers that died: 8. Trainers that died: 0.
  - 2026-12-19T10:51:48Z: worker, exit code 3, task ['V-seed1', 20000000, 'final', 1013, 'bb70a885435545c9a477ca93f5f3179b'], memory {'private_gb': 17.76, 'resident_gb': 7.07}
  - 2026-12-19T18:07:55Z: worker, exit code 3, task ['LR-seed1', 10000000, 'final', 1053, '5794b57336fc461eb89d0fd5a0da5256'], memory {'private_gb': 17.79, 'resident_gb': 7.07}
  - 2026-12-20T01:54:01Z: worker, exit code 3, task ['C-seed2', 10000000, 'final', 1091, '73316b1b898347448c695a701172745d'], memory {'private_gb': 17.29, 'resident_gb': 7.07}
  - 2026-12-20T08:05:48Z: worker, exit code 3, task ['V-seed2', 20000000, 'final', 1084, '2d6df2bdd571414cabf25ec7c6467248'], memory {'private_gb': 17.81, 'resident_gb': 7.1}
  - 2026-12-20T15:30:49Z: worker, exit code 3, task ['LR-seed2', 10000000, 'final', 1069, 'a5151fa8f380437aa1ee0774d85bc039'], memory {'private_gb': 18.33, 'resident_gb': 7.15}
  - 2026-12-20T21:35:24Z: worker, exit code 3, task ['V-seed3', 10000000, 'final', 1062, '1bafbde044194d17acc3addee3f71fe2'], memory {'private_gb': 17.34, 'resident_gb': 7.08}
  - 2026-12-21T04:52:36Z: worker, exit code 3, task ['L-seed3', 10000000, 'final', 1044, 'a5badf37291845c0873db8119b34a252'], memory {'private_gb': 17.61, 'resident_gb': 6.96}
  - 2026-12-21T12:07:30Z: worker, exit code 3, task ['GLR-seed3', 10000000, 'final', 1037, 'e8585c9460b14aae8d6f56be479548a5'], memory {'private_gb': 9.21, 'resident_gb': 3.61}
- `C-seed1/checkpoint.pt`: step 20004864, SHA-256 `5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd`, trained by the code at `14de7fc`
- `V-seed1/checkpoint.pt`: step 20004864, SHA-256 `6a87ebcb030611c02cb4d7deafff3e94323c02858a0f6714438bb64ffb81636d`, trained by the code at `14de7fc`
- `L-seed1/checkpoint.pt`: step 20004864, SHA-256 `0ba4524e8e02ef1480be2995d4cc419c5d36272dd0033f93f14dcaa29dc6d880`, trained by the code at `14de7fc`
- `R-seed1/checkpoint.pt`: step 20004864, SHA-256 `228e360795e98661c0ad43f147f018b45da91d466a78d94a6e0233a10fbfc1b2`, trained by the code at `14de7fc`
- `LR-seed1/checkpoint.pt`: step 20004864, SHA-256 `9fa11465de80b0159b429fc597a7f905487f258fb5f9f4b3e8537f91e6e41b32`, trained by the code at `14de7fc`
- `GLR-seed1/checkpoint.pt`: step 20004864, SHA-256 `aa82ed8a66ff776e93d654e12bb4838484451207c76056883ea84e68d404854d`, trained by the code at `14de7fc`
- `C-seed2/checkpoint.pt`: step 20004864, SHA-256 `0a2275eb4982ac68736fd6cc11c1e6ee8505cf56105142571a9163440e59f787`, trained by the code at `14de7fc`
- `V-seed2/checkpoint.pt`: step 20004864, SHA-256 `eb7c54b97a8fb7aab6798510cdba84b3c6da098ff0a4202ec97f8fe1fe9f5f14`, trained by the code at `14de7fc`
- `L-seed2/checkpoint.pt`: step 20004864, SHA-256 `ec24eefad53eb69d6bfd110dfb0f55899c15c237c53d67b5e36b1c3bd6600577`, trained by the code at `14de7fc`
- `R-seed2/checkpoint.pt`: step 20004864, SHA-256 `556e5164d635050d121d57d05fc986221a8d54c6f99d20718799fd7606029efd`, trained by the code at `14de7fc`
- `LR-seed2/checkpoint.pt`: step 20004864, SHA-256 `0bb0a1a9b0bd6e1c5dcc3759775be95b896dc90157f56f8144cb37e9404c69a0`, trained by the code at `14de7fc`
- `GLR-seed2/checkpoint.pt`: step 20004864, SHA-256 `182329357e064c2a0264bac96a73f65bd9609156660b4f43705e73bcc70040ee`, trained by the code at `14de7fc`
- `C-seed3/checkpoint.pt`: step 20004864, SHA-256 `f8e2891000d69692572a0c713a7aa06b72e5159811c41cff3cdf3134b117cedd`, trained by the code at `14de7fc`
- `V-seed3/checkpoint.pt`: step 20004864, SHA-256 `31bb64a4adca3f4a14c55b7e29af2fc3b27971c9c2d2560e0606a08315f32dcb`, trained by the code at `14de7fc`
- `L-seed3/checkpoint.pt`: step 20004864, SHA-256 `6ce08c8fae15c5f1f7df61b3069500a4ceb8b016905568f8c05145a5d0baadaf`, trained by the code at `14de7fc`
- `R-seed3/checkpoint.pt`: step 20004864, SHA-256 `03a3400518cc76908b969e65c68394febee1054bf7b1ad21eaec39245a0cc6c4`, trained by the code at `14de7fc`
- `LR-seed3/checkpoint.pt`: step 20004864, SHA-256 `10bc3766a23f55878bb77518f3bdb2362cfaa1cd30ad8cc330843051ed1f90bd`, trained by the code at `14de7fc`
- `GLR-seed3/checkpoint.pt`: step 20004864, SHA-256 `aef096008b742d020b7d83ed70a579acbf47503af2c4051ea4e38705d1f00b8c`, trained by the code at `14de7fc`

## Checks

- checks.check_actions (exhaustive): Gunbird's mask keeps exactly 36 of the 144 flat actions, one per direction x shot x bomb combination, none twice; 144 actions enumerated, 36 kept, each of the 36 combinations once
- checks.check_arms (assertion): the settings every trainer builds (PPO, schedule, phase 1, environments, evaluations, kickstart) equal the 2x2's stack-kick, read from its own frozen code, except the changes plan.md names for every arm, and differ between the arms only in gamma, lambda, the rollout with its minibatches and value clipping; an altered arm is found; 50 settings an arm, the five named ones differ; the control is the 2x2's stack-kick with the plan's changes; an altered arm found
- checks.check_blind (assertion): phase 1's own training, picking and judging, on made-up recordings whose frames show the action and whose held-out action frequencies differ from the training ones: the network that sees passes; a blind one from another seed, judged against the blind control, fails; so does it when the judging recording's frequencies are the training ones; nats better than the best constant guess: P995 blind -0.213, P995 blind, usual frequencies -0.048, P995 sees +1.229
- checks.check_ceiling (assertion): a shake-down's projection on the plan's limit goes on and one over it stops before any run; runs slowing down until the projection passes the budget start no new run, let the two going finish, and end in a stop that a resume keeps (finishing an interrupted run) and --accept-projection lifts; a failed phase 1 keeps only the arms that start from it waiting, for that seed, and a run that isn't finite or whose trainer dies a fourth time only itself, until --release names that failure, and a resume that repeats it doesn't release a later one; at the planned speed all 18 start; a scheduler that ignores the budget fails; the slowed run stopped after 10 of 18 runs, at the projection, not the budget; a failed phase 1 and two failed runs held 8; the planted mistake found
- checks.check_gae (reference): gthrl.ppo.gae against a sum worked out term by term (every later step's discounted error, cut at the end of an episode and of the rollout), for each arm's gamma and lambda at 128 and 512 steps; a sum with the lambdas swapped fails; 3 settings at 2 lengths, largest difference 9.9e-14
- checks.check_game (assertion): with two finished runs waiting, each recorded game is played before any final game, is copied, replays to the same score and is in index.jsonl before the final games end; killed workers, a scheduler stopped after the first delivery and started again, and an unfinished copy give one line a run; a changed copy is refused; 2 runs' games, one of them after its worker died, in the index before 6 final games; replayed to 3 and 3 points (13 s)
- checks.check_gpu (assertion): with stand-ins for nvidia-smi: its number is read; one that fails, is missing or says nothing gives no sample and raises nothing; training never asks; a measurement without a single sample is refused; 4 kinds of failure give no sample; a measurement with none is refused
- checks.check_measures (table): on a made-up game worked out by hand: boss points, ships and level at the boss, the steps at level 0, the Ps a lost ship drops and the next one takes, by place, the later ships' steps and the delay to a first bomb, with a P taken by a ship too late to count, a bomb knocked out of a ship, a clear and no boss; on two games of the 2x2's 25M run, where GUNBIRD_GAMMA_STORED names their file (the game's own memory, so it isn't in the repo), the numbers of its boss-fight and power-up analyses (boss points, ships' steps, Ps taken); the RAM reader on memory written by hand; a boss held back by a bomb is counted as late; 3 made-up games; a boss 40 frames late found; 2 stored games as analysed before
- checks.check_order (assertion): simulated runs of random lengths, one or two at once, with interruptions: no arm starts a seed before all six have started the one before, the planned pairs go together while nothing is interrupted, an interrupted run goes first, every run ends once; a queue ordered by arm fails; 200 simulated runs; a queue by arm is refused
- checks.check_overlap (assertion): with the network and a teacher of the same shape, on 2 environment groups, at both rollout lengths, with the updates' kernels of each device and the turns: the update's forward returns the rollout's stored log-probs and values, and the teacher's one long pass its stored logits; a trainer whose stored log-probs are another network's fails; saving and loading mid-fade gives the same weights, optimizer and pull; 3 arms and their teachers on cpu, cuda; the planted other network found
- checks.check_pair (assertion): the shake-down's throwaway runs, through the scheduler and its trainer processes, taking turns at the updates: every weight and the optimizer's state of a run at 128 and of one at 512 steps trained side by side equal the same run's trained alone; one weight moved by one step of its precision is found; on CUDA, where there is one, two phase 1s beside each other are each the same as alone within a tolerance that finds one on other data; C and LR the same beside each other as alone; a moved weight found; on cpu phase 1 within 0, one on other data at 0.003; on cuda phase 1 within 0, one on other data at 0.003
- checks.check_phase1_shared (assertion): two real phase 1s of one seed, trained by the trainers' own code on made-up recordings: every arm's starting policy and frozen teacher are, bit for bit, its phase 1's network, the same one for the five arms at 0.995 and another for GLR; the returns each critic learned are sums worked out step by step at its own gamma; a teacher changed under a started run is refused; 5 arms start from one network and GLR from another, 132 later returns at each gamma; a moved weight refused
- checks.check_progress (assertion): a rename that keeps failing (as Windows does onto a file another process has open) is logged and skipped, a transient one retried; state writes still raise; the shares come from {game: {term: count}} rows; persistent and transient rename failures, a state write that waits and then raises, nested reward terms
- checks.check_protocol (assertion): PROTOCOL holds plan.md's values; training's environments and every evaluation's come from the same EnvSpec; Gunbird's get exactly PROTOCOL with one credit, the evaluation's inside ScrollClock with Gunbird's boss byte and scroll words (plan.md's check_clock) and the reader of the boss measures, never StageClock; training's with neither; 10 settings the same in training and evaluation, one credit, ScrollClock with the boss byte 0x27d
- checks.check_restart (assertion): main() with a run's ledger or state there and no --resume exits naming --resume and leaves every file as it was; with --resume, or in an empty folder, it goes on to entry.Run, which keeps or starts the ledger; refused over a ledger and over a state folder with every file unchanged; a first start and a resume go on, the resume appending to the ledger
- checks.check_reward (table, Hypothesis): the 8 combinations of a score rise, a lost ship and a stage clear as worked by hand, and +1 for 200 and for 10,000 points; on random pairs of RAM readings the reward is the table's rule over the harness's counts; a test-core game's rewards are the rule's and its weighted terms, with a step that scores and loses a ship; versions that add the terms up or pay by size fail; 9 rows; 300 RAM pairs over stage, lives, game_over, playing, score; 600 test-core steps, 14 of them with a score rise and a lost ship; both planted mistakes found
- checks.check_rule (table, simulation): the permutation p against a count over all 924 (6 runs) and 20 (3 runs) splits; passing, winning and separating on and beside every boundary; no winner is possible at 3 seeds; the t quantiles, the pooled and paired intervals against numbers worked out apart; each criterion on and beside its thresholds; and by simulation the plan's figures for false winners, power and separation; 24 boundary cases; 15 of the plan's simulated figures within 0.03
- checks.check_run_code (assertion): in a scratch repository whose src/, run.sh and lib/ change between commits, each run's recorded commit and inputs are those of the commit in its own job.json, not of another run's or of HEAD, and a commit the clone lacks is an error; a lookup at HEAD is found; 4 runs of 2 commits under a third
- checks.check_schedule (assertion): the rate is 2.5e-4 at step 0, half of it at 10M and 0 at 20M; phase 1's steps and the rates that real trainers of every arm log are on that one line, and all arms end on the same step; the pull's weight is 0.5 to 500,000 and 0 from 2.5M; the line of the 2x2 fails; 1952 updates of phase 1 and 6 arms on one line; trainers of C and LR log it and end at the same step
- checks.check_set (assertion): the recordings kept and left out are those of plan.md's table, session by session; the warm-up rule, applied to each attempt's opening, leaves out what the table says it does; the held-out pair is the last two; a set with a recording more, fewer, not exported or in another order, or whose manifest has another hash, is refused before anything trains; 16 recordings kept and 10 left out as in plan.md; 5 wrong sets refused
- checks.check_spawn (assertion): in fresh interpreters: main.py as a spawned process imports it, the environment factory, random play's worker and the scheduler load no torch, and numpy first loads with OPENBLAS_NUM_THREADS=1; a planted torch import and an early numpy are seen; environments, random play and the scheduler are torch-free; both planted mistakes seen
- checks.check_trainers (assertion): a trainer that ends, dies, falls silent or ignores a stop is seen as what it is and leaves no process behind, its own children included; one left by an earlier scheduler is killed before its run starts again; a trainer whose scheduler is gone knows it; an end, a death, silence, a stop obeyed and ignored, an orphan and a dead scheduler
- checks.check_vclip (reference): on one update of one minibatch by a trainer of V, the logged value loss is half the plain squared error worked out from the rollout; C's, on the same rollout, is the clipped one; each differs from the other's formula; V 1.7450 (plain), C 1.8850 (clipped)

## Deviations from the plan

- **A first attempt stopped at its own gate.** It ran on the harness's older FBNeo build (of 2026-12-05) by a mistake
  in the launch script, and its shake-down projected 4,487 min, over the plan's 4,380 (73 h). It stopped before any
  phase 1 began, after 31 min, which count against the budget. With the Supervisor's go-ahead the run started again
  in a fresh clone of the same commit on the core the harness pins; its random play matched the recordings in
  100 of 100 games, and its shake-down projected 3,850 min. Nothing of the first attempt is in these results.
- **A measure added after the plan:** the steps a ship plays at the boss (Reading). It is informational and
  changes no verdict; it uses only the final games' stored numbers, with no new runs and no change to src/.
- results.json marks the research commit dirty. The launch script refused to start unless src/, run.sh,
  requirements.txt, lib/ and plan.md were clean, the run's own record says clean at its start (`invocations`), and
  the `inputs` fingerprint equals this commit's. The mark was made at the end, when the run had just written
  games.csv and training.csv, which git didn't know yet. The run was exploratory (plan.md), so its verdicts are `inconclusive` with
  the criterion's outcome in the evidence.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> GUNBIRD_GAMMA_STORED=<the stored games' .npz> ./run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --demos <the demo set> --games-dir <a folder for the recorded games> --ram-cap-gb 24 --exploratory`; a resume repeats every argument plus `--resume`.
It needs the exported recordings, which run.sh can't remake. No reproduction is planned (plan.md, "Budget"), and one would be a new sample, not a repeat.

Expected wall clock: about 63.0 h.
Tolerances (plan.md): `lambda_reach: 80`; `lambda_clear: 80`; `vclip_lo: 80`; `vclip_hi: 80`; `rollout_lo: 60`; `rollout_hi: 60`; `gamma_clear: 80`; `gamma_reach: 80`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- **Core:** FBNeo at commit 432bf59d2172bcc34c871f487d2edd0619061002 (the harness's cores.lock),
  fbneo_libretro.dll SHA-256 e57638a138b16d4730735ac4a7dc4ab00e5fbe5d3798f7fc572f936c221c2747, checked by the
  launch script at every start.
- **Budget:** 3493 min of the run plus 31 of the stopped attempt, 3524 of the plan's 4,860.
- Zoey was sent a clip of each arm's seed-1 run at 19M. The clips are the game's own output and stay out of the repo.
- `analysis/reading.py` wrote the Reading, these notes and the deviations onto the run's own results.md;
  `analysis/bridge.py` wrote `analysis/bridge.json`.

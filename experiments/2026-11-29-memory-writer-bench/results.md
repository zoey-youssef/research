# Memory-writer benchmark (D6): results

Experiment `2026-11-29-memory-writer-bench`, run on 2026-12-03 at research `fbd48d2` (code id `inputs.src` `a348bc7`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

Arm L is `Qwen3.6-35B-A3B-UD-Q4_K_M.gguf` (server profile `np3`). The D6 rule on tier S: **L fails** (f1 bar 0.9396; conditions f1 fails, deadly fails, learning ok, x18 ok, schema ok). R0 is descriptive (Decision D6-R0); C6 and C8 are reported without a verdict (D6-R1).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|
| shinn2023reflexion#C1 | supports | learning_gain_l 0.2432 [0.1998, 0.2850] (95%, n 48 tier S histories); criterion: supports if _lo > 0 and >= 0.05, contradicts if _hi < 0.02 |
| tan2025cradle#C4 | supports | vlm_loc_recall 0.1228 [0.0945, 0.1525] over 505 ground-truth objects in 200 frames; criterion: supports if < 0.5, contradicts if >= 0.8 |

## Metrics

Suffixes: none = tier S (48 histories, name withheld); `_s_overlap` = tier S scored against the overlap-based oracle; `_r0w` / `_r0n` = R0 name withheld / shown (12 histories, 2 repeats), with `_<game>` per game; `lh` = the history-only ablation. Intervals are 95% percentile bootstraps (seed 20261129).

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| deadly_recall_c | 0.6615 | 1 | 48 |  |
| deadly_recall_c_r0n | 0.7854 | 1 | 12 |  |
| deadly_recall_c_r0n_gunbird | 1 | 1 | 6 |  |
| deadly_recall_c_r0n_s1945 | 0.5707 | 1 | 6 |  |
| deadly_recall_c_r0w | 0.7854 | 1 | 12 |  |
| deadly_recall_c_r0w_gunbird | 1 | 1 | 6 |  |
| deadly_recall_c_r0w_s1945 | 0.5707 | 1 | 6 |  |
| deadly_recall_c_s_overlap | 0.6247 | 1 | 48 |  |
| deadly_recall_e | 0.9557 | 1 | 48 |  |
| deadly_recall_e_r0n | 0.948 | 1 | 12 |  |
| deadly_recall_e_r0n_gunbird | 1 | 1 | 6 |  |
| deadly_recall_e_r0n_s1945 | 0.896 | 1 | 6 |  |
| deadly_recall_e_r0w | 0.948 | 1 | 12 |  |
| deadly_recall_e_r0w_gunbird | 1 | 1 | 6 |  |
| deadly_recall_e_r0w_s1945 | 0.896 | 1 | 6 |  |
| deadly_recall_e_s_overlap | 0.9023 | 1 | 48 |  |
| deadly_recall_l | 0.8338 | 1 | 48 |  |
| deadly_recall_l_r0n | 0.7439 | 1 | 12 |  |
| deadly_recall_l_r0n_gunbird | 0.9747 | 1 | 6 |  |
| deadly_recall_l_r0n_s1945 | 0.5131 | 1 | 6 |  |
| deadly_recall_l_r0w | 0.6442 | 1 | 12 |  |
| deadly_recall_l_r0w_gunbird | 0.8304 | 1 | 6 |  |
| deadly_recall_l_r0w_s1945 | 0.4581 | 1 | 6 |  |
| deadly_recall_l_s_overlap | 0.8074 | 1 | 48 |  |
| deadly_recall_lh_r0w | 0.8089 | 1 | 12 |  |
| deadly_recall_lh_r0w_gunbird | 1 | 1 | 6 |  |
| deadly_recall_lh_r0w_s1945 | 0.6178 | 1 | 6 |  |
| deadly_recall_o | 1 | 1 | 48 |  |
| deadly_recall_o_r0n | 1 | 1 | 12 |  |
| deadly_recall_o_r0n_gunbird | 1 | 1 | 6 |  |
| deadly_recall_o_r0n_s1945 | 1 | 1 | 6 |  |
| deadly_recall_o_r0w | 1 | 1 | 12 |  |
| deadly_recall_o_r0w_gunbird | 1 | 1 | 6 |  |
| deadly_recall_o_r0w_s1945 | 1 | 1 | 6 |  |
| deadly_recall_o_s_overlap | 0.9023 | 1 | 48 |  |
| decode_tok_s_per_slot_l | 19.17 | tok/s | 768 |  |
| f1_at1_c | 0.6066 | 1 | 48 |  |
| f1_at1_c_r0n | 0.3697 | 1 | 12 |  |
| f1_at1_c_r0n_gunbird | 0.3606 | 1 | 6 |  |
| f1_at1_c_r0n_s1945 | 0.3787 | 1 | 6 |  |
| f1_at1_c_r0w | 0.3697 | 1 | 12 |  |
| f1_at1_c_r0w_gunbird | 0.3606 | 1 | 6 |  |
| f1_at1_c_r0w_s1945 | 0.3787 | 1 | 6 |  |
| f1_at1_c_s_overlap | 0.5996 | 1 | 48 |  |
| f1_at1_e | 0.7613 | 1 | 48 |  |
| f1_at1_e_r0n | 0.4889 | 1 | 12 |  |
| f1_at1_e_r0n_gunbird | 0.5285 | 1 | 6 |  |
| f1_at1_e_r0n_s1945 | 0.4493 | 1 | 6 |  |
| f1_at1_e_r0w | 0.4889 | 1 | 12 |  |
| f1_at1_e_r0w_gunbird | 0.5285 | 1 | 6 |  |
| f1_at1_e_r0w_s1945 | 0.4493 | 1 | 6 |  |
| f1_at1_e_s_overlap | 0.7493 | 1 | 48 |  |
| f1_at1_l | 0.5397 | 1 | 48 |  |
| f1_at1_l_r0n | 0.3438 | 1 | 12 |  |
| f1_at1_l_r0n_gunbird | 0.3547 | 1 | 6 |  |
| f1_at1_l_r0n_s1945 | 0.3329 | 1 | 6 |  |
| f1_at1_l_r0w | 0.3581 | 1 | 12 |  |
| f1_at1_l_r0w_gunbird | 0.3648 | 1 | 6 |  |
| f1_at1_l_r0w_s1945 | 0.3514 | 1 | 6 |  |
| f1_at1_l_s_overlap | 0.5346 | 1 | 48 |  |
| f1_at1_lh_r0w | 0.3771 | 1 | 12 |  |
| f1_at1_lh_r0w_gunbird | 0.437 | 1 | 6 |  |
| f1_at1_lh_r0w_s1945 | 0.3171 | 1 | 6 |  |
| f1_at1_o | 1 | 1 | 48 |  |
| f1_at1_o_r0n | 1 | 1 | 12 |  |
| f1_at1_o_r0n_gunbird | 1 | 1 | 6 |  |
| f1_at1_o_r0n_s1945 | 1 | 1 | 6 |  |
| f1_at1_o_r0w | 1 | 1 | 12 |  |
| f1_at1_o_r0w_gunbird | 1 | 1 | 6 |  |
| f1_at1_o_r0w_s1945 | 1 | 1 | 6 |  |
| f1_at1_o_s_overlap | 0.97 | 1 | 48 |  |
| f1_at8_c | 0.8396 | 1 | 48 |  |
| f1_at8_c_r0n | 0.6072 | 1 | 12 |  |
| f1_at8_c_r0n_gunbird | 0.6317 | 1 | 6 |  |
| f1_at8_c_r0n_s1945 | 0.5828 | 1 | 6 |  |
| f1_at8_c_r0w | 0.6072 | 1 | 12 |  |
| f1_at8_c_r0w_gunbird | 0.6317 | 1 | 6 |  |
| f1_at8_c_r0w_s1945 | 0.5828 | 1 | 6 |  |
| f1_at8_c_s_overlap | 0.8367 | 1 | 48 |  |
| f1_at8_e | 0.9917 | 1 | 48 |  |
| f1_at8_e_r0n | 0.8657 | 1 | 12 |  |
| f1_at8_e_r0n_gunbird | 0.8882 | 1 | 6 |  |
| f1_at8_e_r0n_s1945 | 0.8433 | 1 | 6 |  |
| f1_at8_e_r0w | 0.8657 | 1 | 12 |  |
| f1_at8_e_r0w_gunbird | 0.8882 | 1 | 6 |  |
| f1_at8_e_r0w_s1945 | 0.8433 | 1 | 6 |  |
| f1_at8_e_s_overlap | 0.9767 | 1 | 48 |  |
| f1_at8_l | 0.7829 | 1 | 48 |  |
| f1_at8_l_r0n | 0.4667 | 1 | 12 |  |
| f1_at8_l_r0n_gunbird | 0.5197 | 1 | 6 |  |
| f1_at8_l_r0n_s1945 | 0.4138 | 1 | 6 |  |
| f1_at8_l_r0w | 0.4669 | 1 | 12 |  |
| f1_at8_l_r0w_gunbird | 0.5171 | 1 | 6 |  |
| f1_at8_l_r0w_s1945 | 0.4167 | 1 | 6 |  |
| f1_at8_l_s_overlap | 0.7763 | 1 | 48 |  |
| f1_at8_lh_r0w | 0.4152 | 1 | 12 |  |
| f1_at8_lh_r0w_gunbird | 0.4284 | 1 | 6 |  |
| f1_at8_lh_r0w_s1945 | 0.402 | 1 | 6 |  |
| f1_at8_o | 1 | 1 | 48 |  |
| f1_at8_o_r0n | 1 | 1 | 12 |  |
| f1_at8_o_r0n_gunbird | 1 | 1 | 6 |  |
| f1_at8_o_r0n_s1945 | 1 | 1 | 6 |  |
| f1_at8_o_r0w | 1 | 1 | 12 |  |
| f1_at8_o_r0w_gunbird | 1 | 1 | 6 |  |
| f1_at8_o_r0w_s1945 | 1 | 1 | 6 |  |
| f1_at8_o_s_overlap | 0.97 | 1 | 48 |  |
| f1_probe_l | 0.3321 | 1 | 48 |  |
| f1_probe_l_r0n | 0.3732 | 1 | 12 |  |
| f1_probe_l_r0w | 0.2556 | 1 | 12 |  |
| false_harmless_c | 0 | 1 | 48 |  |
| false_harmless_c_r0n | 0 | 1 | 12 |  |
| false_harmless_c_r0n_gunbird | 0 | 1 | 6 |  |
| false_harmless_c_r0n_s1945 | 0 | 1 | 6 |  |
| false_harmless_c_r0w | 0 | 1 | 12 |  |
| false_harmless_c_r0w_gunbird | 0 | 1 | 6 |  |
| false_harmless_c_r0w_s1945 | 0 | 1 | 6 |  |
| false_harmless_c_s_overlap | 0 | 1 | 48 |  |
| false_harmless_e | 0 | 1 | 48 |  |
| false_harmless_e_r0n | 0 | 1 | 12 |  |
| false_harmless_e_r0n_gunbird | 0 | 1 | 6 |  |
| false_harmless_e_r0n_s1945 | 0 | 1 | 6 |  |
| false_harmless_e_r0w | 0 | 1 | 12 |  |
| false_harmless_e_r0w_gunbird | 0 | 1 | 6 |  |
| false_harmless_e_r0w_s1945 | 0 | 1 | 6 |  |
| false_harmless_e_s_overlap | 0.09656 | 1 | 48 |  |
| false_harmless_l | 0.06628 | 1 | 48 |  |
| false_harmless_l_r0n | 0.1232 | 1 | 12 |  |
| false_harmless_l_r0n_gunbird | 0.02532 | 1 | 6 |  |
| false_harmless_l_r0n_s1945 | 0.221 | 1 | 6 |  |
| false_harmless_l_r0w | 0.1366 | 1 | 12 |  |
| false_harmless_l_r0w_gunbird | 0.09297 | 1 | 6 |  |
| false_harmless_l_r0w_s1945 | 0.1801 | 1 | 6 |  |
| false_harmless_l_s_overlap | 0.1255 | 1 | 48 |  |
| false_harmless_lh_r0w | 0.01971 | 1 | 12 |  |
| false_harmless_lh_r0w_gunbird | 0 | 1 | 6 |  |
| false_harmless_lh_r0w_s1945 | 0.03943 | 1 | 6 |  |
| false_harmless_o | 0 | 1 | 48 |  |
| false_harmless_o_r0n | 0 | 1 | 12 |  |
| false_harmless_o_r0n_gunbird | 0 | 1 | 6 |  |
| false_harmless_o_r0n_s1945 | 0 | 1 | 6 |  |
| false_harmless_o_r0w | 0 | 1 | 12 |  |
| false_harmless_o_r0w_gunbird | 0 | 1 | 6 |  |
| false_harmless_o_r0w_s1945 | 0 | 1 | 6 |  |
| false_harmless_o_s_overlap | 0.09656 | 1 | 48 |  |
| leakage_gap_l | -0.316 | 1 | 12 |  |
| learning_gain_c | 0.233 | 1 | 48 | [0.2002, 0.2683] at 0.95 |
| learning_gain_c_hi | 0.2683 | 1 | 48 |  |
| learning_gain_c_lo | 0.2002 | 1 | 48 |  |
| learning_gain_c_r0n | 0.2376 | 1 | 12 | [0.1782, 0.3147] at 0.95 |
| learning_gain_c_r0n_gunbird | 0.2711 | 1 | 6 | [0.172, 0.4118] at 0.95 |
| learning_gain_c_r0n_gunbird_hi | 0.4118 | 1 | 6 |  |
| learning_gain_c_r0n_gunbird_lo | 0.172 | 1 | 6 |  |
| learning_gain_c_r0n_hi | 0.3147 | 1 | 12 |  |
| learning_gain_c_r0n_lo | 0.1782 | 1 | 12 |  |
| learning_gain_c_r0n_s1945 | 0.2041 | 1 | 6 | [0.1488, 0.2546] at 0.95 |
| learning_gain_c_r0n_s1945_hi | 0.2546 | 1 | 6 |  |
| learning_gain_c_r0n_s1945_lo | 0.1488 | 1 | 6 |  |
| learning_gain_c_r0w | 0.2376 | 1 | 12 | [0.1782, 0.3147] at 0.95 |
| learning_gain_c_r0w_gunbird | 0.2711 | 1 | 6 | [0.172, 0.4118] at 0.95 |
| learning_gain_c_r0w_gunbird_hi | 0.4118 | 1 | 6 |  |
| learning_gain_c_r0w_gunbird_lo | 0.172 | 1 | 6 |  |
| learning_gain_c_r0w_hi | 0.3147 | 1 | 12 |  |
| learning_gain_c_r0w_lo | 0.1782 | 1 | 12 |  |
| learning_gain_c_r0w_s1945 | 0.2041 | 1 | 6 | [0.1488, 0.2546] at 0.95 |
| learning_gain_c_r0w_s1945_hi | 0.2546 | 1 | 6 |  |
| learning_gain_c_r0w_s1945_lo | 0.1488 | 1 | 6 |  |
| learning_gain_c_s_overlap | 0.2372 | 1 | 48 | [0.2088, 0.2691] at 0.95 |
| learning_gain_c_s_overlap_hi | 0.2691 | 1 | 48 |  |
| learning_gain_c_s_overlap_lo | 0.2088 | 1 | 48 |  |
| learning_gain_e | 0.2305 | 1 | 48 | [0.2072, 0.2557] at 0.95 |
| learning_gain_e_hi | 0.2557 | 1 | 48 |  |
| learning_gain_e_lo | 0.2072 | 1 | 48 |  |
| learning_gain_e_r0n | 0.3768 | 1 | 12 | [0.2703, 0.4776] at 0.95 |
| learning_gain_e_r0n_gunbird | 0.3597 | 1 | 6 | [0.1973, 0.5112] at 0.95 |
| learning_gain_e_r0n_gunbird_hi | 0.5112 | 1 | 6 |  |
| learning_gain_e_r0n_gunbird_lo | 0.1973 | 1 | 6 |  |
| learning_gain_e_r0n_hi | 0.4776 | 1 | 12 |  |
| learning_gain_e_r0n_lo | 0.2703 | 1 | 12 |  |
| learning_gain_e_r0n_s1945 | 0.394 | 1 | 6 | [0.2607, 0.5143] at 0.95 |
| learning_gain_e_r0n_s1945_hi | 0.5143 | 1 | 6 |  |
| learning_gain_e_r0n_s1945_lo | 0.2607 | 1 | 6 |  |
| learning_gain_e_r0w | 0.3768 | 1 | 12 | [0.2703, 0.4776] at 0.95 |
| learning_gain_e_r0w_gunbird | 0.3597 | 1 | 6 | [0.1973, 0.5112] at 0.95 |
| learning_gain_e_r0w_gunbird_hi | 0.5112 | 1 | 6 |  |
| learning_gain_e_r0w_gunbird_lo | 0.1973 | 1 | 6 |  |
| learning_gain_e_r0w_hi | 0.4776 | 1 | 12 |  |
| learning_gain_e_r0w_lo | 0.2703 | 1 | 12 |  |
| learning_gain_e_r0w_s1945 | 0.394 | 1 | 6 | [0.2607, 0.5143] at 0.95 |
| learning_gain_e_r0w_s1945_hi | 0.5143 | 1 | 6 |  |
| learning_gain_e_r0w_s1945_lo | 0.2607 | 1 | 6 |  |
| learning_gain_e_s_overlap | 0.2274 | 1 | 48 | [0.2039, 0.2529] at 0.95 |
| learning_gain_e_s_overlap_hi | 0.2529 | 1 | 48 |  |
| learning_gain_e_s_overlap_lo | 0.2039 | 1 | 48 |  |
| learning_gain_l | 0.2432 | 1 | 48 | [0.1998, 0.285] at 0.95 |
| learning_gain_l_hi | 0.285 | 1 | 48 |  |
| learning_gain_l_lo | 0.1998 | 1 | 48 |  |
| learning_gain_l_r0n | 0.123 | 1 | 12 | [0.08455, 0.1621] at 0.95 |
| learning_gain_l_r0n_gunbird | 0.165 | 1 | 6 | [0.09674, 0.2364] at 0.95 |
| learning_gain_l_r0n_gunbird_hi | 0.2364 | 1 | 6 |  |
| learning_gain_l_r0n_gunbird_lo | 0.09674 | 1 | 6 |  |
| learning_gain_l_r0n_hi | 0.1621 | 1 | 12 |  |
| learning_gain_l_r0n_lo | 0.08455 | 1 | 12 |  |
| learning_gain_l_r0n_s1945 | 0.08093 | 1 | 6 | [0.04531, 0.1109] at 0.95 |
| learning_gain_l_r0n_s1945_hi | 0.1109 | 1 | 6 |  |
| learning_gain_l_r0n_s1945_lo | 0.04531 | 1 | 6 |  |
| learning_gain_l_r0w | 0.1088 | 1 | 12 | [0.06415, 0.1589] at 0.95 |
| learning_gain_l_r0w_gunbird | 0.1524 | 1 | 6 | [0.08937, 0.2129] at 0.95 |
| learning_gain_l_r0w_gunbird_hi | 0.2129 | 1 | 6 |  |
| learning_gain_l_r0w_gunbird_lo | 0.08937 | 1 | 6 |  |
| learning_gain_l_r0w_hi | 0.1589 | 1 | 12 |  |
| learning_gain_l_r0w_lo | 0.06415 | 1 | 12 |  |
| learning_gain_l_r0w_s1945 | 0.0653 | 1 | 6 | [0.006779, 0.1434] at 0.95 |
| learning_gain_l_r0w_s1945_hi | 0.1434 | 1 | 6 |  |
| learning_gain_l_r0w_s1945_lo | 0.006779 | 1 | 6 |  |
| learning_gain_l_s_overlap | 0.2417 | 1 | 48 | [0.1984, 0.2845] at 0.95 |
| learning_gain_l_s_overlap_hi | 0.2845 | 1 | 48 |  |
| learning_gain_l_s_overlap_lo | 0.1984 | 1 | 48 |  |
| learning_gain_lh_r0w | 0.03812 | 1 | 12 | [-0.0147, 0.0952] at 0.95 |
| learning_gain_lh_r0w_gunbird | -0.008649 | 1 | 6 | [-0.04749, 0.03335] at 0.95 |
| learning_gain_lh_r0w_gunbird_hi | 0.03335 | 1 | 6 |  |
| learning_gain_lh_r0w_gunbird_lo | -0.04749 | 1 | 6 |  |
| learning_gain_lh_r0w_hi | 0.0952 | 1 | 12 |  |
| learning_gain_lh_r0w_lo | -0.0147 | 1 | 12 |  |
| learning_gain_lh_r0w_s1945 | 0.08489 | 1 | 6 | [-0.0123, 0.1812] at 0.95 |
| learning_gain_lh_r0w_s1945_hi | 0.1812 | 1 | 6 |  |
| learning_gain_lh_r0w_s1945_lo | -0.0123 | 1 | 6 |  |
| learning_gain_o | 0 | 1 | 48 | [0, 0] at 0.95 |
| learning_gain_o_hi | 0 | 1 | 48 |  |
| learning_gain_o_lo | 0 | 1 | 48 |  |
| learning_gain_o_r0n | 0 | 1 | 12 | [0, 0] at 0.95 |
| learning_gain_o_r0n_gunbird | 0 | 1 | 6 | [0, 0] at 0.95 |
| learning_gain_o_r0n_gunbird_hi | 0 | 1 | 6 |  |
| learning_gain_o_r0n_gunbird_lo | 0 | 1 | 6 |  |
| learning_gain_o_r0n_hi | 0 | 1 | 12 |  |
| learning_gain_o_r0n_lo | 0 | 1 | 12 |  |
| learning_gain_o_r0n_s1945 | 0 | 1 | 6 | [0, 0] at 0.95 |
| learning_gain_o_r0n_s1945_hi | 0 | 1 | 6 |  |
| learning_gain_o_r0n_s1945_lo | 0 | 1 | 6 |  |
| learning_gain_o_r0w | 0 | 1 | 12 | [0, 0] at 0.95 |
| learning_gain_o_r0w_gunbird | 0 | 1 | 6 | [0, 0] at 0.95 |
| learning_gain_o_r0w_gunbird_hi | 0 | 1 | 6 |  |
| learning_gain_o_r0w_gunbird_lo | 0 | 1 | 6 |  |
| learning_gain_o_r0w_hi | 0 | 1 | 12 |  |
| learning_gain_o_r0w_lo | 0 | 1 | 12 |  |
| learning_gain_o_r0w_s1945 | 0 | 1 | 6 | [0, 0] at 0.95 |
| learning_gain_o_r0w_s1945_hi | 0 | 1 | 6 |  |
| learning_gain_o_r0w_s1945_lo | 0 | 1 | 6 |  |
| learning_gain_o_s_overlap | 0 | 1 | 48 | [0, 0] at 0.95 |
| learning_gain_o_s_overlap_hi | 0 | 1 | 48 |  |
| learning_gain_o_s_overlap_lo | 0 | 1 | 48 |  |
| name_shown_gain_l | -0.00019 | 1 | 12 |  |
| overlap_oracle_shift_l | -0.006612 | 1 | 48 |  |
| reflection_gain_l | 0.05173 | 1 | 12 | [-0.0105, 0.1052] at 0.95 |
| reflection_gain_l_hi | 0.1052 | 1 | 12 |  |
| reflection_gain_l_lo | -0.0105 | 1 | 12 |  |
| schema_valid_l | 1 | 1 | 384 |  |
| schema_valid_l_r0n | 1 | 1 | 192 |  |
| schema_valid_l_r0w | 1 | 1 | 192 |  |
| schema_valid_lh | 1 | 1 | 192 |  |
| schema_valid_lp | 1 | 1 | 56 |  |
| schema_valid_lv | 1 | 1 | 200 |  |
| schema_valid_lx | 1 | 1 | 24 |  |
| schema_valid_x18 | 1 | 1 | 360 |  |
| transfer_gain_l | -0.0261 | 1 | 12 | [-0.08268, 0.03083] at 0.95 |
| transfer_gain_l_hi | 0.03083 | 1 | 12 |  |
| transfer_gain_l_lo | -0.08268 | 1 | 12 |  |
| truncated_share_l | 0.0026 | 1 | 384 |  |
| truncated_share_l_r0n | 0.0052 | 1 | 192 |  |
| truncated_share_l_r0w | 0 | 1 | 192 |  |
| truncated_share_lh | 0.0104 | 1 | 192 |  |
| truncated_share_lp | 0 | 1 | 56 |  |
| truncated_share_lx | 0 | 1 | 24 |  |
| truncated_share_x18 | 0 | 1 | 360 |  |
| vlm_frames | 200 | frames | 200 |  |
| vlm_loc_precision | 0.1813 | 1 | 342 |  |
| vlm_loc_recall | 0.1228 | 1 | 505 | [0.09449, 0.1525] at 0.95 |
| vlm_loc_recall_gunbird | 0.1394 | 1 | 251 |  |
| vlm_loc_recall_s1945 | 0.1063 | 1 | 254 |  |
| x18_ambiguous_ok_l | 0.5333 | 1 | 10 |  |
| x18_exact_l | 0.9142 | 1 | 101 |  |
| x18_no_collateral_l | 0.9901 | 1 | 101 |  |

F1 after attempt 8 against completion tokens (thinking plus answer) per tier S history: Pearson r -0.1835 (n 48).

| Token tercile | Mean tokens | Mean f1@8 | n |
|---|---|---|---|
| 1 | 2377 | 0.8044 | 16 |
| 2 | 2423 | 0.7632 | 16 |
| 3 | 2664 | 0.7812 | 16 |

Payloads to TheaterPC per arm (calls, bytes out, completion tokens): L 768 / 10128523 / 1906510; Lh 192 / 3902208 / 553441; Lp 56 / 553515 / 186505; Lv 200 / 12333813 / 420222; Lx 24 / 334517 / 65726; X18 360 / 2797089 / 408204. Nothing went to an API.

## Checks

- checks/check_clients_stub.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_guard.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_oracle_case.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_prompt.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_rollouts.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_runner.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_schema_export.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_scorer_cases.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_scorer_props.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_synth_determinism.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_vision.py: passed (run.sh runs every check before the run; any failure stops it)
- checks/check_x18_prompts.py: passed (run.sh runs every check before the run; any failure stops it)
- load check (deployment): canned S game, L f1 1 against the 0.9 minimum

## Deviations from the plan

- D6-THINK a (user-approved): llama-server runs with `--reasoning-budget-message` ("Thinking budget reached. Stop thinking and answer now with the JSON object."), keeping the 2,048-token thinking budget; the pilot's A/B without the message on the 5 pilot S games is descriptive (pilot.json `ab`).
- D6-FALLBACK a (user-approved): the fallback rule's tok/s is measured per slot at the pilot's real load; under 15 the pilot retried with `-np 3` before falling back to the 9B.
- X18: unambiguous R0 prompts whose expected edits already hold on the real R0 oracle (no-ops) are scored apart from `x18_exact_l` (`desc.x18.noop`), since a correct no-op edit set can't be told from doing nothing.
- R0 exposure weights are per history (the frames of that history's 8 attempts), as on tier S.
- Arm H (the brief's) isn't run: the plan has no such arm; the supervisor's brief named it in error.
- D6-DISK (user-approved (a), 2026-12-02): the Mac output cap is 7.5 GB, not the plan's 3.0 GB, since the R0 shards measured 4.9-5.3 GB (7.1 GB at the rollouts' peak).
- R0's sprite-only oracle is a death-timing agreement check (the player's track lost for 30 frames), not the plan's explosion-code cue (src/README.md caveats).
- R0 zero-attempt probes run once per game and condition (k = 0 descriptors don't depend on the history), 2 repeats: 8 calls, scored against every history of the game.
- Lv runs on its own server config (`lv` profile: 1 slot, 16K context, `--n-cpu-moe 31`, `--mmproj`): the projector and the image tokens don't fit the 4-slot text config's VRAM on the NVIDIA GeForce RTX 3080's 10 GB card. The config is recorded in `env.servers.lv`.
- Lv frames are turned to the player's orientation before they're sent (the plan says native resolution; the board stores these vertical shooters sideways): the quarter turn comes from the game's up that `extract.r0` fits from the inputs, since the harness's `orientation` flag is still a stub (0) for both games. The player's position and the truths are moved into the turned frame.

## Figures

- none

## Reproduce

```sh
WB_HARNESS=<harness checkout> WB_ROM_DIR=~/roms WB_UV_BIN=<uv dir> WB_HOST=theaterpc experiments/2026-11-29-memory-writer-bench/run.sh --full --profile np3
```

The PC's server setup (plan, "Where it runs") and the GPU slot are needed; the model files' sha256 must match `bench/server.py`. Expected wall clock: about 18.2 h.
Tolerances (plan.md): `learning_gain_l: 0.05`; `learning_gain_l_lo: 0.06`; `learning_gain_l_hi: 0.06`; `reflection_gain_l: 0.05`; `reflection_gain_l_lo: 0.06`; `reflection_gain_l_hi: 0.06`; `transfer_gain_l: 0.04`; `transfer_gain_l_lo: 0.05`; `transfer_gain_l_hi: 0.05`; `vlm_loc_recall: 0.08`; `f1_at8_l: 0.05`; `f1_at8_c: 0`; `f1_at8_e: 0`; `deadly_recall_l: 0.06`; `false_harmless_l: 0.05`; `x18_exact_l: 0.04`; `x18_no_collateral_l: 0.03`; `schema_valid_l: 0.02`.
A rerun reproduces when every criterion's verdict and the rule's L outcome are unchanged and each toleranced metric is within its tolerance.

### Reproduction runs

The run above (run 1, 2026-12-02 to 03) was reproduced twice at the same `inputs` (src a348bc7, run.sh 76d5c17, requirements.txt ef114c8), each from an empty `runs/` with the command above: run 2 (2026-12-03, 1,063 min) and run 3 (2026-12-04 to 05, resumed three times from its own stored calls after two Mac-to-PC connection drops and a disk guard stop). By the rule above, **neither rerun reproduces run 1**. `results.json` keeps run 1 as recorded, by the user's decision (w9-record a, 2026-12-06), and the plan's tolerances and verdicts are unchanged.

- **Both claim verdicts and the D6 rule outcome reproduce in all three runs**: shinn2023reflexion#C1 and tan2025cradle#C4 are supported, and the rule fails on tier S and on R0 (name withheld, descriptive), with the same conditions failing (F1 and deadly recall) in every run.
- **Four toleranced metrics vary beyond plan.md's tolerances**: `transfer_gain_l` and its CI bounds `transfer_gain_l_lo` and `transfer_gain_l_hi` (C8, descriptive only under D6-R1), and `deadly_recall_l` (a rule metric; it fails its condition in every run). Only the L, Lh, Lx, Lv and X18 metrics differ between the runs; every C, E and O arm metric, the seeds and the `inputs` are byte-identical, so the rollouts and tiers match and the variance is in the local model's generations. Lv's outputs differ in both reruns (340 predicted objects in run 2 against 342 in run 1), though `vlm_loc_recall` moved only in run 3, within its tolerance. The cause is not established: plan.md fixes each request's sampling seed, so identical requests should give identical text. One candidate, not tested, is llama-server's batched decoding across parallel slots not being bit-deterministic.
- **Every transfer CI contains 0**, so the descriptive reading of C8 (no evidence of transfer) is the same in all three runs.

Values from the three runs' `results.json` (runs 2 and 3 kept outside the repository), against plan.md's tolerances; the diff column is the larger of the two reruns' differences from run 1:

| metric | run 1 (recorded) | run 2 | run 3 | max abs. diff from run 1 | tolerance | within in runs 2 / 3 |
|---|---|---|---|---|---|---|
| `learning_gain_l` | 0.2432 | 0.2106 | 0.1937 | 0.0495 | 0.05 | yes / yes |
| `learning_gain_l_lo` | 0.1998 | 0.1686 | 0.1444 | 0.0554 | 0.06 | yes / yes |
| `learning_gain_l_hi` | 0.2850 | 0.2552 | 0.2438 | 0.0412 | 0.06 | yes / yes |
| `reflection_gain_l` | 0.0517 | 0.0508 | 0.0562 | 0.0045 | 0.05 | yes / yes |
| `reflection_gain_l_lo` | -0.0105 | 0.0015 | 0.0195 | 0.0300 | 0.06 | yes / yes |
| `reflection_gain_l_hi` | 0.1052 | 0.1000 | 0.0921 | 0.0131 | 0.06 | yes / yes |
| **transfer_gain_l** | -0.0261 | 0.0099 | 0.0257 | 0.0518 | 0.04 | yes / **no** |
| **transfer_gain_l_lo** | -0.0827 | -0.0250 | -0.0326 | 0.0577 | 0.05 | **no** / **no** |
| **transfer_gain_l_hi** | 0.0308 | 0.0444 | 0.0836 | 0.0528 | 0.05 | yes / **no** |
| `vlm_loc_recall` | 0.1228 | 0.1228 | 0.1307 | 0.0079 | 0.08 | yes / yes |
| `f1_at8_l` | 0.7829 | 0.7543 | 0.7601 | 0.0287 | 0.05 | yes / yes |
| `f1_at8_c` | 0.8396 | 0.8396 | 0.8396 | 0.0000 | 0 | yes / yes |
| `f1_at8_e` | 0.9917 | 0.9917 | 0.9917 | 0.0000 | 0 | yes / yes |
| **deadly_recall_l** | 0.8338 | 0.8439 | 0.7695 | 0.0644 | 0.06 | yes / **no** |
| `false_harmless_l` | 0.0663 | 0.0594 | 0.1016 | 0.0353 | 0.05 | yes / yes |
| `x18_exact_l` | 0.9142 | 0.9043 | 0.9142 | 0.0099 | 0.04 | yes / yes |
| `x18_no_collateral_l` | 0.9901 | 0.9967 | 1.0000 | 0.0099 | 0.03 | yes / yes |
| `schema_valid_l` | 1.0000 | 0.9974 | 1.0000 | 0.0026 | 0.02 | yes / yes |

| run | shinn2023reflexion#C1 | tan2025cradle#C4 | D6 rule, S | D6 rule, R0 name withheld (descriptive) |
|---|---|---|---|---|
| 1 | supports | supports | fails | fails |
| 2 | supports | supports | fails | fails |
| 3 | supports | supports | fails | fails |

Transfer gain (C8, descriptive), value [95% CI], n:

- run 1: -0.0261 [-0.0827, 0.0308], n 12
- run 2: 0.0099 [-0.0250, 0.0444], n 12
- run 3: 0.0257 [-0.0326, 0.0836], n 12

## Notes

### Caveats

- **The tier S and R0 oracles differ in label noise.** A death's `cause` on tier S is the true
  killer. On R0 it is the cluster overlapping the player at the lives decrement (the one with
  the most of its box on the player, ground excluded), because RAM gives no killer. About 15% of S deaths have a killer that doesn't overlap the player
  (`synth/generate.py`, `OVERLAP_KILLER_P`), so S labels are cleaner than R0's.
  - The leakage comparison (known-game R0 F1 minus tier S F1 > 0.15) therefore also carries
    R0's label noise.
  - The direction depends on the writer. An evidence-faithful writer scores higher against an
    overlap oracle, which inflates the gap, and a writer whose priors name the true killer
    scores lower on R0, which shrinks it. The size is small (C 0.840 vs 0.837, E 0.992 vs
    1.000 on seeds 0-47).
  - Report this next to the leakage gap. Also score S against an
    overlap-based oracle built from the summaries' `overlap` field, and report the
    difference.

- **R0 objects are merged from (code, palette) keys by rules, not labels.** An animation
  frame the tracker never follows into (a key swapped in at a jump, or seen in fewer than 5
  objects), or a part drawn at a varying offset, stays its own cluster, splitting its object's
  exposure, descriptors and labels; a still boss's tiles or a status sprite drawn at a few
  fixed places can be taken for HUD, and terrain that doesn't scroll pixel-exactly isn't
  ground. `roles.json` records every merge, HUD key and ground cluster for the write-up. The
  tracker (`extract/events.py`, `track`) follows one object across its frames (same palette,
  about the same size, in place) and through a few frames out of sight, so an animation switch
  or a blink isn't a vanish; a kill or a pickup (its contact and its collect alike) is
  credited to the frame shown last. Where the
  game swaps in a same-palette, same-size sprite at the spot (an explosion), the tracker
  takes it for the same object and the vanish is lost. The plan's "privileged perception"
  upper bound is this vocabulary, noise included.
- **R0's player and shots are found by a fit, not labelled** (`extract/roles.py`): the groups
  whose displacement the d-pad explains (R^2 >= 0.5), and the groups that spawn within 16 px
  of the player box (70% of at least 20 spawns seen with the box) while the shot slot is held
  and fly up. The player-owned groups come from shares of the same spawn statistics. The
  thresholds were set on gunbird and s1945; a game whose ship is built from many layers, or
  whose own effects stay apart from the ship, can leave owned groups among the clusters. A
  fitted key must also range 16 px across the screen: a still sprite drawn at a pixel's jitter
  (gunbird 18291:28, R^2 0.54) can fit the inputs' sign.
- **Some player-owned keys use enemy palettes.** The owned rule reads spawn and follow
  statistics, not palettes, so a key in another palette that spawns at the ship (an
  explosion over it, a bullet fired point-blank) is owned and loses its cluster and its
  credit. `stats.json` `owned_other_palette` lists the owned keys whose palette isn't a
  player palette, with the shares that made them owned, for the write-up to check.
  `roles.json` and `stats.json` record the fit, so a
  results write-up can show it; a game whose player isn't found fails loudly (`RoleError`).
- **R0's sprite-only oracle is a death-timing agreement check, not a test of "overlap at death
  is causation".** Its deaths come from the player's track being lost for 30 frames, not from
  an explosion code (the plan's wording), which would need hand labels per game: a deviation
  `results.md` records under the plan's deviations. Its cause is the cluster overlapping the
  player's last box, the same rule as the RAM oracle's, so the two differ only where the death
  timings differ (a lives drop without a track loss, or the reverse) and kappa near 1 is
  expected by construction. `stats.json` reports `death_timing_agreement` (the share of
  clusters whose deadly label agrees, and Cohen's kappa; the many clusters both call harmless
  inflate the share) and `sprite_cue_deaths` (the timing's recall and precision). `results.md`
  presents the number as death-timing agreement, never as oracle validation.
- **A kill needs a player shot within reach of the target** (its box stretched 8 px along
  up, within 10 frames before the vanish). A game that removes shots further from their
  target misses kills; `stats.json` `score_events_unexplained` counts the score rises that no
  shot-overlapped vanish explains, next to the `shootable` count. The reverse noise: with
  fire held, anything a shot stream passed over that vanishes within 10 frames of a score rise
  is a kill (bullets cleared by a bomb or a boss kill, medals collected in front of the ship).
  The oracle shares the rule; `stats.json` `shootable_and_contact` counts shootable clusters
  that also kill or are picked up, and `results.md` lists the shootable clusters whose
  descriptors look like bullets or pickups.
- **R0 pickups are what vanishes on the ship and isn't otherwise explained.** A collect is
  a cluster's contact that ends in a vanish with no player shot on the object within 10
  frames and no score rise within 10 frames after; a cluster is a pickup only with at least
  `--pickup-min-collects` collects (3 for the R0 tier) making at least half of its vanishing
  contacts, and the other clusters' collects are dropped (`stats.json` `pickup_evidence` has
  the counts). The score-rise rule also drops items that score when taken, and an enemy or
  debris that the game removes on contact without scoring can still pass: at 3 the R0 tier has
  1 pickup on gunbird and 2 on s1945, and spot frames of each show no clear item, so
  `results.md` reports the pickup labels as unvalidated.

- **R0 attempts are not a random sample of play.** Dropped (uncontrolled) attempts are the
  short ones: on gunbird 8 of 56, median 1139 frames against 2008 kept, with earlier deaths;
  `stats.json` `drop_bias` has the numbers. The scripted policy also loses lives at fixed
  times: several attempts of one history die at the same sample (the third death at sample
  1145 in five gunbird attempts), so deaths cluster on a few hazards and a few moments.
- **Some R0 deaths have no cause: their killer is outside the vocabulary.** A death's cause
  is taken at the player's last box, or at the latest of the 3 samples before it that has
  one, since s1945 removes the bullet on the hit frame (the sprite cue does the same). The cap
  counts objects, so a bullet's frames are one cluster, but a bullet type linked into a group
  of its own can be dropped: `stats.json` `deaths_without_cause` and, of those,
  `deaths_cause_out_of_vocab` (a sprite of a dropped key on the ship). At `--max-clusters 40`,
  gunbird has 9 of 144, all out of vocabulary (the 3605-3612:2 bullet), and s1945 has none.

- Known-vs-unknown gap (R0 name withheld minus tier S, f1@8): -0.316 (leakage flag False; descriptive, and it carries R0's label noise, above).
- Lx calls without source insights (an invalid source call): 1.

# tap-ceiling - can Gunbird's first boss be killed through the agent's controls before it leaves: results

**Yes, the boss can be killed through the agent's controls, even with coin-flip firing, but only just: about 3 s before it starts to leave.** The scripted player gets every lost ship back, so this isn't a fair win. Its moves
weren't sticky, as the agent's are. With sticky moves too, the coin flip killed in 71 of 78 fights in one set of draws, against 77.

**The 60M agents' own shots, replayed, never kill it, even from under the boss, and coin-flip firing never kills it from the places where those agents stood, replayed too.** So both their firing and their position fall short.

**The plan's words for this outcome, fixed beforehand: "Firing isn't the limit. Look at position."** That holds for what the controls allow. It doesn't mean the 60M agents fire enough.

## Reading the result

- **What separates the arms is new presses, not how long the button is down.** `GLR-60M` and `flip37` hold it equally often (36% and 37%), with 1.7 and 3.5 new presses a second: 0% and 77% killed.
  The last form decides, and in it the rates are 1.3 (`GLR-60M`), 2.1 (`C-60M`), 3.5 (`flip37`) and 3.7 (`flip48`) ([after_review.json](analysis/after_review.json)).
- **The agents' shots are replayed blind.** Each agent chose them from its own screen, also while its ship was away or not under the boss. Under the boss it might fire differently.
- **`C-start` and `GLR-start` aren't kill rates of the starting agents.** Their longest fights lasted 76 and 95 s, and the last form runs from about 90 to 129 s. From there on, all 39 pairs of
  win and seed fire one and the same sequence, stitched on from the start of another game. So the two rows only illustrate about 3.7 presses a second, and their ranges are too narrow.
  No conclusion rests on them: `flip48` has the same rate. The 60M agents' fights were long enough: 12 and 10 different sequences.
- **For a ship at shot level 0 under the boss, with moves that aren't sticky, more than about 3.7 presses a second hardly helps.** `turns60` kills 2 s sooner, with eight times as many presses chosen and five times as many seen by the game.
  Faster tapping with sticky moves, at a higher shot level or from the agents' places wasn't tested, so this says nothing against a fire action that taps by itself there.
- **The share killed is a steep threshold.** `flip37` misses 23% of its fights, but with at most 3.1% of the last form's health left, and its kills come 0.3 s later than `flip48`'s. So 77% against 99% is a small difference in damage.
  The 60M agents' shots are no near miss: at least 6.7% (`C-60M`) and 19.5% (`GLR-60M`) was left.
- **With sticky moves, 71 of 78 were killed in one set of draws (76 with separate draws), against 77; no range was worked out.** In the 71, move and shot are held back on the same frames, as the harness does it. No fight had more than 2.7% left.
  The plan's reading stays the same. This was played after the review, for `flip48` only.
- **Position:** `places` was under the boss 10% of the time, the others about 80%. It left the last form 47% of its health, where a player that never fires left 49%. The paths are replayed blind, so they
  dodge the bullets of another fight. No arm combined those places with faster tapping.
- **Why the kills come so close together:** the last form came at about 90 s in every arm that fires and 93 s without a shot, so mostly on the earlier forms' own timers. From there a shot at level 0 needs 37 to 40 s in the arms that kill. The player loses a ship about every 9 s, so its shot was at level 0 for
  about 95% of the time. The kills come at 124 to 131 s, and a form that survives starts to leave at about 132 s ([margin.json](analysis/margin.json), seed 0 only, looked at after the run).
- **Lost ships help and hurt.** They took about 30% of the last form's health. They also cost about 30% of the time in that form. How a player that keeps its ships would do wasn't measured.
- **An upper bound for position only.** No careful dodger can sit under the boss like this. But one that keeps its ships also keeps a stronger shot. Zoey's 13 wins took 85 to 119 s, but in 8 of them the bomb button was pressed 1 to 4 times, and in 10 a ship or two was lost.
  The 5 without a bomb took 90.5 to 106.9 s, and the 3 of those without a lost ship 90.5 to 96.3 s.
- **The two starts hardly test the shot's level,** because full power is gone with the first lost ship. The largest gap is `flip37`'s, 85% against 69%.
- **A correction on stickiness:** it acts on every frame, not on one decision in four. At 15 decisions a second it loses under 1% of the presses. `flip48` chose 3.71 a second and the game saw 3.69. In the one recorded fight of `C-60M` that was compared
  (its game with seed 1000), the game saw 282 of 284 ([after_review.json](analysis/after_review.json), `recorded`).

Experiment `2026-12-25-tap-ceiling`, run on 2026-12-25 at research `76641d8b618e` (code id `inputs.src` `c47dd0178b47`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

`C-start` and `GLR-start` fire one stitched sequence in every fight at the last form. They illustrate about 3.7 presses a second and aren't kill rates of those agents; their ranges are too narrow.

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| killed[flip48] | 0.9872 | share | 78 | [0.9615, 1] at 0.95 |
| kill_s[flip48] | 128.8 | s | 77 | [128.7, 128.9] at 0.95 |
| parts[flip48] | 1.769 | parts of 3 | 78 | [1.641, 1.897] at 0.95 |
| points[flip48] | 2.559e+04 | points | 78 | [2.475e+04, 2.641e+04] at 0.95 |
| last_form_left[flip48] | 8.547e-06 | share | 78 | [0, 2.564e-05] at 0.95 |
| by_lost_ships[flip48] | 0.2978 | share | 78 | [0.2912, 0.3062] at 0.95 |
| ships_lost[flip48] | 14.35 | ships | 78 | [14.06, 14.64] at 0.95 |
| chosen_per_s[flip48] | 3.708 | 1/s | 78 | [3.676, 3.743] at 0.95 |
| seen_per_s[flip48] | 3.694 | 1/s | 78 | [3.663, 3.728] at 0.95 |
| under[flip48] | 0.7999 | share | 78 | [0.7947, 0.8048] at 0.95 |
| killed[flip48,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[flip48,full] | 128.8 | s | 39 | [128.6, 128.9] at 0.95 |
| parts[flip48,full] | 1.769 | parts of 3 | 39 | [1.641, 1.897] at 0.95 |
| points[flip48,full] | 2.654e+04 | points | 39 | [2.569e+04, 2.735e+04] at 0.95 |
| last_form_left[flip48,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[flip48,full] | 0.2951 | share | 39 | [0.2879, 0.3042] at 0.95 |
| ships_lost[flip48,full] | 14.85 | ships | 39 | [14.51, 15.18] at 0.95 |
| chosen_per_s[flip48,full] | 3.708 | 1/s | 39 | [3.675, 3.744] at 0.95 |
| seen_per_s[flip48,full] | 3.694 | 1/s | 39 | [3.663, 3.728] at 0.95 |
| under[flip48,full] | 0.7984 | share | 39 | [0.7918, 0.8049] at 0.95 |
| killed[flip48,fresh] | 0.9744 | share | 39 | [0.9231, 1] at 0.95 |
| kill_s[flip48,fresh] | 128.9 | s | 38 | [128.7, 129] at 0.95 |
| parts[flip48,fresh] | 1.769 | parts of 3 | 39 | [1.564, 1.923] at 0.95 |
| points[flip48,fresh] | 2.465e+04 | points | 39 | [2.357e+04, 2.562e+04] at 0.95 |
| last_form_left[flip48,fresh] | 1.709e-05 | share | 39 | [0, 5.128e-05] at 0.95 |
| by_lost_ships[flip48,fresh] | 0.3005 | share | 39 | [0.2941, 0.3085] at 0.95 |
| ships_lost[flip48,fresh] | 13.85 | ships | 39 | [13.51, 14.18] at 0.95 |
| chosen_per_s[flip48,fresh] | 3.708 | 1/s | 39 | [3.676, 3.743] at 0.95 |
| seen_per_s[flip48,fresh] | 3.694 | 1/s | 39 | [3.664, 3.728] at 0.95 |
| under[flip48,fresh] | 0.8014 | share | 39 | [0.7953, 0.8071] at 0.95 |
| killed[flip37] | 0.7692 | share | 78 | [0.6667, 0.859] at 0.95 |
| kill_s[flip37] | 129.1 | s | 60 | [128.9, 129.3] at 0.95 |
| parts[flip37] | 1.718 | parts of 3 | 78 | [1.59, 1.833] at 0.95 |
| points[flip37] | 2.299e+04 | points | 78 | [2.149e+04, 2.44e+04] at 0.95 |
| last_form_left[flip37] | 0.002184 | share | 78 | [0.0007734, 0.004051] at 0.95 |
| by_lost_ships[flip37] | 0.2987 | share | 78 | [0.2926, 0.3072] at 0.95 |
| ships_lost[flip37] | 14.28 | ships | 78 | [14.03, 14.58] at 0.95 |
| chosen_per_s[flip37] | 3.459 | 1/s | 78 | [3.424, 3.494] at 0.95 |
| seen_per_s[flip37] | 3.446 | 1/s | 78 | [3.412, 3.48] at 0.95 |
| under[flip37] | 0.804 | share | 78 | [0.8, 0.8072] at 0.95 |
| killed[flip37,full] | 0.8462 | share | 39 | [0.7179, 0.9487] at 0.95 |
| kill_s[flip37,full] | 129.2 | s | 33 | [128.9, 129.5] at 0.95 |
| parts[flip37,full] | 1.718 | parts of 3 | 39 | [1.564, 1.872] at 0.95 |
| points[flip37,full] | 2.467e+04 | points | 39 | [2.274e+04, 2.641e+04] at 0.95 |
| last_form_left[flip37,full] | 0.001658 | share | 39 | [0.0002564, 0.003684] at 0.95 |
| by_lost_ships[flip37,full] | 0.2984 | share | 39 | [0.292, 0.3066] at 0.95 |
| ships_lost[flip37,full] | 14.59 | ships | 39 | [14.26, 14.97] at 0.95 |
| chosen_per_s[flip37,full] | 3.459 | 1/s | 39 | [3.424, 3.494] at 0.95 |
| seen_per_s[flip37,full] | 3.447 | 1/s | 39 | [3.412, 3.481] at 0.95 |
| under[flip37,full] | 0.8043 | share | 39 | [0.799, 0.8092] at 0.95 |
| killed[flip37,fresh] | 0.6923 | share | 39 | [0.5897, 0.7949] at 0.95 |
| kill_s[flip37,fresh] | 129 | s | 27 | [128.7, 129.2] at 0.95 |
| parts[flip37,fresh] | 1.718 | parts of 3 | 39 | [1.59, 1.846] at 0.95 |
| points[flip37,fresh] | 2.131e+04 | points | 39 | [1.986e+04, 2.277e+04] at 0.95 |
| last_form_left[flip37,fresh] | 0.002709 | share | 39 | [0.00106, 0.004658] at 0.95 |
| by_lost_ships[flip37,fresh] | 0.2991 | share | 39 | [0.2925, 0.3079] at 0.95 |
| ships_lost[flip37,fresh] | 13.97 | ships | 39 | [13.69, 14.26] at 0.95 |
| chosen_per_s[flip37,fresh] | 3.458 | 1/s | 39 | [3.425, 3.493] at 0.95 |
| seen_per_s[flip37,fresh] | 3.446 | 1/s | 39 | [3.413, 3.48] at 0.95 |
| under[flip37,fresh] | 0.8037 | share | 39 | [0.7993, 0.808] at 0.95 |
| killed[C-start] | 0.8333 | share | 78 | [0.7051, 0.9359] at 0.95 |
| kill_s[C-start] | 129.7 | s | 65 | [129.3, 129.9] at 0.95 |
| parts[C-start] | 1.795 | parts of 3 | 78 | [1.718, 1.859] at 0.95 |
| points[C-start] | 2.405e+04 | points | 78 | [2.271e+04, 2.524e+04] at 0.95 |
| last_form_left[C-start] | 0.0008034 | share | 78 | [0.0001026, 0.001752] at 0.95 |
| by_lost_ships[C-start] | 0.291 | share | 78 | [0.2827, 0.3002] at 0.95 |
| ships_lost[C-start] | 14.36 | ships | 78 | [14.08, 14.63] at 0.95 |
| chosen_per_s[C-start] | 3.659 | 1/s | 78 | [3.648, 3.668] at 0.95 |
| seen_per_s[C-start] | 3.645 | 1/s | 78 | [3.636, 3.653] at 0.95 |
| under[C-start] | 0.8025 | share | 78 | [0.7975, 0.8074] at 0.95 |
| killed[C-start,full] | 0.8205 | share | 39 | [0.6667, 0.9487] at 0.95 |
| kill_s[C-start,full] | 129.6 | s | 32 | [129.3, 129.9] at 0.95 |
| parts[C-start,full] | 1.846 | parts of 3 | 39 | [1.718, 1.949] at 0.95 |
| points[C-start,full] | 2.505e+04 | points | 39 | [2.331e+04, 2.667e+04] at 0.95 |
| last_form_left[C-start,full] | 0.0009744 | share | 39 | [5.983e-05, 0.002026] at 0.95 |
| by_lost_ships[C-start,full] | 0.2903 | share | 39 | [0.2819, 0.2997] at 0.95 |
| ships_lost[C-start,full] | 14.69 | ships | 39 | [14.38, 15] at 0.95 |
| chosen_per_s[C-start,full] | 3.658 | 1/s | 39 | [3.648, 3.668] at 0.95 |
| seen_per_s[C-start,full] | 3.644 | 1/s | 39 | [3.635, 3.652] at 0.95 |
| under[C-start,full] | 0.8043 | share | 39 | [0.7993, 0.8092] at 0.95 |
| killed[C-start,fresh] | 0.8462 | share | 39 | [0.7179, 0.9487] at 0.95 |
| kill_s[C-start,fresh] | 129.7 | s | 33 | [129.4, 129.9] at 0.95 |
| parts[C-start,fresh] | 1.744 | parts of 3 | 39 | [1.641, 1.846] at 0.95 |
| points[C-start,fresh] | 2.304e+04 | points | 39 | [2.191e+04, 2.409e+04] at 0.95 |
| last_form_left[C-start,fresh] | 0.0006325 | share | 39 | [5.128e-05, 0.001547] at 0.95 |
| by_lost_ships[C-start,fresh] | 0.2917 | share | 39 | [0.2836, 0.3011] at 0.95 |
| ships_lost[C-start,fresh] | 14.03 | ships | 39 | [13.72, 14.31] at 0.95 |
| chosen_per_s[C-start,fresh] | 3.659 | 1/s | 39 | [3.649, 3.669] at 0.95 |
| seen_per_s[C-start,fresh] | 3.645 | 1/s | 39 | [3.636, 3.653] at 0.95 |
| under[C-start,fresh] | 0.8008 | share | 39 | [0.7941, 0.807] at 0.95 |
| killed[GLR-start] | 0.8077 | share | 78 | [0.6923, 0.9103] at 0.95 |
| kill_s[GLR-start] | 128.9 | s | 63 | [128.7, 129] at 0.95 |
| parts[GLR-start] | 1.679 | parts of 3 | 78 | [1.577, 1.782] at 0.95 |
| points[GLR-start] | 2.311e+04 | points | 78 | [2.17e+04, 2.456e+04] at 0.95 |
| last_form_left[GLR-start] | 0.002308 | share | 78 | [0.0008846, 0.003962] at 0.95 |
| by_lost_ships[GLR-start] | 0.3002 | share | 78 | [0.2914, 0.31] at 0.95 |
| ships_lost[GLR-start] | 14.45 | ships | 78 | [14.1, 14.82] at 0.95 |
| chosen_per_s[GLR-start] | 3.581 | 1/s | 78 | [3.568, 3.593] at 0.95 |
| seen_per_s[GLR-start] | 3.566 | 1/s | 78 | [3.552, 3.58] at 0.95 |
| under[GLR-start] | 0.7981 | share | 78 | [0.7925, 0.8034] at 0.95 |
| killed[GLR-start,full] | 0.8205 | share | 39 | [0.6923, 0.9231] at 0.95 |
| kill_s[GLR-start,full] | 128.8 | s | 32 | [128.6, 129] at 0.95 |
| parts[GLR-start,full] | 1.744 | parts of 3 | 39 | [1.641, 1.846] at 0.95 |
| points[GLR-start,full] | 2.441e+04 | points | 39 | [2.302e+04, 2.576e+04] at 0.95 |
| last_form_left[GLR-start,full] | 0.001932 | share | 39 | [0.000641, 0.003547] at 0.95 |
| by_lost_ships[GLR-start,full] | 0.2994 | share | 39 | [0.291, 0.3088] at 0.95 |
| ships_lost[GLR-start,full] | 14.79 | ships | 39 | [14.44, 15.21] at 0.95 |
| chosen_per_s[GLR-start,full] | 3.581 | 1/s | 39 | [3.568, 3.595] at 0.95 |
| seen_per_s[GLR-start,full] | 3.566 | 1/s | 39 | [3.551, 3.581] at 0.95 |
| under[GLR-start,full] | 0.7995 | share | 39 | [0.7923, 0.806] at 0.95 |
| killed[GLR-start,fresh] | 0.7949 | share | 39 | [0.6667, 0.8974] at 0.95 |
| kill_s[GLR-start,fresh] | 128.9 | s | 31 | [128.8, 129] at 0.95 |
| parts[GLR-start,fresh] | 1.615 | parts of 3 | 39 | [1.487, 1.744] at 0.95 |
| points[GLR-start,fresh] | 2.182e+04 | points | 39 | [2.026e+04, 2.348e+04] at 0.95 |
| last_form_left[GLR-start,fresh] | 0.002684 | share | 39 | [0.001034, 0.004632] at 0.95 |
| by_lost_ships[GLR-start,fresh] | 0.301 | share | 39 | [0.2914, 0.3115] at 0.95 |
| ships_lost[GLR-start,fresh] | 14.1 | ships | 39 | [13.72, 14.49] at 0.95 |
| chosen_per_s[GLR-start,fresh] | 3.58 | 1/s | 39 | [3.568, 3.592] at 0.95 |
| seen_per_s[GLR-start,fresh] | 3.565 | 1/s | 39 | [3.551, 3.579] at 0.95 |
| under[GLR-start,fresh] | 0.7968 | share | 39 | [0.7913, 0.8026] at 0.95 |
| killed[C-60M] | 0 | share | 78 | [0, 0] at 0.95 |
| parts[C-60M] | 0.8718 | parts of 3 | 78 | [0.7179, 1] at 0.95 |
| points[C-60M] | 9046 | points | 78 | [8110, 9810] at 0.95 |
| last_form_left[C-60M] | 0.1281 | share | 78 | [0.1226, 0.1337] at 0.95 |
| by_lost_ships[C-60M] | 0.3722 | share | 78 | [0.3648, 0.3802] at 0.95 |
| ships_lost[C-60M] | 15.49 | ships | 78 | [15.33, 15.64] at 0.95 |
| chosen_per_s[C-60M] | 1.937 | 1/s | 78 | [1.918, 1.957] at 0.95 |
| seen_per_s[C-60M] | 1.93 | 1/s | 78 | [1.912, 1.949] at 0.95 |
| under[C-60M] | 0.7969 | share | 78 | [0.7944, 0.7998] at 0.95 |
| killed[C-60M,full] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[C-60M,full] | 0.8974 | parts of 3 | 39 | [0.7436, 1.026] at 0.95 |
| points[C-60M,full] | 9821 | points | 39 | [8815, 1.066e+04] at 0.95 |
| last_form_left[C-60M,full] | 0.1266 | share | 39 | [0.1204, 0.1326] at 0.95 |
| by_lost_ships[C-60M,full] | 0.3722 | share | 39 | [0.3654, 0.3793] at 0.95 |
| ships_lost[C-60M,full] | 16 | ships | 39 | [15.72, 16.26] at 0.95 |
| chosen_per_s[C-60M,full] | 1.937 | 1/s | 39 | [1.919, 1.957] at 0.95 |
| seen_per_s[C-60M,full] | 1.931 | 1/s | 39 | [1.912, 1.95] at 0.95 |
| under[C-60M,full] | 0.7961 | share | 39 | [0.7925, 0.8] at 0.95 |
| killed[C-60M,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[C-60M,fresh] | 0.8462 | parts of 3 | 39 | [0.6923, 0.9744] at 0.95 |
| points[C-60M,fresh] | 8272 | points | 39 | [7333, 9046] at 0.95 |
| last_form_left[C-60M,fresh] | 0.1296 | share | 39 | [0.1244, 0.1351] at 0.95 |
| by_lost_ships[C-60M,fresh] | 0.3722 | share | 39 | [0.364, 0.3811] at 0.95 |
| ships_lost[C-60M,fresh] | 14.97 | ships | 39 | [14.74, 15.21] at 0.95 |
| chosen_per_s[C-60M,fresh] | 1.937 | 1/s | 39 | [1.918, 1.957] at 0.95 |
| seen_per_s[C-60M,fresh] | 1.93 | 1/s | 39 | [1.911, 1.949] at 0.95 |
| under[C-60M,fresh] | 0.7978 | share | 39 | [0.7947, 0.8011] at 0.95 |
| killed[GLR-60M] | 0 | share | 78 | [0, 0] at 0.95 |
| parts[GLR-60M] | 0.8974 | parts of 3 | 78 | [0.7692, 1] at 0.95 |
| points[GLR-60M] | 8915 | points | 78 | [8144, 9533] at 0.95 |
| last_form_left[GLR-60M] | 0.2781 | share | 78 | [0.2677, 0.2869] at 0.95 |
| by_lost_ships[GLR-60M] | 0.4178 | share | 78 | [0.4155, 0.4202] at 0.95 |
| ships_lost[GLR-60M] | 14.6 | ships | 78 | [14.41, 14.81] at 0.95 |
| chosen_per_s[GLR-60M] | 1.708 | 1/s | 78 | [1.668, 1.744] at 0.95 |
| seen_per_s[GLR-60M] | 1.704 | 1/s | 78 | [1.663, 1.739] at 0.95 |
| under[GLR-60M] | 0.8078 | share | 78 | [0.8054, 0.8104] at 0.95 |
| killed[GLR-60M,full] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[GLR-60M,full] | 0.8974 | parts of 3 | 39 | [0.7692, 1] at 0.95 |
| points[GLR-60M,full] | 9569 | points | 39 | [8810, 1.017e+04] at 0.95 |
| last_form_left[GLR-60M,full] | 0.278 | share | 39 | [0.2676, 0.2869] at 0.95 |
| by_lost_ships[GLR-60M,full] | 0.4179 | share | 39 | [0.4154, 0.4204] at 0.95 |
| ships_lost[GLR-60M,full] | 15.08 | ships | 39 | [14.79, 15.38] at 0.95 |
| chosen_per_s[GLR-60M,full] | 1.707 | 1/s | 39 | [1.667, 1.743] at 0.95 |
| seen_per_s[GLR-60M,full] | 1.703 | 1/s | 39 | [1.663, 1.738] at 0.95 |
| under[GLR-60M,full] | 0.8077 | share | 39 | [0.8039, 0.8114] at 0.95 |
| killed[GLR-60M,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[GLR-60M,fresh] | 0.8974 | parts of 3 | 39 | [0.7692, 1] at 0.95 |
| points[GLR-60M,fresh] | 8262 | points | 39 | [7482, 8882] at 0.95 |
| last_form_left[GLR-60M,fresh] | 0.2782 | share | 39 | [0.2676, 0.2873] at 0.95 |
| by_lost_ships[GLR-60M,fresh] | 0.4177 | share | 39 | [0.4152, 0.4203] at 0.95 |
| ships_lost[GLR-60M,fresh] | 14.13 | ships | 39 | [13.87, 14.36] at 0.95 |
| chosen_per_s[GLR-60M,fresh] | 1.709 | 1/s | 39 | [1.668, 1.746] at 0.95 |
| seen_per_s[GLR-60M,fresh] | 1.705 | 1/s | 39 | [1.663, 1.741] at 0.95 |
| under[GLR-60M,fresh] | 0.808 | share | 39 | [0.8044, 0.8112] at 0.95 |
| killed[turns15] | 1 | share | 78 | [1, 1] at 0.95 |
| kill_s[turns15] | 127.4 | s | 78 | [127.4, 127.4] at 0.95 |
| parts[turns15] | 2 | parts of 3 | 78 | [2, 2] at 0.95 |
| points[turns15] | 2.781e+04 | points | 78 | [2.762e+04, 2.8e+04] at 0.95 |
| last_form_left[turns15] | 0 | share | 78 | [0, 0] at 0.95 |
| by_lost_ships[turns15] | 0.2758 | share | 78 | [0.2728, 0.2815] at 0.95 |
| ships_lost[turns15] | 14.9 | ships | 78 | [14.69, 15.1] at 0.95 |
| chosen_per_s[turns15] | 7.414 | 1/s | 78 | [7.414, 7.415] at 0.95 |
| seen_per_s[turns15] | 7.355 | 1/s | 78 | [7.349, 7.36] at 0.95 |
| under[turns15] | 0.786 | share | 78 | [0.7814, 0.7906] at 0.95 |
| killed[turns15,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns15,full] | 127.4 | s | 39 | [127.3, 127.4] at 0.95 |
| parts[turns15,full] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns15,full] | 2.838e+04 | points | 39 | [2.808e+04, 2.871e+04] at 0.95 |
| last_form_left[turns15,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns15,full] | 0.2755 | share | 39 | [0.2724, 0.281] at 0.95 |
| ships_lost[turns15,full] | 15.41 | ships | 39 | [15.15, 15.64] at 0.95 |
| chosen_per_s[turns15,full] | 7.414 | 1/s | 39 | [7.413, 7.415] at 0.95 |
| seen_per_s[turns15,full] | 7.355 | 1/s | 39 | [7.349, 7.36] at 0.95 |
| under[turns15,full] | 0.7864 | share | 39 | [0.7813, 0.7917] at 0.95 |
| killed[turns15,fresh] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns15,fresh] | 127.4 | s | 39 | [127.4, 127.4] at 0.95 |
| parts[turns15,fresh] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns15,fresh] | 2.724e+04 | points | 39 | [2.702e+04, 2.746e+04] at 0.95 |
| last_form_left[turns15,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns15,fresh] | 0.2762 | share | 39 | [0.273, 0.2821] at 0.95 |
| ships_lost[turns15,fresh] | 14.38 | ships | 39 | [14.1, 14.67] at 0.95 |
| chosen_per_s[turns15,fresh] | 7.414 | 1/s | 39 | [7.414, 7.415] at 0.95 |
| seen_per_s[turns15,fresh] | 7.355 | 1/s | 39 | [7.349, 7.361] at 0.95 |
| under[turns15,fresh] | 0.7856 | share | 39 | [0.7793, 0.7916] at 0.95 |
| killed[turns15-clean] | 1 | share | 78 | [1, 1] at 0.95 |
| kill_s[turns15-clean] | 127.4 | s | 78 | [127.3, 127.4] at 0.95 |
| parts[turns15-clean] | 2 | parts of 3 | 78 | [2, 2] at 0.95 |
| points[turns15-clean] | 2.78e+04 | points | 78 | [2.756e+04, 2.8e+04] at 0.95 |
| last_form_left[turns15-clean] | 0 | share | 78 | [0, 0] at 0.95 |
| by_lost_ships[turns15-clean] | 0.273 | share | 78 | [0.2724, 0.2735] at 0.95 |
| ships_lost[turns15-clean] | 15 | ships | 78 | [14.81, 15.19] at 0.95 |
| chosen_per_s[turns15-clean] | 7.414 | 1/s | 78 | [7.414, 7.415] at 0.95 |
| seen_per_s[turns15-clean] | 7.414 | 1/s | 78 | [7.414, 7.415] at 0.95 |
| under[turns15-clean] | 0.7861 | share | 78 | [0.7825, 0.7897] at 0.95 |
| killed[turns15-clean,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns15-clean,full] | 127.4 | s | 39 | [127.3, 127.4] at 0.95 |
| parts[turns15-clean,full] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns15-clean,full] | 2.846e+04 | points | 39 | [2.817e+04, 2.873e+04] at 0.95 |
| last_form_left[turns15-clean,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns15-clean,full] | 0.2732 | share | 39 | [0.2728, 0.2735] at 0.95 |
| ships_lost[turns15-clean,full] | 15.41 | ships | 39 | [15.18, 15.64] at 0.95 |
| chosen_per_s[turns15-clean,full] | 7.414 | 1/s | 39 | [7.414, 7.415] at 0.95 |
| seen_per_s[turns15-clean,full] | 7.414 | 1/s | 39 | [7.414, 7.415] at 0.95 |
| under[turns15-clean,full] | 0.7877 | share | 39 | [0.7827, 0.7923] at 0.95 |
| killed[turns15-clean,fresh] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns15-clean,fresh] | 127.4 | s | 39 | [127.3, 127.4] at 0.95 |
| parts[turns15-clean,fresh] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns15-clean,fresh] | 2.713e+04 | points | 39 | [2.688e+04, 2.738e+04] at 0.95 |
| last_form_left[turns15-clean,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns15-clean,fresh] | 0.2729 | share | 39 | [0.2716, 0.2737] at 0.95 |
| ships_lost[turns15-clean,fresh] | 14.59 | ships | 39 | [14.31, 14.85] at 0.95 |
| chosen_per_s[turns15-clean,fresh] | 7.414 | 1/s | 39 | [7.414, 7.415] at 0.95 |
| seen_per_s[turns15-clean,fresh] | 7.414 | 1/s | 39 | [7.414, 7.415] at 0.95 |
| under[turns15-clean,fresh] | 0.7844 | share | 39 | [0.7794, 0.7891] at 0.95 |
| killed[three] | 1 | share | 78 | [1, 1] at 0.95 |
| kill_s[three] | 127.1 | s | 78 | [126.9, 127.2] at 0.95 |
| parts[three] | 2 | parts of 3 | 78 | [2, 2] at 0.95 |
| points[three] | 2.768e+04 | points | 78 | [2.747e+04, 2.79e+04] at 0.95 |
| last_form_left[three] | 0 | share | 78 | [0, 0] at 0.95 |
| by_lost_ships[three] | 0.2934 | share | 78 | [0.2798, 0.3076] at 0.95 |
| ships_lost[three] | 15.31 | ships | 78 | [15.04, 15.6] at 0.95 |
| chosen_per_s[three] | 9.886 | 1/s | 78 | [9.885, 9.886] at 0.95 |
| seen_per_s[three] | 9.886 | 1/s | 78 | [9.885, 9.886] at 0.95 |
| under[three] | 0.7809 | share | 78 | [0.7759, 0.7854] at 0.95 |
| killed[three,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[three,full] | 127 | s | 39 | [126.9, 127.2] at 0.95 |
| parts[three,full] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[three,full] | 2.836e+04 | points | 39 | [2.805e+04, 2.868e+04] at 0.95 |
| last_form_left[three,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[three,full] | 0.2936 | share | 39 | [0.2802, 0.3079] at 0.95 |
| ships_lost[three,full] | 15.82 | ships | 39 | [15.54, 16.13] at 0.95 |
| chosen_per_s[three,full] | 9.886 | 1/s | 39 | [9.885, 9.886] at 0.95 |
| seen_per_s[three,full] | 9.886 | 1/s | 39 | [9.885, 9.886] at 0.95 |
| under[three,full] | 0.7802 | share | 39 | [0.775, 0.7853] at 0.95 |
| killed[three,fresh] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[three,fresh] | 127.1 | s | 39 | [126.9, 127.2] at 0.95 |
| parts[three,fresh] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[three,fresh] | 2.701e+04 | points | 39 | [2.678e+04, 2.724e+04] at 0.95 |
| last_form_left[three,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[three,fresh] | 0.2931 | share | 39 | [0.2795, 0.3077] at 0.95 |
| ships_lost[three,fresh] | 14.79 | ships | 39 | [14.41, 15.15] at 0.95 |
| chosen_per_s[three,fresh] | 9.886 | 1/s | 39 | [9.885, 9.886] at 0.95 |
| seen_per_s[three,fresh] | 9.886 | 1/s | 39 | [9.885, 9.886] at 0.95 |
| under[three,fresh] | 0.7816 | share | 39 | [0.775, 0.7879] at 0.95 |
| killed[flip60] | 1 | share | 78 | [1, 1] at 0.95 |
| kill_s[flip60] | 127.4 | s | 78 | [127.2, 127.6] at 0.95 |
| parts[flip60] | 2 | parts of 3 | 78 | [2, 2] at 0.95 |
| points[flip60] | 2.779e+04 | points | 78 | [2.763e+04, 2.797e+04] at 0.95 |
| last_form_left[flip60] | 0 | share | 78 | [0, 0] at 0.95 |
| by_lost_ships[flip60] | 0.3076 | share | 78 | [0.2912, 0.3249] at 0.95 |
| ships_lost[flip60] | 15.36 | ships | 78 | [15.12, 15.6] at 0.95 |
| chosen_per_s[flip60] | 14.81 | 1/s | 78 | [14.75, 14.88] at 0.95 |
| seen_per_s[flip60] | 11.11 | 1/s | 78 | [11.06, 11.18] at 0.95 |
| under[flip60] | 0.78 | share | 78 | [0.7751, 0.7844] at 0.95 |
| killed[flip60,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[flip60,full] | 127.4 | s | 39 | [127.2, 127.6] at 0.95 |
| parts[flip60,full] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[flip60,full] | 2.857e+04 | points | 39 | [2.827e+04, 2.892e+04] at 0.95 |
| last_form_left[flip60,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[flip60,full] | 0.3077 | share | 39 | [0.2915, 0.3252] at 0.95 |
| ships_lost[flip60,full] | 15.92 | ships | 39 | [15.64, 16.21] at 0.95 |
| chosen_per_s[flip60,full] | 14.81 | 1/s | 39 | [14.75, 14.88] at 0.95 |
| seen_per_s[flip60,full] | 11.12 | 1/s | 39 | [11.06, 11.19] at 0.95 |
| under[flip60,full] | 0.779 | share | 39 | [0.7735, 0.7845] at 0.95 |
| killed[flip60,fresh] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[flip60,fresh] | 127.4 | s | 39 | [127.2, 127.6] at 0.95 |
| parts[flip60,fresh] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[flip60,fresh] | 2.701e+04 | points | 39 | [2.685e+04, 2.716e+04] at 0.95 |
| last_form_left[flip60,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[flip60,fresh] | 0.3075 | share | 39 | [0.2909, 0.3247] at 0.95 |
| ships_lost[flip60,fresh] | 14.79 | ships | 39 | [14.49, 15.08] at 0.95 |
| chosen_per_s[flip60,fresh] | 14.81 | 1/s | 39 | [14.75, 14.88] at 0.95 |
| seen_per_s[flip60,fresh] | 11.11 | 1/s | 39 | [11.06, 11.18] at 0.95 |
| under[flip60,fresh] | 0.7809 | share | 39 | [0.7747, 0.7868] at 0.95 |
| killed[turns60] | 1 | share | 78 | [1, 1] at 0.95 |
| kill_s[turns60] | 127.1 | s | 78 | [127, 127.3] at 0.95 |
| parts[turns60] | 2 | parts of 3 | 78 | [2, 2] at 0.95 |
| points[turns60] | 2.778e+04 | points | 78 | [2.763e+04, 2.793e+04] at 0.95 |
| last_form_left[turns60] | 0 | share | 78 | [0, 0] at 0.95 |
| by_lost_ships[turns60] | 0.2926 | share | 78 | [0.2839, 0.301] at 0.95 |
| ships_lost[turns60] | 15.06 | ships | 78 | [14.81, 15.31] at 0.95 |
| chosen_per_s[turns60] | 29.64 | 1/s | 78 | [29.64, 29.64] at 0.95 |
| seen_per_s[turns60] | 17.77 | 1/s | 78 | [17.69, 17.85] at 0.95 |
| under[turns60] | 0.7826 | share | 78 | [0.7791, 0.786] at 0.95 |
| killed[turns60,full] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns60,full] | 127.2 | s | 39 | [127, 127.4] at 0.95 |
| parts[turns60,full] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns60,full] | 2.844e+04 | points | 39 | [2.816e+04, 2.872e+04] at 0.95 |
| last_form_left[turns60,full] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns60,full] | 0.2925 | share | 39 | [0.2839, 0.3009] at 0.95 |
| ships_lost[turns60,full] | 15.46 | ships | 39 | [15.13, 15.79] at 0.95 |
| chosen_per_s[turns60,full] | 29.64 | 1/s | 39 | [29.64, 29.64] at 0.95 |
| seen_per_s[turns60,full] | 17.77 | 1/s | 39 | [17.69, 17.85] at 0.95 |
| under[turns60,full] | 0.7835 | share | 39 | [0.7788, 0.7885] at 0.95 |
| killed[turns60,fresh] | 1 | share | 39 | [1, 1] at 0.95 |
| kill_s[turns60,fresh] | 127.1 | s | 39 | [127, 127.2] at 0.95 |
| parts[turns60,fresh] | 2 | parts of 3 | 39 | [2, 2] at 0.95 |
| points[turns60,fresh] | 2.713e+04 | points | 39 | [2.694e+04, 2.734e+04] at 0.95 |
| last_form_left[turns60,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| by_lost_ships[turns60,fresh] | 0.2927 | share | 39 | [0.2833, 0.3015] at 0.95 |
| ships_lost[turns60,fresh] | 14.67 | ships | 39 | [14.41, 14.92] at 0.95 |
| chosen_per_s[turns60,fresh] | 29.64 | 1/s | 39 | [29.64, 29.64] at 0.95 |
| seen_per_s[turns60,fresh] | 17.77 | 1/s | 39 | [17.69, 17.85] at 0.95 |
| under[turns60,fresh] | 0.7816 | share | 39 | [0.778, 0.7852] at 0.95 |
| killed[places] | 0 | share | 78 | [0, 0] at 0.95 |
| parts[places] | 0.1538 | parts of 3 | 78 | [0.08974, 0.2308] at 0.95 |
| points[places] | 9800 | points | 78 | [9405, 1.019e+04] at 0.95 |
| last_form_left[places] | 0.4668 | share | 78 | [0.4404, 0.4947] at 0.95 |
| by_lost_ships[places] | 0.385 | share | 78 | [0.3592, 0.4107] at 0.95 |
| ships_lost[places] | 11.87 | ships | 78 | [10.79, 12.88] at 0.95 |
| chosen_per_s[places] | 3.71 | 1/s | 78 | [3.679, 3.744] at 0.95 |
| seen_per_s[places] | 3.697 | 1/s | 78 | [3.667, 3.73] at 0.95 |
| under[places] | 0.1025 | share | 78 | [0.09727, 0.1076] at 0.95 |
| killed[places,full] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[places,full] | 0.3077 | parts of 3 | 39 | [0.1795, 0.4615] at 0.95 |
| points[places,full] | 1.153e+04 | points | 39 | [1.079e+04, 1.237e+04] at 0.95 |
| last_form_left[places,full] | 0.4773 | share | 39 | [0.4405, 0.5142] at 0.95 |
| by_lost_ships[places,full] | 0.3901 | share | 39 | [0.3619, 0.4183] at 0.95 |
| ships_lost[places,full] | 12.18 | ships | 39 | [11.15, 13.18] at 0.95 |
| chosen_per_s[places,full] | 3.71 | 1/s | 39 | [3.679, 3.744] at 0.95 |
| seen_per_s[places,full] | 3.697 | 1/s | 39 | [3.667, 3.73] at 0.95 |
| under[places,full] | 0.1027 | share | 39 | [0.09698, 0.108] at 0.95 |
| killed[places,fresh] | 0 | share | 39 | [0, 0] at 0.95 |
| parts[places,fresh] | 0 | parts of 3 | 39 | [0, 0] at 0.95 |
| points[places,fresh] | 8067 | points | 39 | [7610, 8544] at 0.95 |
| last_form_left[places,fresh] | 0.4564 | share | 39 | [0.4248, 0.49] at 0.95 |
| by_lost_ships[places,fresh] | 0.3799 | share | 39 | [0.353, 0.4061] at 0.95 |
| ships_lost[places,fresh] | 11.56 | ships | 39 | [10.44, 12.62] at 0.95 |
| chosen_per_s[places,fresh] | 3.71 | 1/s | 39 | [3.679, 3.745] at 0.95 |
| seen_per_s[places,fresh] | 3.697 | 1/s | 39 | [3.667, 3.73] at 0.95 |
| under[places,fresh] | 0.1023 | share | 39 | [0.09736, 0.1073] at 0.95 |
| killed[never] | 0 | share | 26 | [0, 0] at 0.95 |
| parts[never] | 0 | parts of 3 | 26 | [0, 0] at 0.95 |
| points[never] | 0 | points | 26 | [0, 0] at 0.95 |
| last_form_left[never] | 0.4881 | share | 26 | [0.4733, 0.5028] at 0.95 |
| by_lost_ships[never] | 0.5119 | share | 26 | [0.4972, 0.5267] at 0.95 |
| ships_lost[never] | 15.15 | ships | 26 | [14.73, 15.58] at 0.95 |
| chosen_per_s[never] | 0 | 1/s | 26 | [0, 0] at 0.95 |
| seen_per_s[never] | 0 | 1/s | 26 | [0, 0] at 0.95 |
| under[never] | 0.8097 | share | 26 | [0.8035, 0.8164] at 0.95 |
| killed[never,full] | 0 | share | 13 | [0, 0] at 0.95 |
| parts[never,full] | 0 | parts of 3 | 13 | [0, 0] at 0.95 |
| points[never,full] | 0 | points | 13 | [0, 0] at 0.95 |
| last_form_left[never,full] | 0.4881 | share | 13 | [0.4733, 0.5028] at 0.95 |
| by_lost_ships[never,full] | 0.5119 | share | 13 | [0.4972, 0.5267] at 0.95 |
| ships_lost[never,full] | 15.77 | ships | 13 | [15.15, 16.46] at 0.95 |
| chosen_per_s[never,full] | 0 | 1/s | 13 | [0, 0] at 0.95 |
| seen_per_s[never,full] | 0 | 1/s | 13 | [0, 0] at 0.95 |
| under[never,full] | 0.807 | share | 13 | [0.8005, 0.8138] at 0.95 |
| killed[never,fresh] | 0 | share | 13 | [0, 0] at 0.95 |
| parts[never,fresh] | 0 | parts of 3 | 13 | [0, 0] at 0.95 |
| points[never,fresh] | 0 | points | 13 | [0, 0] at 0.95 |
| last_form_left[never,fresh] | 0.4881 | share | 13 | [0.4733, 0.5028] at 0.95 |
| by_lost_ships[never,fresh] | 0.5119 | share | 13 | [0.4972, 0.5267] at 0.95 |
| ships_lost[never,fresh] | 14.54 | ships | 13 | [14.08, 15] at 0.95 |
| chosen_per_s[never,fresh] | 0 | 1/s | 13 | [0, 0] at 0.95 |
| seen_per_s[never,fresh] | 0 | 1/s | 13 | [0, 0] at 0.95 |
| under[never,fresh] | 0.8125 | share | 13 | [0.805, 0.8204] at 0.95 |

## The arms

`C-start` and `GLR-start` fire one stitched sequence in every fight at the last form. They illustrate about 3.7 presses a second and aren't kill rates of those agents; their ranges are too narrow.

| Arm | Killed in time | Range | Full power | Fresh ship | Time to the kill | Last form's health left | Of it, taken by lost ships | Ships lost | Big parts of 3 | Points | New presses a second: chosen | As the game saw them |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `flip48` | 99% | 96% to 100% | 100% | 97% | 129 s | 0% | 30% | 14.3 | 1.8 | 25595 | 3.7 | 3.7 |
| `flip37` | 77% | 67% to 86% | 85% | 69% | 129 s | 0% | 30% | 14.3 | 1.7 | 22990 | 3.5 | 3.4 |
| `C-start` (one stitched sequence at the last form) | 83% | 71% to 94% | 82% | 85% | 130 s | 0% | 29% | 14.4 | 1.8 | 24046 | 3.7 | 3.6 |
| `GLR-start` (one stitched sequence at the last form) | 81% | 69% to 91% | 82% | 79% | 129 s | 0% | 30% | 14.4 | 1.7 | 23113 | 3.6 | 3.6 |
| `C-60M` | 0% | 0% to 0% | 0% | 0% | - | 13% | 37% | 15.5 | 0.9 | 9046 | 1.9 | 1.9 |
| `GLR-60M` | 0% | 0% to 0% | 0% | 0% | - | 28% | 42% | 14.6 | 0.9 | 8915 | 1.7 | 1.7 |
| `turns15` | 100% | 100% to 100% | 100% | 100% | 127 s | 0% | 28% | 14.9 | 2.0 | 27810 | 7.4 | 7.4 |
| `turns15-clean` | 100% | 100% to 100% | 100% | 100% | 127 s | 0% | 27% | 15.0 | 2.0 | 27797 | 7.4 | 7.4 |
| `three` | 100% | 100% to 100% | 100% | 100% | 127 s | 0% | 29% | 15.3 | 2.0 | 27682 | 9.9 | 9.9 |
| `flip60` | 100% | 100% to 100% | 100% | 100% | 127 s | 0% | 31% | 15.4 | 2.0 | 27790 | 14.8 | 11.1 |
| `turns60` | 100% | 100% to 100% | 100% | 100% | 127 s | 0% | 29% | 15.1 | 2.0 | 27782 | 29.6 | 17.8 |
| `places` | 0% | 0% to 0% | 0% | 0% | - | 47% | 38% | 11.9 | 0.2 | 9800 | 3.7 | 3.7 |
| `never` | 0% | 0% to 0% | 0% | 0% | - | 49% | 51% | 15.2 | 0.0 | 0 | 0.0 | 0.0 |

## Reading

- Both starts: Firing isn't the limit: look at position.
- Full power: Firing isn't the limit: look at position.
- Fresh ship: Firing isn't the limit: look at position.

## Checks

- checks.check_own_presses (replay): a recorded win's own buttons, fed through this experiment's player, kill the boss on the recording's frame, and without the shot they don't; 13 wins, every kill on its frame, 85 to 119 s after the boss enters; without the shot: lost
- checks.check_sticky (statistics): stickiness keeps the button of the frame before at the rate it should, changes the presses, and an arm without it is left alone; 4 frames a decision: a change held back in 0.252, presses 4962 of 5000; 1 frames a decision: a change held back in 0.253, presses 11932 of 20000
- `never`: 26 fights without a shot, 0 kills

## Deviations from the plan

- The code had no separate review before the run: the brief said to go on without waiting.
- **The starting agents' shots:** the plan lets the agent's next fight that lasted so long go on from the same moment. For `C-start` and `GLR-start` no fight lasted that long, so the code went on with
  the next game from its start, in every fight the same one. The plan doesn't say so. The two arms weren't run again, since nothing rests on them.
- `analysis/` was added after the run and decides nothing. [fights.jsonl](analysis/fights.jsonl) has every fight of the run. `after_review.py` was added after the review, with 156 more `flip48` fights with sticky moves, of which only the totals were kept.
- The notes on the two starting agents above the tables, and in their rows under "The arms", were added by hand after the review. The numbers are the run's.

## Figures

- none

## Reproduce

```sh
./run.sh
```

A rerun writes this page anew, without Reading, the notes on `C-start` and `GLR-start` and the deviations: those two rows are then not kill rates of the starting agents.
Compare results.json, then `git restore` results.json and results.md.

Expected wall clock: about 25 min.
Tolerances (plan.md): `killed[flip48]: 0`; `killed[turns15]: 0`.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- none

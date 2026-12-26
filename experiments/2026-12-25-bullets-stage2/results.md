# bullets-stage2 - can the long run's agents see bullets in stage 2 as well as in stage 1?: results

**Can the agents see bullets in stage 2 as well as in stage 1? By the plan's marks: no clear answer. At 40M and 60M steps they lose about as much from one stage to the other as an untrained network does. At 80M, in both runs, a read-out fitted on stage 1 does worse in stage 2 than it did for the starting agents. But the steps between aren't steady, about half of that drop shows on stage 1 too, and untrained networks differ as much among themselves. Fitted anew on stage 2, the agents at 80M are level with the untrained network: no clear answer there either.**

Experiment `2026-12-25-bullets-stage2`, run on 2026-12-25 at research `5395252dddb7` (code id `inputs.src` `7465693742c0`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading the result

Written after the run; the readings in the tables come from the plan's marks, not from here. Scores say how often the read-out gives a frame with a bullet near a higher number than one without: 0.5 is a guess, 1 is perfect. Ranges are 95%, for luck in the games. **There are two training runs, and luck in training is in none of the ranges.**

At the 256 units, all that the choice of action sees, averaged over both runs (from "Averages over agents" below):

| Test | Networks | Fitted and tested on stage 1 | Fitted on stage 1, tested on stage 2 | Fitted and tested on stage 2 | Change from stage 1 to 2, not refitted |
|---|---|---|---|---|---|
| The same kind of bullet painted into both stages | starting agents | 0.73 (0.70 to 0.75) | 0.69 (0.66 to 0.72) | 0.70 (0.67 to 0.72) | -0.04 (-0.08 to 0.00) |
|  | agents at 20M | 0.69 (0.66 to 0.72) | 0.65 (0.63 to 0.68) | 0.69 (0.67 to 0.72) | -0.04 (-0.08 to 0.00) |
|  | agents at 40M and 60M | 0.68 (0.66 to 0.70) | 0.62 (0.60 to 0.64) | 0.66 (0.64 to 0.68) | -0.06 (-0.09 to -0.04) |
|  | agents at 80M | 0.68 (0.65 to 0.70) | 0.58 (0.56 to 0.60) | 0.66 (0.63 to 0.69) | -0.10 (-0.13 to -0.06) |
|  | untrained | 0.70 (0.67 to 0.73) | 0.64 (0.61 to 0.66) | 0.67 (0.64 to 0.70) | -0.07 (-0.11 to -0.03) |
| Games' own frames, balanced | starting agents | 0.70 (0.66 to 0.74) | 0.60 (0.56 to 0.63) | 0.66 (0.63 to 0.70) | -0.10 (-0.15 to -0.05) |
|  | agents at 20M | 0.73 (0.70 to 0.77) | 0.59 (0.55 to 0.62) | 0.73 (0.69 to 0.77) | -0.14 (-0.19 to -0.09) |
|  | agents at 40M and 60M | 0.74 (0.71 to 0.78) | 0.58 (0.55 to 0.60) | 0.73 (0.70 to 0.76) | -0.16 (-0.21 to -0.13) |
|  | agents at 80M | 0.73 (0.70 to 0.78) | 0.56 (0.54 to 0.59) | 0.71 (0.68 to 0.74) | -0.17 (-0.22 to -0.13) |
|  | untrained | 0.67 (0.64 to 0.71) | 0.56 (0.53 to 0.59) | 0.70 (0.67 to 0.73) | -0.11 (-0.16 to -0.07) |

- **Painted bullets, 40M and 60M: no clear answer by the marks.** A read-out from stage 1 loses 0.06 (0.04 to 0.09) in stage 2, and the untrained network's loses 0.07 (0.03 to 0.11). The difference is 0.00 (-0.03 to +0.04), so the agents could still lose 0.03 more.
- **At 80M a stage 1 read-out does worse in stage 2 than it did at the start, in both runs:** 0.59 after 0.67 (C-seed1) and 0.57 after 0.70 (GLR-seed3). On average it falls by 0.11 (0.08 to 0.14). **That is a hint at most:**
  - The steps between aren't steady. The average loss from stage 1 to stage 2 is 0.04 at the start, 0.04 at 20M, 0.08 at 40M, 0.05 at 60M and 0.10 at 80M.
  - About half of the drop isn't about stage 2: tested on stage 1, the score falls by 0.05 (0.03 to 0.07) too.
  - The three untrained networks differ as much among themselves: they lose 0.03, 0.08 and 0.09 (from the run's stored scores; the tables give their average only). At 80M the loss is 0.03 (0.00 to 0.06) more than their average, a range that touches 0.
  - At the third convolution stage the loss is no larger at 80M than at the start.
  - I looked at it after the scores were known, and there are two runs.
- **Fitted anew on stage 2, the agents at 80M are level with the untrained network** (-0.01 (-0.03 to +0.01)). The plan's reading is no clear answer for both runs. With stage 2 weighted to be like stage 1, C-seed1's becomes "carried poorly".
- **The painted test isn't about the background alone.** Within a pair of pictures only the bullet's place differs. Between the stages the whole scene does: background, enemies, shots, other bullets and the ship's place. The ship is on average at 126 across in stage 1 and 97 in stage 2, and the boss is there in 84% and 8% of the pictures. Weighted for ship's place and number of bullets, the untrained network loses 0.04 (-0.01 to 0.08) and the agents at 40M and 60M 0.05 (0.02 to 0.08). The boss and the enemies aren't weighted.
- **The games' own frames: carried in another form by the marks, "mixed" once stage 2's frames are weighted to be like stage 1's.** Those marks compare frames that the number of bullets already gives away (next point). Balanced for that, refitting brings the score back to stage 1's level. Without refitting the agents at 40M and 60M lose 0.16 (0.13 to 0.21), which is 0.05 (0.01 to 0.09) more than the untrained network. So something in what they learned may be tied to stage 1. This test can't say whether that is the background, the enemies or something else.
- **The high scores on the games' own frames mostly come from whether there are bullets on the screen at all.** The number of bullets on the whole screen scores 0.86 in stage 1 and 0.85 in stage 2; the agents at 40M to 80M score 0.86 to 0.89 and 0.82 to 0.86.
  - That number includes the near bullet itself. Without it, it still scores 0.83 and 0.79 (with it 0.86 and 0.83, counted the same way, over all frames together).
  - 68% and 57% of the frames without a near bullet have no bullet at all. Among frames with a bullet, the number scores only 0.55 and 0.62.
  - The long run's 0.90 and 0.91 for its starting agents are the same kind of score, so they probably say less about bullets near the ship than they seem to. I didn't balance those frames.
- **On painted bullets, the trained agents don't score above the untrained network at the 256 units:** at 40M and 60M -0.02 (-0.04 to 0.00) in stage 1 and -0.01 (-0.03 to +0.01) in stage 2. On balanced frames they do, by +0.07 (+0.04 to +0.09) and +0.03 (+0.01 to +0.05).
- **The scores themselves are a lower bound.** This read-out is linear and fitted on about 530 painted pairs, and on balanced frames it was fitted without the balance. It finds little about a near bullet; that doesn't show that little is there. In the review, more pairs and a fit to the question itself raised single scores by some hundredths. Those trials aren't in this repo.
- **The third convolution stage tells more than the 256 units,** in both stages and in the untrained network too. The step to 256 units loses part of it, or stores it in a form that this read-out doesn't get.

What this can't show:

- Whether the agents use what can be read.
- Anything about bullets other than the orange balls, which are the same in both stages: missiles and what the second boss sends aren't counted.
- Why they lose more ships in stage 2. More or faster enemies, fewer bombs and less practice there are all still possible.

Two limits of the frames:

- **The games aren't all independent.** Half of the 80 start from only ten stored moments, four games each, and those four are spread over all three rounds. No game is in both the fit and the test, but another one from the same moment can be. The ranges count them as separate games, so they are probably too narrow, and the scores may be a little high.
- **The balance is rough in stage 1.** There the situation alone scores 0.45 (0.41 to 0.49), so its range leaves out a guess. The 2,076 frames without a near bullet in stage 1 and 1,953 in stage 2 count for about 470 and 524 once weighted.

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| labels_as_the_eye | 0.9868 | 1 | 76 |  |
| own_1to1_number-of-bullets | 0.8608 | 1 | 4757 | [0.8432, 0.8796] at 0.95 |
| own_1to2_number-of-bullets | 0.851 | 1 | 4757 | [0.8373, 0.8648] at 0.95 |
| own_2to2_number-of-bullets | 0.8535 | 1 | 4757 | [0.84, 0.8674] at 0.95 |
| own_1to1_ships-place | 0.6792 | 1 | 4757 | [0.646, 0.7115] at 0.95 |
| own_1to2_ships-place | 0.6419 | 1 | 4757 | [0.6168, 0.6677] at 0.95 |
| own_2to2_ships-place | 0.6651 | 1 | 4757 | [0.6408, 0.69] at 0.95 |
| own_1to1_both | 0.8701 | 1 | 4757 | [0.8541, 0.8872] at 0.95 |
| own_1to2_both | 0.8444 | 1 | 4757 | [0.8296, 0.8591] at 0.95 |
| own_2to2_both | 0.8586 | 1 | 4757 | [0.8437, 0.8733] at 0.95 |
| long_run_again_C-seed1 | 0.9012 | 1 | 989 |  |
| long_run_again_GLR-seed3 | 0.9106 | 1 | 989 |  |
| painted_1to1_picture | 0.735 | 1 | 1600 | [0.7036, 0.7654] at 0.95 |
| painted_1to2_picture | 0.6411 | 1 | 1600 | [0.6098, 0.6723] at 0.95 |
| painted_2to2_picture | 0.6935 | 1 | 1600 | [0.6626, 0.7268] at 0.95 |
| own_1to1_picture | 0.7875 | 1 | 4757 | [0.7519, 0.8211] at 0.95 |
| own_1to2_picture | 0.4796 | 1 | 4757 | [0.4517, 0.5084] at 0.95 |
| own_2to2_picture | 0.8474 | 1 | 4757 | [0.8233, 0.8723] at 0.95 |
| painted_1to1_untrained | 0.702 | 1 | 1600 | [0.6746, 0.7287] at 0.95 |
| painted_1to2_untrained | 0.6358 | 1 | 1600 | [0.6105, 0.6628] at 0.95 |
| painted_2to2_untrained | 0.6737 | 1 | 1600 | [0.6425, 0.7026] at 0.95 |
| own_1to1_untrained | 0.7711 | 1 | 4757 | [0.7437, 0.8002] at 0.95 |
| own_1to2_untrained | 0.6568 | 1 | 4757 | [0.6339, 0.6787] at 0.95 |
| own_2to2_untrained | 0.8009 | 1 | 4757 | [0.7788, 0.8229] at 0.95 |
| painted_1to1_C-seed1-start | 0.7263 | 1 | 1600 | [0.696, 0.7584] at 0.95 |
| painted_1to2_C-seed1-start | 0.675 | 1 | 1600 | [0.6386, 0.7138] at 0.95 |
| painted_2to2_C-seed1-start | 0.6822 | 1 | 1600 | [0.6515, 0.7117] at 0.95 |
| own_1to1_C-seed1-start | 0.8461 | 1 | 4757 | [0.8226, 0.8676] at 0.95 |
| own_1to2_C-seed1-start | 0.7711 | 1 | 4757 | [0.7425, 0.7994] at 0.95 |
| own_2to2_C-seed1-start | 0.8475 | 1 | 4757 | [0.8255, 0.8691] at 0.95 |
| painted_1to1_C-seed1-20M | 0.7129 | 1 | 1600 | [0.6806, 0.7503] at 0.95 |
| painted_1to2_C-seed1-20M | 0.652 | 1 | 1600 | [0.6194, 0.6828] at 0.95 |
| painted_2to2_C-seed1-20M | 0.685 | 1 | 1600 | [0.6522, 0.7173] at 0.95 |
| own_1to1_C-seed1-20M | 0.8941 | 1 | 4757 | [0.8729, 0.9144] at 0.95 |
| own_1to2_C-seed1-20M | 0.7619 | 1 | 4757 | [0.7339, 0.7891] at 0.95 |
| own_2to2_C-seed1-20M | 0.8478 | 1 | 4757 | [0.824, 0.8718] at 0.95 |
| painted_1to1_C-seed1-40M | 0.6894 | 1 | 1600 | [0.6641, 0.7174] at 0.95 |
| painted_1to2_C-seed1-40M | 0.5976 | 1 | 1600 | [0.566, 0.6254] at 0.95 |
| painted_2to2_C-seed1-40M | 0.6576 | 1 | 1600 | [0.6238, 0.6909] at 0.95 |
| own_1to1_C-seed1-40M | 0.8678 | 1 | 4757 | [0.8399, 0.892] at 0.95 |
| own_1to2_C-seed1-40M | 0.643 | 1 | 4757 | [0.6139, 0.6704] at 0.95 |
| own_2to2_C-seed1-40M | 0.8292 | 1 | 4757 | [0.804, 0.8536] at 0.95 |
| painted_1to1_C-seed1-60M | 0.6503 | 1 | 1600 | [0.6145, 0.6842] at 0.95 |
| painted_1to2_C-seed1-60M | 0.6125 | 1 | 1600 | [0.5777, 0.65] at 0.95 |
| painted_2to2_C-seed1-60M | 0.681 | 1 | 1600 | [0.652, 0.7118] at 0.95 |
| own_1to1_C-seed1-60M | 0.8775 | 1 | 4757 | [0.8507, 0.9044] at 0.95 |
| own_1to2_C-seed1-60M | 0.6992 | 1 | 4757 | [0.6708, 0.7278] at 0.95 |
| own_2to2_C-seed1-60M | 0.818 | 1 | 4757 | [0.7914, 0.8417] at 0.95 |
| painted_1to1_C-seed1-80M | 0.6904 | 1 | 1600 | [0.6559, 0.7255] at 0.95 |
| painted_1to2_C-seed1-80M | 0.5913 | 1 | 1600 | [0.5645, 0.6175] at 0.95 |
| painted_2to2_C-seed1-80M | 0.6562 | 1 | 1600 | [0.6175, 0.6895] at 0.95 |
| own_1to1_C-seed1-80M | 0.8609 | 1 | 4757 | [0.8314, 0.8875] at 0.95 |
| own_1to2_C-seed1-80M | 0.6654 | 1 | 4757 | [0.6357, 0.6929] at 0.95 |
| own_2to2_C-seed1-80M | 0.8353 | 1 | 4757 | [0.8079, 0.8631] at 0.95 |
| painted_1to1_GLR-seed3-start | 0.7289 | 1 | 1600 | [0.6953, 0.7619] at 0.95 |
| painted_1to2_GLR-seed3-start | 0.7027 | 1 | 1600 | [0.6692, 0.735] at 0.95 |
| painted_2to2_GLR-seed3-start | 0.7137 | 1 | 1600 | [0.6797, 0.7478] at 0.95 |
| own_1to1_GLR-seed3-start | 0.8765 | 1 | 4757 | [0.8529, 0.8987] at 0.95 |
| own_1to2_GLR-seed3-start | 0.7136 | 1 | 4757 | [0.6883, 0.7394] at 0.95 |
| own_2to2_GLR-seed3-start | 0.8237 | 1 | 4757 | [0.8035, 0.845] at 0.95 |
| painted_1to1_GLR-seed3-20M | 0.6718 | 1 | 1600 | [0.6372, 0.7061] at 0.95 |
| painted_1to2_GLR-seed3-20M | 0.6561 | 1 | 1600 | [0.6218, 0.6899] at 0.95 |
| painted_2to2_GLR-seed3-20M | 0.6987 | 1 | 1600 | [0.6644, 0.7309] at 0.95 |
| own_1to1_GLR-seed3-20M | 0.8875 | 1 | 4757 | [0.8635, 0.909] at 0.95 |
| own_1to2_GLR-seed3-20M | 0.7929 | 1 | 4757 | [0.7705, 0.8173] at 0.95 |
| own_2to2_GLR-seed3-20M | 0.8599 | 1 | 4757 | [0.8374, 0.8831] at 0.95 |
| painted_1to1_GLR-seed3-40M | 0.7 | 1 | 1600 | [0.6627, 0.7323] at 0.95 |
| painted_1to2_GLR-seed3-40M | 0.6387 | 1 | 1600 | [0.604, 0.6715] at 0.95 |
| painted_2to2_GLR-seed3-40M | 0.6862 | 1 | 1600 | [0.6491, 0.7198] at 0.95 |
| own_1to1_GLR-seed3-40M | 0.8945 | 1 | 4757 | [0.8732, 0.9161] at 0.95 |
| own_1to2_GLR-seed3-40M | 0.7421 | 1 | 4757 | [0.7174, 0.7671] at 0.95 |
| own_2to2_GLR-seed3-40M | 0.8499 | 1 | 4757 | [0.8294, 0.8704] at 0.95 |
| painted_1to1_GLR-seed3-60M | 0.6848 | 1 | 1600 | [0.6536, 0.7157] at 0.95 |
| painted_1to2_GLR-seed3-60M | 0.6175 | 1 | 1600 | [0.5806, 0.6481] at 0.95 |
| painted_2to2_GLR-seed3-60M | 0.6324 | 1 | 1600 | [0.6014, 0.6666] at 0.95 |
| own_1to1_GLR-seed3-60M | 0.8767 | 1 | 4757 | [0.8541, 0.9007] at 0.95 |
| own_1to2_GLR-seed3-60M | 0.7329 | 1 | 4757 | [0.707, 0.7582] at 0.95 |
| own_2to2_GLR-seed3-60M | 0.8576 | 1 | 4757 | [0.8357, 0.8792] at 0.95 |
| painted_1to1_GLR-seed3-80M | 0.6663 | 1 | 1600 | [0.6401, 0.6933] at 0.95 |
| painted_1to2_GLR-seed3-80M | 0.5737 | 1 | 1600 | [0.5418, 0.603] at 0.95 |
| painted_2to2_GLR-seed3-80M | 0.67 | 1 | 1600 | [0.6365, 0.7035] at 0.95 |
| own_1to1_GLR-seed3-80M | 0.8659 | 1 | 4757 | [0.8435, 0.8898] at 0.95 |
| own_1to2_GLR-seed3-80M | 0.6942 | 1 | 4757 | [0.6654, 0.7267] at 0.95 |
| own_2to2_GLR-seed3-80M | 0.8424 | 1 | 4757 | [0.8209, 0.8647] at 0.95 |

## Averages over agents, 256 units

| Test | Networks | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- | --- |
| Painted bullets | starting agents | 0.73 (0.70 to 0.75) | 0.69 (0.66 to 0.72) | 0.70 (0.67 to 0.72) |
| Painted bullets | agents at 20M | 0.69 (0.66 to 0.72) | 0.65 (0.63 to 0.68) | 0.69 (0.67 to 0.72) |
| Painted bullets | agents at 40M and 60M | 0.68 (0.66 to 0.70) | 0.62 (0.60 to 0.64) | 0.66 (0.64 to 0.68) |
| Painted bullets | agents at 80M | 0.68 (0.65 to 0.70) | 0.58 (0.56 to 0.60) | 0.66 (0.63 to 0.69) |
| Painted bullets | untrained | 0.70 (0.67 to 0.73) | 0.64 (0.61 to 0.66) | 0.67 (0.64 to 0.70) |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | 0.73 (0.70 to 0.75) | 0.69 (0.66 to 0.73) | 0.70 (0.67 to 0.73) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | 0.69 (0.66 to 0.72) | 0.68 (0.65 to 0.71) | 0.68 (0.65 to 0.71) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | 0.68 (0.66 to 0.70) | 0.63 (0.61 to 0.66) | 0.66 (0.63 to 0.68) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | 0.68 (0.65 to 0.70) | 0.60 (0.58 to 0.63) | 0.64 (0.60 to 0.67) |
| Painted bullets, stage 2 weighted to be like stage 1 | untrained | 0.70 (0.67 to 0.73) | 0.67 (0.64 to 0.70) | 0.67 (0.63 to 0.70) |
| Games' own frames, balanced | starting agents | 0.70 (0.66 to 0.74) | 0.60 (0.56 to 0.63) | 0.66 (0.63 to 0.70) |
| Games' own frames, balanced | agents at 20M | 0.73 (0.70 to 0.77) | 0.59 (0.55 to 0.62) | 0.73 (0.69 to 0.77) |
| Games' own frames, balanced | agents at 40M and 60M | 0.74 (0.71 to 0.78) | 0.58 (0.55 to 0.60) | 0.73 (0.70 to 0.76) |
| Games' own frames, balanced | agents at 80M | 0.73 (0.70 to 0.78) | 0.56 (0.54 to 0.59) | 0.71 (0.68 to 0.74) |
| Games' own frames, balanced | untrained | 0.67 (0.64 to 0.71) | 0.56 (0.53 to 0.59) | 0.70 (0.67 to 0.73) |

## Averages over agents, 256 units: change from 1 to 1

| Test | Networks | 1 to 2 less 1 to 1 | 1 to 2 less 1 to 1 beyond untrained | 2 to 2 less 1 to 1 | 2 to 2 less 1 to 1 beyond untrained |
| --- | --- | --- | --- | --- | --- |
| Painted bullets | starting agents | -0.04 (-0.08 to +0.00) | +0.03 (-0.01 to +0.07) | -0.03 (-0.06 to +0.00) | -0.00 (-0.03 to +0.04) |
| Painted bullets | agents at 20M | -0.04 (-0.08 to +0.00) | +0.03 (-0.01 to +0.07) | -0.00 (-0.04 to +0.04) | +0.03 (-0.01 to +0.07) |
| Painted bullets | agents at 40M and 60M | -0.06 (-0.09 to -0.04) | +0.00 (-0.03 to +0.04) | -0.02 (-0.04 to +0.01) | +0.01 (-0.02 to +0.04) |
| Painted bullets | agents at 80M | -0.10 (-0.13 to -0.06) | -0.03 (-0.06 to +0.00) | -0.02 (-0.05 to +0.02) | +0.01 (-0.02 to +0.05) |
| Painted bullets | untrained | -0.07 (-0.11 to -0.03) |  | -0.03 (-0.07 to +0.01) |  |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | -0.03 (-0.08 to +0.01) | +0.00 (-0.04 to +0.05) | -0.03 (-0.06 to +0.01) | +0.01 (-0.03 to +0.05) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | -0.02 (-0.06 to +0.03) | +0.02 (-0.02 to +0.06) | -0.01 (-0.06 to +0.03) | +0.02 (-0.02 to +0.07) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | -0.05 (-0.08 to -0.02) | -0.01 (-0.05 to +0.03) | -0.03 (-0.06 to +0.01) | +0.01 (-0.03 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | -0.08 (-0.11 to -0.04) | -0.04 (-0.08 to -0.00) | -0.04 (-0.08 to +0.00) | -0.01 (-0.05 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | untrained | -0.04 (-0.08 to +0.01) |  | -0.04 (-0.08 to +0.01) |  |
| Games' own frames, balanced | starting agents | -0.10 (-0.15 to -0.05) | +0.01 (-0.03 to +0.06) | -0.03 (-0.08 to +0.02) | -0.06 (-0.09 to -0.01) |
| Games' own frames, balanced | agents at 20M | -0.14 (-0.19 to -0.09) | -0.03 (-0.07 to +0.02) | -0.00 (-0.05 to +0.05) | -0.03 (-0.07 to +0.02) |
| Games' own frames, balanced | agents at 40M and 60M | -0.16 (-0.21 to -0.13) | -0.05 (-0.09 to -0.01) | -0.01 (-0.06 to +0.03) | -0.04 (-0.07 to -0.00) |
| Games' own frames, balanced | agents at 80M | -0.17 (-0.22 to -0.13) | -0.06 (-0.11 to -0.01) | -0.03 (-0.08 to +0.03) | -0.05 (-0.09 to -0.01) |
| Games' own frames, balanced | untrained | -0.11 (-0.16 to -0.07) |  | +0.02 (-0.02 to +0.06) |  |

## Averages over agents, 256 units: above the untrained network

| Test | Networks | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- | --- |
| Painted bullets | starting agents | +0.03 (+0.00 to +0.05) | +0.05 (+0.02 to +0.09) | +0.02 (+0.00 to +0.05) |
| Painted bullets | agents at 20M | -0.01 (-0.04 to +0.02) | +0.02 (-0.00 to +0.04) | +0.02 (-0.01 to +0.04) |
| Painted bullets | agents at 40M and 60M | -0.02 (-0.04 to +0.00) | -0.02 (-0.04 to +0.01) | -0.01 (-0.03 to +0.01) |
| Painted bullets | agents at 80M | -0.02 (-0.05 to +0.00) | -0.05 (-0.08 to -0.03) | -0.01 (-0.03 to +0.01) |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | +0.03 (+0.00 to +0.05) | +0.03 (-0.01 to +0.07) | +0.03 (-0.00 to +0.07) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | -0.01 (-0.04 to +0.02) | +0.01 (-0.02 to +0.04) | +0.01 (-0.01 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | -0.02 (-0.04 to +0.00) | -0.03 (-0.06 to -0.00) | -0.01 (-0.04 to +0.02) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | -0.02 (-0.05 to +0.00) | -0.06 (-0.10 to -0.04) | -0.03 (-0.07 to +0.01) |
| Games' own frames, balanced | starting agents | +0.02 (-0.01 to +0.05) | +0.04 (+0.01 to +0.07) | -0.03 (-0.05 to -0.01) |
| Games' own frames, balanced | agents at 20M | +0.06 (+0.03 to +0.09) | +0.03 (+0.00 to +0.06) | +0.03 (+0.01 to +0.05) |
| Games' own frames, balanced | agents at 40M and 60M | +0.07 (+0.04 to +0.09) | +0.02 (-0.01 to +0.05) | +0.03 (+0.01 to +0.05) |
| Games' own frames, balanced | agents at 80M | +0.06 (+0.03 to +0.10) | +0.00 (-0.03 to +0.03) | +0.01 (-0.01 to +0.03) |

## Averages over agents, 256 units: agents at 80M less the starting agents

| Test | 1 to 1 | 1 to 2 | 2 to 2 | 1 to 2 less 1 to 1 |
| --- | --- | --- | --- | --- |
| Painted bullets | -0.05 (-0.07 to -0.03) | -0.11 (-0.14 to -0.08) | -0.03 (-0.06 to -0.01) | -0.06 (-0.10 to -0.02) |
| Painted bullets, stage 2 weighted to be like stage 1 | -0.05 (-0.07 to -0.03) | -0.09 (-0.13 to -0.06) | -0.06 (-0.10 to -0.02) | -0.04 (-0.09 to -0.00) |
| Games' own frames, balanced | +0.04 (+0.02 to +0.06) | -0.03 (-0.07 to -0.00) | +0.04 (+0.02 to +0.07) | -0.07 (-0.12 to -0.03) |

## Averages over agents, conv 3

| Test | Networks | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- | --- |
| Painted bullets | starting agents | 0.81 (0.78 to 0.83) | 0.72 (0.68 to 0.75) | 0.78 (0.75 to 0.81) |
| Painted bullets | agents at 20M | 0.78 (0.75 to 0.80) | 0.69 (0.66 to 0.72) | 0.75 (0.72 to 0.78) |
| Painted bullets | agents at 40M and 60M | 0.77 (0.74 to 0.79) | 0.68 (0.65 to 0.70) | 0.74 (0.71 to 0.76) |
| Painted bullets | agents at 80M | 0.76 (0.74 to 0.79) | 0.69 (0.66 to 0.72) | 0.73 (0.70 to 0.76) |
| Painted bullets | untrained | 0.73 (0.71 to 0.76) | 0.67 (0.64 to 0.70) | 0.72 (0.69 to 0.75) |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | 0.81 (0.78 to 0.83) | 0.75 (0.71 to 0.79) | 0.77 (0.74 to 0.81) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | 0.78 (0.75 to 0.80) | 0.72 (0.69 to 0.75) | 0.74 (0.70 to 0.77) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | 0.77 (0.74 to 0.79) | 0.71 (0.68 to 0.73) | 0.73 (0.70 to 0.76) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | 0.76 (0.74 to 0.79) | 0.73 (0.70 to 0.76) | 0.73 (0.69 to 0.76) |
| Painted bullets, stage 2 weighted to be like stage 1 | untrained | 0.73 (0.71 to 0.76) | 0.72 (0.68 to 0.75) | 0.72 (0.69 to 0.76) |
| Games' own frames, balanced | starting agents | 0.80 (0.76 to 0.83) | 0.60 (0.58 to 0.63) | 0.83 (0.80 to 0.86) |
| Games' own frames, balanced | agents at 20M | 0.80 (0.77 to 0.84) | 0.63 (0.60 to 0.66) | 0.79 (0.76 to 0.82) |
| Games' own frames, balanced | agents at 40M and 60M | 0.80 (0.76 to 0.83) | 0.62 (0.60 to 0.65) | 0.80 (0.78 to 0.83) |
| Games' own frames, balanced | agents at 80M | 0.82 (0.78 to 0.85) | 0.63 (0.61 to 0.66) | 0.81 (0.78 to 0.84) |
| Games' own frames, balanced | untrained | 0.76 (0.72 to 0.81) | 0.62 (0.60 to 0.65) | 0.78 (0.74 to 0.81) |

## Averages over agents, conv 3: change from 1 to 1

| Test | Networks | 1 to 2 less 1 to 1 | 1 to 2 less 1 to 1 beyond untrained | 2 to 2 less 1 to 1 | 2 to 2 less 1 to 1 beyond untrained |
| --- | --- | --- | --- | --- | --- |
| Painted bullets | starting agents | -0.09 (-0.13 to -0.05) | -0.03 (-0.07 to +0.01) | -0.03 (-0.07 to +0.01) | -0.02 (-0.06 to +0.02) |
| Painted bullets | agents at 20M | -0.09 (-0.13 to -0.04) | -0.02 (-0.06 to +0.01) | -0.03 (-0.07 to +0.02) | -0.02 (-0.05 to +0.02) |
| Painted bullets | agents at 40M and 60M | -0.09 (-0.12 to -0.05) | -0.03 (-0.06 to +0.01) | -0.03 (-0.07 to +0.00) | -0.02 (-0.05 to +0.01) |
| Painted bullets | agents at 80M | -0.07 (-0.11 to -0.03) | -0.01 (-0.05 to +0.03) | -0.03 (-0.07 to +0.01) | -0.02 (-0.06 to +0.02) |
| Painted bullets | untrained | -0.06 (-0.11 to -0.02) |  | -0.01 (-0.05 to +0.03) |  |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | -0.06 (-0.10 to -0.01) | -0.04 (-0.08 to +0.00) | -0.04 (-0.08 to +0.01) | -0.02 (-0.06 to +0.02) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | -0.05 (-0.10 to -0.01) | -0.04 (-0.07 to -0.00) | -0.04 (-0.08 to +0.00) | -0.03 (-0.06 to +0.01) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | -0.06 (-0.09 to -0.03) | -0.04 (-0.07 to -0.01) | -0.04 (-0.08 to -0.00) | -0.03 (-0.06 to +0.01) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | -0.03 (-0.07 to +0.00) | -0.02 (-0.05 to +0.02) | -0.04 (-0.08 to +0.00) | -0.03 (-0.07 to +0.02) |
| Painted bullets, stage 2 weighted to be like stage 1 | untrained | -0.02 (-0.06 to +0.03) |  | -0.01 (-0.05 to +0.03) |  |
| Games' own frames, balanced | starting agents | -0.19 (-0.23 to -0.15) | -0.05 (-0.08 to -0.02) | +0.03 (-0.02 to +0.07) | +0.02 (-0.00 to +0.04) |
| Games' own frames, balanced | agents at 20M | -0.18 (-0.23 to -0.13) | -0.04 (-0.07 to -0.00) | -0.02 (-0.06 to +0.03) | -0.03 (-0.05 to -0.00) |
| Games' own frames, balanced | agents at 40M and 60M | -0.17 (-0.22 to -0.13) | -0.04 (-0.07 to -0.01) | +0.01 (-0.04 to +0.05) | -0.01 (-0.03 to +0.02) |
| Games' own frames, balanced | agents at 80M | -0.18 (-0.23 to -0.14) | -0.04 (-0.08 to -0.01) | -0.00 (-0.05 to +0.04) | -0.02 (-0.04 to +0.01) |
| Games' own frames, balanced | untrained | -0.14 (-0.19 to -0.09) |  | +0.01 (-0.03 to +0.06) |  |

## Averages over agents, conv 3: above the untrained network

| Test | Networks | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- | --- |
| Painted bullets | starting agents | +0.08 (+0.05 to +0.10) | +0.05 (+0.02 to +0.07) | +0.05 (+0.03 to +0.08) |
| Painted bullets | agents at 20M | +0.04 (+0.02 to +0.06) | +0.02 (-0.01 to +0.04) | +0.03 (+0.01 to +0.05) |
| Painted bullets | agents at 40M and 60M | +0.03 (+0.01 to +0.05) | +0.01 (-0.02 to +0.03) | +0.01 (-0.01 to +0.04) |
| Painted bullets | agents at 80M | +0.03 (+0.00 to +0.06) | +0.02 (-0.00 to +0.04) | +0.01 (-0.01 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | starting agents | +0.08 (+0.05 to +0.10) | +0.04 (+0.00 to +0.07) | +0.05 (+0.02 to +0.08) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 20M | +0.04 (+0.02 to +0.06) | +0.01 (-0.02 to +0.03) | +0.01 (-0.01 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 40M and 60M | +0.03 (+0.01 to +0.05) | -0.01 (-0.04 to +0.02) | +0.01 (-0.02 to +0.04) |
| Painted bullets, stage 2 weighted to be like stage 1 | agents at 80M | +0.03 (+0.00 to +0.06) | +0.01 (-0.01 to +0.04) | +0.00 (-0.03 to +0.04) |
| Games' own frames, balanced | starting agents | +0.04 (+0.02 to +0.05) | -0.02 (-0.05 to +0.01) | +0.05 (+0.04 to +0.07) |
| Games' own frames, balanced | agents at 20M | +0.04 (+0.02 to +0.06) | +0.01 (-0.02 to +0.03) | +0.01 (-0.00 to +0.03) |
| Games' own frames, balanced | agents at 40M and 60M | +0.03 (+0.01 to +0.05) | -0.00 (-0.02 to +0.02) | +0.03 (+0.01 to +0.04) |
| Games' own frames, balanced | agents at 80M | +0.05 (+0.03 to +0.08) | +0.01 (-0.01 to +0.04) | +0.04 (+0.02 to +0.05) |

## Averages over agents, conv 3: agents at 80M less the starting agents

| Test | 1 to 1 | 1 to 2 | 2 to 2 | 1 to 2 less 1 to 1 |
| --- | --- | --- | --- | --- |
| Painted bullets | -0.05 (-0.07 to -0.02) | -0.03 (-0.05 to +0.00) | -0.04 (-0.07 to -0.02) | +0.02 (-0.02 to +0.05) |
| Painted bullets, stage 2 weighted to be like stage 1 | -0.05 (-0.07 to -0.02) | -0.02 (-0.05 to +0.01) | -0.05 (-0.08 to -0.02) | +0.02 (-0.02 to +0.06) |
| Games' own frames, balanced | +0.02 (+0.00 to +0.04) | +0.03 (+0.00 to +0.06) | -0.02 (-0.03 to -0.01) | +0.01 (-0.02 to +0.04) |

## Added after the review: the scenes, and what the number of bullets says

|  | stage 1 | stage 2 |
| --- | --- | --- |
| painted: ship's place across, mean | 126 | 97 |
| painted: ship's place down, mean | 240 | 241 |
| painted: share with the boss | 0.84 | 0.08 |
| painted: other bullets, mean | 1.91 | 2.56 |
| own: score of the number of bullets | 0.86 | 0.83 |
| own: the same, without the near bullet itself | 0.83 | 0.79 |
| own: the same as the first, among frames with a bullet | 0.55 | 0.62 |
| own: share without any bullet, of frames without a near one | 0.68 | 0.57 |
| own: frames without a near bullet | 2076 | 1953 |
| own: as many as these count for once balanced | 470 | 524 |

## Added after the first results: how far the situation alone gets, without looking near the ship

| Known of the frame | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| number of bullets | 0.86 (0.84 to 0.88) | 0.85 (0.84 to 0.86) | 0.85 (0.84 to 0.87) |
| ship's place | 0.68 (0.65 to 0.71) | 0.64 (0.62 to 0.67) | 0.67 (0.64 to 0.69) |
| both, and the boss | 0.87 (0.85 to 0.89) | 0.84 (0.83 to 0.86) | 0.86 (0.84 to 0.87) |

## Added after the first results: the games' own frames, balanced for the situation, 256 units

| Network | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| the situation alone | 0.45 (0.41 to 0.49) | 0.51 (0.48 to 0.54) | 0.51 (0.48 to 0.55) |
| the picture itself | 0.67 (0.62 to 0.72) | 0.48 (0.44 to 0.51) | 0.75 (0.72 to 0.78) |
| untrained network | 0.67 (0.64 to 0.71) | 0.56 (0.53 to 0.59) | 0.70 (0.67 to 0.73) |
| C-seed1 start | 0.65 (0.61 to 0.70) | 0.63 (0.58 to 0.67) | 0.70 (0.66 to 0.74) |
| C-seed1 20M | 0.74 (0.70 to 0.78) | 0.61 (0.57 to 0.64) | 0.72 (0.68 to 0.76) |
| C-seed1 40M | 0.72 (0.68 to 0.76) | 0.57 (0.54 to 0.60) | 0.73 (0.70 to 0.77) |
| C-seed1 60M | 0.75 (0.71 to 0.79) | 0.58 (0.55 to 0.62) | 0.69 (0.66 to 0.73) |
| C-seed1 80M | 0.72 (0.68 to 0.77) | 0.54 (0.50 to 0.57) | 0.72 (0.68 to 0.76) |
| GLR-seed3 start | 0.74 (0.69 to 0.78) | 0.57 (0.53 to 0.60) | 0.63 (0.60 to 0.67) |
| GLR-seed3 20M | 0.72 (0.68 to 0.77) | 0.57 (0.54 to 0.61) | 0.74 (0.70 to 0.78) |
| GLR-seed3 40M | 0.74 (0.70 to 0.78) | 0.55 (0.52 to 0.59) | 0.73 (0.69 to 0.76) |
| GLR-seed3 60M | 0.74 (0.70 to 0.79) | 0.60 (0.57 to 0.63) | 0.75 (0.72 to 0.79) |
| GLR-seed3 80M | 0.75 (0.71 to 0.79) | 0.59 (0.55 to 0.63) | 0.70 (0.66 to 0.74) |

## Added after the first results: the games' own frames, balanced for the situation, conv 3

| Network | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| the situation alone | 0.45 (0.41 to 0.49) | 0.51 (0.48 to 0.54) | 0.51 (0.48 to 0.55) |
| the picture itself | 0.67 (0.62 to 0.72) | 0.48 (0.44 to 0.51) | 0.75 (0.72 to 0.78) |
| untrained network | 0.76 (0.72 to 0.81) | 0.62 (0.60 to 0.65) | 0.78 (0.74 to 0.81) |
| C-seed1 start | 0.79 (0.75 to 0.83) | 0.60 (0.57 to 0.63) | 0.84 (0.81 to 0.86) |
| C-seed1 20M | 0.80 (0.76 to 0.84) | 0.63 (0.60 to 0.66) | 0.78 (0.75 to 0.81) |
| C-seed1 40M | 0.81 (0.77 to 0.85) | 0.62 (0.59 to 0.65) | 0.80 (0.78 to 0.83) |
| C-seed1 60M | 0.80 (0.76 to 0.84) | 0.58 (0.55 to 0.61) | 0.77 (0.75 to 0.81) |
| C-seed1 80M | 0.80 (0.77 to 0.84) | 0.62 (0.59 to 0.66) | 0.81 (0.78 to 0.84) |
| GLR-seed3 start | 0.81 (0.77 to 0.84) | 0.61 (0.58 to 0.64) | 0.82 (0.79 to 0.85) |
| GLR-seed3 20M | 0.81 (0.77 to 0.85) | 0.63 (0.60 to 0.66) | 0.80 (0.76 to 0.83) |
| GLR-seed3 40M | 0.78 (0.74 to 0.82) | 0.62 (0.59 to 0.65) | 0.81 (0.78 to 0.84) |
| GLR-seed3 60M | 0.80 (0.77 to 0.84) | 0.66 (0.63 to 0.69) | 0.82 (0.79 to 0.85) |
| GLR-seed3 80M | 0.83 (0.80 to 0.86) | 0.65 (0.62 to 0.68) | 0.81 (0.78 to 0.85) |

## Painted bullets: the same kind of bullet in both stages; the scene behind it differs (background, enemies, ship's place)

| Network | 1 to 1 | 1 to 2 | 2 to 2 | 1 to 2 less 1 to 1 | Reading |
| --- | --- | --- | --- | --- | --- |
| the picture itself | 0.73 (0.70 to 0.77) | 0.64 (0.61 to 0.67) | 0.69 (0.66 to 0.73) | -0.09 (-0.13 to -0.05) |  |
| untrained network | 0.70 (0.67 to 0.73) | 0.64 (0.61 to 0.66) | 0.67 (0.64 to 0.70) | -0.07 (-0.11 to -0.03) |  |
| C-seed1 start | 0.73 (0.70 to 0.76) | 0.67 (0.64 to 0.71) | 0.68 (0.65 to 0.71) | -0.05 (-0.10 to +0.00) | no clear answer |
| C-seed1 20M | 0.71 (0.68 to 0.75) | 0.65 (0.62 to 0.68) | 0.68 (0.65 to 0.72) | -0.06 (-0.11 to -0.01) | no clear answer |
| C-seed1 40M | 0.69 (0.66 to 0.72) | 0.60 (0.57 to 0.63) | 0.66 (0.62 to 0.69) | -0.09 (-0.13 to -0.05) | no clear answer |
| C-seed1 60M | 0.65 (0.61 to 0.68) | 0.61 (0.58 to 0.65) | 0.68 (0.65 to 0.71) | -0.04 (-0.09 to +0.01) | no clear answer |
| C-seed1 80M | 0.69 (0.66 to 0.73) | 0.59 (0.56 to 0.62) | 0.66 (0.62 to 0.69) | -0.10 (-0.14 to -0.06) | no clear answer |
| GLR-seed3 start | 0.73 (0.70 to 0.76) | 0.70 (0.67 to 0.73) | 0.71 (0.68 to 0.75) | -0.03 (-0.07 to +0.02) | carried as it is |
| GLR-seed3 20M | 0.67 (0.64 to 0.71) | 0.66 (0.62 to 0.69) | 0.70 (0.66 to 0.73) | -0.02 (-0.06 to +0.03) | no clear answer |
| GLR-seed3 40M | 0.70 (0.66 to 0.73) | 0.64 (0.60 to 0.67) | 0.69 (0.65 to 0.72) | -0.06 (-0.11 to -0.01) | no clear answer |
| GLR-seed3 60M | 0.68 (0.65 to 0.72) | 0.62 (0.58 to 0.65) | 0.63 (0.60 to 0.67) | -0.07 (-0.11 to -0.03) | carried poorly |
| GLR-seed3 80M | 0.67 (0.64 to 0.69) | 0.57 (0.54 to 0.60) | 0.67 (0.64 to 0.70) | -0.09 (-0.14 to -0.05) | no clear answer |

Reading over the four agents at 40M and 60M: **no clear answer**.

## Painted bullets, stage 2 weighted to be like stage 1

| Network | 1 to 1 | 1 to 2 | 2 to 2 | Reading |
| --- | --- | --- | --- | --- |
| the picture itself | 0.73 (0.70 to 0.77) | 0.69 (0.66 to 0.72) | 0.69 (0.65 to 0.73) |  |
| untrained network | 0.70 (0.67 to 0.73) | 0.67 (0.64 to 0.70) | 0.67 (0.63 to 0.70) |  |
| C-seed1 start | 0.73 (0.70 to 0.76) | 0.70 (0.65 to 0.74) | 0.68 (0.65 to 0.72) | no clear answer |
| C-seed1 20M | 0.71 (0.68 to 0.75) | 0.69 (0.65 to 0.73) | 0.67 (0.63 to 0.70) | no clear answer |
| C-seed1 40M | 0.69 (0.66 to 0.72) | 0.63 (0.59 to 0.66) | 0.64 (0.61 to 0.68) | no clear answer |
| C-seed1 60M | 0.65 (0.61 to 0.68) | 0.63 (0.60 to 0.67) | 0.67 (0.63 to 0.70) | no clear answer |
| C-seed1 80M | 0.69 (0.66 to 0.73) | 0.62 (0.59 to 0.65) | 0.64 (0.60 to 0.68) | carried poorly |
| GLR-seed3 start | 0.73 (0.70 to 0.76) | 0.69 (0.65 to 0.74) | 0.72 (0.67 to 0.76) | carried in another form |
| GLR-seed3 20M | 0.67 (0.64 to 0.71) | 0.66 (0.62 to 0.71) | 0.69 (0.65 to 0.73) | no clear answer |
| GLR-seed3 40M | 0.70 (0.66 to 0.73) | 0.65 (0.61 to 0.70) | 0.67 (0.63 to 0.71) | no clear answer |
| GLR-seed3 60M | 0.68 (0.65 to 0.72) | 0.62 (0.58 to 0.66) | 0.63 (0.59 to 0.68) | no clear answer |
| GLR-seed3 80M | 0.67 (0.64 to 0.69) | 0.58 (0.54 to 0.62) | 0.64 (0.60 to 0.68) | no clear answer |

Readings that the weighting changes: C-seed1 80M (from "no clear answer" to "carried poorly"), GLR-seed3 start (from "carried as it is" to "carried in another form"), GLR-seed3 60M (from "carried poorly" to "no clear answer").

Reading over the four agents at 40M and 60M: **no clear answer**.

## Painted bullets, above the untrained network

| Network | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| C-seed1 start | +0.02 (-0.01 to +0.05) | +0.04 (+0.00 to +0.08) | +0.01 (-0.03 to +0.04) |
| C-seed1 20M | +0.01 (-0.02 to +0.05) | +0.02 (-0.02 to +0.05) | +0.01 (-0.02 to +0.05) |
| C-seed1 40M | -0.01 (-0.04 to +0.02) | -0.04 (-0.07 to -0.01) | -0.02 (-0.05 to +0.02) |
| C-seed1 60M | -0.05 (-0.09 to -0.01) | -0.02 (-0.07 to +0.02) | +0.01 (-0.02 to +0.04) |
| C-seed1 80M | -0.01 (-0.05 to +0.02) | -0.04 (-0.08 to -0.01) | -0.02 (-0.05 to +0.01) |
| GLR-seed3 start | +0.03 (-0.00 to +0.06) | +0.07 (+0.03 to +0.10) | +0.04 (+0.01 to +0.07) |
| GLR-seed3 20M | -0.03 (-0.06 to +0.00) | +0.02 (-0.01 to +0.05) | +0.02 (-0.00 to +0.05) |
| GLR-seed3 40M | -0.00 (-0.04 to +0.03) | +0.00 (-0.03 to +0.04) | +0.01 (-0.02 to +0.05) |
| GLR-seed3 60M | -0.02 (-0.05 to +0.01) | -0.02 (-0.05 to +0.01) | -0.04 (-0.08 to -0.00) |
| GLR-seed3 80M | -0.04 (-0.06 to -0.01) | -0.06 (-0.10 to -0.03) | -0.00 (-0.04 to +0.03) |

## Painted bullets by layer, 1 to 1

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.73 | 0.75 | 0.75 | 0.73 | 0.70 |
| C-seed1 start | 0.73 | 0.76 | 0.79 | 0.81 | 0.73 |
| C-seed1 20M | 0.73 | 0.74 | 0.76 | 0.78 | 0.71 |
| C-seed1 40M | 0.73 | 0.74 | 0.75 | 0.79 | 0.69 |
| C-seed1 60M | 0.73 | 0.73 | 0.75 | 0.76 | 0.65 |
| C-seed1 80M | 0.73 | 0.74 | 0.76 | 0.77 | 0.69 |
| GLR-seed3 start | 0.73 | 0.76 | 0.76 | 0.81 | 0.73 |
| GLR-seed3 20M | 0.73 | 0.74 | 0.75 | 0.78 | 0.67 |
| GLR-seed3 40M | 0.73 | 0.76 | 0.75 | 0.77 | 0.70 |
| GLR-seed3 60M | 0.73 | 0.76 | 0.76 | 0.76 | 0.68 |
| GLR-seed3 80M | 0.73 | 0.76 | 0.75 | 0.76 | 0.67 |

## Painted bullets by layer, 1 to 2

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.64 | 0.66 | 0.66 | 0.67 | 0.64 |
| C-seed1 start | 0.64 | 0.66 | 0.68 | 0.71 | 0.67 |
| C-seed1 20M | 0.64 | 0.64 | 0.69 | 0.70 | 0.65 |
| C-seed1 40M | 0.64 | 0.64 | 0.68 | 0.67 | 0.60 |
| C-seed1 60M | 0.64 | 0.65 | 0.70 | 0.68 | 0.61 |
| C-seed1 80M | 0.64 | 0.66 | 0.68 | 0.70 | 0.59 |
| GLR-seed3 start | 0.64 | 0.66 | 0.70 | 0.73 | 0.70 |
| GLR-seed3 20M | 0.64 | 0.64 | 0.68 | 0.68 | 0.66 |
| GLR-seed3 40M | 0.64 | 0.66 | 0.68 | 0.69 | 0.64 |
| GLR-seed3 60M | 0.64 | 0.66 | 0.68 | 0.66 | 0.62 |
| GLR-seed3 80M | 0.64 | 0.65 | 0.68 | 0.68 | 0.57 |

## Painted bullets by layer, 2 to 2

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.69 | 0.72 | 0.72 | 0.72 | 0.67 |
| C-seed1 start | 0.69 | 0.72 | 0.72 | 0.79 | 0.68 |
| C-seed1 20M | 0.69 | 0.70 | 0.74 | 0.73 | 0.68 |
| C-seed1 40M | 0.69 | 0.70 | 0.73 | 0.74 | 0.66 |
| C-seed1 60M | 0.69 | 0.71 | 0.72 | 0.71 | 0.68 |
| C-seed1 80M | 0.69 | 0.72 | 0.73 | 0.74 | 0.66 |
| GLR-seed3 start | 0.69 | 0.72 | 0.73 | 0.77 | 0.71 |
| GLR-seed3 20M | 0.69 | 0.71 | 0.72 | 0.77 | 0.70 |
| GLR-seed3 40M | 0.69 | 0.72 | 0.71 | 0.73 | 0.69 |
| GLR-seed3 60M | 0.69 | 0.71 | 0.73 | 0.76 | 0.63 |
| GLR-seed3 80M | 0.69 | 0.71 | 0.73 | 0.73 | 0.67 |

## The games' own frames

| Network | 1 to 1 | 1 to 2 | 2 to 2 | 1 to 2 less 1 to 1 | Reading |
| --- | --- | --- | --- | --- | --- |
| the picture itself | 0.79 (0.75 to 0.82) | 0.48 (0.45 to 0.51) | 0.85 (0.82 to 0.87) | -0.31 (-0.35 to -0.26) |  |
| untrained network | 0.77 (0.74 to 0.80) | 0.66 (0.63 to 0.68) | 0.80 (0.78 to 0.82) | -0.11 (-0.15 to -0.08) |  |
| C-seed1 start | 0.85 (0.82 to 0.87) | 0.77 (0.74 to 0.80) | 0.85 (0.83 to 0.87) | -0.07 (-0.11 to -0.04) | carried in another form |
| C-seed1 20M | 0.89 (0.87 to 0.91) | 0.76 (0.73 to 0.79) | 0.85 (0.82 to 0.87) | -0.13 (-0.16 to -0.10) | carried in another form |
| C-seed1 40M | 0.87 (0.84 to 0.89) | 0.64 (0.61 to 0.67) | 0.83 (0.80 to 0.85) | -0.22 (-0.26 to -0.18) | carried in another form |
| C-seed1 60M | 0.88 (0.85 to 0.90) | 0.70 (0.67 to 0.73) | 0.82 (0.79 to 0.84) | -0.18 (-0.22 to -0.14) | carried poorly |
| C-seed1 80M | 0.86 (0.83 to 0.89) | 0.67 (0.64 to 0.69) | 0.84 (0.81 to 0.86) | -0.20 (-0.23 to -0.16) | carried in another form |
| GLR-seed3 start | 0.88 (0.85 to 0.90) | 0.71 (0.69 to 0.74) | 0.82 (0.80 to 0.84) | -0.16 (-0.19 to -0.13) | carried poorly |
| GLR-seed3 20M | 0.89 (0.86 to 0.91) | 0.79 (0.77 to 0.82) | 0.86 (0.84 to 0.88) | -0.09 (-0.13 to -0.06) | carried in another form |
| GLR-seed3 40M | 0.89 (0.87 to 0.92) | 0.74 (0.72 to 0.77) | 0.85 (0.83 to 0.87) | -0.15 (-0.18 to -0.12) | carried in another form |
| GLR-seed3 60M | 0.88 (0.85 to 0.90) | 0.73 (0.71 to 0.76) | 0.86 (0.84 to 0.88) | -0.14 (-0.18 to -0.11) | carried in another form |
| GLR-seed3 80M | 0.87 (0.84 to 0.89) | 0.69 (0.67 to 0.73) | 0.84 (0.82 to 0.86) | -0.17 (-0.21 to -0.13) | carried in another form |

Reading over the four agents at 40M and 60M: **carried in another form**.

## The games' own frames, stage 2 weighted to be like stage 1

| Network | 1 to 1 | 1 to 2 | 2 to 2 | Reading |
| --- | --- | --- | --- | --- |
| the picture itself | 0.79 (0.75 to 0.82) | 0.48 (0.45 to 0.52) | 0.86 (0.83 to 0.88) |  |
| untrained network | 0.77 (0.74 to 0.80) | 0.65 (0.62 to 0.67) | 0.81 (0.78 to 0.83) |  |
| C-seed1 start | 0.85 (0.82 to 0.87) | 0.76 (0.73 to 0.80) | 0.85 (0.83 to 0.88) | carried in another form |
| C-seed1 20M | 0.89 (0.87 to 0.91) | 0.75 (0.71 to 0.78) | 0.84 (0.82 to 0.87) | carried in another form |
| C-seed1 40M | 0.87 (0.84 to 0.89) | 0.67 (0.63 to 0.71) | 0.83 (0.80 to 0.86) | no clear answer |
| C-seed1 60M | 0.88 (0.85 to 0.90) | 0.72 (0.68 to 0.75) | 0.81 (0.79 to 0.84) | carried poorly |
| C-seed1 80M | 0.86 (0.83 to 0.89) | 0.68 (0.64 to 0.72) | 0.83 (0.79 to 0.87) | no clear answer |
| GLR-seed3 start | 0.88 (0.85 to 0.90) | 0.74 (0.71 to 0.76) | 0.84 (0.81 to 0.86) | carried in another form |
| GLR-seed3 20M | 0.89 (0.86 to 0.91) | 0.79 (0.76 to 0.82) | 0.86 (0.84 to 0.88) | carried in another form |
| GLR-seed3 40M | 0.89 (0.87 to 0.92) | 0.75 (0.72 to 0.79) | 0.85 (0.82 to 0.87) | carried in another form |
| GLR-seed3 60M | 0.88 (0.85 to 0.90) | 0.73 (0.70 to 0.77) | 0.85 (0.82 to 0.88) | carried in another form |
| GLR-seed3 80M | 0.87 (0.84 to 0.89) | 0.71 (0.67 to 0.74) | 0.86 (0.83 to 0.88) | carried in another form |

Readings that the weighting changes: C-seed1 40M (from "carried in another form" to "no clear answer"), C-seed1 80M (from "carried in another form" to "no clear answer"), GLR-seed3 start (from "carried poorly" to "carried in another form").

Reading over the four agents at 40M and 60M: **mixed**.

## The games' own frames, above the untrained network

| Network | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| C-seed1 start | +0.08 (+0.05 to +0.10) | +0.11 (+0.09 to +0.14) | +0.05 (+0.03 to +0.06) |
| C-seed1 20M | +0.12 (+0.10 to +0.14) | +0.11 (+0.08 to +0.13) | +0.05 (+0.03 to +0.07) |
| C-seed1 40M | +0.10 (+0.07 to +0.12) | -0.01 (-0.04 to +0.02) | +0.03 (+0.01 to +0.05) |
| C-seed1 60M | +0.11 (+0.08 to +0.13) | +0.04 (+0.01 to +0.07) | +0.02 (-0.00 to +0.04) |
| C-seed1 80M | +0.09 (+0.06 to +0.12) | +0.01 (-0.02 to +0.04) | +0.03 (+0.01 to +0.06) |
| GLR-seed3 start | +0.11 (+0.08 to +0.13) | +0.06 (+0.03 to +0.08) | +0.02 (+0.01 to +0.04) |
| GLR-seed3 20M | +0.12 (+0.09 to +0.14) | +0.14 (+0.11 to +0.16) | +0.06 (+0.04 to +0.07) |
| GLR-seed3 40M | +0.12 (+0.09 to +0.15) | +0.09 (+0.06 to +0.11) | +0.05 (+0.03 to +0.07) |
| GLR-seed3 60M | +0.11 (+0.08 to +0.13) | +0.08 (+0.05 to +0.10) | +0.06 (+0.04 to +0.07) |
| GLR-seed3 80M | +0.09 (+0.07 to +0.13) | +0.04 (+0.01 to +0.07) | +0.04 (+0.03 to +0.06) |

## The games' own frames by layer, 1 to 1

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.79 | 0.80 | 0.82 | 0.85 | 0.77 |
| C-seed1 start | 0.79 | 0.84 | 0.88 | 0.90 | 0.85 |
| C-seed1 20M | 0.79 | 0.85 | 0.89 | 0.92 | 0.89 |
| C-seed1 40M | 0.79 | 0.85 | 0.89 | 0.91 | 0.87 |
| C-seed1 60M | 0.79 | 0.85 | 0.89 | 0.91 | 0.88 |
| C-seed1 80M | 0.79 | 0.85 | 0.89 | 0.92 | 0.86 |
| GLR-seed3 start | 0.79 | 0.84 | 0.88 | 0.91 | 0.88 |
| GLR-seed3 20M | 0.79 | 0.83 | 0.90 | 0.92 | 0.89 |
| GLR-seed3 40M | 0.79 | 0.83 | 0.88 | 0.91 | 0.89 |
| GLR-seed3 60M | 0.79 | 0.82 | 0.89 | 0.92 | 0.88 |
| GLR-seed3 80M | 0.79 | 0.83 | 0.89 | 0.93 | 0.87 |

## The games' own frames by layer, 1 to 2

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.48 | 0.57 | 0.64 | 0.70 | 0.66 |
| C-seed1 start | 0.48 | 0.66 | 0.77 | 0.80 | 0.77 |
| C-seed1 20M | 0.48 | 0.67 | 0.72 | 0.78 | 0.76 |
| C-seed1 40M | 0.48 | 0.66 | 0.74 | 0.77 | 0.64 |
| C-seed1 60M | 0.48 | 0.66 | 0.71 | 0.76 | 0.70 |
| C-seed1 80M | 0.48 | 0.66 | 0.69 | 0.79 | 0.67 |
| GLR-seed3 start | 0.48 | 0.67 | 0.74 | 0.73 | 0.71 |
| GLR-seed3 20M | 0.48 | 0.66 | 0.80 | 0.81 | 0.79 |
| GLR-seed3 40M | 0.48 | 0.65 | 0.75 | 0.79 | 0.74 |
| GLR-seed3 60M | 0.48 | 0.66 | 0.77 | 0.83 | 0.73 |
| GLR-seed3 80M | 0.48 | 0.65 | 0.75 | 0.82 | 0.69 |

## The games' own frames by layer, 2 to 2

| Network | picture | conv 1 | conv 2 | conv 3 | 256 units |
| --- | --- | --- | --- | --- | --- |
| untrained network | 0.85 | 0.86 | 0.87 | 0.86 | 0.80 |
| C-seed1 start | 0.85 | 0.87 | 0.88 | 0.92 | 0.85 |
| C-seed1 20M | 0.85 | 0.88 | 0.88 | 0.89 | 0.85 |
| C-seed1 40M | 0.85 | 0.87 | 0.88 | 0.89 | 0.83 |
| C-seed1 60M | 0.85 | 0.87 | 0.88 | 0.88 | 0.82 |
| C-seed1 80M | 0.85 | 0.87 | 0.89 | 0.91 | 0.84 |
| GLR-seed3 start | 0.85 | 0.87 | 0.90 | 0.91 | 0.82 |
| GLR-seed3 20M | 0.85 | 0.88 | 0.89 | 0.90 | 0.86 |
| GLR-seed3 40M | 0.85 | 0.86 | 0.89 | 0.90 | 0.85 |
| GLR-seed3 60M | 0.85 | 0.87 | 0.88 | 0.91 | 0.86 |
| GLR-seed3 80M | 0.85 | 0.87 | 0.89 | 0.91 | 0.84 |

## Fitted on the games' own frames, asked about the painted ones

| Network | 1 to 1 | 1 to 2 | 2 to 2 | 1 to 2 less 1 to 1 | Reading |
| --- | --- | --- | --- | --- | --- |
| the picture itself | 0.54 (0.50 to 0.57) | 0.54 (0.51 to 0.58) | 0.52 (0.49 to 0.55) | +0.00 (-0.04 to +0.06) |  |
| untrained network | 0.51 (0.48 to 0.53) | 0.51 (0.49 to 0.53) | 0.47 (0.44 to 0.49) | +0.00 (-0.03 to +0.04) |  |
| C-seed1 start | 0.51 (0.48 to 0.54) | 0.49 (0.46 to 0.52) | 0.44 (0.40 to 0.47) | -0.02 (-0.07 to +0.02) | carried poorly |
| C-seed1 20M | 0.57 (0.53 to 0.60) | 0.57 (0.54 to 0.61) | 0.50 (0.47 to 0.54) | +0.01 (-0.05 to +0.06) | carried as it is |
| C-seed1 40M | 0.59 (0.56 to 0.63) | 0.51 (0.48 to 0.54) | 0.47 (0.43 to 0.50) | -0.09 (-0.14 to -0.04) | carried poorly |
| C-seed1 60M | 0.56 (0.53 to 0.58) | 0.52 (0.48 to 0.55) | 0.51 (0.47 to 0.54) | -0.04 (-0.08 to +0.00) | carried poorly |
| C-seed1 80M | 0.58 (0.54 to 0.61) | 0.53 (0.49 to 0.57) | 0.53 (0.49 to 0.57) | -0.05 (-0.10 to +0.00) | no clear answer |
| GLR-seed3 start | 0.49 (0.45 to 0.52) | 0.50 (0.47 to 0.54) | 0.45 (0.42 to 0.49) | +0.02 (-0.03 to +0.07) | no clear answer |
| GLR-seed3 20M | 0.55 (0.52 to 0.59) | 0.52 (0.48 to 0.55) | 0.51 (0.47 to 0.54) | -0.04 (-0.09 to +0.01) | carried in another form |
| GLR-seed3 40M | 0.49 (0.46 to 0.53) | 0.50 (0.47 to 0.54) | 0.47 (0.44 to 0.50) | +0.01 (-0.05 to +0.06) | no clear answer |
| GLR-seed3 60M | 0.54 (0.51 to 0.57) | 0.51 (0.47 to 0.55) | 0.53 (0.49 to 0.56) | -0.02 (-0.07 to +0.02) | carried in another form |
| GLR-seed3 80M | 0.49 (0.46 to 0.53) | 0.47 (0.43 to 0.51) | 0.45 (0.42 to 0.49) | -0.02 (-0.08 to +0.03) | no clear answer |

## The frames

|  | own frames | with a bullet near | games | painted pairs |
| --- | --- | --- | --- | --- |
| stage 1 | 2377 | 301 | 80 | 800 |
| stage 2 | 2380 | 427 | 71 | 800 |

## Shuffled labels, GLR-seed3 80M

| Test | 1 to 1 | 1 to 2 | 2 to 2 |
| --- | --- | --- | --- |
| painted | 0.51 | 0.50 | 0.49 |
| own | 0.51 | 0.50 | 0.50 |

## Checks

- checks.check_paint (hand-worked, property): a painted bullet changes its own pixels only, wherever it is, and lands where it should; a path is followed over 16 frames and dropped when two bullets come close; a bullet's middle on the upright picture by hand; the picture an agent sees is halved and rounded as the harness does it (the games compare it with the real one too); 50 painted bullets, 16 frames followed
- checks.check_readout (reference, planted signal, shuffled labels, hand-worked): the read-out through the frames' products is the ridge regression through the numbers themselves; the scores by hand, with ties and weights; a signal planted in both stages is found across them, one that has another form in the second stage is found only after refitting, and shuffled labels find nothing; no game is both fitted on and tested; the weights of `alike` bring back a spread that was changed; every reading of the plan comes out for numbers made for it; a planted signal scores 1.00 across stages, 0.48 when its form differs and 1.00 after refitting
- checks.check_report (hand-worked): the averages over agents, the losses, those beyond the untrained network's and 80M less the start, for scores made by hand; a group without agents is left out; the counts of bullets and of frames by hand; averages of made-up agents and counts of 12 made-up frames
- in the run: the long run's own scores of the starting agents come out again from its stored frames: C-seed1 0.901 (there 0.901), GLR-seed3 0.911 (there 0.911)
- in the run: of the first set, 192 of 193 pictures of stage 2 are labelled as the eye saw them, and 7 more have a bullet on the circle's edge; of the second set, 75 of 76 pictures of stage 2 are labelled as the eye saw them, and 4 more have a bullet on the circle's edge
- in the run: every picture that bullets are painted into, halved by this code, equals the one the agent saw
- in the run: shuffled labels give 0.5 on the real frames (the last table)
- in the run: once the frames are balanced, the situation alone scores 0.45 (0.41 to 0.49) in stage 1 and 0.51 (0.48 to 0.55) in stage 2; the run stops above 0.56. A range that leaves out 0.5 means that the balance is rough

## Deviations from the plan

- **The control with the situation was added after the first results were seen** (the three sections named so). It changes no mark and no reading. The first full run gave the same scores in the other tables.
- **The averages over agents, and what is counted of the scenes and of the bullets, were added to the run's code after a review.** They change no score, no mark and no reading. The comparison of 80M with the starting agents was chosen after its scores were known.
- The plan says of the painted bullets that only what is behind them differs. That holds within a pair of pictures. Between the stages the whole scene differs: background, enemies, shots, other bullets and the ship's place.
- A bullet counts only while its middle is on the picture, which the plan gained after the first check by eye and before any score of stage 2.
- The games were played by a call of their own (`--only games`), so the time below doesn't hold their 10 minutes. That was at an earlier commit, whose code for playing is the same.
- 80M arrived in time and is in the tables; by the plan it doesn't count towards the answer.
- The 200 and 80 pictures checked by eye come from the games of this run, not from games set apart. No label was fitted to them; the first set led to the change above, and the second was drawn after it.
- **Memory:** the run peaked at 3.23 GB, over the plan's 3 GB.

## Figures

- none

## Reproduce

```sh
./run.sh
```

Expected wall clock: about 40 min.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- Worth running next: what the agents do with a near bullet. Show them the painted pairs, the same picture with the bullet near and away, and compare how far the chances of each action move, and whether they move away from the bullet, in stage 1 and in stage 2. The pictures and snapshots are there, so it needs no training.
- **A bare `./run.sh` stops:** the full run needs six folders and files that aren't in the repo (`--data-dir`, `--rom-dir`, `--starts`, `--snapshots`, `--start-agents`, `--stored`). A rerun also overwrites this file with the tables only: the answer at the top, "Reading the result", the memory line and these notes are added afterwards.
- In results.json a loss is negative when the score falls: `loss 1 to 2` of -0.10 is the loss of 0.10 in the text above.
- Known limit of the checks: `check_report` can't tell the weighted painted test from the plain one, because its made-up scores are the same for both. The review worked the 80M averages out again and they match.

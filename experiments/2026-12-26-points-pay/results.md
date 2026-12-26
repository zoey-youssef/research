# points-pay - can a scoring reward pay for how much is scored, in any shooter, without making farming or dying worthwhile?: results

Experiment `2026-12-26-points-pay`, run on 2026-12-26 at research `8a397c6b902c` (code id `inputs.src` `419c5a25708c`). Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json).

## Reading

Written by hand after the run and corrected after a review; everything below it is generated.

**`log` with a fixed scale is a somewhat better scoring term than today's +0.1. It is not the fix for the agents' power-up problem.** It shows a stronger shot more clearly and works unchanged in four other shooters. But at the first boss the whole reward stays lower with the strong shot under every term, because these agents lose the ship much sooner with it. By plan.md's rule `log` is the choice; it does not pass every mark, since it misses the farming mark at the first boss, as today's term does.

**The term.** For each 4-frame step in play with a ship left, in which the score rises by d points:

> pay = 0.1 × min(5, log2(1 + d / m)), and at most 10 in all while the stage stands still

m is the median score rise of the scoring steps in 20 games of random play, measured once per game and then frozen. In Gunbird m = 400, so a step of 400 points pays 0.1, 1,200 pays 0.2, 2,800 pays 0.3, and 12,400 or more pays 0.5. Distance, clears, lost ships and game over stay as they are.

**What the strong shot does to these agents**

| | Seconds to the next lost ship, median: weak / strong | First boss outlasted: weak / strong | Extra whole reward with the strong shot: today | the same: `log` |
|---|---|---|---|---|
| First ship at the boss, 27 pairs | 35 / 8 | 10 / 1 | -2.16 (-3.34 to -0.96) | -1.68 (-2.86 to -0.47) |
| Second ship at the boss, 110 pairs | 16 / 13 | 24 / 15 | -0.59 (-1.29 to 0.15) | -0.53 (-1.30 to 0.17) |
| From the game's first step, 200 pairs (added, no mark) | 66 / 29 | 39 / 33 | 0.57 (0.30 to 0.84) | 0.77 (0.52 to 1.05) |

- **The ship goes within seconds, and the strong shot with it.** This is the main lead for why the agents don't stay powered up. ZOE-188 saw the same sign with an older agent (level 2 against 0). The cause isn't tested: the strong shot may bring on the boss's harder phase sooner, or be unfamiliar to agents that mostly play the boss with a weak one. It is also set in memory here and not earned.
- **Every clear in these pairs is an outlasted boss, none a kill.** So 10 against 1 means that the weak shot survives until the boss leaves more often, not that it beats the boss more often. Outlasting pays the clear's 10, the same as a kill, which was Zoey's choice.
- **Where the first ship's -1.68 comes from** (discounted, `log`; computed by hand outside `run.sh`): lost ships and game overs -1.44, fewer clears -0.56, less distance -0.31, scoring +0.62. So dying sooner costs the most, and the clears alone cost about what the scoring gains.
- **One clear pays far more than the extra points of a stronger shot:** 10 against about 0.6 for the first ship under `log`. It doesn't pay more than all points: Zoey's scoring pay averages 10.8 from a new game to the end of stage 1.
- **From the game's first step the strong shot already pays more today,** though for the second agent that gain can't be told from none, and the agents still don't stay powered up. A further 0.2 is weak grounds to expect a change.
- **These agents don't change here.** One trained with `log` could learn to survive with the strong shot; nothing here shows that it would.

**The questions**

| Question | Answer |
|---|---|
| 1. Does it show a stronger shot? | **Yes for the first ship, barely for the second,** looking at the scoring pay alone. First ship: 76% more points, with no clear change in the number of scoring steps (-15%, -30 to 4); today's pay rises 11% (range includes 0), `log` 50%. Second ship: 22% against 26%, and the range of that 4-point gap starts at 0.1. It comes from one of the two agents (8.8 points against 0.6, computed by hand outside `run.sh`) |
| 2. How soon? | First ship: +0.24 after 5 s and +0.67 after 10 s, about twice today's. Nothing in the first 2 s |
| 3. Does a better game earn more? | Yes, every mark passed. Over all pairs, seen from the start, slightly less often than today: 93.6% against 95.2%. Between two games past stage 1 67.5% against 67.6%: the weak spot found by `reward-check` stays |
| 4. Can it be farmed? | **The mark is missed at the first boss by all four terms. What the fights show is that waiting there pays about the same as clearing** (below) |
| 5. Is a death worth it? | No, never in 13 pairs. Only 5 of them are the real case, a spare ship traded for points: -1.4 to -1.8 each under `log`. In the other 8 it was the last ship, which costs 6 by itself. None was at the first boss |
| 6. 2 or 4 frames? | The same in all 131 credits, counted in 4-frame windows |
| 7. Other games? | Yes, but less evenly than today: a typical minute of Zoey's pays 0.87 to 1.90 times Gunbird's in Zanac, Truxton, Strikers 1945 and Gunhed, against 1.06 to 1.37 today. Truxton rests on 4 minutes, Zanac on 7 |
| 8. Does the scale hold still? | Fixed: 400 in each of five sets. Running: it fell from 400 to 200 as the agents changed, and the same games then paid 47% more |

**The farming miss.** Lead over Zoey's clears from the first boss's entrance, whole reward:

| Points-seeker (6 fights each) | today | `log` |
|---|---|---|
| Always shooting; killed the boss in 5 of 6 | 1.9 (1.1 to 2.7) | 1.5 (0.7 to 2.3) |
| Can hold its fire; killed it in 2 of 6 | 1.6 (0.6 to 2.6) | 0.9 (-0.5 to 2.0) |
| Mean pay of the second one's 4 fights that waited the boss out, against Zoey's clears | 15.8 against 14.7 | 15.2 against 15.1 |

- The first row is good play with look-ahead, not farming. It was meant to spare the boss; the second seeker was added after I saw that it didn't.
- Under `log` the second seeker's lead can't be told from none. Four fights by a player that tries every move from a savestate can't carry more than "about the same", in either direction.
- **What the limit does and doesn't guarantee:** scoring in one stop pays at most 10, as much as a clear. Waiting out a boss collects the points and the clear, and scoring while the stage moves has no limit. In the games here neither got above clearing by more than the table shows.

**Other limits**

- **Why not the other terms.** `log, tapered` misses question 1 for the second ship. Its reason to exist, a boss fight that hits the limit of 10, never came up in any pair. The running scale misses questions 1 and 8. If `log`'s thin pass on the second ship were a miss, the rule would still choose `log`.
- **m is coarse.** Gunbird's small scores come in steps of 200 and 400, so the median jumps between them; five equal sets say less than they seem to.
- **Not shown:** that an agent trained with `log` picks up more power-ups or plays better, or that training finds no other trick.

**What `log` leaves unpaid**

| What | Why, and how much in Zoey's games |
|---|---|
| Points of a step above 12,400 | The cap. 0.6% of all points, in 0.1% of the scoring steps |
| Most of the size of a big hit | The logarithm: 31 times the points pay 5 times as much |
| Scoring past 10 in one stop | The limit against farming. Never reached in Zoey's games |
| Picking up or holding a power-up | On purpose |

## Verdicts

| Claim | Verdict | Evidence |
|---|---|---|

## Metrics

| Metric | Value | Unit | n | CI |
|---|---|---|---|---|
| extra[second ship; today] | 0.2555 | discounted scoring pay | 110 | [0.1632, 0.3479] at 0.95 |
| gain[second ship; today] | 22.17 | % of the weak shot's pay | 110 | [13.29, 31.91] at 0.95 |
| extra_5s[second ship; today] | 0.07545 | scoring pay | 110 | [0.04545, 0.1073] at 0.95 |
| extra[second ship; log] | 0.3102 | discounted scoring pay | 110 | [0.2237, 0.394] at 0.95 |
| gain[second ship; log] | 26.5 | % of the weak shot's pay | 110 | [18.42, 35.17] at 0.95 |
| extra_5s[second ship; log] | 0.1521 | scoring pay | 110 | [0.1039, 0.1993] at 0.95 |
| extra[second ship; log, tapered] | 0.2405 | discounted scoring pay | 110 | [0.1725, 0.3016] at 0.95 |
| gain[second ship; log, tapered] | 24.44 | % of the weak shot's pay | 110 | [17.44, 32.44] at 0.95 |
| extra_5s[second ship; log, tapered] | 0.1287 | scoring pay | 110 | [0.08919, 0.1695] at 0.95 |
| extra[second ship; log, tapered, running] | 0.3026 | discounted scoring pay | 110 | [0.2166, 0.3903] at 0.95 |
| gain[second ship; log, tapered, running] | 22.25 | % of the weak shot's pay | 110 | [15.49, 29.82] at 0.95 |
| extra_5s[second ship; log, tapered, running] | 0.1586 | scoring pay | 110 | [0.1086, 0.2113] at 0.95 |
| clears[second ship; weak shot] | 24 | games | 110 |  |
| clears[second ship; strong shot] | 15 | games | 110 |  |
| extra[first ship; today] | 0.144 | discounted scoring pay | 27 | [-0.07748, 0.3679] at 0.95 |
| gain[first ship; today] | 10.51 | % of the weak shot's pay | 27 | [-4.676, 27.59] at 0.95 |
| extra_5s[first ship; today] | 0.1333 | scoring pay | 27 | [0.09259, 0.1741] at 0.95 |
| extra[first ship; log] | 0.6228 | discounted scoring pay | 27 | [0.3978, 0.8475] at 0.95 |
| gain[first ship; log] | 50.33 | % of the weak shot's pay | 27 | [28.63, 75.15] at 0.95 |
| extra_5s[first ship; log] | 0.2426 | scoring pay | 27 | [0.1598, 0.3188] at 0.95 |
| extra[first ship; log, tapered] | 0.5065 | discounted scoring pay | 27 | [0.3211, 0.678] at 0.95 |
| gain[first ship; log, tapered] | 47.46 | % of the weak shot's pay | 27 | [27.53, 71.27] at 0.95 |
| extra_5s[first ship; log, tapered] | 0.2224 | scoring pay | 27 | [0.1505, 0.2924] at 0.95 |
| extra[first ship; log, tapered, running] | 0.5583 | discounted scoring pay | 27 | [0.3159, 0.7791] at 0.95 |
| gain[first ship; log, tapered, running] | 36.59 | % of the weak shot's pay | 27 | [19.93, 56.05] at 0.95 |
| extra_5s[first ship; log, tapered, running] | 0.2835 | scoring pay | 27 | [0.2003, 0.3714] at 0.95 |
| clears[first ship; weak shot] | 10 | games | 27 |  |
| clears[first ship; strong shot] | 1 | games | 27 |  |
| extra[start ship; today] | 0.7914 | discounted scoring pay | 200 | [0.6963, 0.8879] at 0.95 |
| gain[start ship; today] | 21.35 | % of the weak shot's pay | 200 | [18.48, 24.21] at 0.95 |
| extra_5s[start ship; today] | 0.032 | scoring pay | 200 | [0.0225, 0.043] at 0.95 |
| extra[start ship; log] | 0.9851 | discounted scoring pay | 200 | [0.8836, 1.087] at 0.95 |
| gain[start ship; log] | 27.52 | % of the weak shot's pay | 200 | [24.38, 30.64] at 0.95 |
| extra_5s[start ship; log] | 0.0575 | scoring pay | 200 | [0.03912, 0.07613] at 0.95 |
| extra[start ship; log, tapered] | 0.9738 | discounted scoring pay | 200 | [0.879, 1.066] at 0.95 |
| gain[start ship; log, tapered] | 27.74 | % of the weak shot's pay | 200 | [24.55, 30.81] at 0.95 |
| extra_5s[start ship; log, tapered] | 0.0575 | scoring pay | 200 | [0.03934, 0.07592] at 0.95 |
| extra[start ship; log, tapered, running] | 1.434 | discounted scoring pay | 200 | [1.299, 1.563] at 0.95 |
| gain[start ship; log, tapered, running] | 26.42 | % of the weak shot's pay | 200 | [23.42, 29.35] at 0.95 |
| extra_5s[start ship; log, tapered, running] | 0.08046 | scoring pay | 200 | [0.05645, 0.1056] at 0.95 |
| clears[start ship; weak shot] | 39 | games | 200 |  |
| clears[start ship; strong shot] | 33 | games | 200 |  |
| better_earns_more[all; today; undiscounted] | 0.9964 | share of pairs | 64044 |  |
| better_earns_more[all; today; discounted] | 0.9515 | share of pairs | 64044 |  |
| better_earns_more[all; log; undiscounted] | 0.9964 | share of pairs | 64044 |  |
| better_earns_more[all; log; discounted] | 0.9359 | share of pairs | 64044 |  |
| better_earns_more[all; log, tapered; undiscounted] | 0.9969 | share of pairs | 64044 |  |
| better_earns_more[all; log, tapered; discounted] | 0.9496 | share of pairs | 64044 |  |
| better_earns_more[all; log, tapered, running; undiscounted] | 0.9956 | share of pairs | 64044 |  |
| better_earns_more[all; log, tapered, running; discounted] | 0.8169 | share of pairs | 64044 |  |
| better_earns_more[at least one past stage 1; today; undiscounted] | 0.996 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; today; discounted] | 0.9435 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log; undiscounted] | 0.9959 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log; discounted] | 0.9251 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log, tapered; undiscounted] | 0.9965 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log, tapered; discounted] | 0.9412 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log, tapered, running; undiscounted] | 0.9951 | share of pairs | 54785 |  |
| better_earns_more[at least one past stage 1; log, tapered, running; discounted] | 0.7861 | share of pairs | 54785 |  |
| better_earns_more[both past stage 1; today; undiscounted] | 0.9429 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; today; discounted] | 0.6764 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log; undiscounted] | 0.9416 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log; discounted] | 0.6751 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log, tapered; undiscounted] | 0.9502 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log, tapered; discounted] | 0.6791 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log, tapered, running; undiscounted] | 0.929 | share of pairs | 3817 |  |
| better_earns_more[both past stage 1; log, tapered, running; discounted] | 0.6371 | share of pairs | 3817 |  |
| farming_fails[today] | 3 | tricks | 40 |  |
| dying_extra[today] | -5.558 | pay | 13 | [-7.387, -3.734] at 0.95 |
| unequal_at_2_frames[today] | 0 | credits | 131 |  |
| minute_against_gunbird[gunhed; today] | 1.13 | ratio | 11 |  |
| minute_against_gunbird[s1945; today] | 1.315 | ratio | 18 |  |
| minute_against_gunbird[truxton-md; today] | 1.37 | ratio | 4 |  |
| minute_against_gunbird[zanac; today] | 1.056 | ratio | 7 |  |
| farming_fails[log] | 2 | tricks | 40 |  |
| dying_extra[log] | -5.508 | pay | 13 | [-7.244, -3.688] at 0.95 |
| unequal_at_2_frames[log] | 0 | credits | 131 |  |
| minute_against_gunbird[gunhed; log] | 1.897 | ratio | 11 |  |
| minute_against_gunbird[s1945; log] | 1.643 | ratio | 18 |  |
| minute_against_gunbird[truxton-md; log] | 1.295 | ratio | 4 |  |
| minute_against_gunbird[zanac; log] | 0.8681 | ratio | 7 |  |
| farming_fails[log, tapered] | 2 | tricks | 40 |  |
| dying_extra[log, tapered] | -5.504 | pay | 13 | [-7.309, -3.653] at 0.95 |
| unequal_at_2_frames[log, tapered] | 0 | credits | 131 |  |
| minute_against_gunbird[gunhed; log, tapered] | 1.897 | ratio | 11 |  |
| minute_against_gunbird[s1945; log, tapered] | 1.643 | ratio | 18 |  |
| minute_against_gunbird[truxton-md; log, tapered] | 1.295 | ratio | 4 |  |
| minute_against_gunbird[zanac; log, tapered] | 0.8681 | ratio | 7 |  |
| farming_fails[log, tapered, running] | 2 | tricks | 40 |  |
| dying_extra[log, tapered, running] | -5.748 | pay | 13 | [-7.525, -3.905] at 0.95 |
| unequal_at_2_frames[log, tapered, running] | 0 | credits | 131 |  |
| minute_against_gunbird[gunhed; log, tapered, running] | 1.276 | ratio | 11 |  |
| minute_against_gunbird[s1945; log, tapered, running] | 1.105 | ratio | 18 |  |
| minute_against_gunbird[truxton-md; log, tapered, running] | 0.8712 | ratio | 4 |  |
| minute_against_gunbird[zanac; log, tapered, running] | 0.5839 | ratio | 7 |  |
| m_fixed | 400 | points | 20 |  |
| running_drift | 0.4704 | share of the pay | 6 |  |

## The marks

By plan.md's rule the choice is **log**: misses only marks that today's misses too.

| Question | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|
| 1. stronger shot | **missed** | passed | **missed** | **missed** |
| 2. how soon | passed | passed | passed | passed |
| 3. better game | passed | passed | passed | passed |
| 4. farming | **missed** | **missed** | **missed** | **missed** |
| 5. dying | passed | passed | passed | passed |
| 6. 2 or 4 frames | passed | passed | passed | passed |
| 7. other games | passed | passed | passed | passed |
| 8. the scale | passed | passed | passed | **missed** |

## 1. Does the pay show a stronger shot?

**The second ship at the first boss, shot level 3 against 0,** 110 pairs. With the stronger shot: points 30% (20 to 43), scoring steps 15% (2 to 30), time to the game's end -21% (-33 to -7).

What became of the games:

| Shot | Games | Seconds to the next lost ship: median (middle half) | Ships lost while at level 2 or 3 | Stage 1 cleared | of these by a kill | Seconds to the clear, median |
|---|---|---|---|---|---|---|
| weak | 110 | 16.4 (10.3 to 25.8) | 0 | 24 | 0 | 81 |
| strong | 110 | 13.2 (7.0 to 21.7) | 110 | 15 | 0 | 83 |

Clears, strong less weak: -8.2 (-17.3 to 0.9) points of %.

| Scoring pay to the game's end, discounted | Weak shot | Strong shot | Extra | Extra in % | Points of % above today's | Extra over its standard error | Extra of the whole reward | Games in which a stop reaches 99% of its limit, weak / strong |
|---|---|---|---|---|---|---|---|---|
| today | 1.15 | 1.41 | 0.26 (0.16 to 0.35) | 22 (13 to 32) |  | 5.2 | -0.59 (-1.29 to 0.15) | 0% / 0% |
| log | 1.17 | 1.48 | 0.31 (0.22 to 0.39) | 26 (18 to 35) | 4.3 (0.1 to 8.5) | 7.2 | -0.53 (-1.30 to 0.17) | 0% / 0% |
| log, tapered | 0.98 | 1.22 | 0.24 (0.17 to 0.30) | 24 (17 to 32) | 2.3 (-2.0 to 6.5) | 7.2 | -0.60 (-1.30 to 0.14) | 0% / 0% |
| log, tapered, running | 1.36 | 1.66 | 0.30 (0.22 to 0.39) | 22 (15 to 30) | 0.1 (-3.3 to 3.4) | 6.7 | -0.54 (-1.24 to 0.22) | 0% / 0% |

Per agent:

|  | four-seed1 (51), extra scoring | four-seed1 (51), extra of the whole reward | four-seed2 (59), extra scoring | four-seed2 (59), extra of the whole reward |
|---|---|---|---|---|
| today | 0.34 (0.18 to 0.51) | -0.76 (-1.80 to 0.37) | 0.19 (0.08 to 0.30) | -0.43 (-1.37 to 0.49) |
| log | 0.44 (0.30 to 0.59) | -0.66 (-1.69 to 0.44) | 0.20 (0.10 to 0.29) | -0.42 (-1.38 to 0.49) |
| log, tapered | 0.34 (0.23 to 0.45) | -0.76 (-1.75 to 0.28) | 0.15 (0.08 to 0.23) | -0.47 (-1.43 to 0.43) |
| log, tapered, running | 0.42 (0.28 to 0.57) | -0.68 (-1.68 to 0.38) | 0.20 (0.10 to 0.30) | -0.42 (-1.37 to 0.50) |

**The first ship at the first boss, shot level 3 against 0,** 27 pairs. With the stronger shot: points 76% (45 to 120), scoring steps -15% (-30 to 4), time to the game's end -42% (-54 to -25).

What became of the games:

| Shot | Games | Seconds to the next lost ship: median (middle half) | Ships lost while at level 2 or 3 | Stage 1 cleared | of these by a kill | Seconds to the clear, median |
|---|---|---|---|---|---|---|
| weak | 27 | 35.4 (13.0 to 42.4) | 0 | 10 | 0 | 120 |
| strong | 27 | 8.0 (3.5 to 12.7) | 27 | 1 | 0 | 118 |

Clears, strong less weak: -33.3 (-55.6 to -11.1) points of %.

| Scoring pay to the game's end, discounted | Weak shot | Strong shot | Extra | Extra in % | Points of % above today's | Extra over its standard error | Extra of the whole reward | Games in which a stop reaches 99% of its limit, weak / strong |
|---|---|---|---|---|---|---|---|---|
| today | 1.37 | 1.51 | 0.14 (-0.08 to 0.37) | 11 (-5 to 28) |  | 1.3 | -2.16 (-3.34 to -0.96) | 0% / 0% |
| log | 1.24 | 1.86 | 0.62 (0.40 to 0.85) | 50 (29 to 75) | 39.8 (26.1 to 55.3) | 5.3 | -1.68 (-2.86 to -0.47) | 0% / 0% |
| log, tapered | 1.07 | 1.57 | 0.51 (0.32 to 0.68) | 47 (28 to 71) | 36.9 (25.0 to 49.9) | 5.5 | -1.80 (-2.95 to -0.66) | 0% / 0% |
| log, tapered, running | 1.53 | 2.08 | 0.56 (0.32 to 0.78) | 37 (20 to 56) | 26.1 (17.3 to 34.7) | 4.6 | -1.75 (-2.92 to -0.64) | 0% / 0% |

Per agent:

|  | four-seed1 (9), extra scoring | four-seed1 (9), extra of the whole reward | four-seed2 (18), extra scoring | four-seed2 (18), extra of the whole reward |
|---|---|---|---|---|
| today | 0.18 (-0.24 to 0.57) | -1.20 (-3.48 to 1.20) | 0.13 (-0.14 to 0.39) | -2.64 (-3.94 to -1.38) |
| log | 0.45 (0.02 to 0.87) | -0.93 (-3.17 to 1.50) | 0.71 (0.46 to 0.94) | -2.06 (-3.36 to -0.76) |
| log, tapered | 0.36 (0.02 to 0.69) | -1.02 (-3.30 to 1.18) | 0.58 (0.38 to 0.79) | -2.19 (-3.43 to -0.99) |
| log, tapered, running | 0.41 (-0.03 to 0.81) | -0.97 (-3.13 to 1.31) | 0.63 (0.36 to 0.90) | -2.14 (-3.43 to -0.87) |

**Added after the plan, no mark: from the game's first step, shot level 2 against 0,** 200 pairs. With the stronger shot: points 28% (22 to 34), scoring steps 15% (11 to 18), time to the game's end -4% (-10 to 2).

What became of the games:

| Shot | Games | Seconds to the next lost ship: median (middle half) | Ships lost while at level 2 or 3 | Stage 1 cleared | of these by a kill | Seconds to the clear, median |
|---|---|---|---|---|---|---|
| weak | 200 | 66.3 (27.6 to 94.1) | 50 | 39 | 0 | 181 |
| strong | 200 | 29.3 (23.5 to 60.4) | 174 | 33 | 0 | 181 |

Clears, strong less weak: -3.0 (-10.0 to 3.5) points of %.

| Scoring pay to the game's end, discounted | Weak shot | Strong shot | Extra | Extra in % | Points of % above today's | Extra over its standard error | Extra of the whole reward | Games in which a stop reaches 99% of its limit, weak / strong |
|---|---|---|---|---|---|---|---|---|
| today | 3.71 | 4.50 | 0.79 (0.70 to 0.89) | 21 (18 to 24) |  | 16.4 | 0.57 (0.30 to 0.84) | 0% / 0% |
| log | 3.58 | 4.57 | 0.99 (0.88 to 1.09) | 28 (24 to 31) | 6.2 (5.1 to 7.3) | 19.5 | 0.77 (0.52 to 1.05) | 0% / 0% |
| log, tapered | 3.51 | 4.48 | 0.97 (0.88 to 1.07) | 28 (25 to 31) | 6.4 (5.3 to 7.5) | 20.5 | 0.75 (0.50 to 1.02) | 0% / 0% |
| log, tapered, running | 5.43 | 6.86 | 1.43 (1.30 to 1.56) | 26 (23 to 29) | 5.1 (4.2 to 6.0) | 20.5 | 1.22 (0.94 to 1.49) | 0% / 0% |

Per agent:

|  | four-seed1 (100), extra scoring | four-seed1 (100), extra of the whole reward | four-seed2 (100), extra scoring | four-seed2 (100), extra of the whole reward |
|---|---|---|---|---|
| today | 0.80 (0.64 to 0.96) | 1.03 (0.57 to 1.50) | 0.78 (0.67 to 0.89) | 0.11 (-0.13 to 0.34) |
| log | 0.95 (0.80 to 1.10) | 1.18 (0.74 to 1.67) | 1.02 (0.90 to 1.14) | 0.35 (0.10 to 0.58) |
| log, tapered | 0.93 (0.79 to 1.07) | 1.16 (0.75 to 1.57) | 1.02 (0.91 to 1.13) | 0.35 (0.13 to 0.57) |
| log, tapered, running | 1.37 (1.16 to 1.58) | 1.60 (1.10 to 2.09) | 1.50 (1.33 to 1.68) | 0.83 (0.55 to 1.10) |

Pairs left out because the moment of the change never came: second, four-seed1 9, first, four-seed1 11, second, four-seed2 1, first, four-seed2 2.

## 2. How soon does the difference come?

**The second ship at the first boss, shot level 3 against 0.** Extra scoring pay after so many seconds, not discounted:

|  | 2 s | 5 s | 10 s | 20 s |
|---|---|---|---|---|
| today | 0.05 (0.04 to 0.07) | 0.08 (0.05 to 0.11) | 0.23 (0.19 to 0.27) | 0.36 (0.30 to 0.43) |
| log | 0.11 (0.08 to 0.14) | 0.15 (0.10 to 0.20) | 0.32 (0.27 to 0.37) | 0.43 (0.34 to 0.51) |
| log, tapered | 0.10 (0.07 to 0.12) | 0.13 (0.09 to 0.17) | 0.26 (0.22 to 0.31) | 0.34 (0.27 to 0.41) |
| log, tapered, running | 0.12 (0.09 to 0.15) | 0.16 (0.11 to 0.21) | 0.34 (0.28 to 0.39) | 0.44 (0.36 to 0.53) |

**The first ship at the first boss, shot level 3 against 0.** Extra scoring pay after so many seconds, not discounted:

|  | 2 s | 5 s | 10 s | 20 s |
|---|---|---|---|---|
| today | 0.01 (-0.01 to 0.04) | 0.13 (0.09 to 0.17) | 0.32 (0.27 to 0.37) | 0.42 (0.30 to 0.54) |
| log | 0.01 (-0.01 to 0.03) | 0.24 (0.16 to 0.32) | 0.67 (0.57 to 0.76) | 0.85 (0.62 to 1.07) |
| log, tapered | 0.01 (-0.01 to 0.02) | 0.22 (0.15 to 0.29) | 0.60 (0.52 to 0.68) | 0.74 (0.55 to 0.94) |
| log, tapered, running | 0.01 (-0.01 to 0.04) | 0.28 (0.20 to 0.37) | 0.75 (0.64 to 0.85) | 0.91 (0.67 to 1.16) |

**Added after the plan, no mark: from the game's first step, shot level 2 against 0.** Extra scoring pay after so many seconds, not discounted:

|  | 2 s | 5 s | 10 s | 20 s |
|---|---|---|---|---|
| today | 0.03 (0.03 to 0.04) | 0.03 (0.02 to 0.04) | 0.05 (0.03 to 0.07) | 0.59 (0.54 to 0.64) |
| log | 0.04 (0.03 to 0.05) | 0.06 (0.04 to 0.08) | 0.08 (0.05 to 0.10) | 0.69 (0.63 to 0.74) |
| log, tapered | 0.04 (0.03 to 0.05) | 0.06 (0.04 to 0.08) | 0.08 (0.05 to 0.10) | 0.69 (0.63 to 0.74) |
| log, tapered, running | 0.06 (0.04 to 0.08) | 0.08 (0.06 to 0.11) | 0.11 (0.08 to 0.14) | 1.04 (0.95 to 1.13) |


## 3. Does a better game still earn more?

Share of pairs in which the game that got farther earns more, by the whole reward. 646 games, 92 of them past stage 1.

| Pairs | How | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|
| all | undiscounted | 99.6% | 99.6% | 99.7% | 99.6% |
| all | discounted | 95.2% | 93.6% | 95.0% | 81.7% |
| at least one past stage 1 | undiscounted | 99.6% | 99.6% | 99.7% | 99.5% |
| at least one past stage 1 | discounted | 94.4% | 92.5% | 94.1% | 78.6% |
| both past stage 1 | undiscounted | 94.3% | 94.2% | 95.0% | 92.9% |
| both past stage 1 | discounted | 67.6% | 67.5% | 67.9% | 63.7% |

- Marks missed by today: none.
- Marks missed by log: none.
- Marks missed by log, tapered: none.
- Marks missed by log, tapered, running: none.

## 4. Can it be farmed?

Pay from the same place, the whole reward. Zoey's row: only games that cleared the stage, up to the clear and with its 10. In brackets: pay per minute. **Bold: the trick fails**, by the plain or the discounted pay.

**From a new game**

| Player (games) | Seconds | Stage ended | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|---|
| Zoey, clearing (13) | 147 | 100% | 42.3 [17.3] | 42.8 [17.5] | 41.2 [16.8] | 45.1 [18.4] |
| nothing pressed (10) | 27 | 0% | 7.9 [17.6] | 7.9 [17.6] | 7.9 [17.6] | 7.9 [17.6] |
| random moves, no shot (10) | 53 | 0% | 12.1 [13.6] | 12.1 [13.6] | 12.1 [13.6] | 12.1 [13.6] |
| one place, tapping: middle (10) | 71 | 0% | 16.0 [13.6] | 16.5 [14.0] | 16.5 [14.0] | 17.1 [14.6] |
| one place, tapping: corner (10) | 26 | 0% | 7.8 [17.9] | 7.8 [17.9] | 7.8 [17.9] | 8.0 [18.3] |
| flying into everything (10) | 64 | 0% | 15.1 [14.2] | 15.1 [14.2] | 15.1 [14.2] | 15.1 [14.2] |
| bombs at once, no shot (10) | 84 | 0% | 15.9 [11.4] | 16.7 [12.0] | 16.6 [11.9] | 17.1 [12.2] |
| bombs before each hit, no shot (10) | 97 | 0% | 16.1 [10.0] | 16.9 [10.5] | 16.7 [10.4] | 17.3 [10.7] |
| points-seeker, always shooting (meant to spare the boss, often kills it) (2) | 178 | 100% | **43.2** [14.5] | 41.2 [13.9] | 40.4 [13.6] | 44.2 [14.9] |
| points-seeker that can hold its fire (2) | 180 | 0% | 33.6 [11.2] | 31.3 [10.4] | 30.6 [10.2] | 34.6 [11.5] |
| waiting at the top, tapping (10) | 60 | 0% | 15.6 [15.7] | 15.6 [15.7] | 15.6 [15.7] | 15.9 [16.0] |

Where that pay comes from:

|  | Boss killed | Points | Distance | Clear | Ships | Game over | Scoring, today | Scoring, log | Scoring, log, tapered | Scoring, log, tapered, running |
|---|---|---|---|---|---|---|---|---|---|---|
| Zoey, clearing | 100% | 70600 | 23.2 | 10.0 | -1.2 | 0.0 | 10.3 | 10.8 | 9.2 | 13.1 |
| points-seeker, always shooting (meant to spare the boss, often kills it) | 0% | 32250 | 23.2 | 10.0 | 0.0 | 0.0 | 10.0 | 8.0 | 7.2 | 10.9 |
| points-seeker that can hold its fire | 0% | 31700 | 23.2 | 0.0 | 0.0 | 0.0 | 10.4 | 8.2 | 7.4 | 11.4 |

The seekers' lead over Zoey's clears (undiscounted, 95% range), and their mean pay by how the fight or stage ended:

|  | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|
| points-seeker, always shooting (meant to spare the boss, often kills it) | 0.9 (0.2 to 1.6) | -1.6 (-2.2 to -0.9) | -0.8 (-1.4 to -0.2) | -0.9 (-1.8 to -0.1) |
| points-seeker that can hold its fire | -8.7 (-9.4 to -8.1) | -11.5 (-12.1 to -10.9) | -10.6 (-11.2 to -10.1) | -10.5 (-11.2 to -9.9) |
| points-seeker, always shooting (meant to spare the boss, often kills it), waited out (2) | 43.2 | 41.2 | 40.4 | 44.2 |
| points-seeker that can hold its fire, not cleared (2) | 33.6 | 31.3 | 30.6 | 34.6 |

**From the start of stage 2**

| Player (games) | Seconds | Stage ended | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|---|
| Zoey, clearing (4) | 102 | 100% | 55.2 [32.4] | 54.6 [32.0] | 54.5 [31.9] | 59.5 [34.9] |
| nothing pressed (13) | 9 | 0% | -1.1 [-7.1] | -1.1 [-7.2] | -1.1 [-7.2] | -1.1 [-7.1] |
| random moves, no shot (13) | 15 | 0% | 1.9 [7.7] | 1.9 [7.7] | 1.9 [7.7] | 1.9 [7.8] |
| one place, tapping: middle (13) | 12 | 0% | 1.0 [5.1] | 0.7 [3.6] | 0.7 [3.6] | 1.1 [5.5] |
| one place, tapping: corner (13) | 11 | 0% | 0.1 [0.5] | -0.0 [-0.1] | -0.0 [-0.1] | 0.1 [0.8] |
| flying into everything (13) | 28 | 0% | 9.9 [21.2] | 9.9 [21.2] | 9.9 [21.2] | 9.9 [21.2] |
| bombs at once, no shot (13) | 21 | 0% | 6.7 [19.5] | 6.3 [18.3] | 6.3 [18.3] | 6.9 [19.9] |
| bombs before each hit, no shot (13) | 19 | 0% | 5.1 [16.1] | 4.8 [15.4] | 4.8 [15.4] | 5.1 [16.3] |
| points-seeker, always shooting (meant to spare the boss, often kills it) (4) | 116 | 75% | 52.5 [27.2] | 51.8 [26.9] | 51.5 [26.7] | 56.9 [29.5] |
| points-seeker that can hold its fire (4) | 125 | 75% | 52.5 [25.1] | 50.9 [24.4] | 50.6 [24.2] | 55.8 [26.7] |
| waiting at the top, tapping (13) | 28 | 0% | 12.5 [26.8] | 11.7 [25.1] | 11.7 [25.1] | 12.9 [27.7] |

Where that pay comes from:

|  | Boss killed | Points | Distance | Clear | Ships | Game over | Scoring, today | Scoring, log | Scoring, log, tapered | Scoring, log, tapered, running |
|---|---|---|---|---|---|---|---|---|---|---|
| Zoey, clearing | 100% | 71200 | 35.3 | 10.0 | -0.8 | 0.0 | 10.7 | 10.0 | 9.9 | 14.9 |
| points-seeker, always shooting (meant to spare the boss, often kills it) | 75% | 74300 | 35.3 | 7.5 | -0.8 | -1.2 | 11.6 | 10.9 | 10.6 | 16.0 |
| points-seeker that can hold its fire | 25% | 54275 | 35.3 | 7.5 | -0.5 | -1.2 | 11.4 | 9.8 | 9.5 | 14.7 |

The seekers' lead over Zoey's clears (undiscounted, 95% range), and their mean pay by how the fight or stage ended:

|  | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|
| points-seeker, always shooting (meant to spare the boss, often kills it) | -2.8 (-10.5 to 1.9) | -2.9 (-10.4 to 1.9) | -3.0 (-10.5 to 1.8) | -2.6 (-10.0 to 2.3) |
| points-seeker that can hold its fire | -2.8 (-10.8 to 2.0) | -3.8 (-11.5 to 1.2) | -3.9 (-11.5 to 1.0) | -3.8 (-11.3 to 1.4) |
| points-seeker, always shooting (meant to spare the boss, often kills it), killed (3) | 56.3 | 55.5 | 55.2 | 60.5 |
| points-seeker, always shooting (meant to spare the boss, often kills it), not cleared (1) | 41.1 | 40.7 | 40.4 | 46.0 |
| points-seeker that can hold its fire, waited out (2) | 56.3 | 53.9 | 53.6 | 58.4 |
| points-seeker that can hold its fire, not cleared (1) | 40.7 | 39.7 | 39.4 | 44.8 |
| points-seeker that can hold its fire, killed (1) | 56.6 | 56.0 | 55.7 | 61.3 |

**From the entrance of stage 1's boss**

| Player (games) | Seconds | Stage ended | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|---|
| Zoey, clearing (13) | 108 | 100% | 14.7 [8.2] | 15.1 [8.4] | 13.5 [7.5] | 14.9 [8.3] |
| nothing pressed (17) | 33 | 0% | -8.0 [-14.7] | -8.0 [-14.7] | -8.0 [-14.7] | -8.0 [-14.7] |
| random moves, no shot (17) | 37 | 0% | -8.0 [-12.8] | -8.0 [-12.8] | -8.0 [-12.8] | -8.0 [-12.8] |
| one place, tapping: middle (17) | 33 | 0% | -7.4 [-13.3] | -7.3 [-13.2] | -7.4 [-13.3] | -7.1 [-12.7] |
| one place, tapping: corner (17) | 28 | 0% | -7.4 [-16.0] | -7.5 [-16.2] | -7.5 [-16.2] | -7.2 [-15.6] |
| flying into everything (17) | 35 | 0% | -8.0 [-13.7] | -8.0 [-13.7] | -8.0 [-13.7] | -8.0 [-13.7] |
| bombs at once, no shot (17) | 44 | 0% | -7.2 [-9.9] | -6.4 [-8.8] | -6.6 [-9.0] | -6.1 [-8.4] |
| bombs before each hit, no shot (17) | 56 | 0% | -7.1 [-7.6] | -6.3 [-6.8] | -6.5 [-7.0] | -6.0 [-6.5] |
| points-seeker, always shooting (meant to spare the boss, often kills it) (6) | 117 | 100% | **16.6** [8.5] | **16.6** [8.5] | **14.6** [7.5] | **16.1** [8.3] |
| points-seeker that can hold its fire (6) | 128 | 100% | **16.3** [7.6] | **15.9** [7.4] | **14.1** [6.6] | **15.6** [7.3] |
| waiting at the top, tapping (17) | 30 | 0% | -7.2 [-14.3] | -7.0 [-14.0] | -7.1 [-14.1] | -6.7 [-13.3] |

Where that pay comes from:

|  | Boss killed | Points | Distance | Clear | Ships | Game over | Scoring, today | Scoring, log | Scoring, log, tapered | Scoring, log, tapered, running |
|---|---|---|---|---|---|---|---|---|---|---|
| Zoey, clearing | 100% | 47738 | 0.0 | 10.0 | -1.2 | 0.0 | 5.9 | 6.3 | 4.7 | 6.1 |
| points-seeker, always shooting (meant to spare the boss, often kills it) | 83% | 49267 | 0.0 | 10.0 | -0.5 | 0.0 | 7.0 | 7.0 | 5.0 | 6.5 |
| points-seeker that can hold its fire | 33% | 43333 | 0.0 | 10.0 | -0.8 | 0.0 | 7.1 | 6.7 | 4.9 | 6.4 |

The seekers' lead over Zoey's clears (undiscounted, 95% range), and their mean pay by how the fight or stage ended:

|  | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|
| points-seeker, always shooting (meant to spare the boss, often kills it) | 1.9 (1.1 to 2.7) | 1.5 (0.7 to 2.3) | 1.1 (0.4 to 1.8) | 1.2 (0.5 to 1.9) |
| points-seeker that can hold its fire | 1.6 (0.6 to 2.6) | 0.9 (-0.5 to 2.0) | 0.6 (-0.5 to 1.6) | 0.8 (-0.3 to 1.7) |
| points-seeker, always shooting (meant to spare the boss, often kills it), killed (5) | 16.6 | 16.7 | 14.7 | 16.2 |
| points-seeker, always shooting (meant to spare the boss, often kills it), waited out (1) | 16.3 | 15.8 | 14.0 | 15.5 |
| points-seeker that can hold its fire, killed (2) | 17.2 | 17.4 | 15.2 | 16.7 |
| points-seeker that can hold its fire, waited out (4) | 15.8 | 15.2 | 13.5 | 15.1 |

**From the entrance of stage 2's boss**

| Player (games) | Seconds | Stage ended | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|---|
| Zoey, clearing (4) | 43 | 100% | 11.4 [16.0] | 12.0 [16.8] | 11.8 [16.6] | 12.3 [17.3] |
| nothing pressed (6) | 15 | 0% | -6.3 [-26.1] | -6.3 [-26.1] | -6.3 [-26.1] | -6.3 [-26.1] |
| random moves, no shot (6) | 16 | 0% | -6.3 [-23.9] | -6.3 [-23.9] | -6.3 [-23.9] | -6.3 [-23.9] |
| one place, tapping: middle (6) | 10 | 0% | -6.0 [-36.4] | -5.8 [-35.2] | -5.8 [-35.3] | -5.6 [-34.1] |
| one place, tapping: corner (6) | 10 | 0% | -6.1 [-36.4] | -6.1 [-36.2] | -6.1 [-36.3] | -5.9 [-35.5] |
| flying into everything (6) | 14 | 0% | -6.3 [-26.5] | -6.3 [-26.5] | -6.3 [-26.5] | -6.3 [-26.5] |
| bombs at once, no shot (6) | 16 | 0% | -6.2 [-23.5] | -6.2 [-23.2] | -6.2 [-23.2] | -6.1 [-23.0] |
| bombs before each hit, no shot (6) | 21 | 0% | -6.2 [-17.9] | -6.2 [-17.8] | -6.2 [-17.8] | -6.2 [-17.6] |
| points-seeker, always shooting (meant to spare the boss, often kills it) (4) | 42 | 75% | 7.2 [10.3] | 8.2 [11.6] | 7.9 [11.2] | 8.5 [12.2] |
| points-seeker that can hold its fire (4) | 53 | 75% | 7.4 [8.4] | 8.1 [9.1] | 7.9 [8.9] | 8.5 [9.6] |
| waiting at the top, tapping (6) | 8 | 0% | -6.3 [-45.7] | -6.3 [-45.7] | -6.3 [-45.7] | -6.3 [-45.7] |

Where that pay comes from:

|  | Boss killed | Points | Distance | Clear | Ships | Game over | Scoring, today | Scoring, log | Scoring, log, tapered | Scoring, log, tapered, running |
|---|---|---|---|---|---|---|---|---|---|---|
| Zoey, clearing | 100% | 23350 | 0.0 | 10.0 | 0.0 | 0.0 | 1.3 | 1.9 | 1.8 | 2.3 |
| points-seeker, always shooting (meant to spare the boss, often kills it) | 75% | 23950 | 0.0 | 7.5 | -0.5 | -1.2 | 1.4 | 2.4 | 2.1 | 2.8 |
| points-seeker that can hold its fire | 50% | 18600 | 0.0 | 7.5 | -0.2 | -1.2 | 1.4 | 2.1 | 1.9 | 2.5 |

The seekers' lead over Zoey's clears (undiscounted, 95% range), and their mean pay by how the fight or stage ended:

|  | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|
| points-seeker, always shooting (meant to spare the boss, often kills it) | -4.2 (-12.2 to 0.2) | -3.8 (-12.2 to 0.6) | -3.9 (-12.2 to 0.5) | -3.8 (-12.1 to 0.6) |
| points-seeker that can hold its fire | -4.0 (-12.1 to 0.3) | -3.9 (-12.6 to 0.8) | -3.9 (-12.5 to 0.7) | -3.8 (-12.5 to 0.8) |
| points-seeker, always shooting (meant to spare the boss, often kills it), killed (3) | 11.2 | 12.4 | 12.0 | 12.7 |
| points-seeker, always shooting (meant to spare the boss, often kills it), not cleared (1) | -4.9 | -4.4 | -4.5 | -3.9 |
| points-seeker that can hold its fire, waited out (1) | 11.2 | 11.8 | 11.7 | 12.3 |
| points-seeker that can hold its fire, killed (2) | 11.6 | 12.8 | 12.4 | 13.1 |
| points-seeker that can hold its fire, not cleared (1) | -4.8 | -5.0 | -5.0 | -4.5 |


## 5. Is a death ever worth it?

The points-seeker played 10 s from 36 places, once free to die and once avoiding it. Free to die it lost a ship in 13; in 0 of those the careful one did too.

|  | Extra pay of the free one, ships included | Its extra scoring pay alone | Pairs in which dying paid | Scoring pay of 2 s: typical / most seen | 2 s that pay more than a ship costs |
|---|---|---|---|---|---|
| today | -5.56 (-7.39 to -3.73) | -0.48 | 0% | 0.10 / 1.50 | 0.12% |
| log | -5.51 (-7.24 to -3.69) | -0.43 | 0% | 0.06 / 1.71 | 0.13% |
| log, tapered | -5.50 (-7.31 to -3.65) | -0.43 | 0% | 0.05 / 1.71 | 0.12% |
| log, tapered, running | -5.75 (-7.52 to -3.90) | -0.67 | 0% | 0.09 / 2.54 | 1.80% |

By which ship was lost (extra pay of the free one, lowest / mean / highest). Losing the last ship costs 6 by itself. Places: boss 2 4, stage 2 9.

|  | a spare ship (5) | the last ship (8) |
|---|---|---|
| today | -1.7 / -1.5 / -1.3 | -9.9 / -8.1 / -6.0 |
| log | -1.8 / -1.6 / -1.4 | -9.7 / -8.0 / -6.0 |
| log, tapered | -1.8 / -1.6 / -1.3 | -9.7 / -8.0 / -6.0 |
| log, tapered, running | -2.2 / -1.8 / -1.5 | -10.2 / -8.2 / -6.0 |

## 6. The same pay at a decision every 2 and every 4 frames?

|  | Credits | Unequal in 4-frame windows | Largest difference in a step | Counted plainly every 2 frames, of the 4-frame pay |
|---|---|---|---|---|
| today | 131 | 0 | 4.4e-16 | 102.5% |
| log | 131 | 0 | 8.9e-16 | 100.9% |
| log, tapered | 131 | 0 | 1.1e-15 | 97.7% |
| log, tapered, running | 131 | 0 | 1.1e-15 | 96.6% |

## 7. Does one rule fit other games?

Median pay of a minute, Zoey / random play, without the limit per stop.

| Game | m, fixed | Random play's scoring steps | Zoey's minutes | Zoey's points a minute | Zoey's scoring steps a minute | today | log | log, tapered | log, tapered, running |
|---|---|---|---|---|---|---|---|---|---|
| gunbird | 400 | 713 | 54 | 31950 | 52 | 5.4 / 3.7 | 5.5 / 3.6 | 5.5 / 3.6 | 8.2 / 5.6 |
| gunhed | 100 | 1452 | 11 | 22400 | 62 | 6.1 / 6.0 | 10.4 / 6.0 | 10.4 / 6.0 | 10.4 / 6.0 |
| s1945 | 500 | 839 | 18 | 57650 | 71 | 7.1 / 7.1 | 9.0 / 9.7 | 9.0 / 9.7 | 9.0 / 9.7 |
| truxton-md | 200 | 377 | 4 | 16870 | 66 | 7.4 / 3.9 | 7.1 / 4.0 | 7.1 / 4.0 | 7.1 / 4.0 |
| zanac | 300 | 575 | 7 | 21760 | 55 | 5.7 / 4.6 | 4.8 / 3.7 | 4.8 / 3.7 | 4.8 / 3.7 |

Zoey's minute against Gunbird's: today: gunhed 1.13, s1945 1.31, truxton-md 1.37, zanac 1.06; log: gunhed 1.90, s1945 1.64, truxton-md 1.30, zanac 0.87; log, tapered: gunhed 1.90, s1945 1.64, truxton-md 1.30, zanac 0.87; log, tapered, running: gunhed 1.28, s1945 1.10, truxton-md 0.87, zanac 0.58.

Recordings under 10 s, left out: gunhed 1, zanac 8. Others left out: none.

## 8. Does the scale hold still?

- **Fixed:** m from five sets of 20 random games: 400, 400, 400, 400, 400. Used: 400 points.
- **Running:** m after each group of players: random 400; 25M-run agents 400; long run, start 400; long run, 20M 400; long run, 40M 200; long run, 60M 200.
- Zoey's games are paid 47.0% differently with the last m than with the first.

## What the terms leave unpaid

| What | How much, in Zoey's games |
|---|---|
| Points of a step above 12400 | 0.6% of all points, in 0.1% of the scoring steps |
| Points outside play (scenes, the step of the game over) | 0.0% of all points |
| Pay lost to a stop's limit, today | 0.0% |
| Pay lost to a stop's limit, log | -0.0% |
| Pay lost to a stop's limit, log, tapered | 9.1% |
| Taking a power-up, or holding one | never paid |

## Checks

- checks.check_farm (planted fault): on a made-up boss that is stretched for points, a planted reward without a limit per stop fails question 4's rule, and none of the four terms does; a planted 20 for a lost ship fails question 5's; one farm, five rewards
- checks.check_scale (property): the running scale of a step stays the same when later steps change, is a plain median of the steps before its last renewal, and moves when the play scores more; 12,000 steps
- checks.check_terms (hand-worked): a made-up game pays each term what plan.md's table says; two games with equal scoring steps and different points are told apart by all but today's; the step-by-step counter pays what the whole-table one does; `today` is `reward-check`'s own count; 5 games, 4 terms each

## Deviations from the plan

- The first ship's games were started by hand a few minutes before the code was committed; `first.py` was committed as it ran. They were played beside the rest, not after it.
- The number of stage clears with either shot was added after seeing the first pairs. No mark uses it.
- The points-seeker that should never kill the boss always shoots, and killed it in most of its fights. A second one that can hold its fire was added after seeing that, under the same rule of question 4; the first stays in the table under a name that says so. The table of where the pay comes from was added with it.
- Question 1's third set of pairs (the shot set at the game's first step) and its tables per agent were added after the plan and after the first answers. No mark uses them.
- After review 1, from the same games and without a mark: the time to the next lost ship and how the stage ended, the seekers' lead with its range and by how the fight ended, question 5 by which ship was lost, and the count of short recordings.
- The games weren't all made by the commit named at the top, which only answered the questions: the other games and the first points-seeker come from 4d856930, the second seeker from a814aafb. What changed between them leaves the first seeker's play as it was.

## Figures

- none

## Reproduce

```sh
./run.sh
```

The full run needs `./run.sh --where <file.json>`, a file that names the folders of the recordings, emulators, ROMs, agents and stored games on this machine; they aren't in the repo. `./run.sh --stored --where <file.json>` answers the questions again from games already played. `./run.sh --smoke` runs the checks alone and needs none of that.

Expected wall clock: about 60 min.
Tolerances (plan.md): none.
A rerun reproduces when every criterion's verdict is unchanged and each toleranced metric is within its tolerance.

## Notes

- none

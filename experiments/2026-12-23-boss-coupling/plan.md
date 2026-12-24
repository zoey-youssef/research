---
id: 2026-12-23-boss-coupling
title: boss-coupling - whether practice over the whole fight, a bomb that nothing pays for pressing, or both together get agents to the last form of Gunbird's first boss
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 320
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-23
---

# boss-coupling - whether practice over the whole fight, a bomb that nothing pays for pressing, or both together get agents to the last form of Gunbird's first boss

From the boss's entrance our agents die about 15 s before its last form appears. Two causes are suspected: practice hardly touches the middle of the fight, and the agents press the bomb on half of all steps, so they never keep one. The two may depend on each other, so each change is tried alone and both together.

| | Bomb as it was | Bomb changed |
|---|---|---|
| **Practice moves back from the end** | `neither`: the stored `later+pull` runs of `2026-12-22-boss-practice` | **`bomb`** |
| **Practice over the whole fight** | **`whole`** | **`both`** |

Three new arms, one run from each of two starting agents: six runs of 2M steps, about 2 h on TheaterPC. The user approved the three arms in chat on 2026-12-23, and that outlasting keeps its bonus here. The rules in this file were read by the supervising session, not by the user. The pay for outlasting the boss stays in these tests only, so that nothing else changes.

## Hypothesis

- **`whole` reaches the last form more often.** Practice so far ended 41 s before the clear on average, and the agents die earlier than that.
- **`bomb` alone may lose time first.** At 5% presses, untrained for it, the agents reached the last form in 32 of 300 games instead of 58. They must learn when a bomb helps.
- **The two may help each other.** A saved bomb is worth most in the middle of the fight, and there only `whole` and `both` practise much. That is a guess.

No paper's claim is under test.

## Premises

- P1: Starting anywhere in a demonstration did not solve the tasks of one study within the steps tried [[tao2024reverse#C3]], and without a gradual move back it gave no benefit in another [[salimans2018learning#C5]] (prior: with the hold and an agent that can already play it may differ; `whole` asks that)
- P2: How fast the pull toward a teacher fades matters [[schmitt2018kickstarting#C7]], and a constant one levels off near the teacher [[schmitt2018kickstarting#C5]] (prior: so its schedule stays the stored runs')
- P3: An entropy bonus is meant to keep a policy from settling too early [[mnih2016asynchronous#C8]] (prior: for a button that is rarely useful it may keep the presses near a coin flip, where the bonus is largest. No run has shown that it is the cause)
- P4: Two groups of 5 seeds of one setting can differ significantly [[henderson2018matters#C6]] (prior: so one run per agent finds large effects only, and every "works" needs both agents)
- P5: From 70 to 100 s before the clear the two starting agents reached the last form in 58 of 300 games (prior: measured, by picture match, which finds the form in 135 of 150 kills)
- P6: The starting agents press the bomb on about half of their steps and drop a usable one after a median of 2 steps; after a bomb the button does nothing for 25 to 37 steps, usually 32, and after a lost ship for about 20 (prior: measured)

## Success criteria

No claim is tested, so there are no verdict lines. These rules are fixed now, and `results.md` records what they give.

### Does an arm work?

The same rule for all three arms. **Both** agents must meet **both** bars at 2M steps:

| Bar | Games | `C-seed1` | `LR-seed1` |
|---|---|---|---|
| **Reach:** share of games that reach the last form | 300 from 70 to 100 s before the clear, the same for every agent | At least 6 points above its starting agent and above its stored `neither` run | Same |
| **Late kills** | The 1,052 fixed games of `boss-practice` | At least 236 (the stored run has 271) | At least 253 (the stored run has 265) |

- One agent only: "not settled", which counts as not shown.
- A game reached the last form if the picture match finds it on at least 2 of the steps looked at (every 5th in the fight), or if the boss was killed.
- The starting agents and the stored runs play the 300 games before anything trains. Half of these games are new for the starting agents, all of them for the stored runs.

### The bomb arms' own bars

Read from the same 300 games, for `bomb` and `both`:

| What | Bar | If it isn't met |
|---|---|---|
| Share of steps with the bomb pressed | At least 1% | The agent stopped using it. The arm fails, whatever else it reaches |
| | Under 25% | The presses climbed back without a bonus, so the bonus wasn't their only cause |
| How long a usable bomb is kept, median | At least 25 steps (1.7 s) | If the arm works all the same, it isn't by keeping bombs |

The last bar explains an arm and doesn't decide whether it works.

- **"Usable" begins** 32 steps after the last bomb and 20 after a lost ship. A bomb dropped sooner than that counts as kept for 0 steps. One that is still there when the ship or the fight ends counts as kept at least that long (Kaplan-Meier median).
- **Why 25:** by this measure the starting agents keep a bomb for 2 steps today. Merely lowered to 5% presses they keep it for 15 and 18, and resampling their 150 games each gives 21 at most (99.9%). So the start at 5% alone doesn't meet the bar.
- **Rarer presses also keep a bomb longer,** without any choice of moment: at 2% about 34 steps. So the results show beside each median what random presses at the agent's own rate would give.

### Are the two changes coupled?

For each agent: (reach of `both` - reach of `whole`) - (reach of `bomb` - reach of `neither`).

- **They help each other** if this is above 0 for both agents and at least 10 points on average, and for both agents `both` reaches more than each of the other three.
- **The losses don't add up** if the numbers are the same but `both` isn't the best of the four. That happens when one change does harm and the other hides it.
- **They get in each other's way** if it is below 0 for both and at most -10 on average. That includes two gains that overlap.
- **It can't be said** if a run was stopped at 1M steps, since its reach is from another moment than the others'.
- Otherwise **no coupling was seen**, which doesn't say that there is none.

The number is reported in every case. It doesn't decide which arm to keep: the reach over both agents does.

| What works | What it means | Next |
|---|---|---|
| `whole` only | Practice was in the wrong place. The bomb change costs more than it gives | Keep `whole` |
| `bomb` only | The constant pressing was the obstacle, and the whole fight spreads practice too thin | Keep `bomb` |
| `both` only | Neither change is enough alone | Keep `both`, second seed first |
| `whole` and `both` | Practice was the obstacle. The bomb matters only if `both` is higher | Keep the one with the higher reach |
| `bomb` and `both` | The same with the bomb | Keep the one with the higher reach |
| `whole` and `bomb`, not `both` | They get in each other's way | Second seed before believing it |
| All three | Either is enough | Keep the one with the higher reach |
| None | Not shown at 2M steps | The runs may train on once to 4M. If they still miss, we work on a teacher from recorded wins |

Keeping an arm means it is the base of the next test, not that the boss is beaten.

### What the rules can see

Simulated (`analysis/power.py`, 200,000 tries). Luck between training runs isn't known; 4 points is a guess.

| True gain in reach | Arm works, luck in the games only | With 4 points of luck in training |
|---|---|---|
| None | 0% | 0.6% |
| 5 points | 6% | 9% |
| 10 points | 66% | 43% |
| 15 points | 98% | 80% |

| True gain of `whole`, `bomb`, `both` | Coupling | Called, luck in the games only | With 4 points of luck in training |
|---|---|---|---|
| None | 0 | under 1% | help 1%, losses 5%, in the way 6% |
| 10, 10, 20 | 0 | under 1% | help 7%, in the way 7% |
| 0, 0, 10 | 10 | help 51% | help 40%, losses 8% |
| 0, 0, 15 | 15 | help 93% | help 73%, losses 3% |
| 0, 0, 20 | 20 | help 99.8% | help 92% |
| 15, 15, 15 | -15 | in the way 91% | in the way 75% |
| -10, -12, -12 | 10 | losses 51% | losses 49% |
| 12, -12, 10 | 10 | losses 43%, **help 8%** | losses 36%, **help 12%** |

- **So only a coupling of about 15 points or more would be seen reliably,** and a call can be luck in about 1 of 8 tries. Any call needs a second seed before we rely on it.
- In the last row `both` is truly 2 points below `whole`, and the rule still says "help" in about 1 of 10 tries.
- The reach table leaves out the late kills. They make "works" harder: the stored `LR-seed1` run is only 12 kills above its bar.

### Early check

`C-seed1` always goes the distance in every arm. Each `LR-seed1` run is looked at once, at 1M steps, and stops there if one of these holds:

- `whole`, `both`: fewer than 20% of its practice games begun 10 to 40 s before the clear, and ended between 0.75M and 1M steps, were kills. The starting agents killed in 48% from there. About 80 such games are expected. With fewer than 30 of them this look says nothing, and the run goes on.
- `bomb`, `both`: the bomb was pressed on under 1% of steps between 0.9M and 1M.

A stopped run counts as failed. It is still graded, and the results say so.

### Tolerances

The reproduction plays the 1,200 games of the four stored agents again, which is exact on one machine. The training isn't reproduced: that would be a new sample.

- tolerance reach[start-C-seed1]: 0
- tolerance reach[start-LR-seed1]: 0
- tolerance reach[neither-C-seed1]: 0
- tolerance reach[neither-LR-seed1]: 0

## Method

**Unchanged from the stored runs:** the two starting agents, 16 environments (half of them practice), 2,000,896 steps of a 10,000,384-step schedule, learning rate, discount, the reward, 0.5M steps in which only the critic's last layer trains, and the hold (0.5 until 0.5M steps, gone at 1.5M, on every step of stage 1). The code is a copy of `boss-practice`'s, and each change is one setting in it.

**`whole`:** a practice game starts at an even draw over a win's start points, from 10 s before the clear to 10 s before the boss enters. This holds from the first step. Wins are drawn equally often. In the stored runs practice begins at the end of the fight and moves back with kills.

**`bomb`:** the 36 actions the agent may take include 18 with the bomb. Their probabilities split exactly into "bomb or not" and "which move and shot, given that". Three things change, all of them to take away what pushes the bomb:

1. **Start at 5%.** The 18 actions' scores are lowered by one constant, 3.1426 for `C-seed1` and 3.5763 for `LR-seed1`, measured beforehand. The choice of move and shot stays as it was.
2. **No bonus for the bomb.** The bonus of 0.01 is paid on the entropy of move and shot only, weighted by today's share of each bomb choice, which gets no gradient. So the bonus pushes the bomb in no direction.
3. **No hold on the bomb.** The pull covers move and shot given the bomb choice. The starting agent presses on half of the steps and would pull the presses back up.

One arm can't say which of the three did it.

**Order:** two runs at a time: `whole` and `bomb`, then `both` with `C-seed1`, then the three `LR-seed1` runs.

**Labels:** every practice and test place carries the game's name, for tests with several games later.

**Checks that can fail,** in `src/checks/`: the two entropies and the two parts of the pull add up to the whole; moving all bomb scores together changes neither bonus nor pull; the constant gives 5% on stored states; with both changes off, the program gives the stored code's weights bit for bit; `whole` draws evenly and never moves. Before the training, the 300 games must give the stored count for the starting agents' 150 old ones, 58 of 300 together.

**On TheaterPC first:** the device checks and a shake-down of two short runs, one of them killed and resumed, with the time log on.

**What is logged:** the always-on time log, and per iteration the share of bomb presses. `bomb` and `both` also log the entropy of "bomb or not", and its distance from the starting agent's while the pull is on. `whole` trains with the stored runs' loss and logs neither.

**Also reported:** 40 full games per run, kills and outlasted games in practice, and the reach by 10 s parts.

**What it can't show:** full games, where agents arrive with fewer ships and bombs than the recorded player; other characters than Marion, whose bombs behave differently; and which of the bomb change's three parts matters.

## Budget

**320 minutes: 290 for the run and 30 for the reproduction. No downloads, nothing rented.** TheaterPC is busy for about 2.5 h.

| Item | Minutes | Basis |
|---|---|---|
| Smokes and trials on the Mac while building | 45 | Guess |
| 1,200 games of the four stored agents, on the Mac | 30 | 1,600 similar games took 36 min with the picture match |
| TheaterPC: smoke and shake-down | 20 | Measured: 9 and 11 min |
| TheaterPC: three times two runs of 2M steps | 117 | Measured: 39 min per two runs |
| TheaterPC: margin | 13 | |
| 8,112 games of the six new agents, on the Mac | 65 | 5,260 shorter ones took 35 min |
| **The run's share** | **290** | |
| **Reproduction:** the 1,200 games again in a fresh clone, on the Mac | **30** | As above |

GPU: TheaterPC's RTX 3080 for the shake-down and the training.

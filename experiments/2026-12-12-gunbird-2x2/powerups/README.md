# Why the agent leaves power-ups at the boss

ZOE-188. The agent is `lstm-kick` seed 3 at 25M steps (and at 10M, where said), in Gunbird's stage 1. Nothing was trained.
The decision stands that power-ups get **no reward** of their own; nothing here proposes one.

Differences are given as "+1.77 ± 0.19", with one standard error. "Discounted" means at the run's gamma, 0.995. A P is a
power-up; the shot has levels 0 to 3, and a new ship starts at 0.

## In short

**Known** (measured for this one agent, 100 paired games each):

- A new ship with more power at the boss scores more: little for the first level, most for the second.
- More power doesn't measurably make that ship last longer. The game's first ship even lasts 41 ± 12 steps less at level 2 than at 0.
- The agent doesn't steer for Ps at the boss. Flying straight to one, with the agent's own bombing, gets the ship hit within 5 s in
  38% of games against 6%, and the reward comes out even.
- The critic reacts to power slowly and too little: almost nothing in the first 3 s, about a third of the true gain after 5 to 7 s.

**Likely:**

- A P fetched in the new ship's 2 s of protection, with the bombs held back until they end, is worth it: +2,156 ± 657 points. In the
  training's reward it is +0.46 ± 0.25, so not shown.
- The run's training signal is too short to teach this. Lambda 0.95 passes on 0.7% of a reward 5 s later, and a rollout of 128
  steps (8.6 s) passes on nothing from 10 s later, whatever lambda is. That is a calculation with this run's critic.

**A guess, until trained:** that a higher lambda with longer rollouts makes the agent fetch Ps. For a single P, even the longest
reach calculated here (0.999, 0.99, 512 steps) gives no clear signal: +0.25 ± 0.17.

## Does power help at the boss?

Paired tests: the same game up to one moment, then the level is changed in RAM and the same agent plays on. 100 pairs each.
The control goes through the same savestate, unchanged.

**The second ship, as it gets control at the boss** (it starts at level 0):

| | Level 1 against 0 | 2 against 1 | 3 against 2 | 3 against 0 |
|---|---|---|---|---|
| Points the ship makes (8,814 at level 0) | +1,022 ± 418 | +2,872 ± 488 | +888 ± 537 | +4,782 ± 479 |
| Steps it lasts (172 at level 0) | −2 ± 12 | +26 ± 15 | −2 ± 19 | +22 ± 15 |
| Reward to the game's end, discounted (6.79 at level 0) | +0.30 ± 0.18 | +1.46 ± 0.21 | +0.55 ± 0.21 | +2.31 ± 0.18 |

A step is 0.0675 s. At 10M, level 3 against 0 gives nearly the same: +5,955 ± 542 points, +13 ± 10 steps, +2.22 ± 0.26;
there, 34 of the 98 ships tested are the game's last (3 of 100 at 25M), and `summary.json` splits them.

**The first ship, 280 steps after the boss appears:** level 2 against 0 gives +3,808 ± 498 points and +0.82 ± 0.17
discounted reward, but the ship lasts **41 ± 12 steps less**. A likely reason is that a strong ship gets the boss to its harder
phase sooner; that isn't tested.

No game in any arm cleared the stage, so nothing here says whether power helps to beat the boss.

## Is a P worth its risk?

The second ship again, 100 pairs. "Steered" means it flies straight to the nearest P, without dodging, while the agent keeps
the buttons. All 100 steered ships got one, after a median 1.4 s.

| | Steered | Bomb held back while protected | Both | Both, against the bomb held back |
|---|---|---|---|---|
| Hit within 5 s (6% in the control) | +32 ± 5 points of % | +4 ± 4 | +5 ± 4 | +1 ± 4 |
| Steps the ship lasts | −40 ± 13 | +44 ± 17 | +36 ± 15 | −8 ± 18 |
| Points the ship makes | +276 ± 616 | +948 ± 626 | +3,104 ± 558 | +2,156 ± 657 |
| Reward, discounted | +0.07 ± 0.23 | −0.24 ± 0.24 | +0.22 ± 0.23 | +0.46 ± 0.25 |

- **As the agent plays, fetching costs about what it brings:** the ship dies sooner and the reward comes out even. At 10M too
  (+0.08 ± 0.29). So leaving the P there isn't a plain mistake, given its habit of bombing at once.
- **With the bomb held back, the P costs no measurable extra risk and brings points.** In the training's reward the gain is under
  two standard errors, so it is likely but not shown.
- **Marion's bomb ends her protection.** A new ship can't be hit for 2 s, but a bomb from Marion, the agent's character, sets the
  count to 0. The other characters' bombs don't. The agent bombed in that time in all 195 cases at 25M (184 of 184 at 10M),
  after a median 3 steps. Zoey, playing Marion, did in 47% of 38.
- **The protection alone isn't enough for this agent** (two arms added after the first review). With no bomb at all for 5 s, the
  ship keeps its full 2 s and is then hit within 5 s in 69% of games (81% when steered to the P). With bombs allowed from the end
  of the 2 s, 10% and 11%. Nearly every ship starts with two bombs, and the agent drops the second about 2.4 s after control
  (2.3 s after the first), so these arms hold back both.
- **Not tested:** whether a saved bomb would do as well without the protection, since no arm has that. And the agent never trained
  with a bomb button that does nothing, so the 69% says how much it leans on its bombs, not what any new ship needs.
- The bomb pays at once: holding it back costs 1.01 ± 0.09 reward in the first 2 s.
- **Chosen along the way:** steering and holding the bomb weren't planned. The "both" arm was redefined after a trial of 6 games
  showed the early bomb, and those games are among the 100.
- The steering is crude, so these are numbers for a straight dash, not for the best way to fetch a P.

## When does the gain come?

Extra reward, not discounted, after:

| | 2 s | 5 s | 10 s | 20 s | the end |
|---|---|---|---|---|---|
| Level 2 against 0 | +0.19 | +0.56 | +1.67 | +3.41 | +3.43 |
| Level 3 against 0 | +0.37 | +1.03 | +2.41 | +4.24 | +3.55 |
| P fetched while protected, against the bomb held back | −0.54 | +0.52 | +0.28 | +1.18 | −0.15 |

The errors grow from about 0.07 at 2 s to 0.4 at 20 s and 0.7 to 0.9 at the end.

After 10 s comes 25%, 51% and 32% of the gain at levels 1, 2 and 3 (32%, 37% and 28% once discounted); level 1's is too noisy to
split.

PPO's advantage estimate stops at the rollout's end and takes the critic's value there. The share of a reward it hands back to the
step that caused it, averaged over the step's place in the rollout:

| Gamma, lambda | 128 steps (the run's), 5 s later | 10 s | 512 steps, 5 s | 10 s | 20 s |
|---|---|---|---|---|---|
| **0.995, 0.95 (the run)** | 0.7% | 0 | 1.3% | 0.02% | 0 |
| 0.999, 0.95 | 0.9% | 0 | 1.8% | 0.03% | 0 |
| 0.995, 0.99 | 14% | 0 | 28% | 7.7% | 0.5% |
| 0.999, 0.99 | 19% | 0 | 38% | 14% | 1.6% |

The critic has to carry the rest, and does so slowly and too little. Second ship, pairs in which both ships still play, the
critic's change and the true one (discounted reward to come):

| Steps after the change | Level 2 against 0 | true | pairs | Level 3 against 0 | true | pairs |
|---|---|---|---|---|---|---|
| 1 to 15 | +0.04 ± 0.02 | +1.68 | 100 | −0.02 ± 0.03 | +2.15 | 100 |
| 16 to 45 | +0.11 ± 0.05 | +1.96 | 90 | +0.02 ± 0.05 | +2.16 | 91 |
| 46 to 75 | +0.28 ± 0.06 | +1.72 | 86 | +0.32 ± 0.07 | +2.08 | 84 |
| 76 to 105 | +0.50 ± 0.08 | +1.59 | 56 | +0.73 ± 0.10 | +2.29 | 55 |
| 106 to 150 | +0.64 ± 0.11 | +1.79 | 30 | +0.56 ± 0.09 | +2.30 | 31 |

It may be reading the boss's damage, not the shot. For the first ship (level 2 against 0) it moves +0.05 ± 0.03, −0.12 ± 0.07 and
+0.48 ± 0.09 in the first three windows, but only 100, 41 and 18 pairs are left there.

PPO's target at the change, averaged over the rollout, with this run's critic (another run would train its own):

| Gamma, lambda, rollout | Level 3 against 0 | P fetched, bomb held back in both |
|---|---|---|
| **0.995, 0.95, 128 (the run)** | +0.34 ± 0.03 | −0.10 ± 0.03 |
| 0.999, 0.95, 128 | +0.36 ± 0.03 | −0.10 ± 0.03 |
| 0.995, 0.99, 128 | +0.80 ± 0.06 | +0.01 ± 0.09 |
| 0.995, 0.99, 512 | +1.18 ± 0.08 | +0.15 ± 0.12 |
| 0.999, 0.99, 512 | +1.56 ± 0.12 | +0.25 ± 0.17 |
| True, at gamma 0.995 | +2.31 ± 0.18 | +0.46 ± 0.25 |

## What the agent does with Ps

100 games at each snapshot; 30 games or parts of games of Zoey's.

| Ps picked up | 10M | 25M | Zoey |
|---|---|---|---|
| Before the boss | 280 of 294 | 293 of 295 | 38 of 40 |
| From a ship lost before the boss | 39 of 46 | 4 of 4 | 1 of 3 |
| From a ship lost at the boss | 30 of 167 | 20 of 203 | 15 of 18 |
| Second ship at the boss that takes one | 14% of 64 | 3% of 97 | 9 of 10 |
| Third ship | 19% of 98 | 16% of 100 | 3 of 4 |

Many of those at the boss were still on screen when the game ended: 117 at 10M, 122 at 25M and 2 of Zoey's. At 25M the
ship came no nearer than 44, 66 and 84 pixels (quartiles) to the ones it didn't take, though they were within reach for a median
17.9 s.

**At the boss it doesn't steer for them.** With the P on screen, the ship's path touches it in 16% of cases; with the P
taken away, the path crosses the same places in 17% (25M; at 10M 19% and 19%).

**Power:** 85 of 100 ships are at level 3 as the boss appears at 25M (51 at 10M). Later ships start at 0 and mostly stay
there: no second ship got past level 1, and 94 of 97 never left 0. Of all the steps at the boss, 49% are at level 0.

**From 10M to 25M,** the third ship lasts longer (156 ± 9 to 214 ± 11 steps, from control to its own hit), but not through power:
it takes no more Ps than before. The second's change isn't shown (164 ± 8 to 180 ± 11).

## The possible causes

| Cause | What the numbers say |
|---|---|
| a. The payoff comes seconds later | **Likely.** A quarter to a half of the gain comes after 10 s, by level; the run's rollout can't reach that, and the critic fills the gap slowly and too little. That longer reach fixes it is a guess. |
| b. +1 whatever the score hides the gain | **Depends on the ship.** Over the second ship's own life, level 3 against 0 gives 54% more points and 60% more scoring steps, so nothing is hidden. For the first ship, level 2 against 0 gives 97% more points but 4% fewer scoring steps: hidden. |
| c. Being weak at the boss is rare | **No, the reverse.** Half the steps at the boss are at level 0. What is rare is a later ship with power, so the agent hardly meets the better case. (Measured in evaluation games, not in training.) |
| d. Picks up only what is in its way | **True at the boss.** Not tested before the boss, where it takes nearly all. |
| e. Hard to see in the small gray picture | **Unlikely as the main cause,** since it takes 99% before the boss, though being in its way could explain some of that. Not tested with the boss on screen. |

Two causes the issue doesn't list:

- **f. Fetching is risky the way it plays.** It bombs at once, so no bomb goes off when the dash ends. Measured for Marion only.
- **g. The first level pays little.** A single P takes a new ship to level 1, which adds +0.30 ± 0.18. The big step needs a second P.

## What to test next

1. **Lambda and rollout length together (ZOE-163).** Lambda 0.99 at 128 steps alone gives a fetched P no signal, so a null result
   there wouldn't rule lambda out. Compare 0.95 and 0.99 at 128 and at 512 steps, then gamma 0.999.
   - **Recommended: 16 environments of 512 steps, with 16 minibatches** of one environment each. Minibatch size, updates per step,
     the number of games in a batch and the width at which frames are collected all stay as they are. The cost: 64 updates in a row
     on one rollout instead of 16, so on older data (`target_kl` is off, so nothing stops them early), and a rollout buffer 4 times
     as large.
   - The other way, 4 environments of 512 steps with 4 minibatches, keeps the 2,048 steps a batch. But only 4 games feed a batch,
     and collecting needs 4 times the policy calls for the same steps: up to about 40% longer an iteration (an estimate, not
     measured).
   - Either way the LSTM is trained through 512 steps instead of 128, which is slower.
   - Keeping 16 environments and 4 minibatches needs about 4 times the memory a minibatch and makes a quarter of the updates.
   - Measure the speed and memory of each for a few minutes before the runs are planned.
   - A higher lambda also makes the estimates noisier, so watch the score.
2. **Practice that starts at the boss (ZOE-162): mix the power levels,** 0 to 3, with new ships and with Ps on screen. Low
   power alone would repeat what the agent already sees; it lacks later ships *with* power to compare.
3. **Measure the cause, not just the score.** At each snapshot, report the share of second ships that take a P at the boss
   (3% now), the steps until a new ship's first bomb (3 now), and the critic's reaction to level 3 against 0 by window: now
   +0.02, +0.32 and +0.73 at steps 16 to 45, 46 to 75 and 76 to 105, against a true +2.1 to +2.3.
4. **Leave the reward as it is in those runs,** so a change can be pinned on one thing. A reward that grows with the points is a
   separate test for cause b.

## Limits

- One training run, so all errors are over games, not over trainings. Another seed may have other habits.
- The paired tests show what power is worth **to this agent**. One trained to use it may gain more.
- There are many comparisons here, so don't lean on any single difference of about two errors.
- Zoey's numbers at the boss rest on 10 second ships and 4 third ones, and their games mix characters. `summary.json` also has them
  for the agent's character alone.
- Hits and points by level in the games as played (`summary.json`, "fight") mix power with the boss's phase and with which ship
  it is. Read the paired tests instead.
- A round trip through a savestate alone changes how some games end (29 of 100), hence the control.

## Rerun

`trace.py` plays the games and `analyze.py` writes `summary.json`; their docstrings give the arguments. They need the run's
snapshots, the recordings and the ROM, which aren't in the repo. `test_analyze.py` checks the targets against the trainer's own
`gae`; CI doesn't run it. RAM is only read for measuring (and changed in the paired tests);
the policy sees frames alone. Before use, all 100 games at each snapshot were replayed and ended as the stored ones.

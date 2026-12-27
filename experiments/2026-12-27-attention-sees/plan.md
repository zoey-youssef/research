---
id: 2026-12-27-attention-sees
title: attention-sees - does a network with attention see danger in Gunbird better than today's, at equal size
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 240
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-27
---

# attention-sees - does a network with attention see danger in Gunbird better than today's, at equal size

Exploratory, on the Mac only: no agent is trained and nothing is downloaded. It tests no paper's
claim directly, so `claims` is empty.

**The odds, up front.** This test finds a large gain and misses a modest one. By the rule below and a
guess at the spread, a network that is truly 1.25 times as good passes about 5 times in 6, and one
that is truly 1.15 times as good only 1 time in 3 ("What this can detect").

## Hypothesis

From the agents' own input (4 colour pictures of 160×112, 2 frames apart), attention over the
convolutions' 20×14 grid predicts "the ship is lost within 1 s" better than today's network, and
positions given relative to the ship help further.

The two memory papers in the brief (parisotto2020stabilizing, pleines2025memorygym) are about
attention over time, not over a picture, so nothing here rests on them.

## Premises

- P1: On perfect object lists, a transformer with absolute positions scored below the pixel CNN, and one with positions relative to the player scored above it [[derstroff2026relative#C2]]
- P2: On such lists the gain needs an anchor that matters for the decision, such as the player [[derstroff2026relative#C15]]
- P3: P1 and P2 may carry over to a network that must find the ship in pixels (prior: our hypothesis, since their papers assume a perfect object list and a known anchor)
- P4: Attention isn't a sure win: in one single-agent football task it lowered performance [[shang2021agentcentric#C7]]
- P5: Without strong regularisation, a pure vision transformer trained on mid-sized data falls a little below convolutions of its size, so too little data could hide a gain here [[dosovitskiy2021image#C7]]
- P6: Learning to predict the agent's own place helps by itself, most of all networks without attention [[shang2021agentcentric#C5]], [[shang2021agentcentric#C8]]
- P7: Wider IMPALA networks do better on Procgen, so size needs a control; ours is deeper, not wider [[cobbe2020procedural#C6]]
- P8: Apart from P5 these results are game scores, not danger prediction, so they motivate the test but don't predict its result (prior: our reading of the notes)

## Success criteria

Fixed before any training. No claim is under test, so there are no verdicts, only the readings
below.

**Main reading:** `ap_hit_unseen`, average precision on the Hit label for agents that no network was
trained on. It is taken within each of the 7 test sets, with moments weighted back to their real
frequency, and then averaged, so telling the players apart earns nothing. The pooled value is
reported beside it. Chance is the share of moments with a hit (4% over the test sets). Accuracy
isn't used: always saying "safe" would score about 96%.

Networks are compared as the ratio of their means over 4 seeds. The 95% interval comes from drawing
game numbers again (the same ones for both networks, all agents of a number together) and seeds,
with the seeds' part widened for there being only 4. **A gain counts** when the ratio is at least
1.15 and the interval is above 1. The 1.15 is our choice, not a derived number.

**The gate comes first.** Nothing is concluded about attention unless a and b each

- beat, with the interval above 1, two lookup tables that see no picture: *bullets* (is one on
  course, how many are near; 0.23 on the test sets) and *place* (where in the stage; 0.13);
- reach an average precision of 0.5 on On course (chance is about 0.1). The 0.5 is our choice.

| Outcome on Hit | What it leads to |
|---|---|
| the gate isn't passed | Can't say: the test, not attention, failed. |
| b gains over both a and a+ | Attention sees danger better here. Propose a small agent-training test to Zoey. |
| c gains over a, a+ and a+place | Attention with ship-relative positions sees danger better here: that test uses c, whatever b does. If c also gains over b+place, the relative positions are why. |
| neither, and for b and for c an interval against one of those networks is entirely below 1.15 | No useful gain at this size and with this much data, so no agent test of it now. But if b's ratio to a rises from a quarter to half to all of the data: can't say. |
| anything else | Unclear, and reported so. |

**Runs that diverge** (a loss or an output that isn't finite) are recorded and never repeated, and the
others go on. Fixed now:

- A learning rate that diverges has no score and can't be picked. If all three do for a network, the
  experiment stops there.
- A network with one diverged run of 4 is judged on its other 3, and the reading says so. That
  flatters a network that is less stable.
- With two or more, every comparison with that network is left out. It then can't gain, nothing can
  gain over it, and it can't support "no useful gain". If it is a or b, the gate isn't passed.
- If a run of the learning curve diverges, "no useful gain" becomes "can't say".

If a+place gains over a+, the ship-place target helps today's kind of network without attention:
worth proposing by itself.

**Second reading, On course:** whether attention functions at all (b reaches 0.5), and whether b or c
sees bullets on course better, by the same rule. It has less luck in it than Hit, but a gain here
alone is reported as seeing bullets better, not danger.

**What this can detect** (a guess at the spread, made before any run: 6% between seeds, 4% on a ratio
from the choice of games, 2.5% from which moments are drawn; simulated):

| Truly better by | b gains over both a and a+ | "no useful gain" for b |
|---|---|---|
| 1.00 | 0% | 76% |
| 1.15 | 33% | 5% |
| 1.25 | 84% | 0% |
| 1.35 | 99% | 0% |

The last column is for b alone. The whole outcome also needs c to fall short and the learning curve
not to rise, and a curve of three points can rise by chance. If nothing is better, the whole outcome
is, in my simulation (the reviewer's gave 61% and 12% for the first two):

| Nothing is truly better | Chance |
|---|---|
| No useful gain | 54% |
| Can't say: the curve still rises | 11% |
| Unclear | 35% |

c must gain over three networks, so its odds are a little lower (79% at 1.25). With twice the spread
between seeds, 1.25 passes 48% of the time and most results are unclear. More seeds would help
little: 8 give 33% and 88% at 1.15 and 1.25, since the estimate itself must reach 1.15. So the time
goes to the control networks. The measured spread is reported beside this guess.

**What this can't show:** that an agent would *play* better. Seeing danger is not acting on it, and
these networks learn from labels, not from reward. The test games are new, but not their scenery:
every game plays the same stages, so part of every score is "ships are lost here", and the result
holds for known stages of one game only. "Agents never trained on" means other training runs; one
of them has the same recipe as a training agent, with another seed.

## Method

**Networks.** Each ends in today's 256-unit layer and two outputs, one per label.

- **a:** today's encoder (`gthrl.encoders`, `impala`), 2.39M parameters. The saved agents have a
  256-unit layer, not the brief's 512.
- **a+:** a with 5 more residual blocks on the last grid, to match b's size.
- **a+place:** a+, also trained to point at the ship's grid cell: today's kind of network with
  everything that c is told.
- **b:** a with 2 pre-norm attention layers (width 64, 4 heads, learned absolute positions) between
  the convolutions and the 256-unit layer, projected back to 32 channels and added to the grid. They
  start as the identity, so b starts as a.
- **b+place:** b with the same ship-place target. It tells c's relative positions from that target.
- **c:** b+place, with each cell's position given relative to where the network itself predicts the
  ship is, in place of absolute positions.

"Equal size" is about the whole network, 2.47M to 2.49M for all but a. The shared last layer is 2.29M
of it, so without that layer the others are nearly twice a's size. Both sizes are reported, and the
time per picture.

c doesn't cheat: its ship place comes from the picture. The emulator's ship place is a training
target only, never an input. The final 256-unit layer still sees the grid in absolute order in
every network, so c changes what attention gets, not everything.

**What is hidden.** The score line, the life icons and the bomb count are black in every picture, for
every network. They tell how the game stands: adding the ships left lifts the bullets lookup from
0.231 to 0.255, a ratio of 1.11 without seeing any danger better. Bullets under them are
hidden too. The ship's middle never is in the main test; the bomb count's corner may clip its edge in
up to 23% of moments, the same ones for every network.

**Data.** Gunbird only; Gunhed doesn't fit in the time, and has no bullet table or recordings of
Zoey's. Stored test games are played again from their seed and buttons to get their pictures, and
every row must match its stored trace. The splits go by game number, for all agents at once, so no
number is in two splits.

- Training (60 numbers) and validation (10), ten snapshots of five agents: `four-seed1` and
  `two-seed1` (20M, 40M, 80M), `levels4-seed1` (20M, 40M), `points4-seed1` and `free4-seed1` (20M).
- **Main test (the other 30): agents never trained on**, `four-seed2` and `two-seed2` (20M, 40M,
  80M) and random play. Second test: the training agents on the same 30 numbers.
- Zoey's 16 recordings hold 47 countable losses: described, never used to decide.
- Moments are drawn at random within three strata: a hit follows; no hit but a bullet is on course;
  neither. The same number comes from every set of games, and each is weighted by its stratum's true
  size over the number drawn, in the loss and in every measure.

| Part | Hit | On course, no hit | Neither |
|---|---|---|---|
| Training | 5,000 | 4,500 | 7,500 |
| Validation | 600 | 300 | 900 |
| Main test | 1,505 | 1,204 | 4,501 |
| Second test | 400 | 300 | 900 |
| Zoey | 100 | 100 | 200 |

- Left out: the 2 s after a new ship or a bomb, and moments whose next second isn't in the record and
  holds no loss. The last ship's loss ends the record, and the second before it stays in. A bomb
  falls within the next second in 1.8% of test moments; they stay in as they are.

**Is that enough data?** Neighbouring moments are nearly alike, so what counts is the lost ships:
1,773 in the training games and 623 in the main test. That may still be little for 2.4M parameters
from scratch. So a and b are also trained on a quarter and on half of the training's game numbers (2
seeds each, the same number of updates), and the gate and the outcome table use the result.

Weighted back to their real frequency, the "neither" moments carry 88% of the loss, and the hits
under 4%. The 17,000 moments therefore weigh like about 9,500 equal ones, which may keep a network
under the gate's 0.5 on On course. That is why the training draws more of them than of hits.

**Labels.**

- **Hit (main):** the ship is lost within 1 s (30 rows of 2 frames).
- **On course (second):** a bullet, flying on as it does, would pass through the hit box within 1 s
  if the ship stayed still. It doesn't depend on what the player does next. The hit box is
  2026-12-25-color-timing's, made 2 pixels wider all round: that holds 46 of the 47 hits it was set on.
- **Ceiling:** Hit depends on what comes next. Only 56% of the main test's hit moments have a bullet
  on course already, and in one early agent only 25 of 100 threats before the first boss hit, and 16
  of 100 at it. So perfect sight can't give perfect prediction, and there may be little room for a
  gain. A small model given the exact bullets and ship from memory estimates what is reachable. It
  is a reference, not an upper bound, and no network sees its inputs.

**Training.** 4 seeds a network; the same moments, batch order and number of updates for all; Adam.
After 1, 2, 4, 8, 16, 32, 64 and 100% of its updates every run is scored on Hit on the validation
games, and its best weights are kept: one rule, and the same steps, for all networks and shares of
the data. The looks are close together early because a run on a quarter of the games goes through
them four times as often, so it may overfit sooner. The update with the best weights is reported for
every run, and marked when it is the first or the last look. Learning rate: 0.0001, 0.0003 and
0.001, tried once for every network at a quarter of the updates, with the same rule, and picked by
the best look; a pick at the edge is reported. A timing step on every network sets the number of
updates so that all 32 runs (24, and 8 for the learning curve), looks included, fit in 140 minutes,
before any test result is seen.

**Also reported:** ms per picture at batch 1 on the CPU and on the Mac's GPU, c's ship error in
pixels, On course results, results per agent set, time per step split into data and compute, and
peak memory.

**Checks** (`src/checks/`): the splits share no game number; labels on made-up games, one of which
ends on a loss; the lookup tables and the hidden counters; weighted average precision against a
hand-worked case and against repeated rows; the gate and every row of the outcome table; sizes of a+
and b, and of a+place and c, within 1%; every network takes pictures only, and scrambling every
memory-derived label leaves the outputs identical; in c, a patch moved
together with the ship gets nearly the same from the attention, and moved alone it doesn't; a run stopped and resumed equals one that wasn't (also on
the Mac's GPU, before the full run), also when killed between two looks; a run at an absurd learning
rate is recorded as diverged; the disk and memory guards trip, and the disk's room is checked before
the first game is played.

## Budget

240 minutes of Mac time in all: replays 35, timing and learning rates 30, training 140 (32 runs),
testing and checks 35. These are targets, not measurements, except that a replay takes about 1.5 s a
game (1,226 games, two processes). As an exploratory run it gets no reproduction run. The GPU is the
Mac's own, taken only when Supervisor grants it.

No downloads: the environment is built from packages already on this Mac. Disk: 28,009 moments at
about 50 KB (zstd, measured on 224 of them) make 1.4 GB, 1.6 GB at most. It stops under 3.5 GB free, and doesn't start
unless 3.5 GB would be left once the pictures are written.
Memory: hard cap 6 GB, peak reported. Pictures and Zoey's recordings stay in the git-ignored `runs/`.

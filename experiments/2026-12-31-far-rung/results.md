# far-rung - do stored two-game networks learn Batsugun faster than agents from nothing?: results

**By the plan's marks: no.** A gain of 15% or more is ruled out for these sources on Batsugun by 10M frames, with this start.

- **The gain is 7%** (4% to 10%, Welch's 95% range), from ships lost a minute in training's own games at 8M to 10M frames.
- **4 of 4 sources are ahead** of the fresh agents' mean, 0 behind.
- **The range doesn't include 0.** A gain is likely there, and it is under the 10% that a "yes" asks for. The marks have no name for that; with one seed a source it is a lead, not a finding.
- **By kind,** without a reading: taught 7%, untaught 8%.
- **Each source has one seed here,** so source and seed can't be told apart.
- **The frames that are read run from 7.78M to 9.83M:** log lines come every 409,600 frames. It is the same for all eight agents.
- **The new agents pass a mark at 5M frames** that the stored fresh agents didn't. A mark saves a network and the whole state; the run isn't started again.
- **The stored fresh agents don't count, so two more agents were trained from nothing. The control's log rows at iterations 50 and 100 differ from theirs in 280 places.**
- **Up to the stored run's stop the control repeats it in every field:** seed 1 for iterations 1 to 16 of 100 (the stored run was stopped at 16); seed 2 for iterations 1 to 15 of 100 (the stored run was stopped at 15). So this code trains as the stored code did; what parts them isn't isolated, and it begins where the stored run was stopped.

![Ships lost a minute in training, sources beside fresh agents](figures/answer.png)

Dotted lines: the stored fresh agents, shown and not read. The grey band is the stretch that is read.

Experiment `2026-12-31-far-rung`, trained at research `1b6233ea`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py).

## The number

| Agent | Began from | Ships lost a minute, 8M to 10M | Against the fresh mean | At 4M to 6M |
| --- | --- | --- | --- | --- |
| taught seed 5 | taught-1 | 2.71 | 8% | 3.02 |
| taught seed 6 | taught-2 | 2.81 | 5% | 3.10 |
| untaught seed 7 | untaught-1 | 2.75 | 7% | 3.09 |
| untaught seed 8 | untaught-2 | 2.71 | 8% | 3.13 |
| again seed 9 | nothing | 2.96 |  | 3.32 |
| again seed 10 | nothing | 3.03 |  | 3.30 |
| fresh seed 3 | nothing | 2.87 |  | 3.22 |
| fresh seed 4 | nothing | 2.97 |  | 3.36 |
| stored seed 1 (not read) | nothing | 3.06 |  | 3.31 |
| stored seed 2 (not read) | nothing | 2.97 |  | 3.28 |

- At 4M to 6M frames the gain was 7% (4% to 9%). Shown, not read.

## Beside the marks

- **How sure they start:** the entropy of the choices over the first 0.4M frames is 3.51 for the sources and 3.47 for the fresh agents.
- **The encoder's drift,** 1 minus the cosine of its features on stored Gunbird and Gunhed pictures against where the run began:

| Agent | 0.1M | 0.5M | 1.0M | 5.0M | 10.0M |
| --- | --- | --- | --- | --- | --- |
| taught seed 5 | 0.099 | 0.287 | 0.410 | 0.623 | 0.710 |
| taught seed 6 | 0.026 | 0.125 | 0.195 | 0.422 | 0.601 |
| untaught seed 7 | 0.036 | 0.115 | 0.170 | 0.356 | 0.536 |
| untaught seed 8 | 0.027 | 0.296 | 0.378 | 0.621 | 0.720 |
| again seed 9 | 0.595 | 0.648 | 0.597 | 0.637 | 0.642 |
| again seed 10 | 0.560 | 0.533 | 0.517 | 0.536 | 0.506 |
| fresh seed 3 | 0.395 | 0.571 | 0.590 | 0.557 | 0.558 |
| fresh seed 4 | 0.330 | 0.488 | 0.442 | 0.495 | 0.475 |

![The training](figures/training.png)

## Stopped and started again

- **These agents were stopped and went on from their saved state: stored seed 1 at iteration 16 (pause); stored seed 2 at iteration 15 (pause).**
- **A run that was stopped isn't the run it would have been.** Its saved state loads exactly, but its later course differs, as with another seed. That favours neither side.

## What this can't say

- **Whether a second seed of each source would agree.** That is the second half.
- **Anything about another way of starting:** only the encoder came along, with new action and value layers, and nothing was frozen.
- **Anything past 10M frames,** or for another game.

## Verdicts

| Claim | Verdict | Evidence |
| --- | --- | --- |

No claim is under test.

## Metrics

| Metric | Value | Unit | n | CI |
| --- | --- | --- | --- | --- |
| gain | 0.07221 | 1 minus the sources' ships lost a minute over the fresh agents', 8M to 10M frames, means of logarithms | 8 | [0.03951, 0.1038] at 0.95 |
| sources_ahead | 4 | of 4 sources, under the fresh agents' mean | 4 |  |
| gain[4M to 6M] | 0.06535 | the same number earlier; no reading | 8 | [0.03693, 0.09292] at 0.95 |
| gain[taught] | 0.06752 | that kind's two sources against the fresh mean; no reading | 6 |  |
| gain[untaught] | 0.07687 | that kind's two sources against the fresh mean; no reading | 6 |  |
| ships_per_min[again seed 10] | 3.033 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[again seed 9] | 2.965 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[fresh seed 3] | 2.872 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[fresh seed 4] | 2.972 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[stored seed 1] | 3.055 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[stored seed 2] | 2.966 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[taught seed 5] | 2.715 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[taught seed 6] | 2.806 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[untaught seed 7] | 2.753 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| ships_per_min[untaught seed 8] | 2.711 | ships lost a minute in training's own games, 8M to 10M frames | 1 |  |
| carried_differences | 0 | numbers of the four sources' encoders that differ on the card from their files | 4 |  |
| control_differences | 280 | places in which the control's rows and start differ from the stored fresh agents' | 4 |  |
| changed_settings | 0 | settings that shape the training and differ from the stored fresh agents' | 1 |  |

## Checks

- **The start:** 0 numbers of the four sources' encoders differ on the card from their files; each run's new action and value layers are those of a run from nothing with its seed.
- **The control:** 280 differences from the stored fresh agents' rows and start; 0 differences in what it stood on.
- **The same training:** 0 settings that shape it differ from the stored fresh agents', compared file against file.
- **On the PC's card:** the speed tests ran at 102% and 103% of the stored pair's speed, with one agent killed on purpose in each, which went on exactly.
- **The pause with the PC's own watcher hasn't passed.** The checks trip it with a made-up watcher's report.

## Reproduce

```sh
python3 experiments/2026-12-31-far-rung/analysis/reading.py
uv run --with matplotlib==3.10.3 experiments/2026-12-31-far-rung/analysis/figures.py
```

That writes this page, results.json and the figures again from the numbers kept beside them. The training isn't repeated. What can be run again is exact, with the plan's tolerances:

- tolerance carried_differences: 0
- tolerance control_differences: 0
- tolerance changed_settings: 0

## Notes

- **The last pair of agents from nothing started 45 minutes after the third pair ended.** Its first start was refused: one read of a stored network on the PC gave another SHA-256 than the plan's. The file was unchanged, three more reads gave the plan's, and the same job then trained the pair. Nothing that was trained before is touched by it.
- **What a wrong read would do elsewhere:** the stored networks and their pictures are hashed before every start, a saved state must load as what was saved, and a kept network must give its stored answers, so a wrong read of any of those stops the run. The game's own files are hashed before a start but read again by the emulator, and the Python packages aren't hashed at all: a wrong read there could go unseen.
- **Training:** 200 minutes of work, by pair: again 50, fresh 50, taught 50, untaught 50.
- **results.json is marked exploratory,** since the training isn't repeated. `env` lists the Mac's packages.

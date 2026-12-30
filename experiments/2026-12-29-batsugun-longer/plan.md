---
id: 2026-12-29-batsugun-longer
title: batsugun-longer - do 40M more frames make Batsugun's two agents better?
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 420
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: zoey-youssef 2026-12-29
---

# batsugun-longer - do 40M more frames make Batsugun's two agents better?

**In short**

- **What:** the two agents of `batsugun-alone` train on from 40M to 80M frames. Nothing changes but the end.
- **What for:** they may become Batsugun's teachers in the three-game run.
- **One mark, from that run's plan:** both 80M agents teach if they lose fewer than **2.11** ships a minute, as the mean over 100 test games each. Else both 40M agents teach.
- **Cost:** about 3.4 hours of training on the PC, 5 at most with every check.
- **I expect a small gain.** In training they were about level from 32M frames on.

## Hypothesis

**I expect the 80M agents to pass the mark, by a little.**

- **For it:** from 40M to 80M frames Gunbird's agents came to lose 17% fewer ships, and Gunhed's 19% (P2).
- **Against it:** Batsugun's agents hardly got better over their last 8M frames (P3).

No paper's claim is under test.

## Premises

- P1: At 40M frames the agents lose 2.18 and 2.04 ships a minute in 100 test games each, a mean of 2.11 (prior: our run 2026-12-28-batsugun-alone, reviewed)
- P2: From 40M to 80M frames our agents came to lose 17% fewer ships in Gunbird and 19% fewer in Gunhed (prior: our stored runs, as the three-game plan has them; two other games)
- P3: In training the agents lost 2.20 and 2.16 ships a minute from 32M to 34M frames, and 2.18 and 2.11 from 38M to 40M (prior: the logs of 2026-12-28-batsugun-alone)
- P4: The luck in 100 test games is 2 to 3% for ships lost a minute, and one saved network lies another 4 to 5% off its training (prior: our stored networks, 2026-12-28-batsugun-alone)
- P5: Even two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two agents give a lead only)

## Success criteria

No claim is tested, so there are no verdict lines. The mark was fixed in the three-game plan, before this training.

| Reading | Rule |
|---|---|
| **The 80M agents teach** | the mean of both agents' ships lost a minute, over 100 test games each at 80M frames, is under **2.11** |
| **The 40M agents teach** | anything else |

- **The mean isn't rounded** before it is compared.
- **It chooses teachers, it proves nothing.** If the agents are truly no better, luck passes them about half the time. By P4 the luck of the mean is about 3 to 4%, so agents that are truly 8% better pass in about 98% of cases, 4% better in 84 to 91%.
- **Without a mark, beside it:** the networks at 79.5M frames on the same 100 starts, which show whether the last network is a lucky one; the first boss reached and beaten; each agent alone; the training logs.
- **If the time limit ends the training before 80M frames,** the mark isn't read. All is saved, and Zoey decides.

### Tolerances

Nothing is reproduced by a second training.

- tolerance changed_settings: 0

`changed_settings` counts the settings that shape the training and differ from `batsugun-alone`'s, compared file against file.

## Method

- **The same:** game, picture, network, reward, 16 games a run, seeds, harness. **The learning rate stays on its old line,** which was drawn to 80M frames from the start: 0.000175 now, 0.0001 at the end.
- **The start:** the whole states at frame 40,001,536: network, optimizer and random numbers. The program copies them, and the logs, out of the old folder, which is only read. It refuses a file with another SHA-256, and a state that doesn't load exactly.
- **All 16 games of a run begin anew** at the start and after every pause. What that does by itself can't be told from the training.
- **Networks** are saved at 45, 50, 55, 60, 65, 70, 75, 79.5 and 80M frames. The whole state is kept at 50, 60, 70 and 80M.
- **No early stop.** Only faults stop it, as before, and the time limit.
- **The time limit:** all work on the PC, checks included and pauses not, takes 5 hours at most. Then both agents save and stop.
- **It pauses by itself** while somebody uses the PC, and goes on after 5 idle minutes. If the program that sees the use falls silent, a message comes after 5 minutes, and the agents leave the card after 15. **The live test of this pause hasn't passed: it was put off.** A made-up watcher is tried on the card first.
- **What is timed:** each phase of an iteration, on processor and card, as before.

```mermaid
flowchart LR
    A[Code review] --> B[Pause check and<br/>speed test on the PC]
    B --> C[40M to 80M]
    C --> D[Test games<br/>on the Mac]
    D --> E[The mark]
```

**Checks before the training:**

- every setting against `batsugun-alone`'s file;
- a small run that is stored, goes on, is killed and goes on again, with exact loads and no gap in its logs;
- a damaged state, another agent's state and a log with a gap are refused;
- the time limit saves, and a start after it ends at once;
- on the PC: the made-up pause check, then 30 iterations from the real states, with one agent killed on purpose. Under 80% of the first 40M frames' speed (1,652 decisions a second) it doesn't start without the supervisor's word.

**The smoke takes 11 to 14 minutes,** over the usual minute: it stops, kills and pauses real training processes in every way that the night can bring.

**What it can't say:** anything sure from two agents; whether better teachers make a better student; anything past 80M frames.

## Budget

| | |
|---|---|
| Pause check and speed test on the PC | about 15 min |
| Training | about 3.4 h, by the first 40M frames' speed |
| Test games on the Mac | 4 sets of 100, 20 to 30 min each |

- **420 minutes** are the PC's 5 hours and 2 hours of test games.
- **No downloads.** The Mac gets about 200 MB of networks and logs from the PC.
- **No reproduction run of the training:** it would be a new sample at the full price.

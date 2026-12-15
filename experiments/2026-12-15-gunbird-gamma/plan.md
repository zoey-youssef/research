---
id: 2026-12-15-gunbird-gamma
title: gunbird-gamma - PPO's gamma and GAE lambda on Gunbird, for both kickstarted networks, on rented GPUs
claims: [andrychowicz2021matters#C21, burda2019exploration#C16]
assumptions: [andrychowicz2021matters#A1, andrychowicz2021matters#A2, andrychowicz2021matters#A3, andrychowicz2021matters#A4, andrychowicz2021matters#A5, andrychowicz2021matters#A6, andrychowicz2021matters#A7, andrychowicz2021matters#A8, andrychowicz2021matters#A9, andrychowicz2021matters#A11, burda2019exploration#A1, burda2019exploration#A3, burda2019exploration#A4, schulman2017proximal#A1, schulman2017proximal#A2, schulman2017proximal#A3, schulman2017proximal#A4, schulman2017proximal#A5, schulman2017proximal#A6, schmitt2018kickstarting#A1, schmitt2018kickstarting#A2]
status: proposed
gpu: yes
budget_wall_min: 3000
budget_downloads_mb: 110000
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved:
---

# gunbird-gamma - PPO's gamma and GAE lambda on Gunbird, for both kickstarted networks, on rented GPUs

Does the agent get farther if it looks further ahead? PPO has two settings for that:

- **Gamma** sets how much later rewards count. At 0.995 the agent cares about roughly the next 200 steps
  (13 seconds), at 0.999 about the next 1,000 (67 seconds). A game lasts about 1,200 steps.
- **Lambda** sets how far back a surprise is credited directly, before the critic has learned to
  expect it.

| | Lambda 0.95 | Lambda 0.98 |
|---|---|---|
| **Gamma 0.995** | `g995-l95`, the 2x2's setting: credit reaches back about 18 steps | `g995-l98`: 40 steps |
| **Gamma 0.999** | `g999-l95`: 20 steps | `g999-l98`: 48 steps |

Each of the 4 settings is trained on `stack-kick` and `lstm-kick` from `2026-12-12-gunbird-2x2` ("the 2x2"),
3 seeds each, 10M steps a run: **24 runs**. Lambda decides most of the direct credit, and gamma almost
none of it, so the two settings test different things.

**Settled by the user before this plan:** tune both settings; distance counts more than score; first the 3080,
then RunPod; the demo set stays as it is; a trial of one run with a low limit before the rest; the cheapest
setup per finished run, even if each run is slower.

**For the user to choose** (the plan is written for the recommended options):

| # | Choice | Recommended | Alternative |
|---|---|---|---|
| 1 | Trial | **Yes, with $10 of credit** | - |
| 2 | Control runs on the rented machines | **Both networks: 24 runs** | `stack-kick` only: 21 runs, about $6 to $12 less, but `lstm-kick` would be compared across machines |
| 3 | Phase 1 | **Reuse the 2x2's networks, refit only the critic** | Train it again for each gamma: `lstm-kick`'s is fragile and can fail its check |
| 4 | Reproduction | **None**, results marked exploratory | A second run of everything, at the same cost again |
| 5 | Limit for the rest | **1.3 times the trial's projection, never over $120.** Decided after the trial | - |
| 6 | Second stage, the LSTM's memory | **Decide after the results** | Approve now: 12 more runs |

## Hypothesis

- **Gamma:** we expect 0.999 to get farther. At 0.995 a lost ship costs the agent little more than its -1, because
  most of the scoring that ship would have done lies beyond the horizon. Gamma is among the settings
  that matter most for PPO in continuous control [[andrychowicz2021matters#C21]].
- **Network:** 0.999 may help the LSTM more. On Montezuma's Revenge recurrent policies were worse than plain
  ones at gamma 0.99 and better at 0.999 [[burda2019exploration#C16]].
- **Lambda:** no expectation. Papers found good values on both sides of 0.95 (P3, P4).
- **The risk:** at 0.999 the critic's targets are about 2.7 times larger, which may slow its learning
  ("What else changes with gamma").

Both claims come from other games, so this asks whether they carry over to Gunbird. No claim about lambda in
the knowledge base can be tested with these two values.

## Premises

- P1: Gamma below 1 biases the policy gradient however good the critic is, while lambda below 1 does so only when the critic is inaccurate [[schulman2016generalized#C2]]
- P2: Gamma below 1 amounts to dropping an action's effects more than about 1/(1 - gamma) steps later [[schulman2016generalized#C6]] (prior: in this game such effects don't fade that fast, since a lost ship is missing for the rest of the game)
- P3: On a simulated 3D biped the best settings were gamma 0.99 to 0.995 and lambda 0.96 to 0.99 [[schulman2016generalized#C8]] (prior: TRPO on robots, so for us only a hint that lambda 0.98 is worth trying)
- P4: In continuous control lambda 0.9 did well on all five tasks, with modest gains from tuning it [[andrychowicz2021matters#C15]] (prior: we try 0.98 instead because a ship is often lost to a position taken more than a second earlier, which is our belief)
- P5: On Montezuma's Revenge, raising the game reward's gamma from 0.99 to 0.999 greatly improved PPO's return with an exploration bonus [[burda2019exploration#C5]] (prior: a sparse-reward game with a bonus and billions of frames, so for us a hypothesis)
- P6: Fixing gamma at 0.9999 for every game was unstable in a value-based Atari agent [[badia2020agent57#C12]], so we stop at 0.999
- P7: With 3 runs, bootstrap intervals are too narrow [[agarwal2021deep#C6]], and averages over 5 seeds can still mislead [[henderson2018matters#C6]]
- P8: Fixed seeds do not make GPU training runs repeat [[agarwal2021deep#C15]] (prior: shown for JAX on Atari 100k, assumed for our PyTorch runs)
- P9: Seeds of one 2x2 cell differ with a standard deviation of about 33 frames of distance (prior: pooled over the 9 final evaluations known on 2026-12-15, so itself uncertain)
- P10: In phase 1 the encoder, the LSTM and the policy learn from the recorded actions alone, so they don't depend on gamma (prior: lib/gthrl/kickstart.py gives the critic's gradient and its clipping to the critic heads only)
- P11: A training run keeps about 5 of TheaterPC's 16 threads busy, and its speed depends on the GPU and on one main thread (prior: our trainer profile and a live sample of the 2x2)

## Success criteria

Distance is the 2x2's `distance_mean`, unchanged: the mean over a game's ships of how far each got, boss fights not
counted, averaged over the 100 final games (environment seeds 1000 to 1099) of a run's 10M checkpoint. A
setting's value is the mean of its 3 runs.

**The measure has little room left.** In the 2x2's four seed 1 runs, no final game out of 400 cleared stage 1.
The first boss stands at about 2,324 frames and the runs average 1,968 to 2,089. The second and third ships
nearly always reach the boss, so almost all of the difference is how far the *first* ship gets. A setting can gain about
285 frames at most before it must beat the boss.

### The rule

**1. Does each setting matter?** Compare runs that differ only in that setting, with the same network: 4 groups of 9
pairs, so 36 pairs. A tie counts as half.

- `gamma_wins`: how many the 0.999 run wins.
- `lambda_wins`: how many the 0.98 run wins.

| Wins out of 36 | Reading |
|---|---|
| 28 or more | The higher value gets **clearly farther** |
| 8 or fewer | It gets **clearly less far** |
| Otherwise | **Not settled** |

If the setting made no difference, either "clear" reading would come up by luck 3.6% of the time (counted
exactly over all arrangements).

**2. Which setting should each network use?** A new setting *wins* when both hold against that network's
`g995-l95` runs on the rented machines:

- its `distance_mean` is at least 50 frames higher;
- it wins at least 8 of their 9 run pairs.

| Outcome, per network | What follows |
|---|---|
| **One or more win** | The one with the highest distance becomes that network's setting for further training. If its score is over 20% below the control's, the user decides |
| **None wins** | The network keeps 0.995/0.95. A "clear" reading in step 1 is reported as a reason for more seeds, not as a reason to switch |
| **The networks disagree** | Each keeps its own setting |

Reported beside it, deciding nothing: `past_stage1_rate`, `score_mean`, the first ship's distance, frames, and all 24 runs
one by one.

**What 3 seeds can and can't show,** by simulation with normally distributed seeds:

| | Seeds vary by 33 (P9) | Seeds vary by 45 |
|---|---|---|
| A network gets a false winner when nothing helps | 7% | 14% |
| A setting that is truly 50 frames better wins | 46% | 38% |
| 75 frames better | 79% | 64% |
| 100 frames better | 95% | 83% |
| Step 1 sees a 50-frame effect shared by both networks | 87% | 60% |

So 3 seeds find gains of about 75 frames or more, which is about 225 frames for the first ship. They miss most gains
under 50. "None wins" doesn't mean the settings are equal. If the finished 2x2 puts P9 above 45, the
user hears that before approving the rest.

### The two claims

- `gamma_gap` is the distance of `gamma_wins` from 18. `gamma_reach` is the larger end, sign ignored, of the 95%
  interval of gamma's average effect on distance (t interval, spread pooled over the 8 cells, 16 degrees of freedom).
- `lstm_wins_low` and `lstm_wins_high`: of the 18 pairs of an `lstm-kick` and a `stack-kick` run with the same
  lambda, how many the LSTM wins at gamma 0.995 and at 0.999.

- andrychowicz2021matters#C21: supports if gamma_gap >= 10; contradicts if gamma_gap < 10 and gamma_reach < 40; otherwise inconclusive.
- burda2019exploration#C16: supports if lstm_wins_low <= 3 and lstm_wins_high >= 15; contradicts if lstm_wins_high <= 3; otherwise inconclusive.
- tolerance gamma_gap: 8
- tolerance gamma_reach: 40
- tolerance lstm_wins_low: 6
- tolerance lstm_wins_high: 6
- tolerance distance_mean: 30%
- tolerance score_mean: 40%
- tolerance past_stage1_rate: 0.2

The results are exploratory, so both verdicts are recorded as `inconclusive`, with the criterion's outcome in the evidence.
That is also right for the knowledge base: a result on one shooter shouldn't mark a paper about robots
as verified. The tolerances apply only if the user asks for a reproduction.

### Against the 2x2

The 2x2's own runs never enter the rule. They show whether rented machines give similar results. Distance / score over
100 games:

| | Seed 1 | Seed 2 | Seed 3 |
|---|---|---|---|
| `stack-kick` | 2042 / 51,374 | 2089 / 46,462 | *pending, due 2026-12-16* |
| `lstm-kick` | 2040 / 45,607 | 2013 / 44,847 | *pending, due 2026-12-16* |
| `lstm` | 2038 / 50,330 | 1968 / 46,302 | *pending, due 2026-12-16* |
| `stack` | 1994 / 45,430 | 1987 / 46,032 | 2036 / 49,414 |

Three runs against three can show only a difference of about 75 frames. Showing that the machines agree within 40
would take about 11 runs a side. **That is why `lstm-kick` needs its own control too:** without it, a difference
between machines, or from a speed change, would look like an effect of gamma or lambda.

## Method

### Order

```mermaid
flowchart TD
  A["2x2 finished and merged"] --> S["speed task ZOE-172 on the 3080"]
  A --> K["pod tool, tools/pods: its own task,<br/>tested without an account"]
  S --> M["Mac smoke, Linux CI"]
  K --> M
  M --> P["3080: refit critics, CUDA checks, short runs"]
  P --> T1["trial part 1: Linux checks and speed<br/>on one 3090 and one A5000"]
  T1 -->|"a check fails"| X["stop: blocked"]
  T1 --> T2["trial part 2: one whole run,<br/>stack-kick g995-l95 seed 1"]
  T2 --> U["second approval: result, speed, cost"]
  U --> R1["the other 7 runs of seed 1"]
  R1 --> R2["seeds 2 and 3, 16 runs"]
  R2 --> E["rule, results.json, results.md"]
```

### Settings

Everything not named here is the 2x2's: game, reward, PPO, networks (with the LayerNorm in the LSTM), learning rate, the pull's
strength and end at 2.5M steps, phase 1 counted inside the 10M, evaluations and the recorded game.
Seeds 1, 2 and 3.

**Phase 1 is reused.** The picture-to-action part of a phase 1 network doesn't depend on gamma (P10), so
each run starts from the 2x2's phase 1 network of the same network and seed, which is also the frozen copy it is
pulled toward. Only the critic head depends on gamma, because it learned returns at 0.995.

- The head is fitted again on the recorded play, with everything else frozen, for each network, seed and gamma:
  12 short fits on the 3080. The 0.995 heads are refitted too, so that all settings get the same treatment.
- The recordings suffice: 98.7% of the usable steps have a known return at 0.999, against 98.8% at 0.995.
- The four settings of a seed then start from the same policy, and the recordings never leave our machines.
- *The cost:* the control differs from the 2x2 in its refitted critic, one more reason not to mix the two.

**What else changes with gamma.** On the recorded play, returns average 21.6 at 0.999 and 7.9 at 0.995, and spread 2.7
times as wide. The critic's squared error grows about sevenfold with them. PPO here shares one gradient clip
between policy and critic, and limits how far a value may move per update to 0.1, whatever the returns' size. So 0.999 may
learn more slowly for reasons that aren't about looking ahead. We keep the recipe, since it is what we would
train on with, and log the value loss, explained variance and gradient norm. If 0.999 loses and its
critic explains clearly less, the results say that scaling the returns is the next thing to try, not that
a long horizon is bad.

### Which machine, and how many runs on it

The cheapest setup per finished run wins. **Measured** (TheaterPC's 3080): training takes 5.4 h for `stack-kick` and 6.1 h for
`lstm-kick`; two runs at once reach 1.27 to 1.34 times one run's speed and use 9.6 to 9.8 GB of GPU memory.
**Prices** are RunPod's public Secure Cloud prices, read 2026-12-15. **Everything else is a guess:** rollouts 1.5
times slower on a rented CPU, a 3090 as fast as the 3080, an A5000's updates 1.2 times slower.

| GPU | Runs at once | Combined speed | Hours for the pod | Dollars per run | The other 23 runs |
|---|---|---|---|---|---|
| 3090, $0.50/h, 16 vCPUs, 125 GB | 1 | 1 | 8.0 | 4.00 | $92 |
| | 2 | 1.3, as measured on the 3080 | 12.2 | 3.04 | $70 |
| | 2 with Nvidia MPS | 1.5, guess | 10.7 | 2.69 | $62 |
| | 3 with MPS | 1.5 to 1.8, guess | 13.5 to 15.8 | 2.25 to 2.64 | $52 to $61 |
| **A5000, $0.27/h, 9 vCPUs, 25 GB** | **1** | 1 | 8.6 | **2.31** | **$53** |
| | 2 | 1.1 to 1.3, guess | 13.0 to 15.2 | 1.76 to 2.05 | $41 to $47 |

A 4090 ($0.89/h, 6 vCPUs, 41 GB) would have to finish a run in under about 2.6 hours to match an A5000. It can't, since the
rollout alone takes longer. Three runs on an A5000 are ruled out: they need about 15 threads and it has 9. Even two may not fit
in its 25 GB of RAM. That depends on what a run really uses on Linux, which the trial measures.

**Expected choice: the A5000, with one or two runs.** The trial decides by rule: the lowest projected dollars per
finished run among setups that pass every check, leave 15% of GPU memory and RAM free, and finish within 18 hours.
Sharing a GPU must save at least 15% over not sharing, because a lost pod then loses two runs. All 24 runs use
one GPU type.

**What a pod must have:** 8 or more vCPUs (a run keeps about 5 threads busy, P11), 24 GB of RAM (a run committed 13 GB on
Windows), 10 GB of GPU memory per run, CUDA 12.8 or newer, and Ubuntu 24.04, because our Linux emulator build needs its glibc.
RunPod can filter on vCPUs, RAM and CUDA version but not on the CPU model, so every pod's CPU and speed are
recorded. A pod that runs under 60% of the trial's speed is deleted and replaced.

**Input from ZOE-172, *pending*.** It measures, on the 3080, sharing a GPU, per-step overhead, mixed precision and
`torch.compile`. Its numbers replace the guesses above.

- A speed change is used only if it is merged before the trial. Nothing changes between the trial and the
  rest, or the trial's run is done again.
- Changes that keep the arithmetic the same need nothing more.
- Mixed precision and `torch.compile` change the rounding. Each run then goes its own way, like another seed, and
  mixed precision could also shift all results a little. All 24 runs, controls included, would use it, so the rule stays fair
  **and no extra controls are needed**. With only the 2x2's runs as controls it wouldn't be fair. The comparison with the
  2x2 would then mix the machine and the speed change, and the results would say so.

### The trial ($10)

**Part 1, two short pods, about $1.50.** One 3090 and one A5000, at most 2 hours each, with throwaway runs of
`g999-l98`, since it is the farthest from what has been tested:

1. **Same game?** The harness pins a Linux build of the FBNeo emulator from the same source as the Windows one. Recordings have been shown
   to replay exactly between macOS and Windows, but **nobody has tested Linux**. The 2x2's twelve 10M
   games must replay with the same RAM and picture on every frame. One difference stops everything.
2. The checks, the CUDA smoke, and a kill and resume. Also the pod tool against the real service: one tiny pod left to its
   own timer must be gone afterwards.
3. Speed, 300,000 steps each: one run; two runs; two with MPS; on the 3090 also three with MPS if memory allows. MPS
   may not be allowed inside RunPod's containers. If it fails to start, it is dropped.
4. Copy everything back, compare hashes, delete the pod, and check that it is gone.

**Part 2, one whole run, about $2 to $5.** `stack-kick` at `g995-l95`, seed 1, alone on the chosen GPU, with its recorded and
final games. It counts as the first control run whatever its result.

This keeps the trial at one arm and one seed. Sharing a GPU is only tested briefly in part 1, so the first shared
pods of the rest are its long test: seeds 2 and 3 wait until seed 1's runs are done.

**Stop and report** if a check fails, the $10 is used up, the run projects past 18 hours, or its distance is outside 1,900 to
2,200, about four standard deviations from the 2x2's `stack-kick`. Then the user sees the result, speed, real cost per
run and the projection for the rest, and decides.

### From one Windows PC to many Linux pods

| | 2x2 | Here |
|---|---|---|
| Scheduler | One process runs all 12 runs in turn | The pod tool (below), as a job of TheaterPC's launcher, called the **controller** here. It holds the list of runs. Each pod gets its run or runs and knows nothing of the others |
| Start | Clone from a bundle | The same, on RunPod's Ubuntu 24.04 image: bundle, emulator, game data and start networks copied over ssh, then `run.sh` |
| Interruption | Resume from the last checkpoint, about every 7 minutes | The same on a live pod. If a pod is lost, a new one resumes from the last copy. At most 3 pods per run |
| Results | Stay on the disk | Copied every 30 minutes and at the end, each file checked by SHA-256. Only then is the pod deleted |
| End | Nothing | Delete through the API, then list the pods until it is gone. The billing record gives the run's cost |

Pods are on demand: RunPod says they can't be displaced by another customer. Hosts can still fail, or have
maintenance announced by email. Direct ssh needs a public address and port 22 open, since RunPod's
proxied ssh can't copy files.

### The pod tool: a task of its own, before the trial

Renting a pod, running a job on it and getting the results back isn't about Gunbird, so it is built as a shared tool with
its own branch, tests and review, and merged before the trial. It can be written while ZOE-172 is measured.

**Where:** `tools/pods/`, next to the PC launcher in `tools/pc/`, with its rules in `docs/pods.md`. `lib/gthrun` is the wrong
place: it is code that runs *inside* an experiment and is part of the results' fingerprint. This tool only decides where a
job runs. Like the rest of `tools/`, it uses Python's standard library only.

**What it is given:** a job list, one JSON file. Per job: a name, the files to copy in, the start and resume commands, the
folder to bring back, and the time it may take. For the whole list: what a pod must have, how many pods at
once, how many replacements per job, and the spending cap. A job here is one pod's work, so two runs on one GPU are one
job, and the tool never needs to know.

| Command | Does |
|---|---|
| `run <list>` | Starts pods, copies in, starts jobs, copies back every 30 minutes, resumes on a new pod if one is lost, deletes each pod once its files match their SHA-256, and confirms that it is gone. Started again, it carries on from its state files |
| `status <list>` | Jobs, pods, and money spent, from RunPod's billing record |
| `strays <list>` | Any pod on the account that the list doesn't expect. Needs only the read-only key, and is the hourly check under "Money" |

**The cap** is required, with no default. `run` starts no pod if the money spent, plus what the running pods may still
cost, plus the new pod's longest time, would pass it.

**Reused from the PC launcher:**

- *As it is:* `run` is itself a resumable launcher job, so it survives dropped connections and reboots on TheaterPC with no
  new code. It exits 0 only when every job's results are back and no pod is left.
- *As a pattern:* start and resume commands with a maximum number of resumes; a job's exit code written to a file by a small wrapper
  on the pod, so it survives a lost connection; numbered logs per attempt; the same status names.
- *Not shared:* `launcher.ps1` is PowerShell for one Windows PC, and `launch.py` speaks to it. Nothing there
  is worth turning into a common library for two users.

**Left out until something needs it:** other providers, network volumes, several GPUs per pod, choosing the cheapest GPU, a web
page, and more than one list at a time. The GPU choice by price stays in this experiment.

**Tests without an account,** in `tools/pods/tests`, run by CI on Linux and Windows. A small local server plays RunPod's API,
and stand-ins for `ssh` and `scp` use a local folder as the pod:

- the normal path, and two jobs at once;
- a pod that never starts, one lost midway, and one out of replacements;
- a copy that fails or has a wrong hash: the pod is not deleted;
- a delete that fails or doesn't take: it is repeated, and reported if the pod stays;
- `run` killed at every step and started again: no second pod for a job, and none forgotten;
- the cap: reached before a start, and while pods are running;
- no key in any log, state file, error message or command line.

What only the real service can show (its actual answers, ssh, the timers that delete a pod) is checked in part 1 of the
trial, on pods that cost cents.

**Linux changes needed:**

- `lib/gthrl/check.sh` and `lib/gthrun` refuse Linux today. They get a Linux CUDA venv with the same package versions, and a CI
  job on Ubuntu 24.04 with the test core, which costs nothing and proves the build before we pay.
- Thread counts are set by hand, because a container may report the whole host's CPUs. The memory guard
  gets an explicit cap for the same reason.
- The environments pass pictures through shared memory, which containers often limit to 64 MB. The first
  check on a pod measures it.
- TheaterPC does the copying because the Mac has too little free disk. Its launcher runs one job at a time, so
  **nothing else can be queued there while the controller runs**, though its GPU is idle.

### Money: what can stop a forgotten pod

1. The pod tool deletes a pod as soon as its results are checked.
2. Every pod has its own timer, at 1.5 times the projected time. When it ends, the container exits and RunPod
   deletes the pod (`terminateOnExit`, with restarts off).
3. RunPod stops the pod at a set time (`stopAt`), an hour after that. Pods have no volume, so a
   stopped one has nothing left to bill.
4. An hourly check from the Mac, with a read-only key, reports any pod that shouldn't be there.
5. **The credit is the hard limit.** It is prepaid, with auto-pay off. At $0 RunPod deletes pods without a network volume, and their
   data is lost, hence the 30-minute copies. The user adds $10 for the trial, and the rest only
   after the second approval. Credit isn't refundable.

RunPod's own spending limit doesn't help: it is a rate, $80 an hour by default, and is raised by payment tier. The
pod tool's own cap, set to the approved limit, refuses a new pod before that point.

### Security

| Key | Who holds it | Use |
|---|---|---|
| RunPod account | The user only. She creates it, adds credit and makes the keys | - |
| API key: pods read and write, billing read | A file on TheaterPC that only the worker account can read, put there by the user | The controller |
| API key, read only | The same on the Mac | The hourly check |
| ssh key made for this experiment | TheaterPC; pods get the public half | Copying and starting |

- Both API keys are revoked and the ssh key deleted at the end. No API, GitHub or other key of ours goes to a pod.
- RunPod puts a key of its own in every pod, and its scope isn't documented. The start script removes it from the
  run's environment, and no script prints its environment.
- Keys are read from files, never given as arguments. A check scans logs and results for keys and
  absolute paths before anything is committed.
- Pods are Secure Cloud only, which RunPod describes as T3/T4 data centers. Game data goes to the pod's own
  disk and is deleted with it. It is never in an image, template or shared volume, and never committed.

### When it stops

As in the 2x2: a failed load check, a loss or weight that isn't finite, or a fourth death of one run's trainer stops
that run and reports. Poor play stops nothing. No setting is dropped, added or retuned midway. The
rule isn't applied until all 24 runs have their 100 games.

### Optional second stage: the LSTM's memory

A separate yes or no, on `lstm-kick` at its winning setting. An LSTM trained on 100-step windows did much worse than one on 40
[[vezhnevets2017feudal#C5]], and ours uses 128. But in `gthrl` the window is also PPO's rollout length, so
changing one changes both. The fix is to cut a rollout into shorter windows, each starting from the state
stored when it was played:

| Arm | Rollout | Environments | Window | Compared with | Shows |
|---|---|---|---|---|---|
| Winner of stage 1 | 128 | 16 | 128 | - | - |
| `short` | 128 | 16 | 32 | the winner | A shorter window alone |
| `long-rollout` | 256 | 8 | 128 | the winner | A longer rollout alone, with half the environments |
| `long` | 256 | 8 | 256 | `long-rollout` | A longer window alone |
| `stacked` | 128 | 16 | 128 | the winner | 4 stacked frames into the LSTM |

Every update still uses 2,048 steps. `stacked` needs its own phase 1. For Q-learning, stacking frames into the LSTM didn't
help [[hausknecht2015deep#C10]], so it is the first to drop. That makes 12 runs, about $21 to $48 at the table's prices,
with its own plan change, rule and limit. **Recommended: decide after the results,** because the winning setting
may not exist.

### Assumptions

| Assumption | Here |
|---|---|
| [[andrychowicz2021matters#A1]], [[andrychowicz2021matters#A3]], [[andrychowicz2021matters#A4]] MuJoCo tasks, state vectors, small networks with continuous actions | **Broken on purpose:** one arcade shooter, images, a CNN, 36 discrete actions. Whether the claim carries over is the question |
| [[andrychowicz2021matters#A2]], [[andrychowicz2021matters#A8]], [[andrychowicz2021matters#A9]] on-policy data, the PPO loss, parallel environments stepped together | **Met,** with 2,048 steps per update as in the paper, but from 16 environments, not 256 |
| [[andrychowicz2021matters#A5]], [[andrychowicz2021matters#A6]], [[andrychowicz2021matters#A7]] 1M to 2M steps scored over all of training, the best of many random settings, the rest at a base setting | **Broken:** 10M steps scored at the end, and a small grid with everything else fixed |
| [[andrychowicz2021matters#A11]] trained from scratch | **Broken:** kickstarted from recorded play |
| [[burda2019exploration#A1]] Atari with sticky actions and an 18K-frame cap | **Partly:** sticky actions at 0.25, but another game and another cap |
| [[burda2019exploration#A3]] billions of frames from many copies | **Broken:** 40M frames from 16 |
| [[burda2019exploration#A4]] PPO with its Table 5 settings | **Partly:** PPO with the 2x2's settings and no exploration bonus; our lower gamma is 0.995, not 0.99 |
| [[schulman2017proximal#A1]] to [[schulman2017proximal#A6]] PPO's conditions | **Met,** as in the 2x2 |
| [[schmitt2018kickstarting#A1]], [[schmitt2018kickstarting#A2]] a trained teacher that can be queried anywhere; actor-critic with shared actions | **Partly** and **met,** as in the 2x2 |

The two networks also differ in phase 1 (0.5M steps against 1.5M), so `lstm_wins_low` and `lstm_wins_high` don't compare the
networks alone.

### Code and checks

`src/` adapts the 2x2's, which stays frozen: the scheduler for one pod's run or runs, the job lists for the pod tool, the
GPU choice, the critic refit, the rule and the report. The pod tool is a task of its own, and the Linux support goes into
`lib/` in commits of its own. This branch stands on the 2x2's, so that one must be merged
first.

In `src/checks/`, run first by `./run.sh` and `./run.sh --smoke`:

- `check_settings`: the 24 runs differ only in network, gamma, lambda and seed, and everything else equals the 2x2's.
- `check_gae` (Hypothesis): advantages and returns against a sum worked out term by term, at all four settings.
- `check_refit`: refitting changes the critic head and nothing else, bit for bit.
- `check_rule`: every outcome on and beside each boundary, the 3.6% by counting all arrangements, and the simulated table above.
- `check_jobs`: the job lists hold each of the 24 runs exactly once, pairs share a network and a seed, and the caps are the approved
  ones.
- `check_secrets`: planted keys and paths are found in results before they are committed.
- `check_replay` (needs the game, so not in the smoke): the recorded games replay exactly.
- Kept from the 2x2: distance, reward, actions, restart, spawned processes, and two runs at once giving the same weights
  as each alone.

No loss or gradient is new, so no finite-difference check applies.

**Smoke:** on the CPU with the test core, all 8 cells run tiny versions of every stage, one and two at once, with a killed
trainer, a resume from a copied folder, a memory-guard trip and a non-finite weight. The pod tool has its own tests. **On the 3080:** the CUDA checks and 300,000 steps of `g999-l98` on both
networks, alone and as a pair, with saving and resuming.

## Budget

**Wall clock: 3,000 minutes,** counted as time passing, not added up over pods:

| Item | Hours |
|---|---|
| Mac smoke, then the 3080: refits, checks, short runs | 3 |
| Trial, part 1 | 2 |
| Trial, part 2 | 7 to 10 |
| Seed 1's other 7 runs, then seeds 2 and 3 together | 17 to 31 |
| Results, copies, checks | 2 |
| **Total** | **31 to 48; budget 50** |

The user's decision after the trial isn't counted. If RunPod lacks pods, seeds 2 and 3 run one after the other and the projection is
reported first.

**Money** (RunPod's public prices, 2026-12-15; no price is for a reserved or interruptible pod, as it sells neither):

| Item | Expected | Limit |
|---|---|---|
| Trial | $4 to $7 | **$10** |
| The other 23 runs | $41 to $92, by setup | 1.3 times the trial's projection, **at most $120** |
| **Both** | **$45 to $99** | **$130** |

- The hours behind these numbers include 0.6 h of setup per pod and 0.4 h per run for its final games and copying.
- The factor of 1.3 covers failed runs and slow machines. If the projection is over $92, the plan goes back
  to the user.
- Disk costs $0.10 per GB a month, so under 1 cent an hour for 40 GB. Transfers are free. Billing is per second.

**Reproduction: none planned,** so its share is 0. It would cost as much again and be a new sample, not a repeat
(P8). The 3 seeds already repeat each cell. The approval should confirm this.

**Downloads: 110 GB, nearly all from the internet to the pods.** Each pod installs its packages, about 3.5 GB (our estimate), up to 31
times with one run per pod and spares, half that with two. Container images come on top; their size isn't on the pages
read. Our own machines download under 1 GB of packages. **This is over the 1 GB that needs the user's OK.**

**GPU:** needed for PPO. TheaterPC's GPU is needed for about 3 hours before the trial. During the rented runs only its
launcher is taken ("From one Windows PC to many Linux pods").

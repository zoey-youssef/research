---
id: 2026-12-24-long-run
title: long-run - what two Gunbird agents can do after 200M steps each
claims: []
assumptions: []
status: approved
gpu: yes
budget_wall_min: 4820
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrl, gthrun]
approved: Zoey 2026-12-24
---

# long-run - what two Gunbird agents can do after 200M steps each

**In short**

- **Question:** does this training get anywhere if it runs far longer? Our longest runs so far had 25M steps. These two get 200M each.
- **Two runs side by side on your PC,** with the same settings, from two different starting agents (`C-seed1` and `GLR-seed3` from `gunbird-gamma`). There is no comparison group, so the result says what happened, not why.
- **The agents now look about a minute ahead,** where they looked 13 seconds ahead. Only that way does a kill reach back through the fight. Their sense of how well a game is going has to be relearned for it, so each run first spends about 10 minutes on that alone, and the 200M steps count from there.
- **Two settings fall over the run, at different times:** the bonus for randomness between 40M and 90M, the learning rate between 90M and 150M. After that both stay where they are.
- **Time:** about 2.4 to 2.7 days of training, plus your pauses. No downloads, nothing rented.
- **You decide when to stop.** No result stops a run. Only faults do: broken numbers, memory, disk.
- **You can follow it** on a page with curves and two short videos per saved stage, 12 stages in all.
- **To play a game,** you double-click `pause` on the PC, and later `go on`. About 2 seconds of training are lost, and the practice games under way begin anew.
- **First comes a trial of about 90 minutes.** It tests the new reward, the longer look ahead, the lower randomness bonus, pausing, a killed run starting again by itself, and the alarms. It doesn't judge how well the agents play. If it passes, it simply goes on as the long run.
- **You don't have to do anything at the PC.** So a real restart of the PC and the two buttons from your own account stay untested. The alarms tell us if a run doesn't come back.

**What you decided on 2026-12-24**

| | Decided | Why |
|---|---|---|
| 1 | Look further ahead: discount 0.999, where it was 0.995 | At 0.995 a kill 30 s away counts 10%, at 0.999 it counts 64% |
| 2 | Randomness bonus: 0.003 until 40M, then falling to 0.001 at 90M, then held | It was 0.01, and the agents play more and more randomly under it |
| 3 | Learning rate: 0.0001 until 90M, then falling to 0.00001 at 150M, then held | A long stretch at full speed, a slow fall instead of a drop, and time left at the low rate. The two falls don't overlap, so a bend in the curves can be matched to one of them |
| 4 | The 200M steps count from the end of the critic's warm-up | The agents' critic was trained for the shorter look ahead |
| 5 | No clipping of the critic's error in the warm-up, clipping as today afterwards | Without it the critic is done in half the time |
| 6 | After outlasting the boss, no pay for scoring or for distance | Otherwise outlasting still pays, through stage 2 |
| 7 | A kill is recognised by a mark in the game's memory together with its points | Points alone mistake two destroyed parts for a kill, or miss a kill that comes with a medal |
| 8 | Start from the agents that the evidence favours | `C-seed1` and `GLR-seed3` brought the most games to the boss's last form. `GLR-seed3` also learned with the longer look ahead already |
| 9 | Run the trial, with the pass marks below | A fault found after two days costs two days |

## Hypothesis

**I expect longer full games, and I'm unsure about the boss.** This is a check on run length, so there is no result it must reach.

- **For a gain:** in all 18 gamma runs the score still rose at 20M steps. The kill now pays clearly more than outlasting. The agents may become less random.
- **Against it:** from 2M to 6M steps the last form was reached no more often. Without bombs the agents reach it in 0 of 300 games, before and after that training.
- **The strongest doubt so far** was that the agents barely feel a kill that is far away. The longer look ahead answers it: a kill 70 s ahead now counts 35%, not 0.5%.
- **What the longer look ahead costs:** the result of a game is harder to foresee. About half of what decides a practice game is luck that no critic can know at its first step ("The longer look ahead"). `gunbird-gamma` tried 0.999 with three runs of 20M steps against three, with the old reward and no practice at the boss. No clear difference showed, but that test was too small to rule one out.

No paper's claim is under test.

## Premises

- P1: In one study of 49 Atari games, most games kept improving with longer training, though some reached their best score within two days [[nair2015massively#C6]] (prior: that was another algorithm with far more machines, so it only makes a long run worth a look)
- P2: An entropy bonus is meant to keep a policy from settling too early [[mnih2016asynchronous#C8]] (prior: the paper states this without testing it, so how much bonus we need is open)
- P3: On simulated robots, no such bonus helped much except in one task of five [[andrychowicz2021matters#C28]] (prior: those agents saw no pictures and trained for 1 to 2M steps, so this is weak support for lowering it)
- P4: In one multi-task study, agents without an entropy term learned faster but finished lower, which its authors put down to too little late exploration [[teh2017distral#C4]], and early in OpenAI Five's training 0.01 did best with 0.001 close behind [[openai2019dota#C13]] (prior: both speak for lowering the bonus late and not to 0)
- P5: Ending the fall of the learning rate halfway was the best of four lengths in 19 Atari games: falling over the whole run left too little time at the low rate [[lyle2024normalization#C8]], which with normalised weights beat a constant rate [[lyle2024normalization#C6]] (prior: another algorithm than ours, from scratch and with normalisation, so it supports the shape and not our numbers)
- P6: Starting anywhere in a demonstration never solved the tasks of one study within its limit [[tao2024reverse#C3]], and in a maze it worked about as well as moving back from the end [[resnick2019backplay#C4]] (prior: mixed evidence. Practice over the whole fight is Zoey's decision)
- P7: A discount drops most of what happens more than about 1/(1 - discount) steps later [[schulman2016generalized#C6]] (prior: here that is 1,000 steps, or 67 s, where it was 200 steps, or 13 s)
- P8: Two groups of 5 runs with one setting can differ significantly [[henderson2018matters#C6]] (prior: so two runs show what can happen, not what usually happens)
- P9: The entropy of move and shot at the boss was 2.07 and 1.83 in `C-seed1` and `LR-seed1`, and 2.42 and 2.24 after 6M steps of practice, where 2.89 is pure chance (prior: measured on 2026-12-24)
- P10: `C-seed1` and `LR-seed1` reach the last form in 62 and 52 of the 300 games as sampled, in 82 and 58 with the likeliest move and shot, and in 0 and 0 without bombs. `GLR-seed3` reaches it in 60 as sampled (prior: measured on 2026-12-24)
- P11: A resumed run goes on with the same weights, optimizer and random state, but its games begin anew, because an emulator's state isn't saved (prior: how our trainer works, tested in boss-longer)
- P12: A constant rate was slightly weaker than the best exponential fall on a few Atari games [[donancio2025dynamic#C4]], and lowering the rate to 0 helped a little on 4 of 5 simulated robot tasks [[andrychowicz2021matters#C27]] and was needed for the best PPO reward in another study [[engstrom2020implementation#C2]] (prior: small studies of far shorter runs; none tests stopping at a tenth, which is our choice)
- P13: A skilled agent resumed with a longer horizon won more often [[openai2019dota#C12]] (prior: far larger and against itself, but the only test we know of lengthening the horizon in the middle of training)
- P14: On simulated robots a discount of 0.99 was reasonable everywhere, and performance depended heavily on it [[andrychowicz2021matters#C21]] (prior: this speaks against going far beyond 0.99 without a test, which is why the trial has a mark for the critic)
- P15: Clipping the critic's error hurt at every threshold tried on simulated robots [[andrychowicz2021matters#C16]] (prior: our own measurement agrees for the warm-up; for the main training Zoey keeps it)

## Success criteria

No claim is tested, so there are no verdict lines, and no number decides for Zoey. Fixed now are the trial's pass marks, how the curves are read, and what each outcome leads to.

### The trial: the critic's warm-up and the first 4M steps

The runs keep training while the marks are checked. If all are met, they simply go on. If code or settings change, both start again from the beginning.

| | Must hold | If it doesn't |
|---|---|---|
| **Reward** | The pay of every finished game, worked out again from the log, matches: a kill pays the bonus, outlasting pays 0, and nothing is paid for distance or scoring after it. At least 20 kills and 5 outlasted games per run, or it counts as untested. Every step of 10,000 points or more without the memory's mark, and every mark without the points that no outlasted boss explains, is counted, each kind by itself, and its games are listed | Fix and start again |
| **Critic, full games** | Over the steps from 3M to 4M it explains at least 80% of the variance of the returns in full games | One more trial at discount 0.998 |
| **Critic, late-start games** | Over the same steps it explains at least 10% in games that start at the boss. This only finds a broken critic | Look for a fault first: a lower discount wouldn't mend a broken critic |
| **Randomness falls** | In both runs the entropy of move and shot over 3.5M to 4M is at least 0.05 below that of the warm-up, when the policy doesn't train yet | One more trial at 0.001. If that fails too, ask Zoey |
| **No collapse** | In both runs it stays at 1.0 or more, as if choosing among about 3 of 18 moves, and no single action takes over half of the steps | Back to 0.01, and ask Zoey |
| **Pause and kill** | One pause and going on, both over ssh; one killed trainer; and the launcher killed with everything below it, after which its own start path brings the run back. Weights, optimizer and random state are loaded bit for bit. Each start notes what ended the one before it: a pause may lose at most 1 iteration (2 s), a kill at most 100 (3.5 min). No iteration is missing from the log or in it twice | Fix and repeat |
| **Time log** | At least 99% of iterations have their processor and card times, and both runs together make at least 1,600 steps a second | Find the cause first |
| **Memory** | Measured: at most 9 GB on the card and 24 GB of RAM at every look. Growth from 1M to 4M, carried on to 200M, must stay under the same limits, but only growth clearly above the noise counts (below) | Fix the leak |
| **Alarms** | Each link of the page's chain is cut once on purpose, and each time a message arrives within the time given below | Fix and repeat |

**How memory growth is read.** The scheduler looks once a minute. For the growth, a look counts only with both runs there and none started in the last 5 minutes, since a new process hasn't filled its memory yet. At least 24 such looks are needed, or the mark is missed as untested. They are split into 8 parts in order, and a line is fitted through the parts' means. Only the lower end of the slope's one-sided 99.5% range is carried on to 200M.

- On made-up looks of steady memory with a noise of up to 0.2 GB, at most 2 of 100 trials fail, where a plain line failed about 4 of 10.
- A leak of 0.1 GB per 1M steps is found in at least 9 of 10 trials with a noise of 0.05 GB, one of 0.2 GB with a noise of 0.1 GB. The real noise on the PC's card isn't known yet.
- A smaller leak can pass the trial. Then the limits catch it during the run: at 9 GB on the card or 24 GB of RAM both runs pause, with a message.

- **A restart hides a leak,** because a new process begins with little memory again. In the review's made-up trials a single restart at 2M hid every leak, even one of 1 GB per 1M steps; with all restarts before 1M every leak was found. A lasting step of 0.1 to 0.3 GB, as when a program is opened on the PC, looks like a leak in 64 to 197 of 200 trials.

**The trial's order follows from that:**

1. The pause, the killed trainer and the kill of everything all happen before 0.7M steps of the main training. That leaves about 20 minutes, the warm-up included.
2. From then until 4M nothing is restarted, and nothing is opened or closed on the PC. If a restart happens anyway, the memory mark counts as untested, whatever it says.
3. The links of the page's chain are cut only on the Mac or in the copying, so that nothing on the PC restarts.
4. If the memory mark is missed, we first look for one lasting step in the log before looking for a leak.
5. Nobody resumes the job by hand while the PC's launcher has it.

**If the trial can't be judged,** by an error in the judging or because a run stopped before 4M, that counts as not passed and a message says so. What still trains goes on meanwhile.

After loading, the card may round differently than in a run that never stopped. On made-up data the weights may differ by at most 0.0001, as in `boss-longer`. Games in progress are always lost.

### How to read the curves

One snapshot is a weak measure: neighbouring ones differed by up to 19 of 300 games. So each stage uses **four snapshots, 1M steps apart**.

- In `boss-longer`, snapshots of one run spread by 8.0 games of 300 (standard deviation, from ten snapshots). A mean of four then spreads by about 4.0.
- **Between two stages of one run, a change under 11 of 300 games (4 points) can be luck.** A true change of 16 games (5 points) would be seen in about 4 of 5 cases.
- With 12 stages and several curves, some change of that size will turn up by chance. **Only one that lasts for three stages counts as a trend here.**
- Greedy games and games without bombs are fewer, so there about 22 games (7 points) are needed. Without bombs the start is 0, and 6 of 300 would already be more than luck.
- The first 5M steps can dip, as in earlier runs. Nothing is read from them.

### What each outcome would make us do

| At the end, or when Zoey stops | What we would propose |
|---|---|
| Both runs reach the last form more often, also in wins they never practised on | Go on from the last checkpoints if the curves still rise. Otherwise the next boss |
| The boss is killed in full games | Look at stage 2 and how far games get. Repeat with new seeds before calling it reliable |
| Gains only on practised places | It learned those places by heart. More starting places before more steps |
| Gains only with bombs | It learned to bomb better, not to dodge. Work on dodging apart |
| Full games get further, the boss stays the same | Length helps the way there. The boss needs another change |
| One run gains, the other doesn't | Not settled. A third run before building on it |
| **Both flat** | **This recipe doesn't lack steps, up to 200M.** No longer run of it. The probes choose the next test: if ship or bullets can't be read from the last layer, the network. If they can, a better teacher |
| Both get worse | Go back to the best stage. Look at the randomness, dead units and the critic's error to find when it began |
| Randomness collapses | Show Zoey, with the choice to go back to an earlier stage with a higher bonus |

### Tolerances

The reproduction plays the starting agents' 600 sampled games again, which is exact on one machine. The training isn't reproduced: that would be another 2.7 days and a new sample.

- tolerance reach[start-C-seed1]: 0
- tolerance reach[start-GLR-seed3]: 0

## Method

### What changes from boss-longer

| | Until now | Here | |
|---|---|---|---|
| Length | 6M steps | 200M (200,001,536) | Decided |
| Discount | 0.995 | 0.999 | Decided |
| Steps in which only the critic trains | 0.5M, inside the run | 0.5M before it, at learning rate 0.001 and without clipping its error | Decided |
| Learning rate | Held at 0.0001 | 0.0001 until 90M, falling to 0.00001 at 150M, then held | Decided |
| Entropy bonus | 0.01 | 0.003 until 40M, falling to 0.001 at 90M, then held | Decided |
| Outlasting the boss | Pays the stage bonus | Pays nothing | Decided |
| Distance and scoring after outlasting | Paid | Not paid for the rest of that game | Decided |
| A kill | 10,000 points in one step, in the 12 s before the clear | 10,000 points or more in one step with the boss up, and the memory's mark in that step or the next | Decided |

**Unchanged:** the network, 16 games at once, half of them practice drawn evenly over the whole fight, rollouts of 128 steps at lambda 0.95, and the rest of the reward. A pull toward the starting agent fades out over the policy's first 1M steps. Bombs get no penalty, no formula and no counter.

### The reward

- **Why distance matters so much:** a full game earns about 23 from distance, and the stage bonus is 10. Practice games that outlasted the boss earned another 6 to 9 from distance.
- **Why scoring too:** while the stage moves, every scoring step pays 0.1 without a limit. A hundred such steps in stage 2 would pay as much as the kill's bonus.
- **What remains after outlasting** is only the cost of lost ships and of the game over.
- **A kill in memory:** the word at 0x7908 of the work memory changes exactly one frame after a kill's 10,000 points. We found it by comparing the memory in 449 recorded games. What the word means in the game we don't know. Only the reward reads it, never the agent.
- **Checked before any training,** on those games: the rule is right on 219 of 221 kills, on all 87 outlasted bosses and on all 141 lost fights. It counts the kill that came with a medal (12,000 points), the one 12.8 s before the clear, and doesn't count the two boss parts destroyed at once. In the two kills it can miss, the last ship died within 3 frames of the kill. The game was over without a clear, so there was nothing to pay. (`analysis/kill_sign.py`)
- The rule we had before, points alone under 12,000, would have missed one of the 13 recorded wins.
- **Gunbird's first boss only.** On stage 2 the sign was right on the four kills in Zoey's recordings, with no outlasted fight to test it on. Where a later boss has no recorded kill, its clear pays as it does today, and the results say so.

### The longer look ahead

- **What the parts are worth now,** on stored fights: at the start of the boss fight a kill is worth 9.7 to the agent and outlasting 2.1. At 0.995 both were worth 0.8, so the agent couldn't tell them apart until about 30 s before the end. With 60 s to go it is 15.0 against 0.1.
- **A kill's 10 outweighs one lost ship (1) from about 155 s before the clear.** At 0.995 that was 31 s. Fights last 88 to 122 s, so now it does so for the whole fight.
- **Only the critic carries this.** Rollouts are 128 steps long, 8.5 s, and at lambda 0.95 what happens after more than a second or two reaches the policy only through what the critic says. If the critic is wrong about the fight's end, the longer look ahead is worth nothing. So it has a mark of its own in the trial.
- **How long the warm-up must be** was measured on stored games of `C-seed1`, `LR-seed1` and `GLR-seed3`, each on its own, by the variance explained in full and late games together, none of which the fit had seen:

| Last layer trained for | With clipping, rate 0.0001 (as before) | Without clipping, rate 0.001 |
|---|---|---|
| 0.25M steps | 64%, 56% and 6% | 71%, 65% and 68% |
| 0.5M steps | 67%, 60% and 59% | 72%, 64% and 68% |
| 1M steps | 71%, 63% and not measured | 72%, 66% and not measured |

- `GLR-seed3`'s critic starts on the wrong scale, so it gains most from the new warm-up. 0.5M steps are enough for it too: at 0.63M, where its stored games end, it is at 69%.

- **In games that start at the boss** much less can be known. The best a last layer fitted on such games reaches is 48 to 50% at 0.995, 39 to 41% at 0.998 and 35 to 37% at 0.999, on the 926 and 935 games of `C-seed1` and `LR-seed1` that it was cross-checked on. On a second set of 142 and 141 games it was lower: 41 and 44%, 32 and 35%, 28 and 31%. A small network on the same features gets 52 to 57% at 0.999, measured on the first set only. What is left is luck: the same saved moment, played again, ends differently. So advantages there are noisy at any of the three, and somewhat more so at 0.999.
- **What the warm-up reaches in late-start games,** after its real 0.5M steps, on games it wasn't trained on. The intervals draw whole games:

| Critic | Games | As it comes | After the warm-up |
|---|---|---|---|
| `C-seed1` | 815 new ones | 17% (12 to 20%) | **23% (18 to 27%)** |
| `C-seed1` | 84, first set | 20% (1 to 29%) | 25% (5 to 34%) |
| `C-seed1` | both together | 17% (12 to 20%) | 23% (19 to 27%) |
| `GLR-seed3` | 750 new ones | -105% (-133 to -85%) | **27% (23 to 30%)** |

- **Three smaller sets, scored over all steps in place of whole games,** gave less: `C-seed1` 9% on 142 games, `LR-seed1` 18% on 141, `GLR-seed3` 20% on 162. Sets that small move by ten points and more, so the big ones count. `LR-seed1` was also scored on a first set of 87 games, after 1M steps: 21% (6 to 28%). That is every set we scored.
- **What the two critic marks can and can't show.** In full games `C-seed1`'s critic explains 76% before the warm-up and 92% after it, and `GLR-seed3`'s below 0% and 97%. So the 80% tells a warmed critic from one that isn't. In late-start games 10% is well under what both reach, so a miss means a fault. **But it doesn't show that the critic has learned the boss fight at 0.999:** `C-seed1` has 17% there without any warm-up. We report that score with its chance range at the trial's end and at every stage, beside the warm-up's 23% and 27%, without a pass or fail.
- **The warm-up can't change how the agent plays.** Policy and critic share every layer up to the last 256 units. In the warm-up only the critic's own last layer trains. All weights that the policy uses are hashed after every iteration, and the run stops if one bit differs.
- **One gradient limit for both.** The shared limit of 0.5 is already passed all the time (about 1.7 in `boss-longer`), and the critic's last layer alone reaches 1.7 to 3.8 at 0.999. So the critic can take a larger part of each update from the policy. We keep the limit, and log both norms and how far the policy moves (KL per update). In `boss-longer` that was 0.0026 and 0.0038.
- **Clipping the critic's error** stays on in the main training (Zoey's choice). At its rate of 0.0001 it makes little difference: 67% against 69%, and 60% against 61%.

### The starting agents

All five candidates come from `gunbird-gamma`, 20M steps each. The three GLR agents learned at discount 0.999. Each played the same 300 places near the end of the fight:

| | Last form, of 300 | Full games that reach the boss with all ships, of 100 | Boss points in full games |
|---|---|---|---|
| **`C-seed1`** | **62** | 90 | 27,800 |
| **`GLR-seed3`** | **60** | 79 | 25,800 |
| `LR-seed1` | 52 | 82 | 27,700 |
| `GLR-seed2` | 49 | 13 | 24,600 |
| `GLR-seed1` | 47 | 87 | 28,800 |

- **The choice: `C-seed1` and `GLR-seed3`.** They are the best two at the boss and good on the way there. `GLR-seed3` is the best of three GLR agents (60, 49 and 47), so part of its 60 may be luck. About 11 games of 300 can be luck, so `LR-seed1` and `GLR-seed3` can't be told apart by the first column alone.
- **Zoey's hunch was that the agents trained at 0.999 are already warmed toward the right values.** On the same stored games it is right before the warm-up and hardly matters after it:

| How much of the returns at 0.999 the critic explains | Full games | Late-start games |
|---|---|---|
| `C-seed1`, `LR-seed1`, as they come | 77%, 74% | 23%, 21% |
| GLR agents, once their values are rescaled | 91 to 93% | 27 to 28% |
| `C-seed1`, `LR-seed1`, last layer trained anew | 94%, 93% | 27%, 23% |
| GLR agents, last layer trained anew | 95% | 28 to 30% |

- The late-start column rests on few games of `C-seed1` and `LR-seed1` (171), so its differences can be luck. On the 899 games above `C-seed1` has 17% as it comes, not 23%.
- As they come, the GLR critics expect far too much: 27 on average in full games, where 4 comes, with twice the real spread. They learned the older reward. So they need the warm-up too.
- **What one of each kind can and can't show:** if `GLR-seed3` does better, it may be because it learned at 0.999, or just because it is another agent. Two runs can't tell.
- `C-seed1` trains with seed 1, `GLR-seed3` with seed 2. Each is pulled toward itself while the pull lasts.

### The two schedules

```mermaid
xychart-beta
    title "Share of the starting value, over the policy's 200M steps"
    x-axis "Million steps" 0 --> 200
    y-axis "Share" 0 --> 1
    line "Learning rate" [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.68, 0.46, 0.32, 0.22, 0.15, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]
    line "Randomness bonus" [1, 1, 1, 1, 1, 0.8, 0.64, 0.52, 0.41, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33, 0.33]
```

- **Both falls are exponential:** the same percentage every step. The learning rate is at 0.000032 at 120M, the bonus at 0.0017 at 65M.
- **Why a learning rate that falls, and ends early:** P5 and P12. In the one study that compares lengths, ending the fall halfway did best. Ours ends at three quarters. The numbers themselves are choices.
- **A run continued past 200M** stays at the last values.
- **What the KB holds on the bonus:** no test of its size for PPO on a pixel game (three searches: "entropy bonus coefficient PPO", "lower entropy coefficient exploration collapse", "entropy bonus Atari A3C exploration premature convergence"). Papers mostly use 0.01, and one PPO agent for Montezuma's Revenge used 0.001 ([[burda2019exploration]]). So 0.003 falling to 0.001 is a choice and not a finding.
- **For lowering the bonus:** randomness rose in both agents during practice. Always taking the likeliest move and shot brought the older starting agents from 62 to 82 and from 52 to 58 games.
- **Against it:** that second gain is small, so randomness hides little skill. With less of it, an agent may stop trying new things (P4), settle on one habit for the rest of the run, or drop bombs altogether.
- **Not shown:** that the bonus causes the randomness.
- **Logged in every iteration:** the entropy of move and shot, that of "bomb or not", and the share of the commonest action.

### What is measured

Stages at **5M, 10M, 20M, and then every 20M up to 200M** of the policy's training: 12 stages, plus the starting agents. A stage at 40M means the snapshots at 37M, 38M, 39M and 40M. The Mac plays the games while the PC trains.

| Per run and stage | Games | Shows |
|---|---|---|
| Full games | 100, 25 per snapshot | How far, boss reached, killed, outlasted |
| The 300 places, as sampled | 1,200, 300 per snapshot | The main curve |
| The same, likeliest move and shot, bombs as sampled | 300, 75 per snapshot | Whether randomness hides skill |
| The same, without bombs | 300, 75 per snapshot | Dodging |
| Places in the three wins no practice starts from | 100, 25 per snapshot | Learned the fight, or the places? |

- **Why the last row:** practice always starts from the same 77 points in ten wins, and the 300 places come from those wins too. Over 200M steps an agent could learn them by heart.
- At 100M and 200M the last snapshot also plays the 1,052 late places, for kills.
- **Video:** the full game with seed 1000 from each stage's last snapshot. The seed is fixed, so no game is picked for looking good.

**Probes: what each layer knows.** A small linear read-out is fitted on each layer's output: the input picture, the three convolution stages and the 256 units.

- It looks for the ship's position, the boss's presence and position, and bullets near the ship.
- The truth comes from the game's memory and its sprite list. The agent never sees either.
- All stages use the same stored frames, split by game into fitting and testing. The untrained network and the starting agents come first, before the run.
- Which sprites are bullets was looked up by eye on 65 pictures of the fight: the orange balls (codes 3597 to 3617). An older table also listed sparks on the damaged boss as bullets. Missiles aren't counted.
- The frames come from 60 games of the starting agents, half of them begun at the boss.
- A probe shows that something can be read there, not that the agent uses it.

### Pausing, restarts and faults

- **Pause:** `pause.cmd` writes a file. Both runs save and leave the card within about 10 s, and a small program waits. `go-on.cmd` removes the file. A restart during a pause stays paused.
- Asking the supervisor in chat does the same. We test both files over ssh; from Zoey's own account they are untested.
- **Restarts and Windows updates:** the launcher that already runs our jobs starts the run again by itself, from the last checkpoint. Zoey can also put updates off in Windows' settings, but doesn't have to. **A real restart of the PC isn't tested with this program,** only killed processes and the launcher's own start path; the results say so.
- **Never two programs over the same runs:** the training's program writes down who it is. If another is started while it still lives, cut off from its launcher or by hand, the new one ends it first; its runs save and leave.
- **Faults:** a number that isn't finite stops that run only, with the last good checkpoint kept. Too much memory, or under 20 GB free on D:, pauses both. Every fault sends a message.
- Pauses are marked on the curves. After each one the short games end first, so the full games look shorter for a while.

### The page, and what tells us when it is silent

```mermaid
flowchart LR
  T[PC: runs write status and curves every minute] --> C[Mac: a script copies them every 10 min]
  T --> S[PC: snapshots]
  S --> G[Mac: plays the games, makes videos]
  C --> P[Page, updated every hour]
  G --> P
  H[Short session, every hour: publishes the files] --> P
  C --> W[Watch job on the Mac, every 3 min]
  G --> W
  P --> W
  W --> M[Message to the supervisor]
```

- **From the first day:** progress, speed, reward by part, both entropies, length of full games, kills in practice, and the stages as they come in.
- **Alarms:** no new training data for 45 min unless paused, no page update for 2.5 h, or a snapshot or a stage's games more than 2 h late.
- **Alarms for randomness,** added during the run on 2026-12-24, after the trial: for each run, as means over its last 0.5M steps. An early word when the entropy of move and shot is under 1.2. "Collapsed" when it is under 1.0 or one action takes over half of the steps, which are the trial's limits. Repeated every 12 h. They only send a message and never stop a run.
- **Alarms for standing still:** a pause made by a fault, or a run that stopped, is reported at once by the PC, again after an hour, and then every 12 h. A pause that Zoey asked for is mentioned after a day, then every 12 h.
- **How long a message takes:** up to 7 min once a limit is passed: 3 until the next look, 3 until the watch job sees the alarm, 1 to deliver it. A fault that the PC itself reports takes up to 17 min, because the logs are copied every 10. Both ran once for real on 2026-12-24, with a stand-in for the PC: 8 min from the PC's note to the message.
- **If the watch job itself dies,** the page still shows how old its data is, worked out in the reader's browser, in red after 3 h.
- **Why so strict:** the 4M check of `boss-longer` failed because one script never answered. So every script here is a file, not a typed command line, and is tested on a case where it must say yes.
- **No open session is needed.** The watch job that already runs on the Mac starts the copying, the games and the building of the page. Every hour it also starts a very short Claude session that does one thing: it publishes the files that are ready and notes the time. The alarm for the page reads that note, so a session that fails shows up. **The note is the session's own word:** a script can't read the private page. It only checks that the version noted is a new one. If a session noted an update that didn't happen, only the age shown on the page would tell.
- **The Mac stays awake** by a small process (`caffeinate`) that starts and stops with the chain. A closed lid or an empty battery still stops the Mac's side: no copies, no games, no page, and no alarms either. The training itself doesn't need the Mac. What was missed is caught up when the Mac is back.
- The Mac's games run from a checkout of their own at the final commit, so work on the branch can't stop them.
- The page is private.

### Time, memory and disk

- **Time log:** `lib/gthrl` already writes processor and card times for every iteration, always on. Measured cost: about 0.5% with two runs. Nothing has to be built for this gate, only checked in the trial. The Mac's games and probes get their own time per batch.
- **Card:** each run is capped at 3.5 GB, and both with the desktop must stay under 9 GB. **RAM:** the guard stops at 24 GB.
- **D: had 616 GB free on 2026-12-24.** The two runs need about 3 GB: about 1.2 GB of logs, 1 GB of snapshots, and a full checkpoint per stage, so that a run can go back to any of them.

### Code

**Reused from `boss-longer`:** the trainer, learner, scheduler, starting places, test games, last-form finder, memory guard and most checks. Videos come from `lib/gthrl`.

**New or changed:**

1. The reward's rules after outlasting, and the kill rule.
2. The two schedules, the critic's warm-up before the count begins, and the critic's score in full and late games.
3. Pause and go on. A cancelled job can't be resumed today.
4. Status without reading whole logs. Today every log is read again each minute, and the largest that is read will reach about 150 MB per run (all logs together about 600 MB).
5. The stop at twice the planned time becomes a pause with a message, and pauses don't count as time. The early check at 4M goes away. A number that isn't finite stops one run, where today it stops both.
6. New starting places from the three wins no practice starts from. Greedy and no-bomb games, which so far were scripts outside the repo. The probes, the page and the alarms.

**Checks that can fail,** in `src/checks/`: the reward on made-up fights and on the stored games above; both schedules at the start, at each bend, at the end, past it and after a resume; the policy's weights through the warm-up; the critic's score by hand; with every change switched off, `boss-longer`'s weights bit for bit; the entropy parts add up to the whole; pause, kill and restart at any iteration; two of the training's programs at once; the trial's marks, each missed by a made-up run with one thing wrong; an error while judging; a planted signal is found by the probes, and shuffled labels aren't. The device checks also run on the PC's card before the trial.

**Order:** build and review, starting agents' games and probes, trial, then the long run.

### If boss-imitation helps first

That plan waits for approval. If its agents get further, they could become the starting agents. Then:

- The two starting files and the pull's target change, and their games and probes are played again (about 45 min on the Mac).
- P9, P10, the trial's comparison and the tolerances refer to the new agents.
- That test trains five networks per agent, each without two of the ten wins. One more would have to be trained on all of them, so its 300 places would no longer be unseen.
- Zoey sees the changed plan before the start. Once the long run has begun, the agents aren't exchanged.

### What it can't show

- Why something changed: several settings differ from `boss-longer`, and there is no comparison group.
- What usually happens: there are two runs, from two agents.
- Anything about other characters than Marion or other games.

## Budget

**4,820 minutes: 4,800 for the run and 20 for the reproduction. No downloads, nothing rented.**

| Item | Minutes | Basis |
|---|---|---|
| Smokes and trials on the Mac while building | 90 | Guess, more new parts than in `boss-longer` |
| TheaterPC: smoke, device checks, shake-down | 30 | Measured: 9 and 11 |
| Training, the trial's 4M steps included | 3,890 | 401M steps at 1,717 a second, 2.7 days, the critic's warm-up included. `boss-longer` ran at about 1,950, which gives 2.4 days |
| A second trial, if the discount or the bonus must change | 90 | 9M steps at the same speed |
| The Mac's games after the training ends | 120 | The last stage, and the late places |
| Margin | 580 | About 15% of the training |
| **The run's share** | **4,800** | |
| **Reproduction:** 600 games in a fresh clone, on the Mac | **20** | Measured: 13, and setup |

- **The Mac's games** take about 90 min per stage, 18 h in all, spread over the training. Stages from 20M on are 5.7 to 6.5 h apart, so the Mac keeps up. They use six processes and no graphics.
- **Pauses aren't counted.** At twice the run's share the runs pause and I ask.
- **GPU:** TheaterPC's RTX 3080 for the whole training. Nothing else of ours can use it meanwhile.

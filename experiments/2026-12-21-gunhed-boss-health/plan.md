---
id: 2026-12-21-gunhed-boss-health
title: gunhed-boss-health - does the search for a boss's health work on a second game, and what does a new game cost
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 165
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrun]
approved: Zoey 2026-12-21
---

# gunhed-boss-health - does the search for a boss's health work on a second game, and what does a new game cost

The [Gunbird experiment](../2026-12-21-gunbird-boss-health/plan.md) looks for the first boss's health in
that game's memory. This one runs the same search on Gunhed (PC Engine, Compile), a game with another console,
developer and engine. It answers two questions: is the health there, and how much work was it to find? The second answer
says whether we can do this for any game when we need it.

It trains nothing, needs no GPU and downloads nothing.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternative |
|---|---|---|
| How the scripted player survives | **The invincibility byte the harness already documents.** Fights run to the end without interruption | Only top up lives, as a game without a known byte would need. I believe Gunhed sends a lost ship back to a checkpoint, which would restart the fight; that isn't checked. The run measures it either way |
| Later bosses | **Try the finished readout on Areas 2 to 4, and report it.** It doesn't affect the outcome | Leave them out: saves about 5 minutes |

## Hypothesis

The health of Area 1's boss is one number in work RAM, or a few (one per part). It falls when shots land and at no
other time, and the boss dies when it runs out. The search written for Gunbird finds it with new settings and no
change to its code.

We expect to find it: the PC Engine has only 8 KB of work RAM, so there is far less to search than Gunbird's 128 KB.
The likeliest complications are a boss with several parts, and an invincible ship that hurts the boss by touching it.

No claim in the knowledge base is about this, so none is tested (queries: "boss health from game memory RAM",
"finding game variables in emulator memory", "same method on a second game").

## Premises

- P1: All of Gunhed's work RAM, 8 KB, can be read after every frame, and changed by editing a savestate (prior: the harness's Gunhed test does both)
- P2: The same savestate and the same inputs give the same game on one emulator build (prior: the harness's benchmark reloaded a Gunhed state and matched the original for 600 frames, and its whole-game test pins every event)
- P3: Every arm of a comparison must still start from the same loaded state (prior: on Gunbird, saving and loading alone changed how games ended)
- P4: The byte `mode` turns 0x80 when an area's boss is beaten, and `stage` goes up about 440 frames later (prior: the harness checked it over a whole game of nine areas)
- P5: Writing 0xff to 0x1310 makes the ship invincible, and shooting with random moves then beats Area 1's boss (prior: the harness's whole-game test plays that way to the ending)
- P6: Area 1's boss enters at the same frame in every game, because the screen scrolls by itself (prior: a belief from how such games work, checked in step 1 before anything rests on it)
- P7: Gunhed's bosses show no health bar (prior: a frame of one boss from the user's recording shows none; which area it is from isn't known, so step 1 looks at Area 1's)
- P8: A signal that agrees well with progress can still be exploited once an agent is trained on it, so this experiment can show that the health is readable, not that it is a safe reward [[pan2022effects#C8]]

## Success criteria

No claim is tested, so there are no verdict lines. The rules below are fixed now, and `results.md` records the
outcomes they give.

**The readout** *(amended)* is what the search hands over: a set of counters, one per part of the boss, each marked core or turret, with a fixed way to read them.
**Full** is its highest value in a fight; "share left" is the value divided by full. If the game counts damage
upwards, the readout is turned round first. It is frozen before any held-out fight is opened.

### Amendment, 2026-12-21: the Gunbird plan's changes, and what Gunhed turned out to be

**This waits for Zoey's OK, and the full run doesn't start before it.** No seed of any set below had been played for the search, and none of her
recordings opened, when it was written. The facts come from other seeds (300 and up), played while the settings were written. Changed passages are
marked "(amended)". The hypothesis, the five bars' numbers, their tolerances and the 165 minutes stay.

**1. The shared code is now the reviewed one,** `src/bosshealth` of the Gunbird experiment at `b1a46b4`, copied into this `src/` unchanged. With it come
the three amendments Zoey approved for Gunbird, whose text applies here too:
- each counter is followed as a part of its own, **core** or **turret**, with no limit on their number;
- a part that leaves is never damage, and a kill needs the part's points;
- "emptied" looks at the core only;
- a sixth bar, `leaving_counted`;
- the search's own numbers: savestates every 3 s, 3 windows, 2 of 3 states, up to 600 turret tests and 40 core tests.

**2. What the game does** (Zoey's hints of 2026-12-21, checked):

| Fact | What was seen | What changes |
|---|---|---|
| Area 1's boss leaves | After 5,503 frames (92 s) it flies off, and the area ends as after a kill. Never shot, it left 11 ships, 20 bombs and about 150,000 points. A kill pays 50,000. With a part destroyed first, leaving paid nothing | `mode` turning 0x80 doesn't mean the boss was beaten (P4 is wrong), so the defeat is defined anew below |
| Mini-bosses halt the scroll | One in Area 1, one in Area 2, one in Area 4. The next fight comes a fixed time after they end, however long they took | P6 is wrong: Area 1's boss comes at another frame in every game. Its fight is found by a byte that gives the phase of a fight |
| Others that leave | None up to Area 4, each left alone for 200 s | Reported by the run |
| A lost ship | The game goes back to a checkpoint, and the fight starts again | As the plan guessed. Invincibility stays |
| Random player | It killed the boss in about 3 games of 9, and in the others it left | More seeds are played to get four wins |
| Invincible ship | The byte is a timer and must be refilled. Touching Area 2's mini-boss hurts it | If touching Area 1's boss hurts it too, that is damage without shots, and can fail `falls_without_shots` or `leaving_counted` |

**3. What changes in the criteria and the method**

| | Before | Now | Why |
|---|---|---|---|
| The defeat | `mode` turns 0x80 | The game pays for the boss, about 400 frames before that, and the boss didn't leave | A boss that left isn't beaten. Without the 400 frames, less of the fight is an explosion in which nothing can be hit |
| A win | A defeat | The same, so a game whose boss left is replaced by the next unused seed | |
| `leaving_counted` | Not there | The 8 held-out wins played without shots: in how many any damage is counted after the first second. Bar: **0**, tolerance 0 | Gunbird's sixth bar |
| `kills_sooner` | The health is changed | Every part in the fight is changed, and later ones as they join. A boss that leaves counts as not beaten | Gunbird's amendment |
| Limit of a change test | 12,000 frames | 6,000 | The boss is gone after 5,503 |
| Windows | The sweeper's moves, from the 8 won fights | Each game's own moves, from the won and the lost fights | What the shared code does. It is harder for `falls_with_shots`, since the random player often misses |
| Score | As stored | Read as a number, and it stands still while a boss leaves | Else the bonus for leaving would look like points for a kill |
| Repeatable | As in the rule | The same rule. It can now give "repeatable with work" at best | The search needed an adapter beside settings: no single byte says at the end whether the boss was killed or left |
| Mini-bosses | Not covered | Reported: which ones halt the scroll, whether they leave, whether the boss's readout works on the first one, and a search of its own there | Zoey asked |

**For reward work, whatever the outcome:** a term that pays for lives or score would teach an agent to leave this boss alone for 92 s. One that pays only for damage
wouldn't. An agent paid for both faces a trade-off that it can exploit.

### Measures, all on held-out fights

The bars are the Gunbird plan's. What differs is where the fights come from.

| Metric | What it is | Bar |
|---|---|---|
| `kills_sooner` | Of 16 savestates (8 won fights, at one third and two thirds of each), how many reach the boss's defeat at least 300 frames (5 s) sooner when the health is set to 1 than when it is lowered by 1 | at least 13 |
| `falls_without_shots` | Share of the windows without shots in which the readout falls | at most 0.02 |
| `falls_with_shots` | Share of the same windows, with shots, in which it falls | at least 0.5 |
| `wins_emptied` | Of the 8 won fights, how many have at most 5% of the core *(amended)* left at the readout's last fall before the defeat | at least 7 |
| `losses_not_emptied` | Of the 8 lost fights, how many have more than 5% of the core *(amended)* left 300 frames before GAME OVER | all 8 |
| `leaving_counted` *(amended)* | The 8 won fights, played from the boss's entrance without shots for 6,000 frames: in how many any damage is counted after the first second | 0 |

Changes from Gunbird, with the reasons:
- **The defeat** *(amended)* is the moment the game pays for the boss, unless the boss left.
- **Eight lost fights, not three,** because scripted ones cost nothing. They are read 300 frames before GAME OVER, in case the
  game clears the boss's memory as the last ship goes.
- **Short fights:** if the median search fight lasts under 45 s, the savestates for `kills_sooner` are taken at one sixth and
  one third instead. Otherwise too little of the fight would be left to end 5 s sooner. This is settled before the freeze.

### Is the health there? First match wins

| Outcome | When | What follows |
|---|---|---|
| **found** | All six bars are met *(amended)* | Propose mapping it in the harness |
| **partly** | `kills_sooner` and `falls_without_shots` are met, another bar isn't | It is real damage, but not the whole fight. Report which stretches it covers, and run the picture test |
| **not found** | Otherwise, or the search leaves no candidate | Run the picture test |

### Is it repeatable? First match wins

| Outcome | When |
|---|---|
| **repeatable as it is** | The health is found, and Gunbird's search code ran unchanged, with only settings and a scripted player added |
| **repeatable with work** | The health is found or partly found, but the search needed new or changed code. `results.md` lists each change and why |
| **not shown** | The health isn't found |

Two games can show that the method isn't tied to one of them. They can't show that it works on every game.

### The picture test (only after "partly" or "not found")

The signal and the bars are the Gunbird plan's, with this experiment's fights:

| Metric | What it is | Bar |
|---|---|---|
| `pixel_rate_without_shots` | The signal's rise in windows without shots, divided by its rise in the same windows with shots | at most 0.2 |
| `pixel_losses_below` | Of the 8 lost fights, how many end below the lowest total among the 8 held-out wins | all 8 |
| `pixel_longest_flat_s` | The longest stretch without a rise in a held-out win, median over the 8, in seconds | at most 15 |

**Usable** if all three bars are met, otherwise **not usable**. The second bar is easier here than on Gunbird, since the lost
fights are cut short and even a clock could pass it. The first bar is the one a clock fails.

- tolerance kills_sooner: 1
- tolerance falls_without_shots: 0.01
- tolerance falls_with_shots: 0.02
- tolerance wins_emptied: 0
- tolerance losses_not_emptied: 0
- tolerance leaving_counted: 0
- tolerance pixel_rate_without_shots: 0.02
- tolerance pixel_losses_below: 0
- tolerance pixel_longest_flat_s: 1

The emulator is deterministic, so a rerun should give the same numbers.

## Method

*(amended)* The steps are the shared code's. Where a number below differs from "Amendment" above, the amendment holds.

### Where the fights come from

No recorded Gunhed win is known, so a scripted player makes the fights. Every game starts from the reset and plays all of
Area 1, so the ship reaches the boss with whatever weapon it picked up on the way.

| Set | Games | Player | Used for |
|---|---|---|---|
| Search | seeds 0 to 4 | Sweeper, invincible | Finding the readout |
| Held-out wins | seeds 100 to 107 | Four sweeper, four random; invincible | `kills_sooner`, `wins_emptied`, both window measures |
| Held-out losses | seeds 200 to 207 | Random. On the last ship, invincibility goes off: in four games as the boss enters, in four after two thirds of the median search fight | `losses_not_emptied` |
| The user's play | Her 5 recordings, 43,144 frames (12 minutes) | Human | Reported only |

- **Sweeper:** holds the shot and moves left and right along the bottom edge, turning at seeded times. It should cross under the
  boss often, and stays away from it.
- **Random:** holds the shot and takes a seeded random direction every 80 frames, as in the harness's whole-game test. Neither
  player uses bombs.
- **A replaced game:** a "win" with no defeat in 30,000 frames, and a "loss" that wins or lasts under 600 frames, are replaced
  by the next unused seed (108 on, 208 on). Every replacement is reported.

**How a held-out test works without human wins.** The held-out games use seeds the search never saw, so the moves, the ship's
weapon and the boss's own play differ. Half the wins also come from a player the search never saw. The strongest measure, `kills_sooner`,
changes the number and watches the boss, so it doesn't depend on who plays.

**The user's recordings.** The brief expected none, but five exist. One shows a boss late on; whether she beat it isn't known
without replaying it. They are opened after the freeze, and the readout is reported on any boss fight they hold. They don't count
towards the outcome, because we can't say in advance how many fights there are.

**Files, all already on the Mac.** The ROM is the existing `~/roms/Gunhed (Japan) (En).pce` (SHA-1 `0107d93ff5d1...`). The emulator
is the PC Engine build the recordings name (SHA-256 `6be4b0cd6a6d...`), in the harness checkout's `data/cores`. The harness now
pins a newer build, which its docs say emulates the same but refuses older recordings. The run stops if either file differs.

### Reusing the Gunbird code

- *(amended)* The search, the change test, the freeze and the rule are **a copy of `src/bosshealth` of `2026-12-21-gunbird-boss-health` at `b1a46b4`**,
  the commit its task file names under `## Code review clean`. The copy sits in this `src/`, so the results' fingerprint covers it.
- `src/` pins git's tree id of that folder (`b14f87d2d4d9...`), and the run stops if the copy differs. This branch needs no rebase onto Gunbird's.
- The run doesn't wait for Gunbird's result, only for its clean code review. If Gunbird's run then leads to a fix in that code, the pin moves
  and this experiment is rerun.
- New here: Gunhed's settings, an adapter around the emulator *(amended)*, the two scripted players, and the timing log. A fault in the shared code is fixed on Gunbird's
  branch. A change that only Gunhed needs goes in this `src/` and counts against "repeatable as it is".

### Steps

**1. Look at the game (search set only).** The five search games are played to the end of Area 1. Then:
- *No health bar:* frames of the boss fight are looked at. If Area 1's boss shows a bar, the experiment stops and reports.
- *When the boss enters:* read from the frames, and expected at the same frame in all five games. If it isn't, a byte
  that marks the fight is chosen on the search set.
- *Does the fight end by itself?* One fight runs 10,000 frames without shots. If the boss leaves on its own, that time is
  reported, and every change test ends before it.
- *What does losing a ship do?* One fight runs without invincibility and with lives topped up, to see whether it goes on or
  starts again. This says what a game without a known invincibility byte would need.

**2. Search.** Savestates are cut every 5 s of each search fight. Each is played twice for 4 s with the sweeper's moves, once
with the shot held and once without. The first second is ignored. Every byte, and every 16-bit and 32-bit value in both byte orders, is followed.
The rules for keeping an address are Gunbird's:
- it falls in at least 5 windows with shots, from at least 3 of the 5 fights;
- it falls in at most 2% of the windows without shots;
- it never rises in a fight, except at one of at most 3 refills.

A counter that only rises is searched the same way. Two settings may change here, and only on the search set: windows grow to
8 s if the sweeper hits in under 70% of them, and Gunbird's one wider pass is allowed if nothing survives.

**3. Change it and see.** Up to 40 surviving addresses are tested from 3 search-set savestates: set to 1, does the defeat come at least
300 frames sooner than after lowering it by 1? The sweeper plays on, invincible, until the defeat or 12,000 frames. If the median search fight is longer than
that, the limit becomes its length and fewer addresses are tested, so the total stays the same. Addresses that pass are combined into the readout.

**4. Held-out test.** The readout is written to a file with its hash. Then the held-out games are played and the five measures
computed. The windows start from savestates of all 8 won fights and use the sweeper's moves. Three more arms are reported: health unchanged,
doubled, and set to 1 with no shots fired.

**5. The user's recordings** are replayed, and the readout reported on any boss fight.

**6. Later bosses** (reported). Two search games play on to the end of Area 4. Where the readout doesn't follow a boss, steps 2 and 3 are rerun once, on Area 2's.

**7. The picture test,** if the rule calls for it, as in the Gunbird plan, with the score and the ship and bomb counts masked.

### What a new game costs

This is measured as the work happens, not recalled afterwards. A log in `runs/` gets a line with the time at the start and end of each
piece of work, and `results.md` reports:

| Reported | How |
|---|---|
| Working time from the first Gunhed setting to the frozen readout | From the log, split into settings, player, looking at frames, and fixing |
| Computing time for the same stretch | From the run's own timers |
| Settings that had to be given | Listed, each marked: already in the harness, from a cheat file, or found here |
| New code | Lines in `src/` that aren't settings, and any change to the shared code |

**The head start Gunhed had.** The harness already maps its score, lives, stage, game over and the end of a boss, and documents the
invincibility byte. A game with none of that needs it first, and `results.md` says so beside the time.

### Rules kept

- Memory is read to measure, and later perhaps to reward. It is never something the agent sees.
- No ROM, savestate, memory dump, frame or recording is committed. Frames for looking at go to `figures/local/`, which git
  ignores. The recordings are only read.
- This maps nothing in the harness. That is a separate task after the result.

### If Gunhed turns out not to suit

It looks suitable: a frame of one of its bosses shows no bar, and its savestates load and replay. If step 1 shows otherwise, the run
stops and the user decides. The next best is **Truxton on the Mega Drive** (Toaplan): another console and developer again,
with stages, lives and an invincibility byte already mapped. Zanac shares Gunhed's developer, and Battle Garegga and the two
Thunder Force games have no memory map yet.

### Code and checks

The harness is built from the local checkout at `0f82e32`, the commit `lib/gthrl` pins and Gunbird uses, with packages already
cached. Each finished game, window and changed game is saved, so a stopped run resumes.

Checks in `src/checks/`, run before anything else:
- `check_shared`: the shared folder has the pinned tree id, and a changed copy is refused.
- `check_search` (Hypothesis): Gunbird's made-up game, set up like Gunhed (8 KB, low byte first). The search must keep exactly the
  real health values, and report "not found" when there are none.
- `check_players` (Hypothesis): the same seed gives the same moves; the arm without shots has the same directions and never a shot
  or a bomb; no player presses Start or Select.
- `check_rule` (table): each row of the three rules, and values just either side of each bar.
- `check_split`: no held-out seed can be played, and no recording opened, before the readout's hash is written.
- `check_windows` (needs the ROM, so only the local smoke and the full run do it): both arms start from equal memory; two loads with
  the same inputs match; a written value reads back; the invincible ship survives a stretch that kills it without the byte.

**Smoke:** in CI, every step runs on the made-up game, with no ROM and no harness, including a replaced game, a run that hits its
frame limit and a resume. With the ROM present, it also runs two real windows and one changed game.

**Seeds:** the ones in the table above, all recorded in `results.json`. Hypothesis's examples are fixed.

## Budget

**165 minutes in all: 110 for the run, with its smokes and one repeat after a fix, and 55 for the reproduction.** No downloads and
no GPU: the emulator runs on the CPU.

| Step | Emulated frames | Minutes | Basis |
|---|---|---|---|
| Build the harness and the environment | | 10 | Guess, the same as Gunbird's |
| Play Area 1, 21 games | about 570,000 | 3 | One such game took about 27,000 frames (measured) |
| Windows with and without shots | about 150,000 | 2 | Guess: the length of a fight isn't known |
| Changing up to 40 addresses, 3 states, 2 arms | at most 2.9M | 12 | Upper limit |
| Held-out changes, 16 states, 5 arms | at most 960,000 | 4 | Upper limit |
| The recordings, and step 1's two test fights | about 70,000 | 1 | Recordings counted, the rest guessed |
| Later bosses | at most 1M | 5 | Areas 2 to 4 measured on one game, the second search guessed |
| Picture test, if it runs | about 150,000 | 15 | Guess, the same as Gunbird's |

- **Total:** about 52 minutes for one full run, in one process. *(amended)* The mini-boss's search adds at most 8 minutes and the shared code's turret tests 4. Shorter
  change tests and smaller later searches save about as much. The run stops at 220 minutes.
- **Speed, measured earlier:** the harness's whole-game test plays about 330,000 frames of Gunhed in 80 s, or 4,100 a second. Its
  benchmark gives 4,060. Running beside the Gunbird experiment would slow both, so this run starts after that one ends.
- **Memory:** a Gunhed process peaked at 62 MB (measured). The cap is 4 GB, far under the 16 GB limit.
- **Disk:** about 0.4 GB (guess): 216 MB for the harness build (measured on an earlier one), a small environment, and savestates
  of 81 KB each (measured). The Mac had 6.5 GB free on 2026-12-21, and Gunbird's run plans for 0.5 GB. The run refuses to start with less
  than 4 GB free, which keeps the 3 GB limit. The reproduction needs the same again, after the first run's build is deleted if space is short.
- **Downloads are 0:** the harness, emulator and packages are all on the Mac. If a package isn't cached, the run stops and says which.
- **Not in these numbers:** the time to write the code and settings. It is the thing being measured, and is reported in `results.md`.

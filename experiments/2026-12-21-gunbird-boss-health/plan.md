---
id: 2026-12-21-gunbird-boss-health
title: gunbird-boss-health - can the first boss's health be read from Gunbird's memory, and if not, does the picture show the damage
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 240
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrun]
approved: Zoey 2026-12-21
---

# gunbird-boss-health - can the first boss's health be read from Gunbird's memory, and if not, does the picture show the damage

Every trained agent stops at Gunbird's first boss, and nothing we measure shows how close it came to
winning. This experiment looks for the boss's health in the game's memory, and tests what it finds on
fights the search never saw. If there is no such number, it tests whether the picture shows the damage.

It is the check named in [the reward page](../../kb/questions/game-general-reward.md) ("Open questions";
"Progress at a boss", option (a)). It trains nothing, needs no GPU and downloads nothing.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternative |
|---|---|---|
| When the picture test runs | **Only if the health isn't found, or only partly** | Always: about 15 more minutes of computing, and more code. It would show how good a picture signal is for games whose memory we can't map |
| Later bosses | **Try the finished readout on them, and report it.** It doesn't affect the outcome | Leave them out: saves about 10 minutes |

## Hypothesis

The boss's health is one number in work RAM, or a few (one per part or phase). It falls when shots land
and at no other time, and the boss dies when it runs out.

We expect to find it. Arcade shooters of this kind normally keep a hit counter per enemy, and all of this
game's work RAM can be read and changed. The likeliest complication is a boss with several parts or
phases, each with its own counter.

No claim in the knowledge base is about this, so none is tested (queries: "boss health from game memory
RAM", "finding game variables in emulator memory", "RAM state annotation Atari objects memory
addresses").

## Premises

- P1: All of Gunbird's work RAM, 128 KB, can be read after every frame, and changed by editing a savestate (prior: the harness documents it and its tests rely on it, and the power-up report changed the shot's level this way)
- P2: The same savestate and the same inputs give the same game on the pinned emulator build (prior: the harness tests it for this game, and all 16 recordings replayed with no desync)
- P3: Saving and loading can by itself change how a game goes on, so every arm of a comparison must start from the same loaded state (prior: measured in the power-up report, where 29 of 100 games ended differently)
- P4: The byte at 0x27d is non-zero from the boss's warning to the next stage, and `stage` goes up a few hundred frames after the boss dies (prior: the byte was checked on recordings of all five characters, the stage count on a whole game of 14 bosses)
- P5: The agent and the user's Marion recordings meet the same first boss (prior: both start from the same reset, and the boss enters at frame 2,325 in all 16 recordings)
- P6: The lives byte can be topped up to keep a game going without disturbing the fight (prior: the harness's whole-game test does so through all 14 bosses)
- P7: A signal that agrees well with progress can still be exploited once an agent is trained on it, so this experiment can show that the health is readable, not that it is a safe reward [[pan2022effects#C8]]

## Success criteria

No claim is tested, so there are no verdict lines. The rules below are fixed now, and `results.md` records
the outcome they give.

### Amendment, 2026-12-21: turrets that leave

Zoey asked for this after approving the plan (task file, "Change requested by Zoey"): *"\"The plan sums at most 8\" <- this
is likely not enough. We also need to take into account that if the player survives for long enough without killing all the
turrets, the turrets detach and roll out of frame and the boss continues"*. The first code review added to it. Zoey approved it on
2026-12-21. No search had run and no held-out recording had been opened
when it was written. What changed is marked "(amended)".

| | Before | Now |
|---|---|---|
| Counters in the readout | At most 8, summed | No limit, and each is followed as a part of its own |
| Kinds of part | One | **Core:** setting it to 1 brings the stage clear sooner, and it was destroyed in every search-set win. **Turret:** any other part |
| A part that leaves | Not covered: it would have looked like damage | Never counted as damage, and no longer something to destroy |
| "Emptied" | The whole sum at 5% or less | The core at 5% or less, since the boss can be beaten with turrets alive or gone |
| Passing the change test | From 3 savestates, without saying how many must pass | 2 of 3, from savestates just before the address's first fall |
| Bars | Five | The same five with the same numbers, and a sixth, `leaving_counted` |
| Budget | 180 minutes | 240 minutes |

### Amendment 2, 2026-12-21: a kill and a departure

The second code review showed on made-up games that amendment 1 told them apart badly. Zoey approved it on
2026-12-21, except that only turrets may leave (amendment 3). Still no search has run and no held-out recording has been opened. The hypothesis, the other bars and
the budget of 240 minutes stay. Changed passages are marked "(amendment 2)".

| | Amendment 1 | Now | Why |
|---|---|---|---|
| The core | Gone for good after a fall larger than the usual hit | It never leaves: every fall is damage | One big hit, such as a bomb, could turn a right answer into "not found" |
| A turret's last fall | A kill if no larger than a hit | A kill only if the part's points come with it | A turret leaving with little health left counted as a kill |
| Marker for leaving | Looked for on every part | Turrets only, and the frame each turret leaves at is reported | An unrelated byte could make the core "gone" |
| `leaving_counted` | Fails a game above 5% damage | Fails a game with any damage | Next to a large core, a whole small turret is under 5% |

### Amendment 3, 2026-12-21: any part may leave

Zoey on amendment 2: *"turrets aren't the only thing that can leave"*. A whole boss may fly off if it isn't shot. **This waits for
her OK, and the full run doesn't start before it.** Still no search has run and no held-out recording has been opened. The bars, the
tolerances and the 240 minutes stay, as does the rest of amendment 2. Changed passages are marked "(amendment 3)".

| | Amendment 2 | Now | Why |
|---|---|---|---|
| Who can leave | Turrets | Any part, the core and so the whole boss included | A boss may fly off |
| The core's fall to 0 | Always damage | Damage only if its points come, as for a turret | Its points come with a kill, not with a departure |
| A big hit on the core that doesn't empty it | Damage | The same | A bomb must not look like a departure |
| Marker for leaving | Turrets only, chosen by its values | Any part, and it must also pass a shooting test | An unrelated byte must not make a part "gone" |
| A core that left | Couldn't happen | The health it left with still counts as left | It wasn't beaten, so a lost fight must not look won |
| Reported | The frame each turret leaves at, without shots | Every departure in every fight followed, with its frame, the health left and what showed it | |

**The readout** (amended) is what the search hands over: a set of counters, one per part of the boss, each marked core or
turret, with a fixed way to read them. A counter that counts damage upwards is turned round first. The readout is frozen
before any held-out fight is opened. At any moment each part is in one of four states:

| State | When | Its damage | Its health left |
|---|---|---|---|
| Not there yet | Its counter hasn't shown its starting value in this fight | 0 | Its starting value |
| In the fight | From then on | What its hits took | What its counter holds |
| Destroyed (amendments 2 and 3) | A hit brought it to 0, and its points came with it | What its hits took | 0 |
| Gone, any part (amendment 3) | It left with health remaining | What its hits took before it left | For a core, what it left with. Any other part is out of the count |

- **Starting value:** the counter's most common value just before its first hit, on the search set.
- **The last fall of a part (amendments 2 and 3):** the turret test shows how many points a part pays when it is destroyed, and how
  soon. A fall to 0 with those points is a kill, whatever its size. One without them is the part leaving, and that fall isn't
  damage. Points from another part in the same moment can still hide a departure. If a part's points aren't known, a fall to 0 is a
  kill only if it is no larger than the largest hit seen at least twice on the search set. So a bomb that kills a core whose points
  aren't known would read as leaving; `results.md` names such parts.
- **Reported (amendments 2 and 3):** every departure, how many parts left with no more health than one such hit, and how many falls
  were larger than one.
- **If the counter just stops** when a part leaves, a marker tells: the byte nearest the counter that keeps one value from the
  part's first hit to its last, and has another after it is destroyed and at the end of a fight without shots. It is chosen on the
  search set. A part without one stays "in the fight", and `results.md` names it.
- **A byte that has nothing to do with leaving must not serve as marker (amendment 3).** Two safeguards:
  - *Before it is used:* in up to 3 search-set fights without shots, shots are fired for 8 s just before the byte changes, and for
    8 s from 1 s after. The shots before must hit the part in at least 2 fights, and those after must never hit it. Otherwise the next
    nearest byte is tried, at most 5 for a part. If none passes, the part has no marker.
  - *In every fight:* if the counter still stands when the marker changes, and the next thing it does is fall by a usual hit, the part
    never left. It is back in the fight, nothing its hits took is lost, and its marker is ignored for the rest of that fight.
- **Damage done** is the damage of all parts, divided by all their starting values. A reward would pay for this. A part
  leaving never adds to it.
- **Share left** is the core's health left, divided by that plus the core's damage. If the search finds no core, all parts
  count. A core that left keeps the health it left with (amendment 3).

### Measures, all on held-out fights

| Metric | What it is | Bar |
|---|---|---|
| `kills_sooner` | Of 16 savestates (8 won fights, at one third and two thirds of each), how many reach the stage clear at least 300 frames (5 s) sooner when the health is set to 1 than when it is lowered by 1. *(amended)* Every part in the fight is changed, core and turrets, and every later part as it appears | at least 13 |
| `falls_without_shots` | Share of the windows without shots in which damage is counted *(amended)* | at most 0.02 |
| `falls_with_shots` | Share of the same windows, with the user's shots, in which damage is counted *(amended)* | at least 0.5 |
| `wins_emptied` | Of the 8 won fights, how many have a share left of at most 5% at the core's last damage before the stage clear *(amended)* | at least 7 |
| `losses_not_emptied` | Of the 3 fights not won, how many have a share left above 5% at the end *(amended)* | all 3 |
| `leaving_counted` *(amended)* | The 8 won fights, each played from the boss's entrance without shots for up to 8,000 frames, with lives topped up: in how many any damage is counted after the first second *(amendment 2)* | 0 |

Lowering by 1 is the control because any change can send the game down another path. It makes the same kind
of change with almost no damage.

**Why each bar still means something when turrets leave (amended):**
- `kills_sooner`: leaving on time helps only the control, whose turrets live long enough to leave. That makes the bar
  harder to meet, not easier. If the stage ran on a timer alone, both arms would clear together and the bar would fail.
- `falls_without_shots` and `falls_with_shots` count damage, which a leaving part doesn't add to.
- `wins_emptied` looks at the core only, so turrets that left, or were still there when the boss died, can't meet or fail it.
- `losses_not_emptied` looks at the core only, so turrets rolling away don't make a lost fight look nearly won. A core that
  hasn't appeared yet counts in full, and one that left counts with what it had (amendment 3).
- `leaving_counted` tests the new case directly: with no shots fired, parts leave and no damage may be counted. The
  first second is left out, since shots already in the air may still land. `results.md`
  says how many parts left in these games. If none did, this bar says nothing about leaving, and `results.md` says that too.

### The rule, first match wins

| Outcome | When | What follows |
|---|---|---|
| **found** | All six bars are met (amended) | Propose mapping it in the harness, then a training run with the page's boss term: paid once for each new lowest share of full health |
| **partly** | `kills_sooner` and `falls_without_shots` are met, another bar isn't | It is real damage, but not the whole fight. Report which stretches it covers, run the picture test, and let the user choose |
| **not found** | Otherwise, or the search leaves no candidate | Run the picture test. The page's advice then stands: start training games late in a recorded win |

### The picture test (only after "partly" or "not found")

**Rising towards the win isn't enough.** Any running total rises, and so does a clock. So the signal must
also stay still when no shots land, and must tell lost fights from won ones. A clock can't: two of the three
fights not won lasted 93 and 99 s, and the wins took 92 to 126 s.

| Metric | What it is | Bar |
|---|---|---|
| `pixel_rate_without_shots` | The signal's rise in windows without shots, divided by its rise in the same windows with shots | at most 0.2 |
| `pixel_losses_below` | Of the 3 fights not won, how many end below the lowest total among the 8 held-out wins | all 3 |
| `pixel_longest_flat_s` | The longest stretch without a rise in a held-out win, median over the 8, in seconds | at most 15 |

**Usable** if all three bars are met, otherwise **not usable**. Two simple totals are reported beside it: time
since the boss entered, and points made since then. The points are a serious rival: 42,600 to 50,800 in the 13 wins
(the kill's own points included), against 24,200, 38,000 and 37,000 in the three fights not won.

- tolerance kills_sooner: 1
- tolerance falls_without_shots: 0.01
- tolerance falls_with_shots: 0.02
- tolerance wins_emptied: 0
- tolerance losses_not_emptied: 0
- tolerance leaving_counted: 0
- tolerance pixel_rate_without_shots: 0.02
- tolerance pixel_losses_below: 0
- tolerance pixel_longest_flat_s: 1

The emulator is deterministic, so a rerun should give the same numbers. The tolerances only leave room for
one window or one state.

**What this can't show.** There are 8 held-out wins and 3 fights not won, all by one player with one
character. That is enough to confirm an address, because changing it is a direct test. It is thin evidence for
the picture signal, which has no such test.

## Method

### Data, all already on the Mac

| Source | What it holds | Used for |
|---|---|---|
| `~/gth-recordings/gunbird-marion`, the 16 recordings of the gamma set | 16 fights with the first boss: 13 won, 3 not (two game overs, one stopped early); 6 with the second boss, 4 won | Search and held-out test |
| `~/gth-inbox/verified/gunbird`, the older recordings | 30 boss entrances and 29 stage clears over several stages, all five characters | Later bosses |
| Recorded agent games: 18 from the 2x2 and its continuation, 24 from the 25M run (one may be in both) | About 5,000 frames each; no evaluated agent has beaten the boss | How much health agents leave |

- The counts come from the two demo sets' manifests, read for this plan. No game was replayed for it.
- **Search set:** the first five wins by date (88658, 90068, 90491, 31818, 88184). **Held out:** the other eight
  wins (89547, 90168, 90595, 91209, 90956, 93936, 97374, 1745) and the three fights not won (89507, 20499, 5263).
- **The gamma runs' games** aren't used. On the Mac there are only tables and traces of chosen values, not recordings that can be replayed.
- The 100-game evaluations of the 25M run could be replayed too, but that needs the old training environment. The
  42 recorded games need only the emulator.
- The ROM is the existing `~/roms/gunbird.zip`, and the emulator is the FBNeo build the recordings name (SHA-256
  `96c12480f645...`, the one now in the harness's data folder). The run stops if either differs.

### Steps

**1. Replay and cut.** Each recording is replayed from its start state, comparing memory with its stored checks.
Savestates are cut every 3 s of each fight (amended from 5 s, which left 2 s of every 5 unwatched: a turret could live and die
there). By the fights' lengths that is about 175 in the search set.

**2. Search.** Each savestate is played twice for 4 s from the same loaded state:
- *with shots:* the user's own inputs;
- *without:* the same inputs with shot and bomb removed.

The first second is ignored, since shots already in the air may still land. A window is dropped if the ship is hit
in either arm. Every byte, 16-bit word and 32-bit long of work RAM is followed. An address stays if:
- it falls in at least 3 windows with shots, from at least 3 of the 5 fights (amended from 5 windows: a turret may live
  through only one window a fight);
- it falls in at most 2% of the windows without shots, not counting windows where it is emptied in a single fall (amended:
  that is what a part leaving looks like);
- while the boss is up, it never rises except at one of at most 3 refills a fight (a new phase).

The mirror image, a damage counter that only rises, is searched the same way. The score and its copies will pass as
such a counter; the next step removes them.

**3. Change it and see (amended).** The surviving addresses, most frequent falls first, are changed in savestates cut just
before the address's first fall in a fight, so the game has filled it in. One savestate comes from each of 3 search-set fights.
In each, the address is set to 1 (a damage counter: to one below its value at the kill), and against that lowered by 1.
- *Turret test:* does the part die at the next hit? The score must be the same in both arms until the address falls, and within
  1 s after that be higher in the arm set to 1, because the part's points come at once. Up to 600 addresses are tested:
  a short-lived turret falls in few windows, so it comes late in the list.
- *Core test:* does the stage clear come at least 300 frames sooner? It is run on every address that passes the turret test, and
  on the first 40 that fail it. A turret that soaks up shots can pass it too, so a core must also have been destroyed in every
  search-set win (amendment 2: by a fall that is a kill as defined above).
- *Passing* means at least 2 of the 3 states. An address with fewer than 2 savestates where it holds 3 or more is **untested**,
  not failed.
- *Copies:* one kept for display fails both tests. One that runs exactly like a part already found is left out. The score itself isn't
  tested.
- *Frame limit:* the core tests stop at 4.5M frames for the first boss and 1.5M for the second. (Amendment 2: the turret tests
  stop at 1.0M and 0.5M.)
- *What may be missing is reported:* the addresses left untested and why, and gaps where the parts found sit at a regular
  spacing in memory, as records in a table do.

**3b. Watch them leave (amended).** Each search-set win is played from the boss's entrance without shots, for up to 8,000 frames
with lives topped up. This shows what each counter and the 64 bytes on either side do when a part leaves. The hit sizes, starting
values and markers come from this and from the search-set fights, and are frozen with the addresses.

- *How the game is driven:* the user's recorded inputs. When they run out, the shot is tapped (3 frames on, 3 off)
  and the fight's directions repeat. Lives are topped up at each loss. A run stops at the stage clear or after 8,000 frames.
- *If the address moves between games* (the boss's record may sit in another slot), the readout may find the record by
  a fixed marker beside it. This is allowed only if the marker is chosen on the search set. (Amended: this isn't built. The run
  reports that the addresses differ between fights, and the outcome is "not found".)
- *If nothing survives,* one wider pass is allowed: windows of 8 s, and at most 10% of the windows without shots. After
  that the outcome is "not found".

**4. Held-out test.** The readout is written to a file with its hash. Then the held-out fights are opened and the six
measures computed (amended). Beside the two arms of `kills_sooner`, three are reported, not judged: health unchanged, health
doubled (the fight should last longer), and health set to 1 with no shots fired (does the boss die unaided?).

**5. What agents leave.** The lowest share left in each of the 42 agent games that reaches the boss. (Amended: the damage done is reported beside it.) If all games
leave about the same, the number won't help tell them apart, and `results.md` says so.

**6. Later bosses** (reported). The readout is read on the 4 second-boss wins and the older recordings. Where it doesn't
follow the fight, steps 2 and 3 are rerun on the second boss: 2 wins to search, 2 to test.

**7. The picture test,** if the rule calls for it. It uses the core's own frames with the panel that shows score and lives
masked. The signal is a running total of two things:
- *hit flashes:* patches that change brightness sharply and change back within 3 frames;
- *lasting changes:* parts of the boss that look different a second later and stay so, such as a part destroyed or a new phase.
  (Amended: averages over half seconds are compared, so that the 4 s windows and the whole fights use the same signal.)

Thresholds and the weight between the two are set on the search set, then frozen. That Gunbird's boss flashes when hit is
a guess, looked at first.

### Does it carry over to later bosses and other games?

This is our expectation. Step 6 tests the first row only.

| Where | Expectation | Cost |
|---|---|---|
| Later Gunbird bosses | The same layout, perhaps at another address: games usually store all enemies in one kind of record | In this budget for the second boss. For another one, about 10 minutes of computing (guess) |
| Other arcade games on FBNeo | The method carries over: it needs readable memory, a savestate in the fight, and a way to know the boss died. No recorded win is needed if lives can be topped up: the harness's test beats all 14 Gunbird bosses with random moves that way | About 20 to 40 minutes of computing per game (guess), once the game's lives and stage are mapped |
| Consoles and other emulator cores | Likely, but that a savestate holds the memory unchanged was checked on FBNeo only | The same, plus that check |
| Bosses without a health number (timed, or beaten by destroying parts) | It fails, or finds one counter per part | The picture signal, or no boss term |

The search code takes the game's addresses and inputs as settings, so another game needs new settings, not new code.

### Rules kept

- Memory is read to measure, and later perhaps to reward. It is never something the agent sees.
- No ROM, savestate, memory dump, frame or recording is committed. Addresses, counts and plots of numbers are. Frames
  for looking at go to `figures/local/`, which git ignores.
- The recordings are only read.
- This changes no reward and maps nothing in the harness. Both are separate tasks after the result.

### Code and checks

The code goes in `src/`, on the harness at `0f82e32` (the commit `lib/gthrl` pins), built from the local checkout with
Rust packages already cached. The environment is small (numpy, gymnasium, maturin and what they need) and has no PyTorch.
Each finished recording, window and changed game is saved, so a stopped run resumes.

Checks in `src/checks/`, run before anything else:
- `check_search` (Hypothesis): a made-up game's memory holds a health value, its display copy, a score, timers, a shot
  counter and a boss with three parts. *(amended)* Some made-up bosses have 12 parts, or
  are filled in late, or have turrets that leave on time, with the counter cleared or left standing. Leaving must add no damage. The search and the change test must keep exactly the real health values, in
  every width and byte order, and must report "not found" when there is none.
- `check_rule` (table): each row of both rules, and values just either side of each bar.
- `check_split`: no held-out recording can be opened before the readout's hash is written.
- `check_windows` (needs the ROM, so only the local smoke and the full run do it): the two arms hold equal memory at the
  start; two loads of one state with the same inputs give the same memory throughout; a value written to a savestate
  reads back. Savestates whose game then differs from the recording (P3) are counted and still used, since both arms share them.

**Smoke:** in CI, every step runs on the made-up game, with no ROM and no harness, including a dropped window, a run that
hits its frame cap and a resume. With the ROM present, it also runs two real windows and one changed game.

**Seeds:** nothing is random except Hypothesis's examples, which are fixed. `seeds` is `[0]`.

## Budget

**240 minutes in all (amended from 180): 130 for the run with its smokes, and 110 for the reproduction.** No
downloads and no GPU: the emulator runs on the CPU.

| Step | Emulated frames | Minutes | Basis |
|---|---|---|---|
| Build the harness and the environment | | 10 | Guess, from `lib/gthrl`'s note of about 10 minutes with PyTorch |
| Replay the 16 recordings and 42 agent games | about 400,000 | 4 | Frames counted, speed measured |
| Windows with and without shots (amended) | about 270,000 | 5 | Counted from the fights' lengths; time for loading states is a guess |
| Core tests on the first boss (amended) | at most 4.5M | 38 | The frame limit. The first plan's 17 minutes left out the wider pass; without a limit, review 1 worked out about 80 for both bosses |
| Turret tests, and fights without shots (amendments 2 and 3) | at most 1.3M | 11 | The frame limit, 13 fights of 8,000 frames, and about 0.2M to test the markers |
| Held-out changes, 16 states, 5 arms | at most 640,000 | 6 | Upper limit |
| Later bosses (amendment 2) | at most 2.7M | 23 | Older recordings counted; the second boss's tests at their limits |
| Picture test, if it runs | about 150,000 | 15 | Guess: the time per frame for the picture work isn't measured |

- **Total (amended):** at most about 112 minutes for one full run, in one process, if every limit is reached. If the health is
  found early in the list, about half of that (guess). Three processes would shorten it, but the plan doesn't count on that.
- **Speed, measured earlier:** the harness's whole-game test plays about 172,000 frames of Gunbird in about 90 s, or 1,900
  frames a second. Its benchmark agrees: 1.93 ms for 4 frames.
- **Memory:** one replay process peaked at 126 MB when the recordings were exported (measured). Reading all of RAM every
  frame adds little, because the search keeps running totals and not the dumps. The cap is 4 GB, far under the 16 GB limit.
- **Disk:** about 0.5 GB (guess): 216 MB for the harness build (measured on an earlier one), a small environment and the
  savestates. The Mac had 6.6 GB free on 2026-12-21. The run refuses to start with less than 4 GB free, which keeps the
  3 GB limit.
- **Downloads are 0** because the harness comes from the local checkout and the packages from the local caches, for the
  reproduction as well. If one isn't cached, the run stops and says which.
- The time to write the code isn't in these numbers.

---
id: 2026-12-21-gunbird-boss-health
title: gunbird-boss-health - can the first boss's health be read from Gunbird's memory, and if not, does the picture show the damage
claims: []
assumptions: []
status: approved
gpu: no
budget_wall_min: 180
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

**The readout** is what the search hands over: one address, or a sum of up to 8, with a fixed way to read
them. **Full** is its highest value in a fight; "share left" is the value divided by full. If the game counts
damage upwards instead, the readout is turned round first. It is frozen before any held-out fight is opened.

### Measures, all on held-out fights

| Metric | What it is | Bar |
|---|---|---|
| `kills_sooner` | Of 16 savestates (8 won fights, at one third and two thirds of each), how many reach the stage clear at least 300 frames (5 s) sooner when the health is set to 1 than when it is lowered by 1 | at least 13 |
| `falls_without_shots` | Share of the windows without shots in which the readout falls | at most 0.02 |
| `falls_with_shots` | Share of the same windows, with the user's shots, in which it falls | at least 0.5 |
| `wins_emptied` | Of the 8 won fights, how many have at most 5% left at the readout's last fall before the stage clear | at least 7 |
| `losses_not_emptied` | Of the 3 fights not won, how many have more than 5% left at the end | all 3 |

Lowering by 1 is the control because any change can send the game down another path. It makes the same kind
of change with almost no damage.

### The rule, first match wins

| Outcome | When | What follows |
|---|---|---|
| **found** | All five bars are met | Propose mapping it in the harness, then a training run with the page's boss term: paid once for each new lowest share of full health |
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
Savestates are cut every 5 s of each fight. By the fights' lengths that is about 105 in the search set.

**2. Search.** Each savestate is played twice for 4 s from the same loaded state:
- *with shots:* the user's own inputs;
- *without:* the same inputs with shot and bomb removed.

The first second is ignored, since shots already in the air may still land. A window is dropped if the ship is hit
in either arm. Every byte, 16-bit word and 32-bit long of work RAM is followed. An address stays if:
- it falls in at least 5 windows with shots, from at least 3 of the 5 fights;
- it falls in at most 2% of the windows without shots;
- while the boss is up, it never rises except at one of at most 3 refills a fight (a new phase).

The mirror image, a damage counter that only rises, is searched the same way. The score and its copies will pass as
such a counter; the next step removes them.

**3. Change it and see.** Up to 40 surviving addresses, most frequent falls first, are tested from 3 search-set
savestates. Set to 1 (a damage counter: to its value at the kill), does the stage clear come at least 300 frames sooner
than after lowering it by 1? Copies kept for display fail here. Addresses that pass are combined into the readout, one
per part or phase.

- *How the game is driven:* the user's recorded inputs. When they run out, the shot is tapped (3 frames on, 3 off)
  and the fight's directions repeat. Lives are topped up at each loss. A run stops at the stage clear or after 8,000 frames.
- *If the address moves between games* (the boss's record may sit in another slot), the readout may find the record by
  a fixed marker beside it. This is allowed only if the marker is chosen on the search set.
- *If nothing survives,* one wider pass is allowed: windows of 8 s, and at most 10% of the windows without shots. After
  that the outcome is "not found".

**4. Held-out test.** The readout is written to a file with its hash. Then the held-out fights are opened and the five
measures computed. Beside the two arms of `kills_sooner`, three are reported, not judged: health unchanged, health
doubled (the fight should last longer), and health set to 1 with no shots fired (does the boss die unaided?).

**5. What agents leave.** The lowest share left in each of the 42 agent games that reaches the boss. If all games leave about the same, the
number won't help tell them apart, and `results.md` says so.

**6. Later bosses** (reported). The readout is read on the 4 second-boss wins and the older recordings. Where it doesn't
follow the fight, steps 2 and 3 are rerun on the second boss: 2 wins to search, 2 to test.

**7. The picture test,** if the rule calls for it. It uses the core's own frames with the panel that shows score and lives
masked. The signal is a running total of two things:
- *hit flashes:* patches that change brightness sharply and change back within 3 frames;
- *lasting changes:* parts of the boss that look different a second later and stay so, such as a part destroyed or a new phase.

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
  counter and a boss with three parts. The search and the change test must keep exactly the real health values, in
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

**180 minutes in all: 120 for the run, with its smokes and one repeat after a fix, and 60 for the reproduction.** No
downloads and no GPU: the emulator runs on the CPU.

| Step | Emulated frames | Minutes | Basis |
|---|---|---|---|
| Build the harness and the environment | | 10 | Guess, from `lib/gthrl`'s note of about 10 minutes with PyTorch |
| Replay the 16 recordings and 42 agent games | about 400,000 | 4 | Frames counted, speed measured |
| Windows with and without shots | about 160,000 | 3 | Counted from the fights' lengths; time for loading states is a guess |
| Changing up to 40 addresses, 3 states, 2 arms | at most 1.9M | 17 | Upper limit, one process |
| Held-out changes, 16 states, 5 arms | at most 640,000 | 6 | Upper limit |
| Later bosses | about 650,000 | 6 | Older recordings counted, the second search guessed |
| Picture test, if it runs | about 150,000 | 15 | Guess: the time per frame for the picture work isn't measured |

- **Total:** about 60 minutes for one full run, in one process. Three processes would shorten it, but the plan doesn't
  count on that.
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

---
id: 2026-12-21-gunbird-boss-table
title: gunbird-boss-table - does following Gunbird's table of enemies, not fixed addresses, show how much of the first boss is left
claims: []
assumptions: []
status: abandoned
gpu: no
budget_wall_min: 180
budget_downloads_mb: 0
ci_smoke: true
uses_lib: [gthrun]
approved: Zoey 2026-12-21
---

# gunbird-boss-table - does following Gunbird's table of enemies, not fixed addresses, show how much of the first boss is left

[The last experiment](../2026-12-21-gunbird-boss-health/plan.md) found no fixed address that follows Gunbird's first boss.
A look at its search recordings afterwards suggested why: the game keeps its enemies in a table, and each part of the boss gets
another slot in every fight. This experiment follows the parts through the table, and tests the result on fights that played no role in finding it.

It trains nothing, needs no GPU and downloads nothing. The branch starts from `exp-gunbird-boss-health` at `2b00a62`, which isn't merged
yet. It is rebased onto `main` once that lands.

**Approval:** Zoey pre-approved this plan in chat on 2026-12-21, before it was written ("You can start on the enemy table plan once you have it"). The
supervisor applied that after reading it, with the recommended choices below.

**For the user to choose at approval** (the plan is written for the recommended options):

| Choice | Recommended | Alternative |
|---|---|---|
| Which fights decide | **New games by a scripted player**, with your 11 old test fights as a second hurdle. You record nothing | Also 6 new wins and 3 losses by you: about 25 minutes of play. It adds a clean test on human play |
| A phase that ends by its timer | **Its remaining health is "skipped"**: not damage, and no longer left to beat | Keep it as "left". Then a win after a timed-out phase would never read as empty |
| The two side parts of the last phase | **Reported apart.** One search fight seems to have been won with both still standing | Count them in the share. Then such a win would end with health left |

## Hypothesis

Gunbird keeps its enemies in records of 256 bytes, roughly from 0x1dd00 to 0x1ff00 in work RAM. A record's health is the 16-bit
number at 0xC0, and another field says what kind of enemy it is. A readout that follows records by kind gives the boss's progress in every fight.

**What the lead rests on.** One throwaway script was run on the five search recordings. I read its saved output again for this plan:

| Phase | Parts | Health of each at the start | When it starts |
|---|---|---|---|
| Before the boss's own parts | Two waves of five small enemies | 50 or 75 | |
| 1 | Three parts, counted down by 0x2d2 | 900 or 1,200 | About 808 frames after the entrance |
| 2 | Eight turrets | 200 to 300 | 111 frames after 0x2d2 reaches 0, in all five fights |
| 3 | Main body, first form | 1,500 or 2,000 | 301 frames after the last turret ends, in all five |
| 4 | Main body, second form, in the same slot | 3,000 or 3,500 | About 121 frames after the first form ends |
| Beside 4 | Two side parts | 500 or 800 | 206 frames after phase 4 starts, in all five |

- **The main body doesn't stop with health left and start again.** The script took any single fall above 60 for a new enemy. In all four such
  cases (the main body in three fights, a phase 1 part in one) the "new" number is 69 to 142 lower than the old one, in the same slot. That is one big hit, probably
  a bomb. In all five fights the first form was shot down to its last hit.
- **0x2d2 counts phase 1's parts.** The last experiment's notes add that each of its 15 falls in the search fights comes on the frame in which 6,000 points are paid.
- **The last hit seems to take the number below 0.** Many parts vanish from the script's list with less than one hit left, which is what a negative number would look like there.
- **Starting values can't say what a part is.** A turret has 200, 250 or 300, and a first form 1,500 or 2,000.
- **A lead for the kind:** the last experiment's table shows 5 at 0x20 and 26,160 at 0x22 of several records. Read as one number that is
  0x56630, which looks like an address in the game's program. In fights without shots it is cleared, at the same frame in several fights.

No claim in the knowledge base is about this, so none is tested (queries: "boss health from game memory RAM", "object table enemy
records emulator memory", "RAM state annotation Atari objects memory addresses").

## Premises

- P1: All of Gunbird's work RAM, 128 KB, can be read after every frame, and changed by editing a savestate (prior: the last experiment did both, and checked that values read back)
- P2: The same savestate and inputs give the same game on the pinned emulator build (prior: checked on the real game in the last experiment)
- P3: Saving and loading can by itself change how a game goes on, so every arm of a comparison starts from the same loaded state (prior: measured in the power-up report)
- P4: The byte at 0x27d is non-zero from the boss's warning to the next stage, and the stage count goes up a few hundred frames after the boss dies (prior: checked on recordings of all five characters and on a whole game of 14 bosses)
- P5: Every game from the agent's start point meets the same first boss, at frame 2,325 (prior: so in all 16 of the user's recordings; the run checks it in every scripted game)
- P6: Random moves beat the first boss when lost ships are given back (prior: the harness's whole-game test beats all 14 bosses that way, in about 172,000 frames)
- P7: The five search recordings show the phases in the table above (prior: seen once with a throwaway script, so the run finds them again by itself)
- P8: A signal that agrees well with progress can still be exploited once an agent is trained on it, so this experiment can show that the health is readable, not that it is a safe reward [[pan2022effects#C8]]

## Success criteria

No claim is tested, so there are no verdict lines. The rules below are fixed now, and `results.md` records the outcome they give.

### Amendment, 2026-12-21: lost ships, real wins, and a player that aims

Zoey approved the first three rows on 2026-12-21 (*"Go ahead with the changes"*), after a look at the development fights. No test fight had been opened or played.
The bars, their numbers, the tolerances and the 180 minutes stay. Where the text below differs, this table holds.

| | Before | Now | Why |
|---|---|---|---|
| **A lost ship** | Every fall of a part's health is damage | The boss's last form loses 1/8 of its health when the player loses a ship. That goes to "skipped". Only what falls beyond it on the same frame is a hit. Which kinds do this is learned on development fights without shots | Otherwise a reward would pay an agent for dying |
| **A win** | The stage is cleared | The last form is killed, with its points. In `kills_sooner` the time runs to that kill, and a boss that leaves counts as not beaten | Left alone, the last form leaves after about 140 s and the stage clears anyway |
| **The scripted player** | Random or sweeping | It aims: it moves under the living enemy with the least health, of those that started with 150 or more, with a random error that changes every 40 frames. It dodges nothing. Half of the games use bombs. In half of the lost games a random or a sweeping player plays, as before. A replaced game keeps its player | Random play killed the boss in 1 of 4 development games, aiming in 4 of 4 |

- **The limit of aiming:** the player finds its target in the same table the readout uses, by fixed places for health and position and not by the learned kinds. It changes how these
  games are played, not what is counted, but they are less independent than planned.
- `leaving_counted` keeps its 8,000 frames. The last form leaves just after that, so the development fights without shots run for 10,000.

**Reported in addition, with no bar:**
- Per fight, how much of the boss went to damage, to "skipped" by a timer and to "skipped" by a lost ship. `results.md` says so if the last form
  went mostly by lost ships in the scripted wins.
- Zoey's question: does every boss lose 1/8 when a ship is lost, or only the first? The second boss's development fights answer it for that boss. For the later ones, one game
  plays on through all bosses without shooting at them, ships given back.

**Details of the method that the development fights showed to be needed** (they settle how a rule is applied; no bar depends on a choice made here):
- *The last phase:* the stage clear came 384 to 579 frames after its kill, so "a fixed time" can't be seen there. The byte 0x26e, which the harness's notes call a boss-death flag, is
  set 16 frames after the kill in all five search fights, and is used instead.
- *Phases of several kinds:* the three parts of phase 1 have three kinds, and the turrets two. Kinds that join within 150 frames of each other form one phase.
- *Never killed:* one kind appears every 130 frames in every fight and has 10 health. (Corrected when the plan was abandoned: this said it is never destroyed, but it is, for 200 points.)
  A kind that isn't killed in at least 3 of the 5 search fights is no part of the boss.
- *Overlap:* when a timer ends a phase, the next one starts up to 150 frames before the old parts leave.

### The readout

**Which record is what**

| Question | Rule |
|---|---|
| What kind of enemy is it? | By its **kind field**: a field of the record, or two together, chosen on the development fights (Method, step 2). Never by its slot or its starting value |
| Is it a part of the boss? | Its kind appears in all five search fights after the boss's entrance, and in none before it. The two waves of small enemies must fail this, or fail the next row |
| Is it needed to win, or a side part? | **Needed:** the next phase, or the stage clear, comes a fixed time after the last part of this kind ends (within 10 frames, in all five fights). **Side part:** any other |
| Has the slot been given to another enemy? | The kind changes, the record is freed and filled again, or the health jumps up. Each starts a new life with its own account. A jump up with the same kind, in a record never freed, is a new **form** of the same part |

**The life of a part**

| Event | When |
|---|---|
| Joins | Its kind and a health above 0 appear in a record. That health is its starting value in this fight |
| Is hit | Its health falls and the record stays its own. Any size counts, so a bomb is damage |
| Dies | Its health falls to 0 or below **and its points come**. How many points, and how soon, is learned per kind on the development fights. Points already used for another part's kill don't count twice |
| Leaves | Its record is freed, changes kind or is emptied without those points. What it had left is never damage. This holds for every part, the main body included |

- If a kind never pays when it dies (the main body's first form may not), a fall to 0 is a kill only if it is no larger than the largest hit seen at
  least twice on that kind. This is the rule approved for the last experiment. `results.md` names such kinds.
- Every departure is reported with its frame and the health left.

**The share of the whole boss.** Each needed phase has a fixed weight: its parts' starting health, as the median of the five search fights. By the
table above that is about 26%, 22%, 19% and 33%. Within a phase, each part's health is divided by its own starting value, so a fight in which parts start with
more health isn't misread. At every moment the weights split into three accounts that add up to 100%:

| Account | What goes in | Used for |
|---|---|---|
| **Damage** | What hits took. It never falls, and leaving never adds to it | A reward would pay for this |
| **Skipped** | What a part had when it left, once the next phase has begun | Reported: progress nobody earned |
| **Left** | The rest, including phases not seen yet | How far the boss is from beaten |

- **If a part leaves and no next phase begins,** its health stays in "left". A main body that flies off was not beaten.
- **A phase that never appeared stays in "left",** even if a later one is seen. So a readout that misses a phase can't look finished.
- **Phase 1 without shots:** its three parts leave at 47.1 s. Their 26% then goes to "skipped" when the turrets come, and damage stays 0.

### Measures

The readout is frozen, with its hash, before any test fight is played or opened. "Scripted" means 8 new won and 8 new lost games. "Yours" means the 8 wins and 3 lost fights
that were the last experiment's test set.

| Metric | What it is | Bar |
|---|---|---|
| `kills_sooner` | Scripted: of 16 savestates (8 wins, at one third and two thirds of the fight), how many reach the stage clear at least 300 frames (5 s) sooner when every part's health is set to 1 than when it is lowered by 1. Later parts are changed as they join | at least 13 |
| `damage_without_shots` | Scripted: share of the 4 s windows without shots in which damage is counted after the first second | at most 0.02 |
| `leaving_counted` | Scripted: the 8 wins played again from the boss's entrance without shots, up to 8,000 frames: in how many any damage is counted after the first second | 0 |
| `wins_emptied` | Scripted: of the 8 wins, how many have at most 1% left at the last damage, with the main body's second form destroyed and not gone | at least 7 |
| `losses_not_emptied` | Scripted: of the 8 lost games, how many have more than 1% left at the end | all 8 |
| `hits_identified` | Scripted: of all lives in the table that lose health to shots during a fight, the share whose kind is known from the development fights | at least 0.95 |
| `your_wins_emptied` | Yours: as `wins_emptied` | at least 7 of 8 |
| `your_losses_not_emptied` | Yours: as `losses_not_emptied` | all 3 |
| `damage_with_shots` | Yours: share of the windows with your shots, with a boss part in the fight, in which damage is counted | at least 0.5 |

- **Why 1% and not 5% as before:** a kill now leaves exactly 0, and 5% of the whole boss is still 15% of its last form. A fight can really be lost there.
- **`hits_identified` is the bar the last readout would have failed:** half its parts never joined the fights it was tested on.
- **`damage_with_shots` uses your fights** because you aim. A random player may miss for long stretches, which says nothing about the readout.

### The rule, first match wins

| Outcome | When | What follows |
|---|---|---|
| **found** | All nine bars are met | Propose mapping the table in the harness, then a training run with the reward page's boss term, paid from "damage" |
| **partly** | `kills_sooner`, `damage_without_shots` and `leaving_counted` are met, another bar isn't | It is real damage, but not the whole boss. Report which phases it covers, and let the user choose |
| **not found** | Otherwise, or the development fights give no kind field or not all four phases | The test fights stay unopened, for a later idea. The picture signal, which was usable but only just, and late starts in a recorded win remain |

If fewer than 8 of 24 scripted games are won, the outcome is at most "partly", and `results.md` says so.

- tolerance kills_sooner: 1
- tolerance damage_without_shots: 0.01
- tolerance leaving_counted: 0
- tolerance wins_emptied: 0
- tolerance losses_not_emptied: 0
- tolerance hits_identified: 0.01
- tolerance your_wins_emptied: 0
- tolerance your_losses_not_emptied: 0
- tolerance damage_with_shots: 0.02

The emulator is deterministic, so a rerun should give the same numbers.

## Method

**Abandoned on 2026-12-21, before its code was finished.** Zoey dropped every run that uses or looks for a boss-health number: *"if there's any other runs that use or attempt
to use a boss health metric, I don't think it's worth running them. I think we should just move on to running tests once the PC is free."* No test fight was opened or
played, no measure was computed, and the hypothesis is neither supported nor contradicted. The method below is the approved plan, kept as history.

### What the development fights showed

This comes from looking, not from a test: Zoey's five search recordings, the same five replayed without shots, two of them for the second boss, and scripted games outside the test sets.
The rules were fitted to these same fights. Frames count from the boss's entrance unless stated, at 59.29 a second.

**Enemy records.** 256 bytes each, 64 of them from RAM 0x1c000 to 0x20000. A part gets another slot in every fight. Words are little-endian in the harness's RAM.

| Offset in the record | Holds |
|---|---|
| 0x5c, 0x60 | Position: x, y |
| 0xbe | Health at the start |
| 0xc0 | Health now, signed: a last hit can take it below 0 |
| 0xc4 (4 bytes, high word first) | A pointer that differs by kind of enemy. 0x84 looked as good on the first boss, but gives all of the second boss's parts one value |

**The first boss's four phases.** Starting health varies: the last form had 3,500 in three recordings, and 3,000 when those same three were replayed without shots.

| Phase | Parts, with starting health | Points a part | Without shots: joins, leaves |
|---|---|---|---|
| 1 | 3 of 900 or 1,200 | 6,000 | 1,018, 2,794 |
| 2 | 6 turrets of 250 or 300; 2 of 200 or 250 | 600; 400 | 2,644 to 2,764, 4,304 |
| 3 | The body, 1,500 or 2,000 | 1,000 | 4,264, 5,670 |
| 4 | The body's last form, 3,000 or 3,500 | 10,000 | 5,524, 8,217 |
| Beside 4 | 2 side parts of 500 or 800, not needed to win | 2,000 | 5,730, 8,040 |

- Points come on the frame of the kill. A part that leaves on its timer pays nothing.
- After a phase's last kill the next one joined 111, 301 and 121 frames later, the same in all five recordings.
- Setting a part's health to 1 made it die at its next hit, in 3 of 3 savestates for every kind. Lowering it by 1 did not.
- 0x2d2 counts phase 1's parts. It fell by 1 with each of them, and setting it to 0 brought phase 2 while all three were alive (3 of 3).

**The stage clears without a kill.** Without shots, the last form left after about 139 s and the stage cleared after about 149 s (8,822 or 8,823 frames), in all five replays. So
"stage cleared" doesn't mean the boss was beaten. The 10,000 points of the last form do.

**A lost ship costs the last form 1/8 of the health it has left,** on the frame the ship is lost (3,000, 2,625, 2,296, ...). Without shots this happened 27 times in the five replays, and the form lost
health in no other way. The earlier phases and the side parts lost none. A reward for the boss's health would therefore pay for dying.

**It isn't only the first boss.** The second boss's last form did the same, 12 times in two replays without shots. Then one scripted game was played through all 14 stages of both loops, with
lost ships given back, once without shots and once with:

| Game | Stages where one kind of strong enemy lost exactly 1/8 as a ship was lost |
|---|---|
| Without shots | 12 of 14, 4 to 17 times each. In the 5th and 10th stage no strong enemy lost any health |
| With shots | 14 of 14, 2 to 13 times each |

That is one game of each sort, with nothing tried on savestates of the later bosses. With shots, a hit of that size on the same frame could be mistaken for it.

**How the scripted players did,** with lost ships given back for the whole game:

| Player | Killed the last form |
|---|---|
| Random or sweeping | 1 of 4 games |
| Aims at the strong enemy with the least health | 2 of 4: it turned to the side parts first, and lost both games without bombs |
| Aims at the enemy that started with the most health, and of equals the one with the least left | 4 of 4, and 12 of 12 on further seeds |

- The last player's kills came 5,710 to 7,516 frames after the frame at which the boss usually enters, with 7 to 20 ships given back in the 12 further games.
- In its 4 development games, 74% to 93% of the boss went to hits, 3% to 18% to timers and 4% to 9% to lost ships.
- The boss usually enters at frame 2,325 of the game, but came at 2,392 and 2,450 in 2 of 24 other scripted games, so that isn't fixed.

The unfinished code never ran on a test fight. It isn't in this repository.


### A fair test: the options

Your 11 old test fights judged the fixed addresses, and `results.md` prints parts of them. Nobody has followed the table in them. But the question, and
this plan's rules, were shaped after seeing that result, so they can't be the only test.

| Option | For | What it can't show |
|---|---|---|
| **Scripted games** (recommended, they decide) | New fights the design never saw, wins and losses in any number, nobody's time. Weak play lets phases run into their timers, which your wins rarely do | That it works on human play. The ships are given back, so these aren't fair wins |
| **Your 11 old fights** (recommended, a second hurdle) | Human play, already there. Failing on them would be a real failure | Much by passing alone, for the reason above |
| **New recordings by you:** 6 wins, 3 losses, at least one of them during the main body's last form | The only clean test on human play | Little about timers, since you rarely let them run out. Costs about 25 minutes (guess: under 3 a game) |
| **Agent games:** 40 on the Mac | The players this is meant for | Wins: there are none. All 40 ended within 74 s, so most show only phases 1 and 2. Reported, no bar |
| **Changed savestates** of old fights | Cheap, and shows cause and effect | Independence: they are the same fights. Used inside `kills_sooner`, not as the test set |

**Recommendation:** scripted games decide, and your old fights must agree. The table is the game's own bookkeeping, so who plays should matter little. `results.md` will
say that human play has no clean test yet. The frozen readout can be run on your next recordings, whenever you make some.

**What can be concluded without new recordings:**

| Question | Without them |
|---|---|
| Does the readout follow real damage, through reused slots, phases, timers and parts that leave? | **Yes, this can be settled**, on scripted games it never saw |
| Is it ready to measure or reward an agent? | **Mostly.** An agent plays more like the scripted player than like you, but no agent has won, so its late phases can't be checked |
| Does it work on human play? | **Only that nothing speaks against it.** "found" then means found on scripted play, and `results.md` says so beside the outcome |

The last experiment's notes say a follow-up needs new recordings, because its test fights are used up. That holds for a test on human play. Scripted games
are new fights too, so they fill the gap for the first question.

### The fights

| Set | Fights | Used for |
|---|---|---|
| Development | The 5 search recordings (88658, 90068, 90491, 31818, 88184), and scripted games with seeds 0 to 3 | Finding the kinds, phases, points and weights |
| Scripted wins | Seeds 100 to 107, then the next unused up to 123 | Test |
| Scripted losses | Seeds 200 to 207, then the next unused up to 215 | Test |
| Yours | Wins 89547, 90168, 90595, 91209, 90956, 93936, 97374, 1745; not won 89507, 20499, 5263 | Second hurdle |
| Agents | The 40 games the last experiment replayed | Reported |

**The scripted player** starts where your recordings and the agent start, and taps the shot (3 frames on, 3 off). There are four versions, used in turn:
- *Random:* a new direction every 80 frames.
- *Sweeper:* left and right along the bottom, turning at random times.
- Each with and without bombs. With bombs, it drops one at random about every 10 s if it has any.

In a win, lost ships are given back. In a loss, that stops after 1/4, 1/2, 3/4 or 9/10 of the median length of a development win, two games each. So some
losses come late, where a wrong readout would be most tempted to say "beaten". A win not reached in 20,000 frames, and a loss that turns into a win, are replaced and
reported.

### Steps

**1. Record the table.** The development fights are played, and all 256-byte records from 0x1c000 to 0x20000 are followed every frame. The range is wider than the
lead's, and the run reports the slots really used.

**2. Find the fields,** on the development fights only.
- *Lives first:* a life is a stretch in which 0xC0 starts above 0 and then falls in steps.
- *Kind field:* every 16-bit and 32-bit field of the record is tried. It must stay the same through a life, be the same for the same phase in all
  fights, and differ between the phases, side parts and small enemies. The two forms of the main body may share a value. The first field that passes is used, then pairs of fields.
- *In use or free:* a field that changes when a part ends, in every fight. If none exists, a life ends when its kind or health says so.
- *Points:* the rise in score at each kill, per kind.
- *Is it 0xC0, every 256 bytes?* The run also checks that no other field of the record follows the hits as well, and that neighbouring slots 256 bytes apart hold
  different enemies at once. So far a multiple of 256 would fit too.

**3. Change it and see,** on development savestates. For each kind, from 3 savestates, one part's health is set to 1 or lowered by 1. The part must die at its next hit in at
least 2 of 3. For needed kinds, setting all their parts to 1 must also bring the next phase sooner.

Two more tests, from the last experiment's notes, show what 0x2d2 is. They are reported, not judged, 3 savestates each:
- one phase 1 part is set to 1: does 0x2d2 fall by 1 when that part dies?
- 0x2d2 is set to 0: does phase 2 start with the parts still alive?

**4. Watch them leave.** The five search fights are played without shots for up to 8,000 frames. This shows when each phase's timer ends it, and
whether the main body ever leaves. The score is saved too: a timer that pays points would look like a kill. If one does, the
kill also needs the health at 0 or below on the last hit, and `results.md` says so.

**5. Freeze, then test.** The kinds, fields, points and weights go into a file with its hash. Then the test fights are played and opened, and the nine
measures computed.

**6. Reported, not judged:**
- *Cross-check:* 0x2d2 must fall whenever the readout says a phase 1 part ended. The readout doesn't use it.
- *In `kills_sooner`'s savestates:* health unchanged, doubled, and set to 1 without shots.
- *Agents:* damage, skipped and left at the end of each game. This would be the first real measure of how close they come.
- *Rivals:* time and points since the entrance, beside "left", for every fight. In the last experiment points separated wins from losses too.

### Does it carry over?

| Where | Expectation | What it needs |
|---|---|---|
| **Gunbird's second boss** | The same table and the same fields, with other kinds and phases. A game usually has one kind of record for all enemies | Steps 2 to 4 again for its kinds, no new code. Tried here on your four wins: 90068 and 90491 to learn, 31818 and 91209 to test. Reported only: that is few, and they were used before |
| **Gunbird's later bosses** | The same | One or two recordings or scripted games a boss |
| **Gunhed** | The idea, not the layout. Its console has 8 KB of RAM and an 8-bit processor, and such games often keep each field in a list of its own, one byte per enemy (a belief, not checked) | Its own places for health and kind, and the points per kind. The reader takes a start, a step between enemies and a number of slots for each field, so such lists fit as settings. Its boss flies off after 92 s, which "left" covers. Its plan runs the fixed-address search first. If that fails as here, this is the next step |

### Rules kept

- Memory is read to measure, and later perhaps to reward. It is never something the agent sees.
- No ROM, savestate, memory dump, frame or recording is committed. Offsets, counts and plots of numbers are.
- The recordings are only read. This changes no reward and maps nothing in the harness.

### Code and checks

The code goes in `src/`, on the harness at `0f82e32`, built from the local checkout with packages already cached. Replaying, savestates, the store and the freeze are copied from the last
experiment's `src/bosshealth` at `b1a46b4`. The table reader, the search for its fields and the players are new. Each finished game, window and
changed game is saved, so a stopped run resumes.

Checks in `src/checks/`, run before anything else:
- `check_table` (Hypothesis): **a made-up game with a table whose slots are reused by different enemies.** Every fight hands out the slots in another order. Known
  answers, which the readout must match exactly:
  - a slot freed and filled on the same frame, by another kind or by the same kind;
  - an ordinary enemy with the same starting health as a boss part, and a boss part in the slot of a dead one;
  - starting values that change between fights, and a second form in the same slot;
  - a bomb that takes more than a usual hit, and a last hit that goes below 0.
- `check_leaving` (Hypothesis): in the same game, any part leaves at any health, the main body too, with its number emptied or left standing. Phases end by a
  timer. Another part's points come at the same moment. Damage must equal what the hits took, and the three accounts must add up to 100% on every frame.
- `check_fields`: the search finds the made-up kind and health fields wherever they are placed, in records and in separate lists. It reports "not found" when there is no kind field.
- `check_fixed`: the last experiment's kind of readout, tied to addresses, must fail on this game. Otherwise the game doesn't test what went wrong.
- `check_players` (Hypothesis): a seed always gives the same moves; without shots the directions stay the same; nobody presses Coin or Start.
- `check_rule` (table): each row of the rule, and values just either side of each bar.
- `check_split`: no test seed can be played, and no test recording opened, before the frozen file exists and matches its hash.
- `check_windows` (needs the ROM, so only the local smoke and the full run do it): both arms start from equal memory, and a written value reads back.

**Smoke:** in CI, every step runs on the made-up game, with no ROM and no harness, including a replaced game, a run that hits its frame limit, a
field search that finds nothing, and a resume. With the ROM present, it also runs 30 s of one development fight and one changed game.

**Seeds:** the scripted games' seeds above, all recorded in `results.json`. Hypothesis's examples are fixed.

## Budget

**180 minutes in all: 115 for the run with its smokes and a repeat after a fix, and 65 for the reproduction.** No downloads and no GPU: the emulator
runs on the CPU.

| Step | Emulated frames, at most | Minutes |
|---|---|---|
| Build the harness and the environment | | 10 |
| Development fights, twice for the recordings, and without shots | 285,000 | 3 |
| Changing the health of up to 8 kinds, 3 states, 2 arms, and 0x2d2 | 400,000 | 4 |
| Playing the scripted test games, replacements included | 500,000 | 6 |
| `kills_sooner`: 16 states, 5 arms, 12,000 frames each | 960,000 | 11 |
| Windows with and without shots | 600,000 | 7 |
| Test wins without shots, your fights, the agents' games | 420,000 | 5 |
| Second boss | 250,000 | 3 |
| **Total** | **3.4M** | **about 49** |

- **Speed:** the harness's whole-game test plays 1,900 frames a second (measured). I assume 1,500, because every frame's table is read too (guess).
  The build time is a guess as well. The last experiment's full run took 55 minutes.
- **Limits:** the full run stops at 60 minutes and reports what is left. The scripted fights' length is the main unknown.
- **Memory:** the last run peaked at 0.53 GB. The cap is 4 GB.
- **Disk:** about 0.5 GB (guess). The Mac had 6.7 GB free on 2026-12-21, and the run refuses to start with less than 4 GB.
- **Downloads are 0** for the reproduction as well: the harness comes from the local checkout and the packages from the local caches. If one isn't cached, the
  run stops and says which.
- The time to write the code isn't in these numbers.

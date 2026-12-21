# Shmups Wiki mechanics survey: summary

Source: Shmups Wiki (https://shmups.wiki) and its contributors, CC BY-SA 4.0; this summary is an
adaptation under the same licence (see README.md). Each row of `games-fields.csv` links its
article and cites the section for each fact. Scraped 2026-12-21: 752 main-namespace pages
(7,114 pages exist in all namespaces; 438 are "articles" by MediaWiki's count), 346 game
articles. This file is generated: `python3 -m shmupswiki.build summary` fills every number
from the extracts, and `SCHEMA.md` defines every tag. No recommendation is made here; that is
the design step.

## Coverage and caveats

- 346 games: 211 `full` articles (several mechanics sections), 100 `partial`,
  35 `stub`. 3936 of 5190 cells (game x field) are stated; the rest are
  "not stated", which mostly means "the wiki hasn't written it", not "the game lacks it".
- The extraction was done by language-model subagents (Sonnet) reading each article. A
  separate audit of 15 games found 8% of cells wrong in the first pass, mostly tags and
  omissions; this version re-tagged five fields everywhere under written tag definitions
  (`SCHEMA.md`) and fixed the other flagged cells, but the result has not been audited again.
  Tags are presence flags, not exhaustive: a missing tag means "not mentioned".
- A "not stated" cell is one whose tag says so (`not_stated` / `none_stated`); the validator
  rejects text that says otherwise.
- The tag `other` is common (see the table): it marks stated mechanics outside the
  vocabulary, so frequencies of named tags are lower bounds.
- `rank_by_player_choice` counts games whose difficulty or mode setting changes rank; it
  says nothing about dynamic rank in those games.
- Coverage is the wiki's, and skews to Japanese arcade and doujin games, CAVE, Raiden,
  Gradius/Parodius, Touhou and Radirgy families. Variants and arranges count as separate
  games (for example eight DoDonPachi DaiFukkatsu rows).

## How often each mechanic occurs

Counts are games with the tag; a game can carry several tags per field; the percentage is the
share of the 211 full articles, so it is the cleaner estimate where the wiki is thin.

| field | stated | not stated | tag counts (games; in brackets: share of full articles) |
|---|---|---|---|
| platform | 297 | 49 (14%; full articles 10%) |  |
| year | 334 | 12 (3%; full articles 1%) |  |
| developer | 337 | 9 (3%; full articles 1%) |  |
| lives | 258 | 88 (25%; full articles 10%) | life_stock 220 (78%), extend_by_item 130 (47%), extend_by_score 117 (45%), continues_restore 48 (18%), extend_by_other 31 (11%), other 13 (3%), no_lives_health_only 11 (4%), one_life 5 (1%) |
| health | 158 | 188 (54%; full articles 46%) | shield 83 (29%), other 36 (13%), health_bar 26 (8%), armor_hits 26 (9%), one_hit_death 18 (7%), regenerating 17 (7%) |
| bombs | 275 | 71 (21%; full articles 8%) | bomb_stock 158 (57%), bomb_pickup 154 (56%), bomb_character_specific 76 (24%), other 62 (20%), bomb_recharge 57 (21%), bomb_costs_other_resource 56 (19%), bomb_types_multiple 45 (16%), auto_bomb 43 (15%), bomb_refill_on_death 40 (17%), no_bombs 5 (1%) |
| weapons | 318 | 28 (8%; full articles 0%) | power_level 184 (63%), sidegrade_pre_run 175 (57%), options_or_pods 126 (43%), other 89 (24%), weapon_type_pickup 74 (26%), weapon_type_select 52 (15%), charge_shot 43 (16%), sidegrade_in_run 26 (10%), fixed_weapon 10 (3%) |
| weapon_systems | 317 | 29 (8%; full articles 0%) | two_systems 127 (40%), three_or_more_systems 112 (39%), one_system 73 (21%), other 5 (0%) |
| weapon_on_death | 98 | 248 (72%; full articles 63%) | lose_all 33 (14%), lose_some 32 (13%), drop_pickups 24 (11%), other 15 (3%), no_powerups 7 (2%), checkpoint_dependent 6 (2%), keep_all 5 (2%) |
| other_resources | 279 | 67 (19%; full articles 6%) | item_collection 188 (70%), gauge 163 (55%), chain 90 (35%), other 66 (19%), medals 53 (20%), hyper_mode 49 (16%), graze 35 (11%), none 3 (1%) |
| scoring | 285 | 61 (18%; full articles 3%) | other 186 (64%), item_value_scales 130 (48%), chain_multiplier 125 (46%), bonus_for_unused_resources 92 (37%), risk_reward 47 (18%), no_hit_bonus 46 (18%), time_bonus 42 (17%), simple_kills 40 (15%), graze_score 40 (13%), proximity_bonus 36 (13%) |
| rank | 205 | 141 (41%; full articles 25%) | rank_by_player_choice 122 (44%), rank_other 100 (39%), rank_by_time 58 (22%), rank_falls_on_death 55 (22%), rank_by_power 33 (13%), rank_by_score 29 (9%), static 11 (5%), rank_by_stock 9 (4%) |
| progress | 326 | 20 (6%; full articles 1%) | vertical 186 (60%), loop 105 (41%), other 88 (24%), continues 80 (30%), branching 77 (26%), horizontal 71 (20%), checkpoint_respawn 33 (15%), respawn_in_place 18 (7%), no_continues 18 (6%), multidirectional 11 (4%), autoscroll 7 (3%), fixed_screen 6 (2%) |
| bosses | 246 | 100 (29%; full articles 16%) | midbosses 110 (44%), boss_score_bonus 97 (39%), true_last_boss 89 (33%), other 71 (20%), multi_phase 69 (26%), timed_phases 44 (18%), boss_rush 35 (11%) |
| breakers | 203 | 143 (41%; full articles 19%) | hoard_for_bonus 86 (35%), milking 71 (31%), other 66 (29%), score_requires_risk 49 (20%), hoard_for_gate 48 (20%), suicide_strategy 33 (14%), survival_vs_score_item 25 (11%), rank_control_by_dying 9 (4%) |

## Which fields the wiki leaves unstated most

| field | not stated | share |
|---|---|---|
| weapon_on_death | 248 | 72% |
| health | 188 | 54% |
| rank | 141 | 41% |
| breakers | 143 | 41% |
| bosses | 100 | 29% |
| lives | 88 | 25% |
| bombs | 71 | 21% |
| other_resources | 67 | 19% |
| scoring | 61 | 18% |
| platform | 49 | 14% |
| weapons | 28 | 8% |
| weapon_systems | 29 | 8% |
| progress | 20 | 6% |
| year | 12 | 3% |
| developer | 9 | 3% |

Death-related fields are the least documented: `weapon_on_death` is not stated for
72% of games (63% of full
articles) and `rank` for 41% (25%).

## Variety of models

**Lives** (258 stated). `life_stock` (220) with extends by item
(130) and by score (117); 48
games restore lives through continues, so there "lives" are partly a credit-feeding
convention; 11 have no lives (health or shield only), 5
one life.

**Health** (158 stated): shields 83, health bars 26,
armour hits 26, regenerating 17; the article says "one
hit kills" for 18. 188 games state no health model.

**Bombs** (275 stated). Stock 158, pickups 154,
refilled when a life is lost 40, recharging from a meter or time
57, character-specific 76, several bomb
types 45, bombs that cost another resource such as health, energy
or a gauge 56, auto-bomb 43, and
5 where the article says there are none (an event "bomb used" would never
fire there).

**Weapons** (318 stated; 2.3 weapon tags per game on average).
Power levels 184, ship or shot chosen before the run
175, options or pods 126, type pickups
74, type selected in the run 52, equal-power
swaps in the run 26 (15 have both kinds), charge
shots 43, fixed weapon 10. Independent systems: one
73, two 127, three or more
112 (`weapon_systems` lists them in the CSV).

**On death** (98 stated): all power-ups lost 33,
some lost 32 (one level, one option, the last weapon),
recoverable drops 24, kept 5, game has
no power-ups to lose 7, depends on checkpoint or continue
6.

**Other resources** (279 stated): item collection
188, gauges 163, chains
90, medals 53, hyper modes
49, graze 35.

**Scoring** (285 stated): item value that scales with a state
130, chain multipliers 125, bonuses for
unused resources at stage or game end 92, risk-reward
47, no-hit bonuses 46, time bonuses
42, graze 40, proximity 36,
plain kills 40; 186 have a scoring rule outside these tags.

**Rank** (205 stated): player-chosen 122, time
58, power 33, score or performance 29,
lives or bombs held 9, static 11; 55
lower or reset rank when the player dies (partial or full, amounts in the CSV);
100 have another driver, of which 24 have no standard driver
at all and 67 also have one. 162 games have at least one
standard driver.

**Progress** (326 stated): vertical 186, horizontal
71, multidirectional 11, fixed screen
6; loops 105, branching or hidden routes
77; checkpoint respawn 33 versus respawn in place
18; continues mentioned 80, none
18.

**Bosses** (246 stated): midbosses 110, boss score bonuses
97, true last bosses 89, multi-phase
69, timed phases 44, boss rush 35.

## Catalogue: mechanics that break a fixed event vocabulary or a naive reward

Counts are games where the article states the mechanic (`breakers` field; 203
games state at least one). Examples are rows of the CSV.

1. **Deliberate death** (`suicide_strategy`: 33 games). Dying is part of
   good play: to recharge a gauge (Chaos Field), to respawn with invincibility, to keep a
   chain alive (Battle Bakraid), to lower rank (Battle Garegga, Cyvern), or to loop a
   checkpoint (Daioh). Of these, 9 are also stated rank-control
   strategies (`rank_control_by_dying`: 9 games in all). A
   reward that penalises death per se opposes the strategy in these games.
2. **Rank falls on death** (`rank_falls_on_death` in `rank`: 55
   games), of which 47 are not stated as a dying strategy: dying or
   bombing simply lowers difficulty (partly or fully), which a score or survival reward does
   not see.
3. **Milking** (71): score farmed from respawning or indestructible targets,
   tick points or stalled timers (AISZplus, Battle Garegga). Points per time are not bounded by skill.
4. **Hoarding for a bonus** (`hoard_for_bonus`: 86): unspent bombs,
   lives, health or medals pay at stage or game end (1942: 1,000 per bomb in stock; Akuu
   Gallet: 1,000,000 per remaining life). The same event, "bomb used" or "life lost", has the
   opposite sign here and in games that reward bombing.
5. **Hoarding for a gate** (`hoard_for_gate`: 48): no-miss or no-bomb
   (or a life stock) is the condition for an extend, a loop, a route or the true last boss
   (Akai Katana: no life lost to stage 6; Blue Wish Desire: Hell mode without a miss).
6. **Score items that cost survival** (`survival_vs_score_item`: 25):
   collecting raises rank (Assault Shell), scrapping power for points (Broodstar), keeping
   enemies alive for a bigger multiplier.
7. **Score requires risk** (49): best scoring needs graze,
   point-blank or no-hit play.
8. **Hidden or conditional progress**: true last bosses (89 games),
   loops (105), branches (77), checkpoint restarts
   (33) versus respawn in place (18),
   so "stage cleared" means different things per game and per loop.
9. **Outside a fixed vocabulary** (stated but tagged `other`): `bombs` 62 games,
   `weapons` 89, `scoring` 186, `breakers` 66,
   `bosses` 71, `rank_other` 100; read the `v` text of those
   cells (for example Chaos Field's `weapons`) for what falls outside.

## Facts for the design step

Death is a resource or a lever in the games counted above; the same event changes sign across
games (bomb use, life loss, power loss, item pickup); resources come in coupled forms (bombs
into gauge, lives into score); and the wiki leaves death penalty and rank rules unstated for
a large share of games (see the table).

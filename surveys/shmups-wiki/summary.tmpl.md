# Shmups Wiki mechanics survey: summary

Source: Shmups Wiki (https://shmups.wiki) and its contributors, CC BY-SA 4.0; this summary is an
adaptation under the same licence (see README.md). Each row of `games-fields.csv` links its
article and cites the section for each fact. Scraped 2026-12-21: 752 main-namespace pages
(7,114 pages exist in all namespaces; 438 are "articles" by MediaWiki's count), {n_games} game
articles. This file is generated: `python3 -m shmupswiki.build summary` fills every number
from the extracts, and `SCHEMA.md` defines every tag. No recommendation is made here; that is
the design step.

## Coverage and caveats

- {n_games} games: {n_full} `full` articles (several mechanics sections), {n_partial} `partial`,
  {n_stub} `stub`. {filled} of {cells} cells (game x field) are stated; the rest are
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
share of the {n_full} full articles, so it is the cleaner estimate where the wiki is thin.

{table_freq}

## Which fields the wiki leaves unstated most

{table_unstated}

Death-related fields are the least documented: `weapon_on_death` is not stated for
{weapon_on_death__unstated_pct}% of games ({weapon_on_death__full_unstated_pct}% of full
articles) and `rank` for {rank__unstated_pct}% ({rank__full_unstated_pct}%).

## Variety of models

**Lives** ({lives__stated} stated). `life_stock` ({lives__life_stock}) with extends by item
({lives__extend_by_item}) and by score ({lives__extend_by_score}); {lives__continues_restore}
games restore lives through continues, so there "lives" are partly a credit-feeding
convention; {lives__no_lives_health_only} have no lives (health or shield only), {lives__one_life}
one life.

**Health** ({health__stated} stated): shields {health__shield}, health bars {health__health_bar},
armour hits {health__armor_hits}, regenerating {health__regenerating}; the article says "one
hit kills" for {health__one_hit_death}. {health__unstated} games state no health model.

**Bombs** ({bombs__stated} stated). Stock {bombs__bomb_stock}, pickups {bombs__bomb_pickup},
refilled when a life is lost {bombs__bomb_refill_on_death}, recharging from a meter or time
{bombs__bomb_recharge}, character-specific {bombs__bomb_character_specific}, several bomb
types {bombs__bomb_types_multiple}, bombs that cost another resource such as health, energy
or a gauge {bombs__bomb_costs_other_resource}, auto-bomb {bombs__auto_bomb}, and
{bombs__no_bombs} where the article says there are none (an event "bomb used" would never
fire there).

**Weapons** ({weapons__stated} stated; {avg_weapon_tags} weapon tags per game on average).
Power levels {weapons__power_level}, ship or shot chosen before the run
{weapons__sidegrade_pre_run}, options or pods {weapons__options_or_pods}, type pickups
{weapons__weapon_type_pickup}, type selected in the run {weapons__weapon_type_select}, equal-power
swaps in the run {weapons__sidegrade_in_run} ({weapons_pre_and_in_run} have both kinds), charge
shots {weapons__charge_shot}, fixed weapon {weapons__fixed_weapon}. Independent systems: one
{weapon_systems__one_system}, two {weapon_systems__two_systems}, three or more
{weapon_systems__three_or_more_systems} (`weapon_systems` lists them in the CSV).

**On death** ({weapon_on_death__stated} stated): all power-ups lost {weapon_on_death__lose_all},
some lost {weapon_on_death__lose_some} (one level, one option, the last weapon),
recoverable drops {weapon_on_death__drop_pickups}, kept {weapon_on_death__keep_all}, game has
no power-ups to lose {weapon_on_death__no_powerups}, depends on checkpoint or continue
{weapon_on_death__checkpoint_dependent}.

**Other resources** ({other_resources__stated} stated): item collection
{other_resources__item_collection}, gauges {other_resources__gauge}, chains
{other_resources__chain}, medals {other_resources__medals}, hyper modes
{other_resources__hyper_mode}, graze {other_resources__graze}.

**Scoring** ({scoring__stated} stated): item value that scales with a state
{scoring__item_value_scales}, chain multipliers {scoring__chain_multiplier}, bonuses for
unused resources at stage or game end {scoring__bonus_for_unused_resources}, risk-reward
{scoring__risk_reward}, no-hit bonuses {scoring__no_hit_bonus}, time bonuses
{scoring__time_bonus}, graze {scoring__graze_score}, proximity {scoring__proximity_bonus},
plain kills {scoring__simple_kills}; {scoring__other} have a scoring rule outside these tags.

**Rank** ({rank__stated} stated): player-chosen {rank__rank_by_player_choice}, time
{rank__rank_by_time}, power {rank__rank_by_power}, score or performance {rank__rank_by_score},
lives or bombs held {rank__rank_by_stock}, static {rank__static}; {rank__rank_falls_on_death}
lower or reset rank when the player dies (partial or full, amounts in the CSV);
{rank__rank_other} have another driver, of which {rank_other_only} have no standard driver
at all and {rank_other_and_standard} also have one. {rank_standard} games have at least one
standard driver.

**Progress** ({progress__stated} stated): vertical {progress__vertical}, horizontal
{progress__horizontal}, multidirectional {progress__multidirectional}, fixed screen
{progress__fixed_screen}; loops {progress__loop}, branching or hidden routes
{progress__branching}; checkpoint respawn {progress__checkpoint_respawn} versus respawn in place
{progress__respawn_in_place}; continues mentioned {progress__continues}, none
{progress__no_continues}.

**Bosses** ({bosses__stated} stated): midbosses {bosses__midbosses}, boss score bonuses
{bosses__boss_score_bonus}, true last bosses {bosses__true_last_boss}, multi-phase
{bosses__multi_phase}, timed phases {bosses__timed_phases}, boss rush {bosses__boss_rush}.

## Catalogue: mechanics that break a fixed event vocabulary or a naive reward

Counts are games where the article states the mechanic (`breakers` field; {breakers__stated}
games state at least one). Examples are rows of the CSV.

1. **Deliberate death** (`suicide_strategy`: {breakers__suicide_strategy} games). Dying is part of
   good play: to recharge a gauge (Chaos Field), to respawn with invincibility, to keep a
   chain alive (Battle Bakraid), to lower rank (Battle Garegga, Cyvern), or to loop a
   checkpoint (Daioh). Of these, {suicide_and_rankdying} are also stated rank-control
   strategies (`rank_control_by_dying`: {breakers__rank_control_by_dying} games in all). A
   reward that penalises death per se opposes the strategy in these games.
2. **Rank falls on death** (`rank_falls_on_death` in `rank`: {rank__rank_falls_on_death}
   games), of which {rankfall_without_strategy} are not stated as a dying strategy: dying or
   bombing simply lowers difficulty (partly or fully), which a score or survival reward does
   not see.
3. **Milking** ({breakers__milking}): score farmed from respawning or indestructible targets,
   tick points or stalled timers (AISZplus, Battle Garegga). Points per time are not bounded by skill.
4. **Hoarding for a bonus** (`hoard_for_bonus`: {breakers__hoard_for_bonus}): unspent bombs,
   lives, health or medals pay at stage or game end (1942: 1,000 per bomb in stock; Akuu
   Gallet: 1,000,000 per remaining life). The same event, "bomb used" or "life lost", has the
   opposite sign here and in games that reward bombing.
5. **Hoarding for a gate** (`hoard_for_gate`: {breakers__hoard_for_gate}): no-miss or no-bomb
   (or a life stock) is the condition for an extend, a loop, a route or the true last boss
   (Akai Katana: no life lost to stage 6; Blue Wish Desire: Hell mode without a miss).
6. **Score items that cost survival** (`survival_vs_score_item`: {breakers__survival_vs_score_item}):
   collecting raises rank (Assault Shell), scrapping power for points (Broodstar), keeping
   enemies alive for a bigger multiplier.
7. **Score requires risk** ({breakers__score_requires_risk}): best scoring needs graze,
   point-blank or no-hit play.
8. **Hidden or conditional progress**: true last bosses ({bosses__true_last_boss} games),
   loops ({progress__loop}), branches ({progress__branching}), checkpoint restarts
   ({progress__checkpoint_respawn}) versus respawn in place ({progress__respawn_in_place}),
   so "stage cleared" means different things per game and per loop.
9. **Outside a fixed vocabulary** (stated but tagged `other`): `bombs` {bombs__other} games,
   `weapons` {weapons__other}, `scoring` {scoring__other}, `breakers` {breakers__other},
   `bosses` {bosses__other}, `rank_other` {rank__rank_other}; read the `v` text of those
   cells (for example Chaos Field's `weapons`) for what falls outside.

## Facts for the design step

Death is a resource or a lever in the games counted above; the same event changes sign across
games (bomb use, life loss, power loss, item pickup); resources come in coupled forms (bombs
into gauge, lives into score); and the wiki leaves death penalty and rank rules unstated for
a large share of games (see the table).

# Style pairs: same game, different look

A style pair is two versions of one game whose rules are the same but whose look differs (port,
regional version, palette or art option). The input-arms experiment trains an agent to ignore a
game's look, so it needs pairs that look different during play under the same rules.

## Summary

- **Is any pair ready to use?** No. No candidate pair has both sides configured in the harness,
  and none has its gameplay verified as identical.
- **Does the look differ during play?** For most candidates the sources don't say. Two
  candidates have a sourced in-play look difference, both with unverified rules and no config
  for the second side:
  - Zanac NES vs MSX2 (Zanac EX): "different colors and terrain". "Terrain" may also mean level
    layout, which would be a gameplay difference.
  - Battle Garegga Type 2: most of the standard bullets become yellow dots.
- **Best next check:** Gunhed / Blazing Lazers (PC Engine). The Japan side is configured; the
  North American side has no config. Neither the rules nor the in-play look is stated, so run
  the two versions side by side with the same inputs (harness work).
- **Further candidates:** Zanac NES vs FDS has near-identical rules per one page, but no
  sourced look difference.
- **Palette or art options:** one found, the enemy bullet colour setting in Battle Garegga
  Rev.2016 (PS4 and Xbox One), which the harness probably can't run (assumption). The search
  was not systematic.

## Method

Every source below was opened and read, not taken from a search snippet. Where a page doesn't
say something, the row says "not stated". tcrf.net pages were not used: they returned
instructions aimed at AI agents, which were ignored. The shmups forum thread cited in an earlier
draft could not be opened (HTTP 403), so it is not used. Notes marked "not from a published
source" are about arcade set contents and have no page to cite.

Harness status is from `games/*/game.toml` on game-transformer-harness origin/main (b76a840).
"Playable" means buttons, reset and RAM variables are final. "Content only" means the reset and
terminate rules are stubs and there are no RAM variables; buttons may already be final.

## Pairs

| Pair | Sides | What differs (sourced) | Rules identical? | In-play look differs? | Harness | Verdict |
|---|---|---|---|---|---|---|
| Gunhed / Blazing Lazers | PC Engine: Japan (Gunhed) vs North America (Blazing Lazers) | Wikipedia: "re-skinned for the TurboGrafx-16 in North America", and the film references were removed. HG101 covers the film tie-in and states no gameplay comparison between the two. | Not stated by either page. | Not stated. | `gunhed`: Japan side, playable. North America: no config. | **Candidate, unverified.** Side-by-side run needed. |
| Thunder Force IV / Lightening Force | Genesis: Japan and Europe (Thunder Force IV) vs USA (Lightening Force: Quest for the Darkstar) | Title (renamed by Sega of America, Wikipedia). HG101: "Other than the title change", the US version has an options-screen bug that grants 99 lives when the ship count is set to zero. Wikipedia: the Switch release lets players choose the Japanese or international version. | Not stated as a full comparison. The bug is a rules difference, though it is outside play. | Not stated. | `lightening-force`: USA side, content only. Japan/EU: not in the harness. | **Candidate with a known rules difference.** Not ready. |
| Truxton (Genesis) vs Tatsujin (arcade) | Genesis (World release in config) vs Toaplan arcade | HG101: Genesis is "a bit easier than the arcade version"; the full red weapon goes from a 15-bullet shot to a 9-bullet shot with a barrier. HG101 on the PC Engine port (Taito): an added options screen for lives, bombs and credits. Sega-16's review body doesn't give the "Round 1 is half the difficulty" claim; that sentence is a 2015 reader comment, not used. | **No.** | Not relevant (rules differ). | `truxton-md`: content only (buttons final). Arcade and PC Engine: no config. | **Not a style pair.** |
| Thunder Force III, regions | Genesis: Japan vs other regions | HG101: "The game ROM is identical across all territories", but "The Japanese version is slightly harder, as enemies have more hit points." | **No.** Region changes the rules. | Not stated. | `thunder-force-3`: USA, content only. | **Not a style pair.** Useful as a note on region rules. |
| Thunder Force III vs Thunder Force AC (arcade) | Genesis vs arcade System C2 | HG101: the arcade board has "a slightly larger color palette"; "two of the levels, Haides and Ellis, have been entirely replaced", and the status bar moved; "The difficulty is also pumped up a bit and autofire is disabled." | **No.** | Yes: two levels replaced, status bar moved, larger palette. | `thunder-force-3`: Genesis, content only (shot button final). Arcade: no config. | **Not a style pair.** |
| Gunbird: Japan vs Korea arcade | Japan arcade vs Korea arcade | Wikipedia: the Korean version has "English dialog but some sound samples are missing during play". The Korean set replaces the program ROMs and one more ROM, but no large graphics ROM (not from a published source). | Not stated. | Not stated; dialogue text and sound differ. | `gunbird`: World, playable. Japan and Korea: no config. | **Not useful** as a look pair: no large graphics ROM differs. |
| Gunbird vs *Mobile Light Force* | Arcade vs North America PlayStation | Wikipedia: "All in-game plot in this version, including the game's ending, was removed." | Not stated. | Not stated; story text differs. | `gunbird`: World, playable. PlayStation: no config. | **Candidate, unverified.** Rules and in-play look not stated. |
| Strikers 1945 | Arcade vs 1996 PlayStation and Saturn ports (by Atlus, Japan) | Wikipedia states the ports only. Other arcade sets exist (`s1945a`, `s1945j`, `s1945k`, `s1945n`, `s1945nj`, `s1945bl`); not compared (not from a published source). | Not stated. | Not stated. | `s1945`: World, playable. Other sets and ports: no config. | **Unknown.** Ports and other sets not checked. |
| Gradius (arcade vs NES/Famicom) | Arcade vs Famicom | Wikipedia: in the Famicom port "many of the level designs were simplified", and the maximum number of options was "reduced from four to two". The *Archimendes* variant (altered graphics) is an unsourced lead. | **No.** | Not relevant (rules differ). | `gradius-nes`: USA, content only (buttons final). Arcade: no config. | **Not a style pair.** |
| Zanac: NES vs MSX2 (Zanac EX) | NES/FDS level structure vs MSX2 | HG101: the MSX2 version "is based on the NES/FDS level structure", and "uses different colors and terrain". | **Not established.** "Based on" is not "identical". | Yes for colours and terrain (HG101). "Terrain" may also mean layout. | `zanac`: NES, playable. MSX2: not in the harness. | **Candidate, unverified.** Check the rules. |
| Zanac: NES vs FDS | NES cartridge (Japanese re-release) vs Famicom Disk System | HG101: "Between the FDS and NES versions, there are some minor changes in enemy behavior, but are basically the same." | **Basically yes** (HG101). Minor enemy-behaviour changes. | Not stated. | `zanac`: NES, playable. FDS: not in the harness. | **Candidate, rules near-identical.** Look not described. |
| Zanac: MSX (original) vs NES | MSX original (eight levels, changed weapons) | HG101: "there are 12 instead of 8" for the FDS/NES version. Wikipedia: "through twelve levels" for the game overall. | **No.** | Not relevant. | — | **Not a style pair.** |
| Battle Garegga Type 2 | Type 2 vs the standard version | Wikipedia: "This was ameliorated to some extent in the Type 2 version, which replaces most of the standard bullets with yellow dots." | Not stated. | Yes, bullets. | `bgaregga`: Europe / USA / Japan / Asia set, content only. Type 2: no config. | **Candidate, unverified.** Check the rules. |
| Battle Garegga Rev.2016 | Rev.2016 (PS4, Xbox One) bullet colour settings | shmups.wiki: "Ability to change enemy bullet color : No Flashing, Flashing (Bright), Flashing (Dark)...", then further colours. | Not stated. | Yes, enemy bullet colour (an option). | No config. The harness probably can't run it (assumption). | **Not usable** unless the harness can run it. |
| Battle Garegga, other arcade set | `bgaregga` set vs `bgareggz` | `bgareggz` replaces only the two program ROMs and has no graphics ROMs of its own (not from a published source). No regional difference is sourced. | Not established. | Not stated. | `bgaregga`: content only. `bgareggz`: no config. | **Not useful** as a look pair: same graphics. |
| DoDonPachi Black Label vs White Label / DoDonPachi III | Shared art family, different rules | shmups.wiki: Black Label is "a revised version of the game containing a selection of mechanics adjustments and bug fixes". Enemy bullets are "fewer and move slower"; "Hitboxes are greatly reduced"; "The Hyper Meter fills faster". DoDonPachi III: "a mix of White Label and Black Label". | **No.** | Not stated. | `ddpdojblk` and `ddp3`: both content only; each config names its own program ROM. | **Not a style pair.** Rules differ, so training on them as equal would hide real gameplay differences. |
| Ketsui | Arcade vs ports | shmups.wiki lists Nintendo DS (2008), Xbox 360 (2010), PS3 (2010) and PS4 (2018) releases. Other arcade program sets exist; not compared (not from a published source). No alternate palette or art option found. | Not stated. | Not stated. | `ket`: content only. Ports and other sets: no config. | **Unknown.** Ports and other sets not checked. |

## Not checked

- The Atari 2600 games (`atari-*`, ALE core): no second version of any of them was checked.
- Palette and art options: a search aimed at them has not been run.
- Gunbird's PlayStation rules, and the port rules for Strikers 1945 and Ketsui: the pages read
  don't say.
- Alternate arcade sets of Strikers 1945 and Ketsui: not compared.

## Sources

- Blazing Lazers, Wikipedia: https://en.wikipedia.org/wiki/Blazing_Lazers
- Blazing Lazers, HardcoreGaming101 (HG101): https://www.hardcoregaming101.net/blazing-lazers/
- Thunder Force IV, Wikipedia: https://en.wikipedia.org/wiki/Thunder_Force_IV
- Lightening Force, HG101: https://www.hardcoregaming101.net/lightening-force/
- Truxton, HG101: https://www.hardcoregaming101.net/truxton/
- Truxton, Sega-16 review: https://www.sega-16.com/?p=10299
- Thunder Force III, HG101: https://www.hardcoregaming101.net/thunder-force-iii/
- Gunbird, Wikipedia: https://en.wikipedia.org/wiki/Gunbird
- Strikers 1945, Wikipedia: https://en.wikipedia.org/wiki/Strikers_1945
- Gradius (video game), Wikipedia: https://en.wikipedia.org/wiki/Gradius_(video_game)
- Zanac, HG101: https://www.hardcoregaming101.net/zanac/
- Zanac, Wikipedia: https://en.wikipedia.org/wiki/Zanac
- Battle Garegga, Wikipedia: https://en.wikipedia.org/wiki/Battle_Garegga
- Battle Garegga, shmups.wiki: https://shmups.wiki/library/Battle_Garegga_-_Type_2 (redirects to the game's page)
- DoDonPachi (White Label, Black Label, III), shmups.wiki: https://shmups.wiki/library/DoDonPachi_DaiOuJou
- Ketsui, shmups.wiki: https://shmups.wiki/library/Ketsui:_Kizuna_Jigoku_Tachi

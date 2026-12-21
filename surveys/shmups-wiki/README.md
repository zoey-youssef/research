# Survey of shmup mechanics from Shmups Wiki

A table and summary of the mechanics of the games on https://shmups.wiki, made so the
reward-schema design isn't biased by a few hand-picked games. The tools are in
`tools/shmupswiki/`.

## Licence and attribution

The wiki's main page says its contents are licensed CC BY-SA 4.0 unless otherwise stated
(https://creativecommons.org/licenses/by-sa/4.0/). The data files here (`games.csv`,
`games-fields.csv`, `SUMMARY.md`, `SCHEMA.md`) are adaptations of that content (short paraphrases and
tags, with the article section each fact comes from) and are released under **CC BY-SA
4.0**, attributed to **Shmups Wiki and its contributors**. Every row links its source
article, whose page history lists the contributors. The changes: facts condensed, tagged
and tabulated by a language model; errors are ours, not the wiki's. The CC BY-SA licence covers
only these data files; the tools' code (`tools/shmupswiki/`) is not derived from the wiki and
is not under it.

The raw wikitext is **not** committed (`raw/` is git-ignored).

## Method

1. `python3 -m shmupswiki.scrape list` then `fetch --subpages` (from `tools/`): MediaWiki API
   only, at most one request per second, User-Agent `research-survey-bot`, resumable.
2. `python3 -m shmupswiki.games`: picks the game articles (`games.csv`) and writes one input
   file per game, with its strategy/boss subpages, into `raw/games/`.
3. Per-game extraction by language-model subagents following `SCHEMA.md` (every tag is
   defined there) into `raw/extract/<id>.json`; a second pass re-tagged the fields the
   first audit found weak (patches in `raw/retag/`, `build merge`).
4. `python3 -m shmupswiki.build check|csv|summary` (from `tools/`) validates the extracts,
   builds `games-fields.csv`, and renders `SUMMARY.md` from `summary.tmpl.md`: every number in
   the summary is computed from the extracts, none is typed by hand.

Quality: a first audit of 15 games found 8% of fields wrong, mostly tags and omissions; this
version re-tags from the same raw cache under defined tags. The tags are presence flags
extracted by a language model, not ground truth: use the free text and the cited section
when it matters.

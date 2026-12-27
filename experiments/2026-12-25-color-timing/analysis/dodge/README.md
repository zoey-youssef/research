# Dodging and the clear screen

Measured from stored test games played again; no training. Added after the plan and used by none of its marks.

- **Threat:** a bullet that, flying straight on, would hit the ship within 32 frames (about half a second) if the ship stood still. Counted once, and only while the ship can be steered and hit: not
  for 2 s after a bomb or a new ship.
- **Dodged:** the share of threats that didn't hit. Closer than 12 pixels without a hit is a close call: dodged, and shown beside it.
- **Not counted:** a threat whose end can't be told, because a bomb went off or, far more often, because another bullet had hit first. This isn't neutral: it flatters whoever loses ships most, since of a
  volley that kills only one bullet counts, while every bullet of a dodged volley does. So each share stands between two bounds: all of these as hits, and none.
- **What can be compared:** the bullets change during the boss fight, and fights last from 24 s (random play) to over 100 s. So players are compared inside a window of the fight (0 to 15, 15 to 30, 30 to
  60, over 60 s) that at least 10 games of both reach, never by the whole fight. The recordings also bring more shot power to the boss, which is given beside them.
- **Not measured:** enemies' bodies as threats. Touching one takes a bomb or power; no lost ship was traced to one.
- **Flown into:** ships lost to a bullet that was never a threat, not even to a box 2 pixels wider. The share doesn't see them, so they stand beside it. **At the edge:** a threat only to the wider box.
- **Hit:** the bullet's place comes within `box.json` of the ship's. The box was set on recordings read frame by frame (`hitbox.py frames`) and tried on the other players' games (`hitbox.py try`).
  It is known to about 2 pixels. A box 2 pixels wider changes the share dodged at the boss by up to 3 points, a smaller one random play's by up to 6.
- **Shot down:** an enemy whose record ends on the picture or at most 20 pixels outside, against one that leaves; before the boss of stage 1, with bomb kills apart. Whatever has health counts, closed
  windows and hatches too, and an enemy still behind a gate.
- **On the picture:** enemies and bullets, by place in the stage and by 5 s of the boss fight; a place needs 10 games.
- **Out of the way:** 2026-12-25-survival-measures' test at the boss of stage 1, by its own code: how often a bullet comes close, over how often it would have if the ship had moved as it does from the
  same place without a bullet near. Below 1, it moves out of the way.
- **Ranges:** the middle 95% of 2,000 draws of whole games, since threats in one game aren't independent. They are over the games of one trained
  agent: they say nothing about another training run, nor by themselves about 4 against 2 frames.

What it reads lies outside this folder: `DODGE_PLACES` names a JSON file with the paths `rig` (2026-12-26-strong-shot's `src/rig.py`), `survival` (2026-12-25-survival-measures' `src`), `checkout` (this
repo, with the venv that played the games), `trained`, `games` (a list of folders of stored games, with `{run}` and `{mark}`), `data`, `roms`, `recordings` (a JSON list), `kept` (the folder of power-habit's test games, with
`{run}` and `{mark}`), `page` (the folder of its page), `recorded_with` (a data folder like
`data`, with the build of the core that the recordings were made with) and `out`.

```
tracing.py agent four-seed1 80M 1000 1100 1    # play the stored games again; stops at one that differs
tracing.py random - - 1000 1100 1
tracing.py human - - 0 99 1                    # by the harness's replayer, which meets every checksum of a recording or stops
tracing.py kept levels4-seed1 20M 1000 1100 1  # 2026-12-26-power-habit's agents, from the actions they keep; every kept row must be met
hitbox.py frames; hitbox.py try
test_measure.py                              # made-up games with known answers
measure.py                                   # OUT/measured.json
page.py                                      # the block for the page of power-habit: page/README.md
pictures.py any four-seed1-80M 20; draw.py   # for the check by eye; draw.py needs Pillow
```

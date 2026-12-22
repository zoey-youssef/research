"""Cuts the start points of late games out of recorded wins (2026-12-21-boss-survival's `run.sh --stage starts`, on the Mac). They hold the
game's memory: never commit or share them. `gthrl.export_demos` cuts states too, but doesn't keep the stage's position, which
the time already spent in a stop needs."""

from __future__ import annotations

import hashlib
import os

import numpy as np

from hold import reward, stops, versions
from scoring import cores, steps
from scoring import game as G

from . import progress, settings, starts

LOOK_S = 2.0
"""How far from a held-out place its point may be."""


def won_fight(table, ships):
    """(credit, fight) of the first won fight at the first boss, or None."""
    for c in steps.credits(table, ships):
        for f in stops.fights(table, c):
            if f.won and f.stage == 0:
                return c, f
    return None


def stop_states(table, credit, fps):
    """{row: (held, moving, used)} of `hold` and the pay for scoring steps after each row of the credit."""
    hold, scored, clock = versions.make("hold", fps), reward.Scored(), steps.clock(table)
    out = {credit.first: (None, 0, 0)}
    for t in range(credit.first + 1, credit.last + 1):
        hold.step(int(table.frames[t]), moved=bool(clock[t] > clock[t - 1]), playing=bool(table["playing"][t]), lives=int(table["lives"][t]), cleared=bool(table["stage"][t] > table["stage"][t - 1]))
        scored.step(bool(table["score"][t] > table["score"][t - 1]), playing=bool(table["playing"][t]), lives=int(table["lives"][t]), hold=hold)
        out[t] = (hold.held, hold.moving, scored.used)
    return out


def wanted(table, credit, fight, fps, held_places, look_s=LOOK_S):
    """[(place or None, [rows to try, the best first])]. ``held_places``: a held-out win's, else None."""
    at = np.cumsum(table.frames) / fps
    clear, boss = at[fight.end], at[fight.begin]
    # A game begun after the kill would clear without its points, and count as a boss that left.
    kills = np.flatnonzero(np.diff(table["score"][fight.begin : fight.end + 1]) >= stops.KILL_POINTS)
    last = fight.begin + int(kills[-1]) if len(kills) else fight.end - 1
    good = [t for t in range(credit.first + 1, last + 1) if table["playing"][t] and table["lives"][t] > 0]
    near = lambda s, most: [t for t in sorted(good, key=lambda t: abs(at[t] - s)) if abs(at[t] - s) <= most]  # noqa: E731
    if held_places is not None:
        return [(p, near((clear if what == "clear" else boss) - s, look_s)) for p, (what, s) in enumerate(held_places)]
    out, s = [], settings.WINDOW_NEAR_S
    while clear - s >= boss - settings.BEFORE_BOSS_S - 1e-9:
        out.append((None, near(clear - s, settings.START_EVERY_S / 2)))
        s += settings.START_EVERY_S
    return out


def survives(core, about, state, protocol):
    """Whether the ships are all there after the longest wait that a reset can add."""
    core.unserialize(state)
    lives = about.columns.index("lives")
    before = about.read(core.memory(G.SYSTEM_RAM))[lives]
    core.run_inputs([(0, protocol["noop_max"] + protocol["frameskip"])])
    return about.read(core.memory(G.SYSTEM_RAM))[lives] == before


def cut(harness, recordings, out, *, protocol, held_places, held_out=settings.HELD_OUT, wins=settings.WINS, look_s=LOOK_S):
    """Writes the points of every recorded win, and `starts.MANIFEST` last. ``recordings``: [{"id", "path"}]."""
    import zstandard

    if os.path.isdir(out) and os.listdir(out):
        raise SystemExit("%s isn't empty" % out)
    os.makedirs(out, exist_ok=True)
    about, points, found, dropped = harness.game, [], [], 0
    for r in recordings:
        table = cores.replay(harness, r["path"])["table"]
        won = won_fight(table, about.ships)
        if won is None:
            continue
        credit, fight = won
        found.append(r["id"])
        kept = [i for i, h in enumerate(held_out) if h in r["id"]]
        at, states = np.cumsum(table.frames) / about.fps, stop_states(table, credit, about.fps)
        places = wanted(table, credit, fight, about.fps, held_places if kept else None, look_s)
        rec, core = cores.Recording(r["path"], about.frameskip), harness.core()
        try:
            core.unserialize(rec.start)
            rows, done, saved = sorted({t for _, ts in places for t in ts}), 0, {}
            for t in rows:
                end = int(rec.ends[t])
                core.run_inputs([(int(m), 1) for m in rec.masks[done:end]])
                done = end
                if about.read(core.memory(G.SYSTEM_RAM)) != table.rows[t].tolist():
                    raise ValueError("%s: row %d isn't the replay's" % (r["id"], t))
                saved[t] = bytes(core.serialize())
            for place, ts in places:
                t = next((t for t in ts if survives(core, about, saved[t], protocol)), None)
                if t is None:
                    if place is not None:
                        raise ValueError("%s: no start near place %d" % (r["id"], place))
                    dropped += 1
                    continue
                name = "%s-f%06d.state.zst" % (r["id"], int(rec.ends[t]))
                with open(os.path.join(out, name), "wb") as f:
                    f.write(zstandard.ZstdCompressor(level=9).compress(saved[t]))
                held, moving, used = states[t]
                points.append({
                    "file": name, "sha256": hashlib.sha256(saved[t]).hexdigest(), "recording": r["id"], "frame": int(rec.ends[t]), "before_clear": round(float(at[fight.end] - at[t]), 3),
                    "before_boss": round(float(at[fight.begin] - at[t]), 3), "held": held, "moving": moving, "used": used, "row": table.rows[t].tolist(), "place": None if place is None else "%d-%d" % (kept[0], place),
                })
        finally:
            core.close()
    missing = [h for h in held_out if not any(h in i for i in found)]
    if len(found) != wins or missing:
        raise ValueError("%d recorded wins, not %d; held-out ones missing: %s" % (len(found), wins, missing or "none"))
    progress.write_json(os.path.join(out, starts.MANIFEST), {"game": about.name, "columns": about.columns, "held_out": list(held_out), "wins": found, "points": points, "dropped": dropped})
    return starts.Set(out)

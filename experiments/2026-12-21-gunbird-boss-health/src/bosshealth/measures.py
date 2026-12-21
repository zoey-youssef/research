"""plan.md, "Measures": the frozen readout on fights the search never saw, and what agents leave of a boss."""

import numpy as np

from .change import Script, frames_to_clear
from .fights import find_fights, quiet, replay, scan, spaced, window_readout
from .search import frames


def follow(store, machine, game, rec, readout, tag):
    """The recording's fights, each with the readout's course: ``full``, ``left_last_fall`` and ``left_end`` (shares of full),
    ``lowest``, and ``longest_flat_s``, the longest stretch between two new lowest values."""

    def make():
        got = scan(machine, game, rec, readout)
        out = []
        for f in find_fights(game, got["flags"]):
            v = got["parts"][f["entrance"] - 1 : f["last"]].sum(1)
            full = int(v.max()) if len(v) else 0
            falls = np.flatnonzero(np.diff(v) < 0) + 1
            share = (lambda x, full=full: float(x) / full) if full else (lambda x: 1.0)
            lows = np.flatnonzero(v[1:] < np.minimum.accumulate(v)[:-1]) + 1
            gaps = np.diff(lows) if len(lows) > 1 else [len(v)]
            # Where the health stood every 5 s of the fight, for the report.
            course = [round(share(x), 3) for x in v[:: frames(game, 5)]]
            out.append({**f, "full": full, "left_last_fall": share(v[falls[-1]]) if len(falls) else 1.0, "left_end": share(v[-1]) if len(v) else 1.0, "lowest": share(v.min()) if len(v) else 1.0, "falls": len(falls), "longest_flat_s": float(max(gaps)) / game.fps, "course": course})
        return out

    return store.json("follow/%s/%s" % (tag, rec.key), make)


def cut(store, machine, game, rec, at):
    """Saves the savestates at the frames ``at`` that aren't there yet."""
    need = sorted(f for f in set(at) if not store.has_state("%s-%d" % (rec.key, f)))
    if need:
        for f, _ in replay(machine, rec, need[-1]):
            if f in need:
                store.state("%s-%d" % (rec.key, f), machine.save)


def points_in(fight, shares):
    return [fight["entrance"] + round(s * (fight["end"] - fight["entrance"])) for s in shares]


def changes(store, machine, game, proto, rec, fight, readout, tag, extra=True):
    """The held-out changes at ``proto.at`` of a won fight: frames to the stage clear for each arm."""
    at = points_in(fight, proto.at)
    cut(store, machine, game, rec, at)
    rows = []
    for f in at:

        def make(f=f):
            state = store.state("%s-%d" % (rec.key, f))
            machine.load(state)
            mem = machine.ram().copy()
            out = {"rec": rec.id, "at": f, "left": readout.value(mem)}
            if out["left"] < 3:
                return out
            script = Script(game, rec, fight, f)
            arms = {"one": ("one", script), "less": ("less", script)}
            if extra:
                arms.update({"unchanged": (None, script), "double": ("double", script), "one_without_shots": ("one", Script(game, rec, fight, f, shots=False))})
            for name, (how, s) in arms.items():
                out[name] = frames_to_clear(machine, game, state, readout.writes(mem, how) if how else [], s, proto.cap)
            return out

        rows.append(store.json("held/%s/%s-%d-%d" % (tag, rec.key, f, proto.cap), make))
    return rows


def windows(store, machine, game, proto, rec, fight, readout, tag):
    """Per window: None (the ship was hit in an arm) or [fell with shots, fell without]."""
    at = spaced(fight, frames(game, proto.every_s))
    length, skip = frames(game, proto.window_s), frames(game, proto.skip_s)
    at = [f for f in at if f + length <= len(rec.masks)]
    cut(store, machine, game, rec, at)

    def make():
        out = []
        for f in at:
            state, masks = store.state("%s-%d" % (rec.key, f)), rec.masks[f : f + length]
            arms = []
            for m in (masks, quiet(game, masks)):
                arms.append(window_readout(machine, game, state, m, skip, readout))
                if arms[-1] is None:
                    break
            out.append(None if None in arms else [bool(a) for a in arms])
        return out

    return store.json("held/%s/%s-%d-windows" % (tag, rec.key, fight["stage"]), make)


def sooner(rows, proto):
    return sum("one" in r and r["less"] - r["one"] >= proto.sooner for r in rows)


def share(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def held_out(store, machine, game, proto, bars, wins, losses, stage, readout, tag):
    """The five measures over the recordings ``wins`` and ``losses`` (each fight as recorded must be one)."""
    fights, rows, wins_, losses_ = [], [], [], []
    seen = []
    for group, recs, won in ((wins_, wins, True), (losses_, losses, False)):
        for rec in recs:
            f = next((f for f in follow(store, machine, game, rec, readout, tag) if f["stage"] == stage), None)
            if f is None or f["won"] != won:
                raise RuntimeError("%s: its fight at stage %d isn't %s" % (rec.id, stage, "won" if won else "a fight that wasn't won"))
            group.append(f)
            fights.append({"rec": rec.id, **f})
            seen.append(windows(store, machine, game, proto, rec, f, readout, tag))
            if won:
                rows += changes(store, machine, game, proto, rec, f, readout, tag)
    good = [w for s in seen for w in s if w is not None]
    m = {
        "kills_sooner": sooner(rows, proto),
        "falls_without_shots": share(b for _, b in good),
        "falls_with_shots": share(a for a, _ in good),
        "wins_emptied": sum(f["left_last_fall"] <= bars.empty for f in wins_),
        "losses_not_emptied": sum(f["left_end"] > bars.empty for f in losses_),
    }
    n = {"states": len(rows), "windows": len(good), "dropped": sum(w is None for s in seen for w in s), "wins": len(wins_), "losses": len(losses_)}
    return m, n, {"fights": fights, "changes": rows}

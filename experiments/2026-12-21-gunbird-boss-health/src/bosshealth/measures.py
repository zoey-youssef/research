"""plan.md, "Measures": the frozen readout on fights the search never saw, and what agents leave of a boss."""

import numpy as np

from .change import Script, drive
from .fights import quiet, replay, spaced, window_damage
from .readout import DESTROYED, FIGHTING, GONE, WAITING, Tracker
from .search import cut, fight_of, frames


def points_in(fight, shares):
    return [fight["entrance"] + round(s * (fight["end"] - fight["entrance"])) for s in shares]


def window_starts(game, proto, rec, fight):
    return [f for f in spaced(fight, frames(game, proto.every_s)) if f + frames(game, proto.window_s) <= len(rec.masks)]


def follow(store, machine, game, proto, rec, parts, tag):
    """The recording's fights, each with the readout's course: ``damage`` (the share done by the end), ``left_last`` and
    ``left_end`` (the core's share left at its last damage and at the end), ``falls`` (frames with damage), ``longest_flat_s``
    (the longest stretch between two of them), how many parts ended in each state, and ``at``: the tracker at the frames the
    windows and changes start from."""
    fight_of(store, machine, game, rec, 0)  # finds the fights
    fights = store.json("fights/" + rec.key, None)

    def make():
        out, i, now = [], 0, None
        for n, mem in replay(machine, rec, fights[-1]["end"] if fights else 0):
            f = fights[i]
            if n < f["entrance"]:
                continue
            if n == f["entrance"]:
                t, now = Tracker(parts, game.score), {"at": {}, "hurt": [], "left_last": 1.0, "course": []}
                keep = {n, *window_starts(game, proto, rec, f), *points_in(f, proto.at)}
                core = 0
            done, _ = t.update(mem)
            if done:
                now["hurt"].append(n)
            if t.core_damage() != core:
                core, now["left_last"] = t.core_damage(), t.left()
            if n in keep:
                now["at"][str(n)] = t.snapshot()
            if (n - f["entrance"]) % frames(game, 5) == 0:
                now["course"].append(round(t.damage(), 3))
            if n == f["end"]:
                hurt = now.pop("hurt")
                gaps = np.diff(hurt) if len(hurt) > 1 else [f["end"] - f["entrance"]]
                out.append({**f, **now, "damage": t.damage(), "left_end": t.left(), "falls": len(hurt), "longest_flat_s": float(max(gaps)) / game.fps, "states": {s: t.count(s) for s in (DESTROYED, GONE, FIGHTING, WAITING)}, "low": t.total("low"), "large": t.total("large"), "never_there": t.which(WAITING)})
                i += 1
                if i == len(fights):
                    break
        return out

    return store.json("follow/%s/%s" % (tag, rec.key), make)


def changes(store, machine, game, proto, rec, f, parts, tag):
    """The held-out changes at ``proto.at`` of a won fight: frames to the stage clear for each arm. Every part in the fight is
    changed, and every later one as it joins."""
    at = points_in(f, proto.at)
    cut(store, machine, rec, at)
    rows = []
    for n in at:

        def make(n=n):
            state = store.state("%s-%d" % (rec.key, n))
            script, still = Script(game, rec, f, n), Script(game, rec, f, n, shots=False)
            out = {"rec": rec.id, "at": n}
            snap = f["at"].get(str(n))
            if snap is None:
                return out
            for name, how, s in (("one", "one", script), ("less", "less", script), ("unchanged", None, script), ("double", "double", script), ("one_without_shots", "one", still)):
                t = Tracker(parts, game.score, snap)

                def each(mem, t=t, how=how):
                    _, joined = t.update(mem)
                    return t.writes(how, joined) if joined else ()

                out[name] = drive(machine, game, state, s, proto.cap, t.writes(how) if how else (), each if how else None)
            return out

        rows.append(store.json("held/%s/%s-%d-%d" % (tag, rec.key, n, proto.cap), make))
    return rows


def windows(store, machine, game, proto, rec, f, parts, tag):
    """Per window: None (the ship was hit in an arm) or [damage with shots, damage without, parts that left without]."""
    at = window_starts(game, proto, rec, f)
    length, skip = frames(game, proto.window_s), frames(game, proto.skip_s)
    cut(store, machine, rec, at)

    def make():
        out = []
        for n in at:
            state, masks = store.state("%s-%d" % (rec.key, n)), rec.masks[n : n + length]
            arms = []
            for m in (masks, quiet(game, masks)):
                arms.append(window_damage(machine, game, state, m, skip, Tracker(parts, game.score, f["at"][str(n)])))
                if arms[-1] is None:
                    break
            out.append(None if None in arms else [bool(arms[0][0]), bool(arms[1][0]), int(arms[1][1])])
        return out

    return store.json("held/%s/%s-%d-windows" % (tag, rec.key, f["stage"]), make)


def without_shots(store, machine, game, proto, rec, f, parts, tag):
    """The whole fight from the boss's entrance without shots: the damage counted after the first second (shots already in the
    air may still land), by part, the frame at which each part left, and the parts in each state at the end."""
    cut(store, machine, rec, [f["entrance"]])

    def make():
        t, seen, hurt, left = Tracker(parts, game.score, f["at"][str(f["entrance"])]), 0, {}, {}

        def each(mem):
            nonlocal seen
            seen += 1
            before = t.snapshot()
            t.update(mem)
            for p, a, b in zip(parts, before, t.at):
                if b["damage"] > a["damage"] and seen > frames(game, proto.skip_s):
                    hurt["0x%x" % p["offset"]] = hurt.get("0x%x" % p["offset"], 0) + b["damage"] - a["damage"]
                if b["state"] == GONE != a["state"]:
                    left["0x%x" % p["offset"]] = seen

        n = drive(machine, game, store.state("%s-%d" % (rec.key, f["entrance"])), Script(game, rec, f, f["entrance"], shots=False), proto.cap, each=each)
        return {"rec": rec.id, "frames": n, "hurt": hurt, "left_at": left, **{s: t.count(s) for s in (DESTROYED, GONE, FIGHTING, WAITING)}}

    return store.json("held/%s/%s-%d-quiet-%d" % (tag, rec.key, f["stage"], proto.cap), make)


def sooner(rows, proto):
    return sum("one" in r and r["less"] - r["one"] >= proto.sooner for r in rows)


def share(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def held_out(store, machine, game, proto, bars, wins, losses, stage, parts, tag):
    """The six measures over the recordings ``wins`` and ``losses`` (each fight as recorded must be one)."""
    fights, rows, still, seen = [], [], [], []
    for recs, won in ((wins, True), (losses, False)):
        for rec in recs:
            f = next((f for f in follow(store, machine, game, proto, rec, parts, tag) if f["stage"] == stage), None)
            if f is None or f["won"] != won:
                raise RuntimeError("%s: its fight at stage %d isn't %s" % (rec.id, stage, "won" if won else "a fight that wasn't won"))
            fights.append({"rec": rec.id, **{k: v for k, v in f.items() if k != "at"}})
            seen += windows(store, machine, game, proto, rec, f, parts, tag)
            if won:
                rows += changes(store, machine, game, proto, rec, f, parts, tag)
                still.append(without_shots(store, machine, game, proto, rec, f, parts, tag))
    good = [w for w in seen if w is not None]
    m = {
        "kills_sooner": sooner(rows, proto),
        "falls_without_shots": share(w[1] for w in good),
        "falls_with_shots": share(w[0] for w in good),
        "wins_emptied": sum(f["left_last"] <= bars.empty for f in fights if f["won"]),
        "losses_not_emptied": sum(f["left_end"] > bars.empty for f in fights if not f["won"]),
        "leaving_counted": sum(bool(q["hurt"]) for q in still),
    }
    n = {"states": len(rows), "windows": len(good), "dropped": len(seen) - len(good), "left_in_windows": sum(w[2] for w in good), "wins": len(wins), "losses": len(losses), "left_without_shots": sum(len(q["left_at"]) for q in still)}
    return m, n, {"fights": fights, "changes": rows, "without_shots": still}

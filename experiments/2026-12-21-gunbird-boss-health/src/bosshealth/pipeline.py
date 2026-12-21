"""plan.md's steps in order: search, freeze, held-out test, the picture test if the rule asks for it, then what is only
reported: the agents' games and later bosses."""

import os
from dataclasses import dataclass

import numpy as np

from . import picture
from .fights import Desync
from .measures import follow, held_out
from .readout import Library, freeze, thaw
from .rule import outcome, usable
from .search import fight_of, search
from .store import LimitReached


@dataclass
class Data:
    """The recordings by name; ``load(name)`` reads one. ``wins`` and ``losses`` are held out."""

    load: object
    search: tuple
    wins: tuple
    losses: tuple
    second_search: tuple = ()
    second_test: tuple = ()
    agents: tuple = ()
    older: tuple = ()
    stage: int = 0


def follows(f, proto, bars):
    """Whether the readout went with a won fight: it fell often enough, and the core was empty at its last damage."""
    return f["falls"] >= proto.follow_falls and f["left_last"] <= bars.empty


def run(store, machine, game, proto, bars, data, log=print):
    frozen = os.path.join(store.folder, "readout.json")
    lib = Library(data.load, {*data.wins, *data.losses}, frozen)

    if not os.path.exists(frozen):
        parts, report = search(store, machine, game, proto, [lib.open(n) for n in data.search], data.stage, log)
        freeze(frozen, {"parts": parts, "search": report})
    what = thaw(frozen)
    parts = what["parts"]
    out = {"parts": parts, "search": what["search"], "measures": None, "n": None, "held": None, "agents": None, "later": None, "picture": None, "failed": []}
    log("readout: %s" % (["%s 0x%x" % ("core" if p["core"] else "turret", p["offset"]) for p in parts] or "none"))

    if parts:
        wins, losses = [lib.open(n) for n in data.wins], [lib.open(n) for n in data.losses]
        out["measures"], out["n"], out["held"] = held_out(store, machine, game, proto, bars, wins, losses, data.stage, parts, "first")
        log("held out: %s" % out["measures"])
    out["outcome"] = outcome(out["measures"], bars)
    log("outcome: %s" % out["outcome"])
    if out["outcome"] != "found":
        out["picture"] = picture_test(store, machine, game, proto, bars, lib, data, log)
    if parts:
        # The outcome stands by now: a failure here is reported and withholds nothing.
        for name, step in (("agents", agents), ("later", later)):
            try:
                out[name] = step(store, machine, game, proto, bars, lib, data, parts, log)
            except InterruptedError:
                raise
            except Exception as e:
                out["failed"].append([name, "%s: %s" % (type(e).__name__, e)])
                log("%s failed: %s: %s" % (name, type(e).__name__, e))
                if isinstance(e, LimitReached):
                    break  # what is left would only run on past it
    return out


def _followed(store, machine, game, proto, lib, names, parts, log):
    """(name, its fights) for each different recording that replays, and the names left out with the reason."""
    seen, out, left = set(), [], []
    for name in names:
        try:
            rec = lib.open(name)
            if rec.key in seen:
                left.append((name, "the same game as another"))
                continue
            seen.add(rec.key)
            out.append((name, [slim(f) for f in follow(store, machine, game, proto, rec, parts, "first")]))
        except (Desync, ValueError) as e:
            left.append((name, str(e)))
            log("left out: %s" % e)
    return out, left


def slim(f):
    return {k: v for k, v in f.items() if k != "at"}


def agents(store, machine, game, proto, bars, lib, data, parts, log):
    got, left = _followed(store, machine, game, proto, lib, data.agents, parts, log)
    first = [(n, next((f for f in fs if f["stage"] == data.stage), None)) for n, fs in got]
    return {"games": len(got), "fights": [{"rec": n, **f} for n, f in first if f], "left_out": left}


def later(store, machine, game, proto, bars, lib, data, parts, log):
    """The readout on the next boss and on the older recordings, and a search of its own for the next boss if it doesn't
    follow every won fight there."""
    stage = data.stage + 1
    out = {"second": [], "older": [], "left_out": [], "search": None, "parts": None, "measures": None, "n": None}
    got, out["left_out"] = _followed(store, machine, game, proto, lib, data.older, parts, log)
    out["older"] = [{"rec": n, "follows": follows(f, proto, bars) if f["won"] else None, **f} for n, fs in got for f in fs]
    for name in (*data.second_search, *data.second_test):
        f = next((f for f in follow(store, machine, game, proto, lib.open(name), parts, "first") if f["stage"] == stage), None)
        if f is None:
            raise RuntimeError("%s has no fight with the next boss" % name)
        out["second"].append({"rec": name, "follows": follows(f, proto, bars), **slim(f)})
    if out["second"]:
        used, tag = parts, "first"
        if not all(f["follows"] for f in out["second"]):
            log("the readout doesn't follow the next boss: searching it")
            used, out["search"] = store.json("second-search", lambda: search(store, machine, game, proto, [lib.open(n) for n in data.second_search], stage, log, later=True))
            out["parts"], tag = used, "second"
        if used:
            out["measures"], out["n"], _ = held_out(store, machine, game, proto, bars, [lib.open(n) for n in data.second_test], [], stage, used, tag)
    return out


def picture_test(store, machine, game, proto, bars, lib, data, log):
    def group(names):
        recs = [lib.open(n) for n in names]
        return [(r, fight_of(store, machine, game, r, data.stage)) for r in recs]

    def signals(pairs):
        return [picture.of_fight(store, machine, game, r, f) for r, f in pairs], [picture.of_windows(store, machine, game, proto, r, f) for r, f in pairs]

    frozen = os.path.join(store.folder, "picture.json")
    lib.also_needs(frozen)
    if not os.path.exists(frozen):
        fights, windows = signals(group(data.search))
        freeze(frozen, picture.choose(windows, fights, game.fps, bars.pixel_longest_flat_s))
    choice = thaw(frozen)
    out = {"choice": choice, "measures": None, "usable": False, "fights": []}
    log("picture: %s" % choice)
    wins, losses = group(data.wins), group(data.losses)
    if choice is None:
        return out
    (win_rows, win_windows), (loss_rows, loss_windows) = signals(wins), signals(losses)
    out["measures"] = picture.measure(win_windows + loss_windows, win_rows, loss_rows, choice, game.fps)
    out["windows"] = sum(len(w) for w in win_windows + loss_windows)
    out["usable"] = usable(out["measures"], bars)
    for (r, f), rows in zip(wins + losses, win_rows + loss_rows):
        out["fights"].append({"rec": r.id, "won": f["won"], "total": float(np.sum(picture.total(rows, choice))), "seconds": (f["end"] - f["entrance"]) / game.fps, "points": f["points"]})
    log("picture: %s, usable: %s" % (out["measures"], out["usable"]))
    return out

"""plan.md's steps in order: search, freeze, held-out test, agents, later bosses, and the picture test if the rule asks for it."""

import os
from dataclasses import dataclass

import numpy as np

from . import picture
from .fights import Desync
from .measures import follow, held_out
from .readout import Library, Readout, freeze, thaw
from .rule import outcome, usable
from .search import fight_of, search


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


def follows(f, bars):
    """Whether the readout went with a won fight: it fell at least 5 times and was empty at its last fall."""
    return f["falls"] >= 5 and f["left_last_fall"] <= bars.empty


def run(store, machine, game, proto, bars, data, log=print):
    frozen = os.path.join(store.folder, "readout.json")
    lib = Library(data.load, {*data.wins, *data.losses}, frozen)

    if not os.path.exists(frozen):
        parts, report = search(store, machine, game, proto, [lib.open(n) for n in data.search], data.stage, log)
        freeze(frozen, {"parts": parts, "search": report})
    what = thaw(frozen)
    parts = what["parts"]
    out = {"parts": parts, "search": what["search"], "measures": None, "n": None, "held": None, "agents": None, "later": None, "picture": None}
    log("readout: %s" % (parts or "none"))

    if parts:
        readout = Readout(parts)
        wins, losses = [lib.open(n) for n in data.wins], [lib.open(n) for n in data.losses]
        out["measures"], out["n"], out["held"] = held_out(store, machine, game, proto, bars, wins, losses, data.stage, readout, "first")
        log("held out: %s" % out["measures"])
    out["outcome"] = outcome(out["measures"], bars)
    log("outcome: %s" % out["outcome"])
    if parts:
        out["agents"] = agents(store, machine, game, lib, data, readout, log)
        out["later"] = later(store, machine, game, proto, bars, lib, data, readout, log)
    if out["outcome"] != "found":
        out["picture"] = picture_test(store, machine, game, proto, bars, lib, data, log)
    return out


def _followed(store, machine, game, lib, names, readout, log):
    """(name, its fights) for each different recording that replays, and the names left out with the reason."""
    seen, out, left = set(), [], []
    for name in names:
        try:
            rec = lib.open(name)
            if rec.key in seen:
                left.append((name, "the same game as another"))
                continue
            seen.add(rec.key)
            out.append((name, follow(store, machine, game, rec, readout, "first")))
        except (Desync, ValueError) as e:
            left.append((name, str(e)))
            log("left out: %s" % e)
    return out, left


def agents(store, machine, game, lib, data, readout, log):
    got, left = _followed(store, machine, game, lib, data.agents, readout, log)
    first = [(n, next((f for f in fs if f["stage"] == data.stage), None)) for n, fs in got]
    return {"games": len(got), "fights": [{"rec": n, **f} for n, f in first if f], "left_out": left}


def later(store, machine, game, proto, bars, lib, data, readout, log):
    """The readout on the next boss and on the older recordings, and a search of its own for the next boss if it doesn't
    follow every won fight there."""
    stage = data.stage + 1
    out = {"second": [], "older": [], "left_out": [], "search": None, "parts": None, "measures": None, "n": None}
    for name in (*data.second_search, *data.second_test):
        f = next(f for f in follow(store, machine, game, lib.open(name), readout, "first") if f["stage"] == stage)
        out["second"].append({"rec": name, "follows": follows(f, bars), **f})
    if out["second"]:
        used = readout
        if not all(f["follows"] for f in out["second"]):
            log("the readout doesn't follow the next boss: searching it")
            found = store.json("second-search", lambda: search(store, machine, game, proto, [lib.open(n) for n in data.second_search], stage, log))
            out["parts"], out["search"] = found
            used = Readout(out["parts"]) if out["parts"] else None
        if used:
            tag = "first" if used is readout else "second"
            out["measures"], out["n"], _ = held_out(store, machine, game, proto, bars, [lib.open(n) for n in data.second_test], [], stage, used, tag)
    got, out["left_out"] = _followed(store, machine, game, lib, data.older, readout, log)
    out["older"] = [{"rec": n, "follows": follows(f, bars) if f["won"] else None, **f} for n, fs in got for f in fs]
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
        freeze(frozen, picture.choose(windows, fights, game.fps))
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

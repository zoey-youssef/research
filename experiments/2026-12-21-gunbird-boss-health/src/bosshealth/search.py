"""plan.md, steps 2 and 3: the numbers that move only when shots land, and which of them are the health."""

from dataclasses import replace

import numpy as np

from .change import Script, frames_to_clear
from .fights import find_fights, quiet, scan, spaced, tally_fight, window_all
from .readout import Readout


class Moves(RuntimeError):
    """Every fight has numbers that fit, but at other addresses in each: plan.md allows a readout that finds the boss's
    record by a marker, which isn't written (it would be a change to src/)."""


def frames(game, seconds):
    return round(seconds * game.fps)


def fight_of(store, machine, game, rec, stage):
    """The first fight at ``stage`` cleared stages of a recording, or None."""
    found = store.json("fights/" + rec.key, lambda: find_fights(game, scan(machine, game, rec)["flags"]))
    return next((f for f in found if f["stage"] == stage), None)


def collect(store, machine, game, proto, recs, stage, wide):
    """Every fight's windows and its pass over the whole fight."""
    out = []
    length = frames(game, proto.wide_window_s if wide else proto.window_s)
    skip = frames(game, proto.skip_s)
    for rec in recs:
        fight = fight_of(store, machine, game, rec, stage)
        if fight is None or not fight["won"]:
            raise RuntimeError("%s has no won fight at stage %d to search" % (rec.id, stage))
        cuts = spaced(fight, frames(game, proto.every_s))
        name = "%s-%d" % (rec.key, stage)
        tally = store.arrays("tally/" + name, lambda rec=rec, fight=fight, cuts=cuts: tally_fight(machine, game, rec, fight, cuts, lambda f, state: store.state("%s-%d" % (rec.key, f), lambda: state)))
        windows = []
        for at in cuts:
            masks = rec.masks[at : at + length]
            if len(masks) < length:
                continue

            def make(at=at, masks=masks, rec=rec):
                arms = []
                for m in (masks, quiet(game, masks)):
                    got = window_all(machine, game, store.state("%s-%d" % (rec.key, at)), m, skip)
                    if got is None:
                        return {"hit": np.array(True)}
                    arms.append(got)
                return {"hit": np.array(False), **{"%s_%s_%d" % (move, arm, v): np.packbits(arms[a][k][v]) for a, arm in enumerate(("with", "without")) for k, move in enumerate(("fell", "rose")) for v in range(len(game.views))}}

            windows.append((at, store.arrays("windows/%s-%d-%d" % (name, at, length), make)))
        out.append({"rec": rec, "fight": fight, "tally": tally, "windows": [(at, w) for at, w in windows if not w["hit"]], "hit": sum(bool(w["hit"]) for _, w in windows)})
    return out


def candidates(game, proto, fights, wide):
    """The numbers that pass step 2's three rules, the likeliest first. Readings that share bytes and move in the same
    windows are one number: the first of them stays."""
    limit = proto.wide_max_without if wide else proto.max_without
    total = sum(len(f["windows"]) for f in fights)
    found = []
    if not total:
        return found, total
    size = {v: len(fights[0]["tally"]["max_%d" % v]) for v in range(len(game.views))}
    for v, view in enumerate(game.views):
        for down in (True, False):
            move, back = ("fell", "up") if down else ("rose", "down")

            def bits(arm, v=v, move=move):
                return [np.stack([np.unpackbits(w["%s_%s_%d" % (move, arm, v)], count=size[v]) for _, w in f["windows"]]) if f["windows"] else np.zeros((0, size[v]), np.uint8) for f in fights]

            with_, without = bits("with"), bits("without")
            n_with = sum(b.sum(0, dtype=np.int64) for b in with_)
            n_without = sum(b.sum(0, dtype=np.int64) for b in without)
            n_fights = sum(b.any(0).astype(np.int64) for b in with_)
            refills = np.max([f["tally"]["%s_%d" % (back, v)] for f in fights], axis=0)
            ok = (n_with >= proto.min_windows) & (n_fights >= min(proto.min_fights, len(fights))) & (n_without <= limit * total) & (refills <= proto.max_refills)
            for i in np.flatnonzero(ok):
                seen = np.concatenate([b[:, i] for b in with_])
                kill = min(int(f["tally"]["max_%d" % v][i]) for f in fights)
                found.append({"view": v, "width": view.width, "order": view.order, "offset": int(i) * view.step, "down": down, "kill": 0 if down else kill, "falls": int(n_with[i]), "without": int(n_without[i]), "refills": int(refills[i]), "seen": np.packbits(seen).tobytes().hex()})
    found.sort(key=lambda c: (-c["falls"], c["refills"], c["view"], c["offset"], not c["down"]))
    kept = []
    for c in found:
        if not any(k["seen"] == c["seen"] and k["down"] == c["down"] and overlap(k, c) for k in kept):
            kept.append(c)
    return kept, total


def overlap(a, b):
    return a["offset"] < b["offset"] + b["width"] and b["offset"] < a["offset"] + a["width"]


def moved_apart(store, machine, game, proto, fights, log):
    """When no address passes for all fights: whether at least 3 fights have, each on its own, a number that passes the change
    test (at most 10 numbers of each are tried)."""
    one = replace(proto, min_windows=3, min_fights=1, max_without=0.0, test_passes=min(2, proto.test_states))
    own = []
    for f in fights:
        if len(own) == 3:
            break
        for c in candidates(game, one, [f], False)[0][:10]:
            if test_change(store, machine, game, one, [f], c)[0]:
                own.append((f["rec"].id, hex(c["offset"])))
                log("  %s alone: %s passes" % own[-1])
                break
    return own if len(own) == 3 else []


def test_change(store, machine, game, proto, fights, c):
    """Whether the stage clear comes sooner with the health at 1 than with it lowered by 1, from savestates of windows in
    which the number moved: the first such window in the first, middle and last fight that has one."""
    r = Readout([c])
    n, options = 0, []
    seen = np.unpackbits(np.frombuffer(bytes.fromhex(c["seen"]), np.uint8))
    for f in fights:
        own = [at for (at, _), s in zip(f["windows"], seen[n : n + len(f["windows"])]) if s]
        n += len(f["windows"])
        options.append((f, own))
    options = [(f, own) for f, own in options if own]
    picks = sorted({round(i * (len(options) - 1) / max(proto.test_states - 1, 1)) for i in range(proto.test_states)})
    chosen = [(options[i][0], options[i][1][0]) for i in picks]
    # Fewer fights than states: later windows of the same fights.
    spare = [(f, at) for f, own in options for at in own[1:]]
    chosen += spare[: proto.test_states - len(chosen)]
    rows = []
    for f, at in chosen:
        key = "change/%s-%d-%s%d%s-%x-%s-%d" % (f["rec"].key, at, "f" if c["down"] else "r", c["width"], c["order"], c["offset"], c["kill"], proto.cap)

        def make(f=f, at=at):
            state = store.state("%s-%d" % (f["rec"].key, at))
            machine.load(state)
            mem = machine.ram().copy()
            one, less = r.writes(mem, "one"), r.writes(mem, "less")
            if r.value(mem) < 3:
                return {"left": r.value(mem)}
            script = Script(game, f["rec"], f["fight"], at)
            return {"left": r.value(mem), "one": frames_to_clear(machine, game, state, one, script, proto.cap), "less": frames_to_clear(machine, game, state, less, script, proto.cap)}

        rows.append({"rec": f["rec"].id, "at": at, **store.json(key, make)})
    good = sum("one" in r and r["less"] - r["one"] >= proto.sooner for r in rows)
    return good >= proto.test_passes, rows


def search(store, machine, game, proto, recs, stage, log=print):
    """Steps 2 and 3: the readout's parts ([] when nothing is found) and what was tried."""
    report = {"passes": []}
    for wide in (False, True):
        fights = collect(store, machine, game, proto, recs, stage, wide)
        found, total = candidates(game, proto, fights, wide)
        hit = sum(f["hit"] for f in fights)
        log("search (stage %d%s): %d windows, %d dropped, %d numbers fit" % (stage, ", wide" if wide else "", total, hit, len(found)))
        parts, tried = [], []
        for c in found[: proto.max_tested]:
            if len(parts) == proto.max_parts:
                break
            if any(overlap(c, p) for p in parts):
                continue
            ok, rows = test_change(store, machine, game, proto, fights, c)
            shown = {k: c[k] for k in ("width", "order", "offset", "down", "kill", "falls", "without", "refills")}
            same = next((p["offset"] for p in parts if p["seen"] == c["seen"]), None)
            tried.append({**shown, "passed": ok, "same_windows_as": same, "rows": rows})
            log("  0x%x (%d bytes, %s): falls in %d, %s" % (c["offset"], c["width"], "down" if c["down"] else "up", c["falls"], "PASSED" if ok else "no"))
            if ok:
                parts.append(c)
        report["passes"].append({"wide": wide, "windows": total, "dropped": hit, "fit": len(found), "tried": tried})
        if parts:
            return [{k: p[k] for k in ("width", "order", "offset", "down", "kill")} for p in parts], report
        if not wide:
            narrow = fights
    own = moved_apart(store, machine, game, proto, narrow, log)
    if own:
        raise Moves("no address holds the health in every fight, but single fights have one of their own (%s): the boss's record moves" % ", ".join("%s: %s" % o for o in own))
    return [], report

"""plan.md, steps 2 to 3b: the numbers that fall only when shots land, which of them are parts of the boss, and how each part
looks when it leaves."""

import hashlib
import json
from collections import Counter
from dataclasses import replace

import numpy as np

from .change import Script, drive
from .fights import find_fights, quiet, replay, scan, spaced, tally_fight, window_all
from .memory import View
from .readout import turned, write

LEAD = 10
"""How many frames before an address's first fall its savestate is cut, if it already stood still then."""


def frames(game, seconds):
    return round(seconds * game.fps)


def fight_of(store, machine, game, rec, stage):
    """The first fight at ``stage`` cleared stages of a recording, or None."""
    found = store.json("fights/" + rec.key, lambda: find_fights(game, scan(machine, game, rec)))
    return next((f for f in found if f["stage"] == stage), None)


def cut(store, machine, rec, at):
    """Saves the savestates at the frames ``at`` that aren't there yet."""
    need = {f for f in at if not store.has_state("%s-%d" % (rec.key, f))}
    if need:
        for f, _ in replay(machine, rec, max(need)):
            if f in need:
                store.state("%s-%d" % (rec.key, f), machine.save)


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
                out = {"hit": np.array(False)}
                for arm, m in (("with", masks), ("without", quiet(game, masks))):
                    got = window_all(machine, game, store.state("%s-%d" % (rec.key, at)), m, skip)
                    if got is None:
                        return {"hit": np.array(True)}
                    fell, rose, cleared = got
                    if arm == "without":  # a part that leaves is emptied in one fall
                        fell = [f & ~c for f, c in zip(fell, cleared)]
                    for v in range(len(game.views)):
                        out["fell_%s_%d" % (arm, v)] = np.packbits(fell[v])
                        out["rose_%s_%d" % (arm, v)] = np.packbits(rose[v])
                return out

            windows.append((at, store.arrays("windows/%s-%d-%d" % (name, at, length), make)))
        out.append({"rec": rec, "fight": fight, "tally": tally, "windows": [(at, w) for at, w in windows if not w["hit"]], "hit": sum(bool(w["hit"]) for _, w in windows)})
    return out


def overlap(a, b):
    return a["offset"] < b["offset"] + b["width"] and b["offset"] < a["offset"] + a["width"]


def candidates(game, proto, fights, wide):
    """The numbers that pass step 2's three rules, the likeliest first. Readings that share bytes and move in the same
    windows are one number: the first of them stays."""
    limit = proto.wide_max_without if wide else proto.max_without
    total = sum(len(f["windows"]) for f in fights)
    found = []
    if not total:
        return found, total
    score = {"offset": game.score.offset, "width": game.score.width}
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
                c = {"view": v, "width": view.width, "order": view.order, "offset": int(i) * view.step, "down": down, "kill": 0 if down else kill, "falls": int(n_with[i]), "without": int(n_without[i]), "refills": int(refills[i]), "seen": np.packbits(seen).tobytes().hex()}
                if not overlap(c, score):
                    found.append(c)
    found.sort(key=lambda c: (-c["falls"], c["refills"], c["view"], c["offset"], not c["down"]))
    kept, by = [], {}
    for c in found:
        alike = by.setdefault((c["seen"], c["down"]), [])
        if not any(overlap(k, c) for k in alike):
            alike.append(c)
            kept.append(c)
    return kept, total


def courses(store, machine, f, cands):
    """Each candidate's health after every frame of a fight, from its entrance: an array of frames by candidates."""
    rec, fight = f["rec"], f["fight"]
    what = [[c[k] for k in ("width", "order", "offset", "down", "kill")] for c in cands]
    key = hashlib.sha1(json.dumps(what).encode()).hexdigest()[:16]
    views = [View(c["width"], c["order"], 1) for c in cands]

    def make():
        out = np.zeros((fight["end"] - fight["entrance"] + 1, len(cands)), np.int64)
        for n, mem in replay(machine, rec, fight["end"]):
            if n >= fight["entrance"]:
                out[n - fight["entrance"]] = [turned(c, v.signed(mem, c["offset"])) for c, v in zip(cands, views)]
        return {"course": out}

    return store.arrays("courses/%s-%d-%s" % (rec.key, fight["stage"], key), make)["course"]


def first_fall(course):
    """The index of the first fall from 3 or more, or None."""
    at = np.flatnonzero((course[1:] < course[:-1]) & (course[:-1] >= 3)) + 1
    return int(at[0]) if len(at) else None


def state_before(fight, course):
    """The frame of the savestate for a candidate's test: up to `LEAD` frames before its first fall, with the same value."""
    fall = first_fall(course)
    if fall is None:
        return None
    at = fall - 1
    while at > 0 and fall - at < LEAD and course[at - 1] == course[fall - 1]:
        at -= 1
    return fight["entrance"] + at


def key_of(c):
    return "%s%d%s-%x-%d" % ("f" if c["down"] else "r", c["width"], c["order"], c["offset"], c["kill"])


def turret_test(store, machine, game, proto, rec, at, c):
    """Set to 1, does the part die at the next hit? True if the score is the same as with 1 less until the number falls, and
    higher within a second of that."""

    def make():
        state = store.state("%s-%d" % (rec.key, at))
        view = View(c["width"], c["order"], 1)
        runs, falls = [], []
        machine.load(state)
        left = turned(c, view.signed(machine.ram(), c["offset"]))
        for new in (1, left - 1):
            machine.poke(state, [write(c, new)])
            before, scores, fall = new, [], None
            for i, mask in enumerate(rec.masks[at : at + frames(game, proto.window_s)]):
                machine.run(mask)
                mem = machine.ram()
                now = turned(c, view.signed(mem, c["offset"]))
                if fall is None and now < before:
                    fall = i
                before = now
                scores.append(game.score.read(mem))
            runs.append(scores)
            falls.append(fall)
        fall = min((f for f in falls if f is not None), default=None)
        one, less = runs
        more = [a - b for a, b in zip(one[fall : fall + frames(game, 1)], less[fall:])] if fall is not None and one[:fall] == less[:fall] else []
        within = next((i for i, m in enumerate(more) if m > 0), None)
        return {"left": left, "dies": within is not None, "points": more[within] if within is not None else 0, "within": within}

    return store.json("turret/%s-%d-%s" % (rec.key, at, key_of(c)), make)


def core_test(store, machine, game, proto, rec, fight, at, c):
    """The frames to the stage clear with the number at 1, and with 1 less."""

    def make():
        state = store.state("%s-%d" % (rec.key, at))
        machine.load(state)
        left = turned(c, View(c["width"], c["order"], 1).signed(machine.ram(), c["offset"]))
        script = Script(game, rec, fight, at)
        return {k: drive(machine, game, state, script, proto.cap, [write(c, new)]) for k, new in (("one", 1), ("less", left - 1))}

    return store.json("core/%s-%d-%s-%d" % (rec.key, at, key_of(c), proto.cap), make)


def spread(items, n):
    """``n`` of the items, the first and the last included."""
    return [items[i] for i in sorted({round(i * (len(items) - 1) / max(n - 1, 1)) for i in range(n)})] if items else []


def addresses_differ(store, machine, game, proto, fights):
    """[(recording, offset)] when at least 3 fights have, each on its own, a number that passes the turret test, and not all at
    one offset: the boss's record moves between games."""
    if len(fights) < 3:
        return []
    one, own = replace(proto, min_windows=2, min_fights=1, max_without=0.0), []
    for f in fights:
        cands = candidates(game, one, [f], False)[0][:10]
        if not cands:
            continue
        course = courses(store, machine, f, cands)
        at = [state_before(f["fight"], course[:, i]) for i in range(len(cands))]
        cut(store, machine, f["rec"], [a for a in at if a is not None])
        good = next((c for c, a in zip(cands, at) if a is not None and turret_test(store, machine, game, proto, f["rec"], a, c)["dies"]), None)
        if good:
            own.append((f["rec"].id, good["offset"]))
    return own if len(own) >= 3 and len({o for _, o in own}) > 1 else []


def gaps(parts):
    """Empty places where the parts found sit at a regular spacing, as in a table of records: {"spacing", "missing"} or None."""
    at = sorted(p["offset"] for p in parts)
    if len(at) < 3:
        return None
    (step, n), *_ = Counter(b - a for a, b in zip(at, at[1:])).most_common(1)
    if n < 2 or step < 4:
        return None
    # The largest group on one grid is the table.
    grid = Counter(a % step for a in at).most_common(1)[0][0]
    table = [a for a in at if a % step == grid]
    return {"spacing": step, "missing": [a for a in range(table[0], table[-1], step) if a not in table]}


def test_all(store, machine, game, proto, fights, found, turret_frames, core_frames):
    """Step 3 on the candidates in order: (parts, a row for each tested, [(offset, why)] for the untested, the frames the turret
    tests and the core tests took)."""
    first = found[: proto.turret_tests]
    untested = [(c["offset"], "past the %d addresses tested" % proto.turret_tests) for c in found[proto.turret_tests :]]
    course = [courses(store, machine, f, first) for f in fights] if first else []
    places = []
    for i in range(len(first)):
        at = [(f, state_before(f["fight"], course[k][:, i])) for k, f in enumerate(fights)]
        places.append(spread([(f, a) for f, a in at if a is not None], proto.test_states))
    for f in fights:
        cut(store, machine, f["rec"], {a for p in places for g, a in p if g is f})
    parts, tried, spent, failed, short = [], [], 0, 0, 0
    for i, c in enumerate(first):
        if any(overlap(c, p) for p in parts):
            continue
        twin = next((p for p in parts if all(np.array_equal(k[:, i], k[:, p["index"]]) for k in course)), None)
        row = {**{k: c[k] for k in ("width", "order", "offset", "down", "kill", "falls", "without", "refills")}, "copy_of": twin and twin["offset"], "turret": None, "core": None, "rows": []}
        if twin:
            tried.append(row)
            continue
        if len(places[i]) < proto.test_passes:
            untested.append((c["offset"], "it held 3 or more before a fall in %d fights only" % len(places[i])))
            continue
        if short >= turret_frames:
            untested.append((c["offset"], "the turret tests' limit was reached"))
            continue
        short += 2 * frames(game, proto.window_s) * len(places[i])
        row["rows"] = [{"rec": f["rec"].id, "at": a, **turret_test(store, machine, game, proto, f["rec"], a, c)} for f, a in places[i]]
        row["turret"] = sum(r["dies"] for r in row["rows"]) >= proto.test_passes
        if (row["turret"] or failed < proto.core_tests) and spent < core_frames:
            failed += not row["turret"]
            for r, (f, a) in zip(row["rows"], places[i]):
                r.update(core_test(store, machine, game, proto, f["rec"], f["fight"], a, c))
                spent += r["one"] + r["less"]
            row["core"] = sum(r["less"] - r["one"] >= proto.sooner for r in row["rows"]) >= proto.test_passes
        tried.append(row)
        if row["turret"] or row["core"]:
            paid = [r for r in row["rows"] if r["dies"]] if row["turret"] else []
            pays = {"points": min(r["points"] for r in paid), "within": max(r["within"] for r in paid)} if paid else None
            parts.append({**c, "index": i, "core": bool(row["core"]), "pays": pays})
        elif row["core"] is None:
            untested.append((c["offset"], "failed the turret test, and the core tests' limit was reached"))
    return parts, tried, untested, short, spent


def watch(store, machine, game, proto, f, parts):
    """For step 3b: each part's health and the bytes around it, after every frame of the fight ("shots") and of the same fight
    played from its entrance without shots ("quiet")."""
    rec, fight = f["rec"], f["fight"]
    key = hashlib.sha1(json.dumps([key_of(p) for p in parts]).encode()).hexdigest()[:16]
    size = None

    def look(mem, rows):
        nonlocal size
        size = len(mem)
        at = np.array([[p["offset"] + d for d in range(-proto.near, proto.near + 1)] for p in parts])
        rows[0].append([turned(p, View(p["width"], p["order"], 1).signed(mem, p["offset"])) for p in parts])
        rows[2].append(game.score.read(mem))
        rows[1].append(np.where((at >= 0) & (at < size), np.asarray(mem)[at.clip(0, size - 1)], 0).astype(np.uint8))

    def make():
        shots, still = ([], [], []), ([], [], [])
        for n, mem in replay(machine, rec, fight["end"]):
            if n >= fight["entrance"]:
                look(mem, shots)
        drive(machine, game, store.state("%s-%d" % (rec.key, fight["entrance"])), Script(game, rec, fight, fight["entrance"], shots=False), proto.cap, each=lambda mem: look(mem, still))
        return {"shots": np.array(shots[0]), "shots_near": np.array(shots[1]), "score": np.array(shots[2]), "quiet": np.array(still[0]), "quiet_near": np.array(still[1])}

    cut(store, machine, rec, [fight["entrance"]])
    return store.arrays("watch/%s-%d-%s-%d" % (rec.key, fight["stage"], key, proto.cap), make)


def learn(store, machine, game, proto, fights, parts, log=print):
    """Step 3b: the parts with their starting value, usual hits and marker, core or turret; and for each what it did without shots."""
    seen = [watch(store, machine, game, proto, f, parts) for f in fights]
    out, report = [], []
    for i, p in enumerate(parts):
        starts, sizes, lasts = Counter(), Counter(), []
        for w in seen:
            v = w["shots"][:, i]
            fall = first_fall(v)
            if fall is not None:
                starts[int(v[fall - 1])] += 1
                empty = np.flatnonzero(v[fall:] == 0)
                life = v[fall - 1 : fall + int(empty[0])] if len(empty) else v[fall - 1 :]
                falls = life[:-1] - life[1:]
                sizes.update(falls[falls > 0].tolist())
                # The fall that emptied it, and the points that came with it.
                at = fall + int(empty[0]) if len(empty) else None
                lasts.append(at and (int(life[-1]), int(w["score"][min(at + (p["pays"] or {"within": 0})["within"], len(v) - 1)] - w["score"][at - 1])))
            else:
                lasts.append(None)
        start = max(starts, key=lambda s: (starts[s], s))
        twice = [s for s, n in sizes.items() if n > 1] or list(sizes) or [start]
        hit = max(twice)
        # A turret that soaks up shots brings the stage clear sooner too, but the boss can be beaten without it.
        killed = [n is not None and (n[1] >= p["pays"]["points"] if p["pays"] else n[0] <= hit) for n in lasts]
        core = p["core"] and all(killed)
        part = {**{k: p[k] for k in ("width", "order", "offset", "down", "kill", "pays")}, "core": core, "start": start, "hit": hit}
        ends = {"cleared": 0, "stands": 0, "never there": 0}
        for w in seen:
            v = w["quiet"][:, i]
            there = np.flatnonzero(v == start)
            ends["never there" if not len(there) else "stands" if v[-1] >= start else "cleared"] += 1
        part["marker"], tests = marker(store, machine, game, proto, fights, seen, i, part) if ends["stands"] else (None, [])
        out.append(part)
        log("  0x%x (%d bytes, %s): %s of %d" % (p["offset"], p["width"], "down" if p["down"] else "up", "core" if core else "turret", start))
        report.append({"offset": p["offset"], "without_shots": ends, "marker_tests": tests, "starts": sorted(starts.items()), "passed_core_test": p["core"], "killed_in": sum(killed), "fights": len(killed)})
    return out, report


def marker_bytes(game, proto, seen, i, part):
    """The bytes, nearest first and as {"offset", "value"}, with one value from the part's first hit to its last in every fight, and another one a second after it is
    destroyed and at the end of every fight without shots in which its counter stands."""
    good, value = np.ones(2 * proto.near + 1, bool), None
    good[proto.near : proto.near + part["width"]] = False  # its own bytes
    for w in seen:
        v, near = w["shots"][:, i], w["shots_near"][:, i]
        fall = first_fall(v)
        if fall is None:
            continue
        falls = np.flatnonzero((v[fall:] < v[fall - 1 : -1]) & (v[fall - 1 : -1] - v[fall:] <= part["hit"])) + fall
        empty = np.flatnonzero(v[fall:] == 0)
        last = int(falls[-1]) if not len(empty) else fall + int(empty[0])
        life = near[fall - 1 : max(last, fall)]
        value = life[0] if value is None else value
        good &= (life == value).all(0)
        if len(empty) and last + frames(game, 1) < len(near):
            good &= near[last + frames(game, 1)] != value
    if value is None:
        return []
    for w in seen:
        v = w["quiet"][:, i]
        if (v == part["start"]).any() and v[-1] >= part["start"]:
            good &= w["quiet_near"][-1, i] != value
    at = np.flatnonzero(good) - proto.near
    return [{"offset": part["offset"] + int(d), "value": int(value[d + proto.near])} for d in sorted(at, key=lambda d: (abs(d), d))]


def marker(store, machine, game, proto, fights, seen, i, part):
    """The part's marker or None, and a row for each byte tried (plan.md, "Success criteria"). In fights without shots, the
    shots fired just before the byte changes must hit the part, and those fired after must not: else it has nothing to do with
    the part's leaving."""
    length, tried = frames(game, proto.marker_window_s), {}
    for m in marker_bytes(game, proto, seen, i, part):
        when = []
        for f, w in zip(fights, seen):
            v, near = w["quiet"][:, i], w["quiet_near"][:, i, m["offset"] - part["offset"] + proto.near]
            there = np.flatnonzero((v == part["start"]) & (near == m["value"]))
            off = there[0] + np.flatnonzero(near[there[0] :] != m["value"]) if len(there) else []
            if len(off) and v[-1] >= part["start"]:
                when.append((f, int(off[0]), len(v)))
        when = when[: proto.test_states]
        key = tuple(c for _, c, _ in when)
        if key not in tried:
            if len(tried) == proto.marker_bytes:
                break
            rows = []
            for f, c, end in when:
                # Without room for a second after the change, the stage was cleared: the last frame then.
                before, after = max(c - length, 0), min(c + frames(game, 1), end - 1)
                rows.append({"rec": f["rec"].id, "at": c, **{k: shoot(store, machine, game, f, part, a, b) for k, a, b in (("before", before, c - before), ("after", after, length))}})
            tried[key] = {"offset": m["offset"], "rows": rows, "good": sum(r["before"] for r in rows) >= proto.test_passes and not any(r["after"] for r in rows)}
        if tried[key]["good"]:
            return m, list(tried.values())
    return None, list(tried.values())


def shoot(store, machine, game, f, part, at, n):
    """Whether shots hit the part within ``n`` frames, fired from ``at`` frames into the fight on, which had none until then."""
    rec, fight = f["rec"], f["fight"]
    script, view = Script(game, rec, fight, fight["entrance"], shots=False), View(part["width"], part["order"], 1)
    key = "%s-%d-quiet-%d" % (rec.key, fight["entrance"], at)

    def state():
        first = store.state("%s-%d" % (rec.key, fight["entrance"]))
        if at == 0:
            return first
        drive(machine, game, first, script, at)
        return machine.save()

    def make():
        start, course = store.state(key, state), []
        machine.load(start)
        course.append(turned(part, view.signed(machine.ram(), part["offset"])))
        drive(machine, game, start, Script(game, rec, fight, fight["entrance"] + at), n, each=lambda mem: course.append(turned(part, view.signed(mem, part["offset"]))) and None)
        moved = next((b for a, b in zip(course, course[1:]) if a != b), course[0])
        return 0 < moved < course[0]

    return store.json("shoot/%s-%d-%s" % (key, n, key_of(part)), make)


def search(store, machine, game, proto, recs, stage, log=print, later=False):
    """Steps 2 to 3b: the readout's parts ([] when nothing is found) and what was tried."""
    report = {"passes": [], "moves": [], "parts": [], "gaps": None, "turret_frames": 0, "core_frames": 0}
    short, long = (proto.turret_frames_later, proto.core_frames_later) if later else (proto.turret_frames, proto.core_frames)
    for wide in (False, True):
        fights = collect(store, machine, game, proto, recs, stage, wide)
        found, total = candidates(game, proto, fights, wide)
        hit = sum(f["hit"] for f in fights)
        log("search (stage %d%s): %d windows, %d dropped, %d numbers fit" % (stage, ", wide" if wide else "", total, hit, len(found)))
        parts, tried, untested, a, b = test_all(store, machine, game, proto, fights, found, short - report["turret_frames"], long - report["core_frames"])
        report["turret_frames"] += a
        report["core_frames"] += b
        report["passes"].append({"wide": wide, "windows": total, "dropped": hit, "fit": len(found), "tried": tried, "untested": untested})
        if parts:
            parts, report["parts"] = learn(store, machine, game, proto, fights, parts, log)
            report["gaps"] = gaps(parts)
            return parts, report
        if not wide:
            narrow = fights
    report["moves"] = addresses_differ(store, machine, game, proto, narrow)
    if report["moves"]:
        log("the boss's numbers sit at other addresses in each fight: %s" % report["moves"])
    return [], report

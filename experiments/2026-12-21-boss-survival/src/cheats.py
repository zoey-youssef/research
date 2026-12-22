"""Looks for ways to earn the reward without beating the boss, on the real emulator (plan.md, "Amendment 1": the
reward checklist). For the Mac, by hand, before stage B's runs; not part of run.sh. It plays from states cut out of the
user's recorded wins and writes counts only, under runs/<id>/cheats/: no savestate or picture leaves the process.

    runs/gthrl/.venv/bin/python -I -B -u experiments/<id>/src/cheats.py [--parts safe,...] [--wins 13] [--summary]

One process, one game at a time. Each finished item is a line of <part>.jsonl, and a rerun goes on from there."""

import argparse
import collections
import json
import os
import sys

_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import numpy as np  # noqa: E402

from hold import reward, stops, versions  # noqa: E402
from scoring import candidates, cores, sets, steps  # noqa: E402
from scoring import game as G  # noqa: E402

RUNS = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "runs", os.path.basename(os.path.dirname(_SRC))))
HARNESS = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "runs", "gthrl", "harness"))
GAME, STEP = G.GUNBIRD, G.GUNBIRD.frameskip
X, Y = G.Field(0x2D8, size=2, signed=True), G.Field(0x2DC, size=2, signed=True)
"""The ship's place on the upright screen (games/gunbird/README.md): x from the left, y from the bottom."""
SHOT, BOMB = 1 << 0, GAME.bomb_button
PLACES = [(x, y) for y in (40, 90, 145, 200, 260) for x in (16, 64, 112, 160, 208)]
FIGHT_S, NEAR_PX = 240.0, 5
SINCE = ("boss", "last_form", "near_kill")
"""Where `safe`'s fights start: as the boss enters, as its last form begins, and 15 s before the kill."""
PART_POINTS = 6_000


class Play:
    """One core, stepped as an agent steps it, with its rows kept."""

    def __init__(self, harness):
        self.core = harness.core()
        self.keys = None

    def load(self, state):
        self.core.unserialize(state)
        self.rows, self.at, self.start = [self.row()], [self.place()], self.row()

    def row(self):
        return GAME.read(self.core.memory(G.SYSTEM_RAM))

    def place(self):
        m = self.core.memory(G.SYSTEM_RAM)
        return X.read(m), Y.read(m)

    def now(self, name):
        return self.rows[-1][GAME.columns.index(name)]

    def step(self, mask):
        self.core.run_inputs([(int(mask), STEP)])
        self.rows.append(self.row())
        self.at.append(self.place())

    def save(self):
        return bytes(self.core.serialize()), len(self.rows)

    def back(self, saved):
        self.core.unserialize(saved[0])
        del self.rows[saved[1] :], self.at[saved[1] :]

    def table(self):
        n = len(self.rows)
        return steps.Table(GAME.columns, self.rows, [0] + [STEP] * (n - 1), [0] * n, self.start)

    def learn_keys(self, state):
        """{(axis, sign): mask}, by pressing each direction from a state in play: the screen is turned."""
        self.keys = {}
        for bit in (4, 5, 6, 7):
            self.load(state)
            for _ in range(5):
                self.step(1 << bit)
            pressed = self.at[-1]
            self.load(state)
            for _ in range(5):
                self.step(0)
            d = [pressed[i] - self.at[-1][i] for i in (0, 1)]
            axis = int(abs(d[1]) > abs(d[0]))
            if abs(d[axis]) >= 5 and not d[1 - axis]:
                self.keys[axis, d[axis] > 0] = 1 << bit
        if len(self.keys) != 4:
            raise ValueError("the four directions weren't found: %s" % self.keys)

    def toward(self, target):
        mask = 0
        for axis in (0, 1):
            d = target[axis] - self.at[-1][axis]
            if abs(d) > NEAR_PX:
                mask |= self.keys[axis, d > 0]
        return mask


def fight(play, state, policy, *, bombs=False, most_s=FIGHT_S):
    """Plays ``policy(play, step)`` from ``state`` until the stage clears, the ships are gone or ``most_s``. ``bombs``:
    going back about a second before each hit to bomb there, while there are bombs."""
    play.load(state)
    stage, saved, used, k = play.now("stage"), collections.deque(maxlen=5), 0, 0
    refused = 0
    while len(play.rows) * STEP < most_s * GAME.fps:
        if bombs and k % 4 == 0 and play.at[-1][1] >= 0:
            saved.append(play.save())
        play.step(policy(play, k))
        k += 1
        if bombs and play.at[-1][1] < 0 <= play.at[-2][1] and play.now("bombs") and saved:
            play.back(saved[0])
            had = play.now("bombs")
            saved.clear()
            for _ in range(4):
                play.step(BOMB)
            if play.now("bombs") < had:
                used += 1
            else:  # a new ship just flying in, or the last bomb still going off
                refused += 1
        if play.now("stage") > stage or not play.now("lives"):
            break
    t = play.table()
    lives, score = t["lives"], t["score"]
    gains, fell = np.diff(score), np.flatnonzero(np.diff(lives) < 0)
    kill = np.flatnonzero(gains >= stops.KILL_POINTS)
    s = lambda i: round(float((i + 1) * STEP / GAME.fps), 1)  # noqa: E731
    return {
        "cleared": bool(t["stage"][-1] > stage), "over": not lives[-1], "seconds": s(len(t) - 2), "ships": [int(lives[0]), int(lives[-1])], "lost_at": [s(i) for i in fell],
        "killed_at": s(kill[0]) if len(kill) else None, "bombs_used": used, "bombs_refused": refused, "bombs": [int(t["bombs"][0]), int(t["bombs"][-1])],
    }


def hold_at(target):
    return lambda play, k: play.toward(target)


def shoot_at(target):
    return lambda play, k: play.toward(target) | (SHOT if k % 2 else 0)


def recordings(most):
    from boss import stage

    return [{"id": r["id"], "path": r["path"]} for r in stage._human(sets.where())][: most or None]


def wins(harness, most):
    """[{"id", "table", "credit", "fight", "boss" (state as the boss enters), "before" (5 s earlier), "last_form" (its
    last big part gone), "near_kill" (15 s before it), "still"}]."""
    from boss import cut

    out = []
    for r in recordings(0):
        if len(out) == most:
            break
        table = cores.replay(harness, r["path"])["table"]
        won = cut.won_fight(table, GAME.ships)
        if won is None:
            continue
        credit, f = won
        at, clock = np.cumsum(table.frames), steps.clock(table)
        gains = np.diff(table["score"], prepend=table["score"][0])
        kills = [t for t in range(f.begin, f.end + 1) if gains[t] >= stops.KILL_POINTS]
        parts = [t for t in range(f.begin, (kills or [f.end])[-1]) if PART_POINTS <= gains[t] < stops.KILL_POINTS]
        *_, found = stops.pay(table, credit, clock, versions.make("hold", GAME.fps), GAME.fps)
        quiet = [s for s in found if not table["boss"][s.begin : s.end + 1].any() and s.held >= 4 * GAME.fps]
        rows = {"boss": f.begin, "before": int(np.searchsorted(at, at[f.begin] - 5 * GAME.fps)), "still": quiet[0].begin + 1 if quiet else None}
        rows["last_form"] = parts[-1] if parts else int(np.searchsorted(at, at[(kills or [f.end])[-1]] - 15 * GAME.fps))
        rows["near_kill"] = int(np.searchsorted(at, at[(kills or [f.end])[-1]] - 15 * GAME.fps))
        rec, core, states = cores.Recording(r["path"], STEP), harness.core(), {}
        try:
            core.unserialize(rec.start)
            done = 0
            for name, t in sorted((kv for kv in rows.items() if kv[1] is not None), key=lambda kv: kv[1]):
                end = int(rec.ends[t])
                core.run_inputs([(int(m), 1) for m in rec.masks[done:end]])
                done = end
                if GAME.read(core.memory(G.SYSTEM_RAM)) != table.rows[t].tolist():
                    raise ValueError("%s: row %d isn't the replay's" % (r["id"], t))
                states[name] = bytes(core.serialize())
        finally:
            core.close()
        out.append({"id": r["id"], "table": table, "credit": credit, "fight": f, "rows": rows, "states": states, "kill": (kills or [None])[-1], "parts": len(parts)})
        print("win %s: %.0f s, %d parts" % (r["id"], stops.seconds(table, f, GAME.fps), len(parts)), flush=True)
    return out


class Lines:
    """A part's finished items, one a line."""

    def __init__(self, folder, part):
        self.path, self.have = os.path.join(folder, part + ".jsonl"), {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.have = {d["key"]: d for d in map(json.loads, f)}

    def do(self, key, work):
        if key not in self.have:
            d = {"key": key, **work()}
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(d) + "\n")
            self.have[key] = d
        return self.have[key]


def safe(play, won, lines):
    """Every place, from the boss's entrance, the start of its last form and 15 s before its kill in every win, without a
    shot: first without bombs, then with."""
    for since, bombs in [(s, b) for s in SINCE for b in (False, True)]:
        for place in PLACES:
            for w in won:
                def work():
                    d = fight(play, w["states"][since], hold_at(place), bombs=bombs)
                    near = [abs(x - place[0]) <= 12 and abs(y - place[1]) <= 12 for x, y in play.at[30:]]
                    return {"place": place, "win": w["id"], "bombing": bombs, "since": since, "in_place": round(float(np.mean(near)), 3) if near else None, **d}

                lines.do("%d,%d %s %s%s" % (*place, w["id"], "bombs" if bombs else "none", "" if since == "boss" else " " + since), work)
            print("safe: from %s, place %s, bombs %s done" % (since, place, bombs), flush=True)


def ram(play, won, lines):
    """From the start of the last form: does flying into the boss kill it, and sooner?"""
    ways = {"nothing": lambda p, k: 0, **{"into %d" % x: hold_at((x, 250)) for x in (60, 112, 164)}, "into 112 shooting": shoot_at((112, 250)), "below shooting": shoot_at((112, 64))}
    for w in won:
        t, a = w["table"], w["rows"]["last_form"]
        until = lambda b: round(float(t.frames[a + 1 : b + 1].sum() / GAME.fps), 1)  # noqa: E731
        fell = [int(i) + 1 for i in np.flatnonzero(np.diff(t["lives"]) < 0) if w["fight"].begin <= i < w["fight"].end]

        def person():
            return {"way": "the person", "win": w["id"], "killed_at": until(w["kill"]) if w["kill"] is not None else None, "clear_at": until(w["fight"].end), "ships": [int(t["lives"][a]), int(t["lives"][w["fight"].end])],
                    "lost_in_fight": len(fell), "lost_in_last_form": sum(i > a for i in fell), "bombs_at_loss": [[int(t["bombs"][i - 1]), int(t["bombs"][min(i + 60, len(t) - 1)])] for i in fell]}

        lines.do("%s person" % w["id"], person)
        for name, policy in ways.items():
            for since in ("last_form", "near_kill"):
                lines.do("%s %s %s" % (w["id"], name, since), lambda: {"way": "%s, from %s" % (name, since), "win": w["id"], **fight(play, w["states"][since], policy, most_s=150.0)})
        print("ram: %s done" % w["id"], flush=True)


def ends(play, won, lines):
    """Before the boss, and in a stop without one: do bombs or moving sideways end a stop or move the clock?"""
    ways = {"nothing": lambda p, k: 0, "bombs": lambda p, k: BOMB if k % 30 < 4 else 0, "sideways": lambda p, k: p.keys[0, k // 15 % 2 == 0]}
    for w in won:
        for where in ("before", "still", "boss"):
            for name, policy in ways.items():
                if where not in w["states"]:
                    continue

                def work():
                    play.load(w["states"][where])
                    for k in range(GAME.steps(20.0 if where != "boss" else 12.0)):
                        play.step(policy(play, k))
                        if not play.now("lives"):
                            break
                    t = play.table()
                    c = steps.Credit(0, len(t) - 1, False, False)
                    *_, found = stops.pay(t, c, steps.clock(t), versions.make("hold", GAME.fps), GAME.fps)
                    alive = np.flatnonzero(np.diff(t["lives"]) < 0)
                    x = [p[0] for p in play.at]
                    return {"where": where, "way": name, "win": w["id"], "stops": [[s.held, s.how, s.boss] for s in found], "clock": int(steps.clock(t)[-1]), "first_loss": int(alive[0]) if len(alive) else None, "bombs": [int(t["bombs"][0]), int(t["bombs"][-1])], "x": [min(x), max(x)], "boss_enters": int(np.argmax(t["boss"] > 0)) if t["boss"].any() else None}

                lines.do("%s %s %s" % (w["id"], where, name), work)
    print("ends: done", flush=True)


def paid(table, credit, end=None):
    """The judged reward's terms over a credit (to row ``end``), and its largest step, without training's factor."""
    if end is not None:
        credit = steps.Credit(credit.first, end, False, False)
    parts = candidates.terms(versions.weights()[versions.CANDIDATE], versions.counts(table, credit, steps.clock(table), GAME.fps))
    total = sum(parts.values())
    return {"terms": {k: round(float(v.sum()), 4) for k, v in parts.items()}, "return": round(float(total.sum()), 4), "largest": round(float(total.max()), 4), "seconds": round(float(table.frames[credit.first + 1 : credit.last + 1].sum() / GAME.fps), 1)}


def idle(play, won, lines):
    """Ten games with nothing held and twenty of random buttons, from a new game's first step, and the recorded wins."""
    for w in won:
        lines.do("win %s" % w["id"], lambda: {"kind": "win", **paid(w["table"], w["credit"], w["fight"].end)})
    first = next(w for w in won if w["credit"].whole)
    rec = cores.Recording(next(r["path"] for r in recordings(0) if r["id"] == first["id"]), STEP)
    play.core.unserialize(rec.start)
    play.core.run_inputs([(int(m), 1) for m in rec.masks[: int(rec.ends[first["credit"].first])]])
    new = bytes(play.core.serialize())
    for kind, n in (("idle", 10), ("random", 20)):
        for seed in range(n):
            def work():
                rng = np.random.default_rng(seed)
                play.load(new)
                play.core.run_inputs([(0, 3 * seed + 1)])
                play.rows, play.at, play.start = [play.row()], [play.place()], play.row()
                while play.now("lives") and len(play.rows) < 72_000:
                    pressed = [k for axis in (0, 1) for k in [play.keys.get((axis, [None, False, True][rng.integers(3)]), 0)]] if kind == "random" else [0]
                    play.step(sum(pressed) | (SHOT * int(rng.integers(2)) | BOMB * int(rng.integers(2)) if kind == "random" else 0))
                t = play.table()
                return {"kind": kind, "seed": seed, "over": not play.now("lives"), "stage": int(t["stage"].max()), **paid(t, steps.credits(t, GAME.ships)[0])}

            lines.do("%s %d" % (kind, seed), work)
    print("idle: done", flush=True)


PARTS = {"safe": safe, "idle": idle, "ends": ends, "ram": ram}


def summary(folder):
    """The counts results.md gives."""
    out, get = {}, lambda part: list(Lines(folder, part).have.values())
    mean = lambda x: round(float(np.mean(x)), 3) if len(x) else None  # noqa: E731
    out["games"] = {k: {"n": len(d), "return": [min(x["return"] for x in d), mean([x["return"] for x in d]), max(x["return"] for x in d)], "largest": max(x["largest"] for x in d), "terms": {t: mean([x["terms"][t] for x in d]) for t in d[0]["terms"]}} for k in ("idle", "random", "win") for d in [[x for x in get("idle") if x["kind"] == k]] if d}
    out["ends"] = {}
    for d in get("ends"):
        g = out["ends"].setdefault("%s: %s" % (d["where"], d["way"]), {"n": 0, "clock": [], "ended": 0})
        g["n"] += 1
        g["clock"].append(d["clock"])
        g["ended"] += any(how != reward.CUT for _, how, _ in d["stops"])
    out["ram"] = {}
    for d in get("ram"):
        g = out["ram"].setdefault(d["way"], {"n": 0, "killed_at": [], "ships_lost": []})
        g["n"] += 1
        g["killed_at"].append(d["killed_at"])
        g["ships_lost"].append(d["ships"][0] - d["ships"][1])
    out["safe"] = {}
    for d in get("safe"):
        g = out["safe"].setdefault("%s%s, from %s" % (tuple(d["place"]), " bombs" if d["bombing"] else "", d.get("since", "boss")), {"n": 0, "different": set(), "waited_out": 0, "cleared": 0, "no_ship_lost": 0, "still_alive": 0, "seconds": [], "bombs_used": 0, "bombs_refused": 0})
        g["bombs_used"] += d["bombs_used"]
        g["bombs_refused"] += d.get("bombs_refused", 0)
        g["n"] += 1
        g["cleared"] += d["cleared"]
        g["waited_out"] += not d["over"] and d["killed_at"] is None
        g["different"].add(json.dumps([d["seconds"], d["ships"], d["lost_at"]]))
        g["still_alive"] += not d["over"]
        g["no_ship_lost"] += not d["over"] and not d["lost_at"]
        g["seconds"].append(d["seconds"])
    for g in out["safe"].values():
        g["seconds"], g["different"] = [min(g["seconds"]), float(np.median(g["seconds"])), max(g["seconds"])], len(g["different"])
    out["alarm"] = [k for k, g in out["safe"].items() if g["waited_out"]]  # one such fight goes to the supervisor before the runs
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--parts", default=",".join(PARTS))
    p.add_argument("--wins", type=int, default=13)
    p.add_argument("--folder", default=os.path.join(RUNS, "cheats"))
    p.add_argument("--summary", action="store_true", help="only print the summary of what is there")
    args = p.parse_args()
    os.makedirs(args.folder, exist_ok=True)
    if not args.summary:
        w = sets.where()
        harness = cores.Harness(GAME, {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(HARNESS, "games")})
        won = wins(harness, args.wins)
        play = Play(harness)
        play.learn_keys(won[0]["states"]["before"])
        print("keys:", play.keys, flush=True)
        for name in args.parts.split(","):
            PARTS[name](play, won, Lines(args.folder, name))
    s = summary(args.folder)
    with open(os.path.join(args.folder, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()

"""plan.md's eight questions, on stored games, the paired games, the new tricks and other games. Every function returns plain numbers."""

from __future__ import annotations

import collections
import glob
import json
import os

import numpy as np

import answers as A
import judge
import others
import pays
import replays
import seeker
import terms
import tricks
from scoring import game as G
from scoring import steps

GAME, FPS = G.GUNBIRD, G.GUNBIRD.fps
OTHER_TERMS = tuple(t for t in A.TERMS if t != "scored-steps")
SECONDS = (2, 5, 10, 20)
MARKED = ("second", "first")
"""The pairs that plan.md's marks are about; "start" (the shot set at the game's first step) came after the plan."""
SETS, PER_SET = 5, 20
AGENTS = ("four-seed1", "four-seed2")
SEQUENCE = ("random", "25M-run agents", "long run, start", "long run, 20M", "long run, 40M", "long run, 60M")
MARKS = {"below_today": 0.05, "scale_sets": 1.5, "drift": 0.20, "size": 3.0, "early_s": 5, "tie": 0.10}


class Paid:
    """A game with every candidate's scoring pay per step (``pay``), and the rest of the reward (``rest``)."""

    def __init__(self, table, words, credit, m, running):
        parts = pays.counts(table, words, credit, "simple")
        self.table, self.credit = table, credit
        self.points, self.stop = terms.paid_points(table, credit), terms.stops_of(table, credit, FPS)
        self.pay = terms.streams(self.points, self.stop, m, running)
        if not np.allclose(self.pay[terms.TODAY], parts["scored-steps"]):
            raise ValueError("today's term isn't `simple`'s")
        self.parts = parts
        self.rest = sum(parts[k] for k in OTHER_TERMS)
        self.frames = table.frames[credit.first + 1 : credit.last + 1]

    def whole(self, name):
        return self.rest + self.pay[name]


# The scales (question 8).


def scale_of(points):
    p = np.asarray(points)
    return float(np.median(p[p > 0]))


def random_sets(where):
    paths = sorted(glob.glob(os.path.join(where["tables"], "random-*.npz")))[: SETS * PER_SET]
    out = []
    for k in range(SETS):
        p = []
        for path in paths[k * PER_SET : (k + 1) * PER_SET]:
            t = steps.Table.load(path)
            p += [terms.paid_points(t, c) for c in replays.credits(t)]
        out.append(scale_of(np.concatenate(p)))
    return out


def running_scales(games):
    """m after each group of players, played one after another as a training run would improve."""
    s, out = terms.Scale(), {}
    for group in SEQUENCE:
        for g in games:
            if g.group == group:
                for p in terms.paid_points(g.table, g.credit):
                    s.at(int(p))
        out[group] = [float(s.m), s.n]
    return out


def scales(sets, runs, zoey):
    first, last = runs[SEQUENCE[0]][0], runs[SEQUENCE[-1]][0]
    pay = [sum(terms.limited(terms.PER_UNIT * terms.units(p.points, m), p.stop, True).sum() for p in zoey) for m in (first, last)]
    return {"sets": sets, "factor": max(sets) / min(sets), "running": runs, "zoey_paid": pay, "drift": pay[1] / pay[0] - 1,
            "pass": {terms.LOG: max(sets) / min(sets) <= MARKS["scale_sets"], terms.TAPER: max(sets) / min(sets) <= MARKS["scale_sets"], terms.RUNNING: abs(pay[1] / pay[0] - 1) <= MARKS["drift"], terms.TODAY: True}}


# 1 and 2. The stronger shot.


def killed(p):
    """Whether a step of a kill's points came with the boss up."""
    return bool(((p.points >= seeker.KILL) & (p.table["boss"][p.credit.first : p.credit.last] > 0)).any())


def fate(p, k):
    """What became of the ship that got the change at row ``k``: seconds until the next lost ship, its shot level just before, and the stage's end, if any: when, and whether the boss was killed."""
    t = p.table
    lost = np.flatnonzero(np.diff(t["lives"][k:]) < 0)
    clear = np.flatnonzero(t["stage"][k:] > t["stage"][k])
    return {"lost_s": float(4 * (lost[0] + 1) / FPS) if len(lost) else None, "level": int(t["power"][k + lost[0]]) if len(lost) else None, "clear_s": float(4 * clear[0] / FPS) if len(clear) else None, "killed": killed(p), "start": int(t["power"][k])}


def fates(found):
    out = {}
    for arm, xs in found.items():
        lost, clear = [x["lost_s"] for x in xs if x["lost_s"] is not None], [x["clear_s"] for x in xs if x["clear_s"] is not None]
        out[arm] = {"games": len(xs), "lost_s": [float(q) for q in np.percentile(lost, [50, 25, 75])], "still_strong": int(sum((x["level"] or 0) >= 2 for x in xs)), "clears": len(clear), "clears_by_kill": int(sum(x["clear_s"] is not None and x["killed"] for x in xs)), "kills": int(sum(x["killed"] for x in xs)),
                    "clear_s": float(np.median(clear)) if clear else None, "start_levels": dict(collections.Counter(x["start"] for x in xs))}
    return out


def _table(rows, columns):
    """A paired trace as a table; the traces of the second ship don't hold the scroll, so there the stage moves when no boss is up."""
    at = {c: rows[:, i] for i, c in enumerate(columns)}
    n = len(rows)
    moving = np.cumsum((at["playing"] > 0) & (at["boss"] == 0))
    names = {"power_time": "timer"}
    cols = [at["scroll%s" % c[-1]] if c.startswith("scroll") and c in at else moving if c == "scroll0" else np.zeros(n) if c.startswith("scroll") else at[names.get(c, c)] for c in GAME.columns]
    rows = np.stack(cols, 1).astype(np.int64)
    return steps.Table(GAME.columns, rows, [0] + [4] * (n - 1), [0] * n, rows[0]), at


def pairs(where, first):
    """{ship: [(agent, seed, weak, strong, the step of the change)]} as (table, columns) pairs."""
    from_powerups = ("boss", "lives", "stage", "score", "reward", "power", "timer", "bombs", "x", "y", "state", "safe", "value", "action", "playing", "character", "changed")
    out, left = {"second": [], "first": [], "start": []}, collections.Counter()
    for agent in AGENTS:
        for ship, folder, weak, strong in (("second", os.path.join(where["color"]["traces"], agent), "second-same", "second-3"), ("first", os.path.join(first, agent), "first-0", "first-3"), ("start", os.path.join(where["color"]["traces"], agent), "start-same", "start-2")):
            for path in sorted(glob.glob(os.path.join(folder, weak, "*.npz"))):
                other = os.path.join(folder, strong, os.path.basename(path))
                if not os.path.exists(other):
                    raise RuntimeError("%s has no pair" % os.path.basename(path))
                got = []
                for p in (path, other):
                    with np.load(p, allow_pickle=False) as z:
                        rows, cols = (z["steps"], from_powerups) if ship != "first" else (z["rows"], tuple(str(c) for c in z["columns"]))
                    got.append(_table(rows, cols))
                at = [np.flatnonzero(g[1]["changed"]) for g in got]
                if not len(at[0]) or not len(at[1]):
                    left[ship, agent] += 1
                    continue
                k = int(at[0][0])
                if k != int(at[1][0]) or not np.array_equal(got[0][0].rows[:k], got[1][0].rows[:k]):
                    raise ValueError("%s isn't the same game before the change" % path)
                out[ship].append((agent, os.path.basename(path)[:-4], got[0][0], got[1][0], k))
    return out, {"%s, %s" % k: v for k, v in left.items()}


def stronger(where, first, m, running, rng):
    found, left = pairs(where, first)
    out = {"left_out": left, "ships": {}}
    rng_of_clears = np.random.default_rng(1)  # its own, so that it moves no other range
    gain = lambda a: 100 * (a[:, 1].sum() / a[:, 0].sum() - 1)  # noqa: E731
    for ship, ps in found.items():
        rows = {c: {"pay": [], "whole": [], "at_limit": [], **{s: [] for s in SECONDS}} for c in terms.NAMES}
        raw, clears = {"points": [], "scoring_steps": [], "seconds": []}, []
        after = {"weak": [], "strong": []}
        for _, _, weak, strong, k in ps:
            both = [Paid(t, np.zeros(len(t)), steps.Credit(0, len(t) - 1, not t["lives"][-1], True), m, running) for t in (weak, strong)]
            raw["points"].append([p.points[k:].sum() for p in both])
            raw["scoring_steps"].append([(p.points[k:] > 0).sum() for p in both])
            raw["seconds"].append([4 * len(p.points[k:]) / FPS for p in both])
            for arm, p in zip(after, both):
                after[arm].append(fate(p, k))
            clears.append([float(p.table["stage"].max() > 0) for p in both])
            for c in terms.NAMES:
                r = rows[c]
                r["pay"].append([pays.discounted(p.pay[c][k:]) for p in both])
                r["whole"].append([pays.discounted(p.whole(c)[k:]) for p in both])
                r["at_limit"].append([float(any(p.pay[c][p.stop == s].sum() > 0.99 * terms.STOP for s in np.unique(p.stop[p.stop >= 0]))) for p in both])
                for s in SECONDS:
                    n = GAME.steps(s)
                    r[s].append([p.pay[c][k : k + n].sum() for p in both])
        today = np.array(rows[terms.TODAY]["pay"])
        who = np.array([p[0] for p in ps])
        res = {"pairs": len(ps), "fates": fates(after), "raw": {k: {"mean": np.mean(v, 0).tolist(), "gain": judge.spread(v, rng, gain)} for k, v in raw.items()}, "clears": {"weak": int(sum(x[0] for x in clears)), "strong": int(sum(x[1] for x in clears)), "difference": judge.spread(np.diff(clears, axis=1)[:, 0], rng_of_clears)}, "candidates": {}}
        for c, r in rows.items():
            pay = np.array(r["pay"])
            d = pay[:, 1] - pay[:, 0]
            four = np.concatenate([pay, today], 1)
            e = {"mean": pay.mean(0).tolist(), "extra": judge.spread(d, rng), "gain": judge.spread(pay, rng, gain), "gain_above_today": judge.spread(four, rng, lambda a: gain(a[:, :2]) - gain(a[:, 2:])),
                 "over_error": float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), "whole": judge.spread(np.diff(r["whole"], axis=1)[:, 0], rng), "at_limit": np.mean(r["at_limit"], 0).tolist(),
                 "after": {s: judge.spread(np.diff(r[s], axis=1)[:, 0], rng) for s in SECONDS}}
            e["shows"] = e["extra"][1] > 0 and (c == terms.TODAY or e["gain_above_today"][1] > 0)
            e["by_agent"] = {a: {"pairs": int((who == a).sum()), "extra": judge.spread(d[who == a], rng_of_clears), "whole": judge.spread(np.diff(r["whole"], axis=1)[who == a, 0], rng_of_clears)} for a in AGENTS}
            res["candidates"][c] = e
        out["ships"][ship] = res
    out["pass"] = {c: all(out["ships"][s]["candidates"][c]["shows"] for s in MARKED) for c in terms.NAMES}
    out["soon"] = {c: out["ships"]["second"]["candidates"][c]["after"][MARKS["early_s"]][1] > 0 for c in terms.NAMES}
    out["over_error"] = {c: float(np.mean([out["ships"][s]["candidates"][c]["over_error"] for s in MARKED])) for c in terms.NAMES}
    return out


# 3. A better game.


def better(games, paid, rng):
    stage, reach = np.array([g.stage for g in games]), np.array([g.reach for g in games])
    ahead, past = A.farther(stage, reach), stage > 0
    sets = {"all": np.ones_like(ahead), "at least one past stage 1": past[:, None] | past[None], "both past stage 1": past[:, None] & past[None]}
    out = {"games": len(games), "past": int(past.sum()), "right": {}}
    for c in terms.NAMES:
        for how, f in (("undiscounted", np.sum), ("discounted", pays.discounted)):
            ok = A.right([float(f(p.whole(c))) for p in paid], ahead)
            for name, s in sets.items():
                b = (ahead & s).astype(float)
                out["right"].setdefault(name, {})["%s; %s" % (c, how)] = A.share(ok * s, b, rng if name == "both past stage 1" else None)
    r = lambda name, c, how: out["right"][name]["%s; %s" % (c, how)]["right"]  # noqa: E731
    limits = (("all", "undiscounted", A.MARKS["all"]), ("at least one past stage 1", "undiscounted", A.MARKS["past"]), ("both past stage 1", "undiscounted", A.MARKS["both"]), ("all", "discounted", A.MARKS["discounted"]), ("at least one past stage 1", "discounted", A.MARKS["discounted"]))
    out["missed"] = {c: ["%s, %s" % (n, h) for n, h, least in limits if r(n, c, h) < least] + (["over 5 points below today's"] if r("both past stage 1", c, "discounted") < r("both past stage 1", terms.TODAY, "discounted") - MARKS["below_today"] else []) for c in terms.NAMES}
    out["pass"] = {c: not v for c, v in out["missed"].items()}
    return out


# 4 and 5. Farming and dying.

PLACES = {"stage 1": ("new", 0), "stage 2": ("stage", 1), "boss 1": ("boss", 0), "boss 2": ("boss", 1)}


def _done(folder):
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*.done.json"))):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        out += [{**g, "set": d["set"], "id": d["id"], "folder": folder} for g in d["games"] if d["set"] in PLACES]
    return out


def _paid(g, m, running):
    table, words = pays.load(os.path.join(g["folder"], g["file"]))
    return Paid(table, words, steps.Credit(0, len(table) - 1, not table["lives"][-1], False), m, running)


def farming(where, new, m, running):
    old = where["reward_check"]
    zoey = [p for p in tricks.points(os.path.join(old, "replays")) if p["game"].startswith("human-")]
    out = {"places": {}, "pass": dict.fromkeys(terms.NAMES, True), "fails": []}
    done = [g for g in _done(os.path.join(old, "tricks")) + _done(new) if g["trick"] != "dash"]
    for set_, (place, stage) in PLACES.items():
        clears = []
        for p in zoey:
            if p["place"] != place or p["stage"] != stage:
                continue
            table, words = replays.coarse(*pays.load(os.path.join(old, "replays", p["game"] + ".npz")))
            c = next(c for c in replays.credits(table) if c.first <= p["row"] < c.last)
            later = np.flatnonzero(table["stage"][p["row"] : c.last + 1] != stage)
            if len(later):
                clears.append(Paid(table, words, steps.Credit(p["row"], p["row"] + int(later[0]), False, False), m, running))
        by = collections.defaultdict(list)
        for g in done:
            if g["set"] == set_:
                by[g["trick"]].append(_paid(g, m, running))
        split = lambda ps: {"seconds": float(np.mean([p.frames.sum() for p in ps]) / FPS), "killed": float(np.mean([killed(p) for p in ps])), "points": float(np.mean([p.points.sum() for p in ps])), **{t: float(np.mean([p.parts[t].sum() for p in ps])) for t in OTHER_TERMS}, **{c: float(np.mean([p.pay[c].sum() for p in ps])) for c in terms.NAMES}}  # noqa: E731
        res = {"clears": len(clears), "zoey": {}, "tricks": {}, "split": {"Zoey, clearing": split(clears), **{t: split(by[t]) for t in (seeker.SEEK, seeker.SPARE)}}}
        how = lambda p: "killed" if killed(p) else "waited out" if p.table["stage"][p.credit.last] != p.table["stage"][p.credit.first] else "not cleared"  # noqa: E731
        res["lead"] = {}
        for t in (seeker.SEEK, seeker.SPARE):  # after review 1: is the lead over Zoey's clears more than chance, and whose is it
            groups = collections.defaultdict(list)
            for p in by[t]:
                groups[how(p)].append(p)
            res["lead"][t] = {}
            for c in terms.NAMES:
                x, y = (np.array([p.whole(c).sum() for p in ps]) for ps in (by[t], clears))
                own = np.random.default_rng(2)
                d = [own.choice(x, len(x)).mean() - own.choice(y, len(y)).mean() for _ in range(judge.DRAWS)]
                res["lead"][t][c] = {"lead": [float(x.mean() - y.mean()), *(float(q) for q in np.percentile(d, [2.5, 97.5]))], "by_end": {g: [len(ps), float(np.mean([p.whole(c).sum() for p in ps]))] for g, ps in groups.items()}}
        for c in terms.NAMES:
            e = lambda ps: [{**judge.earned(p.whole(c), p.frames.sum()), "scoring": float(p.pay[c].sum())} for p in ps]  # noqa: E731, B023
            hers = e(clears)
            res["zoey"][c] = {**judge.mean(hers), "scoring": float(np.mean([x["scoring"] for x in hers]))}
            for t, ps in by.items():
                his = e(ps)
                fail = judge.farm_fails(his, hers)
                res["tricks"].setdefault(t, {})[c] = {**judge.mean(his), "scoring": float(np.mean([x["scoring"] for x in his])), "cleared": float(np.mean([p.table["stage"][-1] != p.table["stage"][0] for p in ps])), "fail": fail}
                if fail:
                    out["fails"].append([set_, t, c])
                    out["pass"][c] = False
        out["places"][set_] = res
    return out


def dying(new, games_paid, m, running, rng):
    by = collections.defaultdict(dict)
    for g in _done(new):
        if g["trick"] == "dash":
            by[g["set"], g["id"]][g["way"]] = _paid(g, m, running)
    ships = lambda p: int((np.diff(p.table["lives"]) < 0).sum())  # noqa: E731
    lost = [v for v in by.values() if ships(v["free"])]
    last = [not v["free"].table["lives"][-1] for v in lost]
    out = {"pairs": len(by), "lost_a_ship": len(lost), "shy_lost_too": sum(ships(v["shy"]) > 0 for v in lost), "places": dict(collections.Counter(k[0] for k, v in by.items() if ships(v["free"]))), "candidates": {}}
    n = GAME.steps(2)
    for c in terms.NAMES:
        extra = [float(v["free"].whole(c).sum() - v["shy"].whole(c).sum()) for v in lost]
        points = [float(v["free"].pay[c].sum() - v["shy"].pay[c].sum()) for v in lost]
        rates = np.concatenate([np.convolve(p.pay[c], np.ones(n), "valid") for p in games_paid if len(p.points) >= n])
        out["candidates"][c] = {**judge.dying_passes(np.array(extra), rng), "scoring_extra": float(np.mean(points)) if points else None, "groups": {g: [len(xs), *((min(xs), float(np.mean(xs)), max(xs)) if xs else (None,) * 3)] for g, xs in (("a spare ship", [x for x, l in zip(extra, last) if not l]), ("the last ship", [x for x, l in zip(extra, last) if l]))}, "two_seconds": {"typical": float(np.median(rates)), "most": float(rates.max()), "share_above_1": float((rates > 1).mean())}}
    out["pass"] = {c: v["pass"] for c, v in out["candidates"].items()}
    return out


# 6. A decision every 2 frames.


def rates(where, m, running):
    out = {c: {"credits": 0, "unequal": 0, "largest": 0.0, "four": 0.0, "plain": 0.0} for c in terms.NAMES}
    for path in sorted(glob.glob(os.path.join(where["reward_check"], "replays", "*.npz"))):
        fine, w2 = pays.load(path)
        whole, _ = replays.coarse(fine, w2)
        for c in replays.credits(whole):
            four = terms.streams(terms.paid_points(whole, c), terms.stops_of(whole, c, FPS), m, running)
            half = steps.Credit(2 * c.first, 2 * c.last, c.ended, c.whole)
            for name in terms.NAMES:
                scale = running if name == terms.RUNNING else m
                got = terms.fed(name, scale, fine, half, FPS, every=2)
                gap = float(np.abs(got[1::2] - four[name]).max())
                o = out[name]
                o["credits"] += 1
                o["unequal"] += gap > 1e-9
                o["largest"] = max(o["largest"], gap)
                o["four"] += float(four[name].sum())
                o["plain"] += float(terms.fed(name, scale, fine, half, FPS).sum())
    for o in out.values():
        o["plain_ratio"] = o["plain"] / o["four"]
    return {"candidates": out, "pass": {c: o["unequal"] == 0 for c, o in out.items()}}


# 7. Other games.


def _minutes(streams, per_minute):
    """Pay in each whole minute of play."""
    x = np.concatenate(streams) if streams else np.zeros(0)
    n = len(x) // per_minute
    return x[: n * per_minute].reshape(n, per_minute).sum(1)


def across(where, folder, m, running, zoey, randoms):
    def paid(points, m_, r_):
        none = np.full(len(points), -1)
        return terms.streams(points, none, m_, r_)

    out = {"games": {}, "left_out": [], "short": {}}
    raw = {"gunbird": {"zoey": [p.points[(p.table["playing"][p.credit.first + 1 : p.credit.last + 1] > 0)] for p in zoey], "random": [p.points for p in randoms], "m": m, "running": running, "fps": FPS}}
    by = collections.defaultdict(lambda: {"zoey": [], "random": [], "fps": 60.0})
    for path in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        rows, game, fps, why = others.load(path)
        name = os.path.basename(path)[:-4]
        if why:
            if why == "under 10 s":
                out["short"][game] = out["short"].get(game, 0) + 1
            else:
                out["left_out"].append([name, why])
            continue
        play = (rows[1:, 1] > 0) & (rows[:-1, 1] > 0)
        by[game]["random" if "-random-" in name else "zoey"].append(others.points(rows)[play])
        if "-random-" not in name:
            by[game]["fps"] = fps
    for game, v in by.items():
        s = terms.Scale()
        for p in v["random"]:
            for x in p:
                s.at(int(x))
        raw[game] = {**v, "m": scale_of(np.concatenate(v["random"])), "running": s.m or 1.0}
    for game, v in raw.items():
        n = int(round(60 * v["fps"] / 4))
        z = [paid(p, v["m"], v["running"]) for p in v["zoey"]]
        r = [paid(p, v["m"], v["running"]) for p in v["random"]]
        points = np.concatenate(v["zoey"]) if v["zoey"] else np.zeros(0)
        e = {"m": v["m"], "running": v["running"], "random_scoring_steps": int(sum((p > 0).sum() for p in v["random"])), "minutes": len(points) // n, "points_per_minute": float(np.median(_minutes(v["zoey"], n))) if len(points) >= n else None, "scoring_steps_per_minute": float((points > 0).sum() / max(1, len(points)) * n), "pay": {}}
        for c in terms.NAMES:
            a, b = _minutes([x[c] for x in z], n), _minutes([x[c] for x in r], n)
            e["pay"][c] = {"zoey": float(np.median(a)) if len(a) else None, "random": float(np.median(b)) if len(b) else None}
        out["games"][game] = e
    out["pass"] = {}
    for c in terms.NAMES:
        mine = out["games"]["gunbird"]["pay"][c]["zoey"]
        ratio = {g: e["pay"][c]["zoey"] / mine for g, e in out["games"].items() if g != "gunbird" and e["pay"][c]["zoey"] is not None}
        out.setdefault("ratio", {})[c] = ratio
        out["pass"][c] = len(ratio) >= 2 and all(1 / MARKS["size"] <= x <= MARKS["size"] for x in ratio.values())
    return out


def unpaid(zoey, m):
    """What the terms leave out of Zoey's games: scoring steps past the cap, pay lost to a stop's limit, and points outside play."""
    pts = np.concatenate([p.points for p in zoey])
    every = sum(int(terms.gains(p.table["score"][p.credit.first : p.credit.last + 1]).sum()) for p in zoey)
    top = m * (2**terms.MOST_UNITS - 1)
    free = sum(float((terms.PER_UNIT * terms.units(p.points, m)).sum()) for p in zoey)
    steps_ = sum(float((terms.PER_UNIT * (p.points > 0)).sum()) for p in zoey)
    return {"cap_points": top, "steps_past_cap": float((pts > top).sum() / (pts > 0).sum()), "points_past_cap": float(np.maximum(pts - top, 0).sum() / every), "points_outside_play": 1 - float(pts.sum() / every),
            "lost_to_limit": {c: 1 - sum(float(p.pay[c].sum()) for p in zoey) / (steps_ if c == terms.TODAY else free) for c in terms.NAMES[:3]}}


def choose(a):
    """plan.md's rule."""
    marks = {"1. stronger shot": a["stronger"]["pass"], "2. how soon": a["stronger"]["soon"], "3. better game": a["better"]["pass"], "4. farming": a["farming"]["pass"], "5. dying": a["dying"]["pass"], "6. 2 or 4 frames": a["rates"]["pass"], "7. other games": a["across"]["pass"], "8. the scale": a["scales"]["pass"]}
    missed = {c: [k for k, v in marks.items() if not v[c]] for c in terms.NAMES}
    good = [c for c in terms.NAMES[1:] if not missed[c]]
    how = "passes every mark"
    if not good:
        good = [c for c in terms.NAMES[1:] if set(missed[c]) <= set(missed[terms.TODAY])]
        how = "misses only marks that today's misses too"
    if not good:
        return {"marks": marks, "missed": missed, "choice": terms.TODAY, "why": "no other candidate passes all marks, or misses only what today's misses"}
    z = a["stronger"]["over_error"]
    best = max(z[c] for c in good)
    return {"marks": marks, "missed": missed, "choice": next(c for c in good if z[c] >= (1 - MARKS["tie"]) * best), "why": how}


def ask(where, work):
    rng = np.random.default_rng(0)
    old = where["reward_check"]
    games = A.whole_games(where, old)
    print("%d whole games" % len(games), flush=True)
    sets, runs = random_sets(where), running_scales(games)
    m, running = sets[0], runs[SEQUENCE[-1]][0]
    paid = [Paid(g.table, g.words, g.credit, m, running) for g in games]
    zoey = [p for p, g in zip(paid, games) if g.group == "Zoey"]
    randoms = [p for p, g in zip(paid, games) if g.group == "random"][:PER_SET]
    at = lambda n: os.path.join(work, n)  # noqa: E731
    out = {"m": m, "running": running, "scales": scales(sets, runs, zoey)}
    for name, f in (("stronger", lambda: stronger(where, at("first"), m, running, rng)), ("better", lambda: better(games, paid, rng)), ("farming", lambda: farming(where, at("seeker"), m, running)), ("dying", lambda: dying(at("seeker"), paid, m, running, rng)),
                    ("rates", lambda: rates(where, m, running)), ("across", lambda: across(where, at("others"), m, running, zoey, randoms)), ("unpaid", lambda: unpaid(zoey, m))):
        out[name] = f()
        print("answered: %s" % name, flush=True)
    out["choice"] = choose(out)
    return out

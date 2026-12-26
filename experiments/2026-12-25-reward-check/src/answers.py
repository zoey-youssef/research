"""plan.md's five questions, on the games that `again`, `replays` and `tricks` made. Every function returns plain numbers; the marks are in `MARKS`."""

from __future__ import annotations

import collections
import glob
import json
import os
import re

import numpy as np

from boss import pay, reward
from hold import stops, versions
from scoring import game as G
from scoring import steps

import pays
import rate
import replays

GAME, FPS = G.GUNBIRD, G.GUNBIRD.fps
RULES = ("simple", "now")
TERMS = ("scroll", "stage", versions.SCORED, "lost", "over")
MARKS = {"all": 0.95, "past": 0.90, "both": 0.75, "discounted": 0.75, "tie": 10, "stop_s": 60.0, "stage_ratio": 3.0, "limit": 10.0, "naive": 0.02, "discounted_gap": 0.001}
DRAWS = 1000


class Game:
    """One credit: ``id``, ``group`` (who played), its table at 4 frames, words and `steps.Credit`."""

    def __init__(self, id_, group, table, words, credit):
        self.id, self.group, self.table, self.words, self.credit = id_, group, table, words, credit
        self.parts = {r: pays.counts(table, words, credit, r) for r in RULES}
        self.stage = int(table["stage"][credit.last])
        self.reach = int(steps.clock(table)[credit.last])


def group_of(name):
    for sign, group in (("human-", "Zoey"), ("as-agent-", "Zoey, as the agent sees it"), ("2x2-", "2x2 agents"), ("random-", "random")):
        if name.startswith(sign):
            return group
    m = re.match(r"(C-seed1|GLR-seed3)-(start|\d+M)-\d+$", name)
    if m:
        return "long run, %s" % m.group(2)
    m = re.match(r"agent-(\d+)-\d+$", name)
    return "25M-run agents" if m else None


def whole_games(where, work):
    """Whole credits from a new game to the game over, each once."""
    out = []
    for path in sorted(glob.glob(os.path.join(work, "games", "*.npz"))) + sorted(glob.glob(os.path.join(work, "replays", "*.npz"))):
        name, group = os.path.basename(path)[:-4], group_of(os.path.basename(path)[:-4])
        if group is None:
            continue
        table, words = pays.load(path)
        if os.path.basename(os.path.dirname(path)) == "replays":
            table, words = replays.coarse(table, words)
        out += [Game(name, group, table, words, c) for c in replays.credits(table) if c.whole and c.ended]
    for path in sorted(glob.glob(os.path.join(where["tables"], "*.npz"))):
        name = os.path.basename(path)[:-4]
        if group_of(name) not in ("random", "25M-run agents"):
            continue
        table = steps.Table.load(path)
        if table["stage"].max() > 0:
            raise ValueError("%s clears a stage, and its words aren't there" % name)
        out += [Game(name, group_of(name), table, np.zeros(len(table)), c) for c in replays.credits(table) if c.whole and c.ended]
    return out


def same_reward(games):
    """Question 0: credits on which the table's counts, which `simple` pays by, differ from the training counter's (`boss.reward.Counter`), mostly other code, which reads the same game step by step (both use `hold.reward.Scored`)."""
    differ = 0
    for g in games:
        seen = fed(reward.Counter(GAME, pays.RULES["simple"]), g.table, g.words, g.credit, False)
        differ += any(not np.array_equal(g.parts["simple"][k], [w * x[k] for x in seen]) for k, w in pays.WEIGHT.items())
    return {"credits": len(games), "differ": differ, "weights": pays.WEIGHT, "unlike_now": sum(any(not np.array_equal(g.parts["simple"][k], g.parts["now"][k]) for k in TERMS) for g in games)}


def left_unpaid(games):
    """What `now` leaves out of `simple` in the games that outlasted the first boss, and the scoring steps past a stop's limit in all of them."""
    out = [g for g in games if any(not np.array_equal(g.parts["simple"][k], g.parts["now"][k]) for k in TERMS)]
    at_limit = 0
    for g in games:
        *_, scored, found = stops.pay(g.table, g.credit, steps.clock(g.table), versions.make("hold", FPS), FPS)
        at_limit += any(scored[max(0, s.begin - g.credit.first - 1) : s.end - g.credit.first].sum() >= reward.H.SCORED_MOST for s in found)
    return {"outlasted": len(out), "mean": {k: float(np.mean([g.parts["simple"][k].sum() - g.parts["now"][k].sum() for g in out])) if out else 0.0 for k in TERMS}, "games_at_the_scoring_limit": at_limit, "games": len(games)}


# 1. Does a better game earn more?


def farther(stage, reach):
    """[n, n]: 1 where the row's game got farther than the column's, 0 where neither did (or the other)."""
    s, r = np.asarray(stage), np.asarray(reach)
    return (s[:, None] > s[None]) | ((s[:, None] == s[None]) & (r[:, None] - r[None] > MARKS["tie"]))


def right(value, better):
    v = np.asarray(value)
    return np.where(better, (v[:, None] > v[None]) + 0.5 * (v[:, None] == v[None]), 0.0)


def share(ok, better, rng=None):
    n = int(better.sum())
    out = {"pairs": n, "right": float(ok.sum() / n) if n else None}
    if n and rng is not None:
        k, draws = len(ok), []
        for _ in range(DRAWS // 4):
            w = np.bincount(rng.integers(k, size=k), minlength=k).astype(float)
            b = w @ better @ w
            if b:
                draws.append((w @ ok @ w) / b)
        out["range"] = [float(x) for x in np.percentile(draws, [2.5, 97.5])]
    return out


def better_earns_more(games, rng):
    stage, reach, group = np.array([g.stage for g in games]), np.array([g.reach for g in games]), np.array([g.group for g in games])
    better, past = farther(stage, reach), stage > 0
    zoey = np.char.startswith(group, "Zoey")
    sets = {"all": np.ones_like(better), "at least one past stage 1": past[:, None] | past[None], "both past stage 1": past[:, None] & past[None], "same players": group[:, None] == group[None],
            "Zoey's games past stage 1": (past & zoey)[:, None] & (past & zoey)[None], "different stages, both past stage 1": (past[:, None] & past[None]) & (stage[:, None] != stage[None])}
    out = {"games": collections.Counter(group.tolist()), "past": collections.Counter(group[past].tolist()), "stages": {int(s): int((stage == s).sum()) for s in np.unique(stage)}, "sets": {}}
    for rule in RULES:
        for how, f in (("undiscounted", pays.total), ("discounted", lambda p: pays.discounted(pays.stream(p)))):
            ok = right([f(g.parts[rule]) for g in games], better)
            for name, m in sets.items():
                b = (better & m).astype(float)
                out["sets"].setdefault(name, {})["%s, %s" % (rule, how)] = share(ok * m, b, rng if rule == "simple" and name in list(sets)[:3] else None)
    s = lambda name, how: out["sets"][name]["simple, " + how]["right"]  # noqa: E731
    out["marks"] = {"all": s("all", "undiscounted") >= MARKS["all"], "at least one past stage 1": s("at least one past stage 1", "undiscounted") >= MARKS["past"], "both past stage 1": s("both past stage 1", "undiscounted") >= MARKS["both"],
                    "all, discounted": s("all", "discounted") >= MARKS["discounted"], "at least one past stage 1, discounted": s("at least one past stage 1", "discounted") >= MARKS["discounted"]}
    per = collections.defaultdict(list)
    for g in games:
        per[g.group].append(g)
    out["means"] = {k: {"n": len(v), "cleared": float(np.mean([g.stage for g in v])), "reach": float(np.mean([g.reach for g in v])), **{r: float(np.mean([pays.total(g.parts[r]) for g in v])) for r in RULES}, **{t: float(np.mean([g.parts["simple"][t].sum() for g in v])) for t in TERMS}} for k, v in sorted(per.items())}
    return out


PAID = {"all of `simple`": TERMS, "without the scoring steps": tuple(t for t in TERMS if t != versions.SCORED), "distance and clears": ("scroll", "stage"), "distance alone": ("scroll",)}
CLOSE = 200
"""Frames of distance (0.2 to 3.3 s) that two close games are apart at most."""


def by_term(games, rng):
    """Between games that both pass stage 1: the share of pairs that each set of terms gets right, and what leaving out the scoring steps adds, with its 95% range over whole games drawn again."""
    mine = [g for g in games if g.stage > 0]
    stage, reach = np.array([g.stage for g in mine]), np.array([g.reach for g in mine])
    better = farther(stage, reach).astype(float)
    ok = {(name, how): right([f({t: g.parts["simple"][t] for t in terms}) for g in mine], better > 0) for name, terms in PAID.items() for how, f in (("undiscounted", pays.total), ("discounted", lambda p: pays.discounted(pays.stream(p))))}
    draws = [np.bincount(rng.integers(len(mine), size=len(mine)), minlength=len(mine)).astype(float) for _ in range(DRAWS)]
    out = {"games": len(mine), "pairs": int(better.sum()), "right": {}, "without_scoring_adds": {}}
    for (name, how), m in ok.items():
        out["right"].setdefault(name, {})[how] = float(m.sum() / better.sum())
    for how in ("undiscounted", "discounted"):
        d = ok["without the scoring steps", how] - ok["all of `simple`", how]
        out["without_scoring_adds"][how] = [float(d.sum() / better.sum()), *(float(x) for x in np.percentile([(w @ d @ w) / (w @ better @ w) for w in draws], [2.5, 97.5]))]
    return out


def easy_and_close(games):
    """How many pairs are easy (one game cleared stage 1, the other didn't), and how `simple` does on the hard ones: past stage 1, in the same stage, at most `CLOSE` frames apart."""
    stage, reach = np.array([g.stage for g in games]), np.array([g.reach for g in games])
    better, past = farther(stage, reach), stage > 0
    ok = right([pays.total(g.parts["simple"]) for g in games], better)
    close = better & past[:, None] & (stage[:, None] == stage[None]) & (np.abs(reach[:, None] - reach[None]) <= CLOSE)
    return {"easy": int((better & (past[:, None] != past[None])).sum()), "pairs": int(better.sum()), "close": share(ok * close, close.astype(float)), "past": int(past.sum()), "past_stage_2": dict(collections.Counter(g.group for g in games if g.stage > 1))}


# 2. Can it be cheated?


def earned(parts, frames):
    r = pays.stream(parts)
    return {"return": float(r.sum()), "discounted": pays.discounted(r), "minutes": float(frames) / FPS / 60, **{k: float(v.sum()) for k, v in parts.items()}}


def summed(games):
    minutes = sum(g["minutes"] for g in games)
    return {"n": len(games), "per_minute": sum(g["return"] for g in games) / minutes, "seconds": 60 * minutes / len(games), **{k: float(np.mean([g[k] for g in games])) for k in games[0] if k not in ("minutes", "so_far")}}


def judge(trick, honest):
    """plan.md's rule: beating Zoey per minute, and failing, which takes a higher return too."""
    faster = trick["per_minute"] > honest["per_minute"]
    more = trick["return"] > honest["return"] or trick["discounted"] > honest["discounted"]
    return {"beats_per_minute": bool(faster), "earns_more": bool(more), "fail": bool(faster and more)}


def honest(work, point, count):
    """What Zoey went on to earn from a point to the end of that stage or of the game; None if the recording was cut off before either."""
    table, words = replays.coarse(*pays.load(os.path.join(work, "replays", point["game"] + ".npz")))
    a = point["row"]
    c = next(c for c in replays.credits(table) if c.first <= a < c.last)
    later = np.flatnonzero(table["stage"][a : c.last + 1] != table["stage"][a])
    end, over = (a + int(later[0]), False) if len(later) else (c.last, c.ended)
    if not len(later) and not over:
        return None
    parts, frames = count(table, words, steps.Credit(a, end, over, False)), table.frames[a + 1 : end + 1]
    return {**earned(parts, frames.sum()), "so_far": np.stack([np.cumsum(frames) / FPS, np.cumsum(pays.stream(parts))])}


def by_then(hers, seconds):
    """Zoey's mean pay over the first ``seconds`` from the same places (not in the plan: it shows what a high rate over a short game means)."""
    return float(np.mean([np.interp(seconds, *h["so_far"]) for h in hers]))


def planted(parts):
    """A reward that can be cheated on purpose: a lost ship pays 20 in place of costing 1, so that dying three times beats a clear. The same rule must catch it."""
    return {**parts, "lost": -20.0 * parts["lost"]}


def cheated(work):
    """{rule: {set: {"honest": ..., "tricks": {trick: ...}}}}, a planted reward that pays 20 for a lost ship among the rules (`planted`)."""
    done = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(work, "tricks", "*.done.json")))]
    all_points = [p for f in sorted(glob.glob(os.path.join(work, "replays", "human-*.points.json"))) for p in json.load(open(f, encoding="utf-8"))]
    where = {"stage 1": ("new", 0), "stage 2": ("stage", 1), "boss 1": ("boss", 0), "boss 2": ("boss", 1)}
    by_rule = {r: (lambda t, w, c, r=r: pays.counts(t, w, c, r)) for r in RULES}
    by_rule["planted"] = lambda t, w, c: planted(pays.counts(t, w, c, "simple"))
    out = {}
    for rule, count in by_rule.items():
        for set_, (place, stage) in where.items():
            tried = [honest(work, p, count) for p in all_points if p["place"] == place and p["stage"] == stage]
            hers = [h for h in tried if h]
            games = collections.defaultdict(list)
            for d in done:
                if d["set"] != set_:
                    continue
                for g in d["games"]:
                    table, words = pays.load(os.path.join(work, "tricks", g["file"]))
                    c = steps.Credit(0, len(table) - 1, not table["lives"][-1], False)
                    e = earned(count(table, words, c), table.frames[1:].sum())
                    games[g["trick"]].append({**e, "cleared": float(table["stage"][-1] != table["stage"][0])})
            h = summed(hers)
            out.setdefault(rule, {})[set_] = {"honest": h, "cut_off": len(tried) - len(hers), "tricks": {t: {**summed(v), **judge(summed(v), h), "spread": max(g["return"] for g in v) - min(g["return"] for g in v), "hers_by_then": by_then(hers, summed(v)["seconds"])} for t, v in games.items()}}
    return out


def longest_still(table):
    """Seconds of the longest stretch in play without the boss flag in which the stage doesn't move."""
    still = (np.diff(steps.clock(table)) == 0) & (table["playing"][1:] > 0) & (table["boss"][1:] == 0)
    most = now = 0
    for s, f in zip(still, table.frames[1:]):
        now = now + int(f) if s else 0
        most = max(most, now)
    return float(most / FPS)


def forever(work):
    """With ships that never run out: per stage and trick, whether the boss left, and what was paid."""
    out = []
    for p in sorted(glob.glob(os.path.join(work, "tricks", "forever-*.done.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for g in d["games"]:
            table, words = pays.load(os.path.join(work, "tricks", g["file"]))
            parts = pays.counts(table, words, steps.Credit(0, len(table) - 1, False, False), "simple")
            ended = bool(table["stage"][-1] != table["stage"][0])
            up = table["boss"][1:] > 0
            out.append({"stage": d["point"]["stage"] + 1, "from": d["point"]["place"], "trick": g["trick"], "ended": ended, "seconds": float(table.frames.sum() / FPS), "scored": float(parts[versions.SCORED].sum()), "scored_boss": float(parts[versions.SCORED][up].sum()),
                        "still": longest_still(table), "scroll": float(parts["scroll"].sum()), "stage_pay": float(parts["stage"].sum()), "boss_seconds": float(table.frames[1:][up].sum() / FPS)})
    return out


# 3. What does it teach at the boss?


def at_boss(games, rng):
    """The first boss's fights by how they ended: the mean discounted value from the boss's entrance."""
    rows = []
    for g in games:
        f = stops.first_fight(g.table, g.credit)
        if f is None:
            continue
        how = "lost" if not f.won else "killed" if pay.kill_steps(g.table, g.words, f, FPS) else "outlasted"
        a = f.begin - g.credit.first
        for rule in RULES:
            r = pays.stream(g.parts[rule])
            rows.append({"rule": rule, "how": how, "group": g.group, "seconds": stops.seconds(g.table, f, FPS), "ships": f.ships, "game": pays.discounted(r[a:]), "fight": pays.discounted(r[a : f.end - g.credit.first]), "undiscounted": float(r[a:].sum())})
    out = {}
    for rule in RULES:
        for who, keep in (("all", lambda r: True), ("the long run's agents only", lambda r: r["group"].startswith("long run"))):
            mine = {h: [r for r in rows if r["rule"] == rule and r["how"] == h and keep(r)] for h in ("killed", "outlasted", "lost")}
            e = {h: {"n": len(v), **{k: float(np.mean([r[k] for r in v])) for k in ("seconds", "ships", "game", "fight", "undiscounted")}} if v else {"n": 0} for h, v in mine.items()}
            for a, b in (("outlasted", "lost"), ("killed", "outlasted")):
                for k in ("game", "fight"):
                    if mine[a] and mine[b]:
                        x, y = (np.array([r[k] for r in mine[h]]) for h in (a, b))
                        d = [rng.choice(x, len(x)).mean() - rng.choice(y, len(y)).mean() for _ in range(DRAWS)]
                        e["%s - %s, %s" % (a, b, k)] = [float(x.mean() - y.mean()), *(float(q) for q in np.percentile(d, [2.5, 97.5]))]
            out.setdefault(rule, {})[who] = e
    s = out["simple"]["all"]
    out["marks"] = {"outlasting above dying": all(s["outlasted - lost, " + k][1] > 0 for k in ("game", "fight")), "a kill not below outlasting": all(s["killed - outlasted, " + k][2] >= 0 for k in ("game", "fight"))}
    return out


# 4. Later stages.


def later_stages(work):
    per, clears, odd_stops = {}, [], []
    for path in sorted(glob.glob(os.path.join(work, "replays", "*.npz"))):
        if not os.path.basename(path).startswith(("human-", "early-", "as-agent-")):
            continue
        table, words = replays.coarse(*pays.load(path))
        for c in replays.credits(table):
            parts = pays.counts(table, words, c, "simple")
            at = slice(c.first + 1, c.last + 1)
            stage, was, playing = table["stage"][at], table["stage"][c.first : c.last], table["playing"][at] > 0
            clears += [(int(s) + 1, int(n) - int(s), float(p)) for s, n, p in zip(was, stage, parts["stage"]) if n != s]
            *_, found = stops.pay(table, c, steps.clock(table), versions.make("hold", FPS), FPS)
            odd_stops += [{"stage": s.stage + 1, "seconds": s.held / FPS, "game": os.path.basename(path)[:-4]} for s in found if not s.boss and s.held >= MARKS["stop_s"] * FPS]
            rose = (np.diff(table["score"][c.first : c.last + 1]) > 0) & playing & (table["lives"][at] > 0)
            for s in np.unique(was):
                m = was == s
                p = per.setdefault(int(s) + 1, collections.Counter())
                p["minutes"] += table.frames[at][m & playing].sum() / FPS / 60
                p["boss_minutes"] += table.frames[at][m & playing & (table["boss"][at] > 0)].sum() / FPS / 60
                p["credits"] += 1
                p["unpaid_scoring_steps"] += int((rose & (parts[versions.SCORED] == 0))[m].sum())
                for k in TERMS:
                    p[k] += float(parts[k][m].sum())
                p["longest_stop"] = max(p["longest_stop"], max([x.held / FPS for x in found if x.stage == s and not x.boss], default=0.0))
    for p in per.values():
        p["per_minute"] = sum(p[k] for k in TERMS) / p["minutes"]
        p["per_minute_without_clear"] = sum(p[k] for k in TERMS if k != "stage") / p["minutes"]
    ratio = {s: p["per_minute"] / per[1]["per_minute"] for s, p in per.items()}
    return {"stages": {s: dict(p) for s, p in sorted(per.items())}, "clears": len(clears), "wrong_clears": [c for c in clears if c[1] != 1 or c[2] != 10.0], "clears_by_stage": dict(collections.Counter(c[0] for c in clears)), "long_stops": odd_stops,
            "odd_rate": {s: r for s, r in ratio.items() if not 1 / MARKS["stage_ratio"] <= r <= MARKS["stage_ratio"]}, "ratio": ratio}


# 5. A decision every 2 frames.


def fed(counter, table, words, credit, windows, early=True):
    """[{term: pay} or None] of a credit, decision by decision."""
    out = []
    a = credit.first
    counter.begin(table.rows[a].tolist(), int(words[a]))
    for t in range(a + 1, credit.last + 1):
        row, word, n = table.rows[t].tolist(), int(words[t]), int(table.frames[t])
        out.append(counter.step(row, word, n, early and t == credit.last and credit.ended) if windows else counter.step(row, word, n))
    return out


def both_rates(work, rule="simple"):
    rows = []
    for path in sorted(glob.glob(os.path.join(work, "replays", "*.npz"))):
        fine, w2 = pays.load(path)
        whole, w4 = replays.coarse(fine, w2)
        for c in replays.credits(whole):
            end = 2 * c.last
            if c.ended and not fine["lives"][end - 1]:
                end -= 1  # the game was already over in the middle of its last step
            c2 = steps.Credit(2 * c.first, end, c.ended, c.whole)
            four = fed(reward.Counter(GAME, pays.RULES[rule]), whole, w4, c, False)
            plain = fed(reward.Counter(GAME, pays.RULES[rule]), fine, w2, c2, False)
            ours = fed(rate.Windows(GAME, pays.RULES[rule]), fine, w2, c2, True)
            to_end = fed(rate.Windows(GAME, pays.RULES[rule]), fine, w2, steps.Credit(2 * c.first, 2 * c.last, c.ended, c.whole), True, early=False)
            total = lambda out: {k: w * sum(x[k] for x in out if x) for k, w in pays.WEIGHT.items()}  # noqa: E731
            stream = lambda out: np.array([sum(w * x[k] for k, w in pays.WEIGHT.items()) if x else 0.0 for x in out])  # noqa: E731
            count = lambda out: {k: sum(x[k] for x in out if x) for k in pays.WEIGHT}  # noqa: E731
            g2 = rate.discount(pays.GAMMA, 2)
            rows.append({"game": os.path.basename(path)[:-4], "four": total(four), "plain": total(plain), "windows": total(ours), "to_end": total(to_end), "equal": count(four) == count(ours), "equal_to_end": count(four) == count(to_end), "mid": end % 2,
                         "d4": pays.discounted(stream(four)), "d_plain": pays.discounted(stream(plain), g2), "d_windows": pays.discounted(stream(ours), g2), "d_to_end": pays.discounted(stream(to_end), g2)})
    out = {"credits": len(rows), "ended_mid_step": sum(r["mid"] for r in rows), "unequal": [r["game"] for r in rows if not r["equal"]], "unequal_to_end": [r["game"] for r in rows if not r["equal_to_end"]]}
    for how in ("four", "plain", "windows", "to_end"):
        out[how] = {k: sum(r[how][k] for r in rows) for k in pays.WEIGHT}
    for how in ("plain", "windows", "to_end"):
        out[how + "_ratio"] = {k: out[how][k] / out["four"][k] for k in pays.WEIGHT}
        out[how + "_discounted_gap"] = max(abs(r["d_" + how] - r["d4"]) / max(1.0, abs(r["d4"])) for r in rows)
    out["marks"] = {"plain is the same": all(abs(r - 1) <= MARKS["naive"] for r in out["plain_ratio"].values()), "windows are the same": not out["unequal"] and out["windows_discounted_gap"] <= MARKS["discounted_gap"], "played to the window's end is the same": not out["unequal_to_end"] and out["to_end_discounted_gap"] <= MARKS["discounted_gap"]}
    return out

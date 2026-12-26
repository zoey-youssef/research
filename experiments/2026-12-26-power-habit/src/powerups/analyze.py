"""Reads trace.py's games and writes summary.json, the numbers README.md's report uses.

    python -I -B -X utf8 analyze.py <traces folder> <summary.json>

A step is 4 frames, 0.0675 s. Standard errors are over games (or over recordings, or over pairs of games)."""

import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves it out
from layout import COLUMNS, B, P

SECOND = 59.29 / 4
WINDOWS = {"1 s": 15, "2 s": 30, "5 s": 74, "10 s": 148, "20 s": 296}
PLAYS = 17
HIT = 15
"""Steps from a hit to `lives` falling, 60 frames, for a ship that leaves others. The last ship's falls on the hit."""
FIGHT = 289
"""Steps from the boss's entrance to the first hit any of the 400 games takes there (the first loss is at step 304)."""
JUMP = 16
"""Pixels an item moves in a step at the most: a slot can be filled again on the frame its item goes, so a longer way, or
another kind, is another item."""
NEAR = 24
"""Pixels a ship and an item are apart, along x and along y, at the most when it is picked up (checked frame by frame)."""

PART = 6000
"""Points for destroying a part of the first boss, the one thing there that scores more than 1,200 in a step."""


class Game:
    """One game, or the part of one that a recording holds: steps ``lo`` to ``hi`` of a trace."""

    def __init__(self, name, steps, rows, lo, hi):
        self.name, s = name, steps[lo:hi]
        rows = rows[(rows[:, 0] >= lo) & (rows[:, 0] < hi)] - np.array([lo, 0, 0, 0, 0])
        for i, c in enumerate(COLUMNS):
            setattr(self, c, s[:, i] if c in ("reward", "value") else s[:, i].astype(int))
        self.n = len(s)
        self.losses = [i for i in range(1, self.n) if self.playing[i] and self.playing[i - 1] and self.lives[i] == self.lives[i - 1] - 1]
        up = [i for i in range(self.n) if self.boss[i] and self.stage[i] == 0 and self.playing[i]]
        self.entrance = up[0] if up and up[0] > 0 else None
        self.end = next((i for i in range(self.n) if self.entrance is not None and i > self.entrance and self.stage[i] > 0), self.n)
        self.risk = np.array([self.playing[i] and self.state[i] == PLAYS and self.safe[i] == 0 for i in range(self.n)], bool)
        self.hits = [self.hit(i) for i in self.losses]
        self.last = [h for h, i in zip(self.hits, self.losses) if self.lives[i] == 0]
        self.items = items(rows, self)
        self.parts = np.diff(self.score, prepend=self.score[:1]) >= PART

    def hit(self, loss):
        """The first step on which the ship lost at step ``loss`` no longer plays."""
        i = loss
        while i > 0 and i > loss - HIT - 2 and self.state[i - 1] != PLAYS:
            i -= 1
        return i

    def ship(self, i):
        """How many ships were lost before step i."""
        return sum(h < i for h in self.hits)


class Item:
    """One item's time on screen. ``end`` is its last step there; ``how``: picked, left (the screen) or cut (the
    recording or the play ended)."""


def items(rows, g):
    out, open_ = [], {}
    by_step = {}
    for step, slot, kind, x, y in rows.tolist():
        by_step.setdefault(step, {})[slot] = (kind, x, y)
    for step in range(g.n):
        now = by_step.get(step, {})
        for slot, (kind, x, y) in now.items():
            it = open_.get(slot)
            if it is None or it.kind != kind or max(abs(x - it.path[-1][1]), abs(y - it.path[-1][2])) > JUMP:
                if it is not None:
                    close(it, g, out)
                it = Item()
                it.kind, it.path = kind, []
                open_[slot] = it
            it.path.append((step, x, y))
        for slot in [s for s in open_ if s not in now]:
            close(open_.pop(slot), g, out)
    for it in open_.values():
        close(it, g, out)
    return sorted(out, key=lambda i: i.start)


def close(it, g, out):
    it.start, it.end = it.path[0][0], it.path[-1][0]
    _, x, y = it.path[-1]
    nxt = it.end + 1
    if nxt >= g.n or not g.playing[nxt]:
        it.how = "cut"
    elif x <= 4 or x >= 220 or y <= 4 or y >= 316:
        near = abs(x - g.x[nxt]) <= NEAR + 12 and abs(y - g.y[nxt]) <= NEAR + 12
        it.how = "picked" if near and gained(it, g, nxt) else "left"
    else:
        it.how = "picked"
    it.paid = it.how != "picked" or it.kind not in (P, B) or gained(it, g, nxt)
    s, x, y = it.path[0]
    # 11 and 21 frames after the hit, so 2 to 6 steps; the last ship's may go on.
    it.dropped = it.kind == P and any(2 <= s - h <= 6 for h in g.hits if h not in g.last)
    it.last = it.kind == P and any(2 <= s - h <= 15 for h in g.last)
    # Knocked out of the ship, which plays on: a level and a P, or at level 0 a bomb and a B (the harness's README).
    fell = s > 0 and (g.power[s] < g.power[s - 1] if it.kind == P else g.bombs[s] < g.bombs[s - 1])
    it.knocked = bool(it.kind in (P, B) and fell and g.state[s] == PLAYS and max(abs(x - g.x[s]), abs(y - g.y[s])) <= 40)
    can = [(abs(x - g.x[s]), abs(y - g.y[s])) for s, x, y in it.path if g.state[s] == PLAYS]
    it.reach = len(can)
    it.nearest = min((float(np.hypot(*c)) for c in can), default=None)
    out.append(it)


def gained(it, g, i):
    return (g.power[i] > g.power[i - 1] or g.score[i] - g.score[i - 1] >= 2000) if it.kind == P else g.bombs[i] > g.bombs[i - 1]


def mean(v):
    v = [x for x in v if x is not None]
    if not v:
        return None
    return {"mean": round(float(np.mean(v)), 3), "se": round(float(np.std(v, ddof=1) / len(v) ** 0.5), 3) if len(v) > 1 else None, "n": len(v)}


def ratio(pairs, seed=0):
    """Sum of the first over the sum of the second, with the standard error of 2,000 redraws of the games."""
    a = np.array(pairs, float).reshape(-1, 2)
    if not a[:, 1].sum():
        return None
    draws = np.random.default_rng(seed).integers(0, len(a), (2000, len(a)))
    s = a[draws].sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        se = float(np.nanstd(s[:, 0] / s[:, 1]))
    return {"ratio": round(float(a[:, 0].sum() / a[:, 1].sum()), 4), "se": round(se, 4), "of": [round(float(a[:, 0].sum()), 1), int(a[:, 1].sum())]}


def where(g, it):
    if it.knocked:
        return "knocked out of the ship"
    at_boss = g.entrance is not None and it.start >= g.entrance
    if it.last:
        return "from the last ship"
    if it.dropped:
        return "from a ship lost at the boss" if at_boss else "from a ship lost before the boss"
    if g.stage[it.start] > 0 or (g.entrance is None and g.boss[it.start]):
        return None
    return "at the boss" if at_boss else "before the boss"


def item_table(games, stage_one=True):
    out = {}
    for kind, name in ((P, "P"), (B, "B")):
        for place in ("before the boss", "at the boss", "from a ship lost before the boss", "from a ship lost at the boss", "from the last ship", "knocked out of the ship"):
            sets = [[i for i in g.items if i.kind == kind and where(g, i) == place and (not stage_one or g.stage[i.start] == 0)] for g in games]
            every = [i for s in sets for i in s]
            if not every:
                continue
            row = {"appeared": len(every), "a game": round(len(every) / len(games), 2), "picked up": sum(i.how == "picked" for i in every), "left the screen": sum(i.how == "left" for i in every), "cut off": sum(i.how == "cut" for i in every)}
            # An item the ship could have reached: on screen with a ship that plays.
            row["share picked"] = ratio([(sum(i.how == "picked" for i in s if i.reach), sum(i.reach > 0 for i in s)) for s in sets])
            row["share picked, of those picked or left"] = ratio([(sum(i.how == "picked" for i in s), sum(i.how != "cut" for i in s)) for s in sets])
            wait = [i.reach / SECOND for i in every if i.how == "picked" and i.reach]
            row["seconds until picked, median"] = round(float(np.median(wait)), 1) if wait else None
            missed = [i for i in every if i.how != "picked" and i.reach]
            row["not picked: seconds within reach, median"] = round(float(np.median([i.reach / SECOND for i in missed])), 1) if missed else None
            row["not picked: nearest the ship came, pixels, quartiles"] = [round(float(q), 0) for q in np.percentile([i.nearest for i in missed], (25, 50, 75))] if missed else None
            row["not paid as expected"] = sum(not i.paid for i in every)
            out["%s, %s" % (name, place)] = row
    return out


def power_table(games):
    """Share of the steps a ship plays at each level, by place and by ship; the level at the boss's entrance."""
    out = {}
    share = lambda sel: {str(p): ratio([(int((sel(g) & (g.power == p)).sum()), int(sel(g).sum())) for g in games]) for p in range(4)}  # noqa: E731
    plays = lambda g: (g.state == PLAYS) & (g.playing == 1) & (g.stage == 0)  # noqa: E731
    idx = lambda g: np.arange(g.n)  # noqa: E731
    at = lambda g: (idx(g) >= g.entrance) & (idx(g) < g.end) if g.entrance is not None else np.zeros(g.n, bool)  # noqa: E731
    nth = lambda g: np.array([g.ship(i) for i in range(g.n)])  # noqa: E731
    for g in games:
        g.nth, g.at = nth(g), at(g)
    out["before the boss"] = share(lambda g: plays(g) & ~g.at)
    for n, name in enumerate(("first ship of the game", "second", "third")):
        out["at the boss, %s" % name] = share(lambda g, n=n: plays(g) & g.at & (g.nth == n))
    out["at the boss, all"] = share(lambda g: plays(g) & g.at)
    entrance = [int(g.power[g.entrance]) for g in games if g.entrance is not None]
    out["level at the boss's entrance"] = {str(p): entrance.count(p) for p in range(4)}
    out["steps at the boss at level 0, share of all steps"] = ratio([(int((plays(g) & g.at & (g.power == 0)).sum()), g.n) for g in games])
    for n, name in ((1, "second"), (2, "third")):
        best = []
        for g in games:
            sel = plays(g) & g.at & (g.nth == n)
            if sel.any() and g.entrance is not None and len(g.hits) >= n and g.hits[n - 1] >= g.entrance:
                best.append(int(g.power[sel].max()))
        out["ships that start at the boss, %s: highest level reached" % name] = {str(p): best.count(p) for p in range(4)}
    return out


def fight_table(games):
    """At the boss, on the steps a ship can be hit, from step `FIGHT` after the entrance on: hits per 100 steps and
    points a step, by the level on that step, for the game's first ship there and for the ships that start there."""
    out = {}
    for who in ("first", "later", "all"):
        for level in ("0", "1", "2", "3", "any"):
            hits, points, rises = [], [], []
            for g in games:
                if g.entrance is None:
                    continue
                first = g.ship(g.entrance)
                sel = g.risk & (np.arange(g.n) >= g.entrance + FIGHT) & (np.arange(g.n) < g.end)
                sel &= {"first": g.nth == first, "later": g.nth > first, "all": g.nth >= 0}[who]
                if level != "any":
                    sel &= g.power == int(level)
                hit = sum(1 for h in g.hits if sel[max(0, h - 1)] or sel[h])
                gain = np.diff(g.score, prepend=g.score[0])
                hits.append((100 * hit, int(sel.sum())))
                points.append((int(gain[sel].sum()), int(sel.sum())))
                rises.append((int((gain[sel] > 0).sum()), int(sel.sum())))
            if sum(s for _, s in hits):
                out["%s ship, level %s" % (who, level)] = {"hits per 100 steps": ratio(hits), "points a step": ratio(points), "share of steps that score": ratio(rises)}
    return out


def ships_table(games):
    """The ships that start after a loss in stage 1, by where the ship before was lost: how many take a P, how soon, and, at
    the boss, how long they last. Like for like: from the step the new ship first plays to its own hit."""
    out = {}
    for place in ("before the boss", "at the boss"):
        for n, name in ((1, "second ship"), (2, "third ship")):
            took, waits, lasts, points, parts = [], [], [], [], []
            for g in games:
                if len(g.hits) < n:
                    continue
                h = g.hits[n - 1]
                if g.stage[h] > 0 or h in g.last or (g.entrance is not None and h >= g.entrance) != (place == "at the boss"):
                    continue
                start = next((i for i in range(g.losses[n - 1], g.n) if g.state[i] == PLAYS), None)
                if start is None:
                    continue
                end = next((k for k in g.hits if k > start), None)
                stop = end if end is not None else g.n
                got = [i.end for i in g.items if i.kind == P and i.how == "picked" and start <= i.end < stop]
                took.append((int(bool(got)), 1))
                waits += [(got[0] - start) / SECOND] if got else []
                if end is not None:
                    lasts.append(end - start)
                    points.append(int(g.score[end] - g.score[start]))
                    parts.append(int(g.parts[start + 1 : end + 1].sum()))
            if took:
                out["%s, the one before lost %s" % (name, place)] = {"took a P": ratio(took), "seconds until the first P, median": round(float(np.median(waits)), 1) if waits else None, "steps it lasts": mean(lasts), "points it makes": mean(points), "boss parts it destroys": mean(parts)}
    return out


def protection_table(games):
    """The 2 s in which a ship that starts after a loss can't be hit, by character: how many steps of them pass, and what the
    ship's first bomb in them does. All stages."""
    rows = {}
    for g in games:
        for loss in g.losses:
            s = next((i for i in range(loss, g.n) if g.state[i] == PLAYS), None) if g.lives[loss] else None
            end = next((i for i in range(s + 1, g.n) if g.safe[i] <= 0), None) if s is not None and g.safe[s] > 0 else None
            if end is None:
                continue
            # More than 6 frames were left on the step before, so the count didn't just run out.
            bombed = g.bombs[end] < g.bombs[end - 1] and g.safe[end - 1] > 6
            row = rows.setdefault("Marion" if g.character[s] == 1 else "the other characters", {"steps": [], "bomb": [], "unprotected": []})
            row["steps"].append(end - s)
            row["bomb"].append(int(bombed))
            if bombed:
                row["unprotected"].append(int(g.safe[end] == 0))
    return {k: {"steps until it ends or a bomb, quartiles": [float(q) for q in np.percentile(v["steps"], (25, 50, 75))], "ships that bomb in it": mean(v["bomb"]), "of these bombs, the count goes to 0 (the others make it negative)": mean(v["unprotected"])} for k, v in rows.items()}


def bomb_table(games):
    """Steps from each bomb a playing ship drops, any stage and ship, to the next hit (the game's length if none): whether a
    bomb shields."""
    waits = []
    for g in games:
        for i in np.flatnonzero((np.diff(g.bombs) == -1) & (g.state[1:] == PLAYS) & (g.state[:-1] == PLAYS) & (g.action[1:] % 16 & 2 > 0)) + 1:
            h = next((h for h in g.hits if h >= i), None)
            waits.append(h - i if h is not None else g.n)
    return {"bombs": len(waits), "earliest hit after one, steps": int(min(waits)) if waits else None}


def after(g, i):
    """{window: reward} from step i + 1 on, with the discounted sums to the game's end."""
    r = g.reward[i + 1 :]
    t = np.arange(len(r))
    d = r * 0.995**t
    return {**{w: float(r[:k].sum()) for w, k in WINDOWS.items()}, "to the end": float(r.sum()), **{w + " at 0.995": float(d[:k].sum()) for w, k in WINDOWS.items()}, "to the end at 0.995": float(d.sum()), "to the end at 0.999": float((r * 0.999**t).sum())}


def targets(g, i, gamma, lam, longest):
    """PPO's target for the critic at step i + 1 (`gthrl.ppo.gae`'s returns) with 1, 2, ... ``longest`` steps left in the
    rollout, as an array. GAE stops at the rollout's end and takes the critic's value there. The game's end is worth 0."""
    r, v = g.reward[i + 1 :][:longest], np.append(g.value[i + 1 :], 0.0)[: longest + 1]
    delta = r + gamma * v[1 : len(r) + 1] - v[: len(r)]
    out = v[0] + np.cumsum(delta * (gamma * lam) ** np.arange(len(r)))
    return np.concatenate([out, np.full(longest - len(out), out[-1])])


def target(g, i, gamma, lam, rollout):
    """The mean of `targets` over the places step i + 1 can have in a rollout of ``rollout`` steps."""
    return float(targets(g, i, gamma, lam, rollout).mean())


def passed_on(gamma, lam, rollout, later):
    """The share of a reward ``later`` steps on that GAE hands to a step, averaged over the step's place in the rollout."""
    return (gamma * lam) ** later * max(0, rollout - later) / rollout


ROLLOUT = 128
"""The run's steps in a rollout: 8.6 s."""
CREDIT = [(g, lam, t) for t in (ROLLOUT, 256, 512) for g, lam in ((0.995, 0.95), (0.999, 0.95), (0.995, 0.99), (0.999, 0.99))]
"""(gamma, lambda, steps in a rollout); the first is the run's. All reuse the run's critic, which a run with them would train
anew."""
CRITIC = ((1, 15), (16, 45), (46, 75), (76, 105), (106, 150))
"""Steps after the change, 10 s in all, for the critic's estimate."""


def seen_table(games):
    """The reward that follows a step at the boss in the games as played, by the level on that step. Not a paired test."""
    out = {}
    for lo, hi, name in ((0, 1, "level 0 or 1"), (2, 3, "level 2 or 3")):
        rows = {}
        for g in games:
            if g.entrance is None:
                continue
            steps = np.flatnonzero(g.risk & (np.arange(g.n) >= g.entrance + FIGHT) & (np.arange(g.n) < g.end) & (g.power >= lo) & (g.power <= hi))[::5]
            for w, k in WINDOWS.items():
                c = np.concatenate([[0], np.cumsum(g.reward)])
                rows.setdefault(w, []).append((sum(c[min(g.n, i + 1 + k)] - c[i + 1] for i in steps), len(steps)))
        out[name] = {w: ratio(v) for w, v in rows.items()}
    return out


def ship_after(g, i):
    """The ship that plays on from step i: (steps until its hit, points until then)."""
    h = next((h for h in g.hits if h > i), g.n - 1)
    return h - i, int(g.score[h] - g.score[i])


def to_come(g, gamma=0.995):
    """The discounted reward from each step on, which the critic's value at that step estimates."""
    out, total = np.zeros(g.n), 0.0
    for t in range(g.n - 1, -1, -1):
        out[t] = total = g.reward[t] + gamma * total
    return out


def pairs(base, arm, keep=None):
    """(step, control game, changed game) of every seed both changed at the same step; ``keep``: only where it holds."""
    for seed in sorted(set(base) & set(arm)):
        a, b = base[seed], arm[seed]
        i, j = np.flatnonzero(a.changed), np.flatnonzero(b.changed)
        if not len(i) or not len(j):
            continue
        if i[0] != j[0] or not np.array_equal(a.score[: i[0]], b.score[: i[0]]):
            raise ValueError("seed %s: the games differ before the change" % seed)
        if keep is None or keep(a, int(i[0])):
            yield int(i[0]), a, b


def paired(base, arm, keep=None):
    """``arm`` minus ``base`` over `pairs`."""
    rows = {}
    add = lambda k, x, y: rows.setdefault(k, []).append((y - x, x, y))  # noqa: E731
    for i, a, b in pairs(base, arm, keep):
        ra, rb = after(a, i), after(b, i)
        for k in ra:
            add("reward, " + k, ra[k], rb[k])
        for gamma, lam, rollout in CREDIT:
            add("target, gamma %s, lambda %s, rollout %d" % (gamma, lam, rollout), target(a, i, gamma, lam, rollout), target(b, i, gamma, lam, rollout))
        (sa, pa), (sb, pb) = ship_after(a, i), ship_after(b, i)
        add("steps the ship lasts", sa, sb)
        for w, k in WINDOWS.items():
            add("ship hit within " + w, int(sa < k), int(sb < k))
        add("points the ship makes", pa, pb)
        for name, g0 in (("steps on which the ship scores", 1.0), ("the same, discounted at 0.995", 0.995)):
            own = [float(((np.diff(g.score[i : i + 1 + n]) > 0) * g0 ** np.arange(n)).sum()) for g, n in ((a, sa), (b, sb))]
            add(name, *own)
        add("boss parts the ship destroys", int(a.parts[i + 1 : i + 1 + sa].sum()), int(b.parts[i + 1 : i + 1 + sb].sum()))
        add("stage cleared", int(a.stage.max() > 0), int(b.stage.max() > 0))
        true = to_come(a), to_come(b)
        for lo, hi in CRITIC:
            if min(sa, sb) > hi:  # both ships still play
                w = slice(i + 1 + lo, i + 2 + hi)
                add("critic's value, steps %d to %d after" % (lo, hi), float(a.value[w].mean()), float(b.value[w].mean()))
                add("reward to come, steps %d to %d after" % (lo, hi), float(true[0][w].mean()), float(true[1][w].mean()))
    out = {}
    for k, v in rows.items():
        d = mean([x[0] for x in v])
        out[k] = {"control": round(float(np.mean([x[1] for x in v])), 3), "changed": round(float(np.mean([x[2] for x in v])), 3), "difference": d["mean"], "se": d["se"], "n": d["n"]}
    return out


def fetched(arm):
    """Of the ships steered to the P: how many get one before they are hit, how soon, and how many within the time they
    can't be hit."""
    got, waits, safe = [], [], []
    for g in arm.values():
        c = np.flatnonzero(g.changed)
        if not len(c):
            continue
        c = int(c[0])
        end = next((h for h in g.hits if h > c), g.n)
        up = np.flatnonzero(g.power[c:end] > 0)
        got.append(int(bool(len(up))))
        if len(up):
            waits.append(up[0] / SECOND)
            safe.append(int(g.safe[c + up[0]] > 0))
    return {"took a P before its hit": mean(got), "seconds until it has one, quartiles": [round(float(q), 1) for q in np.percentile(waits, (25, 50, 75))] if waits else None, "of these, while it couldn't be hit": mean(safe)}


def in_the_way(base, gone):
    """Whether the second ship goes for the P on screen. With the P (``base``) and without it (``gone``), how often the
    ship comes within `NEAR` of where the P is. The path is the one in ``base``, up to the step it is picked up there or leaves;
    without the P the ship is held against the same steps, so a ship that ignores it does both alike."""
    pairs = []
    for seed in sorted(set(base) & set(gone)):
        a, b = base[seed], gone[seed]
        c = np.flatnonzero(a.changed)
        if not len(c) or not len(np.flatnonzero(b.changed)):
            continue
        c = int(c[0])
        for it in a.items:
            if it.kind != P or not it.start <= c < it.end:
                continue
            touch = [0, 0]
            # With the step after, on which a P picked up is gone: its last place is where it was touched.
            for s, x, y in [*it.path, (it.end + 1, *it.path[-1][1:])]:
                if s <= c:
                    continue
                for k, g in enumerate((a, b)):
                    if s < g.n and g.state[s] == PLAYS and g.nth[s] == g.nth[c] and abs(x - g.x[s]) <= NEAR and abs(y - g.y[s]) <= NEAR:
                        touch[k] = 1
            pairs.append((int(it.how == "picked"), *touch))
    if not pairs:
        return None
    v = np.array(pairs)
    return {"Ps on screen": len(v), "picked up in the end": mean(v[:, 0]), "ship within reach of it": mean(v[:, 1]), "ship within reach of where it would be, P removed": mean(v[:, 2]), "difference": mean(v[:, 1] - v[:, 2])}


def load(folder):
    """Every trace's games. A recording can hold several: a new one starts where the score falls."""
    games = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        d, name = np.load(p), os.path.basename(p)[:-4]
        steps, rows = d["steps"], d["items"]
        score = steps[:, COLUMNS.index("score")]
        cuts = [0, *(np.flatnonzero(np.diff(score) < 0) + 1).tolist(), len(steps)]
        for k, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
            g = Game(name if len(cuts) == 2 else "%s/%d" % (name, k), steps, rows, lo, hi)
            if g.playing.any():
                games[g.name] = g
    return games


def describe(games):
    games = list(games)
    return {"games": len(games), "minutes": round(sum(g.n for g in games) / SECOND / 60, 1), "power": power_table(games), "items": item_table(games), "ships after a loss": ships_table(games), "protection of a new ship": protection_table(games), "bombs": bomb_table(games), "fight": fight_table(games), "reward after a step at the boss": seen_table(games)}


def main(traces, out):
    result = {}
    for snapshot in ("10000000", "24999936"):
        arms = {os.path.basename(f): load(f) for f in sorted(glob.glob(os.path.join(traces, snapshot, "*")))}
        for a in arms.values():
            power_table(list(a.values()))  # sets .nth and .at
        result[snapshot] = describe(arms["as-played"].values())
        result[snapshot]["paired"] = {name: paired(arms[name.split("-")[0] + "-same"], a) for name, a in arms.items() if name != "as-played" and name.split("-")[0] + "-same" in arms and not name.endswith("same")}
        # The change comes at the second ship to play at the boss, which can be the game's third and last.
        if "second-3" in arms:
            last = lambda g, i: int(g.lives[i]) == 1  # noqa: E731
            result[snapshot]["paired"]["second-3, the game's last ship"] = paired(arms["second-same"], arms["second-3"], last)
            result[snapshot]["paired"]["second-3, not the last"] = paired(arms["second-same"], arms["second-3"], lambda g, i: not last(g, i))
        # One level more at the same moment.
        for one, two in (("second-1", "second-2"), ("second-2", "second-3"), ("first-0", "first-2"), ("first-2", "first-3"), ("second-hold", "second-fetch-safe"), ("second-hold-5s", "second-fetch-5s"), ("second-hold", "second-hold-5s"), ("second-fetch-safe", "second-fetch-5s"), ("second-fetch", "second-fetch-5s")):
            if one in arms and two in arms:
                result[snapshot]["paired"]["%s against %s" % (two, one)] = paired(arms[one], arms[two])
        for name in ("second-same", "second-hold", "second-hold-5s", "second-fetch", "second-fetch-safe", "second-fetch-5s"):
            if name in arms:
                result[snapshot].setdefault("the second ship's first P", {})[name] = fetched(arms[name])
        if "second-no-P" in arms:
            result[snapshot]["does the second ship go for the P"] = in_the_way(arms["second-same"], arms["second-no-P"])
    human = load(os.path.join(traces, "human"))
    if human:
        result["Zoey, stage 1"] = describe(human.values())
        result["Zoey, stage 1, as Marion"] = describe([g for g in human.values() if np.bincount(g.character[g.playing == 1]).argmax() == 1])
    result["share of a later reward GAE passes on, averaged over the rollout"] = {"gamma %s, lambda %s, rollout %d" % c: {"%d s" % t: round(passed_on(*c, WINDOWS["%d s" % t]), 4) for t in (5, 10, 20)} for c in CREDIT}
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(*map(os.path.abspath, sys.argv[1:3]))

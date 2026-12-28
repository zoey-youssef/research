"""measure.py [SET ...] -> OUT/measured.json: dodging and the clear screen of traced games (README.md), a record a set."""

import glob
import json
import os
import sys

import numpy as np
from games import Game
from places import BOX, OUT
from survival import count, place
from survival.game import COLUMNS

X0, X1, Y0, Y1 = BOX
AHEAD, CLOSE, FPS, WIDE, HIGH, NEAR = 32, 12.0, 59.29, 224, 320, 20
"""NEAR: enemies that were shot end at most 16 pixels outside the picture, with the score going up; those that left end 24 or more outside."""
PLACE, SECONDS, FEW = 300, 5, 10
EDGE = 2
"""The box is known to about so many pixels: 33 of 47 hits lie in it, 46 in one so much wider (box.json)."""
SLACK = 4
"""A bullet that vanished as the ship was lost, at most so many pixels outside the box, is what it was lost to: places are known every 2 frames only."""
T = np.arange(AHEAD + 1)[None, :]
WINDOWS = ((0, 15), (15, 30), (30, 60), (60, None))
"""Seconds since the boss of stage 1 came. Fights last from 24 s (random play) to over 100 s, and the bullets change on the way: players are compared inside a window only."""
PARTS = {"before": (0, 0), "boss": (0, 1), "stage2": (1, 0)}


def would_hit(d, v, grow=0):
    """bool per bullet: whether it flies through the box, ``grow`` pixels wider all round, within `AHEAD` frames if the ship stays. d: from the ship, v: pixels a frame; [k, 2]."""
    x, y = d[:, :1] + v[:, :1] * T, d[:, 1:] + v[:, 1:] * T
    return ((x >= X0 - grow) & (x <= X1 + grow) & (y >= Y0 - grow) & (y <= Y1 + grow)).any(1)


def outside(d, v):
    """Pixels outside the box, at the nearest of the next 2 frames."""
    x, y = (d[:, None] + v[:, None] * np.arange(3)[None, :, None]).transpose(2, 0, 1)
    return np.maximum(np.maximum(X0 - x, x - X1), np.maximum(Y0 - y, y - Y1)).min(1)


def tracks(rows, same, jump):
    """[rows of one thing]: cut where the slot is empty for a row, the thing jumps, or the column ``same`` changes."""
    out = []
    for s in np.unique(rows[:, 1]):
        r = rows[rows[:, 1] == s]
        cut = (np.diff(r[:, 0]) != 1) | (np.abs(np.diff(r[:, 2:4], axis=0)).max(1) > jump)
        if same is not None:
            cut |= np.diff(r[:, same]) != 0
        out += np.split(r, np.flatnonzero(cut) + 1)
    return out


def on_picture(a):
    return (a[:, 2] >= 0) & (a[:, 2] < WIDE) & (a[:, 3] >= 0) & (a[:, 3] < HIGH)


def killers(g, bullets):
    """{row of a loss: the number of the bullet it was lost to}, without the unclear ones."""
    ends, out = {}, {}
    for n, t in enumerate(bullets):
        ends.setdefault(int(t[-1, 0]), []).append(n)
    for i in g.lost:
        there = ends.get(i - 1, [])
        if there:
            last = np.array([bullets[n][-1] for n in there])
            far = outside(last[:, 2:4] - (g.x[i - 1], g.y[i - 1]), last[:, 4:6])
            if far.min() <= SLACK:
                out[i] = there[int(far.argmin())]
    return out


def outcome(g, n, t, d, i, killer):
    """1 hit, 0 dodged, -1 not counted, of the bullet number ``n`` that is a threat from row ``i`` on. d: its places from the ship."""
    begin, end = int(t[0, 0]), int(t[-1, 0])
    for j in range(i, min(g.n - 1, end + 1) + 1):
        if j in g.lost:
            return 1 if killer.get(j) == n else -1
        if not g.steer[j] or g.bombed[j]:
            return -1
        m = j - begin
        if i < j <= end and (d[m] * t[m, 4:6]).sum() > 0 and np.hypot(*d[m]) > 16:  # past the ship
            return 0
    return 0


def dodging(g):
    """([(outcome, close call, stage, at the boss, s since the boss came)] of the threats, [(cause, s on the picture, s as a threat, stage, at the boss)] of the lost ships)."""
    bullets, threats, since, edge, losses = tracks(g.b, None, 24), [], {}, set(), []
    killer, second = killers(g, bullets), since_boss(g)
    for n, t in enumerate(bullets):
        r = t[:, 0].astype(int)
        d = t[:, 2:4] - np.stack([g.x[r], g.y[r]], 1)
        now = g.open[r] & would_hit(d, t[:, 4:6])
        if (g.open[r] & would_hit(d, t[:, 4:6], EDGE)).any():
            edge.add(n)
        if now.any():
            k = int(now.argmax())
            i = since[n] = int(r[k])
            what = outcome(g, n, t, d, i, killer)
            threats.append((what, int(what == 0 and np.hypot(*d[k : k + AHEAD].T).min() < CLOSE), int(g.stage[i]), int(g.boss[i]), float(second[i])))
    for i in g.lost:
        n, where = killer.get(i), (int(g.stage[i - 1]), int(g.boss[i - 1]))
        if n is None:
            losses.append(("unclear", 0.0, 0.0, *where))
        else:
            losses.append(("threat" if n in since else "at the edge" if n in edge else "flown into", 2 * int(on_picture(bullets[n]).sum()) / FPS, 2 * (i - since[n]) / FPS if n in since else 0.0, *where))
    return threats, losses


def since_boss(g):
    """[n]: seconds since the boss of stage 1 came; below 0 before it, and all of a game without one."""
    first = np.flatnonzero(g.boss & (g.stage == 0))
    return 2 * (np.arange(g.n) - (first[0] if len(first) else g.n)) / FPS


def enemies(g):
    """{"down", "left", "bomb"}: how the enemies before the boss of stage 1 ended; those still there when the game ends don't count."""
    out = dict.fromkeys(("down", "left", "bomb"), 0)
    for t in tracks(g.e, 4, 40):
        begin, i, (x, y) = int(t[0, 0]), int(t[-1, 0]), t[-1, 2:4]
        near = max(-x, x - WIDE + 1, -y, y - HIGH + 1) <= NEAR
        if i < g.n - 2 and g.playing[i + 1] and g.stage[i] == 0 and not g.boss[begin] and (near or on_picture(t).any()):
            out["left" if not near else "bomb" if g.bombed[i] else "down"] += 1
    return out


def screen(g):
    """{"way", "boss"}: [rows in play, 3] of stage 1: (the place in the stage or the second of the fight, enemies, bullets on the picture)."""
    many = [np.bincount(a[on_picture(a), 0].astype(int), minlength=g.n) for a in (g.e, g.b)]
    at = np.cumsum(2 * g.moves * (g.stage == 0))
    out = {"way": np.stack([at, *many], 1)[g.steer & ~g.boss & (g.stage == 0)].astype(float)}
    out["boss"] = np.stack([since_boss(g), *many], 1)[g.steer & g.boss & (g.stage == 0)].astype(float)
    return out


def fight(g):
    """The boss fight of stage 1 as survival-measures has it, a step every 4 frames; None without one. Every bomb that goes counts as dropped: a recording doesn't say which button was held."""
    col = {k: g.ram[::2, g.c[k]] for k in COLUMNS if k in g.c}
    n = len(col["lives"])
    col.update(frames=np.full(n, 4), shot=np.zeros(n), bomb=np.ones(n))
    b = g.b[(g.b[:, 0] % 2 == 0) & on_picture(g.b)]
    return place.of_game(np.stack([col[k] for k in COLUMNS], 1), np.stack([b[:, 0] // 2, b[:, 2], b[:, 3]], 1), [])


def ranged(a, b, w, by=1.0, digits=4):
    """[value, low, high] of ``by`` * sum(a) / sum(b), a and b one per game."""
    r = by * count.ratio(w @ np.asarray(a, float), w @ np.asarray(b, float))
    return [None if not np.isfinite(v) else round(float(v), digits) for v in (r[0], *count.bounds(r))]


def curve(rows, step):
    """[[from, enemies, bullets]] per ``step`` of the first column, where at least `FEW` games (or all) have rows; a row counts alike in every game."""
    out = []
    for k in range(int(max((r[:, 0].max() for r in rows if len(r)), default=-1) // step) + 1):
        there = [x for x in (r[r[:, 0] // step == k] for r in rows) if len(x)]
        if len(there) >= min(FEW, len(rows)):
            out.append([k * step, *np.concatenate(there)[:, 1:].mean(0).round(2).tolist()])
    return out


def dodged(all_threats, inside, open_, w):
    """The threats of each game for which ``inside`` holds, counted. ``open_``: per game, the minutes in that part with a ship that can be steered and hit. The share leaves out the threats whose end can't
    be told (a bomb, a ship lost to another bullet); ``if_all_hit`` and ``if_none_hit`` are the share with all of those counted as hits, and as dodged."""
    hit, away, unknown, close = np.array([[sum(t[0] == 1 for t in x), sum(t[0] == 0 for t in x), sum(t[0] == -1 for t in x), sum(t[1] for t in x)] for x in ([t for t in a if inside(t)] for a in all_threats)]).T
    n = hit + away
    return {
        "games": int((np.asarray(open_) > 0).sum()), "threats": int(n.sum()), "hit": int(hit.sum()), "not_counted": int(unknown.sum()), "close_calls": int(close.sum()), "dodged": ranged(away, n, w),
        "if_all_hit": ranged(away, n + unknown, w), "if_none_hit": ranged(away + unknown, n + unknown, w), "hits_per_100": ranged(hit, n, w, 100, 2), "threats_a_minute": ranged(n, open_, w, digits=2),
    }


def measure(games):
    w = count.draws(len(games))
    both, ends, seen = [dodging(g) for g in games], [enemies(g) for g in games], [screen(g) for g in games]
    out = {"games": len(games)}
    for name, (stage, boss) in PARTS.items():
        lost = {k: [sum(x[0] == k and x[3:] == (stage, boss) for x in b) for _, b in both] for k in ("threat", "at the edge", "flown into", "unclear")}
        minutes = [2 * (g.open & (g.stage == stage) & (g.boss == bool(boss))).sum() / FPS / 60 for g in games]
        out[name] = {
            **dodged([a for a, _ in both], lambda t, part=(stage, boss): t[2:4] == part, minutes, w), "ships_lost": {k: sum(v) for k, v in lost.items()},
            "flown_into_share": ranged(lost["flown into"], np.sum([lost[k] for k in ("threat", "at the edge", "flown into")], 0), w),
        }
    out["boss"]["windows"] = []
    for low, high in WINDOWS:
        top = high or float("inf")
        minutes = [2 * (g.open & g.boss & (g.stage == 0) & (since_boss(g) >= low) & (since_boss(g) < top)).sum() / FPS / 60 for g in games]
        got = dodged([a for a, _ in both], lambda t, low=low, top=top: t[2:4] == (0, 1) and low <= t[4] < top, minutes, w)
        out["boss"]["windows"].append({"from_s": low, "to_s": high, "enough": got["games"] >= FEW, **got})
    arrive = [g.ram[np.flatnonzero(g.boss & (g.stage == 0))[0], g.c["power"]] for g in games if (g.boss & (g.stage == 0)).any()]
    out["shot_power_at_the_boss"] = {"games": len(arrive), "mean": round(float(np.mean(arrive)), 2) if arrive else None}
    known = np.array([x[1:3] for _, b in both for x in b if x[0] != "unclear"]).reshape(-1, 2)
    if len(known):
        out["lost_to"] = dict(zip(("s_on_picture", "s_as_threat"), np.percentile(known, (25, 50, 75), axis=0).T.round(2).tolist()))
    down, left, bomb = (np.array([e[k] for e in ends]) for k in ("down", "left", "bomb"))
    out["enemies"] = {"down": int(down.sum()), "left": int(left.sum()), "bomb": int(bomb.sum()), "shot_down": ranged(down, down + left, w), "with_bombs": ranged(down + bomb, down + left + bomb, w)}
    for name, step in (("way", PLACE), ("boss", SECONDS)):
        rows = [s[name] for s in seen]
        out["screen_" + name] = {**{k: ranged([r[:, i].sum() for r in rows], [len(r) for r in rows], w, digits=2) for i, k in ((1, "enemies"), (2, "bullets"))}, "curve": curve(rows, step)}
    fights = [f for f in map(fight, games) if f is not None]
    if fights:
        way = place.out_of_the_way(fights)
        out["out_of_the_way"] = {"fights": len(fights), "moments": int(way[:, 0].sum()), "near": int(way[:, 5].sum()), "closer": ranged(way[:, 1], way[:, 2], count.draws(len(fights)))}
    return out


def main():
    found = {}
    for s in sys.argv[1:] or sorted(os.listdir(OUT + "/traces")):
        found[s] = measure([Game(p) for p in sorted(glob.glob("%s/traces/%s/*.npz" % (OUT, s)))])
        print(s, json.dumps(found[s]), flush=True)
    with open(OUT + "/measured.json", "w") as f:
        json.dump(found, f, indent=1)


if __name__ == "__main__":
    main()

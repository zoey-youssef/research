"""The four looks on drawn states (plan.md, "Method"): from the pictures to the numbers."""

from __future__ import annotations

import numpy as np

import looks as L
import pictures as P

PARTS = (("way", False), ("way", True), ("boss", False), ("boss", True))


def versions(d):
    """{name: uint8 [n, 4, H, W]} of every change, ``as drawn`` included."""
    n, as_is = len(d["base"]), d["base"][:, 1:]
    out = {"as drawn": as_is, "one step earlier": d["base"][:, :-1], "ship moved": d["moved"]}
    for k in P.COUNTS:
        out["bombs %d" % k] = np.stack([P.with_icons(as_is[i], d["bombs"][i, k]) for i in range(n)])
    for j, k in enumerate(P.SHIP_COUNTS):
        out["ships %d" % k] = np.stack([P.with_ships(as_is[i], d["ships"][i, j]) for i in range(n)])
    out["bullet"] = np.stack([P.bullet(as_is[i], int(d["x"][i]), int(d["y"][i])) for i in range(n)])
    out["icons in the other corner"] = np.stack([P.corner_icons(as_is[i], d["bombs"][i, 0], d["bombs"][i, P.FULL]) for i in range(n)])
    return out


CONTROLS = ("ship moved", "bullet", "icons in the other corner", "one step earlier")


def look1(d, g, out):
    """``out``: {version: `nets.outputs`} of one agent."""
    full, now = out["bombs 3"], out["as drawn"]
    sd = float(full["v"].std())
    parts = {"%s, %s" % (ph, "danger" if dg else "calm"): (d["phase"] == ph) & (d["danger"] == dg) for ph, dg in PARTS}
    r = {"p": g.mean(now["p"]), "p_full": g.mean(full["p"]), "value_sd": sd, "bombs": {}, "controls": {}, "ships": {}, "parts": {}}
    for k in P.COUNTS[:-1]:
        x = out["bombs %d" % k]
        r["bombs"][str(k)] = {**L.effect(g, x["p"], x["z"], full["p"], full["z"]), "value": L.value_effect(g, x["v"], full["v"], sd), "all": g.mean(np.abs(x["all"] - full["all"]).sum(1) / 2)}
    for name in CONTROLS:
        x = out[name]
        r["controls"][name] = {**L.effect(g, x["p"], x["z"], now["p"], now["z"]), "value": L.value_effect(g, x["v"], now["v"], sd), "all": g.mean(np.abs(x["all"] - now["all"]).sum(1) / 2)}
    for k in P.SHIP_COUNTS[:-1]:
        x, most = out["ships %d" % k], out["ships 3"]
        r["ships"][str(k)] = {**L.effect(g, x["p"], x["z"], most["p"], most["z"]), "value": L.value_effect(g, x["v"], most["v"], sd)}
    for name, where in parts.items():
        if len(np.unique(g.of[where])) < 2:
            r["parts"][name] = {"n": int(where.sum())}
            continue
        e = {str(k): L.effect(g, out["bombs %d" % k]["p"], out["bombs %d" % k]["z"], full["p"], full["z"], where, 0.99) for k in P.COUNTS[:-1]}
        r["parts"][name] = {"n": int(where.sum()), "p_full": g.mean(full["p"], where, 0.99), "bombs": e, "large": any(map(L.large, e.values())), "small": all(map(L.small, e.values()))}
    effects = list(r["bombs"].values())
    r["added"] = after_the_fact(d, g, now, full, out)
    r["outcome"] = L.outcome(effects, r["controls"]["ship moved"])
    r["value_outcome"] = L.value_outcome([e["value"] for e in effects], r["controls"]["ship moved"]["value"])
    r["direction"] = L.direction(effects[0])
    size = lambda a, b: np.abs(out[a]["z"] - out[b]["z"])  # noqa: E731
    r["over_same_size"] = g.mean(size("bombs 0", "bombs 3") - size("icons in the other corner", "as drawn"))
    return r


def after_the_fact(d, g, now, full, out):
    """Numbers that plan.md doesn't have, added when the first full run gave "can't tell": how the bomb action is chosen at all."""
    acts = now["all"][:, P.MASK] if now["all"].shape[1] == P.N_ACTIONS else now["all"]
    boss, value = d["phase"] == "boss", lambda a, b: np.abs(out[a]["v"] - out[b]["v"]) / float(full["v"].std())
    where = {"in danger": d["danger"], "not in danger": ~d["danger"], **{"at the boss, %d bombs really left" % k: boss & (d["n_bombs"] == k) for k in P.COUNTS}}
    p = np.clip(now["p"], 1e-12, 1 - 1e-12)
    return {
        "bomb_entropy": float(-(p * np.log(p) + (1 - p) * np.log(1 - p)).mean() / np.log(2)),
        "quantiles": [float(q) for q in np.quantile(now["p"], (0.05, 0.25, 0.5, 0.75, 0.95))], "spread": float(now["z"].std()),
        "chance": {k: g.mean(now["p"], w) for k, w in where.items() if len(np.unique(g.of[w])) > 1},
        "evenness": float(-(acts * np.log(np.maximum(acts, 1e-30))).sum(1).mean() / np.log(acts.shape[1])),
        "value_over_same_size": g.mean(value("bombs 0", "bombs 3") - value("icons in the other corner", "as drawn")),
    }


def look2(d, v, stages, activations, products, share_pairs=2000):
    """{stage: {"bombs", "ships": (accuracy, low, high), "moved": how far the features go from 3 bombs to 0, against two states apart}}.
    ``activations(stacks, stage)``."""
    n, g, out = len(d["base"]), L.Groups(d["group"]), {}
    rng = np.random.default_rng(0)
    i, j = rng.integers(0, n, share_pairs), rng.integers(0, n, share_pairs)
    for stage in stages:
        out[stage] = {}
        for what, counts in (("bombs", P.COUNTS), ("ships", P.SHIP_COUNTS)):
            K = products(np.concatenate([activations(v["%s %d" % (what, k)], stage) for k in counts]))
            label, group = np.repeat(counts, n), np.tile(d["group"], len(counts))
            right = L.read_out(K, label, group).reshape(len(counts), n).mean(0)
            out[stage][what] = g.mean(right)
            if what == "bombs":
                sq = np.diag(K)
                apart = lambda a, b: np.sqrt(np.maximum(sq[a] + sq[b] - 2 * K[a, b], 0)).mean()  # noqa: E731
                m = np.arange(n)
                out[stage]["moved"] = float(apart(m, m + 3 * n) / apart(i + 3 * n, j + 3 * n))
    return out


def look3(maps, g):
    out = {}
    for name, m in maps.items():
        share, others = L.box_shares(m, P.ICONS)
        mean = others.mean(0)
        area = (P.ICONS[0].stop - P.ICONS[0].start) * (P.ICONS[1].stop - P.ICONS[1].start) / (P.H * P.W)
        out[name] = {"share": g.mean(share), "times_area": float(share.mean() / area), "rank": float((mean < share.mean()).mean()), "boxes": int(len(mean))}
    return out


def moments(d, seed=0):
    """[(what it shows, its row)]: six typical moments, drawn at random within their kind."""
    rng, out, used = np.random.default_rng(seed), [], set()
    boss = d["phase"] == "boss"
    kinds = [
        ("on the way, calm", ~boss & ~d["danger"]), ("on the way, in danger", ~boss & d["danger"]), ("at the boss, calm", boss & ~d["danger"] & (d["n_bombs"] == 3)),
        ("at the boss, in danger", boss & d["danger"] & (d["n_bombs"] > 0)), ("at the boss, no bombs left", boss & (d["n_bombs"] == 0)), ("at the boss, last ship", boss & (d["n_ships"] == 1)),
    ]
    for name, where in kinds:
        rows = [i for i in np.flatnonzero(where) if i not in used]
        if rows:
            out.append((name, int(rng.choice(rows))))
            used.add(out[-1][1])
    return out


def truth(d, g):
    """Of the states in danger: how often the ship is hit in the next 1.5 s."""
    w = d["danger"]
    return {"n": int(w.sum()), "nothing pressed": 1.0, "bomb pressed, 0 left": g.mean(d["truth"][:, 0], w), "bomb pressed, 3 left": g.mean(d["truth"][:, 1], w)}

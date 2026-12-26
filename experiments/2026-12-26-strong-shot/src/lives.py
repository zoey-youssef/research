"""The questions of plan.md, asked of the games that play.py wrote. Numpy only."""

from __future__ import annotations

import os

import numpy as np

STEP_S = 4 / 59.29
DRAWS = 4000
HALF = 0.5
YES, NO, OPEN, NOTHING = "yes", "no", "open", "nothing to explain"
CAUSES = {
    "A. More damage changes the fight": ("strong, weak's damage", "weak, strong's damage"),
    "B. The look of a strong ship and its shot": ("strong, slow bullets, weak's damage",),
    "C. The suddenness": ("strong early",),
    "D. Faster enemy bullets": ("strong, slow bullets", "weak, fast bullets"),
}
START = {"A. More damage changes the fight": ("strong, tougher enemies",)}
"""Before the boss."""
REST = "strong, slow bullets, weak's damage"
"""Of this arm the part that it doesn't give back counts."""


def load(folder):
    """{"games": [seed], "arms": {arm: {"life" [games, draws] in seconds, "lost"}}, "looks" [games, 8, 2], "path" {name: [games, 5]}, "level" [games]}."""
    files = sorted((f for f in os.listdir(folder) if f.endswith(".npz")), key=lambda f: int(f[:-4]))
    life, lost, looks, path, level = {}, {}, [], {}, []
    for f in files:
        with np.load(os.path.join(folder, f)) as z:
            level.append(int(z["level"]))
            mine = {}
            for k in z.files:
                if k.endswith("|end"):
                    mine.setdefault(k.split("|")[1], []).append(z[k][:2])
                elif k.startswith("path|"):
                    path.setdefault(k[5:], []).append(z[k])
            if "looks" in z.files:
                looks.append(z["looks"])
        for a, v in mine.items():
            v = np.array(v, float)
            life.setdefault(a, []).append(v[:, 0] * STEP_S)
            lost.setdefault(a, []).append(v[:, 1])
    return {"games": [int(f[:-4]) for f in files], "arms": {a: {"life": np.array(life[a]), "lost": np.array(lost[a])} for a in life}, "looks": np.array(looks), "path": {k: np.array(v) for k, v in path.items()}, "level": np.array(level)}


def again(n, draws=DRAWS, seed=0):
    """[draws, n] games drawn with replacement."""
    return np.random.default_rng(seed).integers(0, n, (draws, n))


def spread(x):
    return [float(v) for v in np.percentile(x, (2.5, 97.5))]


def share_of(arm, means):
    """The share of the drop from ``means`` ({arm: mean life, or an array of them})."""
    drop = means["weak"] - means["strong"]
    if arm.startswith("weak") or arm == REST:
        return (means["weak"] - means[arm]) / drop
    return (means[arm] - means["strong"]) / drop


def verdict(point, low, high):
    return YES if point >= HALF and low > 0 else NO if high < HALF else OPEN


def judge(lives, causes=None):
    """``lives``: {arm: [games, draws] seconds}. Returns {"drop", "arms", "causes"}: plan.md's marks for one agent at one place."""
    per = {a: v.mean(1) for a, v in lives.items()}
    at = again(len(per["weak"]))
    means, drawn = {a: float(v.mean()) for a, v in per.items()}, {a: v[at].mean(1) for a, v in per.items()}
    out = {"games": len(per["weak"]), "arms": {a: {"mean": means[a], "range": spread(drawn[a]), "median": float(np.median(lives[a]))} for a in per}, "drop": means["weak"] - means["strong"], "drop_range": spread(drawn["weak"] - drawn["strong"]), "causes": {}}
    for cause, arms in (causes or CAUSES).items():
        arms = [a for a in arms if a in per]
        if not arms:
            continue
        if out["drop_range"][0] <= 0:
            out["causes"][cause] = {"verdict": NOTHING, "shares": {}}
            continue
        got = {}
        for a in arms:
            low, high = spread(share_of(a, drawn))
            point = float(share_of(a, means))
            got[a] = {"share": point, "range": [low, high], "says": verdict(point, low, high)}
        says = {g["says"] for g in got.values()}
        out["causes"][cause] = {"verdict": says.pop() if len(says) == 1 else OPEN, "shares": got}
    return out


def after(folder, arms):
    """What was looked at after the games, without marks: the difference of two arms' lives and lost ships (mean, range over games), and per arm the share of the time at each level and the ships lost at each."""
    def gap(a, b, what="life"):
        v = arms[a][what].mean(1) - arms[b][what].mean(1)
        return float(v.mean()), spread(v[again(len(v))].mean(1))

    out = {"no fire, weak less strong": gap("weak, no fire", "strong, no fire"), "levels": {}}
    if REST in arms:
        out["weak less both undone"] = gap("weak", REST)
        out["bullets undone too"] = gap(REST, "strong, weak's damage")
        out["damage undone too"] = gap(REST, "strong, slow bullets")
        out["lost before the moment"] = [int((arms["strong early"]["life"] == 0).sum()), int(arms["strong early"]["life"].size)]
    else:
        out["ships"] = {a: gap(a, "weak", "lost") for a in arms if a != "weak"}
    time, lost = {}, {}
    for f in sorted(x for x in os.listdir(folder) if x.endswith(".npz")):
        with np.load(os.path.join(folder, f)) as z:
            power = [str(c) for c in z["columns"]].index("power")
            for k in z.files:
                if k.endswith("|rows"):
                    a, n, gone = k.split("|")[1], int(z[k[:-4] + "end"][0]), z[k[:-4] + "end"][1]
                    level = z[k][: max(1, n), power].astype(int)
                    time[a] = time.get(a, 0) + np.bincount(level, minlength=4)
                    if gone:
                        lost[a] = lost.get(a, 0) + np.bincount(level[-1:], minlength=4)
    for a in time:
        out["levels"][a] = {"time": [float(x) for x in time[a] / time[a].sum()], "lost": [int(x) for x in lost.get(a, np.zeros(4))]}
    return out

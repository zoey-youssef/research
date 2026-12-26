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

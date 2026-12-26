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


def look_lives(folder):
    """{"<moment>: <arm>": [games, draws] seconds, NaN where the moment never came}, and per arm [bullets, enemies, level] over the first 10 seconds."""
    life, seen = {}, {}
    for f in sorted((f for f in os.listdir(folder) if f.endswith(".npz")), key=lambda f: int(f[:-4])):
        with np.load(os.path.join(folder, f)) as z:
            at, mine = [[str(c) for c in z["columns"]].index(x) for x in ("balls", "enemies", "power")], {}
            for k in z.files:
                if k.endswith("|end"):
                    mine.setdefault(k.split("|")[1], []).append(z[k][0] * STEP_S)
                elif k.endswith("|rows"):
                    seen.setdefault(k.split("|")[1], []).append(z[k][: max(1, int(z[k[:-4] + "end"][0]))][:148, at])
        for a, v in mine.items():
            life.setdefault(a, []).append(v)
    return {a: np.array(v, float) for a, v in life.items()}, {a: [float(x) for x in np.concatenate(v).mean(0)] for a, v in seen.items()}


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


def complete(folder, want, known=None, seeds=100):
    """Raises unless the folder holds ``want`` games, or the ``known`` smaller number, or every seed was tried (a seed that never reaches the moment leaves a .none file)."""
    names = os.listdir(folder)
    n, none = (sum(f.endswith(e) for f in names) for e in (".npz", ".none"))
    if n < want and n != known and n + none < seeds:
        raise ValueError("%s: %d games of %d, and only %d seeds tried" % (os.path.basename(folder), n, want, n + none))


def as_stored(traces, games, wait, cap):
    """[games] seconds from the change to the lost ship in the agent's stored test games: one play each, going on at the level it had."""
    out = []
    for seed in games:
        with np.load(os.path.join(traces, "%d.npz" % seed)) as z:
            s = z["steps"]  # boss, lives, stage
        at = np.flatnonzero((s[:, 0] > 0) & (s[:, 2] == 0))[0] + wait
        gone = np.flatnonzero(s[at:, 1] < s[at, 1])
        out.append(min((int(gone[0]) if len(gone) else len(s) - at) * STEP_S, cap))
    return np.array(out)


def before_change(d, stored):
    """Per level that the ship had just before the change: games, mean life (range) per arm, and of the stored games that went on at that level."""
    out = {}
    for n in range(4):
        at = d["level"] == n
        if at.any():
            pick = again(int(at.sum()))
            out[n] = {"games": int(at.sum()), "arms": {a: [float(v.mean()), spread(v[pick].mean(1))] for a, v in [(a, x["life"].mean(1)[at]) for a, x in d["arms"].items()] + [("the stored game, own level", stored[at])]}}
    return out


def on_screen(folder, arms, first=150, last=225):
    """{arm: [bullets, enemies]} on screen from decision ``first`` to ``last``, of the ships still there."""
    got = {a: [] for a in arms}
    for f in sorted(x for x in os.listdir(folder) if x.endswith(".npz")):
        with np.load(os.path.join(folder, f)) as z:
            at = [[str(c) for c in z["columns"]].index(x) for x in ("balls", "enemies")]
            for k in z.files:
                if k.endswith("|rows") and k.split("|")[1] in got:
                    got[k.split("|")[1]].append(z[k][: int(z[k[:-4] + "end"][0])][first:last, at])
    return {a: [float(x) for x in np.concatenate(v).mean(0)] for a, v in got.items()}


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
        out["same damage and bullets, look apart"] = gap("weak, strong's damage", "strong, slow bullets")
        out["on screen"] = on_screen(folder, ("weak", "strong", "weak, strong's damage", "strong, slow bullets", REST))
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


MUCH = 0.25
MAIN, SECOND = "one part left", "second form"
"""plan.md, "The look test"."""


def cost(strong, weak):
    """1 less the mean life of ``strong`` over that of ``weak`` ([games], NaN where the moment never came), with its range over games."""
    ok = ~(np.isnan(strong) | np.isnan(weak))
    strong, weak = strong[ok], weak[ok]
    pick = again(len(weak))
    return {"cost": float(1 - strong.mean() / weak.mean()), "range": spread(1 - strong[pick].mean(1) / weak[pick].mean(1)), "games": int(ok.sum())}


def look_test(lives):
    """``lives``: {"<moment>: <arm>": [games, draws] seconds}. Returns the costs and what plan.md's marks say of cause B at the boss."""
    out, per = {}, {a: np.array([x[~np.isnan(x)].mean() if (~np.isnan(x)).any() else np.nan for x in v]) for a, v in lives.items()}
    for when in (MAIN, SECOND):
        got = {arm: cost(per["%s: %s" % (when, arm)], per[when + ": weak look"]) for arm in ("strong look", "weak look, fast bullets")}
        c = got["strong look"]
        low, high = c["range"]
        says = "costs much" if c["cost"] >= MUCH and low > 0 else "it doesn't" if high < MUCH else OPEN
        out[when] = {"arms": {a: [float(np.nanmean(per["%s: %s" % (when, a)])), spread(np.nanmean(per["%s: %s" % (when, a)][again(len(c_all))], 1))] for c_all in [per[when + ": weak look"]] for a in ("weak look", "strong look", "weak look, fast bullets")}, "costs": got, "says": OPEN if when == SECOND and says == "costs much" else says}
    out["B at the boss"] = YES if out[MAIN]["says"] == "costs much" else NO if out[MAIN]["says"] == out[SECOND]["says"] == "it doesn't" else OPEN
    return out


def planted(weak, share, tests=200):
    """How often the main mark says "costs much" in made-up tests: games drawn from the real weak-look lives ([games, draws]), both looks from the same game's lives, the strong one's all shorter by ``share``."""
    rng, named = np.random.default_rng(1), 0
    weak = weak[~np.isnan(weak).any(1)]
    for _ in range(tests):
        at = rng.integers(0, len(weak), len(weak))
        one, two = (np.take_along_axis(weak[at], rng.integers(0, weak.shape[1], weak.shape), 1).mean(1) for _ in range(2))
        c = cost(two * (1 - share), one)
        named += c["cost"] >= MUCH and c["range"][0] > 0
    return named / tests


def look_after(lives):
    """Looked at after the look test, without marks. Per moment: the share of ships lost within 3 seconds; at the main one also the cost without the games of the largest differences, per draw, the median game, and how often a planted cost is named."""
    out = {}
    for when in (MAIN, SECOND):
        for arm in ("weak look", "strong look", "weak look, fast bullets"):
            v = lives["%s: %s" % (when, arm)]
            out["%s: %s" % (when, arm)] = float((v[~np.isnan(v)] <= 3).mean())
    weak, strong = (lives["%s: %s" % (MAIN, a)] for a in ("weak look", "strong look"))
    ok = ~(np.isnan(weak).all(1) | np.isnan(strong).all(1))
    weak, strong = weak[ok], strong[ok]
    w, s = np.nanmean(weak, 1), np.nanmean(strong, 1)
    order = np.argsort(s - w)
    out["largest"] = float((w - s)[order[0]])
    out["without"] = {n: cost(s[order[n:]], w[order[n:]]) for n in (1, 2)}
    out["medians"] = [float(np.median(w)), float(np.median(s))]
    out["draws"] = [float(1 - np.nanmean(strong[:, d]) / np.nanmean(weak[:, d])) for d in range(weak.shape[1])]
    out["planted"] = {str(x): planted(weak, x) for x in (0.45, 0.3, 0.0)}
    return out

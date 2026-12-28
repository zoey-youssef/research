"""The checks that need the game (plan.md, "Checks that can fail"), on seeds that aren't scored. Run by main.py before the full run, in the color agents' environment: rigcheck.py <where.json> <agent>. Exits 1 if one fails."""

import json
import os
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import play as P  # noqa: E402
import rig as R  # noqa: E402


def track(r, kept, strong, speed, acts, made=None):
    """The bullets' places after every decision of a quiet game on one path; the speeds of new bullets are added to ``made``. ``strong`` 2: level 2 instead of 3."""
    r.back(kept, 1)
    r.write([(R.POWER, 2), (R.POWER_TIME, 0)] if strong == 2 else P.level("boss", strong))
    old = {}
    if speed:
        r.speed = R.Speed(speed, r.memory())
    out = []
    for a in acts:
        r.write([(R.SAFE, R.SAFE_FRAMES)])
        r.act(r.no_shot[a])
        m = r.memory()
        now = {k: v[2:] for k, v in R.bullets(m).items()}
        if made is not None:
            made += [round(float(np.hypot(*v)), 2) for k, v in now.items() if old.get(k) != v]
        old = now
        out.append((sorted((v[0], v[1]) for v in R.bullets(m).values()), R.number(m, R.X), R.number(m, R.SCORE + 2)))
    return out


def apart(a, b):
    """The share of the bullets on the picture (4 pixels inside its edge) of either game that have none of the other within 2 pixels. Not quite 0 for equal games half a pixel apart: a bullet that touches
    the unhittable ship is gone, and half a pixel can decide that."""
    n = odd = 0
    for (p, _, _), (q, _, _) in zip(a, b):
        for these, those in ((p, q), (q, p)):
            for x, y in these:
                if 4 < x < R.WIDE - 4 and 4 < y < R.HIGH - 4:
                    n += 1
                    odd += min((max(abs(x - u), abs(y - v)) for u, v in those), default=999.0) > 2
    return round(odd / n, 4)


def main(where, run):
    with open(where, encoding="utf-8") as f:
        where = json.load(f)
    r, bad = R.Rig(where, run, "80M"), []

    def check(name, ok, got):
        print("%s %s: %s" % ("ok  " if ok else "FAIL", name, got), flush=True)
        bad.extend([] if ok else [name])

    kept = next(k for k in (P.to_moment(r, s, "boss", None) for s in range(5001, 5040)) if k)
    same = lambda a, b: np.array_equal(a["rows"], b["rows"])  # noqa: E731
    weak = P.branch(r, "boss", kept, 7, "weak", {})
    strong = P.branch(r, "boss", kept, 7, "strong", {})
    check("the same arm twice is the same game", same(weak, P.branch(r, "boss", kept, 7, "weak", {})) and same(strong, P.branch(r, "boss", kept, 7, "strong", {})), len(weak["rows"]))
    check("a savestate written back every decision changes nothing", same(weak, P.branch(r, "boss", kept, 7, "weak", {}, idle=True)), len(weak["rows"]))
    check("weak and strong differ", not same(weak, strong), (weak["life"], strong["life"]))
    twin = {k: P.branch(r, "boss", kept, 7, k, {}, safe=True) for k in ("weak", "strong")}
    acts = [int(a) for a in twin["weak"]["rows"][:, R.COLUMNS.index("action")]]
    for arm in ("weak, no fire", "strong, no fire"):
        b = P.branch(r, "boss", kept, 7, arm, {}, safe=True, most=300)
        h, s = b["health"][15:], b["rows"][15:, R.COLUMNS.index("score")]
        stay = (h[1:, :, 2] == h[:-1, :, 2]) & (h[1:, :, 2] >= 200) & (h[1:, :, 3] > 0)
        falls = int((stay & (h[1:, :, 3] < h[:-1, :, 3])).sum())
        bombs = int((np.diff(b["rows"][:, R.COLUMNS.index("bombs")]) < 0).sum())
        check("%s: nothing is hit from a second on" % arm, bombs > 0 or falls == 0 and s[-1] == s[0], {"falls": falls, "points": int(s[-1] - s[0]), "bombs dropped": bombs})
    # Bullets: a quiet lead first, so that no shot is in flight.
    r.back(dict(kept, action=r.no_shot[kept["action"]]), 1)
    r.write(P.level("boss", False))
    for a in acts[:60]:
        r.write([(R.SAFE, R.SAFE_FRAMES)])
        r.act(r.no_shot[a])
    quiet = r.keep(r.no_shot[acts[59]])
    t = {k: track(r, quiet, *k, acts[60:260]) for k in ((False, None), (True, None), (True, "slow"), (False, "fast"))}
    check("quiet: no points", len({x[2] for x in t[True, None]}) == 1, t[True, None][0][2])
    check("strong with slow bullets has weak's bullets", apart(t[True, "slow"], t[False, None]) <= 0.02, apart(t[True, "slow"], t[False, None]))
    check("weak with fast bullets has strong's", apart(t[False, "fast"], t[True, None]) <= 0.02, apart(t[False, "fast"], t[True, None]))
    check("unchanged, they differ", apart(t[True, None], t[False, None]) > 0.2, apart(t[True, None], t[False, None]))
    weak_speeds, two = [], []
    track(r, quiet, False, None, acts[60:260], weak_speeds)
    track(r, quiet, 2, "slow", acts[60:260], two)
    under = sum(v < min(weak_speeds) - 0.05 for v in two) / len(two)
    check("at level 2 at most 5% of the slowed bullets are slower than any of weak's", under <= 0.05, (round(under, 4), len(two)))
    # Damage.
    left = lambda b: b["health"][:, :, 3] * ((b["health"][:, :, 2] == 900) & (b["health"][:, :, 3] > 0))  # noqa: E731
    twins = {k: v["health"] for k, v in twin.items()}
    a = P.branch(r, "boss", kept, 7, "strong, weak's damage", twins, safe=True)
    b = P.branch(r, "boss", kept, 7, "weak, strong's damage", twins, safe=True)
    n = 150
    check("strong with weak's damage: the parts keep weak's health", abs(left(a)[n].sum() - left(twin["weak"])[n].sum()) <= 30, (int(left(a)[n].sum()), int(left(twin["weak"])[n].sum()), "strong's own", int(left(twin["strong"])[n].sum())))
    check("weak with strong's damage: the parts have strong's health", left(b)[n].sum() - left(twin["strong"])[n].sum() <= 30, (int(left(b)[n].sum()), int(left(twin["strong"])[n].sum())))
    form = lambda b: next((i for i, h in enumerate(b["health"]) if (h[:, 2] == 300).any() or (h[:, 2] == 250).any()), None)  # noqa: E731
    print("     decisions from the change to the second form:", {k: form(v) for k, v in {**twin, "strong, weak's damage": a, "weak, strong's damage": b}.items()})
    # A part left with 1 dies at the next hit.
    r.back(kept, 7)
    r.write(P.level("boss", True))
    m = r.memory()
    parts = [s for s in range(R.SLOTS) if R.enemies(m)[s, 2] == 900 and R.enemies(m)[s, 3] > 0]
    r.write([(R.TABLE + s * R.SIZE + R.LEFT, 1) for s in parts])
    gone = None
    for i, x in enumerate(acts[:120]):
        r.write([(R.SAFE, R.SAFE_FRAMES)])
        r.act(x)
        now = R.enemies(r.memory())
        if any(now[s, 2] != 900 or now[s, 3] <= 0 for s in parts):
            gone = i
            break
    check("a part left with 1 dies at a hit", gone is not None, gone)
    # Before the boss.
    kept = P.to_moment(r, 5020, "start", None)
    quiet = dict(kept, action=r.no_shot[kept["action"]])

    def speeds(strong, times=None, fires=False, n=400):
        r.back(quiet, 1)
        r.write(P.level("start", strong))
        r.tough = R.Tough(times) if times else None
        made, old, most = [], {}, []
        for a in acts[:n]:
            r.write([(R.SAFE, R.SAFE_FRAMES)])
            r.act(a if fires else r.no_shot[a])
            m = r.memory()
            now = {k: v[2:] for k, v in R.bullets(m).items()}
            made += [round(float(np.hypot(*v)), 2) for k, v in now.items() if old.get(k) != v]
            old = now
            t = R.enemies(m)
            most.append(sorted(t[(t[:, 3] > 0) & (t[:, 3] <= t[:, 2]), 2].tolist()))
        return made, most

    (slow, plain), (same_, _), (_, tough) = speeds(False), speeds(True), speeds(False, 3.0)
    check("before the boss level 2 makes no bullet faster", set(slow) == set(same_), (sorted(set(slow)), sorted(set(same_))))
    check("tougher enemies have three times the health", plain[-1] and [3 * x for x in plain[-1]] == tough[-1], (plain[-1], tough[-1]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(*sys.argv[1:3])

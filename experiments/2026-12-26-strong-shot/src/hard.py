"""The look inside the harder fight (plan.md, "The look test"). In the color agents' environment:

    python -B -X utf8 hard.py <where.json> <out folder> <agent> look <share> <shares>     the test
    python -B -X utf8 hard.py <where.json> <out folder> <agent> level0 <share> <shares>   new games that reach the boss at level 0
    python -B -X utf8 hard.py <where.json> - <agent> check 0 1                            the checks, on seeds that aren't scored

Writes one .npz a game with the keys of play.py; an arm's name starts with its moment."""

import json
import os
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import play as P  # noqa: E402
import rig as R  # noqa: E402

DRAWS, GAMES = 3, 40
MOMENTS = ("one part left", "second form")
ARMS = {"weak look": (False, "slow"), "strong look": (True, "slow"), "weak look, fast bullets": (False, "fast")}
BIG = 200
"""A boss part starts with at least so much health; what else flies there has 10 and dies from any hit."""
MOST = 560
NEW = range(1100, 1300)
LEVEL0 = ("weak", "strong", "strong, slow bullets, weak's damage")


class Hold:
    """Gives every boss part its full health back after every 2 frames, so that no shot moves the fight on. It takes the place of `Rig.tough`."""

    def changes(self, m):
        t = R.enemies(m)
        return [(R.TABLE + s * R.SIZE + R.LEFT, int(t[s, 2])) for s in range(R.SLOTS) if t[s, 2] >= BIG and 0 < t[s, 3] < t[s, 2]]


def parts(m):
    t = R.enemies(m)
    return t[(t[:, 2] >= BIG) & (t[:, 3] > 0) & (t[:, 3] <= t[:, 2])]


def moments(r, kept, seed):
    """{moment: what `Rig.keep` keeps}: an unhittable strong ship with slow bullets fights on until only one of the first form's parts is left, and until the second form's parts are there."""
    r.back(kept, seed)
    r.write(P.level("boss", True))
    r.speed = R.Speed("slow", r.memory())
    out = {}
    for _ in range(MOST):
        a = r.choose()
        r.write([(R.SAFE, R.SAFE_FRAMES)])
        r.act(a)
        m = r.memory()
        most = parts(m)[:, 2]
        if MOMENTS[0] not in out and (most == 900).sum() == 1:
            out[MOMENTS[0]] = r.keep(a)
        if (most == 300).sum() >= 3:
            out[MOMENTS[1]] = r.keep(a)
            break
    return out


def play(r, kept, seed, arm, *, actions=None, most=None, safe=False):
    """One arm from a moment. Both looks can't be hit for the first second (`R.SAFE_FRAMES`), and the boss's parts keep their health."""
    strong, speed = ARMS[arm]
    r.back(kept, seed)
    r.write(P.level("boss", strong) + [(R.SAFE, R.SAFE_FRAMES)])
    r.speed, r.tough = R.Speed(speed, r.memory()), Hold()
    return P.on(r, "boss", r.memory()[R.LIVES], None, True, safe, actions, most or P.LONGEST["boss"])


def stored(where, run, seed):
    return np.load(os.path.join(where["color"]["traces"], run, "as-played", "%d.npz" % seed))["steps"]


def save(path, kept, got):
    with open(path + ".part", "wb") as f:
        np.savez_compressed(f, columns=np.array(P.NAMES), level=kept["level"], steps=kept["steps"], **got)
    os.replace(path + ".part", path)


def look(r, where, folder, run, share, shares):
    for seed in P.games_of(where, run, "80M", "boss", GAMES)[share::shares]:
        path = os.path.join(folder, "%d.npz" % seed)
        if os.path.exists(path):
            continue
        kept, got = P.to_moment(r, seed, "boss", stored(where, run, seed)), {}
        for d in range(DRAWS):
            s = 200_000 + 100 * seed + d
            at = moments(r, kept, s)
            for when in MOMENTS:
                for arm in ARMS:
                    name = "%d|%s: %s" % (d, when, arm)
                    b = play(r, at[when], s, arm) if when in at else None
                    got[name + "|end"] = np.array([b["life"], b["lost"], b["changed"]] if b else [np.nan] * 3, float)
                    if b:
                        got[name + "|rows"] = b["rows"]
        save(path, kept, got)
        print(run, "look", seed, " ".join("%s %s" % (k[2:-4], got[k][0]) for k in got if k.startswith("0|") and k.endswith("end")), flush=True)


def level0(r, folder, run, share, shares):
    for seed in list(NEW)[share::shares]:
        path = os.path.join(folder, "%d.npz" % seed)
        if os.path.exists(path) or os.path.exists(path + ".none"):
            continue
        kept, got = P.to_moment(r, seed, "boss", None), {}
        if kept is None or kept["level"] != 0:
            open(path + ".none", "w").close()
            continue
        for d in range(DRAWS):
            s = 100_000 + 100 * seed + d
            twins = {"weak": P.branch(r, "boss", kept, s, "weak", {}, safe=True)["health"]}
            for arm in LEVEL0:
                b = P.branch(r, "boss", kept, s, arm, twins)
                got["%d|%s|rows" % (d, arm)], got["%d|%s|end" % (d, arm)] = b["rows"], np.array([b["life"], b["lost"], b["changed"]])
        save(path, kept, got)
        print(run, "level0", seed, flush=True)


def check(r):
    from rigcheck import apart

    bad = []

    def say(name, ok, got):
        print("%s look test: %s: %s" % ("ok  " if ok else "FAIL", name, got), flush=True)
        bad.extend([] if ok else [name])

    kept = next(k for k in (P.to_moment(r, s, "boss", None) for s in range(5001, 5040)) if k)
    at = moments(r, kept, 7)
    say("the strong ship reaches both moments", set(at) == set(MOMENTS), sorted(at))
    for when in MOMENTS:
        k = at[when]
        r.back(k, 1)
        n = len(parts(r.memory()))
        a, b = (play(r, k, 7, x) for x in ("weak look", "strong look"))
        say("%s: the same arm twice is the same game" % when, np.array_equal(a["rows"], play(r, k, 7, "weak look")["rows"]) and np.array_equal(b["rows"], play(r, k, 7, "strong look")["rows"]), (a["life"], b["life"]))
        a, b = (play(r, k, 7, x, safe=True, most=200) for x in ("weak look", "strong look"))
        big = [[int(((h[:, 2] >= BIG) & (h[:, 3] > 0) & (h[:, 3] <= h[:, 2])).sum()) for h in x["health"]] for x in (a, b)]
        say("%s: no part dies in 200 decisions under either shot" % when, min(map(min, big)) >= n, (n, [min(x) for x in big]))
        full = [all((h[(h[:, 2] >= BIG) & (h[:, 3] > 0), 3] == h[(h[:, 2] >= BIG) & (h[:, 3] > 0), 2]).all() for h in x["health"]) for x in (a, b)]
        say("%s: the parts have their full health after every decision" % when, all(full), full)
        acts, paths = [int(x) for x in a["rows"][:, R.COLUMNS.index("action")]], {}
        for arm in ARMS:
            r.back(dict(k, action=r.no_shot[k["action"]]), 7)
            r.write(P.level("boss", ARMS[arm][0]))
            r.speed, r.tough, paths[arm] = R.Speed(ARMS[arm][1], r.memory()), Hold(), []
            for x in acts:
                r.write([(R.SAFE, R.SAFE_FRAMES)])
                r.act(r.no_shot[x])
                paths[arm].append((sorted((v[0], v[1]) for v in R.bullets(r.memory()).values()), 0, 0))
        got = {arm: apart(paths[arm], paths["weak look"]) for arm in list(ARMS)[1:]}
        if when == MOMENTS[0]:
            say("%s: on one path the two looks meet the same bullets, and fast ones differ" % when, got["strong look"] <= 0.02 and got["weak look, fast bullets"] > 0.2, got)
        else:  # here the game also fires more bullets at levels 2 and 3, which `Speed` doesn't undo: plan.md, "The look test"
            print("     %s: share of bullets without a partner: %s" % (when, got))
        print("     on screen, bullets and enemies: weak look %s, strong look %s" % tuple(x["rows"][:, len(R.COLUMNS) : len(R.COLUMNS) + 2].mean(0).round(1).tolist() for x in (a, b)))
    return bad


def main(where, out, run, what, share, shares):
    with open(where, encoding="utf-8") as f:
        where = json.load(f)
    os.nice(10)
    r = R.Rig(where, run, "80M")
    if what == "check":
        sys.exit(1 if check(r) else 0)
    folder = os.path.join(out, "%s-80M-%s" % (run, what))
    os.makedirs(folder, exist_ok=True)
    look(r, where, folder, run, share, shares) if what == "look" else level0(r, folder, run, share, shares)


if __name__ == "__main__":
    main(*sys.argv[1:5], int(sys.argv[5]), int(sys.argv[6]))

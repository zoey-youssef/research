"""Do the agents go for the gems? (plan.md, "What else is looked at".) From the code that counted at 40M frames, reviewed there.

    gems.py replay <games folder> <data folder> <roms folder> <recordings> <set>...    plays the stored games again from their decisions and keeps the console's memory every 2 frames (outside the repo: it is
                                                                                       the game's data; about 1 MB a game). A game whose score or place differs from what is stored stops it.
    gems.py count <recordings> <out.json> <set>...                                     adds each set's shares to the file: {"own", "still", "games", "gems", "difference": [mean, low, high]}
    gems.py path <recordings> <set>...                                                 prints how an item swings on its way down (`PATH`)

"own": the share of the gems that the ship's path meets, within `BOX` pixels. "still": the share of the same gems that a ship would meet that stays where it was when the gem appeared. A gem that is picked up
goes on, for both, along the path that others take. Gems cut off by a lost ship or the game's end don't count. The range is for luck in the games: whole games are drawn again."""

import glob
import io
import json
import os
import subprocess
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.normpath(os.path.join(HERE, "..", "..", "lib"))]
sys.dont_write_bytecode = True

IX = np.r_[0x360:0x390, 0x90, 0xB6, 0x1310, 0x1400, 0x1100:0x1130, 0x1160:0x1190, 0x11F0:0x1220, 0x1250:0x1280, 0x1190:0x11C0, 0x1220:0x1250]
"""What a recording keeps: counters, area, fight, shield, state; and of the 48 objects kind, y, x, what it is, and the high bytes of y and x."""
GEM, ITEMS = 0x19, (0x08, 0x19, 0x1A, 0x1B, 0x1C)
BOX, NEAR, LAST_Y, LONG, DRAWS = (14, 17), 28, 304, 100, 4000
PATH = os.path.join(HERE, "analysis", "gem_path.json")


class Play:
    """One recorded game: where the ship is, when it flies, and every gem from its first to its last look (a look is 2 frames)."""

    def __init__(self, r):
        at = lambda a: r[:, a - 0x360].astype(int)  # noqa: E731
        kind, y, x, what, yh, xh = (r[:, 52 + 48 * k : 100 + 48 * k].astype(int) for k in range(6))
        y, x = (low + 256 * np.where(high > 127, high - 256, high) for low, high in ((y, yh), (x, xh)))
        self.n, self.x, self.y = len(r), x[:, 0], y[:, 0]
        self.fly = (r[:, 51] == 3) & (at(0x375) == 0) & (r[:, 48] > 0)
        counters, shield = [at(a) for a in (0x384, 0x37E, 0x37F, 0x380, 0x381, 0x389)], r[:, 50].astype(int)
        ok, self.gems = (what == 0x2B) & np.isin(kind, ITEMS) & self.fly[:, None] & (y > 0) & (y <= LAST_Y), []
        self.long = []
        for k in range(1, 48):
            t = np.flatnonzero(ok[:, k])
            if not len(t):
                continue
            jump = np.maximum(abs(np.diff(x[t, k])), abs(np.diff(y[t, k]))) > 40
            for u in np.split(t, np.flatnonzero((np.diff(t) > 1) | (kind[t[1:], k] != kind[t[:-1], k]) | jump) + 1):
                if len(u) >= LONG:
                    self.long.append(x[u[:LONG], k] - x[u[0], k])
                if kind[u[0], k] == GEM:
                    a, b = int(u[0]), int(u[-1])
                    end, before = min(b + 3, self.n - 1), max(b - 1, 0)
                    near = any(abs(x[b, k] - self.x[s]) <= NEAR and abs(y[b, k] - self.y[s]) <= NEAR for s in (b, min(b + 1, self.n - 1)))
                    got = any(v[end] != v[before] for v in counters) or shield[end] > shield[before]
                    how = "cut" if end >= self.n - 1 or not self.fly[b + 1 : end + 1].all() else "taken" if near and got else "left"
                    self.gems.append((a, how, x[u, k], y[u, k]))


def load(folder):
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.npy*"))):
        if p.endswith(".part"):
            continue
        raw = subprocess.run(["zstd", "-dcq", p], capture_output=True, check=True).stdout if p.endswith(".zst") else open(p, "rb").read()
        out[os.path.basename(p).split(".")[0]] = Play(np.load(io.BytesIO(raw)))
    return out


def path(plays):
    """How an item swings: its x against its start by age, the median of those seen for `LONG` looks, turned to one side."""
    long = [s for p in plays for s in p.long]
    return np.median(np.stack([s * np.sign(s[20] or 1) for s in long]), 0)


def way(how, x, y, swing):
    """A gem's places down to `LAST_Y`, 2 pixels a look; what a pickup cut off is filled in."""
    n, more = len(x), (LAST_Y - y[-1]) // 2
    if how != "taken" or more <= 0 or n >= LONG:
        return x, y
    side, t = np.sign(x[min(20, n - 1)] - x[0]) or 1, np.arange(n, n + more)
    t = t[t < len(swing)]
    return np.r_[x, x[-1] + side * (swing[t] - swing[n - 1])], np.r_[y, y[-1] + 2 * np.arange(1, len(t) + 1)]


def met(p, swing):
    """[[met on the ship's own path, met by staying put], ...] of a game's gems."""
    out = []
    for a, how, x, y in p.gems:
        if how == "cut":
            continue
        x, y = way(how, x, y, swing)
        on = lambda sx, sy, x=x, y=y: (abs(x[: len(sx)] - sx) <= BOX[0]) & (abs(y[: len(sx)] - sy) <= BOX[1])  # noqa: E731
        n = len(x)
        own = on(p.x[a : a + n], p.y[a : a + n]) & np.cumprod(p.fly[a : a + n]).astype(bool)
        out.append([own.any(), on(np.full(n, p.x[a]), np.full(n, p.y[a])).any()])
    return np.array(out, float).reshape(-1, 2)


def shares(games, seed=0):
    """``games``: `met` of each."""
    sums, n = np.array([g.sum(0) for g in games]), np.array([len(g) for g in games])
    own, still = sums.sum(0) / n.sum()
    drawn = np.random.default_rng(seed).integers(0, len(n), (DRAWS, len(n)))
    diff = (sums[drawn, 0].sum(1) - sums[drawn, 1].sum(1)) / n[drawn].sum(1)
    return {"own": round(float(own), 4), "still": round(float(still), 4), "games": len(n), "gems": int(n.sum()), "difference": [round(float(v), 4) for v in (own - still, *np.percentile(diff, [2.5, 97.5]))]}


def replay(games, data, roms, out, names):
    from boss import env, settings

    spec = env.Spec.of("gunhed", dict(settings.PROTOCOL, max_episode_frames=settings.TEST_FRAMES), data, roms)
    e, shot = env.base(spec), env.shot_alone(spec)
    look = lambda: np.frombuffer(e.unwrapped.memory(2), np.uint8)[IX].copy()  # noqa: E731
    for name in names:
        os.makedirs(os.path.join(out, name), exist_ok=True)
        for p in sorted(glob.glob(os.path.join(games, name, "*.npz"))):
            seed, to = os.path.basename(p)[:-4], os.path.join(out, name, os.path.basename(p)[:-4] + ".npy")
            if os.path.exists(to) or os.path.exists(to + ".zst"):
                continue
            with np.load(p) as z:
                steps, decisions = z["steps"], z["decisions"]
            _, info = e.reset(seed=int(seed))
            began, rows, done, k, a = info["episode_frame"], [look()], False, 0, shot
            while not done:
                a = int(decisions[k // 2])
                _, _, over, cut, info = e.step(a)
                k, done = k + 1, over or cut
                rows.append(look())
                while done and not cut and (info["episode_frame"] - began) % 4:
                    _, _, _, cut, info = e.step(a)
                    rows.append(look())
            r = np.stack(rows)
            seen = r[2::2]
            score = np.array([int(bytes(s).hex()) for s in seen[:, 10:14]])
            if len(seen) != len(steps) or (score != steps[:, 3]).any() or (seen[:, 0x1F] != steps[:, 5]).any():
                raise SystemExit("%s %s doesn't end as stored" % (name, seed))
            with open(to + ".part", "wb") as f:
                f.write(subprocess.run(["zstd", "-cq"], input=npy(r), capture_output=True, check=True).stdout)
            os.replace(to + ".part", to + ".zst")
        print(name, "as stored", flush=True)


def npy(r):
    f = io.BytesIO()
    np.save(f, r)
    return f.getvalue()


def main(what, *a):
    if what == "replay":
        return replay(*a[:4], a[4:])
    if what == "path":
        print(json.dumps([round(float(v), 1) for v in path([p for s in a[1:] for p in load(os.path.join(a[0], s)).values()])]))
        return
    with open(PATH, encoding="utf-8") as f:
        swing = np.array(json.load(f))
    swing, found = np.r_[swing, swing[40:], swing[40:]], {}
    if os.path.exists(a[1]):
        with open(a[1], encoding="utf-8") as f:
            found = json.load(f)
    for name in a[2:]:
        found[name] = shares([met(p, swing) for p in load(os.path.join(a[0], name)).values()])
        print(name, found[name], flush=True)
    with open(a[1] + ".part", "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1, sort_keys=True)
    os.replace(a[1] + ".part", a[1])


if __name__ == "__main__":
    main(*sys.argv[1:])

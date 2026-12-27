"""From stored games to moments: which games go where, which moments are drawn, and their pictures, played again from the seed and the buttons. A game that doesn't meet its trace row by row stops the run."""

import collections
import concurrent.futures
import importlib.util
import itertools
import json
import multiprocessing
import os
import time

import labels
import numpy as np
import store
import toy
from settings import HUMAN, MOST, NUMBERS, PICTURES, PROTOCOL, SPLIT, STRATA, TRAINING, UNSEEN

X, Y, LIVES = 0x2D8, 0x2DC, 0x328
"""Where Gunbird's memory keeps the ship's place and the lives (2026-12-26-strong-shot, src/rig.py)."""


_env = {}


def split():
    """{part: game numbers}: the same for every agent, so no number is in two parts."""
    order, out, at = np.random.default_rng(20261227).permutation(NUMBERS), {}, 0
    for part, n in SPLIT.items():
        out[part] = [int(x) for x in order[at : at + n]]
        at += n
    return out


def parts():
    """{part of the data: (sets, which game numbers)}."""
    s = split()
    return {"train": (TRAINING, s["train"]), "val": (TRAINING, s["val"]), "unseen": (UNSEEN, s["test"]), "seen": (TRAINING, s["test"])}


class Places:
    """The folders of a file given with --places: ``traces``, ``data``, ``roms``, ``recordings`` (a JSON list), ``recorded_with``."""

    def __init__(self, path):
        with open(path) as f:
            self.p = {k: os.path.expanduser(v) for k, v in json.load(f).items()}
        missing = [k for k in ("traces", "data", "roms", "recordings", "recorded_with") if not os.path.exists(self.p.get(k, ""))]
        if missing:
            raise SystemExit("--places %s: no such folder or file for %s" % (path, ", ".join(missing)))
        if importlib.util.find_spec("gtharness") is None:
            raise SystemExit("--places needs the harness: set HARNESS_PYTHON (run.sh)")
        with open(self.p["recordings"]) as f:
            self.folders = {x["id"]: x["folder"] for x in json.load(f)}

    def names(self, set_, numbers):
        if set_ == HUMAN:
            return sorted(self.folders)
        return [str(n) for n in numbers]

    def trace(self, set_, name):
        with np.load("%s/%s/%s.npz" % (self.p["traces"], set_, name)) as z:
            return labels.Game({k: z[k] for k in ("ram", "bullets", "columns")})

    def pictures(self, set_, name, g):
        """Yields every row's picture [H, W, 3], checked against the trace's row."""
        rows = self.human(name, g) if set_ == HUMAN else self.played(int(name), g)
        for i, (picture, m) in enumerate(rows):
            word = lambda a: int.from_bytes(m[a : a + 2], "little", signed=True)  # noqa: E731
            if (word(X), 320 - word(Y), m[LIVES]) != (g.x[i], g.y[i], g.lives[i]):
                raise Differs("%s %s differs from its trace at row %d of %d" % (set_, name, i, g.n))
            yield picture

    def played(self, seed, g):
        from gtharness.rewards import no_reward
        from gthrl import envs

        if "e" not in _env:  # one a worker
            _env["e"] = envs.retro_env("gunbird", self.p["data"], self.p["roms"], reward=no_reward, fire_on_reset=False, **PROTOCOL)
        e, action = _env["e"], g.get("action")
        for i in range(g.n):
            o = e.reset(seed=seed)[0] if i == 0 else e.step(int(action[i]))[0]
            yield np.array(o), bytes(e.unwrapped._core.memory(2))

    def human(self, name, g):
        from gthrl import envs
        from gtharness import _native

        d = self.p["recorded_with"]
        r = _native.Replayer(self.folders[name], d + "/cores/fbneo_libretro.dylib", self.p["roms"] + "/gunbird.zip", d + "/system", *PROTOCOL["obs_size"], None, envs.game_config("gunbird").orientation, "area")
        try:
            for _ in range(g.n):  # a step of a recording is one frame, a trace's row two
                r.step()
                got = r.step()
                yield np.array(got[2]), bytes(r.memory(2))
        finally:
            r.close()


class Toys:
    """Made-up games in the traces' own format, drawn from their rows: the smoke's, and the checks'."""

    def __init__(self, scale):
        self.scale = scale

    def names(self, set_, numbers):
        return [str(n) for n in (numbers if set_ != HUMAN else range(2000, 2003))]

    def trace(self, set_, name):
        return labels.Game(toy.trace([len(set_), sum(map(ord, set_)), int(name)]))

    def pictures(self, set_, name, g):
        for i in range(g.n):
            yield toy.picture(g, i)


def draw(strata, wanted, rng):
    """(which moments, their weights): at random within each stratum, weighted by its true size over the number drawn."""
    which, weight = [], []
    for s, want in enumerate(wanted):
        all_ = np.flatnonzero(strata == s)
        k = min(want, len(all_))
        if k:
            which.append(rng.choice(all_, k, replace=False))
            weight.append(np.full(k, len(all_) / k))
    if not which:
        raise SystemExit("no moment to draw from")
    return np.concatenate(which), np.concatenate(weight)


KEPT = ("row", "hit", "course", "bomb", "stratum", "lives", "by_bullets", "by_place", "by_lives")


def tables(found):
    """The simple lookups that see no picture: each moment's score is the share of hits, over every moment of the training games, of the moments like it. ``by_bullets``: a bullet on course or not, and how
    many are near; ``by_place``: where in the stage; ``by_lives``: the first with the ships left."""
    like = {"by_bullets": lambda f: f["course"] * 4 + f["near"], "by_place": lambda f: f["place"], "by_lives": lambda f: (f["course"] * 4 + f["near"]) * 10 + f["lives"]}
    train = found["train"]
    for name, key in like.items():
        keys, at = np.unique(key(train), return_inverse=True)
        share, whole = np.bincount(at, train["hit"]) / np.bincount(at), train["hit"].mean()
        for f in found.values():
            k = np.minimum(np.searchsorted(keys, key(f)), len(keys) - 1)
            f[name] = np.where(keys[k] == key(f), share[k], whole)


def clips(job):
    """One game played again: per wanted moment (its 4 pictures, the ship's x and y, the reference model's input). In a worker."""
    games, s, name, xs = job
    g, last, want = games.trace(s, name), [], {}
    for k, x in enumerate(xs):
        want.setdefault(int(x[3]), []).append(k)
    out = [None] * len(xs)
    for i, picture in enumerate(games.pictures(s, name, g)):
        last = (last + [picture])[-PICTURES:]
        for k in want.get(i, ()):
            out[k] = (np.stack(last), g.x[i], g.y[i], labels.exact(g, i))
        if i == max(want):
            break
    return out


def played(jobs, workers):
    """Yields `clips` of each job, in order. The agents' games and the recordings need two builds of the emulator core, and a process can load only one: each has its own workers."""
    ctx, ahead = multiprocessing.get_context("spawn"), 2 * workers
    pools = {h: concurrent.futures.ProcessPoolExecutor(n, ctx) for h, n in ((False, workers), (True, 1)) if any((j[1] == HUMAN) == h for j in jobs)}
    waiting, todo = collections.deque(), iter(jobs)
    try:
        while True:
            for j in itertools.islice(todo, ahead - len(waiting)):
                waiting.append(pools[j[1] == HUMAN].submit(clips, j))
            if not waiting:
                return
            yield waiting.popleft().result()
    finally:
        for p in pools.values():
            p.shutdown(cancel_futures=True)


class Differs(RuntimeError):
    """A game that doesn't meet its trace."""


def build(games, scale, folder, guard, log):
    """Writes ``moments.npz`` and ``pictures.zst`` in ``folder``, unless they are there. Returns the table."""
    done = os.path.join(folder, "moments.npz")
    if os.path.exists(done):
        return dict(np.load(done))
    t0, found, everything = time.time(), {}, {**parts(), HUMAN: ((HUMAN,), None)}
    for part, (sets, numbers) in everything.items():
        cols = []
        for s in sets:
            names = games.names(s, numbers)
            few = scale.toy_games if isinstance(games, Toys) else scale.real_games
            for name in names[:: max(1, len(names) // few)] if few else names:  # a smoke's few games lie all over the part, for the learning curve
                g = games.trace(s, name)
                x = labels.moments(g)
                if g.lives[g.open].max(initial=0) > 3 or g.get("bombs")[g.open].max(initial=0) > MOST:
                    raise SystemExit("%s %s has more ships or bombs than settings.HIDDEN covers" % (s, name))
                n = len(x["row"])
                cols.append({**x, "set": np.full(n, s), "game": np.full(n, name)})
        guard.check()
        found[part] = f = {k: np.concatenate([c[k] for c in cols]) for k in cols[0]}
        f["stratum"] = np.where(f["hit"], 0, np.where(f["course"], 1, 2))
    tables(found)
    by_game = {}
    for p, (part, f) in enumerate(found.items()):
        rng, sets, n = np.random.default_rng([20261227, p]), everything[part][0], 0
        for s in sets:
            mine = np.flatnonzero(f["set"] == s)
            which, weight = draw(f["stratum"][mine], [k // len(sets) for k in scale.draws[part]], rng)
            for k, w in zip(mine[which], weight):
                by_game.setdefault((s, str(f["game"][k])), []).append((part, s, str(f["game"][k]), *(f[c][k] for c in KEPT), w))
            n += len(which)
        log("%s: %d moments in %s, drawn %d" % (part, len(f["row"]), "/".join("%d %s" % ((f["stratum"] == i).sum(), x) for i, x in enumerate(STRATA)), n))
        log("  share with a hit by ships left: %s" % ", ".join("%d: %.4f" % (v, f["hit"][f["lives"] == v].mean()) for v in np.unique(f["lives"])))
    log("labels: %.0f s" % (time.time() - t0))
    log("%.2f GB of pictures to come, and room for them" % store.room(folder, sum(len(x) for x in by_game.values())))
    w, table, t0 = store.Writer(os.path.join(folder, "pictures.zst")), [], time.time()
    jobs = [(games, s, name, xs) for (s, name), xs in sorted(by_game.items())]
    for n, (job, got) in enumerate(zip(jobs, played(jobs, scale.workers))):
        for x, (pictures, *more) in zip(job[3], got):
            k = w.add(pictures)
            assert k == len(table)
            table.append((*x, *more))
        guard.check()
        if n % 100 == 0:
            log("played %d of %d games, %.2f GB, %.0f s" % (n + 1, len(jobs), w.ends[-1] / 1e9, time.time() - t0))
    ends = w.close()
    cols = list(zip(*table))
    names = ("part", "set", "game", *KEPT, "weight", "x", "y", "exact")
    out = {k: np.array(v) for k, v in zip(names, cols)}
    out["ends"] = ends
    np.savez(done + ".tmp.npz", **out)
    os.replace(done + ".tmp.npz", done)
    log("%d moments of %d games, %.2f GB, %.0f s" % (len(table), len(by_game), ends[-1] / 1e9, time.time() - t0))
    return out

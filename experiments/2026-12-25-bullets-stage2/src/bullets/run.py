"""The whole measurement: the games, the frames that are asked about, and every network's read-outs. What is done is on disk, so a second call goes on."""

from __future__ import annotations

import concurrent.futures
import glob
import json
import multiprocessing
import os
import time

import numpy as np

from . import game as G
from . import play, readout

RUNS = {"C-seed1": "C-seed1-long", "GLR-seed3": "GLR-seed3-long"}
PLAYERS = [(run, mark) for run in RUNS for mark in ("38M", "40M", "58M", "60M")]
EACH = 10
AGENTS = [(run, mark) for run in RUNS for mark in ("start", "20M", "40M", "60M", "80M")]
UNTRAINED = (0, 1, 2)
OWN, PAIRS = 2400, 800
"""At most so many of the games' own frames, and so many painted pairs, per stage."""
WORKERS = 2
STORED = {"C-seed1": 0.9011736751152074, "GLR-seed3": 0.9105942780337941}
"""The long run's own scores of the starting agents' 256 units on its stored frames, all of stage 1 (its probes/start-<agent>.json)."""
SAME = 0.005
SHUFFLES = 5
"""The score of shuffled labels is the mean over so many orders: one order alone strays by some hundredths."""


def snapshot(args, run, mark):
    """The file of a snapshot, or None while it isn't there."""
    if mark == "start":
        return os.path.join(args.start_agents, "start-%s.pt" % run)
    got = glob.glob(os.path.join(args.snapshots, RUNS[run], "snapshots", mark + "-*.pt"))
    if len(got) > 1:
        raise ValueError("two snapshots at %s of %s" % (mark, run))
    return got[0] if got else None


def in_parallel(jobs, log):
    """Runs `play.work` over the jobs in `WORKERS` processes."""
    todo = [j for j in jobs if not os.path.exists(j["out"])]
    t0 = time.time()
    with concurrent.futures.ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn")) as pool:
        for k, (number, took) in enumerate(pool.map(play.work, todo)):
            if k % 10 == 9 or k == len(todo) - 1:
                log("games: %d of %d, the last took %.0f s (%.0f s in all)" % (k + 1, len(todo), took, time.time() - t0))


def games(args, work, log):
    """{number: `play.frames`' arrays} of the 80 games."""
    points = G.starts(args.starts)
    base = {"data": args.data_dir, "roms": args.rom_dir, "starts": args.starts}
    cuts = [{**base, "number": 900 + i, "seed": 900 + i, "snapshot": snapshot(args, run, mark), "point": points[2 * i], "steps": 1200, "out": os.path.join(work, "cuttings", "%d.npz" % i)} for i, (run, mark) in enumerate(PLAYERS[1::2])]
    in_parallel(cuts, log)
    whole = os.path.join(work, "cuttings", "all.npz")
    if not os.path.exists(whole):
        paths, images = [], {}
        for c in cuts:
            with np.load(c["out"]) as z:
                paths.append(z["paths"][readout.even(np.arange(len(z["paths"])), 200)])
                for k, p, m in zip(z["codes"], z["pixels"], z["masks"]):
                    if int(k) not in images or m.sum() > images[int(k)][1].sum():
                        images[int(k)] = (p, m)
        paths = np.concatenate(paths)
        paths = paths[np.isin(paths[:, :, 2], sorted(images)).all(1)]
        keys = sorted(images)
        play.write(whole, {"paths": paths, "codes": np.array(keys), "pixels": np.array([images[k][0] for k in keys]), "masks": np.array([images[k][1] for k in keys])})
        log("%d paths and %d pictures of bullets cut out" % (len(paths), len(keys)))
    jobs = []
    for n in range(EACH * len(PLAYERS)):
        run, mark = PLAYERS[n // EACH]
        jobs.append({**base, "number": n, "seed": 6_000_000 + n, "snapshot": snapshot(args, run, mark), "point": None if n % 2 else points[n // 2 % len(points)], "cuttings": whole, "out": os.path.join(work, "games", "%02d.npz" % n)})
    in_parallel(jobs, log)
    out = {}
    for j in jobs:
        with np.load(j["out"]) as z:
            out[j["number"]] = {k: z[k] for k in z.files}
    return out


def gather(found):
    """(stacks, `readout.Look`, about [n, `play.COLUMNS`]) over the frames that are asked about: each stage's own ones, spread evenly over its games, then the painted ones."""
    stacks, about, number, stage, y, painted = [], [], [], [], [], []

    def add(s, a, g, st, label, p):
        stacks.append(s), about.append(a), number.append(g), stage.append(st), y.append(label), painted.append(p)

    for st in (0, 1):
        there = {g: np.flatnonzero(z["about"][:, 0] == st) for g, z in sorted(found.items())}
        most = OWN
        # As many of every game as go in: short games give all they have.
        lengths = np.array(sorted(map(len, there.values())))
        cap = next(c for c in range(max(lengths), -1, -1) if np.minimum(lengths, c).sum() <= most)
        for g, i in there.items():
            for j in readout.even(i, cap):
                a = found[g]["about"][j]
                add(found[g]["stacks"][j], a, g, st, float(a[5] < G.NEAR), False)
    for st in (0, 1):
        pairs = [(g, j) for g, z in sorted(found.items()) for j in range(len(z["near"])) if z["pair_about"][j][0] == st]
        for g, j in readout.even(np.array(pairs), PAIRS):
            for k, label in (("near", 1.0), ("far", 0.0)):
                add(found[g][k][j], found[g]["pair_about"][j], g, st, label, True)
    stacks, about, number, stage, y, painted = (np.array(v) for v in (stacks, about, number, stage, y, painted))
    match = np.ones(len(y))
    x = np.stack([about[:, 3], about[:, 4], np.minimum(about[:, 6], 30), np.minimum(about[:, 5], 200)], 1)
    for rows, columns in ((~painted & (y == 1), 4), (~painted & (y == 0), 4), (painted, 3)):
        match[rows] = readout.alike(x[rows, :columns], stage[rows] == 0)
    balance, x = np.ones(len(y)), np.stack([about[:, 3], about[:, 4], np.minimum(about[:, 6], 30), about[:, 1]], 1)
    for st in (0, 1):
        rows = np.flatnonzero(~painted & (stage == st))
        balance[rows] = readout.alike(x[rows], y[rows] == 1)
    return stacks, readout.Look(number, stage, y, painted, match, balance), about


SITUATIONS = {"number of bullets": (6,), "ship's place": (3, 4), "both, and the boss": (1, 3, 4, 6)}
"""What is known of a frame without looking near the ship, by `play.COLUMNS`."""


def situation(look, about, columns):
    """The numbers of a frame's situation with their squares and products [n, k] float32."""
    z = np.stack([np.minimum(about[:, c], 30) if c == 6 else about[:, c] for c in columns], 1)
    own = ~look.painted
    z = (z - z[own].mean(0)) / np.maximum(z[own].std(0), 1e-9)
    return np.concatenate([z, *(z[:, i:] * z[:, i : i + 1] for i in range(z.shape[1]))], 1).astype(np.float32)


def network(args, name):
    """The network of a name "untrained-<seed>" or "<run> <mark>"; None while its snapshot isn't there."""
    if name.startswith("untrained"):
        return G.policy_of(int(name.split("-")[1]), G.mask())
    path = snapshot(args, *name.rsplit(" ", 1))
    return path and G.policy_of(path, G.mask())


def asked(policy, stacks, look, path, log, name, shuffled=False, layers=readout.LAYERS[1:]):
    """{layer: {(kind, way, weights): [1 + draws]}}, kept in ``path``."""
    if not os.path.exists(path):
        t0, out = time.time(), {}
        for layer in layers:
            K = readout.products(readout.layer(policy, stacks, layer))
            if shuffled:
                many = [look.ask(K, np.random.default_rng(s)) for s in range(SHUFFLES)]
                got, used = {k: np.mean([m[0][k] for m in many], 0) for k in many[0][0]}, many[0][1]
            else:
                got, used = look.ask(K)
            out.update({"|".join((layer, *k[:2], str(k[2]))): v for k, v in got.items()})
            out["strict|" + layer] = np.array([used[k] for k in sorted(used)])
        play.write(path, out)
        log("%s: read in %.0f s" % (name, time.time() - t0))
    out = {}
    with np.load(path) as z:
        for k in z.files:
            if not k.startswith("strict|"):
                layer, kind, way, weights = k.split("|")
                out.setdefault(layer, {})[kind, way, int(weights)] = z[k]
    return out


def as_before(args, log):
    """The long run's scores of the starting agents, again from its stored frames with these read-outs and its own split of the games: {agent: score}."""
    with np.load(args.stored) as z:
        stacks, truths, number = z["stacks"], z["truths"], z["games"]
    there = np.isfinite(truths[:, 5])
    stacks, y, number, out = stacks[there], truths[there, 5], number[there], {}
    fit, ask = np.flatnonzero(number % 3 != 0), np.flatnonzero(number % 3 == 0)
    inner = number[fit] % 9 != 1
    for run, want in STORED.items():
        K = readout.products(readout.layer(network(args, run + " start"), stacks, readout.LAYERS[4]))
        tried = [readout.score(y[fit[~inner]], s) for s in readout.predicted(K, y, fit[inner], fit[~inner], readout.STRICT)]
        out[run] = float(readout.score(y[ask], readout.predicted(K, y, fit, ask, (readout.STRICT[int(np.argmax(tried))],))[0]))
        log("the long run's own frames, %s: %.4f, there %.4f" % (run, out[run], want))
        if abs(out[run] - want) > SAME:
            raise AssertionError("the long run's score of %s doesn't come out again: %.4f, not %.4f" % (run, out[run], want))
    return out


def save_labels(found, path):
    """What was labelled, for a look from outside: counts per stage."""
    rows = {}
    for st in (0, 1):
        a = np.concatenate([z["about"][z["about"][:, 0] == st] for z in found.values()])
        rows["stage %d" % (st + 1)] = {"frames": len(a), "near": int((a[:, 5] < G.NEAR).sum()), "games": sum(bool((z["about"][:, 0] == st).any()) for z in found.values())}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    return rows

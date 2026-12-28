"""The games the frames come from (plan.md, "Frames"). Each writes one file under the run's folder, so a second call goes on where the first stopped."""

from __future__ import annotations

import os
import time

import numpy as np

from . import game as G
from . import paint as P

EVERY = 6
"""A frame is kept every so many steps."""
PAIRS = 16
"""At most so many frames per game and stage get painted bullets."""
MOST_STEPS = 9000
_loaded = {}


def policy(path):
    if _loaded.get("path") != path:
        _loaded.update(path=path, policy=G.policy_of(path, G.mask()))
    return _loaded["policy"]


def begin(job, every):
    """(the env, `game.Split` of it, `game.Player`) of a job {"data", "roms", "starts", "snapshot", "point" (None: a full game), "seed"}."""
    env = G.make_env(job["data"], job["roms"])
    env.unwrapped.set_control("owner plane", int(every))
    split = G.Split(env, every)
    options = None if job["point"] is None else {"state": G.state(job["starts"], job["point"]), "credit": 1}
    return env, split, G.Player(policy(job["snapshot"]), env, job["seed"], options)


def cuttings(job):
    """The bullets' pictures and paths of one game: {"paths": [n, 8, 3], "codes", "pixels" [codes, 16, 16, 3], "masks"}. A bullet's number is its code plus 100,000 times its flip."""
    env, split, player = begin(job, True)
    rows, paths, images, n = [], [], {}, 0
    try:
        while not player.over and n < job["steps"]:
            player.step()
            n += 1
            e = split.e
            if len(split.frames) != G.STEP or not G.memory(e)["playing"]:
                rows = []
                continue
            for picture, s in split.frames:
                i, at = G.balls(s)
                rows.append((at, s["code"][i] + 100_000 * s["flip"][i].astype(int)))
            # The owner plane is the last frame's.
            owner = np.rot90(np.frombuffer(e.area("Psikyo owner plane"), "<u2").reshape(G.WIDE, G.HIGH), 1)
            picture, s = split.frames[-1]
            for j, k, corner in zip(i, rows[-1][1], at - 8):
                got = P.cut(picture, owner, j, corner)
                if got is not None and got[1].sum() > (images[int(k)][1].sum() if int(k) in images else 0):
                    images[int(k)] = got
            rows = rows[-G.STACK * G.STEP :]
            if len(rows) == G.STACK * G.STEP and n % G.STACK == 0:
                paths += P.follow(rows)
    finally:
        env.close()
    keys = sorted(images)
    return {"paths": np.array(paths, int).reshape(-1, 8, 3), "codes": np.array(keys), "pixels": np.array([images[k][0] for k in keys]), "masks": np.array([images[k][1] for k in keys])}


def describe(memory, s):
    """[stage, boss, lives, ship across, ship down, nearest bullet's distance, bullets on the picture], from the sprites that a frame was drawn from."""
    at = G.balls(s)[1]
    far = np.hypot(*(at - np.array(memory["ship"])).T) if len(at) else np.array([999.0])
    return [memory["stage"], memory["boss"], memory["lives"], *memory["ship"], far.min(), len(at)]


COLUMNS = ("stage", "boss", "lives", "ship across", "ship down", "nearest", "bullets")


def frames(job):
    """One game's frames of the first two stages: {"stacks", "about" [n, COLUMNS], "steps", "crops" (96 x 96 around the ship), and of the painted ones "near", "far" (stacks), "pair_about", "pair_far"}."""
    with np.load(job["cuttings"]) as z:
        images, paths = {int(k): (p, m) for k, p, m in zip(z["codes"], z["pixels"], z["masks"])}, z["paths"]
    rng = np.random.default_rng([7, job["number"]])
    env, split, player = begin(job, False)
    recent, out, n = [], {k: [] for k in ("stacks", "about", "steps", "crops", "near", "far", "pair_about", "pair_steps")}, 0
    offered = {0: 0, 1: 0}
    kept = {0: [], 1: []}
    try:
        while not player.over and n < MOST_STEPS:
            player.step()
            n += 1
            if len(split.frames) != 2:
                recent = []
                continue
            recent = (recent + [split.frames])[-G.STACK :]
            m = G.memory(split.e)
            if m["stage"] > 1:
                break
            if n % EVERY or len(recent) < G.STACK or not m["playing"] or not m["lives"] or not 0 <= m["ship"][1] <= G.HIGH:
                continue
            about = describe(m, recent[-1][-1][1])
            out["stacks"].append(player.stack.copy())
            out["about"].append(about)
            out["steps"].append(n)
            x, y = np.clip(m["ship"], 0, (G.WIDE, G.HIGH))
            out["crops"].append(np.pad(recent[-1][-1][0], ((48, 48), (48, 48), (0, 0)))[y : y + 96, x : x + 96])
            if about[5] >= P.CLEAR:  # a fair draw of PAIRS among all that come
                offered[m["stage"]] += 1
                spot = len(kept[m["stage"]]) if len(kept[m["stage"]]) < PAIRS else int(rng.integers(offered[m["stage"]]))
                if spot < PAIRS:
                    item = (np.array([f[0] for step in recent for f in step]), about, n, player.stack.copy())
                    kept[m["stage"]][spot:spot + 1] = [item]
    finally:
        env.close()
    for stage in (0, 1):
        for i, (pictures, about, step, stack) in enumerate(sorted(kept[stage], key=lambda q: q[2])):
            if not (G.seen(pictures[::2], pictures[1::2]) == stack).all():
                raise AssertionError("the picture made here isn't the one the agent saw")
            # One list for both stages: the draws depend on the game's and the frame's number only.
            draw = np.random.default_rng([11, job["number"], i])
            path, spots = paths[int(draw.integers(len(paths)))], P.ends(np.array(about[3:5]), draw)
            if spots is None:
                continue
            for name, end in zip(("near", "far"), spots):
                p = P.paint(pictures, path, end, images)
                out[name].append(G.seen(p[::2], p[1::2]))
            out["pair_about"].append(about)
            out["pair_steps"].append(step)
    shape = {"stacks": (0, G.STACK, *G.OBS), "near": (0, G.STACK, *G.OBS), "far": (0, G.STACK, *G.OBS), "crops": (0, 96, 96, 3), "about": (0, len(COLUMNS)), "pair_about": (0, len(COLUMNS))}
    return {k: np.array(v) if v else np.zeros(shape.get(k, (0,)), np.uint8 if k in ("stacks", "near", "far", "crops") else float) for k, v in out.items()}


def write(path, arrays):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path + ".tmp.npz", **arrays)
    os.replace(path + ".tmp.npz", path)


def work(job):
    """In a worker process."""
    import torch

    torch.set_num_threads(1)
    t0 = time.time()
    if not os.path.exists(job["out"]):
        write(job["out"], frames(job) if "cuttings" in job else cuttings(job))
    return job["number"], time.time() - t0

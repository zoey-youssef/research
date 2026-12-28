"""What the evaluator's workers run (`gthrl.evalpool`), named without importing torch, so that the
scheduler never loads it."""

from __future__ import annotations

import os

import numpy as np

from . import env, settings, starts

BELOW_NORMAL_NICE = 10


def init_worker(threads):
    """No GPU, ``threads`` torch threads, and a priority below training's. From the gamma run."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import psutil
    import torch

    torch.set_num_threads(int(threads))
    p = psutil.Process()
    if os.name == "nt":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    elif p.nice() < BELOW_NORMAL_NICE:
        p.nice(BELOW_NORMAL_NICE)


def out_of_memory(e):
    from gthrl.evalpool import torch_out_of_memory

    return torch_out_of_memory(e)


def game(job):
    from . import jobs

    return jobs.play(job)


def reference(job):
    from . import jobs

    return jobs.reference(job)


def practice(job):
    from . import practice

    return practice.play(job)


def try_starts(job):
    """Every start point loads on this machine as the memory it was cut with, and plays: {"points", "died": how many
    lost a ship in 50 steps of random play}. ``job``: {"spec", "starts"}."""
    from scoring import game as G

    spec, points = job["spec"], starts.Set(job["starts"])
    if points.manifest["columns"] != spec.about.columns:
        raise ValueError("the start points were cut with another list of RAM fields")
    mask, _ = env.actions(spec)
    e, died, n = env.base(spec), 0, 0
    lives, stage = (spec.about.columns.index(c) for c in ("lives", "stage"))
    try:
        for p in points.points:
            state = points.state(p)
            e.unwrapped._core.unserialize(state)
            row = spec.about.read(e.unwrapped.memory(G.SYSTEM_RAM))
            if row != p["row"]:
                raise ValueError("%s loads as another state: %s, not %s" % (p["file"], row, p["row"]))
            e.reset(seed=n, options={"state": state, "credit": 1})
            begin = spec.about.read(e.unwrapped.memory(G.SYSTEM_RAM))
            if begin[lives] != row[lives] or begin[stage] != row[stage]:
                raise ValueError("%s doesn't survive the wait at the start" % p["file"])
            rng = np.random.default_rng(n)
            for _ in range(50):
                _, _, terminated, truncated, _ = e.step(int(rng.choice([a for a, ok in enumerate(mask) if ok])))
                if terminated or truncated:
                    break
            died += spec.about.read(e.unwrapped.memory(G.SYSTEM_RAM))[lives] < row[lives]
            n += 1
    finally:
        e.close()
    if not n:
        raise ValueError("no start points")
    return {"points": n, "died": int(died), "last": points.last, "step_s": settings.WINDOW_STEP_S}

"""Copied from 2026-12-12-first-loop-continue; what differs is that a job names the ``player``
its recordings are by, and that recorded games get their bomb presses.

What the evaluator's processes run (plan.md, "What runs"): the load check
on a snapshot, then `gthrl.evaluate.evaluate`'s games, and for a clip its `.gthrec` rendered
by `gthrl.clips`. Each job is a plain dict, so it pickles into a spawned process."""

from __future__ import annotations

import functools
import os
import time

import numpy as np
import torch
from gthrl import clips
from gthrl import evaluate as gevaluate
from gthrun import resume

import bombs
import games
import model

CLIP = dict(fps=30, last_seconds=90.0, crf=28)
"""The clips: the game's last 90 s at 30 frames a second, H.264 (plan.md, "Eval clips")."""


def run(job):
    """One evaluation job: {"kind", "snapshot", "arm", "obs_hwc", "mask", "spec", "seeds",
    "probe", to record the games "record_dir" and "player", and for a clip "clip_out" too}. Returns {"kind", "snapshot",
    "snapshot_id", "load_gap", "games", "summary", "seconds" (and "clip")}."""
    t0 = time.time()
    spec = job["spec"]
    make_policy = functools.partial(model.make_policy, job["arm"], tuple(job["obs_hwc"]), tuple(job["mask"]), spec.game)
    ck = resume.load_ckpt(job["snapshot"])
    policy = make_policy()
    policy.load_state_dict(ck["policy"])
    policy.eval()
    fs = model.ARMS[job["arm"]]["frame_stack"]
    batch = model.probe_batch(np.load(job["probe"]), fs, ck["ref_logits"].shape[0])
    gap = model.load_check(policy, batch, ck["ref_logits"])
    record = None
    if job.get("record_dir"):
        record = games.record_to(job["record_dir"], "policy", "%s step %d" % (job["player"], ck["step"]))
    res = gevaluate.evaluate(
        job["snapshot"],
        make_policy=make_policy,
        make_env=games.factory(spec),
        game=0,
        frame_stack=fs,
        life_loss_ends_episode=False,
        greedy=False,
        seeds=list(job["seeds"]),
        record=record,
    )
    if record is not None:
        bombs.add(res["games"], games.game_config(spec))
    out = {"kind": job["kind"], "snapshot": job["snapshot"], "snapshot_id": ck["snapshot_id"], "step": ck["step"], "load_gap": gap, **res}
    if job.get("clip_out"):
        rec = res["games"][0]["recording"]
        os.makedirs(os.path.dirname(job["clip_out"]), exist_ok=True)
        if spec.game == games.TESTCORE:
            info = clips.write_clip(rec, job["clip_out"], core_path=spec.core_path, content_path=None, system_dir=os.path.dirname(spec.core_path), **CLIP)
        else:
            info = clips.write_game_clip(rec, job["clip_out"], data_dir=spec.data_dir, rom_dir=spec.rom_dir, **CLIP)
        out["clip"] = info
    out["seconds"] = time.time() - t0
    return out


def init_worker(threads, low_priority):
    """As `gthrl.evaluate`'s own pool initializer: no GPU in the evaluator by construction
    (CUDA reads this when it initialises, and nothing here has used it yet), ``threads``
    torch threads, and with ``low_priority`` a priority below training's (`lower_priority`;
    normal once the pilot's evaluator rule says so, `pipeline.pilot_eval`)."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    torch.set_num_threads(int(threads))
    if low_priority:
        lower_priority()


BELOW_NORMAL_NICE = 10
"""The POSIX niceness `lower_priority` sets (Windows: BELOW_NORMAL_PRIORITY_CLASS)."""


def lower_priority():
    """Puts this process below normal priority (plan.md, "Plan changes", 2026-12-10), so the
    evaluator's games take CPU time the training processes (normal priority) leave idle
    rather than competing with them. Only the scheduling changes: an evaluation computes the
    same games with the same seeds and thread count, so its results don't depend on it
    (src/checks/check_overlap.py compares one against a normal-priority run)."""
    import psutil

    p = psutil.Process()
    if os.name == "nt":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    elif p.nice() < BELOW_NORMAL_NICE:
        p.nice(BELOW_NORMAL_NICE)

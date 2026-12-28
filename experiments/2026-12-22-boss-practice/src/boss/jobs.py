"""One evaluation game of a snapshot, in an evaluator's worker, and the snapshots. From the gamma run's jobs.py."""

from __future__ import annotations

import os
import time

import numpy as np
import torch
from gthrl.evaluate import play_game
from gthrun import resume

from . import env, measures, model, reward, settings, starts

_loaded = {"key": None}


def policy_of(job):
    """The job's snapshot, kept for the next job of the same one. It must give its reference logits again here."""
    key = (job["snapshot"], job["snapshot_id"])
    if _loaded["key"] != key:
        ck = resume.load_ckpt(job["snapshot"])
        if ck["snapshot_id"] != job["snapshot_id"]:
            raise model.LoadCheckFailed("%s holds snapshot %s, not %s" % (job["snapshot"], ck["snapshot_id"], job["snapshot_id"]))
        policy = model.make_policy(tuple(job["obs_hwc"]), tuple(job["mask"]), job["spec"].game)
        policy.load_state_dict(ck["policy"])
        policy.eval()
        batch = model.probe_batch(np.load(job["probe"]), model.FRAME_STACK, ck["ref_logits"].shape[0])
        _loaded.update(key=key, policy=policy, gap=model.load_check(policy, batch, ck["ref_logits"]))
    return _loaded["policy"], _loaded["gap"]


def play(job):
    """Plays one game: {"spec", "obs_hwc", "mask", "shot", "snapshot", "snapshot_id", "probe", "seed", "start" (None, or the file of a
    start point), "starts" (the points' folder), "record_dir" (None: not recorded), "arm" (whose reward the game's return is in), "die" (the smoke's)}."""
    t0 = time.time()
    policy, gap = policy_of(job)
    record = None
    if job["record_dir"] and job["spec"].game != "toy":
        from gtharness.record import Record

        record = Record(directory=job["record_dir"], recorder="policy", player=job["player"], license="LicenseRef-not-shared", checks_every=30)
    start = None
    if job["start"] is not None:
        points = starts.Set(job["starts"])
        start = (points, next(p for p in points.points if p["file"] == job["start"]))
    e = env.Watched(env.base(job["spec"], record), job["spec"].about, np.asarray(job["shot"]), start)
    if job["die"] == "always" or job["die"] and not os.path.exists(job["die"]):
        if job["die"] != "always":
            open(job["die"], "w").close()
        os._exit(9)
    try:
        out = play_game(policy, e, game=0, frame_stack=model.FRAME_STACK, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        out = {"seed": out["seed"], "length": out["length"], "frames": out["frames"], "truncated": out["truncated"], **measures.of_game(e.table(), job["spec"].about, ended=not out["truncated"], weight=reward.weights(job["arm"]))}
    finally:
        e.close()
    if record is not None:
        out["recording"] = str(e.unwrapped.recordings[-1])  # it finishes at close
    return {**out, "start": job["start"], "snapshot_id": job["snapshot_id"], "load_gap": gap, "seconds": time.time() - t0}


def reference(job):
    """An agent that doesn't train, as a snapshot like the runs': ``job``: {"ctx" (`context.Context`'s dict), "name", "agent", "path",
    "sha256"}. Its id is its file's hash, so games played from it stay valid if this is done again."""
    from gthrun.resume import load_ckpt

    from . import context, progress

    ctx, got = context.Context(job["ctx"]), progress.sha256(job["path"])
    if got != job["sha256"]:
        raise ValueError("%s has SHA-256 %s, not the recorded %s" % (job["path"], got, job["sha256"]))
    policy = model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game)
    policy.load_state_dict(load_ckpt(job["path"])["policy"])
    rd, rel = ctx.run_dir(job["name"]), settings.END + ".pt"
    gap = save_snapshot(os.path.join(rd, "snapshots", rel), policy, ctx, snapshot_id=got, step=0, nominal=settings.END, device="cpu")
    progress.write_json(os.path.join(rd, "snapshots", settings.END + ".json"), {"file": rel, "snapshot_id": got, "step": 0, "nominal": settings.END, "train_device_gap": gap, "agent": job["agent"]})
    return {"agent": job["agent"], "sha256": got}


def save_snapshot(path, policy, ctx, *, snapshot_id, step, nominal, device):
    """The policy's weights with its CPU logits on the fixed probe batch. Returns the training device's largest
    difference from them."""
    batch = model.probe_batch(np.load(ctx.path("probe.npy")), model.FRAME_STACK, ctx.scale.probe_n)
    state, ref, gap = model.reference(policy, lambda: model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game), batch, torch.device(device))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resume.save_ckpt(path, {"policy": state, "ref_logits": ref, "snapshot_id": snapshot_id, "step": step, "nominal": nominal})
    return gap

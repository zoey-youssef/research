"""One evaluation game of a policy, in an evaluator's worker (plan.md, "The measures, fixed now"). A job is a
plain dict, so it pickles into the spawned process."""

from __future__ import annotations

import os
import time

import numpy as np
import torch
from gthrl import clips
from gthrl.evaluate import play_game
from gthrun import resume

import games
import model

CLIP = dict(fps=30, last_seconds=90.0, crf=28)
"""The clips: the game's last 90 s at 30 frames a second, H.264."""

_loaded = {"key": None}


def policy_of(job):
    """(policy, load gap) of the job's snapshot, kept for the next job of the same one. A
    snapshot with reference logits must give them again on this CPU (`model.load_check`)."""
    key = (job["snapshot"], job["snapshot_id"])
    if _loaded["key"] != key:
        ck = resume.load_ckpt(job["snapshot"])
        if job["snapshot_id"] is not None and ck["snapshot_id"] != job["snapshot_id"]:
            raise model.LoadCheckFailed("%s holds snapshot %s, not %s" % (job["snapshot"], ck["snapshot_id"], job["snapshot_id"]))
        policy = model.make_policy(tuple(job["obs_hwc"]), tuple(job["mask"]), job["spec"].game)
        policy.load_state_dict(ck["policy"])
        policy.eval()
        gap = None
        if "ref_logits" in ck:
            batch = model.probe_batch(np.load(job["probe"]), model.FRAME_STACK, ck["ref_logits"].shape[0])
            gap = model.load_check(policy, batch, ck["ref_logits"])
        _loaded.update(key=key, policy=policy, gap=gap)
    return _loaded["policy"], _loaded["gap"]


def play(job):
    """Plays the game of ``job["seed"]``: {"spec", "obs_hwc", "mask", "snapshot",
    "snapshot_id" (None: not checked), "probe", "seed", "record_dir" (None: not recorded),
    "player", "clip_out" (None: no MP4), "trace_out" (None, or where the game's RAM rows go: `measures.Watch.save`), "die" (the smoke's: None, "always", or a file that says
    it has died)}. Returns the game's readout, its distance, its measures and its seconds."""
    t0 = time.time()
    policy, gap = policy_of(job)
    record = games.record_to(job["record_dir"], "policy", job["player"]) if job["record_dir"] else None
    env = games.evaluation_env(job["spec"], record=record)
    if env.unwrapped.credits != 1:
        env.close()
        raise ValueError("an evaluation game is one credit")
    if job["die"]:
        _die_mid_game(env, job["die"])
    try:
        out = play_game(policy, env, game=0, frame_stack=model.FRAME_STACK, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        out.update(env.summary())
        if job["trace_out"]:
            env.save(job["trace_out"])
    finally:
        env.close()
    if record is not None:
        out["recording"] = str(env.unwrapped.recordings[-1])  # it finishes at close
    if job["clip_out"]:
        try:
            out["clip"] = _clip(job, out["recording"])
        except Exception as e:  # noqa: BLE001 - the game counts; its film can be made again from the recording
            out["clip_error"] = repr(e)
    return {**out, "snapshot_id": job["snapshot_id"], "load_gap": gap, "seconds": time.time() - t0}


def _clip(job, recording):
    spec, path = job["spec"], job["clip_out"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if spec.game == games.TESTCORE:
        return clips.write_clip(recording, path, core_path=spec.core_path, content_path=None, system_dir=os.path.dirname(spec.core_path), **CLIP)
    return clips.write_game_clip(recording, path, data_dir=spec.data_dir, rom_dir=spec.rom_dir, **CLIP)


def _die_mid_game(env, how):
    if how != "always" and os.path.exists(how):
        return

    def step(action):  # the first one: a test-core game can be over after two
        if how != "always":
            open(how, "w").close()
        os._exit(9)

    env.step = step


def save_snapshot(path, policy, ctx, *, snapshot_id, step, nominal, device):
    """The policy's weights on the CPU with its CPU logits on the fixed probe batch. Returns the
    training device's largest difference from them."""
    batch = model.probe_batch(np.load(ctx.path("probe.npy")), model.FRAME_STACK, ctx.scale.probe_n)
    state, ref, gap = model.reference(policy, lambda: model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game), batch, torch.device(device))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resume.save_ckpt(path, {"policy": state, "ref_logits": ref, "snapshot_id": snapshot_id, "step": step, "nominal": nominal})
    return gap

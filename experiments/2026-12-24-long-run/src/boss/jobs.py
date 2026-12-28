"""One evaluation game of a snapshot, in an evaluator's worker, and the snapshots. From the gamma run's jobs.py."""

from __future__ import annotations

import os
import time

import numpy as np
import torch
from gthrl.evaluate import play_game
from gthrun import resume

from . import env, form, measures, model, reward, starts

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


SAMPLED, GREEDY, NO_BOMB = "sampled", "greedy", "no bomb"
"""How a game's actions are chosen: as in training; the likeliest move and shot, with bombs as often as in training; and as in training but never a bomb."""


class Manner:
    """A policy that chooses otherwise. Sampling from what it returns gives the manner's choice, so `play_game` stays as it is. With `GREEDY` the bomb is still
    drawn with its own probability in every state."""

    def __init__(self, policy, bomb, how):
        if how not in (GREEDY, NO_BOMB):
            raise ValueError("how: %r" % (how,))
        self.policy, self.bomb, self.how = policy, torch.as_tensor(np.asarray(bomb), dtype=torch.bool), how

    def initial_state(self, *a):
        return self.policy.initial_state(*a)

    def __call__(self, *a):
        logits, value, state = self.policy(*a)
        logp = torch.log_softmax(logits, -1)
        if self.how == NO_BOMB:
            return logp.masked_fill(self.bomb, -torch.inf), value, state
        out = torch.full_like(logp, -torch.inf)
        for side in (self.bomb, ~self.bomb):
            part = logp.masked_fill(~side, -torch.inf)
            out.scatter_(-1, part.argmax(-1, keepdim=True), part.logsumexp(-1, keepdim=True))
        return out, value, state


def play(job):
    """Plays one game: {"spec", "obs_hwc", "mask", "shot", "bomb", "snapshot", "snapshot_id", "probe", "seed", "how" (`SAMPLED`, `GREEDY` or `NO_BOMB`), "start" (None, or the file of a
    start point), "starts" (the points' folder), "record_dir" (None: not recorded), "form" (False: the last form isn't looked for; else its picture, None for the made-up game), "die" (the smoke's)}."""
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
    e = env.Watched(env.base(job["spec"], record), job["spec"].about, np.asarray(job["shot"]), np.asarray(job["bomb"]), start, None if job["form"] is False else form.Finder(job["form"]))
    if job["die"] == "always" or job["die"] and not os.path.exists(job["die"]):
        if job["die"] != "always":
            open(job["die"], "w").close()
        os._exit(9)
    try:
        out = play_game(policy if job["how"] == SAMPLED else Manner(policy, job["bomb"], job["how"]), e, game=0, frame_stack=model.FRAME_STACK, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        out = {"seed": out["seed"], "length": out["length"], "frames": out["frames"], "truncated": out["truncated"], **measures.of_game(e.table(), e.words, job["spec"].about, ended=not out["truncated"], weight=reward.weights(), pressed=e.pressed)}
        if e.form is not None:
            out["last_form"] = out["how"] == measures.KILLED or e.form.reached(out["length"], out["cleared"])
    finally:
        e.close()
    if record is not None:
        out["recording"] = str(e.unwrapped.recordings[-1])  # it finishes at close
    return {**out, "played": job["how"], "start": job["start"], "snapshot_id": job["snapshot_id"], "load_gap": gap, "seconds": time.time() - t0}


def save_snapshot(path, policy, ctx, *, snapshot_id, step, nominal, device):
    """The policy's weights with its CPU logits on the fixed probe batch. Returns the training device's largest
    difference from them."""
    batch = model.probe_batch(np.load(ctx.path("probe.npy")), model.FRAME_STACK, ctx.scale.probe_n)
    state, ref, gap = model.reference(policy, lambda: model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game), batch, torch.device(device))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resume.save_ckpt(path, {"policy": state, "ref_logits": ref, "snapshot_id": snapshot_id, "step": step, "nominal": nominal})
    return gap

"""One game of a copy, in a process that plays nothing else at the time: as the teacher's stored test games (`boss.play`), with the copy in the teacher's place."""

from __future__ import annotations

import os
import time

import numpy as np
import torch
from gthrl.evaluate import play_game

from boss import env, settings, trace
from boss import play as stored
from copying import plan as recipe

from . import copies

ARM = "four"
_loaded = {"key": None}


def init():
    """One thread, as the stored games' processes had."""
    torch.set_num_threads(1)


def player_of(job):
    """The job's copy, kept for the next game of the same one."""
    key = (job["path"], job["copy"].sha256)
    if _loaded["key"] != key:
        net = copies.load(job["copy"], job["path"], tuple(job["picture_hwc"]), tuple(job["mask"]), job["shape"])
        _loaded.update(key=key, player=copies.Player(net, recipe.number(job["game"])))
    return _loaded["player"]


def play(job):
    """Plays one whole game and keeps its rows: {"spec", "game", "copy", "path", "shape", "picture_hwc", "mask", "seed", "trace": the file for the rows, "die": a hook of the smoke}. Returns its totals."""
    t0 = time.time()
    if job.get("die") and not os.path.exists(job["die"]):
        open(job["die"], "w").close()
        os._exit(9)
    spec, player = job["spec"], player_of(job)
    values, kept, forward = [], trace.Trace(spec.about), player.forward
    e = stored.watched(spec, ARM, trace=kept, values=values)
    can = np.flatnonzero(job["mask"])

    def valued(*args, **kw):
        out = forward(*args, **kw)
        values.append(float(out[1]))
        kept.odds.append(torch.softmax(out[0], -1)[0].numpy()[can])  # what `play_game` draws from
        return out

    player.forward = valued
    try:
        with torch.no_grad():
            out = play_game(player, e, game=0, frame_stack=settings.ARMS[ARM].stack, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        kept.save(job["trace"], job["mask"])
        shot = env.holds(spec, settings.SHOT_SLOT)
        return {**stored.found(e, {**job, "snapshot_id": job["copy"].sha256}, ARM, out, t0), "copy": job["copy"].name, "with_shot": int(shot[kept.decisions].sum())}
    finally:
        del player.forward
        e.close()

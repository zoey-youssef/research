"""One test game of a snapshot, in a worker (`boss.games`)."""

from __future__ import annotations

import os
import time

import numpy as np
from gthrl.evaluate import play_game
from gthrun import resume

from scoring import game as G
from scoring import steps

from . import env, meters, model, pay, reward, settings, shots, trace

KEPT = (*meters.NAMES, "clears", "kills", "over")
_loaded = {"key": None}


def policy_of(job):
    """The job's snapshot, kept for the next job of the same one. It must give its reference logits again here. Returns (policy, its arm, the largest difference)."""
    key = (job["snapshot"], job["snapshot_id"])
    if _loaded["key"] != key:
        ck = resume.load_ckpt(job["snapshot"])
        if ck["snapshot_id"] != job["snapshot_id"]:
            raise model.LoadCheckFailed("%s holds snapshot %s, not %s" % (job["snapshot"], ck["snapshot_id"], job["snapshot_id"]))
        policy = model.make_policy(tuple(job["picture_hwc"]), tuple(job["mask"]), job["spec"].game)
        policy.load_state_dict(ck["policy"])
        policy.eval()
        _loaded.update(key=key, policy=policy, arm=ck["arm"], gap=model.load_check(policy, model.probe_batch(np.load(job["probe"]), ck["ref_logits"].shape[0]), ck["ref_logits"]))
    return _loaded["policy"], _loaded["arm"], _loaded["gap"]


class Watched(env.Training):
    """The training's own environment, so everything is counted as it is there, which also keeps the scorer's table: a row per `settings.UNIT` in both arms, as the 4-frame steps of every run before.

    A new ship is never given a level here, whatever the arm. ``start``: None for a normal game; for the paired tests the shot level that the game's first ship is set to, once, after the first 4 frames in
    which it plays: 0 (what it has, so only the savestate is loaded) or another. ``trace``: a `trace.Trace`; ``values``: the critic's, a number per decision so far, which the player appends to."""

    def __init__(self, *a, start=None, trace=None, values=()):
        super().__init__(*a)
        self.start, self.trace, self.values = start, trace, values

    def step(self, action):
        self.action = int(action)
        return super().step(action)

    def begin(self, row, word):
        super().begin(row, word)
        script = sum(n for _, n in self.unwrapped.config.reset_inputs or [])  # the scorer's tables don't count the game's reset script
        self.rows, self.frames, self.total = [row], [self.frame - script], dict.fromkeys(KEPT, 0)
        self.set = self.start is None

    def counted(self, row, word, frames):
        before, paid = dict(self.terms), self.paid
        super().counted(row, word, frames)
        for k, v in self.terms.items():
            if k in KEPT or k.startswith("ship_"):
                self.total[k] = self.total.get(k, 0) + v - before.get(k, 0)
        self.rows.append(row)
        self.frames.append(frames)
        now = self.meters.row
        change = not self.set and now["state"] == shots.PLAYS and now["lives"] > 0
        if change:
            self.set = True
            shots.write(self.unwrapped._core, self.about, self.start)
            self.meters.row.update(shots.fields(self.start))
            self.ships.new(self.start)
        # The value is from the first decision of these 4 frames: what the critic expected before them.
        self.trace.add(self.unwrapped.memory(G.SYSTEM_RAM), reward=self.paid - paid, value=self.values[-(settings.UNIT // (self.held * settings.PIECE)) :][0], action=self.action, changed=int(change))

    def progress(self, ended):
        table = steps.Table(self.about.columns, self.rows, self.frames, [0] * len(self.rows), self.rows[0])
        return steps.progress(table, steps.Credit(0, len(table) - 1, ended, True), steps.clock(table))


def play(job):
    """Plays one full game as the policy was trained, its actions drawn by chance: {"spec", "picture_hwc", "mask", "snapshot", "snapshot_id", "probe", "seed", "start": `Watched`'s, "trace": the file to
    keep the rows in, "die": a hook of the smoke}."""
    t0 = time.time()
    policy, arm, gap = policy_of(job)
    if job["die"] == "always" or job["die"] and not os.path.exists(job["die"]):
        if job["die"] != "always":
            open(job["die"], "w").close()
        os._exit(9)
    spec = job["spec"]
    values, kept, forward = [], trace.Trace(spec.game), policy.forward
    e = Watched(env.base(spec), spec.about, settings.ARMS[arm], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES), start=job["start"], trace=kept, values=values)

    def valued(*args, **kw):
        out = forward(*args, **kw)
        values.append(float(out[1]))
        return out

    policy.forward = valued
    try:
        out = play_game(policy, e, game=0, frame_stack=settings.ARMS[arm].stack, life_loss_ends_episode=False, greedy=False, seed=int(job["seed"]))
        kept.save(job["trace"])
        last = dict(zip(spec.about.columns, e.rows[-1]))
        return {
            "seed": out["seed"], "return": out["return"], "decisions": out["length"], "frames": e.frame - e.began, "truncated": out["truncated"], **e.progress(not out["truncated"]), "score": int(last["score"]), "stage": int(last["stage"]),
            "terms": e.total, "start": job["start"], "arm": arm, "snapshot_id": job["snapshot_id"], "load_gap": gap, "seconds": time.time() - t0,
        }
    finally:
        del policy.forward
        e.close()

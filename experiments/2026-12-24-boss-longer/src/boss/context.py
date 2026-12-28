"""What every process of the training shares: its settings (a JSON-able dict), where its files are, and the hooks the
smoke forces failures with. Torch-free.

Under ``state``: ``log.txt``, ``starts-ok.json``, ``parallel.json``, ``probe.npy``, ``evaluator/``, and ``runs/<arm>-pair<k>/`` with ``start.json``, ``level.json`` (the windows' levels, and whether they are
released), ``checkpoint.pt``, ``curve.jsonl``, ``episodes.jsonl``, ``look.json`` (the Mac's answer to the check at 4M), ``early.json`` (what the run made of it), ``brought.json`` (it goes on from a stored run), ``times.jsonl`` and ``details.jsonl`` (lib/gthrl/README.md),
``snapshots/<mark or end>.json`` naming a ``.pt``, ``games/<kind>/<place>-<seed>.json``, ``recordings/``, ``deaths.jsonl`` and ``done.json``. The games on the Mac
have a state folder of their own (`boss.games`). A game counts only while its ``snapshot_id`` is that of the
snapshot it is played from: one taken again after a resume has a new id."""

from __future__ import annotations

import os
import time

import numpy as np

from . import env, progress, settings, starts


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    return log


class Context:
    """``d``: {"scale", "spec" (`env.Spec.of`'s arguments), "device", "state", "agents" (the folder of the starting agents), "agent_sha256", "bomb_shift" ({starting agent: what its
    bomb actions' scores get}), "stored" (the state folder of boss-coupling's training, or None: the runs begin at step 0), "stored_sha256" (`settings.STORED`), "form" (the last form's picture, or None), "starts" (the start points' folder), "starts_sha256", "ram_cap_gb", "budget_min", "silence_s", "hooks"}."""

    def __init__(self, d):
        self.d, self.state = d, d["state"]
        self.scale = settings.SCALES[d["scale"]]
        self.spec = env.Spec.of(**d["spec"])
        self.mask, self.shot = env.actions(self.spec)
        self.bomb = env.bombs(self.spec)
        h, w = self.spec.settings["obs_size"]
        self.obs_hwc = (h, w, 1)
        self.hooks = d.get("hooks") or {}
        self.runs = settings.runs(self.scale)

    def path(self, *p):
        return os.path.join(self.state, *p)

    def make_probe(self):
        """The frames on which every snapshot's load is checked, once per state folder."""
        path = self.path("probe.npy")
        if os.path.exists(path):
            return
        e = env.base(self.spec)
        try:
            frames = env.random_steps(e, self.mask, self.scale.probe_n + 3, 12345)
        finally:
            e.close()
        os.makedirs(self.state, exist_ok=True)
        np.save(self.path("probe.tmp.npy"), frames)
        os.replace(self.path("probe.tmp.npy"), path)

    def arm_of(self, name):
        return next(arm for arm, pair in self.runs if settings.run_name(arm, pair) == name)

    def pair_of(self, name):
        return next(pair for arm, pair in self.runs if settings.run_name(arm, pair) == name)

    def run_dir(self, name):
        return self.path("runs", name)

    def fire(self, name):
        """Whether the smoke's hook ``name`` is set and hasn't fired in any process yet; it has now."""
        if name not in self.hooks:
            return False
        marker = self.path("hooks", name)
        if os.path.exists(marker):
            return False
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        open(marker, "w").close()
        return True


def sidecar(rd, mark=settings.END):
    p = os.path.join(rd, "snapshots", mark + ".json")
    return progress.read_json(p) if os.path.exists(p) else None


def kinds():
    """The kinds of games played beside the training."""
    return tuple(settings.KINDS)


def games_of(ctx, kind):
    """[seed] of a kind."""
    return list({"final": ctx.scale.final_seeds}[kind])


def game_path(rd, kind, start, seed):
    return os.path.join(rd, "games", kind, "%s-%d.json" % (start or "new", seed))


def played(ctx, name, kind):
    """{seed: the game} of the finished games of ``name``, by its present snapshot."""
    side, out = sidecar(ctx.run_dir(name)), {}
    if side is None:
        return out
    for seed in games_of(ctx, kind):
        p = game_path(ctx.run_dir(name), kind, None, seed)
        if os.path.exists(p):
            g = progress.read_json(p)
            if g.get("snapshot_id") == side["snapshot_id"] and "failed" not in g:
                out[seed] = g
    return out

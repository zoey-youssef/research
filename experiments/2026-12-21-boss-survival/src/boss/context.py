"""What every process of stage B shares: its settings (a JSON-able dict), where its files are, and the hooks the
smoke forces failures with. Torch-free.

Under ``state``: ``log.txt``, ``starts-ok.json``, ``pairs-ok.json``, ``parallel.json``, ``probe.npy``, ``evaluator/``, and
``runs/<arm>-pair<k>/`` with ``start.json``, ``level.json`` (the window's), ``checkpoint.pt``, ``curve.jsonl``, ``episodes.jsonl``,
``snapshots/<nominal>.json`` naming a ``.pt``, ``games/<nominal>-<kind>/<start>-<seed>.json``, ``recordings/``, ``deaths.jsonl`` and
``done.json``. A game counts only while its ``snapshot_id`` is its snapshot's: one taken again after a resume has a new id."""

from __future__ import annotations

import os
import time

from . import env, progress, settings


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    return log


class Context:
    """``d``: {"id", "scale", "spec" (`env.Spec.of`'s arguments), "device", "state", "agents" (the folder of the starting
    agents), "agent_sha256", "starts" (the start points' folder), "starts_sha256", "ram_cap_gb", "budget_min",
    "silence_s", "hooks", ...}."""

    def __init__(self, d):
        self.d, self.state = d, d["state"]
        self.scale = settings.SCALES[d["scale"]]
        self.spec = env.Spec.of(**d["spec"])
        self.mask, self.shot = env.actions(self.spec)
        h, w = self.spec.settings["obs_size"]
        self.obs_hwc = (h, w, 1)
        self.hooks = d.get("hooks") or {}
        self.runs = settings.runs(self.scale)

    def path(self, *p):
        return os.path.join(self.state, *p)

    def arm_of(self, name):
        return next(arm for arm, pair in self.runs if settings.run_name(arm, pair) == name)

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


def sidecar(rd, nominal):
    p = os.path.join(rd, "snapshots", "%d.json" % nominal)
    return progress.read_json(p) if os.path.exists(p) else None


def game_path(rd, nominal, kind, start, seed):
    return os.path.join(rd, "games", "%d-%s" % (nominal, kind), "%s-%d.json" % (start or "new", seed))


def played(ctx, name, nominal, kind):
    """{(start, seed): the game} of the finished games of the run's present snapshot of ``nominal``."""
    rd, out = ctx.run_dir(name), {}
    side = sidecar(rd, nominal)
    for start, seed in settings.games_of(ctx.scale, kind) if side else ():
        p = game_path(rd, nominal, kind, start, seed)
        if os.path.exists(p):
            g = progress.read_json(p)
            if g.get("snapshot_id") == side["snapshot_id"] and "failed" not in g:
                out[start, seed] = g
    return out

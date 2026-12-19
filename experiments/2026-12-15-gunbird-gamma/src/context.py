"""What every process of the run shares: its settings (a JSON file), where its state lives, and the
hooks the smoke forces failures with. Torch-free.

Layout under ``state/``:

- ``baselines/`` (a game per file), ``probe.npy``, ``baselines.json``, ``shakedown.json``,
  ``parallel.json``, ``log.txt``, ``evaluator/`` (the workers' logs and ``deaths.jsonl``);
- ``runs/<phase 1>-seed<k>/``: ``imitation.pt`` and ``imitation.jsonl``, ``teacher.pt``, ``phase1.json``
  (it is over), and a blind control's files;
- ``runs/<arm>-seed<k>/``: ``start.json`` (the phase 1 it starts from), ``checkpoint.pt``, ``curve.jsonl`` (a row per
  iteration), ``episodes.jsonl``, ``traces/`` (the final games' RAM rows) and ``done.json`` (it reached the end);
- in both: ``snapshots/<nominal>.json`` naming a ``<nominal>-<id>.pt``, ``evals/<nominal>-<kind>/<seed>.json``,
  ``recordings/``, ``clips/``, ``deaths.jsonl``, ``trainer.log``, ``trainer.json`` (the process that
  holds the run), ``stop`` (asks it to save and leave) and ``failed.json`` (it waits for a decision).

An evaluated game counts only while its ``snapshot_id`` is the one the snapshot's .json names: a
snapshot taken again after a resume has a new id.
"""

from __future__ import annotations

import os
import time

import games
import progress
import settings


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    return log


class Context:
    """``d``: {"id", "commit", "scale", "spec" (`games.EnvSpec.of`'s arguments), "state", "progress",
    "games_dir", "device", "demos", "demos_sha256", "held_out", "baselines" (`baselines`),
    "ram_cap_gb", "budget_min", "hooks", ...}."""

    def __init__(self, d):
        self.d = d
        self.scale = settings.SCALES[d["scale"]]
        self.spec = games.EnvSpec.of(**d["spec"])
        self.state, self.progress = d["state"], d["progress"]
        self.config = games.game_config(self.spec)
        self.mask = tuple(bool(x) for x in games.action_mask(self.config))
        h, w = self.spec.settings["obs_size"]
        self.obs_hwc = (h, w, 1 if self.spec.settings["grayscale"] else 3)
        self.hooks = d.get("hooks") or {}
        self.runs = settings.order(self.scale.seeds)
        self.phase1s = settings.phase1_order(self.scale.seeds)

    def path(self, *p):
        return os.path.join(self.state, *p)

    def run_dir(self, name):
        return self.path("runs", name)

    def fire(self, name):
        """Whether the smoke's hook ``name`` is set and hasn't fired yet, in any process of any
        invocation; it has now."""
        if name not in self.hooks:
            return False
        marker = self.path("hooks", name)
        if os.path.exists(marker):
            return False
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        open(marker, "w").close()
        return True


def sidecar(rd, nominal):
    """The snapshot of ``nominal`` in run folder ``rd``, or None."""
    p = os.path.join(rd, "snapshots", "%d.json" % nominal)
    return progress.read_json(p) if os.path.exists(p) else None


def game_path(rd, nominal, kind, seed):
    return os.path.join(rd, "evals", "%d-%s" % (nominal, kind), "%d.json" % seed)


def played(rd, nominal, kind, seeds):
    """The finished games of the run's present snapshot of ``nominal``, by seed."""
    side = sidecar(rd, nominal)
    out = {}
    for s in seeds if side else ():
        p = game_path(rd, nominal, kind, s)
        if os.path.exists(p):
            g = progress.read_json(p)
            if g.get("snapshot_id") == side["snapshot_id"] and "failed" not in g:
                out[s] = g
    return out

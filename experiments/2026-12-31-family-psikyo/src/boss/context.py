"""What every process of the training shares: its settings (a JSON-able dict), where its files are, and the hooks the smoke forces failures with. Torch-free. From 2026-12-24-long-run.

Under ``state``: ``log.txt``, ``status.json``, ``alarms.jsonl``, ``pauses.jsonl``, ``memory.jsonl``, ``clock.json``, ``course.json`` and ``course.jsonl`` (`boss.course`), ``PAUSE`` (while it is there nothing
trains), ``CARD-FREE`` (nothing of ours is on the card), ``probe.npy`` and ``runs/<run>/`` with ``checkpoint.pt`` and ``.json``, ``kept/<mark>.pt``, ``curve.jsonl``, ``episodes.jsonl``, ``feed.jsonl`` (the same summed
up, for the Mac), ``times.jsonl`` and ``details.jsonl`` (lib/gthrl/README.md), ``snapshots/<mark>.json`` naming a ``.pt``, ``resumes.jsonl``, ``deaths.jsonl``, ``halted.json`` (it doesn't go on) and ``done.json``."""

from __future__ import annotations

import dataclasses
import os
import time

import numpy as np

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
    """``d``: {"scale", "spec" (`env.Spec.of`'s arguments), "device", "state", "ram_cap_gb", "silence_s", "games" (left out, or the names of a run's games: then "spec" is the first's, and the others differ in the name only), "pair" (its name, for the records), "judged" (left out, None, or the game by whose marks the early stop is read), "along" (left out, or for the test games of one game: all the games that the run was trained on), "deadline" (None, or when the speed test ends: then a fault ends it too), "pc" (`gthrun.pcuse.Watch`'s settings, or None: nothing pauses for the PC's use), "hooks"}."""

    def __init__(self, d):
        self.d, self.state = d, d["state"]
        self.scale = settings.SCALES[d["scale"]]
        self.spec = env.Spec.of(**d["spec"])
        self.specs = [dataclasses.replace(self.spec, game=g) for g in d.get("games") or [self.spec.game]]
        if self.specs[0] != self.spec or len({s.game for s in self.specs}) != len(self.specs) or self.scale.env_groups % len(self.specs):
            raise ValueError("the games %s don't fit %s or %d groups of environments" % ([s.game for s in self.specs], self.spec.game, self.scale.env_groups))
        self.mask = env.allowed(self.spec)
        self.shot, self.bomb = (env.holds(self.spec, s) for s in (settings.SHOT_SLOT, settings.BOMB_SLOT))
        self.undirected = [d == 0 for d in env.directions(self.spec)]
        """bool per action: whether it holds no direction, as `boss.parking` counts a still ship."""
        env.alike(self.specs)
        self.along = d.get("along")
        self.picture_hwc = (*self.spec.settings["obs_size"], 1 if self.spec.settings["grayscale"] else 3)
        self.hooks = d.get("hooks") or {}
        self.runs = {settings.run_name(*r): r for r in self.scale.runs}
        """{run: (its arm's name, its seed)}."""

    @property
    def names(self):
        """The games' names."""
        return [s.game for s in self.specs]

    def path(self, *p):
        return os.path.join(self.state, *p)

    def run_dir(self, name):
        return self.path("runs", name)

    def make_probe(self):
        """The pictures on which every snapshot's load is checked, once per state folder."""
        path = self.path("probe.npy")
        if not os.path.exists(path):
            os.makedirs(self.state, exist_ok=True)
            n = self.scale.probe_n + settings.PICTURES - 1
            np.save(self.path("probe.tmp.npy"), env.random_pictures(self.spec, self.mask, n, 12345) if len(self.specs) == 1 else env.pictures_of_each(self.specs, self.mask, n, 12345))
            os.replace(self.path("probe.tmp.npy"), path)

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


def sidecar(rd, mark):
    p = os.path.join(rd, "snapshots", mark + ".json")
    return progress.read_json(p) if os.path.exists(p) else None

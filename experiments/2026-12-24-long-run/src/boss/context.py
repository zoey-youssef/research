"""What every process of the training shares: its settings (a JSON-able dict), where its files are, and the hooks the
smoke forces failures with. Torch-free.

Under ``state``: ``log.txt``, ``status.json``, ``alarms.jsonl``, ``pauses.jsonl``, ``memory.jsonl``, ``clock.json``, ``trial.json``, ``PAUSE`` (while it is there nothing trains), ``CARD-FREE`` (nothing of ours is on the card),
``starts-ok.json``, ``probe.npy`` and ``runs/<agent>-long/`` with ``start.json``, ``level.json`` (the practice windows), ``checkpoint.pt``, ``kept/<stage>.pt``, ``curve.jsonl``, ``episodes.jsonl``,
``feed.jsonl`` (the same summed up, for the Mac), ``times.jsonl`` and ``details.jsonl`` (lib/gthrl/README.md), ``snapshots/<mark>.json`` naming a ``.pt``, ``resumes.jsonl``, ``deaths.jsonl``, ``halted.json`` (it doesn't go on) and ``done.json``.
The games on the Mac have a state folder of their own (`boss.games`). A game counts only while its ``snapshot_id`` is that of the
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
    """``d``: {"scale", "spec" (`env.Spec.of`'s arguments), "device", "state", "agents" (the folder of the starting agents), "agent_sha256", "form" (the last form's picture, or None), "starts" (the start
    points' folder), "starts_sha256", "ram_cap_gb", "budget_min", "silence_s", "until" (steps of the policy's training to go on to past `Scale.length`, or None), "hooks"}."""

    def __init__(self, d):
        self.d, self.state = d, d["state"]
        self.scale = settings.SCALES[d["scale"]]
        self.spec = env.Spec.of(**d["spec"])
        self.mask, self.shot = env.actions(self.spec)
        self.bomb = env.bombs(self.spec)
        h, w = self.spec.settings["obs_size"]
        self.obs_hwc = (h, w, 1)
        self.hooks = d.get("hooks") or {}
        self.runs = {settings.run_name(k): k for k in self.scale.pairs}
        """{run: its training seed}."""
        self.stop_steps = self.scale.critic_steps + max(self.scale.length, d.get("until") or 0)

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


def sidecar(rd, mark):
    p = os.path.join(rd, "snapshots", mark + ".json")
    return progress.read_json(p) if os.path.exists(p) else None


def game_path(rd, kind, place, seed):
    return os.path.join(rd, "games", kind, "%s-%d.json" % (place, seed))

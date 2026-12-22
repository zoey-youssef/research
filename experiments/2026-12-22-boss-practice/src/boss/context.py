"""What every process of the training shares: its settings (a JSON-able dict), where its files are, and the hooks the
smoke forces failures with. Torch-free.

Under ``state``: ``log.txt``, ``starts-ok.json``, ``measure.json`` (whether the measure can fail), ``fixed-places.json``,
``parallel.json``, ``probe.npy``, ``evaluator/``, and ``runs/<arm>-pair<k>/`` with ``start.json``, ``level.json`` (the windows' levels, and whether they are
released), ``checkpoint.pt``, ``curve.jsonl``, ``episodes.jsonl``, ``times.jsonl`` and ``details.jsonl`` (lib/gthrl/README.md), ``last-places.json``,
``snapshots/end.json`` naming a ``.pt``, ``games/<kind>/<place>-<seed>.json``, ``recordings/``, ``deaths.jsonl`` and ``done.json``. The agents that
don't train are ``runs/unchanged-<agent>/``, with a snapshot and games. A game counts only while its ``snapshot_id`` is that of the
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
    """``d``: {"id", "scale", "spec" (`env.Spec.of`'s arguments), "device", "state", "agents" (the folder of the starting
    agents), "agent_sha256", "lost" ({agent that lost its kills: its snapshot}), "lost_sha256", "held_back" (arms that may not train), "decision" (the user's, that lets a held-back arm train, or None), "starts" (the start points' folder), "starts_sha256", "ram_cap_gb", "budget_min",
    "silence_s", "hooks", ...}."""

    def __init__(self, d):
        self.d, self.state = d, d["state"]
        self.scale = settings.SCALES[d["scale"]]
        self.spec = env.Spec.of(**d["spec"])
        self.mask, self.shot = env.actions(self.spec)
        h, w = self.spec.settings["obs_size"]
        self.obs_hwc = (h, w, 1)
        self.hooks = d.get("hooks") or {}
        self.runs = settings.runs(self.scale, tuple(d["held_back"]))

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


def sidecar(rd):
    p = os.path.join(rd, "snapshots", settings.END + ".json")
    return progress.read_json(p) if os.path.exists(p) else None


def player(ctx, name, kind):
    """Whose snapshot plays the games of ``name``: its own, and in a run's last windows its starting agent's."""
    return settings.reference(settings.agent_of(ctx.pair_of(name))) if kind == "window" else name


def kinds(name):
    return ("fixed",) if name in settings.REFERENCES else tuple(settings.KINDS)


def places_file(ctx, name, kind):
    return ctx.path("fixed-places.json") if kind == "fixed" else os.path.join(ctx.run_dir(name), "last-places.json")


def games_of(ctx, name, kind):
    """[(the place's name or None, seed, its start point's file or None)] of a kind. A run's last windows are known once it is done."""
    if kind == "final":
        return [(None, s, None) for s in ctx.scale.final_seeds]
    return [(g["place"], g["seed"], g["file"]) for g in progress.read_json(places_file(ctx, name, kind))]


def write_fixed(ctx, points):
    """The verdict's places: "L<level>-<i>", with seed 1000 * level + i."""
    rows = [{"place": "L%d-%03d" % (level, i), "seed": 1000 * level + i, "file": p["file"]} for (level, i), p in starts.fixed_places(points, ctx.scale).items()]
    progress.write_json(places_file(ctx, None, "fixed"), rows)


def write_last(ctx, name, points):
    """The places in a finished run's last windows: "W-<i>", with seed 9000 + i."""
    episodes = progress.read_jsonl(os.path.join(ctx.run_dir(name), "episodes.jsonl"))
    progress.write_json(places_file(ctx, name, "window"), [{"place": "W-%03d" % i, "seed": 9000 + i, "file": p["file"]} for i, p in enumerate(starts.last_places(points, episodes, ctx.scale))])


def game_path(rd, kind, start, seed):
    return os.path.join(rd, "games", kind, "%s-%d.json" % (start or "new", seed))


def played(ctx, name, kind):
    """{(place, seed): the game} of the finished games of ``name``, by the present snapshot of who plays them."""
    side, out = sidecar(ctx.run_dir(player(ctx, name, kind))), {}
    if side is None or kind != "final" and not os.path.exists(places_file(ctx, name, kind)):
        return out
    for start, seed, _ in games_of(ctx, name, kind):
        p = game_path(ctx.run_dir(name), kind, start, seed)
        if os.path.exists(p):
            g = progress.read_json(p)
            if g.get("snapshot_id") == side["snapshot_id"] and "failed" not in g:
                out[start, seed] = g
    return out

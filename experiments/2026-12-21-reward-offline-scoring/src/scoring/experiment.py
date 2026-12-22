"""The run from recordings to the arrays the analysis reads. The same for every game."""

from __future__ import annotations

import os
import shutil

import numpy as np

from . import bonus, jobs, steps

SEED = 0
FIT_SEEDS = (0, 1, 2)
SIDES = ("low", "high")


def arms(game):
    """{arm: what it sets}; the control goes through the same savestate, unchanged."""
    out = {"%s-%s" % (name, side): r.pokes(name, side) for name, r in game.resources for side in SIDES}
    return {**out, "control": {}}


class Experiment:
    """``play`` and ``read``: (sys.path additions, "where") of the workers that play and of those
    that replay. ``clips``: how many sound clips make the events. ``play_threads``: torch's in a
    playing worker (2: what the stored evaluations had); 0 leaves torch out."""

    def __init__(self, stages, sets, *, play, read, clips=bonus.CLIPS, play_threads=2, fit_threads=2):
        self.stages, self.sets, self.play, self.read = stages, sets, play, read
        self.clips, self.play_threads, self.fit_threads = clips, play_threads, fit_threads
        self.game = sets.game
        self.events = None

    def context(self, side):
        return {"game": self.game.name, "where": side[1], "data": self.stages.data, "events": self.events}

    def _run(self, name, fn, todo, side, **more):
        return self.stages.run(name, fn, todo, ctx=self.context(side), path=side[0], **more)

    def run(self, die_on=None):
        """Every stage; what is done already is only read. ``die_on``: {stage: job id}, the smoke's."""
        die = die_on or {}
        s = self.sets
        self.exact = self._run("exact", "exact", s.exact, self.play, threads=self.play_threads, die_on=die.get("exact"))
        played = self._run("record", "record", s.plays, self.play, threads=self.play_threads, die_on=die.get("record"))
        self.games = [{**p, "path": played[p["id"]]["path"], "played": played[p["id"]]} for p in s.plays] + [{**r, "played": None} for r in s.recordings]
        keep = set(s.train) | {g["id"] for g in self.games if g["kind"] == "human"}
        late = self.game.new_stages[0]
        self.read_out = self._run("replay", "replay", [
            {"id": g["id"], "path": g["path"], "played": g["played"], "keep_frames": g["id"] in keep, "state_at_stage": late if g["kind"] == "human" else None} for g in self.games
        ], self.read, die_on=die.get("replay"))
        self._load()
        self.sound = all(r["sound"] for r in self.read_out.values())
        self._fit(die)
        self._change(die)
        return self

    def _load(self):
        for g in self.games:
            g["table"] = steps.Table.load(jobs.paths(self.stages.data, g["id"])["table"])
            g["clock"] = steps.clock(g["table"])
            found = steps.credits(g["table"], self.game.ships)
            g["credit"] = found[0] if found and found[0].whole else None
            if g["kind"] in ("agent", "random") and g["credit"] is None:
                raise ValueError("%s isn't a whole credit" % g["id"])
        self.ranked = [g for g in self.games if g["credit"] is not None and g["kind"] != "early"]

    def _fit(self, die):
        s, data = self.sets, self.stages.data
        scale = os.path.join(data, "pixels.npz")

        def pixels():
            mean, std = bonus.pixel_scale(jobs.load_frames(jobs.paths(data, n)["frames"]) for n in s.train[: s.norm])
            _savez(scale, mean=mean, std=std)
            return {"games": s.norm}

        self.stages.once("pixels", pixels)
        kinds = ["rnd"]
        if self.sound:
            path = os.path.join(data, "events.npz")

            def events():
                rng = np.random.default_rng(SEED)
                spectra = np.concatenate([np.load(jobs.paths(data, n)["spectra"])[1:] for n in s.clips])
                at = rng.choice(len(spectra), min(self.clips, len(spectra)), replace=False)
                e = bonus.Events.fit(spectra[at], rng)
                _savez(path, centres=e.centres, scale=e.scale)
                return {"clips": len(at)}

            self.clip_count = self.stages.once("events", events)["clips"]
            self.events = path
            kinds.append("sound")
        fits = [[k, seed, os.path.join(data, "fit-%s-%d.pt" % (k, seed))] for k in kinds for seed in FIT_SEEDS]
        self._run("fit", "fit", [{"id": "%s-%d" % (k, seed), "kind": k, "seed": seed, "names": s.train, "scale": scale, "out": p} for k, seed, p in fits], self.read, threads=self.fit_threads, die_on=die.get("fit"))
        self._run("score", "score", [{"id": g["id"], "path": g["path"], "fits": fits} for g in self.ranked], self.read, threads=self.fit_threads, die_on=die.get("score"))
        learnt = {}
        for k, seed, p in fits:
            with np.load(p + ".npz", allow_pickle=False) as z:
                learnt["%s-%d" % (k, seed)] = {n: z[n] for n in z.files}
        for g in self.ranked:
            with np.load(os.path.join(data, g["id"] + ".bonus.npz"), allow_pickle=False) as z:
                g["frozen"] = {n: z[n] for n in z.files}
            # A step's bonus is the error before the network learnt it: for the games it was
            # fitted to, the one from the fit.
            g["bonus"] = {n: learnt[n].get(g["id"], v) for n, v in g["frozen"].items()}

    def read_back(self, recordings):
        """For the trial: {start: `cores.try_pokes`} at every second-stage start among the human
        ``recordings``. Reads whether the values last, and nothing of how the games went."""
        late = self.game.new_stages[0]
        todo = [{"id": "start-" + r["id"], "path": r["path"], "played": None, "keep_frames": False, "state_at_stage": late} for r in recordings if r["kind"] == "human"]
        got = self._run("starts", "replay", todo, self.read)
        starts = []
        for j in todo:
            p = jobs.paths(self.stages.data, j["id"])
            found = steps.credits(steps.Table.load(p["table"]), self.game.ships)
            if got[j["id"]]["state"] and found and found[0].whole:
                starts.append({"id": j["id"], "state": p["state"], "arms": arms(self.game)})
        return self._run("read_back", "read_back", starts, self.play, threads=self.play_threads)

    def _change(self, die):
        s = self.sets
        starts = []
        for g in self.games:
            if g["kind"] == "human" and g["credit"] is not None and self.read_out[g["id"]]["state"]:
                starts.append((g["id"], jobs.paths(self.stages.data, g["id"])["state"]))
        todo = []
        for arm, pokes in arms(self.game).items():
            for j in s.change_early:
                todo.append({**j, "id": "s1.%s.%d" % (arm, j["seed"]), "stage": "s1", "arm": arm, "pokes": pokes, "at": self.game.change_clock, "state": None, "start": str(j["seed"])})
            for n, (name, state) in enumerate(starts):
                for j in s.change_late:
                    todo.append({**j, "id": "s2.%s.%s.%d" % (arm, name, j["seed"]), "stage": "s2", "arm": arm, "pokes": pokes, "at": None, "state": state, "start": name, "seed": j["seed"] + 1000 * n})
        got = self._run("change", "change", todo, self.play, threads=self.play_threads, die_on=die.get("change"))
        self.starts = len(starts)
        self.changed = [{**{k: j[k] for k in ("stage", "arm", "start", "seed")}, **got[j["id"]]} for j in todo]


def _savez(path, **arrays):
    with open(path + ".part", "wb") as f:
        np.savez(f, **arrays)
    os.replace(path + ".part", path)


def clear(work):
    """A fresh start: everything an earlier run left in ``work`` goes, but its builds."""
    for name in ("data", "recordings", "done"):
        shutil.rmtree(os.path.join(work, name), ignore_errors=True)

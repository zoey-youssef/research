"""Where late games start: savestates cut from recorded wins (`boss.cut`), and the windows, one per win: the whole fight
from the start, or its end, moving back once the policy trains (plan.md, "Method"). Numpy only: environment processes import it.

A point: {"file", "sha256", "recording", "frame", "before_clear" and "before_boss" (seconds; the second is negative in the
fight), "held", "moving" and "used" (`hold.reward.Hold`'s and `Scored`'s, at that frame of the recording), "row" (the game's RAM there), "place"
(None, or a held-out place's name)}."""

from __future__ import annotations

import hashlib
import os

import numpy as np

from . import progress, settings

MANIFEST = "starts.json"


class Set:
    def __init__(self, folder):
        self.folder = folder
        self.manifest = progress.read_json(os.path.join(folder, MANIFEST))
        self.points = [p for p in self.manifest["points"] if p["place"] is None]
        self.held_out = {p["place"]: p for p in self.manifest["points"] if p["place"] is not None}
        both = {p["recording"] for p in self.points} & {p["recording"] for p in self.held_out.values()}
        if both or any(h in p["recording"] for p in self.points for h in self.manifest["held_out"]):
            raise ValueError("held-out recordings among the starts: %s" % sorted(both))
        self.by = {}
        for p in self.points:
            self.by.setdefault(p["recording"], []).append(p)
        self.farthest = {r: max(p["before_clear"] for p in ps) for r, ps in sorted(self.by.items())}
        self.wins = list(self.farthest)
        self.last = {r: max(0, int(np.ceil((far - settings.WINDOW_FAR_S) / settings.WINDOW_STEP_S - 1e-9))) for r, far in self.farthest.items()}
        """{win: the level from which its starts come from its whole fight}."""

    def state(self, point):
        import zstandard

        with open(os.path.join(self.folder, point["file"]), "rb") as f:
            state = zstandard.ZstdDecompressor().decompress(f.read())
        if hashlib.sha256(state).hexdigest() != point["sha256"]:
            raise ValueError("%s isn't the state that was cut" % point["file"])
        return state

    def choices(self, win, level):
        """The points of ``win`` that a game may start from: 10 seconds of the fight, and all of it at the last level."""
        if level >= self.last[win]:
            return self.by[win]
        far = settings.WINDOW_FAR_S + level * settings.WINDOW_STEP_S
        near = far - (settings.WINDOW_FAR_S - settings.WINDOW_NEAR_S)
        return [p for p in self.by[win] if near - 1e-6 <= p["before_clear"] <= far + 1e-6]

    def draw(self, levels, rng):
        """A win, one whose window lags more often (at most twice as often), then one of its points."""
        weight = np.array([1.0 + (self.last[w] - levels[w]) / max(1, self.last[w]) for w in self.wins])
        win = self.wins[int(rng.choice(len(self.wins), p=weight / weight.sum()))]
        points = self.choices(win, levels[win])
        return points[int(rng.integers(len(points)))]

    def reach_s(self, win, level):
        """How long before the clear the window begins, for the reports."""
        return min(settings.WINDOW_FAR_S + level * settings.WINDOW_STEP_S, self.farthest[win])


class Windows:
    """Every win's window, moved by the late games' terms (`reward.Counter`) in the order the games ended. A window moves
    back a level as soon as `settings.KILLS_TO_MOVE` of ``size`` games are kills among its last ``size``. Only games that began at its
    present level count, and one that the boss ended by blowing up at its time limit doesn't.

    ``whole``: every window is the whole fight from the start, so none ever moves, and each win and each of its points is drawn equally often.

    ``released``: whether the policy trains (`release`). A game that began before then never counts: the environment
    reads the flag with the levels when a game starts, and says so in the terms (``late_open``), so a resumed run that reads
    the logged games again comes to the same levels."""

    def __init__(self, points, size, whole=False):
        self.released = False
        self.points, self.size, self.need = points, size, int(np.ceil(settings.KILLS_TO_MOVE * size - 1e-9))
        self.levels, self.recent = dict(points.last) if whole else dict.fromkeys(points.wins, 0), {w: [] for w in points.wins}
        self.first = dict(self.levels)
        self.games = {w: {"games": 0, "kills": 0, "waits": 0} for w in points.wins}

    def add(self, terms):
        if not terms.get("late"):
            return
        w = self.points.wins[terms["late_win"] - 1]
        kill, wait, count = terms["first_kill"], terms["first_wait"], self.games[w]
        count["games"], count["kills"], count["waits"] = count["games"] + 1, count["kills"] + kill, count["waits"] + wait
        if wait or not terms["late_open"] or terms["late_level"] - 1 != self.levels[w] or self.levels[w] >= self.points.last[w]:
            return
        self.recent[w] = (self.recent[w] + [kill])[-self.size :]
        if sum(self.recent[w]) >= self.need:
            self.levels[w], self.recent[w] = self.levels[w] + 1, []

    def release(self):
        self.released = True

    def state(self):
        """What the environments and the reports read."""
        return {"released": self.released, "moves": sum(self.levels.values()) - sum(self.first.values()), "levels": dict(self.levels), "reach_s": {w: self.points.reach_s(w, n) for w, n in self.levels.items()}, "games": {w: dict(g) for w, g in self.games.items()}}

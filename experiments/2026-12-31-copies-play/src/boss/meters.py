"""What is logged of every training game beside the reward, and never paid (plan.md, "What is logged"): new shot presses, bombs over the whole game, power-ups, and ships lost per time
in play, by the part of the game and by the stage. Fed as `boss.reward.Counter` is, a `settings.UNIT` at a time."""

from __future__ import annotations

from scoring.game import PLACE

PARTS = ("before", "at", "after")
"""Of the game: before the first fight that stops the stage, from there until it is behind the ship, and after that (scenes aren't in play and don't count as time). In Gunbird that fight is the first
stage's boss, in Gunhed the first mini-boss. A ship that is set back from it is still "at" it."""
NEXT = 200
"""Two fights are at least so many pixels apart."""
STAGES = 4
"""Stages counted by themselves; the last holds all later ones too."""
BOMB_WITHIN = 40
"""Frames: a stock that falls this soon after the bomb button was chosen is a bomb used. Without it, it is one that an enemy's touch knocked off, as `bombs_fell` less `bombs_used` says."""
NAMES = (
    *("%s_%s" % (what, part) for what in ("presses", "frames", "ships") for part in PARTS), *("%s_stage%d" % (what, k + 1) for what in ("frames", "ships") for k in range(STAGES)),
    "bombs_used", "bombs_fell", "got_p", "got_b", "minis_reached", "minis_passed", "bosses_reached", "frames_mini", "frames_boss", "in_place",
)
"""The last six: fights that stop the stage, each counted once a game, when it is reached and, a mini-boss's, when the ship gets past it; the frames in them (`scoring.game.Game.minis`); and lost ships
whose next one came back in place, where the game has a stock of those."""


class Meters:
    """``shot``, ``bomb``: bool per action, whether it holds that button. A new press is a decision with the shot after one without it: what the agent asks for. Sticky actions swallow one
    that lasts a single decision with chance 0.25^2 at 2 frames and 0.25^4 at 4. And one press fires a burst: fire is full from about 3.7 presses a second on, so more of them isn't more shots."""

    def __init__(self, about, shot, bomb):
        self.about, self.names, self.shot, self.bomb = about, about.columns, [bool(x) for x in shot], [bool(x) for x in bomb]

    def begin(self, row):
        self.row, self.part, self.held, self.presses, self.since = dict(zip(self.names, row)), 0, False, 0, None
        self.lost = False  # a ship, in the step before
        self.first, self.reached, self.open = None, None, None  # places: of the first fight, of the furthest one, and of the mini-boss that is not passed yet

    def decided(self, action):
        shot = self.shot[action]
        self.presses += shot and not self.held
        self.held = shot
        if self.bomb[action]:
            self.since = 0

    def step(self, row, frames):
        was, now = self.row, dict(zip(self.names, row))
        self.row = now
        out = dict.fromkeys(NAMES, 0)
        out["in_place"] = int(now["lives"] > 0 and now["playing"] > 0 and now.get("respawns", 0) == was.get("respawns", 0) - 1)  # it falls as the next ship appears
        self.fights(was, now, frames, out)
        self.part = max(self.part, 2 if now["stage"] > 0 or self.first is not None and now["playing"] and now[PLACE] > self.first else 1 if now["boss"] else 0)
        part, stage = PARTS[self.part], min(was["stage"], STAGES - 1) + 1
        alive = was["playing"] > 0 and was["lives"] > 0
        if alive:
            out["frames_" + part] = out["frames_stage%d" % stage] = frames
            out["presses_" + part] = self.presses
        self.presses = 0
        same = alive and now["lives"] == was["lives"] and now["playing"] > 0 and now["stage"] == was["stage"]
        if alive and now["lives"] < was["lives"]:
            out["ships_" + part] = out["ships_stage%d" % stage] = was["lives"] - now["lives"]
        if self.since is not None:
            self.since += frames
        if same:
            fell = max(0, was["bombs"] - now["bombs"])
            out["bombs_fell"] = fell
            if fell and self.since is not None and self.since <= BOMB_WITHIN:
                out["bombs_used"], self.since = fell, None
            out["got_b"] = 0 if self.about.refills and self.lost else max(0, now["bombs"] - was["bombs"])
            # A P at the highest level leaves the level and, in Gunbird, starts its time again.
            again = "power_time" in now and was["power"] == now["power"] == self.about.levels - 1 and now["power_time"] > was["power_time"]
            out["got_p"] = max(0, now["power"] - was["power"]) or int(again)
        self.lost = now["lives"] < was["lives"]
        return out

    def fights(self, was, now, frames, out):
        if not self.about.set_back:  # one fight a stage: its boss's
            up = now["boss"] and now["playing"] and now["lives"]
            out["frames_boss"] = frames if up else 0
            if up and self.reached != now["stage"]:
                self.reached, out["bosses_reached"] = now["stage"], 1
            return
        if not now["playing"]:
            return
        at = now[PLACE]
        if self.open is not None and at > self.open:
            out["minis_passed"], self.open = 1, None
        if not now["boss"]:
            return
        mini = self.about.mini(at)
        out["frames_mini" if mini else "frames_boss"] = frames
        self.first = at if self.first is None else self.first
        if self.reached is None or at > self.reached + NEXT:
            self.reached, out["minis_reached" if mini else "bosses_reached"] = at, 1
            self.open = at if mini else self.open

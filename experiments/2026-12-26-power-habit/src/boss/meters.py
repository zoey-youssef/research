"""What is logged of every training game beside the reward, and never paid (plan.md, "What is logged"): new shot presses, bombs over the whole game, power-ups, and ships lost per time
in play, by the part of the game and by the stage. Fed as `boss.reward.Counter` is, a `settings.UNIT` at a time. Standard library only."""

from __future__ import annotations

PARTS = ("before", "at", "after")
"""Of the game: before the first boss comes, from there until its stage is over, and after that (scenes aren't in play and don't count as time)."""
STAGES = 4
"""Stages counted by themselves; the last holds all later ones too."""
BOMB_WITHIN = 40
"""Frames: a stock that falls this soon after the bomb button was chosen is a bomb used. Without it, it is one that an enemy's touch knocked off, as `bombs_fell` less `bombs_used` says."""
NAMES = (
    *("%s_%s" % (what, part) for what in ("presses", "frames", "ships") for part in PARTS), *("%s_stage%d" % (what, k + 1) for what in ("frames", "ships") for k in range(STAGES)),
    "bombs_used", "bombs_fell", "got_p", "got_b",
)


class Meters:
    """``shot``, ``bomb``: bool per action, whether it holds that button. A new press is a decision with the shot after one without it: what the agent asks for. Sticky actions swallow one
    that lasts a single decision with chance 0.25^2 at 2 frames and 0.25^4 at 4. And one press fires a burst: fire is full from about 3.7 presses a second on, so more of them isn't more shots."""

    def __init__(self, about, shot, bomb):
        self.names, self.shot, self.bomb = about.columns, [bool(x) for x in shot], [bool(x) for x in bomb]

    def begin(self, row):
        self.row, self.part, self.held, self.presses, self.since = dict(zip(self.names, row)), 0, False, 0, None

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
        self.part = 2 if now["stage"] > 0 else 1 if now["boss"] else self.part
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
            out["got_b"] = max(0, now["bombs"] - was["bombs"])
            # A P at the highest level leaves the level and starts its time again.
            out["got_p"] = max(0, now["power"] - was["power"]) or int(was["power"] == now["power"] == 3 and now["power_time"] > was["power_time"])
        return out

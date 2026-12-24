"""The reward in training: what a step counts, one step at a time, with the scorer's names, so that the
scorer's weights (`hold.versions.weights`) pay it. check_same_reward compares the two."""

from __future__ import annotations

from hold import reward as H
from hold import stops, versions

from . import settings

LOGGED = ("points", "clears", "kills", "first_kill", "first_wait", "unpaid", "stray_kill", "lost_at_boss", "clear_ships", "clear_bombs", "first_bombs", "late", "late_win", "late_level", "late_open", "late_ds")
"""Counted beside the reward and never paid: points; stage clears after a boss was up, and those of them in which it
was killed (stage A's A5); whether the first of those clears was a kill or a wait; scoring steps past a stop's limit; steps
that gain a kill's points with no boss up; ships lost with a boss up; ships and bombs left at the clears after a boss; bombs dropped up to the first clear; whether
the game started late, in which win and at which level of its window (both from 1), whether the windows were released by then, and how many tenths of a second before the clear."""


def weights():
    """{count: what one pays}, scaled for training. All arms are paid alike."""
    return {k: settings.REWARD_SCALE * w for k, w in versions.weights()[settings.REWARD].items()}


class Counter:
    """Fed one row (`scoring.game.Game.read`) after another. `scoring.candidates.counts` and
    `hold.stops.pay` say what each count is; here they come as the game is played."""

    def __init__(self, game):
        self.game, self.names = game, game.columns
        self.scroll = [i for i, n in enumerate(self.names) if n.startswith("scroll")]

    def begin(self, row, *, start=None, frames=0):
        """A game's first observation. ``start``: a late start's point (`starts`), ``frames`` before this row: the
        time since then counts for the stop that was on, and pays nothing."""
        self.hold = versions.make("hold", self.game.fps)
        self.scored = H.Scored()
        self.at, self.big, self.first = 0, [], True
        self.row = dict(zip(self.names, row))
        self.moving = [row[i] for i in self.scroll]
        self.boss = bool(self.row["boss"])
        if start is not None:
            self.hold.held, self.hold.moving, self.scored.used = start["held"], start["moving"], start["used"]
            self.boss = bool(dict(zip(self.names, start["row"]))["boss"])  # as it was cut: the boss can die in the wait
            now, self.row, self.moving = row, dict(zip(self.names, start["row"])), [start["row"][i] for i in self.scroll]
            self.step(now, frames)

    def step(self, row, frames):
        """{count: a whole number} of the step that took ``frames`` and ended on ``row``."""
        was, now = self.row, dict(zip(self.names, row))
        moving = [row[i] for i in self.scroll]
        in_play = now["playing"] > 0 and now["boss"] == 0
        clock = frames if in_play and moving != self.moving else 0
        fell = was["lives"] - now["lives"]
        over = now["lives"] == 0 and was["lives"] > 0
        lost = (fell == 1 or over) and was["playing"] == 1
        gained = now["score"] - was["score"]
        points = gained if gained >= 0 else now["score"]
        cleared = max(0, now["stage"] - was["stage"])
        still, rest = self.hold.step(frames, moved=clock > 0, playing=bool(now["playing"]), lives=now["lives"], cleared=cleared > 0)
        paid = self.scored.step(gained > 0, playing=bool(now["playing"]), lives=now["lives"], hold=self.hold)
        self.at += frames
        big = points >= stops.KILL_POINTS
        if self.boss and big:
            self.big.append(self.at)
        beaten = int(cleared > 0 and self.boss)
        killed = int(bool(beaten) and any(self.at - t <= stops.KILL_S * self.game.fps for t in self.big))
        # A lost ship resets the bombs, so only a fall between two steps of one ship is a bomb dropped.
        dropped = max(0, was["bombs"] - now["bombs"]) if self.first and not fell else 0
        first, self.first = self.first and beaten, self.first and not cleared
        at_boss = self.boss
        if cleared:
            self.boss, self.big = False, []
        if now["boss"] and not (was["boss"] or cleared):
            self.boss, self.big = True, []
        self.row, self.moving = now, moving
        return {
            "scroll": clock, "stage": cleared, "over": int(over), "lost": int(lost), "hold:still": int(still), "hold:rest": int(rest), versions.SCORED: paid,
            versions.UNKILLED: int(beaten and not killed and was["stage"] == 0),
            "points": points, "clears": beaten, "kills": killed, "first_kill": int(first and killed), "first_wait": int(first and not killed),
            "unpaid": int(gained > 0 and now["playing"] > 0 and now["lives"] > 0 and not paid), "stray_kill": int(big and not at_boss), "lost_at_boss": int(lost and at_boss),
            "clear_ships": now["lives"] * beaten, "clear_bombs": was["bombs"] * beaten, "first_bombs": dropped,
        }


def pay(weight, count):
    return float(sum(w * count[k] for k, w in weight.items()))


assert H.UNIT == 1000.0  # `hold` pays by the frame, as the scroll does

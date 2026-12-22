import numpy as np

import extras
import gunhed as g
from bosshealth.store import LimitReached
from checks.check_watch import BOSS, ram

KIND = "table"
WHAT = "on scripted memory: a lost fight's recording stops 300 frames before GAME OVER, a game over after a paid kill or a departure doesn't undo it, the shared steps are set from the facts a game gives, either side of 45 s, and a reported step that fails is noted while a limit before the search ends the run"
OVER = 0x40
FIGHT = [(0,)] * 10 + [(2,)] * 5 + [(5,)] * 1000


class Scripted:
    """Memory by frame, from the end of the reset on. The last frame stays."""

    power_on = b""

    def __init__(self, frames):
        self.frames, self.at, self.watch = [ram(BOSS, *f) for f in frames], -sum(n for _, n in g.RESET), g.Watch()

    def load(self, state):
        pass

    def save(self):
        return b"state"

    def work(self):
        return self.frames[min(max(self.at, 0), len(self.frames) - 1)]

    ram = work

    def run(self, mask):
        self.at += 1
        self.watch.step(self.work())


def paid(flags=3):
    return [(5, flags)] * 3 + [(6, 3)] * 10 + [(7, 3)] * 20


CASES = {
    # Frames, the result, the recording's length, from the approach at frame 10.
    "lost": (FIGHT + [(5, 3, 0, 0, OVER)], "lost", 5 + 1000 - 300),
    "game over after a kill": (FIGHT + paid() + [(7, 3, 0, 0, OVER)], "killed", 5 + 1000 + 33),
    "game over after a departure": (FIGHT + paid(3 | g.LEAVES) + [(7, 3, 0, 0, OVER)], "left", 5 + 1000 + 33),
    "killed": (FIGHT + paid() + [(0,)] * 200, "killed", None),
}


def run(smoke):
    for name, (frames, result, length) in CASES.items():
        rec, facts = g.play(Scripted(frames), "sweeper", 300, most=3000)[BOSS]
        if facts["result"] != result or length not in (None, len(rec.masks)):
            raise AssertionError("%s: %s, %d frames, not %s, %s" % (name, facts, len(rec.masks), result, length))
        if any(f > len(rec.masks) for f in rec.checks):
            raise AssertionError("%s: a check after the recording's end" % name)
    for frames, at in ((2691, (1 / 6, 1 / 3)), (2692, (1 / 3, 2 / 3))):  # 45 s are 2,691.9 frames
        proto = g.protocol([{**facts, "end": facts["fight"] + n} for n in (10, 20, frames, 9000, 9001)])
        if proto.at != at or proto.cap != 6000:
            raise AssertionError("search fights of %d frames: %s" % (frames, proto))

    def fails(e):
        def step():
            raise e

        return step

    failed = []
    for e in (KeyError("ends"), TypeError("none"), LimitReached("time")):
        if extras.reported(failed, "a step", fails(e), lambda s: None) is not None:
            raise AssertionError("a failed step gives something")
    if len(failed) != 3 or extras.reported(failed, "a step", lambda: 7, lambda s: None, before=True) != 7 or len(failed) != 3:
        raise AssertionError("failed steps: %s" % failed)
    for e in (LimitReached("time"), InterruptedError()):
        try:
            extras.reported(failed, "a step", fails(e), lambda s: None, before=True)
        except type(e):
            continue
        raise AssertionError("%r before the search doesn't end the run" % e)
    return "%d games, 2 lengths of fight, 6 steps" % len(CASES)

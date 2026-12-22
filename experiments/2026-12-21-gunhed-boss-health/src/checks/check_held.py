import os
import tempfile

import numpy as np

import gunhed as g
from bosshealth.readout import freeze
from bosshealth.recordings import Recording
from bosshealth.store import Store

KIND = "table"
WHAT = "no held-out seed is played before the readout is frozen, a game that doesn't fit its set is replaced by the next unused seed and logged, and a game read back is the game played"


def run(smoke):
    played = []

    def play(machine, player, seed, mortal_after=None, areas=1):
        played.append(seed)
        lost = mortal_after is not None
        facts = {"approach": 1, "fight": 100, "end": 1900, "foe": g.BOSS, "result": "lost" if lost else "killed"}
        if seed in (101, 105, 108):
            facts["result"] = "left"
        if seed == 201:
            facts["end"] = 699
        if seed == 106:
            return {}
        return {g.BOSS: (Recording("%s-%d" % (player, seed), b"start%d" % seed, np.array([seed, mortal_after or 0], np.uint16), {1: b"12345678"}), facts)}

    with tempfile.TemporaryDirectory() as d:
        games = g.Games(Store(d), None, play)
        games.set("search")
        for name in ("win-0", "loss-7"):
            try:
                games.load(name)
            except RuntimeError as e:
                if "held out" not in str(e):
                    raise
            else:
                raise AssertionError("%s was played before the readout was frozen" % name)
        if played != [0, 1, 2, 3, 4]:
            raise AssertionError("played %s" % played)
        freeze(os.path.join(d, "readout.json"), {"parts": []})
        recs, log = games.set("win")
        want_log = [(100, "used"), (101, "the boss was left"), (108, "the boss was left"), (109, "used"), (102, "used"), (103, "used"), (104, "used"), (105, "the boss was left"), (110, "used"), (106, "the boss wasn't reached or not finished"), (111, "used"), (107, "used")]
        if [(s, w) for s, _, w in log] != want_log or [r.id for r in recs] != ["sweeper-100", "sweeper-109", "sweeper-102", "sweeper-103", "random-104", "random-110", "random-111", "random-107"]:
            raise AssertionError("wins: %s, %s, not %s" % (log, [r.id for r in recs], want_log))
        recs, log = games.set("loss")
        if [s for s, _, w in log if w == "used"] != [200, 208, 202, 203, 204, 205, 206, 207]:
            raise AssertionError("losses: %s" % log)
        # Four from the boss's entrance, four from two thirds of the median search fight.
        if [int(r.masks[1]) for r in recs] != [0] * 4 + [1200] * 4:
            raise AssertionError("the ship is the last from %s" % [int(r.masks[1]) for r in recs])
        before = len(played)
        again = g.Games(Store(d), None, play).load("loss-1")
        if len(played) != before or (again.id, again.start, again.masks.tolist(), again.checks) != ("random-208", b"start208", [208, 0], {1: b"12345678"}):
            raise AssertionError("a game read back differs: %s" % (again,))
    return "2 refusals, %d games, 5 of them replaced" % len(played)

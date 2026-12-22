from itertools import islice

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

import gunhed as g
from bosshealth.fights import quiet

KIND = "Hypothesis"
WHAT = "a seed always gives the same moves, no player presses Run, Select or the bomb, the shot is always held, and the arm without shots keeps the directions and the invincibility"
WAYS = g.UP | g.DOWN | g.LEFT | g.RIGHT


def run(smoke):
    seen = set()

    @settings(max_examples=20 if smoke else 200, deadline=None, derandomize=True, database=None)
    @given(st.sampled_from(sorted(g.PLAYERS)), st.integers(0, 400))
    def one(player, seed):
        masks = list(islice(g.PLAYERS[player](seed), 1500))
        assert masks == list(islice(g.PLAYERS[player](seed), 1500))
        assert masks != list(islice(g.PLAYERS[player](seed + 1), 1500))
        assert all(m & g.SHOT and not m & ~(WAYS | g.SHOT) for m in masks)
        held = np.array([m | g.HOLD for m in masks], np.uint16)
        assert (quiet(g.GUNHED, held) == (held & (WAYS | g.HOLD))).all()
        seen.add((player, seed))

    one()
    return "%d players' games of 1,500 frames" % len(seen)

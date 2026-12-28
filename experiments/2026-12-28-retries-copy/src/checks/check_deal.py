"""What each side learns from."""

import types

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st
from retriescopy.deal import SIDES, deal, histories, overlap

KIND = "Hypothesis"
WHAT = "both sides get equally many decisions, whole starts are kept aside, the smaller side loses nothing, rounds are dealt differently, and decisions that two games share are found"


def run(smoke):
    tried = []
    length = st.integers(1, 400)

    @settings(max_examples=100, deadline=None, derandomize=True, database=None)
    @given(st.lists(st.tuples(length, length), min_size=2, max_size=30), st.lists(length, min_size=2, max_size=60), st.integers(1, 2))
    def check(pairs, plain, seed):
        games = {"retry": [(s, p[k]) for k in (0, 1) for s, p in enumerate(pairs)], "plain": list(enumerate(plain))}
        d = deal(games, seed)
        assert d["retry"].decisions == d["plain"].decisions == min(sum(games[s][j][1] for j in d[s].learn) for s in SIDES)
        for s in SIDES:
            start = lambda js: {games[s][j][0] for j in js}
            assert sorted(d[s].aside + d[s].learn) == list(range(len(games[s]))) and set(d[s].chosen) == set(d[s].learn)
            assert not start(d[s].aside) & start(d[s].learn) and len(start(d[s].aside)) == max(1, len({x for x, _ in games[s]}) // 10)
            assert all(len(c) == games[s][j][1] for j, c in d[s].chosen.items())
        again = deal(games, seed)
        assert all((again[s].chosen[j] == d[s].chosen[j]).all() for s in SIDES for j in d[s].chosen)
        tried.append(1)

    check()
    real = {"retry": [(s, 5000) for s in list(range(20)) * 2], "plain": [(s, 1900) for s in range(100)]}
    if any(deal(real, 1)[s].aside == deal(real, 2)[s].aside for s in SIDES):
        raise AssertionError("both rounds keep the same games aside")

    class Made(types.SimpleNamespace):
        def __len__(self):
            return len(self.masks) // 4

    a = np.arange(40)
    b = a.copy()
    b[22] = 99  # decision 5's third frame: decisions 0 to 5 still see the same pictures
    names = histories([Made(seed=7, masks=a), Made(seed=7, masks=b), Made(seed=8, masks=a)])
    got = overlap(names, types.SimpleNamespace(aside=[0], learn=[1])), overlap(names, types.SimpleNamespace(aside=[0], learn=[2]))
    if got != (0.6, 0.0):
        raise AssertionError("shared decisions %s, not 0.6 and 0" % (got,))
    return "%d examples" % len(tried)

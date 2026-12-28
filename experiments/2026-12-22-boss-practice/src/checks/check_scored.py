"""The pay for scoring steps: where it is paid, and its limit in a stop."""

from hypothesis import given, settings
from hypothesis import strategies as st

import numpy as np

from checks.check_stops import rows
from checks.tables import GAME
from hold import reward, stops, versions
from scoring import steps

KIND = "Hypothesis, hand-worked"
WHAT = "a step in play that scores is paid once, whatever the points; one stop pays for at most 100; no limit outside; a new stop starts a new count; a late start carries the old one on"
FPS = 59.29


def play(kinds, start=None):
    """[paid] of (moved, scored, playing, lives, cleared) steps."""
    h, s = reward.Hold.of(FPS), reward.Scored()
    if start is not None:
        h.held, s.used = start
    out = []
    for moved, rose, playing, lives, cleared in kinds:
        h.step(4, moved=moved, playing=playing, lives=lives, cleared=cleared)
        out.append(s.step(rose, playing=playing, lives=lives, hold=h))
    return out


HIT, IDLE, MOVE, FREE = (False, True, True, 2, False), (False, False, True, 2, False), (True, False, True, 2, False), (True, True, True, 2, False)
CLEAR, OVER, PAUSE, SCENE = (False, True, True, 2, True), (False, True, True, 0, False), (False, True, False, 2, False), (False, True, False, 2, True)


def by_hand():
    assert (reward.SCORED, reward.SCORED_MOST) == (0.01, 100)
    assert sum(play([HIT] * 100)) == 100 and play([HIT] * 101)[-2:] == [1, 0] and sum(play([HIT] * 3000)) == 100
    assert sum(play([FREE] * 3000)) == 3000
    # Steps that move inside a stop belong to it; 30 of them end it, the last of them still inside.
    assert sum(play([IDLE] + [FREE] * 29 + [HIT] * 200)) == 100
    assert play([HIT] * 100 + [FREE] * 31)[100:] == [0] * 30 + [1] and sum(play([HIT] * 100 + [MOVE] * 30 + [HIT] * 150)) == 200
    # The clear's own step belongs to the stop, whether it is in play or not; after it the count is new.
    assert play([HIT] * 99 + [CLEAR]) == [1] * 100 and play([HIT] * 100 + [CLEAR] + [HIT] * 2)[100:] == [0, 1, 1]
    assert play([HIT, SCENE]) == [1, 0] and play([HIT, OVER, OVER]) == [1, 0, 0] and play([PAUSE, HIT]) == [0, 1]
    # A pause doesn't start a new count. A late start that has used 98 has two left.
    assert sum(play([HIT] * 60 + [PAUSE] * 50 + [HIT] * 60)) == 100 and sum(play([HIT] * 9, start=(4000, 98))) == 2


@settings(derandomize=True, max_examples=300, deadline=None, database=None)
@given(st.lists(st.tuples(st.sampled_from([HIT, HIT, IDLE, MOVE, FREE, CLEAR, OVER, PAUSE]), st.sampled_from([1, 3, 29, 30, 31, 99, 100, 101, 250])), min_size=1, max_size=9))
def limits(pieces):
    """The same from the whole list: cut it at the stops' ends, and pay each part up to its limit."""
    kinds = [k for k, n in pieces for _ in range(n)]
    h, part, want = reward.Hold.of(FPS), 0, []
    for moved, rose, playing, lives, cleared in kinds:
        before = h.held is not None
        h.step(4, moved=moved, playing=playing, lives=lives, cleared=cleared)
        inside = before or h.held is not None
        ok = rose and playing and lives > 0 and (not inside or part < 100)
        want.append(int(ok))
        part = part + ok if h.held is not None else 0
    assert play(kinds) == want


def on_tables():
    """In a stored game: rises only, not their size, and not a fall; the same steps for every version."""
    t = rows((10, {}, 1), (150, {}, 0), (40, {}, 1), (5, {"stage": 1}, 1))
    score = t.columns.index("score")
    for at, points in ((3, 1), (5, 9000), (20, 7), (180, 50)):
        t.rows[at:, score] += points
    t.rows[190:, score] = 5  # the score starts again: no rise
    (credit,) = steps.credits(t, GAME.ships)[:1]
    got = versions.counts(t, credit, steps.clock(t), GAME.fps)[versions.SCORED]
    assert np.flatnonzero(got).tolist() == [2, 4, 19, 179] and set(got) == {0, 1}, np.flatnonzero(got)
    t.rows[:, score] = np.arange(len(t)) * 10
    paid = [stops.pay(t, credit, steps.clock(t), versions.make(n, GAME.fps), GAME.fps)[2] for n in versions.HOLDS]
    assert all(np.array_equal(p, paid[0]) for p in paid) and paid[0][10:160].sum() == 100 and paid[0][:10].sum() == 10


def run(smoke):
    by_hand()
    limits()
    on_tables()
    return "14 cases by hand, 300 examples against a second implementation, 7 versions on a table"

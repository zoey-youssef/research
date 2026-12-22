"""The reward against plan.md's rules, on made-up stops, and against a second way to compute it."""

from hypothesis import given, settings
from hypothesis import strategies as st

from hold import reward

KIND = "Hypothesis, hand-worked"
WHAT = "a stop never pays more than the limit; a clear after 10 s or more brings it to exactly the limit; a game over forfeits the rest; pauses pay nothing and use nothing up; a jerking stage collects once"
EXAMPLES = 400
FPS = 59.29
LIMIT, SHORT = 7115, 592.9

STILL, MOVE, PAUSE, CLEAR, OVER = "still", "move", "pause", "clear", "over"
HOW = {
    STILL: dict(moved=False, playing=True, lives=2, cleared=False), MOVE: dict(moved=True, playing=True, lives=2, cleared=False), PAUSE: dict(moved=False, playing=False, lives=2, cleared=False),
    CLEAR: dict(moved=False, playing=True, lives=2, cleared=True), OVER: dict(moved=False, playing=True, lives=0, cleared=False),
}


def play(steps, hold=None):
    """[(paid, rest)] of a list of (kind, how many)."""
    h = hold or reward.Hold.of(FPS)
    return [h.step(4, **HOW[k]) for k, n in steps for _ in range(n)]


def total(steps, **how):
    got = play(steps, reward.Hold.of(FPS, **how))
    return sum(p for p, _ in got), sum(r for _, r in got)


def reference(kinds, limit, rest, short):
    """The same from the whole list at once: cut it into stops, then pay each stop."""
    out = [[0, 0] for _ in kinds]
    i, n = 0, len(kinds)
    while i < n:
        if kinds[i] != STILL:
            i += 1
            continue
        still, run, end, how = [], 0, None, None
        for j in range(i, n):
            if kinds[j] == STILL:
                still.append(j)
                run = 0
            elif kinds[j] == MOVE:
                run += 1
            if kinds[j] in (CLEAR, OVER) or run == 30:
                end, how = j, kinds[j]
                break
        for m, j in enumerate(still):
            out[j][0] = 4 if limit is None else min(4, max(0, limit - 4 * m))
        if end is None:
            break
        if rest and how != OVER and 4 * len(still) >= short:
            out[end][1] = max(0, limit - 4 * len(still))
        i = end + 1
    return [tuple(x) for x in out]


pieces = st.lists(st.tuples(st.sampled_from([STILL, STILL, MOVE, PAUSE, CLEAR, OVER]), st.sampled_from([1, 2, 5, 29, 30, 31, 147, 148, 149, 150, 700, 1778, 1779, 1780, 2500])), min_size=1, max_size=9)


@settings(derandomize=True, max_examples=EXAMPLES, deadline=None, database=None)
@given(pieces, st.sampled_from([(120.0, True), (60.0, True), (120.0, False), (None, False)]))
def against_reference(steps, how):
    limit_s, rest = how
    kinds = [k for k, n in steps for _ in range(n)]
    h = reward.Hold.of(FPS, limit_s=limit_s, rest=rest)
    assert play(steps, h) == reference(kinds, h.limit, rest, SHORT)


@settings(derandomize=True, max_examples=EXAMPLES, deadline=None, database=None)
@given(st.integers(1, 4000), st.integers(0, 400), st.sampled_from([CLEAR, OVER]))
def one_stop(held, pause, end):
    paid, rest = total([(STILL, held), (PAUSE, pause), (end, 1)])
    assert paid == min(LIMIT, 4 * held)
    if end == CLEAR and 4 * held >= SHORT:
        assert paid + rest == max(LIMIT, paid) == LIMIT
    else:
        assert rest == 0


def by_hand():
    h = reward.Hold.of(FPS)
    assert (h.limit, h.rest) == (LIMIT, True) and abs(h.short - SHORT) < 1e-9 and reward.UNIT == 1000
    # 10 s is 148.2 steps: 148 get no rest, 149 do.
    assert total([(STILL, 148), (CLEAR, 1)]) == (592, 0) and total([(STILL, 149), (CLEAR, 1)]) == (596, 6519)
    # A stop of more than two minutes: nothing after the limit, and no rest.
    assert total([(STILL, 3000), (CLEAR, 1)]) == (LIMIT, 0) and total([(STILL, 3000)], limit_s=None, rest=False) == (12000, 0)
    # 116 frames of movement belong to the stop; 120 end it, and what follows is another.
    assert total([(STILL, 200), (MOVE, 29), (STILL, 200), (CLEAR, 1)]) == (1600, LIMIT - 1600)
    assert total([(STILL, 200), (MOVE, 30), (STILL, 200), (CLEAR, 1)]) == (1600, 2 * LIMIT - 1600)
    got = play([(STILL, 200), (MOVE, 30)])
    assert got[-1] == (0, LIMIT - 800) and all(r == 0 for _, r in got[:-1])
    # A stage that jerks along for a long time collects once.
    assert total([(STILL, 1), (MOVE, 20)] * 2000 + [(CLEAR, 1)]) == (LIMIT, 0)
    # A pause on the way uses nothing up, and doesn't break up a run of movement either.
    assert total([(STILL, 100), (PAUSE, 900), (STILL, 100), (CLEAR, 1)]) == (800, LIMIT - 800)
    assert total([(STILL, 200), (MOVE, 15), (PAUSE, 9), (MOVE, 15)]) == (800, LIMIT - 800)
    # After a game over the next credit starts afresh.
    assert total([(STILL, 200), (OVER, 5), (STILL, 200), (CLEAR, 1)]) == (1600, LIMIT - 800)
    # The last ship lost on the clear's own step is a game over, not a clear.
    h = reward.Hold.of(FPS)
    play([(STILL, 200)], h)
    assert h.step(4, moved=False, playing=True, lives=0, cleared=True) == (0, 0) and h.ended == reward.OVER and h.held is None
    # A clear with no stop on pays nothing, and neither does a stop's end twice.
    assert total([(MOVE, 50), (CLEAR, 1)]) == (0, 0) and total([(STILL, 200), (CLEAR, 3)]) == (800, LIMIT - 800)
    # A stop carried on from a recording: 7,000 frames are paid already.
    carried = reward.Hold.of(FPS)
    carried.held = 7000
    got = play([(STILL, 10), (CLEAR, 1)], carried)
    assert sum(p for p, _ in got) == 40 and got[-1][1] == LIMIT - 7040
    try:
        reward.Hold.of(FPS, limit_s=None)
    except ValueError:
        pass
    else:
        raise AssertionError("a rest without a limit")


def run(smoke):
    by_hand()
    one_stop()
    against_reference()
    return "%d examples against a second implementation, %d of single stops, 14 by hand" % (EXAMPLES, EXAMPLES)

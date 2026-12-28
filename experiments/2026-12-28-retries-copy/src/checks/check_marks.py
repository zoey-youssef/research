"""The plan's marks, on made-up numbers at and beside each limit."""

from retriescopy import marks as M

KIND = "examples"
WHAT = "every reading, the stop rule, the guard, the blind rule and the comparison with the agent, at and beside each limit; a missing or non-finite number is refused"


def one(ships, points=1.0, plain=(1.0, 1.0), agent=1.0, random=3.0, blind=99.0):
    """``ships``: the retry side's, a number a round."""
    return M.game({"retry": list(ships), "plain": list(plain)[: len(ships)]}, points, agent, random, blind)


def run(smoke):
    good, same, bad = one((0.8, 0.8)), one((0.96, 0.96)), one((1.1, 1.1))
    cases = [
        ((good, good), M.IMPROVE),
        ((good, one((0.8, 0.8), 0.9)), M.IMPROVE),
        ((good, one((0.8, 0.8), 0.89)), M.HIDE),
        ((good, one((0.81, 0.81))), M.UNCLEAR),
        ((good, one((0.55, 1.01))), M.UNCLEAR),  # the mean passes, one retry network is over a plain one
        ((same, bad), M.NO_USE),
        ((same, one((0.95, 0.95))), M.UNCLEAR),
        ((good, bad), M.UNCLEAR),
        # an improvement also beats the agent itself; hiding needs no such thing
        ((good, one((1.2, 1.2), plain=(1.5, 1.5), agent=1.2)), M.UNCLEAR),
        ((good, one((1.2, 1.2), plain=(1.5, 1.5), agent=1.21)), M.IMPROVE),
        ((good, one((1.2, 1.2), 0.5, plain=(1.5, 1.5), agent=1.0)), M.HIDE),
        # the plain side has under half of the agent's gain: before any other rule
        ((good, one((1.6, 1.6), 0.5, plain=(2.0, 2.0))), M.HIDE),
        ((good, one((1.6, 1.6), 0.5, plain=(2.02, 2.02))), M.UNCLEAR),
        ((same, one((2.2, 2.2), plain=(2.1, 2.1))), M.UNCLEAR),
        ((good, one((0.8, 0.8), agent=3.0)), M.UNCLEAR),  # an agent no better than random play has no gain to measure against
        # the blind player blocks the two readings that rest on fewer ships, not "no use"
        ((good, one((0.8, 0.8), blind=0.8)), M.UNCLEAR),
        ((good, one((0.8, 0.8), 0.5, blind=0.8)), M.UNCLEAR),
        ((good, one((0.8, 0.8), blind=0.81)), M.IMPROVE),
        ((same, one((1.1, 1.1), blind=1.0)), M.NO_USE),
        # after round one: stop only if the retry side loses at least as many ships in both games
        ((one((1.0,)), one((1.0,))), M.NO_USE),
        ((one((1.0,)), one((0.999,))), M.GO_ON),
        ((one((0.5,)), one((0.5,))), M.GO_ON),
        ((one((1.2,)), one((2.5,), plain=(2.1,))), M.UNCLEAR),
        ((one((0.9,)), one((2.5,), plain=(2.1,))), M.GO_ON),
    ]
    for i, ((a, b), want) in enumerate(cases):
        for pair in ({"gunbird": a, "gunhed": b}, {"gunbird": b, "gunhed": a}):
            got = M.reading(pair)
            if got != want:
                raise AssertionError("case %d reads %r, not %r" % (i, got, want))
    nan = float("nan")
    wrong = [
        lambda: one((0.8, nan)), lambda: one((0.8, 0.8), nan), lambda: one((0.8, 0.8), None), lambda: one((0.8, 0.8), agent=nan), lambda: one((0.8, 0.8), random=float("inf")), lambda: one((0.8, 0.8), blind=nan),
        lambda: one((0.8, 0.8), plain=(1.0, nan)), lambda: one((0.8, 0.8), plain=(0.0, 1.0)), lambda: one((0.8, 0.8), plain=(1.0,)), lambda: one(()),
        lambda: M.reading({"gunhed": good}), lambda: M.reading({}), lambda: M.reading({"gunbird": good, "gunhed": one((0.8, 0.8), blind=None)}),
    ]
    for i, f in enumerate(wrong):
        try:
            f()
        except (ValueError, ZeroDivisionError):
            continue
        raise AssertionError("missing number %d wasn't refused" % i)
    return "%d cases, both ways round; %d missing numbers refused" % (len(cases), len(wrong))

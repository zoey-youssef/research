"""The kill arm's stage bonus: for a kill, and not for outlasting the first boss."""

import numpy as np

from checks.check_stops import rows
from checks.training import column, fed, scorer
from scoring import game as G

KIND = "hand-worked, reference"
WHAT = "a killed first boss pays the stage bonus and an outlasted one doesn't, with the kill's points on both sides of the 12 s and of 10,000; outlasting still pays more than losing; the second stage, and a first stage that clears without a boss, pay as before; `later` pays in every case; training and scorer agree step by step"


def paid(table, arm):
    from boss import reward, settings

    c = reward.Counter(G.TOY)
    c.begin(table.rows[0].tolist())
    counts = fed(c, table)
    mine = [reward.pay(reward.weights(arm), x) for x in counts]
    want = scorer(table, G.TOY, settings.ARMS[arm].reward)[1]
    assert np.allclose(mine, settings.REWARD_SCALE * want, rtol=0, atol=1e-9), arm
    return float(sum(mine)), column(counts, "unkilled").sum()


def run(smoke):
    from boss import settings

    near = int(12 * G.TOY.fps / 4)  # the 12 s in steps of 4 frames
    fight = lambda *after: rows((5, {}, 1), (150, {"boss": 1}, 0), *after)  # noqa: E731
    clear, over = [(3, {"stage": 1, "boss": 0}, 1), (3, {"lives": 0}, 1)], [(3, {"lives": 0}, 0)]
    score = lambda t: t.columns.index("score")  # noqa: E731

    def gains(t, at, points):
        t.rows[at:, score(t)] += points
        return t

    cases = 0
    for ahead, points, killed in ((1, 10_000, True), (near, 10_000, True), (near + 1, 10_000, False), (1, 9_999, False), (1, 12_000, True), (1, 0, False)):
        t = gains(fight(*clear), 156 - ahead, points)
        (kill, without), (later, _) = paid(t, settings.KILL), paid(t, settings.CONTROL)
        assert np.isclose(later - kill, 0 if killed else 10.0) and without == (not killed), (ahead, points, later, kill)
        lost = paid(gains(fight(*over), 156 - ahead, points), settings.KILL)[0]
        assert kill > lost, "losing pays as much as outlasting"
        cases += 1
    # The second boss is outlasted after the first was killed; a stage that clears with no boss seen.
    second = rows((5, {}, 1), (50, {"boss": 1}, 0), (20, {"stage": 1, "boss": 0}, 1), (50, {"stage": 1, "boss": 1}, 0), (3, {"stage": 2, "boss": 0}, 1), (3, {"stage": 2, "lives": 0}, 1))
    second.rows[55:, score(second)] += 10_000
    for t in (second, rows((60, {}, 1), (20, {"stage": 1}, 1), (3, {"stage": 1, "lives": 0}, 1))):
        assert paid(t, settings.KILL) == paid(t, settings.CONTROL)
        cases += 1
    return "%d fights" % cases

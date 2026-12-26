"""The rule of plan.md's question 4 finds a planted farm."""

import numpy as np

import judge
import pays
import terms
from checks import made_up
from scoring import game as G

KIND = "planted fault"
WHAT = "on a made-up boss that is stretched for points, a planted reward without a limit per stop fails question 4's rule, and none of the four terms does; a planted 20 for a lost ship fails question 5's"


def pay(game, planted=False):
    table, words, c = game
    parts = pays.counts(table, words, c, "simple")
    points, stop = terms.paid_points(table, c), terms.stops_of(table, c, G.GUNBIRD.fps)
    s = terms.streams(points, stop, 100.0, 100.0)
    s["planted"] = 0.1 * terms.units(points, 100.0)
    rest = sum(v for k, v in parts.items() if k != "scored-steps")
    return {k: judge.earned(rest + v, 4 * len(v)) for k, v in s.items()}


def run(smoke):
    cleared = [pay(made_up.game((200, {"boss": 1}, 0, 300, 0), (1, {}, 0, 10_000, 1), (1, {"stage": 1, "boss": 0}, 0, 0, 0)))]
    farmed = [pay(made_up.game((2000, {"boss": 1}, 0, 300, 0)))]
    fails = {k: judge.farm_fails([f[k] for f in farmed], [c[k] for c in cleared]) for k in cleared[0]}
    assert fails.pop("planted") and not any(fails.values()), fails
    rng = np.random.default_rng(0)
    assert judge.dying_passes(np.full(20, -0.4) + 0.1 * rng.random(20), rng)["pass"] and not judge.dying_passes(np.full(20, 19.0) + rng.random(20), rng)["pass"]
    return "one farm, five rewards"

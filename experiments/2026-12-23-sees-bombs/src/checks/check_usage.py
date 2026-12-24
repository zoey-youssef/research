"""The waits for a bomb of made-up players whose chance of pressing is known."""

import numpy as np
import usage

KIND = "made-up data"
WHAT = "a player who presses at random waits as long as its chance says and as its shuffled presses say, the time a bomb goes off is found, and a player who saves on purpose waits longer than its presses say"


def run(smoke):
    rng, n = np.random.default_rng(0), 60 if smoke else 200
    games = [usage.coin(rng, 0.5) for _ in range(n)]
    lock = usage.lockout(games)
    assert lock == 30, lock
    x = usage.of_games(games, lock)
    assert abs(x["wait_mean"] - 1) < 0.15 and abs(x["chance_mean"] - 1) < 0.15, x
    assert x["dropped"] == 4 * 3 * n and x["kept"] == 0
    late = []
    for _ in range(n):
        t = usage.coin(rng, 0.0)
        for start in range(0, len(t), 150):  # one press, 100 steps into each ship
            t[start + 100, 3:] = 1
            t[start + 101 : start + 150, 0] = 2
        late.append(t)
    y = usage.of_games(late, 30)
    assert y["wait_mean"] == 100 and y["over_1s"] == 1 and y["kept"] == 4 * n, y
    return "a coin flip waits %.2f steps, by its shuffled presses %.2f" % (x["wait_mean"], x["chance_mean"])

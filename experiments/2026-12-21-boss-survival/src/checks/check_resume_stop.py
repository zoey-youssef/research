"""A late start carries on the stop it was cut from."""

import numpy as np

from checks import training
from checks.training import column, fed, toy_table
from hold import reward as H
from hold import stops, versions
from scoring import game as G

KIND = "reference"
WHAT = "from any step of a made-up win, a late start pays what the whole game's reward pays from there on: the time and the scoring steps already used count, and the wait before the first observation counts and pays nothing"


def run(smoke):
    if training.skips():
        return training.SKIPPED
    from boss import cut, reward

    game, tried, inside, used_up = G.TOY, 0, 0, 0
    for seed in range(40):
        t = toy_table(seed, skill=0.75)
        won = cut.won_fight(t, game.ships)
        if won is None:
            continue
        credit, fight = won
        states = cut.stop_states(t, credit, game.fps)
        whole = reward.Counter(game)
        whole.begin(t.rows[0].tolist())
        full = fed(whole, t)
        for at in range(1, fight.end - 4, 7):
            held, moving, used = states[at]
            c = reward.Counter(game)
            c.begin(t.rows[at].tolist(), start={"held": held, "moving": moving, "used": used, "row": t.rows[at].tolist()}, frames=0)
            got = fed(c, t, at)
            for name in ("scroll", "stage", "lost", "over", "hold:still", "hold:rest", versions.SCORED, "unpaid", "clears"):
                assert np.array_equal(column(got, name), column(full[at:], name)), (seed, at, name)
            tried += 1
            inside += held is not None
            used_up += used > 0
    assert tried > 200 and inside > 50 and used_up > 20, (tried, inside, used_up)
    # Nearly all of a stop's time and pay gone, by hand: what is left is paid, and no more.
    c = reward.Counter(game)
    row = dict(zip(game.columns, t.rows[0].tolist()), boss=1, lives=2, playing=1, score=0)
    line = lambda **k: [int({**row, **k}[n]) for n in game.columns]  # noqa: E731
    limit = versions.make("hold", game.fps).limit
    c.begin(line(), start={"held": limit - 6, "moving": 0, "used": H.SCORED_MOST - 2, "row": line()}, frames=0)
    got = [c.step(line(score=100 * (k + 1)), 4) for k in range(5)]
    assert [g["hold:still"] for g in got] == [4, 2, 0, 0, 0] and [g[versions.SCORED] for g in got] == [1, 1, 0, 0, 0] and sum(g["unpaid"] for g in got) == 3
    # The stage had moved for 104 of the 120 frames that end a stop, and moves on in the wait of 8: two more steps of it do.
    move = lambda k: [v + 1 + k if n == "scroll0" else v for n, v in zip(game.columns, line(boss=0))]  # noqa: E731
    c.begin(move(-1 + 9), start={"held": 400, "moving": 104, "used": 0, "row": line(boss=0)}, frames=8)
    assert [c.step(move(10 + k), 4)["hold:rest"] for k in range(3)] == [0, limit - 400, 0]
    # A wait of 20 frames, over which the score rose: its time and its scoring step count, unpaid.
    c.begin(line(score=100), start={"held": limit - 30, "moving": 0, "used": H.SCORED_MOST - 2, "row": line()}, frames=20)
    got = [c.step(line(score=100 * (k + 2)), 4) for k in range(5)]
    assert [g["hold:still"] for g in got] == [4, 4, 2, 0, 0] and [g[versions.SCORED] for g in got] == [1, 0, 0, 0, 0]
    # The boss dies in the wait and its byte falls: the clear is still a kill's, and counts for the window.
    c.begin(line(boss=0, score=stops.KILL_POINTS), start={"held": None, "moving": 0, "used": 0, "row": line()}, frames=20)
    c.step(line(boss=0, score=stops.KILL_POINTS), 4)
    got = c.step(line(boss=0, score=stops.KILL_POINTS, stage=row["stage"] + 1), 4)
    assert (got["first_kill"], got["first_wait"], got["clears"]) == (1, 0, 1)
    return "%d late starts in made-up wins, %d inside a stop, %d with scoring steps used" % (tried, inside, used_up)


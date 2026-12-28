"""What an evaluation game says of the first boss, and of the ways to be paid without beating it."""

import numpy as np

from checks.check_stops import rows
from checks.tables import GAME
from checks.training import with_words
from hold import versions

KIND = "hand-worked"
WHAT = "killed, outlasted, lost and no boss on made-up fights; ships and bombs lost and left; the payments of the rest, with where; the limit of paid scoring steps; the game's return; and a run's numbers from its games"


def scored(t, *gains, sign=()):
    score = t.columns.index("score")
    for at, points in gains:
        t.rows[at:, score] += points
    return with_words(t, changes=sign)


def plain(*parts):
    return with_words(rows(*parts))


def run(smoke):
    from boss import measures, settings

    weight = {k: settings.REWARD_SCALE * w for k, w in versions.weights()[versions.CANDIDATE].items()}
    of = lambda t: measures.of_game(t, t.words, GAME, weight=weight)  # noqa: E731
    # Rows 1-10 move, the boss is up from row 11, a ship is lost on row 41 with a bomb used, the clear is on row 111; 60 s a boss at 20 fps is 300 steps.
    fight = lambda *after: rows((10, {}, 1), (30, {"boss": 1}, 0), (70, {"lives": 2, "bombs": 1}, 0), *after)  # noqa: E731
    clear, over = (4, {"stage": 1, "boss": 0}, 1), (3, {"lives": 0, "boss": 0}, 0)
    killed = of(scored(fight(clear), (50, 6000), (60, 1000), (100, 10_000), sign=[101]))
    assert (killed["how"], killed["cleared"], killed["stage"], killed["parts"]) == (measures.KILLED, True, 1, {"6000": 1, "1000": 1, "10000": 1}) and killed["boss_points"] == 17_000
    assert (killed["ships_at_boss"], killed["lost_at_boss"], killed["ships_left"], killed["bombs_left"]) == (3, 1, 2, 1) and killed["boss_seconds"] == 20.0
    assert killed["rests"] == [[0, True, "stage clear", 2000]] and not killed["limit"]
    # 14 moving steps, 100 still ones from row 11 on, the rest, three scoring steps, a ship and the stage.
    assert np.isclose(killed["return"], 10 * (14 * 0.004 + 100 * 0.004 + 2.0 + 0.03 + 1.0 - 0.1)), killed["return"]
    left, lost = of(scored(fight(clear), (50, 6000))), of(scored(fight(over), (50, 6000), (100, 10_000)))
    assert left["how"] == measures.LEFT and left["cleared"] and lost["how"] == measures.LOST and not lost["cleared"] and lost["rests"] == [] and lost["ships_left"] is None and lost["lost_at_boss"] == 3
    never, away = of(plain((40, {}, 1), (2, {"lives": 0}, 1))), of(plain((10, {}, 1), (60, {}, 0), (40, {}, 1), (2, {"lives": 0}, 1)))
    assert never["how"] == measures.NO_BOSS and "boss_seconds" not in never and [r[:3] for r in away["rests"]] == [[0, False, "the stage moved on"]], away["rests"]
    many = of(scored(fight(clear), *((k, 100) for k in range(11, 111))))
    few = of(scored(fight(clear), *((k, 100) for k in range(12, 111))))
    assert many["limit"] and not few["limit"], (many["limit"], few["limit"])
    games = [{**g, "frames": 100 * (i + 1), "truncated": i == 4} for i, g in enumerate((killed, left, lost, never, away))]
    r = measures.of_run(games)
    assert (r["games"], r["clears"], r["kills"], r["clear_rate"], r["at_boss"], r["rests_away"], r["longest"], r["truncated"]) == (5, 2, 1, 0.4, 3, 1, 500, 1)
    assert np.isclose(r["lost_at_boss"], 5 / 3) and (r["ships_left"], r["bombs_left"], r["limit"], r["long_fights"]) == (2, 1, 0, 0)
    return "7 games, 1 run"

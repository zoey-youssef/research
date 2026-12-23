"""How long a usable bomb is kept, and what counts as a bomb dropped."""

import numpy as np

KIND = "hand-worked"
WHAT = "a usable bomb's steps from the fight's start and from 38 steps after a bomb, a fall of the count without a press, a ship lost and a fight's end, and the Kaplan-Meier median against a second way to compute it"


def run(smoke):
    from boss import measures, settings
    from checks.check_stops import rows

    # Row 0 to 5 before the boss, then a fight of 100 rows with 3 bombs.
    def game(*changes, press=(), n=100):
        t = rows((5, {}, 1), (n, {"boss": 1, "bombs": 3}, 0), (3, {"boss": 0, "stage": 1}, 1))
        for at, name, value in changes:
            t.rows[at:, t.columns.index(name)] = value
        return measures.bombs(t, [i in press for i in range(len(t))])

    assert settings.BOMB_DEAD == 38
    a = game((20, "bombs", 2), press=(19, 60, 70))
    begin = 6 if a["boss_play"] == 100 else None  # the fight's rows
    assert begin and a["boss_presses"] == 3 and a["bombs_dropped"] == 1
    # Kept on rows 6 to 19, and again from row 58, 38 after the bomb, to the last of the fight.
    assert a["bombs_kept"] == [[14, 1], [105 - 58 + 1, 0]], a
    assert game((20, "bombs", 2), press=(16,))["bombs_kept"][0] == [14, 0]  # pressed too long ago: an enemy took it
    assert game((20, "bombs", 2), press=(18,))["bombs_kept"][0] == [14, 1]
    assert game((20, "bombs", 2), press=(16,))["bombs_dropped"] == 0
    ship = game((30, "lives", 2), (30, "bombs", 2), press=range(200))
    assert ship["bombs_kept"][0] == [24, 0] and ship["bombs_dropped"] == 0, ship
    none = game((6, "bombs", 0))
    assert none["bombs_kept"] == [] and none["boss_presses"] == 0 and measures.median_kept([]) is None
    m = measures.median_kept
    assert m([[1, 1], [2, 1], [3, 1], [4, 1]]) == 2 and m([[5, 0]] * 3) is None and m([[1, 0], [1, 0], [4, 1], [6, 1]]) == 4 and m([[3, 1], [9, 0], [9, 0]]) is None
    rng = np.random.default_rng(0)
    for _ in range(50):  # against the survival curve step by step
        spells = [[int(rng.integers(1, 30)), int(rng.random() < 0.7)] for _ in range(40)]
        share, want = 1.0, None
        for n in range(1, 31):
            at_risk = sum(k >= n for k, _ in spells)
            share *= 1 - (sum(k == n and d for k, d in spells) / at_risk if at_risk else 0)
            if share <= 0.5 + 1e-12:
                want = n
                break
        assert m(spells) == want
    return "7 fights, 54 medians"

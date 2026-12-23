"""How long a usable bomb is kept, and what counts as a bomb dropped."""

import numpy as np

KIND = "hand-worked"
WHAT = "a usable bomb's steps from the fight's start, after a bomb and after a lost ship, with a bomb dropped at once or sooner than usual counted as 0; the known waits of made-up players who press at random come back; a fall of the count without a press, a fight's end, and the Kaplan-Meier median against a second way to compute it"


def planted(share, n, seed):
    """A made-up player who presses at random where the delay after a bomb and after a lost ship varies as in the game: (the medians of its true waits, of ours, the bombs)."""
    from boss import measures
    from checks.check_stops import rows

    rng = np.random.default_rng(seed)
    t = rows((5, {}, 1), (n, {"boss": 1, "bombs": 3}, 0))
    B, S = (t.columns.index(k) for k in ("bombs", "lives"))
    bombs, lives, works, since, true, press = 3, 99, 6, None, [], rng.random(len(t)) < share
    for k in range(6, len(t)):
        if k % 150 == 0:
            if since is not None:
                true.append([k - since, 0])
            bombs, lives, works, since = 3, lives - 1, k + int(rng.integers(20, 23)), None
        elif bombs and k >= works:
            since = k if since is None else since
            if press[k]:
                true.append([k - since, 1])
                bombs, works, since = bombs - 1, k + int(np.clip(round(rng.normal(31.8, 2.3)), 26, 37)), None
        t.rows[k:, B], t.rows[k:, S] = bombs, lives
    ours = measures.bombs(t, press.tolist())
    return measures.median_kept(true), measures.median_kept(ours["bombs_kept"]), sum(d for _, d in true), ours["bombs_dropped"]


def run(smoke):
    from boss import measures, settings
    from checks.check_stops import rows

    # Row 0 to 5 before the boss, then a fight of 100 rows with 3 bombs.
    def game(*changes, press=(), n=100):
        t = rows((5, {}, 1), (n, {"boss": 1, "bombs": 3}, 0), (3, {"boss": 0, "stage": 1}, 1))
        for at, name, value in changes:
            t.rows[at:, t.columns.index(name)] = value
        return measures.bombs(t, [i in press for i in range(len(t))])

    assert (settings.BOMB_DEAD, settings.SHIP_DEAD) == (32, 20)
    a = game((20, "bombs", 2), press=(19, 60, 70))
    assert a["boss_play"] == 100 and a["boss_presses"] == 3 and a["bombs_dropped"] == 1
    # Kept on rows 6 to 19, and again from row 52, 32 after the bomb, to the last of the fight.
    assert a["bombs_kept"] == [[14, 1], [105 - 52 + 1, 0]], a
    kept = lambda *changes, press: game(*changes, press=press)["bombs_kept"]  # noqa: E731
    assert kept((20, "bombs", 2), press=(16,))[0] == [14, 0]  # pressed too long ago: an enemy took it
    assert kept((20, "bombs", 2), press=(18,))[0] == [14, 1]
    assert game((20, "bombs", 2), press=(16,))["bombs_dropped"] == 0
    # The next bomb as soon as it works, and before the usual delay is over: 0 steps each. One step later: 1.
    for at, want in ((52, 0), (47, 0), (53, 1)):
        assert kept((20, "bombs", 2), (at, "bombs", 1), press=(20, at))[1] == [want, 1], at
    # A lost ship ends the wait, takes no bomb, and its own delay isn't counted: usable from row 50, 20 after it.
    ship = game((30, "lives", 2), (30, "bombs", 2), press=range(200))
    assert ship["bombs_kept"] == [[24, 0], [105 - 50 + 1, 0]] and ship["bombs_dropped"] == 0, ship
    assert kept((30, "lives", 2), (55, "bombs", 2), press=(55,))[1] == [5, 1] and kept((30, "lives", 2), (45, "bombs", 2), press=(45,))[1] == [0, 1]
    # A ship lost while its bomb doesn't work yet says nothing.
    assert kept((20, "bombs", 2), (40, "lives", 2), press=(20,)) == [[14, 1], [105 - 60 + 1, 0]]
    # Players whose waits are known: about half of the steps, 5% (13.5 steps by chance) and 2% (34).
    said = []
    for share, near in ((0.5, 1), (0.05, 2), (0.02, 4)):
        true, ours, n, m = planted(share, 60_000, 1)
        assert n == m and abs(true - ours) <= near and abs(true - measures.kept_by_chance(share * 1000, 1000)) <= near + 1, (share, true, ours, n, m)
        said.append("%g%%: %d for %d" % (100 * share, ours, true))
    assert measures.kept_by_chance(0, 10) is None and measures.kept_by_chance(10, 10) == 0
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
    return "14 fights, 54 medians; players who press at random, our wait for the true one: %s" % ", ".join(said)

"""Where the late games start, and how the windows move back."""

import os
import tempfile

import numpy as np

KIND = "hand-worked, Monte Carlo"
WHAT = "each win's window is where plan.md says at every level; it moves on kills only, counted at its present place; lagging windows get more games; held-out wins are never used; 8 environments start late, 4 in each group; ten windows can reach the whole fight in a run's late games, and luck doesn't move them there; with the whole fight every win and point is drawn evenly and nothing moves; the reach games are where plan.md says"


def manifest(folder, lengths, held=()):
    from boss import progress, settings, starts

    points = [{"file": "f", "sha256": "", "recording": "win%02d" % i, "before_clear": float(s), "before_boss": float(s) - n + 10, "place": None} for i, n in enumerate(lengths) for s in np.arange(10, n + 0.1, 2)]
    points += [{"file": "f", "sha256": "", "recording": r, "before_clear": 15.0, "place": "0-0"} for r in held]
    progress.write_json(os.path.join(folder, starts.MANIFEST), {"points": points, "held_out": list(settings.HELD_OUT), "game": "toy"})
    return starts.Set(folder)


def windows_at():
    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 18), held=("x-1745-1",))
        assert s.wins == ["win00", "win01", "win02"] and s.last == {"win00": 10, "win01": 20, "win02": 0}
        at = lambda w, n: sorted(p["before_clear"] for p in s.choices(w, n))  # noqa: E731
        assert at("win00", 0) == [10, 12, 14, 16, 18, 20] and at("win00", 1) == [14, 16, 18, 20, 22, 24] and at("win00", 9) == [46, 48, 50, 52, 54, 56]
        assert at("win00", 10) == list(range(10, 61, 2)) and at("win01", 10) == [50, 52, 54, 56, 58, 60] and at("win02", 0) == [10, 12, 14, 16, 18]
        assert [s.reach_s("win00", n) for n in (0, 5, 10, 11)] == [20, 40, 60, 60]
        # Win 0 has half its way left and win 1 all: 1.5 and 2 to 1 for the one that is done.
        rng, levels = np.random.default_rng(0), {"win00": 5, "win01": 0, "win02": 0}
        got = [s.draw(levels, rng) for _ in range(9000)]
        share = [np.mean([p["recording"] == w for p in got]) for w in s.wins]
        assert np.allclose(share, np.array([1.5, 2, 1]) / 4.5, atol=0.02), share
        assert {p["before_clear"] for p in got if p["recording"] == "win00"} == {30, 32, 34, 36, 38, 40} and all(p["place"] is None for p in got)
        for bad in ("a-1745-0", "win00"):
            try:
                manifest(d, (60,), held=(bad,)) if bad == "win00" else rename(d, bad)
            except ValueError:
                continue
            raise AssertionError("a held-out win among the starts: %s" % bad)


def rename(folder, name):
    from boss import progress, starts

    path = os.path.join(folder, starts.MANIFEST)
    m = progress.read_json(path)
    m["points"][0]["recording"] = name
    progress.write_json(path, m)
    return starts.Set(folder)


def before_the_kill():
    """No point is cut on or after the step that pays for the kill, however long before the clear that is."""
    from boss import cut
    from checks.check_stops import rows
    from checks.tables import GAME
    from hold import stops
    from scoring import steps

    # The boss is up on rows 11 to 411, the clear is on row 411; the kill pays on row 200 or never.
    for kill in (200, None):
        t = rows((10, {}, 1), (400, {"boss": 1}, 0), (3, {"stage": 1, "boss": 0}, 1), (3, {"lives": 0}, 1))
        if kill:
            t.rows[kill:, t.columns.index("score")] = stops.KILL_POINTS
        (credit,) = steps.credits(t, GAME.ships)
        (fight,) = stops.fights(t, credit)
        tried = sorted({r for _, ts in cut.wanted(t, credit, fight, GAME.fps, None) for r in ts})
        assert tried and max(tried) == (kill - 1 if kill else fight.end - 45), (kill, tried[-3:], fight)
        assert (kill is None) or t["score"][max(tried)] == 0


def moves():
    from boss import starts

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 24))
        w = starts.Windows(s, 20)
        w.release()
        game = lambda win=1, level=1, kill=0, wait=0, late=1: w.add({"late": late, "late_win": win, "late_level": level, "first_kill": kill, "first_wait": wait, "late_open": 1})  # noqa: E731
        assert w.need == 4
        for _ in range(3):
            game(kill=1)
        for _ in range(50):
            game(wait=1)  # outlasted: neither for nor against
        other = starts.Windows(s, 20)
        for kill, wait in [(1, 0)] * 3 + [(0, 1)] * 50 + [(1, 0)]:
            other.add({"late": 1, "late_win": 1, "late_level": 1, "first_kill": kill, "first_wait": wait, "late_open": 1})
        assert other.levels["win00"] == 1
        game(kill=1, late=0), game(kill=1, level=2), game(win=2, kill=1)
        assert w.levels == {"win00": 0, "win01": 0}
        for _ in range(17):
            game()
        game(kill=1)  # the first kill is the 21st back now: 3 of the last 20
        assert w.levels["win00"] == 0
        game(kill=1)
        assert w.levels["win00"] == 0
        for _ in range(2):
            game(kill=1)
        assert w.levels == {"win00": 1, "win01": 0} and w.recent["win00"] == []
        for _ in range(9):
            game(kill=1)  # begun before the move
        assert w.levels["win00"] == 1
        for _ in range(4):
            game(level=2, kill=1)
        assert w.levels["win00"] == 2
        for _ in range(30):
            game(win=2, level=w.levels["win01"] + 1, kill=1)
        assert w.levels["win01"] == s.last["win01"] == 1  # and no further
        assert w.games["win01"] == {"games": 31, "kills": 31, "waits": 0} and w.games["win00"]["waits"] == 50
        assert w.state()["reach_s"] == {"win00": 28.0, "win01": 24.0}


def pace(lengths=(104, 115, 104, 109, 129, 132, 120, 118, 110, 110), games=6000):
    """{chance of a kill, wherever the game starts: the mean share of its way that a window has moved}."""
    from boss import settings, starts

    out = {}
    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, lengths)
        for chance in (0.02, 0.05, 0.3):
            rng, w = np.random.default_rng(1), starts.Windows(s, settings.FULL.window_games)
            for _ in range(games):
                win = s.draw(w.levels, rng)["recording"]
                w.add({"late": 1, "late_win": s.wins.index(win) + 1, "late_level": w.levels[win] + 1, "first_kill": int(rng.random() < chance), "first_wait": 0, "late_open": 1})
            out[chance] = float(np.mean([w.levels[x] / s.last[x] for x in s.wins]))
    return out


def whole_fight():
    """`whole`: an even draw over every win and every point of it, from the first game, whatever the games bring."""
    from boss import settings, starts

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (60, 100, 18))
        w = starts.Windows(s, settings.FULL.window_games, whole=True)
        assert w.levels == s.last and w.state()["moves"] == 0 and not w.released
        rng, got, n = np.random.default_rng(0), {}, 30_000
        for i in range(n):
            if i == n // 2:
                w.release()
            p = s.draw(w.levels, rng)
            key = p["recording"], p["before_clear"]
            got[key] = got.get(key, 0) + 1
            w.add({"late": 1, "late_win": s.wins.index(p["recording"]) + 1, "late_level": w.levels[p["recording"]] + 1, "first_kill": 1, "first_wait": 0, "late_open": int(w.released)})
        assert w.levels == s.last and w.state()["moves"] == 0 and sum(g["kills"] for g in w.games.values()) == n
        assert len(got) == len(s.points)
        for (win, _), k in got.items():
            want = n / 3 / len(s.by[win])
            assert abs(k - want) < 5 * np.sqrt(want), (win, k, want)
    return len(got)


def reach_places():
    """The reach games start 70 to 100 s before the clear, in the fight, evenly over the parts and the wins, at the seeds of the older games."""
    from boss import games, settings

    with tempfile.TemporaryDirectory() as d:
        s = manifest(d, (112, 118, 106))
        by = {("f%d" % i): p for i, p in enumerate(s.points)}
        for name, p in by.items():
            p["file"] = name
        got = games.places(s, settings.FULL, games.REACH)
    assert len(got) == 300 and [g["place"] for g in got[:2]] == ["P6-000", "P6-001"] and [got[k]["seed"] for k in (0, 100, 299)] == [3_007_000, 3_008_000, 3_009_099] and {g["game"] for g in got} == {"toy"}
    for i, g in enumerate(got):
        p, far = by[g["file"]], 70 + 10 * (i // 100)
        assert far <= p["before_clear"] < far + 10 and p["before_boss"] < 0 and p["recording"] == s.wins[i % 100 % 3], (g, p)
    return len(got)


def run(smoke):
    from boss import settings

    windows_at()
    moves()
    before_the_kill()
    assert [settings.late(i) for i in range(16)] == [True, False] * 8
    got = pace()
    assert got[0.02] < 0.02 and got[0.05] < 0.15 and got[0.3] > 0.99, got
    n, places = whole_fight(), reach_places()
    return "6 windows, 9 moves; the whole fight's %d points drawn evenly over 30,000 games; %d reach games;" % (n, places) + " over 6,000 late games ten windows go %.0f%%, %.0f%% and %.0f%% of their way at a kill in 2%%, 5%% and 30%% of games" % tuple(100 * got[c] for c in (0.02, 0.05, 0.3))

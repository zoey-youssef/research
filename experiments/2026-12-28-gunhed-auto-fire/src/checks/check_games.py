"""What the test games are summed up to (`boss.games`), on numbers worked out by hand, and which games are due."""

import dataclasses
import os
import tempfile
import types

import numpy as np

KIND = "hand-worked"
WHAT = "ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking, and the early stop's before all others; a snapshot that was made again is played again; the places of a game's lost ships on the way to its furthest point"


def videos(games, progress, settings):
    """The median game of each snapshot from 10M on is asked for, once; a video that fails is asked for again and stops nothing."""
    with tempfile.TemporaryDirectory() as folder:
        about = types.SimpleNamespace(backend="harness")
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, *p), scale=settings.SCALES["full-4"], spec=None)
        for run, mark, id in (("four-seed1", 5, "a"), ("four-seed1", 20, "b"), ("four-seed2", 40, "c")):
            name = "%s-%dM" % (run, mark)
            progress.write_json(ctx.path("measured", name + ".json"), {"run": run, "arm": "four", "mark": "%dM" % mark, "frames": mark * 1_000_000 + 4096, "games": 4, "snapshot_id": id, "t": mark})
            for k, far in enumerate((900, 100, 300, 300)):  # the middle: 300, of the lower seed
                progress.write_json(ctx.path("games", name, "%d.json" % (1000 + k)), {"seed": 1000 + k, "distance": far, "score": k, "frames": 8})
        asked, said = [], []

        def how(ctx, job):
            asked.append((os.path.basename(job["out"]), job["seed"], job["ended"]["distance"]))
            if len(asked) == 1:
                raise RuntimeError("broken")
            open(job["out"], "w").close()

        was, games.test_spec = games.test_spec, lambda ctx: about
        try:
            os.makedirs(ctx.path("videos"))
            for _ in range(3):
                games.film_all(ctx, log=said.append, how=how)
        finally:
            games.test_spec = was
        one, two = ("four-seed1-20M.mp4", 1002, 300), ("four-seed2-40M.mp4", 1002, 300)
        assert asked == [one, two, one] and "no video: RuntimeError: broken" in said[0], (asked, said)
        progress.write_json(ctx.path("measured", "four-seed2-20M.json"), {"run": "four-seed2", "arm": "four", "mark": "20M", "frames": 20_000_000, "games": 4, "snapshot_id": "e", "t": 2})  # its games are missing
        games.test_spec = lambda ctx: about
        try:
            games.film_all(ctx, log=said.append, how=how)
        finally:
            games.test_spec = was
        assert len(asked) == 3 and "four-seed2-20M: no video: FileNotFoundError" in said[-1], said
    return 2


def places():
    """A game of 3 ships by hand: lost at the third place, after a set-back at the second, and on new ground behind both; one that is cut off with its last ship alive; and Gunbird, which has no place."""
    from boss import strength
    from powerups import analyze
    from powerups.layout import COLUMNS
    from scoring import game as G

    def game(rows, about=G.TOY_BACK):
        base = {"playing": 1, "plays": 1, "lives": 3}
        return analyze.Game(about, np.array([[{**base, **r}.get(c, 0) for c in COLUMNS] for r in rows], float), np.zeros((0, 5), int))

    at = lambda place, lives=3, **k: {"place": 1_000_000 + place, "lives": lives, **k}  # noqa: E731
    gone = lambda place, lives: at(place, lives, plays=0)  # noqa: E731
    three = [at(0), at(4), at(8), at(8), gone(8, 2), at(0, 2), at(4, 2), gone(4, 1), at(0, 1), at(8, 1), at(12, 1), at(16, 1, boss=1), at(20, 1), gone(20, 0)]  # the place under the fight isn't new ground that counts
    g, cut = game(three), game(three[:7])
    assert strength.lost_at(g) == [8, 4, 16] and strength.way(g)[1][-1] == 16 and strength.lost_at(cut) == [8], (strength.lost_at(g), strength.way(g), strength.lost_at(cut))
    assert strength.lost_at(game([at(0)] * 3)) == [] and strength.lost_at(game(three, G.GUNBIRD)) == []
    got = strength.summary({"a": g, "b": cut, "c": game([at(0)] * 3)})["lost_at"]
    assert abs(got - (28 / 3 + 8) / 2) < 1e-9 and strength.summary({"c": game([at(0)] * 3)})["lost_at"] is None, got
    return 3


def across():
    """One Gunhed item that crosses x = 255 and leaves below y = 255, read from memory: it appears once and leaves. With the low bytes alone it would be four. The ship waits where the low bytes would put it."""
    from powerups import analyze
    from powerups.layout import COLUMNS
    from scoring import game as G

    def table(both):
        steps, items = [], []
        for t in range(60):
            m = [0] * 0x2000
            m[0xC7], m[0x1100 + 5], m[0x1250 + 5] = 2, 0x1A, 0x2B
            for low, high, v, ship in ((0x11F0, 0x1220, 240 + min(t, 30), 14), (0x1160, 0x1190, 200 + 2 * min(t, 40), 24)):
                m[low + 5], m[high + 5], m[low] = v & 255, v >> 8 if both else 0, ship
            if t < 41:
                items += [(t, *it) for it in G.GUNHED.items.table(m)]
            x, y = G.GUNHED.items.ship(m)
            steps.append([{"playing": 1, "plays": 1, "lives": 3, "x": x, "y": y}.get(c, 0) for c in COLUMNS])
        return [i.how for i in analyze.Game(G.GUNHED, np.array(steps, float), np.array(items)).items]

    assert table(True) == ["left"] and table(False) == ["left", "left", "picked"], (table(True), table(False))


def run(smoke):
    from boss import games, meters, progress, settings

    def game(ships, minutes, **k):
        return {"terms": {**dict.fromkeys((*meters.NAMES, "clears", "over", "scroll", "scroll_again"), 0), "frames_before": minutes * 3600, "frames_stage1": minutes * 3600, "ships_before": ships, "ships_stage1": ships, "presses_before": 120 * minutes, "bombs_used": 1, "ship_frames:own:%d:before" % ships: 60}, "distance": 100, "score": 0, "return": 0.0, "stage": 0, "truncated": False, **k}

    across()
    # 3 ships in 1 minute and 3 in 5: 1 a minute over all the time, not the games' mean of 1.8.
    got = games.summary([game(3, 1), game(3, 5)], 60)
    assert got["ships_per_min"] == got["stage1_ships_per_min"] == got["by"]["before"]["ships_per_min"] == 1 and got["presses_per_s"]["before"] == 2 and got["bombs_per_game"] == 1, got
    assert got["by"]["at"]["ships_per_min"] is None and got["by"]["stage2"]["ships_per_min"] is None and got["ships"] == 6 and got["minutes_in_play"] == 6 and got["lives"] == {"before": {"3": {"frames": 120, "lost": 0}}}, got

    # The mini-boss: one of three games comes there and hides until it is cut off, one gets past it.
    at = lambda **k: {"terms": {**game(1, 1)["terms"], **k}}  # noqa: E731
    got = games.summary([game(1, 1), {**game(1, 1), **at(minis_reached=1, frames_mini=1800), "truncated": True, "distance": 400}, {**game(1, 1), **at(minis_reached=1, minis_passed=1, bosses_reached=1, frames_mini=360, scroll_again=30), "distance": 1000}], 60)
    assert (got["reached_mini"], got["past_mini"], got["truncated"], got["share_mini"], got["distance"], got["distance_median"], got["distance_again"]) == (2, 1, 1, 0.2, 500, 400, 10), got

    # Area 1's boss: one game stands at it, one gets past it, one never comes there.
    got = games.summary([game(1, 1), {**game(1, 1), **at(bosses_reached=1)}, {**game(1, 1), **at(bosses_reached=2), "stage": 1}], 60)
    assert (got["reached_boss"], got["past_stage1"]) == (2, 1), got

    M = 1_000_000
    full = settings.SCALES["full-4"]
    assert [full.tested("four-seed1", k * M) for k in (9, 11, 21)] == [[], ["10M"], ["10M", "20M"]] and settings.mark_name(full.stop) == "20M"
    full = dataclasses.replace(full, runs=settings.agents(4, 2), early=tuple(k * 10 * M for k in range(1, 8)), tests=(10 * M, 20 * M, 40 * M))
    assert full.tested("four-seed1", 41 * M) == ["10M", "20M", "40M"] and full.tested("four-seed2", 19 * M) == ["10M"] and full.tested("four-seed2", None) == [] and settings.SCALES["full-2"].names == ["two-seed%d" % k for k in range(1, settings.AGENTS + 1)]
    with tempfile.TemporaryDirectory() as folder:
        of = types.SimpleNamespace(scale=full, runs={settings.run_name(*r): r for r in full.runs}, run_dir=lambda n: os.path.join(folder, "mine", "runs", n), d={})
        for run, mark in (("four-seed1", "20M"), ("four-seed1", "10M"), ("four-seed2", "10M"), ("four-seed2", "15M")):
            rd = os.path.join(of.run_dir(run), "snapshots")
            progress.write_json(os.path.join(rd, mark + ".json"), {"file": mark + ".pt", "snapshot_id": run + mark, "frames": int(mark[:-1]) * M + 4096})
            open(os.path.join(rd, mark + ".pt"), "w").close()
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, "games", *p))
        due = lambda *a: [games.name_of(run, mark, kind) for kind, run, mark, _, _ in games.waiting(ctx, of, *a)]  # noqa: E731
        normal = ["four-seed1-10M", "four-seed2-10M", "four-seed1-20M"]
        of.d["held"] = "10M"
        assert due() == normal + ["four-seed1-10M-held", "four-seed2-10M-held"], due()
        of.d["held"] = None
        assert due() == normal and due("20M") == normal + ["four-seed1-20M-shuffled", "four-seed1-20M-displaced"], due("20M")
        progress.write_json(ctx.path("measured", "four-seed1-10M.json"), {"snapshot_id": "four-seed110M"})
        progress.write_json(ctx.path("measured", "four-seed2-10M.json"), {"snapshot_id": "an older one"})
        assert due() == normal[1:], due()
        # Agents that train after the first two: the games that the early stop is read from go before the later agents' first ones, which came due before them.
        of.scale = dataclasses.replace(full, runs=settings.agents(4, 4))
        of.runs = {settings.run_name(*r): r for r in of.scale.runs}
        for run, mark in (("four-seed3", "10M"), ("four-seed4", "10M"), ("four-seed3", "20M"), ("four-seed2", "20M")):
            rd = os.path.join(of.run_dir(run), "snapshots")
            progress.write_json(os.path.join(rd, mark + ".json"), {"file": mark + ".pt", "snapshot_id": run + mark, "frames": int(mark[:-1]) * M + 4096})
            open(os.path.join(rd, mark + ".pt"), "w").close()
        assert due() == ["four-seed1-20M", "four-seed2-20M", "four-seed2-10M", "four-seed3-10M", "four-seed4-10M", "four-seed3-20M"], due()
        assert games.stop_reads(full) == [], "two agents have nobody after them"
    n = videos(games, progress, settings)
    lost = places()
    assert games.number(None) == "none"
    return "the sums, 3 snapshots in order, and without looking only when asked for, %d videos, the places of %d lost ships" % (n, lost)

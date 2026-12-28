"""The plan's marks (`boss.reading`), the numbers they are read from (`boss.strength`), and the way of a stop from the test games to the scheduler."""

import os
import tempfile
import types

import numpy as np

KIND = "hand-worked, planted fault"
WHAT = "the 20M rule stops a planted bad arm and one without effect, and lets a good one go on; the 40M reading on each side of each mark; an arm is read only once both its agents and both controls are there; a stop is written for the PC and the scheduler ends that arm's runs and no others, also from a torn file; the shot's level, the power-ups taken and the ships' lives on a made-up trace"

M = 1_000_000


def found(level, share=0.5, *, distance=2100, ships=1.4):
    return {"distance": distance, "stage1_ships_per_min": ships, "strength": {"level_before": level, "share_taken": share}}


def marks():
    from boss import reading as r

    control = [found(0.9, 0.7, distance=2200, ships=1.3), found(0.4, 0.4, distance=2100, ships=1.5)]
    stop = lambda a, b: r.early([a, b], control)["stop"]  # noqa: E731
    assert stop(found(0.2), found(0.5)) and stop(found(0.9), found(0.1)), "an arm that isn't above the better control goes on"
    assert not stop(found(0.91), found(0.1)) and not stop(found(2.0), found(1.8)), "an arm above it is stopped"
    assert stop(found(2.0, distance=1749), found(2.0, distance=1700)) and not stop(found(2.0, distance=1749), found(2.0, distance=1750)), "bad play"
    assert stop(found(None), found(0.0)), "an agent that never plays before the boss"
    good = lambda **k: found(1.25, 0.8, **k)  # noqa: E731
    cases = [
        ((good(), good()), r.PASS), ((good(), found(1.15, 0.8)), r.PROMISING), ((good(), found(1.25, 0.7)), r.PROMISING), ((good(), found(0.9, 0.8)), r.NONE), ((good(ships=1.55), found(1.15, 0.8, ships=1.55)), r.NONE), ((good(ships=1.5), good(ships=1.5)), r.PASS), ((good(ships=1.55), good(ships=1.55)), r.COSTLY),
        ((good(distance=2000), good(distance=2200)), r.PASS), ((good(distance=2000), good(distance=2190)), r.COSTLY), ((found(1.0, 0.8, distance=1000), good()), r.NONE),
    ]
    for arm, want in cases:
        assert r.late(list(arm), control)["reading"] == want, (arm, want, r.late(list(arm), control))
    # Low controls, as those at 2 frames: the bars don't go below the 4-frame ones.
    low = [found(0.3, 0.5, distance=1800), found(0.1, 0.4, distance=2000)]
    for x, distance, want in ((1.18, 2021, r.PASS), (1.17, 2021, r.PROMISING), (1.18, 2020, r.PROMISING), (1.18, 1799, r.COSTLY), (0.65, 2021, r.PROMISING), (0.65, 1800, r.PROMISING), (0.65, 1799, r.NONE), (0.3, 2021, r.NONE)):
        arm = [found(x, 0.8, distance=distance)] * 2
        assert r.late(arm, low)["reading"] == want, (x, distance, r.late(arm, low))
    for a, c in (([good()], control), ([good(), good()], control[:1])):
        try:
            r.early(a, c)
        except ValueError:
            continue
        raise AssertionError("read without two agents of each")
    return len(cases) + 14


def way():
    """Summaries on disk -> `games.settle` -> drops/ -> `Scheduler.goal`."""
    from boss import course, games, progress, scheduler, settings

    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731
        ctx, said = types.SimpleNamespace(path=at, scale=settings.SCALES["full-4"]), []

        def put(run, mark, level, distance=2100):
            arm, seed = run.rsplit("-seed", 1)
            f = found(level, distance=distance)
            f["strength"].update(level_entrance=1.0, level_at=None, ps={"before": {"taken": 1, "appeared": 2}})
            progress.write_json(at("measured", "%s-%s.json" % (run, mark)), {**f, "t": len(said), "run": run, "arm": arm, "seed": int(seed), "mark": mark, "frames": int(mark[:-1]) * M, "snapshot_id": run + mark, "games": 100, "ships_per_min": 1.4, "past_stage1": 0, "bombs_per_game": 6.0})
            games.settle(ctx, said.append)

        put("four-seed1", "20M", 0.9)
        put("levels4-seed1", "20M", 0.2)
        put("levels4-seed2", "20M", 0.3)
        assert not os.path.exists(at("read")) and not os.path.exists(at("drops")), "read without both controls"
        put("four-seed2", "20M", 0.4)
        put("points4-seed1", "20M", 1.0)
        put("points4-seed2", "20M", 0.1)
        assert os.listdir(at("drops")) == ["levels4.json"] and sorted(os.listdir(at("read"))) == ["levels4-20M.json", "points4-20M.json"], os.listdir(at("read"))
        for run, level in (("four-seed1", 0.9), ("four-seed2", 0.5), ("points4-seed1", 1.3), ("points4-seed2", 0.1)):
            put(run, "40M", level)
        assert progress.read_json(at("read", "points4-40M.json"))["reading"] == "no pass" and os.listdir(at("drops")) == ["levels4.json"], "only the first mark stops an arm"
        told = progress.read_jsonl(at("told.jsonl"))
        games.settle(ctx, said.append)
        assert len(told) == 10 + 3 == len(progress.read_jsonl(at("told.jsonl"))) and sum("it stops here" in x["text"] for x in told) == 1 and sum("neither is a finding" in x["text"] for x in told) == 1, [x["text"] for x in told]

        # The scheduler: the runs of the dropped arm are at their end, wherever they are; the next arm gets their places.
        runs = {settings.run_name(*r): r for r in settings.SCALES["full-4"].runs}
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, s.leaving, s.log = types.SimpleNamespace(state=folder, path=at, scale=settings.SCALES["full-4"], runs=runs, run_dir=lambda n: at("runs", n)), set(), said.append
        s.trainers = types.SimpleNamespace(running={})
        frames = {"levels4-seed1": 23 * M, "levels4-seed2": 22 * M}
        for n in runs:
            progress.write_json(at("runs", n, "checkpoint.json"), {"frames": frames.get(n, 0)})
        drop = progress.read_json(at("drops", "levels4.json"))
        turns = lambda: [(n, u // M) for n, u in s.next_up()]  # noqa: E731
        rest = [("points4-seed1", 40), ("points4-seed2", 40), ("free4-seed1", 40), ("free4-seed2", 40)]
        assert turns() == rest, turns()
        s.trainers.running = {n: {"rd": at("runs", n)} for n in ("levels4-seed1", "points4-seed1")}
        s.drop()
        s.drop()
        assert os.path.exists(at("runs", "levels4-seed1", "stop")) and not os.path.exists(at("runs", "points4-seed1", "stop")) and s.leaving == {"levels4-seed1"}, s.leaving
        s.trainers.running = {}
        both = [("levels4-seed1", 40), ("levels4-seed2", 40)]
        for text in ("", '{"arm": "levels4", "st', '{"arm": "points4", "stop": true}', '{"arm": "levels4", "stop": false}'):  # half written, another arm's, no stop
            with open(at("drops", "levels4.json"), "w") as f:
                f.write(text)
            assert turns() == both + rest, (text, turns())
        progress.write_json(at("drops", "levels4.json"), drop)
        assert turns() == rest
        progress.write_json(at(course.FILE), {"changes": [], "until": {"levels4-seed1": 80 * M}})  # Zoey wants it to go on all the same
        assert turns()[0] == ("levels4-seed1", 80) or ("levels4-seed1", 80) in turns(), turns()
        assert ("levels4-seed2", 40) not in turns()


def numbers():
    """A game of 60 rows: a ship that picks up a P, is lost before the boss, a second one that is lost at it, a third that lives on."""
    from boss import env, settings, strength, trace

    from powerups.layout import COLUMNS, P

    rows = []

    def add(n, **k):
        for _ in range(n):
            now = {**dict.fromkeys(COLUMNS, 0), "playing": 1, "state": 17, "lives": 3, "x": 100, "y": 100, **k}
            rows.append([now[c] for c in COLUMNS])

    add(10)
    add(10, power=1)
    add(5, power=1, state=1)
    add(5, lives=2, state=65)
    add(10, lives=2)
    add(10, lives=2, boss=1)
    add(5, lives=2, boss=1, state=1)
    add(5, lives=1, boss=1, state=65)
    add(10, lives=1, boss=1)
    items = [(t, 0, P, 100, 100) for t in range(4, 10)] + [(t, 1, P, 2, 200) for t in range(3, 18)]
    with tempfile.TemporaryDirectory() as folder:
        t = trace.Trace("toy")
        t.rows, t.items, t.parts = rows, items, [[0] * len(trace.PARTS)] * len(rows)
        t.save(os.path.join(folder, "1000.npz"))
        games = strength.load(folder)
        got = strength.summary(games)
        ships = strength.ships(games["1000"])
        # The same game with a stronger shot from row 0 on, and a longer first ship.
        for name, n in (("same", 0), ("strong", 2)):
            u = trace.Trace("toy")
            u.rows, u.items, u.parts = [list(r) for r in rows], [], t.parts
            for k, r in enumerate(u.rows):
                r[COLUMNS.index("reward")], r[COLUMNS.index("value")], r[COLUMNS.index("changed")] = n, 5.0 + n, int(k == 0)
            u.save(os.path.join(folder, name, "1000.npz"))
        pair = strength.paired(*(strength.load(os.path.join(folder, n)) for n in ("same", "strong")))
    # Bombs: the button is held on every third row. The first ship drops one of its two bombs after 6 rows, the second keeps its one until it is lost, the third begins without one.
    from powerups import analyze

    def pressing(held, left, rows):
        made = np.array(rows, float)
        made[:, COLUMNS.index("action")], made[:, COLUMNS.index("bombs")] = held, left
        return strength.bombs([analyze.Game("x", made, np.zeros((0, 5), int), 0, len(rows))])

    left = [2] * 6 + [1] * 14 + [0] * 10 + [1] * 20 + [0] * 20
    used = pressing([2 | k % 2 if k % 3 == 0 else k % 2 for k in range(len(rows))], left, rows)
    by = {"usable": [*range(1, 7), *range(31, 50)], "waiting": range(7, 20), "none": range(61, 70)}  # the first row of a ship has no row in play before it
    assert used["rows"] == {k: len(x) for k, x in by.items()} and all(abs(used["pressed_" + k] - np.mean([t % 3 == 0 for t in x])) < 1e-12 for k, x in by.items()), used
    assert (used["first_bombs"], used["first_used"]) == (2, 1) and used["first_kept_s"] == round(6 / analyze.SECOND, 3), used
    # One ship: its first bomb goes off before its first row ends, the next can from row 2 + REST on.
    one, off = [[{**dict.fromkeys(COLUMNS, 0), "playing": 1, "state": 65 if k < 2 else 17, "lives": 3}[c] for c in COLUMNS] for k in range(50)], 2 + strength.REST
    used = pressing([2 if k < off else 0 for k in range(50)], [2] * 2 + [1] * 48, one)
    assert (used["pressed_usable"], used["pressed_waiting"], used["pressed_none"]) == (0, 1, None) and used["rows"] == {"usable": 50 - off, "waiting": off - 3, "none": 0}, used
    assert (used["first_bombs"], used["first_used"], used["first_kept_s"]) == (1, 1, 0), used
    assert strength.median([(5, True), (1, False), (9, True)]) == 5 and strength.median([(5, True), (6, False), (7, False)]) is None and strength.median([(3, True)] * 3 + [(9, True)] * 2) == 3 and strength.median([]) is None
    toy = env.Spec.of("toy", settings.TOY_PROTOCOL)
    assert np.array_equal(env.holds(toy, settings.BOMB_SLOT), np.arange(len(env.allowed(toy))) & strength.BOMB > 0)
    assert abs(got["level_before"] - 10 / 30) < 1e-9 and got["level_at"] == 0 and got["level_entrance"] == 0 and got["ps"]["before"] == {"appeared": 2, "taken": 1, "left": 1} and got["share_taken"] == 0.5, got
    assert [(s["from"], s["to"], s["lost"], s["levels"], s["picked"]) for s in ships] == [(0, 19, "before", [[0, 0], [10, 1]], 1), (30, 49, "at", [[0, 0]], 0), (60, 69, None, [[0, 0]], 0)], ships
    want = 2 * (1 - 0.999**69) / 0.001
    assert abs(pair["reward"]["difference"] - want) < 1e-2 and pair["critic_1s"]["difference"] == 2 and pair["first_ship_s"]["difference"] == 0, (pair, want)
    lives = strength.lives({"ship_frames:own:0:before": 80, "ship_lost:own:0:before": 1, "ship_frames:given:3:at": 40, "lost": 9})
    assert lives == {"before": {"0": {"frames": 80, "lost": 1}}, "given, at": {"3": {"frames": 40, "lost": 0}}}, lives
    assert np.isclose(strength.GAMMA, 0.999)


def run(smoke):
    n = marks()
    way()
    numbers()
    return "%d cases of the marks, a stop on its way, a made-up trace" % n

"""The plan's marks (`boss.reading`), the numbers they are read from (`boss.strength`), and the way of a stop from the test games to the scheduler."""

import dataclasses
import os
import tempfile
import types

import numpy as np

KIND = "hand-worked, planted fault"
WHAT = "the 20M rule stops random play and lets one good agent go on; every reading on both sides of its marks, the still ship's among them; hiding, in the test games and in training; a pair is read only once both agents and both of their versions that don't look are there; a stop reaches the scheduler, and only the stopped pair ends; levels, power-ups, ships and bombs of a made-up trace as counted by hand"

M = 1_000_000


def found(distance, *, past=0, reached=0, share=0.05, cut=0, games=100):
    return {"games": games, "distance": distance, "past_mini": past, "reached_mini": reached, "share_mini": share, "truncated": cut}


def marks():
    from boss import reading as r

    stop = lambda a, b, every=4: r.early([found(a), found(b)], every)["stop"]  # noqa: E731
    assert stop(2452, 2359) and stop(2999.9, 100) and not stop(2999, 3000) and not stop(3250, 3250), "the 20M stop at 4 frames"
    assert stop(3047, 3047, 2) and stop(3599, 3599, 2) and not stop(3600, 0, 2), "the 20M stop at 2 frames"
    # (each agent, the best new ground of its two versions that don't look), the reading.
    x = found
    cases = [
        ((x(9000, past=10), 8900), (x(8000, past=30), 7900), r.GETS_PAST), ((x(9000, past=10), 8000), (x(8000, past=9), 7000), r.SEES), ((x(3000), 2500), (x(5000), 4500), r.SEES), ((x(3000), 2501), (x(5000), 4500), r.MIXED),
        ((x(3000), 2501), (x(7297), 7297), r.BETTER), ((x(2999), 100), (x(2000), 2000), r.NONE), ((x(2999), 100), (x(3000), 100), r.MIXED), ((x(9000, past=10), 8900), (x(2000), 2000), r.MIXED),
    ]
    for (a, m), (b, n), want in cases:
        got = r.late([a, b], [[found(m), found(m - 50)], [found(n - 50), found(n)]], 4)
        assert got["reading"] == want, (a, b, want, got)
    # The still ship: only the mark for random play. Its two versions that don't look do what it does.
    still = r.late([x(7297, reached=74, share=0.07)] * 2, [[found(7297)] * 2] * 2, 4)
    assert still["reading"] == r.BETTER and not any(still["hides"] + still["under_still"]) and r.late([x(7296)] * 2, [[found(100)] * 2] * 2, 4)["under_still"] == [True, True], still
    for k, want in ((dict(reached=50, share=0.34), True), (dict(reached=50, cut=10), True), (dict(reached=49, share=0.9), False), (dict(reached=90, share=0.33, cut=9), False), (dict(reached=90, past=10, share=0.9), False), (dict(reached=25, share=0.9, games=50), True)):
        assert r.hides(found(7800, **k)) == want, k
    for bad in (lambda: r.early([found(1)], 4), lambda: r.early([found(1), None], 4), lambda: r.late([found(1)] * 2, [[found(1)], [found(1)] * 2], 4)):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("read without two agents and both of their versions that don't look")
    # The alarm in training: over the last 2M frames only.
    feed = lambda *shares: [{"frames": (k + 1) * 500_000, "counted": {"frames_before": 1000 * (1 - s), "frames_at": 1000 * s, "frames_mini": 1000 * s}} for k, s in enumerate(shares)]  # noqa: E731
    assert r.share_at_mini(feed(1, 1, 1)) is None and abs(r.share_at_mini(feed(1, 1, 0, 0, 0.5, 0.5)) - 0.25) < 1e-9 and abs(r.share_at_mini(feed(0, 0, 0.4, 0.4, 0.4, 0.4)) - 0.4) < 1e-9
    return len(cases) + 20


def way():
    """Summaries on disk -> `games.settle` -> drops/ -> `Scheduler.next_up`."""
    from boss import course, games, progress, scheduler, settings

    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731
        both = dataclasses.replace(settings.FULL, runs=settings.pair(4) + settings.pair(2))
        ctx, said = types.SimpleNamespace(path=at, scale=both), []

        def put(run, mark, distance, kind="measured", snapshot=None):
            arm, seed = run.rsplit("-seed", 1)
            more = {"strength": {"level_before": 1.0, "ps": {"before": {"taken": 1, "appeared": 2}}}, "ships_per_min": 2.0, "bombs_per_game": 1.0}
            progress.write_json(at(kind, "%s-%s.json" % (run, mark)), {**found(distance), **more, "t": len(said), "run": run, "arm": arm, "seed": int(seed), "mark": mark, "frames": int(mark[:-1]) * M, "snapshot_id": snapshot or run + mark})
            games.settle(ctx, said.append)

        put("four-seed1", "10M", 100)
        put("four-seed2", "10M", 100)
        put("four-seed1", "20M", 2400)
        assert not os.path.exists(at("stop")) and not os.path.exists(at("drops")), "read at another mark, or without both agents"
        put("four-seed2", "20M", 2500)
        put("two-seed1", "20M", 3700)
        put("two-seed2", "20M", 3000)
        assert os.listdir(at("drops")) == ["four.json"] and sorted(os.listdir(at("stop"))) == ["four.json", "two.json"] and not os.path.exists(at("read")), os.listdir(at("stop"))
        for run in ("two-seed1", "two-seed2"):
            put(run, "40M", 5000)
            put(run, "40M", 4000, "shuffled")
            put(run, "40M", 4100, "displaced", None if run == "two-seed1" else "of an older snapshot")
        assert not os.path.exists(at("read")), "read with the games of another snapshot"
        put("two-seed2", "40M", 4100, "displaced")
        got = progress.read_json(at("read", "two-40M.json"))
        assert got["reading"] == "plays by what it sees" and got["decides"] and os.listdir(at("drops")) == ["four.json"], got
        told = progress.read_jsonl(at("told.jsonl"))
        games.settle(ctx, said.append)
        assert len(told) == 8 + 2 + 1 == len(progress.read_jsonl(at("told.jsonl"))) and sum("it stops here" in x["text"] for x in told) == 1 and sum("not a finding" in x["text"] for x in told) == 1, told

        # The scheduler: the runs of the dropped pair are at their end, wherever they are; the next pair gets their places.
        runs = {settings.run_name(*r): r for r in both.runs}
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, s.leaving, s.log = types.SimpleNamespace(state=folder, path=at, scale=both, runs=runs, run_dir=lambda n: at("runs", n)), set(), said.append
        s.trainers = types.SimpleNamespace(running={})
        frames = {"four-seed1": 23 * M, "four-seed2": 22 * M}
        for n in runs:
            progress.write_json(at("runs", n, "checkpoint.json"), {"frames": frames.get(n, 0)})
        drop = progress.read_json(at("drops", "four.json"))
        turns = lambda: [(n, u // M) for n, u in s.next_up()]  # noqa: E731
        rest = [("two-seed1", 40), ("two-seed2", 40)]
        assert turns() == rest, turns()
        s.trainers.running = {n: {"rd": at("runs", n)} for n in ("four-seed1", "two-seed1")}
        s.drop()
        s.drop()
        assert os.path.exists(at("runs", "four-seed1", "stop")) and not os.path.exists(at("runs", "two-seed1", "stop")) and s.leaving == {"four-seed1"}, s.leaving
        s.trainers.running = {}
        pair = [("four-seed1", 40), ("four-seed2", 40)]
        for text in ("", '{"arm": "four", "st', '{"arm": "two", "stop": true}', '{"arm": "four", "stop": false}'):  # half written, another pair's, no stop
            with open(at("drops", "four.json"), "w") as f:
                f.write(text)
            assert turns() == pair + rest, (text, turns())
        progress.write_json(at("drops", "four.json"), drop)
        assert turns() == rest
        progress.write_json(at(course.FILE), {"changes": [], "until": {"four-seed1": 80 * M}})  # Zoey wants it to go on all the same
        assert ("four-seed1", 80) in turns() and ("four-seed2", 40) not in turns(), turns()


def numbers():
    """A game of 80 rows: a ship that picks up a P, is lost before the mini-boss, a second one that is lost at it and set back, a third that gets past it."""
    from boss import strength, trace
    from scoring import game as G

    from powerups import analyze
    from powerups.layout import COLUMNS

    P, rows, about = 0x3551C, [], G.TOY_BACK

    def add(n, **k):
        for _ in range(n):
            now = {**dict.fromkeys(COLUMNS, 0), "playing": 1, "plays": 1, "lives": 3, "x": 100, "y": 100, "place": 1_000_100, **k}
            rows.append([now[c] for c in COLUMNS])

    mini = dict(boss=1, place=1_000_480)
    add(10)
    add(10, power=1)
    add(5, power=1, plays=0)
    add(5, lives=2, plays=0)
    add(10, lives=2)
    add(10, lives=2, **mini)
    add(5, lives=2, plays=0, **mini)
    add(5, lives=1, plays=0)
    add(5, lives=1, power=3)
    add(5, lives=1, power=3, **mini)
    add(10, lives=1, power=5, place=1_000_500)
    items = [(t, 0, P, 100, 100) for t in range(4, 10)] + [(t, 1, P, 2, 200) for t in range(3, 18)] + [(t, 0, 99, 100, 100) for t in range(12, 15)]
    with tempfile.TemporaryDirectory() as folder:
        t = trace.Trace(about)
        t.rows, t.items, t.decisions = rows, items, [1, 2, 3]
        t.save(os.path.join(folder, "1000.npz"))
        games = strength.load(folder, about)
        got, ships = strength.summary(games), strength.ships(games["1000"])

    def pressing(held, left, rows):
        made = np.array(rows, float)
        made[:, COLUMNS.index("action")], made[:, COLUMNS.index("bombs")] = held, left
        return strength.bombs([analyze.Game(about, made, np.zeros((0, 5), int))])

    g = games["1000"]
    assert (g.entrance, g.end, g.n) == (40, 70, 80), (g.entrance, g.end)
    assert abs(got["level_before"] - 10 / 30) < 1e-9 and abs(got["level_at"] - 30 / 20) < 1e-9 and got["level_entrance"] == 0 and got["ps"]["before"] == {"appeared": 2, "taken": 1, "left": 1} and got["share_taken"] == 0.5, got
    assert [(s["from"], s["to"], s["lost"], s["levels"], s["picked"]) for s in ships] == [(0, 19, "before", [[0, 0], [10, 1]], 1), (30, 49, "at", [[0, 0]], 0), (60, 79, None, [[0, 3], [10, 5]], 0)], ships
    # Bombs: the button is held on every third row. The first ship drops one of its two bombs after 6 rows, the second keeps its one until it is lost, the third begins without one.
    left = [2] * 6 + [1] * 14 + [0] * 10 + [1] * 20 + [0] * 30
    used = pressing([2 | k % 2 if k % 3 == 0 else k % 2 for k in range(len(rows))], left, rows)
    by = {"usable": [*range(1, 7), *range(31, 50)], "waiting": range(7, 20), "none": range(61, 80)}  # the first row of a ship has no row in play before it
    assert used["rows"] == {k: len(x) for k, x in by.items()} and all(abs(used["pressed_" + k] - np.mean([t % 3 == 0 for t in x])) < 1e-12 for k, x in by.items()), used
    assert (used["first_bombs"], used["first_used"]) == (2, 1) and used["first_kept_s"] == round(6 / (about.fps / 4), 3), used
    # One ship: its first bomb goes off before its first row ends, the next can from row 2 + `bomb_rest` on.
    one, off = [[{**dict.fromkeys(COLUMNS, 0), "playing": 1, "plays": int(k >= 2), "lives": 3}[c] for c in COLUMNS] for k in range(50)], 2 + about.bomb_rest
    used = pressing([2 if k < off else 0 for k in range(50)], [2] * 2 + [1] * 48, one)
    assert (used["pressed_usable"], used["pressed_waiting"], used["pressed_none"]) == (0, 1, None) and used["rows"] == {"usable": 50 - off, "waiting": off - 3, "none": 0}, used
    assert (used["first_bombs"], used["first_used"], used["first_kept_s"]) == (1, 1, 0), used
    assert strength.median([(5, True), (1, False), (9, True)]) == 5 and strength.median([(5, True), (6, False), (7, False)]) is None and strength.median([(3, True)] * 3 + [(9, True)] * 2) == 3
    terms = {"ship_frames:own:0:before": 80, "ship_lost:own:0:before": 1, "ship_frames:own:3:at": 40, "lost": 9, "weapon_frames:2:3": 12}
    assert strength.lives(terms) == {"before": {"0": {"frames": 80, "lost": 1}}, "at": {"3": {"frames": 40, "lost": 0}}} and strength.weapons(terms) == {"2": {"3": 12}}


def run(smoke):
    n = marks()
    way()
    numbers()
    return "%d cases of the marks, a stop on its way, a made-up trace" % n

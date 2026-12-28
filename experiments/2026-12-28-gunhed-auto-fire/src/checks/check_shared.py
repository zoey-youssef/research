"""This experiment's readings (`boss.shared`) by hand: the marks of both designs, what is told beside them, parking, the early stop; and the setting that holds the shot. Also the buttons, the turn for the test
games, and the time log of two games, as 2026-12-28-second-game had them: that code is still here."""


import dataclasses
import os
import shutil
import tempfile
import threading
import time
import types

KIND = "hand-worked, planted fault"
WHAT = "the marks of both designs on both sides, for the mean and for each agent; the ship that never moves; parking on made-up traces, wrapped places, and a ship that sits in a corner; the early stop on both sides, from the first two agents alone, and what it writes; the runs of a stopped plan are over; test games of another setting, game or training, or with the shot let go once, are never read; an end without marks doesn't begin; with the shot held only the actions with it are allowed, with every direction and bomb, and the first weights are the same; one turn for all test games; the two buttons, for runs that train, one group that is queued and the speed test; two games in the time log"

M = 1_000_000


def swapped(f):
    from boss import shared

    try:
        f()
    except shared.Swapped:
        return True
    return False


def refused(f):
    try:
        f()
    except ValueError:
        return True
    return False


class Card:
    """Events on a card that does one thing after another: a launch takes as long as `busy` was told."""

    def __init__(self):
        self.t = 0.0

    def busy(self, ms):
        self.t += ms

    def event(self):
        card = self

        class Event:
            def record(self):
                self.at = card.t

            def elapsed_time(self, other):
                return other.at - self.at

            def query(self):
                return True

            def synchronize(self):
                pass

        return Event()


def timed():
    """Each game's gradient in the time log, on a made-up card: 10 and 30 ms and 5 for the step, of 16 minibatches; the update's own phase and epochs stay whole."""
    from boss import phases, stage

    card, rows = Card(), []
    times = phases.Parted("cpu", new_event=card.event)
    times.write = rows.append
    for it in range(1, 6):
        times.begin(iteration=it)
        with times.gpu("measuring"):
            card.busy(8 if it % 2 else 0)
        with times.span("update"), times.gpu("update"):
            for k in range(16):
                times.minibatch(k, 16)
                for name, ms in (("game 0", 10), ("game 1", 30), ("step", 5)):
                    card.busy(ms)
                    times.split(name)
                if k % 4 == 3:
                    times.lap()
    times.finish(cut=False)
    want = {"game 0": 0.16, "game 1": 0.48, "step": 0.08}
    assert len(rows) == 5 and all(abs(r["update_parts"][k] - v) < 1e-9 for r in rows for k, v in want.items()), rows[0]
    assert all(abs(r["gpu"]["update"] - 0.72) < 1e-9 and len(r["gpu"]["epochs"]) == 4 and abs(r["gpu"]["idle"]) < 1e-9 for r in rows), rows[0]
    got = stage.update_ms(rows)
    assert (got["update"], got["game 0"], got["game 1"], got["step"], got["measuring"]) == (720, 160, 480, 80, 4.8) and stage.update_ms([{"wall_s": 1}]) == {}, got
    off = phases.Parted("cpu")  # no card: nothing is timed, nothing breaks
    off.begin(iteration=1)
    off.minibatch(0, 16)
    off.split("step")
    off.finish(cut=False)
    assert "update_parts" not in off.last


def measured():
    """At the training's size, 8 environments a game and 128 steps: the measuring takes all of them, in two halves that share none. The places taken before, every second decision, left out half."""
    import torch
    from boss import learner

    for of in (torch.arange(128 * 16).reshape(128, 16)[:, on].reshape(-1) for on in (slice(0, 8), slice(8, 16))):
        envs = lambda at: set((at % 16).tolist())  # noqa: E731
        halves, whole = [learner.spread(of, 8, 256, k) for k in (0, 1)], learner.spread(of, 8, 512)
        assert [len(x) for x in (*halves, whole)] == [256, 256, 512] and all(len(set(x.tolist())) == len(x) for x in (*halves, whole))
        assert envs(whole) == envs(of) == envs(halves[0]) | envs(halves[1]) and not envs(halves[0]) & envs(halves[1]) and all(len(envs(x)) == 4 for x in halves)
        assert all(len(set((x // 16).tolist())) == 64 for x in (*halves, whole)) and max((whole // 16).tolist()) >= 126, "not spread over the rollout"
        assert len(envs(of[torch.arange(512) * 2])) == 4, "the old choice would pass"
    assert len(learner.spread(torch.arange(16), 1, 8, 1)) == 8


def readings():
    """Every row of the plan's tables on both sides, for both designs."""
    from boss import shared as s

    four, two = s.PLANS[4, 20 * M], s.PLANS[2, 40 * M]
    cases = [
        (four, (1.18,) * 4, s.HELPS), (four, (0.9, 0.9, 1.4, 1.52), s.HELPS), (four, (0.9, 0.9, 1.4, 1.53), s.UNCLEAR), (four, (1.34,) * 4, s.NOT_WORTH), (four, (1.0, 1.3, 1.5, 1.56), s.NOT_WORTH), (four, (1.0, 1.3, 1.5, 1.55), s.UNCLEAR),
        (two, (1.02, 0.5), s.HELPS), (two, (1.03, 0.5), s.UNCLEAR), (two, (1.09, 2.0), s.NOT_WORTH), (two, (1.08, 2.0), s.UNCLEAR),
    ]
    for marks, ships, want in cases:
        assert s.reading(ships, marks) == want, (marks, ships, s.reading(ships, marks))
    for marks, ships, want in ((four, (1.0, 1.8), True), (four, (1.0, 1.79), False), (two, (1.45, 1.9), True), (two, (1.44, 1.9), False)):
        assert s.stops(ships, marks)["stop"] == want, (marks, ships)
    assert s.most((0.85, 0.85), s.BEATS, False) and not s.most((0.86, 0.5), s.BEATS, False) and s.most((0.86, 0.5), s.BEATS, True)
    assert refused(lambda: s.reading((1.0,), four)) and refused(lambda: s.reading((1.0, None), two)) and refused(lambda: s.stops((1.0,), four))
    mean = {k: sum(v) / 2 for k, v in s.STORED.items()}
    assert abs(two.helps - 0.85 * mean["40M"]) < 0.005 and two.not_worth == min(s.STORED_HELD["40M"]) and round(mean["20M"], 2) == 1.45 == two.stop_from and s.BEATS == 0.85 * s.STILL
    assert abs(four.helps - 0.81 * mean["20M"]) < 0.01 and abs(four.not_worth - 0.92 * mean["20M"]) < 0.01
    assert s.parks([(0.1, 50), (0.24, 50)]) and s.parks([(0.1, 24.0), (0.1, 50)]) and not s.parks([(0.2399, 24.1)] * 2)
    return len(cases)


def parks():
    """Parking on made-up traces: a ship that stands, one that goes to and fro, places that wrap, a life that is too short; and a folder's share of decisions without a direction."""
    import numpy as np
    from boss import parking
    from powerups.layout import COLUMNS

    def trace(xs, plays=None):
        rows = np.zeros((len(xs), len(COLUMNS)))
        rows[:, COLUMNS.index("x")], rows[:, COLUMNS.index("plays")] = xs, 1 if plays is None else plays
        return rows

    sway = 150 + 120 * np.sin(np.arange(400) / 15)  # it goes over 255
    assert parking.places(trace(np.full(100, 80))) == 0 and abs(parking.places(trace(sway)) - sway.std()) < 1e-9
    assert abs(parking.places(trace(np.mod(sway, 256))) - sway.std()) < 1e-6 < abs(np.mod(sway, 256).std() - sway.std()), "a wrapped place is read as a far one"
    two = np.concatenate([np.full(100, 10), np.zeros(5), np.full(100, 200), np.zeros(3), sway[:10]])
    on = np.concatenate([np.ones(100), np.zeros(5), np.ones(100), np.zeros(3), np.ones(10)])
    assert parking.places(trace(two, on)) == 0 and parking.places(trace(sway[:5])) is None, "lives are mixed, or a short one counts"
    with tempfile.TemporaryDirectory() as folder:
        for k, (xs, decisions) in enumerate(((np.full(100, 80), [0, 0, 0]), (sway, [1, 5, 0]))):
            np.savez(os.path.join(folder, "%d.npz" % k), steps=trace(xs), decisions=np.array(decisions))
        got = parking.summary(folder, [0, 1, 1, 1, 1, 2])
        assert abs(got["still"] - 4 / 6) < 1e-9 and abs(got["places"] - sway.std() / 2) < 1e-9, got
        # It sits in one part of the picture for 90 of 100 rows, once with its place past 255 stored as a low byte; rows in which no ship plays don't count.
        for f in os.listdir(folder):
            os.remove(os.path.join(folder, f))
        rows = trace(np.concatenate([np.full(60, 250), np.full(30, 5), np.full(10, 100), np.full(500, 100)]), np.concatenate([np.ones(100), np.zeros(500)]))
        rows[:, COLUMNS.index("y")] = 200
        rows[60:90, COLUMNS.index("x")] = 250
        np.savez(os.path.join(folder, "0.npz"), steps=rows, decisions=np.array([1]))
        assert parking.summary(folder, [0, 1])["most_used"] == 0.9, parking.summary(folder, [0, 1])
        rows[:, COLUMNS.index("x")] = np.where(rows[:, COLUMNS.index("x")] == 250, 260, rows[:, COLUMNS.index("x")])
        whole = parking.cells(rows)
        rows[:, COLUMNS.index("x")] = np.where(rows[:, COLUMNS.index("x")] == 260, 4, rows[:, COLUMNS.index("x")])
        assert (parking.cells(rows) == whole).all() and whole.sum() == 100, (whole, parking.cells(rows))


def settles():
    """What is written, and when, for both designs: the stop after the first two agents, the reading once all are there; files of another setting, game or training are refused."""
    from boss import context, course, env, games, progress, scheduler, settings, stage, start
    from boss import shared as s

    summary = lambda r, m, ships, **k: {"run": r, "mark": m, "games": 100, "game": "gunhed", "fire": "held", "snapshot_id": r + m, "ships_per_min": ships, "reached_mini": 50, "with_shot": 1.0, "parking": {"still": 0.1, "places": 50.0, "most_used": 0.4}, **k}  # noqa: E731
    good = {"pair": start.HELD, "games": ["gunhed"], "begun_from": {}, "fire": "held"}
    full = settings.SCALES["full-4"]
    designs = {(4, 20 * M): full, (2, 40 * M): dataclasses.replace(full, runs=settings.agents(4, 2), ends_at=40 * M, early=tuple(k * 10 * M for k in range(1, 5)), tests=(10 * M, 20 * M, 40 * M))}
    assert (settings.AGENTS, settings.FRAMES) in s.PLANS and (len(full.runs), full.ends_at) == (settings.AGENTS, settings.FRAMES), "the setting has no marks"
    for design, scale in designs.items():
        with tempfile.TemporaryDirectory() as folder:
            at = lambda *p, folder=folder: os.path.join(folder, *p)  # noqa: E731
            ctx, of, names = types.SimpleNamespace(path=at, scale=scale, spec=types.SimpleNamespace(game="gunhed", fire="held")), types.SimpleNamespace(path=lambda *p: at("trained", *p)), scale.names  # noqa: B023
            found, have = {}, lambda *p: os.path.exists(at(*p))  # noqa: B023,E731
            read = lambda *p: progress.read_json(at(*p))  # noqa: B023,E731
            progress.write_json(at("trained", "status.json"), good)
            settle = lambda: s.settle(ctx, of, found, games.fresh)  # noqa: B023,E731
            found[names[0], "20M"] = summary(names[0], "20M", 9.0)
            settle()
            assert not have("stop") and not have("read"), "one agent is read for two"
            found[names[1], "20M"] = summary(names[1], "20M", 9.0)
            settle()
            assert read("stop", "four.json")["stop"] and read("drops", "four.json") == {k: read("stop", "four.json")[k] for k in ("arm", "mark", "stop", "why")} and read("read", "four-20M.json")["reading"] == s.STOPPED, "no stop"
            assert "it stops here" in games.told_stop(read("stop", "four.json")) and s.STOPPED in games.told_read(read("read", "four-20M.json"))
            # The scheduler of such a plan: whoever has begun saves and leaves, and the rest never begin.
            x = scheduler.Scheduler.__new__(scheduler.Scheduler)
            x.ctx = types.SimpleNamespace(state=folder, path=at, scale=scale, runs={settings.run_name(*r): r for r in scale.runs})
            x.reached = lambda n: 20 * M if n in names[:2] else 0  # noqa: B023
            assert [x.goal(n) for n in names] == [20 * M, 20 * M, 0, 0][: len(names)], [x.goal(n) for n in names]
            for d in ("stop", "drops", "read"):
                shutil.rmtree(at(d))
            assert [x.goal(n) for n in names] == [scale.ends_at] * len(names) and course.read(folder)["until"] == {}
            # It goes on: the reading waits for every agent, and is told with what is beside it.
            for n in names[:2]:
                found[n, "20M"] = summary(n, "20M", 1.0)
            settle()
            assert not read("stop", "four.json")["stop"] and not have("drops") and have("read", "four-20M.json") == (len(names) == 2), "it reads too early, or never"
            for n in names:
                found[n, "20M"] = summary(n, "20M", 1.0)
                found[n, settings.mark_name(scale.ends_at)] = summary(n, settings.mark_name(scale.ends_at), 1.0)
            settle()
            end = read("read", "four-%s.json" % settings.mark_name(scale.ends_at))
            text = games.told_read(end)
            assert end["reading"] == s.HELPS and end["fired"] == [1.0] * len(names) and all(w in text for w in (s.HELPS, "Not shown to be better than a ship that only shoots", "1.00", "never moves 74", "So few agents")) and "parking" not in text, text
            was = os.stat(at("read", "four-20M.json")).st_mtime_ns
            settle()
            assert os.stat(at("read", "four-20M.json")).st_mtime_ns == was, "read again"
            # Swapped: the stored setting's games or training among these.
            for change in ({"fire": "agent"}, {"fire": None}, {"game": "gunbird"}, {"with_shot": 0.9999}, {"with_shot": None}):
                shutil.rmtree(at("read"))
                kept, found[names[0], "20M"] = found[names[0], "20M"], {**found[names[0], "20M"], **change}
                assert swapped(settle) and not have("read"), "test games of another setting are read: %s" % change
                found[names[0], "20M"] = kept
                settle()
            for change in ({"fire": "agent"}, {"fire": None}, {"pair": "a"}, {"games": ["gunbird"]}, {"begun_from": {"four-seed1": "x"}}):
                progress.write_json(at("trained", "status.json"), {**good, **change})
                assert swapped(settle), "another training is read: %s" % change

    # The commands: a design without marks doesn't begin, and `--stage games` refuses another training before a game is played.
    args = types.SimpleNamespace(trained=None, every=4, pair=start.HELD, device=None, data_dir=None, rom_dir=None, ram_cap_gb=None, without_looking=None)
    d = stage.context_dict(args, "", "full-4")
    assert d["spec"]["fire"] == "held" and sum(context.Context(d).mask) == 18 and env.Spec.of(**d["spec"]).fire == "held", "the runs' setting"
    was, settings.FRAMES = settings.FRAMES, 30 * M
    try:
        stage.context_dict(args, "", "full-4")
    except SystemExit as e:
        assert "no marks for" in str(e)
    else:
        raise AssertionError("a plan without marks begins")
    finally:
        settings.FRAMES = was
    with tempfile.TemporaryDirectory() as folder:
        at, said = lambda *p: os.path.join(folder, *p), []  # noqa: E731
        args.trained = at("trained")
        progress.write_json(at("trained", "status.json"), {**good, "fire": "agent"})
        os.makedirs(at("out"))
        assert games.main(args, at("out", "games-held"), {}, said.append) == settings.GAMES_EXIT and "no test games" in said[-1] and os.listdir(at("out")) == [], said

        # One turn for the test games of two groups.
        games.TURN_S, was, order = 0.05, games.TURN_S, []
        locked = types.SimpleNamespace(d={"lock": at("out", "lock.json")}, state=at("out", "games-new", "gunhed"))

        def second():
            with games.turn(locked, said.append):
                order.append("second")

        with games.turn(locked, said.append):
            assert os.path.isdir(locked.state), "a pair's first test games have no folder"
            t = threading.Thread(target=second)
            t.start()
            time.sleep(0.3)
            order.append("first")
        t.join(10)
        games.TURN_S = was
        assert order == ["first", "second"] and "these wait" in said[-1] and not os.path.exists(at("out", "lock.json")), (order, said)


def buttons():
    """The two buttons: every pair that trains, one that is queued or starts just now, and the speed test."""
    from boss import control, progress, scheduler, settings, stage, unheard

    with tempfile.TemporaryDirectory() as runs:
        state = lambda p: os.path.join(runs, "state-" + p)  # noqa: E731
        said, on = [], lambda p: control.paused(state(p))  # noqa: E731

        def press(what):
            said.clear()
            return control.press(what, runs, 0.5, said.append)

        def begins(p, deadline=None):
            """What a scheduler's look does as it begins there."""
            x = scheduler.Scheduler.__new__(scheduler.Scheduler)
            x.ctx, x.log = types.SimpleNamespace(state=state(p), d={"folder": runs, "pair": p, "deadline": deadline}), said.append
            os.makedirs(state(p), exist_ok=True)
            x.in_use = lambda: said.append("looked")
            try:
                x.tick()  # what is after its look at the PC's use needs a whole run
            except AttributeError:
                assert "looked" in said
            return on(p) is not None

        assert control.press("pause", runs + "x", 0.1, said.append) == 2 and "no runs" in said[-1]
        assert press("go-on") == 0 and "Nothing was paused" in said[-1]
        # Nothing trains, B is over: the pause waits for A.
        os.makedirs(state("b"))
        progress.write_json(os.path.join(state("b"), "status.json"), {"stage": "done"})
        assert press("pause") == 0 and not on("b") and "queued or starts later waits" in said[-1] and "No training is on" in said[0], said
        assert begins("a") and on("a")["why"] == control.USER and press("go-on") == 0 and not on("a") and not control.paused(runs) and not begins("a"), "a queued pair doesn't take the pause over, or keeps it"
        assert press("pause") == 1 and on("a") and not on("b"), "runs that haven't left the card pass for paused"
        control.card_free(state("a"), True)
        assert press("pause") == 0 and press("go-on") == 0 and not on("a") and press("status") == 0
        assert control.pause(state("a"), control.IN_USE) and press("pause") == 0 and on("a")["why"] == control.USER and press("go-on") == 0 and not on("a")
        # While the PC's watcher is silent, "go on" doesn't promise what won't last.
        assert control.BLIND_MIN * 60 == unheard.LEAVE_S
        for why, silent, waits_ in ((control.BLIND, 16.0, True), (control.USER, 16.0, True), (control.USER, 6.0, False), (control.USER, None, False)):
            progress.write_json(os.path.join(state("a"), "status.json"), {"stage": "training", "unheard_min": silent})
            assert control.pause(state("a"), why) and press("go-on") == 0 and not on("a") and ("runs wait" in said[0]) == waits_, (why, silent, said)
        # A speed test that a power cut ended isn't waited for.
        control.at_work(runs, "The speed test")
        assert control._working(runs) == "The speed test"
        mark = progress.read_json(os.path.join(runs, control.WORK))
        progress.write_json(os.path.join(runs, control.WORK), {**mark, "created": mark["created"] - 60})
        assert control._working(runs) is None
        control.at_work(runs, None)
        # The speed test: ended by its scheduler, and its checks on the card with all they started; a new one waits.
        control.pause(runs)
        try:
            begins("a", deadline=1)
        except scheduler.Stop as e:
            assert (e.outcome, e.code) == (control.USER, settings.MEASURE_EXIT)
        else:
            raise AssertionError("the speed test goes on in a pause by hand")
        control.go_on(runs)
        control.go_on(state("a"))
        main, stage.MAIN, wait, stage.WAITS_S = stage.MAIN, os.path.join(runs, "sleeps.py"), stage.WAITS_S, 0.05
        with open(stage.MAIN, "w", encoding="utf-8") as f:
            f.write("import time\ntime.sleep(60)\n")
        ended = []

        def test():
            try:
                with stage.on_card(runs, "The speed test"):
                    stage.run_main(timeout=60, runs=runs)
            except SystemExit as e:
                ended.append(str(e))

        progress.write_json(os.path.join(state("a"), "status.json"), {"stage": "done"})
        t = threading.Thread(target=test)
        t.start()
        time.sleep(1)
        said.clear()
        assert control.press("pause", runs, 20, said.append) == 0 and "The speed test ends now" in said[0] and "left the graphics card" in said[1], said
        t.join(20)
        assert ended == [stage.PAUSED] and not os.path.exists(os.path.join(runs, control.WORK)), ended
        t = threading.Thread(target=test)
        t.start()
        time.sleep(1)
        assert t.is_alive() and not os.path.exists(os.path.join(runs, control.WORK)), "a speed test begins in a pause by hand"
        press("go-on")
        time.sleep(1)
        assert os.path.exists(os.path.join(runs, control.WORK)) and control.press("pause", runs, 20, said.append) == 0
        t.join(20)
        assert len(ended) == 2
        stage.MAIN, stage.WAITS_S = main, wait


def run(smoke):
    import torch
    from boss import env, model, settings, start
    from boss import shared as s
    from scoring import game as G

    n = readings()
    parks()
    buttons()
    settles()
    timed()
    measured()
    assert s.FPS == {g: G.GAMES[g].fps for g in settings.GAMES} and start.PAIRS[start.HELD] == start.Pair("gunhed", "held", {}), "the plan's numbers"

    # The setting: every action left holds the shot, with every direction and bomb that there was, and no other game's way to fire is changed.
    for spec in (env.Spec.of("toy", settings.TOY_PROTOCOL), *(env.Spec.of(g, settings.PROTOCOL) for g in settings.GAMES)):
        ours = dataclasses.replace(spec, fire=settings.HELD)
        can, may, shot, bomb, way = env.allowed(ours), env.allowed(spec), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), env.directions(spec)
        kinds = lambda mask: {(way[a], bool(bomb[a])) for a, x in enumerate(mask) if x}  # noqa: B023,E731
        assert spec.fire == settings.AGENT and all(not x or y and shot[a] for a, (x, y) in enumerate(zip(can, may))) and 2 * sum(can) == sum(may) and kinds(can) == kinds(may), spec.game
        assert refused(lambda: env.alike([spec, ours])), "two ways to fire share a network"
    assert refused(lambda: env.Spec.of("toy", settings.TOY_PROTOCOL, fire="tapped"))
    torch.manual_seed(1)
    one = model.make_policy((48, 36, 3), env.allowed(env.Spec.of("toy", settings.TOY_PROTOCOL)), "toy")
    torch.manual_seed(1)
    other = model.make_policy((48, 36, 3), env.allowed(env.Spec.of("toy", settings.TOY_PROTOCOL, fire=settings.HELD)), "toy")
    assert model.digest(one.state_dict()) == model.digest(other.state_dict()), "the first weights depend on the setting"
    odds = [torch.softmax(model.logits(p, torch.zeros(1, 3 * settings.PICTURES, 48, 36, dtype=torch.uint8), torch.device("cpu")), -1)[0] for p in (one, other)]
    assert (odds[0] > 0).all() and [bool(x > 0) for x in odds[1]] == [bool(a & 1) for a in range(8)] and abs(float(odds[1].sum()) - 1) < 1e-6, odds

    # The shot held keeps the direction and the bomb, in the made-up game and with the real games' buttons.
    for spec in (env.Spec.of("toy", settings.TOY_PROTOCOL), *(env.Spec.of(g, settings.PROTOCOL) for g in settings.GAMES)):
        give, shot, bomb, way, can = env.with_shot(spec), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), env.directions(spec), env.allowed(spec)
        assert all(shot[b] and bomb[a] == bomb[b] and way[a] == way[b] and (not can[a] or can[b]) and (a == b or not shot[a]) for a, b in enumerate(give)), spec.game
        assert spec.game == "toy" or sum(can) == 36 and len({way[a] for a in range(len(can)) if can[a]}) == 9 and way[env.shot_alone(spec)] == 0, spec.game

    toys = [env.Spec.of(g, settings.TOY_PROTOCOL) for g in ("toy", "toy-back")]
    env.alike(toys)
    was = env.allowed
    env.allowed = lambda spec: was(spec)[:-1] + (spec.game == "toy",)
    try:
        assert refused(lambda: env.alike(toys)), "games with other buttons share a network"
    finally:
        env.allowed = was
    assert refused(lambda: env.alike([toys[0], env.Spec.of("toy-back", {**settings.TOY_PROTOCOL, "obs_size": (40, 36)})])), "pictures of two shapes"
    assert env.plays(2, settings.FULL) == [0] * 8 + [1] * 8 and env.plays(1, settings.FULL) == [0] * 16
    policy = model.make_policy((48, 36, 3), (True,) * 8, "toy+toy-back")
    assert len(policy.actors) == len(policy.critics) == 1 and next(policy.parameters()).shape[1] == 3 * settings.PICTURES, "the network has more than pictures, or a head per game"
    return "%d cases of the marks" % n

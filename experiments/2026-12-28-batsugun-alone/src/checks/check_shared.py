"""This experiment's readings (`boss.shared`): the marks, what pair A needs besides, parking, the frames saved, the early stop, by hand. Also what may share one network (`boss.env.alike`) and the time log of
two games, as 2026-12-27-two-games had them: that code is still here."""


import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import types

KIND = "hand-worked, planted fault"
WHAT = "the marks of both games on both sides; what else pair A needs, each on both sides, and that it never turns anything into a help; parking on made-up traces, and wrapped places; the frames saved on made-up curves and with no effect; the early stop on made-up logs, whole and not; a reading waits for a whole log and for the games with the shot held; the stored agents' numbers are the plan's; the shot held keeps direction and bomb, in the real games' buttons; games whose buttons differ are refused; a swapped pair, game or agent, and a stored game that goes otherwise, are never read; one turn for the test games of both pairs; the two buttons, for a pair that trains, one that is queued and the speed test; two games in the time log"

M = 1_000_000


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


def feed_of(per_stretch, until=80 * M, line=409_600):
    """A run's feed as the trainers write it, ``per_stretch(frames)`` ships lost in each line's minute of play."""
    from boss import shared as s

    return lambda game: [{"frames": k * line, "counted": {"frames_before": 60 * s.FPS[game], "ships_before": per_stretch(k * line)}, "games": {"games": 1, "return": 5.0}} for k in range(1, until // line + 1)]


def readings():
    """Every row of the plan's tables on both sides."""
    from boss import shared as s

    n, bad, good = 0, (9.0, 9.0), (0.1, 0.1)
    for game, helps, hurts, early in (("gunbird", 2.15, 2.91, 2.24), ("gunhed", 1.30, 1.75, 1.33)):
        rest = dict(tests=(1.2, 1.3), parked=[(0.17, 56), (0.11, 58)], held=((0.9, 0.9), (1.0, 1.0))) if game == "gunhed" else {}
        for main, first, want in (((helps, 0.5), bad, s.HELPS), ((helps + 0.01, 0.5), bad, s.UNCLEAR), ((helps + 0.01, 0.5), (early, 0.1), s.SHORT), ((helps + 0.01, 0.5), (early + 0.01, 0.1), s.UNCLEAR), ((hurts - 0.01, 9.0), good, s.SHORT)):
            assert s.reading(game, first, main, **rest) == want, (game, main, first, s.reading(game, first, main, **rest))
            n += 1
        assert s.reading(game, bad, (hurts, 9.0), **{**rest, **({"tests": (1.6, 1.6)} if rest else {})}) == s.HURTS
    # Pair A: each condition on both sides of its mark, for either agent.
    base = dict(tests=(1.49, 1.49), parked=[(0.2399, 24.1), (0.1, 58)], held=((0.89, 0.91), (1.0, 1.0)))
    says = lambda **k: s.reading("gunhed", bad, (1.3, 1.2), **{**base, **k})  # noqa: E731
    cases = [({}, s.HELPS), ({"tests": (1.4980, 1.4980)}, s.DISAGREE), ({"tests": (2.0, 0.9)}, s.HELPS), ({"parked": [(0.24, 58), (0.1, 58)]}, s.PARKS), ({"parked": [(0.1, 58), (0.1, 24.0)]}, s.PARKS), ({"parked": [(1.0, 0.0)] * 2}, s.PARKS),
             ({"held": None}, s.WAITS), ({"held": ((0.91, 0.90), (1.0, 1.0))}, s.TRIGGER), ({"held": ((0.8, 1.2), (1.0, 1.4))}, s.HELPS)]
    for change, want in cases:
        assert says(**change) == want, (change, says(**change), want)
    assert s.reading("gunhed", bad, (1.8, 1.9), (1.4, 1.5), base["parked"], base["held"]) == s.DISAGREE and s.reading("gunhed", bad, (1.31, 1.2), **base) == s.UNCLEAR, "the games turned something into a help"
    assert refused(lambda: s.mark("gunbird", s.AT, (1.0,))) and refused(lambda: s.mark("gunbird", s.AT, (1.0, None)))
    alone = s.stored()
    for game, marks in s.MARKS.items():  # 15% either way of the stored pair's mean, from the logs themselves
        for at, (helps, hurts) in marks.items():
            mean = dict(s.mean_curve(alone[game]))[at]
            assert abs(helps - 0.85 * mean) < 0.006 and abs(hurts - 1.15 * mean) < 0.006, (game, at, mean)
    assert s.STILL_UNDER == round(1.25 * 0.1950, 2) and s.PLACES_OVER == round(29.863 / 1.25)
    return n + len(cases)


def saves():
    """The frames saved, on made-up curves and on the stored ones with no effect at all."""
    from boss import shared as s

    curve = lambda *ships: [{"to": 2 * M * (k + 1), "ships": x} for k, x in enumerate(ships)]  # noqa: E731
    pair = [curve(3.2, 2.7, 2.2, 1.7, 1.2), curve(2.8, 2.3, 1.8, 1.3, 0.8)]  # its mean: 3, 2.5, 2, 1.5, 1
    span = lambda level, own: [(x["from"] and x["from"] // M, x["to"] and x["to"] // M, x["none"]) for x in s.price(level, pair, own * M).values()]  # noqa: E731
    assert span(2.0, 2) == [(6, 8, False), (6, 8, False)] and span(2.4, 4) == [(4, 6, True), (4, 6, True)] and span(2.3, 4) == [(6, 6, False), (4, 6, True)], (span(2.0, 2), span(2.4, 4), span(2.3, 4))
    assert span(1.0, 4) == [(10, None, False)] * 2 and span(0.5, 4) == [(None, None, False)] * 2 and span(9.0, 4) == [(2, 2, False)] * 2, (span(1.0, 4), span(0.5, 4))
    assert s.words(s.price(2.4, pair, 4 * M)["5.5%"]) == "4M to 6M frames, which shows no saving" and s.words(s.price(1.0, pair, 4 * M)["5.5%"]) == "10M to over 80M frames" and s.words(s.price(0.5, pair, M)["11%"]).startswith("more than")
    want = {"gunbird": [(6, 12), (4, 14)], "gunhed": [(6, 20), (6, 32)]}  # the plan's table
    got = {g: [(x["from"] // M, x["to"] // M) for x in s.by_luck(g, s.AT).values()] for g in want}
    assert got == want and all(x["none"] for g in want for x in s.by_luck(g, s.AT).values()), got


def stops():
    """The early stop: no word before both logs are whole, then on both sides of the mark; the rows it takes are the five of the plan."""
    from boss import shared as s

    for game, hurts in (("gunbird", 2.91), ("gunhed", 1.75)):
        at = lambda x: feed_of(lambda f: x if 8 * M < f <= 10 * M else 50, 10_240_000)(game)  # noqa: E731
        assert s.stops(game, [at(hurts), at(9)])["stop"] and not s.stops(game, [at(hurts - 0.01), at(9)])["stop"]
        assert s.stops(game, [at(hurts), at(9)[:-2]]) is None and s.stops(game, [[], at(9)]) is None and s.stops(game, [at(9)[:1], at(9)]) is None and s.stops(game, [at(hurts), at(9)[:-1]])["stop"]
        assert not s.stops(game, [at(s.MARKS[game][s.AT][0])] * 2)["stop"] and not s.stops(game, [at(0.1)] * 2)["stop"], "a pair that is helped stops"
        assert all(s.levels(game, [at(hurts)[:k] + at(hurts)[k + 1 :]], s.AT) == [None] for k in range(19, 24)), "a stretch with a line missing counts"
        assert s.levels(game, [at(hurts)[:19] + at(hurts)[24:]], s.AT) == [None] and [round(r["frames"] / M, 2) for r in at(1) if 8 * M < r["frames"] <= 10 * M] == [8.19, 8.6, 9.01, 9.42, 9.83]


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


def waits():
    """The reading at 10M frames waits for a log that ends early and for the games with the shot held, and is written anew once they are there."""
    from boss import context, games, progress, settings, start
    from boss import shared as s

    with tempfile.TemporaryDirectory() as folder:
        at = lambda *p: os.path.join(folder, *p)  # noqa: E731
        ctx = types.SimpleNamespace(path=at, state=folder, scale=settings.SCALES["full-4"], runs=dict.fromkeys(("four-seed1", "four-seed2")), spec=types.SimpleNamespace(game="gunhed"))
        of, runs = types.SimpleNamespace(run_dir=lambda n: at("trained", n), path=lambda *p: at("trained", *p)), list(ctx.runs)
        status = lambda p: {"pair": p, "games": [start.PAIRS[p].learns], "begun_from": {r: n.snapshot_id for r, n in start.PAIRS[p].nets.items()}}  # noqa: E731
        progress.write_json(at("trained", "status.json"), status("a"))
        found = {(r, m): {"run": r, "game": "gunhed", "snapshot_id": r, "ships_per_min": 1.2, "parking": {"still": 0.1, "places": 50.0}} for r in runs for m in ("10M", "20M")}
        whole = feed_of(lambda f: 1.2, 20 * M)("gunhed")
        for r in runs:
            os.makedirs(at("trained", r))
            progress.append(at("trained", r, "feed.jsonl"), *whole[: 23 if r == runs[1] else 99])
        settle = lambda: s.settle(ctx, of, found, games.fresh, held=lambda m: games.both_held(ctx, m))  # noqa: E731
        assert list(settle()) == ["10M", "20M"] and not os.path.exists(at("read")), "a reading from a log that isn't whole"
        progress.append(at("trained", runs[1], "feed.jsonl"), *whole[23:])
        read = lambda m: progress.read_json(at("read", "four-%s.json" % m))  # noqa: E731
        assert settle() == {"10M": "games with the shot held are missing"} and read("10M")["reading"] == s.WAITS and read("20M")["reading"] is None and [x["to"] // M for x in read("20M")["levels"]] == [6, 10, 20], read("20M")
        for folder_, ships in ((folder, 0.9), (at("stored"), 1.0)):
            for r, net in zip(runs, s.STORED_NETS["gunhed"]):
                progress.write_json(os.path.join(folder_, "held", r + "-10M.json"), {"ships_per_min": ships, "game": "gunhed", "snapshot_id": net, "again": {"played": 5, "differ": 0}})
        assert settle() == {} and read("10M")["reading"] == s.HELPS and settle() == {} and read("10M")["held"] == [[0.9, 0.9], [1.0, 1.0]], read("10M")
        text = s.told(read("10M"))
        assert all(w in text for w in ("Gunhed after 10M frames", s.HELPS, "1.20 and 1.20", "1.47 and 1.58", "6M to 20M frames, which shows no saving", "Not used for planning", "0.90 and 0.90")) and "no mark here" in s.told(read("20M")), text

        # Swapped and planted: the training of the other pair, of no pair, begun from other networks; test games of the other game; other stored agents, or exchanged ones.
        def swapped(path, change):
            was = progress.read_json(path)
            progress.write_json(path, change(was))
            for m in ("10M", "20M"):
                os.path.exists(at("read", "four-%s.json" % m)) and os.remove(at("read", "four-%s.json" % m))
            try:
                got = settle()
            except s.Swapped:
                got = "refused"
            progress.write_json(path, was)
            return got, os.path.exists(at("read", "four-10M.json"))

        own, theirs = at("trained", "status.json"), at("stored", "held", runs[0] + "-10M.json")
        for change in (lambda _: status("b"), lambda x: {**x, "pair": "b"}, lambda x: {**x, "pair": None}, lambda x: {**x, "games": ["gunbird"]}, lambda x: {**x, "begun_from": status("b")["begun_from"]}, lambda _: {}):
            assert swapped(own, change) == ("refused", False), "a swapped pair is read"
        for change in ({"snapshot_id": s.STORED_NETS["gunhed"][1]}, {"game": "gunbird"}):
            assert swapped(theirs, lambda x, c=change: {**x, **c}) == ("refused", False), "other stored agents are read"
        assert swapped(at("held", runs[1] + "-10M.json"), lambda x: {**x, "game": "gunbird"}) == ("refused", False)
        found[(runs[0], "10M")]["game"] = "gunbird"
        assert swapped(own, dict) == ("refused", False), "test games of the other game are read"
        found[(runs[0], "10M")]["game"] = "gunhed"
        for again in ({"played": 5, "differ": 1}, {"played": 0, "differ": 0}):
            got, there = swapped(theirs, lambda x, a=again: {**x, "again": a})
            assert "no reading before somebody has looked" in got["10M"] and not there, "read beside stored games that go otherwise"
        # Somebody has looked at the differing games: the reading goes on for just these, and not for more of them, or for a replay that didn't happen.
        rows = lambda n: [{"snapshot_id": x, "again": {"played": 5, "differ": d}} for x, d in zip(s.STORED_NETS["gunhed"], (n, 0))]  # noqa: E731
        os.makedirs(at("stored"), exist_ok=True)
        assert games.looked(at("stored"), rows(1), "somebody") and set(progress.read_json(at("stored", "looked.json"))) == {"by", "when", "of"}
        for differ, goes in ((1, True), (2, False)):
            got, there = swapped(theirs, lambda x, d=differ: {**x, "again": {"played": 5, "differ": d}})
            assert (got == {} and there) if goes else ("no reading before" in got["10M"] and not there), (differ, got, there)
        os.remove(at("stored", "looked.json"))
        assert not games.looked(at("stored"), [{"snapshot_id": "x", "again": {"played": 0, "differ": 0}}], "somebody") and not os.path.exists(at("stored", "looked.json"))
        assert settle() == {} and read("10M")["reading"] == s.HELPS

        # `--stage games` itself, before a game is played.
        said = []
        args = lambda pair: types.SimpleNamespace(trained=at("trained"), every=4, pair=pair, device=None, data_dir=None, rom_dir=None, ram_cap_gb=None, start=None, stored_agents=False, without_looking=None)  # noqa: E731
        os.makedirs(at("out"))
        assert games.main(args("b"), at("out", "games-b"), {}, said.append) == settings.GAMES_EXIT and "no test games" in said[-1] and os.listdir(at("out")) == [], said

        # One turn for the test games of both pairs.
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
    from boss import env, model, progress, settings, stored
    from boss import shared as s
    from scoring import game as G

    n = readings()
    saves()
    stops()
    parks()
    buttons()
    waits()
    timed()
    measured()
    alone = s.stored()
    assert s.FPS == {g: G.GAMES[g].fps for g in s.MARKS} and all([x["to"] for x in a] == [2 * M * k for k in range(1, 41)] for v in alone.values() for a in v)
    ships = lambda g, at: [round(x["ships"], 2) for a in alone[g] for x in a if x["to"] == at]  # noqa: E731
    assert (ships("gunbird", s.AT), ships("gunhed", s.AT), ships("gunbird", s.EARLY), ships("gunhed", s.EARLY)) == ([2.44, 2.62], [1.47, 1.58], [2.52, 2.76], [1.56, 1.57]), "the plan's numbers"

    # The table is made from the logs by the repo's own script.
    with tempfile.TemporaryDirectory() as folder:
        logs, out = {}, os.path.join(folder, "table.json")
        for game, k in (("gunbird", 2), ("gunhed", 3)):
            logs[game] = [os.path.join(folder, "%s%d.jsonl" % (game, j)) for j in (1, 2)]
            for j, f in enumerate(logs[game]):
                progress.append(f, *({"frames": m * M, "counted": {"frames_before": s.FPS[game] * 60, "ships_before": k + j}, "games": {"games": 1, "return": 5.0}} for m in range(1, 5)))
        subprocess.run([sys.executable, "-I", "-B", stored.__file__, "--gunbird", *logs["gunbird"], "--gunhed", *logs["gunhed"], "--out", out], check=True)
        with open(out, encoding="utf-8") as f:
            assert {g: [[(x["to"] // M, x["ships"], x["games"]) for x in a] for a in v] for g, v in json.load(f).items()} == {g: [[(2, k + j, 2), (4, k + j, 2)] for j in (0, 1)] for g, k in (("gunbird", 2), ("gunhed", 3))}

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

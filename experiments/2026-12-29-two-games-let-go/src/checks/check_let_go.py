"""What this experiment adds (plan.md, "Method" and "Success criteria"): the pull's line on both sides, the start from a stored state, the early stop and the other side's end after it, the time limit, whether the sides are equal where their
pulls are, and the marks. By hand, on made-up logs and files. The smoke does the same with real trainers."""

import dataclasses
import json
import os
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "the weight at every turn of the line on both sides; a stored state that is damaged, another one, or has a gap in its log is refused, and one that was cut off while it was copied is copied again; the early stop on both sides of its mark, for one agent and for both, from the right game and only from play without a pull, once at each look, and the other side's end after it; the end after 6 hours of work, with every earlier attempt counted once; one bit between the sides is seen, and a pause is named; the marks on both sides of each limit and on the stored runs' numbers, no \"stays\" after an earlier end, and a network that hasn't come whole is waited for by its name, never read as an early end"

M = 1_000_000
LINE = 204_800


def refused(f, *errors):
    try:
        f()
    except errors:
        return True
    return False


def weights():
    from boss import settings, teaching

    f = settings.FULL
    at = lambda ends, *frames: [teaching.weight(1.0, f.fade, teaching.FLOOR, x, ends) for x in frames]  # noqa: E731
    turns = (f.start, 41 * M, 41 * M + 1, 46 * M, 51 * M - 1, 51 * M, 59 * M)
    want = (0.25, 0.25, 0.25 * (1 - 1e-7), 0.125, 0.25 * 1e-7, 0, 0)
    assert f.ends == (41 * M, 51 * M) and all(abs(a - b) < 1e-15 for a, b in zip(at(f.ends, *turns), want)), at(f.ends, *turns)
    assert at(None, *turns) == [0.25] * 7 and at(f.ends, 0, 8 * M, 12 * M) == [1, 0.5, 0.25]
    # By iterations: the network at 41M has had the whole pull in every one, and the next is the first without.
    per = settings.PER
    first = next(k for k in range(4884, 9999) if at(f.ends, (k - 1) * per)[0] < 0.25)
    assert (first - 1) * per >= 41 * M > (first - 2) * per, "the pull falls before the network at 41M is saved"


def feed(ships, last=290, other=9.0):
    """A run's log up to line ``last``, in lines of `LINE` frames of each game. ``ships``: {the number of a line: ships a minute of Gunhed}, "else" for the others."""
    from boss import shared

    own = lambda k, game, x: {"frames": k * LINE, "counted": {"frames_before": shared.FPS[game] * 60, "ships_before": x / 2, "ships_at": x / 2}}  # noqa: E731
    return [{"iteration": 50 * k, "frames": 2 * k * LINE, "by_game": {"gunbird": own(k, "gunbird", other), "gunhed": own(k, "gunhed", ships.get(k, ships["else"]))}} for k in range(1, last + 1)]


def stop():
    from boss import settings, shared

    f = settings.FULL
    assert (f.stops, shared.STOPS) == ((53 * M, 55 * M, 57 * M), {"game": "gunhed", "ships": 1.25, "over": M}), "not the plan's"
    assert min(f.stops) // 2 - shared.STOPS["over"] >= f.ends[1] // 2, "it looks at play from during the fall"
    look = lambda *feeds, at=53 * M // 2: shared.stops(feeds, at, **shared.STOPS)  # noqa: E731
    bad, good = feed({"else": 1.26}), feed({"else": 1.24})
    assert look(bad, bad)["stop"] and look(feed({"else": 1.25}), bad)["stop"] and not look(good, good)["stop"]
    assert not look(bad, good)["stop"] and not look(good, bad)["stop"], "one agent stops both"
    # Whole lines from 25.5M to 26.5M frames of the game: 126 (25.6M to 25.8M) to 129. Line 125 ends at 25.6M and began in the fall.
    inside = {k: 1.0 for k in range(126, 130)}
    assert not look(feed({**inside, "else": 9.0}), feed({**inside, "else": 9.0}))["stop"], "play from before the last million, or from the fall, counts"
    got = look(feed({126: 3.0, "else": 1.0}), feed({129: 5.0, "else": 1.0}))
    assert got["stop"] and [round(x, 6) for x in got["lost"]] == [1.5, 2.0], got
    assert look(feed({"else": 9.0}, 128), bad) is None and look(bad, []) is None and look(bad, feed({"else": 9.0}, 1)) is None


class Made:
    """A scheduler on a made-up folder: no process, no card."""

    def __init__(self, folder, **d):
        from boss import scheduler, settings, shared

        self.at = lambda *p: os.path.join(folder, *p)
        s = self.s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        self.heard, scale = [], settings.FULL
        s.ctx = types.SimpleNamespace(state=folder, d={"stops": shared.STOPS, "deadline": None, "device": "cpu", **d}, scale=scale, names=["gunbird", "gunhed"], runs={settings.run_name(*r): r for r in scale.runs}, run_dir=lambda n: self.at("runs", n), path=self.at)
        s.alarm = lambda kind, text, run=None: self.heard.append((kind, run, text))
        s.trainers, s.log = types.SimpleNamespace(running={}), lambda _: None

    def reach(self, name, frames, ships):
        from boss import context, progress, settings

        progress.write_json(self.at("runs", name, "checkpoint.json"), {"frames": frames})
        for m in settings.FULL.marks(settings.FULL.start, frames):
            if not context.sidecar(self.at("runs", name), settings.mark_name(m)):
                progress.write_json(self.at("runs", name, "snapshots", settings.mark_name(m) + ".json"), {"frames": m})
        progress.write_text(self.at("runs", name, "feed.jsonl"), "".join(json.dumps(r) + "\n" for r in feed({"else": ships}, frames // (2 * LINE))))


def said():
    """The scheduler: at each look once, only on the side that lets go; after a stop the kept pair ends at the same mark."""
    from boss import settings

    f = settings.FULL
    a, b, c, d = f.names
    for bad_from, looks in ((53, ["53M"]), (57, ["53M", "55M", "57M"]), (None, ["53M", "55M", "57M"])):
        with tempfile.TemporaryDirectory() as folder:
            made = Made(folder)
            s, up = made.s, lambda: [(n, u) for n, u in made.s.next_up()]  # noqa: E731
            for n in f.names:
                made.reach(n, f.start, 1.0)
            assert up() == [(n, 59 * M) for n in f.names], up()
            for now in range(41, 60):
                ships = 9.0 if now <= 51 else 1.5 if bad_from and now >= bad_from else 1.0  # a loss that is worst in the fall must not stop them
                made.reach(a, now * M + 5000, ships)
                s.judge()
                made.reach(b, now * M + 5000, ships)
                s.judge()
                s.judge()
                if s.dropped(a):
                    break
            assert [x[2].split(": ")[0] for x in made.heard] == ["the early look at " + m for m in looks] and sorted(os.listdir(made.at("stop"))) == ["let-go-%s.json" % m for m in looks], made.heard
            assert bool(s.dropped(a)) == bool(s.dropped(b)) == bool(bad_from) == os.path.exists(made.at("drops", "let-go.json"))
            end = (bad_from or 59) * M
            assert up() == [(c, end), (d, end)] and s.finished(a) and s.finished(b), up()
            # The kept pair is never looked at, however many ships it loses, and is at its end there.
            for n in (c, d):
                made.reach(n, end + 5000, 9.0)
            s.judge()
            assert not up() and s.finished(c) and not s.dropped(c) and len(made.heard) == len(looks), (up(), made.heard)


def sides():
    """The trainer's word on whether the two sides are equal, and the scheduler's message, once."""
    import torch
    from boss import model, progress, settings, shared, trainer

    policy = torch.nn.Linear(3, 2)
    with tempfile.TemporaryDirectory() as folder:
        made = Made(folder)
        a, _, c, _ = settings.FULL.names
        run = trainer.Run.__new__(trainer.Run)
        run.name, run.seed, run.arm, run.scale, run.per, run.rd = c, 1, settings.KEPT, settings.FULL, settings.PER, made.at("runs", c)
        run.ctx, run.tr = made.s.ctx, types.SimpleNamespace(policy=policy)
        os.makedirs(run.rd)
        path = run.file(shared.SAME)
        run.compare("41M")
        assert not os.path.exists(path), "there is nothing to compare with"
        progress.write_json(made.at("runs", a, "snapshots", "41M.json"), {"frames": 5005 * settings.PER, "network": model.digest(policy.state_dict())})
        for name in (a, c):
            progress.append(made.at("runs", name, "resumes.jsonl"), {"iteration": 4883})  # the start itself

        def word():
            run.compare("41M")
            if os.path.exists(path + ".seen"):
                os.remove(path + ".seen")
            made.s.compared()
            made.s.compared()
            return progress.read_json(path)["same"], made.heard.pop()[2], len(made.heard)

        progress.write_text(made.at("runs", a, "resumes.jsonl"), '{"iteration": 4883}\n{"iteration": 5005}\n{"iteration": 5006}\n')  # pauses at and after the mark say nothing about it
        same, text, more = word()
        assert same is True and "every number of the network is that of let-go-seed1" in text and not more, text
        with torch.no_grad():  # the fault: one number, by its last bit
            policy.bias[1] = torch.nextafter(policy.bias[1], torch.tensor(9.0))
        same, text, more = word()
        assert same is False and "ISN'T" in text and "NEITHER WAS EVER PAUSED" in text and not more, text
        progress.write_text(made.at("runs", a, "resumes.jsonl"), '{"iteration": 4883}\n{"iteration": 4900}\n')
        same, text, _ = word()
        assert same is False and "let-go-seed1 was paused or cut off at 40.14M frames" in text and "NEITHER" not in text, text


def stored():
    """The start from a stored state on made-up files, and every way in which one is refused."""
    from boss import begin, progress, settings

    f = settings.SCALES["smoke-sides"]
    with tempfile.TemporaryDirectory() as folder:
        was, at = os.path.join(folder, "was"), lambda *p: os.path.join(folder, "was", "runs", "four-seed1", *p)  # noqa: E731
        states = {}
        for run in ("four-seed1", "four-seed2"):
            rd = os.path.join(was, "runs", run)
            progress.write_text(os.path.join(rd, "kept", "640.pt"), "the whole state of " + run)
            progress.write_json(os.path.join(rd, "kept", "640.json"), {"state": "s" + run, "iteration": 10, "frames": 640, "changes": []})
            progress.append(os.path.join(rd, "curve.jsonl"), *({"iteration": k} for k in range(1, 11)))
            progress.append(os.path.join(rd, "feed.jsonl"), *({"iteration": k} for k in range(2, 11, 2)))
            progress.append(os.path.join(rd, "episodes.jsonl"), *({"global_step": k} for k in (100, 160, 161)))
            states[run] = {"sha256": progress.sha256(os.path.join(rd, "kept", "640.pt")), "state": "s" + run}
        look = lambda scale=f, states=states: begin.look(was, scale, states, "640")  # noqa: E731
        look()
        assert begin.stored(f) == begin.stored(settings.FULL) == ["four-seed1", "four-seed2"] and begin.stored(settings.SMOKE) == [] and len(begin.hashes(was, f, "640")) == 8

        def ctx(name, d=None):
            state = os.path.join(folder, name)
            return types.SimpleNamespace(d={"began": d or {"state": was, "mark": "640", "states": states}}, scale=f, state=state, runs={settings.run_name(*r): r for r in f.runs}, run_dir=lambda n: os.path.join(state, "runs", n), log=lambda _: None)

        def spoil(path, text):
            with open(path, encoding="utf-8") as g:
                good = g.read()
            with open(path, "w", encoding="utf-8") as g:
                g.write(text(good))
            try:
                assert refused(look, begin.Refused), "taken with a spoilt %s" % os.path.basename(path)
                c = ctx("spoilt")
                assert refused(lambda: begin.begin(c), begin.Refused) and not os.path.exists(os.path.join(c.state, "runs")), "a run began from a spoilt %s" % os.path.basename(path)
            finally:
                with open(path, "w", encoding="utf-8") as g:
                    g.write(good)

        spoil(at("kept", "640.pt"), lambda x: x[:-1] + "?")  # one wrong byte
        spoil(at("kept", "640.pt"), lambda x: x[:-3])
        spoil(at("kept", "640.json"), lambda x: x.replace("sfour-seed1", "sfour-seed2"))
        spoil(at("kept", "640.json"), lambda x: x.replace("640", "576"))
        spoil(at("curve.jsonl"), lambda x: x.replace('{"iteration": 5}\n', ""))
        spoil(at("curve.jsonl"), lambda x: x + '{"iteration": 11}\n')
        spoil(at("feed.jsonl"), lambda x: x[: x.rindex("{")])
        assert refused(lambda: look(states={**states, "four-seed1": states["four-seed2"]}), begin.Refused), "the other seed's state was taken"
        assert refused(lambda: look(dataclasses.replace(f, start=576)), begin.Refused)
        c = ctx("new")
        half = c.run_dir("kept-seed1")  # cut off while it was copied
        progress.write_text(os.path.join(half, "curve.jsonl"), "half")
        begin.begin(c)
        for name in f.names:
            rd, of = c.run_dir(name), settings.stored_name(name)
            assert progress.sha256(os.path.join(rd, "checkpoint.pt")) == states[of]["sha256"] and progress.read_json(os.path.join(rd, "checkpoint.json"))["state"] == "s" + of and len(progress.read_jsonl(os.path.join(rd, "curve.jsonl"))) == 10
            assert [r["global_step"] for r in progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))] == [100, 160], "games that ended after the state"
        progress.append(os.path.join(half, "curve.jsonl"), {"iteration": 11})
        begin.begin(c)  # a start after that touches nothing
        assert len(progress.read_jsonl(os.path.join(half, "curve.jsonl"))) == 11
        os.remove(os.path.join(half, begin.NOTE))
        progress.append(os.path.join(half, "resumes.jsonl"), {"iteration": 10})
        assert refused(lambda: begin.begin(c), begin.Refused), "a run that has trained was begun again"
        none = ctx("none")
        none.d = {}
        assert refused(lambda: begin.begin(none), begin.Refused), "a run without a stored state began from nothing"
    s1, s2 = begin.STATES["four-seed1"], begin.STATES["four-seed2"]
    assert all(len(x) == 64 for s in (s1, s2) for x in s.values()) and len({*s1.values(), *s2.values()}) == 4


def hours():
    """The time limit: what came before the training counts once, and a pause doesn't."""
    import time

    from boss import progress, scheduler, settings, stage

    with tempfile.TemporaryDirectory() as runs:
        put = lambda x, *p: progress.write_json(os.path.join(runs, *p), x)  # noqa: E731
        put({"minutes": 5.0}, "pause-made-up.json")
        put({"passed": False}, "pause-live.json")
        put({"minutes": 10.0}, "measured.json")
        put({"worked_s": 180.0, "lifted": 0}, "state-buttons-tried-1", "clock.json")
        put({"before_min": 17.0, "own_min": 2.0, "work_s": 1.0}, "state-buttons-tried-1", "hours.json")
        assert stage.spent_min(runs, 0) == 15 + 3 + 2, "a number that was forgotten counts as none"
        assert stage.spent_min(runs, 40) == 40 + 3 + 2, "an earlier attempt in another folder isn't counted, or this folder's twice"
        put({"worked_s": 60.0, "lifted": 0}, "state-buttons-cut-off-1", "clock.json")
        put({"before_min": 25.0, "own_min": 1.0, "work_s": 1.0}, "state-buttons-cut-off-1", "hours.json")
        assert stage.spent_min(runs, 40) == 47, "a second try counts the first one twice"
        state = os.path.join(runs, "state")
        left = stage.work_s(runs, state, time.time() - 60, 40)
        assert settings.HOURS == 6 and abs(left - (6 * 3600 - 48 * 60)) < 2, left
        put({"minutes": 100.0}, "measured.json")
        assert stage.work_s(runs, state, time.time(), 90) == left, "another limit at the next start"
        made = Made(state, work_s=100.0)
        s = made.s
        s.in_use, s.guard, s.last_status = lambda: None, types.SimpleNamespace(tripped=None), time.time() + 1e6
        for worked, over in ((99.9, False), (100.0, True)):
            s.clock = types.SimpleNamespace(worked=worked, tick=lambda _: None)
            try:
                s.tick()
                assert not over, "it goes on past its time"
            except scheduler.Stop as e:
                assert over and (e.outcome, e.code) == (scheduler.TIME_UP, settings.TIME_EXIT), e
        from boss import marks

        assert "stopped (%s)" % scheduler.TIME_UP in marks.OVER and scheduler.DONE in marks.OVER


def judged():
    from boss import marks as m

    pair = lambda ships, far: list(zip(ships, far))  # noqa: E731
    kept = {"gunhed": pair((1.0, 1.0), (50, 41)), "gunbird": pair((1.0, 1.0), (20, 16))}
    read = lambda game, ships, far: m.of_game(game, pair(ships, far), kept[game])["reading"]  # noqa: E731
    for game, enough in (("gunhed", 30), ("gunbird", 8)):
        cases = [((1.19, 1.19), (enough, enough), m.STAYS), ((1.2, 1.2), (enough, enough), m.UNCLEAR), ((1.19, 1.19), (enough, enough - 0.5), m.UNCLEAR), ((1.0, 1.39), (enough, enough), m.STAYS), ((1.2, 1.2), (enough - 0.5, enough - 0.5), m.GOES),
                 ((1.2, 1.2), (enough, 0), m.UNCLEAR), ((1.19, 1.19), (0, 0), m.UNCLEAR), ((0.5, 0.5), (99, 99), m.STAYS)]
        for ships, far, want in cases:
            assert read(game, ships, far) == want, (game, ships, far, read(game, ships, far))
    better = lambda *ships: m.of_game("gunhed", pair(ships, (50, 50)), kept["gunhed"])["better"]  # noqa: E731
    assert better(0.85, 0.85) and better(0.71, 0.99) and not better(0.86, 0.85) and not better(0.6, 1.0) and refused(lambda: m.of_game("gunhed", [(1, 50)], kept["gunhed"]), ValueError)
    whole = lambda hed, bird, full=True: m.whole({"gunhed": hed, "gunbird": bird}, full)  # noqa: E731
    S, G, U = m.STAYS, m.GOES, m.UNCLEAR
    assert [whole(*x) for x in ((S, S), (S, U), (U, S), (U, U), (G, S), (S, G), (G, G), (U, G))] == [S, m.HALF, U, U, G, G, G, G]
    assert [whole(*x, False) for x in ((S, S), (S, U), (U, S), (G, S), (S, G))] == [U, U, U, G, G], "a \"stays\" after an earlier end"
    assert set(m.NEXT) == {S, G, U, m.HALF}
    # The stored runs, by the plan's table: the pull kept to 20M, and the same agents 4M and 14M frames after a pull that had ended.
    stays = {"gunhed": pair((1.07, 1.00), (50, 41)), "gunbird": pair((1.24, 1.50), (20, 16))}
    gone = {"10M": {"gunhed": pair((1.47, 1.92), (20, 0)), "gunbird": pair((1.66, 2.18), (0, 0))}, "20M": {"gunhed": pair((1.51, 1.29), (5, 0)), "gunbird": pair((1.69, 1.78), (0, 0))}}
    for x, want in ((stays, S), (gone["10M"], G), (gone["20M"], G)):
        assert {m.of_game(g, x[g], stays[g])["reading"] for g in stays} == {want}, (x, want)
    return len(cases) * 2


def restart():
    from boss import marks as m

    at = 20 * M
    rows = lambda before, after: [{"by_game": {g: {"frames": k * LINE, "counted": {"frames_stage1": 59.29 * 60, "ships_stage1": x, "frames_before": 59.82 * 60, "ships_before": x}} for g in m.FAR}} for k in range(1, 120) for x in [before if k * LINE <= at else after]]  # noqa: E731
    calm = rows(1.0, 1.0)
    for after, hed, bird in ((1.10, True, True), (1.11, False, True), (1.15, False, True), (1.16, False, False), (0.90, True, True), (0.89, False, True), (0.84, False, False)):
        got = m.restart([calm, rows(1.0, after)], at)
        assert (got["gunhed"]["as_before"], got["gunbird"]["as_before"]) == (hed, bird), (after, got)
    assert m.restart([calm, calm[:100]], at)["gunhed"]["as_before"] is None, "read before the log comes so far"
    assert m.lost(calm, "gunhed", at - 2 * M, at) == 1.0


def folders():
    """`--stage read` on made-up folders: the last two marks that all four runs have passed, by their frames; a network that hasn't come, or came broken, is waited for and never read as an early end; another network's games."""
    import hashlib

    from boss import marks as m
    from boss import progress, settings, shared

    f = settings.FULL
    with tempfile.TemporaryDirectory() as folder:
        state, played = os.path.join(folder, "state"), os.path.join(folder, "games")
        at = lambda run, *p: os.path.join(state, "runs", run, *p)  # noqa: E731

        def put(run, mark, ships=1.0, far=60, of=None):
            text = run + mark
            progress.write_text(at(run, "snapshots", mark + ".pt"), text)
            progress.write_json(at(run, "snapshots", mark + ".json"), {"file": mark + ".pt", "sha256": hashlib.sha256(text.encode()).hexdigest(), "snapshot_id": run + mark, "frames": 1})
            for game, (key, _) in m.FAR.items():
                progress.write_json(os.path.join(played, game, "measured", "%s-%s.json" % (run, mark)), {"games": 100, "game": game, "run": run, "snapshot_id": of or run + mark, shared.OF[game]: ships, key: far})

        def says(stage, frames, done=True, halted=None):
            progress.write_json(os.path.join(state, "status.json"), {"stage": stage, "runs": [{"run": r, "frames": x, "done": done, "halted": halted if r == f.names[0] else None} for r, x in zip(f.names, frames)]})

        def waits(words):
            """It stops, and names the file; and so does what the test games ask first."""
            for ask in (of, lambda: m.last_two(types.SimpleNamespace(path=lambda *p: os.path.join(state, *p), scale=f, runs=dict.fromkeys(f.names), run_dir=at))):
                try:
                    ask()
                except SystemExit as e:
                    assert all(w in str(e) for w in ("WAITING", *words)), e
                else:
                    raise AssertionError("read or played without %s" % (words,))

        look = lambda mark, stop=False: progress.write_json(os.path.join(state, "stop", "let-go-%s.json" % mark), {"mark": mark, "stop": stop, "why": "made up"})  # noqa: E731
        for run in f.names:
            for mark in ("56M", "57M", "58M", "59M"):
                put(run, mark)
            progress.append(at(run, "feed.jsonl"), *feed({"else": 1.0}, 130))
            progress.append(at(run, "resumes.jsonl"), {"iteration": 4883})
        of, end = lambda: m.read_folders(played, state), 59_006_976  # noqa: E731
        for stage, done in (("training", True), ("done", False), ("stopped (memory)", True)):  # the second: a status that contradicts itself
            says(stage, [end] * 4, done)
            assert refused(of, SystemExit), "read at %s" % stage
        # At its end: each of the last networks in turn hasn't come, or came cut off, or its note alone, or its file alone.
        says("done", [end] * 4)
        for run in f.names:
            for mark in ("58M", "59M"):
                for file, text in ((".json", None), (".pt", None), (".pt", (run + mark)[:-1])):
                    path = at(run, "snapshots", mark + file)
                    with open(path) as x:
                        good = x.read()
                    os.remove(path) if text is None else progress.write_text(path, text)
                    waits([run + "-" + mark])
                    progress.write_text(path, good)
        for run in f.names:
            os.remove(at(run, "snapshots", "59M.json"))  # of all four
        waits([r + "-59M" for r in f.names])
        for run in f.names:
            put(run, "59M")
        got = of()
        assert (got["marks"], got["full"], got["reading"], got["alone"]) == ([29 * M, 59 * M // 2], True, m.STAYS, 4 * M) and "STAYS" in m.told(got)[0], got
        # The early looks: those that were due and aren't here are named; after a stop none is due.
        text = "\n".join(m.told(got))
        assert got["stops_missing"] == ["53M", "55M", "57M"] and "EARLY LOOKS AT 53M AND 55M AND 57M WERE DUE" in text, text
        for mark in ("53M", "55M", "57M"):
            look(mark)
        got = of()
        assert not got["stops_missing"] and [x["mark"] for x in got["stops"]] == ["53M", "55M", "57M"] and "The early look at 55M" in "\n".join(m.told(got)), got["stops"]
        # Both sides equal: why nothing says so.
        assert "isn't here" in got["not_compared"]["kept-seed1"] and "not compared, as both came that far" in "\n".join(m.told(got))
        halt = {"text": "4 deaths in a row"}
        says("done", [40_500_000, end, end, end], halted=halt)
        rows = {r["run"]: r for r in progress.read_json(os.path.join(state, "status.json"))["runs"]}
        assert "let-go-seed1 ended before that, at 40.50M frames in all: 4 deaths in a row" in m.not_compared("kept-seed1", rows, f.ends[0]) and "both came" in m.not_compared("kept-seed2", rows, f.ends[0])
        assert refused(of, SystemExit), "read without two networks that all have"
        # A real early end, by the frames: the time limit while the kept pair trains, though later networks of the other side are here.
        says(m.OVER[1], [end, end, 58_400_000, 58_900_000], False)
        got = of()
        assert (got["marks"], got["full"], got["reading"], got["alone"]) == ([57 * M // 2, 29 * M], False, m.UNCLEAR, 7 * M // 2) and "can't be read" in m.told(got)[1], got
        # And the early stop.
        look("57M", True)
        says("done", [57_100_000, 57_050_000, 57_001_000, 57_001_000])
        got = of()
        assert (got["marks"], got["full"]) == ([28 * M, 57 * M // 2], False) and not got["stops_missing"] and "both stopped" in "\n".join(m.told(got)), got
        says("done", [end] * 4)
        put(f.names[0], "59M", ships=1.9)  # an agent's number is the mean of its two networks, and the pair's the mean of both agents: (1.45 + 1) / 2
        assert abs(of()["games"]["gunhed"]["ratio"] - 1.225) < 1e-9
        put(f.names[0], "59M", of="another network")
        assert refused(of, ValueError), "another network's games were read"


def older():
    """The kept games of the older harness: one more ship lost, one other picture or one game too few is seen."""
    import copy

    from boss import look

    with open(look.OLDER, encoding="utf-8") as f:
        kept = json.load(f)["games"]
    was, look.short = look.short, lambda x: x
    try:
        assert not look.older(kept)["differences"]
        for spoil in (lambda g: g[0].update(counts="other"), lambda g: g[-1].update(pictures_and_pay="other"), lambda g: g.pop()):
            now = copy.deepcopy(kept)
            spoil(now["gunhed"]["four"])
            assert look.older(now)["differences"], "a changed game isn't noticed"
    finally:
        look.short = was
    one = {"hash": "h", "counts": {"ships": 1}, "decisions": 5, "over": True}
    assert look.short({"four": {"games": [one]}}) != look.short({"four": {"games": [{**one, "counts": {"ships": 2}}]}})


def run(smoke):
    older()
    weights()
    stop()
    said()
    sides()
    stored()
    hours()
    n = judged()
    restart()
    folders()
    return "the pull at 7 frames on both sides; 10 pairs of logs, 3 courses of the early stop; one bit between the sides is seen; 9 spoilt starts are refused; %d cases of the marks, 7 of the restart, and both stored runs" % n

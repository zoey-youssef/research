"""This plan's own rules (plan.md, "Success criteria" and "Method"): the early stop in any of three games, the marks, the whole answer and the one row that follows, the distance and the slope, and `--stage read` on made-up
folders; the time limit; and the start from a stored state, which only a second part would use. By hand, on made-up logs and files. The smoke does the same with real trainers."""

import copy
import dataclasses
import hashlib
import itertools
import json
import os
import random
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "the early stop on both sides of each game's mark, for one agent and for both, only from the right game and the right stretch, once; every mark on both sides; one answer and one row for every case; the odds in the plan, simulated with the marks as they are here; networks that haven't come are waited for; the time limit counts once and no pause; a stored state that is damaged or has a gap is refused"

M = 1_000_000
LINE = 204_800
GOOD = {"gunbird": 1.4, "gunhed": 1.0, "batsugunsp": 2.4}


def refused(f, *errors):
    try:
        f()
    except errors:
        return True
    return False


def feed(ships, last=98, spans=(), share=0.2):
    """A run's log up to line ``last``, in lines of `LINE` frames of each game. ``ships``: {game: a minute}; ``spans``: [(from, to, {game: a minute})], frames of each game, which count for the lines that end in them instead."""
    from boss import shared

    def own(k, game):
        x = ([s[game] for a, b, s in spans if a < k * LINE <= b and game in s] or [ships[game]])[-1]
        return {"frames": k * LINE, "counted": {"frames_before": shared.FPS[game] * 60, "ships_before": x / 2, "ships_at": x / 2}, "pull_distance": 2.0 * share, "pull_even": 2.0}

    return [{"iteration": 50 * k, "frames": 3 * k * LINE, "by_game": {g: own(k, g) for g in shared.FPS}} for k in range(1, last + 1)]


def stop():
    from boss import settings, shared

    assert (settings.FULL.stops, shared.STOPS) == ((30 * M,), {"over": 2 * M, "games": {"gunbird": 2.05, "gunhed": 1.35, "batsugunsp": 2.75}}), "not the plan's"
    look = lambda *feeds: shared.stops(feeds, 10 * M, **shared.STOPS)  # noqa: E731
    fine = feed(GOOD)
    assert not look(fine, fine)["stop"]
    for g, most in shared.STOPS["games"].items():
        at, under = feed({**GOOD, g: most}), feed({**GOOD, g: most - 0.01})
        assert look(at, at)["bad"] == [g] and look(at, at)["stop"] and not look(under, at)["stop"] and not look(at, under)["stop"] and not look(at, fine)["stop"], g
    # One agent bad in one game and the other in another: no game fails in both.
    assert not look(feed({**GOOD, "gunhed": 9.0}), feed({**GOOD, "gunbird": 9.0}))["stop"]
    # Lines 40 (8.0M to 8.19M) to 48 (to 9.83M) lie inside; before and after nothing counts.
    outside = feed({g: 9.0 for g in GOOD}, spans=[(8 * M, 10 * M, GOOD)])
    assert not look(outside, outside)["stop"], "play from before 8M or after 10M counts"
    assert look(feed(GOOD, 47), fine) is None and look(fine, []) is None and look(feed(GOOD, 48), fine) is not None


class Made:
    """A scheduler on a made-up folder: no process, no card."""

    def __init__(self, folder, **d):
        from boss import scheduler, settings, shared

        self.at = lambda *p: os.path.join(folder, *p)
        s = self.s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        self.heard, scale = [], settings.FULL
        s.ctx = types.SimpleNamespace(state=folder, d={"stops": shared.STOPS, "deadline": None, "device": "cpu", **d}, scale=scale, names=list(settings.GAMES), runs={settings.run_name(*r): r for r in scale.runs}, run_dir=lambda n: self.at("runs", n), path=self.at)
        s.alarm = lambda kind, text, run=None: self.heard.append((kind, run, text))
        s.trainers, s.log = types.SimpleNamespace(running={}), lambda _: None

    def reach(self, name, frames, ships):
        from boss import context, progress, settings

        progress.write_json(self.at("runs", name, "checkpoint.json"), {"frames": frames})
        for m in settings.FULL.marks(0, frames):
            if not context.sidecar(self.at("runs", name), settings.mark_name(m)):
                progress.write_json(self.at("runs", name, "snapshots", settings.mark_name(m) + ".json"), {"frames": m})
        progress.write_text(self.at("runs", name, "feed.jsonl"), "".join(json.dumps(r) + "\n" for r in feed(ships, frames // (3 * LINE))))


def said():
    """The scheduler looks once, when both are at the mark, and ends both or none."""
    from boss import settings

    a, b = settings.FULL.names
    for bad in (True, False):
        with tempfile.TemporaryDirectory() as folder:
            made = Made(folder)
            s, ships = made.s, {**GOOD, "batsugunsp": 3.0 if bad else 2.4}
            for now in (15, 29, 31):
                made.reach(a, now * M, ships)
                s.judge()
                assert not made.heard, "it looked before the other agent was there"
                made.reach(b, now * M, ships)
                s.judge()
                s.judge()
            assert len(made.heard) == 1 and made.heard[0][2].startswith("the early look at 30M: %s" % ("both runs stop" if bad else "they go on")) and os.listdir(made.at("stop")) == ["four-30M.json"], made.heard
            assert bool(s.dropped(a)) == bool(s.dropped(b)) == bad and [u for _, u in s.next_up()] == ([] if bad else [60 * M] * 2), list(s.next_up())


def judged():
    """Every mark on both sides, the plan's table for the stored pairs, and one answer and one row for every case."""
    from boss import marks as m

    of = lambda g, ships, reached=(99, 99): m.of_game(g, ships, reached)  # noqa: E731
    cases = {
        "gunbird": [((1.58, 1.58), "held learned"), ((1.59, 1.59), "learned"), ((1.61, 1.61), "costs learned"), ((1.50, 1.74), "learned"), ((1.51, 1.71), "costs learned"), ((1.67, 1.67), "costs"), ((1.25, 1.89), "held learned"), ((1.25, 1.90), ""), ((1.86, 1.86), "costs not_learned"), ((1.85, 1.86), "costs")],
        "gunhed": [((1.19, 1.19), "held learned"), ((1.20, 1.20), "learned"), ((1.22, 1.22), "costs learned"), ((1.07, 1.39), "learned"), ((1.24, 1.24), "costs"), ((0.90, 1.43), ""), ((1.38, 1.38), "costs not_learned")],
        "batsugunsp": [((2.30, 2.30), "learned"), ((2.31, 2.31), ""), ((2.12, 2.48), ""), ((2.12, 2.47), "learned"), ((2.38, 2.38), "not_learned"), ((2.37, 2.38), "")],
    }
    for g, xs in cases.items():
        for ships, want in xs:
            got = " ".join(k for k in ("held", "costs", "learned", "not_learned") if of(g, ships).get(k))
            assert got == want, (g, ships, got, want)
    for g, most in (("gunhed", 25), ("batsugunsp", 14)):
        assert of(g, (0.5, 0.5), (most * 2, 0))["learned"] and not of(g, (0.5, 0.5), (most * 2 - 0.5, 0))["learned"]
    assert not of("gunhed", (0.5, 0.5), (0, 0))["held"] and of("gunbird", (0.5, 0.5), None)["learned"] and refused(lambda: of("gunhed", (1.0,)), ValueError) and refused(lambda: of("gunhed", (1.0, None)), ValueError)
    # The agents that it is measured against read as the plan has them.
    assert of("gunbird", (1.24, 1.50))["held"] and of("gunhed", (1.07, 1.00), (50, 41))["held"] and of("gunbird", (2.02, 1.90))["not_learned"] and of("gunhed", (1.43, 1.47), (1, 2))["not_learned"] and of("batsugunsp", (2.52, 2.48), (8, 7))["not_learned"]
    # Every case that can be: exactly one answer, by the plan's own words, and one row.
    olds = [dict(zip(("learned", "not_learned", "held", "costs"), x)) for x in itertools.product((False, True), repeat=4) if not (x[0] and x[1]) and not (x[2] and (x[3] or not x[0]))]
    news, seen = [{"learned": a, "not_learned": b} for a, b in ((True, False), (False, True), (False, False))], {}
    flags = [dict(zip(m.LEARNED, x)) for x in itertools.product((False, True), repeat=3)]
    for x in itertools.product(olds, olds, news):
        games = dict(zip(m.LEARNED, x))
        got = m.whole(games)
        no, learned = any(y["not_learned"] for y in x), all(y["learned"] for y in x)
        cost, held = x[0]["costs"] or x[1]["costs"], x[0]["held"] and x[1]["held"]
        assert got == ("no" if no else "yes, at a price" if learned and cost else "yes" if held and x[2]["learned"] else "unclear"), (games, got)
        for falling, far in itertools.product(flags, flags):
            n = m.row(got, games, falling, far)
            missed = {g for g, y in games.items() if not y["learned"] or not y.get("held", True)}
            want = 2 if any(falling[g] for g in missed) else (5 if any(far.values()) else 6) if got == "yes" else 3 if held and not x[2]["learned"] else 4
            assert n == want and m.row(got, games, falling, far, True) == 1, (games, falling, far, n, want)
            seen[n] = seen.get(n, 0) + 1
    assert set(seen) | {1} == set(m.ROWS), seen
    return sum(map(len, cases.values()))


def odds():
    """The plan's table of odds comes out of these marks: ships are the true level times a normal draw of 14%, and what an agent reaches follows from its ships."""
    from boss import marks as m

    rng, n, out = random.Random(5), 4000, {}
    for name, level in (("as good", (1.37, 1.035)), ("alone", (1.96, 1.45))):
        got = dict.fromkeys((m.YES, m.PRICE, m.UNCLEAR, m.NO), 0)
        for _ in range(n):
            draw = lambda x: [x * max(0.2, rng.gauss(1, 0.14)) for _ in "12"]  # noqa: E731
            far = (99, 99) if name == "as good" else (0, 0)
            got[m.whole({"gunbird": m.of_game("gunbird", draw(level[0]), None), "gunhed": m.of_game("gunhed", draw(level[1]), far), "batsugunsp": m.of_game("batsugunsp", draw(1.5 if name == "as good" else 2.5), far)})] += 1
        out[name] = {k: round(100 * v / n) for k, v in got.items()}
    # Batsugun set aside, "held" in both comes out in 87% if a third game costs nothing (the plan's table), and nothing is learned in 97% if all are as alone.
    assert abs(out["as good"][m.YES] - 87) <= 3 and out["alone"][m.NO] >= 94, out
    return out


def beside():
    from boss import marks as m

    flat = feed(GOOD)
    drop = lambda x: feed(GOOD, spans=[(16 * M, 20 * M, {g: v * x for g, v in GOOD.items()})])  # noqa: E731
    for g in GOOD:
        assert m.slope([drop(0.95)] * 2, g)["falling"] and not m.slope([drop(0.96)] * 2, g)["falling"] and not m.slope([drop(0.5), flat], g)["falling"], g
        assert m.slope([flat, feed(GOOD, 80)], g)["falling"] is None, "a slope from a log that ends early"
        assert abs(m.share(feed(GOOD, share=0.3), g, 20 * M) - 0.3) < 1e-9 and m.share(feed(GOOD, 80), g, 20 * M) is None


def folders():
    """`--stage read` on made-up folders: the plan's three networks of each agent; one that hasn't come or came broken is waited for; an early end gives no answer; the early stop does."""
    from boss import marks as m
    from boss import progress, settings, shared

    f = settings.FULL
    with tempfile.TemporaryDirectory() as folder:
        state, played = os.path.join(folder, "state"), os.path.join(folder, "games")
        at = lambda run, *p: os.path.join(state, "runs", run, *p)  # noqa: E731

        def put(run, mark, of=None, **ships):
            text = run + mark
            progress.write_text(at(run, "snapshots", mark + ".pt"), text)
            progress.write_json(at(run, "snapshots", mark + ".json"), {"file": mark + ".pt", "sha256": hashlib.sha256(text.encode()).hexdigest(), "snapshot_id": run + mark, "frames": 1})
            for game, (_, _, far) in m.LEARNED.items():
                progress.write_json(os.path.join(played, game, "measured", "%s-%s.json" % (run, mark)), {"games": 100, "game": game, "run": run, "snapshot_id": of or run + mark, shared.OF[game]: ships.get(game, {"batsugunsp": 2.2}.get(game, GOOD[game])), **({far[0]: 40} if far else {})})

        def says(stage, frames, done=True, halted=None):
            progress.write_json(os.path.join(state, "status.json"), {"stage": stage, "runs": [{"run": r, "frames": x, "done": done, "halted": halted} for r, x in zip(f.names, frames)]})

        def waits(*words):
            try:
                of()
            except SystemExit as e:
                assert all(w in str(e) for w in ("WAITING", *words)), e
            else:
                raise AssertionError("read without %s" % (words,))

        look = lambda stop: progress.write_json(os.path.join(state, "stop", "four-30M.json"), {"mark": "30M", "stop": stop, "bad": ["batsugunsp"] if stop else [], "why": "made up"})  # noqa: E731
        names = [settings.mark_name(x) for x in f.tests]
        assert names == ["30M", "57M", "58500000", "60M"]
        for run in f.names:
            for mark in names:
                put(run, mark)
            progress.append(at(run, "feed.jsonl"), *feed(GOOD))
        of, end = lambda: m.read_folders(played, state), 60_002_304  # noqa: E731
        for stage, done in (("training", True), ("done", False), ("stopped (memory)", True)):  # the second: a status that contradicts itself
            says(stage, [end] * 2, done)
            assert refused(of, SystemExit), "read at %s" % stage
        says("done", [end] * 2)
        waits("early look")
        look(False)
        for run, mark, (file, text) in itertools.product(f.names, names, ((".json", None), (".pt", None), (".pt", "cut off"))):
            path = at(run, "snapshots", mark + file)
            with open(path) as x:
                good = x.read()
            os.remove(path) if text is None else progress.write_text(path, text)
            waits("%s-%s" % (run, mark))
            progress.write_text(path, good)
        got = of()
        text = "\n".join(m.told(got))
        assert (got["marks"], got["answer"], got["row"]) == ([19 * M, 19.5 * M, 20 * M], "yes", 6) and "YES" in text and "at 19M, 19.5M, 20M" in text and "went on" in text, got
        # An agent's number is the mean of its three networks: (1.4 + 1.4 + 3.2) / 3 = 2.
        put(f.names[0], "60M", gunbird=3.2)
        got = of()
        assert [round(x, 9) for x in got["games"]["gunbird"]["ships"]] == [2.0, 1.4] and got["answer"] == "unclear" and got["row"] == 4, got
        put(f.names[0], "60M", batsugunsp=9.0)
        put(f.names[1], "60M", batsugunsp=9.0)
        got = of()
        assert (got["answer"], got["row"]) == ("no", 3) and "Not learned: Batsugun" in m.told(got)[0], m.told(got)
        put(f.names[0], "60M", of="another network")
        assert refused(of, ValueError), "another network's games were read"
        put(f.names[0], "60M")
        put(f.names[1], "60M")
        says(m.OVER[1], [end, 58_600_000], False)  # the time limit, before the last network of one agent
        got = of()
        assert (got["marks"], got["answer"], got["row"]) == ([19.5 * M], None, None) and "NO ANSWER" in m.told(got)[0], got
        look(True)
        says("done", [30_100_000, 30_050_000])
        got = of()
        assert (got["marks"], got["answer"], got["row"]) == ([10 * M], None, 1) and "NOT BY 10M" in m.told(got)[0] and "Batsugun" in m.told(got)[0], got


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
        assert begin.stored(f) == ["four-seed1", "four-seed2"] and begin.stored(settings.FULL) == [] and len(begin.hashes(was, f, "640")) == 8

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
        assert settings.HOURS == 9.75 and abs(left - (9.75 * 3600 - 48 * 60)) < 2, left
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


def older():
    """The kept games of the older harness: one more ship lost, one other picture or one game too few is seen."""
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
    stop()
    said()
    stored()
    hours()
    n = judged()
    got = odds()
    beside()
    folders()
    return "the early stop in 3 games; %d cases of the marks, and every answer and row that can be; simulated: %s" % (n, got)

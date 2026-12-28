"""What this experiment adds beside the pull's floor (plan.md, "Method"): the early stop, the comparison with the stored networks at 10M frames, and the teachers, which must be the stored run's. By hand, on made-up
logs. The smoke does the stop and the kept states with real trainers."""

import os
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "the early stop on both sides of its mark, for both agents and for one, from the right game and the right frames only, and never from a log that isn't whole; the scheduler's word for it, once; a network that is the stored one, and one whose last bit differs; another run's teachers are refused"

M = 1_000_000


def feed(ships, last=50, other=9.0, line=204_800):
    """A run's log up to line ``last``. ``ships``: {the number of a line: ships a minute of Gunhed}, "else" for the others."""
    from boss import shared

    own = lambda k, game, x: {"frames": k * line, "counted": {"frames_before": shared.FPS[game] * 60, "ships_before": x / 2, "ships_at": x / 2}}  # noqa: E731
    return [{"frames": 2 * k * line, "by_game": {"gunbird": own(k, "gunbird", other), "gunhed": own(k, "gunhed", ships.get(k, ships["else"]))}} for k in range(1, last + 1)]


def mark():
    from boss import settings, shared

    assert (settings.FULL.stop, shared.STOPS) == (20 * M, {"game": "gunhed", "ships": 1.35, "over": M}), "not the plan's"
    look = lambda *feeds: shared.stops(feeds, 10 * M, **shared.STOPS)  # noqa: E731
    bad, good = feed({"else": 1.36}), feed({"else": 1.34})
    assert look(bad, bad)["stop"] and look(feed({"else": 1.35}), bad)["stop"] and not look(good, good)["stop"]
    assert not look(bad, good)["stop"] and not look(good, bad)["stop"], "one agent stops both"
    assert not look(feed({"else": 1.0}, other=9.0), feed({"else": 1.0}, other=9.0))["stop"], "the other game's ships count"
    # Lines 44 to 48 lie from 9M to 10M frames of the game. Before and after, anything may be.
    inside = {k: 1.0 for k in range(44, 49)}
    assert not look(feed({**inside, "else": 9.0}), feed({**inside, "else": 9.0}))["stop"], "frames outside the last 1M count"
    got = look(feed({44: 3.0, "else": 1.0}), feed({48: 4.0, "else": 1.0}))
    assert got["stop"] and [round(x, 6) for x in got["lost"]] == [1.4, 1.6] and "1.40 and 1.60" in got["why"], got
    # A log that ends before the mark says nothing; one that ends at the last line before it is whole.
    assert look(feed({"else": 9.0}, 47), bad) is None and look(bad, []) is None and look(bad, feed({"else": 9.0}, 1)) is None
    assert look(feed({"else": 9.0}, 48), bad)["stop"]


def said():
    """The scheduler: nothing until both are there; then once, whichever way."""
    from boss import progress, scheduler, settings, shared

    for ships, stop in ((1.5, True), (1.2, False)):
        with tempfile.TemporaryDirectory() as folder:
            at = lambda *p, folder=folder: os.path.join(folder, *p)  # noqa: E731
            s, heard = scheduler.Scheduler.__new__(scheduler.Scheduler), []
            s.ctx = types.SimpleNamespace(state=folder, d={"stops": shared.STOPS}, scale=settings.FULL, names=["gunbird", "gunhed"], runs={"one": ("four", 1), "two": ("four", 2)}, run_dir=lambda n: at("runs", n), path=at)
            s.alarm = lambda kind, text, run=None: heard.append((kind, run, text))
            for name in ("one", "two"):
                s.judge()
                assert not heard and not os.path.exists(at("stop")), "it looked before both were there"
                progress.write_json(at("runs", name, "snapshots", "20M.json"), {"mark": "20M"})
                progress.append(at("runs", name, "feed.jsonl"), *feed({"else": ships}))
            s.judge()
            s.judge()
            assert len(heard) == 1 and heard[0][0] == "mark" and ("both runs stop" in heard[0][2]) == stop, heard
            assert progress.read_json(at("stop", "four.json"))["stop"] == stop == os.path.exists(at("drops", "four.json"))
            assert bool(s.dropped("one")) == bool(s.dropped("two")) == stop


def compared():
    """The trainer's word on its network, and the scheduler's message, once."""
    import torch
    from boss import model, progress, scheduler, shared, trainer

    assert {run: list(x) for run, x in shared.STORED.items()} == {"four-seed1": ["10M"], "four-seed2": ["10M"]} and len({x["10M"] for x in shared.STORED.values()}) == 2
    policy = torch.nn.Linear(3, 2)
    stored = {"one": {"10M": model.digest(policy.state_dict())}}
    with tempfile.TemporaryDirectory() as folder:
        run, heard = trainer.Run.__new__(trainer.Run), []
        os.makedirs(os.path.join(folder, "one"))
        run.name, run.rd, run.tr = "one", os.path.join(folder, "one"), types.SimpleNamespace(policy=policy)
        path = run.file(shared.SAME)
        for d, mark in (({}, "10M"), ({"stored": None}, "10M"), ({"stored": stored}, "20M"), ({"stored": {"two": stored["one"]}}, "10M")):
            run.ctx, run.per = types.SimpleNamespace(d=d), 8192
            run.compare(mark)
            assert not os.path.exists(path), "there is nothing to compare with"
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, s.alarm = types.SimpleNamespace(runs={"one": ("four", 1), "two": ("four", 2)}, run_dir=lambda n: os.path.join(folder, n)), lambda kind, text, run=None: heard.append(text)
        run.ctx = types.SimpleNamespace(d={"stored": stored})
        run.compare("10M")
        s.compared()
        s.compared()
        assert progress.read_json(path)["same"] is True and len(heard) == 1 and "is the stored run's" in heard[0], heard
        with torch.no_grad():  # the fault: one number, by its last bit
            policy.bias[1] = torch.nextafter(policy.bias[1], torch.tensor(9.0))
        os.remove(path + ".seen")
        progress.append(run.file("resumes.jsonl"), {"iteration": 100})
        run.compare("10M")
        s.compared()
        assert progress.read_json(path)["same"] is False and len(heard) == 2 and "ISN'T" in heard[1] and "at 0.82M frames" in heard[1], heard


def teachers():
    from boss import shared, stage

    files = {run: {game: {"sha256": x} for game, x in games.items()} for run, games in shared.TEACHERS.items()}
    stage.same_teachers(files)
    one, two = files
    for wrong in ({one: files[two], two: files[one]}, {one: files[one]}, {**files, two: {**files[two], "gunhed": {"sha256": "0" * 64}}}):
        try:
            stage.same_teachers(wrong)
        except SystemExit:
            continue
        raise AssertionError("other teachers than the stored run's were taken")


def run(smoke):
    mark()
    said()
    compared()
    teachers()
    return "the stop on 11 pairs of logs; one bit in a network is seen; 3 other sets of teachers are refused"

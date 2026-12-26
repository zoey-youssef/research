"""The course of the runs (`boss.course`), and who trains next."""

import json
import os
import subprocess
import sys
import tempfile
import types

KIND = "hand-worked"
WHAT = "the learning rate at the start, half way, at 80M frames and long after; a bonus that falls by the same factor every frame, a second change inside the first; what a pause's command refuses; whose turn it is, from the start to runs without an end"

M = 1_000_000


def run(smoke):
    from boss import course, scheduler, settings

    line = (settings.RATE, settings.RATE_THEN, 80 * M)
    for frame, want in ((0, 2.5e-4), (40 * M, 1.75e-4), (80 * M, 1e-4), (900 * M, 1e-4)):
        assert abs(course.value(frame, line, [], "lr") - want) < 1e-15
    flat = (0.01, 0.01, 80 * M)
    first = {"from": 100 * M, "over": 80 * M, "lr": None, "entropy": 0.0025}
    second = {"from": 140 * M, "over": 0, "lr": 5e-5, "entropy": 0.004}
    for changes, frame, want in (([first], 100 * M, 0.01), ([first], 140 * M, 0.005), ([first], 180 * M, 0.0025), ([first], 999 * M, 0.0025), ([second, first], 139 * M, 0.01 * 0.25 ** (39 / 80)), ([first, second], 140 * M, 0.004)):
        assert abs(course.value(frame, flat, changes, "entropy") - want) < 1e-12, (frame, course.value(frame, flat, changes, "entropy"), want)
    assert course.value(150 * M, line, [first, second], "lr") == 5e-5 and course.value(120 * M, line, [first, second], "lr") == 1e-4
    assert course.late([first], [], 100 * M) == [] and course.late([first], [], 100 * M + 1) == [first] and course.late([first], [first], 200 * M) == []

    with tempfile.TemporaryDirectory() as state:
        command = lambda *a: subprocess.run([sys.executable, "-I", "-B", course.__file__, a[0], state, *a[1:]], capture_output=True, text=True)  # noqa: E731
        at = {"four-seed1": 80 * M, "four-seed2": 80 * M, "two-seed1": 0, "two-seed2": 0}

        def write():
            for name, frames in at.items():
                os.makedirs(os.path.join(state, "runs", name), exist_ok=True)
                with open(os.path.join(state, "runs", name, "checkpoint.json"), "w", encoding="utf-8") as f:
                    json.dump({"frames": frames}, f)

        write()
        good = ("change", "--from", str(100 * M), "--over", str(80 * M), "--entropy", "0.0025")
        assert command(*good).returncode == 2 and not os.path.exists(os.path.join(state, course.FILE)), "a change without a pause"
        open(os.path.join(state, "PAUSE"), "w").close()
        got = command(*good)
        assert got.returncode == 2 and "still saving" in got.stdout and command("stop", "two-seed1").returncode == 2 and not os.path.exists(os.path.join(state, course.FILE)), "a change while the runs save"
        open(os.path.join(state, "CARD-FREE"), "w").close()
        for bad in (("change", "--from", str(79 * M), "--entropy", "0.003"), ("change", "--from", str(100 * M)), ("change", "--from", str(100 * M), "--entropy", "3"), ("go", "nobody")):
            got = command(*bad)
            assert got.returncode == 2 and not os.path.exists(os.path.join(state, course.FILE)), (bad, got.stdout)
        assert command(*good).returncode == 0 and course.read(state)["changes"][0]["entropy"] == 0.0025

        # A stopped run doesn't stand in the way of a change, and can't go on past one that it never had.
        at.update({"two-seed1": 160 * M, "two-seed2": 160 * M})
        write()
        later = ("change", "--from", str(120 * M), "--entropy", "0.002")
        assert command(*later).returncode == 2 and command("stop", "two-seed1").returncode == 0 and command(*later).returncode == 2, "a run that goes on was passed over"
        with open(os.path.join(state, "runs", "two-seed2", "halted.json"), "w", encoding="utf-8") as f:
            json.dump({"why": "a fault"}, f)
        assert command(*later).returncode == 0 and len(course.read(state)["changes"]) == 2
        assert command("go", "two-seed1").returncode == 2 and command("go", "four-seed1").returncode == 0 and command("stop", "two-seed1").returncode == 0
        os.remove(os.path.join(state, "runs", "two-seed2", "halted.json"))
        os.remove(os.path.join(state, course.FILE))

        # Whose turn it is: one arm's pair after the other, each to 40M frames, half way down the line of the learning rate.
        names = settings.FULL.names
        assert names == ["levels4-seed1", "levels4-seed2", "points4-seed1", "points4-seed2", "free4-seed1", "free4-seed2"] and settings.SCALES["full-2"].names[0] == "levels2-seed1", names
        a, b, c, d, e, f = names
        ctx = types.SimpleNamespace(state=state, scale=settings.FULL, runs={settings.run_name(*r): r for r in settings.FULL.runs}, run_dir=lambda n: os.path.join(state, "runs", n), path=lambda *p: os.path.join(state, *p))
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx, s.trainers = ctx, types.SimpleNamespace(running={})
        turns = lambda: [(n, u // M) for n, u in s.next_up()]  # noqa: E731
        at.clear()
        at.update(dict.fromkeys(names, 0))
        write()
        assert turns() == [(n, 40) for n in names], turns()
        at.update({a: 40 * M + 5, b: 40 * M + 5, c: 30 * M})
        write()
        s.trainers.running = {c: 1}
        assert turns() == [(d, 40), (e, 40), (f, 40)], turns()
        s.trainers.running = {}
        at.update(dict.fromkeys(names, 40 * M + 5))
        write()
        assert turns() == [], "a run goes on past 40M frames by itself"
        assert command("go", a, "--until", str(80 * M)).returncode == 0 and command("go", b, "--until", str(80 * M)).returncode == 0
        assert turns() == [(a, 80), (b, 80)], turns()
        at.update({a: 80 * M + 5})
        write()
        assert turns() == [(b, 80)] and command("go", a).returncode == 0 and turns() == [(b, 80), (a, 160)], turns()
        with open(os.path.join(state, "runs", b, "halted.json"), "w", encoding="utf-8") as g:
            json.dump({"why": "a fault"}, g)
        assert turns() == [(a, 160)] and abs(course.value(40 * M, line, [], "lr") - 1.75e-4) < 1e-15
    return "15 values, 10 refusals and 6 line-ups"

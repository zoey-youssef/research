"""The run from 40M to 80M frames: it trains by 2026-12-28-batsugun-alone's own code and settings; the start from the stored states; the time limit; the speed the training needs. With parts of
2026-12-29-two-games-let-go's checks/check_let_go.py."""

import dataclasses
import importlib.util
import os
import sys
import tempfile
import time
import types

KIND = "reference, planted fault"
WHAT = "every file but the ones named here is 2026-12-28-batsugun-alone's, and every setting that shapes the training equals the one in its file; a damaged, changed or other agent's stored state, or a log with a gap, begins nothing; the time limit counts all that came before the training, once"

ALONE = "2026-12-28-batsugun-alone"
OTHER = {
    "main.py", "boss/begin.py", "boss/pausing.py", "boss/scheduler.py", "boss/settings.py", "boss/shared.py", "boss/smoke.py", "boss/stage.py", "boss/trainer.py",
    "checks/check_games.py", "checks/check_longer.py", "checks/check_same.py", "checks/check_shared.py",
}
"""The files of src/ that differ from that experiment's; of the two that training runs through, settings.py is compared below and trainer.py differs in the words of its records."""
SCALE = {"early", "ends_at", "tests", "keep", "stop", "start"}
"""The fields of `Scale` that differ: where it begins and ends, and what is saved, tested and filmed on the way."""
NAMES = ("PIECE", "PICTURES", "UNIT", "REWARD", "RULES", "REWARD_SCALE", "KILL_STAGES", "RATE", "RATE_THEN", "ENTROPY", "GAME", "PROTOCOL")


def changed(now, was):
    """[the settings that shape the training and differ]: `changed_settings` in plan.md."""
    a, b = (dataclasses.asdict(s.SCALES["full-4"]) for s in (now, was))
    out = ["Scale." + k for k in sorted({*a, *b} - SCALE) if a.get(k) != b.get(k)] + ["Arm." + k for k, v in dataclasses.asdict(was.FOUR).items() if dataclasses.asdict(now.FOUR).get(k) != v]
    out += [k for k in NAMES if getattr(now, k) != getattr(was, k)]
    return out + (["ppo_config"] if now.ppo_config(now.FULL, now.FOUR) != was.ppo_config(was.FULL, was.FOUR) else [])


def same():
    from boss import progress, settings

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    there = os.path.join(os.path.dirname(os.path.dirname(here)), ALONE, "src")
    files = lambda d: {os.path.relpath(os.path.join(at, f), d).replace(os.sep, "/") for at, _, fs in os.walk(d) for f in fs if f.endswith(".py")}  # noqa: E731
    mine, its = files(here), files(there)
    assert mine - its <= OTHER and not its - mine, (mine ^ its)
    differ = {f for f in mine & its if progress.sha256(os.path.join(here, f)) != progress.sha256(os.path.join(there, f))}
    assert differ <= OTHER, "changed, and not named: %s" % sorted(differ - OTHER)
    spec = importlib.util.spec_from_file_location("alone_settings", os.path.join(there, "boss", "settings.py"))
    was = sys.modules["alone_settings"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(was)
    assert changed(settings, was) == [], changed(settings, was)
    made = types.SimpleNamespace(**{k: getattr(settings, k) for k in dir(settings) if not k.startswith("__")})
    made.RATE_THEN = 2e-4
    made.SCALES = {"full-4": dataclasses.replace(settings.FULL, check=40 * settings.M)}
    assert changed(made, was) == ["Scale.check", "RATE_THEN"], "a changed line of the learning rate isn't noticed"
    f, m = settings.FULL, settings.MEASURE
    assert f.start == 40_001_536 and f.start >= was.FULL.ends_at > f.start - settings.PER and f.ends_at == f.check == m.check == 80 * settings.M, "it doesn't begin where the stored runs ended"
    marks = [f.start, *f.marks(f.start, f.ends_at)]
    assert marks[-2:] == [79_500_000, 80_000_000] == list(f.tests) and max(b - a for a, b in zip(marks, marks[1:])) <= 5 * settings.M and set(f.keep) < set(marks), marks
    assert m.ends_at == f.start + 30 * settings.PER and m.names == f.names
    return len(mine - OTHER)


def refused(f):
    from boss import begin

    try:
        f()
    except begin.Refused:
        return True
    return False


def stored():
    """The start from a stored state on made-up files, and every way in which one is refused."""
    from boss import begin, progress, settings

    f, names = settings.SCALES["smoke-longer"], ("four-seed1", "four-seed2")
    assert f.names == settings.FULL.names == list(names) == list(begin.STATES) and f.start == 320
    n = 0
    with tempfile.TemporaryDirectory() as folder:
        was = os.path.join(folder, "was")
        at = lambda *p: os.path.join(was, "runs", "four-seed1", *p)  # noqa: E731
        states = {}
        for run in names:
            rd = os.path.join(was, "runs", run)
            progress.write_text(os.path.join(rd, "checkpoint.pt"), "the whole state of " + run)
            progress.write_json(os.path.join(rd, "checkpoint.json"), {"state": "s" + run, "iteration": 5, "frames": 320, "changes": []})
            progress.append(os.path.join(rd, "curve.jsonl"), *({"iteration": k} for k in range(1, 6)))
            progress.append(os.path.join(rd, "feed.jsonl"), *({"iteration": k} for k in (2, 4)))
            progress.append(os.path.join(rd, "episodes.jsonl"), *({"global_step": k} for k in (50, 80, 81)))
            states[run] = {"sha256": progress.sha256(os.path.join(rd, "checkpoint.pt")), "state": "s" + run}
        before = begin.hashes(was, f)
        assert len(before) == 10
        look = lambda scale=f, states=states: begin.look(was, scale, states)  # noqa: E731
        look()

        def ctx(name, began=True):
            state = os.path.join(folder, name)
            return types.SimpleNamespace(d={"began": {"state": was, "states": states} if began else None}, scale=f, state=state, runs={settings.run_name(*r): r for r in f.runs}, run_dir=lambda n: os.path.join(state, "runs", n), log=lambda _: None)

        for path, text in (
            ("checkpoint.pt", lambda x: x[:-1] + "?"), ("checkpoint.pt", lambda x: x[:-3]), ("checkpoint.json", lambda x: x.replace("sfour-seed1", "sfour-seed2")), ("checkpoint.json", lambda x: x.replace("320", "256")),
            ("curve.jsonl", lambda x: x.replace('{"iteration": 3}\n', "")), ("curve.jsonl", lambda x: x + '{"iteration": 6}\n'), ("feed.jsonl", lambda x: x[: x.rindex("{")] + '{"iteration": 6}\n'), ("episodes.jsonl", None),
        ):
            with open(at(path), encoding="utf-8", newline="") as g:
                good = g.read()
            if text:
                assert text(good) != good, path
                progress.write_text(at(path), text(good))
            else:
                os.remove(at(path))
            c = ctx("spoilt")
            assert refused(look) and refused(lambda c=c: begin.begin(c)) and not os.path.exists(os.path.join(c.state, "runs")), "a run began from a spoilt %s" % path
            progress.write_text(at(path), good)
            n += 1
        assert begin.hashes(was, f) == before
        assert refused(lambda: look(states={**states, "four-seed1": states["four-seed2"]})), "the other agent's state was taken"
        assert refused(lambda: look(dataclasses.replace(f, start=256)))
        progress.write_json(at("halted.json"), {"why": "x"})
        assert refused(look), "a run that a fault had stopped goes on"
        os.remove(at("halted.json"))
        c = ctx("new")
        half = c.run_dir("four-seed1")  # cut off while it was copied
        progress.write_text(os.path.join(half, "curve.jsonl"), "half")
        begin.begin(c)
        for name in names:
            rd = c.run_dir(name)
            assert progress.sha256(os.path.join(rd, "checkpoint.pt")) == states[name]["sha256"] and progress.read_json(os.path.join(rd, "checkpoint.json"))["state"] == "s" + name and len(progress.read_jsonl(os.path.join(rd, "curve.jsonl"))) == 5
            assert [r["global_step"] for r in progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))] == [50, 80], "games that ended after the state"
        progress.append(os.path.join(half, "curve.jsonl"), {"iteration": 6})
        begin.begin(c)  # a start after that touches nothing
        assert len(progress.read_jsonl(os.path.join(half, "curve.jsonl"))) == 6
        os.remove(os.path.join(half, begin.NOTE))
        progress.append(os.path.join(half, "resumes.jsonl"), {"iteration": 5})
        assert refused(lambda: begin.begin(c)), "a run that has trained was begun again"
        assert refused(lambda: begin.begin(ctx("none", began=False))), "a run without a stored state began from nothing"
        assert begin.hashes(was, f) == before, "the stored folder was written to"
    assert len({x for s in begin.STATES.values() for x in s.values()}) == 4 and all(len(x) == 64 for s in begin.STATES.values() for x in s.values())
    return n + 5


def hours():
    """The time limit: what came before the training counts once, and a pause doesn't."""
    from boss import progress, scheduler, settings, stage

    with tempfile.TemporaryDirectory() as runs:
        put = lambda x, *p: progress.write_json(os.path.join(runs, *p), x)  # noqa: E731
        put({"minutes": 5.0}, "pause-made-up.json")
        put({"passed": False}, "pause-live.json")
        put({"minutes": 10.0}, "measured-%s.json" % settings.PAIR)
        assert stage.spent_min(runs, 0) == 15, "a number that was forgotten counts as none"
        assert stage.spent_min(runs, 40) == 40, "this folder's checks count twice"
        state = os.path.join(runs, "state")
        left = stage.work_s(runs, state, time.time() - 60, 40)
        assert settings.HOURS == 5 and abs(left - (5 * 3600 - 41 * 60)) < 2, left
        assert stage.work_s(runs, state, time.time(), 90) == left, "another limit at the next start"
        assert stage.work_s(runs, os.path.join(runs, "late"), time.time(), 400) == 0
        s = scheduler.Scheduler.__new__(scheduler.Scheduler)
        s.ctx = types.SimpleNamespace(state=os.path.join(runs, "tick"), d={"work_s": 100.0, "deadline": None, "device": "cpu"}, scale=types.SimpleNamespace(status_every_s=1e9))
        s.by_hand, s.in_use, s.guard, s.last_status = lambda: None, lambda: None, types.SimpleNamespace(tripped=None), time.time() + 1e6
        s.trainers, s.last_gpu = types.SimpleNamespace(running={}), time.time() + 1e6
        for worked, over in ((99.9, False), (100.0, True)):
            s.clock = types.SimpleNamespace(worked=worked, tick=lambda _: None)
            try:
                s.tick()
                assert not over, "it goes on past its time"
            except scheduler.Stop as e:
                assert over and (e.outcome, e.code) == (scheduler.TIME_UP, settings.TIME_EXIT), e


def run(smoke):
    n = same()
    m = stored()
    hours()
    return "%d files as they were, 0 changed settings, %d bad starts refused, the time limit" % (n, m)

"""The pairs train by 2026-12-28-batsugun-alone's own code and settings, whose two agents are two of the four fresh ones (plan.md, "When the stored fresh agents count"); a pair's time limit. The start from
stored whole states, which no pair here uses, is kept and checked as 2026-12-29-batsugun-longer had it."""

import dataclasses
import importlib.util
import os
import sys
import tempfile
import time
import types

KIND = "reference, planted fault"
WHAT = "every file but the ones named here is 2026-12-28-batsugun-alone's, and every setting that shapes the training equals the one in its file, for every pair, and a changed one is noticed; a damaged, changed or other agent's stored whole state begins nothing; a pair's time limit is its own, is kept over starts and doesn't count pauses"

ALONE = "2026-12-28-batsugun-alone"
OTHER = {
    "main.py", "boss/begin.py", "boss/device.py", "boss/drift.py", "boss/marks.py", "boss/pausing.py", "boss/reference.py", "boss/scheduler.py", "boss/settings.py", "boss/shared.py", "boss/smoke.py", "boss/stage.py", "boss/start.py", "boss/starts.py",
    "boss/trainer.py", "boss/trainers.py", "checks/check_games.py", "checks/check_longer.py", "checks/check_same.py", "checks/check_shared.py", "checks/check_far.py", "checks/check_marks.py",
}
"""The files of src/ that differ from that experiment's, or that it didn't have. Of those that training runs through, settings.py is compared below, and trainer.py differs in the start from a stored network,
the drift's log and its records' words: the control (`boss.reference`) shows on the card that agents from nothing train as that experiment's did, bit for bit. The learner, the games, the reward and the
network are that experiment's files."""
SCALE = {"runs", "early", "ends_at", "tests", "keep", "stop", "start", "drift"}
"""The fields of `Scale` that may differ: the seeds; the five that come from the run's length (its end, the marks on the way, the test games' marks, the networks kept, the stop mark); and two that the stored
agents' experiment didn't have, of which ``start`` must be 0 (from nothing) and ``drift`` only logs."""
NAMES = ("PIECE", "PICTURES", "UNIT", "REWARD", "RULES", "REWARD_SCALE", "KILL_STAGES", "RATE", "RATE_THEN", "ENTROPY", "GAME", "PROTOCOL")


def changed(now, was):
    """[the settings that shape the training and differ]: `changed_settings` in plan.md."""
    b, out = dataclasses.asdict(was.SCALES["full-4"]), []
    for name in sorted(n for n in now.SCALES if n[5:] in now.PAIRS):
        a = dataclasses.asdict(now.SCALES[name])
        out += ["%s: Scale.%s" % (name, k) for k in sorted({*a, *b} - SCALE) if a.get(k) != b.get(k)] + ["%s: Scale.start" % name] * bool(a["start"])
    out += ["Arm." + k for k, v in dataclasses.asdict(was.FOUR).items() if dataclasses.asdict(now.FOUR).get(k) != v]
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
    made.SCALES = {"full-taught": dataclasses.replace(settings.SCALES["full-taught"], check=10 * settings.M), "full-fresh": dataclasses.replace(settings.FULL, start=8192)}
    assert changed(made, was) == ["full-fresh: Scale.start", "full-taught: Scale.check", "RATE_THEN"], "a changed line of the learning rate, or a start that isn't from nothing, isn't noticed"
    f, m, c = settings.FULL, settings.MEASURE, settings.CONTROL
    assert {n: tuple(s for _, s in p.runs) for n, p in settings.PAIRS.items()} == {"taught": (5, 6), "untaught": (7, 8), "fresh": (3, 4), "again": (9, 10), "control": (1, 2)}, "the seeds aren't the plan's"
    assert all("full-" + n in settings.SCALES and "measure-" + n in settings.SCALES for n in settings.PAIRS) and settings.SCALES["full-fresh"] == f
    assert all(settings.SCALES["full-" + n].names == [settings.run_name(*r) for r in p.runs] and (p.carry == "encoder") == bool(p.sources) for n, p in settings.PAIRS.items())
    assert f.start == 0 and f.ends_at == 10 * settings.M and f.check == was.FULL.check == 80 * settings.M and f.marks(0, f.ends_at) == [5 * settings.M, 10 * settings.M] == list(f.keep) and f.tests == ()
    assert c.runs == was.FULL.runs and c.ends_at == 100 * settings.PER == 2 * c.feed_every * settings.PER and c.feed_every == was.FULL.feed_every and dataclasses.replace(c, runs=f.runs, ends_at=f.ends_at, early=f.early, keep=f.keep) == f
    assert m.ends_at == 30 * settings.PER and m.names == f.names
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
    assert f.names == settings.KEPT.names == list(names) == list(begin.STATES) and f.start == 320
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
    """A pair.s time limit: its own, kept over starts, and the scheduler ends the pair when the time that it worked reaches it."""
    from boss import progress, scheduler, settings, stage

    with tempfile.TemporaryDirectory() as runs:
        put = lambda x, *p: progress.write_json(os.path.join(runs, *p), x)  # noqa: E731
        state = os.path.join(runs, "state")
        assert stage.work_s(state, "taught") == 6000.0 == 60 * settings.PAIR_MIN and stage.work_s(os.path.join(runs, "c"), "control") == 1200.0, "a pair's limit isn't the plan's 100 minutes"
        put({"pair": "taught", "work_s": 77.0}, "state", "hours.json")
        assert stage.work_s(state, "taught") == 77.0, "another limit at the next start"
        assert {p.minutes for n, p in settings.PAIRS.items() if n in settings.TRAINED} == {100.0}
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
    return "%d files as they were, 0 changed settings in %d pairs, %d bad starts from whole states refused, the time limit" % (n, 5, m)

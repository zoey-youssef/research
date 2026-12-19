"""What holds a run back, with the scheduler's own training loop over stand-in trainers on a clock of their own:
a failed phase 1, a run that fails, and the projection against the budget, before the first run and after it."""

import os
import tempfile

KIND = "assertion"
WHAT = "a shake-down's projection on the plan's limit goes on and one over it stops before any run; runs slowing down until the projection passes the budget start no new run, let the two going finish, and end in a stop that a resume keeps (finishing an interrupted run) and --accept-projection lifts; a failed phase 1 keeps only the arms that start from it waiting, for that seed, and a run that isn't finite or whose trainer dies a fourth time only itself, until --release names that failure, and a resume that repeats it doesn't release a later one; at the planned speed all 18 start; a scheduler that ignores the budget fails"


class Stand:
    """Trainers that train ``sps(n)`` steps a second once ``n`` runs have started, on the clock
    ``now``, with no process. ``codes``: {name: exit codes it ends with first}."""

    def __init__(self, ctx, now, sps, progress):
        self.ctx, self.now, self.sps, self.progress = ctx, now, sps, progress
        self.running, self.started, self.codes = {}, [], {}

    def start(self, job):
        rd = self.ctx.run_dir(job["name"])
        if not os.path.exists(os.path.join(rd, "begun")):
            self.started.append(job["name"])
        os.makedirs(rd, exist_ok=True)
        self.running[job["name"]] = {"rd": rd}

    def advance(self, seconds):
        import json

        self.now[0] += seconds
        n = sum(os.path.exists(os.path.join(self.ctx.path("runs"), d, "begun")) for d in os.listdir(self.ctx.path("runs")))
        for t in self.running.values():
            path = os.path.join(t["rd"], "curve.jsonl")
            at = (self.progress.read_jsonl(path) or [{"global_step": 0}])[-1]["global_step"]
            step = min(self.ctx.scale.schedule_steps, at + self.sps(n) * seconds)
            with open(path, "a", encoding="utf-8") as f:
                f.write("".join(json.dumps({"global_step": step, "sps_recent": self.sps(n), "t": 1e12 + self.now[0]}) + "\n" for _ in range(20)))

    def poll(self):
        self.advance(3600.0)
        out = []
        for name, t in list(self.running.items()):
            if self.codes.get(name):
                del self.running[name]
                out.append((name, self.codes[name].pop(0)))
            elif self.progress.read_jsonl(os.path.join(t["rd"], "curve.jsonl"))[-1]["global_step"] >= self.ctx.scale.schedule_steps:
                self.progress.write_json(os.path.join(t["rd"], "done.json"), {})
                del self.running[name]
                out.append((name, 0))
        return out

    def stop(self, wait_s):
        self.running.clear()
        return []


class Pool:
    size = 1

    def pending(self):
        return []

    def pump(self, wait_s):
        return []


def run(smoke):
    from gthrun import memguard

    import context
    import demo_set
    import games
    import progress
    import scheduler
    import settings

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"

    class Blind(scheduler.Scheduler):
        def startable(self):
            return self.ctx.runs

    def make(tmp, now, sps, cls=scheduler.Scheduler, accept=False, release=()):
        d = {
            "id": "check", "commit": "", "scale": "full", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"),
            "device": "cpu", "budget_min": settings.BUDGET_MIN, "shakedown_min": settings.SHAKEDOWN_MIN, "silence_s": 60.0, "baselines": {}, "hooks": {}, "release": list(release), "accept_projection": accept,
            "held_out": demo_set.HELD_OUT,
        }
        ctx = context.Context(d)
        ctx.log = lambda line: None
        s = cls(ctx, memguard.MemoryGuard(10**12, ctx.log), wall_fn=lambda: now[0], beat_fn=lambda: None, trainers=Stand(ctx, now, sps, progress))
        s.make_pool = lambda n: setattr(s, "pool", Pool())
        s.scan = s.status = lambda: None
        s.missing = lambda runs: []
        s.redo_delivery = lambda name: None
        s.memory = lambda: {}
        return s

    def shaken(s, projected, failed=()):
        """As the shake-down and phase 1 leave the folder."""
        progress.write_json(s.ctx.path("shakedown.json"), {"pairs": {}, "sps": {a: 900.0 for a in settings.ARMS}, "game_s": 10.0, "projected_min": projected})
        for p in s.ctx.phase1s:
            measure = {"ce": 1.0, "ce_constant": 1.0, "value_error": 1.0, "value_error_constant": 1.0, "parts": {k: {"ce": 1.0, "ce_frequencies": 1.0} for k in ("direction", "shot")}}
            told = {"passed": p not in failed, "recorded": {"learned": 1, "valid": 1}, "picked": {"update": 1}, "held_out": measure, "blind": measure, "against_blind": {"margin": 0.0, "interval": [0.0, 0.0]}, "gamma": 0.995}
            progress.write_json(os.path.join(s.ctx.run_dir(settings.run_name(*p)), "phase1.json"), told)

    def ends(*fns):
        try:
            for fn in fns:
                fn()
        except scheduler.Stop as e:
            return e.outcome, e.code
        return "done", 0

    # A pair that trains 1,900 steps/s together takes as long however the two share it.
    lop = settings.pair_speeds(dict({a: 950.0 for a in settings.ARMS}, L=600.0, R=1300.0))
    assert lop == {a: 950.0 for a in settings.ARMS}, lop
    minutes = settings.projected_min({("L", 1): 19e6, ("R", 1): 19e6}, lop, 2, 0.0, 0, 1.0, 0)
    assert abs(minutes - settings.RESULTS_MIN - 38e6 / 1900 / 60) < 1e-6, minutes

    over, held = ("over-projection", settings.PROJECTION_EXIT), ("runs-held", settings.PHASE1_EXIT)
    steady, slowing = (lambda n: 900.0), (lambda n: 900.0 if n < 7 else 400.0)
    finished = lambda s: [n for n in (settings.run_name(*r) for r in s.ctx.runs) if s.finished(n)]  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        s = make(os.path.join(tmp, "a"), [0.0], steady)
        shaken(s, settings.SHAKEDOWN_MIN + 1)
        assert ends(s.shake_down) == over and not os.path.exists(s.ctx.path("parallel.json"))
        shaken(s, settings.SHAKEDOWN_MIN)
        assert ends(s.shake_down, s.imitate, s.train) == ("done", 0) and s.parallel == 2 and len(s.trainers.started) == 18, s.trainers.started

        now = [0.0]
        s = make(os.path.join(tmp, "b"), now, slowing)
        shaken(s, 4000)
        assert ends(s.shake_down, s.imitate, s.train) == over
        started = s.trainers.started
        assert 7 <= len(started) <= 10 and all(s.finished(n) for n in started), started
        assert now[0] / 60 < settings.BUDGET_MIN, "the stop came after the budget was spent"
        # An interrupted run is one already going: the resume finishes it and starts nothing.
        os.remove(os.path.join(s.ctx.run_dir(started[-1]), "done.json"))
        os.remove(os.path.join(s.ctx.run_dir(started[-1]), "curve.jsonl"))
        s = make(os.path.join(tmp, "b"), now, steady)
        assert ends(s.train) == over and s.trainers.started == [] and s.finished(started[-1])
        s = make(os.path.join(tmp, "b"), now, steady, accept=True)
        assert ends(s.train) == ("done", 0) and len(s.trainers.started) == 18 - len(started)

        # A failed phase 1 holds the arms that start from it, that seed's only. Two runs fail by themselves.
        now = [0.0]
        s = make(os.path.join(tmp, "held"), now, steady)
        shaken(s, 4000, failed=[("P999", 1), ("P995", 2)])
        s.trainers.codes = {"V-seed1": [memguard.NONFINITE_EXIT], "L-seed3": [41] * 4, "R-seed3": [41] * 3}
        assert ends(s.shake_down, s.imitate, s.train) == held
        waits = {"GLR-seed1", *("%s-seed2" % a for a in ("C", "V", "L", "R", "LR")), "V-seed1", "L-seed3"}
        assert set(s.held()) == waits | {"P999-seed1", "P995-seed2"} and set(finished(s)) == {settings.run_name(*r) for r in s.ctx.runs} - waits, (s.held(), finished(s))
        s = make(os.path.join(tmp, "held"), now, steady, release=["P999-seed1:1", "L-seed3:1"])
        s.trainers.codes = {"L-seed3": [41] * 3}  # its deaths are forgiven, not its future ones
        assert ends(s.imitate, s.train) == held and {"GLR-seed1", "L-seed3"} <= set(finished(s)) and len(finished(s)) == 12
        # A clock of its own: the stand-in's whole hours add up over three rounds to more than the budget.
        s = make(os.path.join(tmp, "held"), [0.0], steady, release=["P995-seed2:1", "V-seed1:1", "P999-seed1:1"])
        assert ends(s.imitate, s.train) == ("done", 0) and len(finished(s)) == 18

        # The same --release on every resume: the first failure goes on, the second waits until it is named itself.
        s = make(os.path.join(tmp, "twice"), [0.0], steady)
        for why, names, waits in (("first", ["L-seed2:2"], True), (None, ["L-seed2:1"], False), (None, ["L-seed2:1"], False), ("second", ["L-seed2:1"], True), (None, ["L-seed2:1"], True), (None, ["L-seed2:1", "L-seed2:2"], False)):
            if why:
                s.fail("L-seed2", why)
            s.ctx.d["release"] = names
            s.release()
            assert (s.failure("L-seed2") is not None) == waits, (why, names, s.failure("L-seed2"))
        assert [x["why"] for x in s.releases("L-seed2")] == ["first", "second"]
        for bad in ("L-seed2", "L-seed2:0", "L-seed9:1", "L-seed2:x", ":1"):
            try:
                settings.release_of(bad)
            except ValueError:
                continue
            raise AssertionError("--release %s was taken" % bad)

        s = make(os.path.join(tmp, "c"), [0.0], slowing, cls=Blind)
        shaken(s, 4000)
        assert ends(s.shake_down, s.imitate, s.train) != over, "the planted mistake wasn't found"
    return "the slowed run stopped after %d of 18 runs, at the projection, not the budget; a failed phase 1 and two failed runs held 8; the planted mistake found" % len(started)

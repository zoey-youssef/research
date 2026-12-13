"""plan.md, "Plan changes": a cell held by a failed phase 1, and the projection against the budget, before the first run and after it,
with the scheduler's own training loop over stand-in trainers on a clock of their own."""

import os
import tempfile

KIND = "assertion"
WHAT = "a measured projection on the budget goes on and one over it stops before any run; runs slowing down until the projection passes the budget start no new run, let the two going finish, and end in a stop that a resume keeps (finishing an interrupted run) and --accept-projection lifts; a run whose phase 1 failed keeps its cell's three runs waiting while the other nine train, until --release; at the planned speed all 12 start; a scheduler that ignores the budget fails"


class Stand:
    """Trainers that train ``sps(n)`` steps a second once ``n`` runs have started, on the clock
    ``now``, with no process."""

    def __init__(self, ctx, now, sps, progress):
        self.ctx, self.now, self.sps, self.progress = ctx, now, sps, progress
        self.running, self.started = {}, []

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
            step = min(self.ctx.scale.total, at + self.sps(n) * seconds)
            with open(path, "a", encoding="utf-8") as f:
                f.write("".join(json.dumps({"global_step": step, "sps_recent": self.sps(n), "t": 1e12 + self.now[0]}) + "\n" for _ in range(20)))

    def poll(self):
        self.advance(3600.0)
        out = []
        for name, t in list(self.running.items()):
            if self.progress.read_jsonl(os.path.join(t["rd"], "curve.jsonl"))[-1]["global_step"] >= self.ctx.scale.total:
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
    import games
    import progress
    import scheduler
    import settings

    core = os.environ.get("GUNBIRD_2X2_TESTCORE")
    assert core, "GUNBIRD_2X2_TESTCORE is unset (run.sh sets it)"

    class Blind(scheduler.Scheduler):
        def startable(self):
            return self.ctx.runs

    def make(tmp, now, sps, cls=scheduler.Scheduler, accept=False, release=()):
        d = {
            "id": "check", "commit": "", "scale": "full", "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core), "state": os.path.join(tmp, "state"), "progress": os.path.join(tmp, "progress"),
            "device": "cpu", "budget_min": settings.BUDGET_MIN, "silence_s": 60.0, "baselines": {}, "hooks": {}, "release": list(release), "accept_projection": accept, "force_parallel": None,
        }
        ctx = context.Context(d)
        ctx.log = lambda line: None
        s = cls(ctx, memguard.MemoryGuard(10**12, ctx.log), wall_fn=lambda: now[0], beat_fn=lambda: None, trainers=Stand(ctx, now, sps, progress))
        s.make_pool = lambda n: setattr(s, "pool", Pool())
        s.scan = s.status = lambda: None
        s.missing = lambda runs: []
        s.redo_delivery = lambda name: None
        return s

    def measured(s, projected):
        speeds = {"stack": 340.0, "lstm": 250.0}
        progress.write_json(s.ctx.path("measure.json"), {"alone": {n + "-kick": {"sps": v * 2 / 1.3} for n, v in speeds.items()}, "together": {"combined": 1.3}, "problems": [], "parallel": 2, "sps": speeds, "projected_min": projected})

    def ends(fn):
        try:
            fn()
        except scheduler.Stop as e:
            return e.outcome, e.code
        return "done", 0

    over = ("over-projection", settings.PROJECTION_EXIT)
    steady, slowing = (lambda n: 300.0), (lambda n: 300.0 if n < 5 else 120.0)
    with tempfile.TemporaryDirectory() as tmp:
        s = make(os.path.join(tmp, "a"), [0.0], steady)
        measured(s, settings.BUDGET_MIN + 1)
        assert ends(s.measure) == over and not os.path.exists(s.ctx.path("parallel.json"))
        measured(s, settings.BUDGET_MIN)
        assert ends(s.measure) == ("done", 0) and s.parallel == 2
        assert ends(s.train) == ("done", 0) and len(s.trainers.started) == 12, s.trainers.started

        now = [0.0]
        s = make(os.path.join(tmp, "b"), now, slowing)
        measured(s, 4000)
        assert ends(s.measure) == ("done", 0) and ends(s.train) == over
        started = s.trainers.started
        assert 5 <= len(started) <= 6 and all(s.finished(n) for n in started), started
        assert now[0] / 60 < settings.BUDGET_MIN, "the stop came after the budget was spent"
        # An interrupted run is one already going: the resume finishes it and starts nothing.
        os.remove(os.path.join(s.ctx.run_dir(started[-1]), "done.json"))
        os.remove(os.path.join(s.ctx.run_dir(started[-1]), "curve.jsonl"))
        s = make(os.path.join(tmp, "b"), now, steady)
        assert ends(s.train) == over and s.trainers.started == [] and s.finished(started[-1])
        s = make(os.path.join(tmp, "b"), now, steady, accept=True)
        assert ends(s.train) == ("done", 0) and len(s.trainers.started) == 12 - len(started)

        # One failed phase 1 holds its cell, all three seeds of it, and nothing else.
        now = [0.0]
        s = make(os.path.join(tmp, "held"), now, steady)
        measured(s, 4000)
        assert ends(s.measure) == ("done", 0)
        for seed, passed in ((1, True), (2, False), (3, True)):
            for cell in ("stack-kick", "lstm-kick"):
                progress.write_json(os.path.join(s.ctx.run_dir("%s-seed%d" % (cell, seed)), "phase1.json"), {"passed": passed or cell == "stack-kick", "recorded": {"learned": 1, "valid": 1}, "held_out": {"update": 1, "ce": 1.0, "ce_frequencies": 1.0, "margin": 0.0, "margin_interval": [0.0, 0.0], "parts": {k: {"ce": 1.0, "ce_frequencies": 1.0} for k in ("direction", "shot")}}})
        assert ends(s.train) == ("phase1-held", settings.PHASE1_EXIT) and s.held() == ["lstm-kick"]
        done = [n for n in (settings.run_name(*r) for r in s.ctx.runs) if s.finished(n)]
        assert len(done) == 9 and not any(n.startswith("lstm-kick") for n in done), done
        s = make(os.path.join(tmp, "held"), now, steady, release=["lstm-kick"])
        assert ends(s.train) == ("done", 0) and all(s.finished(settings.run_name(*r)) for r in s.ctx.runs)

        s = make(os.path.join(tmp, "c"), [0.0], slowing, cls=Blind)
        measured(s, 4000)
        assert ends(s.measure) == ("done", 0) and ends(s.train) != over, "the planted mistake wasn't found"
    return "the slowed run stopped after %d of 12 runs, at the projection, not the budget; the planted mistake found" % len(started)

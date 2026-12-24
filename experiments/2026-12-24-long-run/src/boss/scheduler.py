"""The training's one long-lived process: it tries the start points, trains both runs side by side, pauses and goes on (`boss.control`), and stops a run, or pauses both, where
plan.md says ("Pausing, restarts and faults"). All it knows is on disk, so `Scheduler.run` started again goes on where it was, and stays paused if it was. It plays no games: the Mac does. Torch-free."""

from __future__ import annotations

import os
import subprocess
import time
import traceback

from gthrl.evalpool import EvalPool
from gthrl.speed import times
from gthrun import memguard

from scoring import stages

from . import control, marks, progress, settings, tail, tasks
from .trainers import Trainers, record_death

GB = 1e9
POLL_S = 0.25
DONE = "done"
LEAVE_S = settings.GUARD_GRACE_S - 20


class Stop(Exception):
    def __init__(self, outcome, code, why):
        super().__init__(why)
        self.outcome, self.code = outcome, code


NVIDIA_SMI = ["nvidia-smi"]


def gpu_used_gb():
    """The GPU memory in use by everything, as the driver says, or None when it doesn't answer."""
    try:
        out = subprocess.run([*NVIDIA_SMI, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=10).stdout
        return float(out.split()[0]) * 1.048576e6 / GB
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def in_a_row(deaths):
    """How many of a run's last deaths came without a new checkpoint between them. ``deaths``: the rows of its ``deaths.jsonl``."""
    n = 0
    while n < len(deaths) and deaths[-1 - n]["checkpoint"] == deaths[-1]["checkpoint"]:
        n += 1
    return n


class Scheduler:
    """``guard``: a started `memguard.MemoryGuard`. ``beat_fn()`` records this invocation's time; ``free_fn(path)``: the disk free, in GB; ``used_fn()``: `gpu_used_gb`."""

    def __init__(self, ctx, guard, *, beat_fn, free_fn=stages.free_gb, used_fn=gpu_used_gb):
        self.ctx, self.guard, self.log = ctx, guard, ctx.log
        self.beat_fn, self.free_fn, self.used_fn = beat_fn, free_fn, used_fn
        os.makedirs(ctx.path("runs"), exist_ok=True)
        self.trainers = Trainers(ctx, silence_s=ctx.d["silence_s"])
        self.clock = control.Clock(ctx.path("clock.json"))
        self.pool, self.stage = None, "setup"
        self.last_status = self.last_gpu = 0.0
        self.gpu_now = self.gpu_peak = None
        self.gpu_over, self.judged, self.last_trial = 0, False, 0.0
        self.was_paused = control.paused(ctx.state)

    def run(self):
        """(outcome, exit code, why)."""
        try:
            self.prepare()
            self.stage = "training"
            self.train()
            self.stage = DONE
            self.status()
            return DONE, 0, ""
        except Stop as e:
            outcome, code, why = e.outcome, e.code, str(e)
        except memguard.MemoryCapExceeded as e:  # still too much with both runs gone
            outcome, code, why = "guard", memguard.GUARD_EXIT, str(e)
        finally:
            if self.trainers.running:  # an interrupt or an error of our own: save what trains
                self.trainers.stop(LEAVE_S)
            if self.pool is not None:
                self.pool.close()
            self.clock.save()
        self.alarm(outcome, why)
        self.stage = "stopped (%s)" % outcome
        self.status()
        return outcome, code, why

    def alarm(self, kind, text, run=None):
        """A line in ``alarms.jsonl``: the Mac's watch sends each one as a message."""
        self.log("ALARM (%s): %s" % (kind, text))
        progress.append(self.ctx.path("alarms.jsonl"), {"t": time.time(), "kind": kind, "run": run, "text": text})

    # What every loop looks at.

    def tick(self):
        """The limits, each of which pauses both runs, and the status."""
        paused = control.paused(self.ctx.state)
        if self.was_paused and not paused and self.was_paused["why"] == "time":
            self.clock.lift()  # going on after the limit is the answer to it
        self.was_paused = paused
        self.clock.tick(not paused)
        if self.guard.tripped is not None:
            self.fault("memory", self.guard.tripped)
            self.leave_card()
            self.guard.recover("both runs")
        limit = settings.WALL_LIMIT * 60 * self.ctx.d["budget_min"] * (1 + self.clock.lifted)
        if self.clock.worked >= limit:
            self.fault("time", "the training has taken %.0f min, %d times its budget, pauses not counted" % (self.clock.worked / 60, settings.WALL_LIMIT * (1 + self.clock.lifted)))
        if self.ctx.d["device"] == "cuda" and time.time() - self.last_gpu >= 5.0:
            self.last_gpu, self.gpu_now = time.time(), self.used_fn()
            if self.gpu_now is not None:
                self.gpu_peak = max(self.gpu_peak or 0.0, self.gpu_now)
                self.gpu_over = self.gpu_over + 1 if self.gpu_now > settings.GPU_STOP_GB and self.trainers.running else 0
                if self.gpu_over >= settings.GPU_LOOKS:
                    self.gpu_over = 0
                    self.fault("card", "%.1f GB in use on the card, over %g for %d looks" % (self.gpu_now, settings.GPU_STOP_GB, settings.GPU_LOOKS))
        if time.time() - self.last_status >= self.ctx.scale.status_every_s:
            free = self.free_fn(self.ctx.state)
            if free < settings.STOP_FREE_GB:
                self.fault("disk", "%.1f GB of disk free, under %g" % (free, settings.STOP_FREE_GB))
            self.beat_fn()
            private, resident = memguard.tree_memory(self.guard.proc)
            progress.append(self.ctx.path("memory.jsonl"), {"t": time.time(), "private_gb": round(private / GB, 3), "resident_gb": round(resident / GB, 3), "gpu_gb": self.gpu_now, "free_gb": round(free, 1), "running": sorted(self.trainers.running), "youngest_s": self.trainers.youngest()})
            self.status()

    def fault(self, why, text):
        """Pauses both runs, and says so once."""
        if control.pause(self.ctx.state, why, text):
            self.alarm(why, "both runs are paused: " + text)

    def leave_card(self):
        for name, code in self.trainers.stop(LEAVE_S):
            self.ended(name, code)

    # Before training.

    def prepare(self):
        """The agents are the recorded ones, and every start point loads and plays on this machine."""
        ctx, done = self.ctx, self.ctx.path("starts-ok.json")
        for agent in settings.AGENTS:
            path, want = os.path.join(ctx.d["agents"], agent, "checkpoint.pt"), ctx.d["agent_sha256"][agent]
            got = progress.sha256(path) if os.path.exists(path) else "no file"
            if got != want:
                raise Stop("wrong-agent", settings.STARTS_EXIT, "%s, %s: SHA-256 %s, not the recorded %s" % (agent, path, got, want))
        ctx.make_probe()
        manifest = progress.sha256(os.path.join(ctx.d["starts"], "starts.json"))
        if manifest != ctx.d["starts_sha256"]:
            raise Stop("bad-starts", settings.STARTS_EXIT, "the start points' manifest has SHA-256 %s, not %s" % (manifest, ctx.d["starts_sha256"]))
        if os.path.exists(done):
            return
        self.pool = EvalPool(workers=1, initializer=tasks.init_worker, initargs=(1,), tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)
        self.pool.submit("starts", tasks.try_starts, {"spec": ctx.spec, "starts": ctx.d["starts"]}, priority=0)
        while self.pool.pending():
            self.tick()
            for _, how, value in self.pool.pump(wait_s=POLL_S):
                if how != "done":
                    raise Stop("bad-starts", settings.STARTS_EXIT, "a start point doesn't work on this machine: %s" % value)
                self.log("the start points: %s" % value)
                progress.write_json(done, value)
        self.pool.close()
        self.pool = None

    # Training.

    def file(self, name, *p):
        return os.path.join(self.ctx.run_dir(name), *p)

    def finished(self, name):
        """Whether the run is at its end. One that is told to go further isn't."""
        path = self.file(name, "done.json")
        return os.path.exists(path) and progress.read_json(path)["step"] >= self.ctx.stop_steps

    def halted(self, name):
        path = self.file(name, "halted.json")
        return progress.read_json(path) if os.path.exists(path) else None

    def left(self):
        return [n for n in self.ctx.runs if not self.finished(n) and not self.halted(n)]

    def train(self):
        while True:
            self.tick()
            if len(self.trainers.running) > 1 and self.ctx.fire("trip"):
                with self.guard.test_cap(1):
                    self.guard.sample()
                continue
            if control.paused(self.ctx.state):
                if self.trainers.running:
                    self.log("pausing")
                    self.leave_card()
                if not control.is_free(self.ctx.state):
                    control.card_free(self.ctx.state, True)
                    self.log("paused (%s): nothing of ours is on the card" % (control.paused(self.ctx.state) or {}).get("why"))
                    self.status()
                time.sleep(POLL_S)
                continue
            control.card_free(self.ctx.state, False)
            for name, code in self.trainers.poll():
                self.ended(name, code)
            if control.paused(self.ctx.state):
                continue
            self.trial()
            left = self.left()
            for name in left:
                if name not in self.trainers.running:
                    self.trainers.start({"name": name, "pair": self.ctx.runs[name], "gpu_cap_gb": settings.GPU_CAP_GB})
                    self.log("%s started" % name)
            if not left and not self.trainers.running:
                return
            time.sleep(POLL_S)

    def trial(self):
        """Judges the trial once, when every run has passed its last step. The runs go on meanwhile, whatever comes out, an error in the judging included: a message says so. A run that
        stopped before that step means that nothing can be judged, which is said once; should it go on later, the trial is judged after all."""
        path = self.ctx.path("trial.json")
        waits = not self.judged and os.path.exists(path) and bool(progress.read_json(path).get("stopped_early"))
        if self.judged or os.path.exists(path) and not waits:
            self.judged = True
            return
        early = [n for n in self.ctx.runs if self.halted(n) and not self.past_trial(n)]
        if early:
            if not waits:
                self.unjudged(path, "%s stopped before the trial's last step" % " and ".join(early), stopped_early=early)
            return
        if time.time() - self.last_trial < min(10.0, self.ctx.scale.status_every_s):
            return
        self.last_trial = time.time()
        if all(self.past_trial(n) for n in self.ctx.runs):
            try:
                found = marks.judge(self.ctx)
            except Exception as e:  # noqa: BLE001  whatever it is, two healthy runs don't end for it
                self.log(traceback.format_exc())
                self.unjudged(path, "%s: %s" % (type(e).__name__, str(e)[:300]))
                return
            progress.write_json(path, found)
            self.alarm("trial", "every mark is met; the runs go on" if found["passed"] else "missed: %s (trial.json has the numbers); the runs go on until someone pauses them" % "; ".join(marks.missed(found)))

    def past_trial(self, name):
        last = tail.last_rows(self.file(name, "curve.jsonl"), 1)
        return bool(last) and last[0]["step"] is not None and last[0]["step"] >= self.ctx.scale.trial_steps

    def unjudged(self, path, why, **more):
        progress.write_json(path, {"passed": False, "error": why, "at": self.ctx.scale.trial_steps, "runs": {}, **more})
        self.alarm("trial", "the trial couldn't be judged (%s): count it as not passed; what still runs goes on until someone pauses it" % why)

    def ended(self, name, code):
        if code == 0:
            self.log("%s finished training" % name)
        elif code == settings.STOPPED_EXIT:
            self.log("%s saved and left" % name)
        elif code == memguard.NONFINITE_EXIT:
            self.halt(name, "not finite", "a loss or a weight is no longer finite; the last good checkpoint is kept")
        elif code == settings.GPU_MEMORY_EXIT:
            self.fault("card", "%s ran out of GPU memory" % name)
        else:
            path = self.file(name, "checkpoint.json")
            at = progress.read_json(path)["iteration"] if os.path.exists(path) else 0
            record_death(self.ctx.run_dir(name), {"exit_code": code, "checkpoint": at})
            n = in_a_row(progress.read_jsonl(self.file(name, "deaths.jsonl")))
            self.alarm("death", "%s died (exit code %s), %d in a row at iteration %d; %s" % (name, code, n, at, "it starts again" if n < settings.DEATHS else "it stops"), name)
            if n >= settings.DEATHS:
                self.halt(name, "died again and again", "%d deaths in a row without a new checkpoint, the last with exit code %s" % (n, code))

    def halt(self, name, why, text):
        """This run doesn't go on by itself; the other does."""
        progress.write_json(self.file(name, "halted.json"), {"t": time.time(), "why": why, "text": text})
        self.alarm("halted", "%s has stopped: %s" % (name, text), name)

    def status(self):
        rows = []
        for name in self.ctx.runs:
            rows_ = tail.last_rows(self.file(name, "curve.jsonl"), 1)
            last = rows_[0] if rows_ else {}
            rows.append({
                "run": name, "iteration": last.get("iteration", 0), "step": last.get("step"), "of": self.ctx.scale.length, "t": last.get("t"), "sps": last.get("sps_recent"), "critic_only": last.get("critic_only"), "entropy": last.get("entropy"), "stray_kills": last.get("alarms"),
                "time": times_of(self.file(name, "times.jsonl")), "running": name in self.trainers.running, "done": self.finished(name), "halted": self.halted(name),
            })
        progress.publish_json(self.ctx.path("status.json"), {
            "t": time.time(), "stage": self.stage, "paused": control.paused(self.ctx.state), "card_free": control.is_free(self.ctx.state), "worked_min": round(self.clock.worked / 60, 1), "budget_min": self.ctx.d["budget_min"], "gpu_gb": self.gpu_now, "gpu_peak_gb": self.gpu_peak, "runs": rows,
        }, self.log)
        self.last_status = time.time()


def times_of(path, last=50):
    """`times.status` of the last iterations, without reading the whole log."""
    s = times.summary([r for r in tail.last_rows(path, last) if r.get("kind") == "iteration"])
    if s is None:
        return {}
    r = lambda x: None if x is None else round(x, 4)  # noqa: E731
    return {"iteration_s": r(s["wall_s"]), "limit": s["limit"], "limit_ahead_by": r(s["by"]), "shares": {k: r(v) for k, v in s["shares"].items()}, "gpu_idle": s["gpu_shares"] and r(s["gpu_shares"]["idle"]), "workers_busy": s["workers"] and r(s["workers"]["busy_share"])}

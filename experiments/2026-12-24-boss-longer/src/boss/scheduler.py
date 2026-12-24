"""The training's one long-lived process: it tries the start points, trains the runs in
the plan's order, two at a time, plays their full games beside and after them, and stops where plan.md says. Everything finished is on
disk, so `Scheduler.run` started again goes on at the first unfinished item. Torch-free. After the gamma run's scheduler."""

from __future__ import annotations

import os
import shutil
import subprocess
import time

from gthrl.evalpool import EvalPool
from gthrl.speed import times
from gthrun import memguard

from scoring import stages

from . import context, measures, progress, settings, tasks
from .trainers import Trainers, record_death

GB = 1e9
POLL_S = 0.5
DONE = "done"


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


def early(rd):
    """What the check at 4M found in a run, or None before it."""
    path = os.path.join(rd, "early.json")
    return progress.read_json(path) if os.path.exists(path) else None


class Scheduler:
    """``wall_fn()``: the run's seconds over every invocation; ``beat_fn()`` records this one's; ``free_fn``: the disk
    free, in GB. ``most``: the smoke's; only so many of the plan's runs may start."""

    def __init__(self, ctx, guard, *, wall_fn, beat_fn, free_fn=stages.free_gb, most=None):
        self.ctx, self.guard, self.log = ctx, guard, ctx.log
        self.wall_fn, self.beat_fn, self.free_fn, self.most = wall_fn, beat_fn, free_fn, most
        self.trainers = Trainers(ctx, silence_s=ctx.d["silence_s"])
        self.pool, self.queued, self.game_s, self.seen = None, set(), {}, {}
        self.last_status = self.last_gpu = self.last_scan = 0.0
        self.gpu_peak, self.stage = None, "setup"
        os.makedirs(ctx.path("runs"), exist_ok=True)

    def run(self):
        """(outcome, exit code, why)."""
        try:
            self.tick()
            self.prepare()
            self.stage = "training"
            self.train()
            self.stage = DONE
            self.status()
            return DONE, 0, ""
        except Stop as e:
            outcome, code, why = e.outcome, e.code, str(e)
        except memguard.MemoryCapExceeded as e:
            outcome, code, why = "guard", memguard.GUARD_EXIT, str(e)
        finally:
            if self.trainers.running:  # an interrupt or an error of our own: save what trains
                self.trainers.stop(settings.GUARD_GRACE_S - 20)
            if self.pool is not None:
                self.pool.close()
        self.log("stopped (%s): %s" % (outcome, why))
        self.stage = "stopped (%s)" % outcome
        self.status()
        return outcome, code, why

    def tick(self):
        """What every loop does: the limits and the status."""
        if self.guard.tripped is not None and len(self.trainers.running) < 2:
            raise Stop("guard", memguard.GUARD_EXIT, self.guard.tripped)
        limit = settings.WALL_LIMIT * self.ctx.d["budget_min"]
        if self.wall_fn() >= limit * 60:
            raise Stop("wall-clock", settings.WALL_EXIT, "the run has taken %.0f min, twice its budget (%g min)" % (self.wall_fn() / 60, limit))
        if time.time() - self.last_status >= self.ctx.scale.status_every_s:
            free = self.free_fn(self.ctx.state)
            if free < settings.STOP_FREE_GB:
                raise Stop("disk", settings.DISK_EXIT, "%.1f GB of disk free, under %g" % (free, settings.STOP_FREE_GB))
            self.beat_fn()
            self.status()
        if self.ctx.d["device"] == "cuda" and time.time() - self.last_gpu >= 5.0:
            self.last_gpu, used = time.time(), gpu_used_gb()
            if used is not None:
                self.gpu_peak = max(self.gpu_peak or 0.0, used)

    # Before training.

    def make_pool(self, workers):
        self.pool = EvalPool(
            workers=workers, initializer=tasks.init_worker, initargs=(self.ctx.scale.eval_threads,), tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S,
            log_dir=self.ctx.path("evaluator"), memory=self.memory, out_of_memory=tasks.out_of_memory,
        )

    def small_pool(self):
        """Back to the workers that may play beside training: a pool only grows. Games in play are begun again."""
        if self.pool.size > self.ctx.scale.workers:
            self.pool.close()
            self.make_pool(self.ctx.scale.workers)
            self.queued, self.last_scan = set(), 0.0

    def memory(self):
        private, resident = memguard.tree_memory(self.guard.proc)
        return {"private_gb": round(private / GB, 2), "resident_gb": round(resident / GB, 2)}

    def prepare(self):
        """The agents are the recorded ones, and every start point loads and plays on this machine."""
        ctx, done = self.ctx, self.ctx.path("starts-ok.json")
        for agent, path, want in self.agents():
            got = progress.sha256(path) if os.path.exists(path) else "no file"
            if got != want:
                raise Stop("wrong-agent", settings.STARTS_EXIT, "%s, %s: SHA-256 %s, not the recorded %s" % (agent, path, got, want))
        ctx.make_probe()
        self.make_pool(ctx.scale.workers)
        manifest = progress.sha256(os.path.join(ctx.d["starts"], "starts.json"))
        if manifest != ctx.d["starts_sha256"]:
            raise Stop("bad-starts", settings.STARTS_EXIT, "the start points' manifest has SHA-256 %s, not %s" % (manifest, ctx.d["starts_sha256"]))
        if not os.path.exists(done):
            self.do("starts", tasks.try_starts, {"spec": ctx.spec, "starts": ctx.d["starts"]}, "bad-starts", "a start point doesn't work on this machine", lambda value: progress.write_json(done, value))
        if ctx.d["stored"] is not None:
            for r in ctx.runs:
                self.bring(settings.run_name(*r))

    def bring(self, name):
        """Copies the stored run's checkpoint and logs into this run's folder, once. The stored folder is only read."""
        there, here, files = os.path.join(self.ctx.d["stored"], "runs", name), self.ctx.run_dir(name), self.ctx.d["stored_sha256"][name]
        if os.path.exists(os.path.join(here, "brought.json")):
            return
        os.makedirs(here, exist_ok=True)
        for f in settings.BROUGHT:
            path = os.path.join(there, f)
            if os.path.exists(path):
                shutil.copyfile(path, os.path.join(here, f))
            got = progress.sha256(os.path.join(here, f)) if os.path.exists(path) else "no file"
            if got != files[f]:
                raise Stop("wrong-stored", settings.STARTS_EXIT, "%s: SHA-256 %s, not the recorded %s" % (path, got, files[f]))
        progress.write_json(os.path.join(here, "brought.json"), {f: files[f] for f in settings.BROUGHT})
        self.log("%s goes on from the stored run" % name)

    def agents(self):
        """[(starting agent, its file, the hash it must have)]."""
        d = self.ctx.d
        return [(a, os.path.join(d["agents"], a, "checkpoint.pt"), d["agent_sha256"][a]) for a in settings.AGENTS]

    def do(self, key, fn, job, outcome, what, then=lambda value: None):
        """One task in the pool, waited for."""
        self.pool.submit(key, fn, job, priority=-1)
        while self.pool.pending():
            self.tick()
            for _, how, value in self.pool.pump(wait_s=POLL_S):
                if how != "done":
                    raise Stop(outcome, settings.STARTS_EXIT, "%s: %s" % (what, value))
                self.log("%s: %s" % (key, value))
                then(value)

    # Training.

    @property
    def parallel(self):
        p = self.ctx.path("parallel.json")
        return progress.read_json(p)["parallel"] if os.path.exists(p) else settings.TOGETHER

    def finished(self, name):
        return os.path.exists(os.path.join(self.ctx.run_dir(name), "done.json"))

    def next_runs(self):
        """The runs that may start now, in the plan's order."""
        left = [r for r in self.ctx.runs[: self.most] if not self.finished(settings.run_name(*r)) and settings.run_name(*r) not in self.trainers.running]
        return left[: max(0, self.parallel - len(self.trainers.running))]

    def train(self):
        while True:
            self.tick()
            if "trip" in self.ctx.hooks and len(self.trainers.running) > 1 and self.ctx.fire("trip"):
                with self.guard.test_cap(1):
                    self.guard.sample()
            if self.guard.tripped is not None:
                self.one_at_a_time("the memory guard tripped")
            for name, code in self.trainers.poll():
                self.ended(name, code)
            starting = self.next_runs()
            if starting and not self.trainers.running:
                self.small_pool()
            for arm, pair in starting:
                name = settings.run_name(arm, pair)
                self.trainers.start({"name": name, "arm": arm, "pair": pair, "gpu_cap_gb": settings.GPU_CAP_GB * settings.TOGETHER / self.parallel})
                self.log("%s started" % name)
            going = bool(self.trainers.running)
            if not going:
                self.pool.size = self.ctx.scale.burst
            if time.time() - self.last_scan >= 1.0 or not going:
                self.scan()
            for key, how, value in self.pool.pump(wait_s=POLL_S):
                self.collect(key, how, value)
            if not going and not self.pool.pending() and not self.next_runs():
                break
        self.all_played()

    def all_played(self):
        missing = self.missing()
        if missing:
            raise Stop("evaluations-failed", settings.EVAL_EXIT, "%d evaluation games are missing (%s); --resume tries them again" % (len(missing), missing[:5]))

    def ended(self, name, code):
        rd = self.ctx.run_dir(name)
        if code == 0 and self.finished(name):
            self.log("%s finished training" % name)
            self.last_scan = 0.0
        elif code == settings.STOPPED_EXIT:
            return
        elif code == memguard.NONFINITE_EXIT:
            raise Stop("not-finite", memguard.NONFINITE_EXIT, "%s: a loss or weight is no longer finite" % name)
        elif code == settings.GPU_MEMORY_EXIT and self.parallel > 1:
            self.one_at_a_time("%s ran out of GPU memory" % name)
        else:
            n = record_death(rd, {"exit_code": code, "memory": self.memory(), "running": sorted(self.trainers.running)})
            self.log("%s died (exit code %s, death %d)" % (name, code, n))
            if n >= settings.TRAINER_DEATHS:
                raise Stop("trainer-dead", settings.TRAINER_EXIT, "%s died %d times, the last with exit code %s" % (name, n, code))

    def one_at_a_time(self, why):
        for name, code in self.trainers.stop(settings.GUARD_GRACE_S - 20):
            self.log("%s left with exit code %s" % (name, code))
        progress.write_json(self.ctx.path("parallel.json"), {"parallel": 1, "why": why})
        self.log("one run at a time from here (%s)" % why)
        if self.guard.tripped is not None:
            self.guard.recover("the second run")

    # Evaluation games.

    def wanted(self):
        """(name, kind, its snapshot) of everything that may be played now, of the finished runs."""
        for name in (settings.run_name(*r) for r in self.ctx.runs if self.finished(settings.run_name(*r))):
            for kind in context.kinds():
                yield name, kind, context.sidecar(self.ctx.run_dir(name))

    def scan(self):
        self.last_scan = time.time()
        for name, kind, side in self.wanted():
            if (name, kind, side["snapshot_id"]) in self.queued:
                continue
            self.queued.add((name, kind, side["snapshot_id"]))
            have = context.played(self.ctx, name, kind)
            for seed in context.games_of(self.ctx, kind):
                if seed not in have:
                    self.pool.submit((name, kind, seed, side["snapshot_id"]), tasks.game, self.game_job(name, kind, side, seed), priority=settings.KINDS[kind])

    def game_job(self, name, kind, side, seed):
        ctx, rd = self.ctx, self.ctx.run_dir(name)
        hook = "%s-%s-%d" % (name, kind, seed)
        die = ctx.path("hooks", "worker-dies-" + hook) if "worker-dies-" + hook in ctx.hooks else "always" if "worker-always-dies-" + hook in ctx.hooks else None
        if die:
            os.makedirs(ctx.path("hooks"), exist_ok=True)
        return {
            "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "bomb": ctx.bomb, "snapshot": os.path.join(rd, "snapshots", side["file"]), "snapshot_id": "not this one" if "load-check-" + hook in ctx.hooks else side["snapshot_id"],
            "probe": ctx.path("probe.npy"), "seed": seed, "start": None, "starts": ctx.d["starts"], "record_dir": os.path.join(rd, "recordings", kind),
            "player": "boss-longer %s step %d" % (name, side["step"]), "form": False, "die": die,
        }

    def collect(self, key, how, value):
        name, kind, seed, sid = key
        if how == "raised" and value.kind == "LoadCheckFailed":
            raise Stop("load-check-failed", settings.LOAD_CHECK_EXIT, "a snapshot failed its load check: %s" % value)
        if how != "done":
            self.log("%s: the %s game of seed %d failed (--resume tries it again): %s" % (name, kind, seed, value))
            value = {"failed": str(value), "snapshot_id": sid}
        else:
            self.game_s.setdefault(kind, []).append(value["seconds"])
        progress.write_json(context.game_path(self.ctx.run_dir(name), kind, None, seed), value)

    def missing(self):
        out = []
        for name, kind, *_ in self.wanted():
            have = context.played(self.ctx, name, kind)
            out += [(name, kind, seed) for seed in context.games_of(self.ctx, kind) if seed not in have]
        return out

    def evaluated(self, name):
        """{kind: how its games ended}, of the kinds that are finished, for whoever watches the run."""
        out = {}
        if not self.finished(name):
            return out
        for kind in context.kinds():
            if (name, kind) not in self.seen:
                games = context.played(self.ctx, name, kind)
                if not games or len(games) < len(context.games_of(self.ctx, kind)):
                    continue
                self.seen[name, kind] = {"games": len(games), **{how: sum(g["how"] == how for g in games.values()) for how in (measures.KILLED, measures.LEFT, measures.LOST, measures.NO_BOSS)}}
            out[kind] = self.seen[name, kind]
        return out

    def status(self):
        rows = []
        for arm, pair in self.ctx.runs:
            name = settings.run_name(arm, pair)
            last = (progress.read_jsonl(os.path.join(self.ctx.run_dir(name), "curve.jsonl")) or [{}])[-1]
            rows.append({
                "run": name, "steps": last.get("global_step", 0), "of": self.ctx.scale.stop_steps, "sps": last.get("sps_recent"), "windows": last.get("levels"), "bomb_share": last.get("bomb_share"), "early": early(self.ctx.run_dir(name)), "kill_points_without_a_boss": last.get("alarms"),
                "time": times.status(self.ctx.run_dir(name)), "evaluated": self.evaluated(name), "done": self.finished(name),
            })
        progress.publish_json(self.ctx.path("status.json"), {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": self.stage, "wall_min": round(self.wall_fn() / 60, 1), "budget_min": self.ctx.d["budget_min"],
            "waiting_games": len(self.pool.pending()) if self.pool and not self.stage.startswith("stopped") else 0, "game_s": {k: round(sum(v) / len(v), 1) for k, v in self.game_s.items()},
            "runs": rows,
        }, self.log)
        self.last_status = time.time()

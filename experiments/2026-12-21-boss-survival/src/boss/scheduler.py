"""Stage B's one long-lived process: it tries the start points, trains the pairs one after another, both arms of
a pair together, plays their evaluation games beside them, and stops where plan.md says. Everything finished is on
disk, so `Scheduler.run` started again goes on at the first unfinished item. Torch-free. After the gamma run's scheduler."""

from __future__ import annotations

import os
import subprocess
import time

import numpy as np
from gthrl.evalpool import EvalPool
from gthrun import memguard

from scoring import stages

from . import context, env, measures, progress, rules, settings, tasks
from .trainers import Trainers, record_death

GB = 1e9
POLL_S = 0.5
DONE, STOPPED_EARLY = "done", "stopped after two pairs"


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


class Scheduler:
    """``wall_fn()``: the run's seconds over every invocation; ``beat_fn()`` records this one's; ``free_fn``: the disk
    free, in GB."""

    def __init__(self, ctx, guard, *, wall_fn, beat_fn, free_fn=stages.free_gb):
        self.ctx, self.guard, self.log = ctx, guard, ctx.log
        self.wall_fn, self.beat_fn, self.free_fn = wall_fn, beat_fn, free_fn
        self.trainers = Trainers(ctx, silence_s=ctx.d["silence_s"])
        self.pool, self.queued, self.game_s, self.seen = None, set(), [], {}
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
        """The starting agents are the recorded ones, and every start point loads and plays on this machine."""
        ctx, done = self.ctx, self.ctx.path("starts-ok.json")
        for pair in range(1, ctx.scale.pairs + 1):
            agent = settings.agent_of(pair)
            path = os.path.join(ctx.d["agents"], agent, "checkpoint.pt")
            got = progress.sha256(path) if os.path.exists(path) else "no file"
            if got != ctx.d["agent_sha256"][agent]:
                raise Stop("wrong-agent", settings.STARTS_EXIT, "%s: SHA-256 %s, not the recorded %s" % (path, got, ctx.d["agent_sha256"][agent]))
        if not os.path.exists(ctx.path("probe.npy")):
            e = env.base(ctx.spec)
            try:
                frames = env.random_steps(e, ctx.mask, ctx.scale.probe_n + 3, 12345)
            finally:
                e.close()
            np.save(ctx.path("probe.tmp.npy"), frames)
            os.replace(ctx.path("probe.tmp.npy"), ctx.path("probe.npy"))
        self.make_pool(ctx.scale.workers)
        manifest = progress.sha256(os.path.join(ctx.d["starts"], "starts.json"))
        if manifest != ctx.d["starts_sha256"]:
            raise Stop("bad-starts", settings.STARTS_EXIT, "the start points' manifest has SHA-256 %s, not %s" % (manifest, ctx.d["starts_sha256"]))
        if not os.path.exists(done):
            self.pool.submit("starts", tasks.try_starts, {"spec": ctx.spec, "starts": ctx.d["starts"]}, priority=0)
            while self.pool.pending():
                self.tick()
                for _, how, value in self.pool.pump(wait_s=POLL_S):
                    if how != "done":
                        raise Stop("bad-starts", settings.STARTS_EXIT, "a start point doesn't work on this machine: %s" % (value,))
                    progress.write_json(done, value)
                    self.log("starts: %s" % value)

    # Training.

    @property
    def parallel(self):
        p = self.ctx.path("parallel.json")
        return progress.read_json(p)["parallel"] if os.path.exists(p) else len(settings.ARMS)

    def finished(self, name):
        return os.path.exists(os.path.join(self.ctx.run_dir(name), "done.json"))

    def next_runs(self):
        """The runs of the first unfinished pair that may start now. The third pair waits for the first two's judgement."""
        left = [r for r in self.ctx.runs if not self.finished(settings.run_name(*r))]
        if not left or left[0][1] > settings.PAIRS_TO_JUDGE and not self.judged():
            return []
        going = [r for r in left if r[1] == left[0][1] and settings.run_name(*r) not in self.trainers.running]
        return going[: self.parallel - len(self.trainers.running)]

    def judged(self):
        """Whether the first two pairs have been judged and stage B goes on; raises `Stop` when it doesn't."""
        path = self.ctx.path("pairs-ok.json")
        if os.path.exists(path):
            return True
        first = [r for r in self.ctx.runs if r[1] <= settings.PAIRS_TO_JUDGE]
        got = {settings.run_name(*r): context.played(self.ctx, settings.run_name(*r), self.ctx.scale.mid_steps, "final") for r in first}
        if any(len(g) < len(self.ctx.scale.final_seeds) for g in got.values()):
            return False
        reach = [list(progress.read_json(os.path.join(self.ctx.run_dir(n), "done.json"))["windows"]["reach_s"].values()) for n in got]
        distance = [sum(x["distance"] for x in g.values()) / len(g) for g in got.values()]
        why = rules.stop_after_two(reach, distance)
        if why and self.missing():  # what was trained is measured first
            return False
        self.log("after two pairs: windows begin %s s before the clears (medians), mean distances %s: %s" % ([round(rules.median(x)) for x in reach], [round(x) for x in distance], why or "going on"))
        if why:
            raise Stop(STOPPED_EARLY, 0, why)
        progress.write_json(path, {"reach_s": reach, "distance": distance})
        return True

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
                self.trainers.start({"name": name, "arm": arm, "pair": pair, "gpu_cap_gb": settings.GPU_CAP_GB * len(settings.ARMS) / self.parallel})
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
        """(run name, nominal step, kind, its snapshot) of every snapshot that may be played now. The last one's waits
        until the run is done: a kill before its last checkpoint would take it again."""
        for r in self.ctx.runs:
            name = settings.run_name(*r)
            for nominal, kinds in settings.snapshots(self.ctx.scale).items():
                side = context.sidecar(self.ctx.run_dir(name), nominal)
                if side is None or nominal == self.ctx.scale.end_steps and not self.finished(name):
                    continue
                for kind in kinds:
                    yield name, nominal, kind, side

    def scan(self):
        self.last_scan = time.time()
        for name, nominal, kind, side in self.wanted():
            if (name, nominal, kind, side["snapshot_id"]) in self.queued:
                continue
            self.queued.add((name, nominal, kind, side["snapshot_id"]))
            have = context.played(self.ctx, name, nominal, kind)
            for start, seed in settings.games_of(self.ctx.scale, kind):
                if (start, seed) not in have:
                    self.pool.submit((name, nominal, kind, start, seed, side["snapshot_id"]), tasks.game, self.game_job(name, nominal, kind, start, seed, side), priority=settings.KINDS[kind])

    def game_job(self, name, nominal, kind, start, seed, side):
        ctx, rd = self.ctx, self.ctx.run_dir(name)
        hook = "%s-%d-%d" % (name, nominal, seed)
        die = ctx.path("hooks", "worker-dies-" + hook) if "worker-dies-" + hook in ctx.hooks else "always" if "worker-always-dies-" + hook in ctx.hooks and kind == "final" else None
        if die:
            os.makedirs(ctx.path("hooks"), exist_ok=True)
        return {
            "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "snapshot": os.path.join(rd, "snapshots", side["file"]), "snapshot_id": "not this one" if "load-check-" + hook in ctx.hooks else side["snapshot_id"],
            "probe": ctx.path("probe.npy"), "seed": seed, "start": start, "starts": ctx.d["starts"], "record_dir": os.path.join(rd, "recordings", "%d-%s" % (nominal, kind)) if kind != "held" else None, "arm": self.ctx.arm_of(name),
            "player": "boss-survival %s step %d" % (name, side["step"]), "die": die,
        }

    def collect(self, key, how, value):
        name, nominal, kind, start, seed, sid = key
        if how == "raised" and value.kind == "LoadCheckFailed":
            raise Stop("load-check-failed", settings.LOAD_CHECK_EXIT, "a snapshot failed its load check: %s" % value)
        if how != "done":
            self.log("%s: the %s game of seed %d at %d failed (--resume tries it again): %s" % (name, kind, seed, nominal, value))
            value = {"failed": str(value), "snapshot_id": sid}
        else:
            self.game_s.append(value["seconds"])
        progress.write_json(context.game_path(self.ctx.run_dir(name), nominal, kind, start, seed), value)

    def missing(self):
        return [(name, nominal, kind, start, seed) for name, nominal, kind, _ in self.wanted() for start, seed in settings.games_of(self.ctx.scale, kind) if (start, seed) not in context.played(self.ctx, name, nominal, kind)]

    def evaluated(self, name):
        """{step: what the full games of a finished evaluation show}, for whoever watches the run."""
        out = {}
        for nominal, kinds in settings.snapshots(self.ctx.scale).items():
            if "final" not in kinds:
                continue
            side = context.sidecar(self.ctx.run_dir(name), nominal)
            key = (name, nominal, side and side["snapshot_id"])
            if side and key not in self.seen:
                games = context.played(self.ctx, name, nominal, "final")
                if len(games) < len(self.ctx.scale.final_seeds):
                    continue
                m = measures.of_run(games.values())
                self.seen[key] = {k: m[k] for k in ("games", "clears", "kills", "distance", "rests_away", "limit", "lost_at_boss", "ships_left_killed", "ships_left_waited", "presses_per_s", "truncated")}
            if side:
                out[str(nominal)] = self.seen[key]
        return out

    def status(self):
        rows = []
        for arm, pair in self.ctx.runs:
            name = settings.run_name(arm, pair)
            last = (progress.read_jsonl(os.path.join(self.ctx.run_dir(name), "curve.jsonl")) or [{}])[-1]
            rows.append({"run": name, "steps": last.get("global_step", 0), "of": self.ctx.scale.total_steps, "sps": last.get("sps_recent"), "windows": last.get("levels"), "rest_paid_away_in_training": last.get("alarms"), "evaluated": self.evaluated(name), "done": self.finished(name)})
        progress.publish_json(self.ctx.path("status.json"), {
            "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": self.stage, "wall_min": round(self.wall_fn() / 60, 1), "budget_min": self.ctx.d["budget_min"],
            "waiting_games": len(self.pool.pending()) if self.pool and not self.stage.startswith("stopped") else 0, "runs": rows,
        }, self.log)
        self.last_status = time.time()

"""The run's one long-lived process (plan.md, "Order"): the baseline, the shake-down, the shared
phase 1s, then the 18 runs, two at a time, beside one shared pool of evaluation workers. It owns the
memory guard, which counts everything below it. Torch-free: on Windows that saves gigabytes of
commit, and a crash inside torch can't take it along.

Everything finished is on disk (`context`), so `Scheduler.run` started again goes on at the first
unfinished item.
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import time

import numpy as np
from gthrl.evalpool import EvalPool
from gthrun import memguard

import baselines
import context
import deliver
import games
import progress
import settings
import tasks
from trainers import Trainers, record_death

GB = 1e9
POLL_S = 0.5
RECENT_ROWS = 20
"""Iterations an arm's present speed is taken from (`Scheduler.projection`)."""


class Stop(Exception):
    """The run ends here: ``outcome`` and the exit code it goes with."""

    def __init__(self, outcome, code, why):
        super().__init__(why)
        self.outcome, self.code = outcome, code


NVIDIA_SMI = ["nvidia-smi"]


def gpu_used_gb():
    """The GPU memory in use by everything, in GB, as the driver reports it, or None when it
    doesn't answer."""
    try:
        out = subprocess.run([*NVIDIA_SMI, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=10).stdout
        return float(out.split()[0]) * 1.048576e6 / GB
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def speed(rows, skip, start=None, end=None):
    """Steps per second over a throwaway run's iterations, the first ``skip`` left out (they warm the GPU and
    the environments up), between the times ``start`` and ``end``. None with under two such iterations."""
    rows = rows[min(skip, max(0, len(rows) - 2)):]
    rows = [r for r in rows if (start is None or r["t"] >= start) and (end is None or r["t"] <= end)]
    if len(rows) < 2 or rows[-1]["t"] <= rows[0]["t"]:
        return None
    return (rows[-1]["global_step"] - rows[0]["global_step"]) / (rows[-1]["t"] - rows[0]["t"])


def speeds_together(logs, skip):
    """The speeds of runs that ran side by side, over the time both were in PPO."""
    kept = [rows[min(skip, max(0, len(rows) - 2)):] for rows in logs]
    start, end = max(r[0]["t"] for r in kept), min(r[-1]["t"] for r in kept)
    return [speed(rows, skip, start, end) for rows in logs]


class Scheduler:
    """``wall_fn()``: the run's seconds over every invocation; ``beat_fn()`` records this one's."""

    def __init__(self, ctx, guard, *, wall_fn, beat_fn, trainers=None):
        self.ctx, self.guard, self.log = ctx, guard, ctx.log
        self.wall_fn, self.beat_fn = wall_fn, beat_fn
        self.trainers = trainers or Trainers(ctx, silence_s=ctx.d["silence_s"])
        self.stage = "setup"
        self.pool = None
        self.last_status = self.last_scan = 0.0
        self.queued, self.settled, self.undelivered = set(), set(), []
        self.gpu_peak, self.last_gpu = None, 0.0
        self.game_s = []
        self.closed_rows, self.tails = {}, {}
        os.makedirs(ctx.path("runs"), exist_ok=True)

    # The whole run.

    def run(self):
        """Every stage to the end, or to the first stop: (outcome, exit code)."""
        try:
            self._stage("baselines", self.play_baselines)
            self._stage("shake-down", self.shake_down)
            self._stage("phase 1", self.imitate)
            self._stage("training", self.train)
            self.stage = "done"
            self.status()
            return "done", 0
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
        return outcome, code

    def _stage(self, name, fn):
        self.stage = name
        self.status()
        with self.guard.stage(name):
            fn()

    def make_pool(self, workers, *, torch_free=False):
        if self.pool is not None:
            self.pool.close()
        init, args = (tasks.init_random_worker, ()) if torch_free else (tasks.init_policy_worker, (self.ctx.scale.eval_threads,))
        self.pool = EvalPool(
            workers=workers, initializer=init, initargs=args, tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S,
            log_dir=self.ctx.path("evaluator"), memory=self.memory, out_of_memory=tasks.out_of_memory,
        )

    def memory(self):
        private, resident = memguard.tree_memory(self.guard.proc)
        return {"private_gb": round(private / GB, 2), "resident_gb": round(resident / GB, 2)}

    def tick(self):
        """What every loop does: the memory guard, the wall clock, the status files."""
        if self.guard.tripped is not None and len(self.trainers.running) < 2:
            self.trainers.stop(settings.GUARD_GRACE_S - 20)
            raise Stop("guard", memguard.GUARD_EXIT, self.guard.tripped)
        limit = settings.WALL_LIMIT * self.ctx.d["budget_min"]
        if self.wall_fn() >= limit * 60:
            self.halt()
            raise Stop("wall-clock", settings.WALL_EXIT, "the run has taken %.0f min, the most it may (twice its budget: %g min)" % (self.wall_fn() / 60, limit))
        if time.time() - self.last_status >= self.ctx.scale.status_every_s:
            self.beat_fn()
            self.status()
            self.redeliver()

    def halt(self):
        """Asks the trainers to save and leave, before the whole run stops."""
        for name, code in self.trainers.stop(settings.GUARD_GRACE_S):
            self.log("%s left with exit code %s" % (name, code))

    # Baselines.

    def play_baselines(self):
        ctx, done = self.ctx, self.ctx.path("baselines.json")
        if not os.path.exists(ctx.path("probe.npy")):
            frames = games.probe_frames(ctx.spec, ctx.mask, n=ctx.scale.probe_n, frame_stack_max=4, seed=12345)
            np.save(ctx.path("probe.tmp.npy"), frames)
            os.replace(ctx.path("probe.tmp.npy"), ctx.path("probe.npy"))
        if os.path.exists(done) and progress.read_json(done)["ok"]:
            return
        try:
            want = {name: baselines.recorded(b) for name, b in ctx.d["baselines"].items()}
        except baselines.BaselineFailed as e:
            raise Stop("baseline-failed", settings.BASELINE_EXIT, str(e)) from e
        todo = [(n, s) for n, b in ctx.d["baselines"].items() for s in b["seeds"] if not os.path.exists(self._baseline_path(n, s))]
        if todo:
            self.make_pool(min(ctx.scale.burst, len(todo)), torch_free=True)
            for name, seed in todo:
                self.pool.submit((name, seed), tasks.random_game, {"spec": ctx.spec, "mask": ctx.mask, "seed": seed}, priority=0)
            while self.pool.pending():
                self.tick()
                for (name, seed), kind, value in self.pool.pump(wait_s=POLL_S):
                    if kind != "done":
                        raise Stop("baseline-failed", settings.BASELINE_EXIT, "the baseline %s's game of seed %d %s: %s" % (name, seed, kind, value))
                    progress.write_json(self._baseline_path(name, seed), value)
        got = {name: self.baseline_games(name) for name in ctx.d["baselines"]}
        diffs = [d for name, b in ctx.d["baselines"].items() for d in baselines.differences(name, got[name], want[name], b["seeds"])]
        every = [g for gs in got.values() for g in gs]
        problems = baselines.boss_problems(every, ctx.scale.boss_spread)
        clocks = sorted(b["clock"] for g in every for b in g["bosses"] if b["stage"] == 0)
        progress.write_json(done, {"ok": not (diffs or problems), "differences": diffs, "boss_problems": problems, "games": {n: len(g) for n, g in got.items()}, "first_boss_clock": [clocks[0], clocks[-1], len(clocks)] if clocks else None, "bosses": sum(len(g["bosses"]) for g in every)})
        if diffs or problems:
            raise Stop("baseline-failed", settings.BASELINE_EXIT, "%d difference(s) from the recorded games, %d problem(s) with the boss byte: %s" % (len(diffs), len(problems), "; ".join((diffs + problems)[:5])))
        self.log("baselines: %d games, all as recorded; the first boss at clock %d to %d in %d games" % (len(every), clocks[0], clocks[-1], len(clocks)))

    def _baseline_path(self, name, seed):
        return self.ctx.path("baselines", name, "%d.json" % seed)

    def baseline_games(self, name):
        return [progress.read_json(self._baseline_path(name, s)) for s in self.ctx.d["baselines"][name]["seeds"]]

    def policy_job(self, *, snapshot, snapshot_id, seed, record_dir=None, player=None, clip_out=None, trace_out=None, die=None):
        ctx = self.ctx
        return {"spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "snapshot": snapshot, "snapshot_id": snapshot_id, "probe": ctx.path("probe.npy"), "seed": seed, "record_dir": record_dir, "player": player, "clip_out": clip_out, "trace_out": trace_out, "die": die}

    # The shake-down.

    def shake_down(self):
        """plan.md, "The shake-down": throwaway phase 1s, every arm for a short run in the planned pairs with the
        evaluator at work, and a run killed and resumed. shakedown.json keeps each part as it is done."""
        ctx, sc, path = self.ctx, self.ctx.scale, self.ctx.path("shakedown.json")
        m = progress.read_json(path) if os.path.exists(path) else {"pairs": {}}
        if "projected_min" not in m:
            todo = [p for p in settings.PHASE1S if not self.finished("shake-" + p)]
            if todo:
                self.side_by_side([self.trainer_job("shake-" + p, p, 0, throwaway=True, pretrain_steps=sc.shake_pretrain_steps) for p in todo], games=0)
            for i, pair in enumerate(settings.PAIRS):
                key = "+".join(pair)
                if key not in m["pairs"]:
                    m["pairs"][key] = self.shake_pair(pair, games=len(sc.final_seeds if i == len(settings.PAIRS) - 1 else sc.eval_seeds))
                    progress.write_json(path, m)
                    self.log("shake-down, %s: %s" % (key, m["pairs"][key]))
                    self.beat_fn()
                if (m["pairs"][key]["gpu_gb"] or 0) > settings.GPU_STOP_GB:
                    raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "%s take %.1f GB of GPU memory together, over %g" % (key, m["pairs"][key]["gpu_gb"], settings.GPU_STOP_GB))
            if "resumed" not in m:
                m["resumed"] = self.shake_resume()
                progress.write_json(path, m)
                self.log("shake-down, a run killed and resumed: %s" % m["resumed"])
            seconds = [x for p in m["pairs"].values() for x in p["game_s"]]
            m.update(sps=settings.pair_speeds({a: v for p in m["pairs"].values() for a, v in p["sps"].items()}), game_s=sum(seconds) / len(seconds))
            m["projected_min"] = settings.projected_min(
                {r: sc.schedule_steps - sc.pretraining(sc.pretrain_steps)[0] for r in ctx.runs}, m["sps"], 2, self.wall_fn() / 60,
                sum(settings.games_of(sc, r[0]) for r in ctx.runs + ctx.phase1s), m["game_s"], len(ctx.phase1s))
            progress.write_json(path, m)
            self.log("shake-down: the whole run should take %.0f min in all" % m["projected_min"])
        limit = ctx.d["shakedown_min"]
        if m["projected_min"] > limit and not ctx.d["accept_projection"]:
            raise Stop("over-projection", settings.PROJECTION_EXIT, "the shake-down projects %.0f min, over the plan's %g; --accept-projection goes on" % (m["projected_min"], limit))
        if not os.path.exists(ctx.path("parallel.json")):
            self.set_parallel(2, "the plan's")

    def shake_name(self, what):
        """A new folder's name: a part that was cut short starts again in another."""
        return "shake%d-%s" % (1 + sum(d.startswith("shake") and d[5].isdigit() for d in os.listdir(self.ctx.path("runs"))), what)

    def shake_pair(self, pair, games):
        """``pair`` side by side, ``games`` evaluation games beside them: what they took."""
        ctx, sc = self.ctx, self.ctx.scale
        names = [self.shake_name(arm) for arm in pair]
        jobs = [self.trainer_job(n, arm, 0, throwaway=True, stop_steps=sc.shake_steps, beside=names) for n, arm in zip(names, pair)]
        peaks = self.side_by_side(jobs, games)
        logs = [progress.read_jsonl(os.path.join(ctx.run_dir(n), "curve.jsonl")) for n in names]
        sps = speeds_together(logs, sc.shake_skip)
        if None in sps:
            raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "%s didn't run side by side for long enough to measure a speed" % " and ".join(pair))
        mean = lambda rows, k: sum(r[k] for r in rows) / len(rows)  # noqa: E731
        return {
            **peaks, "sps": dict(zip(pair, sps)), "turn_wait_s": {a: mean(rows, "turn_wait_s") for a, rows in zip(pair, logs)},
            "update_s": {a: mean(rows, "update_s") for a, rows in zip(pair, logs)}, "rollout_s": {a: mean(rows, "rollout_s") for a, rows in zip(pair, logs)},
            "torch_gpu_gb": {a: rows[-1]["gpu_peak_bytes"] / GB for a, rows in zip(pair, logs) if rows[-1]["gpu_peak_bytes"]},
        }

    def side_by_side(self, jobs, games):
        """Runs throwaway trainers to their end with ``games`` games of the throwaway phase 1's network waiting for the
        evaluator. Returns the peaks and the finished games' seconds; games still waiting at the end are dropped. Anything that goes
        wrong stops the run: that is what the shake-down is for."""
        ctx = self.ctx
        self.make_pool(ctx.scale.workers)
        self.guard.window_start()
        self.gpu_peak, seconds = None, []
        if games:
            rd = ctx.run_dir("shake-" + settings.phase1_of(settings.CONTROL))
            side = context.sidecar(rd, ctx.scale.pretrain_steps)
            for i in range(games):
                job = self.policy_job(snapshot=os.path.join(rd, "snapshots", side["file"]), snapshot_id=side["snapshot_id"], seed=1000 + i)
                self.pool.submit(("shake", i), tasks.policy_game, job, priority=0)

        def hear(wait_s):
            for _, kind, value in self.pool.pump(wait_s=wait_s):
                if kind != "done":
                    raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "an evaluation game %s: %s" % (kind, value))
                seconds.append(value["seconds"])

        for job in jobs:
            self.trainers.start(job)
        while self.trainers.running:
            self.tick()
            self._trip_hook("trip-shake")
            if self.guard.tripped is not None:
                raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "two runs don't fit in memory: %s" % self.guard.tripped)
            self.sample_gpu()
            for name, code in self.trainers.poll():
                if code != 0:
                    raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "%s ended with exit code %s" % (name, code))
            hear(0.1)
        while games and not seconds:  # the projection needs a game's time
            self.tick()
            hear(POLL_S)
        self.sample_gpu()
        peak, _ = self.guard.window_peak()
        if ctx.d["device"] == "cuda" and self.gpu_peak is None:
            raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "nvidia-smi never said how much GPU memory is in use, and the plan's stop needs it")
        return {"commit_gb": peak / GB, "gpu_gb": self.gpu_peak, "game_s": seconds}

    def shake_resume(self):
        """A run with the longest rollout kills itself, is started again, and must go on from its last checkpoint without
        a gap or a repeat, on the same learning rate line."""
        sc, arm = self.ctx.scale, settings.PAIRS[-1][0]
        every, kill, end = sc.shake_kill
        first, name = sc.pretraining(sc.shake_pretrain_steps)[0] // sc.batch(arm), self.shake_name(arm)
        job = self.trainer_job(name, arm, 0, throwaway=True, stop_steps=(first + end) * sc.batch(arm), kill_at=first + kill, checkpoint_every=every, share=1)
        self.trainers.start(job)
        codes = []
        while self.trainers.running:
            self.tick()
            for _, code in self.trainers.poll():
                codes.append(code)
                if code != 0 and len(codes) == 1:
                    self.trainers.start(job)
            time.sleep(0.1)
        rd = self.ctx.run_dir(name)
        rows, resumes = (progress.read_jsonl(os.path.join(rd, f)) for f in ("curve.jsonl", "resumes.jsonl"))
        want = [2.5e-4 * (1 - (i - 1) / (sc.schedule_steps // sc.batch(arm))) for i in range(first + 1, first + end + 1)]
        out = {"exit_codes": codes, "resumed_at": [x["iteration"] for x in resumes], "iterations": [r["iteration"] for r in rows]}
        ok = len(codes) == 2 and codes[0] != 0 and codes[1] == 0 and out["resumed_at"] == [(first + kill - 1) // every * every] and out["iterations"] == list(range(first + 1, first + end + 1))
        if not ok or any(abs(r["lr"] - x) > 1e-12 for r, x in zip(rows, want)):
            raise Stop("shakedown-failed", settings.SHAKEDOWN_EXIT, "the killed run didn't resume as it should: %s, learning rates %s" % (out, [r["lr"] for r in rows]))
        return out

    def sample_gpu(self):
        """Every second while measuring; a sample the driver doesn't answer is skipped."""
        if self.ctx.d["device"] == "cuda" and time.time() - self.last_gpu >= 1.0:
            self.last_gpu, used = time.time(), gpu_used_gb()
            if used is not None:
                self.gpu_peak = max(self.gpu_peak or 0.0, used)

    def set_parallel(self, n, why):
        progress.write_json(self.ctx.path("parallel.json"), {"parallel": n, "why": why, "t": time.time()})
        self.log("%s at a time from here (%s)" % ("one run" if n == 1 else "%d runs" % n, why))

    @property
    def parallel(self):
        return progress.read_json(self.ctx.path("parallel.json"))["parallel"]

    def trainer_job(self, name, arm, seed, *, throwaway=False, stop_steps=None, pretrain_steps=None, share=2, beside=(), kill_at=None, checkpoint_every=None):
        """`trainer.Run`'s job. ``share``: the trainers that share the GPU."""
        start = None
        if arm in settings.ARMS:
            p = settings.phase1_of(arm)
            start = "shake-" + p if throwaway else settings.run_name(p, seed)
            pretrain_steps = self.ctx.scale.shake_pretrain_steps if throwaway else None
            checkpoint_every = checkpoint_every or settings.checkpoint_every(self.ctx.scale, arm)
        return {
            "name": name, "arm": arm, "seed": seed, "throwaway": throwaway, "stop_steps": stop_steps, "pretrain_steps": pretrain_steps, "start": start,
            "checkpoint_every": checkpoint_every, "kill_at": kill_at, "gpu_cap_gb": settings.GPU_CAP_GB * 2 / share, "beside": list(beside),
        }

    # What went wrong with a run, and what waits for it.

    def failure(self, name):
        """Why run or phase 1 ``name`` waits for a decision, or None: it can't go on, or it is a phase 1 that failed its
        check. ``--release`` (`release_name`) ends it."""
        rd = self.ctx.run_dir(name)
        p, released = os.path.join(rd, "failed.json"), self.releases(name)
        if os.path.exists(p):
            return progress.read_json(p)["why"]
        p = os.path.join(rd, "phase1.json")
        if os.path.exists(p) and not progress.read_json(p)["passed"] and not any(x["checked"] for x in released):
            return "phase 1 failed its check"
        return None

    def releases(self, name):
        return progress.read_jsonl(os.path.join(self.ctx.run_dir(name), "released.jsonl"))

    def release_name(self, name):
        """What ``--release`` takes to end the failure that ``name`` has now."""
        return "%s:%d" % (name, len(self.releases(name)) + 1)

    def release(self):
        """``--release NAME:N``: the user has seen the N-th failure of NAME, and only that one is released. A run that couldn't go on is tried again from its last checkpoint,
        with its deaths forgiven; a phase 1 that failed its check is used as it is."""
        for name, n in map(settings.release_of, self.ctx.d["release"]):
            why = self.failure(name)
            if why is None or n <= len(self.releases(name)):  # a resume repeats the argument
                continue
            if self.release_name(name) != "%s:%d" % (name, n):
                self.log("%s: not released: --release %s:%d, but it waits for %s (%s)" % (name, name, n, self.release_name(name), why))
                continue
            rd = self.ctx.run_dir(name)
            with open(os.path.join(rd, "released.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps({"why": why, "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))), "checked": self.finished(name)}) + "\n")
            if os.path.exists(os.path.join(rd, "failed.json")):
                os.remove(os.path.join(rd, "failed.json"))
            self.log("%s: released (%s)" % (name, why))

    def fail(self, name, why):
        progress.write_json(os.path.join(self.ctx.run_dir(name), "failed.json"), {"why": why, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        self.log("%s: RUN STOPPED, it waits for a decision (--release %s tries it again); the others go on: %s" % (name, self.release_name(name), why))

    def held(self):
        """{run or phase 1 name: why it waits}."""
        out = {settings.run_name(*r): self.failure(settings.run_name(*r)) for r in self.ctx.phase1s}
        for arm, seed in self.ctx.runs:
            p = settings.run_name(settings.phase1_of(arm), seed)
            out[settings.run_name(arm, seed)] = self.failure(settings.run_name(arm, seed)) or (out[p] and "%s: %s" % (p, out[p]))
        return {n: why for n, why in out.items() if why}

    # The shared phase 1s.

    def imitate(self):
        """Trains and judges every phase 1 before the first run starts, so that one that learned nothing costs
        minutes, not days."""
        self.release()
        todo = {settings.run_name(*r): r for r in self.ctx.phase1s}
        while True:
            self.tick()
            if self.guard.tripped is not None:
                self.one_at_a_time("the memory guard tripped")
            for name, code in self.trainers.poll():
                self.ended(name, code)
            over = [r for n, r in todo.items() if self.finished(n) or self.failure(n)]
            running = [todo[n] for n in self.trainers.running]
            if len(over) == len(todo) and not running:
                break
            while len(running) < self.parallel:
                r = settings.next_run(list(todo.values()), over, running)
                if r is None:
                    break
                self.trainers.start(self.trainer_job(settings.run_name(*r), *r, share=self.parallel))
                running.append(r)
            time.sleep(0.1)
        for name in todo:
            if self.failure(name):
                self.log("%s: %s, so the runs that start from it wait for a decision; the others go on (--release %s)" % (name, self.failure(name), self.release_name(name)))

    # Training.

    def begun(self, run):
        """Whether ``run`` is one of those going or done: its training has been started."""
        return os.path.exists(os.path.join(self.ctx.run_dir(settings.run_name(*run)), "begun"))

    def projection(self):
        """The whole run's minutes as they look now, or None before the shake-down is over. An arm's speed is the median of
        its latest iterations at the present number of runs at once; until it has some, the shake-down's, which is too
        low for a run alone."""
        ctx = self.ctx
        if not os.path.exists(ctx.path("parallel.json")):
            return None
        par, m = progress.read_json(ctx.path("parallel.json")), progress.read_json(ctx.path("shakedown.json"))
        sps, left, recent, held, games_left = dict(m["sps"]), {}, {}, self.held(), 0
        for r in ctx.runs + ctx.phase1s:
            name = settings.run_name(*r)
            if name in held or name in self.closed_rows:
                continue
            evals = os.path.join(ctx.run_dir(name), "evals")
            have = sum(len(os.listdir(os.path.join(evals, d))) for d in os.listdir(evals)) if os.path.isdir(evals) else 0
            games_left += max(0, settings.games_of(ctx.scale, r[0]) - have)
        for r in ctx.runs:
            name = settings.run_name(*r)
            if name in held:  # it takes no time until it is released
                continue
            rows = self.tails.get(name)
            if rows is None:
                rows = progress.read_jsonl(os.path.join(ctx.run_dir(name), "curve.jsonl"))[-RECENT_ROWS:]
            if self.finished(name):
                self.tails[name] = rows
            else:
                left[r] = ctx.scale.schedule_steps - (rows[-1]["global_step"] if rows else ctx.scale.pretraining(ctx.scale.pretrain_steps)[0])
            recent.setdefault(r[0], []).extend((x["t"], x["sps_recent"]) for x in rows if x["t"] >= par["t"])
        sps.update({arm: statistics.median(x for _, x in sorted(v)[-RECENT_ROWS:]) for arm, v in recent.items() if len(v) >= RECENT_ROWS})
        sps = settings.pair_speeds(sps)
        game_s = sum(self.game_s[-200:]) / len(self.game_s[-200:]) if len(self.game_s) >= RECENT_ROWS else m["game_s"]
        phase1s = sum(not self.finished(settings.run_name(*p)) and settings.run_name(*p) not in held for p in ctx.phase1s)
        return settings.projected_min(left, sps, par["parallel"], self.wall_fn() / 60, games_left, game_s, phase1s)

    def startable(self):
        """The runs that may start or go on: all of them but the held ones, until the projection passes the
        budget. From then on, resumes included, only those already started."""
        ctx, path, held = self.ctx, self.ctx.path("hold.json"), self.held()
        runs = [r for r in ctx.runs if settings.run_name(*r) not in held]
        started = [r for r in runs if self.begun(r)]
        if ctx.d["accept_projection"] or set(started) == set(runs):
            return runs
        if not os.path.exists(path):
            projected = self.projection()
            if projected <= ctx.d["budget_min"]:
                return runs
            progress.write_json(path, {"projected_min": projected, "wall_min": self.wall_fn() / 60, "started": started})
            self.log("the run is now projected to take %.0f min, over the budget's %g: no new run starts, and those going finish" % (projected, ctx.d["budget_min"]))
        return started

    def train(self):
        """The runs in order, their evaluations and their recorded games, until nothing is left."""
        ctx = self.ctx
        self.make_pool(ctx.scale.workers)
        names = {settings.run_name(*r): r for r in ctx.runs}
        for name in names:
            self.redo_delivery(name)
        startable, checked = None, 0.0
        while True:
            self.tick()
            self._trip_hook("trip")
            if self.guard.tripped is not None:
                self.one_at_a_time("the memory guard tripped")
            ended = self.trainers.poll()
            for name, code in ended:
                self.ended(name, code)
            if ended:  # one may have failed
                startable = None
            finished = [r for n, r in names.items() if self.finished(n)]
            running = [names[n] for n in self.trainers.running]
            parallel = self.parallel
            if startable is None or time.time() - checked >= ctx.scale.status_every_s:
                startable, checked = self.startable(), time.time()
            while len(running) < parallel:
                r = settings.next_run(startable, finished, running)
                if r is not None and not self.begun(r):  # a new one: on what is known now
                    startable, checked = self.startable(), time.time()
                    r = settings.next_run(startable, finished, running)
                if r is None:
                    break
                self.trainers.start(self.trainer_job(settings.run_name(*r), *r, share=parallel))
                open(os.path.join(ctx.run_dir(settings.run_name(*r)), "begun"), "w").close()
                self.log("%s started" % settings.run_name(*r))
                running.append(r)
            if not running:
                self.pool.size = ctx.scale.burst  # the trainers' memory is free
            if time.time() - self.last_scan >= 1.0 or not running:
                self.scan()
            for key, kind, value in self.pool.pump(wait_s=POLL_S):
                self.collect(key, kind, value)
            if not running and not self.pool.pending():
                break
        self.redeliver()
        missing = self.missing(startable + [p for p in ctx.phase1s if self.finished(settings.run_name(*p))])
        if missing:
            raise Stop("evaluations-failed", settings.EVAL_EXIT, "%d evaluation games are missing (%s); --resume tries them again" % (len(missing), ", ".join("%s %s at %d, seed %d" % (n, k, b, s) for n, b, k, s in missing[:5])))
        if self.undelivered:
            raise Stop("evaluations-failed", settings.EVAL_EXIT, "the recorded games of %s couldn't be copied; --resume tries again" % ", ".join(self.undelivered))
        if len(startable) < len(ctx.runs):
            import report  # here, since it needs this module

            held = self.held()
            table = report.write_finished(self, [r for r in ctx.runs if self.finished(settings.run_name(*r))])
            if any(r not in startable and settings.run_name(*r) not in held for r in ctx.runs):
                raise Stop("over-projection", settings.PROJECTION_EXIT, "%d of the %d runs are done (%s); the rest would take the whole past the budget (hold.json); --accept-projection starts them" % (len(startable), len(ctx.runs), table))
            raise Stop("runs-held", settings.PHASE1_EXIT, "%d of the %d runs are done (%s); waiting for a decision: %s" % (len(startable), len(ctx.runs), table, "; ".join("%s (%s)" % kv for kv in held.items())))

    def finished(self, name):
        """Whether the run, or phase 1, ``name`` has trained to its end."""
        return any(os.path.exists(os.path.join(self.ctx.run_dir(name), f)) for f in ("done.json", "phase1.json"))

    def ended(self, name, code):
        if code == 0 and self.finished(name):
            self.log("%s finished training" % name)
            self.last_scan = 0.0  # its recorded game comes next
        elif code == settings.STOPPED_EXIT:
            return
        elif code == memguard.NONFINITE_EXIT:
            self.fail(name, "a loss or weight is no longer finite")
        elif code == settings.GPU_MEMORY_EXIT and self.parallel > 1:
            self.one_at_a_time("%s ran out of GPU memory" % name)
        else:
            rd = self.ctx.run_dir(name)
            n = record_death(rd, {"exit_code": code, "memory": self.memory(), "running": sorted(self.trainers.running)})
            self.log("%s died (exit code %s, death %d); memory %s" % (name, code, n, self.memory()))
            if n - max([0] + [x["deaths"] for x in self.releases(name)]) > settings.TRAINER_RESTARTS:
                self.fail(name, "its trainer died %d times, the last with exit code %s" % (n, code))

    def one_at_a_time(self, why):
        """Two runs don't fit after all: both save, and the earlier one goes on alone."""
        for name, code in self.trainers.stop(settings.GUARD_GRACE_S - 20):
            self.log("%s left with exit code %s" % (name, code))
            if code == memguard.NONFINITE_EXIT:
                self.fail(name, "a loss or weight is no longer finite")
        self.set_parallel(1, why)
        if self.guard.tripped is not None:
            self.guard.recover("the second run")

    def _trip_hook(self, hook):
        """The smoke's memory-guard trip, once two runs are in PPO."""
        if hook in self.ctx.hooks and len(self.trainers.running) > 1 and all(os.path.exists(os.path.join(t["rd"], "curve.jsonl")) for t in self.trainers.running.values()) and self.ctx.fire(hook):
            with self.guard.test_cap(1):
                self.guard.sample()

    # Evaluations.

    def wanted(self, name):
        """[(nominal step, kind)] whose snapshot may be evaluated now. The last snapshot's wait
        until the run is done: a kill before its last checkpoint would take it again."""
        for nominal, kinds in settings.snapshots(self.ctx.scale, name.rsplit("-seed", 1)[0]).items():
            if nominal == self.ctx.scale.stop_steps and not self.finished(name):
                continue
            for kind in kinds:
                yield nominal, kind

    def scan(self):
        """Queues the games that the snapshots on disk still lack."""
        ctx = self.ctx
        self.last_scan = time.time()
        for r in ctx.phase1s + ctx.runs:
            name, rd = settings.run_name(*r), ctx.run_dir(settings.run_name(*r))
            if name in self.settled or not os.path.isdir(os.path.join(rd, "snapshots")):
                continue
            for nominal, kind in self.wanted(name):
                side = context.sidecar(rd, nominal)
                if side is None or (name, nominal, kind, side["snapshot_id"]) in self.queued:
                    continue
                self.queued.add((name, nominal, kind, side["snapshot_id"]))
                seeds = settings.seeds_of(ctx.scale, kind)
                have = context.played(rd, nominal, kind, seeds)
                for seed in seeds:
                    if seed not in have:
                        self.pool.submit((name, nominal, kind, seed, side["snapshot_id"]), tasks.policy_game, self.game_job(r, nominal, kind, seed, side), priority=settings.PRIORITY[kind])
            if self.finished(name):
                self.settled.add(name)

    def game_job(self, run, nominal, kind, seed, side):
        name = settings.run_name(*run)
        rd, hook = self.ctx.run_dir(name), "%s-%s-%d" % (name, kind, seed)
        die = {"worker-dies-" + hook: self.ctx.path("hooks", "worker-dies-" + hook), "worker-always-dies-" + hook: "always"}
        record = kind in ("record", "clip")
        job = self.policy_job(
            snapshot=os.path.join(rd, "snapshots", side["file"]), snapshot_id=side["snapshot_id"], seed=seed,
            record_dir=os.path.join(rd, "recordings", "%d-%s-%s" % (nominal, kind, side["snapshot_id"][:8])) if record else None,
            player="gunbird-gamma %s step %d" % (name, side["step"]),
            clip_out=os.path.join(rd, "clips", "%s-%d.mp4" % (name, nominal)) if kind == "clip" else None,
            trace_out=os.path.join(rd, "traces", "%d" % nominal, "%d.npz" % seed) if kind == "final" else None,
            die=next((v for k, v in die.items() if k in self.ctx.hooks), None),
        )
        if "load-check-" + hook in self.ctx.hooks:
            job["snapshot_id"] = "not this one"
        if job["die"]:
            os.makedirs(self.ctx.path("hooks"), exist_ok=True)
        return job

    def collect(self, key, how, value):
        name, nominal, kind, seed, sid = key
        path = context.game_path(self.ctx.run_dir(name), nominal, kind, seed)
        if how == "raised":
            if value.kind == "LoadCheckFailed":
                self.halt()
                raise Stop("load-check-failed", settings.LOAD_CHECK_EXIT, "a snapshot failed its load check: %s" % value)
            value = str(value)
        if how != "done":
            self.log("%s: the %s game of seed %d at %d is recorded as failed (--resume tries it again): %s" % (name, kind, seed, nominal, value))
            progress.write_json(path, {"failed": value, "snapshot_id": sid})
            return
        progress.write_json(path, value)
        self.game_s.append(value["seconds"])
        if kind == "record":
            self.redo_delivery(name)
        if kind == "clip":
            if "clip" in value:
                progress.add_clip(self.ctx.progress, name, nominal, value["clip"]["path"], value, self.log)
            else:
                self.log("%s: the clip at %d couldn't be made from its recording: %s" % (name, nominal, value["clip_error"]))

    def redo_delivery(self, name):
        """Delivers the run's recorded game if it has been played and isn't in the index."""
        sc, rd = self.ctx.scale, self.ctx.run_dir(name)
        game = context.played(rd, sc.stop_steps, "record", (sc.clip_seed,)).get(sc.clip_seed)
        if game is None or not self.finished(name):
            return
        arm, seed = name.rsplit("-seed", 1)
        try:
            line = deliver.deliver(self.ctx.d["games_dir"], arm=arm, seed=int(seed), steps=sc.stop_steps, game=game)
        except (OSError, RuntimeError) as e:  # tried again with every status and at the end
            self.log("%s: its recorded game couldn't be copied: %r" % (name, e))
            if name not in self.undelivered:
                self.undelivered.append(name)
            return
        if name in self.undelivered:
            self.undelivered.remove(name)
        if line:
            self.log("RECORDED GAME %s: %s (score %s, distance %.0f, %s stages)" % (name, line["path"], line["score"], line["distance"], line["stages"]))

    def redeliver(self):
        for name in list(self.undelivered):
            self.redo_delivery(name)

    def missing(self, runs):
        """The evaluation games that ``runs`` still lack."""
        out = []
        for r in runs:
            name = settings.run_name(*r)
            for nominal, kinds in settings.snapshots(self.ctx.scale, r[0]).items():
                for kind in kinds:
                    seeds = settings.seeds_of(self.ctx.scale, kind)
                    have = context.played(self.ctx.run_dir(name), nominal, kind, seeds)
                    out += [(name, nominal, kind, s) for s in seeds if s not in have]
        return out

    # Progress.

    def status(self):
        """status.json and the curves of the runs that changed."""
        ctx, sc = self.ctx, self.ctx.scale
        rows, held = [], self.held()
        waiting = {k[0] for k in self.pool.pending()} if self.pool and not self.stage.startswith("stopped") else set()
        for arm, seed in ctx.runs:
            name = settings.run_name(arm, seed)
            if name in self.closed_rows:
                rows.append(self.closed_rows[name])
                continue
            rd, done = ctx.run_dir(name), self.finished(name)
            curve = progress.read_jsonl(os.path.join(rd, "curve.jsonl")) if os.path.isdir(rd) else []
            step = curve[-1]["global_step"] if curve else 0
            state = "done" if done else "training" if name in self.trainers.running else "held" if name in held else "started" if os.path.isdir(rd) else "waiting"
            sps = curve[-1]["sps_recent"] if curve else None
            rows.append({"run": name, "arm": arm, "seed": seed, "state": state, "steps": step, "total": sc.schedule_steps, "percent": round(100 * step / sc.schedule_steps, 2), "sps": sps, "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl")))})
            if curve:
                self.curve(name, curve, done)
            if done and name in self.settled and name not in waiting:
                self.closed_rows[name] = rows[-1]  # nothing of it changes any more
        wall = self.wall_fn() / 60
        progress.publish_json(os.path.join(ctx.progress, "status.json"), {
            "id": ctx.d["id"], "commit": ctx.d["commit"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": self.stage,
            "percent": round(sum(r["percent"] for r in rows) / len(rows), 2), "wall_min": round(wall, 1), "share_min": ctx.d["budget_min"], "wall_vs_share": round(wall / ctx.d["budget_min"], 3), "projected_min": self.projection(), "held": held, "no_new_runs": os.path.exists(ctx.path("hold.json")) and not ctx.d["accept_projection"],
            "waiting_games": len(self.pool.pending()) if self.pool and not self.stage.startswith("stopped") else 0, "evaluator_deaths": len(progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))), "runs": rows, "phase1s": {n: "held" if n in held else "done" if self.finished(n) else "training" if n in self.trainers.running else "waiting" for n in (settings.run_name(*p) for p in ctx.phase1s)},
        }, self.log)
        self.last_status = time.time()

    def curve(self, name, rows, done):
        sc, rd = self.ctx.scale, self.ctx.run_dir(name)
        evals = {}
        for nominal, kinds in settings.snapshots(sc, name.rsplit("-seed", 1)[0]).items():
            for kind in set(kinds) & {"eval", "final"}:
                got = context.played(rd, nominal, kind, settings.seeds_of(sc, kind))
                if len(got) == len(settings.seeds_of(sc, kind)):
                    evals[nominal] = means(got.values())
        out = progress.curve_rows(rows, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=max(sc.table_every // 10, 1), frameskip=self.ctx.spec.frameskip, weights=games.GUNBIRD_WEIGHTS, finished=done)
        progress.write_curve(os.path.join(self.ctx.progress, "curves", "%s.csv" % name), out, self.log)


def means(games):
    """The measures' means over games."""
    games = list(games)
    mean = lambda f: sum(map(f, games)) / len(games)  # noqa: E731
    return {
        "distance_mean": mean(lambda g: g["distance"]), "past_stage1_rate": mean(lambda g: float(g["stage"] >= 1)), "score_mean": mean(lambda g: g["score"]),
        "boss_points": mean(lambda g: g["measures"]["boss_points"]), "stage_mean": mean(lambda g: g["stage"]), "frames_mean": mean(lambda g: g["frames"]),
    }

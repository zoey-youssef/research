"""The run's one long-lived process (plan.md, "What runs"): the baselines, the measure stage, then the
12 trainers, one or two at a time, beside one shared pool of evaluation workers. It owns the
memory guard, which counts everything below it. Torch-free: on Windows that saves gigabytes of
commit, and a crash inside torch can't take it along.

Everything finished is on disk (`context`), so `Scheduler.run` started again goes on at the first
unfinished item.
"""

from __future__ import annotations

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
"""Iterations a network's present speed is taken from (`Scheduler.projection`)."""
SKIP_ROWS = 3
"""Iterations left out of a speed: the first ones warm the GPU and the environments up."""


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


def speed(rows, start=None, end=None):
    """Steps per second over a throwaway run's iterations, the first ones left out, between the
    times ``start`` and ``end``. None with under two such iterations."""
    rows = rows[min(SKIP_ROWS, max(0, len(rows) - 2)):]
    rows = [r for r in rows if (start is None or r["t"] >= start) and (end is None or r["t"] <= end)]
    if len(rows) < 2 or rows[-1]["t"] <= rows[0]["t"]:
        return None
    return (rows[-1]["global_step"] - rows[0]["global_step"]) / (rows[-1]["t"] - rows[0]["t"])


def speeds_together(logs):
    """The speeds of runs that ran side by side, over the time both were in PPO."""
    kept = [rows[min(SKIP_ROWS, max(0, len(rows) - 2)):] for rows in logs]
    start, end = max(r[0]["t"] for r in kept), min(r[-1]["t"] for r in kept)
    return [speed(rows, start, end) for rows in logs]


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
        self.busy = None
        self.closed_rows, self.tails = {}, {}
        os.makedirs(ctx.path("runs"), exist_ok=True)

    # The whole run.

    def run(self):
        """Every stage to the end, or to the first stop: (outcome, exit code)."""
        try:
            self._stage("baselines", self.play_baselines)
            self._stage("measure", self.measure)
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
            baselines.check_files(ctx.d["baselines"])
            want = {name: baselines.recorded(b) for name, b in ctx.d["baselines"].items()}
        except baselines.BaselineFailed as e:
            raise Stop("baseline-failed", settings.BASELINE_EXIT, str(e)) from e
        for torch_free in (True, False):
            todo = [(n, s) for n, b in ctx.d["baselines"].items() if ("checkpoint" not in b) == torch_free for s in b["seeds"] if not os.path.exists(self._baseline_path(n, s))]
            if not todo:
                continue
            self.make_pool(min(ctx.scale.burst, len(todo)), torch_free=torch_free)
            for name, seed in todo:
                self.pool.submit((name, seed), tasks.random_game if torch_free else tasks.policy_game, self.baseline_job(name, seed), priority=0)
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
        gaps = [g["load_gap"] for g in every if g.get("load_gap") is not None]
        progress.write_json(done, {"ok": not (diffs or problems), "differences": diffs, "boss_problems": problems, "games": {n: len(g) for n, g in got.items()}, "first_boss_clock": [clocks[0], clocks[-1], len(clocks)] if clocks else None, "bosses": sum(len(g["bosses"]) for g in every), "load_gap": max(gaps) if gaps else None})
        if diffs or problems:
            raise Stop("baseline-failed", settings.BASELINE_EXIT, "%d difference(s) from the recorded games, %d problem(s) with the boss byte: %s" % (len(diffs), len(problems), "; ".join((diffs + problems)[:5])))
        self.log("baselines: %d games, all as recorded; the first boss at clock %d to %d in %d games" % (len(every), clocks[0], clocks[-1], len(clocks)))

    def _baseline_path(self, name, seed):
        return self.ctx.path("baselines", name, "%d.json" % seed)

    def baseline_games(self, name):
        return [progress.read_json(self._baseline_path(name, s)) for s in self.ctx.d["baselines"][name]["seeds"]]

    def baseline_job(self, name, seed):
        b = self.ctx.d["baselines"][name]
        if "checkpoint" not in b:
            return {"spec": self.ctx.spec, "mask": self.ctx.mask, "seed": seed}
        return self.policy_job(network="stack", snapshot=b["checkpoint"], snapshot_id=None, seed=seed)

    def policy_job(self, *, network, snapshot, snapshot_id, seed, record_dir=None, player=None, clip_out=None, die=None):
        ctx = self.ctx
        return {"spec": ctx.spec, "network": network, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "snapshot": snapshot, "snapshot_id": snapshot_id, "probe": ctx.path("probe.npy"), "seed": seed, "record_dir": record_dir, "player": player, "clip_out": clip_out, "die": die}

    # Measuring one and two runs at once.

    def measure(self):
        """plan.md, "Two runs at once": throwaway runs alone and together, then the bars, then the
        projection of the whole run's time."""
        ctx, path = self.ctx, self.ctx.path("measure.json")
        m = progress.read_json(path) if os.path.exists(path) else {"alone": {}}
        cells = settings.measured_pair(ctx.d["hold"])
        if "problems" in m and not set(cells) <= set(m["pair"]):
            # A cell that was held when this was measured may start now, and may be heavier.
            self.log("measuring again: %s may start now, and %s was measured" % (" and ".join(cells), " and ".join(m["pair"])))
            if os.path.exists(ctx.path("parallel.json")):
                os.remove(ctx.path("parallel.json"))
            m = {"alone": {c: v for c, v in m["alone"].items() if c in cells}}
            progress.write_json(path, m)
        if "problems" not in m:
            self.make_pool(ctx.scale.workers)
            for cell in dict.fromkeys(cells):
                if cell not in m["alone"]:
                    _, logs = self.throwaway([cell])
                    m["alone"][cell] = {"sps": speed(logs[0]), **self.peaks}
                    progress.write_json(path, m)
                    self.beat_fn()
            failed, logs = self.throwaway(cells)
            m["pair"], m["together"] = cells, dict(self.peaks)
            if failed:
                m["problems"] = [failed]
            else:
                both = speeds_together(logs)
                if None in both:
                    raise Stop("measure-failed", settings.TRAINER_EXIT, "the two throwaway runs' PPO phases didn't overlap long enough to measure a speed")
                m["together"].update(sps=both, combined=sum(s / m["alone"][c]["sps"] for c, s in zip(cells, both)))
                m["problems"] = settings.two_at_once(m["together"]["commit_gb"], m["together"]["gpu_gb"], m["together"]["combined"])
            m["parallel"], free = 1 if m["problems"] else 2, [r for r in ctx.runs if r[0] not in ctx.d["hold"]]
            m["sps"] = {settings.CELLS[c]["network"]: m["alone"][c]["sps"] * (1.0 if m["problems"] else m["together"]["combined"] / 2) for c in reversed(cells)}
            m["projected_min"] = settings.projected_min({r: ctx.scale.total for r in free}, m["sps"], m["parallel"], self.wall_fn() / 60, len(free))
            progress.write_json(path, m)
            self.log("measured: %s" % m)
            self.log("two runs at once: %s; the runs not held should take %.0f min in all" % ("no: " + "; ".join(m["problems"]) if m["problems"] else "yes", m["projected_min"]))
        limit = ctx.d["budget_min"]
        if m["projected_min"] > limit and not ctx.d["accept_projection"]:
            raise Stop("over-projection", settings.PROJECTION_EXIT, "the measured speeds project %.0f min, over the budget's %g; --accept-projection goes on" % (m["projected_min"], limit))
        if not os.path.exists(ctx.path("parallel.json")):
            self.set_parallel(ctx.d["force_parallel"] or m["parallel"], "; ".join(m["problems"]) or "measured")

    def throwaway(self, cells):
        """Runs throwaway trainers of ``cells`` side by side with the evaluator busy. Returns (why
        they can't run side by side or None, their logs) and leaves the peaks in ``self.peaks``."""
        ctx, sc = self.ctx, self.ctx.scale
        for attempt in range(settings.TRAINER_RESTARTS + 1):
            n = 1 + sum(d.startswith("measure-") for d in os.listdir(ctx.path("runs")))
            twice = len(set(cells)) < len(cells)  # one cell beside itself: seeds 1 and 2
            names = ["measure-%d-%s%s" % (n, c, "-seed%d" % (i + 1) if twice else "") for i, c in enumerate(cells)]
            self.guard.window_start()
            self.gpu_peak = None
            for i, (name, cell) in enumerate(zip(names, cells)):
                self.trainers.start(self.trainer_job(name, cell, i + 1 if twice else 0, stop_steps=sc.measure_steps, pretrain_steps=sc.measure_pretrain_steps, share=len(cells), beside=names))
            codes, failed = {}, None
            while self.trainers.running and failed is None:
                if self.guard.tripped is not None and len(cells) > 1:
                    failed = "the memory guard tripped"
                    break
                self.tick()
                self.sample_gpu()
                self.keep_busy()
                for name, code in self.trainers.poll():
                    codes[name] = code
                    if code == settings.GPU_MEMORY_EXIT and len(cells) > 1:
                        failed = "out of GPU memory"
                    elif code != 0:  # the other one may be waiting for it
                        codes.update(self.trainers.stop(settings.GUARD_GRACE_S - 20))
                        break
                self.pool.pump(wait_s=0.1)
            self.sample_gpu()
            peak, _ = self.guard.window_peak()
            self.peaks = {"commit_gb": peak / GB, "gpu_gb": self.gpu_peak}
            if failed:
                self.trainers.stop(settings.GUARD_GRACE_S - 20)
                self.guard.recover("the second run")
                return failed, None
            bad = {n: c for n, c in codes.items() if c not in (0, settings.STOPPED_EXIT)}
            if not bad and ctx.d["device"] == "cuda" and self.gpu_peak is None:
                raise Stop("measure-failed", settings.TRAINER_EXIT, "nvidia-smi never said how much GPU memory is in use, and the bar needs it")
            if not bad:
                return None, [progress.read_jsonl(os.path.join(ctx.run_dir(n), "curve.jsonl")) for n in names]
            self.fatal(bad)
            self.log("a throwaway run died (%s); measuring again" % bad)
        raise Stop("trainer-died", settings.TRAINER_EXIT, "throwaway runs died %d times: %s" % (settings.TRAINER_RESTARTS + 1, bad))

    def sample_gpu(self):
        """Every second while measuring; a sample the driver doesn't answer is skipped."""
        if self.ctx.d["device"] == "cuda" and time.time() - self.last_gpu >= 1.0:
            self.last_gpu, used = time.time(), gpu_used_gb()
            if used is not None:
                self.gpu_peak = max(self.gpu_peak or 0.0, used)

    def keep_busy(self):
        """A game of the last baseline checkpoint always waits: an evaluator at work is part of
        what is measured."""
        if len(self.pool.pending()) < self.ctx.scale.workers + 1:
            name = [n for n, b in self.ctx.d["baselines"].items() if "checkpoint" in b][-1]
            self.busy = (self.busy or 0) + 1
            self.pool.submit(("busy", self.busy), tasks.policy_game, self.baseline_job(name, 1000 + self.busy % 100), priority=9)

    def set_parallel(self, n, why):
        progress.write_json(self.ctx.path("parallel.json"), {"parallel": n, "why": why, "t": time.time()})
        self.log("%s at a time from here (%s)" % ("one run" if n == 1 else "%d runs" % n, why))

    @property
    def parallel(self):
        return progress.read_json(self.ctx.path("parallel.json"))["parallel"]

    def trainer_job(self, name, cell, seed, *, stop_steps=None, pretrain_steps=None, share=1, beside=(), phase1_only=False):
        return {"name": name, "cell": cell, "seed": seed, "throwaway": stop_steps is not None, "phase1_only": phase1_only, "stop_steps": stop_steps, "pretrain_steps": pretrain_steps, "gpu_cap_gb": settings.BARS["gpu_gb"] / share, "beside": list(beside)}

    # Phase 1 of every kickstarted run.

    def imitate(self):
        """Trains and judges phase 1 of all the kickstarted runs before the first real run starts
        (plan.md, "Plan changes"), so that one that learned nothing costs minutes, not days."""
        ctx = self.ctx
        todo = [r for r in ctx.runs if settings.CELLS[r[0]]["kick"] and r[0] not in ctx.d["hold"]]
        self.check_lengths(todo)
        while True:
            self.tick()
            if self.guard.tripped is not None:
                self.one_at_a_time("the memory guard tripped")
            for name, code in self.trainers.poll():
                self.ended(name, code)
            judged = [r for r in todo if self.phase1(r) is not None]
            running = [r for r in todo if settings.run_name(*r) in self.trainers.running]
            if len(judged) == len(todo) and not running:
                break
            parallel = self.parallel
            while len(running) < parallel:
                r = settings.next_run(todo, judged, running)
                if r is None:
                    break
                self.trainers.start(self.trainer_job(settings.run_name(*r), *r, share=parallel, phase1_only=True))
                running.append(r)
            time.sleep(0.1)
        for cell in self.held():
            self.log("%s: held by hand (--hold)" % cell if cell in ctx.d["hold"] else "%s: PHASE 1 FAILED, so this cell waits for a decision; the others go on (--release %s starts it all the same)" % (cell, cell))

    def check_lengths(self, runs):
        """Stops if a phase 1 finished under other settings (plan.md, "Plan changes") would be taken
        for the one its cell has now."""
        for r in runs:
            found = self.phase1(r)
            if found is None:
                continue
            ran = found.get("length", settings.UNRECORDED_LENGTH)
            now = settings.phase1_length(self.ctx.scale, settings.ppo_config(self.ctx.scale, settings.CELLS[r[0]]["network"]), r[0])
            if ran != now:
                raise Stop("phase1-of-another-length", settings.PHASE1_LENGTH_EXIT, "%s's phase 1 ran %s, not %s: move its folder away to train it again" % (settings.run_name(*r), ran, now))

    def phase1(self, run):
        """What phase 1 of ``run`` came to, or None before its end."""
        path = os.path.join(self.ctx.run_dir(settings.run_name(*run)), "phase1.json")
        return progress.read_json(path) if os.path.exists(path) else None

    def held(self):
        """The cells that wait: held by hand (``--hold``), or a run's phase 1 failed and nobody has
        released the cell."""
        out = [c for c in settings.CELLS if c in self.ctx.d["hold"]]
        for r in self.ctx.runs:
            if r[0] not in out and r[0] not in self.ctx.d["release"] and not (self.phase1(r) or {"passed": True})["passed"]:
                out.append(r[0])
        return out

    # Training.

    def begun(self, run):
        """Whether ``run`` is one of those going or done: its training has been started."""
        return os.path.exists(os.path.join(self.ctx.run_dir(settings.run_name(*run)), "begun"))

    def projection(self):
        """The whole run's minutes as they look now, or None before the measure stage is over. A
        network's speed is the median of its latest iterations, whichever runs', at the present number of
        runs at once; until it has some, the measured one."""
        ctx = self.ctx
        if not os.path.exists(ctx.path("parallel.json")):
            return None
        par, m = progress.read_json(ctx.path("parallel.json")), progress.read_json(ctx.path("measure.json"))
        sps = {net: v if par["parallel"] == m["parallel"] else min(a["sps"] for c, a in m["alone"].items() if settings.CELLS[c]["network"] == net) for net, v in m["sps"].items()}
        left, recent, unfinished, held = {}, {}, 0, self.held()
        for r in ctx.runs:
            if r[0] in held:  # it takes no time until it is released
                continue
            name = settings.run_name(*r)
            rd = ctx.run_dir(name)
            unfinished += name not in self.closed_rows
            rows = self.tails.get(name)
            if rows is None:
                rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))[-RECENT_ROWS:] if os.path.isdir(rd) else []
            if self.finished(name):
                self.tails[name] = rows
            else:
                left[r] = ctx.scale.total - (rows[-1]["global_step"] if rows else 0)
            recent.setdefault(settings.CELLS[r[0]]["network"], []).extend((x["t"], x["sps_recent"]) for x in rows if x["t"] >= par["t"])
        sps.update({net: statistics.median(x for _, x in sorted(v)[-RECENT_ROWS:]) for net, v in recent.items() if len(v) >= RECENT_ROWS})
        return settings.projected_min(left, sps, par["parallel"], self.wall_fn() / 60, unfinished)

    def startable(self):
        """The runs that may start or go on: all of them but the held cells', until the projection
        passes the budget. From then on, resumes included, only those already started (plan.md,
        "Plan changes")."""
        ctx, path, held = self.ctx, self.ctx.path("hold.json"), self.held()
        runs = [r for r in ctx.runs if r[0] not in held]
        started = [r for r in runs if self.begun(r)]
        if ctx.d["accept_projection"] or len(started) == len(runs):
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
            self._trip_hook()
            if self.guard.tripped is not None:
                self.one_at_a_time("the memory guard tripped")
            for name, code in self.trainers.poll():
                self.ended(name, code)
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
        missing = self.missing(startable)
        if missing:
            raise Stop("evaluations-failed", settings.EVAL_EXIT, "%d evaluation games are missing (%s); --resume tries them again" % (len(missing), ", ".join("%s %s at %d, seed %d" % (n, k, b, s) for n, b, k, s in missing[:5])))
        if self.undelivered:
            raise Stop("evaluations-failed", settings.EVAL_EXIT, "the recorded games of %s couldn't be copied; --resume tries again" % ", ".join(self.undelivered))
        if len(startable) < len(ctx.runs):
            import report  # here, since it needs this module

            held = self.held()
            table = report.write_finished(self, startable)
            if any(r not in startable and r[0] not in held for r in ctx.runs):
                raise Stop("over-projection", settings.PROJECTION_EXIT, "%d of the %d runs are done (%s); the rest would take the whole past the budget (hold.json); --accept-projection starts them" % (len(startable), len(ctx.runs), table))
            raise Stop("phase1-held", settings.PHASE1_EXIT, "%d of the %d runs are done (%s); held: %s, by hand or since phase 1 failed (--release starts the latter all the same)" % (len(startable), len(ctx.runs), table, ", ".join(held)))

    def finished(self, name):
        return os.path.exists(os.path.join(self.ctx.run_dir(name), "done.json"))

    def ended(self, name, code):
        if code == 0 and self.finished(name):
            self.log("%s finished training" % name)
            self.last_scan = 0.0  # its recorded game comes next
            return
        if code == settings.STOPPED_EXIT or (code == 0 and self.stage == "phase 1" and os.path.exists(os.path.join(self.ctx.run_dir(name), "phase1.json"))):
            return
        self.fatal({name: code})
        if code == settings.GPU_MEMORY_EXIT and self.parallel > 1:
            self.one_at_a_time("%s ran out of GPU memory" % name)
            return
        n = record_death(self.ctx.run_dir(name), {"exit_code": code, "memory": self.memory(), "running": sorted(self.trainers.running)})
        self.log("%s died (exit code %s, death %d); memory %s" % (name, code, n, self.memory()))
        if n > settings.TRAINER_RESTARTS:
            self.halt()
            raise Stop("trainer-died", settings.TRAINER_EXIT, "%s died %d times" % (name, n))

    def fatal(self, codes):
        """Stops everything for what a restart wouldn't mend."""
        for name, code in codes.items():
            if code == memguard.NONFINITE_EXIT:
                self.halt()
                raise Stop("non-finite", code, "a loss or weight of %s is no longer finite" % name)

    def one_at_a_time(self, why):
        """Two runs don't fit after all: both save, and the earlier one goes on alone."""
        for name, code in self.trainers.stop(settings.GUARD_GRACE_S - 20):
            self.log("%s left with exit code %s" % (name, code))
            if code not in (0, settings.STOPPED_EXIT):
                self.fatal({name: code})
        self.set_parallel(1, why)
        if self.guard.tripped is not None:
            self.guard.recover("the second run")

    def _trip_hook(self):
        """The smoke's memory-guard trip, once two runs are in PPO."""
        if "trip" in self.ctx.hooks and len(self.trainers.running) > 1 and all(os.path.exists(os.path.join(t["rd"], "curve.jsonl")) for t in self.trainers.running.values()) and self.ctx.fire("trip"):
            with self.guard.test_cap(1):
                self.guard.sample()

    # Evaluations.

    def wanted(self, name):
        """[(nominal step, kind)] whose snapshot may be evaluated now. The last snapshot's wait
        until the run is done: a kill before its last checkpoint would take it again."""
        cell = name.rsplit("-seed", 1)[0]
        for nominal, kinds in settings.snapshots(self.ctx.scale, cell).items():
            if nominal == self.ctx.scale.stop_steps and not self.finished(name):
                continue
            for kind in kinds:
                yield nominal, kind

    def scan(self):
        """Queues the games that the snapshots on disk still lack."""
        ctx = self.ctx
        self.last_scan = time.time()
        for r in ctx.runs:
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
            network=settings.network(run[0], self.ctx.d["lstm_norm"]), snapshot=os.path.join(rd, "snapshots", side["file"]), snapshot_id=side["snapshot_id"], seed=seed,
            record_dir=os.path.join(rd, "recordings", "%d-%s-%s" % (nominal, kind, side["snapshot_id"][:8])) if record else None,
            player="gunbird-2x2 %s step %d" % (name, side["step"]),
            clip_out=os.path.join(rd, "clips", "%s-%d.mp4" % (name, nominal)) if kind == "clip" else None,
            die=next((v for k, v in die.items() if k in self.ctx.hooks), None),
        )
        if "load-check-" + hook in self.ctx.hooks:
            job["snapshot_id"] = "not this one"
        if job["die"]:
            os.makedirs(self.ctx.path("hooks"), exist_ok=True)
        return job

    def collect(self, key, how, value):
        if key[0] == "busy":
            return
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
        cell, seed = name.rsplit("-seed", 1)
        try:
            line = deliver.deliver(self.ctx.d["games_dir"], cell=cell, seed=int(seed), steps=sc.stop_steps, game=game)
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
        for cell, seed in ctx.runs:
            name = settings.run_name(cell, seed)
            if name in self.closed_rows:
                rows.append(self.closed_rows[name])
                continue
            rd, done = ctx.run_dir(name), self.finished(name)
            curve = progress.read_jsonl(os.path.join(rd, "curve.jsonl")) if os.path.isdir(rd) else []
            phase1 = progress.read_jsonl(os.path.join(rd, "imitation.jsonl")) if not curve and settings.CELLS[cell]["kick"] else []
            step = curve[-1]["global_step"] if curve else phase1[-1]["steps"] if phase1 else 0
            state = "done" if done else "training" if name in self.trainers.running else "held" if cell in held else "started" if os.path.isdir(rd) else "waiting"
            sps = curve[-1]["sps_recent"] if curve else None
            rows.append({"run": name, "cell": cell, "seed": seed, "state": state, "steps": step, "total": sc.total, "percent": round(100 * step / sc.total, 2), "sps": sps, "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl")))})
            if curve:
                self.curve(name, curve, done)
            if done and name in self.settled and name not in waiting:
                self.closed_rows[name] = rows[-1]  # nothing of it changes any more
        wall = self.wall_fn() / 60
        progress.publish_json(os.path.join(ctx.progress, "status.json"), {
            "id": ctx.d["id"], "commit": ctx.d["commit"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": self.stage,
            "percent": round(sum(r["percent"] for r in rows) / len(rows), 2), "wall_min": round(wall, 1), "share_min": ctx.d["budget_min"], "wall_vs_share": round(wall / ctx.d["budget_min"], 3), "projected_min": self.projection(), "held_cells": self.held(), "no_new_runs": os.path.exists(ctx.path("hold.json")) and not ctx.d["accept_projection"],
            "waiting_games": len(self.pool.pending()) if self.pool and not self.stage.startswith("stopped") else 0, "evaluator_deaths": len(progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))), "runs": rows,
        }, self.log)
        self.last_status = time.time()

    def curve(self, name, rows, done):
        sc, rd = self.ctx.scale, self.ctx.run_dir(name)
        evals = {}
        for nominal, kinds in settings.snapshots(sc, name.rsplit("-seed", 1)[0]).items():
            for kind in set(kinds) & {"eval", "final", "imitation"}:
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
        "stage_mean": mean(lambda g: g["stage"]), "frames_mean": mean(lambda g: g["frames"]),
    }

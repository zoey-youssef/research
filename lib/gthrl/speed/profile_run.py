"""Trains N real runs of an experiment side by side, warmed up and with its evaluator busy, and
writes where the time and the memory go (README.md, "Profiling a run").

It stands in for the scheduler of 2026-12-12-gunbird-2x2: it starts that experiment's own trainer
processes (`trainer.Run`, through `probe`) and its evaluator's workers. One case at a time, each
from a fresh start:

    python -I -B -u -X utf8 lib/gthrl/speed/profile_run.py --out D:/x --scale full --device cuda \
        --data-dir D:/research/gth/data --rom-dir D:/research/roms --networks D:/x/networks --at checkpoint \
        --cases stack-kick lstm-kick stack-kick*2 stack-kick+lstm-kick stack-kick*3 \
        --ram-cap-gb 26 --card-cap-gb 9 --gpu-cap-gb 0

A case is cells joined by ``+``, with ``*n`` for n of them. ``<out>``/<case>/report.json has
everything, ``<out>``/report.md the tables, and ``<out>``/needs.json what one run needs (`needs`). Torch-free, as the scheduler: the environment
processes and the evaluator's import this file as their main module."""

import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # as the experiment's main.py
_LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SRC = os.path.join(os.path.dirname(_LIB), "experiments", "2026-12-12-gunbird-2x2", "src")
if __name__ in ("__main__", "__mp_main__"):  # the command and the processes it spawns, not a test that imports it
    sys.path[:0] = [_SRC, _LIB]
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"  # nvidia-smi's order, so that both mean the same card

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

from gthrl.speed.share import DoesntFit, parse_case, shares, usable_cpus  # noqa: E402

PHASES = ("plain", "cprofile", "trace", "memory")
PLAIN_EXTRA_S = 600.0
"""How much longer than asked the undisturbed phase may take to see two iterations of every run, the fewest
that have a speed."""
GB = 1e9


def parse(argv):
    p = argparse.ArgumentParser(description="Profiles N training runs side by side (the module's docstring).")
    p.add_argument("--out", required=True, help="a new folder for what is measured")
    p.add_argument("--cases", nargs="+", required=True, type=parse_case)
    p.add_argument("--scale", required=True, choices=("full", "smoke"), help="Gunbird at the runs' size, or the test core, small")
    p.add_argument("--device", required=True, choices=("cpu", "cuda", "mps"))
    p.add_argument("--data-dir", help="the harness's data directory (full)")
    p.add_argument("--rom-dir", help="the ROM directory (full)")
    p.add_argument("--testcore", help="the test core's library (smoke)")
    p.add_argument("--networks", help="a folder of COPIES of finished runs' folders, <cell>-seed<k>/{teacher.pt, checkpoint.pt}; without it the networks are untrained, and games are short")
    p.add_argument("--at", required=True, choices=("start", "checkpoint"), help="where the runs start: PPO's start, with the teacher at work, or the copied checkpoint, with the teacher's weight where it was")
    p.add_argument("--demos", help="the exported recordings: kickstarted runs first train a phase 1 on them, short but with all it keeps in memory, and their needs cover it. Without it they start at PPO")
    p.add_argument("--ram-cap-gb", type=float, required=True, help="the memory guard's cap on all processes")
    p.add_argument("--card-cap-gb", type=float, required=True, help="a case over this much GPU memory in all, the desktop's included, is reported as not fitting")
    p.add_argument("--gpu-cap-gb", type=float, help="each trainer's allocator cap (0: none)")
    p.add_argument("--needs", help="instead of --gpu-cap-gb: an earlier needs.json, from which each trainer gets its cap, and a case that can't fit isn't started")
    p.add_argument("--margin", type=float, help="with --needs: the part of its live memory that a trainer's cap adds at the least (`gthrl.speed.share`)")
    p.add_argument("--evaluator", choices=("busy", "idle"), default="busy")
    p.add_argument("--update-share", type=float, choices=(1.0, 0.5, 0.25), default=1.0,
                   help="stands in for a faster GPU: an update trains on this part of each minibatch, so the CPU launches as much and the GPU computes less. For speed only: it isn't the same training")
    p.add_argument("--take-turns", action="store_true", help="only one run updates at a time; the others collect steps or wait. The training is the same")
    p.add_argument("--conv-tf32", choices=("on", "off"), default="off", help="whether PPO's convolutions, and with --demos phase 1's, may use TF32 on CUDA (README.md, \"TF32\"), whatever a copied checkpoint was trained with")
    p.add_argument("--encoder-kernels", choices=("torch", "fused"), default="torch", help="what computes the encoder in PPO's update, and with --demos in phase 1's (README.md, \"The encoder's kernels\"), whatever a copied checkpoint was trained with")
    p.add_argument("--warmup-iterations", type=int, default=5)
    p.add_argument("--plain-s", type=float, default=90.0, help="how long the undisturbed speed is measured at the least; a slow machine takes longer, until every run has a speed")
    p.add_argument("--profile-s", type=float, default=10.0)
    p.add_argument("--trace-s", type=float, default=4.0)
    p.add_argument("--stop-with", type=int, metavar="PID", help="end, with every run, once this process is gone")
    p.add_argument("--phases", nargs="+", choices=PHASES, default=list(PHASES))
    a = p.parse_args(argv)
    need = ("testcore",) if a.scale == "smoke" else ("data_dir", "rom_dir")
    if (a.gpu_cap_gb is None) == (a.needs is None) or (a.needs is None) != (a.margin is None):
        p.error("either --gpu-cap-gb, or --needs and --margin")
    missing = ["--" + n.replace("_", "-") for n in need if not getattr(a, n)]
    if missing:
        p.error("--scale %s needs %s" % (a.scale, ", ".join(missing)))
    if a.at == "checkpoint" and not a.networks:
        p.error("--at checkpoint needs --networks")
    a.phases = [x for x in PHASES if x in a.phases]
    return a


# The machine's side of the measuring.


SMI = {"utilization.gpu": 0.01, "memory.used": 1.048576e6, "power.draw": 1.0, "clocks.sm": 1.0}
"""What is asked of nvidia-smi, and what turns each into a share, bytes, watts and MHz. (`gthrun.measure.Smi`
samples it too, but that module imports torch.)"""


def smi_line(line):
    """One line of its answer. A field the card doesn't report ("[N/A]") is None, and so are those of a line cut short."""
    out = dict.fromkeys(SMI)
    for k, x in zip(SMI, line.split(",")):
        try:
            out[k] = float(x) * SMI[k]
        except ValueError:
            pass
    return out


def card():
    """The card the trainers use, torch's first, as nvidia-smi's ``-i`` takes it."""
    return (os.environ.get("CUDA_VISIBLE_DEVICES") or "0").split(",")[0].strip()


class Sampler(threading.Thread):
    """Every ``every_s``: each core's busy share and the RAM in use; on an NVIDIA card also its busy
    share and memory, as the driver says (a share of the time, over the driver's own window)."""

    def __init__(self, every_s, gpu):
        super().__init__(daemon=True)
        self.every_s, self.cores, self.gpu, self.over = every_s, [], [], threading.Event()
        self.smi = None
        if gpu:
            self.smi = subprocess.Popen(
                ["nvidia-smi", "-i", card(), "--query-gpu=" + ",".join(SMI), "--format=csv,noheader,nounits", "-lms", "200"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            )
            threading.Thread(target=self.read_smi, daemon=True).start()

    def read_smi(self):
        for line in self.smi.stdout:
            self.gpu.append({"t": time.time(), **smi_line(line)})

    def run(self):
        import psutil

        psutil.cpu_percent(percpu=True)
        while not self.over.wait(self.every_s):
            self.cores.append((time.time(), [x / 100 for x in psutil.cpu_percent(percpu=True)], psutil.virtual_memory().used))

    def stop(self):
        self.over.set()
        if self.smi is not None:
            self.smi.kill()

    def report(self, start, end):
        import statistics as st

        cores = [(c, ram) for t, c, ram in list(self.cores) if start <= t <= end]
        read = {k: [g[k] for g in list(self.gpu) if start <= g["t"] <= end and g[k] is not None] for k in SMI}
        mean = lambda k: st.mean(read[k]) if read[k] else None  # noqa: E731
        out = {}
        if cores:
            per = [st.mean(c[i] for c, _ in cores) for i in range(len(cores[0][0]))]
            total = [sum(c) for c, _ in cores]
            out["cpu"] = {"logical_cores": len(per), "busy_cores_mean": st.mean(total), "busy_cores_max": max(total), "per_core_share": per, "over_time": [round(x, 2) for x in total]}
        if any(read.values()):
            out["gpu"] = {"busy_share": mean("utilization.gpu"), "memory_peak_bytes": max(read["memory.used"], default=None), "watts": mean("power.draw"), "clock_mhz": mean("clocks.sm"), "samples": len(read["memory.used"])}
        return out

    def gpu_memory(self, since=0.0):
        """The readings of the card's memory in use."""
        return [g["memory.used"] for g in list(self.gpu) if g["t"] >= since and g["memory.used"] is not None]


TRAINER_PID = "trainer-pid"


def role_of(pid, trainer, started):
    """What a process of a run is. On Windows the python.exe of a venv, which is what was started, only
    starts the real Python and waits: the trainer is the process that says so itself (`child`)."""
    return "trainer" if pid == trainer else "other" if pid == started else "environment"


def processes(trainers, pool):
    """[{"role", "run", "pid", "cpu_s", "private_bytes", "resident_bytes"}] of everything that runs."""
    import psutil
    from gthrun import memguard

    found = [("parent", None, psutil.Process())]
    for name, t in trainers.running.items():
        try:
            with open(os.path.join(t["rd"], TRAINER_PID), encoding="utf-8") as f:
                pid = int(f.read())
            tree = [t["ps"], *t["ps"].children(recursive=True)]
        except (psutil.Error, OSError):
            continue
        found += [(role_of(p.pid, pid, t["ps"].pid), name, p) for p in tree]
    known = {p.pid for _, _, p in found}
    evaluators = set(pool.worker_pids()) if pool else set()
    for c in psutil.Process().children(recursive=True):
        if c.pid not in known:
            found.append(("evaluator" if c.pid in evaluators else "other", None, c))
    out = []
    for role, run, p in found:
        try:
            cpu, mem = p.cpu_times(), p.memory_info()
            out.append({"role": role, "run": run, "pid": p.pid, "cpu_s": cpu.user + cpu.system, "private_bytes": memguard.private_bytes(p), "resident_bytes": mem.rss})
        except (psutil.Error, OSError):
            pass
    return out


def by_role(before, after, seconds):
    """The CPU and memory of each kind of process, over the plain phase."""
    cpu0, out = {p["pid"]: p["cpu_s"] for p in before}, {}
    for p in after:
        r = out.setdefault(p["role"], {"processes": 0, "busy_cores": 0.0, "private_bytes": 0, "resident_bytes": 0})
        r["processes"] += 1
        r["busy_cores"] += (p["cpu_s"] - cpu0.get(p["pid"], 0.0)) / seconds
        r["private_bytes"] += p["private_bytes"]
        r["resident_bytes"] += p["resident_bytes"]
    return out


# A case.


class CaseFailed(RuntimeError):
    """``limit``: what the machine ran out of ("GPU memory", "RAM"), None when anything else went wrong."""

    def __init__(self, why, limit=None):
        super().__init__(why)
        self.limit = limit


class Case:
    def __init__(self, a, cells, out):
        import context
        import games
        import settings

        self.a, self.cells, self.out = a, cells, out
        if a.scale == "smoke":
            spec = dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(a.testcore))
        else:
            spec = dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=os.path.abspath(a.data_dir), rom_dir=os.path.abspath(a.rom_dir))
        self.d = {
            "id": "profile", "commit": None, "scale": a.scale, "device": a.device, "spec": spec, "state": os.path.join(out, "state"), "progress": os.path.join(out, "progress"),
            "lstm_norm": "yes", "silence_s": 600.0, "hooks": {},
        }
        if a.demos:
            import progress
            from gthrl.demos import MANIFEST

            held_out, slack = settings.HELD_OUT, 0.0
            if a.scale == "smoke":
                import smoke

                held_out, slack = smoke.HELD_OUT, 5.0
            demos = os.path.abspath(a.demos)
            self.d.update(demos=demos, demos_sha256=progress.sha256(os.path.join(demos, MANIFEST)), held_out=held_out, phase1_slack=slack)
        self.settings = settings
        self.ctx = context.Context(self.d)
        self.log = self.ctx.log = context.logger(os.path.join(out, "log.txt"))

    def prepare(self):
        """The runs' names, and their folders with what they start from. Two runs of a cell take the
        seeds there are in turn: a checkpoint goes on only under its own seed."""
        runs, used = [], {}
        for i, cell in enumerate(self.cells):
            n = used[cell] = used.get(cell, 0) + 1
            seeds = [1]
            if self.a.networks:
                seeds = sorted(int(m[1]) for m in (re.fullmatch(re.escape(cell) + r"-seed(\d+)", f) for f in os.listdir(self.a.networks)) if m)
                if not seeds:
                    raise CaseFailed("%s has no %s-seed<k>" % (self.a.networks, cell))
            seed = seeds[(n - 1) % len(seeds)] if self.a.networks else n
            name = "%d-%s-seed%d" % (i, cell, seed)
            rd = self.ctx.run_dir(name)
            os.makedirs(rd)
            if self.a.networks:
                source = os.path.join(self.a.networks, "%s-seed%d" % (cell, seed))
                for f in ["teacher.pt"] * self.settings.CELLS[cell]["kick"] + ["checkpoint.pt"] * (self.a.at == "checkpoint"):
                    if not os.path.exists(os.path.join(source, f)):
                        raise CaseFailed("%s has no %s" % (source, f))
                    shutil.copyfile(os.path.join(source, f), os.path.join(rd, f))
            runs.append((name, cell, seed))
        return runs

    def keep_busy(self, snapshot, network):
        """An evaluation game always waits, as in the experiment's own measuring."""
        import tasks

        while self.pool is not None and len(self.pool.pending()) < self.ctx.scale.workers + 1:
            self.games += 1
            self.pool.submit(("busy", self.games), tasks.policy_game, {
                "spec": self.ctx.spec, "network": network, "obs_hwc": self.ctx.obs_hwc, "mask": self.ctx.mask, "snapshot": snapshot, "snapshot_id": None, "probe": None,
                "seed": 1000 + self.games % 100, "record_dir": None, "player": None, "clip_out": None, "die": None}, priority=9)

    def look_after(self):
        """One turn of every wait: the guard, the trainers' exits, the evaluator."""
        if self.a.stop_with is not None and not alive(self.a.stop_with):
            raise SystemExit("process %d, which started this, is gone" % self.a.stop_with)
        if self.guard.tripped is not None:
            raise CaseFailed("RAM: " + self.guard.tripped, limit="RAM")
        for name, code in self.trainers.poll():
            if code == self.settings.GPU_MEMORY_EXIT:
                raise CaseFailed("GPU memory: %s ran out" % name, limit="GPU memory")
            raise CaseFailed("%s ended with exit code %s (its trainer.log says why)" % (name, code))
        snapshot = next((p for p in (os.path.join(self.ctx.run_dir(n), f) for n, _, _ in self.runs for f in ("teacher.pt", "checkpoint.pt", "untrained.pt")) if os.path.exists(p)), None)
        if self.pool is None:
            time.sleep(0.1)
            return
        if snapshot:
            owner = next(c for n, c, _ in self.runs if os.path.dirname(snapshot) == self.ctx.run_dir(n))
            mine = os.path.join(self.out, "evaluated.pt")
            if self.snapshot is None and copied(snapshot, mine):
                self.snapshot = mine, self.settings.network(owner, "yes")
            if self.snapshot is not None:
                self.keep_busy(*self.snapshot)
        for key, kind, value in self.pool.pump(wait_s=0.1):
            if kind != "done":
                raise CaseFailed("the evaluator's game %s %s: %s" % (key, kind, value))
            self.played.append((time.time(), value["length"], value["seconds"]))

    def wait(self, ready, limit_s, what):
        end = time.time() + limit_s
        while not ready():
            if time.time() > end:
                raise CaseFailed("%s took over %g s" % (what, limit_s))
            self.look_after()

    def run(self):
        import progress
        import tasks
        from gthrl.evalpool import EvalPool
        from gthrun import memguard
        from scheduler import speed
        from trainers import Trainers

        a, st = self.a, self.settings
        os.makedirs(self.out, exist_ok=True)  # the log made it
        sampler = Sampler(0.25, a.device == "cuda")
        sampler.start()
        time.sleep(2.0)
        result = {"cells": self.cells, "update_share": a.update_share, "take_turns": a.take_turns, "conv_tf32": a.conv_tf32, "encoder_kernels": a.encoder_kernels, "usable_cpus": usable_cpus(), "gpu_memory_before_bytes": max(sampler.gpu_memory(), default=None)}
        self.runs = []
        self.games, self.played, self.snapshot = 0, [], None
        phases = [*a.phases, "end"]
        self.result, self.sampler = result, sampler
        self.guard = memguard.MemoryGuard(memguard.caps("cpu", ram_cap_gb=a.ram_cap_gb)["ram_cap_bytes"], self.log, device="cpu", grace_s=st.GUARD_GRACE_S).start()
        self.guard.window_start()
        self.since, result["peaks"] = 0.0, {}
        self.trainers = Trainers(self.ctx, silence_s=600.0, command=lambda path: [sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--child", path])
        self.pool = None
        try:
            result["gpu_caps_bytes"] = caps = self.caps(result["gpu_memory_before_bytes"])
            self.runs = self.prepare()
            names = [n for n, _, _ in self.runs]
            if a.evaluator == "busy":
                self.pool = EvalPool(workers=self.ctx.scale.workers, initializer=tasks.init_policy_worker, initargs=(self.ctx.scale.eval_threads,), tries=3, timeout_s=3600.0, log_dir=os.path.join(self.out, "evaluator"), memory=lambda: None, out_of_memory=tasks.out_of_memory)
            for (name, cell, seed), cap in zip(self.runs, caps):
                self.trainers.start({
                    "name": name, "cell": cell, "seed": seed, "throwaway": True, "phase1_only": False, "stop_steps": self.ctx.scale.schedule_steps, "pretrain_steps": self.ctx.scale.measure_pretrain_steps if a.demos else None,
                    "gpu_cap_gb": (cap or 0) / GB, "beside": names,
                    "probe": {"phases": phases, "update_share": a.update_share, "turns": a.take_turns, "conv_tf32": a.conv_tf32 == "on", "encoder_kernels": a.encoder_kernels, "seconds": {"cprofile": a.profile_s, "trace": a.trace_s}},
                })
            files = [os.path.join(self.ctx.run_dir(n), "curve.jsonl") for n in names]
            self.wait(lambda: all(lines(f) > a.warmup_iterations for f in files), 900, "warming up")
            for k, phase in enumerate(phases):
                self.begin(names, k)
                if phase == "plain":
                    before, t0 = processes(self.trainers, self.pool), time.time()
                    self.wait(lambda: time.time() - t0 >= a.plain_s and all(speed(progress.read_jsonl(f), t0) for f in files), a.plain_s + PLAIN_EXTRA_S, "the plain phase")  # noqa: B023
                    t1 = time.time()
                    self.peaks("undisturbed")
                    result["plain"] = {"start": t0, "end": t1, **sampler.report(t0, t1), "processes": by_role(before, processes(self.trainers, self.pool), t1 - t0)}
                else:
                    self.wait(lambda: all(os.path.exists(os.path.join(self.ctx.run_dir(n), "phase-%d.json" % k)) for n in names), 900, "the phase " + phase)  # noqa: B023
                    self.peaks(phase)
            result["evaluator_games"] = [g for g in self.played if "plain" in result and result["plain"]["start"] <= g[0] <= result["plain"]["end"]]
        except CaseFailed as e:
            self.log("stopped: %s" % e)
            result["stopped"], result["limit"] = str(e), e.limit
        finally:
            end_trainers(self.trainers, self.guard)
            if self.pool is not None:
                self.pool.close()
            self.guard.stop()
            sampler.stop()
        if self.guard.window is not None and "stopped" in result:  # what it had reached
            self.peaks("until it stopped")
        result["fits"], result["why_not"] = fits(result["peaks"].get("undisturbed"), result.get("stopped"), result.get("limit"), a.card_cap_gb * GB, a.device == "cuda")
        if result["fits"] is False:
            result["limit"] = result.get("limit") or "GPU memory"  # more than --card-cap-gb in use
        result["guard"] = self.guard.summary()
        result["runs"] = self.collect(phases, result.get("plain"))
        return result

    def caps(self, before):
        """Each trainer's cap on its PyTorch's GPU memory, in bytes; None or 0: none."""
        a = self.a
        if a.needs is None:
            return [a.gpu_cap_gb * GB] * len(self.cells)
        if before is None:
            raise CaseFailed("nvidia-smi never said how much GPU memory is in use")
        with open(a.needs, encoding="utf-8") as f:
            needs = json.load(f)
        try:
            return shares(needs, self.cells, gpu_free=a.card_cap_gb * GB - before, ram_free=a.ram_cap_gb * GB, margin=a.margin)[0]
        except (DoesntFit, ValueError) as e:
            raise CaseFailed("not started: %s" % e, limit=e.limit if isinstance(e, DoesntFit) else None) from e

    def peaks(self, phase):
        """The most memory in use since the last call. The phases after the undisturbed one fill
        gigabytes with their own records, so each has its own peaks."""
        ram, _ = self.guard.window_peak()
        self.result["peaks"][phase] = {"ram_bytes": ram, "gpu_bytes": max(self.sampler.gpu_memory(self.since), default=None)}
        self.guard.window_start()
        self.since = time.time()

    def begin(self, names, k):
        for n in names:
            open(os.path.join(self.ctx.run_dir(n), "phase-%d" % k), "w").close()

    def collect(self, phases, plain):
        """Each run's own results, and the traces read (after everything stopped: it takes the CPU)."""
        import progress
        from scheduler import speed

        from gthrl.speed import analysis

        out, traces = [], []
        for name, cell, seed in self.runs:
            rd, r = self.ctx.run_dir(name), {"name": name, "cell": cell, "seed": seed}
            for k, phase in enumerate(phases):
                f = os.path.join(rd, "phase-%d.json" % k)
                if phase != "end" and os.path.exists(f):
                    r[phase] = progress.read_json(f)
            if os.path.exists(os.path.join(rd, "phase1-took.json")):
                r["phase1"] = progress.read_json(os.path.join(rd, "phase1-took.json"))
            if plain and os.path.exists(os.path.join(rd, "curve.jsonl")):
                r["sps"] = speed(progress.read_jsonl(os.path.join(rd, "curve.jsonl")), plain["start"], plain["end"])
                r["iterations"] = progress.read_jsonl(os.path.join(rd, "iterations.jsonl"))
            if "trace" in r:
                with open(os.path.join(rd, "trace.json"), encoding="utf-8") as f:
                    t = analysis.Trace(json.load(f))
                traces.append(t)
                r["trace"] = {**r["trace"], **analysis.trace_report(t)}
                steps = r["trace"]["iterations"] * self.ctx.scale.batch
                r["trace"]["gpu_ms_per_1000_steps"] = analysis.length(analysis.intersect(t.device, [t.window])) / 1e3 / steps * 1e3 if t.device else None
                r["trace"]["steps"] = steps
            out.append(r)
        self.together = analysis.together(traces) if a_gpu(traces) and len(traces) == len(self.runs) else None
        return out


def alive(pid):
    import psutil

    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def copied(source, to):
    """Copies a network a trainer saves, or says it couldn't yet: Windows refuses a file in the moment it is
    being replaced (`gthrun.resume.save_ckpt`)."""
    try:
        shutil.copyfile(source, to)
    except PermissionError:
        return False
    return True


def end_trainers(trainers, guard):
    """Asks them to leave, or kills them once the RAM cap is passed: three starting at once took 8 GB more
    while they were being asked, and at its hard ceiling the guard ends the whole command."""
    return trainers.kill() if guard.tripped is not None else trainers.stop(60.0)


def fits(undisturbed, stopped, limit, card_cap, has_card):
    """(whether the runs fit on the machine, why not), from their start to the undisturbed phase's end.
    What stops a later phase is the measuring's own doing. None when it can't be told: that phase wasn't
    asked for, something else than a ``limit`` stopped it, or the card's memory was never read."""
    if undisturbed is None:
        return (False if limit else None), stopped or "the undisturbed phase wasn't measured"
    gpu = undisturbed["gpu_bytes"]
    if gpu is None and has_card:
        return None, "nvidia-smi never said how much GPU memory is in use"
    if gpu is not None and gpu > card_cap:
        return False, "GPU memory: %.2f GB in use, over the cap of %g" % (gpu / GB, card_cap / GB)
    return True, None


def cpu_costs(r):
    """CPU thread-seconds per 1,000 steps of all the case's runs, by what spends them: {"games",
    "main threads", "trainers' other threads", "evaluator", "all"}, the parent left out; and how many
    steps a second the threads it may use could feed if nothing else limited them ("feeds"). An upper
    bound: two threads of one core are slower than two cores. None without a speed or a look at the CPU
    (a phase shorter than the sampler's interval)."""
    sps = [x.get("sps") for x in r["runs"]]
    if not sps or None in sps or "cpu" not in r.get("plain", {}):
        return None
    roles, per = r["plain"]["processes"], 1e3 / sum(sps)
    main = sum(t["cpu_share"] for x in r["runs"] for t in x["plain"]["threads"] if t["thread"] == "MainThread")
    busy = {k: roles.get(k, {}).get("busy_cores", 0.0) for k in ("environment", "trainer", "evaluator")}
    out = {"games": busy["environment"] * per, "main threads": main * per, "trainers' other threads": max(0.0, busy["trainer"] - main) * per, "evaluator": busy["evaluator"] * per}
    out["all"] = sum(out.values())
    return {**out, "feeds": 1e3 * r["usable_cpus"] / out["all"]}


def a_gpu(traces):
    return bool(traces) and all(t.device for t in traces)


def lines(path):
    if not os.path.exists(path):
        return 0
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def child(path):
    """A trainer process: the experiment's own, watched by `probe`."""
    import psutil
    from gthrun import memguard

    me, private = psutil.Process(), {}
    private["python"] = memguard.private_bytes(me)
    import torch

    private["torch imported"] = memguard.private_bytes(me)
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    if spec["ctx"]["device"] == "cuda":
        torch.zeros(1, device="cuda")
        private["CUDA started"] = memguard.private_bytes(me)
    import settings
    import trainer

    from gthrl.speed import probe

    lengthen(settings)
    job = spec["job"]
    rd = os.path.dirname(path)
    with open(os.path.join(rd, TRAINER_PID), "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    kick = settings.CELLS[job["cell"]]["kick"]
    if kick and "demos" in spec["ctx"]:
        probe.measure_phase1(trainer, spec["ctx"]["device"], job["probe"])
    else:
        probe.prepare_start(trainer, spec, kick)
    probe.install(trainer, rd, job["probe"], private)
    return trainer.main(path)


def lengthen(settings):
    """The smoke's schedule is 20 iterations: too short to measure anything in."""
    settings.SCALES["smoke"] = dataclasses.replace(settings.SMOKE, schedule_steps=1_000_000)


# What a run needs.


def cpu_name():
    """Its model: on Linux `platform.processor` only says x86_64, or nothing."""
    import platform

    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            return next(line.split(":", 1)[1].strip() for line in f if line.startswith("model name"))
    except (OSError, StopIteration):
        return platform.processor()


def machine(gpu):
    """What this machine has, and of its CPU what this process may use."""
    import psutil
    from gthrun.memguard import machine_memory

    out = {"cpu": cpu_name(), "usable_cpus": usable_cpus(), "physical_cores": psutil.cpu_count(logical=False), "logical_cores": psutil.cpu_count(), "ram_bytes": machine_memory()[0], "gpu_memory_counts_as_ram": os.name == "nt" and gpu}
    if gpu:
        line = subprocess.run(["nvidia-smi", "-i", card(), "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True).stdout.splitlines()[0]
        name, total, driver = line.rsplit(",", 2)
        out.update(gpu=name.strip(), gpu_bytes=float(total) * 1.048576e6, gpu_driver=driver.strip())
    return out


def needs(has, results):
    """needs.json, for a program that decides what goes where: {"schema", "machine", "cells": {cell:
    one run's needs}, "shared": what a machine needs once, "cases": [what was measured]}. Bytes, steps
    a second, and cores kept busy. Memory is the undisturbed phase's, the runs' start
    included. A cell's numbers come from its cases alone, the mean of them, and are missing without one;
    ``sps_alone_each`` shows how much they differ. GPU memory is the card's, so it includes the run's CUDA
    context (``gpu_outside_bytes``: what isn't PyTorch's) and what PyTorch keeps unused beside
    ``gpu_live_bytes`` (``gpu_reserved_bytes``: both, up to its cap if it had one, so measure alone without).
    Both are the larger of phase 1's and PPO's if the case had ``--demos``; ``phase1_gpu_live_bytes`` None says that
    phase 1 isn't in them. RAM is what `memguard` counts: on Windows the commit charge, which includes the GPU
    memory PyTorch holds (``machine["gpu_memory_counts_as_ram"]``); ``ram_outside_gpu_bytes`` is the rest. ``cpu_ms_per_1000_steps`` and ``gpu_ms_per_1000_steps`` are
    work, which another machine does faster or slower."""
    def plain_gpu(r):
        return (r["runs"][0].get("plain") or {}).get("gpu") or {}

    alone, shared, cases = {}, {}, []
    for r in results.values():
        plain = r.get("plain") or {}
        sps = [x.get("sps") for x in r["runs"]]
        whole = bool(sps) and None not in sps
        peaks = r["peaks"].get("undisturbed") or r["peaks"].get("until it stopped") or {}
        before, peak = r["gpu_memory_before_bytes"], peaks.get("gpu_bytes")
        cases.append({
            "cells": r["cells"], "update_share": r["update_share"], "take_turns": r["take_turns"], "conv_tf32": r["conv_tf32"], "encoder_kernels": r["encoder_kernels"], "fits": r["fits"], "why_not": r.get("why_not"), "sps": sps, "sps_total": sum(sps) if whole else None, "gpu_bytes_with_everything": peak,
            "gpu_busy_share": plain.get("gpu", {}).get("busy_share"), "ram_bytes": peaks.get("ram_bytes"), "busy_cores": plain.get("cpu", {}).get("busy_cores_mean"),
        })
        if len(r["cells"]) != 1 or not plain or not whole or r["update_share"] != 1:
            continue
        roles = plain["processes"]
        own = [roles[k] for k in ("trainer", "environment") if k in roles]
        torchs = plain_gpu(r)
        phase1 = r["runs"][0].get("phase1")
        if torchs and "gpu_live_bytes" in (phase1 or {}):
            torchs = {"allocated_peak": max(torchs["allocated_peak"], phase1["gpu_live_bytes"]), "reserved_peak": max(torchs["reserved_peak"], phase1["gpu_reserved_bytes"])}
        ram, gpu = sum(x["private_bytes"] for x in own), peak - before if peak is not None and before is not None else None
        cores, trace = sum(x["busy_cores"] for x in own), r["runs"][0].get("trace", {})
        alone.setdefault(r["cells"][0], []).append({
            "gpu_bytes": gpu, "gpu_live_bytes": torchs.get("allocated_peak"), "gpu_reserved_bytes": torchs.get("reserved_peak"), "gpu_outside_bytes": gpu - torchs["reserved_peak"] if gpu is not None and torchs else None,
            "ram_bytes": ram, "ram_outside_gpu_bytes": ram - (torchs.get("reserved_peak", 0) if has["gpu_memory_counts_as_ram"] else 0), "busy_cores": cores, "sps_alone": sps[0],
            "phase1_gpu_live_bytes": (phase1 or {}).get("gpu_live_bytes"), "phase1_gpu_reserved_bytes": (phase1 or {}).get("gpu_reserved_bytes"),
            "cpu_ms_per_1000_steps": 1e6 * cores / sps[0], "gpu_ms_per_1000_steps": trace.get("gpu_ms_per_1000_steps"), "processes": sum(x["processes"] for x in own),
        })
        rest = [roles[k] for k in ("parent", "evaluator") if k in roles]
        shared = {"ram_bytes": sum(x["private_bytes"] for x in rest), "busy_cores": sum(x["busy_cores"] for x in rest)}
    cells = {}
    for cell, measured in alone.items():
        known = {k: [m[k] for m in measured if m[k] is not None] for k in measured[0]}
        cells[cell] = {**{k: sum(v) / len(v) if v else None for k, v in known.items()}, "sps_alone_each": known["sps_alone"]}
    return {"schema": 1, "machine": has, "cells": cells, "shared": shared, "cases": cases}


# The tables.


def gb(x):
    return "-" if x is None else "%.2f" % (x / GB)


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(x) for x in r) + " |" for r in rows), ""]


def share(x):
    return "-" if x is None else "%.0f%%" % (100 * x)


def markdown(results):
    """report.md: every case in one table, then each case's time and memory."""
    out, rows = ["# Training speed", ""], []
    for name, r in results.items():
        p = r.get("plain") or {}
        peaks = r["peaks"].get("undisturbed") or r["peaks"].get("until it stopped") or {}
        sps = [x.get("sps") for x in r["runs"]]
        rows.append([name, " + ".join("-" if s is None else "%.0f" % s for s in sps), "%.0f" % sum(sps) if None not in sps and sps else "-", share(p.get("gpu", {}).get("busy_share")),
                     gb(r["gpu_memory_before_bytes"]), gb(peaks.get("gpu_bytes")), gb(peaks.get("ram_bytes")), "%.1f of %d" % (p["cpu"]["busy_cores_mean"], p["cpu"]["logical_cores"]) if "cpu" in p else "-", {True: "yes", False: "no: %s" % r["why_not"], None: "unknown: %s" % r["why_not"]}[r["fits"]]])
    out += table(["Case", "Steps/s", "In all", "GPU busy", "GPU GB before", "GPU GB peak", "RAM GB peak", "Busy CPU threads", "Fits"], rows)
    for name, r in results.items():
        out += ["## " + name, ""]
        if len(r["peaks"]) > 1:
            out += ["Peak memory by phase (GPU, RAM; after the first it includes the measuring's own records): " + "; ".join("%s %s, %s GB" % (k, gb(v["gpu_bytes"]), gb(v["ram_bytes"])) for k, v in r["peaks"].items()) + ".", ""]
        if r.get("gpu_caps_bytes"):
            held = [((x.get("plain") or {}).get("gpu") or {}).get("reserved_peak") for x in r["runs"]]
            out += ["Each trainer's cap on its PyTorch's GPU memory: " + ", ".join("%s GB" % gb(x) if x else "none" for x in r["gpu_caps_bytes"]) + "; the most it held: " + ", ".join("%s GB" % gb(x) for x in held) + ".", ""]
        if r.get("stopped"):
            out += ["Stopped: " + r["stopped"], ""]
        if r.get("plain"):
            s = r["plain"]["end"] - r["plain"]["start"]
            out += ["%d evaluation games ended in the %.0f s measured." % (len(r["evaluator_games"]) if "evaluator_games" in r else 0, s), ""]
            out += table(["Processes", "Count", "Busy cores", "Private GB", "Resident GB"], [[k, v["processes"], "%.2f" % v["busy_cores"], gb(v["private_bytes"]), gb(v["resident_bytes"])] for k, v in r["plain"]["processes"].items()])
        if r.get("cpu_costs"):
            c = r["cpu_costs"]
            out += ["CPU thread-seconds per 1,000 steps: " + ", ".join("%s %.2f" % (k, v) for k, v in c.items() if k != "feeds") + ". At that cost the threads it may use feed at most %.0f steps/s." % c["feeds"], ""]
        if r["update_share"] != 1:
            out += ["Each update trained on %s of its minibatches, to stand in for a faster GPU: speed only." % share(r["update_share"]), ""]
        if r["conv_tf32"] == "on":
            out += ["PPO's convolutions, and phase 1's, could use TF32.", ""]
        if r["encoder_kernels"] == "fused":
            out += ["The encoder's update ran with the fused kernels.", ""]
        if r.get("together"):
            t = r["together"]
            out += ["GPU busy while all were traced (%.1f s): %s each, %s with any." % (t["window_s"], " + ".join(share(x) for x in t["each_share"]), share(t["any_share"])), ""]
        for x in r["runs"]:
            out += ["### %s: %s" % (name, x["name"]), ""]
            if "gpu_live_bytes" in x.get("phase1", {}):
                out += ["Phase 1: %s GB of GPU memory live at the peak, %s GB held." % (gb(x["phase1"]["gpu_live_bytes"]), gb(x["phase1"]["gpu_reserved_bytes"])), ""]
            if "plain" in x:
                its = x.get("iterations") or []
                if its:
                    n = len(its)
                    out += ["An iteration: rollout %.2f s (of it %.2f s waiting for environments), waiting for its turn %.2f s, update %.2f s." % tuple(sum(i[k] for i in its) / n for k in ("rollout_s", "env_wait_s", "turn_wait_s", "update_s")), ""]
                out += ["Threads by CPU use: " + ", ".join("%s %s" % (t["thread"], share(t["cpu_share"])) for t in x["plain"]["threads"][:8]) + " (%d in all)." % x["plain"]["n_threads"],
                        "Private memory: " + ", ".join("%s GB (%s)" % (gb(v), k) for k, v in [*x["plain"]["private_milestones"].items(), ("training", x["plain"]["private_bytes"])]) + ".", ""]
                keys = [("One step", "step_ms"), ("Sent to started", "wake_ms"), ("Finished, waits for the slowest", "for_slowest_ms"), ("Group done, waits for the main thread", "for_main_ms"), ("Main thread waits for the slowest", "main_waits_ms"), ("Hand-over", "hand_over_ms"), ("Reset", "reset_ms")]
                for i, g in enumerate(x["plain"]["groups"]):
                    out += ["Group %d, %d environments, %d steps, %d resets; %.2f ms of CPU time a step; the slowest takes %.2f times the mean. In ms:" % (i, g["envs"], g["steps"], g["resets"], g["cpu_ms_per_step"] or 0.0, g["slowest_over_mean"]), ""]
                    out += table(["", "Mean", "Median", "95%", "Max"], [[label] + ["%.2f" % g[k][q] for q in ("mean", "p50", "p95", "max")] for label, k in keys if g[k]])
            if "trace" in x:
                t = x["trace"]
                parts = "; ".join("%s %.2f s, GPU busy %s" % (k, v["s"], share(v["gpu_busy_share"])) for k, v in t["parts"].items())
                out += ["Traced %d iterations, %.2f s (tracing slows them): GPU busy %s; %s. GPU time per 1,000 steps: %s ms." % (t["iterations"], t["window_s"], share(t["gpu_busy_share"]), parts, "-" if t["gpu_ms_per_1000_steps"] is None else "%.0f" % t["gpu_ms_per_1000_steps"]), ""]
                out += table(["Main thread in", "Calls", "Share", "Own", "Launching", "Copying", "Waiting for the GPU"], [[k, v["count"], share(v["main_s"] / t["window_s"])] + [share(v[c] / t["window_s"]) for c in ("own_s", "launching_s", "copying_s", "waiting_s")] for k, v in t["spans"].items() if v["main_s"] >= 0.005 * t["window_s"]])
                if t["copies"]:
                    out += table(["Copy in", "Kind", "Bytes each", "Count", "Copying ms", "In the call ms"], [[c["span"], c["kind"], c["bytes_each"], c["count"], "%.2f" % (1e3 * c["copy_s"]), "%.2f" % (1e3 * c["call_s"])] for c in t["copies"][:15]])
            if "memory" in x:
                m = x["memory"]
                if "peak" in m:
                    out += ["GPU memory at the peak of a minibatch, %s GB, in the %s:" % (gb(m["peak"]["peak_bytes"]), m["peak"]["peak_in"]), ""]
                    out += table(["Owner", "GB"], [[k, "%.3f" % (v / GB)] for k, v in m["peak"]["owners"].items()])
                    out += table(["Tensors", "What", "Count", "GB"], [[d["owner"], d["what"], d["tensors"], "%.3f" % (d["bytes"] / GB)] for d in m["peak"]["detail"] if d["what"]][:20])
                    i = m["iteration"]
                    out += ["The whole iteration: allocated %s GB at the peak, reserved %s GB; on the card %s of %s GB, every process included." % (gb(i["allocated_peak"]), gb(i["reserved_peak"]), gb(i["device_used_by_all"]), gb(i["device_total"])), ""]
                else:
                    out += ["Autograd saves %s GB of a minibatch:" % gb(m["saved_bytes"]), ""]
                    out += table(["Tensors", "GB"], [[k, "%.4f" % (v / GB)] for k, v in list(m["saved"].items())[:12]])
                    out += table(["Held from one minibatch to the next", "GB"], [[k, "%.4f" % (v / GB)] for k, v in m["held"].items()])
    return "\n".join(out)


def main(argv):
    if argv[:1] == ["--child"]:
        return child(argv[1])
    a = parse(argv)
    import settings
    from gthrun.jsonio import save_json

    lengthen(settings)
    out = os.path.abspath(a.out)
    os.makedirs(out)  # a new one: nothing of an earlier measurement is overwritten
    unknown = {c for cells in a.cases for c in cells} - set(settings.CELLS)
    if unknown:
        raise SystemExit("no such cells: %s" % ", ".join(sorted(unknown)))
    has, results = machine(a.device == "cuda"), {}
    for cells in a.cases:
        name = "+".join("%s%s" % (c, "x%d" % cells.count(c) if cells.count(c) > 1 else "") for c in dict.fromkeys(cells))
        if name in results:
            name += "-again%d" % sum(k.split("-again")[0] == name for k in results)
        case = Case(a, cells, os.path.join(out, name))
        r = case.run()
        r["together"], r["cpu_costs"] = case.together, cpu_costs(r)
        save_json(os.path.join(out, name, "report.json"), r)
        results[name] = r
        with open(os.path.join(out, "report.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(markdown(results))
        save_json(os.path.join(out, "needs.json"), needs(has, results))
        print("%s: %s" % (name, "stopped: " + r["stopped"] if r.get("stopped") else "measured" if r["fits"] else "measured, but %s: %s" % ("it doesn't fit" if r["fits"] is False else "whether it fits is unknown", r["why_not"])), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

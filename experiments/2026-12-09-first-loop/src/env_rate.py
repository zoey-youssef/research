"""Diagnostic, not part of the run: raw environment steps per second for the run's game,
with random actions and no policy (supervisor's call on the blocked report, 2026-12-10).

TheaterPC's measure stage rolled out at about 425 agent steps per second summed over 16
environment processes, about one Gunbird process's free-running rate. This probe separates
the environment from the training loop:

- ``inproc``: one environment stepped in this process (the emulator's own rate);
- ``ProcessVecEnv`` at each process count and spin_wait, built exactly as
  `pipeline.make_envs` builds it (`games.factory`, SameStep autoreset, copy=False).

For each case it records steps per second summed over the processes, and over the timed
window each process's CPU% (100 = one logical core), thread count, priority and CPU
affinity, plus every logical core's busy %. Writes ``--out`` (a JSON file outside the clone).
Torch-free: spawned children import this file as ``__mp_main__``.

    python -I -B -u src/env_rate.py --out D:/x/env-rate.json --data-dir D:/research/gth/data \
        --rom-dir D:/research/roms [--procs 1,4,8,16] [--spin-waits 0,0.002] [--seconds 30]
    python -I -B -u src/env_rate.py --out /tmp/x.json --smoke --testcore <libgth_testcore>
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # as main.py: before numpy loads
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]  # as main.py; -I leaves them off

import argparse  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import time  # noqa: E402


def proc_info(p):
    import psutil

    out = {"pid": p.pid, "threads": p.num_threads()}
    try:
        out["affinity"] = len(p.cpu_affinity())
    except (AttributeError, psutil.Error):
        out["affinity"] = None
    try:
        out["priority"] = str(p.nice())
    except psutil.Error:
        out["priority"] = None
    return out


def timed(step, n_envs, seconds, procs):
    """Steps ``step()`` (one step of ``n_envs`` environments) for ``seconds``; returns the
    rate and the CPU use of ``procs`` (psutil.Process list) and of each logical core."""
    import psutil

    for p in procs:
        p.cpu_percent(None)
    psutil.cpu_percent(None, percpu=True)
    t0, k = time.perf_counter(), 0
    while time.perf_counter() - t0 < seconds:
        step()
        k += 1
    dt = time.perf_counter() - t0
    cpu = [round(p.cpu_percent(None), 1) for p in procs]
    cores = psutil.cpu_percent(None, percpu=True)
    return {"seconds": round(dt, 2), "vector_steps": k, "sps": round(k * n_envs / dt, 1),
            "ms_per_vector_step": round(1000 * dt / k, 2), "cpu_percent": cpu,
            "core_busy_percent": cores, "cores_busy_sum": round(sum(cores), 1)}


def run(args):
    import numpy as np
    import psutil

    import games
    from gtharness.vecenv import ProcessVecEnv

    if args.smoke:
        spec = games.EnvSpec.of(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(args.testcore))
    else:
        spec = games.EnvSpec.of(game="gunbird", protocol=games.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir))
    mask = np.array(games.action_mask(games.game_config(spec)), dtype=bool)
    allowed = np.flatnonzero(mask)
    rng = np.random.default_rng(1)
    me = psutil.Process()
    out = {"machine": {"cpu": platform.processor() or platform.machine(), "platform": platform.platform(),
                       "physical_cores": psutil.cpu_count(logical=False), "logical_cores": psutil.cpu_count(logical=True),
                       "main": proc_info(me)},
           "seconds": args.seconds, "allowed_actions": int(allowed.size), "cases": []}

    def save():
        tmp = args.out + ".tmp"
        with open(tmp, "w") as f:
            json.dump(out, f, indent=1)
        os.replace(tmp, args.out)

    env = games.make_env(spec)
    env.reset(seed=1)

    def one():
        _, _, term, trunc, _ = env.step(int(rng.choice(allowed)))
        if term or trunc:
            env.reset()

    for _ in range(args.warmup):
        one()
    case = {"case": "inproc", "procs": 1, "spin_wait": None, **timed(one, 1, args.seconds, [me])}
    env.close()
    out["cases"].append(case)
    print(json.dumps({k: v for k, v in case.items() if k != "core_busy_percent"}), flush=True)
    save()

    for n in args.procs:
        for spin in args.spin_waits:
            envs = ProcessVecEnv([games.factory(spec)] * n, autoreset_mode="SameStep", copy=False, spin_wait=spin)
            try:
                envs.reset(seed=list(range(1, n + 1)))
                kids = me.children()

                def vstep():
                    envs.step(rng.choice(allowed, size=n))

                for _ in range(args.warmup):
                    vstep()
                info = [proc_info(p) for p in kids]
                case = {"case": "vecenv", "procs": n, "spin_wait": spin, "children": info,
                        **timed(vstep, n, args.seconds, [me] + kids)}
                case["main_cpu_percent"] = case["cpu_percent"][0]
                case["child_cpu_percent"] = case.pop("cpu_percent")[1:]
            finally:
                envs.close()
            out["cases"].append(case)
            brief = {k: v for k, v in case.items() if k not in ("core_busy_percent", "children")}
            print(json.dumps(brief), flush=True)
            save()
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", required=True, help="the JSON file to write (outside the clone)")
    p.add_argument("--data-dir")
    p.add_argument("--rom-dir")
    p.add_argument("--smoke", action="store_true", help="the test core instead of Gunbird")
    p.add_argument("--testcore")
    p.add_argument("--procs", default="1,4,8,16")
    p.add_argument("--spin-waits", default="0,0.002")
    p.add_argument("--seconds", type=float, default=30.0)
    p.add_argument("--warmup", type=int, default=50, help="vector steps before timing")
    args = p.parse_args(argv)
    args.procs = [int(x) for x in args.procs.split(",")]
    args.spin_waits = [float(x) for x in args.spin_waits.split(",")]
    if args.smoke and not args.testcore:
        p.error("--smoke needs --testcore")
    if not args.smoke and not (args.data_dir and args.rom_dir):
        p.error("--data-dir and --rom-dir are needed for Gunbird")
    clone = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    try:
        inside = os.path.commonpath([clone, os.path.abspath(args.out)]) == clone
    except ValueError:  # different drives
        inside = False
    if inside:
        p.error("--out must be outside the clone")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())

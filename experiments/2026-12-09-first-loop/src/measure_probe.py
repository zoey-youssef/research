"""A diagnostic, not part of the run: first-loop's measure stage alone, recording each
process's private memory (the memory guard's measure). It runs the run's own pipeline with the
budget share set to 1 minute, so it measures each arm's steps/s, writes measure.json and stops
at the budget block (exit 6) before the pilot or any training run. The full run measures again,
so don't use this probe's projection for the budget (its sampler shares the process).

With ``--gate-burst`` it then rebuilds the pilot gate's process shape (`gate_burst`), the run's
memory peak: the measure stage never has the pool's torch workers beside the 16 environment
processes and a trainer (review 4, M1). Exit 0 only if both stay under the cap.

Each process is sampled every 2 s with `gthrun.memguard.private_bytes` (the commit charge on
Windows: the counter the guard sums, which counts no shared page twice), and its own peak is
read at the end with `memguard.peak_private_bytes`. The tree's total is `memguard.tree_memory`,
as the guard computes it. ``<out>/commit-per-process.json`` is rewritten at each sample, so a
guard trip (exit 3) still leaves the numbers.

    <run.sh's venv python> -I -B -u -X utf8 src/measure_probe.py --out <dir outside the clone> \\
        --device cuda --data-dir <harness data> --rom-dir <ROMs> --ram-cap-gb 26 [--eval-pool N] [--gate-burst]
    ... --smoke --testcore <libgth_testcore> --device cpu --ram-cap-gb 4   (the test core, to try it)

Run it from a clean clone at the commit under test; ``--out`` holds the state and must be
outside the clone, which then stays clean."""

import argparse
import json
import os
import sys
import threading
import time
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script's directory off
import main  # noqa: E402  first: its bootstrap sets the environment and the rest of sys.path

ROLE_SPAWN = ("--multiprocessing-fork", "spawn_main")


def sample(out_path, stop, phase, every_s=2.0):
    """Every ``every_s`` s until ``stop``: each process's private memory, and the tree's peak in
    each phase (``phase["name"]``: "measure", then "gate-burst"); each process is tagged with
    the phase it first appeared in."""
    import psutil
    from gthrun import memguard

    me = psutil.Process()
    procs, tree_peak = {}, {}

    def write():
        with open(out_path + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"measure": memguard.PRIVATE_MEASURE, "tree_peak_gb": tree_peak, "processes": procs}, f, indent=1)
        os.replace(out_path + ".tmp", out_path)

    def one_pass():
        now = phase["name"]
        tree_peak[now] = round(max(tree_peak.get(now, 0.0), memguard.tree_memory(me)[0] / 1e9), 3)
        for p in [me] + me.children(recursive=True):
            try:
                gb = memguard.private_bytes(p) / 1e9
                own_peak = memguard.peak_private_bytes(p) / 1e9
                cmd = " ".join(p.cmdline())
            except psutil.Error:
                continue
            role = "main" if p.pid == me.pid else ("spawn" if any(k in cmd for k in ROLE_SPAWN) else "other")
            e = procs.setdefault(str(p.pid), {"role": role, "phase": now, "cmd": cmd[-200:], "sampled_peak_gb": 0.0, "own_peak_gb": 0.0})
            e["sampled_peak_gb"] = round(max(e["sampled_peak_gb"], gb), 3)
            e["own_peak_gb"] = round(max(e["own_peak_gb"], own_peak), 3)
        write()

    while not stop.wait(every_s):
        one_pass()
    one_pass()


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", required=True, help="a directory outside the clone: state, progress and commit-per-process.json")
    p.add_argument("--device", required=True, choices=("cpu", "cuda", "mps"))
    p.add_argument("--ram-cap-gb", type=float, required=True)
    p.add_argument("--eval-pool", type=int)
    p.add_argument("--data-dir")
    p.add_argument("--rom-dir")
    p.add_argument("--smoke", action="store_true", help="the test core at the smoke's scale")
    p.add_argument("--testcore")
    p.add_argument("--gate-burst", action="store_true", help="after the measure stage, the pilot gate's process shape: 16 envs and a trainer that has run, the background evaluator busy, and a gate evaluation of one game per pool worker")
    a = p.parse_args(argv)
    if a.smoke != bool(a.testcore) or (not a.smoke and not (a.data_dir and a.rom_dir)):
        p.error("give --smoke with --testcore, or --data-dir and --rom-dir")
    return a


def run(argv):
    a = parse(argv)
    exp = os.path.dirname(main._SRC)
    out = os.path.abspath(a.out)
    clone = os.path.dirname(os.path.dirname(exp))
    try:
        inside = os.path.commonpath([out, clone]) == clone
    except ValueError:  # different Windows drives: outside
        inside = False
    if inside:
        raise SystemExit("--out %s is inside the clone" % out)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "commit-per-process.json")
    stop = threading.Event()
    phase = {"name": "measure"}
    sampler = threading.Thread(target=sample, args=(path, stop, phase), daemon=True)
    sampler.start()
    t0 = time.time()
    r = types.SimpleNamespace(id=os.path.basename(exp), smoke=a.smoke, exp_dir=exp)
    d = main.make_ctx(r, a, state=os.path.join(out, "state"), progress_dir=os.path.join(out, "progress"))
    d["share_min"] = d["cap_min"] = 1
    main.entry.seed_all(main.SEEDS[0])
    burst = None
    try:
        _, outcome, code, mem, gpu = main.run_stages(d, lambda: time.time() - t0)
        if a.gate_burst and (outcome, code) == ("blocked", 6):
            phase["name"] = "gate-burst"
            burst = gate_burst(d, lambda: time.time() - t0)
    finally:
        stop.set()
        sampler.join()
    with open(path, encoding="utf-8") as f:
        got = json.load(f)
    print("measure_probe: outcome %s (exit %d) in %.0f s; guard peak %.2f GB; sampled tree peaks %s GB over %d processes; peak GPU %s; %s" % (
        outcome, code, time.time() - t0, mem["peak_private_bytes"] / 1e9, got["tree_peak_gb"], len(got["processes"]), gpu, path))
    if (outcome, code) != ("blocked", 6):
        return code or 1
    if a.gate_burst:
        print("measure_probe: gate burst %s" % json.dumps(burst))
        return 0 if burst["outcome"] == "ok" else 3
    return 0


def gate_burst(d, wall_fn):
    """The pilot gate's process shape at the run's scale (pipeline.run_gate, while training
    waits), from the measure stage's state: ``num_envs`` environment processes and the pilot
    arm's trainer after two iterations (its rollout and optimizer state), the background
    evaluator busy as during training, and `Evaluator.run_now` of a gate job split over the
    pool, one game per worker, so every pool worker spawns and plays. The policy is the
    measure stage's step-0 snapshot (it carries ref_logits for the load check). Under its own
    memory guard at the run's cap; returns {"outcome": "ok" | "guard", ...}."""
    import games
    import pipeline
    from gthrl.ppo import Trainer
    from gthrun import memguard

    log = main.logger(os.path.join(d["state"], "log.txt"))
    ctx = pipeline.Ctx(d, log, wall_fn)
    sc = ctx.scale
    probe_env = games.make_env(ctx.spec)
    ctx.d["obs_hwc"] = list(probe_env.observation_space.shape)
    probe_env.close()
    arm = pipeline.PILOT[0]
    spin = pipeline._json(ctx.path("measure.json"))["spin_wait"]
    snap = ctx.path("measure", "%s@%g" % (arm, spin), "step0.pt")
    if not os.path.exists(snap):
        raise SystemExit("no measure-stage snapshot %s" % snap)
    caps = memguard.caps(ctx.device.type, ram_cap_gb=d["ram_cap_gb"])
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device=ctx.device.type).start()
    ev = pipeline.Evaluator(ctx, low_priority=True)
    envs = pipeline.make_envs(ctx, spin, ctx.scale.env_groups)
    t0 = time.time()
    parts, got = [], []
    try:
        cfg = pipeline.ppo_config(sc, arm)
        policy = pipeline.build_policy(ctx, arm, pipeline.MEASURE_SEED)
        tr = pipeline.make_trainer(ctx, envs, policy, cfg, total_steps=2 * sc.num_envs * cfg.num_steps, seed=pipeline.MEASURE_SEED, log=lambda r: ev.pump())
        busy = dict(pipeline.make_job(ctx, arm, pipeline.MEASURE_SEED, 0, "busy", "measure"), run="measure", snapshot=snap)
        ev.busy = lambda: busy
        ev.pump()
        with guard.stage("burst-train"):
            tr.train(guard=guard)
        gate = dict(pipeline.make_job(ctx, arm, pipeline.MEASURE_SEED, 0, "gate", "measure"), run="measure", snapshot=snap, seeds=sc.full_seeds[: sc.pool])
        parts = pipeline.split(gate, sc.pool)
        log("gate burst: %d gate parts beside %d envs and the busy background evaluator" % (len(parts), sc.num_envs))
        with guard.stage("burst-gate"):
            got = ev.run_now(ev.run_fn, parts)
            guard.check()
        del tr
    except memguard.MemoryCapExceeded as e:
        log("gate burst: %s" % e)
    finally:
        ev.busy = None
        envs.close()
        ev.close()
        guard.stop()
    summary = guard.summary()
    out = {"outcome": "guard" if guard.tripped else "ok", "parts": len(parts), "games": sum(len(p["games"]) for p in got), "seconds": round(time.time() - t0, 1), "guard_peak_gb": round(summary["peak_private_bytes"] / 1e9, 3), "stages": summary.get("stages")}
    log("gate burst: %s" % json.dumps(out))
    return out


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))

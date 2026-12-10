"""Diagnostic, not part of the run: where a training iteration's time goes at the run's scale
(supervisor's call after the env-rate diagnosis, 2026-12-10).

The measure stage rolled out at 35-38 ms per vector step of 16 envs, the raw ProcessVecEnv
(env_rate.py) at 18-22 ms with the same resets. For each arm, with the background evaluator
idle and then busy (the measure stage's busy job: a step-0 snapshot playing games, as
during training), this trains ``--iters`` iterations of ``pipeline.ppo_config`` at 16 envs
(spin_wait 0) with ``--env-groups`` groups (2: the run's overlapped rollout, `overlap`; 1: the
lockstep `gthrl.ppo.Trainer` of the earlier profiles) and records per iteration:

- rollout_s and update_s, from the trainer's log;
- env_s: the time inside ``envs.step`` (the pipe round trip and the slowest env's step), and
  env_reset_s, the part of it in vector steps where some env's episode ended (its reset, the
  boot replay, stalls every env);
- main_s = rollout_s - env_s: the main process's own work per step (policy forward, the
  copies to and from the device, readouts, frame stack).
With groups (overlapped), env_s is the time the rollout was blocked waiting on a group
(`OverlapTrainer.wait_s`), env_reset_s is 0 (resets no longer stall a lockstep step: they show
in env_s), and the "resets free" figures equal the measured ones.

The summary drops the first iteration (warm-up) and gives, per arm and evaluator mode, the
per-vector-step split, the update per agent step, the measured steps/s, and the steps/s
projected with resets costing nothing (each reset vector step charged the median non-reset
one). A final pass runs one arm under cProfile (main process only) and writes the top
functions. Writes ``<out>/trainer-profile.json`` after each case; ``--out`` is outside the
clone. Reads the measure stage's step-0 snapshot from ``--measure-state`` (read only).

    python -I -B -u src/trainer_profile.py --out D:/x --measure-state D:/research/first-loop/measure-aca3501/state \
        --device cuda --data-dir D:/research/gth/data --rom-dir D:/research/roms
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves it off
import main  # noqa: E402  (its bootstrap: paths, OPENBLAS_NUM_THREADS, CUBLAS_WORKSPACE_CONFIG; torch-free)

import argparse  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import statistics  # noqa: E402
import time  # noqa: E402
import types  # noqa: E402

ARMS = ("impala-stack4", "nature-stack4", "impala-lstm")


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--out", required=True, help="a directory outside the clone")
    p.add_argument("--measure-state", required=True, help="the measure stage's state directory (read only)")
    p.add_argument("--device", required=True)
    p.add_argument("--data-dir")
    p.add_argument("--rom-dir")
    p.add_argument("--smoke", action="store_true", help="the test core at smoke scale")
    p.add_argument("--testcore")
    p.add_argument("--ram-cap-gb", type=float, default=26.0)
    p.add_argument("--iters", type=int, default=8, help="iterations per case (the first is warm-up)")
    p.add_argument("--arms", default=",".join(ARMS))
    p.add_argument("--evaluator", default="idle,busy")
    p.add_argument("--profile-arm", default="impala-stack4", help="the arm of the cProfile pass ('' for none)")
    p.add_argument("--env-groups", default="2", help="comma-separated group counts to profile (1: lockstep)")
    a = p.parse_args(argv)
    a.arms = [x for x in a.arms.split(",") if x]
    a.evaluator = [x for x in a.evaluator.split(",") if x]
    a.env_groups = [int(x) for x in a.env_groups.split(",") if x]
    if a.smoke and not a.testcore:
        p.error("--smoke needs --testcore")
    if not a.smoke and not (a.data_dir and a.rom_dir):
        p.error("--data-dir and --rom-dir are needed for Gunbird")
    a.eval_pool = None
    return a


class TimedEnvs:
    """``envs`` with each ``step`` timed: (seconds, whether some episode ended)."""

    def __init__(self, envs):
        self._envs = envs
        self.steps = []

    def step(self, actions):
        t = time.perf_counter()
        out = self._envs.step(actions)
        self.steps.append((time.perf_counter() - t, bool((out[2] | out[3]).any())))
        return out

    def __getattr__(self, name):
        return getattr(self._envs, name)


def case(ctx, a, arm, mode, snap, groups, profile=False):
    import dataclasses

    import pipeline
    from gthrl.ppo import Trainer
    from gtharness.vecenv import ProcessVecEnv
    from gthrun import memguard

    ctx.scale = dataclasses.replace(ctx.scale, env_groups=groups)
    sc = ctx.scale
    caps = memguard.caps(ctx.device.type, ram_cap_gb=a.ram_cap_gb)
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], ctx.log, device=ctx.device.type).start()
    ev = pipeline.Evaluator(ctx, low_priority=True) if mode == "busy" else None
    if groups == 1:  # the lockstep trainer of the b88071f and bd2cf18 profiles
        import games

        envs = TimedEnvs(ProcessVecEnv([games.factory(ctx.spec)] * sc.num_envs, autoreset_mode="SameStep", copy=False, spin_wait=0.0))
    else:
        envs = pipeline.make_envs(ctx, 0.0, groups)
    tr = None
    rows, starts = [], []
    try:
        cfg = pipeline.ppo_config(sc, arm)
        per_iter = sc.num_envs * cfg.num_steps

        def on_iteration(r):
            if groups == 1:
                done = envs.steps[:]
                envs.steps.clear()
            else:  # overlapped: the time blocked on the groups, no lockstep reset stalls
                done = [(tr.wait_s, False)] + [(0.0, False)] * (cfg.num_steps - 1)
                tr.wait_s = 0.0
            env_s = sum(t for t, _ in done)
            rows.append({"iteration": r["iteration"], "rollout_s": r["rollout_s"], "update_s": r["update_s"], "sps": r["sps"],
                         "vsteps": len(done), "env_s": env_s, "env_reset_s": sum(t for t, e in done if e),
                         "reset_vsteps": sum(1 for _, e in done if e),
                         "env_noreset_median_s": statistics.median([t for t, e in done if not e] or [0.0])})
            if ev is not None:
                ev.pump()

        if ev is not None:
            busy = dict(pipeline.make_job(ctx, arm if arm == pipeline.PILOT[0] else pipeline.PILOT[0], pipeline.MEASURE_SEED, 0, "busy", "measure"), run="measure", snapshot=snap)
            ev.busy = lambda: busy
            start = ev._start

            def counted(job):  # how many busy jobs the background evaluator started
                starts.append(time.time())
                return start(job)

            ev._start = counted
            ev.pump()
        policy = pipeline.build_policy(ctx, arm, pipeline.MEASURE_SEED)
        if groups == 1:
            tr = Trainer(envs, policy, cfg, device=ctx.device, game_of_env=[0] * sc.num_envs, teachers=[], total_steps=a.iters * per_iter, seed=pipeline.MEASURE_SEED, log=on_iteration)
        else:
            tr = pipeline.make_trainer(ctx, envs, policy, cfg, total_steps=a.iters * per_iter, seed=pipeline.MEASURE_SEED, log=on_iteration)
        if profile:
            import cProfile
            import io
            import pstats

            prof = cProfile.Profile()
            prof.enable()
            tr.train(guard=guard)
            prof.disable()
            buf = io.StringIO()
            pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(40)
            with open(os.path.join(a.out, "profile-%s-%s-g%d.txt" % (arm, mode, groups)), "w", encoding="utf-8") as f:
                f.write(buf.getvalue())
        else:
            tr.train(guard=guard)
        del tr
    finally:
        if ev is not None:
            ev.busy = None
            ev.close()
        envs.close()
        guard.stop()
    return {"arm": arm, "evaluator": mode, "env_groups": groups, "profiled": profile, "evaluator_jobs_started": len(starts), "per_iteration_steps": per_iter, "rows": rows, "summary": summarize(rows, per_iter, sc.num_envs)}


def summarize(rows, per_iter, n_envs):
    use = rows[1:] or rows
    if not use:
        return None
    med = lambda k: statistics.median([r[k] for r in use])  # noqa: E731
    vsteps = med("vsteps")
    rollout, update, env, env_reset = med("rollout_s"), med("update_s"), med("env_s"), med("env_reset_s")
    # Resets free: each reset vector step costs what a median non-reset one does.
    noreset = [r["rollout_s"] - r["env_reset_s"] + r["reset_vsteps"] * r["env_noreset_median_s"] for r in use]
    rollout_free = statistics.median(noreset)
    ms = lambda s: round(1000 * s / vsteps, 2)  # noqa: E731  per vector step
    return {
        "iterations": len(use),
        "per_vector_step_ms": {"rollout": ms(rollout), "env": ms(env), "env_in_reset_steps": ms(env_reset),
                               "env_noreset_median": round(1000 * med("env_noreset_median_s"), 2), "main": ms(rollout - env)},
        "reset_vsteps_per_iteration": med("reset_vsteps"),
        "update_s_per_iteration": round(update, 3),
        "update_ms_per_agent_step": round(1000 * update / per_iter, 3),
        "sps_measured": round(per_iter / (rollout + update), 1),
        "rollout_ms_per_vector_step_resets_free": ms(rollout_free),
        "sps_resets_free": round(per_iter / (rollout_free + update), 1),
        "sps_resets_free_rollout_only": round(per_iter / rollout_free, 1),
    }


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
    import games
    import pipeline

    r = types.SimpleNamespace(id=os.path.basename(exp), smoke=a.smoke, exp_dir=exp)
    d = main.make_ctx(r, a, state=os.path.join(out, "state"), progress_dir=os.path.join(out, "progress"))
    log = main.logger(os.path.join(out, "log.txt"))
    ctx = pipeline.Ctx(d, log, lambda: 0.0)
    probe_env = games.make_env(ctx.spec)
    ctx.d["obs_hwc"] = list(probe_env.observation_space.shape)
    probe_env.close()
    src = os.path.abspath(a.measure_state)
    shutil.copyfile(os.path.join(src, "probe.npy"), ctx.path("probe.npy"))  # the busy job's load check reads it
    snap = os.path.join(src, "measure", "%s@%g" % (pipeline.PILOT[0], 0.0), "step0.pt")
    if not os.path.exists(snap):
        raise SystemExit("no measure-stage snapshot %s" % snap)
    main.entry.seed_all(main.SEEDS[0])
    res = {"device": a.device, "num_envs": ctx.scale.num_envs, "spin_wait": 0.0, "iters": a.iters, "cases": []}
    path = os.path.join(out, "trainer-profile.json")

    def save():
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
        os.replace(path + ".tmp", path)

    plan = [(arm, mode, g, False) for g in a.env_groups for mode in a.evaluator for arm in a.arms]
    if a.profile_arm:
        plan.append((a.profile_arm, a.evaluator[0], a.env_groups[0], True))
    for arm, mode, groups, prof in plan:
        t0 = time.time()
        c = case(ctx, a, arm, mode, snap, groups, profile=prof)
        c["seconds"] = round(time.time() - t0, 1)
        res["cases"].append(c)
        print("trainer_profile: %s evaluator %s groups %d%s (%d busy jobs started): %s" % (arm, mode, groups, " (cProfile)" if prof else "", c["evaluator_jobs_started"], json.dumps(c["summary"])), flush=True)
        save()
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))

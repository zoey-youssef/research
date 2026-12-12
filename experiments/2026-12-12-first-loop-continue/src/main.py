"""The entry point behind run.sh for plan.md: first-loop's pilot (`impala-stack4` seed 1 on
Gunbird) trained on from its 10M checkpoint to 25M steps, unchanged, and judged by plan.md's rule
on its final one-credit evaluation.

The frame comes from lib/gthrun (`gthrun.entry`). This module imports nothing heavy at module
level: `ProcessVecEnv` and the evaluator's processes are spawned and import it as
``__mp_main__`` (lib/gthrl's README, "Spawned processes"), so torch is imported only inside
functions. The stages are in `pipeline`, the rule in `criteria`, the results in `report`.

    run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --pilot-dir <first-loop's files> --ram-cap-gb 26 --exploratory [--resume]
    run.sh --smoke --device cpu --testcore <libgth_testcore> --ram-cap-gb 4
"""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # as run.sh sets it: numpy's commit per process (run.sh)
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

from gthrun import entry  # noqa: E402

SCAFFOLD = False
RUNS = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "runs", os.path.basename(os.path.dirname(_SRC))))
"""The full run's folder, `entry.Run`'s ``runs``, known before that is made (`refuse_restart`)."""
SEED = 1
BUDGET_MIN = 580
WALL_CAP_MIN = 2 * BUDGET_MIN
"""plan.md, "When it stops early": training stops when the run has taken twice its budget."""


def harness_commit():
    """The harness checkout lib/gthrl's check.sh built (results.json `commits`): its HEAD and
    whether it was dirty, read from the checkout itself (``GTHRL_HARNESS_DIR`` when set, else
    runs/gthrl/harness, which check.sh holds at its HARNESS_COMMIT)."""
    repo = os.path.normpath(os.path.join(_SRC, "..", "..", ".."))
    h = os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(repo, "runs", "gthrl", "harness")
    sha = git_head(h)
    dirty = bool(subprocess.run(["git", "-C", h, "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip())
    return {"repo": "game-transformer-harness", "sha": sha, "dirty": dirty}


def git_head(path):
    return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def full_ctx(run, args):
    import games
    import pipeline

    return {
        "id": run.id, "commit": git_head(run.exp_dir), "scale": "full",
        "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir)),
        "state": os.path.join(run.work, "state"), "progress": os.path.join(run.work, "progress"), "device": args.device,
        "ram_cap_gb": args.ram_cap_gb, "share_min": BUDGET_MIN, "wall_cap_min": WALL_CAP_MIN, "eval_pool": args.eval_pool,
        "pilot_dir": os.path.abspath(args.pilot_dir), "pilot_sha256": pipeline.PILOT_SHA256, "hooks": {},
    }


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    return log


def run_stages(d, wall_fn, beat_fn):
    """The pipeline in this process, under the memory guard. Returns (ctx, outcome, code,
    guard summary, peak GPU bytes)."""
    import pipeline
    from gthrun import memguard

    log = logger(os.path.join(d["state"], "log.txt"))
    ctx = pipeline.Ctx(d, log, wall_fn, beat_fn)
    caps = memguard.caps(ctx.device.type, ram_cap_gb=d["ram_cap_gb"])
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device=ctx.device.type).start()
    try:
        outcome, code = pipeline.run_pipeline(ctx, guard)
    finally:
        guard.stop()
    gpu = None
    if ctx.device.type == "cuda":
        import torch

        gpu = int(torch.cuda.max_memory_allocated())
    log("outcome %s (exit %d)" % (outcome, code))
    return ctx, outcome, code, guard.summary(), gpu


def stage_process(path):
    """`--stage-ctx`: the smoke's child invocation of the pipeline (killed, tripped, resumed)."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    _, outcome, code, _, _ = run_stages(d, lambda: time.time() - t0, lambda: None)
    print("stage-ctx outcome: %s" % outcome, flush=True)
    return code


def smoke_child(d, name, expect, work):
    """Runs the pipeline as a child process with ``d``; asserts its exit code is ``expect``."""
    p = os.path.join(work, "ctx-%s.json" % name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f)
    t0 = time.time()
    rc = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--stage-ctx", p]).returncode
    print("smoke: child %s exited %d in %.1f s" % (name, rc, time.time() - t0), flush=True)
    ok = rc == expect if expect != "killed" else rc not in (0, 3)
    if not ok:
        raise SystemExit("smoke: child %s exited %d, expected %s" % (name, rc, expect))


def smoke_asserts(ctx):
    """What the smoke's continued run must have produced."""
    import pipeline
    import progress

    sc, name = ctx.scale, pipeline.run_name(*pipeline.RUN)
    missing = pipeline.missing_results(ctx)
    if missing:
        raise SystemExit("smoke: no valid results for %s" % missing)
    for b, kinds in pipeline.boundaries(sc).items():
        for kind in kinds:
            r = pipeline.valid_result(ctx, name, b, kind)
            if not r.get("skipped") and not r["load_gap"] <= 1e-4:
                raise SystemExit("smoke: %s at %d: load gap %g" % (kind, b, r["load_gap"]))
    index = pipeline._json(os.path.join(ctx.progress, "clips", "index.json"))
    if sorted(e["step"] for e in index) != sorted(pipeline.boundaries(sc)):
        raise SystemExit("smoke: clips/index.json has steps %s" % [e["step"] for e in index])
    for e in index:
        if not (e["mp4_bytes"] > 0 and os.path.exists(os.path.join(ctx.progress, "clips", e["mp4"]))):
            raise SystemExit("smoke: clip %s missing or empty" % e["mp4"])
    status = pipeline._json(os.path.join(ctx.progress, "status.json"))
    batch = sc.num_envs * sc.num_steps
    end = sc.total_steps // batch * batch
    if status["stage"] != "done" or status["percent"] != round(100 * end / sc.total_steps, 2) or [r["state"] for r in status["runs"]] != ["done"]:
        raise SystemExit("smoke: status.json says %r" % status)
    # The logs run from 0 to the end without a gap or a repeat, through every stop and resume.
    rows = progress.read_jsonl(os.path.join(ctx.run_dir(*pipeline.RUN), "curve.jsonl"))
    if [r["global_step"] for r in rows] != list(range(batch, sc.total_steps + 1, batch)) or [r["iteration"] for r in rows] != list(range(1, len(rows) + 1)):
        raise SystemExit("smoke: curve.jsonl's steps are %s" % [r["global_step"] for r in rows])
    # The page's curve reaches the last iteration, short of the nominal total, and shows the final evaluation there.
    csv = [r.split(",") for r in open(os.path.join(ctx.progress, "curves", "%s.csv" % name), encoding="utf-8").read().splitlines()]
    tail = dict(zip(csv[0], csv[-1]))
    final = pipeline.valid_result(ctx, name, sc.total_steps, "final")["summary"]
    if csv[0] != list(progress.CURVE_COLUMNS) or end == sc.total_steps or tail["step"] != str(end) or tail["eval_frames_mean"] != str(final["frames_mean"]):
        raise SystemExit("smoke: the curve CSV ends with %r, not step %d and the final evaluation" % (tail, end))
    log = open(ctx.path("log.txt"), encoding="utf-8").read()
    for needle in ("outcome start-check-failed (exit 10)", "difference(s) from first-loop", "start: copied first-loop's 7 files", "all as in first-loop", "outcome wall-clock (exit 9)", "smoke hook: killing", "smoke hook: tripping", "outcome guard (exit 3)", "smoke hook: a weight set to NaN", "outcome non-finite (exit 5)", "outcome load-check-failed (exit 7)", "recorded as failed, a resume retries it", "outcome evaluations-failed (exit 8)", "resumed at iteration 2, step 64", "resumed at iteration 3, step 96", "resumed at iteration 4, step 128"):
        if needle not in log:
            raise SystemExit("smoke: the log lacks %r" % needle)
    return "%d clips; a failed start check, the wall-clock stop, a kill, a guard trip, a NaN weight, a failed load check and failed evaluations, each resumed" % len(index)


def refuse_restart(runs, resume):
    """Stops a full run started without ``--resume`` where one already started. `main` calls it
    before `entry.Run`, which begins a fresh run by deleting the invocations ledger, and with it
    the hours that the twice-the-budget stop and ``wall_clock_s`` count."""
    found = [f for f in ("invocations.jsonl", "state") if os.path.exists(os.path.join(runs, f))]
    if found and not resume:
        raise SystemExit("%s already has a run's %s: pass --resume, or start in a fresh clone (nothing was changed)" % (runs, " and ".join(found)))


def measure(run, args):
    """The full run, or with --smoke the small one. Returns `Run.write`'s keyword arguments."""
    import report

    if run.smoke:
        return smoke(run, args)
    d = full_ctx(run, args)
    ctx, _, code, mem, gpu = run_stages(d, run.invocations.total_s, run.invocations.beat)
    if code:
        run.invocations.end()
        sys.exit(code)
    metrics, sections, extra = report.assemble(ctx)
    return finish(ctx, metrics, mem, gpu, sections, extra, [])


def finish(ctx, metrics, mem, gpu, sections, extra, notes):
    import report

    from gthrun import results as RES

    metrics["peak_private_gb"] = RES.metric(mem["peak_private_bytes"] / 1e9, "GB", 1)
    if gpu is not None:
        metrics["last_stage_peak_gpu_gb"] = RES.metric(gpu / 1e9, "GB", 1)
    return dict(metrics=metrics, sections=sections, extra=extra, notes=notes, memory=mem, deviations=report.deviations(ctx))


def smoke(run, args):
    """Makes a small pilot on the test core, then continues it through every stage and stop of
    the full run, in child processes as the launcher would restart it: a start check that fails
    (a pilot record that isn't what the replay gives), the wall-clock stop, a kill, a
    memory-guard trip, a NaN weight, a failed load check and evaluations that fail twice; the last
    resume, with training already over, makes the missing evaluations in this process."""
    import pipeline
    import report
    import testpilot
    from gthrun import memguard

    work = run.work
    for sub in ("state", "progress", "pilot-state", "pilot-progress", "pilot", "pilot-bad"):
        p = os.path.join(work, sub)
        if os.path.isdir(p):
            shutil.rmtree(p)
    common = dict(core=args.testcore, device=args.device, ram_cap_gb=args.ram_cap_gb, share_min=BUDGET_MIN, wall_cap_min=WALL_CAP_MIN, id=run.id, commit=git_head(run.exp_dir))
    pd = testpilot.ctx_dict(state=os.path.join(work, "pilot-state"), progress_dir=os.path.join(work, "pilot-progress"), **common)
    log = logger(os.path.join(pd["state"], "log.txt"))
    pctx = pipeline.Ctx(pd, log, run.invocations.total_s, run.invocations.beat)
    guard = memguard.MemoryGuard(memguard.caps(pctx.device.type, ram_cap_gb=args.ram_cap_gb)["ram_cap_bytes"], log, device=pctx.device.type).start()
    ev = pipeline.Evaluator(pctx, low_priority=True)
    try:
        envs = pipeline.make_envs(pctx)
        try:
            testpilot.train(pctx, envs, guard)
        finally:
            envs.close()
        testpilot.play(pctx, ev)
    finally:
        ev.close()
        guard.stop()
    pilot, bad = os.path.join(work, "pilot"), os.path.join(work, "pilot-bad")
    want = testpilot.publish(pctx, pilot)
    # The failing start check: one game's score in the record changed, its hash brought along.
    shutil.copytree(pilot, bad)
    gate = pipeline._json(os.path.join(bad, "gate.json"))
    gate["games"][0]["score"] += 1
    with open(os.path.join(bad, "gate.json"), "w", encoding="utf-8") as f:
        json.dump(gate, f)
    import progress

    state, prog = os.path.join(work, "state"), os.path.join(work, "progress")
    d = testpilot.ctx_dict(state=state, progress_dir=prog, pilot_dir=pilot, pilot_sha256=want, **common)
    smoke_child(dict(d, pilot_dir=bad, pilot_sha256=dict(want, **{"gate.json": progress.sha256(os.path.join(bad, "gate.json"))})), "bad-start", pipeline.START_EXIT, work)
    if len(progress.read_jsonl(os.path.join(state, "runs", "impala-stack4-seed1", "curve.jsonl"))) != 2:
        raise SystemExit("smoke: the run trained after a failed start check")
    shutil.rmtree(os.path.join(state, "runs"))  # as a fresh start: the bad record was installed
    smoke_child(dict(d, wall_cap_min=0), "wall-clock", pipeline.WALL_EXIT, work)
    smoke_child(dict(d, hooks={"kill_at": 4}), "kill", "killed", work)
    smoke_child(dict(d, hooks={"trip_at": 4}), "trip", memguard.GUARD_EXIT, work)
    smoke_child(dict(d, hooks={"nan_at": 5}), "nan", memguard.NONFINITE_EXIT, work)
    smoke_child(dict(d, hooks={"eval_error": "load-check"}), "load-check", pipeline.LOAD_CHECK_EXIT, work)
    smoke_child(dict(d, hooks={"eval_error": "error"}), "evals-fail", pipeline.EVAL_EXIT, work)
    ctx, outcome, code, mem, gpu = run_stages(d, run.invocations.total_s, run.invocations.beat)
    if (outcome, code) != ("done", 0):
        raise SystemExit("smoke: the last resume ended %s (%d)" % (outcome, code))
    if any(progress.sha256(os.path.join(pilot, *rel.split("/"))) != sha for rel, sha in want.items()):
        raise SystemExit("smoke: the run changed a file of --pilot-dir")
    note = smoke_asserts(ctx)
    metrics, sections, extra = report.assemble(ctx)
    return finish(ctx, metrics, mem, gpu, sections, extra, ["smoke: %s" % note])


def main():
    p = entry.parser("first-loop's Gunbird pilot trained on from 10M to 25M steps (run.sh's header lists the modes).")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="the trainer's device (required)")
    p.add_argument("--ram-cap-gb", type=float, help="the memory guard's cap on the process tree's private memory (required; 26 on TheaterPC, 4 for the Mac smoke)")
    p.add_argument("--data-dir", help="the harness's data directory (full run)")
    p.add_argument("--rom-dir", help="the ROM directory, D:\\research\\roms on TheaterPC (full run)")
    p.add_argument("--pilot-dir", help="first-loop's files, D:\\research\\checkpoints\\first-loop on TheaterPC; only read (full run)")
    p.add_argument("--eval-pool", type=int, help="the evaluator pool's processes for the start checks and the final evaluation (default: 8, the pilot's)")
    p.add_argument("--testcore", help="the harness's test core library (smoke; run.sh passes it)")
    p.add_argument("--stage-ctx", help=argparse_suppress())
    args = p.parse_args()
    if args.stage_ctx:
        sys.exit(stage_process(args.stage_ctx))
    full = (("--data-dir", args.data_dir), ("--rom-dir", args.rom_dir), ("--pilot-dir", args.pilot_dir))
    missing = [o for o, v in (("--device", args.device), ("--ram-cap-gb", args.ram_cap_gb)) if v is None]
    missing += [o for o, v in (("--testcore", args.testcore),) if args.smoke and not v]
    missing += [o for o, v in full if not args.smoke and not v]
    if missing:
        p.error("required: %s" % ", ".join(missing))
    if args.eval_pool is not None and args.eval_pool < 1:
        p.error("--eval-pool must be at least 1")
    if args.smoke and (args.eval_pool is not None or args.pilot_dir):
        p.error("--eval-pool and --pilot-dir are for the full run: the smoke makes its own pilot and sets its own pool")
    if not args.smoke and not args.exploratory:
        p.error("the full run needs --exploratory: without a reproduction its results are recorded as exploratory (plan.md, \"Budget\")")
    if not args.smoke:
        refuse_restart(RUNS, args.resume)
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    if not checks:
        sys.exit("src/checks/ has no checks")
    entry.seed_all(SEED)
    out = measure(run, args)
    res = run.write(
        verdicts={}, metrics=out["metrics"], seeds=[SEED], device=args.device, checks=checks,
        expected_wall_s=BUDGET_MIN * 60, memory=out["memory"], notes=out["notes"], sections=out["sections"],
        deviations=out["deviations"], extra=out["extra"],
        other_commits=[harness_commit()],
        reproduce_extra=[
            "The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir D:\\research\\roms --pilot-dir D:\\research\\checkpoints\\first-loop --ram-cap-gb 26 --exploratory`; a resume repeats every argument plus `--resume`.",
            "It starts from first-loop's 10M checkpoint, which run.sh can't remake: without `--pilot-dir`'s files there is no rerun. No reproduction is planned (plan.md, \"Budget\"), and one would be a second sample from that checkpoint, not a repeat.",
        ],
    )
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


def argparse_suppress():
    import argparse

    return argparse.SUPPRESS


if __name__ == "__main__":
    main()

"""The entry point behind run.sh for plan.md: first-loop's pilot (`impala-stack4` seed 1 on
Gunbird) trained from scratch to 3M steps with plan.md's reward, and judged by its rule on a
final one-credit evaluation. Adapted from 2026-12-12-first-loop-continue's main.py.

The frame comes from lib/gthrun (`gthrun.entry`). This module imports nothing heavy at module
level: `ProcessVecEnv` and the evaluator's processes are spawned and import it as
``__mp_main__`` (lib/gthrl's README, "Spawned processes"), so torch is imported only inside
functions. The stages are in `stages`, the rule in `rule`, the results in `report`; what is imported
from the continuation's src/ is named in `shared`.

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

import shared  # noqa: E402

# After src/, so this experiment's modules win, and the imported ones find its `games`.
sys.path.insert(1, shared.SRC)

import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

from gthrun import entry  # noqa: E402

SCAFFOLD = False
RUNS = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "runs", os.path.basename(os.path.dirname(_SRC))))
"""The full run's folder, `entry.Run`'s ``runs``, known before that is made (`refuse_restart`)."""
SEED = 1
BUDGET_MIN = 200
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
    import stages

    return {
        "id": run.id, "commit": git_head(run.exp_dir), "scale": "full",
        "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir)),
        "state": os.path.join(run.work, "state"), "progress": os.path.join(run.work, "progress"), "device": args.device,
        "ram_cap_gb": args.ram_cap_gb, "share_min": BUDGET_MIN, "wall_cap_min": WALL_CAP_MIN, "eval_pool": args.eval_pool,
        "pilot_dir": os.path.abspath(args.pilot_dir), "pilot_sha256": stages.PILOT_SHA256,
        "games_csv": shared.GAMES_CSV, "games_csv_sha256": shared.GAMES_CSV_SHA256, "hooks": {},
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
    import stages
    from gthrun import memguard

    log = logger(os.path.join(d["state"], "log.txt"))
    ctx = stages.Ctx(d, log, wall_fn, beat_fn)
    caps = memguard.caps(ctx.device.type, ram_cap_gb=d["ram_cap_gb"])
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device=ctx.device.type).start()
    try:
        outcome, code = stages.run_pipeline(ctx, guard)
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
    """What the smoke's finished run must have produced."""
    import pipeline
    import progress
    import stages

    def need(ok, what):
        if not ok:
            raise SystemExit("smoke: %s" % (what,))

    sc, name = ctx.scale, pipeline.run_name(*pipeline.RUN)
    bounds = stages.boundaries(sc)
    need(not stages.missing_results(ctx), "no valid results for %s" % stages.missing_results(ctx))
    results = {(b, k): pipeline.valid_result(ctx, name, b, k) for b, kinds in bounds.items() for k in kinds}
    for at, r in results.items():
        need(r.get("skipped") or r["load_gap"] <= 1e-4, "%s: load gap %r" % (at, r.get("load_gap")))
    # Every evaluation game has its recording and its bomb presses, the baselines' too.
    base = {k: pipeline._json(ctx.path("baselines", k + ".json")) for k in ("random", "pilot")}
    final = results[sc.stop_steps, "final"]
    for what, r in [*results.items(), *base.items()]:
        for g in r.get("games", []):
            need(os.path.isdir(g["recording"]) and g["bomb_presses"] >= 0, "%s: no recording or bomb count of seed %s" % (what, g["seed"]))
    need([g["seed"] for g in final["games"]] == [g["seed"] for g in base["pilot"]["games"]] == list(sc.full_seeds), "the final games' seeds")
    need(sum(g["bomb_presses"] for g in base["random"]["games"]) > 0, "random play pressed no bomb")
    pilot_side = pipeline._json(stages.pilot_path(ctx, "snapshots", "%d.json" % sc.stop_steps))
    need(base["pilot"]["snapshot_id"] == pilot_side["snapshot_id"] != final["snapshot_id"], "the pilot's games and this run's came from one snapshot")
    index = pipeline._json(os.path.join(ctx.progress, "clips", "index.json"))
    need(sorted(e["step"] for e in index) == sorted(bounds), "clips/index.json has steps %s" % [e["step"] for e in index])
    for e in index:
        need(e["mp4_bytes"] > 0 and os.path.exists(os.path.join(ctx.progress, "clips", e["mp4"])), "clip %s missing or empty" % e["mp4"])
    status = pipeline._json(os.path.join(ctx.progress, "status.json"))
    need(status["stage"] == "done" and status["percent"] == 100 and [r["state"] for r in status["runs"]] == ["done"], "status.json says %r" % status)
    # The log runs from 0 to the stop without a gap or a repeat, through every stop and resume,
    # on the long schedule's learning rate.
    rows = progress.read_jsonl(os.path.join(ctx.run_dir(*pipeline.RUN), "curve.jsonl"))
    need([r["global_step"] for r in rows] == [sc.batch * i for i in range(1, sc.last_iteration + 1)], "curve.jsonl's steps are %s" % [r["global_step"] for r in rows])
    rates = [2.5e-4 * (1 - (r["iteration"] - 1) / (sc.total_steps // sc.batch)) for r in rows]
    need(all(abs(r["lr"] - lr) < 1e-12 for r, lr in zip(rows, rates)), "learning rates %s, not %s" % ([r["lr"] for r in rows], rates))
    need(sum(progress.step_terms(r)["score_rise"] for r in rows) > 0, "no score rise was logged")
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("outcome baseline-failed (exit 10)", "difference(s) from the recorded games", "recorded ones the same", "outcome wall-clock (exit 9)", "smoke hook: killing", "smoke hook: tripping", "outcome guard (exit 3)", "smoke hook: a weight set to NaN", "outcome non-finite (exit 5)", "outcome load-check-failed (exit 7)", "recorded as failed, a resume retries it", "outcome evaluations-failed (exit 8)", "resumed at iteration 1, step 32", "resumed at iteration 2, step 64", "resumed at iteration 3, step 96", "resumed at iteration 4, step 128", "resumed at iteration 6, step 192"):
        need(needle in log, "the log lacks %r" % needle)
    return "%d clips; a failed baseline check, the wall-clock stop, a kill, a guard trip, a NaN weight, a failed load check and failed evaluations, each resumed" % len(index)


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
    """Makes a small pilot on the test core, then runs every stage and stop of the full run, in
    child processes as the launcher would restart it: a baseline check that fails (a recorded
    game that isn't what plays), the wall-clock stop, a kill, a memory-guard trip, a NaN weight,
    a failed load check and evaluations that fail twice; the last resume, with training already
    over, makes the missing evaluations in this process."""
    import games
    import pipeline
    import progress
    import report
    import stages
    import testpilot
    from gthrun import memguard

    work = run.work
    for sub in ("state", "progress", "pilot-state", "pilot-progress", "pilot"):
        p = os.path.join(work, sub)
        if os.path.isdir(p):
            shutil.rmtree(p)
    common = {
        "id": run.id, "commit": git_head(run.exp_dir), "scale": "smoke", "device": args.device, "ram_cap_gb": args.ram_cap_gb, "eval_pool": None, "hooks": {},
        "spec": dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(args.testcore)), "share_min": BUDGET_MIN, "wall_cap_min": WALL_CAP_MIN,
    }
    pd = dict(common, state=os.path.join(work, "pilot-state"), progress=os.path.join(work, "pilot-progress"))
    log = logger(os.path.join(pd["state"], "log.txt"))
    pctx = stages.Ctx(pd, log, run.invocations.total_s, run.invocations.beat)
    guard = memguard.MemoryGuard(memguard.caps(pctx.device.type, ram_cap_gb=args.ram_cap_gb)["ram_cap_bytes"], log, device=pctx.device.type).start()
    pilot = os.path.join(work, "pilot")
    try:
        want, table, table_sha = testpilot.make(pctx, guard, pilot)
    finally:
        guard.stop()
    d = dict(common, state=os.path.join(work, "state"), progress=os.path.join(work, "progress"), pilot_dir=pilot, pilot_sha256=want, games_csv=table, games_csv_sha256=table_sha)
    # The failing baseline check: the last recorded random game one point off, its hash brought along.
    bad = os.path.join(pilot, "games-bad.csv")
    with open(table, encoding="utf-8") as f:
        lines = f.read().splitlines()
    cells = lines[-1].split(",")
    cells[5] = str(int(cells[5]) + 1)
    with open(bad, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines[:-1] + [",".join(cells)]) + "\n")
    smoke_child(dict(d, games_csv=bad, games_csv_sha256=progress.sha256(bad)), "bad-baseline", pipeline.START_EXIT, work)
    if os.path.exists(os.path.join(d["state"], "runs", pipeline.run_name(*pipeline.RUN), "curve.jsonl")):
        raise SystemExit("smoke: the run trained after a failed baseline check")
    smoke_child(dict(d, wall_cap_min=0), "wall-clock", pipeline.WALL_EXIT, work)
    smoke_child(dict(d, hooks={"kill_at": 3}), "kill", "killed", work)
    smoke_child(dict(d, hooks={"trip_at": 3}), "trip", memguard.GUARD_EXIT, work)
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
    p = entry.parser("first-loop's Gunbird pilot trained to 3M steps with a new reward (run.sh's header lists the modes).")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="the trainer's device (required)")
    p.add_argument("--ram-cap-gb", type=float, help="the memory guard's cap on the process tree's private memory (required; 26 on TheaterPC, 4 for the Mac smoke)")
    p.add_argument("--data-dir", help="the harness's data directory (full run)")
    p.add_argument("--rom-dir", help="the ROM directory, D:\\research\\roms on TheaterPC (full run)")
    p.add_argument("--pilot-dir", help="first-loop's files, D:\\research\\checkpoints\\first-loop on TheaterPC; only read (full run)")
    p.add_argument("--eval-pool", type=int, help="the evaluator pool's processes for the baselines and the final evaluation (default: 8, the pilot's)")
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
    shared.verify()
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
            "The baselines need first-loop's files (`--pilot-dir`), which run.sh can't remake. No reproduction is planned (plan.md, \"Budget\"), and one would be a new sample, not a repeat.",
        ],
    )
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


def argparse_suppress():
    import argparse

    return argparse.SUPPRESS


if __name__ == "__main__":
    main()

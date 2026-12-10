"""The entry point behind run.sh for plan.md's first loop: three PPO arms on Gunbird (the
pilot, its gate, then 9 runs of 25M steps), judged on their final one-credit evaluations.

The frame comes from lib/gthrun (`gthrun.entry`). This module imports nothing heavy at module
level: `ProcessVecEnv` and the evaluator's processes are spawned and import it as
``__mp_main__`` (lib/gthrl's README, "Spawned processes"), so torch is imported only inside
functions. The stages are in `pipeline`, the criteria in `criteria`, the results in `report`.

    run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --ram-cap-gb 26 --exploratory [--resume]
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
SEEDS = [1, 2, 3]
SHARE_MIN = 4100
CAP_MIN = 8460
"""plan.md, "Plan changes" (2026-12-10): the most the run may take (141 h), the measure
stage's stop line."""

SMOKE_GAME = "first-loop-testcore"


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


def make_ctx(run, args, *, state, progress_dir, gate_override=None, through_gate=False, hooks=None):
    if run.smoke:
        spec = dict(game=SMOKE_GAME, protocol=_smoke_protocol(), core_path=os.path.abspath(args.testcore))
    else:
        spec = dict(game="gunbird", protocol=_protocol(), data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir))
    return {
        "id": run.id, "commit": git_head(run.exp_dir), "scale": "smoke" if run.smoke else "full",
        "spec": spec, "state": state, "progress": progress_dir, "device": args.device,
        "ram_cap_gb": args.ram_cap_gb, "share_min": SHARE_MIN, "cap_min": CAP_MIN, "eval_pool": args.eval_pool,
        "gate_override": gate_override, "through_gate": through_gate, "hooks": hooks or {},
    }


def _protocol():
    import games

    return games.PROTOCOL


def _smoke_protocol():
    import games

    return games.SMOKE_PROTOCOL


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    return log


def run_stages(d, wall_fn):
    """The pipeline in this process, under the memory guard. Returns (ctx, outcome, code,
    guard summary, peak GPU bytes)."""
    import pipeline
    from gthrun import memguard

    log = logger(os.path.join(d["state"], "log.txt"))
    ctx = pipeline.Ctx(d, log, wall_fn)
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
    _, outcome, code, _, _ = run_stages(d, lambda: time.time() - t0)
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
    """What the go path's smoke must have produced."""
    import games
    import pipeline
    import progress

    sc = ctx.scale
    for arm, seed in pipeline.order(sc):
        name = pipeline.run_name(arm, seed)
        for b, kinds in pipeline.boundaries(sc, arm, seed).items():
            for kind in kinds:
                r = pipeline.valid_result(ctx, name, b, kind)
                if r is None:
                    raise SystemExit("smoke: %s has no valid %s result at %d" % (name, kind, b))
                if not r.get("skipped") and not r["load_gap"] <= 1e-4:
                    raise SystemExit("smoke: %s %s at %d: load gap %g" % (name, kind, b, r["load_gap"]))
    index = pipeline._json(os.path.join(ctx.progress, "clips", "index.json"))
    want = sum(1 for a, s in pipeline.order(sc) for k in pipeline.boundaries(sc, a, s).values() if "clip" in k)
    if len(index) != want:
        raise SystemExit("smoke: clips/index.json has %d clips, expected %d" % (len(index), want))
    for e in index:
        if not (e["mp4_bytes"] > 0 and os.path.exists(os.path.join(ctx.progress, "clips", e["mp4"]))):
            raise SystemExit("smoke: clip %s missing or empty" % e["mp4"])
    status = pipeline._json(os.path.join(ctx.progress, "status.json"))
    if status["stage"] != "done" or any(r["state"] != "done" for r in status["runs"]):
        raise SystemExit("smoke: status.json says %s" % status["stage"])
    for arm, seed in pipeline.order(sc):
        rows = open(os.path.join(ctx.progress, "curves", "%s.csv" % pipeline.run_name(arm, seed)), encoding="utf-8").read().splitlines()
        if len(rows) < 2 or rows[0].split(",") != list(progress.CURVE_COLUMNS):
            raise SystemExit("smoke: the %s curve has no rows" % pipeline.run_name(arm, seed))
        _, shares = progress.weighted_terms(progress.read_jsonl(os.path.join(ctx.run_dir(arm, seed), "curve.jsonl")), games.GUNBIRD_WEIGHTS)
        cols = [i for i, c in enumerate(progress.CURVE_COLUMNS) if c.startswith("share_")]
        filled = any(r.split(",")[i] for r in rows[1:] for i in cols)
        if any(v is not None for v in shares.values()) and not filled:
            raise SystemExit("smoke: the %s curve's reward-term shares are empty" % pipeline.run_name(arm, seed))
    log = open(ctx.path("log.txt"), encoding="utf-8").read()
    for needle in ("smoke hook: killing", "smoke hook: tripping", "resumed at iteration", "gate: go", "pilot evaluator: 5-game evaluations", "-> priority normal, 1 environment group(s) after the pilot run (smoke override)", "evaluator: background process restarted at normal priority", "environments: 2 group(s) for impala-stack4-seed1", "environments: 1 group(s) for nature-stack4-seed1"):
        if needle not in log:
            raise SystemExit("smoke: the log lacks %r" % needle)
    pe = pipeline._json(ctx.path("pilot-eval.json"))
    if (pe["priority"], pe["env_groups"]) != ("normal", 1) or pe["eval5_snapshots"] < 1 or len(pe["backlog"]) != pe["eval5_snapshots"] + 1:
        raise SystemExit("smoke: pilot-eval.json is %r" % pe)
    return "%d runs, %d clips, kill and guard trip resumed" % (len(pipeline.order(sc)), len(index))


def measure(run, args):
    """The full run (or, with --smoke, the smoke's go path through children killed, tripped and
    resumed, then the stop path in this process). Returns `Run.write`'s keyword arguments."""
    import report

    if run.smoke:
        return smoke(run, args)
    state, prog = os.path.join(run.work, "state"), os.path.join(run.work, "progress")
    if not args.resume and os.path.exists(os.path.join(state, "measure.json")):
        raise SystemExit("%s has a run's state: pass --resume, or start in a fresh clone" % state)
    d = make_ctx(run, args, state=state, progress_dir=prog, through_gate=args.through_gate)
    ctx, outcome, code, mem, gpu = run_stages(d, run.invocations.total_s)
    if code:
        run.invocations.end()
        sys.exit(code)
    verdicts, metrics, sections, notes = report.assemble(ctx, outcome, run.claims)
    return finish(ctx, metrics, mem, gpu, verdicts, sections, notes)


def finish(ctx, metrics, mem, gpu, verdicts, sections, notes):
    import report

    from gthrun import results as RES

    metrics["peak_private_gb"] = RES.metric(mem["peak_private_bytes"] / 1e9, "GB", 1)
    if gpu is not None:
        metrics["peak_gpu_gb"] = RES.metric(gpu / 1e9, "GB", 1)
    with open(ctx.path("measure.json"), encoding="utf-8") as f:
        projected_min = json.load(f)["projected_min"]  # the measure stage's projection (review 5, L1)
    return dict(verdicts=verdicts, metrics=metrics, sections=sections, notes=notes, memory=mem, deviations=report.deviations(ctx), run_settings=report.run_settings(ctx), projected_min=projected_min)


def smoke(run, args):
    import report

    work = run.work
    if not args.resume:
        for sub in ("state", "progress", "state-stop", "progress-stop", "state-gate", "progress-gate"):
            p = os.path.join(work, sub)
            if os.path.isdir(p):
                shutil.rmtree(p)
    state, prog = os.path.join(work, "state"), os.path.join(work, "progress")
    # The pilot's evaluator rule forced to its other branch on the go path (normal priority,
    # 1 group after the pilot run); the gate contexts below apply the rule as computed.
    go = make_ctx(run, args, state=state, progress_dir=prog, gate_override="go", hooks={"pilot_eval": {"priority": "normal", "env_groups": 1}})
    smoke_child(dict(go, hooks=dict(go["hooks"], kill_at=["nature-stack4-seed1", 2])), "kill", "killed", work)
    smoke_child(dict(go, hooks=dict(go["hooks"], trip_at=["impala-lstm-seed1", 2])), "trip", 3, work)
    smoke_child(go, "resume", 0, work)
    # The budget block, then (on the same measured rates, with the real share) the
    # reproduction's route (b): training only to the gate.
    gate = make_ctx(run, args, state=os.path.join(work, "state-gate"), progress_dir=os.path.join(work, "progress-gate"), gate_override="go")
    # --eval-pool: the blocked child's random baseline on 3 processes, not the scale's 2.
    smoke_child(dict(gate, share_min=1, cap_min=1, eval_pool=3), "blocked", 6, work)
    smoke_child(dict(gate, through_gate=True), "through-gate", 0, work)
    import pipeline

    gctx = pipeline.Ctx(dict(gate, through_gate=True), logger(os.path.join(work, "state-gate", "log.txt")), run.invocations.total_s)
    glog = open(gctx.path("log.txt"), encoding="utf-8").read()
    for needle in ("pilot evaluator: 5-game evaluations", "against the share 1 and the cap 1: blocked", "outcome blocked (exit 6)", "3 items on a pool of 3 (torch-free)", "(evaluator pool 3) against", "gate: go", "outcome through-gate (exit 0)"):
        if needle not in glog:
            raise SystemExit("smoke: the blocked/through-gate log lacks %r" % needle)
    with open(gctx.path("measure.json"), encoding="utf-8") as f:
        gm = json.load(f)
    if gm["eval_pool"] != 3 or gm["projected_min"] != round(1.05 * gm["projected_train_min"] + pipeline.fixed_min(3), 1):
        raise SystemExit("smoke: measure.json doesn't record --eval-pool 3 or project with it: %r" % gm)
    # Both invocations' pools are reported; a full run's off-plan pool is a deviation.
    import types

    if report.pools_used(gctx) != [3, 2] or report.deviations(gctx):
        raise SystemExit("smoke: the pools used are %r, deviations %r" % (report.pools_used(gctx), report.deviations(gctx)))
    dev = report.deviations(types.SimpleNamespace(d={"scale": "full"}, path=gctx.path))
    if len(dev) != 1 or "ran 3, 2 process(es)" not in dev[0]:
        raise SystemExit("smoke: a full run's pools 3 and 2 give the deviations %r" % dev)
    if os.listdir(os.path.join(gctx.state, "runs")) != [pipeline.run_name(*pipeline.PILOT)]:
        raise SystemExit("smoke: the through-gate run trained past the pilot: %s" % os.listdir(os.path.join(gctx.state, "runs")))
    g_verdicts, g_metrics, _, _ = report.assemble(gctx, "through-gate", run.claims)
    run.check_verdicts(g_verdicts)
    with open(gctx.path("gate.json"), encoding="utf-8") as f:
        learned = json.load(f)["learned"]
    if any(v["verdict"] != "inconclusive" for v in g_verdicts.values()) or g_metrics["pilot_gate_pass"]["value"] != int(learned):
        raise SystemExit("smoke: the through-gate results are %r" % g_verdicts)

    ctx = pipeline.Ctx(go, logger(os.path.join(state, "log.txt")), run.invocations.total_s)
    outcome_note = smoke_asserts(ctx)
    verdicts, metrics, sections, notes = report.assemble(ctx, "done", run.claims)
    # The stop path, in this process as the full run runs it: the gate says stop, the run
    # ends, and the stopped run's results are made (checked, not written: one results.json).
    stop = make_ctx(run, args, state=os.path.join(work, "state-stop"), progress_dir=os.path.join(work, "progress-stop"), gate_override="stop")
    sctx, s_outcome, s_code, mem, gpu = run_stages(stop, run.invocations.total_s)
    if (s_outcome, s_code) != ("stopped", 0):
        raise SystemExit("smoke: the stop path ended %s (%d)" % (s_outcome, s_code))
    s_verdicts, s_metrics, s_sections, _ = report.assemble(sctx, s_outcome, run.claims)
    run.check_verdicts(s_verdicts)
    import criteria

    for k, v in criteria.PLACEHOLDERS.items():
        if s_metrics[k]["value"] != v or s_metrics[k]["unit"] != report.PLACEHOLDER_UNIT:
            raise SystemExit("smoke: the stopped run's %s is %r" % (k, s_metrics[k]))
    if s_metrics["pilot_gate_pass"]["value"] not in (0, 1) or not any(h == "Pilot diagnosis" for h, _ in s_sections):
        raise SystemExit("smoke: the stopped run's results lack the diagnosis")
    diag = [line for h, lines in s_sections if h == "Pilot diagnosis" for line in lines if "reward terms" in line]
    if not diag or "n/a" in diag[0]:
        raise SystemExit("smoke: the stopped run's reward-term shares are missing: %r" % diag)
    with open(os.path.join(work, "stopped-results-sections.json"), "w", encoding="utf-8") as f:
        json.dump({"verdicts": s_verdicts, "metrics": s_metrics, "sections": s_sections}, f, indent=1)
    notes.append("smoke: go path %s; budget block (exit 6) and through-gate stop; stop path stopped at the gate with placeholder metrics" % outcome_note)
    return finish(ctx, metrics, mem, gpu, verdicts, sections, notes)


def main():
    p = entry.parser("plan.md's first loop: three PPO arms on Gunbird (run.sh's header lists the modes).")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="the trainer's device (required)")
    p.add_argument("--ram-cap-gb", type=float, help="the memory guard's cap on the process tree's private memory (required; plan: 26 on TheaterPC since plan.md's 2026-12-10 plan change, 4 for the Mac smoke)")
    p.add_argument("--data-dir", help="the harness's data directory (full run)")
    p.add_argument("--rom-dir", help="the ROM directory, D:\\research\\roms on TheaterPC (full run)")
    p.add_argument("--eval-pool", type=int, help="the evaluator pool's processes for the random baseline, the gate and the final evaluations (default: the scale's, 8 as plan.md says; 2 in the smoke)")
    p.add_argument("--testcore", help="the harness's test core library (smoke; run.sh passes it)")
    p.add_argument("--through-gate", action="store_true", help="stop after the pilot gate: the reproduction run, route (b)")
    p.add_argument("--stage-ctx", help=argparse_suppress())
    args = p.parse_args()
    if args.stage_ctx:
        sys.exit(stage_process(args.stage_ctx))
    missing = [o for o, v in (("--device", args.device), ("--ram-cap-gb", args.ram_cap_gb)) if v is None]
    missing += [o for o, v in (("--testcore", args.testcore),) if args.smoke and not v]
    missing += [o for o, v in (("--data-dir", args.data_dir), ("--rom-dir", args.rom_dir)) if not args.smoke and not v]
    if missing:
        p.error("required: %s" % ", ".join(missing))
    if args.eval_pool is not None and args.eval_pool < 1:
        p.error("--eval-pool must be at least 1")
    if args.smoke and args.eval_pool is not None:
        p.error("--eval-pool is for the full run: the smoke sets its own pools (2, and 3 for the budget block)")
    if not args.smoke and not args.exploratory:
        p.error("the full run needs --exploratory: the approved route (b) records it as exploratory (plan.md, \"Budget\")")
    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    if not checks:
        sys.exit("src/checks/ has no checks")
    entry.seed_all(SEEDS[0])
    out = measure(run, args)
    import pipeline

    seeds = list(pipeline.SMOKE.seeds) if run.smoke else SEEDS
    res = run.write(
        verdicts=out["verdicts"], metrics=out["metrics"], seeds=seeds, device=args.device, checks=checks,
        expected_wall_s=out["projected_min"] * 60, memory=out["memory"], notes=out["notes"], sections=out["sections"],
        deviations=out["deviations"], extra={"run_settings": out["run_settings"]},
        other_commits=[harness_commit()],
        reproduce_extra=[
            "The expected wall clock above is the measure stage's projection for this run (%.0f min, measure.json `projected_min`); the run may take up to the %d-minute cap (plan.md, \"Plan changes\", 2026-12-10), past which the measure stage blocks it." % (out["projected_min"], CAP_MIN),
            "The reproduction (route (b), plan.md \"Budget\") runs through the pilot gate only: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir D:\\research\\roms --ram-cap-gb 26 --exploratory --through-gate`, about 280 minutes; it checks the pipeline and the gate's decision, and judges no claim.",
            "On Windows, lib/gthrl/check.sh --setup (which run.sh runs) needs `GTHRUN_PYTHON` set to a CPython 3.12 `python.exe`. A resume through the PC launcher repeats every argument, `--exploratory` (and `--through-gate`) included, plus `--resume`.",
        ],
    )
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


def argparse_suppress():
    import argparse

    return argparse.SUPPRESS


if __name__ == "__main__":
    main()

"""The entry point behind run.sh for plan.md: 12 runs of PPO on Gunbird, {4 stacked frames, an LSTM} x
{no kickstart, a kickstart from recorded play} x 3 seeds, judged by how far each ship gets.

The frame comes from lib/gthrun (`gthrun.entry`). This module imports nothing heavy at module level:
the environments and the evaluator's workers are spawned and import it as ``__mp_main__``, and the
scheduler, which runs in this process for days, stays free of torch. So the checks run in a process
of their own (`--checks`), and each trainer is this file with `--trainer`.

    run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --demos <the demo set> --checkpoints-dir <earlier runs' files> --ram-cap-gb 26 --exploratory [--resume]
    run.sh --smoke --device cpu --ram-cap-gb 4
"""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # as run.sh sets it: numpy's commit per process (run.sh)
_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import argparse  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402

from gthrun import entry  # noqa: E402

SCAFFOLD = False
REPO = os.path.normpath(os.path.join(_SRC, "..", "..", ".."))
RUNS = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
"""The full run's folder, `entry.Run`'s ``runs``, known before that is made (`refuse_restart`)."""
DEMOS_SHA256 = "7ca20bb47cc5088f140f9d444f3d53594fcbec623ee06364a7d9c07dd2c2141d"
"""The recorded play's manifest.json (plan.md, "The kickstart"): 16 recordings, 54,139 valid steps."""
ESTIMATE_MIN = 5000
"""plan.md, "Budget": what the run should take, one run at a time."""
SILENCE_S = 1800.0
"""A trainer that logs nothing for half an hour is stuck: an iteration takes seconds, and the
longest quiet stretch, phase 1's start, a minute or two."""


def git_head(path):
    return subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def harness_commit():
    """The harness checkout lib/gthrl's check.sh built (results.json `commits`), read from the
    checkout itself."""
    h = os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")
    dirty = bool(subprocess.run(["git", "-C", h, "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip())
    return {"repo": "game-transformer-harness", "sha": git_head(h), "dirty": dirty}


def full_context(run, args):
    import baselines
    import games
    import settings

    checkpoints = os.path.abspath(args.checkpoints_dir)
    return {
        "id": run.id, "commit": git_head(run.exp_dir), "scale": "full", "device": args.device,
        "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir)),
        "state": os.path.join(run.work, "state"), "progress": os.path.join(run.work, "progress"), "games_dir": os.path.join(checkpoints, "gunbird-2x2", "games"),
        "demos": os.path.abspath(args.demos), "demos_sha256": DEMOS_SHA256, "held_out": settings.HELD_OUT, "phase1_slack": 0.0,
        "baselines": baselines.full(checkpoints), "ram_cap_gb": args.ram_cap_gb, "budget_min": settings.BUDGET_MIN, "silence_s": SILENCE_S,
        "accept_projection": args.accept_projection, "release": args.release, "hold": args.hold, "lstm_norm": args.lstm_norm, "force_parallel": None, "hooks": {},
    }


def schedule(d, wall_fn, beat_fn):
    """The whole run in this process, under the memory guard: (scheduler, outcome, exit code,
    the guard's summary)."""
    import context
    import settings
    from gthrun import memguard
    from scheduler import Scheduler

    ctx = context.Context(d)
    log = ctx.log = context.logger(ctx.path("log.txt"))
    caps = memguard.caps("cpu", ram_cap_gb=d["ram_cap_gb"])  # "cpu": the trainers cap the GPU's memory, and asking here would load torch
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device="cpu", grace_s=settings.GUARD_GRACE_S).start()
    try:
        sched = Scheduler(ctx, guard, wall_fn=wall_fn, beat_fn=beat_fn)
        outcome, code = sched.run()
    finally:
        guard.stop()
    log("outcome %s (exit %d)" % (outcome, code))
    return sched, outcome, code, guard.summary()


def run_checks(run):
    """The correctness checks, in a process of their own: their lines for results.md."""
    out = os.path.join(run.work, "checks.json")
    if os.path.exists(out):
        os.remove(out)
    code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--checks", out] + (["--smoke"] if run.smoke else [])).returncode
    if code or not os.path.exists(out):
        sys.exit("the correctness checks failed (exit code %d)" % code)
    with open(out, encoding="utf-8") as f:
        lines = json.load(f)
    if not lines:
        sys.exit("src/checks/ has no checks")
    return lines


def checks_process(out, smoke):
    lines = entry.run_checks(types.SimpleNamespace(src=_SRC, smoke=smoke))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(lines, f)


def refuse_restart(runs, resume):
    """Stops a full run started without ``--resume`` where one already started. `main` calls it
    before `entry.Run`, which begins a fresh run by deleting the invocations ledger, and with it
    the hours that the twice-the-budget stop and ``wall_clock_s`` count."""
    found = [f for f in ("invocations.jsonl", "state") if os.path.exists(os.path.join(runs, f))]
    if found and not resume:
        raise SystemExit("%s already has a run's %s: pass --resume, or start in a fresh clone (nothing was changed)" % (runs, " and ".join(found)))


def main():
    p = entry.parser("Gunbird: stacked frames or an LSTM, with or without a kickstart (run.sh's header lists the modes).")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="the trainers' device (required)")
    p.add_argument("--ram-cap-gb", type=float, help="the memory guard's cap on all processes' private memory (required; 26 on TheaterPC)")
    p.add_argument("--data-dir", help="the harness's data directory (full run)")
    p.add_argument("--rom-dir", help="the ROM directory (full run)")
    p.add_argument("--demos", help="the exported recordings, gthrl's demo set (full run)")
    p.add_argument("--checkpoints-dir", help="the earlier runs' files: first-loop/ and reward-sign-smoke/ are read, and the recorded games go to gunbird-2x2/games/ (full run)")
    p.add_argument("--accept-projection", action="store_true", help="go on, and start new runs, although the run is projected to take longer than the budget (the user's call)")
    p.add_argument("--release", action="append", default=[], choices=("stack-kick", "lstm-kick"), help="train this cell although phase 1 of one of its runs failed (the user's call)")
    p.add_argument("--hold", action="append", default=[], choices=("stack", "stack-kick", "lstm", "lstm-kick"), help="don't start this cell's runs, nor its phase 1; a resume without it does")
    p.add_argument("--lstm-norm", choices=("yes", "no"), help="whether the LSTM reads the encoder through a LayerNorm, the user's call (plan.md, \"Open: the LSTM's gates\"); required unless both LSTM cells are held")
    p.add_argument("--testcore", help="the harness's test core library (smoke; run.sh passes it)")
    p.add_argument("--trainer", help=argparse.SUPPRESS)
    p.add_argument("--checks", help=argparse.SUPPRESS)
    p.add_argument("--scenario", help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.trainer:
        import trainer

        sys.exit(trainer.main(args.trainer))
    if args.checks:
        sys.exit(checks_process(args.checks, args.smoke))
    if args.scenario:
        import smoke

        sys.exit(smoke.scenario_process(args.scenario))
    full = (("--data-dir", args.data_dir), ("--rom-dir", args.rom_dir), ("--demos", args.demos), ("--checkpoints-dir", args.checkpoints_dir))
    missing = [o for o, v in (("--device", args.device), ("--ram-cap-gb", args.ram_cap_gb)) if v is None]
    missing += [o for o, v in (("--testcore", args.testcore),) if args.smoke and not v]
    missing += [o for o, v in full if not args.smoke and not v]
    if missing:
        p.error("required: %s" % ", ".join(missing))
    if not args.smoke and args.lstm_norm is None and not {"lstm", "lstm-kick"} <= set(args.hold):
        p.error("--lstm-norm yes or no is required unless both LSTM cells are held")
    if not args.smoke and not args.exploratory:
        p.error("the full run needs --exploratory: without a reproduction its results are recorded as exploratory (plan.md, \"Budget\")")
    if not args.smoke:
        refuse_restart(RUNS, args.resume)
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    import report
    import settings
    from gthrun import results as RES

    if run.smoke:
        import smoke

        sched, memory, notes = smoke.run(run, args)
    else:
        sched, _, code, memory = schedule(full_context(run, args), run.invocations.total_s, run.invocations.beat)
        notes = []
        if code:
            run.invocations.end()
            sys.exit(code)
    metrics, sections, extra = report.assemble(sched, run.out_dir)
    metrics["peak_private_gb"] = RES.metric(memory["peak_private_bytes"] / 1e9, "GB", 1)
    res = run.write(
        verdicts={}, metrics=metrics, seeds=list(sched.ctx.scale.seeds), device=args.device, checks=checks,
        expected_wall_s=ESTIMATE_MIN * 60, memory=memory, notes=notes, sections=sections, deviations=[], extra=extra,
        other_commits=[harness_commit()],
        reproduce_extra=[
            "The full command, on TheaterPC: `GTHRUN_PYTHON=<CPython 3.12 python.exe> ./run.sh --device cuda --data-dir <harness data> --rom-dir <ROMs> --demos <the demo set> --checkpoints-dir <earlier runs' files> --ram-cap-gb 26 --exploratory`; a resume repeats every argument plus `--resume`.",
            "It needs the earlier runs' checkpoints and the exported recordings, which run.sh can't remake. No reproduction is planned (plan.md, \"Budget\"), and one would be a new sample, not a repeat.",
        ],
    )
    print("%s: results in %s (%.1f s over %d invocation(s))" % (run.id, run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()

"""The commands: `before` (the starting agents' 600 games, which is what is reproduced), `first` (all their games and probes), `along` (those of every stage that is here) and
`grade` (the results) on the Mac; `shake` (the shake-down) and `train` (the runs, whose first steps are the trial) on TheaterPC. Torch-free, like everything the scheduler's process
runs; those on the Mac load torch through `boss.games`."""

from __future__ import annotations

import os
import statistics
import subprocess
import sys

from gthrun import memguard
from gthrun import results as RES

from scoring import stages

from . import alone, context, progress, scheduler, settings

MAIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
SHAKEDOWN = "shakedown.json"
HOLDER = "scheduler.json"
"""In the state folder: the scheduler that works there."""


def run_main(*args):
    return subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", MAIN, *args]).returncode


def schedule(d, beat_fn, **how):
    """One scheduler over the context ``d``, under the memory guard: (it, outcome, exit code, why, the guard's summary). Never two over one state folder: one that still lives there, cut
    off from its launcher or started by hand, is ended first. Its trainers save and leave, or are killed, before this one reads anything."""
    ctx = context.Context(d)
    log = ctx.log = context.logger(ctx.path("log.txt"))

    def replace(pid, created):
        log("another scheduler works here (pid %d): it is ended first" % pid)
        log("it is gone; %d of its processes had to be killed" % alone.end(pid, created, scheduler.LEAVE_S))

    with alone.Alone(ctx.path(HOLDER), replace):
        return _schedule(d, ctx, log, beat_fn, **how)


def _schedule(d, ctx, log, beat_fn, **how):
    caps = memguard.caps("cpu", ram_cap_gb=d["ram_cap_gb"])  # "cpu": the trainers cap the GPU's memory, and asking here would load torch
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device="cpu", grace_s=settings.GUARD_GRACE_S).start()
    try:
        s = scheduler.Scheduler(ctx, guard, beat_fn=beat_fn, **how)
        outcome, code, why = s.run()
    finally:
        guard.stop()
    log("outcome %s (exit %d)" % (outcome, code))
    return s, outcome, code, why, guard.summary()


# When the training may begin.


def parts_of(exp_dir, parts):
    """A function: the id of a `src` tree -> the ids of its ``parts``, and for None those of the one here, from git."""
    def ids(src):
        out = []
        for name in parts:
            at = "%s:%s" % (src, name) if src else "HEAD:./src/%s" % name
            got = subprocess.run(["git", "rev-parse", "--verify", "--quiet", at], cwd=exp_dir, capture_output=True, text=True)
            if got.returncode:
                raise SystemExit("this may not begin: git doesn't know %s, so its code can't be compared" % at)
            out.append(got.stdout.strip())
        return out

    return ids


def machine(d, harness):
    """What a run stands on besides the committed code: {name: its hash}. ``harness``: `main.harness_commit`'s."""
    data, spec = d["spec"]["data_dir"], d["spec"]
    files = [os.path.join(at, f) for at, _, fs in os.walk(data) for f in fs]  # the cores and their system files
    if not any("fbneo" in os.path.basename(p) for p in files):
        raise SystemExit("%s has no FBNeo core" % data)
    return {
        **{"data " + os.path.relpath(p, data).replace(os.sep, "/"): progress.sha256(p) for p in files}, "rom": progress.sha256(os.path.join(spec["rom_dir"], spec["game"] + ".zip")), "harness": harness["sha"] + (" with changes" if harness["dirty"] else ""),
        "starts": progress.sha256(os.path.join(d["starts"], "starts.json")), **({"held": progress.sha256(os.path.join(d["held"], "starts.json"))} if d["held"] else {}), **({"form": progress.sha256(d["form"])} if d["form"] else {}),
        **{"agent " + a: progress.sha256(os.path.join(d["agents"], a, "checkpoint.pt")) for a in settings.AGENTS},
    }


def other_machine(was, now):
    """Why ``now`` isn't what the shake-down, or the run before a resume, stood on, or None."""
    differ = sorted(k for k in {*was, *now} if was.get(k) != now.get(k))
    return "changed since then: %s" % ", ".join(differ) if differ else None


def shaken(found, inputs, now):
    """Why the shake-down's result doesn't allow the runs, or None. ``now``: `machine`'s."""
    if not found["passed"]:
        return "the shake-down failed: %s" % "; ".join(found["why"])
    if found["inputs"] != inputs:
        return "the code changed since the shake-down"
    why = other_machine(found["machine"], now)
    return "the shake-down had something else: %s" % why if why else None


# The shake-down's verdict.


def verdict(sched, outcome, why):
    """What the shake-down found: {"passed", "why": [...], ...}."""
    ctx, bad, sps = sched.ctx, [], {}
    if outcome != scheduler.DONE:
        return {"passed": False, "why": ["it ended %s: %s" % (outcome, why)]}
    for name in ctx.runs:
        rd = ctx.run_dir(name)
        read = lambda f, rd=rd: progress.read_jsonl(os.path.join(rd, f))  # noqa: E731
        rows = read("curve.jsonl")
        if sched.halted(name) or not sched.finished(name):
            bad.append("%s didn't get to its end" % name)
            continue
        if [x["iteration"] for x in rows] != list(range(1, ctx.stop_steps // ctx.scale.batch + 1)):
            bad.append("%s: its curve has a gap or a repeat" % name)
        sps[name] = statistics.median([r["sps_recent"] for r in rows if not r["critic_only"]])
        missing = [m for m, _ in ctx.scale.marks if not context.sidecar(rd, m)]
        if missing:
            bad.append("%s: snapshots are missing: %s" % (name, missing))
        times = [x for x in read("times.jsonl") if x.get("kind") == "iteration"]
        if not times or ctx.d["device"] == "cuda" and not any(x.get("gpu") for x in times):
            bad.append("%s: its time log is missing, or has no GPU times" % name)
    if ctx.d["device"] == "cuda" and (sched.gpu_peak is None or sched.gpu_peak > settings.GPU_STOP_GB):
        bad.append("GPU memory reached %s GB, over %g, or wasn't read" % (sched.gpu_peak, settings.GPU_STOP_GB))
    return {"passed": not bad, "why": bad, "sps": sps, "gpu_peak_gb": sched.gpu_peak, "starts": progress.read_json(ctx.path("starts-ok.json"))}


# The commands.


def context_dict(args, state, scale, budget_min):
    """`context.Context`'s dict."""
    full = lambda p: p and os.path.abspath(p)  # noqa: E731
    return {
        "scale": scale, "device": args.device, "state": state, "agents": full(args.agents), "agent_sha256": settings.AGENTS, "form": full(args.form), "known_reach": settings.KNOWN_REACH, "starts": full(args.starts), "starts_sha256": settings.STARTS_SHA256,
        "held": full(args.held), "held_sha256": settings.HELD_SHA256, "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=full(args.data_dir), rom_dir=full(args.rom_dir)),
        "ram_cap_gb": args.ram_cap_gb, "budget_min": budget_min, "silence_s": settings.SILENCE_S, "until": args.until, "hooks": {},
    }


def clean(exp_dir):
    """Raises SystemExit on uncommitted changes, before a stage makes its folder: one without a ledger can neither be resumed nor begun."""
    _, dirty, _, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("this may not begin: there are uncommitted changes (nothing was made): %s" % "; ".join(lines[:5]))


GAMES = "games"
"""The Mac's state folder in runs/<id>/. All its commands share it, so no game is played twice."""


def on_the_mac(args, exp_dir, runs, harness, what, budget_min):
    """Runs ``what(ctx, watchdog=, beat=, log=)`` over the Mac's folder: (the exit code, what it gave). It may be called again at any time: what is there isn't done again."""
    from . import games

    work = os.path.join(runs, GAMES)
    clean(exp_dir)
    os.makedirs(work, exist_ok=True)
    path = os.path.join(work, "invocations.jsonl")
    ledger = RES.Invocations(path, exp_dir, fresh=not os.path.exists(path), exploratory=False).start()
    d = context_dict(args, work, "full", budget_min)
    now, seen = machine(d, harness), os.path.join(work, "machine.json")
    why = other_machine(progress.read_json(seen), now) if os.path.exists(seen) else None
    if why:
        raise SystemExit("these games can't go on: %s" % why)
    progress.write_json(seen, now)
    ctx, watchdog = context.Context(d), stages.Watchdog(work, spent=ledger.total_s, limit_s=settings.WALL_LIMIT * 60 * budget_min)
    log = context.logger(ctx.path("log.txt"))
    watchdog.before_start()
    try:
        return 0, what(ctx, watchdog=watchdog, beat=ledger.beat, log=log)
    except games.Stop as e:
        log("stopped: %s" % e)
        return e.code, None
    finally:
        ledger.end()


def before(args, exp_dir, runs, harness):
    from . import games

    return on_the_mac(args, exp_dir, runs, harness, lambda ctx, **how: games.before(ctx, (games.REACH,), **how)[games.REACH], settings.BEFORE_MIN)


def first(args, exp_dir, runs, harness):
    """All the starting agents' games, and the probes of them and of an untrained network."""
    from . import along

    return on_the_mac(args, exp_dir, runs, harness, along.first, settings.MAC_MIN)[0]


def along(args, exp_dir, runs, harness):
    """Everything that can be measured now of what was copied to ``--trained``: every stage's games, probes and videos."""
    from . import along as A

    def what(ctx, **how):
        return A.catch_up(ctx, context.Context({**ctx.d, "state": os.path.abspath(args.trained)}), **how)

    return on_the_mac(args, exp_dir, runs, harness, what, settings.MAC_MIN)[0]


def shake(args, exp_dir, runs, harness):
    """The shake-down. Returns the exit code; its result is `SHAKEDOWN` in ``runs``."""
    work = os.path.join(runs, "shake")
    if os.path.exists(work) and not args.resume:
        raise SystemExit("%s exists: pass --resume, or delete it for a new shake-down" % work)
    clean(exp_dir)
    os.makedirs(work, exist_ok=True)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=not args.resume, exploratory=False).start()
    code = run_main("--device-check", args.device)
    if code:
        raise SystemExit("the checks on %s failed (exit code %d)" % (args.device, code))
    d = context_dict(args, os.path.join(work, "state"), "shake", settings.SHAKEDOWN_MIN)
    now, seen = machine(d, harness), os.path.join(work, "machine.json")
    why = other_machine(progress.read_json(seen), now) if os.path.exists(seen) else None
    if why:
        raise SystemExit("this shake-down can't go on: %s" % why)
    progress.write_json(seen, now)
    s, outcome, code, why, memory = schedule(d, ledger.beat)
    ledger.end()
    found = {**verdict(s, outcome, why), "inputs": ledger.records()[0]["prov"]["inputs"], "machine": now, "wall_min": ledger.total_s() / 60, "peak_private_gb": memory["peak_private_bytes"] / 1e9}
    progress.write_json(os.path.join(runs, SHAKEDOWN), found)
    print("shake-down: %s %s" % ("passed" if found["passed"] else "FAILED", found))
    return code or (0 if found["passed"] else settings.SHAKEDOWN_EXIT)


def refuse(args, exp_dir, runs, harness):
    """Everything that must hold before the runs begin, and again at every start; raises SystemExit otherwise."""
    if not args.gates_clear:
        raise SystemExit("--stage train waits for the supervisor's word that every gate is clear (--gates-clear)")
    _, dirty, inputs, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("the training may not begin: there are uncommitted changes: %s" % "; ".join(lines[:5]))
    found = os.path.join(runs, SHAKEDOWN)
    why = "there is no shake-down here (%s)" % found if not os.path.exists(found) else shaken(progress.read_json(found), inputs, machine(context_dict(args, "", "full", 0), harness))
    if why:
        raise SystemExit("the training may not begin: %s" % why)
    if os.path.exists(state_of(runs)) and not args.resume:
        raise SystemExit("%s already has a run: pass --resume (nothing was changed)" % runs)


def state_of(runs):
    """The training's state folder, where the two buttons look for `control.PAUSE`."""
    return os.path.join(runs, "state")

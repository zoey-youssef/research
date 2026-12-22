"""Stage B's three commands: `starts` (cut the start points, on the Mac), `shake` (the shake-down) and `b` (the
12 runs), and the conditions under which `b` may begin. Torch-free, like everything the scheduler's process runs."""

from __future__ import annotations

import os
import shutil
import statistics
import subprocess
import sys

from gthrun import memguard
from gthrun import results as RES

from hold import rule
from scoring import game as G

from . import context, cut, progress, scheduler, settings

STAGE_6 = 6
MAIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
SHAKEDOWN = "shakedown.json"


def run_main(*args):
    return subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", MAIN, *args]).returncode


def schedule(d, wall_fn, beat_fn, **how):
    """One scheduler over the context ``d``, under the memory guard: (it, outcome, exit code, why, the guard's summary)."""
    ctx = context.Context(d)
    log = ctx.log = context.logger(ctx.path("log.txt"))
    caps = memguard.caps("cpu", ram_cap_gb=d["ram_cap_gb"])  # "cpu": the trainers cap the GPU's memory, and asking here would load torch
    log(memguard.describe(caps))
    guard = memguard.MemoryGuard(caps["ram_cap_bytes"], log, device="cpu", grace_s=settings.GUARD_GRACE_S).start()
    try:
        s = scheduler.Scheduler(ctx, guard, wall_fn=wall_fn, beat_fn=beat_fn, **how)
        outcome, code, why = s.run()
    finally:
        guard.stop()
    log("outcome %s (exit %d)" % (outcome, code))
    return s, outcome, code, why, guard.summary()


def make_starts(out, harness_dir, data_dir=None):
    """Cuts the start points from Zoey's recordings, with the harness that trains and the core in ``data_dir`` (default: the 25M
    run's, which made the recordings). `Scheduler.prepare` tries them on the machine and the core that train."""
    from scoring import cores, sets

    w = sets.where()
    if data_dir is not None:
        w.update(core=os.path.join(data_dir, "cores", os.path.basename(w["core"])), system=os.path.join(data_dir, "system"))
    harness = cores.Harness(G.GUNBIRD, {**{k: w[k] for k in ("core", "rom", "system")}, "games": os.path.join(harness_dir, "games")})
    recordings = [{"id": r["id"], "path": r["path"]} for r in _human(w)]
    points = cut.cut(harness, recordings, out, protocol=settings.PROTOCOL, held_places=settings.FULL.held_places)
    print("%d start points from %d wins, %d held out, %d places dropped; the manifest's SHA-256 is %s" % (
        len(points.points), len(points.by), len(points.held_out), points.manifest["dropped"], progress.sha256(os.path.join(out, "starts.json"))))
    return points


def _human(where):
    from hold import pins
    from scoring import sets

    wanted = progress.read_json(pins.RECORDINGS)
    return pins.pinned(sets._recordings(where["human"], "human"), {k: v for k, v in wanted.items() if k.startswith("human-")})


# When stage B may begin.


def may_train(stage_a):
    """Why stage A's result (results.json, `stage_a`) doesn't allow training, or None. It passed; or it asks for one reason
    alone, the rest paid at stops of stage 6, which the user allowed before the run (results.md, "Notes")."""
    if stage_a["outcome"] == rule.PASSED:
        return None
    if stage_a["outcome"] == rule.ASK and stage_a["why"] and all(w.startswith("A4:") for w in stage_a["why"]):
        away = [s for s in stage_a["stops"] if s["rest"] > 0 and s["ended_by"] != "stage clear"]
        if away and all(s["stage"] == STAGE_6 for s in away):
            return None
    return "stage A's outcome is %r (%s)" % (stage_a["outcome"], "; ".join(stage_a["why"]) or "no reason given")


def shaken(found, inputs, starts_sha256):
    """Why the shake-down's result doesn't allow the 12 runs, or None."""
    if not found["passed"]:
        return "the shake-down failed: %s" % "; ".join(found["why"])
    if found["inputs"] != inputs:
        return "the code changed since the shake-down"
    if found["starts_sha256"] != starts_sha256:
        return "the shake-down had other start points"
    return None


# The shake-down's verdict.


def projection_min(*, sps, scale, games, game_s):
    """Stage B's minutes: the pairs train one after another, each as fast as its slower run (``sps``: steps a second);
    the games that a worker beside them doesn't get through are played afterwards by `Scale.burst`."""
    train = scale.pairs * scale.total_steps / sps
    left = max(0.0, games * game_s - train * scale.workers)
    return (train + left / scale.burst) / 60


def games_in(scale):
    return sum(len(settings.games_of(scale, k)) for kinds in settings.snapshots(scale).values() for k in kinds) * scale.pairs * len(settings.ARMS)


def after_critic(ctx):
    """{run: the mean distance scrolled by the full training games that ended while only the critic trained, in as many steps after
    it, and later}: whether the way to the boss is lost when the policy is let go. For a person to look at."""
    out, c = {}, ctx.scale.critic_steps
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        games = [(e["global_step"], e["terms"]["scroll"]) for e in progress.read_jsonl(os.path.join(ctx.run_dir(name), "episodes.jsonl")) if not e["terms"]["late"]]
        out[name] = [{"steps": [a, b], "games": len(g), "distance": statistics.mean(g) if g else None} for a, b in ((0, c), (c, 2 * c), (2 * c, ctx.scale.total_steps)) for g in [[d for s, d in games if a < s <= b]]]
    return out


def first_windows(ctx):
    """{run: {"games", "kills", "waits"}} of the late games in the first windows that ended while only the critic trained: how often
    the starting agent already kills there. For a person to look at before the 12 runs."""
    out = {}
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        t = [e["terms"] for e in progress.read_jsonl(os.path.join(ctx.run_dir(name), "episodes.jsonl")) if e["terms"]["late_level"] == 1 and e["global_step"] <= ctx.scale.critic_steps]
        out[name] = {"games": len(t), "kills": sum(x["first_kill"] for x in t), "waits": sum(x["first_wait"] for x in t)}
    return out


def pace(ctx, full):
    """{run: how far the windows could move in a full run at this rate of late games}. ``needed``: the moves that open every whole
    fight; ``possible``: moves if every window got `settings.KILLS_TO_MOVE` kills, the slowest that still moves."""
    out, needed = {}, sum(progress.read_json(ctx.path("starts-ok.json"))["last"].values())
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        w = progress.read_json(os.path.join(ctx.run_dir(name), "done.json"))["windows"]
        games = sum(g["games"] for g in w["games"].values())
        projected = games * full.total_steps / ctx.scale.total_steps
        out[name] = {"late_games": games, "kills": sum(g["kills"] for g in w["games"].values()), "waits": sum(g["waits"] for g in w["games"].values()), "projected_games": projected, "needed": needed, "possible": projected / full.window_games}
    return out


def critic_seen(ctx):
    """{run: the largest reward and return, and the value loss's median and largest}: what a clear's lump does to the critic."""
    out = {}
    for arm, pair in ctx.runs:
        rows = progress.read_jsonl(os.path.join(ctx.run_dir(settings.run_name(arm, pair)), "curve.jsonl"))
        loss = [r["v_loss"] for r in rows]
        out[settings.run_name(arm, pair)] = {"reward_max": max(r["reward_max"] for r in rows), "return_max": max(r["return_max"] for r in rows), "v_loss": [statistics.median(loss), max(loss)], "clears": sum(r["clear_steps"] for r in rows)}
    return out


def verdict(sched, outcome, why, full=settings.FULL):
    """What the shake-down found: {"passed", "why": [...], ...}."""
    ctx, bad = sched.ctx, []
    if outcome != scheduler.DONE:
        return {"passed": False, "why": ["it ended %s: %s" % (outcome, why)]}
    speeds = {}
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rows = progress.read_jsonl(os.path.join(ctx.run_dir(name), "curve.jsonl"))
        speeds[name] = statistics.median(r["sps_recent"] for r in rows if r["global_step"] > ctx.scale.pull_end)
        if arm == settings.CONTROL and not progress.read_jsonl(os.path.join(ctx.run_dir(name), "resumes.jsonl")):
            bad.append("%s wasn't killed and resumed" % name)
        recorded = [g.get("recording") for g in context.played(ctx, name, ctx.scale.end_steps, "record").values()]
        if ctx.spec.game != "toy" and not all(r and os.path.exists(r) for r in recorded):
            bad.append("%s has no recorded game" % name)
    out = {"full_games": after_critic(ctx), "first_windows": first_windows(ctx), "pace": pace(ctx, full), "critic": critic_seen(ctx), "sps": speeds, "game_s": statistics.mean(sched.game_s) if sched.game_s else None, "gpu_peak_gb": sched.gpu_peak, "starts": progress.read_json(ctx.path("starts-ok.json"))}
    if out["game_s"] is None:
        bad.append("no game was timed: run the shake-down afresh")
    else:
        out["projection_min"] = projection_min(sps=min(speeds.values()), scale=full, games=games_in(full), game_s=out["game_s"])
        if out["projection_min"] > settings.PROJECTION_MOST_MIN:
            bad.append("stage B is projected to take %.1f hours, over %g" % (out["projection_min"] / 60, settings.PROJECTION_MOST_MIN / 60))
    if ctx.d["device"] == "cuda" and (sched.gpu_peak is None or sched.gpu_peak > settings.GPU_STOP_GB):
        bad.append("GPU memory reached %s GB, over %g, or wasn't read" % (sched.gpu_peak, settings.GPU_STOP_GB))
    return {"passed": not bad, "why": bad, **out}


# The commands on TheaterPC.


def context_dict(args, state, scale, budget_min):
    starts = os.path.abspath(args.starts)
    return {
        "scale": scale, "device": args.device, "state": state, "agents": os.path.abspath(args.agents), "agent_sha256": settings.AGENTS, "starts": starts, "starts_sha256": progress.sha256(os.path.join(starts, "starts.json")),
        "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir)),
        "ram_cap_gb": args.ram_cap_gb, "budget_min": budget_min, "silence_s": settings.SILENCE_S, "hooks": {},
    }


def shake(args, exp_dir, runs):
    """The shake-down. Returns the exit code; its result is `SHAKEDOWN` in ``runs``."""
    work = os.path.join(runs, "shake")
    if os.path.exists(work) and not args.resume:
        raise SystemExit("%s exists: pass --resume, or delete it for a new shake-down" % work)
    os.makedirs(work, exist_ok=True)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=not args.resume, exploratory=False).start()
    code = run_main("--device-check", args.device)
    if code:
        raise SystemExit("the checks on %s failed (exit code %d)" % (args.device, code))
    d = context_dict(args, os.path.join(work, "state"), "shake", settings.SHAKEDOWN_MIN)
    s, outcome, code, why, memory = schedule(d, ledger.total_s, ledger.beat)
    ledger.end()
    found = {**verdict(s, outcome, why), "inputs": ledger.records()[0]["prov"]["inputs"], "starts_sha256": d["starts_sha256"], "wall_min": ledger.total_s() / 60, "peak_private_gb": memory["peak_private_bytes"] / 1e9}
    progress.write_json(os.path.join(runs, SHAKEDOWN), found)
    print("shake-down: %s %s" % ("passed" if found["passed"] else "FAILED", found))
    return code or (0 if found["passed"] else settings.SHAKEDOWN_EXIT)


def refuse(args, exp_dir, runs):
    """Everything that must hold before the 12 runs begin; raises SystemExit otherwise."""
    if not args.gates_clear:
        raise SystemExit("--stage b waits for the supervisor's word that every gate is clear (--gates-clear)")
    a = progress.read_json(os.path.join(args.stage_a, "results.json"))
    why = may_train(a["stage_a"])
    found = os.path.join(runs, SHAKEDOWN)
    if why is None and not os.path.exists(found):
        why = "there is no shake-down here (%s)" % found
    if why is None:
        why = shaken(progress.read_json(found), RES.provenance(exp_dir)[2], progress.sha256(os.path.join(args.starts, "starts.json")))
    if why:
        raise SystemExit("stage B may not begin: %s" % why)
    if os.path.exists(os.path.join(runs, "state")) and not args.resume:
        raise SystemExit("%s already has a run: pass --resume (nothing was changed)" % runs)


def copy_stage_a(folder, out):
    for name in ("results.json", "results.md"):
        shutil.copyfile(os.path.join(folder, name), os.path.join(out, "stage-a" + os.path.splitext(name)[1]))

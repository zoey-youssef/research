"""The commands: `measure` (the measure's own test) and `grade` (the trained agents' fixed games) on the Mac, `shake` (the shake-down) and
`train` (the runs) on TheaterPC between them, and what each needs from the one before. Torch-free, like everything the scheduler's process
runs; the two on the Mac load torch through `boss.skill`."""

from __future__ import annotations

import os
import statistics
import subprocess
import sys

from gthrun import memguard
from gthrun import results as RES

from hold import kill

from scoring import stages

from . import context, progress, scheduler, settings

SCORED = ("hold", "scoring", "boss/reward.py", "boss/env.py", "boss/starts.py", "boss/practice.py")
"""What of src/ the scoring's numbers come from."""
_GAMES = ("hold", "scoring", *("boss/%s.py" % n for n in ("context", "env", "jobs", "measures", "model", "practice", "progress", "reward", "settings", "starts", "tasks")))
MEASURED = (*_GAMES, "boss/rules.py", "boss/skill.py")
"""What the fixed games and their verdict before the training come from."""
TRAINED = (*_GAMES, *("boss/%s.py" % n for n in ("learner", "scheduler", "trainer", "trainers")))
"""What the training and the games beside it come from."""
MEASURE, TRAINING = "measure.json", "training.json"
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


# When the training may begin.


def held_back(score, decision=None):
    """The arms that may not train, from the scoring's results.json. ``decision``: the user's own words that let `later+kill`
    train although the scoring didn't pass (`--user-allows-kill`)."""
    if score["scoring"]["outcome"] == kill.PASSED:
        if decision is not None:
            raise SystemExit("the scoring passed: there is nothing for --user-allows-kill to decide")
        return []
    if decision is not None and not decision.strip():
        raise SystemExit("--user-allows-kill needs the user's decision, in words and with its date")
    return [settings.KILL] if decision is None else []


def full_score(result, trees):
    """Why a results.json isn't a full scoring by the code here, or None. ``trees``: `parts_of`'s, of `SCORED`."""
    if "scoring" not in result or result["scoring"].get("smoke"):
        return "the scoring's result is a smoke's, or isn't one"
    if any(c["dirty"] for c in result["commits"]):
        return "the scoring ran on uncommitted code"
    if trees(result["inputs"]["src"]) != trees(None):
        return "the scoring's code (`%s`) isn't the one here" % "`, `".join(SCORED)
    return None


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
        "starts": progress.sha256(os.path.join(d["starts"], "starts.json")), "held back": ", ".join(d["held_back"]) or "none", "the user's decision": d["decision"] or "none",
        **{"agent " + a: progress.sha256(os.path.join(d["agents"], a, "checkpoint.pt")) for a in settings.AGENTS}, **{"agent " + a: progress.sha256(p) for a, p in d["lost"].items() if a == settings.KNOWN_LOST},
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


def phases(scale):
    """[(from, to)] in steps: the critic alone, with the pull, without it. Each trains at a speed of its own."""
    return [(0, scale.critic_steps), (scale.critic_steps, scale.pull_end), (scale.pull_end, scale.stop_steps)]


def speeds(rows, scale):
    """Steps a second in each of the run's `phases`, or None where none was measured."""
    out = []
    for a, b in phases(scale):
        got = [r["sps_recent"] for r in rows if a < r["global_step"] <= b]
        out.append(statistics.median(got) if got else None)
    return out


def projection_min(sps, scale, runs):
    """The minutes that ``runs`` runs take, `settings.TOGETHER` at a time, at the slower run's speed in each phase. ``sps``: `speeds` of each run."""
    each = sum((b - a) / min(s[k] for s in sps) for k, (a, b) in enumerate(phases(scale))) / 60
    return each * -(-runs // settings.TOGETHER)


def verdict(sched, outcome, why, full=settings.FULL):
    """What the shake-down found: {"passed", "why": [...], ...}."""
    ctx, bad = sched.ctx, []
    if outcome != scheduler.DONE:
        return {"passed": False, "why": ["it ended %s: %s" % (outcome, why)]}
    sps, moves, first = {}, {}, settings.run_name(*ctx.runs[0])
    if not progress.read_jsonl(os.path.join(ctx.run_dir(first), "resumes.jsonl")):
        bad.append("%s wasn't killed and resumed" % first)
    for r in ctx.runs:
        name = settings.run_name(*r)
        rd = ctx.run_dir(name)
        rows, episodes = (progress.read_jsonl(os.path.join(rd, f)) for f in ("curve.jsonl", "episodes.jsonl"))
        sps[name], moves[name] = speeds(rows, ctx.scale), progress.read_json(os.path.join(rd, "done.json"))["windows"]["moves"]
        if any(any(x["levels"]) for x in rows if x["global_step"] <= ctx.scale.critic_steps) or any(e["terms"]["late_open"] for e in episodes if e["global_step"] <= ctx.scale.critic_steps):
            bad.append("%s: practice moved back before the policy trained" % name)
        if not any(e["terms"]["late_open"] for e in episodes):
            bad.append("%s: no practice game counted after the release" % name)
        if not any(x["pull_share"] > 0 for x in rows):
            bad.append("%s: no step was pulled" % name)
        times = [x for x in progress.read_jsonl(os.path.join(rd, "times.jsonl")) if x.get("kind") == "iteration"]
        if not times or ctx.d["device"] == "cuda" and not any(x.get("gpu") for x in times):
            bad.append("%s: its time log is missing, or has no GPU times" % name)
        recorded = [g.get("recording") for g in context.played(ctx, name, "final").values()]
        if ctx.spec.game != "toy" and not all(g and os.path.exists(g) for g in recorded):
            bad.append("%s has a full game without its recording" % name)
    out = {"sps": sps, "moves": moves, "game_s": {k: statistics.mean(v) for k, v in sched.game_s.items()}, "gpu_peak_gb": sched.gpu_peak, "starts": progress.read_json(ctx.path("starts-ok.json"))}
    if any(x is None for s in sps.values() for x in s):
        bad.append("a phase has no speed: %s" % sps)
    else:
        out["projection_min"] = projection_min(list(sps.values()), full, len(settings.runs(full, tuple(ctx.d["held_back"]))))
        if out["projection_min"] > settings.PROJECTION_MOST_MIN:
            bad.append("the runs are projected to take %.0f minutes, over %g" % (out["projection_min"], settings.PROJECTION_MOST_MIN))
    if ctx.d["device"] == "cuda" and (sched.gpu_peak is None or sched.gpu_peak > settings.GPU_STOP_GB):
        bad.append("GPU memory reached %s GB, over %g, or wasn't read" % (sched.gpu_peak, settings.GPU_STOP_GB))
    return {"passed": not bad, "why": bad, **out}


# The commands.


def lost_files(folder):
    """{agent of the stopped run: its snapshot} in ``folder``."""
    return {a: os.path.join(os.path.abspath(folder), a + ".pt") for a in settings.LOST}


def context_dict(args, state, scale, budget_min, held=(), decision=None):
    """`context.Context`'s dict. ``--agents`` and ``--lost`` are None where nothing of them plays."""
    starts = os.path.abspath(args.starts)
    return {
        "scale": scale, "device": args.device, "state": state, "agents": args.agents and os.path.abspath(args.agents), "agent_sha256": settings.AGENTS, "lost": lost_files(args.lost) if args.lost else {}, "lost_sha256": settings.LOST, "untrained_digest": settings.UNTRAINED_DIGEST, "held_back": list(held), "decision": decision,
        "starts": starts, "starts_sha256": settings.STARTS_SHA256, "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=os.path.abspath(args.data_dir), rom_dir=os.path.abspath(args.rom_dir)),
        "ram_cap_gb": args.ram_cap_gb, "budget_min": budget_min, "silence_s": settings.SILENCE_S, "hooks": {},
    }


def read_score(args, exp_dir):
    """The scoring's results.json; raises SystemExit unless it is a full one of the code here."""
    path = os.path.join(args.score, "results.json")
    if not os.path.exists(path):
        raise SystemExit("the training may not begin: there is no scoring at %s" % path)
    score = progress.read_json(path)
    why = full_score(score, parts_of(exp_dir, SCORED))
    if why:
        raise SystemExit("the training may not begin: %s" % why)
    return score


def other_code(result, exp_dir, parts):
    """Why a stage's result comes from other code than is here, or None."""
    if result["dirty"]:
        return "it ran on uncommitted code"
    trees, (*_, here, _) = parts_of(exp_dir, parts), RES.provenance(exp_dir)
    if trees(result["inputs"]["src"]) != trees(None):
        return "its code isn't the one here (one of `%s`)" % "`, `".join(parts)
    if result["inputs"].get("lib") != here.get("lib"):
        return "lib/ has changed since then"
    return None


def read_measure(folder, exp_dir):
    """The measure's test; raises SystemExit unless it ran in full on the code here and the measure can tell skill from none."""
    path = os.path.join(folder, MEASURE)
    if not os.path.exists(path):
        raise SystemExit("this may not begin: the measure hasn't been tested (%s)" % path)
    found = progress.read_json(path)
    full = settings.FULL
    why = "it was a small one" if (found["levels"], found["each"]) != (list(full.fixed_levels), full.fixed_each) else "it is blind: %s" % found["blind"] if found["blind"] else other_code(found, exp_dir, MEASURED)
    if why:
        raise SystemExit("this may not begin: the measure's test doesn't count: %s" % why)
    return found


def clean(exp_dir):
    """Raises SystemExit on uncommitted changes, before a stage makes its folder: one without a ledger can neither be resumed nor begun."""
    _, dirty, _, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("this may not begin: there are uncommitted changes (nothing was made): %s" % "; ".join(lines[:5]))


def measure(args, exp_dir, runs, harness, scale="full"):
    """`--stage measure`, on the Mac: the exit code; its result is `MEASURE` in runs/<id>/skill/. ``scale``: the trial's."""
    from . import skill

    work = os.path.join(runs, "skill")
    if os.path.exists(work) and not args.resume:
        raise SystemExit("%s exists: pass --resume (nothing was changed)" % work)
    clean(exp_dir)
    os.makedirs(work, exist_ok=True)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=not args.resume, exploratory=False).start()
    d = context_dict(args, work, scale, settings.MEASURE_MIN)
    now, seen = machine(d, harness), os.path.join(work, "machine.json")
    why = other_machine(progress.read_json(seen), now) if os.path.exists(seen) else None
    if why:
        raise SystemExit("this test can't go on: %s" % why)
    progress.write_json(seen, now)
    ctx, watchdog = context.Context(d), stages.Watchdog(work, spent=ledger.total_s, limit_s=settings.WALL_LIMIT * 60 * settings.MEASURE_MIN)
    log = context.logger(ctx.path("log.txt"))
    watchdog.before_start()
    try:
        found = skill.before(ctx, watchdog=watchdog, beat=ledger.beat, log=log)
    except skill.Stop as e:
        log("stopped: %s" % e)
        return e.code
    finally:
        ledger.end()
    prov = ledger.records()[0]["prov"]
    progress.write_json(ctx.path(MEASURE), {**found, "inputs": prov["inputs"], "dirty": prov["dirty"], "machine": now, "wall_min": ledger.total_s() / 60, "peak_gb": watchdog.peak})
    log("the measure's test: %s; %s" % (found["kills"], "BLIND: %s" % found["blind"] if found["blind"] else "it tells skill from none"))
    return settings.BLIND_EXIT if found["blind"] else 0


SKIP = ("checkpoint.pt", "recordings", "evaluator", "hooks")
"""What of the training's state folder `grade` doesn't need: the learners' own states, and what only this machine reads."""


def files_of(state):
    """{path in ``state``, with /: its SHA-256} of what `grade` reads."""
    out = {}
    for at, dirs, files in os.walk(state):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            if f not in SKIP and not f.endswith((".tmp", ".part")):
                path = os.path.join(at, f)
                out[os.path.relpath(path, state).replace(os.sep, "/")] = progress.sha256(path)
    return out


def pack(ctx, *, prov, env, invocations, checks, harness, out):
    """`TRAINING` in ``out``, beside the state folder: what `grade` on the Mac must know of the training, and every file's hash."""
    progress.write_json(os.path.join(out, TRAINING), {
        "scale": ctx.d["scale"], "inputs": prov["inputs"], "dirty": prov["dirty"], "sha": prov["sha"], "harness": harness, "device": ctx.d["device"], "held_back": ctx.d["held_back"], "decision": ctx.d["decision"], "env": env, "invocations": invocations, "checks": checks, "files": files_of(ctx.state),
    })


def read_training(folder, scale="full"):
    """`pack`'s, once every file of the copied state folder is there as it was; raises SystemExit otherwise."""
    found = progress.read_json(os.path.join(folder, TRAINING))
    if found["scale"] != scale:
        raise SystemExit("%s is a training at the scale %r" % (folder, found["scale"]))
    state = os.path.join(folder, "state")
    bad = [f for f, sha in found["files"].items() if not os.path.exists(os.path.join(state, *f.split("/"))) or progress.sha256(os.path.join(state, *f.split("/"))) != sha]
    if bad or not found["files"]:
        raise SystemExit("%d files of the training aren't here as they were written: %s" % (len(bad), bad[:5]))
    return found


def before_grading(args, exp_dir, runs, harness):
    """(the measure's test, the training's `TRAINING`); raises SystemExit unless both, and the scoring, fit the code and the machine here."""
    if RES.provenance(exp_dir)[1]:
        raise SystemExit("the grading may not begin: there are uncommitted changes. An earlier grading's own files (scoring.json, scoring.md, training-games.csv) count: commit them or move them away")
    read_score(args, exp_dir)
    work = os.path.join(runs, "skill")
    found, trained = read_measure(work, exp_dir), read_training(args.trained)
    why = other_code(trained, exp_dir, TRAINED) or other_machine(found["machine"], machine(context_dict(args, work, "full", 0), harness))
    if why:
        raise SystemExit("the grading may not begin: %s" % why)
    return found, trained


def grade(args, runs, trained, *, spent, beat, scale="full"):
    """The trained agents' fixed games: (the context over the training's copied state, `skill.after`'s)."""
    from . import skill

    work = os.path.join(runs, "skill")
    ctx = context.Context(context_dict(args, work, scale, settings.GRADE_MIN))
    of = context.Context(context_dict(args, os.path.join(os.path.abspath(args.trained), "state"), trained["scale"], 0, trained["held_back"], trained["decision"]))
    watchdog = stages.Watchdog(work, spent=spent, limit_s=settings.WALL_LIMIT * 60 * settings.GRADE_MIN)
    watchdog.before_start()
    return of, skill.after(ctx, of, watchdog=watchdog, beat=beat, log=context.logger(ctx.path("log.txt")))


def shake(args, exp_dir, runs, harness):
    """The shake-down. Returns the exit code; its result is `SHAKEDOWN` in ``runs``."""
    held = held_back(read_score(args, exp_dir), args.user_allows_kill)
    read_measure(args.measure, exp_dir)
    work = os.path.join(runs, "shake")
    if os.path.exists(work) and not args.resume:
        raise SystemExit("%s exists: pass --resume, or delete it for a new shake-down" % work)
    clean(exp_dir)
    os.makedirs(work, exist_ok=True)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=not args.resume, exploratory=False).start()
    code = run_main("--device-check", args.device)
    if code:
        raise SystemExit("the checks on %s failed (exit code %d)" % (args.device, code))
    d = context_dict(args, os.path.join(work, "state"), "shake", settings.SHAKEDOWN_MIN, held, args.user_allows_kill)
    now, seen = machine(d, harness), os.path.join(work, "machine.json")
    why = other_machine(progress.read_json(seen), now) if os.path.exists(seen) else None
    if why:
        raise SystemExit("this shake-down can't go on: %s" % why)
    progress.write_json(seen, now)
    s, outcome, code, why, memory = schedule(d, ledger.total_s, ledger.beat)
    ledger.end()
    found = {**verdict(s, outcome, why), "inputs": ledger.records()[0]["prov"]["inputs"], "machine": now, "wall_min": ledger.total_s() / 60, "peak_private_gb": memory["peak_private_bytes"] / 1e9}
    progress.write_json(os.path.join(runs, SHAKEDOWN), found)
    print("shake-down: %s %s" % ("passed" if found["passed"] else "FAILED", found))
    return code or (0 if found["passed"] else settings.SHAKEDOWN_EXIT)


def refuse(args, exp_dir, runs, harness):
    """Everything that must hold before the runs begin, and again at every resume; raises SystemExit otherwise. Returns the
    arms that may not train."""
    if not args.gates_clear:
        raise SystemExit("--stage train waits for the supervisor's word that every gate is clear (--gates-clear)")
    _, dirty, inputs, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("the training may not begin: there are uncommitted changes: %s" % "; ".join(lines[:5]))
    held, found = held_back(read_score(args, exp_dir), args.user_allows_kill), os.path.join(runs, SHAKEDOWN)
    read_measure(args.measure, exp_dir)
    why = "there is no shake-down here (%s)" % found if not os.path.exists(found) else shaken(progress.read_json(found), inputs, machine(context_dict(args, "", "full", 0, held, args.user_allows_kill), harness))
    if why:
        raise SystemExit("the training may not begin: %s" % why)
    if os.path.exists(os.path.join(runs, "state")) and not args.resume:
        raise SystemExit("%s already has a run: pass --resume (nothing was changed)" % runs)
    return held

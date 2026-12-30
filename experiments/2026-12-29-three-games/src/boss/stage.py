"""What `--stage measure` (the speed test) and `--stage train` (the runs) do on TheaterPC. Torch-free, like everything the scheduler's process runs. From 2026-12-24-long-run."""

from __future__ import annotations

import glob
import os
import subprocess
import sys
import time

import psutil
from gthrun import memguard, pcuse
from gthrun import results as RES

from scoring import game as G

from . import alone, begin, context, progress, scheduler, settings, shared, teaching

MAIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
MEASURED = "measured.json"
"""The speed test's result."""
HOLDER = "scheduler.json"
"""In the state folder: the scheduler that works there."""


def run_main(*args, timeout=None):
    """The exit code, or None when it took longer than ``timeout`` seconds: then it is ended, with all it started."""
    p = subprocess.Popen([sys.executable, "-I", "-B", "-u", "-X", "utf8", MAIN, *args])
    try:
        return p.wait(timeout)
    except subprocess.TimeoutExpired:
        for x in [*psutil.Process(p.pid).children(recursive=True), p]:
            try:
                x.kill()
            except psutil.Error:
                pass
        p.wait()
        return None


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


WATCHER_S = 300.0
"""After a restart of the PC its watcher may begin later than the training's job: a resume waits so long for its first report."""


def heard(device, wait_s=0.0):
    """The state that the PC's watcher reports. Raises SystemExit when there is no usable report within ``wait_s``: the automatic pause would be off."""
    end = time.time() + wait_s
    while True:
        state, _, why = pcuse.report(pcuse.STATUS)
        if state or device != "cuda":
            return state, why
        if time.time() >= end:
            raise SystemExit("nothing may go to the card: the PC's watcher gives no usable report (%s), so the runs wouldn't leave when the PC is used" % why)
        time.sleep(min(5.0, max(0.0, end - time.time())))


def machine(d, harness):
    """What a run stands on besides the committed code: {name: its hash}. ``harness``: `main.harness_commit`'s."""
    data, spec, games = d["spec"]["data_dir"], d["spec"], [G.GAMES[g] for g in d.get("games") or [d["spec"]["game"]]]
    files = [os.path.join(at, f) for at, _, fs in os.walk(data) for f in fs]  # the cores and their system files
    for about in games:
        if not any(about.core in os.path.basename(p) for p in files):
            raise SystemExit("%s has no %s core" % (data, about.core))
    return {
        **{"data " + os.path.relpath(p, data).replace(os.sep, "/"): progress.sha256(p) for p in files}, **{"rom of " + a.name: progress.sha256(os.path.join(spec["rom_dir"], a.rom)) for a in games}, "harness": harness["sha"] + (" with changes" if harness["dirty"] else ""), **teaching.hashes((d.get("teach") or {"files": {}})["files"]), **(begin.hashes(d["began"]["state"], settings.SCALES[d["scale"]], d["began"]["mark"]) if d.get("began") else {}),
    }


def other_machine(was, now):
    """Why ``now`` isn't what the speed test, or the run before a resume, stood on, or None."""
    differ = sorted(k for k in {*was, *now} if was.get(k) != now.get(k))
    return "changed since then: %s" % ", ".join(differ) if differ else None


def measured(found, inputs, now):
    """Why the speed test's result doesn't allow the runs, or None. ``now``: `machine`'s."""
    if not found["passed"]:
        return "the speed test failed: %s" % "; ".join(found["why"])
    if found["inputs"] != inputs:
        return "the code changed since the speed test"
    why = other_machine(found["machine"], now)
    return "the speed test had something else: %s" % why if why else None


# The speed test's verdict.


def side_by_side(ctx, names, looks):
    """What two runs did while both trained: {"decisions_per_s", "frames_per_s" (both runs together), "seconds", "gpu_gb", "ram_gb" (the peaks then)}, or None. It begins with the first iteration that
    both have logged after their last start, less one, and ends when the first is done. ``looks``: the rows of memory.jsonl."""
    rows = {}
    for n in names:
        all_rows = progress.read_jsonl(os.path.join(ctx.run_dir(n), "curve.jsonl"))
        resumes = os.path.join(ctx.run_dir(n), "resumes.jsonl")
        since = progress.read_jsonl(resumes)[-1]["iteration"] if os.path.exists(resumes) else 0
        rows[n] = [r for r in all_rows if r["iteration"] > since + 1]
    if not all(rows.values()):
        return None
    begin, end = max(r[0]["t"] for r in rows.values()), min(r[-1]["t"] for r in rows.values())
    if end - begin < 1e-3:
        return None
    decisions = frames = 0.0
    for r in rows.values():
        inside = [x for x in r if begin <= x["t"] <= end]
        if len(inside) < 2:
            return None
        took = inside[-1]["t"] - inside[0]["t"]
        decisions += (inside[-1]["global_step"] - inside[0]["global_step"]) / took
        frames += (inside[-1]["frames"] - inside[0]["frames"]) / took
    then = [x for x in looks if begin <= x["t"] <= end]
    peak = lambda k: max((x[k] for x in then if x[k] is not None), default=None)  # noqa: E731
    return {"decisions_per_s": round(decisions, 1), "frames_per_s": round(frames, 1), "seconds": round(end - begin, 1), "gpu_gb": peak("gpu_gb"), "ram_gb": peak("private_gb")}


def uncounted(about, feed):
    """[what the training of a game should have paid or logged by now and didn't], of the rows of a run's feed.jsonl: the pay and the memory's reading, seen in the training itself."""
    count = lambda which: sum(v for r in feed for k, v in r["counted"].items() if k == which or which.endswith(":") and k.startswith(which))  # noqa: E731
    wanted = ["scroll", "scored-steps", "lost", "over", *(["scroll_again"] if about.set_back else []), *(["weapon_frames:"] if "weapon" in about.columns else [])]
    return [k for k in wanted if not count(k)] + [k for k in ("truth", *(["truth_covered"] if about.set_back else [])) if not sum(r[k][0] for r in feed)]


def update_ms(times):
    """{part: ms of an iteration on the card} of the lines of times.jsonl that have them: the update, each game's gradient and the step in it, the measuring, spread over all iterations, and the teachers' work. {} without."""
    lines = [x for x in times if x.get("gpu") and x.get("update_parts")]
    mean = lambda f: round(1e3 * sum(map(f, lines)) / len(lines), 2)  # noqa: E731
    return {"iteration": mean(lambda x: x["wall_s"]), "update": mean(lambda x: x["gpu"]["update"]), **{k: mean(lambda x, k=k: x["update_parts"][k]) for k in lines[0]["update_parts"]}, "measuring": mean(lambda x: x["gpu"].get("measuring", 0.0)), "teachers": mean(lambda x: x["gpu"].get("teachers", 0.0))} if lines else {}


def verdict(sched, outcome, why, dies=None):
    """What the speed test found: {"passed", "why": [...], "arms": {arm: `side_by_side`'s, and "hours": of a pair to the scale's end}, ...}. The numbers are there even when it failed. ``dies``: the run
    whose trainer was killed, which must have gone on from its checkpoint."""
    ctx, bad, arms = sched.ctx, [], {}
    if outcome != scheduler.DONE:
        bad.append("it ended %s: %s" % (outcome, why))
    looks = ctx.path("memory.jsonl")
    looks = progress.read_jsonl(looks) if os.path.exists(looks) else []
    start, new = ctx.scale.start, lambda rows, per: [r for r in rows if r["iteration"] * per > ctx.scale.start]  # what came with a stored state isn't this test's
    for arm in dict.fromkeys(a for a, _ in ctx.runs.values()):
        names = [n for n, (a, _) in ctx.runs.items() if a == arm]
        got = side_by_side(ctx, names, looks) if all(os.path.exists(os.path.join(ctx.run_dir(n), "curve.jsonl")) for n in names) else None
        if got is None:
            bad.append("the runs of %s didn't train side by side" % arm)
            continue
        peaks = [r["gpu_peak_bytes"] for n in names for r in new(progress.read_jsonl(os.path.join(ctx.run_dir(n), "curve.jsonl")), ctx.scale.frames(settings.ARMS[arm]))]
        arms[arm] = {**got, "update_ms": update_ms([x for n in names for x in progress.read_jsonl(os.path.join(ctx.run_dir(n), "times.jsonl")) if x.get("kind") == "iteration"]), "hours": round(len(settings.FULL.runs) * (settings.FULL.ends_at - settings.FULL.start) / got["frames_per_s"] / 3600, 2), "gpu_of_one_gb": max(peaks) / 1e9 if all(peaks) else None}
    for name, (arm, _) in ctx.runs.items():
        rd = ctx.run_dir(name)
        read = lambda f, rd=rd: progress.read_jsonl(os.path.join(rd, f)) if os.path.exists(os.path.join(rd, f)) else []  # noqa: E731
        if sched.halted(name) or not sched.finished(name):
            bad.append("%s didn't get to its end" % name)
            continue
        per = ctx.scale.frames(settings.ARMS[arm])
        its = -(-ctx.scale.ends_at // per)
        if [x["iteration"] for x in read("curve.jsonl")] != list(range(1, its + 1)):
            bad.append("%s: its curve has a gap or a repeat" % name)
        mark = settings.mark_name(ctx.scale.ends_at)
        if not context.sidecar(rd, mark) or not os.path.exists(os.path.join(rd, "kept", mark + ".pt")):
            bad.append("%s: its snapshot or its kept checkpoint is missing" % name)
        times = [x for x in read("times.jsonl") if x.get("kind") == "iteration"]
        if not times or ctx.d["device"] == "cuda" and not any(x.get("gpu") for x in times):
            bad.append("%s: its time log is missing, or has no GPU times" % name)
        if ctx.d["device"] == "cuda" and len(ctx.specs) > 1 and not any(x.get("update_parts") for x in times):
            bad.append("%s: its time log lacks each game's gradient" % name)
        if ctx.d["device"] == "cuda" and ctx.d.get("teach") and not all((x.get("gpu") or {}).get("teachers") for x in times[:-1] if x.get("gpu")):
            bad.append("%s: its time log lacks the teachers' work" % name)
        for spec in ctx.specs:
            unseen = uncounted(spec.about, progress.of_game(new(read("feed.jsonl"), per), spec.game))
            if unseen:
                bad.append("%s: never counted in %s while it trained: %s" % (name, spec.game, ", ".join(unseen)))
        resumes = [(x["cause"], x["exact"]) for x in read("resumes.jsonl")]
        if start and resumes[:1] != [("stored", True)]:
            bad.append("%s didn't begin with the stored state as it was: %s" % (name, resumes))
        if name == dies and resumes[bool(start) :] != [("kill", True)]:
            bad.append("%s was killed, and didn't go on from its checkpoint as it was: %s" % (name, resumes))
    if ctx.d["device"] == "cuda" and (sched.gpu_peak is None or sched.gpu_peak > settings.GPU_STOP_GB):
        bad.append("GPU memory reached %s GB, over %g, or wasn't read" % (sched.gpu_peak, settings.GPU_STOP_GB))
    return {"passed": not bad, "why": bad, "arms": arms, "gpu_peak_gb": sched.gpu_peak}


# The commands.


def context_dict(args, state, scale, deadline=None, files=None):
    """`context.Context`'s dict. ``files``: `teaching.choose`'s."""
    full = lambda p: p and os.path.abspath(p)  # noqa: E731
    return {"scale": scale, "device": args.device, "state": state, "games": list(settings.GAMES), "spec": dict(game=settings.GAMES[0], protocol=settings.PROTOCOL, data_dir=full(args.data_dir), rom_dir=full(args.rom_dir)), "ram_cap_gb": args.ram_cap_gb, "silence_s": settings.SILENCE_S, "deadline": deadline, "pc": {"path": pcuse.STATUS} if args.device == "cuda" else None, "teach": files and {"files": files, "weight": teaching.WEIGHT, "floor": teaching.FLOOR, "under": teaching.UNDER}, "stops": shared.STOPS, "hooks": {}}


def teachers(args, runs):
    """The plan's rule on the folders given: `teaching.choose`'s. A folder that isn't there is refused, as a misspelt one would quietly mean the other mark: "none" says that there is none."""
    for folder in (args.teach_gunbird, args.teach_gunhed, args.teach_batsugun, args.teach_batsugun_else):
        if folder != "none" and not os.path.isdir(folder):
            raise SystemExit("no folder %s: pass \"none\" if there are no such agents" % folder)
    if (args.teach_batsugun == "none") == (args.teach_batsugun_else == "none"):  # with both, one bad file of the pair that was asked for would quietly bring the other pair
        raise SystemExit("Batsugun's teachers are either its 80M or its 40M agents: name one folder, and \"none\" for the other")
    of = lambda folder: None if folder == "none" else folder  # noqa: E731
    return teaching.choose({"gunbird": {"80M": of(args.teach_gunbird)}, "gunhed": {"80M": of(args.teach_gunhed)}, "batsugunsp": {"80M": of(args.teach_batsugun), "40M": of(args.teach_batsugun_else)}}, runs)


def same_teachers(files):
    """Raises SystemExit unless the teachers are the plan's, file for file (`shared.TEACHERS`)."""
    got = {run: {game: x["sha256"] for game, x in games.items()} for run, games in files.items()}
    if {r: set(g) for r, g in got.items()} != {r: set(g) for r, g in shared.TEACHERS.items()} or any(sha not in shared.TEACHERS[r][g] for r, games in got.items() for g, sha in games.items()):
        raise SystemExit("these aren't the plan's teachers: %s, not %s" % (got, shared.TEACHERS))


def clean(exp_dir):
    """Raises SystemExit on uncommitted changes, before a stage makes its folder: one without a ledger can neither be resumed nor begun."""
    _, dirty, _, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("this may not begin: there are uncommitted changes (nothing was made): %s" % "; ".join(lines[:5]))


DIES = 12
"""In the speed test the first run's trainer is killed at this iteration, two past its first checkpoint: it must go on from there on the card. Early: the other run goes on meanwhile, and enough must be left of
it to train side by side."""


def measure(args, exp_dir, runs, harness, began):
    """The speed test: the checks on the card, then each arm's pair side by side for `settings.MEASURE`'s iterations. It ends `settings.MEASURE_MIN` minutes after ``began``, with what it has. Its
    result is `MEASURED` in ``runs``, which `--stage train` asks for. Returns the exit code."""
    work = os.path.join(runs, "measure-%s" % time.strftime("%Y%m%dT%H%M%S"))
    state, why = heard(args.device)
    clean(exp_dir)
    live = pauses(runs, RES.provenance(exp_dir)[2]) if args.device == "cuda" else None
    if args.device == "cuda" and state == pcuse.BUSY:
        raise SystemExit("the speed test may not begin: the PC is in use (%s)" % why)
    dies = settings.MEASURE.names[0]
    files = teachers(args, settings.MEASURE.names)
    print("teachers: %s" % ", ".join("%s %s at %s" % (run, game, x["mark"]) for run, games in files.items() for game, x in games.items()), flush=True)
    same_teachers(files)
    os.makedirs(work)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=True, exploratory=False).start()
    code = run_main("--device-check", args.device, timeout=settings.DEVICE_CHECK_S)
    slow = [] if code is not None else ["the checks on %s took over %.0f s" % (args.device, settings.DEVICE_CHECK_S)]
    if code:
        raise SystemExit("the checks on %s failed (exit code %d)" % (args.device, code))
    d = {**context_dict(args, os.path.join(work, "state"), "measure", began + 60 * settings.MEASURE_MIN - scheduler.LEAVE_S, files), "hooks": {"%s-die-%d" % (dies, DIES): 1}}
    now = machine(d, harness)
    s, outcome, code, why, memory = schedule(d, ledger.beat)
    ledger.end()
    found = verdict(s, outcome, why, dies)
    slow += roomless(memory["peak_private_bytes"] / 1e9, args.ram_cap_gb)
    found.update(passed=found["passed"] and not slow, why=slow + found["why"])
    found = {**found, "inputs": ledger.records()[0]["prov"]["inputs"], "machine": now, "live_pause_test": live, "teachers": files, "minutes": round((time.time() - began) / 60, 1), "peak_private_gb": memory["peak_private_bytes"] / 1e9}
    progress.write_json(os.path.join(runs, MEASURED), found)
    print("speed test: %s" % ("passed" if found["passed"] else "FAILED: %s" % "; ".join(found["why"])))
    for arm, x in found["arms"].items():
        print("  that is %.0f%% of the speed that the plan expects: %s" % (100 * x["decisions_per_s"] / settings.EXPECTED, "too slow: the training doesn't start" if too_slow(found) else "fast enough"))
        print("  %s, two runs together: %.0f decisions/s, %.0f frames/s, %.1f h for the training; card %s GB, RAM %s GB" % (arm, x["decisions_per_s"], x["frames_per_s"], x["hours"], x["gpu_gb"], x["ram_gb"]))
        if x["update_ms"]:
            print("  an iteration of one run, ms: %s" % ", ".join("%s %.1f" % kv for kv in x["update_ms"].items()))
    print("  it took %.1f min; peaks: card %s GB, RAM %.1f GB" % (found["minutes"], found["gpu_peak_gb"], found["peak_private_gb"]))
    return code or (0 if found["passed"] and not too_slow(found) else settings.MEASURE_EXIT)


MEMORY, PASSED = "memory.json", "passed-%s.json"
"""The memory test's result; and what `main.py` writes in the runs' folder when the smoke or the checks on the real games pass on committed code (`passed`)."""


def hashes_of(files):
    """{run: {game: the SHA-256 of its teacher}} of `teaching.choose`'s ``files``."""
    return {run: {game: x["sha256"] for game, x in games.items()} for run, games in files.items()}


def passed(runs, what, before, after):
    """Notes that ``what`` ("smoke" or "look") passed. ``before``, ``after``: `RES.provenance` at its start and its end: nothing is noted of code that wasn't committed or that changed meanwhile."""
    if before[1] or before[2] != after[2]:
        return print("%s passed, but not on one committed state of the code: no training may rest on it" % what)
    progress.write_json(os.path.join(runs, PASSED % what), {"t": time.time(), "commit": before[0], "inputs": before[2]})


def unproven(runs, inputs, teachers):
    """[what still stands between this code and the training]: the smoke and the checks on the real games, passed on this very code, on whatever machine; and a memory test of it, with these teachers (`hashes_of`),
    that fits at the training's own number of pictures."""
    out = []
    for what in ("smoke", "look"):
        path = os.path.join(runs, PASSED % what)
        if not os.path.exists(path):
            out.append("%s is missing: --%s hasn't passed" % (PASSED % what, "smoke" if what == "smoke" else "stage look"))
        elif progress.read_json(path)["inputs"] != inputs:
            out.append("%s is of other code" % (PASSED % what))
    path = os.path.join(runs, MEMORY)
    got = progress.read_json(path) if os.path.exists(path) else None
    if got is None:
        out.append("there is no memory test here")
    elif got["inputs"] != inputs or got["teachers"] != teachers:
        out.append("the memory test had other code or other teachers")
    else:
        out += ["the memory test: %s" % w for w in got["parts"]["memory"]["fits"]]
    return out


def roomless(peak_gb, cap_gb):
    """[why the RAM is too near its cap for a night, if it is]."""
    most = cap_gb - settings.RAM_ROOM_GB
    return ["RAM: %.1f GB, over %.1f: the cap is %g, and %g stay free" % (peak_gb, most, cap_gb, settings.RAM_ROOM_GB)] if peak_gb > most else []


def split(tree):
    """{"trainers", "emulators"}: the private GB of the processes right under this one, and of those further down. ``tree``: this process, a `psutil.Process`."""
    out = {"trainers": 0.0, "emulators": 0.0}
    for child in tree.children():
        for kind, those in (("trainers", [child]), ("emulators", child.children(recursive=True))):
            for p in those:
                try:
                    out[kind] += memguard.private_bytes(p) / 1e9
                except (psutil.Error, OSError):  # it has just ended
                    pass
    return out


def fits(found):
    """Why a part of the memory test says that the training doesn't fit, []: it does. ``found``: {"outcome", "why", "gpu_peak_gb", "private_peak_gb", "arms"}."""
    bad = [] if found["outcome"] == scheduler.DONE else ["it ended %s: %s" % (found["outcome"], found["why"])]
    if found["gpu_peak_gb"] is None or found["gpu_peak_gb"] > settings.GPU_STOP_GB:
        bad.append("the card: %s GB, the limit is %g" % (found["gpu_peak_gb"], settings.GPU_STOP_GB))
    bad += roomless(found["private_peak_gb"], found["ram_cap_gb"])
    if not found["arms"]:
        bad.append("the runs didn't train side by side")
    return bad


def side_by_sides(dicts, beat_fn, **how):
    """The memory test's parts, {scale: `fits`'s argument, with its answer}, of ``dicts``, [`context_dict`'s]. It ends when somebody comes to the PC."""
    parts = {}
    for d in dicts:
        began = time.time()
        by, me = {"trainers": 0.0, "emulators": 0.0}, psutil.Process()

        def beat(by=by):
            for k, v in split(me).items():
                by[k] = max(by[k], v)
            beat_fn()

        s, outcome, _, why, peaks = schedule(d, beat, **how)
        found, scale = verdict(s, outcome, why), s.ctx.scale
        x = {"outcome": outcome, "why": why, "gpu_peak_gb": found["gpu_peak_gb"], "private_peak_gb": peaks["peak_private_bytes"] / 1e9, "private_by_gb": by, "ram_cap_gb": d["ram_cap_gb"], "arms": found["arms"], "seen": found["why"], "minutes": round((time.time() - began) / 60, 1)}
        parts[d["scale"]] = {**x, "fits": fits(x)}
        print("%s, %d pictures at once: %s; card %s GB, RAM %.1f GB (trainers %.1f, emulators %.1f), %s decisions/s, %.1f min" % (d["scale"], min(scale.part, scale.batch(settings.FOUR) // len(d["games"])), "; ".join(fits(x)) or "fits", x["gpu_peak_gb"], x["private_peak_gb"], by["trainers"], by["emulators"], [a["decisions_per_s"] for a in x["arms"].values()], x["minutes"]), flush=True)
        if outcome == pcuse.REASON:
            break
    return parts


def memory(args, exp_dir, runs):
    """`--stage memory`: the card, the RAM and the speed of the pair with all emulators on the real games, for `settings.MEMORY`'s iterations, as the training does it and with 128 pictures at once.
    `--stage train` asks for its first part's result, at the training's own number of pictures; the second only says whether the way out would fit. Returns the exit code, by the first part."""
    work = os.path.join(runs, "memory-%s" % time.strftime("%Y%m%dT%H%M%S"))
    clean(exp_dir)
    state, why = heard(args.device)
    if args.device == "cuda" and state != pcuse.IDLE:
        raise SystemExit("the memory test may not begin: the PC is in use (%s)" % why)
    files = teachers(args, settings.MEMORY.names)
    same_teachers(files)
    os.makedirs(work)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=True, exploratory=False).start()
    dicts = (context_dict(args, os.path.join(work, scale), scale, time.time() + 60 * settings.MEMORY_MIN, files) for scale in ("memory", "memory-128"))  # made when its turn comes: the deadline is its own
    parts = side_by_sides(dicts, ledger.beat)
    ledger.end()
    progress.write_json(os.path.join(runs, MEMORY), {"parts": parts, "teachers": hashes_of(files), "inputs": ledger.records()[0]["prov"]["inputs"]})
    return 0 if not parts["memory"]["fits"] else settings.MEASURE_EXIT


def too_slow(found):
    """Whether the speed test's result ``found`` is under the plan's share of the speed it expects."""
    return any(x["decisions_per_s"] < settings.SLOW * settings.EXPECTED for x in found["arms"].values())


def pause_check(args, exp_dir, runs):
    """`--stage pause`: `boss.pausing`. Its result, with the code it is of, is what `measure` and `train` ask for. Returns the exit code."""
    from . import pausing

    work = os.path.join(runs, "pause-%s" % time.strftime("%Y%m%dT%H%M%S"))
    clean(exp_dir)
    os.makedirs(work)
    ledger, t0 = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=True, exploratory=False).start(), time.time()
    d = {**context_dict(args, os.path.join(work, "state"), "smoke-pause"), "games": None, "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL), "silence_s": 120.0}
    try:
        found = pausing.run(d, args.watcher, ledger.beat, lambda text: print("%s  %s" % (time.strftime("%H:%M:%S"), text), flush=True))
    except AssertionError as e:
        found = {"passed": False, "watcher": args.watcher, "device": args.device, "why": str(e)}
    ledger.end()
    progress.write_json(os.path.join(runs, pausing.OUT % args.watcher), {**found, "minutes": round((time.time() - t0) / 60, 1), "inputs": ledger.records()[0]["prov"]["inputs"]})
    print("the pause, %s watcher: %s" % (args.watcher, found), flush=True)
    return 0 if found["passed"] else settings.MEASURE_EXIT


PUT_OFF = ("by", "when", "words", "seen")
"""What a live check that was put off must say of it: who did it, when, in which words, and what had been seen live by then."""


def put_off(got):
    """Whether ``got``, the live check's file, says honestly that the check hasn't passed and that somebody put it off."""
    off = got.get("put_off")
    return got.get("passed") is False and got.get("watcher") == "live" and isinstance(off, dict) and all(isinstance(off.get(k), str) and off[k].strip() for k in PUT_OFF)


def pauses(runs, inputs):
    """Raises SystemExit unless the made-up watcher's check has passed on the card with this very code, and the PC's own watcher's with any; the second may also have been put off (`put_off`).
    Returns what is known of the live check, for the run's records, and prints it when it hasn't passed."""
    from . import pausing

    for watcher in ("made-up", "live"):
        path = os.path.join(runs, pausing.OUT % watcher)
        got = progress.read_json(path) if os.path.exists(path) else {}
        if watcher == "live" and put_off(got):
            print("THE LIVE TEST OF THE PAUSE HASN'T PASSED. It was put off by %(by)s on %(when)s: \"%(words)s\" Seen live by then: %(seen)s" % got["put_off"], flush=True)
            return {"passed": False, "put_off": got["put_off"]}
        if not got.get("passed") or got["device"] != "cuda" or watcher == "made-up" and got["inputs"] != inputs:
            raise SystemExit("nothing may go to the card yet: the pause for the PC's use isn't shown to work with this code (--stage pause --watcher %s)" % watcher)
    return {"passed": True}


def refuse(args, exp_dir, runs, harness):
    """Everything that must hold before the runs begin, and again at every start; raises SystemExit otherwise. Returns the teachers that the speed test had, which are the training's, and what `pauses` returns."""
    if not args.gates_clear:
        raise SystemExit("--stage train waits for the supervisor's word that every gate is clear (--gates-clear)")
    heard(args.device, WATCHER_S if args.resume else 0.0)
    _, dirty, inputs, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("the training may not begin: there are uncommitted changes: %s" % "; ".join(lines[:5]))
    live = pauses(runs, inputs) if args.device == "cuda" else None
    found = os.path.join(runs, MEASURED)
    if not os.path.exists(found):
        raise SystemExit("the training may not begin: there is no speed test here (%s)" % found)
    got = progress.read_json(found)
    why = measured(got, inputs, machine(context_dict(args, "", "full", files=got["teachers"]), harness))
    if why:
        raise SystemExit("the training may not begin: %s" % why)
    lacks = unproven(runs, inputs, hashes_of(got["teachers"]))
    if lacks:
        raise SystemExit("the training may not begin: %s" % "; ".join(lacks))
    if too_slow(got):
        raise SystemExit("the training may not begin: it is under %.0f%% of the speed that the plan expects" % (100 * settings.SLOW))
    if os.path.exists(state_of(runs)) and not args.resume:
        raise SystemExit("%s already has a run: pass --resume (nothing was changed)" % runs)
    return got["teachers"], live


def spent_min(runs, elsewhere):
    """The minutes on the PC before this start: ``elsewhere``, all the other jobs' of this experiment, earlier attempts in other folders included (`chain/taught_chain.py spent`), and the tries of the buttons in this folder. Never less
    than this folder's own pause check and speed test took, so that a forgotten number can't be a small one."""
    own = sum(progress.read_json(p)["minutes"] for p in (os.path.join(runs, "pause-made-up.json"), os.path.join(runs, MEASURED)) if os.path.exists(p))
    trials = 0.0
    for folder in glob.glob(os.path.join(runs, "state-buttons-*")):
        clock, hours = (os.path.join(folder, f) for f in ("clock.json", "hours.json"))
        trials += (progress.read_json(clock)["worked_s"] / 60 if os.path.exists(clock) else 0.0) + (progress.read_json(hours)["own_min"] if os.path.exists(hours) else 0.0)
    return max(elsewhere, own) + trials


def work_s(runs, state, began, elsewhere):
    """The seconds that the training may work, from `settings.HOURS` less what came before it. Worked out once, at the training's first start, and kept with it: every start after that has the same limit."""
    path = os.path.join(state, "hours.json")
    if not os.path.exists(path):
        own = (time.time() - began) / 60
        before = spent_min(runs, elsewhere) + own
        progress.write_json(path, {"before_min": round(before, 2), "own_min": round(own, 2), "elsewhere_min": elsewhere, "work_s": max(0.0, 3600 * settings.HOURS - 60 * before)})
    return progress.read_json(path)["work_s"]


def state_of(runs):
    """The training's state folder, where the two buttons look for `control.PAUSE`."""
    return os.path.join(runs, "state")

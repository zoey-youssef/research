"""What `--stage measure` (the speed test) and `--stage train` (the runs) do on TheaterPC. Torch-free, like everything the scheduler's process runs. From 2026-12-24-long-run."""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import time
import types

import psutil
from gthrun import memguard, pcuse
from gthrun import results as RES

from scoring import game as G

from . import alone, begin, context, control, progress, records, scheduler, settings, start

MAIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
MEASURED = "measured-%s.json"
"""The speed test's result of a pair."""
HOLDER = "scheduler.json"
"""In the state folder: the scheduler that works there."""


PAUSED = "paused by hand: nothing of this is on the card any more. Start it again after \"go on\""


USED = "the PC is in use: nothing of this is on the card any more. Start it again when the PC is free"


def run_main(*args, timeout=None, runs=None, used=None):
    """The exit code, or None when it took longer than ``timeout`` seconds: then it is ended, with all it started. So it is, with SystemExit, at a pause by hand, and when ``used``, a function, says that
    the PC is in use."""
    p = subprocess.Popen([sys.executable, "-I", "-B", "-u", "-X", "utf8", MAIN, *args])
    end = time.time() + (float("inf") if timeout is None else timeout)
    while True:
        try:
            return p.wait(0.5)
        except subprocess.TimeoutExpired:  # of this half second
            by_hand, in_use = runs and control.paused(runs), bool(used and used())
            if not by_hand and not in_use and time.time() < end:
                continue
        for x in [*psutil.Process(p.pid).children(recursive=True), p]:
            try:
                x.kill()
            except psutil.Error:
                pass
        p.wait()
        if by_hand or in_use:
            raise SystemExit(PAUSED if by_hand else USED)
        return None


@contextlib.contextmanager
def on_card(runs, what):
    """For what goes to the card outside a pair's own folder: begins once no pause by hand is on, and is known to the button until it ends."""
    said = False
    while True:
        control.at_work(runs, what)
        if not control.paused(runs):
            break
        control.at_work(runs, None)
        if not said:
            print("%s waits: paused by hand, until \"go on\"" % what, flush=True)
            said = True
        time.sleep(WAITS_S)
    try:
        yield
    finally:
        control.at_work(runs, None)


WAITS_S = 2.0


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
        **{"data " + os.path.relpath(p, data).replace(os.sep, "/"): progress.sha256(p) for p in files}, **{"rom of " + a.name: progress.sha256(os.path.join(spec["rom_dir"], a.rom)) for a in games}, "harness": harness["sha"] + (" with changes" if harness["dirty"] else ""), **(begin.hashes(d["began"]["state"], settings.SCALES[d["scale"]]) if d.get("began") else {}),
        **{"start of " + run: net["sha256"] for run, net in (d.get("start") or {}).items()}, **({"the drift's pictures": d["drift"]["sha256"]} if d.get("drift") else {}),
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
    files = lambda m: {k: v for k, v in m.items() if not k.startswith("start of ")}  # noqa: E731
    why = other_machine(files(found["machine"]), files(now))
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
    """{part: ms of an iteration on the card} of the lines of times.jsonl that have them: the update, each game's gradient and the step in it, and the measuring, spread over all iterations. {} without."""
    lines = [x for x in times if x.get("gpu") and x.get("update_parts")]
    mean = lambda f: round(1e3 * sum(map(f, lines)) / len(lines), 2)  # noqa: E731
    return {"iteration": mean(lambda x: x["wall_s"]), "update": mean(lambda x: x["gpu"]["update"]), **{k: mean(lambda x, k=k: x["update_parts"][k]) for k in lines[0]["update_parts"]}, "measuring": mean(lambda x: x["gpu"].get("measuring", 0.0))} if lines else {}


def verdict(sched, outcome, why, dies=None):
    """What the speed test found: {"passed", "why": [...], "arms": {arm: `side_by_side`'s, and "hours": of a pair to its end}, ...}. The numbers are there even when it failed. ``dies``: the run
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
        arms[arm] = {**got, "update_ms": update_ms([x for n in names for x in progress.read_jsonl(os.path.join(ctx.run_dir(n), "times.jsonl")) if x.get("kind") == "iteration"]), "hours": round(len(names) * settings.TEN / got["frames_per_s"] / 3600, 2), "gpu_of_one_gb": max(peaks) / 1e9 if all(peaks) else None}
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


def starts(pair, sources, names):
    """({run: the stored network that it begins from}, {run: what of it is carried}, the drift's pictures or None) of the pair named ``pair``, whose runs are ``names``, with the stored files in the folder
    ``sources`` (`start.given`: only read). Both dicts have the pair's source run alone: its other run is from nothing. Raises SystemExit when a file isn't the one that the plan names, or when no folder is given."""
    about = settings.PAIRS.get(pair)
    try:
        if about and not sources:
            raise start.Refused("the pair %s has a run that begins from a stored network, and no folder of them is given (--sources)" % pair)
        begins = {run: start.given(sources, about.start_of(run)) for run in names if about.start_of(run)} if about else None
        carry = {run: about.carry_of(run) for run in begins} if about else None
        on = start.given(sources, start.DRIFT_ON) if sources else None
    except start.Refused as e:
        raise SystemExit("this may not begin: %s" % e)
    return begins, carry, on and {"path": on["probe"], "sha256": on["probe_sha256"]}


MADE_UP = "smoke-far-%d"
"""The scale of `--stage train --made-up`, the smoke's: a pair's pass to that frame on the made-up game, both of its runs from nothing."""
MADE_UP_HOURS = 1e6
"""What the speed test would have found there: no time limit ends a pass of a few iterations."""


def context_dict(args, state, scale, deadline=None, made_up=False):
    """`context.Context`'s dict of the pair ``args.pair``. The networks that its runs begin from are asked for where they train, and looked at here. ``made_up``: the made-up game, and no stored network."""
    if made_up:
        bare = types.SimpleNamespace(**{**vars(args), "pair": None, "sources": None, "data_dir": None, "rom_dir": None})
        return {**context_dict(bare, state, scale, deadline), "games": None, "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL)}
    game, pair = settings.GAME, getattr(args, "pair", None)
    full = lambda p: p and os.path.abspath(p)  # noqa: E731
    begins, carry, on = starts(pair, full(getattr(args, "sources", None)), settings.SCALES[scale].names)
    return {"scale": scale, "device": args.device, "state": state, "pair": pair, "judged": None, "began": None, "start": begins, "carry": carry, "drift": on, "games": [game], "spec": dict(game=game, protocol=settings.PROTOCOL, data_dir=full(args.data_dir), rom_dir=full(args.rom_dir)), "ram_cap_gb": args.ram_cap_gb, "silence_s": settings.SILENCE_S, "quiet_s": settings.QUIET_S, "deadline": deadline, "pc": {"path": pcuse.STATUS} if args.device == "cuda" else None, "hooks": {}}


def clean(exp_dir):
    """Raises SystemExit on uncommitted changes, before a stage makes its folder: one without a ledger can neither be resumed nor begun."""
    _, dirty, _, lines = RES.provenance(exp_dir)
    if dirty:
        raise SystemExit("this may not begin: there are uncommitted changes (nothing was made): %s" % "; ".join(lines[:5]))


DIES = settings.START // settings.PER // 10 * 10 + 12
"""In the speed test the first run's trainer is killed at this iteration, two past its first checkpoint: it must go on from there on the card. Early: the other run goes on meanwhile, and enough must be left of
it to train side by side."""


CARD = "card.json"
"""In the runs' folder: what the checks on the card found, when they ran alone."""


def card(args, exp_dir, runs):
    """The checks of the learner and of the start on the card, and of the real stored networks there, alone: what the speed test runs first, without its training. Nothing begins while the PC is in use
    or paused by hand, and either ends it. Returns the exit code."""
    with on_card(runs, "The checks on the card"):
        began = time.time()
        state, why = heard(args.device)
        clean(exp_dir)
        if args.device == "cuda" and state == pcuse.BUSY:
            raise SystemExit("the checks on the card may not begin: the PC is in use (%s)" % why)
        used = lambda: args.device == "cuda" and pcuse.report(pcuse.STATUS)[0] == pcuse.BUSY  # noqa: E731
        code = run_main("--device-check", args.device, "--sources", os.path.abspath(args.sources), timeout=settings.CARD_CHECK_S, runs=runs, used=used)
        progress.write_json(os.path.join(runs, CARD), {"passed": code == 0, "exit_code": code, "device": args.device, "inputs": RES.provenance(exp_dir)[2], "minutes": round((time.time() - began) / 60, 1)})
        print("the checks on %s: %s, in %.1f min" % (args.device, "passed" if code == 0 else "FAILED (exit code %s; None: over %.0f s)" % (code, settings.CARD_CHECK_S), (time.time() - began) / 60), flush=True)
        return 0 if code == 0 else settings.MEASURE_EXIT


def measure(args, exp_dir, runs, harness):
    """`_measure`, in its turn: a pause by hand is waited for before it, and ends it."""
    with on_card(runs, "The speed test"):
        return _measure(args, exp_dir, runs, harness, time.time())


def _measure(args, exp_dir, runs, harness, began):
    """The speed test: the checks on the card, then each arm's pair side by side for `settings.MEASURE`'s iterations. It ends `settings.MEASURE_MIN` minutes after ``began``, with what it has. Its
    result is `MEASURED` in ``runs``, which `--stage train` asks for. Returns the exit code."""
    work = os.path.join(runs, "measure-%s" % time.strftime("%Y%m%dT%H%M%S"))
    state, why = heard(args.device)
    clean(exp_dir)
    live = pauses(runs, RES.provenance(exp_dir)[2]) if args.device == "cuda" else None
    if args.device == "cuda" and state == pcuse.BUSY:
        raise SystemExit("the speed test may not begin: the PC is in use (%s)" % why)
    dies = settings.SCALES["measure-" + args.pair].names[0]
    context_dict(args, "", "measure-" + args.pair)  # its start files, before anything is made
    os.makedirs(work)
    ledger = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=True, exploratory=False).start()
    code = run_main("--device-check", args.device, *(("--sources", os.path.abspath(args.sources)) if args.sources else ()), timeout=settings.DEVICE_CHECK_S, runs=runs)
    slow = [] if code is not None else ["the checks on %s took over %.0f s" % (args.device, settings.DEVICE_CHECK_S)]
    if code:
        raise SystemExit("the checks on %s failed (exit code %d)" % (args.device, code))
    d = {**context_dict(args, os.path.join(work, "state"), "measure-" + args.pair, began + 60 * settings.MEASURE_MIN - scheduler.LEAVE_S), "folder": runs, "hooks": {"%s-die-%d" % (dies, DIES): 1}}
    now = machine(d, harness)
    s, outcome, code, why, memory = schedule(d, ledger.beat)
    ledger.end()
    found = verdict(s, outcome, why, dies)
    found.update(passed=found["passed"] and not slow, why=slow + found["why"])
    found = {**found, "inputs": ledger.records()[0]["prov"]["inputs"], "machine": now, "live_pause_test": live, "minutes": round((time.time() - began) / 60, 1), "peak_private_gb": memory["peak_private_bytes"] / 1e9}
    progress.write_json(os.path.join(runs, MEASURED % args.pair), found)
    print("speed test: %s" % ("passed" if found["passed"] else "FAILED: %s" % "; ".join(found["why"])))
    for arm, x in found["arms"].items():
        print("  that is %.0f%% of a Gunbird pair's speed: %s" % (100 * x["decisions_per_s"] / settings.TODAY, "fast enough" if x["decisions_per_s"] >= settings.SLOW * settings.TODAY else "too slow to start without the supervisor's word"))
        print("  %s, two runs together: %.0f decisions/s, %.0f frames/s, %.1f h to 10M frames each; card %s GB, RAM %s GB" % (arm, x["decisions_per_s"], x["frames_per_s"], x["hours"], x["gpu_gb"], x["ram_gb"]))
        if x["update_ms"]:
            print("  an iteration of one run, ms: %s" % ", ".join("%s %.1f" % kv for kv in x["update_ms"].items()))
    print("  it took %.1f min; peaks: card %s GB, RAM %.1f GB" % (found["minutes"], found["gpu_peak_gb"], found["peak_private_gb"]))
    return code or (0 if found["passed"] else settings.MEASURE_EXIT)


def pause_check(args, exp_dir, runs):
    with on_card(runs, "The check of the pause"):
        return _pause_check(args, exp_dir, runs)


def _pause_check(args, exp_dir, runs):
    """`--stage pause`: `boss.pausing`. Its result, with the code it is of, is what `measure` and `train` ask for. Returns the exit code."""
    from . import pausing

    work = os.path.join(runs, "pause-%s" % time.strftime("%Y%m%dT%H%M%S"))
    clean(exp_dir)
    os.makedirs(work)
    ledger, t0 = RES.Invocations(os.path.join(work, "invocations.jsonl"), exp_dir, fresh=True, exploratory=False).start(), time.time()
    d = {**context_dict(args, os.path.join(work, "state"), "smoke-pause"), "began": None, "games": None, "pair": None, "folder": runs, "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL), "silence_s": 120.0}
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
    Returns what is known of the live check, for the run's records, and prints it when it hasn't passed: of a person only who and when."""
    from . import pausing

    for watcher in ("made-up", "live"):
        path = os.path.join(runs, pausing.OUT % watcher)
        got = progress.read_json(path) if os.path.exists(path) else {}
        if watcher == "live" and put_off(got):
            print("THE LIVE TEST OF THE PAUSE HASN'T PASSED. It was put off by %(by)s on %(when)s." % got["put_off"], flush=True)
            return records.who_and_when(got)
        if not got.get("passed") or got["device"] != "cuda" or watcher == "made-up" and got["inputs"] != inputs:
            raise SystemExit("nothing may go to the card yet: the pause for the PC's use isn't shown to work with this code (--stage pause --watcher %s)" % watcher)
    return {"passed": True}


def refuse(args, exp_dir, runs, harness, made_up=None):
    """Everything that must hold before the runs begin, and again at every start; raises SystemExit otherwise. Returns what `pauses` does. ``made_up``: None, or the smoke's scale (`MADE_UP`): then a
    changed tree and a missing speed test refuse nothing, since the smoke has neither a commit of its own nor the PC; everything else holds as in the training."""
    if not args.gates_clear:
        raise SystemExit("--stage train waits for the supervisor's word that every gate is clear (--gates-clear)")
    heard(args.device, WATCHER_S if args.resume else 0.0)
    _, dirty, inputs, lines = RES.provenance(exp_dir)
    if dirty and not made_up:
        raise SystemExit("the training may not begin: there are uncommitted changes: %s" % "; ".join(lines[:5]))
    live = pauses(runs, inputs) if args.device == "cuda" else None
    found = os.path.join(runs, MEASURED % SPEED_OF.get(args.pair, args.pair))
    slow = os.path.exists(found) and any(x["decisions_per_s"] < settings.SLOW * settings.TODAY for x in progress.read_json(found)["arms"].values())
    why = None if made_up else "there is no speed test here (%s)" % found if not os.path.exists(found) else measured(progress.read_json(found), inputs, machine(context_dict(args, "", settings.full(args.pair, args.end)), harness()))
    if why:
        raise SystemExit("the training may not begin: %s" % why)
    if slow and not args.slow_agreed:
        raise SystemExit("the training may not begin: it is under %.0f%% of a Gunbird pair's speed, which the supervisor decides (--slow-agreed)" % (100 * settings.SLOW))
    state = state_of(runs, args.pair)
    if os.path.exists(state) and not args.resume:
        raise SystemExit("%s is there already: pass --resume (nothing was changed)" % state)
    lacks = room(runs, args.end)
    if lacks:
        raise SystemExit("the training may not begin: %s" % lacks)
    begun = os.path.join(state, "runs")
    other = sorted(set(os.listdir(begun)) - set(settings.SCALES[made_up].names if made_up else settings.PAIRS[args.pair].names)) if os.path.isdir(begun) else []
    if other:
        raise SystemExit("the runs here (%s) aren't of the pair %s (nothing was changed)" % (", ".join(other), args.pair))
    return live


def room(folder, end, free=None, reached=0):
    """None, or why the disk lacks the room for a pair's pass to ``end`` frames: its two runs keep a whole state at every mark on the way (plan.md, "Going on past 20M": the chain checks before it starts one)."""
    import shutil

    at = folder
    while not os.path.exists(at):
        at = os.path.dirname(at)
    free = shutil.disk_usage(at).free / 2**30 if free is None else free
    states = 2 * len(settings.FULL.marks(reached, end))
    need = states * settings.STATE_GB + settings.ROOM_GB
    return None if free >= need else "%.1f GB of disk are free and a pass to %dM frames asks for %.1f: %d whole states and %.1f besides" % (free, end // settings.M, need, states, settings.ROOM_GB)


SPEED_OF = {pair: next(iter(settings.PAIRS)) for pair in settings.PAIRS}
"""{a pair: the pair whose speed test stands for it}: the first pair's, for all. The files that a pair begins from aren't the speed test's (`measured`); each start reads them by their SHA-256 (`start.given`)."""
HOURS = "hours.json"
"""In a pair's state folder: its time limit."""
DONE = "done-%s-%d.json"
"""In the runs' folder: a pair has trained to that frame."""


def hours(runs, pair):
    """The hours that the speed test found for a pair to train 10M frames each (`verdict`'s "hours")."""
    return progress.read_json(os.path.join(runs, MEASURED % SPEED_OF[pair]))["arms"][settings.ARM]["hours"]


def work_s(state, pair, end, hours):
    """The seconds that the pair may train on its way from its first frame to the frame ``end``, pauses not counted: `settings.LIMIT` times what the speed test found for so many frames (``hours``: for 10M
    each). Over all its starts and passes, as `control.Clock` counts them. What 10M frames may take is kept with the training at its first start: every start and every pass after that has the same measure."""
    path = os.path.join(state, HOURS)
    if not os.path.exists(path):
        progress.write_json(path, {"pair": pair, "per_10M_s": settings.LIMIT * 3600.0 * hours})
    return progress.read_json(path)["per_10M_s"] * end / settings.TEN


def unbegun(ledger, state):
    """Whether a job was cut off before it wrote or made anything: its resume begins anew. A state folder without a ledger is something else, and refused as before."""
    return not os.path.exists(ledger) and not os.path.exists(state)


def state_of(runs, pair):
    """The state folder of a pair's training. The two buttons look for `control.PAUSE` in every one."""
    return os.path.join(runs, "state-" + pair)

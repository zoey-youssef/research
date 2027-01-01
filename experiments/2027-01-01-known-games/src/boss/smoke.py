"""The smoke, on the made-up game of `boss.toy` that does as Gunhed does, on the CPU: both frame rates train in their turn, are stopped, killed and paused in every way that can happen and brought back each time, go on past
the check-in with a change of course, and the speed test's verdict is given on them. The scheduler, the trainers and the environments' processes are the real ones. From 2026-12-24-long-run."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time

import psutil
from gthrun import pcuse

from . import alone, blind, context, control, course, games, pausing, progress, reading, scheduler, settings, shared, stage, start, strength

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that Strikers 1945 is read and paid right shows only in `--stage look` (the Mac; every part of lib/gthrl's look but its training of several games in one network), and stage 0's players meet the real game only in `--stage zero`.",
    "`main.py --stage train --end ... --resume` runs as two passes with `--made-up`: the made-up game, both runs from nothing, no speed test, no second run of the checks and a made-up number for the scheduler's free disk; a pass from a stored network on Strikers itself is first run by the speed test and the training.",
    "The readings are of made-up logs of sixteen agents and made-up numbers of stage 0 (`boss.smoke.agents`, `played`); the smoke's own short runs on the made-up game give no reading.",
    "CUDA: the encoder's own kernels at 12 channels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in `--stage measure` (its device check first).",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files, the priority classes, the launcher and the two buttons' .cmd files differ there. A trainer's kill is tried by `--stage measure`.",
]


def agents(gain=0.2, lasting=0.1, until=20_004_864):
    """Made-up logs of the sixteen agents, as `boss.answer` takes them: the sources lose ``gain`` fewer ships a minute in stage 1 up to 10M frames and ``lasting`` fewer after, and no two agents the same."""
    from . import marks, start

    out = {}
    for k, (pair, about) in enumerate(settings.PAIRS.items()):
        for name, seed in zip(about.names, about.seeds):
            source = about.start_of(name)
            ahead = lambda f: 1.0 if source is None else 1 - (gain if f <= 10 * settings.M else lasting)  # noqa: E731,B023
            lost = lambda f: (4.0 - f / (10 * settings.M)) * ahead(f) * (1 + 0.01 * ((k * 5 + seed) % 7 - 3))  # noqa: E731,B023
            feed = [{"frames": f, "game": settings.GAME, "no_direction_share": 0.12, "entropy": 1.8 if source == "A1" and f <= marks.ROW else 3.2, "lr": settings.RATE, "counted": {"frames_stage1": 60 * marks.FPS, "ships_stage1": lost(f), "frames_stage2": 20 * marks.FPS, "ships_stage2": 1.0, "bosses_reached": 2}, "games": {"games": 4, "return": 40.0, "score": 52000}} for f in range(marks.ROW, until + 1, marks.ROW)]
            began = {"source": source, "carry": about.carry_of(name), "from": source and start.SOURCES[source].snapshot_id, "carried_differences": 0 if source else None}
            out[name] = {"pair": pair, "source": source, "seed": seed, "feed": feed, "began": began, "resumes": [{"iteration": 611}, {"iteration": 700}][: 1 + k % 2], "drift": [{"mark": m, "drift": 0.01 * (j + 1) if source else 0.3} for j, m in enumerate(settings.FULL.drift)]}
    return out


def played(games=3):
    """Made-up numbers of stage 0, as `boss.zero.found` leaves them."""
    from . import zero

    rows = []
    for name, kind, _ in zero.players():
        ships = {"source": 3, "blind": 4, "random": 4, "parked": 5}[kind]
        rows += [{"player": name, "kind": kind, "game": g, "seed": zero.SEED + g % games, "ships": ships + (g + len(name)) % 2, "frames": 5000 + 10 * g, "all_frames": 6000, "decisions": 1500, "undirected": 150, "shot_anew": 370, "score": 9000, "reached": 0, "truncated": False, "actions": {"1": 1500}, "seconds": 1.0} for g in range(zero.games_of(kind, games))]
    return zero.found(rows, games)
"""Stands in for `look.run`'s, to write results from."""


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file, which the test kills."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return stage.schedule(d, lambda: None, free_fn=lambda _: 500.0)[2]


class User:
    """Who answers a pause: called with the scheduler's own beat, goes on once the card is free, and notes why it was paused."""

    def __init__(self, state, beat):
        self.state, self.beat, self.saw = state, beat, []

    def __call__(self):
        self.beat()
        was = control.paused(self.state)
        if was and control.is_free(self.state):
            for name in os.listdir(os.path.join(self.state, "runs")):
                path = os.path.join(self.state, "runs", name, "trainer.json")
                t = os.path.exists(path) and progress.read_json(path)
                need(not t or not alone.alive(t["pid"], t["created"]), "%s still runs in a pause" % name)
            self.saw.append(was["why"])
            control.go_on(self.state)


def rows_of(state, name, file="curve.jsonl"):
    path = os.path.join(state, "runs", name, file)
    return progress.read_jsonl(path) if os.path.exists(path) else []


def run(run):
    work, sc = run.work, settings.SMOKE
    for sub in ("state", "two", "starved", "starved-measure", "measure", "waits", "games", "drops", "whole", "whole-plain", "whole-before", "judged", "pausing", "pausing-live", "pausing-measure", "longer", "far"):
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state = os.path.join(work, "state")
    d = {"scale": "smoke", "device": "cpu", "state": state, "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "silence_s": 120.0, "deadline": None, "hooks": {}}
    print("smoke: the PC in use: %s" % pausing.run({**d, "state": os.path.join(work, "pausing")}, "made-up", run.invocations.beat), flush=True)
    long_use(d, os.path.join(work, "pausing-live"), run.invocations.beat)
    used_in_a_speed_test(d, os.path.join(work, "pausing-measure"), run.invocations.beat)
    four1, four2, two1, two2 = sc.names
    per = sc.frames(settings.FOUR)
    need(per == sc.frames(settings.TWO) == 64 and sc.check == 10 * per, "the smoke's iterations")

    def scenario(what, expect, *, hooks=(), paused=(), free_fn=lambda _: 500.0, d=d, **changes):
        """One start of the scheduler. ``paused``: the reasons of the pauses that must come, each of which the user ends."""
        t0, user = time.time(), User(d["state"], run.invocations.beat)
        s, outcome, code, why, _ = stage.schedule({**d, "hooks": {h: 1 for h in hooks}, **changes}, user, free_fn=free_fn)
        print("smoke: %s: %s (%d), pauses %s, in %.1f s" % (what, outcome, code, user.saw, time.time() - t0), flush=True)
        need(outcome == expect, "%s ended %s (%s), not %s" % (what, outcome, why, expect))
        need(set(paused) == set(user.saw), "%s: paused for %s, not %s" % (what, user.saw, paused))
        return s

    def halted(name, words):
        path = os.path.join(state, "runs", name, "halted.json")
        need(os.path.exists(path) and words in progress.read_json(path)["why"], "%s didn't stop: %s" % (name, words))
        os.remove(path)

    def tell(*what):
        """A command of the check-in, during a pause."""
        control.pause(state)
        need(course.main([what[0], state, *what[1:]]) == 2, "a change was taken while the runs were saving")
        control.card_free(state, True)  # what a scheduler in a pause says
        need(course.main([what[0], state, *what[1:]]) == 0, what)
        control.go_on(state)
        control.card_free(state, False)  # as the scheduler does before it starts anything

    scenario("too little memory for anything", "guard", ram_cap_gb=0.02)
    control.go_on(state)
    path = os.path.join(work, "scenario.json")
    progress.write_json(path, {**d, "hooks": {four1 + "-die-3": 1, four1 + "-kill-all-7": 1}})
    need(stage.run_main("--scenario", path) != 0 and os.path.exists(os.path.join(state, "hooks", four1 + "-kill-all-7")), "everything wasn't killed")
    print("smoke: a trainer killed, then everything: killed", flush=True)
    s = scenario("a trainer is out of the card's memory, the user pauses it, a weight isn't finite, the disk is full", scheduler.DONE, hooks=("trip", four1 + "-between-10", two1 + "-gpu-memory-3", two2 + "-pause-5", two1 + "-nan-7"), paused=("memory", control.USER))
    out = [x for x in progress.read_jsonl(os.path.join(state, "alarms.jsonl")) if "out of GPU memory" in x["text"]]
    need([(x["kind"], x["run"]) for x in out] == [("death", two1)] and "it starts again" in out[0]["text"], "out of the card's memory: %s" % out)
    need([x["exit_code"] for x in progress.read_jsonl(os.path.join(state, "runs", two1, "deaths.jsonl"))].count(settings.GPU_MEMORY_EXIT) == 1, "it isn't in the record of deaths")
    need(os.path.exists(os.path.join(state, "hooks", four1 + "-between-10")) and not s.halted(four1), "no kill between a run's last two files, or it didn't get over it")
    need(s.finished(four1) and s.finished(four2) and s.finished(two2) and not s.finished(two1), "the other runs didn't go on")
    halted(two1, "not finite")
    looks = []
    full = lambda _: (looks.append(1), 3.9 if len(looks) == 1 else 500.0)[1]  # noqa: E731
    scenario("a full disk, and it dies again and again", scheduler.DONE, hooks=(two1 + "-always-die-9",), paused=("disk",), free_fn=full)
    halted(two1, "died again and again")
    s = scenario("the last resume", scheduler.DONE)
    s.asked[four1] = s.reached(four1) + 1  # a trainer that ends well and is no further
    for k in range(settings.DEATHS):
        need(not s.halted(four1), "halted after %d" % k)
        s.ended(four1, 0)
    need("short of frame" in progress.read_jsonl(os.path.join(state, "alarms.jsonl"))[-2]["text"], "no alarm for a run that gets no further")
    halted(four1, "died again and again")
    first = asserts(s, {n: 10 for n in sc.names})
    # The check-in: the bonus falls from frame 768 (iteration 13) over two iterations, two runs go on to 1408 (22), one to 960 (15), one stays.
    tell("change", "--from", "768", "--over", "128", "--entropy", "0.0025")
    tell("go", four2, "--until", "1408")
    tell("go", two1, "--until", "960")
    tell("go", two2, "--until", "1408")
    s = scenario("on past the check-in", scheduler.DONE)
    second = asserts(s, {four1: 10, four2: 22, two1: 15, two2: 22})
    need(all(second[n][:10] == first[n] for n in sc.names), "what was logged before has changed")
    for name in (four2, two2):
        need([r[1] for r in second[name][10:16]] == [0.01, 0.01, 0.01, 0.005, 0.0025, 0.0025], "%s: the bonus %s" % (name, second[name][10:16]))
        need({r[0] for r in second[name][10:]} == {settings.RATE_THEN}, "%s: the rate doesn't stay" % name)
    log = open(os.path.join(state, "log.txt"), encoding="utf-8").read().split("the last resume")[-1]
    order = [line.split(" ", 1)[1] for line in log.splitlines() if " started, to frame " in line]
    need(order[-1].endswith("1408") and [x for x in order if x.endswith("1280")][:2] == ["%s started, to frame 1280" % n for n in (four2, two2)][:2], "the turns: %s" % order[-6:])
    progress.write_json(path, {**d, "state": os.path.join(work, "waits")})
    need(stage.run_main("--scenario", path, timeout=4) is None and not psutil.Process().children(recursive=True), "what takes too long isn't ended")
    dropped(d, os.path.join(work, "drops"), run.invocations.beat)
    tested(d, state, os.path.join(work, "games"))
    whole(scenario, d, os.path.join(work, "whole"))
    judged(d, os.path.join(work, "judged"), run.invocations.beat)
    longer(scenario, d, os.path.join(work, "longer"))
    far(scenario, d, os.path.join(work, "far"), os.path.join(work, "longer", "stored"))
    two(d, os.path.join(work, "two"), run.invocations.beat)
    starved(scenario, d, os.path.join(work, "starved"))
    measured(scenario, d, os.path.join(work, "measure"))
    print("smoke: what it stands in for\n" + "\n".join("  - " + x for x in STUBS), flush=True)


def long_use(d, folder, beat):
    """The live check, with a PC that is used for longer than the runs have to come back: only the time after the use counts."""
    idle_s, long_s, path = 8.0, 8.0 + pausing.BACK_S + 5, os.path.join(folder, "watcher.txt")
    os.makedirs(folder)
    w = pausing.Watcher(path, "idle")

    def use():
        while len(rows_of(os.path.join(folder, "state"), "four-seed2")) < 4:
            time.sleep(0.05)
        w.says = "busy"
        time.sleep(long_s)
        w.says = "idle"

    threading.Thread(target=use, daemon=True).start()
    try:
        found = pausing.run({**d, "state": os.path.join(folder, "state")}, "live", beat, path=path, idle_s=idle_s)
    finally:
        w.stop()
    need(found["paused_s"][0] > long_s and pausing.LIVE_S >= 12 * 3600, found)
    print("smoke: a long use of the PC: %s" % found, flush=True)


def used_in_a_speed_test(d, state, beat):
    """A speed test ends when the PC gets used, rather than wait."""
    os.makedirs(state)
    path = os.path.join(state, "watcher.txt")

    def use():
        while not rows_of(state, "four-seed1"):
            time.sleep(0.05)
        progress.write_text(path, "state=busy\nreason=made up\nepoch=%d\ninterval=15\n" % time.time())

    threading.Thread(target=use, daemon=True).start()
    s, outcome, code, *_ = stage.schedule({**d, "scale": "smoke-pause", "state": state, "deadline": time.time() + 180, "pc": {"path": path, "every_s": 0.2}}, beat, free_fn=lambda _: 500.0)
    need((outcome, code) == (pcuse.REASON, settings.MEASURE_EXIT) and not s.trainers.running and not control.paused(state), "a speed test while the PC is used: %s" % outcome)


def asserts(s, iterations):
    """What must hold of runs that are done, whatever happened on the way. ``iterations``: {run: how many it has}. Returns {run: [(rate, bonus) of each iteration]}."""
    sc, out = s.ctx.scale, {}
    for name, n in iterations.items():
        rd, rows = s.ctx.run_dir(name), rows_of(s.ctx.state, name)
        arm = settings.ARMS[s.ctx.runs[name][0]]
        need([r["iteration"] for r in rows] == list(range(1, n + 1)) and [r["frames"] for r in rows] == [64 * k for k in range(1, n + 1)], "%s: a gap or a repeat: %s" % (name, [r["iteration"] for r in rows]))
        need([r["global_step"] * arm.every for r in rows] == [r["frames"] for r in rows], "%s: its decisions" % name)
        want = [settings.RATE + (settings.RATE_THEN - settings.RATE) * min(1, k / 10) for k in range(n)]
        need(all(abs(r["lr"] - w) < 1e-12 for r, w in zip(rows, want)) and all(r["ent_coef"] == 0.01 for r in rows[:12]), "%s: its rates" % name)
        marks = [m for m in sc.early if m <= 64 * n] + [640 * k for k in range(1, n // 10 + 1)]
        have = sorted(int(f[:-5]) for f in os.listdir(os.path.join(rd, "snapshots")) if f.endswith(".json"))
        need(have == marks, "%s: snapshots at %s, not %s" % (name, have, marks))
        for m in marks:
            side = context.sidecar(rd, str(m))
            need(side["frames"] == m and side["arm"] == arm.name and os.path.exists(os.path.join(rd, "snapshots", side["file"])), side)
        need(sorted(os.listdir(os.path.join(rd, "kept")) if os.path.isdir(os.path.join(rd, "kept")) else []) == sorted("%d.pt" % m for m in marks if m % 640 == 0), "%s: the kept checkpoints" % name)
        feed = rows_of(s.ctx.state, name, "feed.jsonl")
        need([r["iteration"] for r in feed] == list(range(2, n + 1, 2)), "%s: its feed" % name)
        frames = sum(v for r in feed for k, v in r["counted"].items() if k in ("frames_before", "frames_at", "frames_after"))
        need(0 < frames <= 64 * n and any(r["counted"].get("presses_before") for r in feed), "%s: frames of play %s of %d" % (name, frames, 64 * n))
        logged = {k for r in feed for k in r["counted"]}
        need(all(any(k.startswith(w) for k in logged) for w in ("ship_frames:own", "weapon_frames:", "frames_mini", "scroll_again")), "%s: its counts: %s" % (name, sorted(logged)))
        resumes = rows_of(s.ctx.state, name, "resumes.jsonl")
        need(all(r["exact"] in (True, None) for r in resumes), "%s: a load that wasn't exact" % name)
        times = [r for r in rows_of(s.ctx.state, name, "times.jsonl") if r.get("kind") == "iteration"]
        its, whole = [r["iteration"] for r in times], list(range(1, n + 1))  # a kill loses the last lines of this log, which are written late
        ends = its[-1] == n or os.path.exists(os.path.join(s.ctx.state, "hooks", "%s-between-%d" % (name, n)))  # killed at the very end, nothing is played again
        need(its == whole or resumes and its == sorted(set(its)) and ends, "%s: its time log: %s" % (name, its))
        out[name] = [(r["lr"], r["ent_coef"]) for r in rows]
    return out


def whole(scenario, d, state):
    """The training that the plan is about, small: a pair of one game from new weights, one of them killed before its first save and one paused. Up to the pause it is, number for number, the pair without the
    kill and the pause (after one, the state is loaded exactly and the games begin anew), and that pair is what the code before this experiment makes; the saves are kept; then the test games, whose stored odds are the network's own."""
    names = settings.SCALES["smoke-games"].names
    d = {**d, "scale": "smoke-games", "games": ["toy"], "spec": {**d["spec"], "game": "toy"}}
    plain = scenario("a pair from new weights", scheduler.DONE, d={**d, "state": state + "-plain"})
    single = scenario("the same, without new games at the marks", scheduler.DONE, d={**d, "state": state + "-single"}, hooks=("one-piece",))
    as_before(d, state + "-before", single, names)
    marks = plain.ctx.scale.marks(0, plain.ctx.scale.ends_at)
    for n in names:  # what this experiment changes in a run from nothing: new games at every mark, and nothing before the first
        (ours, a), (one, b) = trained(plain.ctx.state, n), trained(single.ctx.state, n)
        differ = [x["iteration"] for x, y in zip(ours, one) if x != y]
        need(a != b and differ and ours[differ[0] - 2]["frames"] == marks[0], "%s: new games at the marks change nothing, or the run differs from the one in one piece before its first mark at frame %d: iterations %s" % (n, marks[0], differ))
    os.environ["BOSS_TOY_SLOW_S"] = "0.02"  # so that the pause comes before the end: these iterations are over in no time
    try:
        s = scenario("the same, killed and paused", scheduler.DONE, d={**d, "state": state}, hooks=(names[0] + "-die-1", names[1] + "-pause-3"), paused=(control.USER,))
    finally:
        os.environ.pop("BOSS_TOY_SLOW_S")
    first = lambda s, n: progress.read_json(os.path.join(s.ctx.run_dir(n), "started.json"))  # noqa: E731
    for n in names:
        rows, resumes, a, b = rows_of(state, n), rows_of(state, n, "resumes.jsonl"), first(s, n), first(plain, n)
        need([r["iteration"] for r in rows] == list(range(1, 11)) and rows[0]["lr"] == settings.RATE and all(r["exact"] is True for r in resumes), "%s: a gap, a repeat, another rate or a load that wasn't exact" % n)
        need(a["optimizer"] == 0 and (a["random"], a["weights"]) == (b["random"], b["weights"]), "%s: how it began: %s, %s" % (n, a, b))
        until, ours, theirs = resumes[0]["iteration"] if resumes else 10, trained(state, n)[0], trained(plain.ctx.state, n)[0]
        need(until and ours[:until] == theirs[:until], "%s isn't what it is without the kill, before the first pause" % n)
        need(sorted(os.listdir(os.path.join(state, "runs", n, "kept"))) == ["320.pt", "640.pt"], "%s: the kept checkpoints" % n)
    need(first(plain, names[0])["weights"] != first(plain, names[1])["weights"], "both agents begin with the same weights")
    need([x["checkpoint"] for x in rows_of(state, names[0], "deaths.jsonl")] == [0] and rows_of(state, names[1], "resumes.jsonl"), "the kill before the first save, or the pause, wasn't tried")
    bad = [w for w in stage.verdict(s, scheduler.DONE, "")["why"] if "never counted" not in w and "side by side" not in w]
    need(not bad, bad)
    quiet = dict(log=lambda _: None, guard=lambda _: None)
    of = context.Context({**d, "state": state})
    ctx = context.Context(games.one_game({**d, "state": os.path.join(state, "games"), "lock": os.path.join(state, "test-working.json")}, "toy"))
    done = games.catch_up(ctx, of, each={games.MEASURED: 2}, **quiet)
    need(len(done) == 8, "played: %s" % done)
    import numpy as np

    from . import play  # imports torch

    for run, mark in ((names[0], "320"), (names[1], "640")):
        name, side = "%s-%s" % (run, mark), context.sidecar(of.run_dir(run), mark)
        job = {**games.about_job(ctx, of, side, os.path.join(of.run_dir(run), "snapshots", side["file"]), 1000, games.test_spec(ctx)), "trace": os.path.join(ctx.path("games"), name, "1000.npz")}
        got, planted = play.odds_checked(job, state)
        need(got["different"] == 0 and got["over"] and planted[0]["different"] == 1 and planted[1]["different"] > got["decisions"] // 2, "%s: the stored odds: %s, %s" % (name, got, planted))
        with np.load(job["trace"]) as z:
            need(z["odds"].shape == (got["decisions"], sum(ctx.mask)) and z["odds"].dtype == np.float32 and abs(z["odds"].sum(1) - 1).max() < 1e-5, "%s: the odds don't add up" % name)
            need(progress.read_json(os.path.join(ctx.path("games"), name, "1000.json"))["with_shot"] == sum(z["decisions"] & 1), "%s: its shots" % name)
    need(all(0 < x["with_shot"] < 1 for x in games.summaries(ctx)), "the summaries lack the shot's share")


CLOCK = ("t", "wall_s", "sps", "sps_recent", "rollout_s", "update_s", "turn_wait_s")


def trained(state, name):
    """(every number that a run logged but the clock's, the digests of its weights, optimizer and random state)."""
    return [{k: v for k, v in r.items() if k not in CLOCK} for r in rows_of(state, name)], progress.read_json(os.path.join(state, "runs", name, "checkpoint.json"))["state"]


BEFORE = os.path.normpath(os.path.join(os.path.dirname(stage.MAIN), "..", "..", "2026-12-27-two-games", "src", "main.py"))


def as_before(d, state, plain, names):
    """A run from new weights by the whole trainer, in one piece (``plain``: with the hook ``one-piece``), is the one that the code before this experiment makes: every log's number but the share of decisions
    without a direction, which is new, the weights, the optimizer and the random state."""
    path = state + ".json"
    progress.write_json(path, {**d, "state": state})
    need(subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", BEFORE, "--scenario", path], timeout=600).returncode == 0, "the code before this experiment didn't train")
    for n in names:
        (ours, a), (theirs, b) = trained(plain.ctx.state, n), trained(state, n)
        need(all("no_direction_share" in r for r in ours), "%s: a row without the share of decisions without a direction" % n)
        ours = [{k: v for k, v in r.items() if k != "no_direction_share"} for r in ours]
        need(len(ours) == 10 and ours == theirs and a == b, "%s from new weights isn't what it was: %s" % (n, [(k, x[k], y.get(k)) for x, y in zip(ours, theirs) for k in x if x[k] != y.get(k)][:4]))
    print("smoke: a run from new weights, in one piece, is what it was before this experiment, bit for bit", flush=True)


def judged(d, state, beat):
    """The plan's early stop, by the scheduler itself: two runs that would go on for long are stopped once both logs and snapshots are there up to the mark, and aren't started again; with a mark that nobody
    reaches, `check_shared` has them go on."""
    was, names = (shared.STEP, shared.AT, dict(shared.STOP), dict(shared.FPS)), settings.SCALES["smoke-stop"].names
    shared.STEP, shared.AT = 128, 256
    shared.STOP["toy-back"], shared.FPS["toy-back"] = -1, 60
    try:
        d = {**d, "scale": "smoke-stop", "state": state, "judged": "toy-back"}
        for again in (False, True):
            s, outcome, _, why, _ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
            need(outcome == scheduler.DONE, "%s (%s)" % (outcome, why))
            at, stop = {n: s.reached(n) for n in names}, progress.read_json(s.ctx.path("stop", "four.json"))
            need(stop["stop"] and all(192 <= x < s.ctx.scale.ends_at and s.dropped(n) and not s.halted(n) for n, x in at.items()), "the pair wasn't stopped: %s, %s" % (at, stop))
            need(not again or at == first, "a stopped pair went on")
            first = at
        need([x["kind"] for x in progress.read_jsonl(s.ctx.path("alarms.jsonl"))] == ["mark"], "its word didn't come once")
    finally:
        shared.STEP, shared.AT = was[:2]
        shared.STOP, shared.FPS = was[2:]
    print("smoke: a pair stopped by the plan's mark, at %s frames" % sorted(at.values()), flush=True)


def dropped(d, state, beat):
    """The Mac's word stops a pair while it trains: both its runs save and leave, the next pair trains, and a scheduler started again leaves the stopped one alone. These runs wouldn't come to their end in the
    smoke's time."""
    d, names = {**d, "scale": "smoke-drop", "state": state}, settings.SCALES["smoke-drop"].names
    os.makedirs(os.path.join(state, "drops"))

    def word():
        end = time.time() + 180
        for arm in ("four", "two"):
            while not all(len(rows_of(state, n)) >= 4 for n in names if n.startswith(arm)):
                if time.time() > end:
                    return
                time.sleep(0.02)
            with open(os.path.join(state, "drops", arm + ".json"), "w", encoding="utf-8") as f:
                f.write('{"arm": "%s", "st' % arm)  # half of it first
                f.flush()
                time.sleep(0.3)
                f.write('op": true, "mark": "192", "why": "the smoke"}')

    t = threading.Thread(target=word, daemon=True)
    t.start()
    s, outcome, _, why, _ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
    need(outcome == scheduler.DONE, "stopped arms: %s (%s)" % (outcome, why))
    at = {n: s.reached(n) for n in names}
    need(all(4 * 64 <= x < s.ctx.scale.ends_at and s.dropped(n) and s.finished(n) and not s.halted(n) and not os.path.exists(s.file(n, "deaths.jsonl")) for n, x in at.items()), "an arm wasn't stopped cleanly: %s" % at)
    s, outcome, *_ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
    need(outcome == scheduler.DONE and at == {n: s.reached(n) for n in names}, "a stopped arm was started again")
    status = progress.read_json(os.path.join(state, "status.json"))
    need(all(r["done"] and r["dropped"]["mark"] == "192" for r in status["runs"]), status)
    print("smoke: two pairs stopped by the Mac's word, at %s frames" % sorted(at.values()), flush=True)


def end_games(of, returns):
    """The smoke's runs are too short for a game to end in each: writes into the trainers' own feeds that games ended before the last mark, or that none did. ``returns``: {run: their mean return, or None}."""
    for name, back in returns.items():
        path, rows = os.path.join(of.run_dir(name), "feed.jsonl"), rows_of(of.state, name, "feed.jsonl")
        need(any(r["frames"] <= of.scale.tests[-1] for r in rows), "%s has no feed before the last mark" % name)
        for r in rows:
            r["games"].update({"games": 0, "return": 0.0} if back is None else {"games": 2, "return": 2 * back})
        progress.write_text(path, "".join(json.dumps(r) + "\n" for r in rows))


def readings(state, returns):
    """Both pairs' readings at the last mark, from the feeds that `end_games` wrote, and their notes."""
    for arm in ("four", "two"):
        got, backs = progress.read_json(os.path.join(state, "read", arm + "-320.json")), [b for n, b in returns.items() if n.startswith(arm)]
        need([r["return"] for r in got["returned"]] == backs and got["learns"] == [b if b is None else b >= reading.LEARNS[settings.ARMS[arm].every] for b in backs], got)
        need(got["reading"] in ((reading.GETS_PAST,) if all(got["past"]) else (reading.UNKNOWN,) if None in backs else (reading.LEARNS_ONLY,)), got)
        text = [r["text"] for r in progress.read_jsonl(os.path.join(state, games.TOLD)) if r["key"].startswith("read %s-320 " % arm)]
        need(len(text) == 1 and got["reading"] in text[0] and ("is unknown, as no training game" in text[0]) == (None in backs), text)


def tested(d, trained, state):
    """The test games of the snapshots the runs left: those due and no others, by real workers; one that dies is tried again, one that always does stops it, and the next start plays only what is missing;
    then those of one mark without looking, as asked for, the readings and the word for the PC."""
    of, log = context.Context({**d, "state": trained}), lambda _: None
    make = lambda *hooks: context.Context({**d, "state": state, "hooks": dict.fromkeys(hooks, 1)})  # noqa: E731
    calm, each = lambda _: None, {games.MEASURED: 2, blind.SHUFFLED: 3, blind.DISPLACED: 3}
    due = {"%s-%s" % (n, m) for n in of.runs for m in of.scale.tested(n, max(r["frames"] for r in rows_of(of.state, n)))}
    need(len(due) == 18 and "two-seed2-1280" in due and "four-seed1-1280" not in due, due)
    for free, memory in ((3.9, 1.0), (500.0, 4.1)):
        try:
            games.catch_up(make(), of, log=log, each=each, guard=lambda f, a=free, b=memory: games.look(f, lambda _: a, lambda: b))
        except games.Stop:
            continue
        raise AssertionError("the games went on past a limit: %s" % ((free, memory),))
    returns = {"four-seed1": 90.0, "four-seed2": 100.0, "two-seed1": 90.0, "two-seed2": None}
    end_games(of, returns)
    first, second = "four-seed1-128-1000", "four-seed1-128-1001"
    try:
        games.catch_up(make("always-worker-dies-" + second), of, log=log, each=each, guard=calm)
    except games.Stop as e:
        need("1 games failed" in str(e), e)
    else:
        raise AssertionError("a game that always fails was passed over")
    kept = os.path.join(state, "games", "four-seed1-128", "1000.json")
    was = os.stat(kept).st_mtime_ns
    # Asked for one mark without looking: while its first games are played, a normal set becomes due again: it goes first.
    normal, again = os.path.join(state, games.MEASURED, "two-seed2-640.json"), []

    def once(_):
        if not again and os.path.isdir(os.path.join(state, "games", "four-seed1-320-shuffled")):
            again.append(os.remove(normal))

    done = games.catch_up(make("worker-dies-" + second), of, log=log, each=each, guard=once, unseen="320")
    unseen = [n for n in due if n.endswith("-320")]
    blinds = sorted(n + "-" + k for n in unseen for k in (blind.SHUFFLED, blind.DISPLACED))
    need(sorted(done[:18]) == sorted(due) and done[18] == "two-seed2-640" and sorted(done[19:]) == blinds and os.path.exists(os.path.join(state, "hooks", "worker-dies-" + second)), "played %s" % done)
    need(os.stat(kept).st_mtime_ns == was and games.catch_up(make(), of, log=log, each=each, guard=calm) == [], "what was there was played again (%s)" % first)
    for name in due:
        got = progress.read_json(os.path.join(state, "measured", name + ".json"))
        each_game = [progress.read_json(os.path.join(state, "games", name, "%d.json" % s)) for s in (1000, 1001)]
        need(got["games"] == 2 and got["minutes_in_play"] > 0 and got["ships"] == sum(g["terms"]["ships_before"] + g["terms"]["ships_at"] + g["terms"]["ships_after"] for g in each_game), got)
        need(all(g["truncated"] or g["terms"]["over"] == 1 and got["ships"] > 0 for g in each_game) and got["distance"] == sum(g["terms"]["scroll"] for g in each_game) / 2 > 0, each_game)
        need(got["strength"]["level_before"] is not None and got["strength"]["ps"]["before"]["appeared"] > 0 and got["lives"] and got["weapons"], got["strength"])
        far = {k: int(strength.way(g)[1][-1]) for k, g in strength.load(os.path.join(state, "games", name), of.spec.about).items()}
        need(all(0 <= g["distance"] - far[str(g["seed"])] <= settings.UNIT for g in each_game) and 0 < got["strength"]["lost_at"] <= max(far.values()), (got["strength"]["lost_at"], far, each_game))
        ships = progress.read_json(os.path.join(state, "ships", name + ".json"))
        need(set(ships) == {"1000", "1001"} and all(x and x[0]["from"] == 0 for x in ships.values()), ships)
        for kind in (blind.SHUFFLED, blind.DISPLACED) if name in unseen else ():
            other = progress.read_json(os.path.join(state, kind, name + ".json"))
            need(other["games"] == 3 and other["distance"] > 0 and other["snapshot_id"] == got["snapshot_id"], other)
    need(any(progress.read_json(os.path.join(state, "measured", n + ".json"))["reached_mini"] for n in due), "no game came to the mini-boss")
    need(len(games.compared(make(), "320")) == len(unseen) == 4 and not games.compared(make(), "128"), unseen)
    # The readings of both pairs at the last mark, one of them without a return, and what a stop would send.
    listed = lambda what: {f[:-5]: progress.read_json(os.path.join(state, what, f)) for f in (os.listdir(os.path.join(state, what)) if os.path.isdir(os.path.join(state, what)) else [])}  # noqa: E731
    read, stop, drops = map(listed, ("read", "stop", "drops"))
    need(set(read) == {"four-320", "two-320"}, read)
    readings(state, returns)
    need(set(stop) == {"four", "two"} and all(x["mark"] == "192" for x in stop.values()) and set(drops) == {k for k, x in stop.items() if x["stop"]}, (stop, drops))
    path = os.path.join(state, games.TOLD)
    told = progress.read_jsonl(path)
    os.remove(path)
    progress.append(path, *told[:-1])  # stopped between the last summary and its note
    need(games.catch_up(make(), of, log=log, each=each, guard=calm) == [] and [r["text"] for r in progress.read_jsonl(path)] == [r["text"] for r in told] and len(told) == 18 + 2 + 2, "a lost note didn't come, or one came twice: %d" % len(told))
    # A snapshot that doesn't give its own outputs is refused.
    side = context.sidecar(of.run_dir("two-seed2"), "640")
    import torch

    path = os.path.join(of.run_dir("two-seed2"), "snapshots", side["file"])
    shutil.copy(path, path + ".good")
    from gthrun import resume

    ck = resume.load_ckpt(path)
    key = next(k for k, v in ck["policy"].items() if torch.is_floating_point(v) and v.ndim == 2)
    ck["policy"][key] = ck["policy"][key] + 1.0
    resume.save_ckpt(path, ck)
    os.remove(normal)
    shutil.rmtree(os.path.join(state, "games", "two-seed2-640"))
    try:
        games.catch_up(make(), of, log=log, each=each, guard=calm)
    except games.Stop as e:
        need("reference outputs" in str(e), e)
    else:
        raise AssertionError("a snapshot with other weights was played")
    finally:
        os.replace(path + ".good", path)
    print("smoke: the test games: %d snapshots, one mark's also without looking, a worker that dies, the limits, both pairs' readings, one agent's return missing, and a snapshot with other weights" % len(due), flush=True)


ORPHAN = "import subprocess, sys; print(subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)"


def longer(scenario, d, work):
    """This experiment, small: two runs are stored; each goes on from its state, is killed or paused, and all is exact, with logs that go on; the speed test from the same states; a damaged state is refused; the time limit saves
    the runs and ends every later start. Nothing is written into the stored folder."""
    at, sc = lambda *p: os.path.join(work, *p), settings.SCALES["smoke-longer"]  # noqa: E731
    one, other = sc.names
    scenario("the runs whose states are stored", scheduler.DONE, d={**d, "scale": "smoke-stored", "state": at("stored")})
    states = {n: {"sha256": progress.sha256(at("stored", "runs", n, "checkpoint.pt")), "state": progress.read_json(at("stored", "runs", n, "checkpoint.json"))["state"]} for n in sc.names}
    everything = lambda: {p: progress.sha256(p) for p in (os.path.join(f, x) for f, _, xs in os.walk(at("stored")) for x in xs)}  # noqa: E731
    before, base = everything(), {**d, "scale": "smoke-longer", "began": {"state": at("stored"), "states": states}}
    line = lambda k: settings.RATE + (settings.RATE_THEN - settings.RATE) * k / 10  # noqa: E731

    state = at("on")
    s = scenario("on from the stored states", scheduler.DONE, d={**base, "state": state}, hooks=(one + "-die-7",))
    for name, after in ((one, ["kill"]), (other, [])):
        rows, was, resumes = rows_of(state, name), rows_of(at("stored"), name), rows_of(state, name, "resumes.jsonl")
        need([r["iteration"] for r in rows] == list(range(1, 11)) and rows[:5] == was and len(was) == 5, "%s: its log doesn't go on from the stored one" % name)
        need(resumes[0]["iteration"] == 5 and [r["cause"] for r in resumes] == ["stored", *after] and all(r["exact"] is True for r in resumes), "%s: its starts: %s" % (name, resumes))
        need(all(abs(r["lr"] - line(k)) < 1e-12 for k, r in enumerate(rows)), "%s: the learning rate left its old line: %s" % (name, [r["lr"] for r in rows]))
        need([r["iteration"] for r in rows_of(state, name, "feed.jsonl")] == [2, 4, 6, 8, 10], "%s: its feed" % name)
        steps = [r["global_step"] for r in rows_of(state, name, "episodes.jsonl")]
        need(steps == sorted(steps), "%s: its games aren't in order" % name)
        need(sorted(os.listdir(os.path.join(state, "runs", name, "kept"))) == ["384.pt", "640.pt"], "%s: its whole states" % name)
        need(sorted(f for f in os.listdir(os.path.join(state, "runs", name, "snapshots")) if f.endswith(".json")) == ["384.json", "576.json", "640.json"], "%s: its networks" % name)
        need(s.finished(name) and not s.halted(name), "%s isn't done" % name)

    state = at("speed")
    s = scenario("the speed test from the stored states", scheduler.DONE, d={**base, "scale": "smoke-speed", "state": state}, hooks=(one + "-die-8",))
    why = lambda dies=one: [w for w in stage.verdict(s, scheduler.DONE, "", dies)["why"] if "never counted" not in w and "side by side" not in w]  # noqa: E731
    need(not why() and [r["iteration"] for r in rows_of(state, other, "feed.jsonl")] == [2, 4, 6, 9], "the speed test: %s; %s" % (why(), rows_of(state, one, "resumes.jsonl")))
    need(any("was killed" in w for w in why(other)), "a run that wasn't killed passed for one")
    path = s.file(other, "resumes.jsonl")
    with open(path, encoding="utf-8") as f:
        good = f.read()
    progress.write_text(path, good.replace('"stored"', '"kill"'))
    need(any("didn't begin with the stored state" in w for w in why()), "a start from elsewhere passed")
    progress.write_text(path, good)

    # One wrong byte: nothing begins. And a whole file whose content isn't what was saved with it: the trainer refuses it.
    bad = {**states, other: {**states[other], "sha256": "0" * 64}}
    s = scenario("a damaged stored state", "stored state", d={**base, "state": at("spoilt"), "began": {"state": at("stored"), "states": bad}})
    need(not os.path.exists(at("spoilt", "runs")) or not os.listdir(at("spoilt", "runs")), "a run began from a damaged state")

    state = at("hours")
    late = {**base, "scale": "smoke-hours", "state": state, "work_s": 12.0}
    first = scenario("a pause, and then the time is up", scheduler.TIME_UP, d=late, hooks=(other + "-pause-8",), paused=(control.USER,))
    need(all([r["cause"] for r in rows_of(state, n, "resumes.jsonl")] == ["stored", "pause"] for n in sc.names), "the starts before the time limit")
    was = {n: first.reached(n) for n in sc.names}
    again = scenario("a start after it", scheduler.TIME_UP, d=late)
    need(was == {n: again.reached(n) for n in sc.names} and 320 < min(was.values()) and max(was.values()) < 64 * 5000, "the time limit: %s" % was)
    for n in sc.names:
        need(not os.path.exists(first.file(n, "deaths.jsonl")) and rows_of(state, n)[-1]["iteration"] * 64 == was[n] and all(r["exact"] is True for r in rows_of(state, n, "resumes.jsonl")), "%s didn't save at the time limit" % n)
    on = scenario("with more time", scheduler.TIME_UP, d={**late, "work_s": 20.0})
    need(all(on.reached(n) > was[n] for n in sc.names) and all(r["exact"] is True and r["lost"] == 0 for n in sc.names for r in rows_of(state, n, "resumes.jsonl")), "it doesn't go on from what the limit saved")
    need(everything() == before, "the stored folder was written to")
    print("smoke: both runs go on from the stored states, through a kill, to the end; after a pause the time limit saved them at %s frames" % sorted(was.values()), flush=True)


def far(scenario, d, work, stored):
    """This experiment, small, with real trainers: a pair of one run that begins from a stored network with every weight and one run from nothing. The first is killed and goes on from its checkpoint as it was
    saved; the second is the run that the same seed gives without a neighbour. A pair that trains in three passes, ending at a mark each time, is to the bit the pair that trains straight through: weights,
    optimizer and random numbers in every kept state, and every log row but its clock; a rate that falls towards a pass's end and a counter that begins anew with a pass, both planted, are noticed. The drift is
    logged and changes nothing; a wrong file begins nothing; a run doesn't go on from another start than it had; a run that hangs is told of and then ends its pair. ``stored``: the state folder of `longer`'s
    stored runs, whose first network at frame 320 is the source. Nothing is written there."""
    at, sc = lambda *p: os.path.join(work, *p), settings.SCALES["smoke-far"]  # noqa: E731
    one, other = sc.names
    everything = lambda: {p: progress.sha256(p) for p in (os.path.join(f, x) for f, _, xs in os.walk(stored) for x in xs)}  # noqa: E731
    before, probe = everything(), os.path.join(stored, "probe.npy")

    def net(old):
        side = context.sidecar(os.path.join(stored, "runs", old), "320")
        path = os.path.join(stored, "runs", old, "snapshots", side["file"])
        return {"key": old, "path": path, "sha256": progress.sha256(path), "snapshot_id": side["snapshot_id"], "probe": probe, "probe_sha256": progress.sha256(probe), "sort": "made up"}

    first_old, second_old = settings.SCALES["smoke-stored"].names
    nets, on = {one: net(first_old)}, {"path": probe, "sha256": progress.sha256(probe)}
    to = lambda end: "smoke-far-%d" % end  # noqa: E731
    base = {**d, "scale": to(640), "start": nets, "carry": {one: start.ALL}, "drift": on}
    began = lambda state, n: progress.read_json(os.path.join(state, "runs", n, "started.json"))  # noqa: E731
    need(sc.early == sc.keep == (320, 640, 960, 1280) and sc.frames(settings.FOUR) == 64 and sc.feed_every == 2, "the smoke's marks: every 5 iterations, which no log line ends at")

    plain = scenario("the same seeds from nothing, with the drift's log", scheduler.DONE, d={**base, "start": None, "carry": None, "state": at("plain")})
    bare = scenario("the same without it", scheduler.DONE, d={**base, "start": None, "carry": None, "drift": None, "state": at("bare")})
    state = at("on")
    s = scenario("a pair: one from the stored network, one from nothing", scheduler.DONE, d={**base, "state": state}, hooks=(one + "-die-7",))
    for name, after in ((one, ["kill"]), (other, [])):
        rows, resumes, first, new = rows_of(state, name), rows_of(state, name, "resumes.jsonl"), began(state, name), began(at("plain"), name)
        need([r["iteration"] for r in rows] == list(range(1, 11)) and rows[0]["lr"] == settings.RATE and s.finished(name) and not s.halted(name), "%s didn't train from its start to its end" % name)
        need([r["cause"] for r in resumes] == after and all(r["exact"] is True for r in resumes), "%s: its starts: %s" % (name, resumes))
        need(all("no_direction_share" in r and 0 <= r["no_direction_share"] <= 1 for r in rows) and all("no_direction_share" in r for r in rows_of(state, name, "feed.jsonl")), "%s: its log lacks the share of decisions without a direction" % name)
        drifts = [rows_of(f, name, "drift.jsonl") for f in (state, at("plain"))]
        need(all([(r["mark"], r["iteration"]) for r in x] == [(100, 2), (320, 5), (640, 10)] and all(0 < r["drift"] < 1 for r in x) for x in drifts), "%s: its drift: %s" % (name, drifts))
        need(not os.path.exists(os.path.join(at("bare"), "runs", name, "drift.jsonl")) and [cut(r) for r in rows_of(at("plain"), name)] == [cut(r) for r in rows_of(at("bare"), name)], "%s: measuring the drift changed the training" % name)
        need(began(at("bare"), name)["weights"] == new["weights"], "%s: the runs from nothing don't begin alike" % name)
        need(sorted(os.listdir(os.path.join(state, "runs", name, "kept"))) == ["320.pt", "640.pt"], "%s: its whole states" % name)
    first, new = began(state, one), began(at("plain"), one)
    need((first["from"], first["source"], first["carry"], first["carried_differences"], first["optimizer"], first["new"]) == (nets[one]["snapshot_id"], first_old, start.ALL, 0, 0, model_none()), "%s: its start: %s" % (one, first))
    need(first["random"] == new["random"] and first["weights"] != new["weights"] and [cut(r) for r in rows_of(state, one)] != [cut(r) for r in rows_of(at("plain"), one)], "%s began or trained as a run from nothing" % one)
    first, new = began(state, other), began(at("plain"), other)
    need((first["from"], first["source"], first["carry"], first["carried_differences"]) == (None, None, None, None) and first["weights"] == new["weights"] and first["random"] == new["random"], "%s, the pair's run from nothing, began otherwise: %s" % (other, first))
    need([cut(r) for r in rows_of(state, other)] == [cut(r) for r in rows_of(at("plain"), other)], "%s, the pair's run from nothing, isn't the run that its seed gives beside another neighbour" % other)
    need(plain.finished(one) and bare.finished(other), "the runs from nothing")

    # Passes: straight through to the last mark, and the same in three passes that each end at a mark. To the bit.
    whole = {**base, "scale": to(1280)}
    scenario("the pair straight through four marks", scheduler.DONE, d={**whole, "state": at("straight")})
    for end in (320, 640, 1280):
        s = scenario("the pair in passes: to frame %d" % end, scheduler.DONE, d={**base, "scale": to(end), "state": at("passes")})
        need(all(s.reached(n) == end for n in sc.names), "a pass didn't end at its mark")
    from gthrun import resume  # imports torch

    from . import model

    def kept(f, n):
        """{a kept whole state's file: the digest of everything in it}. Not the file's own hash: a state saved by a process that had loaded one is written in another order, with the same content."""
        folder, out = os.path.join(at(f), "runs", n, "kept"), {}
        for m in sorted(os.listdir(folder)):
            ck = resume.load_ckpt(os.path.join(folder, m))
            need({"policy", "optimizer", "rng", "device_rng", "iteration", "global_step"} <= set(ck), "%s lacks a part of a whole state: %s" % (m, sorted(ck)))
            out[m] = model.digest_all([ck[k] for k in sorted(ck)])
        return out

    log = lambda f, n, file="curve.jsonl": [cut(r) for r in rows_of(at(f), n, file)]  # noqa: E731
    named = lambda f, n: [(r["iteration"], r["lr"], r["ent_coef"]) for r in rows_of(at(f), n)]  # noqa: E731
    counted = lambda f, n: [(r["iteration"], r["of"], r["counted"], r["games"]) for r in rows_of(at(f), n, "feed.jsonl")]  # noqa: E731
    state_of = lambda f, n: progress.read_json(os.path.join(at(f), "runs", n, "checkpoint.json"))  # noqa: E731
    for name in sc.names:
        need(len(log("straight", name)) == 20 and rows_of(at("straight"), name, "resumes.jsonl") == [] and [r["cause"] for r in rows_of(at("passes"), name, "resumes.jsonl")] == ["pass", "pass"], "%s: the straight run was started again, or the passes weren't two more starts" % name)
        need(named("passes", name) == named("straight", name), "%s: the learning rate or the entropy weight depends on where a pass ends" % name)
        need(sorted(kept("passes", name)) == sorted(kept("straight", name)) == ["1280.pt", "320.pt", "640.pt", "960.pt"], "%s: the frames at which whole states are kept depend on the passes" % name)
        need(counted("passes", name) == counted("straight", name), "%s: what a log line counts depends on where a pass ends" % name)
        need(log("passes", name) == log("straight", name) and log("passes", name, "feed.jsonl") == log("straight", name, "feed.jsonl") and log("passes", name, "drift.jsonl") == log("straight", name, "drift.jsonl"), "%s: a log row differs between the passes and the straight run" % name)
        need(kept("passes", name) == kept("straight", name) and state_of("passes", name)["state"] == state_of("straight", name)["state"], "%s: a kept whole state (weights, optimizer, random numbers) differs between the passes and the straight run" % name)
        need(named("straight", name)[5][1] == settings.RATE + (settings.RATE_THEN - settings.RATE) * 5 * 64 / sc.check, "%s: the rate isn't on its one line" % name)
    for hook, differs, what in (("rate-by-the-end", named, "a rate that falls towards the pass's end"), ("counters-anew", counted, "a counter that begins anew with a pass")):
        for end in (320, 640):
            scenario("%s, planted: to frame %d" % (what, end), scheduler.DONE, d={**base, "scale": to(end), "state": at(hook)}, hooks=(hook,))
        need(all(differs(hook, n) != [x for x in differs("straight", n) if x[0] <= 10] for n in sc.names), "%s isn't noticed" % what)

    # A file with one wrong byte, or another's pictures: nothing begins. Another start under a run that has begun: its trainer refuses every time.
    for what, bad in (("sha256", "0" * 64), ("probe_sha256", "0" * 64), ("path", nets[one]["path"] + "x")):
        scenario("a stored network that isn't the one: %s" % what, "stored network", d={**base, "state": at("spoilt"), "start": {one: {**nets[one], what: bad}}})
        need(not os.path.exists(at("spoilt", "runs")) or not os.listdir(at("spoilt", "runs")), "a run began from a file that isn't the one")
    control.pause(state)  # the course is changed during a pause, as the check-in does it
    control.card_free(state, True)
    for name in sc.names:
        course.until(state, name, 960)
    control.go_on(state)
    control.card_free(state, False)
    s = scenario("on, with the source under the other run", scheduler.DONE, d={**base, "state": state, "start": {other: net(second_old)}, "carry": {other: start.ALL}})
    for name in sc.names:
        halt = s.halted(name)
        need(halt and halt["why"] == "died again and again" and len(rows_of(state, name)) == 10 and "began from" in open(os.path.join(state, "runs", name, "trainer.log"), encoding="utf-8").read(), "%s went on from another start: %s" % (name, halt))

    # The limits are longer than a trainer takes to start on Windows (about 10 s), where shorter ones ended both runs before their first line.
    # A run that hangs: alive, and silent. Told of once, then killed, and its pair ends as a fault; a start after that leaves it alone.
    state = at("hangs")
    t0 = time.time()
    s = scenario("a run hangs", "silence", d={**base, "state": state, "quiet_s": 10.0, "silence_s": 30.0}, hooks=(one + "-hang-4",))
    alarms = [(x["kind"], x["run"]) for x in progress.read_jsonl(os.path.join(state, "alarms.jsonl"))]
    # The other run may be told of too while it starts, with limits as short as these: nothing follows from that word alone.
    need([a for a in alarms if a != ("silence", other)] == [("silence", one), ("halted", one), ("silence", None)] and 30.0 <= time.time() - t0 < 150, "the alarms of a run that hangs: %s" % alarms)
    need(s.halted(one)["why"] == "silent" and len(rows_of(state, one)) == 4 and not s.trainers.running and not s.halted(other), "it wasn't ended, or the other run was blamed")
    again = scenario("a start after it", scheduler.DONE, d={**base, "state": state, "quiet_s": 10.0, "silence_s": 30.0})
    need(len(rows_of(state, one)) == 4 and again.halted(one) and again.finished(other), "a run that hung went on by itself")
    need(everything() == before, "the stored folder was written to")
    by_main(at("by-main"), at("bare"), sc.names)
    print("smoke: a pair of a run from a stored network, with every weight, and a run from nothing, through a kill; three passes are the straight run to the bit, and two planted faults show; wrong files begin nothing; a run that hangs ends its pair", flush=True)


def by_main(runs, straight, names):
    """`main.py --stage train --pair --end` itself, as the job on the PC calls it, on the made-up game (`--made-up`): the first pass to frame 320, a second start without `--resume` that is refused and changes
    nothing, the second pass to 640 with `--resume`, and a start after it. With the pass's scale, time limit, check of the disk and note of its end. ``straight``: the state folder of the same two runs
    from nothing, trained straight to 640 by the scheduler alone: the passes by main.py are those runs, log row for log row."""
    start = lambda end, *more: stage.run_main("--stage", "train", "--pair", "pair1", "--end", str(end), "--exploratory", "--gates-clear", "--device", "cpu", "--ram-cap-gb", "8", "--made-up", runs, *more)  # noqa: E731
    state, done = stage.state_of(runs, "pair1"), lambda end: os.path.exists(os.path.join(runs, stage.DONE % ("pair1", end)))  # noqa: E731
    need(stage.run_main("--stage", "train", "--pair", "pair1", "--end", "320", "--exploratory", "--device", "cpu", "--ram-cap-gb", "8", "--made-up", runs) != 0 and not os.path.exists(state), "a pass began without the supervisor's word")
    need(start(320) == 0 and done(320) and not done(640), "the first pass by main.py didn't end well with its note")
    lines = lambda n: [cut(r) for r in rows_of(state, n)]  # noqa: E731
    first = {n: lines(n) for n in names}
    need(all(len(first[n]) == 5 for n in names) and progress.read_json(os.path.join(state, stage.HOURS))["per_10M_s"] == settings.LIMIT * 3600.0 * stage.MADE_UP_HOURS and os.path.exists(os.path.join(state, "checks.json")), "the first pass: its rows, time limit or checks")
    need(start(640) != 0 and {n: lines(n) for n in names} == first and not done(640), "a second pass without --resume wasn't refused, or changed something")
    need(start(640, "--resume") == 0 and done(640), "the second pass by main.py, with --resume, didn't end well with its note")
    for n in names:
        need(lines(n)[:5] == first[n] and lines(n) == [cut(r) for r in rows_of(straight, n)] and [cut(r) for r in rows_of(state, n, "feed.jsonl")] == [cut(r) for r in rows_of(straight, n, "feed.jsonl")], "%s: two passes by main.py aren't the straight run" % n)
        need([r["cause"] for r in rows_of(state, n, "resumes.jsonl")] == ["pass"] and sorted(os.listdir(os.path.join(state, "runs", n, "kept"))) == ["320.pt", "640.pt"], "%s: its starts or its kept states" % n)
    need(len(progress.read_jsonl(os.path.join(runs, "invocations-pair1.jsonl"))) >= 2 and progress.read_json(os.path.join(state, stage.HOURS))["per_10M_s"] == settings.LIMIT * 3600.0 * stage.MADE_UP_HOURS, "the passes' ledger or their one time limit")
    need(start(640, "--resume") == 0 and all(len(lines(n)) == 10 for n in names), "a start after the pass's end didn't leave it alone")
    print("smoke: main.py --stage train --end, twice: the second pass with --resume goes on from the first, and both are the straight run", flush=True)


def model_none():
    """The digest of no weights: what a start that carries every weight has as its new part (`boss.model.digest` of an empty dict)."""
    import hashlib

    return hashlib.sha256().hexdigest()


def cut(row):
    """A line of curve.jsonl without its clock."""
    return {k: v for k, v in row.items() if k not in ("t", "wall_s", "sps", "sps_recent", "gpu_peak_bytes", "rollout_s", "update_s", "turn_wait_s")}


def two(d, state, beat):
    """A scheduler whose parent is gone still trains when another is started over the same state folder: the new one ends it, and the runs go on as one."""
    d, path = {**d, "state": state}, state + ".json"
    os.makedirs(state)
    with open(os.path.join(state, course.FILE), "w", encoding="utf-8") as f:
        json.dump({"changes": [], "until": {n: 640 if n.startswith("four") else 0 for n in settings.SMOKE.names}}, f)
    progress.write_json(path, d)
    pid = int(subprocess.run([sys.executable, "-c", ORPHAN, sys.executable, "-I", "-B", "-u", "-X", "utf8", stage.MAIN, "--scenario", path], capture_output=True, text=True, check=True).stdout)
    old, runs = psutil.Process(pid), settings.SMOKE.names[:2]
    try:
        end = time.time() + 180
        while not all(len(rows_of(state, n)) >= 3 for n in runs):
            need(old.is_running() and time.time() < end, "the first scheduler doesn't train")
            time.sleep(0.02)
        s, outcome, _, why, _ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
        need(outcome == scheduler.DONE, "the second scheduler ended %s (%s)" % (outcome, why))
        need(not old.is_running() or old.status() == psutil.STATUS_ZOMBIE, "the first scheduler still runs")
    finally:
        if old.is_running():
            old.kill()
    asserts(s, {n: 10 for n in runs})
    for n in runs:
        resumes = rows_of(state, n, "resumes.jsonl")
        need([(r["cause"], r["lost"], r["exact"]) for r in resumes] in ([("left", 0, True)], []) and not os.path.exists(os.path.join(state, "runs", n, "deaths.jsonl")), "%s: %s" % (n, resumes))
    need(any(rows_of(state, n, "resumes.jsonl") for n in runs), "neither run was still training: nothing was tried")
    need(not os.path.exists(os.path.join(state, stage.HOLDER)), "the scheduler's file is still there")
    print("smoke: a second scheduler ends the first, whose trainers save and leave", flush=True)


def starved(scenario, d, state):
    """A trainer that is out of the card's memory every time, at iteration 7: it goes on from its checkpoint (iteration 6), stops for good at the last of `settings.DEATHS`, and the run beside it gets
    to its end. In the speed test the first one ends the test."""
    d, hook = {**d, "state": state}, settings.SMOKE.names[0] + "-always-gpu-memory-7"
    (bad, good), idle = settings.SMOKE.names[:2], settings.SMOKE.names[2:]
    for at in (state, state + "-measure"):
        os.makedirs(at)
        with open(os.path.join(at, course.FILE), "w", encoding="utf-8") as f:
            json.dump({"changes": [], "until": {bad: 640, good: 640, **dict.fromkeys(idle, 0)}}, f)
    s = scenario("a trainer is out of the card's memory again and again", scheduler.DONE, d=d, hooks=(hook,))
    need(s.finished(good) and not s.halted(good) and not os.path.exists(s.file(good, "deaths.jsonl")), "the other run didn't go on")
    asserts(s, {good: 10})
    halt, deaths, resumes = s.halted(bad), rows_of(state, bad, "deaths.jsonl"), rows_of(state, bad, "resumes.jsonl")
    need(halt and halt["why"] == "died again and again", "%s didn't stop: %s" % (bad, halt))
    need([(x["exit_code"], x["checkpoint"]) for x in deaths] == [(settings.GPU_MEMORY_EXIT, 6)] * settings.DEATHS, deaths)
    need([(x["iteration"], x["exact"]) for x in resumes] == [(6, True)] * (settings.DEATHS - 1), resumes)
    alarms = [(x["kind"], x["run"]) for x in progress.read_jsonl(s.ctx.path("alarms.jsonl"))]
    need(alarms == [("death", bad)] * settings.DEATHS + [("halted", bad)], alarms)
    scenario("a speed test out of the card's memory", "card", d={**d, "state": state + "-measure"}, hooks=(hook,), deadline=time.time() + 600)


def measured(scenario, d, state):
    """The speed test's verdict on a run of its own, each reason to fail it, and its end when the time is up or something is wrong: nothing waits for a user there."""
    os.makedirs(state)
    with open(os.path.join(state, course.FILE), "w", encoding="utf-8") as f:
        json.dump({"changes": [], "until": dict.fromkeys(settings.SMOKE.names, 640)}, f)
    d, dies = {**d, "state": state, "deadline": time.time() + 600}, settings.SMOKE.names[0]
    late = scenario("a speed test whose time is up", "time", d={**d, "state": state + "-late"}, deadline=time.time() - 1)
    need(not stage.verdict(late, "time", "x")["passed"], "a speed test without runs passed")
    scenario("a speed test without disk", "disk", d={**d, "state": state + "-disk"}, free_fn=lambda _: 3.9)
    s = scenario("a speed test", scheduler.DONE, d=d, hooks=(dies + "-die-3",))
    # These runs are too short to overlap for sure: their clocks are set so that both make an iteration a second, the second one half a second later, and memory is looked at during that and between the pairs.
    for i, name in enumerate(settings.SMOKE.names):
        path = os.path.join(s.ctx.run_dir(name), "curve.jsonl")
        rows = [{**r, "t": 100.0 * (i // 2) + r["iteration"] + 0.5 * (i % 2)} for r in progress.read_jsonl(path)]
        os.remove(path)
        progress.append(path, *rows)
    os.remove(s.ctx.path("memory.jsonl"))
    progress.append(s.ctx.path("memory.jsonl"), *({"t": t, "gpu_gb": g, "private_gb": 2 * g} for t, g in ((8.0, 3.0), (50.0, 7.0), (105.0, 4.0))))
    words = lambda: " ".join(stage.verdict(s, scheduler.DONE, "", dies)["why"])  # noqa: E731
    # Nor does a game end in each of them: such a run must fail the test, and then an end is written into its feed.
    short = [n for n in settings.SMOKE.names if stage.uncounted(s.ctx.spec.about, rows_of(state, n, "feed.jsonl"))]
    need(all(set(stage.uncounted(s.ctx.spec.about, rows_of(state, n, "feed.jsonl"))) <= {"lost", "over", "scroll_again", "truth", "truth_covered"} for n in short), "what a training of 640 frames never counts: %s" % short)
    need(all("%s: never counted" % n in words() for n in short), words())
    for name in short:
        path = os.path.join(s.ctx.run_dir(name), "feed.jsonl")
        rows = progress.read_jsonl(path)
        rows[-1]["counted"].update(lost=3, over=1, scroll_again=8)
        rows[-1].update(truth=[2.0] * 5, truth_covered=[1.0] * 5)
        os.remove(path)
        progress.append(path, *rows)
    good = stage.verdict(s, scheduler.DONE, "", dies)
    need(good["passed"] and set(good["arms"]) == {"four", "two"}, good)
    for arm, decisions, gpu in (("four", 32, 3.0), ("two", 64, 4.0)):
        x = good["arms"][arm]
        need((x["decisions_per_s"], x["frames_per_s"], x["gpu_gb"], x["ram_gb"], x["hours"]) == (decisions, 128, gpu, 2 * gpu, round(2 * settings.TEN / 128 / 3600, 2)), (arm, x))
    need("killed" in " ".join(stage.verdict(s, scheduler.DONE, "", settings.SMOKE.names[1])["why"]), "a run that wasn't killed passed for one")
    rd = s.ctx.run_dir(dies)
    for name, word in (("times.jsonl", "time log"), (os.path.join("snapshots", "640.json"), "snapshot"), (os.path.join("kept", "640.pt"), "kept"), ("curve.jsonl", "gap")):
        os.rename(os.path.join(rd, name), os.path.join(rd, name + ".away"))
        if name == "curve.jsonl":
            progress.append(os.path.join(rd, name), *progress.read_jsonl(os.path.join(rd, name + ".away"))[:-1])
        need(word in words(), "passed without %s" % name)
        os.replace(os.path.join(rd, name + ".away"), os.path.join(rd, name))
    path = os.path.join(rd, "feed.jsonl")  # a training in which something is never counted
    feed = progress.read_jsonl(path)
    for gone in ("scroll", "scored-steps", "scroll_again", "lost", "over", "weapon_frames:", "truth", "truth_covered"):
        os.remove(path)
        progress.append(path, *({**r, "counted": {k: 0 if k == gone or gone.endswith(":") and k.startswith(gone) else v for k, v in r["counted"].items()}, **({gone: [0.0] * 5} if gone in r else {})} for r in feed))
        need("never counted in toy-back while it trained: %s" % gone in words(), "passed without %s: %s" % (gone, words()))
    os.remove(path)
    need("never counted" in words(), "passed without a feed")
    progress.append(path, *feed)
    need(not words(), words())
    s.ctx.d["device"] = "cuda"
    for peak in (None, settings.GPU_STOP_GB + 0.1):
        s.gpu_peak = peak
        need("GPU memory" in words() and "no GPU times" in words(), "a peak of %s, or a log without the card's times, passed" % peak)
    found = {**good, "inputs": {"src": "a"}, "machine": {"rom": "b"}}
    need(stage.measured(found, {"src": "a"}, {"rom": "b"}) is None, "a good speed test doesn't allow the runs")
    for inputs, machine, x in (({"src": "c"}, {"rom": "b"}, found), ({"src": "a"}, {"rom": "c"}, found), ({"src": "a"}, {"rom": "b"}, {**found, "passed": False})):
        need(stage.measured(x, inputs, machine), "the runs were allowed after other code, on another machine, or after a failure")

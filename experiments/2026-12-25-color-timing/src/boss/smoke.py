"""The smoke, on the made-up game of `boss.toy` on the CPU: all four runs train in their turns, are stopped, killed and paused in every way that can happen and brought back each time, go on past
the check-in with a change of course, and the speed test's verdict is given on them. The scheduler, the trainers and the environments' processes are the real ones. From 2026-12-24-long-run."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

import psutil

from . import alone, context, control, course, games, progress, scheduler, settings, stage

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: what is on Gunbird's pictures, and that both arms play the same game there, shows only in `--stage look` (the Mac).",
    "CUDA: the encoder's own kernels at 12 channels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in `--stage measure` (its device check first).",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files, the priority classes, the launcher and the two buttons' .cmd files differ there. A trainer's kill is tried by `--stage measure`.",
]
LOOKED = {
    "passed": True, "why": [], "blink": {"misses": 0, "misses_before": 1, "decisions_before": 4, "decisions": [1] * 4}, "same": {"differences": 0, "games": 1}, "against_single": {"compared": 1, "different": 0},
    "colours": {"mean": {"n": [1, 1], **{k: {"apart": 1.0, "spreads": 1.0, "ratio": 1.0} for k in ("colour", "grey")}}},
}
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
    for sub in ("state", "two", "starved", "starved-measure", "measure", "waits", "games"):
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state = os.path.join(work, "state")
    d = {"scale": "smoke", "device": "cpu", "state": state, "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "silence_s": 120.0, "deadline": None, "hooks": {}}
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
    # The four stop at iteration 10 (frame 640), the two would go on without end: for the smoke they are told to stop there first.
    os.makedirs(os.path.join(state, "runs", two1), exist_ok=True)
    os.makedirs(os.path.join(state, "runs", two2), exist_ok=True)
    for name in (two1, two2):
        tell("go", name, "--until", str(sc.check))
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
    tested(d, state, os.path.join(work, "games"))
    two(d, os.path.join(work, "two"), run.invocations.beat)
    starved(scenario, d, os.path.join(work, "starved"))
    measured(scenario, d, os.path.join(work, "measure"))
    print("smoke: what it stands in for\n" + "\n".join("  - " + x for x in STUBS), flush=True)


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
        marks = [192, 320] + [640 * k for k in range(1, n // 10 + 1)]
        have = sorted(int(f[:-5]) for f in os.listdir(os.path.join(rd, "snapshots")) if f.endswith(".json"))
        need(have == marks, "%s: snapshots at %s, not %s" % (name, have, marks))
        for m in marks:
            side = context.sidecar(rd, str(m))
            need(side["frames"] == m and side["arm"] == arm.name and os.path.exists(os.path.join(rd, "snapshots", side["file"])), side)
        need(sorted(os.listdir(os.path.join(rd, "kept"))) == sorted("%d.pt" % m for m in marks[2:]), "%s: the kept checkpoints" % name)
        feed = rows_of(s.ctx.state, name, "feed.jsonl")
        need([r["iteration"] for r in feed] == list(range(2, n + 1, 2)), "%s: its feed" % name)
        frames = sum(v for r in feed for k, v in r["counted"].items() if k in ("frames_before", "frames_at", "frames_after"))
        need(0 < frames <= 64 * n and any(r["counted"].get("presses_before") for r in feed), "%s: frames of play %s of %d" % (name, frames, 64 * n))
        resumes = rows_of(s.ctx.state, name, "resumes.jsonl")
        need(all(r["exact"] in (True, None) for r in resumes), "%s: a load that wasn't exact" % name)
        times = [r for r in rows_of(s.ctx.state, name, "times.jsonl") if r.get("kind") == "iteration"]
        its, whole = [r["iteration"] for r in times], list(range(1, n + 1))  # a kill loses the last lines of this log, which are written late
        ends = its[-1] == n or os.path.exists(os.path.join(s.ctx.state, "hooks", "%s-between-%d" % (name, n)))  # killed at the very end, nothing is played again
        need(its == whole or resumes and its == sorted(set(its)) and ends, "%s: its time log: %s" % (name, its))
        out[name] = [(r["lr"], r["ent_coef"]) for r in rows]
    return out


def tested(d, trained, state):
    """The test games of the snapshots the runs left: those due and no others, by real workers; one that dies is tried again, one that always does stops it, and the next start plays only what is missing."""
    of, log = context.Context({**d, "state": trained}), lambda _: None
    make = lambda *hooks: context.Context({**d, "state": state, "hooks": dict.fromkeys(hooks, 1)})  # noqa: E731
    calm = lambda _: None  # noqa: E731
    due = {"%s-%s" % (n, m) for n in of.runs for m in of.scale.tested(n, max(r["frames"] for r in rows_of(trained, n)))}
    need("two-seed1-320" in due and "four-seed1-320" not in due and "four-seed2-1280" in due and "four-seed1-1280" not in due, due)
    for free, memory in ((3.9, 1.0), (500.0, 4.1)):
        try:
            games.catch_up(make(), of, log=log, each=2, guard=lambda f, a=free, b=memory: games.look(f, lambda _: a, lambda: b))
        except games.Stop:
            continue
        raise AssertionError("the games went on past a limit: %s" % ((free, memory),))
    first, second = "four-seed1-192-1000", "four-seed1-192-1001"
    try:
        games.catch_up(make("always-worker-dies-" + second), of, log=log, each=2, guard=calm)
    except games.Stop as e:
        need("1 games failed" in str(e), e)
    else:
        raise AssertionError("a game that always fails was passed over")
    kept = os.path.join(state, "games", "four-seed1-192", "1000.json")
    was = os.stat(kept).st_mtime_ns
    side_games = [n + "-640-no-bomb" for n in of.runs]
    done = games.catch_up(make("worker-dies-" + second), of, log=log, each=2, guard=calm)
    need(sorted(done) == sorted([*due, *side_games]) and done[-len(side_games) :] == sorted(side_games) and os.path.exists(os.path.join(state, "hooks", "worker-dies-" + second)), "played %s, not %s and then %s" % (done, sorted(due), side_games))
    need(os.stat(kept).st_mtime_ns == was and games.catch_up(make(), of, log=log, each=2, guard=calm) == [], "what was there was played again (%s)" % first)
    for name in due:
        got = progress.read_json(os.path.join(state, "measured", name + ".json"))
        each = [progress.read_json(os.path.join(state, "games", name, "%d.json" % s)) for s in (1000, 1001)]
        need(got["games"] == 2 and got["minutes_in_play"] > 0 and got["ships"] == sum(g["terms"]["ships_before"] + g["terms"]["ships_at"] + g["terms"]["ships_after"] for g in each), got)
        need(all(g["truncated"] or g["terms"]["over"] == 1 and got["ships"] > 0 for g in each), each)
    counts = {games.MEASURED: [0, 0], games.NO_BOMB: [0, 0]}
    for name in side_games:
        for kind, folder in ((games.MEASURED, name[: -len("-no-bomb")]), (games.NO_BOMB, name)):
            for s in (1000, 1001):
                got = progress.read_json(os.path.join(state, "games", folder, "%d.json" % s))
                counts[kind] = [a + got[k] for a, k in zip(counts[kind], ("bombs_wanted", "bombs_given"))]
    (wanted, given), (wanted_without, given_without) = counts.values()
    need(wanted == given > 0 and wanted_without > 0 == given_without, "decisions for a bomb, and those the game got: %s" % counts)
    until_a_bomb(of, make())
    # The plan's games go first, also when they become due while games without bombs are played.
    again, normal = os.path.join(state, games.NO_BOMB, "four-seed1-640.json"), os.path.join(state, games.MEASURED, "two-seed2-640.json")
    os.remove(again)
    shutil.rmtree(os.path.join(state, "games", "four-seed1-640-no-bomb"))
    due_now = [lambda: os.remove(normal)]
    need(games.catch_up(make(), of, log=log, each=2, guard=lambda _: due_now.pop()() if due_now else None) == ["two-seed2-640", "four-seed1-640-no-bomb"], "the plan's games had to wait")
    path = os.path.join(state, games.TOLD)
    told = progress.read_jsonl(path)
    os.remove(path)
    progress.append(path, *told[:-1])  # stopped between the last summary and its note
    need(games.catch_up(make(), of, log=log, each=2, guard=calm) == [] and [r["text"] for r in progress.read_jsonl(path)] == [r["text"] for r in told], "a lost note didn't come, or one came twice")
    need(len(told) == len(due) + len(side_games) and sum("dead bomb button" in r["text"] for r in told) == len(side_games) and sum("By the plan's marks" in r["text"] for r in told) == 1 and "Equal hours" in "".join(r["text"] for r in told), told)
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
    os.remove(os.path.join(state, "measured", "two-seed2-640.json"))
    shutil.rmtree(os.path.join(state, "games", "two-seed2-640"))
    try:
        games.catch_up(make(), of, log=log, each=2, guard=calm)
    except games.Stop as e:
        need("reference outputs" in str(e), e)
    else:
        raise AssertionError("a snapshot with other weights was played")
    finally:
        os.replace(path + ".good", path)
    print("smoke: the test games: %d snapshots, a worker that dies, the limits, and a snapshot with other weights" % len(due), flush=True)


def until_a_bomb(of, ctx):
    """A game without bombs is the normal one of its seed up to the first decision that chose a bomb, and then another; and what the game gets differs from what was chosen by the bomb alone."""
    from boss import env, play

    shot, bomb, to = env.holds(ctx.spec, settings.SHOT_SLOT), env.holds(ctx.spec, settings.BOMB_SLOT), env.released(ctx.spec)
    need(all(shot[a] == shot[b] and not bomb[b] and (bomb[a] or a == b) for a, b in enumerate(to)) and len({(b, bool(bomb[a])) for a, b in enumerate(to)}) == len(to), to)
    made, Watched = [], play.Watched

    class Kept(Watched):
        def begin(self, *a):
            super().begin(*a)
            made.append(self)

    play.Watched = Kept
    try:
        for run in ("four-seed1", "two-seed1"):
            side = context.sidecar(of.run_dir(run), "640")
            job = {"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": os.path.join(of.run_dir(run), "snapshots", side["file"]), "snapshot_id": side["snapshot_id"], "probe": of.path("probe.npy"), "seed": 1000, "die": None}
            for without in (False, True):
                play.play({**job, "no_bomb": without})
            usual, dead = made[-2:]
            n = usual.wanted[0]
            need(dead.wanted[0] == n and usual.rows[:n] == dead.rows[:n] and usual.rows != dead.rows, "%s: the games part before the first bomb (row %d), or never" % (run, n))
    finally:
        play.Watched = Watched


ORPHAN = "import subprocess, sys; print(subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)"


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
    good = stage.verdict(s, scheduler.DONE, "", dies)
    need(good["passed"] and set(good["arms"]) == set(settings.ARMS), good)
    for arm, decisions, gpu in (("four", 32, 3.0), ("two", 64, 4.0)):
        x = good["arms"][arm]
        need((x["decisions_per_s"], x["frames_per_s"], x["gpu_gb"], x["ram_gb"], x["hours"]) == (decisions, 128, gpu, 2 * gpu, round(160e6 / 128 / 3600, 2)), (arm, x))
    need("killed" in " ".join(stage.verdict(s, scheduler.DONE, "", settings.SMOKE.names[1])["why"]), "a run that wasn't killed passed for one")
    rd = s.ctx.run_dir(dies)
    for name, word in (("times.jsonl", "time log"), (os.path.join("snapshots", "640.json"), "snapshot"), (os.path.join("kept", "640.pt"), "kept"), ("curve.jsonl", "gap")):
        os.rename(os.path.join(rd, name), os.path.join(rd, name + ".away"))
        if name == "curve.jsonl":
            progress.append(os.path.join(rd, name), *progress.read_jsonl(os.path.join(rd, name + ".away"))[:-1])
        need(word in words(), "passed without %s" % name)
        os.replace(os.path.join(rd, name + ".away"), os.path.join(rd, name))
    s.ctx.d["device"] = "cuda"
    for peak in (None, settings.GPU_STOP_GB + 0.1):
        s.gpu_peak = peak
        need("GPU memory" in words() and "no GPU times" in words(), "a peak of %s, or a log without the card's times, passed" % peak)
    found = {**good, "inputs": {"src": "a"}, "machine": {"rom": "b"}}
    need(stage.measured(found, {"src": "a"}, {"rom": "b"}) is None, "a good speed test doesn't allow the runs")
    for inputs, machine, x in (({"src": "c"}, {"rom": "b"}, found), ({"src": "a"}, {"rom": "c"}, found), ({"src": "a"}, {"rom": "b"}, {**found, "passed": False})):
        need(stage.measured(x, inputs, machine), "the runs were allowed after other code, on another machine, or after a failure")

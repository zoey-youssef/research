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

from . import alone, blind, context, control, course, games, marks, pausing, progress, reading, scheduler, settings, shared, stage, strength, teaching

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that Gunhed is read and paid right, and Gunbird as before, shows only in `--stage look` (the Mac).",
    "CUDA: the encoder's own kernels at 12 channels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in `--stage measure` (its device check first).",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files, the priority classes, the launcher and the two buttons' .cmd files differ there. A trainer's kill is tried by `--stage measure`.",
]
_GAMES = {"games": 1, "steps": 1, "covered": 1, "paid_there": 0, "different": 0, "stops": 1, "over": 0, "most": 1, "lost": 1, "new_ground": 1.0, "read_otherwise": 0, "first": []}
LOOKED = {"passed": True, "why": [], "untaught": {"differences": 0, "iterations": 1}, "two_games": {"differences": 0, "iterations": 1}, "control": {"differences": 0, "games": 1, "decisions": 1}, "stored": {"credits": 1, "steps": 1, "different": 0, "paid": 1.0}, "gunhed": {"four": {"random": _GAMES, "still": _GAMES}}, "alike": {"differences": 0}}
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


FOLDERS = ("state", "two", "starved", "starved-measure", "measure", "measure-late", "measure-disk", "waits", "games", "drops", "together", "taught", "taught-not", "branch", "branch-spoilt", "stored", "sides", "sides-speed", "sides-stop", "sides-spoilt", "sides-hours", "stops", "three", "three-taught", "three-stop", "three-memory", "pausing", "pausing-live", "pausing-measure")
"""What the smoke makes in its folder, 0.8 GB in all."""


def clear(work):
    """Takes them away: before a smoke, and after one that passed. One that failed leaves them, to be looked at."""
    for sub in FOLDERS:
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)


def run(run):
    work, sc = run.work, settings.SMOKE
    clear(work)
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
    together(scenario, d, os.path.join(work, "together"))
    taught(scenario, d, os.path.join(work, "taught"), os.path.join(work, "together"))
    three(scenario, d, os.path.join(work, "three"))
    branched(scenario, d, os.path.join(work, "taught"), os.path.join(work, "branch"))
    stopped(d, os.path.join(work, "stops"), run.invocations.beat)
    sides(scenario, d, work)
    two(d, os.path.join(work, "two"), run.invocations.beat)
    starved(scenario, d, os.path.join(work, "starved"))
    measured(scenario, d, os.path.join(work, "measure"))
    clear(work)
    left = sorted(x for x in os.listdir(work) if os.path.isdir(os.path.join(work, x)))
    need(not left, "the smoke leaves folders behind: %s" % left)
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
        need(sorted(os.listdir(os.path.join(rd, "kept")) if os.path.isdir(os.path.join(rd, "kept")) else []) == sorted("%d.%s" % (m, x) for m in marks if m % 640 == 0 for x in ("pt", "json")), "%s: the kept checkpoints" % name)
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


def together(scenario, d, state):
    """What this experiment does: each run plays two games, `toy` in one group and `toy-back` in the other. A trainer is killed, the user pauses, and both runs go on exactly; every count is with its game;
    the speed test's verdict reads both games; then the test games of each game by itself, with a snapshot of the shared network."""
    pair = ["toy-back", "toy"]
    d = {**d, "scale": "smoke-games", "state": state, "games": pair}
    names = settings.SCALES["smoke-games"].names
    s = scenario("one network on two games", scheduler.DONE, d=d, hooks=(names[0] + "-die-5", names[1] + "-pause-7"), paused=(control.USER,))
    for name in names:
        rows, feed, resumes = (rows_of(state, name, f) for f in ("curve.jsonl", "feed.jsonl", "resumes.jsonl"))
        need([r["iteration"] for r in rows] == list(range(1, 11)) and [r["frames"] for r in rows] == [64 * k for k in range(1, 11)], "%s: a gap or a repeat" % name)
        need(resumes and all(r["exact"] is True for r in resumes), "%s: %s" % (name, resumes))
        need(all(list(r["by_game"]) == pair and all(x["frames"] == r["frames"] // 2 for x in r["by_game"].values()) and -1.001 <= r["grad_cos"] <= 1.001 for r in rows), "%s: its games' rows" % name)
        need(all(x["grad_norm"] > 0 and x["entropy"] > 0 and x["adv_std"] > 0 and x["entropy_bomb"] is not None for r in rows for x in r["by_game"].values()) and rows[3]["by_game"]["toy"]["grad_critic"] > 0, "%s: a game's numbers are missing" % name)
        back, toy = (progress.of_game(feed, g) for g in pair)
        add = lambda x, k: sum(r["counted"].get(k, 0) for r in x)  # noqa: E731
        need(add(back, "scroll_again") > 0 == add(toy, "scroll_again") and add(back, "frames_mini") > 0 == add(toy, "frames_mini"), "%s: a count went to the other game" % name)
        need(all(add(feed, k) == add(back, k) + add(toy, k) for k in ("scroll", "frames_before", "lost", "scroll_again")), "%s: the games don't add up" % name)
        need([r["frames"] for r in toy] == [64 * k for k in range(1, 6)] and all(r["games"]["games"] == a["games"]["games"] + b["games"]["games"] for r, a, b in zip(feed, back, toy)), "%s: its feed" % name)
        need({e["env"]: e["game_name"] for e in rows_of(state, name, "episodes.jsonl")}.items() <= {0: "toy-back", 1: "toy"}.items(), "%s: a game's end has another game's name" % name)
        need(sorted(os.listdir(os.path.join(state, "runs", name, "kept"))) == ["128.json", "128.pt", "320.json", "320.pt", "640.json", "640.pt"], "%s: the kept checkpoints" % name)
        need([("angles" in r) for r in rows] == [k % 4 == 0 for k in range(1, 11)] and [bool(r["angles"]) for r in feed] == [False, True, False, True, False] and feed[1]["angles"] == rows[3]["angles"], "%s: its angles" % name)
    need(not [w for w in stage.verdict(s, scheduler.DONE, "")["why"] if "never counted" not in w and "side by side" not in w], stage.verdict(s, scheduler.DONE, "")["why"])
    of = context.Context(d)
    for game in pair:
        ctx = context.Context(games.one_game({**d, "state": os.path.join(state, "games", game)}, game))
        done = games.catch_up(ctx, of, log=lambda _: None, each={k: 1 for k in games.KINDS}, guard=lambda _: None)
        got = games.summaries(ctx)
        need(len(done) == len(got) == 8 and all(x["game"] == game and x["along"] == pair and x["minutes_in_play"] > 0 for x in got), (done, got))
        need(all(game in r["text"] for r in progress.read_jsonl(ctx.path(games.TOLD))) and not os.path.exists(ctx.path("drops")), "the notes of %s" % game)


def taught(scenario, d, state, made):
    """What this experiment does: the snapshots of the runs in ``made`` teach new ones. A trainer is killed and the user pauses while they pull; both runs go on exactly, on to the pull's floor; the early look
    lets one start pass, and pauses the runs of another, in which every game fails in both, until a person says otherwise."""
    pair, runs = ["toy-back", "toy"], settings.SCALES["smoke-games"].names
    files = teaching.choose({g: {"640": made, "320": None} for g in pair}, runs, {g: ("320", "640") for g in pair})
    need(all(x["of"] != run for run, games_ in files.items() for x in games_.values()), files)
    need(all(x["mark"] == "640" for games_ in files.values() for x in games_.values()), files)
    for what, under, hooks, paused in (("teachers", 1e9, (runs[0] + "-die-5", runs[1] + "-pause-3"), (control.USER,)), ("teachers that aren't followed", 0.0, (), (teaching.WHY,))):
        at = state + ("-not" if under == 0 else "")
        shutil.rmtree(at, ignore_errors=True)
        s = scenario(what, scheduler.DONE, d={**d, "scale": "smoke-games", "state": at, "games": pair, "teach": {"files": files, "weight": 1.0, "floor": teaching.FLOOR, "under": under}, "stops": {"games": {"toy": 1e9}, "over": 96}}, hooks=hooks, paused=paused)
        for name in runs:
            rows, feed = rows_of(at, name), rows_of(at, name, "feed.jsonl")
            need([r["iteration"] for r in rows] == list(range(1, 11)) and all(r["exact"] is True for r in rows_of(at, name, "resumes.jsonl")), "%s: a gap, a repeat or a load that wasn't exact" % name)
            for game in pair:
                own = [r["by_game"][game] for r in rows]
                need([x["pull_weight"] for x in own] == [max(0.25, 1 - k / 8) for k in range(10)], "%s: the pull's weight in %s: %s" % (name, game, [x["pull_weight"] for x in own]))
                need(all(x["pull_distance"] > 0 < x["pull_even"] for x in own) and own[3]["grad_pull"] > 0, "%s: its distance in %s" % (name, game))
                short = progress.of_game(feed, game)
                need(abs(short[0]["pull_distance"] - (own[0]["pull_distance"] + own[1]["pull_distance"]) / 2) < 1e-12 and short[-1]["pull_distance"] > 0, "%s: the feed's distance" % name)
            found = progress.read_json(os.path.join(at, "runs", name, teaching.FOUND))
            need(found["passed"] == (under > 0) and found["frames"] == 448 and os.path.exists(os.path.join(at, "runs", name, teaching.SEEN)), found)
        alarms = [r["run"] for r in progress.read_jsonl(os.path.join(at, "alarms.jsonl")) if r["kind"] == teaching.WHY] if os.path.exists(os.path.join(at, "alarms.jsonl")) else []
        need(sorted(alarms, key=str) == ([] if under else sorted([None, *runs], key=str)), alarms)
        look = progress.read_json(os.path.join(at, "stop", "four-192.json"))  # the early stop's mark, far away: they went on to their end
        need(look["stop"] is False and look["mark"] == "192" and not os.path.exists(os.path.join(at, "drops")), look)
    of = {**d, "scale": "smoke-games", "games": pair}
    need(len(teaching.hashes(files)) == 8 and not s.halted(runs[0]) and context.Context({**of, "state": state}).names == pair, files)


def three(scenario, d, state):
    """This experiment, small: one network on three games, a third of every minibatch each, first untaught, then taught by those; a trainer is killed and the user pauses, and both runs go on exactly; every game has its own numbers, its own teacher
    of the other seed, and every pair of games its angle; the early stop lets one start pass, and ends another for one game of the three; then the test games of each."""
    toys, sc = ["toy-back", "toy", "toy-third"], settings.SCALES["smoke-three"]
    names, d = sc.names, {**d, "scale": "smoke-three", "games": toys}
    need(sc.frames(settings.FOUR) == 96 and sc.batch(settings.FOUR) // 2 % sc.part, "not the training's case: a minibatch that isn't whole parts")
    scenario("one network on three games", scheduler.DONE, d={**d, "state": state})
    files = teaching.choose({g: {"960": state} for g in toys}, names, {g: ("960",) for g in toys})
    teach = {"files": files, "weight": 1.0, "floor": teaching.FLOOR, "under": 1e9}
    taught = {**d, "state": state + "-taught", "teach": teach, "stops": {"games": {"toy": 1e9, "toy-third": 1e9}, "over": 96}}
    s = scenario("taught in all three", scheduler.DONE, d=taught, hooks=(names[0] + "-die-5", names[1] + "-pause-3"), paused=(control.USER,))
    parts = {"cross", "0", "1", "2", "0-1", "0-2", "1-2"}
    for name in names:
        rows, feed = (rows_of(taught["state"], name, f) for f in ("curve.jsonl", "feed.jsonl"))
        need([(r["iteration"], r["frames"]) for r in rows] == [(k, 96 * k) for k in range(1, 11)] and all(r["exact"] is True for r in rows_of(taught["state"], name, "resumes.jsonl")), "%s: a gap, a repeat or a load that wasn't exact" % name)
        for r in rows:
            need(list(r["by_game"]) == toys and all(x["frames"] == r["frames"] // 3 and x["grad_norm"] > 0 and x["pull_distance"] > 0 < x["pull_even"] for x in r["by_game"].values()), "%s: its games' rows" % name)
            need({x["pull_weight"] for x in r["by_game"].values()} == {max(0.25, 1 - (r["iteration"] - 1) / 8)}, "%s: the pull's weight" % name)
            need(abs(r["grad_cos"] - sum(r["grad_cos_" + p] for p in ("0-1", "0-2", "1-2")) / 3) < 1e-6 and ("angles" in r) == (r["iteration"] % 4 == 0), "%s: its angles" % name)
        need({k.split("/")[1] for k in rows[3]["angles"]} == parts and feed[1]["angles"] == rows[3]["angles"] and feed[1]["grad_cos_0-2"] == (rows[2]["grad_cos_0-2"] + rows[3]["grad_cos_0-2"]) / 2, "%s: the angles of every pair" % name)
        need({e["env"]: e["game_name"] for e in rows_of(taught["state"], name, "episodes.jsonl")}.items() <= dict(enumerate(toys)).items(), "%s: a game's end has another game's name" % name)
        add = lambda g, k, feed=feed: sum(r["counted"].get(k, 0) for r in progress.of_game(feed, g))  # noqa: E731
        need(add("toy", "scroll_again") == 0 < min(add("toy-back", "scroll_again"), add("toy-third", "scroll_again")), "%s: a count went to another game" % name)
        given = progress.read_json(os.path.join(taught["state"], "runs", name, "job.json"))["ctx"]["teach"]["files"][name]
        need(sorted(given) == sorted(toys) and {x["of"] for x in given.values()} == set(names) - {name}, "%s: its teachers" % name)
    look = progress.read_json(os.path.join(taught["state"], "stop", "four-288.json"))
    need(look["stop"] is False and set(look["lost"]) == {"toy", "toy-third"} and marks.due(s.ctx) == sc.tests, look)
    s = scenario("three games, one of which stops both", scheduler.DONE, d={**taught, "state": state + "-stop", "stops": {"games": {"toy": 1e9, "toy-third": 0.0}, "over": 96}})
    look = progress.read_json(os.path.join(state + "-stop", "stop", "four-288.json"))
    need(look["stop"] and look["bad"] == ["toy-third"] and all(s.dropped(n) and 288 <= s.reached(n) <= 960 for n in names), look)
    # The memory test's parts, on these runs: the CPU has no card to read, and then it doesn't say that it fits.
    parts = stage.side_by_sides([{**taught, "state": state + "-memory"}], lambda: None, free_fn=lambda _: 500.0)["smoke-three"]
    need(parts["outcome"] == scheduler.DONE and parts["private_peak_gb"] > 0.1 < min(parts["private_by_gb"].values()) and parts["arms"]["four"]["decisions_per_s"] > 0 and parts["fits"] == ["the card: None GB, the limit is 9"], parts)
    good = {**parts, "gpu_peak_gb": 8.9, "private_peak_gb": 22.4, "ram_cap_gb": 24.0}
    need(not stage.fits(good) and all(len(stage.fits({**good, **x})) == 1 for x in ({"gpu_peak_gb": 9.1}, {"private_peak_gb": 22.6}, {"arms": {}}, {"outcome": "time"})), "what the memory test says")
    of = context.Context(taught)
    for game in toys:
        ctx = context.Context(games.one_game({**taught, "state": os.path.join(taught["state"], "games", game)}, game))
        done = games.catch_up(ctx, of, log=lambda _: None, each={k: 1 for k in games.KINDS}, guard=lambda _: None)
        got = games.summaries(ctx)
        need(len(done) == len(got) and {x["mark"] for x in got} == {"480", "960"} and all(x["game"] == game and x["along"] == toys and x["minutes_in_play"] > 0 for x in got), (done, got))
    print("smoke: three games in one network, taught, killed, paused and stopped", flush=True)


def branched(scenario, d, was, state):
    """The states kept on the way are whole: put back in their place, one from the falling pull and one from its floor, they load as what the run was at that moment (its weights, its optimizer, its random state,
    by the hash taken then), and the run goes on to its end, with new games as after every start. One whose optimizer has a wrong number is refused, every time, until the run stops."""
    from gthrun import resume

    names, ctx = settings.SCALES["smoke-games"].names, progress.read_json(os.path.join(was, "runs", "four-seed1", "job.json"))["ctx"]
    for at, spoilt in ((state, False), (state + "-spoilt", True)):
        shutil.copytree(was, at)
        for name, mark in zip(names, ("128", "320")):
            rd = os.path.join(at, "runs", name)
            for x in ("pt", "json"):
                shutil.copy(os.path.join(rd, "kept", "%s.%s" % (mark, x)), os.path.join(rd, "checkpoint." + x))
            os.remove(os.path.join(rd, "resumes.jsonl"))
            if spoilt:
                path = os.path.join(rd, "checkpoint.pt")
                whole = resume.load_ckpt(path)
                next(iter(whole["optimizer"]["state"].values()))["exp_avg"].view(-1)[0] += 1
                resume.save_ckpt(path, whole)
        s = scenario("on from the kept states%s" % (", spoilt" if spoilt else ""), scheduler.DONE, d={**ctx, "state": at, "hooks": {}})
        for name, first in zip(names, (2, 5)):
            resumes, rows = rows_of(at, name, "resumes.jsonl"), rows_of(at, name)
            need({r["iteration"] for r in resumes} == {first} and {r["exact"] for r in resumes} == {not spoilt}, "%s from its kept state: %s" % (name, resumes))
            need(bool(s.halted(name)) == spoilt and len(resumes) == (settings.DEATHS if spoilt else 1), "%s from its kept state, spoilt or not: %s" % (name, s.halted(name)))
            need(len(rows) == (first if spoilt else 10) and rows[:first] == rows_of(was, name)[:first], "%s: its log from its kept state" % name)
            need(spoilt or [r["by_game"]["toy"]["pull_weight"] for r in rows] == [max(teaching.FLOOR, 1 - k / 8) for k in range(10)], "%s: its pull from its kept state" % name)
    print("smoke: both runs go on from the states kept at 128 and 320 frames; with one wrong number in the optimizer they are refused", flush=True)


def sides(scenario, d, work):
    """This experiment, small: two taught runs are stored whole; from each of the two states one run whose pull falls to 0 and one whose pull stays. Trainers are killed, and all is exact; both sides are one network until
    the pull falls, unless a pause gave them other games; the early stop ends the first pair and with it the second at the same mark; a spoilt state is refused; the time limit saves the runs and ends every later start."""
    at, sc, pair = lambda *p: os.path.join(work, *p), settings.SCALES["smoke-sides"], ["toy-back", "toy"]  # noqa: E731
    old, (a1, a2, b1, b2) = settings.SCALES["smoke-stored"].names, sc.names
    files = teaching.choose({g: {"640": at("together")} for g in pair}, old, {g: ("640",) for g in pair})
    teach = {"files": files, "weight": 1.0, "floor": teaching.FLOOR, "under": 1e9}
    scenario("the runs whose states are stored", scheduler.DONE, d={**d, "scale": "smoke-stored", "state": at("stored"), "games": pair, "teach": teach})
    kept = {n: at("stored", "runs", n, "kept", "640") for n in old}
    states = {n: {"sha256": progress.sha256(p + ".pt"), "state": progress.read_json(p + ".json")["state"]} for n, p in kept.items()}
    base = {**d, "scale": "smoke-sides", "games": pair, "teach": teach, "began": {"state": at("stored"), "mark": "640", "states": states}, "stops": {"games": {"toy": 1e9}, "over": 96}}
    state = at("sides")
    s = scenario("both sides from the stored states", scheduler.DONE, d={**base, "state": state}, hooks=(a1 + "-die-15", b1 + "-die-17"))  # after the sides part: every start begins new games, so a kill before that would make them differ
    side = lambda n, m, where=state: context.sidecar(os.path.join(where, "runs", n), m)  # noqa: E731
    word = lambda n, where=state: progress.read_json(os.path.join(where, "runs", n, shared.SAME))  # noqa: E731
    for name in sc.names:
        rows, was, resumes = rows_of(state, name), rows_of(at("stored"), settings.stored_name(name)), rows_of(state, name, "resumes.jsonl")
        need([r["iteration"] for r in rows] == list(range(1, 20)) and rows[:10] == was, "%s: its log doesn't go on from the stored one" % name)
        need([(r["cause"], r["iteration"]) for r in resumes][0] == ("stored", 10) and all(r["exact"] is True for r in resumes), "%s: its starts: %s" % (name, resumes))
        need(all(abs(r["lr"] - (settings.RATE + (settings.RATE_THEN - settings.RATE) * k / 20)) < 1e-12 for k, r in enumerate(rows)), "%s: the learning rate left its old line" % name)
        want = [0.25] * 19 if name.startswith("kept") else [0.25] * 13 + [0.1875, 0.125, 0.0625, 0, 0, 0]
        need([r["by_game"]["toy"]["pull_weight"] for r in rows[8:]] == want[8:], "%s: its pull %s" % (name, [r["by_game"]["toy"]["pull_weight"] for r in rows]))
        need([k + 1 for k, r in enumerate(rows) if k > 9 and r["by_game"]["toy"].get("teacher_distance") is not None] == [12, 16] and rows[-1]["by_game"]["toy"]["pull_distance"] is None if name.startswith("let-go") else True, "%s: the distance to its teacher" % name)
        feed = rows_of(state, name, "feed.jsonl")
        need([r["iteration"] for r in feed] == list(range(2, 19, 2)) and progress.of_game(feed, "toy")[5]["teacher_distance"] > 0, "%s: its feed" % name)
        need(sorted(f for f in os.listdir(os.path.join(state, "runs", name, "kept")) if f.endswith(".pt")) == ["1024.pt", "1216.pt", "768.pt"], "%s: its whole states" % name)
        need(sorted(int(f[:-5]) for f in os.listdir(os.path.join(state, "runs", name, "snapshots")) if f.endswith(".json")) == list(sc.early), "%s: its networks" % name)
    for a, b in ((a1, b1), (a2, b2)):
        whole = [progress.read_json(os.path.join(state, "runs", n, "kept", "768.json"))["state"] for n in (a, b)]
        need(word(b)["same"] is True and word(b)["with"] == a and whole[0] == whole[1] and side(a, "768")["network"] == side(b, "768")["network"] and side(a, "896")["network"] != side(b, "896")["network"], "%s and %s: %s" % (a, b, word(b)))
        need(not os.path.exists(os.path.join(state, "runs", a, shared.SAME)), "the side that lets go was compared")
    need(side(a1, "768")["network"] != side(a2, "768")["network"], "two seeds are one network")
    need(sorted(os.listdir(os.path.join(state, "stop"))) == ["let-go-1088.json", "let-go-1152.json"] and not os.path.exists(os.path.join(state, "drops")), "the early looks: %s" % os.listdir(os.path.join(state, "stop")))
    need(marks.due(s.ctx) == sc.tests, "the networks that are read: %s" % (marks.due(s.ctx),))
    # The speed test from the same states: it writes its logs at other iterations than the stored training did, and one trainer is killed.
    state = at("sides-speed")
    s = scenario("the speed test from the stored states", scheduler.DONE, d={**base, "scale": "smoke-speed", "state": state}, hooks=(a1 + "-die-14",))
    why = lambda dies=a1: [w for w in stage.verdict(s, scheduler.DONE, "", dies)["why"] if "never counted" not in w and "side by side" not in w]  # noqa: E731
    need(not why() and [r["iteration"] for r in rows_of(state, a2, "feed.jsonl")] == [2, 4, 6, 8, 10, 12, 15], "the speed test: %s; %s" % (why(), [r["iteration"] for r in rows_of(state, a2, "feed.jsonl")]))
    need(any("was killed" in w for w in why(a2)), "a run that wasn't killed passed for one")
    path = s.file(a2, "resumes.jsonl")
    with open(path, encoding="utf-8") as f:
        good = f.read()
    progress.write_text(path, good.replace('"stored"', '"kill"'))
    need(any("didn't begin with the stored state" in w for w in why()), "a start from elsewhere passed")
    progress.write_text(path, good)
    # Every agent loses enough: both that let go stop, and the kept pair ends at the same mark. A kill before the pulls part gives one side other games. (A pause takes effect a moment later, so it comes after the mark.)
    state = at("sides-stop")
    s = scenario("the early stop, a kill before the sides part and a pause after", scheduler.DONE, d={**base, "state": state, "stops": {"games": {"toy": 0.0}, "over": 96}}, hooks=(b2 + "-die-11", b2 + "-pause-14"), paused=(control.USER,))
    need(all(s.dropped(n) and 1088 <= s.reached(n) <= 1216 for n in (a1, a2)) and all(s.reached(n) == 1088 and s.finished(n) and not s.dropped(n) for n in (b1, b2)), "the ends: %s" % {n: s.reached(n) for n in sc.names})
    need(os.listdir(os.path.join(state, "stop")) == ["let-go-1088.json"], "the looks")
    need(word(b2, state)["same"] is False and word(b2, state)["resumed_at"] == {a2: [], b2: [704]}, word(b2, state))
    told = [r["text"] for r in progress.read_jsonl(os.path.join(state, "alarms.jsonl")) if r["kind"] == "sides"]
    need(len(told) == 2 and any("%s was paused" % b2 in t for t in told), told)
    # One wrong byte in a stored state: nothing begins.
    path, state = kept[old[1]] + ".pt", at("sides-spoilt")
    with open(path, "r+b") as f:
        f.seek(1000)
        byte = f.read(1)
        f.seek(1000)
        f.write(bytes([byte[0] ^ 255]))
    s = scenario("a damaged stored state", "stored state", d={**base, "state": state})
    need(not os.listdir(os.path.join(state, "runs")), "a run began from a damaged state")
    with open(path, "r+b") as f:
        f.seek(1000)
        f.write(byte)
    # The time limit, some seconds into the training.
    state = at("sides-hours")
    base["state"] = state
    first = scenario("the time is up", scheduler.TIME_UP, d={**base, "work_s": 8.0})
    was = {n: first.reached(n) for n in sc.names}
    again = scenario("a start after it", scheduler.TIME_UP, d={**base, "work_s": 8.0})
    need(was == {n: again.reached(n) for n in sc.names} and min(was.values()) < 1216 and not any(os.path.exists(first.file(n, "deaths.jsonl")) for n in sc.names) and all(r["exact"] is True for n in sc.names for r in rows_of(state, n, "resumes.jsonl")), "the time limit: %s" % was)
    print("smoke: both sides go on from the stored states and part where the pull falls; the early stop ends both; the time limit stopped them at %s frames" % sorted(was.values()), flush=True)


def stopped(d, state, beat):
    """The plan's early stop: both runs of a pair lose more ships than its mark allows, here none, and leave by themselves, long before their end; started again they stay so."""
    d, names = {**d, "scale": "smoke-drop", "state": state, "games": ["toy-back", "toy"], "stops": {"games": {"toy": 0.0}, "over": 96}}, settings.SCALES["smoke-drop"].names
    s, outcome, _, why, _ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
    need(outcome == scheduler.DONE, "the early stop: %s (%s)" % (outcome, why))
    at = {n: s.reached(n) for n in names}
    need(all(192 <= x < s.ctx.scale.ends_at and s.dropped(n)["mark"] == "192" and s.finished(n) and not s.halted(n) for n, x in at.items()), "the early stop didn't end the pairs cleanly: %s" % at)
    told = [r["text"] for r in progress.read_jsonl(os.path.join(state, "alarms.jsonl")) if r["kind"] == "mark"]
    need(len(told) == 2 and all("both runs stop" in t for t in told), told)
    s, outcome, *_ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
    need(outcome == scheduler.DONE and at == {n: s.reached(n) for n in names}, "a pair that stopped itself was started again")
    print("smoke: two pairs stopped themselves by the early look, at %s frames" % sorted(at.values()), flush=True)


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
        need((x["decisions_per_s"], x["frames_per_s"], x["gpu_gb"], x["ram_gb"], x["hours"]) == (decisions, 128, gpu, 2 * gpu, round(2 * (settings.FULL.ends_at - settings.FULL.start) / 128 / 3600, 2)), (arm, x))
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

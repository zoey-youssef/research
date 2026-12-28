"""The smoke, on the made-up game of `boss.toy` on the CPU: the starting agents are measured, two runs are trained, stopped and paused in every way that can happen and brought back
each time, their stages are measured from a copy that grows, and the results are written. The scheduler, the trainers, the environments' processes and the evaluator are the real ones."""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import subprocess
import sys
import time

import psutil

from scoring import stages

from . import alone, along, context, control, cut, env, games, marks, progress, report, scheduler, settings, stage, starts, toy

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that a savestate loads and what the agents do with it show only in `--stage before` (the Mac) and the shake-down (Windows).",
    "The agents are untrained networks that nearly always shoot: their hashes are the smoke's own. The real ones' are checked before anything trains.",
    "The last form's picture: a made-up boss counts as in its last form once it has been up for 100 frames. The picture is tested by `--stage before` on the real games.",
    "The probes' truths are numbers of the made-up game; Gunbird's sprite list is read by hand-made examples in check_probes, and was looked at by eye (analysis/).",
    "CUDA: the fused kernels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in the shake-down (`--device-check cuda` first).",
    "No game is recorded, so the recorder and the video run only on the real games.",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files, the priority classes, the launcher and the two buttons' .cmd files differ there. A kill of everything and the launcher's own start are tried on the PC.",
]
WINS = 6
PATHS = ("state", "two", "stand-ins", "games", "copied")


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file, which the test kills."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return stage.schedule(d, lambda: None, free_fn=lambda _: 500.0)[2]


def make_agents(folder, spec=None):
    """An untrained network per starting agent, as their files are, which nearly always shoots: {starting agent: SHA-256}."""
    spec = spec or env.Spec.of("toy", settings.TOY_PROTOCOL)
    import torch
    from gthrun import resume

    from . import model

    (h, w), (mask, shot), out = spec.settings["obs_size"], env.actions(spec), {}
    for i, agent in enumerate(settings.AGENTS):
        path = os.path.join(folder, agent, "checkpoint.pt")
        torch.manual_seed(i)
        policy = model.make_policy((h, w, 1), mask, spec.game)
        with torch.no_grad():
            policy.actors[0].bias += 4.0 * torch.as_tensor(shot, dtype=torch.float32)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        resume.save_ckpt(path, {"policy": policy.state_dict()})
        out[agent] = progress.sha256(path)
    return out


def make_starts(folder, held=False):
    """The start points of some recorded wins; with ``held``, also those of three held-out ones, in a folder of their own: (those, these)."""
    recordings, names = [], ["toy%s0" % h for h in settings.HELD_OUT] + ["toy-%d-0" % i for i in range(WINS - len(settings.HELD_OUT))]
    seed = 0
    while names:
        path = os.path.join(folder, "recordings", names[0])
        seed += 1
        if all(toy.play(path, skill=0.9, seed=seed)):  # as in every recorded win, the boss is killed
            recordings.append({"id": names.pop(0), "path": path})
        else:
            shutil.rmtree(path)
        need(seed < 100, "the toy's player doesn't win")
    lost = os.path.join(folder, "recordings", "toy-lost")
    while toy.play(lost, skill=0.0, seed=seed)[0]:
        seed += 1
    recordings.append({"id": "toy-lost", "path": lost})
    points = cut.cut(toy.Harness(), recordings, os.path.join(folder, "starts"), protocol=settings.TOY_PROTOCOL, held_places=(("clear", 5.0), ("clear", 10.0), ("boss", 5.0)), wins=WINS)
    if not held:
        return points
    three = [r for r in recordings if any(h in r["id"] for h in settings.HELD_OUT)]
    return points, cut.cut(toy.Harness(), three, os.path.join(folder, "held"), protocol=settings.TOY_PROTOCOL, held_places=None, held_out=(), wins=len(three))


def spoiled(folder, out, how):
    """A copy of the start points with one savestate that doesn't load as it was cut."""
    import hashlib

    import zstandard

    shutil.copytree(folder, out)
    m = progress.read_json(os.path.join(out, starts.MANIFEST))
    p = m["points"][len(m["points"]) // 2]
    state = bytearray(starts.Set(out).state(p))
    state[8 + 4] ^= 1  # the score
    with open(os.path.join(out, p["file"]), "wb") as f:
        f.write(zstandard.ZstdCompressor().compress(bytes(state)))
    if how == "loads as another":
        p["sha256"] = hashlib.sha256(bytes(state)).hexdigest()
    progress.write_json(os.path.join(out, starts.MANIFEST), m)
    return progress.sha256(os.path.join(out, starts.MANIFEST))


def stopped(what, code, words, fn):
    try:
        fn()
    except games.Stop as e:
        need(e.code == code and words in str(e), "%s: exit %d, %s" % (what, e.code, e))
    else:
        raise AssertionError("%s didn't stop it" % what)
    print("smoke: %s stops the games" % what, flush=True)


def how(work, **limits):
    return dict(watchdog=stages.Watchdog(work, **{"spent": lambda: 0.0, "limit_s": 3600, **limits}), beat=lambda: None, log=lambda _: None, workers=2)


def before(d, work):
    """The starting agents' games and probes: every way they stop, a dying worker, and a second call that plays nothing twice. Returns (the context, the reach games)."""
    d = {**d, "state": os.path.join(work, "games")}
    go = lambda limits=None, **change: along.first(context.Context({**d, **change}), **how(work, **(limits or {})))  # noqa: E731
    stopped("another starting agent", settings.STARTS_EXIT, list(settings.AGENTS)[1], lambda: go(agent_sha256={**d["agent_sha256"], list(settings.AGENTS)[1]: "0" * 64}))
    stopped("other start points", settings.STARTS_EXIT, "manifest", lambda: go(starts_sha256="0" * 64))
    stopped("other held-out wins", settings.STARTS_EXIT, "held-out", lambda: go(held_sha256="0" * 64))
    stopped("a held-out win among the practice's", settings.STARTS_EXIT, "among", lambda: go(held=d["starts"], held_sha256=d["starts_sha256"]))
    stopped("another picture", settings.STARTS_EXIT, "picture", lambda: go(form=os.path.join(d["starts"], starts.MANIFEST)))
    for words, limits in (("disk", {"free": lambda _: 3.9}), ("memory", {"memory": lambda: 99.0}), ("twice", {"spent": lambda: 4000.0})):
        try:
            go(limits)
        except stages.Stopped as e:
            need(words in str(e), e)
        else:
            raise AssertionError("no limit on %s" % words)
    first, last = "start-" + list(settings.AGENTS)[0], "P%d-001" % (settings.REACH_PARTS[-1] // 10 - 1)
    dies = "worker-dies-%s-reach-P6-001" % first
    stopped("a game that always kills its worker", settings.EVAL_EXIT, last, lambda: go(hooks={dies: 1, "always-worker-dies-%s-reach-%s" % (first, last): 1}))
    need(os.path.exists(os.path.join(d["state"], "hooks", dies)), "no worker died")
    ctx = context.Context(d)
    files = lambda: {os.path.join(at, f): os.stat(os.path.join(at, f)).st_mtime_ns for at, _, fs in os.walk(ctx.path("runs")) for f in fs}  # noqa: E731
    was = files()
    found = go()
    now = files()
    sizes = {k: {len(g) for g in v.values()} for k, v in found.items()}
    sc = ctx.scale
    want = {games.FULL: 4 * sc.full_each, games.REACH: 3 * sc.reach_each, games.GREEDY: 4 * sc.part_each, games.NO_BOMB: 4 * sc.part_each, games.HELD: 4 * sc.held_each, games.FIXED: len(sc.fixed_levels) * sc.fixed_each}
    need(sizes == {k: {n} for k, n in want.items()}, sizes)
    need(0 < len(was) < len(now) == 2 * sum(want.values()) and all(now[p] == t for p, t in was.items()), "games were played again, or are missing: %d, %d" % (len(was), len(now)))
    need(go() == found and files() == now, "finished games aren't what they were")
    need(all(g["boss_presses"] == 0 for v in found[games.NO_BOMB].values() for g in v.values()), "a bomb in a game without bombs")
    need(all(isinstance(g["last_form"], bool) for k in games.FORM for v in found[k].values() for g in v.values()), "a game without its last form")
    n = games.reached(found[games.REACH][first])[0]
    agent = first[len("start-") :]
    go(known_reach={agent: n})
    stopped("starting agents that come out otherwise", settings.BLIND_EXIT, "recorded", lambda: go(known_reach={agent: n + 1}))
    good = games.starting(ctx, agent)
    stopped("a snapshot that isn't the recorded one", settings.LOAD_CHECK_EXIT, "reference outputs", lambda: games.play(ctx, [dataclasses.replace(good, snapshot_id="not this one")], (games.REACH,), **how(work)))
    with alone.Alone(ctx.path(along.LOCK)):
        try:
            go()
        except alone.Busy:
            pass
        else:
            raise AssertionError("two at a time over the same games")
    probes = {f[:-5]: progress.read_json(ctx.path("probes", f)) for f in os.listdir(ctx.path("probes"))}
    need(set(probes) == {"untrained", first, first + "-shuffled", "start-" + list(settings.AGENTS)[1]} and all(any(x for x in layer.values()) for p in probes.values() for layer in p["layers"].values()), "probes: %s" % sorted(probes))
    return ctx, found[games.REACH]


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


def run(run, checks, write_before, write_training):
    work = run.work
    for sub in PATHS:
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state, stand_ins = os.path.join(work, "state"), os.path.join(work, "stand-ins")
    agents, (points, held) = make_agents(os.path.join(stand_ins, "agents")), make_starts(stand_ins, held=True)
    sha = lambda s: progress.sha256(os.path.join(s.folder, starts.MANIFEST))  # noqa: E731
    print("smoke: %d start points, and %d in held-out wins" % (len(points.points), len(held.points)), flush=True)
    d = {
        "scale": "smoke", "device": "cpu", "state": state, "agents": os.path.join(stand_ins, "agents"), "agent_sha256": agents, "form": None, "known_reach": None, "starts": points.folder, "starts_sha256": sha(points),
        "held": held.folder, "held_sha256": sha(held), "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "until": None, "hooks": {},
    }
    mac, reach = before(d, work)
    write_before(run, reach, list(checks))
    first, second = context.Context(d).runs

    def scenario(what, expect, *, hooks=(), paused=(), free_fn=lambda _: 500.0, **changes):
        """One start of the scheduler. ``paused``: the reasons of the pauses that must come, each of which the user ends."""
        t0, user = time.time(), User(state, run.invocations.beat)
        s, outcome, code, why, _ = stage.schedule({**d, "hooks": {h: 1 for h in hooks}, **changes}, user, free_fn=free_fn)
        print("smoke: %s: %s (%d), pauses %s, in %.1f s" % (what, outcome, code, user.saw, time.time() - t0), flush=True)
        need(outcome == expect, "%s ended %s (%s), not %s" % (what, outcome, why, expect))
        need(set(paused) == set(user.saw), "%s: paused for %s, not %s" % (what, user.saw, paused))
        return s

    def halted(name, words):
        path = os.path.join(state, "runs", name, "halted.json")
        need(os.path.exists(path) and words in progress.read_json(path)["why"], "%s didn't stop: %s" % (name, words))
        os.remove(path)

    scenario("too little memory for anything", "guard", ram_cap_gb=0.02)
    control.go_on(state)
    scenario("another starting agent", "wrong-agent", agent_sha256={**agents, list(settings.AGENTS)[1]: "0" * 64})
    for spoil in ("isn't what was cut", "loads as another"):
        bad = os.path.join(stand_ins, spoil.replace(" ", "-").replace("'", ""))
        scenario("a savestate that " + spoil, "bad-starts", starts=bad, starts_sha256=spoiled(points.folder, bad, spoil))
    scenario("other start points", "bad-starts", starts_sha256="0" * 64)
    need(not os.listdir(os.path.join(state, "runs")), "something trained before the checks passed")
    # Iterations 1 to 4 train the critic alone, 40 is the end; the snapshots come at 10, 13, 16, 19, and at 31, 34, 37, 40. First only the first run trains, so that the kills come at a known place.
    os.makedirs(os.path.join(state, "runs", second))
    progress.write_json(os.path.join(state, "runs", second, "halted.json"), {"t": 0, "why": "the smoke", "text": "waits"})
    path = os.path.join(work, "scenario.json")
    progress.write_json(path, {**d, "hooks": {first + "-die-7": 1, first + "-kill-all-15": 1}})
    need(stage.run_main("--scenario", path) != 0 and os.path.exists(os.path.join(state, "hooks", first + "-kill-all-15")), "everything wasn't killed")
    print("smoke: a trainer killed, then everything: killed", flush=True)
    halted(second, "the smoke")
    two(d, os.path.join(work, "two"), run.invocations.beat)
    s = scenario("memory, the card and the user pause it, a weight isn't finite", scheduler.DONE, hooks=("trip", second + "-gpu-memory-3", second + "-pause-12", first + "-nan-26"), paused=("memory", "card", control.USER))
    need(s.finished(second) and not s.finished(first), "the other run didn't go on")
    halted(first, "not finite")
    looks, worked = [], progress.read_json(os.path.join(state, "clock.json"))["worked_s"]
    full = lambda _: (looks.append(1), 3.9 if len(looks) == 1 else 500.0)[1]  # noqa: E731
    scenario("a full disk, the time is up, and it dies again and again", scheduler.DONE, hooks=(first + "-always-die-29",), paused=("disk", "time"), free_fn=full, budget_min=(worked + 1.0) / 60 / settings.WALL_LIMIT)
    halted(first, "died again and again")
    need(progress.read_json(os.path.join(state, "trial.json"))["stopped_early"], "a trial with a stopped run was judged")
    s = scenario("the last resume", scheduler.DONE)
    asserts(s)
    shakedown(s)
    # What is copied to the Mac: first the first run's first stage, then everything.
    copied = os.path.join(work, "copied")
    of = context.Context({**s.ctx.d, "state": copied})
    os.makedirs(copied)
    shutil.copy(s.ctx.path("probe.npy"), copied)
    need(along.catch_up(mac, of, **how(work)) == [], "a stage without a snapshot")
    snapshots = lambda name: os.path.join(copied, "runs", name, "snapshots")  # noqa: E731
    os.makedirs(snapshots(first))
    names = s.ctx.scale.snapshots("a")
    for mark in names:
        need(along.catch_up(mac, of, **how(work)) == [], "a stage before its last snapshot was there")
        side = context.sidecar(s.ctx.run_dir(first), mark)
        shutil.copy(os.path.join(s.ctx.run_dir(first), "snapshots", mark + ".json"), snapshots(first))
        need(along.catch_up(mac, of, **how(work)) == [], "a stage whose snapshot is named but not there")
        shutil.copy(os.path.join(s.ctx.run_dir(first), "snapshots", side["file"]), snapshots(first))
    name = "%s-%s" % (first, names[-1])
    broken = context.Context({**mac.d, "hooks": {"always-worker-dies-%s-full-full-000" % name: 1}})
    stopped("a stage's game that always kills its worker", settings.EVAL_EXIT, name, lambda: along.catch_up(broken, of, **how(work)))
    need(not os.path.exists(mac.path(along.LOCK)) and along.catch_up(mac, of, **how(work)) == [first + "-a"], "the stage that is there")
    shutil.copytree(state, copied, dirs_exist_ok=True)
    need(along.catch_up(mac, of, **how(work)) == [second + "-a", first + "-b", second + "-b"] and along.catch_up(mac, of, **how(work)) == [], "the other stages")
    found = write_training(run, mac, of, reach, checks)
    need(all(list(r["stages"]) == [report.START, "a", "b"] and all(set(x["games"]) == set(games.KINDS) - ({games.FIXED} if n == "a" else set()) and x["probe"] for n, x in r["stages"].items()) for r in found.values()), "the results' stages")
    # A finished run can go on past its end, at the rates it ended with.
    more = scenario("on past the end", scheduler.DONE, until=settings.SMOKE.length + 3 * settings.SMOKE.batch)
    for name in more.ctx.runs:
        rows = progress.read_jsonl(os.path.join(more.ctx.run_dir(name), "curve.jsonl"))
        need(rows[-1]["global_step"] == more.ctx.stop_steps and {(r["lr"], r["ent_coef"]) for r in rows[-4:]} == {(settings.RATE.end, settings.ENTROPY.end)}, "%s didn't go on" % name)
    print("smoke: what it stands in for\n" + "\n".join("  - " + x for x in STUBS), flush=True)


ORPHAN = "import subprocess, sys; print(subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)"


def two(d, state, beat):
    """A scheduler whose parent is gone still trains when another is started over the same state folder: the new one ends it, and the runs go on as one."""
    d, path = {**d, "state": state}, state + ".json"
    progress.write_json(path, d)
    pid = int(subprocess.run([sys.executable, "-c", ORPHAN, sys.executable, "-I", "-B", "-u", "-X", "utf8", stage.MAIN, "--scenario", path], capture_output=True, text=True, check=True).stdout)
    old, runs = psutil.Process(pid), context.Context(d).runs
    try:
        rows = lambda n: progress.read_jsonl(os.path.join(state, "runs", n, "curve.jsonl"))  # noqa: E731
        end = time.time() + 180
        while not all(len(rows(n)) >= 6 for n in runs):
            need(old.is_running() and time.time() < end, "the first scheduler doesn't train")
            time.sleep(0.05)
        s, outcome, _, why, _ = stage.schedule(d, beat, free_fn=lambda _: 500.0)
        need(outcome == scheduler.DONE, "the second scheduler ended %s (%s)" % (outcome, why))
        need(not old.is_running() or old.status() == psutil.STATUS_ZOMBIE, "the first scheduler still runs")
    finally:
        if old.is_running():
            old.kill()
    for n in runs:
        resumes = progress.read_jsonl(os.path.join(state, "runs", n, "resumes.jsonl"))
        need([r["iteration"] for r in rows(n)] == list(range(1, s.ctx.stop_steps // s.ctx.scale.batch + 1)), "%s: two schedulers, and iterations are missing or there twice" % n)
        need([(r["cause"], r["lost"], r["exact"]) for r in resumes] == [("left", 0, True)] and not os.path.exists(os.path.join(state, "runs", n, "deaths.jsonl")), "%s: %s" % (n, resumes))
    need(not os.path.exists(os.path.join(state, stage.HOLDER)), "the scheduler's file is still there")
    print("smoke: a second scheduler ends the first, whose trainers save and leave", flush=True)


def shakedown(sched):
    """The shake-down's verdict on a finished run, and each reason to fail it."""
    words = lambda: " ".join(stage.verdict(sched, scheduler.DONE, "")["why"])  # noqa: E731
    good = stage.verdict(sched, scheduler.DONE, "")
    need(good["passed"] and all(good["sps"].values()), good)
    need(not stage.verdict(sched, "guard", "x")["passed"], "a stopped shake-down passed")
    rd = sched.ctx.run_dir(next(iter(sched.ctx.runs)))
    for name, word in (("times.jsonl", "time log"), (os.path.join("snapshots", sched.ctx.scale.marks[0][0] + ".json"), "snapshots are missing"), ("curve.jsonl", "gap")):
        os.rename(os.path.join(rd, name), os.path.join(rd, name + ".away"))
        if name == "curve.jsonl":
            progress.append(os.path.join(rd, name), *progress.read_jsonl(os.path.join(rd, name + ".away"))[:-1])
        need(word in words(), "passed without %s" % name)
        os.replace(os.path.join(rd, name + ".away"), os.path.join(rd, name))
    sched.ctx.d["device"] = "cuda"
    for peak in (None, settings.GPU_STOP_GB + 0.1):
        sched.gpu_peak = peak
        need("GPU memory" in words() and "no GPU times" in words(), "a peak of %s, or a log without the card's times, passed" % peak)
    sched.ctx.d["device"] = "cpu"
    need(stage.verdict(sched, scheduler.DONE, "")["passed"], "the files weren't put back")


def asserts(sched):
    """What the finished training must have left."""
    ctx, sc = sched.ctx, sched.ctx.scale
    status = progress.read_json(ctx.path("status.json"))
    need(status["stage"] == scheduler.DONE and not status["paused"] and all(r["done"] and r["step"] == sc.length and r["time"]["limit"] for r in status["runs"]), "status.json: %s" % status)
    looks, alarms, pauses = (progress.read_jsonl(ctx.path(f + ".jsonl")) for f in ("memory", "alarms", "pauses"))
    need(looks and all(x["private_gb"] > 0 and x["free_gb"] > 0 for x in looks), "memory.jsonl")
    kinds = [a["kind"] for a in alarms]
    need({"guard", "wrong-agent", "bad-starts", "memory", "card", "disk", "time", "death", "halted", "trial"} == set(kinds) and kinds.count("trial") == 2 and control.USER not in kinds, "alarms: %s" % kinds)
    need([p["what"] for p in pauses] == ["pause", "go on"] * (len(pauses) // 2), "pauses: %s" % pauses)
    trial = progress.read_json(ctx.path("trial.json"))
    need(set(trial["runs"]) == set(ctx.runs) and trial["at"] == sc.trial_steps and all(m["ok"] in (True, False) for r in trial["runs"].values() for m in r.values()), trial)
    for name, seed in ctx.runs.items():
        rd = ctx.run_dir(name)
        read = lambda f, rd=rd: progress.read_jsonl(os.path.join(rd, f + ".jsonl"))  # noqa: E731
        rows, episodes, feed, resumes, first = read("curve"), read("episodes"), read("feed"), read("resumes"), sc.critic_steps // sc.batch
        # No gap and no repeat through every stop, and the settings that each iteration must have had.
        need([r["iteration"] for r in rows] == list(range(1, ctx.stop_steps // sc.batch + 1)) and all(r["step"] == r["global_step"] - sc.critic_steps == (r["iteration"] - first) * sc.batch for r in rows), "%s: iterations" % name)
        for r in rows:
            began = r["step"] - sc.batch
            need((r["lr"], r["ent_coef"]) == ((settings.WARM[0], settings.ENTROPY.start) if began < 0 else (settings.RATE.at(began, sc.length), settings.ENTROPY.at(began, sc.length))) and r["critic_only"] == (began < 0), "%s: iteration %d: %s, %s" % (name, r["iteration"], r["lr"], r["ent_coef"]))
        need(rows[-1]["lr"] == settings.RATE.end and any(r.get("grad_policy") is not None for r in rows[first:]) and not any(r.get("distill_weight_0") for r in rows if r["step"] > sc.pull_end + sc.batch), "%s: the end's rate, the gradients or the pull" % name)
        need(episodes and all(bool(e["terms"].get("late")) == settings.late(e["env"]) and e["game_name"] == "toy" for e in episodes) and all(marks.wrong(e) is None for e in episodes), "%s: the games, or their pay" % name)
        need([f["iteration"] for f in feed] == list(range(sc.feed_every, len(rows) + 1, sc.feed_every)) and all(f["of"] == sc.feed_every for f in feed) and sum(g["games"] for f in feed for g in f["games"].values()) == len(episodes), "%s: feed.jsonl" % name)
        need(resumes and all(r["exact"] is not False for r in resumes) and any(r["exact"] for r in resumes), "%s: resumes %s" % (name, resumes))
        done = progress.read_json(os.path.join(rd, "done.json"))
        need(done["step"] == ctx.stop_steps and done["checkpoint_sha256"] == progress.sha256(os.path.join(rd, "checkpoint.pt")), "%s: %s" % (name, done))
        got = {m: context.sidecar(rd, m)["step"] for m, _ in sc.marks}
        need(got == {m: -(-at // sc.batch) * sc.batch for m, at in sc.marks} and sorted(os.listdir(os.path.join(rd, "kept"))) == sorted(s + ".pt" for s, _ in sc.stages), "%s: its snapshots %s" % (name, got))
        for f in ("times", "details"):
            lines = read(f)
            # A line is written an iteration late, so that nothing waits for the card: a kill loses the last ones.
            missing = {r["iteration"] for r in rows} - {r["iteration"] for r in lines if r["kind"] == "iteration"}
            need(lines[0]["about"]["run"] == name and len(missing) <= 2 * sum(r["kind"] == "header" for r in lines), "%s: %s lacks iterations %s" % (name, f, sorted(missing)))
    whole = trial["runs"][next(iter(ctx.runs))]["pause and kill"]
    need(whole["gapless"] and whole["killed"] >= 2 and whole["pauses"] >= 3, whole)
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("died (exit code", "no longer finite", "4 in a row", "ran out of GPU memory", "nothing of ours is on the card", "asked to stop; saved", "snapshot"):
        need(needle in log, "the log lacks %r" % needle)

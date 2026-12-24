"""The smoke, on the made-up game of `boss.toy` on the CPU: two stored runs are trained as boss-coupling did, their games are played, they go on here, stopped in every
way a run can stop and resumed each time, and what they leave is played and written. The scheduler, the trainers, the environments' processes and the evaluator are the real ones."""

from __future__ import annotations

import json
import os
import shutil
import time

import numpy as np
from scoring import stages

from . import context, cut, env, games, progress, report, scheduler, settings, stage, starts, toy

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that the harness's `RetroEnv` takes a savestate at a reset, that the Mac's savestates load on Windows, and what the agents do with either show only in `--stage before` (the Mac) and the shake-down.",
    "The agents are untrained networks that nearly always shoot: their hashes are the smoke's own. The real ones' are checked before anything trains.",
    "The last form's picture: a made-up boss counts as in its last form once it has been up for %d frames. The picture is tested by `--stage before` on the real games." % 100,
    "The Mac's answer to the check at 4M is written by a hook here, in the file that is copied there by hand. Its rule is in check_rules.",
    "The real checkpoints, from the card, are loaded only in the shake-down.",
    "CUDA: the fused kernels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in the shake-down (`--device-check cuda` first).",
    "No game is recorded, so the recorder runs only in the shake-down.",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files and the priority classes differ there.",
]
WINS = 6
HELD_PLACES = (("clear", 5.0), ("clear", 10.0), ("boss", 5.0))
"""Where the held-out wins' points are cut, which nothing here plays."""
PATHS = ("state", "stand-ins", "games", "copied", "so-far")


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file, which the test kills."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    return stage.schedule(d, lambda: time.time() - t0, lambda: None)[2]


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


def stored_hashes(folder):
    """{run: {file: SHA-256}} of the runs that ``folder`` holds, as `settings.STORED` has them of the real ones."""
    out = {}
    for run in settings.STORED:
        rd = os.path.join(folder, "runs", run)
        out[run] = {**{f: progress.sha256(os.path.join(rd, f)) for f in settings.BROUGHT}, "snapshot": progress.sha256(os.path.join(rd, "snapshots", context.sidecar(rd)["file"]))}
    return out


def make_starts(folder):
    """Recorded wins, three of them held out, and their start points."""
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
    return cut.cut(toy.Harness(), recordings, os.path.join(folder, "starts"), protocol=settings.TOY_PROTOCOL, held_places=HELD_PLACES, wins=WINS)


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


def before(d, work):
    """The stored runs' games: every way they stop, a dying worker, and a resume that plays nothing twice. Returns (their context, the games)."""
    quiet, d = lambda _: None, {**d, "state": os.path.join(work, "games")}
    dog = lambda **how: stages.Watchdog(work, **{"spent": lambda: 0.0, "limit_s": 3600, **how})  # noqa: E731
    go = lambda *, dog=dog(), **change: games.before(context.Context({**d, **change}), watchdog=dog, beat=lambda: None, log=quiet, workers=2)  # noqa: E731
    sha = d["stored_sha256"]
    stopped("another stored run", settings.STARTS_EXIT, "stored run whole-pair2", lambda: go(stored_sha256={**sha, "whole-pair2": {**sha["whole-pair2"], "snapshot": "0" * 64}}))
    stopped("a folder without the stored runs", settings.STARTS_EXIT, "no snapshot", lambda: go(stored=work))
    stopped("other start points", settings.STARTS_EXIT, "manifest", lambda: go(starts_sha256="0" * 64))
    stopped("another picture", settings.STARTS_EXIT, "picture", lambda: go(form=os.path.join(d["starts"], starts.MANIFEST)))
    for words, how in (("disk", {"free": lambda _: 3.9}), ("memory", {"memory": lambda: 99.0}), ("twice", {"spent": lambda: 4000.0})):
        try:
            go(dog=dog(**how))
        except stages.Stopped as e:
            need(words in str(e), e)
        else:
            raise AssertionError("no limit on %s" % words)
    # One worker dies once, one game never ends well.
    first, last = settings.player_name("whole-pair1", settings.BEGAN), "P%d-001" % (settings.REACH_PARTS[-1] // 10 - 1)
    stopped("a game that always kills its worker", settings.EVAL_EXIT, last, lambda: go(hooks={"worker-dies-%s-P6-001" % first: 1, "always-worker-dies-%s-%s" % (first, last): 1}))
    need(os.path.exists(os.path.join(d["state"], "hooks", "worker-dies-%s-P6-001" % first)), "no worker died")
    ctx = context.Context(d)
    files = lambda: {p: os.stat(p).st_mtime_ns for q in games.references(ctx) for g in games.places_of(ctx, games.REACH) for p in [context.game_path(ctx.run_dir(q.name), games.REACH, g["place"], g["seed"])] if os.path.exists(p)}  # noqa: E731
    was = files()
    found = go()
    now, each = files(), len(settings.REACH_PARTS) * ctx.scale.reach_each
    need(0 < len(was) < len(now) == 2 * each and all(now[p] == t for p, t in was.items()), "games were played again, or are missing: %d, %d" % (len(was), len(now)))
    need(go() == found and files() == now and all(len(g) == each for g in found.values()), "finished games aren't what they were")
    n = games.reached(found[first])[0]
    go(known_reach={"whole-pair1": n})
    stopped("stored games that come out otherwise", settings.BLIND_EXIT, "as in boss-coupling", lambda: go(known_reach={"whole-pair1": n + 1}))
    bad = games.Player(first, games.references(ctx)[0].snapshot, "not this one", games.references(ctx)[0].probe, 0)
    stopped("a snapshot that isn't the recorded one", settings.LOAD_CHECK_EXIT, "reference outputs", lambda: games.play(ctx, [bad], (games.REACH,), watchdog=dog(), beat=lambda: None, log=quiet, workers=1))
    need(all(g["boss_play"] >= g["boss_presses"] >= 0 and isinstance(g["last_form"], bool) for v in found.values() for g in v.values()), "a game without its bomb presses or its last form")
    return ctx, found


def along(ctx, of, work):
    """The games while it trains: from a copy with nothing in it but the frames and the first two snapshots, then with nothing new to play."""
    part, how = os.path.join(work, "so-far"), dict(watchdog=stages.Watchdog(work, spent=lambda: 0.0, limit_s=3600), beat=lambda: None, log=lambda _: None, workers=2)
    os.makedirs(part)
    shutil.copy(of.path("probe.npy"), part)
    so_far = context.Context({**of.d, "state": part})
    need(games.along(ctx, so_far, **how) == ({}, None), "games without a snapshot")
    for run in games.names(ctx):
        os.makedirs(os.path.join(so_far.run_dir(run), "snapshots"))
        for mark in ("3M", settings.LOOK_AT):
            for f in (mark + ".json", context.sidecar(of.run_dir(run), mark)["file"]):
                shutil.copy(os.path.join(of.run_dir(run), "snapshots", f), os.path.join(so_far.run_dir(run), "snapshots"))
    got, answer = games.along(ctx, so_far, **how)
    need(sorted(got) == ["whole-pair%d-%s" % (k, m) for k in (1, 2) for m in ("3M", "4M")] and all(len(g) == len(settings.REACH_PARTS) * ctx.scale.reach_each for g in got.values()), sorted(got))
    side = context.sidecar(of.run_dir("whole-pair2"), settings.LOOK_AT)
    need(answer == progress.read_json(ctx.path("look.json")) == {"snapshot_id": side["snapshot_id"], "reached": games.reached(got["whole-pair2-4M"])[0], "games": len(got["whole-pair2-4M"])}, answer)
    need(games.along(ctx, so_far, **how) == (got, answer), "the games came out otherwise")


def after(ctx, of, folder):
    """The trained agents' games, from a copy of what the training left; a copy with a changed file is refused."""
    trained = stage.read_training(folder, scale="smoke")
    victim = os.path.join(folder, "state", *next(f for f in trained["files"] if f.endswith("episodes.jsonl")).split("/"))
    with open(victim, "rb") as f:
        whole = f.read()
    for what, spoil in (("changed", lambda: open(victim, "ab").write(b" ")), ("missing", lambda: os.remove(victim))):
        spoil()
        try:
            stage.read_training(folder, scale="smoke")
        except SystemExit as e:
            need("episodes.jsonl" in str(e), e)
        else:
            raise AssertionError("a copy with a %s file was graded" % what)
        with open(victim, "wb") as f:
            f.write(whole)
    how = dict(watchdog=stages.Watchdog(folder, spent=lambda: 0.0, limit_s=3600), beat=lambda: None, log=lambda _: None, workers=2)
    name = settings.player_name(settings.run_name(*of.runs[0]), settings.LAST)
    stopped("a trained agent's game that always kills its worker", settings.EVAL_EXIT, name, lambda: games.after(context.Context({**ctx.d, "hooks": {"always-worker-dies-%s-L1-000" % name: 1}}), of, **how))
    got = games.after(ctx, of, **how)
    sizes = {k: {len(g) for g in v.values()} for k, v in got.items()}
    need(sizes == {games.REACH: {len(settings.REACH_PARTS) * ctx.scale.reach_each}, games.FIXED: {len(ctx.scale.fixed_levels) * ctx.scale.fixed_each}} and sorted(got[games.REACH]) == ["whole-pair1-%dM" % k for k in range(2, 7)] + ["whole-pair2-%s" % m for m in ("2M", "3M", "4M", "end")] and sorted(got[games.FIXED]) == ["whole-pair1-6M", "whole-pair2-end"], (sizes, sorted(got[games.REACH]), sorted(got[games.FIXED])))
    need(all(len({tuple((k, g["start"]) for k, g in sorted(v.items())) for v in got[kind].values()}) == 1 for kind in got), "the agents don't play the same places")
    need(all(g["snapshot_id"] == p.snapshot_id for run in games.names(of) for p in games.players(of, run) for v in got.values() for g in v.get(p.name, {}).values()), "another snapshot played")
    old = settings.player_name("whole-pair1", settings.BEGAN)
    away = context.game_path(ctx.run_dir(old), games.REACH, *next(iter(got[games.REACH][old])))
    os.rename(away, away + ".away")
    stopped("a missing game from before the training", settings.EVAL_EXIT, old, lambda: games.after(ctx, of, **how))
    os.rename(away + ".away", away)
    return trained, got


def run(run, checks, write_before, finish_training, write_training):
    work = run.work
    for sub in PATHS:
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state, stand_ins = os.path.join(work, "state"), os.path.join(work, "stand-ins")
    agents, points = make_agents(os.path.join(stand_ins, "agents")), make_starts(stand_ins)
    print("smoke: %d start points, the whole fight from level %s" % (len(points.points), list(points.last.values())), flush=True)
    d = {
        "scale": "smoke", "device": "cpu", "state": state, "agents": os.path.join(stand_ins, "agents"), "agent_sha256": agents, "bomb_shift": {"C-seed1": -3.0, "LR-seed1": -3.5}, "stored": None, "stored_sha256": {}, "form": None, "known_reach": None,
        "starts": points.folder, "starts_sha256": progress.sha256(os.path.join(points.folder, starts.MANIFEST)), "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "hooks": {},
    }
    # The stored runs: boss-coupling's program, from the starting agents to where it stopped.
    kept = os.path.join(stand_ins, "stored")
    _, outcome, _, why, _ = stage.schedule({**d, "scale": "smoke-stored", "state": kept}, run.invocations.total_s, run.invocations.beat)
    need(outcome == scheduler.DONE, "the stored runs ended %s: %s" % (outcome, why))
    d["stored"], d["stored_sha256"] = kept, stored_hashes(kept)
    whole = {p: progress.sha256(p) for at, _, fs in os.walk(kept) for f in fs for p in [os.path.join(at, f)]}
    print("smoke: the stored runs are trained", flush=True)
    games_ctx, reach = before(d, work)
    write_before(run, reach, list(checks))
    first, second = (settings.run_name(*r) for r in settings.RUNS)
    # Set in every pass, so that it doesn't matter in which one they come about: a worker that dies once, and the check that stops the second run.
    dies = "worker-dies-%s-final-1000" % first
    always = (dies, second + "-look")

    def scenario(what, expect, *, hooks=(), how=None, **changes):
        t0 = time.time()
        s, outcome, code, why, memory = stage.schedule({**d, "hooks": {h: 1 for h in (*hooks, *always)}, **changes}, run.invocations.total_s, run.invocations.beat, **(how or {}))
        print("smoke: %s: %s (%d) in %.1f s" % (what, outcome, code, time.time() - t0), flush=True)
        need(outcome == expect, "%s ended %s (%s), not %s" % (what, outcome, why, expect))
        return s, outcome, why, memory

    def killed(what, hook, *others):
        path = os.path.join(work, "scenario.json")
        progress.write_json(path, {**d, "hooks": {h: 1 for h in (hook, *others, *always)}})
        code = stage.run_main("--scenario", path)
        need(code != 0 and os.path.exists(os.path.join(state, "hooks", hook)), "%s: it wasn't killed (exit code %d)" % (what, code))
        print("smoke: %s: killed" % what, flush=True)

    one_at_a_time = os.path.join(state, "parallel.json")

    def went_to_one(what):
        need(os.path.exists(one_at_a_time) and progress.read_json(one_at_a_time)["parallel"] == 1, "%s: two runs went on at once" % what)
        os.remove(one_at_a_time)

    scenario("too little memory for anything", "guard", ram_cap_gb=0.02)
    scenario("no time left", "wall-clock", budget_min=1e-6)
    scenario("a full disk", "disk", how={"free_fn": lambda _: 3.9})
    scenario("another starting agent", "wrong-agent", agent_sha256={**agents, "LR-seed1": "0" * 64})
    for how in ("isn't what was cut", "loads as another"):
        bad = os.path.join(stand_ins, how.replace(" ", "-").replace("'", ""))
        sha = spoiled(points.folder, bad, how)
        scenario("a savestate that " + how, "bad-starts", starts=bad, starts_sha256=sha)
    scenario("other start points", "bad-starts", starts_sha256="0" * 64)
    wrong = {**d["stored_sha256"], second: {**d["stored_sha256"][second], "checkpoint.pt": "0" * 64}}
    scenario("another stored checkpoint", "wrong-stored", stored_sha256=wrong)
    scenario("no stored runs", "wrong-stored", stored=os.path.join(stand_ins, "agents"))
    need(not any(os.path.exists(os.path.join(state, "runs", n, "trainer.json")) for n in os.listdir(os.path.join(state, "runs"))), "something trained before the checks passed")
    shutil.rmtree(os.path.join(state, "runs"))
    # From here each pass plants one stop, or two of which the second can't come before the first, whatever the machine's speed. The runs go on from iteration 12;
    # the snapshots come at 18, 24 and 30, the end at 36. In the first two passes only the first run trains.
    alone = {"parallel": 1, "why": "the smoke: only the first run"}
    progress.write_json(one_at_a_time, alone)
    killed("everything killed, once after a snapshot", first + "-kill-all-19", first + "-die-15")
    scenario("a trainer that dies again and again", "trainer-dead", hooks=[first + "-die-%d" % i for i in (20, 21, 22)], how={"most": 1})
    os.remove(one_at_a_time)
    # Two begin at once, so the guard trips; then the first goes on alone.
    scenario("the guard's trip, then a weight that isn't finite", "not-finite", hooks=("trip", first + "-nan-26"))
    went_to_one("the guard's trip")
    # The second has hardly begun. Then the first ends alone, and its games come.
    scenario("no GPU memory for two, then a snapshot that isn't what was trained", "load-check-failed", hooks=(second + "-gpu-memory-17", "load-check-%s-final-1001" % first))
    went_to_one("the GPU's memory")
    scenario("a game that always kills its worker", "evaluations-failed", hooks=("worker-always-dies-%s-final-1001" % second,))
    s, _, why, memory = scenario("the last resume", scheduler.DONE)
    need(os.path.exists(os.path.join(state, "hooks", dies)), "no worker died")
    asserts(s, second)
    need({p: progress.sha256(p) for p in whole} == whole and sum(len(fs) for _, _, fs in os.walk(kept)) == len(whole), "the stored runs' folder was written to")
    along(games_ctx, s.ctx, work)
    shakedown(s)
    # What TheaterPC packs, copied as to the Mac, played and written.
    copied = os.path.join(work, "copied")
    finish_training(run, s.ctx, memory, checks)
    shutil.copytree(state, os.path.join(copied, "state"), ignore=shutil.ignore_patterns(*stage.SKIP))
    shutil.move(os.path.join(work, stage.TRAINING), copied)
    of = context.Context({**s.ctx.d, "state": os.path.join(copied, "state")})
    packed, got = after(games_ctx, of, copied)
    runs, judged = write_training(run, of, got, {"wall_min": 0.0}, {**packed, "env": {**packed["env"], "gpu": "a card"}}, checks, {k: games.places_of(games_ctx, k) for k in (games.REACH, games.FIXED)})
    need(progress.read_json(os.path.join(run.out_dir, "results.json"))["env"]["gpu"].startswith("a card"), "results.json doesn't name the training's card")
    need(len(runs) == 2 and not runs[second]["bars"]["passes"] and "0 of its games at 4M" in runs[second]["done"]["stopped_early"] and judged["stopped"] == [second], judged)
    need(list(runs[first]["marks"]) == ["2M", "3M", "4M", "5M", "6M"] and [m["step"] for m in runs[first]["marks"].values()] == [384, 576, 768, 960, 1152] and list(runs[second]["marks"])[-1] == "end" and all(sum(p["full_games"] + p["games"] for p in r["practice"]) == len(progress.read_jsonl(os.path.join(of.run_dir(n), "episodes.jsonl"))) for n, r in runs.items()), "the results' curves")
    with open(os.path.join(run.out_dir, report.GAMES_CSV), encoding="utf-8") as f:
        sc = settings.SMOKE
        rows = f.readlines()
        need(len(rows) == 1 + 9 * len(settings.REACH_PARTS) * sc.reach_each + 2 * (len(sc.fixed_levels) * sc.fixed_each + len(sc.final_seeds)) and sum(",toy," in r for r in rows) == len(rows) - 1 - 2 * len(sc.final_seeds), "%s doesn't have every game, or its label" % report.GAMES_CSV)
    print("smoke: the training's stubs\n" + "\n".join("  - " + s for s in STUBS), flush=True)


def shakedown(sched):
    """The shake-down's verdict on a finished run, and each reason to fail it."""
    sched.ctx.runs = [r for r in sched.ctx.runs if not progress.read_json(os.path.join(sched.ctx.run_dir(settings.run_name(*r)), "done.json"))["stopped_early"]]
    good = stage.verdict(sched, scheduler.DONE, "")
    need(good["passed"] or all("projected" in w for w in good["why"]), good)  # how fast this machine is doesn't matter here
    need(all(len(s) == 1 and all(s) for s in good["sps"].values()) and good["projection_min"] > 0, good)
    need(not stage.verdict(sched, "guard", "x")["passed"], "a stopped shake-down passed")
    first = sched.ctx.run_dir(settings.run_name(*sched.ctx.runs[0]))
    for name, word in (("resumes.jsonl", "killed and resumed"), ("times.jsonl", "time log")):
        os.rename(os.path.join(first, name), os.path.join(first, name + ".away"))
        need(any(word in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "passed without %s" % name)
        os.rename(os.path.join(first, name + ".away"), os.path.join(first, name))
    was, settings.PROJECTION_MOST_MIN = settings.PROJECTION_MOST_MIN, 1e-9
    need(any("projected" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "an endless projection passed")
    settings.PROJECTION_MOST_MIN = was
    sched.ctx.d["device"] = "cuda"
    for peak in (None, settings.GPU_STOP_GB + 0.1):
        sched.gpu_peak = peak
        need(any("GPU memory" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "GPU memory of %s passed" % peak)
    need(any("no GPU times" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "a time log without the card's times passed")
    kept = {}
    for r in sched.ctx.runs:  # the same logs with the card's times in them, in gthrl's own spacing
        path = os.path.join(sched.ctx.run_dir(settings.run_name(*r)), "times.jsonl")
        with open(path, encoding="utf-8") as f:
            kept[path] = f.read()
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "iteration", "gpu": {"update": 0.1}}, separators=(",", ":")) + "\n")
    need(not any("GPU times" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "a time log with the card's times failed")
    for path, text in kept.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    sched.ctx.d["device"] = "cpu"
    sched.ctx.runs = settings.runs(sched.ctx.scale)
    rows = progress.read_json(sched.ctx.path("status.json"))
    need(all(r["time"]["limit"] and set(r["evaluated"]) == set(settings.KINDS) for r in rows["runs"]), "status.json: %s" % rows)


def asserts(sched, early):
    """What the finished smoke must have left. ``early``: the run that the check stopped."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(), "games are missing: %s" % sched.missing()[:5])
    points = starts.Set(ctx.d["starts"])
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rd, there = ctx.run_dir(name), os.path.join(ctx.d["stored"], "runs", name)
        look = progress.read_json(os.path.join(rd, "early.json")) if name == early else None
        rows, end = progress.read_jsonl(os.path.join(rd, "curve.jsonl")), look["step"] if look else sc.stop_steps
        # No gap and no repeat through every stop; the stored run's part as it was; then the rate it had last, and no pull.
        need([r["global_step"] for r in rows] == list(range(sc.batch, end + 1, sc.batch)), "%s: steps %s" % (name, [r["global_step"] for r in rows]))
        old = progress.read_jsonl(os.path.join(there, "curve.jsonl"))
        n = len(old)
        need(old == rows[:n] and old[-1]["global_step"] == sc.hold_from and progress.read_jsonl(os.path.join(there, "episodes.jsonl")) == [e for e in progress.read_jsonl(os.path.join(rd, "episodes.jsonl")) if e["global_step"] <= sc.hold_from], "%s: the stored run's logs" % name)
        need({r["lr"] for r in rows[n:]} == {old[-1]["lr"]} and old[-1]["lr"] < old[0]["lr"] and np.isclose(old[-1]["lr"], settings.LEARNING_RATE * (1 - (sc.hold_from - sc.batch) / sc.schedule_steps), rtol=0, atol=1e-15), "%s: learning rates" % name)
        need(not any(r["critic_only"] or r["distill_weight_0"] for r in rows[n:]) and old[0]["critic_only"] and old[0]["distill_weight_0"], "%s: critic first, or the pull" % name)
        episodes = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        need(episodes and all(bool(e["terms"].get("late")) == settings.late(e["env"]) and e["game_name"] == "toy" for e in episodes), "%s: the late games aren't those of the late environments, or lack their game's name" % name)
        need(all(e["terms"]["late_open"] for e in episodes if e["global_step"] > sc.hold_from and e["terms"]["late"]) and all(r["levels"] == list(points.last.values()) for r in rows), "%s: practice isn't over the whole fight" % name)
        done, late = progress.read_json(os.path.join(rd, "done.json")), [e["terms"] for e in episodes if e["terms"]["late"]]
        windows = done["windows"]
        need(done["stopped_early"] == (look and look["why"]) and bool(look) == (pair == 2) and (not look or look["stops"] and look["reached"] == 0 and sc.marks[1][1] <= look["step"] < sc.stop_steps), "%s: %s, %s" % (name, done, look))
        again = starts.Windows(points, sc.window_games, whole=True)
        for t in late:
            again.add(t)
        need(again.levels == windows["levels"] == progress.read_json(os.path.join(rd, "level.json"))["levels"] and windows["released"] and not windows["moves"], "%s: the windows %s" % (name, windows))
        need(sum(g["games"] for g in windows["games"].values()) == len(late) and sum(g["kills"] for g in windows["games"].values()) == sum(t["first_kill"] for t in late), "%s: the windows' games %s" % (name, windows))
        paid = env.reward.weights()
        need(all(np.isclose(e["return"], sum(w * e["terms"].get(k, 0) for k, w in paid.items())) for e in episodes), "%s: a return that isn't its terms'" % name)
        need(progress.read_json(os.path.join(rd, "start.json")) == progress.read_json(os.path.join(there, "start.json")), "%s: another starting agent than the stored run's" % name)
        # A snapshot at the first iteration past each mark, and at the end; none of a mark that the run didn't come to.
        want = {m: -(-at // sc.batch) * sc.batch for m, at in sc.marks if at <= end}
        got = {m: context.sidecar(rd, m) for m, _ in sc.marks if context.sidecar(rd, m)}
        need({m: s["step"] for m, s in got.items()} == want and context.sidecar(rd)["step"] == end and len({s["snapshot_id"] for s in (*got.values(), context.sidecar(rd))}) == len(got) + 1, "%s: its snapshots %s" % (name, {m: s["step"] for m, s in got.items()}))
        for f in ("times.jsonl", "details.jsonl"):
            lines = progress.read_jsonl(os.path.join(rd, f))
            # A line is written an iteration late, so that nothing waits for the card: a kill loses the last ones.
            missing = {r["iteration"] for r in rows[n:]} - {r["iteration"] for r in lines if r["kind"] == "iteration"}
            need(lines[0]["about"]["run"] == name and len(missing) <= 2 * (sum(r["kind"] == "header" for r in lines) - 1) + (name == early), "%s: %s lacks iterations %s" % (name, f, sorted(missing)))
        need(any(r.get("workers") for r in progress.read_jsonl(os.path.join(rd, "times.jsonl"))), "%s: the environments' times" % name)
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("died (exit code", "no longer finite", "died 4 times", "ran out of GPU memory", "the memory guard tripped", "one run at a time from here", "failed its load check", "resumes at iteration 12,", "asked to stop; saved", "failed (--resume tries it again)", "stopped by the check", "goes on from the stored run", "snapshot 3M"):
        need(needle in log, "the log lacks %r" % needle)

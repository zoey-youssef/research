"""The smoke: the stored agents' games, the training and the grading on the made-up game of `boss.toy` on the CPU: six runs, stopped in every
way a run can stop and resumed each time. The scheduler, the trainers, the environments' processes and the evaluator are the real ones."""

from __future__ import annotations

import json
import os
import shutil
import time

import numpy as np
from scoring import stages

from . import context, cut, env, games, progress, report, scheduler, settings, stage, starts, toy

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that the harness's `RetroEnv` takes a savestate at a reset, that the Mac's savestates load on Windows, and what the agents do with either show only in `trial.py` (the Mac) and the shake-down.",
    "The agents are untrained networks that nearly always shoot: their hashes are the smoke's own. The real ones' are checked before anything trains.",
    "The last form's picture: a made-up boss counts as in its last form once it has been up for %d frames. The picture is tested by `--stage before` on the real games." % 100,
    "The look at 1M steps stops a run by a hook here. Its rule is in check_rules.",
    "CUDA: the fused kernels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in the shake-down (`--device-check cuda` first).",
    "No game is recorded, so the recorder runs only in the trial and the shake-down.",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files and the priority classes differ there.",
]
WINS = 6
HELD_PLACES = (("clear", 5.0), ("clear", 10.0), ("boss", 5.0))
"""Where the held-out wins' points are cut, which nothing here plays."""
PATHS = ("state", "stand-ins", "games", "copied")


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


def make_stored(folder, d):
    """What boss-practice left of its two runs, here untrained networks: {starting agent: the snapshot's SHA-256}."""
    import torch

    from . import jobs, model

    ctx, out = context.Context({**d, "state": folder}), {}
    ctx.make_probe()
    for i, (agent, (run, _)) in enumerate(settings.STORED.items()):
        torch.manual_seed(50 + i)
        path = os.path.join(ctx.run_dir(run), "snapshots", "end-x.pt")
        jobs.save_snapshot(path, model.make_policy(ctx.obs_hwc, ctx.mask, "toy"), ctx, snapshot_id=run, step=7, nominal=settings.END, device="cpu")
        progress.write_json(os.path.join(ctx.run_dir(run), "snapshots", settings.END + ".json"), {"file": "end-x.pt", "snapshot_id": run, "step": 7})
        out[agent] = progress.sha256(path)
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
    """The stored agents' games: every way they stop, a dying worker, and a resume that plays nothing twice. Returns (their context, the games)."""
    quiet, d = lambda _: None, {**d, "state": os.path.join(work, "games")}
    dog = lambda **how: stages.Watchdog(work, **{"spent": lambda: 0.0, "limit_s": 3600, **how})  # noqa: E731
    go = lambda *, dog=dog(), **change: games.before(context.Context({**d, **change}), watchdog=dog, beat=lambda: None, log=quiet, workers=2)  # noqa: E731
    stopped("another starting agent", settings.STARTS_EXIT, "LR-seed1", lambda: go(agent_sha256={**d["agent_sha256"], "LR-seed1": "0" * 64}))
    stopped("another stored run", settings.STARTS_EXIT, "stored run of LR-seed1", lambda: go(stored_sha256={**d["stored_sha256"], "LR-seed1": "0" * 64}))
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
    first, last = settings.reference("start", "C-seed1"), "P%d-001" % (settings.REACH_PARTS[-1] // 10 - 1)
    stopped("a game that always kills its worker", settings.EVAL_EXIT, last, lambda: go(hooks={"worker-dies-%s-P6-001" % first: 1, "always-worker-dies-%s-%s" % (first, last): 1}))
    need(os.path.exists(os.path.join(d["state"], "hooks", "worker-dies-%s-P6-001" % first)), "no worker died")
    ctx = context.Context(d)
    files = lambda: {p: os.stat(p).st_mtime_ns for q in games.references(ctx) for g in games.places_of(ctx, games.REACH) for p in [context.game_path(ctx.run_dir(q.name), games.REACH, g["place"], g["seed"])] if os.path.exists(p)}  # noqa: E731
    was = files()
    found = go()
    now, each = files(), len(settings.REACH_PARTS) * ctx.scale.reach_each
    need(len(was) == len(now) - 1 == 4 * each - 1 and all(now[p] == t for p, t in was.items()), "games were played again, or are missing: %d, %d" % (len(was), len(now)))
    need(go() == found and files() == now and all(len(g) == each for g in found.values()), "finished games aren't what they were")
    n = games.reached(found[first])[0]
    go(old_reach={"C-seed1": n})
    stopped("old games that come out otherwise", settings.BLIND_EXIT, "first played", lambda: go(old_reach={"C-seed1": n + 1}))
    bad = games.Player(first, games.references(ctx)[0].snapshot, "not this one", ctx.path("probe.npy"), 0)
    stopped("a snapshot that isn't the recorded one", settings.LOAD_CHECK_EXIT, "reference outputs", lambda: games.play(ctx, [bad], (games.REACH,), watchdog=dog(), beat=lambda: None, log=quiet, workers=1))
    need(all(g["boss_play"] >= g["boss_presses"] >= 0 and isinstance(g["last_form"], bool) for v in found.values() for g in v.values()), "a game without its bomb presses or its last form")
    return ctx, found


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
    name = settings.run_name(*of.runs[0])
    stopped("a trained agent's game that always kills its worker", settings.EVAL_EXIT, name, lambda: games.after(context.Context({**ctx.d, "hooks": {"always-worker-dies-%s-L1-000" % name: 1}}), of, **how))
    got = games.after(ctx, of, **how)
    sizes = {k: {len(g) for g in v.values()} for k, v in got.items()}
    need(sizes == {games.REACH: {len(settings.REACH_PARTS) * ctx.scale.reach_each}, games.FIXED: {len(ctx.scale.fixed_levels) * ctx.scale.fixed_each}} and (len(got[games.REACH]), len(got[games.FIXED])) == (10, 6), sizes)
    need(all(len({tuple((k, g["start"]) for k, g in sorted(v.items())) for v in got[kind].values()}) == 1 for kind in got), "the agents don't play the same places")
    need(all(g["snapshot_id"] == context.sidecar(of.run_dir(settings.run_name(*r)))["snapshot_id"] for r in of.runs for v in got.values() for g in v[settings.run_name(*r)].values()), "another snapshot played")
    old = settings.reference("start", "C-seed1")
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
        "scale": "smoke", "device": "cpu", "state": state, "agents": os.path.join(stand_ins, "agents"), "agent_sha256": agents, "bomb_shift": {"C-seed1": -3.0, "LR-seed1": -3.5}, "stored": os.path.join(stand_ins, "stored"), "stored_sha256": {}, "form": None, "old_reach": None,
        "starts": points.folder, "starts_sha256": progress.sha256(os.path.join(points.folder, starts.MANIFEST)), "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "hooks": {},
    }
    d["stored_sha256"] = make_stored(d["stored"], d)
    games_ctx, reach = before(d, work)
    write_before(run, reach, list(checks))
    first, _, _, fourth, fifth, sixth = (settings.run_name(*r) for r in settings.SIX)
    # Set in every pass, so that it doesn't matter in which one they come about: a worker that dies once, and the look that stops the fifth run.
    dies = "worker-dies-%s-final-1000" % first
    always = (dies, fifth + "-early")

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

    trained = lambda: [n for n in os.listdir(os.path.join(state, "runs")) if os.path.exists(os.path.join(state, "runs", n, "curve.jsonl"))]  # noqa: E731
    scenario("too little memory for anything", "guard", ram_cap_gb=0.02)
    scenario("no time left", "wall-clock", budget_min=1e-6)
    scenario("a full disk", "disk", how={"free_fn": lambda _: 3.9})
    scenario("another starting agent", "wrong-agent", agent_sha256={**agents, "LR-seed1": "0" * 64})
    for how in ("isn't what was cut", "loads as another"):
        bad = os.path.join(stand_ins, how.replace(" ", "-").replace("'", ""))
        sha = spoiled(points.folder, bad, how)
        scenario("a savestate that " + how, "bad-starts", starts=bad, starts_sha256=sha)
    scenario("other start points", "bad-starts", starts_sha256="0" * 64)
    need(not trained(), "something trained before the checks passed: %s" % trained())
    # From here each pass plants one stop, or two of which the second can't come before the first, whatever the machine's speed. (In
    # boss-practice's smoke a load check could stop the pass before a planted memory shortage had come.)
    # The release comes after iteration 5: one kill before it, one after, each resumed from a checkpoint on its own side.
    killed("everything killed after the release", first + "-kill-all-7", first + "-die-3")
    # The killed run goes on from iteration 6 at the latest, and alone.
    progress.write_json(one_at_a_time, {"parallel": 1, "why": "the smoke: only the run that dies"})
    scenario("a trainer that dies again and again", "trainer-dead", hooks=[first + "-die-%d" % i for i in (8, 9, 10)], how={"most": 1})
    os.remove(one_at_a_time)
    scenario("a weight that isn't finite", "not-finite", hooks=(fourth + "-nan-4",), how={"most": 4})
    # The fourth and the fifth aren't done, so two run at once and the guard trips; the fourth's games come after it has gone on.
    scenario("the guard's trip, then a snapshot that isn't what was trained", "load-check-failed", hooks=("trip", "load-check-%s-final-1001" % fourth), how={"most": 5})
    went_to_one("the guard's trip")
    # The sixth hasn't begun. Its games come after it has gone on, and what is missing is said once everything is trained.
    scenario("no GPU memory for two, then a game that always kills its worker", "evaluations-failed", hooks=(sixth + "-gpu-memory-7", "worker-always-dies-%s-final-1001" % sixth))
    went_to_one("the GPU's memory")
    s, _, why, memory = scenario("the last resume", scheduler.DONE)
    need(os.path.exists(os.path.join(state, "hooks", dies)), "no worker died")
    asserts(s, fifth)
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
    need(len(runs) == 6 and not runs[fifth]["bars"]["passes"] and runs[fifth]["done"]["stopped_early"] == "smoke hook" and len(judged["differences"]) == 2, judged)
    with open(os.path.join(run.out_dir, report.GAMES_CSV), encoding="utf-8") as f:
        sc = settings.SMOKE
        rows = f.readlines()
        need(len(rows) == 1 + 10 * len(settings.REACH_PARTS) * sc.reach_each + 6 * (len(sc.fixed_levels) * sc.fixed_each + len(sc.final_seeds)) and sum(",toy," in r for r in rows) == len(rows) - 1 - 6 * len(sc.final_seeds), "%s doesn't have every game, or its label" % report.GAMES_CSV)
    print("smoke: the training's stubs\n" + "\n".join("  - " + s for s in STUBS), flush=True)


def shakedown(sched):
    """The shake-down's verdict on a finished run, and each reason to fail it."""
    sched.ctx.runs = [r for r in sched.ctx.runs if not progress.read_json(os.path.join(sched.ctx.run_dir(settings.run_name(*r)), "done.json"))["stopped_early"]]
    good = stage.verdict(sched, scheduler.DONE, "")
    need(good["passed"] or all("projected" in w for w in good["why"]), good)  # how fast this machine is doesn't matter here
    need(all(len(s) == 3 and all(s) for s in good["sps"].values()) and good["projection_min"] > 0, good)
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
    """What the finished smoke must have left. ``early``: the run that the look stopped."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(), "games are missing: %s" % sched.missing()[:5])
    began, released, points = {}, sc.batch * -(-sc.critic_steps // sc.batch), starts.Set(ctx.d["starts"])
    for arm, pair in ctx.runs:
        name, of = settings.run_name(arm, pair), settings.ARMS[arm]
        rd = ctx.run_dir(name)
        rows, end = progress.read_jsonl(os.path.join(rd, "curve.jsonl")), sc.early_at if name == early else sc.stop_steps
        # No gap and no repeat through every stop, and the plan's schedules.
        need([r["global_step"] for r in rows] == list(range(sc.batch, end + 1, sc.batch)), "%s: steps %s" % (name, [r["global_step"] for r in rows]))
        need(all(np.isclose(r["lr"], settings.LEARNING_RATE * (1 - (r["global_step"] - sc.batch) / sc.schedule_steps), rtol=0, atol=1e-15) for r in rows), "%s: learning rates" % name)
        need([r["critic_only"] for r in rows] == [r["global_step"] <= sc.critic_steps for r in rows], "%s: critic first" % name)
        want = [settings.PULL * min(1.0, max(0.0, (sc.pull_end - (r["global_step"] - sc.batch)) / (sc.pull_end - sc.critic_steps))) for r in rows]
        need(np.allclose([r["distill_weight_0"] for r in rows], want, atol=1e-12) and (name == early or want[-1] == 0), "%s: the pull's weights %s" % (name, [r["distill_weight_0"] for r in rows]))
        episodes = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        need(episodes and all(bool(e["terms"].get("late")) == settings.late(e["env"]) and e["game_name"] == "toy" for e in episodes), "%s: the late games aren't those of the late environments, or lack their game's name" % name)
        need(all("pull_share" in r and 0 <= r["pull_share"] <= 1 for r in rows) and any(r["pull_share"] > 0 for r in rows), "%s: no step was pulled" % name)
        # The bomb's part is taken out in the bomb arms alone, whenever the policy trains.
        need([("bomb_entropy" in r) for r in rows] == [of.bomb and not r["critic_only"] for r in rows] and all(0 <= r["bomb_share"] <= 1 for r in rows), "%s: the bomb's numbers" % name)
        pulled = [r for r in rows if "distill_kl_0" in r and "bomb_kl" in r]
        need(all(np.isclose(r["entropy"], r["bomb_entropy"] + r["rest_entropy"], atol=1e-4) for r in rows if "bomb_entropy" in r) and all(-1e-5 <= r["bomb_kl"] <= r["distill_kl_0"] + 1e-5 for r in pulled) and bool(pulled) == of.bomb and all(("bomb_kl" in r) == ("distill_kl_0" in r and "bomb_entropy" in r) for r in rows), "%s: the parts don't add up" % name)
        # No window moves before the release, and no game that ended by then counts. The whole fight's never moves.
        begin = list(points.last.values()) if of.whole else [0] * len(points.wins)
        need(all(r["levels"] == begin for r in rows if r["global_step"] < released or of.whole) and not any(e["terms"]["late_open"] for e in episodes if e["global_step"] <= released), "%s: practice moved before the release" % name)
        done, late = progress.read_json(os.path.join(rd, "done.json")), [e["terms"] for e in episodes if e["terms"]["late"]]
        windows = done["windows"]
        need((done["stopped_early"] == "smoke hook") == (name == early) and (name == early or done["stopped_early"] is None), "%s: %s" % (name, done))
        look = os.path.join(rd, "early.json")
        need(os.path.exists(look) == (pair == 2) and (pair == 1 or progress.read_json(look)["step"] == sc.early_at), "%s: the look on the way" % name)
        need((any(t["late_open"] for t in late) or name == early) and windows["released"], "%s: no game counted" % name)
        again = starts.Windows(points, sc.window_games, whole=of.whole)
        for t in late:
            again.add(t)
        need(again.levels == windows["levels"] == progress.read_json(os.path.join(rd, "level.json"))["levels"] and windows["moves"] == again.state()["moves"] and not (of.whole and windows["moves"]), "%s: the windows %s" % (name, windows))
        need(sum(g["games"] for g in windows["games"].values()) == len(late) and sum(g["kills"] for g in windows["games"].values()) == sum(t["first_kill"] for t in late), "%s: the windows' games %s" % (name, windows))
        paid = env.reward.weights()
        need(all(np.isclose(e["return"], sum(w * e["terms"].get(k, 0) for k, w in paid.items())) for e in episodes), "%s: a return that isn't its terms'" % name)
        start = progress.read_json(os.path.join(rd, "start.json"))
        need(start["bomb_shift"] == (ctx.d["bomb_shift"][settings.agent_of(pair)] if of.bomb else 0), "%s: %s" % (name, start))
        began.setdefault((of.bomb, pair), set()).add(start["policy"])
        need(context.sidecar(rd)["step"] == end, "%s: its snapshot" % name)
        for f in ("times.jsonl", "details.jsonl"):
            lines = progress.read_jsonl(os.path.join(rd, f))
            # A line is written an iteration late, so that nothing waits for the card: a kill loses the last ones.
            missing = {r["iteration"] for r in rows} - {r["iteration"] for r in lines if r["kind"] == "iteration"}
            need(lines[0]["about"]["run"] == name and len(missing) <= 2 * (sum(r["kind"] == "header" for r in lines) - 1) + (name == early), "%s: %s lacks iterations %s" % (name, f, sorted(missing)))
        need(any(r.get("workers") for r in progress.read_jsonl(os.path.join(rd, "times.jsonl"))), "%s: the environments' times" % name)
    need(all(len(v) == 1 for v in began.values()) and len({p for v in began.values() for p in v}) == 4, "the arms don't begin alike, or the bomb's change changes nothing: %s" % began)
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("died (exit code", "no longer finite", "died 4 times", "ran out of GPU memory", "the memory guard tripped", "one run at a time from here", "failed its load check", "resumes at iteration", "asked to stop; saved", "failed (--resume tries it again)", "stopped at the look at"):
        need(needle in log, "the log lacks %r" % needle)

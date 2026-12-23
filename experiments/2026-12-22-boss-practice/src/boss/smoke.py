"""The training's smoke, with A6 and the measure's test before it and the grading after it, on the made-up game of `boss.toy` on the CPU: six runs, stopped in every way a run can
stop and resumed each time. The scheduler, the trainers, the environments' processes and the evaluator are the real ones."""

from __future__ import annotations

import copy
import json
import os
import shutil
import time

import numpy as np

from hold import kill, versions
from scoring import cores, stages

from . import context, cut, env, practice, progress, report, rules, scheduler, settings, skill, stage, starts, toy

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that the harness's `RetroEnv` takes a savestate at a reset, that the Mac's savestates load on Windows, and what the agents do with either show only in `trial_b.py` (the Mac) and the shake-down.",
    "The agents are untrained networks, made to shoot always or never: their hashes are the smoke's own. The real ones' are checked before anything trains.",
    "CUDA: the fused kernels, the recorded rollouts, the GPU's memory limits and times, and the save and load of its random state run only in the shake-down (`--device-check cuda` first).",
    "No game is recorded, so the recorder runs only in the trial and the shake-down.",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "Windows: signals, renames onto open files and the priority classes differ there.",
]
WINS = 6
HELD_PLACES = (("clear", 5.0), ("clear", 10.0), ("boss", 5.0))
"""Where the held-out wins' points are cut, which nothing here plays."""
PATHS = ("state", "stand-ins", "score", "a6", "skill", "blind", "copied")


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file, which the test kills."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    return stage.schedule(d, lambda: time.time() - t0, lambda: None)[2]


def make_agents(folder, spec=None, *, shoots=True):
    """An untrained network per agent, as their files are: ({starting agent: SHA-256}, {agent of the stopped run: SHA-256}). With
    ``shoots`` the starting agents nearly always shoot and the others never do, so what they kill differs."""
    spec = spec or env.Spec.of("toy", settings.TOY_PROTOCOL)
    import torch
    from gthrun import resume

    from . import model

    (h, w), (mask, shot), out = spec.settings["obs_size"], env.actions(spec), ({}, {})
    names = [(a, os.path.join(folder, a, "checkpoint.pt"), 1, out[0]) for a in settings.AGENTS] + [(a, os.path.join(folder, a + ".pt"), -1, out[1]) for a in settings.LOST]
    for i, (agent, path, sign, into) in enumerate(names):
        torch.manual_seed(i)
        policy = model.make_policy((h, w, 1), mask, spec.game)
        if shoots:
            with torch.no_grad():
                policy.actors[0].bias += sign * 4.0 * torch.as_tensor(shot, dtype=torch.float32)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        resume.save_ckpt(path, {"policy": policy.state_dict()})
        into[agent] = progress.sha256(path)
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


def scoring(run, out, a, checks, write, d, points, recordings):
    """A6 on the made-up game: killed and resumed, then the scoring's results, and what a failed A6 does. Returns the folder of a
    scoring that passed."""
    folder, watchdog = os.path.join(run.work, "score"), stages.Watchdog(run.work, spent=lambda: 0.0, limit_s=3600)
    d = {**d, "state": os.path.join(run.work, "a6")}
    levels = {}
    for name in settings.LOST:
        levels[name] = os.path.join(d["state"], name + ".json")
        progress.write_json(levels[name], {"released": True, "levels": {w: min(2, n) for w, n in points.last.items()}})
    tables = {i: cores.replay(toy.Harness(), p)["table"] for i, p in recordings.items()}
    play = lambda **how: practice.run(d, levels, tables, watchdog=watchdog, beat=lambda: None, each=6, workers=2, **how)  # noqa: E731
    die = settings.KNOWN_LOST, practice.FIRST_SEED + 3
    try:
        play(die=die)
    except RuntimeError as e:
        need("%s-%d" % die in str(e), e)
    else:
        raise AssertionError("a practice game that kills its worker didn't stop the scoring")
    files = lambda: {n: os.stat(os.path.join(d["state"], "practice", n)).st_mtime_ns for n in os.listdir(os.path.join(d["state"], "practice"))}  # noqa: E731
    before = files()
    games = play()
    need(all(files()[n] == t for n, t in before.items()) and len(files()) == 12 == len(games), "practice games were played again")
    mine = [g for g in games if "recorded" in g]
    need(mine and all(g["how"] == practice.OUTLASTED for g in mine) and {g["how"] for g in games} <= {practice.KILLED, practice.OUTLASTED, practice.LOST}, [g["how"] for g in games])
    need(all(np.isclose(g["returns"][versions.OTHER_ARM] - g["returns"][versions.KILL], 1.0) for g in mine) and all(g["recorded"][versions.KILL] == g["recorded"][versions.OTHER_ARM] for g in mine), "the stage bonus isn't what differs: %s" % mine)
    outcome, why = write(run, out, a, games, checks)
    need(outcome != kill.PASSED and any(w.startswith("A5") for w in why), "the toy's boss pays no kill points on stage A's games: %s, %s" % (outcome, why))
    os.makedirs(folder)
    for name in ("results.json", "results.md"):
        shutil.move(os.path.join(run.work, name), os.path.join(folder, name))
    good = {**a, "rank": copy.deepcopy(a["rank"]), "stretch": copy.deepcopy(a["stretch"]), "wins": 5, "wins_marked": 5, "losses": 9, "losses_marked": 0}
    good["rank"][versions.KILL]["outcome"], good["stretch"][versions.KILL]["value"] = "not rejected", 1.0
    good["rank"]["score"]["outcome"] = "wrong order"
    many = [{**mine[0], "seed": i} for i in range(kill.LEAST_OUTLASTED)]
    bad = [*many[1:], {**many[0], "returns": {n: 1e3 for n in kill.COMPARED}}]
    got = [kill.judge(good, kill.compare(x)) for x in (many, bad, many[1:])]
    need([g[0] for g in got] == [kill.PASSED, kill.FAILED, kill.FEW] and "A6" in got[1][1][0], got)
    score = progress.read_json(os.path.join(folder, "results.json"))
    need(stage.held_back(score) == [settings.KILL] and stage.held_back({"scoring": {"outcome": got[1][0]}}) == [settings.KILL] and stage.held_back({"scoring": {"outcome": got[0][0]}}) == [], "which arms are held back")
    print("smoke: A6: %d of %d practice games outlasted; a failed one holds `later+kill` back" % (len(mine), len(games)), flush=True)
    return folder


def stopped(what, code, words, fn):
    try:
        fn()
    except skill.Stop as e:
        need(e.code == code and words in str(e), "%s: exit %d, %s" % (what, e.code, e))
    else:
        raise AssertionError("%s didn't stop it" % what)
    print("smoke: %s stops the fixed games" % what, flush=True)


def untrained(d, folder, names=("untrained-2", "untrained-3"), shooter=None):
    """The untrained networks of the made-up game in the state folder ``folder``, which never shoot but for ``shooter``: {name: its weights' digest}."""
    import torch
    from gthrun import resume

    from . import model

    ctx, out = context.Context({**d, "state": folder}), {}
    for i, name in enumerate(names):
        torch.manual_seed(100 + i)
        policy = model.make_policy(ctx.obs_hwc, ctx.mask, "toy")
        with torch.no_grad():
            policy.actors[0].bias += (4.0 if name == shooter else -4.0) * torch.as_tensor(ctx.shot, dtype=torch.float32)
        os.makedirs(folder, exist_ok=True)
        resume.save_ckpt(ctx.path(name + ".pt"), {"policy": policy.state_dict()})
        out[name] = model.digest(policy.state_dict())
    return out


def before(d, work, lost):
    """The measure's test: every way it stops, a dying worker, a resume that plays nothing twice, and every way the measure is blind. Returns
    (its context, what it found)."""
    folder, quiet = os.path.join(work, "skill"), lambda _: None
    dog = lambda **how: stages.Watchdog(work, **{"spent": lambda: 0.0, "limit_s": 3600, **how})  # noqa: E731
    d = {**d, "state": folder, "untrained_digest": untrained(d, folder)}
    go = lambda *, dog=dog(), **change: skill.before(context.Context({**d, **change}), watchdog=dog, beat=lambda: None, log=quiet, workers=2)  # noqa: E731
    stopped("other weights of an untrained network", settings.STARTS_EXIT, "untrained-3", lambda: go(untrained_digest={**d["untrained_digest"], "untrained-3": "0"}))
    stopped("another starting agent", settings.STARTS_EXIT, "LR-seed1", lambda: go(agent_sha256={**d["agent_sha256"], "LR-seed1": "0" * 64}))
    stopped("other start points", settings.STARTS_EXIT, "manifest", lambda: go(starts_sha256="0" * 64))
    for words, how in (("disk", {"free": lambda _: 3.9}), ("memory", {"memory": lambda: 99.0}), ("twice", {"spent": lambda: 4000.0})):
        try:
            go(dog=dog(**how))
        except stages.Stopped as e:
            need(words in str(e), e)
        else:
            raise AssertionError("no limit on %s" % words)
    # One worker dies once, one game never ends well.
    unchanged = settings.reference("C-seed1")
    stopped("a game that always kills its worker", settings.EVAL_EXIT, "L2-005", lambda: go(hooks={"worker-dies-%s-L1-001" % unchanged: 1, "always-worker-dies-%s-L2-005" % unchanged: 1}))
    need(os.path.exists(os.path.join(folder, "hooks", "worker-dies-%s-L1-001" % unchanged)), "no worker died")
    ctx = context.Context(d)
    files = lambda: {p: os.stat(p).st_mtime_ns for p in (context.game_path(ctx.run_dir(q.name), skill.KIND, g["place"], g["seed"]) for q in skill.references(ctx) for g in skill.places_of(ctx, q.name)) if os.path.exists(p)}  # noqa: E731
    was = files()
    found = go()
    now, sc = files(), ctx.scale
    need(len(was) == len(now) - 1 == 5 * len(sc.fixed_levels) * sc.fixed_each - 1 and all(now[p] == t for p, t in was.items()), "games were played again, or are missing: %d, %d" % (len(was), len(now)))
    need(found["blind"] is None and all(n == len(now) / 5 for _, n in found["kills"].values()), found)
    need(go() == found and files() == now, "a finished test isn't what it was")
    side = context.sidecar(ctx.run_dir(unchanged))
    bad = skill.Player(unchanged, os.path.join(ctx.run_dir(unchanged), "snapshots", side["file"]), "not this one", ctx.path("probe.npy"), 0, settings.CONTROL)
    stopped("a snapshot that isn't the recorded one", settings.LOAD_CHECK_EXIT, "reference outputs", lambda: skill.play(ctx, [bad], watchdog=dog(), beat=lambda: None, log=quiet, workers=1))
    # Blind: an agent with its skill in the place of the one without, a network that kills, and starting agents without any lead.
    shooter, silent = os.path.join(d["agents"], "C-seed1", "checkpoint.pt"), d["lost"][settings.KNOWN_LOST]
    helpless = os.path.join(work, "stand-ins", "helpless")
    for a in settings.AGENTS:
        os.makedirs(os.path.join(helpless, a))
        shutil.copyfile(silent, os.path.join(helpless, a, "checkpoint.pt"))
    for what, words, shoots, change in (
        ("an agent that kills as before", "starts-5M, which has no skill left", None, {"lost": {**d["lost"], settings.KNOWN_LOST: shooter}, "lost_sha256": {**lost, settings.KNOWN_LOST: d["agent_sha256"]["C-seed1"]}}),
        ("an untrained network that kills", "untrained", "untrained-2", {}),
        ("starting agents without a lead", "doesn't kill more often", None, {"agents": helpless, "agent_sha256": dict.fromkeys(settings.AGENTS, lost[settings.KNOWN_LOST])}),
    ):
        blind = os.path.join(work, "blind")
        shutil.rmtree(blind, ignore_errors=True)
        got = go(state=blind, untrained_digest=untrained(d, blind, shooter=shoots), **change)
        need(got["blind"] and words in got["blind"], (what, got))
        print("smoke: blind with %s: %s" % (what, got["blind"]), flush=True)
    return ctx, found


def after(ctx, of, folder):
    """The trained agents' fixed games, from a copy of what the training left; a copy with a changed file is refused."""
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
    if not os.path.isdir(os.path.join(ctx.run_dir(name), "games")):  # the first grading
        stopped("a trained agent's game that always kills its worker", settings.EVAL_EXIT, name, lambda: skill.after(context.Context({**ctx.d, "hooks": {"always-worker-dies-%s-L1-000" % name: 1}}), of, **how))
    fixed = skill.after(ctx, of, **how)
    each = len(ctx.scale.fixed_levels) * ctx.scale.fixed_each
    need(len(fixed) == 5 + len(of.runs) and all(len(g) == each for g in fixed.values()), {n: len(g) for n, g in fixed.items()})
    played = lambda n: [(k, g["start"]) for k, g in sorted(fixed[n].items())]  # noqa: E731
    nets = [settings.reference(a) for a in settings.UNTRAINED]
    need(all(played(n) == played(name) for n in fixed if n not in nets) and len({tuple(played(n)) for n in (name, *nets)}) == 3, "who plays which places")
    need(all(g["snapshot_id"] == context.sidecar(of.run_dir(settings.run_name(*r)))["snapshot_id"] for r in of.runs for g in fixed[settings.run_name(*r)].values()), "another snapshot played")
    away = context.game_path(ctx.run_dir(nets[0]), skill.KIND, *next(iter(fixed[nets[0]])))
    os.rename(away, away + ".away")
    stopped("a missing game from before the training", settings.EVAL_EXIT, nets[0], lambda: skill.after(ctx, of, **how))
    os.rename(away + ".away", away)
    return trained, fixed


def run(run, out, a, checks, write_score, finish_training, write_training):
    work = run.work
    for sub in PATHS:
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state, stand_ins = os.path.join(work, "state"), os.path.join(work, "stand-ins")
    (agents, lost), points = make_agents(os.path.join(stand_ins, "agents")), make_starts(stand_ins)
    print("smoke: %d start points, the whole fight from level %s" % (len(points.points), list(points.last.values())), flush=True)
    d = {
        "scale": "smoke", "device": "cpu", "state": state, "agents": os.path.join(stand_ins, "agents"), "agent_sha256": agents, "lost": stage.lost_files(os.path.join(stand_ins, "agents")), "lost_sha256": lost, "untrained_digest": {}, "held_back": [], "decision": None, "starts": points.folder,
        "starts_sha256": progress.sha256(os.path.join(points.folder, starts.MANIFEST)), "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "hooks": {},
    }
    skill_ctx, found = before(d, work, lost)
    folder = scoring(run, out, a, checks, write_score, d, points, {w: os.path.join(stand_ins, "recordings", w) for w in points.wins})

    def scenario(what, expect, *, hooks=(), how=None, **changes):
        t0 = time.time()
        s, outcome, code, why, memory = stage.schedule({**d, "hooks": {h: 1 for h in hooks}, **changes}, run.invocations.total_s, run.invocations.beat, **(how or {}))
        print("smoke: %s: %s (%d) in %.1f s" % (what, outcome, code, time.time() - t0), flush=True)
        need(outcome == expect, "%s ended %s (%s), not %s" % (what, outcome, why, expect))
        return s, outcome, why, memory

    def killed(what, hook, *others):
        path = os.path.join(work, "scenario.json")
        progress.write_json(path, {**d, "hooks": {h: 1 for h in (hook, *others)}})
        code = stage.run_main("--scenario", path)
        need(code != 0 and os.path.exists(os.path.join(state, "hooks", hook)), "%s: it wasn't killed (exit code %d)" % (what, code))
        print("smoke: %s: killed" % what, flush=True)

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
    first = settings.run_name(*settings.SIX[0])
    # The release comes after iteration 5: one kill before it, one after, each resumed from a checkpoint on its own side.
    killed("everything killed after the release", first + "-kill-all-7", first + "-die-3")
    # Each failure is set on a run that can't have got past it: a free slot takes the next run at once. The killed run went on from
    # iteration 6 at the latest and trains alone here; the fourth begins only once two of the first three are done, the fifth after it.
    progress.write_json(os.path.join(state, "parallel.json"), {"parallel": 1, "why": "the smoke: only the run that dies"})
    scenario("a trainer that dies again and again", "trainer-dead", hooks=[first + "-die-%d" % i for i in (8, 9, 10)])
    os.remove(os.path.join(state, "parallel.json"))
    fourth, fifth = (settings.run_name(*r) for r in settings.SIX[3:5])
    dies = "worker-dies-%s-final-new-1000" % first  # once, in whichever of the next passes plays it
    # Of a pass's two stops the second can't come before the first, whatever the machine's speed. The guard trips as soon as two runs go,
    # which the second and the third do before the fourth begins.
    scenario("the guard's trip, then a weight that isn't finite", "not-finite", hooks=("trip", fourth + "-nan-4", dies))
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "the guard's trip didn't end two at once")
    os.remove(os.path.join(state, "parallel.json"))
    # The fifth run's games come after its own shortage, and a game that failed its load check hasn't been played.
    scenario("no GPU memory for two, then a snapshot that isn't what was trained", "load-check-failed", hooks=(fifth + "-gpu-memory-7", "load-check-%s-final-new-1001" % fifth, dies))
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "two runs went on at once without the memory for them")
    os.remove(os.path.join(state, "parallel.json"))
    scenario("a game that always kills its worker", "evaluations-failed", hooks=("worker-always-dies-%s-final-new-1001" % fifth, dies))
    need(os.path.exists(os.path.join(state, "hooks", dies)), "no worker died")
    s, _, why, memory = scenario("the last resume", scheduler.DONE)
    asserts(s)
    shakedown(s)

    def graded(sched, memory):
        """What TheaterPC packs, copied as to the Mac, played and written."""
        copied = os.path.join(work, "copied")
        shutil.rmtree(copied, ignore_errors=True)
        finish_training(run, sched.ctx, memory, checks)
        shutil.copytree(state, os.path.join(copied, "state"), ignore=shutil.ignore_patterns(*stage.SKIP))
        shutil.move(os.path.join(work, stage.TRAINING), copied)
        of = context.Context({**sched.ctx.d, "state": os.path.join(copied, "state")})
        trained_, fixed = after(skill_ctx, of, copied)
        got = write_training(run, of, fixed, {**found, "wall_min": 0.0}, {**trained_, "env": {**trained_["env"], "gpu": "a card"}}, checks, folder)
        need(progress.read_json(os.path.join(run.out_dir, "results.json"))["env"]["gpu"].startswith("a card"), "results.json doesn't name the training's card")
        return got

    runs, judged = graded(s, memory)
    need(len(runs) == 6 and set(judged["arms"]) == set(settings.ARMS) and rules.WAITS not in judged["arms"].values(), judged)
    with open(os.path.join(run.out_dir, report.GAMES_CSV), encoding="utf-8") as f:
        sc = settings.SMOKE
        need(len(f.readlines()) == 1 + (5 + 6) * len(sc.fixed_levels) * sc.fixed_each + 6 * (sc.window_each + len(sc.final_seeds)), "%s doesn't have every game" % report.GAMES_CSV)
    # The same with `later+kill` held back: the others are judged without it.
    s, *_, memory = scenario("without `later+kill`", scheduler.DONE, held_back=[settings.KILL])
    runs, judged = graded(s, memory)
    need(len(runs) == 4 and judged["arms"][settings.KILL] == rules.WAITS and any("didn't train" in n for n in judged["pattern"]["notes"]), judged)
    print("smoke: the training's stubs\n" + "\n".join("  - " + s for s in STUBS), flush=True)


def shakedown(sched):
    """The shake-down's verdict on a finished run, and each reason to fail it."""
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
    rows = progress.read_json(sched.ctx.path("status.json"))
    need(all(r["time"]["limit"] and set(r["evaluated"]) == set(settings.KINDS) for r in rows["runs"]), "status.json: %s" % rows)


def asserts(sched):
    """What the finished smoke must have left."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(), "games are missing: %s" % sched.missing()[:5])
    began, released = {}, sc.batch * -(-sc.critic_steps // sc.batch)
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rd = ctx.run_dir(name)
        rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        # No gap and no repeat through every stop, and the plan's schedules.
        need([r["global_step"] for r in rows] == list(range(sc.batch, sc.stop_steps + 1, sc.batch)), "%s: steps %s" % (name, [r["global_step"] for r in rows]))
        need(all(np.isclose(r["lr"], settings.LEARNING_RATE * (1 - (r["global_step"] - sc.batch) / sc.schedule_steps), rtol=0, atol=1e-15) for r in rows), "%s: learning rates" % name)
        need([r["critic_only"] for r in rows] == [r["global_step"] <= sc.critic_steps for r in rows], "%s: critic first" % name)
        want = [settings.PULL * min(1.0, max(0.0, (sc.pull_end - (r["global_step"] - sc.batch)) / (sc.pull_end - sc.critic_steps))) for r in rows]
        need(np.allclose([r["distill_weight_0"] for r in rows], want, atol=1e-12) and want[-1] == 0, "%s: the pull's weights %s" % (name, [r["distill_weight_0"] for r in rows]))
        episodes = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        need(episodes and all(bool(e["terms"].get("late")) == settings.late(e["env"]) for e in episodes), "%s: the late games aren't those of the late environments" % name)
        need(all("pull_share" in r and 0 <= r["pull_share"] <= 1 for r in rows) and any(r["pull_share"] > 0 for r in rows), "%s: no step was pulled" % name)
        # No window moves before the release, and no game that ended by then counts.
        need(all(not any(r["levels"]) for r in rows if r["global_step"] < released) and not any(e["terms"]["late_open"] for e in episodes if e["global_step"] <= released), "%s: practice moved before the release" % name)
        done, late = progress.read_json(os.path.join(rd, "done.json"))["windows"], [e["terms"] for e in episodes if e["terms"]["late"]]
        need(any(t["late_open"] for t in late) and done["released"], "%s: no game counted" % name)
        again = starts.Windows(starts.Set(ctx.d["starts"]), sc.window_games)
        for t in late:
            again.add(t)
        need(again.levels == done["levels"] == progress.read_json(os.path.join(rd, "level.json"))["levels"] and done["moves"] == sum(done["levels"].values()), "%s: the windows %s" % (name, done))
        need(sum(g["games"] for g in done["games"].values()) == len(late) and sum(g["kills"] for g in done["games"].values()) == sum(t["first_kill"] for t in late), "%s: the windows' games %s" % (name, done))
        paid = env.reward.weights(arm)
        need(all(np.isclose(e["return"], sum(w * e["terms"].get(k, 0) for k, w in paid.items())) for e in episodes), "%s: a return that isn't its terms'" % name)
        began[arm, pair] = progress.read_json(os.path.join(rd, "start.json"))["policy"]
        need(context.sidecar(rd)["step"] == sc.stop_steps, "%s: its snapshot" % name)
        for f in ("times.jsonl", "details.jsonl"):
            lines = progress.read_jsonl(os.path.join(rd, f))
            # A line is written an iteration late, so that nothing waits for the card: a kill loses the last ones.
            missing = {r["iteration"] for r in rows} - {r["iteration"] for r in lines if r["kind"] == "iteration"}
            need(lines[0]["about"]["run"] == name and len(missing) <= 2 * (sum(r["kind"] == "header" for r in lines) - 1), "%s: %s lacks iterations %s" % (name, f, sorted(missing)))
        need(any(r.get("workers") for r in progress.read_jsonl(os.path.join(rd, "times.jsonl"))), "%s: the environments' times" % name)
        need(len(context.played(ctx, name, "window")) == sc.window_each and all(g["snapshot_id"] == ctx.d["agent_sha256"][settings.agent_of(pair)] for g in context.played(ctx, name, "window").values()), "%s: the starting agent's games" % name)
    need(len({v for v in began.values()}) == 2 and all(began[arm, p] == began[settings.CONTROL, p] for arm in settings.ARMS for p in (1, 2)), "the arms don't begin alike: %s" % began)
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("died (exit code", "no longer finite", "died 4 times", "ran out of GPU memory", "the memory guard tripped", "one run at a time from here", "failed its load check", "resumes at iteration", "asked to stop; saved", "failed (--resume tries it again)"):
        need(needle in log, "the log lacks %r" % needle)

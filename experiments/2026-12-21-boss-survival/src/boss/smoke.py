"""Stage B's smoke: three pairs of the made-up game of `boss.toy` on the CPU, stopped in every way a run can stop
and resumed each time. The scheduler, the trainers, the environments' processes and the evaluator are the real ones."""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import time

import numpy as np

from . import context, cut, env, progress, report, scheduler, settings, stage, starts, toy

STUBS = [
    "`boss.toy` stands in for the emulator and the ROM: that the harness's `RetroEnv` takes a savestate at a reset, that the Mac's savestates load on Windows, and what the agents do with either show only in `trial_b.py` (the Mac) and the shake-down.",
    "The starting agents are untrained networks: their hashes are the smoke's own. The real ones' are checked before anything trains.",
    "CUDA: the fused kernels, the recorded rollouts, the GPU's memory limits and the save and load of its random state run only in the shake-down (`--device-check cuda` first).",
    "No game is recorded, so the recorder runs only in the trial and the shake-down.",
    "Running out of GPU memory is an exception raised on purpose, the memory guard's trip a limit of one byte, and the full disk a made-up number.",
    "What stage B does after two pairs is judged on toy games, whose distances are short: it stops there by itself. A planted judgement lets it go on.",
    "Windows: signals, renames onto open files and the priority classes differ there.",
]
WINS = 6
PATHS = ("state", "stand-ins", "stage-a")


def need(ok, what):
    if not ok:
        raise AssertionError(what)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file, which the test kills."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    return stage.schedule(d, lambda: time.time() - t0, lambda: None)[2]


def make_agents(folder, spec=None, pairs=settings.SMOKE.pairs):
    """An untrained network per pair, as the gamma run's checkpoints are: {agent: SHA-256}."""
    spec = spec or env.Spec.of("toy", settings.TOY_PROTOCOL)
    import torch
    from gthrun import resume

    from . import model

    out, (h, w) = {}, spec.settings["obs_size"]
    for i, agent in enumerate(list(settings.AGENTS)[:pairs]):
        torch.manual_seed(i)
        path = os.path.join(folder, agent, "checkpoint.pt")
        os.makedirs(os.path.dirname(path))
        resume.save_ckpt(path, {"policy": model.make_policy((h, w, 1), env.actions(spec)[0], spec.game).state_dict()})
        out[agent] = progress.sha256(path)
    return out


def make_starts(folder):
    """Recorded wins, three of them held out, and their start points."""
    recordings, names = [], ["toy%s0" % h for h in settings.HELD_OUT] + ["toy-%d-0" % i for i in range(WINS - len(settings.HELD_OUT))]
    seed = 0
    while names:
        path = os.path.join(folder, "recordings", names[0])
        seed += 1
        if toy.play(path, skill=0.9, seed=seed):
            recordings.append({"id": names.pop(0), "path": path})
        else:
            shutil.rmtree(path)
        need(seed < 60, "the toy's player doesn't win")
    lost = os.path.join(folder, "recordings", "toy-lost")
    while toy.play(lost, skill=0.0, seed=seed):
        seed += 1
    recordings.append({"id": "toy-lost", "path": lost})
    return cut.cut(toy.Harness(), recordings, os.path.join(folder, "starts"), protocol=settings.TOY_PROTOCOL, held_places=settings.SMOKE.held_places, wins=WINS)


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


def run(run, checks, write):
    work = run.work
    for sub in PATHS:
        shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
    state, stand_ins = os.path.join(work, "state"), os.path.join(work, "stand-ins")
    os.makedirs(os.path.join(work, "stage-a"))
    for name in ("results.json", "results.md"):
        shutil.move(os.path.join(work, name), os.path.join(work, "stage-a", name))
    agents, points = make_agents(os.path.join(stand_ins, "agents")), make_starts(stand_ins)
    print("smoke: %d start points, %d held out, the whole fight from level %s" % (len(points.points), len(points.held_out), list(points.last.values())), flush=True)
    d = {
        "scale": "smoke", "device": "cpu", "state": state, "agents": os.path.join(stand_ins, "agents"), "agent_sha256": agents, "starts": points.folder,
        "starts_sha256": progress.sha256(os.path.join(points.folder, starts.MANIFEST)), "spec": dict(game="toy", protocol=settings.TOY_PROTOCOL), "ram_cap_gb": 8.0, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "hooks": {},
    }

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
    control = settings.run_name(settings.CONTROL, 1)
    killed("everything killed in training", control + "-kill-all-7", control + "-die-3")
    # Each failure is set where the run can't have got past it: the killed run went on from iteration 6 at the latest, and pair 2 begins later.
    scenario("a trainer that dies again and again", "trainer-dead", hooks=[control + "-die-%d" % i for i in (8, 9, 10)])
    second, other = (settings.run_name(a, 2) for a in settings.ARMS)
    dies = "worker-dies-%s-500-1000" % control
    scenario("a weight that isn't finite, and a worker that dies", "not-finite", hooks=(other + "-nan-4", dies))
    scenario("no GPU memory for two, and the end after two pairs", scheduler.STOPPED_EARLY, hooks=(second + "-gpu-memory-15", dies))
    need(os.path.exists(os.path.join(state, "hooks", dies)), "no worker died")
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "two runs went on at once without the memory for them")
    s, outcome, why, memory = scenario("the same again", scheduler.STOPPED_EARLY)
    runs, judged = write(run, s, outcome, why, memory, checks, "cpu", os.path.join(work, "stage-a"))
    need(len(runs) == 4 and judged is None and all(r["end"]["games"] == len(settings.SMOKE.final_seeds) for r in runs.values()), "after two pairs: %s" % list(runs))
    need(not any(n.endswith("pair3") for n in os.listdir(os.path.join(state, "runs"))), "the third pair began")
    progress.write_json(os.path.join(state, "pairs-ok.json"), {"planted": True})
    os.remove(os.path.join(state, "parallel.json"))
    third = settings.run_name(settings.CANDIDATE, 3)
    scenario("the guard's trip, then a snapshot that isn't what was trained", "load-check-failed", hooks=("trip", "load-check-%s-500-1000" % third))
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "the guard's trip didn't end two at once")
    scenario("a game that always kills its worker", "evaluations-failed", hooks=("worker-always-dies-%s-500-1002" % third,))
    s, outcome, why, memory = scenario("the last resume", scheduler.DONE)
    asserts(s)
    shakedown(s)
    runs, judged = write(run, s, outcome, why, memory, checks, "cpu", os.path.join(work, "stage-a"))
    need(len(runs) == 6 and judged is not None, "at the end: %s" % list(runs))
    with open(os.path.join(run.out_dir, report.GAMES_CSV), encoding="utf-8") as f:
        need(len(f.readlines()) == 1 + stage.games_in(settings.SMOKE), "%s doesn't have every game" % report.GAMES_CSV)
    print("smoke: stage B's stubs\n" + "\n".join("  - " + s for s in STUBS), flush=True)


def shakedown(sched):
    """The shake-down's verdict on a finished run, and each reason to fail it."""
    sched.game_s = sched.game_s or [1.0]
    good = stage.verdict(sched, scheduler.DONE, "")
    need(all("killed" in w or "projected" in w for w in good["why"]), good)  # how fast this machine is doesn't matter here
    need(all(p["late_games"] > 0 and p["needed"] > 0 for p in good["pace"].values()) and all(len(g) == 3 for g in good["full_games"].values()), good)
    need(not stage.verdict(sched, "guard", "x")["passed"], "a stopped shake-down passed")
    thin = stage.verdict(sched, scheduler.DONE, "", full=dataclasses.replace(settings.FULL, total_steps=sched.ctx.scale.total_steps))
    wide = stage.verdict(sched, scheduler.DONE, "", full=dataclasses.replace(settings.FULL, total_steps=10**12))
    need(len(thin["warnings"]) == len(sched.ctx.runs) and not wide["warnings"], "the windows' pace: %s, %s" % (thin["warnings"], wide["warnings"]))
    rows = progress.read_json(sched.ctx.path("status.json"))["runs"]
    need(all(r["rest_paid_away_in_training"] is not None and set(r["evaluated"]) == {str(n) for n in (sched.ctx.scale.mid_steps, sched.ctx.scale.end_steps)} for r in rows), "status.json: %s" % rows)
    need(all(r["evaluated"][str(sched.ctx.scale.end_steps)]["games"] == len(sched.ctx.scale.final_seeds) for r in rows), "status.json: %s" % rows)
    sched.game_s = [1e6]
    need(any("projected" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "an endless projection passed")
    sched.ctx.d["device"] = "cuda"
    for peak in (None, settings.GPU_STOP_GB + 0.1):
        sched.gpu_peak = peak
        need(any("GPU memory" in w for w in stage.verdict(sched, scheduler.DONE, "")["why"]), "GPU memory of %s passed" % peak)
    sched.ctx.d["device"] = "cpu"


def asserts(sched):
    """What the finished smoke must have left."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(), "games are missing: %s" % sched.missing()[:5])
    began = {}
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rd = ctx.run_dir(name)
        rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        # No gap and no repeat through every stop, and the plan's schedules.
        need([r["global_step"] for r in rows] == list(range(sc.batch, sc.total_steps + 1, sc.batch)), "%s: steps %s" % (name, [r["global_step"] for r in rows]))
        need(all(np.isclose(r["lr"], settings.LEARNING_RATE * (1 - (r["global_step"] - sc.batch) / sc.total_steps), rtol=0, atol=1e-15) for r in rows), "%s: learning rates" % name)
        need([r["critic_only"] for r in rows] == [r["global_step"] <= sc.critic_steps for r in rows], "%s: critic first" % name)
        want = [settings.PULL * min(1.0, max(0.0, (sc.pull_end - (r["global_step"] - sc.batch)) / (sc.pull_end - sc.critic_steps))) for r in rows]
        need(np.allclose([r["distill_weight_0"] for r in rows], want, atol=1e-12) and want[-1] == 0, "%s: the pull's weights %s" % (name, [r["distill_weight_0"] for r in rows]))
        episodes = progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        need(episodes and all(bool(e["terms"].get("late")) == settings.late(e["env"]) for e in episodes), "%s: the late games aren't those of the late environments" % name)
        need(all("pull_share" in r and 0 <= r["pull_share"] <= 1 for r in rows) and any(r["pull_share"] > 0 for r in rows), "%s: no step was pulled" % name)
        done = progress.read_json(os.path.join(rd, "done.json"))["windows"]
        late = [e["terms"] for e in episodes if e["terms"]["late"]]
        need(sum(g["games"] for g in done["games"].values()) == len(late) and sum(g["kills"] for g in done["games"].values()) == sum(t["first_kill"] for t in late), "%s: the windows' games %s" % (name, done))
        need(done == progress.read_json(os.path.join(rd, "level.json")) or done["levels"] == progress.read_json(os.path.join(rd, "level.json"))["levels"], "%s: the windows the environments read" % name)
        paid = env.reward.weights(arm)
        need(all(np.isclose(e["return"], sum(w * e["terms"].get(k, 0) for k, w in paid.items())) for e in episodes), "%s: a return that isn't its terms'" % name)
        began[arm, pair] = progress.read_json(os.path.join(rd, "start.json"))["policy"]
        need(context.sidecar(rd, sc.end_steps)["step"] == sc.total_steps, "%s: its last snapshot" % name)
        held = context.played(ctx, name, sc.end_steps, "held")
        need(len(held) == len(settings.HELD_OUT) * len(sc.held_places) and all(g["boss_seconds"] > 0 for g in held.values() if "boss_seconds" in g), "%s: held-out games" % name)
    need(all(began[settings.CONTROL, p] == began[settings.CANDIDATE, p] for p in range(1, sc.pairs + 1)) and len(set(began.values())) == sc.pairs, "the arms of a pair don't begin alike: %s" % began)
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in ("died (exit code", "no longer finite", "died 4 times", "ran out of GPU memory", "the memory guard tripped", "one run at a time from here", "failed its load check", "resumes at iteration", "asked to stop; saved", "after two pairs", "failed (--resume tries it again)"):
        need(needle in log, "the log lacks %r" % needle)

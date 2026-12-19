"""The smoke (plan.md, "Code and checks"): the whole run on the CPU with the harness's test core, small, and every
way it can stop or break, each followed by a resume. The full run never imports this.

One state folder goes through the scenarios in order, as the launcher would restart the run. Those
that end in a stop run the scheduler in this process; the one that kills everything needs a process
to kill."""

from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import time

import baselines
import context
import deliver
import games
import progress
import report
import settings

HELD_OUT = {"pick": "20261202-0000", "judge": "20261203-0000"}


def need(ok, what):
    if not ok:
        raise SystemExit("smoke: %s" % (what,))


def make_demos(spec_args, out, jobs):
    """Plays three short "recordings" on the test core, as a person's are recorded (one frame a
    step), and exports them as the real ones were. Returns the manifest's SHA-256."""
    from gthrl import demos, export_demos

    select, left, right, shot, bomb = 1 << 2, 1 << 6, 1 << 7, 1 << 8, 1 << 10
    spec = games.EnvSpec.of(**spec_args)
    env = games.make_env(spec)
    core, folder = env._core, os.path.join(out, "recordings")
    os.makedirs(folder)
    play = ([(shot | right, 2), (right, 2)] * 12 + [(shot | left, 2), (left, 2)] * 12) * 2
    parts = [[(select, 3), (0, 9)] + play + [(bomb, 1), (0, 40)], play + [(bomb, 1), (0, 20)] + play[:40] + [(bomb, 1), (0, 30), (select, 2), (0, 30)] + play[:8] + [(0, 21)], [(select, 3), (0, 9)] + play[8:40] + [(bomb, 1), (0, 24)]]
    paths = []
    try:
        core.reset()
        for i, inputs in enumerate(parts):
            path = os.path.join(folder, "%s-2026120%d-0000.gthrec" % (games.TESTCORE, i + 1))
            core.start_recording(path, env.config, games.TESTCORE, None, "human", "test", "CC0-1.0", 60)
            core.run_inputs([(m, 1) for m, n in inputs for _ in range(n)])
            core.finish_recording()
            paths.append(path)
    finally:
        env.close()
    game = demos.DemoGame(characters=("core",), character=None, character_check=None, boss=None, start_delay=0, continue_delay=0, ship_y=None)
    export_demos.export(
        paths, os.path.join(out, "set"), env=os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_env.py"), game=games.TESTCORE, demo_game=game, protocol=spec.settings,
        data_dir=None, rom_dir=None, core_path=spec.core_path, start_every_s=0.5, boss_lead_s=1, chunk_samples=16, jobs=jobs, log=lambda *_: None,
    )
    return progress.sha256(os.path.join(out, "set", demos.MANIFEST))


def make_baselines(d, out):
    """Stand-ins for the recorded random play: a table of the games it has "played before", and one that is wrong."""
    ctx = context.Context(d)
    os.makedirs(ctx.state)
    os.makedirs(out)
    b = {"label": "Random play", "seeds": list(ctx.scale.random_seeds), "evaluation": ["random", "random"]}
    played = [games.random_game(ctx.spec, ctx.mask, s) for s in b["seeds"]]
    rows = [b["evaluation"] + [g["seed"]] + [g[k] for k in baselines.FIELDS] for g in played]
    head = ["policy_step", "evaluation", "seed", *baselines.FIELDS.values()]
    good = write_table(os.path.join(out, "games.csv"), head, rows)
    rows[-1][-3] += 1  # the last game's score one point off
    bad = write_table(os.path.join(out, "games-bad.csv"), head, rows)
    return ({"random": dict(b, table=p, table_sha256=sha)} for p, sha in (good, bad))


def write_table(path, head, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)
    return path, progress.sha256(path)


def scenario_process(path):
    """`main.py --scenario <file>`: one scheduler over the context in the file."""
    import main

    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    t0 = time.time()
    return main.schedule(d, lambda: time.time() - t0, lambda: None)[2]


def run(run, args):
    """Returns (the last scheduler, the guard's summary, results.md's notes)."""
    import main

    work = run.work
    for sub in ("state", "progress", "stand-ins", "demos", "games"):
        if os.path.isdir(os.path.join(work, sub)):
            shutil.rmtree(os.path.join(work, sub))
    spec = dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(args.testcore))
    d = {
        "id": run.id, "commit": main.git_head(run.exp_dir), "scale": "smoke", "device": args.device, "spec": spec,
        "state": os.path.join(work, "state"), "progress": os.path.join(work, "progress"), "games_dir": os.path.join(work, "games"),
        "demos": os.path.join(work, "demos", "set"), "held_out": HELD_OUT, "phase1_slack": 5.0,  # eight updates teach nothing: let them pass
        "ram_cap_gb": args.ram_cap_gb, "budget_min": settings.BUDGET_MIN, "shakedown_min": settings.SHAKEDOWN_MIN, "silence_s": 120.0, "accept_projection": False, "release": [], "hooks": {},
    }
    d["demos_sha256"] = make_demos(spec, os.path.join(work, "demos"), jobs=2)
    good, bad = make_baselines(d, os.path.join(work, "stand-ins"))
    d["baselines"] = good

    def scenario(name, expect, *, hooks=(), **changes):
        t0 = time.time()
        sched, outcome, code, mem = main.schedule(dict(d, hooks={h: 1 for h in hooks}, **changes), run.invocations.total_s, run.invocations.beat)
        print("smoke: %s ended %s (%d) in %.1f s" % (name, outcome, code, time.time() - t0), flush=True)
        need(outcome == expect, "%s ended %s, not %s" % (name, outcome, expect))
        peaks.append(mem["peak_private_bytes"])
        return sched, mem

    def killed(name, hook, *more):
        path = os.path.join(work, "scenario-%s.json" % name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(d, hooks={h: 1 for h in (hook, *more)}), f)
        t0 = time.time()
        code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py"), "--scenario", path]).returncode
        print("smoke: %s exited %d in %.1f s" % (name, code, time.time() - t0), flush=True)
        need(code != 0 and os.path.exists(os.path.join(d["state"], "hooks", hook)), "%s wasn't killed (exit code %d)" % (name, code))

    peaks = []
    state = d["state"]
    scenario("too little memory for even one thing at a time", "guard", ram_cap_gb=0.05)
    scenario("a baseline game unlike the recorded one", "baseline-failed", baselines=bad)
    need(not os.listdir(os.path.join(state, "runs")), "something trained after a failed baseline")
    scenario("no time left", "wall-clock", budget_min=1e-6)
    # The shake-down stops at anything: a trainer's death, the memory guard, a pair too big for the GPU. Then it passes, over the limit.
    scenario("a trainer that dies in the shake-down", "shakedown-failed", hooks=("shake1-V-die-ppo-6",))
    scenario("no memory for two in the shake-down", "shakedown-failed", hooks=("trip-shake",))
    scenario("the shake-down over the projection", "over-projection", shakedown_min=1)
    need(not os.path.exists(os.path.join(state, "runs", "P995-seed1")), "phase 1 started over the projection")
    # The shared phase 1s, two at a time: one out of GPU memory, so they go on one by one, and then everything is killed. One learns nothing, so the
    # arms that start from it wait. One run's weights stop being finite, and one's trainer dies four times: they wait, the others go on.
    killed("killed in phase 1", "P995-seed1-kill-all-phase1-2", "P995-seed1-gpu-memory-phase1-1")
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "two phase 1s went on at once without the GPU memory for them")
    os.remove(os.path.join(state, "parallel.json"))  # two at a time again, for what follows
    dies = ["L-seed1-die-ppo-%d" % i for i in (6, 7, 8, 9)]
    scenario("runs that wait while the others go on", "runs-held", hooks=("trip", "P999-seed1-broken", "V-seed1-nan-7", "R-seed2-die-ppo-3", "worker-dies-C-seed1-eval-1000", *dies))
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "the guard's trip didn't end two at once")
    waiting = {"P999-seed1", "GLR-seed1", "V-seed1", "L-seed1"}
    left = {settings.run_name(*r) for r in settings.order(settings.SMOKE.seeds) if not os.path.exists(os.path.join(state, "runs", settings.run_name(*r), "done.json"))}
    need(left == waiting - {"P999-seed1"}, "these didn't finish: %s" % sorted(left))
    with open(os.path.join(d["progress"], "finished.md"), encoding="utf-8") as f:
        told = f.read()
    need(all("- `%s`: " % n in told for n in waiting), "finished.md doesn't say what waits")
    os.remove(os.path.join(state, "parallel.json"))  # two at a time again, for what follows
    d["release"] = ["P999-seed1:1"]
    killed("a released phase 1, then a kill in PPO", "GLR-seed1-kill-all-ppo-4")
    d["release"] += ["V-seed1:1", "L-seed1:1"]
    scenario("GPU memory running out in training, then a snapshot that isn't what was trained", "load-check-failed", hooks=("V-seed1-gpu-memory-ppo-9", "load-check-V-seed1-final-1000"))
    need(progress.read_json(os.path.join(state, "parallel.json"))["parallel"] == 1, "two runs went on at once without the GPU memory for them")
    scenario("a game that always kills its worker", "evaluations-failed", hooks=("worker-always-dies-L-seed1-final-1002",))
    sched, mem = scenario("the last resume", "done")
    mem["peak_private_bytes"] = max(peaks)
    return sched, mem, ["smoke: %s" % asserts(sched, d)]


def asserts(sched, d):
    """What the finished smoke must have produced."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(ctx.runs), "games are missing: %s" % sched.missing(ctx.runs)[:5])
    lines = deliver.index(d["games_dir"])
    need(sorted(e["run"] for e in lines) == sorted(settings.run_name(*r) for r in ctx.runs), "index.jsonl holds %s" % [e["run"] for e in lines])
    for e in lines:
        need(deliver.hashes(e["path"]) == e["sha256"], "%s isn't what index.jsonl says" % e["path"])
    first_step = sc.pretraining(sc.pretrain_steps)[0]
    for arm, seed in ctx.runs:
        name = settings.run_name(arm, seed)
        rd, batch = ctx.run_dir(name), sc.batch(arm)
        rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        # No gap and no repeat through every stop, on the one learning rate line, to the same last step.
        need([r["global_step"] for r in rows] == list(range(first_step + batch, sc.schedule_steps + 1, batch)), "%s: steps %s" % (name, [r["global_step"] for r in rows]))
        need(all(abs(r["lr"] - 2.5e-4 * (1 - (r["global_step"] - batch) / sc.schedule_steps)) < 1e-12 for r in rows), "%s: learning rates %s" % (name, [r["lr"] for r in rows]))
        weights = [r.get("distill_weight_0") for r in rows]
        want = [max(0.0, 0.5 * min(1.0, (sc.fade_end - (r["global_step"] - batch)) / (sc.fade_end - sc.pretrain_steps))) for r in rows]
        need(all(abs(a - b) < 1e-12 for a, b in zip(weights, want)) and weights[-1] == 0, "%s: the pull's weights are %s, not %s" % (name, weights, want))
        need(all("turn_wait_s" in r and r["conv_tf32"] is False and r["encoder_kernels"] == settings.kernels(d["device"]) for r in rows), "%s didn't train with the plan's settings" % name)
        taken = {b: context.sidecar(rd, b)["step"] for b in settings.snapshots(sc, arm)}
        need(all(0 <= s - b < sc.longest for b, s in taken.items()) and taken[sc.stop_steps] == sc.schedule_steps, "%s: snapshots at %s" % (name, taken))
        for b in (sc.mid_steps, sc.stop_steps):
            need(sorted(os.listdir(os.path.join(rd, "traces", str(b)))) == ["%d.npz" % x for x in sc.final_seeds], "%s: the final games' traces at %d" % (name, b))
    starts = {settings.run_name(*r): progress.read_json(os.path.join(ctx.run_dir(settings.run_name(*r)), "start.json"))["digest"] for r in ctx.runs}
    need(len(set(starts.values())) == len(ctx.phase1s) and all(starts["%s-seed%d" % (a, n)] == starts["C-seed%d" % n] for n in sc.seeds for a in ("V", "L", "R", "LR")), "the arms don't share their phase 1: %s" % starts)
    for p in ctx.phase1s:
        rows = progress.read_jsonl(os.path.join(ctx.run_dir(settings.run_name(*p)), "imitation.jsonl"))
        need([r["update"] for r in rows] == list(range(1, sc.pretraining(sc.pretrain_steps)[1] + 1)), "%s: updates %s" % (settings.run_name(*p), [r["update"] for r in rows]))
    need({c["commit"] for c in report.run_code(ctx).values()} == {d["commit"]}, "the runs' recorded code is %s" % report.run_code(ctx))
    need(progress.read_json(ctx.path("parallel.json"))["parallel"] == 1, "the guard's trip didn't end two at once")
    status = progress.read_json(os.path.join(ctx.progress, "status.json"))
    need(status["stage"] == "done" and status["percent"] == 100, "status.json says %s" % status)
    clips = progress.read_json(os.path.join(ctx.progress, "clips", "index.json"))
    want = sum("clip" in kinds for arm, _ in ctx.runs for kinds in settings.snapshots(sc, arm).values())
    need(len(clips) == want == 3 * len(ctx.runs) and all(c["mp4_bytes"] > 0 for c in clips), "clips/index.json has %d clips" % len(clips))
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in (
        "difference(s) from the recorded games", "all as recorded", "project", "the most it may", "smoke hook: this trainer dies", "L-seed1: RUN STOPPED", "V-seed1: RUN STOPPED", "R-seed2 died (exit code", "phase 1 failed its check, so the runs", "ran out of GPU memory",
        "smoke hook: everything is killed", "phase 1 goes on at update", "PPO resumes at iteration", "two runs don't fit in memory", "to be resumed", "failed its load check", "is recorded as failed", "RECORDED GAME", "L-seed1: released",
    ):
        need(needle in log, "the log lacks %r" % needle)
    deaths = progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))
    tries = [(x["task"][0], x["task"][1], x["try"]) for x in deaths if x["task"]]
    always = [x for x in tries if x[0] == "L-seed1"]  # its game 1002 at one snapshot or both, whichever still waited
    need(len(tries) - len(always) == 1 and always and sorted(always) == [(n, b, i + 1) for n, b in sorted({x[:2] for x in always}) for i in range(settings.GAME_TRIES)], "evaluation workers died: %s" % tries)
    return "too little memory, a failed baseline, the wall clock, a shake-down with a dead trainer, a guard trip and an over-long projection, a kill in phase 1 and in PPO, no GPU memory for two in either, a phase 1 that failed, a NaN weight and a trainer that died four times while the others went on, a dead worker, a failed load check and a game that always fails, each resumed"

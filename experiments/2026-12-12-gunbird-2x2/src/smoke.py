"""The smoke (plan.md, "Smoke"): the whole run on the CPU with the harness's test core, small, and every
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
import uuid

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
    """Stand-ins for the earlier runs: two untrained networks' checkpoints and a table of the
    games they and random play have "played before"."""
    import jobs
    import model
    import numpy as np
    import torch

    ctx = context.Context(d)
    os.makedirs(ctx.state)
    os.makedirs(out)
    np.save(ctx.path("probe.npy"), games.probe_frames(ctx.spec, ctx.mask, n=ctx.scale.probe_n, frame_stack_max=4, seed=12345))
    base, rows = {"random": {"label": "Random play", "seeds": list(ctx.scale.random_seeds), "evaluation": ["random", "random"]}}, []
    for i, (name, seeds) in enumerate((("first", (1000,)), ("second", (1000, 1001)))):
        torch.manual_seed(i)
        path = os.path.join(out, name + ".pt")
        jobs.save_snapshot(path, model.make_policy("stack", ctx.obs_hwc, ctx.mask, ctx.spec.game), "stack", ctx, snapshot_id=uuid.uuid4().hex, step=0, nominal=0, device="cpu")
        base[name] = {"label": "Stand-in %d" % (i + 1), "seeds": list(seeds), "evaluation": [name, "final"], "checkpoint": path, "sha256": progress.sha256(path)}
    for name, b in base.items():
        for s in b["seeds"]:
            if name == "random":
                g = games.random_game(ctx.spec, ctx.mask, s)
            else:
                g = jobs.play({"spec": ctx.spec, "network": "stack", "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "snapshot": b["checkpoint"], "snapshot_id": None, "probe": ctx.path("probe.npy"), "seed": s, "record_dir": None, "player": None, "clip_out": None, "die": None})
            rows.append(b["evaluation"] + [s] + [g[k] for k in baselines.FIELDS])
    table = os.path.join(out, "games.csv")
    head = ["policy_step", "evaluation", "seed", *baselines.FIELDS.values()]
    good = write_table(table, head, rows)
    rows[-1][-3] += 1  # the last game's score one point off
    bad = write_table(os.path.join(out, "games-bad.csv"), head, rows)
    return ({n: dict(b, table=p, table_sha256=sha) for n, b in base.items()} for p, sha in (good, bad))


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
        "demos": os.path.join(work, "demos", "set"), "held_out": HELD_OUT, "phase1_slack": 5.0,  # four updates teach nothing: let them pass
        "ram_cap_gb": args.ram_cap_gb, "budget_min": settings.BUDGET_MIN, "silence_s": 120.0, "accept_projection": False, "hold": [], "lstm_norm": "no", "release": [], "force_parallel": 2, "hooks": {},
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
    pre = {c: settings.SMOKE.pretraining(settings.phase1_steps(settings.SMOKE, c))[0] if v["kick"] else 0 for c, v in settings.CELLS.items()}
    scenario("too little memory for even one thing at a time", "guard", ram_cap_gb=0.05)
    scenario("a baseline game unlike the recorded one", "baseline-failed", baselines=bad)
    need(not os.listdir(os.path.join(d["state"], "runs")), "something trained after a failed baseline")
    scenario("speeds over the projection", "over-projection", budget_min=1)
    need(not os.path.exists(os.path.join(d["state"], "runs", "stack-seed1")), "a real run started over the projection")
    from checks import check_pair

    print("smoke: %s" % check_pair.compare(context.Context(d), ["stack-kick", "lstm-kick"]), flush=True)
    scenario("no time left", "wall-clock", budget_min=1e-6, accept_projection=True)
    # Two at a time: both phase 1s are killed, then run out of GPU memory, and go on one by one. One
    # is judged broken, so its cell waits.
    killed("killed in phase 1", "stack-kick-seed1-kill-all-phase1-2")
    scenario("GPU memory running out, a phase 1 that learns nothing, then a weight that isn't a number", "non-finite", hooks=("stack-kick-seed1-gpu-memory-blind-3", "stack-kick-seed1-broken", "stack-seed1-nan-2"))
    need(progress.read_json(os.path.join(d["state"], "parallel.json"))["parallel"] == 1, "two runs went on at once without the GPU memory for them")
    os.remove(os.path.join(d["state"], "parallel.json"))  # two at a time again, for what follows
    # The other cells go on to their end, through a guard trip with two runs, a dead trainer and a dead worker.
    scenario("a cell that waits while the others go on", "phase1-held", hooks=("trip", "lstm-seed1-die-ppo-5", "worker-dies-stack-seed1-eval-1000"))
    need(not os.path.exists(os.path.join(d["state"], "runs", "stack-kick-seed1", "begun")), "the held cell was trained")
    with open(os.path.join(d["progress"], "finished.md"), encoding="utf-8") as f:
        need("Not trained: `stack-kick-seed1`" in f.read(), "finished.md doesn't say what is missing")
    d["release"] = ["stack-kick"]
    killed("the cell released, then killed in phase 2", "stack-kick-seed1-kill-all-ppo-%d" % (pre["stack-kick"] + 2))
    scenario("a snapshot that isn't what was trained", "load-check-failed", hooks=("load-check-stack-kick-seed1-final-1000",))
    scenario("a game that always kills its worker", "evaluations-failed", hooks=("worker-always-dies-stack-kick-seed1-final-1002",))
    sched, mem = scenario("the last resume", "done")
    mem["peak_private_bytes"] = max(peaks)
    return sched, mem, ["smoke: %s" % asserts(sched, d, pre)]


def asserts(sched, d, pre):
    """What the finished smoke must have produced."""
    ctx, sc = sched.ctx, sched.ctx.scale
    need(not sched.missing(ctx.runs), "games are missing: %s" % sched.missing(ctx.runs)[:5])
    lines = deliver.index(d["games_dir"])
    need(sorted(e["run"] for e in lines) == sorted(settings.run_name(*r) for r in ctx.runs), "index.jsonl holds %s" % [e["run"] for e in lines])
    for e in lines:
        need(deliver.hashes(e["path"]) == e["sha256"], "%s isn't what index.jsonl says" % e["path"])
    for cell, seed in ctx.runs:
        name = settings.run_name(cell, seed)
        rows = progress.read_jsonl(os.path.join(ctx.run_dir(name), "curve.jsonl"))
        first, length = pre[cell], settings.phase1_steps(sc, cell)
        # No gap and no repeat through every stop, on the long schedule's learning rate.
        need([r["iteration"] for r in rows] == list(range(first + 1, sc.last_iteration + 1)), "%s: iterations %s" % (name, [r["iteration"] for r in rows]))
        need(rows[-1]["global_step"] == sc.total, "%s ended at step %d" % (name, rows[-1]["global_step"]))
        need(all(abs(r["lr"] - 2.5e-4 * (1 - (r["iteration"] - 1) / (sc.schedule_steps // sc.batch))) < 1e-12 for r in rows), "%s: learning rates %s" % (name, [r["lr"] for r in rows]))
        weights = [r.get("distill_weight_0") for r in rows]
        if first:
            want = [max(0.0, 0.5 * min(1.0, (sc.fade_end - (r["global_step"] - sc.batch)) / (sc.fade_end - length))) for r in rows]
            need(all(abs(a - b) < 1e-12 for a, b in zip(weights, want)) and weights[-1] == 0, "%s: the pull's weights are %s, not %s" % (name, weights, want))
            phase1 = progress.read_jsonl(os.path.join(ctx.run_dir(name), "imitation.jsonl"))
            need([r["update"] for r in phase1] == list(range(1, sc.pretraining(length)[2] + 1)), "%s: phase 1's updates %s" % (name, [r["update"] for r in phase1]))
        else:
            need(set(weights) == {None}, "%s has a teacher" % name)
    need({c["commit"] for c in report.run_code(ctx).values()} == {d["commit"]}, "the runs' recorded code is %s" % report.run_code(ctx))
    need(progress.read_json(ctx.path("parallel.json"))["parallel"] == 1, "the guard's trip didn't end two at once")
    status = progress.read_json(os.path.join(ctx.progress, "status.json"))
    need(status["stage"] == "done" and status["percent"] == 100, "status.json says %s" % status)
    clips = progress.read_json(os.path.join(ctx.progress, "clips", "index.json"))
    want = sum("clip" in kinds for cell, _ in ctx.runs for kinds in settings.snapshots(sc, cell).values())
    need(len(clips) == want == 2 * len(ctx.runs) - 1 and all(c["mp4_bytes"] > 0 for c in clips), "clips/index.json has %d clips" % len(clips))
    with open(ctx.path("log.txt"), encoding="utf-8") as f:
        log = f.read()
    for needle in (
        "difference(s) from the recorded games", "all as recorded", "project", "the most it may", "smoke hook: this trainer dies", "lstm-seed1 died (exit code", "PHASE 1 FAILED, so this cell waits", "ran out of GPU memory",
        "smoke hook: everything is killed", "phase 1 goes on at update", "PPO resumes at iteration", "one run at a time from here (the memory guard tripped)", "no longer finite", "failed its load check", "is recorded as failed", "RECORDED GAME",
    ):
        need(needle in log, "the log lacks %r" % needle)
    deaths = progress.read_jsonl(ctx.path("evaluator", "deaths.jsonl"))
    need(len([x for x in deaths if x["task"]]) == 1 + settings.GAME_TRIES, "%d evaluation workers died" % len(deaths))
    return "too little memory, a failed baseline, an over-long projection, the wall clock, a dead trainer, a dead worker, no GPU memory for two, a broken phase 1 whose cell waits, a kill in each phase, a guard trip with two runs, a NaN weight, a failed load check and a game that always fails, each resumed"

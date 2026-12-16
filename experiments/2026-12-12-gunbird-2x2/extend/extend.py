"""Trains `lstm-kick` seed 3 on from its 10M checkpoint to the end of its 25M schedule (plan.md, "Plan
changes", 2026-12-15 and 2026-12-16). Exploratory, and outside the 2x2's comparison.

It is outside src/ so that the 12 runs' `inputs` stay HEAD's. It imports src/ and lib/ from ``<clone>``, which
must hold the code the run was trained with (``SRC``, ``LIB``), and only reads there. What it replaces:

- the length: the run stops where the learning rate's line ends, the last whole rollout of 25M steps
  (24,999,936; a stop at 25,000,000 would never be reached, and its snapshot never taken);
- the snapshots after 10M: 10 games and a clip every 1M, 100 games and a clip at 15M and 20M, and at the end 100
  games and the recorded game;
- the runs: this one only.

    python -I -B -u -X utf8 extend.py go <clone> <out> <demos> <harness data> <ROMs> <checkpoints>
    python -I -B -u -X utf8 extend.py test <clone> <out> <the test core's library> <cpu | cuda>

``go`` first copies the finished run's folder to ``<out>``/state, checks every file's SHA-256 and the checkpoint's
against ``CHECKPOINT``, and moves the copy's done.json aside. Started again, it goes on from the last checkpoint.
``<out>`` must be the one folder named extend-25M, so that a second one can't start over. It deletes nothing.

Exit 0: done, with ``<out>``/summary.json. 1: refused. Otherwise src/settings.py's exit codes.
``test`` does all this small, in a new folder: it trains a run to its stop, extends it, is killed on the way and
goes on, and checks what came out."""

import dataclasses
import functools
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import types

os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["GIT_OPTIONAL_LOCKS"] = "0"  # git status must not write into the clone

EXPERIMENT = "experiments/2026-12-12-gunbird-2x2"
SRC, LIB = "a38f713e56e8e55c98d5e4ee38b8cbeb5a4fc998", "425f4eea85434a25b0df5fd4e0b0d0fc0686f790"
"""The git trees of src/ and lib/ at 0d8a456."""
CELL, SEED = "lstm-kick", 3
LSTM_NORM = "yes"
"""As the 2x2's LSTM cells were trained; the test uses it too, so that it runs the same network."""
CHECKPOINT = "44df589528ed0cd4e4d095cfbad56cc0583cb6abc3008565277f2c503e4f0574"
MARKS = (15_000_000, 20_000_000)
STOP_MIN = 900
"""The run stops for good here. The 2x2 took 4,644 of its 5,760 minutes, so this fits in what is left."""
BOSS_CLOCK = 2328
"""A boss that enters after this on the distance clock is late: the usual entrance is at 2,321 to 2,324, and two games
may differ by a step. A late one adds to the distance without the ship getting farther (results.md, "Deviations")."""


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout.strip()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def paths(repo):
    sys.path[:0] = [os.path.join(repo, *EXPERIMENT.split("/"), "src"), os.path.join(repo, "lib")]


def lengthen(conf):
    """Replaces the settings the module docstring lists, in this process. ``conf``: {"cell", "seed", "marks", "test"}."""
    import settings

    base = small(settings) if conf["test"] else settings.FULL
    end = base.schedule_steps // base.batch * base.batch
    longer = dataclasses.replace(base, seeds=(conf["seed"],), stop_steps=end)
    before = settings.snapshots

    def snapshots(scale, cell):
        if scale != longer:
            return before(scale, cell)
        out = before(base, cell)
        for b in range(base.snap_every, end, base.snap_every):
            if b > base.stop_steps:
                out[b] = ("final", "clip") if b in conf["marks"] else ("eval", "clip")
        out[end] = ("record", "final")
        return out

    settings.SCALES["extend"] = longer
    settings.snapshots = snapshots
    settings.order = lambda seeds: [(conf["cell"], conf["seed"])]
    return base, longer


def small(settings):
    """The smoke's scale with a schedule that, like the real one, isn't a number of whole rollouts."""
    return dataclasses.replace(settings.SMOKE, schedule_steps=330)


def files(root):
    return {os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"): sha256(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs}


def prepare(source, out, name, checkpoint):
    """Copies the run ``name`` and what the scheduler needs beside it from the state folder ``source``, once."""
    state = os.path.join(out, "state")
    if os.path.exists(state):
        return
    run = os.path.join("runs", name)
    if not os.path.exists(os.path.join(source, run, "done.json")):
        raise SystemExit("%s isn't done in %s" % (name, source))
    tmp = "%s.tmp-%d" % (state, time.time())  # one left by a kill stays: nothing here deletes
    os.makedirs(os.path.join(tmp, "runs"))
    singles = ("probe.npy", "baselines.json", "measure.json", "parallel.json")
    for f in singles:
        shutil.copy2(os.path.join(source, f), os.path.join(tmp, f))
    shutil.copytree(os.path.join(source, run), os.path.join(tmp, run))
    want = {**{f: sha256(os.path.join(source, f)) for f in singles}, **{"runs/%s/%s" % (name, f): h for f, h in files(os.path.join(source, run)).items()}}
    if files(tmp) != want:
        raise SystemExit("the copy of %s differs from it" % name)
    with open(os.path.join(tmp, run, "done.json"), encoding="utf-8") as f:
        done = json.load(f)
    if not want["runs/%s/checkpoint.pt" % name] == done["checkpoint_sha256"] == (checkpoint or done["checkpoint_sha256"]):
        raise SystemExit("the checkpoint of %s isn't the one expected" % name)
    os.rename(os.path.join(tmp, run, "done.json"), os.path.join(tmp, run, "done-before.json"))
    with open(os.path.join(out, "source-sha256.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"source": source, "driver": sha256(os.path.abspath(__file__)), "files": want}, f, indent=1, sort_keys=True)
    os.rename(tmp, state)
    print("copied %s: %d files, identical; it goes on from step %d" % (name, len(want), done["step"]), flush=True)


def trainer_command(path):
    return [sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "trainer", path]


def schedule(d):
    """src/'s scheduler over ``d``, with trainers that come back here for the longer settings."""
    import main
    import scheduler
    import trainers
    from gthrun.results import Invocations

    scheduler.Trainers = functools.partial(trainers.Trainers, command=trainer_command)
    ledger = os.path.join(os.path.dirname(d["state"]), "invocations.jsonl")
    inv = Invocations(ledger, os.path.join(d["extend"]["repo"], *EXPERIMENT.split("/")), fresh=not os.path.exists(ledger), exploratory=True).start()
    try:
        return main.schedule(d, inv.total_s, inv.beat)
    finally:
        inv.end()


def extend(d):
    """Trains and evaluates to the end. ``d``: `context.Context`'s dict with "extend": `lengthen`'s conf."""
    sched, _, code, _ = schedule(d)
    if code == 0:
        import progress

        s = summary(sched.ctx)
        progress.write_json(os.path.join(os.path.dirname(d["state"]), "summary.json"), s)
        for row in s:
            print(json.dumps(row), flush=True)
    return code


def summary(ctx):
    """A row for every snapshot's evaluation."""
    import context
    import settings

    (cell, seed), = ctx.runs
    rd, out = ctx.run_dir(settings.run_name(cell, seed)), []
    for nominal, kinds in settings.snapshots(ctx.scale, cell).items():
        for kind in sorted(set(kinds) & {"final", "eval"}):
            games = list(context.played(rd, nominal, kind, settings.seeds_of(ctx.scale, kind)).values())
            out.append({"snapshot": nominal, "step": context.sidecar(rd, nominal)["step"], "kind": kind, **measures(games)})
    return out


def measures(games):
    """Over a snapshot's games. ``outside_clock_frames``: those the distance leaves out, so the boss fights, the
    scenes and the boot script; the fights' own length needs bossfight.py."""
    firsts = [next((b for b in g["bosses"] if b["stage"] == 0), None) for g in games]
    reach = [b for b in firsts if b]
    row = {"games": len(games), "cleared_stage1": sum(g["stage"] >= 1 for g in games), "reached_boss": len(reach), "late_boss": sum(b["clock"] > BOSS_CLOCK for b in reach), "first_ship_reached_boss": sum(b is not None and g["ships"][0] >= b["clock"] for g, b in zip(games, firsts))}
    row["ships_left_at_boss"] = sum(b["ships_left"] for b in reach) / len(reach) if reach else None
    for name, f in (("distance", lambda g: g["distance"]), ("score", lambda g: g["score"]), ("outside_clock_frames", lambda g: g["frames"] - g["clock"])):
        v = [f(g) for g in games]
        mean = sum(v) / len(v)
        row[name] = {"mean": mean, "se": math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1) / len(v)) if len(v) > 1 else None}
    return row


def go(repo, out, demos, data, roms, checkpoints):
    if os.path.basename(out) != "extend-25M":
        raise SystemExit("<out> must be the one folder named extend-25M")
    if [git(repo, "rev-parse", "HEAD:" + p) for p in (EXPERIMENT + "/src", "lib")] != [SRC, LIB] or git(repo, "status", "--porcelain", "--", EXPERIMENT + "/src", "lib"):
        raise SystemExit("%s doesn't have 0d8a456's src/ and lib/, or has changes" % repo)
    paths(repo)
    conf = {"cell": CELL, "seed": SEED, "marks": list(MARKS), "test": False, "repo": repo}
    lengthen(conf)
    import main
    import settings

    prepare(os.path.join(repo, "runs", os.path.basename(EXPERIMENT), "state"), out, settings.run_name(CELL, SEED), CHECKPOINT)
    run = types.SimpleNamespace(id="gunbird-2x2-extend-25M", exp_dir=os.path.join(repo, *EXPERIMENT.split("/")), work=out)
    args = types.SimpleNamespace(device="cuda", data_dir=data, rom_dir=roms, demos=demos, checkpoints_dir=checkpoints, ram_cap_gb=26.0, accept_projection=True, release=[], hold=[], lstm_norm=LSTM_NORM)
    return extend({**main.full_context(run, args), "scale": "extend", "games_dir": os.path.join(out, "games"), "budget_min": STOP_MIN / settings.WALL_LIMIT, "extend": conf})


# The test.


def test(repo, out, core, device):
    if os.path.exists(out):
        raise SystemExit("%s exists: the test needs a new folder" % out)
    paths(repo)
    conf = {"cell": CELL, "seed": SEED, "marks": [200, 250], "test": True, "repo": repo}
    base, longer = lengthen(conf)
    import context
    import games
    import main
    import progress
    import settings
    import smoke
    from gthrun import resume

    settings.SCALES["smoke"] = dataclasses.replace(base, seeds=(SEED,))
    name, first, spec = settings.run_name(CELL, SEED), os.path.join(out, "first"), dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=core)
    d = {
        "id": "extend-test", "commit": git(repo, "rev-parse", "HEAD"), "scale": "smoke", "device": device, "spec": spec, "state": os.path.join(first, "state"), "progress": os.path.join(first, "progress"),
        "games_dir": os.path.join(first, "games"), "demos": os.path.join(out, "demos", "set"), "held_out": smoke.HELD_OUT, "phase1_slack": 5.0, "ram_cap_gb": 8.0 if device == "cpu" else 26.0, "budget_min": 60,
        "silence_s": 300.0, "accept_projection": True, "hold": [], "lstm_norm": LSTM_NORM, "release": [], "force_parallel": 1, "hooks": {}, "extend": conf,
    }
    d["demos_sha256"] = smoke.make_demos(spec, os.path.join(out, "demos"), jobs=2)
    d["baselines"], _ = smoke.make_baselines(d, os.path.join(out, "stand-ins"))
    need(schedule(d)[2] == 0, "the run to be extended didn't finish")
    source = files(os.path.join(first, "state"))
    wrong = os.path.join(out, "wrong")
    os.makedirs(wrong)
    try:
        prepare(os.path.join(first, "state"), wrong, name, "0" * 64)
    except SystemExit:
        pass
    need(not os.path.exists(os.path.join(wrong, "state")), "another checkpoint than the one expected was taken")
    second = os.path.join(out, "second")
    os.makedirs(second)
    prepare(os.path.join(first, "state"), second, name, None)
    prepare(os.path.join(first, "state"), second, name, None)  # again: nothing to do
    start = progress.read_json(os.path.join(second, "state", "runs", name, "done-before.json"))
    d = {**d, "scale": "extend", "state": os.path.join(second, "state"), "progress": os.path.join(second, "progress"), "games_dir": os.path.join(second, "games")}
    codes = []
    for hooks in ({"%s-kill-all-ppo-%d" % (name, start["iteration"] + 5): 1}, {"%s-die-ppo-%d" % (name, start["iteration"] + 8): 1}):
        path = os.path.join(second, "context-%d.json" % len(codes))
        progress.write_json(path, dict(d, hooks=hooks))
        codes.append(subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "context", path]).returncode)
    need(codes[0] != 0 and codes[1] == 0, "the killed start and its resume ended %s" % codes)

    rd = os.path.join(second, "state", "runs", name)
    rows, done = progress.read_jsonl(os.path.join(rd, "curve.jsonl")), progress.read_json(os.path.join(rd, "done.json"))
    iterations = longer.schedule_steps // longer.batch
    need(start["step"] == base.total and done["step"] == longer.stop_steps == iterations * longer.batch < longer.schedule_steps, "it went from %s to %s" % (start, done))
    need([r["iteration"] for r in rows] == list(range(rows[0]["iteration"], iterations + 1)), "the iterations have a gap or a repeat: %s" % [r["iteration"] for r in rows])
    need(all(abs(r["lr"] - 2.5e-4 * (1 - (r["iteration"] - 1) / iterations)) < 1e-12 for r in rows), "the learning rate left its line: %s" % [r["lr"] for r in rows])
    after = [r for r in rows if r["iteration"] > start["iteration"]]
    need(len(after) == iterations - start["iteration"] and all(r["distill_weight_0"] == 0 for r in after), "the pull came back")
    log = open(os.path.join(second, "state", "log.txt"), encoding="utf-8").read()
    need("PPO resumes at iteration %d, step %d" % (start["iteration"], start["step"]) in log and "this trainer dies" in log, "it didn't go on from the first run's end, or never died")
    old = os.path.join("runs", name, "snapshots").replace(os.sep, "/")
    kept = files(os.path.join(second, "state"))
    need(all(kept.get(f) == h for f, h in source.items() if f.startswith(old)), "a snapshot of the first run was taken again")
    need(files(os.path.join(first, "state")) == source, "the first run's folder changed")
    ctx = context.Context(d)
    net, long = settings.network(CELL, LSTM_NORM), settings.phase1_length(longer, settings.ppo_config(longer, settings.CELLS[CELL]["network"]), CELL)
    need(resume.load_ckpt(os.path.join(rd, "snapshots", context.sidecar(rd, longer.stop_steps)["file"]))["network"] == net and "norm" in net, "the last snapshot isn't of the network %s" % net)
    need(progress.read_json(os.path.join(rd, "phase1.json"))["length"] == long and long["steps"] > longer.pretraining(longer.pretrain_steps)[1], "phase 1 wasn't the cell's longer one, %s" % long)
    need(rows[0]["global_step"] == long["steps"] + longer.batch and rows[0]["distill_weight_0"] > 0, "PPO didn't start at phase 1's end with the pull on: %s" % rows[0])
    table = {r["snapshot"]: (r["kind"], r["games"]) for r in progress.read_json(os.path.join(second, "summary.json"))}
    want = {100: ("eval", 1), 125: ("final", 3), 150: ("eval", 1), 200: ("final", 3), 250: ("final", 3), 300: ("eval", 1), 320: ("final", 3)}
    need(table == want, "the evaluations are %s, not %s" % (table, want))
    for b in (150, 200, 250, 300):
        need(os.path.isdir(context.played(rd, b, "clip", (longer.clip_seed,))[longer.clip_seed]["recording"]), "no recorded game at %d" % b)
    need(len(progress.read_jsonl(os.path.join(d["games_dir"], "index.jsonl"))) == 1 and ctx.runs == [(CELL, SEED)], "the last recorded game wasn't delivered")
    print("extend test passed on %s: %d to %d steps, killed once and died once, evaluations %s" % (device, start["step"], done["step"], table), flush=True)
    return 0


def need(ok, what):
    if not ok:
        raise SystemExit("extend test: %s" % what)


def from_file(path, act):
    """Runs ``act`` after the settings of the context in ``path`` are in place here too."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    d = d.get("ctx", d)
    paths(d["extend"]["repo"])
    base, _ = lengthen(d["extend"])
    if d["extend"]["test"]:
        import settings

        settings.SCALES["smoke"] = dataclasses.replace(base, seeds=(d["extend"]["seed"],))
    return act(d, path)


def train(d, path):
    import trainer

    return trainer.main(path)


if __name__ == "__main__":
    mode, args = (sys.argv[1] if len(sys.argv) > 1 else None), sys.argv[2:]
    if mode == "trainer" and len(args) == 1:
        sys.exit(from_file(args[0], train))
    if mode == "context" and len(args) == 1:
        sys.exit(from_file(args[0], lambda d, _: extend(d)))
    if mode == "go" and len(args) == 6:
        sys.exit(go(*[os.path.abspath(a) for a in args]))
    if mode == "test" and len(args) == 4 and args[3] in ("cpu", "cuda"):
        sys.exit(test(*[os.path.abspath(a) for a in args[:3]], args[3]))
    sys.exit(__doc__)

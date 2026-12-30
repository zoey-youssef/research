"""The whole run on made-up games (`boss.toy`), small and on the CPU, through the same processes as the real one, with ends and faults planted at fixed updates: a kill, a pause, a full memory, the time limit, a stop by hand. Nothing here waits for a time to pass, so a slow machine only takes longer."""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import time
import types

import numpy as np
import torch
from gthrun import memguard

from boss import env, model, progress, settings, teaching

from . import chain, child, plan, prepare, stream, teachers, train

TOYS = {"gunbird": "toy", "gunhed": "toy-back", "batsugunsp": "toy"}
SHARP = 1500.0
"""What the made-up teachers' last layer is multiplied by, around its mean: an untrained network's choices are nearly even and hardly depend on the picture."""
FAULTS = {("memory", 5): "pause", ("start-1", 6): "kill", ("start-1", 10): "pause", ("start-2", 5): "memory", ("start-2", 9): "late", ("start-2", 11): "stop"}
"""{(step, updates done): what happens then, once}."""
LATE = "the-time-is-over"


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def refused(f, *errors):
    try:
        f()
    except errors as e:
        return str(e) or type(e).__name__
    raise AssertionError("a planted fault went unnoticed")


def specs_of():
    return {g: env.Spec.of(toy, settings.TOY_PROTOCOL) for g, toy in TOYS.items()}


def make_teacher(spec, state, seed):
    """An untrained network with strong opinions, stored as the training stores its agents."""
    torch.manual_seed(seed)
    hwc, mask = (*spec.settings["obs_size"], 3), env.allowed(spec)
    os.makedirs(state)
    np.save(os.path.join(state, "probe.npy"), env.random_pictures(spec, mask, 8 + settings.PICTURES - 1, seed))
    ctx = types.SimpleNamespace(path=lambda *p: os.path.join(state, *p), scale=types.SimpleNamespace(probe_n=8), picture_hwc=hwc, mask=mask, names=[spec.game])
    policy = model.make_policy(hwc, mask, spec.game)
    batch = model.probe_batch(np.load(os.path.join(state, "probe.npy")), 8)
    with torch.no_grad():
        policy.actors[0].weight.mul_(SHARP)
        policy.actors[0].bias.sub_(model.logits(policy, batch, torch.device("cpu")).mean(0).float())
    folder = os.path.join(state, "runs", "four-seed2", "snapshots")
    model.save_snapshot(os.path.join(folder, "1.pt"), policy, ctx, snapshot_id=spec.game, arm="four", frames=1, nominal="80M", device="cpu")
    progress.write_json(os.path.join(folder, "80M.json"), {"file": "1.pt", "snapshot_id": spec.game, "nominal": "80M", "arm": "four", "seed": 2})
    return teaching.whole(state, "four-seed2", "80M")


def games(at, log=lambda _: None):
    """Made-up teachers and their stored games: (the specs, {game: its teacher}, {game: the folder of its games})."""
    specs, found, folders = specs_of(), {}, {}
    was, teachers.WORKERS = teachers.WORKERS, 2
    try:
        for k, (g, s) in enumerate(specs.items()):
            found[g], folders[g] = make_teacher(s, at("state", g), k), at("games", g)
            teachers.play_all(s, found[g], folders[g], plan.SMOKE.games, log)
    finally:
        teachers.WORKERS = was
    return specs, found, folders


def spoil(folder, out, how):
    """A copy of the stored games in ``folder`` that ``how`` has changed."""
    shutil.copytree(folder, out)
    for s in prepare.seeds_of(plan.SMOKE):
        path = os.path.join(out, "%d.npz" % s)
        with np.load(path) as z:
            was = dict(z)
        np.savez_compressed(path, **{**was, **how(was)})
    return out


def plant(job):
    """In a step's process: makes its faults happen. Each leaves a mark, and doesn't come again."""
    name, folder = job["step"]["name"], os.path.join(os.path.dirname(job["log"]), "faults")
    os.makedirs(folder, exist_ok=True)
    draw, now = stream.Pictures.draw, [0]

    def due(what):
        """Whether ``what`` happens at this update, for the first time."""
        mark = os.path.join(folder, "%s-%d" % (name, now[0]))
        if FAULTS.get((name, now[0])) != what or os.path.exists(mark):
            return False
        child.touch(mark)
        return True

    def drawn(self, asked=lambda: None):
        now[0] = self.at
        if due("kill"):
            os._exit(9)
        if due("memory"):
            raise memguard.MemoryCapExceeded("made up")
        if due("late"):  # it says that the time is over, and waits for a picture until it is told to leave
            child.touch(os.path.join(folder, LATE))
            while True:
                asked()
                time.sleep(0.05)
        for word in (chain.PAUSE, chain.STOP):
            if due(word):
                progress.write_text(job["halt"], word)
        return draw(self, asked)

    stream.Pictures.draw = drawn


def child_main(path):
    job = progress.read_json(path)
    if job["step"]:
        plant(job)
    return child.main(path)


def runner(base, specs, found, folders, command, log):
    job = {
        "scale": "smoke", "device": "cpu", "threads": 1, "ram_cap_gb": 4.0, "specs": {g: {**dataclasses.asdict(s), "protocol": dict(s.protocol)} for g, s in specs.items()}, "folders": folders, "binding": {"inputs": "made up"},
        "teachers": {g: os.path.dirname(x["probe"]) for g, x in found.items()}, "taught": {g: ("four-seed2", "80M", x["sha256"]) for g, x in found.items()}, "stored": {g: prepare.fingerprint(f, prepare.seeds_of(plan.SMOKE)) for g, f in folders.items()}, "yardstick": None,
    }
    r = chain.Runner(base, os.path.join(base, "run"), os.path.join(base, "data"), job, command, log)

    def waited():
        """Goes on once a pause has begun."""
        if os.path.exists(r.halt_file) and os.path.exists(r.at("status.txt")) and open(r.at("status.txt")).read() == "paused\n":  # noqa: SIM115
            need(r.process.poll() is not None, "a pause with a process still there")
            os.remove(r.halt_file)
        if os.path.exists(r.at("faults", LATE)):
            os.remove(r.at("faults", LATE))
            r.limit_s = 0.001

    r.waited = waited
    return r


def run(work, command, log=print):
    """The whole run, stopped by hand once and started again. Returns what `chain.whole` does."""
    shutil.rmtree(work, ignore_errors=True)
    at, scale = lambda *p: os.path.join(work, *p), plan.SMOKE
    specs, found, folders = games(at)
    r = runner(at(), specs, found, folders, command, log)
    refused(lambda: runner(at(), specs, found, folders, command, log), SystemExit)  # two at once
    r.prepared()
    out = chain.whole(scale, r.do, r.say, 1e9)
    need(out["late"] and all(set(x) == {1} for x in out["starts"].values()) and "Only 1 of 2 starts" in chain.told_out(out), "the time limit: %s" % out["late"])
    need(os.path.exists(r.at("steps", "start-2", "state.pt")) and not os.path.exists(r.at("steps", "start-2", "reading.json")), "the time limit: the start wasn't saved")
    with open(r.at("log.txt"), encoding="utf-8") as f:
        said = f.read()
    need("start-2 leaves, saved: signal 15" in said and "crashed" not in said, "the time limit: the start didn't save itself when it was told to leave")
    spent = r.spent
    r.lock.close()
    r = runner(at(), specs, found, folders, command, log)
    need(r.spent == spent > 1, "the time spent was forgotten: %s, %s" % (r.spent, spent))
    r.prepared()
    try:
        chain.whole(scale, r.do, r.say, 1e9)
        raise AssertionError("the stop by hand went unnoticed")
    except chain.Over as e:
        need(e.by_hand, "it ended by itself: %s" % e)
    need(not os.path.exists(r.halt_file) and not os.path.exists(r.at("steps", "start-2", "reading.json")), "the stop")
    first = os.stat(r.at("steps", "start-1", "reading.json")).st_mtime_ns
    r.lock.close()
    r = runner(at(), specs, found, folders, command, log)
    r.prepared()
    out = chain.whole(scale, r.do, r.say, 1e9)
    need(os.stat(r.at("steps", "start-1", "reading.json")).st_mtime_ns == first, "a finished start was done again")
    with open(r.at("log.txt"), encoding="utf-8") as f:
        need("start-2 goes on after 9 of 16 updates" in f.read(), "after the time limit the start didn't go on from where it was")
    r.lock.close()
    met = set(os.listdir(r.at("faults")))
    need(met == {"%s-%d" % k for k in FAULTS}, "faults that didn't come: %s" % met)
    need(out["late"] is None and out["together"] and set(out["starts"]) == {"T-0.0003", "T1-0.0003", "T-0.001", "T1-0.001"} and all(set(x) == {1, 2} for x in out["starts"].values()), out["starts"])
    need({"memory.txt", "start-1.txt", "start-2.txt"} == set(os.listdir(r.at("news"))), "the news")
    need(not [f for _, _, fs in os.walk(r.at("steps")) for f in fs if f.startswith("state")], "a saved state stayed")

    checked = progress.read_jsonl(r.at("steps", "memory", "curve.jsonl"))
    need([x["update"] for x in checked] == list(range(0, scale.memory + 1, scale.memory_look)), "the memory check didn't begin again after its pause: %s" % checked)

    # The start that was killed and paused is the one that nothing happened to, number by number.
    torch.set_num_threads(1)
    data = prepare.Data(specs, folders, lambda *p: at("data", *p), scale, torch.device("cpu"))
    guard = types.SimpleNamespace(check=lambda: None, sample=lambda: 0, overall_peak=0)
    step = plan.start_steps(scale, 1)[0]
    yardstick = progress.read_json(at("data", "prepared.json"))["yardstick"]
    plain = train.run(step, data, lambda *p: at("plain", *p), yardstick, {}, log=lambda _: None, guard=guard)
    broken = progress.read_json(r.at("steps", "start-1", "reading.json"))
    need(plain["order"] == broken["order"] and plain["networks"] == broken["networks"] and plain["wrong_token"] == broken["wrong_token"], "a stop changed the start: %s, %s" % (plain["networks"], broken["networks"]))
    curves = [[x["update"] for x in progress.read_jsonl(p)] for p in (at("plain", "curve.jsonl"), r.at("steps", "start-1", "curve.jsonl"))]
    need(curves[0] == curves[1] == list(range(0, scale.updates + 1, scale.look)), curves)
    for pair in plan.start_steps(scale, 1, together=False):  # what it does when the four don't fit into the memory
        half = train.run(pair, data, lambda *p, name=pair.name: at(name, *p), yardstick, {}, log=lambda _: None, guard=guard)
        need(half["order"] == plain["order"] and half["networks"] == {k: plain["networks"][k] for k in half["networks"]} and len(half["networks"]) == 2, "a pair by itself comes out otherwise")
    faults(at, data, found, yardstick, step, guard)
    return out


def faults(at, data, found, yardstick, step, guard):
    """What must be refused, without a process for each."""
    scale, judge = plan.SMOKE, plan.JUDGE
    folder = data.folders[judge]
    teacher = prepare.nets.Today(data.hwc, data.mask)
    teacher.policy.load_state_dict(torch.load(found[judge]["path"], weights_only=False)["policy"])
    prepare.aligned(teacher, data, prepare.MARKS, judge)

    def with_games(name, how):
        other = {**data.folders, judge: spoil(folder, at("spoilt", name), how)}
        d = prepare.Data(data.specs, other, lambda *p: at("spoilt", name + "-run", *p), scale, data.device)
        os.makedirs(d.at("aside"))
        stream.aside(d.specs[judge], other[judge], d.picks(prepare.MARKS, judge)[0], d.file(prepare.MARKS, judge))
        prepare.aligned(teacher, d, prepare.MARKS, judge)

    need("stored odds" in refused(lambda: with_games("late", lambda z: {"odds": np.roll(z["odds"], 1, axis=0)}), prepare.Refused), "late odds")
    refused(lambda: with_games("pressed", lambda z: {"decisions": z["decisions"] ^ 4}), prepare.Refused, stream.Broken)  # left for right
    need("ends at" in refused(lambda: with_games("short", lambda z: {"decisions": z["decisions"][:-3], "odds": z["odds"][:-3]}), stream.Broken), "a game that is too short")
    quiet = dict(log=lambda _: None)
    need("aren't those" in refused(lambda: prepare.run(data, found, {judge: "0" * 64}, yardstick, **quiet), prepare.Refused), "other stored games")
    need("another file" in refused(lambda: teachers.find({judge: at("state", judge)}, {judge: ("four-seed2", "80M", "0" * 64)}), SystemExit), "another teacher")
    go = lambda name, step=step, binding={}, **kw: train.run(step, data, lambda *p: at(name, *p), yardstick, binding, guard=guard, **quiet, **kw)  # noqa: E731, B006

    asked = iter([None] * 6 + ["enough"] * 99)
    refused(lambda: go("other", halt=lambda: next(asked)), train.Halted)
    need("other code" in refused(lambda: go("other", binding={"inputs": "changed"}), prepare.Refused), "a state of other code")
    real = memguard.MemoryGuard(1, lambda _: None).start()  # the guard itself, over its limit from the start
    try:
        refused(lambda: train.run(step, data, lambda *p: at("over", *p), yardstick, {}, guard=real, **quiet), memguard.MemoryCapExceeded)
    finally:
        real.stop()
    least = prepare.LEAST_GB
    try:
        prepare.LEAST_GB = 1e9
        need("disk" in refused(lambda: go("full"), prepare.Refused), "a full disk")
        prepare.LEAST_GB = least
        need("disk" in refused(lambda: go("filling", tell=lambda done, _: setattr(prepare, "LEAST_GB", 1e9 if done >= 3 else least)), prepare.Refused), "a disk that fills up")
        need(os.path.exists(at("filling", "state.pt")), "what was done before the disk was full is lost")
    finally:
        prepare.LEAST_GB = least
    learn = train.Learner.learn
    try:
        train.Learner.learn = lambda self, *a: learn(self, *a) * float("nan")
        need("isn't finite" in refused(lambda: go("nan"), train.NotFinite), "a number that isn't finite in a start")
    finally:
        train.Learner.learn = learn
    # Stopped between its last look and its reading: one line of the curve for each look.
    write = progress.write_json
    try:
        progress.write_json = lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
        refused(lambda: go("last"), KeyboardInterrupt)
    finally:
        progress.write_json = write
    go("last")
    need([x["update"] for x in progress.read_jsonl(at("last", "curve.jsonl"))] == list(range(0, scale.updates + 1, scale.look)), "a look counted twice")
    pictures = stream.Pictures({judge: data.specs[judge]}, data.folders, [teachers.SEED], scale, 1)
    try:
        pictures.give_back(pictures.draw())
        pictures.pools[judge].process.kill()
        pictures.pools[judge].process.join()
        need("has died" in refused(lambda: [pictures.give_back(pictures.draw()) for _ in range(99)], stream.Broken), "a dead playing process")
    finally:
        pictures.close()


def told(out):
    return json.dumps({"outcome": [out["read"]["gap_word"], out["read"]["rate_word"]], "Gunhed": {n: {k: round(x[plan.JUDGE], 3) for k, x in v.items()} for n, v in out["starts"].items()}})

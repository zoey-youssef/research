"""The whole copy test on the two made-up games of `boss.toy`, small: teachers with strong opinions play, a run is broken off and goes on, and faults that are planted must be noticed. On the CPU in the
checks, and on the Mac's graphics card with `--stage copy --copy-scale smoke`."""

from __future__ import annotations

import dataclasses
import json
import multiprocessing
import os
import queue
import shutil
import sys
import time
import types

import numpy as np
import psutil
import torch

from boss import env, model, progress, settings, teaching

from . import plan, stream, teachers, train

GAMES = ("toy-back", "toy")
SHARP = 1500.0
"""What the made-up teachers' last layer is multiplied by, around its mean: an untrained network's choices are nearly even and hardly depend on the picture."""


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def refused(f, *errors):
    try:
        f()
    except errors as e:
        return str(e) or type(e).__name__
    raise AssertionError("a planted fault went unnoticed")


class Guard:
    """Stands in for the memory guard; it breaks a run off at its ``at``-th question."""

    def __init__(self, at=None):
        self.at, self.asked, self.overall_peak = at, 0, 0

    def check(self):
        self.asked += 1
        if self.asked == self.at:
            raise MemoryError("made up")


def make_teacher(spec, state, seed, device="cpu"):
    torch.manual_seed(seed)
    hwc, mask = (*spec.settings["obs_size"], 3), env.allowed(spec)
    os.makedirs(state)
    np.save(os.path.join(state, "probe.npy"), env.random_pictures(spec, mask, 8 + settings.PICTURES - 1, seed))
    ctx = types.SimpleNamespace(path=lambda *p: os.path.join(state, *p), scale=types.SimpleNamespace(probe_n=8), picture_hwc=hwc, mask=mask, names=[spec.game])
    policy = model.make_policy(hwc, mask, spec.game)
    last = [m for m in policy.modules() if isinstance(m, torch.nn.Linear) and m.out_features == len(mask)]
    need(len(last) == 1, "the layer that gives the choices")
    batch = model.probe_batch(np.load(os.path.join(state, "probe.npy")), 8)
    with torch.no_grad():
        last[0].weight.mul_(SHARP)
        last[0].bias.sub_(model.logits(policy, batch, torch.device("cpu")).mean(0).float())
    folder = os.path.join(state, "runs", "four-seed2", "snapshots")
    model.save_snapshot(os.path.join(folder, "1.pt"), policy, ctx, snapshot_id=spec.game, arm="four", frames=1, nominal="80M", device=device)
    progress.write_json(os.path.join(folder, "80M.json"), {"file": "1.pt", "snapshot_id": spec.game, "nominal": "80M", "arm": "four", "seed": 2})
    return teaching.whole(state, "four-seed2", "80M")


def dies(specs, found, folders, root, scale, device, at):
    """A whole process that ends at update ``at`` without a word, as when it is killed."""
    train.run(specs, found, folders, lambda *p: os.path.join(root, *p), scale, torch.device(device), log=lambda _: None, guard=Guard(), code="this", die_at=at)


def killed(*args):
    """Runs `dies` and waits until all that it began is gone too."""
    p, seen = multiprocessing.get_context("spawn").Process(target=dies, args=args), set()
    p.start()
    while p.is_alive():
        try:
            seen.update(psutil.Process(p.pid).children(recursive=True))
        except psutil.Error:
            pass
        time.sleep(0.2)
    need(p.exitcode == 9 and len(seen) >= len(args[0]), "it wasn't killed: %s, %s" % (p.exitcode, seen))
    _, left = psutil.wait_procs(seen, timeout=15)
    need(not left, "these stayed after a kill: %s" % left)


def run(work, device, log=print):
    shutil.rmtree(work, ignore_errors=True)
    at = lambda *p: os.path.join(work, *p)  # noqa: E731
    scale, device = plan.SCALES["smoke"], torch.device(device)
    specs = [env.Spec.of(g, settings.TOY_PROTOCOL) for g in GAMES]
    found = {s.game: make_teacher(s, at("state", s.game), k) for k, s in enumerate(specs)}
    need(refused(lambda: teachers.find({"toy": at("state", "toy")}, {"toy": ("four-seed2", "80M", "0" * 64)}), SystemExit), "another file")
    need(teachers.find({"toy": at("state", "toy")}, {"toy": ("four-seed2", "80M", found["toy"]["sha256"])})["toy"] == found["toy"], "the teacher's file")

    # They play, and what is there isn't played again.
    folders = {g: at("games", g) for g in GAMES}
    for s in specs:
        played = teachers.play_all(s, found[s.game], folders[s.game], scale.games, log)
        need(all(x["decisions"] > 20 for x in played.values()), "short games")
        stored = at("stored", s.game)
        shutil.copytree(folders[s.game], stored)
        need(teachers.differences(played, stored) == 0, "the same games differ")
        os.remove(os.path.join(folders[s.game], "1001.json"))
        kept = os.stat(os.path.join(folders[s.game], "1000.npz")).st_mtime_ns
        need(teachers.differences(teachers.play_all(s, found[s.game], folders[s.game], scale.games, log), stored) == 0 and os.stat(os.path.join(folders[s.game], "1000.npz")).st_mtime_ns == kept, "played again")
        one = progress.read_json(os.path.join(stored, "1002.json"))
        progress.write_json(os.path.join(stored, "1002.json"), {**one, "score": one["score"] + 1})
        os.remove(os.path.join(stored, "1003.json"))
        need(teachers.differences(played, stored) == 2, "another score and a missing game")

    # Odds that are one decision late, and a button that wasn't pressed.
    def spoilt(name, how):
        other = at("spoilt", name)
        shutil.copytree(folders["toy"], other)
        for s in range(teachers.SEED, teachers.SEED + scale.games):
            with np.load(os.path.join(other, "%d.npz" % s)) as z:
                was = dict(z)
            np.savez_compressed(os.path.join(other, "%d.npz" % s), **{**was, **how(was)})
        return refused(lambda: train.run(specs, found, {**folders, "toy": other}, lambda *p: at("run-" + name, *p), scale, device, log=log, guard=Guard(), code="this"), train.Refused, stream.Broken)

    need("stored odds" in spoilt("late", lambda z: {"odds": np.roll(z["odds"], 1, axis=0)}), "late odds")
    spoilt("pressed", lambda z: {"decisions": z["decisions"] ^ 4})  # left for right: other pictures, or another end
    need("ends at" in spoilt("short", lambda z: {"decisions": z["decisions"][:-3], "odds": z["odds"][:-3]}), "a game that is too short")

    # A run that is killed, then stopped by the memory guard, and goes on.
    go = lambda guard, name="run", code="this", scale=scale: train.run(specs, found, folders, lambda *p: at(name, *p), scale, device, log=log, guard=guard, code=code)  # noqa: E731
    killed(specs, found, folders, at("run"), scale, device.type, 27)
    curve = lambda: [r["update"] for r in progress.read_jsonl(at("run", "curve.jsonl"))]  # noqa: E731
    need(curve() == [0, 20], curve())
    progress.append(at("run", "curve.jsonl"), {"update": 40, "late": True})  # written, and the state after it not
    need("made up" in refused(lambda: go(Guard(25)), MemoryError), "the second stop")
    need(curve() == [0, 20, 40], curve())
    need("['code']" in refused(lambda: go(Guard(), code="other"), train.Refused), "a state of other code")
    need("['scale']" in refused(lambda: go(Guard(), scale=dataclasses.replace(scale, looked=95)), train.Refused), "a state of another scale")
    drawn, learned, draw, learn = [], [], stream.Pool.draw, train.Net.learn

    def seen_draw(pool):
        got = draw(pool)
        drawn.append({s for s, _ in got[1]})
        return got

    def seen_learn(net, batches, lr):
        learned.append((net, [x for b in batches for x in b], lr))
        return learn(net, batches, lr)

    stream.Pool.draw, train.Net.learn = seen_draw, seen_learn
    try:
        out = go(Guard())
    finally:
        stream.Pool.draw, train.Net.learn = draw, learn
    # What the answer rests on: no game that is kept aside is learned from, and the joint copy learns from the very batches of the single ones, at the same rate.
    seeds = range(teachers.SEED, teachers.SEED + scale.games)
    apart, rest = plan.split(seeds, scale.aside)
    need(set().union(*drawn) == set(rest) and not set().union(*drawn) & set(apart), "games kept aside were learned from, or others never")
    of_one, each = len(GAMES) + 1, len(learned) // (len(GAMES) + 1)
    need(each > 60 and len(learned) == of_one * each and len(drawn) == len(GAMES) * each, (len(learned), len(drawn)))
    for k in range(0, len(learned), of_one):
        *single, joint = learned[k : k + of_one]
        need([id(x) for _, b, _ in single for x in b] == [id(x) for x in joint[1]] and len({lr for *_, lr in learned[k : k + of_one]}) == 1, "the joint copy got other batches or another rate")
    rounds = len(out["rounds"])
    need(rounds == (1 if out["rounds"][0]["reading"] == plan.ENOUGH else 2) and out["reading"] == out["rounds"][-1]["reading"] and curve() == list(range(0, scale.updates * rounds + 1, scale.look)), (out, curve()))
    rows = progress.read_jsonl(at("run", "curve.jsonl"))
    need(all(abs(x) < 1e-6 for v in rows[0]["closed"].values() for x in v.values()), "an untrained copy has closed something")
    need(all(out["joint"][g] > 0.1 and out["single"][g] > 0.1 for g in GAMES), "nothing was learned: %s" % out)
    again = go(Guard())
    need({k: again[k] for k in ("reading", "joint", "single")} == {k: out[k] for k in ("reading", "joint", "single")} and curve() == [r["update"] for r in rows], "a finished run went on")

    # A playing process that dies, a disk that is full, a number that isn't finite.
    draw, least, distance = stream.Pool.draw, train.LEAST_GB, train.Net.distance

    def dead(pool):
        if pool.process.is_alive():
            pool.process.kill()
            pool.process.join()
        pool.have, pool.uses = [], {}
        while True:
            try:
                pool.ready.get(timeout=0.5)
            except queue.Empty:
                break
        return draw(pool)

    try:
        stream.Pool.draw = dead
        need("has died" in refused(lambda: go(Guard(), "dead"), stream.Broken), "a dead playing process")
        stream.Pool.draw, train.LEAST_GB = draw, 1e9
        need("disk" in refused(lambda: go(Guard(), "full"), train.Refused), "a full disk")
        train.LEAST_GB = least
        train.Net.distance = lambda net, *a: distance(net, *a) if train.aligned.__code__ is sys._getframe(1).f_code else float("nan")
        need("alike" in refused(lambda: go(Guard(), "nan"), train.Refused) and not os.path.exists(at("nan", "state.pt")), "a number that isn't finite")
    finally:
        stream.Pool.draw, train.LEAST_GB, train.Net.distance = draw, least, distance

    # The kept version is what was measured.
    ck = torch.load(at("run", "copy-joint.pt"), weights_only=False)
    hwc, mask = (*specs[0].settings["obs_size"], 3), env.allowed(specs[0])
    policy = model.make_policy(hwc, mask, "toy")
    policy.load_state_dict(ck["policy"])
    odds, columns = teachers.odds(folders["toy"], range(teachers.SEED, teachers.SEED + scale.games))
    picks = train.picks_of(odds, plan.split(range(teachers.SEED, teachers.SEED + scale.games), scale.aside)[0], scale.looked)
    p = torch.from_numpy(np.stack([odds[s][k] for s in sorted(picks) for k in picks[s]])).to(device)
    now = train.Net(policy, columns, device).distance(np.load(at("run", "aside-toy.npy"), mmap_mode="r"), p)
    need(abs(now - ck["distance"]["toy"]) < 1e-4 and abs(plan.closed(now, out["untrained"]["toy"]) - out["joint"]["toy"]) < 1e-3, (now, ck["distance"], out))
    return json.dumps({"reading": out["reading"], "joint": {g: round(x, 3) for g, x in out["joint"].items()}, "single": {g: round(x, 3) for g, x in out["single"].items()}, "rounds": rounds})

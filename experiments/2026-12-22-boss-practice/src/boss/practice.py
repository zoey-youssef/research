"""A6: practice games in which the boss was outlasted, against the recorded kill from the same start point (plan.md, "Before
training: may the new reward be used?"). Both are counted by the training's own counter, from the start point to the clear."""

from __future__ import annotations

import os
import time

import gymnasium as gym
import numpy as np

from hold import kill, versions

from . import context, env, progress, reward, settings, starts, tasks

GAMES_EACH, FIRST_SEED = 100, 7000
OUTLASTED, KILLED, LOST, CUT = "outlasted", "killed", "lost", "cut off"


def total(weight, counts):
    """What a list of steps' counts pays, in the scorer's units."""
    return sum(reward.pay(weight, c) for c in counts) / settings.REWARD_SCALE


def recorded(table, point, game):
    """{version: what the recorded win returns from ``point`` to its clear}."""
    at = np.flatnonzero(np.cumsum(table.frames) == point["frame"])
    if len(at) != 1 or table.rows[at[0]].tolist() != point["row"]:
        raise ValueError("%s: the recording has no such row" % point["file"])
    c, counts = reward.Counter(game), []
    c.begin(point["row"], start=point, frames=0)
    for t in range(int(at[0]) + 1, len(table)):
        counts.append(c.step(table.rows[t].tolist(), int(table.frames[t])))
        if counts[-1]["clears"]:
            break
    if not counts or not counts[-1]["kills"]:
        raise ValueError("%s: its recording doesn't go on to a kill" % point["file"])
    return {n: total(_weights(n), counts) for n in kill.COMPARED}


def _weights(version):
    return {k: settings.REWARD_SCALE * w for k, w in versions.weights()[version].items()}


class ToTheClear(gym.Wrapper):
    """A training environment whose game ends at its first clear, and which keeps what every step counted and where it started."""

    def __init__(self, env):
        super().__init__(env)
        self.counts, self.drawn = [], []
        draw = env.set.draw
        env.set.draw = lambda *a: self.drawn.append(draw(*a)) or self.drawn[-1]

    def step(self, action):
        obs, r, terminated, truncated, info = self.env.step(action)
        self.counts.append(info["reward_terms"])
        return obs, r, bool(terminated or self.counts[-1]["clears"]), truncated, info


def play(job):
    """One practice game to its first clear or its end, in a worker: ``job``: {"ctx", "name", "levels" (the file of the agent's
    windows), "seed", "die" (the smoke's)}."""
    from gthrl.evaluate import play_game

    from . import jobs, model

    t0, ctx = time.time(), context.Context(job["ctx"])
    side = context.sidecar(ctx.run_dir(job["name"]))
    policy, _ = jobs.policy_of({
        "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "snapshot": os.path.join(ctx.run_dir(job["name"]), "snapshots", side["file"]), "snapshot_id": side["snapshot_id"], "probe": ctx.path("probe.npy"),
    })
    if job["die"]:
        os._exit(9)
    e = ToTheClear(env.make_training(ctx.spec, settings.KILL, (ctx.d["starts"], job["levels"])))
    try:
        out = play_game(policy, e, game=0, frame_stack=model.FRAME_STACK, life_loss_ends_episode=False, greedy=False, seed=job["seed"])
    finally:
        e.close()
    last = e.counts[-1]
    how = (KILLED if last["kills"] else OUTLASTED) if last["clears"] else CUT if out["truncated"] else LOST
    returns = {n: total(_weights(n), e.counts) for n in kill.COMPARED}
    if not np.isclose(out["return"], settings.REWARD_SCALE * returns[versions.KILL], rtol=0, atol=1e-6):
        raise ValueError("the environment paid %g, its counts give %g" % (out["return"], settings.REWARD_SCALE * returns[versions.KILL]))
    return {
        "agent": job["agent"], "seed": job["seed"], "file": e.drawn[0]["file"], "how": how, "steps": len(e.counts), "returns": returns,
        "scored_steps": sum(c[versions.SCORED] for c in e.counts), "ships_lost": sum(c["lost"] for c in e.counts), "seconds": time.time() - t0,
    }


def run(d, windows, tables, *, watchdog, beat, each=GAMES_EACH, workers=3, die=None):
    """[A6's games, the outlasted ones with "recorded"]. ``d``: `context.Context`'s dict, its "state" this stage's own folder; ``windows``:
    {agent: the file with the levels it had reached}; ``tables``: {recording: its table}. Every finished game is on disk, so a rerun
    goes on. ``die``: (agent, seed) of a game that kills its worker, the smoke's."""
    from gthrl.evalpool import EvalPool

    ctx = context.Context(d)
    points = {p["file"]: p for p in starts.Set(d["starts"]).points}
    if not os.path.exists(ctx.path("probe.npy")):
        e = env.base(ctx.spec)
        try:
            frames = env.random_steps(e, ctx.mask, ctx.scale.probe_n + 3, 12345)
        finally:
            e.close()
        os.makedirs(d["state"], exist_ok=True)
        np.save(ctx.path("probe.tmp.npy"), frames)
        os.replace(ctx.path("probe.tmp.npy"), ctx.path("probe.npy"))
    file = lambda agent, seed: ctx.path("practice", "%s-%d.json" % (agent, seed))  # noqa: E731
    todo = [(a, s) for a in windows for s in range(FIRST_SEED, FIRST_SEED + each)]
    pool = EvalPool(workers=workers, initializer=tasks.init_worker, initargs=(2,), tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)

    def drain(put):
        while pool.pending():
            watchdog.look()
            beat()
            for key, how, value in pool.pump(wait_s=1.0):
                if how != "done":
                    raise RuntimeError("practice, %s: %s" % (key, value))
                put(key, value)

    try:
        for a in windows:
            if context.sidecar(ctx.run_dir(settings.reference(a))) is None:
                pool.submit(a, tasks.reference, {"ctx": d, "name": settings.reference(a), "agent": a, "path": d["lost"][a], "sha256": d["lost_sha256"][a]}, priority=0)
        drain(lambda key, value: print("practice: %s" % value, flush=True))
        for a, s in todo:
            if not os.path.exists(file(a, s)):
                pool.submit("%s-%d" % (a, s), tasks.practice, {"ctx": d, "name": settings.reference(a), "agent": a, "levels": windows[a], "seed": s, "die": die == (a, s)}, priority=1)
        drain(lambda key, value: progress.write_json(file(value["agent"], value["seed"]), value))
    finally:
        pool.close()
    out = []
    for a, s in todo:
        g = progress.read_json(file(a, s))
        if g["how"] == OUTLASTED:
            p = points[g["file"]]
            g["recorded"] = recorded(tables[p["recording"]], p, ctx.spec.about)
        out.append(g)
    return out


def levels_file(source, sha256, out):
    """The windows that an agent of the stopped run had reached (its snapshot's file), as the environments read them."""
    got = progress.sha256(source)
    if got != sha256:
        raise ValueError("%s has SHA-256 %s, not the recorded %s" % (source, got, sha256))
    progress.write_json(out, {"released": True, "levels": progress.read_json(source)["windows"]["levels"]})
    return out

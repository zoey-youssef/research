"""The verdict's games, from fixed places in the fight, on the Mac (plan.md, Amendment 1): before the training by the agents that don't
train (`before`: can the measure tell skill from none?), after it by the six trained ones (`after`). Every finished game is on disk, so the
same call goes on where it stopped. `boss.starts.fixed_places` drew the places of the first plan and is not used.

Under ``state``: ``untrained-<n>.pt``, ``probe.npy``, ``fixed-places.json`` ({group: its places}), ``measure.json``, ``evaluator/`` and
``runs/<name>/`` with ``games/fixed/``, ``recordings/fixed/`` and, for those that don't train, ``snapshots/``."""

from __future__ import annotations

import dataclasses
import os

import numpy as np

from . import context, measures, progress, rules, settings, starts, tasks

SEED = 2_000_000
"""Of the places and the games. The games seen before the measure was fixed had seeds under 1,000,000 and other draws of places."""
GROUP = 100_000
KIND = "fixed"
POLL_S = 1.0


class Stop(Exception):
    def __init__(self, code, why):
        super().__init__(why)
        self.code = code


@dataclasses.dataclass(frozen=True)
class Player:
    name: str
    snapshot: str
    snapshot_id: str
    probe: str
    """The frames that its snapshot's reference outputs are for: it must give them again here before it plays."""
    step: int
    arm: str


def group_of(name):
    """Whose places and seeds ``name`` plays: 0 for the starting agents and everything compared with them; each untrained
    network has a group of its own, because two that play almost at random would otherwise play the same games."""
    return next((i + 1 for i, a in enumerate(settings.UNTRAINED) if name == settings.reference(a)), 0)


def places(points, scale, group):
    """[{"place": "L<level>-<i>", "seed", "file"}]. Game i of a level starts in win i mod their number."""
    out = []
    for level in scale.fixed_levels:
        for i in range(scale.fixed_each):
            choices = points.choices(points.wins[i % len(points.wins)], level)
            p = choices[int(np.random.default_rng([SEED, group, level, i]).integers(len(choices)))]
            out.append({"place": "L%d-%03d" % (level, i), "seed": SEED + GROUP * group + 1000 * level + i, "file": p["file"]})
    return out


def places_of(ctx, name):
    return progress.read_json(ctx.path("fixed-places.json"))[str(group_of(name))]


def played(ctx, name, snapshot_id):
    """{(place, seed): the game} of the finished games that ``name`` played from this snapshot."""
    out = {}
    for g in places_of(ctx, name):
        path = context.game_path(ctx.run_dir(name), KIND, g["place"], g["seed"])
        if os.path.exists(path):
            got = progress.read_json(path)
            if got["snapshot_id"] == snapshot_id:
                out[g["place"], g["seed"]] = got
    return out


def make_pool(ctx, workers):
    from gthrl.evalpool import EvalPool

    return EvalPool(
        workers=workers, initializer=tasks.init_worker, initargs=(1,), tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S,
        log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory,
    )


def drain(pool, watchdog, beat, put):
    """Waits for every task. ``put(key, value)`` takes each result; what failed is [(key, why)]."""
    failed = []
    while pool.pending():
        watchdog.look()
        beat()
        for key, how, value in pool.pump(wait_s=POLL_S):
            if how == "raised" and value.kind == "LoadCheckFailed":
                raise Stop(settings.LOAD_CHECK_EXIT, "a snapshot doesn't give its reference outputs on this machine: %s" % value)
            if how == "done":
                put(key, value)
            else:
                failed.append((key, value))
    return failed


def play(ctx, players, *, watchdog, beat, log, workers=settings.SKILL_WORKERS):
    """{name: `played`} of ``players``, after every game that was missing."""
    pool, count, todo = make_pool(ctx, workers), 0, 0
    try:
        by = {p.name: p for p in players}
        have = {p.name: played(ctx, p.name, p.snapshot_id) for p in players}
        for n, rows in enumerate(zip(*(places_of(ctx, p.name) for p in players))):  # all agents advance together
            for p, g in zip(players, rows):
                if (g["place"], g["seed"]) in have[p.name]:
                    continue
                rd, hook = ctx.run_dir(p.name), "worker-dies-%s-%s" % (p.name, g["place"])
                die = "always" if "always-" + hook in ctx.hooks else ctx.path("hooks", hook) if hook in ctx.hooks else None
                if die:
                    os.makedirs(ctx.path("hooks"), exist_ok=True)
                recorded = int(g["place"].split("-")[1]) < ctx.scale.recorded_each  # the aim is measured from these (analysis/aim.py)
                pool.submit((p.name, g["place"], g["seed"]), tasks.game, {
                    "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "snapshot": p.snapshot, "snapshot_id": p.snapshot_id, "probe": p.probe, "seed": g["seed"], "start": g["file"], "starts": ctx.d["starts"],
                    "record_dir": os.path.join(rd, "recordings", KIND) if recorded else None, "arm": p.arm, "player": "boss-practice %s step %d" % (p.name, p.step), "die": die,
                }, priority=n)
                todo += 1
        log("fixed games: %d to play, %d there" % (todo, sum(map(len, have.values()))))

        def put(key, value):
            nonlocal count
            name, place, seed = key
            if value["snapshot_id"] != by[name].snapshot_id:
                raise Stop(settings.LOAD_CHECK_EXIT, "%s was played by another snapshot" % name)
            progress.write_json(context.game_path(ctx.run_dir(name), KIND, place, seed), value)
            count += 1
            if count % 250 == 0:
                log("fixed games: %d of %d played" % (count, todo))  # how many, not how they ended

        failed = drain(pool, watchdog, beat, put)
    finally:
        pool.close()
    if failed:
        raise Stop(settings.EVAL_EXIT, "%d fixed games failed (%s); --resume tries them again" % (len(failed), failed[0]))
    return {p.name: played(ctx, p.name, p.snapshot_id) for p in players}


def tally(games):
    """(kills, games)."""
    return sum(g["how"] == measures.KILLED for g in games.values()), len(games)


# Before the training.


def make_untrained(ctx):
    """{name: its file}: the networks as `settings.UNTRAINED`'s seeds make them, with the recorded weights."""
    import torch
    from gthrun import resume

    from . import model

    out = {}
    for name, seed in settings.UNTRAINED.items():
        path = out[name] = ctx.path(name + ".pt")
        if not os.path.exists(path):
            torch.manual_seed(seed)
            os.makedirs(ctx.state, exist_ok=True)
            resume.save_ckpt(path, {"policy": model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game).state_dict()})
        got = model.digest(resume.load_ckpt(path)["policy"])
        if got != ctx.d["untrained_digest"][name]:
            raise Stop(settings.STARTS_EXIT, "%s has the weights %s, not the recorded %s" % (name, got, ctx.d["untrained_digest"][name]))
    return out


def references(ctx):
    """The agents that don't train, as they were played: [`Player`]."""
    out = []
    for a in (*settings.AGENTS, *settings.UNTRAINED, settings.KNOWN_LOST):
        name = settings.reference(a)
        side = context.sidecar(ctx.run_dir(name))
        out.append(Player(name, os.path.join(ctx.run_dir(name), "snapshots", side["file"]), side["snapshot_id"], ctx.path("probe.npy"), side["step"], settings.CONTROL))
    return out


def prepare(ctx, *, watchdog, beat, log):
    """The agents are the recorded ones and give the same outputs in a worker; the places are drawn."""
    manifest = progress.sha256(os.path.join(ctx.d["starts"], starts.MANIFEST))
    if manifest != ctx.d["starts_sha256"]:
        raise Stop(settings.STARTS_EXIT, "the start points' manifest has SHA-256 %s, not %s" % (manifest, ctx.d["starts_sha256"]))
    ctx.make_probe()
    points = starts.Set(ctx.d["starts"])
    progress.write_json(ctx.path("fixed-places.json"), {str(g): places(points, ctx.scale, g) for g in range(len(settings.UNTRAINED) + 1)})
    files = {a: (os.path.join(ctx.d["agents"], a, "checkpoint.pt"), ctx.d["agent_sha256"][a]) for a in settings.AGENTS}
    files[settings.KNOWN_LOST] = ctx.d["lost"][settings.KNOWN_LOST], ctx.d["lost_sha256"][settings.KNOWN_LOST]
    files.update({a: (p, progress.sha256(p)) for a, p in make_untrained(ctx).items()})
    pool = make_pool(ctx, 1)
    try:
        for a, (path, sha) in files.items():
            side = context.sidecar(ctx.run_dir(settings.reference(a)))
            if side is None or side["snapshot_id"] != sha:
                pool.submit(a, tasks.reference, {"ctx": ctx.d, "name": settings.reference(a), "agent": a, "path": path, "sha256": sha}, priority=0)
        failed = drain(pool, watchdog, beat, lambda key, value: log("agent: %s" % value))
    finally:
        pool.close()
    if failed:
        raise Stop(settings.STARTS_EXIT, "an agent can't play: %s: %s" % failed[0])


def before(ctx, *, watchdog, beat, log, **how):
    """The test before the training: {"kills": {agent: [kills, games]}, "blind": why the measure can't tell skill from none, or None}, also in ``measure.json``."""
    prepare(ctx, watchdog=watchdog, beat=beat, log=log)
    got = play(ctx, references(ctx), watchdog=watchdog, beat=beat, log=log, **how)
    kills = {a: list(tally(got[settings.reference(a)])) for a in (*settings.AGENTS, *settings.UNTRAINED, settings.KNOWN_LOST)}
    return {"kills": kills, "blind": rules.blind(kills), "levels": list(ctx.scale.fixed_levels), "each": ctx.scale.fixed_each}


# After it.


def trained(ctx, of):
    """The trained agents as `Player`s. ``of``: the context over the state folder that TheaterPC left."""
    out = []
    for arm, pair in of.runs:
        name = settings.run_name(arm, pair)
        side = context.sidecar(of.run_dir(name))
        if side is None or side["step"] != of.scale.stop_steps:
            raise Stop(settings.STARTS_EXIT, "%s has no snapshot at the end of its training" % name)
        out.append(Player(name, os.path.join(of.run_dir(name), "snapshots", side["file"]), side["snapshot_id"], of.path("probe.npy"), side["step"], arm))
    return out


def after(ctx, of, *, watchdog, beat, log, **how):
    """{name: its fixed games}, of the trained agents and of those that don't train, whose games `before` has played."""
    agents = references(ctx)
    old = {p.name: played(ctx, p.name, p.snapshot_id) for p in agents}
    short = [n for n, g in old.items() if len(g) != len(places_of(ctx, n))]
    if short:
        raise Stop(settings.EVAL_EXIT, "games from before the training are missing: %s" % ", ".join(short))
    return {**old, **play(ctx, trained(ctx, of), watchdog=watchdog, beat=beat, log=log, **how)}

"""The games of the verdict, from fixed places in the fight, on the Mac (plan.md, "Success criteria"): the reach games (`REACH`) of the
stored agents before the training (`before`), and those and the late kills' (`FIXED`) of the trained ones after it (`after`). Every
finished game is on disk, so the same call goes on where it stopped. From 2026-12-22-boss-practice's skill.py.

Under ``state``: ``probe.npy``, ``places.json`` ({kind: its places}), ``evaluator/`` and ``runs/<name>/`` with ``games/<kind>/`` and, for the
starting agents, ``snapshots/``."""

from __future__ import annotations

import dataclasses
import os

import numpy as np

from . import context, measures, progress, settings, starts, tasks

REACH, FIXED = "reach", "fixed"
SEED = {FIXED: 2_000_000, REACH: 3_000_000}
"""Of the places and the games: boss-practice's own, and those of its later baseline, whose first 50 games of each part these are."""
OLD_EACH = 50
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


def places(points, scale, kind):
    """[{"place", "seed", "file", "game"}], the same for every agent. Game i of a level or part starts in win i mod their number. A level's place is
    "L<level>-<i>"; a part's "P<k>-<i>", from 10(k+1) up to 10(k+2) seconds before the clear and in the fight."""
    out, game = [], points.manifest["game"]
    if kind == FIXED:
        for level in scale.fixed_levels:
            for i in range(scale.fixed_each):
                choices = points.choices(points.wins[i % len(points.wins)], level)
                p = choices[int(np.random.default_rng([SEED[kind], 0, level, i]).integers(len(choices)))]
                out.append({"place": "L%d-%03d" % (level, i), "seed": SEED[kind] + 1000 * level + i, "file": p["file"], "game": game})
        return out
    for far in settings.REACH_PARTS:
        k = far // 10 - 1
        for i in range(scale.reach_each):
            win = points.wins[i % len(points.wins)]
            own = [p for p in points.by[win] if far <= p["before_clear"] < far + 10 and p["before_boss"] < 0]
            if not own:  # the made-up game's fights are short
                own = points.by[win]
            p = own[int(np.random.default_rng([SEED[kind], k, i]).integers(len(own)))]
            out.append({"place": "P%d-%03d" % (k, i), "seed": SEED[kind] + 1000 * (k + 1) + i, "file": p["file"], "game": game})
    return out


def places_of(ctx, kind):
    return progress.read_json(ctx.path("places.json"))[kind]


def played(ctx, player, kind):
    """{(place, seed): the game} of the finished games of a kind that ``player`` played from its snapshot."""
    out = {}
    for g in places_of(ctx, kind):
        path = context.game_path(ctx.run_dir(player.name), kind, g["place"], g["seed"])
        if os.path.exists(path):
            got = progress.read_json(path)
            if got["snapshot_id"] == player.snapshot_id:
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


def play(ctx, players, kinds, *, watchdog, beat, log, workers=settings.GAME_WORKERS):
    """{kind: {name: `played`}} of ``players``, after every game that was missing."""
    pool, count, todo, there, n = make_pool(ctx, workers), 0, 0, 0, 0
    by = {p.name: p for p in players}
    try:
        for kind in kinds:
            have = {p.name: played(ctx, p, kind) for p in players}
            there += sum(map(len, have.values()))
            for g in places_of(ctx, kind):
                n += 1
                for p in players:  # all agents advance together
                    if (g["place"], g["seed"]) in have[p.name]:
                        continue
                    hook = "worker-dies-%s-%s" % (p.name, g["place"])
                    die = "always" if "always-" + hook in ctx.hooks else ctx.path("hooks", hook) if hook in ctx.hooks else None
                    if die:
                        os.makedirs(ctx.path("hooks"), exist_ok=True)
                    pool.submit((p.name, kind, g["place"], g["seed"]), tasks.game, {
                        "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "bomb": ctx.bomb, "snapshot": p.snapshot, "snapshot_id": p.snapshot_id, "probe": p.probe, "seed": g["seed"], "start": g["file"], "starts": ctx.d["starts"],
                        "record_dir": None, "player": p.name, "form": ctx.d["form"] if kind == REACH else False, "die": die,
                    }, priority=n)
                    todo += 1
        log("games: %d to play, %d there" % (todo, there))

        def put(key, value):
            nonlocal count
            name, kind, place, seed = key
            if value["snapshot_id"] != by[name].snapshot_id:
                raise Stop(settings.LOAD_CHECK_EXIT, "%s was played by another snapshot" % name)
            progress.write_json(context.game_path(ctx.run_dir(name), kind, place, seed), value)
            count += 1
            if count % 250 == 0:
                log("games: %d of %d played" % (count, todo))  # how many, not how they ended

        failed = drain(pool, watchdog, beat, put)
    finally:
        pool.close()
    if failed:
        raise Stop(settings.EVAL_EXIT, "%d games failed (%s); --resume tries them again" % (len(failed), failed[0]))
    return {kind: {p.name: played(ctx, p, kind) for p in players} for kind in kinds}


def reached(games):
    """(games that reached the last form, games)."""
    return sum(bool(g["last_form"]) for g in games.values()), len(games)


def killed(games):
    return sum(g["how"] == measures.KILLED for g in games.values()), len(games)


# Before the training.


def references(ctx):
    """The agents that don't train here: the starting ones as snapshots of this state folder, and the stored runs' own. [`Player`]."""
    out = []
    for a in settings.AGENTS:
        name = settings.reference("start", a)
        side = context.sidecar(ctx.run_dir(name))
        out.append(Player(name, os.path.join(ctx.run_dir(name), "snapshots", side["file"]), side["snapshot_id"], ctx.path("probe.npy"), side["step"]))
    for a, (run, _) in settings.STORED.items():
        rd = os.path.join(ctx.d["stored"], "runs", run)
        side = context.sidecar(rd)
        out.append(Player(settings.reference(settings.NEITHER, a), os.path.join(rd, "snapshots", side["file"]), side["snapshot_id"], os.path.join(ctx.d["stored"], "probe.npy"), side["step"]))
    return out


def prepare(ctx):
    """The agents and the start points are the recorded ones; the places are drawn."""
    from . import jobs, model
    from gthrun import resume

    def same(path, want, what):
        got = progress.sha256(path) if os.path.exists(path) else "no file"
        if got != want:
            raise Stop(settings.STARTS_EXIT, "%s, %s: SHA-256 %s, not the recorded %s" % (what, path, got, want))

    same(os.path.join(ctx.d["starts"], starts.MANIFEST), ctx.d["starts_sha256"], "the start points' manifest")
    if ctx.d["form"] is not None:
        same(ctx.d["form"], settings.FORM_SHA256, "the last form's picture")
    for a, (run, _) in settings.STORED.items():
        rd = os.path.join(ctx.d["stored"], "runs", run)
        side = context.sidecar(rd)
        same(os.path.join(rd, "snapshots", side["file"]) if side else rd, ctx.d["stored_sha256"][a], "the stored run of " + a)
    ctx.make_probe()
    for a in settings.AGENTS:
        path, rd = os.path.join(ctx.d["agents"], a, "checkpoint.pt"), ctx.run_dir(settings.reference("start", a))
        same(path, ctx.d["agent_sha256"][a], a)
        side = context.sidecar(rd)
        if side is None or side["snapshot_id"] != ctx.d["agent_sha256"][a]:
            policy = model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game)
            policy.load_state_dict(resume.load_ckpt(path)["policy"])
            gap = jobs.save_snapshot(os.path.join(rd, "snapshots", settings.END + ".pt"), policy, ctx, snapshot_id=ctx.d["agent_sha256"][a], step=0, nominal=settings.END, device="cpu")
            progress.write_json(os.path.join(rd, "snapshots", settings.END + ".json"), {"file": settings.END + ".pt", "snapshot_id": ctx.d["agent_sha256"][a], "step": 0, "nominal": settings.END, "train_device_gap": gap, "agent": a})
    points = starts.Set(ctx.d["starts"])
    progress.write_json(ctx.path("places.json"), {k: places(points, ctx.scale, k) for k in (REACH, FIXED)})


def before(ctx, *, watchdog, beat, log, **how):
    """{name: its reach games} of the four agents that don't train. Raises `Stop` if the starting agents' old games didn't come out as when they were first played."""
    prepare(ctx)
    got = play(ctx, references(ctx), (REACH,), watchdog=watchdog, beat=beat, log=log, **how)[REACH]
    if ctx.d["old_reach"] is not None:
        for a, want in ctx.d["old_reach"].items():
            games = {k: g for k, g in got[settings.reference("start", a)].items() if int(k[0].split("-")[1]) < OLD_EACH}
            if reached(games)[0] != want:
                raise Stop(settings.BLIND_EXIT, "%s reached the last form in %d of %d old games, not in %d as when they were first played" % (a, *reached(games), want))
    return got


# After it.


def trained(ctx, of):
    """The trained agents as `Player`s. ``of``: the context over the state folder that TheaterPC left."""
    out = []
    for arm, pair in of.runs:
        name = settings.run_name(arm, pair)
        side, done = context.sidecar(of.run_dir(name)), os.path.join(of.run_dir(name), "done.json")
        if side is None or not os.path.exists(done) or side["step"] != of.scale.stop_steps and not progress.read_json(done)["stopped_early"]:
            raise Stop(settings.STARTS_EXIT, "%s has no snapshot at the end of its training" % name)
        out.append(Player(name, os.path.join(of.run_dir(name), "snapshots", side["file"]), side["snapshot_id"], of.path("probe.npy"), side["step"]))
    return out


def after(ctx, of, *, watchdog, beat, log, **how):
    """{kind: {name: its games}}: the reach games of all ten agents, `before`'s from the disk, and the fixed games of the six trained ones."""
    old = {p.name: played(ctx, p, REACH) for p in references(ctx)}
    short = [n for n, g in old.items() if len(g) != len(places_of(ctx, REACH))]
    if short:
        raise Stop(settings.EVAL_EXIT, "games from before the training are missing: %s" % ", ".join(short))
    got = play(ctx, trained(ctx, of), (REACH, FIXED), watchdog=watchdog, beat=beat, log=log, **how)
    return {REACH: {**old, **got[REACH]}, FIXED: got[FIXED]}

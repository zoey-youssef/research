"""The games of the verdict, from fixed places in the fight, on the Mac (plan.md, "Success criteria"): the reach games (`REACH`) of the
stored runs at 2M steps before the training (`before`), those of every later snapshot as it comes (`along`), and the late kills' (`FIXED`) of the
last ones (`after`). Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``places.json`` ({kind: its places}), ``evaluator/`` and ``runs/<run>-<mark>/`` with ``games/<kind>/``."""

from __future__ import annotations

import dataclasses
import os

import numpy as np

from . import context, measures, progress, settings, starts, tasks

REACH, FIXED = "reach", "fixed"
SEED = {FIXED: 2_000_000, REACH: 3_000_000}
"""Of the places and the games: boss-coupling's."""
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


def names(ctx):
    return [settings.run_name(*r) for r in ctx.runs]


def references(ctx):
    """The stored runs' snapshots at 2M steps. [`Player`]."""
    out = []
    for run in names(ctx):
        rd = os.path.join(ctx.d["stored"], "runs", run)
        side = context.sidecar(rd)
        if side is None:
            raise Stop(settings.STARTS_EXIT, "the stored run %s has no snapshot in %s" % (run, rd))
        out.append(Player(settings.player_name(run, settings.BEGAN), os.path.join(rd, "snapshots", side["file"]), side["snapshot_id"], os.path.join(ctx.d["stored"], "probe.npy"), side["step"]))
    return out


def prepare(ctx):
    """The stored runs and the start points are the recorded ones; the places are drawn."""
    def same(path, want, what):
        got = progress.sha256(path) if os.path.exists(path) else "no file"
        if got != want:
            raise Stop(settings.STARTS_EXIT, "%s, %s: SHA-256 %s, not the recorded %s" % (what, path, got, want))

    same(os.path.join(ctx.d["starts"], starts.MANIFEST), ctx.d["starts_sha256"], "the start points' manifest")
    if ctx.d["form"] is not None:
        same(ctx.d["form"], settings.FORM_SHA256, "the last form's picture")
    for run, p in zip(names(ctx), references(ctx)):
        same(p.snapshot, ctx.d["stored_sha256"][run]["snapshot"], "the stored run " + run)
    points = starts.Set(ctx.d["starts"])
    progress.write_json(ctx.path("places.json"), {k: places(points, ctx.scale, k) for k in (REACH, FIXED)})


def before(ctx, *, watchdog, beat, log, **how):
    """{name: its reach games} of the stored runs at 2M steps. Raises `Stop` if they didn't come out as in boss-coupling."""
    prepare(ctx)
    got = play(ctx, references(ctx), (REACH,), watchdog=watchdog, beat=beat, log=log, **how)[REACH]
    for run, want in (ctx.d["known_reach"] or {}).items():
        have = reached(got[settings.player_name(run, settings.BEGAN)])
        if have[0] != want:
            raise Stop(settings.BLIND_EXIT, "%s at 2M reached the last form in %d of %d games, not in %d as in boss-coupling" % (run, *have, want))
    return got


# While it trains, and after it.


def snapshots(of, run):
    """{mark: its sidecar} of what the run has left so far, in the order of their steps. ``of``: the context over the state folder from TheaterPC, or over a part of it."""
    found = {mark: context.sidecar(of.run_dir(run), mark) for mark in (*(m for m, _ in of.scale.marks), settings.END)}
    return {settings.LAST if m == settings.END and side["step"] == of.scale.stop_steps else m: side for m, side in found.items() if side is not None}


def players(of, run):
    return [Player(settings.player_name(run, mark), os.path.join(of.run_dir(run), "snapshots", side["file"]), side["snapshot_id"], of.path("probe.npy"), side["step"]) for mark, side in snapshots(of, run).items()]


def along(ctx, of, *, watchdog, beat, log, **how):
    """The reach games of every snapshot that is there: ({name: its games}, the answer to the check at 4M, or None while its snapshot isn't there)."""
    got, answer = {}, None
    checked = [r for r in ctx.runs if r[1] != 1]
    first = {settings.player_name(settings.run_name(*r), settings.LOOK_AT) for r in checked}
    # The check's games first: the run on TheaterPC waits for nothing, but each minute it trains past a stop is lost.
    for p in sorted((p for run in names(ctx) for p in players(of, run)), key=lambda p: (p.name not in first, p.step)):
        got[p.name] = play(ctx, [p], (REACH,), watchdog=watchdog, beat=beat, log=log, **how)[REACH][p.name]
        k, n = reached(got[p.name])
        log("%s, step %d: %d of %d reached the last form" % (p.name, p.step, k, n))
        if p.name in first:
            answer = {"snapshot_id": p.snapshot_id, "reached": k, "games": n}
            progress.write_json(ctx.path("look.json"), answer)
    return got, answer


def after(ctx, of, *, watchdog, beat, log, **how):
    """{kind: {name: its games}}: the reach games of every snapshot, `before`'s from the disk, and the fixed games of the last ones."""
    old = {p.name: played(ctx, p, REACH) for p in references(ctx)}
    short = [n for n, g in old.items() if len(g) != len(places_of(ctx, REACH))]
    if short:
        raise Stop(settings.EVAL_EXIT, "games from before the training are missing: %s" % ", ".join(short))
    last = []
    for run in names(ctx):
        path, there = os.path.join(of.run_dir(run), "done.json"), players(of, run)
        done = progress.read_json(path) if os.path.exists(path) else None
        end = context.sidecar(of.run_dir(run))
        want = [m for m, at in of.scale.marks if done and (not done["stopped_early"] or at <= done["step"])]
        if done is None or end is None or end["step"] != (done["step"] if done["stopped_early"] else of.scale.stop_steps) or any(context.sidecar(of.run_dir(run), m) is None for m in want):
            raise Stop(settings.STARTS_EXIT, "%s has no snapshot at the end of its training, or at a mark before it" % run)
        last.append(there[-1])
    reach, _ = along(ctx, of, watchdog=watchdog, beat=beat, log=log, **how)
    return {REACH: {**old, **reach}, FIXED: play(ctx, last, (FIXED,), watchdog=watchdog, beat=beat, log=log, **how)[FIXED]}

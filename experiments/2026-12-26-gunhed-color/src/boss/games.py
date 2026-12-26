"""The test games on the Mac (plan.md, "What is measured"): `EACH` full games of every snapshot that is due, on the same seeds for all runs; then `BLIND` games each of its two versions that don't look
(`boss.blind`); what they show, and what the plan's marks say of it. Torch-free; `boss.play` is the workers'. Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``games/<run>-<mark>[-shuffled|-displaced]/<seed>.json`` and, for normal games, ``.npz`` (its trace), ``measured/<run>-<mark>.json`` (`summary` and `strength.summary`), ``shuffled/`` and
``displaced/`` likewise, ``ships/<run>-<mark>.json`` (a row per ship), ``read/<arm>-<mark>.json`` (`reading.late`), ``stop/<arm>.json`` (`reading.early`), ``drops/<arm>.json`` for the PC, ``told.jsonl``
(for the chat), and ``videos/<run>-<mark>.mp4`` (`boss.film`), which never leaves this machine but for Zoey's chat."""

from __future__ import annotations

import dataclasses
import os
import time

from scoring import stages

from . import blind, film, progress, reading, settings, strength, tasks
from .alone import Alone

EACH, BLIND, SEED = 100, 300, 1000
"""The normal games have the seeds 1000 to 1099, as the full games of every run before; those that don't look 1000 to 1299."""
WORKERS, TRIES, TIMEOUT_S, POLL_S = 2, 3, 3600.0, 1.0
LOCK, TOLD, MEASURED = "working.json", "told.jsonl", "measured"
KINDS = {MEASURED: None, blind.SHUFFLED: blind.SHUFFLED, blind.DISPLACED: blind.DISPLACED}
"""{the kind of games: how they are played without looking}."""
MEMORY_GB, LEAST_GB = 4.0, 4.0
"""The most private memory that this and its workers may take, and the least free disk: people use this machine."""


class Stop(Exception):
    pass


class Later(Exception):
    """Games of the plan have become due while others were played."""


def look(folder, free=stages.free_gb, memory=stages.memory_gb):
    """Raises `Stop` at a limit of this machine; what is played stays."""
    if free(folder) < LEAST_GB:
        raise Stop("%.1f GB of disk free: the games stop at %.1f" % (free(folder), LEAST_GB))
    if memory() > MEMORY_GB:
        raise Stop("%.1f GB of memory in use: the games stop at %.1f" % (memory(), MEMORY_GB))


def waiting(ctx, of, kinds=tuple(KINDS)):
    """[(kind, run, mark, its sidecar, the snapshot's path)] of the snapshots in the copied state folder ``of`` (its context) whose games are due and not all played: the normal games of every snapshot
    first, the earliest marks first."""
    out = []
    for run in of.runs:
        folder = os.path.join(of.run_dir(run), "snapshots")
        for f in os.listdir(folder) if os.path.isdir(folder) else []:
            if not f.endswith(".json"):
                continue
            mark, side = f[:-5], progress.read_json(os.path.join(folder, f))
            path = os.path.join(folder, side["file"])
            if mark not in of.scale.tested(run, side["frames"]) or not os.path.exists(path):
                continue
            for kind in kinds:
                done = ctx.path(kind, "%s-%s.json" % (run, mark))
                if not (os.path.exists(done) and progress.read_json(done)["snapshot_id"] == side["snapshot_id"]):
                    out.append(((kind != MEASURED, side["frames"] // of.scale.early[0], run, list(KINDS).index(kind)), (kind, run, mark, side, path)))
    return [x for _, x in sorted(out, key=lambda x: x[0])]


def rate(ships, frames, fps):
    """Ships lost a minute of play, or None."""
    return ships / (frames / fps / 60) if frames else None


def summary(games, fps):
    """What some games show together. ``ships_per_min``: over all their time in play, by stage and by part; ``distance``: the mean new ground of a game; ``reached_mini``, ``past_mini``: the games that got
    to a mini-boss, and past one; ``share_mini``: of all play, the time spent at one; ``truncated``: the games cut off at the limit."""
    add = lambda k: sum(g["terms"].get(k, 0) for g in games)  # noqa: E731
    stages, parts = [k[len("frames_") :] for k in games[0]["terms"] if k.startswith("frames_stage")], ("before", "at", "after")
    n, frames, ships = len(games), sum(add("frames_" + p) for p in parts), sum(add("ships_" + p) for p in parts)
    mean = lambda k: sum(g[k] for g in games) / n  # noqa: E731
    one = lambda w: rate(add("ships_" + w), add("frames_" + w), fps)  # noqa: E731
    terms, far = {k: add(k) for k in {k for g in games for k in g["terms"]}}, sorted(g["distance"] for g in games)
    return {
        "games": n, "distance": mean("distance"), "distance_sd": (sum((x - mean("distance")) ** 2 for x in far) / max(1, n - 1)) ** 0.5, "distance_median": (far[(n - 1) // 2] + far[n // 2]) / 2, "distance_again": add("scroll_again") / n,
        "score": mean("score"), "return": mean("return"), "minutes_in_play": frames / fps / 60, "ships": ships, "ships_per_min": rate(ships, frames, fps), "stage1_ships_per_min": one("stage1"),
        "by": {w: {"ships": add("ships_" + w), "frames": add("frames_" + w), "ships_per_min": one(w)} for w in (*parts, *stages)}, "presses_per_s": {p: add("presses_" + p) / (add("frames_" + p) / fps) if add("frames_" + p) else None for p in parts},
        "reached_mini": sum(g["terms"]["minis_reached"] > 0 for g in games), "past_mini": sum(g["terms"]["minis_passed"] > 0 for g in games), "share_mini": add("frames_mini") / frames if frames else None, "in_place": add("in_place"),
        "past_stage1": sum(g["stage"] > 0 for g in games), "clears": add("clears"), "bombs_per_game": add("bombs_used") / n, "p_per_game": add("got_p") / n, "b_per_game": add("got_b") / n, "truncated": sum(bool(g["truncated"]) for g in games),
        "lives": strength.lives(terms), "weapons": strength.weapons(terms),
    }


def make_pool(ctx):
    from gthrl.evalpool import EvalPool

    return EvalPool(workers=WORKERS, initializer=tasks.init_worker, initargs=(1,), tries=TRIES, timeout_s=TIMEOUT_S, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)


def film_one(ctx, job):
    """In a process of its own, as every emulator."""
    pool, value = make_pool(ctx), None
    try:
        pool.submit(0, tasks.film, job, priority=0)
        while pool.pending():
            for _, how, value in pool.pump(wait_s=POLL_S):
                if how != "done":
                    raise RuntimeError(value)
    finally:
        pool.close()


def name_of(run, mark, kind=MEASURED):
    return "%s-%s" % (run, mark) + ("" if kind == MEASURED else "-" + kind)


def test_spec(ctx):
    """The games' environment, whose games end sooner than the training's."""
    return dataclasses.replace(ctx.spec, protocol=tuple(sorted({**ctx.spec.settings, "max_episode_frames": min(ctx.spec.settings["max_episode_frames"], settings.TEST_FRAMES)}.items())))


def film_all(ctx, *, log, how=film_one):
    """The video of the median normal game of every snapshot from the scale's `stop` on that has none yet. One that can't be made is only logged, and tried again at the next call: the games go on."""
    for s in summaries(ctx):
        name = name_of(s["run"], s["mark"])
        out, noted = ctx.path("videos", name + ".mp4"), ctx.path("videos", name + ".json")
        if s["frames"] < ctx.scale.stop or os.path.exists(out) and os.path.exists(noted) and progress.read_json(noted)["snapshot_id"] == s["snapshot_id"]:
            continue
        g = film.median([progress.read_json(ctx.path("games", name, "%d.json" % seed)) for seed in range(SEED, SEED + s["games"])])
        job = {"spec": test_spec(ctx), "arm": s["arm"], "seed": g["seed"], "trace": ctx.path("games", name, "%d.npz" % g["seed"]), "ended": {k: g[k] for k in ("score", "frames", "distance")}, "out": out}
        try:
            how(ctx, job)
        except Exception as e:  # noqa: BLE001  a video is an extra
            log("%s: no video: %s: %s" % (name, type(e).__name__, str(e)[:300]))
            continue
        progress.write_json(noted, {"snapshot_id": s["snapshot_id"], "seed": g["seed"], **job["ended"]})
        log("%s: the video of its median game (seed %d) is there" % (name, g["seed"]))


def play(ctx, of, kind, run, mark, side, path, *, each, guard, log):
    """All the games of one kind of one snapshot: [a game]."""
    name = name_of(run, mark, kind)
    at = lambda seed, end="json": ctx.path("games", name, "%d.%s" % (seed, end))  # noqa: E731
    have = lambda seed: os.path.exists(at(seed)) and progress.read_json(at(seed))["snapshot_id"] == side["snapshot_id"]  # noqa: E731
    seeds, failed, first = range(SEED, SEED + each[kind]), [], [SEED, SEED + each[MEASURED]]
    todo, pool = [s for s in seeds if not have(s)], make_pool(ctx)
    spec = test_spec(ctx)
    log("%s: %d games to play, %d there" % (name, len(todo), len(seeds) - len(todo)))
    try:
        for n, seed in enumerate(todo):
            hook = "worker-dies-%s-%d" % (name, seed)
            die = "always" if "always-" + hook in ctx.hooks else ctx.path("hooks", hook) if hook in ctx.hooks else None
            if die:
                os.makedirs(ctx.path("hooks"), exist_ok=True)
            job = {"spec": spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": path, "snapshot_id": side["snapshot_id"], "probe": of.path("probe.npy"), "seed": seed, "arm": side["arm"], "blind": KINDS[kind], "own": (ctx.path("games", name_of(run, mark)), range(*first)), "trace": at(seed, "npz"), "die": die}
            pool.submit(seed, tasks.game, job, priority=n)
        while pool.pending():
            guard(ctx.state)
            if kind != MEASURED and waiting(ctx, of, (MEASURED,)):
                raise Later
            for seed, how, value in pool.pump(wait_s=POLL_S):
                if how == "done":
                    progress.write_json(at(seed), value)
                elif how == "raised" and value.kind == "LoadCheckFailed":
                    raise Stop("%s doesn't give its reference outputs on this machine: %s" % (name, value))
                else:
                    failed.append((seed, value))
    finally:
        pool.close()
    if failed:
        raise Stop("%s: %d games failed (%s); the next start tries them again" % (name, len(failed), failed[0]))
    return [progress.read_json(at(s)) for s in seeds]


def catch_up(ctx, of, *, log, each=None, guard=look, about=None):
    """The games of every snapshot that is here and due: the names of those done now. One at a time works here; `alone.Busy` for a second. ``about``: kept beside each summary.
    ``each``: {kind: how many games}."""
    done, each = [], each or {k: EACH if k == MEASURED else BLIND for k in KINDS}
    with Alone(ctx.path(LOCK)):
        settle(ctx, log)
        films = ctx.spec.about.backend == "harness"  # the made-up game can't be recorded
        if films:
            film_all(ctx, log=log)
        while waiting(ctx, of):
            kind, run, mark, side, path = waiting(ctx, of)[0]
            t0, name = time.time(), name_of(run, mark, kind)
            try:
                games = play(ctx, of, kind, run, mark, side, path, each=each, guard=guard, log=log)
            except Later:
                log("%s: these games wait, normal ones are due" % name)
                continue
            found = {"t": time.time(), "run": run, "arm": side["arm"], "seed": side["seed"], "mark": mark, "frames": side["frames"], "snapshot_id": side["snapshot_id"], "kind": kind, "minutes": round((time.time() - t0) / 60, 1), **summary(games, ctx.spec.about.fps), "about": about}
            if kind == MEASURED:
                traces = strength.load(ctx.path("games", name), ctx.spec.about)
                found["strength"] = strength.summary(traces)
                progress.write_json(ctx.path("ships", name + ".json"), {seed: strength.ships(g) for seed, g in traces.items()})
            progress.write_json(ctx.path(kind, "%s-%s.json" % (run, mark)), found)
            settle(ctx, log)
            if films and kind == MEASURED:
                film_all(ctx, log=log)
            done.append(name)
            log("%s is played, %.0f min" % (name, (time.time() - t0) / 60))
    return done


def summaries(ctx, kind=MEASURED):
    """[a summary] of the kind, the first one made first."""
    folder = ctx.path(kind)
    return sorted((progress.read_json(os.path.join(folder, f)) for f in os.listdir(folder) if f.endswith(".json")), key=lambda s: s["t"]) if os.path.isdir(folder) else []


def settle(ctx, log):
    """All that follows from the summaries that are here, and isn't there yet: the word for the PC, the readings and the notes for the chat. Also for a summary that a stop came right after."""
    found = {k: {(s["run"], s["mark"]): s for s in summaries(ctx, k)} for k in KINDS}
    for arm in dict.fromkeys(a for a, _ in ctx.scale.runs):
        runs, every = [settings.run_name(a, s) for a, s in ctx.scale.runs if a == arm], settings.ARMS[arm].every
        for at in ctx.scale.tests:  # the plan has no marks after them
            mark = settings.mark_name(at)
            pair = [found[MEASURED].get((r, mark)) for r in runs]
            if len(pair) != 2 or None in pair:
                continue
            path, of = ctx.path("stop", arm + ".json"), [s["snapshot_id"] for s in pair]
            if at == ctx.scale.stop and fresh(path, of):
                got = {"arm": arm, "mark": mark, "of": of, "t": time.time(), **reading.early(pair, every)}
                if got["stop"]:
                    progress.write_json(ctx.path("drops", arm + ".json"), {k: got[k] for k in ("arm", "mark", "stop", "why", "t")})
                progress.write_json(path, got)
                log("%s at %s: %s, %s" % (arm, mark, "it stops" if got["stop"] else "it goes on", got["why"]))
            path, blinds = ctx.path("read", "%s-%s.json" % (arm, mark)), [[found[k].get((s["run"], mark)) for k in KINDS if k != MEASURED] for s in pair]
            if all(b and b["snapshot_id"] == s["snapshot_id"] for s, both in zip(pair, blinds) for b in both) and fresh(path, of):
                got = {"arm": arm, "mark": mark, "of": of, "t": time.time(), "decides": at == ctx.scale.tests[-1], "distance": [s["distance"] for s in pair], "blind": [[b["distance"] for b in both] for both in blinds], **reading.late(pair, blinds, every)}
                progress.write_json(path, got)
                log("%s at %s: %s" % (arm, mark, got["reading"]))
    tell(ctx, list(found[MEASURED].values()))


def fresh(path, of):
    """Whether what ``path`` holds isn't there, or was made from other snapshots."""
    return not os.path.exists(path) or progress.read_json(path)["of"] != of


def tell(ctx, found):
    """A note in `TOLD` for every summary and reading that has none yet."""
    path, notes = ctx.path(TOLD), []
    have = {r["key"] for r in progress.read_jsonl(path)}
    notes += [("%s %s" % (name_of(s["run"], s["mark"]), s["snapshot_id"]), told(s)) for s in found]
    for kind, words in (("stop", told_stop), ("read", told_read)):
        folder = ctx.path(kind)
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if f.endswith(".json"):
                got = progress.read_json(os.path.join(folder, f))
                notes.append(("%s %s %s" % (kind, f[:-5], " ".join(got["of"])), words(got)))
    progress.append(path, *({"t": time.time(), "key": key, "text": text} for key, text in notes if key not in have))


def number(v, digits=2):
    return "none" if v is None else "%.*f" % (digits, v)


def whole(v):
    return format(round(v), ",")


def told(s):
    x, st = number, s["strength"]
    return "%s at %s frames, %d test games: mean new ground %s (random play %s, a still ship that shoots %s); at the first mini-boss in %d games, past it in %d, %.0f%% of its play spent there, %d games cut off at 10 minutes; %s ships lost a minute; mean shot level before the mini-boss %s of 6, %d of %d power-ups taken; %.1f bombs a game." % (
        s["run"], s["mark"], s["games"], whole(s["distance"]), whole(reading.RANDOMS[settings.ARMS[s["arm"]].every]), whole(reading.STILL), s["reached_mini"], s["past_mini"], 100 * (s["share_mini"] or 0), s["truncated"], x(s["ships_per_min"]),
        x(st["level_before"]), st["ps"]["before"]["taken"], st["ps"]["before"]["appeared"], s["bombs_per_game"])


def told_stop(r):
    return "The pair at %s frames, by the plan's mark: %s, because %s." % (r["mark"], "it stops here" if r["stop"] else "it goes on", r["why"])


def told_read(r):
    each = "; ".join("agent %d: %s with the pictures, %s and %s without looking%s%s" % (k + 1, whole(d), *map(whole, b), ", worse than a still ship that shoots" if u else "", ", reaches the mini-boss and hides" if h else "") for k, (d, b, u, h) in enumerate(zip(r["distance"], r["blind"], r["under_still"], r["hides"])))
    return "The pair at %s frames: %s. New ground: %s. %s" % (r["mark"], r["reading"], each, "Two agents give a lead, not a finding." if r["decides"] else "Only a look: nothing is decided by it.")


def main(args, state, inputs, log):
    """`--stage games`. Returns the exit code."""
    from . import context, stage

    ctx = context.Context(stage.context_dict(args, state, "full-%d" % args.every))
    of = context.Context(stage.context_dict(args, os.path.abspath(args.trained), "full-%d" % args.every))
    try:
        done = catch_up(ctx, of, log=log, about={"inputs": inputs, "exploratory": True})
    except Stop as e:
        log("stopped: %s" % e)
        return settings.GAMES_EXIT
    log("played now: %s" % (", ".join(done) or "nothing was due"))
    return 0

"""The test games on the Mac (plan.md, "What is logged"): `EACH` full games of every snapshot that is due, on the same seeds for all runs, and what they show. Torch-free; `boss.play` is
the workers'. Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``games/<run>-<mark>/<seed>.json``, ``measured/<run>-<mark>.json`` (`summary`), ``told.jsonl`` (`told`, for the chat) and ``evaluator/``. The same games without bombs, a side
figure at `Scale.check` alone (plan.md, "Added after the start"), are in ``games/<run>-<mark>-no-bomb/`` and ``no-bomb/``, apart from what the marks and the page are read from."""

from __future__ import annotations

import os
import time

from scoring import stages

from . import progress, settings, tasks
from .alone import Alone

EACH, SEED = 100, 1000
"""The seeds 1000 to 1099, as the 200M run's full games."""
WORKERS, TRIES, TIMEOUT_S, POLL_S = 2, 3, 3600.0, 1.0
LOCK, TOLD, MEASURED, NO_BOMB = "working.json", "told.jsonl", "measured", "no-bomb"
MEMORY_GB, LEAST_GB = 4.0, 4.0
"""The most private memory that this and its workers may take, and the least free disk: people use this machine."""
EXPECTED, BROKEN = 1900, 1750
"""Mean distance at the first mark (plan.md, "At 20M frames"): under the first it is looked into, under the second a fault is likely."""
FEWER, NEAR = 0.25, 0.10
"""plan.md, "At 80M frames": the shares by which "2 wins" and "4 is enough" are told."""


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


def waiting(ctx, of, kind=MEASURED):
    """[(run, mark, its sidecar, the snapshot's path)] of the snapshots in the copied state folder ``of`` whose games are due and not all played, the earliest marks first. ``kind``: `MEASURED`, or `NO_BOMB` for the games
    without bombs."""
    out = []
    for run in of.runs:
        folder = os.path.join(of.run_dir(run), "snapshots")
        for f in os.listdir(folder) if os.path.isdir(folder) else []:
            if not f.endswith(".json"):
                continue
            mark, side = f[:-5], progress.read_json(os.path.join(folder, f))
            path, done = os.path.join(folder, side["file"]), ctx.path(kind, "%s-%s.json" % (run, mark))
            if mark in of.scale.tested(run, side["frames"]) and (kind == MEASURED or mark == settings.mark_name(of.scale.check)) and os.path.exists(path) and not (os.path.exists(done) and progress.read_json(done)["snapshot_id"] == side["snapshot_id"]):
                out.append((run, mark, side, path))
    return sorted(out, key=lambda x: (x[2]["frames"], x[0]))


def rate(ships, frames, fps):
    """Ships lost a minute of play, or None."""
    return ships / (frames / fps / 60) if frames else None


def summary(games, fps):
    """What some games show together. ``ships_per_min``: over all their time in play, by stage and by part; ``distance``: the mean per game, as in every run before."""
    add = lambda k: sum(g["terms"].get(k, 0) for g in games)  # noqa: E731
    stages, parts = [k[len("frames_") :] for k in games[0]["terms"] if k.startswith("frames_stage")], ("before", "at", "after")
    n, frames, ships = len(games), sum(add("frames_" + p) for p in parts), sum(add("ships_" + p) for p in parts)
    mean = lambda k: sum(g[k] for g in games) / n  # noqa: E731
    one = lambda w: rate(add("ships_" + w), add("frames_" + w), fps)  # noqa: E731
    return {
        "games": n, "distance": mean("distance"), "score": mean("score"), "return": mean("return"), "minutes_in_play": frames / fps / 60, "ships": ships, "ships_per_min": rate(ships, frames, fps), "stage1_ships_per_min": one("stage1"),
        "by": {w: {"ships": add("ships_" + w), "frames": add("frames_" + w), "ships_per_min": one(w)} for w in (*parts, *stages)}, "presses_per_s": {p: add("presses_" + p) / (add("frames_" + p) / fps) if add("frames_" + p) else None for p in parts},
        "past_stage1": sum(g["stage"] > 0 for g in games), "kills": add("kills"), "clears": add("clears"), "bombs_per_game": add("bombs_used") / n, "p_per_game": add("got_p") / n, "b_per_game": add("got_b") / n, "truncated": sum(g["truncated"] for g in games),
    }


def judge(found):
    """The reading of plan.md's marks for 2 or 4 frames: "2 wins", "4 is enough" or "not settled". ``found``: {run: `summary`} of the four runs at the same mark."""
    rates, distance = ({a: [x[k] for r, x in sorted(found.items()) if r.startswith(a)] for a in settings.ARMS} for k in ("ships_per_min", "distance"))
    four, two = rates["four"], rates["two"]
    if len(four) != 2 or len(two) != 2:
        raise ValueError("two runs of each kind are needed: %s" % sorted(found))
    if max(two) <= (1 - FEWER) * min(four) and not any(d < min(distance["four"]) for d in distance["two"]):
        return "2 wins"
    return "4 is enough" if sum(two) >= (1 - NEAR) * sum(four) else "not settled"


def make_pool(ctx):
    from gthrl.evalpool import EvalPool

    return EvalPool(workers=WORKERS, initializer=tasks.init_worker, initargs=(1,), tries=TRIES, timeout_s=TIMEOUT_S, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)


def play(ctx, of, run, mark, side, path, *, kind, each, guard, log):
    """All the games of one snapshot: [a game]."""
    name = "%s-%s" % (run, mark) + ("-no-bomb" if kind == NO_BOMB else "")
    at = lambda seed: ctx.path("games", name, "%d.json" % seed)  # noqa: E731
    have = lambda seed: os.path.exists(at(seed)) and progress.read_json(at(seed))["snapshot_id"] == side["snapshot_id"]  # noqa: E731
    seeds, failed = range(SEED, SEED + each), []
    todo, pool = [s for s in seeds if not have(s)], make_pool(ctx)
    log("%s: %d games to play, %d there" % (name, len(todo), each - len(todo)))
    try:
        for n, seed in enumerate(todo):
            hook = "worker-dies-%s-%d" % (name, seed)
            die = "always" if "always-" + hook in ctx.hooks else ctx.path("hooks", hook) if hook in ctx.hooks else None
            if die:
                os.makedirs(ctx.path("hooks"), exist_ok=True)
            job = {"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": path, "snapshot_id": side["snapshot_id"], "probe": of.path("probe.npy"), "seed": seed, "no_bomb": kind == NO_BOMB, "die": die}
            pool.submit(seed, tasks.game, job, priority=n)
        while pool.pending():
            guard(ctx.state)
            if kind == NO_BOMB and waiting(ctx, of):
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


def catch_up(ctx, of, *, log, each=EACH, guard=look, about=None):
    """The games of every snapshot that is here and due: the names of those done now. One at a time works here; `alone.Busy` for a second. ``about``: kept beside each summary."""
    done = []
    with Alone(ctx.path(LOCK)):
        tell(ctx, of.scale)
        while True:
            kind = MEASURED if waiting(ctx, of) else NO_BOMB  # the plan's games first
            if not waiting(ctx, of, kind):
                break
            run, mark, side, path = waiting(ctx, of, kind)[0]
            t0, name = time.time(), "%s-%s" % (run, mark)
            try:
                games = play(ctx, of, run, mark, side, path, kind=kind, each=each, guard=guard, log=log)
            except Later:
                log("%s: the games without bombs wait, others are due" % name)
                continue
            progress.write_json(ctx.path(kind, name + ".json"), {"t": time.time(), "run": run, "mark": mark, "frames": side["frames"], "snapshot_id": side["snapshot_id"], "kind": kind, "minutes": round((time.time() - t0) / 60, 1), **summary(games, ctx.spec.about.fps), "about": about})
            tell(ctx, of.scale)
            name += "" if kind == MEASURED else "-no-bomb"
            done.append(name)
            log("%s is played, %.0f min" % (name, (time.time() - t0) / 60))
    return done


def tell(ctx, scale):
    """A note in `TOLD` for every summary that has none yet: also for one that a stop came right after."""
    path = ctx.path(TOLD)
    key = lambda r: (r["run"], r["mark"], r["snapshot_id"], r.get("kind", MEASURED))  # noqa: E731  (the first ones have no kind)
    have = {key(r) for r in progress.read_jsonl(path)} if os.path.exists(path) else set()
    folders = [ctx.path(k) for k in (MEASURED, NO_BOMB) if os.path.isdir(ctx.path(k))]
    for s in sorted((progress.read_json(os.path.join(folder, f)) for folder in folders for f in os.listdir(folder) if f.endswith(".json")), key=lambda s: s["t"]):
        if key(s) not in have:
            text = told(ctx, s["run"], s["mark"], scale) if key(s)[-1] == MEASURED else told_no_bomb(ctx, s["run"], s["mark"])
            progress.append(path, {"t": time.time(), "run": s["run"], "mark": s["mark"], "snapshot_id": s["snapshot_id"], "kind": key(s)[-1], "text": text})


def told_no_bomb(ctx, run, mark):
    """What the chat is told of the games without bombs: beside the normal ones, on the same seeds. Nothing is decided by it."""
    without, usual = (progress.read_json(ctx.path(k, "%s-%s.json" % (run, mark))) for k in (NO_BOMB, MEASURED))
    rates = tuple("none" if x["ships_per_min"] is None else "%.2f" % x["ships_per_min"] for x in (without, usual))
    return "%s at %s frames with a dead bomb button, the same %d games: past stage 1 in %d (with bombs %d), %s ships lost a minute (with bombs %s). A side figure: the plan's marks don't use it." % (
        run, mark, without["games"], without["past_stage1"], usual["past_stage1"], *rates)


def told(ctx, run, mark, scale):
    """What the chat is told when the games of ``run`` at ``mark`` are played. At `Scale.check` with all four runs there, the marks' reading and the comparison of equal hours too; at twice that the last reading, if the first was "not settled"."""
    x = lambda v: "none" if v is None else "%.2f" % v  # noqa: E731
    path = lambda r, m: ctx.path("measured", "%s-%s.json" % (r, m))  # noqa: E731
    found = progress.read_json(path(run, mark))
    text = "%s at %s frames, %d test games: %s ships lost a minute (stage 1: %s; before its boss %s, at it %s), mean distance %.0f, past stage 1 in %d games, %.1f bombs a game." % (
        run, mark, found["games"], x(found["ships_per_min"]), x(found["stage1_ships_per_min"]), *(x(found["by"][p]["ships_per_min"]) for p in ("before", "at")), found["distance"], found["past_stage1"], found["bombs_per_game"])
    first, second, check = (settings.mark_name(m) for m in (*scale.early, scale.check))
    if mark == first and found["distance"] < EXPECTED:
        text += " The distance is under %d: %s. The run goes on." % (EXPECTED, "a fault is likely" if found["distance"] < BROKEN else "worth a look, though three of twelve healthy runs were as low")
    again = settings.mark_name(2 * scale.check)
    four = lambda m: {r: progress.read_json(path(r, m)) for r in scale.names} if all(os.path.exists(path(r, m)) for r in scale.names) else None  # noqa: E731
    reading = lambda m, at, says: " All four at %s: %s. By the plan's marks: %s." % (m, ", ".join("%s %s" % (r, x(f["ships_per_min"])) for r, f in at.items()), says)  # noqa: E731
    if mark == again and four(check) and four(again) and judge(four(check)) == "not settled":
        says = judge(four(again))
        text += reading(again, four(again), "still not settled, so 4, as the cheaper one" if says == "not settled" else says)
    if mark == check and four(check):
        text += reading(check, four(check), judge(four(check)))
        half = [r for r in scale.names if r.startswith(settings.TWO.name) and os.path.exists(path(r, second))]
        text += " Equal hours, 2 frames at %s: %s." % (second, ", ".join("%s %s" % (r, x(progress.read_json(path(r, second))["ships_per_min"])) for r in half)) if half else ""
    return text


def main(args, state, inputs, log):
    """`--stage games`. Returns the exit code."""
    from . import context, stage

    ctx, of = (context.Context(stage.context_dict(args, s, "full")) for s in (state, os.path.abspath(args.trained)))
    try:
        done = catch_up(ctx, of, log=log, about={"inputs": inputs, "exploratory": True})
    except Stop as e:
        log("stopped: %s" % e)
        return settings.GAMES_EXIT
    log("played now: %s" % (", ".join(done) or "nothing was due"))
    return 0

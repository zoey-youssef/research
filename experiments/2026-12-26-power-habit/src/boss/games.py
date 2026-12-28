"""The test games on the Mac (plan.md, "What is measured"): `EACH` full games of every snapshot that is due, on the same seeds for all runs; the same seeds twice more for the paired tests; what
they show, and what the plan's marks say of it. Torch-free; `boss.play` is the workers'. Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``games/<run>-<mark>[-same|-strong]/<seed>.json`` and ``.npz`` (its trace), ``measured/<run>-<mark>.json`` (`summary` and `strength.summary`), ``same/`` and ``strong/`` likewise,
``paired/<run>-<mark>.json`` (`strength.paired`), ``ships/<run>-<mark>.json`` (a row per ship), ``read/<arm>-<mark>.json`` (`reading`), ``drops/<arm>.json`` for the PC, ``told.jsonl`` (for the chat)."""

from __future__ import annotations

import os
import time

from scoring import stages

from . import progress, reading, settings, strength, tasks
from .alone import Alone

EACH, SEED = 100, 1000
"""The seeds 1000 to 1099, as the 200M run's full games."""
WORKERS, TRIES, TIMEOUT_S, POLL_S = 2, 3, 3600.0, 1.0
LOCK, TOLD, MEASURED = "working.json", "told.jsonl", "measured"
KINDS = {MEASURED: None, "same": 0, "strong": 2}
"""{the kind of games: the shot level that a game's first ship is set to}. ``same`` loads a savestate as ``strong`` does and changes nothing: loading one alone changes how some games end."""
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


def waiting(ctx, ofs, kinds=tuple(KINDS)):
    """[(kind, the copied state folder's context, run, mark, its sidecar, the snapshot's path)] of the snapshots in the folders ``ofs`` whose games are due and not all played: the normal games
    of every snapshot first, the earliest marks first, and of one mark those of the folder that is named first."""
    out = []
    for n, of in enumerate(ofs):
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
                        out.append(((kind != MEASURED, side["frames"] // of.scale.tests[0], n, run, list(KINDS).index(kind)), (kind, of, run, mark, side, path)))
    return [x for _, x in sorted(out, key=lambda x: x[0])]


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
        "past_stage1": sum(g["stage"] > 0 for g in games), "kills": add("kills"), "clears": add("clears"), "bombs_per_game": add("bombs_used") / n, "p_per_game": add("got_p") / n, "b_per_game": add("got_b") / n, "truncated": sum(g["truncated"] for g in games), "lives": strength.lives({k: add(k) for k in {k for g in games for k in g["terms"]}}),
    }


def make_pool(ctx):
    from gthrl.evalpool import EvalPool

    return EvalPool(workers=WORKERS, initializer=tasks.init_worker, initargs=(1,), tries=TRIES, timeout_s=TIMEOUT_S, log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory)


def name_of(run, mark, kind=MEASURED):
    return "%s-%s" % (run, mark) + ("" if kind == MEASURED else "-" + kind)


def play(ctx, ofs, kind, of, run, mark, side, path, *, each, guard, log):
    """All the games of one kind of one snapshot: [a game]."""
    name = name_of(run, mark, kind)
    at = lambda seed, end="json": ctx.path("games", name, "%d.%s" % (seed, end))  # noqa: E731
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
            job = {"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": path, "snapshot_id": side["snapshot_id"], "probe": of.path("probe.npy"), "seed": seed, "start": KINDS[kind], "trace": at(seed, "npz"), "die": die}
            pool.submit(seed, tasks.game, job, priority=n)
        while pool.pending():
            guard(ctx.state)
            if kind != MEASURED and waiting(ctx, ofs, (MEASURED,)):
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


def catch_up(ctx, ofs, *, log, each=EACH, guard=look, about=None):
    """The games of every snapshot that is here and due: the names of those done now. One at a time works here; `alone.Busy` for a second. ``about``: kept beside each summary."""
    done = []
    with Alone(ctx.path(LOCK)):
        settle(ctx, log)
        while waiting(ctx, ofs):
            kind, of, run, mark, side, path = waiting(ctx, ofs)[0]
            t0, name = time.time(), name_of(run, mark, kind)
            try:
                games = play(ctx, ofs, kind, of, run, mark, side, path, each=each, guard=guard, log=log)
            except Later:
                log("%s: these games wait, normal ones are due" % name)
                continue
            found = {"t": time.time(), "run": run, "arm": side["arm"], "seed": side["seed"], "mark": mark, "frames": side["frames"], "snapshot_id": side["snapshot_id"], "kind": kind, "minutes": round((time.time() - t0) / 60, 1), **summary(games, ctx.spec.about.fps), "about": about}
            traces = strength.load(ctx.path("games", name))
            if kind == MEASURED:
                found["strength"] = strength.summary(traces)
                progress.write_json(ctx.path("ships", name + ".json"), {seed: strength.ships(g) for seed, g in traces.items()})
            progress.write_json(ctx.path(kind, "%s-%s.json" % (run, mark)), found)
            settle(ctx, log)
            done.append(name)
            log("%s is played, %.0f min" % (name, (time.time() - t0) / 60))
    return done


def summaries(ctx, kind=MEASURED):
    """[a summary] of the kind, the first one made first."""
    folder = ctx.path(kind)
    return sorted((progress.read_json(os.path.join(folder, f)) for f in os.listdir(folder) if f.endswith(".json")), key=lambda s: s["t"]) if os.path.isdir(folder) else []


def settle(ctx, log):
    """All that follows from the summaries that are here, and isn't there yet: the paired tests, the readings, the word for the PC and the notes for the chat. Also for a summary that a stop came right after."""
    for s in summaries(ctx, "strong"):
        name = name_of(s["run"], s["mark"])
        both = [ctx.path("games", name + "-" + k) for k in ("same", "strong")]
        same = ctx.path("same", name + ".json")
        if os.path.exists(same) and progress.read_json(same)["snapshot_id"] == s["snapshot_id"] and fresh(ctx.path("paired", name + ".json"), [s["snapshot_id"]]):
            progress.write_json(ctx.path("paired", name + ".json"), {"run": s["run"], "mark": s["mark"], "of": [s["snapshot_id"]], **strength.paired(*map(strength.load, both))})
    found = summaries(ctx)
    for arm in settings.ARMS.values():
        for mark in map(settings.mark_name, ctx.scale.tests) if arm.control else []:  # the plan has no marks after them
            mine, theirs = ([s for s in sorted(found, key=lambda s: s["run"]) if s["arm"] == a and s["mark"] == mark] for a in (arm.name, arm.control))
            path = ctx.path("read", "%s-%s.json" % (arm.name, mark))
            of = [s["snapshot_id"] for s in mine + theirs]
            if len(mine) != 2 or len(theirs) != 2 or not fresh(path, of):
                continue
            first = mark == settings.mark_name(ctx.scale.tests[0])  # where an arm can be stopped
            got = {"arm": arm.name, "mark": mark, "of": of, "t": time.time(), **(reading.early(mine, theirs) if first else reading.late(mine, theirs))}
            if first and got["stop"]:
                progress.write_json(ctx.path("drops", arm.name + ".json"), {k: got[k] for k in ("arm", "mark", "stop", "why", "t")})
            progress.write_json(path, got)
            log("%s at %s: %s" % (arm.name, mark, got.get("why") or got["reading"]))
    tell(ctx, found)


def fresh(path, of):
    """Whether what ``path`` holds isn't there, or was made from other snapshots."""
    return not os.path.exists(path) or progress.read_json(path)["of"] != of


def tell(ctx, found):
    """A note in `TOLD` for every summary, paired test and reading that has none yet."""
    path, notes = ctx.path(TOLD), []
    have = {r["key"] for r in progress.read_jsonl(path)}
    notes += [("%s %s" % (name_of(s["run"], s["mark"]), s["snapshot_id"]), told(s)) for s in found]
    for kind, words in (("paired", told_paired), ("read", told_read)):
        folder = ctx.path(kind)
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if f.endswith(".json"):
                got = progress.read_json(os.path.join(folder, f))
                notes.append(("%s %s %s" % (kind, f[:-5], " ".join(got["of"])), words(got)))
    progress.append(path, *({"t": time.time(), "key": key, "text": text} for key, text in notes if key not in have))


def number(v, digits=2):
    return "none" if v is None else "%.*f" % (digits, v)


def told(s):
    x, st = number, s["strength"]
    text = "%s at %s frames, %d test games: mean shot level before the boss %s (at its entrance %s, at the boss %s), %d of %d power-ups before it taken; %s ships lost a minute (stage 1: %s), mean distance %.0f, past stage 1 in %d games, %.1f bombs a game." % (
        s["run"], s["mark"], s["games"], x(st["level_before"]), x(st["level_entrance"]), x(st["level_at"]), st["ps"]["before"]["taken"], st["ps"]["before"]["appeared"], x(s["ships_per_min"]), x(s["stage1_ships_per_min"]), s["distance"], s["past_stage1"], s["bombs_per_game"])
    return text


def told_paired(p):
    pair = lambda k, what: "%s %s against %s" % (what, number(p[k]["changed"]), number(p[k]["control"])) if p.get(k) else "%s: no pairs" % what  # noqa: E731
    return "%s at %s frames, the same seeds with shot level 2 against 0 from the first step: %s; %s; %s. It explains, and decides nothing." % (p["run"], p["mark"], pair("reward", "reward"), pair("critic_1s", "the critic's estimate in the first second"), pair("first_ship_s", "seconds the first ship lasts"))


def told_read(r):
    if "stop" in r:
        return "%s at %s frames, by the plan's marks: %s, because %s." % (r["arm"], r["mark"], "it stops here" if r["stop"] else "it goes on", r["why"])
    words = {"level": "shot level", "share": "power-ups taken", "ships": "ships lost", "control_distance": "distance as before", "distance": "distance of 2,021"}
    return "%s at %s frames, by the plan's marks: %s (%s). A pass allows more training and more seeds, promising more seeds; neither is a finding, and no pass doesn't show that a change does nothing." % (r["arm"], r["mark"], r["reading"], ", ".join("%s %s" % (words[k], "met" if v else "not met") for k, v in r["marks"].items()))


def main(args, state, inputs, log):
    """`--stage games`. Returns the exit code."""
    from . import context, stage

    ctx = context.Context(stage.context_dict(args, state, "full-%d" % args.every))
    ofs = [context.Context(stage.context_dict(args, os.path.abspath(p), "%s-%d" % (scale, args.every))) for p, scale in ((args.controls, "controls"), (args.trained, "full")) if p]
    try:
        done = catch_up(ctx, ofs, log=log, about={"inputs": inputs, "exploratory": True})
    except Stop as e:
        log("stopped: %s" % e)
        return settings.GAMES_EXIT
    log("played now: %s" % (", ".join(done) or "nothing was due"))
    return 0

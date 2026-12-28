"""The test games on the Mac (plan.md, "What is measured"): `EACH` full games of every snapshot that is due, on the same seeds for all runs; what they show, and what
the plan's marks say of it. Only when asked for a mark (`unseen`), `BLIND` games each of its snapshots' two versions that don't look (`boss.blind`), which no mark reads. Torch-free; `boss.play` is the workers'. Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``games/<run>-<mark>[-held|-shuffled|-displaced]/<seed>.json`` and, for games that look, ``.npz`` (its trace, with how likely every button was at each decision: `trace.Trace`), ``measured/<run>-<mark>.json`` (`summary` and `strength.summary`), ``shuffled/`` and
``displaced/`` likewise, ``held/`` (the shot held for the agent), ``stored/`` (`stored`), ``ships/<run>-<mark>.json`` (a row per ship), ``read/<arm>-<mark>.json`` (`shared.settle`), ``told.jsonl``
(for the chat), and ``videos/<run>-<mark>.mp4`` (`boss.film`), which never leaves this machine but for Zoey's chat."""

from __future__ import annotations

import contextlib
import dataclasses
import os
import time

from scoring import stages

from . import blind, env, film, parking, progress, reading, settings, shared, strength, tasks
from .alone import Alone, Busy

EACH, BLIND, SEED = 100, 300, 1000
"""The normal games have the seeds 1000 to 1099, as the full games of every run before; those that don't look 1000 to 1299."""
WORKERS, TRIES, TIMEOUT_S, POLL_S = 2, 3, 3600.0, 1.0
TURN_S = 20.0
LOCK, TOLD, MEASURED = "working.json", "told.jsonl", "measured"
HELD = "held"
KINDS = {MEASURED: None, HELD: None, blind.SHUFFLED: blind.SHUFFLED, blind.DISPLACED: blind.DISPLACED}
"""{the kind of games: how they are played without looking}. `HELD`: the policy looks and picks, and the shot is held whatever it picks."""
UNSEEN = (blind.SHUFFLED, blind.DISPLACED)
AGAIN = 5
"""So many of the stored agents' normal games are played again, to see that this code plays them as they are stored."""
MEMORY_GB, LEAST_GB = 4.0, 4.5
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


def waiting(ctx, of, unseen=None):
    """[(kind, run, mark, its sidecar, the snapshot's path)] of the snapshots in the copied state folder ``of`` (its context) whose games are due and not all played: the normal games of every snapshot
    first, the earliest marks first; then those with the shot held, of the mark that the context ``of`` names ("held"); then those without looking of the mark ``unseen``."""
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
            for kind in (MEASURED, *((HELD,) if mark == of.d.get("held") else ()), *(UNSEEN if mark == unseen else ())):
                done = ctx.path(kind, "%s-%s.json" % (run, mark))
                if not (os.path.exists(done) and progress.read_json(done)["snapshot_id"] == side["snapshot_id"]):
                    out.append(((min(2, list(KINDS).index(kind)), side["frames"] // of.scale.early[0], run, list(KINDS).index(kind)), (kind, run, mark, side, path)))
    return [x for _, x in sorted(out, key=lambda x: x[0])]


def rate(ships, frames, fps):
    """Ships lost a minute of play, or None."""
    return ships / (frames / fps / 60) if frames else None


def summary(games, fps):
    """What some games show together. ``ships_per_min``: over all their time in play, by stage and by part; ``distance``: the mean new ground of a game; ``reached_mini``, ``past_mini``: the games that got
    to a mini-boss, and past one; ``reached_boss``, ``past_stage1``: to an area's boss, and past area 1; ``share_mini``: of all play, the time spent at one; ``with_shot``, ``chose_shot``: the share of the decisions that held the shot, and that picked it; ``truncated``: the games cut off at the limit."""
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
        "reached_boss": sum(g["terms"]["bosses_reached"] > 0 for g in games), "past_stage1": sum(g["stage"] > 0 for g in games), "clears": add("clears"), "bombs_per_game": add("bombs_used") / n, "p_per_game": add("got_p") / n, "b_per_game": add("got_b") / n, "truncated": sum(bool(g["truncated"]) for g in games),
        "lives": strength.lives(terms), "weapons": strength.weapons(terms), **{k: sum(g[k] for g in games) / sum(g["decisions"] for g in games) for k in ("with_shot", "chose_shot") if all(k in g for g in games)},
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
        try:
            g = film.median([progress.read_json(ctx.path("games", name, "%d.json" % seed)) for seed in range(SEED, SEED + s["games"])])
            job = {"spec": test_spec(ctx), "arm": s["arm"], "seed": g["seed"], "trace": ctx.path("games", name, "%d.npz" % g["seed"]), "ended": {k: g[k] for k in ("score", "frames", "distance")}, "out": out}
            how(ctx, job)
        except Exception as e:  # noqa: BLE001  a video is an extra
            log("%s: no video: %s: %s" % (name, type(e).__name__, str(e)[:300]))
            continue
        progress.write_json(noted, {"snapshot_id": s["snapshot_id"], "seed": g["seed"], **job["ended"]})
        log("%s: the video of its median game (seed %d) is there" % (name, g["seed"]))


def play(ctx, of, kind, run, mark, side, path, *, each, guard, log, yields=True):
    """All the games of one kind of one snapshot: [a game]. ``yields``: whether they make way for normal games that become due."""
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
            job = {**about_job(ctx, of, side, path, seed, spec), "blind": KINDS[kind], "held": kind == HELD, "own": (ctx.path("games", name_of(run, mark)), range(*first)), "trace": at(seed, "npz"), "die": die}
            pool.submit(seed, tasks.game, job, priority=n)
        while pool.pending():
            guard(ctx.state)
            if yields and kind != MEASURED and any(w[0] == MEASURED for w in waiting(ctx, of)):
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


@contextlib.contextmanager
def turn(ctx, log):
    """The right to play. With the context's "lock", a file for all pairs, it waits for its turn; without one a second start is `alone.Busy`."""
    path, said = ctx.d.get("lock"), False
    while True:
        lock = Alone(path or ctx.path(LOCK))
        try:
            lock.__enter__()
            break
        except Busy:
            if not path:
                raise
            if not said:
                log("test games of another pair are being played: these wait")
                said = True
            time.sleep(TURN_S)
    try:
        os.makedirs(ctx.state, exist_ok=True)  # the lock for all pairs makes another folder
        yield
    finally:
        lock.__exit__()


def about_job(ctx, of, side, path, seed, spec):
    """What `play.play` needs to know of the game and the snapshot."""
    return {"spec": spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": path, "snapshot_id": side["snapshot_id"], "probe": of.path("probe.npy"), "seed": seed, "arm": side["arm"]}


def catch_up(ctx, of, *, log, each=None, guard=look, about=None, unseen=None):
    """The games of every snapshot that is here and due: the names of those done now. One at a time works here (`turn`). ``about``: kept beside each summary.
    ``each``: {kind: how many games}. ``unseen``: a mark whose snapshots also play without looking."""
    done, each = [], each or {k: BLIND if k in UNSEEN else EACH for k in KINDS}
    with turn(ctx, log):
        settle(ctx, of, log)
        films = ctx.spec.about.backend == "harness"  # the made-up game can't be recorded
        if films:
            film_all(ctx, log=log)
        while waiting(ctx, of, unseen):
            kind, run, mark, side, path = waiting(ctx, of, unseen)[0]
            t0, name = time.time(), name_of(run, mark, kind)
            try:
                games = play(ctx, of, kind, run, mark, side, path, each=each, guard=guard, log=log)
            except Later:
                log("%s: these games wait, normal ones are due" % name)
                continue
            found = {"t": time.time(), "run": run, "arm": side["arm"], "seed": side["seed"], "mark": mark, "frames": side["frames"], "snapshot_id": side["snapshot_id"], "kind": kind, "minutes": round((time.time() - t0) / 60, 1), **summary(games, ctx.spec.about.fps), "about": about, "game": ctx.spec.game, "along": ctx.along}
            if kind == MEASURED:
                traces = strength.load(ctx.path("games", name), ctx.spec.about)
                found["strength"] = strength.summary(traces)
                found["parking"] = parking.summary(ctx.path("games", name), env.directions(ctx.spec))
                progress.write_json(ctx.path("ships", name + ".json"), {seed: strength.ships(g) for seed, g in traces.items()})
            progress.write_json(ctx.path(kind, "%s-%s.json" % (run, mark)), found)
            settle(ctx, of, log)
            if films and kind == MEASURED:
                film_all(ctx, log=log)
            done.append(name)
            log("%s is played, %.0f min" % (name, (time.time() - t0) / 60))
    return done


def summaries(ctx, kind=MEASURED):
    """[a summary] of the kind, the first one made first."""
    folder = ctx.path(kind)
    return sorted((progress.read_json(os.path.join(folder, f)) for f in os.listdir(folder) if f.endswith(".json")), key=lambda s: s["t"]) if os.path.isdir(folder) else []


def settle(ctx, of, log):
    """All that follows from the summaries that are here, and isn't there yet: the word for the PC, the readings and the notes for the chat. Also for a summary that a stop came right after.
    ``of``: the copied state folder's context, for the training's returns."""
    found = {(s["run"], s["mark"]): s for s in summaries(ctx)}
    if getattr(ctx, "along", None):  # this experiment's readings; what follows them here is gunhed-color's, for a game by itself
        for mark, why in shared.settle(ctx, of, found, fresh, held=lambda m: both_held(ctx, m)).items():
            log("%s at %s: the reading waits: %s" % (ctx.spec.game, mark, why))
        return tell(ctx, list(found.values()))
    for arm in dict.fromkeys(a for a, _ in ctx.scale.runs):
        runs, every = [settings.run_name(a, s) for a, s in ctx.scale.runs if a == arm], settings.ARMS[arm].every
        for at in ctx.scale.tests:  # the plan has no marks after them
            mark = settings.mark_name(at)
            pair = [found.get((r, mark)) for r in runs]
            if len(pair) != 2 or None in pair:
                continue
            path, ids = ctx.path("stop", arm + ".json"), [s["snapshot_id"] for s in pair]
            if at == ctx.scale.stop and fresh(path, ids):
                got = {"arm": arm, "mark": mark, "of": ids, "t": time.time(), **reading.early(pair, every)}
                if got["stop"]:
                    progress.write_json(ctx.path("drops", arm + ".json"), {k: got[k] for k in ("arm", "mark", "stop", "why", "t")})
                progress.write_json(path, got)
                log("%s at %s: %s, %s" % (arm, mark, "it stops" if got["stop"] else "it goes on", got["why"]))
            path = ctx.path("read", "%s-%s.json" % (arm, mark))
            if at == ctx.scale.tests[-1] and fresh(path, ids):
                returns = [reading.returned(progress.read_jsonl(os.path.join(of.run_dir(s["run"]), "feed.jsonl")), s["frames"]) for s in pair]
                got = {"arm": arm, "mark": mark, "of": ids, "t": time.time(), "returned": returns, **{k: [s[k] for s in pair] for k in ("games", "past_mini", "reached_boss", "past_stage1")}, **reading.late(pair, [r["return"] for r in returns], every)}
                progress.write_json(path, got)
                log("%s at %s: %s" % (arm, mark, got["reading"]))
    tell(ctx, list(found.values()))


def both_held(ctx, mark):
    """((both new agents' ships lost a minute with the shot held), (both stored agents')), or None before all four are there. Raises `shared.Swapped` for other agents' games, `shared.Differs` when a stored game went otherwise. ``stored/``, beside the games' folder, holds the second (`stored`)."""
    names = [name_of(r, mark) + ".json" for r in ctx.runs]
    files = [[os.path.join(at, HELD, f) for f in names] for at in (ctx.state, ctx.path("stored"))]
    if not all(os.path.exists(f) for f in files[1]):
        return None
    stored_, nets = [progress.read_json(f) for f in files[1]], shared.STORED_NETS.get(ctx.spec.game)
    if nets and tuple((s["snapshot_id"], s["game"]) for s in stored_) != tuple((n, ctx.spec.game) for n in nets):
        raise shared.Swapped("the games with the shot held aren't of the stored agents of %s" % ctx.spec.game)
    if any(s["again"]["differ"] or not s["again"]["played"] for s in stored_) and not looked(ctx.path("stored"), stored_):
        raise shared.Differs("%s of the stored agents' games went otherwise when they were played again: no reading before somebody has looked (`--looked <who>` with `--stored-agents` says so)" % " and ".join(str(s["again"]["differ"]) for s in stored_))
    if not all(os.path.exists(f) for f in files[0]):
        return None
    new = [progress.read_json(f) for f in files[0]]
    if any(s["game"] != ctx.spec.game for s in new):
        raise shared.Swapped("the games with the shot held are of %s" % [s["game"] for s in new])
    return tuple(tuple(s["ships_per_min"] for s in x) for x in (new, stored_))


def looked(folder, stored_, who=None):
    """Whether somebody has looked at just these differing games and lets the reading go on; ``who`` says it now. It holds for these agents and these counts alone: a replay that finds others asks again."""
    path, what = os.path.join(folder, "looked.json"), [[s["snapshot_id"], s["again"]["played"], s["again"]["differ"]] for s in stored_]
    if who and all(played for _, played, _ in what):
        progress.write_json(path, {"by": who, "when": time.strftime("%Y-%m-%d"), "of": what})
    return os.path.exists(path) and progress.read_json(path)["of"] == what


SAME = ("seed", "return", "decisions", "frames", "truncated", "distance", "score", "stage", "snapshot_id")


def stored(ctx, of, played, mark, *, log, guard=look, each=None):
    """The agents that learned the game from nothing, from their copied state folder ``of`` (its context): their games with the shot held, and the first `AGAIN` of their normal games once more. ``played``: the
    folder that holds the normal ones as stored, ``<run>-<mark>/<seed>.json``. {run: how many of the replayed games differ}; where one does, all are played here, for the comparison. The summaries go into ``ctx``, the ``stored`` folder."""
    out, n = {}, (each or {}).get(HELD, EACH)
    with turn(ctx, log):
        for run in of.runs:
            side = progress.read_json(os.path.join(of.run_dir(run), "snapshots", mark + ".json"))
            if side["snapshot_id"] not in shared.STORED_NETS.get(ctx.spec.game, (side["snapshot_id"],)):
                raise shared.Swapped("%s at %s isn't a stored agent of %s" % (run, mark, ctx.spec.game))
            path, name = os.path.join(of.run_dir(run), "snapshots", side["file"]), name_of(run, mark)
            was = lambda seed, name=name: progress.read_json(os.path.join(played, name, "%d.json" % seed))  # noqa: E731
            again = play(ctx, of, MEASURED, run, mark, side, path, each={MEASURED: min(n, AGAIN)}, guard=guard, log=log)
            out[run] = sum(any(g[k] != was(g["seed"])[k] for k in SAME) for g in again)
            log("%s: %d of %d stored games go otherwise here" % (name, out[run], len(again)))
            for kind in (HELD, *((MEASURED,) if out[run] else ())):
                file, how = ctx.path(kind, name + ".json"), {"played": len(again), "differ": out[run]}
                had = progress.read_json(file) if os.path.exists(file) else {}
                if had.get("snapshot_id") == side["snapshot_id"]:
                    if had["again"] != how:
                        progress.write_json(file, {**had, "again": how})
                    continue
                got = play(ctx, of, kind, run, mark, side, path, each={MEASURED: n, HELD: n}, guard=guard, log=log, yields=False)
                progress.write_json(file, {"t": time.time(), "run": run, "arm": side["arm"], "seed": side["seed"], "mark": mark, "frames": side["frames"], "snapshot_id": side["snapshot_id"], "kind": kind, "again": how, **summary(got, ctx.spec.about.fps), "game": ctx.spec.game})
    return out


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


def told_of(s):
    """What a summary says whatever the game."""
    return "%s at %s frames, %d test games of %s: %s ships lost a minute (%s in the first stage), mean return %.1f, mean score %s, past the first stage in %d, %.1f bombs a game, %d games cut off at 10 minutes." % (
        s["run"], s["mark"], s["games"], s["game"], number(s["ships_per_min"]), number(s["stage1_ships_per_min"]), s["return"], whole(s["score"]), s["past_stage1"], s["bombs_per_game"], s["truncated"])


def told(s):
    if s.get("along"):
        return told_of(s)
    x, st, random = number, s["strength"], reading.RANDOMS[settings.ARMS[s["arm"]].every]
    return "%s at %s frames, %d test games: past the first mini-boss in %d (at it in %d), at area 1's boss in %d, past it in %d. Mean score %s (random play %s, a still ship that shoots %s), new ground %s (%s, %s), %s ships lost a minute (%s, %s). %.0f%% of its play spent at a mini-boss, %d games cut off at 10 minutes; mean shot level before the mini-boss %s of 6, %d of %d power-ups taken; %.1f bombs a game." % (
        s["run"], s["mark"], s["games"], s["past_mini"], s["reached_mini"], s["reached_boss"], s["past_stage1"], *(whole(v) for k in ("score", "distance") for v in (s[k], random[k], reading.STILL[k])),
        x(s["ships_per_min"]), x(random["ships"]), x(reading.STILL["ships"]), 100 * (s["share_mini"] or 0), s["truncated"], x(st["level_before"]), st["ps"]["before"]["taken"], st["ps"]["before"]["appeared"], s["bombs_per_game"])


def told_stop(r):
    return "The pair at %s frames, by the plan's mark: %s, because %s." % (r["mark"], "it stops here" if r["stop"] else "it goes on", r["why"])


def told_return(r):
    if r["return"] is not None:
        return "return of its last training games %.1f" % r["return"]
    b = r["before"]
    return "whether it learns is unknown, as no training game ended in its last %dM frames%s" % (reading.WINDOW // 1_000_000, " (the last %d to end, by frame %s, had a mean return of %.1f)" % (b["games"], whole(b["frames"]), b["return"]) if b else ", nor any before")


def told_read(r):
    if "levels" in r:
        return shared.told(r)
    each = "; ".join("agent %d: past the first mini-boss in %d of %d games, at area 1's boss in %d, past it in %d, %s%s" % (k + 1, past, n, boss, area, told_return(far), ", reaches the mini-boss and hides" if h else "")
                     for k, (n, past, boss, area, far, h) in enumerate(zip(*(r[k] for k in ("games", "past_mini", "reached_boss", "past_stage1", "returned", "hides")))))
    return "The pair at %s frames: %s. %s (random play %.1f, a still ship that shoots %.1f). Two agents give a lead, not a finding." % (r["mark"], r["reading"], each[0].upper() + each[1:], reading.RANDOMS[settings.ARMS[r["arm"]].every]["return"], reading.STILL["return"])


def compared(ctx, mark):
    """[a line] for every snapshot of the mark whose games without looking are all played."""
    at, out = {k: {s["run"]: s for s in summaries(ctx, k) if s["mark"] == mark} for k in (MEASURED, *UNSEEN)}, []
    for run, s in sorted(at[MEASURED].items()):
        others = [at[k].get(run) for k in UNSEEN]
        if all(o and o["snapshot_id"] == s["snapshot_id"] for o in others):
            out.append("%s at %s: new ground %s with the pictures, %s shuffled, %s from another game: %s" % (run, mark, *map(whole, [s["distance"], *(o["distance"] for o in others)]), "it plays by what it sees" if blind.sees(s, others) else "no sign that it looks"))
    return out


def main(args, state, inputs, log):
    """`--stage games`. Returns the exit code."""
    from . import context, stage

    of, late, lock = context.Context(stage.context_dict(args, os.path.abspath(args.trained), "full-%d" % args.every)), {}, {"lock": os.path.join(os.path.dirname(state), "test-" + LOCK)}
    game, at = of.names[0], settings.mark_name(settings.FULL.stop)
    of.d["held"] = at if game in shared.MORE else None
    if args.stored_agents:
        if not of.d["held"]:
            log("%s has no games with the shot held" % game)
            return 1
        ctx = context.Context({**one_game(stage.context_dict(args, os.path.join(state, game, "stored"), "full-%d" % args.every), game), **lock})
        try:
            log("the stored agents: %s" % stored(ctx, of, os.path.abspath(args.played), at, log=log))
            if args.looked:
                looked(ctx.state, [progress.read_json(ctx.path(HELD, name_of(r, at) + ".json")) for r in of.runs], args.looked)
                log("%s has looked at the stored games that went otherwise: the reading may go on" % args.looked)
        except (Stop, shared.Swapped) as e:
            log("the stored agents stopped: %s" % e)
            return settings.GAMES_EXIT
        return 0
    try:  # before a game is played: both games allow the same buttons, so nothing else would notice
        shared.same_pair(of.path("status.json"), game, args.pair)
    except shared.Swapped as e:
        log("no test games: %s" % e)
        return settings.GAMES_EXIT
    for game in of.names:  # a folder of its own for each: games, summaries, readings
        ctx = context.Context({**one_game(stage.context_dict(args, os.path.join(state, game), "full-%d" % args.every), game), **lock})
        try:
            done = catch_up(ctx, of, log=log, about={"inputs": inputs, "exploratory": True}, unseen=args.without_looking)
        except (Stop, shared.Swapped) as e:
            log("%s stopped: %s" % (game, e))
            return settings.GAMES_EXIT
        for line in compared(ctx, args.without_looking) if args.without_looking else []:
            log("%s: %s" % (game, line))
        log("%s, played now: %s" % (game, ", ".join(done) or "nothing was due"))
        settle(ctx, of, log)
        late.update(shared.settle(ctx, of, {(s["run"], s["mark"]): s for s in summaries(ctx)}, fresh, held=lambda m: both_held(ctx, m)))
    return settings.GAMES_EXIT if late else 0  # not 0 while a reading is missing, so that it is started again


def one_game(d, game):
    """The context's dict ``d`` of a run of several games, for the test games of one of them."""
    return {**d, "games": [game], "along": d["games"], "spec": {**d["spec"], "game": game}}

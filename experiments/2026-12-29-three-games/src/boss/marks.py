"""This plan's marks (plan.md, "Success criteria"), as fixed there and written before anything trained: whether the skill stays once the teachers are gone, whether letting go is better, and whether the restart itself changed anything. `--stage read`
writes them. They advise; Zoey decides. Standard library only."""

from __future__ import annotations

import os

from . import progress, settings, shared

M = 1_000_000
LET_GO, KEPT = "let-go", "kept"
STAYS, GOES, UNCLEAR, HALF = "stays", "goes", "unclear", "stays in Gunhed, unclear in Gunbird"
LESS, BETTER, SLACK = 1.20, 0.85, 1e-9
"""The skill stays in a game under so many times the kept pair's ships; letting go is better at so many times or less."""
FAR = {"gunhed": ("reached_mini", 30), "gunbird": ("past_stage1", 8)}
"""{game: what each agent that was let go must do in so many of 100 test games}."""
GAMES = 100
WITHIN, AROUND = {"gunhed": 0.10, "gunbird": 0.15}, 2 * M
"""The restart changed nothing if the kept agents' own training loses ships as before, within these, over so many frames of the game on each side of it."""
NEXT = {
    STAYS: "The three-game run lets go too: the pull held at a quarter for 14M frames of each game, then the slow fall to 0, and at least 4M frames of each game alone. The loss is under 20%, and a small one could be missed.",
    HALF: "The three-game run keeps the pull at a quarter to the end. Letting go can be tried from its stored end.",
    GOES: "The three-game run keeps the pull at a quarter to the end. No slower fall for now: first, from the stored logs, what the agents' own reward pays them for as the skill goes.",
    UNCLEAR: "The three-game run keeps the pull at a quarter to the end. Letting go can be tried from its stored end. No more seeds for this question alone.",
}
OVER = ("done", "stopped (hours)")
"""What the scheduler's status says once a training is over: at its end or by the plan's early stop, or by the time limit."""


def mean(xs):
    return sum(xs) / len(xs)


def of_game(game, let, kept):
    """One game's reading. ``let``, ``kept``: for each agent of the side (its ships lost a minute, how many of 100 games get far enough), each the mean of its networks."""
    if len(let) != 2 or len(kept) != 2:
        raise ValueError("two agents a side are needed")
    ratio = mean([s for s, _ in let]) / mean([s for s, _ in kept])
    less, far = ratio < LESS - SLACK, [n >= FAR[game][1] for _, n in let]
    return {
        "ratio": ratio, "far": far, "reading": STAYS if less and all(far) else GOES if not less and not any(far) else UNCLEAR,
        "better": ratio <= BETTER + SLACK and max(s for s, _ in let) < min(s for s, _ in kept),
    }


def whole(readings, full):
    """The plan's whole reading. ``readings``: {game: `of_game`'s "reading"}; ``full``: whether they are of the plan's own two marks. After any earlier end nothing "stays"."""
    if GOES in readings.values():
        return GOES
    if not full or readings["gunhed"] != STAYS:
        return UNCLEAR
    return STAYS if readings["gunbird"] == STAYS else HALF


def lost(feed, game, after, to):
    """Ships lost a minute in the training's own games of ``game`` (in stage 1 for Gunbird, as in its test games), over the whole lines of a feed that lie between two of the game's own frames; None unless they reach over nine tenths of it."""
    rows = progress.of_game(feed, game)
    line = rows[1]["frames"] - rows[0]["frames"] if len(rows) > 1 else 0
    mine = [r for r in rows if after <= r["frames"] - line and r["frames"] <= to]
    parts = ("stage1",) if game == "gunbird" else shared.PARTS
    add = lambda what: sum(r["counted"].get(what + p, 0) for r in mine for p in parts)  # noqa: E731
    return add("ships_") / (add("frames_") / shared.FPS[game] / 60) if len(mine) * line >= 0.9 * (to - after) and add("frames_") else None


def restart(feeds, at):
    """{game: {"before", "after": of each kept agent, "as_before"}}: None where a log doesn't come so far. ``at``: the stored state's frames of each game."""
    out = {}
    for game, most in WITHIN.items():
        before, after = ([lost(f, game, a, b) for f in feeds] for a, b in ((at - AROUND, at), (at, at + AROUND)))
        out[game] = {"before": before, "after": after, "as_before": None if None in before + after else all(abs(b / a - 1) <= most + SLACK for a, b in zip(before, after))}
    return out


def last_marks(status, scale):
    """The last two marks, in frames, that all four runs have passed, by the frames in the training's own status: never by which files have come. None while the training isn't over, or while the status contradicts itself."""
    rows = {r["run"]: r for r in status.get("runs") or []}
    if status.get("stage") not in OVER or set(rows) != set(scale.names):
        return None
    if status["stage"] == OVER[0] and not all(r["done"] or r["halted"] for r in rows.values()):
        return None
    return tuple([m for m in scale.early if all(m <= (r["frames"] or 0) for r in rows.values())][-2:])


def whole_file(rd, mark):
    """Whether the network of ``mark`` is in the run's folder ``rd``, note and file, with the SHA-256 that the trainer wrote down."""
    from . import context

    side = context.sidecar(rd, mark)
    path = side and os.path.join(rd, "snapshots", side["file"])
    return bool(side and os.path.exists(path) and progress.sha256(path) == side.get("sha256"))


def last_two(of):
    """`last_marks` of the copied state folder, once their networks are there, whole, of all four runs. ``of``: its context. A network that hasn't come is no early end: this stops with its name instead."""
    status = progress.read_json(of.path("status.json"))
    marks = last_marks(status, of.scale)
    if marks is None:
        raise SystemExit("the training isn't over (%s): which networks are the last isn't known yet" % status.get("stage"))
    if len(marks) < 2:
        raise SystemExit("the two sides didn't pass two networks at the same frames: %s" % (marks,))
    lack = ["%s-%s" % (n, settings.mark_name(m)) for m in marks for n in of.runs if not whole_file(of.run_dir(n), settings.mark_name(m))]
    if lack:
        raise SystemExit("WAITING, nothing is played or read: the training passed these networks, and they aren't here or aren't whole: %s. Copy again, then start this again" % ", ".join(lack))
    return marks


def looks(of, frames):
    """([what each early look found], [the marks of those that were due and aren't here]). ``frames``: {run: its frames}."""
    found, lack = [], []
    for m in of.scale.stops:
        path = of.path("stop", "%s-%s.json" % (LET_GO, settings.mark_name(m)))
        if os.path.exists(path):
            found.append(progress.read_json(path))
            if found[-1]["stop"]:
                break
        elif all(f >= m for n, f in frames.items() if of.runs[n][0] == LET_GO):
            lack.append(settings.mark_name(m))
    return found, lack


def not_compared(name, rows, mark):
    """Why nothing says whether the kept run ``name`` is equal to the other side at ``mark``, the last one where the pulls are equal."""
    for n in (settings.run_name(LET_GO, int(name.rsplit("seed", 1)[1])), name):
        if (rows[n]["frames"] or 0) < mark:
            return "%s ended before that, at %.2fM frames in all%s" % (n, (rows[n]["frames"] or 0) / 1e6, ": %s" % rows[n]["halted"]["text"] if rows[n].get("halted") else "")
    return "both came that far, but the file that says it isn't here"


def read_folders(games, trained):
    """All readings, from the folder of `--stage games` and the copied state folder of the training."""
    from . import context

    of = context.Context({"scale": "full", "state": trained, "spec": dict(game=settings.GAMES[0], protocol=settings.PROTOCOL), "games": list(settings.GAMES)})
    marks, out = last_two(of), {}
    sides = {side: [settings.run_name(a, s) for a, s in of.scale.runs if a == side] for side in (LET_GO, KEPT)}
    for game, (far, _) in FAR.items():
        def agent(run, game=game, far=far):
            sets = []
            for m in map(settings.mark_name, marks):
                s, note = progress.read_json(os.path.join(games, game, "measured", "%s-%s.json" % (run, m))), context.sidecar(of.run_dir(run), m)
                if (s["games"], s["game"], s["run"], s["snapshot_id"]) != (GAMES, game, run, note["snapshot_id"]):
                    raise ValueError("not %d games of %s of this network: %s at %s" % (GAMES, game, run, m))
                sets.append((s[shared.OF[game]], s[far]))
            return tuple(map(mean, zip(*sets)))
        ships = {side: [agent(r) for r in runs] for side, runs in sides.items()}
        out[game] = {"agents": ships, **of_game(game, ships[LET_GO], ships[KEPT])}
    full = marks == of.scale.tests
    said = whole({g: x["reading"] for g, x in out.items()}, full)
    feeds = {n: progress.read_jsonl(os.path.join(of.run_dir(n), "feed.jsonl")) for n in of.runs}
    listed = lambda p: progress.read_json(p) if os.path.exists(p) else None  # noqa: E731
    rows = {r["run"]: r for r in progress.read_json(of.path("status.json"))["runs"]}
    seen, unseen = looks(of, {n: r["frames"] or 0 for n, r in rows.items()})
    sides_of = {n: listed(os.path.join(of.run_dir(n), shared.SAME)) for n in sides[KEPT]}
    return {
        "marks": [m // len(of.names) for m in marks], "full": full, "alone": max(0, marks[-1] - of.scale.ends[1]) // len(of.names), "games": out, "reading": said, "next": NEXT[said], "restart": restart([feeds[n] for n in sides[KEPT]], of.scale.start // len(of.names)),
        "stops": seen, "stops_missing": unseen, "sides": sides_of, "not_compared": {n: not_compared(n, rows, of.scale.ends[0]) for n, x in sides_of.items() if x is None},
        "paused": {n: [r["iteration"] * settings.PER // len(of.names) for r in progress.read_jsonl(os.path.join(of.run_dir(n), "resumes.jsonl"))[1:]] for n in of.runs},
    }


def told(found):
    """[a line] of what `read_folders` found."""
    m, two = lambda f: "%gM" % round(f / M, 2), lambda xs: " and ".join("%.2f" % x for x in xs)  # noqa: E731
    out = ["At %s frames of each game, after %s alone: %s. %s" % (" and ".join(map(m, found["marks"])), m(found["alone"]), found["reading"].upper(), found["next"])]
    if not found["full"]:
        out.append("The training ended early, so \"stays\" can't be read, whatever the games say.")
    for g, x in found["games"].items():
        a = x["agents"]
        out.append("%s: %s. Ships lost a minute %s let go, %s kept: %.2f times. %s in %s of 100 games let go, %s kept.%s" % (
            g.capitalize(), x["reading"], two([s for s, _ in a[LET_GO]]), two([s for s, _ in a[KEPT]]), x["ratio"], "At the first mini-boss" if g == "gunhed" else "Past stage 1", *(" and ".join("%g" % n for _, n in a[side]) for side in (LET_GO, KEPT)), " Letting go is better, a hint at most." if x["better"] else ""))
    for g, x in found["restart"].items():
        out.append("The restart, %s: %s." % (g.capitalize(), "a log is too short to say" if x["as_before"] is None else "%s ships a minute before, %s after: %s" % (two(x["before"]), two(x["after"]), "it goes on as before" if x["as_before"] else "IT DOESN'T GO ON AS BEFORE, so \"stays\" would mean as good as agents that a restart has changed")))
    for n, x in found["sides"].items():
        out.append("%s and the side that was let go, where the pulls are equal: %s." % (n, "not compared, as " + found["not_compared"][n] if x is None else "every number is the same" if x["same"] else "NOT the same"))
    for x in found["stops"]:
        out.append("The early look at %s frames of both games: %s: %s." % (x["mark"], "both stopped" if x["stop"] else "they went on", x["why"]))
    if found["stops_missing"]:
        out.append("THE EARLY LOOKS AT %s WERE DUE, AND THEIR FILES AREN'T HERE: copy the folder \"stop\" from the PC." % " AND ".join(found["stops_missing"]))
    return out + ["%s was paused or cut off at %s frames of each game." % (n, ", ".join(map(m, at))) for n, at in found["paused"].items() if at]

"""This plan's marks (plan.md, "Success criteria"), as fixed there and written before anything trained: each game against the two-game pair and against the agents that learned it alone, the whole answer, the distance to
the teachers and the slope beside it, and the row of "What we do next" that fits. `--stage read` writes them. They advise; Zoey decides. Standard library only."""

from __future__ import annotations

import os

from . import progress, settings, shared

M = 1_000_000
OLD, NEW = ("gunbird", "gunhed"), "batsugunsp"
SLACK = 1e-9
HELD = {"gunbird": 1.58, "gunhed": 1.19}
"""Mark 1: the pair's mean at most, and "learned" too."""
COSTS = {"gunbird": (1.61, 1.50), "gunhed": (1.22, 1.07)}
"""The third game costs this one something: the pair's mean at least the first, and both agents over the second."""
LEARNED = {"gunbird": (1.66, 1.90, None), "gunhed": (1.23, 1.43, ("reached_mini", 25)), "batsugunsp": (2.30, 2.48, ("past_stage1", 14))}
"""Mark 2: the pair's mean at most the first, both agents under the second, and what they must reach in so many of 100 games, a mean of both."""
NOT_LEARNED = {"gunbird": 1.86, "gunhed": 1.38, "batsugunsp": 2.38}
"""The pair's mean at least."""
NO, PRICE, YES, UNCLEAR = "no", "yes, at a price", "yes", "unclear"
FAR = {"gunbird": (0.30, 0.32), "gunhed": (0.30, 0.30), "batsugunsp": (0.40, 0.40)}
"""The distance to the teacher as a share of what even buttons would have, for each agent: far if both have at least so much."""
LAST = M
"""Over the last so many frames of each game."""
FALLING, BEFORE, AFTER = 0.05, (12 * M, 16 * M), (16 * M, 20 * M)
"""Still falling: both agents lose at least so much less in training over the second stretch of a game than over the first."""
GAMES = 100
OVER = ("done", "stopped (hours)")
"""What the scheduler's status says once a training is over: at its end or by the plan's early stop, or by the time limit."""
ROWS = {
    1: "Look at that game's distance and videos. No training.",
    2: "On to 40M frames of each game from the saved state, 6.8 hours.",
    3: "As row 4, with its teachers' level shown beside it.",
    4: "First a change that costs no hours more: values scaled for each game, or a learning rate half as high again. If those don't help, a talk about the architecture.",
    5: "Look at where the choices differ.",
    6: "See where ships are lost. If at places that practice rarely reaches, practice from many starting points. Else longer training.",
}
NAMES = {"gunbird": "Gunbird", "gunhed": "Gunhed", "batsugunsp": "Batsugun"}


def mean(xs):
    return sum(xs) / len(xs)


def of_game(game, ships, reached):
    """One game's marks. ``ships``: each agent's ships lost a minute; ``reached``: in how many of 100 games it gets as far as `LEARNED` asks (None where it asks nothing)."""
    if len(ships) != 2 or None in ships:
        raise ValueError("two agents are needed")
    most, each, far = LEARNED[game]
    lost = mean(ships)
    learned = lost <= most + SLACK and max(ships) < each - SLACK and (far is None or mean(reached) >= far[1] - SLACK)
    out = {"mean": lost, "learned": learned, "not_learned": lost >= NOT_LEARNED[game] - SLACK}
    if game in OLD:
        level, over = COSTS[game]
        out.update(held=learned and lost <= HELD[game] + SLACK, costs=lost >= level - SLACK and min(ships) > over + SLACK)
    return out


def whole(games):
    """The whole answer; the first line that fits counts. ``games``: {game: `of_game`'s} of all three."""
    if any(x["not_learned"] for x in games.values()):
        return NO
    if all(x["learned"] for x in games.values()) and any(games[g]["costs"] for g in OLD):
        return PRICE
    return YES if all(games[g]["held"] for g in OLD) and games[NEW]["learned"] else UNCLEAR


def row(answer, games, falling, far, stopped=False):
    """The number of the plan's row that fits, the first one. ``falling``, ``far``: {game: bool}."""
    if stopped:
        return 1
    missed = [g for g, x in games.items() if not x["learned"] or g in OLD and not x["held"]]
    if any(falling[g] for g in missed):
        return 2
    if answer != YES:
        return 3 if all(games[g]["held"] for g in OLD) and not games[NEW]["learned"] else 4
    return 5 if any(far.values()) else 6


def lost(feed, game, after, to):
    """Ships lost a minute in the training's own games of ``game``, over the whole lines of a feed that lie between two of the game's own frames; None unless they reach over nine tenths of it."""
    rows = progress.of_game(feed, game)
    line = rows[1]["frames"] - rows[0]["frames"] if len(rows) > 1 else 0
    mine = [r for r in rows if after <= r["frames"] - line and r["frames"] <= to]
    add = lambda what: sum(r["counted"].get(what + p, 0) for r in mine for p in shared.PARTS)  # noqa: E731
    return add("ships_") / (add("frames_") / shared.FPS[game] / 60) if len(mine) * line >= 0.9 * (to - after) and add("frames_") else None


def slope(feeds, game):
    """{"before", "after": each agent's ships lost a minute in training over the two stretches, "falling"}: None where a log is too short."""
    before, after = ([lost(f, game, *span) for f in feeds] for span in (BEFORE, AFTER))
    return {"before": before, "after": after, "falling": None if None in before + after else all(b <= (1 - FALLING) * a + SLACK for a, b in zip(before, after))}


def share(feed, game, to):
    """The distance to the teacher over the last `LAST` frames of ``game`` up to ``to``, as a share of what even buttons would have there; None unless whole log lines cover seven tenths of them: a line is 204,800 frames of a game, so four fit, 82%."""
    rows = progress.of_game(feed, game)
    line = rows[1]["frames"] - rows[0]["frames"] if len(rows) > 1 else 0
    mine = [r for r in rows if to - LAST <= r["frames"] - line and r["frames"] <= to and r.get("pull_even")]
    return mean([r["pull_distance"] for r in mine]) / mean([r["pull_even"] for r in mine]) if mine and len(mine) * line >= 0.7 * LAST else None


def last_marks(status, scale):
    """The marks, in frames, of the networks that count and that both runs have passed, by the frames in the training's own status: never by which files have come. None while the training isn't over, or while the status contradicts itself."""
    rows = {r["run"]: r for r in status.get("runs") or []}
    if status.get("stage") not in OVER or set(rows) != set(scale.names):
        return None
    if status["stage"] == OVER[0] and not all(r["done"] or r["halted"] for r in rows.values()):
        return None
    return tuple(m for m in scale.tests if all(m <= (r["frames"] or 0) for r in rows.values()))


def whole_file(rd, mark):
    """Whether the network of ``mark`` is in the run's folder ``rd``, note and file, with the SHA-256 that the trainer wrote down."""
    from . import context

    side = context.sidecar(rd, mark)
    path = side and os.path.join(rd, "snapshots", side["file"])
    return bool(side and os.path.exists(path) and progress.sha256(path) == side.get("sha256"))


def due(of):
    """`last_marks` of the copied state folder, once their networks are there, whole, of both runs. ``of``: its context. A network that hasn't come is no early end: this stops with its name instead."""
    status = progress.read_json(of.path("status.json"))
    marks = last_marks(status, of.scale)
    if marks is None:
        raise SystemExit("the training isn't over (%s): which networks are the last isn't known yet" % status.get("stage"))
    if not marks:
        raise SystemExit("the training ended before its first test games were due")
    lack = ["%s-%s" % (n, settings.mark_name(m)) for m in marks for n in of.runs if not whole_file(of.run_dir(n), settings.mark_name(m))]
    if lack:
        raise SystemExit("WAITING, nothing is played or read: the training passed these networks, and they aren't here or aren't whole: %s. Copy again, then start this again" % ", ".join(lack))
    return marks


def read_folders(games, trained):
    """All readings, from the folder of `--stage games` and the copied state folder of the training."""
    from . import context

    of = context.Context({"scale": "full", "state": trained, "spec": dict(game=settings.GAMES[0], protocol=settings.PROTOCOL), "games": list(settings.GAMES)})
    marks, last = due(of), of.scale.tests[1:]
    path = of.path("stop", "%s-%s.json" % (settings.FOUR.name, settings.mark_name(of.scale.stops[0])))
    looked = progress.read_json(path) if os.path.exists(path) else None
    if looked is None and of.scale.stops[0] in marks:
        raise SystemExit("WAITING: the early look was due, and its file isn't here: copy the folder \"stop\" from the PC")
    feeds = [progress.read_jsonl(os.path.join(of.run_dir(n), "feed.jsonl")) for n in of.runs]
    stopped, ended = bool(looked and looked["stop"]), set(last) <= set(marks)
    count = last if ended else marks[-1:]
    out = {}
    for game in of.names:
        def agent(run, game=game):
            sets = []
            for m in map(settings.mark_name, count):
                s, note = progress.read_json(os.path.join(games, game, "measured", "%s-%s.json" % (run, m))), context.sidecar(of.run_dir(run), m)
                if (s["games"], s["game"], s["run"], s["snapshot_id"]) != (GAMES, game, run, note["snapshot_id"]):
                    raise ValueError("not %d games of %s of this network: %s at %s" % (GAMES, game, run, m))
                sets.append(s)
            return sets

        sets, far = [agent(r) for r in of.runs], LEARNED[game][2]
        ships = [mean([s[shared.OF[game]] for s in x]) for x in sets]
        shares = [share(f, game, count[-1] // len(of.names)) for f in feeds]
        out[game] = {
            "ships": ships, "reached": far and [mean([s[far[0]] for s in x]) for x in sets], "share": shares, "slope": slope(feeds, game),
            "far": None if None in shares else all(x >= most - SLACK for x, most in zip(shares, FAR[game])),
        }
        if ended:
            out[game].update(of_game(game, ships, out[game]["reached"]))
    found = {"marks": [m / len(of.names) for m in count], "ended": ended, "stopped": stopped, "look": looked, "games": out, "answer": whole(out) if ended else None, "row": None}
    unknown = [g for g, x in out.items() if x["far"] is None or x["slope"]["falling"] is None]
    if stopped or ended and not unknown:
        found["row"] = row(found["answer"], out, {g: x["slope"]["falling"] for g, x in out.items()}, {g: x["far"] for g, x in out.items()}, stopped)
    found["paused"] = {n: [r["iteration"] * settings.GAME for r in progress.read_jsonl(os.path.join(of.run_dir(n), "resumes.jsonl"))] if os.path.exists(os.path.join(of.run_dir(n), "resumes.jsonl")) else [] for n in of.runs}
    return found


def told(found):
    """[a line] of what `read_folders` found."""
    m, two = lambda f: "%gM" % round(f / M, 2), lambda xs: " and ".join("?" if x is None else "%.2f" % x for x in xs)  # noqa: E731
    at = "at %s frames of each game" % ", ".join(map(m, found["marks"]))
    if found["stopped"]:
        head = "NO, NOT BY 10M FRAMES: both runs were stopped for %s." % " and ".join(NAMES[g] for g in found["look"]["bad"])
    elif not found["ended"]:
        head = "NO ANSWER: the training ended early, so the plan's marks can't be read; the numbers are those %s." % at
    else:
        head = "%s, %s." % (found["answer"].upper(), at)
        cost = [NAMES[g] for g in OLD if found["games"][g]["costs"]]
        head += " The third game costs %s something." % " and ".join(cost) if cost else ""
        head += " Not learned: %s." % " and ".join(NAMES[g] for g, x in found["games"].items() if x["not_learned"]) if found["answer"] == NO else ""
    out = [head + (" Row %d: %s" % (found["row"], ROWS[found["row"]]) if found["row"] else " No row: a log is too short for the slope or the distance.")]
    for g, x in found["games"].items():
        words = [w for k, w in (("held", "held"), ("costs", "it costs"), ("learned", "learned"), ("not_learned", "not learned")) if x.get(k)] or (["between the marks"] if found["ended"] else ["no mark"])
        far = LEARNED[g][2]
        out.append("%s: %s. Ships lost a minute %s%s. Distance to the teacher %s of even buttons'%s. In training %s ships a minute from 12M to 16M, %s from 16M to 20M%s." % (
            NAMES[g], ", ".join(words), two(x["ships"]), "; %s in %s of 100 games" % ({"reached_mini": "at the first mini-boss", "past_stage1": "past stage 1"}[far[0]], " and ".join("%g" % round(n, 1) for n in x["reached"])) if far else "",
            two(x["share"]), ", far" if x["far"] else "", two(x["slope"]["before"]), two(x["slope"]["after"]), ": still falling" if x["slope"]["falling"] else ""))
    if found["look"]:
        out.append("The early look: %s: %s." % ("both stopped" if found["stopped"] else "they went on", found["look"]["why"]))
    return out + ["%s was paused or cut off at %s frames of each game." % (n, ", ".join(map(m, at))) for n, at in found["paused"].items() if at]

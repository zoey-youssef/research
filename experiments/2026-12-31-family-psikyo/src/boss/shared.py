"""This experiment's reading (plan.md, "Success criteria"): whether the agents at 80M frames teach Batsugun in the three-game run, by the ships that they lose a minute in their test games. The early stop is
2026-12-28-batsugun-alone's; nothing in this training asks for it. Standard library only."""

from __future__ import annotations

import os

from . import progress, settings

M = 1_000_000
STEP = 2 * M
FPS = {"batsugunsp": 59.63}
"""Pictures a second, as `scoring.game` has them."""
PARTS = ("before", "at", "after")
AT, END = 20 * M, 80 * M
"""The end of the stretch of the training logs that the early stop reads, and the frames at which the reading is made."""
BASE = {"batsugunsp": 2.75}
"""{game: the ships lost a minute by the best blind ship or random play, whichever is lower}, over the test games' starts."""
MARK = {"batsugunsp": 2.11}
"""{game: the mean of both agents' ships lost a minute in their test games at 40M frames}: under it, unrounded, the agents at `END` teach. From the plan of 2026-12-29-three-games."""
WAS = {"batsugunsp": (2.18, 2.04)}
"""{game: each agent's at 40M frames}, for the words."""
STOP = {"batsugunsp": 2.80}
"""{game: the pair stops at `AT` when both agents still lose more ships a minute than so many in training}. Higher than the marks, as agents go on improving after `AT` (plan.md, "Early stop")."""
LATER, EARLIER = "the 80M agents teach", "the 40M agents teach"
REFS = {"batsugunsp": {
    "random": {"ships": 3.65, "return": 36.3, "score": 25_303, "distance": 2931},
    "blind": {"ships": 2.75, "return": 43.1, "score": 30_058, "distance": 3658},
}}
"""Means a game, and ships lost a minute, of random play that holds the shot, and of the best blind ship: 100 games each, on the test games' starts. Lines in the graphs."""
SLACK = 1e-9


def both(ships):
    if len(ships) != 2 or any(s is None for s in ships):
        raise ValueError("two agents are needed")
    return ships


def over(mark, ships):
    """Whether both agents lose more ships a minute than ``mark``."""
    return all(s > mark + SLACK for s in both(ships))


def reading(game, ships):
    """The plan's reading of the test games at `END`. ``ships``: both agents' ships lost a minute."""
    return LATER if sum(both(ships)) / 2 < MARK[game] else EARLIER


def stretches(feed, fps, step=STEP):
    """[{"to": the frames at its end, "ships": lost a minute of play, "return": a game's, "games"}] of the whole stretches, with every line, of a run's feed.jsonl of one game (`progress.of_game`)."""
    gaps = [b["frames"] - a["frames"] for a, b in zip(feed, feed[1:])]
    out, line, there = [], max(set(gaps), key=gaps.count) if gaps else 0, {r["frames"] for r in feed}
    for k in range(1, (feed[-1]["frames"] + line) // step + 1 if line else 1):
        rows = [r for r in feed if (k - 1) * step < r["frames"] <= k * step]
        if not there.issuperset(range(((k - 1) * step // line + 1) * line, k * step + 1, line)):  # a line is missing
            continue
        add = lambda what, rows=rows: sum(r["counted"].get(what + p, 0) for r in rows for p in PARTS)  # noqa: E731
        n, frames = sum(r["games"]["games"] for r in rows), add("frames_")
        if frames:
            out.append({"to": k * step, "ships": add("ships_") / (frames / fps / 60), "return": sum(r["games"]["return"] for r in rows) / n if n else None, "games": n})
    return out


def levels(game, feeds, at):
    """[each agent's ships lost a minute in the stretch that ends at ``at``], None for one whose log isn't whole there."""
    return [next((s["ships"] for s in stretches(progress.of_game(f, game), FPS[game], STEP) if s["to"] == at), None) for f in feeds]


def stops(game, feeds):
    """The early stop, from both agents' training logs: None before both are whole up to `AT`, else {"stop", "why"}."""
    found = levels(game, feeds, AT)
    if None in found:
        return None
    return {"stop": over(STOP[game], found), "why": "from %s to %s frames the agents lost %.2f and %.2f ships a minute in training; both over %.2f is the mark" % (*(settings.mark_name(x) for x in (AT - STEP, AT)), *found, STOP[game])}


class Swapped(ValueError):
    """Files of another pair or game than the reading is about."""


def same_pair(path, game):
    """Raises `Swapped` unless the training's status file at ``path`` is of this experiment's pair, which learns ``game``."""
    got = progress.read_json(path) if os.path.exists(path) else {}
    if got.get("pair") != settings.PAIR or got.get("games") != [game]:
        raise Swapped("the training in %s is of pair %s, %s, not of %s, which learns %s" % (os.path.basename(os.path.dirname(path)), got.get("pair"), got.get("games"), settings.PAIR, game))


def settle(ctx, of, found, fresh):
    """Writes ``read/<arm>-<mark>.json`` for each test mark at which both agents' games are there; only the one at `END` has a reading. ``found``: {(run, mark): summary}.
    Returns {a mark that waits: why}. Raises `Swapped` for files of another pair."""
    game = ctx.spec.game
    if game not in BASE:  # the smoke's
        return {}
    same_pair(of.path("status.json"), game)
    late = {}
    for arm in dict.fromkeys(a for a, _ in ctx.scale.runs):
        runs = [settings.run_name(a, s) for a, s in ctx.scale.runs if a == arm]
        for at in ctx.scale.tests:
            name = settings.mark_name(at)
            pair, path = [found.get((r, name)) for r in runs], ctx.path("read", "%s-%s.json" % (arm, name))
            if None in pair:
                continue
            if any(s["game"] != game for s in pair):
                raise Swapped("test games of %s among those of %s" % ([s["game"] for s in pair], game))
            of_what = [s["snapshot_id"] for s in pair]
            if not fresh(path, of_what):
                continue
            training = levels(game, [progress.read_jsonl(os.path.join(of.run_dir(r), "feed.jsonl")) for r in runs], at // STEP * STEP)  # the last whole stretch up to the mark
            if None in training:
                late[name] = "a training log isn't whole up to there"
                continue
            ships = [s["ships_per_min"] for s in pair]
            progress.write_json(path, {
                "arm": arm, "mark": name, "game": game, "own_frames": at, "of": of_what, "ships": ships, "training": training, "reading": reading(game, ships) if at == END else None,
                **{k: [s[k] for s in pair] for k in ("games", "stage1_ships_per_min", "reached_boss", "past_stage1", "score", "truncated")},
            })
    return late


def told(r):
    """A reading in words."""
    g, one = r["game"], lambda x: "none" if x is None else "%.2f" % x
    says = "by the plan's mark %s" % r["reading"] if r["reading"] else "no mark reads these; the reading comes at %s" % settings.mark_name(END)
    return "Batsugun after %.1fM frames: %s. Ships lost a minute in the test games %.2f and %.2f, a mean of %.3f (mark: under %.2f; at 40M frames %.2f and %.2f; the best blind ship %.2f), in the first stage alone %s and %s, in training %.2f and %.2f. Of %d games, %d and %d reached the first boss and %d and %d passed the stage. Two agents give a lead, not a finding." % (
        r["own_frames"] / M, says, *r["ships"], sum(r["ships"]) / 2, MARK[g], *WAS[g], BASE[g], *map(one, r["stage1_ships_per_min"]), *r["training"], r["games"][0], *r["reached_boss"], *r["past_stage1"])

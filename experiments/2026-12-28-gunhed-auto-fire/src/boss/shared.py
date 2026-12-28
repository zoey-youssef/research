"""This experiment's readings (plan.md, "Success criteria"), all from the ships that the agents lose a minute in their 100 normal test games: the marks after the last frame, the two lines that are told beside
them, and the early stop. They count however many agents there are (`settings.AGENTS`). Standard library only."""

from __future__ import annotations

import dataclasses
import os

from . import progress, settings

M = 1_000_000
FPS = {"gunbird": 59.29, "gunhed": 59.82}
"""Pictures a second, as `scoring.game` has them."""
STORED = {"10M": (1.5163, 1.4796), "20M": (1.4317, 1.4718), "40M": (1.2190, 1.1835)}
"""{mark: the ships a minute of the two agents that learned Gunhed alike but had to learn to fire}, seed 1 and 2, in their 100 normal test games."""
STORED_HELD = {"40M": (1.13, 1.09)}
"""The same agents with the shot held for them."""
STILL, RANDOM_HELD, STILL_MINI = 1.00, 1.85, 74
"""The ship that never moves and random play, both with the shot held: ships lost a minute; and the first one's games of 100 that reach the first mini-boss."""


@dataclasses.dataclass(frozen=True)
class Marks:
    """``mean``: whether the marks are for the agents' mean, or for every agent by itself. ``helps``: at most so many ships lost a minute; ``not_worth``: at least so many, both in the games after the last frame.
    ``stop_at``, ``stop_from``: the early stop, read on the first two agents after so many frames: they lose at least so many."""

    mean: bool
    helps: float
    not_worth: float
    stop_at: int
    stop_from: float


PLANS = {(4, 20 * M): Marks(True, 1.18, 1.34, 20 * M, 1.40), (2, 40 * M): Marks(False, 1.02, 1.09, 20 * M, 1.45)}
"""{(how many agents, the frames at which each ends): the plan's marks}. analysis/odds.py has their odds."""
BEATS = 0.85
"""Better than the ship that never moves: at most so many, by the same rule as ``helps``."""
STILL_UNDER, PLACES_OVER = 0.24, 24.0
"""An agent parks unless it takes under so large a share of its decisions without a direction, and its places spread by over so many points (`boss.parking`): second-game's marks."""
HELPS, NOT_WORTH, UNCLEAR, STOPPED = "helps", "not worth it", "unclear", "unclear, stopped"
SLACK = 1e-9


def enough(values):
    if len(values) < 2 or any(v is None for v in values):
        raise ValueError("two agents or more are needed, each with its number")


def most(ships, mark, mean):
    enough(ships)
    return (sum(ships) / len(ships) if mean else max(ships)) <= mark + SLACK


def least(ships, mark, mean):
    enough(ships)
    return (sum(ships) / len(ships) if mean else min(ships)) >= mark - SLACK


def reading(ships, marks):
    """The plan's reading of all agents' ships lost a minute after their last frame."""
    return HELPS if most(ships, marks.helps, marks.mean) else NOT_WORTH if least(ships, marks.not_worth, marks.mean) else UNCLEAR


def parks(parked):
    """``parked``: [(share of decisions without a direction, spread of the places)] of each agent. Whether any may be parking."""
    return any(still >= STILL_UNDER or places <= PLACES_OVER for still, places in parked)


def stops(ships, marks):
    """The early stop, from the first two agents': {"stop", "why"}."""
    return {"stop": least(ships, marks.stop_from, marks.mean), "why": "in the test games the first two agents lost %s ships a minute; %s at %.2f or more is the mark" % (listed(ships), "their mean" if marks.mean else "both", marks.stop_from)}


def listed(values, form="%.2f"):
    *most, last = [form % v for v in values]
    return ", ".join(most) + " and " + last if most else last


class Swapped(ValueError):
    """Files of another run, game or setting than the reading is about."""


def same_pair(path, game, pair=None):
    """Raises `Swapped` unless the training's status file at ``path`` is of the agents that the plan names: their game, how it fires, and what they began from. ``pair``: their name, if known."""
    from . import start

    got = progress.read_json(path) if os.path.exists(path) else {}
    want = next((p, {r: n.snapshot_id for r, n in x.nets.items()}, x.fire) for p, x in start.PAIRS.items() if x.learns == game)
    if (got.get("pair"), got.get("begun_from"), got.get("fire")) != want or got.get("games") != [game] or pair not in (None, want[0]):
        raise Swapped("the training in %s is of %s, %s, fire: %s, not of the agents that learn %s with the shot %s" % (os.path.basename(os.path.dirname(path)), got.get("pair"), got.get("games"), got.get("fire"), game, want[2]))


def plan(scale):
    """The `Marks` of a scale of the full run."""
    return PLANS[len(scale.runs), scale.ends_at]


def settle(ctx, of, found, fresh):
    """Writes ``read/<arm>-<mark>.json`` for each test mark at which all agents' games are there; and once the first two agents' are there at the early stop's, ``stop/<arm>.json`` and, when it stops,
    ``drops/<arm>.json``, which the chain takes to the PC. ``found``: {(run, mark): summary}. Raises `Swapped` for files of other agents, and for games in which the shot wasn't held all the time though it is the setting."""
    game, scale = ctx.spec.game, ctx.scale
    if game not in FPS:  # the smoke's
        return
    same_pair(of.path("status.json"), game)
    marks, (arm,), names = plan(scale), {a for a, _ in scale.runs}, [settings.run_name(*r) for r in scale.runs]
    for s in found.values():
        if s["game"] != game or s.get("fire") != ctx.spec.fire:
            raise Swapped("test games of %s, fire: %s, among those of %s with the shot %s" % (s["game"], s.get("fire"), game, ctx.spec.fire))
        if ctx.spec.fire == settings.HELD and s.get("with_shot") != 1:
            raise Swapped("%s at %s: the shot was held in %s of the decisions, not in all" % (s["run"], s["mark"], s.get("with_shot")))
    ships = lambda xs: [s["ships_per_min"] for s in xs]  # noqa: E731
    first, path = [found.get((r, settings.mark_name(marks.stop_at))) for r in names[:2]], ctx.path("stop", arm + ".json")
    if None not in first and fresh(path, [s["snapshot_id"] for s in first]):
        stop = {"arm": arm, "mark": settings.mark_name(marks.stop_at), "of": [s["snapshot_id"] for s in first], "ships": ships(first), **stops(ships(first), marks)}
        if stop["stop"]:  # first: a kill between the two files is made good at the next start
            progress.write_json(ctx.path("drops", arm + ".json"), {k: stop[k] for k in ("arm", "mark", "stop", "why")})
        progress.write_json(path, stop)
    stopped = (progress.read_json(path) if os.path.exists(path) else {}).get("stop", False)
    for at in scale.tests:
        mark = settings.mark_name(at)
        # A stopped run has no more than the first two agents' games there.
        here = [found.get((r, mark)) for r in (names[:2] if stopped and at == marks.stop_at else names)]
        ids, path = [s and s["snapshot_id"] for s in here], ctx.path("read", "%s-%s.json" % (arm, mark))
        if None in here or not fresh(path, ids):
            continue
        parked = [(s["parking"]["still"], s["parking"]["places"]) for s in here]
        progress.write_json(path, {
            "arm": arm, "mark": mark, "game": game, "own_frames": at, "of": ids, "ships": ships(here), "stored_ships": STORED.get(mark), "stored_held": STORED_HELD.get(mark),
            "reading": STOPPED if stopped and at == marks.stop_at else reading(ships(here), marks) if at == scale.ends_at else None, "beats_still": most(ships(here), BEATS, marks.mean),
            "parked": parked, "parks": parks(parked), "most_used": [s["parking"]["most_used"] for s in here], "reached_mini": [100 * s["reached_mini"] / s["games"] for s in here], "fired": [s["with_shot"] for s in here],
        })


def told(r):
    """A reading in words. The lines beside it are never left out."""
    text = "%s with the shot always held, after %s frames: %s. Ships lost a minute in the test games: %s; the agents that had to learn to fire %s%s." % (
        r["game"].capitalize(), r["mark"], r["reading"] or "no mark here", listed(r["ships"]), listed(r["stored_ships"]) if r["stored_ships"] else "have no games here", ", and with the shot held for them %s" % listed(r["stored_held"]) if r["stored_held"] else "")
    text += " %s, which has the same automatic fire and loses %.2f (the mark is %.2f)." % ("Better than the ship that never moves" if r["beats_still"] else "Not shown to be better than a ship that only shoots", STILL, BEATS)
    text += " Games of 100 that reach the first mini-boss: %s; the ship that never moves %d." % (listed(r["reached_mini"], "%.0f"), STILL_MINI)
    text += " Decisions without a direction: %s; places spread by %s points%s; share of the play in the most used place: %s." % (
        listed([100 * s for s, _ in r["parked"]], "%.0f%%"), listed([p for _, p in r["parked"]], "%.0f"), ": perhaps only by parking" if r["parks"] else "", listed([100 * x for x in r["most_used"]], "%.0f%%"))
    return text + " So few agents give a lead, not a finding."


def told_stop(r):
    return "The early stop, after the first two agents' %s frames: %s, because %s." % (r["mark"], "it stops here" if r["stop"] else "it goes on", r["why"])

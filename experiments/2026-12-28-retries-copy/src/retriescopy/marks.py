"""The plan's marks (plan.md, "Success criteria"). Pure, so `checks/check_marks.py` can try every rule."""

from __future__ import annotations

import math

SHIPS_BETTER, SHIPS_SAME, POINTS, GAIN = 0.8, 0.95, 0.9, 0.5
IMPROVE, HIDE, NO_USE, UNCLEAR, GO_ON = "retries improve the agent that made them", "they teach hiding", "no use for copying", "unclear", "a second round"
ROUNDS = 2

mean = lambda v: sum(v) / len(v)


def game(ships, points_times, agent, random, blind=None):
    """One game's reading. ``ships``: {side: [ships a minute over whole games, a number per round]}. ``points_times``: the retry side's points over the plain side's at the same places
    (`counting.same_places`). The rest: ships a minute."""
    if len(ships["retry"]) != len(ships["plain"]):
        raise ValueError("both sides need the same rounds")
    numbers = [*ships["retry"], *ships["plain"], points_times, agent, random, *([] if blind is None else [blind])]
    if not ships["retry"] or not all(x is not None and math.isfinite(x) and x >= 0 for x in numbers) or not agent or not min(ships["plain"]):
        raise ValueError("a number is missing: %s, points %s, agent %s, random %s, blind %s" % (ships, points_times, agent, random, blind))
    retry, plain = mean(ships["retry"]), mean(ships["plain"])
    return {
        "ships_times": retry / plain, "points_times": points_times, "apart": max(ships["retry"]) < min(ships["plain"]), "at_least_as_many": retry >= plain, "under_agent": retry < agent,
        "plain_gain": (random - plain) / (random - agent) if random > agent else 0.0, "has_blind": blind is not None, "blind_as_good": blind is not None and blind <= retry, "plain_over_agent": plain / agent, "rounds": len(ships["retry"]),
    }


def reading(games):
    """``games``: {name: `game`'s dict}, both games after the same rounds."""
    if set(games) != {"gunbird", "gunhed"} or not games["gunhed"]["has_blind"]:
        raise ValueError("the reading needs both games, and Gunhed's blind player: %s" % games)
    g = list(games.values())
    (rounds,) = {x["rounds"] for x in g}
    if rounds < ROUNDS and not all(x["at_least_as_many"] for x in g):
        return GO_ON
    if any(x["plain_gain"] < GAIN for x in g):  # a game that says nothing, before any other rule
        return UNCLEAR
    if all(x["ships_times"] <= SHIPS_BETTER and x["apart"] for x in g):
        if any(x["blind_as_good"] for x in g):
            return UNCLEAR
        if not all(x["points_times"] >= POINTS for x in g):
            return HIDE
        return IMPROVE if all(x["under_agent"] for x in g) else UNCLEAR
    if all(x["ships_times"] > SHIPS_SAME for x in g):
        return NO_USE
    return UNCLEAR

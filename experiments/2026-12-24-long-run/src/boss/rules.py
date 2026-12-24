"""plan.md, "Success criteria": whether an agent meets its bars, what the two agents come to together, and the check at 4M. On whole games."""

from __future__ import annotations

from . import settings

WORKS, UNSETTLED, NOT_SHOWN = "works", "not settled", "not shown"
MEANING = {
    WORKS: "Training on to 6M steps gets both agents further. Whether the time or the held learning rate did it takes a second run with the falling rate.",
    UNSETTLED: "Only one of the two agents gets further, which counts as not shown.",
    NOT_SHOWN: "Neither agent meets its bars: more steps of this kind don't show a gain by 6M. A true gain of about 6 points could still have been missed.",
}


def agent(name, *, reach, kills, stopped):
    """One starting agent's run against its bars, from counts of games: {"reach", "kills", "passes"}. ``stopped``: why the check at 4M ended it, or None."""
    out = {"reach": reach >= settings.LEAST_REACH[name], "kills": kills >= settings.LEAST_KILLS[name]}
    return {**out, "passes": out["reach"] and out["kills"] and not stopped}


def both(passes):
    """What the two runs come to."""
    return WORKS if len(passes) == 2 and all(passes) else UNSETTLED if any(passes) else NOT_SHOWN


def look(reached):
    """Why the second pair's run stops when its snapshot at 4M brought so many games to the last form, or None."""
    return "%d of its games at %s reached the last form, no more than %d" % (reached, settings.LOOK_AT, settings.LOOK_MOST) if reached <= settings.LOOK_MOST else None

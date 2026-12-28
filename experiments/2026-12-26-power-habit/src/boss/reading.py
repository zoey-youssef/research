"""The plan's marks (plan.md, "Success criteria"), on the summaries of the test games. Nothing here plays or stops anything: `boss.games` writes what `early` says, the chain takes it to the PC,
and the scheduler there stops the arm. Standard library only."""

from __future__ import annotations

LOW = 1750
"""Mean distance: both agents under it is bad play."""
STRONGER = 0.3
"""Shot levels above the better control."""
SHIPS = 1.10
"""At most so many times the controls' ships lost a minute in stage 1."""
LEVEL_LEAST, DISTANCE_LEAST = 1.18, 2021
"""What a pass needs whatever the controls did: the bars that the 4-frame controls give. Those of the 2-frame controls lie lower."""
PASS, COSTLY, PROMISING, NONE = "pass", "stronger, but worse play", "promising", "no pass"


def two(found, what):
    if len(found) != 2 or any(x is None for x in found):
        raise ValueError("two agents of %s are needed" % what)


def level(x):
    return x["strength"]["level_before"] or 0.0


def share(x):
    return x["strength"]["share_taken"] or 0.0


def early(arm, control):
    """At the first mark: {"stop": whether, "why"}. ``arm``, ``control``: the summaries of two agents each."""
    two(arm, "the arm")
    two(control, "the control")
    best, mine = max(map(level, control)), [level(x) for x in arm]
    if all(x["distance"] < LOW for x in arm):
        return {"stop": True, "why": "both agents' mean distance is under %d (%s)" % (LOW, " and ".join("%.0f" % x["distance"] for x in arm))}
    if max(mine) <= best:
        return {"stop": True, "why": "neither agent's mean shot level before the boss (%.2f and %.2f) is above the better control's (%.2f)" % (*mine, best)}
    return {"stop": False, "why": "an agent's mean shot level before the boss (%.2f and %.2f) is above the better control's (%.2f)" % (*mine, best)}


def late(arm, control):
    """At 40M frames and after: {"reading": `PASS`, `COSTLY`, `PROMISING` or `NONE`, "marks": {mark: whether it holds}}."""
    two(arm, "the arm")
    two(control, "the control")
    mean = lambda xs, k: sum(x[k] for x in xs) / 2  # noqa: E731
    marks = {
        "level": min(map(level, arm)) >= max(max(map(level, control)) + STRONGER, LEVEL_LEAST), "share": min(map(share, arm)) > max(map(share, control)),
        "ships": mean(arm, "stage1_ships_per_min") <= SHIPS * mean(control, "stage1_ships_per_min"), "distance": mean(arm, "distance") >= DISTANCE_LEAST,
        "control_distance": mean(arm, "distance") >= min(x["distance"] for x in control),
    }
    strong = marks["level"] and marks["share"]
    play = marks["ships"] and marks["control_distance"]
    above = min(map(level, arm)) > max(map(level, control))
    return {"reading": PASS if strong and play and marks["distance"] else PROMISING if above and play else COSTLY if strong else NONE, "marks": marks}

"""results.md's tables and results.json's metrics from `lives`."""

from __future__ import annotations

import numpy as np
from gthrun import results as RES

import lives as L

PLACES = {"boss": "First ship at the first boss (level 3 against 0, set 19 s after the boss enters; life counted up to 60 s)", "start": "From the game's first step (level 2 against 0; life counted up to the boss's entrance)"}


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s|" % "|".join("---" for _ in head)] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def r(x, lo_hi, d=1):
    return "%.*f (%.*f to %.*f)" % (d, x, d, lo_hi[0], d, lo_hi[1])


def metrics(got):
    out = {}
    for (agent, mark, place), g in got.items():
        name = "%s; %s; %s" % (agent, mark, place)
        for a, v in g["arms"].items():
            out["life[%s; %s]" % (name, a)] = RES.metric(v["mean"], "s", g["games"], (*v["range"], 0.95))
        out["drop[%s]" % name] = RES.metric(g["drop"], "s", g["games"], (*g["drop_range"], 0.95))
        for c in g["causes"].values():
            for a, s in c["shares"].items():
                out["share[%s; %s]" % (name, a)] = RES.metric(s["share"], "share of the drop", g["games"], (*s["range"], 0.95))
    return out


def plain(got):
    """`got` without the games, for results.json."""
    return {"; ".join(k): {x: v for x, v in g.items() if x != "data"} for k, g in got.items()}


def over_games(v):
    """(mean, range) of one number a game."""
    v = np.asarray(v, float)
    return float(np.nanmean(v)), L.spread(np.nanmean(v[L.again(len(v))], 1))


def sections(got):
    out = []
    lines = ["Each agent by itself. The share is the part of the shorter life that the arm gives back or brings about; 95% ranges over whole games.", ""]
    rows = []
    for (agent, mark, place), g in got.items():
        if mark != "80M":
            continue
        for c, v in g["causes"].items():
            rows.append([place, agent, c, "**%s**" % v["verdict"], "; ".join("%s: %s" % (a, r(s["share"], s["range"], 2)) for a, s in v["shares"].items()) or "-"])
    out.append(("The causes, by plan.md's marks", lines + table(["Place", "Agent", "Cause", "Verdict", "Share of the drop"], rows)))
    for place, what in PLACES.items():
        lines = [what + ".", ""]
        sets = {a: g for (a, mark, p), g in got.items() if mark == "80M" and p == place}
        arms = list(next(iter(sets.values()))["arms"])
        lines += table(["Arm", *("%s, %d games: mean s" % (a, g["games"]) for a, g in sets.items()), *("%s: median s" % a for a in sets), *("%s: ships lost" % a for a in sets)],
                       [[arm, *(r(g["arms"][arm]["mean"], g["arms"][arm]["range"]) for g in sets.values()), *("%.1f" % g["arms"][arm]["median"] for g in sets.values()), *("%.0f%%" % (100 * g["data"]["arms"][arm]["lost"].mean()) for g in sets.values())] for arm in arms])
        lines += [""] + ["- %s: the drop is %s s." % (a, r(g["drop"], g["drop_range"])) for a, g in sets.items()]
        out.append(("Lives, %s" % place, lines))
    rows = []
    for (agent, mark, place), g in got.items():
        if mark == "80M":
            for name, v in g["data"]["path"].items():
                rows.append([place, agent, name, *("%.*f" % (d, over_games(v[:, i])[0]) for i, d in ((0, 0), (1, 2), (2, 1), (3, 1)))])
    out.append(("One path, two levels", ["The weak game's buttons played again blindly for up to 20 s, with a ship that can't be hit, so that nothing the agent does matters. Means over games.", ""] + table(["Place", "Agent", "Shot", "New bullets", "Their speed, pixels a frame", "Bullets on screen", "Enemies on screen"], rows)))
    rows = [[place, agent, r(*over_games(100 * g["data"]["looks"][:, :, 0].mean(1))), r(*over_games(100 * g["data"]["looks"][:, :, 1].mean(1)))] for (agent, mark, place), g in got.items() if mark == "80M"]
    out.append(("Does the picture of a strong ship change the choices?", ["How far the chances of the agent's actions move, in points of % (0: not at all, 100: wholly other actions), 0.5 to 1 s after the change, with the same buttons and the same bullets.", ""] + table(["Place", "Agent", "Weak against strong, same moment", "Weak, two moments a decision apart"], rows)))
    rows = [[place, agent, mark, g["games"], r(g["arms"]["weak"]["mean"], g["arms"]["weak"]["range"]), r(g["arms"]["strong"]["mean"], g["arms"]["strong"]["range"]), r(g["drop"], g["drop_range"])] for (agent, mark, place), g in sorted(got.items(), key=lambda x: (x[0][2], x[0][0], int(x[0][1][:-1])))]
    out.append(("When in training does it begin?", ["Mean life in seconds. Each snapshot has its own games.", ""] + table(["Place", "Agent", "Snapshot", "Games", "Weak", "Strong", "Drop"], rows)))
    return out

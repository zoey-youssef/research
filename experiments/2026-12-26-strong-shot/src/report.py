"""results.md's tables and results.json's metrics from `lives`."""

from __future__ import annotations

import json
import os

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


def zoey(exp_dir):
    """Zoey's ships at the first boss by shot level, as Marion: {level: [ships lost, seconds]}, from the 2x2's committed summary."""
    with open(os.path.join(exp_dir, "..", "2026-12-12-gunbird-2x2", "powerups", "summary.json"), encoding="utf-8") as f:
        fight = json.load(f)["Zoey, stage 1, as Marion"]["fight"]
    return {n: [round(v[0] / 100), v[1] * L.STEP_S] for n in range(4) for v in [fight["all ship, level %d" % n]["hits per 100 steps"]["of"]]}


def reading(got, human):
    one, two = (got["four-seed%d" % n, "80M", "boss"] for n in (1, 2))
    first, second = (got["four-seed%d" % n, "80M", "start"] for n in (1, 2))
    life = lambda g, a: "%.0f s" % g["arms"][a]["mean"]
    both = lambda f: "%s / %s" % (f(one), f(two))
    share = lambda g, a: [s for c in g["causes"].values() for x, s in c["shares"].items() if x == a][0]
    gave = lambda a: both(lambda g: "%.0f%%" % (100 * share(g, a)["share"]))
    left = [share(g, L.REST) for g in (one, two)]
    ships = lambda g, a: "%.0f%%" % (100 * g["data"]["arms"][a]["lost"].mean())
    levels = second["after"]["levels"]["strong"]
    early = [g["after"]["lost before the moment"] for g in (one, two)]
    marks = [got["four-seed2", m, "boss"]["arms"] for m in ("20M", "40M", "80M")]
    rate = lambda ns: "%d ships in %.0f s" % (sum(human[n][0] for n in ns), sum(human[n][1] for n in ns))
    moved = [100 * g["data"]["looks"][:, :, 0].mean() for g in (one, two)]
    rows = [["Agent plays on with the weak shot", both(lambda g: life(g, "weak"))], ["It suddenly gets the strong shot", both(lambda g: life(g, "strong"))],
            ["Strong shot, but the bullets stay slow", both(lambda g: life(g, "strong, slow bullets"))], ["Strong shot, but it does only the weak damage", both(lambda g: life(g, "strong, weak's damage"))],
            ["Strong shot, slow bullets and weak damage (only the look is left)", both(lambda g: life(g, L.REST))]]
    causes = [
        ["A. More damage, so the boss changes form sooner", "**Yes for seed 2, open for seed 1** by the marks. A real part of it in both", "Undone alone it gives back %s of the lost time; done alone to the weak ship it costs %s" % (gave("strong, weak's damage"), gave("weak, strong's damage")), "**No** by the mark for seed 2, but a weak test"],
        ["B. The unfamiliar look", "**No**", "With only the look left, %s of the lost time is still missing (ranges %s)" % (gave(L.REST), " / ".join("%.0f to %.0f%%" % tuple(100 * x for x in s["range"]) for s in left)), "**Open**: no arm"],
        ["C. The suddenness", "**No**", "The ship with only the look left got it just as suddenly and lives on. The planned arm (strong from the boss's entrance) can't show it: %s of its ships were lost before the moment" % " / ".join("%d of %d" % tuple(e) for e in early), "Nothing is sudden there"],
        ["D. The game makes enemy bullets faster", "**Open for seed 1, no for seed 2** by the marks (\"no\" means less than half). A real part of it in both", "Undone alone it gives back %s; done alone to the weak ship it costs %s" % (gave("strong, slow bullets"), gave("weak, fast bullets")), "**Open**: only level 3 has it there, and no arm tests it"],
    ]
    tough = "strong, tougher enemies"
    out = ["**At the boss it is mainly the game that gets harder, not the unfamiliar look.** With a strong shot the boss is worn down faster and goes on to its harder forms sooner, and the game itself makes every enemy bullet 0.5 pixels a frame faster. Either one alone is enough to lose the ship much sooner, so undoing only one helps little. Undoing both gives nearly all the time back.", ""]
    out += table(["At the first boss", "Mean life of the ship, seed 1 / seed 2"], rows) + [""]
    out += table(["Possible cause", "At the boss", "Its number there, seed 1 / seed 2", "Before the boss"], causes) + [""]
    out += ["**Before the boss it stays open.** Seed 1 loses no more ships there with the strong shot (%s against %s). Seed 2 does: %s against %s. With tougher enemies it is still %s. With no fire at all the two shots differ little (%s against %s), so it seems to need the firing. The strong ship also collects power-ups and is at level 3 for %.0f%% of the time, where bullets are faster; %d of its %d lost ships were lost there. The other %d are still more than the weak game's %d, so faster bullets can hardly be all of it." % (ships(first, "strong"), ships(first, "weak"), ships(second, "strong"), ships(second, "weak"), ships(second, tough), ships(second, "strong, no fire"), ships(second, "weak, no fire"), 100 * levels["time"][3], levels["lost"][3], sum(levels["lost"]), sum(levels["lost"][:3]), int(second["data"]["arms"]["weak"]["lost"].sum())), ""]
    out += ["**In training (seed 2, boss):** with the weak shot the life goes from %s at 20M to %s at 40M and %s at 80M; with the strong one it stays at %s, %s and %s. The agent learned the weak fight and not the strong one. That fits too little practice with a strong shot at the boss, but this experiment doesn't show how much practice it had." % (*("%.0f s" % m["weak"]["mean"] for m in marks), *("%.0f s" % m["strong"]["mean"] for m in marks)), ""]
    out += ["**The look does change the choices** (the action chances move by %.0f and %.0f points of %%), but at the boss that costs less than half of the lost time in both agents, and probably little." % tuple(moved), ""]
    out += ["**Zoey's own ships at this boss, as Marion (a description, not a test):** levels 0 and 1: %s; levels 2 and 3: %s. She doesn't lose ships sooner with the strong shot, but the numbers are small and a ship that plays well also keeps its level." % (rate((0, 1)), rate((2, 3))), ""]
    out += ["**For the next training run:**", "", "- Log seconds played and ships lost by shot level (0, 1, 2, 3) and by place (before the boss, at it), and the level each ship was given.", "- Log how much of the practice at the boss is at level 2 or 3: too little would explain why only the weak fight was learned.", "- Vary the level at which ships start at the boss. If practice is what's missing, the life at level 3 should rise from the 9 to 10 s here.", "- Judge it with the same pairs as here. The strong fight is harder by itself, so equal lives at both levels are not the goal.", "- For seed 2 before the boss: compare level 2 held (no level 3) with level 0, and log what hits the ship."]
    return [("The answer", out)]


def after(got):
    """What was looked at after the games."""
    lines, rows = ["No marks; means with 95% ranges over whole games.", ""], []
    for (agent, mark, place), g in got.items():
        a = g["after"]
        if not a:
            continue
        lines.append("- %s, %s: with no fire the strong shot's ship lives %s s shorter." % (agent, place, r(*a["no fire, weak less strong"])))
        if place == "boss":
            lines.append("- %s, boss: weak lives %s s longer than the strong ship with both undone. Slowing the bullets adds %s s once the damage is undone; undoing the damage adds %s s once the bullets are slow." % (agent, r(*a["weak less both undone"]), r(*a["bullets undone too"]), r(*a["damage undone too"])))
        else:
            lines += ["- %s, start: lost ships a game more than weak, %s: %s." % (agent, k, r(*v, 2)) for k, v in a["ships"].items()]
        rows += [[place, agent, k, *("%.0f%%" % (100 * x) for x in v["time"]), " / ".join(map(str, v["lost"]))] for k, v in a["levels"].items()]
    return [("Looked at after the games", lines + ["", "The level as the ship went on (it collects power-ups, and level 3 runs out):", ""] + table(["Place", "Agent", "Arm", "Time at level 0", "1", "2", "3", "Ships lost at level 0 / 1 / 2 / 3"], rows))]

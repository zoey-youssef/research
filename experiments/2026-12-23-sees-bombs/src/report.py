"""results.md's tables and results.json's numbers, from `measure`'s."""

from __future__ import annotations

import numpy as np

import looks as L


def f(x, digits=2):
    return "%.*f" % (digits, x)


def ci(x, digits=2):
    return "%s (%s to %s)" % tuple(f(v, digits) for v in x)


def pct(x):
    return "%.0f%% (%.0f to %.0f)" % tuple(100 * v for v in x)


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|" + "---|" * len(head)] + ["| %s |" % " | ".join(map(str, r)) for r in rows]


def sections(d, r):
    who, n = r["agents"], len(d["base"])
    A = ["%d states from %d groups; %s left out." % (n, len(np.unique(d["group"])), ", ".join("%d (%s)" % (v, k) for k, v in r["dropped"].items()) or "none"), ""]
    A += table(["Where", "States", "In danger", "0 bombs left", "1 ship left"], [[ph, int(w.sum()), int((w & d["danger"]).sum()), int((w & (d["n_bombs"] == 0)).sum()), int((w & (d["n_ships"] == 1)).sum())] for ph in ("way", "boss") for w in [d["phase"] == ph]])
    t = r["truth"]
    A += ["", "**What a bomb is worth.** In the %d states in danger (hit within 1.5 s when nothing is pressed), pressing the bomb with 0 left still gets the ship hit in %s, with 3 left in %s." % (t["n"], pct(t["bomb pressed, 0 left"]), pct(t["bomb pressed, 3 left"]))]
    B = ["The bomb action's chance per step. `ratio`: the mean chance with so many bombs shown over the mean with 3. `size`: the mean absolute change of the log-odds. A change counts from a ratio of 1.25 or a size of 0.22. In brackets the 95% intervals.", ""]
    B += table(["Agent", "Bomb action", "Value", "Chance with 3", "ratio 0", "ratio 1", "ratio 2", "size 0", "size 1", "size 2"], [
        ["`%s`" % a, "**%s**" % x["outcome"] + (" (%s)" % x["direction"] if x["outcome"] == "link" else ""), "**%s**" % x["value_outcome"], ci(x["p_full"], 3)] + [ci(x["bombs"][k]["ratio"]) for k in "012"] + [ci(x["bombs"][k]["size"]) for k in "012"]
        for a, x in who.items()])
    B += ["", "**The controls, through the same code** (size; the ship's move must be above 0.22 for a \"no link\" to count). The last column is how much more 0 against 3 bombs changes than the same pixels in the other corner.", ""]
    names = list(next(iter(who.values()))["controls"])
    B += table(["Agent"] + names + ["ratio, bullet", "icons over same size"], [["`%s`" % a] + [ci(x["controls"][c]["size"]) for c in names] + [ci(x["controls"]["bullet"]["ratio"]), ci(x["over_same_size"])] for a, x in who.items()])
    B += ["", "**The value estimate**, in standard deviations over the states (a change counts from 0.1): the mean shift and the size at 0 bombs against 3, and the size of the ship's move and of 1 ship shown against 3.", ""]
    B += table(["Agent", "shift, 0 bombs", "size, 0 bombs", "size, ship moved", "shift, 1 ship"], [["`%s`" % a, ci(x["bombs"]["0"]["value"]["shift"]), ci(x["bombs"]["0"]["value"]["size"]), ci(x["controls"]["ship moved"]["value"]["size"]), ci(x["ships"]["1"]["value"]["shift"])] for a, x in who.items()])
    B += ["", "**The parts**, 0 bombs against 3, with 99% intervals. \"outside\": some count's interval is outside the limits; \"inside\": all are inside.", ""]
    B += table(["Agent", "Part", "States", "Chance with 3", "ratio 0", "size 0", "Limits"], [["`%s`" % a, p, y["n"]] + ([ci(y["p_full"], 3), ci(y["bombs"]["0"]["ratio"]), ci(y["bombs"]["0"]["size"]), "outside" if y["large"] else "inside" if y["small"] else "open"] if "bombs" in y else ["too few"] * 4) for a, x in who.items() for p, y in x["parts"].items()])
    C = ["Read right by a linear read-out fitted on other groups. Chance is 25% for the bombs and 33% for the ships. `moved`: how far 0 bombs instead of 3 moves the numbers at that stage, against two states apart.", ""]
    C += table(["Agent", "Stage", "Bombs", "Ships", "moved", "Bombs are"], [["`%s`" % a, s, pct(y["bombs"]), pct(y["ships"]), "%.3f" % y["moved"], L.there(y["bombs"])] for a, x in r["read_outs"].items() for s, y in x.items()])
    C += ["", "**The reading** (plan.md, \"Where it is lost\").", ""] + table(["Agent", "Reading"], [["`%s`" % a, v] for a, v in r["readings"].items()])
    D = ["The share of the gradient in the icons' box, against its share of the picture's area, and the share of the other boxes of that size that get less.", ""]
    D += table(["Agent", "Output", "Share", "Times its area", "Boxes with less"], [["`%s`" % a, o, "%.2f%% (%.2f to %.2f)" % tuple(100 * v for v in y["share"]), "%.2f" % y["times_area"], "%.0f%%" % (100 * y["rank"])] for a, x in r["saliency"].items() for o, y in x.items()])
    E = ["Not in the plan: added after the first full run gave \"can't tell\" everywhere, to see why. They change no outcome above.", ""]
    keys = list(dict.fromkeys(k for x in who.values() for k in x["added"]["chance"]))
    E += ["**The bomb action's chance per step**, as the states are: 0.5 is what an untrained network gives, since half of its actions hold the bomb.", ""]
    E += table(["Agent", "5% to 95% of the states"] + keys, [["`%s`" % a, "%.2f to %.2f" % (x["added"]["quantiles"][0], x["added"]["quantiles"][4])] + [ci(x["added"]["chance"][k]) if k in x["added"]["chance"] else "" for k in keys] for a, x in who.items()])
    E += ["", "**How large the effects are.** `spread`: the standard deviation of the bomb action's log-odds over the states. `evenness`: 1 is every action equally likely. `actions changed`: the share of the whole action distribution that moves. The last column is what the plan's limits say of the icons if the positive control had passed.", ""]
    E += table(["Agent", "spread", "evenness", "evenness of the bomb alone", "actions changed: 0 bombs", "ship moved", "one step earlier", "value: icons over same size", "Without the control's gate"], [["`%s`" % a, f(x["added"]["spread"]), f(x["added"]["evenness"]), f(x["added"]["bomb_entropy"]), ci(x["bombs"]["0"]["all"]), ci(x["controls"]["ship moved"]["all"]), ci(x["controls"]["one step earlier"]["all"]), ci(x["added"]["value_over_same_size"]), L.without_gate(list(x["bombs"].values()))] for a, x in who.items()])
    return [("States", A), ("Look 1: change it and see", B), ("Look 2: is it still in there", C), ("Look 3: saliency", D), ("Added after the first run", E), ("Added: how the button is used", used(r["usage"]))]


def used(u):
    s, both = lambda x: "none" if x is None else f(x, 1), lambda x: "none" if x is None else "%.0f, %.0f" % tuple(x)  # noqa: E731
    L_ = ["Also not in the plan, and looked at afterwards: from stored games and training logs, with no new play. A step is 1/15 s. The agents' games start near the boss.", ""]
    L_ += ["`usable`: of the steps with a ship under control, those with a bomb left and none going off. The game's own delay isn't known exactly: no two bombs of a ship came closer than %s steps, and that is taken as the time one goes off. It is often longer, so `usable` and `wait` are upper bounds. `wait`: steps from a bomb becoming usable to its drop. `by chance`: the same from the player's own presses at random other moments." % u["lockout"], ""]
    L_ += table(["Player", "Games", "Button down", "usable", "Bombs dropped", "wait: median, 90%", "wait: mean", "by chance: median, 90%", "by chance: mean", "Kept a second or more", "Usable and not dropped"], [["`%s`" % w if w != "Zoey" else w, x["games"], "%.1f%%" % (100 * x["press"]), "%.0f%%" % (100 * x["usable"]), x["dropped"], both(x["wait"]), s(x["wait_mean"]), both(x["chance"]), s(x["chance_mean"]), "none" if x["over_1s"] is None else "%.0f%%" % (100 * x["over_1s"]), x["kept"]] for w, x in u["players"].items()])
    L_ += ["", "\"Kept a second or more\" is of the bombs that were dropped; the last column counts the times a usable bomb was lost with the ship or left at the end.", "", "**In the boss practice**, the share of actions that hold the bomb, from the training log.", ""]
    L_ += table(["Run", "First 10 updates"] + ["Fifth %d" % (i + 1) for i in range(5)], [["`%s`" % n, "%.0f%%" % (100 * x["first"])] + ["%.0f%%" % (100 * y) for y in x["parts"]] for n, x in u["training"].items()])
    L_ += ["", "**Before that**, in a run of 2026-12-12-gunbird-2x2 with the same network that began by imitating Zoey (not one of these agents' own runs; one recorded game each, so rough).", ""]
    L_ += table(list(u["early"]), [["%.0f%%" % (100 * x) for x in u["early"].values()]])
    L_ += ["", "**What the entropy bonus does to the button.** The bomb isn't an output of its own: the network picks one of 36 actions (9 directions, shot or not, bomb or not), and 18 of them hold the bomb. The bonus (weight 0.01) is on all 36 together and is largest when all are equally likely, where the bomb is held on half of the steps. Nothing else in the reward names the button."]
    return L_


def metrics(r, n, metric):
    out = {}
    put = lambda name, x, unit="1", level=0.95: out.__setitem__(name, metric(x[0], unit, n, (x[1], x[2], level)))  # noqa: E731
    for a, x in r["agents"].items():
        put("chance[%s]" % a, x["p_full"])
        for k in "012":
            put("ratio[%s,%s]" % (a, k), x["bombs"][k]["ratio"])
            put("size[%s,%s]" % (a, k), x["bombs"][k]["size"], "log-odds")
        put("control_ship[%s]" % a, x["controls"]["ship moved"]["size"], "log-odds")
        put("value_size[%s]" % a, x["bombs"]["0"]["value"]["size"], "standard deviations")
        for s, y in r["read_outs"][a].items():
            put("read_bombs[%s,%s]" % (a, s), y["bombs"], "share right")
    return out

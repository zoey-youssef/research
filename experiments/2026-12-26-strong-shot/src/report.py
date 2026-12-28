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


READ = {("boss", "A"): "the second share is a lower bound", ("boss", "B"): "**open**: shown in the weak fight only", ("boss", "C"): "**not shown**: the arm can't give another answer", ("boss", "D"): "a real part in both agents", ("start", "A"): "**open**: a weak test"}


def sections(got):
    out = []
    lines = ["Each agent by itself. The share is the part of the shorter life that the arm gives back or brings about; 95% ranges over whole games.", ""]
    rows = []
    for (agent, mark, place), g in got.items():
        if mark != "80M":
            continue
        for c, v in g["causes"].items():
            rows.append([place, agent, c, v["verdict"], "-" if v["verdict"] == L.NOTHING else READ[place, c[0]], "; ".join("%s: %s" % (a, r(s["share"], s["range"], 2)) for a, s in v["shares"].items()) or "-"])
    out.append(("The causes, by plan.md's marks", lines + table(["Place", "Agent", "Cause", "By the mark", "How to read it", "Share of the drop"], rows)))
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


def reading(got, human, looks, zero):
    one, two = (got["four-seed%d" % n, "80M", "boss"] for n in (1, 2))
    first, second = (got["four-seed%d" % n, "80M", "start"] for n in (1, 2))
    life = lambda g, a: "%.0f s" % g["arms"][a]["mean"]
    both = lambda f: "%s / %s" % (f(one), f(two))
    share = lambda g, a: [s for c in g["causes"].values() for x, s in c["shares"].items() if x == a][0]
    gave = lambda a: both(lambda g: "%.0f%%" % (100 * share(g, a)["share"]))
    ships = lambda g, a: "%.0f%%" % (100 * g["data"]["arms"][a]["lost"].mean())
    levels = second["after"]["levels"]["strong"]
    early = both(lambda g: "%d of %d" % tuple(g["after"]["lost before the moment"]))
    marks = [got["four-seed2", m, "boss"]["arms"] for m in ("20M", "40M", "80M")]
    rate = lambda ns: "%d ships in %.0f s" % (sum(human[n][0] for n in ns), sum(human[n][1] for n in ns))
    apart = both(lambda g: "%.1f s (%.1f to %.1f)" % (g["after"]["same damage and bullets, look apart"][0], *g["after"]["same damage and bullets, look apart"][1]))
    seen = lambda a, i: both(lambda g: "%.1f" % g["after"]["on screen"][a][i])
    had = lambda g: ", ".join("%d at level %d" % (v["games"], n) for n, v in g["after"]["level before the change"].items())
    five, earned = (one["after"]["level before the change"][n] for n in (0, 2))
    of = lambda v, a: "%.0f s (%.0f to %.0f)" % (v["arms"][a][0], *v["arms"][a][1])
    tough, mixed, slow = "strong, tougher enemies", "weak, strong's damage", "strong, slow bullets"
    rows = [["Shot set to weak (level 0)", both(lambda g: life(g, "weak"))], ["Shot set to strong (level 3)", both(lambda g: life(g, "strong"))],
            ["Strong shot, but the bullets stay slow", both(lambda g: life(g, slow))], ["Strong shot, but it does only the weak damage", both(lambda g: life(g, "strong, weak's damage"))],
            ["Strong shot, slow bullets and weak damage (only the look is left)", both(lambda g: life(g, L.REST))]]
    late = lambda f: " / ".join(f(v) for v in looks.values())
    rest = zero["causes"]["B"]["shares"][L.REST]
    causes = [
        ["A. More damage, so the boss changes form sooner", "**Yes for seed 2, open for seed 1** by the marks. A real part of it in both", "Undone alone it gives back %s of the lost time; done alone to the weak ship it costs at least %s (that arm brings only part of the harder fight)" % (gave("strong, weak's damage"), gave(mixed)), "**Open**: \"no\" by the mark, on mean life. Tougher enemies do bring seed 2's lost ships from %s to %s (weak: %s)" % (ships(second, "strong"), ships(second, tough), ships(second, "weak"))],
        ["B. The unfamiliar look", "**Open.** In the weak fight small over all games; in the harder fight the test made for it doesn't settle it", "In the weak fight %s of the lost time is still missing with only the look left; for seed 1 at level 0 it is %.0f%% (%.0f to %.0f), in only %d games. In the harder fight the strong look's life is %s shorter, which for seed 1 hangs on one game" % (gave(L.REST), *(100 * x for x in (rest["share"], *rest["range"])), zero["games"], late(lambda v: "%.0f%%" % (100 * v[L.MAIN]["costs"]["strong look"]["cost"]))), "**Open**: no arm"],
        ["C. The suddenness", "**Not shown** by the planned arm", "Its ships had the strong shot from the boss's entrance, and %s were lost before their time was counted, so \"no\" was nearly certain in advance. For seed 1 it isn't the only cause: see its earned shots below" % early, "Nothing is sudden there"],
        ["D. The game makes enemy bullets faster", "**Open for seed 1, no for seed 2** by the marks (\"no\" means less than half). A real part of it in both", "Undone alone it gives back %s; done alone to the weak ship it costs %s" % (gave(slow), gave("weak, fast bullets")), "**Open**: only level 3 has it there, and no arm tests it"],
    ]
    main = lambda arm: late(lambda v: "%.0f%% (%.0f to %.0f)" % tuple(100 * x for c in [v[L.MAIN]["costs"][arm]] for x in (c["cost"], *c["range"])))
    soon = late(lambda v: "%.0f%%" % (100 * v["after"][L.MAIN + ": weak look"])), late(lambda v: "%.0f%%" % (100 * v["after"][L.MAIN + ": strong look"]))
    out = ["**At the boss a strong shot makes the fight itself harder, and that costs the ship.** The boss is worn down faster and goes on to its harder forms sooner, and the game makes nearly every enemy bullet 0.5 pixels a frame faster. Either one alone costs much time, so undoing only one gives little back, except the damage for seed 2. Undoing both gives nearly all of it back. **Still open:** whether the strong ship's unfamiliar look makes the harder fight worse.", ""]
    out += table(["At the first boss", "Mean life of the first ship, seed 1 / seed 2"], rows) + ["", "Only the first ship was tested, not the second.", ""]
    out += table(["Possible cause", "At the boss", "Its number there, seed 1 / seed 2", "Before the boss"], causes) + [""]
    out += ["**Why the look is open.** Two arms have the strong damage and slow bullets and should differ only in the look: the weak ship among them lives %s longer. Either the look costs much in the harder fight, or the weak ship's fight never became as hard. The second is at least partly so: a boss part that should be gone keeps 1 health until a shot hits it, and 10 to 15 s after the change the weak ship there has %s enemies and %s bullets on screen, the strong one %s and %s. These two arms can't separate them." % (apart, seen(mixed, 1), seen(mixed, 0), seen(slow, 1), seen(slow, 0)), ""]
    a1 = looks["four-seed1"]["after"]
    named = lambda x: late(lambda v: "%.0f%%" % (100 * v["after"]["planted"][x]))
    span = lambda c: "%.0f%% (%.0f to %.0f)" % (100 * c["cost"], 100 * c["range"][0], 100 * c["range"][1])
    later = lambda arm: late(lambda v: span(v[L.SECOND]["costs"][arm]))
    out += ["**The look test doesn't settle it.** Both looks went on from the same moment in the harder fight, with one of the boss's first parts left, slow bullets and the boss's health held. The strong look's life was %s shorter. By the marks that is \"%s\" for seed 1 and \"%s\" for seed 2. **I read seed 1 as open too, against its mark.** The reasons were found after the games and have no mark:" % (main("strong look"), *(v[L.MAIN]["says"] for v in looks.values())), "",
            "- Seed 1's result hangs on one game. Without its largest difference (%.1f s) the cost is %s, below the mark; without the two largest it is %s. (Leaving out the games that show it most always lowers it, but one game of 35 shouldn't decide.)" % (a1["largest"], span(a1["without"][1]), span(a1["without"][2])),
            "- Its median game lasts %.1f s with the weak look and %.1f s with the strong one, and its three draws give costs of %s." % (*a1["medians"], ", ".join("%.0f%%" % (100 * x) for x in a1["draws"])),
            "- %s of the weak-looking and %s of the strong-looking ships are lost within 3 s, so a few long games decide the mean. The unhittable ship that led there may have left them in a bad place." % soon, "",
            "How blunt is it? With made-up costs put into the real weak-look lives, the mark names a cost of 45%% in %s of the tests, one of 30%% in %s, and none at all in %s. So it would mostly see a cost as large as the whole gap (43%% / 50%%) and misses one of 30%% about half the time. Seed 1's range still includes its whole gap. A caution: faster bullets, put in as a control because they clearly cost life in the weak fight, don't show clearly here (%s). They may cost less here, so that alone doesn't overturn the mark." % (named("0.45"), named("0.3"), named("0.0"), main("weak look, fast bullets")), "",
            "In the second form the strong look doesn't cost much by the mark (%s), but the control isn't seen there either (%s), so that isn't shown." % (later("strong look"), later("weak look, fast bullets")), ""]
    out += ["**The shot the ships had before the change.** Seed 1: %s. Seed 2: %s. So for most of seed 1's games \"weak\" took a stronger shot away, and in %d the \"strong\" ship was at level 2 already. In those %d, the stored test games, which went on at the level they had earned, last %s, against %s with the shot set to weak and %s with it set to strong (one play a game). In the first review's own replays, which aren't part of this run, they last 14.8 s (12.2 to 17.8). So an earned strong shot goes with a shorter life too. In seed 1's %d games at level 0: weak %s, strong %s, and both undone only %s, so there undoing both gave little back. %d new games at level 0 don't repeat that: weak %.0f s, strong %.0f s, both undone %.0f s. Of the lost time %.0f%% (%.0f to %.0f) is still missing, less than half but more than none. Ten games are few." % (had(one), had(two), earned["games"], earned["games"], of(earned, "the stored game, own level"), of(earned, "weak"), of(earned, "strong"), five["games"], of(five, "weak"), of(five, "strong"), of(five, L.REST), zero["games"], *(zero["arms"][a]["mean"] for a in ("weak", "strong", L.REST)), 100 * rest["share"], *(100 * x for x in rest["range"])), ""]
    out += ["**Before the boss it stays open.** Seed 1 loses no more ships there with the strong shot (%s against %s). Seed 2 does: %s against %s. With no fire at all the two shots differ little (%s against %s), so it seems to need the firing. The strong ship also collects power-ups and is at level 3 for %.0f%% of the time, where bullets are faster; %d of its %d lost ships were lost there. The other %d are still more than the weak game's %d, so faster bullets can hardly be all of it." % (ships(first, "strong"), ships(first, "weak"), ships(second, "strong"), ships(second, "weak"), ships(second, "strong, no fire"), ships(second, "weak, no fire"), 100 * levels["time"][3], levels["lost"][3], sum(levels["lost"]), sum(levels["lost"][:3]), int(second["data"]["arms"]["weak"]["lost"].sum())), ""]
    out += ["**In training (seed 2 only, boss):** with the weak shot the life goes from %s at 20M to %s at 40M and %s at 80M; with the strong one it stays at %s, %s and %s. It got better at the weak fight and not at the strong one. Seed 2 nearly always reaches the boss with a weak shot in these test games, which fits too little practice. Seed 1 often arrives at level 2 and does badly there all the same, so practice may not be the whole answer. How much practice either had in training was not measured." % (*("%.0f s" % m["weak"]["mean"] for m in marks), *("%.0f s" % m["strong"]["mean"] for m in marks)), ""]
    out += ["**What this doesn't say:** whether power-ups are worth taking. It is about one boss, the first ship and two agents, and about time, not points.", ""]
    out += ["**Zoey's own ships at this boss, as Marion (a description, not a test):** levels 0 and 1: %s; levels 2 and 3: %s. The numbers are small, and a ship that plays well also keeps its level." % (rate((0, 1)), rate((2, 3))), ""]
    out += ["**For the next training run:**", "", "- Log seconds played and ships lost by shot level (0, 1, 2, 3) and by place (before the boss, at it), and the level each ship was given.", "- Log how much of the practice at the boss is at level 2 or 3.", "- Vary the level at which ships start at the boss. If practice is what's missing, the life at level 3 should rise from the 9 to 10 s here.", "- Judge it with the same pairs as here. The strong fight is harder by itself, so equal lives at both levels are not the goal.", "- Don't plan on the look being harmless, or on the damage being about half: neither is shown.", "- For seed 2 before the boss: compare level 2 held (no level 3) with level 0, and log what hits the ship."]
    return [("The answer", out)]


def after(got):
    """What was looked at after the games."""
    lines, rows, before = ["No marks; means with 95% ranges over whole games.", ""], [], []
    for (agent, mark, place), g in got.items():
        a = g["after"]
        if not a:
            continue
        lines.append("- %s, %s: with no fire the strong shot's ship lives %s s shorter." % (agent, place, r(*a["no fire, weak less strong"])))
        if place == "boss":
            lines.append("- %s, boss: weak lives %s s longer than the strong ship with both undone. Slowing the bullets adds %s s once the damage is undone; undoing the damage adds %s s once the bullets are slow." % (agent, r(*a["weak less both undone"]), r(*a["bullets undone too"]), r(*a["damage undone too"])))
        else:
            lines += ["- %s, start: lost ships a game more than weak, %s: %s." % (agent, k, r(*v, 2)) for k, v in a["ships"].items()]
        for n, v in a.get("level before the change", {}).items():
            before += [[agent, n, v["games"], k, r(*x)] for k, x in v["arms"].items()]
        rows += [[place, agent, k, *("%.0f%%" % (100 * x) for x in v["time"]), " / ".join(map(str, v["lost"]))] for k, v in a["levels"].items()]
    return [("Looked at after the games", lines + ["", "The level as the ship went on (it collects power-ups, and level 3 runs out):", ""] + table(["Place", "Agent", "Arm", "Time at level 0", "1", "2", "3", "Ships lost at level 0 / 1 / 2 / 3"], rows) + ["", "At the boss, by the level the ship had just before the change. Few games in most rows. The stored games are one play each.", ""] + table(["Agent", "Level before", "Games", "Arm", "Mean s"], before))]


def look_metrics(looks, zero):
    out = {}
    for agent, v in looks.items():
        for when in (L.MAIN, L.SECOND):
            for arm, c in v[when]["costs"].items():
                out["cost[%s; %s; %s]" % (agent, when, arm)] = RES.metric(c["cost"], "share of the weak look's life", c["games"], (*c["range"], 0.95))
            for arm, (mean, ends) in v[when]["arms"].items():
                out["life[%s; %s; %s]" % (agent, when, arm)] = RES.metric(mean, "s", v[when]["costs"]["strong look"]["games"], (*ends, 0.95))
    for a, v in zero["arms"].items():
        out["life[four-seed1; new games at level 0; %s]" % a] = RES.metric(v["mean"], "s", zero["games"], (*v["range"], 0.95))
    return out


def look_section(looks, zero):
    pct = lambda c: "%.0f%% (%.0f to %.0f)" % (100 * c["cost"], 100 * c["range"][0], 100 * c["range"][1])
    rows = [[when, agent, v[when]["costs"]["strong look"]["games"], *(r(*v[when]["arms"][a]) for a in ("weak look", "strong look", "weak look, fast bullets")), pct(v[when]["costs"]["strong look"]), pct(v[when]["costs"]["weak look, fast bullets"]), "**%s**" % v[when]["says"]] for when in (L.MAIN, L.SECOND) for agent, v in looks.items()]
    lines = ["Two looks go on from the same moment in the harder fight, with slow bullets and the boss's health held (plan.md, \"The look test\", written after the results above and before these games). Lives are mean seconds.", ""]
    lines += table(["Moment", "Agent", "Games", "Weak look", "Strong look", "Weak look, fast bullets", "Cost of the strong look", "Cost of fast bullets (the control: clear in the weak fight)", "By the mark, the strong look"], rows)
    lines += ["", "Cause B at the boss by these marks: " + "; ".join("%s **%s**" % (a, v["B at the boss"]) for a, v in looks.items()) + ". Read as open for both: see \"The answer\".", ""]
    seen = [[when, agent, a, *("%.1f" % x for x in v["seen"]["%s: %s" % (when, a)])] for when in (L.MAIN, L.SECOND) for agent, v in looks.items() for a in ("weak look", "strong look")]
    lines += ["What each look met in its first 10 seconds, while it lived:", ""] + table(["Moment", "Agent", "Arm", "Bullets on screen", "Enemies", "Shot level"], seen) + ["", "Only the boss's parts have their health held. Small enemies still die from any hit, and the strong look has fewer enemies on screen in every row. So the damage isn't fully the same, as plan.md says it is. Clearing them can only help the strong look, so this could hide some of the look's cost."]
    lines += ["", "Looked at afterwards, no marks:", ""] + table(["Moment", "Agent", "Lost within 3 s: weak look", "strong look", "weak look, fast bullets"], [[when, agent, *("%.0f%%" % (100 * v["after"]["%s: %s" % (when, a)]) for a in ("weak look", "strong look", "weak look, fast bullets"))] for when in (L.MAIN, L.SECOND) for agent, v in looks.items()])
    b = zero["causes"]["B"]
    lines += ["", "**Seed 1 at level 0:** %d new games of 200 seeds came to the boss so. Mean life: %s. The drop is %s s; of it %s is still missing with damage and bullets undone: **%s** by cause B's mark." % (zero["games"], ", ".join("%s %s" % (a, r(v["mean"], v["range"])) for a, v in zero["arms"].items()), r(zero["drop"], zero["drop_range"]), "; ".join(r(s["share"], s["range"], 2) for s in b["shares"].values()) or "-", b["verdict"])]
    return [("The look test", lines)]

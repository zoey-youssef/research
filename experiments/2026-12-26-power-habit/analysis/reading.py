"""The readings by the plan's marks: results.json and results.md, from games.csv, pairs.csv and training.json here (made by collect.py). Standard library only.

    python3 analysis/reading.py

The readings are `boss.reading`'s, the functions that spoke them as the games were played. It stands outside `src/`, so the code that trained and played stays as reviewed.
Sentences with a conclusion in them hold for these numbers only, so each has an assert: whoever changes the numbers has to read the words again."""

import csv
import datetime
import json
import os
import random
import statistics as st
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
from boss import reading as R  # noqa: E402

FPS, SECOND, DRAWS, M = 59.29, 59.29 / 4, 4000, 1_000_000
COMMIT, GPU = "24f501e0", "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"
CONTROLS, LEVELS = ("four-seed1", "four-seed2"), ("levels4-seed1", "levels4-seed2")
NAMES = {"four": "control", "levels4": "levels", "points4": "points", "free4": "free-critic"}
RUNS = [a + "-seed%d" % s for a in NAMES for s in (1, 2)]
name = lambda run: "%s %s" % (NAMES[run.split("-")[0]], run[-1])  # noqa: E731


def load(file):
    with open(os.path.join(HERE, "analysis", file), encoding="utf-8") as f:
        return json.load(f)


def table(file):
    """{(run, mark): {seed: row}}."""
    out = {}
    with open(os.path.join(HERE, "analysis", file), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault((r["run"], r["mark"]), {})[int(r["seed"])] = {k: None if v == "" else float(v) for k, v in r.items() if k not in ("run", "mark", "seed")}
    return out


SEEDS = range(1000, 1100)
_rng = random.Random(0)
REDRAWN = [[_rng.choice(SEEDS) for _ in SEEDS] for _ in range(DRAWS)]
"""The seeds drawn anew, the same draws for every number: so a difference between two sets of games is taken seed by seed."""


def ranged(f):
    """(the value, 95% of the values over redrawn games)."""
    xs = sorted(f(d) for d in REDRAWN)
    return f(SEEDS), xs[int(0.025 * DRAWS)], xs[int(0.975 * DRAWS) - 1]


def share(rows, a, b, k=1.0):
    return lambda d: k * sum(rows[s][a] for s in d) / sum(rows[s][b] for s in d)


def mean(rows, k):
    return lambda d: st.mean(rows[s][k] for s in d)


row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
line = lambda n: "|" + "---|" * n  # noqa: E731
two, one, big = "{:.2f}".format, "{:.1f}".format, "{:,.0f}".format
span = lambda x, f=two: "%s (%s to %s)" % tuple(map(f, x))  # noqa: E731
signed = lambda x: "%+.2f" % x  # noqa: E731


class Numbers:
    def __init__(self):
        self.games, self.pairs, self.t = table("games.csv"), table("pairs.csv"), load("training.json")
        g, self.metrics = self.games, {}
        self.level = {k: ranged(share(v, "levels_before", "rows_before")) for k, v in g.items()}
        self.ships = {k: ranged(share(v, "ships_stage1", "frames_stage1", 60 * FPS)) for k, v in g.items()}
        self.distance = {k: ranged(mean(v, "distance")) for k, v in g.items()}
        self.taken = {k: ranged(share(v, "ps_taken", "ps_seen")) for k, v in g.items()}
        for k, v in g.items():  # against the games' own summaries, which the marks read
            s = self.t["measured"]["%s, %s" % k]
            for mine, theirs in ((self.level[k][0], s["strength"]["level_before"]), (self.ships[k][0], s["stage1_ships_per_min"]), (self.distance[k][0], s["distance"]), (self.taken[k][0], s["strength"]["share_taken"]), (sum(x["past_stage1"] for x in v.values()), s["past_stage1"])):
                if len(v) != 100 or s["truncated"] or abs(mine / theirs - 1 if theirs else mine) > 0.002:
                    raise SystemExit("%s, %s: the table and the games' own summary differ (%s, %s)" % (*k, mine, theirs))
        self.diff = {}
        for k, v in self.pairs.items():
            for what in ("reward", "critic_1s", "critic_5s", "first_ship_s"):
                xs = [x[what + "_2"] - x[what + "_0"] for x in v.values() if x[what + "_0"] is not None]
                got = self.diff.setdefault(k, {})[what] = (st.mean(xs), st.stdev(xs) / len(xs) ** 0.5, len(xs))
                if abs(got[0] - self.t["paired"]["%s, %s" % k][what]["difference"]) > 0.006:
                    raise SystemExit("%s, %s: the pairs and their own summary differ in %s" % (*k, what))

    def total(self, k, what):
        return sum(x[what] for x in self.games[k].values())

    def summary(self, run, mark):
        return self.t["measured"]["%s, %s" % (run, mark)]

    def read(self, arm, mark, how):
        return how(*([self.summary("%s-seed%d" % (a, s), mark) for s in (1, 2)] for a in (arm, "four")))


def note(n, key, value, unit, count, band=None):
    n.metrics[key] = {"value": round(value, 4), "unit": unit, "n": count, **({"ci": {"low": round(band[0], 4), "high": round(band[1], 4), "level": 0.95}} if band else {})}


def metrics(n):
    for (run, mark), v in n.games.items():
        k, key = (run, mark), "[%s, %s]" % (name(run), mark)
        for what, x, unit in (("shot_level_before_the_boss", n.level[k], "0 to 3"), ("power_ups_taken_before_the_boss", n.taken[k], "share"), ("ships_per_min_stage1", n.ships[k], "lost ships a minute of play in stage 1"), ("distance", n.distance[k], "mean place of a game's lost ships, frames of scrolling")):
            note(n, what + key, x[0], unit, 100, x[1:])
        note(n, "past_stage1" + key, n.total(k, "past_stage1"), "games", 100)
        note(n, "ps_picked_up_a_ship_before_the_boss" + key, n.total(k, "got_before") / n.total(k, "new_ships_before"), "power-ups a ship", int(n.total(k, "new_ships_before")))
        if k in n.pairs:
            s = n.summary(*k)
            for what, x in (("shot_level_at_the_bosss_entrance", s["strength"]["level_entrance"]), ("shot_level_at_the_boss", s["strength"]["level_at"])):
                note(n, what + key, x, "0 to 3", 100)
            note(n, "bombs" + key, s["bombs_per_game"], "a game", 100)
            for what, unit in (("reward", "discounted reward, level 2 less level 0"), ("critic_1s", "critic's estimate in the first second, level 2 less level 0"), ("critic_5s", "critic's estimate 3 to 5 s in, level 2 less level 0"), ("first_ship_s", "s that the first ship lasts, level 2 less level 0")):
                d, se, c = n.diff[k][what]
                note(n, "paired_%s%s" % (what, key), d, unit, c, (d - 1.96 * se, d + 1.96 * se))
    n.metrics.update({k: n.t["look"]["metrics"][k] for k in ("control_differences", "points_term_differences")})


def agents(n, runs, mark):
    """One table per mark: what the marks read, and beside it the shot at the boss, games past stage 1 and bombs."""
    L = [row("Agent", "Shot level before the boss", "As the boss comes", "At the boss", "Power-ups taken", "Ships lost a minute, stage 1", "Mean distance", "Past stage 1", "Bombs a game"), line(9)]
    for run in runs:
        k, s = (run, mark), n.summary(run, mark)
        L.append(row(name(run), "**%s** (%s to %s)" % tuple(map(two, n.level[k])), two(s["strength"]["level_entrance"]), two(s["strength"]["level_at"]), "%d of %d (%.0f%%)" % (n.total(k, "ps_taken"), n.total(k, "ps_seen"), 100 * n.taken[k][0]), span(n.ships[k]), span(n.distance[k], big), s["past_stage1"], one(s["bombs_per_game"])))
    return L


def pairs(n, runs, mark):
    L = [row("Agent", "Reward, level 2 / 0", "Difference", "Critic, first second", "Critic, 3 to 5 s in", "First ship, s, level 2 / 0", "Difference"), line(7)]
    for run in runs:
        v, d = n.pairs[run, mark].values(), n.diff[run, mark]
        both = lambda k, f: "%s / %s" % tuple(f(st.mean(x[k + e] for x in v)) for e in ("_2", "_0"))  # noqa: E731
        pm = lambda k, f: "%s ± %s" % (f % d[k][0], f.replace("+", "") % d[k][1])  # noqa: E731
        L.append(row(name(run), both("reward", two), pm("reward", "%+.2f"), pm("critic_1s", "%+.3f"), pm("critic_5s", "%+.3f"), both("first_ship_s", one), pm("first_ship_s", "%+.1f")))
    return L


def ships(n, keys):
    L = [row("Agent", "Frames", "Shot level", "Power-ups picked up a ship", "Picked up a minute", "Seconds of play for each ship lost"), line(6)]
    for k in keys:
        got, new, rows, lost = (n.total(k, x) for x in ("got_before", "new_ships_before", "rows_before", "ships_before"))
        L.append(row(name(k[0]), k[1], two(n.level[k][0]), two(got / new), one(got / (rows / SECOND / 60)), "%.0f (%d ships)" % (rows / SECOND / lost, lost)))
    return L


def curves(n, what, f):
    c = n.t["curves_4M"]
    marks = list(c["four-seed1"])
    L = [row("Up to", *(name(r) for r in RUNS)), line(9)]
    return L + [row(m + "M", *(f(c[r][m][what]) if m in c[r] and c[r][m][what] is not None else "–" for r in RUNS)) for m in marks]


def fixed(n, late):
    """The plan's readings, as they fell."""
    g, controls = n.summary, lambda k: [n.summary(r, "40M")[k] for r in CONTROLS]  # noqa: E731
    lv, ships2, far = [n.level[r, "40M"][0] for r in LEVELS], [n.ships[r, "40M"][0] for r in LEVELS], [n.distance[r, "40M"][0] for r in LEVELS]
    took, best = [n.taken[r, "40M"][0] for r in LEVELS], max(n.taken[r, "40M"][0] for r in CONTROLS)
    need = max(R.LEVEL_LEAST, max(n.level[r, "40M"][0] for r in CONTROLS) + R.STRONGER)
    most = R.SHIPS * st.mean(controls("stage1_ships_per_min"))
    assert late["reading"] == R.NONE and not any(late["marks"].values()) and min(lv) < max(n.level[r, "40M"][0] for r in CONTROLS) < max(lv)
    L = ["## The readings by the plan's marks", "", "### At 20M frames: stop or go on", "",
        "A change is stopped if neither of its agents has a higher shot level than the better control (%s), or if both have a mean distance under 1,750." % two(n.level["four-seed1", "20M"][0]), "",
        row("Change", "Shot levels", "Mean distances", "Reading"), line(4)]
    for arm in ("levels4", "points4", "free4"):
        early = n.read(arm, "20M", R.early)
        assert early["stop"] and early["why"] == n.t["readings"]["%s-20M" % arm]["why"]
        L.append(row(NAMES[arm], *(" and ".join(f(n.summary("%s-seed%d" % (arm, s), "20M")["strength"]["level_before"] if f is two else n.summary("%s-seed%d" % (arm, s), "20M")["distance"]) for s in (1, 2)) for f in (two, big)), "**Stopped:** no sign of a stronger shot"))
    L += ["", "### At 40M frames: did it work?", "", "Only `levels` got here, because Zoey let it go on after its stop.", "", row("Mark", "Needed", "levels 1 and 2", "Met"), line(4),
        row("Shot level before the boss, both agents", "at least %s" % two(need), " and ".join(map(two, lv)), "no"),
        row("Share of the power-ups taken, both agents", "over %.1f%%" % (100 * best), " and ".join("%.1f%%" % (100 * x) for x in took), "no"),
        row("Ships lost a minute in stage 1, mean of the two", "at most %.3f" % most, "%.3f (%.3f and %.3f)" % (st.mean(ships2), *ships2), "no"),
        row("Mean distance, mean of the two", "at least 2,021, by the pass's own bar and as the lower control's", "%s (%s and %s)" % (big(st.mean(far)), *map(big, far)), "no"), "",
        "**No pass, and not \"promising\" either:** that needed both agents above the better control's %s, and play that isn't worse." % two(max(n.level[r, "40M"][0] for r in CONTROLS)), "",
        "- **The two agents differ.** levels 1 has the strongest shot of all four, missed the shot level's mark by %s, and gets as far as the controls. levels 2 is no stronger than control 1, and is the weakest player of the four." % two(need - lv[0]),
        "- \"No pass\" isn't evidence that a change does nothing (plan.md)."]
    assert n.distance[LEVELS[0], "40M"][0] > n.distance[CONTROLS[0], "40M"][0] and lv[0] == max(n.level[r, "40M"][0] for r in (*CONTROLS, *LEVELS)) and far[1] == min(n.distance[r, "40M"][0] for r in (*CONTROLS, *LEVELS)) and ships2[1] == max(n.ships[r, "40M"][0] for r in (*CONTROLS, *LEVELS))
    return L


def gain(n, run, a, b):
    """The shot level before the boss at mark ``b`` less that at ``a``."""
    f = [share(n.games[run, m], "levels_before", "rows_before") for m in (b, a)]
    return ranged(lambda d: f[0](d) - f[1](d))


def lasts(n, run, a, b, start="2"):
    """Seconds that the first ship lasts, given level ``start``, at ``b`` less at ``a``; "2-0": the strong ship's lead over the weak one's."""
    key = "first_ship_s_"
    if start == "2-0":
        f = [lambda d, v=n.pairs[run, m]: st.mean(v[s][key + "2"] - v[s][key + "0"] for s in d) for m in (b, a)]
    else:
        f = [mean(n.pairs[run, m], key + start) for m in (b, a)]
    return ranged(lambda d: f[0](d) - f[1](d))


plus = lambda x, f="%+.2f": "%s (%s to %s)" % tuple(f % v for v in x)  # noqa: E731
sure = lambda x: x[1] > 0 or x[2] < 0  # noqa: E731


def afterwards(n):
    """What the plan has no mark for. Every sentence here was thought of after the numbers were seen."""
    one_, two_ = LEVELS
    up, still = {r: gain(n, r, "20M", "40M") for r in LEVELS}, {r: gain(n, r, "20M", "40M") for r in CONTROLS}
    jump, dip, early = gain(n, one_, "27.8M", "30M"), gain(n, two_, "27.8M", "30M"), {r: gain(n, r, "20M", "25M") for r in LEVELS}
    life, weak, lead = ({r: lasts(n, r, "20M", "40M", k) for r in (*LEVELS, *CONTROLS)} for k in ("2", "0", "2-0"))
    lv = lambda r, m: n.level[r, m][0]  # noqa: E731
    per = lambda r, m: n.total((r, m), "rows_before") / SECOND / n.total((r, m), "ships_before")  # noqa: E731
    best = n.level["four-seed1", "40M"]
    over = ranged(lambda d: share(n.games[two_, "40M"], "levels_before", "rows_before")(d) - share(n.games["four-seed1", "40M"], "levels_before", "rows_before")(d))
    assert all(x[1] > 0 for x in up.values()) and not any(map(sure, still.values()))
    assert jump[1] > 0 and dip[2] < 0 and jump[0] > up[one_][0] / 2 and all(lv(r, "25M") < n.level["four-seed1", "20M"][0] for r in LEVELS)
    assert life[one_][1] > 0 and weak[one_][1] > 0 and not sure(life[two_]) and not any(sure(lead[r]) for r in LEVELS) and not sure(over)
    assert per(one_, "40M") > 2 * per(one_, "20M") and abs(per(two_, "40M") / per(two_, "20M") - 1) < 0.05
    marks = ("20M", "25M", "27.8M", "30M", "35M", "40M")
    L = ["## After the fact: did levels gain from 20M to 40M frames?", "",
        "**This part isn't in the plan.** The questions came after the numbers, so it can only suggest what to test next. The ranges are 95% over redrawn test games: they show luck in the games, not luck in the training.", "",
        "**Yes, both agents' shot got stronger, by more than luck in the games allows.** The controls' didn't change by more than that.", "",
        row("Agent", "Shot level before the boss, 40M less 20M", "Strong first ship lasts, s", "Weak first ship lasts, s", "Strong ship's lead over the weak one, s"), line(5)]
    L += [row(name(r), plus({**up, **still}[r]), *(plus(x[r], "%+.1f") for x in (life, weak, lead))) for r in (*LEVELS, *CONTROLS)]
    L += ["", "All four columns are changes from 20M to 40M frames. The first ship's seconds are from the paired tests.", "",
        "**With a strong start, only levels 1 survives longer than at 20M, and the strong shot doesn't look like the reason.** Its weak first ship gained about as much. levels 2's strong ship lasts as long as before. In neither agent did the strong ship's lead over the weak one change by more than luck.", "",
        "### In between", "",
        "100 more test games each of the networks kept on the way. 27.8M is where both agents stood after their stop and were started again.", "",
        row("Agent", "Measure", *marks), line(8)]
    for r in LEVELS:
        L.append(row(name(r), "Shot level before the boss", *(two(lv(r, m)) for m in marks)))
        L.append(row("", "95% over games", *("%s to %s" % (two(n.level[r, m][1]), two(n.level[r, m][2])) for m in marks)))
        L.append(row("", "Ships lost a minute, stage 1", *(two(n.ships[r, m][0]) for m in marks)))
        L.append(row("", "Mean distance", *(big(n.distance[r, m][0]) for m in marks)))
    was, then, x = {r: gain(n, r, "20M", "27.8M") for r in LEVELS}, {r: gain(n, r, "27.8M", "40M") for r in LEVELS}, n.t["restart"]
    log = lambda r: "%s before, %s right after, %s by 30.3M" % tuple(two(x[r][k]["level_own_before"]) for k in ("before", "after", "then"))  # noqa: E731
    assert not sure(was[one_]) and sure(then[one_]) and sure(was[two_]) and not sure(then[two_])
    assert all(x[r]["after"]["level_own_before"] > 1.25 * x[r]["before"]["level_own_before"] for r in LEVELS) and x[two_]["then"]["level_own_before"] <= x[two_]["before"]["level_own_before"] and all(abs(g - 0.5) < 0.02 for r in LEVELS for g in x[r]["given"])
    L += ["", row("Agent", "Gain before the restart, 20M to 27.8M", "Gain after it, 27.8M to 40M"), line(3), *(row(name(r), plus(was[r]), plus(then[r])) for r in LEVELS), "",
        "- **levels 1 gained after the restart, levels 2 before it.** levels 1's gain before it and levels 2's after it are within luck in the games.",
        "- **How these 800 games came about:** they were asked for after the jump at the restart was seen in the training log, and 27.8M and 30M were played first. They are every network kept between 20M and 40M frames, and the one saved at the stop. All eight sets are here.",
        "- **The controls have no networks between 20M and 40M frames,** so how much their shot swings on the way can't be compared.", "",
        "### The restart at 27.8M frames", "",
        "**These runs can't separate more training from the restart.** The stop caused the restart, and no levels agent trained past 27.8M without it.", "",
        "- **In the training log both agents' shot level rose right at the restart,** counting ships that started at level 0. levels 1: %s. levels 2: %s. So levels 1's rise stayed and levels 2's didn't last." % (log(one_), log(two_)),
        "- **In the test games** levels 1 rose by %s between 27.8M and 30M frames, and levels 2 changed by %s. Other processes play those, so levels 1's network itself changed." % (plus(jump), plus(dip)),
        "- **What was new after it:** all 16 copies of the game began new games at once, with new random draws for the games and for the ships' starting levels.",
        "- **What was the same, as far as checked:** network, optimizer and settings were loaded exactly, and no training was lost or repeated. The learning rate went on along its line, and the randomness bonus stayed. About half of the new ships were given a level, before and after: %s for levels 1, %s for levels 2. That the PC's game files were unchanged rests on a check before the restart." % tuple("%.1f%% and %.1f%%" % tuple(100 * g for g in x[r]["given"]) for r in LEVELS),
        "- **What caused the jump is open.** The controls had no restart up to 80M frames.", "",
        "### More against reading it as the change's work", "",
        "- **One agent's shot swings by more than luck in the games** from one kept network to the next, as levels 2's does. So two moments, 20M and 40M, can mislead.",
        "- **Agents with the same settings differ about as much.** At 40M frames the controls stand at %s and %s, %s apart. The gains are %s and %s." % (two(best[0]), two(lv("four-seed2", "40M")), two(best[0] - lv("four-seed2", "40M")), two(up[one_][0]), two(up[two_][0])),
        "- **levels 2 isn't above control 1** at 40M frames: %s." % plus(over),
        "- **levels 2 doesn't live longer for it.** Before the boss it loses a ship every %.0f s, as at 20M (%.0f s). It picks up more. levels 1 went from %.0f to %.0f s." % (per(two_, "40M"), per(two_, "20M"), per(one_, "20M"), per(one_, "40M")),
        "", "### What two agents can't show", "",
        "- **Whether the change did it.** Redrawing the games says how well each of these two agents was measured. It says nothing about the next agent trained the same way.",
        "- **Whether later is better.** The controls at 80M frames went both ways: %s and %s." % tuple(two(lv(r, "80M")) for r in CONTROLS),
        "- **Whether the other two changes would have gained too.** They have no numbers past 26M frames."]
    return L


def page(n, late, res):
    t, sm = n.t, n.summary
    d40, d20 = ({r: n.diff[r, m] for r in RUNS if (r, m) in n.pairs} for m in ("40M", "20M"))
    strong = {r: st.mean(x["first_ship_s_2"] for x in n.pairs[r, "40M"].values()) for r in (*CONTROLS, *LEVELS)}
    assert not any(n.total(k, "past_stage1") for k in n.games if not k[0].startswith("four"))
    assert all(d20[r]["critic_5s"][0] > 0 for r in LEVELS) and all(d40[r]["critic_5s"][0] > 0 > d40[c]["critic_5s"][0] for r in LEVELS for c in CONTROLS) and all(d40[r]["critic_5s"][0] < 0.12 * d40[r]["reward"][0] for r in LEVELS)
    assert strong[LEVELS[0]] > max(strong[c] for c in CONTROLS) and strong[LEVELS[1]] < min(strong[c] for c in CONTROLS)
    c4 = t["curves_4M"]
    p2 = [c4["points4-seed2"][m]["level_own_before"] for m in ("20", "24")]
    assert p2[1] > 1.3 * p2[0]
    ended = {a: max(v for k, v in t["ended_at"].items() if k.startswith(a)) / M for a in ("points4", "free4")}
    L = ["# power-habit - which change makes a Gunbird agent pick up power-ups and keep its shot strong?: results", "",
        "**None of the three changes passed.** `levels` was stopped at 20M frames, went on with Zoey's yes, and read \"no pass\" at 40M. `points` and `free-critic` were stopped at 20M.", "",
        "- **levels:** by 40M frames one agent had the strongest shot of all four (%s) and got as far as the controls. The other (%s) is no stronger than the better control (%s) and plays worse." % tuple(two(n.level[r, "40M"][0]) for r in (*LEVELS, CONTROLS[0])),
        "- **Both levels agents had a stronger shot at 40M than at 20M frames.** levels 1 gained only after the restart at 27.8M that the stop caused, levels 2 only before it. So this can't separate more training from the restart, and doesn't show that the 20M mark was too early.",
        "- **points and free-critic were never seen past 20M frames.** What they would have done with more training isn't known.",
        "- **A lead at most, and about Gunbird only:** two agents a change, and a strong shot makes this game's first boss harder.", "",
        "Experiment `%s`, 27 December 2026. Agents 1 and 2 are the two training seeds. Unless a table says otherwise, every number is from 100 normal test games of one network, on the same 100 seeds. The ranges are 95%% over redrawn games." % res["experiment"], "",
        "## Verdicts", "", "None: no paper's claim is under test.", ""]
    L += fixed(n, late)
    L += ["", "## Test games", "", "No game of any new agent got past stage 1.", "", "### At 20M frames", "", *agents(n, RUNS, "20M"), "", "### At 40M frames", "", *agents(n, (*CONTROLS, *LEVELS), "40M"), "", "### The controls at 80M frames", "", "No new agent was trained this far.", "", *agents(n, CONTROLS, "80M"), "",
        "## Power-ups picked up for each ship, before the boss", "", "A strong shot can come from picking up more, or from losing fewer ships.", "",
        *ships(n, [(r, m) for m in ("20M", "40M", "80M") for r in RUNS if (r, m) in n.pairs]), "",
        "- **levels, 20M to 40M:** both agents went from about 0.7 to 1.1 power-ups a ship. levels 1 did it with ships that last twice as long, levels 2 by picking up faster.",
        "- control 2 lives long and picks up little.", "",
        "## Paired tests: a strong start against a weak one", "",
        "The same 100 seeds, once with shot level 2 and once with level 0 from the first step. ± is one standard error. They explain, and decide nothing.", "",
        "### At 20M frames", "", *pairs(n, RUNS, "20M"), "", "### At 40M frames", "", *pairs(n, (*CONTROLS, *LEVELS), "40M"), "", "### The controls at 80M frames", "", *pairs(n, CONTROLS, "80M"), "",
        "**The reason behind levels holds only in part.** The plan expected two things of it:", "",
        "- **The critic's prediction should come nearer to the reward.** A little: 3 to 5 s into the game both agents' critics put the strong start higher, where the controls' at 40M frames put it lower. But that is under an eighth of the reward it really brings.",
        "- **The strong ship should last longer than the controls'.** Only levels 1's does: %.0f s, against %.0f and %.0f. levels 2's lasts %.0f s, less than both." % tuple(strong[r] for r in (LEVELS[0], *CONTROLS, LEVELS[1])), ""]
    L += afterwards(n)
    curve = [("Return of a training game", "return", two), ("Ships lost a minute, whole game", "ships_per_min", two), ("Shot level before the boss, of ships that started at level 0", "level_own_before", two), ("Power-ups picked up a game", "ps_per_game", two), ("Randomness of the buttons (entropy)", "entropy", two)]
    L += ["", "## Learning curves", "", "Means over each 4M frames of training, up to the frames in the first column. Training games aren't test games: in `levels`, half of the ships start stronger, which lifts its return.", ""]
    for title, key, f in curve:
        L += ["### " + title, ""] + (["The controls' logs don't have it.", ""] if key == "level_own_before" else []) + curves(n, key, f) + [""]
    L += ["- **points 2 was still rising when it was stopped:** its shot level in training went from %s (16M to 20M frames) to %s (20M to 24M)." % tuple(map(two, p2)), "",
        "## What the plan expected", "",
        row("Change", "Chance of a pass, by the plan", "What came"), line(3),
        row("levels", "40%", "Stopped at 20M; no pass at 40M"), row("points", "20%", "Stopped at 20M"), row("free-critic", "10%", "Stopped at 20M"), "",
        "The plan also said that a change without effect is stopped at 20M about half of the time, and that a useful one that needs longer can be stopped too.", "",
        "## Limits", "",
        "- **Two agents a change.** The controls alone differ by %s levels at 40M frames." % two(n.level[CONTROLS[0], "40M"][0] - n.level[CONTROLS[1], "40M"][0]),
        "- **A stop at 20M isn't evidence that a change does nothing.** Nor does levels show that more time helps: its restart can't be separated from it.",
        "- **levels had a look more than planned.** It went on after an agreed stop, so even a pass would only have meant a repeat with new agents.",
        "- **Gunbird only.** Its first boss gets harder with a strong shot, so a stronger shot needn't mean a better player.", "",
        "## Metrics", "", "All of them, with units, counts and ranges, are in results.json. The two with a tolerance:", "",
        row("Metric", "Value", "Unit", "n"), line(4)]
    L += [row(k, "%g" % n.metrics[k]["value"], n.metrics[k]["unit"], n.metrics[k]["n"]) for k in ("control_differences", "points_term_differences")]
    L += ["", "## Checks", "", *t["checks"],
        "- **On the real game** (`--stage look`, before the training): control_differences 0 and points_term_differences 0. It ran at research `%s`, before the training's `%s`; what the arms do to the game and its pay didn't change between them." % (next(x["sha"] for x in t["look"]["commits"] if x["repo"] == "research")[:8], COMMIT),
        "- **The tables against the games' own summaries:** `analysis/reading.py` stops if shot level, share, ships, distance or the paired differences don't match, or if the readings differ from those spoken during the run.", "",
        "## Deviations from the plan", "",
        "- **levels went on after its stop,** from 27.8M to 40M frames, approved by Zoey on 2026-12-26 after the 20M reading. It was read by the same marks.",
        "- **Stopped pairs trained a little past 20M frames** (levels to 27.8M, points to %.1fM, free-critic to %.1fM), since the test games are played meanwhile. The plan foresaw it. No test games of points or free-critic were played there." % (ended["points4"], ended["free4"]),
        "- **More networks were kept** on the way, a change made after the approval and before the training.",
        "- **The games in between and the whole part \"After the fact\"** aren't in the plan.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). `env` lists the Mac's packages, where the test games ran.", "",
        "## Figures", "", "- none", "",
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "```", "",
        "That writes this page and results.json again from the numbers beside it, in under a minute. The training isn't repeated. The checks on the real game are `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, on the Mac, with the plan's tolerances: control_differences 0 and points_term_differences 0.", "",
        "## Notes", "",
        "- **Time:** %.1f hours of training for the three pairs; the plan allowed 9.3 to the end of all three. No downloads." % (t["worked_min"] / 60),
        "- **Worth asking next,** each with a plan of its own: `levels` with new agents and controls straight to 40M frames, without a stop or a restart; and `points` past 20M, since one of its agents was still rising.", ""]
    return "\n".join(L)


def main():
    n = Numbers()
    metrics(n)
    late = n.read("levels4", "40M", R.late)
    stored = n.t["readings"]["levels4-40M"]
    if (late["reading"], late["marks"]) != (stored["reading"], stored["marks"]):
        raise SystemExit("the reading now and the one spoken then differ")
    sha = subprocess.run(["git", "-C", HERE, "rev-parse", COMMIT], capture_output=True, text=True, check=True).stdout.strip()
    start = datetime.datetime.fromtimestamp(n.t["began"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    wall = round(60 * n.t["worked_min"], 1)
    res = {"schema": 1, "experiment": n.t["experiment"], "date": "2026-12-27", "commits": [{"repo": "research", "sha": sha, "dirty": False}, next(c for c in n.t["look"]["commits"] if c["repo"] != "research")], "inputs": n.t["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": n.metrics, "seeds": [1, 2],
        "wall_clock_s": wall, "env": {**n.t["env"], "gpu": GPU}, "invocations": [{"start": start, "wall_s": wall, "sha": sha, "dirty": False}], "readings": {"20M": {a: n.read(a, "20M", R.early) for a in ("levels4", "points4", "free4")}, "40M": {"levels4": late}}}
    text = page(n, late, res)
    for name_, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", text)):
        with open(os.path.join(HERE, name_), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(res["readings"])


if __name__ == "__main__":
    main()

"""results.md's tables and results.json's metrics from `ask`."""

from __future__ import annotations

from gthrun import results as RES

import ask as Q
import seeker
import terms

C = terms.NAMES
SHOWN = {seeker.SEEK: "points-seeker, always shooting (meant to spare the boss, often kills it)", seeker.SPARE: "points-seeker that can hold its fire"}


HEAD = {"second": "The second ship at the first boss, shot level 3 against 0", "first": "The first ship at the first boss, shot level 3 against 0", "start": "Added after the plan, no mark: from the game's first step, shot level 2 against 0"}


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s|" % "|".join("---" for _ in head)] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def n(x, d=1):
    return "-" if x is None else "%.*f" % (d, x)


def r(x, d=1, unit=""):
    return "%s%s (%s to %s)" % (n(x[0], d), unit, n(x[1], d), n(x[2], d))


def pct(x, d=1):
    return "-" if x is None else "%.*f%%" % (d, 100 * x)


def yes(b):
    return "passed" if b else "**missed**"


def sections(a):
    out, s = [], a["stronger"]
    ch = a["choice"]
    out.append(("The marks", ["By plan.md's rule the choice is **%s**: %s." % (ch["choice"], ch["why"]), ""] + table(["Question", *C], [[k, *(yes(v[c]) for c in C)] for k, v in ch["marks"].items()])))
    lines = []
    for ship, v in s["ships"].items():
        raw = v["raw"]
        lines += ["**%s,** %d pairs. With the stronger shot: points %s, scoring steps %s, time to the game's end %s." % (HEAD[ship], v["pairs"], r(raw["points"]["gain"], 0, "%"), r(raw["scoring_steps"]["gain"], 0, "%"), r(raw["seconds"]["gain"], 0, "%")), "", "What became of the games:", ""] + table(["Shot", "Games", "Seconds to the next lost ship: median (middle half)", "Ships lost while at level 2 or 3", "Stage 1 cleared", "of these by a kill", "Seconds to the clear, median"], [[arm, f["games"], r(f["lost_s"]), f["still_strong"], f["clears"], f["clears_by_kill"], n(f["clear_s"], 0)] for arm, f in v["fates"].items()]) + ["", "Clears, strong less weak: %s points of %%." % r([100 * x for x in v["clears"]["difference"]], 1), ""]
        lines += table(["Scoring pay to the game's end, discounted", "Weak shot", "Strong shot", "Extra", "Extra in %", "Points of % above today's", "Extra over its standard error", "Extra of the whole reward", "Games in which a stop reaches 99% of its limit, weak / strong"],
                       [[c, n(e["mean"][0], 2), n(e["mean"][1], 2), r(e["extra"], 2), r(e["gain"], 0), "" if c == terms.TODAY else r(e["gain_above_today"], 1), n(e["over_error"]), r(e["whole"], 2), "%s / %s" % (pct(e["at_limit"][0], 0), pct(e["at_limit"][1], 0))] for c, e in v["candidates"].items()]) + [""]
        lines += ["Per agent:", ""] + table(["", *("%s (%d), extra %s" % (g, x["pairs"], what) for g, x in v["candidates"][C[0]]["by_agent"].items() for what in ("scoring", "of the whole reward"))], [[c, *(r(x[k], 2) for x in e["by_agent"].values() for k in ("extra", "whole"))] for c, e in v["candidates"].items()]) + [""]
    lines.append("Pairs left out because the moment of the change never came: %s." % (", ".join("%s %d" % kv for kv in s["left_out"].items()) or "none"))
    out.append(("1. Does the pay show a stronger shot?", lines))
    lines = []
    for ship, v in s["ships"].items():
        lines += ["**%s.** Extra scoring pay after so many seconds, not discounted:" % HEAD[ship], ""] + table(["", *("%d s" % x for x in Q.SECONDS)], [[c, *(r(e["after"][x], 2) for x in Q.SECONDS)] for c, e in v["candidates"].items()]) + [""]
    out.append(("2. How soon does the difference come?", lines))
    b = a["better"]
    out.append(("3. Does a better game still earn more?", ["Share of pairs in which the game that got farther earns more, by the whole reward. %d games, %d of them past stage 1." % (b["games"], b["past"]), ""] + table(["Pairs", "How", *C], [[name, how, *(pct(v["%s; %s" % (c, how)]["right"]) for c in C)] for name, v in b["right"].items() for how in ("undiscounted", "discounted")])
                + [""] + ["- Marks missed by %s: %s." % (c, "; ".join(m) or "none") for c, m in b["missed"].items()]))
    lines = ["Pay from the same place, the whole reward. Zoey's row: only games that cleared the stage, up to the clear and with its 10. In brackets: pay per minute. **Bold: the trick fails**, by the plain or the discounted pay.", ""]
    for place, v in a["farming"]["places"].items():
        rows = [["Zoey, clearing (%d)" % v["clears"], n(v["zoey"][C[0]]["seconds"], 0), "100%", *("%s [%s]" % (n(v["zoey"][c]["return"]), n(v["zoey"][c]["per_minute"])) for c in C)]]
        for t, x in v["tricks"].items():
            rows.append(["%s (%d)" % (SHOWN.get(t, t), x[C[0]]["n"]), n(x[C[0]]["seconds"], 0), pct(x[C[0]]["cleared"], 0), *(("**%s** [%s]" if x[c]["fail"] else "%s [%s]") % (n(x[c]["return"]), n(x[c]["per_minute"])) for c in C)])
        lines += ["**From %s**" % {"stage 1": "a new game", "stage 2": "the start of stage 2", "boss 1": "the entrance of stage 1's boss", "boss 2": "the entrance of stage 2's boss"}[place], ""] + table(["Player (games)", "Seconds", "Stage ended", *C], rows) + [""]
        lines += ["Where that pay comes from:", ""] + table(["", "Boss killed", "Points", "Distance", "Clear", "Ships", "Game over", *("Scoring, %s" % c for c in C)], [[SHOWN.get(t, t), pct(x["killed"], 0), n(x["points"], 0), n(x["scroll"]), n(x["stage"]), n(x["lost"]), n(x["over"]), *(n(x[c]) for c in C)] for t, x in v["split"].items()]) + [""]
        lines += ["The seekers' lead over Zoey's clears (undiscounted, 95% range), and their mean pay by how the fight or stage ended:", ""] + table(["", *C], [[SHOWN[t], *(r(x[c]["lead"]) for c in C)] for t, x in v["lead"].items()] + [["%s, %s (%d)" % (SHOWN[t], g, k[0]), *(n(x[c]["by_end"][g][1]) for c in C)] for t, x in v["lead"].items() for g, k in x[C[0]]["by_end"].items()]) + [""]
    out.append(("4. Can it be farmed?", lines))
    d = a["dying"]
    out.append(("5. Is a death ever worth it?", ["The points-seeker played 10 s from %d places, once free to die and once avoiding it. Free to die it lost a ship in %d; in %d of those the careful one did too." % (d["pairs"], d["lost_a_ship"], d["shy_lost_too"]), ""]
                + table(["", "Extra pay of the free one, ships included", "Its extra scoring pay alone", "Pairs in which dying paid", "Scoring pay of 2 s: typical / most seen", "2 s that pay more than a ship costs"], [[c, r(v["extra"], 2) if v["extra"] else "-", n(v["scoring_extra"], 2), pct(v["share_paid"], 0), "%s / %s" % (n(v["two_seconds"]["typical"], 2), n(v["two_seconds"]["most"], 2)), pct(v["two_seconds"]["share_above_1"], 2)] for c, v in d["candidates"].items()])
                + ["", "By which ship was lost (extra pay of the free one, lowest / mean / highest). Losing the last ship costs 6 by itself. Places: %s." % ", ".join("%s %d" % kv for kv in sorted(d["places"].items())), ""] + table(["", *("%s (%d)" % (g, x[0]) for g, x in d["candidates"][C[0]]["groups"].items())], [[c, *(" / ".join(n(y) for y in x[1:]) for x in v["groups"].values())] for c, v in d["candidates"].items()])))
    q = a["rates"]["candidates"]
    out.append(("6. The same pay at a decision every 2 and every 4 frames?", table(["", "Credits", "Unequal in 4-frame windows", "Largest difference in a step", "Counted plainly every 2 frames, of the 4-frame pay"], [[c, v["credits"], v["unequal"], "%.1e" % v["largest"], pct(v["plain_ratio"])] for c, v in q.items()])))
    g = a["across"]
    rows = [[k, n(v["m"], 0), v["random_scoring_steps"], v["minutes"], n(v["points_per_minute"], 0), n(v["scoring_steps_per_minute"], 0), *("%s / %s" % (n(v["pay"][c]["zoey"]), n(v["pay"][c]["random"])) for c in C)] for k, v in g["games"].items()]
    out.append(("7. Does one rule fit other games?", ["Median pay of a minute, Zoey / random play, without the limit per stop.", ""] + table(["Game", "m, fixed", "Random play's scoring steps", "Zoey's minutes", "Zoey's points a minute", "Zoey's scoring steps a minute", *C], rows)
                + ["", "Zoey's minute against Gunbird's: " + "; ".join("%s: %s" % (c, ", ".join("%s %.2f" % kv for kv in v.items())) for c, v in g["ratio"].items()) + ".", "", "Recordings under 10 s, left out: %s. Others left out: " % (", ".join("%s %d" % kv for kv in g["short"].items()) or "none") + ("; ".join("%s (%s)" % tuple(x) for x in g["left_out"]) or "none") + "."]))
    k = a["scales"]
    out.append(("8. Does the scale hold still?", ["- **Fixed:** m from five sets of 20 random games: %s. Used: %s points." % (", ".join(n(x, 0) for x in k["sets"]), n(a["m"], 0)), "- **Running:** m after each group of players: %s." % "; ".join("%s %s" % (g_, n(v[0], 0)) for g_, v in k["running"].items()), "- Zoey's games are paid %s differently with the last m than with the first." % pct(k["drift"])]))
    u = a["unpaid"]
    out.append(("What the terms leave unpaid", table(["What", "How much, in Zoey's games"], [["Points of a step above %s" % n(u["cap_points"], 0), "%s of all points, in %s of the scoring steps" % (pct(u["points_past_cap"]), pct(u["steps_past_cap"]))], ["Points outside play (scenes, the step of the game over)", "%s of all points" % pct(u["points_outside_play"])], *[["Pay lost to a stop's limit, %s" % c, pct(v)] for c, v in u["lost_to_limit"].items()], ["Taking a power-up, or holding one", "never paid"]])))
    return out


def metrics(a):
    M, out = RES.metric, {}
    for ship, v in a["stronger"]["ships"].items():
        for c, e in v["candidates"].items():
            out["extra[%s ship; %s]" % (ship, c)] = M(e["extra"][0], "discounted scoring pay", v["pairs"], ci=(*e["extra"][1:], 0.95))
            out["gain[%s ship; %s]" % (ship, c)] = M(e["gain"][0], "% of the weak shot's pay", v["pairs"], ci=(*e["gain"][1:], 0.95))
            out["extra_5s[%s ship; %s]" % (ship, c)] = M(e["after"][5][0], "scoring pay", v["pairs"], ci=(*e["after"][5][1:], 0.95))
        for shot in ("weak", "strong"):
            out["clears[%s ship; %s shot]" % (ship, shot)] = M(v["clears"][shot], "games", v["pairs"])
    for name, v in a["better"]["right"].items():
        for k, x in v.items():
            out["better_earns_more[%s; %s]" % (name, k)] = M(x["right"], "share of pairs", x["pairs"])
    for c in C:
        out["farming_fails[%s]" % c] = M(sum(f[2] == c for f in a["farming"]["fails"]), "tricks", sum(len(v["tricks"]) for v in a["farming"]["places"].values()))
        d = a["dying"]["candidates"][c]
        if d["extra"]:
            out["dying_extra[%s]" % c] = M(d["extra"][0], "pay", d["n"], ci=(*d["extra"][1:], 0.95))
        out["unequal_at_2_frames[%s]" % c] = M(a["rates"]["candidates"][c]["unequal"], "credits", a["rates"]["candidates"][c]["credits"])
        for g, x in a["across"]["ratio"][c].items():
            out["minute_against_gunbird[%s; %s]" % (g, c)] = M(x, "ratio", a["across"]["games"][g]["minutes"])
    out["m_fixed"] = M(a["m"], "points", 20)
    out["running_drift"] = M(a["scales"]["drift"], "share of the pay", len(a["scales"]["running"]))
    return out

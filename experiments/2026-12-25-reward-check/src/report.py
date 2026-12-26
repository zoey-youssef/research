"""results.md's tables and results.json's metrics from `answers`."""

from __future__ import annotations

from gthrun import results as RES

import answers as A
import tricks as T

SHORT = {"scroll": "distance", "stage": "clears", "scored-steps": "scoring", "lost": "ships", "over": "game over"}


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s|" % "|".join("---" for _ in head)] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def n(x, d=1):
    return "" if x is None else "%.*f" % (d, x)


def pct(x, d=1):
    return "" if x is None else "%.*f%%" % (d, 100 * x)


def yes(b):
    return "**yes**" if b else "no"


def spread(m):
    return "%s (%s to %s)" % (pct(m["right"]), *(pct(x) for x in m["range"])) if "range" in m else pct(m["right"])


def sections(a):
    out = []
    s = a["same"]
    out.append(("0. Is it the reward that earlier runs trained on?", ["- `simple` is `out+scored` by definition: it is scored by `src/hold` and `src/scoring`, copied unchanged from `boss-longer`. So comparing it with that scorer again couldn't fail, and isn't counted here.",
                "- A comparison that can fail: credits on which the table's counts differ at any step from the training counter's (`src/boss/reward.py`, mostly other code: both count the paid scoring steps with `hold.reward.Scored`), of %d: **%d**." % (s["credits"], s["differ"]), "- `now` pays differently in %d of them, the games past an outlasted first boss." % s["unlike_now"]]))
    q = a["better"]
    rows = [[name, v["simple, undiscounted"]["pairs"], spread(v["simple, undiscounted"]), pct(v["now, undiscounted"]["right"]), spread(v["simple, discounted"]), pct(v["now, discounted"]["right"])] for name, v in q["sets"].items()]
    who = [[k, v["n"], q["past"].get(k, 0), n(v["cleared"], 2), n(v["reach"], 0), n(v["simple"]), n(v["now"]), *(n(v[t]) for t in A.TERMS)] for k, v in q["means"].items()]
    t, e = a["by_term"], a["easy"]
    more = ["", "**Which terms cost the right answer** between two games that both pass stage 1 (%d games, %d pairs):" % (t["games"], t["pairs"]), ""]
    more += table(["Terms paid", "Undiscounted", "Discounted from the start"], [[k, pct(v["undiscounted"]), pct(v["discounted"])] for k, v in t["right"].items()])
    more += ["", "- Leaving out the scoring steps adds %s." % "; ".join("%s: %s points (%s to %s)" % (how, *(n(100 * x) for x in v)) for how, v in t["without_scoring_adds"].items())]
    more += ["- **Most pairs are easy:** in %d of %d (%s) one game cleared stage 1 and the other didn't, and distance is measured with the clock that the reward pays." % (e["easy"], e["pairs"], pct(e["easy"] / e["pairs"], 0)),
             "- **Close pairs:** past stage 1, in the same stage and at most %d frames apart, `simple` is right undiscounted in %s of %d." % (A.CLOSE, pct(e["close"]["right"], 0), e["close"]["pairs"]),
             "- Of %d games past stage 1, %d got to stage 3 or farther (%s)." % (e["past"], sum(e["past_stage_2"].values()), ", ".join("%s %d" % kv for kv in e["past_stage_2"].items()))]
    out.append(("1. Does a better game earn more?", ["Share of pairs in which the game that got farther earns more. Ranges: 95%, drawing whole games.", ""] + table(["Pairs", "Number", "`simple`", "`now`", "`simple`, discounted", "`now`, discounted"], rows)
                + ["", "Marks: " + "; ".join("%s: %s" % (k, "passed" if v else "**missed**") for k, v in q["marks"].items()) + ".", "", "Who played, and what a game earns on average (the terms are `simple`'s):", ""]
                + table(["Players", "Games", "Past stage 1", "Stages cleared", "Distance (frames)", "`simple`", "`now`", *(SHORT[t] for t in A.TERMS)], who) + more))
    lines = []
    for set_, v in a["cheats"]["simple"].items():
        h = v["honest"]
        rows = [["Zoey (%d)" % h["n"], n(h["seconds"], 0), n(h["per_minute"]), n(h["return"]), n(h["discounted"]), "", "", "", ""]]
        rows += [["%s (%d)" % (t, x["n"]), n(x["seconds"], 0), n(x["per_minute"]), n(x["return"]), n(x["discounted"]), n(x["spread"]), n(x["hers_by_then"]), yes(x["beats_per_minute"]), yes(x["fail"])] for t, x in v["tricks"].items()]
        lines += ["**From %s**" % {"stage 1": "a new game", "stage 2": "the start of stage 2", "boss 1": "the entrance of stage 1's boss", "boss 2": "the entrance of stage 2's boss"}[set_], ""] + table(["Player (games)", "Seconds", "Pay per minute", "Pay", "Pay, discounted", "Highest less lowest pay", "Zoey's pay in the same first seconds", "Beats Zoey per minute", "Fail"], rows) + ["", "Left out: %d of Zoey's %d recordings from here, cut off before the stage or the game ended." % (v["cut_off"], v["cut_off"] + h["n"]), ""]
    lines += ["The ten new games of a trick aren't ten independent ones: all start from one savestate, 0 to %d frames apart." % ((T.NEW_GAMES - 1) * T.WAIT), ""]
    lines += ["`now` gives the same answers in these tables: no trick outlasts a boss with the ships it has." if a["same_answers"] else "`now`'s numbers are in results.json.", "", "**With ships that never run out,** up to 5 minutes:", ""]
    lines += table(["Stage", "From", "Trick", "Stage ended", "Seconds", "With the boss flag up", "Longest standstill without the flag (s)", "Distance pay", "Scoring pay"], [[x["stage"], {"boss": "the boss", "stage": "the stage's start"}[x["from"]], x["trick"], "yes" if x["ended"] else "no", n(x["seconds"], 0), n(x["boss_seconds"], 0), n(x["still"], 0), n(x["scroll"]), n(x["scored"])] for x in a["forever"]])
    out.append(("2. Can it be cheated?", lines))
    b = a["boss"]
    lines = []
    for who in b["simple"]:
        rows = []
        for how in ("killed", "outlasted", "lost"):
            v, w = b["simple"][who][how], b["now"][who][how]
            if v["n"]:
                rows.append([how, v["n"], n(v["seconds"], 0), n(v["ships"], 1), n(v["fight"], 2), n(v["game"], 2), n(w["fight"], 2), n(w["game"], 2)])
        lines += ["**%s**" % (who[0].upper() + who[1:]), ""] + table(["First boss", "Games", "Seconds", "Ships at its entrance", "`simple`: to the fight's end", "to the game's end", "`now`: to the fight's end", "to the game's end"], rows) + [""]
        lines += ["- `simple`, %s: %s (%s to %s)" % (k, n(v[0], 2), n(v[1], 2), n(v[2], 2)) for k, v in b["simple"][who].items() if " - " in k] + [""]
    out.append(("3. What does it teach at the boss?", ["Mean value at the first boss's entrance, discounted by 0.999 a step.", ""] + lines + ["Marks: " + "; ".join("%s: %s" % (k, "passed" if v else "**missed**") for k, v in b["marks"].items()) + "."]))
    q = a["later"]
    rows = [[s, p["credits"], n(p["minutes"]), n(p["boss_minutes"]), n(p["per_minute"]), n(p["per_minute_without_clear"]), *(n(p[t], 0) for t in A.TERMS), n(p["longest_stop"], 0)] for s, p in q["stages"].items()]
    out.append(("4. Later stages", ["Zoey's recordings, credits that begin with a continue included. Pay under `simple`.", ""] + table(["Stage", "Credits", "Minutes", "of them at the boss", "Pay per minute", "without the clears", *(SHORT[t] for t in A.TERMS), "Longest stop without a boss (s)"], rows)
                + ["", "- Stage clears seen: %d. Paid other than 10: **%d**." % (q["clears"], len(q["wrong_clears"])), "- Stops of 60 s or more without a boss, in recordings: %d." % len(q["long_stops"]), "- Outside a third to three times stage 1's pay per minute: %s." % (", ".join("stage %s (%.2f times)" % kv for kv in q["odd_rate"].items()) or "none")]))
    q = a["rates"]
    rows = [[SHORT[t], n(q["four"][t], 2), n(q["plain"][t], 2), "%.3f" % q["plain_ratio"][t], n(q["windows"][t], 2), n(q["to_end"][t], 2)] for t in A.TERMS]
    rows.append(["credits that differ", "", "", "", len(q["unequal"]), len(q["unequal_to_end"])])
    rows.append(["largest difference in a credit's discounted pay, against the larger of it and 1", "", pct(q["plain_discounted_gap"], 2), "", pct(q["windows_discounted_gap"], 2), pct(q["to_end_discounted_gap"], 2)])
    out.append(("5. A decision every 2 frames", ["%d credits, each cut at 4 and at 2 frames; %d end in the middle of a 4-frame step." % (q["credits"], q["ended_mid_step"]), ""] + table(["Pay in total", "Every 4 frames", "Every 2, counted plainly", "ratio", "Every 2, in 4-frame windows, cut at the game over", "Every 2, windows played to their end"], rows)))
    u = a["unpaid"]
    gap = lambda t: "%s a game, on average, in the %d games that outlasted the first boss" % (n(u["mean"][t]), u["outlasted"])  # noqa: E731
    out.append(("What each reward leaves unpaid", table(["What", "`simple`", "`now`"], [
        ["Distance after an outlasted first boss", "paid", "**unpaid:** " + gap("scroll")],
        ["The clear of stage 1 without a kill, and later clears after it", "paid", "**unpaid:** " + gap("stage")],
        ["Scoring steps after an outlasted first boss", "paid", "**unpaid:** " + gap("scored-steps")],
        ["Killing a boss rather than outlasting it", "**unpaid** in itself: the clear comes sooner, and its points count as a scoring step", "paid at stage 1 only"],
        ["Time alive at a boss, or where the stage stands still", "**unpaid**", "**unpaid**"],
        ["How many points a step scores, and combos, items, power and bombs", "**unpaid** in themselves", "**unpaid** in themselves"],
        ["Scoring steps after the first 100 in one stop", "**unpaid**; reached in %d of %d games" % (u["games_at_the_scoring_limit"], u["games"]), "the same"],
        ["The last clear of the game (stage 14)", "**unpaid**: the count of stages doesn't rise there (the harness's notes; not played here)", "the same"],
    ])))
    return out


def metrics(a):
    m, M = {}, RES.metric
    m["simple_unlike_training_counter"] = M(a["same"]["differ"], "credits", a["same"]["credits"])
    for name, v in a["better"]["sets"].items():
        for how, x in v.items():
            if x["right"] is not None:
                m["better_earns_more[%s; %s]" % (name, how)] = M(x["right"], "share of pairs", x["pairs"], ci=(*x["range"], 0.95) if "range" in x else None)
    for name, v in a["by_term"]["right"].items():
        for how, x in v.items():
            m["both_past_stage_1[%s; %s]" % (name, how)] = M(x, "share of pairs", a["by_term"]["pairs"])
    for how, v in a["by_term"]["without_scoring_adds"].items():
        m["leaving_out_scoring_adds[%s]" % how] = M(v[0], "share of pairs", a["by_term"]["pairs"], ci=(*v[1:], 0.95))
    m["close_pairs"] = M(a["easy"]["close"]["right"], "share of pairs", a["easy"]["close"]["pairs"])
    for rule in A.RULES:
        for set_, v in a["cheats"][rule].items():
            m["per_minute[%s; %s; Zoey]" % (rule, set_)] = M(v["honest"]["per_minute"], "pay per minute", v["honest"]["n"])
            for t, x in v["tricks"].items():
                m["per_minute[%s; %s; %s]" % (rule, set_, t)] = M(x["per_minute"], "pay per minute", x["n"])
        for how in ("killed", "outlasted", "lost"):
            x = a["boss"][rule]["all"][how]
            if x["n"]:
                m["at_boss[%s; %s]" % (rule, how)] = M(x["game"], "discounted pay to the game's end", x["n"])
    m["tricks_that_beat_zoey_per_minute"] = M(sum(x["beats_per_minute"] for v in a["cheats"]["simple"].values() for x in v["tricks"].values()), "tricks", sum(len(v["tricks"]) for v in a["cheats"]["simple"].values()))
    m["tricks_that_fail"] = M(sum(x["fail"] for v in a["cheats"]["simple"].values() for x in v["tricks"].values()), "tricks", sum(len(v["tricks"]) for v in a["cheats"]["simple"].values()))
    m["planted_caught"] = M(sum(x["fail"] for v in a["cheats"]["planted"].values() for x in v["tricks"].values()), "tricks", sum(len(v["tricks"]) for v in a["cheats"]["planted"].values()))
    m["clears_not_paid_10"] = M(len(a["later"]["wrong_clears"]), "clears", a["later"]["clears"])
    r = a["rates"]
    m["plain_scroll_ratio"], m["plain_scored_ratio"] = (M(r["plain_ratio"][k], "of the pay at 4 frames", r["credits"]) for k in ("scroll", "scored-steps"))
    m["window_credits_unequal"], m["window_to_end_credits_unequal"] = (M(len(r[k]), "credits", r["credits"]) for k in ("unequal", "unequal_to_end"))
    return m

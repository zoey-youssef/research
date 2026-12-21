"""results.md's sections from `pipeline.run`'s result."""


def pct(x):
    return "" if x is None else "%.1f%%" % (100 * x)


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def parts_lines(parts):
    return table(["Offset in work RAM", "Bytes", "Order", "Reads as"], [["0x%x" % p["offset"], p["width"], p["order"] or "-", "health left" if p["down"] else "damage done, up to %d" % p["kill"]] for p in parts])


def search_lines(report):
    out = []
    for p in report["passes"]:
        out += ["%s: %d windows used, %d dropped because the ship was hit, %d numbers fit, %d tested." % ("Wider pass" if p["wide"] else "First pass", p["windows"], p["dropped"], p["fit"], len(p["tried"])), ""]
        rows = []
        for t in p["tried"]:
            left = ["%s to %s" % (r["less"], r["one"]) if "one" in r else "(%d left)" % r["left"] for r in t["rows"]]
            rows.append(["0x%x" % t["offset"], t["width"], t["order"] or "-", "falls" if t["down"] else "rises", t["falls"], t["without"], t["refills"], "; ".join(left), "yes" if t["passed"] else "no"])
        if rows:
            out += table(["Offset", "Bytes", "Order", "With shots it", "Windows with shots", "Without", "Refills", "Frames to the clear, lowered by 1 to set to 1", "Passed"], rows) + [""]
    return out[:-1] if out and out[-1] == "" else out


def fight_rows(fights, fps, extra=()):
    return [[f["rec"], f["stage"] + 1, "won" if f["won"] else "not won", "%.0f" % ((f["end"] - f["entrance"]) / fps), f["full"], pct(f["left_last_fall"]), pct(f["left_end"]), pct(f["lowest"]), "%.1f" % f["longest_flat_s"]] + [f[k] for k in extra] for f in fights]


FIGHT_HEAD = ["Recording", "Boss", "Result", "Seconds", "Full", "Left at the last fall", "Left at the end", "Lowest", "Longest stretch between new lows (s)"]


def sections(r, game, proto):
    out = [("Outcome", ["**%s**, by the rule in plan.md." % r["outcome"]])]
    out.append(("The readout", parts_lines(r["parts"]) if r["parts"] else ["The search left no number that passes."]))
    out.append(("The search", search_lines(r["search"])))
    if r["held"]:
        out.append(("The held-out fights", table(FIGHT_HEAD, fight_rows(r["held"]["fights"], game.fps))))
        arms = ["one", "less", "unchanged", "double", "one_without_shots"]
        rows = [[c["rec"], c["at"], c["left"]] + [("none by %d" % proto.cap if c[a] >= proto.cap else c[a]) if a in c else "" for a in arms] for c in r["held"]["changes"]]
        out.append(("Changing the health in the held-out wins", ["Frames from the savestate to the stage clear.", ""] + table(["Recording", "Frame", "Health there", "Set to 1", "Lowered by 1", "Unchanged", "Doubled", "Set to 1, no shots"], rows)))
    a = r["agents"]
    if a is not None:
        low = sorted(f["lowest"] for f in a["fights"])
        lines = ["%d different agent games replayed, %d reach the boss, %d left out." % (a["games"], len(low), len(a["left_out"]))]
        if low:
            lines += ["", "Lowest share of the health left: least %s, median %s, most %s." % (pct(low[0]), pct(low[len(low) // 2]), pct(low[-1])), ""]
            lines += table(FIGHT_HEAD, fight_rows(a["fights"], game.fps))
        out.append(("What agents leave", lines))
    b = r["later"]
    if b is not None:
        lines = []
        if b["second"]:
            lines += ["The first boss's readout on the next boss:", ""] + table([*FIGHT_HEAD, "Follows"], fight_rows(b["second"], game.fps, ("follows",))) + [""]
        if b["search"]:
            lines += ["A search of its own for the next boss:", ""] + search_lines(b["search"]) + [""]
            lines += (parts_lines(b["parts"]) if b["parts"] else ["It left no number that passes."]) + [""]
        if b["measures"]:
            lines += ["On the next boss's test fights (%d states, %d windows): %s." % (b["n"]["states"], b["n"]["windows"], ", ".join("%s %s" % (k, "none" if v is None else round(v, 4)) for k, v in b["measures"].items() if k != "losses_not_emptied")), ""]
        if b["older"]:
            lines += ["The first boss's readout on the older recordings:", ""] + table([*FIGHT_HEAD, "Follows"], fight_rows(b["older"], game.fps, ("follows",))) + [""]
        lines += ["%d older recordings left out%s" % (len(b["left_out"]), ": " + "; ".join("%s (%s)" % tuple(x) for x in b["left_out"]) if b["left_out"] else ".")]
        out.append(("Later bosses", lines))
    p = r["picture"]
    if p is not None:
        lines = ["**%s**, by the rule in plan.md. Settings, from the search set: %s." % ("Usable" if p["usable"] else "Not usable", p["choice"])]
        if p["fights"]:
            lines += [""] + table(["Recording", "Result", "Signal's total", "Seconds since the boss entered", "Points since then"], [[f["rec"], "won" if f["won"] else "not won", "%.1f" % f["total"], "%.0f" % f["seconds"], f["points"]] for f in p["fights"]])
        out.append(("The picture test", lines))
    return out

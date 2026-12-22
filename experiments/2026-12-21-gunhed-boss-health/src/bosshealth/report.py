"""results.md's sections from `pipeline.run`'s result."""


def pct(x):
    return "" if x is None else "%.1f%%" % (100 * x)


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def names(offsets):
    return ", ".join("0x%x" % o for o in offsets)


def parts_lines(parts, search):
    how = {q["offset"]: q for q in search["parts"]}
    rows = []
    for p in parts:
        q = how[p["offset"]]
        rows.append(["0x%x" % p["offset"], "core" if p["core"] else "turret", p["width"], p["order"] or "-", "health left" if p["down"] else "damage done, up to %d" % p["kill"], ", ".join("%d in %d" % tuple(s) for s in q["starts"]), p["hit"], "%d within %d frames" % (p["pays"]["points"], p["pays"]["within"] + 1) if p["pays"] else "not known", "0x%x is %d" % (p["marker"]["offset"], p["marker"]["value"]) if p["marker"] else "-", ", ".join("%s in %d" % (k, v) for k, v in q["without_shots"].items() if v)])
    out = table(["Offset in work RAM", "Kind", "Bytes", "Order", "Reads as", "Starting value, in fights", "Largest usual hit", "Points when destroyed", "Marker while in the fight", "Fights without shots: its counter is"], rows)
    if not any(p["core"] for p in parts):
        out += ["", "**No part is a core, so the share left counts all parts.**"]
    for p in parts:
        q = how[p["offset"]]
        if q["passed_core_test"] and not p["core"]:
            out += ["", "0x%x brings the stage clear sooner, but it is no core: a hit destroyed it in only %d of %d search fights." % (p["offset"], q["killed_in"], q["fights"])]
    varies = [p["offset"] for p in parts if len(how[p["offset"]]["starts"]) > 1]
    if varies:
        out += ["", "**Starting value not the same in every fight: %s.** Where it is another one, the part never joins." % names(varies)]
    stands = [p["offset"] for p in parts if how[p["offset"]]["without_shots"]["stands"] and not p["marker"]]
    if stands:
        out += ["", "Parts whose counter still stands at the end of a fight without shots, with no marker found: %s. Either they never leave, or it can't be seen." % names(stands)]
    rows = [["0x%x" % p["offset"], "0x%x" % t["offset"], ", ".join("%d" % r["at"] for r in t["rows"]), "%d of %d" % (sum(r["before"] for r in t["rows"]), len(t["rows"])), "%d of %d" % (sum(r["after"] for r in t["rows"]), len(t["rows"])), "yes" if t["good"] else "no"] for p in parts for t in how[p["offset"]]["marker_tests"]]
    if rows:
        out += ["", "Bytes tried as marker, in search fights without shots:", ""] + table(["Part", "Byte", "Changes at frame", "Shots just before it hit the part", "Shots after it do", "Used"], rows)
    unpaid = [p["offset"] for p in parts if not p["pays"]]
    if unpaid:
        out += ["", "Parts whose points aren't known, so that a kill and a departure are told apart by the size of the last fall: %s. A bomb that kills one reads as leaving." % names(unpaid)]
    g = search["gaps"]
    if g:
        out += ["", "The parts sit %d bytes apart. Places in between where no part was found: %s." % (g["spacing"], ", ".join("0x%x" % m for m in g["missing"]) or "none")]
    return out


def search_lines(report):
    out = []
    for p in report["passes"]:
        out += ["%s: %d windows used, %d dropped because the ship was hit, %d numbers fit, %d tested, %d untested." % ("Wider pass" if p["wide"] else "First pass", p["windows"], p["dropped"], p["fit"], len(p["tried"]), len(p["untested"])), ""]
        rows = []
        for t in p["tried"]:
            dies = "a copy of 0x%x" % t["copy_of"] if t["copy_of"] is not None else "%d of %d" % (sum(r["dies"] for r in t["rows"]), len(t["rows"]))
            clear = "; ".join("%d to %d" % (r["less"], r["one"]) for r in t["rows"] if "one" in r)
            rows.append(["0x%x" % t["offset"], t["width"], t["order"] or "-", "falls" if t["down"] else "rises", t["falls"], t["without"], t["refills"], dies, clear or "not run", "yes" if t["turret"] or t["core"] else "no"])
        if rows:
            out += table(["Offset", "Bytes", "Order", "With shots it", "Windows with shots", "Without", "Refills", "Dies at the next hit", "Frames to the clear, lowered by 1 to set to 1", "A part"], rows) + [""]
        if p["untested"]:
            why = {}
            for o, w in p["untested"]:
                why.setdefault(w, []).append("0x%x" % o)
            out += ["**Untested, so parts may be missing:**", ""] + ["- %d: %s (%s%s)" % (len(o), w, ", ".join(o[:20]), ", ..." if len(o) > 20 else "") for w, o in why.items()] + [""]
    if report["moves"]:
        out += ["**The boss's numbers sit at other addresses in each fight** (%s). Reading them needs a marker for the record, which isn't built." % ", ".join("%s: 0x%x" % tuple(m) for m in report["moves"]), ""]
    return out + ["The turret tests took %d frames, the core tests %d." % (report["turret_frames"], report["core_frames"])]


def fight_rows(fights, fps, extra=()):
    return [[f["rec"], f["stage"] + 1, "won" if f["won"] else "not won", "%.0f" % ((f["end"] - f["entrance"]) / fps), pct(f["damage"]), pct(f["left_last"]), pct(f["left_end"]), "%d / %d / %d / %d" % tuple(f["states"][s] for s in ("destroyed", "gone", "fighting", "waiting")), "%.1f" % f["longest_flat_s"], sum(d["low"] for d in f["departures"]), f["large"]] + [f[k] for k in extra] for f in fights]


FIGHT_HEAD = ["Recording", "Boss", "Result", "Seconds", "Damage done", "Core left at its last damage", "Core left at the end", "Parts destroyed / gone / there / not yet there", "Longest stretch without damage (s)", "Parts that left with one usual hit's health or less", "Falls larger than a usual hit"]


def absent(fights):
    """The parts that never joined a held-out fight that was won: another starting value, or a phase that didn't come."""
    out = ["%s in %s" % (names(f["never_there"]), f["rec"]) for f in fights if f["won"] and f["never_there"]]
    return ["", "**Parts that never joined a fight that was won** (they may start from another value there): %s." % "; ".join(out)] if out else []


def departures(fights, fps, title):
    """Every departure in the fights followed, with its frame."""
    rows = [[f["rec"], *(["%d" % (f["stage"] + 1)] if "stage" in f else ["-"]), "0x%x" % d["part"], "core" if d["core"] else "turret", d["frame"], "%.1f" % (d["frame"] / fps), d["left"], d["how"]] for f in fights for d in f["departures"]]
    return ["", "Every part that left %s:" % title, ""] + table(["Recording", "Boss", "Part", "Kind", "Frame after the entrance", "Seconds", "Health left", "Shown by"], rows) if rows else ["", "No part left %s." % title]


def moments(still, fps):
    """When each part left: a timed departure comes at about the same moment in every fight; a false marker may not."""
    at = {}
    for q in still:
        for d in q["departures"]:
            at.setdefault(d["part"], []).append(d["frame"] / fps)
    if not at:
        return []
    rows = [["0x%x" % o, len(t), "%.1f to %.1f" % (min(t), max(t)), "**no**" if max(t) - min(t) > 5 else "yes"] for o, t in sorted(at.items())]
    return ["", "When each part left:", ""] + table(["Part", "Departures", "Seconds after the entrance", "Within 5 s of each other"], rows)


def sections(r, game, proto):
    out = [("Outcome", ["**%s**, by the rule in plan.md." % r["outcome"]] + ["", *["**%s wasn't finished:** %s" % tuple(f) for f in r["failed"]]] * bool(r["failed"]))]
    out.append(("The readout", parts_lines(r["parts"], r["search"]) if r["parts"] else ["The search left no number that passes."]))
    out.append(("The search", search_lines(r["search"])))
    if r["held"]:
        out.append(("The held-out fights", table(FIGHT_HEAD, fight_rows(r["held"]["fights"], game.fps)) + departures(r["held"]["fights"], game.fps, "in these fights") + absent(r["held"]["fights"])))
        arms = ["one", "less", "unchanged", "double", "one_without_shots"]
        rows = [[c["rec"], c["at"]] + [("none by %d" % proto.cap if c[a] >= proto.cap else c[a]) if a in c else "" for a in arms] for c in r["held"]["changes"]]
        out.append(("Changing the health in the held-out wins", ["Frames from the savestate to the stage clear.", ""] + table(["Recording", "Frame", "Set to 1", "Lowered by 1", "Unchanged", "Doubled", "Set to 1, no shots"], rows)))
        still = r["held"]["without_shots"]
        gone = r["n"]["left_without_shots"]
        lines = ["%d parts left in these %d games." % (gone, len(still)) if gone else "**No part left in these games, so `leaving_counted` says nothing about leaving.**", ""]
        lines += table(["Recording", "Frames", "Damage counted, by part", "Destroyed", "Gone", "Still there", "Not yet there"], [[q["rec"], q["frames"], ", ".join("%s: %d" % h for h in sorted(q["hurt"].items())) or "none", q["destroyed"], q["gone"], q["fighting"], q["waiting"]] for q in still])
        lines += moments(still, game.fps) + departures(still, game.fps, "in these games")
        out.append(("The held-out wins played without shots", lines))
    a = r["agents"]
    if a is not None:
        fs = a["fights"]
        lines = ["%d different agent games replayed, %d reach the boss, %d left out." % (a["games"], len(fs), len(a["left_out"]))]
        if fs:
            for what, k in (("Core left at the end", "left_end"), ("Damage done", "damage")):
                v = sorted(f[k] for f in fs)
                lines += ["", "%s: least %s, median %s, most %s." % (what, pct(v[0]), pct(v[len(v) // 2]), pct(v[-1]))]
            lines += [""] + table(FIGHT_HEAD, fight_rows(fs, game.fps)) + departures(fs, game.fps, "in these games")
        out.append(("What agents leave", lines))
    b = r["later"]
    if b is not None:
        lines = []
        if b["second"]:
            lines += ["The first boss's readout on the next boss:", ""] + table([*FIGHT_HEAD, "Follows"], fight_rows(b["second"], game.fps, ("follows",))) + departures(b["second"], game.fps, "there") + [""]
        if b["search"]:
            lines += ["A search of its own for the next boss:", ""] + search_lines(b["search"]) + [""]
            lines += (parts_lines(b["parts"], b["search"]) if b["parts"] else ["It left no number that passes."]) + [""]
        if b["measures"]:
            lines += ["On the next boss's test fights (%d states, %d windows): %s." % (b["n"]["states"], b["n"]["windows"], ", ".join("%s %s" % (k, "none" if v is None else round(v, 4)) for k, v in b["measures"].items() if k != "losses_not_emptied")), ""]
        if b["older"]:
            lines += ["The first boss's readout on the older recordings:", ""] + table([*FIGHT_HEAD, "Follows"], fight_rows(b["older"], game.fps, ("follows",))) + departures(b["older"], game.fps, "there") + [""]
        lines += ["%d older recordings left out%s" % (len(b["left_out"]), ": " + "; ".join("%s (%s)" % tuple(x) for x in b["left_out"]) if b["left_out"] else ".")]
        out.append(("Later bosses", lines))
    p = r["picture"]
    if p is not None:
        lines = ["**%s**, by the rule in plan.md. Settings, from the search set: %s." % ("Usable" if p["usable"] else "Not usable", p["choice"])]
        if p["fights"]:
            lines += [""] + table(["Recording", "Result", "Signal's total", "Seconds since the boss entered", "Points since then"], [[f["rec"], "won" if f["won"] else "not won", "%.1f" % f["total"], "%.0f" % f["seconds"], f["points"]] for f in p["fights"]])
        out.append(("The picture test", lines))
    return out

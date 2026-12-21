"""results.md's sections from `pipeline.run`'s result."""


def pct(x):
    return "" if x is None else "%.1f%%" % (100 * x)


def table(head, rows):
    return ["| %s |" % " | ".join(head), "|%s" % ("---|" * len(head))] + ["| %s |" % " | ".join(str(c) for c in r) for r in rows]


def parts_lines(parts, search):
    how = {q["offset"]: q for q in search["parts"]}
    rows = []
    for p in parts:
        q = how[p["offset"]]
        rows.append(["0x%x" % p["offset"], "core" if p["core"] else "turret", p["width"], p["order"] or "-", "health left" if p["down"] else "damage done, up to %d" % p["kill"], p["start"], p["hit"], "0x%x is %d" % (p["marker"]["offset"], p["marker"]["value"]) if p["marker"] else "-", ", ".join("%s in %d" % (k, v) for k, v in q["without_shots"].items() if v)])
    out = table(["Offset in work RAM", "Kind", "Bytes", "Order", "Reads as", "Starting value", "Largest hit", "Marker while in the fight", "Fights without shots: its counter is"], rows)
    if not any(p["core"] for p in parts):
        out += ["", "**No part is a core:** none brings the stage clear sooner by itself, so the share left counts all parts."]
    stands = ["0x%x" % p["offset"] for p in parts if how[p["offset"]]["without_shots"]["stands"] and not p["marker"]]
    if stands:
        out += ["", "Counter still standing at the end of a fight without shots, and no marker found: %s. Either the part never leaves, or its leaving can't be seen." % ", ".join(stands)]
    big = ["0x%x" % p["offset"] for p in parts if how[p["offset"]]["hit_as_large_as_start"]]
    if big:
        out += ["", "One hit can take the whole health, so leaving and being destroyed look alike: %s." % ", ".join(big)]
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
    return out + ["The core tests took %d frames." % report["core_frames"]]


def fight_rows(fights, fps, extra=()):
    return [[f["rec"], f["stage"] + 1, "won" if f["won"] else "not won", "%.0f" % ((f["end"] - f["entrance"]) / fps), pct(f["damage"]), pct(f["left_last"]), pct(f["left_end"]), "%d / %d / %d / %d" % tuple(f["states"][s] for s in ("destroyed", "gone", "fighting", "waiting")), "%.1f" % f["longest_flat_s"]] + [f[k] for k in extra] for f in fights]


FIGHT_HEAD = ["Recording", "Boss", "Result", "Seconds", "Damage done", "Core left at its last damage", "Core left at the end", "Parts destroyed / gone / there / not yet there", "Longest stretch without damage (s)"]


def sections(r, game, proto):
    out = [("Outcome", ["**%s**, by the rule in plan.md." % r["outcome"]] + ["", *["**%s wasn't finished:** %s" % tuple(f) for f in r["failed"]]] * bool(r["failed"]))]
    out.append(("The readout", parts_lines(r["parts"], r["search"]) if r["parts"] else ["The search left no number that passes."]))
    out.append(("The search", search_lines(r["search"])))
    if r["held"]:
        out.append(("The held-out fights", table(FIGHT_HEAD, fight_rows(r["held"]["fights"], game.fps))))
        arms = ["one", "less", "unchanged", "double", "one_without_shots"]
        rows = [[c["rec"], c["at"]] + [("none by %d" % proto.cap if c[a] >= proto.cap else c[a]) if a in c else "" for a in arms] for c in r["held"]["changes"]]
        out.append(("Changing the health in the held-out wins", ["Frames from the savestate to the stage clear.", ""] + table(["Recording", "Frame", "Set to 1", "Lowered by 1", "Unchanged", "Doubled", "Set to 1, no shots"], rows)))
        still = r["held"]["without_shots"]
        gone = r["n"]["left_without_shots"]
        lines = ["%d parts left in these %d games." % (gone, len(still)) if gone else "**No part left in these games, so `leaving_counted` says nothing about leaving.**", ""]
        lines += table(["Recording", "Frames", "Damage counted", "Destroyed", "Gone", "Still there", "Not yet there"], [[q["rec"], q["frames"], pct(q["damage"]), q["destroyed"], q["gone"], q["fighting"], q["waiting"]] for q in still])
        out.append(("The held-out wins played without shots", lines))
    a = r["agents"]
    if a is not None:
        fs = a["fights"]
        lines = ["%d different agent games replayed, %d reach the boss, %d left out." % (a["games"], len(fs), len(a["left_out"]))]
        if fs:
            for what, k in (("Core left at the end", "left_end"), ("Damage done", "damage")):
                v = sorted(f[k] for f in fs)
                lines += ["", "%s: least %s, median %s, most %s." % (what, pct(v[0]), pct(v[len(v) // 2]), pct(v[-1]))]
            lines += [""] + table(FIGHT_HEAD, fight_rows(fs, game.fps))
        out.append(("What agents leave", lines))
    b = r["later"]
    if b is not None:
        lines = []
        if b["second"]:
            lines += ["The first boss's readout on the next boss:", ""] + table([*FIGHT_HEAD, "Follows"], fight_rows(b["second"], game.fps, ("follows",))) + [""]
        if b["search"]:
            lines += ["A search of its own for the next boss:", ""] + search_lines(b["search"]) + [""]
            lines += (parts_lines(b["parts"], b["search"]) if b["parts"] else ["It left no number that passes."]) + [""]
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

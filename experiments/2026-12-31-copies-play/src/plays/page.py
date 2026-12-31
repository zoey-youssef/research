"""What the results page says in words, from `whole.run`'s numbers alone."""

from __future__ import annotations

from . import plan, readings


def signed(d):
    return "no common start" if d is None else "%+.2f (range %+.2f to %+.2f, %d starts)" % (d["value"], d["low"], d["high"], d["starts"])


def top(out, the=plan):
    """The outcome first: both readings, what they change, and the note on copies trained alike."""
    read = out["read"]
    names = {c.name: c.words for c in the.COPIES}
    parked = [names[n] for n, p in read["parked"].items() if p]
    lines = [
        "**Reading 1, the pair at about the same copy number: %s.** Ships lost a minute, %s less %s: %s.%s" % (readings.WORDS1[read["reading1"]], *(names[the.COPIES[i].name] for i in the.PAIR), signed(read["pair"]), " A hint only: a set wasn't finished." if read["hint"]["pair"] else ""),
        "**Reading 2, the gap in the copy number: %s.** %s less %s: %s.%s" % (readings.WORDS2[read["reading2"]], *(names[the.COPIES[i].name] for i in the.GAP), signed(read["gap"]), " A hint only: a set wasn't finished." if read["hint"]["gap"] else ""),
        "**What it changes:** %s" % readings.THEN[read["outcome"]],
        "The comparison the stop made, %s less %s: %s." % (*(names[the.COPIES[i].name] for i in the.STOP), signed(read["stop"])),
        read["note"],
    ]
    if parked:
        lines.insert(2, "**Parks:** %s (at least %.2f of its decisions without a direction, or at least %.2f of its play in one square of 64 by 64 points)." % (", ".join(parked), plan.STILL, plan.SQUARE))
    failed = [names[n] for n, x in out["numbers"].items() if not x["loaded"]]
    if failed:
        lines.append("**Load check failed, not played:** %s." % ", ".join(failed))
    return "\n".join(lines)


def table(out, the=plan):
    """Every set beside the teacher, the parked ship and random play."""
    head = "| Who | Copy number, stored | on the marks' pictures | Games | Ships lost a minute | Reached the mini-boss | Return | No direction | Spread | Most used square |"
    rows, t, p = [head, "|---" * 10 + "|"], out["teacher"], plan.PARKED
    rows.append("| the teacher | 1 | 1 | %d | %.3f | %d of %d | %.1f | %.3f | %.1f | %.2f |" % (t["games"], t["ships_per_min"], t["reached_mini"], t["games"], t["return"], t["still"], t["places"], t["most_used"]))
    for c in the.COPIES:
        r, n = out["rows"][c.name], out["numbers"][c.name]
        if r is None:
            rows.append("| %s | %.3f | %.3f | 0 | not played | | | | | |" % (c.words, n["stored"], n["again"]))
        else:
            rows.append("| %s | %.3f | %.3f | %d | %.3f | %d of %d | %.1f | %.3f | %.1f | %.2f |" % (c.words, n["stored"], n["again"], r["games"], r["ships_per_min"], r["reached_mini"], r["games"], r["return"], r["still"], r["places"], r["most_used"]))
    rows.append("| a ship that never moves and only shoots (earlier run) | | | 100 | %.2f | %d of 100 | %.1f | 1 | 0 | 1 |" % (p["ships_per_min"], p["reached_mini"], p["return"]))
    rows.append("| random play that holds the shot (earlier run) | | | | %.2f | | | | | |" % plan.RANDOM_SHIPS)
    return rows


def unseen(out, the=plan):
    read = out["read"]
    return [
        "On the %d starts that no copy of the first three saw in its training (few games, wide ranges):" % out["unseen"], "",
        "- reading 1's difference: %s" % signed(read["pair_unseen"]), "- reading 2's difference: %s" % signed(read["gap_unseen"]), "- the stop's comparison: %s" % signed(read["stop_unseen"]),
    ]


NOT_SHOWN = [
    "- Every set is one stored copy. Only for today's network at 0.93 were two copies trained alike compared, and only if the time reached them; for the transformer nothing says how much another copy would differ.",
    "- Ships lost a minute is one side of play. A copy can lose as few ships and still get less far: the mini-boss and the return stand beside it, without marks of their own.",
    "- The copies saw 80 or 90 of the 100 starts in their training; the differences on the others are in the section above, from few games.",
    "- One game, Gunhed, and one teacher. Nothing here is about the other games, or about a network trained by playing.",
    "- The parked ship and random play are numbers of earlier runs, not played again here.",
    "- No second run of this is planned, so nothing here was reproduced.",
]

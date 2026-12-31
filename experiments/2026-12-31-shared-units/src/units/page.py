"""What the results page says in words, from `whole.run`'s numbers alone."""

from __future__ import annotations

from . import plan
from .instrument import fmt


def game(g):
    return plan.WORDS.get(g, g)


def pair(p):
    a, b = p.split(" to ")
    return "%s to %s" % (game(a), game(b))


def top(out):
    """The outcome first."""
    if out["stopped"] and "networks" not in out:
        lines = ["**The instrument failed its test, so no network is read.** The ranking by own damage, which carries the reading, failed:"]
        lines += ["- " + w for w in out["instrument"][plan.READ_WITH]["why"]] + [CHANGED]
        return "\n".join(lines)
    lines = []
    if out["stopped"]:
        lines.append("**The instrument failed its test; the readings below are forced, for the smoke only.**")
    else:
        lines.append("**The instrument passed its test** with the ranking by own damage: a game's units are those whose switching off, one at a time, changes its odds most. " + CHANGED)
    for kind, k in out["kinds"].items():
        lines.append("**%s:** %s Switching off reads \"%s\", reading across \"%s\"." % (plan.KIND_WORDS.get(kind, kind).capitalize(), k["words"], k["off"], k["across"]))
    lines.append("These describe what is inside the stored networks. They are no test of transfer, and the marks advise; Zoey decides.")
    return "\n".join(lines)


CHANGED = (
    "The test's middle row was changed on 2026-12-31, after a rehearsal of the made-up network on 4 stored games a game and before any real network was read: \"rises at every step\" became \"no step falls by more "
    "than 0.05\", because the index levels off near 1, and the ranking by own damage carries the reading alone. The wording was chosen with the rehearsal's six rows in view. "
    "For this ranking \"nothing shared\" is 0 by construction and a game's halves pass for any steady ranking, so the middle row is its whole test. The ranking by activity stands beside, without marks."
)


def curve_rows(out):
    """Every pair's made-up curve: what the index reads when a known share of B's odds comes from A's units."""
    shares = ", ".join("%g" % s for s in plan.SHARES)
    rows = ["| From, to | By own damage, at shares %s | The same with sets of a fifth of one teacher's units | By activity (beside) |" % shares, "|---|---|---|---|"]
    own, other = out["instrument"][plan.OWN], out["instrument"][plan.ACTIVITY]
    for p, v in own["known"].items():
        rows.append("| %s | %s | %s | %s |" % (pair(p), " ".join(map(fmt, v)), " ".join(map(fmt, own["known_fifth_of_one"][p])), " ".join(map(fmt, other["known"][p]))))
    rows += ["", "**The index isn't the share.** With half of a game's odds read from another game's units the index can still be near 0, so beside every index of a real network stands the known share at which the made-up network reads the same."]
    return rows


def like(x):
    return "none" if x is None else "0" if x <= 0 else "1 or more" if x >= 1 else "%.2f" % x


def instrument_rows(out):
    rows = ["| Ranking | Nothing shared: largest index (at most %.1f) | Known share: index at shares %s, worst pair | A game's halves: smallest index (at least %.1f) | Silenced (0 by construction) | Passed |" % (plan.NOTHING, ", ".join("%g" % s for s in plan.SHARES), plan.SURELY), "|---|---|---|---|---|---|"]
    for r, t in out["instrument"].items():
        nothing = [v for v in t["nothing"].values() if v is not None]
        halves = [x for gs in t["surely"].values() for v in gs.values() for x in v if x is not None]
        worst = min(t["known"].items(), key=lambda kv: (kv[1][-1] if kv[1][-1] is not None else -1) - (kv[1][0] if kv[1][0] is not None else 1))
        quiet = [abs(v) for v in t["silenced"].values() if v is not None]
        rows.append("| by %s | %s | %s (%s) | %s | %s | %s |" % (r, fmt(max(nothing)) if nothing else "none", " ".join(map(fmt, worst[1])), pair(worst[0]), fmt(min(halves)) if halves else "none", "%.1g" % max(quiet) if quiet else "none", "yes" if t["passed"] else "no"))
    return rows


def switching_rows(out):
    r = out["read_with"]
    rows = ["| Network | From, to | Index | The made-up network reads the same at a share of | Random floor, middle 95% | Untrained floor | Reads | By activity (beside) | A tenth | Two fifths | Set to 0 | Third stage's channels |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    other = plan.OWN if r == plan.ACTIVITY else plan.ACTIVITY
    for name, n in out["networks"].items():
        for p, x in n["switching"][r].items():
            a, b = p.split(" to ")
            floor = [u["switching"][r][p]["index"] for u in out["untrained"].values() if u["switching"][r][p]["index"] is not None]
            mine = a in n["games"] and b in n["games"]
            word = n["off"][r]["pairs"][p] if mine else "(not trained on both)"
            if word == "side by side":
                word = "side by side: no more than the made-up network at a share of %s" % like(n["like_share"][p])
            if mine and p in n["off"][r]["no_untrained_floor"]:
                word += " (neither untrained network has an index here, so it can't read \"shared\")"
            rows.append("| %s | %s | %s | %s | %.2f to %.2f | %s | %s | %s | %s | %s | %s | %s |" % (
                name, pair(p), fmt(x["index"]), like(n["like_share"][p]), x["floor"]["low"], x["floor"]["high"], fmt(max(floor)) if floor else "none", word,
                fmt(n["switching"][other][p]["index"]), fmt(x["tenth"]), fmt(x["two_fifths"]), fmt(x["zero"]), fmt(n["channels"][p]),
            ))
        rows.append("| **%s** | | | | | | **%s** | | | | | |" % (name, n["off"][r]["reading"]))
    return rows


def across_rows(out):
    rows = ["| Network | From, to | Own read-out's area | Across | Carried share | Floors' shares (untrained, untrained, made-up) | Share less the larger floor, 95% range | Reads |", "|---|---|---|---|---|---|---|---|"]
    for name, n in out["networks"].items():
        for p, x in n["across"]["pairs"].items():
            a, b = p.split(" to ")
            mine = a in n["games"] and b in n["games"]
            rows.append("| %s | %s | %.3f | %.3f | %.2f | %s | %+.2f to %+.2f | %s |" % (name, pair(p), x["own"], x["across"], x["share"], ", ".join("%.2f" % f for f in x["floors"]), x["low"], x["high"], x["mark"] if mine else "(not trained on both)"))
        rows.append("| **%s** | | | | | | | **%s** |" % (name, n["across"]["reading"]))
    return rows


def beside_rows(out):
    games = out["games"]
    rows = ["| Network | Units that fire, of %d: %s | The critic's number alone, area: %s |" % (out["units"], ", ".join(map(game, games)), ", ".join(map(game, games))), "|---|---|---|"]
    for name, n in out["networks"].items():
        rows.append("| %s | %s | %s |" % (name, ", ".join(str(n["firing"][g]) for g in games), ", ".join("%.3f" % n["value"][g] for g in games)))
    for name, u in out["untrained"].items():
        rows.append("| %s | %s | |" % (name, ", ".join(str(u["firing"][g]) for g in games)))
    rows += ["", "The floors' own read-outs, area in each game: " + "; ".join("%s %s" % (name, ", ".join("%s %.3f" % (game(g), f[g]) for g in games)) for name, f in out["floors"].items()) + "."]
    return rows


NOT_SHOWN = [
    "- **Transfer.** Units can be shared and a new game still learned no faster.",
    "- **Sharing below the last layer,** but for the third stage's channels, which stand beside without a mark.",
    "- **Sharing that isn't along single units.** A network could mix its games in directions that no set of units shows; then \"side by side\" here would be wrong, and reading across is the only guard.",
    "- **A shared skill.** Reading across shows at most one direction that serves several games, and the networks' one value layer for all games makes that likely.",
    "- **Anything but danger** in reading across: one label, a ship lost within 2 seconds, as the teacher's play met it.",
    "- **The networks on their own play.** The pictures are the teachers'.",
    "- **Cause.** If taught and untaught networks differ, they also differ in how well they play.",
    "- **A second run.** None is planned, so nothing here was reproduced.",
]

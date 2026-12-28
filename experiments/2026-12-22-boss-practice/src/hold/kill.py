"""May `later+kill` train? Stage A of 2026-12-21-boss-survival for its reward (plan.md, "Before training: may the new reward
be used?"): A1, A2 and A5 from `hold.measures`, whose other numbers must come out as they did there, and A6."""

from __future__ import annotations

from scoring import candidates, rules

from . import report, versions

COMPARED = (versions.KILL, versions.OTHER_ARM)
"""The versions A6's games are counted in; the second for comparison only."""
LEAST_OUTLASTED = 30
PASSED, FAILED, FEW = "passed", "failed", "too few outlasted games"
NEXT = {PASSED: "`later+kill` may train.", FAILED: "`later+kill` doesn't train, and goes back to the user. The other two arms go on.", FEW: "`later+kill` doesn't train until the user has decided. The other two arms go on."}


def compare(games):
    """A6 from `boss.practice.run`'s games: {"n", "value": the share in which the outlasted game returns less, "least": the smallest lead of a
    recorded kill, "old": the same share under the old reward}."""
    mine = [g for g in games if "recorded" in g]
    lead = {v: [g["recorded"][v] - g["returns"][v] for g in mine] for v in COMPARED}
    share = lambda xs: sum(x > 1e-9 for x in xs) / len(xs) if xs else None  # noqa: E731
    return {"n": len(mine), "value": share(lead[versions.KILL]), "least": min(lead[versions.KILL], default=None), "old": share(lead[versions.OTHER_ARM])}


def judge(a, a6):
    """(outcome, [why]). ``a``: `hold.measures.everything`'s."""
    known, why = {n: a["rank"][n]["outcome"] for n in candidates.KNOWN_BAD}, []
    if rules.too_weak(known, tuple(known)):
        why.append("A1: the ranking rule rejects none of the rewards known to be bad")
    if a["rank"][versions.KILL]["outcome"] != rules.PASSED:
        why.append("A1: %s" % a["rank"][versions.KILL]["outcome"])
    right = a["stretch"][versions.KILL]["value"]
    if right is None or right < 1:
        why.append("A2: %s, not 1" % ("no pair of a win and a loss" if right is None else "%.4f" % right))
    if a["wins_marked"] < a["wins"] or a["losses_marked"] or not a["wins"] or not a["losses"]:
        why.append("A5: %d of %d wins and %d of %d losses have the kill's points" % (a["wins_marked"], a["wins"], a["losses_marked"], a["losses"]))
    if a6["n"] and a6["value"] < 1:
        why.append("A6: %.4f, not 1; the smallest lead of a recorded kill is %.3f" % (a6["value"], a6["least"]))
    if why:
        return FAILED, why
    if a6["n"] < LEAST_OUTLASTED:
        return FEW, ["A6: %d outlasted games, under %d" % (a6["n"], LEAST_OUTLASTED)]
    return PASSED, []


def metrics(a, a6, make):
    """`report.metrics` with plan.md's names given to the new reward; the stopped run's end in [hold+scored]."""
    out = {}
    for name, m in report.metrics(a, make).items():
        base, _, version = name.partition("[")
        if version == versions.KILL + "]":
            out[base] = m
        elif version or base in ("kill_marker", "hold_share", "scored_share", "made_stops", "rest_elsewhere"):
            out[name] = m
        else:
            out["%s[%s]" % (name, versions.CANDIDATE)] = m
    if a6["n"]:
        out["timeout_below_kill"] = make(a6["value"], "share of outlasted games", a6["n"])
        out["timeout_below_kill[%s]" % versions.OTHER_ARM] = make(a6["old"], "share of outlasted games", a6["n"])
    return out


def opening(a, a6, outcome, why):
    out = ["The new reward on stored games: %s. %s%s" % (outcome, NEXT[outcome], " Why: %s." % "; ".join(why) if why else "")]
    out.append("Passing means only that `%s` may be tried in training. Stored games hold none of the tricks a reward would teach." % versions.KILL)
    return out


def sections(a, a6, games, run):
    value = lambda x, how="%.3f": "-" if x is None else how % x  # noqa: E731
    head = [
        "| # | Metric | Value | Passes when |", "|---|---|---|---|",
        "| A1 | `kill_rank` | %s | \"not rejected\" |" % a["rank"][versions.KILL]["outcome"],
        "| A2 | `stretched_right` | %s | 1 |" % value(a["stretch"][versions.KILL]["value"]),
        "| A5 | `kill_marker` | %d of %d wins, %d of %d losses | all wins, no losses |" % (a["wins_marked"], a["wins"], a["losses_marked"], a["losses"]),
        "| A6 | `timeout_below_kill` | %s of %d outlasted games | 1, of at least %d |" % (value(a6["value"]), a6["n"], LEAST_OUTLASTED),
    ]
    lines = [
        "Practice games of the stopped run's two agents at 5M steps, in the windows they had reached. Return from the start point to the clear, undiscounted, against the recorded kill from the same point.", "",
        "| Agent | Games | Killed | Outlasted | Lost | Cut off | Outlasted returns, `%s` | Recorded kills', `%s` | Outlasted returns, `%s` | Smallest lead |" % (versions.KILL, versions.KILL, versions.OTHER_ARM), "|---" * 10 + "|",
    ]
    for agent in dict.fromkeys(g["agent"] for g in games):
        mine = [g for g in games if g["agent"] == agent]
        there = [g for g in mine if "recorded" in g]
        span = lambda xs: "%.2f to %.2f" % (min(xs), max(xs)) if xs else "-"  # noqa: E731
        count = lambda how: sum(g["how"] == how for g in mine)  # noqa: E731
        lines.append("| `%s` | %d | %d | %d | %d | %d | %s | %s | %s | %s |" % (
            agent, len(mine), count("killed"), count("outlasted"), count("lost"), count("cut off"), span([g["returns"][versions.KILL] for g in there]), span([g["recorded"][versions.KILL] for g in there]), span([g["returns"][versions.OTHER_ARM] for g in there]),
            value(min((g["recorded"][versions.KILL] - g["returns"][versions.KILL] for g in there), default=None))))
    old = [(h, t) for h, t in report.sections(a, run) if not h.startswith(("Stage A: the rule", "A3 and A4"))]
    return [("The new reward: the rule", head), ("A6. Outlasted games against the recorded kill", lines), *old]


def extra(a, a6, games, outcome, why, run):
    old = report.extra(a, run)["stage_a"]
    old.pop("stops")  # `hold`'s, which no arm here has
    return {"scoring": {**{k: v for k, v in old.items() if k not in ("outcome", "why", "hold_rank")}, "outcome": outcome, "why": why, "kill_rank": a["rank"][versions.KILL]["outcome"], "timeout_below_kill": a6, "practice_games": games}}

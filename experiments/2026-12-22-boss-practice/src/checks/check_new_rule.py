"""The rule for the kill arm's reward (A1, A2, A5, A6), on and beside each boundary, and what the results say of it."""

import types

from checks.check_measures import POINTS, everything, games
from checks.tables import GAME
from hold import kill, versions
from scoring import rules

KIND = "hand-worked"
WHAT = "every outcome of the rule for `kill+scored`, on and beside each boundary; A6's share, count and smallest lead; the metrics' names: plan.md's for the new reward, [hold+scored] for the stopped run's; the table"


def practice(n, *, mine=2.0, recorded=3.0, how="outlasted"):
    return [{"agent": "a", "how": how, "returns": {versions.KILL: mine, versions.OTHER_ARM: mine + 1}, **({"recorded": {versions.KILL: recorded, versions.OTHER_ARM: recorded}} if how == "outlasted" else {})} for _ in range(n)]


def planted(**changes):
    a = {"wins": 13, "wins_marked": 13, "losses": 300, "losses_marked": 0, "a1": rules.PASSED, "a2": 1.0, "bad": (rules.DELAY, rules.PASSED), **changes}
    first, score = a["bad"]
    return {**a, "rank": {versions.KILL: {"outcome": a["a1"]}, "first": {"outcome": first}, "score": {"outcome": score}}, "stretch": {versions.KILL: {"value": a["a2"]}}}


def the_rule():
    enough = practice(kill.LEAST_OUTLASTED) + practice(50, how="lost") + practice(3, how="killed")
    one_off, tied = enough + practice(1, mine=3.5), enough + practice(1, mine=3.0)
    cases = [
        (kill.PASSED, 0, {}, enough), (kill.FEW, 1, {}, enough[1:]), (kill.FEW, 1, {}, []), (kill.FAILED, 1, {}, one_off), (kill.FAILED, 1, {}, tied), (kill.FAILED, 1, {}, practice(1, mine=9.0)),
        (kill.FAILED, 1, {"a1": rules.WRONG}, enough), (kill.FAILED, 1, {"a1": rules.NO_PAIRS}, enough), (kill.FAILED, 1, {"a2": 0.9999}, enough), (kill.FAILED, 1, {"a2": None}, enough),
        (kill.FAILED, 1, {"wins_marked": 12}, enough), (kill.FAILED, 1, {"losses_marked": 1}, enough), (kill.FAILED, 1, {"wins": 0, "wins_marked": 0}, enough), (kill.FAILED, 1, {"losses": 0}, enough),
        (kill.FAILED, 1, {"bad": (rules.PASSED, rules.PASSED)}, enough), (kill.PASSED, 0, {"bad": (rules.PASSED, rules.WRONG)}, enough), (kill.FAILED, 4, {"a1": rules.WRONG, "a2": 0.5, "losses_marked": 2}, one_off),
    ]
    for want, reasons, change, played in cases:
        got, why = kill.judge(planted(**change), kill.compare(played))
        assert (got, len(why)) == (want, reasons), (change, got, why)
    a6 = kill.compare(one_off)
    assert (a6["n"], a6["least"]) == (31, -0.5) and abs(a6["value"] - 30 / 31) < 1e-12 and a6["old"] == 0 and kill.compare([])["value"] is None, a6
    return len(cases)


def written():
    a, played = everything(games()), practice(4) + practice(2, how="lost")
    a6 = kill.compare(played)
    outcome, why = kill.judge(a, a6)
    got = kill.metrics(a, a6, lambda value, unit, n, ci=None: (value, n))
    assert got["stretched_right"][0] == a["stretch"][versions.KILL]["value"] and got["stretched_right[hold+scored]"] == (1.0, 20) and got["timeout_below_kill"] == (1.0, 4) and got["kill_marker"] == (1.0, 6), got
    assert "stretched_right[kill+scored]" not in got and got["agree_boss"][0] == a["rank"][versions.KILL]["metrics"]["agree_boss"]["value"] and got["agree_boss[hold+scored]"][0] == a["rank"]["hold+scored"]["metrics"]["agree_boss"]["value"]
    run = types.SimpleNamespace(game=GAME, stages=types.SimpleNamespace(seconds={"replay": 1.0}))
    parts = {h: "\n".join(x) for h, x in kill.sections(a, a6, played, run)}
    assert "| A6 | `timeout_below_kill` | 1.000 of 4 outlasted games |" in parts["The new reward: the rule"] and "| `a` | 6 | 0 | 4 | 2 | 0 | 2.00 to 2.00 | 3.00 to 3.00 | 3.00 to 3.00 | 1.000 |" in "\n".join(parts.values())
    more = kill.extra(a, a6, played, outcome, why, run)["scoring"]
    assert more["outcome"] == outcome and more["timeout_below_kill"] == a6 and len(more["practice_games"]) == 6 and "stops" not in more
    assert kill.opening(a, a6, outcome, why)[0].startswith("The new reward on stored games: %s. " % outcome)
    # With a kill's own points the win keeps its bonus, and ranks as it does in the other arm.
    b = everything([{**g, "table": more_points(g["table"])} if g["id"] == "win" else g for g in games()], points=POINTS + 10_000)
    assert b["stretch"][versions.KILL]["value"] == b["stretch"][versions.OTHER_ARM]["value"] == 1.0 > a["stretch"][versions.KILL]["value"] and b["rank"][versions.KILL]["outcome"] == b["rank"][versions.OTHER_ARM]["outcome"]


def more_points(table):
    import copy

    t = copy.deepcopy(table)
    score = t.columns.index("score")
    at = max(i for i in range(1, len(t)) if t.rows[i, score] - t.rows[i - 1, score] == POINTS)
    t.rows[at:, score] += 10_000
    return t


def run(smoke):
    n = the_rule()
    written()
    return "%d cases" % n

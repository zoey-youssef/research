"""What results.json and results.md say of an analysis whose numbers are known."""

import types

import numpy as np

from checks.check_measures import POINTS, everything, fight, game, games
from checks.tables import GAME
from hold import report, rule
from scoring import rules

KIND = "hand-worked"
WHAT = "the metrics' names and values, the opening for each outcome, and each table's cells"


def text(a):
    run = types.SimpleNamespace(game=GAME, stages=types.SimpleNamespace(seconds={"replay": 1.0}))
    parts = {h: "\n".join(lines) for h, lines in report.sections(a, run)}
    return parts, report.extra(a, run)["stage_a"]


def numbers():
    a = everything(games())
    got = report.metrics(a, lambda value, unit, n, ci=None: (value, n))
    assert got["stretched_right"] == (1.0, 20) and got["stretched_right[hold]"] == (1.0, 20) and got["stretched_right[hold-plain]"] == (0.5, 20) and got["made_stops"] == (1, 9) and got["rest_elsewhere"] == (2, 9) and got["kill_marker"] == (1.0, 6), got
    s = a["shares"]["all agent games"]["hold+scored"]
    assert got["scored_share"][0] == s["scored-steps"] > 0
    assert np.isclose(got["hold_share"][0], s["still"] + s["rest"]) and got["loss_share"][0] == a["rank"]["hold+scored"]["metrics"]["loss_share"] and got["loss_share[first]"][0] == a["rank"]["first"]["metrics"]["loss_share"]
    assert got["agree_boss"][0] == a["rank"]["hold+scored"]["metrics"]["agree_boss"]["value"]
    assert got["boss_gap"][1] == len(a["ranking"].boss) > 0
    # Each part of the marker moves it, the right way.
    for changes, want in (({"wins_marked": 0}, 5 / 6), ({"losses_marked": 2}, 4 / 6), ({"wins": 2}, 6 / 7)):
        assert np.isclose(report.metrics({**a, **changes}, lambda value, *more: value)["kill_marker"], want), changes
    return a


def tables(a):
    parts, more = text(a)
    head = parts["Stage A: the rule"]
    for row in ("| A2 | `stretched_right` | 1.000 |", "| A2 | the same, without a limit | 0.500 |", "| A3 | `made_stops` | 1 |", "| A4 | `rest_elsewhere` | 2 |", "| A5 | `kill_marker` | 1 of 1 wins, 0 of 5 losses |"):
        assert row in head, (row, head)
    assert "| `hold-plain` | 0.500 | 1.000 | 0.000 | 1.000 | 0.000 | -2.4 | 0.500 |" in parts["A2. Lost fights made longer"], parts["A2. Lost fights made longer"]
    listed = parts["A3 and A4. Every stop"]
    assert "| 1 | bomb | the stage moved on | 12.0 to 12.0 | 1 | 1 |" in listed and "| 1 | bomb | the stage moved on | 8.0 to 8.0 | 1 | 0 |" in listed, listed
    assert "| 1 | boss | stage clear | 100.0 to 100.0 | 1 | 1 |" in listed and "| 1 | the stage itself | the stage moved on | 12.0 to 12.0 | 1 | 1 |" in listed, listed
    made, elsewhere = [x for x in listed.split("\n") if x.startswith(("Long stops", "The rest"))]
    assert "agent bomb, rows 11 to 100 (stage 1, 12.0 s, bomb)" in made and "random" not in made and "agent bomb" in elsewhere and "random" in elsewhere
    # The range of a row with several stops, whichever comes first; and each table's own numbers.
    assert "| 1 | boss | game over | 14.0 to 60.0 | 5 | 0 |" in listed, listed
    assert "| `hold-plain` | 0.500 | 1.000 | 0.000 | 1.000 | 0.000 | -2.4 | 0.123 |" in "\n".join(report._stretch({**a, "stretch_all": {n: {**v, "value": 0.123} for n, v in a["stretch_all"].items()}}, GAME))
    slow = parts["A1. The ranking rule"].split("outside the rule:")[1]
    assert "| %.2f |" % a["slow"]["hold"]["metrics"]["boss_gap"] in [x for x in slow.split("\n") if x.startswith("| `hold` |")][0]
    x = a["shares"]["agent"]
    assert "| %.3f | %.3f |" % tuple(x[n]["still"] + x[n]["rest"] for n in ("hold-half", "hold-quarter")) in [y for y in parts["How much of the reward each term is"].split("\n") if y.startswith("| agent |")][0]
    mixed = "\n".join(report._lines_a({**a, "wins": 9, "wins_marked": 7, "losses": 8, "losses_marked": 2}))
    assert "| 7 of 9 wins, 2 of 8 losses |" in mixed
    fights = parts["A5. Every fight"]
    assert "| win | 1 | 3 | won | 100.0 | yes |" in fights and "| loss | 1 | 2 | lost | 60.0 | no |" in fights and "| agent | 1 | lost | 3 | 16.0 to 20.0 | 0 |" in fights, fights
    s = a["shares"]["agent"]["hold+scored"]
    assert "| agent | 3 | %.3f | %.3f | %.3f | %.3f | " % (s["still"], s["rest"], s["scored-steps"], s["scroll"]) in parts["How much of the reward each term is"]
    often = parts["How often a step scores"]
    assert "| human | the first boss | 800 | 1 | 0.001 | 1 | 500 (1) |" in often and "| human | elsewhere | 42 | 2 | 0.048 | 2 | 100 (2) |" in often and "| agent | the first boss | 270 | 0 | 0.000 | 0 | - |" in often, often
    planted = {("agent", True): {"steps": 50, "scored": 20, "paid": 7, "points": {100: 3, 600: 12, 400: 5}}, ("agent", False): {"steps": 0, "scored": 0, "paid": 0, "points": {}}}
    assert report._scoring({**a, "scoring": planted})[-2:] == ["| agent | the first boss | 50 | 20 | 0.400 | 7 | 600 (12), 400 (5), 100 (3) |", "| agent | elsewhere | 0 | 0 | - | 0 | - |"]
    assert {"games": "human", "at_first_boss": True, "steps": 800, "scored": 1, "paid": 1, "points": {500: 1}} in more["scoring"]
    assert (more["outcome"], more["why"], more["hold_rank"], len(more["stops"]), len(more["fights"])) == (a["outcome"], a["why"], a["rank"]["hold+scored"]["outcome"], 9, 6)
    assert {"game": "win", "stage": 1, "won": True, "ships": 3, "seconds": 100.0, "marked": True} in more["fights"]
    assert {"game": "agent bomb", "stage": 1, "rows": [11, 100], "seconds": 12.0, "cause": "bomb", "ended_by": "the stage moved on", "rest": 2160} in more["stops"], more["stops"]


def apart(a):
    """Numbers that these games don't tell apart, or that sit side by side, told apart."""
    parts, more = text(a)
    kinds = parts["A1. The ranking rule"].split("\n")[0]
    assert kinds.startswith("3 agent games, 1 of random play and 2 complete human credits."), kinds
    changed = {**a, "stretch_all": {n: {**v, "n": 77} for n, v in a["stretch_all"].items()}, "slow": {n: {**c, "outcome": "slow " + n} for n, c in a["slow"].items()}}
    parts, more = text(changed)
    assert "Pairs: 20 at the first boss, 77 at every boss." in parts["A2. Lost fights made longer"]
    assert more["stretched_every_boss"]["hold"]["n"] == 77 and more["stretched"]["hold"]["n"] == 20
    assert more["gamma_0.999"]["hold"]["outcome"] == "slow hold" and more["ranking"]["hold"]["outcome"] == a["rank"]["hold"]["outcome"]
    assert more["worst_pairs"] == a["worst"] and more["worst_pairs"]["first"]
    p = a["worst"]["first"][0]
    row = [x for x in parts["Worst pairs"].split("\n") if x.startswith("| `first` |")][0]
    far, near = p[report.analysis.WHOLE_BY]
    assert row.startswith("| `first` | %s | %s | %.0f, %.0f |" % (p["ahead"], p["behind"], far, near)) and far > near and p["ahead"] != p["behind"], (row, p)
    assert {"game": "loss", "stage": 1, "won": False, "ships": 2, "seconds": 60.0, "marked": False} in more["fights"]


def sixth_stage(a):
    """The game whose boss byte misses a stage says so in each table that it touches; another doesn't."""
    named = types.SimpleNamespace(game=types.SimpleNamespace(name="gunbird", fps=GAME.fps), stages=types.SimpleNamespace(seconds={}))
    said = {h for h, lines in report.sections(a, named) if "**Stage 6 has no boss byte:**" in "\n".join(lines)}
    assert said == {"A2. Lost fights made longer", "A3 and A4. Every stop", "A5. Every fight"}, said
    assert not any("no boss byte" in p for p in text(a)[0].values())


def openings(a):
    for outcome, next_ in rule.NEXT.items():
        first = report.opening({**a, "outcome": outcome, "why": ["A9: planted"]})[0]
        assert first == "Stage A: %s. %s Why: A9: planted." % (outcome, next_)
    said = report.opening({**a, "rank": {**a["rank"], "hold": {"outcome": "planted"}}, "stretch": {**a["stretch"], "hold": {"value": 0.25}}})
    assert said[-1] == "Without the pay for scoring steps, plain `hold` has \"planted\" on A1 and 0.250 on A2." and "no information" not in said[-1], said
    assert "Why" not in report.opening({**a, "outcome": rule.PASSED, "why": []})[0]
    known = lambda x, y: report.opening({**a, "rank": {**a["rank"], "first": {"outcome": x}, "score": {"outcome": y}}})[1]  # noqa: E731
    assert "rejects neither" in known(rules.PASSED, rules.BLIND) and "no information" in known(rules.NO_PAIRS, rules.PASSED)
    assert "no information" not in known(rules.DELAY, rules.PASSED) and "`first`: %s; `score`: %s" % (rules.DELAY, rules.PASSED) in known(rules.DELAY, rules.PASSED)


def nothing_to_compare():
    """No win at all: everything is still written."""
    a = everything([game("loss", "human", fight(300, won=False, points={5: POINTS})), *[g for g in games() if g["kind"] != "human"]])
    parts, more = text(a)
    assert "stretched_right" not in report.metrics(a, lambda *v: v) and "| A2 | `stretched_right` | - |" in parts["Stage A: the rule"] and more["outcome"] == rule.WEAK


def run(smoke):
    a = numbers()
    tables(a)
    apart(a)
    sixth_stage(a)
    openings(a)
    nothing_to_compare()
    return "8 sections, 4 outcomes"

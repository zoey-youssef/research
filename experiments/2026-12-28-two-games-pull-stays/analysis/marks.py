"""This plan's readings (plan.md, "Success criteria"), as fixed there; written while the runs trained, before their first test game. Standard library only. `python3 analysis/marks.py check` tries the rules on the stored run and on made-up numbers.

The numbers that the others stand for are the plan's own, with two decimals. `close_calls` says where the stored run's unrounded ones would read otherwise."""

import itertools
import json
import sys

M = 1_000_000
STORED = {"gunhed": {"10M": (1.47, 1.92), "20M": (1.51, 1.29)}, "gunbird": {"10M": (1.66, 2.18), "20M": (1.69, 1.78)}}
"""The stored pair, whose pull ended: ships lost a minute, by game and frames of it."""
EXACT = {"gunhed": {}, "gunbird": {}}
"""The same with four decimals; `exact` fills it from 2026-12-27-two-games-taught/results.json."""
TEACHERS = {"gunhed": (.93, 1.01), "gunbird": (1.32, 1.33)}
SHARE, SLACK = .85, 1e-9
REACH, PASS = 30, 10
"""Of 100 games: those in which both agents must reach Gunhed's first mini-boss to have held, and pass it to be better than their teachers."""
CLOSE, AWAY = .35, .40
LAST = M
"""The distance to the teacher is read over so many frames of Gunhed before a mark."""


def exact(results):
    m = json.load(open(results, encoding="utf-8"))["metrics"]
    for g, k in itertools.product(EXACT, ("10M", "20M")):
        EXACT[g][k] = tuple(m["ships_per_min[%s, taught agent %d, %s]" % (g, a, k)]["value"] for a in (1, 2))


def lower(a, b):
    return sum(a) <= SHARE * sum(b) + SLACK and max(a) < min(b)


def against(a, b):
    return "lower" if lower(a, b) else "higher" if lower(b, a) else "between"


def held(ships, reached, stored):
    """Gunhed at one mark."""
    low, far = lower(ships, stored), [r >= REACH for r in reached]
    return "held" if low and all(far) else "lost" if not low and not any(far) else "unclear"


def drop(first, last, stopped):
    """Mark 1. ``last``: None if there are no games at 20M; ``stopped``: whether the run stopped itself."""
    if first == "lost" and (last == "lost" or stopped):
        return "comes anyway"
    return {("held", "held"): "stays away", ("held", "lost"): "comes later"}.get((first, last), "not readable")


def teachers(game, ships, passed=None):
    """Mark 2, at 20M."""
    said = against(ships, TEACHERS[game])
    if said == "higher":
        return "worse"
    return "better" if said == "lower" and (game != "gunhed" or all(p >= PASS for p in passed)) else "level"


def distance(rows, mark, game="gunhed"):
    """The distance to the teacher over the `LAST` frames of ``game`` before ``mark``, as a share of what even buttons would have. ``rows``: an agent's curve.jsonl. None if it wasn't taught there or the log isn't whole."""
    own = [r["by_game"][game] for r in rows]
    step = own[1]["frames"] - own[0]["frames"]
    mine = [x for x in own if mark - LAST < x["frames"] <= mark]
    if not mine or mine[-1]["frames"] + step <= mark or mine[0]["frames"] - step > mark - LAST or any(x.get("pull_distance") is None for x in mine):
        return None
    return sum(x["pull_distance"] for x in mine) / sum(x["pull_even"] for x in mine)


def near(shares):
    if None in shares:
        return "unknown"
    return "close" if max(shares) <= CLOSE else "away" if min(shares) >= AWAY else "between"


MEANS = {
    ("stays away", "close"): "They are held at the teachers' level. Whether they would keep it alone stays open.",
    ("stays away", "away"): "They keep the level with choices of their own.",
    ("comes", "close"): "The pull held the choices, and the ships were lost all the same: something else wears the skill down.",
    ("comes", "away"): "A quarter is too weak to hold them. That says nothing about a stronger pull.",
}


def proposal(said, far, better):
    if said == "not readable":
        return "No training from this alone. Seeds 3 and 4 of both kinds would be the way to know, and Zoey weighs their hours."
    if said == "stays away":
        return "First go on with the pull as it is to 40M frames of each game." if better else "Let go: go on from the stored states with a slow fade to 0, beside the same agents with the pull kept."
    if far == "unknown":
        return "None yet: the distance to the teachers is missing."
    return {"close": "No other pull for now. Look at the critic and the learning rate, from the stored logs first.",
            "away": "One run with a floor of a half, from the state stored at 5M frames."}.get(far, "Compare the stored states' choices where ships are lost; no training.")


def read(games, shares, stopped=False, stored=STORED):
    """All of the plan's readings. ``games``: {game: {mark: {"ships", "reached", "passed": of both agents}}}, without 20M if the run stopped itself; ``shares``: {mark: `distance` of both agents in Gunhed}."""
    hed, bird = games["gunhed"], games["gunbird"]
    at = {k: held(x["ships"], x["reached"], stored["gunhed"][k]) for k, x in hed.items()}
    said = drop(at["10M"], at.get("20M"), stopped)
    last = "20M" if "20M" in hed else "10M"
    out = {"gunhed": at, "drop": said, "gunbird": {k: against(x["ships"], stored["gunbird"][k]) for k, x in bird.items()},
           "teachers": {g: teachers(g, x["20M"]["ships"], x["20M"].get("passed")) for g, x in games.items() if "20M" in x},
           "distance": {k: near(v) for k, v in shares.items()}}
    # a drop that came later is judged where it had come, at 20M; so is one that stays away
    far = out["distance"].get(last, "unknown")
    out["means"] = MEANS.get(("comes" if said.startswith("comes") else said, far), "No cause is named.")
    out["proposal"] = proposal(said, far, "better" in out["teachers"].values())
    out["warning"] = "The pull costs something in Gunbird: one strength doesn't fit both games." if out["gunbird"].get("20M") == "higher" else None
    return out


def close_calls(games, shares, stopped=False):
    """What would read otherwise against the stored run's unrounded numbers: {key: (as fixed, unrounded)}."""
    a, b = (read(games, shares, stopped, s) for s in (STORED, EXACT))
    return {k: (a[k], b[k]) for k in a if a[k] != b[k]}


def check():
    # the thresholds that plan.md's tables print
    for (g, k), mean, both in ((("gunhed", "10M"), 1.44, 1.47), (("gunhed", "20M"), 1.19, 1.29), (("gunbird", "10M"), 1.63, 1.66), (("gunbird", "20M"), 1.47, 1.69)):
        s = STORED[g][k]
        assert round(SHARE * sum(s) / 2, 2) == mean and min(s) == both, (g, k)
        assert lower((mean - .01,) * 2, s) and not lower((mean + .01,) * 2, s) and not lower((.5, both), s), (g, k)
    assert [round(SHARE * sum(s) / 2, 2) for s in TEACHERS.values()] == [.82, 1.13]
    good, bad = (dict(ships=(1.04, 1.03), reached=(46, 43), passed=(3, 3)), dict(ships=(1.5, 1.6), reached=(10, 2), passed=(0, 0)))
    half = dict(ships=(1.04, 1.03), reached=(46, 29), passed=(0, 0))
    bird = {"10M": dict(ships=(1.5, 1.6)), "20M": dict(ships=(1.6, 1.7))}
    near_, far_, mid = {"10M": (.25, .29), "20M": (.3, .35)}, {"10M": (.44, .42), "20M": (.40, .5)}, {"10M": (.3, .42), "20M": (.36, .39)}
    r = lambda a, b, s=near_, stop=False, birds=bird: read({"gunhed": {"10M": a, **({"20M": b} if b else {})}, "gunbird": birds}, s, stop)  # noqa: E731
    want = [((good, good), "stays away"), ((good, bad), "comes later"), ((bad, bad), "comes anyway"), ((bad, good), "not readable"), ((half, good), "not readable"), ((good, half), "not readable"), ((bad, half), "not readable")]
    for x, w in want:
        assert r(*x)["drop"] == w, (x, w)
    assert r(bad, None, stop=True)["drop"] == "comes anyway" and r(good, None, stop=True)["drop"] == r(half, None, stop=True)["drop"] == "not readable"
    assert [r(good, good, s)["means"].split()[1] for s in (near_, far_)] == ["are", "keep"] and r(good, good, mid)["means"] == "No cause is named."
    assert "floor of a half" in r(bad, bad, far_)["proposal"] and "critic" in r(bad, bad, near_)["proposal"] and "no training" in r(bad, bad, mid)["proposal"]
    assert near((.35, .2)) == "close" and near((.40, .6)) == "away" and near((.35, .40)) == near((.36, .3)) == "between" and near((None, .2)) == "unknown"
    assert teachers("gunhed", (.8, .8), (10, 10)) == "better" and teachers("gunhed", (.8, .8), (10, 9)) == "level" and teachers("gunhed", (1.3, 1.2), (0, 0)) == "worse"
    assert teachers("gunbird", (1.1, 1.1)) == "better" and teachers("gunbird", (1.0, 1.32)) == "level"
    assert "40M" in r({**good, "ships": (.8, .8)}, {**good, "ships": (.8, .8), "passed": (12, 11)})["proposal"] and "Let go" in r(good, good)["proposal"]
    assert r(good, good, birds={**bird, "20M": dict(ships=(2.2, 2.3))})["warning"] and not r(good, good)["warning"]
    assert r(bad, bad, {"10M": (None, .3), "20M": (None, .3)})["proposal"].startswith("None yet")
    print("the rules: ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        check()

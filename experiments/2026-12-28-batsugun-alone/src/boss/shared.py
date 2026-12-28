"""This experiment's readings (plan.md, "Success criteria"): the ships that both agents lose a minute in the training logs against the stored agents that learned the same game from nothing, the frames that the
start saved, and the early stop. ``alone.json`` beside this file holds what the four stored agents' logs say, by stretches of `STEP` frames (stored.py made it from them). Standard library only."""

from __future__ import annotations

import json
import os

from . import progress

M = 1_000_000
STEP = 2 * M
FPS = {"gunbird": 59.29, "gunhed": 59.82}
"""Pictures a second, as `scoring.game` has them."""
PARTS = ("before", "at", "after")
EARLY, AT = 6 * M, 10 * M
"""The ends of the two stretches with marks: 4M to 6M, and 8M to 10M, which is the main one."""
MARKS = {"gunbird": {EARLY: (2.24, 3.03), AT: (2.15, 2.91)}, "gunhed": {EARLY: (1.33, 1.80), AT: (1.30, 1.75)}}
"""{game: {the end of a stretch: (it helps when both agents lose at most so many ships a minute, it hurts when both lose at least so many)}}: 15% either way of the stored pair's mean."""
HELPS, HURTS, UNCLEAR, SHORT = "helps", "hurts", "unclear", "a short head start"
DISAGREE, TRIGGER, PARKS = "unclear: the logs and the test games disagree", "helps, not shown to be more than the trigger", "helps, perhaps only by parking"
WAITS = "helps, if the test games of the stored agents agree"
"""All but the first two count as unclear. `WAITS`: the games with the shot held aren't all there yet."""
MORE = ("gunhed",)
"""The game that needs more than the logs to count as a help (`reading`)."""
HELD_MOST = 0.90
"""With the shot held for both, the new pair must lose at most this share of the stored pair's ships."""
STORED_TESTS = {"gunhed": (1.5163, 1.4796)}
"""The stored agents' ships lost a minute in their 100 normal test games at `AT`."""
STORED_NETS = {"gunhed": ("62a1abcd2cdb41aaa372414a5f61f715", "e9fb9ef0d9d040a8960a0b449316d624")}
"""Those agents' snapshots at `AT`, seed 1 and 2: the games with the shot held must be theirs."""
STILL_UNDER, PLACES_OVER = 0.24, 24.0
"""An agent parks unless it takes under so large a share of its decisions without a direction, and its places spread by over so many points (`boss.parking`): a quarter beyond the most extreme of the stored
agents' at 10M, 20M, 40M, 60M and 80M frames, 0.195 and 29.9."""
SLACK = 1e-9
LUCK = {"5.5%": 0.055, "11%": 0.11}
"""The luck between agents trained alike, as a share of the ships lost a minute (our own pairs), and twice that."""
FOR_PLANNING = ("gunbird",)
"""Gunhed's stored curve is too flat for its frames saved to be used."""


def mark(game, at, values):
    """What both agents' ships lost a minute say in the stretch that ends at ``at``."""
    if len(values) != 2 or any(v is None for v in values):
        raise ValueError("two agents are needed")
    helps, hurts = MARKS[game][at]
    return HELPS if all(v <= helps + SLACK for v in values) else HURTS if all(v >= hurts - SLACK for v in values) else UNCLEAR


def reading(game, early, main, tests=None, parked=None, held=None):
    """The plan's reading. ``early``, ``main``: both agents' ships lost a minute in the two stretches of the logs. The rest is for `MORE` only and at `AT`: ``tests``, the same in their normal test games; ``parked``,
    [(share of decisions without a direction, spread of the places)] of both; ``held``, None or the new pair's and the stored pair's ships with the shot held. What follows the logs only turns "helps" or
    "hurts" into something that counts as unclear."""
    says = mark(game, AT, main)
    if says == UNCLEAR:
        return SHORT if mark(game, EARLY, early) == HELPS else UNCLEAR
    if game not in MORE:
        return says
    if (sum(tests) < sum(STORED_TESTS[game])) != (says == HELPS):
        return DISAGREE
    if says == HURTS:
        return says
    if any(still >= STILL_UNDER or places <= PLACES_OVER for still, places in parked):
        return PARKS
    if held is None:
        return WAITS
    new, stored = (sum(x) / 2 for x in held)
    return HELPS if new <= HELD_MOST * stored + SLACK else TRIGGER


def stretches(feed, fps, step=STEP):
    """[{"to": the frames at its end, "ships": lost a minute of play, "return": a game's, "games"}] of the whole stretches, with every line, of a run's feed.jsonl of one game (`progress.of_game`)."""
    gaps = [b["frames"] - a["frames"] for a, b in zip(feed, feed[1:])]
    out, line, there = [], max(set(gaps), key=gaps.count) if gaps else 0, {r["frames"] for r in feed}
    for k in range(1, (feed[-1]["frames"] + line) // step + 1 if line else 1):
        rows = [r for r in feed if (k - 1) * step < r["frames"] <= k * step]
        if not there.issuperset(range(((k - 1) * step // line + 1) * line, k * step + 1, line)):  # a line is missing
            continue
        add = lambda what, rows=rows: sum(r["counted"].get(what + p, 0) for r in rows for p in PARTS)  # noqa: E731
        n, frames = sum(r["games"]["games"] for r in rows), add("frames_")
        if frames:
            out.append({"to": k * step, "ships": add("ships_") / (frames / fps / 60), "return": sum(r["games"]["return"] for r in rows) / n if n else None, "games": n})
    return out


def mean_curve(alone):
    """[(the end of a stretch, both stored agents' mean ships lost a minute in it)]."""
    return [(a["to"], (a["ships"] + b["ships"]) / 2) for a, b in zip(*alone)]


def price(level, alone, own):
    """How many frames the stored pair needed to get as good as ``level`` ships lost a minute, which the new pair has at ``own`` frames. {"5.5%": {"from", "to", "none"}, "11%": likewise}: from the first
    stretch in which the stored pair's mean is within that much luck of the level, to the first in which it is better than the level by as much; None when it never was by the end of its log. "none": whether
    the range contains ``own``, and so shows no saving. ``alone``: both stored agents' `stretches`."""
    curve, out = mean_curve(alone), {}
    for name, luck in LUCK.items():
        low, high = (next((to for to, ships in curve if ships <= level * k + SLACK), None) for k in (1 + luck, 1 - luck))
        out[name] = {"from": low, "to": high, "none": low is not None and low <= own and (high is None or own <= high)}
    return out


def by_luck(game, at):
    """What `price` says at ``at`` frames of a new pair that is exactly as good as the stored one."""
    return price(dict(mean_curve(stored()[game]))[at], stored()[game], at)


def words(p):
    """One range of `price` as a phrase."""
    m = lambda f: "%dM" % (f // M)  # noqa: E731
    if p["from"] is None:
        return "more than the stored logs have"
    return "%s to %s frames%s" % (m(p["from"]), "over 80M" if p["to"] is None else m(p["to"]), ", which shows no saving" if p["none"] else "")


def stored():
    """{game: [the `stretches` of each agent that learned it from nothing]}."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "alone.json"), encoding="utf-8") as f:
        return json.load(f)


def levels(game, feeds, at):
    """[each agent's ships lost a minute in the stretch that ends at ``at``], None for one whose log isn't whole there."""
    return [next((s["ships"] for s in stretches(progress.of_game(f, game), FPS[game], STEP) if s["to"] == at), None) for f in feeds]


def stops(game, feeds):
    """The early stop, from both agents' training logs: None before both are whole up to `AT`, else {"stop", "why"}."""
    found = levels(game, feeds, AT)
    if None in found:
        return None
    return {"stop": mark(game, AT, found) == HURTS, "why": "from 8M to 10M frames the agents lost %.2f and %.2f ships a minute; both at %.2f or more is the mark" % (*found, MARKS[game][AT][1])}


class Swapped(ValueError):
    """Files of another pair, game or agent than the reading is about."""


class Differs(ValueError):
    """A stored game went otherwise when it was played again: the stored numbers can't be compared with."""


def same_pair(path, game, pair=None):
    """Raises `Swapped` unless the training's status file at ``path`` is of the pair that learns ``game``, begun from the networks that the plan names. ``pair``: its name, if known."""
    from . import start

    got = progress.read_json(path) if os.path.exists(path) else {}
    want = next((p, {r: n.snapshot_id for r, n in x.nets.items()}) for p, x in start.PAIRS.items() if x.learns == game)
    if (got.get("pair"), got.get("begun_from")) != want or got.get("games") != [game] or pair not in (None, want[0]):
        raise Swapped("the training in %s is of pair %s, %s, not of the pair that learns %s" % (os.path.basename(os.path.dirname(path)), got.get("pair"), got.get("games"), game))


def settle(ctx, of, found, fresh, *, held=None):
    """Writes ``read/<arm>-<mark>.json`` for each test mark at which both agents' games are there. ``found``: {(run, mark): summary}. ``held``: a function, mark -> `reading`'s ``held`` or None.
    Returns {a mark whose reading waits: why}. Raises `Swapped` for files of another pair."""
    from . import settings

    game = ctx.spec.game
    if game not in MARKS:  # the smoke's
        return {}
    same_pair(of.path("status.json"), game)
    late = {}
    for arm in dict.fromkeys(a for a, _ in ctx.scale.runs):
        runs = [settings.run_name(a, s) for a, s in ctx.scale.runs if a == arm]
        for at in ctx.scale.tests:
            name = settings.mark_name(at)
            pair, path = [found.get((r, name)) for r in runs], ctx.path("read", "%s-%s.json" % (arm, name))
            if None in pair:
                continue
            if any(s["game"] != game for s in pair):
                raise Swapped("test games of %s among those of %s" % ([s["game"] for s in pair], game))
            more = at == AT and game in MORE
            try:
                both = held(name) if held and more else None
            except Differs as e:
                late[name] = str(e)
                if os.path.exists(path):  # read before the stored games were played again
                    os.remove(path)
                continue
            of_what = [s["snapshot_id"] for s in pair] + ([] if both is None else ["held " + " ".join("%.6f" % x for two in both for x in two)])
            if not fresh(path, of_what):
                continue
            feeds = [progress.read_jsonl(os.path.join(of.run_dir(r), "feed.jsonl")) for r in runs]
            got = {k: levels(game, feeds, k) for k in (*MARKS[game], at) if k <= at}
            if any(None in v for v in got.values()):
                late[name] = "a training log isn't whole up to there"
                continue
            tests = [s["ships_per_min"] for s in pair]
            parked = [(s["parking"]["still"], s["parking"]["places"]) for s in pair] if more else None
            says = reading(game, got[EARLY], got[AT], tests, parked, both) if at == AT else None
            if says == WAITS:
                late[name] = "games with the shot held are missing"
            progress.write_json(path, {
                "arm": arm, "mark": name, "game": game, "own_frames": at, "of": of_what, "ships": tests, "stored_ships": STORED_TESTS.get(game) if at == AT else None, "reading": says, "parked": parked, "held": both,
                "levels": [{"to": k, "ships": v, "alone": [next(x["ships"] for x in a if x["to"] == k) for a in stored()[game]], "price": price(sum(v) / 2, stored()[game], k), "by_luck": by_luck(game, k)} for k, v in sorted(got.items())],
            })
    return late


def told(r):
    """A reading in words."""
    each = "; ".join("%dM to %dM: %.2f and %.2f ships lost a minute in training, from nothing %.2f and %.2f" % ((x["to"] - STEP) // M, x["to"] // M, *x["ships"], *x["alone"]) for x in r["levels"])
    last = r["levels"][-1]
    more = " As good as from nothing after %s (with twice the luck: %s); with no effect at all this would say %s.%s" % (
        words(last["price"]["5.5%"]), words(last["price"]["11%"]), words(last["by_luck"]["5.5%"]), "" if r["game"] in FOR_PLANNING else " Not used for planning: the stored curve is too flat.")
    if r["parked"]:
        more += " Decisions without a direction: %.0f%% and %.0f%%; its places spread by %.0f and %.0f points." % (*(100 * x[0] for x in r["parked"]), *(x[1] for x in r["parked"]))
    if r["held"]:
        more += " With the shot held: %.2f and %.2f, the stored agents %.2f and %.2f." % (*r["held"][0], *r["held"][1])
    return "%s after %s frames, begun from the other game's agents: %s. %s.%s Two agents give a lead, not a finding." % (r["game"].capitalize(), r["mark"], r["reading"] or "no mark here", each, more)

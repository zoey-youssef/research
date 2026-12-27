"""This experiment's readings (plan.md, "Success criteria"): each game's ships lost a minute against the agents that learned that game alone, and the price of sharing in frames. ``alone.json`` beside this
file holds what the four stored agents' training logs say, by stretches of `STEP` frames (stored.py made it from them). Standard library only; it stops nothing."""

from __future__ import annotations

import json
import os

from . import progress

M = 1_000_000
STEP = 4 * M
FPS = {"gunbird": 59.29, "gunhed": 59.82}
"""Pictures a second, as `scoring.game` has them."""
PARTS = ("before", "at", "after")
AT = 40 * M
"""Frames of a game at which the marks hold."""
MARKS = {
    "gunbird": {"of": "stage1_ships_per_min", "alone": {20: (2.02, 1.90), 40: (1.66, 1.55)}, "none": 1.77, "heavy": 1.96, "gain": 1.36},
    "gunhed": {"of": "ships_per_min", "alone": {20: (1.43, 1.47), 40: (1.22, 1.18)}, "none": 1.32, "heavy": 1.45, "gain": 1.02},
}
"""Ships lost a minute in the test games. ``alone``: the stored agents at so many million frames; the marks: "none" and "gain" when both agents have at most so many, "heavy" when both have at least."""
GAIN, NONE, HEAVY, UNCLEAR = "a gain", "no loss", "heavy loss", "some loss or a split, size not readable with two agents"
SLACK = 1e-9
SPREAD = 0.055
"""How far two agents trained alike lie apart in ships lost a minute at 40M frames, as a share (our own pairs)."""


def read(game, values):
    """The reading of one game from both agents' ships lost a minute."""
    if len(values) != 2 or any(v is None for v in values):
        raise ValueError("two agents are needed")
    m = MARKS[game]
    if all(v <= m["gain"] + SLACK for v in values):
        return GAIN
    if all(v <= m["none"] + SLACK for v in values):
        return NONE
    return HEAVY if all(v >= m["heavy"] - SLACK for v in values) else UNCLEAR


def stretches(feed, fps, step=STEP):
    """[{"to": the frames at its end, "ships": lost a minute of play, "return": a game's, "games"}] of the whole stretches of a run's feed.jsonl of one game (`progress.of_game`)."""
    out, line = [], feed[1]["frames"] - feed[0]["frames"] if len(feed) > 1 else 0
    for k in range(1, (feed[-1]["frames"] + line) // step + 1 if line else 1):
        rows = [r for r in feed if (k - 1) * step < r["frames"] <= k * step]
        add = lambda what, rows=rows: sum(r["counted"].get(what + p, 0) for r in rows for p in PARTS)  # noqa: E731
        n, frames = sum(r["games"]["games"] for r in rows), add("frames_")
        if frames:
            out.append({"to": k * step, "ships": add("ships_") / (frames / fps / 60), "return": sum(r["games"]["return"] for r in rows) / n if n else None, "games": n})
    return out


def price(level, alone):
    """How many frames the agents that learned the game alone needed for ``level`` ships lost a minute: {"from", "to"} in frames, over both. ``alone``: [an agent's `stretches`]. Two agents trained alike differ by
    `SPREAD`, so ``level`` stands for anything within that: "from" is the end of the first stretch that is as good as the worst of it, "to" of the last one that is no better than the best of it. "from" None: never so
    good by the end of a log. "to" None: better from the first stretch on. "open": a log ends no better than the best of it, so the price may be larger than "to"."""
    good = [s["to"] for a in alone for s in a if s["ships"] <= level * (1 + SPREAD) + SLACK]
    bad = [s["to"] for a in alone for s in a if s["ships"] >= level * (1 - SPREAD) - SLACK]
    return {"from": min(good, default=None), "to": max(bad, default=None), "open": any(a[-1]["ships"] >= level * (1 - SPREAD) - SLACK for a in alone), "log_ends": [a[-1]["to"] for a in alone]}


def words(p):
    """`price` as a phrase."""
    m = lambda f: "%dM" % (f // M)  # noqa: E731
    if p["from"] is None:
        return "more than %s frames alone" % m(min(p["log_ends"]))
    if p["to"] is None:
        return "less than %s frames alone" % m(STEP)
    low, high = sorted((p["from"], p["to"]))
    return "%s to %s%s frames alone" % (m(low), "over " if p["open"] else "", m(high))


def factor(p, own):
    """The price as a factor, {"from", "to"}: the frames of the game that the shared network had, ``own``, over the frames alone. 2 means that sharing cost a doubling; None where a log doesn't say."""
    if p["from"] is None or p["to"] is None:
        return {"from": None, "to": None}
    low, high = sorted((p["from"], p["to"]))
    return {"from": None if p["open"] else round(own / high, 2), "to": round(own / low, 2)}


def stored():
    """{game: [the `stretches` of each agent that learned it alone]}."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "alone.json"), encoding="utf-8") as f:
        return json.load(f)


def prices(game, feeds, frames, alone=None):
    """[(the agent's last stretch by ``frames`` of the game, its `price`)] of both agents' feeds; None for one whose log has no whole stretch there."""
    out = []
    for feed in feeds:
        last = [s for s in stretches(progress.of_game(feed, game), FPS[game]) if s["to"] <= frames]
        out.append((last[-1], price(last[-1]["ships"], (alone or stored())[game])) if last else None)
    return out


def settle(ctx, of, found, fresh):
    """Writes ``read/<arm>-<mark>.json`` for each test mark at which both agents' games of ``ctx``'s game are there. ``found``: {(run, mark): summary}. The marks hold at `AT` frames of a game only.
    Returns the marks whose reading waits, because a training log hasn't come whole up to there: its price would be that of an earlier stretch."""
    from . import settings

    game, share = ctx.spec.game, len(ctx.along)
    if game not in MARKS:  # the smoke's
        return []
    late = []
    for arm in dict.fromkeys(a for a, _ in ctx.scale.runs):
        runs = [settings.run_name(a, s) for a, s in ctx.scale.runs if a == arm]
        for at in ctx.scale.tests:
            mark = settings.mark_name(at)
            pair = [found.get((r, mark)) for r in runs]
            path = ctx.path("read", "%s-%s.json" % (arm, mark))
            if len(pair) != 2 or None in pair or not fresh(path, [s["snapshot_id"] for s in pair]):
                continue
            own, values = at // share, [s[MARKS[game]["of"]] for s in pair]
            feeds = [progress.read_jsonl(os.path.join(of.run_dir(r), "feed.jsonl")) for r in runs]
            got = prices(game, feeds, own)
            if any(p is None or p[0]["to"] != own for p in got):
                late.append(mark)
                continue
            progress.write_json(path, {
                "arm": arm, "mark": mark, "game": game, "own_frames": own, "of": [s["snapshot_id"] for s in pair], "ships": values, "alone": MARKS[game]["alone"].get(own // M), "reading": read(game, values) if own == AT else None,
                "price": [None if p is None else {"level": p[0]["ships"], **p[1], "words": words(p[1]), "factor": factor(p[1], own)} for p in got],
            })
    return late


def told(r):
    each = "; ".join("agent %d: %.2f ships lost a minute, as after %s" % (k + 1, v, p["words"] if p else "an unknown number of frames") for k, (v, p) in enumerate(zip(r["ships"], r["price"])))
    return "%s after %dM frames of it, one network for both games: %s. %s. Alone, two agents lost %s. Two agents give a lead, not a finding." % (r["game"].capitalize(), r["own_frames"] // M, r["reading"] or "no mark here", each[0].upper() + each[1:], " and ".join("%.2f" % v for v in r["alone"]) if r["alone"] else "an unknown number")

"""This experiment's readings (plan.md, "Success criteria"): each game's ships lost a minute, the taught pair against the untaught one at equal frames, and the price in frames: after how many frames of a game
the untaught pair was as good. `--stage compare` writes them. Standard library only; it stops nothing."""

from __future__ import annotations

import os

from . import progress

M = 1_000_000
STEP = 2 * M
FPS = {"gunbird": 59.29, "gunhed": 59.82}
"""Pictures a second, as `scoring.game` has them."""
PARTS = ("before", "at", "after")
OF = {"gunbird": "stage1_ships_per_min", "gunhed": "ships_per_min"}
"""What a game is read by."""
RUNS = ("four-seed1", "four-seed2")
AT = {"20M": 10 * M, "40M": 20 * M}
"""{a snapshot's mark, in frames of both games: frames of each game}. The last one decides, the other is shown beside it."""
DECIDES = "40M"
GAIN, WORSE, UNREADABLE = "a gain", "worse", "not readable"
LOWER = 0.85
"""A mean at most this share of the other pair's is a gain, or, the other way round, worse."""
SLACK = 1e-9
SPREAD = 0.055
"""How far two agents trained alike lie apart in ships lost a minute, as a share (our own pairs at 40M frames)."""


def read(taught, untaught):
    """The reading of one game from both pairs' ships lost a minute: the means `LOWER` apart, and both agents of one pair under both of the other."""
    if any(len(x) != 2 or None in x for x in (taught, untaught)):
        raise ValueError("two agents a side are needed")
    under = lambda a, b: sum(a) <= LOWER * sum(b) + SLACK and max(a) < min(b)  # noqa: E731
    return GAIN if under(taught, untaught) else WORSE if under(untaught, taught) else UNREADABLE


def proposal(first, last, by):
    """What the plan proposes. ``first``, ``last``: {game: its reading} at 10M frames of it and at `DECIDES`. ``by``: the games whose gain counts, `deciding`'s; a loss counts in any."""
    if WORSE in last.values():
        return "stop, and look at the play of the game that got worse first"
    if GAIN in [last[g] for g in by]:
        return "go on to 40M frames of each game, to see whether the lead lasts"
    if GAIN in [first.get(g) for g in by]:
        return "a head start, its size is the frames saved: don't go on for the marks' sake, Zoey decides by the frames"
    return "two agents can't tell: don't go on with only two"


def deciding(gunhed_teachers):
    """The games whose gain counts: with Gunhed's 40M agents as teachers a gain could hardly be read there, so Gunbird decides."""
    return {"80M": ("gunbird", "gunhed"), "40M": ("gunbird",)}[gunhed_teachers]


def teachers_of(state):
    """The mark of Gunhed's teachers, as the copied state folder of the taught training says; the same for both runs."""
    (mark,) = {progress.read_json(os.path.join(state, "runs", run, "job.json"))["ctx"]["teach"]["files"][run]["gunhed"]["mark"] for run in RUNS}
    return mark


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


def price(level, others):
    """How many frames of the game the other pair needed for ``level`` ships lost a minute: {"from", "to"} in frames, over both. ``others``: [an agent's `stretches`]. Two agents trained alike differ by
    `SPREAD`, so ``level`` stands for anything within that: "from" is the end of the first stretch that is as good as the worst of it, "to" of the last one that is no better than the best of it. "from" None: never so
    good by the end of a log. "to" None: better from the first stretch on. "open": a log ends no better than the best of it, so the price may be larger than "to"."""
    good = [s["to"] for a in others for s in a if s["ships"] <= level * (1 + SPREAD) + SLACK]
    bad = [s["to"] for a in others for s in a if s["ships"] >= level * (1 - SPREAD) - SLACK]
    return {"from": min(good, default=None), "to": max(bad, default=None), "open": any(a[-1]["ships"] >= level * (1 - SPREAD) - SLACK for a in others), "log_ends": [a[-1]["to"] for a in others]}


def saved(p, own):
    """The frames that the teachers saved, {"from", "to"}: `price`'s less the ``own`` frames of the game that the taught agent had; below 0 they cost frames. "to" None: that many or more, as the untaught log ends before it says."""
    if p["from"] is None:  # never as good by the end of a log
        return {"from": min(p["log_ends"]) - own, "to": None}
    if p["to"] is None:  # better from the first stretch on
        return {"from": -own, "to": STEP - own}
    low, high = sorted((p["from"], p["to"]))
    return {"from": low - own, "to": None if p["open"] else high - own}


def words(p):
    """`price` as a phrase."""
    m = lambda f: "%dM" % (f // M)  # noqa: E731
    if p["from"] is None:
        return "more than %s frames untaught" % m(min(p["log_ends"]))
    if p["to"] is None:
        return "less than %s frames untaught" % m(STEP)
    low, high = sorted((p["from"], p["to"]))
    return "%s to %s%s frames untaught" % (m(low), "over " if p["open"] else "", m(high))


def summaries(folders, game, mark):
    """The summaries of both runs' test games of ``game`` at ``mark`` in the first of the `--stage games` folders that has them, or None unless both are there."""
    out = []
    for run in RUNS:
        paths = [p for p in (os.path.join(f, game, "measured", "%s-%s.json" % (run, mark)) for f in folders) if os.path.exists(p)]
        if not paths:
            return None
        s = progress.read_json(paths[0])
        if (s["run"], s["mark"], s["game"], s["games"]) != (run, mark, game, 100):
            raise ValueError("%s isn't 100 games of %s of %s at %s" % (paths[0], game, run, mark))
        out.append(s)
    return out


def curves(state, game):
    """[each run's `stretches` of ``game``] from the logs in a training's copied state folder."""
    return [stretches(progress.of_game(progress.read_jsonl(os.path.join(state, "runs", run, "feed.jsonl")), game), FPS[game]) for run in RUNS]


def compare(taught, untaught, taught_state, untaught_state, games=tuple(OF)):
    """{"marks": {mark: {game: {"taught", "untaught", "ratio", "reading", "price": of each taught agent, "saved" in it}}}, "missing": [...], "gunhed_teachers", "proposal"}. ``taught``, ``untaught``: folders of `--stage games`; the states: the trainings' copied
    state folders. A price is None while a log hasn't come whole up to the mark."""
    out, missing = {"marks": {}, "missing": []}, []
    logs = {g: (curves(taught_state, g), curves(untaught_state, g)) for g in games}
    for mark, own in AT.items():
        for game in games:
            pairs = [summaries(f, game, mark) for f in (taught, untaught)]
            if None in pairs:
                missing.append("%s at %s: the %s pair's test games" % (game, mark, " and the ".join(n for n, p in zip(("taught", "untaught"), pairs) if p is None)))
                continue
            a, b = ([s[OF[game]] for s in p] for p in pairs)
            ours, theirs = logs[game]
            prices = []
            for curve in ours:
                level = next((s["ships"] for s in curve if s["to"] == own), None)
                prices.append(None if level is None else {"level": level, **price(level, theirs), "words": words(price(level, theirs)), "saved": saved(price(level, theirs), own)})
            if None in prices:
                missing.append("%s at %s: a whole training log" % (game, mark))
            out["marks"].setdefault(mark, {})[game] = {"own_frames": own, "taught": a, "untaught": b, "of": [[s["snapshot_id"] for s in p] for p in pairs], "ratio": round(sum(a) / sum(b), 3), "reading": read(a, b), "decides": mark == DECIDES, "price": prices}
    first, last = ({g: x["reading"] for g, x in out["marks"].get(m, {}).items()} for m in AT)
    out.update(missing=missing, gunhed_teachers=teachers_of(taught_state))
    out["proposal"] = proposal(first, last, deciding(out["gunhed_teachers"])) if len(first) == len(last) == len(games) else None
    return out


def told(found):
    """[a line] of what `compare` found."""
    m = lambda f: "or more" if f is None else "to %dM" % (f // M)  # noqa: E731
    save = lambda x: "; ".join("agent %d %dM %s" % (k + 1, p["saved"]["from"] // M, m(p["saved"]["to"])) if p else "agent %d unknown" % (k + 1) for k, p in enumerate(x["price"]))  # noqa: E731
    two = lambda v: " and ".join("%.2f" % x for x in v)  # noqa: E731
    lines = ["%s after %dM frames of it: frames saved, not counting the teachers' own training: %s. The mark says %s%s. Ships lost a minute: taught %s, untaught %s (%.0f%%). As good as after %s." % (
        game.capitalize(), x["own_frames"] // M, save(x), x["reading"], "" if x["decides"] else " (this mark doesn't decide)", two(x["taught"]), two(x["untaught"]), 100 * x["ratio"], "; ".join(p["words"] if p else "an unknown number of frames" for p in x["price"]))
        for mark in found["marks"].values() for game, x in mark.items()]
    if found["gunhed_teachers"] == "40M":
        lines.append("Gunhed's teachers were the 40M agents, so Gunbird decides: \"not readable\" in Gunhed says nothing.")
    return lines + ["The plan's proposal: %s." % (found["proposal"] or "none yet")] + ["Missing: %s." % m for m in found["missing"]]

"""What the page reads, from the copied logs and the test games' summaries: numbers, names of runs and the sentences of `boss.games.told`; nothing of a machine or a folder. Standard library only.
From 2026-12-24-long-run."""

from __future__ import annotations

import os

from boss import longer, reading, settings

FPS = 59.82
"""`scoring.game.GUNHED.fps`: check_chain compares them where numpy is."""
POINTS = 240
"""So many points of a run's curves at most."""
CURVES = ("lr", "ent_coef", "entropy_move_shot", "entropy_bomb", "commonest_action", "approx_kl", "sps", "rollout_s", "update_s", "turn_wait_s")
PAY = {"distance": ("scroll", 0.01), "stages cleared": ("stage", 10.0), "scoring": ("scored-steps", 0.1), "lost ships": ("lost", -1.0), "game over": ("over", -5.0)}
"""{part: (its count, its weight)}, compared likewise."""
LEVELS, WEAPONS, LOST = range(7), range(4), 5
PARTS = ("before", "at", "after")


def short(x, digits=4):
    return None if x is None else float("%.*g" % (digits, x))


def explained(sums):
    n, y, yy, e, ee = (sum(x) for x in zip(*sums)) if sums else (0,) * 5
    var = yy / n - (y / n) ** 2 if n > 1 else 0
    return None if var <= 1e-12 else 1 - (ee / n - (e / n) ** 2) / var


def per(a, b):
    return short(a / b) if b else None


def shares(by):
    """The parts of a sum, in their keys' order, or None."""
    return [short(by[k] / sum(by.values())) for k in sorted(by)] if sum(by.values()) else None


def level(counted, part):
    """The mean shot level over the time that ships play in a part of the game, or None."""
    time = {k: counted("ship_frames:own:%d:%s" % (k, part)) for k in LEVELS}
    return per(sum(k * n for k, n in time.items()), sum(time.values()))


def curve(feed, every):
    """A run's ``feed.jsonl`` as at most `POINTS` points: means over the iterations, and sums before any ratio. ``every``: the frames of a decision."""
    size = max(1, -(-len(feed) // POINTS))
    out = []
    for i in range(0, len(feed), size):
        part = feed[i : i + size]
        row = {"x": part[-1]["frames"], "t": round(part[-1]["t"])}
        for k in CURVES:
            xs = [(r[k], r["of"]) for r in part if r.get(k) is not None]
            row[k] = short(sum(x * n for x, n in xs) / sum(n for _, n in xs)) if xs else None
        count = lambda k, part=part: sum(r["counted"].get(k, 0) for r in part)  # noqa: E731
        ended = lambda k, part=part: sum(r["games"][k] for r in part)  # noqa: E731
        minutes = lambda k: count("frames_" + k) / FPS / 60  # noqa: E731
        n = ended("games")
        row.update(
            sps=None if row["sps"] is None else round(row["sps"] * every), explained=short(explained([r["truth"] for r in part])), games=n, ships=per(sum(count("ships_" + p) for p in PARTS), sum(minutes(p) for p in PARTS)),
            ships1=per(count("ships_stage1"), minutes("stage1")), presses={p: per(count("presses_" + p), 60 * minutes(p)) for p in PARTS}, level=level(count, "before"), hidden=per(count("frames_mini"), sum(count("frames_" + p) for p in PARTS)), weapons=shares({w: sum(count("weapon_frames:%d:%d" % (w, k)) for k in LEVELS) for w in WEAPONS}),
            explained_new=short(explained([[a - b for a, b in zip(r["truth"], r["truth_covered"])] for r in part])), explained_covered=short(explained([r["truth_covered"] for r in part])),
        )
        if n:
            terms = lambda k, part=part: sum(r["games"]["terms"].get(k, 0) for r in part)  # noqa: E731
            row.update(length_s=short(ended("length") * every / n / FPS), score=round(ended("score") / n), returned=short(ended("return") / n), bombs=per(terms("bombs_used"), n), got=per(terms("got_p") + terms("got_b"), n), cleared=per(terms("stage"), n), pay={p: short(w * terms(k) / n) for p, (k, w) in PAY.items()},
                       paid=short(terms("scroll") / n), unpaid=short(terms("scroll_again") / n), in_place=short(terms("in_place") / n), reached=short(terms("minis_reached") / n), passed=short(terms("minis_passed") / n))
        out.append(row)
    return out


def tested(s):
    """A snapshot's test games. ``band``: what luck alone can do to the ships lost a minute, taken as counted events."""
    st = s["strength"]
    rate, wide = s["ships_per_min"], 1.96 / max(1, s["ships"]) ** 0.5
    return {
        "mark": s["mark"], "x": s["frames"], "games": s["games"], "ships": short(rate), "band": None if rate is None else [short(rate * max(0, 1 - wide)), short(rate * (1 + wide))], "ships1": short(s["stage1_ships_per_min"]), "boss": {p: short(s["by"][p]["ships_per_min"]) for p in ("before", "at")},
        "distance": round(s["distance"]), "score": round(s["score"]), "past1": s["past_stage1"], "bombs": short(s["bombs_per_game"]), "level": short(st["level_before"]), "level_in": short(st["level_entrance"]), "level1": short(st["level_stage1"]), "level_at": short(st["level_at"]), "share": short(st["share_taken"]), "of": st["ps"]["before"]["appeared"],
        "bomb": {k: short(st["bombs"]["pressed_" + k]) for k in ("usable", "waiting", "none")}, "first_bomb_s": short(st["bombs"]["first_kept_s"]), "again": round(s["distance_again"]), "lost_at": short(st["lost_at"]), "reached": s["reached_mini"], "past": s["past_mini"], "at_boss": s["reached_boss"], "hidden": short(s["share_mini"]), "cut": s["truncated"], "in_place": short(s["in_place"] / s["games"]),
        "weapons": shares({w: sum(s["weapons"].get(str(w), {}).values()) for w in WEAPONS}), "life": {p: lives(s["lives"].get(p, {})) for p in ("before", "at")},
    }


def lives(by):
    """[[level, seconds in play for each ship lost at it, ships lost]] of a part of the game, for the levels at which `LOST` ships were lost or more: with fewer it is luck."""
    return [[int(k), short(x["frames"] / FPS / x["lost"]), x["lost"]] for k, x in sorted(by.items()) if x["lost"] >= LOST]


def pauses(rows):
    """[[from, to or None]] of the pauses that lasted more than a minute."""
    out = []
    for r in rows:
        if r["what"] == "pause":
            if not out or out[-1][1] is not None:
                out.append([round(r["t"]), None])
        elif r["what"] == "go on" and out and out[-1][1] is None:  # "becomes" gives a pause that is on another reason
            out[-1][1] = round(r["t"])
    return [p for p in out if p[1] is None or p[1] - p[0] > 60]


def compared(chain, read, rows):
    """The plan's reading and its two stretches, once both agents have trained to the end; None before."""
    try:
        got = longer.compare([rows(chain.at("trained", "runs", r, "feed.jsonl")) for r in chain.runs])
    except (ValueError, KeyError, IndexError):
        return None
    return {"reading": got["reading"], **{k: [short(x) for x in got[k]] for k in ("ships", "return")}, **{k: [{n: short(v) for n, v in x.items()} for x in got[k]] for k in ("early", "late")}}


def build(chain):
    from chain import read, rows

    status, folder, runs = chain.status(), os.path.join(chain.c["games"], "measured"), {}
    by = {r["run"]: r for r in status.get("runs", [])}
    for arm, seed in chain.scale.runs:
        run = settings.run_name(arm, seed)
        now, every = by.get(run, {}), settings.ARMS[arm].every
        found = [read(os.path.join(folder, f)) for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.startswith(run + "-") and f.endswith(".json")]
        lost, halted = rows(chain.at("trained", "runs", run, "deaths.jsonl")), now.get("halted")
        runs[run] = {
            "every": every, "seed": seed, "frames": now.get("frames") or 0, "dropped": bool(now.get("dropped")), "until": now.get("until"), "t": now.get("t"), "sps": now.get("sps") and round(now["sps"] * every), "running": bool(now.get("running")), "done": bool(now.get("done")),
            "stopped": bool(halted), "deaths": len(lost), "curve": curve(rows(chain.at("trained", "runs", run, "feed.jsonl")), every), "tests": [tested(s) for s in sorted(filter(None, found), key=lambda s: s["frames"])],
        }
    every = settings.ARMS[chain.scale.runs[0][0]].every
    return {
        "from": longer.EARLY[1], "stretches": [longer.EARLY, longer.LATE], "compared": compared(chain, read, rows), "corner": read(os.path.join(chain.c["games"], "corner.json")) or {}, "gems": read(os.path.join(chain.c["games"], "gems.json")) or {},
        "built": round(chain.now()), "status_t": status.get("t"), "stage": status.get("stage"), "paused": bool(status.get("paused")), "check": chain.scale.ends_at, "early": chain.scale.stop, "random": reading.RANDOMS[every], "still": reading.STILL, "learns": reading.LEARNS[every], "bar": reading.RANDOM[every], "worked_min": status.get("worked_min"), "card_gb": short(status.get("gpu_gb"), 3),
        "pauses": pauses(rows(chain.at("trained", "pauses.jsonl"))), "told": [{"t": round(r["t"]), "text": r["text"]} for r in rows(os.path.join(chain.c["games"], "told.jsonl"))], "runs": runs,
    }

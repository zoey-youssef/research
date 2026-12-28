"""What the page reads, from the copied logs and the test games' summaries: numbers, names of runs and the sentences of `boss.games.told`; nothing of a machine or a folder. Standard library only.
From 2026-12-27-two-games."""

from __future__ import annotations

import functools
import os

from boss import reading, settings, shared

FPS = shared.FPS
"""{game: its pictures a second}: check_chain compares them with `scoring.game` where numpy is."""
RANDOM_HELD = {"return": 29.5, "score": 18_253, "distance": 3121, "ships": shared.RANDOM_HELD}
"""Means a game, and ships lost a minute, of random play that holds the shot: 100 games on the test games' starts (2026-12-27, tmp/shot-checks, set randomhold)."""
POINTS = 240
"""So many points of a run's curves at most."""
CURVES = ("entropy", "shot_share", "bomb_share", "entropy_move_shot", "entropy_bomb", "commonest_action", "approx_kl", "clipfrac", "value_off", "adv_std", "grad_norm", "grad_clipped", "grad_policy", "grad_critic")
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


def curve(feed, every, fps):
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
        minutes = lambda k: count("frames_" + k) / fps / 60  # noqa: E731
        n = ended("games")
        row.update(
            explained=short(explained([r["truth"] for r in part])), games=n, ships=per(sum(count("ships_" + p) for p in PARTS), sum(minutes(p) for p in PARTS)),
            ships1=per(count("ships_stage1"), minutes("stage1")), presses={p: per(count("presses_" + p), 60 * minutes(p)) for p in PARTS}, level=level(count, "before"), hidden=per(count("frames_mini"), sum(count("frames_" + p) for p in PARTS)), weapons=shares({w: sum(count("weapon_frames:%d:%d" % (w, k)) for k in LEVELS) for w in WEAPONS}),
            explained_new=short(explained([[a - b for a, b in zip(r["truth"], r["truth_covered"])] for r in part if "truth_covered" in r])), explained_covered=short(explained([r["truth_covered"] for r in part if "truth_covered" in r])),
        )
        if n:
            terms = lambda k, part=part: sum(r["games"]["terms"].get(k, 0) for r in part)  # noqa: E731
            row.update(length_s=short(ended("length") * every / n / fps), score=round(ended("score") / n), returned=short(ended("return") / n), bombs=per(terms("bombs_used"), n), got=per(terms("got_p") + terms("got_b"), n), cleared=per(terms("stage"), n), pay={p: short(w * terms(k) / n) for p, (k, w) in PAY.items()},
                       paid=short(terms("scroll") / n), unpaid=short(terms("scroll_again") / n), in_place=short(terms("in_place") / n), reached=short(terms("minis_reached") / n), passed=short(terms("minis_passed") / n))
        out.append(row)
    return out


def ground(s):
    """New ground a game. The summaries from before gunhed-color hold an older measure as ``distance``, the mean per game of where its ships were lost: for them, the frames played before and after the boss, which is what
    the newer Gunbird games hold as distance."""
    return round(s["distance"] if "distance_again" in s else (s["by"]["before"]["frames"] + s["by"]["after"]["frames"]) / s["games"])


def tested(s, fps):
    """A snapshot's test games. ``band``: what luck alone can do to the ships lost a minute, taken as counted events."""
    st = s.get("strength") or {}
    get = lambda *ks: functools.reduce(lambda d, k: d.get(k) if isinstance(d, dict) else None, ks, st)  # noqa: E731  older summaries lack some
    rate, wide = s["ships_per_min"], 1.96 / max(1, s["ships"]) ** 0.5
    return {
        "mark": s["mark"], "x": s["frames"], "games": s["games"], "ships": short(rate), "band": None if rate is None else [short(rate * max(0, 1 - wide)), short(rate * (1 + wide))], "ships1": short(s["stage1_ships_per_min"]), "boss": {p: short(s["by"][p]["ships_per_min"]) for p in ("before", "at")},
        "distance": ground(s), "score": round(s["score"]), "past1": s["past_stage1"], "bombs": short(s["bombs_per_game"]), "level": short(get("level_before")), "level_in": short(get("level_entrance")), "level1": short(get("level_stage1")), "level_at": short(get("level_at")), "share": short(get("share_taken")), "of": get("ps", "before", "appeared"),
        "bomb": {k: short(get("bombs", "pressed_" + k)) for k in ("usable", "waiting", "none")}, "first_bomb_s": short(get("bombs", "first_kept_s")), "again": s.get("distance_again") and round(s["distance_again"]), "lost_at": short(get("lost_at")), "presses": {p: short(s["presses_per_s"][p]) for p in PARTS},
        "still": short(s.get("parking", {}).get("still")), "places": short(s.get("parking", {}).get("places")), "most_used": short(s.get("parking", {}).get("most_used")), "shot": short(s.get("with_shot")),
        "reached": s.get("reached_mini"), "past": s.get("past_mini"), "at_boss": s.get("reached_boss"), "hidden": short(s.get("share_mini")), "cut": s["truncated"], "in_place": per(s["in_place"], s["games"]) if s.get("in_place") is not None else None,
        "weapons": shares({w: sum(s["weapons"].get(str(w), {}).values()) for w in WEAPONS}) if s.get("weapons") else None, "life": {p: lives(s.get("lives", {}).get(p, {}), fps) for p in ("before", "at")},
    }


def lives(by, fps):
    """[[level, seconds in play for each ship lost at it, ships lost]] of a part of the game, for the levels at which `LOST` ships were lost or more: with fewer it is luck."""
    return [[int(k), short(x["frames"] / fps / x["lost"]), x["lost"]] for k, x in sorted(by.items()) if x["lost"] >= LOST]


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


def pace(feed, every):
    """A run's settings and speed, by its frames."""
    size = max(1, -(-len(feed) // POINTS))
    out = []
    for part in (feed[i : i + size] for i in range(0, len(feed), size)):
        mean = lambda k, part=part: short(sum(r[k] * r["of"] for r in part) / sum(r["of"] for r in part))  # noqa: E731
        out.append({"x": part[-1]["frames"], "t": round(part[-1]["t"]), **{k: mean(k) for k in ("lr", "ent_coef", "rollout_s", "update_s", "turn_wait_s")}, "sps": round(mean("sps") * every)})
    return out


def corrected(s, fixed):
    """The summary of a snapshot's test games with its power-ups counted anew (`fixed`: gunhed-color's analysis/powerups.json, or None). Raises ValueError when it isn't the summary that was counted anew."""
    if fixed is None:
        return s
    got = fixed.get("%s-%s" % (s["run"], s["mark"]))
    if got is None or s["strength"]["ps"] != got["stored"]["ps"]:
        raise ValueError("the corrections aren't those of %s at %s" % (s["run"], s["mark"]))
    return {**s, "strength": {**s["strength"], **got["corrected"]}}


def alone(given, until=settings.FULL.ends_at):
    """{game: [{"curve", "tests"} of each stored agent, which learned it from nothing]}, up to ``until`` frames."""
    from chain import read, rows

    every = settings.ARMS["four"].every
    return {g: [{"curve": curve([r for r in rows(f) if r["frames"] <= until + 100_000], every, FPS[g]), "tests": [tested(corrected(read(t), read(x["corrections"]) if "corrections" in x else None), FPS[g]) for t in tests]} for f, tests in zip(x["feeds"], x["tests"])] for g, x in given.items()}


def build(chain):
    """One pair's part of the page."""
    from chain import read, rows

    status, game, runs = chain.status(), chain.game, {}
    if status.get("pair", chain.pair) != chain.pair:
        raise ValueError("the copied folder is of pair %s, not %s" % (status["pair"], chain.pair))
    by, folder = {r["run"]: r for r in status.get("runs", [])}, os.path.join(chain.c["games"], game)
    inside = lambda *what: [x for x in (read(os.path.join(folder, *what, f)) for f in sorted(os.listdir(os.path.join(folder, *what))) if f.endswith(".json")) if x] if os.path.isdir(os.path.join(folder, *what)) else []  # noqa: E731
    found = sorted(inside("measured"), key=lambda s: s["frames"])
    for arm, seed in chain.scale.runs:
        run = settings.run_name(arm, seed)
        now, every = by.get(run, {}), settings.ARMS[arm].every
        lost, halted, feed = rows(chain.at("trained", "runs", run, "deaths.jsonl")), now.get("halted"), rows(chain.at("trained", "runs", run, "feed.jsonl"))
        runs[run] = {
            "every": every, "seed": seed, "frames": now.get("frames") or 0, "until": now.get("until"), "t": now.get("t"), "sps": now.get("sps") and round(now["sps"] * every), "running": bool(now.get("running")), "done": bool(now.get("done")),
            "stopped": bool(halted), "deaths": len(lost), "pace": pace(feed, every), "curve": curve(feed, every, FPS[game]), "tests": [tested(s, FPS[game]) for s in found if s["run"] == run],
        }
    marks = shared.plan(chain.scale)
    return {
        "built": round(chain.now()), "status_t": status.get("t"), "stage": status.get("stage"), "paused": bool(status.get("paused")), "unwatched_min": status.get("unheard_min"), "check": chain.scale.ends_at, "worked_min": status.get("worked_min"), "card_gb": short(status.get("gpu_gb"), 3),
        "pauses": pauses(rows(chain.at("trained", "pauses.jsonl"))), "runs": runs, "game": game, "at": marks.stop_at, "marks": {"helps": marks.helps, "not_worth": marks.not_worth, "stop_from": marks.stop_from, "beats": shared.BEATS, "mean": marks.mean},
        "told": [{"t": round(r["t"]), "text": r["text"]} for r in rows(os.path.join(folder, "told.jsonl"))], "refs": {"random": RANDOM_HELD, "still": reading.STILL},
        "read": [{"own": r["own_frames"], "ships": [short(x) for x in r["ships"]], "reading": r["reading"], "text": shared.told(r)} for r in sorted(inside("read"), key=lambda r: r["own_frames"])],
        "stop": [{"ships": [short(x) for x in r["ships"]], "text": shared.told_stop(r)} for r in inside("stop")], "stored_held": shared.STORED_HELD,
    }

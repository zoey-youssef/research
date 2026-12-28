"""What the page reads, from the copied logs and the test games' summaries: numbers, names of runs and the sentences of `boss.games.told`; nothing of a machine or a folder. Standard library only.
From 2026-12-24-long-run. The colour runs' two agents stand beside the arms, from their own copied logs."""

from __future__ import annotations

import os

from boss import settings

FPS = 59.29
"""`scoring.game.GUNBIRD.fps`: check_chain compares them where numpy is."""
POINTS = 240
"""So many points of a run's curves at most."""
CURVES = ("lr", "ent_coef", "entropy_move_shot", "entropy_bomb", "commonest_action", "approx_kl", "sps", "rollout_s", "update_s", "turn_wait_s")
PAY = {"distance": ("scroll", 0.01), "stages cleared": ("stage", 10.0), "scoring": ("scored-steps", 0.1), "lost ships": ("lost", -1.0), "game over": ("over", -5.0)}
"""{part: (its count, its weight)}, compared likewise."""
BY_POINTS = ("scored-thousandths", 0.001)
"""What scoring pays in the arm that pays by the points."""
LEVELS, LOST = range(4), 5
PARTS = ("before", "at", "after")


def short(x, digits=4):
    return None if x is None else float("%.*g" % (digits, x))


def explained(sums):
    n, y, yy, e, ee = (sum(x) for x in zip(*sums)) if sums else (0,) * 5
    var = yy / n - (y / n) ** 2 if n > 1 else 0
    return None if var <= 1e-12 else 1 - (ee / n - (e / n) ** 2) / var


def per(a, b):
    return short(a / b) if b else None


def level(counted, part):
    """The mean shot level over the time that ships play in a part of the game, given levels counted too, or None."""
    time = {k: sum(counted("ship_frames:%s:%d:%s" % (whose, k, part)) for whose in ("own", "given")) for k in LEVELS}
    return per(sum(k * n for k, n in time.items()), sum(time.values()))


def curve(feed, every, points=False):
    """A run's ``feed.jsonl`` as at most `POINTS` points: means over the iterations, and sums before any ratio. ``every``: the frames of a decision; ``points``: whether scoring pays by the points."""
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
            ships1=per(count("ships_stage1"), minutes("stage1")), presses={p: per(count("presses_" + p), 60 * minutes(p)) for p in PARTS}, level=level(count, "before"),
        )
        if n:
            terms = lambda k, part=part: sum(r["games"]["terms"].get(k, 0) for r in part)  # noqa: E731
            row.update(length_s=short(ended("length") * every / n / FPS), score=round(ended("score") / n), bombs=per(terms("bombs_used"), n), got=per(terms("got_p") + terms("got_b"), n), cleared=per(terms("stage"), n), pay={p: short(w * terms(k) / n) for p, (k, w) in (PAY if not points else {**PAY, "scoring": BY_POINTS}).items()})
        out.append(row)
    return out


def tested(s):
    """A snapshot's test games. ``band``: what luck alone can do to the ships lost a minute, taken as counted events."""
    st = s["strength"]
    rate, wide = s["ships_per_min"], 1.96 / max(1, s["ships"]) ** 0.5
    return {
        "mark": s["mark"], "x": s["frames"], "games": s["games"], "ships": short(rate), "band": None if rate is None else [short(rate * max(0, 1 - wide)), short(rate * (1 + wide))], "ships1": short(s["stage1_ships_per_min"]), "boss": {p: short(s["by"][p]["ships_per_min"]) for p in ("before", "at")},
        "distance": round(s["distance"]), "score": round(s["score"]), "past1": s["past_stage1"], "bombs": short(s["bombs_per_game"]), "level": short(st["level_before"]), "level_in": short(st["level_entrance"]), "level1": short(st["level_stage1"]), "level_at": short(st["level_at"]), "share": short(st["share_taken"]), "of": st["ps"]["before"]["appeared"],
        "bomb": {k: short(st["bombs"]["pressed_" + k]) for k in ("usable", "waiting", "none")}, "first_bomb_s": short(st["bombs"]["first_kept_s"]), "life": {p: lives(s["lives"].get(p, {})) for p in ("before", "at")},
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
        elif out and out[-1][1] is None:
            out[-1][1] = round(r["t"])
    return [p for p in out if p[1] is None or p[1] - p[0] > 60]


def build(chain):
    from chain import read, rows

    status, folder, runs = chain.status(), os.path.join(chain.c["games"], "measured"), {}
    by = {r["run"]: r for r in status.get("runs", [])}
    controls = sorted({settings.ARMS[a].control for a, _ in chain.scale.runs})
    far = max([chain.scale.ends_at] + [r.get("frames") or 0 for r in by.values()])  # the controls went on: nothing here is compared with that
    for arm, seed in [(c, s) for c in controls for s in (1, 2)] + list(chain.scale.runs):
        run, control = settings.run_name(arm, seed), arm in controls
        logs = [chain.c["controls"]] if control and chain.c.get("controls") else [chain.at("trained")]
        now, every = by.get(run, {}), settings.ARMS[arm].every
        found = [read(os.path.join(folder, f)) for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.startswith(run + "-") and f.endswith(".json")]
        lost, halted = [] if control else rows(chain.at("trained", "runs", run, "deaths.jsonl")), now.get("halted")
        feed = [r for r in rows(os.path.join(*logs, "runs", run, "feed.jsonl")) if not control or r["frames"] <= far]
        runs[run] = {
            "arm": "control" if control else arm[:-1], "control": control, "every": every, "seed": seed, "frames": feed[-1]["frames"] if control and feed else now.get("frames") or 0, "dropped": bool(now.get("dropped")), "until": now.get("until"), "t": now.get("t"), "sps": now.get("sps") and round(now["sps"] * every), "running": bool(now.get("running")), "done": bool(now.get("done")),
            "stopped": bool(halted), "deaths": len(lost), "curve": curve(feed, every, settings.ARMS[arm].points), "tests": [tested(s) for s in sorted((s for s in found if s and s["frames"] <= 1.01 * far), key=lambda s: s["frames"])],
        }
    return {
        "built": round(chain.now()), "status_t": status.get("t"), "stage": status.get("stage"), "paused": bool(status.get("paused")), "check": chain.scale.ends_at, "early": chain.scale.tests[0], "worked_min": status.get("worked_min"), "card_gb": short(status.get("gpu_gb"), 3),
        "pauses": pauses(rows(chain.at("trained", "pauses.jsonl"))), "told": [{"t": round(r["t"]), "text": r["text"]} for r in rows(os.path.join(chain.c["games"], "told.jsonl"))], "runs": runs,
    }

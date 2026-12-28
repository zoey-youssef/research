"""What the page reads, from the copied logs and the measured stages: numbers and names of runs, stages and layers, and nothing of a machine, a folder or a message. Standard library only."""

from __future__ import annotations

import os

from boss import settings

POINTS = 240
"""So many points of a run's curves at most."""
KINDS = ("full", "reach", "greedy", "nobomb", "held", "fixed")
CURVES = ("lr", "ent_coef", "entropy_move_shot", "entropy_bomb", "bomb_share", "commonest_action", "approx_kl", "sps")
LAYERS = {"picture": "the picture itself", "stage 1": "convolution 1", "stage 2": "convolution 2", "stage 3": "convolution 3", "256 units": "the last 256 units"}
THINGS = ("ship across", "ship down", "boss across", "boss down", "boss is there", "bullet is near")
"""`boss.probes`' own, in the network's order."""
PAY = {"distance": ("scroll", 0.01), "stage bonus": ("stage", 10.0), "scoring": ("scored-steps", 0.1), "lost ships": ("lost", -1.0), "game over": ("over", -5.0)}
"""{part: (its count, its weight)}: `check_chain` holds the weights against the reward's own."""


def interval(k, n, z=1.96):
    """Wilson's: as `boss.report.interval`."""
    if not n:
        return [0.0, 1.0]
    p = k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    return [max(0.0, mid - half), min(1.0, mid + half)]


def short(x, digits=4):
    return None if x is None else float("%.*g" % (digits, x))


def explained(sums):
    n, y, yy, e, ee = (sum(x) for x in zip(*sums)) if sums else (0,) * 5
    var = yy / n - (y / n) ** 2 if n > 1 else 0
    return None if var <= 1e-12 else 1 - (ee / n - (e / n) ** 2) / var


def curve(feed):
    """A run's ``feed.jsonl`` as at most `POINTS` points: means over the iterations, and the games' and the critic's sums before any ratio."""
    size = max(1, -(-len(feed) // POINTS))
    out = []
    for i in range(0, len(feed), size):
        part = feed[i : i + size]
        row = {"step": part[-1]["step"], "t": round(part[-1]["t"]), "warm": bool(part[0]["critic_only"])}
        for k in CURVES:
            xs = [(r[k], r["of"]) for r in part if r.get(k) is not None]
            row[k] = short(sum(x * n for x, n in xs) / sum(n for _, n in xs)) if xs else None
        for kind in ("full", "late"):
            games = [r["games"][kind] for r in part]
            n = sum(g["games"] for g in games)
            count = lambda k, games=games: sum(g["terms"].get(k, 0) for g in games)  # noqa: E731
            row[kind] = {
                "games": n, "explained": short(explained([r["truth"][kind] for r in part])),
                **({"steps": short(sum(g["length"] for g in games) / n), "score": round(sum(g["score"] for g in games) / n), "kills": count("kills"), "pay": {p: short(w * count(k) / n) for p, (k, w) in PAY.items()}} if n else {}),
            }
        out.append(row)
    return out


def stage(s):
    games = {}
    for kind in KINDS:
        c = s["games"].get(kind, {}).get("all")
        if not c:
            continue
        good = c["killed"] if kind in ("full", "fixed") else c["last_form"]
        games[kind] = {"good": good, "games": c["games"], "band": [short(x) for x in interval(good, c["games"])], "killed": c["killed"], "outlasted": c["outlasted"], "lost": c["lost"], "no_boss": c["no boss"], "bombs": round(c["bombs"] / max(c["games"], 1), 2), "length_s": c.get("length_s")}
    probe = s.get("probe") and {name: {t: (lambda x: x and short(x["score"], 3))(s["probe"][layer].get(t)) for t in THINGS} for layer, name in LAYERS.items() if layer in s["probe"]}
    return {"step": s["step"], "games": games, "probe": probe, "video": s.get("video")}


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

    status, folder, runs = chain.status(), os.path.join(chain.c["games"], "stages"), {}
    by = {r["run"]: r for r in status.get("runs", [])}
    for pair in chain.scale.pairs:
        run, agent = settings.run_name(pair), settings.agent_of(pair)
        own = lambda *p, run=run: chain.at("trained", "runs", run, *p)  # noqa: E731
        now, stages = by.get(run, {}), []
        for name, at in (("start", 0), *chain.scale.stages):
            s = read(os.path.join(folder, "start-%s.json" % agent if name == "start" else "%s-%s.json" % (run, name)))
            if s:
                stages.append({"stage": name, **stage(s)})
        runs[run] = {
            "agent": agent, "step": now.get("step"), "t": now.get("t"), "sps": short(now.get("sps")), "warm": now.get("critic_only"), "done": bool(now.get("done")), "stopped": (now.get("halted") or {}).get("why") if isinstance(now.get("halted"), dict) else now.get("halted") and "fault",
            "restarts": max(len(rows(own("resumes.jsonl"))), 0), "deaths": len(rows(own("deaths.jsonl"))), "curve": curve(rows(own("feed.jsonl"))), "stages": stages,
        }
    trial = read(chain.at("trained", "trial.json"))
    return {
        "built": round(chain.now()), "status_t": status.get("t"), "stage": status.get("stage"), "paused": bool(status.get("paused")), "length": chain.scale.length, "worked_min": status.get("worked_min"), "budget_min": status.get("budget_min"),
        "card_gb": short(status.get("gpu_gb"), 3), "plan": [[n, at] for n, at in chain.scale.stages], "trial": trial and {"passed": trial["passed"], "missed": ["not judged"] if "error" in trial else [k for r in trial["runs"].values() for k, m in r.items() if not m["ok"]] + [k for k in ("memory", "speed") if not trial[k]["ok"]]},
        "pauses": pauses(rows(chain.at("trained", "pauses.jsonl"))), "runs": runs,
    }

"""results.json's metrics and results.md's sections, from the files of a finished run and the games on the Mac."""

from __future__ import annotations

import csv
import os

import numpy as np
from gthrl.speed import times

from . import context, games, measures, progress, reward, rules, settings

GAMES_CSV = "training-games.csv"
COLUMNS = ("run", "arm", "agent", "kind", "place", "seed", "game", "start", "how", "last_form", "boss_seconds", "boss_points", "boss_presses", "boss_play", "bombs_dropped", "ships_at_boss", "lost_at_boss", "ships_left", "bombs_left", "stage", "score", "distance", "cleared", "frames", "truncated")
SPAN = 500_000


def ended(played):
    played = list(played)
    return {"games": len(played), **{how: sum(g["how"] == how for g in played) for how in (measures.KILLED, measures.LEFT, measures.LOST, measures.NO_BOSS)}}


def bombs(played):
    """An agent's use of the bomb over its reach games."""
    played = list(played)
    pressed, steps = (sum(g[k] for g in played) for k in ("boss_presses", "boss_play"))
    spells = [s for g in played for s in g["bombs_kept"]]
    kept = measures.median_kept(spells)
    return {"pressed": pressed, "steps": steps, "dropped": sum(g["bombs_dropped"] for g in played) / max(1, len(played)), "usable": len(spells), "kept": kept, "by_chance": measures.kept_by_chance(pressed, steps), "kept_long": bool(spells) and (kept is None or kept >= settings.LEAST_KEPT)}


def by_part(played):
    """{part: (reached, games)}."""
    out = {}
    for (place, _), g in sorted(played.items()):
        k, n = out.get(place[:2], (0, 0))
        out[place[:2]] = k + bool(g["last_form"]), n + 1
    return out


def practice(episodes, scale):
    """The practice games per part of the run: how they ended, and the kills of those begun `settings.NEAR_S` before the clear."""
    size, out = SPAN * scale.stop_steps / settings.FULL.stop_steps, []
    late = [(e["global_step"], e["terms"]) for e in episodes if e["terms"].get("late")]
    low, high = (round(10 * s) for s in settings.NEAR_S)
    for k in range(4):
        a, b = round(k * size), scale.stop_steps if k == 3 else round((k + 1) * size)
        t = [x for s, x in late if a < s <= b]
        near = [x["first_kill"] for x in t if low <= x["late_ds"] <= high]
        kills, waits = sum(x["first_kill"] for x in t), sum(x["first_wait"] for x in t)
        out.append({"from": a, "to": b, "games": len(t), "killed": kills, "outlasted": waits, "lost": len(t) - kills - waits, "near": len(near), "near_killed": sum(near), "start_s": measures.mean([x["late_ds"] / 10 for x in t])})
    return out


def curve(rows, scale):
    """Per quarter of the run: the share of bomb presses, and the entropies of "bomb or not" and of the rest where the arm logs them."""
    out = []
    for k in range(4):
        part = [r for r in rows if k * scale.stop_steps / 4 < r["global_step"] <= (k + 1) * scale.stop_steps / 4]
        out.append({name: measures.mean([r.get(name) for r in part]) for name in ("bomb_share", "entropy", "bomb_entropy", "rest_entropy", "bomb_kl")})
    return out


def check_paid(name, episodes):
    """What was logged as paid is what the counts pay."""
    weight = reward.weights()
    for e in episodes:
        want = sum(w * e["terms"].get(k, 0) for k, w in weight.items())
        if abs(e["return"] - want) > 1e-3 * max(1.0, abs(want)):
            raise ValueError("a training game of %s returned %g, its counts give %g" % (name, e["return"], want))


def stored(reach):
    """{name: the numbers} of the agents that don't train here. ``reach``: {name: its reach games}."""
    return {name: {"kind": kind, "agent": a, "reached": list(games.reached(reach[name])), "parts": by_part(reach[name]), "ended": ended(reach[name].values()), "bombs": bombs(reach[name].values())} for kind in ("start", settings.NEITHER) for a in settings.AGENTS for name in [settings.reference(kind, a)]}


def gather(ctx, found):
    """({run: its numbers} of the finished runs, `stored`'s). ``ctx``: over the training's state; ``found``: `games.after`'s."""
    unchanged, out = stored(found[games.REACH]), {}
    for arm, pair in ctx.runs:
        name, agent = settings.run_name(arm, pair), settings.agent_of(pair)
        rd = ctx.run_dir(name)
        if not os.path.exists(os.path.join(rd, "done.json")):
            continue
        done, episodes, rows = progress.read_json(os.path.join(rd, "done.json")), progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        check_paid(name, episodes)
        reach, fixed, final = found[games.REACH][name], found[games.FIXED][name], context.played(ctx, name, "final")
        early = os.path.join(rd, "early.json")
        r = out[name] = {
            "arm": arm, "agent": agent, "reached": list(games.reached(reach)), "parts": by_part(reach), "ended": ended(reach.values()), "bombs": bombs(reach.values()), "kills": list(games.killed(fixed)), "fixed": ended(fixed.values()),
            "final": measures.of_run(final.values()), "final_ended": ended(final.values()), "practice": practice(episodes, ctx.scale), "curve": curve(rows, ctx.scale), "done": done, "early": progress.read_json(early) if os.path.exists(early) else None,
            "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))), "time": times.summary(times.read(rd)[1]), "games": {games.REACH: reach, games.FIXED: fixed, "final": {(None, s): g for s, g in final.items()}},
        }
        start, was = (unchanged[settings.reference(k, agent)]["reached"] for k in ("start", settings.NEITHER))
        r["bars"] = rules.agent(arm, agent, reach=r["reached"], start=start, stored=was, kills=r["kills"][0], pressed=r["bombs"]["pressed"], steps=r["bombs"]["steps"], stopped=done["stopped_early"])
    return out, unchanged


def judge(runs, unchanged):
    """The arms' results, what they mean together, and the coupling."""
    of = {arm: [r["bars"]["passes"] for r in runs.values() if r["arm"] == arm] for arm in (settings.WHOLE, settings.BOMB, settings.BOTH)}
    arms = {arm: rules.arm(p) for arm, p in of.items()}
    cells = [{settings.NEITHER: unchanged[settings.reference(settings.NEITHER, a)]["reached"], **{r["arm"]: r["reached"] for r in runs.values() if r["agent"] == a}} for a in settings.AGENTS]
    result, each = rules.coupled(cells, any(r["done"]["stopped_early"] for r in runs.values())) if all(len(c) == 4 for c in cells) else (rules.UNSAID, [])
    keep = rules.keep(arms, {arm: [r["reached"] for r in runs.values() if r["arm"] == arm] for arm in arms})
    return {"arms": arms, "keep": keep, "meaning": rules.MEANING[tuple(v == rules.WORKS for v in arms.values())], "coupling": result, "differences": {a: float(x) for a, x in zip(settings.AGENTS, each)}}


def interval(k, n):
    """Wilson's 95% interval."""
    p, z = k / n, 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return max(0.0, float(mid - half)), min(1.0, float(mid + half)), 0.95


def metrics(runs, unchanged, make):
    out = {}
    for name, r in {**unchanged, **runs}.items():
        k, n = r["reached"]
        out["reach[%s]" % name] = make(k / n, "share of games from 70 to 100 s before the clear that reach the last form", n, interval(k, n))
        out["bomb_share[%s]" % name] = make(r["bombs"]["pressed"] / max(1, r["bombs"]["steps"]), "share of steps in the fight", r["bombs"]["steps"])
        if r["bombs"]["kept"] is not None:
            out["bomb_kept[%s]" % name] = make(r["bombs"]["kept"], "steps, median", n)
    for name, r in runs.items():
        k, n = r["kills"]
        out["late_kills[%s]" % name] = make(k / n, "share of the fixed games", n, interval(k, n))
        if r["time"]:
            out["iteration_s[%s]" % name] = make(r["time"]["wall_s"], "s", r["time"]["iterations"][1] - r["time"]["iterations"][0] + 1)
    return out


def stopped(runs):
    """What the results say when the look on the way ended runs: their numbers are from 1M steps."""
    names = ["`%s`" % n for n, r in runs.items() if r["done"]["stopped_early"]]
    return ["%s stopped at the look on the way, so the coupling can't be said: their reach is from 1M steps, the others' from 2M." % ", ".join(names)] if names else []


def _of(k, n):
    return "%d of %d (%.0f%%)" % (k, n, 100 * k / n) if n else "-"


def _n(x, how="%.1f"):
    return "-" if x is None else how % x


def opening(judged):
    return ["; ".join("`%s`: %s" % kv for kv in judged["arms"].items()) + ". " + judged["meaning"] + (" By that, `%s` is the base of the next test." % judged["keep"] if judged["keep"] else ""), "Are the two changes coupled? %s." % judged["coupling"].capitalize()]


def reach_table(rows):
    parts = ["P%d" % (far // 10 - 1) for far in settings.REACH_PARTS]
    lines = ["| Agent | Reached the last form | From %s before the clear | Killed | Outlasted | Bomb pressed | A usable bomb is kept (steps) | With random presses as rare | Bombs dropped a game |" % ", ".join("%d to %d s" % (f, f + 10) for f in settings.REACH_PARTS), "|---" * 9 + "|"]
    for name, r in rows.items():
        b = r["bombs"]
        lines.append("| `%s` | %s | %s | %d | %d | %.1f%% | %s | %s | %.1f |" % (name, _of(*r["reached"]), ", ".join("%d" % r["parts"].get(p, (0, 0))[0] for p in parts), r["ended"][measures.KILLED], r["ended"][measures.LEFT], 100 * b["pressed"] / max(1, b["steps"]), "-" if not b["usable"] else "under half were dropped" if b["kept"] is None else "%d" % b["kept"], "-" if b["by_chance"] is None else "%.0f" % b["by_chance"], b["dropped"]))
    return lines


def sections(ctx, runs, unchanged, judged):
    yes = {True: "yes", False: "no"}
    lines = ["| Run | Reach, against its starting agent and its stored run | At least 6 points more | Late kills | Bar | Presses at the end | Looked at on the way | Meets the bars |", "|---" * 8 + "|"]
    for name, r in runs.items():
        start, was = (unchanged[settings.reference(k, r["agent"])]["reached"][0] for k in ("start", settings.NEITHER))
        early = "-" if r["early"] is None else "stopped: %s" % r["early"]["why"] if r["early"]["stops"] else "went on"
        lines.append("| `%s` (%s) | %d against %d and %d | %s | %d | %d: %s | %s | %s | %s |" % (name, r["agent"], r["reached"][0], start, was, yes[r["bars"]["reach"]], r["kills"][0], settings.LEAST_KILLS[r["agent"]], yes[r["bars"]["kills"]], r["bars"]["presses"] or "-", early, yes[r["bars"]["passes"]]))
    out = [("The verdict", lines + ["", "An arm works when both agents meet every bar. " + "; ".join("`%s`: %s" % kv for kv in judged["arms"].items()) + ". " + judged["meaning"]])]
    out.append(("The games from the middle of the fight", reach_table({**unchanged, **runs}) + ["", "In the bomb arms a usable bomb should be kept for at least %d steps, median: %s." % (settings.LEAST_KEPT, "; ".join("`%s` %s" % (n, yes[r["bombs"]["kept_long"]]) for n, r in runs.items() if settings.ARMS[r["arm"]].bomb)), "An agent that presses at random keeps a bomb the longer the rarer it presses. Only a wait well above that column says that it chooses its moment."]))
    lines = ["(`both` - `whole`) - (`bomb` - `neither`), in points of reach: %s. **%s.** It takes %d points on average, with both agents on one side, and for help `both` must be the best of each agent's four." % (", ".join("%s %+.1f" % (a, 100 * x) for a, x in judged["differences"].items()) or "-", judged["coupling"].capitalize(), 100 * settings.COUPLED_BY[0] / settings.COUPLED_BY[1])]
    out.append(("Are the two changes coupled?", lines + ["One run per agent can't tell luck in training from an effect: analysis/power.py says how often this rule is fooled.", *stopped(runs)]))
    lines = ["| Run | Steps | Practice games | Begun, s before the clear | Killed | Outlasted | Lost | Kills of those begun 10 to 40 s before |", "|---" * 8 + "|"]
    lines += ["| `%s` | %d to %d | %d | %s | %d | %d | %d | %s |" % (n, p["from"], p["to"], p["games"], _n(p["start_s"]), p["killed"], p["outlasted"], p["lost"], _of(p["near_killed"], p["near"])) for n, r in runs.items() for p in r["practice"]]
    out.append(("Practice", lines))
    lines = ["| Run | Bomb pressed, by quarter of the run | Entropy | Of \"bomb or not\" | Of the rest |", "|---" * 5 + "|"]
    lines += ["| `%s` | %s |" % (n, " | ".join(", ".join(_n(q[k] and q[k] * f, how) for q in r["curve"]) for k, f, how in (("bomb_share", 100, "%.1f%%"), ("entropy", 1, "%.2f"), ("bomb_entropy", 1, "%.2f"), ("rest_entropy", 1, "%.2f")))) for n, r in runs.items()]
    out.append(("The bomb while training", lines))
    lines = ["%d full games per run. Too few for a verdict." % len(ctx.scale.final_seeds), "", "| Run | At the boss | Ships there | Killed | Outlasted | Seconds there | Distance |", "|---" * 7 + "|"]
    lines += ["| `%s` | %d | %s | %d | %d | %s | %s |" % (n, f["at_boss"], _n(f["ships_at_boss"]), r["final_ended"][measures.KILLED], r["final_ended"][measures.LEFT], _n(f["boss_seconds"]), _n(f["distance"], "%.0f")) for n, r in runs.items() for f in [r["final"]]]
    out.append(("Full games", lines + ["", "Every game is in [%s](%s)." % (GAMES_CSV, GAMES_CSV)]))
    lines = ["Per iteration, from the trainers' always-on log.", "", "| Run | Seconds | Waiting for the games | Acting | Update | Rest | Card idle |", "|---" * 7 + "|"]
    share = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    lines += ["| `%s` | %.3f | %s | %s |" % (n, t["wall_s"], " | ".join(share(t["shares"][k]) for k in ("games", "acting", "update", "rest")), share(t["gpu_shares"] and t["gpu_shares"]["idle"])) for n, r in runs.items() for t in [r["time"]] if t]
    out.append(("Where the time went", lines))
    return out


def where(trained, before):
    """results.md's note on the stages that ran apart from this one."""
    t = sum(i.get("wall_s", 0) for i in trained["invocations"]) / 60
    return ["Three stages: the stored agents' games (the Mac, %.0f min), the training with its full games (%s, %s, %.0f min), and this one, the trained agents' games (the Mac). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's." % (before["wall_min"], trained["env"]["os"], trained["env"]["gpu"] or trained["device"], t),
            "The training ran at research `%s`, harness `%s`." % (trained["sha"][:12], trained["harness"]["sha"][:12])]


def extra(runs, unchanged, judged, before, trained):
    return {"training": {"on": {k: v for k, v in trained.items() if k != "files"}, "judged": judged, "before": before, "unchanged": unchanged, "runs": {n: {k: v for k, v in r.items() if k != "games"} for n, r in runs.items()}}}


def write_games(path, runs, reach, places):
    """``places``: {kind: `games.places_of`'s}, for the label of the game."""
    label = {(k, g["place"], g["seed"]): g["game"] for k, v in places.items() for g in v}
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        rows = [({"run": settings.reference(k, a), "arm": k, "agent": a, "kind": games.REACH}, reach[settings.reference(k, a)]) for k in ("start", settings.NEITHER) for a in settings.AGENTS]
        rows += [({"run": n, "arm": r["arm"], "agent": r["agent"], "kind": k}, played) for n, r in runs.items() for k, played in r["games"].items()]
        for about, played in rows:
            for (place, seed), g in played.items():
                row = {**g, **about, "place": place or "", "seed": seed, "game": label.get((about["kind"], place, seed), "")}
                w.writerow(["" if v is None else int(v) if isinstance(v, bool) else round(v, 3) if isinstance(v, float) else v for v in (row.get(c, "") for c in COLUMNS)])

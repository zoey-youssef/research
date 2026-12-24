"""results.json's metrics and results.md's sections, from the files of a finished run and the games on the Mac."""

from __future__ import annotations

import csv
import os

import numpy as np
from gthrl.speed import times

from . import context, games, measures, progress, reward, rules, settings

GAMES_CSV = "training-games.csv"
COLUMNS = ("run", "mark", "agent", "kind", "place", "seed", "game", "start", "how", "last_form", "boss_seconds", "boss_points", "boss_presses", "boss_play", "bombs_dropped", "ships_at_boss", "lost_at_boss", "ships_left", "bombs_left", "stage", "score", "distance", "cleared", "frames", "truncated")
SPAN = 500_000
"""The curves are told by so many steps, from the start of the stored runs on."""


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


def spans(scale):
    """[(from, to)] in steps: a `SPAN` of the full run each, the last one to its end."""
    n, size = round(settings.FULL.stop_steps / SPAN), SPAN * scale.stop_steps / settings.FULL.stop_steps
    return [(round(k * size), scale.stop_steps if k == n - 1 else round((k + 1) * size)) for k in range(n)]


def practice(episodes, scale):
    """The training games by `spans`: how the practice games ended, the kills of those begun `settings.NEAR_S` before the clear, and the length of the full games, in steps."""
    out, (low, high) = [], (round(10 * s) for s in settings.NEAR_S)
    for a, b in spans(scale):
        here = [e for e in episodes if a < e["global_step"] <= b]
        t = [e["terms"] for e in here if e["terms"].get("late")]
        full = [e["length"] for e in here if not e["terms"].get("late")]
        near = [x["first_kill"] for x in t if low <= x["late_ds"] <= high]
        kills, waits = sum(x["first_kill"] for x in t), sum(x["first_wait"] for x in t)
        out.append({"from": a, "to": b, "games": len(t), "killed": kills, "outlasted": waits, "lost": len(t) - kills - waits, "near": len(near), "near_killed": sum(near), "start_s": measures.mean([x["late_ds"] / 10 for x in t]), "full_games": len(full), "full_steps": measures.mean(full), "full_spread": float(np.std(full, ddof=1) / len(full) ** 0.5) if len(full) > 1 else None})
    return out


def curve(rows, scale):
    """By `spans`: the learning rate at the end, the share of bomb presses and the entropy."""
    out = []
    for a, b in spans(scale):
        part = [r for r in rows if a < r["global_step"] <= b]
        out.append({"from": a, "to": b, "lr": part[-1]["lr"] if part else None, **{name: measures.mean([r.get(name) for r in part]) for name in ("bomb_share", "entropy")}})
    return out


def check_paid(name, episodes):
    """What was logged as paid is what the counts pay."""
    weight = reward.weights()
    for e in episodes:
        want = sum(w * e["terms"].get(k, 0) for k, w in weight.items())
        if abs(e["return"] - want) > 1e-3 * max(1.0, abs(want)):
            raise ValueError("a training game of %s returned %g, its counts give %g" % (name, e["return"], want))


def of_reach(played, step):
    return {"step": step, "reached": list(games.reached(played)), "parts": by_part(played), "ended": ended(played.values()), "bombs": bombs(played.values())}


def stored(reach, runs):
    """{player: its numbers} of the runs' snapshots at 2M steps. ``reach``: {player: its reach games}."""
    return {name: of_reach(reach[name], settings.FULL.hold_from) for run in runs for name in [settings.player_name(run, settings.BEGAN)]}


def gather(ctx, found):
    """{run: its numbers} of the finished runs. ``ctx``: over the training's state; ``found``: `games.after`'s."""
    out = {}
    for arm, pair in ctx.runs:
        name, agent = settings.run_name(arm, pair), settings.agent_of(pair)
        rd = ctx.run_dir(name)
        done, episodes, rows = progress.read_json(os.path.join(rd, "done.json")), progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        check_paid(name, episodes)
        began = settings.player_name(name, settings.BEGAN)
        marks = {settings.BEGAN: of_reach(found[games.REACH][began], ctx.scale.hold_from)}
        for mark, side in games.snapshots(ctx, name).items():
            marks[mark] = of_reach(found[games.REACH][settings.player_name(name, mark)], side["step"])
        last = list(marks)[-1]
        fixed, final = found[games.FIXED][settings.player_name(name, last)], context.played(ctx, name, "final")
        early = os.path.join(rd, "early.json")
        r = out[name] = {
            "agent": agent, "marks": marks, "last": last, "reached": marks[last]["reached"], "kills": list(games.killed(fixed)), "fixed": ended(fixed.values()),
            "final": measures.of_run(final.values()), "final_ended": ended(final.values()), "practice": practice(episodes, ctx.scale), "curve": curve(rows, ctx.scale), "done": done, "early": progress.read_json(early) if os.path.exists(early) else None,
            "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))), "time": times.summary(times.read(rd)[1]),
            "games": {(mark, games.REACH): found[games.REACH][settings.player_name(name, mark)] for mark in marks} | {(last, games.FIXED): fixed, (last, "final"): {(None, s): g for s, g in final.items()}},
        }
        r["bars"] = rules.agent(agent, reach=r["reached"][0], kills=r["kills"][0], stopped=done["stopped_early"])
    return out


def judge(runs):
    """What the two runs come to."""
    result = rules.both([r["bars"]["passes"] for r in runs.values()])
    return {"result": result, "meaning": rules.MEANING[result], "stopped": [n for n, r in runs.items() if r["done"]["stopped_early"]]}


def interval(k, n):
    """Wilson's 95% interval."""
    p, z = k / n, 1.96
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return max(0.0, float(mid - half)), min(1.0, float(mid + half)), 0.95


def metrics(runs, make, before=None):
    """``before``: `stored`'s, where only the 2M snapshots have played."""
    out = {}
    for name, m in (before or {settings.player_name(n, mark): m for n, r in runs.items() for mark, m in r["marks"].items()}).items():
        k, n = m["reached"]
        out["reach[%s]" % name] = make(k / n, "share of games from 70 to 100 s before the clear that reach the last form", n, interval(k, n))
        out["bomb_share[%s]" % name] = make(m["bombs"]["pressed"] / max(1, m["bombs"]["steps"]), "share of steps in the fight", m["bombs"]["steps"])
    for name, r in runs.items():
        k, n = r["kills"]
        out["late_kills[%s]" % settings.player_name(name, r["last"])] = make(k / n, "share of the fixed games", n, interval(k, n))
        k = r["fixed"][measures.LEFT]
        out["late_outlasted[%s]" % settings.player_name(name, r["last"])] = make(k / n, "share of the fixed games", n, interval(k, n))
        if r["time"]:
            out["iteration_s[%s]" % name] = make(r["time"]["wall_s"], "s", r["time"]["iterations"][1] - r["time"]["iterations"][0] + 1)
    return out


def _of(k, n):
    return "%d of %d (%.0f%%)" % (k, n, 100 * k / n) if n else "-"


def _n(x, how="%.1f"):
    return "-" if x is None else how % x


def opening(judged):
    more = " %s was stopped by the check at 4M: its numbers are from where it stopped." % ", ".join("`%s`" % n for n in judged["stopped"]) if judged["stopped"] else ""
    return ["Training on to 6M steps at a held learning rate: %s. %s%s" % (judged["result"], judged["meaning"], more)]


def reach_table(rows):
    parts = ["P%d" % (far // 10 - 1) for far in settings.REACH_PARTS]
    lines = ["| Snapshot | Step | Reached the last form | From %s before the clear | Killed | Outlasted | Bomb pressed |" % ", ".join("%d to %d s" % (f, f + 10) for f in settings.REACH_PARTS), "|---" * 7 + "|"]
    for name, r in rows.items():
        b = r["bombs"]
        lines.append("| `%s` | %d | %s | %s | %d | %d | %.1f%% |" % (name, r["step"], _of(*r["reached"]), ", ".join("%d" % r["parts"].get(p, (0, 0))[0] for p in parts), r["ended"][measures.KILLED], r["ended"][measures.LEFT], 100 * b["pressed"] / max(1, b["steps"])))
    return lines


def sections(ctx, runs, judged):
    yes = {True: "yes", False: "no"}
    lines = ["| Run | Reached the last form | Its starting agent | Bar | Late kills | At 2M | Bar | The check at 4M | Meets the bars |", "|---" * 9 + "|"]
    for name, r in runs.items():
        early = "-" if r["agent"] == settings.agent_of(1) else "no answer before the end" if r["early"] is None else "%s, at step %d" % ("stopped" if r["early"]["stops"] else "went on", r["early"]["step"])
        lines.append("| `%s` (%s) | %s | %d | %d: %s | %s | %d | %d: %s | %s | %s |" % (name, r["agent"], _of(*r["reached"]), settings.START_REACH[r["agent"]], settings.LEAST_REACH[r["agent"]], yes[r["bars"]["reach"]], _of(*r["kills"]), settings.KNOWN_KILLS[name], settings.LEAST_KILLS[r["agent"]], yes[r["bars"]["kills"]], early, yes[r["bars"]["passes"]]))
    out = [("The verdict", lines + ["", "It works when both agents meet both bars. **%s.** %s" % (judged["result"].capitalize(), judged["meaning"]), "The starting agents' numbers and the late kills at 2M are 2026-12-23-boss-coupling's."])]
    out.append(("The games from the middle of the fight", reach_table({settings.player_name(n, mark): m for n, r in runs.items() for mark, m in r["marks"].items()})))
    lines = ["| Run | Killed | Outlasted | Lost |", "|---" * 4 + "|"]
    lines += ["| `%s` | %d | %d | %d |" % (settings.player_name(n, r["last"]), *(r["fixed"][how] for how in (measures.KILLED, measures.LEFT, measures.LOST))) for n, r in runs.items()]
    out.append(("The late games", ["The %d games from the end of the fight, by the last snapshot." % (len(ctx.scale.fixed_levels) * ctx.scale.fixed_each), "", *lines]))
    lines = ["Full games of the training, from the stage's start, by the steps in which they ended; +- is one standard error. Up to 2M steps they are the stored runs'. There the games began anew, so the short ones come first after it.", "", "| Run | Steps | Full games | Mean length in steps | Learning rate at the end |", "|---" * 5 + "|"]
    lines += ["| `%s` | %d to %d | %d | %s%s | %s |" % (n, p["from"], p["to"], p["full_games"], _n(p["full_steps"], "%.0f"), " +- %.0f" % p["full_spread"] if p["full_spread"] is not None else "", _n(q["lr"], "%.3g")) for n, r in runs.items() for p, q in zip(r["practice"], r["curve"])]
    out.append(("How long the full games last", lines))
    lines = ["| Run | Steps | Practice games | Begun, s before the clear | Killed | Outlasted | Lost | Kills of those begun 10 to 40 s before | Bomb pressed | Entropy |", "|---" * 10 + "|"]
    lines += ["| `%s` | %d to %d | %d | %s | %d | %d | %d | %s | %s | %s |" % (n, p["from"], p["to"], p["games"], _n(p["start_s"]), p["killed"], p["outlasted"], p["lost"], _of(p["near_killed"], p["near"]), _n(q["bomb_share"] and 100 * q["bomb_share"], "%.1f%%"), _n(q["entropy"], "%.2f")) for n, r in runs.items() for p, q in zip(r["practice"], r["curve"])]
    out.append(("Practice", lines))
    lines = ["%d full games per run, by the last snapshot. Too few for a verdict." % len(ctx.scale.final_seeds), "", "| Run | At the boss | Ships there | Killed | Outlasted | Seconds there | Distance |", "|---" * 7 + "|"]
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
    return ["Three stages: the games of the stored runs at 2M steps (the Mac, %.0f min), the training with its full games (%s, %s, %.0f min), and this one, the later snapshots' games (the Mac; those that were played while the training went on aren't in its wall clock). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's." % (before["wall_min"], trained["env"]["os"], trained["env"]["gpu"] or trained["device"], t),
            "The training ran at research `%s`, harness `%s`." % (trained["sha"][:12], trained["harness"]["sha"][:12])]


def extra(runs, judged, before, trained):
    return {"training": {"on": {k: v for k, v in trained.items() if k != "files"}, "judged": judged, "before": before, "runs": {n: {k: v for k, v in r.items() if k != "games"} for n, r in runs.items()}}}


def write_games(path, runs, places):
    """``places``: {kind: `games.places_of`'s}, for the label of the game."""
    label = {(k, g["place"], g["seed"]): g["game"] for k, v in places.items() for g in v}
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for run, r in runs.items():
            for (mark, kind), played in r["games"].items():
                for (place, seed), g in played.items():
                    row = {**g, "run": run, "mark": mark, "agent": r["agent"], "kind": kind, "place": place or "", "seed": seed, "game": label.get((kind, place, seed), "")}
                    w.writerow(["" if v is None else int(v) if isinstance(v, bool) else round(v, 3) if isinstance(v, float) else v for v in (row.get(c, "") for c in COLUMNS)])

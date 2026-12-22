"""results.json's metrics and results.md's sections for stage B, from the files of a finished run."""

from __future__ import annotations

import csv
import math
import os

from hold import reward as H
from hold import versions

from . import context, measures, progress, reward, rules, settings

GAMES_CSV = "stage-b-games.csv"
COLUMNS = ("run", "arm", "pair", "agent", "steps", "kind", "start", "seed", "stage", "score", "distance", "reach", "cleared", "how", "boss_seconds", "boss_points", "ships_at_boss", "lost_at_boss", "ships_left", "bombs_left", "presses", "shot_steps", "boss_steps", "frames", "truncated")


def gather(ctx):
    """{run name: its numbers}, of the finished runs."""
    out, sc = {}, ctx.scale
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rd = ctx.run_dir(name)
        if not os.path.exists(os.path.join(rd, "done.json")):
            continue
        curve = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        games = {(n, k): context.played(ctx, name, n, k) for n, kinds in settings.snapshots(sc).items() for k in kinds}
        out[name] = {
            "arm": arm, "pair": pair, "agent": settings.agent_of(pair), "games": games, "done": progress.read_json(os.path.join(rd, "done.json")),
            "mid": measures.of_run(games[sc.mid_steps, "final"].values()), "end": measures.of_run(games[sc.end_steps, "final"].values()),
            "held": {p: measures.mean([float(g["cleared"]) for (start, _), g in games[sc.end_steps, "held"].items() if start.endswith("-%d" % p)]) for p in range(len(sc.held_places))},
            "critic": {when: critic(curve, *span) for when, span in (("mid", (sc.critic_steps, sc.mid_steps)), ("end", (sc.mid_steps, sc.total_steps)))}, "training": training(arm, progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))), "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))),
        }
    return out


def training(arm, episodes):
    """The training games' numbers: each term's share of the reward's total size, for full games and late ones; how
    return and progress go together over full games; and how late games ended."""
    weight, out = reward.weights(arm), {}
    full, late = ([e for e in episodes if bool(e["terms"].get("late")) == x] for x in (False, True))
    for kind, es in (("full", full), ("late", late)):
        size = {k: sum(abs(w) * e["terms"].get(k, 0) for e in es) for k, w in weight.items()}
        total = sum(size.values())
        out[kind] = {"games": len(es), "shares": {k: v / total if total else None for k, v in size.items()}, "cleared": sum(e["terms"]["stage"] > 0 for e in es), "kills": sum(e["terms"]["first_kill"] > 0 for e in es), "waits": sum(e["terms"]["first_wait"] > 0 for e in es), "rest_away": sum(e["terms"]["rest_away"] for e in es), "unpaid": sum(e["terms"]["unpaid"] for e in es)}
    for how in ("kill", "wait"):  # what the late games that ended so had left, and spent
        es = [e["terms"] for e in late if e["terms"]["first_" + how]]
        out["late"][how + "s_with"] = {"bombs_used": measures.mean([t["first_bombs"] for t in es]), "ships_left": measures.mean([t["clear_ships"] / t["clears"] for t in es])}
    out["agreement"] = correlation([e["terms"]["scroll"] for e in full], [e["return"] for e in full])
    return out


def critic(curve, after, until):
    """The critic's mean error, in the trained reward's units: over all steps, and over those just before a clear (or None)."""
    rows = [r for r in curve if after < r["global_step"] <= until]
    near = [(r["value_off_clear"], r["clear_steps"]) for r in rows if r["clear_steps"]]
    return measures.mean([r["value_off"] for r in rows]), sum(v * n for v, n in near) / sum(n for _, n in near) if near else None


def correlation(x, y):
    n = len(x)
    if n < 3:
        return None
    a, b = sum(x) / n, sum(y) / n
    sx, sy = math.sqrt(sum((v - a) ** 2 for v in x)), math.sqrt(sum((v - b) ** 2 for v in y))
    return sum((u - a) * (v - b) for u, v in zip(x, y)) / (sx * sy) if sx and sy else None


def judge(runs):
    """Both rules over the 10M games, or None when a pair isn't complete."""
    rates = {arm: [r["end"]["clear_rate"] for r in sorted((r for r in runs.values() if r["arm"] == arm), key=lambda r: r["pair"])] for arm in settings.ARMS}
    clears = {arm: sum(r["end"]["clears"] for r in runs.values() if r["arm"] == arm) for arm in settings.ARMS}
    kills = {arm: sum(r["end"]["kills"] for r in runs.values() if r["arm"] == arm) for arm in settings.ARMS}
    a, b = rates[settings.CONTROL], rates[settings.CANDIDATE]
    share = {arm: kills[arm] / clears[arm] if clears[arm] else None for arm in settings.ARMS}
    out = {"rates": rates, "clears": clears, "kills": kills, "kill_share": share, "lead": rules.lead(a, b), "lead_p": rules.swap_p(a, b)}
    out["rule_1"] = rules.rule_1(a, b)
    out["rule_2"], out["rule_2_arm"] = rules.rule_2(rates, share)
    presses = {arm: measures.mean([r["end"]["presses_per_s"] for r in runs.values() if r["arm"] == arm]) for arm in settings.ARMS}
    out["presses_per_s"] = presses
    p, q = presses[settings.CONTROL], presses[settings.CANDIDATE]
    out["warning"] = p is not None and q is not None and q < p / 2 and out["lead"] <= 0
    return out


def metrics(ctx, runs, judged, make):
    """``judged``: `judge`'s, or None after an early stop."""
    out, sc = {}, ctx.scale
    if judged:
        n = len(runs) // 2
        out["lead"], out["lead_p"] = make(judged["lead"], "share of games", n), make(judged["lead_p"], "p", 2**n)
        for arm in settings.ARMS:
            out["clear_rate[%s]" % arm] = make(measures.mean(judged["rates"][arm]), "share of games", n * len(sc.final_seeds))
            if judged["kill_share"][arm] is not None:
                out["kill_share[%s]" % arm] = make(judged["kill_share"][arm], "share of clears", judged["clears"][arm])
    for name, r in runs.items():
        for k, unit in (("clear_rate", "share of games"), ("distance", "frames"), ("boss_seconds", "s"), ("ships_at_boss", "ships"), ("presses_per_s", "1/s")):
            for when, end in (("mid", "@%d" % sc.mid_steps), ("end", "")):
                if r[when][k] is not None:
                    out["%s%s[%s]" % (k, end, name)] = make(r[when][k], unit, r[when]["games"])
        out["window_reach[%s]" % name] = make(rules.median(r["done"]["windows"]["reach_s"].values()), "s before the clear", len(r["done"]["windows"]["reach_s"]))
    return out


def _n(x, how="%.2f"):
    return "-" if x is None else how % x


def opening(judged, why):
    if judged is None:
        return ["Stage B stopped after two pairs: %s. The rules need all six pairs, so neither was applied." % why]
    return [
        "Stage B, rule 1: **%s**. %s" % (judged["rule_1"], rules.NEXT[judged["rule_1"]]),
        "Stage B, rule 2, can new games skip the boss's memory address: **%s**%s." % (judged["rule_2"], " (`%s`)" % judged["rule_2_arm"] if judged["rule_2_arm"] else ""),
    ] + (["Warning sign: `%s` shoots less than half as often at the boss as `%s`, and doesn't clear more." % (settings.CANDIDATE, settings.CONTROL)] if judged["warning"] else [])


def sections(ctx, runs, judged, starts_ok):
    sc, out = ctx.scale, []
    if judged:
        lines = ["| Arm | Clears of %d games, per pair | Mean | Killed, of its clears |" % len(sc.final_seeds), "|---|---|---|---|"]
        lines += ["| `%s` | %s | %.3f | %d of %d |" % (a, ", ".join("%.2f" % x for x in judged["rates"][a]), measures.mean(judged["rates"][a]), judged["kills"][a], judged["clears"][a]) for a in settings.ARMS]
        out.append(("Stage B: the rules", lines + ["", "`lead` %.3f, `lead_p` %.4f (one-sided, over %d swaps)." % (judged["lead"], judged["lead_p"], 2 ** (len(runs) // 2))]))
    lines = ["| Run | Agent | Steps | Clears | Killed | Distance | Reach | Games at the boss | Ships there | Seconds there | Over %g s | Points there | Parts (6,000, 1,000) | Presses per s | Shot held |" % settings.LONG_FIGHT_S, "|---" * 15 + "|"]
    for name, r in runs.items():
        for when, steps in (("mid", sc.mid_steps), ("end", sc.end_steps)):
            m = r[when]
            lines.append("| `%s` | %s | %d | %d | %d | %s | %s | %d | %s | %s | %s | %s | %s, %s | %s | %s |" % (
                name, r["agent"], steps, m["clears"], m["kills"], _n(m["distance"], "%.0f"), _n(m["reach"], "%.0f"), m["at_boss"], _n(m["ships_at_boss"]), _n(m["boss_seconds"], "%.1f"), _n(m["long_fights"]), _n(m["boss_points"], "%.0f"),
                _n(m["parts"]["6000"]), _n(m["parts"]["1000"]), _n(m["presses_per_s"]), _n(m["shot_share"])))
    out.append(("Stage B: every run", lines + ["", "Parts: steps at the boss that gained at least so many points and less than the next size. Every game is in [%s](%s)." % (GAMES_CSV, GAMES_CSV)]))
    places = ["%g s before %s" % (s, "the clear" if w == "clear" else "the boss") for w, s in sc.held_places]
    lines = ["Share of games that clear the stage from the three held-out wins, at the end.", "", "| Run | %s | Late training games | They killed the first boss | It left | Full training games that killed it |" % " | ".join(places), "|---" * (5 + len(places)) + "|"]
    lines += ["| `%s` | %s | %d | %d | %d | %d |" % (n, " | ".join(_n(r["held"][p]) for p in range(len(places))), r["training"]["late"]["games"], r["training"]["late"]["kills"], r["training"]["late"]["waits"], r["training"]["full"]["kills"]) for n, r in runs.items()]
    lines += ["", "Start points: %d, all loaded and played on this machine." % starts_ok["points"], "", "Where each win's window began at the end, in seconds before its clear, and in brackets how many levels it had moved of how many. The last level is the whole fight.", ""]
    wins = list(starts_ok["last"])
    lines += ["| Run | %s |" % " | ".join("win %d" % (i + 1) for i in range(len(wins))), "|---" * (1 + len(wins)) + "|"]
    lines += ["| `%s` | %s |" % (n, " | ".join("%.0f (%d/%d)" % (r["done"]["windows"]["reach_s"][w], r["done"]["windows"]["levels"][w], starts_ok["last"][w]) for w in wins)) for n, r in runs.items()]
    out.append(("Stage B: late starts", lines))
    lines = ["Over the full games of each evaluation. Paid away: times `hold`'s rest was paid anywhere but at a stage clear. Limit: share of games in which one stop paid for all its %d scoring steps. Longest: frames, with a cap of %d." % (H.SCORED_MOST, settings.PROTOCOL["max_episode_frames"]), "",
             "| Run | Steps | Paid away | Limit | Ships lost at the boss | Ships left after a kill | Ships left when it left | Bombs left | Longest | Cut off | Critic off, all steps | Critic off, near a clear | Best game (seed) | Longest game (seed) |", "|---" * 14 + "|"]
    for name, r in runs.items():
        for when, steps in (("mid", sc.mid_steps), ("end", sc.end_steps)):
            m, games = r[when], r["games"][steps, "final"]
            best, longest = ("%d" % max(games, key=lambda k: games[k][what])[1] if games else "-" for what in ("return", "frames"))
            lines.append("| `%s` | %d | %d | %s | %s | %s | %s | %s | %d | %d | %s | %s | %s | %s |" % (name, steps, m["rests_away"], _n(m["limit"]), _n(m["lost_at_boss"]), _n(m["ships_left_killed"]), _n(m["ships_left_waited"]), _n(m["bombs_left"]), m["longest"], m["truncated"], _n(r["critic"][when][0]), _n(r["critic"][when][1]), best, longest))
    out.append(("Stage B: is the reward being cheated?", lines + ["", "The recordings of these games stay on the machine that trained (`runs/<run>/recordings/`)."]))
    terms = ("scroll", "stage", "over", "lost", versions.SCORED, "hold:still", "hold:rest")
    lines = ["Each term's share of the reward's total size in training, and how the return goes with the distance scrolled (correlation over full games).", "", "| Run | Games | Number | %s | Correlation |" % " | ".join(terms), "|---" * (4 + len(terms)) + "|"]
    for n, r in runs.items():
        for kind in ("full", "late"):
            t = r["training"][kind]
            lines.append("| `%s` | %s | %d | %s | %s |" % (n, kind, t["games"], " | ".join(_n(t["shares"].get(k)) for k in terms), _n(r["training"]["agreement"]) if kind == "full" else "-"))
    out.append(("Stage B: the reward in training", lines))
    return out


def extra(runs, judged, outcome, why):
    return {"stage_b": {"outcome": outcome, "why": why, "judged": judged, "runs": {n: {**{k: r[k] for k in ("arm", "pair", "agent", "mid", "end", "held", "training", "critic", "deaths")}, "end_of_training": r["done"]} for n, r in runs.items()}}}


def write_games(path, runs):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for name, r in runs.items():
            for (steps, kind), games in r["games"].items():
                for (start, seed), g in games.items():
                    row = {**g, "run": name, "arm": r["arm"], "pair": r["pair"], "agent": r["agent"], "steps": steps, "kind": kind, "start": start or "", "seed": seed}
                    w.writerow([int(v) if isinstance(v, bool) else round(v, 3) if isinstance(v, float) else v for v in (row.get(c, "") for c in COLUMNS)])

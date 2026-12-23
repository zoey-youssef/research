"""results.json's metrics and results.md's sections for the training, from the files of a finished run."""

from __future__ import annotations

import csv
import os

from gthrl.speed import times

from hold import versions

from . import context, measures, progress, reward, rules, settings, skill, spread

GAMES_CSV = "training-games.csv"
COLUMNS = ("run", "arm", "pair", "agent", "kind", "place", "seed", "stage", "score", "distance", "reach", "cleared", "how", "boss_seconds", "boss_points", "ships_at_boss", "lost_at_boss", "ships_left", "bombs_left", "presses", "shot_steps", "boss_steps", "frames", "truncated")
SPAN = 500_000
"""The practice games are reported per so many steps of a full run, and per as large a part of a smaller one."""
STOPPED = "In the stopped run's `starts` arm, where practice moved from the start, 0 of 486 and 0 of 431 practice games from 1.5M to 2M steps were kills."


def ended(games):
    """How games ended: {"games", "killed", "outlasted", "lost", "no boss"}."""
    games = list(games)
    return {"games": len(games), **{how: sum(g["how"] == how for g in games) for how in (measures.KILLED, measures.LEFT, measures.LOST, measures.NO_BOSS)}}


def practice(episodes, scale):
    """The practice games per part of the run: [{"from", "to", "games", "killed", "outlasted", "lost", "bombs": the mean dropped before the first clear}]."""
    size, out = SPAN * scale.stop_steps / settings.FULL.stop_steps, []
    late = [(e["global_step"], e["terms"]) for e in episodes if e["terms"].get("late")]
    for k in range(4):
        a, b = round(k * size), scale.stop_steps if k == 3 else round((k + 1) * size)
        t = [x for s, x in late if a < s <= b]
        kills, waits = sum(x["first_kill"] for x in t), sum(x["first_wait"] for x in t)
        out.append({"from": a, "to": b, "games": len(t), "killed": kills, "outlasted": waits, "lost": len(t) - kills - waits, "bombs": measures.mean([x["first_bombs"] for x in t])})
    return out


def signs(arm, episodes, games, fps):
    """Signs of a cheated reward (plan.md, "What is measured beside the verdict")."""
    weight = reward.weights(arm)
    for e in episodes:  # what was logged as paid is what the counts pay
        want = sum(w * e["terms"].get(k, 0) for k, w in weight.items())
        if abs(e["return"] - want) > 1e-3 * max(1.0, abs(want)):
            raise ValueError("a training game of `%s` returned %g, its counts give %g" % (arm, e["return"], want))
    unkilled = sum(e["terms"][versions.UNKILLED] for e in episodes)
    return {
        "clears_without_a_kill": unkilled, "of_them_paid_the_bonus": 0 if weight.get(versions.UNKILLED, 0) == -weight["stage"] else unkilled, "stray_kills": sum(e["terms"]["stray_kill"] for e in episodes),
        "longest_training_s": max((e["frames"] for e in episodes), default=0) / fps, "longest_game_s": max((g["frames"] for g in games), default=0) / fps, "unpaid_scoring_steps": sum(e["terms"]["unpaid"] for e in episodes),
    }


def gather(ctx, fixed_games):
    """({run: its numbers} of the finished runs, {agent that doesn't train: how its fixed games ended}). ``fixed_games``: `skill.after`'s."""
    sc, unchanged = ctx.scale, {}
    for a in (*settings.AGENTS, *settings.UNTRAINED, settings.KNOWN_LOST):
        games = fixed_games[settings.reference(a)]
        unchanged[a] = {**ended(games.values()), "levels": levels(games), "games_by_place": games}
    count, out = lambda r: (r[measures.KILLED], r["games"]), {}  # noqa: E731
    untrained = rules.pooled([count(unchanged[a]) for a in settings.UNTRAINED])
    for arm, pair in ctx.runs:
        name = settings.run_name(arm, pair)
        rd = ctx.run_dir(name)
        if not os.path.exists(os.path.join(rd, "done.json")):
            continue
        games = {**{k: context.played(ctx, name, k) for k in settings.KINDS}, skill.KIND: fixed_games[name]}
        done, episodes = progress.read_json(os.path.join(rd, "done.json")), progress.read_jsonl(os.path.join(rd, "episodes.jsonl"))
        agent = settings.agent_of(pair)
        fixed, before = ended(games["fixed"].values()), unchanged[agent]
        r = out[name] = {
            "arm": arm, "pair": pair, "agent": agent, "games": games, "done": done, "fixed": fixed, "levels": levels(games["fixed"]), "window": ended(games["window"].values()), "final": measures.of_run(games["final"].values()), "final_ended": ended(games["final"].values()),
            "practice": practice(episodes, sc), "signs": signs(arm, episodes, [*games["final"].values(), *games["fixed"].values()], ctx.spec.about.fps), "moves": done["windows"]["moves"], "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))),
            "time": times.summary(times.read(rd)[1]), "ships_lost_before_boss": before_the_boss(games["final"].values(), ctx.spec.about.ships),
        }
        r["last_practice"] = _late(episodes, sc)
        r["kills_kept"] = (fixed[measures.KILLED] / fixed["games"]) / (before[measures.KILLED] / before["games"])
        r["skill_kept"] = float(rules.skill_kept(count(fixed), count(before), untrained))
        r["grade"] = rules.grade(count(fixed), count(before), untrained)
        r["passes"] = rules.run_passes(r["grade"], r["moves"])
    return out, unchanged


def before_the_boss(games, ships):
    """The mean number of ships lost before the boss. A game that never got there lost them all."""
    return measures.mean([float(ships - g.get("ships_at_boss", 0)) for g in games])


def _late(episodes, scale):
    t = [e["terms"] for e in episodes if e["terms"].get("late") and e["global_step"] > scale.late_from]
    return {"games": len(t), "killed": sum(x["first_kill"] for x in t), "outlasted": sum(x["first_wait"] for x in t)}


def levels(games):
    """{level: kills} of the fixed games."""
    out = {}
    for (place, _), g in games.items():
        n = int(place[1:].split("-")[0])
        out[n] = out.get(n, 0) + (g["how"] == measures.KILLED)
    return dict(sorted(out.items()))


def judge(ctx, runs):
    """The arms' results and the pattern."""
    of = {arm: [r for r in runs.values() if r["arm"] == arm] for arm in settings.ARMS}
    results = {arm: rules.arm([(r["grade"], r["moves"]) for r in rs] if arm not in ctx.d["held_back"] else None) for arm, rs in of.items()}
    return {"arms": results, "pattern": rules.pattern(results, {arm: [r["grade"] for r in rs] for arm, rs in of.items()})}


def metrics(runs, unchanged, make):
    out = {}
    for name, r in runs.items():
        n = r["fixed"]["games"]
        out["skill_kept[%s]" % name] = make(r["skill_kept"], "of the starting agent's lead over the untrained", n)
        out["kills_kept[%s]" % name] = make(r["kills_kept"], "of the starting agent's kills", n)
        out["kills[%s]" % name] = make(r["fixed"][measures.KILLED] / n, "share of fixed games", n)
        out["moves[%s]" % name] = make(r["moves"], "window moves", len(r["done"]["windows"]["levels"]))
        w, t, f = r["window"], r["last_practice"], r["final"]
        if w["games"] and t["games"]:
            out["kills_in_windows[%s]" % name] = make(t["killed"] / t["games"], "share of practice games", t["games"])
            out["kills_in_windows_unchanged[%s]" % name] = make(w[measures.KILLED] / w["games"], "share of games", w["games"])
        for k, unit in (("clear_rate", "share of games"), ("distance", "frames"), ("ships_at_boss", "ships")):
            if f[k] is not None:
                out["%s[%s]" % (k, name)] = make(f[k], unit, f["at_boss"] if k == "ships_at_boss" else f["games"])
        if r["ships_lost_before_boss"] is not None:
            out["ships_lost_before_boss[%s]" % name] = make(r["ships_lost_before_boss"], "ships", f["games"])
        if r["time"]:
            out["iteration_s[%s]" % name] = make(r["time"]["wall_s"], "s", r["time"]["iterations"][1] - r["time"]["iterations"][0] + 1)
    for agent, r in unchanged.items():
        out["kills[%s]" % settings.reference(agent)] = make(r[measures.KILLED] / r["games"], "share of fixed games", r["games"])
    return out


def _n(x, how="%.2f"):
    return "-" if x is None else how % x


def opening(judged, worse=False):
    """``worse``: `spread.everything`'s. Then the runs show less than the plan's sentence says, and more that it doesn't."""
    text, only_pull = judged["pattern"]["text"], judged["pattern"]["chosen"] == settings.PULLED and list(judged["arms"].values()).count(rules.PASSES) == 1
    said = ["Only the hold (`%s`) keeps the kills. Without it the agents end below untrained play and outlast the boss more often: they learn something that works against the kill. Forgetting alone doesn't explain that." % settings.PULLED, "The plan's words for this outcome, fixed beforehand: \"%s\" The hold also stops an agent from learning something new, so these runs can't tell the two apart." % text]
    out = [*(said if worse and only_pull else ["The small test: %s" % text]), "; ".join("`%s` %s" % kv for kv in judged["arms"].items()) + "."]
    return out + judged["pattern"]["notes"]


def sections(ctx, runs, unchanged, judged, starts_ok, measure, sure):
    sc, out = ctx.scale, []
    kills = lambda r: ", ".join("%d" % k for k in r["levels"].values())  # noqa: E731
    lines = ["Kills in games from fixed places, %d each at levels %s, played on the Mac: the same start points and seeds for a run and its starting agent. `skill_kept` is the share kept of the starting agent's lead over the untrained networks, which kill in %s." % (sc.fixed_each, ", ".join(map(str, sc.fixed_levels)), _share(*rules.pooled([(unchanged[a][measures.KILLED], unchanged[a]["games"]) for a in settings.UNTRAINED]), of=True)), "",
             "| Run | Agent | Kills, by level | Kills | Outlasted | Lost | Unchanged agent's kills | `skill_kept` | `kills_kept` | Moves of practice | Grade | Passes |", "|---" * 12 + "|"]
    for name, r in runs.items():
        lines.append("| `%s` | %s | %s | %d of %d | %d | %d | %d | %.2f | %.2f | %d | %s | %s |" % (name, r["agent"], kills(r), r["fixed"][measures.KILLED], r["fixed"]["games"], r["fixed"][measures.LEFT], r["fixed"][measures.LOST], unchanged[r["agent"]][measures.KILLED], r["skill_kept"], r["kills_kept"], r["moves"], r["grade"], "yes" if r["passes"] else "no"))
    lines += ["", "An arm passes when both its runs are \"kept\" or \"better\" and practice moved back at least %d times in each. %s" % (settings.LEAST_MOVES, "; ".join("`%s`: %s" % kv for kv in judged["arms"].items()) + ".")]
    out.append(("The verdict", lines + spread.beside(sure, runs)))
    out.append(("How sure the grades are", spread.lines(sure, runs)))
    lines = ["| Agent | Kills, by level | Kills | Outlasted | Lost |", "|---|---|---|---|---|"]
    lines += ["| %s, unchanged | %s | %d of %d | %d | %d |" % (a, kills(r), r[measures.KILLED], r["games"], r[measures.LEFT], r[measures.LOST]) for a, r in unchanged.items()]
    out.append(("The measure's own test", lines + ["", "Played before the training. `%s` is the stopped run's agent that had lost its kills, the untrained networks never had any skill. %s" % (settings.KNOWN_LOST, ("The measure is blind: %s." % measure["blind"]) if measure["blind"] else "The measure grades all three \"lost\" against both starting agents.")]))
    lines = ["| Run | Steps | Games | Killed | Outlasted | Lost | Bombs used |", "|---" * 7 + "|"]
    lines += ["| `%s` | %d to %d | %d | %d | %d | %d | %s |" % (n, p["from"], p["to"], p["games"], p["killed"], p["outlasted"], p["lost"], _n(p["bombs"])) for n, r in runs.items() for p in r["practice"]]
    lines += ["", STOPPED + " Here practice settles where kills are rare, so this share doesn't say how good an agent is (plan.md, \"Why the pass rule changed\").", "", "Each window's level at the end, of how many. Level n begins %g + %g n seconds before the clear. All start points loaded and played on this machine: %d." % (settings.WINDOW_FAR_S, settings.WINDOW_STEP_S, starts_ok["points"]), ""]
    wins = list(starts_ok["last"])
    lines += ["| Run | %s | Moves |" % " | ".join("win %d" % (i + 1) for i in range(len(wins))), "|---" * (2 + len(wins)) + "|"]
    lines += ["| `%s` | %s | %d |" % (n, " | ".join("%d/%d" % (r["done"]["windows"]["levels"][w], starts_ok["last"][w]) for w in wins), r["moves"]) for n, r in runs.items()]
    out.append(("Practice games", lines))
    lines = ["The run's practice games after %d steps, and its unchanged starting agent in the same windows." % sc.late_from, "", "| Run | Practice games | Killed | Outlasted | Unchanged agent's games | Killed | Outlasted |", "|---" * 7 + "|"]
    lines += ["| `%s` | %d | %s | %s | %d | %s | %s |" % (n, t["games"], _share(t["killed"], t["games"]), _share(t["outlasted"], t["games"]), w["games"], _share(w[measures.KILLED], w["games"]), _share(w[measures.LEFT], w["games"])) for n, r in runs.items() for t, w in [(r["last_practice"], r["window"])]]
    out.append(("Against forgetting", lines))
    out.append(("After the pull", spread.after_the_pull(sure)))
    lines = ["%d full games per run. Too few for a verdict." % len(sc.final_seeds), "", "| Run | At the boss | Ships lost before it | Ships there | Killed | Outlasted | Distance | Reach | Seconds there | Presses per s |", "|---" * 10 + "|"]
    lines += ["| `%s` | %d | %s | %s | %d | %d | %s | %s | %s | %s |" % (n, f["at_boss"], _n(r["ships_lost_before_boss"]), _n(f["ships_at_boss"]), r["final_ended"][measures.KILLED], r["final_ended"][measures.LEFT], _n(f["distance"], "%.0f"), _n(f["reach"], "%.0f"), _n(f["boss_seconds"], "%.1f"), _n(f["presses_per_s"])) for n, r in runs.items() for f in [r["final"]]]
    out.append(("Full games", lines + ["", "Every game is in [%s](%s)." % (GAMES_CSV, GAMES_CSV)]))
    lines = ["| Run | First-stage clears without a kill, in training | Of them paid the stage bonus | Kill points with no boss | Longest training game (s) | Longest evaluation game (s) | Scoring steps past the limit |", "|---" * 7 + "|"]
    lines += ["| `%s` | %d | %d | %d | %.0f | %.0f | %d |" % (n, *(r["signs"][k] for k in ("clears_without_a_kill", "of_them_paid_the_bonus", "stray_kills", "longest_training_s", "longest_game_s", "unpaid_scoring_steps"))) for n, r in runs.items()]
    out.append(("Is the reward being cheated?", lines))
    lines = ["Per iteration, from the trainers' always-on log. The evaluation runs in processes of its own beside the training.", "", "| Run | Seconds | Waiting for the games | Acting | Update | Rest | Card idle |", "|---" * 7 + "|"]
    share = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    lines += ["| `%s` | %.3f | %s | %s |" % (n, t["wall_s"], " | ".join(share(t["shares"][k]) for k in ("games", "acting", "update", "rest")), share(t["gpu_shares"] and t["gpu_shares"]["idle"])) for n, r in runs.items() for t in [r["time"]] if t]
    seconds = {k: [g["seconds"] for r in runs.values() for g in r["games"][k].values()] for k in (*settings.KINDS, skill.KIND)}
    lines += ["", "An evaluation game took %s. The fixed ones were played on the Mac, the others beside the training." % "; ".join("%.1f s (%s, %d games)" % (sum(v) / len(v), k, len(v)) for k, v in seconds.items() if v)]
    lines += ["", "What the log itself costs isn't in this table: `gthrl` measures that apart, on this card (lib/gthrl/README.md, \"What it costs\")."]
    out.append(("Where the time went", lines))
    return out


def _share(k, n, of=False):
    if of:
        return "%d of %d games (%.1f%%)" % (k, n, 100 * k / n)
    return "%d (%.0f%%)" % (k, 100 * k / n) if n else "-"


def where(trained, measure):
    """results.md's notes on the two stages that ran apart from this one."""
    t = sum(i.get("wall_s", 0) for i in trained["invocations"]) / 60
    return [
        "Three stages: the measure's test (the Mac, %.0f min), the training with its full games and those in its last windows (%s, %s, %.0f min), and this one, the trained agents' fixed games (the Mac). results.json's wall clock and `env` are this one's, except `env.gpu`, which is the training's; the rest of the training's are in `training.on`." % (measure["wall_min"], trained["env"]["os"], trained["env"]["gpu"] or trained["device"], t),
        "**Seen before the measure's test:** while building, a trial on the real game played 8 of each unchanged agent's fixed games, and their kills were seen (0 to 2 per agent). The code of the games and the rule didn't change after that, and the test played those games again.",
        "**The code changed after the training,** in the commits \"results say how sure each grade is\", \"results.json names the card that trained\" and \"the results say no more than the runs show\": only the report, its intervals and the tests of the gates. The code of the games, the rule and the training is the one that ran, which `stage.other_code` compares before a grading.",
        "**The measure's test was played at \"the measure that compares with untrained networks\" and kept.** The first shake-down then failed on a faulty check: it looked for the card's times in the log as text, with a space that the log doesn't have. The fix (\"the shake-down reads the time log as JSON\") is in none of the files the test comes from. The second shake-down passed.",
        "**The 12 s rule misses a few kills.** A kill counts when a step gains 10,000 points in the 12 s before the clear. In the review three fixed games looked like kills that it doesn't count: `later+pull-pair2` L4-090 (12.8 s before the clear), `unchanged-LR-seed1` L5-108 and `unchanged-untrained-3` L3-206. Counted as kills they change no grade. In a full game of `later+kill-pair2` (seed 1035) two parts destroyed in one step gave 12,000 points without a kill. `later+kill` wouldn't have paid a kill like the first. Before this reward is used again, the 12 s need another look.",
        "The training ran at research `%s`, a commit from before the branch was rebased (its code is the tree `training.on.inputs.src` in results.json), harness `%s`." % (trained["sha"][:12], trained["harness"]["sha"][:12]),
    ]


def extra(runs, unchanged, judged, measure, trained, sure):
    keep = ("arm", "pair", "agent", "fixed", "levels", "skill_kept", "kills_kept", "grade", "passes", "moves", "window", "last_practice", "practice", "final", "final_ended", "ships_lost_before_boss", "signs", "time", "deaths")
    return {"training": {"on": {k: v for k, v in trained.items() if k != "files"}, "judged": judged, "how_sure": sure, "measure": measure, "unchanged": {a: {k: v for k, v in r.items() if k != "games_by_place"} for a, r in unchanged.items()}, "runs": {n: {**{k: r[k] for k in keep}, "end_of_training": r["done"]} for n, r in runs.items()}}}


def write_games(path, runs, unchanged):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        rows = [({"run": settings.reference(a), "arm": "", "pair": "", "agent": a, "kind": skill.KIND}, r["games_by_place"]) for a, r in unchanged.items()]
        rows += [({"run": n, "arm": r["arm"], "pair": r["pair"], "agent": r["agent"], "kind": k}, games) for n, r in runs.items() for k, games in r["games"].items()]
        for about, games in rows:
            for (place, seed), g in games.items():
                row = {**g, **about, "place": place or "", "seed": seed}
                w.writerow([int(v) if isinstance(v, bool) else round(v, 3) if isinstance(v, float) else v for v in (row.get(c, "") for c in COLUMNS)])

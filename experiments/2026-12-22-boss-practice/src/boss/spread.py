"""How sure the grades are, and what the practice games say of them: 95% intervals from the games played, the chance of a pass, the kills after the
pull's end, and what each ending paid. It changes no grade. Added once the grades were known.

A run and its starting agent played the same start points and seeds, so their games are drawn again in pairs; the untrained networks' are drawn
apart. Two ways: by game (each counts as independent; every level keeps its number), and by win (the ten recorded wins behind the start points
are drawn again with all their games, the same wins for every player), which also covers which wins they are."""

from __future__ import annotations

import collections
import os
import statistics

import numpy as np

from hold import versions

from . import measures, progress, reward, settings, skill, starts

DRAWS, TRIES, SHARES, PARTS, CUTS = 20_000, 200_000, (0, 0.5, 0.75, 1), 5, (0.2, 0.4, 0.5, 0.6, 0.8)
"""`CUTS`: where the time after the pull is cut in two for `same_places`, as shares of it."""


def kills(games, wins):
    """(level, game) -> killed, as an array, from {(place, seed): game}; and which win each game of a level starts from (`skill.places`)."""
    levels = sorted({int(place[1:].split("-")[0]) for place, _ in games})
    each = len(games) // len(levels)
    at = {tuple(int(v) for v in place[1:].split("-")): g["how"] == measures.KILLED for (place, _), g in games.items()}
    return np.array([[at[level, i] for i in range(each)] for level in levels], float), np.arange(each) % wins


def rates(players, win_of, rng, by_win):
    """(draws, players): the kill rates over the same drawn games. ``players``: (player, level, game)."""
    n_levels, n = players.shape[1:]
    if by_win:
        wins = int(win_of.max()) + 1
        groups = np.stack([players[:, :, win_of == w].sum((1, 2)) for w in range(wins)], 1)
        sizes = np.bincount(win_of) * n_levels
        pick = rng.integers(0, wins, (DRAWS, wins))
        return (groups[:, pick].sum(2) / sizes[pick].sum(1)).T
    total = np.zeros((DRAWS, len(players)))
    for level in range(n_levels):
        for at in range(0, DRAWS, 1000):
            total[at : at + 1000] += players[:, level][:, rng.integers(0, n, (min(1000, DRAWS - at), n))].sum(2).T
    return total / (n * n_levels)


def ends(v):
    return [float(x) for x in np.percentile(v, [2.5, 97.5])]


def of_run(run, start, untrained, win_of, seed=0):
    """{"by_game", "by_win": 95% of `skill_kept`; "at_the_bar", "at_the_bar_by_win": the share of all draws there or above; "to_start",
    "to_untrained": 95% of the difference in kill rates, by game; "no_lead", "no_lead_by_win": the share of the draws in which the starting agent
    has no lead. Those have no `skill_kept`: they are in no interval and count as below the bar. None for an interval without any draw."""
    rng, out, (a, b) = np.random.default_rng(seed), {}, settings.KEPT_SHARE
    for how, more in (("by_game", ""), ("by_win", "_by_win")):
        if how == "by_win":  # everyone starts from the same wins, the untrained networks too
            r, s, *u = rates(np.stack([run, start, *untrained]), win_of, rng, True).T
        else:
            (r, s), u = rates(np.stack([run, start]), win_of, rng, False).T, [rates(x[None], win_of, rng, False)[:, 0] for x in untrained]
        u = np.mean(u, 0)
        leads = s > u
        kept = (r - u)[leads] / (s - u)[leads]
        out.update({how: ends(kept) if len(kept) else None, "at_the_bar" + more: float(np.sum(kept >= a / b) / DRAWS), "no_lead" + more: float(1 - leads.mean())})
        if how == "by_game":
            out.update(to_start=ends(r - s), to_untrained=ends(r - u))
    return out


def bar(start, untrained):
    """The fewest kills graded "kept". ``start``, ``untrained``: (kills, games)."""
    (k, n), (u, m), (a, b) = start, untrained, settings.KEPT_SHARE
    return -(-(u * n * b + a * (k * m - u * n)) // (m * b))  # exact, in whole numbers


def chance(start, untrained, share, seed=0):
    """How often a run with ``share`` of the skill left is graded "kept" or better. The true rates are drawn from what the counts allow (Beta,
    Jeffreys)."""
    rng = np.random.default_rng(seed)
    draw = lambda k, n: rng.beta(k + 0.5, n - k + 0.5, TRIES)  # noqa: E731
    u, s = draw(*untrained), draw(*start)
    return float(np.mean(rng.binomial(start[1], np.clip(u + share * (s - u), 0, 1)) >= bar(start, untrained)))


def ending(terms):
    return measures.KILLED if terms["first_kill"] else measures.LEFT if terms["clears"] else measures.LOST


def late_games(ctx, name):
    """A run's practice games that ended after the pull's end."""
    return [e for e in progress.read_jsonl(os.path.join(ctx.run_dir(name), "episodes.jsonl")) if e["terms"]["late"] and e["global_step"] > ctx.scale.late_from]


def same_places(ctx, names, seed=0):
    """Do the kills fall after the pull at the same places? For each of `CUTS`: the runs' kills after it, and how many would come there if within each
    run, win and level the kills fell on its games in any order; "p": how often such an order has as few or fewer (`TRIES` orders)."""
    rng, sc, groups = np.random.default_rng(seed), ctx.scale, collections.defaultdict(list)
    for n in names:
        for e in late_games(ctx, n):
            groups[n, e["terms"]["late_win"], e["terms"]["late_level"]].append((e["global_step"], ending(e["terms"]) == measures.KILLED))
    out = []
    for share in CUTS:
        cut, seen, expected, orders = sc.late_from + share * (sc.stop_steps - sc.late_from), 0, 0.0, np.zeros(TRIES, int)
        for g in groups.values():
            after, killed = sum(s > cut for s, _ in g), sum(k for _, k in g)
            seen, expected = seen + sum(k for s, k in g if s > cut), expected + after * killed / len(g)
            if after and killed:
                orders += rng.hypergeometric(killed, len(g) - killed, after, TRIES)
        out.append({"cut": cut, "killed": seen, "expected": expected, "p": float(np.mean(orders <= seen))})
    return out


def practice(ctx, name):
    """A run's practice games after the pull's end: {"parts": [{"from", "to", "games", "killed"}], "pay": {ending: {"games", "mean"}}, "gap": what an
    outlasted game paid above a lost one, {term: on average}, or None}."""
    sc, games = ctx.scale, late_games(ctx, name)
    at = [sc.late_from + (sc.stop_steps - sc.late_from) * i / PARTS for i in range(PARTS + 1)]
    parts = [[e for e in games if a < e["global_step"] <= b] for a, b in zip(at, at[1:])]
    pay = {how: [e["return"] for e in games if ending(e["terms"]) == how] for how in (measures.KILLED, measures.LEFT, measures.LOST)}
    weight, terms = reward.weights(name.rsplit("-pair", 1)[0]), {how: [e["terms"] for e in games if ending(e["terms"]) == how] for how in (measures.LEFT, measures.LOST)}
    mean = lambda how, k: statistics.mean(t.get(k, 0) for t in terms[how])  # noqa: E731
    gap = {k: w * (mean(measures.LEFT, k) - mean(measures.LOST, k)) for k, w in weight.items()} if all(terms.values()) else None
    return {"gap": gap, "parts": [{"from": a, "to": b, "games": len(p), "killed": sum(ending(e["terms"]) == measures.KILLED for e in p)} for a, b, p in zip(at, at[1:], parts)],
            "pay": {how: {"games": len(v), "mean": statistics.mean(v) if v else None} for how, v in pay.items()}}


def everything(ctx, runs, unchanged, wins):
    """{"runs": {run: `of_run`'s, "bar" and `practice`'s}, "chance": {share: {agent: `chance`'s, ..., "both"}}, "same_places": `same_places` of the
    pull's runs, "fixed_from": the fixed games' first and last start, in seconds before the clear, "worse": every run that lost its skill kills less
    often than the untrained networks and outlasts more often than its starting agent}."""
    grid = {a: kills(r["games_by_place"], wins) for a, r in unchanged.items()}
    none = [grid[a][0] for a in settings.UNTRAINED]
    count = {a: (r[measures.KILLED], r["games"]) for a, r in unchanged.items()}
    pool = tuple(map(sum, zip(*(count[a] for a in settings.UNTRAINED))))
    out = {n: {**of_run(kills(r["games"][skill.KIND], wins)[0], grid[r["agent"]][0], none, grid[r["agent"]][1]), "bar": bar(count[r["agent"]], pool), **practice(ctx, n)} for n, r in runs.items()}
    table = {}
    for share in SHARES:
        each = {a: chance(count[a], pool, share) for a in settings.AGENTS}
        table[str(share)] = {**each, "both": float(np.prod(list(each.values())))}
    before = {p["file"]: p["before_clear"] for p in progress.read_json(os.path.join(ctx.d["starts"], starts.MANIFEST))["points"]}
    begun = [before[g["start"]] for r in runs.values() for g in r["games"][skill.KIND].values()]
    share = lambda r, how: r[how] / r["games"]  # noqa: E731
    lost = [r for r in runs.values() if not r["passes"]]
    worse = bool(lost) and all(share(r["fixed"], measures.KILLED) < pool[0] / pool[1] and share(r["fixed"], measures.LEFT) > share(unchanged[r["agent"]], measures.LEFT) for r in lost)
    return {"runs": out, "chance": table, "same_places": same_places(ctx, [n for n, r in runs.items() if r["arm"] == settings.PULLED]), "fixed_from": [min(begun), max(begun)], "worse": worse}


def two(v, k=1, form="%.2f"):
    return (form + " to " + form) % (k * v[0], k * v[1]) if v else "-"


def beside(found, runs):
    """What stands beside the verdict: how far each passing run is over its bar, and what a "lost" is worth."""
    percent = lambda x: "%.1f%%" % (100 * x)  # noqa: E731
    out = ["**`%s` passes by %d kills** (%d, bar %d). Its games drawn again reach the bar in %s of draws; with the recorded wins drawn again instead, in %s." % (n, runs[n]["fixed"][measures.KILLED] - r["bar"], runs[n]["fixed"][measures.KILLED], r["bar"], percent(r["at_the_bar"]), percent(r["at_the_bar_by_win"])) for n, r in found["runs"].items() if runs[n]["passes"]]
    lost = ["`%s` %s" % (n, two(r["by_game"])) for n, r in found["runs"].items() if not runs[n]["passes"]]
    if lost:
        out.append("**A \"lost\" isn't proof by itself:** an arm that kept all its skill passes in only %.0f%% of tries. What each is worth shows in the 95%% interval of its `skill_kept` (the bar is %.2f): %s." % (100 * found["chance"]["1"]["both"], settings.KEPT_SHARE[0] / settings.KEPT_SHARE[1], "; ".join(lost)))
    return [x for line in out for x in ("", line)]


def lines(found, runs):
    """results.md's section on the intervals."""
    out = ["95% intervals, from the games played. By game: each game counts as independent. By win: the recorded wins behind the start points are drawn again with all their games, the same wins for every player. By game, a run and its starting agent are drawn in pairs. A draw in which the starting agent has no lead over the untrained networks has no `skill_kept`: it is in no interval, and counts as below the bar. This changes no grade, and was added once they were known.", "",
           "| Run | `skill_kept` | By game | By win | Draws without a lead, by game and by win | Kills in 100 games more than its starting agent, by game | More than the untrained, by game | Grade |", "|---" * 8 + "|"]
    out += ["| `%s` | %.2f | %s | %s | %.1f%%, %.1f%% | %s | %s | %s |" % (n, runs[n]["skill_kept"], two(r["by_game"]), two(r["by_win"]), 100 * r["no_lead"], 100 * r["no_lead_by_win"], two(r["to_start"], 100, "%+.1f"), two(r["to_untrained"], 100, "%+.1f"), runs[n]["grade"]) for n, r in found["runs"].items()]
    agents = list(settings.AGENTS)
    out += ["", "How often a run is graded \"kept\" or better, by the share of its skill that is truly left, simulated from the counts of the measure's own test. An arm needs both runs.", "",
            "| Skill left | %s | Both, so the arm passes |" % " | ".join("From %s" % a for a in agents), "|---" * (2 + len(agents)) + "|"]
    return out + ["| %.0f%% | %s | %.1f%% |" % (100 * float(k), " | ".join("%.1f%%" % (100 * v[a]) for a in agents), 100 * v["both"]) for k, v in found["chance"].items()]


def after_the_pull(found):
    """results.md's section on the practice games once the pull is gone."""
    first = next(iter(found["runs"].values()))["parts"]
    out = ["Practice games once the pull has faded to 0, for every run: kills of games, by the step the game ended. The grades above are from the end of this time, so they judge no more than these steps without the pull.", "",
           "| Run | %s |" % " | ".join("%.1fM to %.1fM" % (p["from"] / 1e6, p["to"] / 1e6) for p in first), "|---" * (1 + len(first)) + "|"]
    out += ["| `%s` | %s |" % (n, " | ".join("%d of %d" % (p["killed"], p["games"]) for p in r["parts"])) for n, r in found["runs"].items()]
    if found["same_places"]:
        out += ["", "Do the held runs (`%s`) kill less often with time at the same places? Kills after a cut, against how many would come there if, within each run, win and level, the time didn't matter. The first look at the counts suggested the cut at 1.7M, so all the cuts are here, and none was fixed beforehand." % settings.PULLED, "", "| Cut at | Kills after it | Expected | Chance of as few or fewer |", "|---|---|---|---|"]
        out += ["| %.2fM | %d | %.1f | %.3f |" % (c["cut"] / 1e6, c["killed"], c["expected"], c["p"]) for c in found["same_places"]]
    mean = lambda x: "-" if x["mean"] is None else "%.1f (%d)" % (x["mean"], x["games"])  # noqa: E731
    out += ["", "What such a game paid on average, by its ending, with the number of games. The last columns split what outlasting pays above losing. Distance in these games is only what comes after the clear, since the stage stands still at the boss. The game over comes in both endings.", "", "| Run | Killed | Outlasted | Lost | Outlasted above lost | Distance | Stage bonus | Scoring steps | Ships lost | Game over |", "|---" * 10 + "|"]
    for n, r in found["runs"].items():
        left, lost = r["pay"][measures.LEFT]["mean"], r["pay"][measures.LOST]["mean"]
        g = r["gap"]
        split = ["-"] * 6 if g is None else ["%.1f" % (left - lost), *("%+.1f" % v for v in (g["scroll"], g["stage"] + g.get(versions.UNKILLED, 0), g[versions.SCORED], g["lost"], g["over"]))]
        out.append("| `%s` | %s | %s |" % (n, " | ".join(mean(r["pay"][k]) for k in (measures.KILLED, measures.LEFT, measures.LOST)), " | ".join(split)))
    return out

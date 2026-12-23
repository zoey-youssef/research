"""How sure the grades are, and what the practice games say of them: 95% intervals from the games played, the chance of a pass, the kills after the
pull's end, and what each ending paid. It changes no grade. Added once the grades were known.

A run and its starting agent played the same start points and seeds, so their games are drawn again in pairs; the untrained networks' are drawn
apart. Two ways: by game (each counts as independent; every level keeps its number), and by win (the ten recorded wins behind the start points
are drawn again with all their games), which also covers which wins they are."""

from __future__ import annotations

import os
import statistics

import numpy as np

from . import measures, progress, settings, skill

DRAWS, TRIES, SHARES, PARTS = 20_000, 200_000, (0, 0.5, 0.75, 1), 5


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
    """{"by_game", "by_win": 95% of `skill_kept`; "at_the_bar", "at_the_bar_by_win": the share of the draws there or above; "to_start",
    "to_untrained": 95% of the difference in kill rates, by game; "no_lead": the share of the draws by win in which the starting agent has no lead,
    which count for no `skill_kept`}. None instead of an interval when it has none in any draw."""
    rng, out, (a, b) = np.random.default_rng(seed), {}, settings.KEPT_SHARE
    for how, more in (("by_game", ""), ("by_win", "_by_win")):
        r, s = rates(np.stack([run, start]), win_of, rng, how == "by_win").T
        u = np.mean([rates(x[None], win_of, rng, how == "by_win")[:, 0] for x in untrained], 0)
        leads = s > u
        kept = (r - u)[leads] / (s - u)[leads]
        out[how], out["at_the_bar" + more] = (ends(kept), float(np.mean(kept >= a / b))) if len(kept) else (None, None)
        if how == "by_game":
            out.update(to_start=ends(r - s), to_untrained=ends(r - u))
        else:
            out["no_lead"] = float(1 - leads.mean())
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


def practice(ctx, name):
    """A run's practice games after the pull's end: {"parts": [{"from", "to", "games", "killed"}], "pay": {ending: {"games", "mean"}}}."""
    sc = ctx.scale
    games = [e for e in progress.read_jsonl(os.path.join(ctx.run_dir(name), "episodes.jsonl")) if e["terms"]["late"] and e["global_step"] > sc.late_from]
    at = [sc.late_from + (sc.stop_steps - sc.late_from) * i / PARTS for i in range(PARTS + 1)]
    parts = [[e for e in games if a < e["global_step"] <= b] for a, b in zip(at, at[1:])]
    pay = {how: [e["return"] for e in games if ending(e["terms"]) == how] for how in (measures.KILLED, measures.LEFT, measures.LOST)}
    return {"parts": [{"from": a, "to": b, "games": len(p), "killed": sum(ending(e["terms"]) == measures.KILLED for e in p)} for a, b, p in zip(at, at[1:], parts)],
            "pay": {how: {"games": len(v), "mean": statistics.mean(v) if v else None} for how, v in pay.items()}}


def everything(ctx, runs, unchanged, wins):
    """{"runs": {run: `of_run`'s, "bar" and `practice`'s}, "chance": {share: {agent: `chance`'s, ..., "both"}}}."""
    grid = {a: kills(r["games_by_place"], wins) for a, r in unchanged.items()}
    none = [grid[a][0] for a in settings.UNTRAINED]
    count = {a: (r[measures.KILLED], r["games"]) for a, r in unchanged.items()}
    pool = tuple(map(sum, zip(*(count[a] for a in settings.UNTRAINED))))
    out = {n: {**of_run(kills(r["games"][skill.KIND], wins)[0], grid[r["agent"]][0], none, grid[r["agent"]][1]), "bar": bar(count[r["agent"]], pool), **practice(ctx, n)} for n, r in runs.items()}
    table = {}
    for share in SHARES:
        each = {a: chance(count[a], pool, share) for a in settings.AGENTS}
        table[str(share)] = {**each, "both": float(np.prod(list(each.values())))}
    return {"runs": out, "chance": table}


def two(v, k=1, form="%.2f"):
    return (form + " to " + form) % (k * v[0], k * v[1]) if v else "-"


def beside(found, runs):
    """What stands beside the verdict: how far each passing run is over its bar, and what a "lost" is worth."""
    percent = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    out = ["**`%s` passes by %d kills** (%d, bar %d). Its games drawn again reach the bar in %s of draws; with the recorded wins drawn again too, in %s, so the pass depends that much on which wins the games start from." % (n, runs[n]["fixed"][measures.KILLED] - r["bar"], runs[n]["fixed"][measures.KILLED], r["bar"], percent(r["at_the_bar"]), percent(r["at_the_bar_by_win"])) for n, r in found["runs"].items() if runs[n]["passes"]]
    lost = ["`%s` %s" % (n, two(r["by_game"])) for n, r in found["runs"].items() if not runs[n]["passes"]]
    if lost:
        out.append("**A \"lost\" isn't proof by itself:** an arm that kept all its skill passes in only %.0f%% of tries. What each is worth shows in the 95%% interval of its `skill_kept` (the bar is %.2f): %s." % (100 * found["chance"]["1"]["both"], settings.KEPT_SHARE[0] / settings.KEPT_SHARE[1], "; ".join(lost)))
    return [x for line in out for x in ("", line)]


def lines(found, runs):
    """results.md's section on the intervals."""
    out = ["95% intervals, from the games played. By game: each game counts as independent. By win: the recorded wins behind the start points are drawn again with all their games. A run and its starting agent are drawn in pairs. This changes no grade, and was added once they were known.", "",
           "| Run | `skill_kept` | By game | By win | Kills in 100 games more than its starting agent, by game | More than the untrained, by game | Grade |", "|---" * 7 + "|"]
    out += ["| `%s` | %.2f | %s | %s | %s | %s | %s |" % (n, runs[n]["skill_kept"], two(r["by_game"]), two(r["by_win"]), two(r["to_start"], 100, "%+.1f"), two(r["to_untrained"], 100, "%+.1f"), runs[n]["grade"]) for n, r in found["runs"].items()]
    agents = list(settings.AGENTS)
    out += ["", "How often a run is graded \"kept\" or better, by the share of its skill that is truly left, simulated from the counts of the measure's own test. An arm needs both runs.", "",
            "| Skill left | %s | Both, so the arm passes |" % " | ".join("From %s" % a for a in agents), "|---" * (2 + len(agents)) + "|"]
    return out + ["| %.0f%% | %s | %.1f%% |" % (100 * float(k), " | ".join("%.1f%%" % (100 * v[a]) for a in agents), 100 * v["both"]) for k, v in found["chance"].items()]


def after_the_pull(found):
    """results.md's section on the practice games once the pull is gone."""
    first = next(iter(found["runs"].values()))["parts"]
    out = ["Practice games once the pull has faded to 0, for every run: kills of games, by the step the game ended. The windows still move back on kills in this time, so a falling share can also mean harder places. The grades above are from the end of this time, so they judge no more than these steps without the pull.", "",
           "| Run | %s |" % " | ".join("%.1fM to %.1fM" % (p["from"] / 1e6, p["to"] / 1e6) for p in first), "|---" * (1 + len(first)) + "|"]
    out += ["| `%s` | %s |" % (n, " | ".join("%d of %d" % (p["killed"], p["games"]) for p in r["parts"])) for n, r in found["runs"].items()]
    mean = lambda x: "-" if x["mean"] is None else "%.1f (%d)" % (x["mean"], x["games"])  # noqa: E731
    out += ["", "What such a game paid on average, by its ending, with the number of games. What outlasting pays above losing is what waiting is worth to the agent.", "", "| Run | Killed | Outlasted | Lost | Outlasted above lost |", "|---" * 5 + "|"]
    for n, r in found["runs"].items():
        left, lost = r["pay"][measures.LEFT]["mean"], r["pay"][measures.LOST]["mean"]
        out.append("| `%s` | %s | %s |" % (n, " | ".join(mean(r["pay"][k]) for k in (measures.KILLED, measures.LEFT, measures.LOST)), "-" if None in (left, lost) else "%.1f" % (left - lost)))
    return out

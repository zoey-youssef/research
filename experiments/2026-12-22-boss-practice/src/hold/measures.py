"""Stage A's metrics, from the tables `hold.replays` gathers."""

from __future__ import annotations

import numpy as np

from scoring import analysis, candidates, rules, steps

from . import rule, stops, versions

STRETCHES = (140.0, 300.0)
SCORING = {"waiting": 0, "scoring": 100}
"""{how the added time is spent: the points of each of its steps}."""
FIRST_STAGE = 0


class Ranking(analysis.Ranking):
    """The copied ranking, over `hold.versions` instead of its own candidates."""

    def __init__(self, games, game):
        super().__init__(games, game)
        self.counts = [versions.counts(g["table"], g["credit"], g["clock"], game.fps) for g in games]
        self.weights = versions.weights()


def judged(ranking, **how):
    """`analysis.judged`, which stops where no game beats the boss: here that is "no pairs"."""
    if ranking.measure(versions.CONTROL, **how)["agree_boss"] is not None:
        return analysis.judged(ranking, **how)
    return {n: {"metrics": ranking.measure(n, **how), "outcome": rules.NO_PAIRS, "unclear": [], "few": ["agree_boss"]} for n in ranking.weights}


def every_fight(credits, game, points):
    """Every fight seen to its end: what it is, and its `stops.marked`."""
    out = []
    for c in credits:
        for f in stops.fights(c["table"], c["credit"]):
            out.append({**c, "fight": f, "seconds": stops.seconds(c["table"], f, game.fps), "marked": stops.marked(c["table"], f, game.fps, points)})
    return out


def earned(table, credit, fight, clocks, game):
    """{version: what it pays from the boss's entrance to the end of the fight, undiscounted}."""
    count = versions.counts(table, credit, clocks, game.fps)
    part = slice(fight.begin - credit.first, fight.end - credit.first)
    return {n: float(sum(v[part].sum() for v in candidates.terms(w, count).values())) for n, w in versions.weights().items()}


def stretch(fights, game):
    """{version: {"value": the share of pairs of a win and a lost fight, made longer to each of
    `STRETCHES` in each way of `SCORING`, in which the win earns more, or None without a pair; "n"; "by": the
    share per length and way; "least": the smallest lead of a win}}."""
    won = [earned(f["table"], f["credit"], f["fight"], f["clock"], game) for f in fights if f["fight"].won]
    lost = {}
    ways = [(s, how) for how in SCORING for s in STRETCHES]
    for s, how in ways:
        lost[s, how] = []
        for f in fights:
            if not f["fight"].won:
                t, c, longer = stops.stretched(f["table"], f["credit"], f["fight"], s, game.fps, game.frameskip, SCORING[how])
                lost[s, how].append(earned(t, c, longer, steps.clock(t), game))
    out = {}
    for name in versions.weights():
        w = np.array([x[name] for x in won])
        lead = {s: w[:, None] - np.array([x[name] for x in lost[s]])[None] for s in ways} if won and lost[ways[0]] else {}
        out[name] = {
            "value": float(np.mean([(d > 1e-9).mean() for d in lead.values()])) if lead else None, "n": sum(d.size for d in lead.values()),
            "by": {"%g %s" % s: float((d > 1e-9).mean()) for s, d in lead.items()}, "least": float(min(d.min() for d in lead.values())) if lead else None,
        }
    return out


def shares(ranking):
    """{group of agent games: {version: {term: its share of the reward's total size}}}."""
    out = {}
    for group in ["all agent games", *dict.fromkeys(ranking.group[ranking.kind == "agent"].tolist())]:
        mine = [c for c, k, g in zip(ranking.counts, ranking.kind, ranking.group) if k == "agent" and group in ("all agent games", g)]
        out[group] = {"games": len(mine)}
        for name, w in ranking.weights.items():
            parts = [candidates.terms(w, c) for c in mine]
            total = sum(candidates.size(p) for p in parts)
            out[group][name] = {t.split(":")[-1]: float(sum(np.abs(p[t]).sum() for p in parts) / total) if total else 0.0 for t in w}
    return out


def scoring(credits, game):
    """{(group of games, whether at the first boss): {"steps", "scored" (steps on which the score rises), "paid" (those
    that `reward.Scored` pays), "points": {size of a rise: how often}}}."""
    out = {}
    for c in credits:
        count = versions.counts(c["table"], c["credit"], c["clock"], game.fps)
        there = np.zeros(len(count["step"]), dtype=bool)
        for f in stops.fights(c["table"], c["credit"]):
            if f.stage == FIRST_STAGE:
                there[f.begin - c["credit"].first : f.end - c["credit"].first] = True
        rise = np.diff(c["table"]["score"][c["credit"].first : c["credit"].last + 1])
        for boss, mine in ((True, there), (False, ~there)):
            d = out.setdefault((c["kind"], boss), {"steps": 0, "scored": 0, "paid": 0, "points": {}})
            d["steps"] += int(mine.sum())
            d["scored"] += int((rise[mine] > 0).sum())
            d["paid"] += int(count[versions.SCORED][mine].sum())
            for p in rise[mine][rise[mine] > 0].tolist():
                d["points"][int(p)] = d["points"].get(int(p), 0) + 1
    return out


def everything(run, *, points=stops.KILL_POINTS):
    """All of stage A's analysis. ``points``: the kill's."""
    game = run.game
    ranking = Ranking(run.ranked, game)
    rank = judged(ranking)
    found = []
    for c in run.credits:
        *_, mine = stops.pay(c["table"], c["credit"], c["clock"], versions.make("hold", game.fps), game.fps)
        found += [{"id": c["id"], "kind": c["kind"], "stop": s} for s in mine]
    long = stops.reward.SHORT_S * game.fps
    fights = every_fight(run.credits, game, points)
    first = [f for f in fights if f["fight"].stage == FIRST_STAGE]
    won, lost = [f for f in first if f["fight"].won], [f for f in first if not f["fight"].won]
    a = {
        "ranking": ranking, "rank": rank, "slow": judged(ranking, gamma=analysis.OTHER_GAMMA), "worst": {n: ranking.worst(n) for n in ranking.weights}, "shares": shares(ranking),
        "scoring": scoring(run.credits, game), "stops": found, "long": long, "fights": fights, "points": points,
        "stretch": stretch(first, game), "stretch_all": stretch(fights, game),
        "made": [s for s in found if s["stop"].held >= long and not s["stop"].boss and s["stop"].after],
        "elsewhere": [s for s in found if s["stop"].rest > 0 and s["stop"].how != stops.reward.CLEARED],
        "wins": len(won), "wins_marked": sum(f["marked"] for f in won), "losses": len(lost), "losses_marked": sum(f["marked"] for f in lost),
    }
    a["outcome"], a["why"] = rule.stage_a(
        rank=rank[versions.CANDIDATE]["outcome"], known_bad={n: rank[n]["outcome"] for n in candidates.KNOWN_BAD}, stretched=a["stretch"][versions.CANDIDATE]["value"], plain_stretched=a["stretch"][versions.PLAIN]["value"],
        made_stops=len(a["made"]), rest_elsewhere=len(a["elsewhere"]), wins=a["wins"], wins_marked=a["wins_marked"], losses=a["losses"], losses_marked=a["losses_marked"],
    )
    return a

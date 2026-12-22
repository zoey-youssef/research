"""What an evaluation game shows of the first boss (plan.md, "Does it kill or only wait?"), from the scorer's table
of it. For the results only: the policy sees frames."""

from __future__ import annotations

import numpy as np

from hold import reward, stops, versions
from scoring import candidates, steps

from . import settings

KILLED, LEFT, LOST, NO_BOSS = "killed", "left", "lost", "no boss"
PARTS = (6000, 1000)
"""The known points of the boss's parts; its last form's kill pays `stops.KILL_POINTS`."""


def first_fight(table, credit):
    """The fight at the first boss, or None. A late start can begin inside it."""
    stage = int(table["stage"][credit.first])
    if table["boss"][credit.first] and stage == 0:
        later = np.flatnonzero(table["stage"][credit.first : credit.last + 1] > 0)
        end = credit.first + int(later[0]) if len(later) else credit.last
        return stops.Fight(0, credit.first, end, bool(len(later)), int(table["lives"][credit.first]))
    return next((f for f in stops.fights(table, credit) if f.stage == 0), None)


def of_game(table, game, *, ended=True, weight=None):
    """One game's numbers. ``ended``: it ended at game over or a stage clear, not at the frame cap.

    - ``how``: the first boss was killed, it left, the game was lost to it, or it never came.
    - ``boss_points``; ``parts``: the steps there that gained at least a part's points, by the largest it could be.
    - ``presses``: how often the shot was pressed there, a step without it before; ``shot_steps``: steps it was held.
    - ``rests``: every payment of `hold`'s rest: [stage, whether a boss was up, what ended the stop, frames]; ``limit``: whether a stop
      reached the limit of paid scoring steps; ``lost_at_boss``, ``ships_left``, ``bombs_left``: at the first boss, the last two at a clear.
    - ``return``: the training reward ``weight`` summed over the game, as `versions.counts` counts it."""
    credit = steps.Credit(0, len(table) - 1, ended, True)
    clock = steps.clock(table)
    out = {**steps.progress(table, credit, clock), "stage": int(table["stage"].max()), "score": int(table["score"][credit.last]), "cleared": bool(table["stage"].max() > table["stage"][0]), "how": NO_BOSS}
    *_, scored, found = stops.pay(table, credit, clock, versions.make("hold", game.fps), game.fps)
    out["rests"] = [[s.stage, s.boss, s.how, s.rest] for s in found if s.rest > 0]
    out["limit"] = any(scored[max(0, s.begin - credit.first - 1) : s.end - credit.first].sum() >= reward.SCORED_MOST for s in found)
    if weight is not None:
        out["return"] = float(sum(candidates.terms(weight, versions.counts(table, credit, clock, game.fps)).values()).sum())
    f = first_fight(table, credit)
    if f is None:
        return {**out, "how": LEFT if out["cleared"] else NO_BOSS}
    points = candidates.counts(table, steps.Credit(f.begin, f.end, True, False), clock)["points"] if f.end > f.begin else np.zeros(0)
    shot = table.buttons[f.begin : f.end + 1] > 0
    biggest = lambda p: next((k for k in (stops.KILL_POINTS, *PARTS) if p >= k), None)  # noqa: E731
    steps_of = [biggest(p) for p in points]
    return {
        **out, "how": (KILLED if stops.marked(table, f, game.fps) else LEFT) if f.won else LOST, "boss_seconds": stops.seconds(table, f, game.fps), "boss_points": int(points.sum()),
        "parts": {str(p): steps_of.count(p) for p in (*PARTS, stops.KILL_POINTS)}, "ships_at_boss": f.ships, "presses": int((shot[1:] & ~shot[:-1]).sum()), "shot_steps": int(shot[1:].sum()), "boss_steps": f.end - f.begin,
        "lost_at_boss": int(np.maximum(0, -np.diff(table["lives"][f.begin : f.end + 1])).sum()), "ships_left": int(table["lives"][f.end]) if f.won else None, "bombs_left": int(table["bombs"][f.end - 1]) if f.won else None,
    }


def mean(xs):
    xs = [x for x in xs if x is not None]
    return float(sum(xs)) / len(xs) if xs else None


def of_run(games):
    """A run's numbers over its games at one snapshot. A mean or share of nothing is None."""
    games = list(games)
    there = [g for g in games if "boss_seconds" in g and g["boss_seconds"] > 0]
    clears = [g for g in games if g["cleared"]]
    seconds = sum(g["boss_seconds"] for g in there)
    return {
        "games": len(games), "clears": len(clears), "clear_rate": mean([float(g["cleared"]) for g in games]), "kills": sum(g["how"] == KILLED for g in clears),
        "distance": mean([g["distance"] for g in games]), "reach": mean([g["reach"] for g in games]), "stage": mean([g["stage"] for g in games]), "score": mean([g["score"] for g in games]),
        "rests_away": sum(how != reward.CLEARED for g in games for _, _, how, _ in g["rests"]), "limit": mean([float(g["limit"]) for g in games]), "longest": max((g["frames"] for g in games), default=0), "truncated": sum(bool(g["truncated"]) for g in games),
        "lost_at_boss": mean([g["lost_at_boss"] for g in there]), "ships_left": mean([g["ships_left"] for g in there]), "bombs_left": mean([g["bombs_left"] for g in there]),
        **{"ships_left_" + word: mean([g["ships_left"] for g in there if g["how"] == how]) for word, how in (("killed", KILLED), ("waited", LEFT))},
        "at_boss": len(there), "ships_at_boss": mean([g["ships_at_boss"] for g in there]), "boss_seconds": mean([g["boss_seconds"] for g in there]), "boss_points": mean([g["boss_points"] for g in there]),
        "long_fights": mean([float(g["boss_seconds"] > settings.LONG_FIGHT_S) for g in there]), "parts": {k: mean([g["parts"][k] for g in there]) for k in ("6000", "1000", "10000")},
        "presses_per_s": sum(g["presses"] for g in there) / seconds if seconds else None, "shot_share": sum(g["shot_steps"] for g in there) / max(1, sum(g["boss_steps"] for g in there)) if there else None,
    }

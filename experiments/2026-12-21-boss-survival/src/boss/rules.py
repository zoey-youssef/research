"""plan.md, "Stage B: does it teach the boss?": rules 1 and 2, and when to stop after two pairs."""

from __future__ import annotations

import itertools
import statistics

from . import settings

NEITHER, HELPS, HURTS, ENOUGH, UNCLEAR = "neither works", "`hold` helps", "`hold` hurts", "late starts are enough", "unclear"
YES, WAITS, NO = "yes, on Gunbird's evidence", "not yet: it waits", "no"
LOW, LEAD, LEAD_P = 0.05, 0.10, 0.025
WORKS, RUN_WORKS, RUNS_WORK, KILLS = 0.25, 0.10, 4, 0.5
NEXT = {
    NEITHER: "`hold` and late starts are not enough at this budget.", HELPS: "`hold` goes into the reward, subject to rule 2.", HURTS: "Drop `hold`.",
    ENOUGH: "Drop `hold`: the simpler recipe works.", UNCLEAR: "More pairs are a new approval. \"Unclear\" doesn't mean the arms are equal.",
}
_EPS = 1e-9


def lead(control, candidate):
    """The mean difference over the pairs."""
    return sum(b - a for a, b in zip(control, candidate)) / len(control)


def swap_p(control, candidate):
    """One-sided exact p: the share of all ways to swap the arms within pairs whose lead is at least this one."""
    d = [b - a for a, b in zip(control, candidate)]
    seen = sum(d)
    ways = [sum(s * x for s, x in zip(signs, d)) for signs in itertools.product((1, -1), repeat=len(d))]
    return sum(w >= seen - _EPS for w in ways) / len(ways)


def rule_1(control, candidate):
    """The outcome for the runs' clear rates, pair by pair."""
    a, b = (sum(x) / len(x) for x in (control, candidate))
    ahead = lead(control, candidate)
    if a < LOW - _EPS and b < LOW - _EPS:
        return NEITHER
    if ahead >= LEAD - _EPS and swap_p(control, candidate) <= LEAD_P:
        return HELPS
    if ahead <= -LEAD + _EPS and swap_p(candidate, control) <= LEAD_P:
        return HURTS
    return ENOUGH if a >= WORKS - _EPS else UNCLEAR


def rule_2(rates, kill_share):
    """(the answer, the simplest arm that gives it or None). ``rates``: {arm: clear rates}, ``kill_share``: {arm: or None}."""
    works = [arm for arm in settings.ARMS if sum(rates[arm]) / len(rates[arm]) >= WORKS - _EPS and sum(r >= RUN_WORKS - _EPS for r in rates[arm]) >= RUNS_WORK]
    kills = [arm for arm in works if (kill_share[arm] or 0.0) >= KILLS - _EPS]
    if kills:
        return YES, kills[0]
    return (WAITS, works[0]) if works else (NO, None)


def median(xs):
    return statistics.median(xs)


def stop_after_two(reach_s, distances):
    """Why the first runs end stage B, or None. ``reach_s``: how long before the clear each window of each one begins;
    ``distances``: the mean of each one's games at the middle."""
    if all(median(s) <= settings.NEAR_CLEAR_S + _EPS for s in reach_s):
        return "in all %d runs at least half of the windows still begin within %g s of the clear" % (len(reach_s), settings.NEAR_CLEAR_S)
    if all(d < settings.LEAST_DISTANCE for d in distances):
        return "in all %d runs the mean distance at the middle is under %g: the way to the boss was forgotten" % (len(distances), settings.LEAST_DISTANCE)
    return None

"""plan.md's marks: ships a minute, differences by start with their ranges, the parking rule, both readings, what each outcome changes, and the note on copies trained alike."""

from __future__ import annotations

import numpy as np

from . import plan

PARTS = ("before", "at", "after")
NO_READING, PARKS, WORSE, BETTER, ALIKE, UNCLEAR, SHOWS, NOT_IN_SHIPS = "no reading", "parks", "worse", "better", "alike", "unclear", "shows", "doesn't show in ships"
WORDS1 = {
    NO_READING: "No reading: a copy of the two failed its load check, or didn't play", PARKS: "Parks", WORSE: "The transformer plays worse than its number says", BETTER: "The transformer plays better than its number says",
    ALIKE: "They play alike", UNCLEAR: "Unclear",
}
WORDS2 = {NO_READING: WORDS1[NO_READING], PARKS: "Parks", SHOWS: "The number shows in play", NOT_IN_SHIPS: "The number doesn't show in ships", UNCLEAR: "Unclear"}
REOPENS, FIRMER, FOLLOWS, NO_YARDSTICK, NO_CHANGE = "reopens", "firmer", "follows", "no yardstick", "no change"
THEN = {
    REOPENS: "The one case that reopens the stop: the transformer is tried again, judged by play and not by the number.",
    FIRMER: "The stop stands, more firmly. Nothing changes.",
    FOLLOWS: "The number follows play; the stop stands. Nothing changes. The rest of the ladder isn't needed.",
    NO_YARDSTICK: "A gap of 0.2 in the number doesn't show in ships. Judging networks by copying loses its yardstick: the parked copy test of attention stays parked for that reason, and a network is judged by play or by transfer.",
    NO_CHANGE: "No change. The rest of the ladder is Zoey's decision.",
}


def counts(game):
    """(ships lost, frames in play) of a game's totals."""
    return sum(game["terms"]["ships_" + p] for p in PARTS), sum(game["terms"]["frames_" + p] for p in PARTS)


def rate(ships, frames, fps):
    """Ships lost a minute of play."""
    return ships / (frames / fps / 60)


def of_set(games, fps, starts=None):
    """Ships a minute over the games of ``starts`` (all of them by default) together. ``games``: {start: totals}."""
    both = [counts(games[s]) for s in (sorted(games) if starts is None else starts)]
    return rate(sum(a for a, _ in both), sum(b for _, b in both), fps)


def common(*sets):
    """The starts that every set has finished."""
    return sorted(set.intersection(*(set(s) for s in sets)))


def difference(a, b, fps, *, draws, seed, starts=None):
    """{"value": a's ships a minute less b's, on the starts both finished, "low", "high": the middle 95% over ``draws`` drawings of those starts, the same starts for both, "starts": how many}; None without a common
    start. ``starts``: only these of them."""
    both = [s for s in common(a, b) if starts is None or s in starts]
    if not both:
        return None
    ca, cb = (np.array([counts(x[s]) for s in both], dtype=np.float64) for x in (a, b))
    pick = np.random.default_rng(seed).integers(len(both), size=(draws, len(both)))
    per = lambda c: c[pick, 0].sum(1) / (c[pick, 1].sum(1) / fps / 60)  # noqa: E731
    drawn = per(ca) - per(cb)
    low, high = np.quantile(drawn, [0.025, 0.975])
    return {"value": float(of_set(a, fps, both) - of_set(b, fps, both)), "low": float(low), "high": float(high), "starts": len(both)}


def parks(move):
    """plan.md's rule. ``move``: `boss.parking.summary`'s."""
    return move["still"] >= plan.STILL or move["most_used"] >= plan.SQUARE


def reading1(diff, parked, loaded=True):
    """The first row that fits. ``diff``: `difference` of the transformer less today's, or None; ``parked``: whether either copy parks."""
    if not loaded or diff is None:
        return NO_READING
    if parked:
        return PARKS
    if diff["value"] >= plan.MARK and diff["low"] > 0:
        return WORSE
    if diff["value"] <= -plan.MARK and diff["high"] < 0:
        return BETTER
    if -plan.MARK <= diff["low"] and diff["high"] <= plan.MARK:
        return ALIKE
    return UNCLEAR


def reading2(diff, parked, loaded=True):
    """The first row that fits. ``diff``: today's at 0.69 less today's at 0.86."""
    if not loaded or diff is None:
        return NO_READING
    if parked:
        return PARKS
    if diff["value"] >= plan.MARK and diff["low"] > 0:
        return SHOWS
    if -plan.MARK <= diff["low"] and diff["high"] <= plan.MARK:
        return NOT_IN_SHIPS
    return UNCLEAR


def outcome(one, two):
    """What the two readings change, the first row of plan.md's table that fits."""
    if one == BETTER:
        return REOPENS
    if one == WORSE:
        return FIRMER
    if one == ALIKE and two == SHOWS:
        return FOLLOWS
    if one == ALIKE and two == NOT_IN_SHIPS:
        return NO_YARDSTICK
    return NO_CHANGE


def alike_note(diff):
    """What stands beside both readings about copies trained alike. ``diff``: `difference` of the two, or None when the time didn't reach both."""
    if diff is None:
        return "How much two copies trained alike differ in play is unmeasured: the time didn't reach both of them. Every reading is about this copy, not about its kind of network."
    if abs(diff["value"]) >= plan.NOTE:
        return "Two copies trained alike differ by %.2f ships a minute (range %+.2f to %+.2f): as much as half the mark. The readings hold for these copies only." % (abs(diff["value"]), diff["low"], diff["high"])
    return "Two copies trained alike differ by %.2f ships a minute (range %+.2f to %+.2f), under half the mark. That is today's network at 0.93; for the transformer, and at 0.66, nothing says it." % (abs(diff["value"]), diff["low"], diff["high"])

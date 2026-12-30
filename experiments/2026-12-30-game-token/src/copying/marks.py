"""plan.md's marks: the trial's rules, the early stop, the readings and what they lead to. Distances closed go in, {start: {game: closed}} for a network. Standard library only."""

from __future__ import annotations

import math

from . import plan

T, C, B, T1 = plan.T, plan.C, plan.B, plan.T1
SLACK = 1e-9
"""A number that is a limit but for rounding is at the limit."""

KEEP_BY, TIE, TOO_FAR = 0.05, 0.01, 0.15
"""The trial: another rate must be so much better to replace today's; a transformer's best rate must be more than so much better than 0.0003; it stops when the transformer is so far behind."""
STOP_AT = {1: 0.0, 2: 0.01, 3: 0.015}
"""{starts done: the mean lead in Gunhed that is too little to go on}."""
BY, OTHERS, HELPS_BY, SMALL = 0.03, 0.02, 0.02, 0.045
"""Better: at least `BY` in Gunhed and at most `OTHERS` worse in each other game. The token helps: at least `HELPS_BY`. No useful gain: the range ends below `SMALL`."""
BACK, GONE = 0.07, 0.05
USED = 0.05
"""A wrong token is felt when a game gets at least this much worse."""

BETTER, NONE, UNCLEAR = "better", "no useful gain", "unclear"
HELPS, NOT_SHOWN = "helps", "not shown to help"
IS_BACK, IS_GONE, OPEN = "back", "gone", "open"

T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042)
"""Student's t at 97.5%, for 1 to 30 degrees of freedom."""


def finite(*values):
    if not all(math.isfinite(x) for x in values):
        raise ValueError("a number that isn't finite: %s" % (values,))


# The trial. ``found``: {learning rate: distance closed in Gunhed}, None for one whose numbers stopped being finite.


def best(found):
    alive = {r: x for r, x in found.items() if x is not None}
    if not alive:
        raise ValueError("no learning rate gave finite numbers: %s" % found)
    finite(*alive.values())
    return max(alive, key=lambda r: (alive[r], -abs(math.log(r / plan.RATE))))


def today_rate(found):
    """0.0003, unless another is at least `KEEP_BY` better."""
    top, now = best(found), found[plan.RATE]
    return top if now is None or found[top] - now >= KEEP_BY - SLACK else plan.RATE


def squares_rate(found):
    """The best, or 0.0003 if that is within `TIE` of it."""
    top, usual = best(found), found[plan.RATE]
    return plan.RATE if usual is not None and found[top] - usual <= TIE + SLACK else top


def beyond(found):
    """The one more rate that the transformer tries, or None: only when its best is at the trial's edge, also when 0.0003 is close behind it."""
    more = plan.BEYOND.get(best(found))
    return None if more in found else more


def trial(today, squares):
    """What the trial decides: {"rates": {kind: rate}, "today", "squares": the distance closed at them, "behind", "stop"}."""
    rates = {"today": today_rate(today), "squares": squares_rate(squares)}
    a, b = today[rates["today"]], squares[rates["squares"]]
    return {"rates": rates, "today": a, "squares": b, "behind": a - b, "stop": a - b >= TOO_FAR - SLACK}


# The starts.


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def of(found, game):
    return [found[k][game] for k in sorted(found)]


def half(new, old, groups):
    """Half the 95% range of the difference of two means, from the spread of all ``groups`` together; None when there is only one start of each."""
    df = sum(len(g) - 1 for g in groups)
    if df == 0:
        return None
    var = sum(sum((x - mean(g)) ** 2 for x in g) for g in groups) / df
    return T975[df - 1] * math.sqrt(var * (1 / len(new) + 1 / len(old)))


def against(new, old, starts, game=plan.JUDGE):
    """{"lead", "low", "high"} of the network ``new`` over ``old`` in ``game``. ``starts``: {network: {start: {game: closed}}}. The spread is that of all
    the networks there are that copy three games, together: starts of B that come later change the main reading's range too, never its lead."""
    a, b = of(starts[new], game), of(starts[old], game)
    groups = [of(starts[n], game) for n in plan.SHARED if n in starts]
    finite(*(x for g in groups for x in g))
    lead, h = mean(a) - mean(b), half(a, b, groups)
    return {"lead": lead, "low": None if h is None else lead - h, "high": None if h is None else lead + h}


def better(new, old, starts):
    """The main mark: `BETTER`, `NONE` or `UNCLEAR`, with its numbers. Without a range, after one start, it is unclear."""
    x = against(new, old, starts)
    worse = {g: -against(new, old, starts, g)["lead"] for g in plan.GAMES if g != plan.JUDGE}
    if x["low"] is None:
        word = UNCLEAR
    elif x["lead"] >= BY - SLACK and x["low"] > 0 and all(w <= OTHERS + SLACK for w in worse.values()):
        word = BETTER
    else:
        word = NONE if x["high"] < SMALL else UNCLEAR
    return {**x, "worse": worse, "word": word}


def helps(starts):
    """Whether the game's own vector does more than one shared by all games."""
    x = against(C, B, starts)
    return {**x, "word": HELPS if x["low"] is not None and x["lead"] >= HELPS_BY - SLACK and x["low"] > 0 else NOT_SHOWN}


def gap(starts):
    """How far today's network of three games is behind the one of Gunhed alone."""
    behind = mean(of(starts[T1], plan.JUDGE)) - mean(of(starts[T], plan.JUDGE))
    finite(behind)
    return {"behind": behind, "alone": len(starts[T1]), "word": IS_BACK if behind >= BACK - SLACK else IS_GONE if behind <= GONE + SLACK else OPEN}


def stops(starts):
    """Whether it ends now, after the starts there are: the lead so far is no more than the plan asks for."""
    k = len(starts[C])
    if sorted(starts[C]) != sorted(starts[T]):
        raise ValueError("starts %s of one network and %s of the other" % (sorted(starts[C]), sorted(starts[T])))
    return k in STOP_AT and against(C, T, starts)["lead"] <= STOP_AT[k] + SLACK


def used(right, wrong):
    """What a wrong token does. ``right``: {game: closed} with its own; ``wrong``: {way: {game: {the token's game: closed}}}. Returns {way: {"worst", "used"}}."""
    out = {}
    for way, games in wrong.items():
        loss = max(right[g] - x for g, others in games.items() for x in others.values())
        finite(loss)
        out[way] = {"worst": loss, "used": loss >= USED - SLACK}
    return out


STOP_TRIAL, STOP_EARLY, GAIN, TOKEN, ALONE, CAUSE_OPEN, NO_GAP, NO_GAIN, OPEN_END = "trial's stop", "early stop", "better", "better, the token helps", "better, so is B", "better, B isn't", "the gap is gone", "no useful gain", "unclear"
LEADS_TO = {
    STOP_TRIAL: "no sign of a useful gain from this transformer with this training. Back to the talk: a small own part for each game, or attention after the convolutions",
    STOP_EARLY: "no sign of a useful gain from this transformer with this training. Back to the talk: a small own part for each game, or attention after the convolutions",
    GAIN: "a gain, cause open. Then B, three starts on the same pictures, if Zoey wants the cause; the speed and memory test on the PC needn't wait for it",
    TOKEN: "C is the candidate: the PC test, then a three-game run. Before that, today's network with the same game vector, three starts",
    ALONE: "the transformer is a gain by itself. On with C and its token, which is nearly free",
    CAUSE_OPEN: "a gain, cause open. On with C and its token, which is nearly free",
    NO_GAP: "today's network may do, and Gunhed's gap was largely luck. It rests on one start of T1: two more first",
    NO_GAIN: "no sign of a useful gain. To learn why: the transformer on Gunhed alone, three starts, and two more of T1",
    OPEN_END: "Zoey's decision. The plan would stop here",
}


def read(starts, *, trial_stop=False, early=False):
    """Every reading there can be, and the first row of plan.md's outcomes that fits: {"outcome", "leads_to", and "main", "gap", "helps", "B" as far as their networks are there}."""
    out = {}
    if starts:
        out["main"] = better(C, T, starts)
        if T1 in starts:
            out["gap"] = gap(starts)
        if B in starts:
            out["helps"], out["B"] = helps(starts), better(B, T, starts)
    if trial_stop:
        key = STOP_TRIAL
    elif early:
        key = STOP_EARLY
    elif out["main"]["word"] == BETTER:
        key = GAIN if B not in starts else TOKEN if out["helps"]["word"] == HELPS else ALONE if out["B"]["word"] == BETTER else CAUSE_OPEN
    elif out.get("gap", {}).get("word") == IS_GONE:
        key = NO_GAP
    else:
        key = NO_GAIN if out["main"]["word"] == NONE else OPEN_END
    return {**out, "outcome": key, "leads_to": LEADS_TO[key]}

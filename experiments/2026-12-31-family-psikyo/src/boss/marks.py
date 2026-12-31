"""The readings (plan.md, "Success criteria"): each agent's number out of its training log, the gain of the eight source agents over the eight agents from nothing with its range, and the marks; the look
after the first pass, the game check, the parking rule, the second range over the four kinds of source, and the frames saved. One source run gives one number and is the unit. Every mean of ships is of
logarithms. Standard library only."""

from __future__ import annotations

import math

from . import progress, settings

M = settings.M
ROW = settings.FULL.feed_every * settings.PER
"""Frames between two rows of a run's feed.jsonl: 409,600. A stretch is read on the rows that end in it, so it covers the frames from one row before its first to its last (`covers`)."""
FIRST, LOOK, FASTER, LASTS = (0, ROW), (3 * M, 5 * M), (8 * M, 10 * M), (18 * M, 20 * M)
"""The stretches, by the rows that end after the first frame count and at or before the second: an agent's own beginning (the game check's yardstick, and the entropy mark's), the look after the first pass, and the
two questions, "faster at first" and "does it last". In frames they are 0 to 0.41M, 2.87M to 4.92M, 7.78M to 9.83M and 17.61M to 19.66M: rows come every 409,600 frames, and it is so for every agent."""
QUESTIONS = {"faster": FASTER, "lasts": LASTS}
STAGE = 1
"""The number is of stage 1 alone: its way and its boss (`boss.meters`' "ships_stage1" and "frames_stage1")."""
FPS = 59.29
"""Pictures a second of Strikers 1945 (`gthrl.strikers.FPS`; a check compares)."""
GAIN, WITHIN, AHEAD, LEVEL = 0.05, 0.10, 6, 0.95
"""A "yes" needs so large a gain, a range that excludes 0 and so many of the eight sources ahead; a "no" needs the whole range so close to none; the range's level."""
EARLY_GAIN, EARLY_AHEAD, EARLY_LEVEL = 0.10, 7, 0.99
"""The look's stricter marks."""
SOURCES = 8
YES, HARM, NO, UNCLEAR = "yes", "harm", "no", "unclear"
SHORT = {YES: "ahead", HARM: "behind", NO: "level", UNCLEAR: "unclear"}
"""The plan's short names of the readings."""
STILL, MOVING = 0.24, 6
"""The parking rule: a "yes" stands only if so many of the eight source agents chose no direction in under `STILL` of their decisions over the stretch that is read."""
SURE = 2.0
"""A source agent whose entropy of choices over `FIRST` is under this "began sure of itself". It stops nothing."""
GO_ON = "go on"
ADVICE = {YES: GO_ON, HARM: GO_ON, UNCLEAR: GO_ON, NO: GO_ON}
"""What each reading at 8M to 10M advises for the run to 20M (plan.md, "The decision after 10M"): fixed before any number, and the same for all. Zoey decides."""


def covers(span):
    """(the first frame, the last frame) that the rows of ``span`` hold."""
    return (span[0] // ROW * ROW, span[1] // ROW * ROW)


def rows(feed, span, game=settings.GAME):
    """The rows of a run's feed.jsonl, of ``game``, that end in ``span``. Raises unless every one of them is there, once."""
    got = [r for r in progress.of_game(feed, game) if span[0] < r["frames"] <= span[1]]
    want = list(range((span[0] // ROW + 1) * ROW, span[1] + 1, ROW))
    if [r["frames"] for r in got] != want:
        raise ValueError("the log has the rows %s that end after %d and by %d frames: %s are needed" % ([r["frames"] for r in got], *span, want))
    return got


def number(feed, span, game=settings.GAME):
    """Ships lost a minute in stage 1 of training's own games over ``span``: the ships lost there over the minutes played there, summed over the rows. Raises when the log doesn't hold the stretch, or no
    ship was lost in it."""
    got = rows(feed, span, game)
    ships, frames = (sum(r["counted"].get("%s_stage%d" % (what, STAGE), 0) for r in got) for what in ("ships", "frames"))
    if ships <= 0 or frames <= 0:
        raise ValueError("no ship was lost in stage %d from %d to %d frames (%d frames played there): no number" % (STAGE, *span, frames))
    return ships / (frames / FPS / 60)


def share(feed, span, key="no_direction_share", game=settings.GAME):
    """The mean of a row's ``key`` over the rows of ``span``: every row is of as many decisions."""
    got = rows(feed, span, game)
    return sum(r[key] for r in got) / len(got)


def _beta(a, b, x):
    """The regularised incomplete beta function, by its continued fraction."""
    if x <= 0 or x >= 1:
        return float(x >= 1)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x > (a + 1) / (a + b + 2):
        return 1 - _beta(b, a, 1 - x)
    tiny, c, d = 1e-300, 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 500):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return front * h / a


def t_quantile(df, level=LEVEL):
    """The two-sided ``level`` point of Student's t with ``df`` degrees of freedom, which needn't be whole."""
    lo, hi = 0.0, 1e6
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _beta(df / 2, 0.5, df / (df + mid * mid)) > 1 - level else (lo, mid)
    return (lo + hi) / 2


def mean(xs):
    return sum(xs) / len(xs)


def welch(src, new, level):
    """(the gain: 1 minus the ratio of the two sides' means, the low and the high end of Welch's range at ``level``, the degrees of freedom) of two lists of logarithms."""
    a, b = mean(src), mean(new)
    va, vb = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs) for xs, m in ((src, a), (new, b)))
    if va + vb == 0:
        raise ValueError("the numbers don't differ at all: no range")
    df = (va + vb) ** 2 / ((va**2 / (len(src) - 1) if va else 0.0) + (vb**2 / (len(new) - 1) if vb else 0.0))
    half = t_quantile(df, level) * math.sqrt(va + vb)
    return 1 - math.exp(a - b), 1 - math.exp(a - b + half), 1 - math.exp(a - b - half), df


def _sides(sources, fresh):
    if sorted(sources) != sorted(settings.SOURCES) or len(fresh) != SOURCES:
        raise ValueError("a reading is of the eight sources %s, one number each, and eight agents from nothing: got %s and %d" % (", ".join(settings.SOURCES), sorted(sources), len(fresh)))
    return [math.log(sources[k]) for k in settings.SOURCES], [math.log(x) for x in fresh]


def said(gain, low, high, ahead, behind, least=GAIN, need=AHEAD, within=WITHIN):
    """The mark, its rows read in the plan's order: a result that meets "yes" and "no" at once reads "yes"."""
    if gain >= least and low > 0 and ahead >= need:
        return YES
    if -gain >= least and high < 0 and behind >= need:
        return HARM
    if within is not None and low >= -within and high <= within:
        return NO
    return UNCLEAR


def read(sources, fresh, still=None):
    """A question's reading. ``sources``: {a source's name: its agent's number}, all eight of `settings.SOURCES`; ``fresh``: [the eight agents' from nothing]; ``still``: None, or {a source's name: its agent's
    share of decisions without a direction over the same stretch}. Returns {"reading", "short", "gain": 1 minus the sources' mean over the fresh agents', "range": Welch's 95% range of it, "ahead", "behind": how
    many sources are under and over the fresh mean, "of": {source: its own gain}, "df", "kinds": {kind: its two sources' gain}, "kinds_range": the range with the four kinds' means as four numbers against the
    eight fresh agents, "general": whether that range excludes 0, "moving": how many source agents are under `STILL`, or None, "parks": whether a "yes" is perhaps only parking, "headline"}. A source exactly at
    the fresh mean counts as neither ahead nor behind."""
    src, new = _sides(sources, fresh)
    b = mean(new)
    gain, low, high, df = welch(src, new, LEVEL)
    ahead, behind = sum(x < b for x in src), sum(x > b for x in src)
    reading = said(gain, low, high, ahead, behind)
    by = {k: [math.log(sources[n]) for n in settings.SOURCES if n[0] == k] for k in sorted({n[0] for n in settings.SOURCES})}
    _, klow, khigh, _ = welch([mean(v) for v in by.values()], new, LEVEL)
    general = klow > 0 or khigh < 0
    moving = None if still is None else sum(still[k] < STILL for k in settings.SOURCES)
    parks = reading == YES and moving is not None and moving < MOVING
    return {
        "reading": reading, "short": SHORT[reading], "gain": gain, "range": [low, high], "ahead": ahead, "behind": behind, "of": {k: 1 - math.exp(x - b) for k, x in zip(settings.SOURCES, src)}, "df": df,
        "kinds": {k: 1 - math.exp(mean(v) - b) for k, v in by.items()}, "kinds_range": [klow, khigh], "general": general, "moving": moving, "parks": parks, "headline": headline(reading, general, parks),
    }


def headline(reading, general, parks):
    """The words that go before a reading (plan.md, "Two words that go before a yes")."""
    if parks:
        return "helps, perhaps only by parking"
    if reading in (YES, HARM) and not general:
        return "%s for these eight networks; not shown for Gunbird training in general" % reading
    return reading


def early(sources, fresh):
    """The look after the first pass, on the numbers of `LOOK`: {"early": "yes", "harm" or None, "gain", "range": at 99%, "ahead", "behind"}. An early yes is noted and stops nothing; an early harm stops the chain."""
    src, new = _sides(sources, fresh)
    b = mean(new)
    gain, low, high, _ = welch(src, new, EARLY_LEVEL)
    ahead, behind = sum(x < b for x in src), sum(x > b for x in src)
    got = said(gain, low, high, ahead, behind, EARLY_GAIN, EARLY_AHEAD, None)
    return {"early": got if got in (YES, HARM) else None, "gain": gain, "range": [low, high], "ahead": ahead, "behind": behind}


def learning(first, later):
    """The game check: {"learning": whether the eight agents from nothing, on average, lose fewer ships a minute at `LOOK` than in their own `FIRST`, "first", "later": the two means}. Not learning stops the chain."""
    if len(first) != SOURCES or len(later) != SOURCES:
        raise ValueError("the game check is of the eight agents from nothing")
    a, b = (math.exp(mean([math.log(x) for x in xs])) for xs in (first, later))
    return {"learning": b < a, "first": a, "later": b}


def sure(entropy):
    """Whether an agent "began sure of itself": ``entropy`` is its mean entropy of choices over `FIRST`."""
    return entropy < SURE


def curve(feed, end, game=settings.GAME, step=M, width=2 * M):
    """[(the frames at its end, ships lost a minute in stage 1)] of a log's stretches of ``width`` frames, moved by ``step``, up to ``end``; a stretch without a lost ship is left out."""
    out = []
    for to in range(width, end + 1, step):
        try:
            out.append((to, number(feed, (to - width, to), game)))
        except ValueError:
            continue
    return out


def frames_saved(ahead, level, at, width=2 * M):
    """How many frames before ``at``, the middle of a question's stretch, the mean curve ``ahead``, [(the frames at a stretch's end, the mean of logarithms of ships a minute)], first is at or under ``level``,
    a logarithm: counted from middle to middle, over the stretches up to the question's own. ("over", the most that can be said) when it is there from its first stretch (plan.md: "Over 8M" at 10M),
    ("none", 0) when it never is, else ("frames", so many): 0 when it is there only in the question's own stretch."""
    for k, (to, x) in enumerate(pt for pt in ahead if pt[0] - width // 2 <= at):
        if x <= level:
            return ("over" if k == 0 else "frames", at - (to - width // 2))
    return ("none", 0)


def in_frames(gain, curve, at, back=4 * M, width=2 * M):
    """A gain as frames, by the slope of the mean curve ``curve`` ([(a stretch's end, the mean of logarithms)], the agents' from nothing) over the stretches whose middles lie in the ``back`` frames up to
    ``at``: how many frames that curve takes there to fall by the gain. None when it doesn't fall there. For the ends of a range, where no curve can be read off."""
    pts = [(to - width // 2, x) for to, x in curve if at - back <= to - width // 2 <= at]
    if len(pts) < 2 or 1 - gain <= 0:
        return None
    mx, my = mean([p[0] for p in pts]), mean([p[1] for p in pts])
    slope = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    return math.log(1 - gain) / slope if slope < 0 else None


def mean_curve(curves):
    """The mean of logarithms of several agents' `curve`s, at the frames that all of them have."""
    shared = sorted(set.intersection(*(set(to for to, _ in c) for c in curves)))
    return [(to, mean([math.log(dict(c)[to]) for c in curves])) for to in shared]

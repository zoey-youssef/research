"""The reading (plan.md, "Success criteria"): each agent's number out of its training log, the gain of the sources over the fresh agents with its range, and the mark. Written once for one and for two seeds
a source: a source's number is the mean over its seeds, and the source network is the unit. Every mean is of logarithms. Standard library only."""

from __future__ import annotations

import math

from . import progress, settings, shared

M = settings.M
SPAN = (8 * M, 10 * M)
"""The number is read on the log's stretches that end after the first and at or before the second."""
EARLY = (4 * M, 6 * M)
"""Shown beside it, without a reading."""
GAIN, WITHIN, AHEAD, LEVEL = 0.10, 0.15, 3, 0.95
"""A "yes" needs so large a gain and so many sources ahead; a "no" needs the whole range so close to none; the range's level."""
YES, HARM, NO, UNCLEAR = "yes", "harm", "no", "unclear"


def number(feed, span=SPAN, game=settings.GAME):
    """Ships lost a minute in training's own games over ``span``, of the rows of a run's feed.jsonl: the mean of the stretches that end in it. Raises when the log doesn't reach the span's end."""
    got = [s["ships"] for s in shared.stretches(progress.of_game(feed, game), shared.FPS[game]) if span[0] < s["to"] <= span[1]]
    if len(got) != (span[1] - span[0]) // shared.STEP or not all(x > 0 for x in got):
        raise ValueError("the log has %d stretches that end after %d and by %d frames, with ships lost in each: %d are needed" % (len(got), *span, (span[1] - span[0]) // shared.STEP))
    return sum(got) / len(got)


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


def read(sources, fresh):
    """The reading. ``sources``: [[the number of each seed of a source]], one list a source, in the order taught, taught, untaught, untaught; ``fresh``: [the fresh agents' numbers]. Returns {"reading", "gain":
    1 minus the sources' mean over the fresh agents', "range": Welch's 95% range of the gain, "ahead", "behind": how many sources are under and over the fresh mean, "of": [each source's own gain], "df",
    "kinds": {"taught", "untaught": each kind's gain}, "split": None, or which kind alone is ahead}. A source exactly at the fresh mean counts as neither ahead nor behind."""
    if len(sources) != 4 or len({len(s) for s in sources}) != 1 or len(fresh) < 2:
        raise ValueError("the reading is of 4 sources with as many seeds each, and at least 2 fresh agents")
    src, new = [mean([math.log(x) for x in s]) for s in sources], [math.log(x) for x in fresh]
    a, b = mean(src), mean(new)
    va, vb = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs) for xs, m in ((src, a), (new, b)))
    if va + vb == 0:
        raise ValueError("the numbers don't differ at all: no range")
    df = (va + vb) ** 2 / (va**2 / (len(src) - 1) + vb**2 / (len(new) - 1))
    half = t_quantile(df) * math.sqrt(va + vb)
    gain, low, high = 1 - math.exp(a - b), 1 - math.exp(a - b + half), 1 - math.exp(a - b - half)
    ahead, behind = sum(x < b for x in src), sum(x > b for x in src)
    if gain >= GAIN and low > 0 and ahead >= AHEAD:
        said = YES
    elif 1 - gain >= 1 + GAIN and high < 0 and behind >= AHEAD:
        said = HARM
    elif low >= -WITHIN and high <= WITHIN:
        said = NO
    else:
        said = UNCLEAR
    first, second = (all(x < b for x in src[:2]), all(x < b for x in src[2:]))
    none = (not any(x < b for x in src[:2]), not any(x < b for x in src[2:]))
    split = "the taught sources alone are ahead" if first and none[1] else "the untaught sources alone are ahead" if second and none[0] else None
    return {"reading": said, "gain": gain, "range": [low, high], "ahead": ahead, "behind": behind, "of": [1 - math.exp(x - b) for x in src], "df": df, "kinds": {"taught": 1 - math.exp(mean(src[:2]) - b), "untaught": 1 - math.exp(mean(src[2:]) - b)}, "split": split}

"""The instrument test (plan.md, "The instrument test, before any reading") for one ranking, and measure 1 on a network."""

from __future__ import annotations

from . import data, measure, plan


class Ranks(dict):
    """{id(side): its ranking}, worked out once a side; the sides are kept so that an id isn't given to another."""

    def __init__(self, ranking):
        super().__init__()
        self.ranking, self.held = ranking, []

    def __missing__(self, key):
        raise KeyError(key)

    def of(self, *sides):
        for s in sides:
            if id(s) not in self:
                self[id(s)] = measure.RANKINGS[self.ranking](s)
                self.held.append(s)
        return self


def name(a, b):
    return "%s to %s" % (a, b)


def test(stored, teacher_heads, halves, ranking):
    """The three rows' numbers for ``ranking``, without a verdict (`judged` gives it). ``stored``: {game: `data.Stored`}; ``teacher_heads``: {game: its teacher's head}; ``halves``: {network: `data.halves` of its
    own games}. Returns {"nothing": {pair: index}, "known": {pair: [index at each of `plan.SHARES`]}, "known_fifth_of_one": the same with sets as large as a real network's, beside, "surely": {network: {game:
    [lower to upper, upper to lower]}}, "silenced": {pair: index}}."""
    ranks, pairs = Ranks(ranking), data.pairs(list(stored))
    last, read = data.made_up(stored, teacher_heads)
    own = {g: data.side(last[g], read[g], stored[g]) for g in stored}
    index = lambda a, b: measure.index(a, b, ranking, ranks=ranks.of(a, b))  # noqa: E731
    nothing = {name(a, b): index(own[a], own[b]) for a, b in pairs}
    mixes = {(a, b): [data.side(last[b], data.mixed(read, a, b, share), stored[b]) for share in plan.SHARES] for a, b in pairs}
    known = {name(a, b): [index(own[a], m) for m in mixes[a, b]] for a, b in pairs}
    small = measure.count(last[pairs[0][0]].shape[1] // len(stored), plan.FIFTH)  # a fifth of one teacher's units: what a set is in a real network
    known_small = {name(a, b): [measure.index(own[a], m, ranking, ranks=ranks.of(own[a], m), k=small) for m in mixes[a, b]] for a, b in pairs}
    surely = {n: {g: [index(lo, up), index(up, lo)] for g, (lo, up) in hs.items()} for n, hs in halves.items()}
    quiet_last, quiet_read = data.made_up(stored, teacher_heads, silenced=True)
    quiet = {g: data.side(quiet_last[g], quiet_read[g], stored[g]) for g in stored}
    silenced = {name(a, b): index(quiet[a], quiet[b]) for a, b in pairs}
    return {"nothing": nothing, "known": known, "known_fifth_of_one": known_small, "surely": surely, "silenced": silenced}


def judged(numbers):
    """`test`'s numbers with their verdict by the marks as they stand now: "rows": {row: passed}, "passed", "why": what failed, in words. Worked out anew from kept numbers, never kept itself."""
    rows, why = judge(numbers["nothing"], numbers["known"], numbers["surely"])
    arithmetic = all(v is not None and abs(v) <= 1e-9 for v in numbers["silenced"].values())
    if not arithmetic:
        why.append("the made-up network with the other teachers silenced reads %s, not 0: the arithmetic is wrong" % numbers["silenced"])
    return {**numbers, "rows": rows, "passed": all(rows.values()) and arithmetic, "why": why}


def judge(nothing, known, surely):
    """({row: passed}, [what failed, in words]) from the three rows' numbers. An index that can't be worked out fails its row."""
    why, rows = [], {}
    bad = {p: v for p, v in nothing.items() if v is None or v > plan.NOTHING}
    rows["nothing shared"] = not bad
    if bad:
        why.append("nothing shared: the made-up network reads %s (at most %.1f allowed)" % (", ".join("%s %s" % (p, fmt(v)) for p, v in bad.items()), plan.NOTHING))
    bad = {p: v for p, v in known.items() if None in v or not (v[0] <= plan.NOTHING and v[-1] >= plan.SHARED and all(y >= x - plan.FALL - 1e-9 for x, y in zip(v, v[1:])))}
    rows["shared by a known share"] = not bad
    if bad:
        why.append("shared by a known share: the index doesn't follow the share in %s" % "; ".join("%s %s" % (p, " ".join(map(fmt, v))) for p, v in bad.items()))
    bad = {"%s, %s" % (n, g): v for n, gs in surely.items() for g, v in gs.items() if None in v or min(v) < plan.SURELY}
    rows["surely shared"] = not bad
    if bad:
        why.append("surely shared: a game's two halves read %s (at least %.1f needed)" % (", ".join("%s %s" % (p, "/".join(map(fmt, v))) for p, v in bad.items()), plan.SURELY))
    return rows, why


def fmt(v):
    return "none" if v is None else "%.2f" % v


def choose(tests):
    """The ranking the networks are read with: `plan.READ_WITH` if its test passed, or None: then the run stops. The other ranking's numbers stand beside, whatever its test says. ``tests``: {ranking: `judged`'s}."""
    return plan.READ_WITH if tests[plan.READ_WITH]["passed"] else None


def switching(sides, ranking):
    """Measure 1's numbers for one network and one ranking: {pair: {"index", "floor": `measure.random_floor`'s, "tenth", "two_fifths", "zero"}}. ``sides``: {game: `measure.Side`}."""
    ranks, out = Ranks(ranking), {}
    for a, b in data.pairs(list(sides)):
        ranks.of(sides[a], sides[b])
        out[name(a, b)] = {
            "index": measure.index(sides[a], sides[b], ranking, ranks=ranks), "floor": measure.random_floor(sides[a], sides[b], ranking, ranks=ranks),
            "tenth": measure.index(sides[a], sides[b], ranking, plan.BESIDE[0], ranks=ranks), "two_fifths": measure.index(sides[a], sides[b], ranking, plan.BESIDE[1], ranks=ranks),
            "zero": measure.index(sides[a], sides[b], ranking, how=measure.ZERO, ranks=ranks),
        }
    return out


def read(numbers, untrained, games):
    """A network's reading by switching off: {"pairs": {pair: its mark}, "reading", "no_untrained_floor": the pairs in which neither untrained network has an index, which can't read "shared"}; only the pairs among ``games``, the ones it was trained on, count. ``untrained``: [the untrained networks' `switching`]."""
    marks, missing = {}, []
    for a, b in data.pairs(list(games)):
        p = name(a, b)
        floors = [u[p]["index"] for u in untrained if u[p]["index"] is not None]
        marks[p] = measure.mark(numbers[p]["index"], numbers[p]["floor"], max(floors) if floors else None)
        if not floors:
            missing.append(p)
    return {"pairs": marks, "reading": measure.of_most(list(marks.values())), "no_untrained_floor": missing}

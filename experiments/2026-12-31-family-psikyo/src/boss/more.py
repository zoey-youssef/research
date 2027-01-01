"""Looks added after the numbers were known, out of the same stored logs: what the first question's range rules out, the odds of the marks at the spread that was measured, the gain over the frames, and
other measures of the same games. The plan names none of them and no mark reads them: they are exploratory. Standard library only."""

from __future__ import annotations

import math
import random

from . import answer, marks, settings

M = settings.M
SIZES = (0.05, 0.10, 0.15, 0.20)
"""The true effects, as gains and as harms, that `ruled` places against a range."""
TRUE = (("none", 0.0), ("5%", 0.05), ("10%", 0.10), ("15%", 0.15), ("20%", 0.20), ("15% more ships lost", -0.15))
"""The rows of the plan's table of odds ("What it can see"): a true gain, as 1 minus the ratio of the two sides' ships lost a minute."""
DRAWS, SEED = 20000, 1
MEASURES = (
    ("Ships lost a minute in stage 1 (the plan's number)", "number", False),
    ("Ships lost a minute on the way to the first boss", "before", False),
    ("Ships lost a minute at the first boss", "at", False),
    ("First bosses reached a game", "bosses", True),
    ("Score a game", "score", True),
    ("Return a game", "return", True),
    ("Bombs used a game", "bombs", None),
)
"""(what the page calls it, its key in `measures`, whether more is better: None where neither is)."""


def spread(xs):
    """The standard deviation of the logarithms of ``xs``: by how much agents trained alike differ, as a share."""
    logs = [math.log(x) for x in xs]
    m = marks.mean(logs)
    return math.sqrt(sum((x - m) ** 2 for x in logs) / (len(logs) - 1))


def ruled(low, high, sizes=SIZES):
    """What a 95% range of the gain, ``low`` to ``high``, says of true effects of ``sizes``: {"gains_out", "gains_in", "harms_out", "harms_in": the sizes outside and inside it}. A harm of a size is a gain of
    minus that size, as the marks count it."""
    return {"gains_out": [s for s in sizes if s > high], "gains_in": [s for s in sizes if s <= high], "harms_out": [s for s in sizes if -s < low], "harms_in": [s for s in sizes if -s >= low]}


def quantiles(low=2.0, high=float(2 * marks.SOURCES - 2), step=0.05):
    """(the first, the step, [Student's t quantile of `marks.LEVEL`'s range at each]) over the degrees of freedom that Welch's range of eight against eight can have, for `odds`: 20,000 draws a row would
    each work the quantile out anew. Between two of them it is read off a straight line, which is right to the fifth place."""
    n = int(round((high - low) / step))
    return low, step, [marks.t_quantile(low + k * step, marks.LEVEL) for k in range(n + 1)]


def odds(gain, sd, draws=DRAWS, seed=SEED, sd_sources=None, table=None):
    """How often each mark of a question comes out, in 100 runs, when the true gain is ``gain`` and agents trained alike differ by ``sd`` (the sources' agents by ``sd_sources``, the same unless given): eight
    against eight, drawn as normal logarithms and read by `marks.said` with Welch's range as `marks.welch` has it. Without the look at 5M, which the plan's table counts in. {mark: a share of 100}."""
    r = random.Random(seed)
    low0, step, qs = table or quantiles()
    count = dict.fromkeys((marks.YES, marks.HARM, marks.NO, marks.UNCLEAR), 0)
    shift, n = math.log(1 - gain), marks.SOURCES
    for _ in range(draws):
        new = [r.gauss(0.0, sd) for _ in range(n)]
        src = [shift + r.gauss(0.0, sd if sd_sources is None else sd_sources) for _ in range(n)]
        a, b = marks.mean(src), marks.mean(new)
        va, vb = (sum((x - m) ** 2 for x in xs) / (n - 1) / n for xs, m in ((src, a), (new, b)))
        df = (va + vb) ** 2 / ((va**2 + vb**2) / (n - 1))
        at = min(max((df - low0) / step, 0.0), len(qs) - 1.000001)
        k = int(at)
        half = (qs[k] + (at - k) * (qs[k + 1] - qs[k])) * math.sqrt(va + vb)
        count[marks.said(1 - math.exp(a - b), 1 - math.exp(a - b + half), 1 - math.exp(a - b - half), sum(x < b for x in src), sum(x > b for x in src))] += 1
    return {k: 100.0 * v / draws for k, v in count.items()}


def over_frames(agents, end, step=M, width=2 * M):
    """The gain over the frames: [{"span": a stretch of ``width`` frames, moved by ``step``, up to ``end``, "gain", "range": Welch's 95% range, "ahead": of the eight sources, "sources", "fresh": the two sides'
    means of ships lost a minute in stage 1}]. The same number and range as a question's, at every stretch; the stretches overlap, and nine ranges are read, so one of them alone proves little."""
    out = []
    for to in range(width, end + 1, step):
        span = (to - width, to)
        try:
            src, new = answer.numbers(agents, span)
        except answer.NotYet:
            continue
        a, b = [math.log(src[k]) for k in settings.SOURCES], [math.log(x) for x in new]
        gain, low, high, _ = marks.welch(a, b, marks.LEVEL)
        out.append({"span": span, "gain": gain, "range": [low, high], "ahead": sum(x < marks.mean(b) for x in a), "sources": math.exp(marks.mean(a)), "fresh": math.exp(marks.mean(b))})
    return out


def measures(feed, span):
    """An agent's other measures over a stretch, from the counters of its training log: {"number": the plan's, "before", "at": ships lost a minute on the way to the first boss and at it, "bosses", "score",
    "return", "bombs": a game's}. None where the rows don't hold the counts, or nothing was counted."""
    rows = marks.rows(feed, span)
    c = lambda key: sum(r["counted"][key] for r in rows) if all(key in r["counted"] for r in rows) else None  # noqa: E731
    rate = lambda ships, frames: ships / (frames / marks.FPS / 60) if ships and frames else None  # noqa: E731
    games = sum(r.get("games", {}).get("games", 0) for r in rows)
    whole = answer.whole(feed, span)
    return {"number": marks.number(feed, span), "before": rate(c("ships_before"), c("frames_before")), "at": rate(c("ships_at"), c("frames_at")), "bosses": whole["bosses"], "score": whole["score"],
            "return": whole["return"], "bombs": c("bombs_used") / games if games and c("bombs_used") is not None else None}


def compared(agents, span):
    """[{"what", "more": whether more is better, "sources", "fresh": the two sides' means (of logarithms), "change": the sources' mean over the fresh agents', minus 1, "range": Welch's 95% range of it,
    "better": how many of the eight sources are on the better side of the fresh mean, or None}] over ``span``, for each of `MEASURES` that every agent's log holds and that differs between agents."""
    by, fresh = answer.sides(agents)
    got = {n: measures(a["feed"], span) for n, a in agents.items()}
    out = []
    for what, key, more in MEASURES:
        src, new = [got[by[k]][key] for k in settings.SOURCES], [got[n][key] for n in fresh]
        if any(x is None or x <= 0 for x in src + new):
            continue
        a, b = [math.log(x) for x in src], [math.log(x) for x in new]
        try:
            gain, low, high, _ = marks.welch(a, b, marks.LEVEL)  # 1 minus the ratio: the change is its negative, and the ends swap
        except ValueError:  # every agent has the same value: no range, and no row
            continue
        m = marks.mean(b)
        better = None if more is None else sum((x > m) if more else (x < m) for x in a)
        out.append({"what": what, "more": more, "sources": math.exp(marks.mean(a)), "fresh": math.exp(m), "change": -gain, "range": [-high, -low], "better": better})
    return out


def cleared(agents, span):
    """Stage 1 cleared over ``span``, by side: {"sources", "fresh": {"clears": how often, "each": by agent, "games", "agents": how many of the eight cleared it at least once}}, or None when a log doesn't hold the count."""
    by, fresh = answer.sides(agents)
    out = {}
    for side, names in (("sources", list(by.values())), ("fresh", fresh)):
        rows = {n: marks.rows(agents[n]["feed"], span) for n in names}
        if any("clears" not in r["counted"] for rs in rows.values() for r in rs):
            return None
        per = {n: sum(r["counted"]["clears"] for r in rs) for n, rs in rows.items()}
        out[side] = {"each": [per[n] for n in names], "clears": sum(per.values()), "games": sum(r.get("games", {}).get("games", 0) for rs in rows.values() for r in rs), "agents": sum(v > 0 for v in per.values())}
    return out


def found(agents, got, draws=DRAWS):
    """Everything of this module for the first question, whose reading is ``got`` (`answer.question`'s): {"ruled", "spread": {"fresh", "sources"}, "odds": {a spread's name: {a true gain's name: `odds`'}},
    "over": `over_frames`', "compared": `compared`'s, "cleared": `cleared`'s}."""
    span = marks.QUESTIONS["faster"]
    src, new = answer.numbers(agents, span)
    sd = {"fresh": spread(new), "sources": spread(list(src.values()))}
    cases = {"measured": (sd["fresh"], None), "measured, each side its own": (sd["fresh"], sd["sources"]), "plan": (0.083, None)}
    table = quantiles()
    return {
        "ruled": ruled(*got["range"]), "range": got["range"], "gain": got["gain"], "spread": sd,
        "odds": {case: {name: odds(g, a, draws, SEED, b, table) for name, g in TRUE} for case, (a, b) in cases.items()},
        "over": over_frames(agents, -(-max(a["feed"][-1]["frames"] for a in agents.values()) // M) * M), "compared": compared(agents, span), "cleared": cleared(agents, span),
    }


def page(f):
    """(heading, lines) of the page's section, from `found`'s."""
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    pct = lambda x, form="%.1f%%": form % (100 * x)  # noqa: E731
    sizes = lambda xs: ", ".join("%d%%" % round(100 * s) for s in xs) or "none"  # noqa: E731
    low, high = f["range"]
    r = f["ruled"]
    out = [
        "**Exploratory: the plan names none of this and no mark reads it.** It was asked for after the numbers were known, and is read out of the same stored logs.", "",
        "- **What the range rules out.** The measured gain is %s; the 95%% range of the true gain is %s to %s. Of true gains of 5, 10, 15 and 20%%: ruled out %s; not ruled out %s. Of harms of those sizes: ruled out %s; not ruled out %s."
        % (pct(f["gain"]), pct(low), pct(high), sizes(r["gains_out"]), sizes(r["gains_in"]), sizes(r["harms_out"]), sizes(r["harms_in"])),
        "- **So:** a true help of %s or more, and a true harm of %s or more, at 8M to 10M frames don't fit these numbers; anything between does, %s." % (pct(high), pct(-low), "no effect included" if low < 0 < high else "and no effect doesn't"),
        "- **The spread that was measured.** The eight agents from nothing differ by %s an agent and the eight source agents by %s (standard deviations of logarithms). The plan's table assumed 8.3%%."
        % (pct(f["spread"]["fresh"]), pct(f["spread"]["sources"])),
        "- **The odds at that spread,** how often each mark comes out in 100 runs of eight against eight, by the true gain; %d draws a row, without the look at 5M, which the plan's table counts in:" % DRAWS, "",
        line("True gain", "Yes", "Harm", "No", "Unclear", "At each side's own spread: yes / harm / no / unclear", "At the plan's 8.3%: yes / harm / no / unclear"), line(*["---"] * 7),
    ]
    for name, _ in TRUE:
        a, b, c = (f["odds"][case][name] for case in ("measured", "measured, each side its own", "plan"))
        out.append(line(name, *("%.0f" % a[k] for k in (marks.YES, marks.HARM, marks.NO, marks.UNCLEAR)), *("%.0f / %.0f / %.0f / %.0f" % (x[marks.YES], x[marks.HARM], x[marks.NO], x[marks.UNCLEAR]) for x in (b, c))))
    none, five = f["odds"]["measured"]["none"], f["odds"]["measured"]["5%"]
    out += ["", "- **What the table says of this result:** with no true effect the marks read \"no\" in %.0f of 100 runs at this spread; with a true gain of 5%% they read \"yes\" in %.0f and \"no\" in %.0f. So a \"no\" here can't tell no effect from a gain of about 5%%; the range above says which sizes it can."
            % (none[marks.NO], five[marks.YES], five[marks.NO]),
            "", "### The gain over the frames", "",
            "The same number and range as the question's, at every stretch of 2M frames, moved by 1M. The stretches overlap and nine ranges are read, so a single one that excludes 0 proves little. The plan's look read 3M to 5M at 99%; the 95% ranges here are narrower than that one.", "",
            line("Frames", "Sources, ships a minute", "From nothing", "Gain", "95% range", "Sources ahead"), line(*["---"] * 6)]
    out += [line("%dM to %dM" % (o["span"][0] // M, o["span"][1] // M), "%.2f" % o["sources"], "%.2f" % o["fresh"], pct(o["gain"]), "%s to %s" % (pct(o["range"][0]), pct(o["range"][1])), "%d of 8" % o["ahead"]) for o in f["over"]]
    if f["over"]:
        top = max(f["over"], key=lambda o: o["gain"])
        last = f["over"][-1]
        clear = [o for o in f["over"] if o["range"][0] > 0 or o["range"][1] < 0]
        out += ["", "- **The largest gain** is %s at %dM to %dM frames; at %dM to %dM it is %s. %s" % (
            pct(top["gain"]), top["span"][0] // M, top["span"][1] // M, last["span"][0] // M, last["span"][1] // M, pct(last["gain"]),
            "The range excludes 0 at %s." % ", ".join("%dM to %dM" % (o["span"][0] // M, o["span"][1] // M) for o in clear) if clear else "No stretch's range excludes 0.")]
    out += ["", "### Other measures of the same games, 8M to 10M frames", "",
            "From the counters of training's own games. The change is the sources' mean over the fresh agents', minus 1, with Welch's 95% range; means are of logarithms.", "",
            line("Measure", "Sources", "From nothing", "Change", "95% range", "Sources on the better side"), line(*["---"] * 6)]
    big = lambda x: ("%.0f" if x >= 1000 else "%.2f") % x  # noqa: E731
    out += [line(c["what"], big(c["sources"]), big(c["fresh"]), pct(c["change"], "%+.1f%%"), "%s to %s" % (pct(c["range"][0], "%+.1f%%"), pct(c["range"][1], "%+.1f%%")), "" if c["better"] is None else "%d of 8" % c["better"]) for c in f["compared"]]
    c = f["cleared"]
    rate = lambda x: "%d times in %d games (%.1f%%; %d of the 8 agents at least once, each: %s)" % (x["clears"], x["games"], 100.0 * x["clears"] / x["games"], x["agents"], ", ".join(str(v) for v in x["each"]))  # noqa: E731
    out += ["", "- **Stage 1 cleared:** %s." % ("the logs don't hold the count" if c is None else "the source agents %s; the agents from nothing %s. No range is given: the counts are small and one agent holds a large part of them" % (rate(c["sources"]), rate(c["fresh"]))),
            "- **Seven measures are read here and none was named beforehand,** so a range that excludes 0 among them is a thing to test, not a finding. The way to the boss and the boss itself are the two parts of the plan's number.",
            "- **Dodging** as we measure it elsewhere (the share of threatening bullets that miss) needs played games with the bullets stored. Training's logs don't hold them, so it isn't shown; ships lost a minute on the way and at the boss are the nearest counts here."]
    return ("Added after the numbers: what the result rules out, the gain over the frames, other measures", out)

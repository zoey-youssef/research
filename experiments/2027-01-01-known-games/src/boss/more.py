"""Looks added after the numbers were known, out of the same stored logs: what the first question's range rules out, the odds of the marks at the spread that was measured, the gain over the frames, and
other measures of the same games. The plan names none of them and no mark reads them: they are exploratory. Standard library only."""

from __future__ import annotations

import itertools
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
    ("Ships lost on the way to the first boss, a game", "way", False),
    ("Frames at the first boss for each ship lost there", "boss", True),
    ("Ships lost in stage 1, a game", "ships", None),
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
    means of ships lost a minute in stage 1}]. The same number and range as a question's, at every stretch; the stretches overlap and many ranges are read, so one of them alone proves little."""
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
    """An agent's other measures over a stretch, from the counters of its training log: {"number": the plan's, "way": ships lost on the way to the first boss, a game, "boss": frames at the first boss for each
    ship lost there, "ships": ships lost in stage 1, a game, "clears": stage 1 cleared, a game, "bosses", "score", "return", "bombs": a game's}. None where the rows don't hold the counts, or nothing was
    counted. A game has three ships and the way to the boss is as long for every agent, so a ship lost on the way can't be lost at the boss: the two are read a game and a ship, not a minute."""
    rows = marks.rows(feed, span)
    c = lambda key: sum(r["counted"][key] for r in rows) if all(key in r["counted"] for r in rows) else None  # noqa: E731
    games = sum(r.get("games", {}).get("games", 0) for r in rows)
    over = lambda x, y: x / y if x is not None and y else None  # noqa: E731
    whole = answer.whole(feed, span)
    return {"number": marks.number(feed, span), "way": over(c("ships_before"), games), "boss": over(c("frames_at"), c("ships_at")), "ships": over(c("ships_stage%d" % marks.STAGE), games),
            "clears": over(c("clears"), games), "bosses": whole["bosses"], "score": whole["score"], "return": whole["return"], "bombs": over(c("bombs_used"), games)}


def p_welch(a, b):
    """The two-sided p of Welch's t test of two lists, by `marks`' own beta function."""
    ma, mb = marks.mean(a), marks.mean(b)
    va, vb = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs) for xs, m in ((a, ma), (b, mb)))
    df = (va + vb) ** 2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    t = (ma - mb) / math.sqrt(va + vb)
    return marks._beta(df / 2, 0.5, df / (df + t * t))


def p_rank(a, b):
    """The two-sided p of the rank test of two lists, exact: the share of all the ways to split the numbers into two such groups whose sum of ranks is as far from its middle as this one's. Equal numbers
    share the mean of their ranks."""
    both = sorted(a + b)
    rank = {x: sum(k + 1 for k, y in enumerate(both) if y == x) / both.count(x) for x in set(both)}
    ranks = [rank[x] for x in a + b]
    middle = sum(ranks) * len(a) / len(ranks)
    far = abs(sum(ranks[: len(a)]) - middle) - 1e-9
    sums = [sum(pick) for pick in itertools.combinations(ranks, len(a))]
    return sum(abs(x - middle) >= far for x in sums) / len(sums)


def named(agents, span):
    """The three measures that the plan names for 18M to 20M (plan.md, "Three measures at 18M to 20M"), over any stretch, an agent as one number, eight against eight; and how much of the plan's number
    comes from cleared games. None when a log doesn't hold the counters. {"clears": {"sources", "fresh": each agent's clears a game, "counts": {side: [clears, games]}, "p": the rank test's, "above": how many
    sources lie above every agent from nothing, "follows": the rank correlation of the sixteen agents' clears with their plan's number}, "way", "boss": {"sources", "fresh": the sides' means of logarithms,
    "change": the sources' over the fresh agents', minus 1, "range": Welch's 95%, "p", "better": of the eight sources}, "bent": {"gain": the plan's, "ships": the part of it that is fewer ships lost in stage
    1 a game, which only a cleared game gives, "rest": the gain with as many ships lost a game on both sides, which is the time a game spends in stage 1, "sources", "fresh": ships lost in stage 1 a game}, "split": {side: a game's "ships_before", "ships_at", "frames_before", "frames_at", as plain means over the side's agents}, "together": the rank
    correlation of the way's and the boss's measure over the sixteen agents}."""
    by, fresh = answer.sides(agents)
    src = [by[k] for k in settings.SOURCES]
    got = {n: measures(a["feed"], span) for n, a in agents.items()}
    if any(got[n][k] is None for n in got for k in ("way", "boss", "ships", "clears")):
        return None
    games = lambda n: sum(r["games"]["games"] for r in marks.rows(agents[n]["feed"], span))  # noqa: E731
    of = lambda key, names: [got[n][key] for n in names]  # noqa: E731
    out = {}
    a, b = of("clears", src), of("clears", fresh)
    order = lambda xs: [sorted(xs).index(x) + (xs.count(x) - 1) / 2 for x in xs]  # noqa: E731
    ra, rb = order(a + b), order(of("number", src + fresh))
    ma, mb = marks.mean(ra), marks.mean(rb)
    spread_of = lambda r, m: math.sqrt(sum((x - m) ** 2 for x in r))  # noqa: E731
    follows = sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (spread_of(ra, ma) * spread_of(rb, mb)) if spread_of(ra, ma) and spread_of(rb, mb) else None
    out["clears"] = {"sources": a, "fresh": b, "counts": {side: [round(sum(got[n]["clears"] * games(n) for n in names)), sum(games(n) for n in names)] for side, names in (("sources", src), ("fresh", fresh))},
                     "p": p_rank(a, b), "above": sum(x > max(b) for x in a), "follows": follows}
    for key, more_is_better in (("way", False), ("boss", True)):
        la, lb = [math.log(x) for x in of(key, src)], [math.log(x) for x in of(key, fresh)]
        gain, low, high, _ = marks.welch(la, lb, marks.LEVEL)
        m = marks.mean(lb)
        out[key] = {"sources": math.exp(marks.mean(la)), "fresh": math.exp(m), "change": -gain, "range": [-high, -low], "p": p_welch(la, lb), "better": sum((x > m) if more_is_better else (x < m) for x in la)}
    count = lambda n, key: sum(r["counted"][key] for r in marks.rows(agents[n]["feed"], span)) / games(n)  # noqa: E731
    out["split"] = {side: {key: marks.mean([count(n, key) for n in names]) for key in ("ships_before", "ships_at", "frames_before", "frames_at")} for side, names in (("sources", src), ("fresh", fresh))}
    rw, rb = order(of("way", src + fresh)), order(of("boss", src + fresh))
    mw, mo = marks.mean(rw), marks.mean(rb)
    out["together"] = sum((x - mw) * (y - mo) for x, y in zip(rw, rb)) / (spread_of(rw, mw) * spread_of(rb, mo)) if spread_of(rw, mw) and spread_of(rb, mo) else None
    number = lambda names: [math.log(x) for x in of("number", names)]  # noqa: E731
    ships = lambda names: [math.log(x) for x in of("ships", names)]  # noqa: E731
    whole, part = marks.mean(number(src)) - marks.mean(number(fresh)), marks.mean(ships(src)) - marks.mean(ships(fresh))
    out["bent"] = {"gain": 1 - math.exp(whole), "ships": 1 - math.exp(part), "rest": 1 - math.exp(whole - part),
                   "sources": math.exp(marks.mean(ships(src))), "fresh": math.exp(marks.mean(ships(fresh)))}
    return out


def named_lines(n, before):
    """The page's lines of `named`'s ``n``. ``before``: whether the measures were named before the stretch's numbers were read (18M to 20M) or found after them (8M to 10M)."""
    pct = lambda x: "%+.1f%%" % (100 * x)  # noqa: E731
    p = lambda x: "p %.3f" % x if x >= 0.001 else "p under 0.001"  # noqa: E731
    share = lambda x: "%.2f%%" % (100 * x)  # noqa: E731
    c, way, boss, bent, sp = n["clears"], n["way"], n["boss"], n["bent"], n["split"]
    clear = [what for what, p_ in (("stage 1 cleared", c["p"]), ("ships lost on the way", way["p"]), ("frames at the boss for each ship", boss["p"])) if p_ < 0.05]
    side = lambda s: "%d times in %d games (each agent, of 100 games: %s)" % (*c["counts"][s], ", ".join("%.1f" % (100 * x) for x in c[s]))  # noqa: E731
    return [
        "- **Stage 1 cleared, a game, by agent:** the source agents %s; the agents from nothing %s. Rank test, eight against eight: %s; %d of the 8 sources lie above every agent from nothing.%s"
        % (side("sources"), side("fresh"), p(c["p"]), c["above"], "" if c["follows"] is None else " Clears go with the plan's number (rank correlation %.2f over the sixteen agents), so this isn't a second sign beside it." % c["follows"]),
        "- **Ships lost on the way to the first boss, a game:** sources %.2f, from nothing %.2f: %s (95%% range %s to %s; %s; %d of 8 sources better)." % (way["sources"], way["fresh"], pct(way["change"]), pct(way["range"][0]), pct(way["range"][1]), p(way["p"]), way["better"]),
        "- **Frames at the first boss for each ship lost there:** sources %.0f, from nothing %.0f: %s (95%% range %s to %s; %s; %d of 8 sources better)." % (boss["sources"], boss["fresh"], pct(boss["change"]), pct(boss["range"][0]), pct(boss["range"][1]), p(boss["p"]), boss["better"]),
        "- **The way and the boss are one finding, not two.** A game, as plain means over a side's agents: the way to the boss takes %.0f frames for the sources and %.0f for the agents from nothing, and the time at the boss is %.0f against %.0f. Of a game's three ships the sources lose %.2f on the way and %.2f at the boss, and %.2f are left; the agents from nothing %.2f, %.2f and %.2f."
        % (sp["sources"]["frames_before"], sp["fresh"]["frames_before"], sp["sources"]["frames_at"], sp["fresh"]["frames_at"], sp["sources"]["ships_before"], sp["sources"]["ships_at"], 3 - sp["sources"]["ships_before"] - sp["sources"]["ships_at"],
           sp["fresh"]["ships_before"], sp["fresh"]["ships_at"], 3 - sp["fresh"]["ships_before"] - sp["fresh"]["ships_at"]),
        "- **So:** a ship lost on the way can't be lost at the boss. Where the time at the boss a game is about level, as the frames above say, frames at the boss for each ship lost there is that time over the ships that are left to lose, and follows from the ships lost on the way%s. The two measures are one trade: they can't tell a ship that lasts longer at the boss from the same boss time shared by fewer ships."
        % ("" if n["together"] is None else " (the two go together at a rank correlation of %.2f over the sixteen agents)" % n["together"]),
        "- **%s of the three, uncorrected:** %s. No p here is corrected for three measures; the smallest, times three, is %.3f. The ranges and p of the way and the boss are of logarithms, as everywhere on this page."
        % (("None", "One", "Two", "All")[len(clear)], "no measure shows a difference at 0.05" if not clear else "a difference at 0.05 shows in %s" % " and in ".join(clear), min(1.0, 3 * min(c["p"], way["p"], boss["p"]))),
        "- **The plan's number and cleared games:** a game that clears leaves stage 1 with ships unlost, so the number falls for the side that clears more. Ships lost in stage 1 a game: sources %.3f, from nothing %.3f. The gain is %s; fewer ships lost a game alone would give %s, and with as many lost a game on both sides it would be %s. The mark reads the number as planned."
        % (bent["sources"], bent["fresh"], share(bent["gain"]), share(bent["ships"]), share(bent["rest"])),
        "- **How to read them:** %s" % ("the plan named these three before any number of this stretch was read (added on 2027-01-01); they have no mark." if before else "found after the numbers, among about eight looks, so each is a thing to test, not a finding. The plan names them for 18M to 20M."),
    ]


def named_page(agents, got):
    """(heading, lines) of the section for the second question's stretch, whose reading is ``got`` (`answer.question`'s): what its range rules out, and the three named measures when the logs hold them."""
    sizes = lambda xs: ", ".join("%d%%" % round(100 * s) for s in xs) or "none"  # noqa: E731
    low, high = got["range"]
    r = ruled(low, high)
    out = ["- **What the range rules out at 18M to 20M** (added with the first question's review, as for 8M to 10M): the measured gain is %.1f%%; the 95%% range of the true gain is %.1f%% to %.1f%%. Of true gains of 5, 10, 15 and 20%%: ruled out %s; not ruled out %s. Of harms of those sizes: ruled out %s; not ruled out %s."
           % (100 * got["gain"], 100 * low, 100 * high, sizes(r["gains_out"]), sizes(r["gains_in"]), sizes(r["harms_out"]), sizes(r["harms_in"]))]
    n = named(agents, marks.QUESTIONS["lasts"])
    out += named_lines(n, True) if n else ["- **The three named measures:** the logs don't hold the counts."]
    return ("Named before its numbers: three measures at 18M to 20M", ["Beside the marks; none of them changes a yes or a no.", ""] + out)


def end_of(agents):
    """The frame that the logs reach, as a whole million: their rows end a little before each."""
    return -(-max(a["feed"][-1]["frames"] for a in agents.values()) // M) * M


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


def found(agents, got, draws=DRAWS):
    """Everything of this module for the first question, whose reading is ``got`` (`answer.question`'s): {"ruled", "spread": {"fresh", "sources"}, "odds": {a spread's name: {a true gain's name: `odds`'}},
    "over": `over_frames`', "compared": `compared`'s, "named": `named`'s, or None}."""
    span = marks.QUESTIONS["faster"]
    src, new = answer.numbers(agents, span)
    sd = {"fresh": spread(new), "sources": spread(list(src.values()))}
    cases = {"measured": (sd["fresh"], None), "measured, each side its own": (sd["fresh"], sd["sources"]), "plan": (0.083, None)}
    table = quantiles()
    return {
        "ruled": ruled(*got["range"]), "range": got["range"], "gain": got["gain"], "spread": sd,
        "odds": {case: {name: odds(g, a, draws, SEED, b, table) for name, g in TRUE} for case, (a, b) in cases.items()},
        "over": over_frames(agents, end_of(agents)), "compared": compared(agents, span), "named": named(agents, span),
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
    none2, five2 = f["odds"]["measured, each side its own"]["none"], f["odds"]["measured, each side its own"]["5%"]
    out += ["", "- **What the table says of this result:** with no true effect the marks read \"no\" in %.0f of 100 runs if both sides spread as the agents from nothing do, and in %.0f at each side's own spread; with a true gain of 5%% they read \"yes\" in %.0f and \"no\" in %.0f, or %.0f and %.0f. Either way a \"no\" here can't tell no effect from a gain of about 5%%; the range above says which sizes it can."
            % (none[marks.NO], none2[marks.NO], five[marks.YES], five[marks.NO], five2[marks.YES], five2[marks.NO]),
            "", "### The gain over the frames", "",
            "The same number and range as the question's, at every stretch of 2M frames, moved by 1M. The stretches overlap and %d ranges are read, so a single one that excludes 0 proves little. The plan's look read 3M to 5M at 99%%; the 95%% ranges here are narrower than that one." % len(f["over"]), "",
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
    out += ["", "- **Eight measures are read here and none was named beforehand,** so a range that excludes 0 among them is a thing to test, not a finding."]
    out += named_lines(f["named"], False) if f["named"] else ["- **Stage 1 cleared, the way and the boss:** the logs don't hold the counts."]
    out += [
        "- **Dodging** as we measure it elsewhere (the share of threatening bullets that miss) needs played games with the bullets stored. Training's logs don't hold them, so it isn't shown; the way and the boss above are the nearest counts here.",
    ]
    return ("Added after the numbers: what the result rules out, the gain over the frames, other measures", out)

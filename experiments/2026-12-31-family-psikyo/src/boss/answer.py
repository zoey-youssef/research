"""From the agents' training logs to the plan's answers (plan.md, "Success criteria"): the look and the game check after the first pass, which the chain reads by itself, and the two questions with their
metrics and their page. One place for the run's own reading (`main.py --stage read`), the chain on the Mac and the smoke. The marks are `boss.marks`'. Standard library only.

``agents``: {a run's name: {"pair", "source": its source's name or None for a run from nothing, "seed", "feed": the rows of its feed.jsonl, "began": its started.json, "resumes": the rows of its resumes.jsonl,
"drift": the rows of its drift.jsonl}}, as analysis/collect.py gathers them: sixteen, of the eight pairs."""

from __future__ import annotations

import math

from . import marks, settings

M = settings.M
AT = {"faster": 9 * M, "lasts": 19 * M}
ODDS_AT = {"faster": (0.083, 0.04, 0.12), "lasts": (0.065, 0.047, 0.082)}
"""The spreads of agents trained alike at which the plan's two tables of odds were worked out (plan.md, "What it can see" and "What the second question can see")."""
"""The frame from which a question's frames saved are counted: the middle of its stretch."""
WORDS = {
    "faster": {marks.YES: "The stored Gunbird networks learn Strikers 1945 faster at first", marks.HARM: "The stored Gunbird networks learn Strikers 1945 more slowly at first", marks.NO: "The stored Gunbird networks are level with agents from nothing at 10M frames: no big help at first", marks.UNCLEAR: "Whether the stored Gunbird networks learn Strikers 1945 faster at first is unclear"},
    "lasts": {marks.YES: "The stored Gunbird networks are still ahead at 20M frames", marks.HARM: "The stored Gunbird networks are behind at 20M frames", marks.NO: "The stored Gunbird networks are level with agents from nothing at 20M frames", marks.UNCLEAR: "Whether the stored Gunbird networks are ahead at 20M frames is unclear"},
}
PAIRS = {
    (marks.YES, marks.YES): "Knowing Gunbird helps, and the help lasts.", (marks.YES, marks.NO): "A head start only: the agents from nothing catch up.", (marks.YES, marks.HARM): "The start helps and then holds the agent back.",
    (marks.NO, marks.NO): "No big help at either length.", (marks.NO, marks.YES): "A gain that came late: a lead to repeat on a second game, not yet a finding.", (marks.NO, marks.HARM): "A harm that came late.",
    (marks.HARM, marks.NO): "The start cost frames and the harm faded.", (marks.HARM, marks.HARM): "Carrying every weight harms.", (marks.HARM, marks.YES): "A slow start that pays later: a lead to repeat on a second game.",
}
"""What each pair of answers means (plan.md, "What each pair of answers changes"); with an unclear one each question is read by itself."""


class NotYet(ValueError):
    """The logs don't hold what a reading needs."""


def sides(agents):
    """({a source's name: its run}, [the runs from nothing, in the pairs' order]). Raises unless there are the eight sources, one run each, and eight runs from nothing, a pair holding one of each."""
    order = list(settings.PAIRS)
    names = sorted(agents, key=lambda n: (order.index(agents[n]["pair"]), agents[n]["source"] is None))
    by, fresh = {agents[n]["source"]: n for n in names if agents[n]["source"]}, [n for n in names if agents[n]["source"] is None]
    for name, a in agents.items():
        pair = settings.PAIRS[a["pair"]]
        if name not in pair.names or a["source"] != pair.start_of(name) or a["seed"] != pair.seeds[pair.names.index(name)]:
            raise ValueError("%s isn't a run of %s as the plan has it: %s, seed %s" % (name, a["pair"], a["source"], a["seed"]))
    if sorted(by) != sorted(settings.SOURCES) or len(fresh) != len(settings.SOURCES) or len(agents) != 2 * len(settings.SOURCES) or len({agents[n]["pair"] for n in fresh}) != len(fresh):
        raise ValueError("the readings are of the eight pairs' sixteen agents: got the sources %s and %d runs from nothing" % (sorted(by), len(fresh)))
    return by, fresh


def numbers(agents, span, key=None):
    """({source: its agent's number over ``span``}, [the fresh agents' numbers]); with ``key`` the mean of that field of the rows in place of the number. Raises `NotYet` when a log doesn't hold the stretch."""
    by, fresh = sides(agents)
    one = (lambda n: marks.share(agents[n]["feed"], span, key)) if key else (lambda n: marks.number(agents[n]["feed"], span))
    try:
        return {k: one(n) for k, n in by.items()}, [one(n) for n in fresh]
    except ValueError as e:
        raise NotYet(str(e)) from e


def began_right(agents):
    """[what isn't as the plan has it in how a run began]: a source run from its file, with every weight and no number of it changed on the card; a run from nothing from nothing."""
    from . import start

    out = []
    for name, a in sorted(agents.items()):
        b, source = a["began"], a["source"]
        want = (source, settings.ALL, start.SOURCES[source].snapshot_id, 0) if source else (None, None, None, None)
        if b is None or (b["source"], b["carry"], b["from"], b["carried_differences"]) != want:
            out.append("%s began otherwise: %s" % (name, b and {k: b[k] for k in ("source", "carry", "from", "carried_differences")}))
    return out


FLATTERED = "A harm read at an early stop is flattered: only large measured harms stop the test"


def lose(gain):
    """A gain in words: "lose 20% fewer ships", or "lose 31% more ships" for a gain under 0."""
    return "lose %.0f%% %s ships" % (100 * abs(gain), "fewer" if gain >= 0 else "more")


def look(agents):
    """What the chain reads after the first pass: {"early": `marks.early`'s on the stretch `marks.LOOK`, "learning": `marks.learning`'s of the agents from nothing, "stop": None, or why the chain stops, "note": None,
    or what it tells and goes on}. An early harm and agents that aren't learning stop it; an early yes is told and stops nothing."""
    src, new = numbers(agents, marks.LOOK)
    _, first = numbers(agents, marks.FIRST)
    still, _ = numbers(agents, marks.LOOK, "no_direction_share")
    early, learning = marks.early(src, new), marks.learning(first, new)
    moving = sum(1 for x in still.values() if x < marks.STILL)
    pct = lambda x: "%.0f%%" % (100 * x)  # noqa: E731
    said = "at 3M to 5M frames the sources %s a minute in stage 1 (99%% range of the gain %s to %s), %d of 8 ahead" % (lose(early["gain"]), pct(early["range"][0]), pct(early["range"][1]), early["ahead"])
    stop = note = None
    if not learning["learning"]:
        stop = "the agents from nothing aren't learning the game: they lose %.2f ships a minute in stage 1 at 3M to 5M frames, and lost %.2f in their first 0.4M" % (learning["later"], learning["first"])
    elif early["early"] == marks.HARM:
        stop = "an early harm: " + said + ". " + FLATTERED
    elif early["early"] == marks.YES:
        note = "an early yes, which stops nothing: " + said
        if moving < marks.MOVING:  # the parking rule holds for an early yes too
            note += "; only %d of the 8 source agents chose no direction in under %.2f of their decisions, so it reads \"helps, perhaps only by parking\"" % (moving, marks.STILL)
    return {"early": early, "learning": learning, "stop": stop, "note": note, "said": said, "moving": moving}


def saved(agents, name, got):
    """The gain of the question ``name`` in frames (plan.md, "Frames saved, beside every gain"): {"kind", "frames", "side": whose curve is ahead}. With a gain, how many frames before `AT` the sources' mean
    curve first is where the fresh agents are over the stretch; with more ships lost, the same the other way."""
    by, fresh = sides(agents)
    span, at = marks.QUESTIONS[name], AT[name]
    src, new = numbers(agents, span)
    ahead, level = (by.values(), marks.mean([math.log(x) for x in new])) if got["gain"] >= 0 else (fresh, marks.mean([math.log(x) for x in src.values()]))
    kind, frames = marks.frames_saved(marks.mean_curve([marks.curve(agents[n]["feed"], span[1]) for n in ahead]), level, at)
    return {"kind": kind, "frames": frames, "side": "sources" if got["gain"] >= 0 else "fresh"}


def question(agents, name):
    """The reading of the question ``name``, "faster" or "lasts": `marks.read`'s, with {"numbers": {run: its number}, "still": {run: its share of decisions without a direction}, "saved", "sentence"}."""
    by, fresh = sides(agents)
    span = marks.QUESTIONS[name]
    src, new = numbers(agents, span)
    still, still_new = numbers(agents, span, "no_direction_share")
    got = marks.read(src, new, still)
    lead = WORDS[name][got["reading"]]
    if got["parks"]:
        lead = "The stored Gunbird networks lose fewer ships, perhaps only by parking"
    elif got["reading"] in (marks.YES, marks.HARM) and not got["general"]:
        lead += ", for these eight networks; it is not shown for Gunbird training in general"
    logs = [math.log(x) for x in new]
    spread = math.sqrt(sum((x - marks.mean(logs)) ** 2 for x in logs) / (len(logs) - 1))
    curve = marks.mean_curve([marks.curve(agents[n]["feed"], span[1]) for n in fresh])
    seeds = {d: 1 - math.exp(marks.mean([math.log(src[k]) for k in src if k[1] == d]) - marks.mean(logs)) for d in "12"}
    return {**got, "numbers": {**{by[k]: x for k, x in src.items()}, **dict(zip(fresh, new))}, "still": {**{by[k]: x for k, x in still.items()}, **dict(zip(fresh, still_new))}, "saved": saved(agents, name, got), "sentence": lead + ".",
            "spread": spread, "range_frames": [marks.in_frames(g, curve, AT[name]) for g in got["range"]], "by_seed": seeds, "whole": {n: whole(agents[n]["feed"], span) for n in [*by.values(), *fresh]}}


def whole(feed, span):
    """An agent's whole game over a stretch, beside its number of stage 1: {"ships": ships lost a minute in every stage together, "bosses": first bosses reached a game, "return", "score": a game's}; a value
    that the rows don't hold is None."""
    rows = marks.rows(feed, span)
    total = lambda what: sum(v for r in rows for k, v in r["counted"].items() if k.startswith(what + "_stage"))  # noqa: E731
    games = sum(r.get("games", {}).get("games", 0) for r in rows)
    per = lambda x: x / games if games and x is not None else None  # noqa: E731
    of = lambda key: sum(r["games"][key] for r in rows) if all(r.get("games", {}).get(key) is not None for r in rows) else None  # noqa: E731
    bosses = sum(r["counted"]["bosses_reached"] for r in rows) if all("bosses_reached" in r["counted"] for r in rows) else None
    return {"ships": total("ships") / (total("frames") / marks.FPS / 60) if total("frames") else None, "bosses": per(bosses), "return": per(of("return")), "score": per(of("score"))}


def beyond(agents, span):
    """The share of the frames played over ``span``, by all the agents together, that were past stage 1."""
    total = lambda pick: sum(v for a in agents.values() for r in marks.rows(a["feed"], span) for k, v in r["counted"].items() if k.startswith("frames_stage") and pick(k))  # noqa: E731
    return total(lambda k: k != "frames_stage%d" % marks.STAGE) / total(lambda k: True)


def clearing(agents, span):
    """The share of the games that ended over ``span``, of all the agents together, that cleared stage 1; None when a log doesn't hold the count."""
    rows = [r for a in agents.values() for r in marks.rows(a["feed"], span)]
    games = sum(r.get("games", {}).get("games", 0) for r in rows)
    return sum(r["counted"]["clears"] for r in rows) / games if games and all("clears" in r["counted"] for r in rows) else None


def reads(share, cleared=None):
    """What ships lost a minute in stage 1 says of a game, by the ``share`` of the frames that were played past it and the share of games that ``cleared`` it."""
    if not share:
        return "while no agent clears stage 1, every game ends with all ships lost there, so ships lost a minute is how long a game lasts."
    games = "" if cleared is None else "%.1f%% of the games cleared stage 1; " % (100 * cleared)
    if cleared is not None and cleared >= 0.05:
        return "most games end with all ships lost in stage 1, but not nearly all: %s%.2f%% of the frames were played past it. So ships lost a minute is how long a game lasts only roughly here, and a side that clears more has a lower number for that alone (the cleared-games line below gives the size)." % (games, 100 * share)
    return "nearly every game ends with all ships lost in stage 1 (%s%.2f%% of the frames were played past it), so ships lost a minute is close to how long a game lasts." % (games, 100 * share)


def sure(agents):
    """{a source run: its mean entropy of choices over its first 0.4M frames} of those that "began sure of itself"; and the mean of the runs from nothing, for the page."""
    src, new = numbers(agents, marks.FIRST, "entropy")
    return {k: x for k, x in src.items() if marks.sure(x)}, sum(new) / len(new), src


def restarts(agents):
    """{run: how many times it began new games anywhere but at a mark}: its starts after a pause, a kill or a fault inside a piece. The starts at a mark, a pass's or not, are every run's alike."""
    per = settings.PER
    at_mark = {-(-m // per) for m in settings.FULL.early}
    return {name: sum(1 for r in a["resumes"] if r["iteration"] not in at_mark) for name, a in agents.items()}


def answers(agents):
    """{"faster": `question`'s or None when the logs don't reach it, "lasts": the same, "pair": what the two together mean or None, "advice": for the run to 20M, once "faster" is read}."""
    out = {}
    for name in marks.QUESTIONS:
        try:
            out[name] = question(agents, name)
        except NotYet:
            out[name] = None
    a, b = out["faster"], out["lasts"]
    out["pair"] = PAIRS.get((a["reading"], b["reading"])) if a and b else None
    out["advice"] = marks.ADVICE[a["reading"]] if a else None
    return out


def frames_words(s):
    m = lambda f: "%.0fM" % (f / M)  # noqa: E731
    who = "the sources" if s["side"] == "sources" else "the agents from nothing"
    return {"frames": ("%s are about %s frames ahead" % (who, m(s["frames"]))) if s["frames"] else "no frames are saved", "over": "%s are ahead by more than %s frames, from their first stretch on" % (who, m(s["frames"])), "none": "no frames: %s are never there" % who}[s["kind"]]


def metrics(agents, got):
    """results.json's metrics of the `answers` ``got``. `gain_from_logs`, `lasting_gain_from_logs` and `carried_differences` are the plan's, with a tolerance each."""
    by, _ = sides(agents)
    out = {"carried_differences": {"value": float(sum(agents[n]["began"]["carried_differences"] for n in by.values())), "unit": "numbers of the eight started networks that differ, on the card, from their source files'", "n": 8}}
    for name, key, words in (("faster", "gain_from_logs", "8M to 10M"), ("lasts", "lasting_gain_from_logs", "18M to 20M")):
        g = got[name]
        if g is None:
            continue
        lo, hi = marks.covers(marks.QUESTIONS[name])
        out[key] = {"value": g["gain"], "unit": "1 minus the sources' ships lost a minute in stage 1 over the fresh agents', %s frames (the log's rows from %.2fM to %.2fM), means of logarithms" % (words, lo / M, hi / M), "n": 16, "ci": {"low": g["range"][0], "high": g["range"][1], "level": marks.LEVEL}}
        out["sources_ahead[%s]" % name] = {"value": float(g["ahead"]), "unit": "of 8 sources, under the fresh agents' mean", "n": 8}
        out["gain_by_kinds[%s]" % name] = {"value": 1 - math.exp(marks.mean([math.log(1 - x) for x in g["kinds"].values()])), "unit": "the four kinds' means as four numbers against the eight fresh agents; no mark", "n": 12, "ci": {"low": g["kinds_range"][0], "high": g["kinds_range"][1], "level": marks.LEVEL}}
        out["moving_sources[%s]" % name] = {"value": float(g["moving"]), "unit": "of 8 source agents, with no direction in under %.2f of their decisions" % marks.STILL, "n": 8}
        out.update({"ships_per_min[%s, %s]" % (n, name): {"value": x, "unit": "ships lost a minute in stage 1 of training's own games, %s frames" % words, "n": 1} for n, x in sorted(g["numbers"].items())})
    return out


def page(agents, got, seen=None):
    """(the paragraphs that go under the page's title, [(heading, lines)] for its sections). ``seen``: `look`'s, or None."""
    by, fresh = sides(agents)
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    pct = lambda x: "%.0f%%" % (100 * x)  # noqa: E731
    lead, sections = [], []
    for name, title in (("faster", "Faster at first: 8M to 10M frames"), ("lasts", "Does it last: 18M to 20M frames")):
        g = got[name]
        if g is None:
            lead.append("%s: not asked, the training didn't reach it." % title.split(":")[0])
            continue
        lo, hi = marks.covers(marks.QUESTIONS[name])
        lead.append("%s By the plan's marks: %s (%s). The gain is %s (%s to %s, Welch's 95%% range), %d of 8 sources ahead; in frames, %s." % (g["sentence"], g["reading"], g["short"], pct(g["gain"]), pct(g["range"][0]), pct(g["range"][1]), g["ahead"], frames_words(g["saved"])))
        opt = lambda x, form="%.2f": "" if x is None else form % x  # noqa: E731
        w = g["whole"]
        rows = [line("Agent", "Began from", "Ships lost a minute in stage 1", "Against the fresh mean", "No direction", "Ships a minute, whole game", "First bosses reached a game", "Return a game", "Score a game"), line(*["---"] * 9)]
        rows += [line(by[k], "%s (%s)" % (k, _kind(k)), "%.2f" % g["numbers"][by[k]], pct(g["of"][k]), "%.2f" % g["still"][by[k]], opt(w[by[k]]["ships"]), opt(w[by[k]]["bosses"]), opt(w[by[k]]["return"], "%.1f"), opt(w[by[k]]["score"], "%.0f")) for k in settings.SOURCES]
        rows += [line(n, "nothing", "%.2f" % g["numbers"][n], "", "%.2f" % g["still"][n], opt(w[n]["ships"]), opt(w[n]["bosses"]), opt(w[n]["return"], "%.1f"), opt(w[n]["score"], "%.0f")) for n in fresh]
        ends = g["range_frames"]
        mf = lambda f: "about %.1fM frames %s" % (abs(f) / M, "ahead" if f >= 0 else "behind")  # noqa: E731
        rows += ["", "- **What the number reads:** %s The marks read stage 1 alone; the other columns are beside it, without a mark, and empty where a log doesn't hold the count." % reads(beyond(agents, marks.QUESTIONS[name]), clearing(agents, marks.QUESTIONS[name])),
                 "- **The agents from nothing differ by %.1f%% an agent** (the spread of their logarithms). The plan's odds for this question were worked out at %s; the row at %.1f%% is the nearest one." % (100 * g["spread"], " and ".join(", ".join("%.1f%%" % (100 * x) for x in ODDS_AT[name]).rsplit(", ", 1)), 100 * min(ODDS_AT[name], key=lambda x: abs(x - g["spread"]))),
                 "- **The range in frames,** by the slope of the fresh agents' own curve there: %s." % ("from %s to %s" % (mf(ends[0]), mf(ends[1])) if None not in ends else "not readable, their curve doesn't fall there"),
                 "- **By the sources' seed in Gunbird,** without a mark: the four of seed 1 %s, the four of seed 2 %s." % (lose(g["by_seed"]["1"]), lose(g["by_seed"]["2"]))]
        rows += ["", "- **The rows of the log that are read** end from %.2fM to %.2fM frames: they come every 409,600. It is the same for all sixteen agents." % ((lo + marks.ROW) / M, hi / M),
                 "- **By kind,** without a mark: %s. The range with the four kinds' means as four numbers is %s to %s, which %s 0." % (", ".join("%s %s" % (_kind(k), pct(v)) for k, v in sorted(g["kinds"].items())), pct(g["kinds_range"][0]), pct(g["kinds_range"][1]), "excludes" if g["general"] else "includes"),
                 "- **Parking:** %d of the 8 source agents chose no direction in under %.2f of their decisions.%s" % (g["moving"], marks.STILL, " Under 6, so the reading is \"helps, perhaps only by parking\"." if g["parks"] else "")]
        sections.append((title, rows))
    rider = [n for n in marks.QUESTIONS if got[n] and got[n]["reading"] == marks.YES and (got[n]["parks"] or not got[n]["general"])]
    if got["pair"] and not rider:
        lead.append("Together: %s" % (got["pair"][0].lower() + got["pair"][1:]))
    elif got["pair"]:
        lead.append("Together: each question stands with its own words above. A yes that reads \"perhaps only by parking\" or \"for these eight networks\" leads only to the way back (plan.md), not to the pair's sentence.")
    if got["faster"] and not got["lasts"]:
        lead.append("The advice after 10M, fixed before any number: %s. Zoey decides." % got["advice"])
    began_sure, new_entropy, entropies = sure(agents)
    again = restarts(agents)
    beside = [
        "- **Began sure of itself** (entropy of choices under %.1f over the first 0.4M frames): %s. The agents from nothing began at %.2f; the sources at %s." % (marks.SURE, ", ".join("%s at %.2f" % (by[k], x) for k, x in sorted(began_sure.items())) or "no source agent", new_entropy, ", ".join("%.2f" % entropies[k] for k in settings.SOURCES)),
        "- **New games inside a piece** (after a pause, a kill or a fault; every agent also begins new games at each 5M mark): sources %s; agents from nothing %s." % (", ".join("%s %d" % (by[k], again[by[k]]) for k in settings.SOURCES), ", ".join("%s %d" % (n, again[n]) for n in fresh)),
    ]
    beside.append("- **Passes and the straight run:** a run in passes is the run straight through to the bit on the made-up game of the checks; on the real game that isn't shown. Every agent, of both sides, began new games at the same marks.")
    if seen:
        beside.insert(0, "- **The look after the first pass:** %s. %s" % (seen["said"], "It stopped the chain: %s." % seen["stop"] if seen["stop"] else "It stopped nothing." + (" %s." % seen["note"].capitalize() if seen["note"] and "parking" in seen["note"] else "")))
        beside.insert(1, "- **The game check:** the agents from nothing lost %.2f ships a minute in stage 1 in their first 0.4M frames and %.2f at 3M to 5M." % (seen["learning"]["first"], seen["learning"]["later"]))
    marks_at = sorted({d["mark"] for a in agents.values() for d in a["drift"]})
    if marks_at:
        drift = lambda n, m: next(("%.3f" % d["drift"] for d in agents[n]["drift"] if d["mark"] == m), "")  # noqa: E731
        beside += ["- **The encoder's drift,** 1 minus the cosine of its features on stored Gunbird pictures against where the run began:", "", line("Agent", *("%.1fM" % (m / M) for m in marks_at)), line(*["---"] * (1 + len(marks_at))), *(line(n, *(drift(n, m) for m in marks_at)) for n in [*by.values(), *fresh])]
    sections.append(("Beside the marks", beside))
    return lead, sections


def _kind(key):
    from . import start

    return start.KINDS[start.kind(key)]


ROW_KEEPS = ("frames", "game", "no_direction_share", "entropy", "lr")
"""What `stored` keeps of a feed's row, with every stage's ships and frames, the first bosses reached, and the games' count, return and score."""
STORED = "agents.json"
"""In src/stored/: the sixteen agents' logs as `stored` leaves them, which analysis/collect.py writes from the copied state folders and `main.py`'s default stage reads again."""
STOP_EXIT, BREAK_EXIT = 30, 31
"""The job's exit codes when the look stops the chain, and at the break after 10M frames for Zoey's decision."""


def gather(state_of, pairs=None):
    """`agents` out of the pairs' state folders: ``state_of(pair)`` is a pair's, on the PC or as the chain copied it. Raises `NotYet` when a run's folder or log isn't there."""
    import os

    from . import progress

    out = {}
    for pair in pairs or settings.PAIRS:
        about = settings.PAIRS[pair]
        for name, seed in zip(about.names, about.seeds):
            folder = os.path.join(state_of(pair), "runs", name)
            at = lambda f: os.path.join(folder, f)  # noqa: E731,B023
            if not os.path.exists(at("feed.jsonl")) or not os.path.exists(at("started.json")):
                raise NotYet("%s of %s has no log in %s" % (name, pair, folder))
            lines = lambda f: progress.read_jsonl(at(f)) if os.path.exists(at(f)) else []  # noqa: E731,B023
            out[name] = {"pair": pair, "source": about.start_of(name), "seed": seed, "feed": progress.of_game(lines("feed.jsonl"), settings.GAME), "began": progress.read_json(at("started.json")), "resumes": lines("resumes.jsonl"), "drift": lines("drift.jsonl")}
    return out


def stored(agents):
    """`agents` with what the readings and the page take and nothing else: small enough for the repository, and none of a machine's words."""
    keep = lambda k: k.startswith(("ships_stage", "frames_stage")) or k in ("bosses_reached", "ships_before", "ships_at", "frames_before", "frames_at", "bombs_used", "clears")  # noqa: E731
    row = lambda r: {**{k: r[k] for k in ROW_KEEPS if k in r}, "counted": {k: v for k, v in r["counted"].items() if keep(k)}, **({"games": {k: r["games"].get(k) for k in ("games", "return", "score")}} if "games" in r else {})}  # noqa: E731
    return {
        name: {"pair": a["pair"], "source": a["source"], "seed": a["seed"], "feed": [row(r) for r in a["feed"]], "began": {k: a["began"].get(k) for k in ("source", "carry", "from", "carried_differences", "seed")},
               "resumes": [{"iteration": r["iteration"]} for r in a["resumes"]], "drift": [{"mark": d["mark"], "drift": d["drift"]} for d in a["drift"]]}
        for name, a in sorted(agents.items())
    }


BEGAN = "a run didn't begin as the plan has it"
"""The first words of the stop that no later pass gets over: the job on the PC and the Mac's chain refuse to go on after it (chain/pc/job.sh.in, chain/family_chain.py; the chain's check compares the words)."""


def decide(agents, end):
    """What the job on the PC does at the end of the pass to ``end`` frames, once every pair is there: (the exit code, 0 to go on, {"stop", "note", ...} for look.json). After the first pass the look and
    the game check; at 10M the break for Zoey's decision, with the first question's reading; nothing at any other end."""
    wrong = began_right(agents)
    if wrong:
        return STOP_EXIT, {"end": end, "stop": "%s: %s" % (BEGAN, "; ".join(wrong)), "note": None}
    if end == settings.PASSES[0]:
        seen = look(agents)
        return (STOP_EXIT if seen["stop"] else 0), {"end": end, **seen}
    if end == settings.PASSES[1]:
        got = question(agents, "faster")
        return BREAK_EXIT, {"end": end, "stop": None, "note": "the break for Zoey's decision: %s By the plan's marks: %s. The advice, fixed before any number: %s." % (got["sentence"], got["reading"], marks.ADVICE[got["reading"]]), "faster": got}
    return 0, {"end": end, "stop": None, "note": None}

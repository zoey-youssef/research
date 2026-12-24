"""results.json's metrics and results.md's sections, from what the Mac measured (`boss.along`, `boss.games`) and the training's summed-up logs (``feed.jsonl``)."""

from __future__ import annotations

import os

from . import control, progress, settings, truth
from . import games as G

LEVEL = 1.96
LASTS = 3
"""plan.md, "How to read the curves": so many stages in a row must hold a change before it counts as a trend."""
MOVES = {G.REACH: 11 / 300, G.GREEDY: 22 / 300, G.NO_BOMB: 22 / 300}
"""The change of a share between two stages that luck alone can bring."""
START = "start"


def interval(k, n):
    """Wilson's 95% interval."""
    if not n:
        return 0.0, 1.0
    p, z = k / n, LEVEL
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def percent(k, n):
    low, high = interval(k, n)
    return "%d of %d (%.0f%%, %.0f to %.0f%%)" % (k, n, 100 * k / max(n, 1), 100 * low, 100 * high)


def start_table(reach):
    return "\n".join(["| Agent | Games that reach the last form |", "|---|---|"] + ["| %s | %s |" % (n, percent(*G.reached(g))) for n, g in sorted(reach.items())])


def metrics(found, metric):
    """results.json's metrics: ``reach[<player>]`` of the starting agents (the plan's tolerances name them), and of every run's stages the share that reached the last form,
    kills and lengths of full games. ``found``: {"start": the starting agents' reach games, **`gather`'s}."""
    out = {}
    for name, games in sorted(found[START].items()):
        k, n = G.reached(games)
        low, high = interval(k, n)
        out["reach[%s]" % name] = metric(k, "games of %d" % n, n, (n * low, n * high, 0.95))
    for run, r in found.items():
        if run == START:
            continue
        for stage, s in r["stages"].items():
            for kind in G.FORM:
                c = s["games"][kind]["all"]
                low, high = interval(c["last_form"], c["games"])
                out["%s[%s-%s]" % (kind, run, stage)] = metric(c["last_form"] / c["games"], "share of games", c["games"], (low, high, 0.95))
            full = s["games"][G.FULL]["all"]
            low, high = interval(full["killed"], full["games"])
            out["full_kills[%s-%s]" % (run, stage)] = metric(full["killed"] / full["games"], "share of games", full["games"], (low, high, 0.95))
            out["full_length[%s-%s]" % (run, stage)] = metric(full["length_s"], "s", full["games"])
    return out


def gather(ctx, of):
    """{run: {"agent", "stages": {stage: `along.note`'s, "start" first}, "feed", "resumes", "deaths", "halted"}} and nothing that isn't there: a run may have been ended early."""
    out = {}
    for run, pair in of.runs.items():
        agent, rd = settings.agent_of(pair), of.run_dir(run)
        paths = {START: ctx.path("stages", "start-%s.json" % agent), **{s: ctx.path("stages", "%s-%s.json" % (run, s)) for s, _ in of.scale.stages}}
        halted = os.path.join(rd, "halted.json")
        out[run] = {
            "agent": agent, "stages": {s: progress.read_json(p) for s, p in paths.items() if os.path.exists(p)}, "feed": progress.read_jsonl(os.path.join(rd, "feed.jsonl")),
            "resumes": progress.read_jsonl(os.path.join(rd, "resumes.jsonl")), "deaths": len(progress.read_jsonl(os.path.join(rd, "deaths.jsonl"))), "halted": progress.read_json(halted) if os.path.exists(halted) else None,
            "pauses": progress.read_jsonl(of.path(control.LOG)),
        }
        out[run]["critic"] = critics(out[run], of.scale)
    return out


def share(s, kind):
    c = s["games"][kind]["all"]
    return c["last_form"] / c["games"]


def trend(stages, kind):
    """"more", "fewer" or "no change that lasts": the last `LASTS` stages all differ from the start by more than luck can bring, the same way."""
    names = [s for s in stages if s != START]
    if START not in stages or len(names) < LASTS:
        return "too few stages"
    diffs = [share(stages[s], kind) - share(stages[START], kind) for s in names[-LASTS:]]
    if all(d >= MOVES[kind] for d in diffs):
        return "more"
    if all(d <= -MOVES[kind] for d in diffs):
        return "fewer"
    return "no change that lasts"


NAMES = {G.FULL: "full games: boss killed", G.REACH: "last form, 300 places", G.GREEDY: "the same, likeliest moves", G.NO_BOMB: "the same, no bombs", G.HELD: "last form, wins never practised on"}


def stage_table(r):
    lines = ["| Stage | %s | full game, s |" % " | ".join(NAMES.values()), "|" + "---|" * (len(NAMES) + 2)]
    for stage, s in r["stages"].items():
        cells = []
        for kind in NAMES:
            c = s["games"][kind]["all"]
            cells.append(percent(c["killed"] if kind == G.FULL else c["last_form"], c["games"]))
        lines.append("| %s | %s | %s |" % (stage, " | ".join(cells), s["games"][G.FULL]["all"]["length_s"]))
    return "\n".join(lines)


def probe_table(r):
    from . import probes as P

    first, last = r["stages"].get(START), list(r["stages"].values())[-1]
    if first is None or not first["probe"] or not last["probe"]:
        return "No probes."
    lines = ["| Layer | %s |" % " | ".join(P.TARGETS), "|" + "---|" * (len(P.TARGETS) + 1)]
    show = lambda x: "-" if x is None else "%.2f" % x["score"]  # noqa: E731
    for layer in P.LAYERS:
        lines.append("| %s | %s |" % (layer, " | ".join("%s, then %s" % (show(first["probe"][layer][t]), show(last["probe"][layer][t])) for t in P.TARGETS)))
    return "\n".join(lines)


def critics(r, scale):
    """{stage: {"full" and "late": `truth.score`'s with its "chance"}}: the critic over the steps that the stage's snapshots span, to be read beside each other. Nothing passes or fails here."""
    out = {}
    for stage, at in scale.stages:
        sums = [f["truth"] for f in r["feed"] if not f["critic_only"] and at - settings.SNAPSHOTS * scale.apart < f["step"] <= at]
        out[stage] = {k: {**got, "chance": truth.chance(sums, (k,))} for k in ("full", "late") for got in [truth.score(sums, (k,))] if got}
    return {s: x for s, x in out.items() if x}


def critic_table(scores):
    show = lambda x: "-" if x is None else "%.0f%%%s" % (100 * x["explained"], "" if x["chance"] is None else " (%.0f to %.0f%%)" % tuple(100 * c for c in x["chance"]))  # noqa: E731
    return "\n".join(["| Stage | explained in full games | in games from the boss on |", "|---|---|---|"] + ["| %s | %s | %s |" % (s, show(x.get("full")), show(x.get("late"))) for s, x in scores.items()])


def sections(found):
    out = []
    for run, r in found.items():
        out.append(("%s: the stages" % run, stage_table(r)))
        if r["stages"]:
            out.append(("%s: what each layer knows, at the start and at the last stage" % run, probe_table(r)))
        if r["critic"]:
            out.append(("%s: how much of the returns the critic explains" % run, critic_table(r["critic"]) + "\n\nIn brackets: what luck alone can make of it. After a warm-up on stored games it was 23% for `C-seed1` and 27% for `GLR-seed3` in games from the boss on."))
        last = r["feed"][-1] if r["feed"] else None
        out.append(("%s: the training" % run, "Trained for %s steps. Starts from a checkpoint: %d, all bit for bit: %s. Deaths: %d. Stopped by itself: %s." % (last and "{:,}".format(last["step"]), len(r["resumes"]), all(x["exact"] is not False for x in r["resumes"]), r["deaths"], r["halted"]["text"] if r["halted"] else "no")))
    return out


def extra(found):
    return {"runs": {run: {**{k: v for k, v in r.items() if k not in ("feed", "stages")}, "trends": {k: trend(r["stages"], k) for k in MOVES}, "stages": {s: {"step": x["step"], "games": {k: v["all"] for k, v in x["games"].items()}, "probe": x["probe"]} for s, x in r["stages"].items()}} for run, r in found.items()}}


def opening(found):
    """results.md's first lines: what happened, without a verdict."""
    words = {"more": "more often", "fewer": "less often", "no change that lasts": "no more and no less often, beyond luck,", "too few stages": "for too few stages to say how often"}
    return ["%s reached the last form %s than its starting agent (%s)." % (run, words[trend(r["stages"], G.REACH)], ", ".join("%s: %.0f%%" % (s, 100 * share(x, G.REACH)) for s, x in r["stages"].items())) for run, r in found.items() if r["stages"]] + ["Two runs without a comparison group: this says what happened, not why."]

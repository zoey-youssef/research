"""results.json's metrics and results.md's sections for stage A, from `hold.measures.everything`."""

from __future__ import annotations

from collections import Counter

from scoring import analysis, candidates, rules
from scoring.report import _ci, _metric, _rank_table

from . import measures, rule, stops, versions


def metrics(a, make):
    """results.json's `metrics`. plan.md's names are `hold`'s; another version's end in [version]."""
    end = lambda n: "" if n == versions.CANDIDATE else "[%s]" % n  # noqa: E731
    agents = a["shares"]["all agent games"]["games"]
    out = {}
    for n, s in a["stretch"].items():
        if s["value"] is not None:
            out["stretched_right" + end(n)] = make(s["value"], "share of pairs", s["n"])
    out["made_stops"] = make(len(a["made"]), "stops", len(a["stops"]))
    out["rest_elsewhere"] = make(len(a["elsewhere"]), "times", len(a["stops"]))
    fights = a["wins"] + a["losses"]
    if fights:
        out["kill_marker"] = make((a["wins_marked"] + a["losses"] - a["losses_marked"]) / fights, "share of fights", fights)
    for n, c in a["rank"].items():
        for k in analysis.SHARES:
            if c["metrics"][k] is not None:
                out[k + end(n)] = _metric(make, c["metrics"][k], "share of pairs")
        if c["metrics"]["boss_gap"] is not None:
            out["boss_gap" + end(n)] = make(c["metrics"]["boss_gap"], "SD", len(a["ranking"].boss))
        out["loss_share" + end(n)] = make(c["metrics"]["loss_share"], "share", agents)
    s = a["shares"]["all agent games"][versions.CANDIDATE]
    out["hold_share"] = make(s["still"] + s["rest"], "share", agents)
    return out


def opening(a):
    """The first paragraphs of results.md."""
    out = ["Stage A: %s. %s%s" % (a["outcome"], rule.NEXT[a["outcome"]], " Why: %s." % "; ".join(a["why"]) if a["why"] else "")]
    known = {n: a["rank"][n]["outcome"] for n in candidates.KNOWN_BAD}
    said = "; ".join("`%s`: %s" % kv for kv in known.items())
    if rules.too_weak(known, candidates.KNOWN_BAD):
        out.append("The ranking rule (A1) rejects neither of the two rewards known to be bad (%s), so what it says of `hold` is no information." % said)
    else:
        out.append("The ranking rule (A1) on the two rewards known to be bad: %s." % said)
    out.append("Passing means only that `hold` may be tried in training. Stored games hold none of the tricks a reward would teach (plan.md, P2).")
    return out


def _silent(game, said):
    """What the boss byte leaves out, or nothing."""
    stage = stops.NO_BOSS_BYTE.get(game.name)
    return ["", "**Stage %d has no boss byte:** %s" % (stage, said)] if stage else []


def _where(s):
    return "%s, rows %d to %d" % (s["id"], s["stop"].begin, s["stop"].end)


def _lines_a(a):
    s, hold = a["stretch"], versions.CANDIDATE
    value = lambda x: "-" if x is None else "%.3f" % x  # noqa: E731
    return [
        "| # | Metric | Value | Passes when |", "|---|---|---|---|",
        "| A1 | `hold_rank` | %s | \"not rejected\" |" % a["rank"][hold]["outcome"],
        "| A2 | `stretched_right` | %s | 1 |" % value(s[hold]["value"]),
        "| A2 | the same, without a limit | %s | under %.2f, or the test is too weak |" % (value(s[versions.PLAIN]["value"]), rule.PLAIN_BAR),
        "| A3 | `made_stops` | %d | 0 |" % len(a["made"]),
        "| A4 | `rest_elsewhere` | %d | 0 |" % len(a["elsewhere"]),
        "| A5 | `kill_marker` | %d of %d wins, %d of %d losses | all wins, no losses |" % (a["wins_marked"], a["wins"], a["losses_marked"], a["losses"]),
    ]


def _stretch(a, game):
    lines = ["Every win at the first boss against every lost fight there, the lost one made longer by waiting. A share is of the pairs in which the win earns more. **This is arithmetic, not evidence** (plan.md).", "",
             "| Version | Both lengths | %s | Smallest lead of a win | Every boss, both lengths |" % " | ".join("%g s" % x for x in measures.STRETCHES), "|---|---|%s---|---|" % ("---|" * len(measures.STRETCHES))]
    for n, s in a["stretch"].items():
        if s["value"] is None:
            lines.append("| `%s` | - |%s - | - |" % (n, " - |" * len(measures.STRETCHES)))
            continue
        lines.append("| `%s` | %.3f | %s | %.3g | %.3f |" % (n, s["value"], " | ".join("%.3f" % v for v in s["by"].values()), s["least"], a["stretch_all"][n]["value"]))
    return [*lines, "", "Pairs: %d at the first boss, %d at every boss." % (a["stretch"][versions.CANDIDATE]["n"], a["stretch_all"][versions.CANDIDATE]["n"]), *_silent(game, "its boss isn't in \"every boss\".")]


def _stops(a, game):
    fps, long, count, most = game.fps, a["long"], Counter(), {}
    for s in a["stops"]:
        x = s["stop"]
        key = (x.stage + 1, x.cause, x.how, x.held >= long)
        count[key] += 1
        low, high, rest = most.get(key, (x.held, x.held, 0))
        most[key] = min(low, x.held), max(high, x.held), rest + (x.rest > 0)
    lines = ["Every stop of `hold` in every stored game (%d). Each one is listed in results.json, `stage_a.stops`. A cause is a boss in it, or a bomb or lost ship within %g s before it." % (len(a["stops"]), stops.NEAR_S), "",
             "| Stage | Cause | Ended by | Length in play (s) | Stops | Rest paid |", "|---|---|---|---|---|---|"]
    lines += ["| %d | %s | %s | %.1f to %.1f | %d | %d |" % (*k[:3], most[k][0] / fps, most[k][1] / fps, n, most[k][2]) for k, n in sorted(count.items())]
    for name, said in (("made", "Long stops after a bomb or a lost ship, with no boss (A3)"), ("elsewhere", "The rest paid away from a stage clear (A4)")):
        lines += ["", "%s: %s." % (said, "; ".join("%s (stage %d, %.1f s, %s)" % (_where(s), s["stop"].stage + 1, s["stop"].held / fps, s["stop"].cause) for s in a[name]) or "none")]
    return lines + _silent(game, "its boss's stops are listed under another cause. A stop there with no boss may be its boss, also one counted for A3.")


def _fights(a, game):
    human = [f for f in a["fights"] if f["kind"] in ("human", "early")]
    other = [f for f in a["fights"] if f["kind"] not in ("human", "early")]
    said = lambda f: "won" if f["fight"].won else "lost"  # noqa: E731
    lines = ["\"Marked\": a step of %d points or more in the %g s before the clear, or anywhere in a lost fight. A5 counts the first stage only." % (a["points"], stops.KILL_S), "",
             "| Person's game | Stage | Ships at the entrance | Result | Seconds in play | Marked |", "|---|---|---|---|---|---|"]
    lines += ["| %s | %d | %d | %s | %.1f | %s |" % (f["id"], f["fight"].stage + 1, f["fight"].ships, said(f), f["seconds"], "yes" if f["marked"] else "no") for f in human]
    lines += ["", "| Other games | Stage | Result | Fights | Seconds in play | Marked |", "|---|---|---|---|---|---|"]
    by = {}
    for f in other:
        by.setdefault((f["group"], f["fight"].stage + 1, said(f)), []).append(f)
    return lines + ["| %s | %d | %s | %d | %.1f to %.1f | %d |" % (*k, len(v), min(f["seconds"] for f in v), max(f["seconds"] for f in v), sum(f["marked"] for f in v)) for k, v in by.items()] + _silent(game, "fights with its boss are missing here.")


def _shares(a):
    terms = ("still", "rest", "scroll", "stage", "lost", "over")
    lines = ["Each term's share of `hold`'s total size over the agent games. Together, \"still\" and \"rest\" are what `hold` adds.", "", "| Games | Number | %s | At half the rate | At a quarter |" % " | ".join(terms), "|---|---|%s---|---|" % ("---|" * len(terms))]
    for group, s in a["shares"].items():
        added = lambda n: s[n]["still"] + s[n]["rest"]  # noqa: E731
        lines.append("| %s | %d | %s | %.3f | %.3f |" % (group, s["games"], " | ".join("%.3f" % s[versions.CANDIDATE][t] for t in terms), added("hold-half"), added("hold-quarter")))
    return lines


def _worst(a):
    lines = ["The pairs with the largest gap in the wrong order: the first game got farther and was paid less.", "", "| Version | Farther | Paid more | Reach | Gap | Shares of the gap |", "|---|---|---|---|---|---|"]
    return lines + ["| `%s` | %s | %s | %.0f, %.0f | %.4g | %s |" % (n, p["ahead"], p["behind"], *p[analysis.WHOLE_BY], p["gap"], ", ".join("%s %.2f" % (k.split(":")[-1], v) for k, v in p["terms"].items())) for n, ps in a["worst"].items() for p in ps]


def sections(a, run):
    r = a["ranking"]
    kinds = {k: int((r.kind == k).sum()) for k in ("agent", "random", "human")}
    pairs = "; ".join("`%s` %d, at most %.0f%% with one game" % (k, m["n"], 100 * m["most"]) for k, m in a["rank"][versions.CANDIDATE]["metrics"].items() if isinstance(m, dict))
    return [
        ("Stage A: the rule", _lines_a(a)),
        ("A1. The ranking rule", [
            "%d agent games, %d of random play and %d complete human credits. Shares of pairs in the right order, with 95%% intervals over games; the bar is %.2f." % (kinds["agent"], kinds["random"], kinds["human"], rules.BAR), "",
            *_rank_table(a["rank"]), "", "Pairs: %s." % pairs, "",
            "Only `hold` is judged. With a discount of %g, outside the rule:" % analysis.OTHER_GAMMA, "", *_rank_table(a["slow"]),
        ]),
        ("A2. Lost fights made longer", _stretch(a, run.game)),
        ("A3 and A4. Every stop", _stops(a, run.game)),
        ("A5. Every fight", _fights(a, run.game)),
        ("How much of the reward `hold` is", _shares(a)),
        ("Worst pairs", _worst(a)),
    ]


def extra(a, run):
    """results.json's further fields."""
    fps = run.game.fps
    plain = lambda j: {n: {k: c[k] for k in ("outcome", "unclear", "few", "metrics")} for n, c in j.items()}  # noqa: E731
    return {"stage_a": {
        "outcome": a["outcome"], "why": a["why"], "hold_rank": a["rank"][versions.CANDIDATE]["outcome"], "ranking": plain(a["rank"]), "gamma_%g" % analysis.OTHER_GAMMA: plain(a["slow"]),
        "stretched": a["stretch"], "stretched_every_boss": a["stretch_all"], "shares": a["shares"], "worst_pairs": a["worst"], "kill_points": a["points"],
        "stops": [{"game": s["id"], "stage": s["stop"].stage + 1, "rows": [s["stop"].begin, s["stop"].end], "seconds": round(s["stop"].held / fps, 2), "cause": s["stop"].cause, "ended_by": s["stop"].how, "rest": s["stop"].rest} for s in a["stops"]],
        "fights": [{"game": f["id"], "stage": f["fight"].stage + 1, "won": f["fight"].won, "ships": f["fight"].ships, "seconds": round(f["seconds"], 2), "marked": f["marked"]} for f in a["fights"]],
        "stage_seconds": run.stages.seconds,
    }}

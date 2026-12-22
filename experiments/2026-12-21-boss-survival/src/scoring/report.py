"""results.json's metrics and results.md's sections, from the analysis."""

from __future__ import annotations

from . import analysis, bonus, rules


def _metric(make, m, unit):
    return make(m["value"], unit, m["n"], m["ci"])


def everything(run, *, totals=None, most=None):
    """All of the analysis: {"rank", "frozen", "reach", "distance", "slow", "beside", "worst", "bonus",
    "resources", "totals"}."""
    ranking = analysis.Ranking(run.ranked, run.game)
    out = {"ranking": ranking, "rank": analysis.judged(ranking), "reach": analysis.judged(ranking, later_by="reach"), "distance": analysis.judged(ranking, whole_by="distance"), "slow": analysis.judged(ranking, gamma=analysis.OTHER_GAMMA)}
    out["frozen"] = {k: v for k, v in analysis.judged(analysis.Ranking(run.ranked, run.game, which="frozen")).items() if k in ("out+rnd", "out+sound")}
    out["beside"] = {n: ranking.beside(n) for n in ranking.weights}
    out["worst"] = {n: ranking.worst(n) for n in ranking.weights}
    out["bonus"] = analysis.bonuses(run.ranked, run.game)
    out["resources"] = analysis.resources(run)
    out["totals"] = analysis.from_totals(totals, tie=run.game.tie, most=most) if totals else None
    return out


def rule_c(a, game, predicts="predicts"):
    r = a["resources"]
    if r[predicts] is None:
        return {n: rules.NOT_SCORED for n, _ in game.resources}
    return {n: rules.resource(r[predicts][n], [r["effects"]["%s_effect_%s" % (n, s)] for s in ("s1", "s2")]) for n, _ in game.resources}


def unsettled(a, game):
    """{resource: (its outcome by the rule, over every held-out row; its outcome without the rows
    at places no other credit reached)} where the two differ."""
    known = rule_c(a, game, "predicts" + analysis.KNOWN)
    return {n: (o, known[n]) for n, o in rule_c(a, game).items() if o != known[n]}


def rule_b(a):
    by = a["bonus"]["by"]
    out = {}
    for name, short in (("rnd", "rnd"), ("sound", "snd")):
        m = by[name]["over"]["bomb"] if name in by else None
        if name in by and m is None:
            raise ValueError("%s: no step in a new stage part, or none with a bomb" % name)
        out[short] = (m, rules.bonus(m) if m else rules.NOT_SCORED)
    return out


def metrics(a, game, make, agent_games):
    """results.json's `metrics`: a per-candidate metric is named `<metric>[<candidate>]`."""
    out = {}
    for name, c in a["rank"].items():
        m = c["metrics"]
        if m is None:
            continue
        for k in analysis.SHARES:
            if m[k] is None:
                continue
            out["%s[%s]" % (k, name)] = _metric(make, m[k], "share of pairs")
        out["boss_gap[%s]" % name] = make(m["boss_gap"], "SD", len(a["ranking"].boss))
        out["loss_share[%s]" % name] = make(m["loss_share"], "share", agent_games)
    for short, (m, _) in rule_b(a).items():
        if m:
            out[short + "_new_over_bomb"] = _metric(make, m, "chance")
    r = a["resources"]
    for n, _ in game.resources:
        out[n + "_predicts"] = _metric(make, r["predicts"][n], "share of variance")
    for k, e in r["effects"].items():
        if e:
            out[k] = _metric(make, e, "frames")
    return out


def _ci(m, digits=3):
    if m is None:
        return "-"
    f = "%%.%df" % digits
    return (f + " (" + f + " to " + f + ")") % (m["value"], m["ci"][0], m["ci"][1])


def _rank_table(judged):
    out = ["| Candidate | Outcome | agree_agent | agree_cross | disc_agent | agree_boss | boss_gap | loss_share |", "|---|---|---|---|---|---|---|---|"]
    for name, c in judged.items():
        m = c["metrics"]
        if m is None:
            out.append("| `%s` | %s | - | - | - | - | - | - |" % (name, c["outcome"]))
            continue
        note = "".join(" (%s: %s)" % (word, ", ".join(c[k])) for word, k in (("unclear", "unclear"), ("too few pairs", "few")) if c[k])
        out.append("| `%s` | **%s**%s | %s | %s | %.3f |" % (name, c["outcome"], note, " | ".join(_ci(m[k]) for k in analysis.SHARES), "-" if m["boss_gap"] is None else "%.2f" % m["boss_gap"], m["loss_share"]))
    return out


def opening(a, known_bad, game):
    """The first paragraphs of results.md."""
    outcomes = {n: c["outcome"] for n, c in a["rank"].items()}
    out = []
    if rules.too_weak(outcomes, known_bad):
        out.append(rules.TOO_WEAK)
    else:
        caught = [n for n in known_bad if rules.rejected(outcomes[n])]
        missed = [n for n in known_bad if n not in caught]
        said = "The rule catches %s, known to be bad." % " and ".join("`%s`" % n for n in caught)
        for n in missed:
            said += " It does not reject `%s` (%s), which is known to be bad too." % (n, outcomes[n])
        if outcomes.get("first") == rules.DELAY:
            said += " That `first` would fail on `loss_share` was known before the run: its life penalty was 94.5% of it (plan.md, P9). So its rejection says nothing about the ranking metrics"
            said += "." if len(caught) > 1 else ", and nothing here shows that they can catch a bad reward."
        out.append(said + " A reward the rule doesn't reject is allowed into a training run that also logs one-credit progress, and nothing more.")
    differ = unsettled(a, game)
    if differ:
        out.append("The resource question is unsettled for %s: rule C's outcome depends on the held-out rows at places no other credit reached. %s. The rule counts every row (section C)." % (", ".join(differ), "; ".join("%s is \"%s\" with them and \"%s\" without them" % (n, x, y) for n, (x, y) in differ.items())))
    return out


def _frozen_note(a):
    """L1: what the choice between a bonus before learning and a frozen one does to the outcomes."""
    said = "In the rule, a game the networks were fitted to gets each step's error before the network learnt it, and every other game the frozen network's. That is the experimenter's reading of the plan. The first games fitted are random play, so part of their larger bonus may come from the order of the fit."
    for n, c in a["frozen"].items():
        rule = a["rank"][n]["outcome"]
        said += " `%s`: %s." % (n, "the same outcome either way (%s)" % rule if c["outcome"] == rule else "**the outcome differs**, %s in the rule and %s with frozen networks" % (rule, c["outcome"]))
    return said


def _section_c(a, game):
    r, known, differ = a["resources"], analysis.KNOWN, unsettled(a, game)
    names = [n for n, _ in game.resources]
    lines = ["| Resource | Outcome | Predicts | Effect in stage 1 (frames) | Effect in stage 2 (frames) |", "|---|---|---|---|---|"]
    for n, outcome in rule_c(a, game).items():
        effects = (r["effects"]["%s_effect_%s" % (n, s)] for s in ("s1", "s2"))
        lines.append("| %s | **%s**%s | %s | %s |" % (n, outcome, " (unsettled, below)" if n in differ else "", _ci(r["predicts"][n], 4), " | ".join(_ci(e, 0) if e else rules.NOT_SCORED for e in effects)))
    if r["failed_arms"]:
        lines += ["", "Arms that failed, so their effects are not scored: %s." % "; ".join("%s (%s)" % kv for kv in r["failed_arms"].items())]

    def pair(test, n):
        return " | ".join(_ci(r[k][n], 4) if r[k] else "-" for k in (test, test + known))

    u = r["errors"]["unknown"]
    lines += ["", "**Every held-out row counts, as in the approved plan.** %d of the %d lie at places no other credit reached, which the model takes for average ones. After the trial the experimenter had left such rows out, and Zoey decided before the full run that they count. Both ways:" % (u["rows"] if u else 0, r["predicts"]["rows"]["tested"]), "",
        "| Resource | Every row (the rule) | Without those rows | Outcome (the rule) | Outcome without those rows |", "|---|---|---|---|---|"]
    without = rule_c(a, game, "predicts" + known)
    lines += ["| %s | %s | %s | %s |" % (n, pair("predicts", n), o, without[n]) for n, o in rule_c(a, game).items()]
    lines += ["", "The outcome of rule C %s." % ("**differs between the two for %s, so that question is unsettled**" % ", ".join(differ) if differ else "is the same both ways"), "",
        "The whole model's error, in frames, with intervals over credits:", "",
        "| Rows | Number | Credits | Typical error (root mean square) | Mean error (predicted less true) |", "|---|---|---|---|---|",
        *("| %s | %d | %d | %s | %s |" % (said, m["rows"], m["credits"], _ci(m["typical"], 0), _ci(m["mean"], 0)) for said, m in (("At places another credit reached", r["errors"]["known"]), ("At places no other credit reached", u)) if m)]
    lines += ["", "The share of the held-out variance each resource adds in two further tests, outside the rule, over every row and without the rows at places no fitted credit reached:", "",
        "| Resource | Fitted on the human credits, tested on the earlier recordings: every row | Without those rows | Fitted on even seeds, tested on odd ones: every row | Without those rows |", "|---|---|---|---|---|"]
    lines += ["| %s | %s | %s |" % (n, pair("early", n), pair("agent", n)) for n in names + ["everything"]]
    lines += ["", "Mean progress after the change, per arm (%d games ended before it; in %d a hit or a pick-up changed the value within the next step):" % (r["never_changed"], r["gone_a_step_later"]), "", "| Arm | Frames | Games |", "|---|---|---|"]
    return lines + ["| %s | %.0f | %d |" % (k, v["mean"], v["n"]) for k, v in r["arms"].items()]


def sections(a, run):
    game, b = run.game, a["bonus"]
    kinds = {k: int((a["ranking"].kind == k).sum()) for k in ("agent", "random", "human")}
    out = [("A. The ranking rule", [
        "%d agent games, %d of random play and %d complete human credits. Shares of pairs in the right order, with 95%% intervals over games; the bar is %.2f." % (kinds["agent"], kinds["random"], kinds["human"], rules.BAR), "",
        *_rank_table(a["rank"]), "",
        "Whole credits are judged by `reach`, the clock at the credit's end, and returns from a place by `distance`. **The plan first had `distance` for both. Zoey approved the change on 2026-12-21, after a trial on a few of these games had shown numbers:** by `distance`, `agree_agent` of the outcome rewards was 0.41 in the trial and 0.51 over the gamma run's totals, and the rule would have rejected them all (plan.md, \"Plan changes\"). The table by the first rule is below.", "",
        "\"No pairs\" means fewer than %d pairs, or one game in more than %.0f%% of them. This outcome was added with that change, and its two limits are the experimenter's, set after the trial and before the full run." % (rules.MIN_PAIRS, 100 * rules.MOST_OF_ONE_GAME), "",
        "Pairs: %s." % "; ".join("`%s` %d, at most %.0f%% with one game" % (k, m["n"], 100 * m["most"]) for k, m in a["rank"]["current"]["metrics"].items() if isinstance(m, dict)), "",
        "Human credits that lose to the first boss, to be read one by one: %s." % (", ".join(a["ranking"].boss_losers()) or "none"),
    ])]
    out.append(("Outside the rule", [
        "With `distance` for every metric, the rule as first approved (its \"no pairs\" outcome is new):", "", *_rank_table(a["distance"]), "",
        "With `reach` for every metric:", "", *_rank_table(a["reach"]), "",
        "With a discount of %g:" % analysis.OTHER_GAMMA, "", *_rank_table(a["slow"]), "",
        "With the bonus networks frozen after the fit for every game, not only for those they weren't fitted to:", "", *_rank_table(a["frozen"]), "",
        _frozen_note(a), "",
        "Whole credits, by `reach`:", "", "| Candidate | Two agent games of one snapshot | Two human credits |", "|---|---|---|",
        *("| `%s` | %s | %s |" % (n, _ci(m["within_snapshot"]), _ci(m["human_pairs"])) for n, m in a["beside"].items() if m),
        *(["", "Over %d games of other training runs, from their totals:" % a["totals"]["games"], "", "| Candidate | By `reach` | By `distance` |", "|---|---|---|", *("| `%s` | %.3f | %.3f |" % (n, m["reach"], m["distance"]) for n, m in a["totals"]["agreement"].items())] if a["totals"] else []),
    ]))
    out.append(("Worst pairs", [
        "Per candidate, the pairs with the largest gap in the wrong order: the first game got farther and was paid less. A term's share is its part of the gap.", "",
        "| Candidate | Farther | Paid more | Reach | Gap | Shares of the gap |", "|---|---|---|---|---|---|",
        *("| `%s` | %s | %s | %.0f, %.0f | %.4g | %s |" % (n, p["ahead"], p["behind"], *p[analysis.WHOLE_BY], p["gap"], ", ".join("%s %.2f" % kv for kv in p["terms"].items())) for n, ps in a["worst"].items() for p in ps),
    ]))
    lines = ["| Bonus | Outcome | New over bomb | New over explosion | New over music | New over plain |", "|---|---|---|---|---|---|"]
    for short, (m, outcome) in rule_b(a).items():
        name = {"rnd": "rnd", "snd": "sound"}[short]
        o = b["by"][name]["over"] if m else {}
        lines.append("| %s | **%s** | %s |" % (name, outcome, " | ".join(_ci(o.get(k)) for k in ("bomb", "explosion", "music", "plain"))))
    lines += ["", "Human credits, networks frozen after the agent games. An explosion is a step of %g points or more." % b["big"], "", "| Kind of step | Steps | Share of the time |%s" % "".join(" Share of the %s bonus |" % n for n in b["by"]), "|---|---|---|%s" % ("---|" * len(b["by"]))]
    for k in bonus.KINDS:
        time = next(iter(b["by"].values()))["time_share"][k]
        lines.append("| %s | %d | %.3f |%s" % (k, b["steps"][k], time, "".join(" %.3f |" % v["bonus_share"][k] for v in b["by"].values())))
    out.append(("B. The bonus rule", lines))
    out.append(("C. The resource rule", _section_c(a, game)))
    return out


def extra(a, run):
    """results.json's further fields: the outcomes and everything reported outside the rule."""
    plain = lambda j: {n: {"outcome": c["outcome"], "unclear": c["unclear"], "few": c["few"], "metrics": c["metrics"]} for n, c in j.items()}  # noqa: E731
    return {
        "outcomes": {
            "ranking": {n: {"outcome": c["outcome"], "unclear": c["unclear"], "few": c["few"]} for n, c in a["rank"].items()},
            "bonus": {k: o for k, (_, o) in rule_b(a).items()},
            "resource": rule_c(a, run.game),
            "resource_known_places": rule_c(a, run.game, "predicts" + analysis.KNOWN),
            "resource_unsettled": sorted(unsettled(a, run.game)),
        },
        "outside_the_rule": {
            "reach": plain(a["reach"]), "distance": plain(a["distance"]), "gamma_%g" % analysis.OTHER_GAMMA: plain(a["slow"]), "frozen_bonus": plain(a["frozen"]), "beside": a["beside"], "totals": a["totals"],
            "bonus": a["bonus"], "resources": {k: v for k, v in a["resources"].items() if k != "effects"},
        },
        "worst_pairs": a["worst"],
        "stage_seconds": run.stages.seconds,
    }


def put_first(path, paragraphs):
    """Puts paragraphs under results.md's title."""
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n%s" % (title, "\n\n".join("**%s**" % p for p in paragraphs), rest))

"""plan.md, "Success criteria": the grade of a run, whether an arm passes, and what each pattern of passes means. On whole
numbers of games, so that no boundary depends on rounding."""

from __future__ import annotations

from fractions import Fraction

from . import settings

BETTER, KEPT, LOST = "better", "kept", "lost"
PASSES, UNSETTLED, FAILS, WAITS = "passes", "fails: not settled", "fails", "not trained"
TAKE = {
    settings.CONTROL: "Take `later`. It is the simplest, and surviving stays paid in full.",
    settings.KILL: "Take `later+kill`. Outlasting was crowding out the kill.",
    settings.PULLED: "Take `later+pull`. Forgetting was the main fault.",
    "both": "Take `later+pull`. It needs no number from the game and leaves surviving paid.",
    None: "Stop. None of the three is enough alone. Whether to try the last two together is a new question for the user.",
}
_BETTER_BY, _KEPT = Fraction(*settings.BETTER_BY), Fraction(*settings.KEPT_SHARE)


def skill_kept(run, start, untrained):
    """The share that a run has of its starting agent's lead over the untrained networks, a Fraction: 1 as good as before, 0 without
    skill. Each argument: (kills, games)."""
    now, before, none = (Fraction(*x) for x in (run, start, untrained))
    if before <= none:
        raise ValueError("the starting agent kills in %s of its games, an untrained network in %s: there is no skill to keep" % (before, none))
    return (now - none) / (before - none)


def grade(run, start, untrained):
    """A run's grade against its unchanged starting agent. Each argument: (kills, games)."""
    kept = skill_kept(run, start, untrained)
    if Fraction(*run) - Fraction(*start) >= _BETTER_BY:
        return BETTER
    return KEPT if kept >= _KEPT else LOST


def run_passes(grade, moves):
    return grade in (BETTER, KEPT) and moves >= settings.LEAST_MOVES


def arm(runs):
    """An arm's result from its runs' [(grade, moves)], one per starting agent; None: it didn't train."""
    if runs is None:
        return WAITS
    good = [run_passes(*r) for r in runs]
    if len(good) != len(settings.AGENTS):
        raise ValueError("%d runs of an arm, not %d" % (len(good), len(settings.AGENTS)))
    return PASSES if all(good) else UNSETTLED if any(good) else FAILS


def pattern(results, grades):
    """{"chosen": the arm or None, "text", "notes"}. ``results``: {arm: `arm`'s}; ``grades``: {arm: its runs' grades}."""
    ok = {a: results[a] == PASSES for a in settings.ARMS}
    if ok[settings.CONTROL]:
        chosen, text = settings.CONTROL, TAKE[settings.CONTROL]
    elif ok[settings.KILL] and ok[settings.PULLED]:
        chosen, text = settings.PULLED, TAKE["both"]
    else:
        chosen = next((a for a in (settings.KILL, settings.PULLED) if ok[a]), None)
        text = TAKE[chosen]
    notes, all_better = [], {a: bool(grades.get(a)) and all(g == BETTER for g in grades[a]) for a in settings.ARMS}
    if chosen and not all_better[chosen]:
        notes += ["`%s` is \"better\" with both agents, where `%s` isn't: the user decides between them." % (a, chosen) for a in settings.ARMS if a != chosen and all_better[a]]
    unsettled = [a for a in settings.ARMS if results[a] == UNSETTLED]
    if unsettled and chosen is None:
        notes.append("Not settled: %s. The next step is a second training seed for it with both agents, 36 minutes more, which needs a new approval." % ", ".join("`%s`" % a for a in unsettled))
    elif unsettled:
        notes.append("Not settled: %s." % ", ".join("`%s`" % a for a in unsettled))
    if results[settings.KILL] == WAITS:
        notes.append("`later+kill` didn't train: its reward failed the scoring, so the pattern is read without it.")
    return {"chosen": chosen, "text": text, "notes": notes}


def pooled(counts):
    """(kills, games) of several agents together."""
    return sum(k for k, _ in counts), sum(n for _, n in counts)


def blind(kills):
    """Why the measure can't tell skill from none, or None (plan.md, Amendment 1, "New test before training"). ``kills``: {agent: (kills,
    games)} of the starting agents, the untrained networks and the agent known to have lost its kills. An untrained network is graded
    with the other's games as the untrained rate."""
    nets = list(settings.UNTRAINED)
    for a in settings.AGENTS:
        for who in [settings.KNOWN_LOST, *nets]:
            none = pooled([kills[n] for n in nets if n != who])
            if Fraction(*kills[a]) <= Fraction(*none):
                return "%s doesn't kill more often than the untrained networks: %d of %d games against %d of %d" % (a, *kills[a], *none)
            g = grade(kills[who], kills[a], none)
            if g != LOST:
                return "%s, which has no skill left to keep, is graded \"%s\" against %s: %d of %d games, against %d of %d and %d of %d untrained" % (who, g, a, *kills[who], *kills[a], *none)
    return None

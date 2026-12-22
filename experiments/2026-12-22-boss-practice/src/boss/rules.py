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
_BETTER_BY, _KEPT = Fraction(str(settings.BETTER_BY)), Fraction(str(settings.KEPT_RATIO))


def grade(kills, games, kills_before, games_before):
    """A run's grade against its unchanged starting agent."""
    if not (games and games_before and kills_before):
        raise ValueError("no grade from %d of %d kills before" % (kills_before, games_before))
    now, before = Fraction(kills, games), Fraction(kills_before, games_before)
    if now - before >= _BETTER_BY:
        return BETTER
    return KEPT if now / before >= _KEPT else LOST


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


def blind(kills, games):
    """Why the measure can't fail, or None. ``kills``: {agent: its kills in the ``games`` fixed games}."""
    for a in settings.AGENTS:
        if not kills[a]:
            return "the unchanged %s kills in none of its %d games, so nothing can be compared with it" % (a, games)
    first = next(iter(settings.AGENTS))
    g = grade(kills[settings.KNOWN_LOST], games, kills[first], games)
    if g != LOST:
        return "%s, which is known to have lost its kills, is graded \"%s\": %d kills against %d in %d games each" % (settings.KNOWN_LOST, g, kills[settings.KNOWN_LOST], kills[first], games)
    return None
